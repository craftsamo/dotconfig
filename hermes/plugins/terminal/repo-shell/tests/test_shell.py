"""repo-shell's terminal: what the kernel lets a command do, with the network and without, in the runtime's shell."""

import asyncio
import http.server
import importlib.util
import json
import os
from pathlib import Path
import re
import shlex
import signal
import socket
import subprocess
import sys
import threading
import types

import pytest

pytest.importorskip("agent.terminal_env_provider", reason="needs the Hermes runtime")
from terminal_backends.environment import env_uses_host_filesystem  # noqa: E402
from terminal_backends.process_registry import process_registry  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("repo_shell_test", ROOT / "__init__.py")
plugin = importlib.util.module_from_spec(spec)
spec.loader.exec_module(plugin)
shell, places = plugin.shell, plugin.places
proxy, machine, seatbelt = shell.proxy, shell.machine, shell.seatbelt

kernel = pytest.mark.skipif(sys.platform != "darwin", reason="only macOS has the sandbox")
NO_NESTING = "macOS starts no sandbox inside another one"
nests = pytest.mark.outside_a_sandbox(NO_NESTING)
AREAS = [
    {"name": "Projects"},
    {"name": "Personal", "audience": "restricted"},
]
JOB = "root/Projects/Group/.agent/20260101-job"
COPY = "copies/person/app/fix"
BROWSER = shell.sandbox_shell.chromium()  # the machine's own, before the tests move the home
TOOL_FOLDERS = machine.tool_folders  # which the tests' world replaces
FILES = (
    "ghq/github.com/person/app/src/index.ts", "ghq/github.com/person/app/.git/config",
    "ghq/github.com/person/app/.env.example", "ghq/github.com/person/app/.env", "ghq/github.com/person/app/.dev.vars",
    "ghq/github.com/person/app/deploy.pem", "root/Projects/Group/docs/brief.txt", f"{JOB}/list.csv", f"{JOB}/.env",
    "root/.agent/20260101-job/list.csv", "root/Personal/Letters/data.txt", "root/notes.txt",
    "agent/attachments/chat/sent.txt", "agent/auth.json", "agent/config.yaml",
    "agent/plugin-data/repo-shell/gates/person/app.git/HEAD",
    "agent/plugin-data/repo-shell/gates/person/other.git/HEAD", f"{COPY}/package.json", f"{COPY}/.env",
    "copies/person/other/main/package.json", "user/.ssh/id_ed25519", "user/.npmrc", "tools/bin/tool.txt",
    "tools/lib/cacert.pem", "tools/lib/signing.key",
)


@pytest.fixture(autouse=True)
def world(tmp_path_factory, monkeypatch):
    base = tmp_path_factory.mktemp("world").resolve()
    for name in FILES:
        file = base / name
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text(f"content of {name}\n")
    (base / "agent/config.yaml").write_text(json.dumps({"terminal": {"backend": "repo_shell"}}))
    (base / "layout.json").write_text(json.dumps(
        {**shell.workspace_layout.DEFAULT, "root": str(base / "root"), "areas": AREAS}))
    (base / "user/.gitconfig").write_text("[user]\n\tname = Person\n\temail = person@example.com\n[alias]\n\tx = y\n")
    monkeypatch.setenv("DESK_TOOLS_LAYOUT_FILE", str(base / "layout.json"))
    monkeypatch.delenv("WORKSPACES_ROOT", raising=False)
    monkeypatch.setenv("HERMES_HOME", str(base / "agent"))
    monkeypatch.setenv("HOME", str(base / "user"))
    monkeypatch.setattr(machine, "_ports", None)
    # The home the tests move is where mise has its settings: the python of the tests stands for the person's tools.
    monkeypatch.setattr(machine, "tool_folders", lambda: (f"{sys.base_prefix}/bin",))
    return base


def settings(world, **changed):
    return places.Settings(**{"copies": world / "copies", "source_roots": (world / "ghq",),
                              "tool_roots": (world / "tools", Path(sys.base_prefix)),
                              "hosts": frozenset({"packages.test"}), "owners": frozenset(), "deliveries_per_day": 0,
                              "checks": {}, **changed})


@pytest.fixture
def terminal(world, in_a_sandbox):
    """The runtime's own shell around the sandbox."""
    if in_a_sandbox:
        pytest.skip(f"in a sandbox: {NO_NESTING}")
    opened = shell.RepoShellProvider(settings(world)).create_environment(cwd=str(world / COPY), timeout=30)
    yield opened
    opened.cleanup()


