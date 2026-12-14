"""substack-tools-guard: what the third-party ``substack-tools`` plugin leaves to Hermes.

``substack-tools`` (installed outside this repo, at ``~/.hermes/plugins/substack-tools``) registers the
``substack_*`` tools that read and write the user's own Substack account through a signed-in session's cookies.
Its writes change the account (drafts, releases, scheduled posts, Notes) and, for the grants, the local disk.
Its own ``pre_tool_call`` hook answers ``approve`` (its own card) for those writes and leaves "is a person there
to answer the card" to Hermes, which approves a card unasked under YOLO, ``approvals.mode: off``, cron and
``hermes -z``. This plugin stays separate so that a plugin update never touches the policy, and it adds what
that plugin does not do:

- a ``substack-tools`` write is refused where nobody can answer a card (``human_gate``) and to an inbound A2A
  request. The reads are named one by one, never by a ``_read`` suffix, and a ``substack_*`` tool that is not a
  named read counts as a write, so a tool the plugin adds later fails closed.
- a read stays open wherever a person is not needed, but an inbound A2A request may read only through the
  profile ``A2A_READER`` (the Marketer, in its own home): the reads go through the user's own session, so a paid
  post, the inbox, the drafts and the statistics come back as the user sees them, and only the Marketer
  answers a peer's question with them. The profile is the turn's home, read at each call (a multiplex gateway
  serves every profile in one process); a home that cannot be told (the root home, one outside ``profiles/``,
  an unreadable one) is an unknown profile and gets the refusal, never more rights.
- the terminal and file tools may not reach Substack around the tools: the plugin's CLI
  (``substack-tools-cli``: signing in and confirming with a code are the user's), its install and state (the
  account's cookies, the record of writes, the grants), Substack's API from a shell, the session cookie as
  text, the package's variables, and the Keychain item the cookies come from. The terminal keeps its directory
  between calls, so a terminal call is also judged by where it runs (its ``workdir``, else the session's
  recorded directory) and every word of the command is resolved against that directory. The file tools
  resolve a relative path against that same recorded directory (the runtime's ``tools/file_tools_paths.py``),
  not the gateway's own, so each path argument is resolved against the session's recorded directory,
  ``$TERMINAL_CWD`` and the process directory, and is blocked when any of them puts it inside the protected
  files; the runtime's resolver is private and backend-specific, so it is not called.
- a word of a terminal call is a protected path when it resolves into the plugin's state or install (as
  given, existing or not), or to a directory named ``substack-tools`` that exists; a word that merely names a
  git ref (``git push origin hermes/substack-tools``) resolves to nothing and passes. A mention of a
  ``substack.com`` URL is never blocked: the agent handles post URLs and RSS feeds.

Hermes collects every plugin's ``pre_tool_call`` result and a valid ``block`` from any of them wins over
any ``approve``, with no card shown, so this guard needs no card of its own. A pattern match on a call's
text and on the real paths it names, not a sandbox: a script file's contents are never seen. The hook never
raises: where it cannot check a ``substack-tools`` tool, the terminal or a file tool, it blocks.
"""

from __future__ import annotations

import fnmatch
import importlib.util
import logging
import os
from pathlib import Path
import re
import shlex
import sys

PLUGINS = Path(__file__).resolve().parents[2]
PREFIX = "substack_"
READS = frozenset({
    "substack_account_read", "substack_post_read", "substack_inbox_read", "substack_publication_read",
    "substack_draft_read", "substack_grant_read",
})
FILE_TOOLS = frozenset({"read_file", "write_file", "patch", "search_files"})
RESOLVE_MAX = 4096          # a longer argument is not a path worth resolving
STATE_NAME = "substack-tools"
STATE_ENV = "SUBSTACK_TOOLS_STATE_DIR"
GRANTS_ENV = "SUBSTACK_TOOLS_GRANTS_DIR"
# The one profile an inbound A2A request may read Substack through. The reads use the user's own session (paid
# posts, the inbox, drafts and statistics as the user sees them), and only the Marketer serves a peer with them.
A2A_READER = "marketer"
PROFILES_DIR = "profiles"   # a named profile's home is <root>/profiles/<name>

