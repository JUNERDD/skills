# Report Directory Template

Use this bb format inside the correctness directory. Keep the fixed Markdown headings, bullet keys, finding-file H1 format (`# B<n> <severity> - <Title>`), and status tokens verbatim in English so `scripts/check_report.py` can validate them deterministically; prose may follow the user's language.

## Layout

```text
<report-dir>/
├── README.md     entry point: contract, scope, snapshot, findings index, optional clusters, ledger links
├── findings/
│   └── B<n>.md   one file per finding; omit the folder when there are no findings
├── coverage.md   detection coverage ledger (or split coverage/<area>.md parts linked from README.md)
└── evidence.md   evidence appendix: behavior graph deltas, diff inventory, commands, dismissals, blind spots
```

## README.md

Replace every placeholder before running `scripts/check_report.py`. Place `Complete` or `Incomplete` at the very start of `Completion`. Standardize `Input fingerprint` as `sha256-<hex>` (from `scripts/review_snapshot.py inspect` for every fresh review). Include `## Remedy / Subsumption Clusters` whenever two or more findings share a diff-introduced root mechanism or one subtractive/canonical-owner decision eliminates multiple cards; omit that section when findings are independent or zero.

```markdown
# Code Doctor · Correctness

## Report Contract

- Report type: `bugbot`
- Report ID: `bb-YYYYMMDD-<random-id>`
- Review date: `YYYY-MM-DD`
- Report directory: `[absolute or repository-relative path]`
- Repository root: `[absolute path]`
- Artifact status: `Fixed review input; do not rewrite during repair`

## Scope

- Diff mode: `[branch changes | commit range | uncommitted changes | staged diff | repair delta]`
- Requested base: `[branch, revision range, pre-repair snapshot tree ID, or None]`
- Resolved baseline: `[merge-base commit | range start commit | HEAD commit | pre-repair snapshot tree]`
- Reviewed HEAD: `[commit ID]`
- Reviewed target: `[current working tree plus untracked non-ignored files | staged index | commit range end | current snapshot tree]`
- Input fingerprint: `sha256-<hex>`
- Snapshot consistency: `[unchanged at handoff | reconciled changes | drift causing incomplete coverage]`
- Changed files: `[count]`
- Completion: `[Complete within reviewed scope | Incomplete - exact uncovered candidates]`
- Custom instructions: `[None | concise summary]`
- Assumptions: `[None | scope, baseline, unreviewed branch commits or out-of-index edits notice, environment, or intent assumptions]`

## Detection Snapshot

- Recommendation: `[Block | Changes requested | Discuss | Pass with caveat | Pass]`
- Why now: `[one sentence explaining the decision]`
- Findings count: `high [n] | medium [n] | low [n]`
- Must-review now: `[top 1-3 B# findings, or None]`
- Coverage confidence: `[high | medium | low]`
- Biggest blind spot: `[short phrase, or None identified]`

## Findings Index

[If no findings exist, write `No introduced production bugs identified in the reviewed scope.` Otherwise add one row per finding, ordered by severity with consecutive IDs `B1`, `B2`, ..., each linking its finding file.]

| ID | Severity | Category | Location | Title |
| --- | --- | --- | --- | --- |
| [`B1`](findings/B1.md) | `[high / medium / low]` | `[category]` | `[path:start-end](/absolute/path#Lstart)` | `[title]` |

## Remedy / Subsumption Clusters

[Optional: include when two or more findings share one root mechanism or one subtractive/architectural remedy eliminates multiple cards (cross-referencing paired `F#` IDs when known); omit when findings are independent.]

| Cluster | Findings | Root mechanism | Subtractive / root-cause remedy |
| --- | --- | --- | --- |
| `C1` | `B1, B6` | `[shared diff-introduced mechanism or contract gap]` | `[revert/narrow non-essential sub-mechanism first, or single canonical-owner fix]` |

## Ledgers

- [Detection coverage ledger](coverage.md): `[row count by status]`
- [Evidence appendix](evidence.md): `[graphs built, diff inventory count, dismissed candidates, blind spots]`
```

## findings/B<n>.md

Write one file per finding, named by its ID, with lowercase severity (`high`, `medium`, or `low`) and a title of **8 words or fewer** in the H1 heading.

```markdown
# B1 high - [Title of 8 words or fewer]

- Category: `[category]`
- Location: `[repository-relative path:start-end](/absolute/path#Lstart)`
- Confirmation selector: `B1`

Description: `[concise root cause and production impact]`

Rationale: `[why the reviewed change introduced a production bug, verified against baseline]`

Evidence:

- `[changed-line evidence]`
- `[caller, callee, contract, state, test, or runtime evidence proving the causal path]`
```

## coverage.md

Account for every changed area, affected behavior, touched user-visible surface, and meaningful candidate from the recursive sweep. Every `Intentional change`, `Reviewed - no bug found`, and `Not covered` row must carry concrete evidence satisfying the six rules in `Evidence And Exclusion Bar` ([../SKILL.md](../SKILL.md#evidence-and-exclusion-bar)), and every `Not covered` row forces `Completion` to start with `Incomplete`.

```markdown
# Detection Coverage Ledger

| Area / behavior / candidate | Changed entry point | Trigger / event sequence | Expected behavior and source | Status | Evidence / exclusion / next step |
| --- | --- | --- | --- | --- | --- |
| `[candidate]` | `[repository-relative path:start-end]` | `[input or ordered events, relevant identity/scope and intermediate outcome]` | `[contract and its source]` | `[Finding B# / Intentional change / Reviewed - no bug found / Not production-relevant / Not covered]` | `[causal trace or authorized runtime proof; outside-diff product source for Intentional change; invariant + non-normal/all-writer check for dismissal; blocker + concrete next step for Not covered]` |
```

## evidence.md

`Diff Inventory` row count must match `Changed files` in `README.md`, and every `G#` row in `Behavior Graph Deltas` must link to a valid ledger status and indexed `B#` findings.

```markdown
# Evidence Appendix

## Behavior Graph Deltas

[One row per touched user-visible or unknown-impact surface where a scoped behavior graph clarifies the delta (see visible-behavior.md). If none was useful, write `None built - <reason>`.]

| ID | Surface | Baseline path | After-change path | Delta | Ledger / finding link |
| --- | --- | --- | --- | --- | --- |
| `G1` | `[surface]` | `[Entry -> Input -> Guards -> Transform -> Output/effect]` | `[Entry -> Input -> Guards -> Transform -> Output/effect]` | `[changed input, moved or removed guard, changed transform, changed output, or none]` | `[Finding B# / Intentional change / Reviewed - no bug found / Not covered]` |

## Diff Inventory

| Path | Change status | Production surfaces considered |
| --- | --- | --- |
| `[repository-relative path]` | `[modified / added / deleted / renamed / untracked]` | `[contracts, callers, persistence, async effects, visible surfaces, tests, none, or unknown]` |

## Verification Commands

- `[read-only command and key outcome]`

## Dismissed Or Merged Candidates

[If none exist, write `None.`]

| Candidate | Decision | Reason / exclusion evidence |
| --- | --- | --- |
| `[candidate]` | `[dismissed / merged into B# / intentional change / not production-relevant]` | `[evidence]` |

## Blind Spots

[If none exist, write `None identified.`]

| Area | Why it remains unverified | What would resolve it |
| --- | --- | --- |
| `[candidate or surface]` | `[missing context, unavailable tool, credentials, runtime, or other blocker]` | `[specific next step]` |
```

Validate the whole bundle as described in [scope](scope.md#report-layout).
