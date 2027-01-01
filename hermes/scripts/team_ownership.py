"""team_ownership — check the agent team's tree against its ownership table.

``hermes/agents/ownership.yaml`` says which agent owns each capability and which
others use it (design: ``hermes/agents/README.md``). This pass reads that table,
then the private overlay's own table on top when the overlay is present, and
checks every agent configuration it finds in the team tree
(``source_tree.team_dir``) against the result: the tracked
``config.example.yaml`` of each ``<agent>/`` directory, and the overlay's
``config.yaml`` of the same layout. A tree with no agent directory passes.
Each of those configurations, and the root home's beside each ``hermes/`` root, must also hold
``skills.write_approval`` on, so a skill an agent writes waits for the person's answer, and
``skills.create_dir`` on the learned folder; it must enable the ``MANDATORY_GUARDS``, and with a pinned
third-party plugin (``plugin_pins``) the plugins its pin requires. An agent runs no bot of a messaging platform.

The Assistant-specific rules of the live ``hermes/profiles/`` tree (its workflow
registry, its kernel as the only auto-loaded pipeline, the hands and Marketer
mirrors) are not run here: the team has none of them.

Loaded by path from ``validate-profile-skills.py`` and the tests (``scripts/``
is not a package).
"""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path
from typing import Any, NamedTuple

try:  # Hermes' YAML 1.1 reader when run on the Hermes test interpreter (no PyYAML there)
    import hermes_yaml as yaml
except ImportError:  # `uv run --script` with the inline PyYAML dependency
    import yaml


def _load_sibling(name: str, filename: str):
    if name not in sys.modules:
        spec = importlib.util.spec_from_file_location(name, Path(__file__).resolve().parent / filename)
        module = importlib.util.module_from_spec(spec)
        sys.modules[name] = module
        spec.loader.exec_module(module)
    return sys.modules[name]


source_tree = _load_sibling("hermes_source_tree", "source_tree.py")
skill_files = _load_sibling("hermes_skill_files", "skill_files.py")

# The guards every home enables: skill-topology keeps an agent from writing over tracked skills, and
# keystow-interactive refuses a terminal call that may open keystow's writable interface.
MANDATORY_GUARDS = ("skill-topology", "keystow-interactive")
# Where every home puts the skills it writes, so that they stay apart from the tracked ones.
LEARNED_CREATE_DIR = "skills/learned"
# The platforms an agent could run a bot on. None does: the person's way in is the Hermes app.
BOT_PLATFORMS = ("telegram", "discord")
BOT_DECISION = "docs/decisions/mobile-access.md"
# The overlay's manifest of pinned third-party packages, at the root of its ``hermes/`` (as staging-root.sh reads it).
OVERLAY_PINS_FILE = "external-plugins.json"
# Owner of a capability that the overlay's table fills; also a user the overlay's rows stand in for.
OVERLAY = "overlay"
# A user entry that covers every agent.
ALL = "all"
# A capability key that starts with one of these names a thing other than a plugin or a native toolset.
NON_PLUGIN_KINDS = ("browser", "route", "job", "skill")
GUARD_SUFFIX = "-guard"
PUBLIC_TABLE_KEYS = ("agents", "capabilities", "support", "dropped")
OVERLAY_TABLE_KEYS = ("agents", "capabilities")
ROW_FIELDS = ("owner", "users")
# The plugins that read `plugins.entries.<id>.settings.owner` (plugins/_shared/owner.py): the profile that
# is their write owner, `assistant` where unset. Each is also a capability of the same name, or dropped by the
# team. A test holds this list equal to the plugins that load that module.
OWNER_SETTING_PLUGINS = (
    "evm-access",
    "solana-access",
    "hyperliquid-access",
    "note-access",
    "youtube-access",
    "stripe-access",
    "workspace-repos",
    "workspace-drafts",
    "workspace-registry",
    "session-history",
    "screen-listen",
)


class Sources(NamedTuple):
    """The ``hermes/`` roots a pass reads: the public one, and the overlay's when it is present."""

    hermes: Path
    overlay: Path | None


class Table(NamedTuple):
    """The ownership table with the overlay's rows merged in."""

    roster: set[str]
    rows: dict[str, dict[str, Any]]
    support: list[str]
    dropped: list[str]
    with_overlay: bool


def default_sources() -> Sources:
    return Sources(source_tree.hermes_root(), source_tree.overlay_hermes_root())