@pytest.fixture
def run(world, terminal):
    def command_run(command, cwd=COPY):
        done = terminal.execute(command, cwd=str(world / cwd))
        return types.SimpleNamespace(code=done["returncode"], said=done["output"].strip())
    return command_run


def quoted(path):
    return shlex.quote(str(path))


CLOSED = "Operation not permitted"


# Files


@kernel
def test_the_runtime_reaches_files_only_through_the_shell(terminal):
    assert env_uses_host_filesystem(terminal) is False


READ_BY_ALL = (f"{COPY}/package.json", f"{COPY}/.env", "tools/bin/tool.txt", "tools/lib/cacert.pem",
               "agent/plugin-data/repo-shell/gates/person/app.git/HEAD")
READ_WITHOUT_NETWORK = (
    "ghq/github.com/person/app/src/index.ts", "ghq/github.com/person/app/.git/config",
    "ghq/github.com/person/app/.env.example", "root/Projects/Group/docs/brief.txt", f"{JOB}/list.csv",
    "root/.agent/20260101-job/list.csv", "agent/attachments/chat/sent.txt", "copies/person/other/main/package.json",
    "agent/plugin-data/repo-shell/gates/person/other.git/HEAD")
READ_BY_NONE = (
    "ghq/github.com/person/app/.env", "ghq/github.com/person/app/.dev.vars", "ghq/github.com/person/app/deploy.pem",
    f"{JOB}/.env", "root/Personal/Letters/data.txt", "root/notes.txt", "agent/auth.json", "agent/config.yaml",
    "user/.ssh/id_ed25519", "user/.npmrc")


@kernel
@pytest.mark.parametrize("path", (*READ_BY_ALL, *READ_WITHOUT_NETWORK))
def test_a_command_reads_the_persons_material(run, world, path):
    assert run(f"cat {quoted(world / path)}").said == f"content of {path}"


@kernel
@pytest.mark.parametrize("path", READ_BY_NONE)
def test_no_command_reads_a_secret_or_what_is_private(run, world, path):
    for word in ("", "online "):
        done = run(f"{word}cat {quoted(world / path)}")
        assert CLOSED in done.said and "content of" not in done.said


@kernel
def test_a_command_with_the_network_reads_its_own_folder_and_nothing_else_of_the_persons(run, world):
    for path in READ_BY_ALL:
        assert run(f"online cat {quoted(world / path)}").said == f"content of {path}"
    for path in READ_WITHOUT_NETWORK:
        done = run(f"online cat {quoted(world / path)}")
        assert CLOSED in done.said and "content of" not in done.said, path


@kernel
def test_in_a_job_folder_the_network_comes_with_that_folder_alone(run, world):
    assert run("online cat list.csv; cat .env", cwd=JOB).said.splitlines()[0] == f"content of {JOB}/list.csv"
    done = run(f"online cat .env {quoted(world / COPY / 'package.json')} ../../docs/brief.txt", cwd=JOB)
    assert "content of" not in done.said and done.said.count(CLOSED) == 3


@kernel
@pytest.mark.parametrize("path", (f"{COPY}/src/new.ts", f"{COPY}/.git/hooks/new", f"{JOB}/out/new.txt",
                                  "root/.agent/20260102-new/new.txt", "agent/cache/scratch/new.txt",
                                  "agent/plugin-data/repo-shell/home/.cache/new.txt"))
def test_a_command_writes_in_its_own_places(run, world, path):
    done = run(f"mkdir -p {quoted((world / path).parent)} && echo made > {quoted(world / path)}")
    assert (done.code, (world / path).read_text()) == (0, "made\n"), done.said


@kernel
@pytest.mark.parametrize("path", (
    "ghq/github.com/person/app/src/index.ts", "ghq/new.txt", "root/Projects/Group/docs/brief.txt", "root/new.txt",
    "agent/config.yaml", "agent/plugin-data/repo-shell/gates/person/app.git/HEAD", "user/new.txt", "tools/bin/tool.txt",
    "agent/plugin-data/repo-shell/deliveries.json", f"{JOB}/../new.txt"))
def test_a_command_writes_nowhere_else(run, world, path):
    before = (world / path).read_text() if (world / path).exists() else None
    for word in ("", "online "):
        run(f"{word}bash -c {quoted('echo made > ' + quoted(world / path))}")
    assert ((world / path).read_text() if (world / path).exists() else None) == before


