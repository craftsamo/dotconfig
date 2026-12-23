"""source_tree — the one setting that says where the agent team's sources live.

The live profiles are ``hermes/profiles/<agent>/``; the team the rebuild builds
is ``hermes/agents/<agent>/`` (``hermes/agents/build.md`` "The tree"). The
validator's team pass and its tests reach the team tree only through ``TEAM``
and the helpers below, so no path spells the directory name. The team's sources
stay in ``hermes/agents/``: the switch changes ``hermes/installed-tree``, the
tree the installers build the Hermes homes from. #917 then removes
``hermes/profiles/`` and the validator's legacy pass, which checks it with the
Assistant-specific rules. Until then the two trees are checked apart and the
legacy rules stay as they are.

The private overlay mirrors the layout: its ``hermes/`` root holds the same
``<TEAM>/`` directory. It is the checkout ``HERMES_PRIVATE_ROOT`` names (the
variable the Assistant pipeline tests use), else the sibling ghq checkout the
real ``config.yaml`` files name; one that does not exist is not present, never
an error, so a worktree without the overlay still passes.

Loaded by path (``scripts/`` is not a package): ``validate-profile-skills.py``,
``team_ownership.py`` and the tests do it with ``importlib``.
"""

from __future__ import annotations

import os
from pathlib import Path

LIVE = "profiles"
TEAM = "agents"

OWNERSHIP_FILE = "ownership.yaml"
STATE_MAP_FILE = "state-map.yaml"
OVERLAY_ENV = "HERMES_PRIVATE_ROOT"
DEFAULT_OVERLAY = Path.home() / "ghq" / "github.com" / "craftsamo" / "private-dotconfig"


def hermes_root() -> Path:
    """The public ``hermes/`` directory, from this file's location."""
    return Path(__file__).resolve().parents[1]


def live_dir(hermes: Path | None = None) -> Path:
    """The live profiles' directory under a ``hermes/`` root (this one by default)."""
    return (hermes or hermes_root()) / LIVE


def team_dir(hermes: Path | None = None) -> Path:
    """The team's directory under a ``hermes/`` root: the public one, or the overlay's."""
    return (hermes or hermes_root()) / TEAM


def team_table(hermes: Path | None = None) -> Path:
    """The ownership table under a ``hermes/`` root; the overlay's holds its own rows."""
    return team_dir(hermes) / OWNERSHIP_FILE


def team_state_map(hermes: Path | None = None) -> Path:
    """The state map under a ``hermes/`` root; the overlay's fills the rows that name it."""
    return team_dir(hermes) / STATE_MAP_FILE


def overlay_root() -> Path | None:
    """The overlay checkout: ``HERMES_PRIVATE_ROOT`` when set, else the default; None when absent."""
    named = os.environ.get(OVERLAY_ENV)
    root = Path(named).expanduser() if named else DEFAULT_OVERLAY
    return root if root.is_dir() else None


def overlay_hermes_root() -> Path | None:
    """The overlay's ``hermes/`` directory, or None when the overlay is not present."""
    root = overlay_root()
    return root / "hermes" if root is not None and (root / "hermes").is_dir() else None
