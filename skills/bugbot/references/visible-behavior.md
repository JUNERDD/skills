# User-Visible Behavior

Bugbot treats a user-visible regression as a production bug: when a change leaves a user journey, default, state, or output worse than the baseline and no product decision explains it, the regression is a finding under the `Finding Bar` in [../SKILL.md](../SKILL.md). Use this reference during `Map Affected Behavior` and the sweep whenever the change set can reach something a user, client, or downstream consumer observes, and during the fix phase when a selected finding or open surface concerns visible behavior.

## Visible Surfaces

Give every touched surface that a user or consumer can observe its own ledger row, even when it yields no finding: routes, pages, and components; API responses and their consumers; CLI commands and output; scheduled jobs; config defaults and flag paths; emails, exports, and generated files; persisted writes and other external side effects. Classify an indirect path (shared helper, adapter, wrapper, middleware) by the surfaces it feeds, and treat unknown impact as visible until traced.

Compare each surface with its baseline for the regression classes that the change makes relevant:

- broken or degraded task completion;
- changed defaults or fallback behavior;
- loading, empty, and error states;
- permission and session behavior;
- stale data, caching, polling, retries, and ordering;
- destructive, repeated, or duplicate actions;
- accessibility, keyboard, focus, and responsive behavior that users can notice;
- format and content of API responses, CLI text, emails, exports, generated files, and persisted data.

Count visible findings the way the `Recursive Defect Sweep` merges every candidate: one finding per shared root cause and production impact. Distinct causes behind the same symptom stay separate findings that cross-reference each other, because each needs its own repair; one cause that breaks different journeys in materially different ways is split so each impact is judged on its own evidence.

## Behavior Graph Deltas

When the relationship between entry, inputs, guards, transforms, and outputs is what makes a risk clear, build a scoped behavior graph for that surface. For a simple linear path, a direct trace or output comparison is enough; do not draw a graph only because a file is user-visible.

- **Entry:** route, component boundary, command, API handler, job, export, or email path.
- **Input:** props, request payload, store slice, persisted data, environment or config, feature flag, or fixture.
- **Guards:** auth, permission, validation, debounce, duplicate-submit, confirmation, retry, ordering, empty-state, or error handling.
- **Transform:** mapping, filtering, sorting, serialization, formatting, cache key, adapter, or wrapper.
- **Output/effect:** rendered UI, API response, CLI text, generated file, email body, persisted write, external request, or scheduled side effect.

Compare the baseline path with the after-change path, then record changed inputs, moved or removed guards, changed transforms, and changed outputs in the report's `Behavior Graph Deltas` (IDs `G1`, `G2`, and so on), each linked to its ledger row. Keep every graph shallow and scoped to one surface rather than attempting a full call graph. When a graph needs runtime data, credentials, or a broader scope, record the gap as `Not covered` instead of inventing precision.

## Refactor Parity

When the diff centralizes behavior behind a shared helper, adapter, wrapper, middleware, base class, hook, or handler, or presents itself as telemetry, naming, or cleanup only, check these before accepting it as behavior-neutral:

- **Source parity:** visible behavior still reads the same input, field, state slice, payload, or serialized form.
- **Guard parity:** auth, permission, debounce, duplicate-submit, confirmation, retry, ordering, and empty-state guards still run before the effect and cannot be bypassed.
- **Output parity:** the renderer, exporter, request builder, CLI printer, email body, or persisted record still receives the expected shape and format.
- **Extension-point parity:** a removed override, callback, prop, or branch has a replacement path that preserves its behavior, not merely the same surface.
- **Intent split:** telemetry-only or cleanup-only edits are not mixed with behavior changes.

When the visible input source, intermediate payload, final output, and required gates no longer line up, treat the mismatch as a regression lead even before runtime verification. A refactor or telemetry framing never discards a strong static lead.

## Intentional Visible Changes

A user-visible change is not a regression when a product decision stands behind it. Accept that decision only from a source outside the reviewed diff, such as requirements, an issue, a PR description, a design doc, or a user instruction; a comment the diff adds or modifies is not enough.

- Record each confirmed decision in the ledger as `Intentional change`, naming its source.
- A degraded outcome with no intent source is measured against the preserved baseline and becomes a finding when it meets the `Finding Bar`.
- A visible change whose harm depends on a product decision that no source confirms, such as a removed option some users may rely on, is `Not covered`: name the missing decision as its blocker and where it could be settled. Until then the report is incomplete and the recommendation cannot be better than `Discuss`. When a change clearly replaces an entire legacy UI surface with a redesigned interaction and no external product spec was supplied, group the unconfirmed redesign deltas under a single product-intent `Not covered` question (or `Reviewed - no bug found` where no capability or information is lost) rather than emitting a cascade of separate parity findings that pressure repair into re-implementing legacy quirks.
- A visible change that leaves users no worse off whether or not it was intended, such as reworded copy or a layout shift that loses no capability or information, is `Reviewed - no bug found`, with the visible delta noted in its evidence.
- Never call a deliberate product change a regression just because users will notice it.

## Evidence

Prefer the strongest feasible evidence for the surface: static path tracing, output or fixture inspection, logs, focused tests, screenshots, or an authorized runtime reproduction. Runtime absence alone is not a blocker when static evidence resolves the behavior, but say when a conclusion rests on static reasoning. Lint, typecheck, and unrelated passing tests never disprove a visible regression. Raise a finding to `high` only when the visible breakage itself is supported, not merely the code smell behind it.

## Resolving Visible-Behavior Findings

The fix phase treats visible-behavior findings as claims about user-visible outcomes. A graph delta is evidence, not an edit instruction.

- Before restoring older behavior, verify the current entry, inputs, guards, transforms, and outputs of the affected path, and the governing product intent.
- A finding is `Disproved` when an equivalent guard, fallback, idempotency control, or output path now lives elsewhere, when the path is no longer reachable, or when the change turns out to be a confirmed product decision.
- `Intentional change` rows are protected. When a selected finding or repair touches one, confirm its intent against its source and leave the behavior alone; challenge it only when intent is unclear or contradictory. Never make behavior match the old baseline merely to silence the report.
- A graph delta that shows a changed input, guard, transform, or output with no matching finding, `Intentional change`, or ledger row is a report-integrity gap: record it and reconcile the affected items before dependent edits.
- After the repair, confirm that each affected surface still reads the intended inputs, runs its guards before its effects, and emits the expected output.
