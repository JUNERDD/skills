# Changelog

All notable changes to this skill collection are documented in this file.

This project uses SemVer for the collection version. GitHub release tags use the `vX.Y.Z` form.

## [0.2.33] - 2027-01-02

### Changed

- Use Code Doctor to diagnose a specific bug even on a clean checkout. It checks code, tests and saved logs first, then requests runtime evidence only when needed.
- Keep debug available for standalone capture, collector operations and offline log summaries. Capture a normal flow without a failure hypothesis, reuse a healthy collector across runs and preserve incomplete evidence before cleanup.
- Install Code Doctor and debug together with the website or README command, or install either skill separately. If debug is missing, Code Doctor explains how to install it and continues with available evidence.
- Link the collection to multiple agent directories with repeated `--target` options. Preserve existing targets on reinstall and roll back link changes across directories if installation fails.
- Make collector tests independent of which IDEs are installed.

## [0.2.32] - 2027-01-02

### Changed

- Replace Bugbot and Thermobot with Code Doctor. Install `code-doctor` to review correctness and maintainability together or separately. Existing reports still work for targeted repairs and verification.
- Redirect the former catalog pages to Code Doctor and keep local review reports and repair records under `tmp/reviews/` out of Git.
- Add `how-why` for read-only explanations of code paths and the design decisions documented in project history.
- Expand `product-motion-film` guidance on reference timing, framing moving subjects, diagnosing visual issues and reopening editable projects.
- Prefer native Aside CDP for memory leak checks and local file selection in `aside-devtools`.

## [0.2.31] - 2026-12-25

### Changed

- Add the aside-devtools skill for debugging an existing Aside tab through the Codex browser extension or Chrome DevTools MCP. Use $aside-devtools to invoke it with the separately installed aside-browser skill.
- Document how to verify CDP commands after permission changes and diagnose Native Messaging issues. Include a read-only macOS connection check.
- Add installation instructions and English and Chinese catalog entries.

## [0.2.30] - 2026-12-24

### Changed

- Help agents recognize when a user wants to try a proposed interface, even if the request never mentions a prototype. The high-fidelity-prototype skill now explicitly allows automatic selection.
- Show how to describe the interaction directly in the README and the English and Chinese skill catalog.

## [0.2.29] - 2026-12-24

### Changed

- Add high-fidelity-prototype for interactive web and native prototypes. Reuse existing product components and interactions when source is available, or start from a brief, design, or recording.
- Include guidance on isolating native prototypes, testing focus and interrupted motion, and distinguishing simulated outcomes from verified behavior.
- Add installation examples and English and Chinese catalog pages.

## [0.2.27] - 2026-12-16

### Changed

- Add the English product-motion-film skill for original launch films, feature spots and creative recuts across software, hardware and services.
- Design hero shots from the surrounding action, choose typography and caption colors for the product, and review each handoff at normal speed.
- Include a local rendering toolkit, audio and video checks, and installation guides in the English and Chinese website catalogs.

## [0.2.26] - 2026-12-03

### Changed

- Let multitask-coordinator durable sub-tasks coordinate as bounded sub-roots: each brief fixes the session's role as a leaf or a sub-root, and a sub-root, appointed only when its piece clears the subplanner bar, runs the same scheduling loop inside its own branch and granted decision domains with its own shared memory, reports shared decision gaps instead of settling them, and starts no sessions the user did not ask for.
- Add role misassignment and sub-root overreach checks to the multitask-coordinator scheduler audit, and sync README and English/Chinese website catalog copy.

## [0.2.25] - 2026-12-02

### Changed

- thermobot absorbs the review side of reduce-reinvention: reuse lenses (incumbent search, duplicate classification, divergence test, remedies) and the reinvention audit script with a diff-focused --focus mode.
- plan-mode searches the repository, standard library, and declared dependencies before a todo builds something new, and records the reuse decision.
- Removed the reduce-reinvention skill.

## [0.2.24] - 2026-12-02

### Changed

