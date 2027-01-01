"""The youtube-access plugin: per-profile schemas, the gate, inbound A2A and the skills it registers."""

import importlib.util
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


plugin = _load("youtube_access_plugin_test", ROOT / "__init__.py")
ya = plugin.ya
VID = "dQw4w9WgXcQ"
OWNER = "marketer"   # the profile the contexts name as ``settings.owner``
DOWNLOADERS = (OWNER, "creator")
TRANSCRIPT_READERS = ("searcher", "researcher")
EVERY_PROFILE = (*DOWNLOADERS, *TRANSCRIPT_READERS)
ACTIONS_OF = {**{p: ya.ACTIONS for p in DOWNLOADERS}, **{p: ya.TRANSCRIPT_ACTIONS for p in TRANSCRIPT_READERS}}


@pytest.fixture(autouse=True)
def isolated(monkeypatch, tmp_path):
    monkeypatch.setattr(ya, "STORE", tmp_path / "store")
    monkeypatch.setattr(ya, "VENV_PYTHON", tmp_path / "python")
    monkeypatch.setattr(plugin.human_gate, "inbound_peer", lambda: False)
    home = tmp_path / "home"
    home.mkdir()
    monkeypatch.setattr(plugin, "_home", lambda: home)
    return home


class Ctx:
    def __init__(self, profile, **settings):
        self.profile_name = profile
        self.settings = settings
        self.tools = {}
        self.hooks = []
        self.skills = {}

    def get_config(self, key, default=None):
        return self.settings.get(key, default)

    def register_skill(self, name, path, description="", frontmatter=None):
        assert path.is_file() and frontmatter["name"] == name and description
        self.skills[name] = path

    def register_tool(self, **kwargs):
        self.tools[kwargs["name"]] = kwargs

    def register_hook(self, name, callback):
        self.hooks.append((name, callback))


def registered(profile, owner=OWNER):
    ctx = Ctx(profile, owner=owner)
    plugin.register(ctx)
    return ctx


def test_the_progress_line_shows_the_action_only(monkeypatch):
    display = pytest.importorskip("agent.display")
    monkeypatch.setattr(display, "_PREVIEW_BUILDERS", {})
    registered("searcher")
    registered("researcher")
    registered(OWNER)
    line = lambda **args: display.build_tool_preview("youtube", args, max_len=0)
    assert line(action="transcript", video="a private video", query="someone's name") == "transcript"
    assert line(action="status", video="a private video") == "status"
    assert line(action="anything else", video="a private video") is None


@pytest.mark.parametrize("profile", ["writer", "assistant", "engineer"])
def test_a_profile_without_the_tool_registers_nothing(profile):
    ctx = registered(profile)
    assert ctx.tools == {} and ctx.hooks == [] and ctx.skills == {}


@pytest.mark.parametrize("profile", DOWNLOADERS)
def test_downloading_profiles_get_the_whole_tool(profile):
    ctx = registered(profile)
    tool = ctx.tools["youtube"]
    params = tool["schema"]["parameters"]
    assert tool["toolset"] == "youtube_access" and tool["emoji"]
    assert [name for name, _ in ctx.hooks] == ["pre_tool_call"]
    assert params["additionalProperties"] is False and params["required"] == ["action"]
    assert params["properties"]["action"]["enum"] == ["status", "transcript", "download"]
    assert set(params["properties"]) == {"action", "video", "languages", "timestamps", "kind", "max_height"}
    assert "download (" in tool["description"] and tool["description"] == tool["schema"]["description"]
    assert 'youtube-access:read"' in tool["description"] and "google_youtube_" in tool["description"]


@pytest.mark.parametrize("profile", TRANSCRIPT_READERS)
def test_a_transcript_reader_gets_transcripts_only(profile):
    ctx = registered(profile)
    tool = ctx.tools["youtube"]
    params = tool["schema"]["parameters"]["properties"]
    assert tool["toolset"] == "youtube_access" and [name for name, _ in ctx.hooks] == ["pre_tool_call"]
    assert params["action"]["enum"] == ["status", "transcript"]
    assert set(params) == {"action", "video", "languages", "timestamps"}
    assert "download" not in tool["description"] and "mp4" not in tool["description"]
    assert 'youtube-access:read"' in tool["description"]


@pytest.mark.parametrize("action", ["download", "search", "videos", "my_videos", "analytics", "update", "upload"])
@pytest.mark.parametrize("profile", TRANSCRIPT_READERS)
def test_a_transcript_reader_cannot_reach_downloads_or_the_api_actions(profile, action):
    ctx = registered(profile)
    args = {"action": action, "video": VID}
    decision = ctx.hooks[0][1](tool_name="youtube", args=args)
    assert decision["action"] == "block" and "action must be one of status, transcript" in decision["message"]
    out = json.loads(ctx.tools["youtube"]["handler"](args))
    assert out["ok"] is False and out["error"] == "action must be one of status, transcript"


@pytest.mark.parametrize("profile", DOWNLOADERS)
def test_api_actions_are_gone_for_every_profile(profile):
    for action in ("search", "comments", "analytics", "update", "reply", "upload", "channel_update", "my_channel"):
        assert plugin.gate(ya.ACTIONS, tool_name="youtube", args={"action": action})["action"] == "block"
        out = json.loads(registered(profile).tools["youtube"]["handler"]({"action": action, "video": VID}))
        assert out["ok"] is False and "action must be one of status, transcript, download" in out["error"]


@pytest.mark.parametrize("profile", EVERY_PROFILE)
def test_the_gate_passes_its_own_actions_without_a_card(profile):
    gate = registered(profile).hooks[0][1]
    for action in ACTIONS_OF[profile]:
        assert gate(tool_name="youtube", args={"action": action, "video": VID}) is None
    assert gate(tool_name="youtube", args=None)["action"] == "block"


