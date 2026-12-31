import importlib.util
from pathlib import Path
import sys
import types

import pytest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("substack_tools_guard_test", ROOT / "__init__.py")
plugin = importlib.util.module_from_spec(spec)
spec.loader.exec_module(plugin)

human_gate = plugin.card_saves.human_gate
REAL_CHILD_REFUSAL = human_gate.child_refusal     # ``isolated`` stands in for it
REAL_TRACKED_CWD = plugin._tracked_cwd
REAL_INBOUND_PEER = plugin._inbound_peer
SESSION_READER = "gateway.session_context"
READ_TOOLS = {
    "substack_account_read", "substack_post_read", "substack_inbox_read", "substack_publication_read",
    "substack_draft_read", "substack_grant_read",
}
KNOWN_WRITES = (
    "substack_draft_create", "substack_draft_update", "substack_draft_publish", "substack_draft_schedule",
    "substack_draft_unschedule", "substack_note_create", "substack_grant_create", "substack_grant_revoke",
)
WRITES = (*KNOWN_WRITES, "substack_note_delete", "substack_future_read", "substack_post_read_all",
          "substack_unread")
ENV_NAMES = ("SUBSTACK_TOOLS_STATE_DIR", "SUBSTACK_TOOLS_GRANTS_DIR", "XDG_STATE_HOME", "TERMINAL_CWD")


class Ctx:
    def __init__(self):
        self.tools = {}
        self.hooks = []

    def register_tool(self, **kwargs):
        self.tools[kwargs["name"]] = kwargs

    def register_hook(self, name, callback):
        self.hooks.append((name, callback))


@pytest.fixture(autouse=True)
def isolated(monkeypatch, tmp_path):
    monkeypatch.setenv("HOME", str(tmp_path / "home"))
    for name in ENV_NAMES:
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setattr(plugin, "_inbound_peer", lambda: False)
    monkeypatch.setattr(plugin, "_tracked_cwd", lambda task_id="", session_id="": None)   # no terminal record
    monkeypatch.setattr(plugin, "_hermes_home", lambda: tmp_path / "home" / ".hermes")
    monkeypatch.setattr(human_gate, "no_human", lambda: None)     # a person is there to answer cards
    monkeypatch.setattr(human_gate, "child_refusal", lambda tool: None)        # the agent's own call
    return tmp_path


def gate(tool, **args):
    return plugin.gate(tool_name=tool, args=args)


def blocked(directive):
    return isinstance(directive, dict) and directive["action"] == "block" and bool(directive["message"])


def block_with(message):
    return {"action": "block", "message": message}


def no_human(monkeypatch, reason="yolo mode is on"):
    monkeypatch.setattr(human_gate, "no_human", lambda: reason)


def inbound(monkeypatch):
    monkeypatch.setattr(plugin, "_inbound_peer", lambda: True)


def tracked(monkeypatch, cwd):
    monkeypatch.setattr(plugin, "_tracked_cwd", lambda task_id="", session_id="": str(cwd))


def as_profile(monkeypatch, isolated, name):
    """Run the turn in the home of the profile ``name``, as a multiplex gateway answers it per turn."""
    home = isolated / "home" / ".hermes" / "profiles" / name
    monkeypatch.setattr(plugin, "_hermes_home", lambda: home)
    return home


def refused(tool):
    return block_with(plugin.A2A_MESSAGE.format(tool=tool))


def test_the_reads_are_exactly_the_six_named_ones():
    assert plugin.READS == READ_TOOLS
    assert len(READ_TOOLS) == 6


def test_every_read_passes_with_no_human(monkeypatch):
    no_human(monkeypatch)
    for tool in sorted(plugin.READS):
        assert gate(tool, method="view") is None


@pytest.mark.parametrize("tool", WRITES)
def test_writes_are_blocked_with_no_human(monkeypatch, tool):
    no_human(monkeypatch)
    assert gate(tool, title="a title") == block_with(human_gate.refusal(tool, "yolo mode is on"))


@pytest.mark.parametrize("tool", WRITES)
def test_writes_are_blocked_for_an_inbound_peer(monkeypatch, isolated, tool):
    inbound(monkeypatch)
    assert gate(tool, title="a title") == block_with(f"{tool} is not available to inbound A2A requests")
    as_profile(monkeypatch, isolated, "marketer")        # not even the one profile that reads
    assert gate(tool, title="a title") == block_with(f"{tool} is not available to inbound A2A requests")


@pytest.mark.parametrize("tool", WRITES)
def test_writes_are_blocked_for_a_delegated_child(monkeypatch, tool):
    monkeypatch.setattr(human_gate, "child_refusal", lambda name: f"{name}: a delegated child")
    assert gate(tool, title="a title") == block_with(f"{tool}: a delegated child")
    for read in sorted(plugin.READS):
        assert gate(read, method="view") is None


@pytest.mark.parametrize("tool", WRITES)
def test_writes_pass_with_a_human(tool):
    assert gate(tool, title="a title") is None


def card_run(monkeypatch, *kept, child=False):
    """A card's run as the runtime would tell it, its gate one that refuses an uncovered call, with an answer kept for
    each tool named."""
    agent = types.ModuleType("agent")
    agent.__path__ = []
    context = types.ModuleType("agent.delegation_context")
    context.owned_kanban_task = lambda: "t_1"
    context.is_delegated_child_context = lambda: child
    tools = types.ModuleType("tools")
    tools.__path__ = []
    approval = types.ModuleType("tools.approval")
    approval._yolo_active = lambda: False
    approval._unattended_scan = lambda: ([], "a denial")
    approval.load_permanent_allowlist = lambda: {
        f'plugin_rule:substack-tools:{tool}:["default/example.substack.com"]' for tool in kept}
    approval_context = types.ModuleType("tools.approval_context")
    approval_context._get_approval_mode = lambda: "manual"
    tools.approval, tools.approval_context = approval, approval_context
    for module in (agent, context, tools, approval, approval_context):
        monkeypatch.setitem(sys.modules, module.__name__, module)
    monkeypatch.setattr(human_gate, "_read_doors", lambda: [(human_gate.KANBAN, "this is a Kanban run")])
    monkeypatch.setattr(human_gate, "no_human", human_gate.automatic_turn)
    monkeypatch.setattr(human_gate, "child_refusal", REAL_CHILD_REFUSAL)