def plugin_of(key: str) -> str | None:
    """The plugin a capability key names: ``<plugin>`` or the ``<plugin>`` of ``<plugin>/<toolset>``.

    None for a browser identity, a job, a route or a shared skill. A bare native toolset such as
    ``image_gen`` returns its own name, which no plugin enables.
    """
    head, slash, _ = key.partition("/")
    return None if slash and head in NON_PLUGIN_KINDS else head


def _read_yaml(path: Path, what: str, errors: list[str]) -> dict[str, Any] | None:
    try:
        data = yaml.safe_load(path.read_text(encoding="utf-8"))
    except (OSError, yaml.YAMLError) as exc:
        errors.append(f"{what} cannot be read ({type(exc).__name__}): {path}")
        return None
    if not isinstance(data, dict):
        errors.append(f"{what} must be a mapping: {path}")
        return None
    return data


def _table_data(path: Path, keys: tuple[str, ...], what: str, errors: list[str]) -> dict[str, Any]:
    data = _read_yaml(path, what, errors) or {}
    for key in data:
        if key not in keys:
            errors.append(f"{what} has an unknown top-level key {key!r}: {path}")
    return data


def _mapping(value: Any) -> dict[str, Any]:
    return value if isinstance(value, dict) else {}


def _name_list(data: dict[str, Any], key: str, path: Path, errors: list[str]) -> list[str]:
    value = data.get(key, [])
    if not isinstance(value, list) or not all(isinstance(item, str) for item in value):
        errors.append(f"{key} must be a list of plugin names: {path}")
        return []
    return value


def _row_fields(key: str, row: Any, path: Path, errors: list[str]) -> dict[str, Any] | None:
    """A capability row as a copy, or None (reported) when it is no mapping of known fields."""
    if not isinstance(row, dict):
        errors.append(f"capability {key} must be a mapping: {path}")
        return None
    for field in row:
        if field not in ROW_FIELDS:
            errors.append(f"capability {key} has an unknown field {field!r}: {path}")
    if "users" in row and (
        not isinstance(row["users"], list) or not all(isinstance(user, str) for user in row["users"])
    ):
        errors.append(f"capability {key}: users must be a list of agents: {path}")
        return None
    return dict(row)


def _require_fields(rows: dict[str, dict[str, Any]], path: Path, errors: list[str]) -> None:
    """Every row of a table that stands alone names its owner (an agent, null) and its users."""
    for key, row in sorted(rows.items()):
        for field in ROW_FIELDS:
            if field not in row:
                errors.append(f"capability {key} has no {field}: {path}")


def _rows(data: dict[str, Any], path: Path, errors: list[str]) -> dict[str, dict[str, Any]]:
    capabilities = data.get("capabilities", {})
    if not isinstance(capabilities, dict):
        errors.append(f"capabilities must be a mapping: {path}")
        return {}
    rows = {}
    for key, row in capabilities.items():
        fields = _row_fields(str(key), row, path, errors)
        if fields is not None:
            rows[str(key)] = fields
    return rows


def _agents(data: dict[str, Any], path: Path, errors: list[str]) -> set[str]:
    agents = data.get("agents", {})
    if not isinstance(agents, dict):
        errors.append(f"agents must be a mapping: {path}")
        return set()
    return {str(name) for name in agents}


def _merge_overlay(
    rows: dict[str, dict[str, Any]], extra: dict[str, dict[str, Any]], path: Path, errors: list[str]
) -> None:
    """Apply the overlay's rows: an owner fills `overlay`, its users are added, a new key is its own."""
    for key, patch in extra.items():
        row = rows.get(key)
        if row is None:
            rows[key] = patch
            continue
        if "owner" in patch and patch["owner"] != row.get("owner"):
            if row.get("owner") == OVERLAY and isinstance(patch["owner"], str) and patch["owner"] != OVERLAY:
                row["owner"] = patch["owner"]
            elif row.get("owner") == OVERLAY:
                errors.append(f"capability {key}: the overlay must name an agent as owner, got {patch['owner']!r}: {path}")
            else:
                errors.append(f"capability {key}: the overlay cannot replace its owner {row.get('owner')!r}: {path}")
        known = row.get("users", [])
        row["users"] = [*known, *(user for user in patch.get("users", []) if user not in known)]


