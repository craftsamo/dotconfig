"""What kanban-cards relies on in the runtime, so that a re-pin that changes it fails here, not in a turn nobody
watches.

No stand-ins: each probe runs in a process of its own, since importing the runtime's board and gateway into the test run
would change what other tests see loaded, with a Hermes home, a workspace and a board of the test's own. No dispatcher
runs.
"""

import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
from types import SimpleNamespace

import pytest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("kanban_cards_runtime_test", ROOT / "__init__.py")
plugin = importlib.util.module_from_spec(spec)
spec.loader.exec_module(plugin)

PLUGINS = ROOT.parents[1]
PROBE_DEADLINE = 300
# The variables of the launching shell that would give a probe a turn, a card or a place of its own.
INHERITED = ("HERMES_KANBAN_", "HERMES_SESSION_", "HERMES_CRON_", "HERMES_DELEGATED_", "HERMES_TENANT", "WORKSPACES_")

LOAD = """
import importlib.util, json, os, sys
spec = importlib.util.spec_from_file_location('kanban_cards_probe', sys.argv[1])
plugin = importlib.util.module_from_spec(spec)
spec.loader.exec_module(plugin)
folder = sys.argv[2]

def card(**changed):
    return {'title': 'Look it up', 'assignee': 'Writer', 'body': 'The goal.', 'workspace_kind': 'dir',
            'workspace_path': folder, 'max_runtime_seconds': '1200', **changed}

def seen(tool, args, call='c'):
    directive = plugin.gate(tool_name=tool, args=args, session_id='chat', tool_call_id=call)
    return directive['message'] if directive else None
"""

NAMES = """
import json
import tools.kanban_tools
from hermes_cli import kanban_db as kb
from tools.kanban_tools_schemas import KANBAN_BLOCK_SCHEMA, KANBAN_CREATE_SCHEMA, KANBAN_UNBLOCK_SCHEMA
from tools.registry import registry
print(json.dumps({
    'tools': registry.get_tool_names_for_toolset('kanban'),
    'fields': sorted(set(KANBAN_CREATE_SCHEMA['parameters']['properties'])
                     | tools.kanban_tools._UNDECLARED_ARGS['kanban_create']),
    'board': kb.DEFAULT_BOARD,
    'block_kinds': KANBAN_BLOCK_SCHEMA['parameters']['properties']['kind']['enum'],
}))
"""

WORKER = LOAD + """
from agent.delegation_context import delegated_child_context

def own():
    return {'complete': seen('kanban_complete', {'summary': 'x'}),
            'comment_elsewhere': seen('kanban_comment', {'task_id': 't_other', 'body': 'x'}),
            'create': seen('kanban_create', card()),
            'section': plugin.render({'platform': 'cli'}).partition(chr(10))[0]}

found = {'run': own()}
with delegated_child_context('child'):
    found['child'] = own()
print(json.dumps(found))
"""

CHAT = LOAD + """
from gateway.platforms.event import MessageEvent
from gateway.session_context import set_session_vars
from hermes_cli import kanban_db as kb
from hermes_cli import kanban_db_connect as kbc
from hermes_cli import kanban_db_dispatch as kbd
from tools.registry import registry
import tools.kanban_tools

def during(origin=None, message_id=None):
    event = MessageEvent(text='a turn', internal=True, message_id=message_id)
    if origin:
        event.set_turn_origin(origin)
    return set_session_vars(platform='local', turn_event=event)

def end(tokens):
    for token in reversed(tokens):
        token.var.reset(token)

found = {'turns': {}}
for name, fields in (('card_report', {'origin': 'kanban_wake'}), ('process', {'origin': 'process_notification'}),
                     ('delegation', {'origin': 'delegation_result'}),
                     ('loop', {'message_id': json.dumps(['loop-tick', 'key', 'n'])}),
                     ('cron_wake', {'message_id': json.dumps(['cron', 'key', 'n'])})):
    tokens = during(**fields)
    found['turns'][name] = seen('kanban_create', card(), name)
    end(tokens)

tokens = during(origin='kanban_wake')

def made(call, **changed):
    args = card(**changed)
    found.setdefault('refused', []).append(seen('kanban_create', args, call))
    return json.loads(registry.dispatch('kanban_create', args))

parent = made('parent')
child = made('child', parents=[parent['task_id']], assignee='researcher')
found['created'] = [parent, child]
connection = kbc.connect()
stored = kb.get_task(connection, parent['task_id'])
found['stored'] = [stored.assignee, stored.workspace_kind, stored.workspace_path, stored.max_runtime_seconds]
kb.complete_task(connection, parent['task_id'], summary='The parent found this.')
found['childs_context'] = kb.build_worker_context(connection, child['task_id'])
found['clean_exit'] = kbd._classify_dead_worker_exit(1, None, 0).event_kind
end(tokens)
print(json.dumps(found))
"""


