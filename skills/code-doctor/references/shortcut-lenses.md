# Shortcut Lenses

A hack-like shortcut is a structural finding whose harm is ownership drift: behavior looks correct while the invariant, abstraction, or boundary that should guarantee it stops being the place where the guarantee lives. Later fixes then land in the wrong layer, two sources of truth compete, or a local patch silently stops generalizing.

Use the lenses below as candidate generators during the review sweep in [../SKILL.md](../SKILL.md), applying only those that match constructs the change touches. A lens hit is a candidate, never a finding by itself; it still needs the structural evidence the review requires. The fix phase uses [Resolving Shortcut Findings](#resolving-shortcut-findings).

## Ownership Alignment

For every suspected shortcut, locate four positions:

- where the invariant, abstraction, or boundary is supposed to be owned;
- where the invalid state or unwanted behavior is actually produced;
- where the reviewed change absorbs it;
- which sibling paths still depend on the owner's original contract.

When these no longer line up, treat the mismatch as a lead even before any runtime breakage. Search for the current owner (normalizer, serializer, validator, cache, store, permission gate, lifecycle owner, adapter) before calling anything a duplicate or a bypass. On the finding card, anchor `primary` at the absorbing change and `secondary` at the owner, and record the alignment under `Evidence`.

## Lenses

### Impossible-State Fallback

- **When relevant:** the change adds a fallback, default, retry, recovery branch, or extra validation for a state that the owning abstraction says cannot occur.
- **What to trace:** who makes the state impossible, and whether a real external, legacy, or backward-compatibility boundary can still deliver it. Handling genuinely external input is defensive code, not a shortcut. A fallback for an internal invariant means either the owner is broken or its contract changed without saying so.

### Root-Cause Masking

- **When relevant:** default values, catch-and-ignore, null guards, forced refreshes, shadow state, or extra retries make a symptom disappear.
- **What to trace:** where the bad state, payload, or failure begins, and whether the change prevents it there or only absorbs it downstream.

### Parallel Wheel

- **When relevant:** the change adds a helper, wrapper, hook, service, serializer, validator, adapter, or store.
- **What to trace:** whether an incumbent already owns the concern. Compare the two side by side and name the overlapping ownership. A new unit that owns a materially different boundary is not a duplicate. [reuse-lenses.md](reuse-lenses.md) covers how to find the incumbent (including declared dependencies and the standard library), classify the duplicate, test whether divergence is justified, and choose a remedy.

### Hardcoded Special Case

- **When relevant:** a branch keys on one ID, tenant, route, environment, flag, or literal string.
- **What to trace:** which general model fails for that case, and whether the branch patches a local symptom instead of fixing the model.

### Boundary Bypass

- **When relevant:** a caller reaches around a shared API, cache, store, permission gate, serializer, or lifecycle owner to make one path work.
- **What to trace:** the shared boundary, the path that goes around it, and the sibling paths that still go through it and now diverge.

### Hidden Temporal Coupling

- **When relevant:** sleeps, delays, retries, ordering assumptions, or "check once more" logic appear.
- **What to trace:** which lifecycle or synchronization owner should guarantee the order, and whether the timing logic stands in for that owner.

### Write-Then-Fix-Up And Duplicated Truth

- **When relevant:** a write is followed by a corrective write, a loop retries until something works, or new state mirrors another source of truth.
- **What to trace:** which coordination the fix-up replaces, and which copy of the truth later readers will consult.

## Severity And Evidence

- A shortcut reaches `Blocker` or `Major` only when the ownership harm itself is supported: competing truths, a fix placed in the wrong layer, or a bypass that sibling paths do not take. Improvised-looking code alone is not enough. When the owner, intent, or blast radius is unresolved, file a `Question` that names the missing context instead of an under-evidenced `Blocker`.
- Separate verified code-path facts from inferred maintenance risk, and say when a conclusion rests on static ownership tracing alone. Static tracing plus an incumbent search is usually sufficient; runtime checks are optional.
- Lint, typecheck, and passing tests are hygiene evidence. They never disprove a shortcut, and a strong parallel-wheel lead survives green tests.
- Never block code merely for being ugly, and never drop a lower-severity shortcut because a stronger one exists.

## Intentional Exceptions

A shortcut is an intentional exception, not a finding, when it is deliberate and bounded: a migration shim, compatibility layer, or temporary workaround whose scope, owner, and exit trigger are corroborated outside the reviewed diff per `Evidence And Exclusion Bar` #2 in [../SKILL.md](../SKILL.md#evidence-and-exclusion-bar).

- Record each one in `coverage.md` with status `Intentional exception` and evidence naming its scope, owner, exit trigger, and source.
- An exception that has outgrown its stated scope, has no exit trigger, or lacks a corroborating source is a finding, often a `Question`.

## Resolving Shortcut Findings

The fix phase treats shortcut findings as claims about ownership. Verify the current owner of the invariant or boundary before changing any fallback, guard, workaround, or competing abstraction. A cited owner that no longer exists, or never owned the concern, makes the finding `Disproved` or `Stale`.

- **Subtractive check first:** when the reviewed diff itself introduced a non-essential indirection, secondary table/cache, or unsupported speculative branch that fractured ownership, prefer retiring or narrowing that diff-added sub-mechanism over building deeper stores or synchronization layers around it.

- **Impossible-state fallback:** repair the owner or make the contract change explicit first. Deleting the fallback alone is not a fix while the invalid state can still be produced upstream, and a fallback that guards a real external, legacy, or compatibility boundary stays.
- **Root-cause masking:** repair or re-own the source, then remove the symptom patch. Do not answer one local patch with a second patch earlier in the flow unless that earlier layer truly owns the invariant.
- **Parallel wheel:** reuse or extend the incumbent while it still owns the concern, choosing among the remedies in [reuse-lenses.md](reuse-lenses.md#remedies). When the new unit is the better owner, migrate callers and retire the old one within approved scope; when that migration would cross an unapproved package or layer boundary, carry the finding forward instead of leaving two sources of truth half-migrated.
- **Hardcoded special case, boundary bypass, temporal coupling, fix-up flows:** route the case through the general model, shared boundary, or lifecycle owner. When that owner sits across an unapproved boundary, carry the finding forward rather than adding a wrong-layer workaround.
- **Intentional exceptions are protected.** When a selected finding or its repair touches an `Intentional exception` row, confirm its scope, owner, and exit trigger against its source and leave the code alone when they hold. Challenge it only when intent is unclear, it has grown beyond its scope, or its exit trigger has passed. Never refactor an exception away just to silence the report.
