# JUNERDD Skills

<p align="center">
  <img src="./docs/images/readme-hero.png" alt="JUNERDD Skills hero" width="960">
</p>

Reusable AI agent skills published from a single repository.

Current collection version: [`0.2.28`](./VERSION). Release notes are tracked in [`CHANGELOG.md`](./CHANGELOG.md) and published through GitHub Releases.

This repository is a skill collection, not a single-skill package. Installable skills live under [`skills/`](./skills/), and each subfolder is meant to be independently installable and expanded over time. The root [`VERSION`](./VERSION) file tracks the published version of the collection as a whole using SemVer; Git tags and GitHub Releases use the `vX.Y.Z` form. Individual tools or subpackages may keep their own runtime versions when needed.

Stable production URL: [https://junerdd-skills.vercel.app](https://junerdd-skills.vercel.app)

## Website (Vercel)

The companion landing page is a Next.js app in [`web/`](./web/).
English is served from unprefixed paths such as `/` and `/skills/<slug>`;
Chinese is served from `/zh-CN` and `/zh-CN/skills/<slug>`.

1. In the [Vercel dashboard](https://vercel.com/new), import this GitHub repository.
2. Under **Configure Project**, set **Root Directory** to **`web`** (critical for this monorepo layout).
3. Add **Environment Variable** on **Production**: **`NEXT_PUBLIC_SITE_URL`** = your production domain (example: `https://skills.example.com`, no trailing slash). This should match the **primary Production domain** configured under **Project → Settings → Domains** so Open Graph, canonical URLs, `sitemap.xml`, and `robots.txt` stay consistent.
4. After the first successful Production deployment, open your GitHub repo **Settings → General** and set **Website** to that same production URL so the repository “About” box links to the live site.

## 🧭 Skills At A Glance

If you are deciding what to install, start here:

- [`comment-strategist`](#comment-strategist) - add high-value code comments without comment noise
- [`exhaustive-code-slimmer`](#exhaustive-code-slimmer) - exhaustively reduce maintained code while preserving behavior
- [`composable-components`](#composable-components) - author compound React APIs with genuinely configurable public parts
- [`find-local-skill`](#find-local-skill) - decompose requests, then find relevant local skills
- [`github-context7-research`](#github-context7-research) - verify library docs against version-matched source and history
- [`git-commit`](#git-commit) - draft a Conventional Commit message from the staged diff
- [`mr`](#mr) - use and maintain the Git MR/PR helper CLI
- [`split-commits`](#split-commits) - split a mixed working tree into focused local commits
- [`multitask-coordinator`](#multitask-coordinator) - coordinate multi-step work across subagents and sub-task sessions with hierarchical task and decision ownership
- [`plan-mode`](#plan-mode) - create directory-backed editable implementation plans within the requested scope
- [`debug`](#debug) - batch broad first-pass breakpoints, then prove, repair, and verify runtime bugs
- [`bugbot`](#bugbot) - persist introduced-bug and user-visible regression reports, then recognize report-repair intent
- [`thermobot`](#thermobot) - write harsh structural and hack-like shortcut reports, then resolve the findings you want fixed
- [`artifact-template-soft-focus-color-haze`](#artifact-template-soft-focus-color-haze) - create restrained abstract color-haze images from mode-specific style references
- [`high-fidelity-prototype`](#high-fidelity-prototype) - build and test interactive prototypes from a brief, design reference, or existing product
- [`product-motion-film`](#product-motion-film) - direct, animate, and review product films with motion and sound drawn from the product
- [`youtube-analysis`](#youtube-analysis) - analyze YouTube channels and videos, or source a creator shortlist from a brief, with vidIQ and the YouTube Data API after dependency and credit checks
- [`codex-astra-delegation`](#codex-astra-delegation) - orchestrate Antigravity subtasks across Carbon or Neon root dispatch, Neon shepherds, Rex-hosted Codex CLI (`full` / `fast` lanes with active concurrency capping and live diff summaries), and tier-pinned review

## 📦 Install

If you want an agent to install this repository for you without copying files, tell it:

```text
Fetch and follow instructions from https://raw.githubusercontent.com/JUNERDD/skills/refs/heads/main/docs/INSTALL.md
```

If the agent already has this repository open locally, it can read [`./docs/INSTALL.md`](./docs/INSTALL.md) directly instead of fetching the raw GitHub URL.

The CLI examples below intentionally use the latest `skills` tool version to avoid mismatches with older local installs.

List the skills currently published from this repository:

```bash
npx skills@latest add JUNERDD/skills --list
```

Install a specific skill:

```bash
npx skills@latest add JUNERDD/skills --skill <skill-name>
```

Install globally for Codex:

```bash
npx skills@latest add JUNERDD/skills --skill <skill-name> -g -a codex -y
```

Examples:

```bash
npx skills@latest add JUNERDD/skills --skill debug
npx skills@latest add JUNERDD/skills --skill git-commit
npx skills@latest add JUNERDD/skills --skill mr
npx skills@latest add JUNERDD/skills --skill split-commits
npx skills@latest add JUNERDD/skills --skill multitask-coordinator
npx skills@latest add JUNERDD/skills --skill plan-mode
npx skills@latest add JUNERDD/skills --skill comment-strategist
npx skills@latest add JUNERDD/skills --skill exhaustive-code-slimmer
npx skills@latest add JUNERDD/skills --skill composable-components
npx skills@latest add JUNERDD/skills --skill find-local-skill
npx skills@latest add JUNERDD/skills --skill github-context7-research
npx skills@latest add JUNERDD/skills --skill bugbot
npx skills@latest add JUNERDD/skills --skill thermobot
npx skills@latest add JUNERDD/skills --skill artifact-template-soft-focus-color-haze
npx skills@latest add JUNERDD/skills --skill high-fidelity-prototype
npx skills@latest add JUNERDD/skills --skill product-motion-film
npx skills@latest add JUNERDD/skills --skill youtube-analysis
npx skills@latest add JUNERDD/skills --skill codex-astra-delegation
```

For a live checkout that also works with runtimes which only inspect
`~/.agents/skills/*/SKILL.md`, install the managed flat link farm:

```bash
node scripts/sync-skill-links.mjs install
node scripts/sync-skill-links.mjs doctor
```

This creates one top-level symlink per skill. Existing skill contents update
through the links immediately, while managed Git hooks and a pinned synchronizer
stored outside the checkout reconcile skill additions, removals, and renames.
The installer refuses name collisions and only removes links recorded as
belonging to this checkout. Repeat `--target` to serve several runtimes, such as
`~/.agents/skills` and Claude Code's `~/.claude/skills`, from one installation. See
[`docs/INSTALL.md`](./docs/INSTALL.md) for migration, hook integration, manual
sync, and uninstall details.

## 🧱 Repository Model

- The collection version lives in the root [`VERSION`](./VERSION) file.
- Release notes live in [`CHANGELOG.md`](./CHANGELOG.md), and published GitHub releases should use matching `vX.Y.Z` tags.
- Use the release workflow to prepare a collection release. It opens a release PR that updates `VERSION`, the README version line, website version metadata, and `CHANGELOG.md` from one workflow input; merging that PR publishes the matching GitHub Release.
- Each installable skill lives under `skills/<skill-name>/`.
- Each skill owns its own `SKILL.md` plus any optional `agents/`, `references/`, `scripts/`, or `assets/` directories.
- Root-level files describe the repository as a collection. Skill-specific behavior and deep operational details stay inside the relevant skill folder.
- Shared repository assets such as screenshots can live outside `skills/` when they are not part of the installable package itself.

## 🗂️ Current Skills

Use the anchor list above for a quick jump, then read the section that matches your task.

### `comment-strategist`

[`skills/comment-strategist/`](./skills/comment-strategist/) is for documenting existing code without adding low-value comment noise. It focuses on intent, contracts, constraints, field meaning, and control-flow rationale instead of rewriting syntax in prose.

Install:

```bash
npx skills@latest add JUNERDD/skills --skill comment-strategist
```

Best for:

- documenting exported functions, interfaces, classes, and config objects
- replacing outdated or redundant comments with durable explanations
- adding guided comments inside complex logic while preserving the local comment style

Key entry points:

- Workflow and guardrails: [`skills/comment-strategist/SKILL.md`](./skills/comment-strategist/SKILL.md)
- Optional runtime metadata: [`skills/comment-strategist/agents/openai.yaml`](./skills/comment-strategist/agents/openai.yaml)

### `exhaustive-code-slimmer`

[`skills/exhaustive-code-slimmer/`](./skills/exhaustive-code-slimmer/) exhaustively searches for behavior-preserving code reductions through audit scripts, deletion-first candidate search, and an oracle for each candidate combination. Audit-only requests stop at recommendations. Implementation follows already-approved scope; unresolved architecture decisions receive concrete options without blocking independent authorized cleanup. Invocation is explicit-only: a user must invoke `$exhaustive-code-slimmer`; matching prompts do not activate it automatically.

Install:

```bash
npx skills@latest add JUNERDD/skills --skill exhaustive-code-slimmer
```

Best for:

- finding removable files, branches, exports, dependencies, wrappers, and duplicate logic
- running deletion candidates against a build/test/lint/smoke oracle before accepting changes
- identifying architecture problems that block safe code reduction and presenting DX-oriented options before refactoring

Key entry points:

- Workflow and guardrails: [`skills/exhaustive-code-slimmer/SKILL.md`](./skills/exhaustive-code-slimmer/SKILL.md)
- Code-slim audit script: [`skills/exhaustive-code-slimmer/scripts/code_slim_audit.py`](./skills/exhaustive-code-slimmer/scripts/code_slim_audit.py)
- Exhaustive shrink script: [`skills/exhaustive-code-slimmer/scripts/exhaustive_shrink.py`](./skills/exhaustive-code-slimmer/scripts/exhaustive_shrink.py)
- Optional runtime metadata: [`skills/exhaustive-code-slimmer/agents/openai.yaml`](./skills/exhaustive-code-slimmer/agents/openai.yaml)

### `composable-components`

[`skills/composable-components/`](./skills/composable-components/) authors and refactors accessible primitive and product compound React components. It treats API quality independently of caller count: exported parts must be reachable or explicitly replaceable, host-rendering parts must preserve native props, refs, styles, and events, and data-owning lists must expose a real item-rendering boundary instead of hiding fixed defaults behind a namespace. The skill is self-contained and also defines the repository's private underscore folder layout for component internals.

Install:

```bash
npx skills@latest add JUNERDD/skills --skill composable-components
```

Best for:

- designing or refactoring Radix-style compound primitives and product composers
- making triggers, content regions, collection items, and empty states genuinely configurable
- separating controlled state, provider adapters, data iteration, and visual composition
- replacing brittle `child.type` discovery and fixed nested renderers with explicit contracts
- organizing component-local `_components`, `_types`, `_hooks`, `_helpers`, and related private folders

Key entry points:

- Workflow and completion gates: [`skills/composable-components/SKILL.md`](./skills/composable-components/SKILL.md)
- Composition and public-part contract: [`skills/composable-components/house-rules.md`](./skills/composable-components/house-rules.md)
- Private folder taxonomy: [`skills/composable-components/folder-layout.md`](./skills/composable-components/folder-layout.md)

### `find-local-skill`

[`skills/find-local-skill/`](./skills/find-local-skill/) helps agents decompose a request into deliverables, workflow phases, tools, domains, and implicit prerequisites before inspecting available local skills, selecting the ones that match, and applying those workflows before normal analysis. It includes a local scanner for plain project `skills/` folders, Cursor, Claude Code, OpenCode, Codex, shared Agent Skills roots, and plugin skill caches.

Install:

```bash
npx skills@latest add JUNERDD/skills --skill find-local-skill
```

Best for:

- finding relevant local skills before planning or implementation
- routing ambiguous or multi-phase requests through explicit skill selection
- surfacing implicit prerequisite skills before deeper requirement analysis
- auditing available skill coverage across plain project `skills/`, Cursor, Claude Code, OpenCode, Codex, and shared Agent Skills roots
- distinguishing plugin skills with names such as `product-design:index`

Key entry points:

- Workflow and guardrails: [`skills/find-local-skill/SKILL.md`](./skills/find-local-skill/SKILL.md)
- Local skill scanner: [`skills/find-local-skill/scripts/list_agent_skills.py`](./skills/find-local-skill/scripts/list_agent_skills.py)
- Optional runtime metadata: [`skills/find-local-skill/agents/openai.yaml`](./skills/find-local-skill/agents/openai.yaml)

### `github-context7-research`

[`skills/github-context7-research/`](./skills/github-context7-research/) reconciles current or version-specific public library documentation from Context7 with read-only GitHub evidence from source, types, tests, examples, releases, issues, pull requests, and commits. It first identifies the package and pinned version, maps both evidence sources to the same release, then distinguishes supported public usage from implementation details and historical context. Normal implicit invocation is enabled, so matching third-party library questions can activate it without an explicit `$github-context7-research` mention.

Install:

```bash
npx skills@latest add JUNERDD/skills --skill github-context7-research
```

Best for:

- implementing against a current or pinned version of an external library, SDK, or framework
- diagnosing runtime behavior that public documentation does not fully explain
- checking API changes, regressions, bug workarounds, and release history
- verifying recommendations against public docs, exact-ref source, and focused tests

Key entry points:

- Evidence workflow and guardrails: [`skills/github-context7-research/SKILL.md`](./skills/github-context7-research/SKILL.md)
- MCP dependencies and automatic invocation policy: [`skills/github-context7-research/agents/openai.yaml`](./skills/github-context7-research/agents/openai.yaml)

### `git-commit`

[`skills/git-commit/`](./skills/git-commit/) drafts a Conventional Commit message from the staged diff only. It is intentionally narrow: it reads what is already staged, proposes one accurate message, and does not mutate Git state.

Install:

```bash
npx skills@latest add JUNERDD/skills --skill git-commit
```

Best for:

- generating a clean commit subject from the current index
- checking whether a staged batch is too mixed for one honest commit message
- keeping commit wording grounded in staged files instead of unstaged work

Key entry points:

- Workflow and guardrails: [`skills/git-commit/SKILL.md`](./skills/git-commit/SKILL.md)
- Optional runtime metadata: [`skills/git-commit/agents/openai.yaml`](./skills/git-commit/agents/openai.yaml)

### `mr`

[`skills/mr/`](./skills/mr/) supports the `mr` Node CLI for generic Git MR/PR workflows. It covers target aliases, MR branch strategies, default detached mode, request providers or custom request commands, configuration, conflict resume with configurable detached worktree placement and dependency setup, install/update/uninstall behavior, automatic update notices, and maintenance of the TypeScript CLI implementation behind the tool.

Install:

```bash
npx skills@latest add JUNERDD/skills --skill mr
```

Best for:

- creating or previewing Git merge requests or pull requests with `mr`, `mrm`, `mrt`, or `mrp`
- checking for a missing local `mr` install and installing it after user confirmation
- choosing between `merge`, `rebase`, `merge-target`, `pr`, and default detached-mode flows
- configuring CNB/GitHub/GitLab providers or a custom `mr.requestCommand`
- understanding non-blocking update notices and the environment variables that disable them
- handling stopped merge/rebase states by preserving CLI-owned resume paths, configuring detached conflict worktree placement and IDE worktree detection, and hydrating worktree dependencies
- maintaining the TypeScript/Pastel/Ink/Zod implementation behind the CLI

Key entry points:

- Workflow and guardrails: [`skills/mr/SKILL.md`](./skills/mr/SKILL.md)
- CLI reference: [`skills/mr/references/mr-cli-reference.md`](./skills/mr/references/mr-cli-reference.md)
- Optional runtime metadata: [`skills/mr/agents/openai.yaml`](./skills/mr/agents/openai.yaml)

### `split-commits`

[`skills/split-commits/`](./skills/split-commits/) helps break a mixed working tree into a sequence of focused local commits. It stages one logical batch at a time and asks `$git-commit` for a message. It honors user authorization for individual batches or the whole sequence, requesting confirmation for a prepared batch only when needed. A requested per-batch confirmation remains binding; the workflow does not push.

Install:

```bash
npx skills@latest add JUNERDD/skills --skill split-commits
```

Best for:

- separating unrelated concerns in the same working tree
- isolating refactors from behavior changes
- building a short series of reviewable local commits without pushing

Key entry points:

- Workflow and guardrails: [`skills/split-commits/SKILL.md`](./skills/split-commits/SKILL.md)
- Optional runtime metadata: [`skills/split-commits/agents/openai.yaml`](./skills/split-commits/agents/openai.yaml)

### `multitask-coordinator`

[`skills/multitask-coordinator/`](./skills/multitask-coordinator/) coordinates non-trivial multi-step work with hierarchical, dependency-aware scheduling across subagents and durable sub-task sessions. The root parent builds a task and decision graph, assigns one owner per decision domain and write boundary, runs each node locally, as a subagent, or as a durable sub-task, delegates exclusive subtrees to subplanners when justified, materializes owned ephemeral shared memory when hierarchy or context handoffs require it, dispatches ready work event by event, routes conflicts, and integrates evidence into a verified result. Before freezing implementation contracts, it maps affected existing capabilities and their interaction with the addition into root acceptance. Integration checks meaningful coexistence and handoff scenarios, keeping visual, local-interaction, and end-to-end evidence distinct. Invocation is explicit-only: a user invokes `$multitask-coordinator`, or a durable sub-task brief names it to appoint a bounded sub-root; matching prompts do not activate it automatically.

Workers resolve routine, reversible details within accepted contracts and existing authorization. Shared memory separates the shared container from the owned run directory and keeps consumed versions readable. Before retrying a failed writer, the parent reviews partial changes and supplies a recovery baseline. Validation finishes after required and risk-matched checks pass, unless new changes, failures, or unresolved concerns justify more.

Durable sub-tasks are separate sessions for user-requested work that has its own deliverable and may outlive the run. The coordinator checks the premise, writes a self-contained brief that carries frozen decisions, boundaries, done criteria, and the report format, and picks an isolated workspace on a base that contains the work it builds on. Each brief fixes the sub-task's role: a leaf executes its piece itself, while a bounded sub-root, appointed only when its piece is independently decomposable, coordinates that piece with the same skill inside its own branch and granted decision domains, keeps its own shared memory, and reports decision gaps back instead of settling them. The coordinator treats the returned report as a claim and merges or archives the session only on the user's go-ahead. A request to hand one piece off to its own session runs as a one-node graph without subplanner or shared-memory machinery.

Install:

```bash
npx skills@latest add JUNERDD/skills --skill multitask-coordinator
```

Best for:

- coordinating parallel and dependent work through an explicit task and decision graph
- delegating independently decomposable decision domains to bounded recursive subplanners
- handing self-contained work off to durable sub-task sessions with complete briefs, leaf or bounded sub-root roles, isolated branches, and user-held merge gates
- sharing accepted decisions and handoffs through owned, single-writer ephemeral documents when needed
- preventing decision split-brain, stale contracts, and overlapping writes in large or dirty repositories
- preserving healthy workers while accepted results unlock dependent work, with defined intervention conditions for failures, conflicts, or superseding instructions
- auditing hierarchical orchestration for ownership drift, uncontrolled recursion, contention, or verification gaps

Key entry points:

- Workflow and guardrails: [`skills/multitask-coordinator/SKILL.md`](./skills/multitask-coordinator/SKILL.md)
- Ephemeral shared memory: [`skills/multitask-coordinator/references/ephemeral-shared-memory.md`](./skills/multitask-coordinator/references/ephemeral-shared-memory.md)
- Durable sub-tasks: [`skills/multitask-coordinator/references/durable-subtasks.md`](./skills/multitask-coordinator/references/durable-subtasks.md)
- Scheduler audit: [`skills/multitask-coordinator/references/scheduler-audit.md`](./skills/multitask-coordinator/references/scheduler-audit.md)
- Optional runtime metadata: [`skills/multitask-coordinator/agents/openai.yaml`](./skills/multitask-coordinator/agents/openai.yaml)

### `plan-mode`

[`skills/plan-mode/`](./skills/plan-mode/) creates and validates a directory-backed editable Markdown implementation plan (`docs/plans/<YYYY-MM-DD>-<slug>/plan.md`) when an inspectable planning deliverable or architecture/tradeoff synthesis is requested. Every plan starts compact with `plan.md` alone and scales progressively on demand into modular companion files (`research.md`, `design.md`, `decisions.md`, `tasks/<shard>.md`, and colocated or archived `$grill-me` outcomes under `grill-me/`). Before a todo introduces a new helper, module, service, template, workflow, or dependency, research searches for what already provides it and records the reuse decision (adopt, adapt, extend, or build with a reason), moving material build-versus-reuse tradeoffs into `decisions.md`. Planning-only requests stop before implementation; plan-and-build requests continue within existing authorization. Complexity or multiple files alone do not introduce an approval gate.

Install:

```bash
npx skills@latest add JUNERDD/skills --skill plan-mode
```

Best for:

- preparing a requested directory-backed implementation plan for broad or multi-file work
- checking for existing code, dependencies, and external options before a plan commits to building something new
- keeping `plan.md` concise for approval while offloading deep traces (`research.md`), contracts/diagrams (`design.md`), and tradeoffs (`decisions.md`) on demand
- splitting multi-phase or parallel work into executable shard specs (`tasks/<shard>.md`) with directory-wide link, placeholder, and orphan checks
- colocating `$grill-me` sessions inside `<plan-dir>/grill-me/` or archiving external outcomes into the plan workspace
- building all or selected todos/shards within existing authorization, or handing off a planning-only result

Key entry points:

- Workflow and guardrails: [`skills/plan-mode/SKILL.md`](./skills/plan-mode/SKILL.md)
- Plan directory CLI helper: [`skills/plan-mode/scripts/plan_artifact.py`](./skills/plan-mode/scripts/plan_artifact.py)
- Plan helper regression tests: [`skills/plan-mode/scripts/test_plan_artifact.py`](./skills/plan-mode/scripts/test_plan_artifact.py)
- Directory layout reference: [`skills/plan-mode/references/directory-layout.md`](./skills/plan-mode/references/directory-layout.md)
- Architecture reference: [`skills/plan-mode/references/architecture.md`](./skills/plan-mode/references/architecture.md)
- Optional runtime metadata: [`skills/plan-mode/agents/openai.yaml`](./skills/plan-mode/agents/openai.yaml)

### `debug`

[`skills/debug/`](./skills/debug/) provides coverage-first, end-to-end runtime debugging and repair for application bugs, regressions, flaky or expensive reproductions, long-lived real-time streams, and unclear failures. It builds a code-grounded causal map, validates one machine-readable plan for hypotheses, native-debugger strategy, breakpoint batching, and structured probes, then installs every safe nonredundant first-pass breakpoint in one setup phase instead of advancing through a token one- or two-breakpoint set. When pausing is unsafe or unavailable, it retains the full candidate batch as explicitly reasoned deferred breakpoints and uses validated non-pausing probes without weakening evidence coverage. The workflow maximizes discriminating evidence from the first failing reproduction or bounded observation window, proves the origin-to-symptom chain, repairs the causal mechanism, verifies the original failure contract in a separate run, and cleans up temporary instrumentation. Requests to debug, troubleshoot, fix, repair, or resolve follow this full loop unless the user explicitly asks for diagnosis-only work. Each runtime run uses a user handoff by default. A pre-run assignment of the runtime investigation may select an autonomous agent chain, but asking the agent to investigate after a completed user run resumes evidence analysis without relabeling that run or transferring future reproduction ownership; a future run changes owner only through explicit run-scoped delegation. User handoffs use normal product actions followed by an ordinary completion message; no fixed phrase or separate manual end-of-capture action is required. That message immediately starts agent-owned collection shutdown and freezing in the same run. If a runtime checkpoint, producer shutdown, or delivery cannot be confirmed, the agent records incomplete capture and analyzes the usable persisted evidence without treating missing events as proof of absence. Recording stays frozen throughout analysis and repair and resumes only after the next run is prepared. Lifecycle scope is explicit: one investigation and ledger may contain one or more collector sessions, and each collector session may contain multiple run IDs. Across user replies, evidence analysis, context compaction, repair, and new runs, the agent resumes the ledger's exact active ready file and reuses every healthy collector and dashboard instead of creating another port or UI. Browser-capable local sessions automatically attempt to open and confirm the bundled dashboard with bounded fallback attempts only when first established; user-owned reproduction never disables that default, and only a verified no-local-GUI host opts out. The skill does not inject a bundled language-specific logging client: it prefers an existing project or host logger, otherwise the target runtime's native HTTP support, with collector-free direct NDJSON append as a locked single-writer fallback. Every accepted probe occurrence remains one independent persisted event; the single `/ingest` endpoint may carry one event or an exact multi-event envelope without changing event count.

Install:

```bash
npx skills@latest add JUNERDD/skills --skill debug
```

Key entry points:

- Workflow and guardrails: [`skills/debug/SKILL.md`](./skills/debug/SKILL.md)
- Coverage-first planning: [`skills/debug/references/coverage-first-debugging.md`](./skills/debug/references/coverage-first-debugging.md)
- Operator reference: [`skills/debug/references/runtime-debugging.md`](./skills/debug/references/runtime-debugging.md)
- Browser and streaming instrumentation: [`skills/debug/references/browser-debugging.md`](./skills/debug/references/browser-debugging.md)
- Root-cause report rules: [`skills/debug/references/root-cause-document.md`](./skills/debug/references/root-cause-document.md)
- Coverage-plan validator: [`skills/debug/scripts/debug_plan.py`](./skills/debug/scripts/debug_plan.py)
- File-relative debug helper resolver: [`skills/debug/scripts/debug_import_path.py`](./skills/debug/scripts/debug_import_path.py)
- Session helper for start, exact-ready-file resume, status, and cleanup: [`skills/debug/scripts/debug_session.py`](./skills/debug/scripts/debug_session.py)
- Log summarizer: [`skills/debug/scripts/summarize_debug_log.py`](./skills/debug/scripts/summarize_debug_log.py)
- Local NDJSON collector: [`skills/debug/scripts/local_log_collector/`](./skills/debug/scripts/local_log_collector/)
- Lifecycle regression tests: [`skills/debug/scripts/test_debug_tools.py`](./skills/debug/scripts/test_debug_tools.py)
- Coverage-plan regression tests: [`skills/debug/scripts/test_debug_plan.py`](./skills/debug/scripts/test_debug_plan.py)
- Dashboard summary regression tests: [`skills/debug/scripts/test_dashboard_utils.mjs`](./skills/debug/scripts/test_dashboard_utils.mjs)
- Optional runtime metadata: [`skills/debug/agents/openai.yaml`](./skills/debug/agents/openai.yaml)

### `debug` Skill Snapshot

The `debug` skill is designed to prevent speculative fixes by forcing a prove-it loop:

1. Resolve scope without redundant approval: debug/fix requests run through repair and verification, while explicitly diagnosis-only requests stop before behavior changes. Default each run to a user handoff; before the first run, an explicit agent assignment may cover the remaining autonomous chain, while later ownership changes require explicit delegation of the applicable future run.
2. Define the failure contract and terminal or long-lived observation condition, inspect the execution path, and build a causal-boundary map.
3. Enumerate code-grounded material hypotheses and map both confirming and rejecting evidence to shared probes.
4. Validate one coverage-plan file with a strict attached/unavailable/unsafe debugger strategy, initial and deferred breakpoint entries, a first-pass breakpoint-batch review gate, a flow-start plus configured terminal or observation-checkpoint sentinel, a fixed `all-occurrences` / `every-execution` cardinality contract, and structured payload-only bounds for every probe.
5. When a native debugger is attached and pausing is safe, install every safe nonredundant initial breakpoint before the first `run` or `continue`; issue single-location debugger calls back-to-back, and after a pause add the entire newly justified causal-interval batch before resuming. Use non-pausing probes when pause perturbation is unsafe.
6. Resume the current investigation's exact ready file before any start attempt. Reuse a healthy collector and existing dashboard across turns and run IDs without scanning the workspace or reopening UI; start a collector only when none is recorded, the recorded session is missing or unreachable, or the user or host explicitly requires isolation or replacement. Newly established browser-capable local sessions automatically attempt to open and confirm the dashboard; only a verified host without a usable local graphical browser opts out.
7. Create shared debug helpers only when justified, resolve every temporary cross-file reference from its actual importer with the target project's module system, optionally use `debug_import_path.py` for slash-delimited file-relative systems, and pass native resolution plus compile, payload-cost, privacy, correlation, adapter, cardinality, and collector gates; every accepted probe occurrence must remain a distinct persisted record. After frozen analysis finishes and before the next pass, remove superseded debug logging and breakpoints, clear stale collector evidence while still frozen, run `debug_session.py resume-recording`, require live status, and copy the refreshed status/URL line before every user-owned reproduction.
8. Collect one terminal run or bounded observation window. A contextually clear user completion message immediately starts agent-owned shutdown: use available controls to detach producers and finish logging, freeze the collector, then reconcile persistence and classify hypotheses. If a checkpoint, shutdown, or delivery cannot be confirmed, analyze the saved records as incomplete capture without another user completion action. Request a further run only for an identified causal or verification gap.
9. Prove origin, propagation, and symptom or add only probes for the smallest unresolved interval; keep one evolving ledger through every material transition.
10. For diagnosis-only work, preserve evidence and remove temporary probes, debug logs, and breakpoints before reporting; otherwise treat the root-cause result as intermediate, repair the causal mechanism immediately, verify separately, then remove temporary instrumentation and clear or stop owned logging artifacts.

This keeps the skill focused on evidence while carrying normal debug requests through a verified repair instead of stopping at a diagnosis.

### `debug` Architecture

```mermaid
flowchart LR
  User["Developer / Operator"] --> Agent["Agent Runtime"]
  Agent --> Skill["debug/SKILL.md<br/>workflow + guardrails"]
  Agent --> Plan["Coverage plan<br/>boundaries + hypotheses + debugger strategy + probes"]
  Plan --> Validator["debug_plan.py"]
  Plan --> Breakpoints["Native debugger<br/>broad initial breakpoint batch"]
  Plan --> Logs["Temporary instrumentation"]
  Agent --> App["Target app under debug"]
  Breakpoints --> App
  Logs --> Collector["Local NDJSON collector<br/>same-origin dashboard + APIs"]
  App --> Logs
  Collector --> File["Session log file"]
  Collector --> UI["Live dashboard"]
  File --> Summary["summarize_debug_log.py<br/>expected probes + correlation hierarchy"]
  Summary --> Agent
  UI --> Agent
  Agent --> Repair["Root-cause repair + post-repair verification"]
```

### `debug` Highlights

- Evidence-first debugging instead of inspection-only reasoning
- One coverage-first workflow whose breadth scales with reproduction cost and observer risk
- One pre-execution native-breakpoint setup phase that installs every safe nonredundant first-pass location, with explicit deferred activation and non-pausing fallback when debugger suspension is unsafe
- One closed-schema, machine-validated coverage plan shared by location sync and expected-probe analysis, plus mandatory semantic contradiction review so descriptive prose cannot become a second occurrence policy
- High-information instrumentation with payload-only cost controls, all-occurrence event cardinality, and explicit cleanup after diagnosis-only completion or repair verification
- Parent-flow, operation, request, child-correlation, and run-aware log analysis
- One evolving root-cause ledger across evidence collection, repair, verification, and cleanup
- Local collector bootstrap when the host does not already provide logging
- Ledger-first exact-ready-file session resume across user replies, analysis, context compaction, repair, and fresh run IDs, without duplicate ports or dashboard tabs
- Automatic local dashboard startup, bounded confirmation recovery, and a deterministic `dashboard-status` line in every user-owned reproduction handoff
- Agent-owned collection shutdown from an ordinary user completion message, without an extra click or manual Stop/Freeze; reconcile a complete capture when possible, otherwise freeze the persisted evidence as explicitly incomplete and analyze its usable records
- One mutually exclusive Freeze/Resume control backed by a collector-global recording gate: keep `FROZEN` through analysis and repair, and Resume only for a prepared next pass
- Scannable Markdown handoffs for user-owned reproduction, evidence analysis, and repair verification, with blank-line-separated headings and lists
- Readable dashboard summaries that prefer optional human messages and fall back to structured event names or probe IDs without rewriting raw evidence
- Language-neutral event delivery that reuses a project or host logger first, falls back to the target runtime's native HTTP client, and never requires a bundled JavaScript transport
- Language-neutral helper placement with per-importer native resolution; an optional path utility covers slash-delimited file-relative references without pretending to model package, namespace, or alias semantics
- A deliberately small collector recording surface—collect, Freeze, Resume, Clear, and Stop—while preserving dashboard auto-open, live filtering and detail views, IDE source opening, location sync, and configuration interactions
- Explicit prohibition on app-local proxy routes unless direct browser-to-collector delivery is proven blocked

### `debug` Runtime Support

The current `debug` skill is intentionally portable. The bundled coverage validator, session helper, summarizer, and collector use Python 3; an authoritative host session may provide equivalent evidence operations, but the coverage-plan gate must still be validated. It works with:

- OpenAI Codex and similar local-skill runtimes
- Agent shells that read `~/.agents/skills/<name>/SKILL.md`
- Custom agent frameworks that mount a skill folder and inject `SKILL.md` into context
- Internal toolchains that want the collector, references, or workflow as reusable assets

If your runtime ignores [`skills/debug/agents/openai.yaml`](./skills/debug/agents/openai.yaml), the core logic is still fully available through [`skills/debug/SKILL.md`](./skills/debug/SKILL.md).

### `debug` Dashboard Preview

![Runtime Debug dashboard preview](./docs/images/dashboard-overview.png)

### `debug` Collector

The bundled collector is a zero-dependency Python app built on the standard library. While recording is live, its only write endpoint, `POST /ingest`, accepts either one JSON event or an exact `{"events": [...]}` multi-event envelope; every accepted event is flushed as its own NDJSON line before success is returned. The recording lifecycle is intentionally limited to collect, Freeze, Resume, Clear, and Stop. `Freeze` changes every dashboard to `FROZEN` and rejects new ingest requests without writing them, while the UI continues refreshing and `Clear` and `Stop` remain available. A request spanning a Freeze/Resume transition is also rejected and cannot spill into the next recording window. Clear removes existing evidence without resuming recording. Because the collector owns this state, all tabs, reloads, and later analysis turns that reuse the same collector observe the same gate; `Resume` re-enables future writes globally. An ordinary user completion message tells the agent to close collection immediately; no additional end-of-capture action is required. The agent first uses available controls to detach producers and finish logging, then freezes the collector and reconciles persistence. If a checkpoint, shutdown, or delivery cannot be confirmed, it freezes the records already persisted, labels capture incomplete, and analyzes the usable evidence without treating missing events as proof of absence. Both paths require confirmed frozen state before analysis and keep recording frozen through repair. It preserves required evidence, updates instrumentation, and clears stale logs while frozen, then resumes only after the next pass is fully prepared. The collector performs no envelope identity binding, deduplication, replay, retry, generation tracking, or application lifecycle orchestration; a client must not automatically retry an ambiguous response. The log stream prefers the optional human-readable `message`, then falls back to the required structured `event`, then its `probeId`, so valid compact events remain readable without mutating the NDJSON evidence. On continuation, `debug_session.py resume --ready-file` validates only the exact active ready file recorded in the investigation ledger; it never scans for another session, starts a collector, or opens UI. A successful resume keeps the same endpoint, port, evidence file, dashboard, IDE selection, and location state across fresh run IDs. Browser-capable local startup automatically attempts to open and confirm the dashboard after HTTP readiness, with at most two fallback attempts. Use `--no-open-dashboard` only when the collector host is verified to have no usable local graphical browser; user-owned reproduction and missing agent browser control are not opt-out reasons, and a failed open never blocks evidence collection. Before every deliberate recording pass, the agent refreshes the active session state and runs `debug_session.py resume-recording --ready-file <READY_FILE>` only after analysis and next-run preparation are complete. Before every user-owned reproduction, it verifies that recording is live and shows the dashboard status and current URL without reopening a healthy resumed dashboard.

For any target language—including frontend and browser work—reuse an authoritative project or host logger when possible. Otherwise write the smallest runtime-native adapter that posts either one structured event or an exact `{ "events": [...] }` envelope to `/ingest`; buffering, producer ownership, flushing, and error handling remain project-side responsibilities. The skill ships no client transport and imposes no JavaScript module or registry API on the target. Detach replaceable wrappers, listeners, timers, and subscriptions before hot reload or replacement, never fire and forget ingestion, and classify timeouts or other ambiguous responses as incomplete instead of retrying under an assumed idempotency guarantee. The collector handles CORS and preflight, so the skill should not create temporary Next.js API routes or other app-local proxy layers unless direct browser delivery has been proven blocked in the current host.

Collector endpoints:

- `POST /ingest`
- `GET /health`
- `GET /api/state`
- `GET /api/logs`
- `GET /api/logs/detail`
- `POST /api/clear`
- `POST /api/recording/freeze`
- `POST /api/recording/resume`
- `POST /api/shutdown`

The dashboard keeps its read, filtering, detail, configuration, IDE-open, location-sync, auto-open confirmation, and static-asset endpoints. These support operator interaction but do not expand the collector's recording lifecycle.

Minimal smoke test:

```bash
mkdir -p .debug-logs
python3 skills/debug/scripts/local_log_collector/main.py \
  --log-file "$PWD/.debug-logs/demo.ndjson" \
  --ready-file "$PWD/.debug-logs/demo.json" \
  --session-id "demo-session"
```

### `bugbot`

[`skills/bugbot/`](./skills/bugbot/) uses a two-phase workflow for local branch, commit-range, or uncommitted changes and replaces the former `regression-review` and `receiving-regression-review` skills. Detection records the reviewed HEAD, baseline, and change-set fingerprint (noting any unreviewed branch commits outside uncommitted or staged-only scans), partitions large multi-subsystem diffs into coherent behavior groups with out-of-diff sweeps, applies matching invariant candidate lenses when relevant, and traces affected behavior contracts through relevant callers, state transitions, intermediate outcomes, and failure paths. The sweep records every plausible candidate, uncertain ones included, before a separate finding bar decides what is reported, dismissed with evidence, or left as a named gap. User-visible regressions are bugs too: every touched visible surface (routes, commands, API responses, defaults, loading/error/permission/session behavior, exports, emails, persisted output) gets a ledger row, refactors are checked for source, guard, and output parity, scoped behavior graphs record baseline-versus-after deltas when they clarify a path, and product decisions backed by a source outside the diff are recorded as intentional changes rather than findings. Important dismissed candidates need concrete evidence that prevents the failure—including non-normal exits and all codebase writers for shared or unkeyed mutable state—while material unresolved assumptions remain coverage gaps. Completion requires accounting for both changed areas and affected behaviors. Every distinct verified bug is persisted in a unique report directory: a README entry point with the findings index and gate recommendation, one file per finding, and separate coverage and evidence files. Each finding is rated `high`, `medium`, or `low` by the harm shipping it would do, with the deciding facts stated, and the recommendation follows from those levels. The directory is detection's only write: reviewed code and Git state remain untouched during that phase.

Bugbot recognizes repair intent from the full conversation, including an initial request to review and fix. Once the report is persisted, existing repair authorization carries into the fix phase without another approval round; review-only requests stop at the report. Clear repair intent with no narrower scope covers all unresolved findings in the latest unambiguous report, while semantic references select a subset; legacy `regression-review` reports and explicitly handed-over PR feedback are also accepted. Before restoring older behavior, repair verifies current inputs, guards, outputs, and intended product changes, and it gives every finding, touched intentional change, and open surface a disposition. Each repair also records a pre-repair snapshot of the working tree, without touching the index or refs, so a later `repair delta` review scans only what the repair changed. Repairs use targeted verification and required repository checks without unnecessary repeated testing. Bugbot still avoids staging, committing, pushing, or silently fixing distinct new issues.

Install:

```bash
npx skills@latest add JUNERDD/skills --skill bugbot
```

Best for:

- reviewing current branch changes against an explicit base, merge target, or repository default branch
- reviewing an explicit commit range or staged, unstaged, and untracked local work against `HEAD`
- catching user-visible regressions in journeys, defaults, loading/error/permission/session behavior, and outputs while separating intended product changes
- producing a durable report directory with every introduced production bug, evidence, and detection coverage
- repairing and verifying all or selected findings from contextually recognized report-repair intent

Key entry points:

- Detection, report persistence, and intent routing: [`skills/bugbot/SKILL.md`](./skills/bugbot/SKILL.md)
- Invariant candidate lenses: [`skills/bugbot/references/invariant-lenses.md`](./skills/bugbot/references/invariant-lenses.md)
- User-visible behavior, behavior graphs, and intentional changes: [`skills/bugbot/references/visible-behavior.md`](./skills/bugbot/references/visible-behavior.md)
- Report directory template: [`skills/bugbot/references/report-template.md`](./skills/bugbot/references/report-template.md)
- Report-scoped repair workflow and anti-snowball convergence gate: [`skills/bugbot/references/fix-workflow.md`](./skills/bugbot/references/fix-workflow.md)
- Optional runtime metadata: [`skills/bugbot/agents/openai.yaml`](./skills/bugbot/agents/openai.yaml)

### `thermobot`

[`skills/thermobot/`](./skills/thermobot/) runs a two-phase structural quality gate in one skill and replaces the former `thermo-review`, `receiving-thermo-review`, `hack-review`, and `receiving-hack-review` skills, and takes over the review side of the former `reduce-reinvention` skill. Review resolves the requested scope (including branch-base resolution, review snapshot identity, and explicit notices for unreviewed branch commits or unstaged changes outside narrower scans), sweeps changed areas through a recursive candidate frontier and exhaustive caller/owner checks, recording every plausible candidate before deciding which are findings (and marking any `Not covered` area as `Incomplete`), treats `>= 350` lines in maintained source as a trigger for cohesion, dependency, and ownership diagnosis, applies shortcut lenses (impossible-state fallbacks, masked root causes, parallel abstractions, hardcoded special cases, boundary bypasses, shared-layer pollution where business or feature logic leaks into shared files or common logic, hidden temporal coupling, write-then-fix-up flows) that compare where an invariant or boundary is owned with where the change absorbs or places it, records bounded intentional exceptions separately from findings, checks new helpers and copied blocks for reinvention of what the repository, the standard library, or a declared dependency already provides (classifying the duplicate, testing whether divergence is justified, and choosing between adopt, adapt, extend, extract, or retire, with an optional diff-focused clone scan), and persists every distinct finding in a unique report directory: a README entry point with the findings index and gate recommendation, one file per finding, and separate coverage and file-inventory ledgers that a bundled checker keeps consistent, so large reviews stay navigable. The directory is review's only write.

Fix checks the recorded snapshot for drift, reads only the report files the selected findings need, verifies each against current code and its current invariant owner, protects bounded intentional exceptions instead of removing necessary guards, pushes back on stale, incorrect, or shared-layer-polluting claims with evidence, applies the smallest cohesive behavior-preserving repair without wrong-layer workarounds or leaking feature code into shared files, verifies behavior parity with honest direct test-coverage reporting (including `0%`), and returns a disposition ledger that accounts for every finding against the unchanged report. A request to review and fix continues into repair once the report is persisted; review-only requests stop at the report, and a later message with clear intent to act on an identifiable Thermobot report (or a legacy `hack-review` report) starts the fix phase without a separate receiving skill. Fixes stay unstaged, and there is no automatic review-fix-review loop (only a bounded fresh-context delta re-scan recommendation for untested stateful or concurrency refactors). Fresh structural reviews require an explicit `$thermobot` or Thermobot request; implicit invocation exists solely to recognize follow-up intent to act on a Thermobot report during the fix phase and never auto-triggers fresh reviews on generic prompts.

Install:

```bash
npx skills@latest add JUNERDD/skills --skill thermobot
```

Best for:

- reviewing whether a change makes the implementation more tangled, oversized, or indirect
- finding missed simplification, cohesive responsibility splits, canonical-ownership moves, and type-boundary opportunities
- catching hack-like shortcuts that hide a broken invariant, duplicate an existing owner, reach around a shared boundary, or leak feature-specific business logic into shared files or common logic
- catching changes that rebuild an existing helper, business rule, or declared dependency, without forcing extraction where divergence is justified
- producing a durable report directory with candidate coverage, line-count evidence, and residual blind spots that stays navigable on large reviews
- resolving all or selected findings through verified, behavior-preserving fixes, evidence-backed waivers, or carry-forward decisions

Key entry points:

- Phase routing, review workflow, and structural standards: [`skills/thermobot/SKILL.md`](./skills/thermobot/SKILL.md)
- Shortcut lenses and intentional exceptions: [`skills/thermobot/references/shortcut-lenses.md`](./skills/thermobot/references/shortcut-lenses.md)
- Reuse lenses, divergence test, and remedies: [`skills/thermobot/references/reuse-lenses.md`](./skills/thermobot/references/reuse-lenses.md)
- Diff-focused reinvention scan: [`skills/thermobot/scripts/reinvention_audit.py`](./skills/thermobot/scripts/reinvention_audit.py)
- Report directory template: [`skills/thermobot/references/report-template.md`](./skills/thermobot/references/report-template.md)
- Report-scoped fix workflow: [`skills/thermobot/references/fix-workflow.md`](./skills/thermobot/references/fix-workflow.md)
- Report consistency checker: [`skills/thermobot/scripts/check_report.py`](./skills/thermobot/scripts/check_report.py)
- Checker and scan regression tests: [`skills/thermobot/scripts/test_check_report.py`](./skills/thermobot/scripts/test_check_report.py), [`skills/thermobot/scripts/test_reinvention_audit.py`](./skills/thermobot/scripts/test_reinvention_audit.py)
- Optional runtime metadata: [`skills/thermobot/agents/openai.yaml`](./skills/thermobot/agents/openai.yaml)

### `artifact-template-soft-focus-color-haze`

[`skills/artifact-template-soft-focus-color-haze/`](./skills/artifact-template-soft-focus-color-haze/) creates freshly composed Soft-Focus Color Haze images while treating its retained PNGs as style-language references rather than layouts to copy. It separates background-only and subject-led generation, preserving soft grain, low-frequency color masses, calm negative space, and clear warm-cool relationships.

Install:

```bash
npx skills@latest add JUNERDD/skills --skill artifact-template-soft-focus-color-haze
```

Best for:

- generating full-bleed abstract backgrounds with restrained color movement and tactile grain
- translating a supplied or named subject into an ambiguous, defocused color presence
- producing subject-led variants with explicit placement locks and distinct compositions
- preserving chromatic separation without outlines, hard shadows, or literal detail

Key entry points:

- Workflow and style grammar: [`skills/artifact-template-soft-focus-color-haze/SKILL.md`](./skills/artifact-template-soft-focus-color-haze/SKILL.md)
- Template metadata: [`skills/artifact-template-soft-focus-color-haze/artifact-template.json`](./skills/artifact-template-soft-focus-color-haze/artifact-template.json)
- Background style reference: [`skills/artifact-template-soft-focus-color-haze/assets/reference.png`](./skills/artifact-template-soft-focus-color-haze/assets/reference.png)
- Subject-led style reference: [`skills/artifact-template-soft-focus-color-haze/assets/subject-reference.png`](./skills/artifact-template-soft-focus-color-haze/assets/subject-reference.png)
- Optional runtime metadata: [`skills/artifact-template-soft-focus-color-haze/agents/openai.yaml`](./skills/artifact-template-soft-focus-color-haze/agents/openai.yaml)

### `high-fidelity-prototype`

[`skills/high-fidelity-prototype/`](./skills/high-fidelity-prototype/) turns a brief, design reference, or existing interface into a prototype you can try at its intended size. It guides the choice of design tool, web renderer, or native app, preserves existing interactions, and makes clear which results were simulated.

```bash
npx skills@latest add JUNERDD/skills --skill high-fidelity-prototype
```

Example request

> Use $high-fidelity-prototype to prototype rescheduling a booking on a phone. Reuse our date picker, simulate the selected slot becoming unavailable, and let me retry without losing my notes. Include replay instructions.

- [Prototype workflow and verification](./skills/high-fidelity-prototype/SKILL.md)
- [Native windows, mobile input, and runtime isolation](./skills/high-fidelity-prototype/references/native-prototypes.md)

### `product-motion-film`

[`skills/product-motion-film/`](./skills/product-motion-film/) turns a working product, source code, a recording, or a brief into a storyboard or a complete motion film. Start with the action that makes the product worth showing. Let the audience see what changed, then build the edit, typography, sound, and transitions around that moment.

```bash
npx skills@latest add JUNERDD/skills --skill product-motion-film
```

A hero shot grows out of one scene and leaves something the next scene can use. The skill tests different ways to stage that discovery, then reviews both handoffs at normal speed. A brief might look like this.

> Use $product-motion-film to make a 30-second launch film for this note-taking app. Follow one idea from a voice memo to a linked note. Keep the window still while the text appears. Deliver the film, caption file, and editable project.

For a recut, provide the current export and the source project if available. The review covers timing at normal speed, motion during reading pauses, caption contrast, and sound cues. The optional local renderer uses Node.js, Chrome or Chromium, and FFmpeg. The review scripts use Python and the dependencies listed in each guide.

- [Direction and delivery](./skills/product-motion-film/SKILL.md)
- [Design hero shots in context](./skills/product-motion-film/references/hero-shots.md)
- [Product colors and typography](./skills/product-motion-film/references/brand.md)
- [Local production toolkit](./skills/product-motion-film/references/studio.md)
- [Steady windows and cards](./skills/product-motion-film/references/holds.md)
- [Whole-film review](./skills/product-motion-film/references/whole-film.md)

### `youtube-analysis`

[`skills/youtube-analysis/`](./skills/youtube-analysis/) analyzes YouTube channels and videos by combining the vidIQ MCP server with the official YouTube Data API v3. It first works out what the user needs to learn or decide, rather than matching the request to a fixed task type, and collects only the evidence that answers it. Before anything is spent it checks that both sources are ready, with per-client setup guidance for whatever is missing, and plans vidIQ credits against the live balance: it reuses paid async results, respects a user-stated cap, and asks before expensive calls. Free API scripts pull channel baselines, description audits, sponsor scans, and anonymized comment digests, and composable analysis modules (performance, content, audience, funnel, creator fit, forecast, benchmark, diagnosis, creator sourcing) turn that evidence into a Markdown report that labels inferences and data only the creator can provide. To find creators for a brief, it runs a quota-planned keyword search with competitor reverse lookup, batch-screens the pool against a scorecard derived from the brief, and deep-vets only the top candidates. It works in any MCP-capable agent; the bundled scripts need Python 3.8+. Implicit invocation is enabled: the agent can start it whenever a request depends on real YouTube channel or video data, and users can also invoke `/youtube-analysis` or `$youtube-analysis` directly. The preflight, credit, and quota gates still run before anything is spent.

Install:

```bash
npx skills@latest add JUNERDD/skills --skill youtube-analysis
```

Best for:

- post-mortems of sponsored or influencer videos that underperformed, including attribution gaps between comments and backend leads
- vetting a creator before signing: audience fit, view stability, competing sponsors, and an assumption-labeled signup estimate
- channel audits, competitor comparisons, video content breakdowns, and comment sentiment
- sourcing a creator shortlist for a brief: keyword and competitor discovery, batch screening, public contact emails, and a tiered table

Key entry points:

- Workflow, preflight, and credit gates: [`skills/youtube-analysis/SKILL.md`](./skills/youtube-analysis/SKILL.md)
- Setup guide per client: [`skills/youtube-analysis/references/setup.md`](./skills/youtube-analysis/references/setup.md)
- Data source split, per-module credit costs, and API quota: [`skills/youtube-analysis/references/data-sources.md`](./skills/youtube-analysis/references/data-sources.md)
- Analysis modules: [`skills/youtube-analysis/references/analysis-playbooks.md`](./skills/youtube-analysis/references/analysis-playbooks.md)
- Scripts: [`skills/youtube-analysis/scripts/`](./skills/youtube-analysis/scripts/) (`preflight.py`, `credit_plan.py`, `fetch_youtube.py`, `analyze_metrics.py`, `discover_channels.py`, `screen_channels.py`)
- Optional runtime metadata: [`skills/youtube-analysis/agents/openai.yaml`](./skills/youtube-analysis/agents/openai.yaml)

### `codex-astra-delegation`

[`skills/codex-astra-delegation/`](./skills/codex-astra-delegation/) coordinates multi-subtask software engineering initiated from Antigravity across `/swarm` and `$multitask-coordinator`. It unites `$multitask-coordinator`'s subtask discipline—substrate selection (in-run vs. user-governed durable sub-tasks), `leaf` vs. `bounded sub-root` roles, premise spot-checks, versioned contracts (`--contract-version`), single-writer stop confirmation, and user-held `refs/heads/...` merge gates—with a Carbon High or Neon (`neon-xhigh` / `neon-high`) root dispatcher, domain-named Neon shepherds driving official unmodified Codex CLI (default `gpt-6.3-astra`, configurable via `CODEX_ASTRA_MODEL`) inside managed Rex terminal blocks across tiered **`--lane full`** and lightweight **`--lane fast`** modes, active concurrency slot capping (`--max-concurrent`, default `3`), bounded turn-level `diff_summary` + `inspect_hints`, real-time `$thermobot`-aligned structural quality telemetry (`thermo_pulse` / `pulse`), mid-flight `steer` and `fork`, and tier-pinned fresh review (Carbon High for default semantic or `$bugbot` defect review; Neon High exclusively for `$thermobot` structural review).

Install:

```bash
npx skills@latest add JUNERDD/skills --skill codex-astra-delegation
```

Best for:

- delegating Codex CLI execution into daemon-backed Rex terminal tabs across `--lane fast` (synchronous, zero heartbeat) and `--lane full` (always defaulting Codex to `--effort high`, passing another effort only when explicitly specified by the user, and driving hard architectural/invariant problems with `Carbon High`), with active concurrency capping (`--max-concurrent`), bounded turn-level `diff_summary` + `inspect_hints`, real-time `$thermobot` structural telemetry (`watch` / `pulse`), mid-turn `steer`, and `fork`
- pairing `/swarm` parallel shards or `$multitask-coordinator` user-governed durable `leaf` / `bounded sub-root` worktrees with versioned contract tracking, dirty-file attribution, single-writer stop confirmation, and Git `HEAD` invariance
- gating subtask completion with tier-pinned fresh reviewers (`Carbon High` for default semantic and `$bugbot` defect detection; `Neon High` exclusively for `$thermobot` structural review) and capped 2-round `resume` rework

Key entry points:

- Workflow, effort routing, and guardrails: [`skills/codex-astra-delegation/SKILL.md`](./skills/codex-astra-delegation/SKILL.md)
- `/swarm` and `$multitask-coordinator` playbooks: [`skills/codex-astra-delegation/references/substrate-playbooks.md`](./skills/codex-astra-delegation/references/substrate-playbooks.md)
- Frozen brief and tier-pinned review templates: [`skills/codex-astra-delegation/references/brief-and-review-contracts.md`](./skills/codex-astra-delegation/references/brief-and-review-contracts.md)
- Structured executor output schema: [`skills/codex-astra-delegation/assets/executor_report.schema.json`](./skills/codex-astra-delegation/assets/executor_report.schema.json)
- Delegation CLI, concurrency lease guard, bounded diff summary & rework snapshots, prompt contracts, Rex live controller, real-time Thermobot pulse, and tests: [`skills/codex-astra-delegation/scripts/`](./skills/codex-astra-delegation/scripts/) (`codex_astra_delegate.py`, `codex_concurrency.py`, `codex_diff.py`, `codex_prompts.py`, `codex_live_ctl.py`, `thermo_pulse.py`, `codex_runner.py`, `codex_finalizer.py`, `codex_runtime.py`, `rex_backend.py`, `test_codex_astra_delegate.py`)
- Optional runtime metadata: [`skills/codex-astra-delegation/agents/openai.yaml`](./skills/codex-astra-delegation/agents/openai.yaml)

## 🌱 Growing The Repository

When you add more skills later:

- Create a new folder under `skills/<skill-name>/`.
- Keep each skill self-contained so it can be installed independently.
- Add or update `agents/`, `references/`, `scripts/`, and `assets/` only when they materially help that specific skill.
- Update the `Current Skills` section in this README with a one-line summary and relevant links.
- Keep repo-level README content about the collection itself; move deep procedural detail into the skill that owns it.

## 🏗️ Repository Layout

```text
.
├── LICENSE
├── README.md
├── docs/
│   └── images/
│       └── dashboard-overview.png
└── skills/
    ├── comment-strategist/
    │   ├── SKILL.md
    │   └── agents/
    │       └── openai.yaml
    ├── composable-components/
    │   ├── SKILL.md
    │   ├── folder-layout.md
    │   └── house-rules.md
    ├── bugbot/
    │   ├── SKILL.md
    │   ├── agents/
    │   │   └── openai.yaml
    │   └── references/
    │       ├── fix-workflow.md
    │       ├── invariant-lenses.md
    │       ├── report-template.md
    │       └── visible-behavior.md
    ├── thermobot/
    │   ├── SKILL.md
    │   ├── agents/
    │   │   └── openai.yaml
    │   ├── references/
    │   │   ├── fix-workflow.md
    │   │   ├── report-template.md
    │   │   ├── reuse-lenses.md
    │   │   └── shortcut-lenses.md
    │   └── scripts/
    │       ├── check_report.py
    │       ├── reinvention_audit.py
    │       ├── test_check_report.py
    │       └── test_reinvention_audit.py
    ├── debug/
    │   ├── SKILL.md
    │   ├── agents/
    │   │   └── openai.yaml
    │   ├── references/
    │   │   ├── browser-debugging.md
    │   │   ├── coverage-first-debugging.md
    │   │   ├── root-cause-document.md
    │   │   └── runtime-debugging.md
    │   └── scripts/
    │       ├── debug_import_path.py
    │       ├── debug_plan.py
    │       ├── debug_session.py
    │       ├── summarize_debug_log.py
    │       ├── test_dashboard_utils.mjs
    │       ├── test_debug_import_path.py
    │       ├── test_debug_plan.py
    │       ├── test_debug_tools.py
    │       └── local_log_collector/
    │           ├── main.py
    │           ├── collector_server.py
    │           ├── collector_state.py
    │           ├── collector_browser.py
    │           └── static/
    ├── exhaustive-code-slimmer/
    │   ├── SKILL.md
    │   ├── agents/
    │   │   └── openai.yaml
    │   ├── references/
    │   │   ├── code_cleanliness_guide.md
    │   │   ├── dx_architecture_gate.md
    │   │   ├── language_tactics.md
    │   │   ├── oracle_design.md
    │   │   ├── research_basis.md
    │   │   └── transformation_catalog.md
    │   └── scripts/
    │       ├── architecture_dx_scan.py
    │       ├── code_slim_audit.py
    │       └── exhaustive_shrink.py
    ├── find-local-skill/
    │   ├── SKILL.md
    │   ├── agents/
    │   │   └── openai.yaml
    │   └── scripts/
    │       └── list_agent_skills.py
    ├── github-context7-research/
    │   ├── SKILL.md
    │   └── agents/
    │       └── openai.yaml
    ├── git-commit/
    │   ├── SKILL.md
    │   └── agents/
    │       └── openai.yaml
    ├── mr/
    │   ├── SKILL.md
    │   ├── agents/
    │   │   └── openai.yaml
    │   └── references/
    │       └── mr-cli-reference.md
    ├── multitask-coordinator/
    │   ├── SKILL.md
    │   ├── agents/
    │   │   └── openai.yaml
    │   └── references/
    │       ├── durable-subtasks.md
    │       ├── ephemeral-shared-memory.md
    │       └── scheduler-audit.md
    ├── plan-mode/
    │   ├── SKILL.md
    │   ├── agents/
    │   │   └── openai.yaml
    │   ├── references/
    │   │   ├── architecture.md
    │   │   └── directory-layout.md
    │   └── scripts/
    │       ├── plan_artifact.py
    │       └── test_plan_artifact.py
    ├── high-fidelity-prototype/
    │   ├── SKILL.md
    │   ├── agents/openai.yaml
    │   └── references/native-prototypes.md
    ├── product-motion-film/
    │   ├── SKILL.md
    │   ├── agents/
    │   │   └── openai.yaml
    │   ├── assets/
    │   │   ├── compare.html
    │   │   ├── hero-review.html
    │   │   └── studio/
    │   ├── references/
    │   └── scripts/
    ├── split-commits/
    │   ├── SKILL.md
    │   └── agents/
    │       └── openai.yaml
    ├── youtube-analysis/
    │   ├── SKILL.md
    │   ├── agents/
    │   │   └── openai.yaml
    │   ├── references/
    │   │   ├── analysis-playbooks.md
    │   │   ├── data-sources.md
    │   │   └── setup.md
    │   └── scripts/
    │       ├── analyze_metrics.py
    │       ├── credit_plan.py
    │       ├── discover_channels.py
    │       ├── fetch_youtube.py
    │       ├── preflight.py
    │       ├── screen_channels.py
    │       └── ytapi.py
    └── codex-astra-delegation/
        ├── SKILL.md
        ├── agents/
        │   └── openai.yaml
        ├── assets/
        │   └── executor_report.schema.json
        ├── references/
        │   ├── brief-and-review-contracts.md
        │   └── substrate-playbooks.md
        └── scripts/
            ├── codex_astra_delegate.py
            ├── codex_concurrency.py
            ├── codex_diff.py
            ├── codex_finalizer.py
            ├── codex_live_ctl.py
            ├── codex_prompts.py
            ├── codex_runner.py
            ├── codex_runtime.py
            ├── rex_backend.py
            ├── test_codex_astra_delegate.py
            └── thermo_pulse.py
```

## ⚖️ License

Released under the [MIT License](./LICENSE).
