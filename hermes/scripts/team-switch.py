#!/usr/bin/env python3
"""team-switch — run the switch to the agent team's homes, and undo it (runbook: ``hermes/agents/switch.md``).

This script exists only for the switch, and #917 removes it.

Everything derives from HOME, so that a rehearsal runs it with HOME set to a copy: the Hermes root
(``~/.hermes``), the working directory (``~/.hermes-switch``, 0700), the public checkout this script lies in
(the one ``~/.config/hermes`` resolves into) and the overlay checkout, both of which must lie under HOME.

  team-switch.py check      what would block the switch; fetches, and records what ``switch`` will merge
  team-switch.py export     a readable, redacted copy of every old home's sessions (the gateway may run)
  team-switch.py switch     with the gateway held down: fast-forward, move the old homes out, install, migrate
  team-switch.py rollback   with the gateway held down: the old homes, the root's files and the commits back
  team-switch.py status     where each home is and what the working directory holds

``switch`` records the names of the homes under ``profiles/`` before it moves the first. While a switch is
under way, a home of another name is a new one, and a recorded name is the old home only while
``~/.hermes-switch/homes/`` does not hold it. Each step of ``switch`` and ``rollback`` is decided from what is
on disk, so a rerun after a failure continues. No user data is deleted: what a rerun or a rollback displaces
goes to ``~/.hermes-switch/returned/<timestamp>/``. No process is signalled and launchctl is never called.
The only network use of its own is the ``git fetch`` of ``check``: ``switch`` merges the commits ``check``
recorded.

The launcher's hold keeps only the LaunchAgent down: a Hermes client left open can start a gateway of its own.
``switch`` and ``rollback`` therefore hold the runtime's own reservation of the root (a flock on
``gateway.lock``) from right after the gateway is found down until their last step, and that file is never
copied, restored, moved or replaced.

Exit status: 0 done, 1 a refusal, a failed step or a blocking finding, 2 usage.

Run on ``hermes-python``.
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import os
import re
import shutil
import sqlite3
import stat
import subprocess
import sys
import tempfile
import time
from contextlib import closing, contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable, Iterator, NamedTuple
from urllib.parse import quote

# The checkout is fast-forwarded and detached under this process: no bytecode is left beside its sources.
sys.dont_write_bytecode = True


def _load_sibling(name: str, filename: str):
    if name not in sys.modules:
        spec = importlib.util.spec_from_file_location(name, Path(__file__).resolve().parent / filename)
        module = importlib.util.module_from_spec(spec)
        sys.modules[name] = module
        spec.loader.exec_module(module)
    return sys.modules[name]


source_tree = _load_sibling("hermes_source_tree", "source_tree.py")

ROOT_DIR = ".hermes"
WORK_DIR = ".hermes-switch"
WORK_DIR_MODE = 0o700
CONFIG_LINK = ".config/hermes"
HOLD_FILE = ".local/state/hermes/ai.hermes.multiplex.hold"
LAUNCHER_PROGRAM = "hermes/launchd/bin/hermes-gateway-multiplex"
START_COMMAND = "~/.config/hermes/launchd/gateway-launchctl.sh start"

# The words of hermes/installed-tree, which are also the trees' directory names under hermes/.
TREE_FILE = "hermes/installed-tree"
OLD_TREE, NEW_TREE = "profiles", "agents"
BRANCH = "main"
UPSTREAM = "origin/main"
# The one opt-out file the team installer links into every home it makes.
OPT_OUT = ".no-bundled-skills"
# The agent that is the root home itself.
ROOT_AGENT = "default"

STATE_DB = "state.db"
DB_SIDECARS = ("-wal", "-shm")
# The runtime's lock, whose inode must stay, and the other files of a running gateway.
LOCK_FILE = "gateway.lock"
GATEWAY_FILES = (LOCK_FILE, "gateway.pid", "gateway.sock")
# Top-level entries of the root that are not copied: homes, what is big or can be rebuilt, and GATEWAY_FILES.
ROOT_COPY_EXCLUDED = frozenset(
    {"profiles", "local", "installs", "backups", "cache", "tools", "node", "chrome-agent", "chrome-debug", "bootstrap-cache", "logs", *GATEWAY_FILES}
)
# The purpose the reservation records: maintenance, which the runtime never takes for a running gateway.
LOCK_PURPOSE = "team switch"
# Command-line parts of the Desktop app and of the terminal UI's Node process.
CLIENT_MARKS = {"Desktop app": ("/Hermes.app/Contents/MacOS/",), "terminal UI": ("ui-tui/dist/entry.js", "tui_dist/entry.js")}
# What a rollback puts back from the copy of the root: the databases with their sidecars, and these.
RESTORED_DATABASES = (STATE_DB, "shared-state.db", "kanban.db")
RESTORED_ENTRIES = ("sessions", "webhook_subscriptions.json", "channel_directory.json", "bot_relay", "gateway", "processes.json")
KEPT_ENTRIES = "auth.json, shared, webapp, gateway-connections*.json and plugin-data"
CLONE_BATCH = 200

# Variables that would point a child elsewhere than HOME's: what the installers, the workspace skeleton and the
# runtime's helpers choose a root, profile, configuration, checkout or repository by.
UNSET_ENV = (
    "HERMES_HOME", "HERMES_HOME_ROOT", "HERMES_DIR", "HERMES_PROFILE", "HERMES_ASSISTANT_HOME", "HERMES_LOCAL",
    "XDG_CONFIG_HOME", "WORKSPACES_ROOT", "WORKSPACES_LAYOUT", "DOTCONFIG", "PRIVATE_DOTCONFIG",
    "GIT_DIR", "GIT_WORK_TREE", "GIT_COMMON_DIR", "GIT_INDEX_FILE",
)
# Seconds ``check`` gives each checkout's fetch.
FETCH_TIMEOUT = 60
# Programs that run a script, as ``ps`` names them.
INTERPRETER = re.compile(r"(ba|z|da|k)?sh|env|[Pp]ython[\d.]*")

REVIEW_FILE = "review.yaml"
REPORT_FILE = "report.json"
RECONCILE_FILE = "reconcile.json"
DROP = "drop"
# team-state-migrate.py's status for new homes that do not reconcile with the old state.
EXIT_MISMATCH = 3
SKILL_FILE = "SKILL.md"
# Finder writes it into any directory a person opens.
IGNORED_FILE = ".DS_Store"
INSTALL_MARKERS = ("WARN", "ERROR", "SKIP")
# Steps that change nothing, so a failure there leaves the machine as it was.
READ_ONLY_STEPS = ("down", "record")

OK, BLOCK, NOTE = "OK", "BLOCK", "NOTE"


class SwitchError(Exception):
    """A refusal or a failed step, said to the person as it is."""


class Checkout(NamedTuple):
    name: str
    path: Path


class Paths(NamedTuple):
    """HOME and the two checkouts; every other path derives from HOME."""

    home: Path
    public: Path
    overlay: Path | None

    @property
    def root(self) -> Path:
        return self.home / ROOT_DIR

    @property
    def profiles(self) -> Path:
        return self.root / "profiles"

    @property
    def hold(self) -> Path:
        return self.home / HOLD_FILE

    @property
    def work(self) -> Path:
        return self.home / WORK_DIR

    @property
    def state(self) -> Path:
        return self.work / "state"

    @property
    def skills(self) -> Path:
        return self.work / "skills"

    @property
    def moved(self) -> Path:
        return self.work / "homes"

    @property
    def root_copy(self) -> Path:
        return self.work / "root"

    @property
    def revisions(self) -> Path:
        return self.work / "revisions.json"

    @property
    def targets(self) -> Path:
        return self.work / "targets.json"

    @property
    def returned(self) -> Path:
        return self.work / "returned"

    @property
    def exports(self) -> Path:
        return self.work / "exports"

    @property
    def log(self) -> Path:
        return self.work / "log"

    @property
    def journal(self) -> Path:
        return self.work / "journal.jsonl"

    @property
    def checkouts(self) -> list[Checkout]:
        overlay = [Checkout("overlay", self.overlay)] if self.overlay is not None else []
        return [Checkout("public", self.public), *overlay]


class Context(NamedTuple):
    """One invocation: its paths, the stamp that names its logs and displaced files, and each step's seconds."""

    paths: Paths
    stamp: str
    timings: list[tuple[str, float]]
    # The recorded homes a rollback found nowhere, noted before the installer makes empty ones of their names.
    lost: set[str]


