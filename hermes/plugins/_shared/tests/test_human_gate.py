"""human_gate: when no person can answer an approval card, a messaging write is refused."""

import builtins
import importlib.util
from pathlib import Path
import sys
import types

import pytest

spec = importlib.util.spec_from_file_location("human_gate_under_test",
                                              Path(__file__).resolve().parent.parent / "human_gate.py")
hg = importlib.util.module_from_spec(spec)
spec.loader.exec_module(hg)

CLI, GATEWAY, ASK, NOBODY = (None, True, False, False), (None, False, True, False), (None, False, False, True), \
    (None, False, False, False)

PERSON_AUTHOR = {"id": "42", "name": "A person", "is_bot": False}
BOT_AUTHOR = {"id": "bot:writer", "name": "writer", "is_bot": True}
AUTOMATIC = hg.AUTOMATIC_LABELS
MESSAGE_AGENT = "another agent's message_agent request started this turn"
LAUNCHED = "a command another Hermes turn ran started this turn"


def turn(monkeypatch, *, author=None, source="", policy_platform=None, platform="", env=None, room=None, cron=None,
         kanban="", origin=None, child=False, forward=False, launched=False, without=None, broken=None):
    """A stand-in for the runtime's signals of who started the turn; the defaults are a plain CLI turn.
    ``without`` removes one accessor (a re-pin renamed it), ``broken`` makes one raise."""
    env = env or {}
    policy = None if policy_platform is None else types.SimpleNamespace(platform=policy_platform, source=source)
    accessors = {
        "agent.delegation_context": {"owned_kanban_task": lambda: kanban, "is_delegated_child_context": lambda: child},
        "cron.execution_identity": {"current_cron_execution": lambda: cron},
        "gateway.hosted_room_execution_policy": {"current_room_execution_policy": lambda: room},
        "gateway.session_a2a": {"is_forward_policy": lambda candidate: forward and candidate is policy},
        "gateway.session_context": {
            "bound_session_env": lambda name: platform if name == "HERMES_SESSION_PLATFORM" else "",
            "bound_turn_origin": lambda: origin,
            "get_session_env": lambda name, default="": env.get(name, default)},
        "gateway.session_finite": {"hermes_launched_turn": lambda: launched},
        "gateway.session_ingress": {"admission_author": types.SimpleNamespace(get=lambda: author)},
        "gateway.session_policy": {"active_policy": lambda: policy},
        "hermes_cli.plugin_session": {"session_source": lambda: source},
    }
    for package in ("agent", "cron", "gateway", "hermes_cli"):
        stub = types.ModuleType(package)
        stub.__path__ = []
        monkeypatch.setitem(sys.modules, package, stub)
    for name, attributes in accessors.items():
        module = types.ModuleType(name)
        for attribute, value in attributes.items():
            if (name, attribute) == without:
                continue
            if (name, attribute) == broken:
                value = _raise
            setattr(module, attribute, value)
        monkeypatch.setitem(sys.modules, name, module)


def _raise(*_args, **_kwargs):
    raise RuntimeError("boom")


@pytest.fixture(autouse=True)
def a_persons_turn(monkeypatch):
    """Unless a test says otherwise, the turn is a plain CLI turn."""
    turn(monkeypatch)


def hermes(monkeypatch, *, yolo=False, mode="manual", cron=False, single=False, platform="local",
           presence=GATEWAY):
    """A stand-in for Hermes' approval modules, so each situation can be set up on its own."""
    approval = types.SimpleNamespace(_yolo_active=lambda: yolo, _presence=lambda: presence)
    context = types.SimpleNamespace(
        _get_approval_mode=lambda: mode, _is_cron_approval_context=lambda: cron,
        _is_single_query_approval_context=lambda: single, _get_session_platform=lambda: platform)
    tools = types.ModuleType("tools")
    tools.approval, tools.approval_context = approval, context
    monkeypatch.setitem(sys.modules, "tools", tools)


# `presence` is (callback, is_cli, is_gateway, is_ask); the three that count as "a person can answer":
PERSON = {"an interactive terminal": (None, True, False, False), "a chat gateway": (None, False, True, False),
          "an ask bridge": (None, False, False, True)}


