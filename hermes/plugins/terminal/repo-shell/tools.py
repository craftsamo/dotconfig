"""The ways in and out of repo-shell, as tools: ``repository_open``, ``repository_deliver`` and ``run_outside``."""

from __future__ import annotations

from collections.abc import Callable
import functools
import hashlib
import importlib.util
import itertools
import json
import os
from pathlib import Path
import re
import sys
import threading
import time


def _load(name: str, path: Path):
    if name not in sys.modules:
        spec = importlib.util.spec_from_file_location(name, path)
        module = importlib.util.module_from_spec(spec)
        sys.modules[name] = module
        spec.loader.exec_module(module)
    return sys.modules[name]


HERE = Path(__file__).resolve().parent
SHARED = HERE.parents[1] / "_shared"
shell = _load("hermes_repo_shell_shell", HERE / "shell.py")
delivery = _load("hermes_repo_shell_delivery", HERE / "delivery.py")
places, gates = shell.places, delivery.gates
approval_tier = _load("hermes_approval_tier", SHARED / "approval_tier.py")
card = _load("hermes_card", SHARED / "card.py")
daily_count = _load("hermes_daily_count", SHARED / "daily_count.py")
human_gate = _load("hermes_human_gate", SHARED / "human_gate.py")
wakes = _load("hermes_opencode_tools_wakes", HERE.parents[1] / "guards" / "opencode-tools-guard" / "wakes.py")
Failed = gates.Failed

PLUGIN = "repo-shell"
TOOLSET = "repo_shell"
OPEN, DELIVER, OUTSIDE = "repository_open", "repository_deliver", "run_outside"
# The ways in, besides the person's own turn, on which a branch of their own repository goes out without a card.
DOORS = frozenset({human_gate.BOT_AUTHOR, human_gate.BOT_ROOM, human_gate.CRON, human_gate.KANBAN,
                   human_gate.KANBAN_WAKE, "webhook"})
IDLE_SECONDS = 30 * 24 * 3600
OUTSIDE_SECONDS, OUTSIDE_MOST = 180, 900
WIDE_ROOM = re.compile(r"[^\S\n]{9,}")
# What a gate notes beside its copies (``gates.COPIES``): the branches this agent made on GitHub, each with the commit
# it sent last.
OWN_BRANCHES = "own-branches"
# What a model of another maker reads before it leaves, and the word for a change that touches none of it.
RISKS, NO_RISK = ("access", "money", "stored data", "concurrency", "unknown cause"), "none"

