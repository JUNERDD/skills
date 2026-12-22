# Shortcut Lenses

A hack-like shortcut is a structural finding whose harm is ownership drift: behavior looks correct while the invariant, abstraction, or boundary that should guarantee it stops being the place where the guarantee lives. Later fixes then land in the wrong layer, two sources of truth compete, or a local patch silently stops generalizing.

Use the lenses below as candidate generators during the review sweep in [../SKILL.md](../SKILL.md), applying only those that match constructs the change touches. A lens hit is a candidate, never a finding by itself; it still needs the structural evidence the review requires. The fix phase uses [Resolving Shortcut Findings](#resolving-shortcut-findings).

## Ownership Alignment

For every suspected shortcut, locate four positions:

- where the invariant, abstraction, business rule, or boundary is supposed to be owned;
- where the invalid state, unwanted behavior, or concrete business rule actually originates;
- where the reviewed change absorbs or places it;
- which sibling paths or unrelated consumers depend on the boundary's original neutral contract.

When these no longer line up, treat the mismatch as a lead even before any runtime breakage. Search for the current owner (normalizer, serializer, validator, cache, store, permission gate, lifecycle owner, adapter, feature module, or extension point) before calling anything a duplicate, a bypass, or shared-layer pollution. On the finding card, anchor `primary` at the absorbing or polluted change and `secondary` at the canonical owner (or the neutral layer contract that should stay feature-agnostic), and record the alignment under `Evidence`.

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

### Shared-Layer Pollution

- **When relevant:** business-, feature-, tenant-, or scenario-specific logic, hooks, helpers, state, types, props, branches, imports, or exports are placed into a shared or common file or shared logic—such as a generic dispatcher or router, layout or host shell, neutral UI primitive, shared pipeline or middleware, base abstraction, shared store or context, package barrel, or catch-all `shared`/`common`/`utils`/`helpers` module. Applies regardless of file size (including small `under 350` files) and also catches consolidation moves that relocate feature logic from one shared file into another shared file.
- **What to trace:**
  - **Layer role and fan-in:** whether the target is a neutral primitive, generic dispatcher, or multi-consumer shared layer versus an explicit composition root or registry whose architectural job is declarative feature wiring without inline business rules.
  - **Dependency direction and hitchhiking:** whether a shared or lower-level file newly imports from a concrete feature domain, exposes feature-named exports or options, embeds feature-specific branches or heuristics, or parks a single-feature helper with zero internal callers inside the shared file.
  - **Canonical feature owner and inversion seam:** which concrete feature owns the business rule, and whether host-to-feature coordination belongs inside that feature (depending inward on shared primitives) or behind a feature-agnostic capability, slot, registry, callback, or extension contract so the shared layer stays ignorant of concrete features.
  - **Blast radius and legacy precedent:** whether unrelated consumers or modes inherit feature coupling or a magnet pattern where every future feature must edit the same shared file. Pre-existing legacy feature wiring in the same shared file never excuses newly adding or widening feature pollution.
  - Truly cross-cutting concepts owned by the shared layer and shared across features that evolve together are not pollution; neither is declarative feature registration in an explicit composition root or registry.

### Hidden Temporal Coupling

- **When relevant:** sleeps, delays, retries, ordering assumptions, or "check once more" logic appear.
- **What to trace:** which lifecycle or synchronization owner should guarantee the order, and whether the timing logic stands in for that owner.

### Write-Then-Fix-Up And Duplicated Truth

- **When relevant:** a write is followed by a corrective write, a loop retries until something works, or new state mirrors another source of truth.
- **What to trace:** which coordination the fix-up replaces, and which copy of the truth later readers will consult.

## Severity And Evidence

- A shortcut reaches `Blocker` or `Major` only when the ownership harm itself is supported: competing truths, a fix placed in the wrong layer, a bypass that sibling paths do not take, or business- or feature-specific logic leaking into a shared, neutral, or dispatching layer. Improvised-looking code alone is not enough. For `Shared-Layer Pollution`, use `Blocker` when it introduces a foundational or cross-package dependency inversion or turns a high-fan-in shared primitive or core dispatcher into a feature magnet, `Major` for material shared-file or shared-logic contamination, and `Minor` for narrow, low-fan-in leakage without dependency inversion. When the owner, target layer role (neutral layer vs. composition root), intent, or blast radius is unresolved, file a `Question` that names the missing context instead of an under-evidenced `Blocker`.
- Separate verified code-path facts from inferred maintenance risk, and say when a conclusion rests on static ownership tracing alone. Static tracing plus an incumbent search is usually sufficient; runtime checks are optional.
- Lint, typecheck, and passing tests are hygiene evidence. They never disprove a shortcut, and a strong parallel-wheel lead survives green tests.
- Never block code merely for being ugly, and never drop a lower-severity shortcut because a stronger one exists.

## Intentional Exceptions

A shortcut is an intentional exception, not a finding, when it is deliberate and bounded: a migration shim, compatibility layer, or temporary workaround whose scope, owner, and exit trigger are stated by a source outside the reviewed diff, such as requirements, an issue, a PR description, design or migration notes, an unchanged caller contract, or the user. A comment that the diff itself adds or modifies is not such a source.

- Record each one in `coverage.md` with status `Intentional exception` and evidence naming its scope, owner, exit trigger, and source.
- An exception that has outgrown its stated scope, has no exit trigger, or lacks a corroborating source is a finding. File it as a `Question` when the missing reason decides whether the code is wrong at all, and at its real severity when the structure is wrong whatever the reason turns out to be.

## Resolving Shortcut Findings

The fix phase treats shortcut findings as claims about ownership. Verify the current owner of the invariant or boundary before changing any fallback, guard, workaround, or competing abstraction. A cited owner that no longer exists, or never owned the concern, makes the finding `Disproved` or `Stale`.

- **Impossible-state fallback:** repair the owner or make the contract change explicit first. Deleting the fallback alone is not a fix while the invalid state can still be produced upstream, and a fallback that guards a real external, legacy, or compatibility boundary stays.
- **Root-cause masking:** repair or re-own the source, then remove the symptom patch. Do not answer one local patch with a second patch earlier in the flow unless that earlier layer truly owns the invariant.
- **Parallel wheel:** reuse or extend the incumbent while it still owns the concern, choosing among the remedies in [reuse-lenses.md](reuse-lenses.md#remedies). When the new unit is the better owner, migrate callers and retire the old one within approved scope; when that migration would cross an unapproved package or layer boundary, carry the finding forward instead of leaving two sources of truth half-migrated.
- **Hardcoded special case, boundary bypass, temporal coupling, fix-up flows:** route the case through the general model, shared boundary, or lifecycle owner. When that owner sits across an unapproved boundary, carry the finding forward rather than adding a wrong-layer workaround.
- **Shared-layer pollution:** move single-feature rules, hooks, helpers, types, and imports back into the owning feature (or a feature-owned adapter that depends inward on shared primitives), or invert host-to-feature coordination through a feature-agnostic extension point, slot, registry, callback, or capability contract so the shared layer stays ignorant of concrete features. Never "fix" duplication or mirroring in one shared file by relocating feature-specific logic or exports into another shared, neutral, or dispatching file. When proper decoupling requires introducing a new cross-package or cross-layer contract outside approved scope, carry the finding forward instead of leaving feature logic parked in a shared module.
- **Intentional exceptions are protected.** When a selected finding or its repair touches an `Intentional exception` row, confirm its scope, owner, and exit trigger against its source and leave the code alone when they hold. Challenge it only when intent is unclear, it has grown beyond its scope, or its exit trigger has passed. Never refactor an exception away just to silence the report.
