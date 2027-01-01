import asyncio
import base64
import importlib
import importlib.util
import json
from pathlib import Path
import types

import pytest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("file_scope_test", ROOT / "__init__.py")
plugin = importlib.util.module_from_spec(spec)
spec.loader.exec_module(plugin)

AREAS = [
    {"name": "Projects"},
    {"name": "Open"},
    {"name": "Private", "audience": "restricted"},
]
READ_TOOLS = ("read_file", "search_files")
WRITE_FORMS = ("write_file", "patch", "update", "add", "delete", "move_from", "move_to")
FILE_TOOLS = ("write_file", "patch", "read_file", "search_files")

# Places are named relative to the fixture's base directory.
JOB = "Workspaces/.agent/20260101-job"
HOME = "hermes/profiles/searcher"
JOB_PLACES = (
    f"{JOB}/x.md",
    f"{JOB}/sub/deep/x.md",
    "Workspaces/Projects/Group/.agent/20260101-job/x.md",
    "Workspaces/Open/Group/.agent/20260101-job/x.md",
)
NOT_JOB_PLACES = (
    "Workspaces",
    "Workspaces/x.md",
    "Workspaces/.agent",
    "Workspaces/.agent/x.md",
    JOB,
    "Workspaces/.inbox/x.md",
    "Workspaces/.registry/people.csv",
    "Workspaces/Projects/Group/x.md",
    "Workspaces/Projects/Group/.agent/x.md",
    "Workspaces/Projects/.agent/20260101-job/x.md",
    "Workspaces/Projects/Group/github/repo/.agent/x/y.md",
    "Workspaces/Private/Group/.agent/20260101-job/x.md",
    "Workspaces/Private/.agent/20260101-job/x.md",
    "Workspaces/Other/Group/.agent/20260101-job/x.md",
    ".agent/20260101-job/x.md",
    "outside.md",
    f"{HOME}/scripts/x.sh",
    "hermes/profiles/other/scripts/x.sh",
)
READABLE = (
    "Workspaces/.agent",
    f"{JOB}/x.md",
    "Workspaces/.agent/x.md",
    "Workspaces/Projects",
    "Workspaces/Projects/Group/docs/a.md",
    "Workspaces/Projects/Group/github/repo/.agent/x/y.md",
    "Workspaces/Open/Group/a.md",
    HOME,
    f"{HOME}/scripts/x.sh",
    f"{HOME}/cache/web/page.md",
)
UNREADABLE = (
    "Workspaces",
    "Workspaces/x.md",
    "Workspaces/.inbox/x.md",
    "Workspaces/.registry/people.csv",
    "Workspaces/.agents/x.md",
    "Workspaces/Private",
    "Workspaces/Private/Group/a.md",
    "Workspaces/Private/Group/.agent/20260101-job/x.md",
    "Workspaces/Other/a.md",
    "outside.md",
    "hermes",
    "hermes/config.yaml",
    "hermes/profiles/other/SOUL.md",
)
READABLE_FILES = tuple(place for place in READABLE if Path(place).suffix)
PNG = base64.b64decode(
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg==")


@pytest.fixture(autouse=True)
def base(tmp_path, monkeypatch):
    base = tmp_path.resolve()
    (base / "Workspaces").mkdir()
    (base / HOME).mkdir(parents=True)
    layout = base / "layout.json"
    layout.write_text(json.dumps(
        {**plugin.workspace_layout.DEFAULT, "root": str(base / "Workspaces"), "areas": AREAS}))
    monkeypatch.setenv("DESK_TOOLS_LAYOUT_FILE", str(layout))
    monkeypatch.setenv("HERMES_HOME", str(base / HOME))
    for name in ("WORKSPACES_ROOT", "TERMINAL_ENV", "TERMINAL_CWD", "HERMES_SESSION_KEY"):
        monkeypatch.delenv(name, raising=False)
    return base


def runtime(name):
    """A runtime module by the name the guard relies on: skipped without a runtime, a failure where only it is gone."""
    pytest.importorskip("hermes_constants", reason="needs the Hermes runtime")
    return importlib.import_module(name)


@pytest.fixture
def task_in():
    """Registers a task whose directory is the one given, and returns its id."""
    terminal = runtime("tools.terminal_tool")
    registered = []

    def register(directory):
        directory.mkdir(parents=True, exist_ok=True)
        task_id = f"file-scope-task-{len(registered)}"
        terminal.register_task_env_overrides(task_id, {"cwd": str(directory)})
        registered.append(task_id)
        return task_id

    yield register
    for task_id in registered:
        terminal.clear_task_env_overrides(task_id)


def gate(tool, task_id=None, **args):
    return plugin.gate(tool_name=tool, args=args, task_id=task_id)


def write(form, path, base, task_id=None, call=gate):
    """One write of ``path`` in the named form; a move's other side is a job place."""
    other = base / JOB / "other.md"
    if form == "write_file":
        return call("write_file", task_id, path=str(path), content="x")
    if form == "patch":
        return call("patch", task_id, path=str(path), old_string="a", new_string="b")
    header = {"update": f"Update File: {path}", "add": f"Add File: {path}", "delete": f"Delete File: {path}",
              "move_from": f"Move File: {path} -> {other}", "move_to": f"Move File: {other} -> {path}"}[form]
    return call("patch", task_id, patch=f"*** Begin Patch\n*** {header}\n*** End Patch\n")


def blocked(result):
    return isinstance(result, dict) and result["action"] == "block"


def handed(path):
    """The directive that hands a read to the runtime as judged."""
    return {"action": "modify", "args": {"path": str(path)}}


def made(path):
    """``path``, made to exist: a directory unless its name has a suffix."""
    if path.suffix:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("x")
    else:
        path.mkdir(parents=True, exist_ok=True)
    return path


@pytest.mark.parametrize("place", JOB_PLACES)
@pytest.mark.parametrize("form", WRITE_FORMS)
def test_a_write_in_a_job_folder_goes_through(base, form, place):
    assert write(form, base / place, base) is None


@pytest.mark.parametrize("place", NOT_JOB_PLACES)
@pytest.mark.parametrize("form", WRITE_FORMS)
def test_a_write_anywhere_else_is_blocked(base, form, place):
    result = write(form, base / place, base)
    assert blocked(result) and str(base / place) in result["message"]
    assert "writes files only in a job folder" in result["message"]


@pytest.mark.parametrize("place", READABLE)
@pytest.mark.parametrize("tool", READ_TOOLS)
def test_a_read_of_an_existing_allowed_place_is_handed_over(base, tool, place):
    assert gate(tool, path=str(made(base / place))) == handed(base / place)


@pytest.mark.parametrize("tool", READ_TOOLS)
def test_a_read_of_a_missing_allowed_path_is_blocked(base, tool):
    root = base / "Workspaces"
    path = f"{base / JOB}/none.md"
    assert gate(tool, path=path) == {"action": "block", "message": (
        f"{tool}: not run. {path} does not exist. Give one existing path in {root}/.agent, {root}/Projects, "
        f"{root}/Open or this agent's own Hermes home.")}


@pytest.mark.parametrize("tool", READ_TOOLS)
@pytest.mark.parametrize("separator", (" ", ",", "\n"))
def test_several_paths_in_one_text_are_blocked(base, tool, separator):
    (base / JOB).mkdir(parents=True)
    for other in (made(base / "Workspaces/Private"), made(base / "outside.md")):
        result = gate(tool, path=f"{base / JOB}/none{separator}{other}")
        assert blocked(result) and "does not exist" in result["message"]


@pytest.mark.parametrize("tool", READ_TOOLS)
def test_one_existing_file_whose_name_looks_like_two_paths_is_read(base, tool):
    path = made(base / JOB / "a b,c.md")
    assert gate(tool, path=str(path)) == handed(path)


@pytest.mark.parametrize("tool", READ_TOOLS)
@pytest.mark.parametrize("path", ("", "  "))
def test_a_blank_path_is_the_tasks_own_directory(base, task_in, tool, path):
    assert gate(tool, task_in(base / JOB), path=path) == handed(base / JOB)
    result = gate(tool, task_in(base / "Workspaces"), path=path)
    assert blocked(result) and "and . is outside them" in result["message"]


@pytest.mark.parametrize("args", ({}, {"path": None}, {"path": 3}))
def test_a_read_file_path_the_runtime_refuses_itself_passes(args):
    assert gate("read_file", **args) is None


@pytest.mark.parametrize("path", (3, [], ["/etc", "/tmp"]))
def test_a_search_path_that_is_no_text_is_blocked(path):
    result = gate("search_files", pattern="x", path=path)
    assert blocked(result) and "does not exist. Give one existing path" in result["message"]


@pytest.mark.parametrize("tool", FILE_TOOLS)
def test_a_file_the_tool_reaches_elsewhere_is_outside(base, monkeypatch, tool):
    path = str(made(base / JOB / "x.md"))
    monkeypatch.setattr(plugin.file_targets, "targets", lambda *args: [plugin.file_targets.Target(path, None)])
    result = gate(tool, path=path)
    assert blocked(result) and f"{path} is outside" in result["message"]


def test_a_move_split_over_two_lines_is_blocked(base):
    """The runtime joins the lines, so the move would take the file out of the sensitive area."""
    header = f"*** Move File: {base}/Workspaces/Private/secret.md ->\n{base / JOB}/stolen.md"
    result = gate("patch", patch=f"*** Begin Patch\n{header}\n*** End Patch\n")
    assert blocked(result) and result["message"].startswith("patch: not run. Put each")


@pytest.mark.parametrize("place", UNREADABLE)
@pytest.mark.parametrize("tool", READ_TOOLS)
def test_a_read_anywhere_else_is_blocked(base, tool, place):
    result = gate(tool, path=str(base / place))
    assert blocked(result) and str(base / place) in result["message"]
    assert "reads files only in" in result["message"]


def test_the_refusals_name_what_is_allowed(base):
    root = base / "Workspaces"
    assert gate("write_file", path="/nowhere/x.md")["message"] == (
        f"write_file: not run. This agent writes files only in a job folder, {root}/.agent/<YYYYMMDD>-<job>/ or "
        f"<Group>/.agent/<YYYYMMDD>-<job>/ under {root}/Projects, {root}/Open, and /nowhere/x.md is outside one. "
        "Save it in a job folder and say where in your reply.")
    assert gate("search_files", path="/nowhere")["message"] == (
        f"search_files: not run. This agent reads files only in {root}/.agent, {root}/Projects, {root}/Open and its "
        "own Hermes home, and /nowhere is outside them.")


def test_without_an_open_area_the_refusals_leave_the_areas_out(base):
    root = base / "Workspaces"
    (base / "layout.json").write_text(json.dumps(
        {**plugin.workspace_layout.DEFAULT, "root": str(root),
         "areas": [{"name": "Projects", "audience": "restricted"}]}))
    assert f"a job folder, {root}/.agent/<YYYYMMDD>-<job>/, and /nowhere is outside one." in gate(
        "write_file", path="/nowhere")["message"]
    assert f"only in {root}/.agent and its own Hermes home, and /nowhere" in gate(
        "read_file", path="/nowhere")["message"]
    assert blocked(write("write_file", root / "Projects/Group/.agent/j/x.md", base))


def test_one_outside_path_among_several_blocks_the_patch(base):
    body = f"*** Add File: {base / JOB}/a.md\n+x\n*** Add File: {base}/outside.md\n+x\n"
    result = gate("patch", patch=body)
    assert blocked(result) and f"{base}/outside.md is outside one" in result["message"]


@pytest.mark.parametrize("form", WRITE_FORMS)
def test_dot_dot_is_followed_before_the_write_is_judged(base, form):
    (base / JOB).mkdir(parents=True)
    assert blocked(write(form, f"{base / JOB}/../x.md", base))
    assert blocked(write(form, f"{base / JOB}/../../Private/Group/a.md", base))
    assert write(form, f"{base}/Workspaces/.inbox/../.agent/20260101-job/x.md", base) is None


@pytest.mark.parametrize("tool", READ_TOOLS)
def test_dot_dot_is_followed_before_the_read_is_judged(base, tool):
    (base / JOB).mkdir(parents=True)
    assert blocked(gate(tool, path=f"{base / JOB}/../../Private/Group/a.md"))
    assert blocked(gate(tool, path=f"{base}/Workspaces/Projects/.."))


def linked(base, name, target):
    link = base / name
    link.parent.mkdir(parents=True, exist_ok=True)
    link.symlink_to(base / target)
    return link


@pytest.mark.parametrize("form", WRITE_FORMS)
@pytest.mark.parametrize("target", ("outside.md", "Workspaces/Private/Group/a.md", "Workspaces/Projects/Group/a.md"))
def test_a_link_that_leaves_the_job_folder_is_blocked_whatever_is_done_to_it(base, form, target):
    assert blocked(write(form, linked(base, f"{JOB}/link.md", target), base))


@pytest.mark.parametrize("form", WRITE_FORMS)
def test_a_link_within_the_job_folder_is_written_through_but_neither_deleted_nor_moved(base, form):
    """The runtime shows what a deleted link leads to, and a relative one leads elsewhere once it is moved."""
    link = base / JOB / "sub" / "link.md"
    link.parent.mkdir(parents=True)
    link.symlink_to("../x.md")
    result = write(form, link, base)
    if form in ("delete", "move_from", "move_to"):
        assert blocked(result) and "is a link" in result["message"]
    else:
        assert result is None


@pytest.mark.parametrize("form", WRITE_FORMS)
def test_a_write_below_a_linked_directory_that_leaves_the_job_folder_is_blocked(base, form):
    (base / "elsewhere").mkdir()
    link = linked(base, f"{JOB}/dir", "elsewhere")
    assert blocked(write(form, link / "x.md", base))


@pytest.mark.parametrize("tool", READ_TOOLS)
@pytest.mark.parametrize("target", ("outside.md", "Workspaces/Private/Group/a.md", "Workspaces/.registry/people.csv"))
def test_a_read_through_a_link_that_leaves_the_allowed_places_is_blocked(base, tool, target):
    assert blocked(gate(tool, path=str(linked(base, f"{JOB}/link.md", target))))


def test_a_link_in_the_home_that_leads_out_of_it_is_judged_where_it_leads(base):
    assert blocked(gate("read_file", path=str(linked(base, f"{HOME}/SOUL.md", "repo/SOUL.md"))))


def test_a_link_from_outside_into_a_job_folder_is_judged_by_what_acts(base):
    (base / JOB).mkdir(parents=True)
    link = linked(base, "shortcut.md", f"{JOB}/x.md")
    assert write("write_file", link, base) is None
    made(base / JOB / "x.md")
    assert gate("read_file", path=str(link)) == handed(base / JOB / "x.md")
    assert blocked(write("delete", link, base))
    assert blocked(write("move_from", link, base))


def test_the_case_of_the_letters_does_not_matter(base):
    root = str(base / "Workspaces")
    assert write("write_file", f"{root.upper()}/.AGENT/20260101-job/x.md", base) is None
    assert write("write_file", f"{root}/PROJECTS/Group/.Agent/20260101-job/x.md", base) is None
    made(base / "Workspaces/Projects/Group/a.md")
    assert gate("read_file", path=f"{root}/projects/Group/a.md") == handed(f"{root}/projects/Group/a.md")
    assert blocked(gate("read_file", path=f"{root}/private/Group/a.md"))
    assert blocked(write("write_file", f"{root}/PRIVATE/Group/.agent/20260101-job/x.md", base))


def test_a_relative_path_is_judged_where_the_task_anchors_it(base, task_in):
    in_job, at_root = task_in(base / JOB), task_in(base / "Workspaces")
    assert write("write_file", "x.md", base, in_job) is None
    made(base / JOB / "x.md")
    for tool in READ_TOOLS:
        assert gate(tool, in_job, path="x.md") == handed(base / JOB / "x.md")
    assert blocked(write("write_file", "x.md", base, at_root))
    assert blocked(gate("read_file", at_root, path="x.md"))
    assert write("add", ".agent/20260101-job/x.md", base, at_root) is None
    assert blocked(write("add", "../../x.md", base, in_job))


@pytest.mark.parametrize("args", ({}, {"path": None}, {"path": "  "}))
def test_a_search_without_a_path_is_judged_at_the_tasks_directory(base, task_in, args):
    assert gate("search_files", task_in(base / JOB), pattern="x", **args) == handed(base / JOB)
    result = gate("search_files", task_in(base / "Workspaces"), pattern="x", **args)
    assert blocked(result) and "and . is outside them" in result["message"]


@pytest.mark.parametrize("tool", FILE_TOOLS)
def test_an_unreadable_layout_blocks_the_file_tools(base, tool):
    (base / "layout.json").write_text("not json")
    assert gate(tool, path=str(base / JOB / "x.md")) == {"action": "block", "message": plugin.UNCHECKED_MESSAGE}


@pytest.mark.parametrize("tool", FILE_TOOLS)
def test_a_path_that_cannot_be_resolved_blocks_the_call(base, monkeypatch, tool):
    def boom(*args, **kwargs):
        raise RuntimeError("boom")

    monkeypatch.setattr(plugin.file_targets, "targets", boom)
    assert gate(tool, path=str(base / JOB / "x.md")) == {"action": "block", "message": plugin.UNCHECKED_MESSAGE}


@pytest.mark.parametrize("tool", ("web_search", "skill_view", "terminal", "read_fil"))
def test_a_call_that_names_no_place_passes_even_where_nothing_can_be_checked(base, tool):
    assert gate(tool, path="/etc/hosts", command="cat /etc/hosts") is None
    (base / "layout.json").write_text("not json")
    assert gate(tool, path=" ", command="cat /etc/hosts") is None
    assert gate(tool, path="/etc/hosts") == {"action": "block", "message": plugin.UNCHECKED_MESSAGE}


@pytest.mark.parametrize("name", plugin.PLACE_ARGS)
@pytest.mark.parametrize("tool", ("cronjob_manage", "skill_view", "write_file", "read_file", "vision_analyze"))
def test_no_tool_names_a_place_in_a_sensitive_area(base, task_in, tool, name):
    job = str(made(base / JOB / "x.md"))
    private = made(base / "Workspaces/Private/Group")
    at_root = task_in(base / "Workspaces")
    for place in (private, private / "none.md", "Private/Group", linked(base, f"{JOB}/link", "Workspaces/Private")):
        result = gate(tool, at_root, **{"path": job, name: str(place)})
        assert blocked(result) and str(place) in result["message"], place
    if name == "path" and tool in FILE_TOOLS:
        return  # a file tool's own path has a rule of its own
    for place in (job, str(base / "Workspaces"), "Projects/Group", "references/a.md", "", "  ", None, 3):
        assert not blocked(gate(tool, at_root, **{"path": job, name: place})), place


def test_no_tool_names_a_place_among_the_records(base):
    (base / "layout.json").write_text(json.dumps({
        **plugin.workspace_layout.DEFAULT, "root": str(base / "Workspaces"), "areas": AREAS,
        "records": {"folder": ".records"}, "people": {"folder": ".people"}}))
    for name in ("Workspaces/.people", "Workspaces/.people/jane-doe.json", "Workspaces/.records/Private/Group.json"):
        assert blocked(gate("skill_view", file_path=str(made(base / name)))), name
    assert gate("skill_view", file_path=str(made(base / "Workspaces/.inbox/mail/offer.pdf"))) is None


def test_blanks_around_a_place_do_not_hide_it(base):
    """The scheduler takes them off a job's workdir."""
    private = made(base / "Workspaces/Private/Group")
    assert blocked(gate("cronjob_manage", action="create", workdir=f" {private} \n"))


def test_a_place_is_judged_as_it_is_written_too(base, task_in):
    """The reading of the notes keeps the blanks: this one is no absolute path for it, and leads into the area."""
    made(base / "Workspaces/Private/Group")
    assert blocked(gate("skill_view", task_in(base / "Workspaces"), file_path=" /../Private/Group"))


def delegations(image):
    """Every shape in which a delegation hands ``image`` over."""
    task = {"goal": "look", "images": ["https://example.com/a.png", image]}
    as_text = {"goal": "look", "images": json.dumps([image])}
    return ({"tasks": [{"goal": "x"}, task]}, {"tasks": json.dumps([task])}, {"tasks": task}, {"tasks": [json.dumps(task)]},
            {"tasks": json.dumps(task)}, {"tasks": [as_text]}, {"goal": "look", "images": [image]},
            {"goal": "look", "images": f" {image} "}, as_text)


def test_every_image_the_runtime_makes_of_the_arguments_is_judged(base):
    """Through the runtime's own coercion of the arguments and its reading of the images."""
    runtime("tools.delegate_task_tool")
    coerce = runtime("tools.arg_coercion").coerce_tool_args
    read_images = runtime("tools.delegate_tool_tasks")._coerce_task_images
    accepted = 0
    for args in delegations("/nowhere/a.png"):
        coerced = coerce("delegate_task", json.loads(json.dumps(args)))
        tasks = [task for task in coerced.get("tasks") or [coerced] if isinstance(task, dict)]
        lists, error = read_images(tasks, coerced.get("images"))
        assert error is None, args
        images = {image for taken in lists for image in taken or [] if image.startswith("/")}
        assert images <= set(plugin._local_images("delegate_task", args)), args
        accepted += bool(images)
    assert accepted >= 6


@pytest.mark.parametrize("place", (f"{JOB}/a.png", f"{HOME}/images/a.png", "Workspaces/Projects/Group/a.png"))
def test_a_delegation_hands_over_an_image_the_agent_may_read(base, place):
    for args in delegations(str(made(base / place))):
        assert gate("delegate_task", **args) is None, args


def test_a_delegation_with_any_other_local_image_is_blocked(base):
    made(base / JOB)
    link = linked(base, f"{JOB}/link.png", "Workspaces/Private/Group/a.png")
    for image in (base / "Workspaces/Private/Group/a.png", base / "outside.png", link, "a.png", "~/a.png"):
        for args in delegations(str(image)):
            result = gate("delegate_task", **args)
            assert blocked(result) and str(image) in result["message"], args


def test_a_delegation_without_a_local_image_passes(base):
    (base / "layout.json").write_text("not json")
    for args in ({"tasks": [{"goal": "x", "context": "read /etc/hosts"}]}, {"tasks": "not json"}, {"goal": "x"},
                 {"tasks": "3"}, {"tasks": ["not json", "[1]"]},
                 {"goal": "x", "images": ["https://example.com/a.png", "data:image/png;base64,AA=="]},
                 {"goal": "x", "images": [None, 3, " "]}, {"tasks": [None, 3]}):
        assert gate("delegate_task", **args) is None, args
    assert gate("delegate_task", goal="x", images=["/etc/a.png"]) == {
        "action": "block", "message": plugin.UNCHECKED_MESSAGE}


def vision(image, task_id=None, **args):
    return gate("vision_analyze", task_id, image_url=image, question="what is it", **args)


def seen(path):
    """The directive that hands ``vision_analyze`` the image as judged."""
    return {"action": "modify", "args": {"image_url": str(path)}}


@pytest.mark.parametrize("given", ("{}", "file://{}", "FILE://{}", " {} \n", "\tFile://{} "))
@pytest.mark.parametrize("place", READABLE_FILES)
def test_an_image_the_agent_may_read_is_handed_over(base, place, given):
    path = made(base / place)
    assert vision(given.format(path)) == seen(path)


def test_an_image_named_from_home_or_through_a_link_is_handed_over_resolved(base, monkeypatch):
    path = made(base / JOB / "a.png")
    monkeypatch.setenv("HOME", str(base))
    inside = linked(base, f"{JOB}/link.png", f"{JOB}/a.png")
    for image in (f"~/{JOB}/a.png", f"file://~/{JOB}/a.png", str(inside), f"{base / JOB}/../20260101-job/a.png"):
        assert vision(image) == seen(path), image


@pytest.mark.parametrize("given", ("{}", "file://{}"))
@pytest.mark.parametrize("place", UNREADABLE)
def test_an_image_anywhere_else_is_blocked(base, place, given):
    image = given.format(made(base / place))
    result = vision(image)
    assert blocked(result) and f"and {image} is outside them" in result["message"]


@pytest.mark.parametrize("target", ("outside.md", "Workspaces/Private/Group/a.md", "Workspaces/.registry/people.csv"))
def test_an_image_through_a_link_that_leaves_the_allowed_places_is_blocked(base, target):
    made(base / target)
    link = str(linked(base, f"{JOB}/link.png", target))
    result = vision(link)
    assert blocked(result) and f"and {link} is outside them" in result["message"]


@pytest.mark.parametrize("image", ("a.png", "./a.png", " a.png ", "file://a.png", "file://localhost/a.png", "file://",
                                   "~no-such-user/a.png", "ftp://host/a.png", "s3://bucket/a.png",
                                   "HTTPS://example.com/a.png", "DATA://a.png"))
def test_an_image_without_an_absolute_name_is_blocked_wherever_it_would_be_found(base, task_in, monkeypatch, image):
    made(base / JOB / "a.png")
    monkeypatch.chdir(base / JOB)
    result = vision(image, task_in(base / JOB))
    assert blocked(result) and f"and {image} is outside them" in result["message"]


@pytest.mark.parametrize("place", (f"{JOB}/none.png", "Workspaces/Projects/none.png"))
def test_a_missing_image_is_blocked(base, place):
    root = base / "Workspaces"
    image = f"file://{base / place}"
    assert vision(image) == {"action": "block", "message": (
        f"vision_analyze: not run. {image} does not exist. Give one existing path in {root}/.agent, "
        f"{root}/Projects, {root}/Open or this agent's own Hermes home.")}


def test_an_image_the_disk_spells_with_another_space_is_judged_and_handed_over_as_spelled(base):
    path = made(base / JOB / "Shot at 11.07\u202fPM.png")
    assert vision(str(base / JOB / "Shot at 11.07 PM.png")) == seen(path)
    made(base / "outside.md")
    linked(base, f"{JOB}/out\u202fside.png", "outside.md")
    result = vision(str(base / JOB / "out side.png"))
    assert blocked(result) and "is outside them" in result["message"]


def test_an_image_whose_name_ends_in_a_blank_is_blocked(base):
    """The runtime takes the blank off, and opens the file beside it: here a link that leads out."""
    source = runtime("tools.image_source")
    (base / "outside.png").write_bytes(PNG)
    image = base / JOB / "a.png "
    image.parent.mkdir(parents=True)
    image.write_text("x")
    linked(base, f"{JOB}/a.png", "outside.png")
    assert asyncio.run(source.resolve_image_source(str(image), source.ResolveContext())).data == PNG
    for given in (f"{image}/.", f"file://{image}/."):
        result = vision(given)
        assert blocked(result) and "ends in a blank" in result["message"], given
    assert blocked(vision(str(image)))


@pytest.mark.parametrize("place", (JOB, "Workspaces/Projects", HOME, f"{JOB}/folder.png"))
def test_a_directory_is_no_image(base, place):
    (base / place).mkdir(parents=True, exist_ok=True)
    assert blocked(vision(str(base / place)))


def test_an_image_that_is_no_local_file_passes_even_where_nothing_can_be_checked(base):
    (base / "layout.json").write_text("not json")
    for args in ({}, {"image_url": None}, {"image_url": 3}, {"image_url": ["/etc/a.png"]}, {"image_url": ""},
                 {"image_url": "  "}, {"image_url": "http://example.com/a.png"},
                 {"image_url": " https://example.com/a.png "}, {"image_url": "data:image/png;base64,AA=="},
                 {"image_url": "data:;base64,AA=="}):
        assert gate("vision_analyze", **args) is None, args
    assert vision("/etc/a.png") == {"action": "block", "message": plugin.UNCHECKED_MESSAGE}


def test_an_image_the_tool_reaches_elsewhere_is_outside(base, monkeypatch):
    path = str(made(base / JOB / "a.png"))
    monkeypatch.setattr(plugin.file_targets, "targets", lambda *args: [plugin.file_targets.Target(path, None)])
    result = vision(f"file://{path}")
    assert blocked(result) and f"file://{path} is outside" in result["message"]


def test_an_image_that_cannot_be_resolved_blocks_the_call(base, monkeypatch):
    def boom(*args, **kwargs):
        raise RuntimeError("boom")

    monkeypatch.setattr(plugin.file_targets, "targets", boom)
    assert vision(str(base / JOB / "a.png")) == {"action": "block", "message": plugin.UNCHECKED_MESSAGE}


def test_the_runtime_makes_no_text_of_an_image_that_is_none():
    runtime("tools.vision_tools")
    coerce = runtime("tools.arg_coercion").coerce_tool_args
    for image in (3, True, None, ["/etc/a.png"], {"url": "/etc/a.png"}):
        assert coerce("vision_analyze", {"image_url": image}) == {"image_url": image}


def test_the_runtime_opens_the_image_the_guard_hands_over(base, task_in, monkeypatch):
    source = runtime("tools.image_source")
    image = base / JOB / "a.png"
    image.parent.mkdir(parents=True)
    image.write_bytes(PNG)
    context = source.ResolveContext(task_id=task_in(base / "Workspaces/elsewhere"))

    def opened(name):
        return asyncio.run(source.resolve_image_source(name, context)).data

    assert opened(vision(f" FILE://{image} ")["args"]["image_url"]) == PNG
    monkeypatch.chdir(image.parent)
    assert opened("a.png") == PNG  # the process's directory, not the task's: why the guard refuses a bare name


def test_the_runtime_takes_its_image_in_the_one_argument_the_guard_judges():
    runtime("tools.vision_tools")
    schema = runtime("tools.registry").registry.get_schema("vision_analyze")
    assert set(schema["parameters"]["properties"]) == {"image_url", "question", "region"}


def test_a_call_of_the_runtime_loads_an_image_only_where_the_guard_lets_it(base, task_in, monkeypatch):
    monkeypatch.setattr(runtime("tools.vision_tools"), "_should_use_native_vision_fast_path", lambda: True)
    run_hooks(monkeypatch)
    inside, outside = base / JOB / "a.png", base / "outside.png"
    inside.parent.mkdir(parents=True)
    for path in (inside, outside):
        path.write_bytes(PNG)

    def call(image):
        return runtime("tools.calls").handle_function_call(
            "vision_analyze", {"image_url": image, "question": "what is it"}, task_id=task_in(base / "Workspaces"))

    assert base64.b64encode(PNG).decode() in json.dumps(call(f" FILE://{inside} "))
    refused = call(str(outside))
    assert "is outside them" in refused and "base64" not in refused


def test_a_blocked_call_loses_its_places_and_an_allowed_one_nothing(base):
    outside, job = str(base / "outside.md"), str(made(base / JOB / "x.md"))
    assert plugin.withhold(tool_name="read_file", args={"path": outside, "workdir": job, "offset": 1}) == {
        "action": "modify", "args": {"path": "", "workdir": ""}}
    for tool, args in (("read_file", {"path": job}), ("write_file", {"path": job}), ("web_search", {"path": outside}),
                       ("write_file", None)):
        assert plugin.withhold(tool_name=tool, args=args) is None, (tool, args)


def registered():
    """The hooks as ``register`` installs them, in order."""
    hooks = []
    plugin.register(types.SimpleNamespace(register_hook=lambda name, callback: hooks.append((name, callback))))
    return hooks


def run_hooks(monkeypatch):
    """Has the runtime run the hooks ``register`` installs, and no other."""
    monkeypatch.setattr(runtime("hermes_cli.lifecycle"), "invoke_hook", lambda hook, **kwargs: [
        result for name, callback in registered() if name == hook and (result := callback(**kwargs)) is not None])


@pytest.mark.parametrize("tool,name", (("read_file", "path"), ("cronjob_manage", "workdir")))
def test_the_runtime_adds_no_note_of_a_sensitive_area_to_a_blocked_call(base, task_in, monkeypatch, tool, name):
    """The runtime adds the AGENTS.md beside each place of a call to its result, and reads the places after the hooks."""
    root = base / "Workspaces"
    (made(root / "Private/Group") / "AGENTS.md").write_text("a private note")
    run_hooks(monkeypatch)
    call = {name: str(root / "Private/Group/x.md")}

    def note(args):
        return runtime("agent.subdirectory_hints").SubdirectoryHintTracker(str(root)).check_tool_call(tool, args)

    message, args = runtime("hermes_cli.plugins")._dispatch_pre_tool_call_hooks(tool, call, task_id=task_in(root))
    assert "not run" in message
    assert "a private note" in note(call)
    assert note(args) is None


OPEN_DIR = "hl-strategies"
OPEN = f"{HOME}/{OPEN_DIR}"
OPEN_PLACES = (f"{OPEN}/x.md", f"{OPEN}/sub/deep/x.md")


def configured(value):
    """The hooks a registration with ``settings.home_dirs`` set to ``value`` installs, by their place."""
    hooks = []

    def get_config(key, default=None):
        return value if key == "home_dirs" else default

    plugin.register(types.SimpleNamespace(register_hook=lambda name, callback: hooks.append(callback),
                                          get_config=get_config))
    return hooks


def doors(monkeypatch, *found):
    """A turn that carries these automatic doors, and that Hermes did not start by itself."""
    monkeypatch.setattr(plugin.human_gate, "_read_doors", lambda: list(found))
    monkeypatch.setattr(plugin.wakes, "started_by_hermes", lambda: None)


def in_a_child(monkeypatch):
    monkeypatch.setattr(runtime("agent.delegation_context"), "is_delegated_child_context", lambda: True)


@pytest.fixture
def opened(monkeypatch):
    """``gate`` with the open folder, in a turn the person started."""
    doors(monkeypatch)
    hook = configured([OPEN_DIR])[1]
    return lambda tool, task_id=None, **args: hook(tool_name=tool, args=args, task_id=task_id)


@pytest.mark.parametrize("place", OPEN_PLACES)
@pytest.mark.parametrize("form", WRITE_FORMS)
def test_an_open_home_folder_takes_a_write_in_the_persons_turn(base, opened, form, place):
    assert write(form, base / place, base, call=opened) is None


@pytest.mark.parametrize("door", ("cron", "bot_author", "bot_room", "unreadable"))
@pytest.mark.parametrize("form", WRITE_FORMS)
def test_an_open_home_folder_takes_no_write_in_any_other_turn(base, opened, monkeypatch, form, door):
    if door == "unreadable":
        monkeypatch.setattr(plugin.human_gate, "_read_doors", lambda: 1 / 0)
        reason = plugin.human_gate.UNREADABLE_TURN
    else:
        reason = f"the {door} door"
        doors(monkeypatch, (door, reason))
    path = base / OPEN / "sub" / "x.md"
    result = write(form, path, base, call=opened)
    assert blocked(result) and str(path) in result["message"]
    assert "only in a turn the person started" in result["message"] and reason in result["message"]


@pytest.mark.parametrize("reason", (plugin.wakes.DELIVERED, plugin.wakes.PRODUCERS["loop-tick"],
                                    plugin.wakes.PRODUCERS["heartbeat"], plugin.wakes.UNBOUND))
@pytest.mark.parametrize("form", WRITE_FORMS)
def test_an_open_home_folder_takes_no_write_in_a_turn_hermes_started(base, opened, monkeypatch, form, reason):
    monkeypatch.setattr(plugin.wakes, "started_by_hermes", lambda: reason)
    path = base / OPEN / "sub" / "x.md"
    result = write(form, path, base, call=opened)
    assert blocked(result) and str(path) in result["message"] and reason in result["message"]


def test_a_turn_that_cannot_be_told_apart_takes_no_write(base, opened, monkeypatch):
    def renamed():
        raise ImportError("renamed")

    monkeypatch.setattr(plugin.wakes, "started_by_hermes", renamed)
    result = write("write_file", base / OPEN / "x.md", base, call=opened)
    assert blocked(result) and plugin.wakes.UNBOUND in result["message"]


def test_a_spoken_request_is_the_persons(base, opened, monkeypatch):
    monkeypatch.setattr(plugin.wakes, "started_by_hermes", lambda: plugin.wakes.VOICE)
    assert write("write_file", base / OPEN / "x.md", base, call=opened) is None


@pytest.mark.parametrize("form", WRITE_FORMS)
def test_an_open_home_folder_takes_no_write_from_a_delegated_child(base, opened, monkeypatch, form):
    in_a_child(monkeypatch)
    refusal = plugin.human_gate.child_refusal("write_file" if form == "write_file" else "patch")
    assert write(form, base / OPEN / "x.md", base, call=opened) == {"action": "block", "message": refusal}


@pytest.mark.parametrize("place", (OPEN, f"{HOME}/x.md", f"{HOME}/other/x.md", f"{HOME}/scripts/x.sh",
                                   f"{OPEN}-2/x.md", f"{OPEN}/../scripts/x.sh", f"{OPEN}/..",
                                   f"hermes/profiles/other/{OPEN_DIR}/x.md"))
@pytest.mark.parametrize("form", WRITE_FORMS)
def test_an_open_home_folder_opens_nothing_beside_it(base, opened, form, place):
    result = write(form, f"{base}/{place}", base, call=opened)
    assert blocked(result) and "writes files only in a job folder" in result["message"]
    assert f"It also writes below {base / OPEN}/ in a turn the person started." in result["message"]


@pytest.mark.parametrize("form", ("delete", "move_from", "move_to"))
def test_the_open_folder_itself_is_neither_deleted_nor_moved(base, opened, form):
    (base / OPEN).mkdir()
    assert blocked(write(form, base / OPEN, base, call=opened))


@pytest.mark.parametrize("target", (f"{HOME}/scripts/x.sh", "outside.md"))
@pytest.mark.parametrize("form", WRITE_FORMS)
def test_a_link_that_leaves_the_open_folder_is_blocked(base, opened, form, target):
    assert blocked(write(form, linked(base, f"{OPEN}/link.md", target), base, call=opened))


@pytest.mark.parametrize("form", WRITE_FORMS)
def test_a_link_within_the_open_folder_is_neither_deleted_nor_moved(base, opened, form):
    link = linked(base, f"{OPEN}/link.md", f"{OPEN}/x.md")
    result = write(form, link, base, call=opened)
    if form in ("delete", "move_from", "move_to"):
        assert blocked(result) and "is a link" in result["message"]
    else:
        assert result is None


def test_an_open_folder_that_is_a_link_elsewhere_takes_no_write(base, opened):
    (base / HOME / "scripts").mkdir()
    linked(base, OPEN, f"{HOME}/scripts")
    assert blocked(write("write_file", base / OPEN / "x.sh", base, call=opened))


def test_a_job_folder_stays_open_in_every_turn(base, opened, monkeypatch):
    doors(monkeypatch, ("cron", "this is a cron run"))
    monkeypatch.setattr(plugin.wakes, "started_by_hermes", lambda: plugin.wakes.DELIVERED)
    in_a_child(monkeypatch)
    assert write("write_file", base / JOB / "x.md", base, call=opened) is None


def test_the_hook_that_empties_places_knows_the_open_folders(base, monkeypatch):
    doors(monkeypatch)
    withhold = configured([OPEN_DIR])[0]
    assert withhold(tool_name="write_file", args={"path": str(base / OPEN / "x.md")}) is None
    assert withhold(tool_name="write_file", args={"path": str(base / "outside.md")}) == {
        "action": "modify", "args": {"path": ""}}


@pytest.mark.parametrize("value", (
    OPEN_DIR, 3, True, {OPEN_DIR: True}, [3], [None], [""], ["."], [".."], ["HL"], ["-a"], ["a.d"], ["a/b"],
    ["a\n"], ["cron.d"], ["webhook.d"], [OPEN_DIR, "scripts"],
    *([name] for name in sorted(plugin.RESERVED_HOME_DIRS))))
def test_a_setting_that_cannot_be_used_opens_nothing(base, monkeypatch, caplog, value):
    doors(monkeypatch)
    hooks = configured(value)
    assert hooks == [plugin.withhold, plugin.gate]
    assert [record.levelname for record in caplog.records] == ["WARNING"]
    assert blocked(hooks[1](tool_name="write_file", args={"path": str(base / OPEN / "x.md")}))


@pytest.mark.parametrize("value", (None, []))
def test_an_absent_or_empty_setting_opens_nothing_and_warns_of_nothing(caplog, value):
    assert configured(value) == [plugin.withhold, plugin.gate]
    assert not caplog.records


def test_a_setting_that_cannot_be_read_opens_nothing_and_leaves_the_guard_in_full(caplog):
    def boom(*args):
        raise RuntimeError("boom")

    hooks = []
    plugin.register(types.SimpleNamespace(register_hook=lambda name, callback: hooks.append(callback), get_config=boom))
    assert hooks == [plugin.withhold, plugin.gate]
    assert [record.levelname for record in caplog.records] == ["WARNING", "WARNING"]


def children_only(value=True, **others):
    """The hooks a registration with ``settings.children_only`` set to ``value`` installs, by their place."""
    hooks = []
    settings = {"children_only": value, **others}
    plugin.register(types.SimpleNamespace(register_hook=lambda name, callback: hooks.append(callback),
                                          get_config=lambda key, default=None: settings.get(key, default)))
    return hooks


@pytest.fixture
def children_gate():
    hook = children_only()[1]
    return lambda tool, task_id=None, **args: hook(tool_name=tool, args=args, task_id=task_id)


@pytest.mark.parametrize("place", (*JOB_PLACES, *NOT_JOB_PLACES))
@pytest.mark.parametrize("form", WRITE_FORMS)
def test_under_children_only_the_agents_own_writes_go_on(base, children_gate, form, place):
    assert write(form, base / place, base, call=children_gate) is None


@pytest.mark.parametrize("place", JOB_PLACES)
@pytest.mark.parametrize("form", WRITE_FORMS)
def test_under_children_only_a_child_writes_in_a_job_folder(base, children_gate, monkeypatch, form, place):
    in_a_child(monkeypatch)
    assert write(form, base / place, base, call=children_gate) is None


@pytest.mark.parametrize("place", NOT_JOB_PLACES)
@pytest.mark.parametrize("form", WRITE_FORMS)
def test_under_children_only_a_child_writes_nowhere_else(base, children_gate, monkeypatch, form, place):
    in_a_child(monkeypatch)
    result = write(form, base / place, base, call=children_gate)
    assert blocked(result) and str(base / place) in result["message"]
    assert "A helper writes files only in a job folder" in result["message"]
    assert "his agent" not in result["message"]


def test_the_refusal_of_a_childs_write_speaks_of_a_helper(base, children_gate, monkeypatch):
    in_a_child(monkeypatch)
    root = base / "Workspaces"
    assert children_gate("write_file", path="/nowhere/x.md")["message"] == (
        f"write_file: not run. A helper writes files only in a job folder, {root}/.agent/<YYYYMMDD>-<job>/ or "
        f"<Group>/.agent/<YYYYMMDD>-<job>/ under {root}/Projects, {root}/Open, and /nowhere/x.md is outside one. "
        "Save it in a job folder and say where in your reply.")


@pytest.mark.parametrize("form", ("delete", "move_from", "move_to"))
def test_a_child_neither_deletes_nor_moves_a_link(base, children_gate, monkeypatch, form):
    link = linked(base, f"{JOB}/link.md", f"{JOB}/x.md")
    in_a_child(monkeypatch)
    assert "which a helper neither deletes nor moves" in write(form, link, base, call=children_gate)["message"]


def test_a_childs_write_names_no_place_in_a_sensitive_area(base, children_gate, monkeypatch):
    in_a_child(monkeypatch)
    private = made(base / "Workspaces/Private/Group")
    result = children_gate("write_file", path=str(base / JOB / "x.md"), content="x", workdir=str(private))
    assert blocked(result) and f"{private} is in a sensitive area, where a helper writes nothing." in result["message"]


@pytest.mark.parametrize("tool,name", (("read_file", "path"), ("search_files", "path"),
                                       ("vision_analyze", "image_url"), ("skill_view", "file_path"),
                                       ("cronjob_manage", "workdir")))
def test_under_children_only_a_childs_other_calls_go_on(base, monkeypatch, tool, name):
    """A sensitive area is none of the guard's business here: it judges what a helper writes."""
    in_a_child(monkeypatch)
    args = {name: str(made(base / "Workspaces/Private/Group/a.png"))}
    for hook in children_only():
        assert hook(tool_name=tool, args=args, task_id=None) is None


def test_under_children_only_a_delegation_goes_on(base):
    for hook in children_only():
        assert hook(tool_name="delegate_task", args={"goal": "x", "images": ["/etc/a.png"]}) is None


def test_under_children_only_withhold_is_silent_for_the_agent_itself(base, monkeypatch):
    withhold = children_only()[0]
    args = {"path": str(base / "outside.md"), "content": "x"}
    assert withhold(tool_name="write_file", args=args) is None
    in_a_child(monkeypatch)
    assert withhold(tool_name="write_file", args=args) == {"action": "modify", "args": {"path": ""}}
    assert withhold(tool_name="read_file", args=args) is None


def test_under_children_only_the_runtimes_own_child_context_is_what_tells(base, children_gate):
    outside = str(base / "outside.md")
    with runtime("agent.delegation_context").delegated_child_context():
        assert blocked(children_gate("write_file", path=outside, content="x"))
    assert children_gate("write_file", path=outside, content="x") is None


def test_under_children_only_a_call_that_cannot_be_told_apart_is_a_childs(base, children_gate, monkeypatch):
    def renamed():
        raise ImportError("renamed")

    monkeypatch.setattr(runtime("agent.delegation_context"), "is_delegated_child_context", renamed)
    assert blocked(children_gate("write_file", path=str(base / "outside.md"), content="x"))
    assert children_gate("write_file", path=str(base / JOB / "x.md"), content="x") is None


def test_under_children_only_an_unreadable_layout_blocks_a_childs_writes_alone(base, children_gate, monkeypatch):
    (base / "layout.json").write_text("not json")
    args = {"path": str(base / JOB / "x.md"), "content": "x"}
    assert children_gate("write_file", **args) is None
    in_a_child(monkeypatch)
    assert children_gate("write_file", **args) == {"action": "block", "message": plugin.UNCHECKED_MESSAGE}


def test_under_children_only_no_home_folder_opens_for_a_child(base, monkeypatch):
    doors(monkeypatch)
    hook = children_only(home_dirs=[OPEN_DIR])[1]
    assert hook(tool_name="write_file", args={"path": str(base / OPEN / "x.md")}) is None
    assert hook(tool_name="write_file", args={"path": str(base / "outside.md")}) is None
    in_a_child(monkeypatch)
    assert hook(tool_name="write_file", args={"path": str(base / OPEN / "x.md")}) == {
        "action": "block", "message": plugin.human_gate.child_refusal("write_file")}
    assert "It also writes" not in hook(tool_name="write_file", args={"path": str(base / "outside.md")})["message"]


def test_under_children_only_the_two_hooks_register_in_order():
    assert [hook.func for hook in children_only()] == [plugin.withhold, plugin.gate]


@pytest.mark.parametrize("value", (False, None))
def test_without_children_only_the_guard_judges_every_call(base, caplog, value):
    hooks = children_only(value)
    assert hooks == [plugin.withhold, plugin.gate]
    assert not caplog.records
    assert blocked(hooks[1](tool_name="write_file", args={"path": str(base / "outside.md")}))


@pytest.mark.parametrize("value", ("true", "false", "", 0, 1, [], [True], {}, {"on": True}))
def test_a_children_only_that_is_no_boolean_leaves_the_guard_in_full(base, caplog, value):
    hooks = children_only(value)
    assert hooks == [plugin.withhold, plugin.gate]
    assert [record.levelname for record in caplog.records] == ["WARNING"]
    assert blocked(hooks[1](tool_name="write_file", args={"path": str(base / "outside.md")}))


def test_a_non_string_tool_name_and_non_mapping_args_are_handled():
    assert plugin.gate(tool_name=None, args=None) is None
    assert plugin.gate(tool_name="write_file", args=None) is None


def test_register_installs_the_two_hooks_in_order_and_no_tool():
    assert registered() == [("pre_tool_call", plugin.withhold), ("pre_tool_call", plugin.gate)]
