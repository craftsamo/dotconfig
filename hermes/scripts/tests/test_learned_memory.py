"""learned_memory: what the agents of a Hermes root learned by themselves, and the room each file has left.

Homes are built under ``tmp_path``; some tests take the runtime's own store and defaults, so a change of its format or
limits fails here.
"""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import pytest

HERMES = Path(__file__).resolve().parents[2]
SCRIPT = HERMES / "scripts" / "learned_memory.py"

if "hermes_learned_memory" not in sys.modules:
    spec = importlib.util.spec_from_file_location("hermes_learned_memory", SCRIPT)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    sys.modules["hermes_learned_memory"] = module
    spec.loader.exec_module(module)
learned = sys.modules["hermes_learned_memory"]

DEFAULTS = [2200, 1375]


def write(home: Path, filename: str, content: str | bytes) -> Path:
    path = home / "memories" / filename
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(content.encode("utf-8") if isinstance(content, str) else content)
    return path


def configure(home: Path, content: str) -> None:
    home.mkdir(parents=True, exist_ok=True)
    (home / "config.yaml").write_text(content, encoding="utf-8")


def test_entries_are_split_and_stripped(tmp_path: Path) -> None:
    write(tmp_path, "MEMORY.md", "  One. \n§\n\n§\nTwo,\nof two lines; a § stays.\n\n§\nThree.\n")
    write(tmp_path, "USER.md", "Prefers tea.")
    memory, user = learned.stores(tmp_path)
    assert (memory.target, memory.path) == ("memory", tmp_path / "memories" / "MEMORY.md")
    assert (user.target, user.path) == ("user", tmp_path / "memories" / "USER.md")
    assert memory.entries == ["One.", "Two,\nof two lines; a § stays.", "Three."]
    assert user.entries == ["Prefers tea."]


def test_a_bom_is_no_part_of_the_first_entry(tmp_path: Path) -> None:
    write(tmp_path, "MEMORY.md", "\ufeffOne.\n§\nTwo.")
    assert learned.stores(tmp_path)[0].entries == ["One.", "Two."]


def test_a_repeated_entry_counts_once(tmp_path: Path) -> None:
    write(tmp_path, "MEMORY.md", "One.\n§\nTwo.\n§\nOne.")
    memory = learned.stores(tmp_path)[0]
    assert (memory.entries, memory.used) == (["One.", "Two."], len("One.\n§\nTwo."))


@pytest.mark.parametrize("content", [None, "", "\n§\n"], ids=["absent", "empty", "blank"])
def test_a_file_without_entries_has_none(tmp_path: Path, content) -> None:
    if content is not None:
        write(tmp_path, "MEMORY.md", content)
    memory = learned.stores(tmp_path)[0]
    assert (memory.entries, memory.used, memory.readable) == ([], 0, True)


def test_a_file_that_cannot_be_read_is_told_apart_from_an_empty_one(tmp_path: Path) -> None:
    write(tmp_path, "MEMORY.md", b"One.\xff\xfe\x00")
    memory, user = learned.stores(tmp_path)
    assert (memory.entries, memory.used, memory.readable) == ([], 0, False)
    assert user.readable


def test_used_counts_the_delimiters(tmp_path: Path) -> None:
    write(tmp_path, "MEMORY.md", "abc\n§\nde")
    assert learned.stores(tmp_path)[0].used == len("abc\n§\nde")


def test_the_limits_are_those_of_the_configuration(tmp_path: Path) -> None:
    configure(tmp_path, "memory:\n  memory_char_limit: 300\n  user_char_limit: '200'\n")
    assert [store.limit for store in learned.stores(tmp_path)] == [300, 200]


@pytest.mark.parametrize(
    "config",
    [
        None,
        "memory: [",
        "- a list",
        "memory: text",
        "memory: {}",
        "memory:\n  memory_char_limit: 0\n  user_char_limit: -5\n",
        "memory:\n  memory_char_limit: many\n  user_char_limit: true\n",
    ],
)
def test_the_limits_default_without_a_positive_number(tmp_path: Path, config: str | None) -> None:
    if config is not None:
        configure(tmp_path, config)
    assert [store.limit for store in learned.stores(tmp_path)] == DEFAULTS


def test_the_root_home_comes_first_then_the_profiles_by_name(tmp_path: Path) -> None:
    for name in ("writer", "assistant", ".trash"):
        (tmp_path / "profiles" / name).mkdir(parents=True)
    (tmp_path / "profiles" / "notes.txt").write_text("", encoding="utf-8")
    assert learned.profile_homes(tmp_path) == [
        ("default", tmp_path),
        ("assistant", tmp_path / "profiles" / "assistant"),
        ("writer", tmp_path / "profiles" / "writer"),
    ]


def test_a_root_without_profiles_has_its_own_home(tmp_path: Path) -> None:
    assert learned.profile_homes(tmp_path) == [("default", tmp_path)]


def test_the_root_of_a_home(tmp_path: Path) -> None:
    assert learned.hermes_root(tmp_path / "profiles" / "writer") == tmp_path
    assert learned.hermes_root(tmp_path) == tmp_path


def test_the_delimiter_is_the_runtimes() -> None:
    from tools.memory_tool import ENTRY_DELIMITER

    assert learned.DELIMITER == ENTRY_DELIMITER


def test_the_default_limits_are_the_runtimes() -> None:
    from hermes_cli.config_defaults import DEFAULT_CONFIG

    defaults = DEFAULT_CONFIG["memory"]
    assert [kind.default_limit for kind in learned.KINDS] == [defaults[kind.limit_key] for kind in learned.KINDS]


def test_a_file_of_the_runtimes_store_comes_back_entry_by_entry(tmp_path: Path, monkeypatch) -> None:
    from tools.memory_tool import load_on_disk_store

    monkeypatch.setenv("HERMES_HOME", str(tmp_path))
    store = load_on_disk_store()
    for target, entry in (("memory", "One."), ("memory", "Two,\nof two lines."), ("user", "Prefers tea.")):
        assert store.add(target, entry)["success"]
    memory, user = learned.stores(tmp_path)
    assert memory.entries == ["One.", "Two,\nof two lines."]
    assert user.entries == ["Prefers tea."]
