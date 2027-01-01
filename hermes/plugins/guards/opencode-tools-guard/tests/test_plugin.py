import importlib.util
import json
from pathlib import Path
import sys
import types

import pytest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("opencode_tools_guard_test", ROOT / "__init__.py")
plugin = importlib.util.module_from_spec(spec)
spec.loader.exec_module(plugin)
REAL_NO_HUMAN = plugin.human_gate.no_human
REAL_INBOUND_PEER = plugin.human_gate.inbound_peer
REAL_PLACE = plugin.place.refusal
doors = plugin.human_gate

READ_TOOLS = {
    "opencode_service_read",
    "opencode_run_read",
    "opencode_request_read",
    "opencode_instruction_read",
    "opencode_history_read",
    "opencode_grant_read",
}
KNOWN_WRITES = (
    "opencode_run_start",
    "opencode_run_start_write",
    "opencode_run_steer",
    "opencode_run_interrupt",
    "opencode_run_fork",
    "opencode_request_reply",
    "opencode_instruction_set",
    "opencode_instruction_remove",
    "opencode_worktree_enter",
    "opencode_worktree_leave",
    "opencode_grant_create",
    "opencode_grant_revoke",
)
WRITES = (*KNOWN_WRITES, "opencode_future_write", "opencode_future_read", "opencode_")
WORKTREE_WRITES = ("opencode_worktree_enter", "opencode_worktree_leave")
# The writes whose answer depends on the turn: no turn enters or leaves a worktree.
TURN_WRITES = tuple(tool for tool in WRITES if tool not in WORKTREE_WRITES)
STARTS = ("opencode_run_start", "opencode_run_start_write")
JOB_TOOLS = (*STARTS, "opencode_run_steer", "opencode_run_interrupt", "opencode_request_reply")
JOB_DOORS = ((doors.CRON,), (doors.KANBAN,), (doors.CRON, doors.KANBAN))
PRIVATE = "private brief"
NO_HUMAN_REASON = "yolo mode is on"
AGENT_REASON = "another agent's message_agent request started this turn"
REASONS = {**doors.AUTOMATIC_LABELS, doors.BOT_AUTHOR: AGENT_REASON}
UNREADABLE = "unreadable"
EXAMPLE_AGENT = "the example agent"
TARGET = "/example/Worktrees/"


class Ctx:
    def __init__(self):
        self.tools = {}
        self.hooks = []

    def register_tool(self, **kwargs):
        self.tools[kwargs["name"]] = kwargs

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
def isolated(monkeypatch):
    monkeypatch.setattr(plugin.human_gate, "inbound_peer", lambda: False)
    monkeypatch.setattr(plugin.human_gate, "no_human", lambda: None)     # a person is there to answer cards
    monkeypatch.setattr(plugin.place, "refusal", lambda tool, args: None)     # every start names a copy
    started_by(monkeypatch)


def gate(tool, **args):
    return plugin.gate(tool_name=tool, args=args)


def block_with(message):
    return {"action": "block", "message": message}


def refused_worktree(tool):
    return block_with(f"{tool}: not done. {plugin.NO_WORKTREE}")


def no_human(monkeypatch, reason=NO_HUMAN_REASON):
    monkeypatch.setattr(plugin.human_gate, "no_human", lambda: reason)


def boom(*args, **kwargs):
    raise RuntimeError("boom")


def test_the_reads_are_exactly_the_six_named_ones():
    assert plugin.READS == READ_TOOLS


def test_every_read_passes_with_no_human(monkeypatch):
    no_human(monkeypatch)
    for tool in sorted(READ_TOOLS):
        assert gate(tool, method="list", query=PRIVATE) is None


@pytest.mark.parametrize("tool", sorted(READ_TOOLS))
def test_reads_are_blocked_for_an_inbound_peer(monkeypatch, tool):
    monkeypatch.setattr(plugin.human_gate, "inbound_peer", lambda: True)
    assert gate(tool, method="list", query=PRIVATE) == block_with(f"{tool} is not available to inbound A2A requests")


@pytest.mark.parametrize("tool", TURN_WRITES)
def test_writes_are_blocked_with_no_human(monkeypatch, tool):
    no_human(monkeypatch)
    assert gate(tool, brief="a brief") == block_with(plugin.human_gate.refusal(tool, NO_HUMAN_REASON))


@pytest.mark.parametrize("tool", WRITES)
def test_writes_are_blocked_for_an_inbound_peer(monkeypatch, tool):
    monkeypatch.setattr(plugin.human_gate, "inbound_peer", lambda: True)
    assert gate(tool, brief="a brief") == block_with(f"{tool} is not available to inbound A2A requests")


@pytest.mark.parametrize("tool", TURN_WRITES)
def test_writes_pass_with_a_human(tool):
    assert gate(tool, brief="a brief") is None


