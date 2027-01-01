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
    for name in ("XDG_CONFIG_HOME", "DESK_TOOLS_LAYOUT_FILE", "WORKSPACES_ROOT"):
        monkeypatch.delenv(name, raising=False)
    return tmp_path


def made(**changed):
    """The default layout with these keys changed."""
    return {**wl.DEFAULT, **changed}


def without(key):
    return {name: value for name, value in wl.DEFAULT.items() if name != key}


def write(home, data):
    path = home / ".config" / "desk-tools" / "layout.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(data if isinstance(data, str) else json.dumps(data), encoding="utf-8")
    return path


def test_without_a_file_the_public_defaults_apply(isolated):
    layout = wl.load()
    assert layout.root == isolated / "Workspaces" and layout.source is None
    assert layout.names == ("Projects", "Personal") and layout.projects.name == "Projects"
    assert [a.sensitive for a in layout.areas] == [False, True]
    assert layout.records is None and layout.people is None


def test_a_file_sets_root_and_areas(isolated):
    path = write(isolated, made(root="~/Work", areas=[
        {"name": "Clients"}, {"name": "Home", "audience": "restricted"}, {"name": "Lab", "audience": "private"}]))
    layout = wl.load()
    assert layout.root == isolated / "Work" and layout.source == path
    assert layout.names == ("Clients", "Home", "Lab") and layout.projects.name == "Clients"
    assert [a.sensitive for a in layout.areas] == [False, True, False]


def test_a_file_names_the_folders_of_the_records(isolated):
    write(isolated, made(records={"folder": "records"}, people={"folder": "people"}))
    layout = wl.load()
    assert (layout.records, layout.people) == ("records", "people")
    assert (layout.as_dict()["records"], layout.as_dict()["people"]) == ("records", "people")


@pytest.mark.parametrize("given, closed", [
    pytest.param({}, ("Personal",), id="no-records"),
    pytest.param({"records": {"folder": "records"}}, ("Personal", "records"), id="of-projects"),
    pytest.param({"people": {"folder": "people"}}, ("Personal", "people"), id="of-people"),
    pytest.param({"records": {"folder": "records"}, "people": {"folder": "people"}, "areas": [{"name": "Projects"}]},
                 ("records", "people"), id="no-sensitive-area"),
    pytest.param({"inbox": {"folder": ".inbox", "audience": "restricted"}}, ("Personal",), id="the-inbox-is-open"),
])
def test_closed_are_the_sensitive_areas_and_the_records(isolated, given, closed):
    write(isolated, made(**given))
    assert wl.load().closed == closed


def test_a_byte_order_mark_is_passed_over(isolated):
    write(isolated, "\ufeff" + json.dumps(made(root="/x")))
    assert wl.load().root == Path("/x")


@pytest.mark.parametrize("areas, projects", [
    pytest.param([{"name": "Home", "audience": "restricted"}, {"name": "Clients"}, {"name": "Lab"}], "Clients",
                 id="first-open"),
    pytest.param([{"name": "Home", "audience": "restricted"}, {"name": "Vault", "audience": "restricted"}], "Home",
                 id="all-closed"),
])
def test_the_projects_area_is_the_first_that_is_not_sensitive_else_the_first(isolated, areas, projects):
    write(isolated, made(areas=areas))
    assert wl.load().projects.name == projects


@pytest.mark.parametrize("project", [{"name": "Site"}, {"name": "Site", "audience": "public"}])
@pytest.mark.parametrize("area, sensitive", [({}, False), ({"audience": "restricted"}, True)])
def test_a_project_with_a_wider_or_no_audience_leaves_its_area_as_it_is(isolated, area, sensitive, project):
    write(isolated, made(areas=[{"name": "A", **area, "projects": [project]}]))
    assert wl.load().area("A").sensitive is sensitive


def test_xdg_config_home_and_an_explicit_file_are_honoured(isolated, monkeypatch):
    xdg = isolated / "xdg"
    (xdg / "desk-tools").mkdir(parents=True)
    (xdg / "desk-tools" / "layout.json").write_text(json.dumps(made(root="/x")))
    monkeypatch.setenv("XDG_CONFIG_HOME", str(xdg))
    assert wl.load().root == Path("/x")
    named = isolated / "other.json"
    named.write_text(json.dumps(made(root="/y")))
    monkeypatch.setenv("DESK_TOOLS_LAYOUT_FILE", str(named))
    assert wl.load().root == Path("/y") and wl.config_path() == named


def test_workspaces_root_overrides_the_file(isolated, monkeypatch):
    write(isolated, made(root="/from-file"))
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
    path = isolated / ".config" / "desk-tools" / "layout.json"
    path.parent.mkdir(parents=True)
    path.symlink_to(isolated / "gone.json")
    with pytest.raises(wl.LayoutError, match="cannot read"):
        wl.load()


