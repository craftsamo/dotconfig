import importlib.util
import json
import logging
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("kanban_cards_test", ROOT / "__init__.py")
plugin = importlib.util.module_from_spec(spec)
spec.loader.exec_module(plugin)

doors = plugin.human_gate
wakes = plugin.wakes
UNREADABLE = "unreadable"
REASONS = {**doors.AUTOMATIC_LABELS,
           doors.BOT_AUTHOR: "another agent's message_agent request started this turn"}
OTHER_DOORS = (doors.BOT_AUTHOR, doors.BOT_ROOM, doors.CRON, doors.A2A, "webhook", "msgraph_webhook", "api_server")
CHANGES = sorted(plugin.WORKER_TOOLS | plugin.CHAT_TOOLS)
READS = sorted(plugin.READS)
OWN_TOOLS = sorted(plugin.WORKER_TOOLS)
OTHERS_OF_A_RUN = sorted(plugin.CHAT_TOOLS - plugin.WORKER_TOOLS)
CARD = "t_own"
JOB = "Workspaces/.agent/20260101-job"
AREAS = [{"name": "Projects", "role": "projects", "sensitive": False},
         {"name": "Private", "role": "personal", "sensitive": True}]
TAKERS = ["writer", "Researcher"]
SECTION_LIMIT = 2_000


class Ctx:
    def __init__(self):
        self.sections = []
        self.tools = []
        self.hooks = []

    def register_system_prompt_section(self, id, content, **kwargs):
        self.sections.append((id, content, kwargs))

    def register_tool(self, **kwargs):
        self.tools.append(kwargs)

    def register_hook(self, name, callback):
        self.hooks.append((name, callback))


@pytest.fixture(autouse=True)
def base(tmp_path, monkeypatch):
    """A workspace and a Hermes root of the test's own; the account's home moves too, so nothing real is read."""
    pytest.importorskip("hermes_constants", reason="needs the Hermes runtime")
    base = tmp_path.resolve()
    (base / JOB).mkdir(parents=True)
    (base / "Workspaces/Projects/Group").mkdir(parents=True)
    layout = base / "layout.json"
    layout.write_text(json.dumps({"root": str(base / "Workspaces"), "areas": AREAS}))
    monkeypatch.setenv("WORKSPACES_LAYOUT", str(layout))
    monkeypatch.setenv("HOME", str(base / "home"))
    monkeypatch.setenv("HERMES_HOME", str(base / "hermes"))
    for name in ("WORKSPACES_ROOT", "HERMES_KANBAN_TASK", "HERMES_SESSION_SOURCE", "HERMES_SESSION_PLATFORM",
                 "HERMES_CRON_SESSION", "HERMES_DELEGATED_CHILD_CONTEXT"):
        monkeypatch.delenv(name, raising=False)
    (base / "hermes").mkdir()
    listed(base / "hermes", TAKERS)
    started_by(monkeypatch)
    hermes_started(monkeypatch, None)
    return base


def listed(root, names):
    """The root home's config with this ``kanban.dispatch_profiles``; JSON is YAML."""
    (root / "config.yaml").write_text(json.dumps({"kanban": {"dispatch_profiles": names}}))


def started_by(monkeypatch, *found):
    """A turn that carries these automatic doors, or one that cannot be read; with none, the person's."""
    def read():
        if UNREADABLE in found:
            raise ImportError("renamed")
        return [(door, REASONS[door]) for door in found]

    monkeypatch.setattr(plugin.human_gate, "_read_doors", read)


def hermes_started(monkeypatch, reason):
    monkeypatch.setattr(plugin.wakes, "started_by_hermes", lambda: reason)


def in_a_run(monkeypatch, card=CARD):
    monkeypatch.setenv("HERMES_KANBAN_TASK", card)


def call(tool, /, **args):
    return plugin.gate(tool_name=tool, args=args, session_id="chat", tool_call_id="call")