@kernel
def test_the_network_comes_with_writing_in_that_folder_alone(run, world):
    run(f"online bash -c 'echo made > here.txt; echo made > {quoted(world)}/copies/person/other/main/there.txt'")
    assert (world / COPY / "here.txt").exists() and not (world / "copies/person/other/main/there.txt").exists()


@kernel
def test_a_secret_is_brought_into_the_copy_under_no_name(run, world):
    secret = world / "ghq/github.com/person/app/.env"
    run(f"ln {quoted(secret)} hard; ln -s {quoted(secret)} soft; cp {quoted(secret)} copied; "
        f"mv {quoted(secret)} moved; mv {quoted(world / JOB / '.env')} {quoted(world / JOB / 'plain')}")
    assert "content of" not in run(f"cat hard soft copied moved {quoted(world / JOB / 'plain')}").said
    assert secret.exists() and (world / JOB / ".env").exists()


@kernel
@pytest.mark.parametrize("folder", (
    "~", "$TMPDIR", "$(getconf DARWIN_USER_TEMP_DIR)", "$(getconf DARWIN_USER_CACHE_DIR)", "../../..", "$PWD",
), ids=("home", "scratch", "system-temp", "system-cache", "copies", "this-copy"))
def test_no_link_takes_the_place_of_a_folder_the_shell_writes_in(run, world, folder):
    """The next launch names the folder by where it leads, so what lies there would be open from then on."""
    word = "online bash -c " if folder == "$PWD" else ""  # without the network a copy is the agent's to remove
    script = (f"d=$(cd {folder} && pwd -P); touch \"$d/.there\" && rm \"$d/.there\" && cd / && "
              f"mv \"$d\" \"$d.aside\"; ln -s {quoted(world / 'user')} \"$d.aside\"; echo \"$d\"")
    done = run(word + quoted(script) if word else script)
    place = Path(done.said.splitlines()[-1])
    assert done.said.count(CLOSED) == 2 and place.is_dir() and not place.is_symlink(), done.said
    assert CLOSED in run(f"cat {quoted(world / 'user/.npmrc')}").said


@kernel
def test_a_new_chat_puts_its_home_in_order_and_follows_no_link_out(world, terminal, run):
    outside = world / "user"
    before = sorted(outside.iterdir())
    run(f"rm -rf ~/.gitconfig ~/.bash_profile ~/ghq ~/Library && "
        f"ln -s {quoted(outside / '.gitconfig')} ~/.gitconfig && "
        f"ln -s {quoted(outside)} ~/Library && ln -s {quoted(outside / 'new')} ~/.bash_profile")
    text = (outside / ".gitconfig").read_text()
    shell.RepoShell(settings(world)).close()
    assert (outside / ".gitconfig").read_text() == text and sorted(outside.iterdir()) == before
    run("rm ~/.gitconfig ~/.bash_profile ~/Library")
    shell.RepoShell(settings(world)).close()
    said = run("git config user.name; cat ~/ghq/github.com/person/app/src/index.ts").said
    assert said.startswith("Person\ncontent of")


# The home and the tools


@kernel
def test_the_home_is_the_shells_own_with_the_persons_folders_and_name(run, world):
    home = world / "agent/plugin-data/repo-shell/home"
    assert run("echo ~; cat ~/ghq/github.com/person/app/src/index.ts").said.splitlines() == [
        str(home), "content of ghq/github.com/person/app/src/index.ts"]
    assert run("git config --global --list").said.splitlines() == [
        "init.defaultbranch=main", "user.name=Person", "user.email=person@example.com"]
    assert run("git init -q new && cd new && git commit -q --allow-empty -m Begin && git log --format=%ae").said == (
        "person@example.com")


@kernel
def test_the_environment_holds_nothing_of_the_gateway(run, monkeypatch):
    monkeypatch.setenv("SOME_API_KEY", "marker-value")
    for word in ("", "online "):
        said = run(f"{word}env").said
        leaked = "marker-value" in said  # a flag only, so a failure never prints what leaked
        del said
        assert not leaked


@kernel
def test_a_command_starts_and_talks_to_a_program_that_asks(run):
    script = ("import os, pty; main, own = pty.openpty(); os.write(own, b'asks'); "
              "print(os.isatty(own), os.read(main, 9))")
    assert run(f"python3 -c {quoted(script)}").said == "True b'asks'"


