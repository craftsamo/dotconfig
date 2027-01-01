"""What teamwork relies on in the runtime, so that a re-pin that changes it fails here, not without a word."""

import importlib.util
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
from types import SimpleNamespace

import pytest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("teamwork_runtime_test", ROOT / "__init__.py")
plugin = importlib.util.module_from_spec(spec)
spec.loader.exec_module(plugin)

MEMORY_ROOT = ROOT.parents[1] / "context" / "tracked-memory"
memory_spec = importlib.util.spec_from_file_location("teamwork_tracked_memory_test", MEMORY_ROOT / "__init__.py")
tracked_memory = importlib.util.module_from_spec(memory_spec)
memory_spec.loader.exec_module(tracked_memory)
memory_file = tracked_memory.memory_file

# The variables of the launching shell that would give the probe a door of their own.
SIGNAL_ENV = ("HERMES_SESSION_SOURCE", "HERMES_SESSION_PLATFORM", "HERMES_CRON_SESSION", "HERMES_KANBAN_TASK")
PROBE_DEADLINE = 300
TEAMMATE_REASON = "another agent's message_agent request started this turn"

# Run in a process of its own: importing the gateway into the test run would change what other tests see loaded.
PROBE = """
import importlib.util, json, sys
from types import SimpleNamespace
from agent.turn_author import bot_author_id, parse_turn_author
from gateway.config import Platform
from gateway.platforms.event import MessageEvent
from gateway.hosted_room_execution_policy import (
    RoomExecutionPolicy, bind_room_execution_policy, reset_room_execution_policy)
from gateway.run_notifications import _watch_notification_metadata
from gateway.session_context import set_session_vars
from gateway.session_finite import finite_turn_scope
from gateway.session_ingress import admission_author

spec = importlib.util.spec_from_file_location('teamwork_probe', sys.argv[1])
plugin = importlib.util.module_from_spec(spec)
spec.loader.exec_module(plugin)

def seen():
    named = plugin.human_gate.automatic_turn(allow=plugin.human_gate.AUTOMATIC_LABELS)
    return [named, plugin.gate(tool_name='message_agent', args={'target': 'writer', 'message': 'x'}) is None]

found = {'person': seen()}
author = parse_turn_author({'id': bot_author_id('writer'), 'name': 'writer', 'is_bot': True})
token = admission_author.set(author)
found['teammate'] = seen()
admission_author.reset(token)
with finite_turn_scope(True, False, True):
    found['launched'] = seen()
report = MessageEvent(text='card done', internal=True)
report.set_turn_origin('kanban_wake')
for name, fields in (('kanban', {'source': 'kanban'}), ('cron', {'cron_session': '1'}),
                     ('card_report', {'turn_event': report})):
    tokens = set_session_vars(**fields)
    found[name] = seen()
    for token in reversed(tokens):
        token.var.reset(token)
policy = RoomExecutionPolicy(version=1, target_profile='example', enabled_toolsets=('bot_room',),
                             approval_mode='manual', max_iterations=1, policy_digest='0' * 64)
token = bind_room_execution_policy(policy)
found['room'] = seen()
reset_room_execution_policy(token)
completion = _watch_notification_metadata(
    {'type': 'completion', 'session_id': 'proc_1', 'session_key': 'agent:main', 'exit_code': 0},
    SimpleNamespace(platform=Platform.LOCAL))
found['completion_names_an_author'] = 'turn_author' in completion
print(json.dumps(found))
"""


@pytest.fixture
def root(tmp_path, monkeypatch):
    """A Hermes root of its own. The account's home moves too, so nothing of the real one is read or written."""
    path = tmp_path / "hermes-root"
    path.mkdir()
    # What tells the runtime that a directory holding `profiles/` is a Hermes root.
    (path / "config.yaml").write_text("")
    monkeypatch.setenv("HOME", str(tmp_path / "home"))
    monkeypatch.setenv("HERMES_HOME", str(path))
    return path


@pytest.fixture
def memory(tmp_path, monkeypatch):
    """tracked-memory over files of the test's own, holding the longest section it makes."""
    (tmp_path / "user.yaml").write_text("[]\n")
    line = "x" * (memory_file.MAX_CHARS - len(memory_file.section({"memory": ["x"]})) + 1)
    (tmp_path / "memory.yaml").write_text(f"- text: {line}\n  agents: all\n")
    monkeypatch.setattr(memory_file, "PUBLIC_DIR", tmp_path)
    tracked_memory._last_read.clear()
    return line


@pytest.fixture
def manager(root, memory):
    from hermes_cli.plugins import PluginManager
    from hermes_cli.plugins_context import PluginContext
    from hermes_cli.plugins_manifest import PluginManifest

    manager = PluginManager()
    manager._discovered = True
    for module, name, key in ((plugin, plugin.PLUGIN, f"orchestration/{plugin.PLUGIN}"),
                              (tracked_memory, memory_file.PLUGIN, f"context/{memory_file.PLUGIN}")):
        module.register(PluginContext(PluginManifest(name=name, key=key, source="user"), manager))
    return manager


def session(platform="cli"):
    from agent.system_prompt import _plugin_session_info

    return _plugin_session_info(SimpleNamespace(session_id="s", model="test/model", provider="openrouter",
                                                platform=platform))


