"""workspace_layout: where the Workspaces root is, which areas it holds and which of them are closed,
read from one place.

The layout is the file desk-tools works by, ``~/.config/desk-tools/layout.json``
(``$XDG_CONFIG_HOME/desk-tools/layout.json`` when that is set; ``DESK_TOOLS_LAYOUT_FILE`` names another
file). Its format is that package's (``docs/layout.md`` there), and this reader takes what the plugins and
the shell need of it. Without the file the public defaults apply, so a machine with no private overlay works
as before:

    {"version": 1, "root": "~/Workspaces",
     "drafts": {"folder": ".agent"}, "inbox": {"folder": ".inbox"}, "trash": {"folder": ".trash"},
     "areas": [{"name": "Projects"}, {"name": "Personal", "audience": "restricted"}]}

An area is a top-level folder of Groups. One whose ``audience`` is ``restricted`` is sensitive: its data must
not leave the machine unprotected. Nor may the records of projects and of people (``Layout.closed``). The inbox
is not among them, whatever its audience: a file that came in may be passed on.
``WORKSPACES_ROOT``, when set, overrides the root (the scanners' existing override).

A file that cannot be read or does not validate raises ``LayoutError``: what the root bounds (the files a
message may attach) must never fall back to a guess. So does a file that says what nothing here could keep:
another name for the folder of the drafts or the inbox, which the agents' texts and guards name, restricted
drafts at the root, which every agent works in, and a restricted project in an area that is not, since the
guards know whole areas alone. Stdlib only and Python
3.9-compatible, because the ``ws-*`` launchers run on the system interpreter. Shared by the workspace plugins
and launchers (each loads this file by path; it is not a plugin and has no manifest). Run as a script, it
prints the resolved layout (``ws-layout``). Contract: docs/workspace-layout.md.
"""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import sys
from typing import NamedTuple, Optional, Tuple
import unicodedata

VERSION = 1
AUDIENCES = ("public", "shared", "private", "restricted")
CLOSED = "restricted"               # the audience of what only the person and the callers they name may see
KEYS = ("$schema", "version", "root", "drafts", "inbox", "trash", "records", "people", "clones", "clone_links",
        "guide", "form", "areas")
AREA_KEYS = ("name", "audience", "form", "projects")
PROJECT_KEYS = ("name", "audience", "form", "folder")
JOB_DIR = ".agent"                  # holds a folder for each job, at the root and in every Group
INBOX_DIR = ".inbox"
DEFAULT = {
    "version": VERSION,
    "root": "~/Workspaces",
    "drafts": {"folder": JOB_DIR},
    "inbox": {"folder": INBOX_DIR},
    "trash": {"folder": ".trash"},
    "areas": [{"name": "Projects"}, {"name": "Personal", "audience": CLOSED}],
}


class LayoutError(ValueError):
    """The layout file is unreadable or invalid."""


# NamedTuple, not dataclass: a dataclass looks its module up in sys.modules, which a module loaded
# by path (as every sibling loads this one) need not be in.
class Area(NamedTuple):
    name: str
    sensitive: bool


