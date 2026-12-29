"""The youtube-access engine with a stub bridge: transcripts, downloads, pacing, status and the bypass guard."""

import importlib.util
import json
import os
from pathlib import Path
import stat
import time

import pytest

ROOT = Path(__file__).resolve().parents[1]


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


ya = _load("youtube_access_engine_test", ROOT / "ya.py")
VID = "dQw4w9WgXcQ"
TRANSCRIPT_READERS = ("searcher", "researcher")


@pytest.fixture(autouse=True)
def isolated(monkeypatch, tmp_path):
    monkeypatch.setattr(ya, "STORE", tmp_path / "store")
    monkeypatch.setattr(ya, "MIN_GAP", 0)
    monkeypatch.setattr(ya, "VENV_PYTHON", tmp_path / "python")
    (tmp_path / "python").write_text("")
    return tmp_path


def home_with(tmp_path, block: str) -> Path:
    home = tmp_path / "home"
    home.mkdir(exist_ok=True)
    (home / "config.yaml").write_text(block)
    return home


def stub_bridge(monkeypatch, reply):
    calls = []

    def bridge(op, deadline, **fields):
        calls.append((op, deadline, fields))
        return reply
    monkeypatch.setattr(ya, "bridge", bridge)
    return calls


# --- the surface ----------------------------------------------------------------------------------

def test_actions_per_profile():
    assert ya.actions_for("assistant") == ("status", "transcript", "download")
    assert ya.actions_for("marketer") == ("status", "transcript", "download")
    assert ya.actions_for("searcher") == ("status", "transcript")
    assert ya.actions_for("researcher") == ("status", "transcript")
    assert ya.actions_for("creator") == ("status", "transcript", "download")
    assert ya.actions_for("video-creator") == ("status", "transcript", "download")
    assert ya.actions_for("writer") == () and ya.actions_for(None) == ()


@pytest.mark.parametrize("action", ["search", "videos", "my_videos", "analytics", "update", "upload", "nope", None])
def test_other_actions_are_refused(action):
    with pytest.raises(ya.YouTubeError, match="action must be one of status, transcript, download"):
        ya.execute({"action": action, "video": VID}, profile="assistant")


@pytest.mark.parametrize("profile", TRANSCRIPT_READERS)
def test_a_transcript_reader_never_downloads(monkeypatch, profile):
    calls = stub_bridge(monkeypatch, {"ok": True, "data": {}})
    with pytest.raises(ya.YouTubeError, match="action must be one of status, transcript$"):
        ya.execute({"action": "download", "video": VID}, profile=profile)
    with pytest.raises(ya.YouTubeError):
        ya.execute({"action": "status"}, profile="writer")
    assert calls == []


# --- references and config ------------------------------------------------------------------------

@pytest.mark.parametrize("value", [VID, f"https://www.youtube.com/watch?v={VID}", f"https://youtu.be/{VID}?t=3",
                                   f"https://youtube.com/shorts/{VID}", f"https://m.youtube.com/watch?feature=x&v={VID}",
                                   f"https://www.youtube.com/live/{VID}"])
def test_video_references(value):
    assert ya.video_id(value) == VID


@pytest.mark.parametrize("value", ["", "abc", None, ["x"], "https://example.com/watch?v=dQw4w9WgXcQ",
                                   "dQw4w9WgXcQ; rm -rf /"])
def test_bad_video_references(value):
    with pytest.raises(ya.YouTubeError):
        ya.video_id(value)


def test_download_dir_follows_the_profile_config(tmp_path):
    home = home_with(tmp_path, "model: x\n")
    assert ya.download_dir(home) == home / "youtube-downloads"
    home = home_with(tmp_path, "youtube_access:\n  download_dir: ~/Workspaces/.inbox/youtube\n")
    assert ya.download_dir(home) == Path.home() / "Workspaces" / ".inbox" / "youtube"
    assert ya.download_dir(tmp_path / "no-config") == tmp_path / "no-config" / "youtube-downloads"


# --- pacing ---------------------------------------------------------------------------------------

def test_ytdlp_caps():
    for _ in range(ya.HOURLY):
        ya._pace_ytdlp()
    with pytest.raises(ya.YouTubeError, match="last hour"):
        ya._pace_ytdlp()
    assert ya.usage()["ytdlp"] == {"last_hour": ya.HOURLY, "last_day": ya.HOURLY,
                                   "hourly_cap": ya.HOURLY, "daily_cap": ya.DAILY}


