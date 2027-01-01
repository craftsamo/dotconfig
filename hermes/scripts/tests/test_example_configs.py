"""The tracked ``config.example.yaml`` files must run on a stock runtime.

The real ``config.yaml`` files are private and may name providers a fresh
machine does not have (a plugin provider). What the repo tracks is what a fresh
machine, a task worktree and every other test reads, so it names the one
Anthropic provider, ``anthropic``, and must not list a tier twice: Hermes skips an identical
provider+model pair, so a duplicate is a silently dead tier.
"""

from __future__ import annotations

import fnmatch
import os
from pathlib import Path

import hermes_yaml as yaml
import pytest


HERMES = Path(__file__).resolve().parents[2]
CONFIGS = sorted(HERMES.glob("agents/*/config.example.yaml")) + [HERMES / "config.example.yaml"]
RETIRED_PROVIDERS = {"anthropic-oauth"}
# The package skill mixes reads with write procedures, so a read-only profile hides it.
GOOGLE_WRITE_SKILL = "google-tools:youtube"
MOBILE_CONNECTOR = "hermes-mobile-app-connector"
LOOPBACK = {"127.0.0.1", "::1", "localhost"}
PERSON_TURNS_GUARD = "person-turns"
TEAMWORK_PLUGIN = "teamwork"
SANDBOXED_SHELLS = {"job-shell", "repo-shell"}
EMPTY_TRASH = (
    "desk-tools-cli trash empty",
    "npx -y -p @craftsamo/desk-tools desk-tools-cli trash empty --older-than 30",
)


def _load(config: Path) -> dict:
    return yaml.safe_load(config.read_text()) or {}


def _providers(node, path=""):
    """Every ``provider:`` value in the document, with where it sits."""
    if isinstance(node, dict):
        for key, value in node.items():
            here = f"{path}.{key}" if path else str(key)
            if key == "provider" and isinstance(value, str):
                yield here, value
            else:
                yield from _providers(value, here)
    elif isinstance(node, list):
        for index, value in enumerate(node):
            yield from _providers(value, f"{path}[{index}]")


def _id(config: Path) -> str:
    return "default" if config.parent == HERMES else config.parent.name


def test_every_agent_has_an_example():
    names = {c.parent.name for c in CONFIGS if c.parent != HERMES}
    on_disk = {p.name for p in (HERMES / "agents").iterdir() if p.is_dir()}
    assert on_disk, "no agent under agents/"
    assert names == on_disk, f"agents without config.example.yaml: {sorted(on_disk - names)}"


@pytest.mark.parametrize("config", CONFIGS, ids=_id)
def test_example_names_no_retired_provider(config):
    found = [f"{where}: {name}" for where, name in _providers(_load(config)) if name in RETIRED_PROVIDERS]
    assert not found, "the runtime no longer knows these providers; say `anthropic`: " + "; ".join(found)


@pytest.mark.parametrize("config", CONFIGS, ids=_id)
def test_example_chain_has_no_duplicate_tier(config):
    data = _load(config)
    model = data.get("model") or {}
    tiers = [(model.get("provider"), model.get("default"))]
    tiers += [(t.get("provider"), t.get("model")) for t in data.get("fallback_providers") or []]
    seen: set[tuple] = set()
    duplicates = [t for t in tiers if t in seen or seen.add(t)]
    assert not duplicates, f"duplicate provider+model tiers are skipped at runtime: {duplicates}"


@pytest.mark.parametrize("config", CONFIGS, ids=_id)
def test_example_turns_off_unattended_plugin_updates(config):
    # The runtime applies plugin updates per served profile unless the key says no, and every
    # home shares one plugins tree, so one home on the default moves plugins under all of them.
    plugins = _load(config).get("plugins") or {}
    assert plugins.get("auto_apply") is False, "set plugins.auto_apply: false in every home"


@pytest.mark.parametrize("config", CONFIGS, ids=_id)
def test_every_home_enables_the_keystow_guard(config):
    enabled = (_load(config).get("plugins") or {}).get("enabled") or []
    assert enabled.count("keystow-interactive") == 1


@pytest.mark.parametrize("config", CONFIGS, ids=_id)
def test_read_only_google_tools_hides_the_mixed_youtube_skill(config):
    data = _load(config)
    entry = (((data.get("plugins") or {}).get("entries") or {}).get("google-tools") or {})
    if (entry.get("settings") or {}).get("read_only") is not True:
        pytest.skip("google-tools is not read-only here")
    disabled = (data.get("skills") or {}).get("disabled") or []
    assert GOOGLE_WRITE_SKILL in disabled, f"a read-only google-tools home must disable {GOOGLE_WRITE_SKILL}"


