import importlib
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys

import pytest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("person_turns_test", ROOT / "__init__.py")
plugin = importlib.util.module_from_spec(spec)
spec.loader.exec_module(plugin)

HANDS = ("terminal", "process_manage", "execute_code", "computer_use", "write_file", "patch", "screen_listen",
         "browser_exec", "browser_vault", "browser_cdp", "browser_dialog")
OTHERS = ("read_file", "search_files", "web_search", "web_extract", "vision_analyze", "signal_chat_read",
          "google_gmail_read", "workspace_registry", "cronjob_manage", "delegate_task", "message_agent", "tool_call")
FILE_READS = ("read_file", "search_files")
PROBE_DEADLINE = 120

gate_doors = plugin.human_gate
REASONS = {**gate_doors.AUTOMATIC_LABELS,
           gate_doors.BOT_AUTHOR: "another agent's message_agent request started this turn"}
KANBAN = gate_doors.KANBAN
OTHER_DOORS = (gate_doors.BOT_AUTHOR, gate_doors.BOT_ROOM, gate_doors.CRON, "webhook", "msgraph_webhook",
               "api_server", gate_doors.A2A, gate_doors.KANBAN_WAKE)
UNREADABLE = "unreadable"
NO_CARD = (*((door,) for door in OTHER_DOORS), *((KANBAN, door) for door in OTHER_DOORS),
           *((door, KANBAN) for door in OTHER_DOORS), (UNREADABLE,))

AREAS = [
    {"name": "Projects"},
    {"name": "Open"},
    {"name": "Private", "audience": "restricted"},
]
# Places are named relative to the fixture's base directory.
JOB = "Workspaces/.agent/20260101-job"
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
    "hermes/scripts/x.sh",
)
WRITE_FORMS = ("write_file", "patch", "update", "add", "delete", "move_from", "move_to")
# The forms that act on a directory entry, so on a link itself.
ENTRY_FORMS = ("delete", "move_from", "move_to")


class Ctx:
    def __init__(self):
        self.tools = {}
        self.hooks = []

    def register_tool(self, **kwargs):
        self.tools[kwargs["name"]] = kwargs

    def register_hook(self, name, callback):
        self.hooks.append((name, callback))


@pytest.fixture(autouse=True)
def base(tmp_path, monkeypatch):
    base = tmp_path.resolve()
    (base / "Workspaces").mkdir()
    (base / "hermes").mkdir()
    layout = base / "layout.json"
    layout.write_text(json.dumps(
        {**plugin.workspace_layout.DEFAULT, "root": str(base / "Workspaces"), "areas": AREAS}))
    monkeypatch.setenv("DESK_TOOLS_LAYOUT_FILE", str(layout))
    monkeypatch.setenv("HERMES_HOME", str(base / "hermes"))
    for name in ("WORKSPACES_ROOT", "TERMINAL_ENV", "TERMINAL_CWD", "HERMES_SESSION_KEY"):
        monkeypatch.delenv(name, raising=False)
    return base


def started_by(monkeypatch, *doors):
    """A turn that carries these automatic doors, or one that cannot be read; with none, the person's."""
    def read():
        if UNREADABLE in doors:
            raise ImportError("renamed")
        return [(door, REASONS[door]) for door in doors]

    monkeypatch.setattr(plugin.human_gate, "_read_doors", read)


def reason_of(doors):
    """What ``automatic_turn`` names for these doors."""
    return gate_doors.UNREADABLE_TURN if UNREADABLE in doors else REASONS[doors[0]]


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
        task_id = f"person-turns-task-{len(registered)}"
        terminal.register_task_env_overrides(task_id, {"cwd": str(directory)})
        registered.append(task_id)
        return task_id

    yield register
    for task_id in registered:
        terminal.clear_task_env_overrides(task_id)


def call(tool, task_id=None, **args):
    return plugin.gate(tool_name=tool, args=args, task_id=task_id, session_id="s")


def write(form, path, base, task_id=None):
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


def linked(base, name, target):
    link = base / name
    link.parent.mkdir(parents=True, exist_ok=True)
    link.symlink_to(base / target)
    return link


@pytest.mark.parametrize("tool", [*HANDS, *OTHERS])
def test_a_turn_the_person_started_has_every_tool(monkeypatch, tool):
    started_by(monkeypatch)
    assert plugin.gate(tool_name=tool, args={"command": "ls"}) is None


@pytest.mark.parametrize("form", WRITE_FORMS)
def test_a_turn_the_person_started_writes_anywhere(base, monkeypatch, form):
    started_by(monkeypatch)
    (base / "layout.json").write_text("not json")
    assert write(form, base / "outside.md", base) is None


