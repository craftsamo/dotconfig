"""Every persona is written as instructions under headings.

Hermes injects ``SOUL.md`` whole, as the first block of the system prompt, and nothing refers to a part of it by a tag. So
a persona opens with ``# SOUL`` and holds ``##`` sections. The overlay's real personas are held to the same form when
``HERMES_PRIVATE_ROOT`` names a checkout of it. What an example says is checked by its agent's own tests.
"""

from __future__ import annotations

import os
import re
from pathlib import Path

import pytest

HERMES = Path(__file__).resolve().parents[2]
EXAMPLES = [HERMES / "SOUL.example.md", *sorted(HERMES.glob("agents/*/SOUL.example.md"))]
SHARED_SECTIONS = ["Identity", "Style", "Avoid", "Defaults"]
AGENT_SECTION = "Role"
# A persona may quote a whole reply, with headings of its own.
FENCED_BLOCK = re.compile(r"^```.*?^```$", re.MULTILINE | re.DOTALL)
TAG_LINE = re.compile(r"^</?[A-Za-z][^>]*>$", re.MULTILINE)


def overlay_personas() -> list[Path]:
    """The overlay's real personas; none without a checkout of it."""
    root = os.environ.get("HERMES_PRIVATE_ROOT")
    if not root:
        return []
    hermes = Path(root) / "hermes"
    return [hermes / "SOUL.md", *sorted(hermes.glob("agents/*/SOUL.md"))]


def prose(persona: Path) -> str:
    return FENCED_BLOCK.sub("", persona.read_text(encoding="utf-8"))


@pytest.mark.parametrize("persona", [*EXAMPLES, *overlay_personas()], ids=lambda path: f"{path.parent.name}/{path.name}")
def test_a_persona_is_written_under_headings_and_not_in_tags(persona: Path) -> None:
    text = prose(persona)
    assert text.startswith("# SOUL\n\n## Identity\n")
    assert re.findall(r"^# .*$", text, re.MULTILINE) == ["# SOUL"]
    assert TAG_LINE.findall(text) == []


@pytest.mark.parametrize("persona", EXAMPLES, ids=lambda path: path.parent.name)
def test_an_example_has_the_shared_sections_and_an_agent_its_role(persona: Path) -> None:
    sections = re.findall(r"^## (.+)$", prose(persona), re.MULTILINE)
    assert sections == SHARED_SECTIONS + ([] if persona.parent == HERMES else [AGENT_SECTION])
