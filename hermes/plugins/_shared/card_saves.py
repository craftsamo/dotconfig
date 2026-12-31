"""card_saves: the saves a Kanban run may make on an answer the person kept.

A card's run reaches nobody, so a write that waits for an approval is refused there. A call in ``TABLE`` is the
exception, where the person answered "always" for its rule key on the approval of such a call in their own chat with
the agent. Each entry makes something new and private that the person goes on with. Rewriting, deleting, publishing,
scheduling and sending are never in it. The table is code and no setting, since an agent may edit its own settings.

Shared by the plugins that make those saves (each loads this file by path; it is not a plugin and has no manifest).
It fails closed: a turn that cannot be read opens nothing. A kept answer counts as the runtime's gate counts it.
"""

from __future__ import annotations

import importlib.util
import logging
from pathlib import Path
import sys

# Tool -> the actions of it that a card may make.
TABLE: dict[str, frozenset[str]] = {"note": frozenset({"create_draft"})}
# What the runtime's approval gate puts before the rule key of a plugin's ``approve`` directive.
KEY_PREFIX = "plugin_rule:"

logger = logging.getLogger(__name__)


def _load(name: str, path: Path):
    if name not in sys.modules:
        spec = importlib.util.spec_from_file_location(name, path)
        module = importlib.util.module_from_spec(spec)
        sys.modules[name] = module
        spec.loader.exec_module(module)
    return sys.modules[name]


human_gate = _load("hermes_human_gate", Path(__file__).resolve().parent / "human_gate.py")


def open_to(tool: str, action: str) -> bool:
    """Whether this call is one of ``TABLE`` that the agent itself makes in the run of a card no other door started."""
    try:
        from agent.delegation_context import owned_kanban_task

        return bool(action in TABLE.get(tool, ()) and owned_kanban_task()
                    and human_gate.automatic_turn()
                    and human_gate.automatic_turn(allow={human_gate.KANBAN}) is None
                    and human_gate.child_refusal(tool) is None)
    except Exception:  # noqa: BLE001 - fail closed on any doubt
        return False


def refusal(tool: str, rule_key: str) -> str | None:
    """The message that refuses ``tool`` in a card, or None where the person's kept answers cover ``rule_key``. Yolo
    and approvals that are off are no kept answer."""
    try:
        from tools.approval import permanently_covers

        if permanently_covers([f"{KEY_PREFIX}{rule_key}"]):
            return None
    except Exception as exc:  # noqa: BLE001 - a gate that cannot be asked covers nothing
        logger.warning("card_saves could not read the kept answers for %s: %s", tool, exc)
    return (f"{tool}: not saved. In a Kanban run this is saved only where the person has allowed it for this target. "
            f"They allow it by answering \"always\" on the approval of the same kind of save in their own chat with "
            f"{human_gate._agent()}. Leave the finished work in the card's folder, and say in the summary that it "
            f"waits and how to allow it.")