def card_args(base, **changed):
    args = {"title": "Look it up", "assignee": "writer", "body": "The goal.", "workspace_kind": "dir",
            "workspace_path": str(base / JOB / "card"), "max_runtime_seconds": 1200, **changed}
    return {name: value for name, value in args.items() if value is not ABSENT}


ABSENT = object()


def create(base, call_id="call", **changed):
    return plugin.gate(tool_name="kanban_create", args=card_args(base, **changed), session_id="chat",
                       tool_call_id=call_id)


def refusal(result):
    assert result["action"] == "block"
    return result["message"]


def counted(base, home="hermes"):
    path = base / home / "plugin-data" / "kanban-cards" / "cards.json"
    return json.loads(path.read_text())["calls"] if path.exists() else []


# --- which calls ----------------------------------------------------------------------------------


@pytest.mark.parametrize("found", [(), *((door,) for door in OTHER_DOORS), (UNREADABLE,)], ids="+".join)
@pytest.mark.parametrize("tool", READS)
def test_the_reads_are_open_in_every_turn(monkeypatch, tool, found):
    started_by(monkeypatch, *found)
    hermes_started(monkeypatch, wakes.UNBOUND)
    assert call(tool, board="other") is None
    in_a_run(monkeypatch)
    assert call(tool, task_id="t_other") is None


@pytest.mark.parametrize("tool", ["write_file", "terminal", "kanban", "specialist_call", "", None])
def test_every_other_tool_goes_on(monkeypatch, tool):
    started_by(monkeypatch, doors.CRON)
    assert plugin.gate(tool_name=tool, args={"board": "other"}) is None
    assert plugin.gate() is None


@pytest.mark.parametrize("tool", ["kanban_attach", "kanban_attach_url"])
@pytest.mark.parametrize("run", [False, True])
def test_a_file_goes_on_no_card(monkeypatch, tool, run):
    if run:
        in_a_run(monkeypatch)
    message = refusal(call(tool))
    assert message.startswith(f"{tool}: not run.")
    assert "put the file into the card's folder and name it in the card or the summary" in message


@pytest.mark.parametrize("tool", ["kanban_request_review", "kanban_request_changes"])
@pytest.mark.parametrize("run", [False, True])
def test_a_review_is_a_card_of_its_own(monkeypatch, tool, run):
    if run:
        in_a_run(monkeypatch)
    assert "A review is a card of its own that names the first one in `parents`." in refusal(call(tool))


@pytest.mark.parametrize("tool", ["kanban_archive", "kanban_", "kanban_show_all"])
def test_a_tool_the_guard_does_not_know_is_refused(tool):
    assert "knows no such tool of the board" in refusal(call(tool))


# --- the run of a card ----------------------------------------------------------------------------


@pytest.mark.parametrize("task", [ABSENT, None, "", "  ", CARD, f" {CARD} "], ids=repr)
@pytest.mark.parametrize("tool", OWN_TOOLS)
def test_a_run_works_on_its_own_card(monkeypatch, tool, task):
    in_a_run(monkeypatch)
    started_by(monkeypatch, doors.KANBAN)
    hermes_started(monkeypatch, wakes.UNBOUND)
    assert call(tool, **({} if task is ABSENT else {"task_id": task})) is None


@pytest.mark.parametrize("task", ["t_other", 7])
@pytest.mark.parametrize("tool", OWN_TOOLS)
def test_a_run_changes_no_other_card(monkeypatch, tool, task):
    in_a_run(monkeypatch)
    message = refusal(call(tool, task_id=task))
    assert "This run works on one card and changes no other." in message
    assert "name in the summary what should follow and whose work it is" in message


@pytest.mark.parametrize("tool", OTHERS_OF_A_RUN)
def test_a_run_makes_links_and_reopens_no_card(monkeypatch, base, tool):
    in_a_run(monkeypatch)
    assert "changes no other" in refusal(call(tool, **card_args(base)))
    assert counted(base) == []