@pytest.fixture(scope="module")
def world(tmp_path_factory):
    """A Hermes root whose dispatcher takes cards for two agents, a workspace with a job folder, and a board."""
    base = tmp_path_factory.mktemp("kanban-cards").resolve()
    (base / "home").mkdir()
    (base / "hermes").mkdir()
    (base / "hermes" / "config.yaml").write_text("kanban:\n  dispatch_profiles: [writer, researcher]\n")
    (base / "Workspaces" / ".agent" / "20260101-job").mkdir(parents=True)
    (base / "layout.json").write_text(json.dumps(
        {**plugin.workspace_layout.DEFAULT, "root": str(base / "Workspaces"), "areas": [{"name": "Projects"}]}))
    return SimpleNamespace(base=base, folder=base / "Workspaces" / ".agent" / "20260101-job" / "card")


def probe(world, code, **variables):
    pytest.importorskip("hermes_constants", reason="needs the Hermes runtime")
    env = {name: value for name, value in os.environ.items() if not name.startswith(INHERITED)}
    env |= {"HOME": str(world.base / "home"), "HERMES_HOME": str(world.base / "hermes"),
            "HERMES_KANBAN_DB": str(world.base / "board.db"), "DESK_TOOLS_LAYOUT_FILE": str(world.base / "layout.json"),
            **variables}
    done = subprocess.run([sys.executable, "-c", code, str(ROOT / "__init__.py"), str(world.folder)],
                          capture_output=True, text=True, env=env, cwd=str(world.base), timeout=PROBE_DEADLINE)
    assert done.returncode == 0, done.stderr[-3000:]
    return json.loads(done.stdout.splitlines()[-1])


@pytest.fixture(scope="module")
def names(world):
    return probe(world, NAMES)


@pytest.fixture(scope="module")
def chat(world):
    return probe(world, CHAT)


def test_the_guard_knows_every_tool_of_the_runtimes_board(names):
    known = plugin.READS | plugin.WORKER_TOOLS | plugin.CHAT_TOOLS | set(plugin.CLOSED)
    assert names["tools"] == sorted(known)


def test_the_guard_decides_every_field_of_a_new_card(names):
    assert not plugin.ALLOWED_FIELDS & set(plugin.REFUSED_FIELDS)
    assert names["fields"] == sorted(plugin.ALLOWED_FIELDS | set(plugin.REFUSED_FIELDS))


def test_the_board_and_the_block_kind_the_texts_name_are_the_runtimes(names):
    assert names["board"] == plugin.DEFAULT_BOARD
    assert "needs_input" in names["block_kinds"]


def test_the_environment_of_a_cards_worker_gives_the_rules_of_a_run(world):
    """The two variables that ``gateway/session_kanban.py`` ``bind_worker_context`` sets for the run. Its delegated
    child is no run and changes nothing."""
    found = probe(world, WORKER, HERMES_KANBAN_TASK="t_1", HERMES_SESSION_SOURCE="kanban")
    run, child = found["run"], found["child"]
    assert run["complete"] is None and run["section"] == "# You work on one card"
    for refused in (run["create"], run["comment_elsewhere"]):
        assert "This run works on one card and changes no other." in refused
    assert all("A delegated child does not make this write." in child[name]
               for name in ("complete", "comment_elsewhere", "create"))


