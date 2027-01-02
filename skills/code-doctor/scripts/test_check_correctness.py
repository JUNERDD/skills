"""Lens-level regression tests for check_correctness.py."""

import io
import shutil
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_correctness  # noqa: E402


def make_finding(
    bid,
    severity="high",
    category="LOGIC_BUG",
    title="Stale token breaks open document send",
    heading=None,
    selector=None,
    extra_body="",
):
    """Build a minimal valid Bugbot finding file."""
    h1 = heading or "# {} {} - {}".format(bid, severity, title)
    sel = bid if selector is None else selector
    lines = [
        h1,
        "",
        "- Category: `{}`".format(category),
        "- Location: [src/doc.ts:10-25](/repo/src/doc.ts#L10)",
        "- Confirmation selector: `{}`".format(sel),
        "",
        "Description: Revoking shared handles while tokens remain in Undo state breaks later sends.",
        "",
        "Rationale: Verified against `HEAD:src/doc.ts:10`, which kept inline content intact across Undo.",
        "",
        "Evidence:",
        "",
        "- `src/doc.ts:10-25`: replaces inline source with transient handle.",
        "- `src/bridge.tsx:48-53`: prunes only closed documents, leaving dead handles alive.",
    ]
    if extra_body:
        lines.append(extra_body)
    return "\n".join(lines) + "\n"


