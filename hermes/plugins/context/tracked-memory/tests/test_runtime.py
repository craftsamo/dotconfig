"""What tracked-memory relies on in the runtime, so that a re-pin that changes it fails here, not without a word."""

import importlib.util
from pathlib import Path
import socket
from types import SimpleNamespace

import pytest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("tracked_memory_runtime_test", ROOT / "__init__.py")
plugin = importlib.util.module_from_spec(spec)
spec.loader.exec_module(plugin)
memory_file = plugin.memory_file

LINE = "Meetings start on the hour."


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
def public(tmp_path, monkeypatch):
    (tmp_path / "user.yaml").write_text("[]\n")
    path = tmp_path / "memory.yaml"
    path.write_text(f"- text: {LINE}\n  agents: all\n")
    monkeypatch.setattr(memory_file, "PUBLIC_DIR", tmp_path)
    plugin._last_read.clear()
    return path


@pytest.fixture
def manager(root, public):
    from hermes_cli.plugins import PluginManager
    from hermes_cli.plugins_context import PluginContext
    from hermes_cli.plugins_manifest import PluginManifest

    manager = PluginManager()
    manager._discovered = True
    manifest = PluginManifest(name=memory_file.PLUGIN, key=f"context/{memory_file.PLUGIN}", source="user")
    plugin.register(PluginContext(manifest, manager))
    return manager


def session(platform="cli"):
    from agent.system_prompt import _plugin_session_info

    return _plugin_session_info(SimpleNamespace(session_id="s", model="test/model", provider="openrouter",
                                                platform=platform))


def test_the_runtime_renders_the_section_after_the_memory(manager):
    (section,) = manager.render_system_prompt_sections(session())
    assert (section.id, section.position) == (memory_file.PLUGIN, "after_memory")
    assert section.content == memory_file.section({"memory": [LINE]})


def test_the_files_are_named_as_the_targets_of_the_memory_tool():
    from tools.memory_tool_store import MEMORY_BLOCK_HEADERS

    assert set(MEMORY_BLOCK_HEADERS) == set(memory_file.TARGETS)


def test_the_runtime_gets_nothing_for_a_delegated_child(manager):
    assert manager.render_system_prompt_sections(session(plugin.CHILD)) == []


def test_the_longest_section_the_plugin_makes_is_not_skipped(manager, public):
    from hermes_cli.plugins_dispatch import MAX_SYSTEM_PROMPT_SECTION_CHARS

    assert memory_file.MAX_CHARS == MAX_SYSTEM_PROMPT_SECTION_CHARS
    text = "x" * (memory_file.MAX_CHARS - len(memory_file.section({"memory": ["x"]})) + 1)
    public.write_text(f"- text: {text}\n  agents: all\n")
    (section,) = manager.render_system_prompt_sections(session())
    assert len(section.content) == memory_file.MAX_CHARS
    assert section.content.endswith(text)


def test_a_profile_is_told_its_name_and_reads_the_roots_files(root):
    from hermes_constants import reset_hermes_home_override, set_hermes_home_override

    home = root / "profiles" / "writer"
    home.mkdir(parents=True)
    token = set_hermes_home_override(home)
    try:
        assert session()["profile_name"] == "writer"
        assert plugin._root() == root
    finally:
        reset_hermes_home_override(token)


def test_the_runtime_builds_a_delegated_child_with_that_platform():
    source = Path(importlib.util.find_spec("agent.subagents.spawn").origin).read_text(encoding="utf-8")
    assert f'platform="{plugin.CHILD}"' in source


def test_the_prompt_holds_the_section_right_after_the_memory(tmp_path, monkeypatch, root, manager):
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
    assert volatile[after_own:start].strip() == ""
    assert start < volatile.index(LINE) < volatile.index(plugins.PLUGIN_SECTIONS_END)
