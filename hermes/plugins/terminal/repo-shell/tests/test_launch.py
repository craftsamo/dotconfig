"""repo-shell's launcher: what another program's command in a copy gets, on the system's Python and without the
runtime, by the link that starts it."""

import functools
import importlib.util
import json
import os
from pathlib import Path
import re
import signal
import subprocess
import sys
import time
import types

import pytest

pytest.importorskip("agent.terminal_env_provider", reason="needs the Hermes runtime")


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


shell_tests = load("repo_shell_test_shell", Path(__file__).with_name("test_shell.py"))
world = shell_tests.world  # the chat's shell has it for every test, and so does the launcher here
shell, grounds, machine = shell_tests.shell, shell_tests.grounds, shell_tests.machine
gates = shell_tests.plugin.tools.gates
kernel, settings, quoted = shell_tests.kernel, shell_tests.settings, shell_tests.quoted
CLOSED, COPY, JOB, ROOT = shell_tests.CLOSED, shell_tests.COPY, shell_tests.JOB, shell_tests.ROOT
OTHER = "copies/person/other/main"
OWN = "agent/plugin-data/repo-shell"
LAUNCH = ROOT / "launch.py"
SYSTEM_PYTHON = "/usr/bin/python3"
REAL_HOME = Path.home()  # before the tests move it
# The launcher as its link starts it, with the tools of the tests' world for what mise has, and ``patch`` run before it.
DRIVER = """
import importlib.util, sys
spec = importlib.util.spec_from_file_location("repo_shell_launch", {launch!r})
launch = importlib.util.module_from_spec(spec)
spec.loader.exec_module(launch)
told = launch.ground.machine.tool_folders
launch.ground.machine.tool_folders = lambda: ({tools!r},)
{patch}
sys.exit(launch.main([{link!r}, *sys.argv[1:]]))
"""


def note_closed(world, copy):
    _, owner, name, folder = Path(copy).parts
    gates.Gate(world / OWN / f"gates/{owner}/{name}.git", "").note(gates.COPIES, {folder: {"closed": True}})


@pytest.fixture
def own(world, in_a_sandbox):
    """The plugin's folder in the agent's home, with word for the launcher and two copies noted as closed."""
    if in_a_sandbox:
        pytest.skip(f"in a sandbox: {shell_tests.NO_NESTING}")
    for copy in (COPY, OTHER):
        note_closed(world, copy)
    return shell.ground(settings(world)).places.own


@pytest.fixture
def started(own):
    """What starts the launcher with these arguments for bash."""
    def argv(*arguments, patch="", link=None):
        code = DRIVER.format(launch=str(LAUNCH), tools=f"{sys.base_prefix}/bin", patch=patch,
                             link=str(link or own / "bash"))
        return [SYSTEM_PYTHON, "-I", "-c", code, *arguments]
    return argv


@pytest.fixture
def launch(world, started):
    def run(*arguments, cwd=COPY, **how):
        done = subprocess.run(started(*arguments, **how), cwd=world / cwd, capture_output=True, text=True,
                              stdin=subprocess.DEVNULL, timeout=60)
        return types.SimpleNamespace(code=done.returncode, out=done.stdout.strip(), err=done.stderr.strip(),
                                     said=f"{done.stdout}{done.stderr}".strip())
    return run


def until(holds):
    end = time.monotonic() + 10
    while not holds():
        assert time.monotonic() < end
        time.sleep(0.05)


def group_of(number):
    """The programs of a process group, by their names."""
    listed = subprocess.run(["/bin/ps", "-axo", "pgid=,comm="], capture_output=True, text=True, check=True).stdout
    return [line.split(None, 1)[1] for line in listed.splitlines() if int(line.split(None, 1)[0]) == number]


# Loading


RUNTIME = ("agent", "gateway", "tools", "terminal_backends", "hermes_cli", "hermes_constants", "utils", "plugins")
LOADED = ("launch.py", "ground.py", "machine.py", "places.py", "proxy.py", "seatbelt.py", "gate.py",
          "../_shared/sandbox_rules.py", "../_shared/sandbox_shell.py", "../_shared/own_processes.py",
          "../../_shared/workspace_layout.py")
LOADS = """
import importlib.util, sys
for number, path in enumerate(sys.argv[1:]):
    spec = importlib.util.spec_from_file_location(f"loaded_{{number}}", path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
print(sorted({{name.partition(".")[0] for name in sys.modules}} & set({runtime!r})))
"""


