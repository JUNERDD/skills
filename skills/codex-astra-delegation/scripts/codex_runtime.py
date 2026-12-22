#!/usr/bin/env python3
"""Runtime primitives for Codex Astra CLI delegation: rate pacing, Git guard, and JSONL parsing."""

from __future__ import annotations

import fcntl
import json
import os
import pathlib
import subprocess
import sys
import tempfile
import time
from typing import Any


class RateLimitError(Exception):
    """Raised when Codex CLI fails repeatedly due to transient HTTP 429 rate limiting."""


HARD_FAILURE_MARKERS = (
    "insufficient_quota", "usage_limit_reached", "subscription_sharing_usage_limit_exceeded",
    "usage_limit", "billing_hard_limit", "quota exceeded",
    "invalid_api_key", "http 401", "401 unauthorized", "not logged in", "authentication failed",
    "model_not_found", "unexpected argument", "unrecognized subcommand", "invalid value",
    "ultrafast",
)

RATE_LIMIT_MARKERS = (
    "429",
    "too many requests",
    "rate_limit",
    "rate limit",
)

TRANSIENT_UPSTREAM_MARKERS = (
    "http 500",
    "http 502",
    "http 503",
    "http 504",
    "502 bad gateway",
    "503 service unavailable",
    "504 gateway timeout",
    "server_error",
    "overloaded",
    "stream disconnected",
    "connection reset",
    "temporarily unavailable",
    "reconnecting...",
)


def default_lock_dir() -> pathlib.Path:
    base = pathlib.Path(os.environ.get("TMPDIR") or tempfile.gettempdir())
    return base / "codex-astra-delegation-locks"


class LaunchRateLimiter:
    """Cross-process launch-timestamp spacer using fcntl.flock and time.monotonic()."""

    def __init__(self, lock_dir: pathlib.Path, min_interval_seconds: float) -> None:
        self.lock_dir = lock_dir
        self.min_interval = max(0.0, float(min_interval_seconds))
        self.lock_file = self.lock_dir / "rate.lock"
        self.state_file = self.lock_dir / "rate_state.json"

    def wait_for_launch_slot(self) -> float:
        """Reserve a launch timestamp across local processes and release the lock immediately."""
        if self.min_interval <= 0.0:
            return 0.0

        self.lock_dir.mkdir(parents=True, exist_ok=True)
        waited = 0.0
        with open(self.lock_file, "a+", encoding="utf-8") as handle:
            fcntl.flock(handle.fileno(), fcntl.LOCK_EX)
            try:
                last_monotonic = self._read_last_monotonic()
                now = time.monotonic()
                # Guard against monotonic clock reset across OS reboot.
                if last_monotonic is not None and 0.0 <= (now - last_monotonic) < self.min_interval:
                    waited = self.min_interval - (now - last_monotonic)
                    time.sleep(waited)
                    now = time.monotonic()
                self._write_last_monotonic(now)
            finally:
                fcntl.flock(handle.fileno(), fcntl.LOCK_UN)
        return round(waited, 4)

    def _read_last_monotonic(self) -> float | None:
        if not self.state_file.exists():
            return None
        try:
            payload = json.loads(self.state_file.read_text(encoding="utf-8"))
            val = payload.get("last_monotonic")
            return float(val) if val is not None else None
        except (OSError, ValueError, TypeError):
            return None

    def _write_last_monotonic(self, timestamp: float) -> None:
        tmp_path = self.state_file.with_suffix(".tmp")
        tmp_path.write_text(
            json.dumps({"last_monotonic": timestamp, "pid": os.getpid()}),
            encoding="utf-8",
        )
        tmp_path.replace(self.state_file)


def _run_git(workdir: pathlib.Path, args: list[str], *, preserve_leading: bool = False) -> tuple[int, str]:
    try:
        proc = subprocess.run(
            ["git", *args],
            cwd=str(workdir),
            capture_output=True,
            text=True,
            check=False,
        )
        out = proc.stdout.rstrip("\r\n") if preserve_leading else proc.stdout.strip()
        return proc.returncode, out
    except OSError:
        return 1, ""


