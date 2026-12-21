"""team_state — the agent team's state map, and the dry run that reads the old homes against it.

``hermes/agents/state-map.yaml`` says what becomes of each store of an old profile home when the switch
moves the homes away and makes fresh ones (design: ``hermes/agents/README.md`` "State map outline",
``hermes/agents/build.md`` "The switch"). The private overlay's own ``state-map.yaml`` is read on top of
it: it fills the rows that name ``overlay`` and adds rows of its own, and replaces nothing.

This module loads and checks the map, inventories the old homes against it, keeps the review file the
person fills in (who owns each memory entry and learned skill), and builds the report. It writes nothing
itself except through ``write_outputs``, which writes the review file and the report into the working
directory. The old homes are only read: a ``keep`` store and an unmapped entry are measured with ``stat``
alone and never opened; only the stores that are carried or seeded are read, for their checksum, and the
records of work in flight and the wallet's send ledger, for the fields the report names.

Loaded by path from ``team-state-migrate.py`` and the tests (``scripts/`` is not a package).
"""

from __future__ import annotations

import hashlib
import importlib.util
import json
import os
import re
import stat
import sys
from collections import Counter
from datetime import datetime, timezone
from fnmatch import fnmatchcase
from pathlib import Path
from typing import Any, Iterator, NamedTuple


def _load_sibling(name: str, filename: str):
    """Load a sibling script by path without writing its bytecode: a dry run writes only into its working directory."""
    if name not in sys.modules:
        spec = importlib.util.spec_from_file_location(name, Path(__file__).resolve().parent / filename)
        module = importlib.util.module_from_spec(spec)
        sys.modules[name] = module
        earlier, sys.dont_write_bytecode = sys.dont_write_bytecode, True
        try:
            spec.loader.exec_module(module)
        finally:
            sys.dont_write_bytecode = earlier
    return sys.modules[name]


team = _load_sibling("hermes_team_ownership", "team_ownership.py")
meta = _load_sibling("hermes_team_profile_meta", "team-profile-meta.py")
source_tree = team.source_tree
yaml = team.yaml

OVERLAY = team.OVERLAY
ALL = team.ALL
# A review owner that leaves the item behind in the old home.
DROP = "drop"

SPLIT, SEED, COPY, CARRY, KEEP = "split", "seed", "copy", "carry", "keep"
RULES = (SPLIT, SEED, COPY, CARRY, KEEP)
PUBLIC_KEYS = ("divided", "stores", "remake")
OVERLAY_KEYS = ("stores", "remake")
STORE_FIELDS = ("paths", "rule", "from", "to", "reason")
REMAKE_FIELDS = ("what", "by")
# The fields each rule takes besides `paths` and `rule`.
RULE_FIELDS = {SPLIT: (), SEED: ("from",), COPY: ("from", "to"), CARRY: (), KEEP: ("reason",)}

# What the dry run says of a store in one home.
CARRIED, SEEDED, NOT_MOVED, NEEDS_REVIEW = "carried", "seeded", "not-moved", "needs-review"

# The stores the review file is made from; the map must split both.
MEMORY_FILE = "memories/MEMORY.md"
LEARNED_DIR = "skills/learned"
SKILL_FILE = "SKILL.md"
# The wallet's send ledger (``plugins/web3/_shared/ledger.py`` SENDS), read for sends that ended `unknown`.
LEDGER_FILE = "web3-wallet/ledger.jsonl"
LEDGER_UNKNOWN = "unknown"

# Memory entries as the runtime reads them (``tools/memory_tool_store.py``: ENTRY_DELIMITER, utf-8-sig
# decoding, stripped non-empty entries, exact duplicates kept once).
MEMORY_DELIMITER = "\n§\n"
ID_LENGTH = 16
DIGEST_BLOCK_BYTES = 1 << 20
# How the map treats a directory under a reviewed store (``_review_state``).
REVIEW_SPLIT, REVIEW_PARTIAL, REVIEW_OTHER = "split", "partial", "other"
MEMORY_PREVIEW_CHARS = 80
SKILL_PREVIEW_CHARS = 120

# The statuses at which a specialist conversation's record is settled (``plugins/orchestration/
# specialist-call/__init__.py``): everything else is its BUSY set (accepted, running, unknown).
SPECIALIST_TERMINAL = frozenset({"completed", "failed", "cancelled", "interrupted", "reconciled", "closed", "input_required"})
# The statuses at which a resident session's record is settled (``profiles/assistant/scripts/
# resident-session.sh``): `starting` and `unknown` (a turn whose outcome is not known) are not.
RESIDENT_TERMINAL = frozenset({"idle", "interrupted", "timeout", "error", "closed"})
# (kind, directory of the records in a home, statuses at which a record is settled)
IN_FLIGHT_STORES = (
    ("specialist", "specialist-sessions", SPECIALIST_TERMINAL),
    ("resident", "resident-sessions", RESIDENT_TERMINAL),
)
RECORD_SUFFIX = ".json"
UNREADABLE = "unreadable"
NO_STATUS = "missing"

REVIEW_FILE = "review.yaml"
REPORT_FILE = "report.json"
# (kind of review item, the path of a home it is made from)
REVIEW_SOURCES = (("memories", MEMORY_FILE), ("skills", LEARNED_DIR))
REVIEW_KINDS = tuple(kind for kind, _path in REVIEW_SOURCES)
REVIEW_HEADER = """\
# Review file of the switch's state migration (scripts/team-state-migrate.py).
#
# Fill in `owner` for every entry that has none: the agent that now owns its domain, or `drop` to leave
# it behind in the old home. An entry that already has an owner is kept as it is on every run. A run adds
# new entries, and removes entries that are no longer in the old homes.
"""
# Characters a YAML reader refuses or folds inside a quoted scalar; JSON would write them raw.
_YAML_ESCAPED = re.compile("[\x7f-\x9f  ﻿￾￿]")
_DESCEND = object()


class Store(NamedTuple):
    """One row of the map: its paths, rule, and the agents it reads from and writes to."""

    name: str
    paths: tuple[str, ...]
    rule: str
    source: str | None
    to: str | None
    reason: str | None


class Remake(NamedTuple):
    """State made again rather than moved, and who makes it."""

    what: str
    by: str


class StateMap(NamedTuple):
    """The public map with the overlay's rows merged in, checked against the roster."""

    divided: tuple[str, ...]
    stores: tuple[Store, ...]
    remake: tuple[Remake, ...]
    roster: frozenset[str]
    with_overlay: bool


