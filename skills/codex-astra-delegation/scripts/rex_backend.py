#!/usr/bin/env python3
"""Rex Server execution adapter for launching, watching, interrupting, and closing Codex blocks."""

from __future__ import annotations

import fcntl
import json
import os
import pathlib
import shlex
import shutil
import signal
import subprocess
from typing import Any

REX_KNOWN_PATHS = (
    "/Applications/Rex.app/Contents/Helpers/Rex Server.rex/Contents/MacOS/rex",
    str(pathlib.Path.home() / ".local/bin/rex"),
    "/opt/homebrew/bin/rex",
    "/usr/local/bin/rex",
)


def _is_exact_case_executable(path: pathlib.Path) -> bool:
    """Reject case-insensitive APFS matches against the macOS GUI binary 'Rex'."""
    if not path.is_file() or not os.access(path, os.X_OK):
        return False
    try:
        entries = os.listdir(path.parent)
    except OSError:
        return False
    if path.name not in entries:
        return False
    resolved = path.resolve()
    if resolved.parent.name == "MacOS" and resolved.parent.parent.parent.name == "Rex.app":
        return False
    return True


def resolve_rex_bin(rex_bin: str | None = None) -> str | None:
    """Resolve the Rex CLI executable without matching the GUI app bundle binary."""
    candidates: list[str] = []
    if rex_bin:
        candidates.append(rex_bin)
    which_hit = shutil.which(rex_bin or "rex")
    if which_hit:
        candidates.append(which_hit)
    candidates.extend(REX_KNOWN_PATHS)
    for raw in candidates:
        candidate = pathlib.Path(raw).expanduser()
        if _is_exact_case_executable(candidate):
            return str(candidate)
    return None


def _run_rex(
    resolved_rex: str,
    args: list[str],
    *,
    server: str | None = None,
    timeout: float | None = 15.0,
) -> subprocess.CompletedProcess[str]:
    cmd = [resolved_rex]
    if server:
        cmd.extend(["-S", server])
    cmd.extend(args)
    return subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, check=False)


def check_rex_health(resolved_rex: str, *, server: str | None = None) -> dict[str, Any]:
    """Query `rex whoami --json` to verify Rex server connectivity."""
    try:
        proc = _run_rex(resolved_rex, ["whoami", "--json"], server=server, timeout=10.0)
    except (OSError, subprocess.TimeoutExpired) as exc:
        return {"connected": False, "error": str(exc), "whoami": None}
    if proc.returncode != 0:
        err = (proc.stderr or proc.stdout).strip() or f"rex whoami exited with {proc.returncode}"
        return {"connected": False, "error": err, "whoami": None}
    try:
        return {"connected": True, "error": None, "whoami": json.loads(proc.stdout)}
    except json.JSONDecodeError as exc:
        return {"connected": False, "error": f"Malformed rex whoami JSON: {exc}", "whoami": None}


def ensure_rex_session(
    *,
    resolved_rex: str,
    session_target: str,
    workdir: pathlib.Path,
    lock_dir: pathlib.Path,
    server: str | None = None,
) -> str:
    """Find or atomically create the target Rex session by ID or label."""
    lock_dir.mkdir(parents=True, exist_ok=True)
    lock_path = lock_dir / "rex_session.lock"
    with open(lock_path, "a+", encoding="utf-8") as handle:
        fcntl.flock(handle.fileno(), fcntl.LOCK_EX)
        try:
            try:
                listed = _run_rex(resolved_rex, ["ls", "--json"], server=server, timeout=10.0)
            except (OSError, subprocess.TimeoutExpired) as exc:
                raise RuntimeError(f"rex ls timed out or failed: {exc}") from exc
            if listed.returncode != 0:
                raise RuntimeError(f"rex ls failed: {(listed.stderr or listed.stdout).strip()}")
            sessions = (json.loads(listed.stdout or "{}").get("sessions")) or []
            for entry in sessions:
                if isinstance(entry, dict) and entry.get("session_id") == session_target:
                    return str(entry["session_id"])
            for entry in sessions:
                if isinstance(entry, dict) and entry.get("label") == session_target and entry.get("session_id"):
                    return str(entry["session_id"])

            created = _run_rex(
                resolved_rex,
                ["new", session_target, "-c", str(workdir), "--window", "Overview", "--json"],
                server=server,
                timeout=15.0,
            )
            if created.returncode != 0:
                raise RuntimeError(f"rex new '{session_target}' failed: {(created.stderr or created.stdout).strip()}")
            sid = json.loads(created.stdout).get("session_id")
            if not isinstance(sid, str) or not sid:
                raise RuntimeError(f"rex new returned no session_id: {created.stdout}")
            return sid
        finally:
            fcntl.flock(handle.fileno(), fcntl.LOCK_UN)


