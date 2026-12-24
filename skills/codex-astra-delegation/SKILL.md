---
name: codex-astra-delegation
description: >-
  Orchestrate multi-subtask engineering work from Antigravity by combining
  $multitask-coordinator's subtask ownership, leaf-vs-sub-root discipline, and
  contract-versioned briefs with Carbon or Neon root dispatch, Neon subtask
  shepherds, Rex-hosted Codex CLI (default gpt-6.3-astra, configurable via
  CODEX_ASTRA_MODEL) execution across tiered full and fast lanes (active
  concurrency capping, live watch with bounded diff summaries and inspect hints,
  real-time Thermobot structural pulse, mid-turn steer, and fork), and
  tier-pinned independent review (Carbon High for default semantic or $bugbot
  review; Neon High exclusively for $thermobot review). Applies when
  coordinating parallel, durable, or bounded Rex-hosted subtasks from
  Antigravity across /swarm or $multitask-coordinator. Does not apply to trivial
  inline single-agent edits, non-Codex delegation, or standalone interactive
  Codex TUI sessions.
---

# Codex Astra Delegation

## Overview

Coordinate complex engineering tasks initiated inside **Antigravity** by uniting **`$multitask-coordinator`'s subtask ownership model** with **Rex-hosted, real-time steerable Codex CLI (`gpt-6.3-astra`)** execution across four roles:

1. **Root Dispatcher (`Carbon High` `gemini-4-carbon-high` primary — mandatory driver for hard problems; or `Neon` `gemini-4-neon-xhigh` / `gemini-4-neon-high` for routine coordination)**: Scheduler, root decision owner, hard-problem architect (owning complex cross-subsystem design, concurrency/state-machine invariants, and thorny root-cause analysis rather than escalating Codex effort), premise verifier, worktree/branch isolator, conflict arbiter, and final coexistence integrator.
2. **Subtask Coordinator / Shepherd (`Neon` — `gemini-4-neon-high` or `gemini-4-neon-xhigh`)**: Owns one bounded subtask—as a **`leaf`** by default, or as a **`bounded sub-root`** only when its piece clears the subplanner bar. Drives Codex CLI via Rex (`run --detach`, `watch`, `pulse`, `steer`, `fork`) under an active concurrency cap (`--max-concurrent`, default `3` for Pro subscriptions), monitors bounded turn-level `diff_summary` and `inspect_hints`, audits live **`thermo_pulse`** telemetry in `full` lane to steer structural drift mid-flight before bad abstractions harden, owns Git hygiene on its subtask branch (`refs/heads/...`), and coordinates up to **2 post-review rework rounds** (`resume`).
3. **Primary Executor (`Codex CLI` via `Rex`, default `gpt-6.3-astra` / `CODEX_ASTRA_MODEL`)**: Executes stable leaf contracts through the official unmodified `codex exec` interface inside a non-focus-stealing terminal window in **Rex Server** (`astra-delegation` session), respecting `workspace-write` sandboxing and programmatic Git `HEAD`/branch invariance.
4. **Tier-Pinned Independent Reviewer (Fresh Read-Only Context)**:
   - **Default Semantic Review** or **`$bugbot` Defect Review**: Runs **strictly on `Carbon High` (`gemini-4-carbon-high`)**.
   - **`$thermobot` Structural Review**: Runs **strictly on `Neon High` (`gemini-4-neon-high`) ONLY**—never on Carbon.

Apply this skill whenever the user's goal is to coordinate parallel, durable, or bounded Rex-hosted Codex subtasks from Antigravity. Choose **`--lane fast`** for localized single-shard work where low orchestration overhead is preferred, and **`--lane full`** (default) for cross-module or contract-coupled engineering. **Always default Codex to `--effort high`**; pass another effort (`xhigh`, `max`, `ultra`, `persistent`) **only when explicitly specified by the user**, and route hard architectural, concurrency, invariant, or root-cause problems to **`Carbon High`** as the driving coordinator/architect instead of escalating Codex effort. Skip this skill for trivial inline edits, non-Codex delegation, or standalone interactive Codex TUI usage.

## Execution Lanes (`full` vs. `fast`) & Effort Policy

- **Effort & Hard-Problem Routing**:
  - **Codex default (`high`)**: Always default to `--effort high` across `fast`, `full`, `resume`, and `fork` whenever the user did not specify another effort.
  - **Hard problems -> drive with `Carbon High`**: Complex architecture, concurrency/async state machines, invariant-heavy refactors, and tricky root-cause debugging should be **driven by `Carbon High` (`gemini-4-carbon-high`)** (decomposing, anchoring invariants/contracts, or authoring critical design) while delegated Codex turns remain on `high`—do not autonomously bump Codex to `max`/`ultra`/`persistent`.
  - **Other Codex efforts (`xhigh` / `max` / `ultra` / `persistent`) — explicit user specification only**: Never choose a non-`high` Codex effort on your own; set it only when the user explicitly requests that exact effort.