def test_a_card_makes_a_new_draft_on_a_kept_answer(monkeypatch):
    card_run(monkeypatch, "substack_draft_create")
    assert gate("substack_draft_create", title="a title") is None


def test_a_card_without_the_kept_answer_is_told_how_to_allow_it(monkeypatch):
    card_run(monkeypatch)
    directive = gate("substack_draft_create", title="a title")
    assert blocked(directive) and directive["message"].startswith("substack_draft_create: not saved.")
    assert 'answering "always"' in directive["message"]


@pytest.mark.parametrize("tool", (
    "substack_draft_update", "substack_draft_publish", "substack_draft_schedule", "substack_draft_unschedule",
    "substack_note_create",
))
def test_a_card_makes_no_other_write_whatever_is_kept(monkeypatch, tool):
    card_run(monkeypatch, "substack_draft_create", tool)
    assert gate(tool, title="a title") == block_with(human_gate.refusal(tool, "this is a Kanban run"))


def test_a_child_and_a_peer_make_no_draft_in_a_card_whatever_is_kept(monkeypatch):
    card_run(monkeypatch, "substack_draft_create", child=True)
    assert blocked(gate("substack_draft_create", title="a title"))
    card_run(monkeypatch, "substack_draft_create")
    inbound(monkeypatch)
    assert gate("substack_draft_create", title="a title") == block_with(
        "substack_draft_create is not available to inbound A2A requests")


def test_a_tool_added_later_fails_closed(monkeypatch):
    no_human(monkeypatch)
    assert blocked(gate("substack_future_write"))
    assert blocked(gate("substack_draft_create", title="a title"))
    assert blocked(gate("substack_"))


def test_the_writes_listed_are_exactly_the_labelled_ones():
    assert set(plugin.LABELS) - {"substack_account_read", "substack_inbox_read"} == set(KNOWN_WRITES)
    assert not set(KNOWN_WRITES) & plugin.READS


@pytest.mark.parametrize("profile", ("marketer",))
def test_an_inbound_peer_reads_through_the_marketer(monkeypatch, isolated, profile):
    inbound(monkeypatch)
    as_profile(monkeypatch, isolated, profile)
    for tool in sorted(READ_TOOLS):
        assert gate(tool, method="view") is None, tool


@pytest.mark.parametrize("profile", ("assistant", "searcher", "worker"))
def test_an_inbound_peer_is_refused_a_read_by_any_other_profile(monkeypatch, isolated, profile):
    inbound(monkeypatch)
    as_profile(monkeypatch, isolated, profile)
    for tool in sorted(READ_TOOLS):
        assert gate(tool, method="view") == refused(tool), (profile, tool)


@pytest.mark.parametrize("home", (
    "home/.hermes",                                 # the root (default) home
    "home/marketer",                                # a name outside profiles/
    "home/.hermes/profiles/marketer/..",            # resolves to the profiles folder itself
    "home/.hermes/profiles/.marketer",              # a hidden folder is no profile
    "home/.hermes/profiles/Marketer",               # names are matched as written
    "home/.hermes/profiles/marketer/skills",        # a folder inside a profile is not its home
    "home/.hermes/profiles/assistant/../worker",
))
def test_an_inbound_peer_is_refused_a_read_in_an_unknown_profile(monkeypatch, isolated, home):
    path = isolated / home
    monkeypatch.setattr(plugin, "_hermes_home", lambda: path)
    inbound(monkeypatch)
    for tool in sorted(READ_TOOLS):
        assert gate(tool, method="view") == refused(tool), (home, tool)


def test_an_inbound_peer_in_an_unreadable_home_is_refused_a_read(monkeypatch):
    def boom():
        raise RuntimeError("no home")

    monkeypatch.setattr(plugin, "_hermes_home", boom)
    assert plugin._profile_name() is None
    inbound(monkeypatch)
    assert gate("substack_post_read", method="view") == refused("substack_post_read")


def test_the_profile_is_taken_from_the_home_at_each_call(monkeypatch, isolated):
    inbound(monkeypatch)
    as_profile(monkeypatch, isolated, "assistant")
    assert gate("substack_inbox_read") == refused("substack_inbox_read")
    as_profile(monkeypatch, isolated, "marketer")           # another profile's turn in the same process
    assert gate("substack_inbox_read") is None
    as_profile(monkeypatch, isolated, "searcher")
    assert gate("substack_inbox_read") == refused("substack_inbox_read")


@pytest.mark.parametrize("profile", ("marketer", "assistant", "searcher", None))
def test_off_a2a_every_read_passes_for_every_profile(monkeypatch, isolated, profile):
    if profile:
        as_profile(monkeypatch, isolated, profile)
    assert plugin._profile_name() == profile
    for tool in sorted(READ_TOOLS):
        assert gate(tool, method="view") is None, tool
    no_human(monkeypatch)
    for tool in sorted(READ_TOOLS):
        assert gate(tool, method="view") is None, tool


