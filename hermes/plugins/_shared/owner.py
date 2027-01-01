"""owner: which profile a plugin that has a single writer or single user serves.

Some plugins give their write actions, owner-only skills or whole tool to one profile, the plugin's owner
(Stripe changes, wallet signing, drafts, the workspace tools, ...). It is the plugin's
``plugins.entries.<plugin id>.settings.owner``, read at registration through ``ctx.get_config``:

- a valid profile id (the runtime's own rule, ``hermes_constants.PROFILE_ID_RE``): that profile;
- absent, anything else (empty, not a string, not a profile id) or a read that fails: nobody. The plugin then
  registers no owner row at all, and a warning names the setting and the profile once.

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

SETTING = "owner"
# hermes_constants.PROFILE_ID_RE, matched against the whole value (``$`` would also let a trailing newline by)
PROFILE_ID = re.compile(r"[a-z0-9][a-z0-9_-]{0,63}")

logger = logging.getLogger(__name__)
_warned: set[tuple[str, str, str]] = set()


def _refuse(ctx, why: str) -> None:
    """Fail closed: log the reason once per plugin, profile and reason."""
    plugin = str(getattr(ctx, "plugin_id", "") or "this plugin")
    profile = str(getattr(ctx, "profile_name", "") or "a profile without a name")
    if (plugin, profile, why) not in _warned:
        _warned.add((plugin, profile, why))
        logger.warning("%s in %s: settings.%s %s; the plugin has no owner, so nobody gets its owner actions",
                       plugin, profile, SETTING, why)


def resolve(ctx) -> str | None:
    """The profile that owns the plugin ``ctx`` belongs to, or None when it has no owner."""
    getter = getattr(ctx, "get_config", None)
    try:
        value = None if getter is None else getter(SETTING, None)
    except Exception as exc:  # noqa: BLE001 - fail closed on any doubt
        _refuse(ctx, f"could not be read ({type(exc).__name__})")
        return None
    if isinstance(value, str) and PROFILE_ID.fullmatch(value):
        return value
    _refuse(ctx, "is not set" if value is None else f"is {value!r}, not a profile id")
    return None


def is_owner(ctx) -> bool:
    """Whether the profile ``ctx`` registers for is the plugin's owner."""
    owner = resolve(ctx)
    return owner is not None and ctx.profile_name == owner


def rows(ctx, readers: dict, row) -> dict:
    """A copy of the ``profile -> row`` table ``readers`` with ``row`` for the plugin's owner (a row the owner
    had there is replaced; with no owner it is the copy alone). ``readers`` itself is never changed."""
    owner = resolve(ctx)
    return dict(readers) if owner is None else {**readers, owner: row}
