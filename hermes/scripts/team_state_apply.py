"""team_state_apply — carry the reviewed state into the new homes, and reconcile the old homes with them.

The second half of the state migration (``team_state.py`` is the first: the map, the inventory, the dry run
and the review file; design: ``hermes/agents/README.md`` "State map outline", ``hermes/agents/build.md``
"The switch"). Given the old homes, the new Hermes root and the working directory of a dry run:

  * ``apply`` refuses unless the review file matches the old homes and every line has an owner, and the dry
    run's report still vouches for each carried store; then it plans every write (create, append, skip,
    conflict), judges all destinations together, refuses on any conflict, and only then writes. It never
    deletes, never overwrites a differing file, never writes through a link (``--to`` is resolved once; a link
    at ``profiles``, at a home or below it is refused), never creates a home and never writes under the old
    homes. Memory entries are appended to ``memories/MEMORY.md`` in the
    runtime's own format; a second run finds everything in place and writes nothing.
  * ``reconcile`` compares old and new without writing: per carried store a checksum on each side, each
    memory entry in exactly its owner's ``MEMORY.md``, each ``USER.md`` against the seed, and the runtime's
    character limits as warnings. ``apply`` ends with it.

Loaded by path from ``team-state-migrate.py`` and the tests (``scripts/`` is not a package).
"""

from __future__ import annotations

import hashlib
import importlib.util
import json
import os
import shutil
import stat
import sys
import tempfile
import unicodedata
from pathlib import Path
from typing import Any, NamedTuple


def _load_sibling(name: str, filename: str):
    """Load a sibling script by path without writing its bytecode: nothing is written outside --to and --work."""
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


ts = _load_sibling("hermes_team_state", "team_state.py")
team, meta = ts.team, ts.meta

RECONCILE_FILE = "reconcile.json"
# The exit status of a run that wrote or read fine but found the new homes differing from the old state.
EXIT_MISMATCH = 3

# What a planned write does at its destination.
CREATE, APPEND, SKIP, CONFLICT = "create", "append", "skip", "conflict"
# What lies at a destination path (``_probe``): the kinds of ``ts._kind``, plus these.
FILE, LINK, DIR = "file", "link", "dir"
ABSENT, BLOCKED, PARENT_LINK = "absent", "blocked", "parent-link"
# A step's reason: a seed file that exists but is empty is replaced.
REPLACE_EMPTY = "replace-empty"

USER_FILE = "memories/USER.md"
CONFIG_FILE = "config.yaml"
# The mode of the working directory when a run makes it.
WORK_DIR_MODE = 0o700
# The runtime's defaults of ``memory.memory_char_limit`` and ``memory.user_char_limit`` (tools/memory_tool.py).
MEMORY_LIMIT_DEFAULT = 2200
USER_LIMIT_DEFAULT = 1375
# The prefix the runtime gives the temporary file of a memory write (tools/memory_tool_store.py).
MEMORY_TEMP_PREFIX = ".mem_"
REVIEW_MISSING_HINT = "run the dry run again and review"
DRY_RUN_HINT = "run the dry run again"
# The rules whose stores' checksums the dry run's report.json fixes, and the statuses a carried one has there.
CARRIED_RULES = (ts.SEED, ts.COPY, ts.CARRY)
CARRIED_STATUSES = (ts.CARRIED, ts.SEEDED)
# What a new home is: a real directory (`ok`), none (`absent`), or one reached through a link (`link`).
HOME_OK, HOME_ABSENT, HOME_LINK = "ok", "absent", "link"


class ApplyError(Exception):
    """A write that cannot go on, said in one line; what was written before it stays (nothing is deleted)."""


class Want(NamedTuple):
    """One file (or link) that a rule carries: where it is in the old home and where it goes in the new one."""

    store: str
    agent: str
    rel: str
    source: Path
    info: os.stat_result
    home: Path
    seed: bool = False

    @property
    def dest(self) -> Path:
        return self.home / self.rel


class Step(NamedTuple):
    """One planned write: its path, action, where it comes from and its checksum."""

    path: Path
    action: str
    store: str
    source: str | None
    checksum: str | None
    want: Want | None = None
    text: str | None = None
    base: bytes | None = None
    reason: str | None = None
    home: Path | None = None


class Prepared(NamedTuple):
    """Everything a run needs once the refusals are past: the map, the old homes, and what each rule carries."""

    smap: Any
    source: Path
    work: Path
    dest: Path
    homes: dict[str, Path]
    wants: list[Want]
    memory: dict[str, list[str]]
    skills: dict[tuple[str, str], set[str]]
    owned: dict[str, set[str]]
    ids: set[str]
    skipped_agents: list[str]
    missing_homes: list[str]
    missing_seeds: list[str]
    warnings: list[str]


class Outcome(NamedTuple):
    """What a run found: its errors (refusals included), or the reconcile report and whether it reconciles."""

    errors: list[str]
    report: dict[str, Any] | None
    ok: bool


# --- reading the destination ---------------------------------------------------------------------------


