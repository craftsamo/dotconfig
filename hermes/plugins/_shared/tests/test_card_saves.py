"""card_saves: a Kanban run makes only the saves in the table, on an answer the person kept."""

import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import types

import pytest

MODULE = Path(__file__).resolve().parent.parent / "card_saves.py"
spec = importlib.util.spec_from_file_location("card_saves_under_test", MODULE)
card_saves = importlib.util.module_from_spec(spec)
spec.loader.exec_module(card_saves)

gate = card_saves.human_gate
CARD = "t_1"
NEW_DRAFT = "note-access:new-draft:example"
OTHER_DOORS = (gate.A2A, gate.BOT_ROOM, gate.CRON, gate.KANBAN_WAKE, gate.BOT_AUTHOR, "webhook", "msgraph_webhook",
               "api_server")
PROBE_DEADLINE = 120

# The table again, written out: an entry lets a run nobody watches make that save, so adding one to the module means
# adding it here on purpose.
TABLE = {"note": frozenset({"create_draft"})}


def stand_in(monkeypatch, *doors, card=CARD, child=False, broken=None):
    """The runtime's signals: the doors the turn carries, the card it owns and whether a delegated child calls.
    ``broken`` names the one that raises."""
    def signal(name, value):
        def read():
            if name == broken:
                raise ImportError("renamed")
            return value

        return read

    agent = types.ModuleType("agent")
    agent.__path__ = []
    context = types.ModuleType("agent.delegation_context")
    context.owned_kanban_task = signal("card", card)
    context.is_delegated_child_context = signal("child", child)
    monkeypatch.setitem(sys.modules, "agent", agent)
    monkeypatch.setitem(sys.modules, "agent.delegation_context", context)
    monkeypatch.setattr(gate, "_read_doors", signal("doors", [(door, f"the {door} door") for door in doors]))


def kept(monkeypatch, *keys):
    """The keys the profile's ``command_allowlist`` holds, as ``permanently_covers`` answers for them."""
    approval = types.ModuleType("tools.approval")
    approval.permanently_covers = lambda asked: all(key in {f"plugin_rule:{key}" for key in keys} for key in asked)
    tools = types.ModuleType("tools")
    tools.__path__ = []
    monkeypatch.setitem(sys.modules, "tools", tools)
    monkeypatch.setitem(sys.modules, "tools.approval", approval)


def test_the_table_holds_what_was_put_there_on_purpose():
    assert card_saves.TABLE == TABLE


def test_a_cards_run_is_open_to_a_call_in_the_table(monkeypatch):
    stand_in(monkeypatch, gate.KANBAN)
    assert card_saves.open_to("note", "create_draft") is True


@pytest.mark.parametrize("tool, action", [
    ("note", "update_draft"), ("note", "publish"), ("note", ""), ("note", None), ("note", ["create_draft"]),
    ("substack_draft", "create_draft"),
])
def test_a_tool_or_an_action_outside_the_table_is_not(monkeypatch, tool, action):
    stand_in(monkeypatch, gate.KANBAN)
    assert card_saves.open_to(tool, action) is False


def test_the_persons_turn_is_not(monkeypatch):
    stand_in(monkeypatch, card="")
    assert card_saves.open_to("note", "create_draft") is False


@pytest.mark.parametrize("door", OTHER_DOORS)
def test_no_other_door_is(monkeypatch, door):
    stand_in(monkeypatch, door, card="")
    assert card_saves.open_to("note", "create_draft") is False


@pytest.mark.parametrize("door", OTHER_DOORS)
def test_a_card_another_door_also_started_is_not(monkeypatch, door):
    for doors in ((gate.KANBAN, door), (door, gate.KANBAN)):
        stand_in(monkeypatch, *doors)
        assert card_saves.open_to("note", "create_draft") is False


def test_a_kanban_door_without_an_owned_card_is_not(monkeypatch):
    stand_in(monkeypatch, gate.KANBAN, card="")
    assert card_saves.open_to("note", "create_draft") is False


def test_a_delegated_child_is_not(monkeypatch):
    stand_in(monkeypatch, gate.KANBAN, child=True)
    assert card_saves.open_to("note", "create_draft") is False


@pytest.mark.parametrize("signal", ["doors", "card", "child"])
def test_a_signal_that_cannot_be_read_opens_nothing(monkeypatch, signal):
    stand_in(monkeypatch, gate.KANBAN, broken=signal)
    assert card_saves.open_to("note", "create_draft") is False


def test_a_kept_answer_refuses_nothing(monkeypatch):
    kept(monkeypatch, NEW_DRAFT)
    assert card_saves.refusal("note", NEW_DRAFT) is None


