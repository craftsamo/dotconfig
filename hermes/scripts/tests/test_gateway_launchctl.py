"""gateway-launchctl.sh stop/start and the hold check of the two gateway launchers.

Every case runs with a fake HOME under ``tmp_path``, a stand-in ``launchctl`` backed by files there and a
small shell process as the gateway, so no real job, gateway or Hermes home is read or signalled. The
stand-in processes are never killed: they leave when the case is over.
"""

from __future__ import annotations

import json
import os
import plistlib
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

import pytest

pytestmark = pytest.mark.skipif(sys.platform != "darwin", reason="launchd scripts that read files with plutil")

HERMES = Path(__file__).resolve().parents[2]
SCRIPT = HERMES / "launchd" / "gateway-launchctl.sh"
LIVE = "ai.hermes.multiplex"
STAGING = "ai.hermes.staging"
LAUNCHERS = {
    LIVE: HERMES / "launchd" / "bin" / "hermes-gateway-multiplex",
    STAGING: HERMES / "launchd" / "bin" / "hermes-gateway-staging",
}

LAUNCHCTL_STUB = """#!/bin/sh
printf '%s\\n' "$*" >> "$HOME/launchctl.log"
pid=$(cat "$HOME/job.pid" 2>/dev/null)
{ [ -n "$pid" ] && kill -0 "$pid" 2>/dev/null; } || pid=-
case "$1" in
  list)
    failures=$(cat "$HOME/probe-failures" 2>/dev/null || echo 0)
    if [ "$failures" -gt 0 ]; then echo $((failures - 1)) > "$HOME/probe-failures"; exit 1; fi
    [ -f "$HOME/job.loaded" ] || exit 0
    printf '%s\\t%s\\t%s\\n' "$pid" "$(cat "$HOME/job.status" 2>/dev/null || echo 0)" "$(cat "$HOME/job.label")" ;;
  load | kickstart)
    : > "$HOME/job.loaded"
    # As launchd: a running job is left alone, and a new one is listed at once.
    if [ "$pid" = - ]; then
      sh "$HOME/gateway.sh" </dev/null >/dev/null 2>&1 &
      echo $! > "$HOME/job.pid"
    fi ;;
  unload) rm -f "$HOME/job.loaded" ;;
esac
exit 0
"""

# The stand-in gateway. $HOME/mode says what SIGUSR1 does:
#   relaunch    finish a turn, exit 75, and launchd runs the job's program again a second later
#   gone        finish a turn, exit 75, and nothing is relaunched
#   past-guard  as relaunch, but what comes up is a gateway that stays
#   stuck       the turn never ends
# It reports "starting", then $HOME/serving-state ("running" without it) after $HOME/boot-ticks tenths of a
# second. As the runtime, it handles SIGUSR1 only from then on: an earlier one ends it.
GATEWAY_STUB = """#!/bin/sh
state() {
  printf '{"pid":%s,"gateway_state":"%s","exit_reason":null,"active_work":[{"pid":1}]}' $$ "$1" \\
    > "$ROOT/gateway_state.json"
}
drain() {
  mode=$(cat "$HOME/mode")
  echo "signalled $$" >> "$HOME/events"
  [ ! -f "$HOME/failures-after-signal" ] || cp "$HOME/failures-after-signal" "$HOME/probe-failures"
  [ "$mode" != stuck ] || return 0
  sleep 1
  echo "turn finished" >> "$HOME/events"
  echo 75 > "$HOME/job.status"
  case "$mode" in
    relaunch) (sleep 1; exec sh "$HOME/relaunch.sh") </dev/null >/dev/null 2>&1 & ;;
    past-guard)
      echo stuck > "$HOME/mode"
      (sleep 1; exec sh "$HOME/gateway.sh") </dev/null >/dev/null 2>&1 & ;;
  esac
  exit 75
}
mkdir -p "$ROOT"
boot=$(cat "$HOME/boot-ticks" 2>/dev/null || echo 0)
serving=$(cat "$HOME/serving-state" 2>/dev/null || echo running)
serve() {
  trap drain USR1
  state "$serving"
}
state starting
[ "$boot" -ne 0 ] || serve
printf '{"pid": %s}' $$ > "$ROOT/gateway.pid"
echo $$ > "$HOME/job.pid"
ticks=0
while [ ! -f "$HOME/teardown" ] && [ "$ticks" -lt 600 ]; do
  [ "$ticks" -ne "$boot" ] || serve
  sleep 0.1
  ticks=$((ticks + 1))
done
"""

