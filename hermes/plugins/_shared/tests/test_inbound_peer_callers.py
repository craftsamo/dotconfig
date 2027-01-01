"""Every plugin that keeps its tools from a peer asks ``human_gate.inbound_peer``, so all tell a peer apart alike.

Each row calls a plugin the way a turn does, with the runtime's own signals. ``no_human`` is stood in for, so that
"inbound A2A" in an answer can come only from the plugin's own check of the peer, and no call goes on to a card.
"""

import ast
import functools
import importlib.util
from pathlib import Path

import pytest

PLUGINS = Path(__file__).resolve().parents[2]
PEER_WORDS = "inbound A2A"
OWN_CHECKS = {"_inbound_peer", "inbound_peer"}


def gate(tool):
    return lambda module: module.gate(tool_name=tool, args={})


def handler(name, **args):
    return lambda module: getattr(module, name)(args)


# A plugin's module, and a call of it that no peer gets.
CALLERS = {
    "guards/cloudflare-tools-guard/__init__.py": gate("cloudflare_future_write"),
    "guards/desk-tools-guard/__init__.py": gate("desk_future_write"),
    "guards/discord-tools-guard/__init__.py": gate("discord_message_send"),
    "guards/github-tools-guard/__init__.py": gate("github_pr_merge"),
    "guards/google-tools-guard/__init__.py": gate("google_sheets_edit"),
    "guards/opencode-tools-guard/__init__.py": gate("opencode_run_start"),
    "guards/signal-tools-guard/__init__.py": gate("signal_message_send"),
    "guards/substack-tools-guard/__init__.py": gate("substack_note_create"),
    "guards/telegram-tools-guard/__init__.py": gate("telegram_message_send"),
    "guards/whatsapp-tools-guard/__init__.py": gate("whatsapp_message_send"),
    "guards/writing-tools-guard/__init__.py": gate("writing_grant_create"),
    "guards/x-tools-guard/__init__.py": gate("x_grant_create"),
    "inspection/screen-listen/__init__.py": handler("screen_listen", action="status"),
    "orchestration/session-history/__init__.py": handler("hermes_history", action="list"),
    "social/note-access/__init__.py":
        lambda module: module.make_gate(module.na.ACTIONS)(tool_name="note", args={"action": "status"}),
    "social/youtube-access/__init__.py":
        lambda module: module.gate(module.ya.ACTIONS, tool_name="youtube", args={"action": "status"}),
    "stripe-access/__init__.py": lambda module: module.make_gate()(tool_name="stripe", args={"action": "status"}),
    "web3/_shared/access.py": lambda module: module.refused("evm", {"action": "transfer"}, True),
    "workspace/workspace-repos/__init__.py": handler("workspace_repos", action="summary"),
}
# A guard of a package, and a read of it that no peer gets either.
READS = {
    "guards/cloudflare-tools-guard/__init__.py": gate("cloudflare_zone_read"),
    "guards/desk-tools-guard/__init__.py": gate("desk_drafts_read"),
    "guards/discord-tools-guard/__init__.py": gate("discord_message_read"),
    "guards/github-tools-guard/__init__.py": gate("github_pr_read"),
    "guards/google-tools-guard/__init__.py": gate("google_sheets_read"),
    "guards/opencode-tools-guard/__init__.py": gate("opencode_run_read"),
    "guards/signal-tools-guard/__init__.py": gate("signal_chat_read"),
    "guards/substack-tools-guard/__init__.py": gate("substack_post_read"),
    "guards/telegram-tools-guard/__init__.py": gate("telegram_chat_read"),
    "guards/whatsapp-tools-guard/__init__.py": gate("whatsapp_chat_read"),
    "guards/writing-tools-guard/__init__.py": gate("writing_text_read"),
    "guards/x-tools-guard/__init__.py": gate("x_post_read"),
}
# What a handler runs after its check: stopped, so that no call reads this machine.
RUNNERS = {
    "inspection/screen-listen/__init__.py": "run",
    "orchestration/session-history/__init__.py": "reader.run",
    "workspace/workspace-repos/__init__.py": "repos.run",
}


@functools.cache
def load(path):
    name = "peer_caller_" + "".join(char if char.isalnum() else "_" for char in path)
    spec = importlib.util.spec_from_file_location(name, PLUGINS / path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def runtime(name):
    return pytest.importorskip(name, reason="needs the Hermes runtime")


def answer(monkeypatch, path, call):
    module = load(path)
    monkeypatch.setattr(module.human_gate, "no_human", lambda allow=(): "stopped for this test")
    if path in RUNNERS:
        owner, _, name = RUNNERS[path].rpartition(".")
        monkeypatch.setattr(getattr(module, owner) if owner else module, name, lambda *args: {"stopped": True})
    return str(call(module))


def every_call():
    """Each row of both tables, as (plugin path, call)."""
    return [pytest.param(path, call, id=f"{kind}-{path}")
            for kind, table in (("call", CALLERS), ("read", READS)) for path, call in sorted(table.items())]


@pytest.mark.parametrize("path, call", every_call())
def test_a_request_that_was_handed_on_is_refused(monkeypatch, path, call):
    monkeypatch.setattr(runtime("gateway.session_a2a"), "is_forward_policy", lambda policy: True)
    assert PEER_WORDS in answer(monkeypatch, path, call)


@pytest.mark.parametrize("path, call", every_call())
def test_a_turn_that_cannot_be_read_is_refused_as_a_peers(monkeypatch, path, call):
    def boom():
        raise RuntimeError("boom")

    monkeypatch.setattr(runtime("gateway.session_policy"), "active_policy", boom)
    assert PEER_WORDS in answer(monkeypatch, path, call)


@pytest.mark.parametrize("path, call", every_call())
def test_a_persons_own_turn_is_not_taken_for_a_peers(monkeypatch, path, call):
    runtime("gateway.session_policy")
    assert PEER_WORDS not in answer(monkeypatch, path, call)


def test_no_plugin_tells_a_peer_apart_by_itself():
    checks, compared = set(), set()
    for source in PLUGINS.rglob("*.py"):
        path = source.relative_to(PLUGINS).as_posix()
        if "tests" in source.relative_to(PLUGINS).parts or path == "_shared/human_gate.py":
            continue
        for node in ast.walk(ast.parse(source.read_text(encoding="utf-8"))):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name in OWN_CHECKS:
                checks.add((path, node.name))
            if not isinstance(node, ast.Compare):
                continue
            operands = [node.left, *node.comparators]
            operands += [item for operand in operands if isinstance(operand, (ast.Tuple, ast.List, ast.Set))
                         for item in operand.elts]
            text = ast.unparse(node)
            # "a2a" also names a backend: only a comparison that reads the session's platform or source counts.
            if any(isinstance(item, ast.Constant) and item.value == "a2a" for item in operands) and any(
                    word in text.lower() for word in ("platform", "source")):
                compared.add((path, text))
    assert checks == set()
    assert compared == set()
