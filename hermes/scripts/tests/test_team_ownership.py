"""The team pass: the ownership table and the agent configurations of the team tree.

Fixture tables and trees are written as JSON (a YAML subset) under ``tmp_path``; the real tables are
checked as they are. Agent and capability names in fixtures are neutral: no private name is spelled here.
"""

from __future__ import annotations

import copy
import importlib.util
import json
import re
import sys
from pathlib import Path

import pytest

SCRIPTS = Path(__file__).resolve().parents[1]
HERMES = SCRIPTS.parent


def load(name: str, filename: str):
    if name not in sys.modules:
        spec = importlib.util.spec_from_file_location(name, SCRIPTS / filename)
        assert spec and spec.loader
        module = importlib.util.module_from_spec(spec)
        sys.modules[name] = module
        spec.loader.exec_module(module)
    return sys.modules[name]


team = load("hermes_team_ownership", "team_ownership.py")
source_tree = sys.modules["hermes_source_tree"]

TABLE = {
    "agents": {"example": {}, "other": {}, "third": {}},
    "capabilities": {
        "note-access": {"owner": "example", "users": ["other"]},
        "evm-access": {"owner": "overlay", "users": ["other"]},
        "stripe-access": {"owner": "example", "users": []},
        "session-history": {"owner": None, "users": ["all"]},
        "tool-a/read": {"owner": "example", "users": []},
        "tool-a/write": {"owner": "other", "users": ["third"]},
        "tool-b": {"owner": "example", "users": []},
        "image_gen": {"owner": "example", "users": []},
        "cronjob": {"owner": None, "users": ["example", "overlay"]},
        "browser/example": {"owner": "example", "users": []},
    },
    "support": ["skill-topology", "keystow-interactive", "cascade"],
    "dropped": ["retired"],
}
PINS = {
    "pinned": {"requires": ["pinned-guard"], "requires_setting": "guards"},
    "plain": {"requires": ["plain-guard"]},
}
# The table with the pinned packages of PINS and their guards.
PINNED_TABLE = {
    **TABLE,
    "capabilities": {
        **TABLE["capabilities"],
        "pinned": {"owner": "example", "users": []},
        "plain": {"owner": "example", "users": []},
    },
}
OVERLAY_TABLE = {
    "agents": {"extra": {}},
    "capabilities": {
        "evm-access": {"owner": "extra"},
        "cronjob": {"users": ["extra"]},
        "job/example-gate": {"owner": "extra", "users": []},
    },
}
PLUGIN_IDS = ("web3/evm-access", "social/note-access", "stripe-access", "orchestration/session-history")


def write(path: Path, data) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data), encoding="utf-8")


def changed(base: dict, **sections) -> dict:
    """A copy of ``base`` whose top-level sections are replaced."""
    data = copy.deepcopy(base)
    data.update(sections)
    return data


def with_row(key: str, row: dict | None, base: dict = TABLE) -> dict:
    data = copy.deepcopy(base)
    if row is None:
        del data["capabilities"][key]
    else:
        data["capabilities"][key] = row
    return data


APPROVED_SKILLS = {"write_approval": True}
NO_BOTS = {platform: {"enabled": False} for platform in team.BOT_PLATFORMS}
NO_BOT_TOOLSETS: dict[str, list] = {platform: [] for platform in team.BOT_PLATFORMS}


def config(
    enabled=(),
    toolsets=None,
    platform_toolsets=None,
    entries=None,
    agent=None,
    skills=APPROVED_SKILLS,
    guards=team.MANDATORY_GUARDS,
    create_dir=team.LEARNED_CREATE_DIR,
    disabled=None,
    platforms=NO_BOTS,
) -> dict:
    """A configuration that holds what every home must; ``guards=()`` and ``create_dir=None`` leave that out."""
    data: dict = {
        "plugins": {"enabled": [*guards, *enabled]},
        "platforms": platforms,
        "platform_toolsets": {**NO_BOT_TOOLSETS, **(platform_toolsets or {})},
    }
    if disabled is not None:
        data["plugins"]["disabled"] = disabled
    if skills is not None or create_dir is not None:
        data["skills"] = dict(skills or {})
        if create_dir is not None:
            data["skills"]["create_dir"] = create_dir
    if entries is not None:
        data["plugins"]["entries"] = entries
    if toolsets is not None:
        data["toolsets"] = toolsets
    if agent is not None:
        data["agent"] = agent
    return data


