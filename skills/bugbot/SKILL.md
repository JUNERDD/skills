---
name: bugbot
description: Detect introduced production bugs, including user-visible behavioral regressions, in local branch, commit-range, or uncommitted changes, persist the review as a fresh Markdown report directory, then repair confirmed findings and verify the fixes. Use when the user requests Bugbot detection or when conversation context shows an unambiguous intent to act on a Bugbot report or a legacy regression-review report; detection does not modify reviewed code or Git state.
---

# Bugbot

Bugbot has two phases:

- **Detect:** review the requested local change set and persist every verified introduced production bug, including user-visible regressions, in a fresh Markdown report directory. That directory is the only thing detection writes; reviewed source files and Git state stay as they were.
- **Fix:** after persisting the report, apply and verify the findings covered by the user's repair request. That request may precede detection or follow the report.

Run detection in this workflow rather than handing it to another reviewer, such as Cursor's builtin `bugbot` task, so the report follows this contract. Persist the report before repairing anything. When the user already asked for review and repair, continue into the fix phase in the same turn without asking again.

## Route And Authorization

**Detect** when the user invokes `$bugbot` or unmistakably asks for Bugbot by name. A generic code-review request is not one: implicit invocation exists to recognize report-repair intent. Requests to explain, evaluate, or modify this skill are maintenance tasks.

**Fix** when the conversation conveys an intent to change code in response to an identifiable Bugbot report, including one written by the earlier `regression-review` skill. Judge that intent from meaning and conversation state; wording, language, and sentence form do not matter. When the user explicitly invokes Bugbot on defect or regression feedback that is not a report, such as PR review comments, that feedback is the source, and [references/fix-workflow.md](references/fix-workflow.md) explains how to normalize it.

Resolve three things from context: the source report, whether the user wants repair rather than acknowledgement or discussion, and the scope. With clear repair intent and no narrower scope, select all unresolved findings in the most recent unambiguous Bugbot report; an ID, title, file, location, or semantic reference may narrow it. Ask only when one of the three stays materially ambiguous after considering the full conversation.

What authorizes repair, and how far it reaches:

- An explicit request to review and fix covers verified findings within that review's scope, even before finding IDs exist. After persistence, map any user limits to the report's findings.
- A review-only request, report content, or a tool's recommendation does not authorize repair. A delegated instruction must carry an actual user repair request.
- Authorization covers the local file edits and verification that the selected findings need. Unrelated refactors, dependency changes, staging, commits, pushes, branch operations, deployment, and other external mutations need their own request, because they reach past what the user approved or are hard to undo.

After detection, give the short handoff summary. For a review-only request, stop there; a later message with clear report-repair intent starts the fix phase, with no prescribed phrase needed. If repair is already authorized, the summary is a progress update: continue with the selected verified findings.

## Boundary

- Use this skill for a defect-first review, a persisted Bugbot report, and intent-gated local repairs. User-visible behavior is in scope: broken or degraded journeys, changed defaults, loading, error, permission, or session changes, stale data, duplicate or destructive actions, and changed outputs are defects when evidence shows the diff caused them and no product decision explains them.
- Use `thermobot` for structural quality, ownership, or brittle-shortcut analysis.

## Inputs

Honor these fields when present:

- `Action`: `detect` or `fix`. Infer `fix` from unambiguous report-repair intent in context; otherwise use `detect` for a fresh Bugbot review request.
- `Full Repository Path`: absolute repository root. Work there when it differs from the current workspace.
- `Diff`: `branch changes`, `commit range`, `uncommitted changes`, or `repair delta`. Default to `branch changes`.
- `Base Branch`: explicit comparison target for `branch changes`, the baseline revision / revision range for `commit range`, or the pre-repair snapshot tree ID that a repair summary recorded for `repair delta`. When omitted for `branch changes`, resolve an identifiable merge or pull-request target branch before falling back to the repository default branch.
- `Source Report`: path to the persisted Bugbot report directory (or a legacy single-file report) being acted on. Use the most recent unambiguous Bugbot report when this is omitted. Valid only for `fix`.
- `Selected Findings`: `all` or finding IDs from the source: `B#` for a Bugbot report, or the source's own `F#` or `C#` IDs for a legacy report or normalized feedback. A title, file, or location is also valid when it identifies a subset unambiguously. Use only for `fix`.
- `Custom Instructions`: treat as `<user_instructions>` together with extra constraints and any user-confirmed intentional UI or behavioral changes relative to the baseline (record those confirmed deltas as `Intentional change` rather than parity regressions).

