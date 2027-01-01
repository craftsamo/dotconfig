"""job-shell: what the kernel lets an agent's shell do, what its profile and provider say, and its renderer."""

import importlib.util
import json
import os
from pathlib import Path
import re
import shlex
import shutil
import socket
import struct
import subprocess
import sys
import types
import uuid
import wave
import zlib

import pytest

pytest.importorskip("agent.terminal_env_provider", reason="needs the Hermes runtime")
from agent.terminal_env_provider import HostLaunch  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("job_shell_test", ROOT / "__init__.py")
plugin = importlib.util.module_from_spec(spec)
spec.loader.exec_module(plugin)
seatbelt, sandbox_shell = plugin.seatbelt, plugin.sandbox_shell

RENDER = sandbox_shell.BIN / "render-page"
# Both are read before a test moves HOME, which is where Playwright keeps its browsers.
BROWSER = sandbox_shell.chromium()
BROWSER_CACHE = str(Path(sandbox_shell.CHROMIUM_CACHE).expanduser())
MACOS = sys.platform == "darwin"
kernel = pytest.mark.skipif(not MACOS, reason="only macOS has the sandbox")
needs_browser = pytest.mark.skipif(BROWSER is None, reason="needs Playwright's headless Chromium")
needs_ripgrep = pytest.mark.skipif(not Path("/opt/homebrew/bin/rg").is_file(), reason="needs Homebrew's ripgrep")
NO_NESTING = "macOS starts no sandbox inside another one"
nests = pytest.mark.outside_a_sandbox(NO_NESTING)
# For the tests that start no sandbox: a shell that closes lists the processes to end.
lists_processes = pytest.mark.outside_a_sandbox("ps, which a closing shell lists processes with, starts in none")

AREAS = [
    {"name": "Projects"},
    {"name": "Personal", "audience": "restricted"},
]
JOB = ".agent/20260101-job"
GROUP_JOB = "Projects/Group/.agent/20260101-job"
ROOT_FILES = (
    f"{JOB}/brief.txt",
    f"{GROUP_JOB}/brief.txt",
    "Projects/Group/assets/logo.txt",
    "Projects/Group/.env",
    "Projects/Group/key.pem",
    "Projects/Group/repo/.git/config",
    "Personal/Letters/data.txt",
    "Personal/Shared/art.txt",
    ".registry/people.csv",
    "notes.txt",
)
HOME_FILES = ("cache/images/pic.txt", "image_cache/old.txt", "audio_cache/voice.txt", "video_cache/clip.txt",
              "images/upload.txt", "attachments/chat/sent.txt", "youtube-downloads/talk.txt", "auth.json")
SET_BY_PLUGIN = {"HOME", "USER", "LOGNAME", "SHELL", "LANG", "PATH", "SHELL_PROGRAMS", "BASH_ENV", "TMPDIR",
                 "XDG_CACHE_HOME", "DIRHELPER_USER_DIR_SUFFIX", "PYTHONDONTWRITEBYTECODE", "MAGICK_CONFIGURE_PATH",
                 "SHELL_CHROMIUM", "SHELL_PASSED_OVER", "JOB_SHELL_PYTHON", "JOB_SHELL_SPEECH_MODELS",
                 "JOB_SHELL_LIBRARIES"}
ADDED_BY_BASH = {"PWD", "SHLVL", "_"}
PAGE = "<!doctype html><meta charset=utf-8><body><p>drawn</p>"
RED_SVG = ('<svg xmlns="http://www.w3.org/2000/svg" width="100" height="50">'
           '<rect width="100" height="50" fill="#ff0000"/></svg>')


def filled(folder, names):
    """``names`` made below ``folder``, each file holding its own name."""
    for name in names:
        file = folder / name
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text(f"content of {name}\n")


@pytest.fixture(autouse=True)
def workspace(tmp_path_factory, monkeypatch):
    base = tmp_path_factory.mktemp("workspace").resolve()
    root, home, outside = base / "root", base / "home", base / "outside"
    filled(root, ROOT_FILES)
    filled(home, HOME_FILES)
    filled(outside, ("secret.txt",))
    (root / "Projects/Bare").mkdir()
    (base / "user").mkdir()
    layout = base / "layout.json"
    layout.write_text(json.dumps({**plugin.workspace_layout.DEFAULT, "root": str(root), "areas": AREAS}))
    monkeypatch.setenv("DESK_TOOLS_LAYOUT_FILE", str(layout))
    monkeypatch.delenv("WORKSPACES_ROOT", raising=False)
    monkeypatch.setenv("HERMES_HOME", str(home))
    monkeypatch.setenv("HERMES_LOCAL", str(base / "local"))
    monkeypatch.setenv("HOME", str(base / "user"))
    filled(base / "local",
           ("speech-to-text/kana/model.txt", "page-libraries/node_modules/gsap/gsap.txt", "tts/voice.txt"))
    return types.SimpleNamespace(base=base, root=root, home=home, outside=outside)


