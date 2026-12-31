"""human_gate.automatic_turn reads the real runtime: every signal it relies on must still exist.

No stand-ins here. A re-pin that renames or reshapes one of these accessors would make ``automatic_turn``
refuse every write (it fails closed), or worse, stop recognizing a door; this file fails first. The probe
runs in a process of its own (``turn_signals_probe.py``): importing the gateway into the test run would
change what other tests see loaded. The doors themselves are covered with stand-ins in ``test_human_gate.py``.
"""

import json
import os
from pathlib import Path
import subprocess
import sys

import pytest

HERE = Path(__file__).resolve().parent
HUMAN_GATE = HERE.parent / "human_gate.py"
PROBE = HERE / "turn_signals_probe.py"
SIGNAL_ENV = ("HERMES_SESSION_SOURCE", "HERMES_SESSION_PLATFORM", "HERMES_CRON_SESSION", "HERMES_KANBAN_TASK")
PROBE_DEADLINE = 120

MESSAGE_AGENT = "another agent's message_agent request started this turn"
LAUNCHED = "a command another Hermes turn ran started this turn"
LABELS = {"a2a": "inbound A2A started this turn", "bot_room": "this is a group-chat turn",
          "kanban": "this is a Kanban run", "cron": "this is a cron run", "webhook": "a webhook started this turn",
          "api_server": "an API-server request started this turn"}


@pytest.fixture(scope="module")
def seen():
    """What the probe saw in a plain process, as the launching shell leaves it (a CLI turn)."""
    env = {name: value for name, value in os.environ.items() if name not in SIGNAL_ENV}
    done = subprocess.run([sys.executable, str(PROBE), str(HUMAN_GATE)], capture_output=True, text=True,
                          env=env, cwd=str(HERE), timeout=PROBE_DEADLINE)
    assert done.returncode == 0, done.stderr[-2000:]
    return json.loads(done.stdout.splitlines()[-1])


def test_a_cli_turn_outside_any_gateway_turn_is_a_persons_turn(seen):
    assert seen["outside"] is None and seen["after"] is None


def test_every_accessor_the_gate_reads_exists_and_answers_outside_a_turn(seen):
    assert seen["author_default"] is True
    assert seen["outside_accessors"] == [None, "", None, None, "", "", "", "", False, False, None]


def test_a_bot_author_is_what_the_gate_looks_for(seen):
    """``message_agent`` stamps ``{"id": "bot:<profile>", "is_bot": True}``; a person's author is neither."""
    assert seen["bot_author"]["is_bot"] is True and seen["bot_author"]["id"] == "bot:writer"
    assert seen["peer_bot_id"] == "bot:host/writer"
    assert seen["person_author"]["is_bot"] is False and seen["person_author"]["id"] == "42"


def test_a_bot_authored_delivery_is_automatic_and_a_persons_message_is_not(seen):
    assert seen["bot_turn"] == MESSAGE_AGENT
    assert seen["person_turn"] is None


def test_a_delegated_child_is_told_apart_from_the_agent_in_the_persons_turn(seen):
    assert seen["agents_own_call"] is None
    assert "delegated child" in seen["childs_call"]
    assert seen["childs_turn"] is None                    # no automatic door: only ``child_refusal`` names it


@pytest.mark.parametrize("door", ["bot", "room", "a2a", "webhook", "api_server", "kanban", "cron"])
def test_a_child_of_an_automatic_turn_is_in_that_turn_too(seen, door):
    assert seen[f"{door}_childs_turn"] == seen[f"{door}_turn"] is not None


def test_a_forwarded_a2a_policy_is_recognized_by_its_policy_alone(seen):
    assert seen["forward"] == [True, {"id": "peer", "name": "peer", "is_bot": True}]


def test_a_room_execution_policy_makes_a_group_chat_turn(seen):
    assert seen["room_turn"] == LABELS["bot_room"]


@pytest.mark.parametrize("door", ["a2a", "webhook", "api_server", "kanban", "cron"])
def test_a_bound_session_names_its_door(seen, door):
    assert seen[f"{door}_turn"] == LABELS[door]


def test_only_a_cron_run_can_be_let_through(seen):
    assert seen["cron_turn_cron_allowed"] is None
    for door in ("a2a", "webhook", "api_server", "kanban"):
        assert seen[f"{door}_turn_cron_allowed"] == LABELS[door]


def test_a_messaging_chat_is_not_a_door(seen):
    assert seen["telegram_turn"] is None


def test_the_turn_a_cards_report_starts_is_a_door_its_child_is_in_too(seen):
    report = "the report of a card started this turn"
    assert seen["kanban_wake_turn"] == seen["kanban_wake_childs_turn"] == report
    assert seen["kanban_wake_turn_allowed"] is None


@pytest.mark.parametrize("origin", ["process_notification", "delegation_result"])
def test_the_other_turns_the_runtime_marks_are_no_door(seen, origin):
    assert seen[f"{origin}_turn"] is None and seen[f"{origin}_childs_turn"] is None


def test_the_environment_of_a_kanban_worker_process_is_automatic(seen):
    assert seen["kanban_process"] == LABELS["kanban"] and seen["kanban_task"] == LABELS["kanban"]


def test_a_turn_a_command_of_another_turn_started_is_a_teammates(seen):
    assert seen["launched_turn"] == seen["launched_childs_turn"] == LAUNCHED
    assert seen["launched_turn_bot_allowed"] is None
    assert seen["launched_turn_kanban_allowed"] == LAUNCHED
    assert seen["after_launched"] is None


def test_the_same_command_typed_by_the_person_is_the_persons_turn(seen):
    assert seen["typed_query_turn"] is None


def test_a_launched_turn_with_a_kanban_source_is_a_kanban_run_alone(seen):
    assert seen["launched_card_turn"] == LABELS["kanban"]
    assert seen["launched_card_turn_kanban_allowed"] is None


def test_the_marker_of_a_turns_command_is_the_one_the_runtime_reads(monkeypatch):
    """The terminal stamps it on every command, and a ``chat -q`` run there reads it to say it was launched. A re-pin
    that drops either half would leave that turn looking like the person's."""
    pytest.importorskip("hermes_constants", reason="needs the Hermes runtime")
    from agent import turn_lineage
    from terminal_backends import local

    marker = turn_lineage.TURN_LINEAGE_ENV
    stamped = local._make_run_env({})[marker]
    assert stamped == local._terminal_env({"PATH": os.defpath})[marker] == "1"
    for name in turn_lineage._LINEAGE_MARKERS:
        monkeypatch.delenv(name, raising=False)
    assert turn_lineage.launched_by_hermes_turn() is False
    monkeypatch.setenv(marker, stamped)
    assert turn_lineage.launched_by_hermes_turn() is True
