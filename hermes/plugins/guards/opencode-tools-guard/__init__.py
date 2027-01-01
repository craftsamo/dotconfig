"""opencode-tools-guard: what the third-party ``opencode-tools`` plugin leaves to Hermes.

``opencode-tools`` (installed outside this repo, at ``~/.hermes/plugins/opencode-tools``) registers the
``opencode_*`` tools that read and drive runs of the local OpenCode service. Its reads show the service,
runs, requests, instructions, history and grants; its writes start, steer, interrupt and fork a run, answer
a request, set or remove an instruction, enter or leave a worktree, and create or revoke a grant. Its own
``pre_tool_call`` hook puts every write on its own approval card, refuses delegated subagents and sessions on
the a2a, api_server and webhook surfaces, and leaves "is a person there to answer the card" to Hermes, which
approves a card unasked under YOLO, ``approvals.mode: off``, cron and ``hermes -z``. This plugin stays
separate so that a plugin update never touches the policy, and it adds what that plugin does not do:

- every ``opencode_*`` tool, reads included, is refused to an inbound A2A request, forwarded ones included. The
  reads are open to every other turn. They are named one by one, and any other ``opencode_*`` tool counts as a
  write, so a tool the plugin adds later fails closed.
- four kinds of turn write: one the person typed or spoke, one a run's own notice started, a scheduled job and the
  run of a Kanban card. Every other turn is refused. In a teammate's request and a group chat the refusal says
  that a change of code goes on a card. In the agent's own chat ``wakes.py`` names the turns Hermes started by
  itself (a delivered cron report, ``/loop``, ``/goal``, a heartbeat, a Kanban event, a background process's
  notification and with it a teammate's reply, a delegation's result) and one a hidden prompt started.
  ``human_gate`` names none of these but a card's report, since a card raised there can still be answered; an
  approval kept for these tools in ``command_allowlist`` raises none.
- a scheduled job and a card's run start, steer, interrupt and answer runs, on an answer the person kept and never
  on yolo or approvals that are off, and the two start a number of runs a day together (``jobs.py``).
- a new run starts in one of the agent's copies of a repository alone, in every turn (``place.py``), and no turn
  enters or leaves a worktree: those tools run git outside the sandbox that holds a copy.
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

from collections.abc import Mapping
import importlib.util
import logging
from pathlib import Path
import sys

PLUGINS = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
PREFIX = "opencode_"
READS = frozenset({
    "opencode_service_read",
    "opencode_run_read",
    "opencode_request_read",
    "opencode_instruction_read",
    "opencode_history_read",
    "opencode_grant_read",
})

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

WORKTREE_TOOLS = frozenset({"opencode_worktree_enter", "opencode_worktree_leave"})
NO_WORKTREE = ("A run works in one of your copies of a repository, and this tool runs git outside the sandbox that "
               "holds a copy. Nothing was changed; for another job's place, open another copy with `repository_open`.")
ON_A_CARD = ("A change of code goes on a Kanban card for this agent, whatever it takes, so say that in your answer; "
             "the one who asked, or the person, makes that card.")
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
wakes = _load("hermes_opencode_tools_wakes", HERE / "wakes.py")
place = _load("hermes_opencode_tools_place", HERE / "place.py")
jobs = _load("hermes_opencode_tools_jobs", HERE / "jobs.py")


def _is_write(tool: str) -> bool:
    """An opencode-tools tool that is not a named read: any ``opencode_*`` tool bar the reads."""
    return tool.startswith(PREFIX) and tool not in READS


def _block(message: str) -> dict[str, str]:
    return {"action": "block", "message": message}


def _asked_by_an_agent() -> bool:
    """Whether a teammate's request or a group chat is among the doors that started this turn."""
    behind = human_gate.automatic_turn(allow=set(human_gate.AUTOMATIC_LABELS) - {human_gate.BOT_ROOM})
    return behind not in (None, human_gate.UNREADABLE_TURN)


def _turn_refusal(tool: str) -> str | None:
    """Why a write is not made in a turn that is no job's, or None in one the person typed or spoke and in a run's own
    notice."""
    reason = human_gate.automatic_turn()
    if reason:
        refused = human_gate.refusal(tool, reason)
        return f"{refused} {ON_A_CARD}" if _asked_by_an_agent() else refused
    # Before the presence check, which refuses some of these turns too, but only as "nobody is present".
    reason = wakes.unasked()
    if reason:
        return wakes.refusal(tool, reason)
    reason = human_gate.no_human()
    return human_gate.refusal(tool, reason) if reason else None


def _check(tool: str, args: Mapping, session_id, tool_call_id) -> str | None:
    """Why this call is not run, or None where it goes on."""
    if not tool.startswith(PREFIX):
        return None
    # The other automatic doors are left to the checks below.
    if human_gate.inbound_peer():
        return f"{tool} is not available to inbound A2A requests"
    if not _is_write(tool):
        return None
    if tool in WORKTREE_TOOLS:
        return f"{tool}: not done. {NO_WORKTREE}"
    job = jobs.running()
    if refused := jobs.refusal(tool) if job else _turn_refusal(tool):
        return refused
    if tool not in place.STARTS:
        return None
    # The package ties a session to its caller, so a run that goes on has no place to check.
    session = args.get("session")
    goes_on = isinstance(session, str) and bool(session.strip())
    if not goes_on and (refused := place.refusal(tool, args)):
        return refused
    # Counted last, so a call that is refused for anything else uses none of the day's number.
    if job and (not goes_on or args.get("fork") is True):
        return jobs.count(tool, session_id, tool_call_id)
    return None


def gate(tool_name="", args=None, session_id="", tool_call_id="", **_kwargs):
    """pre_tool_call: a block for any opencode-tools call of an inbound A2A request, for a write in a turn that may not
    make it and for a new run outside a copy. Where the check itself fails, a write is blocked and every other call goes
    on."""
    tool = tool_name if isinstance(tool_name, str) else ""
    try:
        refused = _check(tool, args if isinstance(args, Mapping) else {}, session_id, tool_call_id)
    except Exception as exc:  # noqa: BLE001 - fail closed for what the guard protects
        logger.warning("opencode-tools-guard could not check %s: %s", tool, exc)
        refused = UNCHECKED_MESSAGE if _is_write(tool) else None
    return _block(refused) if refused else None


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
