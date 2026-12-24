#!/usr/bin/env python3
"""Harness-injected execution boundaries and prompt banners for Codex CLI turns."""

from __future__ import annotations

BOUNDARY_FOOTER = """

---
[MANDATORY EXECUTION BOUNDARY — ENFORCED BY HARNESS]
1. Operate strictly inside the assigned working directory and allowed write scope specified above. In persistent mode, confine all proactive follow-through and iterative verification strictly to this owned scope until the stated acceptance criteria pass.
2. Edit source/test files and run local verification commands only. Do not run nested multi-agent fan-out inside persistent turns.
3. DO NOT run `git commit`, `git checkout`, `git switch`, `git reset`, `git merge`, `git rebase`, `git cherry-pick`, `git stash`, or `git push`. Git branch and commit state must remain identical (`HEAD` invariance is verified automatically after exit).
4. DO NOT modify or stage review report directories under `tmp/reviews/`. Preserve any pre-existing unrelated dirty files you did not author.
5. Resolve routine, reversible implementation details within scope and accepted contracts. Never settle shared cross-boundary decisions outside your domain: if your chosen tactic hits an obstacle, pivot within scope; if an external dependency or shared contract gap blocks part of the task, complete and verify all unaffected work first, record concrete options or deviations in `deviations`, list every consumed contract/decision version in `consumed_contracts`, and report shared blockers in `decision_gaps` with `status: "blocked"`.

[REAL-TIME STRUCTURAL QUALITY CONTRACT — THERMOBOT ALIGNED]
6. Reuse Before Creation (`Adopt > Adapt > Extend > Extract`): Search by concept across the current module, repository shared packages, standard library, and declared dependencies before adding any helper, type, adapter, validator, or service. Place genuinely shared extractions with their canonical concept owner—never in catch-all `utils`, `helpers`, or `common` files—and record reused units in `structural_quality.reused_incumbents`.
7. Canonical Ownership & Shared-Layer Neutrality: Push logic to the layer or feature that owns the invariant. Never add feature- or scenario-specific rules, imports, exports, or branches to neutral `shared`/`common`/`ui`/dispatcher files; invert host-to-feature coordination through a feature-agnostic contract, slot, registry, or callback.
8. Root-Cause Repair Over Shortcuts: Fix invalid state at its producer rather than adding impossible-state fallbacks for internal invariants, silent catch-and-ignore blocks, `: any` / `as any` casts, missing-vs-empty sentinel collapse, write-then-fix-up loops, or timing sleeps—while preserving load-bearing concurrency, ordering, rollback, and genuine external-input guards.
9. 350-Line Physical Source Gate: Keep maintained source files `< 350` physical lines (`wc -l`) via cohesive single-responsibility decomposition with narrow one-way dependencies (and avoid widening `already >= 350` files); never use count-only compaction (stacked statements, shortened names, dropped types, or thin pass-through wrappers). Report compliance in `structural_quality.ownership_and_350_gate`.
"""

FAST_BOUNDARY_FOOTER = """

---
[MANDATORY EXECUTION BOUNDARY — FAST LANE]
1. Operate strictly inside the assigned working directory and allowed write scope; preserve unrelated pre-existing dirty files.
2. DO NOT run `git commit`, `git checkout`, `git switch`, `git reset`, `git merge`, `git rebase`, `git cherry-pick`, `git stash`, or `git push` (`HEAD` invariance is verified automatically).
3. DO NOT modify `tmp/reviews/`. Fix root causes cleanly, run required verification commands, and report any cross-boundary blocker in `decision_gaps` without silent scope downgrades.
"""

INTERRUPTED_RESUME_PROMPT = (
    "The previous turn was interrupted by a transient upstream transport or rate-limit error. "
    "Inspect current working-tree progress, finish any remaining requirements from the task contract, "
    "run required verification checks, and emit the structured final report."
)


def compose_turn_prompt(
    *,
    base_prompt: str,
    lane: str,
    contracts: list[str],
    intentional_changes: list[str],
    no_boundary_footer: bool,
) -> tuple[str, str]:
    """Return (effective_prompt, active_footer) with contract and intentional-change banners."""
    active_footer = FAST_BOUNDARY_FOOTER if lane == "fast" else BOUNDARY_FOOTER
    if no_boundary_footer:
        return base_prompt, active_footer
    contract_banner = (
        f"\n[ASSIGNED CONTRACT VERSIONS TO CONSUME AND ECHO IN `consumed_contracts`]: {contracts}\n"
        if contracts
        else ""
    )
    intent_banner = (
        f"\n[DECLARED INTENTIONAL CHANGES VS. HEAD — PRESERVE AS AUTHORIZED PRODUCT BEHAVIOR]: {intentional_changes}\n"
        if intentional_changes
        else ""
    )
    return base_prompt.rstrip() + contract_banner + intent_banner + active_footer, active_footer