@pytest.mark.parametrize("found", [(), (doors.CRON,), (doors.KANBAN,), (doors.BOT_AUTHOR,), (doors.BOT_ROOM,),
                                   (doors.KANBAN_WAKE,), (UNREADABLE,)], ids="+".join)
@pytest.mark.parametrize("tool", WORKTREE_WRITES)
def test_no_turn_enters_or_leaves_a_worktree(monkeypatch, tool, found):
    started_by(monkeypatch, *found)
    assert gate(tool, session="ses_1") == refused_worktree(tool)
    no_human(monkeypatch)
    assert gate(tool, session="ses_1") == refused_worktree(tool)


def a_person_can_answer(monkeypatch, *found):
    """Hermes' approval modules say a person sits at a terminal; ``found`` are the doors the turn carries."""
    approval = types.SimpleNamespace(_yolo_active=lambda: False, _presence=lambda: (None, True, False, False))
    context = types.SimpleNamespace(
        _get_approval_mode=lambda: "manual", _is_cron_approval_context=lambda: False,
        _is_single_query_approval_context=lambda: False, _get_session_platform=lambda: "local")
    tools = types.ModuleType("tools")
    tools.approval, tools.approval_context = approval, context
    monkeypatch.setitem(sys.modules, "tools", tools)
    monkeypatch.setattr(plugin.human_gate, "no_human", REAL_NO_HUMAN)
    started_by(monkeypatch, *found)


@pytest.mark.parametrize("door", [None, "kanban", "bot_room"])
def test_the_inbound_peer_check_only_recognizes_a2a(monkeypatch, door):
    started_by(monkeypatch, *([door] if door else []))
    assert REAL_INBOUND_PEER() is False


def test_the_adapter_lane_and_the_forwarded_lane_are_both_an_inbound_peer(monkeypatch):
    """The shared check names both (the adapter's platform and the forwarded policy) with one door."""
    door = (plugin.human_gate.A2A, plugin.human_gate.AUTOMATIC_LABELS[plugin.human_gate.A2A])
    monkeypatch.setattr(plugin.human_gate, "_read_doors", lambda: [door])
    assert REAL_INBOUND_PEER() is True
    monkeypatch.setattr(plugin.human_gate, "inbound_peer", REAL_INBOUND_PEER)
    for tool in (*WRITES, *sorted(READ_TOOLS)):
        assert gate(tool) == block_with(f"{tool} is not available to inbound A2A requests")


# The turns of an automatic door that refuse every write, and whether a teammate or a group chat is behind them.
REFUSED_DOORS = (
    ((doors.BOT_AUTHOR,), True),
    ((doors.BOT_ROOM,), True),
    ((doors.BOT_ROOM, doors.BOT_AUTHOR), True),
    ((doors.CRON, doors.BOT_AUTHOR), True),
    ((doors.KANBAN, doors.BOT_ROOM), True),
    (("webhook", doors.BOT_AUTHOR), True),
    ((doors.KANBAN_WAKE,), False),
    (("webhook",), False),
    (("msgraph_webhook",), False),
    (("api_server",), False),
    ((doors.CRON, "webhook"), False),
    ((doors.KANBAN, doors.KANBAN_WAKE), False),
)


@pytest.mark.parametrize("found,from_an_agent", REFUSED_DOORS, ids=["+".join(found) for found, _ in REFUSED_DOORS])
@pytest.mark.parametrize("tool", TURN_WRITES)
def test_a_write_in_a_turn_an_automatic_door_started_is_blocked_with_a_card_available(
        monkeypatch, tool, found, from_an_agent):
    a_person_can_answer(monkeypatch, *found)
    message = plugin.human_gate.refusal(tool, REASONS[found[0]])
    if from_an_agent:
        message = f"{message} {plugin.ON_A_CARD}"
    assert gate(tool, brief=PRIVATE) == block_with(message)
    for read in sorted(READ_TOOLS):
        assert gate(read, method="list") is None


def test_the_refusal_of_a_teammates_request_says_that_a_change_goes_on_a_card():
    for words in ("A change of code goes on a Kanban card for this agent", "whatever it takes",
                  "say that in your answer", "the one who asked, or the person, makes that card"):
        assert words in plugin.ON_A_CARD


@pytest.mark.parametrize("tool", TURN_WRITES)
def test_a_write_in_a_turn_the_person_started_goes_on(monkeypatch, tool):
    a_person_can_answer(monkeypatch)
    assert gate(tool, brief="a brief") is None


@pytest.mark.parametrize("tool", TURN_WRITES)
def test_a_write_whose_turn_signals_cannot_be_read_is_blocked(monkeypatch, tool):
    a_person_can_answer(monkeypatch, UNREADABLE)
    assert gate(tool, brief="a brief") == block_with(plugin.human_gate.refusal(tool, plugin.human_gate.UNREADABLE_TURN))