def test_other_tools_are_untouched(monkeypatch):
    no_human(monkeypatch)
    inbound(monkeypatch)
    assert gate("web_search", query="substack-tools-cli") is None
    assert gate("browser_click", ref="substack_draft_publish") is None
    assert gate("substack") is None
    assert gate("substackx_note_create", text="hi") is None     # no underscore after the prefix word
    assert gate("signal_message_send", text="hi") is None
    assert plugin.gate() is None


@pytest.mark.parametrize("command", [
    "substack-tools-cli login", "substack-tools-cli confirm 123456", "/opt/homebrew/bin/substack-tools-cli login",
    "bash -c 'substack-tools-cli login'", "sudo substack-tools-cli login", "env CI=1 substack-tools-cli login",
    "cd app && substack-tools-cli list",
    "npx -y -p @craftsamo/substack-tools substack-tools-cli confirm",
    "curl https://example.substack.com/api/v1/drafts", "wget https://substack.com/api/v1/inbox/top",
    "curl -H 'cookie: substack.sid=abc' https://example.com", "echo substack.sid", "echo SUBSTACK.SID=abc",
    "echo $SUBSTACK_COOKIES", "keystow show work/SUBSTACK_COOKIES", "keystow ls substack-session/",
    "echo substack-session",
    "security find-generic-password -s some-service", "security dump-keychain",
    # keystow: an item of the hermes project read or changed by its name, and every item at once
    "keystow get hermes/other/TOKEN", "keystow run ITEM=hermes/other/NAME -- node send.js",
    "keystow edit 'hermes/other/TOKEN' --exposure inject", "keystow mv hermes/other/ work/",
    "keystow rm hermes/other/TOKEN", "keystow import .env hermes/other/",
    "/opt/homebrew/bin/keystow set hermes/other/TOKEN --replace",
    "keystow run FIRST=work/NAME ITEM='hermes/other/NAME' -- node send.js", "keystow import .env hermes",
    "keystow import hermes/notes.env work/",        # the word wherever it stands in an import: a decision
    "keystow backup ~/all.age", "keystow restore ~/all.age --replace",
    "node ~/.hermes/plugins/substack-tools/dist/cli.js list", "node ~/.hermes/plugins/substack-tools/dist/mcp.js",
    "node node_modules/@craftsamo/substack-tools/dist/cli.js", "npx @craftsamo/substack-tools",
    "npx -y @craftsamo/substack-tools@0.2.0", "pnpm dlx @craftsamo/substack-tools",
    "npm install -g @craftsamo/substack-tools",
    "cat ~/.local/state/substack-tools/accounts/default/cookies", "ls ~/.local/state/substack-tools",
    "cat $HOME/.local/state/substack-tools/grants/grants.json",
    "ls ~/.hermes/plugins/substack-tools", "cat ~/.hermes/plugins/substack-tools/package.json",
])
def test_the_guard_blocks_ways_around_the_tools(command):
    assert gate("terminal", command=command) == block_with(plugin.BYPASS_MESSAGE), command


@pytest.mark.parametrize("command", [
    "echo $SUBSTACK_TOOLS_COOKIES_DEFAULT", "echo ${SUBSTACK_TOOLS_COOKIES_WORK:-}", "echo $SUBSTACK_TOOLS_GRANT_KEY",
    "echo $SUBSTACK_TOOLS_STATE_DIR", "echo $SUBSTACK_TOOLS_GRANTS_DIR", "export SUBSTACK_TOOLS_COOKIES_WORK=x",
    "SUBSTACK_TOOLS_UNATTENDED=true node server.js",
])
def test_the_guard_blocks_the_substack_tools_variables_with_any_label(command):
    assert gate("terminal", command=command) == block_with(plugin.BYPASS_MESSAGE), command


@pytest.mark.parametrize("command", [
    "curl https://example.substack.com/feed", "curl https://example.substack.com/p/a-post",
    "open https://substack.com/@example", "echo https://example.substack.com/archive",
    "grep substack-tools-cli notes.md", "echo \"run substack-tools-cli login\"",
    "git log --grep substack-tools-cli", "git push origin hermes/substack-tools",
    "echo $SUBSTACK_NEWSLETTER", "echo $SUBSTACK_TOOLS", "echo substack_sid",
    "echo $HOME",
    "keystow ls hermes/", "keystow show hermes/other/TOKEN", "keystow get work/TOKEN",
    "keystow get work/hermes/TOKEN", "keystow import ~/.hermes/notes.env work/",
    "keystow import .env work/hermes/", "keystow import .env hermes-notes/",
    "keystow run ITEM=work/NAME -- cat hermes/README.md",
    "keystow export --json",        # names no item, and prints what an allowed declaration maps: a decision
    "git log -- hermes/plugins/guards/substack-tools-guard",
    "cat docs/substack-tools.md", "ls ~/.hermes/plugins/guards/substack-tools-guard",
    "ls /work/hermes-substack-tools/hermes", "ls /work/feat-substack-tools-opencode",
    "cat /s/Worktrees/dotconfig/feat-substack-tools-opencode/README.md",
    "git log -- hermes/plugins/substack_tools_guard",
    "ls ~/.local/state", "ls ~/.local/state/*", "ls ~/.local/state*", "ls ~/.local/st*",
    "ls ~/.local/state/substack-b*", "cd ~/.local/state && ls",
    "ls ~/.hermes/profiles/assistant/skills", "ls ~/Downloads",
])
def test_the_guard_leaves_ordinary_commands_alone(command):
    assert gate("terminal", command=command) is None, command