def test_a_cards_report_lets_a_card_be_made_and_so_does_what_carries_on_the_persons_request(chat):
    turns = chat["turns"]
    assert turns["card_report"] is turns["process"] is turns["delegation"] is None
    assert "a /loop tick started this turn" in turns["loop"]
    assert "a cron job's report started this turn" in turns["cron_wake"]


def test_the_runtimes_handler_takes_what_the_guard_lets_through(world, chat):
    assert chat["refused"] == [None, None]
    assert [made.get("ok") for made in chat["created"]] == [True, True], chat["created"]
    assert chat["stored"] == ["writer", "dir", str(world.folder), 1200]


def test_a_parents_report_reaches_the_card_that_names_it(chat):
    assert "## Parent task results" in chat["childs_context"]
    assert "The parent found this." in chat["childs_context"]


def test_a_run_that_ends_without_a_word_on_its_card_is_booked_as_failed(chat):
    assert chat["clean_exit"] == "protocol_violation"


@pytest.mark.parametrize("module,code", [
    ("agent.subagents.spawn", 'platform="subagent"'),
    ("cron.scheduler", 'platform="cron"'),
    ("gateway.session_hosted_rpc", "platform='bot_room'"),
    ("gateway.session_a2a", "platform='a2a'"),
    ("gateway.config", 'API_SERVER = "api_server"'),
    ("gateway.config", 'WEBHOOK = "webhook"'),
    ("gateway.config", 'MSGRAPH_WEBHOOK = "msgraph_webhook"'),
])
def test_the_runtime_still_names_the_sessions_that_get_no_section_so(module, code):
    pytest.importorskip("hermes_constants", reason="needs the Hermes runtime")
    assert code in Path(importlib.util.find_spec(module).origin).read_text(encoding="utf-8")
    assert code.split("=")[1].strip(" \"'") in plugin.NO_CARDS


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.mark.parametrize("card", ["", "t_1"], ids=["a chat", "a card's run"])
def test_the_runtime_shows_the_section_whole_beside_teamworks_and_the_memorys(tmp_path, monkeypatch, card):
    """All three sections of an agent's prompt, the memory at its longest, fit what the sections share."""
    pytest.importorskip("hermes_constants", reason="needs the Hermes runtime")
    from agent.system_prompt import _plugin_session_info
    from hermes_cli.plugins import PluginManager
    from hermes_cli.plugins_context import PluginContext
    from hermes_cli.plugins_manifest import PluginManifest

    (tmp_path / "config.yaml").write_text("")
    monkeypatch.setenv("HOME", str(tmp_path / "home"))
    monkeypatch.setenv("HERMES_HOME", str(tmp_path))
    monkeypatch.setenv("HERMES_KANBAN_TASK", card)
    teamwork = _load("kanban_cards_teamwork_test", PLUGINS / "orchestration" / "teamwork" / "__init__.py")
    memory = _load("kanban_cards_memory_test", PLUGINS / "context" / "tracked-memory" / "__init__.py")
    memory_file = memory.memory_file
    line = "x" * (memory_file.MAX_CHARS - len(memory_file.section({"memory": ["x"]})) + 1)
    (tmp_path / "user.yaml").write_text("[]\n")
    (tmp_path / "memory.yaml").write_text(f"- text: {line}\n  agents: all\n")
    monkeypatch.setattr(memory_file, "PUBLIC_DIR", tmp_path)
    memory._last_read.clear()

    manager = PluginManager()
    manager._discovered = True
    for module, name, key in ((plugin, plugin.PLUGIN, "guards/kanban-cards"),
                              (teamwork, teamwork.PLUGIN, "orchestration/teamwork"),
                              (memory, memory_file.PLUGIN, "context/tracked-memory")):
        module.register(PluginContext(PluginManifest(name=name, key=key, source="user"), manager))
    session = _plugin_session_info(SimpleNamespace(session_id="s", model="test/model", provider="openrouter",
                                                   platform="cli"))
    sections = {section.id: section.content for section in manager.render_system_prompt_sections(session)}
    assert sections[plugin.PLUGIN] == (plugin.WORKER_SECTION if card else plugin.CHAT_SECTION)
    assert sections[teamwork.PLUGIN] == teamwork.SECTION
    assert sections[memory_file.PLUGIN].endswith(line)
