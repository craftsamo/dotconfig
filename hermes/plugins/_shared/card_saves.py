"""card_saves: the saves a Kanban run may make on an answer the person kept.

A card's run reaches nobody, so a write that waits for an approval is refused there. A call in ``TABLE`` or
``PACKAGE_TOOLS`` is the exception, where the person answered "always" on the approval of such a call in their own chat
with the agent. Each entry makes something new that the person goes on with, a private draft or a note in their own
tracker. Nothing that rewrites, deletes, releases a draft, schedules or sends is in either. An issue or a comment is
public where its repository is, so its guard judges the call as well. Both tables are code and no setting, since an
agent may edit its own settings.

There are two kinds. A plugin of this repository knows its rule key and asks ``open_to`` and ``refusal``. A package
alone knows its key, so its guard asks ``write_refusal``, which lets the call on where an answer for the tool is kept,
and the runtime's gate compares the target.

Shared by the plugins that make those saves and the guards of the packages that do (each loads this file by path; it
is not a plugin and has no manifest). It fails closed: a turn that cannot be read opens nothing. A kept answer counts
as the runtime's gate counts it.
"""

from __future__ import annotations

import importlib.util
import logging
from pathlib import Path
import sys

# Tool -> the actions of it that a card may make.
TABLE: dict[str, frozenset[str]] = {"note": frozenset({"create_draft"})}
# A package's tool that a card may call -> the package whose own hook asks its approval.
PACKAGE_TOOLS: dict[str, str] = {"substack_draft_create": "substack-tools",
                                 "google_gmail_draft_create": "google-tools",
                                 "github_issue_create": "github-tools",
                                 "github_issue_comment": "github-tools"}
# What the runtime's approval gate puts before the rule key of a plugin's ``approve`` directive.
KEY_PREFIX = "plugin_rule:"
# What a kept answer for a package's tool never covers, since the package asks about each such call.
NEVER_COVERED: dict[str, str] = {"substack_draft_create": "a draft with a local image"}

logger = logging.getLogger(__name__)


def _load(name: str, path: Path):
    if name not in sys.modules:
        spec = importlib.util.spec_from_file_location(name, path)
        module = importlib.util.module_from_spec(spec)
        sys.modules[name] = module
        spec.loader.exec_module(module)
    return sys.modules[name]


human_gate = _load("hermes_human_gate", Path(__file__).resolve().parent / "human_gate.py")


def in_card(tool: str) -> bool:
    """Whether the agent itself calls ``tool`` in the run of a card no other door started."""
    try:
        from agent.delegation_context import owned_kanban_task

        return bool(owned_kanban_task()
                    and human_gate.automatic_turn()
                    and human_gate.automatic_turn(allow={human_gate.KANBAN}) is None
                    and human_gate.child_refusal(tool) is None)
    except Exception:  # noqa: BLE001 - fail closed on any doubt
        return False


def open_to(tool: str, action: str) -> bool:
    """Whether this call is one of ``TABLE`` that the agent itself makes in the run of a card no other door started."""
    return isinstance(action, str) and action in TABLE.get(tool, ()) and in_card(tool)


def _not_allowed(tool: str) -> str:
    never = NEVER_COVERED.get(tool)
    except_for = f"That never covers {never}, which is saved in that chat alone. " if never else ""
    return (f"{tool}: not saved. In a Kanban run this is saved only where the person has allowed it for this target. "
            f"They allow it by answering \"always\" on the approval of the same kind of save in their own chat with "
            f"{human_gate._agent()}. {except_for}Leave the finished work in the card's folder, and say in the summary "
            f"that it waits and how to allow it.")


def refusal(tool: str, rule_key: str) -> str | None:
    """The message that refuses ``tool`` in a card, or None where the person's kept answers cover ``rule_key``. Yolo
    and approvals that are off are no kept answer."""
    try:
        from tools.approval import permanently_covers

        if permanently_covers([f"{KEY_PREFIX}{rule_key}"]):
            return None
    except Exception as exc:  # noqa: BLE001 - a gate that cannot be asked covers nothing
        logger.warning("card_saves could not read the kept answers for %s: %s", tool, exc)
    return _not_allowed(tool)


def _gate_refuses_uncovered() -> bool:
    """Whether the runtime's gate refuses a call in this run that no kept answer covers: not under yolo or approvals
    that are off, and not where the run's approval mode lets it pass. False where that cannot be read."""
    try:
        from tools import approval, approval_context

        if approval._yolo_active() or approval_context._get_approval_mode() == "off":
            return False
        return approval._unattended_scan()[1] is not None
    except Exception:  # noqa: BLE001 - fail closed on any doubt
        return False


def _kept_for(tool: str) -> bool:
    """Whether the profile's kept answers hold one for the package's ``tool`` on a target. A key that goes on after the
    target (``:once-…``) names one call alone and is no such answer."""
    start = f"{KEY_PREFIX}{PACKAGE_TOOLS[tool]}:{tool}:["
    try:
        from tools.approval import load_permanent_allowlist

        return any(entry.startswith(start) and entry.endswith("]") for entry in load_permanent_allowlist())
    except Exception as exc:  # noqa: BLE001 - a list that cannot be read covers nothing
        logger.warning("card_saves could not read the kept answers for %s: %s", tool, exc)
        return False


def write_refusal(tool: str) -> str | None:
    """``human_gate.write_refusal`` for the guard of a package, which also lets a tool of ``PACKAGE_TOOLS`` on in a
    card where the person kept an answer for it. The runtime's gate then compares the call's target with the answer, so
    this holds only where that gate would refuse a call no answer covers."""
    if tool not in PACKAGE_TOOLS or not in_card(tool) or not _gate_refuses_uncovered():
        return human_gate.write_refusal(tool)
    return None if _kept_for(tool) else _not_allowed(tool)
