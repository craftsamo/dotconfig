"""opencode-tools-guard: what the third-party ``opencode-tools`` plugin leaves to Hermes.

``opencode-tools`` (installed outside this repo, at ``~/.hermes/plugins/opencode-tools``) registers the
``opencode_*`` tools that read and drive runs of the local OpenCode service. Its reads show the service,
runs, requests, instructions, history and grants; its writes start, steer, interrupt and fork a run, answer
a request, set or remove an instruction, enter or leave a worktree, and create or revoke a grant. Its own
``pre_tool_call`` hook puts every write on its own approval card, refuses delegated subagents and sessions on
the a2a, api_server and webhook surfaces, and leaves "is a person there to answer the card" to Hermes, which
approves a card unasked under YOLO, ``approvals.mode: off``, cron and ``hermes -z``. This plugin stays
separate so that a plugin update never touches the policy, and it adds what that plugin does not do:

- an ``opencode-tools`` write is refused where nobody can answer a card or a turn an automatic door started
  (``human_gate``: another agent's delivery, a group chat, Kanban, a card's report, cron, a webhook) and to an
  inbound A2A request, forwarded ones included; the reads stay open to all of them. The reads are named one by one,
  and any other ``opencode_*`` tool counts as a write, so a tool the plugin adds later fails closed.
- a write is refused in a turn Hermes started by itself in the agent's own chat (``wakes.py``: a delivered
  cron report, ``/loop``, ``/goal``, a heartbeat, a Kanban event, a background process's notification and with
  it a teammate's reply, a delegation's result), and in one a hidden prompt or a spoken request started.
  ``human_gate`` names none of these but a card's report, since a card raised there can still be answered; an
  approval kept for these tools in ``command_allowlist`` raises none. Only a turn the person typed and one a run's
  own notice started write.
- a write in a resident reconcile-only turn is refused, except ``opencode_run_interrupt``: the turn may read
  its runs and stop any that still run, never start, steer, fork, answer or change one. The turn kind is
  ``RESIDENT_TURN_KIND``, which ``specialist-call`` sets for a reconcile turn and this guard reads through
  ``plugins/_shared/turn_env.py``.
- the progress line shows only the operation: the package registers no preview, so Hermes would print the
  first argument named ``text`` or ``name`` into the chat. Each read shows its ``method`` choice and each
  write a fixed label (``plugins/_shared/tool_preview.py``); a brief, message, reason or path never reaches it.

This guard does not guard the terminal. The terminal can still reach the OpenCode service (``opencode``
itself) as it always could, so a terminal rule on the package's CLI alone would protect nothing; the run's
own permission rules and the cards are the control. Hermes collects every plugin's ``pre_tool_call`` result
and a valid ``block`` from any of them wins over any ``approve``, with no card shown and before any kept
approval is looked up, so this guard needs no card of its own. The hook never raises: where it cannot check an
``opencode-tools`` write, it blocks.
"""

from __future__ import annotations

import importlib.util
import logging
from pathlib import Path
import sys

PLUGINS = Path(__file__).resolve().parents[2]
PREFIX = "opencode_"
READS = frozenset({
    "opencode_service_read",
    "opencode_run_read",
    "opencode_request_read",
    "opencode_instruction_read",
    "opencode_history_read",
    "opencode_grant_read",
})

# A resident reconcile-only turn reads its runs and stops those that still run; nothing else changes.
RECONCILE_ALLOWED = frozenset({"opencode_run_interrupt"})
TURN_KIND_ENV = "RESIDENT_TURN_KIND"
RECONCILE_KIND = "reconcile"

# Progress lines: the declared choices of a tool's `method`, and a fixed label for each other tool.
METHODS = {
    "opencode_service_read": ("status", "agents", "providers", "models", "ready"),
    "opencode_run_read": ("list", "get", "wait", "messages", "changes"),
    "opencode_request_read": ("list", "get"),
    "opencode_instruction_read": ("list", "get"),
    "opencode_history_read": ("list", "get", "usage"),
    "opencode_grant_read": ("list", "log"),
}
LABELS = {
    "opencode_run_start": "start run",
    "opencode_run_start_write": "start write run",
    "opencode_run_steer": "steer",
    "opencode_run_interrupt": "interrupt",
    "opencode_run_fork": "fork",
    "opencode_request_reply": "answer request",
    "opencode_instruction_set": "set instruction",
    "opencode_instruction_remove": "remove instruction",
    "opencode_worktree_enter": "enter worktree",
    "opencode_worktree_leave": "leave worktree",
    "opencode_grant_create": "grant",
    "opencode_grant_revoke": "revoke grant",
}

RECONCILE_MESSAGE = (
    "This resident turn is reconcile-only: read your runs and interrupt any that still run; "
    "never start, steer, fork, answer or change a run."
)
UNCHECKED_MESSAGE = "The opencode-tools guard could not check this call, so it was not run."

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
turn_env = _load("hermes_turn_env", PLUGINS / "_shared" / "turn_env.py")
wakes = _load("hermes_opencode_tools_wakes", Path(__file__).resolve().parent / "wakes.py")


def _inbound_peer() -> bool:
    """A peer agent's A2A request, the adapter's or a forwarded named-profile's, never writes on the user's
    machine through opencode-tools. ``human_gate`` recognizes both; any other automatic door, and a turn whose
    signals cannot be read, is refused by ``human_gate.no_human`` below."""
    return human_gate.automatic_turn() == human_gate.AUTOMATIC_LABELS["a2a"]


def _is_write(tool: str) -> bool:
    """An opencode-tools tool that is not a named read: any ``opencode_*`` tool bar the reads."""
    return tool.startswith(PREFIX) and tool not in READS


def _block(message: str) -> dict[str, str]:
    return {"action": "block", "message": message}


def _check(tool: str):
    if not _is_write(tool):
        return None
    if _inbound_peer():
        return _block(f"{tool} is not available to inbound A2A requests")
    if turn_env.value(TURN_KIND_ENV) == RECONCILE_KIND and tool not in RECONCILE_ALLOWED:
        return _block(f"{tool}: {RECONCILE_MESSAGE}")
    reason = human_gate.automatic_turn()
    if reason:
        return _block(human_gate.refusal(tool, reason))
    # Before the presence check, which refuses some of these turns too, but only as "nobody is present".
    reason = wakes.started_by_hermes()
    if reason:
        return _block(wakes.refusal(tool, reason))
    reason = human_gate.no_human()
    if reason:
        return _block(human_gate.refusal(tool, reason))
    return None


def gate(tool_name="", args=None, **kwargs):
    """pre_tool_call: a block for an opencode-tools write nobody can answer, for a write of an inbound A2A
    request, for a write other than an interrupt in a reconcile-only turn and for a write in a turn neither the
    person typed nor a run's notice started. Where the check itself fails, a write is blocked and every other call
    goes on."""
    tool = tool_name if isinstance(tool_name, str) else ""
    try:
        return _check(tool)
    except Exception as exc:  # noqa: BLE001 - fail closed for what the guard protects
        logger.warning("opencode-tools-guard could not check %s: %s", tool, exc)
        return _block(UNCHECKED_MESSAGE) if _is_write(tool) else None


def register(ctx):
    ctx.register_hook("pre_tool_call", gate)
    for tool, methods in METHODS.items():
        schema = {
            "name": tool,
            "parameters": {
                "type": "object",
                "properties": {"method": {"type": "string", "enum": list(methods)}},
            },
        }
        tool_preview.enums(tool, schema, "method")
    for tool, label in LABELS.items():
        tool_preview.fixed(tool, label)