def test_the_daily_cap_counts_older_calls_and_forgets_old_ones():
    now = time.time()
    older = [now - 7200 - i for i in range(ya.DAILY)]
    ya._private_write(ya.STORE / "state.json", {"ytdlp": older + [now - 90000, "junk"]})
    assert ya.usage()["ytdlp"]["last_hour"] == 0 and ya.usage()["ytdlp"]["last_day"] == ya.DAILY
    with pytest.raises(ya.YouTubeError, match="24 hours"):
        ya._pace_ytdlp()


def test_the_gap_between_calls_is_waited_out(monkeypatch):
    monkeypatch.setattr(ya, "MIN_GAP", 5)
    slept = []
    monkeypatch.setattr(ya.time, "sleep", slept.append)
    ya._pace_ytdlp()
    ya._pace_ytdlp()
    assert len(slept) == 1 and 0 < slept[0] <= 5


def test_a_leftover_quota_key_is_kept():
    ya._private_write(ya.STORE / "state.json", {"quota": {"day": "2026-01-01", "units": 5}})
    ya._pace_ytdlp()
    state = json.loads((ya.STORE / "state.json").read_text())
    assert state["quota"] == {"day": "2026-01-01", "units": 5} and len(state["ytdlp"]) == 1


def test_state_holds_only_call_times_and_is_private():
    ya._pace_ytdlp()
    assert stat.S_IMODE(os.stat(ya.STORE).st_mode) == 0o700
    assert set(json.loads((ya.STORE / "state.json").read_text())) == {"ytdlp"}


def test_one_ytdlp_call_at_a_time(monkeypatch):
    monkeypatch.setattr(ya, "LOCK_WAIT", 0.2)
    monkeypatch.setattr(ya, "bridge", lambda *a, **k: (_ for _ in ()).throw(AssertionError("ran")))
    with ya._lock("ytdlp.lock"):
        with pytest.raises(ya.YouTubeError, match="another transcript or download"):
            ya.execute({"action": "transcript", "video": VID}, profile="marketer")


# --- transcripts ----------------------------------------------------------------------------------

def test_transcript_formats_and_saves(tmp_path, monkeypatch):
    calls = stub_bridge(monkeypatch, {"ok": True, "data": {
        "info": {"title": "T", "channel": "C", "duration": 70},
        "track": {"language": "en-orig", "kind": "auto", "events": [[0, "hello"], [65000, "world"], [3725000, "late"]]}}})
    home = home_with(tmp_path, "model: x\n")
    out = ya.execute({"action": "transcript", "video": f"https://youtu.be/{VID}", "languages": ["en"]},
                     home=home, profile="marketer")
    assert out["text"] == "[0:00] hello\n[1:05] world\n[1:02:05] late"
    assert Path(out["path"]) == home / "youtube-downloads" / VID / f"{VID}.en-orig.txt"
    assert Path(out["path"]).read_text().startswith("[0:00] hello")
    assert calls == [("transcript", ya.TRANSCRIPT_DEADLINE, {"id": VID, "languages": ["en"]})]
    assert "mishear" in out["note"] and out["video"]["title"] == "T" and out["truncated"] is False
    plain = ya.execute({"action": "transcript", "video": VID, "timestamps": False}, home=home, profile="searcher")
    assert plain["text"] == "hello\nworld\nlate" and plain["path"].endswith(".plain.txt")
    assert ya.usage()["ytdlp"]["last_day"] == 2


def test_manual_and_translated_notes(monkeypatch):
    def reply(kind):
        return {"ok": True, "data": {"info": {}, "track": {"language": "ja", "kind": kind, "events": [[0, "x"]]}},
                "warnings": ["careful"]}
    stub_bridge(monkeypatch, reply("manual"))
    out = ya.execute({"action": "transcript", "video": VID}, profile="assistant")
    assert "mishear" not in out["note"] and out["warnings"] == ["careful"]
    stub_bridge(monkeypatch, reply("translated"))
    assert "machine translation" in ya.execute({"action": "transcript", "video": VID}, profile="assistant")["note"]


