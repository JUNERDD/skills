#!/usr/bin/env python3
"""Bounded turn-level diff summaries and one-click inspect hints for Codex delegation."""

from __future__ import annotations

import os
import pathlib
import shlex
import shutil
import subprocess
import tempfile
from typing import Any


def _run_git(workdir: pathlib.Path, args: list[str]) -> tuple[int, str]:
    try:
        proc = subprocess.run(
            ["git", *args],
            cwd=str(workdir),
            capture_output=True,
            text=True,
            errors="replace",
            check=False,
        )
        return proc.returncode, proc.stdout
    except OSError:
        return 1, ""


def _count_file_lines(path: pathlib.Path) -> tuple[int, bool]:
    try:
        raw = path.read_bytes()
    except OSError:
        return 0, False
    if b"\x00" in raw[:4096]:
        return 0, True
    text = raw.decode("utf-8", errors="replace")
    return len(text.splitlines()), False


def build_diff_summary(
    workdir: pathlib.Path,
    pre_git: dict[str, Any] | None,
    post_git: dict[str, Any] | None,
    *,
    max_diff_lines: int = 120,
) -> dict[str, Any]:
    """Compute bounded per-file numstat and unified diff preview for attributable worker edits."""
    if not workdir.is_dir() or not (post_git or {}).get("is_git_repo"):
        return {
            "attributable_file_count": 0,
            "total_added": 0,
            "total_removed": 0,
            "files": [],
            "preview_patch": "",
            "preview_truncated": False,
        }

    pre_dirty = set((pre_git or {}).get("dirty_source_paths") or [])
    post_dirty = list((post_git or {}).get("dirty_source_paths") or [])
    attributable = [p for p in post_dirty if p not in pre_dirty]
    if not attributable:
        return {
            "attributable_file_count": 0,
            "total_added": 0,
            "total_removed": 0,
            "files": [],
            "preview_patch": "",
            "preview_truncated": False,
        }

    rc_untracked, untracked_out = _run_git(workdir, ["ls-files", "--others", "--exclude-standard"])
    untracked_set = set(untracked_out.splitlines()) if rc_untracked == 0 else set()
    tracked_attr = [p for p in attributable if p not in untracked_set]
    untracked_attr = [p for p in attributable if p in untracked_set]

    numstat_map: dict[str, tuple[int, int, bool]] = {}
    if tracked_attr:
        rc_ns, ns_out = _run_git(workdir, ["diff", "--numstat", "HEAD", "--", *tracked_attr])
        if rc_ns == 0:
            for line in ns_out.splitlines():
                parts = line.split("\t", 2)
                if len(parts) != 3:
                    continue
                add_s, rem_s, rel = parts
                if add_s == "-" or rem_s == "-":
                    numstat_map[rel] = (0, 0, True)
                else:
                    numstat_map[rel] = (int(add_s), int(rem_s), False)

    files: list[dict[str, Any]] = []
    total_added = 0
    total_removed = 0
    for rel in attributable:
        if rel in untracked_set:
            added, is_bin = _count_file_lines(workdir / rel)
            removed = 0
            status = "untracked"
        else:
            added, removed, is_bin = numstat_map.get(rel, (0, 0, False))
            status = "deleted" if not (workdir / rel).exists() else "modified"
        total_added += added
        total_removed += removed
        files.append({
            "path": rel,
            "status": status,
            "added": added,
            "removed": removed,
            "binary": is_bin,
        })

    patch_lines: list[str] = []
    truncated = False
    budget = max(0, int(max_diff_lines))
    if budget > 0 and tracked_attr:
        rc_diff, diff_out = _run_git(workdir, ["diff", "--no-color", "-U3", "HEAD", "--", *tracked_attr])
        if rc_diff == 0 and diff_out:
            raw_lines = diff_out.splitlines()
            if len(raw_lines) > budget:
                patch_lines.extend(raw_lines[:budget])
                truncated = True
            else:
                patch_lines.extend(raw_lines)

    if budget > len(patch_lines) and untracked_attr:
        for rel in untracked_attr:
            remaining = budget - len(patch_lines)
            if remaining <= 2:
                truncated = True
                break
            target = workdir / rel
            _, is_bin = _count_file_lines(target)
            if is_bin or not target.is_file():
                patch_lines.append(f"+++ new binary file: {rel}")
                continue
            body_lines = target.read_text(encoding="utf-8", errors="replace").splitlines()
            patch_lines.append(f"+++ new file: {rel} ({len(body_lines)} lines)")
            take = min(len(body_lines), remaining - 1)
            patch_lines.extend(f"+{ln}" for ln in body_lines[:take])
            if take < len(body_lines):
                truncated = True
                break

    return {
        "attributable_file_count": len(files),
        "total_added": total_added,
        "total_removed": total_removed,
        "files": files,
        "preview_patch": "\n".join(patch_lines),
        "preview_truncated": truncated,
    }


