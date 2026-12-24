# Report-Scoped Fix Workflow

Use this workflow only for the `fix` phase selected by `SKILL.md`.

## Validate Confirmation

Before editing:

1. Resolve the immutable source report from `Source Report` or the unambiguous report directory in the preceding Bugbot handoff. A current report is a directory: read its `README.md` completely, confirm it declares `Report type: bugbot` and that its index and `findings/` files agree, then read the finding files for the selected findings. Open `coverage.md` or `evidence.md` only when a selected finding, an open surface, or the gate status depends on them. A single-file report from an earlier version of this skill is still valid; read it completely. Two other sources are also valid:
   - A legacy `regression-review` report (`User-Visible Regression Audit`): read it completely and keep its `F#` IDs. Treat `Block` cards as `high` findings and `Watch` cards as `low` findings. A `Discuss` card recorded unclear severity, intent, or runtime effect, so it is an unconfirmed candidate rather than a `medium` finding: reverify it before any edit, repair it only once current evidence proves the regression, at the severity that evidence supports, and otherwise end it `Disproved` or `Carried forward` with the product decision or evidence it waits on. Its `I#` items become `Intentional change` rows and its `Coverage Ledger` the detection ledger. Its graph rows become `Behavior Graph Deltas` but were numbered `B1`, `B2` there: refer to them as `G1`, `G2`, and so on, so a `B#` never names a graph row when it should name a finding.
   - Defect or regression feedback that is not a report, such as PR review comments, when the user explicitly invoked Bugbot on it: normalize each material claim into a stable ID (`C1`, `C2`, and so on), record its actual source, and give it the severity its claimed impact would carry if proven, by the levels under `Severity` in [../SKILL.md](../SKILL.md). Missing report sections alone do not require a fresh detection.

   For any source without a `findings/` folder, check by hand that the findings, ledger, and graph rows agree, and record any mismatch as an intake inconsistency before dependent edits.
2. Confirm repair intent and the selection with `Route And Authorization` in [../SKILL.md](../SKILL.md). Severity alone never defines a subset, and the user does not have to repeat the skill name, report location, or finding details already present. Report ID, finding ID, file, and location together identify a finding durably.
3. Reconcile checkout drift against the selected failure mode. Authorization holds while current evidence still identifies the same issue within the original scope; mark stale, already-fixed, or unmappable findings explicitly. If resolving drift requires a broader review or repair of a distinct finding, report the gap and request that additional scope.

The source report is fixed input: leave its files as they are and record progress in the disposition ledger instead.

## Disposition Ledger

Build the ledger before editing and keep it current. It accounts for the whole source, not only the selection:

- Each selected finding ends `Fixed`, `Narrowed` (only part of the claim holds; resolve that part and record the rest), `Disproved` (current evidence contradicts the claim), `Stale` (already fixed or no longer maps to current code), or `Carried forward` (valid but needs broader scope, new authority, or a user decision; name what it waits on).
- Each unselected finding is `Not selected`: listed without reverification, and it still counts toward the gate.
- Each `Intentional change` row that a selected finding or repair touches ends `Confirmed` or `Challenged`; untouched rows keep their detection status.
- Each `Not covered` row ends `Closed` or `Open`. A Bugbot gap is usually one concrete check, such as a product decision or a runtime or output comparison, so the fix phase may perform it: `Closed` records that check and its evidence, and a defect it reveals is a new finding handled under `New Findings`, not part of this repair. `Open` names the blocker and the concrete next step.

Severity sets the bar: a `high` finding ends `Fixed`, or `Disproved`, `Narrowed`, or `Stale` with evidence stronger than the report's, or `Carried forward` only when the fix needs authority this repair lacks.

Push back with evidence when the report:

- covers a different scope or a stale branch;
- presents incomplete coverage as resolved, or disagrees with its own ledger or graph rows;
- describes an intended product change as a regression;
- misses a guard, fallback, or idempotency control that now lives elsewhere.

State what the report got right, what no longer applies, and what verification would settle the rest. Current code and tests are behavioral evidence, not product authority, and lint, typecheck, or unrelated green tests never disprove a claim.

## Reverify And Repair

