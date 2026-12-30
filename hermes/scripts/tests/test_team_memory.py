"""The memory pass: the files of the memory kept in Git against the agents that show it.

Fixture trees are written as JSON (a YAML subset) under ``tmp_path``; the real tree is checked as it is. Agent names
and texts in fixtures are neutral: no private name is spelled here.
"""

from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[1]


def load(name: str, filename: str):
    if name not in sys.modules:
        spec = importlib.util.spec_from_file_location(name, SCRIPTS / filename)
        assert spec and spec.loader
        module = importlib.util.module_from_spec(spec)
        sys.modules[name] = module
        spec.loader.exec_module(module)
    return sys.modules[name]


team_memory = load("hermes_team_memory", "team_memory.py")
team = team_memory.ownership
source_tree = team_memory.source_tree
memory_file = team_memory.memory_file

ENABLED = {"plugins": {"enabled": [memory_file.PLUGIN]}}
DISABLED = {"plugins": {"enabled": []}}


def entry(text: str, agents="all") -> dict:
    return {"text": text, "agents": agents}


def write(path: Path, data) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data), encoding="utf-8")


class Tree:
    """A public ``hermes/`` root with the agents ``example`` and ``other``, and an overlay's with ``extra``."""

    def __init__(
        self, tmp_path: Path, public=(), private=None, agents=None, overlay_agents=None, public_user=(),
        private_user=None,
    ) -> None:
        self.hermes = tmp_path / "public" / "hermes"
        self.overlay = tmp_path / "overlay" / "hermes"
        self.overlay.mkdir(parents=True)
        self.public = source_tree.team_dir(self.hermes) / memory_file.filename("memory")
        self.private = source_tree.team_dir(self.overlay) / memory_file.filename("memory")
        self.public_user = source_tree.team_dir(self.hermes) / memory_file.filename("user")
        self.private_user = source_tree.team_dir(self.overlay) / memory_file.filename("user")
        for name, data in ({"example": ENABLED, "other": ENABLED} if agents is None else agents).items():
            write(self.config(name), data)
        for name, data in ({"extra": ENABLED} if overlay_agents is None else overlay_agents).items():
            write(self.overlay_config(name), data)
        for path, lines in (
            (self.public, public),
            (self.private, private),
            (self.public_user, public_user),
            (self.private_user, private_user),
        ):
            if lines is not None:
                write(path, list(lines))

    def config(self, agent: str) -> Path:
        return source_tree.team_dir(self.hermes) / agent / "config.example.yaml"

    def overlay_config(self, agent: str) -> Path:
        return source_tree.team_dir(self.overlay) / agent / "config.yaml"

    def check(self) -> tuple[int, list[str]]:
        errors: list[str] = []
        lines = team_memory.validate_team_memory(errors, team.Sources(self.hermes, self.overlay))
        return lines, errors


def test_a_good_pair_of_files_passes_and_counts_the_lines(tmp_path: Path) -> None:
    tree = Tree(
        tmp_path,
        public=[entry("First."), entry("Second.", ["example"])],
        private=[entry("Third.", ["extra", "other"])],
    )
    assert tree.check() == (3, [])


def test_a_missing_overlay_file_passes(tmp_path: Path) -> None:
    assert Tree(tmp_path, public=[entry("First.")]).check() == (1, [])
    errors: list[str] = []
    assert team_memory.validate_team_memory(errors, team.Sources(tmp_path / "public" / "hermes", None)) == 1
    assert errors == []


def test_a_tree_with_no_agents_needs_no_file(tmp_path: Path) -> None:
    assert Tree(tmp_path, public=None, public_user=None, agents={}, overlay_agents={}).check() == (0, [])


def test_a_missing_public_file_fails_where_there_are_agents(tmp_path: Path) -> None:
    tree = Tree(tmp_path, public=None, private=[entry("Third.")])
    assert tree.check() == (1, [f"{tree.public} cannot be read (FileNotFoundError)"])


def test_a_missing_public_user_file_fails_too(tmp_path: Path) -> None:
    tree = Tree(tmp_path, public=[entry("First.")], public_user=None)
    assert tree.check() == (1, [f"{tree.public_user} cannot be read (FileNotFoundError)"])


def test_a_refused_file_leaves_the_other_one_checked(tmp_path: Path) -> None:
    tree = Tree(tmp_path, public=[{"text": "Hidden."}], private=[entry("Third.", ["nobody"])])
    assert tree.check() == (1, [
        f"entry 1 of {tree.public} must hold `text` and `agents`, and nothing else",
        f"entry 1 names nobody, which is no agent that shows it: {tree.private}",
    ])


