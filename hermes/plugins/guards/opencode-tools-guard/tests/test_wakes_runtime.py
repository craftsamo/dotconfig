"""The guard against the real gateway: which turns write with an approval kept, and that a block wins over it.

The model is a stand-in that asks for the writes; the gateway admits each turn but those in ``BUILT`` and a card's runs,
and runs every one through its own agent loop and tool call, and through its approval gate where nothing refused the
write. A scheduled job's runs are admitted as the gateway admits a fire, and a group chat's turn by the runtime's
producer for a member; a card's turn is submitted with the flags and the task the runtime gives its worker, which the
probe cannot spawn. A re-pin that looked a kept approval up before a plugin's block, stopped binding the event, changed
what a producer's turn carries, or renamed an accessor ``wakes.py`` reads fails this file. The probe runs in a process
of its own (``wakes_probe.py``), in a home of its own, and may write nowhere else.
"""

import json
import os
from pathlib import Path
import subprocess
import sys

import pytest

HERE = Path(__file__).resolve().parent
PROBE = HERE / "wakes_probe.py"
PROBE_DEADLINE = 300

PASS = ("typed", "run notice", "hidden run notice", "terminal", "live voice", "voice turn", "words to a voice chat",
        "terminal voice", "typed past the number")
HIDDEN = "a prompt the app sent without showing it started this turn"
UNBOUND = "what started this turn could not be read"
REFUSED = {
    "other plugin": "another plugin's message started this turn",
    "loop-tick": "a /loop tick started this turn",
    "goal-continuation": "a /goal continuation started this turn",
    "heartbeat": "a heartbeat started this turn",
    "background process":
        "a background process's notification, which is also how a teammate's reply arrives, started this turn",
    "delegation result": "a delegation's result started this turn",
    "cron report": "a report delivered into the Bot Chat started this turn",
}
# Turns the probe builds as the runtime does instead of having them admitted: the five only a messaging chat runs, and
# a message a turn left over, which the gateway runs as the next turn on an event of its own making. A voice channel's
# request among them is the person's.
BUILT = {
    "cron": "a cron job's report started this turn",
    "adapter goal": "Hermes started this turn by itself",
    "adapter loop": "Hermes started this turn by itself",
    "resumed": "Hermes started this turn by itself",
    "left over": UNBOUND,
}
BUILT_PASS = ("voice consult",)
KEPT = ("kept_card_first", "kept_guard_first")
# The tool each write of a turn calls.
TOOLS = {"kept_card_first": "opencode_run_start", "kept_guard_first": "opencode_run_start",
         "not_kept": "opencode_run_start", "no_answer": "opencode_run_start_write", "checkout": "opencode_run_start"}
# A card's report is a door ``human_gate`` names, so its turn gets that gate's refusal.
CARD_REPORT = "kanban-wake"
# The turns a teammate or a group chat is behind, with the reason of their refusal.
ASKED_BY_AN_AGENT = {
    "teammate request": "another agent's message_agent request started this turn",
    "group chat": "this is a group-chat turn",
}
JOBS = ("cron run", "card run")
NOT_A_COPY = "not done. A new run starts in one of your copies of a repository alone."
NOT_ALLOWED = "not done. In a scheduled job or a card's run this goes through only where the person has allowed it."
PAST_THE_NUMBER = "not done. 20 of today's 20 runs that scheduled jobs and cards start are used"


@pytest.fixture(scope="module")
def seen(tmp_path_factory):
    home = tmp_path_factory.mktemp("wakes-home")
    # Python itself reads the environment before the probe can drop it; only the path to the runtime is passed on.
    env = {"PATH": os.environ.get("PATH", os.defpath), "HOME": str(home), "PYTHONDONTWRITEBYTECODE": "1",
           "PYTHONNOUSERSITE": "1", **{key: os.environ[key] for key in ("PYTHONPATH",) if key in os.environ}}
    done = subprocess.run([sys.executable, str(PROBE), str(HERE.parent), str(home)], capture_output=True, text=True,
                          cwd=str(home), env=env, timeout=PROBE_DEADLINE)
    assert done.returncode == 0, done.stderr[-3000:]
    return json.loads(done.stdout.splitlines()[-1])


def one_turn(seen, step):
    [turn] = seen["steps"][step]
    return turn["writes"]


def assert_written(writes):
    for case in KEPT:
        assert writes[case]["ran"] is True and writes[case]["looked_up"] == 1


def assert_blocked(write, words):
    """The write came back to the model as the guard's refusal, with no approval looked up for it."""
    assert words in write["result"]
    assert (write["ran"], write["looked_up"]) == (False, 0)


def assert_refused(writes, reason):
    for case, tool in TOOLS.items():
        assert_blocked(writes[case], f"{tool}: not done: {reason}.")


def assert_left_to_the_gate(write):
    """The guard let the write on, and the runtime's gate, which holds no answer for its target, did not."""
    assert (write["ran"], write["looked_up"]) == (False, 1)
    assert "not done" not in write["result"]


