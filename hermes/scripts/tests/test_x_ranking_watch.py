from datetime import datetime
import importlib.util
import json
import os
from pathlib import Path

import pytest

SCRIPTS = Path(__file__).resolve().parents[1]
HERMES_ROOT = Path(__file__).resolve().parents[2]


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


rw = _load("x_ranking_watch", SCRIPTS / "x-ranking-watch.py")


def test_parse_params():
    text = """
    param!(FavoriteWeight, f64, "favorite_weight", 0.66);
    param!(
        AllowedTags,
        Vec<String>,
        "allowed_tags",
        vec![
            "alpha".to_string(),
            "beta".to_string()
        ]
    );
    param!(
        SpacesTest,
        i32,
        "spaces",
        1  +
        2
    );
    """
    params = rw.parse_params(text)
    assert params["FavoriteWeight"] == "0.66"
    assert params["AllowedTags"] == 'vec![ "alpha".to_string(), "beta".to_string() ]'
    assert params["SpacesTest"] == "1 + 2"


def test_watched():
    sample = {
        "FavoriteWeight": "0.66",
        "HeavyRankerWeightBoost": "1.5",
        "ColdStartFollowerCap": "50000",
        "EnableFairShareRanking": "true",
        "PhoenixScoresResultSize": "2800",
        "PopularPostsMaxResults": "500",
        "UnrelatedParam": "123",
        "WeightUnrelated": "456",
    }
    w = rw.watched(sample)
    assert list(w.keys()) == sorted([
        "ColdStartFollowerCap",
        "EnableFairShareRanking",
        "FavoriteWeight",
        "HeavyRankerWeightBoost",
        "PhoenixScoresResultSize",
        "PopularPostsMaxResults",
    ])
    assert "UnrelatedParam" not in w
    assert "WeightUnrelated" not in w


def test_parse_max_post_age_and_updates():
    config = "pub const MAX_POST_AGE: u64 = 48 * 60 * 60;\n"
    assert rw.parse_max_post_age(config) == "48 * 60 * 60"
    with pytest.raises(rw.WatchError):
        rw.parse_max_post_age("pub const OTHER: u64 = 100;")

    readme = """# Title
## Notable Updates
### October 26th, 2026
Some description here
### October 13th, 2026
More description
## Next Section
### Not in notable updates
"""
    assert rw.parse_updates(readme) == ["October 26th, 2026", "October 13th, 2026"]
    assert rw.parse_updates("# No updates section") == []


def test_compare():
    base_values = {
        "params": {"FavoriteWeight": "0.5", "RemovedWeight": "1.0"},
        "max_post_age": "24 * 60 * 60",
        "notable_updates": ["Update 1", "Old Update"],
        "filters": ["filter_old.rs"],
        "sources": ["source_old.rs"],
    }
    cur_values = {
        "params": {"FavoriteWeight": "0.66", "AddedWeight": "2.0"},
        "max_post_age": "48 * 60 * 60",
        "notable_updates": ["Update 1", "New Update"],
        "filters": ["filter_new.rs"],
        "sources": ["source_new.rs"],
    }

    # Identical values return empty list
    assert rw.compare(base_values, base_values) == []

    lines = rw.compare(base_values, cur_values)
    assert "changed FavoriteWeight: 0.5 → 0.66" in lines
    assert "added AddedWeight = 2.0" in lines
    assert "removed RemovedWeight (was 1.0)" in lines
    assert "changed MAX_POST_AGE: 24 * 60 * 60 → 48 * 60 * 60" in lines
    assert "new update heading: New Update" in lines
    assert "removed update heading: Old Update" in lines
    assert "added filter filter_new.rs" in lines
    assert "removed filter filter_old.rs" in lines
    assert "added source source_new.rs" in lines
    assert "removed source source_old.rs" in lines


def snapshot(commit: str, like: str = "0.5", sources: tuple[str, ...] = ("s1.rs",)) -> dict:
    return {
        "commit": commit * 40,
        "committed_at": "2026-10-01T00:00:00Z",
        "values": {
            "filters": ["f1.rs"],
            "max_post_age": "48 * 60 * 60",
            "notable_updates": ["Update 1"],
            "params": {"FavoriteWeight": like, "ReplyWeight": "1.0"},
            "sources": list(sources),
        },
    }


@pytest.fixture
def state(tmp_path):
    return tmp_path / "watch" / "state.json"


@pytest.fixture
def look(monkeypatch, capsys, state):
    """Runs a command as the cron script does, with what X has published at that moment."""

    def run(published: dict | None = None, command: str = "check", at: Path = state) -> str:
        monkeypatch.setattr(rw, "snapshot", lambda commit=None: published)
        rw.main([command, "--state", str(at)])
        return capsys.readouterr().out.strip()

    return run


SILENT = '{"wakeAgent": false}'


def test_the_first_look_wakes_nobody_and_is_kept(look, state):
    assert look(snapshot("1")) == SILENT
    kept = json.loads(state.read_text(encoding="utf-8"))
    assert kept["seen"] == snapshot("1") and kept["before"] is None
    assert datetime.fromisoformat(kept["written_at"])