def launch_at(root):
    return HostLaunch(cwd=str(root), kind="command", secret_handoff=False)


@pytest.fixture
def run(workspace, in_a_sandbox):
    """Runs one command as the runtime does: under the prefix of its own launch."""
    if in_a_sandbox:
        pytest.skip(f"in a sandbox: {NO_NESTING}")
    shell = plugin.JobShell([str(workspace.root / "Personal/Shared")])

    def command_run(command):
        return subprocess.run(
            [*shell.prefix(launch_at(workspace.root)), "/bin/bash", "-c",
             shell.prepare(command, str(workspace.root))],
            cwd=workspace.root, capture_output=True, text=True, timeout=60)

    yield command_run
    shell.close()


def quoted(path):
    return shlex.quote(str(path))


def refused(done):
    """Whether the kernel, not some other failure, stopped the command before it gave anything."""
    return done.returncode != 0 and done.stdout == "" and "Operation not permitted" in done.stderr


def content(path):
    return path.read_text() if path.exists() else None


@kernel
def test_macos_runs_the_kernel_tests():
    assert plugin.JobShellProvider([]).is_available(), f"{plugin.SANDBOX_EXEC} is missing"


@kernel
@pytest.mark.parametrize("path", (
    "root/Projects/Group/assets/logo.txt",
    f"root/{JOB}/brief.txt",
    "root/Personal/Shared/art.txt",
    "home/cache/images/pic.txt",
    "home/image_cache/old.txt",
    "home/audio_cache/voice.txt",
    "home/video_cache/clip.txt",
    "home/images/upload.txt",
    "home/attachments/chat/sent.txt",
    "home/youtube-downloads/talk.txt",
    "local/speech-to-text/kana/model.txt",
    "local/page-libraries/node_modules/gsap/gsap.txt",
))
def test_what_the_shell_may_read(run, workspace, path):
    done = run(f"cat {quoted(workspace.base / path)}")
    assert done.returncode == 0, done.stderr
    assert done.stdout == (workspace.base / path).read_text()


@kernel
def test_the_root_is_listed_and_is_the_working_directory(run, workspace):
    done = run("pwd && ls -A")
    assert done.returncode == 0, done.stderr
    where, *names = done.stdout.splitlines()
    assert where == str(workspace.root)
    assert set(names) == {".agent", ".registry", "Personal", "Projects", "notes.txt"}


@kernel
@pytest.mark.parametrize("job", (
    ".agent/20260102-new",
    "Projects/Group/.agent/20260102-new",
    "Projects/Bare/.agent/20260102-new",
), ids=("root", "group", "group-without-agent"))
def test_a_new_job_folder_is_made_and_its_files_change(run, workspace, job):
    done = run(f"set -e\nmkdir -p {job}\necho one > {job}/a\necho two >> {job}/a\n"
               f"mv {job}/a {job}/b\ncat {job}/b\nrm {job}/b")
    assert done.returncode == 0, done.stderr
    assert done.stdout == "one\ntwo\n"
    assert list((workspace.root / job).iterdir()) == []


@kernel
@pytest.mark.parametrize("command, output", (
    ('echo kept > "$TMPDIR/a" && cat "$TMPDIR/a"', "kept\n"),
    ("echo piped | cat", "piped\n"),
    ("cat <<EOF\nhere\nEOF", "here\n"),
    ("(sleep 0.1; echo child) & wait", "child\n"),
    ("/usr/bin/true", ""),
), ids=("scratch", "pipe", "here-document", "background-child", "system-program"))
def test_ordinary_shell_work_runs(run, command, output):
    done = run(command)
    assert (done.returncode, done.stdout) == (0, output), done.stderr


@kernel
@needs_ripgrep
@pytest.mark.parametrize("start", (".", "Projects/Group/assets"), ids=("at-the-root", "in-a-folder"))
@pytest.mark.parametrize("words", ("--hidden", "--hidden -g '*' --", "-uuu --sortr=modified -g '*'"),
                         ids=("plain", "every-name", "newest-first"))
def test_a_search_of_the_whole_workspace_passes_over_what_is_closed(run, workspace, start, words):
    """ripgrep ends with an error, and the runtime's file search with no result, at the first folder it may not list."""
    done = run(f"cd {start} && rg --files {words} {quoted(workspace.root)}")
    assert (done.returncode, done.stderr) == (0, "")
    found = {str(Path(line).relative_to(workspace.root)) for line in done.stdout.splitlines()}
    assert {"Projects/Group/assets/logo.txt", f"{JOB}/brief.txt", "notes.txt"} <= found
    assert not {part for name in found for part in name.split("/")} & {"Personal", ".registry", ".git"}


@kernel
@needs_ripgrep
def test_ripgrep_gets_the_words_of_a_search_as_they_are(run, workspace):
    (workspace.root / JOB / "odd name.txt").write_text("a * b\n-- c\n")
    done = run(f"cd {JOB} && rg -F 'a * b' 'odd name.txt' && rg -c -e '--' -- 'odd name.txt'")
    assert (done.returncode, done.stdout) == (0, "a * b\n1\n"), done.stderr


