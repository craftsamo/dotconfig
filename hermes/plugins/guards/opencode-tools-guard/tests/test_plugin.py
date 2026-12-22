import importlib.util
from pathlib import Path
import sys
import types

import pytest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("opencode_tools_guard_test", ROOT / "__init__.py")
plugin = importlib.util.module_from_spec(spec)
spec.loader.exec_module(plugin)
REAL_NO_HUMAN = plugin.human_gate.no_human
REAL_INBOUND_PEER = plugin._inbound_peer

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
    monkeypatch.setattr(plugin, "_inbound_peer", lambda: False)
    monkeypatch.setattr(plugin.human_gate, "no_human", lambda: None)     # a person is there to answer cards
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
    monkeypatch.setattr(plugin, "_inbound_peer", lambda: True)
    for tool in sorted(READ_TOOLS):
        assert gate(tool, method="list", query=PRIVATE) is None


@pytest.mark.parametrize("tool", WRITES)
def test_writes_are_blocked_with_no_human(monkeypatch, tool):
    no_human(monkeypatch)
    assert gate(tool, brief="a brief") == block_with(plugin.human_gate.refusal(tool, NO_HUMAN_REASON))


@pytest.mark.parametrize("tool", WRITES)
def test_writes_are_blocked_for_an_inbound_peer(monkeypatch, tool):
    monkeypatch.setattr(plugin, "_inbound_peer", lambda: True)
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


@pytest.mark.parametrize("automatic", [None, "this is a Kanban run", "this is a group-chat turn"])
def test_the_inbound_peer_check_only_recognizes_a2a(monkeypatch, automatic):
    monkeypatch.setattr(plugin.human_gate, "automatic_turn", lambda allow=(): automatic)
    assert REAL_INBOUND_PEER() is False


def test_the_adapter_lane_and_the_forwarded_lane_are_both_an_inbound_peer(monkeypatch):
    """The shared check names both (the adapter's platform and the forwarded policy) with one reason."""
    monkeypatch.setattr(
        plugin.human_gate, "automatic_turn", lambda allow=(): plugin.human_gate.AUTOMATIC_LABELS["a2a"]
    )
    assert REAL_INBOUND_PEER() is True
    monkeypatch.setattr(plugin, "_inbound_peer", REAL_INBOUND_PEER)
    for tool in WRITES:
        assert gate(tool) == block_with(f"{tool} is not available to inbound A2A requests")
    for tool in sorted(READ_TOOLS):
        assert gate(tool, method="list") is None


@pytest.mark.parametrize("reason", ["another agent's message_agent request started this turn",
                                    "this is a group-chat turn", "this is a Kanban run", "this is a cron run",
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
    monkeypatch.setattr(plugin, "_inbound_peer", lambda: True)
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
    monkeypatch.setattr(plugin, "_inbound_peer", lambda: True)
    assert gate(tool, command="ls") is None


def test_a_non_string_tool_name_passes():
    assert plugin.gate(tool_name=None, args=None) is None


def test_a_failing_check_blocks_a_write_but_not_a_read(monkeypatch):
    monkeypatch.setattr(plugin.human_gate, "no_human", boom)
    for tool in WRITES:
        assert gate(tool) == block_with(plugin.UNCHECKED_MESSAGE)
    for tool in sorted(READ_TOOLS):
        assert gate(tool, method="list") is None
    monkeypatch.setattr(plugin, "_inbound_peer", boom)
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
