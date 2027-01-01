"""place: where a new run may start, which is one of the agent's copies of a repository and nowhere else.

A copy lies at ``<root>/<owner>/<name>/<folder>``, where ``repository_open`` (``terminal/repo-shell``) puts it. The root
is the package's own ``settings.worktree_root`` in the running profile's ``config.yaml``, the one its kept answers name.
So a checkout, a folder inside a copy and a folder that a link in a copy leads to are no place for a run.
"""

from __future__ import annotations

from collections.abc import Mapping
import os
from pathlib import Path

PACKAGE = "opencode-tools"
# The tools that start a run, or go on with one that ``session`` names.
STARTS = ("opencode_run_start", "opencode_run_start_write")
ROOT_SETTING = "worktree_root"
# The owner, the repository and the copy's folder.
COPY_DEPTH = 3


def _root() -> Path | None:
    """The folder of the copies as a real path, or None where no absolute one is set. A configuration that cannot be
    read raises."""
    import hermes_yaml as yaml
    from hermes_constants import get_hermes_home

    config = yaml.safe_load((Path(get_hermes_home()) / "config.yaml").read_text(encoding="utf-8")) or {}
    entry = ((config.get("plugins") or {}).get("entries") or {}).get(PACKAGE) or {}
    value = (entry.get("settings") or {}).get(ROOT_SETTING)
    if not isinstance(value, str) or not value:
        return None
    root = Path(value).expanduser()
    return root.resolve() if root.is_absolute() else None


def _is_copy(directory, root: Path) -> bool:
    """Whether ``directory`` is a copy's folder, read as the package reads it: an absolute path whose ``..`` are taken
    out as written, before any link is followed."""
    if not isinstance(directory, str) or not os.path.isabs(directory):
        return False
    real = Path(os.path.normpath(directory)).resolve()
    return real.is_dir() and real.is_relative_to(root) and len(real.relative_to(root).parts) == COPY_DEPTH


def refusal(tool: str, args: Mapping) -> str | None:
    """Why a new run is not started where the call names it, or None where that is one of the agent's copies."""
    root = _root()
    if root is None:
        return (f"{tool}: not done. No folder of copies is set here (`plugins.entries.{PACKAGE}.settings."
                f"{ROOT_SETTING}`), so no new run starts. Nothing was started.")
    if _is_copy(args.get("directory"), root):
        return None
    return (f"{tool}: not done. A new run starts in one of your copies of a repository alone. Open one with "
            "`repository_open` and give the `path` it returns as `directory`. Nothing was started.")
