---
name: debug
description: >-
  Capture runtime evidence with native breakpoints, structured probes, bounded
  reproductions and observation windows. Use for runtime instrumentation, traces,
  collector or dashboard operations, capture summaries and verification runs
  requested by $code-doctor. Route bug finding, causal analysis, product fixes
  and verification decisions to $code-doctor.
---

# Runtime capture

Collect the requested observations, check how completely they were recorded, and clean up the instrumentation. Limit source changes to authorized temporary instrumentation. Leave product behavior, hypothesis decisions, root-cause explanations and repair choices to `$code-doctor`.

## Route the request

- **Capture only.** Follow the requested flow or event window. Return observations, gaps and requested artifacts to the user, even if Code Doctor forwarded the request. A symptom supplied as context does not expand the task.
- **Find, explain or fix a bug.** Even when the user starts with `$debug`, pass the original request, restrictions and any existing evidence to `$code-doctor` before planning a new run. Load its `SKILL.md` through the host's skill registry or the installed sibling `../code-doctor/SKILL.md` relative to this skill root. Continue in that workflow. If the skill is unavailable, report that limitation and return the context to the calling agent. Keep standalone capture available.
- **Capture within a Code Doctor investigation.** Return the observations to that investigation, including an initial baseline with no suspected cause. Do not reroute the subtask or start another investigation.
- **Existing logs.** For an archive, export or stopped collector's saved log, go directly to [evidence summarization](references/runtime-debugging.md#evidence-summarization). Skip session commands, new plans and reproduction. For an active collector's log, apply the [recording lock](#analysis-recording-lock) before analysis.
- **Collector operation.** Use the [runtime reference](references/runtime-debugging.md) for the requested operation.

When a user completes an active reproduction, [close the run](#analysis-recording-lock) first. If they now request diagnosis or repair, transfer the evidence and any existing ledger to Code Doctor before cleanup. Keep the original reproduction owner.

## Session continuity

Use one ledger across handoffs, expensive captures and multiple runs. Update the supplied investigation ledger in place. For standalone capture use a short record in the authorized scratch area, such as `.debug-logs/<ID>.capture.md`. Record the task scope, return destination, [session identity and ownership](references/runtime-debugging.md#session-selection), recording state and cleanup policy. For each run record its purpose, contract, plan path, ID, owner, delegation, cutoff, completeness, evidence filters and cleanup. Never record credentials.

Read [runtime-debugging.md](references/runtime-debugging.md) before operating the session or resolving scripts. When continuing with an active bundled collector, run `scripts/debug_session.py resume --ready-file <READY_FILE>` against the exact active ready file and verify its identity against the ledger before reuse. Reuse a healthy collector and dashboard across replies, compaction and fresh run IDs. Never scan the workspace for another session, open a second dashboard or change recording mode on session resume. Replace only a missing or unreachable session or on an explicit isolation or replacement directive. Preserve prior evidence and record the transition.

## Plan and instrument

Choose the contract by the purpose of this run. Use `captureContract` to observe a flow, collect a normal baseline or measure an outcome without testing a causal hypothesis. Use `failureContract` to test supplied, falsifiable hypotheses. Either can return to Code Doctor. Record the recipient in the ledger, outside the plan. A later run may use a different contract in the same session.

1. Read [coverage-first-debugging.md](references/coverage-first-debugging.md) for the two plan shapes, probe mapping, breakpoint batches and validation gates. Read [browser-debugging.md](references/browser-debugging.md) for browser capture, application `fetch`, client streams or page lifecycle boundaries. Respect access and source-edit limits.
2. Inspect the requested path only as needed to locate observable boundaries, existing logging and safe instrumentation sites. Reuse project probes and correlation IDs. Confirm the trigger, constraints, natural terminal or bounded observation checkpoint and what must be visible. A checkpoint ends the observation window without ending a live business stream.
3. Write one plan for validation, location sync and expected-probe checks. Validate with `python3 scripts/debug_plan.py validate <PLAN_FILE>` from this skill root before temporary edits and after finalizing locations. Review semantics as well as schema. Reject unjustified deferrals, occurrence suppression, privacy leaks or steps that exist only to close collection. Report unvalidated plans as such.
4. When attached and safe, install every justified, nonredundant initial native breakpoint before the first run or continue. At a pause, inspect the planned state and install the full newly resolved batch before continuing. For unsafe or unavailable pausing, record the candidate set and explicit deferrals and use non-pausing probes. A pause or raw logpoint cannot establish all-occurrence coverage.
5. Reuse an authoritative project or host logger first. Otherwise start the bundled collector once with `scripts/debug_session.py start` and use the runtime's native HTTP client for `POST /ingest`. Direct NDJSON append requires a collector-free single writer or process-safe lock. For a newly established local session leave dashboard auto-open enabled unless the host has no usable graphical browser.
6. Follow the [temporary source markers](references/runtime-debugging.md#temporary-source-markers) and [helper resolution](references/runtime-debugging.md#project-local-helper-references) rules. Keep every temporary block within paired, non-nested `#region agent log` or `#region agent log config` and `#endregion` comments. Verify marker pairing, actual helper resolution per importer and a relevant native syntax, type or build check. Keep one owner per producer and detach the old one on replacement.
7. Pass the [coverage gate](references/coverage-first-debugging.md#coverage-gate) and [session checks](references/runtime-debugging.md#health-clear-and-restart-rules) before reproduction. Sync the current locations, verify a smoke event through the real adapter and separate it from the run. Check the refreshed recording state. A failed dashboard open does not block a healthy live collector.

## Event contract

- Preserve one independently serialized event per execution of an active probe. Bound payloads and choose fewer sites before activation if necessary. Never sample, throttle, filter, coalesce, aggregate, deduplicate or suppress occurrences. A multi-event envelope changes framing only.
- Include `runId`, stable `probeId`, the plan's `hypothesisIds` (empty for `captureContract`), `location`, `event` and `timestamp`. Add correlation and ordering across async, process and service boundaries. Use a contiguous logging `sequence` per run and correlation for streams. Preserve it across producer replacement and store domain ordinals separately.
- Redact sensitive data at source. Avoid blocking or altering the product path. Surface serialization, adapter and delivery errors. Never automatically retry ambiguous writes or requests rejected by the recording gate. The collector provides no replay or deduplication guarantee.

## Reproduction runs

Each new run has a fresh `runId` and defaults to `run.reproductionOwner: "user"`. A user may explicitly assign the initial runtime investigation to the agent for the remaining runs or delegate a particular run. Use `external` only for a designated operator. Record non-user delegation in `run.reproductionDelegation` with `target`, `scope` (`single-run` or `remaining-runs`), matching `effectiveRunId` and a faithful `currentUserDirective`. Omit it for user ownership.

Apply the same rule to follow-ups and verification. Never infer delegation from a skill handoff, agent capability, a test harness, reproduction cost or a request to analyze existing evidence. Preserve the completed plan and run history before preparing the next run. Execute a validated agent-owned run directly. For user ownership, follow the handoff below.

## User reproduction handoff

Follow the [handoff checks](references/runtime-debugging.md#reproduction-handoff). Immediately before handoff, refresh `debug_session.py dashboard-status --ready-file <READY_FILE>` and require live recording for a bundled collector. Copy its exact `line` first. For a collector-free logger, use the unavailable dashboard line and state the actual logging path in Coverage. Use the following rendered Markdown with blank lines between sections. For `captureContract` replace **Failure contract** with **Capture objective** and list the objective, scope and trigger.

```markdown
Dashboard: <status> — <dashboardUrl-or-unavailable> (frontend confirmed: <true|false|unknown>; recording: <live|frozen|unknown>) [— error: <non-empty error>]

### Failure contract

- **Expected:** <expected behavior>
- **Observed:** <observed behavior>
- **Trigger:** <smallest realistic trigger>

### Coverage

- **Observations:** <requested boundaries and supplied hypothesis mappings, if any>
- **Breakpoints and probes:** <initial, deferred, active and shared counts>
- **Recording:** <logging path, every occurrence, privacy and observer controls>

### Residual ambiguities

- <None or each explicit gap>

### Reproduction

1. <exact product steps>
2. <observe the natural product result and briefly report completion and what happened>
```

End with the reproduction list and wait. Never require an extra product action, DevTools command, injected page-global helper or manual Stop/Freeze just to start or finish logging. Use console interaction only when intrinsic to the trigger or explicitly chosen by the user after a no-console alternative.

## Interpreting reproduction replies

Interpret a reply in context. A clear completion report such as “已复现” ends the wait immediately without a prescribed phrase or extra confirmation. A status question or intermediate observation alone leaves the run open. The user's report ends the handoff. Check runtime completion and delivery separately.

## Analysis recording lock

Apply this procedure when closing an active capture. For an already frozen run, verify the lock and reuse its evidence. An unreachable active session is not proof of an offline archive.

1. Close the same run on completion. Detach run-owned producers, finish finite pending calls and flush the logger when possible. If checkpoint, shutdown or delivery is uncertain, preserve a cutoff and mark the capture incomplete without requiring another user action.
2. For a bundled collector run `debug_session.py freeze-recording --ready-file <READY_FILE>`, refresh `dashboard-status` and require `recording: frozen` before summarization or raw inspection. Report an unknown lock as a blocker. For other loggers obtain a stable snapshot or bounded prefix and state its limits. The HTTP gate cannot freeze direct writers.
3. Run [the summarizer](references/runtime-debugging.md#evidence-summarization) with the exact run, relevant correlation filters and `--expected-probes-file <PLAN_FILE>` for planned captures. Inspect only the necessary raw interval. Check sentinels, source sequences, errors and available source, accepted-write and persisted counts. Claim complete capture only after verified closure, flush and matching counts through the checkpoint. Missing evidence with unconfirmed delivery cannot establish absence.

## Return evidence and clean up

Return the available run ID, owner, checkpoint and cutoff, recording state, completeness and gaps, plan and evidence paths, filters and a bounded timeline with probe IDs, locations, ordering and redacted values. For saved evidence, note missing context and leave the source intact. Distinguish reported observations from recorded events. Do not classify causes or issue a product verification verdict.

- For capture alone, preserve the requested evidence, [clean up](references/runtime-debugging.md#final-cleanup) and report what remains. Do not start a bug investigation automatically.
- For either contract within an investigation, return to Code Doctor with the evidence intact and any active collector frozen. Keep the session available until Code Doctor requests [another run](references/runtime-debugging.md#health-clear-and-restart-rules) or releases the resources. For [verification capture](references/runtime-debugging.md#verification-capture) keep comparable probe IDs. On release, [clean up](references/runtime-debugging.md#final-cleanup) and report the result to Code Doctor.
