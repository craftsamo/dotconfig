"""Every agent asks where the person can read it: on a card that stands alone, or below the matter in its final reply.

Hermes' ``clarify`` keeps a question's text and its choices and drops any other argument without a word, and what a
model writes beside the call may never reach the person (docs/decisions/questions-stand-alone.md). What the agents'
texts say is checked here, against the runtime's own tool where it is importable: a re-pin that changes the tool fails
this file, not a person's chat. The overlay's agents are held to the same when ``HERMES_PRIVATE_ROOT`` names a checkout
of it.
"""

from __future__ import annotations

import os
import re
from pathlib import Path

import hermes_yaml as yaml
import pytest

HERMES = Path(__file__).resolve().parents[2]
OVERLAY = Path(os.environ["HERMES_PRIVATE_ROOT"]) / "hermes" if os.environ.get("HERMES_PRIVATE_ROOT") else None
TREES = [root / "agents" for root in (HERMES, OVERLAY) if root]

QUESTION_KEYS = {"question", "choices", "multi_select"}
# A text that sends what a question is about into a field of the question.
INTO_A_FIELD = re.compile(
    r"(?:question(?:'s)?|card(?:'s)?|its|whose) `context`|`context` of (?:a|the) `clarify`|`clarify`[^.]{0,80} `context`")
# What a kernel that names the tool says of it: how a card opens, and why nothing is left beside the call.
KERNEL_RULES = ("on a line of its own", "may not reach")
GUARD = "clarify-context"

TEXTS = sorted(path for tree in TREES for path in tree.rglob("*.md"))
KERNELS = [path for path in TEXTS if path.match("*/skills/pipeline/SKILL.md") and "`clarify`" in path.read_text("utf-8")]
CONFIGS = sorted(path for tree in TREES for path in tree.glob("*/config*.yaml"))


def label(path: Path) -> str:
    return path.as_posix().rsplit("/agents/", 1)[1]


def folded(path: Path) -> str:
    return " ".join(path.read_text(encoding="utf-8").split())


def test_the_runtimes_question_has_no_field_for_what_it_is_about() -> None:
    clarify = pytest.importorskip("tools.clarify_tool", reason="needs the Hermes runtime")
    question = clarify.CLARIFY_SCHEMA["parameters"]["properties"]["questions"]["items"]
    assert set(question["properties"]) == QUESTION_KEYS


def test_the_runtime_marks_the_first_choice_as_the_recommended_one() -> None:
    clarify = pytest.importorskip("tools.clarify_tool", reason="needs the Hermes runtime")
    assert clarify.mark_recommended(["one", "two"]) == [f"one {clarify.RECOMMENDED_LABEL}", "two"]


@pytest.mark.parametrize("path", [*TEXTS, *CONFIGS], ids=label)
def test_no_text_puts_the_matter_into_a_field_of_the_question(path: Path) -> None:
    assert INTO_A_FIELD.findall(folded(path)) == []


@pytest.mark.parametrize("kernel", KERNELS, ids=label)
def test_a_kernel_that_asks_says_how_a_card_stands_alone(kernel: Path) -> None:
    text = folded(kernel)
    for rule in KERNEL_RULES:
        assert rule in text, rule


@pytest.mark.parametrize("config", CONFIGS, ids=label)
def test_an_agent_that_can_ask_runs_the_guard(config: Path) -> None:
    settings = yaml.safe_load(config.read_text(encoding="utf-8"))
    asks = any("clarify" in tools for tools in settings["platform_toolsets"].values() if isinstance(tools, list))
    assert not asks or GUARD in settings["plugins"]["enabled"]