RELAUNCH_STUB = """#!/bin/sh
echo $$ > "$HOME/job.pid"
sh "$PROGRAM" >/dev/null 2>&1
status=$?
echo "relaunch exited $status" >> "$HOME/events"
echo "$status" > "$HOME/job.status"
"""

# A job process that ends with 0 after $1 seconds without ever reporting a state: the launcher ending
# on a hold it had read.
PARKING_STUB = """#!/bin/sh
echo $$ > "$HOME/job.pid"
sleep "$1"
echo "parked" >> "$HOME/events"
echo 0 > "$HOME/job.status"
"""


def stub(path: Path, text: str) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    path.chmod(0o755)
    return path


def alive(pid: int) -> bool:
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    return True


def wait_for(condition, failure: str) -> None:
    deadline = time.monotonic() + 10
    while not condition():
        assert time.monotonic() < deadline, failure
        time.sleep(0.05)


class Host:
    """A fake HOME with one gateway job: the live one, or the staging one."""

    def __init__(self, base: Path, label: str = LIVE) -> None:
        self.label = label
        self.home = base.resolve() / "home"
        self.root = self.home / (".hermes-staging" if label == STAGING else ".hermes")
        self.hold = self.home / ".local" / "state" / "hermes" / f"{label}.hold"
        self.plist = self.home / "Library" / "LaunchAgents" / f"{label}.plist"
        self.program = LAUNCHERS[label]
        stub(self.home / "bin" / "launchctl", LAUNCHCTL_STUB)
        stub(self.home / "gateway.sh", GATEWAY_STUB)
        stub(self.home / "relaunch.sh", RELAUNCH_STUB)
        stub(self.home / "parking.sh", PARKING_STUB)
        # What the live launcher reaches past its hold check in this HOME.
        stub(self.home / ".config" / "hermes" / "scripts" / "keystow-env.sh", "#!/bin/sh\nexit 42\n")
        (self.home / "job.label").write_text(label)

    def env(self, **extra: str) -> dict[str, str]:
        return {
            "HOME": str(self.home),
            "PATH": f"{self.home / 'bin'}:/usr/bin:/bin",
            "ROOT": str(self.root),
            "PROGRAM": str(self.program),
            **({"GATEWAY_LABEL": self.label} if self.label != LIVE else {}),
            **extra,
        }

    def run(self, *args: str, **extra: str) -> subprocess.CompletedProcess:
        env = self.env(**{"RESTART_WAIT": "30", "STOP_SETTLE": "20", "START_WAIT": "20", **extra})
        return subprocess.run(["sh", str(SCRIPT), *args], env=env, capture_output=True, text=True, timeout=60)

    def install(self, program: Path | None = None) -> None:
        self.program = program or self.program
        self.plist.parent.mkdir(parents=True, exist_ok=True)
        self.plist.write_bytes(plistlib.dumps({"Label": self.label, "ProgramArguments": [str(self.program)]}))

    def load(self, status: int = 0) -> None:
        (self.home / "job.loaded").touch()
        (self.home / "job.status").write_text(f"{status}\n")

    def boot(self, mode: str) -> int:
        """Install, load and start the stand-in; returns its pid once it takes signals."""
        self.install()
        self.load()
        (self.home / "mode").write_text(f"{mode}\n")
        return self.spawn('sh "$HOME/gateway.sh"')

    def park(self, seconds: int) -> int:
        """Install, load and start a job process that ends on a hold after ``seconds``."""
        self.install()
        self.load(75)
        return self.spawn(f'sh "$HOME/parking.sh" {seconds}')

    def spawn(self, command: str) -> int:
        subprocess.run(["sh", "-c", f"{command} </dev/null >/dev/null 2>&1 &"], env=self.env(), check=True)
        wait_for(lambda: (self.home / "job.pid").exists() and (self.home / "job.pid").read_text().strip(),
                 "the job process did not start")
        return self.pid()

    def start_stop(self, **extra: str) -> subprocess.Popen:
        """``stop`` left running, for what happens while it waits."""
        env = self.env(**{"RESTART_WAIT": "30", "STOP_SETTLE": "20", "START_WAIT": "20", **extra})
        return subprocess.Popen(["sh", str(SCRIPT), "stop"], env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                text=True)

    def pid(self) -> int:
        return int((self.home / "job.pid").read_text())

    def set_hold(self) -> None:
        self.hold.parent.mkdir(parents=True, exist_ok=True)
        self.hold.write_text("2026-01-02 03:04:05 by someone (gateway-launchctl.sh stop)\n")

    def calls(self) -> list[str]:
        log = self.home / "launchctl.log"
        return log.read_text().splitlines() if log.exists() else []

    def events(self) -> list[str]:
        log = self.home / "events"
        return log.read_text().splitlines() if log.exists() else []


