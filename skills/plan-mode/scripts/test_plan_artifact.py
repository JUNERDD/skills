"""Unit and workflow tests for plan_artifact.py.

Run with:
    python3 -B -m unittest discover -s skills/plan-mode/scripts -p 'test_*.py' -v
"""

from __future__ import annotations

import io
import json
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import plan_artifact  # noqa: E402


def run_cli(*argv: str) -> tuple[int, str, str]:
    stdout_buf = io.StringIO()
    stderr_buf = io.StringIO()
    parser = plan_artifact.build_parser()
    with redirect_stdout(stdout_buf), redirect_stderr(stderr_buf):
        try:
            args = parser.parse_args(list(argv))
            code = args.func(args)
        except SystemExit as exc:
            code = exc.code if isinstance(exc.code, int) else 1
    return code, stdout_buf.getvalue(), stderr_buf.getvalue()


def fill_directory_plan(plan_file: Path, extra_artifact_links: list[str] | None = None) -> None:
    artifact_lines = ["- [plan.md](./plan.md) - Entrypoint plan, todos, and approval state"]
    if extra_artifact_links:
        artifact_lines.extend(extra_artifact_links)
    artifacts_md = "\n".join(artifact_lines)
    plan_file.write_text(
        f"""# Auth Migration Plan

Status: Ready to build
Created: 2026-12-01
Approval: Approved by user

## Summary

Migrate token signing to rotating keys with zero downtime.

## Plan Artifacts

{artifacts_md}

## Clarifying Questions

- [x] Should legacy tokens remain valid during rollout? -> Yes, for 24 hours.

## File And Code References

- `src/auth/keys.ts` - Key rotation loader and verifier.

## Plan Todos

- [x] Inspect `src/auth/keys.ts` for current signing flow.
- [ ] Add dual-key verification window in `src/auth/keys.ts`.

## Grill-Me Outcome

- Transcript: Not run
- Outcome: Not run
- Summary: Skipped because rollout window was already settled.

## Build From Plan

- Ready to build: Yes
- Selected todos: All approved todos
- Execution notes: Keep existing signing format backwards compatible.

## Validation

- Run `npm test -- auth`.

## Risks

- Clock skew across workers could shorten the grace window.

## Approval

- Status: Approved - all todos authorized
""",
        encoding="utf-8",
    )


class PlanArtifactTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.workspace = Path(self._tmp.name)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_default_init_creates_directory_without_boilerplate(self) -> None:
        code, out, err = run_cli(
            "init",
            "--workspace",
            str(self.workspace),
            "--title",
            "Auth Migration",
            "--date",
            "2026-12-01",
        )
        self.assertEqual(code, 0, err)
        plan_file = Path(out.strip())
        expected_dir = (self.workspace / "docs" / "plans" / "2026-12-01-auth-migration").resolve()
        self.assertEqual(plan_file, expected_dir / "plan.md")
        self.assertTrue(plan_file.is_file())
        self.assertEqual([p.name for p in expected_dir.iterdir()], ["plan.md"])

        # Collision increments directory suffix when neither --force nor --reuse-existing is set.
        code2, out2, err2 = run_cli(
            "init",
            "--workspace",
            str(self.workspace),
            "--title",
            "Auth Migration",
            "--date",
            "2026-12-01",
        )
        self.assertEqual(code2, 0, err2)
        self.assertEqual(
            Path(out2.strip()),
            (self.workspace / "docs" / "plans" / "2026-12-01-auth-migration-2" / "plan.md").resolve(),
        )

        # --reuse-existing keeps original plan untouched.
        plan_file.write_text("# Custom Marker\n", encoding="utf-8")
        code3, out3, err3 = run_cli(
            "init",
            "--workspace",
            str(self.workspace),
            "--title",
            "Auth Migration",
            "--date",
            "2026-12-01",
            "--reuse-existing",
        )
        self.assertEqual(code3, 0, err3)
        self.assertEqual(Path(out3.strip()), plan_file)
        self.assertEqual(plan_file.read_text(encoding="utf-8"), "# Custom Marker\n")

        # --force overwrites existing plan.md.
        code4, out4, err4 = run_cli(
            "init",
            "--workspace",
            str(self.workspace),
            "--title",
            "Auth Migration",
            "--date",
            "2026-12-01",
            "--force",
        )
        self.assertEqual(code4, 0, err4)
        self.assertEqual(Path(out4.strip()), plan_file)
        self.assertIn("## Plan Artifacts", plan_file.read_text(encoding="utf-8"))

    def test_init_path_modes_directory_plan_md_and_legacy_single_file(self) -> None:
        # Explicit directory path
        code, out, err = run_cli(
            "init",
            "--workspace",
            str(self.workspace),
            "--title",
            "Dir Mode",
            "--path",
            "custom/plans/dir-mode",
        )
        self.assertEqual(code, 0, err)
        self.assertEqual(
            Path(out.strip()),
            (self.workspace / "custom" / "plans" / "dir-mode" / "plan.md").resolve(),
        )

        # Explicit .../plan.md path -> directory mode
        out_json = self.workspace / "init-plan-md.json"
        code2, _, err2 = run_cli(
            "init",
            "--workspace",
            str(self.workspace),
            "--title",
            "Explicit Plan MD",
            "--path",
            "custom/plans/explicit-dir/plan.md",
            "--output",
            str(out_json),
        )
        self.assertEqual(code2, 0, err2)
        data = json.loads(out_json.read_text(encoding="utf-8"))
        self.assertEqual(data["mode"], "directory")
        self.assertEqual(
            Path(data["plan_dir"]),
            (self.workspace / "custom" / "plans" / "explicit-dir").resolve(),
        )

        # Explicit legacy non-plan.md file -> single-file mode
        legacy_json = self.workspace / "init-legacy.json"
        code3, _, err3 = run_cli(
            "init",
            "--workspace",
            str(self.workspace),
            "--title",
            "Legacy Single",
            "--path",
            "docs/plans/legacy-single.md",
            "--output",
            str(legacy_json),
        )
        self.assertEqual(code3, 0, err3)
        legacy_data = json.loads(legacy_json.read_text(encoding="utf-8"))
        self.assertEqual(legacy_data["mode"], "single-file")
        self.assertIsNone(legacy_data["plan_dir"])
        legacy_file = Path(legacy_data["plan_file"])
        self.assertNotIn("## Plan Artifacts", legacy_file.read_text(encoding="utf-8"))

        # add must reject legacy single-file mode
        add_code, _, add_err = run_cli("add", str(legacy_file), "--kind", "research")
        self.assertEqual(add_code, 1)
        self.assertIn("legacy single-file", add_err)

    def test_add_companions_and_idempotent_indexing(self) -> None:
        code, out, err = run_cli(
            "init",
            "--workspace",
            str(self.workspace),
            "--title",
            "Modular Plan",
            "--date",
            "2026-12-01",
        )
        self.assertEqual(code, 0, err)
        plan_file = Path(out.strip())
        plan_dir = plan_file.parent

        for kind in ("research", "design", "decisions"):
            c, a_out, a_err = run_cli("add", str(plan_dir), "--kind", kind)
            self.assertEqual(c, 0, a_err)
            self.assertEqual(Path(a_out.strip()), plan_dir / f"{kind}.md")

        # Task requires --slug
        missing_slug_code, _, missing_slug_err = run_cli("add", str(plan_dir), "--kind", "task")
        self.assertEqual(missing_slug_code, 2)
        self.assertIn("--slug", missing_slug_err)

        c_task, t_out, t_err = run_cli(
            "add",
            str(plan_dir),
            "--kind",
            "task",
            "--slug",
            "Shard A",
            "--title",
            "Backend API",
            "--summary",
            "Implement backend endpoints",
        )
        self.assertEqual(c_task, 0, t_err)
        task_path = Path(t_out.strip())
        self.assertEqual(task_path, plan_dir / "tasks" / "shard-a.md")

        # Re-adding with --reuse-existing keeps indexing idempotent
        c_reuse, _, r_err = run_cli(
            "add",
            str(plan_dir),
            "--kind",
            "task",
            "--slug",
            "shard-a",
            "--reuse-existing",
        )
        self.assertEqual(c_reuse, 0, r_err)

        plan_text = plan_file.read_text(encoding="utf-8")
        self.assertEqual(plan_text.count("(./tasks/shard-a.md)"), 1)
        self.assertIn("[research.md](./research.md)", plan_text)
        self.assertIn("[design.md](./design.md)", plan_text)
        self.assertIn("[decisions.md](./decisions.md)", plan_text)

    def test_add_grill_outcome_archives_external_file_and_updates_plan(self) -> None:
        _, out, _ = run_cli(
            "init",
            "--workspace",
            str(self.workspace),
            "--title",
            "Grilled Plan",
            "--date",
            "2026-12-01",
        )
        plan_file = Path(out.strip())
        plan_dir = plan_file.parent

        ext_dir = self.workspace / "tmp" / "grill-me"
        ext_dir.mkdir(parents=True)
        ext_outcome = ext_dir / "outcome-20261201-01.md"
        ext_outcome.write_text(
            "# Grill Me Outcome\n\n- Confirmed questions: 1\n\nNote: user said no TODO items in prod.\n",
            encoding="utf-8",
        )
        ext_transcript = ext_dir / "session-20261201-01.md"
        ext_transcript.write_text("# Grill Me Session\n\nStatus: finalized\n", encoding="utf-8")

        out_json = self.workspace / "grill-add.json"
        code, _, err = run_cli(
            "add",
            str(plan_dir),
            "--kind",
            "grill-outcome",
            "--from",
            str(ext_outcome),
            "--transcript",
            str(ext_transcript),
            "--summary",
            "Confirmed zero-downtime rollout constraints.",
            "--output",
            str(out_json),
        )
        self.assertEqual(code, 0, err)
        archived = plan_dir / "grill-me" / "outcome-20261201-01.md"
        self.assertTrue(archived.is_file())
        data = json.loads(out_json.read_text(encoding="utf-8"))
        self.assertEqual(Path(data["artifact_path"]), archived.resolve())

        plan_text = plan_file.read_text(encoding="utf-8")
        self.assertIn("[grill-me/outcome-20261201-01.md](./grill-me/outcome-20261201-01.md)", plan_text)
        self.assertIn("Confirmed zero-downtime rollout constraints.", plan_text)

    def test_status_aggregates_main_and_task_todos_and_flags_unindexed(self) -> None:
        _, out, _ = run_cli(
            "init",
            "--workspace",
            str(self.workspace),
            "--title",
            "Status Plan",
            "--date",
            "2026-12-01",
        )
        plan_file = Path(out.strip())
        plan_dir = plan_file.parent
        fill_directory_plan(
            plan_file,
            extra_artifact_links=["- [tasks/api.md](./tasks/api.md) - API shard"],
        )

        tasks_dir = plan_dir / "tasks"
        tasks_dir.mkdir(parents=True)
        (tasks_dir / "api.md").write_text(
            """# Task Shard: API

## Objective And Scope

Update auth routes.

## Target Files And Contracts

- `src/routes/auth.ts`

## Task Todos

- [x] Add key lookup helper.
- [x] Wire dual-key validation.
- [ ] Add unit tests.

## Verification

- Run `npm test`.
""",
            encoding="utf-8",
        )
        (plan_dir / "orphan.md").write_text("# Stray Note\n", encoding="utf-8")

        status_json = self.workspace / "status.json"
        code, stdout_text, err = run_cli("status", str(plan_dir), "--output", str(status_json))
        self.assertEqual(code, 0, err)
        self.assertIn("Success!", stdout_text)
        payload = json.loads(status_json.read_text(encoding="utf-8"))
        self.assertEqual(payload["mode"], "directory")
        self.assertEqual(payload["todos"]["main"], {"total": 2, "completed": 1, "pending": 1})
        self.assertEqual(payload["todos"]["tasks"]["total"], 3)
        self.assertEqual(payload["todos"]["tasks"]["completed"], 2)
        self.assertEqual(payload["todos"]["total"], {"total": 5, "completed": 3, "pending": 2})
        self.assertEqual(payload["unindexed_files"], ["orphan.md"])

        # Human output path also works cleanly
        code_human, human_out, err_human = run_cli("status", str(plan_dir))
        self.assertEqual(code_human, 0, err_human)
        self.assertIn("Todos: 3/5 completed", human_out)
        self.assertIn("Unindexed files: orphan.md", human_out)

    def test_check_passes_minimal_directory_and_ignores_code_placeholders(self) -> None:
        _, out, _ = run_cli(
            "init",
            "--workspace",
            str(self.workspace),
            "--title",
            "Minimal Check",
            "--date",
            "2026-12-01",
        )
        plan_file = Path(out.strip())
        plan_dir = plan_file.parent

        # Fresh draft fails because TBD placeholders remain
        fail_code, _, fail_err = run_cli("check", str(plan_dir))
        self.assertEqual(fail_code, 1)
        self.assertIn("plan.md:", fail_err)
        self.assertIn("placeholder remains: TBD", fail_err)

        fill_directory_plan(plan_file)
        # Append code snippets containing TODO and example links that must NOT trigger false positives
        with plan_file.open("a", encoding="utf-8") as fh:
            fh.write(
                "\nNote about inline `TODO` token and fenced example:\n\n"
                "```python\n# TODO: example code comment\n# [fake](./does-not-exist.md)\n```\n"
            )

        report_json = self.workspace / "check-pass.json"
        pass_code, pass_out, pass_err = run_cli("check", str(plan_dir), "--output", str(report_json))
        self.assertEqual(pass_code, 0, pass_err)
        self.assertIn("Success!", pass_out)
        report = json.loads(report_json.read_text(encoding="utf-8"))
        self.assertTrue(report["ok"])
        self.assertEqual(report["errors"], [])

    def test_check_catches_broken_links_escaping_links_orphans_and_pending_grill_me(self) -> None:
        _, out, _ = run_cli(
            "init",
            "--workspace",
            str(self.workspace),
            "--title",
            "Strict Check",
            "--date",
            "2026-12-01",
        )
        plan_file = Path(out.strip())
        plan_dir = plan_file.parent

        outside_file = self.workspace / "outside.md"
        outside_file.write_text("# Outside\n", encoding="utf-8")

        fill_directory_plan(
            plan_file,
            extra_artifact_links=[
                "- [missing.md](./missing.md) - Missing link",
                "- [outside](../../../outside.md) - Escaping link",
                "- [grill-me/outcome-1.md](./grill-me/outcome-1.md) - Outcome",
            ],
        )

        # Orphan task file
        (plan_dir / "tasks").mkdir(parents=True)
        (plan_dir / "tasks" / "rogue.md").write_text("# Rogue\n\nTBD\n", encoding="utf-8")

        # Colocated grill-me files: outcome with literal "TODO" in user quote (allowed) + session with pending marker (error)
        grill_dir = plan_dir / "grill-me"
        grill_dir.mkdir(parents=True)
        (grill_dir / "outcome-1.md").write_text(
            "# Grill Me Outcome\n\nUser quote: avoid TODO markers.\n",
            encoding="utf-8",
        )
        (grill_dir / "session-1.md").write_text(
            "# Grill Me Session\n\n<<PENDING_ANSWER_1>>\n",
            encoding="utf-8",
        )

        report_json = self.workspace / "check-fail.json"
        code, _, err = run_cli("check", str(plan_dir), "--output", str(report_json))
        self.assertEqual(code, 1)
        report = json.loads(report_json.read_text(encoding="utf-8"))
        self.assertFalse(report["ok"])
        joined = "\n".join(report["errors"])
        self.assertIn("broken relative link: ./missing.md", joined)
        self.assertIn("escapes plan directory", joined)
        self.assertIn("unindexed artifact in plan directory", joined)
        self.assertIn("tasks/rogue.md", joined)
        self.assertIn("unresolved pending grill-me question", joined)
        self.assertNotIn("grill-me/outcome-1.md", joined)

    def test_check_legacy_single_file_compatibility(self) -> None:
        _, out, _ = run_cli(
            "init",
            "--workspace",
            str(self.workspace),
            "--title",
            "Legacy Plan",
            "--path",
            "docs/plans/2026-12-01-legacy.md",
        )
        legacy_file = Path(out.strip())
        legacy_file.write_text(
            """# Legacy Plan

Status: Ready to build
Created: 2026-12-01
Approval: Approved

## Summary

Single file plan for compatibility verification.

## Clarifying Questions

- [x] Keep single file? -> Yes.

## File And Code References

- `README.md` - Repo guide.

## Plan Todos

- [ ] Verify legacy check behavior.

## Grill-Me Outcome

- Transcript: Not run
- Outcome: Not run
- Summary: Not required.

## Build From Plan

- Ready to build: Yes
- Selected todos: All
- Execution notes: Proceed directly.

## Validation

- Run unit tests.

## Risks

- None material.

## Approval

- Status: Approved
""",
            encoding="utf-8",
        )
        code, stdout_text, err = run_cli("check", str(legacy_file))
        self.assertEqual(code, 0, err)
        self.assertIn("plan artifact is complete:", stdout_text)


if __name__ == "__main__":
    unittest.main()
