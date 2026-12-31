from concurrent.futures import ThreadPoolExecutor
import importlib.util
import json
from pathlib import Path
import sys
import threading
import types

import pytest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("media_spend_test", ROOT / "__init__.py")
plugin = importlib.util.module_from_spec(spec)
spec.loader.exec_module(plugin)
REAL_AGENT = plugin._agent
REAL_NO_HUMAN = plugin.human_gate.no_human
BOT_AUTHOR_DOOR = (plugin.human_gate.BOT_AUTHOR, "another agent's message_agent request started this turn")

NO_HUMAN_REASON = "another agent's message_agent request started this turn"
LOCAL = "local:stable-audio-3-medium"
FAL = "fal-ai/stable-audio-25/text-to-audio"
SPENDS_AND_UPLOADS = ("image_generate", "video_generate", "audio_analyze", "video_analyze")


class Ctx:
    def __init__(self):
        self.tools = {}
        self.hooks = []

    def register_tool(self, **kwargs):
        self.tools[kwargs["name"]] = kwargs

    def register_hook(self, name, callback):
        self.hooks.append((name, callback))


@pytest.fixture(autouse=True)
def isolated(monkeypatch):
    monkeypatch.setattr(plugin.human_gate, "no_human", lambda allow=(): None)     # a person's turn
    monkeypatch.setattr(plugin, "_agent", lambda: "the audio-creator agent")


@pytest.fixture
def person_absent(monkeypatch):
    monkeypatch.setattr(plugin.human_gate, "no_human", lambda allow=(): NO_HUMAN_REASON)


@pytest.fixture
def runtime(monkeypatch):
    """The real ``no_human`` over a stand-in runtime: a person can answer, and the turn carries ``doors``."""
    doors = []
    approval = types.SimpleNamespace(_yolo_active=lambda: False, _presence=lambda: (None, False, True, False))
    context = types.SimpleNamespace(
        _get_approval_mode=lambda: "manual", _is_cron_approval_context=lambda: False,
        _is_single_query_approval_context=lambda: False, _get_session_platform=lambda: "telegram")
    tools = types.ModuleType("tools")
    tools.approval, tools.approval_context = approval, context
    monkeypatch.setitem(sys.modules, "tools", tools)
    monkeypatch.setattr(plugin.human_gate, "_read_doors", lambda: list(doors))
    monkeypatch.setattr(plugin.human_gate, "no_human", REAL_NO_HUMAN)
    return doors


def gate(tool, **args):
    return plugin.gate(tool_name=tool, args=args)


def is_block(result):
    return isinstance(result, dict) and result["action"] == "block"


def job(tmp_path, tool, engine):
    """A job directory whose state file freezes ``engine``, in the shape of the named tool."""
    state = {"engine": engine} if tool == "sfx_generate" else {"frozen": {"settings": {"engine": engine}}}
    (tmp_path / "state.json").write_text(json.dumps(state))
    return str(tmp_path)


def boom(*args, **kwargs):
    raise RuntimeError("boom")


@pytest.mark.parametrize("tool", SPENDS_AND_UPLOADS)
def test_a_persons_turn_lets_every_spend_and_upload_through(tool):
    assert gate(tool, prompt="a prompt") is None


def test_a_persons_turn_lets_every_job_action_through(tmp_path):
    for tool, args in (
        ("sfx_generate", {"action": "start", "engine": FAL}),
        ("sfx_generate", {"action": "next", "job_dir": job(tmp_path, "sfx_generate", FAL)}),
        ("music_generate", {"action": "start", "paid_approved": True}),
        ("music_generate", {"action": "next", "job_dir": job(tmp_path, "music_generate", FAL)}),
    ):
        assert gate(tool, **args) is None


@pytest.mark.parametrize("tool", SPENDS_AND_UPLOADS)
def test_spends_and_uploads_are_blocked_where_no_person_started_the_turn(person_absent, tool):
    result = gate(tool, prompt="a prompt")
    assert is_block(result)
    assert tool in result["message"] and NO_HUMAN_REASON in result["message"]
    assert "nothing was generated or sent" in result["message"]
    assert "the audio-creator agent" in result["message"]


