#!/usr/bin/env python3
"""Create, inspect, and validate directory-backed plan-mode Markdown workspaces."""

from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import shutil
import sys
from pathlib import Path
from urllib.parse import unquote


REQUIRED_PLAN_HEADINGS_DIR = [
    "## Summary",
    "## Plan Artifacts",
    "## Clarifying Questions",
    "## File And Code References",
    "## Plan Todos",
    "## Grill-Me Outcome",
    "## Build From Plan",
    "## Validation",
    "## Risks",
    "## Approval",
]

REQUIRED_PLAN_HEADINGS_SINGLE = [
    heading for heading in REQUIRED_PLAN_HEADINGS_DIR if heading != "## Plan Artifacts"
]

REQUIRED_RESEARCH_HEADINGS = [
    "## Scope And Questions",
    "## Codebase Findings",
    "## Constraints And Conventions",
    "## Open Unknowns",
]

REQUIRED_DESIGN_HEADINGS = [
    "## Architecture Overview",
    "## Contracts And Data Flow",
    "## Migration And Compatibility",
    "## Failure Modes And Safeguards",
]

REQUIRED_DECISIONS_HEADINGS = [
    "## Confirmed Decisions",
    "## Rejected Alternatives",
    "## Deferred Or Scoped-Out Items",
]

REQUIRED_TASK_HEADINGS = [
    "## Objective And Scope",
    "## Target Files And Contracts",
    "## Task Todos",
    "## Verification",
]

PLACEHOLDER_RE = re.compile(r"\b(TBD|TODO|PLACEHOLDER)\b|\[fill[^\]]*\]", re.IGNORECASE)
MARKDOWN_LINK_RE = re.compile(r"(?<!!)\[[^\]]*\]\(([^)]+)\)")
CHECKBOX_RE = re.compile(r"^\s*[-*]\s+\[([ xX])\]\s+", re.MULTILINE)
HEADING_H2_RE = re.compile(r"^##\s+.+$", re.MULTILINE)
SCHEME_RE = re.compile(r"^[a-zA-Z][a-zA-Z0-9+.-]*:")
FENCE_START_RE = re.compile(r"^(\s*)(`{3,}|~{3,})")


def slugify(value: str) -> str:
    slug = re.sub(r"[^a-zA-Z0-9]+", "-", value.lower()).strip("-")
    return slug[:64].strip("-") or "plan"


def resolve_workspace(value: str | None) -> Path:
    if value:
        return Path(value).expanduser().resolve()
    return Path.cwd().resolve()


def choose_plan_dir(workspace: Path) -> Path:
    for relative in ("docs/plans", "plans", ".codex/plans"):
        candidate = workspace / relative
        if candidate.is_dir():
            return candidate
    return workspace / "docs" / "plans"


def unique_file_path(base_path: Path, force: bool, reuse_existing: bool) -> Path:
    if reuse_existing and base_path.exists():
        return base_path
    if force or not base_path.exists():
        return base_path

    stem = base_path.stem
    suffix = base_path.suffix
    parent = base_path.parent
    counter = 2
    while True:
        candidate = parent / f"{stem}-{counter}{suffix}"
        if not candidate.exists():
            return candidate
        counter += 1


def unique_dir_path(
    base_dir: Path,
    force: bool,
    reuse_existing: bool,
    check_plan_file_only: bool = False,
) -> Path:
    plan_file = base_dir / "plan.md"
    if reuse_existing and (plan_file.exists() or base_dir.exists()):
        return base_dir
    if force:
        return base_dir
    exists = plan_file.exists() if check_plan_file_only else base_dir.exists()
    if not exists:
        return base_dir

    name = base_dir.name
    parent = base_dir.parent
    counter = 2
    while True:
        candidate = parent / f"{name}-{counter}"
        candidate_exists = (
            (candidate / "plan.md").exists() if check_plan_file_only else candidate.exists()
        )
        if not candidate_exists:
            return candidate
        counter += 1


def resolve_init_target(
    workspace: Path,
    raw_path: str | None,
    title: str,
    slug: str | None,
    created: str,
    force: bool,
    reuse_existing: bool,
) -> tuple[str, Path | None, Path]:
    if not raw_path:
        container = choose_plan_dir(workspace)
        base_dir = (container / f"{created}-{slugify(slug or title)}").resolve()
        plan_dir = unique_dir_path(base_dir, force=force, reuse_existing=reuse_existing)
        return "directory", plan_dir, plan_dir / "plan.md"

    path = Path(raw_path).expanduser()
    if not path.is_absolute():
        path = workspace / path
    path = path.resolve()

    if path.name.lower() == "plan.md":
        plan_dir = unique_dir_path(
            path.parent,
            force=force,
            reuse_existing=reuse_existing,
            check_plan_file_only=True,
        )
        return "directory", plan_dir, plan_dir / "plan.md"

    if path.suffix.lower() == ".md":
        plan_file = unique_file_path(path, force=force, reuse_existing=reuse_existing)
        return "single-file", None, plan_file

    plan_dir = unique_dir_path(
        path,
        force=force,
        reuse_existing=reuse_existing,
        check_plan_file_only=True,
    )
    return "directory", plan_dir, plan_dir / "plan.md"