@pytest.mark.parametrize("where", sorted(PERSON))
def test_a_person_who_can_answer_lets_the_card_through(monkeypatch, where):
    hermes(monkeypatch, presence=PERSON[where])
    assert hg.no_human() is None


@pytest.mark.parametrize("setup, reason", [
    ({"yolo": True}, "yolo mode is on"),
    ({"mode": "off"}, "approvals are off (approvals.mode: off)"),
    ({"cron": True}, "this is a cron job"),
    ({"single": True}, "this is a single-query run"),
    ({"platform": "webhook"}, "this platform is unattended"),
    ({"platform": "msgraph_webhook"}, "this platform is unattended"),
    ({"platform": "api_server"}, "this platform is unattended"),
    ({"presence": (None, False, False, False)}, "nobody is present to answer"),
])
def test_each_way_around_the_card_is_named(monkeypatch, setup, reason):
    hermes(monkeypatch, **setup)
    assert hg.no_human() == reason


def test_hermes_dash_z_is_yolo_so_it_is_refused(monkeypatch):
    """`hermes -z` sets HERMES_YOLO_MODE=1 before it runs the agent; Hermes then approves every card unasked.
    Even with a person present in some other sense, YOLO wins: the card would never be shown."""
    hermes(monkeypatch, yolo=True, presence=PERSON["an interactive terminal"])
    assert hg.no_human() == "yolo mode is on"


def test_yolo_is_judged_before_the_presence_of_a_person(monkeypatch):
    hermes(monkeypatch, yolo=True, cron=True, single=True, platform="webhook")
    assert hg.no_human() == "yolo mode is on"


def test_it_fails_closed_when_hermes_cannot_be_read(monkeypatch):
    monkeypatch.setitem(sys.modules, "tools", None)             # `from tools import ...` raises ImportError
    assert hg.no_human() == "Hermes' approval context could not be read"

    real_import = builtins.__import__

    def broken(name, *args, **kwargs):
        if name == "tools":
            raise RuntimeError("no hermes here")
        return real_import(name, *args, **kwargs)

    monkeypatch.undo()
    monkeypatch.setattr(builtins, "__import__", broken)
    assert hg.no_human() == "Hermes' approval context could not be read"


def test_a_check_that_itself_breaks_fails_closed(monkeypatch):
    hermes(monkeypatch)
    sys.modules["tools"].approval._presence = lambda: (_ for _ in ()).throw(RuntimeError("boom"))
    assert hg.no_human() == "Hermes' approval context could not be read"


# --- a turn an automatic door started ---------------------------------------------------------------

PERSON_TURNS = {
    "a CLI turn": {"source": "cli", "policy_platform": "cli"},
    "an app chat turn": {"source": "gui", "policy_platform": "desktop", "author": PERSON_AUTHOR},
    "a Bot Chat turn typed by the person": {"source": "tui", "policy_platform": "tui", "author": PERSON_AUTHOR},
    "a turn outside any session": {},
    "a messaging chat turn": {"platform": "telegram", "author": PERSON_AUTHOR},
}


@pytest.mark.parametrize("where", sorted(PERSON_TURNS))
def test_a_turn_the_person_started_is_not_automatic(monkeypatch, where):
    turn(monkeypatch, **PERSON_TURNS[where])
    assert hg.automatic_turn() is None


