"""What every Japanese approval card is held to, shared by the engine tests that render one."""

from __future__ import annotations

import html
import importlib.util
from pathlib import Path
import re

_spec = importlib.util.spec_from_file_location("web3_words_test", Path(__file__).resolve().parents[1] / "words.py")
words = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(words)


def _english() -> set[str]:
    """Every run of a table key's own text that holds a letter and that no Japanese entry uses."""
    used = "\n".join(words.JAPANESE.values())
    pieces = {piece.strip() for key in words.JAPANESE for piece in re.split(r"\{[^{}]*\}", key)}
    return {piece for piece in pieces if re.search("[A-Za-z]", piece) and piece not in used}


def english_left(card: str) -> list[str]:
    return sorted(piece for piece in _english() if piece in card)


def check(detailed: str, short: str) -> None:
    for card, budget in ((detailed, 480), (short, 290)):
        assert english_left(card) == [], card
        assert len(html.escape(card).encode("utf-16-le")) // 2 <= budget, card
