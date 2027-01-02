# Investigation and Root-Cause Ledger

Use one evolving Markdown ledger for a [bug investigation](bug-investigation.md) that crosses a handoff, spans multiple runs or needs durable evidence. Code Doctor owns the cause, decisions, verification verdict and retention. `$debug` records the capture plan, collector and run history, evidence limits and instrumentation cleanup in the same ledger. Reuse a ledger from an earlier capture when the user asks for diagnosis later.

Omit sections that do not apply, including live session fields for archived evidence and failure or hypothesis fields for a baseline. Keep a short single-turn investigation in the response unless the user or project requires a document. Respect read-only restrictions.

## Table of contents

- Creation and placement
- Update rules
- Status model
- Collector-session history
- Reproduction-run history
- Root-cause proof
- Template
- Retention and cleanup

## Creation and placement

Create or resume the ledger before the first handoff or expensive reproduction. Give `$debug` its path when requesting capture.

1. Use an established incident or RCA directory when the user requests durable evidence.
2. Otherwise use `.debug-logs/<INVESTIGATION_ID>.root-cause.md` as an ephemeral ledger.
3. Keep the path inside the authorized workspace and never overwrite an unrelated report.

For each planned run, record the plan path, purpose, contract and evidence recipient. Both `captureContract` and `failureContract` can return to the same investigation. Keep routing and decisions in the ledger, outside the plan JSON.

## Update rules

Read the current ledger before updating it. Append material transitions, including changed hypotheses, a capture plan, collector reuse or replacement, completed runs and evidence quality, diagnosis, repair decisions, failed or successful verification and cleanup.

Preserve rejected and superseded paths with the evidence that displaced them. Do not retry one without new contradictory evidence. Separate verified facts from inference, and separate root cause from enabling conditions and downstream symptoms.

Before preparing another run, preserve the completed plan and append its run to the history. Never rewrite its ID, purpose, owner, delegation, evidence reference or terminal status.

On continuation with an active bundled collector, use `$debug` to resume the exact ready file and verify the session identity and recording state against the ledger. A new run or turn reuses the same healthy session. Preserve prior evidence and record the reason for any replacement.

## Status model

Use these document statuses:

- `Planning`
- `Instrumented`
- `Awaiting reproduction`
- `Analyzing`
- `Confirmed root cause`
- `Diagnosis complete; repair not in scope`
- `Repair applied; awaiting verification`
- `Root cause repaired and verified`
- `Prior repair verified`
- `Still failing`
- `Incomplete`

Use these hypothesis statuses, matching the coverage plan:

- `PENDING`
- `CONFIRMED`
- `REJECTED`
- `INCONCLUSIVE`
- `NOT_REACHED`
- `SUPERSEDED`

Use `NOT_REACHED` only when enclosing evidence proves the flow terminated or branched before the hypothesized path. Treat an otherwise missing probe as `INCONCLUSIVE`.

For an active bundled collector's log, enter `Analyzing` only after `$debug` confirms frozen recording. For a saved export, archive or stopped session, record the source, known cutoff and gaps and analyze directly. Lost connectivity alone cannot establish that the log is static. Record handoff completion, runtime checkpoint and delivery confidence separately. A user completion message ends the handoff even when the checkpoint is missing.

## Collector-session history

Record each session's creator, ownership, cleanup policy and identity at startup. Keep at most one active session and retain earlier sessions in chronological order. A successful `resume` updates the matching entry without changing recording state or establishing ownership. Leave mismatched or unverified sessions intact. Never record tokens.

Use statuses such as `active`, `missing`, `unreachable`, `replaced`, and `stopped`. Start another session only after recording that the active ready file is missing or unreachable, or the user or host's explicit isolation/replacement directive. A new run alone never adds a collector-session entry.

## Reproduction-run history

Record each handoff, including observations, normal baselines and incomplete runs. Separate the user's completion report from runtime checkpoint and delivery evidence. Record available counts and any limits. Run ownership stays fixed. For non-user ownership, record the delegation target, scope, effective run ID and current-user directive. A request to analyze completed evidence changes neither the completed run nor any future run owner.

## Root-cause proof

Require evidence for all three links:

1. The originating invalid state, decision, ordering, or external result.
2. Its propagation across the relevant boundaries.
3. The observed symptom under the failure contract.

Cite the relevant inputs, source locations and results. For captures, include run, parent flow, operation, correlation or request, sequence/time, probe ID and bounded values. Do not promote a hypothesis from correlation alone.

For an in-scope repair, additionally record:

- the owning boundary and violated invariant;
- why the repair eliminates the causal mechanism;
- why every changed layer is necessary and unrelated cleanup is excluded;
- an independent check of the same invariant, including comparable probe results when used.

## Template

Adapt the sections to the evidence available. Keep only applicable fields and avoid copying sensitive data.

