#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.11"
# dependencies = ["pyyaml>=6,<7"]
# ///
"""Validate the agents' setup: plugins, skills, ownership, memory and what Git holds.

Every run checks the agents of ``hermes/agents/`` and of the private overlay's mirror of it:

- here: the guards every home enables exist as plugins of this tree; every skill a plugin ships is
  registered by it, has its name and holds no link; every skill that the root home or an agent's home
  learned has a frontmatter that names it after its folder; no file of a plugin's skill or of a mandatory
  guard is left untracked;
- ``team_ownership.py``: the ownership table, each agent's configuration and the root home's;
- ``team_skills.py``: each agent's skills and what its ``skill_view`` calls reach;
- ``team_memory.py``: the memory kept in Git;
- ``team_git.py``: what Git holds of the agents' skills.

An untracked file is a warning, and an error with ``--strict-git``.
"""

from __future__ import annotations

import argparse
import ast
import importlib.util
import subprocess
import sys
from pathlib import Path
from typing import Any

try:  # Hermes' YAML 1.1 reader when run on the Hermes test interpreter (no PyYAML there)
    import hermes_yaml as yaml
except ImportError:  # `uv run --script` with the inline PyYAML dependency
    import yaml


def _load_sibling(name: str, filename: str):
    """A module of this directory loaded by path once (``scripts/`` is not a package)."""
    if name not in sys.modules:
        spec = importlib.util.spec_from_file_location(name, Path(__file__).resolve().parent / filename)
        module = importlib.util.module_from_spec(spec)
        sys.modules[name] = module
        spec.loader.exec_module(module)
    return sys.modules[name]


# The readers of skill files that this validator and the team pass (team_skills.py) share.
skill_files = _load_sibling("hermes_skill_files", "skill_files.py")
# The ownership pass's module: what every home must hold is defined there.
team_ownership = _load_sibling("hermes_team_ownership", "team_ownership.py")

HERMES_ROOT = Path(__file__).resolve().parents[1]
REPO_ROOT = HERMES_ROOT.parent
# Where Hermes runs: real directories holding links into this tree, and the
# skills it writes itself (learned/) beside them — never inside the repository.
HERMES_HOME_ROOT = Path.home() / ".hermes"
# The name learned_root takes for the root home, beside the agents' names.
ROOT_PROFILE = "default"
MANDATORY_GUARDS = team_ownership.MANDATORY_GUARDS


def load_yaml(path: Path) -> dict[str, Any]:
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    return data if isinstance(data, dict) else {}


# ── Plugins ─────────────────────────────────────────────────────────────


def validate_plugin_source(errors: list[str]) -> None:
    for name in MANDATORY_GUARDS:
        plugin = HERMES_ROOT / "plugins" / "guards" / name
        manifest = plugin / "plugin.yaml"
        implementation = plugin / "__init__.py"
        if not manifest.is_file():
            errors.append(f"{name} manifest not found: {manifest}")
        elif load_yaml(manifest).get("name") != name:
            errors.append(f"{name} manifest has the wrong name: {manifest}")
        if not implementation.is_file():
            errors.append(f"{name} implementation not found: {implementation}")


def validate_skill(path: Path, expected_name: str, errors: list[str]) -> None:
    data = skill_files.skill_frontmatter(path, errors)
    if data is None:
        return
    if data.get("name") != expected_name:
        errors.append(f"frontmatter name must be {expected_name}: {path}")


def plugin_skill_files(errors: list[str] | None = None) -> dict[str, dict[str, Path]]:
    """``{plugin dir name: {skill: SKILL.md}}`` for skills shipped by the plugins of this tree."""
    return skill_files.plugin_skill_files(HERMES_ROOT / "plugins", errors)


def validate_plugin_skills(errors: list[str]) -> int:
    """Skills a plugin ships must be registered by it; returns how many there are."""
    count = 0
    for plugin, skills in plugin_skill_files(errors).items():
        plugin_dir = next(skills.values().__iter__()).parents[2]
        manifest = plugin_dir / "plugin.yaml"
        if not manifest.is_file():
            errors.append(f"plugin skills without a plugin.yaml: {plugin_dir}")
        elif load_yaml(manifest).get("name") != plugin:
            errors.append(f"plugin.yaml name must be {plugin}: {manifest}")
        registered: set[str] = set()
        init = plugin_dir / "__init__.py"
        if init.is_file():
            for node in ast.walk(ast.parse(init.read_text(encoding="utf-8"))):
                if (
                    isinstance(node, ast.Assign)
                    and any(isinstance(t, ast.Name) and t.id == "SKILLS" for t in node.targets)
                    and isinstance(node.value, ast.Dict)
                ):
                    registered = {
                        key.value for key in node.value.keys
                        if isinstance(key, ast.Constant) and isinstance(key.value, str)
                    }
        else:
            errors.append(f"plugin has no __init__.py: {plugin_dir}")
        for name, path in skills.items():
            count += 1
            validate_skill(path, name, errors)
            if name not in registered:
                errors.append(f"plugin skill is not in the plugin's SKILLS table: {path}")
            for entry in path.parent.rglob("*"):
                if entry.is_symlink():
                    errors.append(f"plugin skill must not contain symlinks: {entry}")
        for name in sorted(registered - skills.keys()):
            errors.append(f"SKILLS names {name} but {plugin_dir}/skills/{name}/SKILL.md is missing")
    return count


