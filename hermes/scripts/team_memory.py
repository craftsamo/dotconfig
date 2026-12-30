"""team_memory — check the memory kept in Git against the agents that show it.

``hermes/agents/user.yaml`` and ``hermes/agents/memory.yaml``, and the private overlay's files of the same names, hold
lasting facts, each with the agents that read it. The plugin ``tracked-memory`` puts them into a prompt, and its
``memory_file.py`` defines the shape of a file and what an agent reads. This pass checks that every agent of the team
shows the memory, that each name a file gives is such an agent, that no agent reads a text twice and that what one reads
fits in its prompt. No error holds the text of an entry.

Loaded by path from ``validate-profile-skills.py`` and the tests (``scripts/`` is not a package).
"""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path
from typing import Any, NamedTuple

SCRIPTS = Path(__file__).resolve().parent
# Always this tree's module, whatever tree the sources name.
MEMORY_MODULE = SCRIPTS.parent / "plugins" / "context" / "tracked-memory" / "memory_file.py"


def _load_sibling(name: str, path: Path):
    if name not in sys.modules:
        spec = importlib.util.spec_from_file_location(name, path)
        module = importlib.util.module_from_spec(spec)
        sys.modules[name] = module
        spec.loader.exec_module(module)
    return sys.modules[name]


skill_files = _load_sibling("hermes_skill_files", SCRIPTS / "skill_files.py")
ownership = _load_sibling("hermes_team_ownership", SCRIPTS / "team_ownership.py")
source_tree = _load_sibling("hermes_source_tree", SCRIPTS / "source_tree.py")
memory_file = _load_sibling("hermes_tracked_memory_file", MEMORY_MODULE)


class Entry(NamedTuple):
    """One line of a file, with where it stands there."""

    target: str
    path: Path
    number: int
    line: Any  # memory_file.Line


def _agents_without_plugin(configs: list[tuple[str, Path]], errors: list[str]) -> set[str]:
    """The agents with a configuration that does not enable the plugin, each such configuration reported."""
    without: set[str] = set()
    for agent, path in configs:
        config = skill_files.load_mapping(path)
        if config is None:
            continue  # the ownership pass reports a configuration that cannot be read
        if memory_file.PLUGIN not in ownership.enabled_names(config):
            errors.append(
                f"{agent} does not enable {memory_file.PLUGIN}, so nothing kept in Git reaches it: {path}"
            )
            without.add(agent)
    return without


def _entries(target: str, path: Path, showing: set[str], errors: list[str]) -> list[Entry]:
    """The entries of one file; a name that is not in ``showing`` is reported."""
    try:
        lines = memory_file.read(path)
    except memory_file.MemoryFileError as error:
        errors.append(str(error))
        return []
    entries = [Entry(target, path, number, line) for number, line in enumerate(lines, 1)]
    for entry in entries:
        for agent in sorted(entry.line.agents - showing - {memory_file.ALL}):
            errors.append(f"entry {entry.number} names {agent}, which is no agent that shows it: {path}")
    return entries


def _share_a_reader(first: frozenset[str], second: frozenset[str]) -> bool:
    return memory_file.ALL in first | second or bool(first & second)


def _check_repeats(entries: list[Entry], errors: list[str]) -> None:
    for index, entry in enumerate(entries):
        for earlier in entries[:index]:
            if earlier.line.text == entry.line.text and _share_a_reader(earlier.line.agents, entry.line.agents):
                errors.append(
                    f"an agent reads entry {entry.number} of {entry.path} twice:"
                    f" it is entry {earlier.number} of {earlier.path}"
                )
                break


def validate_team_memory(errors: list[str], sources: ownership.Sources | None = None) -> int:
    """The memory pass: both public files, the overlay's where they exist, and the agents' configurations.

    Returns the lines in all files; a tree with no agent directory needs no file.
    """
    sources = sources or ownership.default_sources()
    configs = ownership.agent_configs(sources)
    agents = {agent for agent, _ in configs}
    public_agents = {agent for agent, _ in ownership.agent_configs(ownership.Sources(sources.hermes, None))}
    showing = agents - _agents_without_plugin(configs, errors)

    entries: list[Entry] = []
    for target in memory_file.TARGETS:
        name = memory_file.filename(target)
        public = source_tree.team_dir(sources.hermes) / name
        if configs or public.exists():
            entries += _entries(target, public, showing & public_agents, errors)
        if sources.overlay is not None:
            private = source_tree.team_dir(sources.overlay) / name
            if private.exists():
                entries += _entries(target, private, showing, errors)

    _check_repeats(entries, errors)
    for agent in sorted(agents):
        texts = {
            target: memory_file.lines_for(agent, [entry.line for entry in entries if entry.target == target])
            for target in memory_file.TARGETS
        }
        if memory_file.INCOMPLETE in memory_file.section(texts):
            errors.append(
                f"{agent} reads more than a prompt takes ({memory_file.MAX_CHARS} characters): shorten or drop a line"
            )
    return len(entries)
