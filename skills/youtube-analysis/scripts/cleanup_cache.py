#!/usr/bin/env python3
"""Enforce the 30-day retention limit on cached YouTube Data API v3 files.

YouTube API Services Developer Policies (Section III.E.4) require stored API data
to be refreshed or deleted within 30 calendar days, and Google Cloud Platform
Service Specific Terms (Section 17, GCP Access Tools) prohibit storing covered
access-point technical information for more than 30 days.

This script finds and deletes expired YouTube Data API v3 cache files created by
fetch_youtube.py, analyze_metrics.py, discover_channels.py, and screen_channels.py
without touching user reports, briefs, screenshots, or other non-API files.

Usage:
    python3 scripts/cleanup_cache.py output --dry-run
    python3 scripts/cleanup_cache.py output --strip-zips --dry-run
    python3 scripts/cleanup_cache.py output --strip-zips
    python3 scripts/cleanup_cache.py output --check          # exit 1 if expired data exists
"""
from __future__ import annotations

import argparse
import json
import os
import posixpath
import sys
import tempfile
import zipfile
from datetime import datetime, timedelta, timezone

# Files generated inside a YouTube API fetch directory (identified by fetch_log.json)
DIR_CACHE_FILES = frozenset({
    "channel.json",
    "videos.json",
    "selection.json",
    "comments.json",
    "fetch_log.json",
    "summary.json",
    "summary.md",
    "comments_digest.md",
    "discovery.json",
    "discovery.md",
    "channels.txt",
    "screening.json",
    "screening.csv",
    "screening.md",
})

# Unambiguous YouTube API dumps handled even if fetch_log.json is absent
ORPHAN_CACHE_FILES = frozenset({
    "channel.json",
    "videos.json",
    "comments.json",
    "discovery.json",
    "screening.json",
    "summary.json",
    "comments_digest.md",
})

# Files to strip from expired zip archives when --strip-zips is passed
ZIP_CACHE_FILES = frozenset({
    "channel.json",
    "videos.json",
    "selection.json",
    "comments.json",
    "fetch_log.json",
    "summary.json",
    "comments_digest.md",
    "discovery.json",
    "screening.json",
})


def parse_iso_utc(raw: str | None) -> datetime | None:
    if not raw or not isinstance(raw, str):
        return None
    try:
        dt = datetime.fromisoformat(raw.replace("Z", "+00:00"))
        return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)
    except ValueError:
        return None


def mtime_utc(path: str) -> datetime:
    return datetime.fromtimestamp(os.path.getmtime(path), tz=timezone.utc)


def fetch_log_timestamp(path: str) -> datetime:
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        dt = parse_iso_utc(data.get("fetched_at"))
        if dt is not None:
            return dt
    except (OSError, ValueError, TypeError):
        pass
    return mtime_utc(path)


def scan_filesystem(roots: list[str], cutoff: datetime) -> tuple[list[dict], list[str]]:
    expired_files: list[dict] = []
    candidate_dirs: list[str] = []

    for root in roots:
        for dirpath, _, filenames in os.walk(root):
            if "fetch_log.json" in filenames:
                log_path = os.path.join(dirpath, "fetch_log.json")
                fetched_at = fetch_log_timestamp(log_path)
                if fetched_at < cutoff:
                    matched = [fn for fn in sorted(filenames) if fn in DIR_CACHE_FILES]
                    for fn in matched:
                        expired_files.append({
                            "path": os.path.join(dirpath, fn),
                            "timestamp": fetched_at.isoformat(),
                            "source": "fetch_log.json",
                        })
                    if matched:
                        candidate_dirs.append(dirpath)
            else:
                for fn in sorted(filenames):
                    if fn in ORPHAN_CACHE_FILES:
                        p = os.path.join(dirpath, fn)
                        ts = mtime_utc(p)
                        if ts < cutoff:
                            expired_files.append({
                                "path": p,
                                "timestamp": ts.isoformat(),
                                "source": "mtime",
                            })
                            if dirpath not in candidate_dirs:
                                candidate_dirs.append(dirpath)

    return expired_files, candidate_dirs


def zip_info_timestamp(info: zipfile.ZipInfo, fallback: datetime) -> datetime:
    try:
        y, mo, d, h, mi, s = info.date_time
        if y >= 1980:
            return datetime(y, mo, d, h, mi, s, tzinfo=timezone.utc)
    except ValueError:
        pass
    return fallback


def scan_zips(roots: list[str], cutoff: datetime) -> list[dict]:
    results: list[dict] = []
    for root in roots:
        for dirpath, _, filenames in os.walk(root):
            for fn in sorted(filenames):
                if not fn.lower().endswith(".zip"):
                    continue
                zp = os.path.join(dirpath, fn)
                zip_mtime = mtime_utc(zp)
                try:
                    with zipfile.ZipFile(zp, "r") as zf:
                        infos = zf.infolist()
                        # Map zip subdirectories containing fetch_log.json to their fetched_at timestamp
                        dir_timestamps: dict[str, datetime] = {}
                        for info in infos:
                            if info.is_dir():
                                continue
                            if posixpath.basename(info.filename) == "fetch_log.json":
                                parent = posixpath.dirname(info.filename)
                                try:
                                    payload = json.loads(zf.read(info).decode("utf-8"))
                                    dt = parse_iso_utc(payload.get("fetched_at"))
                                except (ValueError, UnicodeDecodeError, TypeError):
                                    dt = None
                                dir_timestamps[parent] = dt or zip_info_timestamp(info, zip_mtime)

                        expired_members: list[str] = []
                        for info in infos:
                            if info.is_dir():
                                continue
                            base = posixpath.basename(info.filename)
                            if base not in ZIP_CACHE_FILES:
                                continue
                            parent = posixpath.dirname(info.filename)
                            ts = dir_timestamps.get(parent) or zip_info_timestamp(info, zip_mtime)
                            if ts < cutoff:
                                expired_members.append(info.filename)

                        if expired_members:
                            results.append({
                                "zip_path": zp,
                                "expired_members": expired_members,
                            })
                except (OSError, zipfile.BadZipFile):
                    continue
    return results


