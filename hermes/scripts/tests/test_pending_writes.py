"""pending-writes: the daily alert of what waits for the person's answer.

Homes are built under ``tmp_path``; one test takes the runtime's own store, so a change of its
record format fails here, and one runs the tracked ``run.sh`` through a link as the installer makes it.
"""

from __future__ import annotations

import importlib.util
import json
import os
import subprocess
import sys
from datetime import datetime
from pathlib import Path

import pytest

HERMES = Path(__file__).resolve().parents[2]
SCRIPT = HERMES / "scripts" / "pending-writes.py"
JOB = HERMES / "agents" / "assistant" / "cron.d" / "pending-writes"

spec = importlib.util.spec_from_file_location("pending_writes", SCRIPT)
assert spec and spec.loader
pending = importlib.util.module_from_spec(spec)
sys.modules["pending_writes"] = pending
spec.loader.exec_module(pending)

FOOTER = (
    "Answer in that agent's chat: `/skills diff <id>` shows the change, "
    "`/skills approve <id>` or `/skills reject <id>` settles it."
)
MEMORY_FOOTER = "Answer in that agent's chat: `/memory approve <id>` or `/memory reject <id>` settles it."
FULL_FOOTER = "Ask OpenCode to review what the agents learned: hermes/docs/ops/memory.md."


def noon(day: int) -> float:
    return datetime(2026, 12, day, 12).timestamp()


def stage(
    home: Path, write_id: str, summary: str = "create 'x'", created_at: object = None, subsystem: str = "skills"
) -> None:
    path = home / "pending" / subsystem / f"{write_id}.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    record = {"id": write_id, "summary": summary, "created_at": noon(24) if created_at is None else created_at}
    path.write_text(json.dumps(record), encoding="utf-8")


def fill(home: Path, filename: str, chars: int) -> None:
    path = home / "memories" / filename
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("x" * chars, encoding="utf-8")


def run(monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str], home: Path) -> tuple[str, str]:
    monkeypatch.setenv("HERMES_HOME", str(home))
    pending.main()
    captured = capsys.readouterr()
    return captured.out, captured.err


@pytest.mark.parametrize("made", [None, "", "pending/skills"])
def test_nothing_waiting_is_silence(tmp_path: Path, monkeypatch, capsys, made) -> None:
    home = tmp_path / "root"
    if made is not None:
        (home / made).mkdir(parents=True)
    assert run(monkeypatch, capsys, home) == ("", "")


def test_the_alert_lists_each_agent(tmp_path: Path, monkeypatch, capsys) -> None:
    profiles = tmp_path / "profiles"
    stage(profiles / "video-creator", "9c0d1e2f", "delete 'old-notes'", noon(25))
    stage(profiles / "engineer", "5e6f7a8b", "patch 'ci-triage' SKILL.md (+4/-1 lines)", noon(25))
    stage(profiles / "engineer", "1a2b3c4d", "create 'release-notes' — How to write release notes (3 KB)", noon(24))
    out, err = run(monkeypatch, capsys, tmp_path)
    assert err == ""
    assert out == (
        "3 skill writes wait for your answer: engineer 2, video-creator 1\n"
        "\n"
        "**engineer**\n"
        "- `1a2b3c4d`: `create 'release-notes' — How to write release notes (3 KB)`, since 2026-12-24\n"
        "- `5e6f7a8b`: `patch 'ci-triage' SKILL.md (+4/-1 lines)`, since 2026-12-25\n"
        "\n"
        "**video-creator**\n"
        "- `9c0d1e2f`: `delete 'old-notes'`, since 2026-12-25\n"
        "\n"
        f"{FOOTER}\n"
    )


def test_one_write_is_singular(tmp_path: Path, monkeypatch, capsys) -> None:
    stage(tmp_path / "profiles" / "engineer", "1a2b3c4d")
    out, _ = run(monkeypatch, capsys, tmp_path)
    assert out.startswith("1 skill write waits for your answer: engineer\n\n")


def test_several_writes_of_one_agent_are_counted(tmp_path: Path, monkeypatch, capsys) -> None:
    for write_id in ("1a2b3c4d", "5e6f7a8b"):
        stage(tmp_path / "profiles" / "engineer", write_id)
    out, _ = run(monkeypatch, capsys, tmp_path)
    assert out.startswith("2 skill writes wait for your answer: engineer 2\n\n")


def test_the_root_home_is_default_and_dot_directories_are_skipped(tmp_path: Path, monkeypatch, capsys) -> None:
    stage(tmp_path, "1a2b3c4d")
    stage(tmp_path / "profiles" / ".hidden", "5e6f7a8b")
    out, _ = run(monkeypatch, capsys, tmp_path)
    assert "**default**\n- `1a2b3c4d`" in out
    assert "5e6f7a8b" not in out and ".hidden" not in out


