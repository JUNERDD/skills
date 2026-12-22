#!/usr/bin/env python3
"""Multi-command CLI wrapper for delegating, watching, steering, and forking Codex Astra via Rex."""

from __future__ import annotations

import argparse
import json
import os
import pathlib
import subprocess
import sys
from typing import Any

from codex_concurrency import ActiveSlotRegistry, default_max_concurrent, detect_auth_mode
from codex_live_ctl import cmd_pulse, cmd_steer, cmd_watch
from codex_runner import execute_turn, resolve_codex_bin
from codex_runtime import (
    capture_git_state,
    default_lock_dir,
    parse_events_file,
    write_json_output,
)
from rex_backend import check_rex_health, inspect_rex_block, resolve_rex_bin

SCRIPT_DIR = pathlib.Path(__file__).resolve().parent
DEFAULT_SCHEMA_PATH = SCRIPT_DIR.parent / "assets" / "executor_report.schema.json"
DEFAULT_MODEL = os.environ.get("CODEX_ASTRA_MODEL", "gpt-6.3-astra")
ALL_EFFORTS = ["high", "xhigh", "max", "ultra", "persistent"]


def _inspect_models_cache(model_slug: str) -> dict[str, Any]:
    codex_home = pathlib.Path(os.environ.get("CODEX_HOME") or (pathlib.Path.home() / ".codex"))
    cache_file = codex_home / "models_cache.json"
    if not cache_file.is_file():
        return {"cache_found": False, "model_listed": None, "supported_efforts": []}
    try:
        payload = json.loads(cache_file.read_text(encoding="utf-8"))
        for entry in payload.get("models", []):
            if isinstance(entry, dict) and entry.get("slug") == model_slug:
                efforts = [
                    lvl.get("effort")
                    for lvl in entry.get("supported_reasoning_levels", [])
                    if isinstance(lvl, dict) and isinstance(lvl.get("effort"), str)
                ]
                return {"cache_found": True, "model_listed": True, "supported_efforts": efforts}
        return {"cache_found": True, "model_listed": False, "supported_efforts": []}
    except (OSError, json.JSONDecodeError):
        return {"cache_found": False, "model_listed": None, "supported_efforts": []}


def _inspect_codex_config() -> dict[str, Any]:
    codex_home = pathlib.Path(os.environ.get("CODEX_HOME") or (pathlib.Path.home() / ".codex"))
    cfg_file = codex_home / "config.toml"
    if not cfg_file.is_file():
        return {"config_found": False, "service_tier": None, "reasoning_mode": None}
    service_tier: str | None = None
    reasoning_mode: str | None = None
    try:
        for raw_line in cfg_file.read_text(encoding="utf-8", errors="replace").splitlines():
            line = raw_line.split("#", 1)[0].strip()
            if line.startswith("["):
                break
            if "=" not in line:
                continue
            key, val = [part.strip() for part in line.split("=", 1)]
            cleaned = val.strip('"').strip("'")
            if key == "service_tier":
                service_tier = cleaned
            elif key in ("reasoning_mode", "mode"):
                reasoning_mode = cleaned
    except OSError:
        return {"config_found": False, "service_tier": None, "reasoning_mode": None}
    return {"config_found": True, "service_tier": service_tier, "reasoning_mode": reasoning_mode}