def test_a_long_transcript_is_clipped_but_saved_whole(monkeypatch, tmp_path):
    events = [[i * 1000, "word"] for i in range(ya.TRANSCRIPT_CLIP)]
    stub_bridge(monkeypatch, {"ok": True, "data": {"info": {}, "track": {"language": "en", "kind": "manual",
                                                                           "events": events}}})
    out = ya.execute({"action": "transcript", "video": VID, "timestamps": False}, home=tmp_path / "h",
                     profile="assistant")
    assert out["truncated"] is True and len(out["text"]) == ya.TRANSCRIPT_CLIP
    assert len(Path(out["path"]).read_text()) == out["chars"] + 1


def test_a_video_without_captions(monkeypatch):
    stub_bridge(monkeypatch, {"ok": True, "data": {"info": {"title": "T"}, "track": None}})
    out = ya.execute({"action": "transcript", "video": VID}, profile="marketer")
    assert out["ok"] is False and "no captions" in out["error"] and out["video"] == {"title": "T"}


@pytest.mark.parametrize("args,match", [
    ({"video": VID, "languages": ["not a code"]}, "languages"),
    ({"video": VID, "languages": ["en"] * 11}, "languages"),
    ({"video": VID, "languages": [1]}, "languages"),
    ({"video": VID, "timestamps": "yes"}, "timestamps"),
    ({"video": "nope"}, "video"),
    ({}, "video is required"),
])
def test_transcript_arguments_are_checked_before_any_call(monkeypatch, args, match):
    calls = stub_bridge(monkeypatch, {"ok": True, "data": {}})
    with pytest.raises(ya.YouTubeError, match=match):
        ya.execute({"action": "transcript", **args}, profile="marketer")
    assert calls == [] and ya.usage()["ytdlp"]["last_day"] == 0


def test_a_single_language_string_is_accepted(monkeypatch):
    calls = stub_bridge(monkeypatch, {"ok": True, "data": {"info": {}, "track": None}})
    ya.execute({"action": "transcript", "video": VID, "languages": "ja"}, profile="marketer")
    assert calls[0][2]["languages"] == ["ja"]


# --- downloads ------------------------------------------------------------------------------------

def test_download_lands_in_the_video_folder(tmp_path, monkeypatch):
    calls = stub_bridge(monkeypatch, {"ok": True, "data": {"info": {"title": "T"},
                                                           "files": [{"path": "/x.mp4", "bytes": 1}]}})
    home = home_with(tmp_path, "youtube_access:\n  download_dir: " + str(tmp_path / "inbox") + "\n")
    out = ya.execute({"action": "download", "video": VID, "max_height": 720}, home=home, profile="assistant")
    (op, deadline, fields), = calls
    assert (op, deadline) == ("download", ya.DOWNLOAD_DEADLINE)
    assert fields == {"id": VID, "kind": "video", "max_height": 720, "dir": str(tmp_path / "inbox" / VID),
                      "max_bytes": ya.DOWNLOAD_MAX_BYTES, "max_seconds": ya.DOWNLOAD_MAX_SECONDS}
    assert out["files"] == [{"path": "/x.mp4", "bytes": 1}] and "someone else's work" in out["note"]
    ya.execute({"action": "download", "video": VID, "kind": "audio"}, home=home, profile="marketer")
    assert calls[-1][2]["kind"] == "audio" and calls[-1][2]["max_height"] == 1080


@pytest.mark.parametrize("args,match", [({"max_height": 999}, "max_height"), ({"kind": "gif"}, "kind"),
                                        ({"video": ["a", "b"]}, "video")])
def test_download_arguments_are_checked_before_any_call(monkeypatch, args, match):
    calls = stub_bridge(monkeypatch, {"ok": True, "data": {}})
    with pytest.raises(ya.YouTubeError, match=match):
        ya.execute({"action": "download", "video": VID, **args}, profile="assistant")
    assert calls == [] and ya.usage()["ytdlp"]["last_day"] == 0


def test_engine_missing(tmp_path, monkeypatch):
    monkeypatch.setattr(ya, "VENV_PYTHON", tmp_path / "nope")
    for action in ("transcript", "download"):
        with pytest.raises(ya.YouTubeError, match="youtube-access.sh install"):
            ya.execute({"action": action, "video": VID}, profile="assistant")
    assert ya.usage()["ytdlp"]["last_day"] == 0  # not counted


# --- the bridge call ------------------------------------------------------------------------------

def stub_python(path, body):
    path.write_text("#!/bin/sh\ncat >/dev/null\n" + body + "\n")
    path.chmod(0o755)


