import importlib.util
import logging
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("tracked_memory_test", ROOT / "__init__.py")
plugin = importlib.util.module_from_spec(spec)
spec.loader.exec_module(plugin)
memory_file = plugin.memory_file

# The text of an entry that no error message may repeat.
SECRET = "Zanzibar"
ENTRY = f"- text: {SECRET}\n  agents: all\n"


class Ctx:
    def __init__(self):
        self.sections = []
        self.tools = []
        self.hooks = []

    def register_system_prompt_section(self, id, content, **kwargs):
        self.sections.append((id, content, kwargs))

    def register_tool(self, **kwargs):
        self.tools.append(kwargs)

    def register_hook(self, name, callback):
        self.hooks.append((name, callback))


@pytest.fixture(autouse=True)
def forget_what_was_read():
    plugin._last_read.clear()


@pytest.fixture
def public(tmp_path, monkeypatch):
    path = tmp_path / "public"
    path.mkdir()
    (path / "user.yaml").write_text("[]\n")
    (path / "memory.yaml").write_text("[]\n")
    monkeypatch.setattr(memory_file, "PUBLIC_DIR", path)
    monkeypatch.setattr(plugin, "_root", lambda: tmp_path / "root")
    return path


@pytest.fixture
def overlay(tmp_path, public):
    path = tmp_path / "root" / memory_file.OVERLAY_DIR
    path.mkdir(parents=True)
    return path


def written(tmp_path, content):
    path = tmp_path / "file.yaml"
    path.write_text(content)
    return path


def rendered(agent="writer", platform="cli"):
    return plugin.render({"profile_name": agent, "platform": platform})


def test_a_good_file_gives_its_lines(tmp_path):
    path = written(tmp_path, "- text: One.\n  agents: all\n- text: Two.\n  agents: [writer, searcher]\n")
    assert memory_file.read(path) == [
        memory_file.Line("One.", frozenset({"all"})),
        memory_file.Line("Two.", frozenset({"writer", "searcher"})),
    ]


def test_an_empty_list_gives_no_lines(tmp_path):
    assert memory_file.read(written(tmp_path, "[]\n")) == []


def test_text_over_several_lines_comes_out_as_one(tmp_path):
    path = written(tmp_path, "- text: |\n    Meetings start\n    on the hour.\n  agents: all\n")
    assert memory_file.read(path)[0].text == "Meetings start on the hour."


@pytest.mark.parametrize("second", [
    f"- {SECRET}",
    f"- text: {SECRET}",
    "- agents: all",
    f"- {{text: {SECRET}, agents: all, extra: 1}}",
    f"- {{text: '  ', agents: [{SECRET}]}}",
    f"- {{text: [{SECRET}], agents: all}}",
    f"- {{text: {SECRET}, agents: []}}",
    f"- {{text: {SECRET}, agents: 1}}",
    f"- {{text: {SECRET}, agents: [writer, 1]}}",
    f"- {{text: {SECRET}, agents: [all]}}",
    "- {text: 2026-01-31, agents: all}",
])
def test_a_refused_entry_is_named_by_its_number_and_never_quoted(tmp_path, second):
    path = written(tmp_path, f"{ENTRY}{second}\n")
    with pytest.raises(memory_file.MemoryFileError) as caught:
        memory_file.read(path)
    message = str(caught.value)
    assert f"entry 2 of {path}" in message and SECRET not in message


@pytest.mark.parametrize("content", [
    f"text: {SECRET}\n".encode(),
    f"{SECRET}\n".encode(),
    f"- text: {SECRET}\n  agents: [all\n".encode(),
    SECRET.encode() + b"\xff\xfe\n",
    f"- text: 2026-13-45\n  agents: [{SECRET}]\n".encode(),
    b"",
    b"# Nothing but a comment.\n",
])
def test_a_refused_file_is_named_and_never_quoted(tmp_path, content):
    path = tmp_path / "file.yaml"
    path.write_bytes(content)
    with pytest.raises(memory_file.MemoryFileError) as caught:
        memory_file.read(path)
    assert str(path) in str(caught.value) and SECRET not in str(caught.value)


