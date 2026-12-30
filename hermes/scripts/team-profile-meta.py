#!/usr/bin/env python3
"""team-profile-meta — write each team agent's ``profile.yaml`` from the ownership table.

The roster (Hermes Mobile, ``message_agent``) reads an agent's title from
``ui_meta.hermes-bots.title`` and its description from the top-level ``description`` of its home's
``profile.yaml``; a ``ui_meta.hermes-bots`` mapping in any profile of a root is also what marks the
root as a managed install, which ``message_agent`` needs (``hermes/agents/build.md`` "The tree").
The table (``hermes/agents/ownership.yaml``, with the private overlay's own table merged in when
the overlay is present) holds each agent's ``title`` and ``domain``:

  * ``title``  becomes ``ui_meta.hermes-bots.title``;
  * ``domain`` becomes ``description``, which the protocol takes at up to 160 characters: a longer
    one is an error that names the agent, never a silent cut;
  * ``description_auto: false`` keeps the runtime's describer from replacing it.

The file is written only when it is absent: an existing one belongs to its home (the Webapp's agent
editor rewrites it), and a link is refused, since the editor would write through it into whatever it
points at. Nothing here depends on the staging root: the staging installer and the switch's
installers both call it with the homes they have made.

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
  team-profile-meta.py --home DIR AGENT             write DIR/profile.yaml for AGENT
  team-profile-meta.py --root DIR [AGENT ...]       write the homes of a Hermes root: ``default`` is the
                                                    root itself, every other agent is DIR/profiles/AGENT
                                                    (every agent of the table when none is named)

``--dry-run`` prints what would be written and touches nothing. ``--hermes DIR`` reads the public
table of another ``hermes/`` tree. Exit status: 0 done, 1 an error (each is printed), 2 usage.

Run on ``hermes-python`` (the table is read with Hermes' YAML reader).
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import os
import sys
from pathlib import Path
from typing import NamedTuple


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

# The most the roster protocol takes of an agent's description.
DESCRIPTION_MAX = 160
PROFILE_FILE = "profile.yaml"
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
        description = _squash(domain)
        if len(description) > DESCRIPTION_MAX:
            errors.append(
                f"the domain of agent {name} is {len(description)} characters, the roster takes at most "
                f"{DESCRIPTION_MAX}: shorten it in {path}"
            )
            continue
        found[str(name)] = Agent(_squash(title), description)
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


def write_profile(home: Path, agent: Agent, dry_run: bool = False) -> str:
    """Write ``<home>/profile.yaml`` when it is absent; return the line that says what was done.

    Raises ProfileMetaError for a link (even a dangling one) or a missing home. The write is a hard
    link of a finished temporary file, which fails when the name exists, so a file that appears
    meanwhile is kept and a half-written profile.yaml never shows.
    """
    path = home / PROFILE_FILE
    if path.is_symlink():
        raise ProfileMetaError(
            f"{path} is a link; profile.yaml must be a real file (the Webapp's editor writes through a "
            "link into its target): remove the link and run again"
        )
    if path.exists():
        return f"kept {path} (already there)"
    if dry_run:
        return f"would write {path}"
    if not home.is_dir():
        raise ProfileMetaError(f"cannot write {path}: the home does not exist")
    temp = home / f".{PROFILE_FILE}.{os.getpid()}.tmp"
    try:
        fd = os.open(temp, os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0), 0o644)
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            handle.write(profile_text(agent))
        try:
            os.link(temp, path)
        except FileExistsError:
            return f"kept {path} (already there)"
        return f"wrote {path}"
    except OSError as exc:
        raise ProfileMetaError(f"cannot write {path} ({type(exc).__name__}: {exc.strerror or exc})") from exc
    finally:
        try:
            temp.unlink()
        except FileNotFoundError:
            pass


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n", 1)[0])
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--list", action="store_true", help="print the agents of the merged table, one per line")
    mode.add_argument("--tree", action="store_true", help="print the team tree's directory name under hermes/")
    mode.add_argument("--plugin-plan", action="append", metavar="MANIFEST",
                      help="print install/differs for each package of these manifests (repeatable) that an agent's seeded configuration enables")
    mode.add_argument("--plugin-blocked", action="append", metavar="MANIFEST",
                      help="print the agent and package of each enabled package of these manifests (repeatable) not in place in --plugins-home")
    mode.add_argument("--home", metavar="DIR", help="write DIR/profile.yaml for the one AGENT named")
    mode.add_argument("--root", metavar="DIR", help="write the homes of this Hermes root (every agent when none is named)")
    parser.add_argument("--dry-run", action="store_true", help="print what would be written; touch nothing")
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
    for home, agent in pairs:
        try:
            print(write_profile(home, agent, args.dry_run))
        except ProfileMetaError as exc:
            errors.append(str(exc))
    for error in errors:
        print(f"team-profile-meta: {error}", file=sys.stderr)
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
