#!/usr/bin/env python3
"""Turn state persistence and post-completion finalization for Rex-hosted Codex Astra runs."""

from __future__ import annotations

import json
import pathlib
import sys
import time
from typing import Any

from codex_concurrency import ActiveSlotRegistry, default_max_concurrent
from codex_diff import (
    build_diff_summary,
    build_inspect_hints,
    capture_worktree_tree_sha,
    compute_rework_convergence,
)
from codex_runtime import (
    capture_git_state,
    classify_failure,
    default_lock_dir,
    evaluate_git_boundary,
    parse_events_file,
    write_json_output,
)
from rex_backend import close_rex_pane
from thermo_pulse import compute_thermo_pulse


def load_active_turn(run_dir: pathlib.Path) -> dict[str, Any] | None:
    active_file = run_dir / "active_turn.json"
    if not active_file.is_file():
        return None
    try:
        data = json.loads(active_file.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else None
    except (OSError, json.JSONDecodeError):
        return None


def save_active_turn(turn_state: dict[str, Any]) -> pathlib.Path:
    active_file = pathlib.Path(turn_state["run_dir"]) / "active_turn.json"
    active_file.write_text(json.dumps(turn_state, indent=2), encoding="utf-8")
    return active_file


def build_initial_turn_state(
    *,
    mode: str,
    lane: str,
    role: str,
    contracts: list[str],
    intentional_changes: list[str],
    recovery_baseline: dict[str, Any] | None,
    round_num: int,
    steer_seq: int,
    suffix: str,
    run_dir: pathlib.Path,
    workdir: pathlib.Path,
    lock_dir: pathlib.Path,
    max_concurrent: int,
    max_diff_lines: int,
    model: str,
    effort: str,
    sandbox: str,
    keep_pane: str,
    rex_session: str,
    rex_server: str | None,
    pre_git: dict[str, Any],
    target_sid: str | None,
    events_path: pathlib.Path,
    stderr_path: pathlib.Path,
    last_msg_path: pathlib.Path,
    rex_meta_path: pathlib.Path,
) -> dict[str, Any]:
    """Construct canonical active_turn.json state, capturing pre-rework tree SHA on resume turns."""
    pre_rework_tree = capture_worktree_tree_sha(workdir) if mode == "resume" else None
    return {
        "mode": mode, "lane": lane, "subtask_role": role,
        "assigned_contract_versions": contracts, "intentional_changes": intentional_changes,
        "recovery_baseline": recovery_baseline, "rework_round": round_num, "steer_seq": steer_seq,
        "suffix": suffix, "run_dir": str(run_dir), "workdir": str(workdir), "lock_dir": str(lock_dir),
        "max_concurrent": max_concurrent, "max_diff_lines": max_diff_lines,
        "model": model, "effort": effort, "sandbox": sandbox, "keep_pane": keep_pane,
        "rex_session": rex_session, "rex_server": rex_server, "pre_git": pre_git,
        "pre_rework_tree_sha": pre_rework_tree,
        "pre_rework_dirty_paths": list(pre_git.get("dirty_source_paths") or []) if mode == "resume" else [],
        "started_epoch": time.time(), "session_id": None if mode == "fork" else target_sid,
        "forked_from_session_id": target_sid if mode == "fork" else None,
        "events_path": str(events_path), "stderr_path": str(stderr_path),
        "last_msg_path": str(last_msg_path), "rex_meta_path": str(rex_meta_path), "finalized": False,
    }


def fail_early(output_path: pathlib.Path, mode: str, round_num: int, message: str) -> int:
    write_json_output(
        {
            "mode": mode,
            "backend": "rex",
            "state": "finished",
            "rework_round": round_num,
            "status": "input_validation_error",
            "session_id": None,
            "error": {"error_kind": "input_validation_error", "retriable": False, "message": message},
        },
        output_path,
        "status=input_validation_error",
    )
    print(message, file=sys.stderr)
    return 1


def read_executor_report(
    last_msg_path: pathlib.Path,
    events_summary: dict[str, Any],
) -> tuple[dict[str, Any] | None, str]:
    raw_last = ""
    if last_msg_path.is_file():
        raw_last = last_msg_path.read_text(encoding="utf-8", errors="replace").strip()
    elif events_summary.get("last_agent_text"):
        raw_last = str(events_summary["last_agent_text"]).strip()
    if not raw_last:
        return None, ""
    try:
        candidate = json.loads(raw_last)
        if isinstance(candidate, dict):
            return candidate, raw_last
    except json.JSONDecodeError:
        pass
    return None, raw_last


def resolve_outcome(
    failure_info: dict[str, Any] | None,
    git_boundary: dict[str, Any],
    parsed_report: dict[str, Any] | None,
) -> tuple[str, int]:
    if failure_info is not None:
        return str(failure_info["error_kind"]), 1
    if not git_boundary["ok"]:
        return "git_boundary_violation", 1
    if parsed_report and parsed_report.get("status") in ("completed", "blocked", "failed"):
        st = str(parsed_report["status"])
        return st, (1 if st == "failed" else 0)
    return "completed", 0


def finalize_completed_turn(
    *,
    turn_state: dict[str, Any],
    exit_rc: int,
    resolved_rex: str,
    output_path: pathlib.Path,
    attempts_used: int = 1,
    rate_wait_seconds: float = 0.0,
    override_failure: dict[str, Any] | None = None,
    max_diff_lines: int | None = None,
) -> int:
    """Verify Git HEAD boundary, parse schema output, release slot, clean up Rex pane, and write result.json."""
    workdir = pathlib.Path(turn_state["workdir"])
    events_path = pathlib.Path(turn_state["events_path"])
    stderr_path = pathlib.Path(turn_state["stderr_path"])
    last_msg_path = pathlib.Path(turn_state["last_msg_path"])
    rex_meta_path = pathlib.Path(turn_state["rex_meta_path"])
    rex_meta = json.loads(rex_meta_path.read_text(encoding="utf-8")) if rex_meta_path.is_file() else {}
    rex_meta["wait_exit_code"] = exit_rc

    lock_dir_raw = turn_state.get("lock_dir")
    lock_dir = pathlib.Path(lock_dir_raw) if isinstance(lock_dir_raw, str) and lock_dir_raw else default_lock_dir()
    ActiveSlotRegistry(lock_dir, int(turn_state.get("max_concurrent", default_max_concurrent()))).release(
        str(turn_state["run_dir"])
    )

    events_summary = parse_events_file(events_path)
    session_id = events_summary.get("session_id") or turn_state.get("session_id")
    failure_info = override_failure
    if failure_info is None and exit_rc != 0:
        stderr_text = stderr_path.read_text(encoding="utf-8", errors="replace") if stderr_path.exists() else ""
        failure_info = classify_failure(exit_rc, events_summary.get("errors", []), stderr_text)

    post_git = capture_git_state(workdir)
    git_boundary = evaluate_git_boundary(turn_state["pre_git"], post_git)
    parsed_report, raw_last = read_executor_report(last_msg_path, events_summary)
    status, final_code = resolve_outcome(failure_info, git_boundary, parsed_report)

    pre_dirty = set(turn_state["pre_git"].get("dirty_source_paths") or [])
    post_dirty = list(post_git.get("dirty_source_paths") or [])
    attributable_paths = [p for p in post_dirty if p not in pre_dirty]
    preserved_unrelated = [p for p in post_dirty if p in pre_dirty]

    assigned_contracts = list(turn_state.get("assigned_contract_versions") or [])
    consumed_contracts = list((parsed_report or {}).get("consumed_contracts") or [])
    unconfirmed_contracts = [c for c in assigned_contracts if c not in consumed_contracts]
    lane = str(turn_state.get("lane") or "full")
    # Never skip structural drift checks on post-review resume turns.
    pulse = (
        {"enabled": False, "status": "skipped_fast_lane", "steer_candidates_count": 0}
        if (lane == "fast" and turn_state.get("mode") != "resume")
        else compute_thermo_pulse(workdir=workdir, pre_git=turn_state.get("pre_git"), live_git=post_git)
    )
    rework_convergence: dict[str, Any] | None = None
    pre_rework_sha = turn_state.get("pre_rework_tree_sha")
    post_rework_sha: str | None = None
    if turn_state.get("mode") == "resume":
        post_rework_sha = capture_worktree_tree_sha(workdir)
        rework_convergence = compute_rework_convergence(
            workdir,
            pre_rework_tree_sha=pre_rework_sha,
            post_rework_tree_sha=post_rework_sha,
            pre_rework_dirty_paths=list(turn_state.get("pre_rework_dirty_paths") or []),
            thermo_pulse=pulse,
        )
    diff_budget = int(max_diff_lines if max_diff_lines is not None else turn_state.get("max_diff_lines", 160))
    diff_summary = build_diff_summary(workdir, turn_state.get("pre_git"), post_git, max_diff_lines=diff_budget)
    inspect_hints = build_inspect_hints(
        workdir, rex_meta, session_id,
        pre_rework_tree_sha=pre_rework_sha, post_rework_tree_sha=post_rework_sha,
    )

    keep_pane = turn_state.get("keep_pane", "on-failure")
    should_close = keep_pane == "never" or (keep_pane == "on-failure" and final_code == 0 and status == "completed")
    if rex_meta and should_close:
        close_rex_pane(resolved_rex, rex_meta, server=turn_state.get("rex_server"))
    if rex_meta:
        rex_meta_path.write_text(json.dumps(rex_meta, indent=2), encoding="utf-8")

    elapsed = round(max(0.0, time.time() - float(turn_state.get("started_epoch", time.time()))), 3)
    turn_state["finalized"] = True
    turn_state["session_id"] = session_id
    save_active_turn(turn_state)

    payload = {
        "mode": turn_state["mode"],
        "lane": lane,
        "subtask_role": turn_state.get("subtask_role", "leaf"),
        "backend": "rex",
        "state": "finished",
        "rework_round": turn_state.get("rework_round", 0),
        "steer_seq": turn_state.get("steer_seq", 0),
        "status": status,
        "model": turn_state["model"],
        "effort": turn_state["effort"],
        "sandbox": turn_state["sandbox"],
        "session_id": session_id,
        "forked_from_session_id": turn_state.get("forked_from_session_id"),
        "branch_ref": post_git.get("branch_ref"),
        "contract_versions": {
            "assigned": assigned_contracts,
            "consumed": consumed_contracts,
            "unconfirmed": unconfirmed_contracts,
        },
        "intentional_changes": list(turn_state.get("intentional_changes") or []),
        "rework_convergence": rework_convergence,
        "recovery_baseline": turn_state.get("recovery_baseline"),
        "rex": rex_meta,
        "attempts": attempts_used,
        "launch_rate_wait_seconds": round(rate_wait_seconds, 4),
        "elapsed_seconds": elapsed,
        "workdir": str(workdir),
        "artifacts": {
            "events_jsonl": str(events_path),
            "stderr_log": str(stderr_path),
            "last_message": str(last_msg_path),
            "rex_block_meta": str(rex_meta_path),
        },
        "git_boundary": git_boundary,
        "changed_source_paths": post_dirty,
        "attributable_changed_paths": attributable_paths,
        "preserved_unrelated_dirty_paths": preserved_unrelated,
        "review_artifact_paths": post_git.get("review_artifact_paths", []),
        "diff_stat": post_git.get("diff_stat", ""),
        "diff_summary": diff_summary,
        "inspect_hints": inspect_hints,
        "thermo_pulse": pulse,
        "telemetry": {
            "event_count": events_summary.get("event_count", 0),
            "event_types": events_summary.get("event_types", {}),
            "usage": events_summary.get("usage"),
            "commentary": events_summary.get("commentary", []),
        },
        "executor_report": parsed_report,
        "raw_last_message_excerpt": raw_last[:2000] if parsed_report is None else None,
        "error": failure_info,
    }
    conv_tag = f", conv={rework_convergence['convergence_signal']}" if rework_convergence else ""
    write_json_output(
        payload, output_path, f"status={status}, thermo={pulse.get('status')}{conv_tag}, session_id={session_id}"
    )
    if final_code != 0 and failure_info:
        print(f"Codex delegation via Rex failed [{status}]: {failure_info['message']}", file=sys.stderr)
    elif not git_boundary["ok"]:
        print(f"Git boundary violation: {git_boundary['violation']}", file=sys.stderr)
    return final_code
