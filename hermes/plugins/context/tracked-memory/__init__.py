"""tracked-memory: the memory kept in Git, shown beside what an agent learned by itself.

An agent's own memory (MEMORY.md and USER.md in its home) is written by the agent alone. What the person confirmed is
kept in Git, in the files ``memory_file.py`` describes, and the lines of those files that name the agent go into its
system prompt, right after its own memory. Neither side writes the other's file, so an agent may learn at any time and
nothing has to be merged (``docs/decisions/memory-in-two-layers.md``).

The files are read anew for every prompt that is built, so a change reaches new chats and scheduled runs at once, and
a chat that goes on when its prompt is rebuilt. A file that cannot be read counts with the lines it last held, and the
prompt has the agent tell the person, since the runtime leaves a section that fails out without a word. A delegated
child gets none, as it gets none of its parent's memory.

The plugin takes no setting and registers no tool.
"""

from __future__ import annotations

from collections.abc import Mapping
import importlib.util
import logging
from pathlib import Path
import sys

# The platform the runtime gives a delegated child.
CHILD = "subagent"


def _load(name: str, path: Path):
    if name not in sys.modules:
        spec = importlib.util.spec_from_file_location(name, path)
        module = importlib.util.module_from_spec(spec)
        sys.modules[name] = module
        spec.loader.exec_module(module)
    return sys.modules[name]


memory_file = _load("hermes_tracked_memory_file", Path(__file__).resolve().with_name("memory_file.py"))

logger = logging.getLogger(__name__)

# What each file held the last time it could be read.
_last_read: dict[Path, list] = {}


def _lines(path: Path) -> tuple[list, bool]:
    """The lines ``path`` counts with, and whether it could be read just now."""
    try:
        _last_read[path] = memory_file.read(path)
    except memory_file.MemoryFileError as error:
        last = _last_read.get(path, [])
        logger.warning("%s; %d lines it last held are used", error, len(last))
        return last, False
    return _last_read[path], True


def _root() -> Path:
    from hermes_constants import get_default_hermes_root, get_hermes_home

    # Asked at every render: under the multiplex gateway the home belongs to the context, not to the process.
    return get_default_hermes_root(home=get_hermes_home())


def render(session: Mapping[str, str]) -> str:
    """The section of the prompt that ``session`` describes, empty where it gets none."""
    if session.get("platform") == CHILD:
        return ""
    texts, incomplete = {target: [] for target in memory_file.TARGETS}, False
    for target, path in memory_file.files(_root()):
        found, readable = _lines(path)
        texts[target] += memory_file.lines_for(session["profile_name"], found)
        incomplete = incomplete or not readable
    return memory_file.section(texts, incomplete)


def register(ctx):
    ctx.register_system_prompt_section(memory_file.PLUGIN, render, max_chars=memory_file.MAX_CHARS)
