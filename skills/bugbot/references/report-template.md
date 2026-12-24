# Report Directory Template

A Bugbot report is a directory, so a large review stays navigable and the fix phase can open only the files it needs. Keep the fixed headings, bullet keys, finding-file H1 format (`# B<n> <severity> - <Title>`), and status tokens verbatim in English so every report reads the same way; prose may follow the user's language.

## Contents

- Layout
- README.md: contract, scope, snapshot, findings index, ledger links
- findings/B<n>.md: one file per finding
- coverage.md: detection coverage ledger
- evidence.md: graph deltas, diff inventory, commands, dismissals, blind spots
- Consistency Check: what to compare before handoff

## Layout

```text
<report-dir>/
├── README.md     entry point: contract, scope, snapshot, findings index, ledger links
├── findings/
│   └── B<n>.md   one file per finding; omit the folder when there are no findings
├── coverage.md   detection coverage ledger
└── evidence.md   evidence appendix: behavior graph deltas, diff inventory, commands, dismissals, blind spots
```

When the coverage ledger would run to several hundred rows, split it by top-level area into `coverage/<area>.md` in place of `coverage.md`, and link every part from `README.md`.

## README.md

Replace every placeholder before handoff. Place `Complete` or `Incomplete` at the very start of the `Completion` value.

```markdown
# Bugbot Report

## Report Contract

- Report type: `bugbot`
- Report ID: `bb-YYYYMMDD-<random-id>`
- Review date: `YYYY-MM-DD`
- Report directory: `[absolute or repository-relative path]`
- Repository root: `[absolute path]`
- Artifact status: `Fixed review input; do not rewrite during repair`

## Scope

- Diff mode: `[branch changes | commit range | uncommitted changes | repair delta]`
- Requested base: `[branch, revision range, pre-repair snapshot tree ID, or None]`
- Resolved baseline: `[merge-base commit | range start commit | HEAD commit | pre-repair snapshot tree]`
- Reviewed HEAD: `[commit ID]`
- Reviewed target: `[current working tree plus untracked non-ignored files | staged index | commit range end | current snapshot tree]`
- Input fingerprint: `[SHA-256 and construction: tracked binary diff plus sorted untracked paths/content hashes when working tree is in scope; exclude the new report directory and out-of-scope prior reports, retain explicitly requested review documentation | for repair delta, the pre-repair and current snapshot tree IDs]`
- Snapshot consistency: `[unchanged at handoff | reconciled changes | drift causing incomplete coverage]`
- Changed files: `[count]`
- Completion: `[Complete within reviewed scope | Incomplete - exact uncovered candidates]`
- Custom instructions: `[None | concise summary]`
- Assumptions: `[None | scope, baseline, unreviewed branch commits outside scan, environment, or intent assumptions]`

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
| [`B1`](findings/B1.md) | `[high / medium / low]` | `[category]` | [path:start-end](/absolute/path#Lstart) | `[title]` |

## Ledgers

- [Detection coverage ledger](coverage.md): `[row count by status]`
- [Evidence appendix](evidence.md): `[graphs built, dismissed candidates, blind spots]`
```

## findings/B<n>.md

Write one file per finding, named by its ID, with the severity in plain lowercase in the heading.

```markdown
# B1 high - [Title of 8 words or fewer]

- Category: `[category]`
- Severity basis: `[the effect, who reaches it and how readily, and whether it recovers or can be undone]`
- Location: [repository-relative path:start-end](/absolute/path#Lstart)
- Confirmation selector: `B1`

Description: `[concise root cause and production impact]`

Rationale: `[why the reviewed change introduced a production bug]`

Evidence:

- `[changed-line evidence]`
- `[caller, callee, contract, state, test, or runtime evidence proving the causal path]`
```

## coverage.md

Account for every changed area, its affected behaviors, every touched user-visible surface, and every meaningful candidate added by the recursive sweep. Use event sequences for stateful behavior and input/output cases for stateless behavior; include relevant intermediate outcomes. Expected behavior needs a source, not just an assertion that the implementation is intended.

`Ledger Statuses` in [../SKILL.md](../SKILL.md) defines each status, and `Excluding A Candidate` defines the evidence a dismissal needs. In the row itself:

- `Reviewed - no bug found` names the examined case and what excludes an introduced bug: the invariant that prevents it, the baseline code that already had it, or the missing trigger. It does not claim exhaustive safety. For shared or unkeyed mutable state, name both the non-normal exit paths and the codebase writers you checked.
- `Intentional change` names the product decision and its source outside the diff.
- `Not covered` names the blocker and the concrete next step. Repeat it under `Blind Spots` in `evidence.md` when it is an unresolved protocol divergence, an uninspected caller, observer, or writer cluster, or an unverified dependency or platform assumption.

A test gap that does not change the conclusion, because production behavior is settled statically, goes under `Blind Spots` only.

```markdown
# Detection Coverage Ledger

| Area / behavior / candidate | Changed entry point | Trigger / event sequence | Expected behavior and source | Status | Evidence / exclusion / next step |
| --- | --- | --- | --- | --- | --- |
| `[candidate]` | `[repository-relative path:start-end]` | `[input or ordered events, relevant identity/scope and intermediate outcome]` | `[contract and its source]` | `[Finding B# / Intentional change / Reviewed - no bug found / Not production-relevant / Not covered]` | `[static causal trace, existing test, or authorized runtime evidence; for an intentional change, the product decision and its source outside the diff; for dismissal, the invariant excluding failure; for uncovered work, blocker and concrete next step]` |
```

## evidence.md

```markdown
# Evidence Appendix

## Behavior Graph Deltas

[One row per touched user-visible or unknown-impact surface for which a scoped behavior graph was built (see visible-behavior.md). If none was useful, write `None built - [reason]`.]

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

## Consistency Check

Before handoff, compare the files with each other and correct any mismatch. These are facts about the written report, so nothing about the check goes into it:

- Every indexed finding has exactly one file under `findings/`, and every finding file is indexed.
- Severity counts match the finding files, and the recommendation follows the mapping in `SKILL.md`.
- Every changed area, affected behavior, touched user-visible surface, and recorded candidate has a ledger row.
- Every `Finding B#` row resolves to a finding file, and every `Behavior Graph Deltas` row links to a ledger row or finding.
- Every touched user-visible or unknown-impact surface has graph or direct path evidence, or is `Not covered`.
- Every `Intentional change` row names its source, and every `Not covered` row names a blocker and next step.
- `Completion` is `Incomplete` when any `Not covered` row exists.
- Every split ledger part is linked from `README.md`, and no template placeholder remains.
- The recorded snapshot still matches the reviewed inputs.
