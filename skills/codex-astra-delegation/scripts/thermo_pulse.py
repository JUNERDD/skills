#!/usr/bin/env python3
"""Real-time Thermobot structural quality telemetry (`thermo_pulse`) for live Rex/Codex turns."""

from __future__ import annotations

import json
import os
import pathlib
import re
import subprocess
import sys
from collections import defaultdict
from typing import Any

SCRIPT_DIR = pathlib.Path(__file__).resolve().parent

SOURCE_EXTS = {
    ".py", ".js", ".jsx", ".ts", ".tsx", ".mjs", ".cjs", ".go", ".rs",
    ".java", ".kt", ".kts", ".cs", ".rb", ".php", ".swift", ".c", ".cc",
    ".cpp", ".h", ".hpp", ".scala", ".vue", ".svelte", ".sh", ".bash", ".zsh",
}
DOCS_OR_CONFIG_EXTS = {
    ".md", ".mdx", ".rst", ".txt", ".json", ".yaml", ".yml", ".toml",
    ".ini", ".cfg", ".svg", ".lock",
}
EXCLUDED_DIRS = {
    ".git", "node_modules", "vendor", "dist", "build", "target", "coverage",
    ".venv", "venv", "__pycache__", ".next", ".nuxt", "tmp", "temp",
    "__snapshots__", "fixtures",
}
TEST_DIRS = {"test", "tests", "__tests__", "spec", "specs", "e2e"}
LOCK_FILES = {"package-lock.json", "pnpm-lock.yaml", "yarn.lock", "uv.lock", "Cargo.lock"}
SHARED_SEGMENTS = {"shared", "common", "core", "lib", "primitives", "ui", "middleware"}
SHARED_STEMS = {"dispatcher", "router", "middleware"}
CATCH_ALL_STEMS = {"utils", "util", "helpers", "helper", "common", "misc", "shared_utils"}
COMMON_SYMBOLS = {
    "main", "init", "setup", "index", "handler", "run", "start", "stop",
    "get", "set", "test", "create", "update", "delete", "list", "render",
}

HUNK_RE = re.compile(r"^@@ -\d+(?:,\d+)? \+(\d+)(?:,\d+)? @@")
FEATURE_IMPORT_RE = re.compile(
    r"""(?:from\s+['"]?[^'"]*\b(?:features?|pages|views|screens|routes|tenants)[/.]"""
    r"""|import\s+(?:.*?\s+from\s+)?['"][^'"]*\b(?:features?|pages|views|screens|routes|tenants)/"""
    r"""|require\(\s*['"][^'"]*\b(?:features?|pages|views|screens|routes|tenants)/)""",
)
TYPE_EROSION_RE = re.compile(
    r"(?:[:<,]\s*any\b|\bas\s+any\b|\bas\s+unknown\s+as\b|@ts-ignore\b|@ts-expect-error\b"
    r"|#\s*type:\s*ignore\b|\bcast\(\s*Any\b)"
)
SILENT_CATCH_INLINE_RE = re.compile(
    r"(?:\bcatch\s*(?:\([^)]*\))?\s*\{\s*\}|\bexcept(?:\s+[^:]+)?:\s*pass\b)"
)
EXCEPT_HEADER_RE = re.compile(r"^\s*except(?:\s+[^:]+)?:\s*(?:#.*)?$")
SHORTCUT_TAG_RE = re.compile(r"\b(HACK|WORKAROUND|FIXME)\b")
TEMPORAL_SLEEP_RE = re.compile(r"(?:\btime\.sleep\(|\basyncio\.sleep\(|\bsetTimeout\()")
FALLBACK_DEF_RE = re.compile(
    r"^\s*(?:export\s+)?(?:async\s+)?(?:def|function|class|interface|type)\s+([A-Za-z_][A-Za-z0-9_]*)"
)


def resolve_reinvention_script(explicit: str | None = None) -> pathlib.Path | None:
    raw = explicit or os.environ.get("THERMOBOT_REINVENTION_SCRIPT")
    candidates = [pathlib.Path(raw)] if raw else []
    candidates.extend([
        SCRIPT_DIR.parent.parent / "thermobot" / "scripts" / "reinvention_audit.py",
        pathlib.Path.home() / ".agents" / "skills" / "thermobot" / "scripts" / "reinvention_audit.py",
    ])
    for cand in candidates:
        if cand.is_file():
            return cand.resolve()
    return None