@kernel
@needs_ripgrep
def test_a_folder_opened_inside_a_closed_area_is_searched(run, workspace):
    done = run(f"rg --files {quoted(workspace.root / 'Personal/Shared')}")
    assert (done.returncode, done.stderr) == (0, "")
    assert done.stdout.splitlines() == [str(workspace.root / "Personal/Shared/art.txt")]


@kernel
@pytest.mark.skipif(not Path("/opt/homebrew/bin/montage").is_file(), reason="needs Homebrew's ImageMagick")
def test_a_sheet_is_labelled_where_no_font_is_named(run, workspace):
    """Without a default font ImageMagick refuses every label."""
    done = run(f"cd {JOB} && magick -size 40x40 xc:red a.png && montage -label '見本 %f' a.png -geometry +4+4 sheet.png")
    assert (done.returncode, done.stderr) == (0, "")
    assert (workspace.root / JOB / "sheet.png").is_file()


@kernel
def test_what_is_only_passing_goes_into_the_scratch_folder_of_the_home(run, workspace):
    scratch = workspace.home / "cache" / "scratch"
    done = run(f'test "$TMPDIR" = {quoted(scratch)} && echo a > {quoted(scratch / "a.txt")} && cat "$TMPDIR/a.txt"')
    assert (done.returncode, done.stdout) == (0, "a\n"), done.stderr
    assert refused(run(f"echo a > {quoted(workspace.home / 'cache/images/new.txt')}"))


@kernel
@pytest.mark.skipif(plugin.python() is None, reason="needs an environment with Pillow and numpy")
def test_python3_has_pillow_and_numpy_and_stays_inside(run, workspace):
    program = "import numpy, PIL.Image; PIL.Image.fromarray(numpy.zeros((2, 3), 'uint8')).save('a.png')"
    done = run(f'cd {JOB} && python3 -I -c "{program}"')
    assert (done.returncode, done.stderr) == (0, "")
    assert (workspace.root / JOB / "a.png").is_file()
    assert "Operation not permitted" in run(f"python3 -c \"open({str(workspace.outside / 'secret.txt')!r})\"").stderr


@kernel
@pytest.mark.skipif(plugin.python() is None or importlib.util.find_spec("faster_whisper") is None,
                    reason="needs the environment's recognition")
def test_a_recording_is_heard_inside_the_sandbox(run, workspace):
    with wave.open(str(workspace.root / JOB / "quiet.wav"), "wb") as file:
        file.setparams((1, 2, 16000, 0, "NONE", ""))
        file.writeframes(b"\0\0" * 16000)
    done = run(f"transcribe --kana {JOB}/quiet.wav")
    assert (done.returncode, done.stdout) == (0, "") and "no speech was heard" in done.stderr
    assert "is not installed on this machine" in run(f"transcribe {JOB}/quiet.wav").stderr


@kernel
def test_python3_is_the_systems_where_the_environment_lacks_them(run, monkeypatch):
    monkeypatch.setattr(plugin, "python", lambda: None)
    done = run("python3 -c 'import sys; print(sys.prefix)'")
    assert done.returncode == 0 and done.stdout.startswith("/opt/homebrew/"), done.stderr


@kernel
@pytest.mark.parametrize("path", (
    "root/Personal/Letters/data.txt",
    "root/.registry/people.csv",
    "root/notes.txt",
    "outside/secret.txt",
    "home/auth.json",
    "local/tts/voice.txt",
    "root/Projects/Group/.env",
    "root/Projects/Group/key.pem",
    "root/Projects/Group/repo/.git/config",
    "root/personal/letters/data.txt",
    "root/Projects/Group/.ENV",
    "root/Projects/Group/KEY.PEM",
))
def test_reading_is_refused(run, workspace, path):
    file = workspace.base / path
    assert file.is_file()
    assert refused(run(f"cat {quoted(file)}"))


@kernel
def test_a_link_in_a_job_folder_does_not_open_where_it_leads(run, workspace):
    done = run(f"ln -s {quoted(workspace.outside / 'secret.txt')} {JOB}/link && cat {JOB}/link")
    assert (workspace.root / JOB / "link").is_symlink()
    assert refused(done)


@kernel
@pytest.mark.parametrize("folder", ("$TMPDIR", "$(getconf DARWIN_USER_CACHE_DIR)"), ids=("scratch", "system-cache"))
def test_no_link_takes_the_place_of_a_folder_the_shell_writes_in(run, workspace, folder):
    """The next launch names the folder by where it leads, so what lies there would be open from then on."""
    done = run(f"d={folder}; d=${{d%/}}; touch \"$d/.there\" && rm \"$d/.there\" && cd / && mv \"$d\" \"$d.aside\"; "
               f"ln -s {quoted(workspace.outside)} \"$d.aside\"; echo \"$d\"")
    place = Path(done.stdout.strip())
    assert done.stderr.count("Operation not permitted") == 2 and place.is_dir() and not place.is_symlink()
    assert refused(run(f"cat {quoted(workspace.outside / 'secret.txt')}"))