OPEN_SCHEMA = {
    "name": OPEN,
    "description": (
        "Open a copy of a GitHub repository to work in, as GitHub has it now: every file may be changed there, and "
        "checks, builds and commits run there. Give a new branch's name to start one from the default branch (or from "
        "base), a branch that is on GitHub to go on with it, a pull request's number to work on its branch, or none of "
        "these to read and run the default branch. Returns the copy's folder; one that is there already comes back as "
        "it was left. The person's own checkouts are for reading. The copy's .git/config and OpenCode's settings at "
        "its top (opencode.json, .opencode/ but its skills, agents and commands) are closed: a change to these is the "
        "person's to make, so say in your answer that it is needed. .opencode/agents and .opencode/commands take "
        "plain files alone, no folder or link, since OpenCode sends on what a link there leads to. A copy nobody "
        "touched for 30 days is removed, unless it holds work that GitHub never had."),
    "parameters": {
        "type": "object",
        "properties": {
            "repository": {"type": "string", "description": "owner/name, its address on GitHub, or the path of the "
                                                            "person's checkout"},
            "branch": {"type": "string", "description": "The branch to work on, new or on GitHub"},
            "base": {"type": "string", "description": "The branch a new one starts from (default: the default branch)"},
            "pull_request": {"type": "integer", "minimum": 1, "description": "Work on this pull request's branch"},
        },
        "required": ["repository"],
        "additionalProperties": False,
    },
}
DELIVER_SCHEMA = {
    "name": DELIVER,
    "description": (
        "Send a copy's branch to GitHub and open its pull request, or bring the open one up to date with new commits, "
        "a new title or body. Commit first: what is not committed stays. On the person's own repositories this needs "
        "no approval; on any other one a card shows the person the words. A branch rewritten by a rebase goes out if "
        "you made it. Never sends the default branch, never merges. Refused: a secret in any commit, a change to "
        "access, money, stored data or concurrency and a fix whose cause had to be found without their review, and in "
        "a turn the person did not start a mention of somebody in the title or the body. Returns the pull request's "
        "address."),
    "parameters": {
        "type": "object",
        "properties": {
            "path": {"type": "string", "description": "The copy's folder"},
            "touches": {"type": "array", "items": {"type": "string", "enum": [*RISKS, NO_RISK]}, "minItems": 1,
                        "description": "What the change touches: access (who may do or see what), money, stored data "
                                       "(what a program writes to read it back later, a small file of its own too), "
                                       "concurrency (two runs at once, a lock), unknown cause (it mends a fault whose "
                                       "cause had to be found), or none of these"},
            "review": {"type": "string",
                       "description": "What a run in the role `review` found in this change and what you did about "
                                      "it. Needed unless the change touches none. It is sent nowhere: tell the "
                                      "person in your answer too"},
            "title": {"type": "string", "description": "The pull request's title (needed for a new one)"},
            "body": {"type": "string", "description": "The pull request's body in Markdown (needed for a new one)"},
            "base": {"type": "string", "description": "The branch it goes into (default: the default branch)"},
            "draft": {"type": "boolean", "description": "Open it as a draft"},
            "labels": {"type": "array", "items": {"type": "string"}, "description": "Labels the repository has"},
            "assign": {"type": "boolean", "description": "Assign the person, where this repository's pull requests "
                                                         "have an assignee"},
        },
        "required": ["path", "touches"],
        "additionalProperties": False,
    },
}
OUTSIDE_SCHEMA = {
    "name": OUTSIDE,
    "description": (
        "Run one command on the person's Mac outside the sandbox, with their rights, logins and network: a deploy or a "
        "release by its CLI, Docker, launchd, the keychain, an update of a checkout or a tool. The person sees the "
        "whole command on a card and answers it, so this runs only in a turn they started. Whatever the terminal can "
        "do, do there. Each call is one more card for them: think first of all the request needs from out there, and "
        "ask for it in one command."),
    "parameters": {
        "type": "object",
        "properties": {
            "command": {"type": "string", "description": "The whole command, short enough for a card"},
            "folder": {"type": "string", "description": "The folder it runs in"},
            "purpose": {"type": "string", "description": "What it does and how it is undone, in the person's language, "
                                                         "for the card"},
            "seconds": {"type": "integer", "minimum": 1, "maximum": OUTSIDE_MOST,
                        "description": f"How long it may take (default {OUTSIDE_SECONDS})"},
        },
        "required": ["command", "folder", "purpose"],
        "additionalProperties": False,
    },
}


def _call_id() -> str:
    """The id of the tool call being executed, the same that ``pre_tool_call`` got."""
    from tools.approval_context import _approval_tool_call_id
    return _approval_tool_call_id.get() or ""


def _session_id() -> str:
    """The id of the chat or the run the call belongs to: a call's own id is unique there alone."""
    from tools.approval_context import _approval_session_id
    return _approval_session_id.get() or ""


def _this_call() -> str:
    """The tool call being executed, by the name ``ask`` notes it under."""
    return daily_count.call_id(_session_id(), _call_id())


def _text(args: dict, key: str) -> str:
    value = args.get(key)
    return value.strip() if isinstance(value, str) else ""


def _review_missing(args: dict) -> str:
    """What a delivery still has to say about its review, nothing where it is all there: what the change touches, and
    for a risk what the review found."""
    touches = args.get("touches")
    if isinstance(touches, str):
        touches = [touches]
    if not isinstance(touches, list) or not touches or any(word not in (*RISKS, NO_RISK) for word in touches):
        return f"say in `touches` what the change touches: {', '.join(RISKS)}, or {NO_RISK}."
    named = [risk for risk in RISKS if risk in touches]
    if not named or _text(args, "review"):
        return ""
    return (f"no review is named, and this change needs one ({', '.join(named)}). Give the request and the diff to a "
            "run in the role `review` in this copy, judge what it finds, and say in `review` what that was.")


