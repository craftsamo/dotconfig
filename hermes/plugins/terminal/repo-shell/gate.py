"""The gate between GitHub and the agent's copies: for each repository a bare one, which alone talks to GitHub.

A repository's hooks run scripts from its files, and its own settings can name a program to run. So git started outside
the sandbox in a copy would run what the agent wrote there, with the person's rights, and the plugin starts none. A copy
is cloned from the gate and shares its objects. A branch that goes out is fetched into the gate, where the side that
reads the copy runs in the agent's own sandbox; there it is looked at, and from there it is pushed. The shell reads a
gate and writes in none, so ``git fetch origin`` in a copy brings what the gate last had.

What else opens a copy goes by its settings, by which files a checkout leaves out there, and by OpenCode's settings at
its top. No command changes any of these, puts a ``HEAD`` at the top, which would make the folder a repository with
settings of its own, or makes a link there of the names such a program reads by itself (``seatbelt.py``). So the copy's
settings say what holds outside: the address on GitHub, and no hook. What holds inside alone is in files they include
(``places.py``), and a checkout leaves out OpenCode's settings, such a ``HEAD`` and such a link.
"""

from __future__ import annotations

from collections.abc import Callable, Collection, Iterable, Iterator, Sequence
import contextlib
from contextvars import ContextVar
import fcntl
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
import time
from typing import NamedTuple
import unicodedata
from urllib.parse import urljoin
import uuid


def _load(name: str, path: Path):
    if name not in sys.modules:
        spec = importlib.util.spec_from_file_location(name, path)
        module = importlib.util.module_from_spec(spec)
        sys.modules[name] = module
        spec.loader.exec_module(module)
    return sys.modules[name]


places = _load("hermes_repo_shell_places", Path(__file__).resolve().parent / "places.py")

GIT = "/usr/bin/git"
ENV = "/usr/bin/env"  # finds the program named after it on the path
GH_FOLDERS = "/opt/homebrew/bin:/usr/local/bin"
SYSTEM_FOLDERS = "/usr/bin:/bin"
FETCH_SECONDS = 900  # a first one brings the whole history
LOCAL_SECONDS = 120
HEADS = "refs/heads/"
INCOMING = "refs/incoming/"
MIRRORED = ("+refs/heads/*:refs/heads/*", "+refs/tags/*:refs/tags/*")
# A gate obeys no settings but these. What a copy shares is never cleared away.
SETTINGS = ("core.hooksPath=/dev/null", "gc.pruneExpire=never", "protocol.allow=never", "protocol.https.allow=always",
            "protocol.file.allow=always", "credential.helper=",
            "credential.https://github.com.helper=!gh auth git-credential")
# The files that ``git init`` makes in a bare repository, and the locks it leaves where it is killed.
INITIAL = re.compile(r"(?:HEAD|config)(?:\.lock)?|description|info/exclude|hooks/[^/]+\.sample")
UNPUBLISHED = ("--not", f"--glob={HEADS}*")  # a gate has every branch that is on GitHub
PUSHED_BY = "repository_deliver sends it"  # no place, and what git names where a copy is pushed by hand
# What is said of a copy that is not noted as closed, by whoever meets one.
FROM_BEFORE = ("made before a copy's settings were closed, so no other program works in it: once what it holds is "
               "delivered, or its folder removed, repository_open makes it anew")
_OPENCODE = places.SETTINGS_FOLDER
# What a checkout leaves out of any copy: OpenCode's settings, but for the folders that stay open, each of which may be
# a link as well, and a ``HEAD`` at the top that is no folder. What a commit's links add is ``_left_out``'s.
SPARSE = ("/*", *(f"!/{name}" for name in (*places.SETTINGS_FILES, _OPENCODE)), f"/{_OPENCODE}/", f"!/{_OPENCODE}/*",
          *(f"/{_OPENCODE}/{name}" for name in places.OPEN_SETTINGS), f"!/{places.GIT_HEAD}", f"/{places.GIT_HEAD}/")
