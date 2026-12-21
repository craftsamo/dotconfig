"""team_plugins — which third-party packages the staging root installs, and whether they are in place.

The staging installer (``staging-root.sh``) installs the packages that the agents' seeded configurations
enable or name as a model provider (``team_ownership.staged_plugins``) through the live checkout's ``external-plugins.py``, which
installs the live checkout's pins. This module answers the two questions around that call:

  * ``plan``     which of the selected packages the live installer would install at the candidate's pin
                 (``install``) and which it would install at another one (``differs``);
  * ``blocked``  which ``(agent, package)`` pairs have a package that is not in place at its pin in a
                 root's ``plugins/``, so that agent is given no home in this run.

A package is in place when ``external-plugins.py``'s own status check says ``ok`` (its metadata record is
pinned at the manifest's commit and the installed checkout's HEAD agrees) and it is a real directory in a
real ``plugins/`` directory: a link is no install.

Loaded by path from ``team-profile-meta.py`` and the tests (``scripts/`` is not a package).
"""

from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path
from typing import Any


def _load_sibling(name: str, filename: str):
    if name not in sys.modules:
        spec = importlib.util.spec_from_file_location(name, Path(__file__).resolve().parent / filename)
        module = importlib.util.module_from_spec(spec)
        sys.modules[name] = module
        spec.loader.exec_module(module)
    return sys.modules[name]


team = _load_sibling("hermes_team_ownership", "team_ownership.py")
external = _load_sibling("hermes_external_plugins", "external-plugins.py")

INSTALL = "install"
DIFFERS = "differs"
# What decides the bytes the installer fetches; the entry's other keys (skills, requires, npm) do not.
PIN_FIELDS = ("repo", "version", "commit", "subdir")


def read_manifests(paths: list[str], errors: list[str]) -> dict[str, dict[str, Any]]:
    """The entries of the manifests (JSON objects keyed by plugin name), in file order; a name in two is an error."""
    entries: dict[str, dict[str, Any]] = {}
    for raw in paths:
        path = Path(raw).expanduser()
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError) as exc:
            errors.append(f"plugin manifest cannot be read ({type(exc).__name__}): {path}")
            continue
        if not isinstance(data, dict):
            errors.append(f"plugin manifest must be an object keyed by plugin name: {path}")
            continue
        for name, entry in data.items():
            if name in entries:
                errors.append(f"{name} is in two plugin manifests: {path}")
            else:
                entries[name] = entry if isinstance(entry, dict) else {}
    return entries


def _pin(entry: dict[str, Any]) -> tuple[Any, ...]:
    return tuple(entry.get(field) for field in PIN_FIELDS)


def plan(
    sources: team.Sources, staged: list[str], manifests: list[str], live_manifest: str, errors: list[str]
) -> list[tuple[str, str]]:
    """``(INSTALL | DIFFERS, name)`` for each package a staged agent enables, in manifest order.

    ``manifests`` is the candidate's tracked manifest, then its private one. The live installer reads its
    own tracked manifest and the root's ``local.json``, which is the candidate's private manifest: only a
    tracked name can carry another pin, and it does when the live manifest does not hold the same entry.
    """
    entries = read_manifests(manifests, errors)
    tracked = set(read_manifests(manifests[:1], []))
    selected = team.staged_plugins(sources, staged, list(entries), errors)
    if errors:
        return []
    live = read_manifests([live_manifest], errors) if tracked & set(selected) else {}
    if errors:
        return []
    return [
        (DIFFERS if name in tracked and _pin(entries[name]) != _pin(live.get(name, {})) else INSTALL, name)
        for name in selected
    ]


def in_place(home: Path, entries: dict[str, dict[str, Any]]) -> set[str]:
    """The packages of ``entries`` installed at their pin in ``home``'s ``plugins/``."""
    plugins = home / "plugins"
    if plugins.is_symlink() or not plugins.is_dir():
        return set()
    status = external.collect_status({n: e for n, e in entries.items() if isinstance(e.get("commit"), str)}, home)
    return {
        name
        for name, state in status.items()
        if state == external.OK and (plugins / name).is_dir() and not (plugins / name).is_symlink()
    }


def blocked(
    sources: team.Sources, staged: list[str], manifests: list[str], home: Path, assume: list[str], errors: list[str]
) -> list[tuple[str, str]]:
    """``(agent, name)`` for each package an agent's seeded configuration enables that is not in place.

    ``assume`` names packages counted as in place (a dry run, where the install is only planned).
    """
    entries = read_manifests(manifests, errors)
    if errors:
        return []
    present = in_place(home, entries) | set(assume)
    pairs: list[tuple[str, str]] = []
    for agent in staged:
        for name in team.staged_plugins(sources, [agent], list(entries), errors):
            if name not in present:
                pairs.append((agent, name))
    return [] if errors else pairs