# ── Learned skills ──────────────────────────────────────────────────────


def learned_root(profile: str) -> Path:
    """The skills Hermes writes for a profile: in its home, beside the links to this tree."""
    home = HERMES_HOME_ROOT if profile == ROOT_PROFILE else HERMES_HOME_ROOT / "profiles" / profile
    return home / "skills" / "learned"


def learned_skill_files(learned_dir: Path) -> list[Path]:
    """``learned/<name>/SKILL.md`` and ``learned/<category>/<name>/SKILL.md`` —
    ``skill_manage`` nests an optional ``category`` under ``skills.create_dir``."""
    if not learned_dir.is_dir():
        return []
    return sorted(
        path for path in learned_dir.glob("*/SKILL.md")
    ) + sorted(
        path for path in learned_dir.glob("*/*/SKILL.md")
    )


def validate_learned_skills(learned_dir: Path, errors: list[str]) -> dict[str, Path]:
    """Validate every learned skill; return ``{name: path}``."""
    learned: dict[str, Path] = {}
    for path in learned_skill_files(learned_dir):
        name = path.parent.name
        validate_skill(path, name, errors)
        learned[name] = path
    return learned


def validate_learned(errors: list[str]) -> int:
    """The learned skills of the root home and of every agent's home; returns how many there are."""
    configs = team_ownership.agent_configs(team_ownership.default_sources())
    profiles = [ROOT_PROFILE, *sorted({agent for agent, _ in configs})]
    return sum(len(validate_learned_skills(learned_root(profile), errors)) for profile in profiles)


# ── Git ownership ───────────────────────────────────────────────────────


def untracked_managed_files() -> list[str]:
    patterns = [
        "hermes/plugins/**/skills/**",
        *(f"hermes/plugins/guards/{name}/**" for name in MANDATORY_GUARDS),
    ]
    result = subprocess.run(
        ["git", "ls-files", "--others", "--exclude-standard", "--", *patterns],
        cwd=REPO_ROOT,
        check=True,
        capture_output=True,
        text=True,
    )
    return [line for line in result.stdout.splitlines() if line]


# ── The agents ──────────────────────────────────────────────────────────


def validate_team(errors: list[str]) -> tuple[int, int, int, int]:
    """The agents' passes: the ownership table and the configurations (``team_ownership.py``), then every
    agent's skills (``team_skills.py``) and the memory kept in Git (``team_memory.py``). Returns
    ``(agent configurations, capabilities, skills, memory lines)``."""
    agents, capabilities = team_ownership.validate_team(errors)
    skills = _load_sibling("hermes_team_skills", "team_skills.py").validate_team_skills(errors)
    lines = _load_sibling("hermes_team_memory", "team_memory.py").validate_team_memory(errors)
    return agents, capabilities, skills, lines


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--all", action="store_true", help="check everything, which a run without it does too"
    )
    parser.add_argument(
        "--strict-git",
        action="store_true",
        help="fail instead of warn when managed skill files are untracked",
    )
    args = parser.parse_args()

    errors: list[str] = []
    warnings: list[str] = []

    validate_plugin_source(errors)
    plugin_skills = validate_plugin_skills(errors)
    learned = validate_learned(errors)
    team_git = _load_sibling("hermes_team_git", "team_git.py")
    for path in [*untracked_managed_files(), *team_git.validate_team_git(errors)]:
        message = f"managed skill file is untracked: {path}"
        (errors if args.strict_git else warnings).append(message)
    agents, capabilities, team_skills, memory_lines = validate_team(errors)

    for warning in warnings:
        print(f"WARN: {warning}")

    if errors:
        for error in errors:
            print(f"FAIL: {error}")
        return 1

    print(
        f"PASS: plugin skills={plugin_skills}; learned={learned}; team={agents} agents/"
        f"{capabilities} capabilities/{team_skills} skills/{memory_lines} memory lines"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
