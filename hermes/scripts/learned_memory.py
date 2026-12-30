"""learned_memory — what the agents of a Hermes root learned by themselves, and the room each file has left.

An agent writes ``memories/MEMORY.md`` and ``memories/USER.md`` of its own home (docs/ops/memory.md). This module
only reads them, entry by entry as the runtime does; a change goes through the runtime's own store, which holds the
lock the agent's writes take.

Loaded by path from ``memory-review.py``, ``pending-writes.py`` and the tests (``scripts/`` is not a package).
"""

from __future__ import annotations

from pathlib import Path
from typing import Any, NamedTuple

import hermes_yaml as yaml

ROOT_PROFILE = "default"
# How the runtime joins the entries of a file (``tools/memory_tool_store.py``).
DELIMITER = "\n§\n"


class Kind(NamedTuple):
    """One of the two files, as the ``memory`` tool names it and the configuration bounds it."""

    target: str
    filename: str
    limit_key: str
    default_limit: int


KINDS = (Kind("memory", "MEMORY.md", "memory_char_limit", 2200), Kind("user", "USER.md", "user_char_limit", 1375))


class Store(NamedTuple):
    """One file of one home. One that is there but cannot be read has no entries, as its agent has none of it."""

    target: str
    path: Path
    entries: list[str]
    limit: int
    readable: bool

    @property
    def used(self) -> int:
        """The characters that count against the limit."""
        return len(DELIMITER.join(self.entries))


def hermes_root(home: Path) -> Path:
    """The Hermes root ``home`` belongs to: itself, or above ``profiles/`` for a profile home."""
    return home.parent.parent if home.parent.name == "profiles" else home


def profile_homes(root: Path) -> list[tuple[str, Path]]:
    """``(profile name, home)``: the root home, then each profile directory by name."""
    profiles = root / "profiles"
    named = sorted(profiles.iterdir()) if profiles.is_dir() else []
    return [(ROOT_PROFILE, root)] + [
        (home.name, home) for home in named if home.is_dir() and not home.name.startswith(".")
    ]


def stores(home: Path) -> list[Store]:
    """Both files of a home, an absent one without entries."""
    return [_store(kind, home / "memories" / kind.filename, limit) for kind, limit in zip(KINDS, _limits(home))]


def _store(kind: Kind, path: Path, limit: int) -> Store:
    raw, readable = "", True
    try:
        raw = path.read_text(encoding="utf-8-sig")
    except FileNotFoundError:
        pass
    except (OSError, UnicodeDecodeError):
        readable = False
    # The runtime drops a repeated entry as well when it loads the file.
    entries = list(dict.fromkeys(entry for entry in (part.strip() for part in raw.split(DELIMITER)) if entry))
    return Store(kind.target, path, entries, limit, readable)


def _limits(home: Path) -> list[int]:
    """The limits the home's configuration sets, the runtime's own where it sets none."""
    try:
        config: Any = yaml.safe_load((home / "config.yaml").read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, yaml.YAMLError):
        config = None
    section = config.get("memory") if isinstance(config, dict) else None
    section = section if isinstance(section, dict) else {}
    return [_limit(section.get(kind.limit_key), kind.default_limit) for kind in KINDS]


def _limit(value: Any, default: int) -> int:
    try:
        limit = 0 if isinstance(value, bool) else int(value)
    except (TypeError, ValueError):
        return default
    return limit if limit > 0 else default