def classify_source_file(rel_path: str) -> tuple[bool, str]:
    p = pathlib.PurePosixPath(rel_path)
    parts_lower = {part.lower() for part in p.parts[:-1]}
    name_lower = p.name.lower()
    suffix_lower = p.suffix.lower()

    if parts_lower & EXCLUDED_DIRS or name_lower in LOCK_FILES:
        return False, "generated_or_excluded"
    if any(tok in name_lower for tok in (".min.", ".pb.", "_generated.", ".gen.", ".snap")):
        return False, "generated_or_snapshot"
    if parts_lower & TEST_DIRS or name_lower.startswith("test_") or any(
        name_lower.endswith(s) for s in (f"_test{suffix_lower}", f".test{suffix_lower}", f".spec{suffix_lower}")
    ):
        return False, "test"
    if "docs" in parts_lower or suffix_lower in DOCS_OR_CONFIG_EXTS:
        return False, "docs_or_config"
    if suffix_lower in SOURCE_EXTS:
        return True, ""
    return False, "non_source"


def _head_file_lines(workdir: pathlib.Path, rel_path: str) -> tuple[bool, int]:
    proc = subprocess.run(
        ["git", "show", f"HEAD:{rel_path}"],
        cwd=str(workdir), capture_output=True, text=True, errors="replace", check=False,
    )
    if proc.returncode != 0:
        return False, 0
    return True, len(proc.stdout.splitlines())


def _added_lines(workdir: pathlib.Path, rel_path: str, tracked_at_head: bool, full_text: str) -> list[tuple[int, str]]:
    if not tracked_at_head:
        return [(idx, line) for idx, line in enumerate(full_text.splitlines(), start=1)]
    proc = subprocess.run(
        ["git", "diff", "-U0", "--no-color", "HEAD", "--", rel_path],
        cwd=str(workdir), capture_output=True, text=True, errors="replace", check=False,
    )
    if proc.returncode != 0:
        return []
    added: list[tuple[int, str]] = []
    cur_line = 0
    for raw in proc.stdout.splitlines():
        m = HUNK_RE.match(raw)
        if m:
            cur_line = int(m.group(1))
            continue
        if raw.startswith("+") and not raw.startswith("+++"):
            added.append((cur_line, raw[1:]))
            cur_line += 1
        elif not raw.startswith("-"):
            cur_line += 1
    return added


def _is_shared_layer_path(rel_path: str) -> bool:
    p = pathlib.PurePosixPath(rel_path)
    dir_parts = {seg.lower() for seg in p.parts[:-1]}
    return bool(dir_parts & SHARED_SEGMENTS) or p.stem.lower() in SHARED_STEMS


LINE_SHORTCUT_RULES: tuple[tuple[str, str, re.Pattern[str], bool, bool, str], ...] = (
    (
        "shared_layer_pollution", "high", FEATURE_IMPORT_RE, True, False,
        "Shared/neutral layer imports concrete feature/route code; keep specialization in the feature or invert via a feature-agnostic contract.",
    ),
    (
        "root_cause_masking", "high", SILENT_CATCH_INLINE_RE, False, False,
        "Inline catch-and-ignore masks bad state; repair the invariant at its owner.",
    ),
    (
        "type_contract_erosion", "medium", TYPE_EROSION_RE, False, True,
        "Loose any/type-ignore weakens boundary contracts; preserve concrete domain types.",
    ),
    (
        "hidden_temporal_coupling", "medium", TEMPORAL_SLEEP_RE, False, False,
        "Timing sleep added in source; verify an event/lifecycle owner is not bypassed (explicit backoff/rate-limiters exempt).",
    ),
    (
        "unbounded_shortcut_marker", "medium", SHORTCUT_TAG_RE, False, True,
        "Corroborate intentional exception scope/owner/exit trigger or resolve the underlying cause.",
    ),
)