@pytest.fixture
def hosts(tmp_path: Path):
    made: list[Host] = []

    def make(label: str = LIVE) -> Host:
        made.append(Host(tmp_path / str(len(made)), label))
        return made[-1]

    yield make
    for host in made:
        (host.home / "teardown").touch()
    time.sleep(0.3)


@pytest.fixture
def host(hosts) -> Host:
    return hosts()


# --- stop ----------------------------------------------------------------------------------------


def test_stop_lets_the_turn_finish_and_the_relaunch_parks_on_the_hold(host: Host):
    old = host.boot("relaunch")
    # A settle time no run reaches: only the parked relaunch can confirm this stop.
    done = host.run("stop", STOP_SETTLE="3600")
    assert done.returncode == 0, done.stdout + done.stderr
    assert host.events() == [f"signalled {old}", "turn finished", "relaunch exited 0"]
    assert f"stopped {LIVE} (pid {old}); it stays down until: {SCRIPT} start" in done.stdout
    assert re.fullmatch(r"\d{4}-\d\d-\d\d \d\d:\d\d:\d\d by \S+ \(gateway-launchctl\.sh stop\)\n",
                        host.hold.read_text())
    assert [path.name for path in host.hold.parent.iterdir()] == [host.hold.name]
    assert set(host.calls()) == {"list"}


def test_stop_without_a_relaunch_is_confirmed_after_the_settle_time(host: Host):
    host.boot("gone")
    started = time.monotonic()
    done = host.run("stop", STOP_SETTLE="4")
    assert done.returncode == 0, done.stderr
    assert time.monotonic() - started >= 5  # the turn's second and the settle time
    assert set(host.calls()) == {"list"}


@pytest.mark.parametrize("status", [None, 0, 78])
def test_stop_when_the_gateway_is_already_down(host: Host, status: int | None):
    host.install()
    if status is not None:
        host.load(status)
    done = host.run("stop", STOP_SETTLE="2")
    assert done.returncode == 0, done.stderr
    assert "(it was not running)" in done.stdout
    assert host.hold.exists()
    assert set(host.calls()) == {"list"}


def test_a_second_stop_keeps_the_first_hold(host: Host):
    host.install()
    host.set_hold()
    before = host.hold.read_text()
    assert host.run("stop").returncode == 0
    assert host.hold.read_text() == before