def _probe(home: Path, rel: str) -> tuple[str, os.stat_result | None]:
    """What lies at ``home/rel`` by ``lstat``: `absent`, `file`, `link`, `dir`, `other`, or `parent-link` /
    `blocked` when a link or a plain file stands among its parents. Nothing is followed."""
    path = home
    parts = rel.split("/")
    info = None
    for index, part in enumerate(parts):
        path = path / part
        try:
            info = path.lstat()
        except FileNotFoundError:
            return ABSENT, None
        except OSError:
            return BLOCKED, None
        if index < len(parts) - 1:
            if stat.S_ISLNK(info.st_mode):
                return PARENT_LINK, None
            if not stat.S_ISDIR(info.st_mode):
                return BLOCKED, None
    return ts._kind(info.st_mode), info


def _open_nofollow(path: Path):
    """A file opened for reading in binary mode without following a link at its last component."""
    return os.fdopen(os.open(path, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0)), "rb")


def _file_sha(path: Path) -> str:
    """sha256 of a regular file's bytes."""
    hasher = hashlib.sha256()
    with _open_nofollow(path) as handle:
        for block in iter(lambda: handle.read(ts.DIGEST_BLOCK_BYTES), b""):
            hasher.update(block)
    return hasher.hexdigest()


def _link_sha(target: str) -> str:
    return hashlib.sha256(b"link:" + target.encode("utf-8", "surrogateescape")).hexdigest()


def _source_sha(want: Want) -> str:
    """The checksum of what a want carries: a file's bytes, or a link's target text."""
    if stat.S_ISLNK(want.info.st_mode):
        return _link_sha(os.readlink(want.source))
    return _file_sha(want.source)


def _safe_source_sha(want: Want) -> str | None:
    """``_source_sha``, or None when the source cannot be read."""
    try:
        return _source_sha(want)
    except OSError:
        return None


def _dest_sha(state: str, path: Path) -> str | None:
    """The checksum at a destination of the kind ``_probe`` found; None when it is neither a file nor a link."""
    try:
        if state == LINK:
            return _link_sha(os.readlink(path))
        return _file_sha(path) if state == FILE else None
    except OSError:
        return None


def _dest_entries(home: Path, rel: str) -> list[str] | None:
    """The entries of a memory file in a new home; None when it is absent, not a plain file or undecodable."""
    state, _info = _probe(home, rel)
    if state != FILE:
        return None
    try:
        with _open_nofollow(home / rel) as handle:
            return ts.memory_entries(handle.read())
    except (OSError, UnicodeDecodeError):
        return None


# --- preparing: the refusals ---------------------------------------------------------------------------


def _review_refusals(current, previous, incomplete) -> list[str]:
    """Why the review file cannot be applied to the old homes as they are now; counts only, never text."""
    problems = [f"the old home {home} could not be scanned completely: {why}" for (_kind, home), why in sorted(incomplete.items())]
    for kind in ts.REVIEW_KINDS:
        now = {(item["from"], item["id"]): item for item in current[kind]}
        reviewed = previous[kind]
        counts = {
            "in the old homes but not in the review file": len(set(now) - set(reviewed)),
            "in the review file but no longer in the old homes": len(set(reviewed) - set(now)),
            "changed since the review": sum(
                1 for key, item in now.items() if key in reviewed and "checksum" in item and reviewed[key].get("checksum") != item["checksum"]
            ),
            "without an owner": sum(1 for item in reviewed.values() if item.get("owner") is None),
        }
        problems.extend(f"{count} {kind} {what}" for what, count in counts.items() if count)
    if problems:
        problems.append(REVIEW_MISSING_HINT)
    return problems


def _check_destination(source: Path, work: Path, dest: Path, errors: list[str]) -> None:
    """``--to`` exists, is not inside ``--from`` or the reverse, and the working directory can take its report."""
    if not dest.is_dir():
        errors.append(f"--to does not exist or is no directory: {dest}")
    if ts._inside(dest, source) or ts._inside(source, dest):
        errors.append(f"--to and --from lie inside one another: {dest}")
    if any((directory / ".git").exists() for directory in (dest, *dest.parents)):
        errors.append(f"--to is inside a Git work tree; nothing is carried into one: {dest}")
    if (problem := ts._work_file_problem(work / RECONCILE_FILE)) is not None:
        errors.append(f"{RECONCILE_FILE} {problem}")


def _home_state(dest: Path, agent: str) -> str:
    """What the new home of an agent is: a real directory, none, or behind a link at `profiles` or at the home.

    ``dest`` is resolved once by the caller; every write goes below a home that is `ok`.
    """
    home = meta.home_of(dest, agent)
    if home != dest and any(path.is_symlink() for path in (dest / meta.PROFILES_DIR, home)):
        return HOME_LINK
    return HOME_OK if home.is_dir() else HOME_ABSENT


def _home_refusal(dest: Path, agent: str, state: str) -> str:
    home = meta.home_of(dest, agent)
    if state == HOME_LINK:
        return f"the new home of {agent} does not exist as a real directory (a link lies on its path): {home}"
    return f"the new home of {agent} does not exist: {home}"


