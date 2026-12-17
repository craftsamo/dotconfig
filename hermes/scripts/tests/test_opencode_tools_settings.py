"""The Assistant's ``opencode-tools`` settings in ``config.example.yaml``.

``opencode-tools`` is the third-party plugin that replaced the in-repo ``opencode`` one. The
example holds only its ``plugins.entries`` settings (the private overlay enables the plugin and its
toolsets), and what the package cannot check for itself is pinned here: the guard it requires, the
deadline nesting, the role shape and the rules a run's caller never has to re-open.
"""

from __future__ import annotations

from pathlib import Path
import re

import hermes_yaml as yaml
import pytest


HERMES = Path(__file__).resolve().parents[2]
EXAMPLE = HERMES / "profiles" / "assistant" / "config.example.yaml"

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
# A run's request for these can only be rejected: the Assistant opens PRs and writes GitHub itself.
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


def test_the_example_does_not_enable_the_plugin(config):
    """Enabling a third-party plugin is the private overlay's; the example holds its settings."""
    assert PLUGIN not in config["plugins"]["enabled"]
    assert PLUGIN not in config["toolsets"]


def test_the_guard_is_required(settings):
    assert settings["require_plugins"] == [GUARD]


def test_the_entry_and_settings(entry, settings, config):
    assert entry["allow_gateway_injection"] is True
    assert settings["notify"] is True
    assert settings["language"] == "ja"
    assert settings["wait_seconds"] + CALLER_MARGIN_SECONDS < config["timeouts"]["tools"]["sequential_call"]
    assert settings["worktree_root"] == "~/Worktrees"
    assert "~/ghq" in settings["protected_dirs"]
    assert settings["toolsets"] == TOOLSETS


def test_no_read_root_holds_the_home_directory(settings):
    home = Path.home().resolve()
    for root in settings["read_roots"]:
        assert root not in ("~", "~/"), "a read root never is the home directory"
        path = Path(root).expanduser().resolve()
        assert path != home and path not in home.parents, f"{root} holds the home directory, where credentials live"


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
    ("github_pr_create", "*", "deny"),
    ("github_stack_link", "*", "deny"),
    ("github_pr_edit", "*", "deny"),
    ("github_issue_create", "*", "deny"),
    ("github_project_item_edit", "*", "deny"),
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


def test_never_approve_covers_the_writes_a_caller_must_not_approve(settings):
    patterns = settings["never_approve"]
    for tool in NEVER_APPROVED:
        assert any(_matches(pattern, tool) for pattern in patterns), f"{tool} must stay reject-only"


def test_no_rule_asks_for_what_can_only_be_rejected(settings):
    """An ask the Assistant can only reject stalls the run: such an action is denied instead."""
    for policy, rules in settings["rules"].items():
        for rule in rules:
            if rule["effect"] == "ask":
                assert not any(_matches(p, rule["action"]) for p in settings["never_approve"]), f"{policy}: {rule}"