def test_the_guard_lets_only_the_bot_authored_door_through(monkeypatch):
    seen = []
    monkeypatch.setattr(plugin.human_gate, "no_human", lambda allow=(): seen.append(set(allow)))
    assert gate("image_generate", prompt="a prompt") is None
    assert seen == [{plugin.human_gate.BOT_AUTHOR}]


@pytest.mark.parametrize("tool", SPENDS_AND_UPLOADS)
def test_a_turn_another_agents_request_started_may_spend_and_upload(runtime, tool):
    runtime.append(BOT_AUTHOR_DOOR)
    assert gate(tool, prompt="a prompt") is None


def test_a_bot_authored_turn_may_run_the_paid_job_actions(runtime, tmp_path):
    runtime.append(BOT_AUTHOR_DOOR)
    for tool, args in (
        ("sfx_generate", {"action": "start", "engine": FAL}),
        ("sfx_generate", {"action": "next", "job_dir": job(tmp_path, "sfx_generate", FAL)}),
        ("music_generate", {"action": "start", "paid_approved": True}),
        ("music_generate", {"action": "next", "job_dir": job(tmp_path, "music_generate", FAL)}),
    ):
        assert gate(tool, **args) is None


@pytest.mark.parametrize("door", ("bot_room", "kanban", "kanban_wake", "cron", "webhook", "msgraph_webhook",
                                  "api_server", "a2a"))
@pytest.mark.parametrize("tool", SPENDS_AND_UPLOADS)
def test_every_other_automatic_door_still_blocks(runtime, tool, door):
    runtime.append((door, plugin.human_gate.AUTOMATIC_LABELS[door]))
    result = gate(tool, prompt="a prompt")
    assert is_block(result) and plugin.human_gate.AUTOMATIC_LABELS[door] in result["message"]


@pytest.mark.parametrize("door", ("bot_room", "kanban", "cron", "a2a"))
def test_another_door_beside_the_bot_authored_one_still_blocks(runtime, door):
    runtime.extend((BOT_AUTHOR_DOOR, (door, plugin.human_gate.AUTOMATIC_LABELS[door])))
    assert is_block(gate("image_generate", prompt="a prompt"))


def test_a_bot_authored_turn_with_no_person_present_still_blocks(runtime, monkeypatch):
    runtime.append(BOT_AUTHOR_DOOR)
    monkeypatch.setattr(sys.modules["tools"].approval, "_presence", lambda: (None, False, False, False))
    assert is_block(gate("image_generate", prompt="a prompt"))


def test_a_turn_whose_signals_cannot_be_read_still_blocks(runtime, monkeypatch):
    runtime.append(BOT_AUTHOR_DOOR)
    monkeypatch.setattr(plugin.human_gate, "_read_doors", boom)
    assert is_block(gate("image_generate", prompt="a prompt"))


@pytest.mark.parametrize(("profile", "named"), (("creator", "the creator agent"),
                                               ("image-creator", "the image-creator agent"), (None, "this agent"),
                                               ("", "this agent")))
def test_the_agent_is_named_as_human_gate_names_it(monkeypatch, profile, named):
    stub = types.ModuleType("hermes_cli.profiles")
    stub.get_active_profile_name = lambda: profile
    monkeypatch.setitem(sys.modules, "hermes_cli", types.ModuleType("hermes_cli"))
    monkeypatch.setitem(sys.modules, "hermes_cli.profiles", stub)
    monkeypatch.setattr(plugin, "_agent", REAL_AGENT)
    assert plugin._agent() == named == plugin.human_gate._agent()


@pytest.mark.parametrize("engine", (None, LOCAL, "local:other"))
def test_sfx_start_on_the_local_engine_passes(person_absent, engine):
    args = {"action": "start", "text": "a door"}
    if engine is not None:
        args["engine"] = engine
    assert gate("sfx_generate", **args) is None


def test_sfx_start_on_a_fal_engine_is_blocked(person_absent):
    assert is_block(gate("sfx_generate", action="start", engine=FAL, paid_approved=True))


def test_sfx_next_follows_the_jobs_frozen_engine(person_absent, tmp_path):
    assert gate("sfx_generate", action="next", job_dir=job(tmp_path, "sfx_generate", LOCAL)) is None
    assert is_block(gate("sfx_generate", action="next", job_dir=job(tmp_path, "sfx_generate", FAL)))