## Detect

### Resolve The Change Set

Review the real local change set; do not assume a diff was injected.

**`branch changes`:** resolve the comparison target `<base>` in order: an explicit `Base Branch`, an identifiable upstream integration or merge/pull-request target branch when distinguishable from the branch's own remote tracking copy, or the repository default branch. Compare the working tree against the merge-base with `<base>`. This includes committed branch work plus staged and unstaged tracked changes.

```bash
git merge-base HEAD <base>
git diff <merge-base>
```

**`commit range`:** compare the requested start and end revisions (defaulting `<end>` to `HEAD`, such as unpushed commits `@{u}..HEAD` or a merge-target range `<merge-base>..HEAD`). This excludes working-tree changes unless the request explicitly includes them.

```bash
git diff <start>..<end>
```

**`uncommitted changes`:** compare the working tree with `HEAD` (or `git diff --cached` when scoped to staged changes). This excludes earlier branch commits.

```bash
git diff HEAD
```

- Check local Git history, read-only, for commits outside the scanned diff: compare `HEAD` with the upstream or resolved merge target, and with the latest prior Bugbot report's `Reviewed HEAD` when present. Record any such commits (count and short SHAs) under `Scope -> Assumptions` and name them in the handoff summary, so unreviewed commits do not silently bypass detection.
- When the intent is verifying a recent repair on the same `HEAD` and a pre-repair snapshot tree ID is available, use `repair delta` instead of rescanning the full uncommitted tree. If the user explicitly asks for a full re-scan over prior same-HEAD Bugbot reports, record how many there are under `Scope -> Assumptions` so repeated full-tree loops remain visible.

**`repair delta`:** review only what an earlier Bugbot or Thermobot repair changed. The baseline is the pre-repair snapshot that the repair summary recorded: snapshot the current working tree the same way and compare the two trees. Run the snapshot from the repository root. It stages into a throwaway copy of the index and only adds unreachable objects, so the real index, refs, stash, and working tree stay untouched and it does not count as a Git state change.

```bash
tmp_index="$(mktemp -d)/index"
cp "$(git rev-parse --git-path index)" "$tmp_index" 2>/dev/null || true
GIT_INDEX_FILE="$tmp_index" git add -A
GIT_INDEX_FILE="$tmp_index" git write-tree   # prints the snapshot tree ID
rm -r "$(dirname "$tmp_index")"
git diff <pre-repair-snapshot> <current-snapshot>
```

- Both snapshots hold tracked and untracked non-ignored files, so the comparison isolates the repair even while the originally reviewed changes are still uncommitted, and it needs no separate untracked inventory.
- Use `git show <pre-repair-snapshot>:<path>` as the baseline side wherever this skill asks for baseline code.
- If `HEAD` moved after the snapshot, changes committed in between are part of the comparison; name those commits under `Scope -> Assumptions`.
- Without a recorded snapshot, fall back to `uncommitted changes` and state under `Scope -> Assumptions` that the scan also covers the originally reviewed changes.

**Untracked files:** for modes that include the working tree (`branch changes` and full `uncommitted changes`), also inventory untracked, non-ignored files with `git ls-files --others --exclude-standard`, and review each one in full as an added file. Leave ignored files out.

**Prior reports:** Bugbot's own report artifacts (directories or legacy single files) are not production changes. When one falls inside the change set and the user did not explicitly include review documentation, classify it as `Not production-relevant` in the coverage ledger and continue.

**Snapshot identity:** before writing the report, record the baseline and reviewed HEAD commit IDs (and range end commit for `commit range`), the complete file inventory, and a SHA-256 fingerprint of the tracked binary diff plus sorted untracked paths and content hashes when the working tree is in scope. Exclude the new report directory and prior review artifacts outside the requested scope; include review documentation the user explicitly asked to review. For `repair delta`, the two snapshot tree IDs are the fingerprint. Recheck the inputs before handoff, because evidence from two different snapshots cannot be combined: if they changed, reconcile the affected traces or mark their coverage incomplete.