@kernel
def test_the_data_volume_path_opens_nothing_more(run, workspace):
    secret = workspace.outside / "secret.txt"
    spelled = Path("/System/Volumes/Data") / secret.relative_to("/")
    assert spelled.samefile(secret)
    assert refused(run(f"cat {quoted(spelled)}"))


@kernel
@pytest.mark.parametrize("path", (
    "outside/secret.txt",
    "root/Projects/Group/.env",
    "root/Projects/Group/assets/logo.txt",
))
def test_no_hard_link_brings_a_file_into_a_job_folder(run, workspace, path):
    assert refused(run(f"ln {quoted(workspace.base / path)} {JOB}/hard"))
    assert not os.path.lexists(workspace.root / JOB / "hard")
    assert (workspace.base / path).stat().st_nlink == 1


@kernel
@pytest.mark.parametrize("path", (
    "root/new.txt",
    "root/notes.txt",
    "root/Projects/Group/assets/new.txt",
    "root/Projects/Group/assets/logo.txt",
    "root/Projects/Group/new.txt",
    "outside/new.txt",
    "outside/secret.txt",
    "root/Personal/Shared/new.txt",
    "root/Personal/Shared/art.txt",
))
def test_writing_outside_a_job_folder_is_refused(run, workspace, path):
    file = workspace.base / path
    before = content(file)
    assert refused(run(f"echo changed > {quoted(file)}"))
    assert content(file) == before


@kernel
def test_writing_through_a_link_that_leaves_the_job_folder_is_refused(run, workspace):
    file = workspace.outside / "new.txt"
    done = run(f"ln -s {quoted(file)} {JOB}/link && echo changed > {JOB}/link")
    assert (workspace.root / JOB / "link").is_symlink()
    assert refused(done)
    assert not file.exists()


@kernel
@pytest.mark.parametrize("command", (
    "echo x > {folder}/job-shell-test-{number}",
    "mkdir {folder}/sh-thd-{number}",
    "ln -s /etc/hosts {folder}/sh-thd-{number}",
), ids=("another-name", "folder", "link"))
def test_beside_the_systems_temporary_files_bash_keeps_a_here_document_and_nothing_else(run, command):
    number = uuid.uuid4().int
    done = run(command.format(folder=seatbelt.BASH_FOLDER, number=number))
    assert done.returncode != 0 and "Operation not permitted" in done.stderr
    assert not list(Path(seatbelt.BASH_FOLDER).glob(f"*{number}"))


@kernel
@pytest.mark.parametrize("agent, other", (
    (".agent", "Projects/Group/.agent"),
    ("Projects/Group/.agent", ".agent"),
), ids=("root", "group"))
@pytest.mark.parametrize("command, brief_stays", (
    ("rm -rf {agent}/20260101-job", False),
    ("rm -rf {agent}", False),
    ("mv {agent}/20260101-job {agent}/20260102-renamed", True),
    ("mv {agent} {other}/20260101-job/moved", True),
), ids=("remove-job", "remove-agent", "rename-job", "move-agent"))
def test_a_job_folder_and_the_agent_folder_stay(run, workspace, agent, other, command, brief_stays):
    done = run(command.format(agent=agent, other=other))
    assert done.returncode != 0 and "Operation not permitted" in done.stderr
    job = workspace.root / agent / "20260101-job"
    assert job.is_dir()
    assert (job / "brief.txt").exists() is brief_stays


@kernel
@pytest.mark.parametrize("path", (
    ".agent/loose.md",
    "Projects/Group/.agent/loose.md",
    "Projects/Bare/.agent",
), ids=("in-root-agent", "in-group-agent", "named-agent"))
def test_no_file_is_made_beside_or_in_place_of_job_folders(run, workspace, path):
    done = run(f"echo x > {path}")
    assert done.returncode != 0 and not (workspace.root / path).exists()


@kernel
@pytest.mark.parametrize("secret, renamed, then", (
    (".env", "mv .env plain", "plain"),
    ("key.pem", "mv key.pem key.txt", "key.txt"),
    ("repo/.git/config", "mv repo/.git repo/dotgit", "repo/dotgit/config"),
), ids=("env", "key", "git"))
def test_a_secret_in_a_job_folder_stays_closed_under_another_name(run, workspace, secret, renamed, then):
    filled(workspace.root / JOB, (secret,))
    done = run(f"cd {JOB} && {renamed} && cat {then}")
    assert "content of" not in done.stdout


@kernel
def test_no_connection_leaves_the_shell(run):
    with socket.create_server(("127.0.0.1", 0)) as listener:
        command = f"exec 3<>/dev/tcp/127.0.0.1/{listener.getsockname()[1]}"
        assert subprocess.run(["/bin/bash", "-c", command], capture_output=True, timeout=60).returncode == 0
        listener.accept()[0].close()
        assert refused(run(command))
        listener.setblocking(False)
        with pytest.raises(BlockingIOError):
            listener.accept()


