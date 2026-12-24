#!/usr/bin/env python3
"""Execution engine for running, resuming, and forking Codex Astra turns inside Rex blocks."""

from __future__ import annotations

import argparse
import os
import pathlib
import shutil
import sys
import time
from typing import Any

from codex_concurrency import (
    ActiveSlotRegistry,
    ConcurrencyLimitError,
    default_max_concurrent,
)
from codex_finalizer import (
    build_initial_turn_state,
    fail_early,
    finalize_completed_turn,
    save_active_turn,
)
from codex_prompts import INTERRUPTED_RESUME_PROMPT, compose_turn_prompt
from codex_runtime import (
    LaunchRateLimiter,
    RateLimitError,
    capture_git_state,
    classify_failure,
    default_lock_dir,
    parse_events_file,
    write_json_output,
)
from rex_backend import (
    close_rex_pane,
    ensure_rex_session,
    launch_rex_block,
    resolve_rex_bin,
    wait_rex_block,
    write_launcher_script,
)

def resolve_codex_bin(codex_bin: str) -> str | None:
    candidate = pathlib.Path(codex_bin)
    if candidate.is_file() and os.access(candidate, os.X_OK):
        return str(candidate.resolve())
    return shutil.which(codex_bin)


def build_codex_command(
    *,
    resolved_bin: str,
    workdir: pathlib.Path,
    sandbox: str,
    model: str,
    effort: str,
    service_tier: str,
    web_search: str,
    profile: str | None,
    enable_features: list[str],
    disable_features: list[str],
    add_dirs: list[str],
    images: list[str],
    last_msg_path: pathlib.Path,
    schema_path: pathlib.Path | None,
    sub_action: str | None,
    target_session_id: str | None,
) -> list[str]:
    cmd = [resolved_bin, "exec", "-C", str(workdir), "-s", sandbox]
    for extra_dir in add_dirs:
        cmd.extend(["--add-dir", str(pathlib.Path(extra_dir).resolve())])
    if profile:
        cmd.extend(["-p", profile])
    for feat in enable_features:
        cmd.extend(["--enable", feat])
    for feat in disable_features:
        cmd.extend(["--disable", feat])
    if sub_action in ("resume", "fork") and target_session_id:
        cmd.extend([sub_action, target_session_id])
    cmd.extend([
        "-m", model, "-c", f'model_reasoning_effort="{effort}"',
        "-c", "notify=[]", "--json", "-o", str(last_msg_path),
    ])
    if service_tier != "inherit":
        cmd.extend(["-c", f'service_tier="{service_tier}"'])
    if web_search != "inherit":
        cmd.extend(["-c", f'web_search="{web_search}"'])
    for img in images:
        cmd.extend(["-i", str(pathlib.Path(img).resolve())])
    if schema_path is not None:
        cmd.extend(["--output-schema", str(schema_path)])
    cmd.append("-")
    return cmd