def resolve_existing_target(raw_path: str) -> tuple[str, Path | None, Path]:
    path = Path(raw_path).expanduser().resolve()
    if path.is_dir() or path.suffix.lower() != ".md":
        return "directory", path, path / "plan.md"
    if path.name.lower() == "plan.md":
        return "directory", path.parent, path
    return "single-file", None, path


def write_json_output(output_path: str, payload: dict) -> Path:
    dest = Path(output_path).expanduser().resolve()
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    return dest


def render_plan_template(title: str, status: str, created: str, mode: str) -> str:
    artifacts_block = ""
    if mode == "directory":
        artifacts_block = """
## Plan Artifacts

- [plan.md](./plan.md) - Entrypoint plan, todos, and approval state
"""

    return f"""# {title}

Status: {status}
Created: {created}
Approval: Awaiting user approval

## Summary

TBD
{artifacts_block}
## Clarifying Questions

- [ ] TBD

## File And Code References

- TBD

## Plan Todos

- [ ] TBD

## Grill-Me Outcome

- Transcript: Not run
- Outcome: Not run
- Summary: TBD

## Build From Plan

- Ready to build: No
- Selected todos: TBD
- Execution notes: TBD

## Validation

- TBD

## Risks

- TBD

## Approval

- Status: {status}
"""


def render_companion_template(kind: str, title: str, slug: str | None = None) -> str:
    if kind == "research":
        return f"""# {title}

## Scope And Questions

- TBD

## Codebase Findings

- TBD

## Constraints And Conventions

- TBD

## Open Unknowns

- TBD
"""
    if kind == "design":
        return f"""# {title}

## Architecture Overview

TBD

## Contracts And Data Flow

- TBD

## Migration And Compatibility

- TBD

## Failure Modes And Safeguards

- TBD
"""
    if kind == "decisions":
        return f"""# {title}

## Confirmed Decisions

- TBD

## Rejected Alternatives

- TBD

## Deferred Or Scoped-Out Items

- TBD
"""
    if kind == "task":
        shard_label = slug or slugify(title)
        return f"""# {title}

Shard: {shard_label}

## Objective And Scope

TBD

## Target Files And Contracts

- TBD

## Task Todos

- [ ] TBD

## Verification

- TBD
"""
    raise ValueError(f"unsupported companion kind: {kind}")


def mask_code_preserving_lines(text: str) -> str:
    """Replace fenced code blocks and inline code spans with spaces while preserving newlines."""
    lines = text.splitlines(keepends=True)
    out_lines: list[str] = []
    in_fence = False
    fence_char = ""
    fence_len = 0

    for line in lines:
        line_ending = ""
        if line.endswith("\r\n"):
            body, line_ending = line[:-2], "\r\n"
        elif line.endswith("\n"):
            body, line_ending = line[:-1], "\n"
        else:
            body = line

        if not in_fence:
            match = FENCE_START_RE.match(body)
            if match:
                marker = match.group(2)
                in_fence = True
                fence_char = marker[0]
                fence_len = len(marker)
                out_lines.append(" " * len(body) + line_ending)
                continue
            out_lines.append(mask_inline_code(body) + line_ending)
        else:
            stripped = body.lstrip()
            if (
                stripped.startswith(fence_char * fence_len)
                and stripped.strip(fence_char).strip() == ""
            ):
                in_fence = False
                fence_char = ""
                fence_len = 0
            out_lines.append(" " * len(body) + line_ending)

    return "".join(out_lines)


def mask_inline_code(line: str) -> str:
    """Mask backtick-delimited inline code spans on a single line with spaces."""
    chars = list(line)
    i = 0
    n = len(chars)
    while i < n:
        if chars[i] == "`":
            tick_start = i
            while i < n and chars[i] == "`":
                i += 1
            tick_count = i - tick_start
            close_idx = line.find("`" * tick_count, i)
            if close_idx != -1:
                end_idx = close_idx + tick_count
                for idx in range(tick_start, end_idx):
                    chars[idx] = " "
                i = end_idx
                continue
        else:
            i += 1
    return "".join(chars)