@kernel
def test_no_unix_socket_is_bound_outside_the_scratch_folder(run, workspace):
    # A relative name: a socket's path holds about a hundred characters, fewer than a temporary folder's.
    command = f"cd {JOB} && {{ /usr/bin/nc -lU s & sleep 1; kill $! 2>/dev/null; wait; }}; test -S s"
    listened = workspace.root / JOB / "s"
    outside = subprocess.run(["/bin/bash", "-c", command], cwd=workspace.root, capture_output=True, timeout=60)
    assert outside.returncode == 0 and listened.is_socket()
    listened.unlink()
    assert refused(run(command))
    assert not listened.exists()


@kernel
def test_launchctl_does_not_start(run):
    assert refused(run("/bin/launchctl list"))


@kernel
def test_a_process_outside_is_seen_and_cannot_be_ended(run):
    child = subprocess.Popen(["/bin/sleep", "60"])
    try:
        assert run(f"kill -0 {child.pid}").returncode == 0  # how the runtime asks after one in the background
        assert refused(run(f"kill {child.pid}")) and refused(run(f"kill -9 {child.pid}"))
        assert child.poll() is None
    finally:
        child.kill()
        child.wait()


@kernel
def test_the_keychain_gives_nothing(run):
    command = "/usr/bin/security list-keychains"
    outside = subprocess.run(command.split(), capture_output=True, text=True, timeout=60)
    assert outside.returncode == 0 and ".keychain" in outside.stdout
    done = run(command)
    assert done.returncode != 0 and done.stdout == ""


@kernel
def test_the_clipboard_gives_nothing(run):
    done = run("/usr/bin/pbpaste")
    # Only the length is kept, so a failure never prints what the clipboard holds.
    status, length = done.returncode, len(done.stdout)
    del done
    assert status != 0 and length == 0


@kernel
def test_no_apple_event_is_sent(run):
    # AppleScript answers an application's own name by itself; the startup disk's name takes an event to Finder.
    done = run("""/usr/bin/osascript -e 'tell application "Finder" to get name of startup disk'""")
    assert done.returncode != 0 and done.stdout == ""


@kernel
def test_the_environment_holds_nothing_of_the_gateway(run, monkeypatch):
    monkeypatch.setenv("JOB_SHELL_TEST_MARKER", "marker-value")
    done = run("env")
    assert done.returncode == 0, done.stderr
    # Names and a flag only, so a failure never prints what leaked.
    leaked = "marker-value" in done.stdout
    names = {line.partition("=")[0] for line in done.stdout.splitlines()}
    del done
    assert not leaked
    assert names == SET_BY_PLUGIN | ADDED_BY_BASH


def profile_places(**changed):
    root = Path("/srv/ws")
    return seatbelt.Places(**{"root": root, "job_dir": ".agent", "areas": (root / "Projects",), "reads": (),
                              "scratch": Path("/srv/scratch"), "cache": Path("/srv/cache"),
                              "mark": "ai.hermes.job-shell-test", **changed})


@pytest.mark.parametrize("changed", (
    {"root": Path('/srv/a"b')},
    {"areas": (Path('/srv/ws/a"b'),)},
    {"reads": (Path('/srv/a"b'),)},
    {"scratch": Path('/srv/a"b')},
    {"cache": Path('/srv/a"b')},
), ids=("root", "area", "read", "scratch", "cache"))
def test_a_path_with_a_quote_is_refused(changed):
    with pytest.raises(ValueError, match="a sandbox profile cannot"):
        seatbelt.profile(profile_places(**changed))


def test_the_profile_denies_everything_first():
    assert seatbelt.profile(profile_places()).startswith("(version 1)\n(deny default)\n")


@pytest.mark.parametrize("path, inside", (
    pytest.param(f"{JOB}/f", True, id="root-job"),
    pytest.param(f"{JOB}/sub/deep/f", True, id="root-job-deep"),
    pytest.param(f"{GROUP_JOB}/f", True, id="group-job"),
    pytest.param(f"{GROUP_JOB}/sub/.agent/f", True, id="group-job-deep"),
    pytest.param("f", False, id="at-root"),
    pytest.param(".agents/job/f", False, id="look-alike"),
    pytest.param("Projects/f", False, id="in-area"),
    pytest.param("Projects/Group/f", False, id="in-group"),
    pytest.param("Projects/.agent/job/f", False, id="area-agent"),
    pytest.param("Projects/Group/x/.agent/job/f", False, id="deeper-agent"),
    pytest.param("Personal/Group/.agent/job/f", False, id="sensitive-area"),
    pytest.param("Personal/.agent/job/f", False, id="sensitive-area-agent"),
    pytest.param("Other/Group/.agent/job/f", False, id="no-area"),
    pytest.param("../elsewhere/.agent/job/f", False, id="outside-root"),
    pytest.param(".agent/f", False, id="in-root-agent"),
    pytest.param("Projects/Group/.agent/f", False, id="in-group-agent"),
    pytest.param("Projects/Group/.agent", False, id="named-agent"),
))
def test_what_the_profile_writes_agrees_with_the_layout(workspace, path, inside):
    written, _ = seatbelt._job_patterns(plugin.places((), workspace.base / "scratch", "mark"))
    file = Path(os.path.normpath(workspace.root / path))
    assert plugin.workspace_layout.load().in_job_folder(file) is inside
    assert bool(re.search(written, str(file))) is inside


