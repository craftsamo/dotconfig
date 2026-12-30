"""workspace_layout: without a file the public defaults apply, a file overrides root and areas,
WORKSPACES_ROOT overrides the root, an invalid file is refused rather than guessed around, and the
defaults match what the workspace tools use today."""

import importlib.util
import json
from pathlib import Path
import subprocess
import sys

import pytest

HERE = Path(__file__).resolve().parent
MODULE = HERE.parent / "workspace_layout.py"
PLUGINS = HERE.parents[1]
spec = importlib.util.spec_from_file_location("workspace_layout_under_test", MODULE)
wl = importlib.util.module_from_spec(spec)
spec.loader.exec_module(wl)


@pytest.fixture(autouse=True)
def isolated(tmp_path, monkeypatch):
    monkeypatch.setenv("HOME", str(tmp_path))
    for name in ("XDG_CONFIG_HOME", "WORKSPACES_LAYOUT", "WORKSPACES_ROOT"):
        monkeypatch.delenv(name, raising=False)
    return tmp_path


def write(home, data):
    path = home / ".config" / "workspaces" / "layout.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(data if isinstance(data, str) else json.dumps(data), encoding="utf-8")
    return path


def test_without_a_file_the_public_defaults_apply(isolated):
    layout = wl.load()
    assert layout.root == isolated / "Workspaces" and layout.source is None
    assert layout.names == ("Projects", "Personal") and layout.projects.name == "Projects"
    assert [a.sensitive for a in layout.areas] == [False, True]


def test_a_file_sets_root_and_areas(isolated):
    path = write(isolated, {"root": "~/Work", "areas": [
        {"name": "Clients", "role": "projects"}, {"name": "Home", "role": "personal", "sensitive": True},
        {"name": "Lab", "role": "personal"}]})
    layout = wl.load()
    assert layout.root == isolated / "Work" and layout.source == path
    assert layout.names == ("Clients", "Home", "Lab") and layout.projects.name == "Clients"
    assert layout.area("Lab").sensitive is False


def test_a_file_may_set_only_the_root(isolated):
    write(isolated, {"root": "/srv/ws"})
    layout = wl.load()
    assert layout.root == Path("/srv/ws") and layout.names == ("Projects", "Personal")


def test_xdg_config_home_and_an_explicit_file_are_honoured(isolated, monkeypatch):
    xdg = isolated / "xdg"
    (xdg / "workspaces").mkdir(parents=True)
    (xdg / "workspaces" / "layout.json").write_text(json.dumps({"root": "/x"}))
    monkeypatch.setenv("XDG_CONFIG_HOME", str(xdg))
    assert wl.load().root == Path("/x")
    named = isolated / "other.json"
    named.write_text(json.dumps({"root": "/y"}))
    monkeypatch.setenv("WORKSPACES_LAYOUT", str(named))
    assert wl.load().root == Path("/y") and wl.config_path() == named


def test_workspaces_root_overrides_the_file(isolated, monkeypatch):
    write(isolated, {"root": "/from-file"})
    monkeypatch.setenv("WORKSPACES_ROOT", str(isolated / "elsewhere"))
    layout = wl.load()
    assert layout.root == isolated / "elsewhere" and layout.names == ("Projects", "Personal")


def test_a_relative_workspaces_root_is_taken_from_the_working_directory(isolated, monkeypatch):
    """As the scanners always took it; the result is absolute, so it can bound sends."""
    monkeypatch.chdir(isolated)
    monkeypatch.setenv("WORKSPACES_ROOT", "fixture/ws")
    assert wl.load().root == isolated / "fixture" / "ws"


def test_a_layout_link_to_a_missing_file_is_refused_not_ignored(isolated):
    """A broken link must not fall back to the defaults, which could widen a narrowed root."""
    path = isolated / ".config" / "workspaces" / "layout.json"
    path.parent.mkdir(parents=True)
    path.symlink_to(isolated / "gone.json")
    with pytest.raises(wl.LayoutError, match="cannot read"):
        wl.load()