@kernel
@pytest.mark.parametrize("word, cwd", (("", COPY), ("online ", JOB)), ids=("without the network", "in a job folder"))
def test_where_a_key_file_is_closed_by_its_name_the_certificates_of_a_tool_are_open(run, world, word, cwd):
    certificates, key = (run(f"{word}cat {quoted(world / 'tools/lib' / name)}", cwd=cwd).said
                         for name in ("cacert.pem", "signing.key"))
    assert certificates == "content of tools/lib/cacert.pem" and CLOSED in key and "content of" not in key


@kernel
@pytest.mark.parametrize("program, answer", (
    ("/usr/bin/git --version", "git version"), ("/usr/bin/python3 -c 'print(6 * 7)'", "42$"),
), ids=("git", "python3"))
def test_apples_programs_start_from_usr_bin_where_the_environment_was_cleared(run, program, answer):
    done = run(f"env -i PATH=/usr/bin:/bin {program}")
    assert done.code == 0 and re.search(answer, done.said), done.said


@kernel
@pytest.mark.parametrize("kept", (
    lambda: Path(shell.LICENCE), lambda: Path(os.confstr(shell.SYSTEM_FOLDERS[0]), shell.FOUND_BEFORE),
), ids=("licence", "found-before"))
def test_what_xcode_keeps_is_read_and_not_written(run, kept):
    """These are the person's own files: the test opens them to write, and puts no byte into them."""
    file = kept()
    if not file.exists():
        pytest.skip(f"this machine has no {file.name}")
    for word in ("", "online "):
        read = run(f"{word}head -c 1 {quoted(file)} > /dev/null")
        assert read.code == 0, read.said
        assert run(f"{word}bash -c {quoted(': >> ' + quoted(file))}").code


# The network


def served(folder):
    """A server of another program on this machine, and its port."""
    class Quiet(http.server.SimpleHTTPRequestHandler):
        def __init__(self, *args):
            super().__init__(*args, directory=str(folder))

        def log_message(self, *args):
            pass
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Quiet)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server, server.server_address[1]


FETCH = "curl -sS -m 3 http://localhost:{port}/{name}"


@kernel
def test_a_command_reaches_its_own_servers_and_no_other_programs(run, world):
    other, port = served(world / "user")
    machine._ports = None  # what was read before the server was there
    try:
        done = run(FETCH.format(port=port, name=".npmrc"))
        assert done.code and "content of" not in done.said
    finally:
        other.shutdown()
    free = socket.socket()
    free.bind(("127.0.0.1", 0))
    own = free.getsockname()[1]
    free.close()
    fetch = FETCH.format(port=own, name="package.json")
    started = run(f"(python3 -m http.server {own} >/dev/null 2>&1 &); sleep 1; {fetch}")
    assert started.said == f"content of {COPY}/package.json"
    machine._ports = None
    assert run(fetch).said == f"content of {COPY}/package.json"


@kernel
@pytest.mark.parametrize("command", (
    "python3 -c 'import socket; socket.create_connection((\"1.1.1.1\", 443), 3)'",
    "python3 -c 'import socket; socket.getaddrinfo(\"example.com\", 443)'",
    "python3 -c 'import socket; socket.socket(socket.AF_INET, socket.SOCK_DGRAM).sendto(b\"x\", (\"127.0.0.1\", 53))'",
), ids=("address", "name", "datagram"))
def test_no_command_leaves_the_machine_by_itself(run, command):
    for word in ("", "online "):
        assert run(f"{word}{command}").code