@pytest.mark.parametrize("data, message", [
    ("{not json", "cannot read"),
    ('{"version": 1, "areas": [], "areas": []}', "gives a key twice"),
    ([], "the layout must be an object"),
    (without("version"), "version must be 1"),
    (made(version=2), "version must be 1"),
    (made(version=True), "version must be 1"),
    (without("root"), "non-empty path"),
    (made(root="relative/path"), "absolute"),
    (made(root=""), "non-empty path"),
    (without("drafts"), "drafts.folder must be .agent"),
    (made(drafts={"folder": "drafts"}), "drafts.folder must be .agent"),
    (without("inbox"), "inbox.folder must be .inbox"),
    (made(inbox={"folder": "inbox"}), "inbox.folder must be .inbox"),
    (made(inbox={"folder": ".inbox", "audience": None}), "inbox.audience must be one of"),
    (made(drafts={"folder": ".agent", "audience": "restricted"}), "every agent works there"),
    (without("trash"), "trash.folder must be given"),
    (without("areas"), "non-empty list"),
    (made(areas=[]), "non-empty list"),
    (made(areas=[{"name": "A"}, {"name": "a"}]), "two things at the root"),
    (made(areas=[{"name": "Caf\u00e9"}, {"name": "Cafe\u0301", "audience": "restricted"}]), "two things at the root"),
    (made(people={"folder": "projects"}), "two things at the root"),
    (made(records={"folder": "log"}, people={"folder": "Log"}), "two things at the root"),
    (made(records={"folder": ".trash"}), "two things at the root"),
    (made(people={"folder": ".agent"}), "two things at the root"),
    (made(areas=[{"name": ".hidden"}]), "must not start with"),
    (made(areas=[{"name": "a/b"}]), "plain folder name"),
    (made(areas=[{"name": "A", "audience": "secret"}]), "audience must be one of"),
    (made(areas=[{"name": "A", "audience": None}]), "audience must be one of"),
    (made(areas=[{"name": "A", "projects": {}}]), "projects must be a list"),
    (made(areas=[{"name": "A", "projects": [{"name": "P", "audience": "secret"}]}]), "audience must be one of"),
    (made(areas=[{"name": "A", "projects": [{"name": "P", "audience": None}]}]), "audience must be one of"),
    (made(areas=[{"name": "A", "projects": [{"name": "P", "audience": "restricted"}]}]), "in an area that is not"),
    (made(rooot="/x"), "the layout: unknown key"),
    (made(areas=[{"name": "A", "role": "projects"}]), "unknown key.*role"),
    (made(areas=[{"name": "A", "sensitive": True}]), "unknown key.*sensitive"),
    (made(areas=[{"name": "A", "projects": [{"name": "P", "path": "x"}]}]), "unknown key.*path"),
    (made(drafts={"folder": ".agent", "path": "x"}), "drafts: unknown key"),
    (made(inbox={"folder": ".inbox", "path": "x"}), "inbox: unknown key"),
    (made(records={"folder": "records", "audience": "private"}), "records: unknown key"),
    (made(people={"folder": "people", "audience": "private"}), "people: unknown key"),
])
def test_an_invalid_file_is_refused(isolated, data, message):
    write(isolated, data)
    with pytest.raises(wl.LayoutError, match=message):
        wl.load()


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
    write(isolated, made(root=str(isolated / "link")))
    assert wl.load().in_job_folder(isolated.resolve() / "real" / ".agent" / "20260101-job" / "x.md")


def run_cli(isolated, *args):
    env = {"HOME": str(isolated), "PATH": "/usr/bin:/bin"}
    return subprocess.run([sys.executable, str(MODULE), *args], env=env, capture_output=True, text=True)


def test_the_cli_prints_the_layout(isolated):
    data = json.loads(run_cli(isolated).stdout)
    assert data == {"root": str(isolated / "Workspaces"), "source": None, "records": None, "people": None, "areas": [
        {"name": "Projects", "sensitive": False},
        {"name": "Personal", "sensitive": True}]}
    assert run_cli(isolated, "--root").stdout.strip() == str(isolated / "Workspaces")
    assert run_cli(isolated, "--areas").stdout.split() == ["Projects", "Personal"]
    assert run_cli(isolated, "--projects").stdout.strip() == "Projects"
    assert run_cli(isolated, "--path").stdout.strip() == str(isolated / ".config" / "desk-tools" / "layout.json")
    assert run_cli(isolated, "--lines").stdout.split("\n")[:-1] == [str(isolated / "Workspaces"), "Projects",
                                                                    "Projects", "Personal"]
    write(isolated, made(root="nope"))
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
    write(isolated, made(root=str(isolated / "Elsewhere")))
    assert getattr(module, getter)() == isolated / "Elsewhere"
    write(isolated, made(root="relative"))
    with pytest.raises(getattr(module, error), match="cannot tell where the workspace is"):
        getattr(module, getter)()


def test_recordings_default_to_the_layout_inbox(isolated):
    record = _load("layout_record", PLUGINS / "inspection" / "screen-listen" / "record.py")
    write(isolated, made(root=str(isolated / "W")))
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
