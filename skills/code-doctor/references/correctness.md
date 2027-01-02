# Correctness

## Map affected behavior

Read [visible behavior](visible-behavior.md) for user, client or downstream effects. Identify entry paths, real inputs, prior defaults, failure behavior and what the consumer observes. Account for refactor parity, interrupted and replaced flows as well as successful terminal states. Make a coverage row for each touched surface. Use `G#` behavior graphs where a changed input, guard, owner, transformation or output needs explanation.

For state, lifecycle, timeout, cancellation, queue, synchronization, cache, permission, persistence or cross-boundary changes, apply the relevant [invariant lenses](invariant-lenses.md). Map identity at initiation, state validity at resumption and all intermediate transitions. Challenge assumptions such as selected implying open, mounted implying visible, or fulfilled implying still owned.

## Recursive defect sweep

Apply the [evidence and exclusion bar](../SKILL.md#evidence-and-exclusion-bar). Seed candidates from affected behaviors and each changed hunk or untracked file. Trace control flow inwards and the caller, contract and observer effects outwards. Follow new causal leads to resolution. Check asynchronous continuations, other writers and passive observers, including those in unchanged code. Check real event order and inputs before relying on tests.

Merge findings that share a cause and production impact. Keep distinct user outcomes visible even when one remedy might address several. Give every candidate a coverage disposition. A `Reviewed - no bug found` row in a repair delta excludes newly introduced harm only. Verification of the original failure lives in the separate work record.

## Finding bar

File a `B#` only when all four hold.

1. The change introduced a defect or materially widened exposure compared with the reviewed baseline.
2. There is production harm, such as incorrect output, a visible regression, data loss, a broken capability check or significant degradation. Complexity alone qualifies only at the cost of a production failure or repeated CI work.
3. A reachable causal path and evidence support the impact. Check actual input sizes and frequency for performance claims.
4. The primary location is a changed line or an in-scope untracked file. Cite unchanged mechanisms as supporting evidence.

Exclude unsupported speculation, preferences, style, minor typos, test-only failures without production effects and defects guaranteed to be stopped by the enforced toolchain. Disabled rules provide no runtime guarantee.

Use the root cause to choose `Category`. Use `LOGIC_BUG` for incorrect behavior, `SECURITY_ISSUE` for broken authorization or exposure, `ACCIDENTALLY_COMMITTED_CODE` for harmful debug or temporary content, `POTENTIAL_EDGE_CASE` for reachable boundary failures, `PERFORMANCE_ISSUE` for material degradation, `COMPILATION_ERROR` for a failed path skipped by configured checks, `CODE_QUALITY_STYLE` for production-costly complexity only, `DOCUMENTATION_ISSUE` for documentation causing likely production misuse or `BUGBOT_RULES` for a named user rule violation that meets the four criteria.

Rate harm as `high`, `medium` or `low` based on consequence and reachability. Prioritize severe data loss, privacy or security impact and broken core workflows. Do not inflate severity to force a preferred implementation.

## Persist

Use [the correctness template](correctness-report.md) in `correctness/`. Consecutive `B#` IDs are local to the bb report. State production constraints and evidence, leave final remedy selection to [Decide](decision.md).

Derive the detection recommendation in order. Any high gives `Block`, any medium gives `Changes requested`, incomplete coverage gives `Discuss`, any low gives `Pass with caveat`, otherwise `Pass`.