def test_the_runtime_renders_the_section_whole_beside_the_memory(manager, memory):
    sections = manager.render_system_prompt_sections(session())
    assert [(section.id, section.position) for section in sections] == [
        (plugin.PLUGIN, "after_memory"), (memory_file.PLUGIN, "after_memory")]
    assert sections[0].content == plugin.SECTION
    assert sections[1].content.endswith(memory)


def test_the_runtime_renders_the_section_on_group_chats_whole_in_its_place(manager, memory):
    sections = manager.render_system_prompt_sections(session(plugin.GROUP))
    assert [section.id for section in sections] == [plugin.PLUGIN, memory_file.PLUGIN]
    assert sections[0].content == plugin.GROUP_SECTION
    assert sections[1].content.endswith(memory)


def test_the_runtime_gets_no_section_for_a_delegated_child(manager):
    assert manager.render_system_prompt_sections(session(plugin.CHILD)) == []


def test_the_runtime_builds_a_delegated_child_with_that_platform():
    source = Path(importlib.util.find_spec("agent.subagents.spawn").origin).read_text(encoding="utf-8")
    assert f'platform="{plugin.CHILD}"' in source


def test_the_runtime_gives_a_member_of_a_group_chat_that_platform():
    source = Path(importlib.util.find_spec("gateway.session_hosted_rpc").origin).read_text(encoding="utf-8")
    assert f"platform='{plugin.GROUP}'" in source


def test_the_runtime_takes_a_file_of_the_size_the_section_names():
    from session_rules.hosted_attachments import MAX_ATTACHMENT_BYTES

    assert f"up to {MAX_ATTACHMENT_BYTES // 1_000_000} MB" in plugin.GROUP_SECTION


def test_the_runtime_takes_a_file_delivered_as_the_section_says(root):
    line = "MEDIA:/its/full/path"
    assert f"a line of its own says {line}." in plugin.GROUP_SECTION
    probe = ("import sys; from gateway.platforms.base import BasePlatformAdapter;"
             " print(BasePlatformAdapter.extract_media(sys.argv[1])[0])")
    done = subprocess.run([sys.executable, "-c", probe, f"The film.\n{line}.mp4"], capture_output=True, text=True,
                          cwd=str(root), timeout=PROBE_DEADLINE)
    assert done.stdout.splitlines()[-1:] == ["[('/its/full/path.mp4', False)]"], done.stderr[-2000:]


def test_the_prompt_holds_both_sections_after_the_memory(tmp_path, monkeypatch, root, manager, memory):
    from agent.system_prompt import build_system_prompt_parts
    from hermes_cli import plugins
    from run_agent import AIAgent

    def refuse(*args, **kwargs):
        raise OSError("this test opens no connection")

    monkeypatch.setattr(socket.socket, "connect", refuse)
    monkeypatch.setattr(socket.socket, "connect_ex", refuse)
    monkeypatch.setattr(socket, "getaddrinfo", refuse)
    monkeypatch.setattr(plugins, "_plugin_manager", manager)
    monkeypatch.setattr(plugins, "_plugin_managers_by_home", {})
    monkeypatch.chdir(tmp_path)
    own = "The person reads in the morning."
    (root / "memories").mkdir(exist_ok=True)
    (root / "memories" / "USER.md").write_text(own)

    agent = AIAgent(model="test/model", api_key="x", base_url="https://openrouter.ai/api/v1", quiet_mode=True,
                    save_trajectories=False, platform="cli", enabled_toolsets=["memory"])
    volatile = build_system_prompt_parts(agent)["volatile"]

    after_own = volatile.index(own) + len(own)
    start = volatile.index(plugins.PLUGIN_SECTIONS_START)
    end = volatile.index(plugins.PLUGIN_SECTIONS_END)
    assert volatile[after_own:start].strip() == ""
    assert start < volatile.index(plugin.SECTION) < volatile.index(memory) < end


def test_the_runtime_still_has_what_reads_a_target(root):
    """Called without the fallback, so a renamed or reshaped part of the resolver fails here."""
    assert plugin._resolved("@Hermes, writer") == [("Hermes", True), ("writer", False)]


def test_the_runtimes_message_agent_takes_what_the_guard_reads():
    from tools.message_agent_tool import MESSAGE_AGENT_TOOL_NAME, message_agent_tool_schema

    assert MESSAGE_AGENT_TOOL_NAME == plugin.MESSAGE_AGENT
    assert {"target", "cancel"} <= set(message_agent_tool_schema()["function"]["parameters"]["properties"])


def test_only_a_teammates_turn_is_told_apart_by_the_real_signals(root):
    """The guard lets every labelled door through, so a teammate's author must be no labelled door, nor a turn that
    another turn's command started, which counts as a teammate's. The turn that brings a finished command's output,
    a teammate's answer among them, must name no author."""
    assert plugin.human_gate.BOT_AUTHOR not in plugin.human_gate.AUTOMATIC_LABELS
    env = {name: value for name, value in os.environ.items() if name not in SIGNAL_ENV}
    done = subprocess.run([sys.executable, "-c", PROBE, str(ROOT / "__init__.py")], capture_output=True, text=True,
                          env=env, cwd=str(root), timeout=PROBE_DEADLINE)
    assert done.returncode == 0, done.stderr[-2000:]
    assert json.loads(done.stdout.splitlines()[-1]) == {
        "person": [None, True],
        "teammate": [TEAMMATE_REASON, False],
        "launched": ["a command another Hermes turn ran started this turn", False],
        "kanban": [None, True],
        "cron": [None, True],
        "card_report": [None, True],
        "room": [None, True],
        "completion_names_an_author": False,
    }
