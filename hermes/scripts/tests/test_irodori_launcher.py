"""Irodori launcher: register (single and multi-clip), unregister, restart and --no-restart, in an isolated HOME (no agent loaded)."""

import json
import os
from pathlib import Path
import plistlib
import shlex
import shutil
import subprocess
import wave

import pytest


HERMES = Path(__file__).resolve().parents[2]


def write_wav(path, seed):
    path.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(path), "wb") as handle:
        handle.setnchannels(1)
        handle.setsampwidth(2)
        handle.setframerate(24000)
        handle.writeframes(bytes((seed + i) % 256 for i in range(4800)))
    return path


def write(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path




def build_home(home):
    config = home / ".config" / "hermes"
    (config / "engines" / "irodori-tts").mkdir(parents=True)
    shutil.copy(HERMES / "engines" / "irodori-tts" / "pinned.conf", config / "engines" / "irodori-tts" / "pinned.conf")
    runtime = home / ".hermes" / "local" / "irodori-tts"
    (runtime / "server").mkdir(parents=True)
    write_wav(runtime / "voices" / "keep.wav", 1)
    write_wav(runtime / "voices" / "drop.wav", 2)
    write(runtime / "default-voice", "keep\n")
    return home, runtime


@pytest.fixture
def irodori_home(tmp_path):
    return build_home(tmp_path / "home")


def launch(home, *args, env=None):
    return subprocess.run(["bash", str(HERMES / "launchd" / "irodori-tts-launchctl.sh"), *args],
                          env={**{k: v for k, v in os.environ.items() if k != "HERMES_LOCAL"}, "HOME": str(home), **(env or {})},
                          capture_output=True, text=True)


LABEL = "local.hermes.irodori-tts.engine"
TEMPLATE = HERMES / "launchd" / f"{LABEL}.plist.tmpl"
COLD_HEALTH = '{"status": "ok", "loaded": false}'


def fake_services(home, runtime, tmp_path, *, check_exit=0, check_stdout="", curl_ok=True, plist="<plist/>"):
    """A launchctl, curl and venv python that only append to one log, so the order of calls can be read back.

    The launcher runs the model check under `env -i`, so the fake python gets its log path and answers baked in;
    it records the environment and the `.env` it was started with under tmp_path/check.
    """
    log = tmp_path / "calls.log"
    bin_dir = tmp_path / "fakebin"
    record = tmp_path / "check"
    script = '#!/bin/sh\necho "{name} $*" >> "$CALLS_LOG"\n{tail}\n'
    curl_tail = f"echo '{COLD_HEALTH}'" if curl_ok else "exit 22"
    write(bin_dir / "launchctl", script.format(name="launchctl", tail='[ "$1" = print ] && exit 1\nexit 0'))
    write(bin_dir / "curl", script.format(name="curl", tail=curl_tail))
    write(record / "stdout", check_stdout)
    write(record / "exit", f"{check_exit}\n")
    python = runtime / "server" / ".venv" / "bin" / "python"
    write(python, f'#!/bin/sh\necho "python $*" >> "{log}"\nenv > "{record}/env"\n'
                  f'cp .env "{record}/dotenv" 2>/dev/null\ncat "{record}/stdout"\nexit "$(cat "{record}/exit")"\n')
    for tool in (bin_dir / "launchctl", bin_dir / "curl", python):
        tool.chmod(0o755)
    write(home / ".config" / "hermes" / "launchd" / TEMPLATE.name, TEMPLATE.read_text(encoding="utf-8"))
    write(home / ".config" / "hermes" / "engines" / "irodori-tts" / "idle_server.py", "")
    write(home / "Library" / "LaunchAgents" / f"{LABEL}.plist", plist)
    return log, {"PATH": f"{bin_dir}:{os.environ['PATH']}", "CALLS_LOG": str(log),
                 "IRODORI_TTS_STARTUP_SLEEP_SECONDS": "0", "IRODORI_TTS_STARTUP_ATTEMPTS": "2"}


def calls(log):
    return log.read_text().splitlines()


def index_of(lines, prefix):
    return next(i for i, line in enumerate(lines) if line.startswith(prefix))


def test_irodori_env_loads_the_model_on_demand(irodori_home):
    home, runtime = irodori_home
    assert launch(home, "restart").returncode == 0
    env = (runtime / "server" / ".env").read_text()
    assert "IRODORI_PRELOAD=false" in env and "IRODORI_PRELOAD=true" not in env


@pytest.mark.parametrize("value", ["abc", "-1", "1.5"])
def test_irodori_refuses_an_invalid_idle_unload(irodori_home, value):
    home, runtime = irodori_home
    done = launch(home, "restart", env={"IRODORI_TTS_IDLE_UNLOAD_SECONDS": value})
    assert done.returncode != 0 and "IRODORI_TTS_IDLE_UNLOAD_SECONDS" in done.stderr
    assert not (runtime / "server" / ".env").exists()


def test_irodori_plist_template_runs_the_idle_entry_point():
    text = TEMPLATE.read_text()
    for needle in ("idle_server.py", "<string>serve</string>", "--idle-unload-seconds", "__IDLE_UNLOAD_SECONDS__"):
        assert needle in text
    assert "irodori_openai_tts" not in text


def installed_plist(home):
    return home / "Library" / "LaunchAgents" / f"{LABEL}.plist"


def program_arguments(home):
    return plistlib.loads(installed_plist(home).read_bytes())["ProgramArguments"]


def idle_argument(home):
    args = program_arguments(home)
    return args[args.index("--idle-unload-seconds") + 1]


def plist_with(arguments):
    return plistlib.dumps({"Label": LABEL, "ProgramArguments": arguments}).decode()


def previous_plist(home):
    return plist_with([str(home / ".config/hermes/launchd/bin/hermes-irodori-tts-engine"),
                             "/old/python", "-m", "irodori_openai_tts", "--host", "127.0.0.1", "--port", "10103"])


def current_plist(home, idle):
    return plist_with([str(home / ".config/hermes/launchd/bin/hermes-irodori-tts-engine"), "/old/python",
                             "/old/idle_server.py", "serve", "--host", "127.0.0.1", "--port", "10103",
                             "--idle-unload-seconds", idle])


def env_lines(path):
    return path.read_text().splitlines()


def pins(runtime):
    return [line for line in env_lines(runtime / "server" / ".env") if line.startswith("IRODORI_CHECKPOINT=")]


def checkpoint_reply(tmp_path, name="model.safetensors"):
    checkpoint = write(tmp_path / "weights" / name, "weights")
    return checkpoint, json.dumps({"status": "ok", "checkpoint": str(checkpoint)}) + "\n"


def test_irodori_restart_checks_the_model_between_unload_and_load(irodori_home, tmp_path):
    home, runtime = irodori_home
    log, env = fake_services(home, runtime, tmp_path)
    done = launch(home, "restart", env=env)
    assert done.returncode == 0, done.stderr
    assert "model check passed" in done.stdout
    lines = calls(log)
    assert index_of(lines, "launchctl bootout") < index_of(lines, "python") < index_of(lines, "launchctl bootstrap")
    assert lines[index_of(lines, "python")].endswith("idle_server.py check-model")


def test_irodori_restart_reports_the_engine_up_on_the_cold_payload(irodori_home, tmp_path):
    home, runtime = irodori_home
    log, env = fake_services(home, runtime, tmp_path)
    done = launch(home, "restart", env=env)
    assert done.returncode == 0, done.stderr
    assert "engine up after" in done.stdout and "did not answer" not in done.stderr
    assert sum(line.startswith("curl") for line in calls(log)) == 1


def test_irodori_restart_warns_when_the_engine_does_not_answer(irodori_home, tmp_path):
    home, runtime = irodori_home
    log, env = fake_services(home, runtime, tmp_path, curl_ok=False)
    done = launch(home, "restart", env=env)
    assert done.returncode == 0, done.stderr
    assert "engine did not answer" in done.stderr and "engine up" not in done.stdout
    assert sum(line.startswith("curl") for line in calls(log)) == 2


def test_irodori_failed_model_check_warns_and_still_loads(irodori_home, tmp_path):
    home, runtime = irodori_home
    _, reply = checkpoint_reply(tmp_path)
    log, env = fake_services(home, runtime, tmp_path, check_exit=1, check_stdout=reply)
    done = launch(home, "restart", env=env)
    assert done.returncode == 0, done.stderr
    assert "model did not load" in done.stderr and "env -i" in done.stderr
    assert any(line.startswith("launchctl bootstrap") for line in calls(log))
    assert pins(runtime) == []


def test_irodori_model_check_can_be_skipped(irodori_home, tmp_path):
    home, runtime = irodori_home
    log, env = fake_services(home, runtime, tmp_path)
    done = launch(home, "restart", env={**env, "IRODORI_TTS_MODEL_CHECK": "0"})
    assert done.returncode == 0, done.stderr
    assert "skipped" in done.stdout
    assert not any(line.startswith("python") for line in calls(log))
    assert pins(runtime) == []


def test_irodori_restart_pins_the_checkpoint_the_check_resolved(irodori_home, tmp_path):
    home, runtime = irodori_home
    checkpoint, reply = checkpoint_reply(tmp_path)
    log, env = fake_services(home, runtime, tmp_path, check_stdout=reply)
    done = launch(home, "restart", env=env)
    assert done.returncode == 0, done.stderr
    assert pins(runtime) == [f"IRODORI_CHECKPOINT='{checkpoint}'"]
    assert "IRODORI_HF_CHECKPOINT=" in (runtime / "server" / ".env").read_text()


def test_irodori_restart_pins_a_path_the_json_writer_escaped(irodori_home, tmp_path):
    home, runtime = irodori_home
    checkpoint, reply = checkpoint_reply(tmp_path / "重み データ")
    assert "\\u" in reply and " " in str(checkpoint)
    log, env = fake_services(home, runtime, tmp_path, check_stdout=reply)
    done = launch(home, "restart", env=env)
    assert done.returncode == 0, done.stderr
    assert pins(runtime) == [f"IRODORI_CHECKPOINT='{checkpoint}'"]


def test_irodori_restart_reads_the_last_json_line_among_other_output(irodori_home, tmp_path):
    home, runtime = irodori_home
    checkpoint, reply = checkpoint_reply(tmp_path)
    noise = '{"status": "ok", "checkpoint": "/not/this/one"}\nloading weights\n'
    log, env = fake_services(home, runtime, tmp_path, check_stdout=f"{noise}{reply}done\n")
    done = launch(home, "restart", env=env)
    assert done.returncode == 0, done.stderr
    assert pins(runtime) == [f"IRODORI_CHECKPOINT='{checkpoint}'"]


@pytest.mark.parametrize("stdout", ["loaded\n", "{not json\n", '{"status": "ok"}\n', ""])
def test_irodori_restart_does_not_pin_without_a_json_checkpoint(irodori_home, tmp_path, stdout):
    home, runtime = irodori_home
    log, env = fake_services(home, runtime, tmp_path, check_stdout=stdout)
    done = launch(home, "restart", env=env)
    assert done.returncode == 0, done.stderr
    assert "named no checkpoint file" in done.stderr
    assert pins(runtime) == []


@pytest.mark.parametrize("directory", ["it's", "back\\slash", "new\nline", "${edition}"])
def test_irodori_restart_does_not_pin_a_path_the_env_file_cannot_hold(irodori_home, tmp_path, directory):
    home, runtime = irodori_home
    checkpoint, reply = checkpoint_reply(tmp_path / directory)
    log, env = fake_services(home, runtime, tmp_path, check_stdout=reply)
    done = launch(home, "restart", env=env)
    assert done.returncode == 0, done.stderr
    assert "cannot be written to .env" in done.stderr
    assert pins(runtime) == []


def test_irodori_restart_does_not_pin_a_checkpoint_that_is_missing(irodori_home, tmp_path):
    home, runtime = irodori_home
    reply = json.dumps({"status": "ok", "checkpoint": str(tmp_path / "gone.safetensors")}) + "\n"
    log, env = fake_services(home, runtime, tmp_path, check_stdout=reply)
    done = launch(home, "restart", env=env)
    assert done.returncode == 0, done.stderr
    assert "named no checkpoint file" in done.stderr
    assert pins(runtime) == []


def test_irodori_restart_checks_against_the_repo_not_a_stale_pin(irodori_home, tmp_path):
    home, runtime = irodori_home
    checkpoint, reply = checkpoint_reply(tmp_path)
    log, env = fake_services(home, runtime, tmp_path, check_stdout=reply)
    write(runtime / "server" / ".env", "IRODORI_CHECKPOINT=/stale/model.safetensors\n")
    done = launch(home, "restart", env=env)
    assert done.returncode == 0, done.stderr
    assert not any(line.startswith("IRODORI_CHECKPOINT=") for line in env_lines(tmp_path / "check" / "dotenv"))
    assert pins(runtime) == [f"IRODORI_CHECKPOINT='{checkpoint}'"]


def test_irodori_failed_check_drops_a_stale_pin(irodori_home, tmp_path):
    home, runtime = irodori_home
    log, env = fake_services(home, runtime, tmp_path, check_exit=1)
    write(runtime / "server" / ".env", "IRODORI_CHECKPOINT=/stale/model.safetensors\n")
    assert launch(home, "restart", env=env).returncode == 0
    assert pins(runtime) == []


def test_irodori_model_check_runs_in_the_services_environment(irodori_home, tmp_path):
    home, runtime = irodori_home
    log, env = fake_services(home, runtime, tmp_path)
    shell = {**env, "IRODORI_CHECKPOINT": "/shell/model.safetensors", "HF_HUB_CACHE": "/shell/hub",
             "IRODORI_HF_CHECKPOINT": "shell/repo", "HF_HUB_OFFLINE": "1"}
    done = launch(home, "restart", env=shell)
    assert done.returncode == 0, done.stderr
    seen = dict(line.split("=", 1) for line in env_lines(tmp_path / "check" / "env") if "=" in line)
    for name in ("IRODORI_CHECKPOINT", "HF_HUB_CACHE", "IRODORI_HF_CHECKPOINT", "HF_HUB_OFFLINE", "CALLS_LOG"):
        assert name not in seen
    service = plistlib.loads(TEMPLATE.read_bytes())["EnvironmentVariables"]
    service["HF_HOME"] = service["HF_HOME"].replace("__RUNTIME_DIR__", str(runtime))
    assert {name: seen[name] for name in (*service, "HOME")} == {**service, "HOME": str(home)}


def test_irodori_restart_installs_the_current_plist_over_the_previous_one(irodori_home, tmp_path):
    home, runtime = irodori_home
    log, env = fake_services(home, runtime, tmp_path, plist=previous_plist(home))
    done = launch(home, "restart", env=env)
    assert done.returncode == 0, done.stderr
    args = program_arguments(home)
    assert args[1] == str(runtime / "server" / ".venv" / "bin" / "python")
    assert args[2:5] == [str(home / ".config/hermes/engines/irodori-tts/idle_server.py"), "serve", "--host"]
    assert "--idle-unload-seconds" in args and "irodori_openai_tts" not in installed_plist(home).read_text()
    lines = calls(log)
    assert index_of(lines, "launchctl bootout") < index_of(lines, "python") < index_of(lines, "launchctl bootstrap")


def test_irodori_failed_check_prints_a_rerun_command_that_survives_a_space(tmp_path):
    home, runtime = build_home(tmp_path / "my home")
    log, env = fake_services(home, runtime, tmp_path, check_exit=1)
    done = launch(home, "restart", env=env)
    assert done.returncode == 0, done.stderr
    hint = next(line for line in done.stderr.splitlines() if "re-run for the error:" in line)
    command = hint.split("re-run for the error: ", 1)[1]
    words = shlex.split(command)
    python = str(runtime / "server" / ".venv" / "bin" / "python")
    assert words[:3] == ["cd", str(runtime / "server"), "&&"] and words[3:5] == ["env", "-i"]
    assert words[-3:] == [python, str(home / ".config/hermes/engines/irodori-tts/idle_server.py"), "check-model"]
    assert f"HOME={home}" in words
    before = len(calls(log))
    rerun = subprocess.run(["bash", "-c", command], capture_output=True, text=True)
    assert rerun.returncode == 1, rerun.stderr
    assert len(calls(log)) == before + 1


@pytest.mark.parametrize("missing", ["template", "venv", "entry point", "server directory"])
def test_irodori_restart_refused_for_a_missing_piece_changes_nothing(irodori_home, tmp_path, missing):
    home, runtime = irodori_home
    _, reply = checkpoint_reply(tmp_path)
    log, env = fake_services(home, runtime, tmp_path, check_stdout=reply, plist=previous_plist(home))
    assert launch(home, "restart", env=env).returncode == 0
    write(installed_plist(home), previous_plist(home))
    log.unlink()
    config = home / ".config" / "hermes"
    {"template": lambda: (config / "launchd" / TEMPLATE.name).unlink(),
     "venv": lambda: (runtime / "server" / ".venv" / "bin" / "python").unlink(),
     "entry point": lambda: (config / "engines" / "irodori-tts" / "idle_server.py").unlink(),
     "server directory": lambda: shutil.rmtree(runtime / "server")}[missing]()
    env_file = runtime / "server" / ".env"
    before = env_file.read_bytes() if env_file.exists() else None
    assert missing == "server directory" or b"IRODORI_CHECKPOINT='" in before
    done = launch(home, "restart", env=env)
    assert done.returncode != 0 and "install" in done.stderr
    assert (env_file.read_bytes() if env_file.exists() else None) == before
    assert installed_plist(home).read_text() == previous_plist(home)
    assert not log.exists()


def test_irodori_restart_without_agent_and_without_a_server_directory_says_to_install(irodori_home):
    home, runtime = irodori_home
    shutil.rmtree(runtime / "server")
    done = launch(home, "restart")
    assert done.returncode != 0 and "install" in done.stderr and "server directory" in done.stderr


@pytest.mark.parametrize("plist, override, expected, source", [
    ("current", None, "0", "installed plist"),
    ("current", "30", "30", "override"),
    ("current", "", "0", "installed plist"),
    ("previous", None, "600", "default"),
    ("invalid", None, "600", "default"),
    ("junk", None, "600", "default"),
])
def test_irodori_restart_keeps_the_installed_idle_time(irodori_home, tmp_path, plist, override, expected, source):
    home, runtime = irodori_home
    text = {"current": current_plist(home, "0"), "previous": previous_plist(home),
            "invalid": current_plist(home, "soon"), "junk": "<plist/>"}[plist]
    log, env = fake_services(home, runtime, tmp_path, plist=text)
    if override is not None:
        env = {**env, "IRODORI_TTS_IDLE_UNLOAD_SECONDS": override}
    done = launch(home, "restart", env=env)
    assert done.returncode == 0, done.stderr
    assert idle_argument(home) == expected
    assert f"idle unload: {expected}s ({source})" in done.stdout
    assert ("invalid idle time" in done.stderr) == (plist == "invalid")


def test_irodori_unregister_removes_a_voice_without_restart(irodori_home):
    home, runtime = irodori_home
    done = launch(home, "unregister", "--id", "drop", "--no-restart")
    assert done.returncode == 0, done.stderr
    assert not (runtime / "voices" / "drop.wav").exists() and (runtime / "voices" / "keep.wav").exists()
    assert not (runtime / "server" / ".env").exists()


def test_irodori_unregister_refuses_default_and_unknown(irodori_home):
    home, runtime = irodori_home
    assert "default voice" in launch(home, "unregister", "--id", "keep").stderr
    assert "not registered" in launch(home, "unregister", "--id", "ghost").stderr
    assert launch(home, "unregister", "--id", "../x").returncode != 0
    assert (runtime / "voices" / "keep.wav").exists()


def test_irodori_restart_without_agent_only_rewrites_env(irodori_home):
    home, runtime = irodori_home
    done = launch(home, "restart")
    assert done.returncode == 0, done.stderr
    assert "IRODORI_DEFAULT_VOICE=keep" in (runtime / "server" / ".env").read_text()


def test_irodori_register_groups_several_clips_under_one_voice(irodori_home, tmp_path):
    home, runtime = irodori_home
    clips = [write_wav(tmp_path / "src" / f"c{i}.wav", 10 + i) for i in range(3)]
    write_wav(runtime / "voices" / "grp.wav", 9)          # a single-file voice the group replaces
    args = [a for clip in clips for a in ("--voice", str(clip))]
    done = launch(home, "register", *args, "--id", "grp", "--no-restart")
    assert done.returncode == 0, done.stderr
    voices = runtime / "voices"
    assert [p.name for p in sorted((voices / "grp").iterdir())] == ["01.wav", "02.wav", "03.wav"]
    assert [(voices / "grp" / f"0{i + 1}.wav").read_bytes() for i in range(3)] == [c.read_bytes() for c in clips]
    alias = json.loads((voices / "voices.json").read_text())
    assert alias == {"grp": {"ref_wavs": ["grp/01.wav", "grp/02.wav", "grp/03.wav"]}}
    assert not (voices / "grp.wav").exists() and not (voices / ".grp.partial").exists()
    assert (voices / "keep.wav").exists() and (voices / "drop.wav").exists()

    # Back to one clip: the group and its alias go, and so does the emptied voices.json.
    done = launch(home, "register", "--voice", str(clips[0]), "--id", "grp", "--no-restart")
    assert done.returncode == 0, done.stderr
    assert (voices / "grp.wav").read_bytes() == clips[0].read_bytes()
    assert not (voices / "grp").exists() and not (voices / "voices.json").exists()


def test_irodori_unregister_removes_a_group_and_only_its_alias(irodori_home, tmp_path):
    home, runtime = irodori_home
    clips = [write_wav(tmp_path / "src" / f"c{i}.wav", 20 + i) for i in range(2)]
    for voice_id in ("a", "b"):
        args = [a for clip in clips for a in ("--voice", str(clip))]
        assert launch(home, "register", *args, "--id", voice_id, "--no-restart").returncode == 0
    done = launch(home, "unregister", "--id", "a", "--no-restart")
    assert done.returncode == 0, done.stderr
    voices = runtime / "voices"
    assert not (voices / "a").exists() and (voices / "b").is_dir()
    assert json.loads((voices / "voices.json").read_text()) == {"b": {"ref_wavs": ["b/01.wav", "b/02.wav"]}}


def test_irodori_default_falls_back_to_the_first_id_of_either_shape(irodori_home, tmp_path):
    home, runtime = irodori_home
    (runtime / "default-voice").unlink()
    clips = [write_wav(tmp_path / "src" / f"c{i}.wav", 30 + i) for i in range(2)]
    args = [a for clip in clips for a in ("--voice", str(clip))]
    assert launch(home, "register", *args, "--id", "alpha", "--no-restart").returncode == 0
    done = launch(home, "restart")
    assert done.returncode == 0, done.stderr
    assert "IRODORI_DEFAULT_VOICE=alpha" in (runtime / "server" / ".env").read_text()


def test_irodori_register_rejects_a_missing_clip_without_touching_the_voice(irodori_home, tmp_path):
    home, runtime = irodori_home
    good = write_wav(tmp_path / "src" / "ok.wav", 40)
    done = launch(home, "register", "--voice", str(good), "--voice", str(tmp_path / "nope.wav"),
                  "--id", "keep", "--no-restart")
    assert done.returncode != 0 and "not found" in done.stderr
    assert (runtime / "voices" / "keep.wav").exists() and not (runtime / "voices" / "keep").exists()


def test_irodori_ignores_empty_or_misnamed_directories(irodori_home, tmp_path):
    home, runtime = irodori_home
    voices = runtime / "voices"
    (voices / "empty").mkdir()
    write_wav(voices / "bad.name" / "01.wav", 50)
    clips = [write_wav(tmp_path / "src" / f"c{i}.wav", 60 + i) for i in range(2)]
    args = [a for clip in clips for a in ("--voice", str(clip))]
    assert launch(home, "register", *args, "--id", "grp", "--no-restart").returncode == 0
    assert json.loads((voices / "voices.json").read_text()) == {"grp": {"ref_wavs": ["grp/01.wav", "grp/02.wav"]}}
    # "bad.name" and "empty" sort before "drop"; ignored, they cannot become the fallback default
    (runtime / "default-voice").unlink()
    assert launch(home, "restart").returncode == 0
    assert "IRODORI_DEFAULT_VOICE=drop" in (runtime / "server" / ".env").read_text()
