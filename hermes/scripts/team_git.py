"""team_git — check what Git holds of the skills of the team's tree.

An agent's skills are ``<agent>/skills/`` under the team directory (``source_tree.team_dir``) of the public
tree and of the private overlay, each a Git repository of its own. The tracked ones reach every checkout;
what an agent writes itself goes to ``skills/learned/`` of its runtime home and stays out of Git. This pass
checks:

- no ignore rule covers a skill file outside ``learned/``, tracked or not: the next file beside it would be
  left out of the repository without a word;
- Git tracks nothing below ``learned/``;
- no runtime home, an agent's or the root one, keeps its learned skills inside either repository (a link into a
  checkout), where what is written there would be published or lost with the checkout.

A skill file that Git neither tracks nor ignores is returned rather than reported: new work that is not
committed yet is no error unless the caller says so (``--strict-git``).

Loaded by path from ``validate-profile-skills.py`` and the tests (``scripts/`` is not a package).
"""

from __future__ import annotations

import importlib.util
import os
import subprocess
import sys
from pathlib import Path


def _load_sibling(name: str, filename: str):
    if name not in sys.modules:
        spec = importlib.util.spec_from_file_location(name, Path(__file__).resolve().parent / filename)
        module = importlib.util.module_from_spec(spec)
        sys.modules[name] = module
        spec.loader.exec_module(module)
    return sys.modules[name]


skill_files = _load_sibling("hermes_skill_files", "skill_files.py")
team = _load_sibling("hermes_team_ownership", "team_ownership.py")
source_tree = team.source_tree

SKILLS_DIR = "skills"
LEARNED_DIR = "learned"


class GitError(Exception):
    """A git command that gave no answer; the text is the first line of what it said."""


def _git(root: Path, args: list[str], paths: list[str] | None = None, answered: tuple[int, ...] = (0,)) -> set[str]:
    """The NUL-separated output of ``git <args>`` run in ``root``; ``paths`` are written to its input."""
    stdin = b"".join(os.fsencode(path) + b"\0" for path in paths or ())
    try:
        done = subprocess.run(["git", *args], cwd=root, input=stdin, capture_output=True, check=False)
    except OSError as exc:
        raise GitError(str(exc)) from exc
    if done.returncode not in answered:
        lines = os.fsdecode(done.stderr).strip().splitlines()
        raise GitError(lines[0] if lines else f"exit {done.returncode}")
    return {os.fsdecode(path) for path in done.stdout.split(b"\0") if path}


def _agent_dirs(root: Path) -> list[Path]:
    directory = source_tree.team_dir(root)
    if not directory.is_dir():
        return []
    return sorted(child for child in directory.iterdir() if child.is_dir() and skill_files.is_visible((child.name,)))


def _managed_files(skills: Path) -> list[Path]:
    """The regular files below ``skills`` that a checkout is to hold: not the learned ones; no link is followed."""
    found: list[Path] = []
    if skills.is_symlink():
        return found
    for directory, dirnames, filenames in os.walk(skills):
        base = Path(directory)
        dirnames[:] = [
            name
            for name in dirnames
            if skill_files.is_visible((name,)) and not (base == skills and name == LEARNED_DIR)
        ]
        found.extend(
            base / name
            for name in filenames
            if skill_files.is_visible((name,)) and (base / name).is_file() and not (base / name).is_symlink()
        )
    return found


def _check_repository(root: Path, agents: list[Path], errors: list[str]) -> list[str]:
    """The skills of one ``hermes/`` root; returns the files Git neither tracks nor ignores."""
    # Relative to ``root``, which is how git is given them and gives them back.
    skills = {
        agent.name: (agent / SKILLS_DIR).relative_to(root)
        for agent in agents
        if (agent / SKILLS_DIR).is_dir()
    }
    if not skills:
        return []
    managed = {
        path.relative_to(root).as_posix(): agent
        for agent, directory in skills.items()
        for path in _managed_files(root / directory)
    }
    try:
        tracked = _git(root, ["ls-files", "-z", "--", *(directory.as_posix() for directory in skills.values())])
        ignored = (
            # Exit 1 says that none of the paths is ignored.
            _git(root, ["check-ignore", "--no-index", "--stdin", "-z"], list(managed), answered=(0, 1))
            if managed
            else set()
        )
    except GitError as exc:
        errors.append(f"git cannot tell what it holds of {root}: {exc}")
        return []
    for path in sorted(ignored):
        errors.append(f"agent {managed[path]}: skill file is gitignored: {root / path}")
    for agent, directory in skills.items():
        learned = f"{(directory / LEARNED_DIR).as_posix()}/"
        for path in sorted(tracked):
            if path.startswith(learned):
                errors.append(f"agent {agent}: learned skill file must not be tracked: {root / path}")
    return [str(root / path) for path in managed.keys() - tracked - ignored]


def validate_team_git(
    errors: list[str], sources: team.Sources | None = None, homes: Path | None = None
) -> list[str]:
    """The Git pass: both ``hermes/`` roots, then where each home keeps its learned skills.

    ``homes`` holds the agents' runtime homes, and the root home holds it. Returns the skill files outside ``learned/`` that Git neither
    tracks nor ignores, as absolute paths, sorted.
    """
    sources = sources or team.default_sources()
    homes = homes or Path.home() / ".hermes" / "profiles"
    roots = [root.absolute() for root in (sources.hermes, sources.overlay) if root is not None and root.is_dir()]
    untracked: list[str] = []
    names: set[str] = set()
    for root in roots:
        agents = _agent_dirs(root)
        names.update(agent.name for agent in agents)
        untracked.extend(_check_repository(root, agents, errors))

    repositories = [root.parent.resolve() for root in roots]
    for owner, home in [("the root home", homes.parent), *((f"agent {name}", homes / name) for name in sorted(names))]:
        learned = home / SKILLS_DIR / LEARNED_DIR
        if any(learned.resolve().is_relative_to(repository) for repository in repositories):
            errors.append(f"{owner}: learned skills must lie outside the repositories: {learned}")
    return sorted(untracked)
