#!/usr/bin/env python3
"""Active concurrency slot leasing and read-only auth-mode detection for Codex delegation."""

from __future__ import annotations

import fcntl
import json
import os
import pathlib
import time
from typing import Any

from rex_backend import get_block_process_state

DEFAULT_MAX_CONCURRENT = 3
PENDING_LAUNCH_TTL_SECONDS = 90.0


class ConcurrencyLimitError(Exception):
    """Raised when active Codex runs have reached the configured --max-concurrent cap."""

    def __init__(self, max_concurrent: int, active_slots: list[dict[str, Any]]) -> None:
        self.max_concurrent = max_concurrent
        self.active_slots = active_slots
        summary = ", ".join(
            f"{slot.get('label') or slot.get('workdir')} ({slot.get('block_id') or slot.get('state')})"
            for slot in active_slots[:5]
        )
        super().__init__(
            f"Active Codex concurrency limit reached ({len(active_slots)}/{max_concurrent}): {summary}. "
            "Wait for an active run to finish or pass --max-concurrent / --concurrency-wait-seconds."
        )


def default_max_concurrent() -> int:
    """Resolve default active concurrency cap from CODEX_ASTRA_MAX_CONCURRENT or Pro-safe default (3)."""
    raw = os.environ.get("CODEX_ASTRA_MAX_CONCURRENT", "").strip()
    if not raw:
        return DEFAULT_MAX_CONCURRENT
    try:
        return max(0, int(raw))
    except ValueError:
        return DEFAULT_MAX_CONCURRENT


def detect_auth_mode() -> dict[str, Any]:
    """Detect whether Codex uses API-key billing or local CLI login without reading any secrets."""
    if os.environ.get("OPENAI_API_KEY", "").strip():
        return {
            "mode": "api_key_env",
            "recommended_max_concurrent": 0,
            "note": "OPENAI_API_KEY detected; metered API billing supports higher concurrency if desired.",
        }
    codex_home = pathlib.Path(os.environ.get("CODEX_HOME") or (pathlib.Path.home() / ".codex"))
    if (codex_home / "auth.json").is_file():
        return {
            "mode": "codex_cli_login",
            "recommended_max_concurrent": DEFAULT_MAX_CONCURRENT,
            "note": "Local Codex CLI subscription auth detected; keep active concurrency bounded (default 3 for Pro, 2 for Plus).",
        }
    return {
        "mode": "unknown",
        "recommended_max_concurrent": DEFAULT_MAX_CONCURRENT,
        "note": "No OPENAI_API_KEY or $CODEX_HOME/auth.json found; relying on Codex CLI default credential store.",
    }


def _pid_alive(pid: int) -> bool:
    if pid <= 1:
        return False
    try:
        os.kill(pid, 0)
        return True
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    except OSError:
        return False


def _is_slot_stale(slot: dict[str, Any], resolved_rex: str | None, now: float) -> bool:
    run_dir_raw = slot.get("run_dir")
    if isinstance(run_dir_raw, str) and run_dir_raw:
        active_file = pathlib.Path(run_dir_raw) / "active_turn.json"
        if active_file.is_file():
            try:
                turn_data = json.loads(active_file.read_text(encoding="utf-8"))
                if isinstance(turn_data, dict) and turn_data.get("finalized") is True:
                    return True
            except (OSError, json.JSONDecodeError):
                pass

    if slot.get("state") == "launching":
        pid = slot.get("owner_pid")
        age = now - float(slot.get("acquired_epoch", now))
        if isinstance(pid, int) and not _pid_alive(pid):
            return True
        if age > PENDING_LAUNCH_TTL_SECONDS:
            return True
        return False

    rex_sid = slot.get("rex_session_id")
    block_id = slot.get("block_id")
    if resolved_rex and rex_sid and block_id:
        proc = get_block_process_state(
            resolved_rex,
            {"rex_session_id": rex_sid, "block_id": block_id, "server": slot.get("rex_server")},
        )
        if proc is None or proc.get("last_exit") is not None:
            return True
    return False


