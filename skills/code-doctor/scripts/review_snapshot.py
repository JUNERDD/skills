#!/usr/bin/env python3
"""Read-only Git snapshot, fingerprint, inventory, and index-hazard helper.

Eliminates ad-hoc shell drift across review detection and report-scoped repair
without mutating `.git/index`, refs, stashes, or the working tree.

Subcommands:
  inspect       Resolve baseline/HEAD, canonical `sha256-<hex>` input fingerprint,
                file inventory with physical line counts, unreviewed commits,
                and pre-staged index state. Verify mode compares the original
                baseline and the pre-repair tree against one pinned target.
  tree          Capture a throwaway working-tree + untracked snapshot tree SHA
                for pre-repair and `repair delta` comparisons.
  index-hazard  Detect pre-staged files that have unstaged working-tree edits or
                deletions (`MM`, `AM`, `MD`, `AD`, etc.) requiring a re-stage
                warning before `git commit`.
"""

import argparse
import hashlib
import json
import os
import subprocess
import sys
import tempfile
from contextlib import contextmanager, nullcontext
from pathlib import Path

from review_paths import DEFAULT_EXCLUDES, ReviewPaths


def _run_git(repo, args, env=None, text=True, check=True, stdin=None):
    # Do not let status refresh the real index.
    cmd = ["git", "--no-optional-locks", "-C", str(repo), *args]
    git_env = {**os.environ, **(env or {})}
    # Global pathspec modes can disable exclusion magic or change case sensitivity.
    for mode in ("LITERAL", "GLOB", "NOGLOB", "ICASE"):
        git_env.pop(f"GIT_{mode}_PATHSPECS", None)
    res = subprocess.run(cmd, env=git_env, input=stdin, capture_output=True, text=text)
    if check and res.returncode != 0:
        err = (res.stderr if text else res.stderr.decode("utf-8", errors="replace")).strip()
        raise RuntimeError("git {} failed: {}".format(" ".join(args), err))
    return res


def resolve_repo_root(path_arg):
    res = _run_git(Path(path_arg).resolve(), ["rev-parse", "--show-toplevel"])
    return Path(res.stdout.strip()).resolve()


def physical_line_count(data_bytes):
    """Match wc -l, including its treatment of unterminated last lines."""
    return data_bytes.count(b"\n")


def _seed_index(repo, paths, env):
    """Keep tracked files even under .gitignore, without copying excluded stages."""
    records = _run_git(repo, ["ls-files", "--stage", "-v", "-z", *paths.git], text=False).stdout.split(b"\0")
    # Strip the two-byte status prefix for --index-info. Reapply the flags that
    # protect deliberately absent files and local overrides from git add -A.
    entries = b"\0".join(row[2:] for row in records)
    _run_git(repo, ["update-index", "-z", "--index-info"], env=env, text=False, stdin=entries)
    for flag, tags in (("--skip-worktree", b"Ss"), ("--assume-unchanged", b"hs")):
        names = [row.split(b"\t", 1)[1] for row in records if row and row[0] in tags]
        if names:
            _run_git(repo, ["update-index", flag, "-z", "--stdin"], env=env, text=False, stdin=b"\0".join(names) + b"\0")


@contextmanager
def _scoped_index(repo, paths):
    """Only this index may be updated by snapshot capture or a worktree diff."""
    with tempfile.TemporaryDirectory(prefix="review-snapshot-") as tmp:
        env = {"GIT_INDEX_FILE": str(Path(tmp) / "index")}
        _seed_index(repo, paths, env)
        yield env


def capture_snapshot_tree(repo, excludes=DEFAULT_EXCLUDES):
    """Use the resolved scope, or normalize a direct caller's complete exclusion list."""
    paths = excludes if isinstance(excludes, ReviewPaths) else ReviewPaths(excludes, omit_defaults=True)
    with _scoped_index(repo, paths) as env:
        _run_git(repo, ["add", "-A", *paths.git], env=env)
        return _run_git(repo, ["write-tree"], env=env).stdout.strip()