def _unattended() -> str | None:
    """Why nobody reads first what a delivery of this turn publishes, or None in the person's own turn, a spoken one
    included. A turn that a command in the background woke is nobody's, and so is one Hermes starts by itself in the
    agent's chat, such as a ``/loop`` tick, though a card could be answered there."""
    return human_gate.no_human() or wakes.unasked()


def folder_name(gate, branch: str) -> str:
    """The folder of the branch's copy, below its repository's. Of two branches whose names come to one folder, as
    ``fix/a`` and ``fix-a`` do, the later one gets a number; the disk does not tell capitals apart."""
    made, plain = gate.noted(gates.COPIES, {}), re.sub(r"[^A-Za-z0-9._-]+", "-", branch).strip(".-") or "branch"
    names = itertools.chain((plain,), (f"{plain}-{number}" for number in itertools.count(2)))
    return next(name for name in names if made.get(name.lower(), {"branch": branch})["branch"] == branch)


def _is_emptied(folder: Path) -> bool:
    """Whether a copy's content is gone, as ``rm -rf`` of it leaves one: no HEAD, and at its top nothing but the folders
    that hold what is closed."""
    return (folder.is_dir() and not os.path.lexists(folder / ".git/HEAD")
            and all(entry.name.lower() in (".git", places.SETTINGS_FOLDER) for entry in folder.iterdir()))