def test_every_configuration_must_enable_the_plugin(tmp_path: Path) -> None:
    tree = Tree(tmp_path, agents={"example": DISABLED, "other": ENABLED}, overlay_agents={"other": DISABLED})
    reason = f"does not enable {memory_file.PLUGIN}, so nothing kept in Git reaches it"
    assert tree.check() == (0, [
        f"example {reason}: {tree.config('example')}",
        f"other {reason}: {tree.overlay_config('other')}",
    ])


def test_a_name_must_be_an_agent_that_shows_the_memory(tmp_path: Path) -> None:
    tree = Tree(
        tmp_path,
        public=[entry("First."), entry("Second.", ["example", "other"])],
        private=[entry("Third.", ["nobody"])],
        agents={"example": ENABLED, "other": DISABLED},
    )
    _, errors = tree.check()
    assert errors[1:] == [
        f"entry 2 names other, which is no agent that shows it: {tree.public}",
        f"entry 1 names nobody, which is no agent that shows it: {tree.private}",
    ]


def test_only_the_overlays_file_may_name_a_private_agent(tmp_path: Path) -> None:
    tree = Tree(tmp_path, public=[entry("First.", ["extra"])], private=[entry("Second.", ["extra", "example"])])
    assert tree.check() == (2, [f"entry 1 names extra, which is no agent that shows it: {tree.public}"])


def test_a_text_read_twice_in_one_file_is_refused(tmp_path: Path) -> None:
    tree = Tree(tmp_path, public=[entry("Hidden words.", ["example"]), entry("Else."), entry("Hidden  words.")])
    assert tree.check() == (3, [f"an agent reads entry 3 of {tree.public} twice: it is entry 1 of {tree.public}"])


def test_a_text_read_twice_across_the_files_is_refused(tmp_path: Path) -> None:
    tree = Tree(tmp_path, public=[entry("Hidden words.")], private=[entry("Else."), entry("Hidden words.", ["extra"])])
    assert tree.check() == (3, [f"an agent reads entry 2 of {tree.private} twice: it is entry 1 of {tree.public}"])


def test_a_text_read_twice_across_the_targets_is_refused(tmp_path: Path) -> None:
    tree = Tree(tmp_path, public=[entry("Hidden words.", ["example"])], public_user=[entry("Hidden words.")])
    assert tree.check() == (2, [f"an agent reads entry 1 of {tree.public} twice: it is entry 1 of {tree.public_user}"])


def test_the_overlays_user_file_is_checked_as_the_others_are(tmp_path: Path) -> None:
    tree = Tree(
        tmp_path,
        public_user=[entry("Hidden words.")],
        private_user=[entry("First.", ["nobody"]), entry("Hidden words.", ["extra"])],
    )
    assert tree.check() == (3, [
        f"entry 1 names nobody, which is no agent that shows it: {tree.private_user}",
        f"an agent reads entry 2 of {tree.private_user} twice: it is entry 1 of {tree.public_user}",
    ])


def test_a_text_may_repeat_where_no_agent_reads_both(tmp_path: Path) -> None:
    tree = Tree(tmp_path, public=[entry("Same.", ["example"])], private=[entry("Same.", ["other", "extra"])])
    assert tree.check() == (2, [])


def test_what_an_agent_reads_must_fit_in_its_prompt(tmp_path: Path) -> None:
    half = memory_file.MAX_CHARS // 2
    tree = Tree(tmp_path, public=[entry("a" * half, ["example"])], private=[entry("b" * half, ["example"])])
    assert tree.check() == (2, [
        f"example reads more than a prompt takes ({memory_file.MAX_CHARS} characters): shorten or drop a line"
    ])


def test_what_an_agent_reads_is_counted_over_both_files(tmp_path: Path) -> None:
    half = memory_file.MAX_CHARS // 2
    tree = Tree(tmp_path, public=[entry("a" * half, ["example"])], public_user=[entry("b" * half, ["example"])])
    assert tree.check() == (2, [
        f"example reads more than a prompt takes ({memory_file.MAX_CHARS} characters): shorten or drop a line"
    ])


def test_no_error_holds_the_text_of_an_entry(tmp_path: Path) -> None:
    secret = "Unrepeatable words " * memory_file.MAX_CHARS
    tree = Tree(
        tmp_path,
        public=[entry(secret, ["nobody", "example"]), entry(secret)],
        private=[{"text": secret, "agents": []}],
        agents={"example": DISABLED},
    )
    _, errors = tree.check()
    assert len(errors) >= 5
    assert not any("Unrepeatable" in error for error in errors)


def test_the_real_tree_passes() -> None:
    errors: list[str] = []
    team_memory.validate_team_memory(errors, team.Sources(source_tree.hermes_root(), None))
    assert errors == []


def test_the_plugin_reads_the_directory_the_validator_checks() -> None:
    assert memory_file.PUBLIC_DIR == source_tree.team_dir()
