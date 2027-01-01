import importlib.util
import logging
from pathlib import Path
import sys
from types import ModuleType

import pytest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("keystow_interactive_test", ROOT / "__init__.py")
plugin = importlib.util.module_from_spec(spec)
spec.loader.exec_module(plugin)

BARE_LAUNCHES = (
    "keystow", "  keystow  ", "KEYSTOW", "\"keystow\"", "/opt/homebrew/bin/keystow", "keystow # a note",
    "keystow >/dev/null 2>&1", "keystow &", "cd x && keystow", "echo ls | keystow", "keystow $X", "keystow \"$@\"",
    "FOO=1 keystow", "env FOO=1 keystow", "command keystow", "exec keystow", "sudo keystow", "sudo -u me keystow",
    "nohup keystow &", "script -q /dev/null keystow", "bash -c 'keystow'", "zsh -lc 'cd /x && keystow'",
    "echo $(keystow)", "find . -exec keystow \\;", "xargs keystow", "npx keystow", "\"/Users/me/My Tools/keystow\"",
    "ssh host keystow", "echo 'unclosed keystow", "keystow <<EOF\nls\nEOF",
    "keystow --", "keystow -- $X", "sudo -u me keystow --", "script -q /dev/null keystow --",
)


def use_scope(monkeypatch, terminal_env):
    """The runtime's scope of the turn's terminal, answering with ``terminal_env``."""
    scope = ModuleType("terminal_backends.terminal_scope")
    scope.terminal_env = terminal_env
    package = ModuleType("terminal_backends")
    package.terminal_scope = scope
    monkeypatch.setitem(sys.modules, "terminal_backends", package)
    monkeypatch.setitem(sys.modules, "terminal_backends.terminal_scope", scope)


def use_terminal(monkeypatch, backend):
    use_scope(monkeypatch, lambda name, default="": backend)


@pytest.fixture(autouse=True)
def no_scope(monkeypatch):
    """No test goes by the terminal of the machine it runs on."""
    monkeypatch.setitem(sys.modules, "terminal_backends", None)
    monkeypatch.setitem(sys.modules, "terminal_backends.terminal_scope", None)


class Ctx:
    def __init__(self):
        self.tools = {}
        self.hooks = []

    def register_tool(self, **kwargs):
        self.tools[kwargs["name"]] = kwargs

    def register_hook(self, name, callback):
        self.hooks.append((name, callback))


def gate(tool="terminal", **args):
    return plugin.gate(tool_name=tool, args=args)


def blocked(directive):
    return directive == {"action": "block", "message": plugin.MESSAGE}


@pytest.mark.parametrize("command", BARE_LAUNCHES)
def test_a_launch_with_no_arguments_is_blocked(command):
    assert blocked(gate(command=command))


@pytest.mark.parametrize("backend", ["job_shell", "repo_shell"])
@pytest.mark.parametrize("command", [
    *BARE_LAUNCHES,
    "cd ~/ghq/github.com/craftsamo/keystow; ffmpeg -i a.mp4 -f null - 2>&1 | grep x",
    "which keystow swift | cat; python3 x.py",
    "zsh -f check.zsh /opt/homebrew/bin/keystow",
])
def test_a_command_of_a_sandbox_passes(monkeypatch, backend, command):
    use_terminal(monkeypatch, backend)
    assert gate(command=command) is None


@pytest.mark.parametrize("backend", ["local", "", "docker"])
@pytest.mark.parametrize("command", BARE_LAUNCHES)
def test_a_command_of_another_terminal_is_read(monkeypatch, backend, command):
    use_terminal(monkeypatch, backend)
    assert blocked(gate(command=command))


@pytest.mark.parametrize("command", BARE_LAUNCHES)
def test_a_command_of_a_terminal_that_cannot_be_told_is_read(monkeypatch, command):
    def unread(name, default=""):
        raise RuntimeError("no scope")

    use_scope(monkeypatch, unread)
    assert blocked(gate(command=command))


@pytest.mark.parametrize("command", [
    "keystow ls", "keystow help", "keystow --help", "keystow -h", "keystow --version", "keystow check",
    "keystow show app/KEY", "keystow get app/KEY", "keystow run -- cmd", "keystow ''", "keystow ls --",
    "sudo -u me keystow ls", "env FOO=1 keystow help", "script -q /dev/null keystow ls", "bash -c 'keystow ls'",
    "echo $(keystow help)", "find . -exec keystow {} \\;", "npx keystow ls", "\"/Users/me/My Tools/keystow\" ls",
    "grep keystow notes.md", "git log --oneline -- keystow", "git log --grep keystow", "brew info keystow",
    "command -v keystow", "which keystow", "echo keystow", "cat keystow.toml",
    "cat ~/.config/keystow/config.toml", "ls ~/ghq/keystow", "bash scripts/keystow-env.sh names",
    "./scripts/keystow-env.sh run -- cmd", "bash scripts/profile-secrets.sh", "echo $KEYSTOW_VARIANT",
    "KEYSTOW_VARIANT=dev pnpm test", "ls", "",
])
def test_a_call_with_arguments_or_a_mention_passes(command):
    assert gate(command=command) is None


