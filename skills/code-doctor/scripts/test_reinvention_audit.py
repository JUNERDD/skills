"""Regression tests for reinvention_audit.py. Run with `python3 -B -m unittest` from this folder."""

import shutil
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import reinvention_audit  # noqa: E402

# Twelve distinct statements keep each body above the near-clone minimum.
CLONE_BODY = "\n".join(
    "    total_{0} = items[{0}] * weights[{0}] + offsets[{0}]".format(i) for i in range(14)
)
OTHER_BODY = "\n".join(
    "    acc_{0} = rows[{0}] - bias[{0}] / scale[{0}]".format(i) for i in range(14)
)


class ReinventionAuditFocusTest(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp())
        files = {
            # Reviewed file that clones an unchanged incumbent.
            "src/new_pricing.py": "def compute_weighted_total(items, weights, offsets):\n" + CLONE_BODY + "\n",
            "lib/pricing.py": "def compute_weighted_total(items, weights, offsets):\n" + CLONE_BODY + "\n",
            # Unrelated duplication elsewhere in the repository.
            "legacy/a.py": "def normalize_rows(rows, bias, scale):\n" + OTHER_BODY + "\n",
            "legacy/b.py": "def normalize_rows(rows, bias, scale):\n" + OTHER_BODY + "\n",
        }
        for rel_path, text in files.items():
            path = self.root / rel_path
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8")

    def tearDown(self):
        shutil.rmtree(self.root)

    def run_collect(self, *extra):
        args = reinvention_audit.parse_args([str(self.root), *extra])
        return reinvention_audit.collect(self.root.resolve(), args)

    def near_pairs(self, report):
        return {frozenset((p["path_a"], p["path_b"])) for p in report["near_duplicate_files"]}

    def symbol_names(self, report):
        return {s["name"] for s in report["duplicate_symbols"]}

    def test_without_focus_reports_all_duplication(self):
        report = self.run_collect()
        self.assertIn(frozenset(("src/new_pricing.py", "lib/pricing.py")), self.near_pairs(report))
        self.assertIn(frozenset(("legacy/a.py", "legacy/b.py")), self.near_pairs(report))
        self.assertEqual(self.symbol_names(report), {"compute_weighted_total", "normalize_rows"})
        self.assertEqual(report["focus_paths"], [])

    def test_focus_keeps_only_duplicates_touching_focused_files(self):
        report = self.run_collect("--focus", "src/new_pricing.py")
        self.assertEqual(self.near_pairs(report), {frozenset(("src/new_pricing.py", "lib/pricing.py"))})
        self.assertEqual(self.symbol_names(report), {"compute_weighted_total"})
        for group in report["exact_duplicate_files"]:
            self.assertIn("src/new_pricing.py", group["paths"])
        self.assertEqual(report["focus_paths"], ["src/new_pricing.py"])
        self.assertEqual(report["focus_not_scanned"], [])

    def test_focus_accepts_dot_prefixed_and_absolute_paths(self):
        absolute = str((self.root / "src/new_pricing.py").resolve())
        for raw in ("./src/new_pricing.py", absolute):
            report = self.run_collect("--focus", raw)
            self.assertEqual(report["focus_paths"], ["src/new_pricing.py"], raw)

    def test_unscanned_focus_path_is_reported_as_gap(self):
        report = self.run_collect("--focus", "src/deleted.py")
        self.assertEqual(report["focus_not_scanned"], ["src/deleted.py"])
        self.assertEqual(self.near_pairs(report), set())
        markdown = reinvention_audit.render_markdown(report)
        self.assertIn("Focus paths not scanned: `src/deleted.py`", markdown)


if __name__ == "__main__":
    unittest.main()