# Progress lines: the declared choices of a tool's `method`, and a fixed label for each other tool.
METHODS = {
    "substack_post_read": ("archive", "view"),
    "substack_publication_read": ("published", "stats"),
    "substack_draft_read": ("list", "view", "prepublish"),
    "substack_grant_read": ("list", "log"),
}
LABELS = {
    "substack_account_read": "account",
    "substack_inbox_read": "inbox",
    "substack_draft_create": "create draft",
    "substack_draft_update": "update draft",
    "substack_draft_publish": "publish",
    "substack_draft_schedule": "schedule",
    "substack_draft_unschedule": "unschedule",
    "substack_note_create": "post note",
    "substack_grant_create": "grant",
    "substack_grant_revoke": "revoke grant",
}

# Ways around the tools. This plugin's CLI, where a command runs it: directly, behind a wrapper such as sudo or
# env, inside `bash -c`, or through a package runner (shell_commands). Mentions that run nothing
# (`grep substack-tools-cli notes.md`) stay allowed. `_CLI` judges a line that cannot be read that way.
# The MCP server's bin, `substack-tools`, is reached only as `@craftsamo/substack-tools` through a package
# runner (`_PATHS`); as a word it would read every git ref named like the package
# (`git merge origin/substack-tools`) as a run.
CLIS = ("substack-tools-cli",)
_CLI = re.compile(r"(?:^|[\s;&|()`'\"=])(?:[^\s;&|()`'\"]*/)?(?:" + "|".join(map(re.escape, CLIS))
                  + r")(?=$|[\s;&|()`'\"])")
#
# The plugin's install and state, in a call's text, for the terminal and the file tools. Only the specific
# forms are matched as text: a bare `substack-tools` word is also a git branch or a remote ref
# (`git push origin hermes/substack-tools`). A directory of that name, wherever it sits, is caught by
# `_names_protected` instead, through the real path a word resolves to (`state//substack-tools`,
# `state/./substack-tools`, a quoted component, a bare `substack-tools` after a `cd`).
_PATHS = re.compile(r"state/substack-tools(?![\w-])|\.hermes/plugins/substack-tools(?![\w-])"
                    r"|@craftsamo/substack-tools|(?<![\w-])substack-tools/dist/", re.IGNORECASE)
# Substack's API from a shell (a publication's RSS feed and a post URL stay allowed), the session cookie as
# text, the cookies' Keychain item and scope, and the Keychain's own reads, in a terminal call's text only: a
# file tool may write a note that names one of them, and runs nothing.
_TERMINAL = re.compile(
    r"substack\.com/api/|substack\.sid"
    r"|SUBSTACK_COOKIES|(?<![\w-])substack-session(?![\w-])"
    # A read that leaves out the scope searches the one named after the working directory's repository, and
    # the item's scope is free: so any value read or change of an item in the hermes project (where the
    # access plugins keep their credentials) and the Keychain's own password reads are blocked; ls and show
    # stay open.
    r"|\bsecret\s+(?:-k\s+\S+\s+)?(?:get|set|update|rm|import|env)\b[^;&|\n]*?(?:-p|--project)(?:\s+|=)['\"]?hermes"
    r"(?![\w-])|find-generic-password"
    r"|dump-keychain|\bsecret\s+export\b"
    # keystow names an item by its path, and the hermes project's items lie under `hermes/`. A value read or a
    # change that names one is blocked: a name, a binding of `run` before its `--`, the folder an import
    # fills. So are a backup and a restore, which carry every item. `export` names no item and prints what an
    # allowed declaration of the repository maps, as `secret env` does with no project, so it stays open.
    r"|\bkeystow\s+(?:get|set|edit|mv|rm)\b[^;&|\n]*?(?<![\w./-])hermes/"
    r"|\bkeystow\s+run\b(?:(?!\s--\s)[^;&|\n])*?=['\"]?hermes/"
    r"|\bkeystow\s+import\b[^;&|\n]*?(?<![\w./-])hermes(?![\w.-])"
    r"|\bkeystow\s+(?:backup|restore)\b", re.IGNORECASE)