class Result(NamedTuple):
    """What a dry run found: its errors, and when there are none, the report and the review file's text."""

    errors: list[str]
    report: dict[str, Any] | None
    review: str | None


# --- the map -----------------------------------------------------------------------------------------


def _as_rows(data: dict[str, Any], key: str, path: Path, errors: list[str]) -> dict[str, dict[str, Any]]:
    """The ``stores`` mapping of one map file as copies of its rows; each problem is one line in ``errors``."""
    stores = data.get(key, {})
    if not isinstance(stores, dict):
        errors.append(f"{key} must be a mapping: {path}")
        return {}
    rows = {}
    for name, row in stores.items():
        if not isinstance(row, dict):
            errors.append(f"store {name} must be a mapping: {path}")
            continue
        for field in row:
            if field not in STORE_FIELDS:
                errors.append(f"store {name} has an unknown field {field!r}: {path}")
        rows[str(name)] = dict(row)
    return rows


def _remake_rows(data: dict[str, Any], path: Path, errors: list[str]) -> list[dict[str, Any]]:
    """The ``remake`` list of one map file as copies of its rows; a row needs a text `what`, which keys the merge."""
    listed = data.get("remake", [])
    if not isinstance(listed, list):
        errors.append(f"remake must be a list: {path}")
        return []
    rows = []
    for row in listed:
        if not isinstance(row, dict):
            errors.append(f"a remake row must be a mapping: {path}")
            continue
        for field in row:
            if field not in REMAKE_FIELDS:
                errors.append(f"a remake row has an unknown field {field!r}: {path}")
        if not isinstance(row.get("what"), str) or not row["what"].strip():
            errors.append(f"a remake row needs `what` as a non-empty string, got {row.get('what')!r}: {path}")
            continue
        rows.append(dict(row))
    return rows


def _merge_stores(rows: dict[str, dict[str, Any]], extra: dict[str, dict[str, Any]], path: Path, errors: list[str]) -> None:
    """Apply the overlay's rows: a `to` fills `overlay`, anything else of a public row must be equal."""
    for name, patch in extra.items():
        row = rows.get(name)
        if row is None:
            rows[name] = patch
            continue
        for field, value in patch.items():
            if field == "to" and row.get("to") == OVERLAY and isinstance(value, str) and value != OVERLAY:
                row["to"] = value
            elif value != row.get(field):
                errors.append(f"store {name}: the overlay can only fill `to: overlay`, not replace {field} ({value!r}): {path}")


def _merge_remake(rows: list[dict[str, Any]], extra: list[dict[str, Any]], path: Path, errors: list[str]) -> None:
    """Apply the overlay's remake rows: a `by` fills `overlay` in the row of the same `what`; others are added."""
    by_what = {row.get("what"): row for row in rows}
    for patch in extra:
        row = by_what.get(patch.get("what"))
        if row is None:
            rows.append(patch)
        elif row.get("by") == OVERLAY and isinstance(patch.get("by"), str) and patch["by"] != OVERLAY:
            row["by"] = patch["by"]
        elif patch.get("by") != row.get("by"):
            errors.append(f"remake {patch.get('what')!r}: the overlay can only fill `by: overlay`, not replace {row.get('by')!r}: {path}")


def _path_error(pattern: Any) -> str | None:
    """Why a store path is not a home-relative glob, or None."""
    if not isinstance(pattern, str) or not pattern:
        return "is not a non-empty string"
    parts = pattern.split("/")
    if pattern.startswith("/") or "" in parts or ".." in parts:
        return "must be relative, with no empty or `..` segment"
    return None


def _check_agent(value: Any, roster: frozenset[str], extra: tuple[str, ...], with_overlay: bool, where: str, errors: list[str]) -> None:
    """``value`` is an agent of the roster or one of ``extra``; `overlay` left unfilled is an error once the overlay is read."""
    if value == OVERLAY and OVERLAY in extra:
        if with_overlay:
            errors.append(f"{where} is left to the overlay, whose map does not fill it")
    elif not isinstance(value, str) or not (value in roster or value in extra):
        errors.append(f"{where} {value!r} is not an agent of the roster")


def _store(name: str, row: dict[str, Any], roster: frozenset[str], with_overlay: bool, errors: list[str]) -> Store | None:
    """One checked row of the map, or None (reported) when it cannot be used."""
    where = f"store {name}"
    before = len(errors)
    rule = row.get("rule")
    if rule not in RULES:
        errors.append(f"{where}: rule must be one of {', '.join(RULES)}, got {rule!r}")
        return None
    paths = row.get("paths")
    if not isinstance(paths, list) or not paths:
        errors.append(f"{where}: paths must be a non-empty list")
        paths = []
    for pattern in paths:
        if (problem := _path_error(pattern)) is not None:
            errors.append(f"{where}: path {pattern!r} {problem}")
    for field in ("from", "to", "reason"):
        if field in row and field not in RULE_FIELDS[rule]:
            errors.append(f"{where}: `{field}` does not belong to a {rule} row")
        elif field in RULE_FIELDS[rule] and not row.get(field):
            errors.append(f"{where}: a {rule} row needs `{field}`")
    if row.get("from"):
        _check_agent(row["from"], roster, (), with_overlay, f"{where}: from", errors)
    if row.get("to"):
        _check_agent(row["to"], roster, (OVERLAY,), with_overlay, f"{where}: to", errors)
    if len(errors) > before:
        return None
    return Store(name, tuple(paths), rule, row.get("from"), row.get("to"), row.get("reason"))


def _remake(row: dict[str, Any], roster: frozenset[str], with_overlay: bool, errors: list[str]) -> Remake | None:
    """One checked remake row, or None (reported)."""
    what, by = row.get("what"), row.get("by")
    if not isinstance(what, str) or not what.strip():
        errors.append("a remake row needs `what`")
        return None
    before = len(errors)
    _check_agent(by, roster, (OVERLAY, ALL), with_overlay, f"remake {what!r}: by", errors)
    return Remake(what, by) if len(errors) == before else None


def _check_reviewed_stores(stores: tuple[Store, ...], errors: list[str]) -> None:
    """The review file is made from two paths: the map must split both of them."""
    for path in (MEMORY_FILE, LEARNED_DIR):
        store = _verdict(stores, path, False)
        if not isinstance(store, Store) or store.rule != SPLIT:
            errors.append(f"the first store covering {path} must be a split one, got {getattr(store, 'name', None)!r}")


