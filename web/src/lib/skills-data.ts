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
      "Use this skill for non-trivial multi-step work that needs coordinated parallel or dependent workstreams, or to hand a self-contained piece of work off to its own session. After explicit invocation, the root parent builds a task and decision graph, assigns one owner per material decision domain and write boundary, picks a local, subagent, or durable sub-task substrate per node, writes self-contained briefs for user-requested sub-task sessions that keep each one a leaf or appoint it a bounded sub-root coordinating its own piece, appoints bounded subplanners only for independently decomposable subtrees, uses owned single-writer ephemeral documents when hierarchy or context handoffs need shared memory, schedules ready work event by event, routes conflicts, and retains final integration and cleanup ownership. Invocation is explicit-only: a user invokes `$multitask-coordinator`, or a durable sub-task brief names it to appoint a bounded sub-root; matching prompts do not activate it automatically.",
    bestFor: [
      "Coordinating parallel and dependent work through an explicit task and decision graph.",
      "Delegating exclusive decision domains to recursive subplanners with bounded capacity and scope.",
      "Handing self-contained work off to durable sub-task sessions with complete briefs, leaf or bounded sub-root roles, isolated branches, and user-held merge gates.",
      "Sharing accepted decisions and handoffs through owned, single-writer ephemeral documents when needed.",
      "Preventing decision split-brain, stale contracts, and overlapping writes in large repositories or migrations.",
      "Keeping healthy workers uninterrupted while accepted results unlock dependent work.",
      "Auditing hierarchical orchestration for ownership drift, uncontrolled recursion, contention, or verification gaps.",
    ],
    workflow: [
      "Frame the root specification within existing authorization, then read applicable rules and dirty state before dispatching writers.",
      "Map affected existing capabilities and their interactions into root acceptance before freezing contracts; explore unresolved boundaries without assuming a mode split or ownership change.",
      "Build a task and decision graph with dependencies, owners, execution substrates, stable inputs, scopes, evidence, and acceptance criteria.",
      "Keep nodes whose results the run needs local or in subagents; start a durable sub-task session only for user-requested work with its own deliverable, after checking its premise, choosing an isolated workspace on a base that contains its inputs, and keeping it a leaf unless its piece is independently decomposable enough to run as a bounded sub-root.",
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
      "Self-contained durable sub-task briefs carrying the sub-task's role, frozen decisions, boundaries, done criteria, checks, and the expected report.",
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
      "Keep a bounded sub-root inside its brief's write boundary and granted decision domains, with its own shared memory and no sessions the user did not ask for.",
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
        description: "When to run a node as its own session, plus premise checks, leaf or sub-root role choice, brief contents, workspace and base choice, coordination, merge gates, and how an appointed sub-root runs its piece.",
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
      "Use this skill when the desired deliverable or phase is an inspectable, editable plan workspace, architecture and tradeoff synthesis, or structured build handoff. It initializes a plan directory (`docs/plans/<YYYY-MM-DD>-<slug>/plan.md`) with zero empty boilerplate, scales progressively on demand into `research.md`, `design.md`, `decisions.md`, `tasks/<shard>.md`, and `grill-me/`, and validates headings, placeholders, relative links, and artifact indexing before handoff. Before a todo introduces something new, research searches the repository, standard library, and declared dependencies by concept and records the reuse decision, which takes over the planning side of the former `reduce-reinvention` skill. Planning-only requests stop before implementation; plan-and-build requests continue within existing authorization without introducing a redundant approval gate.",
    bestFor: [
      "Planning multi-file implementation, architecture, routing, data-flow, or tradeoff-heavy work in a self-contained plan directory.",
      "Keeping `plan.md` concise for review while offloading deep traces (`research.md`), contracts/diagrams (`design.md`), and tradeoffs (`decisions.md`) on demand.",
      "Splitting phased or parallel execution into disjoint `tasks/<shard>.md` specs for selective approval or subagent handoff.",
      "Checking for existing code, standard-library features, or declared dependencies before a todo builds something new, and recording whether to adopt, adapt, extend, or build.",
      "Colocating `grill-me` sessions inside `<plan-dir>/grill-me/` or archiving external planning-ready outcomes into the plan workspace.",
      "Holding a strict read-only boundary around project files during planning-only work, or building approved todos and shards within existing authorization.",
    ],
    workflow: [
      "Resolve whether the phase is planning-only or already authorizes implementation, then initialize or reuse `<plan-dir>/plan.md` and cite its path.",
      "Perform proportionate read-only research, including a search by concept for reusable assets before any todo introduces something new, and keep `plan.md` focused on scope, code references, todos with their reuse decisions, validation, and approval state.",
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
    blurb: "Persist introduced-bug and user-visible regression reports, then recognize repair intent.",
    lead:
      "A two-phase local-diff reviewer for introduced bugs and user-visible regressions, with durable report directories and low-friction, report-scoped repair.",
    overview:
      "Use this skill for a defect-first Bugbot workflow over local branch, commit-range, or uncommitted changes; it replaces the former `regression-review` and `receiving-regression-review` skills. Detection records a review snapshot (flagging unreviewed branch commits outside uncommitted or staged-only scans), partitions large multi-subsystem diffs with out-of-diff sweeps, applies matching invariant candidate lenses, and traces affected behavior contracts through state transitions, intermediate outcomes, and causally relevant dependencies. The sweep records every plausible candidate, uncertain ones included, before a separate finding bar decides what is reported, dismissed with evidence, or left as a named gap. User-visible regressions count as bugs: every touched visible surface gets a ledger row, refactors are checked for source, guard, and output parity, scoped behavior graphs record baseline-versus-after deltas when they clarify a path, and product decisions backed by a source outside the diff are recorded as intentional changes. Completion accounts for both changed areas and affected behaviors, with concrete exclusion evidence for important dismissed candidates—including non-normal exit paths and all codebase writers for shared or unkeyed mutable state—and explicit gaps for material unresolved assumptions. Every verified production bug is persisted in a unique report directory (an entry README with the findings index, one file per finding, and separate coverage and evidence files); that directory is its only detection-time write. Each finding is rated `high`, `medium`, or `low` by the harm shipping it would do, with the deciding facts stated, and the recommendation follows from those levels. Repair intent is resolved from the full conversation, including an initial request to review and fix. After persistence, continue authorized repairs without another approval round; review-only requests stop at the report. Clear repair intent with no narrower scope selects all unresolved findings in the latest unambiguous report, while semantic references can select a subset; legacy `regression-review` reports and explicitly handed-over PR feedback are also accepted. Repair verifies current inputs, guards, outputs, and intended product changes before restoring older behavior and gives every finding, touched intentional change, and open surface a disposition. Each repair records a pre-repair snapshot so a later `repair delta` review can scan only what the repair changed. Run targeted and required checks without silently fixing distinct new findings or mutating Git publication state.",
    bestFor: [
      "Reviewing current branch work against an explicit base, merge target, or repository default branch.",
      "Reviewing an explicit commit range or staged, unstaged, and untracked local changes against HEAD.",
      "Catching user-visible regressions in journeys, defaults, loading, error, permission, and session behavior, and outputs while separating intended product changes.",
      "Producing an uncapped durable report, then repairing all or selected findings from contextually recognized intent.",
    ],
    workflow: [
      "Resolve the branch, commit-range, uncommitted, or repair-delta change set and record the reviewed HEAD, baseline, inventory, change-set fingerprint, and any unreviewed branch commits outside the scan.",
      "Derive affected behavior contracts from changed hunks and untracked files, partitioning large diffs into behavior groups and applying matching invariant candidate lenses.",
      "Inventory every touched user-visible surface, compare baseline and after-change inputs, guards, transforms, and outputs (with scoped behavior graphs where they clarify the path), and record intended product changes with their source.",
      "Trace intermediate outcomes and failure paths through causally relevant dependencies and out-of-diff shared writers; add newly exposed risks and de-duplicate by root cause.",
      "Require concrete exclusion evidence for important dismissed candidates (including universal exclusion on shared mutable state) and account for changed areas and affected behaviors before declaring completion.",
      "Write every distinct verified finding to a unique report directory with stable report-local IDs, one file per finding, coverage, evidence, and a recommendation.",
      "After report persistence, apply existing repair authorization from the initial request or later conversation, reverify the selected findings, give every finding and open surface a disposition, and run targeted plus required checks without unnecessary repetition.",
    ],
    outputs: [
      "A durable report directory with one file per introduced production bug or user-visible regression, a complete findings index, and separate coverage and evidence files.",
      "An explicit clean report when a complete review finds no bugs, or an incomplete report with exact coverage gaps.",
      "A Markdown repair summary with a disposition ledger for every finding and open surface, verification, and remaining unconfirmed issues.",
    ],
    guardrails: [
      "During detection, write only the report artifact; do not edit reviewed source files or Git state.",
      "Start fresh detection for Bugbot requests; implicit routing exists for report follow-ups, not generic code review.",
      "Resolve repair intent from current and prior user instructions, preserve review-only scope, and ask only when intent, report, or finding scope remains materially unclear.",
      "Do not cap findings or stop after the highest-severity or easiest bugs.",
      "Do not widen the recursive frontier beyond paths causally connected to the reviewed change.",
      "Do not call a deliberate product change a regression, do not restore old behavior merely to silence the report, and do not stack forward patches on a mechanism generating second-order regressions—revert or simplify and verify with `repair delta`.",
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
        description: "Candidate lenses for stateful, async, queue, timeout, fallback, and capability-boundary changes, with checks for settling a lens hit.",
      },
      {
        label: "Visible behavior",
        path: "skills/bugbot/references/visible-behavior.md",
        description: "User-visible surfaces, behavior graph deltas, refactor parity, intentional changes, and their resolution.",
      },
      {
        label: "Report template",
        path: "skills/bugbot/references/report-template.md",
        description: "Report directory layout, README index, finding files, coverage ledger, evidence, and pre-handoff consistency check.",
      },
      {
        label: "Fix workflow",
        path: "skills/bugbot/references/fix-workflow.md",
        description: "Source validation, disposition ledger, scoped repair, anti-snowball convergence gate, verification, and `repair delta` handoff rules.",
      },
      {
        label: "Runtime metadata",
        path: "skills/bugbot/agents/openai.yaml",
        description: "Optional agent runtime metadata for this skill.",
      },
    ],
  },
  {
    slug: "thermobot",
    title: "thermobot",
    category: "Code review",
    blurb: "Write harsh structural and hack-like shortcut reports and resolve the findings you approve.",
    lead:
      "A two-phase structural quality gate: a strict persisted review, then report-scoped, behavior-preserving repair in the same skill.",
    overview:
      "Use this skill for strict maintainability review; it replaces the former `thermo-review`, `receiving-thermo-review`, `hack-review`, and `receiving-hack-review` skills and takes over the review side of the former `reduce-reinvention` skill. Review resolves the requested scope (including branch-base resolution, snapshot identity, and notices for unreviewed commits or unstaged work outside narrower scans), sweeps a recursive candidate frontier with exhaustive caller and owner checks, recording every plausible candidate before deciding which are findings (and marking any `Not covered` area `Incomplete`), treats `>= 350` lines in maintained source as a trigger for cohesion, dependency, and ownership diagnosis, applies shortcut lenses that compare where an invariant or boundary is owned with where the change absorbs or places it (impossible-state fallbacks, masked root causes, parallel abstractions, hardcoded special cases, boundary bypasses, shared-layer pollution where business or feature logic leaks into shared files or common logic, hidden temporal coupling, write-then-fix-up flows), applies reuse lenses (search the repository, standard library, and declared dependencies for the incumbent, optionally with a bundled diff-focused reinvention scan; classify the duplicate; keep justified divergence), records bounded intentional exceptions separately, and persists every distinct finding in a unique report directory (an entry README, one file per finding, and separate ledgers kept consistent by a bundled checker); that directory is review's only write. Fix checks snapshot drift, reads only the report files the selected findings need, verifies each against current code and its current invariant owner, protects bounded intentional exceptions, pushes back on stale, incorrect, or shared-layer-polluting claims, applies the smallest cohesive behavior-preserving repair without wrong-layer workarounds or leaking feature code into shared files, and verifies behavior parity with honest direct test-coverage reporting (including `0%`) before returning a disposition ledger that accounts for every finding. A request to review and fix continues into repair once the report is persisted, and a later message with clear intent to act on an identifiable Thermobot report (or a legacy `hack-review` report) starts the fix phase without a separate receiving skill. Fresh structural reviews require an explicit `$thermobot` or Thermobot request; implicit invocation exists solely to recognize follow-up repair intent on a Thermobot report and never auto-triggers fresh reviews on generic prompts.",
    bestFor: [
      "Reviewing whether a diff makes the implementation more tangled, oversized, indirect, or hard to extend.",
      "Finding missed code-judo simplifications, cohesive responsibility splits, canonical-ownership moves, and clearer type boundaries.",
      "Catching hack-like shortcuts that hide a broken invariant, duplicate an existing owner, reach around a shared boundary, or leak business logic into shared files or common logic.",
      "Catching code that reinvents what the repository, standard library, or declared dependencies already provide, while keeping divergence that encodes different domain knowledge.",
      "Producing a report directory that stays navigable on large reviews, then resolving all or selected findings through verified fixes, evidence-backed waivers, or carry-forward decisions.",
    ],
    workflow: [
      "Set the review scope and baseline (including branch-base resolution, snapshot identity, and notices for unreviewed commits or unstaged work outside narrower scans), preferring staged changes, then the working tree plus untracked files, when the user does not name a scope.",
      "Inventory changed files and line counts; for >= 350-line maintained-source candidates, map responsibilities, dependency seams, and canonical owners.",
      "Seed a recursive candidate frontier from file growth, branches, helpers, abstractions, types, ownership boundaries, orchestration, tests, and duplicated blocks, then trace each candidate inward and outward across callers and owners.",
      "Apply shortcut lenses to new fallbacks, guards, retries, special cases, helpers, boundary bypasses, and feature logic placed into shared files or common logic, separating bounded intentional exceptions and explicit composition roots from ownership drift.",
      "Apply reuse lenses to new helpers, wrappers, services, and adapters: search for the incumbent by concept (optionally with the diff-focused reinvention scan), classify any duplicate, and record justified divergence as reviewed.",
      "Add newly exposed candidates until the frontier reaches a fixed point, or mark any `Not covered` area explicitly and set the report `Incomplete`.",
      "Persist a unique report directory (README index, one file per finding, coverage and file ledgers) and confirm its consistency with the bundled checker.",
      "When repair is authorized, check snapshot drift, read only the selected findings' files, reverify them against the current invariant owner, protect bounded intentional exceptions, push back on stale, incorrect, or shared-layer-polluting claims, apply cohesive behavior-preserving fixes without wrong-layer workarounds or leaking feature code into shared files, verify behavior parity with honest direct test-coverage reporting (including 0%), and recommend a bounded fresh-context delta re-scan for untested stateful or concurrency refactors.",
    ],
    outputs: [
      "A report directory: an entry README with the findings index and gate recommendation, one file per finding, and separate coverage and file ledgers.",
      "A short summary with the report directory, recommendation, completion status, severity counts, and top structural risks.",
      "After repair, a disposition ledger for every finding with behavior-parity status, verification results, and the remaining gate status.",
    ],
    guardrails: [
      "Keep the review phase read-only apart from its report; repair only within the user's authorization.",
      "Start fresh structural reviews only for explicit `$thermobot` or Thermobot requests; implicit invocation exists solely for follow-up intent on an identifiable Thermobot report, not generic code reviews.",
      "Do not treat passing tests as proof that the implementation is structurally sound.",
      "Do not accept dense formatting, arbitrary relocation, wrong-layer workarounds, feature code parked in shared files, or another count-only tactic as a structural or >= 350-line remedy.",
      "Do not hide user-visible behavior changes behind structural cleanup, and report direct test coverage honestly (including 0%).",
      "Do not rewrite the source report, stage or commit fixes, or start an automatic review-fix-review loop.",
      "Do not remove a fallback or guard before verifying its owner; one that protects a real external, legacy, or compatibility boundary stays.",
      "Use `bugbot` instead when correctness, security, data loss, or user-visible regressions are the main question.",
    ],
    entryPoints: [
      {
        label: "Workflow",
        path: "skills/thermobot/SKILL.md",
        description: "Phase routing, structural standards, >= 350-line gate, recursive sweep, and report rules.",
      },
      {
        label: "Shortcut lenses",
        path: "skills/thermobot/references/shortcut-lenses.md",
        description: "Hack-like shortcut lenses, ownership alignment, intentional exceptions, and shortcut repair rules.",
      },
      {
        label: "Reuse lenses",
        path: "skills/thermobot/references/reuse-lenses.md",
        description: "Incumbent search, duplicate classification, the divergence test, severity, and reuse remedies.",
      },
      {
        label: "Report template",
        path: "skills/thermobot/references/report-template.md",
        description: "Report directory layout, README index, finding cards, ledgers, and consistency check.",
      },
      {
        label: "Fix workflow",
        path: "skills/thermobot/references/fix-workflow.md",
        description: "Source validation, dispositions for every finding, behavior parity, verification, and Git guardrails.",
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
        label: "Reinvention scan",
        path: "skills/thermobot/scripts/reinvention_audit.py",
        description: "Read-only duplicate and reinvention signal scan, narrowed to changed files with `--focus`.",
      },
      {
        label: "Scan tests",
        path: "skills/thermobot/scripts/test_reinvention_audit.py",
        description: "Regression coverage for focus filtering and path normalization in the reinvention scan.",
      },
      {
        label: "Runtime metadata",
        path: "skills/thermobot/agents/openai.yaml",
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
    slug: "high-fidelity-prototype",
    title: "High Fidelity Prototype",
    category: "Interaction design",
    blurb: "Turn a brief, design reference, or existing interface into a prototype you can try and replay.",
    lead:
      "Try a proposed interaction at its intended size, from the first action through the result and any retry.",
    overview:
      "What happens if the time you picked disappears while you book? Try another slot and see whether your notes survive. The skill builds that kind of interaction with real controls and simulated responses, then checks the result against the design or the existing product.",
    bestFor: [
      "Exploring a new flow from a brief, design file, or recording.",
      "Trying a change to an existing screen while keeping its shortcuts, drafts, and other actions working.",
      "Checking motion, focus, or window behavior in the environment where people will use it.",
    ],
    workflow: [
      "Choose a design prototype, web renderer, or native app based on what the reviewer needs to judge.",
      "Run the existing interaction or establish one representative scene from the brief.",
      "Connect the controls to shared state and simulate external requests at the service boundary.",
      "Exercise the flow, interrupt it, and replay it at the target size.",
    ],
    outputs: [
      "The requested prototype with editable source and instructions for opening and replaying it.",
      "A short account of what was reused, adapted, simulated, and verified.",
    ],
    guardrails: [
      "Keep demo controls separate from the proposed interface and test data separate from live accounts.",
      "Use the target platform to verify system behavior such as window activation or keyboard focus.",
    ],
    entryPoints: [
      {
        label: "Prototype workflow",
        path: "skills/high-fidelity-prototype/SKILL.md",
        description: "Choose a medium, build a coherent interaction, and verify the result.",
      },
      {
        label: "Native prototypes",
        path: "skills/high-fidelity-prototype/references/native-prototypes.md",
        description: "Isolate the runtime and test desktop windows, mobile input, and motion.",
      },
    ],
  },
  {
    slug: "product-motion-film",
    title: "Product Motion Film",
    category: "Motion design",
    blurb: "Turn a real product interaction into a launch film with original motion, typography, and sound.",
    lead:
      "Build a story around the moment a product changes something for its user. Follow it from the first storyboard to a finished cut with sound.",
    overview:
      "A voice memo becomes a linked note. An edit on a drawing updates every view. Start with a change the audience can see, then decide where to move the camera, when to hold still, and which sounds help the action read. Use working software, source code, recordings, product assets, or a brief. For an existing film, compare the cuts at normal speed and trace distracting motion or mistimed cues to their source.",
    bestFor: [
      "Launching a product or showing one feature in a short film.",
      "Reconstructing an interaction from a working product while preserving its actual behavior.",
      "Reworking a flat sequence, a drifting window, an obscured caption, or a mistimed sound cue.",
    ],
    workflow: [
      "Choose the result the viewer needs to see and verify the steps that produce it.",
      "Try different openings and endings. Design each hero shot around what leads into it and what the next action needs.",
      "Play the hardest sequence with its soundtrack. Keep the simplest treatment that makes the discovery memorable.",
      "Choose type for the interface, titles, and captions in context. Sample any caption highlights from the product palette.",
      "Animate the action inside a stable frame. Match position and speed when an object crosses a cut.",
      "Watch the full export at normal speed, review it muted, and check the encoded picture and sound before delivery.",
    ],
    outputs: [
      "A shot-by-shot storyboard or a finished film with an editable project and rebuild instructions.",
      "Caption files, a clean cut, or a side-by-side comparison when requested.",
      "Timecoded review notes and measurements for the passages checked.",
    ],
    guardrails: [
      "Build each concept from the product. Leave the previous film’s opening, palette, and pacing open to change.",
      "Label simulated states and compressed waits. Keep private data and live transactions out of demonstrations.",
      "Check camera and container motion together while letting typing, selection, and other feedback continue.",
    ],
    entryPoints: [
      {
        label: "Film direction",
        path: "skills/product-motion-film/SKILL.md",
        description: "Plan the demonstration, produce the edit, and review the deliverables.",
      },
      {
        label: "Hero shots",
        path: "skills/product-motion-film/references/hero-shots.md",
        description: "Develop a striking image from the action in each scene and replay both handoffs at normal speed.",
      },
      {
        label: "Type and color",
        path: "skills/product-motion-film/references/brand.md",
        description: "Compare typefaces in the shot and choose legible, product-specific caption colors.",
      },
      {
        label: "Local production",
        path: "skills/product-motion-film/references/studio.md",
        description: "Set up the optional renderer, mix sound, and export captioned and clean versions.",
      },
      {
        label: "Stable windows and cards",
        path: "skills/product-motion-film/references/holds.md",
        description: "Check the projected corners and track fixed details in the encoded film.",
      },
      {
        label: "Whole-film review",
        path: "skills/product-motion-film/references/whole-film.md",
        description: "Compare full cuts at normal speed and line up equivalent actions for closer inspection.",
      },
      {
        label: "Review scripts",
        path: "skills/product-motion-film/scripts/",
        description: "Measure frame changes, caption contrast, movement during holds, and audio timing.",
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
  {
    slug: "codex-astra-delegation",
    title: "codex-astra-delegation",
    category: "Agent coordination",
    blurb: "Orchestrate Antigravity subtasks across Carbon or Neon root dispatch, Neon shepherds, Rex-hosted Codex CLI full/fast lanes with concurrency capping and diff summaries, and tier-pinned review.",
    lead:
      "A four-role Antigravity delegation workflow pairing Carbon or Neon root architecture and tier-pinned review gates with Neon shepherds driving Codex CLI inside Rex blocks under active concurrency caps, tiered fast/full lanes, and live diff summaries.",
    overview:
      "Use this skill when coordinating parallel, durable, or bounded engineering subtasks from Antigravity across `/swarm` or `$multitask-coordinator` while delegating execution to official unmodified Codex CLI (default `gpt-6.3-astra`, configurable via `CODEX_ASTRA_MODEL`) inside daemon-backed Rex terminal blocks. It pairs `$multitask-coordinator`'s subtask discipline with tiered `--lane fast` (low-overhead single-shard execution defaulting `--effort high`) and `--lane full` modes, a file-locked active concurrency cap (`--max-concurrent`, default `3` for Pro subscriptions), bounded turn-level `diff_summary` and copy-paste `inspect_hints`, decoupled `preflight` warnings vs. blockers, real-time `$thermobot` `thermo_pulse` drift steering, and tier-pinned fresh review (Carbon High for default semantic or `$bugbot`; Neon High exclusively for `$thermobot`).",
    bestFor: [
      "Delegating Codex CLI execution into daemon-backed Rex terminal windows across `--lane fast` (synchronous) and `--lane full` (always defaulting Codex to `--effort high`, setting other efforts only when explicitly specified by the user, and driving hard problems with `Carbon High`) with bounded `diff_summary` and `inspect_hints`.",
      "Running parallel `/swarm` shards or `$multitask-coordinator` user-governed durable `leaf` and `bounded sub-root` worktrees with active subscription-safe concurrency capping (`--max-concurrent`), versioned contracts, writer-stop confirmation, and `refs/heads/...` merge gates.",
      "Pairing subtasks with tier-pinned fresh review (`Carbon High` for default semantic and `$bugbot` defect detection; `Neon High` exclusively for `$thermobot` structural review).",
      "Consolidating dual-gate (`$thermobot` + `$bugbot`) blocking findings into warm `codex exec resume` rework turns without polluting Git history with `tmp/reviews/`.",
    ],
    workflow: [
      "Inspect dirty state, freeze shared contracts at the Root Dispatcher (Carbon High or Neon), and isolate each subtask into a `workspace:\"share\"` checkout or dedicated `git worktree` branch using functional domain worker names.",
      "Run `codex_astra_delegate.py preflight` inside the Neon shepherd to verify Rex Server connectivity, `codex` CLI health, read-only auth mode, active concurrency slots, and baseline Git `HEAD` (treating `models_cache.json` drift as non-blocking warnings unless `--strict-model-cache` is passed).",
      "Execute `codex_astra_delegate.py run` synchronously in `--lane fast` or detached in `--lane full` (default `--effort high`, setting other efforts only if explicitly specified by the user, while routing hard problems to `Carbon High`) under `--max-concurrent` leasing, monitor lean `watch` heartbeats + `thermo_pulse`, and steer drift mid-flight via `steer` or branch via `fork`.",
      "Verify `git_boundary.ok` and local sanity checks; escalate `BLOCKED` immediately on hard quota, auth, or contract failures instead of silently authoring substitute code in Neon.",
      "Dispatch tier-pinned fresh read-only reviewers (`gemini-4-carbon-high` for default semantic or `$bugbot`—routing Neon roots via `/swarm` or user-authorized `agentapi` rather than `invoke_subagent`; `gemini-4-neon-high` exclusively for `$thermobot`).",
      "Consolidate verified blocking regressions into at most two `codex_astra_delegate.py resume --effort high` rounds (each recording non-destructive `pre_rework_tree_sha` -> `post_rework_tree_sha` snapshots and `rework_convergence` widening checks, enforcing `Diff: repair delta` on re-review, and reverting/simplifying instead of stacking patches on second-order regressions), exclude `tmp/reviews/` from commits, and integrate on evidence.",
    ],
    outputs: [
      "File-backed preflight, run, and round-isolated rework manifests (`result.json`, `events.jsonl`, `last_message.json`) with warm `session_id` tracking.",
      "Schema-validated executor reports detailing changed paths, verification command outcomes, decision gaps, and residual risks.",
      "Tier-pinned fresh review verdicts (including immutable `tmp/reviews/` `bb-*` or `tb-*` reports when `$bugbot` or `$thermobot` is active) separated from source commits.",
      "Verified subtask commits on isolated worktree or share branches ready for Root inspection and user-governed integration.",
    ],
    guardrails: [
      "Name Antigravity swarm workers and subagents strictly by functional domain role (such as `billing-shepherd`), never after external tools or vendors (`codex-*`, `astra-*`, `openai-*`).",
      "Never run `$thermobot` on Carbon or `$bugbot` / default semantic review on Neon; honor strict `Neon High` vs. `Carbon High` reviewer pinning.",
      "Never allow Astra to commit, switch branches, or mutate Git `HEAD`, never stage `tmp/reviews/`, and honor active `--max-concurrent` subscription limits and official unmodified CLI boundaries.",
      "Never let Neon silently write substitute business logic when Codex CLI fails or runs out of quota; report `BLOCKED` to the Root Dispatcher and cap rework at two `resume` rounds.",
    ],
    entryPoints: [
      {
        label: "Workflow",
        path: "skills/codex-astra-delegation/SKILL.md",
        description: "Four-role architecture (`Carbon High` driving hard problems, Codex defaulting to `high`), fast/full lanes, CLI usage, reviewer pinning, and pitfalls.",
      },
      {
        label: "Substrate playbooks",
        path: "skills/codex-astra-delegation/references/substrate-playbooks.md",
        description: "Concrete wiring for `/swarm` boards, `$multitask-coordinator` subagents, and `agentapi` durable worktrees.",
      },
      {
        label: "Brief & review contracts",
        path: "skills/codex-astra-delegation/references/brief-and-review-contracts.md",
        description: "Self-contained templates for Shepherd briefs, Astra prompts, consolidated rework, and tier-pinned reviewers.",
      },
      {
        label: "Executor report schema",
        path: "skills/codex-astra-delegation/assets/executor_report.schema.json",
        description: "Strict JSON Schema enforced via `codex exec --output-schema`.",
      },
      {
        label: "Delegation CLI",
        path: "skills/codex-astra-delegation/scripts/codex_astra_delegate.py",
        description: "Stdlib `uv run` wrapper (`preflight`, `run --detach`, `watch`, `pulse`, `steer`, `resume`, `fork`, `inspect`) hosting Codex runs in Rex blocks with active concurrency capping, fast/full lanes, bounded diff summaries, and real-time `thermo_pulse` telemetry.",
      },
      {
        label: "Runtime metadata",
        path: "skills/codex-astra-delegation/agents/openai.yaml",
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
