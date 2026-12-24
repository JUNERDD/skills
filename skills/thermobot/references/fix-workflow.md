# Report-Scoped Fix Workflow

Use this workflow only for the fix phase selected by `SKILL.md`. Treat each finding as a claim to verify against current ownership, cohesion, dependencies, and behavior, not as an instruction to apply.

## Contents

- Validate Confirmation: source report, selection, checkout drift
- Reverify Each Finding: dispositions, pushback, severity bar, coverage gaps
- Repair: snapshot, order, incumbent and layer checks, threshold findings
- Behavior Parity: surfaces to confirm and the evidence that settles them
- Verify: checks, test coverage, delta re-scan recommendation
- New Findings
- Output

## Validate Confirmation

Before editing:

1. Resolve the source report from an explicit path or the unambiguous report in the conversation. A current report is a directory: read its `README.md` completely, run `python3 <skill folder>/scripts/check_report.py <report-dir>` to confirm its index, finding files, and ledgers agree, then read the finding files for the selected findings. Open `coverage.md` or `files.md` only when a selected finding or the gate status depends on them.
   - If `check_report.py` exits `1` on the immutable source report, never rewrite the report. When the failure is only minor metadata or formatting drift, disclose the drift in the repair summary and verify the selected findings directly against current code. When structural integrity is broken (missing finding cards, mismatched index or counts, or hidden `Not covered` gaps masked as `Complete`), stop and ask the user whether to run a fresh review first.
   - A single-file report from an earlier version of this skill or from `thermo-review` is still valid: read it completely, and treat any standalone `D#` decomposition gap in it as a finding.
   - A legacy `hack-review` report (`Hack-Risk Audit`) is also valid input: read it completely, treat `Block` cards as `Blocker`, `Discuss` cards as `Question`, and `Watch` cards as `Minor`, treat each `I#` as an `Intentional exception` row, and read its `Ownership Coverage Ledger` as the coverage ledger. `check_report.py` does not apply to it; check by hand that its index, action sections, and ledger agree.
   - Structural or shortcut feedback that is not a report, such as PR review comments, is valid when the user explicitly invoked Thermobot on it. Normalize each material claim into a stable ID (`C1`, `C2`, and so on), record its actual source, and assign a provisional severity from the review standards; missing report sections alone do not require a fresh review.
2. Confirm repair intent and the selection with the routing rules in `SKILL.md`. Severity alone never defines a subset, and the user never has to repeat details already present.
3. Reconcile checkout drift. Authorization holds for a finding whose failure mode still exists within the original scope; map checkout-drift `already-fixed` and `unmappable` findings into `Stale` (recording the concrete reason in `Structural evidence`), and report anything that needs a broader review instead of absorbing it.

Authorization covers only the selected findings. The source report is fixed input: leave its files as they are and record progress in the disposition ledger instead.

## Reverify Each Finding

Build a disposition ledger before editing, one row per selected finding, and keep it current:

- `Fixed`: the structural failure is removed and behavior parity holds.
- `Narrowed`: only part of the claim holds; resolve that part and record the rest.
- `Disproved`: current evidence contradicts the claim.
- `Stale`: the code changed and the claim is already fixed or no longer maps to current code (record the concrete reason in evidence).
- `Waived`: an evidence-backed exception, such as a cohesive file over 350 lines.
- `Carried forward`: valid but outside the approved scope or waiting on a user decision; name the scope, owner, and trigger.
- `Not selected`: outside the user's selection; listed without reverification so the source stays fully accounted for, and it still counts toward the gate.

