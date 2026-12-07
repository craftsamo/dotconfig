"""Behaviour tests for profiles/assistant/scripts/resident-session.sh.

The wrapper is exercised end to end against a fake turn client (what the shell
runs as `hermes-python resident-turn.py ...`; never the real one, which would
reach the live gateway), so the tests cover the parts that actually stranded
live sessions: dead keys that no command could revive, locks left behind by a
killed holder, timeouts that recorded nothing, and a `list` that walked the
registry one process per key.
"""

from __future__ import annotations

import glob
import contextlib
import gzip
import json
import os
import re
import subprocess
import signal
import sys
import tempfile
import time
import unittest
from pathlib import Path


HERMES_ROOT = Path(__file__).resolve().parents[2]
SCRIPT = HERMES_ROOT / "profiles" / "assistant" / "scripts" / "resident-session.sh"

# The fakes stand in for the interpreter: the shell runs `$HERMES_PYTHON <resident-turn.py> <args>`,
# so each drops the script path and acts on the client's own arguments.

# Replies on stdout, reports a session id on stderr — the shape the wrapper
# scrapes. `--resume <id>` echoes that id back, like a resumed conversation.
FAKE_OK = """#!/usr/bin/env python3
import sys
args = sys.argv[2:]
sid = "20260824_000000_aaaaaa"
for i, a in enumerate(args):
    if a == "--resume":
        sid = args[i + 1]
print("REPLY-OK")
print("session_id: %s" % sid, file=sys.stderr)
"""

# Dies before the client ever reports a session id (the gateway refused the turn).
FAKE_FAIL = """#!/usr/bin/env python3
import sys
print("boom: provider unavailable", file=sys.stderr)
sys.exit(3)
"""

# Announces its session id, emits partial output, then runs on. Like the real
# client it keeps the gateway's verdict for a stop: TERM ends it with 143 (or
# FAKE_STOP_RC: 125 is a stop the gateway did not confirm), and its `--deadline`
# with 124, once "confirmed". FAKE_IGNORE_DEADLINE=1 makes it a client that never
# comes back on its own, which only the shell's backstop ends.
FAKE_HANG = """#!/usr/bin/env python3
import os, signal, sys, time
args = sys.argv[2:]
deadline = float(args[args.index("--deadline") + 1]) if "--deadline" in args else None
print("partial output line", flush=True)
print("session_id: 20260824_111111_hanged", file=sys.stderr, flush=True)
print("still thinking", file=sys.stderr, flush=True)
signal.signal(signal.SIGTERM, lambda *_: sys.exit(int(os.environ.get("FAKE_STOP_RC", "143"))))
if deadline is not None and os.environ.get("FAKE_IGNORE_DEADLINE") != "1":
    time.sleep(max(deadline - time.time(), 0))
    sys.exit(124)
time.sleep(300)
"""

# Replies, but slowly enough that a second invocation overlaps it.
FAKE_SLOW = """#!/usr/bin/env python3
import sys, time
time.sleep(3)
print("REPLY-OK")
print("session_id: 20260824_000000_aaaaaa", file=sys.stderr)
"""