@pytest.mark.parametrize("doors", [
    (gate_doors.BOT_AUTHOR,), (gate_doors.BOT_ROOM,), (gate_doors.CRON,), (gate_doors.KANBAN_WAKE,), (UNREADABLE,)])
@pytest.mark.parametrize("tool", HANDS)
def test_a_turn_another_party_started_has_no_hands(monkeypatch, tool, doors):
    started_by(monkeypatch, *doors)
    directive = plugin.gate(tool_name=tool, args={"command": "ls"}, task_id="t", session_id="s")
    assert directive["action"] == "block"
    assert directive["message"].startswith(f"{tool}: not run.") and reason_of(doors) in directive["message"]
    assert "Nothing was done" in directive["message"]


@pytest.mark.parametrize("tool", HANDS)
def test_a_turn_a_command_of_another_turn_started_has_no_hands_even_in_a_job_folder(base, monkeypatch, tool):
    reason = "a command another Hermes turn ran started this turn"
    monkeypatch.setattr(plugin.human_gate, "_read_doors", lambda: [(gate_doors.BOT_AUTHOR, reason)])
    result = call(tool, path=str(base / JOB / "x.md"), command="ls")
    assert blocked(result) and reason in result["message"]


@pytest.mark.parametrize("doors", [(gate_doors.CRON,), (KANBAN,), (gate_doors.KANBAN_WAKE,)])
@pytest.mark.parametrize("tool", OTHERS)
def test_every_other_tool_goes_on_there(monkeypatch, tool, doors):
    started_by(monkeypatch, *doors)
    assert plugin.gate(tool_name=tool, args={}) is None


@pytest.mark.parametrize("tool", sorted(set(HANDS) - {"write_file", "patch"}))
def test_a_card_has_no_other_hands(base, monkeypatch, tool):
    started_by(monkeypatch, KANBAN)
    result = call(tool, path=str(base / JOB / "x.md"), command="ls")
    assert result == {"action": "block", "message": (
        f"{tool}: not run. This agent uses the terminal, the browser and the screen only in a turn the person "
        "started, writes files only in such a turn or, in a Kanban run, in a job folder, and this is a Kanban run. "
        "Nothing was done; go on with the tools that read, and say in the answer what they could not reach.")}


@pytest.mark.parametrize("place", JOB_PLACES)
@pytest.mark.parametrize("form", WRITE_FORMS)
def test_a_card_writes_in_a_job_folder(base, monkeypatch, form, place):
    started_by(monkeypatch, KANBAN)
    assert write(form, base / place, base) is None


def test_a_card_takes_a_patch_of_every_operation_at_once(base, monkeypatch):
    started_by(monkeypatch, KANBAN)
    job = base / JOB
    body = (f"*** Begin Patch\n*** Update File: {job}/a.md\n@@\n-a\n+b\n*** Add File: {job}/b.md\n+x\n"
            f"*** Delete File: {job}/c.md\n*** Move File: {job}/d.md -> {job}/e.md\n*** End Patch\n")
    assert call("patch", patch=body) is None
    assert call("patch", path=None, old_string="", new_string=None, patch=body) is None


@pytest.mark.parametrize("place", NOT_JOB_PLACES)
@pytest.mark.parametrize("form", WRITE_FORMS)
def test_a_card_writes_nowhere_else(base, monkeypatch, form, place):
    started_by(monkeypatch, KANBAN)
    result = write(form, base / place, base)
    assert blocked(result) and f"and {base / place} is outside one" in result["message"]


def test_the_refusal_of_a_place_names_it_and_the_form_of_a_job_folder(base, monkeypatch):
    started_by(monkeypatch, KANBAN)
    assert call("write_file", path="/nowhere/x.md", content="x") == {"action": "block", "message": (
        "write_file: not run. In a Kanban run this agent writes files only in a job folder, "
        f"{base}/Workspaces/.agent/<YYYYMMDD>-<job>/ or a Group's .agent/<YYYYMMDD>-<job>/ outside a sensitive area, "
        "and /nowhere/x.md is outside one. Save it there and name the file in the card's summary.")}


@pytest.mark.parametrize("doors", NO_CARD, ids="+".join)
@pytest.mark.parametrize("form", WRITE_FORMS)
def test_no_other_turn_writes_even_in_a_job_folder(base, monkeypatch, form, doors):
    started_by(monkeypatch, *doors)
    result = write(form, base / JOB / "x.md", base)
    assert blocked(result) and "Nothing was done" in result["message"]
    assert reason_of([door for door in doors if door != KANBAN]) in result["message"]


