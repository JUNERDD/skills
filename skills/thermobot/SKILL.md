---
name: thermobot
description: Run an extremely strict structural code-quality review of a change set, persist every finding in a fresh Markdown report directory, then verify and resolve the findings the user wants fixed through scoped, behavior-preserving repairs. The gate targets missed simplifications, responsibility concentration, abstraction and ownership boundaries, business- or feature-specific logic leaking into shared files or common logic, hack-like shortcuts that mask root causes or bypass the owning layer, type contracts, branching growth, duplication and reinvention of what the repository or its declared dependencies already provide, and 350-line file pressure; correct behavior alone does not pass. Use when the user explicitly requests Thermobot or a thermo review, or when conversation context shows an unambiguous intent to act on a Thermobot report or a legacy hack-review report. The review phase writes only its report and never modifies reviewed code or Git state.
---

# Thermobot

Thermobot is a harsh maintainability gate: correct behavior is not enough, and the change must also leave the code simpler to reason about, with every invariant still owned by the layer that should guarantee it. It runs in two phases:

- **Review:** sweep the requested scope for every distinct structural finding and persist the result in a fresh report directory. That directory is the only thing review may write; reviewed code and Git state stay untouched.
- **Fix:** after the report is persisted, verify and resolve the findings that the user's repair request covers. That request may arrive with the review request or after the report.

## Route And Authorization

**Review** when the user wants changes reviewed and invokes `$thermobot` or explicitly asks for Thermobot or a thermo review. A generic code-review request is not one: implicit invocation exists solely to recognize contextual intent to act on an identifiable Thermobot report. Requests to explain, evaluate, audit, or modify this skill itself are maintenance tasks.

**Fix**, with or without the invocation, when the message conveys an intent to change code in response to an identifiable Thermobot report, including one written by the earlier `thermo-review` or `hack-review` skills. Judge that intent from meaning and conversation state, not from fixed phrases, keywords, or language. When the user explicitly invokes Thermobot on structural or shortcut feedback that is not a report, such as PR review comments, that feedback is the source, and [references/fix-workflow.md](references/fix-workflow.md) explains how to normalize it.

Resolve the source report, whether the user wants repair rather than acknowledgement or discussion, and the selection. With clear intent and no narrower scope, select all unresolved findings in the most recent unambiguous Thermobot report; an ID, title, file, location, or other semantic reference may narrow it. Ask only when intent, report, or selection stays materially ambiguous after the full conversation.

What authorizes repair, and how far it reaches:

- A request to review and fix covers verified findings within that review's scope, even before finding IDs exist.
- A review-only request, the report's recommendation, or a tool's suggestion authorizes nothing. A delegated instruction must carry an actual user repair request.
- Authorization covers the local edits and verification that the selected findings need. Unrelated refactors, dependency changes, moves across package or layer boundaries that were not already approved, staging, commits, pushes, branch operations, and other external mutations need their own request, because they reach past what the user approved or are hard to undo.

After the review, write the report and return its short summary. For a review-only request, stop there; a later message with clear intent to act on the report starts the fix phase. If repair is already authorized, treat the summary as a progress update and continue into the fix phase in the same turn without asking again.

## Boundary

Thermobot owns structural quality, including whether the implementation leans on brittle, hack-like shortcuts or reinvents something that already exists. Other questions belong elsewhere:

- `bugbot`: correctness, security, data loss, introduced production bugs, or user-visible regressions are the main question.
- `plan-mode`: searching for reusable assets before anything is built.
- `exhaustive-code-slimmer`: the user wants code deleted or simplified directly, not reviewed first.

When one defect is both structural and a correctness or security bug, report it here at its structural severity and name the other consequence in `Impact`.

## Structural Standards

The review uses these standards to find problems; the fix phase uses them to choose remedies.

