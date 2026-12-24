#!/usr/bin/env python3
"""Unit and async subprocess tests for Rex-backed codex_astra_delegate.py (detach, watch, steer, fork)."""

from __future__ import annotations

import json
import os
import pathlib
import stat
import subprocess
import sys
import tempfile
import time
import unittest

SCRIPTS_DIR = pathlib.Path(__file__).resolve().parent
CLI_SCRIPT = SCRIPTS_DIR / "codex_astra_delegate.py"

sys.path.insert(0, str(SCRIPTS_DIR))
from codex_runtime import LaunchRateLimiter, classify_failure  # noqa: E402
from rex_backend import _is_exact_case_executable  # noqa: E402


MOCK_REX_SOURCE = r'''#!/usr/bin/env python3
import fcntl
import json
import os
import pathlib
import signal
import subprocess
import sys
import time

argv = sys.argv[1:]
if len(argv) >= 2 and argv[0] == "-S":
    argv = argv[2:]

state_path = pathlib.Path(os.environ["MOCK_REX_STATE"])
lock_path = state_path.with_suffix(".lock")

def with_state(fn):
    lock_path.parent.mkdir(parents=True, exist_ok=True)
    with open(lock_path, "a+", encoding="utf-8") as lk:
        fcntl.flock(lk.fileno(), fcntl.LOCK_EX)
        try:
            st = (
                json.loads(state_path.read_text(encoding="utf-8"))
                if state_path.exists()
                else {"sessions": [], "blocks": {}, "windows_closed": []}
            )
            res = fn(st)
            state_path.write_text(json.dumps(st), encoding="utf-8")
            return res
        finally:
            fcntl.flock(lk.fileno(), fcntl.LOCK_UN)

def pid_alive(pid: int) -> bool:
    try:
        os.kill(pid, 0)
        return True
    except OSError:
        return False

def refresh_block(st, bid: str):
    info = st["blocks"][bid]
    if info.get("exit_code") is None:
        rc_file = pathlib.Path(info["rc_file"])
        if rc_file.is_file():
            txt = rc_file.read_text(encoding="utf-8").strip()
            if txt:
                info["exit_code"] = int(txt)
        elif not pid_alive(int(info["pid"])):
            info["exit_code"] = -1
    return info

cmd = argv[0]
if cmd == "whoami":
    print(json.dumps({"account": "tester", "rex_version": "1.0.2-mock", "endpoint": "unix:///mock.sock"}))
    sys.exit(0)

if cmd == "ls":
    sessions = with_state(lambda st: st["sessions"])
    print(json.dumps({"sessions": sessions}))
    sys.exit(0)

if cmd == "new":
    label = argv[1]
    def _create(st):
        sid = f"session:mock-{len(st['sessions']) + 1}"
        st["sessions"].append({"session_id": sid, "label": label})
        return sid
    sid = with_state(_create)
    print(json.dumps({"session_id": sid, "initial_windows": [{"window_id": "window:init", "block_ids": ["block:init"]}]}))
    sys.exit(0)

if cmd == "run":
    sep = argv.index("--")
    opts, child_cmd = argv[1:sep], argv[sep + 1:]
    cwd = os.getcwd()
    label = "pane"
    for idx, tok in enumerate(opts):
        if tok == "-c" and idx + 1 < len(opts):
            cwd = opts[idx + 1]
        elif tok == "--label" and idx + 1 < len(opts):
            label = opts[idx + 1]

    def _alloc(st):
        n = len(st["blocks"]) + 1
        bid, wid = f"block:mock-{n}", f"window:mock-{n}"
        out_file = str(state_path.parent / f"rex_out_{n}.log")
        rc_file = str(state_path.parent / f"rex_rc_{n}.txt")
        wrapper = (
            f'{" ".join(json.dumps(x) for x in child_cmd)} > {json.dumps(out_file)} 2>&1; '
            f'rc=$?; printf "%s" "$rc" > {json.dumps(rc_file)}; exit "$rc"'
        )
        proc = subprocess.Popen(
            ["/bin/bash", "-c", wrapper],
            cwd=cwd,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            close_fds=True,
            start_new_session=True,
        )
        st["blocks"][bid] = {
            "window_id": wid, "label": label, "pid": proc.pid,
            "out_file": out_file, "rc_file": rc_file, "exit_code": None, "closed": False,
        }
        return wid, bid, n

    wid, bid, n = with_state(_alloc)
    print(json.dumps({"window_id": wid, "block_ids": [bid], "revision": n}))
    sys.exit(0)

if cmd == "wait":
    bid = [tok for tok in argv[1:] if tok.startswith("block:")][0]
    limit = None
    if "--for" in argv:
        raw_dur = argv[argv.index("--for") + 1].rstrip("s")
        limit = float(raw_dur)
    t0 = time.monotonic()
    while True:
        info = with_state(lambda st: dict(refresh_block(st, bid)))
        if info["exit_code"] is not None:
            rc = int(info["exit_code"])
            print(json.dumps({"exit_code": rc}))
            sys.exit(rc if rc >= 0 else 1)
        if limit is not None and (time.monotonic() - t0) >= limit:
            sys.stderr.write(f"Error: wait timed out after {limit}s: context deadline exceeded\n")
            sys.exit(1)
        time.sleep(0.05)

if cmd == "send-key":
    if os.environ.get("MOCK_REX_UNSTOPPABLE") == "1":
        sys.exit(0)
    bid = argv[argv.index("-b") + 1]
    info = with_state(lambda st: dict(refresh_block(st, bid)))
    if info["exit_code"] is None:
        try:
            os.killpg(int(info["pid"]), signal.SIGINT)
        except OSError:
            pass
    sys.exit(0)

if cmd == "window" and argv[1] == "close":
    wid = [tok for tok in argv[2:] if tok.startswith("window:")][0]
    def _close(st):
        st["windows_closed"].append(wid)
        for info in st["blocks"].values():
            if info["window_id"] == wid:
                info["closed"] = True
    with_state(_close)
    sys.exit(0)

if cmd == "block" and argv[1] == "call":
    bid = argv[argv.index("-b") + 1]
    info = with_state(lambda st: dict(refresh_block(st, bid)))
    if info["exit_code"] is None:
        print(json.dumps({"last_exit": None, "child": {"pid": info["pid"]}, "foreground": {"pid": info["pid"]}}))
    else:
        print(json.dumps({"last_exit": {"exit_code": int(info["exit_code"])}}))
    sys.exit(0)

if cmd == "capture":
    bid = argv[argv.index("-b") + 1]
    info = with_state(lambda st: dict(refresh_block(st, bid)))
    p = pathlib.Path(info["out_file"])
    print(p.read_text(encoding="utf-8", errors="replace") if p.exists() else "")
    sys.exit(0)

sys.stderr.write(f"Unsupported mock rex command: {argv}\n")
sys.exit(2)
'''

