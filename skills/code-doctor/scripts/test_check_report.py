"""Exercise the public validator on real Markdown bundles and the two historical entry points."""

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

SCRIPTS = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPTS))
import check_report  # noqa: E402
from test_check_correctness import write_report as write_correctness  # noqa: E402
from test_check_maintainability import write_report as write_maintainability  # noqa: E402

HEAD = "a" * 40
REVIEW_ID = "cd-20261230-a1b2c3d4"
GOAL = "Mask as `***` and retain `a * b`."
SETTLEMENTS = "[F2](#waiver) Keep `*.txt` as-is."


def write_bundle(root, *, head=HEAD, repo="/repo", goal=GOAL, settlements=SETTLEMENTS,
                 joint=True, review_id=REVIEW_ID, parent="None"):
    """Create a self-contained report for either the validator or the repair CLI."""
    behavior = root / "correctness"
    structure = root / "maintainability"
    snapshot = {"repo": repo, "reviewed_head": head, "input_fingerprint": "sha256-" + "b" * 64}
    behavior.mkdir(parents=True)
    write_correctness(behavior, {"B1": "high", "B2": "low"}, "Block", **snapshot)
    links = "[Behavior](correctness/README.md)"
    if joint:
        structure.mkdir()
        write_maintainability(
            structure, {"F1": "Major"}, "Changes requested", scope_reviewed="uncommitted changes", baseline=head,
            files=["| `src/doc.ts` | source | 10 | 11 | under 350 | Finding F1 |"], **snapshot,
        )
        links += " [Structure](maintainability/README.md)"
    lenses = "joint" if joint else "correctness"
    (root / "README.md").write_text(
        f"- Review ID: {review_id}\n- Lenses: {lenses}\n- **Goal:** {goal}\n"
        f"- Original baseline: {head}\n- Parent review: {parent}\n- **Inherited settlements**: {settlements}\n"
        f"{links}\n",
        encoding="utf-8",
    )
    return root