def test_stop_that_outlasts_the_wait_keeps_the_hold_and_the_process(host: Host):
    pid = host.boot("stuck")
    done = host.run("stop", RESTART_WAIT="2")
    assert done.returncode == 2, done.stdout + done.stderr
    assert f"(pid {pid}) has not stopped after 2s. This is not a failure" in done.stderr
    assert f"{SCRIPT} start" in done.stderr
    assert host.hold.exists()
    assert alive(pid)
    assert host.events() == [f"signalled {pid}"]


def test_stop_reports_a_gateway_that_got_past_the_hold_and_leaves_it(host: Host):
    old = host.boot("past-guard")
    done = host.run("stop", STOP_SETTLE="4")
    assert done.returncode == 1, done.stdout + done.stderr
    assert "got past the hold" in done.stderr
    new = host.pid()
    assert new != old and alive(new)
    assert host.events() == [f"signalled {old}", "turn finished"]
    assert host.hold.exists()


def test_stop_signals_a_starting_gateway_only_once_it_serves(host: Host):
    (host.home / "boot-ticks").write_text("30\n")
    old = host.boot("gone")
    done = host.run("stop", STOP_SETTLE="2")
    assert done.returncode == 0, done.stdout + done.stderr
    assert f"(pid {old}) is still starting: signalling once it serves" in done.stdout
    assert host.events() == [f"signalled {old}", "turn finished"]


def test_stop_of_a_gateway_that_never_serves_signals_nothing(host: Host):
    (host.home / "boot-ticks").write_text("-1\n")
    pid = host.boot("gone")
    done = host.run("stop", START_WAIT="2")
    assert done.returncode == 1, done.stdout + done.stderr
    assert "is still starting after 2s; nothing was signalled" in done.stderr
    assert "run stop again" in done.stderr
    assert host.hold.exists()
    assert alive(pid) and host.events() == []


def test_stop_confirms_a_starting_process_that_goes_by_itself(host: Host):
    pid = host.park(3)
    done = host.run("stop")
    assert done.returncode == 0, done.stdout + done.stderr
    assert f"stopped {LIVE} (pid {pid})" in done.stdout
    assert host.events() == ["parked"]


def test_stop_signals_nothing_when_a_start_lifts_the_hold_before_the_signal(host: Host):
    (host.home / "boot-ticks").write_text("-1\n")
    pid = host.boot("gone")
    stopping = host.start_stop()
    wait_for(host.hold.exists, "stop did not set the hold")
    assert host.run("start", START_WAIT="2").returncode == 2
    _, errors = stopping.communicate(timeout=60)
    assert stopping.returncode == 1
    assert "the hold was lifted while stopping, so nothing was signalled" in errors
    assert alive(pid) and host.events() == []


def test_stop_signals_nothing_when_the_job_cannot_be_probed(host: Host):
    pid = host.boot("gone")
    (host.home / "probe-failures").write_text("1\n")
    done = host.run("stop")
    assert done.returncode == 1, done.stdout + done.stderr
    assert "`launchctl list` failed" in done.stderr and "The hold is kept." in done.stderr
    assert host.hold.exists()
    assert alive(pid) and host.events() == []


def test_one_failed_probe_during_the_confirmation_is_not_taken_as_down(host: Host):
    """Read as "not loaded" it would confirm the stop, and hide the gateway that comes up next."""
    host.boot("past-guard")
    (host.home / "failures-after-signal").write_text("1\n")
    done = host.run("stop", STOP_SETTLE="4")
    assert done.returncode == 1, done.stdout + done.stderr
    assert "got past the hold" in done.stderr
    assert (host.home / "probe-failures").read_text() == "0\n"


def test_stop_fails_when_the_confirmation_cannot_probe_the_job(host: Host):
    host.boot("gone")
    (host.home / "failures-after-signal").write_text("99\n")
    done = host.run("stop")
    assert done.returncode == 1, done.stdout + done.stderr
    assert "`launchctl list` failed" in done.stderr
    assert "stopped" not in done.stdout
    assert host.hold.exists()