# The variables the plugin reads, with any label suffix (SUBSTACK_TOOLS_COOKIES_DEFAULT,
# SUBSTACK_TOOLS_GRANT_KEY). Shell variable names are case-sensitive, so this pattern is too.
_VARIABLES = re.compile(r"(?<!\w)SUBSTACK_TOOLS_\w*")

# Directory names that belong to the plugin wherever they sit (the package installed under a profile's own
# plugins, a copy of its state, a checkout named like it), compared lower-case against each component of a
# resolved path that exists, or that a glob could name.
PROTECTED_PARTS = (STATE_NAME,)
_GLOB = re.compile(r"[*?\[]")
GLOB_LITERALS = 4           # a glob component names a directory only with this much fixed text
CD_COMMANDS = frozenset({"cd", "pushd"})
SEPARATORS = ";&|()<>"      # what ends a command in a shell line
NESTED_DEPTH = 4            # how many scripts held in a word (`bash -c '…'`) are read
BYPASS_MESSAGE = (
    "Substack is reached only through the substack-tools tools (substack_post_read, substack_draft_create, …), "
    "never through the terminal or file tools: not substack-tools-cli, Substack's API, the package's state or "
    "install (the account's cookies, the record of writes, the grants), its variables or the Keychain item "
    "that holds the cookies. Use the substack_* tools; signing in and confirming with a code are the user's job."
)
CWD_MESSAGE = (
    "The terminal's working directory is inside the substack-tools files (the package or its state: the "
    "account's cookies, the record of writes, the grants), which the terminal and file tools never use; "
    "Substack is reached only through the substack_* tools. Run commands with a workdir outside that directory."
)
UNCHECKED_MESSAGE = "The substack-tools guard could not check this call, so it was not run."
A2A_MESSAGE = (
    "{tool} is not available to inbound A2A requests here: only the Marketer serves them, and only in its "
    "own home."
)

logger = logging.getLogger(__name__)


def _load(name: str, path: Path):
    if name not in sys.modules:
        spec = importlib.util.spec_from_file_location(name, path)
        module = importlib.util.module_from_spec(spec)
        sys.modules[name] = module
        spec.loader.exec_module(module)
    return sys.modules[name]


human_gate = _load("hermes_human_gate", PLUGINS / "_shared" / "human_gate.py")
tool_preview = _load("hermes_tool_preview", PLUGINS / "_shared" / "tool_preview.py")
shell_commands = _load("hermes_shell_commands", PLUGINS / "_shared" / "shell_commands.py")


def _inbound_peer() -> bool:
    """A peer agent's A2A request never writes through substack-tools, and reads only as ``A2A_READER``.
    A session that cannot be read raises, and the gate blocks: here a read depends on the answer too, so "not
    known" must never read as "not a peer"."""
    from gateway.session_context import get_session_env
    return "a2a" in (get_session_env("HERMES_SESSION_PLATFORM", ""), get_session_env("HERMES_SESSION_SOURCE", ""))


def _is_write(tool: str) -> bool:
    """A substack-tools tool that is not a named read: any ``substack_*`` tool bar the named reads."""
    return tool.startswith(PREFIX) and tool not in READS


def _hermes_home() -> Path:
    """The running profile's home, the directory its ``config.yaml`` is in."""
    from hermes_constants import get_hermes_home
    return Path(get_hermes_home())