@pytest.mark.parametrize("child", [False, True])
def test_a_delegated_child_changes_nothing(monkeypatch, child):
    from agent.delegation_context import delegated_child_context

    if child:
        in_a_run(monkeypatch)
    with delegated_child_context("child"):
        for tool in sorted(plugin.CHAT_TOOLS):
            assert "A delegated child does not make this write." in refusal(call(tool))
        assert call("kanban_show") is None


# --- a chat ---------------------------------------------------------------------------------------


@pytest.mark.parametrize("found", [*((door,) for door in OTHER_DOORS), (UNREADABLE,),
                                   (doors.BOT_AUTHOR, doors.KANBAN_WAKE)], ids="+".join)
@pytest.mark.parametrize("tool", sorted(plugin.CHAT_TOOLS))
def test_an_automatic_turn_changes_no_card(base, monkeypatch, tool, found):
    started_by(monkeypatch, *found)
    reason = doors.UNREADABLE_TURN if UNREADABLE in found else REASONS[found[0]]
    message = refusal(call(tool, **card_args(base)))
    assert message.startswith(f"{tool}: not run. A card is made or changed only in a turn the person started or a "
                              f"card's report started, and {reason}.")
    assert "Nothing was made or changed; name the follow-up in your answer: what, and for which agent." in message
    assert counted(base) == []


@pytest.mark.parametrize("found", [(), (doors.KANBAN_WAKE,)], ids=["the person's", "a card's report"])
@pytest.mark.parametrize("tool", sorted(plugin.CHAT_TOOLS))
def test_the_persons_turn_and_a_cards_report_change_cards(base, monkeypatch, tool, found):
    started_by(monkeypatch, *found)
    assert call(tool, **card_args(base)) is None


@pytest.mark.parametrize("reason", [
    wakes.ORIGINS["kanban_wake"], wakes.ORIGINS["process_notification"], wakes.ORIGINS["delegation_result"],
    wakes.VOICE])
def test_what_carries_on_the_persons_request_changes_cards(base, monkeypatch, reason):
    hermes_started(monkeypatch, reason)
    assert create(base) is None


@pytest.mark.parametrize("reason", [wakes.DELIVERED, *wakes.PRODUCERS.values(), wakes.HIDDEN_PROMPT, wakes.BY_ITSELF,
                                    wakes.UNBOUND])
@pytest.mark.parametrize("tool", sorted(plugin.CHAT_TOOLS))
def test_every_other_turn_hermes_starts_changes_no_card(base, monkeypatch, tool, reason):
    hermes_started(monkeypatch, reason)
    message = refusal(call(tool, **card_args(base)))
    assert f"and {reason}. Nothing was made or changed" in message
    assert counted(base) == []


def test_only_a_run_has_a_heartbeat(monkeypatch):
    assert "Only the run of a card has a heartbeat." in refusal(call("kanban_heartbeat"))
    in_a_run(monkeypatch)
    assert call("kanban_heartbeat") is None


@pytest.mark.parametrize("board", ["other", " Other ", 1, 0, False, ["default"]], ids=repr)
@pytest.mark.parametrize("run", [False, True])
def test_the_agents_share_one_board(base, monkeypatch, run, board):
    if run:
        in_a_run(monkeypatch)
    message = refusal(call("kanban_comment", board=board, task_id=CARD, body="x"))
    assert "The agents share one board" in message and "Leave `board` out" in message


@pytest.mark.parametrize("board", [None, "", "  ", "default", " Default "], ids=repr)
def test_the_default_board_is_the_one_board(base, board):
    assert create(base, board=board) is None


# --- what a new card says -------------------------------------------------------------------------


def test_a_card_that_says_everything_is_made_and_counted(base):
    assert create(base, parents=["t_1"], priority=2, tenant="t", initial_status="blocked", idempotency_key="k",
                  skills=["s"], completion_contract="local-only") is None
    assert counted(base) == ["chat:call"]


REFUSED = {
    "model": ("a-model", "its own model"),
    "provider": ("a-provider", "its own model"),
    "goal_mode": (True, "250 turns"),
    "goal_max_turns": (5, "250 turns"),
    "project": ("p", "the place is the folder"),
    "project_id": ("p", "the place is the folder"),
    "triage": ("true", "write it out, or leave it"),
    "completion_contract": ("owner/repo", "only `local-only` is taken"),
    "session_id": ("s", "the chat that made the card"),
}