@pytest.mark.parametrize("form", WRITE_FORMS)
def test_dot_dot_is_followed_before_a_card_is_judged(base, monkeypatch, form):
    started_by(monkeypatch, KANBAN)
    (base / JOB).mkdir(parents=True)
    assert blocked(write(form, f"{base / JOB}/../x.md", base))
    assert blocked(write(form, f"{base / JOB}/../../Private/Group/a.md", base))
    assert write(form, f"{base}/Workspaces/.inbox/../.agent/20260101-job/x.md", base) is None


@pytest.mark.parametrize("form", WRITE_FORMS)
@pytest.mark.parametrize("target", ("outside.md", "Workspaces/Private/Group/a.md", "Workspaces/Projects/Group/a.md"))
def test_a_link_that_leads_out_of_the_job_folder_is_refused(base, monkeypatch, form, target):
    started_by(monkeypatch, KANBAN)
    assert blocked(write(form, linked(base, f"{JOB}/link.md", target), base))


@pytest.mark.parametrize("form", WRITE_FORMS)
def test_a_link_within_the_job_folder_is_written_through_but_neither_deleted_nor_moved(base, monkeypatch, form):
    started_by(monkeypatch, KANBAN)
    link = linked(base, f"{JOB}/link.md", f"{JOB}/x.md")
    result = write(form, link, base)
    if form in ENTRY_FORMS:
        assert blocked(result) and f"{link} is a link" in result["message"]
    else:
        assert result is None


@pytest.mark.parametrize("form", WRITE_FORMS)
def test_a_linked_directory_that_leads_out_of_the_job_folder_is_refused(base, monkeypatch, form):
    started_by(monkeypatch, KANBAN)
    (base / "elsewhere").mkdir()
    link = linked(base, f"{JOB}/dir", "elsewhere")
    assert blocked(write(form, link / "x.md", base))


@pytest.mark.parametrize("header", ("Update File: {}", "Add File: {}", "Delete File: {}", "Move File: {} -> {}"))
def test_one_bad_header_among_good_ones_refuses_the_whole_patch(base, monkeypatch, header):
    started_by(monkeypatch, KANBAN)
    good = f"{base / JOB}/a.md"
    bad = header.format(f"{base}/outside.md", f"{base / JOB}/b.md")
    body = f"*** Add File: {good}\n+x\n*** {bad}\n*** Add File: {good}\n+x\n"
    for result in (call("patch", patch=body),
                   call("patch", path=good, old_string="a", new_string="b", mode="patch", patch=body)):
        assert blocked(result) and f"{base}/outside.md is outside one" in result["message"]


@pytest.mark.parametrize("header", ("Move File: {job}/a.md ->\n{job}/b.md", "Move File: {job}/a.md",
                                    "Move File: {job}/a.md -> {job}/b.md -> {job}/c.md", "Update File: "))
def test_a_header_that_does_not_say_its_files_is_refused(base, monkeypatch, header):
    started_by(monkeypatch, KANBAN)
    result = call("patch", patch=f"*** Add File: {base / JOB}/x.md\n+x\n*** {header.format(job=base / JOB)}\n")
    assert blocked(result) and result["message"].startswith("patch: not run. Put each")


@pytest.mark.parametrize("tool,args", (
    ("write_file", {}), ("write_file", {"content": "x"}), ("write_file", {"path": ""}),
    ("write_file", {"path": None}), ("write_file", {"path": 3}), ("write_file", {"path": ["/etc/x"]}),
    ("write_file", None), ("write_file", "a.md"), ("write_file", ["a.md"]), ("patch", {}), ("patch", None),
    ("patch", {"patch": "*** Begin Patch\n*** End Patch\n"}), ("patch", {"patch": 3}),
    ("patch", {"old_string": "a", "new_string": "b"}),
))
def test_a_call_that_names_no_path_is_refused_in_a_card(monkeypatch, tool, args):
    started_by(monkeypatch, KANBAN)
    assert plugin.gate(tool_name=tool, args=args) == {"action": "block", "message": (
        f"{tool}: not run. In a Kanban run this agent writes files only in a job folder, and this call names no path "
        "to check. Nothing was done.")}


@pytest.mark.parametrize("tool", ("write_file", "patch"))
def test_a_file_the_tool_reaches_elsewhere_is_outside(base, monkeypatch, tool):
    started_by(monkeypatch, KANBAN)
    path = str(base / JOB / "x.md")
    monkeypatch.setattr(plugin.file_targets, "targets", lambda *args: [plugin.file_targets.Target(path, None)])
    result = call(tool, path=path)
    assert blocked(result) and f"{path} is outside one" in result["message"]