def write_launcher_script(
    *,
    script_path: pathlib.Path,
    codex_cmd: list[str],
    prompt_path: pathlib.Path,
    events_path: pathlib.Path,
    stderr_path: pathlib.Path,
    append_logs: bool,
    header_label: str,
) -> None:
    """Create a bash pipefail launcher that streams to the Rex pane and persists disk logs."""
    quoted_cmd = " ".join(shlex.quote(token) for token in codex_cmd)
    tee_flag = "-a " if append_logs else ""
    script_body = (
        "#!/usr/bin/env bash\n"
        "set -uo pipefail\n"
        f"printf '=== [Codex Astra via Rex] %s ===\\n' {shlex.quote(header_label)}\n"
        f"{quoted_cmd} < {shlex.quote(str(prompt_path))} "
        f"2> >(tee {tee_flag}{shlex.quote(str(stderr_path))} >&2) "
        f"| tee {tee_flag}{shlex.quote(str(events_path))}\n"
        "rc=${PIPESTATUS[0]}\n"
        "printf '\\n=== [Codex Astra via Rex] exit_code=%s ===\\n' \"$rc\"\n"
        "exit \"$rc\"\n"
    )
    script_path.write_text(script_body, encoding="utf-8")
    script_path.chmod(0o755)


def launch_rex_block(
    *,
    resolved_rex: str,
    rex_session_id: str,
    label: str,
    workdir: pathlib.Path,
    launcher_script: pathlib.Path,
    rex_meta_path: pathlib.Path,
    server: str | None = None,
) -> dict[str, Any]:
    """Open a background Rex window/block running launcher_script and return block metadata immediately."""
    try:
        run_proc = _run_rex(
            resolved_rex,
            [
                "run", "-s", rex_session_id, "-c", str(workdir),
                "--label", label, "--focus=false", "--keep-open", "--json",
                "--", "/usr/bin/env", "bash", str(launcher_script),
            ],
            server=server,
            timeout=20.0,
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise RuntimeError(f"rex run timed out or failed: {exc}") from exc
    if run_proc.returncode != 0:
        raise RuntimeError(f"rex run failed (exit {run_proc.returncode}): {(run_proc.stderr or run_proc.stdout).strip()}")

    created = json.loads(run_proc.stdout)
    block_ids = created.get("block_ids") or []
    if not block_ids:
        raise RuntimeError(f"rex run returned no block_ids: {run_proc.stdout}")
    rex_meta: dict[str, Any] = {
        "rex_session_id": rex_session_id,
        "window_id": str(created.get("window_id") or "") or None,
        "block_id": str(block_ids[0]),
        "label": label,
        "server": server,
        "pane_kept_open": True,
    }
    rex_meta_path.write_text(json.dumps(rex_meta, indent=2), encoding="utf-8")
    return rex_meta


def get_block_process_state(resolved_rex: str, rex_meta: dict[str, Any]) -> dict[str, Any] | None:
    """Query `rex block call process` to determine whether the block child is still running."""
    sid, blk, srv = rex_meta.get("rex_session_id"), rex_meta.get("block_id"), rex_meta.get("server")
    if not sid or not blk:
        return None
    proc_res = _run_rex(resolved_rex, ["block", "call", "-s", str(sid), "-b", str(blk), "process"], server=srv, timeout=5.0)
    if proc_res.returncode != 0 or not proc_res.stdout.strip():
        return None
    try:
        obj = json.loads(proc_res.stdout)
        return obj if isinstance(obj, dict) else None
    except json.JSONDecodeError:
        return None


def wait_rex_block(
    resolved_rex: str,
    rex_meta: dict[str, Any],
    *,
    for_seconds: float | None = None,
) -> tuple[bool, int | None]:
    """Wait for a Rex block (indefinitely or up to for_seconds). Returns (finished, exit_code)."""
    sid, blk, srv = str(rex_meta["rex_session_id"]), str(rex_meta["block_id"]), rex_meta.get("server")
    args = ["wait", "-s", sid, blk, "--json"]
    rpc_timeout: float | None = None
    if for_seconds is not None and for_seconds > 0:
        args.extend(["--for", f"{for_seconds}s"])
        rpc_timeout = for_seconds + 15.0

    wait_proc = _run_rex(resolved_rex, args, server=srv, timeout=rpc_timeout)
    if (wait_proc.stdout or "").strip():
        try:
            payload = json.loads(wait_proc.stdout.strip().splitlines()[-1])
            if isinstance(payload, dict) and isinstance(payload.get("exit_code"), int):
                rc = int(payload["exit_code"])
                rex_meta["wait_exit_code"] = rc
                return True, rc
        except json.JSONDecodeError:
            pass

    proc_state = get_block_process_state(resolved_rex, rex_meta)
    if proc_state is not None:
        last_exit = proc_state.get("last_exit")
        if last_exit is None and ("child" in proc_state or "foreground" in proc_state):
            return False, None
        if isinstance(last_exit, dict) and isinstance(last_exit.get("exit_code"), int):
            rc = int(last_exit["exit_code"])
            rex_meta["wait_exit_code"] = rc
            return True, rc
    if for_seconds is not None and "timed out" in (wait_proc.stderr or "").lower():
        return False, None
    rc = wait_proc.returncode
    rex_meta["wait_exit_code"] = rc
    return True, rc


def interrupt_rex_block(resolved_rex: str, rex_meta: dict[str, Any]) -> tuple[bool, bool]:
    """Stop an active Rex block via ctrl+c (with local SIGTERM fallback). Returns (was_running, confirmed_stopped)."""
    proc_state = get_block_process_state(resolved_rex, rex_meta)
    if proc_state is None or proc_state.get("last_exit") is not None:
        return False, True
    sid, blk, srv = str(rex_meta["rex_session_id"]), str(rex_meta["block_id"]), rex_meta.get("server")
    _run_rex(resolved_rex, ["send-key", "-s", sid, "-b", blk, "ctrl+c"], server=srv, timeout=5.0)
    wait_rex_block(resolved_rex, rex_meta, for_seconds=5.0)
    after_int = get_block_process_state(resolved_rex, rex_meta)
    if after_int is None or after_int.get("last_exit") is not None:
        return True, True
    if not srv:
        target = after_int.get("foreground") or after_int.get("child") or {}
        pid = target.get("pid")
        if isinstance(pid, int) and pid > 1:
            try:
                os.kill(pid, signal.SIGTERM)
            except OSError:
                pass
            wait_rex_block(resolved_rex, rex_meta, for_seconds=4.0)
            after_term = get_block_process_state(resolved_rex, rex_meta)
            return True, (after_term is None or after_term.get("last_exit") is not None)
    return True, False


def close_rex_pane(resolved_rex: str, rex_meta: dict[str, Any], *, server: str | None = None) -> bool:
    """Close a completed or superseded Rex window (or block)."""
    sid, win, blk = rex_meta.get("rex_session_id"), rex_meta.get("window_id"), rex_meta.get("block_id")
    if not sid:
        return False
    args = ["window", "close", "-s", str(sid), str(win)] if win else ["block", "close", "-s", str(sid), str(blk)]
    if _run_rex(resolved_rex, args, server=server, timeout=10.0).returncode == 0:
        rex_meta["pane_kept_open"] = False
        return True
    return False


def inspect_rex_block(resolved_rex: str, rex_meta: dict[str, Any], *, tail_lines: int = 40) -> dict[str, Any]:
    """Query process status and captured terminal tail for an active or preserved Rex block."""
    sid, blk, srv = rex_meta.get("rex_session_id"), rex_meta.get("block_id"), rex_meta.get("server")
    if not sid or not blk:
        return {"available": False}
    process_state = get_block_process_state(resolved_rex, rex_meta)
    captured_tail: list[str] = []
    if tail_lines > 0:
        cap_res = _run_rex(resolved_rex, ["capture", "-s", str(sid), "-b", str(blk), "--trim"], server=srv, timeout=5.0)
        if cap_res.returncode == 0:
            captured_tail = cap_res.stdout.splitlines()[-tail_lines:]
    is_running = bool(process_state and process_state.get("last_exit") is None and "child" in process_state)
    return {
        "available": process_state is not None,
        "running": is_running,
        "rex_session_id": sid,
        "window_id": rex_meta.get("window_id"),
        "block_id": blk,
        "process": process_state,
        "captured_tail": captured_tail,
    }