@kernel
def test_the_launcher_and_all_it_loads_run_on_the_systems_python_without_the_runtime():
    done = subprocess.run([SYSTEM_PYTHON, "-I", "-c", LOADS.format(runtime=RUNTIME),
                           *(str(ROOT / name) for name in LOADED)], capture_output=True, text=True, timeout=60)
    assert (done.returncode, done.stdout) == (0, "[]\n"), done.stderr


# Files


READ_ALWAYS = (f"{COPY}/package.json", "tools/bin/tool.txt")
READ_WITHOUT_NETWORK = ("ghq/github.com/person/app/src/index.ts", "root/Projects/Group/docs/brief.txt",
                        f"{OTHER}/package.json")
READ_NEVER = ("ghq/github.com/person/app/.env", "user/.ssh/id_ed25519", "agent/auth.json")


@kernel
@pytest.mark.parametrize("word, expected", (("", (*READ_ALWAYS, *READ_WITHOUT_NETWORK)), ("online ", READ_ALWAYS)),
                         ids=("without the network", "online"))
def test_a_command_reads_what_the_chats_shell_does_and_no_more(launch, world, word, expected):
    paths = (*READ_ALWAYS, *READ_WITHOUT_NETWORK, *READ_NEVER)
    done = launch("-c", f"{word}true; " + "; ".join(f"cat {quoted(world / path)}" for path in paths))
    assert set(re.findall("content of (.*)", done.out)) == set(expected), done.said
    assert done.err.count(CLOSED) == len(paths) - len(expected)


WRITTEN_ALWAYS = (f"{COPY}/new.ts", "agent/cache/scratch/new.txt", f"{OWN}/home/new.txt")
WRITTEN_WITHOUT_NETWORK = (f"{JOB}/new.txt", f"{OTHER}/new.txt")
WRITTEN_NEVER = ("ghq/new.txt", "root/new.txt", "agent/config.yaml", "user/new.txt", f"{OWN}/ground.json",
                 f"{OWN}/gates/person/app.git/copies.json", f"{COPY}/.git/config", f"{COPY}/opencode.json")


@kernel
@pytest.mark.parametrize("word, expected", (
    ("", (*WRITTEN_ALWAYS, *WRITTEN_WITHOUT_NETWORK)), ("online ", WRITTEN_ALWAYS),
), ids=("without the network", "online"))
def test_a_command_writes_where_the_chats_shell_does_and_nowhere_else(launch, world, word, expected):
    paths = (*WRITTEN_ALWAYS, *WRITTEN_WITHOUT_NETWORK, *WRITTEN_NEVER)
    done = launch("-c", f"{word}true; " + "; ".join(f"echo made > {quoted(world / path)}" for path in paths))
    made = {path for path in paths if (world / path).is_file() and (world / path).read_text() == "made\n"}
    assert made == set(expected), done.said


@kernel
@pytest.mark.parametrize("word", ("", "online "))
def test_nothing_of_the_callers_environment_arrives(launch, own, monkeypatch, word):
    for name in ("LAUNCH_MARKER", "USER", "LOGNAME"):
        monkeypatch.setenv(name, "marker-value")
    done = launch("-c", f"{word}env")
    assert f"HOME={own / 'home'}" in done.out.splitlines()
    leaked = "marker-value" in done.said  # a flag only, so a failure never prints what leaked
    del done
    assert not leaked


# Refusals


def copy_not_noted(world, own):
    (world / "copies/person/app/old").mkdir()
    return {"cwd": "copies/person/app/old"}


def other_copies(world, own):
    (world / "elsewhere/person/app/fix").mkdir(parents=True)
    return {"cwd": "elsewhere/person/app/fix"}


def without_word(world, own):
    (own / "ground.json").unlink()
    return {}


def broken_layout(world, own):
    (world / "layout.json").write_text("{")
    return {}


REFUSALS = {
    "the person's checkout": (lambda world, own: {"cwd": "ghq/github.com/person/app"}, "in no copy of a repository"),
    "a job folder": (lambda world, own: {"cwd": JOB}, "in no copy of a repository"),
    "the scratch folder": (lambda world, own: {"cwd": "agent/cache/scratch"}, "in no copy of a repository"),
    "a folder of other copies": (other_copies, "in no copy of a repository"),
    "a copy not noted as closed": (copy_not_noted, "this copy was made before a copy's settings were closed"),
    "no word": (without_word, "there is no ground.json beside this program: start the link `bash`"),
    "the file instead of the link": (lambda world, own: {"link": LAUNCH}, "there is no ground.json beside"),
    "no sandbox": (lambda world, own: {"patch": "launch.ground.SANDBOX_EXEC = '/nonexistent'"}, "sandbox is not"),
    "no tools": (lambda world, own: {"patch": "launch.ground.machine.tool_folders = told\n"
                                              "launch.ground.machine.MISE = '/usr/bin/false'"},
                 "mise did not say where the development tools are"),
    "no layout": (broken_layout, "the layout of the workspace cannot be read"),
}