def test_a_change_is_reported_once_and_from_what_was_seen_last(look):
    look(snapshot("1"))
    told = look(snapshot("2", like="0.66", sources=("s1.rs", "s2.rs")))
    assert told.startswith("# X ranking defaults changed\n\nSeen last: 1111111")
    assert "- changed FavoriteWeight: 0.5 → 0.66" in told and "- added source s2.rs" in told
    assert f"compare/{'1' * 40}...{'2' * 40}" in told
    # A commit that moves no value is no change, and the next report starts there.
    assert look(snapshot("3", like="0.66", sources=("s1.rs", "s2.rs"))) == SILENT
    told = look(snapshot("4", like="0.7", sources=("s1.rs", "s2.rs")))
    assert "- changed FavoriteWeight: 0.66 → 0.7" in told and "s2.rs" not in told
    assert f"compare/{'3' * 40}...{'4' * 40}" in told


def test_forget_has_the_last_change_reported_again(look):
    assert look(command="forget") == "nothing to forget"
    look(snapshot("1"))
    assert look(command="forget") == "nothing to forget"
    told = look(snapshot("2", like="0.66"))
    assert look(command="forget") == "back to 1111111"
    assert look(command="forget") == "nothing to forget"
    assert look(snapshot("2", like="0.66")) == told
    # A look without a change in between leaves the last report where it was.
    assert look(snapshot("3", like="0.66")) == SILENT
    assert look(command="forget") == "back to 1111111"
    assert "- changed FavoriteWeight: 0.5 → 0.66" in look(snapshot("3", like="0.66"))


def test_a_report_that_cannot_be_taken_back_is_a_failure(look, state, monkeypatch, capsys):
    look(snapshot("1"))
    look(snapshot("2", like="0.66"))
    kept = state.read_text(encoding="utf-8")
    monkeypatch.setattr(rw.os, "replace", lambda *_: (_ for _ in ()).throw(OSError("disk full")))
    with pytest.raises(SystemExit) as exc:
        look(command="forget")
    said = capsys.readouterr()
    assert exc.value.code == 1 and said.out == "" and "could not be taken back" in said.err
    assert state.read_text(encoding="utf-8") == kept


@pytest.mark.parametrize("kept", (
    "not valid json {{{", "[]", '{"seen": "x"}', '{"seen": {"commit": "1"}}',
    '{"seen": {"commit": "1", "values": {"params": null, "max_post_age": "48", "notable_updates": [], "filters": [],'
    ' "sources": []}}}',
    '{"commit": "1", "lines": ["changed FavoriteWeight: 0.5 → 0.66"]}',
))
def test_a_record_that_cannot_be_used_is_a_first_look(look, state, kept):
    state.parent.mkdir()
    state.write_text(kept, encoding="utf-8")
    assert look(snapshot("1")) == SILENT
    assert json.loads(state.read_text(encoding="utf-8"))["seen"] == snapshot("1")


def test_a_failed_read_exits_with_its_reason_and_keeps_the_record(look, state, monkeypatch, capsys):
    look(snapshot("1"))
    kept = state.read_text(encoding="utf-8")

    def fail(commit=None):
        raise rw.WatchError("fetch failed for https://example.com")

    monkeypatch.setattr(rw, "snapshot", fail)
    with pytest.raises(SystemExit) as exc:
        rw.main(["check", "--state", str(state)])
    said = capsys.readouterr()
    assert exc.value.code == 1 and said.out == "" and said.err.startswith("ranking_watch: fetch failed")
    assert state.read_text(encoding="utf-8") == kept


def test_a_first_look_that_cannot_be_kept_fails(look, tmp_path, capsys):
    (tmp_path / "file").write_text("no folder", encoding="utf-8")
    with pytest.raises(SystemExit) as exc:
        look(snapshot("1"), at=tmp_path / "file" / "state.json")
    said = capsys.readouterr()
    assert exc.value.code == 1 and said.out == "" and "failed to write state" in said.err


def test_a_change_goes_out_though_it_cannot_be_kept(look, state, monkeypatch, capsys):
    look(snapshot("1"))
    kept = state.read_text(encoding="utf-8")
    monkeypatch.setattr(rw.os, "replace", lambda *_: (_ for _ in ()).throw(OSError("disk full")))
    assert look(snapshot("2", like="0.66")).startswith("# X ranking defaults changed")
    assert [path.name for path in state.parent.iterdir()] == ["state.json"]
    assert state.read_text(encoding="utf-8") == kept


def test_a_file_that_no_longer_parses_is_a_failure(monkeypatch):
    monkeypatch.setattr(rw, "head_commit", lambda ref=rw.REF: ("abcdef123", "2026-10-01T00:00:00Z"))
    monkeypatch.setattr(rw, "fetch", lambda url: json.dumps({"truncated": False, "tree": []}) if "trees" in url
                        else 'pub const MAX_POST_AGE: u64 = 48;\nparam!(A, i32, "a", 1);')
    with pytest.raises(rw.WatchError, match="only 1 params"):
        rw.snapshot()


def test_default_path_honours_hermes_local(monkeypatch, tmp_path):
    monkeypatch.setenv("HERMES_LOCAL", str(tmp_path / "local"))
    assert rw._default_state() == tmp_path / "local" / "x-ranking-watch" / "state.json"


def test_shell_script():
    script_path = HERMES_ROOT / "profiles/assistant/scripts/x-ranking-watch.sh"
    assert script_path.is_file()
    assert os.access(script_path, os.X_OK)
    text = script_path.read_text(encoding="utf-8")
    assert "x-ranking-watch.py" in text
    assert '"$engine" check' in text or 'x-ranking-watch.py" check' in text

    code_lines = [
        line for line in text.splitlines()
        if line.strip() and not line.strip().startswith("#")
    ]
    assert not any("wakeAgent" in line for line in code_lines)