def resolve_default_base(repo):
    """Resolve an upstream or origin default branch ref for branch/unreviewed-commit checks."""
    sym = _run_git(repo, ["symbolic-ref", "--quiet", "--short", "refs/remotes/origin/HEAD"], check=False)
    if sym.returncode == 0 and sym.stdout.strip():
        return sym.stdout.strip()
    for candidate in ("origin/main", "origin/master", "main", "master"):
        chk = _run_git(repo, ["rev-parse", "--verify", "--quiet", candidate], check=False)
        if chk.returncode == 0:
            return candidate
    return None


def _commits_between(repo, start_ref, end_ref="HEAD", limit=15):
    count_res = _run_git(repo, ["rev-list", "--count", "{}..{}".format(start_ref, end_ref)], check=False)
    if count_res.returncode != 0:
        return {"count": 0, "short_shas": []}
    count = int(count_res.stdout.strip() or "0")
    if count == 0:
        return {"count": 0, "short_shas": []}
    log_res = _run_git(
        repo,
        ["rev-list", "--abbrev-commit", "--max-count={}".format(limit), "{}..{}".format(start_ref, end_ref)],
        check=False,
    )
    shas = [s.strip() for s in log_res.stdout.splitlines() if s.strip()] if log_res.returncode == 0 else []
    return {"count": count, "short_shas": shas}


def _git_blob_lines(repo, rev_and_path):
    res = _run_git(repo, ["show", rev_and_path], text=False, check=False)
    if res.returncode != 0:
        return 0
    return physical_line_count(res.stdout)


def _worktree_bytes(target):
    """Read a symlink as its Git blob (the link text), never its destination."""
    if target.is_symlink():
        return os.fsencode(os.readlink(target))
    return target.read_bytes() if target.is_file() else b""


def collect_index_hazard(repo, touched=(), *, paths=None):
    """Inspect `git status --porcelain=v1 -z` for pre-staged files modified or deleted in working tree."""
    paths = paths or ReviewPaths()
    res = _run_git(repo, ["status", "--porcelain=v1", "-z", "-uno", *paths.git], text=False)
    entries = res.stdout.split(b"\0")
    touched_norm = {Path(p.replace("\\", "/")).as_posix() for p in touched if p}

    staged_files = []
    unstaged_files = []
    hazards = []
    i = 0
    while i < len(entries):
        item = entries[i]
        i += 1
        if not item:
            continue
        xy = item[:2].decode("utf-8", errors="replace")
        path_str = os.fsdecode(item[3:])
        if xy[0] in ("R", "C") and i < len(entries):
            i += 1  # skip source path in -z porcelain v1 rename/copy pair
        x_slot, y_slot = xy[0], xy[1]
        if x_slot not in (" ", "?"):
            staged_files.append(path_str)
        if y_slot not in (" ", "?"):
            unstaged_files.append(path_str)
        if x_slot not in (" ", "?") and y_slot != " ":
            if not touched_norm or path_str in touched_norm:
                hazards.append({"status": xy, "path": path_str})
    return {
        "has_hazard": bool(hazards),
        "hazard_files": hazards,
        "staged_files": sorted(staged_files),
        "unstaged_tracked_files": sorted(unstaged_files),
    }


def _parse_name_status_z(raw_bytes):
    tokens = raw_bytes.split(b"\0")
    items = []
    i = 0
    while i + 1 < len(tokens):
        status_tok = tokens[i].decode("utf-8", errors="replace")
        if not status_tok:
            i += 1
            continue
        code = status_tok[0]
        if code in ("R", "C") and i + 2 < len(tokens):
            old_path = os.fsdecode(tokens[i + 1])
            new_path = os.fsdecode(tokens[i + 2])
            i += 3
            items.append((new_path, "renamed", old_path))
        else:
            path = os.fsdecode(tokens[i + 1])
            i += 2
            status_map = {"M": "modified", "A": "added", "D": "deleted", "T": "modified"}
            items.append((path, status_map.get(code, "modified"), path))
    return items