For a shortcut finding (fallback, guard, workaround, special case, bypass, shared-layer pollution, or competing abstraction), verify the current owner of the invariant or boundary first and follow [Resolving Shortcut Findings](shortcut-lenses.md#resolving-shortcut-findings): fix the owner before removing what absorbs its failure, keep shared layers free of feature-specific code, and leave a bounded intentional exception alone.

Push back with evidence (code path, line count, owner, behavior trace, command output, test, or doc) when the claim or the source does not hold:

- the report's scope, baseline, or line counts no longer match the checkout, or the report silently widened beyond the requested scope;
- a source that `check_report.py` cannot validate, such as a legacy report or normalized feedback, has an index, cards, and ledgers that disagree or present incomplete coverage as resolved (a current report that fails the checker follows step 1 of `Validate Confirmation` instead);
- the flagged file is generated, vendored, fixture-like, or an intentional external format;
- the supposedly duplicated or misplaced logic is the canonical owner, an explicit declarative composition root, or owns a materially different boundary;
- the alleged impossible-state fallback guards a real external, legacy, or compatibility boundary;
- the shortcut is a bounded intentional exception whose scope, owner, and exit trigger are corroborated.

Push back on the remedy alone when the failure is real but the suggested `Simpler path` broadens behavior, crosses an unapproved package or layer boundary, weakens a contract, pollutes a shared layer with feature-specific code, extracts a helper that reinvents an incumbent, or only relocates or compresses code. Resolve the finding another way: adopt or adapt the incumbent, route through the owning feature, or use a feature-agnostic contract. Carry it forward when that would cross an unapproved boundary.

State what the report got right, what no longer applies, and what verification would settle any remaining disagreement. Current code and tests are behavioral evidence, not product authority, and typecheck, lint, or unrelated green tests never disprove a claim. A `Disproved` or `Waived` disposition meets the same evidence bar as `Dismissing A Candidate` in [../SKILL.md](../SKILL.md), so a comment added or modified by the reviewed diff needs corroboration.

Severity sets the bar for each row:

- `Blocker`: ends `Fixed`, `Disproved` with stronger evidence than the report's, `Narrowed` below blocker, `Waived` with explicit evidence-backed justification, `Stale` when checkout drift already resolved or removed it, or `Carried forward` when resolving the failure requires crossing an unapproved package or layer boundary, editing an external canonical owner outside approved scope, or waiting on a user decision.
- `Major`: ends `Fixed`, `Narrowed`, `Disproved`, `Waived`, `Stale`, or `Carried forward` when resolution requires an unapproved package or layer boundary crossing, an out-of-scope canonical owner edit, or a user decision; promote it if verification exposes serious ongoing delivery risk.
- `Minor`: fixed when the change is cheap and clarifies the code, otherwise `Carried forward`, `Waived`, `Disproved`, or `Stale` with a reason.
- `Question`: answered from code, docs, conventions, or the user, then converted to `Fixed` or `Narrowed` if a change is needed, `Disproved` if context refutes the structural risk, `Waived` if confirmed as an intentional bounded exception, `Stale` if checkout drift removed it, or `Carried forward` if awaiting an out-of-scope decision.

When the right fix is out of reach, carry the finding forward rather than substituting a workaround in the wrong layer, which would add the kind of drift this phase removes.

`Not covered` rows are review gaps, not repair targets: they stay in the gate status until a fresh review closes them. A `Not review-relevant` row whose path actually owns an invariant, abstraction, lifecycle, cache, serializer, permission boundary, adapter, or extension point is the same kind of gap: name it in the gate status rather than repairing around it. Each `Intentional exception` row that a selected finding or repair touches ends `Confirmed` or `Challenged` with evidence; untouched rows keep their review status.

## Repair

1. Work in the confirmed repository and follow its instructions. Inspect Git status and preserve unrelated changes, staged contents, and untracked files. Before the first edit, record a pre-repair snapshot from the repository root so a later `$bugbot` review with `Diff: repair delta` can isolate this repair even while the reviewed changes are still uncommitted. The snapshot stages into a throwaway copy of the index and only adds unreachable objects; the real index, refs, stash, and working tree stay untouched.

   ```bash
   tmp_index="$(mktemp -d)/index"
   cp "$(git rev-parse --git-path index)" "$tmp_index" 2>/dev/null || true
   GIT_INDEX_FILE="$tmp_index" git add -A
   GIT_INDEX_FILE="$tmp_index" git write-tree   # prints the snapshot tree ID
   rm -r "$(dirname "$tmp_index")"
   ```
2. Share the ledger and a short plan (accepted items, files or boundaries, expected behavior, verification), then continue; ordinary in-scope edits need no further approval.
3. Fix blockers first, and carry every selected finding to a disposition. An unresolved independent item does not hold back other confirmed fixes, and a minor side effect of an in-scope repair goes in the summary rather than stopping the work. Treat warnings in the report, review comments, or another agent's notes as claims to check, not as rules that end the repair.
4. Make the smallest cohesive change that removes each verified failure while preserving approved behavior, public contracts, and bounded exceptions, judged by the structural standards in `SKILL.md`. Three checks keep the repair from creating the next finding:
   - **Incumbent first.** Before creating any helper, utility file, hook, adapter, or shared module, whether to consolidate duplicates or to decompose a `>= 350`-line file, run the outward search in [reuse-lenses.md](reuse-lenses.md#find-the-incumbent). Prefer adopting or adapting an incumbent over a new thin wrapper file.
   - **Layer neutrality.** Before placing helpers, hooks, types, imports, branches, or exports into a shared, neutral, or dispatching file, check dependency direction. Keep feature-specific code in its owning feature, or invert host-to-feature coordination through a feature-agnostic extension point or capability contract. If neither fits the approved scope, carry the finding forward.
   - **Tests follow behavior.** When a test expectation is outdated or coupled to the implementation, update it to assert real observable behavior, or carry the finding forward and escalate when test edits fall outside authorized scope or repository rules. Production code does not keep a dead pass-through shim, an anti-invariant guard, or a weakened invariant just to hold a test green.
5. For a threshold finding, recompute physical line counts (`wc -l`) and apply the 350-line gate:
   - A `crossed 350` file gets the smallest cohesive separation within the current package and layer when that respects canonical ownership, or a cohesive-file waiver when splitting would hurt locality or contracts.
   - An `already over 350` file gets new behavior placed with its rightful owner instead of another responsibility. Refresh its waiver when a cohesive file still grows, or when baseline inspection confirms the change neither added a responsibility, widened coupling or fan-out exposure, nor duplicated or entrenched a bad ownership boundary.
   - Extraction within the current package and layer is in scope. When the canonical owner sits across an unapproved package or layer boundary, carry the finding forward with its scope, owner, risk, and verification plan.

Ask first before dependency changes, destructive actions, external mutations, or scope expansion.

## Behavior Parity

Structural fixes preserve behavior unless a product change is separately approved. Before editing, list the user-visible surfaces the change can reach (routes, components, commands, API responses, persisted writes, exports, jobs, defaults, flags, permissions) and the helpers, types, or transforms that feed them. After editing, confirm that each one still:

- reads the same inputs, state, flags, and serialized forms;
- runs the same guards (auth, validation, duplicate-submit, ordering, retry, empty and error states) before its effects;
- emits the same output shape and format;
- keeps the behavior of any removed override, callback, or special case.

Settle each surface with the cheapest sufficient evidence:

- **A static trace** is enough for a pure stateless move. Extracting hooks, closures, stateful helpers, or module exports across files can alter render-cycle capture, hook ordering, async lifecycle or cancellation semantics, or bundler and re-export behavior, so "the code only moved" does not settle stateful, reactive, concurrent, or async code.
- **Existing direct tests** are enough when they exercise the changed paths and are free of the test mirages listed under `Dismissing A Candidate` in [../SKILL.md](../SKILL.md). Over-mocking matters most here: a test that mocks away the refactored owner boundary proves nothing about it.
- **A targeted check** is needed where logic was rewritten, within repository limits on adding tests or starting local servers.

Unrelated passing suites and self-review by whoever wrote or prescribed the fix, including in a single-turn `review + fix`, do not prove parity. Verification is where this phase spends most of its time, so stop once each surface is settled. Exhaustive input matrices and throwaway differential harnesses rarely prove more than a trace and direct tests already do; reserve them for rewritten logic whose behavior direct tests cannot pin down.

Record each surface as `Preserved`, `Intentional change`, `Potential regression`, or `Not covered`. When parity stays uncertain, narrow the fix, add a targeted check if permitted, or carry the risk forward; recommend `$bugbot` with `Diff: repair delta` against the pre-repair snapshot when the user wants a defect and user-visible regression gate.

## Verify

Run targeted tests, type checks, lint, builds, or non-destructive runtime checks in proportion to the change, plus the repository's required gates, within repository limits on creating new tests or starting local dev servers. Inspect new lint or typecheck warnings, not only non-zero exit codes, and check repository module and export rules on any newly extracted or split files. Reuse an earlier result only when it covers the final code, and say that it was reused.

Report direct automated test coverage for the modified files explicitly. State `0%` when only adjacent or unrelated suites ran and passed, and check passing direct tests for mirages before citing them for `Preserved`.

If a check fails, correct it with evidence-backed, in-scope changes. Stop and carry forward or escalate when test edits or the next attempt would violate repository rules, broaden behavior, or need new authority.

Finish by inspecting the diff: each selected failure is resolved, no shared, neutral, or dispatching file gained feature-specific imports, exports, branches, or business rules, nothing unrelated changed, and the index, branches, and remotes are untouched.

**Delta re-scan.** Review and fix never loop on their own. Recommend a bounded, fresh-context re-scan in the summary (for example `$bugbot` with `Diff: repair delta` against the pre-repair snapshot, or a cold-context review) when structural refactoring modified stateful, concurrent, locking, async-lifecycle, or cross-boundary ownership code and either direct test coverage is `0%` or the review and fix ran in one turn. The context that prescribed the change is the least likely to notice what it broke.

Leave fixes unstaged. Staging, committing, pushing, switching branches, deploying, and other Git or external actions each need the user's separate request. When the review covered the staged diff, note that the staged snapshot still contains the original issues. If a tool changes the index, restore only that delta and disclose it.

## New Findings

Do not repair a newly discovered issue unless it shares a selected root cause and cannot be separated from the confirmed repair. Report each distinct new issue as unconfirmed work; a later message intending to address it is enough.

## Output

Return a concise Markdown summary containing:

- the source report ID and its directory or file path (plus any disclosed minor metadata or formatting drift when `check_report.py` exited `1` on the immutable source report)
- the disposition ledger, with one row for every finding in the source (unselected ones as `Not selected`) plus each touched `Intentional exception` row, identified by its `Area / candidate` because coverage rows carry no ID:

  | ID / row | Severity | Disposition | Structural evidence | Behavior parity | Next action |
  | --- | --- | --- | --- | --- | --- |

- changed files, verification commands and outcomes (including any new lint or typecheck warnings), and direct automated test coverage for the modified files, including `0%`
- the pre-repair snapshot tree ID
- the delta re-scan recommendation, when `Verify` calls for one
- the overall gate status: unselected findings, open `Not covered` rows, misclassified `Not review-relevant` rows, and challenged intentional exceptions still count, so a resolved subset does not clear the gate
- distinct new issues awaiting confirmation
- Git state: fixes left unstaged, and the index, commits, branches, remotes, and external systems unchanged