def write_report(
    root,
    findings,
    recommendation,
    completion="Complete within reviewed scope",
    coverage=None,
    graphs=None,
    diff_inventory=None,
    changed_files=None,
    dismissed=None,
    blind_spots=None,
    report_id="bb-20261229-a1b2c3d4",
    diff_mode="uncommitted changes",
    reviewed_head="32cf4ef58251",
    input_fingerprint="sha256-6f753454a7c3408a59e2f4bed2fb2fc74458ebc3f6317ba076e026093d25c8c2",
    snapshot_consistency="unchanged at handoff",
    must_review=None,
    extra_readme="",
    ledger_links=None,
    repo="/repo",
):
    """Write a complete valid Bugbot report directory.

    `findings` maps `B#` to either `severity` (str) or `(severity, category, title)`.
    """
    norm_findings = {}
    for bid, spec in findings.items():
        if isinstance(spec, tuple):
            sev, cat, title = spec
        else:
            sev, cat, title = spec, "LOGIC_BUG", "Stale token breaks open document send"
        norm_findings[bid] = (sev, cat, title)

    counts = " | ".join(
        "{} {}".format(sev, sum(v[0] == sev for v in norm_findings.values())) for sev in check_correctness.SEVERITIES
    )
    if norm_findings:
        index_rows = "\n".join(
            "| [`{0}`](findings/{0}.md) | `{1}` | `{2}` | [src/doc.ts:10-25](/repo/src/doc.ts#L10) | {3} |".format(
                bid, sev, cat, title
            )
            for bid, (sev, cat, title) in norm_findings.items()
        )
        index_block = (
            "| ID | Severity | Category | Location | Title |\n"
            "| --- | --- | --- | --- | --- |\n"
            + index_rows
        )
    else:
        index_block = "No introduced production bugs identified in the reviewed scope."

    if must_review is None:
        must_review = ", ".join(list(norm_findings.keys())[:3]) if norm_findings else "None"

    if diff_inventory is None:
        diff_inventory = ["| `src/doc.ts` | `modified` | `selection lifecycle, send gate` |"]
    if changed_files is None:
        changed_files = len(diff_inventory)

    if ledger_links is None:
        ledger_links = [
            "- [Detection coverage ledger](coverage.md): `1 row`",
            "- [Evidence appendix](evidence.md): `1 graph, 1 file`",
        ]

    readme_text = "\n".join(
        [
            "# Bugbot Report",
            "",
            "## Report Contract",
            "",
            "- Report type: `bugbot`",
            "- Report ID: `{}`".format(report_id),
            "- Review date: `2026-12-29`",
            "- Report directory: `tmp/reviews/2026-12-29-bugbot-report-a1b2c3d4`",
            f"- Repository root: `{repo}`",
            "- Artifact status: `Fixed review input; do not rewrite during repair`",
            "",
            "## Scope",
            "",
            "- Diff mode: `{}`".format(diff_mode),
            "- Requested base: `None`",
            "- Resolved baseline: `{}`".format(reviewed_head),
            "- Reviewed HEAD: `{}`".format(reviewed_head),
            "- Reviewed target: `current working tree plus untracked non-ignored files`",
            "- Input fingerprint: `{}`".format(input_fingerprint),
            "- Snapshot consistency: `{}`".format(snapshot_consistency),
            "- Changed files: `{}`".format(changed_files),
            "- Completion: `{}`".format(completion),
            "- Custom instructions: `None`",
            "- Assumptions: `None`",
            "",
            "## Detection Snapshot",
            "",
            "- Recommendation: `{}`".format(recommendation),
            "- Why now: `Verified defect impact across changed entry points.`",
            "- Findings count: `{}`".format(counts),
            "- Must-review now: `{}`".format(must_review),
            "- Coverage confidence: `high`",
            "- Biggest blind spot: `None identified`",
            "",
            "## Findings Index",
            "",
            index_block,
            "",
            "## Ledgers",
            "",
            "\n".join(ledger_links),
        ]
    )
    if extra_readme:
        readme_text += "\n\n" + extra_readme
    (root / "README.md").write_text(readme_text + "\n", encoding="utf-8")

    if norm_findings:
        (root / "findings").mkdir(exist_ok=True)
        for bid, (sev, cat, title) in norm_findings.items():
            (root / "findings" / (bid + ".md")).write_text(
                make_finding(bid, severity=sev, category=cat, title=title),
                encoding="utf-8",
            )

    if coverage is None:
        if norm_findings:
            coverage_rows = [
                "| `area-{0}` | `src/doc.ts:10-25` | `select -> undo -> send` | `preserves token (HEAD:src/doc.ts:10)` | `Finding {0}` | `static trace` |".format(
                    bid
                )
                for bid in norm_findings
            ]
        else:
            coverage_rows = [
                "| `send flow` | `src/doc.ts:10-25` | `submit message` | `sends payload (HEAD:src/doc.ts:10)` | `Reviewed - no bug found` | `verified all callers` |"
            ]
    else:
        coverage_rows = coverage

    (root / "coverage.md").write_text(
        "# Detection Coverage Ledger\n\n"
        "| Area / behavior / candidate | Changed entry point | Trigger / event sequence | Expected behavior and source | Status | Evidence / exclusion / next step |\n"
        "| --- | --- | --- | --- | --- | --- |\n"
        + ("\n".join(coverage_rows) + "\n" if coverage_rows else ""),
        encoding="utf-8",
    )

    if graphs is None:
        if norm_findings:
            first_bid = next(iter(norm_findings))
            graph_block = (
                "| ID | Surface | Baseline path | After-change path | Delta | Ledger / finding link |\n"
                "| --- | --- | --- | --- | --- | --- |\n"
                "| `G1` | `doc send` | `inline -> send` | `handle -> dead -> fail` | `transient handle` | `Finding {}` |".format(
                    first_bid
                )
            )
        else:
            graph_block = "None built - linear stateless helper path."
    elif isinstance(graphs, str):
        graph_block = graphs
    else:
        graph_block = (
            "| ID | Surface | Baseline path | After-change path | Delta | Ledger / finding link |\n"
            "| --- | --- | --- | --- | --- | --- |\n"
            + "\n".join(graphs)
        )

    diff_block = (
        "| Path | Change status | Production surfaces considered |\n"
        "| --- | --- | --- |\n"
        + "\n".join(diff_inventory)
        if diff_inventory
        else "None."
    )
    dismissed_block = dismissed or "None."
    blind_block = blind_spots or "None identified."

    evidence_text = "\n".join(
        [
            "# Evidence Appendix",
            "",
            "## Behavior Graph Deltas",
            "",
            graph_block,
            "",
            "## Diff Inventory",
            "",
            diff_block,
            "",
            "## Verification Commands",
            "",
            "- `git diff HEAD --stat` -> `1 file changed`",
            "",
            "## Dismissed Or Merged Candidates",
            "",
            dismissed_block,
            "",
            "## Blind Spots",
            "",
            blind_block,
        ]
    )
    (root / "evidence.md").write_text(evidence_text + "\n", encoding="utf-8")