@pytest.mark.parametrize("platform, program", (
    ("linux", plugin.SANDBOX_EXEC),
    ("darwin", "/nowhere/sandbox-exec"),
), ids=("off-macos", "no-sandbox-exec"))
def test_the_provider_is_unavailable(monkeypatch, platform, program):
    monkeypatch.setattr(plugin.sys, "platform", platform)
    monkeypatch.setattr(plugin, "SANDBOX_EXEC", program)
    assert plugin.JobShellProvider([]).is_available() is False


def test_the_provider_runs_on_this_host_and_asks_no_approval():
    provider = plugin.JobShellProvider([])
    assert (provider.is_remote, provider.is_container, provider.skip_container_guards) == (False, False, True)


@lists_processes
def test_create_environment_ignores_what_it_does_not_know(monkeypatch, workspace):
    monkeypatch.setattr(plugin.JobShell, "open", lambda shell, **opened: (shell, opened))
    shell, opened = plugin.JobShellProvider([]).create_environment(
        cwd=str(workspace.root), timeout=30, task_id="task", image="image", container_config={}, scope=None,
        sandbox=None)
    shell.close()
    assert opened == {"cwd": str(workspace.root), "timeout": 30, "scratch": str(shell.own)}


@lists_processes
def test_close_removes_the_shells_own_folder_alone_and_may_be_repeated(workspace):
    """What a command left in the home's scratch folder may still be shown; the runtime clears that folder itself."""
    shell = plugin.JobShell([])
    assert shell.scratch == workspace.home / "cache" / "scratch" and shell.own.parent == shell.scratch
    (shell.own / "left").write_text("x")
    (shell.scratch / "kept.png").write_text("x")
    shell.close()
    shell.close()
    assert not shell.own.exists() and (shell.scratch / "kept.png").exists()


def registered(read_roots):
    """The providers and the hooks ``register`` installs with ``read_roots`` as the setting."""
    providers, hooks = [], []
    plugin.register(types.SimpleNamespace(get_config=lambda key, default: read_roots,
                                          register_terminal_environment_provider=providers.append,
                                          register_hook=lambda *hook: hooks.append(hook)))
    return providers, hooks


def test_read_roots_reach_the_provider():
    [provider], _ = registered(["/srv/shared", "~/shared"])
    assert provider.read_roots == ("/srv/shared", "~/shared")


def test_the_plugin_holds_every_tool_and_puts_right_what_read_file_says():
    _, hooks = registered([])
    assert [name for name, _ in hooks] == ["pre_tool_call"] + ["transform_tool_result"] * 2
    assert [hook for _, hook in hooks[1:]] == [sandbox_shell.name_closed, sandbox_shell.explain_kill]


@pytest.mark.parametrize("tool, output, named", (
    ("terminal", "/bin/bash: line 105: kill: (71) - Operation not permitted\n200", "71"),
    ("terminal", "bash: kill: (71) - Operation not permitted\nkill: 72: Operation not permitted", "71 72"),
    ("terminal", "bash: kill: (71) - No such process\ncat: /x: Operation not permitted", None),
    ("read_file", "bash: kill: (71) - Operation not permitted", None),
))
def test_only_a_kill_the_sandbox_refused_is_told_the_way_that_works(tool, output, named):
    told = sandbox_shell.explain_kill(tool, {}, json.dumps({"output": output, "exit_code": 1}))
    if named:
        assert json.loads(told) == {"output": f"{output}\n[{sandbox_shell.KILL_FIRST.format(named)}]", "exit_code": 1}
    else:
        assert told is None


@pytest.mark.parametrize("read_roots", (
    "/srv/shared", None, ["shared"], [""], ["~someone/shared"], ["/srv/shared", 3],
), ids=("text", "null", "relative", "empty", "another-home", "number"))
def test_read_roots_that_are_no_list_of_absolute_paths_are_refused(read_roots):
    with pytest.raises(ValueError, match="read_roots"):
        registered(read_roots)


@lists_processes
def test_a_layout_that_cannot_be_read_gives_no_shell(workspace):
    (workspace.base / "layout.json").write_text("not json")
    shell = plugin.JobShell([])
    try:
        with pytest.raises(plugin.workspace_layout.LayoutError):
            shell.prefix(launch_at(workspace.root))
    finally:
        shell.close()


