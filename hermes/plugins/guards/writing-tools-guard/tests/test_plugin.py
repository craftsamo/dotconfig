import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("writing_tools_guard_test", ROOT / "__init__.py")
plugin = importlib.util.module_from_spec(spec)
spec.loader.exec_module(plugin)

READ_TOOLS = {"writing_text_read", "writing_grant_read"}
KNOWN_WRITES = ("writing_grant_create", "writing_grant_revoke")
WRITES = (*KNOWN_WRITES, "writing_future_write", "writing_future_read", "writing_")
MANUSCRIPT = "private manuscript"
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


def gate(tool, **args):
    return plugin.gate(tool_name=tool, args=args)


def block_with(message):
    return {"action": "block", "message": message}


def no_human(monkeypatch, reason=NO_HUMAN_REASON):
    monkeypatch.setattr(plugin.human_gate, "no_human", lambda: reason)


def boom(*args, **kwargs):
    raise RuntimeError("boom")


def test_the_reads_are_exactly_the_two_named_ones():
    assert plugin.READS == READ_TOOLS


def test_every_read_passes_with_no_human(monkeypatch):
    no_human(monkeypatch)
    for tool in sorted(READ_TOOLS):
        assert gate(tool, method="inspect", text=MANUSCRIPT) is None


@pytest.mark.parametrize("tool", sorted(READ_TOOLS))
def test_reads_are_blocked_for_an_inbound_peer(monkeypatch, tool):
    monkeypatch.setattr(plugin.human_gate, "inbound_peer", lambda: True)
    assert gate(tool, method="inspect", text=MANUSCRIPT) == block_with(
        f"{tool} is not available to inbound A2A requests")


@pytest.mark.parametrize("tool", WRITES)
def test_writes_are_blocked_with_no_human(monkeypatch, tool):
    no_human(monkeypatch)
    assert gate(tool, reason="a reason") == block_with(plugin.human_gate.refusal(tool, NO_HUMAN_REASON))


@pytest.mark.parametrize("tool", WRITES)
def test_writes_are_blocked_for_an_inbound_peer(monkeypatch, tool):
    monkeypatch.setattr(plugin.human_gate, "inbound_peer", lambda: True)
    assert gate(tool, reason="a reason") == block_with(f"{tool} is not available to inbound A2A requests")


@pytest.mark.parametrize("tool", WRITES)
def test_writes_pass_with_a_human(tool):
    assert gate(tool, reason="a reason") is None


@pytest.mark.parametrize("tool", ("terminal", "read_file", "web_search", "x_post_read", "write", "writing"))
def test_other_tools_are_untouched(monkeypatch, tool):
    no_human(monkeypatch)
    monkeypatch.setattr(plugin.human_gate, "inbound_peer", lambda: True)
    assert gate(tool, command="ls") is None


def test_a_non_string_tool_name_passes():
    assert plugin.gate(tool_name=None, args=None) is None


def test_a_failing_check_blocks_a_write_but_not_a_read(monkeypatch):
    monkeypatch.setattr(plugin.human_gate, "no_human", boom)
    for tool in WRITES:
        assert gate(tool) == block_with(plugin.UNCHECKED_MESSAGE)
    assert gate("writing_text_read", method="inspect", text=MANUSCRIPT) is None
    assert gate("writing_grant_read", method="list") is None
    monkeypatch.setattr(plugin.human_gate, "inbound_peer", boom)
    assert gate("writing_grant_revoke") == block_with(plugin.UNCHECKED_MESSAGE)
    assert gate("writing_text_read", method="compare", text=MANUSCRIPT) is None
    assert gate("terminal", command="ls") is None


def test_the_progress_line_names_the_operation_only(monkeypatch):
    display = pytest.importorskip("agent.display")
    monkeypatch.setattr(display, "_PREVIEW_BUILDERS", {})
    plugin.register(Ctx())

    def line(tool, **args):
        return display.build_tool_preview(tool, args, max_len=0)

    assert line("writing_text_read", method="compare", text=MANUSCRIPT) == "compare"
    assert line("writing_text_read", method="inspect", text=MANUSCRIPT, original=MANUSCRIPT) == "inspect"
    assert MANUSCRIPT not in (line("writing_text_read", method="a private value", text=MANUSCRIPT) or "")
    assert MANUSCRIPT not in (line("writing_text_read", text=MANUSCRIPT) or "")
    assert line("writing_grant_read", method="log") == "log"
    assert line("writing_grant_create", text=MANUSCRIPT, reason="a private reason") == "grant"
    assert line("writing_grant_revoke", id="grant_0123456789ab") == "revoke grant"


def test_every_declared_label_and_method_has_a_progress_line(monkeypatch):
    display = pytest.importorskip("agent.display")
    monkeypatch.setattr(display, "_PREVIEW_BUILDERS", {})
    plugin.register(Ctx())
    for tool, label in plugin.LABELS.items():
        assert display.build_tool_preview(tool, {"text": MANUSCRIPT}, max_len=0) == label, tool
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