@pytest.mark.parametrize("door, signals, reason", [
    ("a message_agent delivery", {"author": BOT_AUTHOR}, MESSAGE_AGENT),
    ("a peer's message_agent delivery", {"author": {"id": "bot:host/writer", "name": "w", "is_bot": True}}, MESSAGE_AGENT),
    ("a bot id without the flag", {"author": {"id": "bot:writer", "name": "writer", "is_bot": False}}, MESSAGE_AGENT),
    ("a flagged bot without an id", {"author": {"id": None, "name": "writer", "is_bot": True}}, MESSAGE_AGENT),
    ("a group-chat member turn", {"source": "bot_room", "policy_platform": "bot_room"}, AUTOMATIC["bot_room"]),
    ("a group-chat source alone", {"source": "bot_room"}, AUTOMATIC["bot_room"]),
    ("a group-chat platform alone", {"policy_platform": "bot_room"}, AUTOMATIC["bot_room"]),
    ("a remote room's execution policy", {"room": object()}, AUTOMATIC["bot_room"]),
    ("a Kanban run in the gateway", {"source": "kanban", "policy_platform": "cli"}, AUTOMATIC["kanban"]),
    ("a Kanban worker process", {"env": {"HERMES_SESSION_SOURCE": "kanban"}}, AUTOMATIC["kanban"]),
    ("a task the worker owns", {"kanban": "t_1"}, AUTOMATIC["kanban"]),
    ("a cron run", {"cron": object()}, AUTOMATIC["cron"]),
    ("a cron run's delegated child", {"env": {"HERMES_CRON_SESSION": "1"}}, AUTOMATIC["cron"]),
    ("a webhook", {"platform": "webhook"}, AUTOMATIC["webhook"]),
    ("an MS Graph webhook", {"platform": "msgraph_webhook"}, AUTOMATIC["msgraph_webhook"]),
    ("an API-server run", {"platform": "api_server"}, AUTOMATIC["api_server"]),
    ("the A2A adapter", {"platform": "a2a"}, AUTOMATIC["a2a"]),
    ("an A2A session source", {"source": "a2a", "policy_platform": "a2a"}, AUTOMATIC["a2a"]),
    ("a forwarded A2A request", {"source": "cli", "policy_platform": "local", "forward": True}, AUTOMATIC["a2a"]),
    ("a command another turn ran", {"source": "cli", "policy_platform": "cli", "launched": True}, LAUNCHED),
    ("a card's report", {"source": "cli", "policy_platform": "cli", "origin": "kanban_wake"}, AUTOMATIC["kanban_wake"]),
])
def test_each_automatic_door_is_named(monkeypatch, door, signals, reason):
    turn(monkeypatch, **signals)
    assert hg.automatic_turn() == reason


OTHER_DOORS = [
    {"author": BOT_AUTHOR}, {"source": "bot_room", "policy_platform": "bot_room"}, {"room": object()},
    {"source": "kanban"}, {"kanban": "t_1"}, {"platform": "webhook"}, {"platform": "msgraph_webhook"},
    {"platform": "api_server"}, {"platform": "a2a"}, {"forward": True, "policy_platform": "local"}, {"launched": True},
    {"origin": "kanban_wake"},
]


@pytest.mark.parametrize("cron", [{"cron": object()}, {"env": {"HERMES_CRON_SESSION": "1"}}])
def test_a_caller_may_let_a_cron_run_through(monkeypatch, cron):
    turn(monkeypatch, **cron)
    assert hg.automatic_turn(allow={hg.CRON}) is None
    assert hg.automatic_turn(allow=[hg.CRON]) is None
    assert hg.automatic_turn() == AUTOMATIC["cron"]
    assert hg.automatic_turn(allow={hg.KANBAN}) == AUTOMATIC["cron"]


@pytest.mark.parametrize("signals", OTHER_DOORS)
def test_letting_cron_through_lets_no_other_door_through(monkeypatch, signals):
    turn(monkeypatch, **signals)
    reason = hg.automatic_turn()
    assert reason and hg.automatic_turn(allow={hg.CRON}) == reason


@pytest.mark.parametrize("signals", OTHER_DOORS)
def test_a_cron_run_another_door_also_started_is_still_refused(monkeypatch, signals):
    turn(monkeypatch, cron=object(), **signals)
    assert hg.automatic_turn(allow={hg.CRON}) not in (None, AUTOMATIC["cron"])


def test_an_unreadable_turn_is_never_let_through(monkeypatch):
    turn(monkeypatch, cron=object(), broken=("gateway.session_policy", "active_policy"))
    every_door = {hg.CRON, hg.A2A, hg.BOT_ROOM, hg.KANBAN, hg.KANBAN_WAKE, hg.BOT_AUTHOR, *AUTOMATIC}
    assert hg.automatic_turn(allow=every_door) == hg.UNREADABLE_TURN