| Dimension | `--lane full` (Default) | `--lane fast` (Lightweight Direct) |
|---|---|---|
| **Best Fit** | Cross-module changes, parallel contract-coupled shards, or `Carbon High`-driven hard problems | Localized single-shard features or fixes with clear acceptance criteria and minimal cross-boundary risk |
| **Effort & Brief** | Defaults `--effort high` (other efforts only if explicitly specified by the user) + full versioned brief | Defaults `--effort high` (other efforts only if explicitly specified by the user) + compact fast-lane brief & lean boundary footer |
| **Execution & Heartbeat** | `--detach` + coarse event-driven `watch` (`180s` default; `240s-300s` only if user explicitly specified `persistent`) | Synchronous `run` without `--detach` (0 heartbeat turns; wait via host background-command notification) |
| **Live Telemetry** | Lean `watch` heartbeat (`commentary` tail + numstat `diff_summary` + compact `thermo_pulse` when clean, zero `preview_patch`/`captured_tail` until `finished`) | Full `diff_summary` (with `preview_patch`) + `inspect_hints` emitted once on completion (`thermo_pulse` skipped on initial run, auto-enabled on `resume`) |
| **Safety & Compliance** | `workspace-write` sandbox, Git `HEAD` invariance, active `--max-concurrent` cap | Same non-negotiable safety, Git `HEAD` invariance, and active `--max-concurrent` cap |
| **Verification Gate** | Risk-tiered fresh review: default to a single `Carbon High` semantic/`$bugbot` review; add `Neon High` `$thermobot` only when structural/architectural risk or `thermo_pulse` drift warrants dual gating (max 2 `resume` rounds) | Coordinator/Shepherd inspection of final `diff_summary` + verification output (0 extra reviewers; escalate to fresh `Carbon High` review only if risk warrants) |

## Dependencies

- **`multitask-coordinator`**: Governs subtask substrate choice (in-run vs. user-governed durable sub-tasks), `leaf` vs. `bounded sub-root` roles, versioned decision/contract ownership, ephemeral shared memory, healthy-worker continuity, and user-held merge gates.
- **`rex`**: Terminal-session daemon substrate (`rex new`, `rex run --focus=false --keep-open`, `rex wait --for`, `rex send-key ctrl+c`, `rex block call process`, `rex capture`).
- **`swarm` & `swarm_pane`**: Shared-board worker orchestration, `workspace:"share"` isolation, and explicit `gemini-4-*` model pinning when `/swarm` is active.
- **`bugbot`** (`Carbon High` ONLY) & **`thermobot`** (`Neon High` ONLY): Defect-first (`bb-*`) and structural maintainability (`tb-*`) gates. Beyond post-turn `tmp/reviews/` reports, `$thermobot`'s reuse, layer-ownership, anti-shortcut, and 350-line standards power real-time `thermo_pulse` telemetry (auto-invoking `thermobot/scripts/reinvention_audit.py` read-only when co-installed) during every Neon Shepherd `watch` / `pulse` cycle.
- **`uv`**: Runtime launcher (`uv run`) for `scripts/codex_astra_delegate.py`.

## Subtask Invariants (From `$multitask-coordinator`)

