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


@pytest.fixture(autouse=True)
def isolated(monkeypatch, tmp_path):
    monkeypatch.setattr(ya, "STORE", tmp_path / "store")
    monkeypatch.setattr(ya, "VENV_PYTHON", tmp_path / "python")
    monkeypatch.setattr(plugin, "_inbound_peer", lambda: False)
    home = tmp_path / "assistant"
    home.mkdir()
    monkeypatch.setattr(plugin, "_home", lambda: home)
    return home


class Ctx:
    def __init__(self, profile):
        self.profile_name = profile
        self.tools = {}
        self.hooks = []
        self.skills = {}

    def register_skill(self, name, path, description="", frontmatter=None):
        assert path.is_file() and frontmatter["name"] == name and description
        self.skills[name] = path

    def register_tool(self, **kwargs):
        self.tools[kwargs["name"]] = kwargs

    def register_hook(self, name, callback):
        self.hooks.append((name, callback))


def registered(profile):
    ctx = Ctx(profile)
    plugin.register(ctx)
    return ctx


def test_the_progress_line_shows_the_action_only(monkeypatch):
    display = pytest.importorskip("agent.display")
    monkeypatch.setattr(display, "_PREVIEW_BUILDERS", {})
    registered("searcher")
    registered("marketer")
    line = lambda **args: display.build_tool_preview("youtube", args, max_len=0)
    assert line(action="transcript", video="a private video", query="someone's name") == "transcript"
    assert line(action="status", video="a private video") == "status"
    assert line(action="anything else", video="a private video") is None


def test_a_profile_without_the_tool_registers_nothing():
    ctx = registered("creator")
    assert ctx.tools == {} and ctx.hooks == [] and ctx.skills == {}


@pytest.mark.parametrize("profile", ["assistant", "marketer"])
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


def test_searcher_gets_transcripts_only():
    ctx = registered("searcher")
    tool = ctx.tools["youtube"]
    params = tool["schema"]["parameters"]["properties"]
    assert tool["toolset"] == "youtube_access" and [name for name, _ in ctx.hooks] == ["pre_tool_call"]
    assert params["action"]["enum"] == ["status", "transcript"]
    assert set(params) == {"action", "video", "languages", "timestamps"}
    assert "download" not in tool["description"] and "mp4" not in tool["description"]
    assert 'youtube-access:read"' in tool["description"]


@pytest.mark.parametrize("action", ["download", "search", "videos", "my_videos", "analytics", "update", "upload"])
def test_searcher_cannot_reach_downloads_or_the_api_actions(action):
    args = {"action": action, "video": VID}
    decision = plugin.gate("searcher", tool_name="youtube", args=args)
    assert decision["action"] == "block" and "action must be one of status, transcript" in decision["message"]
    out = json.loads(plugin.handle("searcher", args))
    assert out["ok"] is False and out["error"] == "action must be one of status, transcript"


@pytest.mark.parametrize("profile", ["assistant", "marketer"])
def test_api_actions_are_gone_for_every_profile(profile):
    for action in ("search", "comments", "analytics", "update", "reply", "upload", "channel_update", "my_channel"):
        assert plugin.gate(profile, tool_name="youtube", args={"action": action})["action"] == "block"
        out = json.loads(plugin.handle(profile, {"action": action, "video": VID}))
        assert out["ok"] is False and "action must be one of status, transcript, download" in out["error"]


@pytest.mark.parametrize("profile", ["assistant", "marketer", "searcher"])
def test_the_gate_passes_its_own_actions_without_a_card(profile):
    for action in ya.actions_for(profile):
        assert plugin.gate(profile, tool_name="youtube", args={"action": action, "video": VID}) is None
    assert plugin.gate(profile, tool_name="youtube", args=None)["action"] == "block"


def test_the_handler_runs_status():
    for profile in ("assistant", "marketer", "searcher"):
        out = json.loads(plugin.handle(profile, {"action": "status"}))
        assert out["ok"] is True and out["actions"] == list(ya.actions_for(profile))
    assert json.loads(plugin.handle("assistant", None))["ok"] is False


def test_inbound_a2a_serves_only_marketer_in_its_own_home(monkeypatch, tmp_path):
    monkeypatch.setattr(plugin, "_inbound_peer", lambda: True)
    for profile in ("assistant", "searcher"):
        home = tmp_path / profile
        home.mkdir(exist_ok=True)
        monkeypatch.setattr(plugin, "_home", lambda home=home: home)
        blocked = plugin.gate(profile, tool_name="youtube", args={"action": "status"})
        assert blocked["action"] == "block" and "A2A" in blocked["message"]
        out = json.loads(plugin.handle(profile, {"action": "status"}))
        assert out["ok"] is False and "A2A" in out["error"]
    # Marketer serves a peer only when the turn is bound to its own home.
    assert plugin.gate("marketer", tool_name="youtube", args={"action": "status"})["action"] == "block"
    monkeypatch.setattr(plugin, "_home", lambda: None)
    assert plugin.gate("marketer", tool_name="youtube", args={"action": "status"})["action"] == "block"
    marketer_home = tmp_path / "marketer"
    marketer_home.mkdir()
    monkeypatch.setattr(plugin, "_home", lambda: marketer_home)
    assert plugin.gate("marketer", tool_name="youtube", args={"action": "status"}) is None
    assert json.loads(plugin.handle("marketer", {"action": "status"}))["ok"] is True
    assert plugin.gate("marketer", tool_name="youtube", args={"action": "transcript", "video": VID}) is None


def test_gate_blocks_ways_around():
    for profile in ("assistant", "marketer", "searcher"):
        decision = plugin.gate(profile, tool_name="terminal", args={"command": "yt-dlp -x https://youtu.be/x"})
        assert decision == {"action": "block", "message": ya.BYPASS_MESSAGE}
        assert plugin.gate(profile, tool_name="read_file", args={"path": "~/.youtube-access/state.json"}) == decision
        assert plugin.gate(profile, tool_name="terminal", args={"command": "ls"}) is None


def test_oversized_results_are_refused(monkeypatch):
    monkeypatch.setattr(ya, "execute", lambda args, home=None, profile=None: {"ok": True, "x": "y" * plugin.LIMIT})
    out = json.loads(plugin.handle("assistant", {"action": "status"}))
    assert out["ok"] is False and "too long" in out["error"]


def test_skills_reach_only_the_profiles_that_can_use_them():
    expected = {"assistant": {"read", "configure-studio"}, "marketer": {"read"},
                "searcher": {"read"}, "creator": set()}
    for profile, names in expected.items():
        ctx = Ctx(profile)
        plugin.register(ctx)
        assert set(ctx.skills) == names
        plugin.register_skills(ctx, profile)
        assert set(ctx.skills) == names
    assert not (ROOT / "skills" / "manage").exists()


def test_the_read_skill_is_for_transcripts_and_downloads_only():
    for profile in ("marketer", "searcher"):
        ctx = registered(profile)
        body = ctx.skills["read"].read_text().lower()
        assert not any(word in body for word in ("youtube-access:manage", "approval", "studio", "channel_update",
                                                 "yaccess", "youtube_oauth"))
        assert "google_youtube_read" in body and "youtube-access.sh install" in body
        assert 'youtube-access:read"' in ctx.tools["youtube"]["description"]


def test_the_studio_skill_points_at_the_google_tools():
    body = registered("assistant").skills["configure-studio"].read_text()
    for name in ("google_youtube_channel_edit", "google_youtube_video_edit", "google_youtube_watermark_set",
                 "google_youtube_playlist_*"):
        assert name in body
