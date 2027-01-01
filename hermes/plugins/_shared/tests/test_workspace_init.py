"""ws-init: a fresh machine gets the skeleton its layout describes (root, areas, .inbox and .agent), with the
root, the sensitive areas, the inbox and the records private; a second run, and a machine that already has it
all, change nothing; --check changes nothing; an existing file is never replaced; a folder the layout does not
name is left alone."""

import json
import os
from pathlib import Path
import stat
import subprocess
import sys

import pytest

HERE = Path(__file__).resolve().parent
INIT = HERE.parent / "workspace_init.py"
LAUNCHER = HERE.parents[3] / "bin" / "ws-init"
# The keys every layout file must give.
REQUIRED = {"version": 1, "root": "~/Workspaces", "drafts": {"folder": ".agent"}, "inbox": {"folder": ".inbox"},
            "trash": {"folder": ".trash"}, "areas": [{"name": "Projects"}, {"name": "Personal", "audience": "restricted"}]}


@pytest.fixture
def home(tmp_path):
    h = tmp_path / "home"
    h.mkdir()
    return h


def run(home, *args, **env):
    full = {"HOME": str(home), "PATH": "/usr/bin:/bin", **env}
    return subprocess.run([sys.executable, str(INIT), *args], env=full, capture_output=True, text=True)


def mode(path):
    return stat.S_IMODE(path.stat().st_mode)


def write_layout(home, **changed):
    path = home / ".config" / "desk-tools" / "layout.json"
    path.parent.mkdir(parents=True)
    path.write_text(json.dumps({**REQUIRED, **changed}))


def test_a_fresh_machine_gets_the_whole_skeleton(home):
    done = run(home, "--json")
    assert done.returncode == 0, done.stderr
    ws = home / "Workspaces"
    for name in ("Projects", "Personal", ".inbox", ".agent"):
        assert (ws / name).is_dir(), name
    assert {p.name for p in ws.iterdir()} == {"Projects", "Personal", ".inbox", ".agent"}
    for private in (ws, ws / "Personal", ws / ".inbox"):
        assert mode(private) == 0o700, private
    assert not (ws / "AGENTS.md").exists()
    result = json.loads(done.stdout)
    assert result["root"] == str(ws) and result["refused"] == []
    assert sorted(result["made"]) == sorted(str(p) for p in (ws, ws / "Projects", ws / "Personal", ws / ".inbox",
                                                             ws / ".agent"))


def test_a_second_run_changes_nothing(home):
    assert run(home).returncode == 0
    inbox = home / "Workspaces" / ".inbox"
    (inbox / "note.txt").write_text("kept\n")
    again = run(home)
    assert again.returncode == 0 and "has every folder of its layout" in again.stdout
    assert (inbox / "note.txt").read_text() == "kept\n"


def test_existing_folders_keep_their_contents_and_modes(home):
    ws = home / "Workspaces"
    (ws / "Projects" / "Acme").mkdir(parents=True)
    os.chmod(ws, 0o755)
    done = run(home, "--json")
    assert done.returncode == 0, done.stderr
    assert (ws / "Projects" / "Acme").is_dir() and mode(ws) == 0o755
    made = json.loads(done.stdout)["made"]
    assert str(ws) not in made and str(ws / "Projects") not in made and str(ws / "Personal") in made


def test_a_folder_the_layout_does_not_name_is_left_alone(home):
    ws = home / "Workspaces"
    (ws / "Archive").mkdir(parents=True)
    (ws / "Archive" / "notes.txt").write_text("mine")
    os.chmod(ws / "Archive", 0o755)
    done = run(home, "--json")
    assert done.returncode == 0, done.stderr
    assert (ws / "Archive" / "notes.txt").read_text() == "mine" and mode(ws / "Archive") == 0o755
    result = json.loads(done.stdout)
    assert str(ws / "Archive") not in result["made"] + result["kept"] + result["refused"]


def test_a_symlinked_area_is_kept_as_it_is(home, tmp_path):
    ws = home / "Workspaces"
    ws.mkdir()
    target = tmp_path / "elsewhere"
    target.mkdir()
    os.chmod(target, 0o755)
    (ws / "Personal").symlink_to(target)
    assert run(home).returncode == 0
    assert (ws / "Personal").is_symlink() and mode(target) == 0o755


def test_check_reports_and_changes_nothing(home):
    done = run(home, "--check")
    assert done.returncode == 0, done.stderr
    assert "would create: " + str(home / "Workspaces" / ".inbox") in done.stdout
    assert not (home / "Workspaces").exists()


def test_the_layout_decides_the_root_and_areas(home):
    write_layout(home, root="~/W", areas=[
        {"name": "Clients"}, {"name": "Home", "audience": "restricted"}, {"name": "Lab"}])
    assert run(home).returncode == 0
    w = home / "W"
    assert {p.name for p in w.iterdir()} == {"Clients", "Home", "Lab", ".inbox", ".agent"}
    assert mode(w / "Home") == 0o700 and not (home / "Workspaces").exists()


def test_the_records_the_layout_names_get_private_folders(home):
    write_layout(home, records={"folder": "records"}, people={"folder": "people"})
    done = run(home)
    assert done.returncode == 0, done.stderr
    ws = home / "Workspaces"
    assert mode(ws / "records") == mode(ws / "people") == 0o700


def test_a_file_in_the_way_is_refused(home):
    ws = home / "Workspaces"
    ws.mkdir()
    (ws / "Personal").write_text("not a folder")
    done = run(home)
    assert done.returncode == 1 and "is not a folder" in done.stderr
    assert (ws / "Personal").read_text() == "not a folder"


def test_an_invalid_layout_creates_nothing(home):
    write_layout(home, root="relative")
    done = run(home)
    assert done.returncode == 1 and "absolute" in done.stderr
    assert list(home.iterdir()) == [home / ".config"]


def test_the_example_assistant_receives_files_into_the_inbox():
    """What the Assistant downloads lands in the default root's .inbox/<source>/, inside the folder
    files may be sent from, so a received file can be passed on without copying it first."""
    yaml = pytest.importorskip("hermes_yaml")     # the runtime's loader, as test_example_configs uses
    example = HERE.parents[2] / "agents" / "assistant" / "config.example.yaml"
    config = yaml.safe_load(example.read_text(encoding="utf-8"))
    for source in ("signal", "telegram", "discord", "whatsapp", "google"):
        settings = config["plugins"]["entries"][f"{source}-tools"]["settings"]
        assert settings["download_dir"] == f"~/Workspaces/.inbox/{source}", source
    assert config["screen_listen"]["record_dir"] == "~/Workspaces/.inbox/recordings"


@pytest.mark.skipif(not Path("/usr/bin/python3").exists(), reason="no system python")
def test_the_launcher_runs_it_on_the_system_interpreter(home):
    """The whole run on the system's python3 (3.9 on macOS)."""
    env = {"HOME": str(home), "PATH": "/usr/bin:/bin", "WS_INIT_CLI": str(INIT)}
    done = subprocess.run(["bash", str(LAUNCHER)], env=env, capture_output=True, text=True)
    assert done.returncode == 0, done.stderr
    assert (home / "Workspaces" / ".inbox").is_dir()
