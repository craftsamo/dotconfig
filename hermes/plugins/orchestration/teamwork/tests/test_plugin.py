import importlib.util
import json
import logging
from pathlib import Path
import re
import sys

import pytest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("teamwork_test", ROOT / "__init__.py")
plugin = importlib.util.module_from_spec(spec)
spec.loader.exec_module(plugin)

doors = plugin.human_gate
TEAMMATE = doors.BOT_AUTHOR
UNREADABLE = "unreadable"
OTHER_DOORS = (doors.BOT_ROOM, doors.CRON, doors.KANBAN, doors.KANBAN_WAKE, doors.A2A, "webhook", "msgraph_webhook",
               "api_server")
REASONS = {**doors.AUTOMATIC_LABELS, TEAMMATE: "another agent's message_agent request started this turn"}
# The most each section may ever grow to.
SECTION_LIMIT = 1_200
GROUP_SECTION_LIMIT = 2_500
AGENTS = ROOT.parents[2] / "agents"
ROOT_TITLE = "Front Desk"
ROOT_DISPLAY_NAME = "Dr. Foo"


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


def started_by(monkeypatch, *found):
    """A turn that carries these automatic doors, or one that cannot be read; with none, the person's."""
    def read():
        if UNREADABLE in found:
            raise ImportError("renamed")
        return [(door, REASONS[door]) for door in found]

    monkeypatch.setattr(plugin.human_gate, "_read_doors", read)


@pytest.fixture(autouse=True)
def persons_turn(monkeypatch):
    started_by(monkeypatch)


def profile(home, *, title="", display_name=""):
    """A profile in ``home``, the root's or a named one's, with the friendly names given."""
    home.mkdir(parents=True, exist_ok=True)
    (home / "config.yaml").touch()
    # JSON is YAML, so no name here needs quoting by hand.
    data = {"display_name": display_name, "ui_meta": {"hermes-bots": {"title": title}}}
    (home / "profile.yaml").write_text(json.dumps(data))


@pytest.fixture
def root(tmp_path, monkeypatch):
    """A Hermes root of its own with two teammates. The account's home moves too, so nothing real is read."""
    pytest.importorskip("hermes_constants", reason="needs the Hermes runtime")
    path = tmp_path / "hermes-root"
    profile(path)
    profile(path / "profiles" / "writer", title="Scribe")
    profile(path / "profiles" / "researcher")
    monkeypatch.setenv("HOME", str(tmp_path / "home"))
    monkeypatch.setenv("HERMES_HOME", str(path))
    return path


def call(**args):
    return plugin.gate(tool_name="message_agent", args=args, task_id="t", session_id="s")


def blocked_with(why):
    return {"action": "block", "message": f"message_agent: not sent. {why}"}


def refused_for_a_teammates_turn(result, reason=REASONS[TEAMMATE]):
    return result == blocked_with(
        f"In this turn nothing goes to another agent, since {reason}. Your answer goes back to the asker by itself: "
        "do your own part, and say in it what is left and whose work it is.")


def test_the_section_is_whole_and_below_its_limit():
    text = plugin.render({"platform": "cli"})
    lines = text.splitlines()
    assert text == plugin.SECTION
    assert lines[:2] == ["# Working with the other agents", ""]
    assert lines[2:] and all(line.startswith("- ") and line.endswith(".") for line in lines[2:])
    assert lines[-1] == "- `hermes` owns no work. Ask it for nothing."
    assert len(text) <= SECTION_LIMIT <= plugin.MAX_CHARS


def test_a_group_chat_gets_a_section_of_its_own_in_place_of_that_one():
    text = plugin.render({"platform": plugin.GROUP})
    assert text == plugin.GROUP_SECTION
    assert [line for line in text.splitlines() if line.startswith("#")] == [
        "# Working in a group chat", "## When you lead", "## When you were asked", "## In every message"]
    assert all(line.endswith(".") for line in text.splitlines() if line.startswith("- "))
    assert len(text) <= GROUP_SECTION_LIMIT <= plugin.MAX_CHARS


def test_the_section_on_group_chats_holds_for_any_agent_and_any_request():
    """A name in it would grow into a list of who does what and with which tool, which goes stale."""
    words = {word.lower() for word in re.findall(r"[A-Za-z]+", plugin.GROUP_SECTION)}
    agents = {path.name for path in AGENTS.iterdir() if path.is_dir()}
    assert agents and not agents & words
    assert "`" not in plugin.GROUP_SECTION and "@" not in plugin.GROUP_SECTION


def test_a_delegated_child_gets_no_section():
    assert plugin.render({"platform": plugin.CHILD}) == ""


def test_the_plugin_registers_one_section_and_one_hook():
    ctx = Ctx()
    plugin.register(ctx)
    assert ctx.sections == [(plugin.PLUGIN, plugin.render, {"max_chars": plugin.MAX_CHARS})]
    assert ctx.hooks == [("pre_tool_call", plugin.gate)]
    assert ctx.tools == []