def capture_git_state(workdir: pathlib.Path) -> dict[str, Any]:
    """Capture Git HEAD, branch, worktree topology, and dirty file inventory."""
    rc, inside = _run_git(workdir, ["rev-parse", "--is-inside-work-tree"])
    if rc != 0 or inside != "true":
        return {
            "is_git_repo": False, "git_root": None, "is_linked_worktree": False,
            "head_sha": None, "branch": None, "branch_ref": None, "dirty_source_paths": [],
            "review_artifact_paths": [], "diff_stat": "",
        }

    _, git_root = _run_git(workdir, ["rev-parse", "--show-toplevel"])
    _, git_dir = _run_git(workdir, ["rev-parse", "--git-dir"])
    _, common_dir = _run_git(workdir, ["rev-parse", "--git-common-dir"])
    _, head_sha = _run_git(workdir, ["rev-parse", "HEAD"])
    ref_rc, branch_ref = _run_git(workdir, ["symbolic-ref", "--quiet", "HEAD"])
    b_rc, branch = _run_git(workdir, ["symbolic-ref", "--quiet", "--short", "HEAD"])
    if b_rc != 0 or not branch:
        branch = "DETACHED"
        branch_ref = None
    elif ref_rc != 0 or not branch_ref:
        branch_ref = f"refs/heads/{branch}"

    _, porcelain = _run_git(workdir, ["status", "--porcelain=v1", "--untracked-files=all"], preserve_leading=True)
    dirty_source: list[str] = []
    review_artifacts: list[str] = []
    for raw_line in porcelain.splitlines():
        if len(raw_line) < 4:
            continue
        rel_path = raw_line[3:].strip().strip('"')
        if " -> " in rel_path:
            rel_path = rel_path.split(" -> ", 1)[1].strip('"')
        if rel_path.startswith("tmp/reviews/") or rel_path == "tmp/reviews":
            review_artifacts.append(rel_path)
        else:
            dirty_source.append(rel_path)

    _, diff_stat = _run_git(workdir, ["diff", "--stat", "HEAD"])
    is_linked = False
    if git_dir and common_dir:
        resolved_git = (workdir / git_dir).resolve()
        resolved_common = (workdir / common_dir).resolve()
        is_linked = resolved_git != resolved_common

    return {
        "is_git_repo": True, "git_root": git_root or None, "is_linked_worktree": is_linked,
        "head_sha": head_sha or None, "branch": branch, "branch_ref": branch_ref,
        "dirty_source_paths": dirty_source, "review_artifact_paths": review_artifacts, "diff_stat": diff_stat,
    }


def evaluate_git_boundary(pre: dict[str, Any], post: dict[str, Any]) -> dict[str, Any]:
    """Verify Astra did not mutate Git HEAD or switch branches."""
    if not pre.get("is_git_repo") or not post.get("is_git_repo"):
        return {
            "checked": False, "ok": True, "violation": None,
            "pre_head": pre.get("head_sha"), "post_head": post.get("head_sha"),
            "pre_branch": pre.get("branch"), "post_branch": post.get("branch"),
        }

    violations: list[str] = []
    if pre.get("head_sha") != post.get("head_sha"):
        violations.append(
            f"HEAD mutated from {pre.get('head_sha')} to {post.get('head_sha')}"
        )
    if pre.get("branch") != post.get("branch"):
        violations.append(
            f"Branch switched from {pre.get('branch')} to {post.get('branch')}"
        )

    return {
        "checked": True, "ok": not violations,
        "violation": "; ".join(violations) if violations else None,
        "pre_head": pre.get("head_sha"), "post_head": post.get("head_sha"),
        "pre_branch": pre.get("branch"), "post_branch": post.get("branch"),
    }