def pin_revision(repo, ref, option, *, tree=False):
    """Resolve tags and refs without falling back to HEAD on missing input."""
    if not ref or not ref.strip():
        raise RuntimeError("{} is required for snapshot comparison.".format(option))
    spec = ref.strip() + ("^{tree}" if tree else "^{}")
    rev = _run_git(repo, ["rev-parse", "--verify", "--quiet", "--end-of-options", spec], check=False)
    oid = rev.stdout.strip()
    if rev.returncode or (
        not tree and _run_git(repo, ["cat-file", "-t", oid]).stdout.strip() not in ("tree", "commit")
    ):
        raise RuntimeError("{} {!r} is unavailable or is not a commit or tree.".format(option, ref))
    return oid


def _repair_trees(repo, pre_snapshot, cur_snapshot, paths):
    before = pin_revision(repo, pre_snapshot, "--pre-snapshot", tree=True)
    current = (
        capture_snapshot_tree(repo, paths)
        if cur_snapshot is None
        else pin_revision(repo, cur_snapshot, "--cur-snapshot", tree=True)
    )

    return before, current


def verify_snapshots(repo, base, pre_snapshot, cur_snapshot=None, *, exclude=(), prior_head=None):
    """Compare A→C and B→C without recapturing the worktree between comparisons."""
    repo = resolve_repo_root(repo)
    paths = ReviewPaths(exclude)
    original = pin_revision(repo, base, "--base")
    before, current = _repair_trees(repo, pre_snapshot, cur_snapshot, paths)
    return {
        "original_baseline": original,
        "pre_repair_snapshot": before,
        "current_snapshot": current,
        "cumulative": _inspect(repo, "cumulative", paths, original, current, prior_head),
        "repair": _inspect(repo, "repair-delta", paths, before, current, prior_head),
    }


def inspect_snapshot(repo, args):
    if args.mode == "verify":
        if args.no_default_exclude:
            raise RuntimeError("--mode verify always excludes tmp/reviews.")
        if args.end:
            raise RuntimeError("Use --cur-snapshot for --mode verify. --end applies to --mode range.")
        return verify_snapshots(
            repo, args.base, args.pre_snapshot, args.cur_snapshot, exclude=args.exclude, prior_head=args.prior_head
        )
    paths = ReviewPaths(args.exclude, args.no_default_exclude)
    if args.mode == "repair-delta":
        base, end = _repair_trees(repo, args.pre_snapshot, args.cur_snapshot, paths)
    else:
        base, end = args.base, args.end
    return _inspect(repo, args.mode, paths, base, end, args.prior_head)