def _disabled_toolsets(config: Path) -> list:
    return (_load(config).get("agent") or {}).get("disabled_toolsets") or []


def _enabled_plugins(config: Path) -> list:
    return (_load(config).get("plugins") or {}).get("enabled") or []


@pytest.mark.parametrize("config", CONFIGS, ids=_id)
def test_every_home_turns_off_desktop_surface_toolsets(config):
    # Webapp and Hermes Mobile sessions run the cli toolset plus these surface toolsets, and only
    # disabled_toolsets removes them; catalog would install plugins and skills from chat, around
    # the pinned installers.
    missing = {"catalog", "project"} - set(_disabled_toolsets(config))
    assert not missing, f"add {sorted(missing)} to agent.disabled_toolsets"


@pytest.mark.parametrize("config", CONFIGS, ids=_id)
def test_mobile_connector_runs_without_device_tools(config):
    if MOBILE_CONNECTOR not in _enabled_plugins(config):
        pytest.skip("the Hermes Mobile connector is not enabled here")
    assert "mobile_device" in _disabled_toolsets(config), "add mobile_device to agent.disabled_toolsets"


def test_the_root_and_every_agent_enable_the_mobile_connector():
    # Push pairing is per home, so the root's enablement covers no agent.
    missing = [_id(c) for c in CONFIGS if MOBILE_CONNECTOR not in _enabled_plugins(c)]
    assert not missing, f"enable {MOBILE_CONNECTOR} in {missing}"


def test_the_root_keeps_what_acts_on_the_machine_to_the_persons_turns():
    # Every agent can write to the root agent, and it has a terminal and a browser.
    assert PERSON_TURNS_GUARD in _enabled_plugins(HERMES / "config.example.yaml")


def test_the_overlays_root_keeps_it_too():
    overlay = os.environ.get("HERMES_PRIVATE_ROOT")
    if not overlay:
        pytest.skip("needs a checkout of the overlay")
    assert PERSON_TURNS_GUARD in _enabled_plugins(Path(overlay) / "hermes" / "config.yaml")


def test_every_agent_is_told_how_to_work_with_the_others_and_the_root_is_not():
    configs = {HERMES: "config.example.yaml"}
    overlay = os.environ.get("HERMES_PRIVATE_ROOT")
    if overlay:
        configs[Path(overlay) / "hermes"] = "config.yaml"
    for hermes, name in configs.items():
        agents = sorted(hermes.glob(f"agents/*/{name}"))
        assert agents, hermes
        assert [c.parent.name for c in agents if TEAMWORK_PLUGIN not in _enabled_plugins(c)] == [], name
        # The root agent owns no work.
        assert TEAMWORK_PLUGIN not in _enabled_plugins(hermes / name), name


def test_no_agent_with_an_open_terminal_empties_the_trash_of_the_desk():
    # What the trash holds goes for good by a person's own command alone. approvals.deny holds where
    # approvals are skipped too; a sandboxed shell reaches no trash.
    configs = [HERMES / "config.example.yaml", *HERMES.glob("agents/*/config.example.yaml")]
    overlay = os.environ.get("HERMES_PRIVATE_ROOT")
    if overlay:
        private = Path(overlay) / "hermes"
        configs += [private / "config.yaml", *private.glob("agents/*/config.yaml")]
    open_terminals = [
        c for c in configs
        if "terminal" in _load(c)["toolsets"] and SANDBOXED_SHELLS.isdisjoint(_enabled_plugins(c))
    ]
    assert {HERMES / "config.example.yaml", HERMES / "agents" / "assistant" / "config.example.yaml"} <= set(open_terminals)
    for config in open_terminals:
        rules = _load(config)["approvals"].get("deny") or []
        passing = [command for command in EMPTY_TRASH if not any(fnmatch.fnmatchcase(command, rule) for rule in rules)]
        assert not passing, f"{config}: add a rule for {passing} to approvals.deny"


def _assert_names_a_router(config: Path) -> None:
    # On the runtime's `auto` the call that picks who answers in a room takes the main model.
    router = (_load(config).get("auxiliary") or {}).get("group_router") or {}
    assert router.get("provider") not in (None, "", "auto"), "name auxiliary.group_router.provider"
    assert router.get("model"), "name auxiliary.group_router.model"
    assert router.get("fallback_chain"), "give auxiliary.group_router a fallback_chain"


def test_the_root_names_the_group_router():
    _assert_names_a_router(HERMES / "config.example.yaml")


