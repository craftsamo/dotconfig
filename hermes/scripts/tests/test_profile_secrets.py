"""profile-secrets.sh grants the localhost A2A identity to every worker without naming it, so a
profile kept in the private overlay is reachable like the tracked ones; its values come from the
keystow folders keystow-env.sh names, and a failed read fails the helper instead of caching nothing.

Every case runs against a stand-in keystow (`keystow_stub.py`), never the real one."""

from __future__ import annotations

from pathlib import Path
import subprocess

import pytest

from .keystow_stub import KeystowStub, listings

HELPER = Path(__file__).resolve().parents[1] / "profile-secrets.sh"
GRANT = "A2A_ALLOWED_USERS=ip:127.0.0.1"


def run_helper(profile: str, home: Path, stub: KeystowStub | None = None) -> subprocess.CompletedProcess:
    stub = stub or KeystowStub(home / ".keystow-stub")  # an empty store: every folder lists nothing
    return subprocess.run(["/bin/sh", str(HELPER), profile], capture_output=True, text=True, timeout=30,
                          env=stub.env(HOME=str(home)))


def run(profile: str, home: Path, stub: KeystowStub | None = None) -> list[str]:
    proc = run_helper(profile, home, stub)
    assert proc.returncode == 0, proc.stderr
    return proc.stdout.splitlines()


def fill(stub: KeystowStub) -> None:
    stub.add("global/TAVILY_API_KEY", "t-key")
    stub.add("hermes/OPENROUTER_API_KEY", "o'key")
    stub.add("hermes/TELEGRAM_BOT_TOKEN", "shared-bot")
    stub.add("hermes/DISCORD_BOT_TOKEN", "shared-discord")
    stub.add("hermes/cloudflare-tools/CLOUDFLARE_API_TOKEN", "never-for-a-profile")
    stub.add("hermes-assistant/TELEGRAM_BOT_TOKEN", "assistant-bot")
    stub.add("hermes-creator/CREATOR_KEY", "c key")
    stub.add("hermes-creator/TELEGRAM_BOT_TOKEN", "creator-bot")
    stub.add("hermes-creator/DISCORD_USER_TOKEN", "creator-discord")


@pytest.mark.parametrize("profile", ["creator", "researcher", "searcher", "writer", "video-creator", "advisor"])
def test_every_worker_accepts_localhost_peers(tmp_path, profile):
    assert GRANT in run(profile, tmp_path)


@pytest.mark.parametrize("profile", ["assistant", "default"])
def test_the_assistant_and_the_root_profile_do_not(tmp_path, profile):
    assert GRANT not in run(profile, tmp_path)


def test_the_inbox_topic_is_the_cron_thread_and_the_home_channel_thread(tmp_path):
    """Both bare `deliver: telegram` cron jobs and webhook routes land in the Inbox: the first
    through the cron thread, the second through the home channel's thread."""
    config = tmp_path / ".hermes" / "profiles" / "assistant" / "config.yaml"
    config.parent.mkdir(parents=True)
    config.write_text("platforms:\n  telegram:\n    extra:\n      dm_topics:\n      - chat_id: '1'\n"
                      "        topics:\n        - name: Inbox\n          thread_id: 4242\n", encoding="utf-8")
    lines = run("assistant", tmp_path)
    assert "TELEGRAM_CRON_THREAD_ID=4242" in lines and "TELEGRAM_HOME_CHANNEL_THREAD_ID=4242" in lines


def test_without_an_inbox_cron_fails_closed_and_the_home_channel_keeps_no_thread(tmp_path):
    lines = run("assistant", tmp_path)
    assert "TELEGRAM_CRON_THREAD_ID=disabled" in lines
    assert not any(line.startswith("TELEGRAM_HOME_CHANNEL_THREAD_ID=") for line in lines)


def test_the_three_folders_arrive_as_quoted_lines_before_the_derived_lines(tmp_path):
    stub = KeystowStub(tmp_path / "stub")
    fill(stub)
    assert run("creator", tmp_path, stub) == [
        "CREATOR_KEY='c key'", "OPENROUTER_API_KEY=\"o'key\"", "TAVILY_API_KEY='t-key'", GRANT]
    assert stub.calls()[:3] == listings("global/", "hermes/", "hermes-creator/")


def test_the_assistant_keeps_its_messaging_keys_and_gets_the_inbox_lines_last(tmp_path):
    stub = KeystowStub(tmp_path / "stub")
    fill(stub)
    assert run("assistant", tmp_path, stub) == [
        "DISCORD_BOT_TOKEN='shared-discord'", "OPENROUTER_API_KEY=\"o'key\"",
        "TAVILY_API_KEY='t-key'", "TELEGRAM_BOT_TOKEN='assistant-bot'", "TELEGRAM_CRON_THREAD_ID=disabled"]


def test_a_worker_gets_no_messaging_name_from_hermes_or_its_own_folder(tmp_path):
    stub = KeystowStub(tmp_path / "stub")
    fill(stub)
    names = [line.partition("=")[0] for line in run("creator", tmp_path, stub)]
    assert not [name for name in names if name.startswith(("TELEGRAM_", "DISCORD_"))]
    assert "CLOUDFLARE_API_TOKEN" not in names


@pytest.mark.parametrize("failing", ["ls", "run"])
def test_a_failed_read_fails_the_helper_with_nothing_printed(tmp_path, failing):
    stub = KeystowStub(tmp_path / "stub")
    fill(stub)
    stub.fail(failing, 7)
    done = run_helper("creator", tmp_path, stub)
    assert done.returncode != 0 and done.stdout == ""


def test_a_missing_profile_argument_is_status_1(tmp_path):
    assert run_helper("", tmp_path).returncode == 1
