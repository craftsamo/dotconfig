#!/usr/bin/env python3
"""team-profile-meta — write each team agent's ``profile.yaml`` from the ownership table.

The roster (Hermes Mobile, ``message_agent``) reads an agent's title from
``ui_meta.hermes-bots.title`` and its description from the top-level ``description`` of its home's
``profile.yaml``; a ``ui_meta.hermes-bots`` mapping in any profile of a root is also what marks the
root as a managed install, which ``message_agent`` needs (``hermes/agents/build.md`` "The tree").
The table (``hermes/agents/ownership.yaml``, with the private overlay's own table merged in when
the overlay is present) holds each agent's ``title`` and ``domain``:

  * ``title``  becomes ``ui_meta.hermes-bots.title``;
  * ``domain`` becomes ``description``;
  * ``description_auto: false`` keeps the runtime's describer from replacing it.

The roster shows ``<title> — <description>`` up to 160 characters: a longer line is an error that
names the agent, never a silent cut.

An absent file is written. An existing one gets those three fields, over an edit made in the app,
and keeps every other key; a changed title also advances ``_ui_meta_revisions.hermes-bots``, as the
gateway's own writer does, so that a client holding the earlier one cannot write it back. A file
that already holds the three is not touched. A link is refused, since the Webapp's agent editor
would write through it into whatever it points at. Nothing here depends on the staging root: the
staging installer and the switch's installers both call it with the homes they have made.

  team-profile-meta.py --list                       the agents of the merged table, one per line
  team-profile-meta.py --tree                       the team tree's directory name under hermes/
                                                    (``source_tree.TEAM``, the one setting that names it)
  team-profile-meta.py --plugin-plan MANIFEST [--plugin-plan MANIFEST ...] --live-manifest FILE
                                                    the third-party packages (named by the manifests, JSON
                                                    keyed by name: the tracked one first) that the seeded
                                                    configuration of any agent except ``default`` enables,
                                                    one ``install NAME`` or ``differs NAME`` per line: the
                                                    second when FILE, the live installer's own manifest, pins
                                                    the tracked entry otherwise (``team_plugins.py``)
  team-profile-meta.py --plugin-blocked MANIFEST [...] --plugins-home DIR [--assume NAME ...]
                                                    one ``AGENT NAME`` per line for a package such an agent
                                                    enables that is not installed at its pin in DIR/plugins
  team-profile-meta.py --home DIR AGENT             write or update DIR/profile.yaml for AGENT
  team-profile-meta.py --root DIR [AGENT ...]       the same for the homes of a Hermes root: ``default`` is
                                                    the root itself, every other agent is DIR/profiles/AGENT
                                                    (every agent of the table when none is named)

``--dry-run`` prints what would be written or updated and touches nothing. ``--check`` (with
``--home`` or ``--root``) writes nothing either and prints one line for each home whose title or
description is not the table's, or that has no file. ``--hermes DIR`` reads the public table of
another ``hermes/`` tree. Exit status: 0 done, 1 an error (each is printed) or a line of
``--check``, 2 usage.

Run on ``hermes-python`` (the table is read with Hermes' YAML reader).
"""

from __future__ import annotations

import argparse
import errno
import importlib.util
import json
import os
import stat
import sys
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator, NamedTuple


def _load_sibling(name: str, filename: str):
    if name not in sys.modules:
        spec = importlib.util.spec_from_file_location(name, Path(__file__).resolve().parent / filename)
        module = importlib.util.module_from_spec(spec)
        sys.modules[name] = module
        spec.loader.exec_module(module)
    return sys.modules[name]


team = _load_sibling("hermes_team_ownership", "team_ownership.py")
source_tree = team.source_tree
yaml = team.yaml

# The most the roster shows of an agent: its title and description on one line.
ROSTER_LINE_MAX = 160
ROSTER_SEPARATOR = " — "
PROFILE_FILE = "profile.yaml"
# The key of ``ui_meta`` the roster reads, and the map of the revisions its writers compare.
BOTS_KEY = "hermes-bots"
REVISIONS_KEY = "_ui_meta_revisions"
# Wide enough that a written scalar is never folded.
YAML_WIDTH = 2**31 - 1
# The agent that is the root home itself rather than a home under ``profiles/``.
ROOT_AGENT = "default"
PROFILES_DIR = "profiles"


class Agent(NamedTuple):
    """What the roster shows of an agent."""

    title: str
    description: str


class ProfileMetaError(Exception):
    """A profile.yaml that must not be written, said in one line."""


def _squash(text: str) -> str:
    """A folded YAML scalar as one line: runs of whitespace become one space."""
    return " ".join(text.split())