def find_section_span(text: str, heading: str) -> tuple[int, int] | None:
    """Return (content_start, section_end) byte/char offsets for a level-2 heading."""
    pattern = re.compile(rf"^{re.escape(heading)}[ \t]*$", re.MULTILINE)
    match = pattern.search(text)
    if not match:
        return None
    content_start = match.end()
    next_heading = HEADING_H2_RE.search(text, content_start)
    section_end = next_heading.start() if next_heading else len(text)
    return content_start, section_end


def extract_section(text: str, heading: str) -> str:
    span = find_section_span(text, heading)
    if not span:
        return ""
    return text[span[0] : span[1]]


def extract_markdown_links(masked_text: str) -> list[tuple[int, str]]:
    """Return list of (1-based line number, raw target) for Markdown links."""
    results: list[tuple[int, str]] = []
    for match in MARKDOWN_LINK_RE.finditer(masked_text):
        raw_target = match.group(1).strip()
        if raw_target.startswith("<") and raw_target.endswith(">"):
            raw_target = raw_target[1:-1].strip()
        else:
            # Strip optional Markdown link title: (path "title")
            parts = raw_target.split(None, 1)
            raw_target = parts[0] if parts else ""
        line_no = masked_text.count("\n", 0, match.start()) + 1
        if raw_target:
            results.append((line_no, raw_target))
    return results


def is_relative_link_target(target: str) -> bool:
    if not target or target.startswith("#"):
        return False
    if SCHEME_RE.match(target):
        return False
    return True


def resolve_relative_link(source_md: Path, target: str) -> Path | None:
    path_part = target.split("#", 1)[0].split("?", 1)[0]
    if not path_part:
        return None
    decoded = unquote(path_part)
    candidate = Path(decoded)
    if candidate.is_absolute():
        return candidate.resolve()
    return (source_md.parent / candidate).resolve()


def register_artifact_link(
    plan_file: Path,
    plan_dir: Path,
    artifact_path: Path,
    summary: str,
    update_existing_summary: bool = False,
) -> None:
    rel_posix = artifact_path.resolve().relative_to(plan_dir.resolve()).as_posix()
    rel_href = f"./{rel_posix}"
    bullet_line = f"- [{rel_posix}]({rel_href}) - {summary}"

    text = plan_file.read_text(encoding="utf-8")
    span = find_section_span(text, "## Plan Artifacts")
    if not span:
        summary_span = find_section_span(text, "## Summary")
        insert_pos = summary_span[1] if summary_span else len(text)
        prefix = text[:insert_pos].rstrip("\n")
        suffix = text[insert_pos:].lstrip("\n")
        block = (
            "\n\n## Plan Artifacts\n\n"
            "- [plan.md](./plan.md) - Entrypoint plan, todos, and approval state\n"
            f"{bullet_line}\n\n"
        )
        plan_file.write_text(prefix + block + suffix, encoding="utf-8")
        return

    sec_start, sec_end = span
    section_body = text[sec_start:sec_end]
    lines = section_body.splitlines()
    found_idx: int | None = None
    for idx, line in enumerate(lines):
        if f"({rel_href})" in line or f"({rel_posix})" in line:
            found_idx = idx
            break

    if found_idx is not None:
        if update_existing_summary:
            lines[found_idx] = bullet_line
            new_body = "\n".join(lines)
            if section_body.endswith("\n"):
                new_body += "\n"
            plan_file.write_text(text[:sec_start] + new_body + text[sec_end:], encoding="utf-8")
        return

    body_stripped = section_body.rstrip("\n")
    if body_stripped:
        new_section = f"{body_stripped}\n{bullet_line}\n\n"
    else:
        new_section = f"\n\n{bullet_line}\n\n"
    updated = text[:sec_start] + new_section + text[sec_end:].lstrip("\n")
    plan_file.write_text(updated, encoding="utf-8")


def update_grill_me_section(
    plan_file: Path,
    outcome_value: str,
    transcript_value: str | None = None,
    summary_value: str | None = None,
) -> None:
    text = plan_file.read_text(encoding="utf-8")
    span = find_section_span(text, "## Grill-Me Outcome")
    if not span:
        return

    sec_start, sec_end = span
    section_body = text[sec_start:sec_end]
    lines = section_body.splitlines()

    def set_bullet(prefix: str, new_value: str) -> None:
        for idx, line in enumerate(lines):
            if line.strip().startswith(prefix):
                lines[idx] = f"{prefix} {new_value}"
                return
        lines.append(f"{prefix} {new_value}")

    if transcript_value is not None:
        set_bullet("- Transcript:", transcript_value)
    set_bullet("- Outcome:", outcome_value)
    if summary_value is not None:
        set_bullet("- Summary:", summary_value)

    new_body = "\n".join(lines).rstrip("\n") + "\n\n"
    updated = text[:sec_start] + new_body + text[sec_end:].lstrip("\n")
    plan_file.write_text(updated, encoding="utf-8")