class Finding(NamedTuple):
    level: str
    text: str


class ReviewItem(NamedTuple):
    kind: str
    home: str
    id: str
    owner: str | None
    checksum: str | None


def setup_paths() -> Paths:
    home = Path.home().resolve()
    public = Path(__file__).resolve().parents[2]
    if (home / CONFIG_LINK).resolve() != public / "hermes":
        raise SwitchError(f"{home / CONFIG_LINK} does not resolve into the checkout this script lies in ({public})")
    overlay = source_tree.overlay_root()
    overlay = overlay.resolve() if overlay is not None else None
    for checkout in (public, overlay):
        if checkout is not None and not checkout.is_relative_to(home):
            raise SwitchError(f"{checkout} lies outside HOME ({home}); a rehearsal works on its own clones")
    return Paths(home, public, overlay)


def refuse_links(paths: Paths) -> None:
    for path in (
        paths.root, paths.profiles, paths.work, paths.state, paths.skills, paths.moved, paths.root_copy, paths.revisions,
        paths.targets, paths.returned, paths.exports, paths.log, paths.journal,
    ):
        if path.is_symlink():
            raise SwitchError(f"{path} is a link; nothing is moved, copied or written through it")


def ensure_work(paths: Paths) -> None:
    paths.work.mkdir(mode=WORK_DIR_MODE, exist_ok=True)
    paths.work.chmod(WORK_DIR_MODE)


def new_context(paths: Paths) -> Context:
    return Context(paths, datetime.now().strftime("%Y%m%d-%H%M%S-%f"), [], set())


# --- commands of other programs ------------------------------------------------------------------------


def one_line(text: str) -> str:
    return "; ".join(line.strip() for line in text.splitlines() if line.strip())


def child_env(paths: Paths, **extra_env: str) -> dict[str, str]:
    env = {key: value for key, value in os.environ.items() if key not in UNSET_ENV}
    if paths.overlay is not None:
        env["PRIVATE_DOTCONFIG"] = env[source_tree.OVERLAY_ENV] = str(paths.overlay)
    return {**env, **extra_env}


def call(paths: Paths, argv: list, **extra_env: str) -> subprocess.CompletedProcess:
    try:
        return subprocess.run(
            [str(arg) for arg in argv], env=child_env(paths, **extra_env), stdin=subprocess.DEVNULL, capture_output=True, text=True,
            errors="replace", check=False,
        )
    except OSError as exc:
        raise SwitchError(f"{argv[0]} could not be run ({type(exc).__name__})") from exc


def git(paths: Paths, repo: Path, *args: str) -> str:
    proc = call(paths, ["git", "-C", repo, *args])
    if proc.returncode:
        raise SwitchError(f"git {' '.join(args)} failed in {repo}: {one_line(proc.stderr)}")
    return proc.stdout.strip()


def tool(paths: Paths, script: str, *args) -> subprocess.CompletedProcess:
    """A sibling script of the checkout as it is now, on ``hermes-python``."""
    return call(paths, [paths.public / "bin" / "hermes-python", paths.public / "hermes" / "scripts" / script, *args])


def write_log(ctx: Context, name: str, proc: subprocess.CompletedProcess) -> Path:
    ctx.paths.log.mkdir(mode=WORK_DIR_MODE, exist_ok=True)
    path = ctx.paths.log / f"{ctx.stamp}-{name}.log"
    path.write_text(proc.stdout + proc.stderr, encoding="utf-8")
    return path


def fetch(paths: Paths, repo: Path) -> None:
    """``git fetch origin`` that never asks for anything and gives up after ``FETCH_TIMEOUT``."""
    env = child_env(
        paths,
        GIT_TERMINAL_PROMPT="0",
        GIT_ASKPASS="",
        GIT_SSH_COMMAND=f"{os.environ.get('GIT_SSH_COMMAND') or 'ssh'} -o BatchMode=yes",
    )
    # A file, not a pipe: an ssh that outlives a killed git would keep a pipe, and the wait, open.
    with tempfile.TemporaryFile() as output:
        try:
            done = subprocess.run(
                ["git", "-C", str(repo), "fetch", "--quiet", "origin"], env=env, stdin=subprocess.DEVNULL, stdout=output,
                stderr=output, timeout=FETCH_TIMEOUT, check=False,
            )
        except subprocess.TimeoutExpired as exc:
            raise SwitchError(f"git fetch did not finish within {FETCH_TIMEOUT}s") from exc
        output.seek(0)
        if done.returncode:
            raise SwitchError(f"git fetch failed: {one_line(output.read().decode(errors='replace'))}")


def head_of(paths: Paths, repo: Path) -> str:
    return git(paths, repo, "rev-parse", "HEAD")


def fast_forwards(paths: Paths, repo: Path, revision: str) -> bool:
    return call(paths, ["git", "-C", repo, "merge-base", "--is-ancestor", "HEAD", revision]).returncode == 0


def branch_of(paths: Paths, repo: Path) -> str:
    return call(paths, ["git", "-C", repo, "symbolic-ref", "--short", "-q", "HEAD"]).stdout.strip()


def installed_tree(paths: Paths, revision: str) -> str:
    """The word of ``hermes/installed-tree`` at a revision of the public checkout; no file means the old tree."""
    proc = call(paths, ["git", "-C", paths.public, "show", f"{revision}:{TREE_FILE}"])
    return proc.stdout.strip() if proc.returncode == 0 else OLD_TREE


def team_agents(paths: Paths) -> list[str]:
    """The agents of the merged ownership table that have a home under ``profiles/``."""
    proc = tool(paths, "team-profile-meta.py", "--list")
    if proc.returncode:
        raise SwitchError(f"the ownership table cannot be read: {one_line(proc.stderr)}")
    return [name for name in proc.stdout.split() if name != ROOT_AGENT]


def blocked_packages(paths: Paths) -> list[str]:
    """``AGENT NAME`` for each third-party package a new configuration needs that is not in place in the root."""
    manifests = [paths.public / "hermes" / "scripts" / "external-plugins.json"]
    if paths.overlay is not None and (private := paths.overlay / "hermes" / "external-plugins.json").is_file():
        manifests.append(private)
    named = [arg for manifest in manifests for arg in ("--plugin-blocked", manifest)]
    proc = tool(paths, "team-profile-meta.py", *named, "--plugins-home", paths.root)
    if proc.returncode:
        raise SwitchError(f"the third-party packages cannot be checked: {one_line(proc.stderr)}")
    return proc.stdout.splitlines()


# --- homes ---------------------------------------------------------------------------------------------


def home_dirs(directory: Path) -> list[Path]:
    """The homes in a directory: its real, non-hidden child directories."""
    if directory.is_symlink() or not directory.is_dir():
        return []
    return sorted(path for path in directory.iterdir() if not path.name.startswith(".") and path.is_dir() and not path.is_symlink())


def names_of(homes: list[Path]) -> set[str]:
    return {home.name for home in homes}