class Turn:
    """What ``wakes`` reads of the runtime's ``MessageEvent``; ``submitted``: it is the event of a submission."""

    def __init__(self, message_id=None, internal=True, origin=None, inherit_channel_pin=False, voice_consult=False,
                 submitted=True):
        self.message_id, self.internal, self.inherit_channel_pin = message_id, internal, inherit_channel_pin
        self.voice_consult, self._goal_reply = voice_consult, () if submitted else None
        self._origin = origin

    def turn_origin(self):
        return self._origin


def identity(*parts):
    return json.dumps(list(parts), separators=(",", ":"))


def run_turn(monkeypatch, event, in_gateway=True, display=None, surface=None):
    """The running turn as the runtime binds it. ``display`` and ``surface`` are what the client committed with the
    admission: a prompt it does not show, or a voice turn."""
    context = types.ModuleType("gateway.session_context")
    context._SESSION_TURN_EVENT = types.SimpleNamespace(get=lambda: event)
    displays = types.ModuleType("gateway.session_display")
    displays.HIDDEN = "hidden"
    displays._display_turn = types.SimpleNamespace(get=lambda: ("admission", display, False) if display else None)
    surfaces = types.ModuleType("gateway.session_surface")
    surfaces._surface_turn = types.SimpleNamespace(get=lambda: surface)
    gateway = types.ModuleType("gateway")
    gateway.session_context, gateway.session_display, gateway.session_surface = context, displays, surfaces
    run = types.SimpleNamespace(_gateway_runner_ref=lambda: object() if in_gateway else None)
    for name, module in (("gateway", gateway), ("gateway.session_context", context),
                         ("gateway.session_display", displays), ("gateway.session_surface", surfaces),
                         ("gateway.run", run)):
        monkeypatch.setitem(sys.modules, name, module)


HERMES_TURNS = {
    "a process's notification, a teammate's reply among them":
        (Turn(identity("completion", "proc_1", 1.0), origin="process_notification"),
         plugin.wakes.ORIGINS["process_notification"]),
    "a delegation's result": (Turn(identity("async_delegation", "d", ""), origin="delegation_result"),
                              plugin.wakes.ORIGINS["delegation_result"]),
    "a Kanban event": (Turn(identity("kanban-wake", "key", "n"), origin="kanban_wake"),
                       plugin.wakes.ORIGINS["kanban_wake"]),
    "an origin the runtime adds": (Turn(internal=False, origin="a_new_origin"), plugin.wakes.BY_ITSELF),
    "a delivered cron report": (Turn("bot:0123"), plugin.wakes.DELIVERED),
    "a cron job's wake of a chat": (Turn(identity("cron", "key", "n")), plugin.wakes.PRODUCERS["cron"]),
    "/loop": (Turn(identity("loop-tick", "key", "n")), plugin.wakes.PRODUCERS["loop-tick"]),
    "/goal": (Turn(identity("goal-continuation", "key", "1:n")), plugin.wakes.PRODUCERS["goal-continuation"]),
    "a heartbeat": (Turn(identity("heartbeat", "s", 1.0, 2)), plugin.wakes.PRODUCERS["heartbeat"]),
    "another plugin": (Turn(identity("plugin", "desk", "key", "n")), plugin.wakes.PRODUCERS["plugin"]),
    "a plugin whose name only starts alike":
        (Turn(identity("plugin", "opencode-tools-guard", "key", "n")), plugin.wakes.PRODUCERS["plugin"]),
    "a goal prompt an adapter queued": (Turn("42", internal=False, inherit_channel_pin=True), plugin.wakes.BY_ITSELF),
    "a producer the runtime adds": (Turn(identity("a-new-wake", "key")), plugin.wakes.BY_ITSELF),
    "an identity of another shape": (Turn(identity(["plugin"], "opencode-tools")), plugin.wakes.BY_ITSELF),
    "a resumed turn with no identity": (Turn(None), plugin.wakes.BY_ITSELF),
    "a turn nothing ties to a submission": (Turn("42", internal=False, submitted=False), plugin.wakes.UNBOUND),
    "a turn with no event": (None, plugin.wakes.UNBOUND),
}


@pytest.mark.parametrize("turn", HERMES_TURNS)
def test_every_write_is_blocked_in_a_turn_hermes_started_and_the_reads_go_on(monkeypatch, turn):
    event, reason = HERMES_TURNS[turn]
    run_turn(monkeypatch, event)
    for tool in TURN_WRITES:
        assert gate(tool, brief=PRIVATE) == block_with(plugin.wakes.refusal(tool, reason))
    for tool in sorted(READ_TOOLS):
        assert gate(tool, method="list") is None


@pytest.mark.parametrize("event", [
    Turn("42", internal=False),
    # Typed text can carry any id a client sends; only an admitted producer's turn is read as one.
    Turn(identity("loop-tick", "key", "n"), internal=False),
    Turn(identity("plugin", "opencode-tools", "key", "n")),
], ids=["typed", "typed with a producer's id", "a run's notice"])
@pytest.mark.parametrize("tool", TURN_WRITES)
def test_a_write_goes_on_in_a_turn_the_person_typed_or_a_runs_notice_started(monkeypatch, tool, event):
    run_turn(monkeypatch, event)
    assert gate(tool, brief="a brief") is None