def _store_wants(
    smap, name: str, home: Path, dest: Path, errors: list[str], digests: dict[tuple[str, str], str | None]
) -> list[Want]:
    """The files the map's seed, copy and carry rules take from one old home; a store that needs review is an error.

    ``digests`` gets, per carried store, the checksum the dry run's report holds for it, as it is now.
    """
    try:
        matched, _unmapped = ts.classify(smap.stores, home)
    except OSError as exc:
        errors.append(f"the old home {name} cannot be listed ({type(exc).__name__}): {home}")
        return []
    by_name = {store.name: store for store in smap.stores}
    wants: list[Want] = []
    for store_name, paths in matched.items():
        store = by_name[store_name]
        demoted = ts._demoted(store, name)
        status, review = ts._store_status(store, smap, name, [], demoted)
        if status == ts.NEEDS_REVIEW:
            errors.append(f"store {store_name} in {name} needs review: {review}")
            continue
        if store.rule in (ts.KEEP, ts.SPLIT) or demoted is not None:
            continue
        if store.rule == ts.SEED:
            agents = ts._seed_targets(smap)
        else:
            agents = [store.to if store.rule == ts.COPY else name]
        entries = list(ts.walk_paths(home, paths))
        digests[(name, store_name)] = ts.digest(entries)
        for rel, path, info in entries:
            if info is None or not (stat.S_ISREG(info.st_mode) or stat.S_ISLNK(info.st_mode)):
                errors.append(f"{name}/{rel} cannot be carried: it could not be examined or is no file or link")
                continue
            wants.extend(Want(store_name, agent, rel, path, info, meta.home_of(dest, agent), store.rule == ts.SEED) for agent in agents)
    return wants


def _dry_run_refusals(report_path: Path, source: Path, digests: dict[tuple[str, str], str | None]) -> list[str]:
    """Why the dry run's report.json does not vouch for the old homes as they are: it is missing, names another
    ``--from``, or fixes a checksum of a carried store that has changed (or a store that came or went)."""
    try:
        data = json.loads(ts._read_text_nofollow(report_path))
    except FileNotFoundError:
        return [f"report.json is missing: {report_path}; {DRY_RUN_HINT} first"]
    except (OSError, ValueError) as exc:
        return [f"report.json cannot be read ({type(exc).__name__}): {report_path}; {DRY_RUN_HINT}"]
    if not isinstance(data, dict) or data.get("from") != str(source):
        return [f"report.json names another --from: {report_path}; {DRY_RUN_HINT}"]
    expected: dict[tuple[str, str], Any] = {}
    homes = data.get("homes") if isinstance(data.get("homes"), dict) else {}
    for name, home in homes.items():
        for store_name, row in (home.get("stores") or {}).items() if isinstance(home, dict) else ():
            if isinstance(row, dict) and row.get("rule") in CARRIED_RULES and row.get("status") in CARRIED_STATUSES:
                expected[(name, store_name)] = row.get("sha256")
    changed = sorted(key for key in set(expected) | set(digests) if expected.get(key, object()) != digests.get(key, object()))
    problems = [f"the store {store} in {name} changed since the dry run" for name, store in changed]
    return [*problems, DRY_RUN_HINT] if problems else []


def _fold(path: str) -> str:
    """A path as a case-insensitive, normalization-insensitive volume would see it."""
    return unicodedata.normalize("NFC", path.casefold())


def _identity(want: Want) -> tuple[bool, str | None]:
    """What a want carries, to tell two writes to one path apart: link or file, and its checksum."""
    return stat.S_ISLNK(want.info.st_mode), _safe_source_sha(want)


def _shape_conflicts(rels: set[str]) -> dict[str, str]:
    """``{path: reason}`` among the paths one home is to hold: a file where another path needs a directory, and
    paths (or directories on their way) that differ only by case or Unicode form."""
    found: dict[str, str] = {}
    spellings: dict[str, set[str]] = {}
    for rel in rels:
        parts = rel.split("/")
        for end in range(1, len(parts) + 1):
            prefix = "/".join(parts[:end])
            if end < len(parts) and prefix in rels:
                found[prefix] = "a file and a directory share a path"
            spellings.setdefault(_fold(prefix), set()).add(prefix)
    for variants in spellings.values():
        for variant in sorted(variants)[1:]:
            found[variant] = "differs only by case from another path"
    return found


def _namespace(wants: list[Want], memory_agents: set[str], dest: Path) -> tuple[list[Want], list[str]]:
    """Judge the destinations of all writes together, whatever lies there now: two writes of one path with
    the same content become one, with different content they conflict; so do a file where another write needs
    a directory, a want on a memory file that entries are written to, and paths that differ only by case or
    Unicode form (the volume may be case-insensitive). Returns the wants to write and the conflict lines."""
    kept: dict[tuple[str, str], Want] = {}
    conflicts: dict[Path, str] = {}
    for want in sorted(wants, key=lambda item: (item.agent, item.rel, item.store, str(item.source))):
        first = kept.setdefault((want.agent, want.rel), want)
        if first is not want and (_identity(first) != _identity(want) or _identity(first)[1] is None):
            conflicts[want.dest] = "two sources write different content here"
    paths: dict[str, set[str]] = {}
    for agent, rel in kept:
        paths.setdefault(agent, set()).add(rel)
    for agent in memory_agents:
        if ts.MEMORY_FILE in paths.get(agent, ()):
            conflicts[meta.home_of(dest, agent) / ts.MEMORY_FILE] = "memory entries are written here"
        paths.setdefault(agent, set()).add(ts.MEMORY_FILE)
    for agent, rels in paths.items():
        for rel, reason in _shape_conflicts(rels).items():
            conflicts[meta.home_of(dest, agent) / rel] = reason
    return list(kept.values()), [f"conflict: {path} ({reason})" for path, reason in sorted(conflicts.items())]