def is_hidden_relative(path: Path, root: Path) -> bool:
    rel_parts = path.relative_to(root).parts
    return any(part.startswith(".") for part in rel_parts)


def collect_directory_md_files(plan_dir: Path) -> list[Path]:
    files: list[Path] = []
    for item in sorted(plan_dir.rglob("*.md")):
        if item.is_file() and not is_hidden_relative(item, plan_dir):
            files.append(item.resolve())
    return files


def count_checkboxes(text: str) -> dict[str, int]:
    masked = mask_code_preserving_lines(text)
    matches = CHECKBOX_RE.findall(masked)
    completed = sum(1 for mark in matches if mark.lower() == "x")
    pending = sum(1 for mark in matches if mark == " ")
    return {"total": completed + pending, "completed": completed, "pending": pending}


def parse_header_field(text: str, field_name: str) -> str | None:
    match = re.search(rf"^{re.escape(field_name)}:\s*(.+)$", text, re.MULTILINE)
    return match.group(1).strip() if match else None


def parse_bullet_field(section_text: str, field_name: str) -> str | None:
    match = re.search(rf"^\s*-\s+{re.escape(field_name)}:\s*(.+)$", section_text, re.MULTILINE)
    return match.group(1).strip() if match else None


def collect_plan_referenced_paths(plan_file: Path, plan_text: str) -> set[Path]:
    masked = mask_code_preserving_lines(plan_text)
    referenced: set[Path] = set()
    for _, target in extract_markdown_links(masked):
        if not is_relative_link_target(target):
            continue
        resolved = resolve_relative_link(plan_file, target)
        if resolved is not None:
            referenced.add(resolved)
    return referenced


def find_unindexed_files(plan_dir: Path, plan_file: Path, plan_text: str) -> list[str]:
    referenced = collect_plan_referenced_paths(plan_file, plan_text)
    plan_dir_resolved = plan_dir.resolve()
    plan_file_resolved = plan_file.resolve()
    grill_dir = (plan_dir_resolved / "grill-me").resolve()

    has_indexed_grill_outcome = any(
        ref.parent == grill_dir and ref.name.startswith("outcome-") and ref.suffix == ".md"
        for ref in referenced
    )

    unindexed: list[str] = []
    for md_file in collect_directory_md_files(plan_dir_resolved):
        if md_file == plan_file_resolved:
            continue
        if md_file in referenced:
            continue
        if (
            md_file.parent == grill_dir
            and md_file.name.startswith("session-")
            and has_indexed_grill_outcome
        ):
            continue
        unindexed.append(md_file.relative_to(plan_dir_resolved).as_posix())
    return unindexed


def command_init(args: argparse.Namespace) -> int:
    workspace = resolve_workspace(args.workspace)
    title = args.title.strip()
    if not title:
        print("title is required", file=sys.stderr)
        return 2

    created = args.date or dt.date.today().isoformat()
    mode, plan_dir, plan_file = resolve_init_target(
        workspace=workspace,
        raw_path=args.path,
        title=title,
        slug=args.slug,
        created=created,
        force=args.force,
        reuse_existing=args.reuse_existing,
    )

    reused = bool(args.reuse_existing and plan_file.exists())
    if not reused:
        plan_file.parent.mkdir(parents=True, exist_ok=True)
        plan_file.write_text(
            render_plan_template(title=title, status=args.status, created=created, mode=mode),
            encoding="utf-8",
        )

    payload = {
        "ok": True,
        "command": "init",
        "mode": mode,
        "reused": reused,
        "plan_dir": str(plan_dir) if plan_dir else None,
        "plan_file": str(plan_file),
        "artifact_path": str(plan_file),
    }
    if args.output:
        out_path = write_json_output(args.output, payload)
        print(f"Success! Output written to: {out_path} (plan: {plan_file})")
    else:
        print(plan_file)
    return 0


def default_summary_for_kind(kind: str, title: str, slug: str | None) -> str:
    if kind == "research":
        return "Codebase traces, constraints, and supporting evidence"
    if kind == "design":
        return "Architecture, data/API contracts, diagrams, and migration details"
    if kind == "decisions":
        return "Settled architectural tradeoffs, rejected options, and Q&A conclusions"
    if kind == "task":
        label = title if title else (slug or "shard")
        return f"Execution shard: {label}"
    if kind == "grill-outcome":
        return "Planning-ready Grill-Me outcome"
    return "Supporting plan artifact"


