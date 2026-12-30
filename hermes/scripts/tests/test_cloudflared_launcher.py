"""The Cloudflare Tunnel connector service: the launcher refuses without the keystow token and
names the command that stores it, renders a loadable plist with no hostname in it, and the run
script hands the token to cloudflared through the environment, never on its command line.

Every case runs against a stand-in keystow (`keystow_stub.py`), never the real one."""

from __future__ import annotations

import plistlib
import subprocess
from pathlib import Path

import pytest

from .keystow_stub import KeystowStub

HERMES = Path(__file__).resolve().parents[2]
TOKEN_ITEM = "hermes/cloudflare-access/CLOUDFLARE_TUNNEL_TOKEN"
STORE_COMMAND = f"keystow set {TOKEN_ITEM} type=token --exposure explicit"
SHOW_CALL = f"show {TOKEN_ITEM}"
RUN_CALL = f"run TUNNEL_TOKEN={TOKEN_ITEM} -- cloudflared tunnel --no-autoupdate run"
LAUNCHCTL = "launchd/cloudflared-launchctl.sh"
RUN_SCRIPT = "scripts/cloudflared-run.sh"
PLIST_NAME = "local.hermes.cloudflared.tunnel.plist"


@pytest.fixture
def home(tmp_path: Path) -> Path:
    """An isolated HOME whose ~/.config/hermes is this checkout, with stub cloudflared,
    launchctl and curl on PATH so nothing real is touched."""
    h = tmp_path / "home"
    (h / ".config").mkdir(parents=True)
    (h / ".config" / "hermes").symlink_to(HERMES)
    bin_dir = h / ".config" / "bin"
    bin_dir.mkdir()
    (bin_dir / "cloudflared").write_text(
        "#!/bin/sh\n"
        'printf "argv:%s\\n" "$*" > "$HOME/.cloudflared-call"\n'
        'printf "token:%s\\n" "${TUNNEL_TOKEN:-}" >> "$HOME/.cloudflared-call"\n', encoding="utf-8")
    (bin_dir / "launchctl").write_text("#!/bin/sh\nexit 0\n", encoding="utf-8")
    (bin_dir / "curl").write_text("#!/bin/sh\nexit 0\n", encoding="utf-8")
    for tool in bin_dir.iterdir():
        tool.chmod(0o755)
    return h


@pytest.fixture
def stub(tmp_path: Path) -> KeystowStub:
    """The stand-in keystow, with no item stored."""
    return KeystowStub(tmp_path / "stub")


def run(home: Path, stub: KeystowStub, script: str, *args: str, **extra: str) -> subprocess.CompletedProcess:
    env = {"HOME": str(home), "PATH": f"{home / '.config' / 'bin'}:/usr/bin:/bin",
           "KEYSTOW_CLI": str(stub.executable), **extra}
    return subprocess.run(["sh", str(HERMES / script), *args], env=env, capture_output=True, text=True)


def test_install_refuses_without_the_token_and_says_how_to_store_it(home: Path, stub: KeystowStub):
    done = run(home, stub, LAUNCHCTL, "install")
    assert done.returncode != 0
    assert STORE_COMMAND in done.stderr
    assert stub.calls() == [SHOW_CALL]
    assert not (home / "Library" / "LaunchAgents" / PLIST_NAME).exists()


def test_install_says_when_the_token_cannot_be_read_and_does_not_say_to_store_it(home: Path, stub: KeystowStub):
    stub.fail("show", 7)
    done = run(home, stub, LAUNCHCTL, "install")
    assert done.returncode != 0
    assert f"{TOKEN_ITEM} could not be read (keystow status 7)" in done.stderr
    assert STORE_COMMAND not in done.stderr
    assert not (home / "Library" / "LaunchAgents" / PLIST_NAME).exists()


def test_install_refuses_when_the_keystow_cli_is_missing(home: Path, stub: KeystowStub):
    done = run(home, stub, LAUNCHCTL, "install", KEYSTOW_CLI=str(home / "nowhere"))
    assert done.returncode != 0 and "the keystow CLI is missing" in done.stderr
    assert stub.calls() == []


