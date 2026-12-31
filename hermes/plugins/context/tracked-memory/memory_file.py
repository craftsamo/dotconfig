"""memory_file — the memory kept in Git: what a file holds, which lines an agent reads, and the text they make.

A file is a list of entries, one fact each, with the agents that read it:

    - text: Meetings start on the hour.
      agents: [assistant, writer]        # or `all`

Four files count for an agent: ``user.yaml`` (who the person is) and ``memory.yaml`` (the setup and the work), public
in ``hermes/agents/``, and an overlay's, where one is linked, which the overlay's installer links into the plugin
data of the Hermes root. The plugin beside this module, the validator (``scripts/team_memory.py``) and the review
(``scripts/memory-review.py``) all read them through it, so it needs nothing of the Hermes runtime.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping, Sequence
from pathlib import Path
from typing import Any, NamedTuple

try:  # Hermes' own YAML reader: its runtime and its test interpreter ship no PyYAML
    import hermes_yaml as yaml
except ImportError:
    import yaml

PLUGIN = "tracked-memory"
# What a file is about, named as the target of the `memory` tool that an agent writes such an entry to, with what heads
# its lines in a prompt. A file is called after its target, on either side.
TARGETS = {
    "user": "`user`, who the person is:",
    "memory": "`memory`, the setup and the work:",
}
PUBLIC_DIR = Path(__file__).resolve().parents[3] / "agents"
# Where the overlay's files are linked, below the Hermes root.
OVERLAY_DIR = Path("plugin-data", PLUGIN)
# In place of the list of agents: every agent.
ALL = "all"
FIELDS = {"text", "agents"}
# The most characters this section asks the runtime for. In place of a longer one a prompt gets a pointer to a file.
MAX_CHARS = 4_000

HEAD = (
    "Facts and lasting wishes the person confirmed, about themselves and this setup. They hold in every conversation,"
    " as your memory and the user profile do. They are kept in Git, so the `memory` tool neither shows nor changes"
    " them: save nothing again that stands here, and when the person says that a line no longer holds, add an entry of"
    " your own, to the target named above it, that says what holds now. Where an entry of yours and a line here differ,"
    " yours is the newer one and wins."
)
INCOMPLETE = (
    "Some of these lines may be missing or out of date: a file could not be read, or holds more than fits. Tell the"
    " person that the memory kept in Git needs a look."
)


class MemoryFileError(ValueError):
    """A file that cannot be read as memory. The message says where and why, never what an entry holds."""


class Line(NamedTuple):
    """One fact, and the agents that read it: their names, or ``ALL`` alone."""

    text: str
    agents: frozenset[str]


def filename(target: str) -> str:
    return f"{target}.yaml"


def files(root: Path) -> list[tuple[str, Path]]:
    """``(target, file)`` of all that the agents of the Hermes root ``root`` read.

    Targets come in the order of ``TARGETS``, each with its public file and then the overlay's where it is linked.
    """
    found = []
    for target in TARGETS:
        found.append((target, PUBLIC_DIR / filename(target)))
        overlay = root / OVERLAY_DIR / filename(target)
        if overlay.exists() or overlay.is_symlink():
            found.append((target, overlay))
    return found


def read(path: Path) -> list[Line]:
    """Every line of one file, in its order. One without entries is ``[]``: a file with nothing in it is refused."""
    try:
        data = yaml.safe_load(path.read_text(encoding="utf-8"))
    except (OSError, ValueError, yaml.YAMLError) as error:  # ValueError: undecodable bytes, or an impossible date
        raise MemoryFileError(f"{path} cannot be read ({type(error).__name__})") from error
    if not isinstance(data, list):
        raise MemoryFileError(f"{path} must be a list of entries")
    return [_line(entry, f"entry {number} of {path}") for number, entry in enumerate(data, 1)]


def _line(entry: Any, where: str) -> Line:
    if not isinstance(entry, dict) or set(entry) != FIELDS:
        raise MemoryFileError(f"{where} must hold `text` and `agents`, and nothing else")
    text, agents = entry["text"], entry["agents"]
    if not isinstance(text, str) or not text.strip():
        raise MemoryFileError(f"{where}: `text` must be a sentence")
    names = [ALL] if agents == ALL else agents
    if not isinstance(names, list) or not names or not all(isinstance(name, str) and name for name in names):
        raise MemoryFileError(f"{where}: `agents` must be `{ALL}` or a list of agents")
    if ALL in names and agents != ALL:
        raise MemoryFileError(f"{where}: `{ALL}` stands alone, not in a list")
    return Line(" ".join(text.split()), frozenset(names))


def lines_for(agent: str, lines: Iterable[Line]) -> list[str]:
    """The texts that ``agent`` reads, in their order."""
    return [line.text for line in lines if ALL in line.agents or agent in line.agents]


def section(texts: Mapping[str, Sequence[str]], incomplete: bool = False) -> str:
    """The text a prompt gets from one agent's lines by target, empty where there is nothing to say.

    What is too long for the runtime loses its last lines here, and says that it is incomplete.
    """
    shown = [(target, line) for target in TARGETS for line in texts.get(target, ())]
    while shown or incomplete:
        parts = [HEAD]
        for target, heading in TARGETS.items():
            items = [f"- {line}" for of, line in shown if of == target]
            if items:
                parts.append("\n".join([heading, *items]))
        if incomplete:
            parts.append(INCOMPLETE)
        text = "\n\n".join(parts)
        if len(text) <= MAX_CHARS:
            return text
        shown.pop()
        incomplete = True
    return ""
