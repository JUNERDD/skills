# Scope and immutable evidence

## Establish the task once

Capture the original user-visible or structural outcome, protected behavior, authorized boundaries and intent sources. Use the named change set. For a PR use its actual base and head. For a named file set retain only the requested files and dependencies required to understand them. Disclose exclusions.

When scope is unspecified, review all uncommitted changes if any exist, including staged, unstaged and non-ignored untracked files outside review output. Otherwise review the feature branch against its identifiable integration target or repository default. Never assume the tracking branch of the current feature is its integration target. With no identifiable change set, explain what is missing without fabricating a report.

Resolve `S` to this skill's scripts and `repo` to the absolute checkout. Use the same output for both lenses.

```sh
python3 -B "$S/review_snapshot.py" inspect --repo "$repo" --mode uncommitted
```

| Input | Arguments | Evidence scope |
| --- | --- | --- |
| Working tree | `--mode uncommitted` | HEAD to all local edits plus non-ignored untracked files |
| Staged only | `--mode staged` | HEAD to index, reading the actual staged blobs |
| Branch | `--mode branch [--base <target>]` | Merge base to working tree including local and untracked changes |
| Commit range or exact PR | `--mode range --base <start> --end <end>` | Pinned commits only. Use the resolved merge base for an exact PR. |
| Explicit fresh scan of a repair | `--mode repair-delta --pre-snapshot <B>` | Pre-repair tree to current tree. Use `--cur-snapshot` for an explicit frozen target. |

Use `--prior-head` when tracing a parent report. For narrower scopes disclose unreviewed branch commits, counts and representative SHAs. For staged scans also report unstaged and out-of-index untracked paths. Read new files fully.

Exclude `tmp/reviews/` by default. Pass every access exclusion as `--exclude <relative-path>` to `inspect`, `tree`, `index-hazard`, `reinvention_audit.py` and `review_work.py begin`. Record the set in the assumptions. These are literal files or directory prefixes relative to the repository root. Quote routes such as `'src/[id]'` in the shell. Equivalent paths such as `./private` and `src/../private`, duplicates and option order give the same scope. Use forward slashes and stay below the root.

Only in-scope entries contribute to snapshot trees, status and re-stage warnings. Keep manual reads within those boundaries. For named files use `git --no-optional-locks -c diff.autoRefreshIndex=false --literal-pathspecs diff -- <paths>`. The flags prevent Git from refreshing the whole index after a timestamp-only change. `--focus` filters results only. When access is restricted to named files, use path-specific reads and the manual record instead of scanning the whole checkout.

For a narrower file set specify it in both assumptions and use one common restricted inventory. Structural review of pasted code may use a synthetic inventory row, `pasted code` scope, `provided snippet context` baseline and `N/A for pasted code` for HEAD and fingerprint. Do not infer a checkout for a snippet.

The task baseline **A** is the code before the original change. Normally use the first resolved baseline. Recover the actual original from the parent if this review starts mid-task. The repair snapshot **B** can already contain speculative solutions. It never replaces A. Resolve both to full Git IDs. When a baseline cannot be recovered, state the missing comparison and avoid a clean verdict. Never substitute today's HEAD.

## Report layout

Create a fresh `tmp/reviews/YYYY-MM-DD-code-doctor-<random-id>/` with a lowercase alphanumeric suffix of at least four characters. Put each selected lens in its own subdirectory. Preserve the bb/tb evidence formats for historical interoperability. Use one root README, with fields on single lines. Replace the example, omit links to absent lenses and use `joint`, `correctness` or `maintainability` for `Lenses`.

```markdown
# Code Doctor

- Review ID: cd-20261230-a1b2c3d4
- Lenses: joint
- Goal: Preserve a user's draft when switching documents without showing it to another user.
- Original baseline: <full A>
- Parent review: None
- Inherited settlements: None

[Behavior](correctness/README.md) · [Structure](maintainability/README.md)
```

Summarize the independent recommendations, actual sources of intent and any cross-lens clusters below the links. A joint recommendation is the more restrictive of the two. Keep the root goal observable. Preserve literal text in `Goal` and `Inherited settlements`, including code, masks and wildcards. If requirements are unavailable, identify the behavior inferred from the change and its callers.

For a follow-up put only the parent ID in `Parent review` (`cd-…`, `bb-…`, `tb-…` or `bb-…+tb-…`). Cite the round path, exceptions, failed options and decisions below the links. A re-scan may change their status only with new evidence. A repair-delta review must retain the original A and name its parent, even when only B→C was scanned.

For each lens use the same repo root, resolved baseline of this scan, reviewed HEAD, scope and `sha256-` fingerprint. Use `staged diff` for both staged scopes. For repair deltas use `repair delta` in correctness and `post-fix delta` in maintainability. For a delta of a joint review, the maintainability parent is its tb ID. When no previous structural lens existed, record the actual parent ID. Avoid independent scope inference per lens.

Re-run the same inspection at handoff. On drift reconcile affected traces or mark coverage incomplete with the changes identified. Fix formatting and consistency errors in the new report before returning it.

```sh
python3 -B "$S/check_report.py" "$report"
```

Use regular Markdown files and directories. Symbolic links in the evidence tree are rejected. The check validates structure and recommendations. Joint and paired reports must also agree on both snapshot metadata and the actual changed-file inventory. A successful check says nothing about whether a subsequent repair meets its goal. Never append repair results to the report.
