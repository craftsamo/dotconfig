"""kept_answers: whether an answer the person kept holds a package's call in a run nobody watches, a card's or a
scheduled job's.

A package alone knows the rule key of its call, so a guard cannot tell that the target is covered. It asks two things
here: that the profile keeps an answer for the tool at all, and that the runtime's gate, which then compares the target,
would refuse a call no answer covers.

Shared by ``card_saves`` and the guard of a package that starts runs (each loads this file by path; it is not a plugin
and has no manifest). It fails closed: what cannot be read covers nothing.
"""

from __future__ import annotations

import logging

# What the runtime's approval gate puts before the rule key of a plugin's ``approve`` directive.
KEY_PREFIX = "plugin_rule:"

logger = logging.getLogger(__name__)


def gate_refuses_uncovered() -> bool:
    """Whether the runtime's gate refuses a call in this run that no kept answer covers: not under yolo or approvals
    that are off, and not where the run's approval mode lets it pass. False where that cannot be read."""
    try:
        from tools import approval, approval_context

        if approval._yolo_active() or approval_context._get_approval_mode() == "off":
            return False
        return approval._unattended_scan()[1] is not None
    except Exception:  # noqa: BLE001 - fail closed on any doubt
        return False


def kept_for(package: str, tool: str) -> bool:
    """Whether the profile's kept answers hold one for the ``package``'s ``tool`` on a target. A key that goes on after
    the target (``:once-…``) names one call alone and is no such answer."""
    start = f"{KEY_PREFIX}{package}:{tool}:["
    try:
        from tools.approval import load_permanent_allowlist

        return any(entry.startswith(start) and entry.endswith("]") for entry in load_permanent_allowlist())
    except Exception as exc:  # noqa: BLE001 - a list that cannot be read covers nothing
        logger.warning("kept_answers could not read the kept answers for %s: %s", tool, exc)
        return False