class CheckReportCLI(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = write_bundle(Path(temporary.name) / "report")
        self.behavior = self.root / "correctness"
        self.structure = self.root / "maintainability"
        self.index = self.root / "README.md"
        self.pair = (self.behavior, "--paired", self.structure)

    def replace(self, path, before, after):
        source = path.read_text(encoding="utf-8")
        self.assertIn(before, source)
        path.write_text(source.replace(before, after), encoding="utf-8")

    def cli(self, *args, error=None):
        result = subprocess.run(
            [sys.executable, "-B", SCRIPTS / "check_report.py", *args],
            capture_output=True, text=True, cwd=self.root.parent,
        )
        self.assertEqual(result.returncode, 0 if error is None else 1, result.stderr or result.stdout)
        if error is not None:
            self.assertIn(error, result.stderr)
            return result.stderr
        self.assertIn("OK:", result.stdout)
        return result.stdout

    def test_joint_gate_and_verbatim_prose(self):
        output = self.cli(self.root)
        self.assertIn("3 findings | Complete within reviewed scope | Detection: Block", output)
        source = check_report.load_report(self.root)
        self.assertEqual((source["goal"], source["settlements"]), (GOAL, SETTLEMENTS))
        self.assertEqual(source["findings"], {"B1": "high", "B2": "low", "F1": "Major"})
        self.replace(self.index, f"**Goal:** {GOAL}", "Goal:***")
        self.assertEqual(check_report.load_report(self.root)["goal"], "***")

    def test_delta_aliases_always_require_parent(self):
        self.replace(self.behavior / "README.md", "uncommitted changes", "Repair Delta of bb-20261228-abcd")
        self.replace(
            self.structure / "README.md", "`uncommitted changes`",
            "`Post-fix Delta of tb-20261228-abcd`\n- Parent report: tb-20261228-abcd\n- Inherited settlements: None",
        )
        self.cli(self.root, error="requires a parent review")
        self.replace(self.index, "Parent review: None", "Parent review: cd-20261228-abcd")
        self.cli(self.root)
        self.cli(*self.pair)
        for path in (self.behavior, self.structure, self.root):
            self.assertEqual(check_report.load_report(path)["mode"], "repair delta")
        self.replace(self.structure / "README.md", "Post-fix Delta", "Repair Delta")
        self.replace(self.structure / "README.md", "Parent report: tb-20261228-abcd", "Parent report: None")
        self.cli(self.structure, error="Parent report")

    def test_single_lens_delta_cannot_lose_parent_requirement(self):
        single = write_bundle(self.root.parent / "single", joint=False)
        before = "uncommitted changes"
        for mode in ("Repair Delta", "repair delta of bb-20261228-abcd", "REPAIR DELTA"):
            with self.subTest(mode=mode):
                self.replace(single / "correctness/README.md", before, mode)
                self.cli(single, error="requires a parent review")
                before = mode

    def test_parent_identity_accepts_a_historical_pair_but_no_arbitrary_path(self):
        pair = "bb-20261228-abcd+tb-20261229-efgh"
        self.replace(self.index, "Parent review: None", f"Parent review: {pair}")
        self.cli(self.root)
        self.replace(self.index, pair, "../other-review")
        self.cli(self.root, error="Parent review must be")
        self.replace(self.index, "../other-review", REVIEW_ID)
        self.cli(self.root, error="its own parent")

    def test_legacy_head_uses_recorded_commit_only_in_local_scopes(self):
        behavior, structure = self.behavior / "README.md", self.structure / "README.md"
        self.replace(structure, f"Baseline: `{HEAD}`", "Baseline: `HEAD`")
        self.replace(structure, "uncommitted changes", "Working Tree")
        self.assertEqual(self.cli(*self.pair), self.cli(self.structure, "--paired", self.behavior))
        self.assertEqual(check_report.load_report(self.structure)["baseline"], HEAD)
        self.cli(self.root, error="disagree on baseline")
        self.replace(behavior, "current working tree plus untracked non-ignored files", "Staged index")
        self.replace(structure, "Working Tree", "STAGED DIFF")
        self.cli(*self.pair)
        self.replace(behavior, "uncommitted changes", "branch changes")
        self.replace(structure, "STAGED DIFF", "branch diff")
        self.cli(*self.pair, error="disagree on baseline")
        self.replace(structure, "branch diff", "working tree")
        self.replace(behavior, "branch changes", "uncommitted changes")
        self.replace(behavior, "Staged index", "current working tree")
        for readme in (behavior, structure):
            self.replace(readme, HEAD, HEAD[:12])
        self.cli(*self.pair, error="disagree on baseline")

    def test_inventories_match_across_split_ledgers_and_keep_literal_paths(self):
        files = self.structure / "files"
        files.mkdir()
        part = files / "routes.md"
        (self.structure / "files.md").rename(part)
        self.replace(self.structure / "README.md", "(files.md)", "(files/routes.md)")
        self.replace(part, "src/doc.ts", "./src/[org]/a*.ts")
        self.replace(self.behavior / "evidence.md", "src/doc.ts", "src/[org]/a*.ts")
        self.cli(self.root)
        self.cli(*self.pair)
        self.replace(part, "a*.ts", "a.ts")
        for args in ((self.root,), self.pair):
            error = self.cli(*args, error="disagree on changed files")
            self.assertIn("src/[org]/a*.ts", error)
            self.assertIn("src/[org]/a.ts", error)
        self.cli(self.structure)
        self.cli(self.behavior)

    def test_inventory_links_use_the_file_identity_even_when_labels_match(self):
        files = self.structure / "files.md"
        self.replace(files, "`src/doc.ts`", "[doc.ts](./src/doc.ts)")
        self.replace(self.behavior / "evidence.md", "`src/doc.ts`", "[doc.ts](/repo/src/doc.ts#L1)")
        self.cli(*self.pair)
        self.replace(files, "./src/doc.ts", "./other/doc.ts")
        self.cli(self.root, error="other/doc.ts")

    def test_all_legacy_graph_tables_are_validated_across_subheadings(self):
        evidence = self.behavior / "evidence.md"
        table = evidence.read_text(encoding="utf-8").split("## Behavior Graph Deltas\n\n")[1].split("\n\n")[0]
        self.replace(evidence, table, "### First\n\n" + table)
        self.cli(self.behavior)
        second = table.replace("`G1`", '<a id="g2"></a>G2').replace("Finding B1", "Finding B2")
        notes = "\n\n### Notes\n\n| ID | Input | Output |\n| --- | --- | --- |\n| 2 | A | B |"
        self.replace(evidence, table, table + notes + "\n\n### Second\n\n" + second)
        self.cli(*self.pair)
        self.replace(evidence, "Finding B2", "Finding B999")
        for args in ((self.behavior,), self.pair):
            self.cli(*args, error="G2 references B999")

    def test_only_explicit_ids_and_ambiguous_name_lookups_conflict(self):
        coverage, evidence = self.behavior / "coverage.md", self.behavior / "evidence.md"
        self.replace(coverage, "area-B2", "area-B1")
        self.cli(self.behavior)
        self.cli(*self.pair)
        self.replace(evidence, "Finding B1", "账本 · area-B1 · Finding B1")
        self.cli(self.behavior)
        first = next(line for line in coverage.read_text(encoding="utf-8").splitlines() if "Finding B1" in line)
        self.replace(coverage, first, first + "\n" + first.replace("select -> undo", "retry"))
        self.cli(self.behavior, error="ambiguous coverage reference")
        self.replace(evidence, "账本 · area-B1 · Finding B1", "B1")
        self.cli(self.behavior)
        self.replace(coverage, "area-B1", "L1 area")
        self.cli(self.behavior, error="duplicate coverage reference L1")

    def test_legacy_graph_row_ranges_require_real_coverage_ids(self):
        coverage, evidence = self.behavior / "coverage.md", self.behavior / "evidence.md"
        self.replace(coverage, "area-B1", "R1 Original")
        self.replace(coverage, "area-B2", "R2 Retry")
        self.replace(evidence, "Finding B1", "Rows 1-2")
        self.cli(*self.pair)
        self.replace(evidence, "Rows 1-2", "Rows 1-3")
        self.cli(*self.pair, error="Rows 1-3")

    def test_evidence_symlinks_are_rejected_before_following_them(self):
        for path in (self.behavior / "findings/B1.md", self.behavior / "findings", self.structure, self.root):
            with self.subTest(path=path):
                target = self.root.parent / "external"
                path.rename(target)
                path.symlink_to(target, target_is_directory=target.is_dir())
                self.cli(self.root, error=str(path))
                with self.assertRaisesRegex(ValueError, "Symbolic links"):
                    check_report.evidence_digest(self.root)
                path.unlink()
                target.rename(path)

    def test_pin_covers_the_validated_bytes_even_if_a_card_changes_before_hashing(self):
        expected = check_report.evidence_digest(self.root)
        inspect = check_report.check_correctness.inspect_report

        def change_after_inspection(*args, **kwargs):
            result = inspect(*args, **kwargs)
            self.replace(self.behavior / "findings/B1.md", "Revoking", "Retaining")
            return result

        with patch.object(check_report.check_correctness, "inspect_report", change_after_inspection):
            source, digest = check_report.load_pinned_report(self.root)
        self.assertEqual(digest, expected)
        current_source, current_digest = check_report.load_pinned_report(self.root)
        self.assertEqual(current_source, source)
        self.assertNotEqual(current_digest, digest)


if __name__ == "__main__":
    unittest.main()