@pytest.mark.parametrize("data, message", [
    ("{not json", "cannot read"),
    ([], "JSON object"),
    ({"root": "relative/path"}, "absolute"),
    ({"root": ""}, "non-empty"),
    ({"areas": []}, "non-empty list"),
    ({"areas": [{"name": "A", "role": "personal"}]}, "exactly one area"),
    ({"areas": [{"name": "A", "role": "projects"}, {"name": "B", "role": "projects"}]}, "exactly one area"),
    ({"areas": [{"name": "A", "role": "projects"}, {"name": "a", "role": "personal"}]}, "listed twice"),
    ({"areas": [{"name": ".hidden", "role": "projects"}]}, "plain folder name"),
    ({"areas": [{"name": "a/b", "role": "projects"}]}, "plain folder name"),
    ({"areas": [{"name": "A", "role": "work"}]}, "role must be"),
    ({"areas": [{"name": "A", "role": "projects", "sensitive": "yes"}]}, "true or false"),
    ({"areas": [{"name": "A", "role": "projects", "path": "x"}]}, "unknown key"),
    ({"rooot": "/x"}, "unknown key"),
])
def test_an_invalid_file_is_refused(isolated, data, message):
    write(isolated, data)
    with pytest.raises(wl.LayoutError, match=message):
        wl.load()


def test_area_of_and_sensitive_follow_the_path(isolated):
    layout = wl.load()
    root = isolated / "Workspaces"
    assert layout.area_of(root / "Personal" / "Garden" / "data" / "x.csv").name == "Personal"
    assert layout.sensitive(root / "Personal" / "Garden") is True
    assert layout.sensitive(root / "Projects" / "Acme" / "docs") is False
    assert layout.area_of(root / ".inbox" / "a.pdf") is None
    assert layout.area_of(root) is None and layout.area_of(isolated / "elsewhere") is None
    assert layout.area_of(root / "Projects" / ".." / "Personal" / "x").name == "Personal"
    assert layout.area_of("~/Workspaces/Personal/x").name == "Personal"


@pytest.mark.parametrize("path, inside", [
    pytest.param("Workspaces/.agent/20260101-job/x.md", True, id="root-job"),
    pytest.param("Workspaces/.agent/20260101-job/sub/deep/x.md", True, id="root-job-deep"),
    pytest.param("Workspaces/Projects/Group/.agent/20260101-job/x.md", True, id="group-job"),
    pytest.param("Workspaces/.AGENT/20260101-job/x.md", True, id="root-job-other-case"),
    pytest.param("WORKSPACES/projects/Group/.Agent/20260101-job/x.md", True, id="group-job-other-case"),
    pytest.param("Workspaces/.agent/20260101-job", False, id="job-folder-itself"),
    pytest.param("Workspaces/Projects/Group/.agent/20260101-job", False, id="group-job-folder-itself"),
    pytest.param("Workspaces/.agent/x.md", False, id="directly-in-root-agent"),
    pytest.param("Workspaces/Projects/Group/.agent/x.md", False, id="directly-in-group-agent"),
    pytest.param("Workspaces/Personal/Group/.agent/20260101-job/x.md", False, id="sensitive-area"),
    pytest.param("Workspaces/personal/Group/.agent/20260101-job/x.md", False, id="sensitive-area-other-case"),
    pytest.param("Workspaces/Projects/Group/docs/x.md", False, id="group-own-file"),
    pytest.param("Workspaces/Projects/Group/x/.agent/20260101-job/f", False, id="deeper-agent"),
    pytest.param("Workspaces/Projects/.agent/20260101-job/x.md", False, id="area-agent"),
    pytest.param("Workspaces/Other/Group/.agent/20260101-job/x.md", False, id="no-area"),
    pytest.param("elsewhere/.agent/20260101-job/x.md", False, id="outside-the-root"),
])
def test_in_job_folder_takes_only_what_lies_below_a_job_folder(isolated, path, inside):
    assert wl.load().in_job_folder(isolated / path) is inside


def test_in_job_folder_follows_a_root_that_is_a_link(isolated):
    (isolated / "real").mkdir()
    (isolated / "link").symlink_to(isolated / "real")
    write(isolated, {"root": str(isolated / "link")})
    assert wl.load().in_job_folder(isolated.resolve() / "real" / ".agent" / "20260101-job" / "x.md")