def capture_worktree_tree_sha(workdir: pathlib.Path) -> str | None:
    """Create a non-destructive Git tree snapshot of tracked + untracked files (excluding tmp/reviews)."""
    if not workdir.is_dir():
        return None
    rc_top, top_out = _run_git(workdir, ["rev-parse", "--show-toplevel"])
    if rc_top != 0 or not top_out.strip():
        return None
    repo_root = pathlib.Path(top_out.strip())
    rc_idx, idx_out = _run_git(repo_root, ["rev-parse", "--git-path", "index"])
    real_index = (repo_root / idx_out.strip()) if (rc_idx == 0 and idx_out.strip()) else None

    with tempfile.TemporaryDirectory(prefix="astra-snap-") as tmp_dir:
        tmp_index = pathlib.Path(tmp_dir) / "index"
        if real_index and real_index.is_file():
            shutil.copy2(real_index, tmp_index)
        env = os.environ.copy()
        env["GIT_INDEX_FILE"] = str(tmp_index)
        add_proc = subprocess.run(
            ["git", "add", "-A"],
            cwd=str(repo_root), env=env, capture_output=True, text=True, check=False,
        )
        if add_proc.returncode != 0:
            return None
        subprocess.run(
            ["git", "rm", "-rf", "--cached", "--ignore-unmatch", "--", "tmp/reviews"],
            cwd=str(repo_root), env=env, capture_output=True, text=True, check=False,
        )
        wt_proc = subprocess.run(
            ["git", "write-tree"],
            cwd=str(repo_root), env=env, capture_output=True, text=True, check=False,
        )
        sha = wt_proc.stdout.strip()
        return sha if (wt_proc.returncode == 0 and sha) else None


def compute_rework_convergence(
    workdir: pathlib.Path,
    *,
    pre_rework_tree_sha: str | None,
    post_rework_tree_sha: str | None,
    pre_rework_dirty_paths: list[str],
    thermo_pulse: dict[str, Any] | None,
    net_line_warn_threshold: int = 80,
) -> dict[str, Any]:
    """Measure rework scope growth and emit convergence vs. widening_warning telemetry."""
    touched: list[str] = []
    added = 0
    removed = 0
    if pre_rework_tree_sha and post_rework_tree_sha and workdir.is_dir():
        rc, out = _run_git(workdir, ["diff", "--numstat", pre_rework_tree_sha, post_rework_tree_sha])
        if rc == 0:
            for line in out.splitlines():
                parts = line.split("\t", 2)
                if len(parts) != 3:
                    continue
                add_s, rem_s, rel = parts
                if rel.startswith("tmp/reviews/") or rel == "tmp/reviews":
                    continue
                touched.append(rel)
                if add_s != "-" and rem_s != "-":
                    added += int(add_s)
                    removed += int(rem_s)

    pre_set = set(pre_rework_dirty_paths)
    newly_widened = [p for p in touched if p not in pre_set]
    net_delta = added - removed
    reasons: list[str] = []
    if newly_widened:
        reasons.append(f"widened_into_new_files ({len(newly_widened)})")
    if net_delta > net_line_warn_threshold:
        reasons.append(f"net_line_expansion_over_{net_line_warn_threshold} (+{net_delta})")
    if isinstance(thermo_pulse, dict) and thermo_pulse.get("status") == "drift_suspected":
        reasons.append("structural_drift_in_rework")

    rescan_hint = (
        f"Diff: repair delta | Base Branch: {pre_rework_tree_sha}"
        if pre_rework_tree_sha
        else None
    )
    return {
        "pre_rework_tree_sha": pre_rework_tree_sha,
        "post_rework_tree_sha": post_rework_tree_sha,
        "rework_touched_files": touched,
        "newly_widened_files": newly_widened,
        "rework_added_lines": added,
        "rework_removed_lines": removed,
        "net_lines_delta": net_delta,
        "convergence_signal": "widening_warning" if reasons else "converging",
        "widening_reasons": reasons,
        "recommended_rescan": rescan_hint,
    }


def build_inspect_hints(
    workdir: pathlib.Path,
    rex_meta: dict[str, Any] | None,
    session_id: str | None,
    *,
    pre_rework_tree_sha: str | None = None,
    post_rework_tree_sha: str | None = None,
) -> dict[str, str | None]:
    """Return copy-pasteable commands to inspect the worktree diff, Rex pane, or Codex session."""
    wd_q = shlex.quote(str(workdir))
    rex_capture: str | None = None
    if isinstance(rex_meta, dict) and rex_meta.get("rex_session_id") and rex_meta.get("block_id"):
        srv = f"-S {shlex.quote(str(rex_meta['server']))} " if rex_meta.get("server") else ""
        rex_capture = (
            f"rex {srv}capture -s {shlex.quote(str(rex_meta['rex_session_id']))} "
            f"-b {shlex.quote(str(rex_meta['block_id']))} --trim"
        )
    codex_resume = f"cd {wd_q} && codex resume {shlex.quote(session_id)}" if session_id else None
    delta_diff = (
        f"git -C {wd_q} diff {pre_rework_tree_sha} {post_rework_tree_sha}"
        if pre_rework_tree_sha and post_rework_tree_sha
        else None
    )
    return {
        "git_status_cmd": f"git -C {wd_q} status --short",
        "git_diff_cmd": f"git -C {wd_q} diff HEAD",
        "rework_delta_diff_cmd": delta_diff,
        "rex_capture_cmd": rex_capture,
        "codex_resume_cmd": codex_resume,
    }