def recorded_homes(paths: Paths) -> set[str] | None:
    """The homes that were there before the switch now under way, or None when none is.

    A switch is under way from its first move or fast-forward until a rollback has put the root back.
    """
    revisions = read_revisions(paths)
    if revisions is None or "restored" in revisions:
        return None
    if not home_dirs(paths.moved) and installed_tree(paths, "HEAD") != NEW_TREE:
        return None
    return set(revisions["homes"])


def old_homes(paths: Paths) -> list[Path]:
    """The old homes that are still under ``profiles/``."""
    recorded = recorded_homes(paths)
    moved = names_of(home_dirs(paths.moved))
    return [home for home in home_dirs(paths.profiles) if home.name not in moved and (recorded is None or home.name in recorded)]


def new_homes(paths: Paths) -> list[Path]:
    old = old_homes(paths)
    return [home for home in home_dirs(paths.profiles) if home not in old]


def home_lines(paths: Paths) -> list[str]:
    old = old_homes(paths)
    here = [f"  {home.name}: {paths.profiles} ({'old' if home in old else 'new'})" for home in home_dirs(paths.profiles)]
    return [*here, *(f"  {home.name}: {paths.moved} (old)" for home in home_dirs(paths.moved))]


def checkout_lines(paths: Paths) -> list[str]:
    return [
        f"  {checkout.name}: {checkout.path} at {head_of(paths, checkout.path)[:8]} ({branch_of(paths, checkout.path) or 'detached'})"
        for checkout in paths.checkouts
    ]


# --- is the gateway down -------------------------------------------------------------------------------


def gateway_pid(paths: Paths) -> int | None:
    """The pid ``gateway.pid`` names (a JSON record or a bare number), or None."""
    try:
        data = json.loads((paths.root / "gateway.pid").read_text(encoding="utf-8"))
    except (FileNotFoundError, ValueError):
        return None
    pid = data.get("pid") if isinstance(data, dict) else data
    return pid if type(pid) is int and pid > 0 else None


def is_alive(pid: int) -> bool:
    try:
        os.kill(pid, 0)  # signal 0 delivers nothing; it only asks whether the process exists
    except (ProcessLookupError, OverflowError):
        return False
    except PermissionError:
        pass
    return True


def database_holders(paths: Paths) -> list[tuple[int, str, str]]:
    """``(pid, command, path)`` of each open database of the root and ``state.db`` of the homes.

    Raises when lsof cannot say. It exits 1 both when it fails and when nobody holds a file, so it is also
    asked about a file this process holds open: an answer without it is no answer.
    """
    lsof = shutil.which("lsof") or shutil.which("lsof", path="/usr/sbin")
    if lsof is None:
        raise SwitchError("lsof not found: who has a database open cannot be checked")
    held = [paths.root / database for database in RESTORED_DATABASES]
    held.extend(home / STATE_DB for home in [*home_dirs(paths.profiles), *home_dirs(paths.moved)])
    files = [path for database in held for suffix in ("", *DB_SIDECARS) if (path := Path(f"{database}{suffix}")).is_file()]
    with tempfile.NamedTemporaryFile(dir=paths.work, prefix=".probe-") as probe:
        proc = call(paths, [lsof, "-w", "-Fpcn", "--", probe.name, *files])
    found: set[tuple[int, str, str]] = set()
    pid, command = 0, ""
    for line in proc.stdout.splitlines():
        field, value = line[:1], line[1:]
        if field == "p":
            pid = int(value)
        elif field == "c":
            command = value
        elif field == "n":
            found.add((pid, command, value))
    if os.getpid() not in {holder for holder, _command, _path in found}:
        raise SwitchError(f"lsof does not work, so who has a database open cannot be checked: {one_line(proc.stderr)}")
    return sorted(entry for entry in found if entry[0] != os.getpid())


def processes(paths: Paths) -> list[tuple[int, str, str]]:
    """``(pid, tty, command line)`` of every other process."""
    proc = call(paths, ["ps", "-axwwo", "pid=,tty=,command="])
    if proc.returncode:
        raise SwitchError(f"ps failed, so what is running cannot be checked: {one_line(proc.stderr)}")
    rows = ((line.split(None, 2) + ["", "", ""])[:3] for line in proc.stdout.splitlines())
    return [(int(pid), tty, command) for pid, tty, command in rows if pid.isdigit() and int(pid) != os.getpid()]


def surviving_runs(paths: Paths) -> list[tuple[int, Path]]:
    """``(pid, script)`` of each installer or migration still running, which a killed run leaves behind."""
    scripts = [checkout.path / "install.sh" for checkout in paths.checkouts]
    scripts.append(paths.public / "hermes" / "scripts" / "team-state-migrate.py")
    return [
        (pid, script)
        for pid, _tty, command in processes(paths)
        if command and INTERPRETER.fullmatch(Path(command.split()[0]).name)
        for script in scripts
        if str(script) in command
    ]


def down(paths: Paths) -> str:
    """Refuse unless the gateway is held down, nothing has a database open and no earlier run goes on."""
    problems = []
    if not paths.hold.is_file():
        problems.append(f"there is no hold file ({paths.hold}): stop the gateway with gateway-launchctl.sh stop")
    pid = gateway_pid(paths)
    if pid is not None and is_alive(pid):
        problems.append(f"gateway.pid names pid {pid}, which is alive")
    problems.extend(f"pid {holder} ({command}) has {path} open" for holder, command, path in database_holders(paths))
    problems.extend(f"pid {running} is still running {script}: wait for it to end" for running, script in surviving_runs(paths))
    if problems:
        raise SwitchError("the gateway is not down: " + "; ".join(problems))
    return "held, no gateway process, no database open, no earlier run"


def lock_holder(paths: Paths) -> str:
    """Who the root's lock record names; the record is only read."""
    try:
        pid = json.loads((paths.root / LOCK_FILE).read_text(encoding="utf-8"))["pid"]
    except (OSError, ValueError, KeyError, TypeError):
        return "a process its record does not name"
    return f"pid {pid}"


@contextmanager
def root_reservation(paths: Paths) -> Iterator[None]:
    """The runtime's own ownership of the root, so that no gateway can start on it meanwhile."""
    # Only ``switch`` and ``rollback`` need the runtime, which ``hermes-python`` puts on the path.
    try:
        from gateway.runtime_ownership import OwnershipConflict, exclusive_maintenance
    except ImportError as exc:
        raise SwitchError(f"the Hermes runtime cannot be imported ({exc}): run this on hermes-python") from exc
    try:
        with exclusive_maintenance([paths.root], purpose=LOCK_PURPOSE):
            yield
    except OwnershipConflict as exc:
        raise SwitchError(
            f"{lock_holder(paths)} owns {paths.root} ({LOCK_FILE}): close Hermes terminal UIs and the Desktop app, "
            "stop any gateway running there, and run this again"
        ) from exc


def hermes_clients(paths: Paths) -> list[tuple[int, str]]:
    """``(pid, kind)`` of the Hermes clients ``ps`` shows: the Desktop app, a terminal UI, or a CLI on a terminal."""
    found = []
    for pid, tty, command in processes(paths):
        kind = next((kind for kind, marks in CLIENT_MARKS.items() if any(mark in command for mark in marks)), None)
        if kind is None and not tty.startswith("?"):
            runs_hermes = "hermes_cli" in command or any(
                word == "hermes" or Path(word).parts[-2:] == ("bin", "hermes") for word in command.split()[:2]
            )
            if runs_hermes and " gateway run" not in command:
                kind = "CLI"
        if kind is not None:
            found.append((pid, kind))
    return found


# --- the review file and the edited skills -------------------------------------------------------------