def execute_turn(
    args: argparse.Namespace,
    *,
    mode: str,
    steer_seq: int = 0,
    inherited_pre_git: dict[str, Any] | None = None,
    recovery_baseline: dict[str, Any] | None = None,
) -> int:
    """Launch (and optionally detach or wait on) a run, resume, fork, or steer turn in Rex."""
    workdir = pathlib.Path(args.workdir).resolve()
    prompt_file = pathlib.Path(args.prompt_file).resolve()
    run_dir = pathlib.Path(args.run_dir).resolve()
    output_path = pathlib.Path(args.output).resolve()
    lock_dir = pathlib.Path(args.lock_dir).resolve() if args.lock_dir else default_lock_dir()
    round_num = getattr(args, "round", 0) or 0
    lane = getattr(args, "lane", None) or "full"
    effort = args.effort or "high"
    max_concurrent = int(getattr(args, "max_concurrent", default_max_concurrent()))
    concurrency_wait = float(getattr(args, "concurrency_wait_seconds", 0.0) or 0.0)
    max_diff_lines = int(getattr(args, "max_diff_lines", 160))

    if not workdir.is_dir():
        return fail_early(output_path, mode, round_num, f"Working directory does not exist: {workdir}")
    if not prompt_file.is_file():
        return fail_early(output_path, mode, round_num, f"Prompt file does not exist: {prompt_file}")
    resolved_codex = resolve_codex_bin(args.codex_bin)
    if not resolved_codex:
        return fail_early(output_path, mode, round_num, f"Codex CLI executable not found: {args.codex_bin}")
    resolved_rex = resolve_rex_bin(args.rex_bin)
    if not resolved_rex:
        return fail_early(output_path, mode, round_num, "Rex CLI executable not found in PATH or Rex.app")

    schema_path: pathlib.Path | None = None
    if args.schema_file.lower() != "none":
        schema_path = pathlib.Path(args.schema_file).resolve()
        if not schema_path.is_file():
            return fail_early(output_path, mode, round_num, f"Output schema file not found: {schema_path}")
    for img in (args.image or []):
        if not pathlib.Path(img).is_file():
            return fail_early(output_path, mode, round_num, f"Attached image file does not exist: {img}")
    for extra_dir in (getattr(args, "add_dir", None) or []):
        if not pathlib.Path(extra_dir).is_dir():
            return fail_early(output_path, mode, round_num, f"Additional writable dir does not exist: {extra_dir}")

    run_dir.mkdir(parents=True, exist_ok=True)
    suffix = {"run": "", "resume": f"_round_{round_num}", "steer": f"_steer_{steer_seq}", "fork": "_fork"}[mode]
    events_path = run_dir / f"events{suffix}.jsonl"
    stderr_path = run_dir / f"stderr{suffix}.log"
    last_msg_path = run_dir / f"last_message{suffix}.json"
    effective_prompt_path = run_dir / f"effective_prompt{suffix}.md"
    launcher_path = run_dir / f"rex_exec{suffix}.sh"
    rex_meta_path = run_dir / f"rex_block{suffix}.json"

    try:
        rex_session_id = ensure_rex_session(
            resolved_rex=resolved_rex, session_target=args.rex_session,
            workdir=workdir, lock_dir=lock_dir, server=args.rex_server,
        )
    except RuntimeError as exc:
        return fail_early(output_path, mode, round_num, str(exc))

    base_prompt = prompt_file.read_text(encoding="utf-8")
    contracts = list(getattr(args, "contract_version", None) or [])
    intentional = list(getattr(args, "intentional_change", None) or [])
    role = getattr(args, "subtask_role", "leaf") or "leaf"
    full_prompt, active_footer = compose_turn_prompt(
        base_prompt=base_prompt,
        lane=lane,
        contracts=contracts,
        intentional_changes=intentional,
        no_boundary_footer=bool(args.no_boundary_footer),
    )
    pane_label = args.rex_label or f"{workdir.name}:{mode}{suffix}"
    pre_git = inherited_pre_git if inherited_pre_git is not None else capture_git_state(workdir)
    target_sid: str | None = getattr(args, "session_id", None)
    sub_action = "fork" if mode == "fork" else ("resume" if mode in ("resume", "steer") else None)

    turn_state = build_initial_turn_state(
        mode=mode, lane=lane, role=role, contracts=contracts, intentional_changes=intentional,
        recovery_baseline=recovery_baseline, round_num=round_num, steer_seq=steer_seq, suffix=suffix,
        run_dir=run_dir, workdir=workdir, lock_dir=lock_dir, max_concurrent=max_concurrent,
        max_diff_lines=max_diff_lines, model=args.model, effort=effort, sandbox=args.sandbox,
        keep_pane=args.keep_pane, rex_session=args.rex_session, rex_server=args.rex_server,
        pre_git=pre_git, target_sid=target_sid, events_path=events_path, stderr_path=stderr_path,
        last_msg_path=last_msg_path, rex_meta_path=rex_meta_path,
    )

    slot_key = str(run_dir)
    slot_registry = ActiveSlotRegistry(lock_dir, max_concurrent)
    try:
        _, slot_wait = slot_registry.acquire(
            slot_key,
            {"run_dir": str(run_dir), "workdir": str(workdir), "label": pane_label, "model": args.model, "effort": effort, "lane": lane},
            resolved_rex=resolved_rex, wait_seconds=concurrency_wait,
        )
    except ConcurrencyLimitError as exc:
        write_json_output(
            {
                "mode": mode, "lane": lane, "backend": "rex", "state": "blocked", "status": "concurrency_limit_reached",
                "max_concurrent": exc.max_concurrent, "active_slots_count": len(exc.active_slots),
                "active_slots": exc.active_slots,
                "error": {"error_kind": "concurrency_limit_reached", "retriable": True, "message": str(exc)},
            },
            output_path, f"status=concurrency_limit_reached ({len(exc.active_slots)}/{exc.max_concurrent})",
        )
        print(str(exc), file=sys.stderr)
        return 1

    limiter = LaunchRateLimiter(lock_dir, args.min_launch_interval)
    max_retries = 1 if getattr(args, "detach", False) else max(1, int(args.max_retries))
    resumed_after_interrupt = False
    attempts_used = 0
    total_rate_wait = slot_wait
    rex_meta: dict[str, Any] = {}
    last_rc = 0
    override_failure: dict[str, Any] | None = None

    try:
        for attempt in range(max_retries):
            if attempt > 0 and rex_meta and args.keep_pane != "always":
                close_rex_pane(resolved_rex, rex_meta, server=args.rex_server)
            attempts_used = attempt + 1
            total_rate_wait += limiter.wait_for_launch_slot()
            effective_prompt_path.write_text(
                (INTERRUPTED_RESUME_PROMPT + active_footer) if resumed_after_interrupt else full_prompt,
                encoding="utf-8",
            )
            cur_action = "resume" if resumed_after_interrupt else sub_action
            cur_sid = turn_state["session_id"] if resumed_after_interrupt else target_sid
            cmd = build_codex_command(
                resolved_bin=resolved_codex, workdir=workdir, sandbox=args.sandbox,
                model=args.model, effort=effort, service_tier=args.service_tier,
                web_search=getattr(args, "web_search", "inherit"),
                profile=getattr(args, "profile", None),
                enable_features=list(getattr(args, "enable", None) or []),
                disable_features=list(getattr(args, "disable", None) or []),
                add_dirs=list(getattr(args, "add_dir", None) or []),
                images=list(args.image or []), last_msg_path=last_msg_path,
                schema_path=schema_path, sub_action=cur_action, target_session_id=cur_sid,
            )
            write_launcher_script(
                script_path=launcher_path, codex_cmd=cmd, prompt_path=effective_prompt_path,
                events_path=events_path, stderr_path=stderr_path,
                append_logs=resumed_after_interrupt, header_label=f"{pane_label} attempt={attempts_used}",
            )
            rex_meta = launch_rex_block(
                resolved_rex=resolved_rex, rex_session_id=rex_session_id, label=pane_label,
                workdir=workdir, launcher_script=launcher_path, rex_meta_path=rex_meta_path,
                server=args.rex_server,
            )
            slot_registry.bind_rex_block(slot_key, rex_meta)
            save_active_turn(turn_state)

            if getattr(args, "detach", False):
                return _detach_after_startup(turn_state, rex_meta, output_path, total_rate_wait)

            _, exit_rc = wait_rex_block(resolved_rex, rex_meta, for_seconds=None)
            last_rc = int(exit_rc if exit_rc is not None else 1)
            ev_sum = parse_events_file(events_path)
            if ev_sum.get("session_id") and not turn_state["session_id"]:
                turn_state["session_id"] = ev_sum["session_id"]
                if ev_sum.get("event_count", 0) > 1:
                    resumed_after_interrupt = True
            if last_rc == 0:
                break
            stderr_txt = stderr_path.read_text(encoding="utf-8", errors="replace") if stderr_path.exists() else ""
            fail = classify_failure(last_rc, ev_sum.get("errors", []), stderr_txt)
            if fail["retriable"] and attempt < max_retries - 1:
                backoff = 2**attempt
                print(f"Transient {fail['error_kind']} ({attempt + 1}/{max_retries}); retrying in {backoff}s...", file=sys.stderr)
                time.sleep(backoff)
                continue
            if fail["is_rate_limit"]:
                raise RateLimitError(
                    f"HTTP 429 rate limit exceeded via Rex ({resolved_codex}, "
                    f"min_launch_interval={args.min_launch_interval}s) after {attempts_used} attempts: {fail['message']}"
                )
            break
    except (RateLimitError, RuntimeError) as exc:
        is_rl = isinstance(exc, RateLimitError)
        last_rc = 1
        override_failure = {
            "error_kind": "rate_limit_exceeded" if is_rl else "rex_execution_error",
            "retriable": False, "is_rate_limit": is_rl, "message": str(exc),
        }

    return finalize_completed_turn(
        turn_state=turn_state, exit_rc=last_rc, resolved_rex=resolved_rex,
        output_path=output_path, attempts_used=attempts_used,
        rate_wait_seconds=total_rate_wait, override_failure=override_failure,
    )