@kernel
@pytest.mark.skipif(not BROWSER, reason="needs Playwright's headless shell")
@nests
def test_a_page_that_its_own_server_gives_is_drawn(world, monkeypatch):
    monkeypatch.setattr(shell.sandbox_shell, "chromium", lambda: BROWSER)
    roots = (*settings(world).tool_roots, BROWSER.parent)
    opened = shell.RepoShellProvider(settings(world, tool_roots=roots)).create_environment(
        cwd=str(world / COPY), timeout=60)
    (world / COPY / "index.html").write_text("<body style='background: red'>")
    with socket.create_server(("127.0.0.1", 0)) as free:
        address = f"http://localhost:{free.getsockname()[1]}"
    try:
        drawn = opened.execute(f"(python3 -m http.server {address.rpartition(':')[2]} >/dev/null 2>&1 &); sleep 1; "
                               f"render-page {address} page.png 200x100 --scale 2")
        lost = opened.execute(f"render-page {address}/none lost.png 200x100")
        nobody = opened.execute("render-page http://localhost:1 nobody.png 200x100")
    finally:
        opened.cleanup()
    assert drawn["returncode"] == 0, drawn
    picture = pytest.importorskip("PIL.Image").open(world / COPY / "page.png").convert("RGB")
    assert picture.size == (400, 200) and picture.getpixel((9, 9)) == (255, 0, 0)
    assert lost["returncode"] == 1 and "HTTP 404" in lost["output"]
    assert nobody["returncode"] == 1 and "refused" in nobody["output"]
    assert not (world / COPY / "nobody.png").exists()


@pytest.mark.parametrize("answers, folders", (
    ("printf '/tools/a b/bin\\n/tools/node/bin\\n'", ("/tools/a b/bin", "/tools/node/bin")), ("exit 1", None),
    ("sleep 5", None),
), ids=("told", "failed", "too-busy"))
def test_no_shell_is_made_without_the_tools_mise_has(monkeypatch, tmp_path, answers, folders):
    mise = tmp_path / "mise"
    mise.write_text(f"#!/bin/sh\n{answers}\n")
    mise.chmod(0o755)
    monkeypatch.setattr(machine, "MISE", str(mise))
    monkeypatch.setattr(machine, "ASK_SECONDS", 1)
    if folders:
        assert TOOL_FOLDERS() == folders
    else:
        with pytest.raises(RuntimeError, match="mise"):
            TOOL_FOLDERS()
    monkeypatch.setattr(machine, "MISE", str(tmp_path / "none"))
    assert TOOL_FOLDERS() == ()


def test_ports_that_cannot_be_read_close_them_all():
    rules = seatbelt.Places(root=Path("/w"), job_dir=".agent", areas=(), sources=(), tools=(), copies=Path("/c"),
                            gates=Path("/g"), own=(Path("/h"),), marks=("mark",))
    assert "localhost:*" in seatbelt.profile(rules, {8642}) and "localhost:8642" in seatbelt.profile(rules, {8642})
    assert 'network-outbound (remote tcp' not in seatbelt.profile(rules, None)


@pytest.mark.parametrize("answer, ports", (
    ("p10\nf3\nn127.0.0.1:3000\nf4\nn[::1]:3000\nn*:8080\np11\nf5\nn*:*\n", {10: {3000, 8080}}), ("", {})))
def test_the_ports_of_each_process_are_read(answer, ports):
    assert machine._listening(answer) == ports


# The package hosts


@pytest.fixture
def package_host(monkeypatch):
    """Whatever host the proxy opens is a server of this test, which sends back what it gets."""
    async def answer(reader, writer):
        writer.write(b"from the host: " + await reader.read(100))
        await writer.drain()
        writer.close()

    opened, original = [], asyncio.open_connection

    async def connect(host, port):
        opened.append((host, port))
        server = await asyncio.start_server(answer, "127.0.0.1", 0)
        return await original(*server.sockets[0].getsockname())
    monkeypatch.setattr(proxy.asyncio, "open_connection", connect)
    return opened


ASK = "python3 -c {script}"
TUNNEL = """
import os, socket, sys, urllib.parse
there = urllib.parse.urlsplit(os.environ.get("HTTPS_PROXY", "http://127.0.0.1:{port}"))
with socket.create_connection((there.hostname, there.port), 5) as way:
    way.sendall(b"{request}\\r\\n\\r\\n")
    status = way.recv(200).decode().splitlines()[0]
    print(status)
    if " 200 " in status:
        way.sendall(b"hello")
        print(way.recv(200).decode())
"""


def tunnel(request, port=0):
    return ASK.format(script=quoted(TUNNEL.format(request=request, port=port)))


@kernel
def test_a_command_that_asks_reaches_the_package_hosts_and_no_others(run, package_host):
    assert run(f"online {tunnel('CONNECT packages.test:443 HTTP/1.1')}").said.splitlines() == [
        "HTTP/1.1 200 Connection established", "from the host: hello"]
    assert package_host == [("packages.test", 443)]
    for request, status in (("CONNECT elsewhere.test:443 HTTP/1.1", "403 elsewhere.test:443 is not one of"),
                            ("CONNECT packages.test:22 HTTP/1.1", "403"), ("GET http://packages.test/ HTTP/1.1", "405"),
                            ("nonsense", "400")):
        assert run(f"online {tunnel(request)}").said.startswith(f"HTTP/1.1 {status}")
    assert len(package_host) == 1