def _profile_name() -> str | None:
    """The profile the running turn belongs to: the folder name of its home under ``profiles/``, taken per call
    since a multiplex gateway answers per turn. None for the root home, a home outside ``profiles/`` or one that
    cannot be read, which no rule names: such a turn is treated as an unknown profile, never as one with more
    rights."""
    try:
        home = _hermes_home().resolve()
    except Exception as exc:  # noqa: BLE001 - an unknown profile gets the narrowest rules
        logger.warning("substack-tools-guard could not tell the profile of this turn: %s", exc)
        return None
    if home.parent.name == PROFILES_DIR and not home.name.startswith("."):
        return home.name
    return None


def _strings(value):
    if isinstance(value, str):
        yield value
    elif isinstance(value, dict):
        for item in value.values():
            yield from _strings(item)
    elif isinstance(value, list):
        for item in value:
            yield from _strings(item)


def _expand(text: str) -> str:
    """``text`` with ``~`` and environment variables (``$HOME``, ``${HOME}``, …) expanded."""
    return os.path.expanduser(os.path.expandvars(text.strip()))


def _resolved(text: str, cwd: str | None = None) -> str:
    """The real path a path-like argument names (``~``, variables, ``..`` and links resolved; a
    relative one against ``cwd``), else ''. A path with a glob keeps its glob unresolved, its fixed
    leading directories resolved."""
    if not text or "\n" in text or len(text) > RESOLVE_MAX:
        return ""
    try:
        path = _expand(text)
        if cwd and not os.path.isabs(path):
            path = os.path.join(cwd, path)
        glob_match = _GLOB.search(path)
        if not glob_match:
            return os.path.realpath(path)
        head = path[:glob_match.start()].rpartition("/")[0]
        return (os.path.realpath(head) if head else "") + path[len(head):]
    except (OSError, ValueError):
        return ""


def _names(path: str) -> tuple[str, ...]:
    return tuple(name for name in path.casefold().split(os.sep) if name)


def _wildcard(name: str) -> bool:
    """A glob component with enough fixed text to name something (a bare ``*`` names nothing)."""
    return bool(_GLOB.search(name)) and len(_GLOB.sub("", name)) >= GLOB_LITERALS


def _name_matches(name: str, protected: str) -> bool:
    if _GLOB.search(name):
        return _wildcard(name) and fnmatch.fnmatchcase(protected, name)
    return name == protected


def _default_state_root() -> str:
    """Where substack-tools keeps its state unless told otherwise: $XDG_STATE_HOME/substack-tools when that is
    absolute (as the package reads it), else ~/.local/state/substack-tools. The grants default to a folder here
    whatever the state directory setting says."""
    xdg = os.environ.get("XDG_STATE_HOME")
    if xdg and os.path.isabs(xdg):
        return os.path.join(xdg, STATE_NAME)
    return os.path.expanduser(os.path.join("~", ".local", "state", STATE_NAME))


def _state_root() -> str:
    """Where substack-tools keeps the account's cookies and the record of writes: its env var, else the
    default."""
    configured = (os.environ.get(STATE_ENV) or "").strip()
    return os.path.expanduser(configured) if configured else _default_state_root()


def _protected_roots() -> set[tuple[str, ...]]:
    """The directories Substack is reached through, as given and as resolved, as lower-case path components;
    read at each call."""
    home = os.path.expanduser("~")
    roots = {
        _state_root(),
        _default_state_root(),
        os.path.join(home, ".hermes", "plugins", STATE_NAME),
    }
    grants = os.environ.get(GRANTS_ENV)
    if grants:
        roots.add(os.path.expanduser(grants))
    return {_names(path) for root in roots for path in (os.path.abspath(root), os.path.realpath(root))}


def _has_protected_part(path: str) -> bool:
    """Whether a component of the resolved ``path`` is a protected directory name: a literal one only where
    the path up to and including it exists (a word like ``hermes/substack-tools`` that names a git ref resolves
    to nothing), a glob where it could name one."""
    parts = [part for part in path.split(os.sep) if part]
    for index, part in enumerate(parts):
        name = part.casefold()
        for protected in PROTECTED_PARTS:
            if _GLOB.search(name):
                if _name_matches(name, protected):
                    return True
            elif name == protected and os.path.lexists(os.sep + os.sep.join(parts[:index + 1])):
                return True
    return False