- Fold hack-review and receiving-hack-review into thermobot: shortcut lenses for impossible-state fallbacks, masked root causes, parallel abstractions, hardcoded special cases, boundary bypasses, hidden temporal coupling, and write-then-fix-up flows, bounded intentional exceptions, and owner-verified repairs that give every finding a disposition.
- Fold regression-review and receiving-regression-review into bugbot: a visible-behavior ledger with intentional-change rows and scoped behavior-graph evidence, directory-based reports, a repair delta mode that re-scans only what a repair changed, and repairs that verify current inputs, guards, outputs, and product intent before restoring older behavior.
- Remove code-review, receiving-code-review, hack-review, receiving-hack-review, regression-review, and receiving-regression-review; thermobot and bugbot still accept legacy hack-review and regression-review reports.
- Add durable sub-task sessions to multitask-coordinator: per-node local, subagent, or session execution, self-contained briefs that carry frozen decisions, isolated branches on a base that contains their inputs, and user-held merge gates.
- Back plan-mode plans with a validated plan directory that grows research, design, decision, and task-shard companions on demand, with plan_artifact.py add, status, and directory-wide check commands.
- Synchronize README and English/Chinese website catalog guidance with the consolidated review skills, multitask-coordinator, and plan-mode.

## [0.2.23] - 2026-11-20

### Changed

- Harden bugbot detection with corroborated diff-comment and baseline-equivalence checks, test-mirage auditing, one-hop out-of-diff observer and rollback sweeps, cross-repo helper path/warning propagation, and non-weakening repair guardrails against outdated synthetic tests.
- Expand bugbot invariant lenses with passive-observer pause-vs-abandon and two-phase skeleton parity, bounded single-flight and handshake promise deadlines, conflated guard and return-union parity checks, and speculative or multi-phase persistence vs. rollback invalidation symmetry.
- Harden thermobot review and fix workflows with baseline-verified already-over-350 waivers and pre-existing checks, explicit narrow-scope unreviewed-commit notices, one-hop passive-observer sweeps, cross-repo helper warning propagation, and test-mirage and invariant-preservation guardrails.

## [0.2.22] - 2026-11-20

### Changed

- Harden thermobot review scope, snapshots, and sweep gates with branch-base resolution, unreviewed-commit and unstaged-change notices, review snapshot identity and drift checks, upfront subsystem partitioning, grep-hit exhaustion, diff-boundary anchoring, simplification invariant guardrails, and an exact >= 350-line maintained-source threshold.
- Enable implicit invocation for follow-up thermobot report repairs while keeping fresh reviews explicit-only, add maintenance-task and delegated-authorization guards, allow Blocker/Major cross-boundary carry-forward without wrong-layer workarounds, and require honest direct test-coverage reporting (including 0%) plus bounded fresh-context delta re-scan recommendations for untested stateful or concurrency refactors.
- Harden scripts/check_report.py against backtick hijacking, cross-column matching, fenced blocks, pipe overflow, placeholder leaks, and Must-review now edge cases, backed by 33 regression tests.
- Synchronize README and English/Chinese website catalog guidance with the updated thermobot workflow.

## [0.2.21] - 2026-11-20

### Changed

- Harden bugbot detection with size-independent repo-wide caller/writer sweeps and grep-hit exhaustion for shared controllers and mutable state.
- Add exact-branch verification guardrails, concurrency-relaxation and state-backfill parity lenses, an async continuation context-capture lens, and cross-boundary contract discovery.
- Require honest direct test-coverage reporting and bounded delta re-scan recommendations for untested concurrency or async state-machine repairs in bugbot fix summaries.

## [0.2.20] - 2026-11-19

### Changed

- Add youtube-analysis skill combining vidIQ MCP and YouTube Data API v3 for channel/video analysis and creator sourcing with dependency, quota, and credit gates.
- Extend bugbot with commit-range diff mode, unreviewed-commit notices in uncommitted/staged scans, invariant candidate lenses, universal exclusion for shared mutable state, and large-diff behavior-group sweeps.
- Synchronize README and English/Chinese website catalog guidance for youtube-analysis and bugbot.

## [0.2.19] - 2026-11-17

### Changed

- Strengthen Bugbot detection with review snapshot fingerprints, affected behavior traces, concrete exclusion evidence, and explicit coverage gaps.
- Remove delegate-to-cursor-sdk and its README install guidance and website catalog entry from the collection.
- Require multitask-coordinator to include existing capabilities in root acceptance and verify coexistence and handoffs before accepting integrated changes.
- Synchronize README and English/Chinese website guidance with the updated skill workflows.