def default_title_for_kind(kind: str, slug: str | None) -> str:
    if kind == "research":
        return "Research And Codebase Context"
    if kind == "design":
        return "Architecture And Contract Design"
    if kind == "decisions":
        return "Decisions And Tradeoffs"
    if kind == "task":
        label = (slug or "task").replace("-", " ").title()
        return f"Task Shard: {label}"
    return kind.title()


def command_add(args: argparse.Namespace) -> int:
    mode, plan_dir, plan_file = resolve_existing_target(args.path)
    if not plan_file.is_file():
        print(f"plan artifact not found: {plan_file}", file=sys.stderr)
        return 1

    if mode != "directory" or plan_dir is None:
        print(
            f"cannot add companion '{args.kind}' to a legacy single-file plan: {plan_file}. "
            "Initialize a directory-backed plan (<plan-dir>/plan.md) to store modular artifacts.",
            file=sys.stderr,
        )
        return 1

    kind = args.kind
    reused = False
    artifact_path: Path

    if kind == "grill-outcome":
        if not args.source_from:
            print("--from is required when --kind grill-outcome", file=sys.stderr)
            return 2
        src_outcome = Path(args.source_from).expanduser().resolve()
        if not src_outcome.is_file():
            print(f"grill-me outcome file not found: {src_outcome}", file=sys.stderr)
            return 1

        grill_dir = (plan_dir / "grill-me").resolve()
        grill_dir.mkdir(parents=True, exist_ok=True)
        if src_outcome.parent == grill_dir:
            artifact_path = src_outcome
            reused = True
        else:
            dest_outcome = grill_dir / src_outcome.name
            if dest_outcome.exists():
                if args.reuse_existing or (
                    not args.force and dest_outcome.read_bytes() == src_outcome.read_bytes()
                ):
                    artifact_path = dest_outcome
                    reused = True
                elif args.force:
                    shutil.copy2(src_outcome, dest_outcome)
                    artifact_path = dest_outcome
                else:
                    dest_outcome = unique_file_path(dest_outcome, force=False, reuse_existing=False)
                    shutil.copy2(src_outcome, dest_outcome)
                    artifact_path = dest_outcome
            else:
                shutil.copy2(src_outcome, dest_outcome)
                artifact_path = dest_outcome

        transcript_value: str | None = None
        if args.transcript:
            src_transcript = Path(args.transcript).expanduser().resolve()
            if not src_transcript.is_file():
                print(f"grill-me transcript file not found: {src_transcript}", file=sys.stderr)
                return 1
            if src_transcript.is_relative_to(plan_dir.resolve()):
                rel_t = src_transcript.relative_to(plan_dir.resolve()).as_posix()
                transcript_value = f"[{rel_t}](./{rel_t})"
            elif args.archive_transcript:
                dest_transcript = grill_dir / src_transcript.name
                if dest_transcript.exists() and not args.force and not args.reuse_existing:
                    if dest_transcript.read_bytes() != src_transcript.read_bytes():
                        dest_transcript = unique_file_path(
                            dest_transcript, force=False, reuse_existing=False
                        )
                        shutil.copy2(src_transcript, dest_transcript)
                elif not dest_transcript.exists() or args.force:
                    shutil.copy2(src_transcript, dest_transcript)
                rel_t = dest_transcript.resolve().relative_to(plan_dir.resolve()).as_posix()
                transcript_value = f"[{rel_t}](./{rel_t})"
            else:
                transcript_value = str(src_transcript)

        rel_outcome = artifact_path.resolve().relative_to(plan_dir.resolve()).as_posix()
        summary = args.summary or default_summary_for_kind(kind, "", None)
        register_artifact_link(
            plan_file=plan_file,
            plan_dir=plan_dir,
            artifact_path=artifact_path,
            summary=summary,
            update_existing_summary=bool(args.summary),
        )
        update_grill_me_section(
            plan_file=plan_file,
            outcome_value=f"[{rel_outcome}](./{rel_outcome})",
            transcript_value=transcript_value,
            summary_value=args.summary,
        )
    else:
        if kind == "task":
            if not args.slug or not args.slug.strip():
                print("--slug is required when --kind task", file=sys.stderr)
                return 2
            task_slug = slugify(args.slug)
            base_artifact = plan_dir / "tasks" / f"{task_slug}.md"
            title = args.title.strip() if args.title else default_title_for_kind(kind, task_slug)
            summary = args.summary or default_summary_for_kind(kind, title, task_slug)
        else:
            task_slug = None
            base_artifact = plan_dir / f"{kind}.md"
            title = args.title.strip() if args.title else default_title_for_kind(kind, None)
            summary = args.summary or default_summary_for_kind(kind, title, None)

        if base_artifact.exists() and not args.force:
            if args.reuse_existing:
                artifact_path = base_artifact.resolve()
                reused = True
            else:
                print(
                    f"artifact already exists: {base_artifact}. "
                    "Pass --reuse-existing to keep it or --force to overwrite.",
                    file=sys.stderr,
                )
                return 1
        else:
            base_artifact.parent.mkdir(parents=True, exist_ok=True)
            base_artifact.write_text(
                render_companion_template(kind=kind, title=title, slug=task_slug),
                encoding="utf-8",
            )
            artifact_path = base_artifact.resolve()

        register_artifact_link(
            plan_file=plan_file,
            plan_dir=plan_dir,
            artifact_path=artifact_path,
            summary=summary,
            update_existing_summary=bool(args.summary),
        )

    payload = {
        "ok": True,
        "command": "add",
        "kind": kind,
        "mode": mode,
        "reused": reused,
        "plan_dir": str(plan_dir),
        "plan_file": str(plan_file),
        "artifact_path": str(artifact_path),
    }
    if args.output:
        out_path = write_json_output(args.output, payload)
        print(f"Success! Output written to: {out_path} (artifact: {artifact_path})")
    else:
        print(artifact_path)
    return 0


