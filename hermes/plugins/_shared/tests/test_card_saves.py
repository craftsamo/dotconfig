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

TOOL = "substack_draft_create"
KEPT_DRAFT = 'substack-tools:substack_draft_create:["default/example.substack.com"]'
OTHER_DRAFT = 'substack-tools:substack_draft_create:["default/other.substack.com"]'
ONCE_DRAFT = 'substack-tools:substack_draft_create:["*"]:once-0123456789abcdef0123456789abcdef'
PERSONS_GATE = "what the person's gate says"

# The tables again, written out: an entry lets a run nobody watches make that save, so adding one to the module means
# adding it here on purpose.
TABLE = {"note": frozenset({"create_draft"})}
PACKAGE_TOOLS = {"substack_draft_create": "substack-tools", "google_gmail_draft_create": "google-tools",
                 "github_issue_create": "github-tools", "github_issue_comment": "github-tools"}
# Two targets of each package tool, as its package writes them.
TARGETS = {"substack_draft_create": ("default/example.substack.com", "default/other.substack.com"),
           "google_gmail_draft_create": ("work/drafts/new", "personal/drafts/new"),
           "github_issue_create": ("example/project", "example/other"),
           "github_issue_comment": ("example/project", "example/other")}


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


def test_the_tables_hold_what_was_put_there_on_purpose():
    assert card_saves.TABLE == TABLE
    assert card_saves.PACKAGE_TOOLS == PACKAGE_TOOLS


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


@pytest.mark.parametrize("tool, never", ((TOOL, True), ("note", False)))
def test_the_refusal_says_what_no_kept_answer_covers(monkeypatch, tool, never):
    kept(monkeypatch)
    message = card_saves.refusal(tool, NEW_DRAFT)
    assert ("That never covers a draft with a local image, which is saved in that chat alone." in message) is never


def test_a_gate_that_raises_covers_nothing(monkeypatch, caplog):
    def boom(keys):
        raise RuntimeError("boom")

    kept(monkeypatch, NEW_DRAFT)
    monkeypatch.setattr(sys.modules["tools.approval"], "permanently_covers", boom)
    assert card_saves.refusal("note", NEW_DRAFT).startswith("note: not saved.")
    assert "could not read the kept answers" in caplog.text


def runtimes_gate(monkeypatch, *entries, yolo=False, mode="manual", denial="a denial", broken=None):
    """The runtime's approval gate as ``write_refusal`` reads it, with ``entries`` kept in ``command_allowlist``.
    ``broken`` names the reader that raises."""
    def signal(name, value):
        def read():
            if name == broken:
                raise ImportError("renamed")
            return value

        return read

    tools = types.ModuleType("tools")
    tools.__path__ = []
    approval = types.ModuleType("tools.approval")
    approval._yolo_active = signal("yolo", yolo)
    approval._unattended_scan = signal("scan", ([], denial))
    approval.load_permanent_allowlist = signal("list", {f"plugin_rule:{entry}" for entry in entries})
    context = types.ModuleType("tools.approval_context")
    context._get_approval_mode = signal("mode", mode)
    tools.approval, tools.approval_context = approval, context
    for module in (tools, approval, context):
        monkeypatch.setitem(sys.modules, module.__name__, module)
    monkeypatch.setattr(gate, "write_refusal", lambda tool: PERSONS_GATE)
    monkeypatch.setattr(gate, "_agent", lambda: "the example agent")


@pytest.mark.parametrize("answer", [None, PERSONS_GATE])
def test_outside_a_card_the_persons_gate_answers_for_a_package(monkeypatch, answer):
    stand_in(monkeypatch, card="")
    runtimes_gate(monkeypatch, KEPT_DRAFT)
    monkeypatch.setattr(gate, "write_refusal", lambda tool: answer)
    assert card_saves.write_refusal(TOOL) == answer


def test_a_card_lets_a_packages_tool_on_where_an_answer_is_kept(monkeypatch):
    stand_in(monkeypatch, gate.KANBAN)
    runtimes_gate(monkeypatch, OTHER_DRAFT)
    assert card_saves.write_refusal(TOOL) is None


@pytest.mark.parametrize("tool", ["substack_draft_update", "substack_note_create", "note"])
def test_a_card_leaves_a_tool_outside_the_table_to_the_persons_gate(monkeypatch, tool):
    stand_in(monkeypatch, gate.KANBAN)
    runtimes_gate(monkeypatch, KEPT_DRAFT, f'substack-tools:{tool}:["default/example.substack.com"]')
    assert card_saves.write_refusal(tool) == PERSONS_GATE


@pytest.mark.parametrize("doors, child", [((gate.KANBAN,), True), ((gate.KANBAN, gate.BOT_AUTHOR), False),
                                          ((gate.CRON, gate.KANBAN), False)])
def test_a_child_or_a_second_door_is_left_to_the_persons_gate(monkeypatch, doors, child):
    stand_in(monkeypatch, *doors, child=child)
    runtimes_gate(monkeypatch, KEPT_DRAFT)
    assert card_saves.write_refusal(TOOL) == PERSONS_GATE


