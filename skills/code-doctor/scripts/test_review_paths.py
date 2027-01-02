"""Exercise access boundaries through the installed scripts in disposable Git repositories."""

import json
import os
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_review_snapshot import GitTestCase  # noqa: E402


class ReviewPathsTest(GitTestCase):
    def setUp(self):
        super().setUp()
        self.write("src/[id]/page.ts", "route\n")
        self.write("src/i/page.ts", "before\n")
        self.write("private/key.py", "initial\n")
        self.write(".gitignore", "*.ignored\n")
        self.git("add", "-A")
        self.git("commit", "-m", "baseline")

    def write(self, name, data):
        path = self.repo / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(data, encoding="utf-8")

    def cli(self, command, *args, expected=0):
        script = "review_snapshot.py"
        if command == "audit":
            script = "reinvention_audit.py"
            args = (".", "--format", "json", *args)
        else:
            args = (command, *args)
        result = self.script(script, *args, expected=expected)
        if expected:
            self.assertIn("--exclude", result.stderr)
            self.assertFalse(result.stdout)
            return
        return result.stdout.strip() if command == "tree" else json.loads(result.stdout)

    def test_status_and_snapshots_do_not_read_excluded_blobs(self):
        self.write(".gitattributes", "private/*.py filter=observe\n")
        self.git("config", "filter.observe.clean", "tee -a .git/reads")
        self.write("private/key.py", "staged\n")
        self.write("src/i/page.ts", "staged\n")
        self.git("add", "-A")
        self.write("private/key.py", "edited\n")
        self.write("src/i/page.ts", "edited\n")
        # Positive control: an unrestricted status actually invokes the observer.
        marker = self.repo / ".git" / "reads"
        marker.unlink()
        self.git("--no-optional-locks", "status", "--porcelain=v1")
        self.assertIn("edited", marker.read_text())
        marker.unlink()

        self.env["GIT_LITERAL_PATHSPECS"] = "1"
        expected = [{"path": "src/i/page.ts", "status": "MM"}]
        state = self.cli("index-hazard", "--exclude", "private")
        self.assertEqual(state["hazard_files"], expected)
        inspected = self.cli("inspect", "--exclude", "./private")
        self.assertEqual(inspected["index_state"], state)
        self.assertNotIn("private/key.py", json.dumps(inspected))
        self.cli("tree", "--exclude", "private")
        self.assertFalse(marker.exists())

    def test_equivalent_paths_protect_untracked_contents_and_scanner(self):
        self.write("private/new.py", "# duplicate outside scope\n")
        self.write("private-neighbor.py", "# duplicate inside scope\n")
        self.write("tmp/reviews/report.py", "# duplicate review artifact\n")
        args = ("--exclude", "z", "--exclude", "./private/", "--exclude", "src/../private", "--exclude", "private/new.py")
        snapshot = self.cli("inspect", *args)
        self.assertEqual(snapshot["excluded_prefixes"], ["private", "tmp/reviews", "z"])
        self.assertEqual(snapshot["untracked_files"], ["private-neighbor.py"])
        staged = self.cli("inspect", "--mode", "staged", "--exclude", "src/../private")
        self.assertEqual(staged["out_of_index_untracked_files"], ["private-neighbor.py"])
        audit = self.cli("audit", "--exclude", "src/../private")
        self.assertEqual([s["path"] for s in audit["reinvention_signals"]], ["private-neighbor.py"])

    def test_worktree_diff_does_not_refresh_the_real_index(self):
        # A matching blob with stale stat data can trigger a repository-wide refresh after diff.
        self.git("config", "diff.autoRefreshIndex", "true")
        self.write(".gitattributes", "private/*.py filter=observe\n")
        self.git("config", "filter.observe.clean", "tee -a .git/reads")
        self.write("private/key.py", "changed\n")
        os.utime(self.repo / "src/i/page.ts", (1000000, 1000000))
        index = self.repo / ".git/index"
        saved = index.read_bytes()
        for args in ((), ("--mode", "branch", "--base", "HEAD")):
            with self.subTest(args=args):
                result = self.cli("inspect", *args, "--exclude", "private")
                self.assertEqual([f["path"] for f in result["changed_files"]], [".gitattributes"])
                self.assertFalse((self.repo / ".git/reads").exists())
                self.assertTrue(index.read_bytes() == saved, "diff refreshed the live index")

    def test_staged_blob_lookup_cannot_reinterpret_a_filename_as_a_stage(self):
        self.write("0:private/key.py", "first\nsecond\n")
        self.git("add", "0:private/key.py")
        staged = self.cli("inspect", "--mode", "staged", "--exclude", "private")
        self.assertEqual(staged["changed_files"], [
            {"path": "0:private/key.py", "status": "added", "baseline_lines": 0, "current_lines": 2},
        ])

    def test_rejects_ambiguous_or_outside_exclusions(self):
        for path in ("", ".", "src/..", "src/../../private", "/private", "C:/../private", "src\\private", "./ private"):
            with self.subTest(path=path):
                self.cli("inspect", "--exclude", path, expected=2)
        for command in ("audit", "tree", "index-hazard"):
            self.cli(command, "--exclude", "../private", expected=2)

    def test_literal_route_and_scoped_tree_drive_both_comparisons(self):
        args = ("--exclude", "private", "--exclude", "src/[id]/page.ts")
        self.write("tracked.ignored", "staged\n")
        self.git("add", "-f", "tracked.ignored")
        self.write("tracked.ignored", "tracked current\n")
        self.write("untracked.ignored", "ignored\n")
        self.write("new.py", "untracked\n")
        before = self.cli("tree", *args)
        self.assertEqual(self.git("show", before + ":tracked.ignored"), "tracked current")
        self.assertEqual(self.git("ls-tree", "-r", "--name-only", before).splitlines(),
                         [".gitignore", "new.py", "src/i/page.ts", "tracked.ignored"])
        self.write("private/key.py", "outside\n")
        self.write("src/[id]/page.ts", "excluded\n")
        self.git("add", "private", "src")
        self.assertEqual(self.cli("tree", *args), before)
        self.write("src/i/page.ts", "after\n")
        index = self.repo / ".git" / "index"
        saved = index.read_bytes()
        result = self.cli("inspect", "--mode", "verify", "--base", "HEAD", "--pre-snapshot", before, *args)
        current = result["current_snapshot"]
        self.assertNotEqual(current, before)
        self.assertEqual([item["path"] for item in result["cumulative"]["changed_files"]],
                         ["new.py", "src/i/page.ts", "tracked.ignored"])
        self.assertEqual([item["path"] for item in result["repair"]["changed_files"]], ["src/i/page.ts"])
        self.assertEqual(index.read_bytes(), saved)

    def test_filtering_the_index_preserves_in_scope_worktree_flags(self):
        before = self.cli("tree", "--exclude", "private")
        self.git("update-index", "--skip-worktree", "src/i/page.ts")
        self.git("update-index", "--assume-unchanged", "src/[id]/page.ts")
        (self.repo / "src/i/page.ts").unlink()
        self.write("src/[id]/page.ts", "local override\n")
        self.assertEqual(self.cli("tree", "--exclude", "private"), before)

    def test_excluded_conflict_cannot_block_capture(self):
        before = self.cli("tree", "--exclude", "private")
        old = self.git("rev-parse", "HEAD:private/key.py")
        second = self.git("rev-parse", "HEAD:src/i/page.ts")
        third = self.git("rev-parse", "HEAD:src/[id]/page.ts")
        self.git("update-index", "--index-info", input=(
            f"0 {'0' * len(old)}\tprivate/key.py\n"
            f"100644 {old} 1\tprivate/key.py\n"
            f"100644 {second} 2\tprivate/key.py\n"
            f"100644 {third} 3\tprivate/key.py\n"
        ))
        self.assertEqual(self.git("status", "--porcelain=v1"), "UU private/key.py")
        self.assertEqual(self.cli("tree", "--exclude", "private"), before)
        self.assertEqual(self.git("status", "--porcelain=v1"), "UU private/key.py")


if __name__ == "__main__":
    unittest.main()