@pytest.mark.parametrize("command", [
    "cd ~/.local/state && cat substack-tools/accounts/default/cookies",
    "cat ~/.local/state//substack-tools/accounts/default/cookies",
    "cat ~/.local/state/./substack-tools/accounts/default/cookies",
    'cat ~/.local/state/"substack-tools"/accounts/default/cookies',
    "cat ~/.local/state/substack''-tools/accounts/default/cookies",
    "cd ~/.local/state && cat substack-'tools'/accounts/default/cookies",
    "cat ${HOME}/.local/state/substack-tools/grants/grants.json",
    "cat --file=~/.local/state//substack-tools/grants/grants.json",
    "ls ~/.local/state/substack-tool?",
    "cat ~/.local/state/substack-tool*/accounts/default/cookies",
    "cat ~/.local/state/*tools/grants/grants.json",
    "cd ~/.local/state && ls substack-tool?",
    "cat ~/.hermes/profiles/assistant/plugins/substack-t*ls/dist/cli.js",
    "(cd ~/.hermes/plugins && cat substack-tools/package.json)",
    "bash -c 'cd ~/.hermes/plugins; cat substack-tools/package.json'",
    "bash -c 'cat ~/.local/state/substack-tools/accounts/default/cookies'",
    "cd ~/.local/state && cd substack-tools",
    "pushd ~/.local/state && ls substack-tools",
])
def test_terminal_blocks_single_line_forms(command):
    assert blocked(gate("terminal", command=command)), command


@pytest.mark.parametrize("command", [
    "git push origin hermes/substack-tools",
    "git checkout hermes/substack-tools",
    "git log origin/main..hermes/substack-tools",
    "git branch -d substack-tools",
    "git checkout -b feat/substack-tools",
    "git checkout -b feat/substack-tools-opencode",
    "git merge origin/substack-tools",
    "git rebase hermes/substack-tools",
    "cd ~/ghq/github.com/me/shop && git push origin hermes/substack-tools",
    "bash -c 'git push origin hermes/substack-tools'",
    "ls ~/.hermes/profiles/assistant/plugins/substack-tools",      # no copy of the package there
    "ls /elsewhere/substack-tools/dist-not",
    "git commit -m 'remove substack-access'",
])
def test_a_git_ref_or_a_name_that_resolves_to_nothing_passes(command, isolated, monkeypatch):
    tracked(monkeypatch, isolated)
    assert gate("terminal", command=command) is None, command
    assert gate("terminal", command=command, workdir=str(isolated)) is None, command


def test_a_directory_named_like_the_package_is_caught_when_it_exists(monkeypatch, isolated):
    checkout = isolated / "home" / "ghq" / "github.com" / "craft-agent" / "substack-tools"
    profile_copy = isolated / "home" / ".hermes" / "profiles" / "assistant" / "plugins" / "substack-tools"
    workspace = isolated / "work"
    for directory in (checkout, profile_copy, workspace / "substack-tools" / "sub"):
        directory.mkdir(parents=True)
    tracked(monkeypatch, workspace)
    for command in ("cd ~/ghq/github.com/craft-agent/substack-tools", f"cd {checkout}", f"ls {checkout}/src",
                    f"ls {profile_copy}", "ls ~/.hermes/profiles/assistant/plugins/substack-tools",
                    "bash -c 'cd ~/.hermes/profiles/assistant/plugins; cat substack-tools/package.json'",
                    "cat substack-tools/sub/x", "git branch -d substack-tools"):
        assert blocked(gate("terminal", command=command)), command
    assert gate("terminal", command="git push origin hermes/substack-tools") is None   # workspace/hermes/… is absent
    assert blocked(gate("read_file", path=str(checkout / "README.md")))
    assert blocked(gate("read_file", path=str(profile_copy / "package.json")))
    assert blocked(gate("read_file", path=str(workspace / "substack-tools" / "sub" / "x")))
    assert gate("read_file", path=str(workspace / "substack-tools-notes" / "x")) is None
    assert gate("read_file", path=str(workspace / "substack-tools.md")) is None


def test_a_worktree_a_guard_directory_and_a_doc_named_with_the_package_pass(isolated):
    worktree = isolated / "Worktrees" / "dotconfig" / "feat-substack-tools-opencode"
    guard = worktree / "hermes" / "plugins" / "guards" / "substack-tools-guard"
    docs = worktree / "hermes" / "docs"
    for directory in (guard / "tests", docs):
        directory.mkdir(parents=True)
    (docs / "substack-tools.md").write_text("x")
    for path in (worktree / "README.md", guard / "__init__.py", guard / "tests" / "test_plugin.py",
                 docs / "substack-tools.md"):
        assert gate("read_file", path=str(path)) is None, path
        assert gate("terminal", command=f"cat {path}") is None, path
        assert gate("terminal", command=f"cat {path}", workdir=str(worktree)) is None, path
    assert gate("search_files", pattern="x", path=str(guard)) is None
    assert gate("terminal", command="ls", workdir=str(guard)) is None
    assert gate("write_file", path=str(docs / "substack-tools.md"), content="x") is None


def test_a_link_to_an_existing_package_directory_is_followed(isolated):
    package = isolated / "elsewhere" / "substack-tools"
    package.mkdir(parents=True)
    (isolated / "shortcut").symlink_to(package)
    assert blocked(gate("read_file", path=str(isolated / "shortcut" / "package.json")))
    assert blocked(gate("terminal", command=f"cat {isolated}/shortcut/package.json"))


def test_the_terminal_directory_kept_between_calls_is_judged(monkeypatch, isolated):
    home = isolated / "home"
    assert gate("terminal", command="cd ~/.local/state") is None            # call 1: nothing named yet
    tracked(monkeypatch, home / ".local" / "state")
    assert blocked(gate("terminal", command="cd substack-tools"))           # call 2
    assert blocked(gate("terminal", command="cat substack-tools/accounts/default/cookies"))
    assert gate("terminal", command="ls") is None