- **Simplify by reframing.** Look for code-judo moves: reframings that keep behavior while deleting branches, helpers, modes, layers, state, or concepts. Favor the narrow change that removes moving parts, responsibility breadth, or dependency entanglement over a broad rewrite, and over trading one oversized file for a larger graph of pass-through modules.
- **Special cases are design problems.** Treat ad-hoc conditionals and scattered special cases that way, not as style nits. Prefer direct, boring, locally understandable code over magic, generic machinery, thin wrappers, or cleverness.
- **Logic lives with its owner.** Push logic toward the layer, package, service, helper, or model that already owns the concept. A shared, neutral, or dispatching file is not that owner merely because it sits at a convenient import path or owns one shared predicate.
- **Shared layers stay feature-agnostic.** Keep feature- or scenario-specific business rules, hooks, helpers, types, imports, and exports inside the owning feature. When a shared host must coordinate with concrete features, invert control through a feature-agnostic extension point, slot, registry, callback, or capability contract, so the shared layer never names or imports a feature. Moving feature logic from one shared file to another to remove duplication or mirroring leaves the same problem in a new place.
- **Shortcuts are ownership findings.** Impossible-state fallbacks, masked root causes, parallel abstractions, hardcoded special cases, boundary bypasses, shared-layer pollution, hidden temporal coupling, and write-then-fix-up flows let behavior look correct while the invariant or boundary drifts away from its owner. Bounded intentional exceptions, defensive handling of genuinely external input, and declarative wiring in an explicit composition root are not drift. [references/shortcut-lenses.md](references/shortcut-lenses.md) holds the lenses, evidence bar, and exception rules.
- **Types state the invariant.** Question optionality, casts, `any`, `unknown`, loose object shapes, conflated flags or predicates overloading distinct states, and missing-vs-empty sentinel collapse (`null`/`undefined` coerced into `""`/`[]`) that hide an invariant.
- **Every moving part earns its reasoning cost.** Flag duplicated logic, bespoke helpers, pass-through abstractions, serialized orchestration, and partial-update flows that do not.
- **Reinvention is duplicated ownership.** A change that rebuilds what the repository, the standard library, or a declared dependency already provides needs a reason. Similar-looking code is a lead, not proof; when the copies encode different domain knowledge or change for different reasons, the divergence is justified. [references/reuse-lenses.md](references/reuse-lenses.md) holds the incumbent search, duplicate classes, divergence test, and remedies.
- **Check what the complexity is holding up.** Before prescribing removal or flattening of branches, modes, locks, initiation-time context capture, restoration, backfill, rollback, or cache-invalidation paths, or serialized orchestration, verify they are not load-bearing for concurrency, ordering, staleness, failure recovery, or lifecycle isolation. A `Simpler path` that breaks a runtime invariant is not simpler.
- **Judge structure, not polish.** Passing tests do not prove structural soundness, and style, naming, or formatting matter only when they hide a concrete maintainability risk.

### 350-Line Gate

In maintained source, a physical line count (`wc -l`) of `>= 350` lines triggers an inspection of cohesion, dependency direction, and canonical ownership. Classify maintained source strictly by physical line count: `< 350` is `under 350`; baseline `< 350` and current `>= 350` is `crossed 350`; baseline `>= 350` and current `>= 350` is `already over 350`. The threshold is a prompt to find responsibility seams, not a compaction target: a file squeezed under the number carries the same structural load.

- When a maintained source file crosses `350` lines, or grows meaningfully while already over it, map its distinct reasons to change, dependency clusters, orchestration duties, side effects, and concepts owned elsewhere.
- When an `already over 350` source file shrank or received only a minor non-growth touch, still record `already over 350` in `files.md`: record an evidence-backed waiver (for example, `waived - reduced from 420 to 395; no new responsibility, widened coupling, or entrenched ownership flaw`) only after inspecting baseline code confirms the change neither added a responsibility, widened coupling or fan-out exposure, nor duplicated or entrenched a bad ownership boundary; otherwise map it to a finding.
- If responsibilities are mixed, the remedy is the smallest cohesive separation that gives each unit a precise owner and contract: return a concern to its canonical owner or extract one focused unit. Deletion counts only for independently proven redundancy.
- Accept a decomposition only when the original file owns less, the new unit is understandable on its own, and dependencies stay narrow and one-way.
- Reject count-only tactics: dense rewrites, stacked statements, shortened names, dropped types or documentation, line-range splits, thin forwarding modules, and moves into catch-all `utils`, `helpers`, or `common` files.
- When the file is one cohesive responsibility and splitting would hurt locality or contracts, record an evidence-backed waiver instead of inventing a seam.
- Non-source classes (`test`, `config`, `docs`, `generated`, `vendored`), lockfiles, snapshots, data fixtures, and intentionally monolithic external formats do not trigger the 350-line source decomposition gate: record `Threshold: excluded` whatever their length, with `excluded - <reason>` or the finding they map to; still review meaningful `test` and `config` changes for structural issues in `coverage.md`.

