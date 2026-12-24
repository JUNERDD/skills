#!/usr/bin/env python3
"""Real-time progress monitoring (`watch`) and live mid-turn direction steering (`steer`) via Rex."""

from __future__ import annotations

import argparse
import json
import pathlib
import sys
import time

from codex_diff import build_diff_summary, build_inspect_hints
from codex_finalizer import (
    fail_early,
    finalize_completed_turn,
    load_active_turn,
    save_active_turn,
)
from codex_runner import execute_turn
from codex_runtime import capture_git_state, parse_events_file, write_json_output
from rex_backend import (
    close_rex_pane,
    inspect_rex_block,
    interrupt_rex_block,
    resolve_rex_bin,
    wait_rex_block,
)
from thermo_pulse import compute_thermo_pulse


def cmd_watch(args: argparse.Namespace) -> int:
    """Wait up to --wait-seconds on an active Rex block; distill live progress or finalize on exit."""
    run_dir = pathlib.Path(args.run_dir).resolve()
    output_path = pathlib.Path(args.output).resolve()
    if args.wait_seconds < 0:
        return fail_early(output_path, "watch", 0, "--wait-seconds must be >= 0")

    turn_state = load_active_turn(run_dir)
    if turn_state is None:
        return fail_early(output_path, "watch", 0, f"No active_turn.json found in {run_dir}")

    resolved_rex = resolve_rex_bin(args.rex_bin)
    if not resolved_rex:
        return fail_early(output_path, "watch", 0, "Rex CLI executable not found in PATH or Rex.app")

    rex_meta_path = pathlib.Path(turn_state["rex_meta_path"])
    if not rex_meta_path.is_file():
        return fail_early(output_path, "watch", 0, f"Rex metadata file missing: {rex_meta_path}")
    rex_meta = json.loads(rex_meta_path.read_text(encoding="utf-8"))

    if args.wait_seconds > 0:
        finished, exit_rc = wait_rex_block(resolved_rex, rex_meta, for_seconds=args.wait_seconds)
    else:
        live = inspect_rex_block(resolved_rex, rex_meta, tail_lines=0)
        proc = live.get("process") or {}
        last_exit = proc.get("last_exit") if isinstance(proc, dict) else None
        finished = not live.get("running", False) and (last_exit is not None or not live.get("available"))
        exit_rc = int(last_exit.get("exit_code", 0)) if isinstance(last_exit, dict) else 0

    events_path = pathlib.Path(turn_state["events_path"])
    ev_summary = parse_events_file(events_path)
    if ev_summary.get("session_id") and not turn_state.get("session_id"):
        turn_state["session_id"] = ev_summary["session_id"]
        save_active_turn(turn_state)

    if finished:
        return finalize_completed_turn(
            turn_state=turn_state,
            exit_rc=int(exit_rc if exit_rc is not None else 0),
            resolved_rex=resolved_rex,
            output_path=output_path,
            max_diff_lines=getattr(args, "max_diff_lines", None),
        )

    workdir = pathlib.Path(turn_state["workdir"])
    live_git = capture_git_state(workdir) if workdir.is_dir() else {}
    rex_live = inspect_rex_block(resolved_rex, rex_meta, tail_lines=args.include_capture_lines)
    elapsed = round(max(0.0, time.time() - float(turn_state.get("started_epoch", time.time()))), 3)
    lane = str(turn_state.get("lane") or "full")
    skip_pulse = bool(getattr(args, "no_thermo_pulse", False)) or lane == "fast"
    pulse = (
        {
            "enabled": False,
            "status": "skipped_fast_lane" if lane == "fast" and not getattr(args, "no_thermo_pulse", False) else "disabled",
            "steer_candidates_count": 0,
        }
        if skip_pulse
        else compute_thermo_pulse(
            workdir=workdir,
            pre_git=turn_state.get("pre_git"),
            live_git=live_git,
            explicit_audit_script=getattr(args, "thermobot_audit_script", None),
        )
    )
    raw_diff_budget = getattr(args, "max_diff_lines", None)
    diff_budget = int(raw_diff_budget) if raw_diff_budget is not None else 0
    diff_summary = build_diff_summary(workdir, turn_state.get("pre_git"), live_git, max_diff_lines=diff_budget)
    compact_pulse = (
        {"status": "clean", "steer_candidates_count": 0}
        if isinstance(pulse, dict) and pulse.get("status") == "clean"
        else pulse
    )
    inspect_hints = build_inspect_hints(workdir, rex_meta, turn_state.get("session_id"))

    progress_payload = {
        "mode": turn_state["mode"],
        "lane": lane,
        "subtask_role": turn_state.get("subtask_role", "leaf"),
        "assigned_contract_versions": turn_state.get("assigned_contract_versions", []),
        "backend": "rex",
        "state": "running",
        "status": "running",
        "rework_round": turn_state.get("rework_round", 0),
        "steer_seq": turn_state.get("steer_seq", 0),
        "model": turn_state.get("model"),
        "effort": turn_state.get("effort"),
        "session_id": turn_state.get("session_id"),
        "elapsed_seconds": elapsed,
        "workdir": str(workdir),
        "progress": {
            "event_count": ev_summary.get("event_count", 0),
            "commentary": (ev_summary.get("commentary") or [])[-3:],
            "active_commands": ev_summary.get("active_commands", []),
            "recent_commands": (ev_summary.get("recent_commands") or [])[-3:],
            "touched_files": ev_summary.get("touched_files", []),
            "dirty_source_paths": live_git.get("dirty_source_paths", []),
            "diff_summary": diff_summary,
            "thermo_pulse": compact_pulse,
        },
        "inspect_hints": inspect_hints,
        "rex_block": rex_live,
    }
    write_json_output(
        progress_payload,
        output_path,
        f"state=running, events={ev_summary.get('event_count', 0)}, thermo={pulse.get('status')}, session_id={turn_state.get('session_id')}",
    )
    return 0


