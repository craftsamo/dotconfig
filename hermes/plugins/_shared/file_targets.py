"""The files a file tool call acts on, as the runtime will read them.

A guard that judges a path must see the one the tool will use: a relative path is anchored at the task's own
directory and not at the process's, a V4A patch carries its paths in the headers of its body, and a delete or a
move acts on a directory entry, so a link in its last place is the file acted on.
"""

from __future__ import annotations

from collections.abc import Iterator, Mapping
import os
from pathlib import Path
import re
from typing import Any, NamedTuple

WRITE_TOOLS = frozenset({"write_file", "patch"})
READ_TOOLS = frozenset({"read_file", "search_files"})

# The runtime's markers (``tools/builtin/files/v4a.py`` ``_OP_MARKERS``), with what follows the colon whole.
_V4A_HEADER = re.compile(r"\*\*\*\s*(Update|Add|Delete|Move)\s+File:(.*)")
_ARROW = "->"


class UnclearHeader(ValueError):
    """A patch header that names its files otherwise than its line shows them.

    Before it parses a patch the runtime rewrites the headers with a pattern that runs over line ends
    (``tools/builtin/files/tool.py`` ``_V4A_MOVE_HEADER_RE``): a move split after its arrow becomes one, and an arrow
    inside a path splits the move somewhere else.
    """

    def __init__(self) -> None:
        super().__init__('Put each "*** ... File:" header whole on its own line, a move as '
                         '"*** Move File: <from> -> <to>", with no other "->" in either path.')


class Target(NamedTuple):
    text: str  # the path as the call gave it
    path: Path | None  # where the tool will act; None in a container or on a remote host


def targets(tool_name: str, args: Mapping[str, Any], task_id: str | None = None) -> list[Target]:
    """What a file tool call acts on, in order: the ``path`` of a read, or that of a write and then the headers of its
    V4A body, both sides of a move.

    Raises ``UnclearHeader`` for a patch whose headers do not say it.
    """
    found = []
    for text, operation in _named(tool_name, args):
        target = Target(text, _resolve(text, task_id, entry=operation in ("Delete", "Move")))
        if operation == "Move" and _ARROW in str(target.path):  # the runtime puts the resolved path in the header
            raise UnclearHeader
        found.append(target)
    return found


def _named(tool_name: str, args: Mapping[str, Any]) -> Iterator[tuple[str, str]]:
    """Each path text of a call with the patch operation that names it, ``""`` for the call's own ``path``."""
    if tool_name not in WRITE_TOOLS | READ_TOOLS or not isinstance(args, Mapping):
        return
    path = args.get("path")
    if tool_name in READ_TOOLS:
        # The runtime reads the task's own directory for a blank path, and for the missing one of a search.
        if (path is None and tool_name == "search_files") or (isinstance(path, str) and not path.strip()):
            path = "."
        if isinstance(path, str):
            yield path, ""
        return
    if isinstance(path, str) and path:
        yield path, ""
    body = args.get("patch")
    if tool_name != "patch" or not isinstance(body, str):
        return
    for line in body.split("\n"):
        header = _V4A_HEADER.match(line)
        if not header:
            continue
        operation = header[1]
        sides = [side.strip() for side in header[2].split(_ARROW)] if operation == "Move" else [header[2].strip()]
        if not all(sides) or len(sides) != (2 if operation == "Move" else 1):
            raise UnclearHeader
        for side in sides:
            yield side, operation


def _resolve(text: str, task_id: str | None, entry: bool) -> Path | None:
    """``text`` as the tool resolves it for the task: links followed, the last one kept for an ``entry``."""
    try:
        from terminal_backends.workspace_paths import _resolve_entry_for_task, _resolve_path_for_task
    except ImportError:
        path = Path(os.path.expanduser(text))
        if entry and path.name not in ("", ".."):
            return path.parent.resolve() / path.name
        return path.resolve()
    resolver = _resolve_entry_for_task if entry else _resolve_path_for_task
    found = resolver(text, task_id or "default")
    if not isinstance(found, Path):
        return None  # A container's or a remote host's path, which names nothing on this host.
    return found if entry else found.resolve()