@pytest.mark.parametrize("start", ["", "profiles/assistant"])
def test_the_root_is_found_from_a_profile_home_and_from_itself(tmp_path: Path, monkeypatch, capsys, start) -> None:
    (tmp_path / "profiles" / "assistant").mkdir(parents=True)
    stage(tmp_path, "1a2b3c4d")
    stage(tmp_path / "profiles" / "engineer", "5e6f7a8b")
    out, _ = run(monkeypatch, capsys, tmp_path / start)
    assert out.startswith("2 skill writes wait for your answer: default 1, engineer 1\n")


def test_writes_are_ordered_by_age_and_an_unusable_time_comes_first(tmp_path: Path, monkeypatch, capsys) -> None:
    stage(tmp_path, "00000001", "newest", noon(25))
    stage(tmp_path, "00000002", "oldest", noon(23))
    stage(tmp_path, "00000003", "undated", "yesterday")
    out, _ = run(monkeypatch, capsys, tmp_path)
    assert out.index("undated") < out.index("oldest") < out.index("newest")
    assert "- `00000003`: `undated`\n" in out


def test_an_agent_with_many_writes_is_capped(tmp_path: Path, monkeypatch, capsys) -> None:
    for index in range(pending.MAX_LINES_PER_PROFILE + 4):
        stage(tmp_path, f"{index:08x}", created_at=noon(1) + index)
    out, _ = run(monkeypatch, capsys, tmp_path)
    assert out.count("- `0") == pending.MAX_LINES_PER_PROFILE
    assert "- and 4 more: `/skills pending`\n" in out
    assert "0000000a" not in out


def test_the_summary_is_cleaned() -> None:
    assert pending.clean_summary("a `b`\n\t[c](d) <e>") == "a 'b' [c](d) <e>"
    long = pending.clean_summary("x" * 500)
    assert len(long) == pending.MAX_SUMMARY_CHARS and long.endswith("…")
    assert pending.clean_summary("x" * pending.MAX_SUMMARY_CHARS) == "x" * pending.MAX_SUMMARY_CHARS
    assert pending.clean_summary(" \n ") == pending.clean_summary(None) == "(no summary)"


def test_a_summary_attaches_no_file(tmp_path: Path, monkeypatch, capsys) -> None:
    """The delivery reads MEDIA: lines and bare paths out of a report; a skill's description is only text."""
    base = pytest.importorskip("gateway.platforms.base").BasePlatformAdapter
    stage(tmp_path, "1a2b3c4d", "create 'x' ` MEDIA:/tmp/example.png and /tmp/other.png")
    out, _ = run(monkeypatch, capsys, tmp_path)
    assert "- `1a2b3c4d`: `create 'x' ' MEDIA:/tmp/example.png and /tmp/other.png`, since " in out
    media, text = base.extract_media(out)
    assert media == [] and base.extract_local_files(text)[0] == []
    assert text.strip() == out.strip()


@pytest.mark.parametrize("content", ["not json", "[]", '{"id": "ffffffff"}'])
def test_a_broken_record_is_listed_with_its_file(tmp_path: Path, monkeypatch, capsys, content) -> None:
    home = tmp_path / "profiles" / "engineer"
    broken = home / "pending" / "skills" / "5e6f7a8b.json"
    stage(home, "1a2b3c4d")
    broken.write_text(content, encoding="utf-8")
    (home / "pending" / "skills" / "notes.json").write_text("not json", encoding="utf-8")
    monkeypatch.setattr(pending, "MAX_SUMMARY_CHARS", 1000)
    out, _ = run(monkeypatch, capsys, tmp_path)
    assert out.startswith("2 skill writes wait for your answer: engineer 2\n")
    assert f"- `5e6f7a8b`: `cannot be read: {broken}`\n" in out
    assert "1a2b3c4d" in out and "notes" not in out


def test_a_record_answered_meanwhile_is_left_out(tmp_path: Path, monkeypatch, capsys) -> None:
    (tmp_path / "pending" / "skills").mkdir(parents=True)
    (tmp_path / "pending" / "skills" / "1a2b3c4d.json").symlink_to(tmp_path / "gone")
    assert run(monkeypatch, capsys, tmp_path) == ("", "")