## [0.2.18] - 2026-11-10

### Changed

- Replace thermo-review and receiving-thermo-review with thermobot, combining structural review and authorized report-scoped repairs in one explicitly invoked skill.
- Write scalable review report directories with a README findings index, individual finding files, coverage and file-inventory ledgers, and a consistency checker with regression tests.
- Preserve evidence-backed finding verification and behavior-parity checks during repairs, while supporting reports from the former thermo-review skill.
- Synchronize README, bugbot guidance, and the English/Chinese website catalog with the consolidated thermobot workflow.

## [0.2.17] - 2026-09-22

### Changed

- Let multitask-coordinator workers resolve routine, reversible details inside accepted contracts and existing authorization, without a renewed approval round for already-authorized work.
- Replace the blanket no-intervention rule with defined intervention conditions, and require a reviewed recovery baseline before retrying a failed writer.
- Separate the shared memory container from the owned run root, keep consumed memory versions readable, and close validation once required and risk-matched checks pass.
- Synchronize README and English/Chinese website catalog guidance with the updated coordinator workflow.

## [0.2.16] - 2026-09-22

### Changed

- Document that the managed skill link farm can target any runtime discovery directory, including the Claude Code skills directory.
- Record that one checkout owns a single target, and describe the hub plus root symlink layout that serves several runtimes without per-entry drift.

## [0.2.15] - 2026-09-12

### Changed

- Close debug collection from an ordinary user completion message, without an extra click or Dashboard Stop/Freeze.
- Freeze persisted evidence as incomplete when checkpoint, producer shutdown, or delivery cannot be confirmed, then analyze usable records without another user completion action.
- Synchronize README and English/Chinese website catalog guidance with the updated debug workflow.

## [0.2.14] - 2026-09-08

### Changed

- Honor existing user authorization across planning, review, repair, code slimming, and commit workflows without redundant approval rounds.
- Make review assessment and implementation delegation proportional to scope, and reuse verification only when it still applies to the final code and inputs.
- Extend review report validators and regression tests for coordinator ownership and authorized review-to-repair handoffs.
- Interpret debug reproduction replies from conversation context while retaining runtime evidence checks.
- Synchronize README and English/Chinese website catalog guidance with the updated skill workflows.

## [0.2.13] - 2026-09-03

### Changed

- Required repository agents to run the managed skill-link synchronizer after creating, updating, renaming, or deleting project skills, including changes made without a Git operation.

## [0.2.12] - 2026-09-03

### Changed

- Added `scripts/sync-skill-links.mjs` to expose every skill as a direct `~/.agents/skills/<skill-name>` link for harnesses that do not recurse through collection symlinks.
- Added checkout-independent managed Git hooks that reconcile added, removed, and renamed skills after Git updates while preserving custom hooks and unrelated installs.
- Hardened ownership, migration, rollback, path validation, diagnostics, and uninstall behavior, with 24 regression tests and updated install documentation.

## [0.2.11] - 2026-08-30

### Changed

- Added `artifact-template-soft-focus-color-haze` with separate background-only and subject-led style references, explicit composition locks, and chromatic contrast gates.
- Registered the new skill in the README and localized English/Chinese website catalog.

## [0.2.10] - 2026-08-28

### Changed

- Added `bugbot` for durable introduced-bug detection reports and report-scoped repair follow-up.
- Added `composable-components` for accessible, configurable compound React APIs and private component folder layout guidance.
- Added `github-context7-research` for version-matched Context7 documentation and read-only GitHub evidence.
- Registered all three skills in the README and localized website catalog.

## [0.2.9] - 2026-08-10

### Changed

- Reframed debug around one pre-execution native-breakpoint setup with deferred/unavailable/unsafe debugger strategy and first-pass batch review.
- Removed the bundled browser transport and validate_browser_instrumentation stack in favor of language-neutral project/host logger or runtime-native HTTP adapters posting to a single /ingest endpoint.
- Simplified the collector recording surface around collect/Freeze/Resume/Clear/Stop with detach-flush-reconcile before Freeze and frozen analysis through repair.
- Added debug_import_path.py for slash-delimited file-relative helper resolution and synced README plus website catalog copy.