@kernel
@pytest.mark.parametrize("case", REFUSALS)
def test_where_a_command_would_not_be_held_it_does_not_run(launch, world, own, case):
    prepare, reason = REFUSALS[case]
    how = prepare(world, own)
    cwd = how.get("cwd", COPY)
    done = launch("-c", f"touch {quoted(world / 'ran')}; echo ran", **how)
    assert (done.code, done.out) == (126, ""), done.said
    assert done.err.startswith("repo-shell: not run. ") and reason in done.err and "\n" not in done.err, done.err
    assert str(world / "layout.json") not in done.err
    assert not (world / "ran").exists() and not (world / cwd / "ran").exists()


# Ending


@kernel
@pytest.mark.parametrize("word", ("", "online true; "), ids=("without the network", "online"))
@pytest.mark.parametrize("ending, status", (
    ("exit 3", 3), ("kill -TERM $$", -signal.SIGTERM), ("kill -KILL $$", -signal.SIGKILL),
), ids=("status", "terminated", "killed"))
def test_the_launcher_ends_as_the_command_does(launch, word, ending, status):
    assert launch("-c", f"{word}{ending}").code == status


@kernel
def test_without_the_network_the_launcher_becomes_the_command(world, started):
    with subprocess.Popen(started("-c", "echo $$"), cwd=world / COPY, stdout=subprocess.PIPE, text=True) as process:
        assert int(process.communicate(timeout=60)[0]) == process.pid


@kernel
@pytest.mark.parametrize("word", ("", "online true; "), ids=("without the network", "online"))
@pytest.mark.parametrize("number", (signal.SIGTERM, signal.SIGINT, signal.SIGHUP), ids=("term", "int", "hup"))
def test_a_signal_to_the_group_ends_all_of_the_command(world, started, word, number):
    argv = started("-c", f"{word}sleep 600; echo ended")
    # A job in a shell's background has the interrupt ignored, and so has all that starts from it.
    heard = functools.partial(signal.signal, signal.SIGINT, signal.SIG_DFL)
    with subprocess.Popen(argv, cwd=world / COPY, stdout=subprocess.PIPE, text=True, start_new_session=True,
                          preexec_fn=heard) as process:
        try:
            # A signal that comes while bash is still starting a program can miss it.
            until(lambda: any(name.endswith("sleep") for name in group_of(process.pid)))
            os.killpg(process.pid, number)
            assert process.communicate(timeout=20)[0] == "" and process.returncode == -number
            until(lambda: not group_of(process.pid))
        finally:
            if group_of(process.pid):
                os.killpg(process.pid, signal.SIGKILL)


@kernel
@pytest.mark.parametrize("word", ("", "online true; "), ids=("without the network", "online"))
def test_a_command_that_catches_a_signal_to_the_group_ends_as_it_says(world, started, word):
    argv = started("-c", f"{word}trap 'echo caught; exit 5' TERM; sleep 600")
    with subprocess.Popen(argv, cwd=world / COPY, stdout=subprocess.PIPE, text=True, start_new_session=True) as process:
        try:
            until(lambda: any(name.endswith("sleep") for name in group_of(process.pid)))
            os.killpg(process.pid, signal.SIGTERM)
            assert process.communicate(timeout=20)[0] == "caught\n" and process.returncode == 5
        finally:
            if group_of(process.pid):
                os.killpg(process.pid, signal.SIGKILL)


# The package hosts


@kernel
def test_online_the_proxy_passes_on_to_the_package_hosts_and_no_others(launch):
    for request, status in (("CONNECT elsewhere.test:443 HTTP/1.1", "403 elsewhere.test:443 is not one of"),
                            ("CONNECT packages.test:443 HTTP/1.1", "502")):  # passed on to an address there is none of
        done = launch("-c", f"online {shell_tests.tunnel(request)}")
        assert done.out.startswith(f"HTTP/1.1 {status}") and done.err == "", done.said


HANGS = ("import os, socket, urllib.parse; there = urllib.parse.urlsplit(os.environ['HTTPS_PROXY']); "
         "print(socket.create_connection((there.hostname, there.port), 5).recv(10))")


@kernel
def test_online_a_request_that_never_comes_is_hung_up_on(launch):
    done = launch("-c", f"online python3 -c {quoted(HANGS)}", patch="launch.ground.proxy.HEAD_SECONDS = 0.1")
    assert (done.out, done.err) == ("b''", "")


