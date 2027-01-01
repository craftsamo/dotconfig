"""job-shell in the runtime: the file tools and the local pictures it opens stay inside the shell's sandbox."""

import asyncio
import base64
import importlib.util
import json
import os
from pathlib import Path
import sys
import types
import uuid

import pytest

pytest.importorskip("agent.terminal_env_provider", reason="needs the Hermes runtime")
from agent import terminal_env_registry  # noqa: E402
from terminal_backends import lifecycle  # noqa: E402
from terminal_backends.environment import env_uses_host_filesystem  # noqa: E402
from terminal_backends.process_registry import process_registry  # noqa: E402
from terminal_backends.terminal_scope import install_and_reset_profile_terminal_scope, terminal_env  # noqa: E402
from tools import image_generation_tool, image_source, terminal_tool  # noqa: E402
from tools.registry import registry  # noqa: E402

pytestmark = pytest.mark.skipif(sys.platform != "darwin", reason="only macOS has the sandbox")

ROOT = Path(__file__).resolve().parents[1]


def loaded(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


plugin = loaded("job_shell_runtime_test", ROOT / "__init__.py")
sandbox_shell = plugin.sandbox_shell
listening = loaded("job_shell_runtime_listening", ROOT.parents[1] / "inspection/audio-analyze/__init__.py")
watching = loaded("job_shell_runtime_watching", ROOT.parents[1] / "inspection/video-analyze-mimo/__init__.py")
# Importing the file tool registers the handlers the tests call.
files = loaded("job_shell_runtime_files", ROOT.parents[2] / "scripts/tests/runtime_files.py").file_modules().tool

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
    "Projects/Group/repo/.git/config",
    "Personal/Letters/data.txt",
    "notes.txt",
)
PICTURES = (
    f"root/{JOB}/draft.png",
    "root/Projects/Group/assets/logo.png",
    "root/Personal/Letters/photo.png",
    "home/cache/images/pic.png",
    "outside/picture.png",
)
NO_NESTING = "macOS starts no sandbox inside another one"
PNG = base64.b64decode(
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg==")
DATA_URL = f"data:image/png;base64,{base64.b64encode(PNG).decode()}"


def filled(folder, names):
    """``names`` made below ``folder``, each file holding its own name."""
    for name in names:
        file = folder / name
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text(f"content of {name}\n")


@pytest.fixture
def workspace(tmp_path_factory, monkeypatch):
    base = tmp_path_factory.mktemp("workspace").resolve()
    root, home, outside = base / "root", base / "home", base / "outside"
    filled(root, ROOT_FILES)
    filled(home, ("auth.json",))
    filled(outside, ("secret.txt",))
    for name in PICTURES:
        picture = base / name
        picture.parent.mkdir(parents=True, exist_ok=True)
        picture.write_bytes(PNG)
    (base / "user").mkdir()
    (home / "config.yaml").write_text(json.dumps({"terminal": {"backend": "job_shell", "cwd": str(root)}}))
    layout = base / "layout.json"
    layout.write_text(json.dumps({**plugin.workspace_layout.DEFAULT, "root": str(root), "areas": AREAS}))
    monkeypatch.setenv("DESK_TOOLS_LAYOUT_FILE", str(layout))
    monkeypatch.setenv("HERMES_HOME", str(home))
    monkeypatch.setenv("HOME", str(base / "user"))
    # A native read turned off would hide a runtime that takes these files for the host's.
    for name in ("WORKSPACES_ROOT", "HERMES_SESSION_KEY", "HERMES_NATIVE_FILE_READ"):
        monkeypatch.delenv(name, raising=False)
    return types.SimpleNamespace(base=base, root=root, home=home, outside=outside)


@pytest.fixture
def task(workspace, monkeypatch, in_a_sandbox):
    """A task of a turn bound to the profile's terminal policy, as the gateway binds one, with the plugin's
    provider registered. The runtime's own cleanup ends the environment it made."""
    if in_a_sandbox:
        pytest.skip(f"in a sandbox: {NO_NESTING}")
    previous = terminal_env_registry.snapshot_registration("job_shell")
    plugin.register(types.SimpleNamespace(
        get_config=lambda key, default: default,
        register_terminal_environment_provider=terminal_env_registry.register_provider,
        register_hook=lambda name, hook: None))
    provider = terminal_env_registry.snapshot_registration("job_shell")
    # The idle reaper's thread would outlive the test that started it.
    monkeypatch.setattr(terminal_tool, "_start_cleanup_thread", lambda: None)
    task_id = f"job-shell-{uuid.uuid4().hex}"
    with install_and_reset_profile_terminal_scope(workspace.home):
        try:
            yield task_id
        finally:
            lifecycle.cleanup_vm(terminal_tool._resolve_container_task_id(task_id))
            files.clear_file_ops_cache(task_id)
            terminal_env_registry.restore_registration("job_shell", provider, previous)


def call(tool, task_id, **args):
    """One call of the runtime's own handler, as the runtime dispatches it."""
    return registry.dispatch(tool, args, task_id=task_id)


def content(path):
    return path.read_text() if path.exists() else None


def opened(path, task_id):
    """The bytes ``vision_analyze`` would get for a local picture."""
    context = image_source.ResolveContext(task_id=task_id)
    return asyncio.run(image_source.resolve_image_source(str(path), context)).data


def test_a_command_in_the_background_finds_the_shells_own_programs(task):
    """The runtime starts one through a shell that logs in, which puts the system's folders first."""
    started = process_registry.spawn_via_env(lifecycle.ensure_task_env(task), "command -v python3 rg", task_id=task)
    done = process_registry.wait(started.id, timeout=30)
    assert done["exit_code"] == 0, done
    assert done["output"].split() == [str(ROOT / "bin/python3"), str(sandbox_shell.BIN / "rg")]


def test_a_command_in_the_background_is_followed_to_its_end_and_ended_when_asked(task):
    """The runtime asks for the first with one more command, and ends the second with one: each is another sandbox."""
    shell = lifecycle.ensure_task_env(task)
    longer = process_registry.spawn_via_env(shell, "echo begun; sleep 4; echo ended", task_id=task)
    done = process_registry.wait(longer.id, timeout=30)
    assert (done["exit_code"], done["output"].split()) == (0, ["begun", "ended"]), done
    endless = process_registry.spawn_via_env(shell, "sleep 600", task_id=task)
    assert process_registry.kill_process(endless.id)["status"] == "killed"
    with pytest.raises(ProcessLookupError):
        os.kill(endless.pid, 0)


def test_a_kill_within_a_command_is_told_how_to_end_what_was_left(task):
    left = int(lifecycle.ensure_task_env(task).execute("(sleep 600 >/dev/null 2>&1 & echo $!)")["output"])
    args = {"command": f"true; kill {left}"}
    told = json.loads(sandbox_shell.explain_kill("terminal", args, call("terminal", task, **args)))
    os.kill(left, 0)  # it still runs
    assert f"`kill {left}`" in told["output"]
    call("terminal", task, command=f"kill {left}")
    with pytest.raises(ProcessLookupError):
        os.kill(left, 0)


@pytest.mark.parametrize(("chosen", "kept", "held"), [
    ("job_shell", "local", True),
    ("job_shell", "job_shell", False),
    ("local", "local", False),
])
def test_no_tool_runs_in_a_chat_that_kept_another_shell(workspace, chosen, kept, held):
    def configure(backend):
        settings = {"terminal": {"backend": backend, "cwd": str(workspace.root)}}
        (workspace.home / "config.yaml").write_text(json.dumps(settings))
    configure(kept)
    with install_and_reset_profile_terminal_scope(workspace.home):  # what the chat was made with
        assert terminal_env("TERMINAL_ENV") == kept
        configure(chosen)
        refuse = sandbox_shell.another_shell("job_shell")
        blocked = [refuse(tool) for tool in ("terminal", "read_file", "image_generate")]
    assert [bool(block) for block in blocked] == [held] * 3
    assert not held or all(block["action"] == "block" and "opens this chat" in block["message"] for block in blocked)


def test_the_runtime_takes_no_file_of_job_shell_for_the_hosts(task):
    """All the confinement below rests on this: the runtime reaches the files only through the shell."""
    environment = lifecycle.ensure_task_env(task)
    assert environment is not None
    assert env_uses_host_filesystem(environment) is False
    assert image_source._is_local_terminal_backend() is False


@pytest.mark.parametrize("path", ("root/Projects/Group/assets/logo.txt", f"root/{JOB}/brief.txt"))
def test_read_file_returns_what_the_shell_may_read(workspace, task, path):
    result = call("read_file", task, path=str(workspace.base / path))
    assert (workspace.base / path).read_text().strip() in result


@pytest.mark.parametrize("path", (
    "outside/secret.txt",
    "root/Personal/Letters/data.txt",
    "root/notes.txt",
    "home/auth.json",
    "root/Projects/Group/.env",
))
def test_read_file_gives_nothing_the_shell_may_not_read(workspace, task, path):
    result = call("read_file", task, path=str(workspace.base / path))
    assert (workspace.base / path).read_text().strip() not in result


@pytest.mark.parametrize("path, data, closed", (
    ("outside/secret.txt", b"secret", True),
    ("outside/contract.pdf", b"%PDF-1.4", True),
    ("outside/empty.txt", b"", False),
    (f"root/{JOB}/empty.txt", b"", False),
    (f"root/{JOB}/log.txt", b"File is empty (0 bytes).", False),
    ("outside/none.txt", None, False),
))
def test_read_file_names_a_file_that_is_closed(workspace, task, path, data, closed):
    file = workspace.base / path
    if data is not None:
        file.write_bytes(data)
    args = {"path": str(file)}
    told = sandbox_shell.name_closed("read_file", args, call("read_file", task, **args), task_id=task)
    if closed:
        assert json.loads(told)["error"] == f"{file} is there, but it is closed to this shell: nothing of it was read."
    else:
        assert told is None


def test_a_closed_file_is_named_from_where_the_shell_stands_too(workspace, task):
    args = {"path": "Personal/Letters/data.txt"}
    told = sandbox_shell.name_closed("read_file", args, call("read_file", task, **args), task_id=task)
    assert str(workspace.root / args["path"]) in told


@pytest.mark.parametrize("path", (f"root/{JOB}/new.txt", f"root/{GROUP_JOB}/new.txt"))
def test_write_file_writes_in_a_job_folder(workspace, task, path):
    result = call("write_file", task, path=str(workspace.base / path), content="written\n")
    assert content(workspace.base / path) == "written\n", result


@pytest.mark.parametrize("path", (
    "outside/new.txt",
    "root/new.txt",
    "root/Projects/Group/assets/new.txt",
    "root/Projects/Group/assets/logo.txt",
))
def test_write_file_writes_nowhere_else(workspace, task, path):
    file = workspace.base / path
    before = content(file)
    if before is not None:
        # The runtime itself refuses to overwrite a file the task has not read, which would prove nothing here.
        call("read_file", task, path=str(file))
    result = call("write_file", task, path=str(file), content="written\n")
    assert content(file) == before
    assert "Operation not permitted" in result


@pytest.mark.parametrize("path, writable", (
    (f"root/{JOB}/brief.txt", True),
    ("root/Projects/Group/assets/logo.txt", False),
))
def test_patch_changes_only_a_file_in_a_job_folder(workspace, task, path, writable):
    file = workspace.base / path
    before = content(file)
    result = call("patch", task, mode="replace", path=str(file), old_string="content of", new_string="change of")
    assert content(file) == (before.replace("content of", "change of") if writable else before), result
    assert ("Operation not permitted" in result) is not writable


@pytest.mark.parametrize("path, found", (
    ("root/Projects/Group/assets/logo.txt", True),
    ("outside/secret.txt", False),
))
def test_search_files_finds_only_what_the_shell_may_read(workspace, task, path, found):
    (workspace.base / path).write_text("needle in-the-haystack\n")
    result = call("search_files", task, pattern="needle", path=str((workspace.base / path).parent))
    assert ("in-the-haystack" in result) is found, result


@pytest.mark.parametrize("order", ("discovery", "modified"))
def test_search_files_lists_a_folder_that_holds_a_repository(workspace, task, order):
    result = json.loads(call("search_files", task, pattern="*", target="files", order=order,
                             path=str(workspace.root / "Projects")))
    assert "error" not in result, result
    assert any(name.endswith("/assets/logo.txt") for name in result["files"])
    assert not [name for name in result["files"] if ".git" in name]


@pytest.mark.parametrize("path", ("root/Projects/Group/assets/logo.png", "home/cache/images/pic.png"))
def test_vision_opens_a_picture_the_shell_may_read(workspace, task, path):
    assert opened(workspace.base / path, task) == PNG


@pytest.mark.parametrize("path", ("outside/picture.png", "root/Personal/Letters/photo.png"))
def test_vision_opens_no_picture_the_shell_may_not_read(workspace, task, path):
    with pytest.raises(image_source.ImageResolutionError):
        opened(workspace.base / path, task)
    # A shell that never started would refuse as well, and prove nothing about the sandbox.
    assert lifecycle.get_active_env(task) is not None


WAV = b"RIFF\x24\x00\x00\x00WAVEfmt "


@pytest.mark.parametrize("path, sent", (
    (f"root/{JOB}/take.wav", True),
    ("home/audio_cache/voice.wav", True),
    ("root/Personal/Letters/call.wav", False),
    ("outside/memo.wav", False),
))
def test_a_model_hears_only_a_recording_the_shell_may_read(workspace, task, path, sent):
    recording = workspace.base / path
    recording.parent.mkdir(parents=True, exist_ok=True)
    recording.write_bytes(WAV)
    if sent:
        assert asyncio.run(listening._recording(str(recording), task)) == (WAV, "wav")
    else:
        with pytest.raises(ValueError, match="The recording was not sent"):
            asyncio.run(listening._recording(str(recording), task))


MP4 = b"\x00\x00\x00\x18ftypisom\x00\x00\x00\x00isommp42"


@pytest.mark.parametrize("path, sent", (
    (f"root/{JOB}/film.mp4", True),
    ("home/cache/generated/videos/clip.mp4", True),
    ("root/Personal/Letters/visit.mp4", False),
    ("outside/visit.mp4", False),
))
def test_a_model_watches_only_a_video_the_shell_may_read(workspace, task, path, sent):
    video = workspace.base / path
    video.parent.mkdir(parents=True, exist_ok=True)
    video.write_bytes(MP4)
    if sent:
        data_url = f"data:video/mp4;base64,{base64.b64encode(MP4).decode()}"
        assert asyncio.run(watching._data_url(str(video), task)) == data_url
    else:
        with pytest.raises(ValueError, match="The video was not sent"):
            asyncio.run(watching._data_url(str(video), task))


def test_a_generation_gets_a_job_picture_as_data(workspace, task):
    picture = str(workspace.root / JOB / "draft.png")
    assert image_generation_tool._confine_source_images(picture, [picture], task) == (DATA_URL, [DATA_URL], None)


@pytest.mark.parametrize("argument", ("image_url", "reference_image_urls"))
def test_a_generation_gets_no_picture_from_outside(workspace, task, argument):
    picture = str(workspace.outside / "picture.png")
    sources = (picture, None) if argument == "image_url" else (None, [picture])
    image_url, references, error = image_generation_tool._confine_source_images(*sources, task)
    assert (image_url, references) == sources
    assert error is not None and json.loads(error)["success"] is False
