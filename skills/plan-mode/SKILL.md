---
name: plan-mode
description: >-
  Design, maintain, and validate a directory-backed Markdown implementation
  plan with modular research notes, architecture specs, decision records, and
  executable task shards. Applies when the desired deliverable or workflow
  phase is an inspectable, editable plan workspace, architecture and tradeoff
  synthesis, or structured build handoff rather than immediate unrecorded
  execution. Does not introduce an extra approval gate when implementation is
  already authorized and no saved plan artifact is needed.
---

# Plan Mode

## Overview

Create and maintain a directory-backed editable Markdown plan (`<plan-dir>/plan.md`), research the codebase into it, offload deep findings, contracts, decision logs, or execution shards into modular companion files on demand, resolve material questions, and validate the entire plan directory before handoff or execution.

Read bundled references only when needed:

- Read `references/directory-layout.md` when adding companion documents (`research.md`, `design.md`, `decisions.md`, `tasks/<shard>.md`, `grill-me/`), scaling a plan across phases, or handing off shards to subagents.
- Read `references/architecture.md` for complex planning cases involving tool boundaries, read-only subagent exploration, Mermaid diagrams, or non-trivial execution handoffs.

## Dependencies

- **`grill-me`**: Delegated pressure-testing and logged one-question-at-a-time interrogation for unresolved high-leverage user decisions. When invoked during `plan-mode`, write its session directly into `<plan-dir>/grill-me/` via `--dir "$plan_dir/grill-me"`; if a session was finalized externally beforehand, archive its planning-ready outcome into `<plan-dir>/grill-me/` via `plan_artifact.py add --kind grill-outcome`.
- **`multitask-coordinator`** (optional downstream consumer): Multi-shard plans split into disjoint `tasks/<shard-slug>.md` files can be handed off cleanly during execution so each worker reads only `plan.md` and its assigned shard.

## Core Contract

Resolve the active phase and authorization scope from the conversation before applying the planning boundary:

- For a planning-only objective, produce and validate the plan directory and stop before editing project implementation files. Researching or planning does not authorize code changes.
- For an already authorized plan-and-implement or execute-existing-plan objective, record the existing authorization in `plan.md` and continue through the authorized scope without asking for a second approval gate.
- Do not activate a planning-only gate merely because an implementation spans many files or needs codebase exploration. Use a lightweight in-task working plan when no saved plan artifact is desired.

During a planning-only phase:

- Write only inside the active plan directory (`<plan-dir>/`) and `$grill-me` session/outcome artifacts. Do not edit project implementation files, delete files, modify settings, install packages, run write-oriented scripts, or mutate Git state.
- Use read-only inspection: read files, search code, inspect diagnostics, inspect Git status/diffs without mutating state, review documentation, and ask focused questions.
- Treat the plan directory as live user-editable documentation. Re-read `plan.md` and affected companion files from disk whenever the user edits them or before starting execution.
- Treat dirty working trees and existing edits as user-owned; plan around them rather than reverting or normalizing them.

## Quick Start

Resolve `scripts/plan_artifact.py` from the workspace copy first, then installed skill locations:

```bash
workspace_root="$(git rev-parse --show-toplevel 2>/dev/null || pwd)"
helper=""
for candidate in \
  "$workspace_root/skills/plan-mode/scripts/plan_artifact.py" \
  "$HOME/.agents/skills/plan-mode/scripts/plan_artifact.py" \
  "$HOME/.codex/skills/plan-mode/scripts/plan_artifact.py" \
  "$HOME/.gemini/config/skills/plan-mode/scripts/plan_artifact.py" \
  "$HOME/.claude/skills/plan-mode/scripts/plan_artifact.py"
do
  if [ -f "$candidate" ]; then
    helper="$candidate"
    break
  fi
done
[ -n "$helper" ] || { echo "plan_artifact.py not found" >&2; exit 1; }
```

Initialize a directory-backed plan workspace (creates `docs/plans/<YYYY-MM-DD>-<slug>/plan.md` with zero empty companion files):

```bash
plan_file="$(python3 -B "$helper" init --workspace "$workspace_root" --title "<plan title>")"
plan_dir="$(dirname "$plan_file")"
```

Add modular companion documents strictly on demand as complexity grows:

