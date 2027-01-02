# Decide and repair

## Intake

Use this workflow only for authorized code changes or for reconstructing an existing decision to verify earlier work. Never edit an input report.

1. Resolve the named source or the latest unambiguous one in context. Read the root goal, parent, inherited decisions and each lens summary. Run `python3 -B "$S/check_report.py" "$report"`. For two legacy directories add `--paired "$other"` only when the underlying inputs match. Inspect the relevant cards and supporting ledgers. A claim belongs to a specific report ID, finding ID and location. `B1` in a later delta does not replace `B1` in the original.
2. Read the relevant earlier `decision.json` and verification records in `<repo>/tmp/reviews/<review-id>-work/`. Inherit protected behavior, previous tradeoffs, accepted exceptions, deferred items and failed approaches. Do not reopen a settled claim without new evidence or instructions. If a previous round was interrupted, reconcile the real tree and resume it.
3. Check repository rules, current branch and in-scope Git status. Pass the [exclusions](scope.md#establish-the-task-once) to the snapshot helper before inspecting working files. Protect unrelated changes, untracked work and the real index. Compare the reviewed target with this checkout, especially for staged reviews and commit ranges. Reproduce or trace each selected claim against current code, callers, the original goal and the actual baseline. If the disputed path no longer exists, identify why. Never apply a stale patch blindly.
4. A named ID, file, title or scenario narrows selection. Explicit `all` means address every confirmed issue within authorization. For a general request to repair, account for all findings and prioritize actual goal failures, production harm and ownership changes necessary for a sound repair. Defer independent low-value or disproportionate work with a reason, owner and reopening trigger. Never silently narrow an explicit request. No severity alone selects an edit.

## One decision per root cause

Group overlapping B/F claims by the mechanism and owner that can resolve them together. State what must work and what must remain unchanged. Separate a real requirement from the most recent attempted implementation. The two lenses provide evidence and constraints. Decide once for both.

| Action | Use when |
| --- | --- |
| `Fix` | A change at the owning boundary is necessary to meet a confirmed contract. |
| `Simplify` | Removing or narrowing a branch, duplicate source of truth or speculative mechanism meets the same obligations. |
| `Revert` | The task introduced a dispensable mechanism. Selectively undo only its authorized additions, preserving other work. |
| `Disprove` | Concrete evidence refutes the claim or shows it was already resolved. Cite the actual path or prior fix. |
| `Accept` | A supported exception or explicit risk decision applies. Cite the authority, limits and exit condition. |
| `Defer` | A valid issue is outside the selected effort, lacks authority or would introduce disproportionate independent risk. State the remaining impact. |

Check deletion, narrowing, replacement and repair against the same safety, data integrity, compatibility and business constraints. Preserve real ordering, identity capture, cancellation, rollback, recovery and cache invalidation. Change an incorrect behavior only as required. A behavior fix may change the specified path while unrelated behavior must remain stable. Prefer existing owners over parallel caches, flags and synchronization. Do not cut a promised feature or move a responsibility across an unauthorized boundary. If only a consequential scope choice remains, explain the tradeoff and continue independent work.

Apply the [evidence bar](../SKILL.md#evidence-and-exclusion-bar), [visible behavior checks](visible-behavior.md#resolving-visible-behavior-findings) or [shortcut checks](shortcut-lenses.md#resolving-shortcut-findings) as applicable. A `Question` needs evidence before editing. Require stronger counter-evidence for a high or Blocker dismissal. A 350-line diagnosis alone never forces extraction. Under general selection defer a minor split of a stateful legacy host with no direct coverage unless the new logic itself requires a different owner. Honor specifically requested work.

## Record before editing

Resolve `S` to this skill's scripts. Run `begin` with a JSON object on stdin. Each selected ID appears once. `expect` lists observable acceptance conditions, including the path that must stay working. Keep one group per cause and action. For different dispositions under one cause use the same cause and distinguish the reasons. This example uses an explicit subset.

```sh
python3 -B "$S/review_work.py" begin "$report" --repo "$repo" --only B1 F2 <<'JSON'
{
  "groups": [
    {
      "ids": ["B1", "F2"],
      "cause": "A second cache restores responses before ownership is known.",
      "action": "Simplify",
      "reason": "The existing session owns restoration. A second lifecycle can cancel an unrelated draft.",
      "expect": "No stale response before identification. Switching accounts preserves an unsent draft."
    }
  ]
}
JSON
```

- Omit `--only` for general prioritization. Use `--all` for explicit all. Unselected IDs stay visible in the final assessment. For an empty report with no repair target, explain the result and stop.
- Pass the same [exclusion set](scope.md#establish-the-task-once) used for the review. The command prints a new round folder and writes `decision.json` containing A, the shared pre-edit tree B, a digest of the validated Markdown, selections and reasons. Never put working records inside the source report. Use the same folder when verifying.
- For a later round add `inherited` to the input. When retrying an edit add top-level `reconsidered` explaining how narrowing, replacing or reverting the earlier approach would affect both scenarios. Use exact action names without extra whitespace.
- The script links a repeated ID within one report or an identical `cause` in this report or its named parents. For a reworded cause add a group field such as `"retry_of": "cd-20261230-a1b2c3d4/0001/B1"` pointing to the earlier edit. Judge semantic overlap yourself. Only prior work records in this checkout are discoverable. If unavailable, cite the original decision and record the reassessment in prose.
- Legacy bb/tb directories use their report ID (joined with `+` for a matching pair). Supply `goal` in the input. For legacy working-tree and staged scopes a literal `HEAD` resolves to the report's full `Reviewed HEAD`. Pass `--base <full-A>` when the original differs or cannot be resolved. It is required for all legacy repair deltas. For a relocated checkout document the evidence in `checkout_reason`. A paired flag cannot reconcile mismatched scopes.
- Only when reconstructing already completed work for **verification**, add `--pre-snapshot <actual-B>` to preserve its pre-edit state. Do not substitute today's tree. When an essential input is missing, use the limited-verification path below.

## Repair

Briefly state the chosen scope and rationale. Make one cohesive pass per cause and protect real contracts while removing unnecessary mechanisms. Correct only verified claims covered by the authorization. Do not edit for `Accept`, `Defer` or `Disprove`. A newly discovered issue belongs in this pass only when inseparable from the selected repair. Report unrelated issues independently. Follow repository rules for tests, dependencies, commands and cross-package changes. Leave repairs unstaged. No commit, push, deployment, branch change or external communication is implied.

Continue to [verification](verification.md). A failed check within scope calls for correcting the cause and rechecking. A repeated failure of the same approach calls for a new decision before another implementation, without automatically expanding the review.

## Legacy or limited inputs

For single-file Bugbot, regression-review, Thermobot, thermo-review, hack-review or explicitly assigned external feedback, read the material in full. Preserve original IDs, distinguish legacy visible-behavior `F#` from structural `F#`, include decomposition items and keep accepted exceptions separate. Assign stable `C#` IDs to unnumbered claims. Preserve their severities and underlying evidence. Check counts, coverage and selection manually.

If an old report has formatting drift, disclose it and reconcile against the source without rewriting it. A missing card, disputed identity or masked coverage gap blocks conclusions that depend on it. When the JSON workflow cannot represent the source, use a fresh separate work directory with the same decisions, A/B, evidence and verification fields in Markdown. Use the snapshot helper for available Git comparisons. Never claim machine validation or full verification of unavailable evidence. Respect instructions limiting writes or requiring a chat-only response.