def _skill_wants(prev_skills, homes: dict[str, Path], smap, dest: Path, errors: list[str]) -> tuple[list[Want], dict[tuple[str, str], set[str]]]:
    """The files of each learned skill an agent owns, and per ``(agent, skill directory)`` the paths it holds."""
    store = ts._verdict(smap.stores, ts.LEARNED_DIR, False).name
    wants: list[Want] = []
    held: dict[tuple[str, str], set[str]] = {}
    for (home_name, skill_id), item in sorted(prev_skills.items()):
        owner = item.get("owner")
        if owner in (None, ts.DROP) or home_name not in homes:
            continue
        skill_rel = f"{ts.LEARNED_DIR}/{skill_id}"
        for rel, path, info in ts._walk(homes[home_name] / skill_rel, skill_rel):
            if info is None or not (stat.S_ISREG(info.st_mode) or stat.S_ISLNK(info.st_mode)):
                errors.append(f"{home_name}/{rel} cannot be carried: it could not be examined or is no file or link")
                continue
            wants.append(Want(store, owner, rel, path, info, meta.home_of(dest, owner)))
            held.setdefault((owner, skill_rel), set()).add(rel)
    return wants, held


def _memory_plan(prev_memories, homes: dict[str, Path]) -> tuple[dict[str, list[str]], dict[str, set[str]]]:
    """``({agent: entries to append, in order}, {agent: ids it owns})``: source homes by name, then file order.

    An entry the review drops goes nowhere. A source that cannot be read gives no entries here: the review
    check has already refused such a home.
    """
    appended: dict[str, list[str]] = {}
    owned: dict[str, set[str]] = {}
    for (_home, entry_id), item in prev_memories.items():
        if item.get("owner") not in (None, ts.DROP):
            owned.setdefault(item["owner"], set()).add(entry_id)
    for name, home in homes.items():
        for entry in _entries_in_order(home):
            owner = prev_memories.get((name, ts._item_id(entry)), {}).get("owner")
            if owner not in (None, ts.DROP):
                appended.setdefault(owner, []).append(entry)
    return appended, owned


def _entries_in_order(home: Path) -> list[str]:
    """A home's memory entries in file order (nothing when the file cannot be read: the scan already said so)."""
    try:
        raw = None if ts._linked(home, ts.MEMORY_FILE) else ts._regular_bytes(home / ts.MEMORY_FILE)
        return ts.memory_entries(raw) if raw is not None else []
    except (OSError, UnicodeDecodeError):
        return []


def prepare(source: Path, work: Path, dest: Path, sources, errors: list[str], strict_homes: bool) -> Prepared | None:
    """Run every refusal that needs no plan, and gather what each rule carries; None (with ``errors``) on a refusal.

    With ``strict_homes`` a new home that a write needs but does not exist is a refusal (``apply``); without
    it, it is listed (``reconcile``).
    """
    source, work, dest = (path.expanduser().resolve() for path in (source, work, dest))
    ts.check_paths(source, work, dest, errors)
    _check_destination(source, work, dest, errors)
    smap = ts.load_map(sources or team.default_sources(), errors)
    if errors or smap is None:
        return None
    review_path = work / ts.REVIEW_FILE
    if not review_path.is_file():
        errors.append(f"the review file is missing: {review_path}; {REVIEW_MISSING_HINT}")
        return None
    previous = ts.read_review(review_path, smap.roster, errors)
    if errors:
        return None

    warnings: list[str] = []
    homes = ts._homes_of(source, warnings)
    current, incomplete = ts.collect_review(homes, smap, warnings)
    errors.extend(_review_refusals(current, previous, incomplete))
    if errors:
        return None
    wants: list[Want] = []
    digests: dict[tuple[str, str], str | None] = {}
    for name, home in homes.items():
        wants.extend(_store_wants(smap, name, home, dest, errors, digests))
    errors.extend(_dry_run_refusals(work / ts.REPORT_FILE, source, digests))
    skill_wants, skills = _skill_wants(previous["skills"], homes, smap, dest, errors)
    memory, owned = _memory_plan(previous["memories"], homes)
    seeded = {want.store for want in wants if want.seed}
    missing_seeds = [f"{store.name} (from {store.source})" for store in smap.stores if store.rule == ts.SEED and store.name not in seeded]
    if strict_homes:
        errors.extend(f"the seed store {entry} has nothing to seed: its source file is missing" for entry in missing_seeds)
    if errors:
        return None

    wants.extend(skill_wants)
    needed = {want.agent for want in wants if not want.seed} | set(memory) | {agent for agent, _dir in skills}
    seeds = {want.agent for want in wants if want.seed}
    states = {agent: _home_state(dest, agent) for agent in needed | seeds}
    present = {agent for agent, state in states.items() if state == HOME_OK}
    skipped = sorted(seeds - present)
    missing = sorted(needed - present)
    if strict_homes:
        if seeds and not (seeds & present):
            errors.append("no agent home exists under --to to seed")
        errors.extend(_home_refusal(dest, agent, states[agent]) for agent in missing)
    if errors:
        return None
    wants, conflicts = _namespace([want for want in wants if want.agent in present], set(memory) & present, dest)
    if conflicts:
        errors.extend(conflicts)
        return None
    ids = {entry_id for _home, entry_id in previous["memories"]}
    return Prepared(smap, source, work, dest, homes, wants, memory, skills, owned, ids, skipped, missing, missing_seeds, warnings)


