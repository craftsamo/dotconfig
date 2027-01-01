"""source_tree — the one setting that says where the agents' sources live.

The agents' sources are ``hermes/agents/<agent>/`` (``hermes/agents/build.md``
"The tree") and the private overlay's mirror of it: its ``hermes/`` root holds
the same ``<TEAM>/`` directory. The scripts and the tests reach both through
``TEAM`` and the helpers below, so no path spells the directory name.

The overlay is the checkout ``HERMES_PRIVATE_ROOT`` names, else the sibling ghq
checkout the real ``config.yaml`` files name; one that does not exist is not
present, never an error, so a worktree without the overlay still passes.

Loaded by path (``scripts/`` is not a package): the scripts and the tests do it
with ``importlib``.
"""

from __future__ import annotations

import os
from pathlib import Path

TEAM = "agents"

OWNERSHIP_FILE = "ownership.yaml"
OVERLAY_ENV = "HERMES_PRIVATE_ROOT"
DEFAULT_OVERLAY = Path.home() / "ghq" / "github.com" / "craftsamo" / "private-dotconfig"


def hermes_root() -> Path:
    """The public ``hermes/`` directory, from this file's location."""
    return Path(__file__).resolve().parents[1]


def team_dir(hermes: Path | None = None) -> Path:
    """The team's directory under a ``hermes/`` root: the public one, or the overlay's."""
    return (hermes or hermes_root()) / TEAM


def team_table(hermes: Path | None = None) -> Path:
    """The ownership table under a ``hermes/`` root; the overlay's holds its own rows."""
    return team_dir(hermes) / OWNERSHIP_FILE


def overlay_root() -> Path | None:
    """The overlay checkout: ``HERMES_PRIVATE_ROOT`` when set, else the default; None when absent."""
    named = os.environ.get(OVERLAY_ENV)
    root = Path(named).expanduser() if named else DEFAULT_OVERLAY
    return root if root.is_dir() else None


def overlay_hermes_root() -> Path | None:
    """The overlay's ``hermes/`` directory, or None when the overlay is not present."""
    root = overlay_root()
    return root / "hermes" if root is not None and (root / "hermes").is_dir() else None