class Layout(NamedTuple):
    root: Path
    areas: Tuple[Area, ...]
    source: Optional[Path]          # the file read, or None for the defaults
    records: Optional[str] = None   # the folder at the root that holds the records of projects
    people: Optional[str] = None    # that of the records of people

    @property
    def names(self) -> Tuple[str, ...]:
        return tuple(a.name for a in self.areas)

    @property
    def projects(self) -> Area:
        """The area for work: the first that is not sensitive, else the first."""
        return next((a for a in self.areas if not a.sensitive), self.areas[0])

    def area(self, name: str) -> Optional[Area]:
        return next((a for a in self.areas if a.name == name), None)

    @property
    def closed(self) -> Tuple[str, ...]:
        """The folders at the root whose contents must not leave the machine unprotected: the sensitive areas, and the
        records of projects and of people, whose trash holds what they said before."""
        return (*(a.name for a in self.areas if a.sensitive), *filter(None, (self.records, self.people)))

    def in_job_folder(self, path) -> bool:
        """Whether a resolved path lies below a job folder, where an agent keeps its drafts:
        ``<root>/.agent/<job>/``, or ``<root>/<area>/<Group>/.agent/<job>/`` in an area that is not
        sensitive. Compared without case, as macOS's file system does."""
        parts = [part.casefold() for part in Path(path).parts]
        root = self.root.resolve()
        # Each base with the number of folders between it and the job directory: in an area, the Group.
        bases = ((root, 0), *((root / area.name, 1) for area in self.areas if not area.sensitive))
        for base, depth in bases:
            above = [part.casefold() for part in base.parts]
            rest = parts[len(above):]
            if parts[:len(above)] == above and len(rest) > depth + 2 and rest[depth] == JOB_DIR:
                return True
        return False

    def as_dict(self) -> dict:
        return {"root": str(self.root), "areas": [dict(a._asdict()) for a in self.areas],
                "records": self.records, "people": self.people,
                "source": str(self.source) if self.source else None}


def config_path() -> Path:
    named = os.environ.get("DESK_TOOLS_LAYOUT_FILE")
    if named:
        return Path(named).expanduser()
    base = os.environ.get("XDG_CONFIG_HOME") or str(Path.home() / ".config")
    return Path(base).expanduser() / "desk-tools" / "layout.json"


def _fail(source, message):
    raise LayoutError(f"{source}: {message}")


def _object(value, allowed, source, where) -> dict:
    if not isinstance(value, dict):
        _fail(source, f"{where} must be an object")
    unknown = sorted(set(value) - set(allowed))
    if unknown:
        _fail(source, f"{where}: unknown key(s) {', '.join(unknown)} (allowed: {', '.join(allowed)})")
    return value


def _name(value, source, where) -> str:
    if (not isinstance(value, str) or not value or value in (".", "..") or "/" in value or "\\" in value
            or value != value.strip()):
        _fail(source, f"{where} must be a plain folder name: {value!r}")
    return value


def _as_on_disk(name) -> str:
    """A folder's name as macOS's file system compares it: without case, and however an accent is written."""
    return unicodedata.normalize("NFC", name).casefold()


def _restricted(entry, inherited, source, where) -> bool:
    """Whether only the person and the callers they name may see an entry: by its own audience, else as
    ``inherited``. One that is there and says nothing valid is refused, ``null`` too, never taken for none."""
    if "audience" not in entry:
        return inherited
    audience = entry["audience"]
    if audience not in AUDIENCES:
        _fail(source, f"{where}.audience must be one of {', '.join(AUDIENCES)}: {audience!r}")
    return audience == CLOSED


def _folder(data, key, source, allowed=("folder",)) -> Optional[str]:
    """The name of the folder a key of the layout gives, or None when the layout has no such key."""
    if key not in data:
        return None
    return _name(_object(data[key], allowed, source, key).get("folder"), source, f"{key}.folder")


def _area(item, source, where) -> Area:
    entry = _object(item, AREA_KEYS, source, where)
    name = _name(entry.get("name"), source, f"{where}.name")
    if name.startswith("."):
        _fail(source, f"{where}.name must not start with '.': {name!r}")
    sensitive = _restricted(entry, False, source, where)
    projects = entry.get("projects", [])
    if not isinstance(projects, list):
        _fail(source, f"{where}.projects must be a list")
    for i, project in enumerate(projects):
        of = f"{where}.projects[{i}]"
        marked = _object(project, PROJECT_KEYS, source, of)
        if _restricted(marked, sensitive, source, of) and not sensitive:
            _fail(source, f"{of}: {marked.get('name')!r} is {CLOSED} in an area that is not, and the guards here "
                          f"know whole areas alone: give the area that audience, or keep the project in one that has it")
    return Area(name, sensitive)