def test_every_refused_field_has_a_case():
    assert set(REFUSED) == set(plugin.REFUSED_FIELDS)


@pytest.mark.parametrize("field", sorted(REFUSED))
def test_a_field_that_changes_how_or_where_a_card_runs_is_refused(base, field):
    value, why = REFUSED[field]
    message = refusal(create(base, **{field: value}))
    assert f"Leave `{field}` out:" in message and why in message
    assert "No card was made." in message and counted(base) == []


@pytest.mark.parametrize("value", [None, "", "  ", False], ids=repr)
@pytest.mark.parametrize("field", sorted(REFUSED))
def test_a_field_that_says_nothing_is_not_given(base, field, value):
    assert create(base, **{field: value}) is None


@pytest.mark.parametrize("value", ["false", " FALSE ", "no", "0", 0], ids=repr)
@pytest.mark.parametrize("field", sorted(REFUSED))
def test_a_no_is_not_given_in_a_flag_alone(base, field, value):
    assert (create(base, **{field: value}) is None) == (field in plugin.FLAGS)


@pytest.mark.parametrize("value", ["x", None, False], ids=repr)
def test_a_field_no_card_has_is_refused_whatever_it_says(base, value):
    assert "`branch` is no field of a card." in refusal(create(base, branch=value))


@pytest.mark.parametrize("name", ["writer", " Writer ", "researcher", "RESEARCHER"])
def test_a_card_goes_to_an_agent_the_dispatcher_takes_cards_for(base, name):
    assert create(base, assignee=name) is None


@pytest.mark.parametrize("name", [ABSENT, None, "", "creator", "writer,researcher", ["writer"]], ids=repr)
def test_a_card_for_anyone_else_is_refused_with_the_list(base, name):
    assert "`assignee` is an agent that takes cards: writer, researcher." in refusal(create(base, assignee=name))


def test_the_list_may_be_one_text_with_commas(base):
    listed(base / "hermes", " writer , Researcher,")
    assert create(base) is None
    assert "cards: writer, researcher." in refusal(create(base, assignee="creator"))


@pytest.mark.parametrize("config", [
    "", "kanban:\n", "kanban: []\n", "model: x\n", "kanban:\n  dispatch_profiles:\n",
    "kanban:\n  dispatch_profiles: []\n", "kanban:\n  dispatch_profiles: ''\n", "kanban:\n  dispatch_profiles: 3\n",
    "kanban:\n  dispatch_profiles: [writer, 3]\n", "kanban:\n  dispatch_profiles: {writer: 1}\n",
    "kanban: [unclosed\n", "- a list\n", None,
], ids=repr)
def test_without_a_list_the_board_takes_no_card(base, config):
    path = base / "hermes" / "config.yaml"
    path.unlink() if config is None else path.write_text(config)
    assert "the board names no agent that takes cards" in refusal(create(base))
    assert counted(base) == []


def test_the_list_is_the_root_homes_at_every_call(base, monkeypatch):
    """A named profile's own config says nothing about who takes cards, and a changed list applies at once."""
    profile = base / "hermes" / "profiles" / "writer"
    profile.mkdir(parents=True)
    listed(profile, ["creator"])
    monkeypatch.setenv("HERMES_HOME", str(profile))
    assert create(base) is None
    assert "cards: writer, researcher." in refusal(create(base, assignee="creator"))
    listed(base / "hermes", ["creator"])
    assert create(base, "next", assignee="creator") is None
    assert counted(base, "hermes/profiles/writer") == ["chat:call", "chat:next"]


@pytest.mark.parametrize("place", [f"{JOB}/card", f"{JOB}/card/deeper", "Workspaces/.agent/20260102-new/card",
                                   "Workspaces/Projects/Group/.agent/20260101-job/card"])
def test_a_card_works_in_a_folder_below_a_job_folder(base, place):
    assert create(base, workspace_path=str(base / place)) is None