def load_map(sources, errors: list[str]) -> StateMap | None:
    """Read the public map and merge the overlay's on top; check the result against the ownership roster.

    None when the map or the ownership table cannot be read (reported). The overlay counts as read when its
    own map exists; without it a `to` or `by` that is still `overlay` is left for review, not an error.
    """
    table = team.build_table(sources, errors)
    if table is None:
        return None
    path = source_tree.team_state_map(sources.hermes)
    if not path.is_file():
        errors.append(f"state map not found: {path}")
        return None
    public = team._table_data(path, PUBLIC_KEYS, "state map", errors)
    rows = _as_rows(public, "stores", path, errors)
    remake = _remake_rows(public, path, errors)
    divided = public.get("divided", [])
    if not isinstance(divided, list) or not all(isinstance(name, str) for name in divided):
        errors.append(f"divided must be a list of agents: {path}")
        divided = []

    overlay_path = source_tree.team_state_map(sources.overlay) if sources.overlay is not None else None
    with_overlay = overlay_path is not None and overlay_path.is_file()
    if with_overlay:
        extra = team._table_data(overlay_path, OVERLAY_KEYS, "overlay state map", errors)
        _merge_stores(rows, _as_rows(extra, "stores", overlay_path, errors), overlay_path, errors)
        _merge_remake(remake, _remake_rows(extra, overlay_path, errors), overlay_path, errors)

    roster = frozenset(table.roster)
    for name in divided:
        _check_agent(name, roster, (), with_overlay, "divided", errors)
    stores = tuple(store for name, row in rows.items() if (store := _store(name, row, roster, with_overlay, errors)))
    remakes = tuple(row for entry in remake if (row := _remake(entry, roster, with_overlay, errors)))
    if not errors:
        _check_reviewed_stores(stores, errors)
    return StateMap(tuple(divided), stores, remakes, roster, with_overlay)


# --- classifying an old home ---------------------------------------------------------------------------


def _covers(pattern: str, path: str) -> bool:
    """Whether ``pattern`` matches ``path`` or a directory it lies under (fnmatch on the POSIX path)."""
    parts = path.split("/")
    return any(fnmatchcase("/".join(parts[:end]), pattern) for end in range(1, len(parts) + 1))


def _deeper(pattern: str, path: str) -> bool:
    """Whether ``pattern`` names something below ``path``: it has more segments, and its first ones match."""
    segments, parts = pattern.split("/"), path.split("/")
    return len(segments) > len(parts) and all(fnmatchcase(part, segment) for part, segment in zip(parts, segments))


def _verdict(stores: tuple[Store, ...], path: str, is_dir: bool):
    """The first store, in file order, that covers ``path``; `_DESCEND` where a path below it comes first; else None."""
    for store in stores:
        for pattern in store.paths:
            if _covers(pattern, path):
                return store
            if is_dir and _deeper(pattern, path):
                return _DESCEND
    return None


def _join(prefix: str, name: str) -> str:
    return f"{prefix}/{name}" if prefix else name


def classify(stores: tuple[Store, ...], home: Path, prefix: str = "") -> tuple[dict[str, list[str]], list[str]]:
    """Classify the entries of ``home/prefix``: ``({store name: [home-relative paths]}, [unmapped paths])``.

    An entry that a store covers is matched whole. An entry with a store's path below it (``memories`` for
    ``memories/MEMORY.md``) is looked into, never when it is a link. Nothing is opened. A directory below
    the home that cannot be listed is unmapped; the home itself raises OSError.
    """
    matched: dict[str, list[str]] = {}
    unmapped: list[str] = []
    directory = home / prefix if prefix else home
    try:
        with os.scandir(directory) as scan:
            entries = sorted(scan, key=lambda entry: entry.name)
    except OSError:
        if not prefix:
            raise
        return matched, [prefix]
    for entry in entries:
        rel = _join(prefix, entry.name)
        try:
            is_dir = entry.is_dir(follow_symlinks=False)
        except OSError:
            is_dir = False
        verdict = _verdict(stores, rel, is_dir)
        if verdict is _DESCEND:
            inner, rest = classify(stores, home, rel)
            for name, paths in inner.items():
                matched.setdefault(name, []).extend(paths)
            unmapped.extend(rest)
        elif verdict is None:
            unmapped.append(rel)
        else:
            matched.setdefault(verdict.name, []).append(rel)
    return matched, unmapped


# --- measuring and reading ---------------------------------------------------------------------------


def _kind(mode: int) -> str:
    return "dir" if stat.S_ISDIR(mode) else "link" if stat.S_ISLNK(mode) else "file" if stat.S_ISREG(mode) else "other"


def _walk(root: Path, prefix: str) -> Iterator[tuple[str, Path, os.stat_result | None]]:
    """``(relative path, path, lstat)`` of every non-directory at or under ``root``; links are not followed.

    The lstat is None where the path could not be listed or examined. Nothing is opened.
    """
    try:
        info = root.lstat()
    except OSError:
        yield prefix, root, None
        return
    if not stat.S_ISDIR(info.st_mode):
        yield prefix, root, info
        return
    stack = [(root, prefix)]
    while stack:
        directory, rel = stack.pop()
        try:
            with os.scandir(directory) as scan:
                children = list(scan)
        except OSError:
            yield rel, directory, None
            continue
        for child in children:
            child_rel, child_path = _join(rel, child.name), Path(child.path)
            try:
                info = child.stat(follow_symlinks=False)
            except OSError:
                yield child_rel, child_path, None
                continue
            if stat.S_ISDIR(info.st_mode):
                stack.append((child_path, child_rel))
            else:
                yield child_rel, child_path, info


def walk_paths(home: Path, rels: list[str]) -> Iterator[tuple[str, Path, os.stat_result | None]]:
    """``_walk`` over several home-relative paths."""
    for rel in rels:
        yield from _walk(home / rel, rel)


def measure(entries: Iterator[tuple[str, Path, os.stat_result | None]] | list) -> dict[str, int]:
    """File count and total bytes of walked entries, from their ``lstat``; `unreadable` counts what was not examined."""
    files = size = unreadable = 0
    for _rel, _path, info in entries:
        if info is None:
            unreadable += 1
        else:
            files, size = files + 1, size + info.st_size
    return {"files": files, "bytes": size, "unreadable": unreadable}


def _linked(home: Path, rel: str) -> bool:
    """Whether any component of ``home/rel`` is a link; reads never go through one."""
    path = home
    for part in rel.split("/"):
        path = path / part
        if path.is_symlink():
            return True
    return False