If the repository, baseline, or complete change set cannot be resolved, stop and explain briefly instead of fabricating a report. Once a reviewable change set has been obtained, always persist the result. If later evidence gaps prevent complete coverage, mark the report `Incomplete` and name the exact uncovered candidates.

### Map Affected Behavior

Use the diff inventory to identify the behaviors the change can affect before judging individual candidates. For each substantive behavior, establish its expected result from user requirements, repository contracts, callers, or preserved baseline behavior. A comment is a claim to check against the implementation, not proof that it is correct.

For stateful or asynchronous behavior, identify the state owner, the identity or scope in which it is valid, and the events that change it. Trace relevant event sequences through intermediate observable results as well as the final state. Choose sequences supported by the changed code: for example, switching objects during pending work, leaving and re-entering a view, cancellation racing completion, or the same resource acquiring a new identifier. Include platform or layout variants when they change these transitions, and skip combinations the change cannot reach.

Challenge the assumptions joining those steps. A selected object need not be the currently open object; a mounted component need not be visible; a fulfilled request need not still belong to the current owner. Determine which invariant or lifecycle boundary actually prevents incorrect behavior. For stateless changes, trace the relevant input/output and failure contracts instead.

Read the references the change set calls for:

- [references/visible-behavior.md](references/visible-behavior.md) when it can reach anything a user, client, or downstream consumer observes. Give every touched visible surface a ledger row, compare its baseline and after-change inputs, guards, transforms, and outputs (as a scoped behavior graph when that clarifies the path), check refactor parity, and separate intended product changes from regressions.
- [references/invariant-lenses.md](references/invariant-lenses.md) when it touches stateful orchestration, async lifecycles or continuations, shared queues, locks, or other concurrency boundaries, multi-step timeouts, single-flight or event-handshake promises, speculative, multi-phase, or async-tracked persistence, shared fallback, guard, or multi-caller helpers, cross-boundary contracts, or security/capability guards. Apply only the lenses matching the changed constructs. A lens generates candidates; each one still needs causal proof under the `Finding Bar`.

### Recursive Defect Sweep

Sweep for coverage first and filter afterwards. While tracing, record every candidate that could plausibly be an introduced production bug, including low-severity and uncertain ones, and leave the decision to the `Finding Bar`. A candidate dropped quietly during the sweep is lost to the reader; one that is recorded and then dismissed with evidence can be checked.

Work through a bounded frontier derived from the change set:

1. Seed it from the affected behaviors and every changed hunk or untracked file, including changed conditions, contracts, call sites, state transitions, data shapes, side effects, and error paths.
2. For each candidate, inspect its local control flow and trace outward through callers, callees, shared or upstream contracts, validation, persistence, async boundaries, and existing tests, only as far as needed to prove or dismiss an introduced production bug. Unchanged code can complete the causal path when the diff newly relies on or exposes its synchronization, priority, invalidation, or staleness assumptions, so follow at least one hop beyond the diff into sites such as pre-existing helpers, `await` resumption points, external observers of provisional locks or flags, caches or stores receiving new speculative writes, and multi-phase update helpers crossing tightened gates.
3. When a trace exposes another risk causally connected to the reviewed change, add it to the frontier. Merge candidates that share one root cause and production impact.
4. Cross-check the frontier against the file inventory and affected behaviors, including relevant entry, exit, replacement, and terminal states. The sweep is finished when both the candidates and that coverage are accounted for; an empty frontier alone does not establish complete coverage. Keep it tied to the change rather than widening into a whole-repository or structural-quality audit.

Include every distinct finding, however many there are and however severe the first ones look.

#### Shared State And Control Paths

A change to one of these can break code the diff never shows: a shared lock, focus, or ownership controller; a delegate or callback wrapper; a cancellation or rollback path; an event handler; a tightened gate over multi-phase updates; or shared mutable state (store, cache, or singleton field). Whatever the diff size, search the whole repository for its callers, observers or readers, and writers, and follow the unchanged ones at least one hop as in step 2. Inspect every distinct production pattern the search returns rather than sampling a few and assuming the rest match. Record any cluster you did not inspect as `Not covered`, and in `Blind Spots`, with the concrete next step.