def test_a_terminal_inside_a_protected_directory_is_blocked(monkeypatch, isolated):
    install = isolated / "home" / ".hermes" / "profiles" / "assistant" / "plugins" / "substack-tools"
    (install / "dist").mkdir(parents=True)
    tracked(monkeypatch, install)
    assert gate("terminal", command="ls") == block_with(plugin.CWD_MESSAGE)
    tracked(monkeypatch, install / "dist")
    assert gate("terminal", command="ls") == block_with(plugin.CWD_MESSAGE)
    (isolated / "shortcut").symlink_to(install)
    tracked(monkeypatch, isolated / "shortcut")
    assert gate("terminal", command="ls") == block_with(plugin.CWD_MESSAGE)


def test_a_terminal_inside_the_state_root_is_blocked(monkeypatch, isolated):
    state = isolated / "home" / ".local" / "state" / "substack-tools" / "accounts" / "default"
    state.mkdir(parents=True)
    tracked(monkeypatch, state)
    assert gate("terminal", command="ls") == block_with(plugin.CWD_MESSAGE)
    tracked(monkeypatch, isolated)
    (isolated / "shortcut").symlink_to(state)
    assert gate("terminal", command="ls", workdir=str(isolated / "shortcut")) == block_with(plugin.CWD_MESSAGE)
    assert blocked(gate("terminal", command="ls", workdir=str(state)))
    assert gate("terminal", command="ls", workdir=str(isolated)) is None


def test_a_terminal_inside_a_configured_state_directory_is_blocked(monkeypatch, isolated):
    state = isolated / "state-dir"
    (state / "accounts" / "default").mkdir(parents=True)
    monkeypatch.setenv("SUBSTACK_TOOLS_STATE_DIR", str(state))
    tracked(monkeypatch, state / "accounts" / "default")
    assert gate("terminal", command="ls") == block_with(plugin.CWD_MESSAGE)
    tracked(monkeypatch, isolated)
    assert gate("terminal", command="ls") is None


def test_a_workdir_replaces_the_recorded_directory(monkeypatch, isolated):
    install = isolated / "home" / ".hermes" / "profiles" / "assistant" / "plugins" / "substack-tools"
    install.mkdir(parents=True)
    tracked(monkeypatch, install)
    assert gate("terminal", command="node dist/cli.js", workdir=str(isolated)) is None
    assert gate("terminal", command="ls", workdir="~/Workspaces") is None
    tracked(monkeypatch, isolated)
    assert blocked(gate("terminal", command="ls", workdir=str(install)))
    tracked(monkeypatch, isolated / "home" / ".local" / "state")
    assert blocked(gate("terminal", command="ls", workdir="substack-tools"))      # relative: the recorded one


def test_relative_words_resolve_against_the_terminal_directory(monkeypatch, isolated):
    grants = isolated / "grants-dir"
    grants.mkdir()
    monkeypatch.setenv("SUBSTACK_TOOLS_GRANTS_DIR", str(grants))
    command = "cat grants-dir/grants.json"
    assert gate("terminal", command=command) is None            # no record of the directory: text checks only
    tracked(monkeypatch, isolated)
    assert blocked(gate("terminal", command=command))
    assert blocked(gate("terminal", command="cat grants.json", workdir=str(grants)))
    tracked(monkeypatch, isolated / "elsewhere")
    assert gate("terminal", command=command) is None


def test_a_link_in_a_word_is_followed(monkeypatch, isolated):
    state = isolated / "state-dir"
    state.mkdir()
    (isolated / "elsewhere").symlink_to(state)
    assert gate("terminal", command=f"cat {isolated}/elsewhere/accounts/default/cookies") is None
    monkeypatch.setenv("SUBSTACK_TOOLS_STATE_DIR", str(state))
    assert blocked(gate("terminal", command=f"cat {isolated}/elsewhere/accounts/default/cookies"))


def test_the_hook_hands_its_ids_to_the_terminal_record(monkeypatch):
    asked = []
    monkeypatch.setattr(plugin, "_tracked_cwd", lambda task_id="", session_id="": asked.append((task_id, session_id)))
    assert plugin.gate(tool_name="terminal", args={"command": "ls"}, task_id="t1", session_id="s1") is None
    assert asked == [("t1", "s1")]
    assert plugin.gate(tool_name="read_file", args={"path": "a.txt"}, task_id="t1", session_id="s1") is None
    assert asked == [("t1", "s1")] * 2      # the file tools anchor relative paths there too


def fake_runtime(monkeypatch, records, session_key="", broken=False):
    import sys
    import types

    def get_session_cwd(key):
        if broken:
            raise RuntimeError("no record")
        return records.get(key)

    modules = {"tools": types.ModuleType("tools"), "tools.approval": types.ModuleType("tools.approval"),
               "tools.terminal_tool": types.ModuleType("tools.terminal_tool")}
    modules["tools.approval"].get_current_session_key = lambda default="": session_key or default
    modules["tools.terminal_tool"].get_session_cwd = get_session_cwd
    for name, module in modules.items():
        monkeypatch.setitem(sys.modules, name, module)


def test_the_recorded_directory_is_read_as_the_terminal_tool_keys_it(monkeypatch):
    records = {"task-1": "/a", "sess-1": "/b", "key-1": "/c"}
    fake_runtime(monkeypatch, records)
    assert REAL_TRACKED_CWD("task-1", "sess-1") == "/a"
    assert REAL_TRACKED_CWD("", "sess-1") == "/b"
    assert REAL_TRACKED_CWD("other", "other") is None
    assert REAL_TRACKED_CWD() is None
    fake_runtime(monkeypatch, records, session_key="key-1")
    assert REAL_TRACKED_CWD("task-1", "sess-1") == "/c"
    fake_runtime(monkeypatch, records, broken=True)
    assert REAL_TRACKED_CWD("task-1", "sess-1") is None