def digest(entries: list[tuple[str, Path, os.stat_result | None]]) -> str | None:
    """sha256 over the sorted ``(relative path, content)`` of the files; a link counts by its target string.

    None when something could not be read. Only regular files are opened (never a socket or a pipe).
    """
    hasher = hashlib.sha256()
    for rel, path, info in sorted(entries, key=lambda entry: entry[0]):
        if info is None:
            return None
        hasher.update(rel.encode("utf-8", "surrogateescape") + b"\0")
        try:
            if stat.S_ISLNK(info.st_mode):
                hasher.update(b"link:" + os.readlink(path).encode("utf-8", "surrogateescape"))
            elif stat.S_ISREG(info.st_mode):
                hasher.update(f"file:{info.st_size}:".encode())
                with open(path, "rb") as handle:
                    for block in iter(lambda: handle.read(DIGEST_BLOCK_BYTES), b""):
                        hasher.update(block)
            else:
                hasher.update(f"other:{_kind(info.st_mode)}".encode())
        except OSError:
            return None
        hasher.update(b"\0")
    return hasher.hexdigest()


def _unmapped_row(home_name: str, home: Path, rel: str) -> dict[str, Any]:
    """An unmapped entry for the report: its path, kind and size, from ``lstat``."""
    try:
        kind = _kind((home / rel).lstat().st_mode)
    except OSError:
        kind = UNREADABLE
    return {"home": home_name, "path": rel, "kind": kind, "bytes": measure(walk_paths(home, [rel]))["bytes"]}


# --- review items ------------------------------------------------------------------------------------


def _item_id(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:ID_LENGTH]


def _preview(text: str, limit: int) -> str:
    return " ".join(text.split())[:limit]


def memory_entries(raw: bytes) -> list[str]:
    """The entries of a ``MEMORY.md`` as the runtime reads them: its text read as ``utf-8-sig`` in text mode
    (BOM stripped, ``\\r\\n`` and ``\\r`` read as ``\\n``), split on the delimiter, stripped, empty ones dropped
    and each exact duplicate kept once (the first). An entry's id is taken of the entry so normalized and
    stripped. Raises UnicodeDecodeError."""
    text = raw.decode("utf-8-sig").replace("\r\n", "\n").replace("\r", "\n")
    entries = (entry.strip() for entry in text.split(MEMORY_DELIMITER))
    return list(dict.fromkeys(entry for entry in entries if entry))


def _regular_bytes(path: Path) -> bytes | None:
    """The content of a regular file that is not a link; None when it is absent, a link or something else."""
    try:
        if not stat.S_ISREG(path.lstat().st_mode):
            return None
        return path.read_bytes()
    except FileNotFoundError:
        return None


class Scan(NamedTuple):
    """The review items found in one store of one home; `problem` says why the scan could not be completed."""

    items: list[dict[str, Any]]
    problem: str | None


def _absent(exc: OSError) -> bool:
    """Whether an error of ``lstat`` says the path is not there (a store a home does not have is no problem)."""
    return isinstance(exc, (FileNotFoundError, NotADirectoryError))


def _review_state(stores: tuple[Store, ...], rel: str) -> str:
    """How the map treats a directory under a reviewed store: `split` (its first store splits it), `partial`
    (a path below it belongs to a store before it) or `other` (another store covers it, or none)."""
    verdict = _verdict(stores, rel, True)
    if isinstance(verdict, Store):
        return REVIEW_SPLIT if verdict.rule == SPLIT else REVIEW_OTHER
    return REVIEW_PARTIAL if verdict is _DESCEND else REVIEW_OTHER


def _memory_items(home_name: str, home: Path, stores: tuple[Store, ...]) -> Scan:
    """The review items of one home's ``MEMORY.md``; the owner is filled in later.

    Items come only from a file the map splits. A file that cannot be read completely gives no items and a
    problem, so earlier review decisions on it are not lost.
    """
    verdict = _verdict(stores, MEMORY_FILE, False)
    if not isinstance(verdict, Store) or verdict.rule != SPLIT:
        return Scan([], None)
    if _linked(home, MEMORY_FILE):
        return Scan([], "is reached through a link")
    path = home / MEMORY_FILE
    try:
        info = path.lstat()
    except OSError as exc:
        return Scan([], None) if _absent(exc) else Scan([], f"could not be examined ({type(exc).__name__})")
    if not stat.S_ISREG(info.st_mode):
        return Scan([], "is not a regular file")
    try:
        entries = memory_entries(path.read_bytes())
    except (OSError, UnicodeDecodeError) as exc:
        return Scan([], f"was not read ({type(exc).__name__})")
    return Scan(
        [
            {"from": home_name, "id": _item_id(entry), "owner": None, "chars": len(entry), "preview": _preview(entry, MEMORY_PREVIEW_CHARS)}
            for entry in entries
        ],
        None,
    )


def _skill_preview(text: str) -> str:
    """The frontmatter ``description`` of a SKILL.md, else its first non-empty line."""
    body = text
    if text.startswith("---"):
        head, _sep, rest = text[3:].partition("\n---")
        try:
            description = (yaml.safe_load(head) or {}).get("description")
        except (yaml.YAMLError, AttributeError):
            description = None
        if isinstance(description, str) and description.strip():
            return _preview(description, SKILL_PREVIEW_CHARS)
        body = rest
    first = next((line.strip() for line in body.splitlines() if line.strip()), "")
    return _preview(first, SKILL_PREVIEW_CHARS)


def _subdirs(directory: Path, problems: list[str]) -> list[Path]:
    """The sorted subdirectories of a directory that are not links; a listing that fails is a problem."""
    try:
        return sorted(entry for entry in directory.iterdir() if entry.is_dir() and not entry.is_symlink())
    except OSError as exc:
        problems.append(f"{directory.name} could not be listed ({type(exc).__name__})")
        return []


def _skill_dirs(home: Path, stores: tuple[Store, ...], problems: list[str]) -> list[tuple[str, Path]]:
    """``(id, directory)`` of each skill under ``skills/learned`` that the map splits: a directory holding
    SKILL.md directly, one level of category allowed. A directory another store covers is left out, and so
    is one that a path of an earlier store cuts into. Links are not followed."""
    found = []
    for child in _subdirs(home / LEARNED_DIR, problems):
        child_rel = f"{LEARNED_DIR}/{child.name}"
        if _review_state(stores, child_rel) == REVIEW_OTHER:
            continue
        if (child / SKILL_FILE).is_file():
            candidates = [(child.name, child, child_rel)]
        else:
            candidates = [(f"{child.name}/{grand.name}", grand, f"{child_rel}/{grand.name}") for grand in _subdirs(child, problems)]
        found.extend(
            (skill_id, path) for skill_id, path, rel in candidates if (path / SKILL_FILE).is_file() and _review_state(stores, rel) == REVIEW_SPLIT
        )
    return sorted(found)