def test_the_overlays_root_names_it_too():
    overlay = os.environ.get("HERMES_PRIVATE_ROOT")
    if not overlay:
        pytest.skip("needs a checkout of the overlay")
    _assert_names_a_router(Path(overlay) / "hermes" / "config.yaml")


def _assert_a_request_in_a_room_gets_a_leader(config: Path) -> None:
    rooms = _load(config).get("hosted_rooms") or {}
    # The iOS app offers no routing, so a room made there has what the configuration gives a new one.
    assert rooms.get("routing") == "auto", "set hosted_rooms.routing: auto"
    assert (rooms.get("discussion") or {}).get("led") is True, "set hosted_rooms.discussion.led: true"


def test_the_root_gives_a_request_in_a_room_a_leader():
    _assert_a_request_in_a_room_gets_a_leader(HERMES / "config.example.yaml")


def test_the_overlays_root_gives_it_one_too():
    overlay = os.environ.get("HERMES_PRIVATE_ROOT")
    if not overlay:
        pytest.skip("needs a checkout of the overlay")
    _assert_a_request_in_a_room_gets_a_leader(Path(overlay) / "hermes" / "config.yaml")


def _assert_a_members_file_opens_in_a_room(config: Path) -> None:
    rooms = _load(config).get("hosted_rooms") or {}
    assert rooms.get("member_files") is True, "set hosted_rooms.member_files: true, or a film stays a path in the text"


def test_the_root_lets_a_members_file_open_in_a_room():
    _assert_a_members_file_opens_in_a_room(HERMES / "config.example.yaml")


def test_the_overlays_root_lets_it_open_too():
    overlay = os.environ.get("HERMES_PRIVATE_ROOT")
    if not overlay:
        pytest.skip("needs a checkout of the overlay")
    _assert_a_members_file_opens_in_a_room(Path(overlay) / "hermes" / "config.yaml")


def _unknown_settings(settings: dict, known: dict, path: str) -> list[str]:
    unknown = [f"{path}.{key}" for key in settings if key not in known]
    for key, value in settings.items():
        if isinstance(value, dict) and isinstance(known.get(key), dict):
            unknown += _unknown_settings(value, known[key], f"{path}.{key}")
    return unknown


def test_the_runtime_knows_every_setting_of_the_rooms():
    # A runtime without the local patches passes over their settings without a word.
    from hermes_cli.config_defaults import DEFAULT_CONFIG

    rooms = _load(HERMES / "config.example.yaml")["hosted_rooms"]
    unknown = _unknown_settings(rooms, DEFAULT_CONFIG["hosted_rooms"], "hosted_rooms")
    assert not unknown, f"merge the local patch that reads {unknown} into the runtime's `local` branch"


@pytest.mark.parametrize("config", [c for c in CONFIGS if c.parent != HERMES], ids=_id)
def test_every_agent_keeps_an_app_conversation_open_for_the_work_it_waits_for(config):
    # Hermes closes an app conversation this long after its last viewer left; the default 300 s would close one
    # while the work it waits for still runs.
    sessions = _load(config).get("sessions") or {}
    assert sessions.get("orphan_end_grace_s") == 7200, "keep sessions.orphan_end_grace_s: 7200 in every agent"


def test_webapp_listener_is_root_only_and_loopback():
    root = HERMES / "config.example.yaml"
    # The multiplex gateway reads only the root home's webapp block.
    stray = [_id(c) for c in CONFIGS if c != root and "webapp" in _load(c)]
    assert not stray, f"remove the webapp block from these agents: {stray}"
    webapp = _load(root).get("webapp") or {}
    assert webapp.get("enabled") is True, "set webapp.enabled: true in the root example"
    # A remote bind would serve owner access beyond Tailscale Serve, which forwards to this port.
    assert webapp.get("host") in LOOPBACK, f"bind webapp.host to loopback, not {webapp.get('host')!r}"
    assert webapp.get("port") == 9120, "keep webapp.port at 9120, where Tailscale Serve forwards"
    # The tailnet URL names this machine, so only the private config carries it.
    assert webapp.get("public_url") == "", "leave webapp.public_url empty in the tracked example"


@pytest.mark.parametrize("config", CONFIGS, ids=_id)
def test_no_home_configures_a_password_sign_in(config):
    # The Webapp signs in with Nous only, and the Basic provider comes back as soon as a username
    # meets a password.
    basic = (_load(config).get("dashboard") or {}).get("basic_auth") or {}
    set_keys = [k for k in ("username", "password", "password_hash") if basic.get(k)]
    assert not set_keys, f"empty dashboard.basic_auth {set_keys}"
