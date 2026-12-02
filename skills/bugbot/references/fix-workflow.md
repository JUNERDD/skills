# Report-Scoped Fix Workflow

Use this workflow only for the `fix` phase selected by `SKILL.md`.

## Validate Confirmation

Before editing:

1. Resolve the immutable source report from `Source Report` or the unambiguous report directory in the preceding Bugbot handoff. A current report is a directory: read its `README.md` completely, confirm it declares `Report type: bugbot` and that its index and `findings/` files agree, then read the finding files for the selected findings. Open `coverage.md` or `evidence.md` only when a selected finding, an open surface, or the gate status depends on them. A single-file report from an earlier version of this skill is still valid; read it completely. Two other sources are also valid:
   - A legacy `regression-review` report (`User-Visible Regression Audit`): read it completely and keep its `F#` IDs. Treat `Block` cards as `high` findings and `Watch` cards as `low` findings. A `Discuss` card recorded unclear severity, intent, or runtime effect, so it is an unconfirmed candidate rather than a `medium` finding: reverify it before any edit, repair it only once current evidence proves the regression, at the severity that evidence supports, and otherwise end it `Disproved` or `Carried forward` with the product decision or evidence it waits on. Its `I#` items become `Intentional change` rows and its `Coverage Ledger` the detection ledger. Its graph rows become `Behavior Graph Deltas` but were numbered `B1`, `B2` there: refer to them as `G1`, `G2`, and so on, so a `B#` never names a graph row when it should name a finding.
   - Defect or regression feedback that is not a report, such as PR review comments, when the user explicitly invoked Bugbot on it: normalize each material claim into a stable ID (`C1`, `C2`, and so on), record its actual source, and give it the severity its claimed impact would carry if proven. Missing report sections alone do not require a fresh detection.

   For any source without a `findings/` folder, check by hand that the findings, ledger, and graph rows agree, and record any mismatch as an intake inconsistency before dependent edits.