```bash
python3 -B "$helper" add "$plan_dir" --kind research
python3 -B "$helper" add "$plan_dir" --kind design
python3 -B "$helper" add "$plan_dir" --kind task --slug "<shard-slug>" --title "<shard title>"
```

Validate the entire plan directory before handoff or execution:

```bash
python3 -B "$helper" check "$plan_dir"
```

## Utility Scripts

`scripts/plan_artifact.py` is a zero-dependency Python 3 CLI with four subcommands. Every subcommand supports an optional `--output <json-path>` flag to persist structured JSON output to disk while keeping stdout concise.

- **`init`**: Creates `<plan-root>/<YYYY-MM-DD>-<slug>/plan.md` (reusing an existing `docs/plans/`, `plans/`, or `.codex/plans/` container, defaulting to `docs/plans/`).
  - Supports `--workspace`, `--title` (required), `--slug`, `--path`, `--date`, `--status`, `--reuse-existing`, `--force`, and `--output`.
  - Passing `--path <dir>` or `--path <dir>/plan.md` uses directory mode. Passing an explicit non-`plan.md` Markdown file path (such as `--path docs/plans/note.md`) preserves legacy single-file compatibility.
- **`add`**: Scaffolds a modular companion document inside `<plan-dir>` and idempotently registers its relative link in `plan.md` under `## Plan Artifacts`.
  - `--kind research` -> `<plan-dir>/research.md`
  - `--kind design` -> `<plan-dir>/design.md`
  - `--kind decisions` -> `<plan-dir>/decisions.md`
  - `--kind task --slug <shard-slug> [--title <title>]` -> `<plan-dir>/tasks/<shard-slug>.md`
  - `--kind grill-outcome --from <outcome.md> [--transcript <session.md>] [--archive-transcript]` -> archives/links a finalized `$grill-me` outcome in `<plan-dir>/grill-me/` and updates both `## Plan Artifacts` and `## Grill-Me Outcome`.
  - Rejects legacy single-file plans with a clear error message.
- **`status`**: Reports plan mode (`directory` or `single-file`), readiness, approval state, aggregated todo counts across `plan.md` and `tasks/*.md`, and any unindexed files. Pass `--output <json-path>` when resuming or orchestrating shards programmatically.
- **`check`**: Pre-handoff quality gate validating required headings in `plan.md` and known companion files, zero remaining placeholders (`TBD`, `TODO`, `PLACEHOLDER`, `[fill...]`) outside fenced/inline code blocks, valid relative Markdown links (with `## Plan Artifacts` links bounded inside `<plan-dir>`), no unresolved `<<PENDING_ANSWER_...>>` markers in colocated `grill-me/session-*.md` files, and zero unindexed orphan `.md` files in `<plan-dir>`.

## Planning Workflow

1. Resolve the phase (planning-only vs authorized plan-and-build) and initialize or reuse `<plan-dir>/plan.md` immediately, then cite its path.
2. Perform proportionate read-only research across the codebase, docs, diagnostics, and local conventions.
   - Before a todo introduces a new helper, module, service, type, template, workflow, or dependency, search for what already provides it: the repository and its sibling packages first, then the runtime's standard library and dependencies the project already declares, then established external options when adding a dependency is genuinely on the table. Search by concept as well as by name.
   - Record the reuse decision beside that todo: adopt the incumbent, adapt it through an existing extension point, extend it, or build new with the reason reuse fails (fit, ownership, maintenance, compatibility, license, or cost). Move a material build-versus-reuse tradeoff, or a new dependency, into `decisions.md` with the rejected alternative. Similar-looking code is not a reason to merge; keep copies apart when they encode different domain knowledge or change for different reasons.
3. Keep `plan.md` concise and reviewable: record high-signal summary, code references, top-level `Plan Todos`, validation commands, risks, and accurate approval/authorization state.
4. Scale the directory progressively via `plan_artifact.py add` only when content justifies separation:
   - Offload deep codebase traces and constraints into `research.md`.
   - Offload schemas, API contracts, Mermaid architecture diagrams, and migration steps into `design.md`.
   - Offload tradeoff comparisons and rejected alternatives into `decisions.md`.
   - Split multi-phase or parallelizable implementation slices into `tasks/<shard-slug>.md`.