MOCK_CODEX_SOURCE = r'''#!/usr/bin/env python3
import fcntl
import json
import os
import pathlib
import subprocess
import sys
import time

argv = sys.argv[1:]
if "--version" in argv:
    print("codex-cli 0.177.4-mock")
    sys.exit(0)

stdin_data = sys.stdin.read()
state_file = pathlib.Path(os.environ["MOCK_STATE_FILE"])
lock_file = state_file.with_suffix(".lock")
with open(lock_file, "a+", encoding="utf-8") as lk:
    fcntl.flock(lk.fileno(), fcntl.LOCK_EX)
    try:
        state = json.loads(state_file.read_text(encoding="utf-8")) if state_file.exists() else {"calls": []}
        call_idx = len(state["calls"])
        state["calls"].append({"argv": argv, "stdin": stdin_data})
        state_file.write_text(json.dumps(state), encoding="utf-8")
    finally:
        fcntl.flock(lk.fileno(), fcntl.LOCK_UN)

out_msg = None
for i, token in enumerate(argv):
    if token == "-o" and i + 1 < len(argv):
        out_msg = pathlib.Path(argv[i + 1])

mode = os.environ.get("MOCK_MODE", "success")

if mode == "slow_then_steered" and call_idx == 0:
    print(json.dumps({"type": "thread.started", "thread_id": "thr-live-steer-01"}), flush=True)
    print(json.dumps({
        "type": "item.completed",
        "item": {"id": "c1", "type": "agent_message", "phase": "commentary", "text": "Exploring wrong legacy module..."}
    }), flush=True)
    print(json.dumps({
        "type": "item.started",
        "item": {"id": "cmd1", "type": "command_execution", "command": "pytest tests/legacy.py"}
    }), flush=True)
    time.sleep(20)
    sys.exit(0)

if mode == "transient_429_then_ok" and call_idx == 0:
    print(json.dumps({"type": "thread.started", "thread_id": "thr-recover-01"}))
    print(json.dumps({"type": "error", "message": "Reconnecting... 2/5 (unexpected status 403 Forbidden: wss://chatgpt.com/backend-api/codex/responses)"}))
    print(json.dumps({"type": "item.started", "item": {"type": "command_execution"}}))
    print(json.dumps({"type": "error", "error": {"message": "HTTP 429 Too Many Requests"}}))
    sys.exit(1)

if mode == "deadline_exceeded":
    print(json.dumps({"type": "thread.started", "thread_id": "thr-deadline-24h"}))
    print(json.dumps({"type": "response.incomplete", "incomplete_details": {"reason": "reasoning_deadline_exceeded"}}))
    sys.exit(1)

session_id = "thr-astra-99"
if "fork" in argv:
    session_id = "thr-forked-77"
elif "resume" in argv:
    session_id = argv[argv.index("resume") + 1]

workdir = pathlib.Path.cwd()
(workdir / "feature.py").write_text("VALUE = 42\n", encoding="utf-8")
review_dir = workdir / "tmp" / "reviews" / "2026-12-14-bugbot-report-abcd1234"
review_dir.mkdir(parents=True, exist_ok=True)
(review_dir / "README.md").write_text("# Report\n", encoding="utf-8")

if mode == "git_violation":
    subprocess.run(["git", "add", "feature.py"], cwd=str(workdir), check=True)
    subprocess.run(["git", "commit", "-m", "unauthorized commit"], cwd=str(workdir), check=True)

report = {
    "status": "completed",
    "summary": "Implemented feature.py on steered path.",
    "consumed_contracts": ["auth-token=v2"],
    "changed_files": ["feature.py"],
    "structural_quality": {
        "reused_incumbents": ["core.config:DEFAULT_VALUE"],
        "ownership_and_350_gate": "feature.py is 1 line (<350), canonical owner, zero shared-layer pollution.",
    },
    "verification_commands": [{"command": "pytest -q", "exit_code": 0, "outcome": "1 passed"}],
    "deviations": ["Preserved existing helper signature"],
    "decision_gaps": [],
    "residual_risks": [],
}
print(json.dumps({"type": "thread.started", "thread_id": session_id}), flush=True)
print(json.dumps({"type": "item.completed", "item": {"type": "agent_message", "text": json.dumps(report)}}), flush=True)
print(json.dumps({"type": "turn.completed", "usage": {"input_tokens": 120, "output_tokens": 45}}), flush=True)
if out_msg is not None:
    out_msg.write_text(json.dumps(report), encoding="utf-8")
sys.exit(0)
'''


class CodexAstraRexLiveTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.root = pathlib.Path(self.tmp.name)
        self.repo = self.root / "repo"
        self.repo.mkdir()
        subprocess.run(["git", "init", "-q"], cwd=str(self.repo), check=True)
        subprocess.run(["git", "config", "user.email", "test@example.com"], cwd=str(self.repo), check=True)
        subprocess.run(["git", "config", "user.name", "Tester"], cwd=str(self.repo), check=True)
        (self.repo / "README.md").write_text("baseline\n", encoding="utf-8")
        subprocess.run(["git", "add", "README.md"], cwd=str(self.repo), check=True)
        subprocess.run(["git", "commit", "-q", "-m", "init"], cwd=str(self.repo), check=True)

        self.codex_home = self.root / "codex_home"
        self.codex_home.mkdir()
        payload = {
            "models": [{
                "slug": "gpt-6.3-astra",
                "supported_reasoning_levels": [
                    {"effort": e} for e in ["low", "medium", "high", "xhigh", "max", "ultra", "persistent"]
                ],
            }]
        }
        (self.codex_home / "models_cache.json").write_text(json.dumps(payload), encoding="utf-8")

        self.mock_codex = self.root / "mock_codex.py"
        self.mock_codex.write_text(MOCK_CODEX_SOURCE, encoding="utf-8")
        self.mock_codex.chmod(self.mock_codex.stat().st_mode | stat.S_IXUSR)

        self.mock_rex = self.root / "rex"
        self.mock_rex.write_text(MOCK_REX_SOURCE, encoding="utf-8")
        self.mock_rex.chmod(self.mock_rex.stat().st_mode | stat.S_IXUSR)

        self.state_file = self.root / "mock_codex_state.json"
        self.rex_state_file = self.root / "mock_rex_state.json"
        self.lock_dir = self.root / "locks"

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def _run_cli(
        self, args: list[str], mode: str = "success", extra_env: dict[str, str] | None = None
    ) -> subprocess.CompletedProcess[str]:
        env = os.environ.copy()
        env["CODEX_HOME"] = str(self.codex_home)
        env["MOCK_STATE_FILE"] = str(self.state_file)
        env["MOCK_REX_STATE"] = str(self.rex_state_file)
        env["MOCK_MODE"] = mode
        if extra_env:
            env.update(extra_env)
        return subprocess.run(
            [sys.executable, str(CLI_SCRIPT), *args],
            capture_output=True, text=True, env=env, check=False,
        )

    def test_detach_live_watch_commentary_and_mid_turn_steer(self) -> None:
        # Pre-existing user dirty file must remain separated from attributable subtask edits.
        (self.repo / "README.md").write_text("user dirty edit\n", encoding="utf-8")
        prompt = self.root / "initial.md"
        prompt.write_text("Start persistent work.", encoding="utf-8")
        run_dir = self.root / "live_run"
        detach_out = self.root / "detach.json"

        # 1. Detached launch returns immediately while child keeps running in Rex.
        res_detach = self._run_cli(
            [
                "run", "--detach", "--workdir", str(self.repo), "--effort", "persistent",
                "--subtask-role", "sub-root",
                "--contract-version", "auth-token=v2", "--contract-version", "billing-v1",
                "--prompt-file", str(prompt), "--run-dir", str(run_dir), "--output", str(detach_out),
                "--codex-bin", str(self.mock_codex), "--rex-bin", str(self.mock_rex),
                "--lock-dir", str(self.lock_dir), "--min-launch-interval", "0.0",
            ],
            mode="slow_then_steered",
        )
        self.assertEqual(res_detach.returncode, 0, res_detach.stderr)
        detached = json.loads(detach_out.read_text(encoding="utf-8"))
        self.assertEqual(detached["state"], "running")
        self.assertEqual(detached["session_id"], "thr-live-steer-01")

        # 2. Live heartbeat watch distills Astra's commentary and active command without blocking 20s.
        watch_out = self.root / "watch_running.json"
        res_watch = self._run_cli(
            [
                "watch", "--run-dir", str(run_dir), "--wait-seconds", "0.4",
                "--rex-bin", str(self.mock_rex), "--output", str(watch_out),
            ],
            mode="slow_then_steered",
        )
        self.assertEqual(res_watch.returncode, 0, res_watch.stderr)
        watched = json.loads(watch_out.read_text(encoding="utf-8"))
        self.assertEqual(watched["state"], "running")
        self.assertIn("Exploring wrong legacy module...", watched["progress"]["commentary"])
        self.assertIn("pytest tests/legacy.py", watched["progress"]["active_commands"])
        # Running watch heartbeats must stay lean (no diff patch body or captured_tail unless explicitly requested).
        self.assertEqual(watched["progress"]["diff_summary"]["preview_patch"], "")
        self.assertEqual(watched["rex_block"]["captured_tail"], [])
        self.assertEqual(watched["progress"]["thermo_pulse"], {"status": "clean", "steer_candidates_count": 0})

        # 3. Real-time steer interrupts the drifting turn and resumes the warm session_id (--detach).
        steer_prompt = self.root / "steer.md"
        steer_prompt.write_text("Stop touching legacy.py; implement feature.py directly.", encoding="utf-8")
        steer_out = self.root / "steer_detach.json"
        res_steer = self._run_cli(
            [
                "steer", "--detach", "--workdir", str(self.repo), "--run-dir", str(run_dir),
                "--prompt-file", str(steer_prompt), "--output", str(steer_out),
                "--codex-bin", str(self.mock_codex), "--rex-bin", str(self.mock_rex),
                "--lock-dir", str(self.lock_dir), "--min-launch-interval", "0.0",
            ],
            mode="slow_then_steered",
        )
        self.assertEqual(res_steer.returncode, 0, res_steer.stderr)
        steered_meta = json.loads(steer_out.read_text(encoding="utf-8"))
        self.assertEqual(steered_meta["steer_seq"], 1)
        self.assertEqual(steered_meta["rework_round"], 0)

        # 4. Watch finalizes the steered turn automatically once finished.
        final_out = self.root / "watch_final.json"
        res_final = self._run_cli(
            [
                "watch", "--run-dir", str(run_dir), "--wait-seconds", "5.0",
                "--rex-bin", str(self.mock_rex), "--output", str(final_out),
            ],
            mode="slow_then_steered",
        )
        self.assertEqual(res_final.returncode, 0, res_final.stderr)
        final_data = json.loads(final_out.read_text(encoding="utf-8"))
        self.assertEqual(final_data["state"], "finished")
        self.assertEqual(final_data["status"], "completed")
        self.assertEqual(final_data["subtask_role"], "sub-root")
        self.assertTrue(str(final_data["branch_ref"]).startswith("refs/heads/"))
        self.assertEqual(final_data["session_id"], "thr-live-steer-01")
        self.assertEqual(final_data["steer_seq"], 1)
        self.assertTrue(final_data["git_boundary"]["ok"])
        self.assertIn("feature.py", final_data["attributable_changed_paths"])
        self.assertNotIn("README.md", final_data["attributable_changed_paths"])
        self.assertIn("README.md", final_data["preserved_unrelated_dirty_paths"])
        self.assertEqual(final_data["contract_versions"]["consumed"], ["auth-token=v2"])
        self.assertEqual(final_data["contract_versions"]["unconfirmed"], ["billing-v1"])
        self.assertIn("README.md", final_data["recovery_baseline"]["preserved_unrelated_dirty_paths"])
        # Finalization via watch must automatically restore the full diff preview patch from turn_state.
        self.assertIn("VALUE = 42", final_data["diff_summary"]["preview_patch"])

    def test_unstoppable_remote_writer_blocks_steer_from_double_writing(self) -> None:
        prompt = self.root / "initial.md"
        prompt.write_text("Long remote run.", encoding="utf-8")
        run_dir = self.root / "unstoppable_run"
        detach_out = self.root / "detach_u.json"
        res_detach = self._run_cli(
            [
                "run", "--detach", "--rex-server", "remote-devbox",
                "--workdir", str(self.repo), "--effort", "persistent",
                "--prompt-file", str(prompt), "--run-dir", str(run_dir), "--output", str(detach_out),
                "--codex-bin", str(self.mock_codex), "--rex-bin", str(self.mock_rex),
                "--lock-dir", str(self.lock_dir), "--min-launch-interval", "0.0",
            ],
            mode="slow_then_steered",
        )
        self.assertEqual(res_detach.returncode, 0, res_detach.stderr)

        steer_out = self.root / "steer_blocked.json"
        res_steer = self._run_cli(
            [
                "steer", "--rex-server", "remote-devbox",
                "--workdir", str(self.repo), "--run-dir", str(run_dir),
                "--prompt-file", str(prompt), "--output", str(steer_out),
                "--codex-bin", str(self.mock_codex), "--rex-bin", str(self.mock_rex),
                "--lock-dir", str(self.lock_dir), "--min-launch-interval", "0.0",
            ],
            mode="slow_then_steered",
            extra_env={"MOCK_REX_UNSTOPPABLE": "1"},
        )
        self.assertEqual(res_steer.returncode, 1)
        blocked = json.loads(steer_out.read_text(encoding="utf-8"))
        self.assertEqual(blocked["status"], "writer_stop_uncertain")
        # Clean up lingering background sleeper spawned by mock_rex.
        rex_st = json.loads(self.rex_state_file.read_text(encoding="utf-8"))
        for info in rex_st["blocks"].values():
            try:
                os.killpg(int(info["pid"]), 9)
            except OSError:
                pass

    def test_fork_and_extended_codex_cli_flags_passthrough(self) -> None:
        prompt = self.root / "fork_brief.md"
        prompt.write_text("Explore alternative branch.", encoding="utf-8")
        extra_dir = self.root / "shared_pkg"
        extra_dir.mkdir()
        fork_out = self.root / "fork_res.json"

        res = self._run_cli([
            "fork", "--workdir", str(self.repo), "--session-id", "thr-astra-99",
            "--effort", "ultra", "--web-search", "live", "-p", "devprofile",
            "--enable", "code_mode", "--disable", "chronicle", "--add-dir", str(extra_dir),
            "--prompt-file", str(prompt), "--run-dir", str(self.root / "fork_run"),
            "--output", str(fork_out), "--codex-bin", str(self.mock_codex),
            "--rex-bin", str(self.mock_rex), "--lock-dir", str(self.lock_dir),
            "--min-launch-interval", "0.0",
        ])
        self.assertEqual(res.returncode, 0, res.stderr)
        data = json.loads(fork_out.read_text(encoding="utf-8"))
        self.assertEqual(data["mode"], "fork")
        self.assertEqual(data["forked_from_session_id"], "thr-astra-99")
        self.assertEqual(data["session_id"], "thr-forked-77")

        argv = json.loads(self.state_file.read_text(encoding="utf-8"))["calls"][0]["argv"]
        self.assertIn("fork", argv)
        self.assertIn('model_reasoning_effort="ultra"', argv)
        self.assertIn('web_search="live"', argv)
        self.assertIn("--add-dir", argv)
        self.assertIn("devprofile", argv)
        self.assertIn("code_mode", argv)

    def test_git_violation_transient_429_deadline_and_case_guard(self) -> None:
        fake_app_dir = self.root / "Fake.app" / "Contents" / "MacOS"
        fake_app_dir.mkdir(parents=True)
        gui_bin = fake_app_dir / "Rex"
        gui_bin.write_text("#!/bin/sh\nexit 0\n", encoding="utf-8")
        gui_bin.chmod(0o755)
        self.assertFalse(_is_exact_case_executable(fake_app_dir / "rex"))

        prompt = self.root / "brief.md"
        prompt.write_text("Edit feature.py.", encoding="utf-8")
        out_git = self.root / "violation.json"
        res_git = self._run_cli(
            [
                "run", "--workdir", str(self.repo), "--effort", "high",
                "--prompt-file", str(prompt), "--run-dir", str(self.root / "r_git"),
                "--output", str(out_git), "--codex-bin", str(self.mock_codex),
                "--rex-bin", str(self.mock_rex), "--lock-dir", str(self.lock_dir), "--min-launch-interval", "0.0",
            ],
            mode="git_violation",
        )
        self.assertEqual(res_git.returncode, 1)
        self.assertTrue(json.loads(out_git.read_text(encoding="utf-8"))["rex"]["pane_kept_open"])

        limiter = LaunchRateLimiter(self.lock_dir / "pacing", 0.12)
        limiter.wait_for_launch_slot()
        self.assertGreater(limiter.wait_for_launch_slot(), 0.04)

    def test_transient_429_closes_superseded_pane_and_recovers_via_resume(self) -> None:
        prompt = self.root / "brief.md"
        prompt.write_text("Edit feature.py.", encoding="utf-8")
        out_429 = self.root / "recover.json"
        res_429 = self._run_cli(
            [
                "run", "--workdir", str(self.repo), "--effort", "high",
                "--prompt-file", str(prompt), "--run-dir", str(self.root / "r_429"),
                "--output", str(out_429), "--codex-bin", str(self.mock_codex),
                "--rex-bin", str(self.mock_rex), "--lock-dir", str(self.lock_dir), "--min-launch-interval", "0.0",
            ],
            mode="transient_429_then_ok",
        )
        self.assertEqual(res_429.returncode, 0, res_429.stderr)
        self.assertEqual(json.loads(out_429.read_text(encoding="utf-8"))["telemetry"]["event_count"], 7)

    def test_realtime_thermo_pulse_detects_350_gate_pollution_reinvention_and_clears(self) -> None:
        # 1. Seed baseline repo with an incumbent, a 340-line service (<350), and a neutral shared dispatcher.
        (self.repo / "src" / "money").mkdir(parents=True)
        (self.repo / "src" / "orders").mkdir(parents=True)
        (self.repo / "src" / "shared").mkdir(parents=True)
        (self.repo / "tests").mkdir(parents=True)

        incumbent_body = "\n".join([
            "def format_currency_amount(cents: int, symbol: str = '$') -> str:",
            "    sign = '-' if cents < 0 else ''",
            "    abs_cents = abs(cents)",
            "    dollars = abs_cents // 100",
            "    rem = abs_cents % 100",
            "    return f'{sign}{symbol}{dollars}.{rem:02d}'",
        ]) + "\n"
        (self.repo / "src" / "money" / "currency.py").write_text(incumbent_body, encoding="utf-8")
        base_service_lines = [f"def step_{i}(x: int) -> int:\n    return x + {i}" for i in range(170)]
        (self.repo / "src" / "orders" / "service.py").write_text("\n".join(base_service_lines) + "\n", encoding="utf-8")
        (self.repo / "src" / "shared" / "dispatcher.py").write_text(
            "def dispatch_event(name: str, payload: dict[str, object]) -> bool:\n    return bool(name)\n",
            encoding="utf-8",
        )
        subprocess.run(["git", "add", "src"], cwd=str(self.repo), check=True)
        subprocess.run(["git", "commit", "-q", "-m", "seed baseline"], cwd=str(self.repo), check=True)

        # 2. Simulate drifting mid-turn edits across Thermobot structural failure modes.
        bloated_lines = base_service_lines + [f"def extra_{i}(x: int) -> int:\n    return x * {i}" for i in range(12)]
        bloated_lines.append("def swallow(fn):\n    try:\n        return fn()\n    except Exception:\n        pass")
        (self.repo / "src" / "orders" / "service.py").write_text("\n".join(bloated_lines) + "\n", encoding="utf-8")

        (self.repo / "src" / "shared" / "dispatcher.py").write_text(
            "from features.billing.promo import apply_promo\n\n"
            "def dispatch_event(name: str, payload: dict[str, object]) -> bool:\n"
            "    return bool(apply_promo(name))\n",
            encoding="utf-8",
        )
        (self.repo / "src" / "orders" / "helpers.py").write_text(
            "# copied from src/money/currency.py\n"
            "def format_currency_amount(cents, symbol='$'):  # type: ignore\n"
            "    sign = '-' if cents < 0 else ''\n"
            "    abs_cents = abs(cents)\n"
            "    dollars = abs_cents // 100\n"
            "    rem = abs_cents % 100\n"
            "    return f'{sign}{symbol}{dollars}.{rem:02d}'\n",
            encoding="utf-8",
        )
        # Large test file (>=350 lines) must be excluded from the 350-line maintained-source gate.
        (self.repo / "tests" / "test_orders.py").write_text("assert True\n" * 365, encoding="utf-8")

        pulse_out = self.root / "pulse_drift.json"
        res_pulse = self._run_cli(["pulse", "--workdir", str(self.repo), "--output", str(pulse_out)])
        self.assertEqual(res_pulse.returncode, 0, res_pulse.stderr)
        tp = json.loads(pulse_out.read_text(encoding="utf-8"))["thermo_pulse"]

        self.assertEqual(tp["status"], "drift_suspected")
        self.assertGreaterEqual(tp["steer_candidates_count"], 3)
        crossed_paths = [c["path"] for c in tp["line_gate_350"]["crossed_350"]]
        self.assertIn("src/orders/service.py", crossed_paths)
        excluded_paths = {e["path"]: e["reason"] for e in tp["line_gate_350"]["excluded"]}
        self.assertEqual(excluded_paths.get("tests/test_orders.py"), "test")
        self.assertIn("src/shared/dispatcher.py", tp["shared_layer_touches"])

        lenses = {item["lens"] for item in tp["shortcut_leads"]}
        self.assertIn("shared_layer_pollution", lenses)
        self.assertIn("root_cause_masking", lenses)
        self.assertIn("catch_all_module", lenses)
        self.assertIn("type_contract_erosion", lenses)

        dup_syms = {s["name"] for s in tp["reinvention_leads"]["duplicate_symbols"]}
        self.assertIn("format_currency_amount", dup_syms)

        # 3. Repair structural drift (adopt incumbent, restore shared neutrality, stay <350 lines) -> clean pulse.
        (self.repo / "src" / "orders" / "helpers.py").unlink()
        (self.repo / "src" / "orders" / "service.py").write_text(
            "from src.money.currency import format_currency_amount\n" + "\n".join(base_service_lines[:160]) + "\n",
            encoding="utf-8",
        )
        (self.repo / "src" / "shared" / "dispatcher.py").write_text(
            "def dispatch_event(name: str, payload: dict[str, object], hook=None) -> bool:\n"
            "    return bool(hook(payload)) if hook else bool(name)\n",
            encoding="utf-8",
        )
        clean_out = self.root / "pulse_clean.json"
        res_clean = self._run_cli(["pulse", "--workdir", str(self.repo), "--output", str(clean_out)])
        self.assertEqual(res_clean.returncode, 0, res_clean.stderr)
        tp_clean = json.loads(clean_out.read_text(encoding="utf-8"))["thermo_pulse"]
        self.assertEqual(tp_clean["steer_candidates_count"], 0)
        self.assertEqual(tp_clean["line_gate_350"]["crossed_350"], [])

    def test_concurrency_cap_blocks_excess_allows_steer_and_releases_on_finalize(self) -> None:
        prompt = self.root / "conc.md"
        prompt.write_text("Long running subtask.", encoding="utf-8")
        run_dir_1 = self.root / "conc_run_1"
        run_dir_2 = self.root / "conc_run_2"
        out_1 = self.root / "conc_1.json"
        out_2_blocked = self.root / "conc_2_blocked.json"
        out_pre = self.root / "conc_pre.json"

        # 1. Start detached run 1 at --max-concurrent 1.
        r1 = self._run_cli(
            [
                "run", "--detach", "--workdir", str(self.repo), "--effort", "persistent",
                "--max-concurrent", "1", "--prompt-file", str(prompt),
                "--run-dir", str(run_dir_1), "--output", str(out_1),
                "--codex-bin", str(self.mock_codex), "--rex-bin", str(self.mock_rex),
                "--lock-dir", str(self.lock_dir), "--min-launch-interval", "0.0",
            ],
            mode="slow_then_steered",
        )
        self.assertEqual(r1.returncode, 0, r1.stderr)

        # 2. Preflight reports 1/1 active concurrency slot.
        r_pre = self._run_cli([
            "preflight", "--workdir", str(self.repo), "--max-concurrent", "1",
            "--codex-bin", str(self.mock_codex), "--rex-bin", str(self.mock_rex),
            "--lock-dir", str(self.lock_dir), "--output", str(out_pre),
        ])
        self.assertEqual(r_pre.returncode, 0, r_pre.stderr)
        pre_data = json.loads(out_pre.read_text(encoding="utf-8"))
        self.assertEqual(pre_data["concurrency"]["active_slots_count"], 1)

        # 3. Second distinct run_dir is blocked cleanly without launching a competing Rex pane.
        r2 = self._run_cli(
            [
                "run", "--detach", "--workdir", str(self.repo), "--effort", "high",
                "--max-concurrent", "1", "--prompt-file", str(prompt),
                "--run-dir", str(run_dir_2), "--output", str(out_2_blocked),
                "--codex-bin", str(self.mock_codex), "--rex-bin", str(self.mock_rex),
                "--lock-dir", str(self.lock_dir), "--min-launch-interval", "0.0",
            ],
            mode="success",
        )
        self.assertEqual(r2.returncode, 1)
        blk = json.loads(out_2_blocked.read_text(encoding="utf-8"))
        self.assertEqual(blk["status"], "concurrency_limit_reached")
        self.assertEqual(blk["active_slots_count"], 1)
        self.assertEqual(blk["max_concurrent"], 1)

        # 4. Steering run_dir_1 reuses its own slot at cap=1 and releases slot upon finalization.
        steer_out = self.root / "conc_steer.json"
        r_steer = self._run_cli(
            [
                "steer", "--workdir", str(self.repo), "--run-dir", str(run_dir_1),
                "--max-concurrent", "1", "--prompt-file", str(prompt), "--output", str(steer_out),
                "--codex-bin", str(self.mock_codex), "--rex-bin", str(self.mock_rex),
                "--lock-dir", str(self.lock_dir), "--min-launch-interval", "0.0",
            ],
            mode="slow_then_steered",
        )
        self.assertEqual(r_steer.returncode, 0, r_steer.stderr)
        self.assertEqual(json.loads(steer_out.read_text(encoding="utf-8"))["status"], "completed")

        # 5. Once released, run_dir_2 now succeeds.
        out_2_ok = self.root / "conc_2_ok.json"
        r2_ok = self._run_cli(
            [
                "run", "--workdir", str(self.repo), "--effort", "high",
                "--max-concurrent", "1", "--prompt-file", str(prompt),
                "--run-dir", str(run_dir_2), "--output", str(out_2_ok),
                "--codex-bin", str(self.mock_codex), "--rex-bin", str(self.mock_rex),
                "--lock-dir", str(self.lock_dir), "--min-launch-interval", "0.0",
            ],
            mode="success",
        )
        self.assertEqual(r2_ok.returncode, 0, r2_ok.stderr)

    def test_fast_lane_diff_summary_inspect_hints_and_preflight_decoupling(self) -> None:
        # 1. Decoupled preflight warns (not fails) on unlisted model slug unless --strict-model-cache.
        out_warn = self.root / "pre_warn.json"
        res_warn = self._run_cli(
            [
                "preflight", "--workdir", str(self.repo), "--model", "gpt-7-next",
                "--codex-bin", str(self.mock_codex), "--rex-bin", str(self.mock_rex),
                "--lock-dir", str(self.lock_dir), "--output", str(out_warn),
            ],
            extra_env={"OPENAI_API_KEY": "sk-mock-test-key"},
        )
        self.assertEqual(res_warn.returncode, 0, res_warn.stderr)
        wdata = json.loads(out_warn.read_text(encoding="utf-8"))
        self.assertTrue(wdata["ready"])
        self.assertTrue(any("gpt-7-next" in w for w in wdata["warnings"]))
        self.assertEqual(wdata["auth_mode"]["mode"], "api_key_env")

        out_strict = self.root / "pre_strict.json"
        res_strict = self._run_cli([
            "preflight", "--workdir", str(self.repo), "--model", "gpt-7-next", "--strict-model-cache",
            "--codex-bin", str(self.mock_codex), "--rex-bin", str(self.mock_rex),
            "--lock-dir", str(self.lock_dir), "--output", str(out_strict),
        ])
        self.assertEqual(res_strict.returncode, 1)
        sdata = json.loads(out_strict.read_text(encoding="utf-8"))
        self.assertFalse(sdata["ready"])
        self.assertTrue(any("gpt-7-next" in i for i in sdata["issues"]))

        # 2. Fast lane defaults effort=high, skips thermo_pulse, emits diff_summary + inspect_hints.
        (self.repo / "README.md").write_text("preexisting dirty readme\n", encoding="utf-8")
        prompt = self.root / "fast.md"
        prompt.write_text("Implement small localized feature.", encoding="utf-8")
        out_fast = self.root / "fast_res.json"
        res_fast = self._run_cli([
            "run", "--lane", "fast", "--workdir", str(self.repo),
            "--prompt-file", str(prompt), "--run-dir", str(self.root / "fast_run"),
            "--output", str(out_fast), "--codex-bin", str(self.mock_codex),
            "--rex-bin", str(self.mock_rex), "--lock-dir", str(self.lock_dir),
            "--min-launch-interval", "0.0",
        ])
        self.assertEqual(res_fast.returncode, 0, res_fast.stderr)
        fdata = json.loads(out_fast.read_text(encoding="utf-8"))
        self.assertEqual(fdata["lane"], "fast")
        self.assertEqual(fdata["effort"], "high")
        self.assertEqual(fdata["thermo_pulse"]["status"], "skipped_fast_lane")
        self.assertEqual(fdata["diff_summary"]["attributable_file_count"], 1)
        self.assertEqual(fdata["diff_summary"]["files"][0]["path"], "feature.py")
        self.assertIn("VALUE = 42", fdata["diff_summary"]["preview_patch"])
        self.assertNotIn("README.md", fdata["diff_summary"]["preview_patch"])
        self.assertIn("codex resume thr-astra-99", fdata["inspect_hints"]["codex_resume_cmd"])
        self.assertIn("git -C", fdata["inspect_hints"]["git_diff_cmd"])

        # 3. Full lane without --effort also defaults cleanly to high (never auto-selecting persistent).
        out_default_eff = self.root / "default_eff.json"
        res_default_eff = self._run_cli([
            "run", "--lane", "full", "--workdir", str(self.repo),
            "--prompt-file", str(prompt), "--run-dir", str(self.root / "default_eff_run"),
            "--output", str(out_default_eff), "--codex-bin", str(self.mock_codex),
            "--rex-bin", str(self.mock_rex), "--lock-dir", str(self.lock_dir),
            "--min-launch-interval", "0.0",
        ])
        self.assertEqual(res_default_eff.returncode, 0, res_default_eff.stderr)
        self.assertEqual(json.loads(out_default_eff.read_text(encoding="utf-8"))["effort"], "high")

        # 4. Subscription sharing / usage limit marker fails fast (non-retriable).
        fail_cls = classify_failure(1, ["subscription_sharing_usage_limit_exceeded"], "")
        self.assertFalse(fail_cls["retriable"])
        self.assertEqual(fail_cls["error_kind"], "quota_or_auth_or_config_blocked")

    def test_resume_rework_snapshots_convergence_and_intentional_changes(self) -> None:
        prompt = self.root / "rework.md"
        prompt.write_text("Fix B1 cleanly.", encoding="utf-8")

        # Case A: Rework widens into a previously clean file (feature.py) -> widening_warning + real tree SHAs.
        out_widen = self.root / "rework_widen.json"
        res_w = self._run_cli([
            "resume", "--workdir", str(self.repo), "--session-id", "thr-astra-99",
            "--round", "1", "--effort", "high", "--lane", "fast",
            "--intentional-change", "Replace legacy 218px card with inline mention",
            "--prompt-file", str(prompt), "--run-dir", str(self.root / "rw_widen"),
            "--output", str(out_widen), "--codex-bin", str(self.mock_codex),
            "--rex-bin", str(self.mock_rex), "--lock-dir", str(self.lock_dir),
            "--min-launch-interval", "0.0",
        ])
        self.assertEqual(res_w.returncode, 0, res_w.stderr)
        wdata = json.loads(out_widen.read_text(encoding="utf-8"))
        conv = wdata["rework_convergence"]
        self.assertIsNotNone(conv["pre_rework_tree_sha"])
        self.assertIsNotNone(conv["post_rework_tree_sha"])
        self.assertNotEqual(conv["pre_rework_tree_sha"], conv["post_rework_tree_sha"])
        self.assertEqual(conv["convergence_signal"], "widening_warning")
        self.assertIn("feature.py", conv["newly_widened_files"])
        self.assertIn(f"Base Branch: {conv['pre_rework_tree_sha']}", conv["recommended_rescan"])
        self.assertIn(conv["pre_rework_tree_sha"], wdata["inspect_hints"]["rework_delta_diff_cmd"])
        # Rework rounds must never skip thermo_pulse even under --lane fast.
        self.assertNotEqual(wdata["thermo_pulse"]["status"], "skipped_fast_lane")
        self.assertEqual(wdata["intentional_changes"], ["Replace legacy 218px card with inline mention"])
        # Non-destructive tree snapshot must leave the real Git index completely clean.
        staged = subprocess.run(["git", "diff", "--cached", "--name-only"], cwd=str(self.repo), capture_output=True, text=True, check=True)
        self.assertEqual(staged.stdout.strip(), "")

        # Case B: Rework only edits an already-dirty file (feature.py) with small delta -> converging.
        (self.repo / "feature.py").write_text("VALUE = 1\n", encoding="utf-8")
        out_conv = self.root / "rework_conv.json"
        res_c = self._run_cli([
            "resume", "--workdir", str(self.repo), "--session-id", "thr-astra-99",
            "--round", "2", "--effort", "high",
            "--prompt-file", str(prompt), "--run-dir", str(self.root / "rw_conv"),
            "--output", str(out_conv), "--codex-bin", str(self.mock_codex),
            "--rex-bin", str(self.mock_rex), "--lock-dir", str(self.lock_dir),
            "--min-launch-interval", "0.0",
        ])
        self.assertEqual(res_c.returncode, 0, res_c.stderr)
        cdata = json.loads(out_conv.read_text(encoding="utf-8"))
        conv2 = cdata["rework_convergence"]
        self.assertEqual(conv2["convergence_signal"], "converging")
        self.assertEqual(conv2["newly_widened_files"], [])
        self.assertIn("feature.py", conv2["rework_touched_files"])


if __name__ == "__main__":
    unittest.main()