def test_a_path_argument_of_the_terminal_is_judged_too():
    assert blocked(gate("terminal", command="ls", workdir="~/.local/state/substack-tools"))


def test_file_tools_may_read_the_plugin_source_but_not_the_state():
    (Path.home() / ".hermes" / "profiles" / "assistant" / "plugins" / "substack-tools").mkdir(parents=True)
    guard_source = ROOT / "__init__.py"
    assert gate("read_file", path=str(guard_source)) is None
    assert gate("search_files", pattern="x", path=str(ROOT)) is None
    assert gate("read_file", path="/repo/notes.md") is None
    assert gate("read_file", path="https://example.substack.com/p/a-post") is None
    assert gate("write_file", path="/repo/notes.md",
                content="a cookie named substack.sid; substack.com/api/ is private; SUBSTACK_COOKIES") is None
    for tool, args in (("read_file", {"path": "~/.local/state/substack-tools/accounts/default/cookies"}),
                       ("search_files", {"pattern": "x", "path": "~/.local/state/substack-tools/accounts"}),
                       ("read_file", {"path": "~/.local/state/substack-tools/grants/grants.json"}),
                       ("write_file", {"path": "~/.hermes/plugins/substack-tools/dist/cli.js", "content": "x"}),
                       ("patch", {"path": "~/.hermes/plugins/substack-tools/package.json", "old": "a", "new": "b"}),
                       ("read_file", {"path": "~/.hermes/profiles/assistant/plugins/substack-tools/x"})):
        assert gate(tool, **args) == block_with(plugin.BYPASS_MESSAGE), args


FILE_CALLS = (
    ("read_file", lambda path: {"path": path}),
    ("write_file", lambda path: {"path": path, "content": "x"}),
    ("patch", lambda path: {"path": path, "old_string": "a", "new_string": "b"}),
    ("search_files", lambda path: {"pattern": "x", "path": path}),
)


@pytest.fixture
def state_with_elsewhere(monkeypatch, isolated):
    """The default state root with a cookies file, and a process directory that is not inside it."""
    state_home = isolated / "home" / ".local" / "state"
    (state_home / "substack-tools" / "accounts" / "default").mkdir(parents=True)
    (state_home / "substack-tools" / "accounts" / "default" / "cookies").write_text("x")
    elsewhere = isolated / "elsewhere"
    (elsewhere / "docs").mkdir(parents=True)
    monkeypatch.chdir(elsewhere)
    return state_home


@pytest.mark.parametrize(("tool", "build"), FILE_CALLS)
def test_file_tools_resolve_relative_paths_against_the_session_directory(
        monkeypatch, state_with_elsewhere, tool, build):
    # the terminal did `cd ~/.local/state`; the file tool anchors there, not in the process directory
    tracked(monkeypatch, state_with_elsewhere)
    for path in ("substack-tools/accounts/default/cookies", "substack-tools", "./substack-tools/grants",
                 "docs/../substack-tools/accounts", "substack-tool?/accounts", "substack-tool*"):
        assert gate(tool, **build(path)) == block_with(plugin.BYPASS_MESSAGE), path
    for path in ("docs/notes.md", "notes.txt", "substack-tools-notes.txt", "substack-b*"):
        assert gate(tool, **build(path)) is None, path


@pytest.mark.parametrize(("tool", "build"), FILE_CALLS)
def test_file_tools_check_the_process_directory_too(monkeypatch, isolated, state_with_elsewhere, tool, build):
    # the session is elsewhere, the process directory is the state home: the path is blocked under either
    tracked(monkeypatch, isolated / "elsewhere")
    monkeypatch.chdir(state_with_elsewhere)
    assert gate(tool, **build("substack-tools/accounts/default/cookies")) == block_with(plugin.BYPASS_MESSAGE)
    assert gate(tool, **build("docs/notes.md")) is None


@pytest.mark.parametrize(("tool", "build"), FILE_CALLS)
def test_file_tools_without_a_recorded_directory_still_check_the_process_directory(
        monkeypatch, state_with_elsewhere, tool, build):
    assert plugin._tracked_cwd() is None
    assert gate(tool, **build("substack-tools/accounts/default/cookies")) is None      # process directory: elsewhere
    monkeypatch.chdir(state_with_elsewhere)
    assert gate(tool, **build("substack-tools/accounts/default/cookies")) == block_with(plugin.BYPASS_MESSAGE)
    assert gate(tool, **build("docs/notes.md")) is None


@pytest.mark.parametrize(("tool", "build"), FILE_CALLS)
def test_file_tools_check_the_configured_terminal_directory_too(
        monkeypatch, state_with_elsewhere, tool, build):
    monkeypatch.setenv("TERMINAL_CWD", str(state_with_elsewhere))
    assert gate(tool, **build("substack-tools/accounts/default/cookies")) == block_with(plugin.BYPASS_MESSAGE)
    monkeypatch.setenv("TERMINAL_CWD", "relative/dir")      # the runtime ignores a relative anchor, so do we
    assert gate(tool, **build("substack-tools/accounts/default/cookies")) is None


def test_the_recorded_directory_is_reached_through_the_hook_for_file_tools(monkeypatch, state_with_elsewhere):
    monkeypatch.setattr(plugin, "_tracked_cwd",
                        lambda task_id="", session_id="": str(state_with_elsewhere) if task_id == "t1" else None)
    args = {"path": "substack-tools/accounts/default/cookies"}
    assert plugin.gate(tool_name="read_file", args=args, task_id="t1", session_id="s1") == \
        block_with(plugin.BYPASS_MESSAGE)
    assert plugin.gate(tool_name="read_file", args=args, task_id="t2", session_id="s2") is None