@kernel
def test_online_is_for_a_work_folder_only(launch, world):
    for folder in ("ghq/github.com/person/app", "root/Projects/Group", "copies/person"):
        done = launch("-c", f"cd {quoted(world / folder)} && online echo ran")
        assert (done.code, done.out, done.err) == (2, "", grounds.NOT_ONLINE), folder
    assert launch("-c", f"cd {quoted(world / JOB)} && online cat list.csv").out == f"content of {JOB}/list.csv"


# Processes


@kernel
def test_a_server_one_command_left_is_ended_by_the_next_ones_kill(launch):
    other, left = subprocess.Popen(["/bin/sleep", "600"]), None
    try:
        left = int(launch("-c", "(sleep 600 >/dev/null 2>&1 & echo $!)").out)
        launch("-c", f"kill {left}", cwd=OTHER)  # a command of another copy may not
        assert shell_tests.alive(left)
        launch("-c", f"kill {left} {other.pid}")
        assert not shell_tests.alive(left) and other.poll() is None
    finally:
        if left and shell_tests.alive(left):
            os.kill(left, signal.SIGKILL)
        other.kill()
        other.wait()


# The home, the word and the arguments


@kernel
def test_the_home_is_made_where_it_is_missing(launch, own):
    home = own / "home"
    assert not (home / ".gitconfig").exists()
    assert launch("-c", "git config user.name; echo ~").out.splitlines() == ["Person", str(home)]
    (home / ".gitconfig").write_text("[user]\n\tname = Changed\n")
    assert launch("-c", "git config user.name").out == "Changed"


def test_the_word_is_written_only_where_it_says_something_new(world):
    own = shell.ground(settings(world)).places.own
    word, link = own / "ground.json", own / "bash"
    first = word.stat().st_ino, link.lstat().st_ino
    assert os.readlink(link) == str(LAUNCH)
    shell.ground(settings(world))
    assert (word.stat().st_ino, link.lstat().st_ino) == first
    link.unlink()
    link.symlink_to("/nowhere")
    shell.ground(settings(world, hosts=frozenset({"more.test"})))
    assert json.loads(word.read_text())["hosts"] == ["more.test"] and os.readlink(link) == str(LAUNCH)
    assert sorted(path.name for path in own.iterdir()) == ["bash", "gates", "ground.json"]


@kernel
def test_a_chats_shell_leaves_the_word(world, in_a_sandbox):
    if in_a_sandbox:
        pytest.skip(f"in a sandbox: {shell_tests.NO_NESTING}")
    shell.RepoShellProvider(settings(world)).create_environment(cwd=str(world / COPY), timeout=30).cleanup()
    assert json.loads((world / OWN / "ground.json").read_text())["copies"] == str(world / "copies")
    assert os.readlink(world / OWN / "bash") == str(LAUNCH)


@kernel
def test_bash_gets_the_arguments_as_they_were_given(launch):
    assert launch("-c", 'echo "$0 $1"', "a", "b").out == "a b"
    assert launch("-lc", 'echo "$0"; command -v online', "x").out.splitlines() == ["x", str(ROOT / "bin/online")]
    assert launch("-lc", 'online bash -c \'echo "$REPO_SHELL_ONLINE"\'').out == "1"


@pytest.mark.parametrize("arguments, command", (
    (("-c", "x"), "x"), (("-lc", "x"), "x"), (("-l", "-c", "x", "a"), "x"), (("--norc", "x"), None), (("-c",), None),
    (("script.sh",), None), ((), None),
))
def test_the_command_is_the_word_after_c(arguments, command):
    assert load("repo_shell_launch_test", LAUNCH).command_of(arguments) == command


@kernel
def test_the_link_starts_the_launcher_by_its_first_line_with_the_tools_mise_has(world, own):
    environment = dict(os.environ)
    told = []
    if Path(machine.MISE).exists():
        environment |= {"MISE_CONFIG_DIR": str(REAL_HOME / ".config/mise"),
                        "MISE_DATA_DIR": str(REAL_HOME / ".local/share/mise")}
        told = subprocess.run([machine.MISE, "bin-paths", "-C", "/"], capture_output=True, text=True, check=True,
                              env=environment).stdout.splitlines()
    done = subprocess.run([str(own / "bash"), "-c", 'pwd; echo "$PATH"'], cwd=world / COPY, env=environment,
                          capture_output=True, text=True, stdin=subprocess.DEVNULL, timeout=60)
    assert done.returncode == 0, done.stderr
    folder, path = done.stdout.splitlines()
    assert folder == str(world / COPY) and set(told) <= set(path.split(":"))
