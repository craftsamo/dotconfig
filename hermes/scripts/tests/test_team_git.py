"""The Git pass: what Git holds of the skills of the team tree, in real temporary repositories."""

from __future__ import annotations

import importlib.util
import subprocess
import sys
from pathlib import Path

import pytest

SCRIPTS = Path(__file__).resolve().parents[1]


def load(name: str, filename: str):
    if name not in sys.modules:
        spec = importlib.util.spec_from_file_location(name, SCRIPTS / filename)
        assert spec and spec.loader
        module = importlib.util.module_from_spec(spec)
        sys.modules[name] = module
        spec.loader.exec_module(module)
    return sys.modules[name]


team_git = load("hermes_team_git", "team_git.py")
team = team_git.team
source_tree = team_git.source_tree


@pytest.fixture(autouse=True)
def no_user_git_config(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", "/dev/null")
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")


def git(repository: Path, *args: str) -> None:
    identity = ["-c", "user.name=test", "-c", "user.email=test@example.invalid"]
    subprocess.run(["git", *identity, *args], cwd=repository, check=True, capture_output=True)


def write(path: Path, text: str = "text\n") -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


def commit(repository: Path, *paths: Path) -> None:
    git(repository, "add", "--force", "--", *(str(path) for path in paths))
    git(repository, "commit", "-m", "files")


def repository(path: Path, ignored: str = "*.log\n__pycache__/\n") -> Path:
    """A new repository with a ``hermes/`` directory; returns that directory."""
    hermes = path / "hermes"
    hermes.mkdir(parents=True)
    git(path, "init")
    write(path / ".gitignore", ignored)
    return hermes


def skill(hermes: Path, agent: str, relative: str) -> Path:
    return write(source_tree.team_dir(hermes) / agent / "skills" / relative)


@pytest.fixture
def sources(tmp_path: Path):
    return team.Sources(repository(tmp_path / "public"), repository(tmp_path / "overlay"))


def check(sources, tmp_path: Path) -> tuple[list[str], list[str]]:
    errors: list[str] = []
    untracked = team_git.validate_team_git(errors, sources, tmp_path / "homes")
    return errors, untracked


def test_committed_skills_pass(sources, tmp_path: Path) -> None:
    for hermes in sources:
        commit(hermes.parent, skill(hermes, "example", "a/SKILL.md"))
    assert check(sources, tmp_path) == ([], [])


@pytest.mark.parametrize("tracked", [False, True])
def test_a_skill_file_that_a_rule_covers_is_refused(sources, tmp_path: Path, tracked: bool) -> None:
    path = skill(sources.hermes, "example", "a/run.log")
    if tracked:
        commit(sources.hermes.parent, path)
    assert check(sources, tmp_path) == ([f"agent example: skill file is gitignored: {path}"], [])


def test_caches_and_hidden_entries_are_not_reported(sources, tmp_path: Path) -> None:
    skill(sources.hermes, "example", "a/__pycache__/run.pyc")
    skill(sources.hermes, "example", "a/.hidden")
    assert check(sources, tmp_path) == ([], [])


def test_a_tracked_learned_file_is_refused(sources, tmp_path: Path) -> None:
    path = skill(sources.overlay, "example", "learned/a/SKILL.md")
    commit(sources.overlay.parent, path)
    assert check(sources, tmp_path) == ([f"agent example: learned skill file must not be tracked: {path}"], [])


def test_an_untracked_learned_file_is_neither_refused_nor_returned(sources, tmp_path: Path) -> None:
    skill(sources.hermes, "example", "learned/a/SKILL.md")
    assert check(sources, tmp_path) == ([], [])


def test_an_untracked_skill_file_of_either_repository_is_returned(sources, tmp_path: Path) -> None:
    paths = [skill(sources.hermes, "example", "a/SKILL.md"), skill(sources.overlay, "other", "b/references/c.md")]
    assert check(sources, tmp_path) == ([], sorted(map(str, paths)))


@pytest.mark.parametrize("side", ["hermes", "overlay"])
def test_learned_skills_that_a_home_keeps_in_a_repository_are_refused(sources, tmp_path: Path, side: str) -> None:
    (source_tree.team_dir(sources.hermes) / "example").mkdir(parents=True)
    target = getattr(sources, side).parent / "kept"
    target.mkdir()
    learned = tmp_path / "homes" / "example" / "skills" / "learned"
    learned.parent.mkdir(parents=True)
    learned.symlink_to(target)
    expected = f"agent example: learned skills must lie outside the repositories: {learned}"
    assert check(sources, tmp_path) == ([expected], [])


def test_the_root_homes_learned_skills_are_held_to_it_too(sources, tmp_path: Path) -> None:
    learned = tmp_path / "skills" / "learned"
    learned.parent.mkdir()
    learned.symlink_to(sources.hermes.parent, target_is_directory=True)
    expected = f"the root home: learned skills must lie outside the repositories: {learned}"
    assert check(sources, tmp_path) == ([expected], [])


def test_learned_skills_in_a_home_of_their_own_pass(sources, tmp_path: Path) -> None:
    (source_tree.team_dir(sources.hermes) / "example").mkdir(parents=True)
    (tmp_path / "homes" / "example" / "skills" / "learned").mkdir(parents=True)
    assert check(sources, tmp_path) == ([], [])


def test_a_root_that_is_no_repository_gives_one_error(tmp_path: Path) -> None:
    plain = tmp_path / "plain" / "hermes"
    skill(plain, "example", "a/SKILL.md")
    skill(plain, "other", "b/SKILL.md")
    overlay = repository(tmp_path / "overlay")
    path = skill(overlay, "example", "c/SKILL.md")
    errors, untracked = check(team.Sources(plain, overlay), tmp_path)
    assert len(errors) == 1 and str(plain) in errors[0] and "not a git repository" in errors[0], errors
    assert untracked == [str(path)]


def test_a_tree_without_skills_starts_no_git(sources, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    for hermes in sources:
        write(source_tree.team_dir(hermes) / "example" / "config.yaml")

    def refuse(*args, **kwargs):
        raise AssertionError("git was started")

    monkeypatch.setattr(subprocess, "run", refuse)
    assert check(sources, tmp_path) == ([], [])


def test_the_real_tree_passes() -> None:
    errors: list[str] = []
    team_git.validate_team_git(errors)
    assert errors == []
