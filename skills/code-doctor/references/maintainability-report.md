# Report Directory Template

Use this tb format inside the maintainability directory. Keep fixed Markdown headings (`## Report Contract`, `## Scope`, `## Review Snapshot`, `## Findings Index`, `## Ledgers`), bullet keys (`Report type`, `Report ID`, `Reviewed HEAD`, `Input fingerprint`, `Snapshot consistency`, `Completion`, `Recommendation`, `Findings count`, `Must-review now`), card H1 format (`# F<n> <Severity> - <Title>`), card field labels (`Surface`, `Look here first`, `Confidence`, `Impact`, `Structural failure`, `Simpler path`, `Needed context`, `Evidence`), and status/threshold tokens verbatim in English so `scripts/check_report.py` can validate them; prose may follow the user's language.

## Layout

```text
<report-dir>/
├── README.md     entry point: contract, scope, snapshot, findings index, optional clusters, ledgers, verification
├── findings/
│   └── F<n>.md   one card per finding; omit the folder when there are no findings
├── coverage.md   recursive coverage ledger (or split coverage/<area>.md parts linked from README.md)
└── files.md      file inventory with 350-line diagnoses (or split files/<area>.md parts linked from README.md)
```

## README.md

Replace every placeholder before running `scripts/check_report.py`. Place `Complete` or `Incomplete` at the very start of `Completion`. Standardize `Input fingerprint` as `sha256-<hex>` (from `scripts/review_snapshot.py inspect`, or `N/A for pasted code`). `Parent report` and `Inherited settlements` are optional on standalone reviews and required on `post-fix delta` reports. Include `## Remedy / Subsumption Clusters` whenever two or more findings share one diff-introduced mechanism or one subtractive/canonical-owner decision eliminates multiple cards; omit that section when findings are independent or zero.