def test_a_place_below_the_home_folder_may_start_with_a_tilde(base, monkeypatch):
    monkeypatch.setenv("HOME", str(base))
    assert create(base, workspace_path=f"~/{JOB}/card") is None


@pytest.mark.parametrize("place", [
    ABSENT, None, "", 7, "card", f"{JOB}/card", "/tmp/card", "~nobody-here/card",
])
def test_a_place_that_is_not_the_path_of_a_folder_is_refused_with_the_form(base, place):
    message = refusal(create(base, workspace_path=place))
    assert "`workspace_kind` is `dir` and `workspace_path` the absolute path of a folder of the card's own" in message
    assert f"{base}/Workspaces/.agent/<YYYYMMDD>-<job>/<card>/ or a Group's .agent/<YYYYMMDD>-<job>/<card>/" in message


@pytest.mark.parametrize("place", [
    "Workspaces", "Workspaces/.agent", JOB, f"{JOB}/card/../..", "Workspaces/Projects/Group",
    "Workspaces/Projects/.agent/20260101-job/card", "Workspaces/Private/Group/.agent/20260101-job/card",
    "outside/.agent/20260101-job/card",
])
def test_a_place_outside_a_job_folder_is_refused(base, place):
    assert "a folder of the card's own" in refusal(create(base, workspace_path=str(base / place)))


def test_a_link_that_leads_out_of_the_job_folder_is_refused(base):
    (base / "elsewhere").mkdir()
    (base / JOB / "card").symlink_to(base / "elsewhere")
    assert "a folder of the card's own" in refusal(create(base))


@pytest.mark.parametrize("kind", [ABSENT, None, "", "scratch", "worktree", "Dir"], ids=repr)
def test_a_card_has_a_folder_of_the_kind_dir(base, kind):
    assert "`workspace_kind` is `dir`" in refusal(create(base, workspace_kind=kind))


def test_a_job_folder_of_a_group_that_is_not_there_is_refused(base):
    message = refusal(create(base, workspace_path=str(base / "Workspaces/Projects/Grop/.agent/20260101-job/card")))
    assert f"there is no folder {base}/Workspaces/Projects/Grop: check the name." in message
    assert not (base / "Workspaces/Projects/Grop").exists()


@pytest.mark.parametrize("seconds", [1, 1200, 10800, "1", "3600", "10800"], ids=repr)
def test_a_card_says_how_long_it_may_take(base, seconds):
    assert create(base, max_runtime_seconds=seconds) is None


@pytest.mark.parametrize("seconds", [ABSENT, None, "", 0, -1, 10801, "10801", "0", True, False, 60.0, "60.0", " 60",
                                     "-5", "an hour", "١"], ids=repr)
def test_a_time_that_is_missing_or_out_of_range_is_refused_with_what_is_usual(base, seconds):
    message = refusal(create(base, max_runtime_seconds=seconds))
    assert "`max_runtime_seconds` is a whole number from 1 to 10800" in message
    assert "1200 for a look-up, 3600 for a text or a change of code, up to 10800 for a film" in message
    assert counted(base) == []


def test_every_fault_of_a_card_is_told_at_once(base):
    message = refusal(create(base, assignee="nobody", workspace_kind="scratch", max_runtime_seconds=ABSENT,
                             model="m", triage=True, colour="red"))
    for fault in ("Leave `model` out", "Leave `triage` out", "`colour` is no field", "`assignee` is an agent",
                  "`workspace_kind` is `dir`", "`max_runtime_seconds` is a whole number"):
        assert fault in message
    assert message.startswith("kanban_create: not run. No card was made. Send it again with these put right:")


def test_a_call_whose_arguments_are_no_mapping_says_nothing_a_card_needs():
    for args in (None, "x", ["x"]):
        message = refusal(plugin.gate(tool_name="kanban_create", args=args))
        assert "`assignee`" in message and "`workspace_kind`" in message and "`max_runtime_seconds`" in message


# --- the number a day -----------------------------------------------------------------------------


