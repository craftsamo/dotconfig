"""Tests for verify-work-continuity.py's pure planning/checking functions.
Never invokes the module's own CLI (main/run_plan) for real; subprocess.run
is always monkeypatched here, and no full pipeline run happens in this file.

Three behavioral cases below cannot be proven by any unit assertion and
explicitly require live agent/evidence acceptance at cutover instead:

- original-goal-vs-metaphor: a follow-up turn must be checked
  to still serve the FIRST request's literal goal, not a plausible-sounding
  reinterpretation of it.
- stopped-process-vs-effects: a reconciled "interrupted" conversation's
  actual side effects (files written, calls made) must be checked before
  treating "the process stopped" as "nothing happened".
- latest-saved-version: a resumed/continued turn must be checked against
  the artifact actually persisted on disk, never assumed to be whichever
  version was most recently discussed.
"""

from __future__ import annotations

import importlib.util
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

SCRIPT = Path(__file__).resolve().parents[1] / "verify-work-continuity.py"
SPEC = importlib.util.spec_from_file_location("verify_work_continuity", SCRIPT)
assert SPEC and SPEC.loader
V = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(V)

REAL_PUBLIC_ROOT = SCRIPT.resolve().parents[2]


class CommandPlanTest(unittest.TestCase):
    def setUp(self) -> None:
        self.runtime = Path("/fake/runtime")
        self.private = Path("/fake/private")
        self.python = Path("/fake/pm/test-python")

    def test_exact_scopes_no_dot_no_forbidden(self) -> None:
        plan = V.build_plan(self.runtime, self.private, self.python)
        self.assertEqual(5, len(plan))
        names = [stage["name"] for stage in plan]
        self.assertEqual(
            ["validate-profile-skills --all --strict-git", "cron-sync --check", "webhook-sync --check",
             "public pytest", "runtime pytest"],
            names,
        )
        for sync_stage in plan[1:3]:
            self.assertEqual(["--check"], sync_stage["argv"][2:])  # read-only: never a sync
        public_stage = plan[3]
        runtime_stage = plan[4]
        self.assertEqual(V.PUBLIC_ROOT, public_stage["cwd"])
        self.assertEqual(str(self.private), public_stage["env"]["HERMES_PRIVATE_ROOT"])
        self.assertEqual(list(V.PUBLIC_PYTEST_FILES), [
            a for a in public_stage["argv"] if a.startswith("hermes/")
        ])
        self.assertEqual(list(V.RUNTIME_PYTEST_FILES), [
            a for a in runtime_stage["argv"] if a.startswith("tests/")
        ])
        for stage in plan:
            self.assertNotIn(".", stage["argv"])

    def test_public_stage_runs_the_installed_teams_tests(self) -> None:
        argv = V.build_plan(self.runtime, self.private, self.python)[3]["argv"]
        for name in ("profile_meta", "assistant", "engineer", "writer", "marketer", "researcher", "searcher",
                     "creator"):
            self.assertIn(f"hermes/scripts/tests/test_team_{name}.py", argv)

    def test_checkout_names_are_not_a_command_policy(self) -> None:
        plan = V.build_plan(Path("/tmp/download-cache/runtime"), Path("/tmp/restart-review/private"), self.python)
        self.assertEqual(5, len(plan))

    def test_env_prefix(self) -> None:
        env = V.build_env(self.runtime, self.python)
        self.assertEqual(str(self.runtime), env["PYTHONPATH"])
        self.assertEqual("1", env["PYTHONDONTWRITEBYTECODE"])
        self.assertEqual(str(self.python), env["UV_PYTHON"])
        self.assertEqual("1", env["UV_OFFLINE"])
        self.assertEqual(str(V.PUBLIC_ROOT), env["HERMES_PUBLIC_ROOT"])


class PreflightFailureTest(unittest.TestCase):
    def setUp(self) -> None:
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        root = Path(directory.name)
        self.private = root / "private"
        self.private.mkdir()
        self.other_private = root / "other-private"
        self.other_private.mkdir()
        self.home = root / "home"
        live_private = self.home / V.LIVE_PRIVATE_ROOT
        live_private.parent.mkdir(parents=True)
        live_private.symlink_to(self.private)
        patcher = patch.object(Path, "home", return_value=self.home)
        patcher.start()
        self.addCleanup(patcher.stop)

    def test_runtime_absent_fails_descriptively(self) -> None:
        with self.assertRaisesRegex(V.ContinuityError, "no test interpreter|python not found"):
            V.check_runtime(Path("/definitely/not/a/real/runtime"))

    def test_candidate_pair_mismatch_fails_descriptively(self) -> None:
        # The home boundary selects a different pair.
        with patch.object(Path, "home", return_value=Path("/fake/home/for/mismatch")):
            with self.assertRaisesRegex(V.ContinuityError, "unpaired candidate"):
                V.check_candidate_pairing(self.private)

    def test_candidate_pair_matches_in_isolation(self) -> None:
        V.check_candidate_pairing(self.private)

    def test_candidate_pair_wrong_private_root_fails_descriptively(self) -> None:
        with self.assertRaisesRegex(V.ContinuityError, "unpaired candidate"):
            V.check_candidate_pairing(self.other_private)
        with self.assertRaisesRegex(V.ContinuityError, "missing --private checkout"):
            V.check_candidate_pairing(Path("/some/other/private/root"))

    def test_missing_declared_public_file_fails(self) -> None:
        with self.assertRaisesRegex(V.ContinuityError, "declared test file missing"):
            V.check_files_exist(REAL_PUBLIC_ROOT, ("hermes/scripts/tests/test_does_not_exist_at_all.py",))


class MockedRunPropagationTest(unittest.TestCase):
    def test_first_stage_failure_stops_remaining_stages(self) -> None:
        plan = V.build_plan(Path("/fake/runtime"), Path("/fake/private"), Path("/fake/pm/test-python"))
        calls = []

        def fake_run(argv, **kwargs):
            calls.append(argv)
            raise __import__("subprocess").CalledProcessError(1, argv)

        with patch.object(V.subprocess, "run", side_effect=fake_run):
            with self.assertRaises(V.subprocess.CalledProcessError):
                V.run_plan(plan)
        self.assertEqual(1, len(calls))  # never reached stage 2, 3 or 4


class DeclaredFilesReallyExistTest(unittest.TestCase):
    """Guards against a fabricated file name in either list: real existence,
    not a git-subject/commit-message presence check."""

    def test_public_pytest_files_exist_on_disk(self) -> None:
        for rel in V.PUBLIC_PYTEST_FILES:
            self.assertTrue((REAL_PUBLIC_ROOT / rel).is_file(), rel)

    def test_runtime_pytest_files_exist_on_disk(self) -> None:
        import hermes_constants
        runtime = Path(hermes_constants.__file__).resolve().parent
        # The list mixes tests the patches added with tests upstream also has, so a stock
        # runtime holds some of them: only the patched `local` branch is held to all.
        import subprocess

        try:
            branch = subprocess.run(["git", "-C", str(runtime), "symbolic-ref", "--short", "-q", "HEAD"],
                                    capture_output=True, text=True, timeout=30).stdout.strip()
        except (OSError, subprocess.SubprocessError):
            branch = ""
        if branch != "local":
            self.skipTest(f"{runtime} is not the patched `local` branch (HEAD: {branch or 'none'})")
        for rel in V.RUNTIME_PYTEST_FILES:
            self.assertTrue((runtime / rel).is_file(), rel)


if __name__ == "__main__":
    unittest.main()
