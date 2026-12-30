import importlib.util
import json
from pathlib import Path
import subprocess
import sys

import pytest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("person_turns_test", ROOT / "__init__.py")
plugin = importlib.util.module_from_spec(spec)
spec.loader.exec_module(plugin)

HANDS = ("terminal", "process_manage", "execute_code", "computer_use", "write_file", "patch", "screen_listen",
         "browser_exec", "browser_vault", "browser_cdp", "browser_dialog")
OTHERS = ("read_file", "search_files", "web_search", "web_extract", "vision_analyze", "signal_chat_read",
          "google_gmail_read", "workspace_registry", "cronjob_manage", "delegate_task", "message_agent", "tool_call")
FILE_READS = ("read_file", "search_files")
PROBE_DEADLINE = 120


class Ctx:
    def __init__(self):
        self.tools = {}
        self.hooks = []

    def register_tool(self, **kwargs):
        self.tools[kwargs["name"]] = kwargs

    def register_hook(self, name, callback):
        self.hooks.append((name, callback))


def started_by(monkeypatch, reason):
    monkeypatch.setattr(plugin.human_gate, "automatic_turn", lambda: reason)


@pytest.mark.parametrize("tool", [*HANDS, *OTHERS])
def test_a_turn_the_person_started_has_every_tool(monkeypatch, tool):
    started_by(monkeypatch, None)
    assert plugin.gate(tool_name=tool, args={"command": "ls"}) is None


@pytest.mark.parametrize("reason", [
    "another agent's message_agent request started this turn", "this is a group-chat turn", "this is a cron run",
    plugin.human_gate.UNREADABLE_TURN])
@pytest.mark.parametrize("tool", HANDS)
def test_a_turn_another_party_started_has_no_hands(monkeypatch, tool, reason):
    started_by(monkeypatch, reason)
    directive = plugin.gate(tool_name=tool, args={"command": "ls"}, task_id="t", session_id="s")
    assert directive["action"] == "block"
    assert directive["message"].startswith(f"{tool}: not run.") and reason in directive["message"]
    assert "Nothing was done" in directive["message"]


@pytest.mark.parametrize("tool", OTHERS)
def test_every_other_tool_goes_on_there(monkeypatch, tool):
    started_by(monkeypatch, "this is a cron run")
    assert plugin.gate(tool_name=tool, args={}) is None


def test_a_call_without_a_name_goes_on(monkeypatch):
    started_by(monkeypatch, "this is a cron run")
    assert plugin.gate() is None and plugin.gate(tool_name=None, args=None) is None


def test_the_guard_only_hooks_the_tool_calls():
    ctx = Ctx()
    plugin.register(ctx)
    assert ctx.tools == {} and ctx.hooks == [("pre_tool_call", plugin.gate)]


def test_the_names_cover_the_runtimes_toolsets():
    """A re-pin that adds or renames one of these tools fails here, not in a turn nobody watches."""
    probe = ("import json\nfrom tools.toolsets import resolve_toolset\n"
             "print(json.dumps({name: sorted(resolve_toolset(name)) for name in "
             "('terminal', 'code_execution', 'computer_use', 'browser', 'file')}))")
    done = subprocess.run([sys.executable, "-c", probe], capture_output=True, text=True, timeout=PROBE_DEADLINE)
    assert done.returncode == 0, done.stderr[-2000:]
    toolsets = json.loads(done.stdout.splitlines()[-1])
    assert all(toolsets.values())
    free = [tool for tools in toolsets.values() for tool in tools
            if tool not in plugin.HANDS and not tool.startswith(plugin.BROWSER)]
    assert sorted(free) == sorted(FILE_READS)