def test_a_missing_file_is_refused(tmp_path):
    path = tmp_path / "file.yaml"
    with pytest.raises(memory_file.MemoryFileError) as caught:
        memory_file.read(path)
    assert str(path) in str(caught.value)


def test_without_an_overlay_link_only_the_public_files_count(tmp_path, public):
    assert memory_file.files(tmp_path / "root") == [("user", public / "user.yaml"), ("memory", public / "memory.yaml")]


def test_the_overlay_counts_where_it_is_there(tmp_path, public, overlay):
    (overlay / "user.yaml").write_text("")
    (overlay / "memory.yaml").write_text("")
    assert memory_file.files(tmp_path / "root") == [
        ("user", public / "user.yaml"),
        ("user", overlay / "user.yaml"),
        ("memory", public / "memory.yaml"),
        ("memory", overlay / "memory.yaml"),
    ]


@pytest.mark.parametrize("linked", ["user", "memory"])
def test_one_file_of_the_overlay_counts_alone(tmp_path, public, overlay, linked):
    path = overlay / memory_file.filename(linked)
    path.write_text("")
    found = memory_file.files(tmp_path / "root")
    assert [target for target, _ in found] == sorted(["user", "memory", linked], reverse=True)
    assert [file for _, file in found if file.parent == overlay] == [path]


def test_a_link_whose_target_is_gone_still_counts(tmp_path, public, overlay):
    (overlay / "memory.yaml").symlink_to(tmp_path / "gone.yaml")
    assert ("memory", overlay / "memory.yaml") in memory_file.files(tmp_path / "root")


def test_an_agent_reads_what_names_it_or_all_in_order():
    lines = [
        memory_file.Line("One.", frozenset({"writer"})),
        memory_file.Line("Two.", frozenset({"searcher"})),
        memory_file.Line("Three.", frozenset({"all"})),
    ]
    assert memory_file.lines_for("writer", lines) == ["One.", "Three."]
    assert memory_file.lines_for("engineer", lines) == ["Three."]


def items(text):
    return [line[2:] for line in text.splitlines() if line.startswith("- ")]


@pytest.mark.parametrize("texts", [{}, {"user": [], "memory": []}])
def test_no_lines_give_no_section(texts):
    assert memory_file.section(texts) == ""


def test_a_section_is_the_head_and_the_lines_under_their_headings():
    assert memory_file.section({"memory": ["Three."], "user": ["One.", "Two."]}) == (
        f"{memory_file.HEAD}\n"
        "\n"
        "`user`, who the person is:\n"
        "- One.\n"
        "- Two.\n"
        "\n"
        "`memory`, the setup and the work:\n"
        "- Three."
    )


@pytest.mark.parametrize("target, other", [("user", "memory"), ("memory", "user")])
def test_a_target_without_lines_has_no_heading(target, other):
    text = memory_file.section({target: ["One."], other: []})
    assert text == f"{memory_file.HEAD}\n\n{memory_file.TARGETS[target]}\n- One."


def test_a_list_too_long_keeps_its_first_lines_and_says_so():
    texts = [f"{number:02} " + "x" * 200 for number in range(40)]
    text = memory_file.section({"memory": texts})
    shown = items(text)
    assert shown and shown == texts[:len(shown)]
    assert len(text) <= memory_file.MAX_CHARS < len(text) + len(f"\n- {texts[len(shown)]}")
    assert text.endswith(memory_file.INCOMPLETE)


def test_what_is_too_long_loses_the_last_lines_of_memory_first():
    user = [f"u{number} " + "x" * 200 for number in range(3)]
    memory = [f"m{number:02} " + "x" * 200 for number in range(40)]
    text = memory_file.section({"memory": memory, "user": user})
    shown = items(text)
    assert len(shown) > len(user) and shown == [*user, *memory][:len(shown)]
    assert text.endswith(memory_file.INCOMPLETE)


def test_a_target_that_loses_all_its_lines_loses_its_heading():
    user = [f"{number:02} " + "x" * 200 for number in range(40)]
    text = memory_file.section({"user": user, "memory": ["Short."]})
    assert memory_file.TARGETS["user"] in text and memory_file.TARGETS["memory"] not in text