# --- the plan ----------------------------------------------------------------------------------------


def _file_step(want: Want) -> Step:
    """What a carried file does at its destination: create, skip when identical, or conflict (never overwrite)."""
    def step(action: str, checksum: str | None = None, reason: str | None = None) -> Step:
        return Step(want.dest, action, want.store, str(want.source), checksum, want, reason=reason)

    state, info = _probe(want.home, want.rel)
    try:
        checksum = _source_sha(want)
    except OSError:
        return step(CONFLICT, reason="the source cannot be read")
    if state == ABSENT:
        return step(CREATE, checksum)
    try:
        if stat.S_ISLNK(want.info.st_mode):
            same = state == LINK and os.readlink(want.dest) == os.readlink(want.source)
            return step(SKIP, checksum) if same else step(CONFLICT, checksum, "differs" if state == LINK else state)
        if state != FILE:
            return step(CONFLICT, checksum, state)
        if info.st_size == want.info.st_size and _file_sha(want.dest) == checksum:
            return step(SKIP, checksum)
    except OSError:
        return step(CONFLICT, checksum, "the destination cannot be read")
    if want.seed and info.st_size == 0:
        return step(CREATE, checksum, REPLACE_EMPTY)
    return step(CONFLICT, checksum, "differs")


def _memory_step(agent: str, home: Path, entries: list[str]) -> Step:
    """The append of an agent's entries to its ``MEMORY.md``: only those not already in it, in the runtime's format."""
    path = home / ts.MEMORY_FILE
    source = f"{len(entries)} entries"
    state, _info = _probe(home, ts.MEMORY_FILE)
    if state not in (ABSENT, FILE):
        return Step(path, CONFLICT, "memories", source, None, reason=state, home=home)
    base, existing = None, []
    if state == FILE:
        try:
            with _open_nofollow(path) as handle:
                base = handle.read()
            existing = ts.memory_entries(base)
        except (OSError, UnicodeDecodeError):
            return Step(path, CONFLICT, "memories", source, None, reason="unreadable", home=home)
    present = set(existing)
    new = [entry for entry in dict.fromkeys(entries) if entry not in present]
    if not new:
        return Step(path, SKIP, "memories", source, None, home=home)
    text = ts.MEMORY_DELIMITER.join([*existing, *new])
    checksum = hashlib.sha256(text.encode("utf-8")).hexdigest()
    return Step(path, APPEND if state == FILE else CREATE, "memories", source, checksum, text=text, base=base, home=home)


def _extra_steps(prep: Prepared) -> list[Step]:
    """A conflict for each file at a destination skill directory that the skill does not hold."""
    return [
        Step(meta.home_of(prep.dest, agent) / rel, CONFLICT, "learned skills", None, None, reason="extra file", home=meta.home_of(prep.dest, agent))
        for agent, rels in _extra_files(prep).items()
        for rel in rels
    ]


def plan(prep: Prepared) -> list[Step]:
    """Every write the run would make, in a stable order, each already judged against what lies at its destination."""
    steps = [_file_step(want) for want in sorted(prep.wants, key=lambda want: (want.agent, want.store, want.rel))]
    steps.extend(_extra_steps(prep))
    steps.extend(_memory_step(agent, meta.home_of(prep.dest, agent), entries) for agent, entries in sorted(prep.memory.items()))
    return steps


# --- writing -----------------------------------------------------------------------------------------


def _make_dirs(home: Path, rel_parent: str) -> None:
    """Make the directories of ``rel_parent`` below an existing home; a link or file in the way is an error."""
    path = home
    for part in filter(None, rel_parent.split("/")):
        path = path / part
        try:
            os.mkdir(path)
        except FileExistsError:
            if path.is_symlink() or not path.is_dir():
                raise ApplyError(f"{path} is not a directory") from None


def _place(temp: str, dest: Path, replace: bool) -> None:
    """Put a finished temporary file at ``dest``: by a hard link, which fails when the name exists, or a replace."""
    if replace:
        os.replace(temp, dest)
        return
    try:
        os.link(temp, dest)
    except FileExistsError:
        raise ApplyError(f"{dest} appeared since the plan") from None