def build_table(sources: Sources, errors: list[str]) -> Table | None:
    """Read the public table and merge the overlay's on top; check the table by itself.

    None when the public table cannot be read. The overlay counts as present when its own table exists:
    an overlay checkout that holds none leaves the public `overlay` owners as they are.
    """
    path = source_tree.team_table(sources.hermes)
    if not path.is_file():
        errors.append(f"ownership table not found: {path}")
        return None
    public = _table_data(path, PUBLIC_TABLE_KEYS, "ownership table", errors)
    rows = _rows(public, path, errors)
    _require_fields(rows, path, errors)
    roster = _agents(public, path, errors)
    support = _name_list(public, "support", path, errors)
    dropped = _name_list(public, "dropped", path, errors)

    overlay_path = source_tree.team_table(sources.overlay) if sources.overlay is not None else None
    with_overlay = overlay_path is not None and overlay_path.is_file()
    if with_overlay:
        extra = _table_data(overlay_path, OVERLAY_TABLE_KEYS, "overlay ownership table", errors)
        for row in rows.values():
            row["users"] = [user for user in row.get("users", []) if user != OVERLAY]
        for name in sorted(_agents(extra, overlay_path, errors)):
            if name in roster:
                errors.append(f"agent {name} is in both ownership tables: {overlay_path}")
            roster.add(name)
        patches = _rows(extra, overlay_path, errors)
        _require_fields({key: row for key, row in patches.items() if key not in rows}, overlay_path, errors)
        _merge_overlay(rows, patches, overlay_path, errors)

    table = Table(roster, rows, support, dropped, with_overlay)
    _check_table(table, path, errors)
    return table


def _check_table(table: Table, path: Path, errors: list[str]) -> None:
    for key, row in sorted(table.rows.items()):
        owner = row.get("owner")
        if owner == OVERLAY:
            if table.with_overlay:
                errors.append(f"capability {key}: the overlay's table leaves its owner unfilled: {path}")
        elif owner is not None and not (isinstance(owner, str) and owner in table.roster):
            errors.append(f"capability {key}: owner {owner!r} is not an agent of the roster: {path}")
        for user in row.get("users", []):
            if user == ALL or user in table.roster or (user == OVERLAY and not table.with_overlay):
                continue
            errors.append(f"capability {key}: user {user!r} is not an agent of the roster: {path}")

    names = {plugin_of(key) or key for key in table.rows}
    for list_name, listed in (("support", table.support), ("dropped", table.dropped)):
        for name in sorted(set(listed) & names):
            errors.append(f"{name} is both a capability and in {list_name}: {path}")
    for name in sorted(set(table.support) & set(table.dropped)):
        errors.append(f"{name} is both in support and in dropped: {path}")


def plugin_ids(hermes: Path) -> dict[str, str]:
    """``{plugin name: id}`` for the plugins under ``<hermes>/plugins``.

    The id is what ``plugins.entries`` is keyed by: ``<group>/<name>``, or the bare name of a plugin that
    sits directly under ``plugins/``. A plugin is recognized by its ``plugin.yaml``; ``_shared`` holds code.
    """
    ids: dict[str, str] = {}
    root = hermes / "plugins"
    if not root.is_dir():
        return ids

    def add(directory: Path, plugin_id: str) -> None:
        manifest = _read_yaml(directory / "plugin.yaml", "plugin manifest", [])
        ids.setdefault(str((manifest or {}).get("name") or directory.name), plugin_id)

    for child in sorted(root.iterdir()):
        if not child.is_dir() or child.name.startswith("_"):
            continue
        if (child / "plugin.yaml").is_file():
            add(child, child.name)
            continue
        for grandchild in sorted(child.iterdir()):
            if grandchild.is_dir() and (grandchild / "plugin.yaml").is_file():
                add(grandchild, f"{child.name}/{grandchild.name}")
    return ids


def may_enable(table: Table, agent: str, plugin: str) -> bool:
    """Whether ``agent`` owns or uses a capability of ``plugin``.

    A plugin with ``<plugin>/<toolset>`` rows needs the agent in at least one of them; per-toolset checks
    follow where a plugin's settings expose its toolsets.
    """
    return any(
        plugin_of(key) == plugin and (agent == row.get("owner") or agent in row.get("users", []) or ALL in row.get("users", []))
        for key, row in table.rows.items()
    )


def _toolsets(config: dict[str, Any]) -> set[str]:
    """The top-level `toolsets` and every `platform_toolsets.<platform>` list of a configuration."""
    lists = [config.get("toolsets")]
    platforms = config.get("platform_toolsets")
    if isinstance(platforms, dict):
        lists.extend(platforms.values())
    return {name for listed in lists if isinstance(listed, list) for name in listed if isinstance(name, str)}


def enabled_names(config: dict[str, Any]) -> list[str]:
    """The plugin names a configuration's ``plugins.enabled`` lists, in order."""
    listed = _mapping(config.get("plugins")).get("enabled")
    return [name for name in listed if isinstance(name, str)] if isinstance(listed, list) else []