@kernel
@nests
def test_the_runtimes_shell_stays_inside_and_keeps_its_state(workspace):
    environment = plugin.JobShellProvider([]).create_environment(cwd=str(workspace.root), timeout=30)
    scratch = Path(environment.get_temp_dir())
    try:
        first = environment.execute(f"export KEPT=value && cd {JOB}")
        second = environment.execute('echo "$KEPT" && pwd && cat ../../notes.txt')
    finally:
        environment.cleanup()
    assert first["returncode"] == 0, first["output"]
    assert second["output"].splitlines()[:2] == ["value", str(workspace.root / JOB)]
    assert second["returncode"] != 0 and "Operation not permitted" in second["output"]
    assert not scratch.exists()


@kernel
@nests
def test_a_chat_that_goes_on_takes_the_browser_installed_since(workspace, monkeypatch):
    """The runtime's shell keeps what its first command had, and an update removes the browser that was named there."""
    monkeypatch.setattr(sandbox_shell, "chromium", lambda: Path("/srv/first"))
    environment = plugin.JobShellProvider([]).create_environment(cwd=str(workspace.root), timeout=30)
    try:
        first = environment.execute('echo "$SHELL_CHROMIUM"')
        monkeypatch.setattr(sandbox_shell, "chromium", lambda: Path("/srv/second"))
        second = environment.execute('echo "$SHELL_CHROMIUM"')
    finally:
        environment.cleanup()
    assert (first["output"].strip(), second["output"].strip()) == ("/srv/first", "/srv/second")


@kernel
@pytest.mark.parametrize("folder, stays", (
    ("root/Projects/Group/repo", True),
    ("root/Personal/Shared", True),
    ("home/cache/images", True),
    ("root/Personal", False),
    ("outside", False),
), ids=("area", "opened-folder", "home-cache", "closed-area", "outside"))
@nests
def test_the_next_command_starts_where_the_last_one_went_unless_that_is_closed(workspace, folder, stays):
    provider = plugin.JobShellProvider([str(workspace.root / "Personal/Shared")])
    environment = provider.create_environment(cwd=str(workspace.root), timeout=30)
    try:
        environment.execute(f"ln -s {quoted(workspace.base / folder)} {JOB}/link; cd -P {JOB}/link")
        done = environment.execute("pwd")
    finally:
        environment.cleanup()
    assert done["output"].splitlines() == [str(workspace.base / folder if stays else workspace.root)]


@kernel
@lists_processes
def test_a_shell_whose_own_folder_was_cleared_goes_on(workspace):
    shell = plugin.JobShell([])
    try:
        shutil.rmtree(shell.own)
        shell.prefix(launch_at(workspace.root))
        assert shell.own.is_dir()
    finally:
        shell.close()


def browser_in(cache, revision):
    program = cache / f"chromium_headless_shell-{revision}/chrome-headless-shell-mac-arm64/chrome-headless-shell"
    program.parent.mkdir(parents=True)
    program.write_text("")
    return program


def test_the_newest_installed_chromium_is_taken(tmp_path, monkeypatch):
    monkeypatch.setattr(sandbox_shell, "CHROMIUM_CACHE", str(tmp_path))
    assert sandbox_shell.chromium() is None
    browser_in(tmp_path, 9)
    newest = browser_in(tmp_path, 100)
    (tmp_path / "chromium_headless_shell-200/chrome-headless-shell-mac-arm64").mkdir(parents=True)
    assert sandbox_shell.chromium() == newest


def render(*args, browser=BROWSER):
    environment = {**os.environ, "SHELL_CHROMIUM": str(browser)}
    return subprocess.run([sys.executable, str(RENDER), *map(str, args)], env=environment, capture_output=True,
                          text=True, timeout=120)


def page_in(folder, text, name="page.html"):
    folder.mkdir(parents=True, exist_ok=True)
    page = folder / name
    page.write_text(text, encoding="utf-8")
    return page


def png_header(path):
    """A PNG's width, height and colour type."""
    data = path.read_bytes()
    assert data[:8] == b"\x89PNG\r\n\x1a\n"
    width, height, _, colour = struct.unpack(">IIBB", data[16:26])
    return width, height, colour


def first_pixel(path):
    """The bytes from the top left pixel on: no filter of a first row changes its first pixel."""
    data, offset, packed = path.read_bytes(), 8, b""
    while offset < len(data):
        length, kind = struct.unpack(">I4s", data[offset:offset + 8])
        if kind == b"IDAT":
            packed += data[offset + 8:offset + 8 + length]
        offset += 12 + length
    return zlib.decompress(packed)[1:5]


@needs_browser
@pytest.mark.parametrize("options, drawn", (
    ((), (320, 200)),
    (("--scale", "2"), (640, 400)),
), ids=("as-asked", "doubled"))
def test_a_page_is_drawn_at_the_asked_size(tmp_path, options, drawn):
    out = tmp_path / "page.png"
    done = render(page_in(tmp_path, PAGE), out, "320x200", *options)
    assert done.returncode == 0, done.stderr
    assert png_header(out)[:2] == drawn