def owner_entry(plugin_id: str, owner) -> dict:
    return {plugin_id: {"settings": {"owner": owner}}}


def tree(
    tmp_path: Path,
    table: dict | None = TABLE,
    overlay_table: dict | None = None,
    agents: dict | None = None,
    overlay_agents: dict | None = None,
    plugins=PLUGIN_IDS,
):
    """Write a public ``hermes/`` root (and an overlay's, when it has a table or agents); return its Sources."""
    public = tmp_path / "public" / "hermes"
    if table is not None:
        write(source_tree.team_table(public), table)
    for name, data in (agents or {}).items():
        write(source_tree.team_dir(public) / name / "config.example.yaml", data)
    for plugin_id in plugins:
        write(public / "plugins" / plugin_id / "plugin.yaml", {"name": plugin_id.rsplit("/", 1)[-1]})
    overlay = None
    if overlay_table is not None or overlay_agents is not None:
        overlay = tmp_path / "overlay" / "hermes"
        overlay.mkdir(parents=True)
        if overlay_table is not None:
            write(source_tree.team_table(overlay), overlay_table)
        for name, data in (overlay_agents or {}).items():
            write(source_tree.team_dir(overlay) / name / "config.yaml", data)
    return team.Sources(public, overlay)


def check(tmp_path: Path, **kwargs) -> list[str]:
    errors: list[str] = []
    team.validate_team(errors, tree(tmp_path, **kwargs))
    return errors


def mentions(errors: list[str], *texts: str) -> bool:
    return any(all(text in error for text in texts) for error in errors)


# ── the setting ──────────────────────────────────────────────────────────────


def test_the_team_tree_is_reached_through_the_setting(tmp_path: Path) -> None:
    root = tmp_path / "hermes"
    assert source_tree.team_dir(root) == root / source_tree.TEAM
    assert source_tree.team_table(root) == root / source_tree.TEAM / "ownership.yaml"
    assert source_tree.live_dir(root) == root / source_tree.LIVE
    assert (source_tree.LIVE, source_tree.TEAM) == ("profiles", "agents")
    assert source_tree.hermes_root() == HERMES


