import type { SkillDetail } from "@/lib/content/types";

export type { SkillDetail, SkillEntryPoint } from "@/lib/content/types";
export {
  AGENT_INSTALL_INSTRUCTION,
  COLLECTION_VERSION,
  INSTALL_DOC_RAW,
  REPO_URL,
  getSkillInstallCommand,
  getSkillSourceUrl,
} from "@/lib/content/urls";

export const SKILLS: SkillDetail[] = [
  {
    slug: "comment-strategist",
    title: "comment-strategist",
    category: "Code documentation",
    blurb: "Add high-value code comments without comment noise.",
    lead:
      "A comment-editing workflow for making code easier to understand without translating syntax into prose.",
    overview:
      "Use this skill when a file needs durable comments around intent, constraints, data meaning, public contracts, or non-obvious control flow. It reads the local comment style first, removes weak or redundant comments where needed, and adds only the comments that help future readers reason about the code.",
    bestFor: [
      "Documenting exported functions, interfaces, classes, types, and configuration objects.",
      "Replacing stale or syntax-level comments with explanations that survive implementation churn.",
      "Clarifying fields, options, state variants, and branches whose meaning is part of the contract.",
    ],
    workflow: [
      "Read top-level definitions before editing so comments match the file's real ownership boundaries.",
      "Detect the nearby comment language, tone, density, and formatting conventions.",
      "Rank comment candidates by reader value, then choose the smallest useful granularity.",
      "Rewrite or remove low-value comments before adding new ones, preserving one documentation voice.",
      "Re-read the final file to make sure each comment still holds if small implementation details change.",
    ],
    outputs: [
      "A targeted patch to comments only, unless the user explicitly asks for broader code changes.",
      "Comments that explain why a branch exists, what a field means, or where misuse is likely.",
      "A concise completion note with any verification that was requested.",
    ],
    guardrails: [
      "Do not add narration that merely restates syntax.",
      "Do not stage, commit, or advance Git state unless the current request explicitly asks for it.",
      "Match the repository's existing comment style instead of imposing a new documentation system.",
    ],
    entryPoints: [
      {
        label: "Workflow",
        path: "skills/comment-strategist/SKILL.md",
        description: "Comment selection, granularity, and cleanup rules.",
      },
      {
        label: "Runtime metadata",
        path: "skills/comment-strategist/agents/openai.yaml",
        description: "Optional agent runtime metadata for this skill.",
      },
    ],
  },
  {
    slug: "exhaustive-code-slimmer",
    title: "exhaustive-code-slimmer",
    category: "Code cleanup",
    blurb: "Maximize safe code deletion with DX-aware architecture gates.",
    lead:
      "A deletion-first workflow for reducing maintained code while preserving externally observable behavior.",
    overview:
      "Use this skill when a codebase needs aggressive but disciplined simplification. It builds a behavior-preservation oracle, audits removable code, and exhaustively tests deletion and simplification candidates. Audit-only requests stop at recommendations; implementation follows already-approved scope, with concrete options for unresolved architecture decisions. Invocation is explicit-only: a user must invoke `$exhaustive-code-slimmer`; matching prompts do not activate it automatically.",
    bestFor: [
      "Finding removable files, branches, exports, dependencies, wrappers, and duplicate logic.",
      "Running code-reduction candidates against build, typecheck, test, lint, smoke, or contract oracles.",
      "Diagnosing architecture problems that block safe deletion and proposing DX-oriented options before refactoring.",
    ],
    workflow: [
      "Record baseline files, LOC, bytes, dependencies, large files, duplicate blocks, and generated or vendor directories.",
      "Run the audit and architecture DX scans when a repository is available.",
      "Design the strongest available behavior-preservation oracle before deleting code.",
      "Enumerate deletion, simplification, dependency, config, test, and architecture candidates across every layer.",
      "Search exact or partitioned candidate sets until no untested candidate remains in the current frontier.",
    ],
    outputs: [
      "Before and after metrics, accepted candidates, rejected high-risk candidates, and shrink ratio.",
      "Oracle commands and residual blind spots for the final code-reduction result.",
      "Concrete architecture options when safe slimming requires an unresolved design or scope decision.",
    ],
    guardrails: [
      "Do not count minification, obfuscation, whitespace-only deletion, or comment deletion as code slimming.",
      "Do not delete public APIs, migrations, compatibility shims, security checks, operational logging, or config without evidence.",
      "Keep architecture changes within approved scope; existing approval carries through candidate review and verification.",
    ],
    entryPoints: [
      {
        label: "Workflow",
        path: "skills/exhaustive-code-slimmer/SKILL.md",
        description: "Exhaustive slimming workflow, oracle rules, and approval gates.",
      },
      {
        label: "Code-slim audit",
        path: "skills/exhaustive-code-slimmer/scripts/code_slim_audit.py",
        description: "Repository inventory, metrics, and candidate enumeration helper.",
      },
      {
        label: "Exhaustive shrink",
        path: "skills/exhaustive-code-slimmer/scripts/exhaustive_shrink.py",
        description: "Exact and partitioned candidate search against an oracle command.",
      },
      {
        label: "Transformation catalog",
        path: "skills/exhaustive-code-slimmer/references/transformation_catalog.md",
        description: "Deletion and simplification candidate catalog.",
      },
      {
        label: "Runtime metadata",
        path: "skills/exhaustive-code-slimmer/agents/openai.yaml",
        description: "Optional agent runtime metadata for this skill.",
      },
    ],
  },
  {
    slug: "reduce-reinvention",
    title: "reduce-reinvention",
    category: "Reuse strategy",
    blurb: "Find duplicated effort and guide reuse-first consolidation.",
    lead:
      "A reuse-first workflow for discovering existing assets, deciding whether to adopt or consolidate, and documenting justified divergence.",
    overview:
      "Use this skill when teams are duplicating code, libraries, services, templates, docs, platform workflows, or architecture decisions. It combines discovery, duplicate classification, build-vs-reuse scoring, migration planning, and catalog scripts. Audit and planning requests return evidence and recommendations; consolidation, catalogs, and ongoing governance follow the requested delivery scope.",
    bestFor: [
      "Auditing duplicated implementations, overlapping services, repeated templates, or abandoned forks.",
      "Deciding whether to adopt, adapt, wrap, extract, consolidate, sunset, or justify divergence.",
      "Creating reusable-asset catalogs, ADR/RFC records, migration plans, golden paths, and governance notes.",
    ],
    workflow: [
      "Frame the duplicated capability, affected owners, target outcome, constraints, and requested depth.",
      "Search local code, docs, manifests, design systems, service catalogs, ADRs, tickets, and conventions before proposing new work.",
      "Classify duplicate candidates by exact copy, near clone, shared business rule, overlapping service, template duplication, abandoned fork, or justified divergence.",
      "Score reuse against fitness, ownership, maintenance, security, compatibility, migration cost, and future evolution.",
      "Recommend an intervention; add shared assets, catalog guidance, and ongoing metrics only when that delivery work is in scope.",
    ],
    outputs: [
      "Evidence with file paths, symbols, package or service names, docs, search terms, owners, consumers, and confidence.",
      "A recommendation with cost, risk, migration effort, security or license concerns, and compatibility notes.",
      "Next actions, owners, acceptance criteria, and a metric that proves duplicated effort decreased.",
    ],
    guardrails: [
      "Do not eliminate duplication solely because code looks alike; verify domain knowledge, change cadence, and future evolution.",
      "Do not create shared libraries, platform services, or golden paths without accountable ownership, examples, versioning, and support expectations.",
      "Do not rely only on automated clone detection; combine script output with code review, domain context, ownership data, and usage evidence.",
    ],
    entryPoints: [
      {
        label: "Workflow",
        path: "skills/reduce-reinvention/SKILL.md",
        description: "Reuse-first audit workflow, recommendations, and guardrails.",
      },
      {
        label: "Reuse playbook",
        path: "skills/reduce-reinvention/references/reuse-playbook.md",
        description: "End-to-end model for making reuse discoverable and maintainable.",
      },
      {
        label: "Audit checklist",
        path: "skills/reduce-reinvention/references/audit-checklist.md",
        description: "Search tactics and evidence-gathering prompts for reinvention audits.",
      },
      {
        label: "Decision matrix",
        path: "skills/reduce-reinvention/references/decision-matrix.md",
        description: "Build-vs-reuse scoring and recommendation rules.",
      },
      {
        label: "Templates",
        path: "skills/reduce-reinvention/references/templates.md",
        description: "Ready-to-fill audit, ADR/RFC, catalog, migration, and exception templates.",
      },
      {
        label: "Reinvention audit",
        path: "skills/reduce-reinvention/scripts/reinvention_audit.py",
        description: "Repository scanner for duplicate-code and reinvention signals.",
      },
      {
        label: "Reuse catalog",
        path: "skills/reduce-reinvention/scripts/reuse_catalog.py",
        description: "Lightweight reusable-asset inventory generator.",
      },
      {
        label: "Runtime metadata",
        path: "skills/reduce-reinvention/agents/openai.yaml",
        description: "Optional agent runtime metadata for this skill.",
      },
    ],
  },
  {
    slug: "composable-components",
    title: "composable-components",
    category: "Component architecture",
    blurb: "Build compound React APIs whose public parts are genuinely configurable.",
    lead:
      "A self-contained component-authoring contract for accessible primitives and product composers with honest public seams.",
    overview:
      "Use this skill when creating or refactoring compound React components, data-driven component parts, polymorphic hosts, or their private file layout. It treats caller count as irrelevant to contract quality: one production use can still require reachable public parts, transparent native props and refs, composable events and styles, explicit state ownership, and a real rendering boundary wherever the component owns repeated data.",
    bestFor: [
      "Designing Radix-style primitives with controlled state, semantic parts, asChild behavior, focus, keyboard, and ARIA contracts.",
      "Building product compound components whose visual parts do not depend on a concrete store or synchronization implementation.",
      "Making collection items, empty states, triggers, and content regions replaceable without copying internal behavior.",
      "Organizing component-local private files under focused underscore directories.",
    ],
    workflow: [
      "Classify primitive versus product behavior, then decide whether repeated-data iteration belongs to the consumer or the component.",
      "Derive public seams from state, data, semantics, content, styling, interaction, and integration responsibilities rather than current caller count.",
      "Define a throwing context boundary and controlled or provider-backed state contract appropriate to the component.",
      "Give every public host part transparent props and refs, deliberate event and style composition, and stable state attributes.",
      "Remove child-type discovery, silent child dropping, and fixed nested defaults that make exported parts unreachable.",
      "Apply the private folder taxonomy and verify at least one meaningful alternative arrangement or renderer before completion.",
    ],
    outputs: [
      "A compound namespace whose advertised parts are directly usable or replaceable through an explicit boundary.",
      "A typed state, item-rendering, host-prop, accessibility, and element-substitution contract.",
      "A minimal private folder layout plus evidence that the claimed composition seams work.",
    ],
    guardrails: [
      "Do not lower API quality because only one production caller exists, and do not invent speculative configuration merely to appear reusable.",
      "Do not export decorative parts that a convenience facade permanently replaces with internal copies.",
      "Do not use child.type identity scanning, first-match selection, or silent child dropping as a composition protocol.",
      "Do not let styling hooks replace semantic HTML, keyboard behavior, focus management, or ARIA.",
      "Keep the skill self-contained; its composition decisions must not require other skills to be installed.",
    ],
    entryPoints: [
      {
        label: "Workflow",
        path: "skills/composable-components/SKILL.md",
        description: "Classification, core decisions, authoring checklist, and completion gates.",
      },
      {
        label: "Composition contract",
        path: "skills/composable-components/house-rules.md",
        description: "Caller-independent quality, public-part reachability, data rendering, state, host props, and accessibility rules.",
      },
      {
        label: "Folder layout",
        path: "skills/composable-components/folder-layout.md",
        description: "Private underscore folder ownership, naming, trees, imports, and compact-layout guidance.",
      },
    ],
  },
  {
    slug: "find-local-skill",
    title: "find-local-skill",
    category: "Agent workflow",
    blurb: "Decompose requests, then find relevant local skills.",
    lead:
      "A skill-selection workflow for decomposing requests, inventorying local skills, choosing applicable ones, and applying those workflows before normal analysis.",
    overview:
      "Use this skill when an agent needs to inspect available local skills before planning, routing, or implementing a request. It decomposes the ask into deliverables, workflow phases, tools, domains, and implicit prerequisites, then combines session skill metadata with a bundled local scanner for plain project skills folders, Cursor, Claude Code, OpenCode, Codex, shared Agent Skills roots, and plugin skill caches before loading only the skill bodies that materially affect the task.",
    bestFor: [
      "Finding relevant local skills before requirement analysis, planning, or implementation.",
      "Routing ambiguous or multi-phase requests through explicit skill selection instead of relying on memory.",
      "Surfacing prerequisite skills that are implied by a deliverable, tool, or workflow phase.",
      "Auditing available skill coverage across plain project skills folders, Cursor, Claude Code, OpenCode, Codex, and shared Agent Skills roots.",
      "Distinguishing plugin skills with names such as product-design:index.",
    ],
    workflow: [
      "Decompose the request into explicit asks, deliverables, artifacts, tools, workflow phases, and implicit prerequisites.",
      "Inventory skills already present in session context before reading any additional skill bodies.",
      "Run the bundled local scanner when filesystem access is available, including supported user, project, and plugin roots.",
      "Run focused supplemental searches for individual facets or tight synonym groups after the broad inventory.",
      "Compare the request against skill names, namespaced plugin names, descriptions, explicit mentions, tools, file types, products, domains, workflow cues, and decomposed prerequisites.",
      "Select only skills that materially change how the work should be done.",
      "Apply the selected skill workflows in dependency order, then continue with the requested analysis or implementation.",
    ],
    outputs: [
      "A brief skill-selection summary with one reason for each selected skill.",
      "The requested analysis, plan, implementation guidance, or work product using the selected workflows.",
      "A clear note when no suitable local skill was found.",
    ],
    guardrails: [
      "Do not start solution analysis before the decomposition, inventory, and selection pass is complete.",
      "Do not load unrelated skill bodies.",
      "Do not narrow with a query until after the first broad inventory pass.",
      "Do not put unrelated decomposition facets into one long scanner query because the scanner matches all query terms.",
      "Prefer namespaced plugin entries over generic names when both could match the request.",
    ],
    entryPoints: [
      {
        label: "Workflow",
        path: "skills/find-local-skill/SKILL.md",
        description: "Skill inventory, selection, and analysis-order rules.",
      },
      {
        label: "Local skill scanner",
        path: "skills/find-local-skill/scripts/list_agent_skills.py",
        description: "Filesystem scanner for common local skill roots.",
      },
      {
        label: "Runtime metadata",
        path: "skills/find-local-skill/agents/openai.yaml",
        description: "Optional agent runtime metadata for this skill.",
      },
    ],
  },
  {
    slug: "github-context7-research",
    title: "github-context7-research",
    category: "Library research",
    blurb: "Verify library docs against source and history.",
    lead:
      "A version-aware evidence workflow that reconciles Context7 public documentation with read-only GitHub source, tests, and change history.",
    overview:
      "Use this implicitly discoverable skill when a coding decision depends on the exact API or behavior of an external library, SDK, or framework. It resolves the library and target version, establishes the supported public contract through Context7, maps GitHub evidence to the same release, and distinguishes documented usage from implementation details, tests, and historical issue or pull-request context.",
    bestFor: [
      "Implementing against a current or project-pinned dependency version.",
      "Diagnosing behavior that public documentation does not fully explain.",
      "Checking API changes, regressions, bug workarounds, and release history.",
      "Verifying a recommendation against public docs, exact-ref source, and focused tests.",
    ],
    workflow: [
      "Identify the package, canonical repository, concrete question, and target version from the user or consuming project.",
      "Resolve the Context7 library ID and query the narrow public documentation needed for that version and question.",
      "Map the package version to an immutable GitHub tag or commit instead of silently using the default branch.",
      "Inspect public exports, types, implementation, tests, and examples, adding releases, commits, issues, or pull requests only when needed.",
      "Reconcile the two evidence sets and report supported usage separately from observed internals, historical context, and workarounds.",
    ],
    outputs: [
      "A direct implementation or diagnostic recommendation grounded in the supported public contract.",
      "The Context7 library ID and version plus the GitHub repository ref or commit used for verification.",
      "An explicit account of agreements, conflicts, unresolved version mappings, evidence gaps, and inferences.",
    ],
    guardrails: [
      "Use GitHub MCP only for read-only research; implicit invocation never authorizes repository mutations.",
      "Do not silently compare versioned documentation with source from an unrelated branch or release.",
      "Do not recommend private, generated, deprecated, compatibility, test-only, or feature-flagged internals as public APIs.",
      "Do not send credentials, private source, proprietary identifiers, or personal data to Context7.",
    ],
    entryPoints: [
      {
        label: "Workflow",
        path: "skills/github-context7-research/SKILL.md",
        description: "Version matching, evidence routing, reconciliation, reporting, and read-only guardrails.",
      },
      {
        label: "Runtime metadata",
        path: "skills/github-context7-research/agents/openai.yaml",
        description: "GitHub and Context7 MCP dependencies plus implicit invocation policy.",
      },
    ],
  },
  {
    slug: "git-commit",
    title: "git-commit",
    category: "Git workflow",
    blurb: "Draft a Conventional Commit message from the staged diff.",
    lead:
      "A narrow commit-message assistant that looks only at the index and returns an accurate Conventional Commit draft.",
    overview:
      "Use this skill when the staged changes are ready but the commit wording needs to be precise. It inspects staged status, staged stats, and the staged diff, then infers the correct Conventional Commit type and message without mutating the repository.",
    bestFor: [
      "Generating a clean subject and body from the current staged batch.",
      "Checking whether staged work is too mixed for one honest commit.",
      "Keeping commit wording grounded in what will actually be committed.",
    ],
    workflow: [
      "Check `git status --short`, `git diff --cached --stat`, and `git diff --cached`.",
      "Stop if nothing is staged rather than falling back to unstaged work.",
      "Infer the commit type from the staged behavior, not from branch names or intent alone.",
      "Draft a Conventional Commit subject and body that names the actual user-visible or structural change.",
      "Return the message text without running `git commit`.",
    ],
    outputs: [
      "A Conventional Commit message proposal.",
      "A warning when the staged batch is mixed or misleading.",
      "No repository mutations.",
    ],
    guardrails: [
      "Inspect staged changes only.",
      "Do not stage files, read unstaged diffs, or create the commit.",
      "Do not invent product context that is not visible in the staged diff.",
    ],
    entryPoints: [
      {
        label: "Workflow",
        path: "skills/git-commit/SKILL.md",
        description: "Staged-only inspection and Conventional Commit drafting rules.",
      },
      {
        label: "Runtime metadata",
        path: "skills/git-commit/agents/openai.yaml",
        description: "Optional agent runtime metadata for this skill.",
      },
    ],
  },
  {
    slug: "mr",
    title: "mr",
    category: "Git workflow",
    blurb: "Use and maintain the Git MR/PR helper CLI.",
    lead:
      "A Git merge-request workflow for running the mr CLI safely across branch strategies, default detached mode, request providers, config, conflict resume with configurable detached worktree placement and dependency setup, automatic update notices, and tool maintenance.",
    overview:
      "Use this skill when creating, previewing, configuring, troubleshooting, installing, updating, uninstalling, or maintaining Git merge requests or pull requests through the `mr`, `mrm`, `mrt`, and `mrp` commands. It keeps agents aligned with the CLI's real request-provider behavior, non-blocking update notices, detached conflict worktree placement and dependency setup, and resume paths for inline and detached conflicts instead of inventing manual git recovery steps.",
    bestFor: [
      "Creating or previewing Git merge requests or pull requests from a current branch to master, test, prerelease, or an arbitrary target.",
      "Checking for a missing local mr install and installing it after user confirmation.",
      "Choosing between merge, rebase, merge-target, direct PR, and default detached-mode workflows.",
      "Configuring CNB, GitHub, GitLab, or custom request commands for pushed source branches.",
      "Understanding automatic update notices and the environment variables that disable them.",
      "Handling stopped merge or rebase states while preserving the CLI-owned resume path, configuring detached conflict worktree placement and IDE worktree detection, and installing worktree dependencies.",
      "Maintaining the TypeScript/Pastel/Ink/Zod implementation behind the CLI.",
    ],
    workflow: [
      "Inspect repository state with `git status --short --branch` before mutating MR branches.",
      "Check `command -v mr` before running CLI-dependent workflows; if missing, ask before installing unless the user explicitly requested install.",
      "Resolve target aliases and clarify source, target, and MR-branch keep/delete intent before acting on ambiguous MR requests.",
      "Use `--dry-run` when strategy, detached mode, or repository state is unclear.",
      "Run exactly one strategy and respect config precedence for strategy, detached mode, request provider, and custom request command settings.",
      "Treat interactive update notices as informational stderr, not workflow output or command failures.",
      "On detached conflicts, install dependencies in the reported worktree when needed; then hand off resolution and rerun the matching `mr` resume command only after conflicts are staged.",
      "When editing the CLI project, verify the implementation repository instead of assuming a local path, and keep README behavior, command examples, and diagrams aligned with implementation changes.",
    ],
    outputs: [
      "Safe command choices for `mr`, `mrm`, `mrt`, and `mrp` workflows.",
      "Update-notice interpretation and disablement guidance.",
      "Conflict handoff, detached worktree placement, dependency setup, and resume instructions that match the current CLI implementation.",
      "Scoped maintenance guidance and verification commands for the mr project.",
    ],
    guardrails: [
      "Do not combine strategy flags or use `--rm-mr` with `--pr`.",
      "Do not replace CLI conflict resume with hand-written git commits, manual pushes, or a shortcut `--pr` flow.",
      "Do not mutate stopped merge/rebase states unless the user explicitly asks for that exact action.",
    ],
    entryPoints: [
      {
        label: "Workflow",
        path: "skills/mr/SKILL.md",
        description: "MR command selection, strategy rules, and conflict-resume guardrails.",
      },
      {
        label: "CLI reference",
        path: "skills/mr/references/mr-cli-reference.md",
        description: "Detailed command surface, detached mode, request providers, config, install, and maintenance notes.",
      },
      {
        label: "Runtime metadata",
        path: "skills/mr/agents/openai.yaml",
        description: "Optional agent runtime metadata for this skill.",
      },
    ],
  },
  {
    slug: "split-commits",
    title: "split-commits",
    category: "Git workflow",
    blurb: "Split a mixed working tree into focused local commits.",
    lead:
      "A disciplined staging workflow for turning broad local changes into a short series of reviewable commits.",
    overview:
      "Use this skill when unrelated concerns, refactors, behavior changes, generated files, or separable hunks are mixed together. It plans logical batches, stages one batch at a time, and asks `git-commit` for the message. User authorization may cover an individual batch or the whole sequence; request confirmation for a prepared batch only when needed, and honor any requested per-batch confirmation.",
    bestFor: [
      "Separating unrelated concerns in one working tree.",
      "Keeping refactors apart from behavior changes.",
      "Building local commits that are easier to review, revert, and explain.",
    ],
    workflow: [
      "Inspect current Git state, including staged and unstaged work.",
      "Decide whether the changes need splitting and write a short commit plan.",
      "Respect any existing index content before changing staged files.",
      "Stage one logical batch at a time, including only the files and hunks that belong together.",
      "Invoke `git-commit`, present the staged summary and message, then commit when covered by existing authorization or ask for that prepared batch's approval.",
    ],
    outputs: [
      "A proposed sequence of focused commits.",
      "One staged batch at a time with a matching Conventional Commit draft.",
      "Local commits within explicit user authorization for the batch or sequence.",
    ],
    guardrails: [
      "Do not push as part of the split workflow.",
      "Do not collapse unrelated changes into one convenient commit.",
      "Do not overwrite existing user changes while reshaping the index.",
    ],
    entryPoints: [
      {
        label: "Workflow",
        path: "skills/split-commits/SKILL.md",
        description: "Commit planning, staging, approval, and sequencing rules.",
      },
      {
        label: "Runtime metadata",
        path: "skills/split-commits/agents/openai.yaml",
        description: "Optional agent runtime metadata for this skill.",
      },
    ],
  },
  {
    slug: "multitask-coordinator",
    title: "multitask-coordinator",
    category: "Agent coordination",
    blurb: "Coordinate multi-step work across subagents and sub-task sessions with hierarchical task and decision ownership.",
    lead:
      "A hierarchical coordinator that assigns task, decision, and write ownership, runs each node locally, as a subagent, or as a durable sub-task session, preserves worker context, routes conflicts, and verifies the integrated result.",
    overview:
      "Use this skill for non-trivial multi-step work that needs coordinated parallel or dependent workstreams, or to hand a self-contained piece of work off to its own session. After explicit invocation, the root parent builds a task and decision graph, assigns one owner per material decision domain and write boundary, picks a local, subagent, or durable sub-task substrate per node, writes self-contained briefs for user-requested sub-task sessions, appoints bounded subplanners only for independently decomposable subtrees, uses owned single-writer ephemeral documents when hierarchy or context handoffs need shared memory, schedules ready work event by event, routes conflicts, and retains final integration and cleanup ownership. Invocation is explicit-only: a user must invoke `$multitask-coordinator`; matching prompts do not activate it automatically.",
    bestFor: [
      "Coordinating parallel and dependent work through an explicit task and decision graph.",
      "Delegating exclusive decision domains to recursive subplanners with bounded capacity and scope.",
      "Handing self-contained work off to durable sub-task sessions with complete briefs, isolated branches, and user-held merge gates.",
      "Sharing accepted decisions and handoffs through owned, single-writer ephemeral documents when needed.",
      "Preventing decision split-brain, stale contracts, and overlapping writes in large repositories or migrations.",
      "Keeping healthy workers uninterrupted while accepted results unlock dependent work.",
      "Auditing hierarchical orchestration for ownership drift, uncontrolled recursion, contention, or verification gaps.",
    ],
    workflow: [
      "Frame the root specification within existing authorization, then read applicable rules and dirty state before dispatching writers.",
      "Map affected existing capabilities and their interactions into root acceptance before freezing contracts; explore unresolved boundaries without assuming a mode split or ownership change.",
      "Build a task and decision graph with dependencies, owners, execution substrates, stable inputs, scopes, evidence, and acceptance criteria.",
      "Keep nodes whose results the run needs local or in subagents; start a durable sub-task session only for user-requested work with its own deliverable, after checking its premise and choosing an isolated workspace on a base that contains its inputs.",
      "Use an owned run directory inside a shared container for temporary memory when needed, respecting any explicitly designated run path and retention policy.",
      "Keep small or tightly coupled work with the current planner; appoint a subplanner only for an exclusive decomposable subtree.",
      "Bind workers to accepted decision and contract versions, then dispatch useful ready work within ownership, isolation, and integration capacity.",
      "Inspect terminal evidence incrementally, route conflicts by type, and unlock dependents immediately after acceptance.",
      "Before retrying a failed writer, confirm it stopped, review partial changes, and supply a recovery baseline.",
      "Check integrated behavior against the existing-capability map, including coexistence and handoffs; resolve gaps through the shared decision owner and keep visual, local-interaction, and end-to-end claims distinct.",
      "Complete required and risk-matched integration checks, then finish unless new changes, failures, or unresolved concerns justify more validation.",
    ],
    outputs: [
      "A task and decision graph with explicit hierarchy, dependencies, decision owners, and write boundaries.",
      "An optional marker-owned ephemeral memory root with exact paths and one writer per document.",
      "Subplanner and worker contracts with delegation authority, stable inputs, scope, evidence, and validation.",
      "Self-contained durable sub-task briefs carrying frozen decisions, boundaries, done criteria, checks, and the expected report.",
      "An evidence-backed synthesis of accepted work, routed conflicts, stale inputs, blockers, residual risks, and final verification.",
    ],
    guardrails: [
      "Do not dispatch a writer before repository rules, dirty state, decision ownership, and write ownership are known.",
      "Do not assign more than one owner to a material decision domain or shared write boundary.",
      "Workers may resolve routine, reversible details within accepted contracts; internal acceptance neither expands authorization nor requires renewed approval for already-authorized work.",
      "Do not let an ordinary worker delegate; only an explicitly appointed subplanner receives descendant capacity and scope.",
      "Do not scan for, broadly inject, concurrently edit, or unsafely delete ephemeral shared-memory documents.",
      "Preserve healthy workers except under defined intervention conditions, including failures, conflicts, timeouts, safety risks, superseding instructions, or resource limits.",
      "Do not accept worker output as fact without reviewing changed files, artifacts, command output, or other concrete evidence.",
      "Do not start a durable sub-task session the user did not ask for, and merge, stop, or archive one only on the user's go-ahead.",
    ],
    entryPoints: [
      {
        label: "Workflow",
        path: "skills/multitask-coordinator/SKILL.md",
        description: "Hierarchical task and decision ownership, conflict routing, healthy-worker continuity, synthesis, and verification rules.",
      },
      {
        label: "Ephemeral shared memory",
        path: "skills/multitask-coordinator/references/ephemeral-shared-memory.md",
        description: "Placement, ownership, content, retention, and safe cleanup rules for disk-backed coordination memory.",
      },
      {
        label: "Durable sub-tasks",
        path: "skills/multitask-coordinator/references/durable-subtasks.md",
        description: "When to run a node as its own session, plus premise checks, brief contents, workspace and base choice, coordination, and merge gates.",
      },
      {
        label: "Scheduler audit",
        path: "skills/multitask-coordinator/references/scheduler-audit.md",
        description: "Metrics and scenarios for hierarchical scheduling, decision consistency, and orchestration effectiveness.",
      },
      {
        label: "Runtime metadata",
        path: "skills/multitask-coordinator/agents/openai.yaml",
        description: "Optional agent runtime metadata for this skill.",
      },
    ],
  },
  {
    slug: "plan-mode",
    title: "plan-mode",
    category: "Planning",
    blurb: "Create directory-backed editable Markdown implementation plans.",
    lead:
      "A directory-first planning workflow with a concise plan.md entrypoint, progressive companion specs and task shards, and automated directory validation.",
    overview:
      "Use this skill when the desired deliverable or phase is an inspectable, editable plan workspace, architecture and tradeoff synthesis, or structured build handoff. It initializes a plan directory (`docs/plans/<YYYY-MM-DD>-<slug>/plan.md`) with zero empty boilerplate, scales progressively on demand into `research.md`, `design.md`, `decisions.md`, `tasks/<shard>.md`, and `grill-me/`, and validates headings, placeholders, relative links, and artifact indexing before handoff. Planning-only requests stop before implementation; plan-and-build requests continue within existing authorization without introducing a redundant approval gate.",
    bestFor: [
      "Planning multi-file implementation, architecture, routing, data-flow, or tradeoff-heavy work in a self-contained plan directory.",
      "Keeping `plan.md` concise for review while offloading deep traces (`research.md`), contracts/diagrams (`design.md`), and tradeoffs (`decisions.md`) on demand.",
      "Splitting phased or parallel execution into disjoint `tasks/<shard>.md` specs for selective approval or subagent handoff.",
      "Colocating `grill-me` sessions inside `<plan-dir>/grill-me/` or archiving external planning-ready outcomes into the plan workspace.",
      "Holding a strict read-only boundary around project files during planning-only work, or building approved todos and shards within existing authorization.",
    ],
    workflow: [
      "Resolve whether the phase is planning-only or already authorizes implementation, then initialize or reuse `<plan-dir>/plan.md` and cite its path.",
      "Perform proportionate read-only research and keep `plan.md` focused on scope, code references, todos, validation, and approval state.",
      "Use `plan_artifact.py add` strictly on demand to scaffold and index `research.md`, `design.md`, `decisions.md`, or `tasks/<shard>.md` shards.",
      "Ask focused clarification questions when unresolved decisions materially change the plan, and record settled answers immediately.",
      "Pressure-test assumptions against evidence; invoke `grill-me` with `--dir <plan-dir>/grill-me` (or archive an external outcome via `add --kind grill-outcome`) when warranted.",
      "Run `plan_artifact.py check` across the plan directory, then deliver the planning-only result or execute the authorized todos and shards with promised checks.",
    ],
    outputs: [
      "A validated plan directory (`<plan-dir>/plan.md` plus any needed `research.md`, `design.md`, `decisions.md`, and `tasks/*.md` shards).",
      "Colocated or archived `grill-me` transcript and planning-ready outcome files indexed in `plan.md` when a pressure-test was run.",
      "Optional JSON status and validation reports via `plan_artifact.py status/check --output`.",
      "A clean build-from-plan or shard handoff, or authorized implementation with proportionate validation.",
    ],
    guardrails: [
      "During planning-only work, writes are restricted strictly to `<plan-dir>/` and `grill-me` artifacts; do not edit project code, install packages, start services, or mutate Git state.",
      "Never pre-create empty companion files or leave unindexed orphan Markdown files inside `<plan-dir>`.",
      "Do not build without rereading `plan.md` and target `tasks/*.md` shards from disk; do not request approval again for already authorized work.",
    ],
    entryPoints: [
      {
        label: "Workflow",
        path: "skills/plan-mode/SKILL.md",
        description: "Directory-first planning boundary, CLI workflow, dependencies, and handoff rules.",
      },
      {
        label: "Plan directory CLI",
        path: "skills/plan-mode/scripts/plan_artifact.py",
        description: "Initializes plan directories, scaffolds and indexes companion files, reports status, and validates directory integrity.",
      },
      {
        label: "CLI regression tests",
        path: "skills/plan-mode/scripts/test_plan_artifact.py",
        description: "Unit and workflow tests covering init, add, status, check, grill-me archiving, and legacy compatibility.",
      },
      {
        label: "Directory layout",
        path: "skills/plan-mode/references/directory-layout.md",
        description: "Progressive scaling tiers, companion schemas, indexing rules, and shard handoff contract.",
      },
      {
        label: "Architecture reference",
        path: "skills/plan-mode/references/architecture.md",
        description: "Lifecycle, mode boundary, research strategy, diagrams, and common failure modes.",
      },
      {
        label: "Runtime metadata",
        path: "skills/plan-mode/agents/openai.yaml",
        description: "Optional agent runtime metadata for this skill.",
      },
    ],
  },
  {
    slug: "debug",
    title: "debug",
    category: "Runtime debugging & repair",
    blurb: "Prove, repair, and verify runtime bugs with gap-auditable evidence.",
    lead:
      "A coverage-first debugging and repair system with a machine-validated native-breakpoint-and-probe plan, loss-auditable runtime evidence, an evolving investigation ledger, and separate post-repair verification.",
    overview:
      "Use this skill when code reading is not enough and a runtime bug should be followed from failure contract to verified repair. It builds a code-grounded causal map, records material hypotheses with both confirming and rejecting evidence, and validates one coverage-plan file containing a strict attached/unavailable/unsafe debugger strategy, an explicit initial/deferred breakpoint batch, structured probes, and a terminal or observation-checkpoint completion mode. When a native debugger is attached and pausing is safe, the agent installs every safe nonredundant initial breakpoint in one pre-execution phase instead of advancing through a token one- or two-breakpoint set; when suspension is unsafe or unavailable, it retains every candidate as an explicitly reasoned deferred breakpoint and uses validated non-pausing probes. The plan is reused for collector location sync and expected-probe analysis. Each active probe uses a fixed all-occurrences/every-execution contract: every accepted occurrence becomes exactly one independently serialized event and one persisted NDJSON record; a multi-event envelope changes framing only. Each runtime run uses a user handoff by default. A clear completion message ends that handoff and starts agent-owned collection shutdown without an extra click or manual Stop/Freeze; when checkpoint, cleanup, or delivery cannot be confirmed, the agent freezes the persisted records as incomplete and analyzes their usable evidence. A pre-run assignment of runtime investigation may select an autonomous agent chain, but asking the agent to investigate after a completed user run resumes evidence analysis without relabeling that run or transferring future reproduction ownership; a future run changes owner only through explicit run-scoped delegation. Lifecycle scope is investigation over collector session over run: user replies, evidence analysis, context compaction, repair, and new run IDs resume the exact active ready file from the same investigation ledger. A healthy resumed collector keeps its endpoint, port, evidence file, existing dashboard, IDE selection, and location state without another start or UI open; resume never scans the workspace or opens browser UI. Newly established browser-capable local sessions automatically attempt to open and confirm the dashboard with bounded fallback attempts, while the live views, filtering, detail inspection, IDE source opening, location sync, and configuration interactions remain available. Event delivery is language-neutral: reuse an authoritative project or host logger first, otherwise use the target runtime's native HTTP client, with collector-free direct NDJSON append only under safe writer ownership. The skill ships no target-project transport module. The collector exposes only `POST /ingest`, accepting one event or an exact `{\"events\": [...]}` envelope, and provides collect, Freeze, Resume, Clear, and Stop; it does not own retry, deduplication, envelope identity, generation, or application lifecycle policy. While `FROZEN`, new ingest requests are rejected without writing, every dashboard continues refreshing, Clear remains available without resuming recording, and all tabs, reloads, and later analysis turns observe the same state. Correlated NDJSON is summarized by run and relevant application correlation fields before raw events are inspected. Requests to debug, troubleshoot, fix, repair, or resolve continue through the evidence-proven repair, a separate verification run, ledger completion, and cleanup unless the user explicitly requests diagnosis-only work.",
    bestFor: [
      "Expensive, flaky, timing-sensitive, destructive, environment-specific, or user-only reproductions.",
      "Runtime failures that are easy to guess about but hard to prove across causal boundaries.",
      "Attached-debugger investigations that should install a broad first-pass breakpoint batch before execution resumes.",
      "Investigations that need a deterministic coverage gate before adding broad temporary instrumentation.",
      "Concurrent or distributed flows that need parent-flow, operation, request, attempt, and ordering evidence.",
      "Browser investigations that conditionally require complete page-lifetime application-fetch capture.",
      "SSE, WebSocket, subscription, long-poll, or ReadableStream failures where the business flow intentionally remains open.",
      "End-to-end bug-fix requests that must not stop at a root-cause report or unverified recommendation.",
    ],
    workflow: [
      "Resolve scope without redundant approval, default each runtime run to a user handoff, allow a pre-run agent assignment to cover the remaining autonomous chain, and require explicit run-scoped delegation for later ownership changes; then define the failure contract plus terminal or bounded observation condition and inspect the relevant execution path.",
      "Build a causal-boundary map and enumerate code-grounded material hypotheses with both confirming and rejecting evidence.",
      "Create and validate one coverage-plan file whose debugger strategy, initial and deferred breakpoints, boundaries, hypotheses, probes, fixed all-occurrences/every-execution cardinality, structured payload-only bounds, privacy checks, and residual ambiguities agree; unknown keys are rejected structurally, and mandatory semantic review rejects token breakpoint batches or prose that tries to override occurrence policy.",
      "When a native debugger is attached and pausing is safe, install every safe nonredundant initial breakpoint before the first run or continue, issuing single-location calls back-to-back; after a pause, add the entire newly justified causal-interval batch before resuming. Use non-pausing probes when suspension is unsafe.",
      "Read the investigation ledger and resume its exact active ready file before any start attempt; reuse a healthy collector and dashboard across turns and run IDs without workspace scanning or UI reopening, and replace it only when missing or unreachable or when the user or host explicitly requires isolation or replacement.",
      "Instrument shared causal cuts and invariants, select a project logger or runtime-native adapter, resolve every temporary helper reference independently with the target project's module system (optionally using the path helper for slash-delimited file-relative references), and pass native resolution, compile, collector, expected-probe, and cardinality gates; then after prior frozen analysis and next-run preparation run `resume-recording`, require collector recording to be live, and copy the normalized `dashboard-status` line before every user-owned reproduction.",
      "Collect one terminal run or bounded observation window. A contextually clear user completion message starts agent-owned shutdown immediately: detach producers and finish logging when possible, freeze the collector, then reconcile persistence. If a checkpoint or cleanup cannot be confirmed, freeze the persisted records as incomplete without requiring another user action. Summarize and analyze usable evidence while frozen; request another run only for an identified causal or verification gap.",
      "Prove origin-to-symptom propagation or add only probes for the smallest unresolved causal interval, updating one evolving investigation ledger throughout.",
      "For diagnosis-only work, preserve evidence and clean temporary instrumentation before reporting; otherwise treat diagnosis as intermediate, repair the proven mechanism immediately, verify separately, and then clean owned artifacts.",
    ],
    outputs: [
      "A validated machine-readable coverage plan containing the debugger decision, broad initial/deferred breakpoint batch, and structured probes, shared by location sync and expected-probe analysis.",
      "A cited origin-to-symptom proof or the smallest explicitly unresolved causal interval.",
      "For continuous streams, a persisted bounded source-prefix checkpoint and source-gap report that closes the evidence window without claiming the business stream ended.",
      "One evolving investigation ledger, including active collector and session history, for every repair-scoped, user-owned, multi-run, or durable investigation.",
      "Scannable Markdown handoffs for user-owned reproduction, evidence analysis, and repair verification, with blank-line-separated headings and lists.",
      "For repair-scoped work, a causally sufficient code change backed by a separate verification run and deterministic cleanup.",
    ],
    guardrails: [
      "Do not claim a root cause without evidence for the originating fault, its propagation, and the reported symptom.",
      "Do not resume after installing only one or two native breakpoints when more safe nonredundant first-pass locations are already justified; install the full batch or record each explicit deferral.",
      "Do not count a pause-only breakpoint as an all-occurrence structured probe or use a non-hit alone to prove absence.",
      "Do not use raw debugger-console logpoints as complete evidence; an evidence-bearing logpoint must also be a validated structured probe routed through the selected runtime adapter.",
      "Do not rewrite completed run ownership or interpret a request to analyze completed evidence as delegation of a future reproduction; require an explicit run-scoped directive for ownership changes.",
      "Do not start a second collector or reopen its dashboard after the ledger's exact active ready file resumes successfully; a user reply, analysis turn, context compaction, repair phase, or new run ID is not a collector-session boundary.",
      "Do not scan the workspace for a session to resume; replace only a missing or unreachable recorded session or under an explicit user or host isolation/replacement directive, and record the transition in the same investigation ledger.",
      "Do not treat user-owned reproduction, missing agent browser control, or a ban on agent-operated product browsing as a headless reason to disable local dashboard auto-open.",
      "Do not add a correlation header when it could change CORS, cache, routing, signing, authorization, or product behavior.",
      "Do not treat dashboard visibility as evidence or let a failed open block evidence collection or reproduction.",
      "Do not require an extra click, blur, navigation, DevTools command, or Dashboard Stop/Freeze solely to end collection after a clear completion message. Attach checkpoint instrumentation to the natural boundary and interpret the whole reply in context. The message ends the handoff; runtime evidence independently determines capture completeness.",
      "Do not treat collector-global `FROZEN` as health failure, product completion, or persistence proof. Prefer producer shutdown and completed logging before Freeze; otherwise record an incomplete cutoff and its evidence gaps. Keep recording frozen through analysis and repair, detach any remaining old producers, and Resume only for the prepared next run.",
      "Do not apply a repair when the request is diagnosis-only or retain a smaller workaround that leaves the causal mechanism active.",
      "Do not sample, throttle, debounce, first-N, change-gate, once-per-key, aggregate, merge, coalesce, overwrite, deduplicate, or discard any active probe occurrence.",
      "Do not require the target project to import a bundled language-specific transport, fire and forget collector writes, or automatically retry an ambiguous response under an assumed deduplication guarantee.",
      "Do not guess or copy a relative helper reference across differently nested importers; create the target first and require the target project's native resolver or compiler to accept every temporary cross-file edge.",
      "Do not claim lossless coverage across reload, navigation, process loss, memory exhaustion, or storage exhaustion without an authoritative durable producer-side logger.",
      "Do not analyze unbounded raw logs before summarization or leave temporary instrumentation and owned artifacts after successful cleanup.",
    ],
    entryPoints: [
      {
        label: "Workflow",
        path: "skills/debug/SKILL.md",
        description: "Coverage-first debug-and-repair sequence, completion scope, ledger, and cleanup requirements.",
      },
      {
        label: "Coverage planning",
        path: "skills/debug/references/coverage-first-debugging.md",
        description: "Causal maps, material hypotheses, broad first-pass breakpoint batching, the coverage plan, and the reproduction gate.",
      },
      {
        label: "Runtime reference",
        path: "skills/debug/references/runtime-debugging.md",
        description: "Collector bootstrap, session operations, structured logs, and cleanup.",
      },
      {
        label: "Browser reference",
        path: "skills/debug/references/browser-debugging.md",
        description: "Browser-native adapter choices, long-lived stream checkpoints, fetch capture, and lifecycle rules.",
      },
      {
        label: "Root-cause reference",
        path: "skills/debug/references/root-cause-document.md",
        description: "Structure for the incremental evidence and exclusion ledger.",
      },
      {
        label: "Coverage validator",
        path: "skills/debug/scripts/debug_plan.py",
        description: "Validate the strict debugger strategy, breakpoint batch, structured probes, and shared coverage gates before reproduction.",
      },
      {
        label: "File-relative helper resolver",
        path: "skills/debug/scripts/debug_import_path.py",
        description: "Compute and verify slash-delimited file-relative debug helper references after the importer and target exist; package, namespace, and alias resolution remains project-native.",
      },
      {
        label: "Session helper",
        path: "skills/debug/scripts/debug_session.py",
        description: "Start, exact-ready-file resume, confirm, recover, and stop the local collector and dashboard session.",
      },
      {
        label: "Log summarizer",
        path: "skills/debug/scripts/summarize_debug_log.py",
        description: "Summarize NDJSON evidence and event continuity before reading raw volume.",
      },
      {
        label: "Collector",
        path: "skills/debug/scripts/local_log_collector/",
        description: "Local NDJSON collector and dashboard implementation.",
      },
      {
        label: "Lifecycle tests",
        path: "skills/debug/scripts/test_debug_tools.py",
        description: "Session, coverage-plan sync, correlation-summary, dashboard, and lifecycle regressions.",
      },
      {
        label: "Coverage-plan tests",
        path: "skills/debug/scripts/test_debug_plan.py",
        description: "Debugger-strategy, breakpoint-batch, schema, mapping, sentinel, and gate validation regressions.",
      },
      {
        label: "Dashboard summary tests",
        path: "skills/debug/scripts/test_dashboard_utils.mjs",
        description: "Message, event-name, probe-ID, whitespace, and empty-state summary regressions.",
      },
    ],
  },
  {
    slug: "grill-me",
    title: "grill-me",
    category: "Planning pressure test",
    blurb: "Pressure-test a plan or design one high-leverage question at a time.",
    lead:
      "A structured interrogation workflow for making assumptions, tradeoffs, risks, and scope edges explicit.",
    overview:
      "Use this skill when a plan, design, rollout, or technical direction needs to be stress-tested before implementation. It asks one question at a time, keeps a Markdown Q&A log in sync, and finalizes a planning-ready outcome when the decision is concrete enough for another engineer to execute.",
    bestFor: [
      "Turning vague plans into explicit success criteria, non-goals, and phase boundaries.",
      "Finding hidden failure modes, irreversible decisions, and stakeholder costs.",
      "Producing a planning-ready record from a live Q&A session.",
    ],
    workflow: [
      "Start or resume the local grilling log for the session.",
      "Ask the highest-leverage unresolved question instead of collecting shallow preferences.",
      "Cover objective, scope, stakeholders, alternatives, risks, validation, rollout, and rollback where relevant.",
      "Keep the transcript synchronized with the conversation as the plan sharpens.",
      "Finalize an outcome Markdown file and remove the active session pointer.",
    ],
    outputs: [
      "A live Q&A transcript.",
      "A finalized planning-ready outcome document.",
      "Explicit assumptions, tradeoffs, risks, and open decisions.",
    ],
    guardrails: [
      "Ask one question at a time.",
      "Do not accept vague answers as final planning input.",
      "Do not leave the active session pointer behind after finalization.",
    ],
    entryPoints: [
      {
        label: "Workflow",
        path: "skills/grill-me/SKILL.md",
        description: "Questioning standard, coverage map, and finalization flow.",
      },
      {
        label: "Session script",
        path: "skills/grill-me/scripts/grill_log.py",
        description: "Local transcript and outcome file support.",
      },
      {
        label: "Reference",
        path: "skills/grill-me/references/logged-grilling.md",
        description: "Logged grilling behavior and session lifecycle notes.",
      },
    ],
  },
  {
    slug: "bugbot",
    title: "bugbot",
    category: "Code review",
    blurb: "Persist introduced-bug reports and recognize repair intent.",
    lead:
      "A two-phase local-diff reviewer with durable Markdown reports and low-friction, report-scoped repair.",
    overview:
      "Use this skill for a narrow Bugbot workflow over local branch, commit-range, or uncommitted changes. Detection records a review snapshot (flagging unreviewed branch commits outside uncommitted or staged-only scans), partitions large multi-subsystem diffs with out-of-diff sweeps, applies matching invariant candidate lenses, and traces affected behavior contracts through state transitions, intermediate outcomes, and causally relevant dependencies. Completion accounts for both changed areas and affected behaviors, with concrete exclusion evidence for important dismissed candidates—including non-normal exit paths and all codebase writers for shared or unkeyed mutable state—and explicit gaps for material unresolved assumptions. Every verified production bug is persisted in a unique Markdown report; that report is its only detection-time write. Repair intent is resolved from the full conversation, including an initial request to review and fix. After persistence, continue authorized repairs without another approval round; review-only requests stop at the report. Clear repair intent with no narrower scope selects all unresolved findings in the latest unambiguous report, while semantic references can select a subset. Run targeted and required checks without silently fixing distinct new findings or mutating Git publication state.",
    bestFor: [
      "Reviewing current branch work against an explicit base, merge target, or repository default branch.",
      "Reviewing an explicit commit range or staged, unstaged, and untracked local changes against HEAD.",
      "Producing an uncapped durable report, then repairing all or selected findings from contextually recognized intent.",
    ],
    workflow: [
      "Resolve the branch, commit-range, or uncommitted change set and record the reviewed HEAD, baseline, inventory, change-set fingerprint, and any unreviewed branch commits outside the scan.",
      "Derive affected behavior contracts from changed hunks and untracked files, partitioning large diffs into behavior groups and applying matching invariant candidate lenses.",
      "Trace intermediate outcomes and failure paths through causally relevant dependencies and out-of-diff shared writers; add newly exposed risks and de-duplicate by root cause.",
      "Require concrete exclusion evidence for important dismissed candidates (including universal exclusion on shared mutable state) and account for changed areas and affected behaviors before declaring completion.",
      "Write every distinct verified finding to a unique Markdown report with stable report-local IDs, evidence, coverage, and a recommendation.",
      "After report persistence, apply existing repair authorization from the initial request or later conversation, reverify the selected findings, and run targeted plus required checks without unnecessary repetition.",
    ],
    outputs: [
      "A durable Markdown report with one card per introduced production bug plus a complete findings index.",
      "An explicit clean report when a complete review finds no bugs, or an incomplete report with exact coverage gaps.",
      "A Markdown repair summary after confirmed fixes, including verification and remaining unconfirmed issues.",
    ],
    guardrails: [
      "During detection, write only the report artifact; do not edit reviewed source files or Git state.",
      "Start fresh detection for Bugbot requests; implicit routing exists for report follow-ups, not generic code review.",
      "Resolve repair intent from current and prior user instructions, preserve review-only scope, and ask only when intent, report, or finding scope remains materially unclear.",
      "Do not cap findings or stop after the highest-severity or easiest bugs.",
      "Do not widen the recursive frontier beyond paths causally connected to the reviewed change.",
      "Do not treat unverified dependency behavior as an excluded failure or infer permission for runtime checks.",
      "Do not stage, commit, push, deploy, or repair distinct new findings without separate authorization.",
    ],
    entryPoints: [
      {
        label: "Workflow",
        path: "skills/bugbot/SKILL.md",
        description: "Phase routing, contextual repair-intent handling, recursive detection, and report persistence.",
      },
      {
        label: "Invariant lenses",
        path: "skills/bugbot/references/invariant-lenses.md",
        description: "Candidate lenses and precision guardrails for stateful, async, queue, timeout, fallback, and capability-boundary changes.",
      },
      {
        label: "Report template",
        path: "skills/bugbot/references/report-template.md",
        description: "Canonical Markdown report, finding cards, coverage ledger, evidence, and self-check.",
      },
      {
        label: "Fix workflow",
        path: "skills/bugbot/references/fix-workflow.md",
        description: "Confirmation validation, scoped repair, verification, and stopping rules.",
      },
      {
        label: "Runtime metadata",
        path: "skills/bugbot/agents/openai.yaml",
        description: "Optional agent runtime metadata for this skill.",
      },
    ],
  },
  {
    slug: "code-review",
    title: "code-review",
    category: "Code review",
    blurb: "Run product-grounded deep reviews with bounded report lineage.",
    lead:
      "A frozen-scope deep review workflow with authoritative expected-behavior evidence, stable issue fingerprints, and a terminal post-implementation generation.",
    overview:
      "Use this skill for `/code-review`, PR or diff review, branch or staged-change review, and merge-safety assessment. It assesses orchestration in the coordinator, delegates when independent analysis or parallel coverage adds material value, freezes the initial scope, traces propagated risk, requires authoritative product or contract evidence before classifying a product choice as a defect, and assigns deterministic semantic issue fingerprints. A receiving workflow may create one generation-1 review limited to the implementation delta and affected execution chains; that report is terminal and cannot automatically start another receiving cycle. Invocation is explicit-only: a user must invoke `$code-review`; matching prompts do not activate it automatically.",
    bestFor: [
      "Reviewing PRs, branch diffs, staged changes, working trees, focused files, or pasted code.",
      "Deciding when parallel specialist subagents add material review value.",
      "Surfacing correctness bugs, release-blocking regressions, security issues, contract risks, and missing tests.",
      "Separating verified defects from unconfirmed or settled product intent.",
      "Producing a reusable artifact with coverage evidence, semantic issue lineage, and a bounded receiving handoff.",
    ],
    workflow: [
      "Resolve review-chain generation, freeze scope, and capture baseline, target, requirements, and a minimal diff inventory.",
      "Assess scope and risk in the coordinator or a justified read-only assessor, then execute the single-reviewer or specialist plan.",
      "Trace changed control, data, security, persistence, integration, and test paths beyond the diff when risk can propagate.",
      "Ground expected behavior, independently verify and de-duplicate candidates, then assign stable IDs, issue keys, and fingerprints.",
      "Write a canonical `code-review` Markdown report from the template, then validate it with `scripts/validate_review_report.py`.",
    ],
    outputs: [
      "A validated canonical `code-review` Markdown report.",
      "A short terminal summary with recommendation, completion, severity counts, and orchestration mode.",
      "A complete findings index, test gaps, coverage ledger, issue lineage, and bounded receiving handoff.",
    ],
    guardrails: [
      "Keep review read-only; finish the report before continuing fixes already authorized by the user.",
      "Do not stage, commit, push, or mutate Git state.",
      "Do not equate review depth with agent count; launch specialists only when justified by scope and risk.",
      "Do not copy subagent conclusions into the report without independent coordinator synthesis.",
      "Do not classify an unconfirmed product choice as a defect; use an approval-affecting Question.",
      "Do not automatically consume a generation-1 post-review; return its findings to the user or product owner.",
      "Use `regression-review` or `hack-review` instead when the user asks for those specialized gates.",
    ],
    entryPoints: [
      {
        label: "Workflow",
        path: "skills/code-review/SKILL.md",
        description: "Orchestration, deep-review contract, report-writing rules, and guardrails.",
      },
      {
        label: "Subagent orchestration",
        path: "skills/code-review/references/subagent-orchestration.md",
        description: "Assessment protocol and specialist partition guidance.",
      },
      {
        label: "Report template",
        path: "skills/code-review/references/report-template.md",
        description: "Canonical code-review report sections and coverage ledger shape.",
      },
      {
        label: "Report validator",
        path: "skills/code-review/scripts/validate_review_report.py",
        description: "Validates lineage, expected-basis authority, fingerprints, and terminal generation rules.",
      },
      {
        label: "Validator tests",
        path: "skills/code-review/scripts/test_validate_review_report.py",
        description: "Regression coverage for report lineage and product-intent gates.",
      },
      {
        label: "Runtime metadata",
        path: "skills/code-review/agents/openai.yaml",
        description: "Optional agent runtime metadata for this skill.",
      },
    ],
  },
  {
    slug: "thermobot",
    title: "thermobot",
    category: "Code review",
    blurb: "Write harsh structural quality reports and resolve the findings you approve.",
    lead:
      "A two-phase structural quality gate: a strict persisted review, then report-scoped, behavior-preserving repair in the same skill.",
    overview:
      "Use this skill for strict maintainability review; it replaces the former `thermo-review` and `receiving-thermo-review` skills. Review resolves the requested scope (including branch-base resolution, snapshot identity, and notices for unreviewed commits or unstaged work outside narrower scans), sweeps a recursive candidate frontier with exhaustive caller and owner checks (marking any `Not covered` area `Incomplete`), treats `>= 350` lines in maintained source as a trigger for cohesion, dependency, and ownership diagnosis, and persists every distinct finding in a unique report directory (an entry README, one file per finding, and separate ledgers kept consistent by a bundled checker); that directory is review's only write. Fix checks snapshot drift, reads only the report files the selected findings need, verifies each against current code, pushes back on stale or incorrect claims, applies the smallest cohesive behavior-preserving repair without wrong-layer workarounds, and verifies behavior parity with honest direct test-coverage reporting (including `0%`) before returning a disposition ledger. A request to review and fix continues into repair once the report is persisted, and a later message with clear intent to act on an identifiable Thermobot report starts the fix phase without a separate receiving skill. Fresh structural reviews require an explicit `$thermobot` or Thermobot request; implicit invocation exists solely to recognize follow-up repair intent on a Thermobot report and never auto-triggers fresh reviews on generic prompts.",
    bestFor: [
      "Reviewing whether a diff makes the implementation more tangled, oversized, indirect, or hard to extend.",
      "Finding missed code-judo simplifications, cohesive responsibility splits, canonical-ownership moves, and clearer type boundaries.",
      "Producing a report directory that stays navigable on large reviews, then resolving all or selected findings through verified fixes, evidence-backed waivers, or carry-forward decisions.",
    ],
    workflow: [
      "Set the review scope and baseline (including branch-base resolution, snapshot identity, and notices for unreviewed commits or unstaged work outside narrower scans), preferring staged changes, then the working tree plus untracked files, when the user does not name a scope.",
      "Inventory changed files and line counts; for >= 350-line maintained-source candidates, map responsibilities, dependency seams, and canonical owners.",
      "Seed a recursive candidate frontier from file growth, branches, helpers, abstractions, types, ownership boundaries, orchestration, tests, and duplicated blocks, then trace each candidate inward and outward across callers and owners.",
      "Add newly exposed candidates until the frontier reaches a fixed point, or mark any `Not covered` area explicitly and set the report `Incomplete`.",
      "Persist a unique report directory (README index, one file per finding, coverage and file ledgers) and confirm its consistency with the bundled checker.",
      "When repair is authorized, check snapshot drift, read only the selected findings' files, reverify them, push back on stale or incorrect claims, apply cohesive behavior-preserving fixes without wrong-layer workarounds, verify behavior parity with honest direct test-coverage reporting (including 0%), and recommend a bounded fresh-context delta re-scan for untested stateful or concurrency refactors.",
    ],
    outputs: [
      "A report directory: an entry README with the findings index and gate recommendation, one file per finding, and separate coverage and file ledgers.",
      "A short summary with the report directory, recommendation, completion status, severity counts, and top structural risks.",
      "After repair, a disposition ledger with behavior-parity status, verification results, and the remaining gate status.",
    ],
    guardrails: [
      "Keep the review phase read-only apart from its report; repair only within the user's authorization.",
      "Start fresh structural reviews only for explicit `$thermobot` or Thermobot requests; implicit invocation exists solely for follow-up intent on an identifiable Thermobot report, not generic code reviews.",
      "Do not treat passing tests as proof that the implementation is structurally sound.",
      "Do not accept dense formatting, arbitrary relocation, wrong-layer workarounds, or another count-only tactic as a >= 350-line remedy.",
      "Do not hide user-visible behavior changes behind structural cleanup, and report direct test coverage honestly (including 0%).",
      "Do not rewrite the source report, stage or commit fixes, or start an automatic review-fix-review loop.",
      "Use `code-review` instead when correctness, security, privacy, data loss, or merge safety is the main question.",
    ],
    entryPoints: [
      {
        label: "Workflow",
        path: "skills/thermobot/SKILL.md",
        description: "Phase routing, structural standards, >= 350-line gate, recursive sweep, and report rules.",
      },
      {
        label: "Report template",
        path: "skills/thermobot/references/report-template.md",
        description: "Report directory layout, README index, finding cards, ledgers, and consistency check.",
      },
      {
        label: "Fix workflow",
        path: "skills/thermobot/references/fix-workflow.md",
        description: "Confirmation, finding dispositions, behavior parity, verification, and Git guardrails.",
      },
      {
        label: "Report checker",
        path: "skills/thermobot/scripts/check_report.py",
        description: "Checks that the index, finding files, counts, recommendation, and ledgers agree.",
      },
      {
        label: "Checker tests",
        path: "skills/thermobot/scripts/test_check_report.py",
        description: "Regression coverage for the report consistency rules.",
      },
      {
        label: "Runtime metadata",
        path: "skills/thermobot/agents/openai.yaml",
        description: "Optional agent runtime metadata for this skill.",
      },
    ],
  },
  {
    slug: "receiving-code-review",
    title: "receiving-code-review",
    category: "Code review follow-up",
    blurb: "Trace findings end to end and resolve them without recursive review loops.",
    lead:
      "An execution-chain-first response workflow that preserves settled intent, enforces compatible dispositions, and bounds post-implementation review.",
    overview:
      "Use this skill after a `code-review` report or equivalent PR feedback. Before assigning dispositions, it reconstructs each problem from its real trigger and entry through guards, control/data/state propagation, persistence and external effects, failure semantics, and terminal impact. It preserves matching Intentional, Disproved, Stale, and Duplicate decisions across generations, blocks fixes when chain or product-authority evidence is incomplete, implements only compatible confirmed actions in the coordinator or through justified delegation, reuses evidence only after checking that it still applies, returns distinct adjacent discoveries as provisional residuals, and allows at most one terminal post-implementation review without automatically consuming its findings. Invocation is explicit-only: a user must invoke `$receiving-code-review`; matching prompts do not activate it automatically.",
    bestFor: [
      "Re-verifying every `F#`, `T#`, and uncovered `A#` against a complete end-to-end execution chain.",
      "Formally challenging incorrect, overstated, or stale review claims with evidence.",
      "Fixing confirmed correctness, security, contract, or test issues with proportionate implementation ownership.",
      "Preserving authoritative product intent unless code, contract, or material evidence changes.",
      "Preserving staged work while keeping new fixes unstaged unless publication is requested.",
    ],
    workflow: [
      "Read the complete source review or normalize unstructured feedback into stable item IDs.",
      "Capture lineage and Git state, establish current EC# execution chains, and assess whether delegation adds material value.",
      "Verify each item against its complete chain and expected-behavior authority, then assign compatible verdict, action, and implementation states.",
      "Implement confirmed fixes in the coordinator or through justified coding delegation with explicit ownership and a no-staging rule.",
      "Use at most one implementation-delta post-review for a generation-0 source, link it as terminal, and return remaining findings without automatic receiving.",
    ],
    outputs: [
      "A validated `receiving-code-review` disposition ledger and resolution report.",
      "Formal challenge cards for disputed source claims.",
      "Auditable EC# execution-chain and semantic-lineage ledgers.",
      "Scoped unstaged fixes for confirmed review findings, plus verification evidence.",
    ],
    guardrails: [
      "Do not blindly apply review feedback.",
      "Do not edit code until intake, item enumeration, and complete-or-blocked EC# reconstruction are recorded.",
      "Choose delegation by risk and execution benefit; coordinator implementation still requires item ownership and current verification evidence.",
      "Do not stage, commit, or mutate the Git index unless the current request explicitly asks for it.",
      "Do not claim resolution until every source item has a disposition and every implemented item has targeted verification.",
      "Do not silently drop or auto-implement distinct verifier discoveries; return them as provisional residual candidates.",
      "Do not auto-fix blocked chains or unconfirmed product choices, and do not start another receiving cycle from the terminal post-review.",
    ],
    entryPoints: [
      {
        label: "Workflow",
        path: "skills/receiving-code-review/SKILL.md",
        description: "Re-review, challenge, implementation ownership, and Git-index preservation rules.",
      },
      {
        label: "Re-review orchestration",
        path: "skills/receiving-code-review/references/re-review-orchestration.md",
        description: "Assessment protocol and specialist re-review guidance.",
      },
      {
        label: "Disposition template",
        path: "skills/receiving-code-review/references/disposition-template.md",
        description: "Canonical receiving-code-review resolution report shape.",
      },
      {
        label: "Disposition validator",
        path: "skills/receiving-code-review/scripts/validate_disposition_report.py",
        description: "Validates execution chains, lineage inheritance, state compatibility, and the one-review budget.",
      },
      {
        label: "Validator tests",
        path: "skills/receiving-code-review/scripts/test_validate_disposition_report.py",
        description: "Regression coverage for chain-first dispositions and bounded follow-up.",
      },
      {
        label: "Runtime metadata",
        path: "skills/receiving-code-review/agents/openai.yaml",
        description: "Optional agent runtime metadata for this skill.",
      },
    ],
  },
  {
    slug: "hack-review",
    title: "hack-review",
    category: "Code review",
    blurb: "Review whether an implementation relies on brittle hack-like shortcuts.",
    lead:
      "A coverage-led audit for structural shortcuts, ownership leaks, masked root causes, and brittle boundary work.",
    overview:
      "Use this skill for an implementation-quality gate. It reviews the declared scope, enumerates distinct hack risks, protects justified exceptions, and records ownership coverage. Without a named scope it prefers staged changes, then the working tree against HEAD. Review-only requests end at the report; authorized repairs continue after the report is preserved. Invocation is explicit-only: a user must invoke `$hack-review`; matching prompts do not activate it automatically.",
    bestFor: [
      "Finding impossible-state fallbacks that hide broken invariants.",
      "Flagging symptom-masking patches that do not address root cause.",
      "Catching duplicate abstractions, hardcoded special cases, and boundary bypasses.",
    ],
    workflow: [
      "Set the review scope; if unspecified, prefer staged changes and otherwise state the working-tree versus HEAD assumption.",
      "Read relevant diffs, requirements, and touched ownership boundaries.",
      "Identify hack-risk patterns and group them into distinct findings.",
      "Write a Markdown report with recommendation, findings, intentional exceptions, and coverage ledger.",
      "Keep the gate aligned with the highest-severity unresolved finding and coverage state.",
    ],
    outputs: [
      "A coverage-led Markdown hack-risk report.",
      "A short terminal summary.",
      "A complete index of findings, intentional exceptions, and uncovered boundaries.",
    ],
    guardrails: [
      "Do not sample large scopes silently.",
      "Do not lower the recommendation below the strongest unresolved finding.",
      "Use `regression-review` instead when the main question is user-visible behavior.",
    ],
    entryPoints: [
      {
        label: "Workflow",
        path: "skills/hack-review/SKILL.md",
        description: "Scope, findings, gate, and report-writing rules.",
      },
      {
        label: "Report template",
        path: "skills/hack-review/references/report-template.md",
        description: "Canonical report sections and coverage ledger shape.",
      },
      {
        label: "Runtime metadata",
        path: "skills/hack-review/agents/openai.yaml",
        description: "Optional agent runtime metadata for this skill.",
      },
    ],
  },
  {
    slug: "receiving-hack-review",
    title: "receiving-hack-review",
    category: "Code review follow-up",
    blurb: "Consume a hack-review report and verify each finding before changing code.",
    lead:
      "A response workflow for turning hack-risk review findings into evidence-backed fixes, challenges, or carry-forward decisions.",
    overview:
      "Use this skill to resolve hack-review reports or equivalent feedback. It verifies current ownership, accounts for findings, intentional exceptions, and coverage gaps, and reconciles stale items individually. Already-authorized fixes continue while real external-boundary guards, source feedback, and unrelated work are preserved. Follow-up review is bounded to affected changes when justified. Invocation is explicit-only: a user must invoke `$receiving-hack-review`; matching prompts do not activate it automatically.",
    bestFor: [
      "Verifying that each hack-risk finding still applies to the current diff.",
      "Fixing ownership problems without mechanically deleting necessary guards.",
      "Closing or carrying forward `Not covered` ownership boundaries.",
    ],
    workflow: [
      "Read the report and requested outcome, preserving the source while enumerating findings, exceptions, and coverage gaps.",
      "Verify current ownership and intent per item; reconcile stale claims without blocking independent confirmed work.",
      "Create a disposition ledger: fix, disprove, narrow, confirm, or carry forward.",
      "Apply already-authorized fixes with focused verification and respect real external-input guards and bounded exceptions.",
      "Report every disposition and open gate item; use follow-up review only when justified, without recursive receiving cycles.",
    ],
    outputs: [
      "A disposition ledger for the entire report.",
      "Evidence-backed code changes for confirmed items.",
      "A summary of disproven, narrowed, intentional, and carried-forward items.",
    ],
    guardrails: [
      "Do not execute the report mechanically.",
      "Preserve existing staged contents; perform Git actions only within the user's specific authorization for this task.",
      "Resolve technical risk with evidence or a narrower fix; ask only for an unresolved user decision or additional scope.",
    ],
    entryPoints: [
      {
        label: "Workflow",
        path: "skills/receiving-hack-review/SKILL.md",
        description: "Disposition ledger and evidence-first response rules.",
      },
      {
        label: "Runtime metadata",
        path: "skills/receiving-hack-review/agents/openai.yaml",
        description: "Optional agent runtime metadata for this skill.",
      },
    ],
  },
  {
    slug: "regression-review",
    title: "regression-review",
    category: "Code review",
    blurb: "Review code changes for user-visible behavioral regressions.",
    lead:
      "A coverage-led audit for broken or degraded user journeys, changed defaults, stale data, and behavior-path changes.",
    overview:
      "Use this skill for a user-visible behavior gate. It separates intended changes from regressions, uses scoped graphs when they clarify paths, and records findings and coverage. Simple paths can use direct traces and output comparisons. Review-only requests end at the report; authorized repairs continue after the report is preserved. Invocation is explicit-only: a user must invoke `$regression-review`; matching prompts do not activate it automatically.",
    bestFor: [
      "Checking whether refactors or feature work broke user-facing flows.",
      "Auditing loading, error, permission, retry, ordering, export, email, or CLI-output changes.",
      "Tracing changed inputs, guards, transforms, and outputs without building a whole-repo call graph.",
      "Producing a review artifact with severity tied to the strongest unresolved finding.",
    ],
    workflow: [
      "Set or infer the review scope and read requirements when available.",
      "Map touched user-visible surfaces before judging behavior.",
      "Trace changed behavior with direct evidence; build scoped graphs when branching, effects, or ownership changes need them.",
      "Compare current behavior against baseline, intent, and user expectations.",
      "Write all distinct findings, not only the top few.",
      "Record intentional visible changes and uncovered surfaces in the coverage ledger.",
    ],
    outputs: [
      "A Markdown regression-review report.",
      "A gate recommendation aligned to findings and coverage.",
      "A complete findings index and coverage ledger, with behavior graph deltas where useful.",
    ],
    guardrails: [
      "Do not silently sample a large review scope.",
      "Do not treat implementation ugliness as a regression unless it changes visible behavior.",
      "Use `hack-review` instead when the main concern is brittle implementation structure.",
    ],
    entryPoints: [
      {
        label: "Workflow",
        path: "skills/regression-review/SKILL.md",
        description: "Scope, user-visible findings, coverage, and gate rules.",
      },
      {
        label: "Report template",
        path: "skills/regression-review/references/report-template.md",
        description: "Canonical report sections and coverage ledger shape.",
      },
      {
        label: "Runtime metadata",
        path: "skills/regression-review/agents/openai.yaml",
        description: "Optional agent runtime metadata for this skill.",
      },
    ],
  },
  {
    slug: "receiving-regression-review",
    title: "receiving-regression-review",
    category: "Code review follow-up",
    blurb: "Consume a regression-review report and verify each finding before changing code.",
    lead:
      "A response workflow for resolving regression-review findings with current evidence and scoped fixes.",
    overview:
      "Use this skill to resolve regression reports or related feedback. It verifies findings, graph evidence, intended changes, and coverage against current behavior and product requirements. It reconciles stale claims per item, continues authorized fixes, and preserves intended behavior and source feedback. Follow-up review is bounded to affected changes when justified. Invocation is explicit-only: a user must invoke `$receiving-regression-review`; matching prompts do not activate it automatically.",
    bestFor: [
      "Re-checking a regression gate against the current diff and baseline.",
      "Reconciling behavior graph deltas with findings and coverage rows.",
      "Fixing only proven user-visible regressions.",
      "Separating real regressions from intentional product changes.",
    ],
    workflow: [
      "Read the report and requested outcome, preserving the source while listing findings, intentional changes, and uncovered surfaces.",
      "Reconcile behavior graph deltas with the current code path and coverage ledger.",
      "Verify current paths and product intent per item; reconcile stale claims without blocking independent fixes.",
      "Create a disposition ledger before editing.",
      "Fix confirmed regressions within existing authorization and run focused plus required verification.",
      "Report every disposition and unresolved gate item; return justified follow-up findings without recursive receiving cycles.",
    ],
    outputs: [
      "A full disposition ledger.",
      "Scoped fixes for confirmed user-visible regressions.",
      "Evidence for challenged, narrowed, intentional, and carried-forward items.",
    ],
    guardrails: [
      "Do not blindly apply review feedback.",
      "Preserve existing staged contents; perform Git actions only within the user's specific authorization for this task.",
      "Do not broaden user-visible behavior while resolving a focused regression finding.",
    ],
    entryPoints: [
      {
        label: "Workflow",
        path: "skills/receiving-regression-review/SKILL.md",
        description: "Disposition ledger and regression-response requirements.",
      },
      {
        label: "Runtime metadata",
        path: "skills/receiving-regression-review/agents/openai.yaml",
        description: "Optional agent runtime metadata for this skill.",
      },
    ],
  },
  {
    slug: "artifact-template-soft-focus-color-haze",
    title: "Soft-Focus Color Haze",
    category: "Image generation",
    blurb: "Create restrained abstract color-haze images with freshly composed layouts.",
    lead:
      "A mode-aware image-generation template for soft, grainy color fields and ambiguous defocused subjects.",
    overview:
      "Use this skill to create new images in the Soft-Focus Color Haze visual language without copying either retained reference's subject or layout. It routes background-only and subject-led requests through separate style references, composes from broad low-frequency color masses, and enforces calm negative space, matte grain, and readable warm-cool separation.",
    bestFor: [
      "Generating full-bleed abstract backgrounds with restrained color movement and quiet low-detail space.",
      "Turning a supplied or named subject into a semi-abstract, defocused color presence.",
      "Creating variants whose placement, crop, flow, and empty-space direction are compositionally distinct.",
      "Maintaining subject-field separation without sharp contours, hard shadows, or literal surface detail.",
    ],
    workflow: [
      "Resolve the canonical background reference and dedicated subject-led style reference from the skill package.",
      "Classify each requested output as background-only or subject-led and keep the two modes independent.",
      "Select exactly one mode-specific style reference and treat it as visual-language evidence rather than an edit target.",
      "For subject-led work, resolve placement first with the user's direction or an explicit randomized composition card.",
      "Generate from broad defocused color volumes, then inspect abstraction, chromatic separation, placement, grain, and reference-layout independence.",
    ],
    outputs: [
      "A newly composed full-bleed image in the Soft-Focus Color Haze visual language.",
      "Background-only images with no implied focal object or recognizable motif.",
      "Subject-led images whose semantic seed remains ambiguous unless legibility is explicitly required.",
      "Compositionally distinct variants when multiple outputs are requested.",
    ],
    guardrails: [
      "Do not copy the retained references' subject, geometry, color coordinates, crop, or spatial arrangement.",
      "Do not pass both template references unless the user explicitly requests a comparison or blend.",
      "Do not build a realistic object and blur it afterward; construct the image from defocused color planes from the outset.",
      "Do not let a subject merge into its field, become instantly literal at thumbnail size, or drift away from its locked placement.",
    ],
    entryPoints: [
      {
        label: "Workflow",
        path: "skills/artifact-template-soft-focus-color-haze/SKILL.md",
        description: "Mode routing, style grammar, placement cards, contrast gates, and visual QA rules.",
      },
      {
        label: "Template metadata",
        path: "skills/artifact-template-soft-focus-color-haze/artifact-template.json",
        description: "Canonical background reference and preview paths.",
      },
      {
        label: "Background reference",
        path: "skills/artifact-template-soft-focus-color-haze/assets/reference.png",
        description: "Style-only reference for background-only generation.",
      },
      {
        label: "Subject reference",
        path: "skills/artifact-template-soft-focus-color-haze/assets/subject-reference.png",
        description: "Style-only reference for subject-led generation.",
      },
      {
        label: "Runtime metadata",
        path: "skills/artifact-template-soft-focus-color-haze/agents/openai.yaml",
        description: "Optional agent runtime metadata for this skill.",
      },
    ],
  },
  {
    slug: "youtube-analysis",
    title: "youtube-analysis",
    category: "YouTube analytics",
    blurb: "Analyze YouTube channels and videos, or source a creator shortlist from a brief, with vidIQ and the YouTube Data API after dependency and credit checks.",
    lead:
      "A YouTube analysis workflow that confirms its data sources are ready and budgets vidIQ credits before spending any.",
    overview:
      "Use this skill when the answer depends on real numbers from specific YouTube channels or videos: sponsored-video post-mortems, creator vetting before a deal, channel audits, competitor comparisons, content breakdowns, comment sentiment, or finding creators who fit a brief. It first works out what the user needs to learn or decide instead of matching the request to a fixed task type, then combines the vidIQ MCP server with the official YouTube Data API v3, keeps bulk data on the free API, reuses paid vidIQ results, and ends in a Markdown report that labels inferences and creator-only data. It works in any MCP-capable agent; the bundled scripts need Python 3.8+. Implicit invocation is enabled: the agent can start it whenever a request depends on real YouTube channel or video data, and users can also invoke `$youtube-analysis` directly. The preflight, credit, and quota gates still run before anything is spent.",
    bestFor: [
      "Post-mortems of sponsored or influencer videos that underperformed, including attribution gaps between comments and backend leads.",
      "Vetting a creator before signing: audience fit, view stability, competing sponsors, and an assumption-labeled signup estimate.",
      "Channel audits, competitor comparisons, video content breakdowns, and comment sentiment.",
      "Sourcing a creator shortlist for a brief: keyword and competitor discovery, batch screening, public contact emails, and a tiered table.",
    ],
    workflow: [
      "Recognize intent: the objective and the decision it feeds, the subjects and their roles, the evidence that could change the answer, spending limits, and the deliverable.",
      "Check that vidIQ is connected (free balance call) and run the YouTube Data API preflight; guide setup for whatever is missing.",
      "Reuse completed vidIQ jobs, then plan paid calls against the live balance or a user-stated cap and confirm expensive plans.",
      "Pull channel baselines, description audits, sponsor scans, and anonymized comment digests with the free API scripts.",
      "When creators must be found, discover channels with a quota-planned keyword matrix and competitor lookup, then batch-screen them against a scorecard from the brief.",
      "Spend credits only on vidIQ-only data such as transcripts, scene timelines, and age-matched view curves.",
      "Compose the analysis modules the evidence calls for and deliver a Markdown report with sources, inferences, gaps, and credits spent.",
    ],
    outputs: [
      "A readiness table covering vidIQ and the YouTube Data API, with setup steps for anything missing.",
      "A vidIQ credit plan with per-call costs, remaining balance, and reset date.",
      "A Markdown report with anonymized commenters, labeled inferences, and a list of data to request from the creator.",
      "A tiered creator shortlist in Markdown and CSV with median views, conflict flags, and public contact emails with their sources.",
    ],
    guardrails: [
      "Do not spend vidIQ credits before checking the balance and budget; stay within any user-stated cap.",
      "Do not ask users to paste API keys into chat, and do not scrape youtube.com with yt-dlp or browser automation.",
      "Do not present demographics inferred from comments as measured data.",
      "Do not guess creator email addresses; list hidden business emails for the user to reveal.",
    ],
    entryPoints: [
      {
        label: "Workflow",
        path: "skills/youtube-analysis/SKILL.md",
        description: "Intent recognition, preflight, credit gate, data collection, analysis, and delivery steps.",
      },
      {
        label: "Setup guide",
        path: "skills/youtube-analysis/references/setup.md",
        description: "vidIQ MCP setup per client and YouTube Data API key storage.",
      },
      {
        label: "Data sources",
        path: "skills/youtube-analysis/references/data-sources.md",
        description: "API vs. vidIQ split, tool costs, per-module credit costs, API quota, and data limits.",
      },
      {
        label: "Analysis modules",
        path: "skills/youtube-analysis/references/analysis-playbooks.md",
        description: "Composable modules for performance, content, audience, funnel, creator fit, forecasting, benchmarking, diagnosis, and creator sourcing.",
      },
      {
        label: "Scripts",
        path: "skills/youtube-analysis/scripts/preflight.py",
        description: "Preflight, credit planning, API fetch, metrics, channel discovery, and screening scripts live alongside this file.",
      },
      {
        label: "Runtime metadata",
        path: "skills/youtube-analysis/agents/openai.yaml",
        description: "Optional agent runtime metadata for this skill.",
      },
    ],
  },
];

export function getSkillBySlug(slug: string) {
  return SKILLS.find((skill) => skill.slug === slug);
}

export function getSkillNeighbors(slug: string) {
  const index = SKILLS.findIndex((skill) => skill.slug === slug);

  return {
    previous: index > 0 ? SKILLS[index - 1] : undefined,
    next: index >= 0 && index < SKILLS.length - 1 ? SKILLS[index + 1] : undefined,
  };
}