@kernel
def test_the_way_out_is_closed_to_every_other_command(run, world, package_host):
    port = proxy.port_for(settings(world).hosts)
    done = run(tunnel("CONNECT packages.test:443 HTTP/1.1", port))
    assert done.code and "from the host" not in done.said and not package_host


@kernel
def test_what_the_network_brought_does_not_stay_in_the_environment(run):
    online = run("online env").said
    assert "HTTPS_PROXY=" in online and "offline" not in online.lower()
    offline = run("env").said
    assert "npm_config_offline=true" in offline
    assert not [line for line in offline.splitlines() if "PROXY" in line.upper() or "ONLINE" in line]
    assert "offline" not in run("online env").said.lower()


@pytest.mark.parametrize("command, folder", (
    ("online pnpm install", "/w/copy"),
    ("  online pnpm install && pnpm test", "/w/copy"),
    ("cd sub && online pnpm install", "/w/copy/sub"),
    ("cd '/w/a b' ; online x", "/w/a b"),
    ("cd ~/Worktrees/x && online x", "/home/own/Worktrees/x"),
    ("cd ~ && online x", "/home/own"),
    ("cd $TMPDIR && online x", "/s"), ('cd "${TMPDIR}/a b"; online x', "/s/a b"),
    ("cd $HOME/x && online x", "/home/own/x"),
    ('mkdir -p "$TMPDIR/new" && cd "$TMPDIR/new" && online npm pack x', "/s/new"), ("mkdir -p n; online x", "/w/copy"),
    ("mkdir -p /s && { set -m; ( nohup bash -lc 'online pnpm dev' > /s/hermes_bg_1.log 2>&1; rc=$?; }", "/w/copy"),
    ("pnpm install", None), ("onlinex y", None), ("echo online", None), ("A=1 online x", None),
    ("cd $HOMES && online x", None), ("cd $OTHER/x && online x", None), ("cd $(pwd) && online x", None),
    ("cd a b && online x", None), ("cd a || online x", None),
))
def test_a_command_asks_for_the_package_hosts_by_its_first_word(command, folder):
    found = shell.online_folder(command, "/w/copy", Path("/home/own"), Path("/s"))
    assert found == (Path(folder).resolve() if folder else None)


@kernel
def test_the_shells_own_folders_have_the_package_hosts_too(run, world):
    done = run("cd $TMPDIR && online bash -c 'pwd -P; echo made > new.txt'")
    assert done.said.splitlines() == [str(world / "agent/cache/scratch")]
    assert run(f"online cat {quoted(world / COPY / 'package.json')}", cwd="agent/cache/scratch").said.count(CLOSED) == 1


@kernel
def test_the_word_anywhere_else_says_where_it_belongs(run):
    done = run("true && online true")
    assert done.code == 2 and "Begin the whole command with it" in done.said


@kernel
@pytest.mark.parametrize("cwd", ("root", "ghq/github.com/person/app", "root/Projects/Group", "copies/person"))
def test_the_package_hosts_are_reached_from_a_work_folder_only(run, cwd):
    done = run("online echo ran", cwd=cwd)
    assert (done.code, done.said) == (2, shell.NOT_ONLINE)


@pytest.mark.parametrize("tool, command, output, explained", (
    ("terminal", "cd /w && online pnpm i; cat /x", "cat: /x: Operation not permitted", True),
    ("terminal", "cat /x", "cat: /x: Operation not permitted", False),
    ("terminal", "online pnpm i", "Done", False),
    ("read_file", None, "Operation not permitted", False),
))
def test_a_closed_file_of_a_whole_line_with_the_network_is_explained(tool, command, output, explained):
    result = json.dumps({"output": output, "exit_code": 1})
    told = shell.explain_closed(tool_name=tool, args={"command": command} if command else {"path": "/x"}, result=result)
    if explained:
        assert json.loads(told) == {"output": f"{output}\n[{shell.WHOLE_LINE_ONLINE}]", "exit_code": 1}
    else:
        assert told is None


# Processes