## [0.2.8] - 2026-07-24

### Changed

- Reframed multitask-coordinator around hierarchical task and decision ownership, recursive subplanners, and owned ephemeral shared memory, with updated scheduler-audit guidance and catalog copy.
- Hardened debug browser capture with a realm-registry-owned transport, conflict-on-active HMR producer leases, all-occurrence event cardinality, and audited run terminalization.
- Added validate_browser_instrumentation.py plus regression tests to require one canonical transport binding and reject direct ingest, keepalive, shadow-sink, and occurrence-filter patterns.
- Tightened coverage-plan contracts around all-occurrences/every-execution cardinality and payload-only cost bounds, and synced README plus website catalog copy for debug and multitask-coordinator.

## [0.2.7-beta2] - 2026-07-21

### Changed

- Decoupled delegate-to-cursor-sdk from the bundled Cursor SDK wrapper onto the independent cursor-delegate CLI, with a leased Python session helper, owned artifact cleanup, and updated catalog/install guidance.
- Carried debug through end-to-end verified repair by default: evolving investigation ledgers, exact ready-file resume across turns, structured Markdown handoffs, and separate verification before cleanup.
- Added debug collector Freeze/Resume recording controls so frozen sessions discard new events while dashboards keep refreshing, plus clearer dashboard event summaries.
- Kept the local debug dashboard open for user-owned reproductions instead of treating those handoffs as headless, and made reproduction ownership changes explicit and run-scoped.
- Strengthened thermo-review boundary diagnosis and synced README plus website catalog copy for debug and delegate-to-cursor-sdk.

## [0.2.7-beta] - 2026-07-13

### Changed

- Bounded code-review lineage to one frozen initial review plus at most one terminal implementation-delta review, with authoritative product-intent evidence and deterministic semantic issue fingerprints.
- Made receiving-code-review reconstruct complete execution chains before disposition, inherit settled decisions across generations, enforce verdict/action compatibility, return distinct adjacent discoveries as provisional residuals, and prohibit automatic review/receiving recursion.
- Added validator regression coverage for lineage, execution-chain, product-intent, and post-review-budget gates.
- Reframed debug around coverage-first validated plans with flow-start plus terminal or observation-checkpoint sentinels, continuous-stream capture continuity, and catalog copy for browser/streaming instrumentation.
- Expanded delegate-to-cursor-sdk with hierarchical workstream scheduling, catalog-resolved Grok defaults, and stronger live-monitoring and packet contracts.
- Marked review and orchestration skills as explicit-only invocation in agents/openai.yaml plus README and website catalog copy.

### Fixed

- Restored deterministic debug dashboard startup for browser-capable local sessions by waiting for the frontend callback, retrying failed opens at most twice, keeping dashboard failure non-blocking, and always surfacing dashboard status and URL before user-owned reproductions.

## [0.2.6] - 2026-07-10

### Changed

- Canonicalized code-review and receiving-code-review report contracts around Report type instead of Schema code-review/v2 and receiving-code-review/v2.
- Renamed receiving-code-review Review Refresh to Post-Implementation Review and updated validators, templates, and catalog copy to match.

## [0.2.5-beta] - 2026-07-10

### Changed

- Deepened code-review into an orchestrated workflow with a read-only assessment subagent, optional specialist reviewers, code-review/v2 reports, and validate_review_report.py.
- Expanded receiving-code-review with re-review assessment, formal challenges, coding-subagent fixes, receiving-code-review/v2 disposition reports, and validate_disposition_report.py.
- Reworked debug for one-shot high-coverage probing with debug_session.py and summarize_debug_log.py, incremental root-cause ledgers, and removal of the bundled mcp_server package.
- Reframed multitask-coordinator around delegation-first scheduling that maximizes useful non-overlapping parallelism, and added scheduler-audit.md.
- Documented mr configurable detached conflict worktree placement and IDE worktree detection.
- Added thermo-review and receiving-thermo-review skills to the public catalog.
- Replaced delegate-to-cursor-composer with delegate-to-cursor-sdk for Cursor SDK delegation packets.