# How a repository may say a submodule is updated. Any other value, a ``!command`` above all, stays out of a copy's
# settings, which hold outside.
SUBMODULE_UPDATES = ("checkout", "rebase", "merge", "none")
# What a gate notes of each copy, by its folder's name: the branch it was made for, the commits of it that GitHub has
# had, and that its settings are closed.
COPIES = "copies"
BRANCH = re.compile(r"(?!-)(?!.*(?:\.\.|//|@\{|\.lock(?:/|$)|/\.|\.$|/$))[A-Za-z0-9._/@+#-]{1,200}")
KNOWN_NAME = "@github"  # an account that exists, so GitHub's renderer links it
# A mention as that renderer writes it: a link of one of two classes, its text the name.
_ATTRIBUTES = r'(?:\s+[^\s="<>]+(?:="[^"]*")?)*'
_MENTION_LINK = re.compile(rf'<a{_ATTRIBUTES}\s+class="(?:[^"]*\s)?(?:user|team)-mention(?:\s[^"]*)?"'
                           rf'{_ATTRIBUTES}\s*>([^<]*)</a>')


class Failed(Exception):
    """Git or GitHub refused, in their own words."""


# The ``time.monotonic`` by which all that is started inside ``within`` is done.
_deadline: ContextVar[float | None] = ContextVar("repo_shell_deadline", default=None)


@contextlib.contextmanager
def within(seconds: float) -> Iterator[None]:
    """Hold what is started inside to ``seconds`` together: each program gets what is left of them."""
    token = _deadline.set(time.monotonic() + seconds)
    try:
        yield
    finally:
        _deadline.reset(token)


def _run(argv: Sequence[str], seconds: float, **more) -> subprocess.CompletedProcess:
    environment = {"HOME": str(Path.home()), "PATH": f"{GH_FOLDERS}:{SYSTEM_FOLDERS}", "LANG": "en_US.UTF-8",
                   "GIT_CONFIG_GLOBAL": "/dev/null", "GIT_CONFIG_NOSYSTEM": "1", "GIT_TERMINAL_PROMPT": "0",
                   "GH_PROMPT_DISABLED": "1", "GH_NO_UPDATE_NOTIFIER": "1", "NO_COLOR": "1"}
    program = Path(argv[1] if argv[0] == ENV else argv[0]).name
    if (deadline := _deadline.get()) is not None:
        seconds = min(seconds, deadline - time.monotonic())
        if seconds <= 0:
            raise Failed(f"{program} was not started: the time for this is used up.")
    try:
        return subprocess.run(argv, capture_output=True, text=True, errors="replace", timeout=seconds, env=environment,
                              **more)
    except subprocess.TimeoutExpired:
        raise Failed(f"{program} did not answer within {seconds:.0f} seconds.") from None


def _words(done: subprocess.CompletedProcess) -> str:
    """The end of what a failed program said, which is where git and gh give the reason."""
    return "\n".join((done.stderr or done.stdout).strip().splitlines()[-6:]) or f"exit status {done.returncode}"


def _api(method: str, path: str, **fields) -> str:
    """What GitHub's API answers to one call, made with the person's own login."""
    sent = {"input": json.dumps(fields)} if fields else {}
    done = _run([ENV, "gh", "api", "--method", method, path, *(["--input", "-"] if fields else [])],
                LOCAL_SECONDS, **sent)
    if done.returncode:
        raise Failed(f"GitHub: {_words(done)}")
    return done.stdout


def github(method: str, path: str, **fields) -> dict | list:
    """One call of GitHub's API that answers in JSON."""
    answer = _api(method, path, **fields)
    return json.loads(answer) if answer.strip() else {}


def mentioned(repository, markdown: str) -> list[str]:
    """The ``@name`` and ``@org/team`` GitHub would notify of ``markdown`` written in that repository: those its
    renderer, which posts nothing, links as mentions. A known name goes in front; an answer that does not link that one
    first cannot be read, and raises."""
    page = _api("POST", "markdown", text=f"{KNOWN_NAME}\n\n{markdown}", mode="gfm", context=str(repository))
    names = _MENTION_LINK.findall(page)
    if names[:1] != [KNOWN_NAME]:
        raise Failed("GitHub: its rendering of the text does not show whom it would notify.")
    return list(dict.fromkeys(names[1:]))