def _skill_items(home_name: str, home: Path, stores: tuple[Store, ...]) -> Scan:
    """The review items of one home's learned skills that the map splits; the owner is filled in later.

    A store that cannot be read completely gives no items and a problem, so earlier review decisions on it
    are not lost.
    """
    verdict = _verdict(stores, LEARNED_DIR, False)
    if not isinstance(verdict, Store) or verdict.rule != SPLIT:
        return Scan([], None)
    if _linked(home, LEARNED_DIR):
        return Scan([], "is reached through a link")
    try:
        info = (home / LEARNED_DIR).lstat()
    except OSError as exc:
        return Scan([], None) if _absent(exc) else Scan([], f"could not be examined ({type(exc).__name__})")
    if not stat.S_ISDIR(info.st_mode):
        return Scan([], "is not a directory")
    problems: list[str] = []
    items = []
    for skill_id, directory in _skill_dirs(home, stores, problems):
        checksum = digest(list(_walk(directory, "")))
        if checksum is None:
            problems.append(f"{skill_id} was not fully read")
            continue
        text = (_regular_bytes(directory / SKILL_FILE) or b"").decode("utf-8", "replace")
        items.append({"from": home_name, "id": skill_id, "owner": None, "checksum": checksum, "preview": _skill_preview(text)})
    return Scan([], "; ".join(problems)) if problems else Scan(items, None)


def collect_review(
    homes: dict[str, Path], smap: StateMap, warnings: list[str]
) -> tuple[dict[str, list[dict[str, Any]]], dict[tuple[str, str], str]]:
    """The review items of every home, each with the owner its home name suggests (null when it needs review).

    Also ``{(kind, home): problem}`` for each store of a home whose scan could not be completed; such a
    store gives no items here (and a warning), and ``merge_review`` keeps its earlier ones.
    """
    review: dict[str, list[dict[str, Any]]] = {kind: [] for kind in REVIEW_KINDS}
    incomplete: dict[tuple[str, str], str] = {}
    for name, home in homes.items():
        suggested = name if name in smap.roster and name not in smap.divided else None
        for (kind, path), collect in zip(REVIEW_SOURCES, (_memory_items, _skill_items)):
            scan = collect(name, home, smap.stores)
            if scan.problem is not None:
                incomplete[(kind, name)] = f"{path} {scan.problem}"
                warnings.append(f"{name}/{path} {scan.problem}: its earlier review items are kept as they were")
            for item in scan.items:
                item["owner"] = suggested
                review[kind].append(item)
    return review, incomplete


# --- the review file ---------------------------------------------------------------------------------


def _yaml_string(text: str) -> str:
    """A JSON string, which YAML reads as a double-quoted scalar, with the characters YAML would fold escaped."""
    return _YAML_ESCAPED.sub(lambda match: f"\\u{ord(match.group()):04x}", json.dumps(text, ensure_ascii=False))


def review_text(review: dict[str, list[dict[str, Any]]]) -> str:
    """The review file: the header, then each kind's items with `owner` and the fields that identify the item."""
    lines = [REVIEW_HEADER]
    for kind in REVIEW_KINDS:
        items = review[kind]
        lines.append(f"{kind}:" + (" []" if not items else ""))
        for item in items:
            owner = "null" if item["owner"] is None else _yaml_string(item["owner"])
            fields = [("from", _yaml_string(item["from"])), ("id", _yaml_string(item["id"])), ("owner", owner)]
            fields += [(key, str(item[key]) if key == "chars" else _yaml_string(item[key])) for key in ("chars", "checksum", "preview") if key in item]
            lines.extend(f"{'  - ' if index == 0 else '    '}{key}: {value}" for index, (key, value) in enumerate(fields))
        lines.append("")
    return "\n".join(lines)


def _owner_error(owner: Any, roster: frozenset[str]) -> bool:
    """Whether a review owner is invalid: anything but null, `drop` or an agent of the roster."""
    return owner is not None and not (isinstance(owner, str) and (owner == DROP or owner in roster))


def _work_file_problem(path: Path) -> str | None:
    """Why a file of the working directory cannot be read or replaced (it is no regular file, a link
    included), or None when it is one or is absent. The path itself is examined, never what it points to."""
    try:
        info = path.lstat()
    except OSError as exc:
        return None if _absent(exc) else f"cannot be examined ({type(exc).__name__}): {path}"
    return None if stat.S_ISREG(info.st_mode) else f"is not a regular file (a link is never followed): {path}"


def _read_text_nofollow(path: Path) -> str:
    """The text of a regular file, opened without following a link at the last component."""
    fd = os.open(path, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0))
    with os.fdopen(fd, encoding="utf-8") as handle:
        return handle.read()


def _review_data(path: Path, errors: list[str]) -> dict[str, Any] | None:
    """The mapping an existing review file holds, or None (an absent file, or an error reported)."""
    if (problem := _work_file_problem(path)) is not None:
        errors.append(f"review file {problem}")
        return None
    try:
        data = yaml.safe_load(_read_text_nofollow(path))
    except FileNotFoundError:
        return None
    except (OSError, UnicodeDecodeError, yaml.YAMLError) as exc:
        errors.append(f"review file cannot be read ({type(exc).__name__}): {path}")
        return None
    if not isinstance(data, dict):
        errors.append(f"review file must be a mapping: {path}")
        return None
    return data