def test_no_human_refuses_a_cron_run_as_it_does_every_door(monkeypatch):
    hermes(monkeypatch)
    turn(monkeypatch, cron=object())
    assert hg.no_human() == AUTOMATIC["cron"]


def test_a_caller_may_let_a_cards_report_through_and_nothing_with_it(monkeypatch):
    turn(monkeypatch, origin="kanban_wake")
    assert hg.automatic_turn(allow={hg.KANBAN_WAKE}) is None
    assert hg.automatic_turn(allow={hg.KANBAN, hg.CRON}) == AUTOMATIC["kanban_wake"]
    turn(monkeypatch, origin="kanban_wake", author=BOT_AUTHOR)
    assert hg.automatic_turn(allow={hg.KANBAN_WAKE}) == MESSAGE_AGENT


@pytest.mark.parametrize("origin", ["process_notification", "delegation_result", "a_new_origin"])
def test_another_turn_the_runtime_marks_is_no_door(monkeypatch, origin):
    turn(monkeypatch, origin=origin)
    assert hg.automatic_turn() is None


def test_a_cron_flag_that_is_off_is_not_cron(monkeypatch):
    turn(monkeypatch, env={"HERMES_CRON_SESSION": "0"})
    assert hg.automatic_turn() is None


@pytest.mark.parametrize("accessor", [
    ("agent.delegation_context", "owned_kanban_task"), ("cron.execution_identity", "current_cron_execution"),
    ("gateway.hosted_room_execution_policy", "current_room_execution_policy"),
    ("gateway.session_a2a", "is_forward_policy"), ("gateway.session_context", "bound_session_env"),
    ("gateway.session_context", "get_session_env"), ("gateway.session_context", "bound_turn_origin"),
    ("gateway.session_ingress", "admission_author"),
    ("gateway.session_finite", "hermes_launched_turn"),
    ("gateway.session_policy", "active_policy"), ("hermes_cli.plugin_session", "session_source"),
])
def test_a_signal_that_cannot_be_read_fails_closed(monkeypatch, accessor):
    turn(monkeypatch, without=accessor)                                  # a re-pin renamed it
    assert hg.automatic_turn() == hg.UNREADABLE_TURN
    turn(monkeypatch, broken=accessor)                                   # it raises
    assert hg.automatic_turn() == hg.UNREADABLE_TURN


def test_a_runtime_that_cannot_be_imported_fails_closed(monkeypatch):
    monkeypatch.setitem(sys.modules, "gateway.session_ingress", None)
    assert hg.automatic_turn() == hg.UNREADABLE_TURN


@pytest.mark.parametrize("author", ["someone", 7, ["bot:writer"]])
def test_an_author_that_is_not_a_mapping_fails_closed(monkeypatch, author):
    turn(monkeypatch, author=author)
    assert hg.automatic_turn() == hg.UNREADABLE_TURN


@pytest.mark.parametrize("signals", [
    pytest.param({"env": {"HERMES_SESSION_SOURCE": "a2a"}}, id="by-source"),
    pytest.param({"platform": "a2a"}, id="by-platform"),
    pytest.param({"policy_platform": "a2a"}, id="by-policy"),
    pytest.param({"policy_platform": "local", "forward": True}, id="handed-on"),
    pytest.param({"env": {"HERMES_SESSION_PLATFORM": "a2a"}, "launched": True}, id="by-a-command-of-one"),
])
def test_a_peers_request_is_told_apart_however_it_came(monkeypatch, signals):
    turn(monkeypatch, **signals)
    assert hg.inbound_peer() is True


@pytest.mark.parametrize("signals", [{}, *PERSON_TURNS.values(), {"cron": object()}, {"author": BOT_AUTHOR}])
def test_any_other_turn_is_no_peers(monkeypatch, signals):
    turn(monkeypatch, **signals)
    assert hg.inbound_peer() is False