def _scan_shortcuts_for_file(
    rel_path: str, current_lines: int, added: list[tuple[int, str]], is_shared: bool
) -> list[dict[str, Any]]:
    leads: list[dict[str, Any]] = []
    if pathlib.PurePosixPath(rel_path).stem.lower() in CATCH_ALL_STEMS and len(added) >= 6:
        leads.append({
            "lens": "catch_all_module", "severity_hint": "medium",
            "path": rel_path, "line": added[0][0], "excerpt": f"+{len(added)} added lines in {rel_path}",
            "check": "Avoid catch-all utils/helpers/common growth; place logic with its canonical concept owner.",
        })

    prev_except_line: int | None = None
    for line_no, text in added:
        stripped = text.strip()
        if not stripped:
            continue
        is_comment = stripped.startswith(("#", "//", "/*", "*"))
        if prev_except_line is not None and line_no == prev_except_line + 1 and stripped == "pass":
            leads.append({
                "lens": "root_cause_masking", "severity_hint": "high",
                "path": rel_path, "line": prev_except_line, "excerpt": "except ...: pass",
                "check": "Silent exception swallowing masks root causes; fix the upstream producer or handle specific boundary errors.",
            })
        prev_except_line = line_no if EXCEPT_HEADER_RE.match(text) else None

        for lens, sev, pattern, shared_only, check_comments, guidance in LINE_SHORTCUT_RULES:
            if (not shared_only or is_shared) and (check_comments or not is_comment) and pattern.search(text):
                leads.append({
                    "lens": lens, "severity_hint": sev,
                    "path": rel_path, "line": line_no, "excerpt": stripped[:180], "check": guidance,
                })
        if current_lines >= 300 and not is_comment and len(text) >= 220 and text.count(";") >= 3:
            leads.append({
                "lens": "count_only_compaction", "severity_hint": "high",
                "path": rel_path, "line": line_no, "excerpt": stripped[:180],
                "check": "Reject dense horizontal statement stacking; decompose responsibilities instead of squeezing under 350 lines.",
            })
    return leads[:12]


def _run_reinvention_scan(
    workdir: pathlib.Path, focus_paths: list[str], explicit_script: str | None = None
) -> dict[str, Any]:
    if not focus_paths:
        return {"scanner": "none", "exact_duplicate_files": [], "near_duplicate_files": [], "duplicate_symbols": [], "signal_lines": []}

    audit_script = resolve_reinvention_script(explicit_script)
    if audit_script is not None:
        cmd = [sys.executable, str(audit_script), str(workdir), "--format", "json"]
        for fp in focus_paths:
            cmd.extend(["--focus", fp])
        try:
            proc = subprocess.run(cmd, capture_output=True, text=True, timeout=8, check=False)
            if proc.returncode == 0 and proc.stdout.strip():
                raw = json.loads(proc.stdout)
                return {
                    "scanner": "thermobot/reinvention_audit.py",
                    "exact_duplicate_files": list(raw.get("exact_duplicate_files") or [])[:5],
                    "near_duplicate_files": list(raw.get("near_duplicate_files") or [])[:5],
                    "duplicate_symbols": [
                        {"kind": s.get("kind"), "name": s.get("name"), "paths": s.get("paths")}
                        for s in list(raw.get("duplicate_symbols") or [])[:8]
                    ],
                    "signal_lines": list(raw.get("reinvention_signals") or [])[:6],
                }
        except (OSError, subprocess.TimeoutExpired, json.JSONDecodeError):
            pass

    # Built-in lightweight symbol-collision fallback when thermobot is not co-installed.
    focus_set = set(focus_paths)
    sym_map: dict[str, set[str]] = defaultdict(set)
    for root_dir, dirnames, filenames in os.walk(workdir):
        dirnames[:] = [d for d in dirnames if d not in EXCLUDED_DIRS]
        for fname in filenames:
            fpath = pathlib.Path(root_dir) / fname
            if fpath.suffix.lower() not in SOURCE_EXTS:
                continue
            rel_p = fpath.relative_to(workdir).as_posix()
            is_src, _ = classify_source_file(rel_p)
            if not is_src:
                continue
            try:
                txt = fpath.read_text(encoding="utf-8", errors="ignore")
            except OSError:
                continue
            for m in FALLBACK_DEF_RE.finditer(txt):
                sym = m.group(1)
                if len(sym) >= 4 and sym.lower() not in COMMON_SYMBOLS:
                    sym_map[sym].add(rel_p)
    collisions = [
        {"kind": "symbol", "name": name, "paths": sorted(paths)}
        for name, paths in sorted(sym_map.items())
        if len(paths) >= 2 and (paths & focus_set)
    ][:8]
    return {
        "scanner": "builtin_symbol_fallback",
        "exact_duplicate_files": [], "near_duplicate_files": [],
        "duplicate_symbols": collisions, "signal_lines": [],
    }