def _check_skill_approval(config: dict[str, Any], writer: str, path: Path, errors: list[str]) -> None:
    if _mapping(config.get("skills")).get("write_approval") is not True:
        errors.append(
            f"skills.write_approval must be true, or what {writer} writes as a skill is used"
            f" before the person has seen it: {path}"
        )


def _check_no_bot(agent: str, config: dict[str, Any], path: Path, errors: list[str]) -> None:
    """An agent runs no bot, and a platform without a list would get the runtime's own, which holds a terminal."""
    platforms, toolsets = _mapping(config.get("platforms")), _mapping(config.get("platform_toolsets"))
    for platform in BOT_PLATFORMS:
        if _mapping(platforms.get(platform)).get("enabled") is not False:
            errors.append(f"platforms.{platform}.enabled must be false ({agent}, {BOT_DECISION}): {path}")
        if toolsets.get(platform) != []:
            errors.append(f"platform_toolsets.{platform} must be an empty list ({agent}, {BOT_DECISION}): {path}")


def check_guards(config: dict[str, Any], pins: dict[str, dict[str, Any]], path: Path, errors: list[str]) -> None:
    """The guards one configuration enables, and where it puts the skills it writes."""
    plugins = _mapping(config.get("plugins"))
    enabled = enabled_names(config)
    disabled = plugins.get("disabled", [])
    for name in MANDATORY_GUARDS:
        if name not in enabled:
            errors.append(f"{name} plugin is not enabled: {path}")
        elif isinstance(disabled, list) and (name in disabled or f"guards/{name}" in disabled):
            errors.append(f"{name} plugin is disabled: {path}")
    # Placement of runtime-authored skills is skills.create_dir, not the
    # plugin: skill_manage consults it on every create shape (flat and
    # operations[]), where a tool_request rewrite only saw the flat one.
    create_dir = _mapping(config.get("skills")).get("create_dir")
    if create_dir != LEARNED_CREATE_DIR:
        errors.append(f"skills.create_dir must be {LEARNED_CREATE_DIR!r}, got {create_dir!r}: {path}")
    # A third-party plugin whose writes only a dotconfig guard holds is enabled with that guard.
    # A package that can refuse its own writes while a plugin is not loaded
    # (`requires_setting`) names its guard there too: enabled is not loaded.
    entries = _mapping(plugins.get("entries"))
    for plugin, pin in pins.items():
        if plugin not in enabled:
            continue
        for needed in pin.get("requires", ()):
            if needed not in enabled:
                errors.append(f"{plugin} is enabled without {needed}: {path}")
        setting = pin.get("requires_setting")
        if setting:
            listed = _mapping(_mapping(entries.get(plugin)).get("settings")).get(setting)
            for needed in pin.get("requires", ()):
                if not isinstance(listed, list) or needed not in listed:
                    errors.append(f"{plugin} does not name {needed} in {setting}: {path}")


def plugin_pins(sources: Sources) -> dict[str, dict[str, Any]]:
    """The pinned third-party plugins by name: the tracked pins over those of the overlay's manifest."""
    pins = skill_files.external_plugin_pins(sources.hermes)
    if sources.overlay is None:
        return pins
    try:
        local = skill_files.read_pins(sources.overlay / OVERLAY_PINS_FILE)
    except (OSError, ValueError):
        return pins  # the skills pass reports a manifest that cannot be read
    return {**local, **pins} if isinstance(local, dict) else pins


def _validate_root_configs(sources: Sources, pins: dict[str, dict[str, Any]], errors: list[str]) -> None:
    """The root home's configuration: the tracked example, and the overlay's real file."""
    for root, filename in ((sources.hermes, "config.example.yaml"), (sources.overlay, "config.yaml")):
        if root is None or not (root / filename).is_file():
            continue
        config = _read_yaml(root / filename, "root config", errors)
        if config is not None:
            _check_skill_approval(config, "the root profile", root / filename, errors)
            check_guards(config, pins, root / filename, errors)