def command_status(args: argparse.Namespace) -> int:
    mode, plan_dir, plan_file = resolve_existing_target(args.path)
    if not plan_file.is_file():
        print(f"plan artifact not found: {plan_file}", file=sys.stderr)
        return 1

    plan_text = plan_file.read_text(encoding="utf-8")
    plan_status = parse_header_field(plan_text, "Status") or "Unknown"
    build_section = extract_section(plan_text, "## Build From Plan")
    approval_section = extract_section(plan_text, "## Approval")
    ready_to_build = parse_bullet_field(build_section, "Ready to build") or "Unknown"
    approval_status = parse_bullet_field(approval_section, "Status") or plan_status

    main_todos = count_checkboxes(extract_section(plan_text, "## Plan Todos"))
    task_todos_by_file: dict[str, dict[str, int]] = {}
    artifacts: list[dict[str, object]] = []
    unindexed_files: list[str] = []

    if mode == "directory" and plan_dir is not None:
        referenced = collect_plan_referenced_paths(plan_file, plan_text)
        unindexed_files = find_unindexed_files(plan_dir, plan_file, plan_text)
        for md_file in collect_directory_md_files(plan_dir):
            rel_posix = md_file.relative_to(plan_dir.resolve()).as_posix()
            indexed = md_file == plan_file.resolve() or md_file in referenced
            artifacts.append({"path": rel_posix, "indexed": indexed})
            if rel_posix.startswith("tasks/"):
                task_text = md_file.read_text(encoding="utf-8")
                task_todos_by_file[rel_posix] = count_checkboxes(
                    extract_section(task_text, "## Task Todos")
                )
    else:
        artifacts.append({"path": plan_file.name, "indexed": True})

    tasks_completed = sum(counts["completed"] for counts in task_todos_by_file.values())
    tasks_pending = sum(counts["pending"] for counts in task_todos_by_file.values())
    tasks_total = tasks_completed + tasks_pending

    payload = {
        "ok": True,
        "command": "status",
        "mode": mode,
        "plan_dir": str(plan_dir) if plan_dir else None,
        "plan_file": str(plan_file),
        "status": plan_status,
        "ready_to_build": ready_to_build,
        "approval_status": approval_status,
        "todos": {
            "main": main_todos,
            "tasks": {
                "total": tasks_total,
                "completed": tasks_completed,
                "pending": tasks_pending,
                "by_file": task_todos_by_file,
            },
            "total": {
                "total": main_todos["total"] + tasks_total,
                "completed": main_todos["completed"] + tasks_completed,
                "pending": main_todos["pending"] + tasks_pending,
            },
        },
        "artifacts": artifacts,
        "unindexed_files": unindexed_files,
    }

    if args.output:
        out_path = write_json_output(args.output, payload)
        print(f"Success! Status written to: {out_path} (plan: {plan_file})")
        return 0

    lines = [
        f"Plan: {plan_dir if mode == 'directory' else plan_file} ({mode})",
        f"Status: {plan_status} | Ready to build: {ready_to_build} | Approval: {approval_status}",
        (
            f"Todos: {payload['todos']['total']['completed']}/{payload['todos']['total']['total']} completed "
            f"(main: {main_todos['completed']}/{main_todos['total']}, "
            f"tasks: {tasks_completed}/{tasks_total})"
        ),
        f"Artifacts: {len(artifacts)} file(s)",
    ]
    if task_todos_by_file:
        for rel_path, counts in task_todos_by_file.items():
            lines.append(f"  - {rel_path}: {counts['completed']}/{counts['total']} completed")
    if unindexed_files:
        lines.append(f"Unindexed files: {', '.join(unindexed_files)}")
    print("\n".join(lines))
    return 0