def _parse(data, source) -> Layout:
    _object(data, KEYS, source, "the layout")
    version = data.get("version")
    if isinstance(version, bool) or version != VERSION:     # True counts as 1 here
        _fail(source, f"version must be {VERSION}: {version!r}")
    root = data.get("root")
    if not isinstance(root, str) or not root.strip():
        _fail(source, "root must be a non-empty path")
    root_path = Path(os.path.normpath(Path(root).expanduser()))
    if not root_path.is_absolute():
        _fail(source, f"root must be absolute or start with ~: {root!r}")
    for key, folder in (("drafts", JOB_DIR), ("inbox", INBOX_DIR)):
        if (given := _folder(data, key, source, ("folder", "audience"))) != folder:
            _fail(source, f"{key}.folder must be {folder}, the name that the agents' texts and guards use: {given!r}")
        if _restricted(data[key], False, source, key) and key == "drafts":
            _fail(source, f"the drafts at the root are {CLOSED}, but every agent works there and the guards open them")
    trash, records, people = (_folder(data, key, source) for key in ("trash", "records", "people"))
    if trash is None:
        _fail(source, "trash.folder must be given")
    raw_areas = data.get("areas")
    if not isinstance(raw_areas, list) or not raw_areas:
        _fail(source, "areas must be a non-empty list")
    areas = tuple(_area(item, source, f"areas[{i}]") for i, item in enumerate(raw_areas))
    seen = set()
    for name in filter(None, (JOB_DIR, INBOX_DIR, trash, records, people, *(area.name for area in areas))):
        if _as_on_disk(name) in seen:       # an open area would open what is closed under the same name
            _fail(source, f"two things at the root are called {name!r}")
        seen.add(_as_on_disk(name))
    return Layout(root_path, areas, source, records, people)


def _once(pairs) -> dict:
    """An object of the file, refused when it gives a key twice: a parser keeps the last alone, and the marks
    in the first of two lists would be lost without a word."""
    made = dict(pairs)
    if len(made) != len(pairs):
        raise ValueError("an object gives a key twice")
    return made


def load() -> Layout:
    """The layout in force now: the file if there is one, else the defaults; WORKSPACES_ROOT wins
    over either root. Read on every call, so a changed file applies without a restart."""
    path = config_path()
    # lexists, not exists: a link to a file that is gone is a layout that cannot be read, never
    # an absent one (the defaults could widen a root the file had narrowed).
    if os.path.lexists(path):
        try:
            data = json.loads(path.read_text(encoding="utf-8-sig"), object_pairs_hook=_once)
        except (OSError, ValueError) as exc:
            raise LayoutError(f"{path}: cannot read the layout ({exc})") from None
        layout = _parse(data, path)
    else:
        layout = _parse(DEFAULT, None)
    override = os.environ.get("WORKSPACES_ROOT")
    if override:
        # A relative override is taken from the working directory, as the scanners always did.
        layout = layout._replace(root=Path(os.path.abspath(Path(override).expanduser())))
    return layout


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="ws-layout", description="Print the Workspaces layout in force.")
    show = parser.add_mutually_exclusive_group()
    show.add_argument("--root", action="store_true", help="the root only")
    show.add_argument("--areas", action="store_true", help="the area names, one a line")
    show.add_argument("--projects", action="store_true", help="the area project Groups live in")
    show.add_argument("--path", action="store_true", help="the layout file read (or that would be)")
    show.add_argument("--lines", action="store_true",
                      help="for shells, one call: the root, the projects area, then every area, one a line")
    args = parser.parse_args(argv)
    if args.path:
        print(config_path())
        return 0
    try:
        layout = load()
    except LayoutError as exc:
        print(f"ws-layout: {exc}", file=sys.stderr)
        return 1
    if args.root:
        print(layout.root)
    elif args.areas:
        print("\n".join(layout.names))
    elif args.projects:
        print(layout.projects.name)
    elif args.lines:
        print("\n".join([str(layout.root), layout.projects.name, *layout.names]))
    else:
        print(json.dumps(layout.as_dict(), ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
