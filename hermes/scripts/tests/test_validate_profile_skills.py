from __future__ import annotations

import importlib.util
import os
import subprocess
import sys
import unittest
from pathlib import Path
from unittest import mock

import pytest


SCRIPT = Path(__file__).resolve().parents[1] / "validate-profile-skills.py"
SPEC = importlib.util.spec_from_file_location("validate_profile_skills", SCRIPT)
assert SPEC and SPEC.loader
VALIDATOR = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(VALIDATOR)

PASS_LINE = "PASS: plugin skills=2; learned=3; team=4 agents/5 capabilities/6 skills/7 memory lines"


def write(path: Path, text: str) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


def skill(directory: Path, name: str | None = None) -> Path:
    return write(directory / "SKILL.md", f"---\nname: {name or directory.name}\ndescription: x\n---\n")


@pytest.fixture
def homes(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """A home root of its own and a tree that holds one agent, ``example``, without an overlay."""
    home = tmp_path / ".hermes"
    sources = VALIDATOR.team_ownership.Sources(tmp_path / "hermes", None)
    write(VALIDATOR.team_ownership.source_tree.team_dir(sources.hermes) / "example" / "config.example.yaml", "{}\n")
    monkeypatch.setattr(VALIDATOR, "HERMES_HOME_ROOT", home)
    monkeypatch.setattr(VALIDATOR.team_ownership, "default_sources", lambda: sources)
    return home


@pytest.mark.parametrize("learned", ["skills/learned", "profiles/example/skills/learned"])
def test_a_learned_skill_may_sit_in_a_category(homes: Path, learned: str) -> None:
    skill(homes / learned / "flat")
    skill(homes / learned / "research" / "nested")
    errors: list[str] = []
    assert VALIDATOR.validate_learned(errors) == 2
    assert errors == []


@pytest.mark.parametrize("learned", ["skills/learned", "profiles/example/skills/learned"])
def test_a_learned_skill_is_named_after_its_folder(homes: Path, learned: str) -> None:
    path = skill(homes / learned / "research" / "nested", name="other")
    errors: list[str] = []
    VALIDATOR.validate_learned(errors)
    assert errors == [f"frontmatter name must be nested: {path}"]


def test_the_guards_of_this_tree_are_plugins() -> None:
    errors: list[str] = []
    VALIDATOR.validate_plugin_source(errors)
    assert errors == []


def test_a_guard_without_its_sources_is_refused(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(VALIDATOR, "HERMES_ROOT", tmp_path)
    first, second = VALIDATOR.MANDATORY_GUARDS
    guards = tmp_path / "plugins" / "guards"
    write(guards / second / "plugin.yaml", "name: other\n")
    write(guards / second / "__init__.py", "")
    errors: list[str] = []
    VALIDATOR.validate_plugin_source(errors)
    assert errors == [
        f"{first} manifest not found: {guards / first / 'plugin.yaml'}",
        f"{first} implementation not found: {guards / first / '__init__.py'}",
        f"{second} manifest has the wrong name: {guards / second / 'plugin.yaml'}",
    ]


@pytest.fixture
def stages(monkeypatch: pytest.MonkeyPatch) -> None:
    """Every pass of ``main`` but the untracked files answers with a count of its own and no error."""
    for name, value in (
        ("validate_plugin_source", None),
        ("validate_plugin_skills", 2),
        ("validate_learned", 3),
        ("validate_team", (4, 5, 6, 7)),
    ):
        monkeypatch.setattr(VALIDATOR, name, mock.Mock(return_value=value))
    team_git = VALIDATOR._load_sibling("hermes_team_git", "team_git.py")
    monkeypatch.setattr(team_git, "validate_team_git", mock.Mock(return_value=[]))


def run_main(monkeypatch: pytest.MonkeyPatch, *args: str) -> int:
    monkeypatch.setattr(sys, "argv", [SCRIPT.name, *args])
    return VALIDATOR.main()


def test_an_untracked_plugin_skill_file_fails_only_a_strict_run(
    stages: None, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    subprocess.run(["git", "init", "-q", str(tmp_path)], check=True)
    relative = "hermes/plugins/sample-group/sample/skills/read/SKILL.md"
    write(tmp_path / relative, "# Read\n")
    monkeypatch.setattr(VALIDATOR, "REPO_ROOT", tmp_path)
    assert run_main(monkeypatch) == 0
    assert capsys.readouterr().out.splitlines() == [f"WARN: managed skill file is untracked: {relative}", PASS_LINE]
    assert run_main(monkeypatch, "--strict-git") == 1
    assert capsys.readouterr().out.splitlines() == [f"FAIL: managed skill file is untracked: {relative}"]


@pytest.mark.parametrize("args", [(), ("--all",)])
def test_a_run_checks_everything_with_or_without_all(
    stages: None, args: tuple[str, ...], monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr(VALIDATOR, "untracked_managed_files", lambda: [])
    assert run_main(monkeypatch, *args) == 0
    assert capsys.readouterr().out.splitlines() == [PASS_LINE]
    for stage in (VALIDATOR.validate_plugin_skills, VALIDATOR.validate_learned, VALIDATOR.validate_team):
        stage.assert_called_once()


def test_an_unknown_argument_is_refused(monkeypatch: pytest.MonkeyPatch) -> None:
    with pytest.raises(SystemExit) as refused:
        run_main(monkeypatch, "assistant")
    assert refused.value.code == 2


def test_the_real_tree_passes() -> None:
    if VALIDATOR.team_ownership.source_tree.overlay_root() is None:
        pytest.skip("deployment-only: private overlay is absent")
    # Invoke via sys.executable, not the script's `uv run --script` shebang:
    # this pins the actual provisioned interpreter running the test itself,
    # instead of letting uv/mise resolve one under a possibly-faked HOME.
    result = subprocess.run(
        [sys.executable, str(SCRIPT), "--all"],
        capture_output=True,
        text=True,
        check=False,
        timeout=60,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    assert "PASS:" in result.stdout
    assert "team=" in result.stdout


class ContinuityCandidateEnvironmentTest(unittest.TestCase):
    def test_continuity_plan_selects_explicit_private_candidate(self) -> None:
        spec = importlib.util.spec_from_file_location(
            "verify_work_continuity_candidate", SCRIPT.with_name("verify-work-continuity.py")
        )
        assert spec and spec.loader
        continuity = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(continuity)
        private = Path("/candidate/private")
        runtime = Path("/candidate/runtime")
        for inherited in ({}, {"HERMES_PRIVATE_ROOT": "/wrong/private"}):
            with self.subTest(inherited=inherited), mock.patch.dict(os.environ, inherited, clear=True):
                plan = continuity.build_plan(runtime, private, Path("/fake/pm/test-python"))
                for stage in plan:
                    self.assertEqual(str(private), stage["env"]["HERMES_PRIVATE_ROOT"])
                    self.assertEqual(str(SCRIPT.parents[2]), stage["env"]["HERMES_PUBLIC_ROOT"])