def test_stop_says_when_a_start_lifted_the_hold_while_it_waited(host: Host):
    old = host.boot("gone")
    stopping = host.start_stop()
    wait_for(lambda: f"signalled {old}" in host.events(), "stop did not signal the gateway")
    assert host.run("start").returncode == 0
    _, errors = stopping.communicate(timeout=60)
    assert stopping.returncode == 1
    assert "the hold was lifted while stopping" in errors


def test_stop_reports_a_gateway_that_the_job_does_not_run(host: Host):
    host.install()
    host.root.mkdir(parents=True)
    (host.root / "gateway.pid").write_text(f"{os.getpid()}\n")
    done = host.run("stop", STOP_SETTLE="2")
    assert done.returncode == 1
    assert f"names pid {os.getpid()}, which is alive and not run by {LIVE}" in done.stderr
    assert host.hold.exists()


def test_stop_refuses_a_program_without_the_hold_check(host: Host, tmp_path: Path):
    host.install(stub(tmp_path / "old-launcher", "#!/bin/sh\nexec true\n"))
    host.load()
    done = host.run("stop")
    assert done.returncode == 1
    assert "does not check the hold file" in done.stderr
    assert not host.hold.parent.exists()
    assert host.calls() == []


def test_stop_without_a_plist_writes_nothing(host: Host):
    done = host.run("stop")
    assert done.returncode == 1
    assert "is not installed" in done.stderr
    assert not host.hold.parent.exists()


def test_stop_of_the_staging_job_holds_only_that_one(hosts):
    host = hosts(STAGING)
    host.boot("relaunch")
    done = host.run("stop")
    assert done.returncode == 0, done.stdout + done.stderr
    assert f"stays down until: GATEWAY_LABEL={STAGING} {SCRIPT} start" in done.stdout
    assert [path.name for path in host.hold.parent.iterdir()] == [f"{STAGING}.hold"]
    assert host.events()[-1] == "relaunch exited 0"


# --- start ---------------------------------------------------------------------------------------


@pytest.mark.parametrize("loaded", [True, False])
def test_start_lifts_the_hold_and_waits_until_the_gateway_is_running(host: Host, loaded: bool):
    host.install()
    host.set_hold()
    if loaded:
        host.load()
    (host.home / "mode").write_text("stuck\n")
    (host.home / "boot-ticks").write_text("30\n")
    done = host.run("start")
    assert done.returncode == 0, done.stdout + done.stderr
    assert not host.hold.exists()
    waited = int(re.search(rf"started {LIVE} \(pid {host.pid()}\) after (\d+)s", done.stdout).group(1))
    assert waited >= 2
    action = f"kickstart gui/{os.getuid()}/{LIVE}" if loaded else f"load -w {host.plist}"
    assert [call for call in host.calls() if call != "list"] == [action]


def test_start_counts_a_degraded_gateway_as_started_and_says_so(host: Host):
    host.install()
    (host.home / "mode").write_text("stuck\n")
    (host.home / "serving-state").write_text("degraded\n")
    done = host.run("start")
    assert done.returncode == 0, done.stdout + done.stderr
    log = host.root / "logs" / "gateway.log"
    assert re.search(rf"started {LIVE} \(pid {host.pid()}\) after \d+s, degraded: see {re.escape(str(log))}\n",
                     done.stdout)


def test_start_that_outlasts_the_wait_says_the_gateway_is_still_starting(host: Host):
    host.install()
    (host.home / "mode").write_text("stuck\n")
    (host.home / "boot-ticks").write_text("-1\n")
    done = host.run("start", START_WAIT="2")
    assert done.returncode == 2
    assert "still starting after 2s (gateway_state.json: starting)" in done.stderr
    assert str(host.root / "logs" / "gateway.log") in done.stderr