def test_install_renders_a_loadable_plist_that_names_no_hostname(home: Path, stub: KeystowStub):
    stub.add(TOKEN_ITEM, "tok")
    done = run(home, stub, LAUNCHCTL, "install")
    assert done.returncode == 0, done.stderr
    assert stub.calls() == [SHOW_CALL]
    plist = home / "Library" / "LaunchAgents" / PLIST_NAME
    data = plistlib.loads(plist.read_bytes())
    assert data["Label"] == "local.hermes.cloudflared.tunnel" and data["KeepAlive"] is True
    assert data["ProgramArguments"][0] == f"{home}/.config/hermes/launchd/bin/hermes-cloudflared-tunnel"
    assert data["ProgramArguments"][-1] == f"{home}/.config/hermes/{RUN_SCRIPT}"
    assert data["EnvironmentVariables"]["TUNNEL_METRICS"] == "127.0.0.1:20241"
    text = plist.read_text()
    assert "tok" not in text and "http" not in text.replace("http://www.apple.com", "")


def test_the_run_script_hands_the_token_through_the_environment(home: Path, stub: KeystowStub):
    done = run(home, stub, RUN_SCRIPT)
    assert done.returncode == 78 and STORE_COMMAND in done.stderr
    assert stub.calls() == [SHOW_CALL]
    stub.add(TOKEN_ITEM, "tok")
    done = run(home, stub, RUN_SCRIPT)
    assert done.returncode == 0, done.stderr
    call = (home / ".cloudflared-call").read_text().splitlines()
    assert call == ["argv:tunnel --no-autoupdate run", "token:tok"]
    assert stub.calls()[1:] == [SHOW_CALL, RUN_CALL]
    assert "tok" not in "\n".join(stub.calls())


def test_the_run_script_says_when_the_token_cannot_be_read(home: Path, stub: KeystowStub):
    stub.add(TOKEN_ITEM, "tok")
    stub.fail("show", 7)
    done = run(home, stub, RUN_SCRIPT)
    assert done.returncode == 78
    assert f"{TOKEN_ITEM} could not be read (keystow status 7)" in done.stderr
    assert STORE_COMMAND not in done.stderr
    assert stub.calls() == [SHOW_CALL] and not (home / ".cloudflared-call").exists()


def test_the_run_script_ends_with_keystows_status_when_the_value_cannot_be_read(home: Path, stub: KeystowStub):
    """`show` reads the item's fields only: when it succeeds and `run` then cannot read the value,
    keystow starts nothing and its own status (125) is the script's, not 78."""
    stub.add(TOKEN_ITEM, "tok")
    stub.fail("run", 125)
    done = run(home, stub, RUN_SCRIPT)
    assert done.returncode == 125
    assert stub.calls() == [SHOW_CALL, RUN_CALL]
    assert not (home / ".cloudflared-call").exists()


def test_the_run_script_refuses_without_the_keystow_cli_or_cloudflared(home: Path, stub: KeystowStub):
    done = run(home, stub, RUN_SCRIPT, KEYSTOW_CLI=str(home / "nowhere"))
    assert done.returncode == 78 and "the keystow CLI is missing" in done.stderr
    (home / ".config" / "bin" / "cloudflared").unlink()
    done = run(home, stub, RUN_SCRIPT)
    assert done.returncode == 78 and "cloudflared not on PATH" in done.stderr
    assert stub.calls() == []


def test_the_launcher_is_executable_in_git():
    out = subprocess.run(["git", "ls-files", "-s", "--", LAUNCHCTL,
                          "launchd/bin/hermes-cloudflared-tunnel", RUN_SCRIPT],
                         cwd=HERMES, capture_output=True, text=True, check=True).stdout
    modes = {line.split()[3]: line.split()[0] for line in out.splitlines()}
    assert set(modes) == {LAUNCHCTL, "launchd/bin/hermes-cloudflared-tunnel", RUN_SCRIPT}
    assert all(mode == "100755" for mode in modes.values()), modes
