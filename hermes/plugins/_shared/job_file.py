"""job_file: a new file in a job folder, saved by a tool for an agent whose shell runs beside it.

Such an agent writes in job folders alone (``workspace_layout.in_job_folder``), and what a tool brings or makes for it
goes to the same places. Nothing that is there is written over. Shared by the tools that save a file at a path the model
gives: each loads this file by path, as it does the other modules here.
"""

from __future__ import annotations

import fcntl
import importlib.util
import os
from pathlib import Path
import sys


def _load(name, path):
    if name not in sys.modules:
        spec = importlib.util.spec_from_file_location(name, path)
        module = importlib.util.module_from_spec(spec)
        sys.modules[name] = module
        spec.loader.exec_module(module)
    return sys.modules[name]


workspace_layout = _load("hermes_workspace_layout", Path(__file__).resolve().parent / "workspace_layout.py")


class Refused(Exception):
    """Why nothing was saved, as the sentence the model is told."""


def holder(resolved: Path) -> Path:
    """The folder that holds the outermost job directory of a resolved path in a job folder: the root or a Group, and
    neither is made by what writes there."""
    return [parent for parent in resolved.parents if parent.name.casefold() == workspace_layout.JOB_DIR][-1].parent


def target(path) -> Path:
    """Where a new file at ``path`` lies once its links are followed. Refused where that is no job folder."""
    expanded = os.path.expanduser(path) if isinstance(path, str) else ""
    if not os.path.isabs(expanded):
        raise Refused("path must be the absolute path of the new file.")
    layout = workspace_layout.load()
    resolved = Path(expanded).resolve()
    if not layout.in_job_folder(resolved):
        raise Refused(f"files are saved only in a job folder, {layout.root}/{workspace_layout.JOB_DIR}/"
                      f"<YYYYMMDD>-<job>/, and {path} is outside one.")
    holds = holder(resolved)
    if not holds.is_dir():
        raise Refused(f"there is no folder {holds}: check the name.")
    return resolved


def _real_path(folder: int) -> Path:
    """Where an opened folder lies."""
    return Path(os.fsdecode(fcntl.fcntl(folder, fcntl.F_GETPATH, bytes(1024)).rstrip(b"\0")))


def _taken(file: Path) -> Refused:
    return Refused(f"{file} exists already and is not overwritten: give another name.")


def is_free(file: Path) -> None:
    """Refused where a file is there already, for a tool that takes long to make what it saves."""
    if os.path.lexists(file):
        raise _taken(file)


def save(file: Path, body: bytes) -> None:
    """Writes the new file into the folder it opened: the agent's shell runs beside this and can put a link in the place
    of a folder that was judged a moment ago."""
    file.parent.mkdir(parents=True, exist_ok=True)
    folder = os.open(file.parent, os.O_RDONLY | os.O_DIRECTORY)
    try:
        if not workspace_layout.load().in_job_folder(_real_path(folder) / file.name):
            raise Refused(f"{file.parent} leads out of the job folder.")
        try:
            opened = os.open(file.name, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o644, dir_fd=folder)
        except FileExistsError:
            raise _taken(file) from None
        try:
            with open(opened, "wb") as stream:
                stream.write(body)
        except BaseException:
            os.unlink(file.name, dir_fd=folder)
            raise
    finally:
        os.close(folder)
