"""The runtime's native file-read modules, wherever the runtime keeps them.

The file tools moved between runtimes (``tools.file_tools`` and its siblings before,
``tools.builtin.files.*`` and ``terminal_backends.workspace_paths`` after). Tests that arm the
real ``read_file`` against a sandbox reach those modules only through this one: it tries the
current name first, then the older one, and returns the module objects the runtime itself uses,
so a ``patch.object`` on them patches what the handler calls.
"""

from __future__ import annotations

import importlib
from types import ModuleType
from typing import NamedTuple


class FileModules(NamedTuple):
    tool: ModuleType
    paths: ModuleType
    tracking: ModuleType
    operations: ModuleType


def _first_module(*names: str) -> ModuleType:
    """The first name the runtime has: a module's current home, then where an older runtime keeps
    it. Only the module itself (or a package above it) being absent moves on to the next name;
    an import failing inside a module that exists is a real break and propagates."""
    for name in names:
        try:
            return importlib.import_module(name)
        except ModuleNotFoundError as exc:
            if not (exc.name and (name == exc.name or name.startswith(exc.name + "."))):
                raise
    raise ImportError(f"none of {names} is importable")


def file_modules() -> FileModules:
    """The file tool, its path helpers, the read tracker and the file operations module."""
    return FileModules(
        tool=_first_module("tools.builtin.files.tool", "tools.file_tools"),
        paths=_first_module("terminal_backends.workspace_paths", "tools.file_tools_paths"),
        tracking=_first_module("tools.builtin.files.tracking", "tools.file_tools_read_tracking"),
        operations=_first_module("tools.builtin.files.operations", "tools.file_operations"),
    )