@needs_browser
def test_a_transparent_ground_is_left_clear(tmp_path):
    out = tmp_path / "page.png"
    done = render(page_in(tmp_path, PAGE), out, "64x64", "--transparent")
    assert done.returncode == 0, done.stderr
    assert png_header(out)[2] == 6  # red, green, blue and alpha
    assert first_pixel(out)[3] == 0


@needs_browser
def test_an_svg_file_is_drawn(tmp_path):
    out = tmp_path / "picture.png"
    done = render(page_in(tmp_path, RED_SVG, "picture.svg"), out, "100x50")
    assert done.returncode == 0, done.stderr
    assert png_header(out)[:2] == (100, 50)
    assert first_pixel(out)[:3] == b"\xff\x00\x00"


@needs_browser
def test_a_folder_name_with_a_space_a_hash_and_japanese_works(tmp_path):
    folder = tmp_path / "下書き #1 の図"
    page_in(folder, RED_SVG, "dot.svg")
    out = folder / "図.png"
    done = render(page_in(folder, '<body style="margin:0"><img src="dot.svg">', "ページ.html"), out, "100x50")
    assert done.returncode == 0, done.stderr
    assert first_pixel(out)[:3] == b"\xff\x00\x00"


@needs_browser
def test_a_file_the_page_does_not_get_is_named(tmp_path):
    out = tmp_path / "page.png"
    page = page_in(tmp_path, '<img src="gone.png"><img src="https://example.invalid/far.png">')
    done = render(page, out, "64x64")
    assert done.returncode == 1 and out.is_file()
    assert "not loaded: gone.png\n" in done.stderr
    assert "not loaded: https://example.invalid/far.png (no network here" in done.stderr


@needs_browser
def test_a_script_error_is_named(tmp_path):
    out = tmp_path / "page.png"
    done = render(page_in(tmp_path, '<script>throw new Error("broken on purpose")</script>'), out, "64x64")
    assert done.returncode == 1 and out.is_file()
    assert any(line.startswith("script: ") and "broken on purpose" in line for line in done.stderr.splitlines())


@needs_browser
@pytest.mark.parametrize("name, size, options, message", (
    ("gone.html", "320x200", (), "gone.html does not exist"),
    ("page.html", "320", (), "give WIDTHxHEIGHT"),
    ("page.html", "0x200", (), "give WIDTHxHEIGHT"),
    ("page.html", "16385x10", (), "give WIDTHxHEIGHT"),
    ("page.html", "10000x10", ("--scale", "2"), "longer than 16384"),
    ("page.html", "320x200", ("--scale", "0"), "longer than 16384"),
), ids=("missing-page", "one-side", "zero-side", "side-over-limit", "scaled-over-limit", "zero-scale"))
def test_a_drawing_that_cannot_be_made_leaves_no_file(tmp_path, name, size, options, message):
    page_in(tmp_path, PAGE)
    out = tmp_path / "page.png"
    done = render(tmp_path / name, out, size, *options)
    assert done.returncode != 0 and message in done.stderr
    assert not out.exists()


@needs_browser
def test_a_picture_is_replaced_only_by_a_new_one(tmp_path):
    page, out = page_in(tmp_path, PAGE), tmp_path / "page.png"
    out.write_text("the earlier picture")
    done = render(page, out, "64x64", browser="/usr/bin/true")
    assert done.returncode == 1 and "nothing was drawn" in done.stderr
    assert out.read_text() == "the earlier picture"
    assert render(page, out, "64x64").returncode == 0
    assert png_header(out)[:2] == (64, 64)
    assert sorted(path.name for path in tmp_path.iterdir()) == ["page.html", "page.png"]


@needs_browser
def test_a_picture_does_not_replace_the_page_it_is_drawn_from(tmp_path):
    page = page_in(tmp_path, RED_SVG, "picture.svg")
    done = render(page, page, "100x50")
    assert done.returncode == 1 and "would replace the page" in done.stderr
    assert page.read_text() == RED_SVG


@needs_browser
def test_without_a_chromium_it_says_what_to_install(tmp_path):
    out = tmp_path / "page.png"
    done = render(page_in(tmp_path, PAGE), out, "64x64", browser="")
    assert done.returncode == 1 and "npx playwright install --only-shell chromium" in done.stderr
    assert not out.exists()


@kernel
@needs_browser
def test_a_page_is_drawn_inside_the_sandbox(run, workspace, monkeypatch):
    monkeypatch.setattr(sandbox_shell, "CHROMIUM_CACHE", BROWSER_CACHE)
    page_in(workspace.root / JOB, PAGE)
    done = run(f"render-page {JOB}/page.html {JOB}/page.png 200x100")
    assert done.returncode == 0, done.stderr
    assert png_header(workspace.root / JOB / "page.png")[:2] == (200, 100)
