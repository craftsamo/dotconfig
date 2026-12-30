"""The table of the approval cards' words: complete and without a dead entry, read from the card builders'
source, and what ``Words`` does with it."""

from __future__ import annotations

import ast
import importlib.util
from pathlib import Path
import string

ROOT = Path(__file__).resolve().parents[1]
BUILDERS = ("signer.py", "seeds.py", "hl_trader.py", "hl_mandate.py", "hl_moves.py")

_spec = importlib.util.spec_from_file_location("web3_words_table_test", ROOT / "words.py")
words = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(words)


def literals(node) -> list[str]:
    """The templates an argument spells out: a text, or either side of a choice. A name or a lookup spells
    none: what it holds is marked where it is written."""
    if isinstance(node, ast.IfExp):
        return literals(node.body) + literals(node.orelse)
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return [node.value]
    assert not isinstance(node, (ast.JoinedStr, ast.BinOp)), f"line {node.lineno}: a template is built from parts"
    return []


def given() -> set[str]:
    found = set()
    for name in BUILDERS:
        for node in ast.walk(ast.parse((ROOT / name).read_text(encoding="utf-8"))):
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id in ("say", "mark"):
                found.update(literals(node.args[0]))
    return found


def test_every_template_the_cards_use_has_japanese_and_no_entry_is_unused():
    templates = given()
    assert sorted(templates - set(words.JAPANESE)) == []
    assert sorted(set(words.JAPANESE) - templates) == []


def test_a_japanese_entry_takes_its_templates_values_all_of_them():
    def names(text):
        return {field for _, field, _, _ in string.Formatter().parse(text) if field is not None}

    assert [key for key, value in words.JAPANESE.items() if names(value) != names(key)] == []


def test_words_are_japanese_only_when_asked_and_only_for_the_table():
    assert words.Words("ja")("Name: {name}", name="{x} Name: y") == "名前: {x} Name: y"
    assert words.Words("ja")("a ticker") == "a ticker"
    for language in (None, "en", "fr", "JA", ["ja"]):
        assert words.Words(language)("Name: {name}", name="y") == "Name: y", language