def unchecked(tool):
    return {"action": "block", "message": (
        f"{tool}: not run. In a Kanban run this agent writes files only in a job folder, and this call could not be "
        "checked. Nothing was done.")}


@pytest.mark.parametrize("tool", ("write_file", "patch"))
def test_an_unreadable_layout_refuses_the_cards_write(base, monkeypatch, tool):
    started_by(monkeypatch, KANBAN)
    (base / "layout.json").write_text("not json")
    assert call(tool, path=str(base / JOB / "x.md")) == unchecked(tool)


@pytest.mark.parametrize("owner,name", (
    (plugin.file_targets, "targets"), (plugin.workspace_layout, "load"),
    (plugin.workspace_layout.Layout, "in_job_folder"),
))
def test_an_error_anywhere_in_the_check_refuses_the_cards_write(base, monkeypatch, owner, name):
    def boom(*args, **kwargs):
        raise RuntimeError("boom")

    started_by(monkeypatch, KANBAN)
    monkeypatch.setattr(owner, name, boom)
    assert call("write_file", path=str(base / JOB / "x.md")) == unchecked("write_file")


def test_a_relative_path_is_judged_where_the_task_anchors_it(base, monkeypatch, task_in):
    started_by(monkeypatch, KANBAN)
    in_job, at_root = task_in(base / JOB), task_in(base / "Workspaces")
    assert write("write_file", "x.md", base, in_job) is None
    assert write("add", ".agent/20260101-job/x.md", base, at_root) is None
    assert blocked(write("write_file", "x.md", base, at_root))
    assert blocked(write("add", "../../x.md", base, in_job))


@pytest.mark.outside_a_sandbox("nice, which the runtime starts a command with, prints an error there")
def test_the_runtimes_file_tools_write_only_what_a_card_may(base, monkeypatch, task_in):
    """Through the runtime's own call of the tools: the hook gets the arguments and the task, and what it lets through
    lands in the file it judged."""
    calls = runtime("tools.calls")
    started_by(monkeypatch, KANBAN)
    monkeypatch.setattr(runtime("hermes_cli.lifecycle"), "invoke_hook", lambda hook, **kwargs: [
        result for name, callback in ctx.hooks if name == hook and (result := callback(**kwargs)) is not None])
    ctx = Ctx()
    plugin.register(ctx)
    job, outside = base / JOB, base / "outside.md"
    job.mkdir(parents=True)
    task_id = task_in(job)

    def run(tool, **args):
        return calls.handle_function_call(tool, args, task_id=task_id)

    run("write_file", path="a.md", content="one\n")
    assert (job / "a.md").read_text() == "one\n"
    run("patch", path="a.md", old_string="one", new_string="two")
    assert (job / "a.md").read_text() == "two\n"
    run("patch", patch="*** Begin Patch\n*** Add File: b.md\n+x\n*** Move File: a.md -> c.md\n*** End Patch\n")
    assert sorted(path.name for path in job.iterdir()) == ["b.md", "c.md"]
    for refused in (run("write_file", path=str(outside), content="x"),
                    run("patch", patch=f"*** Begin Patch\n*** Add File: d.md\n+x\n*** Add File: {outside}\n+x\n"
                                       "*** End Patch\n")):
        assert "is outside one" in refused
    assert not outside.exists() and not (job / "d.md").exists()