@pytest.mark.parametrize("keys", [(), ("note-access:new-draft:other",), ("note-access",)], ids=repr)
def test_without_a_kept_answer_the_refusal_says_how_to_allow_it(monkeypatch, keys):
    kept(monkeypatch, *keys)
    monkeypatch.setattr(gate, "_agent", lambda: "the example agent")
    message = card_saves.refusal("note", NEW_DRAFT)
    assert message.startswith("note: not saved.")
    assert 'answering "always"' in message and "their own chat with the example agent" in message
    assert "card's folder" in message and "how to allow it" in message


def test_a_gate_that_raises_covers_nothing(monkeypatch, caplog):
    def boom(keys):
        raise RuntimeError("boom")

    kept(monkeypatch, NEW_DRAFT)
    monkeypatch.setattr(sys.modules["tools.approval"], "permanently_covers", boom)
    assert card_saves.refusal("note", NEW_DRAFT).startswith("note: not saved.")
    assert "could not read the kept answers" in caplog.text


def in_a_cards_process(home, probe, *args):
    """What ``probe`` prints last, run with the runtime itself, a home of its own and the environment of a card's
    worker; it gets ``card_saves`` loaded from the module's file."""
    pytest.importorskip("hermes_constants", reason="needs the Hermes runtime")
    load = ("import importlib.util, json, sys\n"
            "from pathlib import Path\n"
            f"spec = importlib.util.spec_from_file_location('card_saves_probe', {str(MODULE)!r})\n"
            "card_saves = importlib.util.module_from_spec(spec)\n"
            "spec.loader.exec_module(card_saves)\n")
    env = {name: value for name, value in os.environ.items()
           if name not in ("HERMES_SESSION_PLATFORM", "HERMES_CRON_SESSION", "HERMES_YOLO_MODE",
                           "HERMES_INTERACTIVE", "HERMES_GATEWAY_SESSION", "HERMES_EXEC_ASK")}
    env |= {"HERMES_HOME": str(home), "HERMES_SESSION_SOURCE": "kanban", "HERMES_KANBAN_TASK": CARD}
    done = subprocess.run([sys.executable, "-c", load + probe, *args], capture_output=True, text=True, env=env,
                          cwd=str(home), timeout=PROBE_DEADLINE)
    assert done.returncode == 0, done.stderr[-2000:]
    return json.loads(done.stdout.splitlines()[-1])


def test_a_reader_that_fails_covers_nothing(tmp_path):
    """The file holds the answer and the runtime, which has not read it before, cannot parse it."""
    (tmp_path / "config.yaml").write_text(f'command_allowlist:\n- "plugin_rule:{NEW_DRAFT}"\nbroken: [\n')
    message = in_a_cards_process(tmp_path, "print(json.dumps(card_saves.refusal('note', sys.argv[1])))", NEW_DRAFT)
    assert message.startswith("note: not saved.")


def test_the_runtimes_gate_honours_a_kept_answer_in_a_cards_run(tmp_path):
    """The runtime's own gate and signals: a kept answer approves its key and no other, counts as the gate counts it
    once the file can no longer be parsed, stops counting once it leaves the file, and approvals that are off are no
    kept answer."""
    update = "note-access:update_draft:0123456789abcdef"
    config = tmp_path / "config.yaml"
    config.write_text(f'command_allowlist:\n- "plugin_rule:{NEW_DRAFT}"\n')
    probe = ("from agent.delegation_context import delegated_child_context\n"
             "from approval.gate import request_tool_approval\n"
             "from gateway.session_finite import finite_turn_scope\n"
             "config, new, update = Path(sys.argv[1]), sys.argv[2], sys.argv[3]\n"
             "def seen(key):\n"
             "    answer = request_tool_approval('note', 'a save', rule_key=key)\n"
             "    refused = answer.get('pattern_key') in (None, card_saves.KEY_PREFIX + key)\n"
             "    return [answer['approved'], refused, card_saves.refusal('note', key) is None]\n"
             "with finite_turn_scope(True, False, True):\n"
             "    opened = [card_saves.open_to('note', 'create_draft'), card_saves.open_to('note', 'update_draft')]\n"
             "    with delegated_child_context('child'):\n"
             "        opened.append(card_saves.open_to('note', 'create_draft'))\n"
             "    answers = [seen(new), seen(update)]\n"
             "    config.write_text('command_allowlist: [\\n')\n"
             "    answers.append(seen(new))\n"
             "    config.write_text('command_allowlist: []\\n')\n"
             "    answers.append(seen(new))\n"
             "    config.write_text('approvals:\\n  mode: off\\ncommand_allowlist: []\\n')\n"
             "    answers.append(seen(new))\n"
             "print(json.dumps([opened, answers]))")
    opened, answers = in_a_cards_process(tmp_path, probe, str(config), NEW_DRAFT, update)
    assert opened == [True, False, False]
    assert answers == [[True, True, True], [False, True, False], [True, True, True], [False, True, False],
                       [True, True, False]]
