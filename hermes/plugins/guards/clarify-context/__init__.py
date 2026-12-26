"""Refuse a question card that does not stand alone.

The person sees a ``clarify`` card's question and choices and never the model's reasoning, and what a model writes
beside the call may not reach them either (docs/decisions/questions-stand-alone.md). "Shall I write from this outline?"
is then a question about something nobody sees. So a card opens with what it is about, on a line of its own, and one
that does not is refused with the two ways to ask.

The guard reads no wording: it looks for the line, not at what the line says. Of several questions in one call only the
first is looked at, since the person reads the form from the top.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

BARE_CARD = (
    "Blocked: this card does not stand alone. The person sees its question and choices, never your reasoning, and text"
    " you write beside the call may not reach them. When the card can say everything, call clarify again and open the"
    " question with what it is about, on a line of its own, then ask. When they must read something first (a plan, a"
    " draft, options that need explaining, a file), use no card: write it as your reply, ask below it in plain words"
    " and end your turn."
)


def _first_question(args: Any) -> str | None:
    """The text of the call's first question; None for a call the tool itself refuses."""
    questions = args.get("questions") if isinstance(args, Mapping) else None
    first = questions[0] if isinstance(questions, list) and questions else None
    text = first.get("question") if isinstance(first, Mapping) else None
    return text.strip() if isinstance(text, str) and text.strip() else None


def _guard_clarify(**kwargs: Any) -> dict[str, str] | None:
    if kwargs.get("tool_name") != "clarify":
        return None
    question = _first_question(kwargs.get("args"))
    if question is None or "\n" in question:
        return None
    return {"action": "block", "message": BARE_CARD}


def register(ctx: Any) -> None:
    """Refuse a ``clarify`` call whose first question has no opening line that says what it is about."""
    ctx.register_hook("pre_tool_call", _guard_clarify)