def parse_events_file(events_path: pathlib.Path) -> dict[str, Any]:
    """Extract session_id, live progress commentary, active commands, usage, and errors from JSONL."""
    session_id: str | None = None
    event_count = 0
    malformed_lines = 0
    event_types: dict[str, int] = {}
    errors: list[str] = []
    usage: dict[str, Any] | None = None
    last_agent_text: str | None = None
    commentary: list[str] = []
    in_progress_cmds: dict[str, str] = {}
    recent_cmds: list[dict[str, Any]] = []
    touched_files: list[str] = []

    if not events_path.exists():
        return {
            "session_id": None, "event_count": 0, "malformed_lines": 0,
            "event_types": {}, "errors": [], "usage": None, "last_agent_text": None,
            "commentary": [], "active_commands": [], "recent_commands": [], "touched_files": [],
        }

    with open(events_path, "r", encoding="utf-8", errors="replace") as handle:
        for raw in handle:
            stripped = raw.strip()
            if not stripped:
                continue
            try:
                event = json.loads(stripped)
            except json.JSONDecodeError:
                malformed_lines += 1
                continue
            if not isinstance(event, dict):
                continue

            event_count += 1
            ev_type = str(event.get("type") or "unknown")
            event_types[ev_type] = event_types.get(ev_type, 0) + 1

            for key in ("thread_id", "session_id", "conversation_id"):
                candidate = event.get(key)
                if isinstance(candidate, str) and candidate and session_id is None:
                    session_id = candidate

            if isinstance(event.get("usage"), dict):
                usage = event["usage"]

            item = event.get("item")
            if isinstance(item, dict):
                itype = item.get("type")
                iid = str(item.get("id") or "")
                if itype in ("agent_message", "message") and isinstance(item.get("text"), str):
                    if item.get("phase") == "commentary":
                        commentary.append(item["text"])
                    else:
                        last_agent_text = item["text"]
                elif itype == "command_execution":
                    cmd_str = str(item.get("command") or "")
                    if ev_type == "item.started" and iid:
                        in_progress_cmds[iid] = cmd_str
                    elif ev_type == "item.completed":
                        in_progress_cmds.pop(iid, None)
                        recent_cmds.append({"command": cmd_str, "exit_code": item.get("exit_code")})
                elif itype == "file_change":
                    for chg in (item.get("changes") or []):
                        if isinstance(chg, dict) and isinstance(chg.get("path"), str):
                            if chg["path"] not in touched_files:
                                touched_files.append(chg["path"])
                elif itype == "error" and item.get("message"):
                    errors.append(str(item["message"]))

            if ev_type in ("error", "turn.failed", "response.incomplete"):
                err_obj = event.get("error") or event.get("incomplete_details")
                if isinstance(err_obj, dict) and (err_obj.get("message") or err_obj.get("reason")):
                    errors.append(str(err_obj.get("message") or err_obj.get("reason")))
                elif isinstance(err_obj, str):
                    errors.append(err_obj)
                elif event.get("message"):
                    errors.append(str(event["message"]))

    return {
        "session_id": session_id, "event_count": event_count, "malformed_lines": malformed_lines,
        "event_types": event_types, "errors": errors, "usage": usage, "last_agent_text": last_agent_text,
        "commentary": commentary[-6:], "active_commands": list(in_progress_cmds.values()),
        "recent_commands": recent_cmds[-6:], "touched_files": touched_files,
    }


def classify_failure(exit_code: int, event_errors: list[str], stderr_text: str) -> dict[str, Any]:
    """Classify non-zero Codex exit into retriable vs. non-retriable categories."""
    non_reconnect = [e for e in event_errors if not e.lstrip().lower().startswith("reconnecting...")]
    primary_errors = non_reconnect if non_reconnect else event_errors
    combined = "\n".join([*primary_errors, stderr_text]).strip()
    lowered = combined.lower()
    excerpt = combined[:1500] if combined else f"Codex exited with status {exit_code} and no error body."

    if "reasoning_deadline_exceeded" in lowered:
        return {
            "error_kind": "reasoning_deadline_exceeded",
            "retriable": False,
            "is_rate_limit": False,
            "message": excerpt,
        }

    for marker in HARD_FAILURE_MARKERS:
        if marker in lowered:
            return {
                "error_kind": "quota_or_auth_or_config_blocked",
                "retriable": False,
                "is_rate_limit": False,
                "message": excerpt,
            }

    for marker in RATE_LIMIT_MARKERS:
        if marker in lowered:
            return {
                "error_kind": "rate_limit_exceeded",
                "retriable": True,
                "is_rate_limit": True,
                "message": excerpt,
            }

    for marker in TRANSIENT_UPSTREAM_MARKERS:
        if marker in lowered:
            return {
                "error_kind": "transient_upstream_error",
                "retriable": True,
                "is_rate_limit": False,
                "message": excerpt,
            }

    return {
        "error_kind": "cli_execution_error",
        "retriable": False,
        "is_rate_limit": False,
        "message": excerpt,
    }


def write_json_output(payload: dict[str, Any], output_path: pathlib.Path, summary_tag: str = "") -> None:
    """Persist structured output to disk and print a short status line to stdout."""
    try:
        output_path.parent.mkdir(parents=True, exist_ok=True)
        with open(output_path, "w", encoding="utf-8") as handle:
            json.dump(payload, handle, indent=2)
        suffix = f" ({summary_tag})" if summary_tag else ""
        print(f"Success! Data written to: {output_path}{suffix}")
    except (OSError, TypeError) as exc:
        print(f"Error writing output file {output_path}: {exc}", file=sys.stderr)
        sys.exit(1)