def dry_run(paths: Paths, source: Path) -> list[str]:
    """The migration's dry run, which rewrites the review file and keeps the owners already filled in.

    Returns what it changed in an existing review file, one line an entry: it refreshes a skill's checksum,
    so an edit made after the review would otherwise be carried or dropped unseen.
    """

    def entries() -> dict[tuple[str, str, str], str | None]:
        return {(item.kind, item.home, item.id): item.checksum for item in review_items(paths)}

    before = entries() if (paths.state / REVIEW_FILE).is_file() else None
    proc = tool(paths, "team-state-migrate.py", "--from", source, "--work", paths.state, "--to", paths.root)
    if proc.returncode:
        raise SwitchError(f"the migration's dry run failed: {one_line(proc.stderr or proc.stdout)}")
    if before is None:
        return []
    after = entries()
    changes = [(key, "new") for key in after.keys() - before.keys()]
    changes.extend((key, "gone") for key in before.keys() - after.keys())
    changes.extend((key, "changed") for key in before.keys() & after.keys() if before[key] != after[key])
    return [f"{kind} entry {entry} of {home} is {change} since the review file was last written" for (kind, home, entry), change in sorted(changes)]


def review_source(paths: Paths) -> Path | None:
    """The directory holding all the old homes, or None: a dry run over only some would drop the others' owners."""
    old = old_homes(paths)
    if home_dirs(paths.moved):
        return None if old else paths.moved
    return paths.profiles if old and not new_homes(paths) else None


def scalar(text: str) -> object:
    """A value of the review file: JSON as the dry run writes it, else the text a person typed."""
    try:
        return json.loads(text)
    except ValueError:
        return text.strip()


def review_items(paths: Paths) -> list[ReviewItem]:
    """The items of the review file, laid out as the dry run writes it: one field per line."""
    try:
        text = (paths.state / REVIEW_FILE).read_text(encoding="utf-8")
    except FileNotFoundError:
        return []
    kind, rows = "", []
    for line in text.split("\n"):
        if line and line[0] not in " #":
            kind = line.partition(":")[0]
        elif line.startswith("  - "):
            rows.append((kind, {}))
            line = "    " + line[4:]
        if rows and line.startswith("    "):
            key, _sep, value = line[4:].partition(": ")
            rows[-1][1][key] = value
    try:
        return [
            ReviewItem(kind, *(scalar(fields[key]) for key in ("from", "id", "owner")), scalar(fields.get("checksum", "null")))
            for kind, fields in rows
        ]
    except KeyError as exc:
        raise SwitchError(f"{paths.state / REVIEW_FILE} is not as the dry run writes it: an entry has no {exc}") from exc


def unowned(paths: Paths) -> list[str]:
    return [f"{item.kind} entry {item.id} of {item.home}" for item in review_items(paths) if item.owner is None]


def same_file(source: Path, other: Path) -> bool:
    return other.is_file() and not other.is_symlink() and source.read_bytes() == other.read_bytes()


def edited_skills(paths: Paths) -> tuple[list[Path], list[str]]:
    """The files of the hand-edited skills (``<agent>/<skill...>/<file>``) and what is wrong with the others."""
    files, problems = [], []
    for directory, subdirs, names in os.walk(paths.skills):
        base = Path(directory)
        for name in [*names, *(name for name in subdirs if (base / name).is_symlink())]:
            path = base / name
            if name == IGNORED_FILE:
                continue
            rel = path.relative_to(paths.skills)
            if path.is_symlink() or not path.is_file():
                problems.append(f"{path} is not a regular file")
            elif not any((paths.skills.joinpath(*rel.parts[:end]) / SKILL_FILE).is_file() for end in range(2, len(rel.parts))):
                problems.append(f"{path} belongs to no skill: there is no {SKILL_FILE} under <agent>/<skill>/")
            else:
                files.append(rel)
    return sorted(files), sorted(problems)


def skill_collisions(paths: Paths, files: list[Path]) -> list[str]:
    """Edited skills that would meet, with other content, a skill the migration carries to the same place."""
    found = set()
    for item in review_items(paths):
        if item.kind != "skills" or item.owner in (None, DROP):
            continue
        prefix = (item.owner, *item.id.split("/"))
        home = paths.moved / item.home
        carried = (home if home.is_dir() else paths.profiles / item.home) / "skills" / "learned" / item.id
        for rel in files:
            if rel.parts[: len(prefix)] == prefix and not same_file(paths.skills / rel, carried.joinpath(*rel.parts[len(prefix) :])):
                found.add(
                    f"{paths.skills.joinpath(*prefix)} differs from the learned skill {item.id} of {item.home}, which the "
                    f"migration carries to the same place: mark that entry `{DROP}` in {paths.state / REVIEW_FILE}"
                )
    return sorted(found)


# --- check ---------------------------------------------------------------------------------------------


def check_guard(paths: Paths, switching: bool) -> list[Finding]:
    program = paths.public / LAUNCHER_PROGRAM
    if HOLD_FILE in program.read_text(encoding="utf-8"):
        return [Finding(OK, "the launcher's program checks the hold file")]
    return [Finding(BLOCK, f"{program} does not check the hold file, so a stop would end as a restart")]