def test_the_environment_of_a_cards_worker_opens_the_job_folder(base):
    """The runtime's own signals, read in a process with the two variables that ``gateway/session_kanban.py``
    ``bind_worker_context`` sets, for the agent, for its delegated child and for its turn marked as launched, which the
    runtime does to a card's. A turn that a command run there started has neither variable and is no card. No
    dispatcher runs here."""
    probe = ("import importlib.util, json, os, sys\n"
             "from agent.delegation_context import delegated_child_context\n"
             "from gateway.session_finite import finite_turn_scope\n"
             "spec = importlib.util.spec_from_file_location('person_turns_probe', sys.argv[1])\n"
             "plugin = importlib.util.module_from_spec(spec)\n"
             "spec.loader.exec_module(plugin)\n"
             "def seen():\n"
             "    return [plugin.gate(tool_name=tool, args={'path': path}) is None\n"
             "            for tool, path in (('write_file', sys.argv[2]), ('patch', sys.argv[2]),\n"
             "                               ('write_file', sys.argv[3]), ('terminal', sys.argv[2]))]\n"
             "own = seen()\n"
             "with delegated_child_context('child'):\n"
             "    child = seen()\n"
             "with finite_turn_scope(True, False, True):\n"
             "    worker = seen()\n"
             "    del os.environ['HERMES_SESSION_SOURCE'], os.environ['HERMES_KANBAN_TASK']\n"
             "    launched = seen()\n"
             "print(json.dumps([own, child, worker, launched]))")
    pytest.importorskip("hermes_constants", reason="needs the Hermes runtime")
    env = {name: value for name, value in os.environ.items()
           if name not in ("HERMES_SESSION_PLATFORM", "HERMES_CRON_SESSION")}
    env |= {"HERMES_SESSION_SOURCE": "kanban", "HERMES_KANBAN_TASK": "t_1"}
    done = subprocess.run(
        [sys.executable, "-c", probe, str(ROOT / "__init__.py"), str(base / JOB / "x.md"), str(base / "outside.md")],
        capture_output=True, text=True, env=env, cwd=str(base), timeout=PROBE_DEADLINE)
    assert done.returncode == 0, done.stderr[-2000:]
    assert json.loads(done.stdout.splitlines()[-1]) == [[True, True, False, False]] * 3 + [[False] * 4]


def test_a_cards_report_opens_no_hand_in_the_persons_chat(base):
    """The runtime's own event for the turn a card's report starts, bound as the gateway binds it, in a process of its
    own: every hand is refused, a write into a job folder included, and the reads go on."""
    probe = ("import importlib.util, json, sys\n"
             "from gateway.platforms.event import MessageEvent\n"
             "from gateway.session_context import set_session_vars\n"
             "spec = importlib.util.spec_from_file_location('person_turns_probe', sys.argv[1])\n"
             "plugin = importlib.util.module_from_spec(spec)\n"
             "spec.loader.exec_module(plugin)\n"
             "event = MessageEvent(text='card done', internal=True)\n"
             "event.set_turn_origin('kanban_wake')\n"
             "set_session_vars(platform='local', turn_event=event)\n"
             "print(json.dumps({tool: (plugin.gate(tool_name=tool, args={'path': sys.argv[2]}) or {}).get('message')\n"
             "                  for tool in sys.argv[3].split(',')}))")
    pytest.importorskip("hermes_constants", reason="needs the Hermes runtime")
    env = {name: value for name, value in os.environ.items()
           if name not in ("HERMES_SESSION_SOURCE", "HERMES_SESSION_PLATFORM", "HERMES_CRON_SESSION",
                           "HERMES_KANBAN_TASK")}
    done = subprocess.run(
        [sys.executable, "-c", probe, str(ROOT / "__init__.py"), str(base / JOB / "x.md"),
         ",".join((*HANDS, *FILE_READS))],
        capture_output=True, text=True, env=env, cwd=str(base), timeout=PROBE_DEADLINE)
    assert done.returncode == 0, done.stderr[-2000:]
    refused = json.loads(done.stdout.splitlines()[-1])
    assert [refused.pop(tool) for tool in FILE_READS] == [None] * len(FILE_READS)
    assert set(refused) == set(HANDS)
    assert all("the report of a card started this turn" in message for message in refused.values())


def test_a_call_without_a_name_goes_on(monkeypatch):
    started_by(monkeypatch, gate_doors.CRON)
    assert plugin.gate() is None and plugin.gate(tool_name=None, args=None) is None


def test_the_guard_only_hooks_the_tool_calls():
    ctx = Ctx()
    plugin.register(ctx)
    assert ctx.tools == {} and ctx.hooks == [("pre_tool_call", plugin.gate)]


def test_the_names_cover_the_runtimes_toolsets():
    """A re-pin that adds or renames one of these tools fails here, not in a turn nobody watches."""
    probe = ("import json\nfrom tools.toolsets import resolve_toolset\n"
             "print(json.dumps({name: sorted(resolve_toolset(name)) for name in "
             "('terminal', 'code_execution', 'computer_use', 'browser', 'file')}))")
    done = subprocess.run([sys.executable, "-c", probe], capture_output=True, text=True, timeout=PROBE_DEADLINE)
    assert done.returncode == 0, done.stderr[-2000:]
    toolsets = json.loads(done.stdout.splitlines()[-1])
    assert all(toolsets.values())
    free = [tool for tools in toolsets.values() for tool in tools
            if tool not in plugin.HANDS and not tool.startswith(plugin.BROWSER)]
    assert sorted(free) == sorted(FILE_READS)
    assert plugin.file_targets.WRITE_TOOLS <= set(toolsets["file"])