def read_review(path: Path, roster: frozenset[str], errors: list[str]) -> dict[str, dict[tuple[str, str], dict[str, Any]]]:
    """The items of an earlier review file by kind and ``(from, id)``; an absent file has none.

    Each section is a list (absent: empty) of mappings with a text `from` and `id`, no pair twice. Any other
    shape, and an item whose owner is invalid, is an error naming the section and the item.
    """
    previous: dict[str, dict[tuple[str, str], dict[str, Any]]] = {kind: {} for kind in REVIEW_KINDS}
    data = _review_data(path, errors)
    if data is None:
        return previous
    for kind in REVIEW_KINDS:
        listed = data.get(kind, [])
        if not isinstance(listed, list):
            errors.append(f"review file {kind} must be a list: {path}")
            continue
        for item in listed:
            if not isinstance(item, dict) or not isinstance(item.get("from"), str) or not isinstance(item.get("id"), str):
                errors.append(f"review file {kind} has an item that is no mapping with a text `from` and `id`: {path}")
                continue
            key = (item["from"], item["id"])
            if key in previous[kind]:
                errors.append(f"review file {kind} lists item {item['id']} of {item['from']} twice: {path}")
            elif _owner_error(item.get("owner"), roster):
                errors.append(
                    f"review file {kind} item {item['id']} of {item['from']}: owner {item.get('owner')!r} "
                    f"is not an agent of the roster, `{DROP}` or null: {path}"
                )
            else:
                previous[kind][key] = item
    return previous


def merge_review(
    current: dict[str, list[dict[str, Any]]],
    previous: dict[str, dict[tuple[str, str], dict[str, Any]]],
    incomplete: dict[tuple[str, str], str],
) -> dict[str, dict[str, int]]:
    """Carry the owners of an earlier review file into the current items; returns what changed, by kind.

    An owner already set is kept. An item that is new keeps the owner its home suggests. The earlier items
    that are no longer in the old homes are counted as `gone_since_review` and not written again, and a
    skill whose checksum changed is counted as `changed_since_review`. A store whose scan was incomplete
    (``incomplete``, as ``collect_review`` returns it) keeps its earlier items of that home as they were: a
    scan that could not read it proves nothing gone.
    """
    for kind, home in incomplete:
        current[kind].extend({**item, "owner": item.get("owner")} for (source, _id), item in previous[kind].items() if source == home)
        current[kind].sort(key=lambda item: item["from"])
    changes = {}
    for kind in REVIEW_KINDS:
        old = previous[kind]
        changed = 0
        for item in current[kind]:
            before = old.get((item["from"], item["id"]))
            if before is None:
                continue
            if before.get("owner") is not None:
                item["owner"] = before["owner"]
            changed += "checksum" in item and before.get("checksum") != item["checksum"]
        present = {(item["from"], item["id"]) for item in current[kind]}
        changes[kind] = {"gone_since_review": len(set(old) - present), "changed_since_review": changed}
    return changes


def review_counts(items: list[dict[str, Any]], changes: dict[str, int]) -> dict[str, int]:
    """The counts the report gives of one kind: total, owned by an agent, dropped, needing review, and what changed."""
    owners = Counter("pending" if item["owner"] is None else DROP if item["owner"] == DROP else "owned" for item in items)
    return {
        "total": len(items),
        "owned": owners["owned"],
        "dropped": owners[DROP],
        "needs_review": owners["pending"],
        **changes,
    }


# --- wallet and work in flight -----------------------------------------------------------------------


