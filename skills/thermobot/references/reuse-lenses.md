# Reuse Lenses

Reinvention is a structural finding when a change builds something the repository, a sibling package, the runtime's standard library, or an already declared dependency already provides. The harm is the same as any duplicated ownership: two implementations drift apart, fixes land in only one of them, and every reader must learn both. This reference deepens the `Parallel Wheel` lens in [shortcut-lenses.md](shortcut-lenses.md); apply it during the review sweep in [../SKILL.md](../SKILL.md) when the change adds a helper, utility, type, adapter, client, parser, formatter, validator, store, service, config schema, or copied block. Every hit is a candidate that still needs the structural evidence the review requires.

Finding reusable assets before anything is built belongs to planning, such as the `plan-mode` research step. Thermobot judges what a change actually added.

## Find The Incumbent

- Search by both domain concept and domain-stripped primitive, not only by name: inspect domain nouns and verbs, signatures, data shapes, error messages, config keys, and tests, **and** strip domain-specific wrapper names down to the underlying primitive operation and return shape (for example, a domain-named `normalizeSnapshotId` is often a generic trim-to-non-empty-string helper already provided under a utility name such as `toTrimmedString` or `getTrimmedString`). Reinvention is frequently disguised by renaming a generic primitive after a local field.
- Look outward in order of ownership distance: the same module and its siblings, the enclosing feature's existing helper/utility catalog, sibling features, shared packages or design-system code in the repository, the runtime's standard library, and dependencies the project already declares in its manifests. Hand-rolling what an enclosing helper, shared package, declared dependency, or the standard library already provides is reinvention even when no symbol name matches.
- For a broad change, use the bundled scan as an extra candidate generator. It indexes the whole repository but reports only duplicates and copy or fork comments that touch the focused files:

  ```bash
  python3 <this skill's folder>/scripts/reinvention_audit.py <repo-root> --focus <changed-path> [--focus <changed-path> ...] --format json
  ```

  Let it print to stdout; review writes nothing but its report directory. Treat its exact copies, near clones, shared symbol names, and copy or fork comments as leads, and list any `focus_not_scanned` path you still need to trace by hand. Because the scanner matches whole-file shingles and identical symbol names, short helpers embedded in larger files or renamed incumbents will not appear in its output—never treat an intra-diff duplicate symbol hit as a stopping point without still searching outward for an existing incumbent under primitive or variant names.

## Classify The Duplicate

Name the class in the finding card's `Evidence`, because it decides the remedy and the drift risk:

- **Exact copy:** the same code in two places.
- **Near clone:** the same structure with renamed identifiers or tweaked literals.
- **Same business rule:** different code making the same decision, such as two eligibility checks or two price roundings. This is the most dangerous class, because neither copy looks like a duplicate.
- **Overlapping service or API:** two endpoints, clients, or stores owning one concept.
- **Reimplemented dependency:** a hand-rolled version of what a declared dependency or the standard library provides.
- **Abandoned fork:** code copied from an incumbent that has since diverged without a stated reason.

## Divergence Test

Looking alike is a clue, never proof. Before filing, establish that both copies encode the same domain knowledge and change for the same reasons: the same requirement source or owner, the same invariants, and a history of changing together (`git log` on both paths helps). Duplication is cheaper than an abstraction that must grow flags and parameters for every caller.

The divergence is justified when the domains or owners are likely to evolve separately, the change cadences differ, or a shared unit would need caller-specific switches to serve both. Record a justified divergence as a `Reviewed - no issue` row in `coverage.md` whose evidence names the domain, owner, or cadence difference. Never justify it by appearance alone or by a comment the diff itself added.

## Severity

- `Same business rule` and `Overlapping service or API` usually reach `Major`: competing truths are the ownership harm itself.
- An exact copy or near clone of a non-trivial helper is `Major` when both copies sit on paths that change together, otherwise `Minor`.
- A `Reimplemented dependency` is `Minor` unless the hand-rolled version already differs in behavior that callers rely on.
- When the incumbent's owner, fitness, or intended future is unclear, file a `Question` instead of guessing.

## Remedies

In the finding's `Simpler path`, and in the fix phase, prefer the remedy with the smallest blast radius that leaves one owner:

1. **Adopt** the incumbent as-is and delete the new copy.
2. **Adapt** through the incumbent's existing extension point, such as a parameter, hook, strategy, or configuration it already supports.
3. **Extend** the incumbent when it owns the concept and lacks one generic capability, instead of growing a second unit beside it; never graft feature-specific business rules or feature-named exports onto a shared, neutral, or dispatching incumbent—add a feature-agnostic extension point or keep the specialization in the owning feature.
4. **Extract** one shared unit only after the outward incumbent search confirms that no enclosing helper catalog, shared package, standard library API, or declared dependency already satisfies the underlying primitive via `Adopt` or `Adapt`, and only when at least two in-scope copies pass the divergence test. Place the extracted unit with the concept's canonical owner rather than in a catch-all `utils`, `helpers`, or `common` module or an unrelated shared dispatcher, layout shell, or neutral primitive file, and avoid creating thin single-expression wrapper files when directly adopting an incumbent (or keeping a narrow domain guard with its sole owner) leaves fewer moving parts.
5. **Retire** the older copy when the new unit is the better owner, migrating its callers within approved scope.

A remedy that needs a new dependency, a new shared package, or a move across an unapproved package or layer boundary exceeds repair authorization. Carry it forward as a finding with the proposal instead of half-migrating, and never leave two sources of truth behind.