def strip_zip_members(zip_path: str, remove_set: set[str]) -> int:
    parent_dir = os.path.dirname(os.path.abspath(zip_path))
    removed = 0
    fd, tmp_path = tempfile.mkstemp(prefix=".cleanup-", suffix=".zip", dir=parent_dir)
    os.close(fd)
    try:
        with zipfile.ZipFile(zip_path, "r") as src, zipfile.ZipFile(tmp_path, "w") as dst:
            for info in src.infolist():
                if info.filename in remove_set:
                    removed += 1
                    continue
                data = src.read(info.filename)
                dst.writestr(info, data, compress_type=info.compress_type)
        os.replace(tmp_path, zip_path)
    except Exception:
        if os.path.exists(tmp_path):
            os.unlink(tmp_path)
        raise
    return removed


def prune_empty_dirs(dirs: list[str], roots: list[str]) -> list[str]:
    root_abs = {os.path.abspath(r) for r in roots}
    removed: list[str] = []
    for d in sorted(set(dirs), key=lambda p: len(p), reverse=True):
        cur = os.path.abspath(d)
        while cur not in root_abs and os.path.isdir(cur):
            try:
                if os.listdir(cur):
                    break
                os.rmdir(cur)
                removed.append(cur)
                cur = os.path.dirname(cur)
            except OSError:
                break
    return removed


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("roots", nargs="*", default=["."], help="directories to scan (default: current directory)")
    ap.add_argument("--max-age-days", type=int, default=30,
                    help="delete YouTube API cache files older than this many days (default: 30)")
    ap.add_argument("--dry-run", action="store_true", help="report expired files without deleting anything")
    ap.add_argument("--strip-zips", action="store_true",
                    help="also remove expired raw YouTube API cache files inside .zip archives")
    ap.add_argument("--check", action="store_true",
                    help="check only (implies --dry-run) and exit with status 1 if expired data is found")
    ap.add_argument("--json", action="store_true", help="print machine-readable JSON output")
    args = ap.parse_args()

    dry_run = args.dry_run or args.check
    now = datetime.now(timezone.utc)
    cutoff = now - timedelta(days=args.max_age_days)

    missing_roots = [r for r in args.roots if not os.path.exists(r)]
    if missing_roots:
        sys.exit(f"Path not found: {', '.join(missing_roots)}")

    expired_files, candidate_dirs = scan_filesystem(args.roots, cutoff)
    expired_zips = scan_zips(args.roots, cutoff) if args.strip_zips else []

    deleted_files = 0
    removed_dirs: list[str] = []
    stripped_zip_entries = 0

    if not dry_run:
        for item in expired_files:
            try:
                os.unlink(item["path"])
                deleted_files += 1
            except FileNotFoundError:
                pass
        removed_dirs = prune_empty_dirs(candidate_dirs, args.roots)
        for z in expired_zips:
            stripped_zip_entries += strip_zip_members(z["zip_path"], set(z["expired_members"]))

    summary = {
        "checked_at": now.isoformat(),
        "cutoff": cutoff.isoformat(),
        "max_age_days": args.max_age_days,
        "dry_run": dry_run,
        "expired_files_count": len(expired_files),
        "deleted_files_count": deleted_files,
        "removed_empty_dirs_count": len(removed_dirs),
        "expired_zips_count": len(expired_zips),
        "expired_zip_entries_count": sum(len(z["expired_members"]) for z in expired_zips),
        "stripped_zip_entries_count": stripped_zip_entries,
        "expired_files": expired_files,
        "expired_zips": expired_zips,
    }

    if args.json:
        print(json.dumps(summary, ensure_ascii=False, indent=2))
    else:
        mode = "DRY RUN" if dry_run else "CLEANED"
        print(f"[{mode}] Cutoff: {cutoff.strftime('%Y-%m-%d %H:%M UTC')} (>{args.max_age_days} days)")
        if dry_run:
            print(f"  Expired API cache files: {len(expired_files)}")
            if args.strip_zips:
                print(f"  Expired zip archives / entries: {len(expired_zips)} / {summary['expired_zip_entries_count']}")
        else:
            print(f"  Deleted API cache files: {deleted_files}")
            print(f"  Removed empty directories: {len(removed_dirs)}")
            if args.strip_zips:
                print(f"  Stripped zip archives / entries: {len(expired_zips)} / {stripped_zip_entries}")
        if expired_files:
            dirs_by_age: dict[str, int] = {}
            for item in expired_files:
                d = os.path.dirname(item["path"])
                dirs_by_age[d] = dirs_by_age.get(d, 0) + 1
            for d, count in sorted(dirs_by_age.items())[:25]:
                print(f"    - {d} ({count} files)")
            if len(dirs_by_age) > 25:
                print(f"    ... and {len(dirs_by_age) - 25} more directories")
        if expired_zips:
            for z in expired_zips:
                print(f"    - [zip] {z['zip_path']} ({len(z['expired_members'])} entries)")

    if args.check and (expired_files or expired_zips):
        sys.exit(1)


if __name__ == "__main__":
    main()