@pytest.mark.parametrize("event", [
    Turn("42", internal=False), Turn(None, internal=False, submitted=False)], ids=["with an id", "without one"])
@pytest.mark.parametrize("tool", TURN_WRITES)
def test_a_write_is_blocked_in_a_turn_a_hidden_prompt_started(monkeypatch, tool, event):
    run_turn(monkeypatch, event, display={"kind": "hidden"})
    assert gate(tool, brief=PRIVATE) == block_with(plugin.wakes.refusal(tool, plugin.wakes.HIDDEN_PROMPT))
    assert gate("opencode_run_read", method="get") is None


@pytest.mark.parametrize("event,surface", [
    (Turn("42", internal=False), {"surface": "voice-live", "voice_context": "what was said"}),
    (Turn("42", internal=False), {"voice_turn": True}),
    (Turn("42", internal=False), {"voice_aside": {"spoken": True, "mode": "live"}}),
    (Turn("42", internal=False, voice_consult=True), None),
], ids=["a task live voice hands over", "a voice turn", "words said to a voice chat", "a voice consult"])
@pytest.mark.parametrize("tool", TURN_WRITES)
def test_a_write_goes_on_in_a_spoken_turn(monkeypatch, tool, event, surface):
    run_turn(monkeypatch, event, surface=surface)
    assert gate(tool, brief=PRIVATE) is None


@pytest.mark.parametrize("display,surface", [
    ({"title_preview": "a long paste"}, None),
    (None, {"surface": "hud"}),
    (None, {"client": {"name": "desktop"}, "interrupted": True}),
], ids=["a large paste", "the floating window", "the client's name"])
def test_what_else_a_client_says_of_a_typed_prompt_leaves_it_typed(monkeypatch, display, surface):
    run_turn(monkeypatch, Turn("42", internal=False), display=display, surface=surface)
    assert gate("opencode_run_start", brief="a brief") is None


def test_a_runs_notice_goes_on_though_the_app_hides_it(monkeypatch):
    run_turn(monkeypatch, Turn(identity("plugin", "opencode-tools", "key", "n")), display={"kind": "hidden"})
    assert gate("opencode_run_start_write", brief="a brief") is None


def test_a_dashboard_that_runs_its_chats_without_the_gateway_keeps_its_typed_turns(monkeypatch):
    run_turn(monkeypatch, None, in_gateway=False)
    assert gate("opencode_run_start", brief="a brief") is None


def test_a_managed_childs_turn_has_no_event_and_is_not_taken_for_the_persons(monkeypatch):
    run_turn(monkeypatch, None, in_gateway=False)
    main = types.SimpleNamespace(__spec__=types.SimpleNamespace(name=plugin.wakes.MANAGED_CHILD))
    monkeypatch.setitem(sys.modules, "__main__", main)
    assert gate("opencode_run_start") == block_with(plugin.wakes.refusal("opencode_run_start", plugin.wakes.UNBOUND))


def test_unasked_is_why_the_person_neither_typed_nor_spoke_the_turn(monkeypatch):
    run_turn(monkeypatch, Turn("42", internal=False))
    assert plugin.wakes.unasked() is None
    run_turn(monkeypatch, Turn("42", internal=False), surface={"voice_turn": True})
    assert plugin.wakes.unasked() is None
    run_turn(monkeypatch, Turn(identity("loop-tick", "key", "n")))
    assert plugin.wakes.unasked() == plugin.wakes.PRODUCERS["loop-tick"]
    run_turn(monkeypatch, object())
    assert plugin.wakes.unasked() == plugin.wakes.UNBOUND


def test_a_teammates_request_keeps_its_own_reason_over_the_delivery_that_carried_it(monkeypatch):
    a_person_can_answer(monkeypatch, doors.BOT_AUTHOR)
    run_turn(monkeypatch, Turn("bot:0123"))
    message = plugin.human_gate.refusal("opencode_run_start", AGENT_REASON)
    assert gate("opencode_run_start") == block_with(f"{message} {plugin.ON_A_CARD}")


def test_a_turn_whose_event_cannot_be_read_blocks_a_write(monkeypatch):
    run_turn(monkeypatch, object())
    assert gate("opencode_run_start") == block_with(
        plugin.wakes.refusal("opencode_run_start", plugin.wakes.UNBOUND))
    assert gate("opencode_run_read", method="get") is None


@pytest.mark.parametrize("tool", ("terminal", "read_file", "web_search", "x_post_read", "write", "opencode"))
def test_other_tools_are_untouched(monkeypatch, tool):
    no_human(monkeypatch)
    monkeypatch.setattr(plugin.human_gate, "inbound_peer", lambda: True)
    assert gate(tool, command="ls") is None