def test_the_overlay_is_the_named_checkout_else_the_default(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    named = tmp_path / "named"
    default = tmp_path / "default"
    monkeypatch.setattr(source_tree, "DEFAULT_OVERLAY", default)
    monkeypatch.delenv(source_tree.OVERLAY_ENV, raising=False)
    assert source_tree.overlay_root() is None
    (default / "hermes").mkdir(parents=True)
    assert source_tree.overlay_root() == default
    assert source_tree.overlay_hermes_root() == default / "hermes"
    monkeypatch.setenv(source_tree.OVERLAY_ENV, str(named))
    assert source_tree.overlay_root() is None, "a named checkout that does not exist is absent, not the default"
    named.mkdir()
    assert source_tree.overlay_root() == named
    assert source_tree.overlay_hermes_root() is None, "a checkout without hermes/ holds no overlay"
    (named / "hermes").mkdir()
    assert source_tree.overlay_hermes_root() == named / "hermes"
    monkeypatch.setenv(source_tree.OVERLAY_ENV, "")
    assert source_tree.overlay_root() == default


# ── the real tables and tree ─────────────────────────────────────────────────


def test_the_public_table_passes_alone() -> None:
    errors: list[str] = []
    table = team.build_table(team.Sources(HERMES, None), errors)
    assert errors == []
    assert table is not None and table.rows and not table.with_overlay


def test_the_public_and_the_overlay_tables_pass_together() -> None:
    overlay = source_tree.overlay_hermes_root()
    if overlay is None or not source_tree.team_table(overlay).is_file():
        pytest.skip("the private overlay's ownership table is not present")
    errors: list[str] = []
    table = team.build_table(team.Sources(HERMES, overlay), errors)
    assert errors == []
    assert table is not None and table.with_overlay
    assert all(row["owner"] != team.OVERLAY for row in table.rows.values())


def test_the_team_tree_passes() -> None:
    errors: list[str] = []
    team.validate_team(errors)
    assert errors == []


def test_the_validator_runs_the_team_pass() -> None:
    spec = importlib.util.spec_from_file_location("validate_profile_skills_team", SCRIPTS / "validate-profile-skills.py")
    assert spec and spec.loader
    validator = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(validator)
    errors: list[str] = []
    agents, capabilities, skills, lines = validator.validate_team(errors)
    assert errors == [] and capabilities > 0 and agents >= 0 and skills >= 0 and lines >= 0


def test_the_owner_setting_plugins_are_the_plugins_that_load_the_owner_module() -> None:
    """Every plugin that reads ``settings.owner`` is named once, and nothing else is."""
    loading: set[str] = set()
    for manifest in sorted([*(HERMES / "plugins").glob("*/plugin.yaml"), *(HERMES / "plugins").glob("*/*/plugin.yaml")]):
        plugin = manifest.parent
        group_shared = plugin.parent / "_shared"
        in_group = plugin.parent != HERMES / "plugins" and group_shared.is_dir()
        shared = {path.name: path.read_text(encoding="utf-8") for path in group_shared.glob("*.py")} if in_group else {}
        sources = "\n".join(
            path.read_text(encoding="utf-8")
            for path in plugin.rglob("*.py")
            if "tests" not in path.relative_to(plugin).parts
        )

        def mentions_file(text: str, filename: str) -> bool:
            return re.search(rf"(?<![\w]){re.escape(filename)}", text) is not None

        using = {name for name, text in shared.items() if mentions_file(text, "owner.py")}
        while grown := {
            name for name, text in shared.items() if name not in using and any(mentions_file(text, other) for other in using)
        }:
            using |= grown
        if mentions_file(sources, "owner.py") or any(mentions_file(sources, name) for name in using):
            loading.add(plugin.name)
    assert loading == set(team.OWNER_SETTING_PLUGINS)


def test_every_owner_setting_plugin_is_of_the_tree_and_a_capability_or_dropped() -> None:
    errors: list[str] = []
    table = team.build_table(team.Sources(HERMES, None), errors)
    assert table is not None
    ids = team.plugin_ids(HERMES)
    for name in team.OWNER_SETTING_PLUGINS:
        assert name in table.rows or name in table.dropped, name
        assert name in ids, name


# ── the table ────────────────────────────────────────────────────────────────


def test_a_table_passes_with_no_agent_directory(tmp_path: Path) -> None:
    errors: list[str] = []
    agents, capabilities = team.validate_team(errors, tree(tmp_path))
    assert errors == [] and agents == 0 and capabilities == len(TABLE["capabilities"])


def test_a_missing_public_table_is_an_error(tmp_path: Path) -> None:
    assert mentions(check(tmp_path, table=None), "ownership table not found")


def test_an_unknown_top_level_key_is_refused(tmp_path: Path) -> None:
    assert mentions(check(tmp_path, table=changed(TABLE, extras=[])), "unknown top-level key 'extras'")


def test_an_owner_or_user_outside_the_roster_is_refused(tmp_path: Path) -> None:
    assert mentions(check(tmp_path, table=with_row("tool-b", {"owner": "stranger", "users": []})), "tool-b", "owner 'stranger'")
    assert mentions(check(tmp_path, table=with_row("tool-b", {"owner": "example", "users": ["stranger"]})), "tool-b", "user 'stranger'")
    assert mentions(check(tmp_path, table=with_row("tool-b", {"owner": "all", "users": []})), "tool-b", "owner 'all'")
    assert mentions(check(tmp_path, table=with_row("tool-b", {"owner": ["example"], "users": []})), "tool-b", "owner")


def test_all_covers_users_and_a_null_owner_is_a_row(tmp_path: Path) -> None:
    assert check(tmp_path, table=with_row("tool-b", {"owner": None, "users": ["all"]})) == []


def test_a_row_names_its_owner_and_its_users(tmp_path: Path) -> None:
    assert mentions(check(tmp_path, table=with_row("tool-b", {"users": []})), "tool-b has no owner")
    assert mentions(check(tmp_path, table=with_row("tool-b", {"owner": "example"})), "tool-b has no users")
    assert mentions(check(tmp_path, table=with_row("tool-b", {"owner": "example", "users": "other"})), "tool-b", "users must be a list")
    assert mentions(check(tmp_path, table=with_row("tool-b", {"owner": "example", "users": [], "note": 1})), "unknown field 'note'")
    assert mentions(check(tmp_path, table=with_row("tool-b", "example")), "tool-b must be a mapping")


def test_the_overlay_owner_is_allowed_without_the_overlay_and_a_missing_overlay_is_not_an_error(tmp_path: Path) -> None:
    assert check(tmp_path) == []
    assert check(tmp_path, overlay_agents={}) == [], "an overlay checkout without a table leaves overlay owners alone"


def test_the_overlay_fills_its_owner_adds_users_agents_and_rows(tmp_path: Path) -> None:
    errors: list[str] = []
    sources = tree(tmp_path, overlay_table=OVERLAY_TABLE)
    table = team.build_table(sources, errors)
    assert errors == [] and table is not None
    assert table.rows["evm-access"] == {"owner": "extra", "users": ["other"]}
    assert table.rows["cronjob"]["users"] == ["example", "extra"], "the overlay user placeholder is replaced"
    assert table.rows["job/example-gate"] == {"owner": "extra", "users": []}
    assert table.roster == {"example", "other", "third", "extra"}


def test_an_unfilled_overlay_owner_is_refused_when_the_overlay_is_present(tmp_path: Path) -> None:
    errors = check(tmp_path, overlay_table={"agents": {"extra": {}}, "capabilities": {}})
    assert mentions(errors, "evm-access", "unfilled")


@pytest.mark.parametrize("owner", ["stranger", None, "overlay", ["extra"]])
def test_the_overlay_fills_with_an_agent_of_the_roster(tmp_path: Path, owner) -> None:
    overlay = changed(OVERLAY_TABLE, capabilities={"evm-access": {"owner": owner}})
    errors = check(tmp_path, overlay_table=overlay)
    assert errors, owner


def test_the_overlay_cannot_replace_a_public_owner(tmp_path: Path) -> None:
    overlay = changed(OVERLAY_TABLE, capabilities={"evm-access": {"owner": "extra"}, "tool-b": {"owner": "extra"}})
    assert mentions(check(tmp_path, overlay_table=overlay), "tool-b", "cannot replace")
    same = changed(OVERLAY_TABLE, capabilities={"evm-access": {"owner": "extra"}, "tool-b": {"owner": "example"}})
    assert check(tmp_path / "same", overlay_table=same) == []


def test_an_overlay_row_of_its_own_is_complete_and_its_agents_are_new(tmp_path: Path) -> None:
    overlay = changed(OVERLAY_TABLE, capabilities={"evm-access": {"owner": "extra"}, "job/own": {"owner": "extra"}})
    assert mentions(check(tmp_path, overlay_table=overlay), "job/own has no users")
    clash = changed(OVERLAY_TABLE, agents={"example": {}})
    assert mentions(check(tmp_path / "clash", overlay_table=clash), "example is in both ownership tables")
    unknown = changed(OVERLAY_TABLE, support=["x"])
    assert mentions(check(tmp_path / "unknown", overlay_table=unknown), "unknown top-level key 'support'")


def test_support_and_dropped_are_plugin_lists_with_no_overlap(tmp_path: Path) -> None:
    assert mentions(check(tmp_path, table=changed(TABLE, support="cascade")), "support must be a list")
    assert mentions(check(tmp_path / "a", table=changed(TABLE, dropped=[1])), "dropped must be a list")
    assert mentions(check(tmp_path / "b", table=changed(TABLE, support=["cascade", "tool-b"])), "tool-b", "capability and in support")
    assert mentions(check(tmp_path / "c", table=changed(TABLE, support=["cascade", "tool-a"])), "tool-a", "capability and in support")
    assert mentions(check(tmp_path / "d", table=changed(TABLE, dropped=["retired", "note-access"])), "note-access", "in dropped")
    assert mentions(check(tmp_path / "e", table=changed(TABLE, support=["cascade", "retired"])), "retired", "support and in dropped")


# ── the agent directories ────────────────────────────────────────────────────


def test_an_agent_directory_is_an_agent_of_the_roster(tmp_path: Path) -> None:
    assert check(tmp_path, agents={"example": config()}) == []
    assert mentions(check(tmp_path / "x", agents={"stranger": config()}), "stranger", "not in the ownership table's roster")


def test_a_directory_without_a_config_example_is_not_an_agent(tmp_path: Path) -> None:
    sources = tree(tmp_path)
    (source_tree.team_dir(sources.hermes) / "stranger" / "skills").mkdir(parents=True)
    errors: list[str] = []
    assert team.validate_team(errors, sources)[0] == 0 and errors == []


def test_an_agent_enables_a_capability_as_its_owner_or_a_user(tmp_path: Path) -> None:
    owned = owner_entry("social/note-access", "example")
    agents = {
        "example": config(["note-access", "tool-b", "tool-a", "session-history"], entries=owned),
        "other": config(["note-access", "tool-a", "session-history"], entries=owned),
        "third": config(["tool-a", "session-history"]),
    }
    assert check(tmp_path, agents=agents) == []


def test_an_agent_that_is_neither_owner_nor_user_cannot_enable_a_capability(tmp_path: Path) -> None:
    errors = check(tmp_path, agents={"third": config(["note-access", "tool-b"]), "other": config(["tool-b"])})
    assert mentions(errors, "third enables note-access", "note-access")
    assert mentions(errors, "third enables tool-b")
    assert mentions(errors, "other enables tool-b")
    assert not mentions(errors, "example enables")


def test_a_plugin_with_toolset_rows_needs_one_of_them(tmp_path: Path) -> None:
    table = with_row("tool-a/write", {"owner": "other", "users": []})
    assert check(tmp_path, table=table, agents={"other": config(["tool-a"])}) == []
    assert mentions(check(tmp_path / "x", table=table, agents={"third": config(["tool-a"])}), "third enables tool-a", "tool-a/read, tool-a/write")


def test_a_browser_identity_is_not_a_plugin(tmp_path: Path) -> None:
    assert mentions(check(tmp_path, agents={"example": config(["browser"])}), "example enables browser", "no capability")


def test_support_plugins_and_guards_follow_their_tool(tmp_path: Path) -> None:
    ok = {"example": config(["cascade", "tool-b", "tool-b-guard"])}
    assert check(tmp_path, agents=ok) == []
    assert mentions(check(tmp_path / "x", agents={"example": config(["tool-b-guard"])}), "tool-b-guard without tool-b")
    assert mentions(check(tmp_path / "y", agents={"example": config(["retired"])}), "retired", "does not carry over")
    assert mentions(check(tmp_path / "z", agents={"example": config(["mystery"])}), "mystery", "no capability")


def test_a_native_toolset_belongs_to_its_owner_and_users(tmp_path: Path) -> None:
    assert check(tmp_path, agents={"example": config(toolsets=["image_gen", "file"], platform_toolsets={"cli": ["image_gen"]})}) == []
    top = check(tmp_path / "a", agents={"other": config(toolsets=["image_gen"])})
    assert mentions(top, "other lists the toolset image_gen")
    platform = check(tmp_path / "b", agents={"other": config(platform_toolsets={"cli": ["file"], "api": ["image_gen"], "x": None})})
    assert mentions(platform, "other lists the toolset image_gen")
    user = check(tmp_path / "c", agents={"third": config(toolsets=["cronjob"])})
    assert mentions(user, "third lists the toolset cronjob"), "an overlay placeholder user is no agent"
    assert check(tmp_path / "d", agents={"example": config(toolsets=["cronjob"])}) == []


def test_the_owner_setting_names_the_owner_of_the_capability(tmp_path: Path) -> None:
    entries = {**owner_entry("social/note-access", "example"), **owner_entry("stripe-access", "example")}
    agents = {"example": config(["note-access", "stripe-access"], entries=entries)}
    assert check(tmp_path, agents=agents) == []


def test_every_enabling_agent_names_the_owner_a_user_included(tmp_path: Path) -> None:
    owned = owner_entry("social/note-access", "example")
    ok = {"other": config(["note-access"], entries=owned)}
    assert check(tmp_path, agents=ok) == []
    for index, entries in enumerate((None, {}, owner_entry("social/note-access", "other"), owner_entry("note-access", "example"),
                                     {"social/note-access": {"settings": {}}}, {"social/note-access": {"settings": {"owner": None}}})):
        errors = check(tmp_path / str(index), agents={"other": config(["note-access"], entries=entries)})
        assert mentions(errors, 'plugins.entries."social/note-access".settings.owner must be \'example\''), (index, errors)


def test_an_ungrouped_plugin_is_keyed_by_its_bare_name(tmp_path: Path) -> None:
    assert check(tmp_path, agents={"example": config(["stripe-access"], entries=owner_entry("stripe-access", "example"))}) == []
    errors = check(tmp_path / "x", agents={"example": config(["stripe-access"])})
    assert mentions(errors, 'plugins.entries."stripe-access".settings.owner')


def test_a_capability_without_an_owner_needs_no_owner_setting(tmp_path: Path) -> None:
    assert check(tmp_path, agents={"third": config(["session-history"])}) == []


def test_an_overlay_owned_capability_names_the_overlay_owner(tmp_path: Path) -> None:
    agents = {"other": config(["evm-access"])}
    assert check(tmp_path, agents=agents) == [], "without the overlay the owner is unknown"
    errors = check(tmp_path / "x", agents=agents, overlay_table=OVERLAY_TABLE)
    assert mentions(errors, 'plugins.entries."web3/evm-access".settings.owner must be \'extra\'')
    entries = owner_entry("web3/evm-access", "extra")
    assert check(tmp_path / "y", agents={"other": config(["evm-access"], entries=entries)}, overlay_table=OVERLAY_TABLE) == []


def test_an_owner_setting_plugin_missing_from_the_tree_is_reported(tmp_path: Path) -> None:
    errors = check(tmp_path, agents={"example": config(["stripe-access"])}, plugins=())
    assert mentions(errors, "stripe-access", "not a plugin of this tree")


def test_bot_mode_protocol_stays_on(tmp_path: Path) -> None:
    assert mentions(check(tmp_path, agents={"example": config(agent={"bot_mode_protocol": False})}), "bot_mode_protocol must stay on")
    assert check(tmp_path / "a", agents={"example": config(agent={"bot_mode_protocol": True})}) == []
    assert check(tmp_path / "b", agents={"example": config(agent={})}) == []
    assert check(tmp_path / "c", agents={"example": config()}) == []


@pytest.mark.parametrize("skills", [{"write_approval": False}, {}, None, {"write_approval": "true"}])
def test_an_agent_holds_skill_writes_for_approval(tmp_path: Path, skills) -> None:
    errors = check(tmp_path, agents={"example": config(skills=skills)})
    assert mentions(errors, "skills.write_approval must be true", "what example writes"), errors


def test_the_overlay_agent_configs_hold_skill_writes_too(tmp_path: Path) -> None:
    errors = check(tmp_path, overlay_table=OVERLAY_TABLE, overlay_agents={"extra": config(skills=None)})
    assert mentions(errors, "what extra writes", "config.yaml"), errors


@pytest.mark.parametrize("skills", [{"write_approval": False}, None])
def test_the_root_configs_hold_skill_writes_for_approval(tmp_path: Path, skills) -> None:
    sources = tree(tmp_path, overlay_agents={})
    assert sources.overlay is not None
    roots = (sources.hermes / "config.example.yaml", sources.overlay / "config.yaml")
    for path in roots:
        write(path, config(skills=skills))
    errors: list[str] = []
    team.validate_team(errors, sources)
    for path in roots:
        assert mentions(errors, "what the root profile writes", str(path)), errors
    for path in roots:
        write(path, config())
    errors = []
    team.validate_team(errors, sources)
    assert errors == []


def test_an_absent_root_config_is_no_error(tmp_path: Path) -> None:
    assert check(tmp_path, overlay_agents={}) == []


def test_an_unreadable_config_is_an_error(tmp_path: Path) -> None:
    sources = tree(tmp_path, agents={"example": config()})
    (source_tree.team_dir(sources.hermes) / "example" / "config.example.yaml").write_text("- not\n- a mapping\n", encoding="utf-8")
    errors: list[str] = []
    team.validate_team(errors, sources)
    assert mentions(errors, "agent config must be a mapping")


def test_the_overlay_configs_are_checked_too(tmp_path: Path) -> None:
    errors = check(tmp_path, overlay_table=OVERLAY_TABLE, overlay_agents={"extra": config(["tool-b"]), "example": config(["tool-b"])})
    assert mentions(errors, "extra enables tool-b")
    assert not mentions(errors, "example enables")
    ok = check(tmp_path / "x", overlay_table=OVERLAY_TABLE, overlay_agents={"extra": config(["job-free"], toolsets=["cronjob"])})
    assert mentions(ok, "job-free"), "an overlay agent's plugins are checked against the merged table"
    stranger = check(tmp_path / "y", overlay_table=OVERLAY_TABLE, overlay_agents={"stranger": config()})
    assert mentions(stranger, "stranger", "roster")


def test_the_overlay_agent_uses_what_the_overlay_table_gives_it(tmp_path: Path) -> None:
    entries = owner_entry("web3/evm-access", "extra")
    agents = {"extra": config(["evm-access", "cascade"], toolsets=["cronjob"], entries=entries)}
    assert check(tmp_path, overlay_table=OVERLAY_TABLE, overlay_agents=agents) == []


# ── no bot ───────────────────────────────────────────────────────────────────


@pytest.mark.parametrize("platform", team.BOT_PLATFORMS)
@pytest.mark.parametrize("setting", [{"enabled": True}, {"extra": {}}, None])
def test_an_agent_that_does_not_turn_a_bot_off_is_refused(tmp_path: Path, platform: str, setting) -> None:
    platforms = {name: value for name, value in {**NO_BOTS, platform: setting}.items() if value is not None}
    errors = check(tmp_path, agents={"example": config(platforms=platforms)})
    assert len(errors) == 1 and mentions(errors, f"platforms.{platform}.enabled must be false", "mobile-access.md"), errors


@pytest.mark.parametrize("platform", team.BOT_PLATFORMS)
@pytest.mark.parametrize("toolsets", [["web"], None])
def test_a_messaging_platform_with_tools_or_without_a_list_is_refused(tmp_path: Path, platform: str, toolsets) -> None:
    errors = check(tmp_path, agents={"example": config(["cascade"], platform_toolsets={platform: toolsets})})
    assert len(errors) == 1 and mentions(errors, f"platform_toolsets.{platform} must be an empty list"), errors


def test_the_overlay_agents_run_no_bot_either(tmp_path: Path) -> None:
    errors = check(tmp_path, overlay_table=OVERLAY_TABLE, overlay_agents={"extra": config(platforms={})})
    assert len(errors) == 2 and mentions(errors, "platforms.telegram.enabled must be false (extra", "config.yaml"), errors


# ── the guards and the learned folder ────────────────────────────────────────


@pytest.mark.parametrize("guard", team.MANDATORY_GUARDS)
def test_an_agent_without_a_guard_is_refused(tmp_path: Path, guard: str) -> None:
    others = tuple(name for name in team.MANDATORY_GUARDS if name != guard)
    errors = check(tmp_path, agents={"example": config(guards=others)})
    assert len(errors) == 1 and mentions(errors, f"{guard} plugin is not enabled", "config.example.yaml"), errors


@pytest.mark.parametrize("prefix", ["", "guards/"])
@pytest.mark.parametrize("guard", team.MANDATORY_GUARDS)
def test_an_agent_that_disables_a_guard_is_refused(tmp_path: Path, guard: str, prefix: str) -> None:
    errors = check(tmp_path, agents={"example": config(disabled=[f"{prefix}{guard}"])})
    assert len(errors) == 1 and mentions(errors, f"{guard} plugin is disabled"), errors


@pytest.mark.parametrize("create_dir", ["skills", None])
def test_an_agent_that_does_not_send_learned_skills_to_their_folder_is_refused(tmp_path: Path, create_dir) -> None:
    errors = check(tmp_path, agents={"example": config(create_dir=create_dir)})
    assert len(errors) == 1 and mentions(errors, f"skills.create_dir must be 'skills/learned', got {create_dir!r}")


def pinned_check(tmp_path: Path, data: dict) -> list[str]:
    sources = tree(tmp_path, table=PINNED_TABLE, agents={"example": data})
    write(sources.hermes / "scripts" / "external-plugins.json", PINS)
    errors: list[str] = []
    team.validate_team(errors, sources)
    return errors


def pinned_entry(guards) -> dict:
    return {"pinned": {"settings": {"guards": guards}}}


def test_a_pinned_package_is_enabled_with_its_guard(tmp_path: Path) -> None:
    ok = config(["pinned", "pinned-guard", "plain", "plain-guard"], entries=pinned_entry(["pinned-guard"]))
    assert pinned_check(tmp_path, ok) == []
    errors = pinned_check(tmp_path / "x", config(["plain"]))
    assert len(errors) == 1 and mentions(errors, "plain is enabled without plain-guard"), errors


@pytest.mark.parametrize("entries", [None, pinned_entry([]), pinned_entry("pinned-guard"), {"pinned": None}])
def test_a_pinned_package_names_its_guard_in_its_setting(tmp_path: Path, entries) -> None:
    errors = pinned_check(tmp_path, config(["pinned", "pinned-guard"], entries=entries))
    assert len(errors) == 1 and mentions(errors, "pinned does not name pinned-guard in guards"), errors


def test_the_root_configs_hold_the_guards_and_the_learned_folder(tmp_path: Path) -> None:
    sources = tree(tmp_path, overlay_agents={})
    assert sources.overlay is not None
    write(sources.hermes / "scripts" / "external-plugins.json", PINS)
    roots = (sources.hermes / "config.example.yaml", sources.overlay / "config.yaml")
    for path in roots:
        write(path, config(["plain"], guards=(), create_dir=None))
    errors: list[str] = []
    team.validate_team(errors, sources)
    for path in roots:
        for guard in team.MANDATORY_GUARDS:
            assert mentions(errors, f"{guard} plugin is not enabled", str(path)), errors
        assert mentions(errors, "skills.create_dir must be", str(path)), errors
        assert mentions(errors, "plain is enabled without plain-guard", str(path)), errors


def test_the_overlay_agent_configs_hold_the_guards_and_the_learned_folder(tmp_path: Path) -> None:
    agents = {"extra": config(guards=(), create_dir=None)}
    errors = check(tmp_path, overlay_table=OVERLAY_TABLE, overlay_agents=agents)
    for guard in team.MANDATORY_GUARDS:
        assert mentions(errors, f"{guard} plugin is not enabled", "config.yaml"), errors
    assert mentions(errors, "skills.create_dir must be", "config.yaml"), errors


def test_the_overlays_own_pinned_package_is_enabled_with_its_guard(tmp_path: Path) -> None:
    table = with_row("own", {"owner": "extra", "users": []}, base=OVERLAY_TABLE)
    sources = tree(tmp_path, overlay_table=table, overlay_agents={"extra": config(["own"])})
    assert sources.overlay is not None
    write(sources.overlay / team.OVERLAY_PINS_FILE, {"own": {"requires": ["own-guard"]}})
    errors: list[str] = []
    team.validate_team(errors, sources)
    assert len(errors) == 1 and mentions(errors, "own is enabled without own-guard"), errors


@pytest.mark.parametrize("manifest", ["{", "[]"])
def test_an_overlay_manifest_that_cannot_be_read_leaves_the_tracked_pins(tmp_path: Path, manifest: str) -> None:
    sources = tree(tmp_path, overlay_agents={})
    assert sources.overlay is not None
    write(sources.hermes / "scripts" / "external-plugins.json", PINS)
    (sources.overlay / team.OVERLAY_PINS_FILE).write_text(manifest, encoding="utf-8")
    assert team.plugin_pins(sources) == PINS


def test_a_plugins_section_of_a_wrong_type_is_reported_as_missing(tmp_path: Path) -> None:
    errors = check(tmp_path, agents={"example": changed(config(), plugins=["skill-topology"])})
    assert mentions(errors, "skill-topology plugin is not enabled"), errors


def test_the_plugin_ids_come_from_the_manifests(tmp_path: Path) -> None:
    sources = tree(tmp_path)
    write(sources.hermes / "plugins" / "_shared" / "plugin.yaml", {"name": "shared"})
    write(sources.hermes / "plugins" / "group" / "renamed" / "plugin.yaml", {"name": "other-name"})
    ids = team.plugin_ids(sources.hermes)
    assert ids["evm-access"] == "web3/evm-access" and ids["stripe-access"] == "stripe-access"
    assert ids["other-name"] == "group/renamed"
    assert "shared" not in ids