def _inspect(repo, mode, paths, base, end, prior_head):
    head_res = _run_git(repo, ["rev-parse", "HEAD"], check=False)
    reviewed_head = head_res.stdout.strip() if head_res.returncode == 0 else "UNBORN"

    include_untracked = False
    target_tree_or_worktree = "worktree"

    if mode == "branch":
        base_ref = base or resolve_default_base(repo)
        if not base_ref:
            raise RuntimeError("Could not resolve a default base branch; pass --base explicitly.")
        mb_res = _run_git(repo, ["merge-base", "HEAD", base_ref])
        baseline = mb_res.stdout.strip()
        diff_target_args = [baseline]
        reviewed_target = "current working tree plus untracked non-ignored files"
        include_untracked = True
    elif mode == "range":
        if not base:
            raise RuntimeError("--base is required for --mode range.")
        start_sha = pin_revision(repo, base, "--base")
        end_sha = pin_revision(repo, end or "HEAD", "--end")
        baseline = start_sha
        reviewed_head = end_sha
        diff_target_args = ["{}..{}".format(start_sha, end_sha)]
        reviewed_target = "commit range end ({})".format(end_sha[:12])
        target_tree_or_worktree = end_sha
    elif mode == "uncommitted":
        baseline = reviewed_head
        diff_target_args = ["HEAD"]
        reviewed_target = "current working tree plus untracked non-ignored files"
        include_untracked = True
    elif mode == "staged":
        baseline = reviewed_head
        diff_target_args = ["--cached", "HEAD"]
        reviewed_target = "staged index"
        target_tree_or_worktree = "index"
    elif mode in ("repair-delta", "cumulative"):
        baseline = base
        diff_target_args = [base, end]
        reviewed_target = "current snapshot tree ({})".format(end[:12])
        target_tree_or_worktree = end
    else:
        raise RuntimeError("Unsupported mode: {}".format(mode))

    # Worktree diff can refresh the entire index after a stat-only change, even
    # with optional locks disabled. Disabling refresh also creates false M rows
    # in --name-status. Keep Git's content check inside the scoped index.
    worktree = target_tree_or_worktree == "worktree"
    index = _scoped_index(repo, paths) if worktree else nullcontext()
    diff = ["diff", "--no-ext-diff", "--no-textconv"]
    if worktree:
        diff = ["-c", "diff.autoRefreshIndex=true", *diff]
    with index as env:
        raw_diff = _run_git(repo, [*diff, "--binary", *diff_target_args, *paths.git], env=env, text=False).stdout
        name_status_raw = _run_git(
            repo, [*diff, "--name-status", "-z", "-M", *diff_target_args, *paths.git], env=env, text=False
        ).stdout
    tracked_changes = _parse_name_status_z(name_status_raw)

    untracked_paths = []
    out_of_index_untracked = []
    if include_untracked or mode == "staged":
        ls_raw = _run_git(repo, ["ls-files", "-z", "--others", "--exclude-standard", *paths.git], text=False).stdout
        untracked_paths = sorted(os.fsdecode(p) for p in ls_raw.split(b"\0") if p)
        if mode == "staged":
            out_of_index_untracked, untracked_paths = untracked_paths, []

    digest = hashlib.sha256()
    digest.update(raw_diff)
    untracked_lines = {}
    for rel_p in untracked_paths:
        target = repo / rel_p
        f_bytes = _worktree_bytes(target)
        untracked_lines[rel_p] = physical_line_count(f_bytes)
        f_hash = hashlib.sha256(f_bytes).hexdigest()
        if target.is_symlink():
            digest.update(b"\0SYMLINK")
        digest.update(os.fsencode("\0UNTRACKED\0{}\0{}\n".format(rel_p, f_hash)))
    fingerprint = "sha256-{}".format(digest.hexdigest())

    files_inventory = []
    for path, status, old_path in tracked_changes:
        base_lines = 0 if status == "added" else _git_blob_lines(repo, "{}:{}".format(baseline, old_path))
        if status == "deleted":
            cur_lines = 0
        elif target_tree_or_worktree == "worktree":
            cur_lines = physical_line_count(_worktree_bytes(repo / path))
        elif target_tree_or_worktree == "index":
            # An explicit stage keeps a literal path like 0:private/key unambiguous.
            cur_lines = _git_blob_lines(repo, ":0:{}".format(path))
        else:
            cur_lines = _git_blob_lines(repo, "{}:{}".format(target_tree_or_worktree, path))
        files_inventory.append(
            {
                "path": path,
                "status": status,
                "baseline_lines": base_lines,
                "current_lines": cur_lines,
            }
        )

    for rel_p in untracked_paths:
        files_inventory.append(
            {
                "path": rel_p,
                "status": "untracked",
                "baseline_lines": 0,
                "current_lines": untracked_lines[rel_p],
            }
        )
    files_inventory.sort(key=lambda item: item["path"])

    index_state = collect_index_hazard(repo, paths=paths)
    staged_equals_head = (
        mode in ("uncommitted", "staged")
        and bool(index_state["staged_files"])
        and not index_state["unstaged_tracked_files"]
        and not untracked_paths
        and not out_of_index_untracked
    )

    unreviewed_ahead_of_base = {"base_ref": None, "merge_base": None, "count": 0, "short_shas": []}
    if mode in ("uncommitted", "staged") and reviewed_head != "UNBORN":
        ref = base or resolve_default_base(repo)
        if ref:
            mb = _run_git(repo, ["merge-base", "HEAD", ref], check=False)
            if mb.returncode == 0 and mb.stdout.strip():
                merge_base = mb.stdout.strip()
                ahead = _commits_between(repo, merge_base, "HEAD")
                unreviewed_ahead_of_base = {
                    "base_ref": ref,
                    "merge_base": merge_base,
                    "count": ahead["count"],
                    "short_shas": ahead["short_shas"],
                }

    unreviewed_since_prior = None
    if prior_head and reviewed_head != "UNBORN":
        unreviewed_since_prior = _commits_between(repo, prior_head.strip(), "HEAD")

    result = {
        "repository_root": str(repo),
        "mode": mode,
        "resolved_baseline": baseline,
        "reviewed_head": reviewed_head,
        "reviewed_target": reviewed_target,
        "input_fingerprint": fingerprint,
        "changed_files_count": len(files_inventory),
        "changed_files": files_inventory,
        "excluded_prefixes": paths.prefixes,
        "staged_equals_uncommitted": staged_equals_head,
        "index_state": index_state,
        "untracked_files": untracked_paths,
        "out_of_index_untracked_files": out_of_index_untracked,
        "unreviewed_commits_ahead_of_base": unreviewed_ahead_of_base,
    }
    if mode == "repair-delta":
        result["repair_delta_trees"] = {"pre_repair_snapshot": baseline, "current_snapshot": target_tree_or_worktree}
    if unreviewed_since_prior is not None:
        result["unreviewed_commits_since_prior_report"] = unreviewed_since_prior
    return result