def test_a_non_string_tool_name_passes():
    assert plugin.gate(tool_name=None, args=None) is None


def test_a_failing_check_blocks_a_write_but_not_a_read(monkeypatch):
    monkeypatch.setattr(plugin.human_gate, "no_human", boom)
    for tool in TURN_WRITES:
        assert gate(tool) == block_with(plugin.UNCHECKED_MESSAGE)
    for tool in sorted(READ_TOOLS):
        assert gate(tool, method="list") is None
    monkeypatch.setattr(plugin.human_gate, "inbound_peer", boom)
    assert gate("opencode_run_steer") == block_with(plugin.UNCHECKED_MESSAGE)
    assert gate("opencode_run_read", method="get") is None
    assert gate("terminal", command="ls") is None


# --- where a new run starts -----------------------------------------------------------------------


def configured(home, settings):
    """The running profile's config with these settings of the package; JSON is YAML."""
    (home / "config.yaml").write_text(json.dumps({"plugins": {"entries": {"opencode-tools": {"settings": settings}}}}))


@pytest.fixture
def places(tmp_path, monkeypatch):
    """A Hermes home whose package keeps its copies below ``root``, one copy there and a checkout beside the root; the
    place is judged for real."""
    pytest.importorskip("hermes_constants", reason="needs the Hermes runtime")
    base = tmp_path.resolve()
    found = types.SimpleNamespace(base=base, home=base / "hermes", root=base / "Worktrees", checkout=base / "checkout")
    found.copy = found.root / "owner" / "name" / "folder"
    for folder in (found.home, found.copy / "inside", found.checkout / "sub"):
        folder.mkdir(parents=True)
    (found.root / "owner" / "name" / "file").write_text("no folder")
    (found.copy / "away").symlink_to(found.checkout)
    (found.root / "owner" / "name" / "linked").symlink_to(found.checkout)
    (found.root / "owner" / "elsewhere").symlink_to(found.checkout)
    (base / "to-the-copy").symlink_to(found.copy)
    (base / "to-the-root").symlink_to(found.root)
    configured(found.home, {"worktree_root": str(found.root)})
    monkeypatch.setenv("HOME", str(base))
    monkeypatch.setenv("HERMES_HOME", str(found.home))
    monkeypatch.setattr(plugin.place, "refusal", REAL_PLACE)
    return found


def not_a_copy(tool):
    return block_with(f"{tool}: not done. A new run starts in one of your copies of a repository alone. Open one with "
                      "`repository_open` and give the `path` it returns as `directory`. Nothing was started.")


COPIES = {
    "a copy": lambda at: str(at.copy),
    "with a slash at its end": lambda at: f"{at.copy}/",
    "by a link that leads to it": lambda at: str(at.base / "to-the-copy"),
    "through a link to the root": lambda at: str(at.base / "to-the-root" / "owner" / "name" / "folder"),
    # The package takes the `..` out as written, before it follows any link.
    "back out of a link in it": lambda at: f"{at.copy}/away/..",
}
NOT_COPIES = {
    "a checkout": lambda at: str(at.checkout),
    "the root": lambda at: str(at.root),
    "an owner's folder": lambda at: str(at.root / "owner"),
    "a repository's folder": lambda at: str(at.root / "owner" / "name"),
    "a folder inside a copy": lambda at: str(at.copy / "inside"),
    "a file": lambda at: str(at.root / "owner" / "name" / "file"),
    "a folder that is not there": lambda at: str(at.root / "owner" / "name" / "missing"),
    "a folder a link in a copy leads to": lambda at: str(at.copy / "away"),
    "a folder below that link": lambda at: str(at.copy / "away" / "sub"),
    "a link where a copy would be": lambda at: str(at.root / "owner" / "name" / "linked"),
    "below a link out of the root": lambda at: str(at.root / "owner" / "elsewhere" / "sub"),
    "a path relative to the root": lambda at: "owner/name/folder",
    "a path from the home": lambda at: "~/Worktrees/owner/name/folder",
    "nothing": lambda at: "",
    "no text": lambda at: 7,
    "no value": lambda at: None,
}


@pytest.mark.parametrize("named", COPIES)
@pytest.mark.parametrize("tool", STARTS)
def test_a_new_run_starts_in_a_copy(places, tool, named):
    assert gate(tool, directory=COPIES[named](places)) is None


@pytest.mark.parametrize("named", NOT_COPIES)
@pytest.mark.parametrize("tool", STARTS)
def test_a_new_run_starts_nowhere_else(places, monkeypatch, tool, named):
    monkeypatch.chdir(places.root)
    assert gate(tool, directory=NOT_COPIES[named](places)) == not_a_copy(tool)


@pytest.mark.parametrize("args", [{}, {"session": ""}, {"session": "  "}, {"session": None}, {"session": 7},
                                  {"fork": True}], ids=repr)