def _agents_of(path: Path, errors: list[str]) -> dict[str, Agent]:
    """The ``agents:`` entries of one ownership table; each problem is one line in ``errors``."""
    try:
        data = yaml.safe_load(path.read_text(encoding="utf-8"))
    except (OSError, yaml.YAMLError) as exc:
        errors.append(f"ownership table cannot be read ({type(exc).__name__}): {path}")
        return {}
    entries = data.get("agents") if isinstance(data, dict) else None
    if not isinstance(entries, dict):
        errors.append(f"agents must be a mapping: {path}")
        return {}
    found: dict[str, Agent] = {}
    for name, entry in entries.items():
        entry = entry if isinstance(entry, dict) else {}
        title, domain = entry.get("title"), entry.get("domain")
        if not isinstance(title, str) or not _squash(title):
            errors.append(f"agent {name} has no title: {path}")
            continue
        if not isinstance(domain, str) or not _squash(domain):
            errors.append(f"agent {name} has no domain: {path}")
            continue
        agent = Agent(_squash(title), _squash(domain))
        length = len(ROSTER_SEPARATOR.join(agent))
        if length > ROSTER_LINE_MAX:
            errors.append(
                f"the roster line of agent {name} (title{ROSTER_SEPARATOR}description) is {length} characters, "
                f"the roster shows at most {ROSTER_LINE_MAX}: shorten its title or domain in {path}"
            )
            continue
        found[str(name)] = agent
    return found


def read_agents(sources, errors: list[str]) -> dict[str, Agent]:
    """The agents of the public table, then the overlay's, in table order; a name in both is an error."""
    public = source_tree.team_table(sources.hermes)
    if not public.is_file():
        errors.append(f"ownership table not found: {public}")
        return {}
    agents = _agents_of(public, errors)
    if sources.overlay is not None:
        overlay = source_tree.team_table(sources.overlay)
        if overlay.is_file():
            for name, agent in _agents_of(overlay, errors).items():
                if name in agents:
                    errors.append(f"agent {name} is in both ownership tables: {overlay}")
                else:
                    agents[name] = agent
    return agents


def profile_text(agent: Agent) -> str:
    """The profile.yaml of an agent. Strings are JSON-quoted, which YAML reads as double-quoted scalars."""
    title, description = json.dumps(agent.title, ensure_ascii=False), json.dumps(agent.description, ensure_ascii=False)
    return (
        f"description: {description}\n"
        "description_auto: false\n"
        "ui_meta:\n"
        "  hermes-bots:\n"
        f"    title: {title}\n"
    )


def home_of(root: Path, name: str) -> Path:
    """The home of an agent in a Hermes root: the root itself for ``default``, else ``profiles/<name>``."""
    return root if name == ROOT_AGENT else root / PROFILES_DIR / name


def _linked(path: Path) -> ProfileMetaError:
    return ProfileMetaError(
        f"{path} is a link; profile.yaml must be a real file (the Webapp's editor writes through a "
        "link into its target): remove the link and run again"
    )


def _failed(action: str, path: Path, exc: Exception) -> ProfileMetaError:
    return ProfileMetaError(f"cannot {action} {path} ({type(exc).__name__}: {getattr(exc, 'strerror', None) or exc})")


@contextmanager
def _staged(path: Path, text: str, mode: int | None = None) -> Iterator[Path]:
    """A finished temporary file beside ``path``, with ``mode`` when given; removed unless it was moved."""
    temp = path.with_name(f".{PROFILE_FILE}.{os.getpid()}.tmp")
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0)
    fd = os.open(temp, flags, 0o644 if mode is None else 0o600)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            if mode is not None:
                os.fchmod(fd, mode)
            handle.write(text)
        yield temp
    finally:
        temp.unlink(missing_ok=True)


def _create(path: Path, agent: Agent) -> bool:
    """Write the file of a home that has none; False when one appeared meanwhile, which stays.

    The write is a hard link of a finished temporary file, which fails when the name exists, so
    nothing is overwritten and a half-written profile.yaml never shows.
    """
    try:
        with _staged(path, profile_text(agent)) as temp:
            try:
                os.link(temp, path)
            except FileExistsError:
                return False
    except OSError as exc:
        raise _failed("write", path, exc) from exc
    return True