def build_parser():
    parser = argparse.ArgumentParser(description="Read-only Git snapshot, fingerprint, and index-hazard helper.")
    sub = parser.add_subparsers(dest="command", required=True)

    p_tree = sub.add_parser("tree", help="Capture a throwaway working-tree + untracked snapshot tree SHA.")
    p_tree.add_argument("--repo", default=".", help="Repository path (default: current directory)")
    p_tree.add_argument("--json", action="store_true", help="Output JSON object instead of plain tree SHA")
    p_tree.add_argument("--exclude", action="append", help="Repository-relative prefix to omit (repeatable)")

    p_insp = sub.add_parser("inspect", help="Compute canonical input fingerprint, file inventory, and scope notices.")
    p_insp.add_argument("--repo", default=".", help="Repository path (default: current directory)")
    p_insp.add_argument(
        "--mode",
        choices=("branch", "range", "uncommitted", "staged", "repair-delta", "verify"),
        default="uncommitted",
        help="Change-set resolution mode",
    )
    p_insp.add_argument("--base", help="Original baseline A (verify), base branch, or range start commit")
    p_insp.add_argument("--end", help="Range end commit for --mode range (default: HEAD)")
    p_insp.add_argument("--pre-snapshot", help="Pre-repair tree B for verify or repair-delta")
    p_insp.add_argument("--cur-snapshot", help="Current tree C for verify or repair-delta (default: capture once)")
    p_insp.add_argument("--prior-head", help="Optional prior report Reviewed HEAD SHA to list newly committed commits")
    p_insp.add_argument("--exclude", action="append", default=[], help="Repository-relative prefix to exclude (repeatable)")
    p_insp.add_argument("--no-default-exclude", action="store_true", help="Include tmp/reviews in the diff and inventory")

    p_haz = sub.add_parser("index-hazard", help="Check whether pre-staged files have unstaged working-tree edits/deletions.")
    p_haz.add_argument("--repo", default=".", help="Repository path (default: current directory)")
    p_haz.add_argument("--exclude", action="append", help="Repository-relative prefix to exclude (repeatable)")
    p_haz.add_argument("--touched", action="append", default=[], help="Optional repository-relative path filter (repeatable)")
    return parser


def main(argv=None):
    parser = build_parser()
    args = parser.parse_args(argv if argv is not None else sys.argv[1:])
    try:
        repo = resolve_repo_root(args.repo)
        if args.command == "tree":
            sha = capture_snapshot_tree(repo, ReviewPaths(args.exclude))
            if args.json:
                print(json.dumps({"snapshot_tree": sha}, indent=2))
            else:
                print(sha)
            return 0
        if args.command == "inspect":
            print(json.dumps(inspect_snapshot(repo, args), indent=2))
            return 0
        if args.command == "index-hazard":
            print(json.dumps(collect_index_hazard(repo, args.touched, paths=ReviewPaths(args.exclude)), indent=2))
            return 0
    except (RuntimeError, OSError, ValueError) as exc:
        print("[ERROR] {}".format(exc), file=sys.stderr)
        return 2
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