def compute_thermo_pulse(
    *,
    workdir: pathlib.Path,
    pre_git: dict[str, Any] | None,
    live_git: dict[str, Any] | None,
    explicit_audit_script: str | None = None,
) -> dict[str, Any]:
    """Compute read-only real-time Thermobot structural quality leads on attributable subtask edits."""
    if not workdir.is_dir() or not (live_git or {}).get("is_git_repo"):
        return {"enabled": False, "status": "unavailable", "steer_candidates_count": 0}

    pre_dirty = set((pre_git or {}).get("dirty_source_paths") or [])
    cur_dirty = list((live_git or {}).get("dirty_source_paths") or [])
    attributable = [p for p in cur_dirty if p not in pre_dirty]

    gate: dict[str, Any] = {
        "crossed_350": [], "growing_over_350": [], "shrunk_or_steady_over_350": [],
        "approaching_350": [], "under_350_count": 0, "excluded": [],
    }
    shared_touches: list[str] = []
    shortcut_leads: list[dict[str, Any]] = []
    maintained_focus: list[str] = []

    for rel_path in attributable:
        abs_path = workdir / rel_path
        if not abs_path.is_file():
            continue
        is_src, excl_reason = classify_source_file(rel_path)
        if not is_src:
            if len(gate["excluded"]) < 15:
                gate["excluded"].append({"path": rel_path, "reason": excl_reason})
            continue

        maintained_focus.append(rel_path)
        text = abs_path.read_text(encoding="utf-8", errors="replace")
        cur_lines = len(text.splitlines())
        tracked_at_head, base_lines = _head_file_lines(workdir, rel_path)
        delta = cur_lines - base_lines
        entry = {"path": rel_path, "baseline_lines": base_lines, "current_lines": cur_lines, "delta_lines": delta}

        if cur_lines < 350:
            gate["under_350_count"] += 1
            if cur_lines >= 315 and delta >= 25:
                gate["approaching_350"].append(entry)
        elif base_lines < 350:
            gate["crossed_350"].append(entry)
        elif delta > 0:
            gate["growing_over_350"].append(entry)
        else:
            gate["shrunk_or_steady_over_350"].append(entry)

        is_shared = _is_shared_layer_path(rel_path)
        if is_shared:
            shared_touches.append(rel_path)
        added = _added_lines(workdir, rel_path, tracked_at_head, text)
        shortcut_leads.extend(_scan_shortcuts_for_file(rel_path, cur_lines, added, is_shared))

    reinvention = _run_reinvention_scan(workdir, maintained_focus, explicit_audit_script)
    high_shortcut_count = sum(1 for item in shortcut_leads if item["severity_hint"] == "high")
    major_over_350_growth = sum(1 for item in gate["growing_over_350"] if item["delta_lines"] >= 15)
    dup_file_hits = len(reinvention["exact_duplicate_files"]) + len(reinvention["near_duplicate_files"])

    steer_candidates = len(gate["crossed_350"]) + major_over_350_growth + high_shortcut_count + dup_file_hits
    has_advisory = bool(
        gate["approaching_350"] or gate["growing_over_350"] or shortcut_leads or shared_touches
        or reinvention["duplicate_symbols"] or reinvention["signal_lines"]
    )
    status = "drift_suspected" if steer_candidates > 0 else ("advisory" if has_advisory else "clean")

    return {
        "enabled": True, "status": status, "steer_candidates_count": steer_candidates,
        "attributable_source_files": maintained_focus, "line_gate_350": gate,
        "shared_layer_touches": shared_touches, "reinvention_leads": reinvention,
        "shortcut_leads": shortcut_leads[:20],
        "shepherd_guidance": (
            "Treat pulse items as structural leads: trace baseline ownership (file:line) and divergence before steering. "
            "Never flatten load-bearing concurrency/recovery guards, never relocate feature logic into another shared file, "
            "and never use count-only compaction to game the 350-line gate."
        ),
    }
