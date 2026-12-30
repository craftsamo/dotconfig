"""owner: which profile a plugin that has a single writer or single user serves.

Some plugins give their write actions, owner-only skills or whole tool to one profile, the Assistant
(Stripe changes, wallet signing, drafts, the workspace tools, ...). The profile is the plugin's
``plugins.entries.<plugin id>.settings.owner``, read at registration through ``ctx.get_config``:

- absent: ``default`` (the Assistant), so a setup that does not name an owner behaves as before;
- a valid profile id (the runtime's own rule, ``hermes_constants.PROFILE_ID_RE``): that profile;
- anything else (empty, not a string, not a profile id) or a read that fails: nobody. The plugin then
  registers no owner row at all, and a warning names the setting once.

A context without ``get_config`` (a test double, an older runtime) counts as absent. The setting is per
profile, like every plugin setting: each profile that enables the plugin must name the same owner.

Shared by the plugins that read it (each loads this file by path; it is not a plugin and has no
manifest). A plugin computes its policy from ``resolve`` (or ``rows``) on every ``register(ctx)`` call and
captures it, and never edits its module-level tables: one gateway process registers the same module for
every profile it serves.
"""

from __future__ import annotations

import logging
import re

DEFAULT = "assistant"
SETTING = "owner"
# hermes_constants.PROFILE_ID_RE, matched against the whole value (``$`` would also let a trailing newline by)
PROFILE_ID = re.compile(r"[a-z0-9][a-z0-9_-]{0,63}")

logger = logging.getLogger(__name__)
_warned: set[tuple[str, str]] = set()


def _refuse(ctx, why: str) -> None:
    """Fail closed: log the reason once per plugin and reason."""
    plugin = str(getattr(ctx, "plugin_id", "") or "this plugin")
    if (plugin, why) not in _warned:
        _warned.add((plugin, why))
        logger.warning("%s: settings.%s %s; the plugin has no owner, so nobody gets its owner actions",
                       plugin, SETTING, why)


def resolve(ctx, default: str = DEFAULT) -> str | None:
    """The profile that owns the plugin ``ctx`` belongs to, or None when it has no owner."""
    getter = getattr(ctx, "get_config", None)
    if getter is None:
        return default
    try:
        value = getter(SETTING, None)
    except Exception as exc:  # noqa: BLE001 - fail closed on any doubt
        _refuse(ctx, f"could not be read ({type(exc).__name__})")
        return None
    if value is None:
        return default
    if isinstance(value, str) and PROFILE_ID.fullmatch(value):
        return value
    _refuse(ctx, f"is {value!r}, not a profile id")
    return None


def is_owner(ctx, default: str = DEFAULT) -> bool:
    """Whether the profile ``ctx`` registers for is the plugin's owner."""
    owner = resolve(ctx, default)
    return owner is not None and ctx.profile_name == owner


def rows(ctx, table: dict, default: str = DEFAULT) -> dict:
    """A copy of a ``profile -> row`` table whose owner row, the one ``default`` holds, belongs to the
    configured owner instead (the owner's own row, if it had one, is replaced; with no owner the row is
    dropped). ``table`` itself is never changed."""
    result = {profile: row for profile, row in table.items() if profile != default}
    owner = resolve(ctx, default)
    if owner is not None and default in table:
        result[owner] = table[default]
    return result
