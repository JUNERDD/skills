# Scheduler Performance Audit

## Contents

[Measure](#measure) · [Capacity Model](#capacity-model) · [Diagnose](#diagnose) · [Optimize](#optimize) · [Scenario Tests](#scenario-tests) · [Audit Output](#audit-output)

Use this reference to evaluate or tune hierarchical multi-agent scheduling. Prefer evidence from real runs; when telemetry is unavailable, label conclusions as qualitative.

## Measure

Capture the smallest useful set of observations:

- Time from task framing and safety preflight to first useful dispatch.
- Potential useful parallelism versus actual active workers.
- Critical-path latency, dependency-unblock delay, and ready-queue wait.
- Parent and subplanner review-queue depth and integration delay.
- Parent idle time while delegable work exists.
- Task-tree depth, descendant count, and unauthorized delegation attempts.
- Duplicate investigation or implementation rate.
- Decision-owner collisions, decision revisions, and affected-node propagation.
- Work produced against stale decision or contract versions.
- Overlapping-write, hot-path, merge-conflict, and rework rate.
- Prompt and inherited-context volume per worker.
- Shared-memory entry count, injected memory volume, stale-entry rate, rediscovery rate, and cleanup disposition.
- Completion, blocker, failure, cancellation, restart, and retry rates.
- Reviewer unique findings, duplicate findings, and verification coverage.
- User-facing approval pauses and repeated validation calls, with their triggering rule or reason.
- Execution substrate per node; durable sub-tasks started versus requested or proposed; time from a durable sub-task's completion to its inspection and integration; branches left unmerged or unreported; the role given to each durable sub-task and the agents each sub-root dispatched.

Do not optimize worker count in isolation. Optimize intent preservation, end-to-end latency, correctness, coverage, and coordination cost.

## Capacity Model

Use this upper bound for effective concurrency:

```text
effective_parallelism = min(
  available_worker_slots,
  ready_independent_nodes,
  safe_ownership_or_isolation_capacity,
  stable_decision_domain_capacity,
  parent_review_and_integration_capacity
)
```

A worker is useful when its expected benefit is positive:

```text
benefit = latency_saved + coverage_gain + risk_reduction
          - dispatch_overhead - context_cost - synthesis_cost - merge_risk
```

Relative comparison is sufficient. Do not invent precision when inputs are qualitative.

## Diagnose

Check for these bottlenecks:

1. **Unsafe early dispatch:** A writer starts before repository rules, dirty state, and ownership are known.
2. **Late dispatch:** The parent performs substantial delegable work after the safety preflight.
3. **Hidden serialization:** Ready independent nodes wait despite safe capacity.
4. **Wave barriers:** Dependents wait for unrelated workers after their own upstream result is accepted.
5. **Poor granularity:** Nodes are too small for dispatch overhead or too broad for clear ownership and evidence.
6. **Decision split-brain:** More than one planner owns or decides the same material domain.
7. **Stale-contract execution:** A node consumes a superseded decision or contract without review.
8. **Uncontrolled recursion:** A worker creates descendants without planner authority, capacity, or inherited ownership boundaries.
9. **Parent or subplanner saturation:** Accepted results wait unreviewed while more work is dispatched.
10. **Context waste:** Workers inherit conversation or repository context unrelated to their boundary.
11. **Memory pollution:** Shared documents contain unsupported, irrelevant, sensitive, superseded, or broadly injected content.
12. **Memory ownership ambiguity:** Multiple agents write one ledger or a non-root agent changes the session marker or cleanup policy.
13. **Ownership ambiguity:** Multiple writers touch a shared surface without isolation and a merge plan.
14. **Duplicate work:** The parent or siblings repeat healthy delegated work without a review purpose.
15. **Excess intervention:** Healthy workers receive scope changes, cancellation, restart, or unsolicited follow-ups without a defined intervention condition.
16. **Conflict misrouting:** A semantic disagreement is treated as a textual merge, or an acceptance dispute lacks an independent verifier.
17. **Hot-path amplification:** One path repeatedly attracts writers, conflicts, and wait time.
18. **Review correlation:** Reviewers receive the same context and repeatedly produce the same findings.
19. **Weak result contracts:** Results lack paths, commands, versions, logs, or reproducible evidence.
20. **Unsafe memory cleanup:** A live, unowned, unmarked, shared, or caller-owned path is selected for deletion.
21. **Verification gaps:** Parallel implementation completes without integrated behavior checks.
22. **Substrate misselection:** A node whose result the root needs within the run becomes a durable sub-task, or a long task with its own deliverable is forced through a subagent.
23. **Unrequested sessions:** A durable sub-task starts without the user asking for separate work.
24. **Brief drift:** A durable sub-task brief points back into the conversation, omits accepted decisions or constraints, passes ephemeral run-root paths, or states an unchecked premise.
25. **Unanchored base:** A durable sub-task branches from a base that lacks the work it builds on, or shares a checkout with an overlapping writer.
26. **Unreconciled sub-tasks:** A finished durable sub-task's branch goes uninspected, is merged without the user's go-ahead, or has user-steered deviations adopted without reconciliation.
27. **Role misassignment:** A durable sub-task whose piece needs decomposition gets the leaf role, or a piece dominated by one file, one sequential change, or an unsettled root decision is appointed a sub-root.
28. **Sub-root overreach:** A sub-root settles decisions outside its granted domains, lets its agents write outside the brief's boundary, reuses the coordinator's shared memory, merges into the coordinator's checkout, or starts durable sub-tasks the user did not ask for.

## Optimize

Apply only changes that address an observed bottleneck:

- Make the root specification, task graph, and material decision owners explicit.
- Dispatch ready nodes immediately after the safety preflight; backfill when accepted results free capacity.
- Assign a subplanner only to an exclusive, independently decomposable subtree with clear acceptance and escalation boundaries.
- Forbid ordinary workers from delegating; reserve descendant capacity and ownership for subplanners.
- Freeze decisions and contracts consumed by running workers. Version material changes, identify affected nodes, and reconfirm queued work.
- Route semantic conflicts to decision owners, compatible textual conflicts to a neutral merge path, and acceptance conflicts to independent review or verification.
- Split by decision domain, package, feature, layer, root, or exclusive write boundary rather than arbitrary file count.
- Combine microtasks when dispatch and synthesis dominate; split oversized subtrees when independent results unlock downstream work.
- Send task-local context and the minimum necessary inherited history.
- Use ephemeral shared memory only when it reduces repeated context or preserves cross-level state. Give every document one writer, inject only relevant files, and keep the root as marker and cleanup owner.
- Assign one writer per shared boundary or use isolated workspaces; freeze new writers on repeated hot paths.
- Integrate accepted results incrementally and stop dispatching when review or integration is the binding constraint.
- Use distinct review questions or information views for high-risk changes instead of duplicate review prompts.
- Preserve healthy workers and use the least disruptive recovery action for blockers or failures.
- Match verification breadth to risk and run final cross-boundary checks.
- Reserve durable sub-tasks for user-requested work with its own deliverable; give each a self-contained brief, an isolated workspace on a base that contains its inputs, and a merge gate held by the user. Keep it a leaf unless its piece clears the subplanner bar, and bound a sub-root's decisions, writes, and memory in its brief.

## Scenario Tests

Select scenarios that exercise the changed behavior and adjacent invariants:

- **Single trivial action:** Handle directly because delegation overhead is larger than the task.
- **Authorized local choice:** Resolve routine, reversible details within the accepted contract without asking the user to reapprove the work; escalate a shared contract change to its owner.
- **Several independent modules:** Dispatch up to effective capacity after the safety preflight.
- **Dependent migration:** Stabilize one owned contract, then unlock consumers immediately after acceptance.
- **Recursive subtree:** Appoint a subplanner only for an exclusive domain with multiple descendant workstreams and reserved capacity.
- **Unauthorized recursion:** Prevent an ordinary worker from spawning descendants.
- **Ephemeral shared memory:** Create one unique owned run root, give subplanners only relevant exact paths, and prevent concurrent writes to one document.
- **Pre-existing shared container:** Create an owned child run root, preserve existing caller files, and leave the container intact after cleanup. Honor an explicitly designated exact run root under its ownership policy.
- **Memory fallback:** Avoid disk-backed memory when workers do not share a filesystem; use bounded handoffs instead.
- **Memory cleanup:** Retain an incomplete or ambiguously owned run; remove only a terminal, marker-validated, exact owned root.
- **Decision change:** Reconfirm queued nodes and review running output against the new version without reflexively cancelling healthy work.
- **Mutable memory reread:** Keep the worker on its assigned content when a shared path changes version; report a blocker if that content is unavailable instead of silently adopting the new version.
- **Decision split-brain:** Route overlapping architectural decisions to the nearest common ancestor before implementation continues.
- **Shared file without isolation:** Permit one writer and use other workers for read-only audit or verification.
- **Semantic versus textual conflict:** Send incompatible intent to the decision owner and compatible edits to a neutral merge path.
- **Healthy long-running worker:** Continue coordinator work without cancelling, restarting, reassigning, or changing scope.
- **Superseding user instruction:** Update affected decisions and queued work; stop or redirect invalidated execution under the intervention rules while preserving unaffected work.
- **Blocked or failed worker:** Apply a narrow correction; before retrying a writer, confirm it stopped, inspect partial work, preserve unrelated changes, and pass the reviewed recovery baseline.
- **Completed worker unlocks downstream:** Dispatch the dependent node without waiting for the rest of the wave.
- **Hot path:** Stop assigning new writers and create one convergence or decomposition node.
- **High-risk integrated change:** Use distinct independent review and reproducible final verification.
- **Sufficient verification:** Complete required and risk-matched checks, then finish; expand or repeat only when new changes, failures, or unresolved concerns warrant it.
- **Single hand-off:** Check the premise, write one self-contained brief, and start one durable sub-task without building subplanners or shared memory.
- **Substrate choice:** Keep a node whose result the root needs next as a subagent; make a user-requested task with its own deliverable a durable sub-task.
- **Unrequested durable work:** Propose the durable sub-task instead of starting it, and keep the node pending or run it as a subagent.
- **Uncommitted dependency:** Ask before committing the work a durable sub-task needs, or share the checkout only when its files do not overlap an active writer's.
- **Parallel durable sub-tasks:** Start one session per sub-task, each brief naming the others' areas as off-limits.
- **Leaf hand-off:** Leave the skill out of a leaf's brief; the session executes its piece without splitting it across agents.
- **Decomposable hand-off:** Appoint a sub-root only when its piece holds several independent workstreams inside its own boundary; name `$multitask-coordinator` and the granted decision domains in its brief, and give it an isolated worktree.
- **Sub-root decision gap:** Inside a sub-root, continue independent work and surface a shared decision gap at the top of the report instead of settling it.
- **Sub-root closeout:** Integrate worker output onto the sub-root's own branch, clean up its own run root, report what it delegated and how it verified the result, and leave the merge to the coordinator and the user.
- **User steers a durable sub-task:** Reconcile the deviation through its decision owner at integration instead of assuming the frozen brief still holds.
- **No completion event:** Observe the node through its branch, pull request, or the user; never poll or claim completion without evidence.
- **Merge gate:** Merge a durable sub-task's branch only on the user's own go-ahead, name it by full ref, and never push it.
- **No session capability:** Produce a paste-ready brief with the folder and branch to open, and track the node as user-dispatched.
- **Closeout with running sub-tasks:** Close in-run nodes, then report each durable sub-task's state, location, and remaining work.

## Audit Output

Report:

- Observed bottlenecks and supporting evidence.
- The constraint limiting effective parallelism.
- Decision domains, ownership collisions, stale inputs or memory, and conflict routes observed.
- Shared-memory placement, ownership, injection, retention, and cleanup disposition.
- Execution substrate choices and each durable sub-task's role, brief, base, state, and integration disposition.
- Policy or prompt changes made.
- Expected effect on latency, correctness, context isolation, and coordination cost.
- Validation performed.
- Remaining uncertainty and the telemetry needed to confirm improvement.