@pytest.mark.parametrize("tool", ("sfx_generate", "music_generate"))
class TestUnreadableJobState:
    def test_a_missing_state_is_blocked(self, person_absent, tmp_path, tool):
        assert is_block(gate(tool, action="next", job_dir=str(tmp_path)))

    def test_a_missing_job_dir_is_blocked(self, person_absent, tool):
        assert is_block(gate(tool, action="next"))

    def test_a_relative_job_dir_is_blocked(self, person_absent, tmp_path, tool, monkeypatch):
        job(tmp_path, tool, LOCAL)
        monkeypatch.chdir(tmp_path.parent)
        assert is_block(gate(tool, action="next", job_dir=tmp_path.name))

    def test_a_symlinked_state_is_blocked(self, person_absent, tmp_path, tool):
        real = tmp_path / "real"
        real.mkdir()
        job(real, tool, LOCAL)
        linked = tmp_path / "linked"
        linked.mkdir()
        (linked / "state.json").symlink_to(real / "state.json")
        assert is_block(gate(tool, action="next", job_dir=str(linked)))

    @pytest.mark.parametrize("content", ("not json", "[]", "{}", '{"engine": 7}', '{"frozen": 1}'))
    def test_a_state_without_a_local_engine_is_blocked(self, person_absent, tmp_path, tool, content):
        (tmp_path / "state.json").write_text(content)
        assert is_block(gate(tool, action="next", job_dir=str(tmp_path)))

    def test_a_state_that_is_a_directory_is_blocked(self, person_absent, tmp_path, tool):
        (tmp_path / "state.json").mkdir()
        assert is_block(gate(tool, action="next", job_dir=str(tmp_path)))

    def test_resume_passes_even_without_a_state(self, person_absent, tmp_path, tool):
        assert gate(tool, action="resume", job_dir=str(tmp_path)) is None

    @pytest.mark.parametrize("action", (None, "cancel", 3))
    def test_any_other_action_is_blocked(self, person_absent, tool, action):
        assert is_block(gate(tool, action=action))


def test_music_start_is_a_spend_only_with_paid_approved(person_absent):
    assert gate("music_generate", action="start", approved_plan="plan.json") is None
    assert is_block(gate("music_generate", action="start", approved_plan="plan.json", paid_approved=True))
    assert is_block(gate("music_generate", action="start", paid_approved=False))


def test_music_next_follows_the_frozen_settings_engine(person_absent, tmp_path):
    assert gate("music_generate", action="next", job_dir=job(tmp_path, "music_generate", LOCAL)) is None
    assert is_block(gate("music_generate", action="next", job_dir=job(tmp_path, "music_generate", FAL)))


def test_a_state_in_the_other_tools_shape_is_not_read(person_absent, tmp_path):
    job(tmp_path, "sfx_generate", LOCAL)
    assert is_block(gate("music_generate", action="next", job_dir=str(tmp_path)))
    job(tmp_path, "music_generate", LOCAL)
    assert is_block(gate("sfx_generate", action="next", job_dir=str(tmp_path)))


@pytest.mark.parametrize("tool", ("terminal", "text_to_speech", "read_file", "sfx_engines", "image_generat"))
def test_other_tools_are_untouched(person_absent, tool):
    assert gate(tool, command="ls") is None


def test_a_non_string_tool_name_and_non_mapping_args_are_handled(person_absent):
    assert plugin.gate(tool_name=None, args=None) is None
    assert is_block(plugin.gate(tool_name="sfx_generate", args=None))
    assert is_block(plugin.gate(tool_name="image_generate", args=None))


def test_a_failing_check_blocks_a_spend_but_not_another_tool(monkeypatch):
    monkeypatch.setattr(plugin.human_gate, "no_human", boom)
    for tool in SPENDS_AND_UPLOADS:
        assert gate(tool) == {"action": "block", "message": plugin.UNCHECKED_MESSAGE}
    assert gate("sfx_generate", action="start", engine=FAL) == {"action": "block", "message": plugin.UNCHECKED_MESSAGE}
    assert gate("terminal", command="ls") is None
    monkeypatch.setattr(plugin, "_spends", boom)
    assert gate("music_generate", action="resume") == {"action": "block", "message": plugin.UNCHECKED_MESSAGE}
    assert gate("terminal", command="ls") is None
    assert gate("text_to_speech", text="hello") is None


