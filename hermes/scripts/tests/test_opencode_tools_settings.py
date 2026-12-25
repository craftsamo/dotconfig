"""Engineer's ``opencode-tools`` settings in its ``config.example.yaml``.

``opencode-tools`` is the third-party plugin that replaced the in-repo ``opencode`` one. What the
package cannot check for itself is pinned here: the guard it requires, the deadline nesting, the role
shape, what a run may publish by itself, for whom and after whose word, and the rules a run's caller
never has to re-open.
"""

from __future__ import annotations

import importlib.util
from pathlib import Path
import re

import hermes_yaml as yaml
import pytest


HERMES = Path(__file__).resolve().parents[2]
_SOURCE_TREE_SPEC = importlib.util.spec_from_file_location("hermes_source_tree", HERMES / "scripts" / "source_tree.py")
assert _SOURCE_TREE_SPEC and _SOURCE_TREE_SPEC.loader
source_tree = importlib.util.module_from_spec(_SOURCE_TREE_SPEC)
_SOURCE_TREE_SPEC.loader.exec_module(source_tree)
EXAMPLE = source_tree.team_dir(HERMES) / "engineer" / "config.example.yaml"

PLUGIN = "opencode-tools"
GUARD = "opencode-tools-guard"
TOOLSETS = ["service", "run", "request", "instruction", "worktree", "history"]
ROLE_NAMES = ["plan", "review", "debug", "design", "build"]
WRITE_ROLES = ["build"]
ROLE_KEYS = {"agent", "policy", "model", "alternate", "caller_model", "note"}
RULE_KEYS = {"action", "resource", "effect"}
EFFECTS = {"allow", "deny", "ask"}
NOTE_PREFIX = "Hermes is the client commissioning this work"
NOTE_LIMIT = 2000
RULE_LIMIT = 100
# The reply deadline is waited inside one tool call, so the caller's deadline must outlast it.
CALLER_MARGIN_SECONDS = 30
# Placeholder login whose repositories and boards a write run may publish to; the overlay's config names the real one.
OWNER = "example-owner"
# What no rule can hold, since a rule sees a tool and its target: the build note states each as the run's own limit.
PUBLICATION_LIMITS = (
    "Push only this run's task branch and the layers of its stack, to `origin`",
    "a push that replaces remote commits is only their leased update after a rebase or a fixup",
    "only on this run's own PRs, its issue and that issue's board item",
    "attach no file, put no PR on a board, create no label or milestone",
    "assign or mention nobody but the repository's owner",
    "no subagent pushes or writes GitHub",
)
# The order no rule can hold either, since a rule never sees whether Hermes accepted: the build note keeps the run from
# publishing until Hermes says so.
PUBLICATION_ORDER = (
    "Until Hermes tells you it has accepted this run's work, push nothing and write no PR or stack: no create, edit,"
    " ready or link",
    "report what you built, the checks you ran with their output, git_push_read's preview and each PR's head, base,"
    " title and body",
    "Once Hermes has accepted it, on repositories owned by",
    "preview again, send it with git_push_send and open each PR with github_pr_create",
    "If a branch or a commit in that preview differs from what you reported, report again instead",
    "A later change to a pushed branch or a PR's text is reported and accepted the same way first",
    "the run's issue does not wait",
    "On any other owner's repository, and where the brief holds publication back, push only when Hermes says so and"
    " write nothing on GitHub",
)
# The package binds a session to the branch it was started on and continues it nowhere else, which no rule can hold
# a run to: the build note keeps the run on that branch and has it cut a stack below it.
BRANCH_BINDING = (
    "Stay on this session's branch throughout, or the session cannot be continued",
    "cut lower layers below it with git_rebase_split `at`, never `add`",
)
# What the run says before it calls these two tools, for its caller to compare with what the request shows.
PUSH_ANNOUNCEMENT = ("Say first which remote, branches and commits it sends: Hermes compares that with the request before"
                     " it answers")
VERIFY_ANNOUNCEMENT = ("Before you call git_commit_verify, say its command and any setup: Hermes compares that with the"
                       " request")
# How a write run reads another project's source, since no rule opens a directory outside its worktree.
SOURCE_COPY = ("copy the directories you need into the temporary directory OpenCode names for you, with one command, and"
               " read them there")
# What a published text must not carry, in the note every role reads.
TEXT_HYGIENE = "none names a Phase, a decision number, the tools or agents that did the work, a local path"
# A run's request for these can only be rejected: what the rules do not allow outright is denied, never asked.
NEVER_APPROVED = ["github_issue_create", "github_project_item_edit", "github_pr_create", "github_stack_link",
                  "github_pr_edit", "github_pr_merge", "git_worktree_add", "signal_message_send",
                  "substack_draft_publish"]


