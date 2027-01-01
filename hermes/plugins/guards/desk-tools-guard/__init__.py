"""desk-tools-guard: what the third-party ``desk-tools`` plugin leaves to Hermes.

``desk-tools`` (installed outside this repo, at ``~/.hermes/plugins/desk-tools``) registers the ``desk_*`` tools of
the Workspaces desk: its drafts, inbox and trash, and the records of its projects and people. Its writes move the
person's files and change those records, all on this machine. Its own ``pre_tool_call`` hook answers ``approve`` (its
own card) for each of them and leaves "is a person there to answer the card" to Hermes, which approves a card unasked
under YOLO, ``approvals.mode: off``, cron and ``hermes -z``. This plugin stays separate so that a plugin update never
touches the policy, and it adds what that plugin does not do:

- a write is refused where no person can answer its card or none started the turn, and to a delegated child
  (``human_gate.write_refusal``). The reads are named one by one, and any other ``desk_*`` tool counts as a write, so
  a tool the plugin adds later fails closed.
- an inbound A2A request gets none of these tools, the reads included: they tell of the person's files and of other
  people (``human_gate.inbound_peer``).
- the progress line shows only the operation: a read its ``method``, a write a fixed label
  (``plugins/_shared/tool_preview.py``). Hermes would print the first argument named ``query``, ``path`` or ``name``,
  which here is a person, a project or a file.

Hermes collects every plugin's ``pre_tool_call`` result and a valid ``block`` from any of them wins over any
``approve``, with no card shown, so this guard needs no card of its own. The hook never raises: where it cannot check a
``desk-tools`` call, it blocks it.
"""

from __future__ import annotations

import importlib.util
import logging
from pathlib import Path
import sys

PLUGINS = Path(__file__).resolve().parents[2]
PREFIX = "desk_"

# Progress lines: the declared choices of a read's `method`, and a fixed label for each write.
METHODS = {
    "desk_layout_read": ("view", "check"),
    "desk_draft_read": ("list", "view"),
    "desk_inbox_read": ("list", "view"),
    "desk_trash_read": ("list",),
    "desk_project_read": ("list", "view"),
    "desk_person_read": ("find", "list", "discarded"),
    "desk_grant_read": ("list", "log"),
}
LABELS = {
    "desk_draft_ensure": "open draft",
    "desk_draft_promote": "keep from draft",
    "desk_inbox_move": "move from inbox",
    "desk_trash_add": "to the trash",
    "desk_trash_restore": "from the trash",
    "desk_project_ensure": "add project",
    "desk_project_edit": "edit project",
    "desk_project_link": "link clones",
    "desk_person_ensure": "add person",
    "desk_person_edit": "edit person",
    "desk_person_discard": "discard person",
    "desk_person_restore": "restore person",
    "desk_grant_create": "grant",
    "desk_grant_revoke": "revoke grant",
}
READS = frozenset(METHODS)

UNCHECKED_MESSAGE = "The desk-tools guard could not check this call, so it was not run."

logger = logging.getLogger(__name__)


def _load(name: str, path: Path):
    if name not in sys.modules:
        spec = importlib.util.spec_from_file_location(name, path)
        module = importlib.util.module_from_spec(spec)
        sys.modules[name] = module
        spec.loader.exec_module(module)
    return sys.modules[name]


human_gate = _load("hermes_human_gate", PLUGINS / "_shared" / "human_gate.py")
tool_preview = _load("hermes_tool_preview", PLUGINS / "_shared" / "tool_preview.py")


def _block(message: str) -> dict[str, str]:
    return {"action": "block", "message": message}


def _check(tool: str):
    if human_gate.inbound_peer():
        return _block(f"{tool} is not available to inbound A2A requests")
    refused = None if tool in READS else human_gate.write_refusal(tool)
    return _block(refused) if refused else None


def gate(tool_name="", args=None, **kwargs):
    """pre_tool_call: a block for a desk-tools write nobody can answer, and for every desk-tools call of an inbound A2A
    request or one that cannot be checked."""
    tool = tool_name if isinstance(tool_name, str) else ""
    if not tool.startswith(PREFIX):
        return None
    try:
        return _check(tool)
    except Exception as exc:  # noqa: BLE001 - fail closed for what the guard protects
        logger.warning("desk-tools-guard could not check %s: %s", tool, exc)
        return _block(UNCHECKED_MESSAGE)


def register(ctx):
    ctx.register_hook("pre_tool_call", gate)
    for tool, methods in METHODS.items():
        schema = {
            "name": tool,
            "parameters": {"type": "object", "properties": {"method": {"type": "string", "enum": list(methods)}}},
        }
        tool_preview.enums(tool, schema, "method")
    for tool, label in LABELS.items():
        tool_preview.fixed(tool, label)
