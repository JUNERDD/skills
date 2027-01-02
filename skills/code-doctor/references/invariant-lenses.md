# Invariant Candidate Lenses

Use these nine lenses strictly as **candidate generators** during `Map Affected Behavior` and `Recursive Defect Sweep` in [correctness](correctness.md). Apply only lenses matching constructs touched by the diff; every candidate still requires causal proof under the `Finding Bar` and `Evidence And Exclusion Bar`.

## Candidate Lenses

### 1. Self-Re-Entrancy Across Shared Wrappers, Delegates, Or Event Buses

An operation that arms an in-flight flag, generation token, or depth counter before calling a shared helper, callback delegate, or event bus must not trip or invalidate its own guard when its commit or completion path traverses that shared layer.

- **Check:** trace synchronous and re-entrant dispatch, commit, and listener callbacks (`e.g.`, arming a cancellation guard before emitting an event whose subscriber re-enters the same controller and aborts the active call).

### 2. Provisional Acquire/Release Symmetry, Backfill, And Observer Recovery

Any provisional lock, focus claim, gate, override, or subscription acquired before async work settles must release exclusively for its acquiring owner/generation across every exit path and restore suppressed state and waiting observers when exiting without committing ownership.

- **Check:** enumerate cancellation, preemption, validation failure, no-op/unopened return, error, and unmount to verify: (a) release does not depend on a state transition (`e.g.`, open-to-closed) that never fires on unopened exits and cannot clobber a newer holder's lock; (b) suppressed streams, queued updates, and already-mounted pending skeletons catch up or complete in place on uncommitted release while still blocking updates after committed takeover, replacement, or close; and (c) external passive observers (`e.g.`, restore flows, deep-link hydrators, retry effects) pause and reactively retry via a real subscription/revision signal rather than polling a non-reactive getter or permanently consuming one-shot targets.

### 3. Queued-Vs-Executing Async Lifecycles And Layered Cancellation

Pending work queued behind a scheduler or wrapper is distinct from work already executing; outer suppression guards (`e.g.`, internal-call depth counters) must not block inner cancellation or invalidation when competing callers arrive while prior work is still queued.

- **Check:** model **queued**, **executing**, and **settled** states separately across both outer callers and unchanged external callers invoking inner wrappers directly.

### 4. Serialization Topology — Head-Of-Line Blocking Vs. Concurrency Relaxation

Routing I/O onto a shared serial lane must not stall unrelated latency-sensitive tasks, and moving work off a serial lane (or splitting it across a new `await`) requires explicit post-`await` staleness and revision re-checks at every shared resumption site.

- **Check:** when work enters a serial queue/mutex, list every co-tenant task class (`e.g.`, live events, resets, UI updates) for head-of-line blocking behind slow or unbounded `await`s; when serialization is relaxed or split by a new `await`, re-audit **unchanged** resumption points and synchronous guard helpers for stale closure captures, non-atomic reads, or missing post-`await` lock/revision checks.

### 5. Multi-Hop Deadlines, Bounded Handshakes, And Abort-Cause Separation

Declared timeouts must bound every `await` hop end-to-end while keeping internal deadline expiry distinct from caller cancellation, and cached or event-driven handshake Promises (`e.g.`, single-flight, `postMessage`, responder events) must always settle within a bounded deadline with uniform cleanup.

- **Check:** verify follow-up probes/requests inherit the remaining budget and internal timeouts are not misclassified as user aborts (bypassing fallbacks); confirm single-flight or event-handshake Promises clear timers, listeners, and cached entries uniformly across success, error, timeout, missing/unmounted responders, and synchronous dispatch throws.

### 6. Multi-Caller Helper Parity, Conflated Guards, And Sentinel Collapse

Shared helpers, fallback branches, and compound guards must preserve missing-vs-empty distinctions, regime-specific exemptions, and post-`await` terminal outcomes across every caller mode (interactive, reload/recovery, background sync).

- **Check:** verify (a) `null`/`undefined` inputs never collapse into valid empty (`""`/`[]`) payloads, truthy fallback hints do not make emptiness guards unreachable, truthy upgrade guards (`e.g.`, `current && next.length > current.length`) do not block empty initial state from upgrading, and passive background replay is never used to excuse a failed user-initiated action dropping focus/lock ownership; (b) exemptions valid for one state (`e.g.`, idempotent retry during post-success cooldown) cannot bypass a combined predicate gating another (`e.g.`, server error backoff); and (c) callers do not short-circuit on a helper's own shared-state transition and drop returned terminal metadata or notices.

### 7. Security And Capability Polarity Flips

Security, sandbox, origin, permission, and trust checks must fail closed; relaxing an explicit allowlist (`===` or set membership) into a negated denylist (`!==` or single-case exclusion) must not grant capability to default, omitted/`undefined`, background, or future modes.

- **Check:** audit every caller—including default arguments, non-interactive paths, and unhandled enum variants—against the widened predicate.

### 8. Initiation-Time Context Capture And Post-Predicate Ownership Gating

Async continuations must validate staleness and ownership against immutable tokens or sequence IDs captured when the operation started—never mutable shared state read at callback execution—and passing a cancellation check must still respect active locks or ownership claims before mutating downstream state.

- **Check:** verify initiation-time token capture (so concurrent operations cannot advance and alias the check) and confirm downstream side effects still honor active focus, lock, or session boundaries after a negative cancellation predicate.

### 9. Multi-Phase Persistence, Rollback Ordering, And Async Cache Invalidation

Workflows that persist intermediate or optimistic state before terminal error/abort classification must run rollback ahead of pending flushes and invalidate every memory and async/persistent cache layer with revision fencing and durable teardown tracking.

- **Check:** verify actual upstream cross-phase event order; confirm rollback/error classification runs **before** flushing queued deltas or renders; verify rollback fences all memory and secondary/persistent caches (including unchanged cache classes) against resurrection by in-flight writes or error fallbacks; and confirm bulk-teardown tracking keys (`e.g.`, `clearAll` registries) survive until async persistent deletes succeed and are cleared on overwrite only after the new write settles.

## Precision Guardrails

- **Verify concrete wiring and realistic bounds:** inspect actual call sites and bindings rather than parameter or callback names, and trace upstream throttling, debouncing, batching, and realistic payload sizes before claiming performance defects.
- **Enforce the canonical exclusion bar:** apply all six rules in `Evidence And Exclusion Bar` ([../SKILL.md](../SKILL.md#evidence-and-exclusion-bar))—baseline `git show` verification, outside-diff intent authority, universal shared-state exclusion, test-mirage auditing, exact branch/mode verification, and grep-hit exhaustion with cross-boundary contract checks—before reporting or dismissing any lens candidate.