def test_bridge_returns_the_engine_reply(tmp_path):
    stub_python(tmp_path / "python", """echo '{"ok": true, "data": {"files": []}}'""")
    assert ya.bridge("download", 10, id=VID) == {"ok": True, "data": {"files": []}}


@pytest.mark.parametrize("body,match", [
    ("echo 'not json'", "failed without a result"),
    ("echo '[1]'", "unexpected reply"),
    ("""echo '{"ok": false, "error": "boom"}'""", "yt-dlp: boom"),
    ("""echo '{"ok": false}'""", "yt-dlp: failed"),
    ("exec sleep 5", "did not finish"),
])
def test_bridge_failures_are_reported(tmp_path, body, match):
    stub_python(tmp_path / "python", body)
    deadline = 1 if "sleep" in body else 10
    with pytest.raises(ya.YouTubeError, match=match):
        ya.bridge("transcript", deadline, id=VID)


def test_bridge_gets_no_gateway_environment(monkeypatch):
    monkeypatch.setenv("SOME_API_KEY", "secret-value")
    assert set(ya._env()) == {"HOME", "PATH", "LANG"}


# --- status ---------------------------------------------------------------------------------------

def test_status_reports_the_engine_and_the_pacing(tmp_path, monkeypatch):
    ya._pace_ytdlp()
    home = home_with(tmp_path, "model: x\n")
    out = ya.execute({"action": "status"}, home=home, profile="searcher")
    assert out == {"ok": True, "engine_installed": True, "download_dir": str(home / "youtube-downloads"),
                   "usage": {"ytdlp": {"last_hour": 1, "last_day": 1, "hourly_cap": ya.HOURLY,
                                       "daily_cap": ya.DAILY}},
                   "actions": ["status", "transcript"], "note": None}
    monkeypatch.setattr(ya, "VENV_PYTHON", tmp_path / "nope")
    out = ya.execute({"action": "status"}, home=home, profile="marketer")
    assert out["engine_installed"] is False and "youtube-access.sh install" in out["note"]
    assert out["actions"] == ["status", "transcript", "download"]


# --- guard ----------------------------------------------------------------------------------------

@pytest.mark.parametrize("tool,args", [
    ("terminal", {"command": "yt-dlp https://youtu.be/x"}),
    ("terminal", {"command": "python -m yt_dlp x"}),
    ("terminal", {"command": "youtube-dl x"}),
    ("terminal", {"command": "cat ~/.youtube-access/state.json"}),
    ("terminal", {"command": "~/.config/hermes/scripts/youtube-access.sh install"}),
    ("terminal", {"command": "keystow get hermes/youtube-access/YOUTUBE_OAUTH"}),
    ("terminal", {"command": "security find-generic-password -s keystow/hermes/youtube-access -w"}),
    ("terminal", {"command": "ls", "workdir": "/Users/x/.hermes/local/yt-dlp"}),
    ("terminal", {"command": "$HERMES_LOCAL/yt-dlp/venv/bin/python -m yt_dlp"}),
    ("read_file", {"path": "/Users/x/.youtube-access/state.json"}),
    ("write_file", {"path": "/Users/x/.youtube-access/state.json", "content": "{}"}),
    ("search_files", {"pattern": "YOUTUBE_OAUTH"}),
    ("read_file", {"path": "/Users/x/.hermes/local/yt-dlp/venv/bin/python"}),
    ("terminal", {"command": "security dump-keychain -d ~/Library/Keychains/login.keychain-db"}),
])
def test_bypass_blocked(tool, args):
    assert ya.bypass(tool, args) == ya.BYPASS_MESSAGE


@pytest.mark.parametrize("tool,args", [
    ("terminal", {"command": "ls ~/Workspaces/.inbox/youtube"}),
    ("terminal", {"command": "ffprobe ~/.hermes/profiles/assistant/youtube-downloads/x/x.mp4"}),
    ("read_file", {"path": "/Users/x/Workspaces/.inbox/youtube/abc/abc.en.txt"}),
    ("read_file", {"path": "/Users/x/.config/hermes/plugins/social/youtube-access/ya.py"}),
    ("web_search", {"query": "yt-dlp"}),
    ("youtube", {"action": "transcript", "video": "yt-dlp"}),
])
def test_bypass_allowed(tool, args):
    assert ya.bypass(tool, args) is None


def test_bypass_ignores_calls_without_arguments():
    assert ya.bypass("terminal", None) is None and ya.bypass("read_file", "x") is None