def test_a_turn_that_cannot_be_read_counts_as_a_peers(monkeypatch):
    turn(monkeypatch, broken=("gateway.session_policy", "active_policy"))
    assert hg.inbound_peer() is True


def test_no_human_names_an_automatic_turn_after_the_other_checks(monkeypatch):
    hermes(monkeypatch)
    turn(monkeypatch, author=BOT_AUTHOR)
    assert hg.no_human() == MESSAGE_AGENT
    hermes(monkeypatch, yolo=True)
    assert hg.no_human() == "yolo mode is on"


def test_no_human_lets_a_caller_allow_a_bot_authored_turn(monkeypatch):
    hermes(monkeypatch)
    turn(monkeypatch, author=BOT_AUTHOR)
    assert hg.no_human() == MESSAGE_AGENT
    assert hg.no_human(allow={hg.BOT_AUTHOR}) is None
    assert hg.no_human(allow=[hg.CRON]) == MESSAGE_AGENT


@pytest.mark.parametrize("kanban", [{"kanban": "t_1"}, {"source": "kanban"}])
def test_a_cards_worker_the_runtime_marks_as_launched_is_a_kanban_run_alone(monkeypatch, kanban):
    turn(monkeypatch, launched=True, **kanban)
    assert hg.automatic_turn() == AUTOMATIC["kanban"]
    assert hg.automatic_turn(allow={hg.KANBAN}) is None


def test_a_bot_authored_launched_turn_keeps_the_authors_reason(monkeypatch):
    turn(monkeypatch, author=BOT_AUTHOR, launched=True)
    assert hg.automatic_turn() == MESSAGE_AGENT
    assert hg.automatic_turn(allow={hg.BOT_AUTHOR}) is None


@pytest.mark.parametrize("signals, reason", [
    ({"source": "bot_room", "policy_platform": "bot_room"}, AUTOMATIC["bot_room"]),
    ({"kanban": "t_1"}, AUTOMATIC["kanban"]),
    ({"cron": object()}, AUTOMATIC["cron"]),
    ({"platform": "webhook"}, AUTOMATIC["webhook"]),
    ({"platform": "a2a"}, AUTOMATIC["a2a"]),
    ({"cron": object(), "author": BOT_AUTHOR}, AUTOMATIC["cron"]),
])
def test_allowing_a_bot_authored_turn_lets_no_other_door_through(monkeypatch, signals, reason):
    hermes(monkeypatch)
    turn(monkeypatch, **signals)
    assert hg.no_human(allow={hg.BOT_AUTHOR}) == reason


@pytest.mark.parametrize("setup, reason", [
    ({"yolo": True}, "yolo mode is on"),
    ({"mode": "off"}, "approvals are off (approvals.mode: off)"),
    ({"presence": NOBODY}, "nobody is present to answer"),
])
def test_allowing_a_door_never_lets_a_missing_person_through(monkeypatch, setup, reason):
    hermes(monkeypatch, **setup)
    turn(monkeypatch, author=BOT_AUTHOR)
    assert hg.no_human(allow={hg.BOT_AUTHOR}) == reason


def test_allowing_a_door_still_fails_closed_when_the_turn_cannot_be_read(monkeypatch):
    hermes(monkeypatch)
    turn(monkeypatch, broken=("gateway.session_policy", "active_policy"))
    assert hg.no_human(allow={hg.BOT_AUTHOR}) == hg.UNREADABLE_TURN


@pytest.mark.parametrize("where", sorted(PERSON_TURNS))
def test_no_human_lets_a_turn_the_person_started_through(monkeypatch, where):
    hermes(monkeypatch)
    turn(monkeypatch, **PERSON_TURNS[where])
    assert hg.no_human() is None


def test_no_human_fails_closed_when_the_turn_cannot_be_read(monkeypatch):
    hermes(monkeypatch)
    turn(monkeypatch, broken=("gateway.session_policy", "active_policy"))
    assert hg.no_human() == hg.UNREADABLE_TURN