def test_an_agent_makes_twenty_cards_a_day(base, monkeypatch):
    for number in range(20):
        assert create(base, str(number)) is None
    message = refusal(create(base, "20"))
    assert "20 of today's 20 cards are used, and the next ones open at midnight." in message
    assert "Say in your answer which cards are left to make, and for which agent." in message
    assert len(counted(base)) == 20
    assert create(base, "3") is None  # the runtime may ask twice about one call
    assert call("kanban_comment", task_id="t_1", body="x") is None
    monkeypatch.setattr(plugin.daily_count, "today", lambda: "2099-01-01")
    assert create(base, "21") is None
    assert counted(base) == ["chat:21"]


@pytest.mark.parametrize("break_it", [
    lambda base: (base / "hermes/plugin-data/kanban-cards/cards.json").write_text("not json"),
    lambda base: (base / "hermes/plugin-data/kanban-cards/cards.json").mkdir(),
], ids=["a file that is no count", "a folder"])
def test_a_count_that_cannot_be_read_makes_no_card(base, break_it):
    (base / "hermes/plugin-data/kanban-cards").mkdir(parents=True)
    break_it(base)
    assert "could not be checked" in refusal(create(base))


# --- fails closed ---------------------------------------------------------------------------------


@pytest.mark.parametrize("owner,name", [
    (plugin, "_owned_card"), (plugin.human_gate, "child_refusal"), (plugin.wakes, "started_by_hermes"),
    (plugin.workspace_layout, "load"), (plugin.job_file, "holder"), (plugin.daily_count, "add"),
    (plugin, "_takers"),
])
def test_an_error_anywhere_refuses_the_call_and_leaves_the_reads(base, monkeypatch, caplog, owner, name):
    def boom(*args, **kwargs):
        raise RuntimeError("boom")

    monkeypatch.setattr(owner, name, boom)
    with caplog.at_level(logging.WARNING):
        message = refusal(create(base))
    assert message == f"kanban_create: not run. {plugin.UNCHECKED}"
    assert "Say in your answer what is left and whose work it is." in message
    assert len(caplog.records) == 1 and "boom" in caplog.records[0].getMessage()
    assert call("kanban_show") is None


# --- the prompt section ---------------------------------------------------------------------------


@pytest.mark.parametrize("platform", ["cli", "local", "tui", "desktop", "telegram", ""])
def test_a_chat_is_told_how_to_work_with_cards(platform):
    text = plugin.render({"platform": platform})
    assert text == plugin.CHAT_SECTION and text.startswith("# Cards: work you hand to another agent\n\n- ")


@pytest.mark.parametrize("platform", sorted(plugin.NO_CARDS))
def test_a_session_that_makes_no_card_gets_no_section(monkeypatch, platform):
    assert plugin.render({"platform": platform}) == ""
    in_a_run(monkeypatch)
    assert plugin.render({"platform": platform}) == ""


def test_a_run_is_told_it_works_on_one_card(monkeypatch):
    in_a_run(monkeypatch)
    text = plugin.render({"platform": "cli"})
    assert text == plugin.WORKER_SECTION and text.startswith("# You work on one card\n\n- ")


def test_a_session_whose_card_cannot_be_read_is_no_run(monkeypatch):
    def boom():
        raise ImportError("renamed")

    monkeypatch.setattr(plugin, "_owned_card", boom)
    assert plugin.render({"platform": "cli"}) == plugin.CHAT_SECTION


def test_both_texts_fit_the_limit_asked_for():
    assert max(len(plugin.CHAT_SECTION), len(plugin.WORKER_SECTION)) <= plugin.MAX_CHARS < SECTION_LIMIT


def test_the_plugin_registers_one_section_and_one_hook():
    ctx = Ctx()
    plugin.register(ctx)
    assert ctx.sections == [(plugin.PLUGIN, plugin.render, {"max_chars": plugin.MAX_CHARS})]
    assert ctx.hooks == [("pre_tool_call", plugin.gate)]
    assert ctx.tools == []
