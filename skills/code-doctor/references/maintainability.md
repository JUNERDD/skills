# Maintainability

Review the cost of understanding, changing and preserving the affected behavior. Establish which layer guarantees each invariant and which responsibilities the diff added, duplicated or exposed. Correct execution can coexist with structural defects.

## Sweep

1. Inventory every changed source file, tests, configuration and exclusions with physical line counts, then map touched ownership boundaries. Apply the [evidence and exclusion bar](../SKILL.md#evidence-and-exclusion-bar) to findings, waivers and dismissals.
2. Trace new helpers, types, branches, fallbacks, abstractions, duplicated blocks and lifecycle coordination through imports, public contracts, stores, observers and callers. Check for broad casts, optional pairs, overloaded flags, missing versus empty values and two sources of truth.
3. Use the [shortcut lenses](shortcut-lenses.md) for boundary bypasses, hidden ordering dependencies and patches masking the source. Preserve genuinely external validation and externally justified bounded exceptions. Require scope, owner, exit trigger and evidence for each `Intentional exception`.
4. For new helpers, services, types or clones, apply the [reuse lenses](reuse-lenses.md). Check repository owners, standard library and declared dependencies. Use `reinvention_audit.py` on broad changes only within permitted paths. Confirm actual domain and change cadence before proposing consolidation.
5. Follow new leads until no causally connected structural risks remain. Keep meaningful test and config structure in scope. Account for each candidate and boundary in coverage. Cross-reference a related `B#` when available. Avoid duplicating runtime proof or prescribing complexity beyond what the protected behavior needs.

## 350-line diagnosis

Use physical `wc -l` counts. Below 350 is `under 350`. A move from below 350 to at least 350 is `crossed 350`. At least 350 on both sides is `already over 350`.

When a file crosses the threshold or absorbs new responsibilities above it, map reasons to change, side effects, dependency clusters and orchestration duties. Suggest the smallest cohesive separation or owner move that reduces the original unit's responsibilities with narrow one-way dependencies. Reject dense formatting, arbitrary splits, dropped types or comments, catch-all utilities and pass-through wrappers.

Allow an evidence-backed waiver for a single responsibility where splitting harms locality or contracts, for a shrinking or minor touch without new coupling, or for bounded wiring in a legacy host where the domain logic already has its own owner and extracting untested stateful plumbing would add disproportionate risk. Verify against baseline code. Use `excluded` for non-source artifacts as specified in [the inventory template](maintainability-report.md#filesmd).

## Findings and severity

Use a separate `F#` for each distinct owner, contract or boundary that needs a different remedy. Combine examples of one cause. Explain the structural harm and the simplest alternative that preserves confirmed contracts. Examine deleting or narrowing an unsupported new mechanism before proposing synchronization, parsing or lifecycle complexity. Never infer that a rare path is dispensable from an invented probability.

- `Blocker` means serious ongoing delivery risk, such as demonstrably unsafe mixed ownership or substantial avoidable complexity.
- `Major` means a meaningful ownership, type-contract, reuse or decomposition flaw that should be resolved before merge.
- `Minor` means a lower-impact concern or nonblocking decomposition gap.
- `Question` means missing intent or ownership evidence materially affects the decision.

Persist [the maintainability template](maintainability-report.md) in `maintainability/`. Consecutive `F#` IDs are local to the tb report. Any Blocker gives `Block`, any Major gives `Changes requested`, any Question or coverage gap gives `Discuss`, any Minor gives `Pass with caveat`, otherwise `Pass`. File length by itself never sets the severity.