def test_register_installs_one_hook_and_no_tool():
    ctx = Ctx()
    plugin.register(ctx)
    assert ctx.tools == {} and ctx.hooks == [("pre_tool_call", plugin.gate)]


class SettingCtx(Ctx):
    """A context whose settings hold ``value`` as the number a day of ``tools``."""

    def __init__(self, value, *tools):
        super().__init__()
        self.settings = {plugin.DAILY[tool].setting: value for tool in tools or ("image_generate",)}

    def get_config(self, key, default=None):
        return self.settings.get(key, default)


class FailingCtx(Ctx):
    get_config = staticmethod(boom)


def registered(ctx):
    plugin.register(ctx)
    assert ctx.tools == {} and [name for name, _ in ctx.hooks] == ["pre_tool_call"]
    return ctx.hooks[0][1]


def picture(hook, call_id="", chat="chat"):
    return hook(tool_name="image_generate", args={"prompt": "a prompt"}, session_id=chat, tool_call_id=call_id)


@pytest.fixture
def home(monkeypatch, tmp_path):
    """The agent's Hermes home, which the test may move."""
    current = [tmp_path / "home"]
    constants = types.ModuleType("hermes_constants")
    constants.get_hermes_home = lambda: current[0]
    monkeypatch.setitem(sys.modules, "hermes_constants", constants)
    return current


@pytest.fixture
def today(monkeypatch):
    current = ["2030-01-01"]
    monkeypatch.setattr(plugin.daily_count, "today", lambda: current[0])
    return current


def count_file(home):
    return home[0] / "plugin-data" / "media-spend" / "pictures.json"


def counted(home):
    return json.loads(count_file(home).read_text())


def listen(hook, call_id="", chat="chat"):
    return hook(tool_name="audio_analyze", args={"audio_url": "take.wav"}, session_id=chat, tool_call_id=call_id)


def test_the_number_counts_and_refuses(runtime, home, today):
    hook = registered(SettingCtx(2))
    assert picture(hook, "one") is None and picture(hook, "two") is None
    result = picture(hook, "three")
    assert is_block(result)
    assert "2 of today's 2 generations" in result["message"] and "midnight" in result["message"]
    assert "needs no generation" in result["message"] and "answer" in result["message"]
    assert counted(home) == {"day": "2030-01-01", "calls": ["chat:one", "chat:two"]}


def test_a_repeated_call_is_counted_once(runtime, home, today):
    hook = registered(SettingCtx(2))
    assert picture(hook, "one") is None and picture(hook, "one") is None
    assert picture(hook, "two") is None
    assert picture(hook, "two") is None
    assert counted(home)["calls"] == ["chat:one", "chat:two"]


def test_the_same_id_in_another_chat_is_another_call(runtime, home, today):
    hook = registered(SettingCtx(2))
    assert picture(hook, "one", "a chat") is None and picture(hook, "one", "another chat") is None
    assert is_block(picture(hook, "one", "a third chat"))


def test_a_call_without_an_id_counts_each_time(runtime, home, today):
    hook = registered(SettingCtx(2))
    assert picture(hook) is None and picture(hook) is None
    assert is_block(picture(hook))
    assert len(set(counted(home)["calls"])) == 2


def test_a_new_day_starts_at_zero(runtime, home, today):
    hook = registered(SettingCtx(1))
    assert picture(hook, "one") is None and is_block(picture(hook, "two"))
    today[0] = "2030-01-02"
    assert picture(hook, "two") is None
    assert counted(home) == {"day": "2030-01-02", "calls": ["chat:two"]}


@pytest.mark.parametrize("door", (None, "bot_author", "bot_room", "kanban", "kanban_wake", "cron"))
def test_an_allowed_door_may_ask_for_a_picture_with_nobody_present(runtime, home, today, monkeypatch, door):
    if door:
        runtime.append((door, "a reason"))
    monkeypatch.setattr(sys.modules["tools"].approval, "_presence", lambda: (None, False, False, False))
    monkeypatch.setattr(plugin.human_gate, "no_human", boom)
    assert picture(registered(SettingCtx(1)), "one") is None