def test_a_retried_start_waits_again_until_the_gateway_serves(host: Host):
    host.install()
    (host.home / "mode").write_text("stuck\n")
    (host.home / "boot-ticks").write_text("-1\n")
    assert host.run("start", START_WAIT="2").returncode == 2
    again = host.run("start", START_WAIT="2")
    assert again.returncode == 2, again.stdout + again.stderr
    assert "is running" not in again.stdout
    assert len([call for call in host.calls() if call != "list"]) == 1


def test_start_of_a_serving_gateway_answers_at_once(host: Host):
    pid = host.boot("stuck")
    done = host.run("start")
    assert done.returncode == 0, done.stderr
    assert done.stdout == f"{LIVE} is running (pid {pid})\n"
    assert set(host.calls()) == {"list"}


def test_start_kickstarts_a_job_that_parks_on_the_hold_it_just_lifted(host: Host):
    parking = host.park(3)
    host.set_hold()
    (host.home / "mode").write_text("stuck\n")
    done = host.run("start")
    assert done.returncode == 0, done.stdout + done.stderr
    assert host.pid() != parking
    assert f"started {LIVE} (pid {host.pid()})" in done.stdout
    assert host.events() == ["parked"]
    assert [call for call in host.calls() if call != "list"] == [f"kickstart gui/{os.getuid()}/{LIVE}"]


def test_start_keeps_the_hold_when_the_job_cannot_be_probed(host: Host):
    host.install()
    host.load()
    host.set_hold()
    (host.home / "probe-failures").write_text("1\n")
    done = host.run("start")
    assert done.returncode == 1
    assert "`launchctl list` failed" in done.stderr
    assert host.hold.exists()
    assert host.calls() == ["list"]


def test_start_turns_a_pending_stop_into_a_restart(host: Host):
    pid = host.boot("stuck")
    host.set_hold()
    done = host.run("start")
    assert done.returncode == 0, done.stderr
    assert f"is running (pid {pid}); the pending stop now ends as a restart" in done.stdout
    assert not host.hold.exists()
    assert set(host.calls()) == {"list"}
    assert host.events() == []


def test_start_without_a_plist_lifts_the_hold_and_points_at_install(host: Host):
    host.set_hold()
    done = host.run("start")
    assert done.returncode == 1
    assert "use install" in done.stderr
    assert not host.hold.exists()


# --- the other commands --------------------------------------------------------------------------


@pytest.mark.parametrize("args", [(), ("install",), ("restart",)])
def test_install_and_restart_are_refused_while_held(host: Host, args: tuple[str, ...]):
    host.set_hold()
    legacy = host.home / "Library" / "LaunchAgents" / "local.hermes.gateway.assistant.plist"
    legacy.parent.mkdir(parents=True)
    legacy.touch()
    done = host.run(*args)
    assert done.returncode == 1
    assert "is held down since 2026-01-02 03:04:05" in done.stderr
    assert f"use: {SCRIPT} start" in done.stderr
    assert host.calls() == []
    assert legacy.exists()


@pytest.mark.parametrize("command", [
    pytest.param("install", marks=pytest.mark.outside_a_sandbox("mktemp writes into the system's own folder")),
    "restart"])
def test_install_and_restart_leave_a_job_they_cannot_probe_alone(host: Host, command: str):
    pid = host.boot("gone")
    template = host.home / ".config" / "hermes" / "launchd" / f"{LIVE}.plist.tmpl"
    template.parent.mkdir(parents=True, exist_ok=True)
    template.write_bytes(host.plist.read_bytes())
    (host.home / "probe-failures").write_text("1\n")
    done = host.run(command)
    assert done.returncode == 1, done.stdout + done.stderr
    assert "`launchctl list` failed" in done.stderr
    assert host.calls() == ["list"]
    assert alive(pid) and host.events() == []


def test_uninstall_and_status_keep_the_hold_and_say_so(host: Host):
    host.install()
    host.set_hold()
    status = host.run("status")
    assert "held down since 2026-01-02 03:04:05" in status.stdout
    done = host.run("uninstall")
    assert done.returncode == 0, done.stderr
    assert "the hold stays" in done.stdout
    assert host.hold.exists() and not host.plist.exists()