## Review

### Set Scope

- Honor an explicit scope: working tree, staged diff, commit range, branch diff, PR, file set, or pasted code. Without one, review the staged diff when staged changes exist; otherwise review the working tree against `HEAD`. Stay within it, and if the review has to reach further, say so.
- For `branch diff`, resolve `<base>` in order: explicit base ref, an identifiable PR or integration target branch (distinguishable from the branch's own tracking copy), then the repository default branch, and diff from `git merge-base HEAD <base>`.
- Whenever a scope includes the working tree (explicit `working tree`, default unstaged fallback, or `branch diff` with uncommitted edits), include untracked, non-ignored files from `git ls-files --others --exclude-standard`, read in full. Exclude the newly written report directory itself, and classify earlier Thermobot reports in the diff as `Not review-relevant` (and `Threshold: excluded` in `files.md`) rather than source changes.
- On any narrow `staged diff` or `working tree` review (explicit or fallback), run a read-only check for unreviewed branch commits ahead of the identifiable integration/default base (or a prior report's `Reviewed HEAD`), and on `staged diff` also check for unstaged working-tree edits or untracked files outside the index. Record any unreviewed slice, including commit count and short SHAs, in `Scope` (`Assumptions`) and in the handoff summary's scope notice.
- Record snapshot identity before writing the report: `Reviewed HEAD` (commit SHA, or `N/A for pasted code`) and `Input fingerprint` (SHA-256 of the tracked binary diff plus sorted untracked paths and content hashes when the working tree is in scope, excluding the newly written report directory and out-of-scope prior reports, or `N/A for pasted code`). Recheck the snapshot before handoff and record `Snapshot consistency` (`Matches reviewed snapshot` or `Drifted - details`). On drift, reconcile the affected traces or mark coverage `Incomplete`.
- Read available requirements, issue or PR text, and design or migration notes before judging whether the structure fits the intent.
- If no reviewable scope can be resolved, stop and explain instead of fabricating a report. If the scope is too large to cover completely, review the highest-risk structural areas first, mark the report `Incomplete`, name the reviewed and uncovered partitions, and recommend no lower than `Discuss`.

### Recursive Sweep

Sweep for coverage first and filter afterwards. While tracing, record every plausible structural candidate, including minor and uncertain ones, and decide in `Findings` what it amounts to. A candidate dropped quietly during the sweep is lost to the reader; one that is recorded and then dismissed with evidence can be checked.

1. **Inventory the scope:** changed and untracked files with baseline and current physical line counts (`wc -l`), touched tests and config, non-source or generated/vendored exclusions, and every touched ownership boundary (shared, neutral, or dispatching file, helper, hook, service, adapter, middleware, cache, serializer, validator, store, permission gate, lifecycle path, config default, feature flag, invariant, or extension point). Each boundary needs a coverage row even when it yields no finding. Partition a large or multi-subsystem scope by behavior or ownership area up front.
2. **Seed a candidate frontier** from every meaningful changed area: file growth, new branches, helpers, abstractions, types, async orchestration, persistence paths, UI state, tests, duplicated blocks, and new fallbacks, guards, retries, special cases, or paths around a shared boundary. Include imports and exports, especially concrete feature imports, feature-named exports, single-feature helpers, or feature branches added to shared, neutral, or dispatching files of any size.
   - Read [references/shortcut-lenses.md](references/shortcut-lenses.md) before the sweep and apply the lenses that match the changed constructs.
   - When the change adds helpers, utilities, types, adapters, services, or copied blocks, also read [references/reuse-lenses.md](references/reuse-lenses.md) and search for an incumbent. On a broad change, `scripts/reinvention_audit.py --focus <changed path>` adds clone and copy-comment leads.
3. **Review high-yield candidates first:** whole-file and boundary issues, then abstraction and ownership, then local branch and helper simplifications.
4. **Trace each candidate** inward through local control flow and outward through callers, callees, public or upstream contracts, tests, and canonical helpers, as `Tracing Outward` describes.
5. **Add every newly exposed simplification or structural risk to the frontier.** The sweep is finished when no unreviewed candidate remains and no finding creates a dependent one.

#### Tracing Outward

- **Contracts.** Inspect cross-module and upstream contracts both to discover duplicate ownership or wrong abstraction boundaries and to verify whether extra guards, shapes, or indirection are externally required.
- **Shared files.** When a diff touches a shared, neutral, or dispatching file or shared logic, including one under 350 lines, verify dependency direction, consumer fan-in, internal versus external callers of newly added exports, and whether the file is a neutral shared layer or an explicit declarative composition root. Legacy feature imports already in the file do not excuse adding or widening feature pollution.
- **Callers and observers.** For shared contracts, canonical owners, delegates, stores, or public APIs, inspect every distinct production caller, writer, consumer, and passive observer or reader (selectors, subscribers, lifecycle effects) the search returns, rather than sampling a few and assuming the rest match. Follow at least one hop beyond the diff into unchanged observers, caches or stores, and multi-phase update helpers before claiming clean ownership or recommending deletion or flattening. Record an uninspected cluster as `Not covered` in `coverage.md` and name it in `Biggest blind spot`.
- **Unchanged code.** When a diff newly relies on, duplicates, or exposes a structural or ownership flaw in an unchanged helper or shared contract, that is a finding about this change: anchor `primary` on the changed diff boundary and `secondary` on the unchanged helper or canonical owner. Unrelated untouched code stays out of scope.

#### Large Scopes

Sweep the partitions yourself by default. When the runtime supports read-only helper agents and several partitions are large and independent, hand those out in parallel, one helper per partition, and keep the cross-partition seams, deduplication, final `F#` numbering, `README.md`, and `check_report.py` yourself. Skip helpers for a partition you can finish in a handful of tool calls or for re-checking your own conclusions; they cost time without adding evidence.

Give each helper its file list, the baseline, the read-only rule, any sibling or upstream repository paths its contracts cross, and the output you need: every candidate, uncertain ones included, with `file:line` evidence. Treat what comes back as leads to verify. Carry each unresolved helper warning (a contract or protocol gap, or a test divergence) into the report as a traced finding, or as a `Not covered` row named in `Biggest blind spot`.

#### Dismissing A Candidate

Account for every changed structural area and frontier item in the coverage ledger. A `Reviewed - no issue` row, a justified duplicate or loose cast, and a 350-line waiver (`waived - <reason>`) each cite concrete structural evidence. A `Not covered` row states the blocker and next step and makes the report `Incomplete`.

These dismissals sound convincing and need a specific check first:

- **"Sibling code does the same."** Legacy precedent and a different operational mode are analogies. Show that this code's own owner, contract, and mode justify the shape.
- **"It was already there."** Read the baseline code (`git show <baseline>:<path>` or the diff's base side) and confirm that the change neither added a responsibility, widened coupling or fan-out exposure, nor duplicated or entrenched a bad ownership boundary. This applies to every `already over 350` waiver too.
- **"A comment says it is intended."** A comment added or modified by the reviewed diff is part of what is under review. Corroborate it from baseline code, an external or repository contract, an unchanged caller, or external requirements and design docs.
- **"The tests pass."** Before citing a test, check it for mirages: pre-action state that already matches the post-action assertion, call-count assertions omitted after mocks or spies are reset, over-mocked internal seams, or synthetic sequences that skip real wiring or upstream phases.
- **"This path handles it."** One path is not enough for shared mutable state; account for the other writers and exits.

### Findings

- Report every distinct structural finding in scope, however many there are; `Must-review now` is only a priority preview.
- Count one finding per structural failure mode, not per repeated pattern: merge examples that share a cause and remedy, and split findings that affect different owners, state models, type contracts, modules, or decomposition paths.
- A missing decomposition, helper reuse, shared-layer decoupling, or type-boundary cleanup is a finding at its real severity, not a side note.
- A deliberate, bounded shortcut whose scope, owner, and exit trigger are corroborated outside the diff is an `Intentional exception` coverage row, not a finding; an unbounded or uncorroborated one is a finding.
- Check every `Simpler path` before writing the card, because the fix phase acts on it:
  - *Layer neutrality:* it leaves shared layers feature-agnostic, as `Structural Standards` requires, even when moving feature code into a shared file would shorten a caller or consolidate a duplicate.
  - *Incumbent reuse:* before it extracts intra-diff duplicates into a new helper file, search outward across enclosing feature helpers, shared packages, standard library APIs, and declared dependencies, by domain concept and by domain-stripped primitive operation ([references/reuse-lenses.md](references/reuse-lenses.md)).

Severity:

- `Blocker`: a structural regression with serious ongoing delivery risk, such as crossing the 350-line trigger with material responsibility, coupling, or ownership problems unresolved, introducing a foundational or cross-package dependency inversion, turning a high-fan-in shared layer or core dispatcher into a feature magnet, or keeping major incidental complexity despite a clear simpler design.
- `Major`: a meaningful maintainability, abstraction, ownership, shared-layer pollution, type-contract, duplication, or decomposition problem to fix or answer before merge.
- `Minor`: a lower-impact structural concern or non-blocking decomposition gap worth fixing or tracking.
- `Question`: missing intent, ownership, or constraint context that materially affects the gate, not curiosity.

Map the recommendation mechanically:

- Any `Blocker`: `Block`.
- Otherwise any `Major`: `Changes requested`.
- Otherwise any approval-affecting `Question`, or incomplete coverage of a structural or unknown-impact area: `Discuss`.
- Otherwise any `Minor`: `Pass with caveat`.
- Otherwise: `Pass`.

### Persistent Report

Write the report as a directory rather than one file: a single file grows unwieldy on a large review, while a directory keeps the entry point short, lets each finding be read on its own, and lets the fix phase load only what it needs. Read [references/report-template.md](references/report-template.md) completely and use it as the contract for the layout and every file in it.

- Write a fresh report directory once the scope is resolved, including when nothing is found or coverage is incomplete.
- Generate one random lowercase identifier per run, such as 8 hex characters from `openssl rand -hex 4`, and use it in report ID `tb-YYYYMMDD-<random-id>` and in the directory name.
- Follow an obvious repository convention for review artifacts when one exists; otherwise create `tmp/reviews/YYYY-MM-DD-thermobot-report-<random-id>/` under the reviewed repository. If the path exists, generate a new identifier instead of reusing it.
- Number findings consecutively (`F1`, `F2`, and so on), one file each; report ID, finding ID, and location together identify a finding durably.
- Keep each entry tight: a sentence or two per card field, evidence as `file:line` pointers, and no restated diff. Do not drop a finding, a piece of evidence, or a gap to save space: the reader and the fix phase see only the report, not your trace.
- After writing the report directory, run `python3 <this skill's folder>/scripts/check_report.py <report-dir>` and fix every problem it prints until it exits `0` with `OK`. [The checker](scripts/check_report.py) verifies the contract across `README.md`, finding cards, counts, recommendation, and ledgers; whether the sweep was complete remains your judgment.

Return a short summary with the report directory, report ID, recommendation, completion status, severity counts, top structural risks, `check_report.py` result, and any unreviewed-changes scope notice. Do not reproduce the report in chat.

## Fix

Enter this phase once `Route And Authorization` is satisfied. Read [references/fix-workflow.md](references/fix-workflow.md) completely, then verify and repair the selected findings and give every finding in the source a disposition. Before changing a fallback, guard, workaround, or competing abstraction, verify its current owner and any bounded intentional exception it touches, as [references/shortcut-lenses.md](references/shortcut-lenses.md) describes, so a necessary guard is never removed blindly. The completed report stays fixed review input; the fix phase reports against it in a concise Markdown summary.

Review and fix never loop on their own; the fix workflow says when to recommend a bounded, fresh-context delta re-scan. A post-fix review runs only when the user asks for one: scope it to the implementation delta and the boundaries it touched, record `Parent report` and `Inherited settlements`, and carry forward settled intent and disproved claims unless the relevant code or evidence changed.