@pytest.mark.parametrize("door", ("webhook", "msgraph_webhook", "api_server", "a2a"))
def test_another_door_is_refused_and_not_counted(runtime, home, today, door):
    runtime.extend((BOT_AUTHOR_DOOR, (door, plugin.human_gate.AUTOMATIC_LABELS[door])))
    result = picture(registered(SettingCtx(1)), "one")
    assert is_block(result) and plugin.human_gate.AUTOMATIC_LABELS[door] in result["message"]
    assert not count_file(home).exists()


def test_unreadable_turn_signals_refuse_a_picture(runtime, home, today, monkeypatch):
    monkeypatch.setattr(plugin.human_gate, "_read_doors", boom)
    assert is_block(picture(registered(SettingCtx(1)), "one"))
    assert not count_file(home).exists()


@pytest.mark.parametrize("content", (
    "", "not json", "[]", "{}", '{"day": "2030-01-01"}', '{"day": 1, "calls": []}',
    '{"day": "2030-01-01", "calls": "one"}', '{"day": "2029-01-01", "calls": [1]}',
))
def test_a_malformed_count_blocks_and_is_left_alone(runtime, home, today, content):
    count_file(home).parent.mkdir(parents=True)
    count_file(home).write_text(content)
    assert picture(registered(SettingCtx(5)), "one") == {"action": "block", "message": plugin.UNCHECKED_MESSAGE}
    assert count_file(home).read_text() == content


def test_a_count_that_cannot_be_read_blocks(runtime, home, today):
    count_file(home).mkdir(parents=True)
    assert picture(registered(SettingCtx(5)), "one") == {"action": "block", "message": plugin.UNCHECKED_MESSAGE}


def test_a_count_that_cannot_be_written_blocks(runtime, home, today, monkeypatch):
    monkeypatch.setattr(plugin.daily_count.os, "replace", boom)
    assert picture(registered(SettingCtx(5)), "one") == {"action": "block", "message": plugin.UNCHECKED_MESSAGE}


@pytest.mark.parametrize("value", (0, -1, True, "60", 1.5), ids=("zero", "negative", "bool", "string", "float"))
def test_a_setting_that_cannot_be_used_blocks_pictures_alone(runtime, home, value):
    hook = registered(SettingCtx(value))
    result = picture(hook, "one")
    assert is_block(result) and plugin.DAILY["image_generate"].setting in result["message"]
    assert hook(tool_name="video_generate", args={}) is None
    assert hook(tool_name="terminal", args={}) is None
    runtime.append(("cron", plugin.human_gate.AUTOMATIC_LABELS["cron"]))
    assert plugin.DAILY["image_generate"].setting in picture(hook, "one")["message"]
    assert is_block(hook(tool_name="video_generate", args={}))
    assert not count_file(home).exists()


def test_settings_that_cannot_be_read_block_what_a_number_would_hold(runtime, home):
    hook = registered(FailingCtx())
    for tool, daily in plugin.DAILY.items():
        assert f"setting {daily.setting} could not be read" in hook(tool_name=tool, args={})["message"]
    assert hook(tool_name="terminal", args={}) is None
    assert not count_file(home).exists()


def test_the_number_leaves_the_other_spends_and_uploads_as_they_were(runtime, home, today):
    hook = registered(SettingCtx(1))
    runtime.append(("cron", plugin.human_gate.AUTOMATIC_LABELS["cron"]))
    for tool in ("video_generate", "audio_analyze", "video_analyze"):
        assert is_block(hook(tool_name=tool, args={}))
    assert is_block(hook(tool_name="sfx_generate", args={"action": "start", "engine": FAL}))
    assert not count_file(home).exists()


def test_a_paid_job_stays_refused_in_a_kanban_run_with_every_number_set(runtime, home, today):
    hook = registered(SettingCtx(1, *plugin.DAILY))
    runtime.append(("kanban", plugin.human_gate.AUTOMATIC_LABELS["kanban"]))
    result = hook(tool_name="sfx_generate", args={"action": "start", "engine": FAL})
    assert is_block(result) and plugin.human_gate.AUTOMATIC_LABELS["kanban"] in result["message"]
    assert not home[0].exists()