2. Determine repair intent semantically from the full conversation, including an initial request to review and fix. Do not use a phrase list, keyword whitelist, exact command shape, language assumption, or literal `$bugbot` mention as the gate. Confirmation exists when the user intends code changes addressing either this review's verified findings or an identifiable existing Bugbot report; acknowledgement, questions, or discussion without change intent do not authorize repair.
3. Infer scope from the same context. When repair intent is clear and no subset is indicated, select all unresolved findings in the most recent unambiguous report. Resolve a subset by finding ID (`B#`, or the source's own `F#` or `C#` IDs), title, file, location, or another semantic reference that identifies it confidently. Treat report ID, finding ID, file, and location together as the durable finding identity; do not infer a subset from severity alone.
4. Ask for clarification only when repair intent, source report, or selected scope is genuinely ambiguous after using the available conversation. Do not require the user to repeat the skill name, report location, or finding details already present.
5. Reconcile checkout drift against the selected failure mode before editing. Preserve authorization when current evidence still identifies the same issue within the original scope; mark stale, already-fixed, or unmappable findings explicitly. If resolving drift requires a broader review or repair of a distinct finding, report the gap and request that additional scope.

Confirmation applies only to the selected findings. A newly discovered bug, an unrelated cleanup, or a materially broader behavior change requires separate user confirmation.

Treat the source report as fixed input. Never rewrite it, add files to it, or append repair notes to mark findings resolved.

## Disposition Ledger

Build the ledger before editing and keep it current. It accounts for the whole source, not only the selection:

- Each selected finding ends `Fixed`, `Narrowed` (only part of the claim holds; resolve that part and record the rest), `Disproved` (current evidence contradicts the claim), `Stale` (already fixed or no longer maps to current code), or `Carried forward` (valid but needs broader scope, new authority, or a user decision; name what it waits on).
- Each unselected finding is `Not selected`: listed without reverification, and it still counts toward the gate.
- Each `Intentional change` row that a selected finding or repair touches ends `Confirmed` or `Challenged`; untouched rows keep their detection status.
- Each `Not covered` row ends `Closed` or `Open`. A Bugbot gap is usually one concrete check, such as a product decision or a runtime or output comparison, so the fix phase may perform it: `Closed` records that check and its evidence, and a defect it reveals is a new finding handled under `New Findings`, not part of this repair. `Open` names the blocker and the concrete next step.

Severity sets the bar: a `high` finding ends `Fixed`, or `Disproved`, `Narrowed`, or `Stale` with evidence stronger than the report's, or `Carried forward` only when the fix needs authority this repair lacks. Push back with evidence rather than tone when the report covers a different scope or a stale branch, presents incomplete coverage as resolved, disagrees with its own ledger or graph rows, describes an intended product change as a regression, or misses a guard, fallback, or idempotency control that now lives elsewhere; state what the report got right, what no longer applies, and what verification would settle the rest. Current code and tests are behavioral evidence, not product authority, and lint, typecheck, or unrelated green tests never disprove a claim.

## Reverify And Repair

1. Work in the confirmed repository and read its applicable instructions.
2. Inspect Git status and preserve unrelated user changes, staged state, and untracked files. Before the first edit, record a pre-repair snapshot with the snapshot command under `Resolve The Change Set` in `SKILL.md`, so a later `repair delta` review can isolate this repair from the changes it repaired.
3. Reverify each selected finding against the current code and its causal path. Mark stale, already-fixed, or disproved findings without editing for them. For a user-visible finding, first verify the current inputs, guards, outputs, and intended product changes as [visible-behavior.md](visible-behavior.md#resolving-visible-behavior-findings) describes.
4. Apply the smallest cohesive repair that removes the verified root cause while preserving intended behavior and public contracts. Never weaken production invariants or add anti-invariant guards solely to preserve outdated synthetic test expectations that depended on the buggy behavior; update the obsolete test expectation instead (or escalate when test edits fall outside authorized scope).
5. Include directly necessary tests when they are part of proving the confirmed repair. Do not turn a local fix into a broad refactor.
6. Run targeted tests, type checks, lint, builds, or non-destructive runtime checks in proportion to the affected behavior.
7. Inspect the resulting diff and confirm that each selected root cause is removed, no unrelated file changed, and the Git index, branches, and remotes were untouched.

Repair automatically after valid confirmation; do not ask for another approval for ordinary in-scope local edits or verification. Ask again before dependency changes, destructive actions, external mutations, or scope expansion.

Reuse verification that already covers the selected repair. Add tests for an observable failure or contract gap, and finish after relevant checks and required repository gates pass. Repeat or broaden verification only when another edit, failure, or unresolved concern warrants it. Do not claim verification safety from passing unrelated test suites or from self-review by the author or solution prescriber; state direct automated test coverage of the modified paths honestly, including when it is zero.

If verification fails, diagnose and adjust only while new evidence supports another correction within the confirmed scope. Do not repeat a failed approach blindly. Stop and report the remaining failure when the next attempt would broaden behavior, require new authority, or lack an evidence-backed in-scope correction.

Do not stage, commit, push, rebase, switch branches, deploy, publish, or modify external systems unless the user separately requests that exact action.

## New Findings

Targeted verification may expose another defect. Do not repair it automatically unless it is the same root cause and an inseparable part of the confirmed repair. Report every distinct new finding as unconfirmed work. A later message whose contextual intent is to address that finding is sufficient; do not require special syntax.

Do not start an automatic unbounded detect-fix-detect loop. A fresh Bugbot review is a separate user-requested phase. When a repair alters concurrency, locking, ownership, or asynchronous state-machine logic in code with zero direct automated tests, explicitly include a bounded delta re-scan recommendation in the repair summary: a fresh, independent `$bugbot` run with `Diff: repair delta` against the recorded pre-repair snapshot rather than treating unrelated passing suites or author/prescriber self-review as verification safety.

## Output

Return a concise Markdown summary containing:

- source Bugbot report ID and directory, or the legacy report or feedback source
- the disposition ledger:

  | ID / surface | Severity or status | Disposition | Evidence | Next action |
  | --- | --- | --- | --- | --- |

- affected files for each fix, and the pre-repair snapshot tree ID
- the overall gate status: unselected findings, open `Not covered` rows, and challenged intentional changes still count, so a resolved subset does not clear the gate
- verification commands, outcomes, and direct test coverage (explicitly noting when modified paths have zero direct automated tests rather than claiming safety from unrelated passing suites)
- bounded delta re-scan recommendation (a fresh, independent `$bugbot` run with `Diff: repair delta` against the pre-repair snapshot) whenever the repair altered concurrency, locking, or async state machines with zero direct automated tests
- distinct new or remaining issues that still require confirmation
- confirmation that Git staging, commits, branches, remotes, and external systems were left unchanged
