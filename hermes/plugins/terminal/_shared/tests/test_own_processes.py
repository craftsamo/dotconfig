"""own_processes: which processes are a shell's, as the kernel tells, and that no other ends with them."""

import importlib.util
import os
from pathlib import Path
import subprocess
import sys
import time

import pytest

pytestmark = [pytest.mark.skipif(sys.platform != "darwin", reason="only macOS has the sandbox"),
              pytest.mark.outside_a_sandbox("macOS starts no sandbox inside another one")]

PLACE = Path(__file__).resolve().parents[1] / "own_processes.py"
spec = importlib.util.spec_from_file_location("own_processes_test", PLACE)
own_processes = importlib.util.module_from_spec(spec)
spec.loader.exec_module(own_processes)

MARK = "ai.hermes.test-shell"
PROFILE = '(version 1)(allow default)(deny mach-lookup)(allow mach-lookup (global-name "{name}"))'
WAITS = "trap '' TERM; echo ready; while :; do sleep 0.1; done"  # it does not end by itself


@pytest.fixture
def start():
    """Starts a program, in a sandbox that names ``marked`` or in none, and waits until it runs."""
    started = []

    def begin(marked=None, script="echo ready; sleep 600", profile=PROFILE):
        sandbox = ["/usr/bin/sandbox-exec", "-p", profile.format(name=marked)] if marked else []
        process = subprocess.Popen([*sandbox, "/bin/bash", "-c", script], stdout=subprocess.PIPE, text=True,
                                   start_new_session=True)
        started.append(process)
        assert process.stdout.readline() == "ready\n"
        return process
    yield begin
    for process in started:
        if process.poll() is None:
            os.killpg(process.pid, 9)
        process.wait()
        process.stdout.close()


def test_only_a_process_whose_sandbox_names_the_mark_has_it(start):
    assert own_processes.has_mark(start(MARK).pid, MARK)
    open_to_all = "(version 1)(allow default)(deny network*)"
    for other in (start(), start(f"{MARK}.other"), start("any", profile=open_to_all)):
        assert not own_processes.has_mark(other.pid, MARK)
    assert not own_processes.has_mark(999_999, MARK)


def test_the_shells_processes_end_and_no_others(start):
    own, stubborn, other, foreign = start(MARK), start(MARK, WAITS), start(f"{MARK}.other"), start()
    begun = time.monotonic()
    own_processes.end(MARK)
    assert own.wait(1) == -15 and stubborn.wait(1) == -9
    assert time.monotonic() - begun < own_processes.WAIT_SECONDS + 2
    assert other.poll() is None and foreign.poll() is None


def test_what_is_named_ends_alone_and_a_group_by_its_negative(start):
    named, group, left, foreign = start(MARK), start(MARK, "sleep 600 & echo ready; wait"), start(MARK), start()
    own_processes.end(MARK, (named.pid, -group.pid, foreign.pid, -foreign.pid))
    assert named.wait(1) == -15 and group.wait(1) == -15
    assert [process.number for process in own_processes.marked(MARK) if process.group == group.pid] == []
    assert left.poll() is None and foreign.poll() is None