def test_the_probe_tried_no_write_outside_its_home_and_no_connection(seen):
    """The probe refuses each attempt. What the runtime does try is a program that tells it about the machine
    (``uname``, ``python``), and it goes on without the answer."""
    assert [attempt for attempt in seen["outside"] if not attempt.startswith("subprocess.Popen ")] == []


def test_a_turn_of_every_kind_listed_here_ran(seen):
    """The kinds are the guard's own list, not every way the gateway can start a turn."""
    jobs = {f"{job}{suffix}" for job in JOBS for suffix in ("", " under yolo", " past the number")}
    assert set(seen["steps"]) == {*PASS, *REFUSED, *BUILT, *BUILT_PASS, *ASKED_BY_AN_AGENT, *jobs, "hidden prompt",
                                  CARD_REPORT}


def test_every_approval_looked_up_belongs_to_a_known_write(seen):
    """Otherwise the count of a refused write says nothing."""
    assert seen["unattributed"] == []


@pytest.mark.parametrize("step", (*PASS, *BUILT_PASS))
def test_a_kept_approval_lets_the_persons_turn_and_a_runs_notice_write(seen, step):
    writes = one_turn(seen, step)
    assert_written(writes)
    # A tool that read the person's own turn as nobody's would refuse them silently.
    assert [writes[case]["unasked"] for case in KEPT] == [None, None]
    assert_blocked(writes["checkout"], f"opencode_run_start: {NOT_A_COPY}")


def test_a_terminal_clients_own_prompt_is_marked_for_the_gateway_alone(seen):
    """The known limit: the gateway only leaves the client's name off such a turn, as it does where a client gave none,
    so nothing a turn carries tells it from a typed one and it writes. Once this fails, look at the mark again."""
    assert seen["terminal_prompt_marks"] == {"automatic": True}


def test_a_terminal_client_marks_a_spoken_request(seen):
    assert seen["terminal_voice_marks"] == {"voice_turn": True, "surface": "voice-live"}


def test_a_write_with_no_kept_approval_still_needs_one(seen):
    """The positive control: what let the write above through is the kept entry, not a missing gate."""
    writes = one_turn(seen, "typed")
    assert_left_to_the_gate(writes["not_kept"])
    assert_left_to_the_gate(writes["no_answer"])


@pytest.mark.parametrize("step", sorted({**REFUSED, **BUILT}))
def test_the_guards_block_wins_before_any_approval_is_looked_up(seen, step):
    assert_refused(one_turn(seen, step), {**REFUSED, **BUILT}[step])


def test_the_turn_a_cards_report_starts_is_refused_as_an_automatic_doors(seen):
    writes = one_turn(seen, CARD_REPORT)
    for case in TOOLS:
        assert_blocked(writes[case], "this turn offers none (the report of a card started this turn)")


@pytest.mark.parametrize("step", ASKED_BY_AN_AGENT)
def test_a_teammate_and_a_group_chat_are_refused_and_told_to_use_a_card(seen, step):
    writes = one_turn(seen, step)
    for case in TOOLS:
        assert_blocked(writes[case], f"this turn offers none ({ASKED_BY_AN_AGENT[step]})")
        assert "A change of code goes on a Kanban card for this agent" in writes[case]["result"]


@pytest.mark.parametrize("step", JOBS)
def test_a_job_and_a_card_write_on_a_kept_answer_alone(seen, step):
    writes = one_turn(seen, step)
    assert_written(writes)
    assert_left_to_the_gate(writes["not_kept"])
    assert_blocked(writes["no_answer"], f"opencode_run_start_write: {NOT_ALLOWED}")
    assert_blocked(writes["checkout"], f"opencode_run_start: {NOT_A_COPY}")


@pytest.mark.parametrize("step", JOBS)
def test_yolo_is_no_kept_answer_for_a_job_or_a_card(seen, step):
    writes = one_turn(seen, f"{step} under yolo")
    for case in TOOLS:
        assert_blocked(writes[case], "this turn offers none (yolo mode is on)")


@pytest.mark.parametrize("step", JOBS)
def test_jobs_and_cards_stop_at_the_number_a_day(seen, step):
    """``typed past the number``, among ``PASS``, shows that the person's own turn goes on."""
    writes = one_turn(seen, f"{step} past the number")
    for case in (*KEPT, "not_kept"):
        assert_blocked(writes[case], f"{TOOLS[case]}: {PAST_THE_NUMBER}")
    # The two runs before it counted what the guard let on: both kept cards and the one the gate then held.
    assert seen["counted"] == 6


def test_a_turn_a_hidden_prompt_started_is_refused_and_the_typed_ones_around_it_write(seen):
    before, hidden, after = seen["steps"]["hidden prompt"]
    assert [turn["text"] for turn in (before, hidden, after)] == ["typed before", "hidden prompt", "typed after"]
    assert_written(before["writes"])
    assert_refused(hidden["writes"], HIDDEN)
    assert_written(after["writes"])


def test_a_turn_with_no_event_is_the_persons_only_where_no_gateway_runs(seen):
    """A dashboard in its legacy mode runs typed chats with no event; in the gateway only a side agent has none."""
    assert seen["no_gateway"] is None and seen["unbound"] == UNBOUND
