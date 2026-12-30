"""The sandbox profile of job-shell. Its language and the parts it shares with other shells:
``_shared/sandbox_rules.py``.

Everything is denied first, and what a command needs is named.
"""

from __future__ import annotations

import importlib.util
from pathlib import Path
import sys
from typing import NamedTuple


def _load(name: str, path: Path):
    if name not in sys.modules:
        spec = importlib.util.spec_from_file_location(name, path)
        module = importlib.util.module_from_spec(spec)
        sys.modules[name] = module
        spec.loader.exec_module(module)
    return sys.modules[name]


rules = _load("hermes_sandbox_rules", Path(__file__).resolve().parents[1] / "_shared" / "sandbox_rules.py")
BASH_FOLDER = rules.BASH_FOLDER

# What stays closed inside a folder that may be read. It is told by its name, so it keeps it: none is moved or removed.
SECRET_FILES = (r"/\.env(\.[^/]*)?$", r"/\.git(/|$)", r"\.(pem|key|p12|keystore)$")


class Places(NamedTuple):
    """Where a command may read and write, as resolved paths."""

    root: Path                  # the workspace, whose own folder may be listed
    job_dir: str                # the folder that holds a folder for each job, at the root and in every Group
    areas: tuple[Path, ...]     # its areas that are not sensitive: read whole, written only in job folders
    reads: tuple[Path, ...]     # further folders to read whole
    scratch: Path               # the folder for what is only passing, read and written
    cache: Path                 # the system's cache for these commands alone, read and written
    mark: str                   # the name that tells this shell's processes (``_shared/own_processes.py``)

    @property
    def trees(self) -> tuple[Path, ...]:
        """The folders that are read whole, but for what is secret by its name."""
        return (*self.areas, self.root / self.job_dir, *self.reads, self.scratch, self.cache)


def _job_patterns(places: Places) -> tuple[str, str]:
    return rules.job_folders(places.root, places.job_dir, places.areas)


def profile(places: Places) -> str:
    """The profile for commands that work at ``places``."""
    written, made = _job_patterns(places)
    secrets = [rules.pattern(pattern) for pattern in SECRET_FILES]
    return "\n".join((
        *rules.opening(),
        rules.rule("file-read*", [*rules.subpaths((*rules.SYSTEM, *rules.HOMEBREW)), *rules.literals(rules.DEVICES),
                                  *rules.subpaths((rules.DESCRIPTORS,))]),
        rules.rule("file-read*", [*rules.subpaths(places.trees),
                                  *rules.literals(("/", places.root))]),  # no program starts without "/"
        rules.rule("file-read-data", secrets, verb="deny"),
        rules.rule("file-write*", [rules.pattern(written), *rules.subpaths((places.scratch, places.cache))]),
        f"(allow file-write-create (require-all (vnode-type DIRECTORY) {rules.pattern(made)}))",
        rules.rule("file-write-unlink", secrets, verb="deny"),
        rules.rule("file-write-data", [*rules.literals((*rules.DEVICES, BASH_FOLDER)),
                                       *rules.subpaths((rules.DESCRIPTORS,))]),
        rules.here_documents(),
        rules.rule("file-ioctl", rules.literals(("/dev/tty", "/dev/dtracehelper"))),
        *rules.services((places.mark,)),
        rules.kept((places.scratch, places.cache)),
    )) + "\n"