def _read_profile(path: Path) -> tuple[dict, int]:
    """The mapping an existing profile.yaml holds and its permission bits; a link is not read through."""
    try:
        fd = os.open(path, os.O_RDONLY | os.O_NONBLOCK | getattr(os, "O_NOFOLLOW", 0))
        with os.fdopen(fd, "rb") as handle:
            info = os.fstat(fd)
            if not stat.S_ISREG(info.st_mode):
                raise ProfileMetaError(f"{path} is not a regular file")
            raw = handle.read()
    except OSError as exc:
        if exc.errno == errno.ELOOP:
            raise _linked(path) from exc
        raise _failed("read", path, exc) from exc
    try:
        data = yaml.safe_load(raw.decode("utf-8-sig"))
    except Exception as exc:  # the parser raises more than YAMLError: a duplicate key, an impossible date
        raise ProfileMetaError(f"cannot parse {path} ({type(exc).__name__})") from exc
    if not isinstance(data, dict):
        raise ProfileMetaError(f"{path} is not a YAML mapping")
    return data, stat.S_IMODE(info.st_mode)


def _mapping_at(path: Path, parent: dict, key: str) -> dict:
    """``parent[key]``, empty when unset; a value of another kind would be lost, so it is an error."""
    value = parent.get(key)
    if value is None:
        return {}
    if not isinstance(value, dict):
        raise ProfileMetaError(f"{path}: {key} is not a mapping")
    return value


def _differing(data: dict, bots: dict, agent: Agent) -> list[str]:
    """Which of the two fields the roster shows are not the table's."""
    held = {"title": bots.get("title"), "description": data.get("description")}
    return [field for field, value in held.items() if value != getattr(agent, field)]


def _merged(data: dict, ui_meta: dict, bots: dict, agent: Agent) -> dict:
    """``data`` with the table's fields set, in copies: a YAML alias may share a mapping with another key."""
    merged = {
        **data,
        "description": agent.description,
        "description_auto": False,
        "ui_meta": {**ui_meta, BOTS_KEY: {**bots, "title": agent.title}},
    }
    if bots.get("title") != agent.title:
        revisions = data.get(REVISIONS_KEY)
        revisions = revisions if isinstance(revisions, dict) else {}
        last = revisions.get(BOTS_KEY)
        last = max(0, last) if isinstance(last, int) and not isinstance(last, bool) else 0
        merged[REVISIONS_KEY] = {**revisions, BOTS_KEY: last + 1}
    return merged


def _update(path: Path, agent: Agent, dry_run: bool) -> str:
    """Bring an existing profile.yaml in line with the table; return the line that says what was done."""
    data, mode = _read_profile(path)
    ui_meta = _mapping_at(path, data, "ui_meta")
    bots = _mapping_at(path, ui_meta, BOTS_KEY)
    if not _differing(data, bots, agent) and data.get("description_auto") is False:
        return f"kept {path} (up to date)"
    if dry_run:
        return f"would update {path}"
    try:
        text = yaml.safe_dump(_merged(data, ui_meta, bots, agent), sort_keys=False, allow_unicode=True, width=YAML_WIDTH)
        with _staged(path, text, mode) as temp:
            if path.is_symlink():
                raise _linked(path)
            os.replace(temp, path)
    except (OSError, ValueError) as exc:
        raise _failed("write", path, exc) from exc
    return f"updated {path}"


def write_profile(home: Path, agent: Agent, dry_run: bool = False) -> str:
    """Write or update ``<home>/profile.yaml``; return the line that says what was done.

    Raises ProfileMetaError for a link (even a dangling one), a missing home, or a file that cannot
    be read as a mapping. The file is replaced whole or not at all.
    """
    path = home / PROFILE_FILE
    if path.is_symlink():
        raise _linked(path)
    if not path.exists():
        if dry_run:
            return f"would write {path}"
        if not home.is_dir():
            raise ProfileMetaError(f"cannot write {path}: the home does not exist")
        if _create(path, agent):
            return f"wrote {path}"
    return _update(path, agent, dry_run)