@pytest.mark.parametrize("entries", [
    (), (ONCE_DRAFT,),
    ('substack-tools:substack_draft_update:["default/example.substack.com"]',),
    ('substack-tools:substack_draft_create_bulk:["default/example.substack.com"]',),
    ('other-tools:substack_draft_create:["default/example.substack.com"]',),
    (NEW_DRAFT, "substack-tools:substack_draft_create"),
], ids=repr)
def test_without_a_kept_answer_for_the_tool_a_card_says_how_to_allow_it(monkeypatch, entries):
    stand_in(monkeypatch, gate.KANBAN)
    runtimes_gate(monkeypatch, *entries)
    message = card_saves.write_refusal(TOOL)
    kept(monkeypatch)
    assert message == card_saves.refusal(TOOL, NEW_DRAFT) and message.startswith(f"{TOOL}: not saved.")


@pytest.mark.parametrize("setup", [{"yolo": True}, {"mode": "off"}, {"denial": None}, {"broken": "yolo"},
                                   {"broken": "mode"}, {"broken": "scan"}], ids=repr)
def test_a_gate_that_might_pass_any_target_is_left_to_the_persons_gate(monkeypatch, setup):
    stand_in(monkeypatch, gate.KANBAN)
    runtimes_gate(monkeypatch, KEPT_DRAFT, **setup)
    assert card_saves.write_refusal(TOOL) == PERSONS_GATE


@pytest.mark.parametrize("signal", ["doors", "card", "child"])
def test_a_signal_that_cannot_be_read_leaves_a_package_to_the_persons_gate(monkeypatch, signal):
    stand_in(monkeypatch, gate.KANBAN, broken=signal)
    runtimes_gate(monkeypatch, KEPT_DRAFT)
    assert card_saves.write_refusal(TOOL) == PERSONS_GATE


def test_a_list_that_cannot_be_read_covers_no_package(monkeypatch, caplog):
    stand_in(monkeypatch, gate.KANBAN)
    runtimes_gate(monkeypatch, KEPT_DRAFT, broken="list")
    assert card_saves.write_refusal(TOOL).startswith(f"{TOOL}: not saved.")
    assert "could not read the kept answers" in caplog.text


def in_a_cards_process(home, probe, *args, extra_env=None):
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
    env |= {"HERMES_HOME": str(home), "HERMES_SESSION_SOURCE": "kanban", "HERMES_KANBAN_TASK": CARD,
            **(extra_env or {})}
    done = subprocess.run([sys.executable, "-c", load + probe, *args], capture_output=True, text=True, env=env,
                          cwd=str(home), timeout=PROBE_DEADLINE)
    assert done.returncode == 0, done.stderr[-2000:]
    return json.loads(done.stdout.splitlines()[-1])


# A card's call of a package's tool: what its guard says, then what the runtime's gate alone says of each target.
PACKAGE_PROBE = ("from approval.gate import request_tool_approval\n"
                 "from gateway.session_finite import finite_turn_scope\n"
                 "config, tool, keys = Path(sys.argv[1]), sys.argv[2], sys.argv[3:]\n"
                 "def seen():\n"
                 "    return [card_saves.write_refusal(tool),\n"
                 "            [request_tool_approval(tool, 'a save', rule_key=key)['approved'] for key in keys]]\n"
                 "with finite_turn_scope(True, False, True):\n")


@pytest.mark.parametrize("tool", sorted(PACKAGE_TOOLS))
def test_the_runtimes_gate_compares_the_target_of_a_packages_tool(tmp_path, tool):
    """The guard lets the tool on where an answer is kept, and the runtime's own gate passes that target alone."""
    start = f"{PACKAGE_TOOLS[tool]}:{tool}:"
    kept_key, other_key = (f'{start}["{target}"]' for target in TARGETS[tool])
    once_key = f'{start}["*"]:once-0123456789abcdef0123456789abcdef'
    config = tmp_path / "config.yaml"
    config.write_text(f"command_allowlist:\n- '{card_saves.KEY_PREFIX}{kept_key}'\n")
    probe = PACKAGE_PROBE + ("    before = seen()\n"
                             "    config.write_text('command_allowlist: []\\n')\n"
                             "    print(json.dumps([before, seen()]))")
    before, after = in_a_cards_process(tmp_path, probe, str(config), tool, kept_key, other_key, once_key)
    assert before == [None, [True, False, False]]
    assert after[0].startswith(f"{tool}: not saved.") and after[1] == [False, False, False]


@pytest.mark.parametrize("approvals, extra_env, reason", [
    ("approvals:\n  mode: off\n", {}, "approvals are off"),
    ("approvals:\n  single_query_mode: approve\n", {}, "single-query run"),
    ("", {"HERMES_YOLO_MODE": "1"}, "yolo mode is on"),
], ids=["approvals off", "single queries approved", "yolo"])
def test_a_gate_that_passes_any_target_opens_no_package_tool(tmp_path, approvals, extra_env, reason):
    """The runtime's gate alone approves a publication nobody answered for, so the guard refuses there despite the kept
    answer. Yolo is read as the process starts, so each case has one of its own."""
    config = tmp_path / "config.yaml"
    config.write_text(f"{approvals}command_allowlist:\n- '{card_saves.KEY_PREFIX}{KEPT_DRAFT}'\n")
    message, approved = in_a_cards_process(tmp_path, PACKAGE_PROBE + "    print(json.dumps(seen()))", str(config),
                                           TOOL, OTHER_DRAFT, extra_env=extra_env)
    assert approved == [True]
    assert message.startswith(f"{TOOL}: not done.") and reason in message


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