```md
# Root-Cause Investigation

## Scope

- Debug date: `YYYY-MM-DD`
- Goal: `[observation objective or reported failure]`
- Workspace: `[absolute path]`
- Investigation ID: `[investigation]`
- Active session ID: `[session or none]`
- Active ready file: `[exact path or none]`
- Active evidence file: `[NDJSON path or none]`
- Active session ownership: `[owned | host-provided | shared | unknown | none]`
- Active recording state: `[live | frozen | unknown | none]`
- Current plan: `[path or none]`
- Debugger strategy: `[attached | unavailable | unsafe]` — `[reason]`
- Status: `[status]`
- Reproduction cost: `[low | medium | high | single opportunity]`
- Constraints: `[list]`

## Failure Contract

- Expected: `[observable behavior]`
- Observed: `[observable failure]`
- Trigger: `[smallest realistic flow]`
- Scope and frequency: `[details]`
- Last known good: `[boundary or unknown]`

## Coverage

- Plan validation: `[passed at timestamp]`
- Initial / deferred breakpoints: `[counts]`
- Boundaries / hypotheses / probes: `[counts]`
- Reviewed cause-family exclusions: `[families and reasons]`
- Observer and privacy controls: `[summary]`
- Residual ambiguities: `[list]`

## Collector Sessions

- `[sessionId]` — `[startedAt]` in `[workspaceRoot]`
  - Files and endpoint: `[readyFile]`, `[logFile]`, `[endpoint]`
  - Creator, ownership and cleanup policy: `[who]`, `[owned | host-provided | shared | unknown]`, `[policy]`
  - Status and recording: `[active | missing | unreachable | replaced | stopped]`, `[live | frozen | unknown]`
  - Replacement reason: `[if applicable]`

## Reproduction Runs

- `[runId]` — `[observation | baseline | failing | blind-spot | verification]`
  - Plan and recipient: `[path]`, `[captureContract | failureContract]`, `[user or investigation ID]`
  - Owner and delegation: `[user | agent | external]`, `[if delegated, target, scope, effectiveRunId and current-user directive]`
  - Handoff completion and checkpoint: `[user report or observed completion]`, `[terminal | bounded observation | missing]`
  - Closure and delivery: `[cutoff and producer/flush status]`, `[source/accepted/persisted counts or limitations]`
  - Evidence: `[complete | incomplete with reason]`, `[frozen | stable snapshot | offline | blocked]`, `[path and bounded filter]`

## Current Root Cause

- Root cause: `[precise mechanism or Not proven]`
- Confidence: `[high | medium | low]`
- Origin: `[first invalid boundary/location]`
- Enabling conditions: `[list]`
- Downstream symptoms: `[list]`

Causal chain:

1. `[origin and evidence]`
2. `[propagation and evidence]`
3. `[symptom and evidence]`

## Evidence Timeline

| Run | Parent flow / operation | Sequence/time | Probe | Evidence | Interpretation |
| --- | --- | --- | --- | --- | --- |
| `initial` | `[ids]` | `[sequence/time]` | `[probeId]` | `[bounded values]` | `[what this proves]` |

## Hypothesis Dispositions

| ID | Status | Decisive evidence | Residual ambiguity |
| --- | --- | --- | --- |
| `H-...` | `CONFIRMED` | `[evidence]` | `[none or detail]` |

## Investigation Ledger

| Attempt | Trigger | Evidence reviewed | Decision | Blind spot closed / next authorized step |
| --- | --- | --- | --- | --- |
| `1` | `initial plan` | `[plan and paths]` | `[validated]` | `[coverage]` |

## Repair and Verification

- Resolution scope: `[diagnosis only | repair in scope | verification only]`
- Repair: `[file/function/behavior or Not applied]`
- Mechanism eliminated: `[mechanism]`
- Invariant restored: `[invariant]`
- Scope rationale: `[causal necessity]`
- Verification run: `[runId or Not run]`
- Verification status: `[Not run | Passed | Failed | Inconclusive | Blocked]`
- Before/after evidence: `[same checks or probe IDs and selected values]`

## Rejected or Superseded Causes

- `[theory]` — `[status]` — `[decisive evidence]`

## Cleanup and Retention

- Release to `$debug`: `[pending | released and confirmed | blocked with reason | not applicable]`
- Temporary probes: `[present | removed and verified]`
- Temporary debug logs: `[enabled | removed/disabled and verified]`
- Breakpoints/debugger statements: `[present | removed and verified]`
- Location state: `[active count | synced empty]`
- Collector artifacts: `[present | deleted | retained paths and reason]`
- Plan and ledger: `[ephemeral | retained by request/convention | deleted]`

## Open Questions

- `[remaining uncertainty or none]`
```

## Retention and cleanup

Keep the plans and ledger through reruns, intermediate log clears, failed verification and incomplete investigations. Before clearing or stopping a collector, have `$debug` preserve requested, incomplete and still-needed evidence with a verified copy or, for a stop, `--keep-artifacts`. Leave the original intact if preservation fails.

When [finishing the investigation](bug-investigation.md#finish-the-investigation), record the outcome and release capture resources even for failed or inconclusive verification alone. Keep them available while awaiting reproduction or an authorized follow-up run. Verify cleanup of owned files directly, including ignored paths. Remove only unneeded, owned ephemeral artifacts. Respect durable RCA conventions and preserve unresolved work and shared or unverified resources.