def _names_protected(text: str, roots: set[tuple[str, ...]], cwd: str | None = None) -> bool:
    """Whether the path ``text`` names (against ``cwd`` when relative) is, or is inside, a protected root
    (as given, existing or not) or a directory named like one that exists: a copy of the package under
    another profile's plugins, say. A glob counts when one of its components could name a protected
    directory."""
    resolved = _resolved(text, cwd)
    if _has_protected_part(resolved):
        return True
    names = _names(resolved)
    return any(len(names) >= len(root) and all(_name_matches(n, r) for n, r in zip(names, root))
               for root in roots)


def _words(command: str) -> list[str]:
    """The words of a shell line, quotes removed; a line that does not parse is split at spaces."""
    lexer = shlex.shlex(command, posix=True, punctuation_chars=True)
    lexer.whitespace_split = True
    try:
        return list(lexer)
    except ValueError:
        return command.split()


def _paths_of(word: str) -> list[str]:
    """A word as a path, and the value of an ``--option=value`` or ``NAME=value`` word as one."""
    return [word, word.partition("=")[2]] if "=" in word else [word]


def _word_paths(command: str, cwd: str | None, depth: int = 0) -> list[tuple[str, str | None]]:
    """Each path a word of the line may name, with the directory it resolves against: ``cwd``, or where
    the line's own ``cd`` or ``pushd`` moved to before it. A word holding a script (``bash -c '…'``) is read
    as a line of its own."""
    found, here, moving = [], cwd, False
    for word in _words(command):
        if depth < NESTED_DEPTH and re.search(r"\s", word):
            found.extend(_word_paths(word, here, depth + 1))
        found.extend((path, here) for path in _paths_of(word))
        if moving and not word.startswith("-"):
            moving = False
            if word[:1] not in SEPARATORS:
                here = _resolved(word, here) or here
        elif word in CD_COMMANDS:
            moving = True
    return found


def _terminal_cwd(args: dict, task_id: str, session_id: str) -> str | None:
    """Where the terminal runs this call: its ``workdir`` when given, else the directory the session
    is in; None when that cannot be told, and the text checks alone judge the call."""
    workdir = args.get("workdir")
    given = _expand(workdir) if isinstance(workdir, str) and workdir.strip() else ""
    if given and os.path.isabs(given):
        return given
    tracked = _tracked_cwd(task_id, session_id)
    if not tracked or not os.path.isabs(tracked):
        return None
    return os.path.join(tracked, given) if given else tracked


def _tracked_cwd(task_id: str = "", session_id: str = "") -> str | None:
    """The session's working directory as the terminal tool keeps it (``get_session_cwd`` in the
    runtime's tools/terminal_tool.py, written after each completed command by
    tools/terminal_tool_result.py ``finalize_foreground_result``), keyed as the terminal tool keys it:
    the current session key, else the task id. None when it cannot be read."""
    try:
        from tools.approval import get_current_session_key
        from tools.terminal_tool import get_session_cwd
        for key in (get_current_session_key(default=""), task_id, session_id):
            cwd = get_session_cwd(key) if key else None
            if isinstance(cwd, str) and cwd.strip():
                return cwd
    except Exception as exc:  # noqa: BLE001 - no record: the text checks judge the call
        logger.debug("substack-tools-guard: no tracked terminal cwd: %s", exc)
    return None