def test_the_runtime_store_is_read(tmp_path: Path, monkeypatch, capsys) -> None:
    store = pytest.importorskip("approval.write_approval")
    home = tmp_path / "profiles" / "engineer"
    home.mkdir(parents=True)
    monkeypatch.setenv("HERMES_HOME", str(home))
    record = store.stage_write(
        "skills", {"action": "create", "name": "x", "content": "..."}, summary="create 'x'", origin="background_review"
    )
    out, err = run(monkeypatch, capsys, home)
    assert err == ""
    assert f"- `{record['id']}`: `create 'x'`, since " in out


def test_a_memory_change_alone(tmp_path: Path, monkeypatch, capsys) -> None:
    stage(tmp_path / "profiles" / "writer", "9c0d1e2f", "remove from MEMORY.md", noon(25), "memory")
    out, err = run(monkeypatch, capsys, tmp_path)
    assert err == ""
    assert out == (
        "1 memory change waits for your answer: writer\n"
        "\n"
        "**writer**\n"
        "- `9c0d1e2f`: `remove from MEMORY.md`, since 2026-12-25\n"
        "\n"
        f"{MEMORY_FOOTER}\n"
    )


def test_several_memory_changes_are_counted(tmp_path: Path, monkeypatch, capsys) -> None:
    stage(tmp_path / "profiles" / "writer", "9c0d1e2f", subsystem="memory")
    stage(tmp_path / "profiles" / "engineer", "1a2b3c4d", subsystem="memory")
    out, _ = run(monkeypatch, capsys, tmp_path)
    assert out.startswith("2 memory changes wait for your answer: engineer 1, writer 1\n\n")


def test_an_agent_with_many_memory_changes_is_capped(tmp_path: Path, monkeypatch, capsys) -> None:
    for index in range(pending.MAX_LINES_PER_PROFILE + 1):
        stage(tmp_path, f"{index:08x}", created_at=noon(1) + index, subsystem="memory")
    out, _ = run(monkeypatch, capsys, tmp_path)
    assert "- and 1 more: `/memory pending`\n" in out


def test_a_broken_memory_record_is_listed_with_its_file(tmp_path: Path, monkeypatch, capsys) -> None:
    broken = tmp_path / "pending" / "memory" / "5e6f7a8b.json"
    broken.parent.mkdir(parents=True)
    broken.write_text("not json", encoding="utf-8")
    monkeypatch.setattr(pending, "MAX_SUMMARY_CHARS", 1000)
    out, _ = run(monkeypatch, capsys, tmp_path)
    assert out.startswith("1 memory change waits for your answer: default\n")
    assert f"- `5e6f7a8b`: `cannot be read: {broken}`\n" in out


@pytest.mark.parametrize(("filename", "full"), [("MEMORY.md", 1760), ("USER.md", 1100)])
def test_a_file_is_nearly_full_from_80_percent(tmp_path: Path, monkeypatch, capsys, filename, full) -> None:
    fill(tmp_path, filename, full - 1)
    assert run(monkeypatch, capsys, tmp_path) == ("", "")
    fill(tmp_path, filename, full)
    out, err = run(monkeypatch, capsys, tmp_path)
    assert err == ""
    assert out.startswith(f"1 memory file is nearly full: default {filename} ({full:,} of ")


def test_full_files_are_listed_together(tmp_path: Path, monkeypatch, capsys) -> None:
    fill(tmp_path / "profiles" / "marketer", "MEMORY.md", 1902)
    fill(tmp_path / "profiles" / "engineer", "USER.md", 1200)
    fill(tmp_path / "profiles" / "engineer", "MEMORY.md", 2000)
    out, _ = run(monkeypatch, capsys, tmp_path)
    assert out == (
        "3 memory files are nearly full: engineer MEMORY.md (2,000 of 2,200 characters), "
        "engineer USER.md (1,200 of 1,375 characters), marketer MEMORY.md (1,902 of 2,200 characters)\n"
        "\n"
        f"{FULL_FOOTER}\n"
    )


def test_a_file_that_cannot_be_read_is_named(tmp_path: Path, monkeypatch, capsys) -> None:
    fill(tmp_path / "profiles" / "marketer", "USER.md", 1200)
    broken = tmp_path / "profiles" / "engineer" / "memories" / "MEMORY.md"
    broken.parent.mkdir(parents=True)
    broken.write_bytes(b"One.\xff\xfe")
    out, _ = run(monkeypatch, capsys, tmp_path)
    assert out == (
        "1 memory file is nearly full: marketer USER.md (1,200 of 1,375 characters)\n"
        "\n"
        f"{FULL_FOOTER}\n"
        "\n"
        f"1 memory file cannot be read, so the agent remembers nothing of it: `{broken}`\n"
    )