def read_targets(paths: Paths) -> dict[str, str]:
    """``{checkout: sha}`` that ``check`` recorded for ``switch`` to merge; empty when there is none."""
    try:
        data = json.loads(paths.targets.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return {}
    except ValueError as exc:
        raise SwitchError(f"{paths.targets} cannot be read: run `check`") from exc
    if not isinstance(data, dict):
        raise SwitchError(f"{paths.targets} holds no commits: run `check`")
    return data


def upstream_problems(paths: Paths, repo: Path) -> list[str]:
    """What is wrong between a checkout and its origin, after a fetch."""
    problems = []
    try:
        fetch(paths, repo)
    except SwitchError as exc:
        problems.append(f"could not be fetched ({exc})")
    if not fast_forwards(paths, repo, UPSTREAM):
        problems.append(f"is not fast-forwardable to {UPSTREAM}")
    return problems


def target_problems(paths: Paths, repo: Path, target: str | None) -> list[str]:
    """What is wrong between a checkout and the commit recorded for it; nothing is fetched."""
    if target is None:
        return ["has no recorded target: run `check`"]
    if call(paths, ["git", "-C", repo, "cat-file", "-e", f"{target}^{{commit}}"]).returncode:
        return ["does not hold its recorded target: run `check`"]
    if not fast_forwards(paths, repo, target):
        return ["cannot fast-forward to its recorded target, which is stale: run `check`"]
    return []


def check_checkouts(paths: Paths, switching: bool) -> list[Finding]:
    targets = read_targets(paths) if switching else {}
    found = []
    for name, repo in paths.checkouts:
        problems = []
        if (branch := branch_of(paths, repo)) != BRANCH:
            problems.append(f"is not on {BRANCH} ({branch or 'detached'})")
        if git(paths, repo, "--no-optional-locks", "status", "--porcelain"):
            problems.append("is not clean")
        problems.extend(target_problems(paths, repo, targets.get(name)) if switching else upstream_problems(paths, repo))
        found.extend(Finding(BLOCK, f"the {name} checkout {problem}: {repo}") for problem in problems)
        if not problems:
            goal = "its recorded target" if switching else UPSTREAM
            found.append(Finding(OK, f"the {name} checkout is on {BRANCH}, clean, and fast-forwards to {goal}"))
    return found


def check_tree(paths: Paths, switching: bool) -> list[Finding]:
    if not switching:
        if installed_tree(paths, UPSTREAM) == NEW_TREE:
            return [Finding(OK, f"{UPSTREAM}:{TREE_FILE} says {NEW_TREE}")]
        return [Finding(NOTE, f"{UPSTREAM}:{TREE_FILE} does not say {NEW_TREE}: the switch pull requests are not merged")]
    target = read_targets(paths).get("public")
    if target is None or installed_tree(paths, target) == NEW_TREE:
        return []
    return [Finding(BLOCK, f"the recorded public target does not say {NEW_TREE} in {TREE_FILE}: run `check`")]


def check_device(paths: Paths, switching: bool) -> list[Finding]:
    if len({os.stat(path).st_dev for path in (paths.root, paths.profiles, paths.work)}) == 1:
        return [Finding(OK, "the root, its profiles and the working directory are on one device")]
    return [Finding(BLOCK, f"{paths.root}, {paths.profiles} and {paths.work} are not on one device: homes are moved by rename")]


def check_homes(paths: Paths, switching: bool) -> list[Finding]:
    found = [
        Finding(BLOCK, f"{path} is a link; a home is moved only as a directory")
        for path in sorted(paths.profiles.iterdir())
        if not path.name.startswith(".") and path.is_symlink() and path.is_dir()
    ]
    recorded = recorded_homes(paths)
    moved = names_of(home_dirs(paths.moved))
    if recorded is None:
        found.extend(
            Finding(BLOCK, f"{paths.moved / name} is already there, but no switch that moved it is under way") for name in sorted(moved)
        )
    else:
        lost = recorded - moved - names_of(home_dirs(paths.profiles))
        found.extend(Finding(BLOCK, f"a home recorded before the switch is nowhere: {name}") for name in sorted(lost))
    return found or [Finding(OK, f"{len(old_homes(paths))} old homes in {paths.profiles}, {len(moved)} moved out")]


def check_review(paths: Paths, switching: bool) -> list[Finding]:
    source = review_source(paths)
    if source is None:
        return [Finding(NOTE, "the migration's dry run was not run: the old homes are not all in one directory, or there are none")]
    changes = dry_run(paths, source)
    review = paths.state / REVIEW_FILE
    level, then = (BLOCK, "; look at it, then run `switch` again") if switching else (NOTE, "")
    found = [Finding(level, f"{change}{then}") for change in changes]
    missing = [Finding(BLOCK, f"no owner: {entry} (fill it in {review})") for entry in unowned(paths)]
    return [*found, *(missing or [Finding(OK, f"every entry of the migration has an owner ({review})")])]


def check_skills(paths: Paths, switching: bool) -> list[Finding]:
    files, problems = edited_skills(paths)
    if files:
        agents = team_agents(paths)
        problems.extend(
            f"{paths.skills / name}: {name} is not an agent of the table" for name in sorted({rel.parts[0] for rel in files} - set(agents))
        )
        problems.extend(skill_collisions(paths, files))
    return [Finding(BLOCK, problem) for problem in problems] or [Finding(OK, f"{len(files)} files of edited skills to place")]


def check_plugins(paths: Paths, switching: bool) -> list[Finding]:
    if not (paths.public / "hermes" / NEW_TREE).is_dir():
        return [Finding(NOTE, "third-party packages were not checked: the checkout does not hold the new configurations")]
    found = [Finding(BLOCK, f"a third-party package is not in place (agent, package): {line}") for line in blocked_packages(paths)]
    return found or [Finding(OK, "the third-party packages the new configurations need are in place")]


CHECKS = (check_guard, check_checkouts, check_tree, check_device, check_homes, check_review, check_skills, check_plugins)


def preconditions(paths: Paths, switching: bool) -> list[Finding]:
    """What would block the switch; ``switching`` also requires the switch to be merged."""
    found = []
    for check in CHECKS:
        try:
            found.extend(check(paths, switching))
        except (SwitchError, OSError) as exc:
            found.append(Finding(BLOCK, one_line(str(exc))))
    return found


def report_notes(paths: Paths) -> list[Finding]:
    """What the dry run's report says is still open in the old homes: counts and ids, never content."""
    try:
        report = json.loads((paths.state / REPORT_FILE).read_text(encoding="utf-8"))
    except FileNotFoundError:
        return []
    listed = (
        ("work in flight", [f"{row['home']} {row['kind']} {row['id']} ({row['status']})" for row in report["work_in_flight"]]),
        ("sends that ended unknown", [f"{row['home']} quote {row['quote']}" for row in report["unknown_sends"]]),
        ("unmapped entries", [f"{row['home']}/{row['path']}" for row in report["unmapped"]]),
    )
    return [Finding(NOTE, f"{what}: {len(rows)} ({', '.join(rows)})") for what, rows in listed if rows]


def holder_notes(paths: Paths) -> list[Finding]:
    try:
        holders = database_holders(paths)
    except SwitchError as exc:
        return [Finding(BLOCK, str(exc))]
    gateway = gateway_pid(paths)
    return [
        Finding(NOTE, f"pid {pid} ({command}) has a database open; it must be closed before the switch")
        for pid, command in sorted({(pid, command) for pid, command, _path in holders if pid != gateway})
    ]


def client_notes(paths: Paths) -> list[Finding]:
    return [
        Finding(NOTE, f"a Hermes client is running: pid {pid} ({kind}); close it before the stop")
        for pid, kind in hermes_clients(paths)
    ]


def record_targets(paths: Paths, blocked: bool) -> list[Finding]:
    """Record what ``switch`` will merge, once the origins hold the switch and nothing blocks."""
    if installed_tree(paths, UPSTREAM) != NEW_TREE:
        paths.targets.unlink(missing_ok=True)
        return []
    if blocked:
        return []
    targets = {name: git(paths, repo, "rev-parse", UPSTREAM) for name, repo in paths.checkouts}
    paths.targets.write_text(json.dumps(targets, indent=2) + "\n", encoding="utf-8")
    return [Finding(OK, f"the targets of the switch are recorded: {commits_text(targets)}")]


def cmd_check(paths: Paths) -> int:
    started = time.monotonic()
    ensure_work(paths)
    found = [*preconditions(paths, switching=False), *report_notes(paths), *holder_notes(paths), *client_notes(paths)]
    blocked = any(finding.level == BLOCK for finding in found)
    found.extend(record_targets(paths, blocked))
    found.append(Finding(NOTE, f"the checks took {time.monotonic() - started:.1f}s"))
    for finding in found:
        print(f"{finding.level} {finding.text}")
    return 1 if blocked else 0


# --- export --------------------------------------------------------------------------------------------


def front_matter(path: Path) -> dict:
    fields = {}
    for line in path.read_text(encoding="utf-8").split("\n")[1:]:
        if line == "---":
            break
        key, _sep, value = line.partition(": ")
        try:
            fields[key] = json.loads(value)
        except ValueError:
            fields[key] = value
    return fields


def session_date(started: object) -> str:
    try:
        return datetime.fromtimestamp(float(started), timezone.utc).strftime("%Y-%m-%d %H:%M")
    except (TypeError, ValueError, OverflowError, OSError):
        return ""


def index_text(name: str, sessions: list[tuple], written: list[Path]) -> str:
    """The list of an export, newest first. Titles come from the exported files, where they are redacted."""
    exported = {}
    for path in written:
        fields = front_matter(path)
        exported[str(fields.get("session_id"))] = (fields.get("title"), path.name)
    lines = [f"# Sessions of {name}", "", "| Date (UTC) | Title | Messages | File |", "| --- | --- | --- | --- |"]
    for session_id, started, messages in sessions:
        if str(session_id) not in exported:
            raise SwitchError(f"session {session_id} has no exported file")
        title, filename = exported[str(session_id)]
        shown = " ".join(str(title or "(untitled)").split()).replace("|", "\\|")
        lines.append(f"| {session_date(started)} | {shown} | {messages} | [open]({quote(filename)}) |")
    return "\n".join(lines) + "\n"


def replace_export(staging: Path, final: Path) -> None:
    previous = final.with_name(f"{final.name}.old")
    if previous.exists():
        shutil.rmtree(previous)
    if final.exists():
        final.rename(previous)
    staging.rename(final)
    if previous.exists():
        shutil.rmtree(previous)


def export_home(ctx: Context, name: str, home: Path, scratch: Path) -> int:
    """Export one home's sessions from a copy of its database; returns how many."""
    for suffix in ("", *DB_SIDECARS):
        (scratch / f"{STATE_DB}{suffix}").unlink(missing_ok=True)
    uri = f"file:{quote(str(home / STATE_DB))}?mode=ro"
    with closing(sqlite3.connect(uri, uri=True)) as source, closing(sqlite3.connect(scratch / STATE_DB)) as copy:
        source.backup(copy)
        # The runtime's bulk export takes ended sessions only; this changes the copy alone.
        with copy:
            copy.execute("UPDATE sessions SET ended_at = started_at WHERE ended_at IS NULL")
        sessions = copy.execute(
            "SELECT id, started_at, message_count FROM sessions WHERE message_count >= 1 ORDER BY started_at DESC"
        ).fetchall()
    staging = ctx.paths.exports / f"{name}.new"
    if staging.exists():
        shutil.rmtree(staging)
    staging.mkdir(mode=WORK_DIR_MODE)
    command = ["hermes", "sessions", "export", staging, "--format", "md", "--redact", "--min-messages", "1"]
    proc = call(ctx.paths, command, HERMES_HOME=str(scratch))
    log = write_log(ctx, f"export-{name}", proc)
    if proc.returncode:
        raise SwitchError(f"hermes sessions export exited {proc.returncode}; log: {log}")
    written = sorted(staging.glob("*.md"))
    if len(written) != len(sessions):
        raise SwitchError(f"{len(written)} files for {len(sessions)} sessions with messages; log: {log}")
    (staging / "index.md").write_text(index_text(name, sessions, written), encoding="utf-8")
    replace_export(staging, ctx.paths.exports / name)
    return len(sessions)


def cmd_export(paths: Paths) -> int:
    ensure_work(paths)
    ctx = new_context(paths)
    paths.exports.mkdir(mode=WORK_DIR_MODE, exist_ok=True)
    scratch = paths.exports / ".work"
    if scratch.exists():
        shutil.rmtree(scratch)
    scratch.mkdir(mode=WORK_DIR_MODE)
    homes = {home.name: home for home in [*old_homes(paths), *home_dirs(paths.moved)]}
    failed = False
    try:
        for name, home in sorted(homes.items()):
            if not (home / STATE_DB).is_file():
                print(f"NOTE {name}: no {STATE_DB}, nothing to export")
                continue
            try:
                count = export_home(ctx, name, home, scratch)
            except (SwitchError, OSError, sqlite3.Error, ValueError) as exc:
                print(f"team-switch: {name} was not exported: {exc}", file=sys.stderr)
                failed = True
            else:
                print(f"OK {name}: {count} sessions in {paths.exports / name}")
    finally:
        shutil.rmtree(scratch, ignore_errors=True)
    return 1 if failed else 0


# --- moving and copying --------------------------------------------------------------------------------


def set_aside(ctx: Context, path: Path, group: str) -> None:
    """Move what is displaced under ``returned/<stamp>/<group>/``; nothing there is overwritten."""
    target = ctx.paths.returned / ctx.stamp / group / path.name
    target.parent.mkdir(mode=WORK_DIR_MODE, parents=True, exist_ok=True)
    if os.path.lexists(target):
        raise SwitchError(f"{target} is already there")
    os.rename(path, target)


def clone_files(files: list[Path], directory: Path) -> None:
    """Copy files into a directory as APFS clones, keeping modes and times; a plain copy where that fails."""
    for start in range(0, len(files), CLONE_BATCH):
        batch = files[start : start + CLONE_BATCH]
        if subprocess.run(["/bin/cp", "-c", "-p", *map(str, batch), str(directory)], capture_output=True, check=False).returncode:
            for source in batch:
                (directory / source.name).unlink(missing_ok=True)
                shutil.copy2(source, directory / source.name)


def copy_into(source: Path, directory: Path) -> None:
    """Copy one entry into a directory under its own name: a link stays a link, sockets and pipes are left out."""
    target = directory / source.name
    mode = source.lstat().st_mode
    if stat.S_ISLNK(mode):
        os.symlink(os.readlink(source), target)
        shutil.copystat(source, target, follow_symlinks=False)
    elif stat.S_ISDIR(mode):
        target.mkdir(mode=WORK_DIR_MODE)
        files = []
        for child in sorted(source.iterdir()):
            if stat.S_ISREG(child.lstat().st_mode):
                files.append(child)
            else:
                copy_into(child, target)
        clone_files(files, target)
        shutil.copystat(source, target)
    elif stat.S_ISREG(mode):
        clone_files([source], directory)


# --- the recorded commits ------------------------------------------------------------------------------


def read_revisions(paths: Paths) -> dict | None:
    """``{"commits": {checkout: sha}, "homes": [name], "restored": stamp}``: what was there before the switch, and
    (the last) that a rollback has put the homes and the root's files back.
    """
    try:
        data = json.loads(paths.revisions.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return None
    except ValueError as exc:
        raise SwitchError(f"{paths.revisions} cannot be read") from exc
    if not isinstance(data, dict) or not isinstance(data.get("commits"), dict) or not isinstance(data.get("homes"), list):
        raise SwitchError(f"{paths.revisions} does not hold the commits and homes of before the switch")
    return data


def write_revisions(paths: Paths, data: dict) -> None:
    temp = paths.revisions.with_name(f".{paths.revisions.name}.tmp")
    temp.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    os.replace(temp, paths.revisions)


def commits_text(commits: dict[str, str]) -> str:
    return ", ".join(f"{name} {sha[:8]}" for name, sha in commits.items())


# --- the switch ----------------------------------------------------------------------------------------


def step_down(ctx: Context) -> str:
    return down(ctx.paths)


def step_preconditions(ctx: Context) -> str:
    found = preconditions(ctx.paths, switching=True)
    for finding in found:
        print(f"  {finding.level} {finding.text}")
    if blocked := sum(finding.level == BLOCK for finding in found):
        raise SwitchError(f"{blocked} blocking findings, listed above")
    return "nothing blocks"


def step_revisions(ctx: Context) -> str:
    """Record the commits and the homes before the switch, and set an earlier run's copy of the root aside.

    A switch under way keeps both. A public checkout that already holds the switch (a second switch after a
    rollback) keeps the commits recorded before it.
    """
    paths = ctx.paths
    previous = read_revisions(paths)
    if recorded_homes(paths) is not None:
        return f"kept: {commits_text(previous['commits'])}; homes {', '.join(previous['homes'])}"
    if home_dirs(paths.moved):
        raise SwitchError(f"{paths.moved} holds homes, but no switch that moved them is under way")
    switched = installed_tree(paths, "HEAD") == NEW_TREE
    if switched and previous is None:
        raise SwitchError(
            "the public checkout already holds the switch and no commits from before it are recorded, so a rollback "
            f"would have nothing to return to: check out the commit before the switch on {BRANCH} first"
        )
    if os.path.lexists(paths.root_copy):
        set_aside(ctx, paths.root_copy, "leftover")
    if previous is not None:
        leftover = paths.returned / ctx.stamp / "leftover"
        leftover.mkdir(mode=WORK_DIR_MODE, parents=True, exist_ok=True)
        shutil.copy2(paths.revisions, leftover / paths.revisions.name)
    commits = previous["commits"] if switched else {name: head_of(paths, repo) for name, repo in paths.checkouts}
    homes = [home.name for home in home_dirs(paths.profiles)]
    write_revisions(paths, {"commits": commits, "homes": homes})
    return f"{commits_text(commits)}; homes {', '.join(homes)}"


def step_root_copy(ctx: Context) -> str:
    paths = ctx.paths
    if paths.root_copy.is_dir():
        return f"already in {paths.root_copy}"
    partial = paths.work / "root.partial"
    if os.path.lexists(partial):
        set_aside(ctx, partial, "leftover")
    partial.mkdir(mode=WORK_DIR_MODE)
    entries = [entry for entry in sorted(paths.root.iterdir()) if entry.name not in ROOT_COPY_EXCLUDED]
    for entry in entries:
        copy_into(entry, partial)
    partial.rename(paths.root_copy)
    return f"{len(entries)} entries of the root in {paths.root_copy}"


def step_checkouts(ctx: Context) -> str:
    paths = ctx.paths
    targets = read_targets(paths)
    for name, repo in paths.checkouts:
        git(paths, repo, "merge", "--ff-only", "--quiet", targets[name])
    return commits_text({name: head_of(paths, repo) for name, repo in paths.checkouts})


def step_homes_out(ctx: Context) -> str:
    """Move the old homes out. A new home that is no agent of the table, which no install completes, goes aside."""
    paths = ctx.paths
    homes = old_homes(paths)
    paths.moved.mkdir(mode=WORK_DIR_MODE, exist_ok=True)
    for home in homes:
        os.rename(home, paths.moved / home.name)
    agents = set(team_agents(paths))
    strays = [home for home in new_homes(paths) if home.name not in agents]
    for home in strays:
        set_aside(ctx, home, "homes")
    moved = f"moved {', '.join(home.name for home in homes)}" if homes else "no old home left to move"
    return moved + (f"; set aside {', '.join(home.name for home in strays)}" if strays else "")


def step_install(ctx: Context) -> str:
    proc = call(ctx.paths, [ctx.paths.public / "install.sh"])
    log = write_log(ctx, "install", proc)
    if proc.returncode:
        shown = [line for line in (proc.stdout + proc.stderr).splitlines() if any(marker in line for marker in INSTALL_MARKERS)]
        raise SwitchError("\n".join([f"install.sh exited {proc.returncode}; log: {log}", *shown]))
    return f"log: {log}"


def home_problems(home: Path) -> list[str]:
    present = {
        "config.yaml": (home / "config.yaml").is_file(),
        "SOUL.md": (home / "SOUL.md").is_file(),
        "profile.yaml (a real file)": (home / "profile.yaml").is_file() and not (home / "profile.yaml").is_symlink(),
        "plugins": (home / "plugins").is_dir(),
        OPT_OUT: (home / OPT_OUT).exists(),
    }
    return [f"{home.name} has no {name}" for name, found in present.items() if not found]


def step_homes_check(ctx: Context) -> str:
    paths = ctx.paths
    agents = set(team_agents(paths))
    homes = {home.name: home for home in home_dirs(paths.profiles)}
    problems = [f"no home for {name}" for name in sorted(agents - set(homes))]
    problems.extend(f"a home that is no agent of the table: {name}" for name in sorted(set(homes) - agents))
    problems.extend(problem for name in sorted(agents & set(homes)) for problem in home_problems(homes[name]))
    problems.extend(f"a third-party package is not in place (agent, package): {line}" for line in blocked_packages(paths))
    if problems:
        raise SwitchError("; ".join(problems))
    return f"{len(agents)} agent homes"


def step_suppression(ctx: Context) -> str:
    proc = tool(ctx.paths, "claude-code-suppression.py", "--root", ctx.paths.root, "--fix")
    log = write_log(ctx, "suppression", proc)
    if proc.returncode:
        raise SwitchError(f"claude-code-suppression.py exited {proc.returncode}; log: {log}")
    return f"log: {log}"


def step_migrate(ctx: Context) -> str:
    paths = ctx.paths
    if changes := dry_run(paths, paths.moved):
        raise SwitchError(f"{'; '.join(changes)}; look at them, then run `switch` again")
    if entries := unowned(paths):
        raise SwitchError(f"no owner in {paths.state / REVIEW_FILE}: {'; '.join(entries)}")
    proc = tool(paths, "team-state-migrate.py", "--from", paths.moved, "--work", paths.state, "--to", paths.root, "--apply")
    log = write_log(ctx, "migrate", proc)
    if proc.returncode == EXIT_MISMATCH:
        raise SwitchError(f"the new homes do not reconcile with the old state: see {paths.state / RECONCILE_FILE}")
    if proc.returncode:
        raise SwitchError(f"{one_line(proc.stderr)}; log: {log}")
    print("".join(f"  {line}\n" for line in proc.stdout.splitlines()), end="")
    return f"reconciled: {paths.state / RECONCILE_FILE}"


def step_skills(ctx: Context) -> str:
    """Place the hand-edited skills; an identical file is left, a different one stops before anything is written."""
    paths = ctx.paths
    files, problems = edited_skills(paths)
    if problems:
        raise SwitchError("; ".join(problems))
    pending, conflicts = [], []
    for rel in files:
        agent, *rest = rel.parts
        source = paths.skills / rel
        target = paths.profiles.joinpath(agent, "skills", "learned", *rest)
        parents = target.parents[: target.parents.index(paths.profiles)]
        if any(parent.is_symlink() or (parent.exists() and not parent.is_dir()) for parent in parents):
            conflicts.append(target)
        elif not os.path.lexists(target):
            pending.append((source, target))
        elif not same_file(source, target):
            conflicts.append(target)
    if conflicts:
        raise SwitchError(f"already there and different, nothing was placed: {', '.join(map(str, conflicts))}")
    for source, target in pending:
        target.parent.mkdir(parents=True, exist_ok=True)
        descriptor, temp = tempfile.mkstemp(dir=target.parent, prefix=".", suffix=".tmp")
        os.close(descriptor)
        try:
            shutil.copy2(source, temp)
            os.link(temp, target)
        finally:
            Path(temp).unlink(missing_ok=True)
    return f"{len(pending)} files placed, {len(files) - len(pending)} already there"


def step_sync_check(ctx: Context) -> str:
    for script in ("cron-sync.py", "webhook-sync.py"):
        proc = tool(ctx.paths, script, "--check")
        log = write_log(ctx, script.removesuffix(".py"), proc)
        if proc.returncode:
            raise SwitchError(f"{script} --check exited {proc.returncode}; log: {log}")
    return "jobs and routes are in sync"


# --- the rollback --------------------------------------------------------------------------------------


def step_record(ctx: Context) -> str:
    paths = ctx.paths
    revisions = read_revisions(paths)
    if revisions is None:
        raise SwitchError(f"{paths.revisions} is missing: the commits before the switch are not known")
    commits = revisions["commits"]
    for name, repo in paths.checkouts:
        if name in commits:
            git(paths, repo, "cat-file", "-e", f"{commits[name]}^{{commit}}")
    return f"{commits_text(commits)}; homes {', '.join(revisions['homes'])}"


def step_homes_back(ctx: Context) -> str:
    """Set every home that was not there before the switch aside, then move the old ones back.

    In this order an empty ``homes/`` says that no new home is left under ``profiles/``.
    """
    paths = ctx.paths
    paths.profiles.mkdir(exist_ok=True)
    recorded = set(read_revisions(paths)["homes"])
    for home in home_dirs(paths.profiles):
        if home.name not in recorded:
            set_aside(ctx, home, "homes")
    returned = []
    for home in home_dirs(paths.moved):
        target = paths.profiles / home.name
        if os.path.lexists(target):
            set_aside(ctx, target, "homes")
        os.rename(home, target)
        returned.append(home.name)
    ctx.lost.update(recorded - names_of(home_dirs(paths.profiles)))
    return f"moved back {', '.join(returned)}" if returned else "no home left to move back"


def step_root_files(ctx: Context) -> str:
    """Make the root's state what the copy holds, once: a later run would undo what happened since.

    An entry of the restored set that the copy does not hold is displaced too. Done or with no copy to restore,
    the record says that the switch is no longer under way.
    """
    paths = ctx.paths
    print(f"  kept as they are now (refresh tokens rotate, an old copy may be dead): {KEPT_ENTRIES}")
    revisions = read_revisions(paths)
    if "restored" in revisions:
        return f"already done by the rollback of {revisions['restored']}: the copy is not put back twice"
    restored, displaced = [], []
    if paths.root_copy.is_dir():
        incoming = paths.returned / ctx.stamp / "incoming"
        incoming.mkdir(mode=WORK_DIR_MODE, parents=True)
        databases = [f"{database}{suffix}" for database in RESTORED_DATABASES for suffix in ("", *DB_SIDECARS)]
        for name in (*databases, *RESTORED_ENTRIES):
            saved, current = paths.root_copy / name, paths.root / name
            held = os.path.lexists(saved)
            if held:
                copy_into(saved, incoming)
            if os.path.lexists(current):
                set_aside(ctx, current, "root")
                if not held:
                    displaced.append(name)
            if held:
                os.rename(incoming / name, current)
                restored.append(name)
        incoming.rmdir()
    write_revisions(paths, {**revisions, "restored": ctx.stamp})
    if not paths.root_copy.is_dir():
        return "no copy of the root's files was made: nothing to restore"
    also = f"; displaced, as they were not there before: {', '.join(displaced)}" if displaced else ""
    return f"restored {', '.join(restored) or 'nothing'}{also}"


def step_checkouts_back(ctx: Context) -> str:
    paths = ctx.paths
    commits = read_revisions(paths)["commits"]
    for name, repo in paths.checkouts:
        if name not in commits or head_of(paths, repo) == commits[name]:
            continue
        if git(paths, repo, "status", "--porcelain"):
            raise SwitchError(f"the {name} checkout is not clean: {repo}")
        git(paths, repo, "switch", "--quiet", "--detach", commits[name])
    return commits_text(commits)


def step_verify(ctx: Context) -> str:
    paths = ctx.paths
    if left := names_of(home_dirs(paths.moved)):
        raise SwitchError(f"still in {paths.moved}: {', '.join(sorted(left))}")
    recorded, present = set(read_revisions(paths)["homes"]), names_of(home_dirs(paths.profiles))
    if lost := ctx.lost | (recorded - present):
        raise SwitchError(f"homes recorded before the switch are nowhere: {', '.join(sorted(lost))}")
    if extra := present - recorded:
        raise SwitchError(f"homes that were not there before the switch are in {paths.profiles}: {', '.join(sorted(extra))}")
    return f"the homes of before the switch are in {paths.profiles}: {', '.join(sorted(present)) or 'none'}"


Step = tuple[str, Callable[[Context], str]]

SWITCH_STEPS: tuple[Step, ...] = (
    ("down", step_down),
    ("preconditions", step_preconditions),
    ("revisions", step_revisions),
    ("root-copy", step_root_copy),
    ("checkouts", step_checkouts),
    ("homes-out", step_homes_out),
    ("install", step_install),
    ("homes-check", step_homes_check),
    ("suppression", step_suppression),
    ("migrate", step_migrate),
    ("skills", step_skills),
    ("sync-check", step_sync_check),
)
ROLLBACK_STEPS: tuple[Step, ...] = (
    ("down", step_down),
    ("record", step_record),
    ("homes-back", step_homes_back),
    ("root-files", step_root_files),
    ("checkouts", step_checkouts_back),
    ("install", step_install),
    ("sync-check", step_sync_check),
    ("verify", step_verify),
)


# --- running -------------------------------------------------------------------------------------------


def report_failure(ctx: Context, command: str, step: str, exc: BaseException) -> None:
    message = str(exc) if isinstance(exc, SwitchError) else f"{type(exc).__name__}: {exc}"
    print(f"team-switch: {command} failed at step {step}: {message}", file=sys.stderr)
    if step in READ_ONLY_STEPS:
        print("Nothing was changed.", file=sys.stderr)
        return
    print("\n".join(["homes now:", *home_lines(ctx.paths), "checkouts now:", *checkout_lines(ctx.paths)]), file=sys.stderr)
    again = "run `switch` again, or run `rollback`" if command == "switch" else "run `rollback` again"
    print(f"The gateway stays down. Fix the cause and {again}.", file=sys.stderr)


def run_steps(ctx: Context, command: str, steps: tuple[Step, ...]) -> bool:
    for name, step in steps:
        started, clock = datetime.now().isoformat(timespec="seconds"), time.monotonic()
        try:
            detail = step(ctx)
        except (Exception, KeyboardInterrupt) as exc:
            report_failure(ctx, command, name, exc)
            return False
        seconds = time.monotonic() - clock
        ctx.timings.append((name, seconds))
        entry = {"command": command, "step": name, "start": started, "seconds": round(seconds, 3), "detail": detail}
        with open(ctx.paths.journal, "a", encoding="utf-8") as journal:
            journal.write(json.dumps(entry, ensure_ascii=False) + "\n")
        print(f"done {name}: {detail}", flush=True)
    return True


def run_locked(ctx: Context, command: str, steps: tuple[Step, ...]) -> bool:
    """The first step (the gateway is down), then the rest while holding the root; then nobody must own it."""
    if not run_steps(ctx, command, steps[:1]):
        return False
    with root_reservation(ctx.paths):
        done = run_steps(ctx, command, steps[1:])
    try:
        with root_reservation(ctx.paths):
            pass
    except SwitchError as exc:
        print(f"team-switch: after {command} released the root: {exc}", file=sys.stderr)
        return False
    if done:
        print("seconds per step:")
        for name, seconds in ctx.timings:
            print(f"  {name}: {seconds:.1f}")
        print(f"  total: {sum(seconds for _name, seconds in ctx.timings):.1f}")
    return done


def cmd_switch(paths: Paths) -> int:
    ensure_work(paths)
    if not run_locked(new_context(paths), "switch", SWITCH_STEPS):
        return 1
    print(f"next: {START_COMMAND}")
    return 0


def cmd_rollback(paths: Paths) -> int:
    if not (os.path.lexists(paths.revisions) or os.path.lexists(paths.root_copy) or home_dirs(paths.moved)):
        print("nothing was switched: there is nothing to roll back")
        return 0
    ensure_work(paths)
    if not run_locked(new_context(paths), "rollback", ROLLBACK_STEPS):
        return 1
    print(f"{BRANCH} still holds the switch: revert it before the checkouts go back to {BRANCH}.")
    print(f"next: {START_COMMAND}")
    return 0


def cmd_status(paths: Paths) -> int:
    tree = paths.public / TREE_FILE
    print(f"gateway: {'held down' if paths.hold.is_file() else 'not held'} ({paths.hold})")
    print(f"installed-tree of the checkout: {tree.read_text(encoding='utf-8').strip() if tree.is_file() else OLD_TREE}")
    print("\n".join(["checkouts:", *checkout_lines(paths), "homes:", *home_lines(paths)]))
    held = sorted(path.name for path in paths.work.iterdir()) if paths.work.is_dir() else []
    print(f"{paths.work}: {', '.join(held) or 'nothing'}")
    if revisions := read_revisions(paths):
        restored = f" (rolled back {revisions['restored']})" if "restored" in revisions else ""
        print(f"commits before the switch: {commits_text(revisions['commits'])}{restored}")
        print(f"homes before the switch: {', '.join(revisions['homes']) or 'none'}")
    return 0


COMMANDS = {"check": cmd_check, "export": cmd_export, "switch": cmd_switch, "rollback": cmd_rollback, "status": cmd_status}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n", 1)[0])
    parser.add_argument("command", choices=tuple(COMMANDS))
    command = parser.parse_args(argv).command
    try:
        paths = setup_paths()
        if command != "status":
            refuse_links(paths)
        return COMMANDS[command](paths)
    except (SwitchError, OSError) as exc:
        if command == "check":
            print(f"{BLOCK} {exc}")
        else:
            print(f"team-switch: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