def _iso(value: Any) -> str | None:
    """A ledger time (epoch seconds) as an ISO string in UTC; None when it is not one."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    try:
        return datetime.fromtimestamp(value, timezone.utc).isoformat(timespec="seconds")
    except (OverflowError, ValueError, OSError):
        return None


def unknown_sends(home_name: str, home: Path, warnings: list[str]) -> list[dict[str, Any]]:
    """The sends of a home's wallet ledger whose latest line says `unknown`: quote id, chain and time only.

    A send is the ledger's own unit (``ledger.entries``): the lines of one attempt, else one quote, and the
    last of them decides. A line that is not a JSON object is skipped.
    """
    path = home / LEDGER_FILE
    if _linked(home, LEDGER_FILE):
        warnings.append(f"{home_name}/{LEDGER_FILE} is reached through a link: its unknown sends are not listed")
        return []
    latest: dict[str, dict[str, Any]] = {}
    try:
        if not stat.S_ISREG(path.lstat().st_mode):
            return []
        with open(path, encoding="utf-8", errors="replace") as handle:
            for number, line in enumerate(handle):
                try:
                    row = json.loads(line)
                except ValueError:
                    continue
                if isinstance(row, dict):
                    latest[str(row.get("attempt") or row.get("quote") or f"line-{number}")] = row
    except FileNotFoundError:
        return []
    except OSError as exc:
        warnings.append(f"{home_name}/{LEDGER_FILE} was not read ({type(exc).__name__}): its unknown sends are not listed")
        return []
    return [
        {"home": home_name, "quote": row.get("quote") or key, "chain": row.get("chain") or row.get("network"), "time": _iso(row.get("time"))}
        for key, row in latest.items()
        if row.get("outcome") == LEDGER_UNKNOWN
    ]


def _record_status(entry: os.DirEntry) -> str:
    """The `status` of one JSON record; `unreadable` when it is no regular file, no JSON object or has no text status."""
    try:
        if not entry.is_file(follow_symlinks=False):
            return UNREADABLE
        with open(entry.path, encoding="utf-8") as handle:
            data = json.load(handle)
    except (OSError, ValueError):
        return UNREADABLE
    if not isinstance(data, dict):
        return UNREADABLE
    status = data.get("status")
    return status if isinstance(status, str) and status else NO_STATUS


def work_in_flight(home_name: str, home: Path) -> list[dict[str, str]]:
    """The specialist and resident records of a home whose status is not settled: home, kind, id and status only."""
    rows = []
    for kind, dirname, settled in IN_FLIGHT_STORES:
        directory = home / dirname
        try:
            if directory.is_symlink() or not directory.is_dir():
                continue
            with os.scandir(directory) as scan:
                records = sorted((entry for entry in scan if entry.name.endswith(RECORD_SUFFIX)), key=lambda entry: entry.name)
        except OSError:
            continue
        for entry in records:
            status = _record_status(entry)
            if status not in settled:
                rows.append({"home": home_name, "kind": kind, "id": entry.name.removesuffix(RECORD_SUFFIX), "status": status})
    return rows


# --- the report --------------------------------------------------------------------------------------


def _demoted(store: Store, home_name: str) -> str | None:
    """Why a seed or copy row moves nothing from this home (it is read from another one), else None."""
    if store.rule in (SEED, COPY) and store.source != home_name:
        return f"read from the {store.source} home only"
    return None


def _seed_targets(smap: StateMap) -> list[str]:
    """The agents a seeded file is written to: every agent of the roster but the root home, which stays."""
    return sorted(smap.roster - {meta.ROOT_AGENT})


def _unnamed(store: Store, smap: StateMap, home_name: str) -> bool:
    """Whether a carry row finds a home that is no agent of the team: there is no new home to carry it to."""
    return store.rule == CARRY and home_name not in smap.roster


def _store_status(
    store: Store, smap: StateMap, home_name: str, owners: list[str | None] | None, demoted: str | None
) -> tuple[str, str | None]:
    """``(status, what is left to review)`` of one store in one home."""
    if demoted is not None or store.rule == KEEP:
        return NOT_MOVED, None
    if store.rule == SEED:
        return SEEDED, None
    if store.rule == COPY:
        if store.to == OVERLAY:
            return NEEDS_REVIEW, "its owner comes from the private overlay, which is not present"
        return CARRIED, None
    if store.rule == CARRY:
        return (NEEDS_REVIEW, "the home is not an agent of the team") if _unnamed(store, smap, home_name) else (CARRIED, None)
    waiting = sum(owner is None for owner in owners or [])
    return (NEEDS_REVIEW, f"{waiting} without an owner") if waiting else (CARRIED, None)


def _destination(
    store: Store, smap: StateMap, home_name: str, owners: list[str | None] | None, demoted: str | None
) -> Any:
    """Where a store goes: an agent (copy, carry), the agents of its items (split) or every agent (seed); None if it stays."""
    if demoted is not None or store.rule == KEEP or _unnamed(store, smap, home_name):
        return None
    if store.rule == COPY:
        return store.to
    if store.rule == CARRY:
        return home_name
    if store.rule == SEED:
        return _seed_targets(smap)
    return sorted({owner for owner in owners or [] if owner not in (None, DROP)})


def _store_report(
    store: Store, smap: StateMap, home_name: str, home: Path, paths: list[str], owners: list[str | None] | None
) -> dict[str, Any]:
    """One store in one home: rule, status, destination, and the files and bytes; a checksum only where it is carried.

    A store that stays, and a carry row of a home with no agent's name, are measured with ``lstat`` alone.
    """
    demoted = _demoted(store, home_name)
    status, review = _store_status(store, smap, home_name, owners, demoted)
    row: dict[str, Any] = {"rule": store.rule, "status": status, "to": _destination(store, smap, home_name, owners, demoted)}
    stays = store.rule == KEEP or demoted is not None
    if stays:
        row["reason"] = store.reason or demoted
    if review is not None:
        row["review"] = review
    row["paths"] = paths
    if stays or _unnamed(store, smap, home_name):
        counts = measure(walk_paths(home, paths))
    else:
        entries = list(walk_paths(home, paths))
        counts = measure(entries)
        row["sha256"] = digest(entries)
    row.update(counts)
    if not row["unreadable"]:
        del row["unreadable"]
    return row


def _review_owners(smap: StateMap, review: dict[str, list[dict[str, Any]]]) -> dict[str, dict[str, list[str | None]]]:
    """``{store name: {home: [owner of each item]}}`` for the split stores that the review file is made from."""
    owners: dict[str, dict[str, list[str | None]]] = {}
    for kind, path in REVIEW_SOURCES:
        store = _verdict(smap.stores, path, False)
        for item in review[kind]:
            owners.setdefault(store.name, {}).setdefault(item["from"], []).append(item["owner"])
    return owners


def _home_report(
    smap: StateMap,
    name: str,
    home: Path,
    owners: dict[str, dict[str, list[str | None]]],
    incomplete: dict[tuple[str, str], str],
) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    """One old home's report and its unmapped entries: each matched store, then the entries no store covers.

    A split store whose scan was incomplete (``incomplete``) is `needs-review` with a text saying so.
    """
    matched, unmapped = classify(smap.stores, home)
    by_name = {store.name: store for store in smap.stores}
    stores = {
        store_name: _store_report(by_name[store_name], smap, name, home, paths, owners.get(store_name, {}).get(name))
        for store_name, paths in sorted(matched.items(), key=lambda pair: list(by_name).index(pair[0]))
    }
    for kind, path in REVIEW_SOURCES:
        if (kind, name) not in incomplete:
            continue
        store = _verdict(smap.stores, path, False)
        row = stores.setdefault(store.name, {"rule": store.rule, "status": NEEDS_REVIEW, "to": None, "paths": [], "files": 0, "bytes": 0})
        row["status"] = NEEDS_REVIEW
        row["review"] = f"the scan was incomplete ({incomplete[(kind, name)]}); its earlier review items are kept"
    rows = [_unmapped_row(name, home, rel) for rel in unmapped]
    return {"in_roster": name in smap.roster, "stores": stores, "unmapped": len(rows)}, rows


def destinations(
    smap: StateMap, review: dict[str, list[dict[str, Any]]], reports: dict[str, dict[str, Any]], dest: Path
) -> dict[str, dict[str, Any]]:
    """For each agent a store would write to: its new home under ``dest`` and whether that home exists."""
    wanted: dict[str, set[str]] = {}
    for home_name, home in reports.items():
        for store_name, row in home["stores"].items():
            if row["rule"] == CARRY and row["status"] == CARRIED:
                wanted.setdefault(home_name, set()).add(store_name)
    for store_name, by_home in _review_owners(smap, review).items():
        for owners in by_home.values():
            for owner in owners:
                if owner not in (None, DROP):
                    wanted.setdefault(owner, set()).add(store_name)
    for store in smap.stores:
        if store.rule == SEED:
            for agent in _seed_targets(smap):
                wanted.setdefault(agent, set()).add(store.name)
        elif store.rule == COPY and store.to in smap.roster:
            wanted.setdefault(store.to, set()).add(store.name)
    homes = {agent: meta.home_of(dest, agent) for agent in wanted}
    return {
        agent: {"home": str(homes[agent]), "exists": homes[agent].is_dir(), "stores": sorted(names)}
        for agent, names in sorted(wanted.items())
    }


def _missing_sources(smap: StateMap, homes: dict[str, Path]) -> list[dict[str, str]]:
    """The seed and copy rows whose source home is not among the old homes."""
    return [
        {"store": store.name, "from": store.source}
        for store in smap.stores
        if store.rule in (SEED, COPY) and store.source not in homes
    ]


def _homes_of(source: Path, warnings: list[str]) -> dict[str, Path]:
    """The old homes: each child directory of ``source``, named by its directory name. A link is not one,
    and neither is a hidden directory: a profile name never starts with a dot (the runtime keeps its own
    bookkeeping beside the homes, such as a ``.deleted`` directory)."""
    homes = {}
    for child in sorted(source.iterdir()):
        if child.name.startswith("."):
            warnings.append(f"{child.name} is hidden and is not read as an old home")
        elif child.is_symlink():
            warnings.append(f"{child.name} is a link and is not read as an old home")
        elif child.is_dir():
            homes[child.name] = child
    return homes


# --- running -----------------------------------------------------------------------------------------


def _inside(path: Path, outer: Path) -> bool:
    return path == outer or outer in path.parents


def _work_dir_problem(work: Path) -> str | None:
    """Why the working directory cannot be used: it is made in an existing parent only (never with parents)."""
    if work.exists():
        return None if work.is_dir() else f"--work exists and is no directory: {work}"
    return None if work.parent.is_dir() else f"--work cannot be made: its parent directory does not exist: {work}"


class OutputError(Exception):
    """An output that must not be written, said in one line."""


def check_paths(source: Path, work: Path, dest: Path | None, errors: list[str]) -> None:
    """The working directory is never in a Git work tree, inside ``source`` or inside ``dest``; ``source`` exists.

    The working directory is made only under a parent that exists, and the two files written into it are
    absent or regular files, never links.
    """
    if not source.is_dir():
        errors.append(f"--from does not exist or is no directory: {source}")
    if any((directory / ".git").exists() for directory in (work, *work.parents)):
        errors.append(f"--work is inside a Git work tree; the review file holds memory text: {work}")
    for flag, other in (("--from", source), ("--to", dest)):
        if other is not None and _inside(work, other):
            errors.append(f"--work is inside {flag}; nothing is written there: {work}")
    if (problem := _work_dir_problem(work)) is not None:
        errors.append(problem)
    else:
        errors.extend(f"{name} {problem}" for name in (REVIEW_FILE, REPORT_FILE) if (problem := _work_file_problem(work / name)))


def dry_run(source: Path, work: Path, dest: Path | None = None, sources=None) -> Result:
    """Inventory the old homes under ``source`` against the map and build the report and the review file's text.

    Reads ``work/review.yaml`` when it exists, to keep the owners already set. Writes nothing: the caller
    passes the result to ``write_outputs`` when it has no errors. ``sources`` defaults to the real trees.
    """
    errors: list[str] = []
    source, work = source.expanduser().resolve(), work.expanduser().resolve()
    dest = dest.expanduser().resolve() if dest is not None else None
    check_paths(source, work, dest, errors)
    smap = load_map(sources or team.default_sources(), errors)
    if errors or smap is None:
        return Result(errors, None, None)
    previous = read_review(work / REVIEW_FILE, smap.roster, errors)
    if errors:
        return Result(errors, None, None)

    warnings: list[str] = []
    homes = _homes_of(source, warnings)
    review, incomplete = collect_review(homes, smap, warnings)
    changes = merge_review(review, previous, incomplete)
    owners = _review_owners(smap, review)
    reports, unmapped, sends, in_flight = {}, [], [], []
    for name, home in homes.items():
        try:
            reports[name], rows = _home_report(smap, name, home, owners, incomplete)
        except OSError as exc:
            errors.append(f"the old home {name} cannot be listed ({type(exc).__name__}): {home}")
            continue
        unmapped.extend(rows)
        sends.extend(unknown_sends(name, home, warnings))
        in_flight.extend(work_in_flight(name, home))
    if errors:
        return Result(errors, None, None)
    report = {
        "from": str(source),
        "to": str(dest) if dest is not None else None,
        "work": str(work),
        "overlay_read": smap.with_overlay,
        "homes": reports,
        "unmapped": unmapped,
        "review": {kind: review_counts(review[kind], changes[kind]) for kind in REVIEW_KINDS},
        "unknown_sends": sends,
        "work_in_flight": in_flight,
        "remake": [{"what": row.what, "by": row.by, "needs_review": row.by == OVERLAY} for row in smap.remake],
        "missing_sources": _missing_sources(smap, homes),
        "destinations": destinations(smap, review, reports, dest) if dest is not None else None,
        "warnings": warnings,
    }
    return Result(errors, report, review_text(review))


def _write_private(path: Path, text: str) -> None:
    """Write a file that may hold memory text, readable by its owner only, replacing any earlier one whole."""
    temp = path.with_name(f".{path.name}.{os.getpid()}.tmp")
    fd = os.open(temp, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            handle.write(text)
        os.replace(temp, path)
    finally:
        temp.unlink(missing_ok=True)


def write_outputs(work: Path, result: Result) -> tuple[Path, Path]:
    """Write the review file and the report into ``work`` (the one place a dry run writes); returns their paths."""
    work = work.expanduser().resolve()
    review_path, report_path = work / REVIEW_FILE, work / REPORT_FILE
    if (problem := _work_dir_problem(work)) is not None:
        raise OutputError(problem)
    problems = [f"{path.name} {found}" for path in (review_path, report_path) if (found := _work_file_problem(path))]
    if problems:
        raise OutputError("; ".join(problems))
    work.mkdir(mode=0o700, exist_ok=True)
    _write_private(review_path, result.review or "")
    _write_private(report_path, json.dumps(result.report, indent=2, ensure_ascii=False) + "\n")
    return review_path, report_path


def summary_lines(report: dict[str, Any], review_path: Path, report_path: Path) -> list[str]:
    """What the command prints: counts and paths, never the text of a memory entry or a skill."""
    lines = [
        "dry run: nothing was written outside the working directory",
        f"from:     {report['from']} ({len(report['homes'])} homes)",
        f"to:       {report['to'] or '(not given)'}",
        f"overlay:  its state map {'read' if report['overlay_read'] else 'not present'} (its agents come from the ownership table)",
    ]
    for name, home in report["homes"].items():
        counts = Counter(store["status"] for store in home["stores"].values())
        parts = [f"{count} {status}" for status, count in sorted(counts.items())]
        lines.append(f"home {name}: {', '.join(parts) or 'no stores'}; {home['unmapped']} unmapped")
    for kind, counts in report["review"].items():
        lines.append(
            f"review {kind}: {counts['total']} total, {counts['owned']} owned, {counts['dropped']} dropped, "
            f"{counts['needs_review']} need review, {counts['gone_since_review']} gone since review"
        )
    lines.append(f"unknown sends: {len(report['unknown_sends'])}; work in flight: {len(report['work_in_flight'])}")
    lines.append(f"remake rows: {len(report['remake'])}; warnings: {len(report['warnings'])}")
    lines.append(f"review file: {review_path}")
    lines.append(f"report:      {report_path}")
    return lines