def test_the_limit_of_the_configuration_counts(tmp_path: Path, monkeypatch, capsys) -> None:
    pytest.importorskip("hermes_yaml")
    fill(tmp_path, "MEMORY.md", 80)
    (tmp_path / "config.yaml").write_text("memory:\n  memory_char_limit: 100\n", encoding="utf-8")
    out, _ = run(monkeypatch, capsys, tmp_path)
    assert out.startswith("1 memory file is nearly full: default MEMORY.md (80 of 100 characters)\n")


def test_the_blocks_come_in_order(tmp_path: Path, monkeypatch, capsys) -> None:
    home = tmp_path / "profiles" / "writer"
    fill(home, "MEMORY.md", 1902)
    stage(home, "9c0d1e2f", "remove from MEMORY.md", noon(25), "memory")
    stage(home, "1a2b3c4d")
    out, _ = run(monkeypatch, capsys, tmp_path)
    assert out == (
        "1 skill write waits for your answer: writer\n"
        "\n"
        "**writer**\n"
        "- `1a2b3c4d`: `create 'x'`, since 2026-12-24\n"
        "\n"
        f"{FOOTER}\n"
        "\n"
        "1 memory change waits for your answer: writer\n"
        "\n"
        "**writer**\n"
        "- `9c0d1e2f`: `remove from MEMORY.md`, since 2026-12-25\n"
        "\n"
        f"{MEMORY_FOOTER}\n"
        "\n"
        "1 memory file is nearly full: writer MEMORY.md (1,902 of 2,200 characters)\n"
        "\n"
        f"{FULL_FOOTER}\n"
    )


def test_a_memory_summary_attaches_no_file(tmp_path: Path, monkeypatch, capsys) -> None:
    base = pytest.importorskip("gateway.platforms.base").BasePlatformAdapter
    stage(tmp_path, "1a2b3c4d", "add ` MEDIA:/tmp/example.png and /tmp/other.png", subsystem="memory")
    out, _ = run(monkeypatch, capsys, tmp_path)
    assert "- `1a2b3c4d`: `add ' MEDIA:/tmp/example.png and /tmp/other.png`, since " in out
    media, text = base.extract_media(out)
    assert media == [] and base.extract_local_files(text)[0] == []
    assert text.strip() == out.strip()


def test_the_runtime_store_of_memory_is_read(tmp_path: Path, monkeypatch, capsys) -> None:
    store = pytest.importorskip("approval.write_approval")
    home = tmp_path / "profiles" / "engineer"
    home.mkdir(parents=True)
    monkeypatch.setenv("HERMES_HOME", str(home))
    record = store.stage_write(
        "memory",
        {"action": "remove", "target": "memory", "old_text": "x"},
        summary="remove 'x'",
        origin="background_review",
    )
    out, err = run(monkeypatch, capsys, home)
    assert err == ""
    assert f"- `{record['id']}`: `remove 'x'`, since " in out


def stand_in_runtime(checkout: Path) -> Path:
    """A runtime checkout with only what ``bin/hermes-python`` asks of one, on this interpreter.

    The real launcher treats a temporary home as a new data root and installs dependencies for it.
    """
    launcher = checkout / ".hermes" / "bin" / "hermes"
    launcher.parent.mkdir(parents=True)
    launcher.write_text(f"#!/bin/sh\necho '{json.dumps([sys.executable])}'\n", encoding="utf-8")
    launcher.chmod(0o755)
    (checkout / "hermes_constants.py").write_text("def get_default_hermes_root():\n    return ''\n", encoding="utf-8")
    (checkout / "hermes_bootstrap.py").write_text("", encoding="utf-8")
    (checkout / "hermes_yaml.py").write_text(
        "class YAMLError(Exception):\n    pass\n\n\ndef safe_load(text):\n    return None\n", encoding="utf-8"
    )
    return checkout


def test_the_tracked_run_script_works_through_its_link(tmp_path: Path) -> None:
    home = tmp_path / "profiles" / "assistant"
    (home / "cron.d").mkdir(parents=True)
    (home / "cron.d" / JOB.name).symlink_to(JOB)
    runtime = stand_in_runtime(tmp_path / "runtime")
    env = {**os.environ, "HERMES_HOME": str(home), "HERMES_AGENT_DIR": str(runtime)}

    def fire() -> str:
        script = home / "cron.d" / JOB.name / "run.sh"
        done = subprocess.run([str(script)], env=env, cwd=tmp_path, capture_output=True, text=True)
        assert done.returncode == 0, done.stderr
        return done.stdout

    assert fire() == ""
    stage(tmp_path / "profiles" / "engineer", "1a2b3c4d")
    assert fire().startswith("1 skill write waits for your answer: engineer\n")