def test_an_incomplete_section_without_lines_still_says_it():
    assert memory_file.section({}, incomplete=True) == f"{memory_file.HEAD}\n\n{memory_file.INCOMPLETE}"


def test_the_public_lines_come_before_the_overlays(public, overlay):
    (public / "memory.yaml").write_text("- text: Public.\n  agents: all\n- text: Not yours.\n  agents: [searcher]\n")
    (overlay / "memory.yaml").write_text("- text: Private.\n  agents: [writer]\n")
    (public / "user.yaml").write_text("- text: Public person.\n  agents: all\n")
    (overlay / "user.yaml").write_text("- text: Private person.\n  agents: [writer]\n")
    assert rendered() == memory_file.section(
        {"user": ["Public person.", "Private person."], "memory": ["Public.", "Private."]}
    )


def test_a_delegated_child_gets_nothing(public):
    (public / "memory.yaml").write_text(ENTRY)
    assert rendered(platform=plugin.CHILD) == ""


def test_a_change_shows_in_the_next_render(public):
    (public / "memory.yaml").write_text("- text: Before.\n  agents: all\n")
    assert rendered() == memory_file.section({"memory": ["Before."]})
    (public / "memory.yaml").write_text("- text: After.\n  agents: all\n")
    assert rendered() == memory_file.section({"memory": ["After."]})


def test_a_file_broken_after_a_good_read_keeps_its_lines_and_says_so(public, caplog):
    (public / "memory.yaml").write_text(ENTRY)
    rendered()
    (public / "memory.yaml").write_text("- [broken\n")
    with caplog.at_level(logging.WARNING):
        assert rendered() == memory_file.section({"memory": [SECRET]}, incomplete=True)
    assert len(caplog.records) == 1
    message = caplog.records[0].getMessage()
    assert str(public / "memory.yaml") in message and "1 lines it last held" in message and SECRET not in message


def test_a_broken_user_file_leaves_the_lines_of_the_other(public):
    (public / "user.yaml").write_text("- text: Person.\n  agents: all\n")
    (public / "memory.yaml").write_text("- text: Before.\n  agents: all\n")
    rendered()
    (public / "user.yaml").write_text("- [broken\n")
    (public / "memory.yaml").write_text("- text: After.\n  agents: all\n")
    assert rendered() == memory_file.section({"user": ["Person."], "memory": ["After."]}, incomplete=True)


def test_a_file_mended_again_is_whole(public):
    (public / "memory.yaml").write_text("- [broken\n")
    assert memory_file.INCOMPLETE in rendered()
    (public / "memory.yaml").write_text(ENTRY)
    assert rendered() == memory_file.section({"memory": [SECRET]})


@pytest.mark.parametrize("read_before", [True, False])
def test_a_broken_file_with_no_lines_to_fall_back_on_says_that_lines_are_missing(public, caplog, read_before):
    if read_before:
        assert rendered() == ""
    (public / "memory.yaml").write_text("- [broken\n")
    with caplog.at_level(logging.WARNING):
        assert rendered() == memory_file.section({}, incomplete=True)
    assert len(caplog.records) == 1


def test_a_link_whose_target_is_gone_is_reported(tmp_path, public, overlay):
    (public / "memory.yaml").write_text(ENTRY)
    (overlay / "memory.yaml").symlink_to(tmp_path / "gone.yaml")
    assert rendered() == memory_file.section({"memory": [SECRET]}, incomplete=True)


def test_no_overlay_link_is_not_reported(public, caplog):
    (public / "memory.yaml").write_text(ENTRY)
    with caplog.at_level(logging.WARNING):
        assert memory_file.INCOMPLETE not in rendered()
    assert caplog.records == []


def test_the_plugin_registers_one_section_and_nothing_else():
    ctx = Ctx()
    plugin.register(ctx)
    assert ctx.sections == [(memory_file.PLUGIN, plugin.render, {"max_chars": memory_file.MAX_CHARS})]
    assert ctx.tools == [] and ctx.hooks == []