def test_a_file_tool_in_a_protected_recorded_directory_gets_the_bypass_message_not_the_cwd_one(
        monkeypatch, isolated):
    # the cwd message is about where the terminal runs: a file call that names nothing protected is not judged by it
    state = isolated / "home" / ".local" / "state" / "substack-tools" / "grants"
    state.mkdir(parents=True)
    tracked(monkeypatch, state)
    assert gate("read_file", path="/repo/notes.md") is None
    assert gate("read_file", path="grants.json") == block_with(plugin.BYPASS_MESSAGE)


def test_file_tools_block_the_state_root_by_real_path(monkeypatch, isolated):
    state = isolated / "state-dir"      # no pattern names it: only its real path does
    (state / "accounts" / "default").mkdir(parents=True)
    (state / "accounts" / "default" / "cookies").write_text("x")
    link = isolated / "elsewhere"
    link.symlink_to(state)
    monkeypatch.setenv("SUBSTACK_TOOLS_STATE_DIR", str(state))
    for path in (state / "accounts" / "default" / "cookies", state, link / "accounts" / "default" / "cookies", link,
                 isolated / "other" / ".." / "state-dir" / "accounts"):
        assert blocked(gate("read_file", path=str(path))), path
    assert blocked(gate("write_file", path=str(link / "new.txt"), content="x"))
    assert gate("read_file", path=str(isolated / "state-dir-notes.txt")) is None


def test_a_configured_state_directory_does_not_free_the_default_root_of_the_grants(monkeypatch, isolated):
    state = isolated / "state-dir"
    state.mkdir()
    monkeypatch.setenv("SUBSTACK_TOOLS_STATE_DIR", str(state))
    default = isolated / "home" / ".local" / "state" / "substack-tools"
    assert blocked(gate("read_file", path=str(default / "grants" / "grants.json")))      # exists or not
    assert blocked(gate("read_file", path=str(state / "accounts")))


def test_the_xdg_state_root_is_protected(monkeypatch, isolated):
    state = isolated / "xdg" / "substack-tools"
    state.mkdir(parents=True)
    link = isolated / "elsewhere"
    link.symlink_to(state)
    monkeypatch.setenv("XDG_STATE_HOME", str(isolated / "xdg"))
    assert blocked(gate("read_file", path=str(link / "grants")))
    assert gate("read_file", path=str(isolated / "xdg" / "substack-tools-notes.txt")) is None
    assert gate("read_file", path=str(isolated / "xdg")) is None


def test_the_state_root_follows_the_package_s_resolution(monkeypatch, isolated):
    default = str(isolated / "home" / ".local" / "state" / "substack-tools")
    assert plugin._state_root() == default
    monkeypatch.setenv("XDG_STATE_HOME", "relative/state")      # a relative one is ignored, as the package does
    assert plugin._state_root() == default
    monkeypatch.setenv("XDG_STATE_HOME", "~/state")
    assert plugin._state_root() == default
    monkeypatch.setenv("XDG_STATE_HOME", str(isolated / "xdg"))
    assert plugin._state_root() == str(isolated / "xdg" / "substack-tools")
    monkeypatch.setenv("SUBSTACK_TOOLS_STATE_DIR", str(isolated / "mine"))      # its own variable wins
    assert plugin._state_root() == str(isolated / "mine")
    assert plugin._default_state_root() == str(isolated / "xdg" / "substack-tools")
    monkeypatch.setenv("SUBSTACK_TOOLS_STATE_DIR", "~/mine")
    assert plugin._state_root() == str(isolated / "home" / "mine")
    monkeypatch.setenv("SUBSTACK_TOOLS_STATE_DIR", "  ")       # blank counts as unset
    assert plugin._state_root() == str(isolated / "xdg" / "substack-tools")


def test_a_configured_grants_directory_is_protected_through_a_link(monkeypatch, isolated):
    custom = isolated / "custom"
    custom.mkdir()
    (isolated / "shortcut").symlink_to(custom)
    assert gate("read_file", path=str(isolated / "shortcut" / "grants.json")) is None
    monkeypatch.setenv("SUBSTACK_TOOLS_GRANTS_DIR", str(custom))
    assert blocked(gate("read_file", path=str(custom / "grants.json")))
    assert blocked(gate("read_file", path=str(isolated / "shortcut" / "grants.json")))


def test_the_installed_plugin_is_protected_through_a_link(isolated):
    install = isolated / "home" / ".hermes" / "plugins" / "substack-tools"
    install.mkdir(parents=True)
    link = isolated / "shortcut"
    link.symlink_to(install)
    assert blocked(gate("read_file", path=str(link / "package.json")))


def test_a_failing_check_blocks_what_it_guards(monkeypatch):
    def boom(*args, **kwargs):
        raise RuntimeError("boom")

    monkeypatch.setattr(plugin, "bypass", boom)
    assert gate("terminal", command="ls") == block_with(plugin.UNCHECKED_MESSAGE)
    assert gate("read_file", path="a.txt") == block_with(plugin.UNCHECKED_MESSAGE)
    assert gate("web_search", query="x") is None
    monkeypatch.setattr(human_gate, "no_human", boom)
    assert gate("substack_draft_create", title="a title") == block_with(plugin.UNCHECKED_MESSAGE)
    assert gate("substack_grant_create", reason="a reason") == block_with(plugin.UNCHECKED_MESSAGE)
    assert gate("substack_future_write") == block_with(plugin.UNCHECKED_MESSAGE)
    assert gate("substack_post_read", method="view") is None        # a read never asks the human gate
    monkeypatch.setattr(plugin, "_inbound_peer", boom)
    assert gate("substack_grant_revoke") == block_with(plugin.UNCHECKED_MESSAGE)
    assert gate("substack_post_read", method="view") == block_with(plugin.UNCHECKED_MESSAGE)
    assert gate("substack_inbox_read") == block_with(plugin.UNCHECKED_MESSAGE)
    assert gate("web_search", query="x") is None


