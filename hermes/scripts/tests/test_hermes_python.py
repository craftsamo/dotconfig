"""bin/hermes-python: which interpreter it finds and runs, over a made-up checkout of the runtime."""

from __future__ import annotations

import json
import shlex
import subprocess
import sys
import types
from pathlib import Path

import pytest

pytestmark = pytest.mark.skipif(sys.platform != "darwin", reason="the script reads the launcher's list with plutil")

SCRIPT = Path(__file__).resolve().parents[3] / "bin" / "hermes-python"
# What the stand-in for PM's test environment does: it notes what it was asked, and names what the test wants.
TESTENV = """import json, os
from pathlib import Path

def testenv_python(project_root):
    Path({note!r}).write_text(json.dumps([os.environ.get("HERMES_HOME"), str(project_root)]))
    return {answer!r}
"""
TELL = 'import json, os, sys; print(json.dumps([os.environ["RAN_ON"], os.environ["PYTHONPATH"], sys.argv[1:]]))'


def executable(path: Path, text: str) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)
    path.chmod(0o755)
    return path


def below(*folders: Path) -> dict[str, bytes | None]:
    """Everything below the folders but the bytecode that an import leaves, with what each file holds."""
    return {str(path): path.read_bytes() if path.is_file() else None
            for folder in folders for path in folder.rglob("*") if "__pycache__" not in path.parts}


@pytest.fixture
def made(tmp_path: Path):
    """A checkout whose launcher names an interpreter in a data root of its own, and whose PM names another one for
    the tests."""
    checkout, data, note = tmp_path / "checkout", tmp_path / "data", tmp_path / "asked.json"
    tester = executable(tmp_path / "testenv/bin/python",
                        f'#!/bin/sh\nRAN_ON=testenv exec {shlex.quote(sys.executable)} "$@"\n')
    launcher = checkout / ".hermes/bin/hermes"

    def says(script: str) -> None:
        executable(launcher, f'#!/bin/sh\n[ "$1" = --print-runtime-command ] || exit 2\n{script}\n')

    def names(said: str) -> None:
        says(f'printf "%s\\n" {shlex.quote(said)}')

    def interpreter(path: Path) -> Path:
        executable(path, f'#!/bin/sh\nexec {shlex.quote(sys.executable)} "$@"\n')
        names(json.dumps([str(path), "-I", "bootstrap"]))
        return path

    def testenv(answer: str | None) -> None:
        (checkout / "pm").mkdir(parents=True, exist_ok=True)
        (checkout / "pm/__init__.py").write_text("")
        (checkout / "pm/testenv.py").write_text(TESTENV.format(note=str(note), answer=answer))

    def run(*args: str, **environment: str) -> subprocess.CompletedProcess[str]:
        given = {"PATH": "/usr/bin:/bin", "HOME": str(tmp_path / "nowhere"), "HERMES_AGENT_DIR": str(checkout),
                 **environment}
        return subprocess.run(["/bin/bash", str(SCRIPT), *args], env=given, cwd=tmp_path, capture_output=True,
                              text=True, timeout=60)

    (data / "installs").mkdir(parents=True)
    python = interpreter(data / "tools/python-x/bin/python3")
    testenv(str(tester))
    return types.SimpleNamespace(checkout=checkout, data=data, note=note, python=python, launcher=launcher,
                                 says=says, names=names, interpreter=interpreter, testenv=testenv, run=run)


def asked(made) -> list[str]:
    """The data root and the checkout that PM was asked with."""
    return json.loads(made.note.read_text())


def test_print_gives_the_first_word_of_the_launchers_command(made):
    done = made.run("--print")
    assert (done.returncode, done.stdout) == (0, f"{made.python}\n"), done.stderr


def test_the_tests_run_on_the_interpreter_that_pm_names_for_them(made, tmp_path):
    before = below(made.data, made.checkout)
    done = made.run("--test", "-c", TELL, "one", "two words",
                    HERMES_HOME=str(tmp_path / "another"), PYTHONPATH="/there/before")
    assert done.returncode == 0, done.stderr
    assert json.loads(done.stdout) == ["testenv", f"{made.checkout}:/there/before", ["one", "two words"]]
    assert asked(made) == [str(made.data), str(made.checkout)]
    assert below(made.data, made.checkout) == before


@pytest.mark.parametrize("place", ("elsewhere/bin/python3", "other/tools/python-x/bin/python3"),
                         ids=("no-tools-folder", "no-installs-beside-tools"))
@pytest.mark.parametrize("given, store", (
    ({"HERMES_HOME": "callers"}, "callers"), ({}, "nowhere/.hermes"), ({"HERMES_HOME": ""}, "nowhere/.hermes"),
), ids=("callers-home", "none", "empty"))
def test_where_the_interpreter_tells_no_data_root_it_is_the_callers(made, tmp_path, place, given, store):
    made.interpreter(tmp_path / place)
    environment = {name: str(tmp_path / value) if value else "" for name, value in given.items()}
    done = made.run("--test", "-c", "", **environment)
    assert done.returncode == 0, done.stderr
    assert asked(made) == [str(tmp_path / store), str(made.checkout)]


def test_a_path_that_json_has_to_escape_is_read(made, tmp_path):
    store = tmp_path / '記録 の "箱"'
    (store / "installs").mkdir(parents=True)
    python = made.interpreter(store / "tools/python-x/bin/python3")
    printed = made.run("--print")
    assert (printed.returncode, printed.stdout) == (0, f"{python}\n"), printed.stderr
    done = made.run("--test", "-c", TELL)
    assert done.returncode == 0, done.stderr
    assert json.loads(done.stdout)[0] == "testenv" and asked(made) == [str(store), str(made.checkout)]


@pytest.mark.parametrize("spoil, args", (
    (lambda made: made.launcher.unlink(), ("--print",)),
    (lambda made: made.names("no command"), ("--print",)),
    (lambda made: made.names("[]"), ("--print",)),
    (lambda made: made.says("exit 1"), ("--print",)),
    (lambda made: made.testenv(None), ("--test", "-c", "")),
), ids=("no-launcher", "no-list", "empty-list", "failed-launcher", "no-test-interpreter"))
def test_what_cannot_be_found_is_said(made, spoil, args):
    spoil(made)
    done = made.run(*args)
    assert done.returncode == 127 and "hermes-python:" in done.stderr and not done.stdout