class Doors:
    """The three tools for one agent, by its settings."""

    def __init__(self, settings) -> None:
        self.settings = settings
        self._asked: dict[str, str] = {}  # what a card showed, by the chat and the call it was for
        self._guard = threading.Lock()

    # Opening

    def _gate(self, ground, repository):
        return gates.Gate(ground.places.gate(repository), repository.address)

    def open(self, args: dict) -> dict:
        repository = places.repository(_text(args, "repository"))
        if not repository:
            raise Failed("repository is owner/name, its address on GitHub, or the path of the person's checkout.")
        ground = shell.ground(self.settings)
        gate = self._gate(ground, repository)
        self._remove_idle(ground)
        gates.check_name(repository)
        with gate.held():
            gate.refresh()
            branch, base, start, follows = self._starting_point(gate, repository, args)
            folder = ground.places.copy_folder(repository, folder_name(gate, branch))
            if folder.exists() and self._is_to_make_anew(ground, gate, folder):
                gates.remove_copy(ground.places.copies, folder)
            if folder.exists():
                branch, start = delivery.branch_of(folder), None
                result = f"was there{'' if branch else ', on no branch'}: git fetch in it brings what GitHub has now"
                if not gate.notes_closed(folder):
                    result += f". It was {gates.FROM_BEFORE}"
            else:
                copy = places.Copy(repository, folder)
                gates.put_copy(ground.places.copies, folder, ground.places.own / "making",
                               lambda made: gate.clone(made, copy, branch, start, follows))
                result = "new"
                self._note_new_copy(gate, folder, branch, start)
        return {"path": str(folder), "branch": branch, "base": base, "head": start, "result": result}

    def _is_to_make_anew(self, ground, gate, folder: Path) -> bool:
        """Whether the copy in ``folder`` is none to go on with: it was emptied, or it is not noted as one with closed
        settings and holds no work. One that lost its HEAD and holds files stays: git cannot tell what they are."""
        if not os.path.lexists(folder / ".git/HEAD"):
            return _is_emptied(folder)
        if gate.notes_closed(folder):
            return False
        return not self._holds_work(ground, folder)

    @staticmethod
    def _note_new_copy(gate, folder: Path, branch: str, start: str | None) -> None:
        """Note a copy made now. What was noted of an earlier one in its folder goes."""
        made = {"branch": branch, "on_github": [start] if start else [], "closed": True}
        gate.note(gates.COPIES, {**gate.noted(gates.COPIES, {}), folder.name.lower(): made})

    @staticmethod
    def _note_copy(gate, folder: Path, branch: str, commit: str | None) -> None:
        """Note that GitHub has ``commit`` of a copy, beside the one the copy started from."""
        copies = gate.noted(gates.COPIES, {})
        known = copies.setdefault(folder.name.lower(), {"branch": branch, "on_github": []})
        known["on_github"] = [*known["on_github"][:1], *([commit] if commit else [])]
        gate.note(gates.COPIES, copies)

    @staticmethod
    def _starting_point(gate, repository, args: dict) -> tuple[str, str, str | None, bool]:
        """The branch, the one it goes into, the commit it starts at (none in an empty repository), and whether GitHub
        has it."""
        default = gate.default_branch()
        branch, base = _text(args, "branch"), _text(args, "base") or default
        if number := args.get("pull_request"):
            pull = gates.github("GET", f"repos/{repository}/pulls/{number}")
            base = pull["base"]["ref"]
            if ((pull["head"]["repo"] or {}).get("full_name") or "").lower() != str(repository).lower():
                return f"pull-{number}", base, gate.fetch_pull_request(number), False
            branch = pull["head"]["ref"]
        branch = branch or default
        if not gates.BRANCH.fullmatch(branch):
            raise Failed(f"{branch!r} is no name for a branch.")
        there = gate.tip(f"{gates.HEADS}{branch}")
        start = there or gate.tip(f"{gates.HEADS}{base}")
        if not start and not gate.is_empty():
            raise Failed(f"{repository} has no branch {base}.")
        return branch, base, start, bool(there)

    def _remove_idle(self, ground) -> None:
        copies = ground.places.copies
        for folder in copies.glob("*/*/*"):
            traces = [folder, *(folder / ".git" / name for name in ("index", "HEAD", "logs/HEAD"))]
            touched = max((trace.lstat().st_mtime for trace in traces if trace.exists()), default=0)
            if (time.time() - touched > IDLE_SECONDS
                    and (_is_emptied(folder) or not self._holds_work(ground, folder, tidy=True))):
                gates.remove_copy(copies, folder)

    def _holds_work(self, ground, folder: Path, tidy: bool = False) -> bool:
        """Whether a copy holds something that GitHub never had, or git cannot tell. With ``tidy``, what the repository
        of one that does ignores goes, since dependencies and builds take the room and are made again."""
        gate = self._gate(ground, ground.places.copy_at(folder).repository)
        known = gate.noted(gates.COPIES, {}).get(folder.name.lower(), {}).get("on_github", [])
        git = functools.partial(gates.git, ground.sandboxed("git"), folder)
        try:
            if not (git("status", "--porcelain") or git("rev-list", "--max-count=1", "HEAD", "--all", "--not",
                                                        "--remotes", "--tags", *known)):
                return False
            if tidy:
                git("clean", "--quiet", "-ffdX")
        except Failed:
            pass
        return True

    # Delivering

    def _look(self, args: dict):
        if missing := _review_missing(args):
            raise Failed(missing)
        ground = shell.ground(self.settings)
        copy = ground.places.copy_at(Path(_text(args, "path")).expanduser().resolve())
        if not copy or not copy.folder.is_dir():
            raise Failed(f"path is the folder of a copy that {OPEN} made, below {ground.places.copies}.")
        labels = args.get("labels") or []
        words = delivery.Words(_text(args, "title"), _text(args, "body"), _text(args, "base"), bool(args.get("draft")),
                               tuple(label for label in labels if isinstance(label, str)), bool(args.get("assign")))
        gate = self._gate(ground, copy.repository)
        gates.check_name(copy.repository)
        with gate.held():
            found = delivery.look(copy, gate, words, ground.sandboxed("git-upload-pack"))
            delivery.refuse(found, gate.noted(OWN_BRANCHES, {}).get(found.branch),
                            self.settings.checks.get(str(copy.repository).lower()))
        return ground, found

    def _count_without_card(self, ground, found, call: str) -> None:
        """Let a delivery through that no card was shown for, and count it before it runs. Raises for any other."""
        a_day = self.settings.deliveries_per_day
        if reason := human_gate.automatic_turn(allow=DOORS):
            raise Failed(human_gate.refusal(DELIVER, reason))
        if found.copy.repository.owner.lower() not in self.settings.owners or not a_day:
            raise Failed("it needs the person's yes on a card, and none was shown. Call it again.")
        if unattended := _unattended():
            if waits := self._waits_for_the_person(found):
                raise Failed(f"{waits}, so it goes out only in a turn the person started ({unattended}). Say in your "
                             "answer what waits, and in which folder.")
            names = gates.others_mentioned(found.copy.repository, (found.words.title, found.words.body),
                                           self.settings.owners)
            if names:
                raise Failed(f"GitHub would notify {', '.join(names[:delivery.LISTED])} in the person's name, and "
                             f"nobody reads the words first in this turn ({unattended}). Leave such a name out, or put "
                             "it in code marks, and call it again.")
        used = daily_count.add(ground.places.own, "deliveries", a_day, call)
        if used is not None:
            raise Failed(f"{used} of today's {a_day} deliveries without a card are used, and the next ones open at "
                         "midnight. Say in your answer what waits, and in which folder.")

    @staticmethod
    def _waits_for_the_person(found) -> str:
        """What a delivery does that may be more than a proposal, nothing where it is one."""
        if found.touches_workflows:
            return "it changes a workflow of this repository's CI, which works there with its secrets"
        if found.there and not found.pull_request and found.branch not in found.gate.noted(OWN_BRANCHES, {}):
            return (f"{found.branch} was on GitHub before with no pull request open from it, and something may be live "
                    "there")
        return ""

    def deliver(self, args: dict) -> dict:
        ground, found = self._look(args)
        call = _this_call()
        with self._guard:
            shown = self._asked.pop(call, None)
        if shown is None:
            self._count_without_card(ground, found, call)
        elif shown != delivery.digest_of(found):
            raise Failed("the branch or GitHub changed after the card was shown. Call it again for a new one.")
        with found.gate.held():
            # The lock was let go since the look, and the branch may have moved. A push learns that by its lease. Where
            # there is nothing to push the gate tells it: what was seen is old then, and the notes stay as they are. It
            # is asked before the sending: a read that fails after it would keep what reached GitHub out of the notes.
            is_current = found.commit != found.there or found.gate.tip(f"{gates.HEADS}{found.branch}") == found.commit
            told = delivery.send(found)
            if is_current:
                own = found.gate.noted(OWN_BRANCHES, {})
                if not found.there or found.branch in own:
                    found.gate.note(OWN_BRANCHES, {**own, found.branch: found.commit})
                self._note_copy(found.gate, found.copy.folder, found.branch, found.commit)
        return told

    def _goes_without_card(self, args: dict) -> bool:
        """Whether this delivery is one of the day's number. Where nobody could answer a card none is shown for a spent
        number, and the tool says so itself."""
        a_day, ground = self.settings.deliveries_per_day, shell.ground(self.settings)
        copy = ground.places.copy_at(Path(_text(args, "path")).expanduser().resolve())
        if not a_day or not copy or copy.repository.owner.lower() not in self.settings.owners:
            return False
        return bool(human_gate.automatic_turn()) or daily_count.used(ground.places.own, "deliveries") < a_day

    def _ask_to_deliver(self, args: dict, call: str) -> dict | None:
        """The card of a delivery that needs one, None for one that needs none."""
        if self._goes_without_card(args):
            return None
        if refusal := human_gate.write_refusal(DELIVER):
            return {"action": "block", "message": refusal}
        _, found = self._look(args)
        facts, digest = delivery.card_facts(found), delivery.digest_of(found)
        effect = (card.DANGER, "commits that are on GitHub go") if found.rewrites else (card.CAUTION, "others see it")
        shown = card.compose(
            "GitHub", "Send a branch and its pull request", effect,
            (("Repository", facts["repository"]), ("Branch", facts["branch"]), ("Title", found.words.title or None),
             ("Files changed", facts["files"])),
            sections=(("Commits", [f"- {card.line(subject, 90)}" for subject in facts["commits"]]),),
            text=found.words.body, text_label="Body")
        return self._asking(DELIVER, call, digest, shown)

    # Outside

    def outside(self, args: dict) -> dict:
        with self._guard:
            shown = self._asked.pop(_this_call(), None)
        if shown != _command_digest(args):
            raise Failed("it needs the person's yes on a card, and none was shown for this command. Call it again.")
        from agent.redact import redact_terminal_output
        from terminal_backends.local import LocalEnvironment
        command, seconds = args["command"], args.get("seconds") or OUTSIDE_SECONDS
        environment = LocalEnvironment(cwd=str(_folder(args)), timeout=seconds)
        try:
            done = environment.execute(command, bounded_capture=True)
        finally:
            environment.cleanup()
        return {"exit_code": done["returncode"], "output": redact_terminal_output(done["output"], command)}

    def _ask_to_run(self, args: dict, call: str) -> dict:
        if refusal := human_gate.write_refusal(OUTSIDE):
            return {"action": "block", "message": refusal}
        command, purpose = _text(args, "command"), _text(args, "purpose")
        if not command or not purpose or not _folder(args).is_dir():
            raise Failed("give the command, a folder that is there, and what the command is for.")
        digest = _command_digest(args)
        shown = card.compose(
            "This Mac", "Run a command outside the sandbox", (card.CAUTION, card.line(purpose, 200)),
            (("Folder", str(_folder(args))),), sections=(("Command", _shown_lines(command)),))
        return self._asking(OUTSIDE, call, digest, shown)

    # Both

    def _asking(self, tool: str, call: str, digest: str, shown: str) -> dict:
        """The card, and a note of what it covers, by which the tool tells that this very call was asked about."""
        with self._guard:
            self._asked[call] = digest
        key = approval_tier.each_key(PLUGIN, tool, hashlib.sha256(digest.encode()).hexdigest()[:32])
        return {"action": "approve", "message": shown, "rule_key": key}

    def ask(self, tool_name="", args=None, tool_call_id="", session_id="", **_call) -> dict | None:
        """pre_tool_call: the card of a call that needs one, or a block. Where a card cannot be built the call is
        blocked, since the runtime lets one go on whose hook failed."""
        asks = {DELIVER: self._ask_to_deliver, OUTSIDE: self._ask_to_run}.get(tool_name)
        if not asks:
            return None
        try:
            if refusal := human_gate.child_refusal(tool_name):
                return {"action": "block", "message": refusal}
            return asks(args if isinstance(args, dict) else {}, daily_count.call_id(session_id, tool_call_id))
        except Exception as exc:  # noqa: BLE001 - fail closed
            return {"action": "block", "message": f"{tool_name}: not run. {exc}"}


def _folder(args: dict) -> Path:
    return Path(_text(args, "folder")).expanduser()


def _shown_lines(command: str) -> list[str]:
    """The lines of a command as a card shows them. Room that would push a part of it out of sight is told instead."""
    return [WIDE_ROOM.sub(lambda room: f" ⟨{len(room[0])} spaces⟩ ", line)
            for line in command.splitlines() if line.strip()]


def _command_digest(args: dict) -> str:
    return json.dumps([args.get("command"), str(_folder(args)), args.get("purpose"), args.get("seconds")])


def handler(name: str, act: Callable[[dict], dict]) -> Callable[..., str]:
    """A tool's handler: what ``act`` tells as JSON, or why it did nothing."""
    @functools.wraps(act)
    def handle(args, **_context) -> str:
        try:
            told = act(args if isinstance(args, dict) else {})
        except Failed as exc:
            told = {"error": f"{name}: not done: {exc}"}
        return json.dumps(told, ensure_ascii=False)
    return handle