@pytest.mark.parametrize("extra", [
    {"pty": True}, {"background": True}, {"pty": True, "background": True}, {"timeout": 5},
    {"workdir": "/tmp/somewhere/else"}, {"workdir": "/Users/me/ghq/keystow"},
])
def test_pty_background_and_workdir_do_not_change_the_answer(extra):
    assert blocked(gate(command="keystow", **extra))
    assert gate(command="keystow help", **extra) is None
    assert gate(command="ls", **extra) is None


def test_only_the_command_is_read():
    nested = {"note": "keystow", "env": {"X": "keystow"}}
    assert gate(command="pwd", workdir="/Users/me/keystow", metadata=nested) is None
    assert gate(command="pwd", description="run keystow", background=False) is None
    assert blocked(gate(command="keystow", metadata={"note": "keystow help", "argv": ["keystow", "ls"]}))
    assert gate(command={"text": "keystow"}) is None
    assert gate(command=["keystow"]) is None
    assert gate() is None


@pytest.mark.parametrize("tool", ["read_file", "write_file", "patch", "search_files", "execute_code", "process",
                                  "cloudflare_zone_read", "web_search", "Terminal", "terminal2", "", None, 7])
def test_other_tools_are_not_judged(tool):
    assert plugin.gate(tool_name=tool, args={"command": "keystow", "path": "keystow", "code": "keystow"}) is None


@pytest.mark.parametrize("args", [None, "keystow", ["keystow"], 7])
def test_a_terminal_call_without_arguments_as_a_mapping_passes(args):
    assert plugin.gate(tool_name="terminal", args=args) is None


def test_the_message_suggests_help_and_never_echoes_the_call():
    first = gate(command="keystow $HIDDEN_MARKER")
    second = gate(command="sudo -u someone keystow")
    assert first == second == {"action": "block", "message": plugin.MESSAGE}
    assert "keystow help" in plugin.MESSAGE
    assert "HIDDEN_MARKER" not in plugin.MESSAGE and "someone" not in plugin.MESSAGE


def test_a_reader_that_fails_still_blocks_a_bare_name_and_leaks_nothing(monkeypatch, caplog):
    def broken(*args, **kwargs):
        raise RuntimeError("ERROR_MARKER")

    monkeypatch.setattr(plugin.shell_commands, "runs", broken)
    with caplog.at_level(logging.WARNING):
        assert blocked(gate(command="keystow $COMMAND_MARKER"))
        assert gate(command="echo COMMAND_MARKER") is None
        assert gate(command="ls ~/.config/keystow/config.toml") is None
    assert [record.getMessage() for record in caplog.records] == [plugin.UNREAD_WARNING] * 3
    assert all(record.exc_info is None for record in caplog.records)
    for marker in ("COMMAND_MARKER", "ERROR_MARKER"):
        assert marker not in caplog.text
        assert marker not in plugin.MESSAGE


def test_the_reader_is_asked_for_a_bare_launch_of_keystow_only(monkeypatch):
    seen = {}

    def runs(command, names, fallback, **kwargs):
        seen.update(command=command, names=tuple(names), fallback=fallback, **kwargs)
        return False

    monkeypatch.setattr(plugin.shell_commands, "runs", runs)
    assert gate(command="whatever") is None
    assert seen == {"command": "whatever", "names": ("keystow",), "fallback": plugin._NAME, "bare_only": True}


@pytest.mark.parametrize("text", [
    "keystow", "KEYSTOW", "\"keystow\"", "$(keystow)", "x; keystow", "/opt/homebrew/bin/keystow", "~/bin/keystow ",
    "keystow\n", "ssh host keystow ls",
])
def test_the_fallback_matches_the_bounded_name(text):
    assert plugin._NAME.search(text)


@pytest.mark.parametrize("text", [
    "keystow-env.sh", "scripts/keystow-env.sh", "keystow.toml", "~/.config/keystow/config.toml", "keystow/",
    "my-keystow", "keystow_variant", "$KEYSTOW_VARIANT", "mykeystow", "keystowd", "@scope/keystow-cli",
    "profile-secrets.sh", "",
])
def test_the_fallback_skips_helpers_files_and_folders(text):
    assert not plugin._NAME.search(text)


def test_it_registers_one_pre_tool_call_hook_and_no_tool():
    ctx = Ctx()
    plugin.register(ctx)
    assert ctx.hooks == [("pre_tool_call", plugin.gate)]
    assert ctx.tools == {}


def test_the_manifest_names_the_plugin():
    manifest = (ROOT / "plugin.yaml").read_text(encoding="utf-8")
    assert manifest.startswith("name: keystow-interactive\n")
    assert "kind: standalone" in manifest
