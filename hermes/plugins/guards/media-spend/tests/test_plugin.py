import importlib.util
import json
from pathlib import Path
import sys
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


@pytest.mark.parametrize("door", ("bot_room", "kanban", "cron", "webhook", "msgraph_webhook", "api_server", "a2a"))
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


@pytest.mark.parametrize(("profile", "named"), (("image-creator", "the image-creator agent"), (None, "this agent"), ("", "this agent")))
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