1. Work in the confirmed repository and read its applicable instructions.
2. Inspect Git status and preserve unrelated user changes, staged state, and untracked files. Before the first edit, record a pre-repair snapshot with the snapshot command under `Resolve The Change Set` in [../SKILL.md](../SKILL.md), so a later `repair delta` review can isolate this repair from the changes it repaired.
3. Reverify each selected finding against the current code and its causal path. Mark stale, already-fixed, or disproved findings without editing for them. For a user-visible finding, first verify the current inputs, guards, outputs, and intended product changes as [visible-behavior.md](visible-behavior.md#resolving-visible-behavior-findings) describes.
4. Apply the smallest cohesive repair that removes the verified root cause while preserving intended behavior and public contracts.
   - Before adding a local helper, normalizer, guard, or utility, search outward across the enclosing feature's helpers, sibling modules, shared packages, standard library, and declared dependencies, by domain concept and by the underlying primitive operation. Reuse an incumbent rather than adding a duplicate wrapper.
   - When an outdated synthetic test depended on the buggy behavior, update its expectation, or escalate when test edits fall outside the authorized scope. Keep production invariants intact: a guard added only to keep such a test green reintroduces the defect.
5. Include tests that are directly necessary to prove the confirmed repair, and keep a local fix local.
6. Run targeted tests, type checks, lint, builds, or non-destructive runtime checks in proportion to the affected behavior.
7. Inspect the resulting diff against the pre-repair snapshot (`git diff <pre-repair-snapshot>`). Each selected root cause is gone, no unrelated file or shared core layer was polluted, and the Git index, branches, and remotes are untouched.

Once repair is authorized, carry every selected finding to a disposition without asking again for ordinary in-scope edits or verification. A blocked item does not hold back the others, and a minor side effect of an in-scope repair goes in the summary rather than stopping the work. Treat warnings in the report, review comments, or another agent's notes as claims to check, not as rules that end the repair.

Ask first before dependency changes, destructive actions, external mutations, or scope expansion. Staging, committing, pushing, rebasing, switching branches, deploying, publishing, and modifying external systems each need the user's separate request for that action.

### Verification

Reuse verification that already covers the selected repair. Add tests for an observable failure or contract gap, and finish once the relevant checks and required repository gates pass. Repeat or broaden verification only when another edit, a failure, or an unresolved concern warrants it.

State direct automated test coverage of the modified paths honestly, including when it is zero. Unrelated passing suites and self-review by whoever wrote or prescribed the fix do not show that it is safe.

If verification fails, diagnose and adjust while new evidence supports another correction within the confirmed scope. Stop and report the remaining failure when the next attempt would repeat a failed approach, broaden behavior, require new authority, or lack an evidence-backed in-scope correction.

## Convergence And Anti-Snowball Gate

Repairs can cost more than the defects they remove. Check for that before stacking edits onto a previous repair or widening a localized fix:

- **Patch-induced complexity and cross-layer pollution.** A `low`-severity legacy fallback or contrived delimiter-collision edge case does not justify monkey-patching framework or editor internals (such as core editor transaction or deletion hooks), expanding fragile regex HTML parsing over arbitrary nesting, or leaking feature-specific syntax into neutral shared or core protocol packages. When a clean fix within the owning layer is not feasible, mark the item `Carried forward`, explain the architectural trade-off, and let the user decide.
- **Second-order regression stop-loss.** When evidence shows that an earlier repair patch on the same mechanism introduced a selected finding, stop layering forward patches, especially after two consecutive patch rounds on it or when a repair introduced a new `medium` or `high` regression. Prefer reverting or replacing the fragile patch with a simpler structural boundary (for example, moving live-mutation interception to a pure submit-time or output-time transform), or pause and present rollback versus redesign options to the user.
- **Scope growth.** Before handoff, compare the repair's touched files and net line delta against the pre-repair snapshot. If a localized fix widened into previously untouched modules or added disproportionate state machinery without direct tests, step back and simplify.

## New Findings

Targeted verification may expose another defect. Repair it only when it shares the root cause and is an inseparable part of the confirmed repair. Report every other new finding, unrelated cleanup, or materially broader behavior change as unconfirmed work; a later message whose contextual intent is to address it is enough.

A fresh Bugbot review is a separate phase that the user requests, so detect and fix never loop on their own. When follow-up verification is warranted, recommend a bounded **`Diff: repair delta`** scan against the recorded pre-repair snapshot, not a full rescan of previously reviewed uncommitted files. Always recommend it when the repair altered concurrency, locking, ownership, or asynchronous state-machine logic with zero direct automated tests.

## Output

Return a concise Markdown summary containing:

- source Bugbot report ID and directory, or the legacy report or feedback source
- the disposition ledger:

  | ID / surface | Severity or status | Disposition | Evidence | Next action |
  | --- | --- | --- | --- | --- |

- affected files for each fix, the pre-repair snapshot tree ID, and the repair scope delta against that snapshot (touched file count and net line delta, flagging any widening into previously untouched files)
- the overall gate status: unselected findings, open `Not covered` rows, and challenged intentional changes still count, so a resolved subset does not clear the gate
- verification commands, outcomes, and direct test coverage of the modified paths, including zero
- the bounded `Diff: repair delta` recommendation, when `New Findings` calls for one
- distinct new or remaining issues that still require confirmation
- confirmation that Git staging, commits, branches, remotes, and external systems were left unchanged