class CheckCorrectnessTest(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp())

    def tearDown(self):
        shutil.rmtree(self.root)

    def reset_root(self):
        shutil.rmtree(self.root)
        self.root.mkdir()

    def problems(self):
        return check_correctness.check(self.root)[0]

    def test_consistent_report_and_legacy_self_check_pass(self):
        legacy_self_check = (
            "## Report Self-Check\n\n"
            "- `yes` Every indexed finding has exactly one file under `findings/`.\n"
            "- `yes` Recommendation follows the skill's mechanical mapping."
        )
        write_report(
            self.root,
            {"B1": "high", "B2": ("medium", "POTENTIAL_EDGE_CASE", "Folded base64 regex truncates padding")},
            "Block",
            extra_readme=legacy_self_check,
        )
        self.assertEqual(self.problems(), [])
        buf = io.StringIO()
        with redirect_stdout(buf):
            code = check_correctness.main(["check_correctness.py", str(self.root)])
        self.assertEqual(code, 0)
        self.assertIn("OK: 2 findings, 2 coverage rows.", buf.getvalue())

    def test_zero_findings_requires_omitted_findings_dir(self):
        write_report(self.root, {}, "Pass")
        self.assertEqual(self.problems(), [])

        # Empty or stray `findings/` directory when 0 findings exist must fail.
        (self.root / "findings").mkdir()
        self.assertIn("findings/: folder must be omitted when there are no findings", "\n".join(self.problems()))

    def test_title_word_limit_category_severity_and_selector_enforced(self):
        write_report(self.root, {"B1": "high"}, "Block")
        (self.root / "findings" / "B1.md").write_text(
            make_finding(
                "B1",
                severity="high",
                category="UNKNOWN_CAT",
                title="One two three four five six seven eight nine",
                selector="B2",
            ),
            encoding="utf-8",
        )
        text = "\n".join(self.problems())
        self.assertIn("heading title has 9 words, maximum is 8", text)
        self.assertIn("unknown Category `UNKNOWN_CAT`", text)
        self.assertIn("Category `UNKNOWN_CAT` differs from the index (`LOGIC_BUG`)", text)
        self.assertIn("Confirmation selector `B2` does not match `B1`", text)

    def test_consecutive_ids_and_one_to_one_card_matching(self):
        write_report(self.root, {"B1": "high", "B3": "low"}, "Block")
        self.assertIn("Findings Index IDs must be consecutive (B1..B2), got B1, B3", "\n".join(self.problems()))

        self.reset_root()
        write_report(self.root, {"B1": "high", "B2": "medium"}, "Block")
        (self.root / "findings" / "B2.md").unlink()
        (self.root / "findings" / "B9.md").write_text(make_finding("B9", severity="low"), encoding="utf-8")
        text = "\n".join(self.problems())
        self.assertIn("B2 is indexed but findings/B2.md is missing", text)
        self.assertIn("findings/B9.md: finding file is missing from the README index", text)

    def test_mechanical_recommendation_and_severity_counts(self):
        cases = [
            ({"B1": "high"}, "Complete within reviewed scope", "Block"),
            ({"B1": "medium"}, "Complete within reviewed scope", "Changes requested"),
            ({"B1": "low"}, "Incomplete - missing runtime check", "Discuss"),
            ({"B1": "low"}, "Complete within reviewed scope", "Pass with caveat"),
            ({}, "Complete within reviewed scope", "Pass"),
        ]
        for findings, comp, expected_rec in cases:
            self.reset_root()
            cov = None
            if comp.startswith("Incomplete"):
                cov = [
                    *(
                        [
                            "| `b1` | `src/doc.ts:1` | `run` | `ok (HEAD)` | `Finding B1` | `traced` |"
                        ]
                        if findings
                        else []
                    ),
                    "| `gap` | `src/doc.ts:2` | `oauth` | `ok (spec)` | `Not covered` | `blocked on live IdP; run staging trace` |",
                ]
            write_report(self.root, findings, "Pass", completion=comp, coverage=cov)
            problems = self.problems()
            if expected_rec == "Pass":
                self.assertEqual(problems, [])
            else:
                self.assertIn("the mapping gives `{}`".format(expected_rec), "\n".join(problems))

    def test_changed_files_matches_diff_inventory_rows(self):
        write_report(
            self.root,
            {},
            "Pass",
            changed_files=3,
            diff_inventory=["| `src/doc.ts` | `modified` | `send path` |"],
        )
        self.assertIn("Diff Inventory has 1 rows, but README.md Changed files says 3", "\n".join(self.problems()))

    def test_behavior_graph_deltas_and_range_links(self):
        coverage = [
            "| `a1` | `src/a.ts:1` | `t1` | `e1` | `Finding B1` | `ev1` |",
            "| `a2` | `src/a.ts:2` | `t2` | `e2` | `Finding B2` | `ev2` |",
            "| `a3` | `src/a.ts:3` | `t3` | `e3` | `Finding B3` | `ev3` |",
            "| `a4` | `src/a.ts:4` | `t4` | `e4` | `Intentional change` | `PR #42 product spec` |",
        ]
        graphs = [
            "| `G1` | `s1` | `base` | `after` | `delta` | `Finding B1` |",
            "| `G2` | `s2` | `base` | `after` | `delta` | `Intentional change (with edge defects in B2\u2013B3)` |",
        ]
        write_report(
            self.root,
            {"B1": "high", "B2": "medium", "B3": "low"},
            "Block",
            coverage=coverage,
            graphs=graphs,
        )
        self.assertEqual(self.problems(), [])

        # Dangling B4 in range B2-B4 and non-consecutive G3 caught.
        bad_graphs = [
            "| `G1` | `s1` | `base` | `after` | `delta` | `Finding B1` |",
            "| `G3` | `s2` | `base` | `after` | `delta` | `Intentional change (with edge defects in B2\u2013B4)` |",
        ]
        self.reset_root()
        write_report(
            self.root,
            {"B1": "high", "B2": "medium", "B3": "low"},
            "Block",
            coverage=coverage,
            graphs=bad_graphs,
        )
        text = "\n".join(self.problems())
        self.assertIn("Behavior Graph Deltas IDs must be consecutive (G1..G2), got G1, G3", text)
        self.assertIn("G3 references B4, which is not indexed", text)

    def test_coverage_statuses_reverse_mapping_and_not_covered_gate(self):
        # Empty evidence on Intentional change / Reviewed - no bug found / Not covered, missing B2 reverse row, and Complete with Not covered.
        coverage = [
            "| `a1` | `src/a.ts:1` | `t1` | `e1` | `Finding B1` | `traced` |",
            "| `a2` | `src/a.ts:2` | `t2` | `e2` | `Intentional change` | `` |",
            "| `a3` | `src/a.ts:3` | `t3` | `e3` | `Reviewed - no bug found` | `` |",
            "| `a4` | `src/a.ts:4` | `t4` | `e4` | `Not covered` | `` |",
        ]
        write_report(self.root, {"B1": "high", "B2": "low"}, "Block", coverage=coverage)
        text = "\n".join(self.problems())
        self.assertIn("is Intentional change but Evidence / exclusion / next step does not name", text)
        self.assertIn("is Reviewed - no bug found but Evidence / exclusion / next step is empty", text)
        self.assertIn("is Not covered, so Completion must be Incomplete", text)
        self.assertIn("is Not covered but Evidence / exclusion / next step is empty", text)
        self.assertIn("B2 is indexed but not referenced in the coverage ledger", text)

    def test_split_ledgers_and_optional_subsumption_clusters(self):
        clusters = (
            "## Remedy / Subsumption Clusters\n\n"
            "| Cluster | Findings | Root mechanism | Subtractive / root-cause remedy |\n"
            "| --- | --- | --- | --- |\n"
            "| `C1` | `B1, F4` | `speculative handle table` | `Revert transient handle table` |\n"
        )
        write_report(
            self.root,
            {"B1": "high"},
            "Block",
            extra_readme=clusters,
            ledger_links=[
                "- [Core coverage](coverage/core.md): `1 row`",
                "- [Evidence appendix](evidence.md): `1 graph`",
            ],
        )
        (self.root / "coverage.md").unlink()
        (self.root / "coverage").mkdir()
        (self.root / "coverage" / "core.md").write_text(
            "# Coverage\n\n"
            "| Area | Entry | Trigger | Expected | Status | Evidence |\n"
            "| --- | --- | --- | --- | --- | --- |\n"
            "| `core` | `src/doc.ts:1` | `undo` | `valid (HEAD)` | `Finding B1` | `traced` |\n",
            encoding="utf-8",
        )
        (self.root / "coverage" / "unlinked.md").write_text(
            "# Coverage\n\n"
            "| Area | Entry | Trigger | Expected | Status | Evidence |\n"
            "| --- | --- | --- | --- | --- | --- |\n"
            "| `extra` | `src/x.ts:1` | `init` | `ok (HEAD)` | `Reviewed - no bug found` | `clean` |\n",
            encoding="utf-8",
        )
        text = "\n".join(self.problems())
        self.assertIn("split ledger `coverage/unlinked.md` is not linked from README.md", text)

        # Dangling B9 in Remedy / Subsumption Clusters is caught while paired F4 is allowed.
        readme = self.root / "README.md"
        readme.write_text(readme.read_text(encoding="utf-8").replace("B1, F4", "B1, B9, F4"), encoding="utf-8")
        self.assertIn("Remedy / Subsumption Clusters references B9, which is not indexed", "\n".join(self.problems()))

    def test_input_fingerprint_formats_and_placeholders_caught(self):
        # Repair delta tree pair passes.
        write_report(
            self.root,
            {},
            "Pass",
            diff_mode="repair delta",
            input_fingerprint="4b825dc642cb6eb9a060e54bf8d69288fbee4904..8ab686eafeb1f44702738c8b0f24f2567c36da6d",
        )
        self.assertEqual(self.problems(), [])

        # Unfilled sha256-... and template placeholders fail, while TS generics/JSX pass.
        self.reset_root()
        write_report(
            self.root,
            {},
            "Pass",
            report_id="bb-YYYYMMDD-<random-id>",
            input_fingerprint="sha256-...",
            extra_readme="- Verified `WeakMap<Blob, string>` and `<template>` parsing without `[yes | no]` leftovers.",
        )
        text = "\n".join(self.problems())
        self.assertIn("Report ID `bb-YYYYMMDD-<random-id>` must match", text)
        self.assertIn("Input fingerprint is missing or an unfilled placeholder", text)
        self.assertIn("unfilled template placeholder `[yes | no]`", text)

    def test_non_report_path_exits_2(self):
        buf = io.StringIO()
        with redirect_stdout(buf):
            code = check_correctness.main(["check_correctness.py", str(self.root)])
        self.assertEqual(code, 2)

    def test_must_review_dismissed_merge_and_missing_evidence_sections(self):
        write_report(
            self.root,
            {"B1": "high"},
            "Block",
            must_review="b1, B9",
            coverage=[
                "| `a1` | `src/a.ts:1` | `t1` | `e1` | `Finding B1` | `ok` |",
                "| `a2` | `src/a.ts:2` | `t2` | `e2` | `Finding b1` | `bad case` |",
            ],
            dismissed=(
                "| Candidate | Decision | Reason / exclusion evidence |\n"
                "| --- | --- | --- |\n"
                "| `extra candidate` | `merged into B99` | `same path` |"
            ),
        )
        ev = self.root / "evidence.md"
        ev.write_text(ev.read_text(encoding="utf-8").replace("## Blind Spots", "## Notes"), encoding="utf-8")
        text = "\n".join(self.problems())
        self.assertIn("Must-review now has malformed lowercase finding ID `b1`", text)
        self.assertIn("Must-review now references B9, which is not indexed", text)
        self.assertIn("has no recognized status (`Finding b1`)", text)
        self.assertIn("merges into B99, which is not indexed", text)
        self.assertIn("evidence.md: missing required section `## Blind Spots`", text)


if __name__ == "__main__":
    unittest.main()