## [0.2.3] - 2026-06-04

### Changed

- Added the find-local-skill workflow for selecting applicable local skills before analysis.
- Added a local skill scanner for Codex, project, user, Claude, and plugin-cache skill roots.
- Registered find-local-skill in the README and website catalog.

## [0.2.2] - 2026-06-04

### Changed

- Reframed mr skill and catalog copy to keep the Git MR/PR CLI positioning while treating JUNERDD/mr as the underlying implementation repository.
- Removed hard-coded local mr checkout paths from mr skill maintenance guidance.
- Replaced fixed Signal labels on website skill detail lists with numeric markers.

## [0.2.1] - 2026-06-04

### Changed

- Added the mr skill for generic Git merge-request and pull-request workflows.
- Registered mr in the README and website catalog.
- Added automatic update-notice guidance for mr workflows.
- Added isolation guidance to multitask-coordinator.
- Clarified debug instrumentation budgets as guidance.

## [0.2.0] - 2026-05-31

### Changed

- Added plan-mode and reduce-reinvention skills to the collection.
- Expanded plan-mode with editable Markdown planning workflow guidance.
- Refined git-commit commit drafting rules.
- Added scoped behavior-graph guidance to regression-review and receiving-regression-review.
- Fixed debug collector dashboard detail scrolling for large payloads.

## [0.1.9] - 2026-05-19

### Changed

- Restored the collection behavior and public catalog to the `v0.1.6` state after the `v0.1.7` and `v0.1.8` releases performed poorly.
- Reverted the React wide API review skill additions and the AST-first exhaustive-code-slimmer updates from those releases.

## [0.1.6] - 2026-05-19

### Changed

- Updated the debug skill and bundled local log collector to distinguish dashboard auto-open from frontend page load.
- Added POST /api/dashboard-opened and POST /api/dashboard-open-failed plus MCP record_dashboard_open_failure for pre-reproduction fallback opens.

## [0.1.5] - 2026-05-15

### Changed

- Refined the multitask-coordinator skill around complex subagent work, shared contract ownership, atomic migrations, and evidence-backed synthesis.
- Updated the root README and website skill catalog to match the revised multitask-coordinator positioning.

## [0.1.4] - 2026-05-15

### Added

- Added the `exhaustive-code-slimmer` skill for approval-gated, behavior-preserving code reduction with DX-aware architecture checks.

### Changed

- Updated the root README and website skill catalog to include `exhaustive-code-slimmer`.

## [0.1.3] - 2026-05-14

### Added

- Added the `multitask-coordinator` skill for coordinating complex multi-step agent work, worker ownership boundaries, synthesis, and verification.
- Added root `AGENTS.md` repository instructions requiring README and website sync checks when project skills change.
- Added a CMS-ready content provider layer to the website while keeping the current in-repo skill catalog as the static provider.

### Changed

- Updated the root README and website skill catalog to include `multitask-coordinator`.
- Refactored website pages and components to consume skill content through provider APIs instead of importing the static catalog directly.

## [0.1.2] - 2026-05-13

### Changed

- Updated the `debug` workflow so root-cause documents are kept during active investigation and intermediate log clears, then deleted during final successful cleanup unless evidence retention is requested.
- Extended the debug MCP server `stop_debug_session` tool with an optional root-cause document path for final cleanup.
- Synchronized the website collection version and debug skill copy for the new cleanup behavior.

## [0.1.1] - 2026-05-07

### Fixed

- Fixed the `debug` local log collector dashboard auto-open path to prefer platform launchers before falling back to Python's `webbrowser` helper.
- Added coverage for dashboard launcher selection, platform opener failure reporting, and fallback behavior.

## [0.1.0] - 2026-05-06

Initial public collection release.

### Added

- Published the repository-level `VERSION` file as the source of truth for the collection version.
- Documented the collection versioning model in `README.md`.
- Included the current skill collection: `comment-strategist`, `debug`, `git-commit`, `grill-me`, `hack-review`, `receiving-hack-review`, `receiving-regression-review`, `regression-review`, and `split-commits`.
- Included runtime support assets for the `debug` skill, including the local log collector and MCP server package.
- Included review-consumption workflows with explicit Git staging guardrails for receiving review reports.
