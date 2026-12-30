"""person-turns: what acts on the machine, only in a turn the person started.

The guard of an account's tools refuses their writes in a turn another agent, a group chat, a schedule or a webhook
started. The terminal and a browser signed in as the person are a way around it, and few of their steps ask for a
card; a file written in the right place runs later. A profile's tool lists do not close that way: another agent's
message runs in the agent's own chat, on the tools of that chat, and a scheduled job may name toolsets of its own.

In a profile that enables this guard a call of one of these tools is refused in every turn that
``plugins/_shared/human_gate.py`` ``automatic_turn`` names, one it cannot read included: there the agent reads and
answers. The turns Hermes starts by itself in the person's chat (a command that finished, a teammate's answer to the
agent) carry on what the person asked for, and the tools stay there.

The guard takes no setting, asks nobody and registers no tool. The names are the runtime's, and the tests hold them
to its toolsets.
"""

from __future__ import annotations

import importlib.util
from pathlib import Path
import sys

PLUGINS = Path(__file__).resolve().parents[2]

# The runtime's toolsets terminal, code_execution and computer_use, the writes of its file toolset, and
# screen_listen, which hears and records what the person has open.
HANDS = frozenset({"terminal", "process_manage", "execute_code", "computer_use", "write_file", "patch",
                   "screen_listen"})
# How every tool of the runtime's browser toolset starts.
BROWSER = "browser_"


def _load(name: str, path: Path):
    if name not in sys.modules:
        spec = importlib.util.spec_from_file_location(name, path)
        module = importlib.util.module_from_spec(spec)
        sys.modules[name] = module
        spec.loader.exec_module(module)
    return sys.modules[name]


human_gate = _load("hermes_human_gate", PLUGINS / "_shared" / "human_gate.py")


def gate(tool_name="", **_kwargs):
    """pre_tool_call: a block for one of these tools in a turn no person started."""
    tool = tool_name if isinstance(tool_name, str) else ""
    if tool not in HANDS and not tool.startswith(BROWSER):
        return None
    reason = human_gate.automatic_turn()
    if reason is None:
        return None
    return {"action": "block", "message": (
        f"{tool}: not run. This agent uses the terminal, the browser and the screen and writes files only in a turn "
        f"the person started, and {reason}. Nothing was done; go on with the tools that read, and say in the answer "
        f"what they could not reach.")}


def register(ctx):
    ctx.register_hook("pre_tool_call", gate)