1. **Substrate Choice & User-Governed Durable Gate**: Size alone never makes a subtask durable. Keep any subtask whose output Root needs within the current run as an **in-run** worker (`/swarm` or `invoke_subagent`). Start a **durable sub-task** (separate `agentapi` session or out-of-run Rex background branch) **only when the user asked for separate/parallel/background work**; propose it otherwise.
2. **`Leaf` by Default, `Bounded Sub-Root` on Subplanner Bar**: Assign `--subtask-role leaf` (and omit `$multitask-coordinator` from its brief) whenever one sequential change, one shared file, or an unsettled root decision dominates. Appoint a **`bounded sub-root`** (`--subtask-role sub-root`, naming `$multitask-coordinator` and granted decision domains in an isolated `git worktree`) only when the piece contains multiple independent workstreams inside its own write boundary.
3. **Spot-Check Premise & Freeze Versioned Inputs**: Before writing any brief, spot-check target paths and `git status --short`, cut worktrees from the **exact base commit holding required upstream inputs**, mark **verified facts vs. unverified leads**, never pass ephemeral shared-memory paths into durable briefs, and bind `--contract-version <DOMAIN=VER>` so stale-contract output is caught at integration.
4. **Healthy Worker Continuity, Live `thermo_pulse` Triage & Single-Writer Stop Confirmation**: Never busy-poll; wait on host completion events or event-driven `watch --wait-seconds <N>` (`rex wait --for`). Leave `thermo=clean` workers undisturbed. When `progress.thermo_pulse` flags `drift_suspected` (`crossed_350`, `growing_over_350`, `shared_layer_pollution` feature imports, `root_cause_masking`, `count_only_compaction`, or `reinvention_leads`), Neon Shepherd verifies `file:line` baseline ownership, divergence, and load-bearing runtime invariants before firing `steer`—never applying count-only compaction or flattening load-bearing concurrency/recovery guards. `steer` confirms the prior Rex block stopped writing (`status: "writer_stop_uncertain"` blocks unsafe double-writes) and records `recovery_baseline` (including pre-steer `thermo_pulse`).
5. **User Steering, Incremental Unblocking & Merge Gate**: Treat direct user steering in `Rex.app` or a sub-root session as a superseding proposal reconciled through the decision owner. Unlock downstream dependents immediately upon upstream acceptance (no wave barriers). Merge durable sub-task branches (named by full ref `refs/heads/...`, never pushed unasked) **only on the user's explicit go-ahead**, and verify existing-capability coexistence before closing.

## Quick Start

```bash
SKILL_CLI="$HOME/.agents/skills/codex-astra-delegation/scripts/codex_astra_delegate.py"

# 1. Preflight Rex Server, Codex CLI, active concurrency slots, auth mode, and Git baseline
#    (models_cache.json mismatches emit non-blocking warnings unless --strict-model-cache is passed)
uv run "$SKILL_CLI" preflight --workdir /path/to/worktree --output /tmp/astra/auth/preflight.json

# 2a. Full-lane detached leaf subtask (always defaults to --effort high; set other efforts only if user explicitly specified)
uv run "$SKILL_CLI" run --detach --lane full --max-concurrent 3 \
  --workdir /path/to/worktree --effort high --subtask-role leaf \
  --contract-version auth-token=v2 --contract-version error-envelope=v1 \
  --rex-label auth-shard --prompt-file /tmp/astra/auth/brief.md \
  --run-dir /tmp/astra/auth/logs --output /tmp/astra/auth/launch.json

# 2b. Fast-lane localized subtask (synchronous without --detach -> 0 heartbeat turns; defaults --effort high)
uv run "$SKILL_CLI" run --lane fast \
  --workdir /path/to/worktree --rex-label quick-fix \
  --prompt-file /tmp/astra/fix/brief.md \
  --run-dir /tmp/astra/fix/logs --output /tmp/astra/fix/result.json

# 3. Event-driven heartbeat watch (180s default; 240-300s if user explicitly specified persistent; lean while running, full diff preview on exit)
uv run "$SKILL_CLI" watch --run-dir /tmp/astra/auth/logs --wait-seconds 180 --output /tmp/astra/auth/watch.json

# 3b. Optional instant read-only Thermobot structural pulse at any checkpoint
uv run "$SKILL_CLI" pulse --workdir /path/to/worktree --run-dir /tmp/astra/auth/logs --output /tmp/astra/auth/pulse.json

# 4. Mid-turn steer ONLY on confirmed drift or superseding contract/user update (verifies writer stop first)
uv run "$SKILL_CLI" steer --detach \
  --workdir /path/to/worktree --run-dir /tmp/astra/auth/logs \
  --prompt-file /tmp/astra/auth/steer_1.md --output /tmp/astra/auth/steer_1.json

# 5. Post-review rework (after Carbon/$bugbot or Neon/$thermobot review, capped at 2 rounds at high effort)
uv run "$SKILL_CLI" resume \
  --workdir /path/to/worktree --session-id "<session_id>" --round 1 --effort high \
  --contract-version auth-token=v2 --prompt-file /tmp/astra/auth/rework_r1.md \
  --run-dir /tmp/astra/auth/logs --output /tmp/astra/auth/result_r1.json
```

## Utility Scripts

Always invoke `<skill-dir>/scripts/codex_astra_delegate.py` via `uv run` using its resolved absolute path. Every subcommand writes structured JSON to `--output` (required) and prints a one-line status summary to stdout.