def run_cli(isolated, *args):
    env = {"HOME": str(isolated), "PATH": "/usr/bin:/bin"}
    return subprocess.run([sys.executable, str(MODULE), *args], env=env, capture_output=True, text=True)


def test_the_cli_prints_the_layout(isolated):
    data = json.loads(run_cli(isolated).stdout)
    assert data == {"root": str(isolated / "Workspaces"), "source": None, "areas": [
        {"name": "Projects", "role": "projects", "sensitive": False},
        {"name": "Personal", "role": "personal", "sensitive": True}]}
    assert run_cli(isolated, "--root").stdout.strip() == str(isolated / "Workspaces")
    assert run_cli(isolated, "--areas").stdout.split() == ["Projects", "Personal"]
    assert run_cli(isolated, "--projects").stdout.strip() == "Projects"
    assert run_cli(isolated, "--path").stdout.strip() == str(isolated / ".config" / "workspaces" / "layout.json")
    assert run_cli(isolated, "--lines").stdout.split("\n")[:-1] == [str(isolated / "Workspaces"), "Projects",
                                                                    "Projects", "Personal"]
    write(isolated, {"root": "nope"})
    bad = run_cli(isolated, "--root")
    assert bad.returncode == 1 and "absolute" in bad.stderr


@pytest.mark.skipif(not Path("/usr/bin/python3").exists(), reason="no system python")
def test_the_system_interpreter_runs_it(isolated):
    """The ws-* launchers run python3 from PATH, which may be the system's 3.9."""
    done = subprocess.run(["/usr/bin/python3", str(MODULE), "--areas"], env={"HOME": str(isolated)},
                          capture_output=True, text=True)
    assert done.returncode == 0, done.stderr
    assert done.stdout.split() == ["Projects", "Personal"]


def _load(name, path):
    s = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(s)
    s.loader.exec_module(m)
    return m


BOUNDARIES = [
    ("social/note-access/na.py", "default_attach_root", "NoteError"),
]


@pytest.fixture(scope="module")
def boundary_modules():
    """Each sender's engine, loaded once (their imports are heavy); the layout is read per call."""
    return {path: _load(f"layout_boundary_{i}", PLUGINS / path) for i, (path, _, _) in enumerate(BOUNDARIES)}


@pytest.mark.parametrize("path, getter, error", BOUNDARIES)
def test_what_a_message_may_attach_follows_the_layout_root(isolated, boundary_modules, path, getter, error):
    """Unpinned, the send and attach boundary is the layout's root; an invalid layout refuses the
    send instead of falling back to a guessed folder."""
    module = boundary_modules[path]
    write(isolated, {"root": str(isolated / "Elsewhere")})
    assert getattr(module, getter)() == isolated / "Elsewhere"
    write(isolated, {"root": "relative"})
    with pytest.raises(getattr(module, error), match="cannot tell where the workspace is"):
        getattr(module, getter)()


def test_recordings_default_to_the_layout_inbox(isolated):
    record = _load("layout_record", PLUGINS / "inspection" / "screen-listen" / "record.py")
    write(isolated, {"root": str(isolated / "W")})
    assert record.default_record_dir() == isolated / "W" / ".inbox" / "recordings"


def test_the_workspace_tools_follow_the_layout(isolated, monkeypatch):
    """The draft and repository scanners walk the layout's areas under its root, and the registry
    places project Groups in its projects area."""
    root = isolated / "W"
    write(isolated, made(root=str(root), areas=[{"name": "Clients"}, {"name": "Home", "audience": "restricted"}]))
    (root / "Home" / "Garden" / "github" / "ledger").mkdir(parents=True)
    (root / "Projects" / "Old" / "github" / "stray").mkdir(parents=True)   # not an area here
    repos = _load("layout_repos", PLUGINS / "workspace" / "workspace-repos" / "repos.py")
    assert repos.default_root() == root
    assert [group for group, _ in repos._entries(root)] == ["Home/Garden"]