def _write_want(step: Step) -> None:
    """Create a file or link a want carries; a regular file is copied through a temporary file in its directory."""
    want = step.want
    dest = want.dest
    _make_dirs(want.home, want.rel.rpartition("/")[0])
    if stat.S_ISLNK(want.info.st_mode):
        try:
            os.symlink(os.readlink(want.source), dest)
        except FileExistsError:
            raise ApplyError(f"{dest} appeared since the plan") from None
        return
    replace = step.reason == REPLACE_EMPTY
    if replace:
        state, info = _probe(want.home, want.rel)
        if state != FILE or info.st_size != 0:
            raise ApplyError(f"{dest} is no longer empty")
    fd, temp = tempfile.mkstemp(dir=dest.parent, prefix=f".{dest.name}.", suffix=".tmp")
    try:
        with os.fdopen(fd, "wb") as out, _open_nofollow(want.source) as handle:
            shutil.copyfileobj(handle, out, ts.DIGEST_BLOCK_BYTES)
            if out.tell() != want.info.st_size:
                raise ApplyError(f"{want.source} changed while it was copied")
            out.flush()
            os.fchmod(out.fileno(), stat.S_IMODE(want.info.st_mode))
            os.fsync(out.fileno())
        os.utime(temp, ns=(want.info.st_atime_ns, want.info.st_mtime_ns))
        _place(temp, dest, replace)
    finally:
        Path(temp).unlink(missing_ok=True)


def _new_file_mode() -> int:
    """The mode the runtime gives a memory file it creates: what ``open(path, "w")`` would (``0o666`` minus the umask)."""
    current = os.umask(0o077)
    os.umask(current)
    return 0o666 & ~current


