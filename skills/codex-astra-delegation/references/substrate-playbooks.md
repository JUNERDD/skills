# Substrate Playbooks: `/swarm` and `$multitask-coordinator` Subtask Model

Wire **Root Dispatcher (`Carbon High` primary, or `Neon` `neon-xhigh` / `neon-high`) -> Neon Shepherd (`leaf` or `bounded sub-root`) -> Rex-Hosted Codex Astra (`gpt-6.3-astra`) -> Tier-Pinned Review** onto Antigravity while enforcing `$multitask-coordinator`'s subtask ownership, isolation, continuity, and user-governed integration rules.

## Contents

- [1. Subtask Substrate & Role Selection Matrix](#1-subtask-substrate--role-selection-matrix)
- [2. Premise Check, Base Anchoring & Ephemeral Memory](#2-premise-check-base-anchoring--ephemeral-memory)
- [3. Playbook A: `/swarm` Board Orchestration (In-Run Shards)](#3-playbook-a-swarm-board-orchestration-in-run-shards)
- [4. Playbook B: `$multitask-coordinator` In-Run Subagents](#4-playbook-b-multitask-coordinator-in-run-subagents)
- [5. Playbook C: User-Governed Durable Sub-Tasks (`Leaf` vs. `Bounded Sub-Root`)](#5-playbook-c-user-governed-durable-sub-tasks-leaf-vs-bounded-sub-root)
- [6. Healthy Continuity, Conflict Routing & Coexistence Closeout](#6-healthy-continuity-conflict-routing--coexistence-closeout)

---

## 1. Subtask Substrate & Role Selection Matrix

Choose **substrate** (in-run vs. durable) and **hierarchy role** (`leaf` vs. `bounded sub-root`) independently:

| Subtask Shape | When To Use | Authorization Gate | Subtask Role (`--subtask-role`) |
|---|---|---|---|
| **In-Run Fast-Lane Subtask** (direct Shepherd or `invoke_subagent` with `--lane fast`) | Bounded single-shard localized change (clear scope, minimal cross-boundary risk) where low orchestration overhead and direct `diff_summary` review beat full dual-gate ceremony. | Authorized by the current task scope. | `leaf` (`--lane fast`, default `--effort high`). |
| **In-Run Full-Lane Subtask** (`/swarm` worker or `invoke_subagent` with `--lane full`) | Root Dispatcher needs the result **within this run** across contract-coupled, cross-module, or `Carbon High`-driven hard work requiring real-time `thermo_pulse` and tier-pinned fresh review. | Authorized by the current task scope. | `leaf` (or in-run `subplanner` only for a multi-stream exclusive domain). |
| **Durable `Leaf` Sub-Task** (`agentapi` leaf session or Rex-detached background branch) | Self-contained deliverable landing on its own branch (`refs/heads/...`), PR, or report that may outlive Root's run and that the user may steer/inspect separately, dominated by one sequential change or module. | **User-governed**: start only when the user asked for separate/parallel/background work; propose it first otherwise. | `leaf` — **omit** `$multitask-coordinator` from its brief; executes directly without spawning sub-workers. |
| **Durable `Bounded Sub-Root`** (`agentapi` Neon session with isolated worktree) | User-requested separate piece that **clears the subplanner bar** on its own: multiple independent workstreams inside its own write boundary, an exclusive decision domain, and clear acceptance/escalation rules. | **User-governed**: start only when requested; brief names `$multitask-coordinator` + `$codex-astra-delegation`, granted decision domains, and any explicit `/swarm` authorization. | `sub-root` — coordinates descendants inside its worktree branch only; never merges into Root's checkout or starts unrequested durable sessions. |

**Universal Anti-429 & Mode-Gate Guardrails**:
- Name every Antigravity swarm worker and subagent strictly by **functional domain role** (`billing-shepherd`, `billing-defect-reviewer`, `billing-struct-reviewer`)—never `codex-*`, `astra-*`, `openai-*`, or `gpt-*`. On Turn-1 0-tool-call `429`s in `<appDataDir>/brain/<worker-id>/.system_generated/logs/transcript.jsonl`, switch to a clean functional role name or another model family rather than cycling same-family tiers.
- Call `swarm` ONLY when `/swarm` is active (or carried in an explicit user-authorized sub-root brief).
- Pin reviewers strictly: **`gemini-4-carbon-high`** for Default Semantic and `$bugbot` defect review; **`gemini-4-neon-high` ONLY** for `$thermobot` structural review.
- Respect active subscription concurrency: keep `--max-concurrent 3` (default for Pro plans; `2` for conservative tiers; `0` only on metered `OPENAI_API_KEY`). If `run` returns `status: "concurrency_limit_reached"`, queue the shard until an active Shepherd finishes rather than disabling the cap on a consumer subscription.

---

## 2. Premise Check, Base Anchoring & Ephemeral Memory

1. **Spot-Check the Premise**: Resolve vague references into exact paths, symbols, and contract versions; inspect `git status --short` and verify the work is still needed before dispatching. Treat pre-existing dirty files as user-owned (`preserved_unrelated_dirty_paths`).
2. **Anchor the Worktree Base**: Cut every isolated `git worktree` (`git worktree add -b <branch> <path> <base_sha>`) from the **exact commit/branch holding the upstream work it builds on**—remembering uncommitted edits in the main checkout do NOT enter a worktree. If a subtask depends on uncommitted edits, ask the user before committing first, or share the checkout only across non-overlapping paths with an explicit ban on `git commit` and branch switches.
3. **Selective Owned Ephemeral Shared Memory**:
   - Materialize a single-writer `<run-root>/` (`index.md`, `decisions/<domain>.md`, `.multitask-coordinator-session.json`) only when recursive planning, compactions, or multi-worker contract handoffs justify it.
   - **Never pass ephemeral `<run-root>/` paths to a durable sub-task** (the run root may be cleaned while the durable session still runs); inline accepted contract content directly into the durable brief. A `bounded sub-root` creates and cleans up its **own separate** run root if needed.

---

## 3. Playbook A: `/swarm` Board Orchestration (In-Run Shards)

When `/swarm` is active with Root on **Carbon High** (`gemini-4-carbon-high`) or **Neon** (`gemini-4-neon-xhigh` / `gemini-4-neon-high`)—`swarm{action:"add"}` accepts explicit full `gemini-4-*` IDs from either root family:
1. Load `swarm_pane`, title the swarm, add `narrator`/`monitor` only if listed in active skills, and create per-area channels when $>8$ workers or $\ge 2$ independent areas run.
2. Add `<domain>-shepherd` (`model:"gemini-4-neon-high"` or `"neon-xhigh"`, `workspace:"share"`), `<domain>-defect-reviewer` (`model:"gemini-4-carbon-high"`, `workspace:"inherit"`), and optional `<domain>-struct-reviewer` (`model:"gemini-4-neon-high"`, `workspace:"inherit"` for `$thermobot`).
3. Shepherd runs `preflight` -> `run --detach --lane full --effort high --contract-version <K=V> --rex-label <domain>` (always default `high`; pass another effort only if the user explicitly specified it—route hard architectural/invariant problems to `Carbon High` instead of raising Codex effort) -> `watch --wait-seconds 180` (`180` default; `240–300` only when the user explicitly specified `persistent`, keeping running heartbeats lean with zero `preview_patch`/`captured_tail`). On each heartbeat, Shepherd inspects `progress.commentary`, `progress.diff_summary` numstat, and `progress.thermo_pulse`: if `thermo_pulse.status == "drift_suspected"` (or high-signal `reinvention_leads` / `shared_layer_pollution` / `crossed_350` appear), Shepherd verifies `file:line` ownership/divergence and steers immediately via `steer --detach` (reusing its existing concurrency slot) before drift compounds. On `state == "finished"`, Shepherd verifies `contract_versions.unconfirmed == []`, `git_boundary.ok == true`, final `diff_summary.preview_patch`, and clean `thermo_pulse`, then `@mentions` reviewer(s) with its share worktree path and base SHA (defaulting to one `Carbon High` review and adding `Neon High` `$thermobot` only when architectural/structural risk or `thermo_pulse` drift warrants dual gating).
4. For localized single-shard tasks that do not touch shared cross-module contracts, Shepherd runs `--lane fast` **synchronously without `--detach`** (0 `watch` heartbeat turns, defaulting `--effort high` and skipping initial `thermo_pulse`) and lets Root verify final `diff_summary` + verification commands directly, escalating to fresh `Carbon High` review only when risk warrants.
5. Reviewers inspect read-only (persisting only `tmp/reviews/` for `$bugbot`/`$thermobot`). Shepherd consolidates blocking findings into $\le 2$ `resume --round <1|2> --effort high` rounds, excludes `tmp/reviews/`, commits onto its share branch, and wakes `@coordinator [done]`. Root inspects `git diff` and lands the branch **before** `swarm{action:"kill"}`.

---

## 4. Playbook B: `$multitask-coordinator` In-Run Subagents

When `/swarm` is not active and results are needed in-run, note that `invoke_subagent` only accepts `Model` in `['inherit', 'pro', 'flash', 'flash_lite']`:
- **Root = `Carbon High` (`gemini-4-carbon-high`)**: `Model="pro"` maps to `Neon High` (Shepherd & `$thermobot`); `Model="inherit"` maps to `Carbon High` (Default Semantic & `$bugbot`). Both families are reachable natively via `invoke_subagent`.
- **Root = `Neon` (`gemini-4-neon-xhigh` / `gemini-4-neon-high`)**: `Model="pro"` maps to `Neon High` (Shepherd & `$thermobot`), whereas `Model="inherit"` inherits **Neon** and **cannot** cross families to `Carbon High`. Never silently downgrade `$bugbot` or required `Carbon High` review onto Neon: either run under `/swarm` (Playbook A, `model:"gemini-4-carbon-high"`) or, with user authorization for a separate session, dispatch a read-only `agentapi new-conversation --model=gemini-4-carbon-high` reviewer that reports back to `$ANTIGRAVITY_CONVERSATION_ID` via `agentapi send-message`.

1. Isolate concurrent writers into disjoint `git worktree` branches created during preflight.
2. Dispatch `<domain>-shepherd` (`Model="pro"`), which drives Rex-hosted Codex Astra (`run --detach` + `watch` / `steer`) and returns `result.json`, `session_id`, `branch_ref`, and `attributable_changed_paths`.
3. Unlock dependent downstream nodes **immediately** once an upstream contract owner or node is accepted—never impose wave barriers waiting on unrelated siblings.
4. Dispatch fresh read-only reviewers: `$thermobot` via `invoke_subagent(Model="pro")` (`Neon High`); Default Semantic / `$bugbot` via `invoke_subagent(Model="inherit")` when Root is `Carbon High`, or via user-authorized `agentapi --model=gemini-4-carbon-high` when Root is `Neon`. Route consolidated rework (max 2 rounds) back via `send_message` to the live Shepherd `conversationId` (spawning a fresh reviewer if Round 2 alters concurrency/contracts).

---

## 5. Playbook C: User-Governed Durable Sub-Tasks (`Leaf` vs. `Bounded Sub-Root`)

Start only when the user asked for separate/background execution:

```bash
git worktree add -b feat/<domain> /path/to/worktrees/<domain> <verified_base_sha>

agentapi new-conversation \
  --model=gemini-4-neon-high \
  --title="Subtask: <domain>" \
  "<Self-Contained Durable Brief — omits $multitask-coordinator for leaf; names $multitask-coordinator + granted decision domains + parent $ANTIGRAVITY_CONVERSATION_ID for bounded sub-root>"
```

- **As a Durable `Leaf`**: Neon runs a single Rex-hosted Codex Astra workflow (`--subtask-role leaf`) inside `/path/to/worktrees/<domain>`, stops at the brief's `Done means` boundary (working-tree edits or commits on `refs/heads/feat/<domain>`—stopping before commit when the user did not specify), wakes Root via `agentapi send-message "<parent_id>" "[review-ready] ..."` for tier-pinned review (`Carbon High` directly if Root is Carbon, or via `agentapi new-conversation --model=gemini-4-carbon-high` if Root is Neon), and never spawns sub-workers.
- **As a Durable `Bounded Sub-Root`**: Follows `$multitask-coordinator`'s *Run As A Bounded Sub-Root* contract inside `/path/to/worktrees/<domain>` (`--subtask-role sub-root`): owns only granted decision domains, bounds every child Astra worker to its worktree minus off-limits paths, integrates child work onto `refs/heads/feat/<domain>` only, continues independent work when a shared decision gap arises (placing the gap at the top of its report), and sends its final evidence-backed report to `<parent_id>` without polling.

---

## 6. Healthy Continuity, Conflict Routing & Coexistence Closeout

- **Healthy Continuity, Real-Time `thermo_pulse` Triage & User Direct Steering**: Leave `thermo=clean` healthy workers alone. Treat `thermo_pulse` leads as candidates requiring a fast read-only `file:line` ownership and divergence check (confirming neutral shared layer vs. composition root, same-reason domain coupling vs. justified divergence, and ensuring load-bearing concurrency/ordering/recovery guards are never flattened). Before retrying or steering a writer, confirm stop (`writer_stop_uncertain` keeps the boundary blocked) and pass `recovery_baseline`. If the user directly steers the Rex pane (`codex resume <session_id>`) or durable session, treat the output as a superseding user proposal and reconcile contract deviations through the decision owner at integration.
- **Decision Revisions & Conflict Routing**: Version material shared decision updates, reconfirm queued nodes, and evaluate running outputs against the new version on completion. Route semantic conflicts to the decision owner, compatible textual conflicts to a neutral merge arbiter, acceptance conflicts to tier-pinned review, and hot-path contention to a single convergence node.
- **Merge Gate, Worktree Cleanup & Coexistence Synthesis**:
  - Merge a durable sub-task's branch (`refs/heads/...`) into Root's checkout **only on the user's explicit go-ahead**, and never push unasked. Once merged and verified contained in target with no unmerged changes or active Rex block, remove the merged worktree (`git worktree remove`) and local branch (`git branch -d`).
  - If Root closes while durable sub-tasks still run (or merge is deferred), report each durable sub-task's state, full branch ref (`refs/heads/...`), worktree path, Rex `session_id`/`block_id`, Codex `session_id`, and remaining work.
  - Check integrated changes against the **existing-capability map** (coexistence, preserved entry points, adapter action semantics) before declaring completion.
