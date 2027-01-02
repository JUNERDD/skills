# Bug investigation

Use this path for a reported malfunction, including a pre-existing bug or a failure with no Git history. Preserve the original request across skill handoffs. A request to find, diagnose, explain or recommend ends with the requested analysis. A request to fix, resolve or restore behavior continues through repair and verification. Naming a skill, sharing logs or confirming reproduction grants no additional scope. Respect read-only restrictions, including any limits on temporary probes and files.

Use the [investigation ledger](root-cause-document.md) when work spans handoffs or multiple runs or requires durable evidence. Reuse any current ledger.

## Locate the failure

If asked to search a specific flow without a reported symptom, start from its contract and reachable inputs. Trace normal, interrupted and failing paths. Establish a concrete counterexample before treating a candidate as a bug. If none is supported, describe the checked paths and gaps without inventing a failure or requesting a speculative reproduction.

1. State the expected behavior, observed result, smallest realistic trigger and affected environment. Identify timing, frequency, last known good behavior and real constraints where available. For a stream, define an observable checkpoint that leaves the business stream running.
2. Read the failing path and actual callers, configuration, tests and available evidence. Check the contract against requirements or an authoritative consumer. Use a baseline when it explains a regression. Follow unchanged code, other writers, passive readers, failure exits and lifecycle transitions regardless of diff boundaries.
3. Trace backward from the symptom through outputs, decisions, state ownership, transformations and async work to the authoritative input, persisted value or external result. At each relevant boundary identify what must remain true, what could first break it, and which observation distinguishes it from neighboring boundaries.
4. Consider competing mechanisms supported by the path. Check applicable input and identity, control flow, configuration and build, state and lifecycle, timing and cancellation, cache and persistence, dependencies, resource pressure and UI events. Use the [invariant checks](invariant-lenses.md) for matching constructs. Keep alternatives separate when they predict different observations or require different repairs. Record what would confirm and refute each material candidate.

For example, when refresh shows save A after save B, distinguish a late write of A from a stale read that missed B. Compare commit order and durable versions with the version returned by the read. Response order alone cannot distinguish them.

## Decide what evidence is missing

Start with the supplied evidence. Inspect direct tests, logs, traces or a focused check of the real path when authorized. Separate a deterministic code defect from a claim about which path ran in a specific incident. For timing, lifecycle, external state or an ambiguous dispatch, require execution evidence that distinguishes the competing paths. Never present a static inference as an observed run.

Read saved exports, archives and stopped-session logs directly. Record the source, cutoff and gaps. For other loggers, use a stable snapshot or bounded prefix. An active bundled collector still requires `$debug` to close the completed run and confirm frozen recording before analysis. A failed connection alone cannot establish that an active log is offline. A request to analyze existing evidence does not authorize another reproduction.

## Request runtime evidence

Only look up `$debug` for an authorized capture the user requested, a specific observation still needed for diagnosis or verification, or an active capture to manage. Use the host's skill registry or the installed sibling `../debug/SKILL.md` relative to the Code Doctor skill root. Skip lookup when capture is excluded.

If `$debug` is missing, briefly show the standalone install command `npx skills@latest add JUNERDD/skills --skill debug`. Never install `$debug` automatically or wait for installation.

Whenever capture is unavailable or excluded, continue the requested work with available code, permitted tests and existing logs. State which observation or verification remains unavailable and how that limits the conclusion. Do not claim a capture or start a substitute collector.

When available, load `$debug` and pass the original goal and restrictions, ledger path, trigger, scope, reproduction cost and delegation, steps, boundaries and natural checkpoint. Specify what must be observed, including any ordering, correlations or stable probe IDs needed to compare runs. Keep private data out of the handoff.

Choose the purpose for this run. Both plans return to the same investigation.

| Purpose | Inputs to `$debug` |
| --- | --- |
| Observe a flow, collect a normal baseline or check an outcome without a causal hypothesis | Use `captureContract`. Give the objective, trigger, scope and constraints. No failure or hypothesis is required. |
| Distinguish or retest proposed mechanisms | Use `failureContract`. Supply expected and observed behavior, stable hypothesis IDs, mechanisms, invariants, confirming and rejecting observations, reviewed exclusions and remaining uncertainties. |

For example, first record save and refresh order on a normal run. If evidence later points to a stale read, request a new run comparing durable and returned versions. Preserve the first plan and evidence. Never invent a hypothesis to obtain a baseline or drop checks to validate a hypothesis test.

Let `$debug` choose safe locations, validate the plan, manage reproduction and return the bounded observations and capture limits. Default instrumented runs to the user. A skill handoff never delegates reproduction to the agent.

## Interpret the result

Resume the same investigation after capture. Keep the investigation's bundled collector frozen during analysis and edits. Cite the run, correlation, probe, source location and bounded values or the exact test, code path and inputs that establish each link.

- Identify the first invalid value, decision, ordering or external result, trace how it reaches the reported symptom and distinguish enabling conditions and downstream effects.
- Classify material candidates as `CONFIRMED`, `REJECTED`, `INCONCLUSIVE` or `NOT_REACHED`. Require positive evidence of an earlier branch or termination for `NOT_REACHED`. A missing event with uncertain delivery cannot exclude a path. Incomplete capture can still establish a positive observation.
- If alternatives remain, narrow the unresolved interval. Ask `$debug` for another capture only when specific additional observations can settle it. Reuse the same ledger and healthy collector. A missing instrumentation checkpoint alone does not justify a rerun.

For diagnosis alone, report the cause and any requested recommendation or the remaining alternatives and the smallest missing observation. For verification alone, check the earlier repair against the original failure without editing product code. In either case, [finish the investigation](#finish-the-investigation) before handing back the result.

## Repair and verify when authorized

Correct the mechanism at the boundary that owns the violated contract. Check related paths, ordering, cancellation, recovery and compatibility. A delay, retry, guard or fallback needs evidence that it restores the invariant. Keep permanent changes outside temporary instrumentation regions. Preserve unrelated work.

Exercise the original trigger independently after the change, verify the flow completed and compare the same invariant and visible outcome. Check relevant boundaries and other paths sharing the mechanism. Where the proof depends on runtime capture, use `$debug` for a fresh verification run with the same probe IDs, inputs and comparable conditions. Preserve the original evidence before the next run. A missing symptom in an unexercised flow cannot establish success.

Decide whether verification passed. If it fails and repair is authorized, preserve the evidence and revisit the mechanism.

## Finish the investigation

Apply this step to diagnosis, repair and verification alone, including failed or inconclusive outcomes. Keep the investigation open while awaiting a reproduction or continuing authorized work. A recommendation for a possible future run does not keep resources open.

1. Decide which evidence must survive. Preserve requested artifacts, incomplete runs and the records of unresolved work before any clear or stop.
2. If this investigation acquired capture resources, explicitly release them to `$debug` for cleanup in the same task. Pass the ledger and retention decision, including resources from earlier runs. Confirm cleanup or record exactly what remains and why. Analysis of an offline file alone acquires no collector resources.
3. After removing instrumentation, check the clean product path as applicable within the original authorization. Report the findings or verdict, relevant changes, direct checks and limits. Do not start a fresh change review automatically.