def _write_memory(step: Step) -> None:
    """Write a memory file as the runtime does (its entries joined by the delimiter, UTF-8, no trailing newline),
    through a temporary file of the same directory; an existing file keeps its mode and must be as planned."""
    _make_dirs(step.home, ts.MEMORY_FILE.rpartition("/")[0])
    dest = step.path
    state, info = _probe(step.home, ts.MEMORY_FILE)
    if step.base is not None:
        if state != FILE or _read_all(dest) != step.base:
            raise ApplyError(f"{dest} changed since the plan")
    elif state != ABSENT:
        raise ApplyError(f"{dest} appeared since the plan")
    fd, temp = tempfile.mkstemp(dir=dest.parent, prefix=MEMORY_TEMP_PREFIX, suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as out:
            out.write(step.text)
            out.flush()
            os.fchmod(out.fileno(), stat.S_IMODE(info.st_mode) if info is not None else _new_file_mode())
            os.fsync(out.fileno())
        _place(temp, dest, step.base is not None)
    finally:
        Path(temp).unlink(missing_ok=True)


def _read_all(path: Path) -> bytes:
    with _open_nofollow(path) as handle:
        return handle.read()


def execute(steps: list[Step]) -> None:
    """Carry out every `create` and `append`; `skip` and `conflict` write nothing."""
    for step in steps:
        if step.action not in (CREATE, APPEND):
            continue
        try:
            if step.want is None:
                _write_memory(step)
            else:
                _write_want(step)
        except OSError as exc:
            raise ApplyError(f"{step.path} could not be written ({type(exc).__name__})") from exc


# --- reconcile ---------------------------------------------------------------------------------------


def _read_limits(home: Path) -> tuple[int, int, str | None]:
    """``(memory limit, user limit, why they were not read)`` from a home's ``config.yaml``.

    The file may be a link (installed homes link their configuration); it is only read, and only
    ``memory.memory_char_limit`` and ``memory.user_char_limit`` are used. A file that is absent or cannot be
    read or parsed gives the runtime's defaults and the reason; a readable file without the keys is the
    runtime's defaults too, with no reason.
    """
    defaults = (MEMORY_LIMIT_DEFAULT, USER_LIMIT_DEFAULT)
    try:
        with open(home / CONFIG_FILE, "rb") as handle:
            data = ts.yaml.safe_load(handle.read().decode("utf-8"))
    except FileNotFoundError:
        return (*defaults, "it is absent")
    except (OSError, UnicodeDecodeError, ts.yaml.YAMLError) as exc:
        return (*defaults, f"it cannot be read ({type(exc).__name__})")
    section = data.get("memory", {}) if isinstance(data, dict) else None
    if not isinstance(section, dict):
        return (*defaults, "its `memory` section is not a mapping")
    try:
        return int(section.get("memory_char_limit", MEMORY_LIMIT_DEFAULT)), int(section.get("user_char_limit", USER_LIMIT_DEFAULT)), None
    except (TypeError, ValueError):
        return (*defaults, "a character limit in it is not a number")


def _extra_files(prep: Prepared) -> dict[str, list[str]]:
    """``{agent: paths}`` of files inside a migrated learned-skill directory of a new home that the skill does not hold."""
    extras: dict[str, list[str]] = {}
    for (agent, skill_rel), held in sorted(prep.skills.items()):
        home = meta.home_of(prep.dest, agent)
        state, _info = _probe(home, skill_rel)
        if state != DIR:
            continue
        for rel, _path, info in ts._walk(home / skill_rel, skill_rel):
            if info is None or rel not in held:
                extras.setdefault(agent, []).append(rel)
    return extras


def _store_check(store: str, agent: str, wants: list[Want], unexpected: list[str]) -> dict[str, Any]:
    """One carried store of one agent: checksum, files and bytes on each side, the files that differ or are
    missing, and the paths in it that the source does not hold."""
    present, missing = [], []
    for want in wants:
        state, info = _probe(want.home, want.rel)
        (present if state in (FILE, LINK) else missing).append((want, state, info))
    source_entries = [(want.rel, want.source, want.info) for want in wants]
    dest_entries = [(want.rel, want.dest, info) for want, _state, info in present]
    source_sha = ts.digest(source_entries)
    dest_sha = ts.digest(dest_entries) if not missing else None
    same = not missing and source_sha is not None and source_sha == dest_sha
    match = same and not unexpected
    differing = [] if same else [want.rel for want, state, _info in present if _dest_sha(state, want.dest) != _safe_source_sha(want)]
    return {
        "store": store,
        "agent": agent,
        "match": match,
        "source": {**{k: v for k, v in ts.measure(source_entries).items() if k != "unreadable"}, "sha256": source_sha},
        "destination": {**{k: v for k, v in ts.measure(dest_entries).items() if k != "unreadable"}, "sha256": dest_sha},
        "mismatched": sorted(differing),
        "missing": sorted(want.rel for want, _state, _info in missing),
        "unexpected": sorted(unexpected),
    }


def _memory_checks(prep: Prepared, limits: dict[str, tuple[int, int, str | None]]) -> tuple[dict[str, Any], list[str]]:
    """Each source entry in exactly the ``MEMORY.md`` of an owner of it (ids only), the counts and the limit warnings.

    An entry text two sources share has one id: it is expected wherever any of their lines assigns it, and
    misplaced only where none does (a line that drops it assigns it nowhere).
    """
    per_agent: dict[str, Any] = {}
    warnings: list[str] = []
    for agent in sorted(prep.smap.roster):
        home = meta.home_of(prep.dest, agent)
        expected = prep.owned.get(agent, set())
        if agent not in limits:
            if expected:
                per_agent[agent] = {"home": False, "expected": len(expected), "missing": sorted(expected), "misplaced": []}
            continue
        entries = _dest_entries(home, ts.MEMORY_FILE)
        ids = {ts._item_id(entry) for entry in entries or []}
        memory_limit, _user_limit, why = limits[agent]
        row = {
            "home": True,
            "expected": len(expected),
            "missing": sorted(expected - ids),
            "misplaced": sorted((ids & prep.ids) - expected),
            "entries": len(entries or []),
            "chars": len(ts.MEMORY_DELIMITER.join(entries or [])),
            "limit": memory_limit,
            "limit_read": why is None,
        }
        if row["chars"] > row["limit"]:
            warnings.append(f"{agent}: MEMORY.md holds {row['chars']} characters, over its limit of {row['limit']}")
        if expected or entries is not None or row["misplaced"]:
            per_agent[agent] = row
    return per_agent, warnings


def _user_checks(prep: Prepared, limits: dict[str, tuple[int, int, str | None]]) -> tuple[dict[str, Any], list[str]]:
    """The size of each seeded ``USER.md`` against the home's limit; over it is a warning."""
    users: dict[str, Any] = {}
    warnings: list[str] = []
    for agent in ts._seed_targets(prep.smap):
        entries = _dest_entries(meta.home_of(prep.dest, agent), USER_FILE) if agent in limits else None
        if entries is None:
            continue
        _memory_limit, user_limit, why = limits[agent]
        row = {"entries": len(entries), "chars": len(ts.MEMORY_DELIMITER.join(entries)), "limit": user_limit, "limit_read": why is None}
        if row["chars"] > row["limit"]:
            warnings.append(f"{agent}: USER.md holds {row['chars']} characters, over its limit of {row['limit']}")
        users[agent] = row
    return users, warnings


def reconcile(prep: Prepared) -> dict[str, Any]:
    """Compare the old homes with the new ones as they are now; the report says whether everything reconciles."""
    groups: dict[tuple[str, str], list[Want]] = {}
    for want in prep.wants:
        groups.setdefault((want.store, want.agent), []).append(want)
    extras = _extra_files(prep)
    skill_store = ts._verdict(prep.smap.stores, ts.LEARNED_DIR, False).name
    for agent in extras:
        groups.setdefault((skill_store, agent), [])
    stores = [
        _store_check(store, agent, wants, extras.get(agent, []) if store == skill_store else [])
        for (store, agent), wants in sorted(groups.items())
    ]
    limits = {
        agent: _read_limits(meta.home_of(prep.dest, agent))
        for agent in sorted(prep.smap.roster)
        if _home_state(prep.dest, agent) == HOME_OK
    }
    memories, memory_warnings = _memory_checks(prep, limits)
    users, user_warnings = _user_checks(prep, limits)
    unread = [
        f"{agent}: the character limits were not read from config.yaml ({why}); the defaults {MEMORY_LIMIT_DEFAULT} and {USER_LIMIT_DEFAULT} are used"
        for agent, (_memory, _user, why) in limits.items()
        if why is not None and (agent in memories or agent in users)
    ]
    bad_stores = [row for row in stores if not row["match"]]
    missing = sum(len(row["missing"]) for row in memories.values())
    misplaced = sum(len(row["misplaced"]) for row in memories.values())
    ok = not bad_stores and not missing and not misplaced and not prep.missing_homes and not prep.missing_seeds
    return {
        "from": str(prep.source),
        "to": str(prep.dest),
        "work": str(prep.work),
        "ok": ok,
        "stores": stores,
        "memories": memories,
        "user_profiles": users,
        "skipped_agents": prep.skipped_agents,
        "missing_homes": prep.missing_homes,
        "missing_seeds": prep.missing_seeds,
        "warnings": [*prep.warnings, *unread, *memory_warnings, *user_warnings],
    }


# --- running -----------------------------------------------------------------------------------------


def apply(source: Path, work: Path, dest: Path, sources=None) -> Outcome:
    """Refuse or carry the reviewed state into the new homes, then reconcile. Nothing is written on a refusal."""
    errors: list[str] = []
    prep = prepare(source, work, dest, sources, errors, strict_homes=True)
    if prep is None:
        return Outcome(errors, None, False)
    steps = plan(prep)
    conflicts = [step for step in steps if step.action == CONFLICT]
    if conflicts:
        errors.extend(f"conflict: {step.path} ({step.reason})" for step in conflicts)
        return Outcome(errors, None, False)
    if (problem := _preflight_work(prep.work)) is not None:
        return Outcome([f"{problem}; nothing was written under --to"], None, False)
    counts = {action: sum(1 for step in steps if step.action == action) for action in (CREATE, APPEND, SKIP)}
    try:
        execute(steps)
    except ApplyError as exc:
        return Outcome([f"the run stopped, nothing already written is removed: {exc}"], None, False)
    try:
        report = reconcile(prep)
    except OSError as exc:
        return Outcome([f"apply finished its writes ({counts_text(counts)}) but the reconcile could not read what it needs: {exc}"], None, False)
    report["plan"] = {**counts, "steps": len(steps)}
    return Outcome([], report, report["ok"])


def counts_text(counts: dict[str, int]) -> str:
    """The plan's counts as one line: what was created, appended to, and already in place."""
    return f"{counts[CREATE]} created, {counts[APPEND]} appended, {counts[SKIP]} already in place"


def _preflight_work(work: Path) -> str | None:
    """Whether the working directory takes a file (it is made if absent), asked before the first write under
    ``--to`` so that the report can be written when the writes have landed; the reason when it does not."""
    try:
        work.mkdir(mode=WORK_DIR_MODE, exist_ok=True)
        descriptor, probe = tempfile.mkstemp(dir=work, prefix=".preflight.")
        os.close(descriptor)
        os.unlink(probe)
    except OSError as exc:
        return f"--work cannot be written ({type(exc).__name__}: {exc.strerror or exc})"
    return None


def reconcile_only(source: Path, work: Path, dest: Path, sources=None) -> Outcome:
    """Compare the old homes with the new ones without writing anything."""
    errors: list[str] = []
    prep = prepare(source, work, dest, sources, errors, strict_homes=False)
    if prep is None:
        return Outcome(errors, None, False)
    report = reconcile(prep)
    report["plan"] = None
    return Outcome([], report, report["ok"])


def write_report(work: Path, outcome: Outcome) -> Path:
    """Write ``reconcile.json`` into the working directory (the one file a reconcile writes)."""
    work = work.expanduser().resolve()
    path = work / RECONCILE_FILE
    if (problem := ts._work_dir_problem(work)) is not None:
        raise ts.OutputError(problem)
    if (found := ts._work_file_problem(path)) is not None:
        raise ts.OutputError(f"{RECONCILE_FILE} {found}")
    work.mkdir(mode=WORK_DIR_MODE, exist_ok=True)
    ts._write_private(path, json.dumps(outcome.report, indent=2, ensure_ascii=False) + "\n")
    return path


def summary_lines(report: dict[str, Any], path: Path) -> list[str]:
    """What the command prints: counts and paths, never the text of a memory entry or a file."""
    stores = report["stores"]
    memories = report["memories"].values()
    lines = []
    if report["plan"] is not None:
        plan_counts = report["plan"]
        lines.append(f"apply: {counts_text(plan_counts)}")
    lines.append(f"to:        {report['to']}")
    lines.append(
        f"stores:    {len(stores)} carried, {sum(1 for row in stores if not row['match'])} not matching, "
        f"{sum(len(row['unexpected']) for row in stores)} unexpected files in skills"
    )
    lines.append(
        f"memories:  {sum(row['expected'] for row in memories)} expected, "
        f"{sum(len(row['missing']) for row in memories)} missing, {sum(len(row['misplaced']) for row in memories)} misplaced"
    )
    lines.append(f"seeded:    {len(report['user_profiles'])} USER.md; skipped agents: {', '.join(report['skipped_agents']) or 'none'}")
    if report["missing_homes"]:
        lines.append(f"missing homes: {', '.join(report['missing_homes'])}")
    if report["missing_seeds"]:
        lines.append(f"seeds with no source file: {', '.join(report['missing_seeds'])}")
    lines.append(f"warnings:  {len(report['warnings'])}")
    lines.append(f"reconciles: {'yes' if report['ok'] else 'NO'}")
    lines.append(f"reconcile report: {path}")
    return lines
