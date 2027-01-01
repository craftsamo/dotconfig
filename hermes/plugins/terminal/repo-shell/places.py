"""Where an agent that develops in repositories works: its copies, the gates they come through, and a home of its own.

A copy lies at ``<copies>/<owner>/<name>/<folder>``, for the person to find beside their own worktrees. All else is the
plugin's own, in the agent's home: a gate for each repository (``gate.py``), the home folder its commands see, and which
branches it made on GitHub.
"""

from __future__ import annotations

from pathlib import Path
import re
from typing import NamedTuple

OWNER = r"[A-Za-z0-9](?:[A-Za-z0-9-]{0,38})"
NAME = r"(?!\.{1,2}$)[A-Za-z0-9._-]{1,100}"
_NAMED = re.compile(rf"(?:https://github\.com/|git@github\.com:|ssh://git@github\.com/)?"
                    rf"(?P<owner>{OWNER})/(?P<name>{NAME}?)(?:\.git)?(?:/.*)?")
_CHECKOUT = re.compile(rf"(?:.*/)?github\.com/(?P<owner>{OWNER})/(?P<name>{NAME}?)(?:/.*)?")

# OpenCode's settings at the top of a folder it opens: these files, and a folder, of which the folders named last, its
# skills, agents and commands, stay a copy's to change. The rest stays closed: OpenCode loads code from there.
SETTINGS_FILES = ("opencode.json", "opencode.jsonc")
SETTINGS_FOLDER = ".opencode"
# The folders of its agents and its commands take plain files alone: installs write agents there, and through a link
# OpenCode would send what it leads to as a prompt. Every copy has the first two; it reads the singular of each as well.
MADE_PROMPT_FOLDERS = ("agents", "commands")
PROMPT_FOLDERS = (*MADE_PROMPT_FOLDERS, "agent", "command")
OPEN_SETTINGS = (*PROMPT_FOLDERS, "skill", "skills")
# What a program that opens a folder reads at its top by itself and sends to its model. It follows a link, with the
# person's rights, so no command makes a link of these names there, and a checkout leaves one out.
INSTRUCTION_FILES = ("AGENTS.md", "CLAUDE.md")
# Where its ``.git`` is no repository, git takes a folder with a ``HEAD``, ``objects`` and ``refs`` for one itself, by
# the settings in its ``config``. A command could bring that about at a copy's top by removing ``.git/HEAD``, and name a
# program there. Without a ``HEAD`` there is no such repository, so a copy gets none at its top.
GIT_HEAD = "HEAD"
# The folder of the shell's home that a copy's git settings name. Outside the sandbox ``~`` is the person's home, which
# has no such folder, and git passes over an include that is not there: what those files say holds inside alone.
INSIDE = ".repo-shell"
GATES = "gates"  # in the plugin's folder, and the link to it in the former


class Repository(NamedTuple):
    owner: str
    name: str

    def __str__(self) -> str:
        return f"{self.owner}/{self.name}"

    @property
    def address(self) -> str:
        return f"https://github.com/{self}.git"

    @property
    def gate_name(self) -> str:
        """Where its gate lies below the gates: GitHub tells no capitals apart."""
        return f"{self}.git".lower()


class Copy(NamedTuple):
    repository: Repository
    folder: Path


def closed_settings(gate: Path, copy: Copy) -> Path:
    """The file in a copy's gate, which no command writes, with what its git settings say inside the sandbox alone."""
    return gate / "settings" / f"{copy.folder.name}.gitconfig"


def closed_settings_inside(copy: Copy) -> str:
    """That file as the copy's settings name it."""
    return f"~/{INSIDE}/{closed_settings(Path(GATES, copy.repository.gate_name), copy).as_posix()}"


def own_settings(copy: Copy, made: str) -> str:
    """The file that commands write a copy's git settings in, as those settings name it. ``made`` tells one copy made in
    a folder from another, so that none goes by what was written for an earlier one."""
    return f"~/{INSIDE}/settings/{str(copy.repository).lower()}/{copy.folder.name}.{made}.gitconfig"


def repository(named: str) -> Repository | None:
    """The GitHub repository that ``owner/name``, an address of it or the path of the person's checkout names."""
    named = named.strip()
    found = (_CHECKOUT if named.startswith(("/", "~")) else _NAMED).fullmatch(named)
    return Repository(found["owner"], found["name"]) if found else None


class Settings(NamedTuple):
    copies: Path                    # the folder of the copies
    source_roots: tuple[Path, ...]  # where the person's checkouts lie, for commands without the network
    tool_roots: tuple[Path, ...]    # further folders of programs, for every command
    hosts: frozenset[str]           # that a command beginning with ``online`` reaches
    owners: frozenset[str]          # whose repositories need no card, in lower case
    deliveries_per_day: int         # to those; none where it is 0
    checks: dict[str, str]          # a program of the person's that looks at what goes to a repository, by its name


class Places(NamedTuple):
    copies: Path
    own: Path  # the plugin's folder in the agent's home

    @property
    def home(self) -> Path:
        return self.own / "home"

    @property
    def gates(self) -> Path:
        return self.own / GATES

    def gate(self, of: Repository) -> Path:
        return self.gates / of.gate_name

    def copy_folder(self, of: Repository, name: str) -> Path:
        return self.copies / of.owner / of.name / name

    def copy_at(self, path: Path) -> Copy | None:
        """The copy that a resolved path is, or lies in."""
        if not path.is_relative_to(self.copies):
            return None
        parts = path.relative_to(self.copies).parts
        return Copy(Repository(*parts[:2]), self.copies.joinpath(*parts[:3])) if len(parts) > 2 else None