def test_the_handler_runs_status():
    for profile in EVERY_PROFILE:
        out = json.loads(registered(profile).tools["youtube"]["handler"]({"action": "status"}))
        assert out["ok"] is True and out["actions"] == list(ACTIONS_OF[profile])
    assert json.loads(registered(OWNER).tools["youtube"]["handler"](None))["ok"] is False


@pytest.mark.parametrize("profile", EVERY_PROFILE)
def test_an_inbound_peer_gets_nothing(monkeypatch, tmp_path, profile):
    monkeypatch.setattr(plugin.human_gate, "inbound_peer", lambda: True)
    home = tmp_path / profile
    home.mkdir()
    monkeypatch.setattr(plugin, "_home", lambda: home)
    ctx = registered(profile)
    handler, gate = ctx.tools["youtube"]["handler"], ctx.hooks[0][1]
    refusal = "youtube is not available to inbound A2A requests"
    for args in ({"action": "status"}, {"action": "transcript", "video": VID}):
        assert gate(tool_name="youtube", args=args) == {"action": "block", "message": refusal}
        assert json.loads(handler(args)) == {"ok": False, "error": refusal}


def test_gate_blocks_ways_around():
    for profile in EVERY_PROFILE:
        gate = registered(profile).hooks[0][1]
        decision = gate(tool_name="terminal", args={"command": "yt-dlp -x https://youtu.be/x"})
        assert decision == {"action": "block", "message": ya.BYPASS_MESSAGE}
        assert gate(tool_name="read_file", args={"path": "~/.youtube-access/state.json"}) == decision
        assert gate(tool_name="terminal", args={"command": "ls"}) is None


def test_oversized_results_are_refused(monkeypatch):
    monkeypatch.setattr(ya, "execute", lambda args, home=None, actions=None: {"ok": True, "x": "y" * plugin.LIMIT})
    out = json.loads(registered(OWNER).tools["youtube"]["handler"]({"action": "status"}))
    assert out["ok"] is False and "too long" in out["error"]


def test_skills_reach_only_the_profiles_that_can_use_them():
    for profile in (*EVERY_PROFILE, "writer", "assistant"):
        names = {"read"} if profile in EVERY_PROFILE else set()
        ctx = registered(profile)
        assert set(ctx.skills) == names
        plugin.register_skills(ctx, profile)
        assert set(ctx.skills) == names
    assert not (ROOT / "skills" / "manage").exists()


def test_the_read_skill_is_for_transcripts_and_downloads_only():
    for profile in EVERY_PROFILE:
        ctx = registered(profile)
        body = ctx.skills["read"].read_text().lower()
        assert not any(word in body for word in ("youtube-access:manage", "approval", "studio", "channel_update",
                                                 "yaccess", "youtube_oauth"))
        assert "google_youtube_read" in body and "youtube-access.sh install" in body
        assert 'youtube-access:read"' in ctx.tools["youtube"]["description"]


# --- settings.owner: the owner is who the settings name -------------------------------------------

def test_the_owner_gets_the_whole_tool_even_without_a_row():
    ctx = registered("writer", owner="writer")
    tool = ctx.tools["youtube"]
    assert tool["schema"]["parameters"]["properties"]["action"]["enum"] == ["status", "transcript", "download"]
    assert "download (" in tool["description"] and [name for name, _ in ctx.hooks] == ["pre_tool_call"]
    assert set(ctx.skills) == {"read"}
    handler, gate = tool["handler"], ctx.hooks[0][1]
    assert gate(tool_name="youtube", args={"action": "download", "video": VID}) is None
    assert json.loads(handler({"action": "status"}))["actions"] == ["status", "transcript", "download"]
    assert gate(tool_name="youtube", args={"action": "search"})["action"] == "block"


@pytest.mark.parametrize("profile", TRANSCRIPT_READERS)
def test_an_owner_who_could_only_read_transcripts_gets_every_action(profile):
    ctx = registered(profile, owner=profile)
    assert ctx.tools["youtube"]["schema"]["parameters"]["properties"]["action"]["enum"] == \
        ["status", "transcript", "download"]
    assert set(ctx.skills) == {"read"}


@pytest.mark.parametrize("value", [None, "", "Not An Id", 7, ["marketer"]])
def test_without_a_usable_owner_only_the_readers_have_the_tool(value):
    for profile in (OWNER, "writer"):
        ctx = registered(profile, owner=value)
        assert ctx.tools == {} and ctx.skills == {}
    for profile in ("creator", *TRANSCRIPT_READERS):
        ctx = registered(profile, owner=value)
        assert ctx.tools["youtube"]["schema"]["parameters"]["properties"]["action"]["enum"] == list(ACTIONS_OF[profile])
        assert set(ctx.skills) == {"read"}


def test_profiles_with_different_owners_keep_their_own_policy():
    """One gateway process registers the module for every profile: nothing one registration decides
    reaches another, and the module's own table never changes."""
    before = dict(plugin.READERS)
    writer = registered("writer", owner="writer")
    readers = [registered(profile) for profile in TRANSCRIPT_READERS]
    marketer = registered(OWNER)
    assert set(writer.skills) == {"read"} and set(marketer.skills) == {"read"}
    for reader in readers:
        assert reader.tools["youtube"]["schema"]["parameters"]["properties"]["action"]["enum"] == \
            ["status", "transcript"]
        assert reader.hooks[0][1](tool_name="youtube", args={"action": "download", "video": VID})["action"] == "block"
    assert registered("writer").tools == {} and plugin.READERS == before