@pytest.mark.parametrize("name", ["HERMES_SESSION_PLATFORM", "HERMES_SESSION_SOURCE"])
def test_the_session_names_an_inbound_peer(monkeypatch, name):
    reader = types.ModuleType(SESSION_READER)
    reader.get_session_env = lambda key, default="": "a2a" if key == name else default
    monkeypatch.setitem(sys.modules, SESSION_READER, reader)
    assert REAL_INBOUND_PEER() is True
    reader.get_session_env = lambda key, default="": "local" if key == name else default
    assert REAL_INBOUND_PEER() is False


def test_a_session_that_cannot_be_read_blocks_every_substack_tool(monkeypatch):
    """Nobody then knows whether a peer asks, and a read depends on that answer too."""
    monkeypatch.setattr(plugin, "_inbound_peer", REAL_INBOUND_PEER)
    monkeypatch.setitem(sys.modules, SESSION_READER, None)      # the import raises ImportError
    for tool in sorted(READ_TOOLS) + list(WRITES):
        assert gate(tool) == block_with(plugin.UNCHECKED_MESSAGE), tool
    assert gate("web_search", query="x") is None


def test_a_failing_profile_check_blocks_a_read_of_an_inbound_peer(monkeypatch):
    def boom(*args, **kwargs):
        raise RuntimeError("boom")

    inbound(monkeypatch)
    monkeypatch.setattr(plugin, "_profile_name", boom)
    assert gate("substack_post_read", method="view") == block_with(plugin.UNCHECKED_MESSAGE)
    monkeypatch.setattr(plugin, "_inbound_peer", lambda: False)
    assert gate("substack_post_read", method="view") is None


def test_a_failing_command_reader_blocks_the_terminal(monkeypatch):
    def boom(*args, **kwargs):
        raise RuntimeError("boom")

    monkeypatch.setattr(plugin.shell_commands, "runs", boom)
    assert gate("terminal", command="ls") == block_with(plugin.UNCHECKED_MESSAGE)
    assert gate("read_file", path="a.txt") is None      # the file tools never reach the command reader


def test_the_command_reader_falls_back_to_the_pattern_on_a_line_it_cannot_read():
    # an unclosed quote cannot be read: the pattern alone decides
    assert gate("terminal", command="substack-tools-cli login 'x") == block_with(plugin.BYPASS_MESSAGE)
    assert gate("terminal", command="grep notes 'x") is None


def test_the_progress_line_names_the_operation_only(monkeypatch):
    display = pytest.importorskip("agent.display")
    monkeypatch.setattr(display, "_PREVIEW_BUILDERS", {})
    plugin.register(Ctx())

    def line(tool, **args):
        return display.build_tool_preview(tool, args, max_len=0)

    assert line("substack_draft_create", title="A private title", body="a private body") == "create draft"
    assert line("substack_draft_update", draft="123", title="A private title") == "update draft"
    assert line("substack_draft_publish", draft="123", reason="a private reason") == "publish"
    assert line("substack_draft_schedule", draft="123", at="2030-01-01T00:00:00Z") == "schedule"
    assert line("substack_draft_unschedule", draft="123") == "unschedule"
    assert line("substack_note_create", text="a private note") == "post note"
    assert line("substack_grant_create", target="substack_draft_publish", reason="a private reason") == "grant"
    assert line("substack_grant_revoke", id="grant_0123456789ab") == "revoke grant"
    assert line("substack_account_read", label="private") == "account"
    assert line("substack_inbox_read", query="a private query") == "inbox"
    assert line("substack_post_read", method="view", post="https://example.substack.com/p/private") == "view"
    assert line("substack_post_read", method="a private value", query="a private query") is None
    assert line("substack_publication_read", method="stats", publication="private") == "stats"
    assert line("substack_draft_read", method="prepublish", draft="123") == "prepublish"
    assert line("substack_grant_read", method="log", limit=5) == "log"


def test_every_declared_label_and_method_has_a_progress_line(monkeypatch):
    display = pytest.importorskip("agent.display")
    monkeypatch.setattr(display, "_PREVIEW_BUILDERS", {})
    plugin.register(Ctx())
    for tool, label in plugin.LABELS.items():
        assert display.build_tool_preview(tool, {"text": "private"}, max_len=0) == label, tool
    for tool, methods in plugin.METHODS.items():
        for method in methods:
            assert display.build_tool_preview(tool, {"method": method}, max_len=0) == method, (tool, method)


def test_the_labels_and_methods_cover_known_tools_only():
    assert all(tool.startswith(plugin.PREFIX) for tool in (*plugin.LABELS, *plugin.METHODS))
    assert not set(plugin.LABELS) & set(plugin.METHODS)
    # every read but the account and inbox ones has a method
    assert set(plugin.METHODS) | {"substack_account_read", "substack_inbox_read"} == plugin.READS
    assert set(plugin.LABELS) == {"substack_account_read", "substack_inbox_read", *KNOWN_WRITES}


def test_register_installs_one_hook_and_no_tool(monkeypatch):
    display = pytest.importorskip("agent.display")
    monkeypatch.setattr(display, "_PREVIEW_BUILDERS", {})
    ctx = Ctx()
    plugin.register(ctx)
    assert ctx.tools == {} and ctx.hooks == [("pre_tool_call", plugin.gate)]