```markdown
# Code Doctor · Maintainability

## Report Contract

- Report type: `thermobot`
- Report ID: `tb-YYYYMMDD-<random-id>`
- Review date: `YYYY-MM-DD`
- Report directory: `[absolute or repository-relative path]`
- Repository root: `[absolute path]`
- Artifact status: `Fixed review input; do not rewrite during repair`

## Scope

- Scope reviewed: `[uncommitted changes | staged diff | commit range | branch diff | file set | pasted code | post-fix delta of report ID]`
- Baseline: `[full resolved commit or tree ID | provided snippet context]`
- Reviewed HEAD: `[commit SHA | N/A for pasted code]`
- Input fingerprint: `[sha256-<hex> | N/A for pasted code]`
- Snapshot consistency: `[Matches reviewed snapshot | Drifted - details]`
- Parent report: `[None | tb, bb or cd parent ID]`
- Inherited settlements: `[None | settled intent and disproved claims carried forward]`
- Intent sources: `[None found | requirements, issue, PR description, design or migration notes]`
- Completion: `[Complete within reviewed scope | Incomplete - exact uncovered areas]`
- Assumptions: `[None | inferred scope, baseline, unreviewed branch commits or out-of-index edits notice, environment, or product intent]`

## Review Snapshot

- Recommendation: `[Block | Changes requested | Discuss | Pass with caveat | Pass]`
- Why now: `[one sentence explaining the structural quality decision]`
- Findings count: `Blocker [n] | Major [n] | Minor [n] | Question [n]`
- Must-review now: `[top 1-3 F# findings, or None]`
- Coverage confidence: `[high | medium | low]`
- Biggest blind spot: `[short phrase, or None identified]`

## Findings Index

[If no findings exist, write `No structural findings identified in the reviewed scope.` Otherwise add one row per finding, ordered by severity with consecutive IDs `F1`, `F2`, ..., each linking its matching card.]

| ID | Severity | Surface | Structural risk | Confidence |
| --- | --- | --- | --- | --- |
| [`F1`](findings/F1.md) | `[Blocker, Major, Minor, or Question]` | `[file, module, component, API, helper, ownership boundary, state model, type boundary, test, or config]` | `[one-line risk or open question]` | `[high, medium, or low]` |

## Remedy / Subsumption Clusters

[Optional: include when two or more findings share one root mechanism or one subtractive/canonical-owner decision eliminates multiple cards (cross-referencing paired `B#` IDs when known); omit when findings are independent.]

| Cluster | Findings | Root mechanism | Subtractive / root-cause remedy |
| --- | --- | --- | --- |
| `C1` | `F4, F6` | `[shared diff-introduced sub-mechanism or boundary drift]` | `[revert/narrow non-essential sub-mechanism first, or single canonical-owner move]` |

## Ledgers

- [Recursive coverage ledger](coverage.md): `[candidate count by status]`
- [File inventory](files.md): `[file count; files >= 350 lines]`

## Verification Commands

- `[read-only command and key outcome]`
```

Do not pre-assert `check_report.py -> OK` inside `README.md` before running the checker; run it after writing the directory and report the result in chat.

## findings/F<n>.md

Write one card per finding (`# F1 Blocker - ...`, using `Blocker`, `Major`, `Minor`, or `Question`). For `Question`, replace `Simpler path` with `Needed context: [intent, ownership, or constraint that decides the gate]`. Evaluate **subtractive remedies** (reverting, deleting, or narrowing a newly added non-essential sub-mechanism or unsupported branch) before prescribing forward state-machine or parser machinery in `Simpler path`, and when reviewing both lenses, cross-reference corroborated `B#` IDs without prescribing deeper complexity than resolving `B#` requires.

```markdown
# F1 Blocker - [Short title]

- Surface: `[file, module, component, API, helper, ownership boundary, state model, type boundary, test, or config]`
- Look here first: `[primary](/abs/path/file.ts#L10)`, `[secondary](/abs/path/other.ts#L42)`
- Confidence: `[high, medium, or low]`

Impact: `[one or two sentences: maintainability, ownership, or change-cost harm and why it earns this severity]`

Structural failure:

- Expected: `[simpler or subtractive model, canonical owner, cohesive boundary, invariant, or threshold]`
- Current: `[what the reviewed change does instead]`

Simpler path: `[one to three sentences: subtractive removal/narrowing of non-essential diff additions first, or responsibility split, canonical-ownership move, helper reuse, or type model; for threshold findings, how dependency fan-out narrows]`

Evidence:

- `[file:line pointers, line counts, search/command results, paired B# cross-references when applicable, or missing proof]`
```

## coverage.md

Account for every changed structural area and sweep candidate. Every indexed `F#` must appear in at least one row as `Finding F#` or `Merged into F#`. Every dismissal, exception, and gap must satisfy `Evidence And Exclusion Bar` #1–#6 ([../SKILL.md](../SKILL.md#evidence-and-exclusion-bar)):

- `Source`: `initial inventory`, `discovered from F#` (uppercase indexed `F#`), or `discovered from trace`.
- `Status`:
  - `Finding F#` (or `Finding F1, F2`) / `Merged into F#` (uppercase indexed `F#`)
  - `Reviewed - no issue` (requires concrete structural evidence in `Evidence / next step`)
  - `Intentional exception` (requires scope, owner, exit trigger, and outside-diff source per [shortcut-lenses.md](shortcut-lenses.md#intentional-exceptions))
  - `Not review-relevant`
  - `Not covered` (requires non-empty blocker + next step and forces `Completion` to start with `Incomplete`)

```markdown
# Recursive Coverage Ledger

| Area / candidate | Source | Entry points | Status | Evidence / next step |
| --- | --- | --- | --- | --- |
| `[area or candidate]` | `[initial inventory, discovered from F#, or discovered from trace]` | `[file or entry-point links]` | `[Finding F#, Finding F1, F2, Merged into F#, Reviewed - no issue, Intentional exception, Not review-relevant, or Not covered]` | `[concrete structural conclusion, exception scope/owner/exit trigger/source, or blocker plus concrete next step]` |
```

## files.md

Include one row per changed or untracked file in scope (or one synthetic snippet row for pasted code), using exact physical `wc -l` counts against `>= 350`:

- `Class`: `source`, `test`, `config`, `docs`, `generated`, or `vendored`.
- `Threshold`: `under 350` (`Current < 350`), `crossed 350` (`Baseline < 350` and `Current >= 350`), `already over 350` (`Baseline >= 350` and `Current >= 350`), or `excluded` (non-source classes, lockfiles, snapshots, fixtures, monolithic external formats, or prior review reports).
- `Boundary diagnosis and decision`: `<diagnosis>; <decision>` or `<decision>` using explicit clauses:
  - `Finding F#` (or `Finding F1, F2`) or `Merged into F#` (valid on any threshold).
  - `waived - <reason>` (concrete reason corroborated per `Evidence And Exclusion Bar` #1–#2: cohesive `>= 350` single-owner file; `already over 350` shrinkage or minor non-growth touch; or `already over 350` bounded wiring touch whose new domain logic already lives in its canonical separate owner without adding a responsibility or entrenching a bad boundary, where extracting stateful/async plumbing from a `0%`-direct-test legacy host carries disproportionate regression risk).
  - `excluded - <reason>` (only with `Threshold: excluded`).
  - `reviewed - no issue` (only with `Threshold: under 350`).
  - `not covered - <blocker and next step>` (forces `Completion` to start with `Incomplete`).

```markdown
# File Inventory

| Path | Class | Baseline lines | Current lines | Threshold | Boundary diagnosis and decision |
| --- | --- | ---: | ---: | --- | --- |
| `[path]` | `[source, test, config, docs, generated, or vendored]` | `[n]` | `[n]` | `[under 350, crossed 350, already over 350, or excluded]` | `[diagnosis; Finding F#, Merged into F#, waived - reason, excluded - reason, reviewed - no issue, or not covered - blocker and next step]` |
```

Validate the whole bundle as described in [scope](scope.md#report-layout).