class ResidentSessionTest(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        self.reg = self.root / "reg"
        self.reg.mkdir()
        self.bin = self.root / "bin"
        self.bin.mkdir()
        self.addCleanup(self._tmp.cleanup)

    def fake(self, name: str, body: str) -> Path:
        path = self.bin / name
        # Avoid machine PATH shims delaying the fake CLI past its one-second timeout.
        body = body.replace("#!/usr/bin/env python3", f"#!{sys.executable}")
        path.write_text(body, encoding="utf-8")
        path.chmod(0o755)
        return path

    def environment(self, hermes: str = "ok", **env: str) -> dict:
        binary = {
            "ok": lambda: self.fake("client-ok", FAKE_OK),
            "fail": lambda: self.fake("client-fail", FAKE_FAIL),
            "hang": lambda: self.fake("client-hang", FAKE_HANG),
            "slow": lambda: self.fake("client-slow", FAKE_SLOW),
        }[hermes]()
        return {
            **os.environ,
            "RESIDENT_SESSION_DIR": str(self.reg),
            "HERMES_PYTHON": str(binary),
            "POLL_INTERVAL": "1",
            "KILL_GRACE": "1",
            "LOCK_STALE_AFTER": "2",
            **env,
        }

    def run_script(self, *args: str, hermes: str = "ok", **env: str):
        return subprocess.run(
            [str(SCRIPT), *args],
            env=self.environment(hermes, **env),
            capture_output=True,
            text=True,
        )

    def registry(self, key: str) -> dict:
        return json.loads((self.reg / f"{key}.json").read_text(encoding="utf-8"))

    def log(self, key: str) -> str:
        return (self.reg / f"{key}.log").read_text(encoding="utf-8")

    # --- happy path -----------------------------------------------------

    def test_start_then_send_records_session_and_counts_turns(self) -> None:
        started = self.run_script("start", "k", "--profile", "creator",
                                  "--topic", "t", "-q", "brief")
        self.assertEqual(0, started.returncode, started.stderr)
        self.assertIn("REPLY-OK", started.stdout)

        sent = self.run_script("send", "k", "-q", "next")
        self.assertEqual(0, sent.returncode, sent.stderr)

        entry = self.registry("k")
        self.assertEqual("20260824_000000_aaaaaa", entry["session_id"])
        self.assertEqual("idle", entry["status"])
        self.assertEqual(2, entry["turns"])
        self.assertEqual("creator", entry["profile"])

    def test_prompt_can_come_from_a_file(self) -> None:
        brief = self.root / "brief.txt"
        brief.write_text("goal: ship it\n", encoding="utf-8")
        result = self.run_script("start", "k", "--profile", "writer", "-f", str(brief))
        self.assertEqual(0, result.returncode, result.stderr)
        self.assertIn("goal: ship it", self.log("k"))

    # --- never-established keys ----------------------------------------

    def test_send_on_never_established_key_points_at_start(self) -> None:
        self.run_script("start", "dead", "--profile", "engineer",
                        "-q", "brief", hermes="fail")
        self.assertEqual("", self.registry("dead")["session_id"])

        result = self.run_script("send", "dead", "-q", "anything")
        self.assertNotEqual(0, result.returncode)
        self.assertIn("never established a session", result.stderr)
        self.assertIn("start", result.stderr)

    def test_never_established_key_can_be_restarted(self) -> None:
        self.run_script("start", "dead", "--profile", "engineer",
                        "-q", "brief", hermes="fail")
        created_at = self.registry("dead")["created_at"]

        result = self.run_script("start", "dead", "--profile", "engineer",
                                 "-q", "brief retry")
        self.assertEqual(0, result.returncode, result.stderr)
        self.assertIn("restarting", result.stderr)

        entry = self.registry("dead")
        self.assertEqual("20260824_000000_aaaaaa", entry["session_id"])
        self.assertEqual("idle", entry["status"])
        self.assertEqual(1, entry["restarts"])
        self.assertEqual(created_at, entry["created_at"],
                         "a restart continues the same key, so created_at stands")

    def test_live_key_refuses_start(self) -> None:
        self.run_script("start", "k", "--profile", "creator", "-q", "brief")
        result = self.run_script("start", "k", "--profile", "creator", "-q", "again")
        self.assertNotEqual(0, result.returncode)
        self.assertIn("is live", result.stderr)
        self.assertEqual(1, self.registry("k")["turns"], "the live turn count survives")

    def test_closed_key_starts_a_fresh_session(self) -> None:
        self.run_script("start", "k", "--profile", "creator", "-q", "brief")
        self.run_script("close", "k", "--note", "accepted")

        result = self.run_script("start", "k", "--profile", "creator", "-q", "new work")
        self.assertEqual(0, result.returncode, result.stderr)
        entry = self.registry("k")
        self.assertEqual("idle", entry["status"])
        self.assertEqual("", entry["closed_at"], "a reopened key is not still closed")
        self.assertEqual("", entry["close_note"])

    # --- locking --------------------------------------------------------

    def test_busy_lock_exits_75(self) -> None:
        self.run_script("start", "k", "--profile", "creator", "-q", "brief")
        lock = self.reg / "k.lock"
        lock.mkdir()
        (lock / "pid").write_text(f"{os.getpid()}\n", encoding="utf-8")

        result = self.run_script("send", "k", "-q", "x")
        self.assertEqual(75, result.returncode)
        self.assertIn("in flight", result.stderr)

    def test_stale_lock_from_a_dead_holder_is_reclaimed(self) -> None:
        self.run_script("start", "k", "--profile", "creator", "-q", "brief")
        lock = self.reg / "k.lock"
        lock.mkdir()
        (lock / "pid").write_text("999999\n", encoding="utf-8")
        os.utime(lock, (0, 0))  # far older than LOCK_STALE_AFTER

        result = self.run_script("send", "k", "-q", "x")
        self.assertEqual(0, result.returncode, result.stderr)
        self.assertIn("reclaiming stale lock", result.stderr)
        self.assertFalse(lock.exists(), "the reclaimed lock is released again")

    def test_lock_older_than_the_turn_timeout_is_reclaimed_despite_a_live_pid(self) -> None:
        # Guards pid reuse: no legitimate holder outlives TURN_TIMEOUT, since
        # it hard-kills itself and drops the lock in its trap.
        self.run_script("start", "k", "--profile", "creator", "-q", "brief")
        lock = self.reg / "k.lock"
        lock.mkdir()
        (lock / "pid").write_text(f"{os.getpid()}\n", encoding="utf-8")
        os.utime(lock, (0, 0))

        result = self.run_script("send", "k", "-q", "x", TURN_TIMEOUT="1")
        self.assertEqual(0, result.returncode, result.stderr)
        self.assertIn("reclaiming stale lock", result.stderr)

    def test_two_reclaimers_racing_one_stale_lock_produce_a_single_holder(self) -> None:
        # The reclaim path is rm-then-mkdir shaped, so a concurrent pair must
        # not both conclude they own the key.
        self.run_script("start", "k", "--profile", "creator", "-q", "brief")
        lock = self.reg / "k.lock"
        lock.mkdir()
        (lock / "pid").write_text("999999\n", encoding="utf-8")
        os.utime(lock, (0, 0))

        env = self.environment("slow")
        racers = [
            subprocess.Popen([str(SCRIPT), "send", "k", "-q", "x"], env=env,
                             stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
            for _ in range(2)
        ]
        results = [(p.wait(timeout=60), *p.communicate()) for p in racers]
        codes = sorted(code for code, _, _ in results)
        self.assertEqual([0, 75], codes,
                         "exactly one reclaimer may run the turn; the other waits")
        winner = [out for code, out, _ in results if code == 0][0]
        self.assertIn("REPLY-OK", winner)
        self.assertFalse(lock.exists(), "the winner releases the lock it took")

    def test_restart_is_refused_while_a_turn_is_in_flight(self) -> None:
        (self.reg / "k.json").write_text(json.dumps({
            "key": "k", "profile": "creator", "topic": "", "session_id": "",
            "status": "starting", "created_at": "2026-08-24T15:00:00", "turns": "0",
        }), encoding="utf-8")
        lock = self.reg / "k.lock"
        lock.mkdir()
        (lock / "pid").write_text(f"{os.getpid()}\n", encoding="utf-8")

        result = self.run_script("start", "k", "--profile", "creator", "-q", "brief")
        self.assertEqual(75, result.returncode)
        entry = self.registry("k")
        self.assertEqual("starting", entry["status"],
                         "a refused restart must not overwrite the running turn's entry")
        self.assertEqual("0", entry["turns"])

    # --- timeout --------------------------------------------------------

    def test_inherited_deadline_clamps_both_directions(self) -> None:
        for timeout, inherited in [(30, 2), (1, 30)]:
            with self.subTest(timeout=timeout, inherited=inherited):
                key = f"deadline-{timeout}"
                env = self.environment("hang", TURN_TIMEOUT=str(timeout),
                                       RESIDENT_DEADLINE=str(time.time() + inherited))
                env["PATH"] = f"{Path(sys.executable).parent}:" + env["PATH"]
                proc = subprocess.Popen([str(SCRIPT), "start", key, "--profile", "creator", "-q", "brief"],
                                        env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
                                        start_new_session=True)
                try:
                    _, err = proc.communicate(timeout=8)
                    self.assertEqual(124, proc.returncode, err)
                    self.assertEqual("timeout", self.registry(key)["status"])
                    self.assertIn("TIMEOUT", self.log(key))
                finally:
                    with contextlib.suppress(ProcessLookupError):
                        os.killpg(proc.pid, signal.SIGKILL)
                    proc.communicate()

    def test_int_and_term_preserve_interruption_status_and_logs(self) -> None:
        for sig in [signal.SIGINT, signal.SIGTERM]:
            with self.subTest(signal=sig):
                key = f"interrupt-{sig}"
                env = self.environment("hang", TURN_TIMEOUT="60")
                env["PATH"] = f"{Path(sys.executable).parent}:" + env["PATH"]
                proc = subprocess.Popen([str(SCRIPT), "start", key, "--profile", "creator", "-q", "brief"],
                                        env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
                                        start_new_session=True)
                try:
                    ready = self.reg / (key + ".lock") / "err"
                    until = time.monotonic() + 5
                    while time.monotonic() < until:
                        if ready.exists() and "still thinking" in ready.read_text():
                            break
                        time.sleep(0.02)
                    self.assertTrue(ready.exists() and "still thinking" in ready.read_text())
                    proc.send_signal(sig)
                    _, err = proc.communicate(timeout=5)
                    self.assertEqual(143, proc.returncode, err)
                    self.assertEqual("interrupted", self.registry(key)["status"])
                    self.assertEqual("20260824_111111_hanged", self.registry(key)["session_id"])
                    self.assertIn("INTERRUPTED", self.log(key))
                    self.assertIn("partial output line", self.log(key))
                    self.assertIn("still thinking", self.log(key))
                    self.assertFalse((self.reg / (key + ".lock")).exists())
                finally:
                    with contextlib.suppress(ProcessLookupError):
                        os.killpg(proc.pid, signal.SIGKILL)
                    proc.communicate()

    def test_a_stop_the_client_did_not_confirm_is_unknown_not_interrupted(self) -> None:
        # 143 from the shell is the client's word that the gateway confirmed the
        # stop; a client that answers 125 (or had to be KILLed) gives no such word.
        key = "unconfirmed"
        env = self.environment("hang", TURN_TIMEOUT="60", FAKE_STOP_RC="125")
        env["PATH"] = f"{Path(sys.executable).parent}:" + env["PATH"]
        proc = subprocess.Popen([str(SCRIPT), "start", key, "--profile", "creator", "-q", "brief"],
                                env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
                                start_new_session=True)
        try:
            ready = self.reg / (key + ".lock") / "err"
            until = time.monotonic() + 5
            while time.monotonic() < until and not (ready.exists() and "still thinking" in ready.read_text()):
                time.sleep(0.02)
            proc.send_signal(signal.SIGTERM)
            _, err = proc.communicate(timeout=5)
            self.assertEqual(125, proc.returncode, err)
            self.assertEqual("unknown", self.registry(key)["status"])
            self.assertEqual("20260824_111111_hanged", self.registry(key)["session_id"])
            self.assertIn("INTERRUPTED (unknown; client rc=125)", self.log(key))
            self.assertFalse((self.reg / (key + ".lock")).exists())
        finally:
            with contextlib.suppress(ProcessLookupError):
                os.killpg(proc.pid, signal.SIGKILL)
            proc.communicate()

    def test_a_client_that_never_comes_back_is_killed_past_the_deadline_as_unknown(self) -> None:
        # The client stops its own turn at the deadline; the shell steps in only
        # KILL_GRACE later, and a client it had to KILL confirmed nothing. The
        # wall clock decides, not accumulated poll intervals.
        clock = self.root / "clock"
        sleeps = self.root / "sleeps"
        self.fake("date", f'''#!/usr/bin/env python3
import pathlib, subprocess, sys
clock = pathlib.Path({str(clock)!r})
if sys.argv[1:] == ["+%s"]:
    print(1010 if clock.exists() else 1000)
    clock.touch()
else:
    sys.exit(subprocess.call(["/bin/date", *sys.argv[1:]]))
''')
        self.fake("sleep", f'''#!/usr/bin/env python3
from pathlib import Path
with Path({str(sleeps)!r}).open("a") as stream:
    stream.write("sleep\\n")
''')
        env = self.environment("hang", TURN_TIMEOUT="5", POLL_INTERVAL="1", FAKE_IGNORE_DEADLINE="1")
        env["PATH"] = f"{self.bin}:{Path(sys.executable).parent}:" + env["PATH"]
        proc = subprocess.Popen([str(SCRIPT), "start", "wallclock", "--profile", "creator", "-q", "brief"],
                                env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
                                start_new_session=True)
        try:
            _, err = proc.communicate(timeout=8)
            self.assertEqual(125, proc.returncode, err)
            self.assertIn("not confirmed", err)
            # The clock jumped past deadline + KILL_GRACE at the first look: nothing slept.
            self.assertFalse(sleeps.exists(), sleeps.exists() and sleeps.read_text())
            self.assertEqual("unknown", self.registry("wallclock")["status"])
            self.assertIn("did not confirm the stop", self.log("wallclock"))
        finally:
            with contextlib.suppress(ProcessLookupError):
                os.killpg(proc.pid, signal.SIGKILL)
            proc.communicate()

    def test_default_poll_interval_is_one_second(self) -> None:
        self.assertIn('POLL_INTERVAL="${POLL_INTERVAL:-1}"', SCRIPT.read_text())

    def test_timeout_preserves_diagnostics_and_exits_124(self) -> None:
        # The client gets the deadline (`--deadline`), stops its turn there and
        # exits 124 once the stop is confirmed; the shell records that verdict.
        result = self.run_script("start", "slow", "--profile", "creator", "-q", "brief",
                                 hermes="hang", TURN_TIMEOUT="1")
        self.assertEqual(124, result.returncode, result.stderr)
        self.assertIn("timed out", result.stderr)
        self.assertIn("partial output line", result.stdout, "what the turn had by then is the reply")

        entry = self.registry("slow")
        self.assertEqual("timeout", entry["status"])
        self.assertEqual("20260824_111111_hanged", entry["session_id"],
                         "an id announced before the stop is worth keeping")

        log = self.log("slow")
        self.assertIn("TIMEOUT after 1s", log)
        self.assertIn("partial output line", log)
        self.assertIn("still thinking", log)

    def test_a_timed_out_start_can_be_resumed_when_it_announced_an_id(self) -> None:
        started = self.run_script("start", "slow", "--profile", "creator", "-q", "brief",
                                  hermes="hang", TURN_TIMEOUT="1")
        self.assertEqual(124, started.returncode, started.stderr)
        self.assertEqual("20260824_111111_hanged", self.registry("slow")["session_id"],
                         "an id announced before the stop must survive so resume can use it")

        result = self.run_script("send", "slow", "-q", "still there?")
        self.assertEqual(0, result.returncode, result.stderr)
        self.assertEqual("20260824_111111_hanged", self.registry("slow")["session_id"])

    # --- list -----------------------------------------------------------

    def test_list_hides_closed_by_default_and_sorts_newest_first(self) -> None:
        for key in ("old", "new", "gone"):
            self.run_script("start", key, "--profile", "creator", "-q", "brief")
        self.run_script("close", "gone")
        for key, stamp in (("old", "2026-01-01T00:00:00"), ("new", "2026-08-01T00:00:00")):
            entry = self.registry(key)
            entry["last_turn_at"] = stamp
            (self.reg / f"{key}.json").write_text(json.dumps(entry), encoding="utf-8")

        default = self.run_script("list")
        self.assertEqual(0, default.returncode, default.stderr)
        lines = [line for line in default.stdout.splitlines() if line.strip()]
        self.assertNotIn("gone", default.stdout)
        self.assertLess(lines.index([l for l in lines if l.startswith("new")][0]),
                        lines.index([l for l in lines if l.startswith("old")][0]))
        self.assertIn("1 closed hidden", default.stdout)

        everything = self.run_script("list", "--all")
        self.assertIn("gone", everything.stdout)
        self.assertNotIn("closed hidden", everything.stdout)

    def test_list_reports_an_empty_registry(self) -> None:
        result = self.run_script("list")
        self.assertEqual(0, result.returncode, result.stderr)
        self.assertIn("no open resident sessions", result.stdout)

    def test_list_walks_the_registry_in_one_python_process(self) -> None:
        # The per-key loop cost 23s at 101 keys; guard the shape, not the clock.
        source = SCRIPT.read_text(encoding="utf-8")
        list_block = source.split("  list)", 1)[1].split("    ;;", 1)[0]
        code = [line for line in list_block.splitlines()
                if not line.lstrip().startswith("#")]
        self.assertEqual(1, sum(line.count("python3 ") for line in code))
        self.assertNotIn("for f in", list_block)

    # --- prune ----------------------------------------------------------

    def test_prune_needs_yes_and_then_archives_closed_sessions(self) -> None:
        self.run_script("start", "k", "--profile", "creator", "-q", "brief")
        self.run_script("close", "k", "--note", "accepted")
        entry = self.registry("k")
        entry["closed_at"] = "2026-01-01T00:00:00"
        (self.reg / "k.json").write_text(json.dumps(entry), encoding="utf-8")

        dry = self.run_script("prune")
        self.assertEqual(0, dry.returncode, dry.stderr)
        self.assertIn("re-run with --yes", dry.stdout)
        self.assertTrue((self.reg / "k.json").exists(), "a dry run changes nothing")

        applied = self.run_script("prune", "--yes")
        self.assertEqual(0, applied.returncode, applied.stderr)
        self.assertFalse((self.reg / "k.json").exists())
        self.assertFalse((self.reg / "k.log").exists())
        archived = glob.glob(str(self.reg / "archive" / "k__*.json"))
        self.assertEqual(1, len(archived))
        with gzip.open(glob.glob(str(self.reg / "archive" / "k__*.log.gz"))[0], "rt") as handle:
            self.assertIn("brief", handle.read())

    def test_pruning_a_reused_key_twice_keeps_both_generations(self) -> None:
        # `start` allows reusing a closed key, so the same name can reach the
        # archive more than once. Neither generation may overwrite the other.
        for round_no, (closed_at, brief) in enumerate((
            ("2026-01-01T00:00:00", "first brief"),
            ("2026-02-01T00:00:00", "second brief"),
        )):
            self.run_script("start", "k", "--profile", "creator", "-q", brief)
            self.run_script("close", "k")
            entry = self.registry("k")
            entry["closed_at"] = closed_at
            (self.reg / "k.json").write_text(json.dumps(entry), encoding="utf-8")
            result = self.run_script("prune", "--yes")
            self.assertIn("archived 1 session", result.stdout, f"round {round_no}")

        logs = sorted(glob.glob(str(self.reg / "archive" / "k__*.log.gz")))
        self.assertEqual(2, len(logs), "both archived generations survive")
        briefs = []
        for path in logs:
            with gzip.open(path, "rt") as handle:
                briefs.append(handle.read())
        self.assertTrue(any("first brief" in text for text in briefs))
        self.assertTrue(any("second brief" in text for text in briefs))

    def test_prune_spares_open_sessions_and_recent_closures(self) -> None:
        self.run_script("start", "live", "--profile", "creator", "-q", "brief")
        self.run_script("start", "fresh", "--profile", "creator", "-q", "brief")
        self.run_script("close", "fresh")

        result = self.run_script("prune", "--yes")
        self.assertIn("nothing to prune", result.stdout)
        self.assertEqual(2, len(glob.glob(str(self.reg / "*.json"))))

    def test_prune_rejects_a_non_numeric_window(self) -> None:
        result = self.run_script("prune", "--older-than", "soon")
        self.assertNotEqual(0, result.returncode)
        self.assertIn("number of days", result.stderr)

    # --- argument handling ----------------------------------------------

    def test_invalid_key_is_rejected(self) -> None:
        result = self.run_script("start", "bad key", "--profile", "creator", "-q", "x")
        self.assertNotEqual(0, result.returncode)
        self.assertIn("invalid key", result.stderr)

    def test_unknown_command_is_rejected(self) -> None:
        result = self.run_script("resume", "k")
        self.assertNotEqual(0, result.returncode)
        self.assertIn("unknown command", result.stderr)


class OnlyThePluginRunsTheScriptTest(unittest.TestCase):
    """The specialist-call plugin's runner is the script's one caller. No skill or
    operating contract gives a profile its path or one of its commands."""

    # Its path, one of its commands, or the script named as the means ("via `resident-session.sh`").
    INVOCATION = re.compile(
        r"scripts/resident-session\.sh"
        r"|resident-session\.sh\s+(?:start|send|status|list|close|prune)\b"
        r"|\b(?:via|with|through|using)\s+`?resident-session\.sh"
    )
    # Files that once carried such an instruction; the scan must reach them.
    REQUIRED = ("skills/pipeline/SKILL.md",
                "profiles/assistant/skills/pipeline/references/execute/resident-sessions.md",
                "config.example.yaml", "profiles/assistant/config.example.yaml")

    def instructions(self) -> list[Path]:
        roots = [HERMES_ROOT / "skills", *sorted((HERMES_ROOT / "profiles").glob("*/skills")),
                 *sorted((HERMES_ROOT / "plugins").glob("**/skills"))]
        skills = [path for root in roots for path in sorted(root.rglob("*.md"))
                  if not {"learned", ".archive", "tests"} & set(path.parts)]
        contracts = [HERMES_ROOT / "config.example.yaml", *sorted((HERMES_ROOT / "profiles").glob("*/config.example.yaml"))]
        return skills + contracts

    def test_the_matcher_tells_an_invocation_from_a_prohibition(self) -> None:
        for text in ("**Resident sessions work normally** via `resident-session.sh` (the wrapper",
                     "`~/.hermes/profiles/assistant/scripts/resident-session.sh` (terminal",
                     "resident-session.sh send  <key> (-q \"<msg>\" | -f <file>)"):
            self.assertRegex(text, self.INVOCATION)
        for text in ("(`resident-session.sh`) is run by that plugin alone: never run it from the",
                     "with `hermes -p <profile>` or the resident script."):
            self.assertNotRegex(text, self.INVOCATION)

    def test_no_instruction_names_the_script_as_a_command(self) -> None:
        files = self.instructions()
        scanned = {str(path.relative_to(HERMES_ROOT)) for path in files}
        self.assertLessEqual(set(self.REQUIRED), scanned)
        self.assertTrue(any(name.startswith("plugins/") for name in scanned))
        found = sorted(str(path.relative_to(HERMES_ROOT)) for path in files
                       if self.INVOCATION.search(path.read_text(encoding="utf-8")))
        self.assertEqual([], found)


if __name__ == "__main__":
    unittest.main()
