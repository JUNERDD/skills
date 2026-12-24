# Brief and Review Contracts (`$multitask-coordinator` Aligned)

Self-contained contracts for every handoff in **Root Dispatcher (`Carbon High` or `Neon`) -> Neon Shepherd (`leaf` or `bounded sub-root`) -> Rex-Hosted Codex Astra (`gpt-6.3-astra`) -> Tier-Pinned Review**. Write every brief for a capable colleague with zero conversation history: replace pointers back into chat (and any ephemeral shared-memory paths on durable hand-offs) with the accepted content itself.

## Contents

- [1. Root Dispatcher -> Neon Shepherd Brief (In-Run or Durable)](#1-root-dispatcher---neon-shepherd-brief-in-run-or-durable)
- [2. Neon Shepherd -> Codex Astra Prompt (`--prompt-file`, Full vs. Fast Lane)](#2-neon-shepherd---codex-astra-prompt---prompt-file-full-vs-fast-lane)
- [3. Neon Shepherd -> Codex Astra Mid-Turn Steering Prompt (`steer`)](#3-neon-shepherd---codex-astra-mid-turn-steering-prompt-steer)
- [4. Neon Shepherd -> Codex Astra Rework Prompt (`resume --effort high`)](#4-neon-shepherd---codex-astra-rework-prompt-resume---effort-high)
- [5. Fresh-Context Review Contracts (Tier-Pinned)](#5-fresh-context-review-contracts-tier-pinned)

---

## 1. Root Dispatcher -> Neon Shepherd Brief (In-Run or Durable)

Split into **Context** and **Task** following `$multitask-coordinator`'s durable brief discipline. Omit `$multitask-coordinator` when `Role: leaf`; include it plus granted decision domains ONLY when `Role: bounded sub-root`:

```markdown
## Context
- Parent Objective & Fit: <parent goal, why this piece exists, sibling subtasks/sessions running meanwhile and areas they own, and how output will be integrated>
- Frozen Decisions & Contract Versions: <accepted decisions with non-obvious rationale + exact version tags, e.g. `auth-token=v2`, `error-envelope=v1`>
- Declared Intentional Changes vs. HEAD: <user-confirmed UI, copy, layout, or behavior shifts relative to `HEAD` that reviewers must record as `Intentional change` rather than parity regressions; pass via `--intentional-change`>
- Verified Facts vs. Unverified Leads:
  - Verified by Root: <exact file:line facts and diff checks Root already confirmed>
  - Passed On Unverified: <hypotheses or leads for this subtask to verify>
  - Ruled Out: <rejected approaches and why—do not reopen>
- User Reply Language: <language the user writes in, for human-facing reports>

## Task
<One opening sentence naming the exact task and the worktree/directory where it happens.>

- Role & Skills:
  - Subtask Role: <`leaf` (default: execute directly, spawn no sub-workers; load `$codex-astra-delegation` only) | `bounded sub-root` (load `$multitask-coordinator` and `$codex-astra-delegation`; carries explicit `/swarm` authorization ONLY if user granted it)>
  - Granted Decision Domains: <routine local details within scope for `leaf`; explicit exclusive domain list for `bounded sub-root`>
  - Executor & Effort: Rex-hosted Codex CLI (`gpt-6.3-astra`) via `uv run ~/.agents/skills/codex-astra-delegation/scripts/codex_astra_delegate.py` (`--effort high` by default; pass another effort only if explicitly specified by the user; hard architectural/invariant problems are driven by `Carbon High` — `--subtask-role <leaf|sub-root> --contract-version <K=V> --rex-label <domain>`)
  - Review Gate(s): <default-carbon-semantic | `$bugbot` (Carbon High ONLY) | `$thermobot` (Neon High ONLY) | dual (`$thermobot` + `$bugbot`)>
- Starting Points & Boundaries:
  - Worktree / Checkout & Base: `<worktree_path>` on full ref `refs/heads/<branch>` cut from `<base_sha>`
  - May Read / May Edit: `<owned paths>`
  - Must Not Edit (Off-Limits): `<main checkout, sibling subtask paths, root-owned shared contracts, `tmp/reviews/` in Git>`
  - Pre-Existing Dirty Files to Preserve: `<paths or "none">`
- Done Means & Escalation:
  - Deliverable Boundary: <working-tree changes (default when user did not ask to commit) | commits on `refs/heads/<branch>` — never merge into Root's checkout and never push>
  - Required Checks: `<exact build / typecheck / test commands>`
  - Decision Gaps & No Silent Substitution: Resolve routine reversible details locally; if a shared contract gap or external blocker arises, finish unaffected independent work and surface the gap at the top of the report. Never author substitute business code in Neon if Codex/Rex fails—report `BLOCKED` to Root with `result.json` and Rex `block_id`.
- Final Report Format (lead with these fields; notify `<parent_conversation_id>` via `agentapi send-message` when durable):
  - `COMPLETED | BLOCKED | FAILED`, full branch ref (`refs/heads/...`), checks run + outcomes, `consumed_contracts`, `attributable_changed_paths`, deviations (including any direct user steering or Spec vs. Implementation Delta), open shared questions, and (for `sub-root`) what was delegated and how integrated coexistence was verified.
```

---

## 2. Neon Shepherd -> Codex Astra Prompt (`--prompt-file`, Full vs. Fast Lane)

Keep prompts lean (omit generic formatting/style lectures). For `--lane fast` localized single-shard tasks, use the compact fast-lane block below; for `--lane full` cross-module or `Carbon High`-driven hard work, include `--contract-version <K=V>` and full incumbent/shared-layer anchors:

```markdown
# Fast-Lane Subtask (`--lane fast`, defaults `--effort high`)
- Objective: <Exact localized behavior or bugfix to deliver.>
- Entry Points & Allowed Write Scope: <file:line anchors and allowed paths/globs; preserve pre-existing dirty files>
- Verification Commands: <exact test / typecheck / build command(s)>
- Report any unexpected cross-boundary blocker in `decision_gaps` without silently downgrading scope.
```

Full-lane template (`--lane full`):

```markdown
# Subtask Specification: <concise title>

## Objective
<Exact behavioral or structural outcome to deliver within this checkout.>

## Frozen Contracts, Verified Facts & Ruled-Out Paths
- Consumed Contract Versions (echo every consumed tag in `consumed_contracts`): `<e.g. auth-token=v2, error-envelope=v1>`
- Verified Baseline Facts: `<confirmed file:line invariants>`
- Unverified Leads to Confirm: `<items requiring code/test inspection before relying on them>`
- Ruled Out: `<approaches not to retry>`

## Scope & Anchors
- Entry points: `<path/to/fileA>:<line>`, `<path/to/fileB>:<line>`
- Known Incumbents to Reuse / Extend (`Adopt > Adapt > Extend`): `<existing helpers, types, adapters, validators, or stdlib/dependency APIs owning adjacent concepts>`
- Shared / Neutral Layers (keep 100% feature-agnostic; invert via generic contract if needed): `<paths or "none">`
- Multimodal repro artifacts (inspect natively without pre-transcription): `<paths or "none">`
- Allowed write scope: `<paths/globs>` (keep maintained source files `< 350` physical lines via genuine single-responsibility decomposition—never count-only compaction or catch-all `utils`/`helpers` dumps; in `persistent` mode, confine all iterative refinement strictly inside these paths)
- Off-limits paths: `<paths/globs>`
- Pre-existing unrelated dirty files (preserve untouched): `<paths or "none">`

## Obstacle Handling, Decision Gaps & Verification
- Pivot across alternative implementation tactics within `Allowed write scope` when a local approach fails. Never settle shared cross-boundary contract changes or silently downgrade requested behavior: finish and verify all unaffected independent work first, propose options in `deviations`, and record shared blockers in `decision_gaps`.
- Run and report in `verification_commands`:
  1. `<exact test / typecheck / build command>`
  2. `<exact coexistence / regression check>`
- Explicitly note `0% direct test coverage` in `residual_risks` for any touched runtime path lacking direct tests.
```

---

## 3. Neon Shepherd -> Codex Astra Mid-Turn Steering Prompt (`steer` — Scope & Real-Time Thermobot Quality)

Invoke `steer` **only** under `$multitask-coordinator`'s intervention conditions OR when `watch` / `pulse` `thermo_pulse` surfaces **verified structural drift** after a quick `file:line` ownership and divergence check (e.g., `crossed_350` / `growing_over_350` mixed responsibilities, `shared_layer_pollution` concrete feature import in a neutral layer, `parallel_wheel` reinventing an existing incumbent, `catch_all_module` dumping, or `root_cause_masking` / `type_contract_erosion`)—never to micro-manage `thermo=clean` reasoning or flatten load-bearing concurrency/recovery invariants. `steer` confirms the old Rex block stopped writing and captures `recovery_baseline` (including pre-steer `thermo_pulse`) automatically:

```markdown
# Mid-Turn Course Correction (Recovery Baseline & Structural Ownership Reconciled)

Incorporate this narrow correction from the current workspace recovery baseline:

- **Trigger & Lens / Contract Version**: <e.g. `thermo_pulse` confirmed `shared_layer_pollution` at `src/shared/dispatcher.ts:14`, `crossed_350` at `src/order_service.py` (328 -> 374 lines), `parallel_wheel` duplicating `src/money/format.ts:formatCurrency`, or contract update `auth-token=v3`>
- **Structural / Architectural Remedy**:
  - <For parallel wheel / catch-all dump: adopt or extend incumbent `<path>:<symbol>` instead of maintaining a duplicate or `utils`/`helpers` copy.>
  - <For shared-layer pollution: move feature-specific logic/imports back into `<owning_feature_path>` or invert coordination through a feature-agnostic contract—never relocate feature logic into another shared file.>
  - <For 350-line gate: extract cohesive responsibility `<unit>` (`<owner_contract>`) with one-way dependencies; do not use horizontal compaction, shortened names, dropped types, or thin pass-through wrappers.>
  - <For shortcut masking / loose types: fix root cause at `<producer_path>:<line>` while preserving load-bearing concurrency/recovery/external-boundary guards.>
- **Partial Work Disposition**: <retain valid attributable edits in X; refactor/revert drifting edits in Y; preserve pre-existing unrelated dirty files Z>

Complete the remaining subtask requirements, echo active contract versions in `consumed_contracts`, update `structural_quality`, record any brief delta in `deviations`, re-run verification commands, and emit the structured final report.
```

---

## 4. Neon Shepherd -> Codex Astra Rework Prompt (`resume --effort high`)

Consolidate verified blocking findings (merging `$thermobot` `F#` and `$bugbot` `B#` cards when dual-gated) into at most 2 `resume --round <1|2> --effort high` rounds. **Triage before dispatching rework**: forward confirmed `high`/`medium` regressions and zero-risk `low` fixes; do not stack fragile regex whack-a-mole or shared-layer workarounds for contrived fuzzing inputs or `low` legacy fallbacks—record those as accepted trade-offs or escalate to the user. If Round-1 rework produces `rework_convergence.convergence_signal == "widening_warning"` or introduces a second-order `medium`/`high` regression in the same mechanism, **do not stack a Round-2 forward patch**—revert to `pre_rework_tree_sha` and simplify the design (or pause for user arbitration):

```markdown
# Review Rework — Round <1 | 2> (Targeted High-Effort Repair)

Address the blocking findings below within your write boundary (do not expand into pre-existing baseline notes):
- Evaluate each finding on its merits against repository evidence: repair confirmed defects/structural flaws cleanly; if concrete caller, lock, or test evidence disproves a finding or shows the change would break a load-bearing runtime invariant, report exact `file:line` counter-evidence in `decision_gaps` and `deviations` rather than introducing a regression.

## Blocking Defect Findings (Carbon High / `$bugbot`)
- `[B1]` `<file>:<line>` — <root cause, broken invariant, and required behavior> (read-only card: `<tmp/reviews/.../findings/B1.md>`)

## Blocking Structural Findings (Neon High / `$thermobot`)
- `[F1]` `<file>:<line>` — <ownership, shortcut, reinvention, or 350-line seam> (read-only card: `<tmp/reviews/.../findings/F1.md>`)

## Re-Verification
Re-run `<exact verification commands>`, confirm Git `HEAD`/branch invariance and untouched `tmp/reviews/`, echo `consumed_contracts`, and emit the updated structured report.
```

---

## 5. Fresh-Context Review Contracts (Tier-Pinned)

Never `fork` the author into a reviewer. Pass objective task scope, consumed contract versions, baseline SHA, and `<shepherd_worktree_path>`:

- **Default Semantic Review (`gemini-4-carbon-high` ONLY)**: Read-only audit of `git diff <base_sha>` + untracked source files (excluding `tmp/reviews/`). Enforce grep-hit exhaustion on all callers/writers/observers of touched shared state, trace cross-boundary handlers into real implementations, verify consumed contract versions and coexistence with existing entry points, flag `0% direct test coverage` or vacuous test mirages, and partition output into **Blocking Regressions** vs. **Pre-Existing Baseline Notes** (`git show <base_sha>:<path>`).
- **`$bugbot` Defect Gate (`gemini-4-carbon-high` ONLY)**: Load `$bugbot` with `Action: detect`, `Full Repository Path: <shepherd_worktree_path>`, `Diff: <uncommitted changes | branch changes>` for Round 0—and strictly **`Diff: repair delta` with `Base Branch: <rework_convergence.pre_rework_tree_sha>`** for post-rework verification (never full-tree rescanning the entire working tree after `resume`). Populate `Custom Instructions` with all `Declared Intentional Changes vs. HEAD` (`intentional_changes`) and consumed contract versions, and exclude `tmp/reviews/`.
- **`$thermobot` Structural Gate (`gemini-4-neon-high` ONLY — Never Carbon)**: Load `$thermobot` in `Review` phase against `<shepherd_worktree_path>` (`<base_sha>` diff excluding `tmp/reviews/`), persist `tb-*` under `<shepherd_worktree_path>/tmp/reviews/`, validate with `check_report.py` (`exit 0`), and return the concise gate summary.