def _matches(pattern: str, value: str, shell: bool = False) -> bool:
    """OpenCode's wildcard: ``*`` any run, ``?`` one character, a shell pattern's trailing `` *`` optional."""
    optional = shell and pattern.endswith(" *")
    body = pattern[:-2] if optional else pattern
    regex = "".join(".*" if c == "*" else "." if c == "?" else re.escape(c) for c in body)
    return re.fullmatch(regex + ("( .*)?" if optional else ""), value, re.S) is not None


def _decide(rules: list[dict], action: str, resource: str) -> str | None:
    """The last rule whose action and resource match wins; ``None`` when none does."""
    effect = None
    for rule in rules:
        if _matches(rule["action"], action) and _matches(rule["resource"], resource, action == "shell"):
            effect = rule["effect"]
    return effect


@pytest.fixture(scope="module")
def config() -> dict:
    return yaml.safe_load(EXAMPLE.read_text()) or {}


@pytest.fixture(scope="module")
def entry(config) -> dict:
    return config["plugins"]["entries"][PLUGIN]


@pytest.fixture(scope="module")
def settings(entry) -> dict:
    return entry["settings"]


def test_the_in_repo_opencode_plugin_is_gone(config):
    assert "opencode" not in config
    assert "opencode" not in config["plugins"]["enabled"]
    assert "opencode" not in config["toolsets"]
    for platform, toolsets in config["platform_toolsets"].items():
        assert "opencode" not in toolsets, f"platform_toolsets.{platform} still lists opencode"


def test_the_guard_is_required(settings):
    assert settings["require_plugins"] == [GUARD]


def test_the_entry_and_settings(entry, settings, config):
    assert entry["allow_gateway_injection"] is True
    assert settings["notify"] is True
    assert settings["language"] == "ja"
    assert settings["wait_seconds"] + CALLER_MARGIN_SECONDS < config["timeouts"]["tools"]["sequential_call"]
    assert settings["worktree_root"] == "~/Worktrees"
    # Every job's worktree is one target, so an answer kept once covers them all. The package takes a boolean only.
    assert settings["target_worktree_root"] is True
    assert "~/ghq" in settings["protected_dirs"]
    assert settings["toolsets"] == TOOLSETS


def test_the_example_keeps_no_answer(config):
    """An entry names a machine's paths and lets a write run with no card: the private configuration's to hold."""
    assert config["command_allowlist"] == []


def test_no_read_root_holds_the_home_directory(settings):
    home = Path.home().resolve()
    for root in settings["read_roots"]:
        assert root not in ("~", "~/"), "a read root never is the home directory"
        path = Path(root).expanduser().resolve()
        assert path != home and path not in home.parents, f"{root} holds the home directory, where credentials live"


def test_no_rule_opens_a_directory_outside_the_worktree(settings):
    """The package checks a shell command's directory under ``external_directory`` as it does a read, so an allow
    would let a write run work in that checkout, the runtime's included. The note has it read a copy instead."""
    for policy, rules in settings["rules"].items():
        opened = [rule for rule in rules if rule["effect"] == "allow" and _matches(rule["action"], "external_directory")]
        assert not opened, f"{policy}: {opened}"
    assert SOURCE_COPY in settings["note"]


def test_roles(settings):
    roles = settings["roles"]
    assert list(roles) == ROLE_NAMES
    assert [name for name, role in roles.items() if role["policy"] == "write"] == WRITE_ROLES
    for name, role in roles.items():
        assert role["caller_model"] == "allow", name
        assert set(role) <= ROLE_KEYS, f"{name}: unknown keys {sorted(set(role) - ROLE_KEYS)}"


def test_notes_fit_the_limit(settings):
    note = settings["note"]
    assert note.startswith(NOTE_PREFIX)
    assert len(note) <= NOTE_LIMIT
    for name, role in settings["roles"].items():
        assert len(role.get("note", "")) <= NOTE_LIMIT, name


def test_only_the_build_note_carries_the_publication_contract(settings):
    build_note = settings["roles"]["build"]["note"]
    for phrase in (f"`{OWNER}`", 'overrides "do not push" above', "git_push_send", "github_pr_create"):
        assert phrase in build_note, phrase
    # A rule sees a tool and its target only: what a call must not carry is the note's to say.
    for limit in PUBLICATION_LIMITS:
        assert limit in build_note, limit
    note = settings["note"]
    assert "git_push_send" not in note
    assert "github_pr_create" not in note
    for name, role in settings["roles"].items():
        if role["policy"] == "read-only":
            assert "git_push_send" not in role.get("note", ""), name