def validate_agent_config(
    agent: str, path: Path, table: Table, ids: dict[str, str], pins: dict[str, dict[str, Any]], errors: list[str]
) -> None:
    """One agent's configuration against the table."""
    if agent not in table.roster:
        errors.append(f"agent directory {agent} is not in the ownership table's roster: {path}")
    config = _read_yaml(path, "agent config", errors)
    if config is None:
        return

    if _mapping(config.get("agent")).get("bot_mode_protocol") is False:
        errors.append(f"agent.bot_mode_protocol must stay on ({agent}): {path}")
    _check_skill_approval(config, agent, path, errors)
    _check_no_bot(agent, config, path, errors)
    check_guards(config, pins, path, errors)

    plugins = _mapping(config.get("plugins"))
    enabled = enabled_names(config)
    for name in enabled:
        if name in table.dropped:
            errors.append(f"{agent} enables {name}, which the team does not carry over: {path}")
        elif plugin_rows := [key for key in table.rows if plugin_of(key) == name]:
            if not may_enable(table, agent, name):
                errors.append(f"{agent} enables {name} but is neither an owner nor a user of {', '.join(plugin_rows)}: {path}")
        elif name in table.support:
            continue
        elif name.endswith(GUARD_SUFFIX):
            tool = name.removesuffix(GUARD_SUFFIX)
            if tool not in enabled:
                errors.append(f"{agent} enables {name} without {tool}: {path}")
        else:
            errors.append(f"{agent} enables {name}, which is no capability, support plugin or guard of the table: {path}")

    for toolset in sorted(_toolsets(config)):
        if toolset in table.rows and not may_enable(table, agent, toolset):
            errors.append(f"{agent} lists the toolset {toolset} but is neither its owner nor a user: {path}")

    entries = _mapping(plugins.get("entries"))
    for name in OWNER_SETTING_PLUGINS:
        row = table.rows.get(name)
        if name not in enabled or row is None or row.get("owner") in (None, OVERLAY):
            continue
        plugin_id = ids.get(name)
        if plugin_id is None:
            errors.append(f"{agent} enables {name}, which is not a plugin of this tree: {path}")
            continue
        actual = _mapping(_mapping(entries.get(plugin_id)).get("settings")).get("owner")
        if actual != row["owner"]:
            errors.append(
                f'plugins.entries."{plugin_id}".settings.owner must be {row["owner"]!r}'
                f" (the owner of {name}), got {actual!r} ({agent}): {path}"
            )


def agent_configs(sources: Sources) -> list[tuple[str, Path]]:
    """``(agent, config path)`` for each agent directory: the tracked example, then the overlay's real file."""
    found: list[tuple[str, Path]] = []
    for root, filename in ((sources.hermes, "config.example.yaml"), (sources.overlay, "config.yaml")):
        directory = source_tree.team_dir(root) if root is not None else None
        if directory is None or not directory.is_dir():
            continue
        for child in sorted(directory.iterdir()):
            if child.is_dir() and (child / filename).is_file():
                found.append((child.name, child / filename))
    return found


def provider_names(config: dict) -> set[str]:
    """Every string value of a key named ``provider`` anywhere in ``config``.

    A model provider plugin is named, never enabled: ``model``, ``fallback_providers``, each ``auxiliary``
    task and its fallbacks, ``delegation`` and the like carry its id in a ``provider`` key, and
    ``plugins.enabled`` does not list it.
    """
    found: set[str] = set()
    stack: list[object] = [config]
    while stack:
        node = stack.pop()
        if isinstance(node, dict):
            for key, value in node.items():
                if key == "provider" and isinstance(value, str):
                    found.add(value)
                else:
                    stack.append(value)
        elif isinstance(node, list):
            stack.extend(node)
    return found


def staged_plugins(sources: Sources, agents: list[str], names: list[str], errors: list[str]) -> list[str]:
    """The ``names`` that the seeded configuration of any of ``agents`` enables or names as a provider, in the order of ``names``.

    The seeded configuration is the one the staging installer gives an agent's home: the overlay's real
    ``config.yaml``, else the tree's ``config.example.yaml`` (``agent_configs`` lists the overlay's last,
    so it wins). An agent with neither gets a bare configuration, which selects none of them.
    """
    seeded = dict(agent_configs(sources))
    selected: set[str] = set()
    for agent in agents:
        config = _read_yaml(seeded[agent], "agent config", errors) if agent in seeded else None
        selected.update(enabled_names(config or {}))
        selected.update(provider_names(config or {}))
    return [name for name in names if name in selected]


def validate_team(errors: list[str], sources: Sources | None = None) -> tuple[int, int]:
    """The team pass: the table, then every agent configuration of the team tree and the root home's.

    Returns ``(agent configurations checked, capabilities)``; a tree with no agent directory checks none.
    """
    sources = sources or default_sources()
    table = build_table(sources, errors)
    if table is None:
        return 0, 0
    ids = plugin_ids(sources.hermes)
    pins = plugin_pins(sources)
    configs = agent_configs(sources)
    for agent, path in configs:
        validate_agent_config(agent, path, table, ids, pins, errors)
    _validate_root_configs(sources, pins, errors)
    return len(configs), len(table.rows)
