"""person-turns: what acts on the machine, only in a turn the person started.

The guard of an account's tools refuses their writes in a turn another agent, a group chat, a schedule or a webhook
started. The terminal and a browser signed in as the person are a way around it, and few of their steps ask for a
card; a file written in the right place runs later. A profile's tool lists do not close that way: another agent's
message runs in the agent's own chat, on the tools of that chat, and a scheduled job may name toolsets of its own.

In a profile that enables this guard a call of one of these tools is refused in every turn that
``plugins/_shared/human_gate.py`` ``automatic_turn`` names, one it cannot read included: there the agent reads and
answers. The turns Hermes starts by itself in the person's chat (a command that finished, a teammate's answer to the
agent) carry on what the person asked for, and the tools stay there. Not so in the turn a card's report starts:
another agent wrote its text, so ``automatic_turn`` names it.

A Kanban run that no other door started is the one exception: there ``write_file`` and ``patch`` act where every place
the call names (``plugins/_shared/file_targets.py``) lies below a job folder (``plugins/_shared/workspace_layout.py``
``in_job_folder``), and nowhere else. A link itself is neither deleted nor moved, links are followed as they lead at
the time of the check, and a call that cannot be checked is refused.

The guard takes no setting, asks nobody and registers no tool. The names are the runtime's, and the tests hold them
to its toolsets.
"""

from __future__ import annotations

import importlib.util
import logging
from pathlib import Path
import sys

PLUGINS = Path(__file__).resolve().parents[2]

# How every tool of the runtime's browser toolset starts.
BROWSER = "browser_"
CARD_WRITES_ONLY = "In a Kanban run this agent writes files only in a job folder"

logger = logging.getLogger(__name__)


def _load(name: str, path: Path):
    if name not in sys.modules:
        spec = importlib.util.spec_from_file_location(name, path)
        module = importlib.util.module_from_spec(spec)
        sys.modules[name] = module
        spec.loader.exec_module(module)
    return sys.modules[name]


human_gate = _load("hermes_human_gate", PLUGINS / "_shared" / "human_gate.py")
file_targets = _load("hermes_file_targets", PLUGINS / "_shared" / "file_targets.py")
workspace_layout = _load("hermes_workspace_layout", PLUGINS / "_shared" / "workspace_layout.py")

# The writes of the runtime's file toolset, its toolsets terminal, code_execution and computer_use, and screen_listen,
# which hears and records what the person has open.
HANDS = file_targets.WRITE_TOOLS | {"terminal", "process_manage", "execute_code", "computer_use", "screen_listen"}


def _block(tool: str, why: str) -> dict[str, str]:
    return {"action": "block", "message": f"{tool}: not run. {why}"}


def _card_refusal(tool: str, args, task_id) -> str | None:
    """Why a Kanban run's file write is not run, or None where every place it acts on lies below a job folder."""
    try:
        layout = workspace_layout.load()
        targets = file_targets.targets(tool, args, task_id)
        if not targets:
            return f"{CARD_WRITES_ONLY}, and this call names no path to check. Nothing was done."
        for target in targets:
            # No path: the tool reaches the file in a container or on a remote host.
            if target.path is None or not layout.in_job_folder(target.path):
                job = f"{workspace_layout.JOB_DIR}/<YYYYMMDD>-<job>/"
                return (f"{CARD_WRITES_ONLY}, {layout.root.resolve()}/{job} or a Group's {job} outside a sensitive "
                        f"area, and {target.text} is outside one. Save it there and name the file in the card's "
                        f"summary.")
            if target.path.is_symlink():  # a write's path is resolved: only a delete and a move keep the link
                return f"{target.text} is a link, which this agent neither deletes nor moves."
    except file_targets.UnclearHeader as exc:
        return str(exc)
    except Exception as exc:  # noqa: BLE001 - fail closed: the runtime lets a call go on when a hook raises
        logger.warning("person-turns could not check %s: %s", tool, exc)
        return f"{CARD_WRITES_ONLY}, and this call could not be checked. Nothing was done."
    return None


def gate(tool_name="", args=None, task_id=None, **_kwargs):
    """pre_tool_call: a block for one of these tools in a turn no person started, save a Kanban run's write below a
    job folder."""
    tool = tool_name if isinstance(tool_name, str) else ""
    if tool not in HANDS and not tool.startswith(BROWSER):
        return None
    reason = human_gate.automatic_turn()
    if reason is None:
        return None
    if tool in file_targets.WRITE_TOOLS:
        reason = human_gate.automatic_turn(allow={human_gate.KANBAN})  # names the door that shuts a card's write too
        if reason is None:
            refused = _card_refusal(tool, args, task_id)
            return _block(tool, refused) if refused else None
    return _block(tool, (
        f"This agent uses the terminal, the browser and the screen only in a turn the person started, writes files "
        f"only in such a turn or, in a Kanban run, in a job folder, and {reason}. Nothing was done; go on with the "
        f"tools that read, and say in the answer what they could not reach."))


def register(ctx):
    ctx.register_hook("pre_tool_call", gate)