- **`preflight`**: Verifies `rex whoami --json`, `codex --version`, read-only `auth_mode` (`api_key_env` vs. `codex_cli_login`, never reading secret values), live `concurrency` slot count, and `git` baseline. Treats missing/unlisted `$CODEX_HOME/models_cache.json` entries as non-blocking `warnings` unless `--strict-model-cache` is passed, while still blocking incompatible `service_tier = "ultrafast"` or `mode = "pro"` on Astra models. Supports `CODEX_ASTRA_MODEL` and `CODEX_ASTRA_MAX_CONCURRENT` env defaults.
- **`run`**: Launches `codex exec` inside `--rex-session` (default `astra-delegation`) after acquiring an active concurrency slot. Supports `--lane {full,fast}` (default `full`), `--max-concurrent <N>` (default `3`; `0` disables cap for metered API keys), `--concurrency-wait-seconds <N>` (default `0.0`), `--max-diff-lines <N>` (default `160`), `--detach`, `--subtask-role {leaf,sub-root}`, `--contract-version <K=V>` (repeatable), `--intentional-change <TEXT>` (repeatable), `--effort {high,xhigh,max,ultra,persistent}` (always defaults to `high`; pass another effort only when explicitly specified by the user), `--web-search {inherit,live,cached,disabled}`, `--add-dir <DIR>`, `-p / --profile`, `--enable` / `--disable`, `-i / --image`, `--service-tier {inherit,default,fast,priority}` (default `inherit`), `--keep-pane {on-failure,always,never}`, `--rex-label`, and `--rex-server`.
- **`watch`**: Event-driven `rex wait --for <N>s` monitor (`--run-dir`, `--wait-seconds` — use `180s` by default and `240s-300s` only when the user explicitly specified `persistent` to avoid $O(N^2)$ heartbeat context growth; `--include-capture-lines` default `0`; `--max-diff-lines` default `0` while running, automatically falling back to `run`'s `160` on completion). While running, emits a lean heartbeat (latest 3 `commentary` notes, `active_commands`, file numstat `diff_summary`, `inspect_hints`, and compact `thermo_pulse` when `clean`, expanding full `thermo_pulse` detail only on `drift_suspected`); on completion, releases the concurrency slot, verifies Git `HEAD` invariance, attaches full final `diff_summary.preview_patch` / `inspect_hints` / `thermo_pulse`, checks `contract_versions.unconfirmed`, cleans up panes, and writes `state: "finished"`.
- **`pulse`**: Runs an instant (< 0.2s) read-only `thermo_pulse` scan on `--workdir` (optionally scoped by `--run-dir`'s pre-run baseline) without touching Rex or writing `tmp/reviews/`.
- **`steer`**: Confirms stop of the active Rex writer (`ctrl+c` + process exit check; blocks with `writer_stop_uncertain` if unconfirmed), reuses the run's existing concurrency slot without deadlocking at full capacity, records `recovery_baseline`, and resumes the warm `session_id` without burning the 2-round review rework cap.
- **`resume`**: Post-review rework (`--session-id`, `--round {1,2}`, `--effort high`, repeatable `--intentional-change`). Automatically captures non-destructive `pre_rework_tree_sha` and `post_rework_tree_sha` Git tree snapshots (without touching `.git/index` or `HEAD`), enforces `thermo_pulse` even in `fast` lane, and emits `rework_convergence` (`newly_widened_files`, `net_lines_delta`, `convergence_signal: converging|widening_warning`, and `recommended_rescan` pointing to `Diff: repair delta | Base Branch: <pre_rework_tree_sha>`).
- **`fork`**: Branches a warm `--session-id` via `codex exec fork` into a new `session_id` for competing hypotheses or follow-up shards.
- **`inspect`**: Queries filtered JSONL event slices (`--limit`, `--event-type`, `--tail`, `--round`, `--steer`) and live `rex_block` state.

## Orchestration Workflow

Read [references/substrate-playbooks.md](references/substrate-playbooks.md) for `/swarm`, in-run `$multitask-coordinator`, and durable `leaf` / `bounded sub-root` playbooks, and [references/brief-and-review-contracts.md](references/brief-and-review-contracts.md) for self-contained brief, steering, and review contracts.

- **Role Boundary & Root-Model Routing Gate**: Check your own role first. Only the Root Dispatcher (Carbon or Neon, or a brief-appointed `bounded sub-root` inside its granted write/decision boundary) decomposes subtasks; a `leaf` Neon shepherd executes directly without spawning descendants. When Root runs on **Neon** outside `/swarm`, `invoke_subagent(Model="inherit")` stays on Neon—route required `Carbon High` default/`$bugbot` review via `/swarm` (`model:"gemini-4-carbon-high"`) or a user-authorized `agentapi new-conversation --model=gemini-4-carbon-high` read-only session rather than running `$bugbot` on Neon.
- **Real-Time Thermobot Loop vs. Formal `$thermobot` Report Gate**: Upfront prompt guardrails + `watch`/`pulse` `thermo_pulse` + Neon Shepherd mid-turn `steer` enforce `$thermobot`'s reuse, layer-neutrality, anti-shortcut, and 350-line standards **in real time** as zero-artifact telemetry (never fabricating `tmp/reviews/tb-*` mid-turn). Formal persisted `tmp/reviews/YYYY-MM-DD-thermobot-report-<id>/` directories remain reserved for post-turn fresh `Neon High` `$thermobot` review.
- **Conflict, Convergence & Anti-Snowball Control**: Route semantic conflicts to the owning planner, compatible textual conflicts to a neutral merge arbiter, and acceptance conflicts to tier-pinned review (`Carbon High` for default/`$bugbot`; `Neon High` exclusively for `$thermobot`). On repeated hot-path contention, halt concurrent writers and schedule one convergence node. Before launching `resume`, triage findings rather than forwarding every `low` or adversarial-input edge case blindly; pass `--intentional-change` declarations into `$bugbot` `Custom Instructions` so deliberate UI/behavioral deltas are recorded as `Intentional change` rather than parity regressions. After `resume`, verify strictly with **`Diff: repair delta` against `rework_convergence.pre_rework_tree_sha`** (never full-tree rescanning the whole working tree). If Round-1 rework triggers `convergence_signal == "widening_warning"` or introduces a second-order `medium`/`high` regression on the same mechanism, **do not stack a Round-2 patch**—revert or simplify the mechanism (or escalate to the user), keep total rework capped at **2 rounds**, and disclose any **Spec vs. Implementation Delta**.

## Compliance, Concurrency & Rate Limiting

- **Official Runtime Boundaries Only**: Runs natively inside Antigravity and invokes the official unmodified `codex exec` CLI with the user's own local credentials. Never extract, copy, or proxy Antigravity or Codex OAuth tokens, and never share or pool an individual subscription across multiple users (including over `--rex-server`).
- **Active Concurrency Cap (`ActiveSlotRegistry`)**: File-locked slot leases (`slots.lock` + `active_slots.json` under `--lock-dir`) cap active parallel Codex runs at `--max-concurrent` (default **`3`**, tuned for dual Pro subscriptions; override via `CODEX_ASTRA_MAX_CONCURRENT`, use `2` for conservative tiers, or `0` for metered `OPENAI_API_KEY` billing). Stale/finalized/exited slots self-heal automatically, `steer` reuses its own slot without self-blocking, and overflow returns `status: "concurrency_limit_reached"` with live `active_slots` instead of hammering upstream quotas.
- **Launch Pacing & Hard-Quota Fail-Fast**: `LaunchRateLimiter` (`fcntl.flock` + `time.monotonic()`) spaces launches by `--min-launch-interval` (`1.0s` default); `rex_session.lock` serializes Rex session creation. Transient `429`/`5xx` failures backoff exponentially ($2^{\text{attempt}}$s, raising `RateLimitError` on exhaustion); hard quota, `subscription_sharing_usage_limit_exceeded`, `usage_limit`, auth, and `ultrafast` errors fail fast on attempt 1.

## Common Mistakes

- **Starting unrequested durable sessions or passing ephemeral memory paths into durable briefs**: Propose durable sub-tasks first when unrequested, and inline accepted decisions directly into durable briefs.
- **Over-orchestrating localized work, autonomously escalating Codex effort, or bypassing concurrency caps on subscriptions**: Use `--lane fast` for small single-shard changes, always default Codex to `--effort high` (never pass `xhigh`/`max`/`ultra`/`persistent` unless the user explicitly specified it; drive hard problems via `Carbon High` instead), and honor `concurrency_limit_reached` instead of setting `--max-concurrent 0` on consumer subscriptions.
- **Preempting healthy workers or spawning a second writer without stop confirmation**: Intervene only on defined triggers and honor `writer_stop_uncertain` blocks.
- **Anti-429 naming, reviewer tier swaps, screen-scraping TUI, or staging `tmp/reviews/`**: Use functional domain worker names (never `codex-*`/`astra-*`), keep `$thermobot` on `Neon High` and `$bugbot`/default review on `Carbon High`, never screen-scrape interactive TUI, and exclude `tmp/reviews/` from commits.