def _file_tool_bases(recorded: str | None) -> list[str | None]:
    """The directories a file tool's relative path may resolve against: the session's recorded
    directory (``recorded``), an absolute ``$TERMINAL_CWD`` and the process directory, the runtime's anchors
    in its order. Each is checked, so a path that resolves into the protected files under any of them is
    caught; ``[None]`` when none can be told (a relative word then resolves against the process directory)."""
    configured = os.environ.get("TERMINAL_CWD", "").strip()
    try:
        process = os.getcwd()
    except OSError:
        process = None
    bases: list[str | None] = []
    for base in (recorded, configured if os.path.isabs(configured) else None, process):
        if base and base not in bases:
            bases.append(base)
    return bases or [None]


def bypass(tool: str, args, cwd: str | None = None) -> str | None:
    """A block message when a terminal or file call would go around the tools, else None. ``cwd`` is
    the directory a terminal call runs in, against which its relative words resolve; for a file tool it is
    the session's recorded directory, one of the directories its relative paths resolve against.
    A pattern match on the call's text and on the real paths it names, not a sandbox."""
    args = args if isinstance(args, dict) else {}
    if tool != "terminal" and tool not in FILE_TOOLS:
        return None
    texts = list(_strings(args))
    paths = []
    patterns = (_PATHS,)
    bases = [cwd]
    if tool == "terminal":
        patterns += (_TERMINAL, _VARIABLES)
        command = args.get("command")
        if isinstance(command, str):
            if shell_commands.runs(command, CLIS, _CLI):
                return BYPASS_MESSAGE
            paths = _word_paths(command, cwd)
    else:
        bases = _file_tool_bases(cwd)
        cwd = None
    if any(pattern.search(text) for pattern in patterns for text in texts):
        return BYPASS_MESSAGE
    roots = _protected_roots()
    if cwd and _names_protected(cwd, roots):
        return CWD_MESSAGE
    if any(_names_protected(path, roots, here)
           for path, here in [*((text, base) for base in bases for text in texts), *paths]):
        return BYPASS_MESSAGE
    return None


def _block(message: str) -> dict[str, str]:
    return {"action": "block", "message": message}


def _check(tool: str, args, task_id: str = "", session_id: str = ""):
    if tool.startswith(PREFIX):
        write = _is_write(tool)
        if _inbound_peer():
            if write:
                return _block(f"{tool} is not available to inbound A2A requests")
            if _profile_name() != A2A_READER:
                return _block(A2A_MESSAGE.format(tool=tool))
        if write:
            reason = human_gate.no_human()
            if reason:
                return _block(human_gate.refusal(tool, reason))
        return None
    if tool == "terminal" or tool in FILE_TOOLS:
        if tool == "terminal":
            cwd = _terminal_cwd(args, task_id, session_id) if isinstance(args, dict) else None
        else:
            cwd = _tracked_cwd(task_id, session_id)
        message = bypass(tool, args, cwd=cwd)
        if message:
            return _block(message)
    return None


def gate(tool_name="", args=None, **kwargs):
    """pre_tool_call: a block for a substack-tools write nobody can answer, for a write of an inbound A2A
    request, for a read of one outside the Marketer, and for ways around the tools. Where the check itself
    fails, every ``substack_*`` tool, the terminal and the file tools are blocked and every other call goes on."""
    tool = tool_name if isinstance(tool_name, str) else ""
    try:
        return _check(tool, args, str(kwargs.get("task_id") or ""), str(kwargs.get("session_id") or ""))
    except Exception as exc:  # noqa: BLE001 - fail closed for what the guard protects
        logger.warning("substack-tools-guard could not check %s: %s", tool, exc)
        guarded = tool.startswith(PREFIX) or tool == "terminal" or tool in FILE_TOOLS
        return _block(UNCHECKED_MESSAGE) if guarded else None


def register(ctx):
    ctx.register_hook("pre_tool_call", gate)
    for tool, methods in METHODS.items():
        schema = {
            "name": tool,
            "parameters": {
                "type": "object",
                "properties": {"method": {"type": "string", "enum": list(methods)}},
            },
        }
        tool_preview.enums(tool, schema, "method")
    for tool, label in LABELS.items():
        tool_preview.fixed(tool, label)