def cmd_steer(args: argparse.Namespace) -> int:
    """Interrupt an active drifting Rex turn cleanly and resume the same warm session_id immediately."""
    run_dir = pathlib.Path(args.run_dir).resolve()
    output_path = pathlib.Path(args.output).resolve()
    turn_state = load_active_turn(run_dir)
    if turn_state is None:
        return fail_early(output_path, "steer", 0, f"No active_turn.json found in {run_dir} to steer")

    resolved_rex = resolve_rex_bin(args.rex_bin)
    if not resolved_rex:
        return fail_early(output_path, "steer", 0, "Rex CLI executable not found in PATH or Rex.app")

    events_path = pathlib.Path(turn_state["events_path"])
    session_id = args.session_id or turn_state.get("session_id")
    if not session_id:
        for _ in range(12):
            ev = parse_events_file(events_path)
            if ev.get("session_id"):
                session_id = ev["session_id"]
                break
            time.sleep(0.25)

    if not session_id:
        return fail_early(
            output_path,
            "steer",
            0,
            f"Cannot steer: no session_id emitted yet in {events_path}. Wait briefly via watch first.",
        )

    rex_meta_path = pathlib.Path(turn_state["rex_meta_path"])
    if rex_meta_path.is_file():
        rex_meta = json.loads(rex_meta_path.read_text(encoding="utf-8"))
        was_running, confirmed_stopped = interrupt_rex_block(resolved_rex, rex_meta)
        if was_running and not confirmed_stopped:
            msg = (
                f"Writer stop state is uncertain for Rex block {rex_meta.get('block_id')}; "
                "keeping write boundary blocked rather than launching a competing writer."
            )
            write_json_output(
                {
                    "mode": "steer",
                    "backend": "rex",
                    "state": "blocked",
                    "status": "writer_stop_uncertain",
                    "session_id": session_id,
                    "rex": rex_meta,
                    "error": {"error_kind": "writer_stop_uncertain", "retriable": False, "message": msg},
                },
                output_path,
                "status=writer_stop_uncertain",
            )
            print(msg, file=sys.stderr)
            return 1
        if was_running:
            print(
                f"Confirmed stop of Rex block {rex_meta.get('block_id')}; capturing recovery baseline...",
                file=sys.stderr,
            )
        if args.keep_pane != "always":
            close_rex_pane(resolved_rex, rex_meta, server=args.rex_server or turn_state.get("rex_server"))
            rex_meta_path.write_text(json.dumps(rex_meta, indent=2), encoding="utf-8")

    workdir = pathlib.Path(args.workdir).resolve()
    mid_git = capture_git_state(workdir) if workdir.is_dir() else {}
    pre_git = turn_state.get("pre_git") or {}
    pre_dirty = set(pre_git.get("dirty_source_paths") or [])
    cur_dirty = list(mid_git.get("dirty_source_paths") or [])
    recovery_baseline = {
        "head_sha": mid_git.get("head_sha"),
        "branch_ref": mid_git.get("branch_ref"),
        "attributable_worker_paths": [p for p in cur_dirty if p not in pre_dirty],
        "preserved_unrelated_dirty_paths": [p for p in cur_dirty if p in pre_dirty],
        "diff_stat": mid_git.get("diff_stat", ""),
        "thermo_pulse": compute_thermo_pulse(workdir=workdir, pre_git=pre_git, live_git=mid_git),
    }

    args.session_id = session_id
    if not args.effort:
        args.effort = turn_state.get("effort", "high")
    if not getattr(args, "lane", None):
        args.lane = turn_state.get("lane", "full")
    if not getattr(args, "lock_dir", None) and turn_state.get("lock_dir"):
        args.lock_dir = turn_state["lock_dir"]
    if not getattr(args, "contract_version", None):
        args.contract_version = list(turn_state.get("assigned_contract_versions") or [])
    if not getattr(args, "intentional_change", None):
        args.intentional_change = list(turn_state.get("intentional_changes") or [])
    if not getattr(args, "subtask_role", None):
        args.subtask_role = turn_state.get("subtask_role", "leaf")
    next_steer_seq = int(turn_state.get("steer_seq", 0)) + 1
    return execute_turn(
        args,
        mode="steer",
        steer_seq=next_steer_seq,
        inherited_pre_git=pre_git,
        recovery_baseline=recovery_baseline,
    )


def cmd_pulse(args: argparse.Namespace) -> int:
    """Run an on-demand read-only Thermobot structural quality pulse on a worktree."""
    workdir = pathlib.Path(args.workdir).resolve()
    output_path = pathlib.Path(args.output).resolve()
    if not workdir.is_dir():
        return fail_early(output_path, "pulse", 0, f"Working directory does not exist: {workdir}")
    pre_git: dict[str, object] | None = None
    if getattr(args, "run_dir", None):
        turn_state = load_active_turn(pathlib.Path(args.run_dir).resolve())
        if turn_state:
            pre_git = turn_state.get("pre_git")
    live_git = capture_git_state(workdir)
    pulse = compute_thermo_pulse(
        workdir=workdir,
        pre_git=pre_git,
        live_git=live_git,
        explicit_audit_script=getattr(args, "thermobot_audit_script", None),
    )
    payload = {
        "mode": "pulse",
        "workdir": str(workdir),
        "branch_ref": live_git.get("branch_ref"),
        "head_sha": live_git.get("head_sha"),
        "thermo_pulse": pulse,
    }
    write_json_output(
        payload,
        output_path,
        f"thermo={pulse.get('status')}, steer_candidates={pulse.get('steer_candidates_count', 0)}",
    )
    return 0