@pytest.mark.parametrize("tool", sorted(plugin.DAILY))
def test_a_kanban_run_and_a_person_count_into_the_same_day(runtime, home, today, tool):
    daily = plugin.DAILY[tool]
    hook = registered(SettingCtx(2, tool))

    def ask(call_id):
        return hook(tool_name=tool, args={}, session_id="chat", tool_call_id=call_id)

    runtime.append(("kanban", plugin.human_gate.AUTOMATIC_LABELS["kanban"]))
    assert ask("one") is None
    runtime.clear()
    assert ask("two") is None
    assert f"2 of today's 2 {daily.calls}" in ask("three")["message"]
    assert json.loads(count_file(home).with_name(f"{daily.counted_in}.json").read_text())["calls"] == [
        "chat:one", "chat:two"]


@pytest.mark.parametrize("tool", sorted(plugin.DAILY))
def test_each_number_holds_its_own_tool_with_a_count_of_its_own(runtime, home, today, tool):
    daily = plugin.DAILY[tool]
    hook = registered(SettingCtx(1, tool))

    def ask(name, call_id):
        return hook(tool_name=name, args={}, session_id="chat", tool_call_id=call_id)

    runtime.append(("cron", plugin.human_gate.AUTOMATIC_LABELS["cron"]))
    assert ask(tool, "one") is None
    assert f"1 of today's 1 {daily.calls}" in ask(tool, "two")["message"]
    assert [path.name for path in count_file(home).parent.glob("*.json")] == [f"{daily.counted_in}.json"]
    for other in set(SPENDS_AND_UPLOADS) - {tool}:
        assert "because" in ask(other, "three")["message"] and "today's" not in ask(other, "four")["message"]


def test_listens_have_a_number_and_a_count_of_their_own(runtime, home, today):
    hook = registered(SettingCtx(2, "image_generate", "audio_analyze"))
    assert listen(hook, "one") is None and listen(hook, "two") is None and picture(hook, "three") is None
    result = listen(hook, "four")
    assert is_block(result)
    assert "2 of today's 2 listens" in result["message"] and "needs no listen" in result["message"]
    assert json.loads(count_file(home).with_name("listens.json").read_text())["calls"] == ["chat:one", "chat:two"]
    assert counted(home)["calls"] == ["chat:three"]


@pytest.mark.parametrize("door, heard", (
    ("bot_author", True), ("bot_room", True), ("cron", True), ("kanban", True), ("kanban_wake", True),
    ("webhook", False), ("a2a", False)))
def test_the_doors_a_listen_goes_through(runtime, home, today, monkeypatch, door, heard):
    runtime.append((door, plugin.human_gate.AUTOMATIC_LABELS.get(door, "a reason")))
    monkeypatch.setattr(sys.modules["tools"].approval, "_presence", lambda: (None, False, False, False))
    result = listen(registered(SettingCtx(1, "audio_analyze")), "one")
    if heard:
        assert result is None
    else:
        assert is_block(result) and "nothing was sent" in result["message"]


def test_a_number_of_listens_that_cannot_be_used_blocks_listens_alone(runtime, home, today):
    hook = registered(SettingCtx("many", "audio_analyze"))
    assert "listens_per_day" in listen(hook, "one")["message"]
    assert picture(hook, "one") is None and not count_file(home).exists()


def test_each_home_counts_apart(runtime, home, today, tmp_path):
    hook = registered(SettingCtx(1))
    assert picture(hook, "one") is None and is_block(picture(hook, "two"))
    home[0] = tmp_path / "another"
    assert picture(hook, "two") is None
    assert counted(home)["calls"] == ["chat:two"]


def test_calls_at_once_do_not_pass_the_number(runtime, home, today):
    hook = registered(SettingCtx(7))
    start = threading.Barrier(20)

    def ask(number):
        start.wait()
        return picture(hook, f"call-{number}")

    with ThreadPoolExecutor(max_workers=20) as pool:
        results = list(pool.map(ask, range(20)))
    assert results.count(None) == 7 and all(is_block(result) for result in results if result is not None)
    assert len(counted(home)["calls"]) == 7


def test_without_the_setting_nothing_is_counted(runtime, home, today):
    hook = registered(SettingCtx(None))
    assert hook is plugin.gate
    assert picture(hook, "one") is None
    runtime.append(("cron", plugin.human_gate.AUTOMATIC_LABELS["cron"]))
    assert is_block(picture(hook, "two"))
    assert not home[0].exists()