def check_required_headings(text: str, required: list[str], rel_label: str) -> list[str]:
    errors: list[str] = []
    for heading in required:
        if not find_section_span(text, heading):
            errors.append(f"{rel_label}: missing required heading: {heading}")
    return errors


def check_placeholders(text: str, rel_label: str) -> list[str]:
    masked = mask_code_preserving_lines(text)
    errors: list[str] = []
    for idx, line in enumerate(masked.splitlines(), start=1):
        match = PLACEHOLDER_RE.search(line)
        if match:
            errors.append(f"{rel_label}:{idx}: placeholder remains: {match.group(0)}")
    return errors


def check_links_in_file(
    source_md: Path,
    text: str,
    rel_label: str,
    plan_dir: Path | None,
    enforce_plan_artifacts_boundary: bool = False,
) -> list[str]:
    errors: list[str] = []
    masked = mask_code_preserving_lines(text)
    for line_no, target in extract_markdown_links(masked):
        if not is_relative_link_target(target):
            continue
        resolved = resolve_relative_link(source_md, target)
        if resolved is None or not resolved.exists():
            errors.append(f"{rel_label}:{line_no}: broken relative link: {target}")

    if enforce_plan_artifacts_boundary and plan_dir is not None:
        artifacts_sec = extract_section(text, "## Plan Artifacts")
        if artifacts_sec:
            span = find_section_span(text, "## Plan Artifacts")
            sec_start_line = text.count("\n", 0, span[0]) + 1 if span else 1
            masked_sec = mask_code_preserving_lines(artifacts_sec)
            plan_dir_resolved = plan_dir.resolve()
            for rel_line, target in extract_markdown_links(masked_sec):
                if not is_relative_link_target(target):
                    continue
                resolved = resolve_relative_link(source_md, target)
                if resolved is not None and not resolved.is_relative_to(plan_dir_resolved):
                    actual_line = sec_start_line + rel_line - 1
                    errors.append(
                        f"{rel_label}:{actual_line}: link in ## Plan Artifacts escapes plan directory: {target}"
                    )
    return errors