def check_profile(home: Path, agent: Agent) -> str | None:
    """The line for a home whose roster fields are not the table's, else None; nothing is written."""
    path = home / PROFILE_FILE
    if path.is_symlink():
        raise _linked(path)
    if not path.exists():
        return f"missing {path}"
    data, _mode = _read_profile(path)
    bots = _mapping_at(path, _mapping_at(path, data, "ui_meta"), BOTS_KEY)
    fields = _differing(data, bots, agent)
    return f"differs {path} ({', '.join(fields)})" if fields else None


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n", 1)[0])
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--list", action="store_true", help="print the agents of the merged table, one per line")
    mode.add_argument("--tree", action="store_true", help="print the team tree's directory name under hermes/")
    mode.add_argument("--plugin-plan", action="append", metavar="MANIFEST",
                      help="print install/differs for each package of these manifests (repeatable) that an agent's seeded configuration enables")
    mode.add_argument("--plugin-blocked", action="append", metavar="MANIFEST",
                      help="print the agent and package of each enabled package of these manifests (repeatable) not in place in --plugins-home")
    mode.add_argument("--home", metavar="DIR", help="write or update DIR/profile.yaml for the one AGENT named")
    mode.add_argument("--root", metavar="DIR",
                      help="write or update the homes of this Hermes root (every agent when none is named)")
    effect = parser.add_mutually_exclusive_group()
    effect.add_argument("--dry-run", action="store_true", help="print what would be written or updated; touch nothing")
    effect.add_argument("--check", action="store_true",
                        help="with --home or --root: print each home whose title or description is not the table's "
                             "and exit 1 if there is one; touch nothing")
    parser.add_argument("--hermes", metavar="DIR", help="read this hermes/ tree's public table instead of this one's")
    parser.add_argument("--live-manifest", metavar="FILE", help="with --plugin-plan: the live installer's tracked manifest")
    parser.add_argument("--plugins-home", metavar="DIR", help="with --plugin-blocked: the Hermes root whose plugins/ is checked")
    parser.add_argument("--assume", action="append", default=[], metavar="NAME",
                        help="with --plugin-blocked: a package counted as in place (a dry run)")
    parser.add_argument("agents", nargs="*", metavar="AGENT")
    return parser


def _targets(args: argparse.Namespace, agents: dict[str, Agent], errors: list[str]) -> list[tuple[Path, Agent]]:
    """The ``(home, agent)`` pairs the arguments name; unknown agents and a wrong count are errors."""
    unknown = [name for name in args.agents if name not in agents]
    if unknown:
        errors.append(f"not an agent of the ownership table: {', '.join(unknown)} (known: {', '.join(agents)})")
        return []
    if args.home is not None:
        if len(args.agents) != 1:
            errors.append("--home takes exactly one agent")
            return []
        return [(Path(args.home).expanduser(), agents[args.agents[0]])]
    root = Path(args.root).expanduser()
    return [(home_of(root, name), agents[name]) for name in (args.agents or list(agents))]


def _plugin_lines(
    args: argparse.Namespace, sources, agents: dict[str, Agent], errors: list[str]
) -> list[str]:
    """The output lines of ``--plugin-plan`` and ``--plugin-blocked`` for the staged agents (all but ``default``)."""
    staged = [name for name in agents if name != ROOT_AGENT]
    # Loaded here, not at import: the state migration loads this script for the metadata alone.
    plugins = _load_sibling("hermes_team_plugins", "team_plugins.py")
    if args.plugin_plan is not None:
        found = plugins.plan(sources, staged, args.plugin_plan, args.live_manifest, errors)
    else:
        found = plugins.blocked(sources, staged, args.plugin_blocked, Path(args.plugins_home).expanduser(), args.assume, errors)
    return [f"{first} {second}" for first, second in found]


def main(argv: list[str] | None = None) -> int:
    parser = _parser()
    args = parser.parse_args(argv)
    if (args.list or args.tree or args.plugin_plan or args.plugin_blocked) and args.agents:
        parser.error("--list, --tree, --plugin-plan and --plugin-blocked take no agent")
    if args.plugin_plan and not args.live_manifest:
        parser.error("--plugin-plan needs --live-manifest")
    if args.plugin_blocked and not args.plugins_home:
        parser.error("--plugin-blocked needs --plugins-home")
    if args.check and args.home is None and args.root is None:
        parser.error("--check needs --home or --root")
    if args.tree:
        print(source_tree.TEAM)
        return 0
    sources = (
        team.Sources(Path(args.hermes).expanduser().resolve(), source_tree.overlay_hermes_root())
        if args.hermes
        else team.default_sources()
    )
    errors: list[str] = []
    agents = read_agents(sources, errors)
    if args.list:
        pairs = []
        if not errors:
            print("\n".join(agents))
    elif args.plugin_plan or args.plugin_blocked:
        pairs = []
        lines = [] if errors else _plugin_lines(args, sources, agents, errors)
        if lines and not errors:
            print("\n".join(lines))
    else:
        pairs = [] if errors else _targets(args, agents, errors)
    stale = False
    for home, agent in pairs:
        try:
            if not args.check:
                print(write_profile(home, agent, args.dry_run))
            elif line := check_profile(home, agent):
                stale = True
                print(line)
        except ProfileMetaError as exc:
            errors.append(str(exc))
    for error in errors:
        print(f"team-profile-meta: {error}", file=sys.stderr)
    return 1 if errors or stale else 0


if __name__ == "__main__":
    sys.exit(main())