#### Large Change Sets

Partition a large or multi-subsystem change set (for example, one spanning multiple feature roots) into coherent runtime behavior groups before seeding candidates, and trace each group deeply while keeping the full inventory and cross-group contracts.

Trace the groups yourself by default. When the host supports read-only helper agents and several groups are large and independent, hand those out in parallel, one helper per group, and keep the cross-group seams, the `Finding Bar`, and the report yourself. Skip helpers for a group you can finish in a handful of tool calls or for re-checking your own conclusions; they cost time without adding evidence. Give each helper its file list, the baseline, the read-only rule, any sibling or upstream repository paths its contracts cross, and the output you need: every candidate, uncertain ones included, with `file:line` evidence. Treat what comes back as leads to verify, and carry each unresolved protocol or test-divergence warning into the report as a traced finding or a `Blind Spots` entry.

If completion is blocked, finish the groups you can, report the exact remaining coverage, and mark the report `Incomplete`.

#### Ledger Statuses

Account for each meaningful frontier item and touched visible surface in the report's `Detection Coverage Ledger`:

- `Finding B#`: it meets the `Finding Bar`.
- `Intentional change`: a visible change backed by a product decision from a source outside the diff.
- `Reviewed - no bug found`: concrete evidence excludes an introduced production bug, as described below. The failure cannot happen on this branch, it predates the change and the change did not widen its exposure, or it needs a trigger that nothing in the repository or its documented contracts produces. Say which one applies.
- `Not production-relevant`: it cannot affect production behavior.
- `Not covered`: a material candidate that stays unresolved, including one whose causal path you could not complete or that rests on an unverified assumption about a dependency or platform. Record the missing evidence and next step. Each one makes the report incomplete.

#### Excluding A Candidate

A substantive `Reviewed - no bug found` row records the trigger or event sequence you examined and the evidence about that exact branch: its preconditions, its guards, and the state the user or caller ends up in. Static causal evidence can be enough, and lack of browser execution alone does not make a review incomplete; runtime access and new tests stay subject to the user's authorization and repository rules. Reading a file, accepting a comment, or passing a type check is not exclusion evidence.

These exclusions sound convincing and need a specific check first:

- **"It works like this other path."** A failed or cancelled operation that leaves state active is not a user-initiated teardown, and a completed or fallback branch is not an in-progress stream. Verify this branch's own preconditions, guard predicates, and resulting visible state.
- **"It was already there."** Read the baseline code (`git show <baseline>:<path>` or the diff's base side) and confirm that the change neither added a writer or trigger feeding the unguarded state nor widened exposure: the inputs, sizes, timings, or states that reach a pre-existing missing cleanup or unguarded sink.
- **"A comment says it is intended."** A comment added or modified by the reviewed diff is part of what is under review. Corroborate a claim that degraded recovery, a dropped deep-link or target, or a blank or broken state is intentional from baseline behavior, an external or repository contract, or an unchanged caller invariant.
- **"The tests pass."** Before citing an added or modified test, check that its synthetic event or wire sequence includes every real upstream phase, and trace an omitted phase statically in production. Then check that the test can fail: pre-action state must not already match the post-action assertion, and call counts must still be asserted after mocks or spies are reset. Record material gaps in `Blind Spots`.
- **"This call clears it."** For a suspected cross-object or stale-state leak on shared or unkeyed mutable state, especially when the diff relaxes a gating predicate, one normal-path clearing call is not enough. Account for the non-normal exits (abort, error, empty payload) where the consumer stays mounted or active, and for every writer across the codebase that skips the cited clearing path.

### Finding Bar

Apply this bar after the sweep, to every recorded candidate. Report a finding when all of these are true:

- The reviewed change introduced it, verified against actual baseline code. Adding a writer or trigger to an unguarded sink, or widening exposure as defined above, counts as introduced.
- It causes incorrect or unsafe production behavior, including a user-visible regression against the baseline that no product decision explains, or production-costly complexity serious enough to justify a CI rerun.
- Repository evidence supports the causal path and impact.
- The best primary location is a changed line or an untracked file under review. When the diff newly relies on or exposes an unchanged helper, observer, cache, or `await` site (for example, by relaxing serialization, writing speculatively into an un-invalidated cache, or wiring a new concurrency guard around it), anchor the finding on the diff boundary that introduces the reliance and cite the unchanged site as supporting evidence.

Investigate logical errors, broken contracts, stale call sites, changed invariants, unsafe external effects, resource leaks, concurrency and ordering faults, significant performance regressions, and security vulnerabilities when the diff makes them relevant. Some defects resemble noise and are still valid when proven: a broken declared timeout or latency budget (such as an upstream hop left unbounded under an explicit deadline), head-of-line blocking on a shared queue that stalls live events or lifecycle resets, and a security capability widening (such as an allowlist check flipped to a negated denylist across default, omitted, or hidden callers).

Confirm a candidate against the code that decides it:

- actual caller wiring, rather than what a parameter or callback name suggests;
- the upstream or peer contract, whenever status codes, event phases, concurrency semantics, optional fields, or wire protocols cross a system or repository boundary, since this also surfaces hidden mismatches;
- real invocation frequency, throttling, and input bounds, for a performance claim;
- a realistic production trigger. Adversarial input crafted only to collide with internal wire delimiters counts only where the surface accepts untrusted external input with genuine security or data-corruption impact.

Leave these out of the findings:

- style, naming, typos, TODOs, generic requests for error handling, speculative concerns with no concrete path to production, and minor performance or security notes;
- a brittle regex or DOM heuristic over arbitrary legacy HTML variants when a bounded fallback contract is already explicit;
- test-only issues that leave production behavior unaffected;
- issues that the configured compiler or linter actively enforces and reliably blocks before production. A disabled, legacy-versioned, or non-enforced rule grants no exemption, so report the runtime defect when evidence shows the check is not enforced against it.

An intended product change belongs in the ledger as `Intentional change`. A material suspicion whose causal path you could not settle belongs there as `Not covered`, not among the findings.

### Persistent Report

Write the report as a directory rather than one file: a single file grows unwieldy on a large review, while a directory keeps the entry point short, lets each finding be read on its own, and lets the fix phase load only what it needs. Read [references/report-template.md](references/report-template.md) completely and use it as the contract for the layout and every file in it.

- Write a fresh report directory after resolving a reviewable change set, including when no bugs are found or the review is incomplete.
- Generate one random lowercase identifier per run, such as 8 hexadecimal characters. Use it in report ID `bb-YYYYMMDD-<random-id>` and in the directory name.
- Follow an obvious repository convention for review artifacts when one exists. Otherwise create `tmp/reviews/YYYY-MM-DD-bugbot-report-<random-id>/` under the reviewed repository. If the path exists, generate a new identifier instead of reusing it.
- A completed report is a fixed review artifact. Repair refers to it by report ID and directory and leaves its files as they are.
- Assign findings consecutive report-local IDs `B1`, `B2`, and so on, one file each under `findings/`. The finding ID together with report ID, file, and location is its durable identity.
- Use new-file line numbers from the reviewed diff. For an untracked file, use its current repository-relative path and line numbers.
- Include every distinct verified finding in both the `README.md` findings index and a matching finding file. If there are no findings, state that explicitly in the index and omit the `findings/` folder.
- If several locations express one bug, keep the single best primary location and cite supporting locations as evidence.
- Keep each entry tight, with evidence as `file:line` pointers and no restated diff. Do not drop a finding, a piece of evidence, or a gap to save space: the reader and the fix phase see only the report, not your trace.

Each finding file contains:

- title of 8 words or fewer
- repository-relative file and new-file start/end lines
- category, severity, and the facts that decide the severity
- concise description of the root cause and production impact
- rationale showing why the reviewed change introduced a production bug
- concrete repository evidence supporting the causal path

#### Categories

- `LOGIC_BUG`: incorrect reasoning or calculation for valid inputs
- `SECURITY_ISSUE`: unauthorized access, data exposure, or another security compromise
- `ACCIDENTALLY_COMMITTED_CODE`: debug leftovers, temporary code, or personal notes
- `CODE_QUALITY_STYLE`: production-costly complexity at the CI-rerun bar
- `DOCUMENTATION_ISSUE`: missing or incorrect documentation likely to cause incorrect production use
- `POTENTIAL_EDGE_CASE`: an unusual input or state left unsafe by the change
- `PERFORMANCE_ISSUE`: significant production degradation
- `COMPILATION_ERROR`: a syntax or type failure on a path the configured toolchain does not check
- `BUGBOT_RULES`: changed code violates an explicit `<user_instructions>` rule and the violation meets the finding bar; name the rule in the description

Categories classify the cause, not where the symptom shows. A user-visible regression takes the category of the change that causes it, such as `LOGIC_BUG` for a changed default or output or `POTENTIAL_EDGE_CASE` for an empty, loading, or error state the change left unsafe, and its description states the user-visible outcome.

#### Severity

Severity states how much harm shipping the bug would do, and the recommendation follows from it. Set it once the finding is confirmed, from the worst effect the evidence supports.

- `high`: not acceptable to ship. One occurrence does harm that is hard to undo, or ordinary use is blocked:
  - someone gets past an access boundary and can read, change, or trigger something they are not allowed to;
  - a meaningful amount of data is lost or corrupted, or a materially wrong value is presented as correct where people or systems act on it, such as an amount, a permission, or an identity;
  - a consequential external effect that cannot be taken back happens wrongly or twice, such as a charge, a message to a customer, or a deletion;
  - a main journey, meaning what the product exists to do or a step users must pass through such as signing in, fails, hangs, or crashes in ordinary use with no reasonable workaround.
- `medium`: to fix before merge, but the harm is contained: the state recovers, a reasonable workaround exists, or only a secondary path is affected. Typical cases are a changed default that hides results, an error during loading that clears once the data arrives, a broken secondary feature, or a clear slowdown.
- `low`: proven, but acceptable to ship with a caveat. The effect is cosmetic or brief, or it takes a rare combination to reach and does little harm when it happens.

When rating:

- **Overlap:** a finding that fits a `high` description is `high` even when it also fits a lower one. A wrong amount shown only while loading is still `high` if people can act on it in that time.
- **Reasonable workaround:** one that the affected person would find unaided or that the project documents. Clearing browser cookies to escape a login loop is not one.
- **Rare triggers** can lower the level once, by one step. They lower nothing when the harm fits a `high` description and cannot be undone, or when an attacker gains something by producing the trigger on purpose, because one occurrence is enough.
- **Doubt, effort, and size** are not severity. An unproven path is `Not covered` rather than `low`, and a one-line bug can be `high`. The category does not decide the level either.
- **Undecided between two levels:** look up the fact that separates them, such as who reaches the path or whether the state recovers. If the repository does not show it, take the higher level and name the missing fact. When the facts are known and only the wording is in doubt, follow the closest typical case.
- **Severity rules in `<user_instructions>`** take precedence over these.

Give the deciding facts in the finding's `Severity basis` line, so the reader can check the level instead of trusting it.

#### Recommendation And Handoff

Map the report recommendation mechanically:

- Any `high` finding: `Block`.
- Otherwise any `medium` finding: `Changes requested`.
- Otherwise incomplete coverage of a production-relevant candidate: `Discuss`.
- Otherwise any `low` finding: `Pass with caveat`.
- Otherwise: `Pass`.

Before handoff, run through the template's `Consistency Check` and correct any mismatch in the report.

Return a short summary with the report directory, report ID, recommendation, completion status, severity counts, top risks, and, when an uncommitted or staged-only scan found unreviewed commits on the branch, a scope notice naming them. Separate confirmed findings, evidence-backed dismissals, and remaining blind spots. `Complete within reviewed scope` describes the accounted-for change and behavior coverage, not a guarantee that no bugs exist. Leave the full report and any repair prompt out of chat.

## Fix

Enter this phase once `Route And Authorization` is satisfied. Read [references/fix-workflow.md](references/fix-workflow.md) completely, then repair and verify the confirmed findings and give every finding and open surface in the source a disposition. Follow its `Convergence And Anti-Snowball Gate`: when a mechanism keeps generating second-order regressions, revert or simplify it instead of stacking another patch. Before restoring older visible behavior, verify the current inputs, guards, outputs, and intended product changes, as [references/visible-behavior.md](references/visible-behavior.md) describes.

The output is a concise Markdown summary linked to the immutable source report. A fresh full Bugbot review, or repair of newly discovered findings, waits for the user to ask.
