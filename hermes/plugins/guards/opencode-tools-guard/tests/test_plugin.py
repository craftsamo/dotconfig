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
RECONCILE_BLOCKED = tuple(tool for tool in WRITES if tool != "opencode_run_interrupt")
PRIVATE = "private brief"
NO_HUMAN_REASON = "yolo mode is on"


class Ctx:
    def __init__(self):
        self.tools = {}
        self.hooks = []

    def register_tool(self, **kwargs):
        self.tools[kwargs["name"]] = kwargs

    def register_hook(self, name, callback):
        self.hooks.append((name, callback))


@pytest.fixture(autouse=True)
def isolated(monkeypatch):
    monkeypatch.setattr(plugin.human_gate, "inbound_peer", lambda: False)
    monkeypatch.setattr(plugin.human_gate, "no_human", lambda: None)     # a person is there to answer cards
    monkeypatch.setattr(plugin.human_gate, "automatic_turn", lambda allow=(): None)     # no automatic door
    monkeypatch.setattr(plugin.turn_env, "value", lambda name, default="": default)   # an ordinary turn


def gate(tool, **args):
    return plugin.gate(tool_name=tool, args=args)


def block_with(message):
    return {"action": "block", "message": message}


def no_human(monkeypatch, reason=NO_HUMAN_REASON):
    monkeypatch.setattr(plugin.human_gate, "no_human", lambda: reason)


def reconcile(monkeypatch):
    monkeypatch.setattr(
        plugin.turn_env, "value", lambda name, default="": "reconcile" if name == "RESIDENT_TURN_KIND" else default
    )


def boom(*args, **kwargs):
    raise RuntimeError("boom")


def test_the_reads_are_exactly_the_six_named_ones():
    assert plugin.READS == READ_TOOLS


def test_every_read_passes_with_no_human_and_for_a_peer(monkeypatch):
    no_human(monkeypatch)
    for tool in sorted(READ_TOOLS):
        assert gate(tool, method="list", query=PRIVATE) is None
    monkeypatch.setattr(plugin.human_gate, "inbound_peer", lambda: True)
    for tool in sorted(READ_TOOLS):
        assert gate(tool, method="list", query=PRIVATE) is None


@pytest.mark.parametrize("tool", WRITES)
def test_writes_are_blocked_with_no_human(monkeypatch, tool):
    no_human(monkeypatch)
    assert gate(tool, brief="a brief") == block_with(plugin.human_gate.refusal(tool, NO_HUMAN_REASON))


@pytest.mark.parametrize("tool", WRITES)
def test_writes_are_blocked_for_an_inbound_peer(monkeypatch, tool):
    monkeypatch.setattr(plugin.human_gate, "inbound_peer", lambda: True)
    assert gate(tool, brief="a brief") == block_with(f"{tool} is not available to inbound A2A requests")


@pytest.mark.parametrize("tool", WRITES)
def test_writes_pass_with_a_human(tool):
    assert gate(tool, brief="a brief") is None


def a_person_can_answer(monkeypatch, automatic):
    """Hermes' approval modules say a person sits at a terminal; ``automatic`` is what the turn's signals say."""
    approval = types.SimpleNamespace(_yolo_active=lambda: False, _presence=lambda: (None, True, False, False))
    context = types.SimpleNamespace(
        _get_approval_mode=lambda: "manual", _is_cron_approval_context=lambda: False,
        _is_single_query_approval_context=lambda: False, _get_session_platform=lambda: "local")
    tools = types.ModuleType("tools")
    tools.approval, tools.approval_context = approval, context
    monkeypatch.setitem(sys.modules, "tools", tools)
    monkeypatch.setattr(plugin.human_gate, "no_human", REAL_NO_HUMAN)
    monkeypatch.setattr(plugin.human_gate, "automatic_turn", lambda allow=(): automatic)


@pytest.mark.parametrize("door", [None, "kanban", "bot_room"])
def test_the_inbound_peer_check_only_recognizes_a2a(monkeypatch, door):
    doors = [(door, plugin.human_gate.AUTOMATIC_LABELS[door])] if door else []
    monkeypatch.setattr(plugin.human_gate, "_read_doors", lambda: doors)
    assert REAL_INBOUND_PEER() is False


def test_the_adapter_lane_and_the_forwarded_lane_are_both_an_inbound_peer(monkeypatch):
    """The shared check names both (the adapter's platform and the forwarded policy) with one door."""
    door = (plugin.human_gate.A2A, plugin.human_gate.AUTOMATIC_LABELS[plugin.human_gate.A2A])
    monkeypatch.setattr(plugin.human_gate, "_read_doors", lambda: [door])
    assert REAL_INBOUND_PEER() is True
    monkeypatch.setattr(plugin.human_gate, "inbound_peer", REAL_INBOUND_PEER)
    for tool in WRITES:
        assert gate(tool) == block_with(f"{tool} is not available to inbound A2A requests")
    for tool in sorted(READ_TOOLS):
        assert gate(tool, method="list") is None


@pytest.mark.parametrize("reason", ["another agent's message_agent request started this turn",
                                    "this is a group-chat turn", "this is a Kanban run",
                                    "the report of a card started this turn", "this is a cron run",
                                    "a webhook started this turn"])
@pytest.mark.parametrize("tool", WRITES)
def test_a_write_in_a_turn_an_automatic_door_started_is_blocked_with_a_card_available(monkeypatch, tool, reason):
    a_person_can_answer(monkeypatch, reason)
    assert gate(tool, brief="a brief") == block_with(plugin.human_gate.refusal(tool, reason))
    for read in sorted(READ_TOOLS):
        assert gate(read, method="list") is None