def test_the_build_note_holds_publication_until_hermes_accepts(settings):
    build_note = settings["roles"]["build"]["note"]
    for phrase in PUBLICATION_ORDER:
        assert phrase in build_note, phrase
    for phrase in BRANCH_BINDING:
        assert phrase in build_note, phrase
    # The sentence that holds publication back comes before the note names either tool that publishes.
    hold = build_note.index(PUBLICATION_ORDER[0])
    for tool in ("git_push_send", "github_pr_create"):
        assert hold < build_note.index(tool), tool


def test_the_general_note_keeps_published_text_clean(settings):
    assert TEXT_HYGIENE in settings["note"]


def test_rules_are_well_formed(settings):
    assert set(settings["rules"]) == {"read-only", "write"}
    for policy, rules in settings["rules"].items():
        assert len(rules) <= RULE_LIMIT, policy
        for rule in rules:
            assert set(rule) == RULE_KEYS, f"{policy}: {rule}"
            assert rule["effect"] in EFFECTS, f"{policy}: {rule}"


READ_ONLY_DECISIONS = [
    ("shell", "gh stack view", "deny"),
    ("shell", "gh issue create -t x", "deny"),
    ("shell", "gh pr merge 3", "deny"),
    ("shell", "gh pr -R o/r merge 3", "deny"),
    ("shell", "gh pr checkout 3", "deny"),
    ("shell", "gh pr -R o/r checkout 3", "deny"),
    ("shell", "gh pr --repo o/r checkout 3", "deny"),
    ("git_commit_create", "*", "deny"),
    ("git_repo_read", "*", "allow"),
    ("git_worktree_add", "*", "deny"),
    ("subagent", "worker", "deny"),
    ("github_pr_create", "*", "deny"),
]
WRITE_DECISIONS = [
    ("shell", "gh stack view", "allow"),
    ("shell", "gh stack rebase", "ask"),
    ("shell", "gh stack push", "deny"),
    ("shell", "gh stack submit --draft", "deny"),
    ("shell", "git merge main", "ask"),
    ("shell", "git merge-base a b", None),
    # A run publishes from its task worktree, on the owner's repositories and boards, through the tools. Its push
    # waits for the run's caller.
    ("git_push_send", "/Users/someone/Worktrees/app/task-fix", "ask"),
    # Elsewhere a push is denied, never left to the agent's own ask, which the run's caller could approve.
    ("git_push_send", "/Users/someone/ghq/github.com/owner/app", "deny"),
    ("git_push_send", "*", "deny"),
    ("github_pr_create", f"{OWNER}/app", "allow"),
    ("github_pr_edit", f"{OWNER}/app", "allow"),
    ("github_pr_ready", f"{OWNER}/app", "allow"),
    ("github_stack_link", f"{OWNER}/app", "allow"),
    ("github_issue_edit", f"{OWNER}/app", "allow"),
    ("github_issue_comment", f"{OWNER}/app", "allow"),
    ("github_project_item_edit", f"{OWNER}/projects/3", "allow"),
    # Every other owner, and a target the tool could not resolve, stays denied.
    ("github_pr_create", "another-owner/app", "deny"),
    ("github_pr_create", "*", "deny"),
    ("github_issue_edit", "another-owner/app", "deny"),
    ("github_project_item_edit", "another-owner/projects/3", "deny"),
    # What lands, reaches other people or plans the work is never a run's, on any owner.
    ("github_pr_merge", f"{OWNER}/app", "deny"),
    ("github_pr_close", f"{OWNER}/app", "deny"),
    ("github_pr_comment", f"{OWNER}/app", "deny"),
    ("github_issue_create", f"{OWNER}/app", "deny"),
    ("github_issue_close", f"{OWNER}/app", "deny"),
    ("github_project_item_add", f"{OWNER}/projects/3", "deny"),
    ("github_release_create", f"{OWNER}/app", "deny"),
    ("github_workflow_run", f"{OWNER}/app", "deny"),
    ("github_repo_create", f"{OWNER}/app", "deny"),
    # The `gh` forms that write are closed, a flag before the group included; the rules match a command's text
    # and are no sandbox.
    ("shell", "gh pr create --fill", "deny"),
    ("shell", "gh pr -R owner/app edit 3 --title x", "deny"),
    ("shell", "gh pr merge 3", "deny"),
    ("shell", "gh pr checkout 3", "deny"),
    ("shell", "gh issue comment 3 -b x", "deny"),
    ("shell", "gh release create v1", "deny"),
    ("shell", "gh workflow run deploy.yml", "deny"),
    ("shell", "gh -R owner/app pr create --fill", "deny"),
    ("shell", "gh --repo owner/app issue comment 3 -b x", "deny"),
    ("shell", "gh run list -R owner/app", None),
]
COMMON_DECISIONS = [
    ("github_pr_read", "*", "allow"),
    ("signal_message_send", "*", "deny"),
    ("x_post_read", "*", "deny"),
    ("x_search", "*", None),
    ("google_gmail_send", "*", "deny"),
    ("substack_post_read", "*", "deny"),
    ("substack_draft_publish", "*", "deny"),
    ("shell", "gh api repos/o/r/dependabot/alerts", "allow"),
    ("shell", "gh api --paginate repos/o/r/dependabot/alerts", "allow"),
    ("shell", "gh api repos/o/r/dependabot/alerts/1 -X PATCH", "deny"),
    ("shell", "gh api repos/o/r/pulls", "deny"),
    ("shell", "gh repo delete o/r", "deny"),
    ("shell", "git remote set-url origin x", "deny"),
    ("shell", "pnpm -r publish", "deny"),
    ("shell", "keystow", "deny"),
    ("shell", "keystow ls", None),
    ("shell", "keystow --help", None),
    ("read", "/x/.envrc", "deny"),
]
DECISIONS = (
    [("read-only", *case) for case in READ_ONLY_DECISIONS]
    + [("write", *case) for case in WRITE_DECISIONS]
    + [(policy, *case) for policy in ("read-only", "write") for case in COMMON_DECISIONS]
)