@pytest.mark.parametrize("tool", ["write_file", "terminal", "delegate_task", "", None])
def test_every_other_tool_goes_on(monkeypatch, tool):
    started_by(monkeypatch, TEAMMATE)
    assert plugin.gate(tool_name=tool, args={"target": "hermes"}) is None
    assert plugin.gate(tool_name=tool, args=None) is None
    assert plugin.gate() is None


@pytest.mark.parametrize("args", [
    {"target": "writer", "message": "x"},
    {"target": "writer", "message": "x", "expects_reply": False},
    {"target": "writer", "message": "x", "expects_reply": "false"},
    {"target": "hermes", "message": "x"},
    {"target": "writer, researcher", "message": "x"},
    {"target": "peer/coder", "message": "x"},
    {},
])
@pytest.mark.parametrize("found", [(TEAMMATE,), (doors.CRON, TEAMMATE)], ids="+".join)
def test_a_teammates_turn_writes_to_no_agent(monkeypatch, found, args):
    started_by(monkeypatch, *found)
    assert refused_for_a_teammates_turn(call(**args))


def test_an_unreadable_turn_is_refused(monkeypatch):
    started_by(monkeypatch, UNREADABLE)
    assert refused_for_a_teammates_turn(call(target="writer", message="x"), doors.UNREADABLE_TURN)


@pytest.mark.parametrize("found", [(), *((door,) for door in OTHER_DOORS)], ids="+".join)
def test_a_turn_no_teammate_started_writes_to_a_teammate(root, monkeypatch, found):
    started_by(monkeypatch, *found)
    assert call(target="writer", message="x") is None


@pytest.mark.parametrize("target", ["writer", "hermes", None])
@pytest.mark.parametrize("found", [(), (TEAMMATE,), (UNREADABLE,)], ids="+".join)
def test_taking_back_an_own_request_goes_on_in_every_turn(monkeypatch, found, target):
    started_by(monkeypatch, *found)
    assert call(cancel="0" * 32, **({} if target is None else {"target": target})) is None


@pytest.mark.parametrize("cancel", ["", "   ", None, 0, 1, True, ["x"]])
def test_only_a_text_that_is_not_blank_takes_a_request_back(monkeypatch, cancel):
    started_by(monkeypatch, TEAMMATE)
    assert refused_for_a_teammates_turn(call(target="writer", message="x", cancel=cancel))


@pytest.mark.parametrize("args", [
    None, "hermes", ["writer"], {}, {"message": "x"}, {"target": None}, {"target": 3}, {"target": ["writer"]},
])
def test_a_call_without_a_readable_target_is_refused(args):
    assert plugin.gate(tool_name="message_agent", args=args) == blocked_with(plugin.NO_TARGET)


@pytest.mark.parametrize("target", ["", "  ", "@", " , "])
def test_an_empty_target_is_left_to_the_runtime(root, target):
    assert call(target=target, message="x") is None


@pytest.mark.parametrize("target", ["hermes", "@hermes", "@Hermes", "default", "DEFAULT", " default ", "@ hermes"])
@pytest.mark.parametrize("expects_reply", [True, False])
def test_the_root_agent_is_asked_for_nothing(root, target, expects_reply):
    assert call(target=target, message="x", expects_reply=expects_reply) == blocked_with(plugin.OWNS_NO_WORK)


@pytest.mark.parametrize("target", [
    "Dr. Foo", "@dr-foo", "drfoo", "DR. FOO", "Front Desk", "@front-desk", "frontdesk",
])
def test_the_friendly_names_of_the_root_agent_are_its_names(root, target):
    profile(root, title=ROOT_TITLE, display_name=ROOT_DISPLAY_NAME)
    assert call(target=target, message="x") == blocked_with(plugin.OWNS_NO_WORK)


@pytest.mark.parametrize("target", [
    "writer", "@Writer", "Scribe", "@scribe", "writer, researcher", "nobody", "hermes-writer",
])
def test_a_teammate_is_written_to(root, target):
    assert call(target=target, message="x") is None


def test_a_name_two_bots_share_is_left_to_the_runtime(root):
    profile(root, title=ROOT_TITLE)
    profile(root / "profiles" / "writer", title=ROOT_TITLE)
    assert call(target=ROOT_TITLE, message="x") is None


@pytest.mark.parametrize("target,roots,others", [
    ("writer, @Hermes, researcher", "Hermes", "writer, researcher"),
    ("default,writer", "default", "writer"),
    ("writer, Front Desk", "Front Desk", "writer"),
])
def test_one_root_target_among_others_refuses_the_whole_call(root, target, roots, others):
    profile(root, title=ROOT_TITLE)
    assert call(target=target, message="x") == blocked_with(
        f"{plugin.OWNS_NO_WORK} Send it again without {roots}, to {others} alone.")


def test_two_names_of_the_root_agent_are_one_recipient(root):
    assert call(target="hermes, default", message="x") == blocked_with(plugin.OWNS_NO_WORK)


def test_a_friendly_name_with_a_comma_is_read_whole(root):
    profile(root, title="Desk, Front")
    profile(root / "profiles" / "writer", title="Default, Writer")
    assert call(target="Desk, Front", message="x") == blocked_with(plugin.OWNS_NO_WORK)
    assert call(target="Default, Writer", message="x") is None


