"""A question card is refused unless it opens with what it is about, on a line of its own."""

from __future__ import annotations

import importlib.util
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("clarify_context_test", ROOT / "__init__.py")
plugin = importlib.util.module_from_spec(spec)
spec.loader.exec_module(plugin)

BARE = "この構成で本文を書いてよいですか。"
WHOLE = f"朝の散歩の記事、構成案 v1（導入、朝の光、歩く量、始め方）についてです。\n{BARE}"
CHOICES = ["この構成で書く", "構成を直す"]


def ask(args: Any, tool: str = "clarify") -> dict[str, str] | None:
    hooks: dict[str, Any] = {}
    plugin.register(SimpleNamespace(register_hook=hooks.__setitem__))
    assert set(hooks) == {"pre_tool_call"}
    return hooks["pre_tool_call"](tool_name=tool, args=args, session_id="s1")


def call(*questions: str) -> dict[str, Any]:
    return {"questions": [{"question": question, "choices": CHOICES} for question in questions]}


@pytest.mark.parametrize("question", (BARE, f"\n{BARE}\n", "Proceed?"))
def test_a_question_without_an_opening_line_is_refused_with_both_ways_to_ask(question: str) -> None:
    refusal = ask(call(question))
    assert refusal is not None and refusal["action"] == "block"
    for told in ("on a line of its own", "write it as your reply", "end your turn"):
        assert told in refusal["message"]


@pytest.mark.parametrize("question", (WHOLE, "Icon for the app, no text in it.\n\nWhich colours?"))
def test_a_question_that_opens_with_what_it_is_about_goes_out(question: str) -> None:
    assert ask(call(question)) is None


def test_only_the_first_question_of_a_form_needs_the_line() -> None:
    assert ask(call(WHOLE, "語り口はどちらにしますか。")) is None
    assert ask(call("語り口はどちらにしますか。", WHOLE)) is not None


@pytest.mark.parametrize("args", (
    None, {}, {"questions": []}, {"questions": "Proceed?"}, {"questions": ["Proceed?"]}, {"questions": [{}]},
    {"questions": [{"question": " "}]}, {"questions": [{"question": 3}]}), ids=repr)
def test_a_call_the_tool_refuses_itself_is_left_to_it(args: Any) -> None:
    assert ask(args) is None


def test_no_other_tool_is_judged() -> None:
    assert ask(call(BARE), tool="terminal") is None