@pytest.mark.parametrize("tool", WRITES)
def test_a_write_in_a_turn_the_person_started_goes_on(monkeypatch, tool):
    a_person_can_answer(monkeypatch, None)
    assert gate(tool, brief="a brief") is None


@pytest.mark.parametrize("tool", WRITES)
def test_a_write_whose_turn_signals_cannot_be_read_is_blocked(monkeypatch, tool):
    a_person_can_answer(monkeypatch, plugin.human_gate.UNREADABLE_TURN)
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
    for tool in WRITES:
        assert gate(tool, brief=PRIVATE) == block_with(plugin.wakes.refusal(tool, reason))
    for tool in sorted(READ_TOOLS):
        assert gate(tool, method="list") is None


@pytest.mark.parametrize("event", [
    Turn("42", internal=False),
    # Typed text can carry any id a client sends; only an admitted producer's turn is read as one.
    Turn(identity("loop-tick", "key", "n"), internal=False),
    Turn(identity("plugin", "opencode-tools", "key", "n")),
], ids=["typed", "typed with a producer's id", "a run's notice"])
@pytest.mark.parametrize("tool", WRITES)
def test_a_write_goes_on_in_a_turn_the_person_typed_or_a_runs_notice_started(monkeypatch, tool, event):
    run_turn(monkeypatch, event)
    assert gate(tool, brief="a brief") is None


@pytest.mark.parametrize("event", [
    Turn("42", internal=False), Turn(None, internal=False, submitted=False)], ids=["with an id", "without one"])
@pytest.mark.parametrize("tool", WRITES)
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
@pytest.mark.parametrize("tool", WRITES)
def test_a_write_is_blocked_in_a_spoken_turn(monkeypatch, tool, event, surface):
    run_turn(monkeypatch, event, surface=surface)
    assert gate(tool, brief=PRIVATE) == block_with(plugin.wakes.refusal(tool, plugin.wakes.VOICE))
    assert gate("opencode_run_read", method="get") is None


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
    a_person_can_answer(monkeypatch, "another agent's message_agent request started this turn")
    run_turn(monkeypatch, Turn("bot:0123"))
    assert gate("opencode_run_start") == block_with(plugin.human_gate.refusal(
        "opencode_run_start", "another agent's message_agent request started this turn"))


def test_a_turn_whose_event_cannot_be_read_blocks_a_write(monkeypatch):
    run_turn(monkeypatch, object())
    assert gate("opencode_run_start") == block_with(plugin.UNCHECKED_MESSAGE)
    assert gate("opencode_run_read", method="get") is None


@pytest.mark.parametrize("tool", RECONCILE_BLOCKED)
def test_a_reconcile_turn_blocks_every_write_but_interrupt(monkeypatch, tool):
    reconcile(monkeypatch)
    assert gate(tool, brief="a brief") == block_with(f"{tool}: {plugin.RECONCILE_MESSAGE}")


def test_a_reconcile_turn_lets_interrupt_and_the_reads_through(monkeypatch):
    reconcile(monkeypatch)
    assert plugin.RECONCILE_ALLOWED == {"opencode_run_interrupt"}
    assert gate("opencode_run_interrupt") is None
    for tool in sorted(READ_TOOLS):
        assert gate(tool, method="list") is None


def test_another_turn_kind_is_not_a_reconcile_turn(monkeypatch):
    monkeypatch.setattr(plugin.turn_env, "value", lambda name, default="": "work")
    assert gate("opencode_run_steer", message=PRIVATE) is None


def test_a_peer_gets_the_a2a_message_even_in_a_reconcile_turn(monkeypatch):
    reconcile(monkeypatch)
    monkeypatch.setattr(plugin.human_gate, "inbound_peer", lambda: True)
    for tool in ("opencode_run_steer", "opencode_run_interrupt"):
        assert gate(tool) == block_with(f"{tool} is not available to inbound A2A requests")


def test_reconcile_comes_before_the_human_gate(monkeypatch):
    reconcile(monkeypatch)
    no_human(monkeypatch)
    assert gate("opencode_run_start") == block_with(f"opencode_run_start: {plugin.RECONCILE_MESSAGE}")
    assert gate("opencode_run_interrupt") == block_with(
        plugin.human_gate.refusal("opencode_run_interrupt", NO_HUMAN_REASON)
    )


@pytest.mark.parametrize("tool", ("terminal", "read_file", "web_search", "x_post_read", "write", "opencode"))
def test_other_tools_are_untouched(monkeypatch, tool):
    no_human(monkeypatch)
    reconcile(monkeypatch)
    monkeypatch.setattr(plugin.human_gate, "inbound_peer", lambda: True)
    assert gate(tool, command="ls") is None


def test_a_non_string_tool_name_passes():
    assert plugin.gate(tool_name=None, args=None) is None


def test_a_failing_check_blocks_a_write_but_not_a_read(monkeypatch):
    monkeypatch.setattr(plugin.human_gate, "no_human", boom)
    for tool in WRITES:
        assert gate(tool) == block_with(plugin.UNCHECKED_MESSAGE)
    for tool in sorted(READ_TOOLS):
        assert gate(tool, method="list") is None
    monkeypatch.setattr(plugin.human_gate, "inbound_peer", boom)
    assert gate("opencode_run_steer") == block_with(plugin.UNCHECKED_MESSAGE)
    assert gate("opencode_run_read", method="get") is None
    assert gate("terminal", command="ls") is None


def test_a_failing_turn_kind_read_blocks_a_write_but_not_a_read(monkeypatch):
    monkeypatch.setattr(plugin.turn_env, "value", boom)
    for tool in WRITES:
        assert gate(tool) == block_with(plugin.UNCHECKED_MESSAGE)
    for tool in sorted(READ_TOOLS):
        assert gate(tool, method="list") is None
    assert gate("terminal", command="ls") is None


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