def others_mentioned(repository, parts: Iterable[str], own: Collection[str]) -> list[str]:
    """Whom besides ``own``, logins in lower case, GitHub would notify of these texts written in that repository. Each
    is rendered by itself: a block one leaves open would hide the names of the next."""
    names = [name for part in parts if part.strip() for name in mentioned(repository, part)]
    return list(dict.fromkeys(name for name in names if name[1:].lower() not in own))


def check_name(repository) -> None:
    """Raise for a repository that has another name now. GitHub sends on what goes to the old one, also where somebody
    else was given it."""
    now = github("GET", f"repos/{repository}")["full_name"]
    if now.lower() != str(repository).lower():
        raise Failed(f"{repository} is {now} on GitHub now: use that name.")


def git(program: Sequence[str], folder: Path, *words: str, seconds: int = LOCAL_SECONDS) -> str:
    """What git says to ``words`` in ``folder``, started by ``program``."""
    done = _run([*program, "-C", str(folder), *words], seconds)
    if done.returncode:
        raise Failed(f"git {words[0]}: {_words(done)}")
    return done.stdout


def _git(folder: Path, *words: str, seconds: int = LOCAL_SECONDS) -> str:
    """Git with the person's rights: in a gate, and in a copy that no command has seen yet."""
    return git([GIT, *(word for setting in SETTINGS for word in ("-c", setting))], folder, *words, seconds=seconds)


def _on_disk(name: str) -> str:
    """A name as the disk tells it from another: every spelling it takes for one file comes to the same."""
    return unicodedata.normalize("NFD", name).casefold()


def _left_out(entries: Sequence[tuple[str, str]]) -> list[str]:
    """The patterns by which a checkout of a commit with these ``entries`` leaves out of a copy what a program outside
    would go by. A link of the instructions' names at the top stays out wherever it leads, since git in the copy could
    not make one again and would take it for deleted. A folder of OpenCode's agents or commands stays out whole where it
    has a link: a pattern for each would let a link's own name write patterns."""
    read = {_on_disk(name) for name in places.INSTRUCTION_FILES}
    links = [path for mode, path in entries if mode == "120000"]
    patterns = [*SPARSE, *(f"!/{path}" for path in links if _on_disk(path) in read)]
    linked = {tuple(_on_disk(path).split("/")[:2]) for path in links}
    return patterns + [f"!/{_OPENCODE}/{name}" for name in places.PROMPT_FOLDERS if (_OPENCODE, name) in linked]


def _records_no_folder(entries: Sequence[tuple[str, str]], path: str) -> bool:
    """Whether a commit with these ``entries`` has a file or a link where the folder ``path`` would be, by any name the
    disk takes for that. A folder in its place would show there as a change."""
    return any(_on_disk(found) == path and mode.startswith(("100", "120")) for mode, found in entries)


def _settle_top(folder: Path, repository: places.Repository, entries: Sequence[tuple[str, str]]) -> None:
    """Refuse a copy at whose top the checkout left what git or OpenCode would take for its own, under a name it did not
    leave out, as the disk takes more spellings for one than git does. Then make the folder of OpenCode's settings and
    in it those of its agents and commands, which no command can, each unless the commit checked out, with these
    ``entries``, has a file or a link there."""
    found = [name for name in places.SETTINGS_FILES if os.path.lexists(folder / name)]
    found += [name for name in (places.SETTINGS_FOLDER, places.GIT_HEAD)
              if os.path.lexists(folder / name) and ((folder / name).is_symlink() or not (folder / name).is_dir())]
    if found:
        raise Failed(f"{repository} holds at its top, as {found[0]}, a file that git or OpenCode would take for its "
                     "own: no copy of it can be made.")
    for path in (_OPENCODE, *(f"{_OPENCODE}/{name}" for name in places.MADE_PROMPT_FOLDERS)):
        own = folder / path
        if not os.path.lexists(own) and own.parent.is_dir() and not _records_no_folder(entries, path):
            own.mkdir()


def _files_below(folder: Path) -> Iterator[Path]:
    """Each file and link below ``folder``. A folder that cannot be read raises, where ``rglob`` would pass it over."""
    for entry in folder.iterdir():
        if entry.is_dir() and not entry.is_symlink():
            yield from _files_below(entry)
        else:
            yield entry