@pytest.mark.parametrize("tool", STARTS)
def test_a_start_without_a_session_names_its_directory(places, tool, args):
    assert gate(tool, **args) == not_a_copy(tool)
    assert plugin.gate(tool_name=tool, args=None) == not_a_copy(tool)


@pytest.mark.parametrize("args", [{"session": "ses_1"}, {"session": "ses_1", "fork": True}], ids=repr)
@pytest.mark.parametrize("tool", STARTS)
def test_a_run_that_goes_on_has_no_place_to_check(places, tool, args):
    assert gate(tool, **args) is None
    configured(places.home, {})
    assert gate(tool, **args) is None


@pytest.mark.parametrize("tool", sorted(set(JOB_TOOLS) - set(STARTS)))
def test_only_a_start_names_a_place(places, tool):
    assert gate(tool, session="ses_1") is None


def test_the_root_may_be_given_from_the_home_or_through_a_link(places):
    for root in ("~/Worktrees", str(places.base / "to-the-root")):
        configured(places.home, {"worktree_root": root})
        assert gate("opencode_run_start", directory=str(places.copy)) is None


@pytest.mark.parametrize("config", [
    "{}", "", "plugins:\n", "plugins:\n  entries:\n    opencode-tools:\n",
    json.dumps({"plugins": {"entries": {"opencode-tools": {"settings": {}}}}}),
    *(json.dumps({"plugins": {"entries": {"opencode-tools": {"settings": {"worktree_root": root}}}}})
      for root in ("", "Worktrees", None, 7, ["/"])),
])
@pytest.mark.parametrize("tool", STARTS)
def test_without_a_root_no_new_run_starts(places, monkeypatch, tool, config):
    monkeypatch.chdir(places.base)
    (places.home / "config.yaml").write_text(config)
    assert gate(tool, directory=str(places.copy)) == block_with(
        f"{tool}: not done. No folder of copies is set here (`plugins.entries.opencode-tools.settings.worktree_root`), "
        "so no new run starts. Nothing was started.")


@pytest.mark.parametrize("broken", [
    lambda home: (home / "config.yaml").write_text("plugins: [\n"),
    lambda home: (home / "config.yaml").write_text("plugins: a text\n"),
    lambda home: (home / "config.yaml").unlink(),
], ids=["no YAML", "another shape", "no file"])
def test_a_configuration_that_cannot_be_read_starts_no_run(places, broken):
    broken(places.home)
    assert gate("opencode_run_start", directory=str(places.copy)) == block_with(plugin.UNCHECKED_MESSAGE)
    assert gate("opencode_run_start", session="ses_1") is None


def test_a_turn_that_may_not_write_is_told_that_before_the_place(places, monkeypatch):
    started_by(monkeypatch, doors.BOT_ROOM)
    message = plugin.human_gate.refusal("opencode_run_start", REASONS[doors.BOT_ROOM])
    assert gate("opencode_run_start", directory=str(places.checkout)) == block_with(f"{message} {plugin.ON_A_CARD}")


# --- scheduled jobs and cards' runs ---------------------------------------------------------------


def kept(tool, target=TARGET):
    return f'plugin_rule:opencode-tools:{tool}:["{target}"]'


def job(monkeypatch, *found, entries=tuple(map(kept, JOB_TOOLS)), yolo=False, mode="manual", denial="a denial",
        child=False):
    """A turn of these doors on the runtime's approval gate, with ``entries`` kept in ``command_allowlist``."""
    approval = types.ModuleType("tools.approval")
    approval._yolo_active = lambda: yolo
    approval._unattended_scan = lambda: ([], denial)
    approval.load_permanent_allowlist = lambda: set(entries)
    context = types.ModuleType("tools.approval_context")
    context._get_approval_mode = lambda: mode
    tools = types.ModuleType("tools")
    tools.__path__ = []
    tools.approval, tools.approval_context = approval, context
    for module in (tools, approval, context):
        monkeypatch.setitem(sys.modules, module.__name__, module)
    monkeypatch.setattr(plugin.human_gate, "child_refusal", lambda tool: f"{tool}: a child" if child else None)
    monkeypatch.setattr(plugin.human_gate, "_agent", lambda: EXAMPLE_AGENT)
    started_by(monkeypatch, *found)


@pytest.fixture
def counts(tmp_path, monkeypatch):
    """A Hermes home of its own, for the number a day."""
    pytest.importorskip("hermes_constants", reason="needs the Hermes runtime")
    home = tmp_path / "hermes"
    monkeypatch.setenv("HERMES_HOME", str(home))
    return home / "plugin-data" / "opencode-tools-guard" / "runs.json"


def counted(counts):
    return json.loads(counts.read_text())["calls"] if counts.exists() else []


def started(tool="opencode_run_start", call="call", **args):
    return plugin.gate(tool_name=tool, args=args, session_id="run", tool_call_id=call)


