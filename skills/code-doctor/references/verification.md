# Verify and close

Verification is a bounded check of an existing decision. A request for verification authorizes no code edits or fresh detection. Resolve the source and the relevant work round, read `decision.json`, previous verdicts and selected evidence. For older work without a decision record, reconstruct from real evidence as described in [intake](decision.md). When verifying an original repair from an incremental report, recover the **original** cards and their pre-repair snapshot. Delta IDs identify new issues only. Do not infer success from the detection recommendation, total tests or reduction in finding count.

## Compare the same current state twice

```sh
python3 -B "$S/review_work.py" compare "$round"
```

This prints the original baseline A, pre-repair tree B and one current tree C. Inspect both inventories. Use `git --literal-pathspecs diff A C -- <paths>` and `git --literal-pathspecs diff B C -- <paths>` with the actual IDs and in-scope paths, then trace affected consumers. Captured trees omit excluded paths, so an unrestricted diff against A can show spurious deletions. For manual work use `review_snapshot.py inspect --mode verify --repo "$repo" --base "$A" --pre-snapshot "$B"` with the same `--exclude` options. Use `--cur-snapshot` to reproduce an old comparison. Snapshot trees include non-ignored untracked files via a temporary Git index. They are unreferenced Git objects and may eventually be pruned.

| Evidence | Question |
| --- | --- |
| Original goal against C | Does the intended user journey or structural outcome work now, including every selected trigger? |
| A → C | What behavior differs from the original contract? Did exposure widen or an implementation detail become a new requirement? |
| B → C | What did this repair change? Check the neighboring path, canceled and failed operations and other owners affected by the same cause. |
| B differs, C restores A | Treat as baseline restoration unless it violates the requested outcome, removes a new guarantee or widens exposure. |
| Problem present in B and C | Mark any required residual open or partial even when no new regression exists. |

Separate unrelated intermediate commits, pre-existing working changes and unselected claims from this repair. A staged-only repair is verified against the repaired working files with attention to the reviewed index and any pre-existing unstaged edits. Check for index hazards and protect the real index. When a mechanism now breaks a previously working path, compare narrowing, replacing or selectively undoing it before extending it. With repair authority, correct the scoped cause and verify the affected paths again. With verification alone, record the failure and stop.

## Evidence needed

- Verify each selected ID independently, even when one edit subsumes several claims. Trace the original trigger and all material subcases, observable timing, success, failure and recovery. Keep previously accepted product behavior and bounded exceptions unless their basis changed. Report newly uncovered independent issues separately, including severity.
- Verify ownership and parity on affected structural paths. For moved stateful code check lifecycle, hook order, captured identity, cancellation and export contracts. Recompute relevant file thresholds. Distinguish genuinely eliminated complexity from displacement to another layer.
- Run the permitted direct checks and required repository gates. Inspect the final diff. Report commands, failures, unresolved warnings and direct coverage. When only adjacent suites ran, say `0% direct coverage` and give the actual static evidence and blind spots. Never use a passing check to dismiss an unexercised path. Missing runtime proof may be resolved by a decisive static trace. Unresolved material uncertainty keeps the verdict open.

## Recheck prior work

`compare` and `close` read the latest verification for each earlier round. An appended correction can qualify or withdraw an earlier resolution without rewriting any decision. Check two lists separately.

- `prior_settlements` contains earlier conclusions for unselected IDs in this report. For each one still supported in C include `"retained": {"B1": {"status": "Fixed", "evidence": "…"}}` in the verdict. Preserve the prior status and cite a current trace, test or unchanged relevant paths. Without fresh evidence the unselected issue still counts toward the delivery gate. A retained ID never authorizes another edit.
- `prior_regressions` lists independent risks by report, round and verification version, including known risks from named parents. Read the referenced records. A clean B→C does not clear them. A prior `Blocking` risk still blocks delivery and `Unverified` requires review. Report any new failure separately.

Omit unresolved risks from `risk_resolutions` to keep their status. To close a risk, copy the exact key from `compare` and show how C addresses **every** issue in that record. For example, add this field to the verdict.

```json
{
  "risk_resolutions": {
    "cd-20261230-a1b2c3d4/0001/verification-0001": {
      "status": "Resolved",
      "evidence": "Captured output on success and failure contains no account or note IDs."
    }
  }
}
```

Use `Accepted` only with an additional `authority` field citing the authorized exception and its limits. It remains a caveat. Use `Open` with evidence to reopen an expired exception. When re-verifying a round, include all still-valid resolutions because each verification stands on its own.

## Record a verdict

Set `C` and `H` to the exact `current_snapshot` and `history_revision` from the same comparison. `close` rechecks both and appends an independent `verification-NNNN.json` beside the decision. If the worktree or earlier evidence changed, compare again and recheck the affected conclusions. For report drift, locate the immutable source and reconcile it first. A recorded failure returns a non-ready delivery status. Adapt the example to the actual evidence.

```sh
python3 -B "$S/review_work.py" close "$round" --current "$C" --history "$H" <<'JSON'
{
  "requirement": {"status": "Unmet", "evidence": "Restoring a draft still loses its text after a history click."},
  "findings": {
    "B1": {"status": "Partial", "evidence": "Switching alone preserves text. Clicking the thumbnail still clears the hidden draft."},
    "F2": {"status": "Fixed", "evidence": "Session restoration has one writer. The second cache was removed."}
  },
  "cumulative": "The original owner still handles the normal path. History clicks bypass its identity guard.",
  "regressions": {"status": "Clear", "evidence": "The click already lost the draft in B. No new failure on the affected paths."},
  "checks": "Traced the click and restore paths against A and B. No runtime checks were permitted.",
  "direct_coverage": "0% direct coverage. The conclusion relies on static control flow."
}
JSON
```

Use these machine tokens exactly, including case and without surrounding spaces. Write concrete evidence in the user's language.

- `requirement` takes `Met`, `Unmet` or `Unverified`.
- Every decided ID takes `Fixed` for a successful edit, `Accepted` for a justified acceptance, `Disproved` for a refuted or obsolete claim, `Deferred` for a deferral, or `Partial`, `Open` or `Unverified` for a residual. Never use an acceptance to conceal a confirmed unmet requirement.
- `regressions` takes `Clear`, `Nonblocking`, `Blocking` or `Unverified`. Include the severity, impact and evidence for each newly introduced issue. Treat unresolved material safety, data integrity and required behavior failures as blocking.
- For incomplete source coverage add `"gaps": {"status":"Closed","evidence":"…"}` or `Open` with the missing proof. Verification may settle a known gap by a bounded check without launching another sweep.

## Handoff and stopping

Lead with a prominent re-stage warning for staged targets or affected staged/working-tree conflicts. Name paths and explain that a commit would use the earlier index. Never re-stage automatically. Give the original goal verdict, per-ID results and reasons, new regressions, overall delivery status, residual gate risks, evidence paths, A/B/C, checks, direct coverage and limitations. Keep the immutable report and work links distinct.

`Ready` or `Ready with caveats` ends the work when the requested outcome is evidenced and no blocker remains. Nonblocking independent issues stay recorded. `Blocked`, `Incomplete` and `Needs review` must disclose the specific missing outcome, risk or proof. Finish feasible authorized work before stopping. Never turn a limited verification request into repairs, restart a broad audit by default or recommend re-review solely because the change involved async state. Suggest a narrowly targeted independent check only for a specific consequential uncertainty that remains unresolved.