class Commit(NamedTuple):
    sha: str
    subject: str


class Gate:
    """One repository's gate. Whoever changes it holds ``held``."""

    def __init__(self, folder: Path, address: str) -> None:
        self.folder = folder
        self.address = address

    def _git(self, *words: str, seconds: int = LOCAL_SECONDS) -> str:
        return _git(self.folder, *words, seconds=seconds)

    @contextlib.contextmanager
    def held(self) -> Iterator[None]:
        self.folder.parent.mkdir(parents=True, exist_ok=True)
        with open(self.folder.with_suffix(".lock"), "a") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            yield

    def _has_origin(self) -> bool:
        return bool(self._git("config", "--file", "config", "--default", "", "--get", "remote.origin.url").strip())

    def _was_never_used(self) -> bool:
        """Whether the gate is not there, or is what an interruption left of a first ``make``: no ``origin``, and no
        file but those of ``git init``. With an object, a branch, a note or a copy's settings in it, it was used."""
        if not self.folder.exists():
            return True
        return (all(INITIAL.fullmatch(str(file.relative_to(self.folder))) for file in _files_below(self.folder))
                and not self._has_origin())

    def make(self) -> None:
        """Make what is not there yet of the bare repository and its ``origin``; nothing is fetched."""
        if not (self.folder / "HEAD").is_file():
            self.folder.mkdir(parents=True, exist_ok=True)
            self._git("init", "--quiet", "--bare", "--initial-branch=main")  # as GitHub names it in an empty one
        if not self._has_origin():
            self._git("remote", "add", "origin", self.address)

    def refresh(self) -> None:
        """Bring the gate to what GitHub has now. A new one is made beside its place and moved there once it is whole:
        one that brought nothing would pass for an empty repository, and one cut off halfway would never open."""
        if not self._was_never_used():
            self._bring()
            return
        making = Gate(self.folder.with_suffix(".making"), self.address)
        for left in (self.folder, making.folder):
            if left.exists():
                shutil.rmtree(left)
        try:
            making._bring()
            os.rename(making.folder, self.folder)
        finally:
            shutil.rmtree(making.folder, ignore_errors=True)

    def _bring(self) -> None:
        self.make()
        self._git("fetch", "--quiet", "--prune", "--no-write-fetch-head", "origin", *MIRRORED, seconds=FETCH_SECONDS)
        # Which branch is the default one is changed on GitHub without a commit, and a fetch does not tell.
        if named := re.match(r"ref: (\S+)\tHEAD", self._git("ls-remote", "--symref", "origin", "HEAD")):
            self._git("symbolic-ref", "HEAD", named[1])

    def noted(self, name: str, empty: list | dict) -> list | dict:
        """What the plugin noted about this repository under ``name``, where no command of the shell writes."""
        try:
            return json.loads((self.folder / f"{name}.json").read_text(encoding="utf-8"))
        except FileNotFoundError:
            return empty

    def note(self, name: str, value: list | dict) -> None:
        """Note ``value`` under ``name``, whole or not at all: a write that stops halfway leaves the note as it was."""
        path = self.folder / f"{name}.json"
        temporary = path.with_suffix(".tmp")
        temporary.write_text(json.dumps(value), encoding="utf-8")
        os.replace(temporary, path)

    def notes_closed(self, copy: Path) -> bool:
        """Whether the copy in the folder ``copy`` is noted as one whose settings are closed."""
        return bool(self.noted(COPIES, {}).get(copy.name.lower(), {}).get("closed"))

    def default_branch(self) -> str:
        return self._git("symbolic-ref", "HEAD").strip().removeprefix(HEADS)

    def tip(self, reference: str) -> str | None:
        """The commit a full reference names here."""
        listed = self._git("for-each-ref", "--format=%(refname) %(objectname)", reference)  # and what lies below it
        return dict(line.split(" ") for line in listed.splitlines()).get(reference)

    def fetch_pull_request(self, number: int) -> str:
        """The commit a pull request is at, which may lie in somebody else's fork."""
        reference = f"refs/pull/{number}/head"
        self._git("fetch", "--quiet", "--no-write-fetch-head", "origin", f"+{reference}:{reference}",
                  seconds=FETCH_SECONDS)
        return self.tip(reference)

    def is_empty(self) -> bool:
        return not self._git("for-each-ref", "--count=1", HEADS)

    def clone(self, folder: Path, copy: places.Copy, branch: str, start: str | None, follows: bool) -> None:
        """Make ``copy`` at ``folder``, which must be new and from where it is moved to its own folder, on ``branch``
        from the commit ``start``, or from nothing where the repository is empty."""
        self._git("clone", "--quiet", "--shared", "--no-checkout", str(self.folder), str(folder))
        own = places.own_settings(copy, uuid.uuid4().hex[:16])
        for key, value in self._copy_settings(copy, start, own):
            _git(folder, "config", key, value)
        entries = self._entries(start) if start else []
        sparse = folder / ".git/info/sparse-checkout"
        sparse.parent.mkdir(exist_ok=True)
        sparse.write_text("".join(f"{line}\n" for line in _left_out(entries)), encoding="utf-8")
        if start:
            _git(folder, "checkout", "--quiet", "--no-track", "-B", branch, start)
        else:
            _git(folder, "symbolic-ref", "HEAD", f"{HEADS}{branch}")
        if follows:
            _git(folder, "branch", "--quiet", f"--set-upstream-to=origin/{branch}")
        _settle_top(folder, copy.repository, entries)
        self._write_closed_settings(copy, own)

    def _copy_settings(self, copy: places.Copy, start: str | None, own: str) -> list[tuple[str, str]]:
        """A new copy's own git settings, in the order they are written: what they include goes last, to hold over
        what they say. ``own`` is the file its commands write."""
        settings = [
            ("remote.origin.url", self.address), ("remote.origin.pushurl", PUSHED_BY), ("core.hooksPath", "/dev/null"),
            # Otherwise git writes a branch's upstream in these settings, which no command can, and fails.
            ("branch.autoSetupMerge", "false"), ("core.sparseCheckout", "true"),
            ("repo-shell.settings", own)]
        if start and (submodules := self._submodule_settings(start)):
            # With these there, ``submodule update --init`` has nothing to register here.
            settings += [*submodules, ("submodule.active", ".")]
        return [*settings, ("include.path", places.closed_settings_inside(copy))]

    def _submodule_settings(self, start: str) -> list[tuple[str, str]]:
        """What a copy's settings say of each submodule the commit ``start`` records: its address, and how it is
        updated where that is one of git's own ways."""
        if not self._git("ls-tree", start, "--", ".gitmodules").startswith("100"):  # a file, not a link or a folder
            return []
        listed = self._git("config", f"--blob={start}:.gitmodules", "--list", "-z")
        settings = []
        for key, value in dict(entry.partition("\n")[::2] for entry in listed.split("\0") if entry).items():
            if re.fullmatch(r"submodule\..+\.url", key):
                relative = value.startswith(("./", "../"))
                settings.append((key, urljoin(f"{self.address}/", value) if relative else value))
            elif re.fullmatch(r"submodule\..+\.update", key) and value in SUBMODULE_UPDATES:
                settings.append((key, value))
        return settings

    def _entries(self, start: str) -> list[tuple[str, str]]:
        """The mode and the path of each file, link and submodule of the commit ``start``."""
        listed = (entry.partition("\t") for entry in self._git("ls-tree", "-r", "-z", start).split("\0") if entry)
        return [(about.partition(" ")[0], path) for about, _, path in listed]

    def _write_closed_settings(self, copy: places.Copy, own: str) -> None:
        """Write anew what a copy's settings include from the gate, which includes ``own`` in turn."""
        closed = places.closed_settings(self.folder, copy)
        closed.parent.mkdir(exist_ok=True)
        closed.unlink(missing_ok=True)
        for key, value in ((f"url.{self.folder}.insteadOf", self.address),
                           ("core.hooksPath", str(copy.folder / ".git/hooks")),
                           ("include.path", own)):
            self._git("config", "--file", str(closed), key, value)

    def take(self, copy: Path, branch: str, sandboxed: Sequence[str]) -> str:
        """Fetch a branch of a copy, and return its commit. ``sandboxed`` starts a program as the agent's own shell
        does, so that what serves the copy reads no more than the agent may."""
        reference = INCOMING + hashlib.sha256(branch.encode()).hexdigest()  # by its name, "a" would bar "a/b"
        self._git("fetch", "--quiet", "--no-tags", "--no-write-fetch-head", f"--upload-pack={shlex.join(sandboxed)}",
                  f"file://{copy}", f"+{HEADS}{branch}:{reference}")
        return self.tip(reference)

    def contains(self, commit: str, ancestor: str) -> bool:
        return self._git("rev-list", "--count", f"{commit}..{ancestor}").strip() == "0"

    def commits(self, until: str) -> list[Commit]:
        """The commits up to ``until`` that no branch on GitHub has, oldest first."""
        listed = self._git("log", "--reverse", "--format=%H %s", until, *UNPUBLISHED)
        return [Commit(*line.split(" ", 1)) for line in listed.splitlines()]

    def messages(self, until: str) -> str:
        return self._git("log", "--format=%B", until, *UNPUBLISHED)

    def changed_files(self, until: str) -> list[str]:
        listed = self._git("log", "--format=", "--name-only", "--no-renames", "-z", until, *UNPUBLISHED)
        return sorted({name for name in listed.split("\0") if name.strip()})

    def patches(self, until: str) -> list[str]:
        """What each of those commits changes, not only what they come to: a line that a later one removes is published
        as well."""
        return self._git("log", "--format=", "--patch", "--unified=0", "--cc", "--no-color", "--no-ext-diff",
                         "--no-textconv", "--no-renames", until, *UNPUBLISHED).splitlines()

    def check(self, program: str, *words: str) -> None:
        """Ask a program of the person's, which looks at the gate, whether something may be published."""
        done = _run([program, *words], LOCAL_SECONDS, cwd=self.folder)
        if done.returncode:
            raise Failed(f"{Path(program).name} refuses it: {_words(done)}")

    def check_words(self, program: str, words: str) -> None:
        """Ask that program about ``words`` that GitHub would publish. It takes them as a commit message and leaves out
        a line that begins with ``#``, which in Markdown is a heading and is published: such a line goes one space in."""
        with tempfile.NamedTemporaryFile("w", encoding="utf-8", suffix=".md") as file:
            file.write("".join(f" {line}\n" if line.startswith("#") else f"{line}\n" for line in words.splitlines()))
            file.flush()
            self.check(program, "message", file.name)

    def push(self, commit: str, branch: str, expected: str | None) -> None:
        """Put ``branch`` on GitHub at ``commit``, where it still is what was looked at: ``expected``, or not there."""
        self._git("push", "--quiet", "--no-verify", f"--force-with-lease={HEADS}{branch}:{expected or ''}", "origin",
                  f"{commit}:{HEADS}{branch}", seconds=FETCH_SECONDS)
        self._git("update-ref", f"{HEADS}{branch}", commit)


@contextlib.contextmanager
def _below(root: Path, names: Sequence[str]) -> Iterator[int]:
    """The folder ``names`` lead to, made where it is missing and opened step by step: the shell writes there as well,
    and a link in the way would lead the plugin out."""
    folder = os.open(root, os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        for name in names:
            with contextlib.suppress(FileExistsError):
                os.mkdir(name, dir_fd=folder)
            below = os.open(name, os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=folder)
            os.close(folder)
            folder = below
        yield folder
    finally:
        os.close(folder)


def put_copy(root: Path, folder: Path, making: Path, make: Callable[[Path], None]) -> None:
    """``make`` a copy in ``making``, where the shell does not write, and move it whole to ``folder`` below ``root``."""
    making.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=making) as passing:
        made = Path(passing, "copy")
        make(made)
        *above, name = folder.relative_to(root).parts
        with _below(root, above) as parent:
            os.rename(made, name, dst_dir_fd=parent)


def remove_copy(root: Path, folder: Path) -> None:
    """Remove a copy. Where a link or a protected file is in the way it stays: it only takes room."""
    *above, name = folder.relative_to(root).parts
    with contextlib.suppress(OSError), _below(root, above) as parent:
        shutil.rmtree(name, dir_fd=parent)