@pytest.mark.parametrize(
    ("policy", "action", "resource", "expected"),
    DECISIONS,
    ids=[f"{policy}:{action}:{resource}" for policy, action, resource, _ in DECISIONS],
)
def test_rule_decisions(settings, policy, action, resource, expected):
    assert _decide(settings["rules"][policy], action, resource) == expected


def test_only_the_owner_is_published_to(settings):
    published = {
        policy: [
            rule for rule in rules
            if rule["effect"] == "allow" and rule["action"].startswith("github_") and not rule["action"].endswith("_read")
        ]
        for policy, rules in settings["rules"].items()
    }
    for rule in published["write"]:
        assert rule["resource"] == f"{OWNER}/*", rule
    actions = {rule["action"] for rule in published["write"]}
    assert len(actions) == 7
    assert actions == {
        "github_pr_create", "github_pr_edit", "github_pr_ready", "github_stack_link", "github_issue_edit",
        "github_issue_comment", "github_project_item_edit",
    }
    assert published["read-only"] == []


def test_a_push_is_asked_for_in_a_task_worktree_only(settings):
    rules = settings["rules"]
    assert [rule for rule in rules["write"] if rule["action"] == "git_push_send"] == [
        {"action": "git_push_send", "resource": "*", "effect": "deny"},
        {"action": "git_push_send", "resource": "*/Worktrees/*", "effect": "ask"},
    ]
    assert not [rule for rule in rules["read-only"] if rule["action"] == "git_push_send" and rule["effect"] != "deny"]
    assert _decide(rules["read-only"], "git_push_send", "/Users/someone/Worktrees/app/task-fix") == "deny"


def test_the_callers_answer_can_let_a_push_and_a_commit_check_through(settings):
    """Neither is reject-only, or a run could never publish, nor check its commits."""
    for tool in ("git_push_send", "git_commit_verify"):
        assert not any(_matches(pattern, tool) for pattern in settings["never_approve"]), tool
    assert _decide(settings["rules"]["write"], "git_commit_verify", "/Users/someone/Worktrees/app/task-fix") is None


def test_the_notes_have_a_run_say_what_it_is_about_to_ask_for(settings):
    """The caller compares the run's word with the request, so each note asks for that word before the call."""
    build_note = settings["roles"]["build"]["note"]
    assert PUSH_ANNOUNCEMENT in build_note
    assert build_note.index("send it with git_push_send") < build_note.index(PUSH_ANNOUNCEMENT)
    assert VERIFY_ANNOUNCEMENT in settings["note"]


def test_never_approve_covers_the_writes_a_caller_must_not_approve(settings):
    patterns = settings["never_approve"]
    for tool in NEVER_APPROVED:
        assert any(_matches(pattern, tool) for pattern in patterns), f"{tool} must stay reject-only"


def test_no_rule_asks_for_what_can_only_be_rejected(settings):
    """An ask its caller can only reject stalls the run: such an action is denied instead."""
    for policy, rules in settings["rules"].items():
        for rule in rules:
            if rule["effect"] == "ask":
                assert not any(_matches(p, rule["action"]) for p in settings["never_approve"]), f"{policy}: {rule}"
