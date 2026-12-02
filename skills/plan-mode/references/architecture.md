# Plan Mode Architecture

## Table Of Contents

- [Purpose](#purpose)
- [Lifecycle](#lifecycle)
- [Mode Boundary](#mode-boundary)
- [Applicability And Phase Resolution](#applicability-and-phase-resolution)
- [Research Strategy](#research-strategy)
- [Clarification Gate](#clarification-gate)
- [Plan Directory Creation](#plan-directory-creation)
- [Mermaid Guidance](#mermaid-guidance)
- [Execution Handoff](#execution-handoff)
- [Common Failure Modes](#common-failure-modes)
- [Minimal Templates](#minimal-templates)

## Purpose

Plan mode produces a directory-backed editable Markdown implementation plan when an inspectable planning deliverable or phase is needed. The agent initializes a plan directory (`<plan-dir>/plan.md`), researches the codebase into it, offloads deep findings, contracts, decisions, or execution shards into modular companion files on demand, resolves material questions, and validates directory integrity before handoff. A planning-only objective stops before implementation; an already authorized plan-and-build objective continues within that authorized scope once the plan is ready.

## Lifecycle

```mermaid
flowchart TD
  userGoal["User objective"] --> classify["Is a saved plan workspace needed?"]
  classify -->|No| executeTask["Continue the authorized task"]
  classify -->|Yes| createDir["Initialize or reuse plan directory (plan.md)"]
  createDir --> readOnlyResearch["Read-only research"]
  readOnlyResearch --> scaleCheck["Need companion research, design, decisions, or task shards?"]
  scaleCheck -->|Yes| addCompanion["Scaffold and index companion file via plan_artifact.py add"]
  scaleCheck -->|No| updatePlan["Update plan.md references and todos"]
  addCompanion --> updatePlan
  updatePlan --> ambiguityCheck["Blocking ambiguity?"]
  ambiguityCheck -->|Yes| askQuestion["Ask focused question"]
  askQuestion --> updateAfterAnswer["Update plan directory with answer"]
  updateAfterAnswer --> readOnlyResearch
  ambiguityCheck -->|No| pressureTest["Pressure-test; run grill-me in plan-dir/grill-me only when warranted"]
  pressureTest --> validateDir["Run plan_artifact.py check across directory"]
  validateDir --> authority["Is implementation already authorized?"]
  authority -->|Yes| execute["Build approved todos or shards within authorized scope"]
  authority -->|No| userDecision["Deliver plan directory; await build authorization"]
  userDecision -->|Approve all or selected| execute
  userDecision -->|Edit or revise| readOnlyResearch
  userDecision -->|Reject| stopNode["Stop or confirm next direction"]
```

## Mode Boundary

The following boundary applies while the active phase is planning-only. Task complexity or multi-file scope does not create a planning-only boundary, and loading this skill does not revoke existing implementation authorization or alter host permissions.

Allowed during a planning-only phase:

- Read files and directories.
- Search code, symbols, docs, transcripts, and diagnostics.
- Inspect Git status or diffs without staging or mutating repository state.
- Inspect existing terminal metadata or command output.
- Use semantic search, documentation lookups, and read-only MCP or resource tools.
- Delegate bounded read-only exploration to subagents when available.
- Ask focused clarification questions.
- Invoke `$grill-me` when a structured pressure-test interview is sought or material unresolved user decisions warrant logged interrogation.
- Create or update files inside the target plan directory (`<plan-dir>/plan.md`, `research.md`, `design.md`, `decisions.md`, `tasks/*.md`, and `<plan-dir>/grill-me/`).
- Create or update `$grill-me` transcript and planning-ready outcome files when `$grill-me` is invoked.
- Produce a concise chat or platform-plan summary referencing the plan directory after `<plan-dir>/plan.md` exists on disk.

Not allowed during a planning-only phase:

- Edit, create, delete, move, format, or generate project files outside the allowed planning directory and `$grill-me` artifacts.
- Run package managers, migrations, generators, formatters, autofixers, install commands, or write-oriented project scripts.
- Start services, browser automation, deployments, or long-running workflows unless strictly read-only inspection is required.
- Stage, commit, amend, push, reset, checkout, or otherwise mutate Git state.
- Modify settings, environment files, credentials, or project configuration.
- Treat approval of research or planning alone as authorization to implement.

When a tool supports both read-only and mutating actions, choose only the read-only invocation during planning-only work unless writing an allowed planning artifact. If side effects are unclear, inspect documentation or ask before running it.

## Applicability And Phase Resolution

This skill applies when the intended deliverable or phase is a durable, editable plan workspace, an architecture and tradeoff synthesis, or a structured execution handoff that survives review or context transitions.

It does not apply solely because an authorized implementation spans many files, crosses modules, or needs preliminary codebase reading. In those situations, keep an ordinary working plan inside the authorized task without imposing a planning-only approval gate.

Always preserve the authorization scope established by the conversation:

- **Planning-only intent**: Produce and validate the plan directory, cite its path, and stop before modifying project files.
- **Plan-and-implement or execute-existing-plan intent**: Record the active authorization in `plan.md` and proceed directly through the authorized todos or shards without asking for redundant confirmation.

## Research Strategy

Keep research proportional to technical risk rather than exhaustive for its own sake.

1. Start from stated target paths, open files, recent changes, or named subsystems.
2. Read repository instructions and local conventions that constrain the design.
3. Map ownership boundaries: entrypoints, routes, components, APIs, schemas, configuration, tests, and validation commands.
4. Search for existing abstractions and naming variants before introducing new ones.
5. Offload detailed traces and evidence into `research.md` whenever keeping them in `plan.md` would dilute approval readability.
6. Stop researching once the next design decision is grounded; ask the user only when the repository cannot answer a material question.

When delegating read-only research to subagents on a large repository, assign disjoint scopes with:

- Objective.
- Read-only boundaries.
- Key constraints.
- Expected evidence: file paths, line references, invariants, unknowns, and confidence.

The parent agent retains synthesis and plan ownership; subagent findings are inputs, not automatic decisions.

## Clarification Gate

Ask early when missing information cannot be resolved from the codebase or conversation and would materially alter the plan. Complete independent research first so the question is concrete, and defer only the blocked branch.

Material clarification domains:

- Intended product behavior or acceptance criteria.
- Target directory, package, route, environment, or account boundary.
- Preference among genuinely distinct architectural tradeoffs.
- Compatibility, migration, deprecation, or clean-replacement expectations.
- Permission for expensive or disruptive verification steps during execution.

Avoid interrupting the user for:

- Facts visible in the repository or existing docs.
- Low-risk defaults with clear local convention.
- Minor naming or stylistic details that do not affect contracts.

Use structured choices with a recommended default when available, then immediately reflect each confirmed decision in `plan.md` (and `decisions.md` if present) before continuing.

## Plan Directory Creation

The plan directory (`<plan-dir>/plan.md` plus optional companion files) is the durable source of truth for review, direct user editing, and execution handoff.

Create or reuse a workspace-local plan directory for every plan-mode run unless the user explicitly declines disk output or the environment is read-only. Chat summaries and platform-native plan views are concise mirrors that cite `<plan-dir>/plan.md`, never replacements for it.

Use `scripts/plan_artifact.py` to manage the workspace consistently:

1. Resolve `plan_artifact.py` from the workspace copy first, then installed skill directories.
2. Run `python3 -B "$helper" init --workspace "$workspace_root" --title "<plan title>"` to create `<plan-root>/<YYYY-MM-DD>-<slug>/plan.md`.
3. When a path is provided, pass `--path "<path>" --reuse-existing`. Directory paths and `<dir>/plan.md` use directory mode; only an explicit non-`plan.md` Markdown file path activates legacy single-file compatibility.
4. Add modular companion files strictly on demand with `python3 -B "$helper" add "$plan_dir" --kind <research|design|decisions|task>` so every file is templated and indexed under `## Plan Artifacts` in `plan.md`.
5. When invoking `$grill-me` inside a plan-mode run, pass `--workspace "$workspace_root" --dir "$plan_dir/grill-me"` so the transcript and outcome live inside the plan directory, then register the finalized outcome with `add --kind grill-outcome --from "<outcome>" --transcript "<transcript>"`. If `$grill-me` was finalized earlier outside the plan directory (for example in `tmp/grill-me/`), run `add --kind grill-outcome --from "<outcome>"` to archive the planning-ready outcome into `<plan-dir>/grill-me/` and index it in `plan.md`.
6. Run `python3 -B "$helper" check "$plan_dir"` before handoff or execution, fix every reported issue (missing headings, remaining placeholders, broken or escaping links, orphan `.md` files, or pending `$grill-me` questions), and rerun until it exits `0`.

Placement priority:

- Explicit user-provided path first.
- Existing repository plan container (`docs/plans/`, `plans/`, `.codex/plans/`) second.
- Default `docs/plans/<YYYY-MM-DD>-<slug>/` otherwise.

Keep `plan.md` concise and decision-ready. See `references/directory-layout.md` for full companion schemas and progressive scaling tiers.

## Mermaid Guidance

Use Mermaid diagrams (in `plan.md` for compact overviews or in `design.md` for detailed system architecture, state transitions, and multi-system sequencing) whenever visuals remove ambiguity.

Follow these constraints:

- Use simple alphanumeric node IDs without spaces.
- Quote labels containing punctuation or parentheses.
- Avoid reserved IDs such as `end`, `graph`, or `subgraph`.
- Avoid explicit colors, inline styles, or click events.

## Execution Handoff

Use the conversation's established authorization scope to determine whether execution starts immediately or awaits approval. Neither path authorizes unrelated scope expansion.

Before executing:

1. Re-read the latest user instructions and check for direct user edits to `plan.md` or companion files.
2. Re-read `plan.md` and every target `tasks/<shard>.md` from disk (run `status` if resuming across sessions or compaction to review todo counts).
3. Confirm whether authorization covers all todos/shards or only a selected subset; ask only if that boundary is materially unclear.
4. Verify assumptions against current repository state and preserve unrelated user changes.
5. Start with the first approved todo or shard.

During execution:

- Keep code edits scoped to the approved plan and shard contracts.
- Pass subagents or `$multitask-coordinator` workers only `plan.md` plus their assigned `tasks/<shard>.md` (and any relevant section of `design.md`) rather than the entire plan directory.
- Update `plan.md` or the affected shard when new evidence refines in-scope details; pause only dependent work when a new product decision or scope expansion requires user input.
- Run the validation commands recorded in `plan.md` and each completed `tasks/<shard>.md`, plus required repository checks.

After execution:

- Summarize what changed and which todos/shards were completed.
- Report validation results and any skipped checks with reasons.
- Note remaining risks or follow-ups that materially matter.

## Common Failure Modes

- **Mutating project files during planning-only work**: Stop immediately, report the state, and preserve user changes while respecting the planning boundary.
- **Creating empty boilerplate companion files**: Only run `add` when a file carries real content; small plans should contain only `plan.md`.
- **Dumping raw research into `plan.md`**: Offload long call-chain notes and evidence to `research.md` so `plan.md` remains scannable for approval.
- **Leaving unindexed orphan `.md` files in `<plan-dir>`**: Register every companion file via `plan_artifact.py add` and verify with `plan_artifact.py check`.
- **Presenting only a chat or platform-plan summary**: Always create/update `<plan-dir>/plan.md`, validate it with `plan_artifact.py check`, and cite the directory path.
- **Building without rereading direct user edits**: Re-read `plan.md` and active `tasks/<shard>.md` files from disk before making changes.
- **Relying on ephemeral `tmp/grill-me/` paths without archiving**: Archive external planning-ready outcomes into `<plan-dir>/grill-me/` via `add --kind grill-outcome --from ...` so the plan directory stays self-contained.
- **Marking a blocked plan ready to build**: Keep status as draft, name the exact blocking decision, and do not imply readiness.
- **Running write-side-effect validations during planning-only work**: Record them in `## Validation` and defer execution until implementation is authorized.

## Minimal Templates

### Tier 1 Entrypoint (`<plan-dir>/plan.md`)

```markdown
# <Plan Title>

Status: Draft - awaiting approval
Created: <YYYY-MM-DD>
Approval: Awaiting user approval

## Summary

[One concise paragraph covering goal and scope.]

## Plan Artifacts

- [plan.md](./plan.md) - Entrypoint plan, todos, and approval state

## Clarifying Questions

- [x] [Question] -> [Confirmed answer]

## File And Code References

- `[path]` - [symbol, route, schema, or contract]

## Plan Todos

- [ ] [Actionable todo with target path or dependency]
- [ ] [Verification step]

## Grill-Me Outcome

- Transcript: Not run
- Outcome: Not run
- Summary: Skipped because all material decisions are settled.

## Build From Plan

- Ready to build: Yes
- Selected todos: All after approval
- Execution notes: [Handoff constraints or shard ordering]

## Validation

- `[command or check]`

## Risks

- [Material risks only]

## Approval

- Status: Draft - awaiting approval
```

### Task Shard (`<plan-dir>/tasks/<shard-slug>.md`)

```markdown
# Task Shard: <Title>

Shard: <shard-slug>

## Objective And Scope

[Bounded deliverable for this phase or worker.]

## Target Files And Contracts

- `[path]` - [owned contract or invariant]

## Task Todos

- [ ] [Concrete implementation step]
- [ ] [Shard-scoped test or verification step]

## Verification

- `[command or manual check]`
```