class ActiveSlotRegistry:
    """File-locked lease registry bounding active parallel Codex CLI runs."""

    def __init__(self, lock_dir: pathlib.Path, max_concurrent: int) -> None:
        self.lock_dir = lock_dir
        self.max_concurrent = max(0, int(max_concurrent))
        self.lock_file = self.lock_dir / "slots.lock"
        self.state_file = self.lock_dir / "active_slots.json"

    def _read_slots(self) -> dict[str, dict[str, Any]]:
        if not self.state_file.is_file():
            return {}
        try:
            payload = json.loads(self.state_file.read_text(encoding="utf-8"))
            slots = payload.get("slots") if isinstance(payload, dict) else None
            if isinstance(slots, dict):
                return {str(k): v for k, v in slots.items() if isinstance(v, dict)}
        except (OSError, json.JSONDecodeError):
            pass
        return {}

    def _write_slots(self, slots: dict[str, dict[str, Any]]) -> None:
        tmp_path = self.state_file.with_suffix(".tmp")
        tmp_path.write_text(json.dumps({"slots": slots}, indent=2), encoding="utf-8")
        tmp_path.replace(self.state_file)

    def _prune(self, slots: dict[str, dict[str, Any]], resolved_rex: str | None) -> dict[str, dict[str, Any]]:
        now = time.time()
        return {k: v for k, v in slots.items() if not _is_slot_stale(v, resolved_rex, now)}

    def list_active(self, resolved_rex: str | None = None) -> list[dict[str, Any]]:
        self.lock_dir.mkdir(parents=True, exist_ok=True)
        with open(self.lock_file, "a+", encoding="utf-8") as handle:
            fcntl.flock(handle.fileno(), fcntl.LOCK_EX)
            try:
                raw = self._read_slots()
                pruned = self._prune(raw, resolved_rex)
                if len(pruned) != len(raw):
                    self._write_slots(pruned)
                return list(pruned.values())
            finally:
                fcntl.flock(handle.fileno(), fcntl.LOCK_UN)

    def acquire(
        self,
        slot_key: str,
        metadata: dict[str, Any],
        *,
        resolved_rex: str | None = None,
        wait_seconds: float = 0.0,
    ) -> tuple[dict[str, Any], float]:
        """Acquire or refresh slot_key; raises ConcurrencyLimitError if full past wait_seconds."""
        self.lock_dir.mkdir(parents=True, exist_ok=True)
        deadline = time.monotonic() + max(0.0, float(wait_seconds))
        start = time.monotonic()
        while True:
            with open(self.lock_file, "a+", encoding="utf-8") as handle:
                fcntl.flock(handle.fileno(), fcntl.LOCK_EX)
                try:
                    slots = self._prune(self._read_slots(), resolved_rex)
                    already_held = slot_key in slots
                    if self.max_concurrent > 0 and not already_held and len(slots) >= self.max_concurrent:
                        self._write_slots(slots)
                        active_snapshot = list(slots.values())
                    else:
                        record = {
                            **metadata,
                            "slot_key": slot_key,
                            "state": "launching",
                            "owner_pid": os.getpid(),
                            "acquired_epoch": round(time.time(), 3),
                        }
                        slots[slot_key] = record
                        self._write_slots(slots)
                        return record, round(max(0.0, time.monotonic() - start), 4)
                finally:
                    fcntl.flock(handle.fileno(), fcntl.LOCK_UN)

            if time.monotonic() >= deadline:
                raise ConcurrencyLimitError(self.max_concurrent, active_snapshot)
            time.sleep(min(0.5, max(0.05, deadline - time.monotonic())))

    def bind_rex_block(self, slot_key: str, rex_meta: dict[str, Any]) -> None:
        self.lock_dir.mkdir(parents=True, exist_ok=True)
        with open(self.lock_file, "a+", encoding="utf-8") as handle:
            fcntl.flock(handle.fileno(), fcntl.LOCK_EX)
            try:
                slots = self._read_slots()
                if slot_key in slots:
                    slots[slot_key].update({
                        "state": "running",
                        "rex_session_id": rex_meta.get("rex_session_id"),
                        "window_id": rex_meta.get("window_id"),
                        "block_id": rex_meta.get("block_id"),
                        "rex_server": rex_meta.get("server"),
                    })
                    self._write_slots(slots)
            finally:
                fcntl.flock(handle.fileno(), fcntl.LOCK_UN)

    def release(self, slot_key: str) -> bool:
        if not self.lock_dir.exists():
            return False
        with open(self.lock_file, "a+", encoding="utf-8") as handle:
            fcntl.flock(handle.fileno(), fcntl.LOCK_EX)
            try:
                slots = self._read_slots()
                removed = slots.pop(slot_key, None) is not None
                if removed:
                    self._write_slots(slots)
                return removed
            finally:
                fcntl.flock(handle.fileno(), fcntl.LOCK_UN)
