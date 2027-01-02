"""Exercise the public repair and verification commands on disposable checkouts."""

import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_check_report import REVIEW_ID, write_bundle  # noqa: E402
from test_review_snapshot import GitTestCase  # noqa: E402


def assessment(status, evidence="Rechecked the send path and its callers."):
    return {"status": status, "evidence": evidence}


def plan(key, cause, **options):
    return {
        "groups": [{
            "ids": [key], "action": "Fix", "cause": cause, "reason": "Undo revokes the stored handle.",
            "expect": "Sending after Undo still works.", **options,
        }],
        "inherited": "Keep the original send behavior.",
    }


def proof(key, status="Fixed", regression="Clear", **extra):
    return {
        "requirement": assessment("Met"), "findings": {key: assessment(status)},
        "regressions": assessment(regression, "Reviewed identity logging against B."),
        "checks": "Compared send before and after Undo.", "direct_coverage": "Static trace only.",
        "cumulative": "Compared ownership against the original implementation.", **extra,
    }


class WorkTest(GitTestCase):
    def setUp(self):
        super().setUp()
        self.doc = self.repo / "src" / "doc.ts"
        self.doc.parent.mkdir()
        self.doc.write_text("send(original)\n")
        self.git("add", "src")
        self.git("commit", "-m", "baseline")
        self.base = self.git("rev-parse", "HEAD")
        self.doc.write_text("send(handle)\n")
        self.goal = "Keep `***`, `*.txt` and a * b."
        self.report = write_bundle(self.repo / "tmp/reviews/input", repo=str(self.repo),
                                   head=self.base, goal=self.goal, joint=False)

    def cli(self, *args, data=None, error=None):
        process = self.script("review_work.py", *args, data=data, expected=1 if error else 0)
        if error:
            self.assertIn(error, process.stderr)
            self.assertNotIn("Traceback", process.stderr)
            return
        if args[0] == "begin":
            return Path(process.stdout.strip())
        return json.loads(process.stdout)

    def begin(self, key, cause, *options, report=None, error=None, **fields):
        return self.cli("begin", report or self.report, "--only", key, *options,
                        data=dict(plan(key, cause), **fields), error=error)

    def close(self, folder, delta, data, error=None):
        return self.cli("close", folder, "--current", delta["current_snapshot"],
                        "--history", delta["history_revision"], data=data, error=error)

    def first_round(self, status="Fixed", regression="Clear"):
        folder = self.begin("B1", "Handle lifetime")
        self.doc.write_text("send(inline)\n")
        delta = self.cli("compare", folder)
        self.close(folder, delta, proof("B1", status, regression))
        return folder

    def second_round(self):
        folder = self.begin("B2", "Duplicate reads")
        self.doc.write_text("send(cachedInline)\n")
        return folder, self.cli("compare", folder)

    def test_clear_delta_cannot_silently_close_a_blocker(self):
        first = self.first_round(regression="Blocking")
        second, delta = self.second_round()
        ref = f"{REVIEW_ID}/0001/verification-0001"
        risk = delta["prior_regressions"][ref]
        self.assertEqual(Path(risk["record"]), first / "verification-0001.json")
        self.assertEqual(risk["status"], "Blocking")
        data = proof("B2", retained={"B1": assessment("Fixed")})
        result = self.close(second, delta, data)
        self.assertEqual(result["delivery"], "Blocked")
        self.assertEqual(result["regressions"], "Clear")
        self.assertEqual(result["prior_regressions"], {ref: "Blocking"})
        data["risk_resolutions"] = {ref: assessment("Accepted")}
        self.close(second, delta, data, error="authority")
        data["risk_resolutions"][ref]["authority"] = "User accepts logging only in local demos."
        self.assertEqual(self.close(second, delta, data)["delivery"], "Ready with caveats")
        third = self.begin("B2", "Reuse failed reads", reconsidered="Discard failed entries.")
        accepted = self.cli("compare", third)
        self.assertEqual(accepted["prior_regressions"][ref]["status"], "Accepted")
        reopened = proof("B2", status="Open", retained=data["retained"],
                         risk_resolutions={ref: assessment("Open", "The exception expired.")})
        self.assertEqual(self.close(third, accepted, reopened)["delivery"], "Blocked")
        data["risk_resolutions"][ref] = assessment("Resolved", "Captured stdout has no account IDs.")
        self.assertEqual(self.close(second, delta, data)["delivery"], "Ready")
        self.assertFalse(self.cli("compare", third)["prior_regressions"])
        # A new observation at the same original site supersedes the resolved version.
        self.close(first, self.cli("compare", first), proof("B1", regression="Unverified"))
        late = self.cli("compare", third)
        self.assertEqual(list(late["prior_regressions"]), [f"{REVIEW_ID}/0001/verification-0002"])
        self.doc.write_text("send(retriedInline)\n")
        result = self.close(third, self.cli("compare", third), proof("B2", retained=data["retained"]))
        self.assertEqual(result["delivery"], "Needs review")

    def test_late_evidence_refreshes_settlements_without_editing_decisions(self):
        first = self.first_round(status="Unverified")
        second, stale = self.second_round()
        saved = (second / "decision.json").read_bytes()
        self.assertNotIn("B1", stale["prior_settlements"])
        self.assertEqual(self.close(second, stale, proof("B2"))["delivery"], "Blocked")
        self.close(first, self.cli("compare", first), proof("B1"))
        fresh = self.cli("compare", second)
        self.assertEqual(stale["current_snapshot"], fresh["current_snapshot"])
        self.assertNotEqual(stale["history_revision"], fresh["history_revision"])
        self.assertEqual(fresh["prior_settlements"]["B1"]["current"], fresh["current_snapshot"])
        data = proof("B2", retained={"B1": assessment("Fixed")})
        self.close(second, stale, data, error="Prior work changed")
        self.assertEqual(self.close(second, fresh, data)["delivery"], "Ready")
        self.close(first, self.cli("compare", first), proof("B1", "Open"))
        self.close(second, self.cli("compare", second), data, error="Retain only")
        self.assertEqual((second / "decision.json").read_bytes(), saved)

    def test_cause_links_cross_ids_and_reports_but_local_settlements_do_not(self):
        self.first_round(regression="Blocking")
        self.begin("B2", "Handle lifetime", error="reconsidered")
        self.begin("B1", "New wording", error="reconsidered")
        second = self.begin("B2", "Handle lifetime", reconsidered="Use the existing owner.")
        self.assertEqual(json.loads((second / "decision.json").read_text())["retries"],
                         {"B2": f"{REVIEW_ID}/0001/B1"})
        child = write_bundle(self.report.parent / "follow-up", head=self.base, repo=str(self.repo),
                             review_id="cd-20261230-c123", parent=REVIEW_ID, joint=False)
        self.begin("B2", "Handle lifetime", report=child, error="reconsidered")
        self.cli("begin", child, "--only", "B2", data=plan("B2", "Changed", retry_of="B1"), error="retry_of")
        linked = plan("B2", "Undo invalidation", retry_of=f"{REVIEW_ID}/0001/B1")
        self.cli("begin", child, "--only", "B2", data=linked, error="reconsidered")
        linked["reconsidered"] = "Narrow invalidation to the closing document."
        new = self.cli("begin", child, "--only", "B2", data=linked)
        state = self.cli("compare", new)
        self.assertEqual(state["prior_settlements"], {})
        self.assertIn(f"{REVIEW_ID}/0001/verification-0001", state["prior_regressions"])

    def test_machine_tokens_and_no_op_cannot_claim_a_fix(self):
        invalid = plan("B1", "Handle lifetime", action="Fix ")
        self.cli("begin", self.report, "--only", "B1", data=invalid, error="action")
        folder = self.begin("B1", "Handle lifetime")
        self.assertEqual(json.loads((folder / "decision.json").read_text())["goal"], self.goal)
        delta = self.cli("compare", folder)
        for status, error in (("Fixed ", "status"), ("Fixed", "No repair delta")):
            self.close(folder, delta, proof("B1", status), error=error)
        self.assertFalse(list(folder.glob("verification-*.json")))
        self.doc.write_text("send(newer)\n")
        self.close(folder, delta, proof("B1"), error="Worktree drifted")

    def test_retry_keeps_the_specific_finding_within_a_shared_cause(self):
        grouped = plan("B1", "Handle lifetime")
        grouped["groups"][0]["ids"].append("B2")
        self.cli("begin", self.report, "--all", data=grouped)
        later = self.begin("B1", "Handle lifetime", reconsidered="Check invalidation during Undo.")
        links = json.loads((later / "decision.json").read_text())["retries"]
        self.assertEqual(links, {"B1": f"{REVIEW_ID}/0001/B1"})

    def test_same_exclusions_survive_order_changes_and_staging(self):
        private = self.repo / "private/key.py"
        private.parent.mkdir()
        private.write_text("staged\n")
        self.git("add", "private")
        private.write_text("changed\n")
        first = self.begin("B1", "Handle lifetime", "--exclude", "one", "--exclude", "private")
        self.doc.write_text("send(inline)\n")
        delta = self.cli("compare", first)
        self.assertNotIn("private/key.py", json.dumps(delta))
        self.git("add", "private")
        result = self.close(first, delta, proof("B1"))
        self.assertFalse(result["index_hazards"])
        self.assertNotIn("private/key.py", Path(result["record"]).read_text())
        self.begin("B2", "Reads", "--exclude", "private", error="scope exclusions changed")
        second = self.begin("B2", "Reads", "--exclude", "./private", "--exclude", "one", "--exclude", "one")
        self.assertEqual(second.name, "0002")

    def test_legacy_delta_requires_a_separate_original_baseline(self):
        legacy = self.report / "correctness"
        summary = legacy / "README.md"
        tree = self.git("rev-parse", "HEAD^{tree}")
        summary.write_text(summary.read_text().replace("uncommitted changes", "Repair Delta")
                           .replace("Resolved baseline: `" + self.base, "Resolved baseline: `" + tree))
        self.begin("B1", "Lifetime", report=legacy, goal=self.goal, error="with --base")
        folder = self.begin("B1", "Lifetime", "--base", self.base, report=legacy, goal=self.goal)
        decision = json.loads((folder / "decision.json").read_text())
        self.assertEqual(decision["source"]["baseline"], tree)
        self.assertEqual(decision["original"], self.base)

    def test_legacy_pair_pins_the_same_pages_when_paths_become_absolute(self):
        bundle = write_bundle(self.report.parent / "paired", head=self.base, repo=str(self.repo))
        behavior = (bundle / "correctness").relative_to(self.repo)
        structure = bundle / "maintainability"
        data = plan("B1", "Lifetime")
        data["goal"] = self.goal
        data["groups"][0]["ids"] = ["B1", "B2", "F1"]
        folder = self.cli("begin", behavior, "--paired", structure, "--all", data=data)
        self.doc.write_text("send(verified)\n")
        delta = self.cli("compare", folder)
        self.assertEqual(delta["original_baseline"], self.base)
        self.assertEqual(self.git("show", delta["pre_repair_snapshot"] + ":src/doc.ts"), "send(handle)")
        self.assertEqual(self.git("show", delta["current_snapshot"] + ":src/doc.ts"), "send(verified)")
        result = proof("B1")
        result["findings"].update(B2=assessment("Fixed"), F1=assessment("Fixed"))
        self.assertEqual(self.close(folder, delta, result)["delivery"], "Ready")
        card = structure / "findings/F1.md"
        card.write_text(card.read_text() + "\nAdditional evidence.\n")
        self.cli("compare", folder, error="evidence changed")


if __name__ == "__main__":
    unittest.main()