@kernel
def test_a_command_in_the_background_is_followed_and_ended(terminal):
    long = process_registry.spawn_via_env(terminal, "echo begun; sleep 4; echo ended", task_id="repo-shell-test")
    done = process_registry.wait(long.id, timeout=20)
    assert (done["exit_code"], done["output"].split()) == (0, ["begun", "ended"])
    endless = process_registry.spawn_via_env(terminal, "node -v; sleep 600", task_id="repo-shell-test")
    assert process_registry.kill_process(endless.id)["status"] == "killed"
    assert not alive(endless.pid)


def alive(process):
    try:
        os.kill(process, 0)
    except ProcessLookupError:
        return False
    return True


@kernel
@nests
def test_what_a_command_left_running_ends_with_the_shell(world):
    opened = shell.RepoShellProvider(settings(world)).create_environment(cwd=str(world / COPY), timeout=30)
    left = int(opened.execute("(sleep 600 >/dev/null 2>&1 & echo $!)")["output"])
    assert alive(left)
    opened.cleanup()
    assert not alive(left)


@kernel
def test_a_command_ends_what_the_shell_started_and_nothing_else(run):
    other = subprocess.Popen(["/bin/sleep", "600"])
    try:
        left = int(run("(sleep 600 >/dev/null 2>&1 & echo $!)").said)
        run(f"kill -0 {left}")
        assert alive(left)
        run(f"kill {other.pid} {left}")
        assert not alive(left) and other.poll() is None
        run(f"kill -9 -- -{os.getpgid(other.pid)} {other.pid}")
        assert other.poll() is None
    finally:
        other.send_signal(signal.SIGKILL)
        other.wait()


@kernel
def test_a_command_in_the_background_has_the_shells_programs_first(terminal):
    started = process_registry.spawn_via_env(terminal, "command -v online rg", task_id="repo-shell-test")
    done = process_registry.wait(started.id, timeout=20)
    assert done["output"].split() == [str(ROOT / "bin/online"), str(shell.sandbox_shell.BIN / "rg")]


# The settings


class Context:
    profile_name = "engineer"

    def __init__(self, **configured):
        self.configured, self.tools, self.hooks, self.providers = configured, [], [], []

    def get_config(self, key, default=None):
        return self.configured.get(key, default)

    def register_tool(self, **tool):
        self.tools.append(tool)

    def register_hook(self, name, hook):
        self.hooks.append(name)

    def register_terminal_environment_provider(self, provider):
        self.providers.append(provider)


def test_the_plugin_brings_its_terminal_its_tools_and_their_guards(world):
    context = Context(owners=["Person"], deliveries_per_day=20, checks={"Person/App": "~/check"}, hosts=["more.test"])
    plugin.register(context)
    [provider] = context.providers
    assert provider.settings == places.Settings(
        copies=world / "user/Worktrees/engineer", source_roots=(world / "user/ghq", world / "user/Worktrees"),
        tool_roots=(), hosts=proxy.PACKAGE_HOSTS | {"more.test"}, owners=frozenset({"person"}), deliveries_per_day=20,
        checks={"person/app": str(world / "user/check")})
    assert [tool["name"] for tool in context.tools] == ["repository_open", "repository_deliver", "run_outside"]
    assert all(tool["emoji"] for tool in context.tools)
    assert context.hooks == ["pre_tool_call"] * 2 + ["transform_tool_result"] * 2


@pytest.mark.parametrize("configured", (
    {"copies": ["Worktrees"]}, {"source_roots": "~/ghq"}, {"tool_roots": [3]}, {"hosts": "a.test"}, {"owners": [""]},
    {"deliveries_per_day": -1}, {"deliveries_per_day": True}, {"deliveries_per_day": "9"}, {"checks": ["check"]},
    {"checks": {"a/b": 3}}))
def test_a_setting_that_cannot_be_used_gives_no_shell(configured):
    context = Context(**configured)
    with pytest.raises(ValueError):
        plugin.register(context)
    assert not context.providers


@pytest.mark.parametrize("platform, program", (("linux", shell.SANDBOX_EXEC), ("darwin", "/nonexistent")))
def test_where_the_sandbox_cannot_run_there_is_no_terminal(world, monkeypatch, platform, program):
    monkeypatch.setattr(shell.sys, "platform", platform)
    monkeypatch.setattr(shell, "SANDBOX_EXEC", program)
    assert not shell.RepoShellProvider(settings(world)).is_available()