def _detach_after_startup(
    turn_state: dict[str, Any], rex_meta: dict[str, Any], output_path: pathlib.Path, rate_wait: float
) -> int:
    events_path = pathlib.Path(turn_state["events_path"])
    for _ in range(10):
        ev = parse_events_file(events_path)
        if ev.get("session_id"):
            turn_state["session_id"] = ev["session_id"]
            break
        time.sleep(0.2)
    active_file = save_active_turn(turn_state)
    write_json_output(
        {
            "mode": turn_state["mode"], "lane": turn_state.get("lane", "full"),
            "subtask_role": turn_state.get("subtask_role", "leaf"),
            "assigned_contract_versions": turn_state.get("assigned_contract_versions", []),
            "backend": "rex", "state": "running", "status": "running",
            "rework_round": turn_state["rework_round"], "steer_seq": turn_state["steer_seq"],
            "model": turn_state["model"], "effort": turn_state["effort"],
            "max_concurrent": turn_state.get("max_concurrent"),
            "session_id": turn_state.get("session_id"),
            "forked_from_session_id": turn_state.get("forked_from_session_id"),
            "rex": rex_meta, "launch_rate_wait_seconds": round(rate_wait, 4),
            "workdir": turn_state["workdir"], "active_turn_meta": str(active_file),
        },
        output_path,
        f"state=running, session_id={turn_state.get('session_id')}, block={rex_meta.get('block_id')}",
    )
    return 0