def command_check(args: argparse.Namespace) -> int:
    mode, plan_dir, plan_file = resolve_existing_target(args.path)
    errors: list[str] = []

    if not plan_file.is_file():
        errors.append(f"plan file not found: {plan_file}")
    else:
        plan_text = plan_file.read_text(encoding="utf-8")
        plan_label = "plan.md" if mode == "directory" else plan_file.name
        required_headings = (
            REQUIRED_PLAN_HEADINGS_DIR if mode == "directory" else REQUIRED_PLAN_HEADINGS_SINGLE
        )
        errors.extend(check_required_headings(plan_text, required_headings, plan_label))
        errors.extend(check_placeholders(plan_text, plan_label))
        errors.extend(
            check_links_in_file(
                source_md=plan_file,
                text=plan_text,
                rel_label=plan_label,
                plan_dir=plan_dir,
                enforce_plan_artifacts_boundary=(mode == "directory"),
            )
        )

        if mode == "directory" and plan_dir is not None:
            plan_dir_resolved = plan_dir.resolve()
            grill_dir = (plan_dir_resolved / "grill-me").resolve()
            for md_file in collect_directory_md_files(plan_dir_resolved):
                if md_file == plan_file.resolve():
                    continue
                rel_posix = md_file.relative_to(plan_dir_resolved).as_posix()
                md_text = md_file.read_text(encoding="utf-8")

                if md_file.is_relative_to(grill_dir):
                    if md_file.name.startswith("session-") and "<<PENDING_ANSWER_" in md_text:
                        errors.append(
                            f"{rel_posix}: unresolved pending grill-me question remains"
                        )
                    elif md_file.name.startswith("outcome-") and not md_text.strip():
                        errors.append(f"{rel_posix}: grill-me outcome file is empty")
                    continue

                if rel_posix == "research.md":
                    errors.extend(
                        check_required_headings(md_text, REQUIRED_RESEARCH_HEADINGS, rel_posix)
                    )
                elif rel_posix == "design.md":
                    errors.extend(
                        check_required_headings(md_text, REQUIRED_DESIGN_HEADINGS, rel_posix)
                    )
                elif rel_posix == "decisions.md":
                    errors.extend(
                        check_required_headings(md_text, REQUIRED_DECISIONS_HEADINGS, rel_posix)
                    )
                elif rel_posix.startswith("tasks/"):
                    errors.extend(
                        check_required_headings(md_text, REQUIRED_TASK_HEADINGS, rel_posix)
                    )

                errors.extend(check_placeholders(md_text, rel_posix))
                errors.extend(
                    check_links_in_file(
                        source_md=md_file,
                        text=md_text,
                        rel_label=rel_posix,
                        plan_dir=plan_dir_resolved,
                    )
                )

            for unindexed in find_unindexed_files(plan_dir_resolved, plan_file, plan_text):
                errors.append(
                    "unindexed artifact in plan directory "
                    f"(register in plan.md ## Plan Artifacts): {unindexed}"
                )

    payload = {
        "ok": len(errors) == 0,
        "command": "check",
        "mode": mode,
        "plan_dir": str(plan_dir) if plan_dir else None,
        "plan_file": str(plan_file),
        "errors": errors,
    }
    if args.output:
        out_path = write_json_output(args.output, payload)
        if errors:
            for err in errors:
                print(f"- {err}", file=sys.stderr)
            print(f"Validation failed. Details written to: {out_path}", file=sys.stderr)
            return 1
        print(f"Success! Validation report written to: {out_path} (plan: {plan_file})")
        return 0

    if errors:
        print("plan artifact validation failed:", file=sys.stderr)
        for err in errors:
            print(f"- {err}", file=sys.stderr)
        return 1

    target_display = plan_dir if mode == "directory" and plan_dir else plan_file
    print(f"plan artifact is complete: {target_display}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    subparsers = parser.add_subparsers(dest="command", required=True)

    init_parser = subparsers.add_parser("init", help="create a draft plan directory or file")
    init_parser.add_argument("--workspace", help="workspace root; defaults to cwd")
    init_parser.add_argument("--title", required=True, help="plan title")
    init_parser.add_argument("--slug", help="directory/filename slug; defaults to title")
    init_parser.add_argument(
        "--path",
        help=(
            "explicit output directory, <dir>/plan.md, or legacy non-plan.md file path "
            "(absolute or workspace-relative)"
        ),
    )
    init_parser.add_argument("--date", help="ISO date for generated directory name and header")
    init_parser.add_argument("--status", default="Draft - awaiting approval", help="plan status")
    init_parser.add_argument("--force", action="store_true", help="overwrite an existing plan")
    init_parser.add_argument(
        "--reuse-existing",
        action="store_true",
        help="reuse an existing plan without overwriting",
    )
    init_parser.add_argument("--output", help="optional JSON output file path")
    init_parser.set_defaults(func=command_init)

    add_parser = subparsers.add_parser(
        "add",
        help="scaffold a modular companion document or archive a grill-me outcome into a plan directory",
    )
    add_parser.add_argument("path", help="plan directory path or plan.md path")
    add_parser.add_argument(
        "--kind",
        required=True,
        choices=["research", "design", "decisions", "task", "grill-outcome"],
        help="companion artifact kind to create or register",
    )
    add_parser.add_argument("--slug", help="shard slug (required when --kind task)")
    add_parser.add_argument("--title", help="document title override")
    add_parser.add_argument("--summary", help="one-line index summary in plan.md ## Plan Artifacts")
    add_parser.add_argument(
        "--from",
        dest="source_from",
        help="source grill-me outcome Markdown path (required when --kind grill-outcome)",
    )
    add_parser.add_argument(
        "--transcript",
        help="optional grill-me transcript Markdown path to record alongside --kind grill-outcome",
    )
    add_parser.add_argument(
        "--archive-transcript",
        action="store_true",
        help="copy an external --transcript file into <plan-dir>/grill-me/",
    )
    add_parser.add_argument("--force", action="store_true", help="overwrite an existing companion file")
    add_parser.add_argument(
        "--reuse-existing",
        action="store_true",
        help="reuse an existing companion file and ensure it is indexed in plan.md",
    )
    add_parser.add_argument("--output", help="optional JSON output file path")
    add_parser.set_defaults(func=command_add)

    status_parser = subparsers.add_parser(
        "status",
        help="inspect readiness, approval state, todo counts, and indexed artifacts",
    )
    status_parser.add_argument("path", help="plan directory path or plan Markdown file path")
    status_parser.add_argument("--output", help="optional JSON output file path")
    status_parser.set_defaults(func=command_status)

    check_parser = subparsers.add_parser(
        "check",
        help="validate headings, placeholders, relative links, and directory indexing",
    )
    check_parser.add_argument("path", help="plan directory path or plan Markdown file path")
    check_parser.add_argument("--output", help="optional JSON output file path")
    check_parser.set_defaults(func=command_check)

    return parser


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