def test_a_profile_named_hermes_takes_the_name(root):
    profile(root / "profiles" / "hermes")
    assert call(target="hermes", message="x") is None
    assert call(target="@Hermes, writer", message="x") is None
    assert call(target="default", message="x") == blocked_with(plugin.OWNS_NO_WORK)


@pytest.mark.parametrize("target", [
    "peer", "Peer", "peer/default", "peer/hermes", "peer/coder", "hermes@relay", "@default@relay",
    "writer, peer/hermes",
])
def test_a_peer_or_a_relay_target_is_not_the_local_root_agent(root, target):
    # Friendly names that the slug of a peer or relay target also spells.
    profile(root, title="Peer Coder", display_name="Hermes Relay")
    (root / "config.yaml").write_text("bot_peers:\n  peer:\n    url: http://peer.invalid:8642\n")
    assert call(target=target, message="x") is None


def test_the_root_of_the_turns_home_is_read_at_every_call(root, tmp_path):
    from hermes_constants import reset_hermes_home_override, set_hermes_home_override

    other = tmp_path / "other-root"
    profile(other, title="Second Desk")
    profile(root, title=ROOT_TITLE)
    assert call(target=ROOT_TITLE, message="x") is not None
    assert call(target="Second Desk", message="x") is None
    token = set_hermes_home_override(other / "profiles" / "writer")
    try:
        profile(other / "profiles" / "writer")
        assert call(target="Second Desk", message="x") == blocked_with(plugin.OWNS_NO_WORK)
        assert call(target=ROOT_TITLE, message="x") is None
    finally:
        reset_hermes_home_override(token)


def broken_resolver(monkeypatch, failure):
    if failure == "import":
        monkeypatch.setitem(sys.modules, "bots.dm_coordination", None)
        return

    def boom(*args, **kwargs):
        raise RuntimeError("boom")

    pytest.importorskip("bots.dm_coordination", reason="needs the Hermes runtime")
    monkeypatch.setattr("bots.dm_coordination.split_targets", boom)


@pytest.mark.parametrize("failure", ["import", "raise"])
@pytest.mark.parametrize("target,roots,others", [
    ("hermes", True, None),
    ("@Default", True, None),
    ("writer, @ Hermes", "Hermes", "writer"),
    ("writer", False, None),
    ("Front Desk", False, None),
    ("peer/hermes", False, None),
])
def test_a_resolver_that_cannot_be_used_leaves_the_plain_names(monkeypatch, caplog, failure, target, roots, others):
    broken_resolver(monkeypatch, failure)
    with caplog.at_level(logging.WARNING):
        result = call(target=target, message="x")
    if not roots:
        assert result is None
    elif others is None:
        assert result == blocked_with(plugin.OWNS_NO_WORK)
    else:
        assert result == blocked_with(f"{plugin.OWNS_NO_WORK} Send it again without {roots}, to {others} alone.")
    assert len(caplog.records) == 1 and "plain names" in caplog.records[0].getMessage()


def test_an_error_in_the_check_refuses_the_call(monkeypatch, caplog):
    def boom(**kwargs):
        raise RuntimeError("boom")

    monkeypatch.setattr(plugin.human_gate, "automatic_turn", boom)
    with caplog.at_level(logging.WARNING):
        assert call(target="writer", message="x") == blocked_with(plugin.UNCHECKED)
    assert len(caplog.records) == 1 and "boom" in caplog.records[0].getMessage()


def test_the_runtimes_dispatch_hands_the_hook_the_call(root, monkeypatch):
    """Through the runtime's own run of the ``pre_tool_call`` hooks: the hook gets the tool's name and arguments."""
    from hermes_cli import plugins
    from hermes_cli.plugins_context import PluginContext
    from hermes_cli.plugins_manifest import PluginManifest

    manager = plugins.PluginManager()
    manager._discovered = True
    plugin.register(PluginContext(PluginManifest(name=plugin.PLUGIN, key="orchestration/teamwork", source="user"),
                                  manager))
    monkeypatch.setattr(plugins, "_plugin_manager", manager)
    monkeypatch.setattr(plugins, "_plugin_managers_by_home", {})

    def dispatch(tool, args):
        return plugins._dispatch_pre_tool_call_hooks(tool, args, task_id="t", session_id="s")

    root_call = blocked_with(plugin.OWNS_NO_WORK)["message"]
    assert dispatch("message_agent", {"target": "hermes", "message": "x"}) == (root_call, None)
    assert dispatch("message_agent", {"target": "writer", "message": "x"}) == (None, None)
    assert dispatch("message_agent", None) == (blocked_with(plugin.NO_TARGET)["message"], None)
    assert dispatch("read_file", {"path": "x"}) == (None, None)
    started_by(monkeypatch, TEAMMATE)
    assert "another agent's message_agent request" in dispatch("message_agent", {"target": "writer"})[0]
    assert dispatch("message_agent", {"target": "writer", "cancel": "0" * 32}) == (None, None)