def not_allowed(tool):
    return block_with(
        f"{tool}: not done. In a scheduled job or a card's run this goes through only where the person has allowed it. "
        f"They allow it by answering \"always\" on the same kind of call in their own chat with {EXAMPLE_AGENT}. "
        "Nothing was started, sent or changed; say in your answer what waits and how to allow it.")


@pytest.mark.parametrize("found", JOB_DOORS, ids="+".join)
@pytest.mark.parametrize("tool", JOB_TOOLS)
def test_a_job_works_with_runs_on_a_kept_answer(monkeypatch, counts, tool, found):
    job(monkeypatch, *found)
    assert started(tool, session="ses_1") is None


@pytest.mark.parametrize("found", JOB_DOORS, ids="+".join)
@pytest.mark.parametrize("tool", sorted(set(TURN_WRITES) - set(JOB_TOOLS)))
def test_a_job_makes_no_other_write(monkeypatch, tool, found):
    job(monkeypatch, *found, entries=(kept(tool),))
    assert gate(tool, session="ses_1") == block_with(
        f"{tool}: not done. A scheduled job and a card's run start runs, go on with them, answer them and stop them; "
        f"this call is made in the person's chat with {EXAMPLE_AGENT}. Nothing was sent or changed; say in your answer "
        "what waits.")
    for read in sorted(READ_TOOLS):
        assert gate(read, method="list") is None


NO_ANSWER = {
    "none": lambda tool: (),
    "for one call": lambda tool: (f'plugin_rule:opencode-tools:{tool}:["*"]:once-0123456789abcdef0123456789abcdef',),
    "for another tool": lambda tool: tuple(kept(other) for other in JOB_TOOLS if other != tool),
    "for a longer name": lambda tool: (kept(f"{tool}_more"),),
    "of another package": lambda tool: (f'plugin_rule:other-tools:{tool}:["{TARGET}"]',),
    "for the tool with no target": lambda tool: (f"plugin_rule:opencode-tools:{tool}",),
}


@pytest.mark.parametrize("answers", NO_ANSWER)
@pytest.mark.parametrize("found", JOB_DOORS, ids="+".join)
@pytest.mark.parametrize("tool", JOB_TOOLS)
def test_without_a_kept_answer_a_job_says_how_to_allow_it(monkeypatch, counts, tool, found, answers):
    job(monkeypatch, *found, entries=NO_ANSWER[answers](tool))
    assert started(tool, session="ses_1", fork=True) == not_allowed(tool)
    assert counted(counts) == []


@pytest.mark.parametrize("setup,reason", [
    ({"yolo": True}, "yolo mode is on"),
    ({"mode": "off"}, "approvals are off (approvals.mode: off)"),
    ({"denial": None}, "this is a cron job"),
], ids=["yolo", "approvals off", "the run's approvals pass"])
@pytest.mark.parametrize("found", JOB_DOORS, ids="+".join)
@pytest.mark.parametrize("tool", JOB_TOOLS)
def test_a_job_takes_no_other_approval_for_a_kept_answer(monkeypatch, counts, tool, found, setup, reason):
    job(monkeypatch, *found, **setup)
    no_human(monkeypatch, reason)
    assert started(tool, session="ses_1", fork=True) == block_with(plugin.human_gate.refusal(tool, reason))
    assert counted(counts) == []


@pytest.mark.parametrize("found", JOB_DOORS, ids="+".join)
@pytest.mark.parametrize("tool", JOB_TOOLS)
def test_a_delegated_child_of_a_job_writes_nothing(monkeypatch, tool, found):
    job(monkeypatch, *found, child=True)
    assert gate(tool, session="ses_1") == block_with(f"{tool}: a child")


def test_an_inbound_peer_is_no_job(monkeypatch):
    job(monkeypatch, doors.CRON)
    monkeypatch.setattr(plugin.human_gate, "inbound_peer", lambda: True)
    assert gate("opencode_run_start") == block_with("opencode_run_start is not available to inbound A2A requests")


@pytest.mark.parametrize("found", JOB_DOORS, ids="+".join)
def test_a_job_asks_nothing_of_who_typed_the_turn(monkeypatch, counts, found):
    job(monkeypatch, *found)
    monkeypatch.setattr(plugin.wakes, "unasked", lambda: plugin.wakes.UNBOUND)
    no_human(monkeypatch, "this is a cron job")
    assert started(session="ses_1") is None