def active_profile(monkeypatch, name):
    """A stand-in for the runtime's ``hermes_cli.profiles.get_active_profile_name``."""
    profiles = types.ModuleType("hermes_cli.profiles")
    profiles.get_active_profile_name = name if callable(name) else (lambda: name)
    monkeypatch.setitem(sys.modules, "hermes_cli", types.ModuleType("hermes_cli"))
    monkeypatch.setitem(sys.modules, "hermes_cli.profiles", profiles)


def test_a_write_the_agent_makes_itself_is_no_childs(monkeypatch):
    turn(monkeypatch)
    assert hg.child_refusal("a_tool") is None


def test_a_delegated_child_is_refused_and_told_to_report(monkeypatch):
    turn(monkeypatch, child=True)
    assert hg.automatic_turn() is None                                   # it runs inside the person's turn
    refusal = hg.child_refusal("a_tool")
    assert refusal.startswith("a_tool: not done.") and "Nothing was sent or changed" in refusal
    assert "the agent that delegated makes the write itself" in refusal


@pytest.mark.parametrize("how", ["without", "broken"])
def test_a_call_that_may_be_a_childs_is_refused(monkeypatch, how):
    turn(monkeypatch, **{how: ("agent.delegation_context", "is_delegated_child_context")})
    assert "delegated child" in hg.child_refusal("a_tool")


def test_a_write_the_person_asked_the_agent_for_may_show_its_card(monkeypatch):
    hermes(monkeypatch)
    turn(monkeypatch)
    assert hg.write_refusal("a_tool") is None


def test_a_write_of_a_delegated_child_is_refused_as_a_childs(monkeypatch):
    hermes(monkeypatch)
    turn(monkeypatch, child=True)
    assert hg.write_refusal("a_tool") == hg.child_refusal("a_tool") is not None


@pytest.mark.parametrize("child", [False, True])
def test_a_write_in_an_automatic_turn_is_refused_with_its_reason(monkeypatch, child):
    hermes(monkeypatch)
    turn(monkeypatch, cron=object(), child=child)
    active_profile(monkeypatch, "example")               # after turn(), which stubs the hermes_cli package
    assert hg.write_refusal("a_tool") == hg.refusal("a_tool", "this is a cron run")


def test_the_refusal_says_what_did_not_happen_why_and_what_to_do(monkeypatch):
    active_profile(monkeypatch, "example")
    text = hg.refusal("discord_message_send", "yolo mode is on")
    assert text.startswith("discord_message_send: not done.") and "yolo mode is on" in text
    assert "Nothing was sent or changed" in text
    assert text.endswith("ask the user to make this request directly in their own chat with the example agent, "
                         "where the card reaches them.")
    assert "Assistant" not in text


def test_the_refusal_reads_right_for_a_turn_nobody_started(monkeypatch):
    active_profile(monkeypatch, "example")
    text = hg.refusal("discord_message_send", MESSAGE_AGENT)
    assert f"in a turn they started, and this turn offers none ({MESSAGE_AGENT})." in text
    assert text.endswith("directly in their own chat with the example agent, where the card reaches them.")


def test_the_refusal_names_the_agent_that_is_running(monkeypatch):
    active_profile(monkeypatch, "writer")
    assert "chat with the writer agent," in hg.refusal("tool", "cron")
    active_profile(monkeypatch, "assistant")
    assert "chat with the assistant agent," in hg.refusal("tool", "cron")


@pytest.mark.parametrize("name", [None, ""])
def test_the_refusal_stays_neutral_when_the_name_is_unknown(monkeypatch, name):
    active_profile(monkeypatch, name)
    assert "directly in their own chat with this agent, where" in hg.refusal("tool", "cron")


def test_the_refusal_stays_neutral_when_the_runtime_cannot_be_read(monkeypatch):
    def boom():
        raise RuntimeError("no home")

    active_profile(monkeypatch, boom)
    assert "directly in their own chat with this agent, where" in hg.refusal("tool", "cron")
    monkeypatch.setitem(sys.modules, "hermes_cli.profiles", None)        # the import itself fails
    assert "directly in their own chat with this agent, where" in hg.refusal("tool", "cron")
