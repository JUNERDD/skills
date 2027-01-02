"""Regression tests for review_snapshot.py. Run with `python3 -B -m unittest` from this folder."""

import hashlib
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent


class GitTestCase(unittest.TestCase):
    """Keep every Git invocation, including the CLI under test, in the disposable checkout."""

    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.repo = Path(directory.name).resolve()
        self.env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
        self.env.update(GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1")
        self.git("init", "-b", "main")
        self.git("config", "user.name", "Test User")
        self.git("config", "user.email", "test@example.com")

    def git(self, *args, **options):
        return subprocess.run(["git", *args], cwd=self.repo, capture_output=True, env=self.env,
                              check=True, text=True, **options).stdout.strip()

    def script(self, name, *args, data=None, expected=0):
        process = subprocess.run([sys.executable, "-B", SCRIPTS / name, *args],
                                 cwd=self.repo, env=self.env, capture_output=True, text=True,
                                 input=json.dumps(data) if data is not None else None)
        self.assertEqual(process.returncode, expected, process.stderr or process.stdout)
        return process


class ReviewSnapshotTest(GitTestCase):
    def setUp(self):
        super().setUp()
        (self.repo / "src").mkdir()
        (self.repo / "src" / "a.ts").write_text("export const a = 1;\nexport const b = 2;\n", encoding="utf-8")
        (self.repo / "src" / "remove.ts").write_text("export const oldVal = true;\n", encoding="utf-8")
        self.git("add", "-A")
        self.git("commit", "-m", "initial")

    def run_cli(self, *argv):
        return self.script("review_snapshot.py", *argv).stdout

    def test_uncommitted_includes_staged_unstaged_and_untracked_while_excluding_reviews(self):
        # Create feature branch with 1 commit ahead of main.
        self.git("checkout", "-b", "feat/test")
        (self.repo / "src" / "committed.ts").write_text("export const c = 3;\n", encoding="utf-8")
        self.git("add", "src/committed.ts")
        self.git("commit", "-m", "feat commit")

        # Stage an edit to src/a.ts, then make a further unstaged edit (`MM`), plus an untracked file and a review artifact.
        (self.repo / "src" / "a.ts").write_text("export const a = 10;\nexport const b = 2;\n", encoding="utf-8")
        self.git("add", "src/a.ts")
        (self.repo / "src" / "a.ts").write_text(
            "export const a = 10;\nexport const b = 20;\nexport const d = 40;\n", encoding="utf-8"
        )
        (self.repo / "src" / "new.ts").write_text("export const fresh = 1;\n", encoding="utf-8")
        (self.repo / "tmp" / "reviews" / "2026-12-29-bugbot-report-12345678").mkdir(parents=True)
        (self.repo / "tmp" / "reviews" / "2026-12-29-bugbot-report-12345678" / "README.md").write_text(
            "# report\n", encoding="utf-8"
        )

        # Uncommitted mode must see BOTH staged+unstaged changes on src/a.ts (3 current lines) and src/new.ts, excluding tmp/reviews.
        out = self.run_cli("inspect", "--repo", str(self.repo), "--mode", "uncommitted", "--base", "main")
        data = json.loads(out)
        self.assertTrue(data["input_fingerprint"].startswith("sha256-"))
        self.assertEqual(data["changed_files_count"], 2)
        by_path = {item["path"]: item for item in data["changed_files"]}
        self.assertEqual(by_path["src/a.ts"]["baseline_lines"], 2)
        self.assertEqual(by_path["src/a.ts"]["current_lines"], 3)
        self.assertEqual(by_path["src/new.ts"]["status"], "untracked")
        self.assertEqual(by_path["src/new.ts"]["current_lines"], 1)
        self.assertEqual(data["unreviewed_commits_ahead_of_base"]["count"], 1)
        self.assertTrue(data["index_state"]["has_hazard"])
        self.assertEqual(data["index_state"]["hazard_files"], [{"status": "MM", "path": "src/a.ts"}])

        # Staged mode sees only the staged version of src/a.ts (2 lines) and 0 untracked files.
        staged_out = self.run_cli("inspect", "--repo", str(self.repo), "--mode", "staged", "--base", "main")
        staged_data = json.loads(staged_out)
        self.assertEqual(staged_data["changed_files_count"], 1)
        self.assertEqual(staged_data["changed_files"][0]["current_lines"], 2)

        # Staged fingerprint with 0 untracked files matches raw `git diff --cached --binary` SHA-256 directly.
        raw_cached = subprocess.run(
            ["git", "-C", str(self.repo), "diff", "--binary", "--no-ext-diff", "--no-textconv", "--cached", "HEAD"],
            check=True,
            env=self.env,
            capture_output=True,
        ).stdout
        self.assertEqual(staged_data["input_fingerprint"], "sha256-" + hashlib.sha256(raw_cached).hexdigest())

    def test_snapshot_tree_and_repair_delta_preserve_real_git_index(self):
        # Stage a new file, then delete it in working tree during subtractive repair (`AD` hazard).
        (self.repo / "src" / "speculative.ts").write_text("export const spec = 1;\n", encoding="utf-8")
        self.git("add", "src/speculative.ts")
        index_path = self.repo / ".git" / "index"
        before_index_bytes = index_path.read_bytes()

        pre_tree = self.run_cli("tree", "--repo", str(self.repo)).strip()
        self.assertEqual(len(pre_tree), 40)
        self.assertEqual(index_path.read_bytes(), before_index_bytes)

        # Subtractive repair deletes speculative.ts in working tree without touching index.
        (self.repo / "src" / "speculative.ts").unlink()
        delta = json.loads(
            self.run_cli("inspect", "--repo", str(self.repo), "--mode", "repair-delta", "--pre-snapshot", pre_tree)
        )
        self.assertEqual(index_path.read_bytes(), before_index_bytes)
        self.assertEqual(delta["changed_files_count"], 1)
        self.assertEqual(delta["changed_files"][0]["path"], "src/speculative.ts")
        self.assertEqual(delta["changed_files"][0]["status"], "deleted")

        hazard = json.loads(self.run_cli("index-hazard", "--repo", str(self.repo)))
        self.assertTrue(hazard["has_hazard"])
        self.assertEqual(hazard["hazard_files"], [{"status": "AD", "path": "src/speculative.ts"}])


if __name__ == "__main__":
    unittest.main()