def test_jobs_and_cards_start_twenty_runs_a_day_together(monkeypatch, counts):
    for number in range(plugin.jobs.RUNS_PER_DAY):
        job(monkeypatch, doors.CRON if number % 2 else doors.KANBAN)
        assert started(STARTS[number % 2], call=f"call-{number}") is None
    assert len(counted(counts)) == plugin.jobs.RUNS_PER_DAY == 20
    for found in ((doors.CRON,), (doors.KANBAN,)):
        job(monkeypatch, *found)
        for tool in STARTS:
            message = block_with(
                f"{tool}: not done. 20 of today's 20 runs that scheduled jobs and cards start are used, and the next "
                "ones open at midnight. Nothing was started; say in your answer what waits.")
            assert started(tool, call="one more") == message
            assert started(tool, call="a copy", session="ses_1", fork=True) == message
            assert started(tool, call="going on", session="ses_1") is None
        assert started("opencode_run_steer", call="steer", session="ses_1") is None
    # The person's own turn is not held by the number.
    started_by(monkeypatch)
    assert started(call="typed") is None
    assert len(counted(counts)) == plugin.jobs.RUNS_PER_DAY


@pytest.mark.parametrize("args,counts_it", [
    ({}, True), ({"fork": False}, True), ({"session": "ses_1"}, False), ({"session": "ses_1", "fork": False}, False),
    ({"session": "ses_1", "fork": True}, True),
], ids=repr)
@pytest.mark.parametrize("tool", STARTS)
def test_a_new_session_is_counted(monkeypatch, counts, tool, args, counts_it):
    job(monkeypatch, doors.CRON)
    assert started(tool, **args) is None
    assert counted(counts) == (["run:call"] if counts_it else [])


def test_one_call_is_counted_once_and_a_new_day_starts_again(monkeypatch, counts):
    job(monkeypatch, doors.KANBAN)
    assert started() is None and started() is None
    assert counted(counts) == ["run:call"]
    monkeypatch.setattr(plugin.jobs.daily_count, "today", lambda: "2000-01-01")
    assert started(call="later") is None
    assert counted(counts) == ["run:later"]


def test_the_persons_turn_is_not_counted(monkeypatch, counts):
    assert started() is None
    assert counted(counts) == []


def test_a_start_outside_a_copy_uses_none_of_the_number(monkeypatch, places):
    job(monkeypatch, doors.CRON)
    counts = places.home / "plugin-data" / "opencode-tools-guard" / "runs.json"
    assert started(directory=str(places.checkout)) == not_a_copy("opencode_run_start")
    assert counted(counts) == []
    assert started(directory=str(places.copy)) is None
    assert counted(counts) == ["run:call"]


def test_a_count_that_cannot_be_read_starts_no_new_run(monkeypatch, counts):
    job(monkeypatch, doors.CRON)
    counts.parent.mkdir(parents=True)
    counts.write_text("not json")
    assert started() == block_with(plugin.UNCHECKED_MESSAGE)
    assert started(session="ses_1") is None


def test_the_progress_line_names_the_operation_only(monkeypatch):
    display = pytest.importorskip("agent.display")
    monkeypatch.setattr(display, "_PREVIEW_BUILDERS", {})
    plugin.register(Ctx())

    def line(tool, **args):
        return display.build_tool_preview(tool, args, max_len=0)

    assert line("opencode_run_read", method="messages", id=PRIVATE) == "messages"
    assert line("opencode_service_read", method="ready") == "ready"
    assert PRIVATE not in (line("opencode_run_read", method=PRIVATE, query=PRIVATE) or "")
    assert PRIVATE not in (line("opencode_history_read", query=PRIVATE, name=PRIVATE) or "")
    assert line("opencode_run_start", brief=PRIVATE, name=PRIVATE) == "start run"
    assert line("opencode_run_steer", message=PRIVATE, text=PRIVATE) == "steer"
    assert line("opencode_grant_create", reason=PRIVATE, path=PRIVATE) == "grant"
    for tool in plugin.LABELS:
        assert PRIVATE not in (line(tool, brief=PRIVATE, message=PRIVATE, reason=PRIVATE, path=PRIVATE) or "")


def test_every_declared_label_and_method_has_a_progress_line(monkeypatch):
    display = pytest.importorskip("agent.display")
    monkeypatch.setattr(display, "_PREVIEW_BUILDERS", {})
    plugin.register(Ctx())
    for tool, label in plugin.LABELS.items():
        assert display.build_tool_preview(tool, {"brief": PRIVATE}, max_len=0) == label, tool
    for tool, methods in plugin.METHODS.items():
        for method in methods:
            assert display.build_tool_preview(tool, {"method": method}, max_len=0) == method, (tool, method)


def test_the_labels_and_methods_cover_known_tools_only():
    assert all(tool.startswith(plugin.PREFIX) for tool in (*plugin.LABELS, *plugin.METHODS))
    assert set(plugin.METHODS) == READ_TOOLS
    assert set(plugin.LABELS) == set(KNOWN_WRITES)


def test_register_installs_one_hook_and_no_tool(monkeypatch):
    display = pytest.importorskip("agent.display")
    monkeypatch.setattr(display, "_PREVIEW_BUILDERS", {})
    ctx = Ctx()
    plugin.register(ctx)
    assert ctx.tools == {} and ctx.hooks == [("pre_tool_call", plugin.gate)]
