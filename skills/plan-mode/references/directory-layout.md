# Plan Directory Layout

Use this reference when structuring a multi-file plan directory, deciding whether to add companion documents, or handing off execution shards to subagents or later execution passes.

## Table Of Contents

- [Why A Plan Directory](#why-a-plan-directory)
- [Progressive Scaling Tiers](#progressive-scaling-tiers)
- [Per-File Ownership And Schema](#per-file-ownership-and-schema)
- [Indexing And Validation Rules](#indexing-and-validation-rules)
- [Shard Handoff Contract](#shard-handoff-contract)

## Why A Plan Directory

A single flat plan file breaks down as codebase research, API or data contracts, tradeoff history, and per-workstream execution notes accumulate. A directory-backed plan workspace solves this by separating two concerns:

- **Scannable control plane (`plan.md`)**: Stays concise and human-reviewable so the user can inspect scope, settled decisions, top-level todos, validation commands, and approval state in one screen or two.
- **Modular supporting artifacts**: Deep research traces, contracts, diagrams, tradeoff ledgers, `$grill-me` outcomes, and execution shards live in dedicated Markdown files linked from `plan.md`, created strictly when the task warrants them.

## Progressive Scaling Tiers

Never pre-create empty companion files. Every plan starts as Tier 1 (`plan.md` alone inside its directory) and adds files only when doing so keeps `plan.md` clearer or isolates execution scope.

```text
docs/plans/<YYYY-MM-DD>-<slug>/
├── plan.md                  # Tier 1 (always created by init)
├── research.md              # Tier 2 (on demand via add --kind research)
├── design.md                # Tier 2 (on demand via add --kind design)
├── decisions.md             # Tier 2 (on demand via add --kind decisions)
├── tasks/                   # Tier 3 (on demand via add --kind task --slug <id>)
│   └── <shard-slug>.md      # Isolated execution slice for one phase or worker
└── grill-me/                # Tier 3 (colocated --dir <plan-dir>/grill-me or archived outcome)
```

### Tier 1 - Compact (`plan.md` only)

Use for straightforward plans where codebase references, clarifying answers, todos, and validation fit cleanly inside `plan.md` without crowding reviewability.

### Tier 2 - Deep Research Or Design (`+ research.md`, `design.md`, `decisions.md`)

Add individual companion documents when any of these conditions holds:

- **`research.md`**: Call-chain traces, existing invariants, diagnostics, or external documentation notes would push `plan.md` past quick review length.
- **`design.md`**: Data schemas, API payloads, state machines, Mermaid architecture diagrams, or compatibility and migration sequences need dedicated space.
- **`decisions.md`**: Multiple architectural alternatives were evaluated, rejected options need durable rationale, or resolved Q&A commitments should be separated from execution steps.

### Tier 3 - Phased Or Multi-Worker Execution (`+ tasks/<shard>.md`, `+ grill-me/`)

Add execution shards or pressure-test records when:

- **`tasks/<shard-slug>.md`**: Work divides into ordered phases or disjoint parallel slices that can be approved selectively or delegated to subagents or `$multitask-coordinator`.
- **`grill-me/`**: `$grill-me` runs inside the plan directory via `--workspace "$workspace_root" --dir "$plan_dir/grill-me"`, or a previously finalized external `$grill-me` outcome is archived via `add --kind grill-outcome --from <outcome-file>`.

## Per-File Ownership And Schema

Each standard file in the plan directory has one clear responsibility and required headings validated by `scripts/plan_artifact.py check`:

| File | Purpose | Required Headings |
| :--- | :--- | :--- |
| `plan.md` | Authoritative entrypoint, artifact index, master todos, validation, approval state | `## Summary`, `## Plan Artifacts`, `## Clarifying Questions`, `## File And Code References`, `## Plan Todos`, `## Grill-Me Outcome`, `## Build From Plan`, `## Validation`, `## Risks`, `## Approval` |
| `research.md` | Codebase evidence, call chains, constraints, unresolved technical questions | `## Scope And Questions`, `## Codebase Findings`, `## Constraints And Conventions`, `## Open Unknowns` |
| `design.md` | Architecture, schemas, API/event contracts, Mermaid diagrams, migration steps | `## Architecture Overview`, `## Contracts And Data Flow`, `## Migration And Compatibility`, `## Failure Modes And Safeguards` |
| `decisions.md` | Settled tradeoffs, rejected alternatives, intentionally deferred scope | `## Confirmed Decisions`, `## Rejected Alternatives`, `## Deferred Or Scoped-Out Items` |
| `tasks/<slug>.md` | Scoped target files, local contracts, executable shard todos, local verification | `## Objective And Scope`, `## Target Files And Contracts`, `## Task Todos`, `## Verification` |
| `grill-me/*.md` | Logged `$grill-me` transcript (`session-*.md`) and planning-ready outcome (`outcome-*.md`) | Managed by `$grill-me`; `check` enforces no unresolved `<<PENDING_ANSWER_...>>` markers and non-empty outcomes |

## Indexing And Validation Rules

- **Single authoritative index**: Every companion `.md` file inside `<plan-dir>` must be linked from `plan.md` (typically under `## Plan Artifacts`). `plan_artifact.py add` performs this registration idempotently.
- **No orphan documents**: `plan_artifact.py check` rejects unindexed Markdown files inside `<plan-dir>` so no hidden task spec or research file escapes review. A colocated `grill-me/session-*.md` transcript is automatically accepted once its sibling `grill-me/outcome-*.md` (or the transcript itself) is linked in `plan.md`.
- **No broken or escaping links**: Every relative Markdown link across the directory must resolve to an existing file. Links listed under `## Plan Artifacts` must remain inside `<plan-dir>`.
- **Zero unresolved placeholders**: `plan.md` and every plan-authored companion file must be free of `TBD`, `TODO`, `PLACEHOLDER`, and `[fill...]` markers outside fenced code blocks and inline code spans before approval or execution handoff.
- **Explicit legacy single-file compatibility**: Passing an explicit non-`plan.md` Markdown file path (for example `--path docs/plans/legacy-note.md`) operates in legacy single-file mode where `## Plan Artifacts` is optional and `add` is disallowed. Passing a directory path or `<dir>/plan.md` always uses directory mode.

## Shard Handoff Contract

When executing a multi-shard plan (sequentially, selectively by approved todo, or across parallel workers such as `$multitask-coordinator` or subagents):

1. **Minimal context injection**: Give each worker `plan.md` (for global scope, invariants, and approval boundaries) plus its assigned `tasks/<shard-slug>.md` (and only the specific section of `design.md` its contract depends on). Do not dump unrelated shards or raw `research.md` notes into every worker.
2. **Single-writer discipline**: Only one active executor updates a given `tasks/<shard-slug>.md` at a time. The coordinating agent updates top-level progress and approval state in `plan.md`.
3. **Progress inspection**: Run `python3 "$helper" status "$plan_dir" --output <json-path>` to obtain aggregated checkbox counts across `plan.md` and all `tasks/*.md` shards when resuming after a pause or context compaction.
