import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("desk_tools_guard_test", ROOT / "__init__.py")
plugin = importlib.util.module_from_spec(spec)
spec.loader.exec_module(plugin)

READS = tuple(sorted(plugin.METHODS))
WRITES = (*sorted(plugin.LABELS), "desk_future_write", "desk_future_read", "desk_")
PRIVATE = "Projects/Acme/jane-doe.pdf"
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
    monkeypatch.setattr(plugin.human_gate, "no_human", lambda: None)             # a person is there to answer cards
    monkeypatch.setattr(plugin.human_gate, "child_refusal", lambda tool: None)   # and the agent itself calls


@pytest.fixture
def display(monkeypatch):
    module = pytest.importorskip("agent.display")
    monkeypatch.setattr(module, "_PREVIEW_BUILDERS", {})
    plugin.register(Ctx())
    return module


def gate(tool, **args):
    return plugin.gate(tool_name=tool, args=args)


def block_with(message):
    return {"action": "block", "message": message}


def boom(*args, **kwargs):
    raise RuntimeError("boom")


def test_the_reads_are_named_one_by_one():
    assert plugin.READS == {"desk_layout_read", "desk_draft_read", "desk_inbox_read", "desk_trash_read",
                            "desk_project_read", "desk_person_read", "desk_grant_read"}


@pytest.mark.parametrize("tool", READS)
def test_a_read_passes_where_nobody_answers_and_for_a_child(monkeypatch, tool):
    monkeypatch.setattr(plugin.human_gate, "no_human", lambda: NO_HUMAN_REASON)
    monkeypatch.setattr(plugin.human_gate, "child_refusal", lambda tool: "a child")
    assert gate(tool, method="list") is None


@pytest.mark.parametrize("tool", WRITES)
def test_a_write_waits_for_a_person_in_their_own_turn(monkeypatch, tool):
    assert gate(tool, paths=[PRIVATE]) is None
    monkeypatch.setattr(plugin.human_gate, "child_refusal", lambda name: f"{name}: a child")
    assert gate(tool, paths=[PRIVATE]) == block_with(f"{tool}: a child")
    monkeypatch.setattr(plugin.human_gate, "no_human", lambda: NO_HUMAN_REASON)
    assert gate(tool, paths=[PRIVATE]) == block_with(plugin.human_gate.refusal(tool, NO_HUMAN_REASON))


@pytest.mark.parametrize("tool", (*READS, *WRITES))
def test_an_inbound_peer_gets_none_of_them(monkeypatch, tool):
    monkeypatch.setattr(plugin.human_gate, "inbound_peer", lambda: True)
    assert gate(tool, method="list") == block_with(f"{tool} is not available to inbound A2A requests")


@pytest.mark.parametrize("tool", ("terminal", "read_file", "writing_text_read", "desktop_preview", "desk", None))
def test_other_tools_are_untouched(monkeypatch, tool):
    monkeypatch.setattr(plugin.human_gate, "inbound_peer", lambda: True)
    monkeypatch.setattr(plugin.human_gate, "no_human", lambda: NO_HUMAN_REASON)
    assert plugin.gate(tool_name=tool, args={"command": "ls"}) is None


def test_a_call_that_cannot_be_checked_is_blocked(monkeypatch):
    monkeypatch.setattr(plugin.human_gate, "write_refusal", boom)
    assert gate("desk_trash_add", paths=[PRIVATE]) == block_with(plugin.UNCHECKED_MESSAGE)
    assert gate("desk_draft_read", method="list") is None
    monkeypatch.setattr(plugin.human_gate, "inbound_peer", boom)
    assert gate("desk_person_read", method="find") == block_with(plugin.UNCHECKED_MESSAGE)
    assert gate("terminal", command="ls") is None


def test_the_progress_line_names_the_operation_only(display):
    for tool, methods in plugin.METHODS.items():
        for method in methods:
            assert display.build_tool_preview(tool, {"method": method, "query": PRIVATE}, max_len=0) == method, tool
        assert PRIVATE not in (display.build_tool_preview(tool, {"method": PRIVATE, "path": PRIVATE}, max_len=0) or "")
    for tool, label in plugin.LABELS.items():
        assert display.build_tool_preview(tool, {"name": PRIVATE, "paths": [PRIVATE]}, max_len=0) == label, tool


def test_register_installs_one_hook_and_no_tool(monkeypatch):
    display = pytest.importorskip("agent.display")
    monkeypatch.setattr(display, "_PREVIEW_BUILDERS", {})
    ctx = Ctx()
    plugin.register(ctx)
    assert ctx.tools == {} and ctx.hooks == [("pre_tool_call", plugin.gate)]