def cmd_preflight(args: argparse.Namespace) -> int:
    workdir = pathlib.Path(args.workdir).resolve()
    output_path = pathlib.Path(args.output).resolve()
    lock_dir = pathlib.Path(args.lock_dir).resolve() if args.lock_dir else default_lock_dir()
    issues: list[str] = []
    warnings: list[str] = []

    if not workdir.is_dir():
        issues.append(f"Working directory does not exist: {workdir}")

    resolved_rex = resolve_rex_bin(args.rex_bin)
    rex_health: dict[str, Any] = {"connected": False, "error": "rex binary not found", "whoami": None}
    if not resolved_rex:
        issues.append("Rex CLI executable not found in PATH or /Applications/Rex.app")
    else:
        rex_health = check_rex_health(resolved_rex, server=args.rex_server)
        if not rex_health["connected"]:
            issues.append(f"Rex Server check failed: {rex_health['error']}")

    resolved_codex = resolve_codex_bin(args.codex_bin)
    codex_version: str | None = None
    if not resolved_codex:
        issues.append(f"Codex CLI executable not found: {args.codex_bin}")
    else:
        proc = subprocess.run([resolved_codex, "--version"], capture_output=True, text=True, check=False)
        if proc.returncode != 0:
            issues.append(f"Codex CLI --version failed (exit {proc.returncode}): {proc.stderr.strip()}")
        else:
            codex_version = proc.stdout.strip()

    model_info = _inspect_models_cache(args.model)
    cache_sink = issues if getattr(args, "strict_model_cache", False) else warnings
    if not model_info["cache_found"]:
        cache_sink.append("Local $CODEX_HOME/models_cache.json not found or unreadable; skipping static effort cache check.")
    elif not model_info["model_listed"]:
        cache_sink.append(f"Model '{args.model}' not listed in $CODEX_HOME/models_cache.json (CLI may resolve dynamically).")
    else:
        missing = [e for e in ("high",) if e not in model_info["supported_efforts"]]
        if missing:
            cache_sink.append(f"Model '{args.model}' missing expected effort tiers in cache: {missing}")

    cfg_info = _inspect_codex_config()
    cfg_sink = issues if "astra" in args.model.lower() else warnings
    if cfg_info["service_tier"] == "ultrafast":
        cfg_sink.append(
            f"Model '{args.model}' may not support service_tier='ultrafast' in $CODEX_HOME/config.toml; "
            "change to 'fast' or 'default', or pass --service-tier fast|default."
        )
    if cfg_info["reasoning_mode"] == "pro":
        cfg_sink.append(f"Model '{args.model}' may not support reasoning mode 'pro' in $CODEX_HOME/config.toml.")

    max_conc = int(getattr(args, "max_concurrent", default_max_concurrent()))
    active_slots: list[dict[str, Any]] = []
    try:
        lock_dir.mkdir(parents=True, exist_ok=True)
        active_slots = ActiveSlotRegistry(lock_dir, max_conc).list_active(resolved_rex=resolved_rex)
    except OSError as exc:
        issues.append(f"Lock directory is not writable ({lock_dir}): {exc}")

    git_state = capture_git_state(workdir) if workdir.is_dir() else {"is_git_repo": False}
    ready = not issues
    report = {
        "ready": ready, "backend": "rex", "issues": issues, "warnings": warnings,
        "rex_bin": resolved_rex, "rex": rex_health,
        "codex_bin": resolved_codex, "codex_version": codex_version,
        "model": args.model, "model_cache": model_info, "codex_config": cfg_info,
        "auth_mode": detect_auth_mode(),
        "concurrency": {"max_concurrent": max_conc, "active_slots_count": len(active_slots), "active_slots": active_slots},
        "lock_dir": str(lock_dir), "workdir": str(workdir), "git": git_state,
    }
    write_json_output(report, output_path, f"ready={ready}, warnings={len(warnings)}, active={len(active_slots)}/{max_conc}")
    return 0 if ready else 1


def cmd_inspect(args: argparse.Namespace) -> int:
    run_dir = pathlib.Path(args.run_dir).resolve()
    output_path = pathlib.Path(args.output).resolve()
    if args.limit <= 0:
        msg = "--limit must be a positive integer"
        write_json_output({"status": "input_validation_error", "error": msg}, output_path, "error")
        print(msg, file=sys.stderr)
        return 1

    suffix = f"_round_{args.round}" if args.round else (f"_steer_{args.steer}" if args.steer else "")
    events_path = run_dir / f"events{suffix}.jsonl"
    stderr_path = run_dir / f"stderr{suffix}.log"
    rex_meta_path = run_dir / f"rex_block{suffix}.json"

    rex_live: dict[str, Any] | None = None
    if rex_meta_path.is_file():
        try:
            rex_meta = json.loads(rex_meta_path.read_text(encoding="utf-8"))
            resolved_rex = resolve_rex_bin(args.rex_bin)
            if resolved_rex and isinstance(rex_meta, dict):
                rex_live = inspect_rex_block(resolved_rex, rex_meta, tail_lines=args.include_stderr_lines)
        except (OSError, json.JSONDecodeError):
            rex_live = None

    if not events_path.is_file() and rex_live is None:
        msg = f"Events file not found: {events_path}"
        write_json_output({"status": "input_validation_error", "error": msg}, output_path, "error")
        print(msg, file=sys.stderr)
        return 1

    matched: list[dict[str, Any]] = []
    if events_path.is_file():
        with open(events_path, "r", encoding="utf-8", errors="replace") as handle:
            for idx, raw in enumerate(handle, start=1):
                stripped = raw.strip()
                if not stripped:
                    continue
                try:
                    obj = json.loads(stripped)
                except json.JSONDecodeError:
                    continue
                if isinstance(obj, dict) and (not args.event_type or obj.get("type") == args.event_type):
                    matched.append({"line": idx, "event": obj})

    total_matched = len(matched)
    sliced = matched[-args.limit :] if args.tail else matched[: args.limit]
    stderr_tail = (
        stderr_path.read_text(encoding="utf-8", errors="replace").splitlines()[-args.include_stderr_lines :]
        if stderr_path.is_file() and args.include_stderr_lines > 0
        else []
    )
    summary = parse_events_file(events_path)
    payload = {
        "run_dir": str(run_dir), "events_file": str(events_path),
        "session_id": summary.get("session_id"), "total_events": summary.get("event_count", 0),
        "event_types": summary.get("event_types", {}), "commentary": summary.get("commentary", []),
        "active_commands": summary.get("active_commands", []),
        "filter_event_type": args.event_type, "total_matched": total_matched,
        "returned_count": len(sliced), "tail": bool(args.tail),
        "events": sliced, "stderr_tail": stderr_tail, "rex_block": rex_live,
    }
    write_json_output(payload, output_path, f"returned={len(sliced)}/{total_matched}")
    return 0