5. Ask focused clarification questions when unresolved decisions would materially alter the plan, and update `plan.md` (and `decisions.md` if present) immediately after each answer.
6. Pressure-test key assumptions and failure modes against repository evidence. Delegate to `$grill-me` when a structured interview is requested or material user decisions remain unresolved.
7. Mark `Ready to build: Yes` only when blocking questions are resolved, todos/shards are concrete, and validation commands are named. Otherwise keep `Draft` and state the exact blocker.
8. Run `python3 -B "$helper" check "$plan_dir"` and resolve every reported heading, placeholder, link, or indexing failure before handoff or execution.
9. For planning-only work, summarize the plan concisely in chat and link `<plan-dir>/plan.md` (plus key companions). For already authorized work, record the scope and proceed without asking for a redundant approval round.
10. Execute within the authorized todo or shard scope and verify against the promised checks.

## Plan Directory Rules

- Treat `<plan-dir>/plan.md` as the durable source of truth; chat messages or platform plan mirrors summarize and link it rather than replacing it.
- Skip creating a plan directory only when disk writes are explicitly declined or impossible, and explain why.
- Never pre-create empty companion files. A simple plan directory contains only `plan.md`.
- Keep every companion `.md` file inside `<plan-dir>` indexed under `## Plan Artifacts` in `plan.md`.
- Record draft/readiness status separately from user authorization. Update initial template status text to reflect actual authorization instead of treating placeholder draft wording as a new approval gate.

## Grill-Me Pressure Test

Delegate structured interrogation to `$grill-me` rather than inventing an unlogged question loop:

- Invoke `$grill-me` when a structured interview is desired or unresolved high-leverage user decisions need deep questioning. Resolve repository-answerable questions locally first.
- When running `$grill-me` inside an active plan directory, pass `--workspace "$workspace_root" --dir "$plan_dir/grill-me"` to `grill_log.py` so the transcript and finalized outcome land directly inside `<plan-dir>/grill-me/`.
- After finalization (or when incorporating an earlier `$grill-me` session from `tmp/grill-me/`), run:
  ```bash
  python3 -B "$helper" add "$plan_dir" --kind grill-outcome --from "<outcome-path>" --transcript "<transcript-path>" --summary "<one-line conclusion>"
  ```
- Keep only links and a terse one-line summary in `plan.md`; never paste the full transcript or large outcome body inline.

## Clarification And Research Rules

- Ask at most one or two critical questions at a time, using structured choices with a recommended default when available.
- Do not ask about details already established in the codebase, repository instructions, or prior conversation.
- Scale research to risk: read directly relevant files for small changes; use bounded read-only subagents with disjoint scopes for large multi-subsystem investigations while retaining parent ownership of synthesis.

## Handoff To Execution

- Re-read the latest user instructions, `<plan-dir>/plan.md`, and any target `tasks/<shard>.md` files from disk before modifying project files.
- Execute only approved todos or shards; leave unselected todos untouched.
- When delegating shards to subagents or `$multitask-coordinator`, pass each worker only `plan.md` plus its assigned `tasks/<shard>.md` (and relevant sections of `design.md`) to avoid context bloat.
- Update `plan.md` or the active shard for evidence-backed in-scope adjustments; pause only dependent work when a new product decision or scope expansion requires user input.
- Run the validations recorded in `plan.md` and completed `tasks/*.md` shards alongside required repository checks, reporting any check that could not run.

## Common Mistakes

- **Pre-creating empty companion files**: Do not scaffold `research.md`, `design.md`, `decisions.md`, or `tasks/` upfront when `plan.md` alone is sufficient.
- **Bloating `plan.md` with raw research dumps**: Keep `plan.md` scannable for approval and move lengthy traces or schemas into `research.md` or `design.md`.
- **Leaving orphan `.md` files unindexed**: Every companion file created in `<plan-dir>` must be linked from `plan.md`; always verify with `plan_artifact.py check`.
- **Relying on ephemeral `tmp/grill-me/` outcomes**: Colocate new `$grill-me` runs with `--dir "$plan_dir/grill-me"` or archive external outcomes with `add --kind grill-outcome --from ...`.
- **Mutating project files during planning-only work**: Keep all planning-phase writes strictly inside `<plan-dir>/` and `$grill-me` artifacts.
