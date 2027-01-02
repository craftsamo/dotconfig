"""sandboxed_terminal: whether the shell of this turn is one that macOS itself holds.

A guard that reads the words of a command is needed only where nothing else holds the command; a shell named here is
held by macOS. Shared by the guards that read commands: each loads this file by path; it is not a plugin and has no
manifest.
"""

from __future__ import annotations

NAMES = ("job_shell", "repo_shell")  # each a ``terminal.backend``, of the plugin of that name


def in_use() -> bool:
    """Whether this turn's terminal is a sandbox that reaches neither the agents' skills nor the keychain; False
    where that cannot be told."""
    try:
        from terminal_backends.terminal_scope import terminal_env
        return terminal_env("TERMINAL_ENV", "").strip().lower() in NAMES
    except Exception:  # noqa: BLE001 - an unknown terminal is read as an open one.
        return False