def _add_common_exec_args(
    target: argparse.ArgumentParser, *, effort_required: bool = True, default_lane: str | None = "full"
) -> None:
    target.add_argument("--workdir", required=True, help="Assigned directory or isolated worktree.")
    target.add_argument(
        "--lane", choices=["full", "fast"], default=default_lane,
        help="Execution lane: full (full governance + thermo_pulse) or fast (lightweight direct lane, default effort=high).",
    )
    target.add_argument(
        "--effort", choices=ALL_EFFORTS, required=effort_required, default=None,
        help="Reasoning effort (always defaults to high; set xhigh, max, ultra, or persistent only when explicitly specified by the user).",
    )
    target.add_argument("--prompt-file", required=True, help="Path to Markdown/text prompt brief.")
    target.add_argument("--run-dir", required=True, help="Directory for JSONL logs and state.")
    target.add_argument("--output", required=True, help="Output JSON summary path.")
    target.add_argument("--detach", action="store_true", help="Return immediately after Rex block launch for live watch/steer.")
    target.add_argument(
        "--subtask-role", choices=["leaf", "sub-root"], default="leaf" if default_lane else None,
        help="Subtask hierarchy role under multitask-coordinator (default: leaf; inherited on steer).",
    )
    target.add_argument(
        "--contract-version", action="append", default=[],
        help="Accepted decision/contract version consumed by this subtask, e.g. auth-api=v2 (repeatable).",
    )
    target.add_argument(
        "--intentional-change", action="append", default=[],
        help="User-confirmed intentional UI/behavior change vs. HEAD to forward to reviewers (repeatable).",
    )
    target.add_argument("--model", default=DEFAULT_MODEL, help="Codex model slug (env: CODEX_ASTRA_MODEL).")
    target.add_argument("--sandbox", choices=["workspace-write", "read-only", "danger-full-access"], default="workspace-write")
    target.add_argument("--service-tier", choices=["inherit", "default", "fast", "priority"], default="inherit")
    target.add_argument("--web-search", choices=["inherit", "live", "cached", "disabled"], default="inherit")
    target.add_argument("-p", "--profile", default=None, help="Optional $CODEX_HOME/<profile>.config.toml profile.")
    target.add_argument("--enable", action="append", default=[], help="Enable Codex CLI feature flag (repeatable).")
    target.add_argument("--disable", action="append", default=[], help="Disable Codex CLI feature flag (repeatable).")
    target.add_argument("--add-dir", action="append", default=[], help="Additional writable directory (repeatable).")
    target.add_argument("-i", "--image", action="append", default=[], help="Attach image file(s) (repeatable).")
    target.add_argument("--rex-session", default="astra-delegation", help="Target Rex session label or ID.")
    target.add_argument("--rex-label", default=None, help="Custom label for the Rex window/block.")
    target.add_argument("--keep-pane", choices=["on-failure", "always", "never"], default="on-failure")
    target.add_argument("--rex-server", default=None, help="Optional remote Rex host label or ssh:// address.")
    target.add_argument("--rex-bin", default=os.environ.get("REX_BIN"))
    target.add_argument("--schema-file", default=str(DEFAULT_SCHEMA_PATH), help="JSON schema path or 'none'.")
    target.add_argument("--min-launch-interval", type=float, default=1.0)
    target.add_argument("--max-concurrent", type=int, default=default_max_concurrent(), help="Max active Codex runs (0=unlimited; default 3).")
    target.add_argument("--concurrency-wait-seconds", type=float, default=0.0, help="Seconds to wait for a free concurrency slot before failing.")
    target.add_argument("--max-diff-lines", type=int, default=160, help="Bounded unified diff preview line budget in final result.")
    target.add_argument("--max-retries", type=int, default=3)
    target.add_argument("--codex-bin", default=os.environ.get("CODEX_BIN", "codex"))
    target.add_argument("--lock-dir", default=None)
    target.add_argument("--no-boundary-footer", action="store_true")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Delegate, watch, steer, resume, and fork Codex CLI (gpt-6.3-astra) tasks via Rex."
    )
    sub = parser.add_subparsers(dest="subcommand", required=True)

    p_pre = sub.add_parser("preflight", help="Verify Rex Server, Codex CLI, concurrency slots, and Git baseline.")
    p_pre.add_argument("--workdir", required=True)
    p_pre.add_argument("--output", required=True)
    p_pre.add_argument("--model", default=DEFAULT_MODEL)
    p_pre.add_argument("--strict-model-cache", action="store_true", help="Treat missing/unlisted models_cache.json entries as hard errors.")
    p_pre.add_argument("--max-concurrent", type=int, default=default_max_concurrent())
    p_pre.add_argument("--codex-bin", default=os.environ.get("CODEX_BIN", "codex"))
    p_pre.add_argument("--rex-bin", default=os.environ.get("REX_BIN"))
    p_pre.add_argument("--rex-server", default=None)
    p_pre.add_argument("--lock-dir", default=None)

    p_run = sub.add_parser("run", help="Start a fresh Codex Astra turn inside Rex (supports --detach and --lane fast).")
    _add_common_exec_args(p_run, effort_required=False, default_lane="full")

    p_watch = sub.add_parser("watch", help="Heartbeat-wait on a running Rex turn; distill lean progress or full final result.")
    p_watch.add_argument("--run-dir", required=True, help="Run directory containing active_turn.json.")
    p_watch.add_argument("--wait-seconds", type=float, required=True, help="Seconds to wait via rex wait --for (180s default, 240-300s if user explicitly requested persistent).")
    p_watch.add_argument("--output", required=True, help="Output JSON progress or final result path.")
    p_watch.add_argument("--include-capture-lines", type=int, default=0, help="Rex pane tail lines during running watch (default 0 to avoid token bloat).")
    p_watch.add_argument("--max-diff-lines", type=int, default=None, help="Patch preview line budget (default 0 while running; falls back to run's 160 on finalize).")
    p_watch.add_argument("--no-thermo-pulse", action="store_true", help="Skip live Thermobot structural pulse on watch.")
    p_watch.add_argument("--thermobot-audit-script", default=None, help="Optional path to thermobot reinvention_audit.py.")
    p_watch.add_argument("--rex-bin", default=os.environ.get("REX_BIN"))

    p_pulse = sub.add_parser("pulse", help="Run an instant read-only Thermobot structural pulse on a worktree.")
    p_pulse.add_argument("--workdir", required=True, help="Worktree or repository directory to scan.")
    p_pulse.add_argument("--run-dir", default=None, help="Optional run directory to exclude pre-run unrelated dirty files.")
    p_pulse.add_argument("--thermobot-audit-script", default=None, help="Optional path to thermobot reinvention_audit.py.")
    p_pulse.add_argument("--output", required=True, help="Output JSON pulse path.")

    p_steer = sub.add_parser("steer", help="Interrupt an active Rex turn and steer the warm session_id in real time.")
    p_steer.add_argument("--session-id", default=None, help="Optional explicit session ID (auto-read from active_turn).")
    _add_common_exec_args(p_steer, effort_required=False, default_lane=None)

    p_res = sub.add_parser("resume", help="Resume a Codex Astra session for post-review rework (max 2 rounds).")
    p_res.add_argument("--session-id", required=True)
    p_res.add_argument("--round", type=int, choices=[1, 2], required=True)
    _add_common_exec_args(p_res, effort_required=False, default_lane="full")

    p_fork = sub.add_parser("fork", help="Fork an existing warm Codex Astra session into a new session ID.")
    p_fork.add_argument("--session-id", required=True, help="Source session ID to fork from.")
    _add_common_exec_args(p_fork, effort_required=False, default_lane="full")

    p_ins = sub.add_parser("inspect", help="Extract bounded event slices and live Rex pane state.")
    p_ins.add_argument("--run-dir", required=True)
    p_ins.add_argument("--limit", type=int, required=True)
    p_ins.add_argument("--output", required=True)
    p_ins.add_argument("--round", type=int, choices=[1, 2], default=None)
    p_ins.add_argument("--steer", type=int, default=None, help="Inspect steer_<N> event log.")
    p_ins.add_argument("--event-type", default=None)
    p_ins.add_argument("--tail", action="store_true")
    p_ins.add_argument("--include-stderr-lines", type=int, default=40)
    p_ins.add_argument("--rex-bin", default=os.environ.get("REX_BIN"))
    return parser


def main() -> int:
    args = build_parser().parse_args()
    dispatch = {
        "preflight": cmd_preflight,
        "run": lambda a: execute_turn(a, mode="run"),
        "watch": cmd_watch,
        "pulse": cmd_pulse,
        "steer": cmd_steer,
        "resume": lambda a: execute_turn(a, mode="resume"),
        "fork": lambda a: execute_turn(a, mode="fork"),
        "inspect": cmd_inspect,
    }
    return dispatch[args.subcommand](args)


if __name__ == "__main__":
    sys.exit(main())