@pytest.mark.parametrize(
    ("label", "args"),
    [(STAGING, ()), (STAGING, ("install",)), (STAGING, ("restart",)), (STAGING, ("uninstall",)),
     ("ai.hermes.other", ("stop",)), ("ai.hermes.other", ("start",)), ("ai.hermes.other", ("status",))],
)
def test_the_label_override_is_refused(host: Host, label: str, args: tuple[str, ...]):
    host.set_hold()
    done = host.run(*args, GATEWAY_LABEL=label)
    assert done.returncode == 1
    assert "GATEWAY_LABEL" in done.stderr
    assert host.calls() == []
    assert host.hold.exists()


def test_the_script_signals_nothing_harsher_than_sigusr1():
    code = "\n".join(line for line in SCRIPT.read_text().splitlines() if not line.lstrip().startswith("#"))
    assert set(re.findall(r"\bkill\s+(-\w+)", code)) == {"-USR1", "-0"}
    assert not re.search(r"\bkill\s+[\"$\d]|\bpkill\b|\bkillall\b|\bbootout\b|kickstart\s+-k", code)


# --- the launchers' hold check -------------------------------------------------------------------


def live_launcher(host: Host) -> subprocess.CompletedProcess:
    stub(host.home / ".config" / "bin" / "hermes-python", '#!/bin/sh\n: > "$HOME/python-called"\nexit 1\n')
    stub(host.home / ".config" / "hermes" / "scripts" / "brave-agent-sync.sh", '#!/bin/sh\n: > "$HOME/brave-called"\n')
    env = {"HOME": str(host.home), "PATH": "/usr/bin:/bin"}
    return subprocess.run(["sh", str(LAUNCHERS[LIVE])], env=env, capture_output=True, text=True, timeout=60)


def test_the_live_launcher_does_nothing_while_held(host: Host):
    host.set_hold()
    done = live_launcher(host)
    assert (done.returncode, done.stdout, done.stderr) == (0, "", "")
    assert not host.root.exists()
    assert not (host.home / "python-called").exists() and not (host.home / "brave-called").exists()
    (host.root / "logs").mkdir(parents=True)
    assert live_launcher(host).returncode == 0
    log = (host.root / "logs" / "gateway-multiplex.log").read_text()
    assert log.count("\n") == 1 and "held by a planned stop" in log and "gateway-launchctl.sh start" in log


def test_the_live_launcher_goes_on_without_the_hold(host: Host):
    done = live_launcher(host)
    assert done.returncode == 42, done.stderr
    assert (host.home / "python-called").exists() and (host.home / "brave-called").exists()


def test_the_staging_launcher_checks_its_own_hold_first(hosts, tmp_path: Path):
    """Run from a copy of its tree, so what it starts past the check is a stand-in."""
    host = hosts(STAGING)
    tree = tmp_path / "tree"
    program = tree / "hermes" / "launchd" / "bin" / LAUNCHERS[STAGING].name
    program.parent.mkdir(parents=True)
    shutil.copy(LAUNCHERS[STAGING], program)
    stub(tree / "bin" / "hermes-python", "#!/bin/sh\nexit 1\n")
    stub(tree / "hermes" / "scripts" / "keystow-env.sh", "#!/bin/sh\nexit 42\n")

    def launch() -> subprocess.CompletedProcess:
        env = {"HOME": str(host.home), "PATH": "/usr/bin:/bin"}
        return subprocess.run(["sh", str(program)], env=env, capture_output=True, text=True, timeout=60)

    host.set_hold()
    held = launch()
    assert held.returncode == 0, held.stderr  # not 78: the missing staging home is never looked at
    assert "held by a planned stop" in held.stderr
    assert not host.root.exists()
    host.hold.unlink()
    host.root.mkdir()
    assert launch().returncode == 42
