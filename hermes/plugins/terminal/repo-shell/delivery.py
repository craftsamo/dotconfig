"""What ``repository_deliver`` looks at and does: a branch of a copy, taken into the gate, read there, and sent to
GitHub with its pull request."""

from __future__ import annotations

from collections.abc import Sequence
import importlib.util
import json
from pathlib import Path
import sys
import tempfile
from typing import NamedTuple
from urllib.parse import quote


def _load(name: str, path: Path):
    if name not in sys.modules:
        spec = importlib.util.spec_from_file_location(name, path)
        module = importlib.util.module_from_spec(spec)
        sys.modules[name] = module
        spec.loader.exec_module(module)
    return sys.modules[name]


HERE = Path(__file__).resolve().parent
gates = _load("hermes_repo_shell_gate", HERE / "gate.py")
leaks = _load("hermes_repo_shell_leaks", HERE / "leaks.py")
Failed = gates.Failed

HEAD_REFERENCE = "ref: refs/heads/"
WORKFLOWS = (".github/workflows/", ".github/actions/")
LISTED = 20


class Words(NamedTuple):
    """What the agent wrote for the pull request; an empty field leaves what is there."""

    title: str = ""
    body: str = ""
    base: str = ""
    draft: bool = False
    labels: tuple[str, ...] = ()
    assign: bool = False


class Delivery(NamedTuple):
    """A branch as it would go out."""

    copy: object                # places.Copy
    gate: object                # gate.Gate
    branch: str
    commit: str
    there: str | None           # the commit the branch has on GitHub
    default: str
    commits: list               # gate.Commit, those GitHub does not have
    files: list[str]            # that these change
    pull_request: dict | None   # the open one from this branch
    words: Words

    @property
    def base(self) -> str:
        return self.words.base or (self.pull_request["base"]["ref"] if self.pull_request else self.default)

    @property
    def is_first(self) -> bool:
        """Whether it fills an empty repository, where there is nothing a pull request could go into."""
        return self.gate.is_empty()

    @property
    def rewrites(self) -> bool:
        """Whether commits that GitHub has on this branch would go."""
        return bool(self.there) and not self.gate.contains(self.commit, self.there)

    @property
    def touches_workflows(self) -> bool:
        return any(name.startswith(WORKFLOWS) for name in self.files)


def branch_of(copy: Path) -> str | None:
    """The branch a copy is on, None where it is on none; read as a file, since no git is started there."""
    head = Path(copy, ".git/HEAD")
    if head.is_symlink() or not head.is_file():  # a command may have put a link or a pipe there
        raise Failed(f"{copy} is no copy that repository_open made.")
    said = head.read_text(encoding="utf-8", errors="replace").strip()
    return said.removeprefix(HEAD_REFERENCE) if said.startswith(HEAD_REFERENCE) else None


def look(copy, gate, words: Words, sandboxed: Sequence[str]) -> Delivery:
    """Take the branch into the gate and see what it would change on GitHub."""
    branch = branch_of(copy.folder)
    if not branch:
        raise Failed("the copy is on no branch: make one there (git switch -c <branch>).")
    if not gates.BRANCH.fullmatch(branch):
        raise Failed(f"{branch!r} is no name for a branch that others work with.")
    gate.refresh()
    commit = gate.take(copy.folder, branch, sandboxed)
    owner, name = copy.repository
    open_ones = gates.github("GET", f"repos/{owner}/{name}/pulls?state=open&head={owner}:{quote(branch, safe='')}")
    return Delivery(copy, gate, branch, commit, gate.tip(f"{gates.HEADS}{branch}"), gate.default_branch(),
                    gate.commits(commit), gate.changed_files(commit), open_ones[0] if open_ones else None, words)


def refuse(delivery: Delivery, sent: str | None, check: str | None) -> None:
    """Raise ``Failed`` for what must not go out, whoever asked. ``sent`` is the commit this agent sent to the branch
    last. ``check`` is a program of the person's for this repository: it gets ``range <commit> --not
    --glob=refs/heads/*`` in the gate and ``message <file>`` for the words."""
    words, commit = delivery.words, delivery.commit
    if not delivery.commits and delivery.pull_request and words == Words():
        raise Failed("GitHub has all of it already.")
    if delivery.branch == delivery.default and not delivery.is_first:
        raise Failed(f"{delivery.branch} is the branch everybody builds on: put the work on one of its own "
                     "(git switch -c <branch>) and deliver that.")
    if not delivery.commits and not delivery.there:
        raise Failed("the branch holds no commit that GitHub does not have.")
    if not delivery.pull_request and not delivery.is_first and not (words.title and words.body):
        raise Failed("a new pull request needs a title and a body.")
    if delivery.base != delivery.default and not delivery.gate.tip(f"{gates.HEADS}{delivery.base}"):
        raise Failed(f"the base {delivery.base} is no branch on GitHub.")
    if delivery.rewrites and delivery.there != sent:
        raise Failed("commits that somebody else put on this branch would go: git fetch, put your work on top of "
                     f"origin/{delivery.branch}, and deliver again.")
    said = {"the pull request's words": f"{words.title}\n{words.body}",
            "a commit message": delivery.gate.messages(commit) if delivery.commits else ""}
    found = [*leaks.secret_files(delivery.files),
             *leaks.found(delivery.gate.patches(commit) if delivery.commits else ()),
             *(f"{where} ({kind})" for where, text in said.items() for kind in leaks.kinds(text))]
    if found:
        raise Failed("a secret would leave with it: " + ", ".join(found[:LISTED]) + ". Take it out of every commit "
                     "that has it, not only out of the last.")
    if check and delivery.commits:
        delivery.gate.check(check, "range", commit, *gates.UNPUBLISHED)
    if check and (words.title or words.body):
        with tempfile.NamedTemporaryFile("w", encoding="utf-8", suffix=".md") as file:
            file.write(f"{words.title}\n\n{words.body}\n")
            file.flush()
            delivery.gate.check(check, "message", file.name)


def send(delivery: Delivery) -> dict:
    """Push the branch where GitHub lacks something of it, and open or change its pull request."""
    owner, name = delivery.copy.repository
    pulls, words = f"repos/{owner}/{name}/pulls", delivery.words
    pushed = delivery.commit != delivery.there
    told = {"branch": delivery.branch, "head": delivery.commit,
            "pushed": [f"{commit.sha[:9]} {commit.subject}" for commit in delivery.commits] if pushed else []}
    is_first = delivery.is_first
    if pushed:
        delivery.gate.push(delivery.commit, delivery.branch, delivery.there)
    if is_first:
        return {**told, "result": "the repository's first branch: it has no pull request"}
    try:
        if delivery.pull_request:
            changed = {key: value for key, value in (("title", words.title), ("body", words.body), ("base", words.base))
                       if value}
            shown = (gates.github("PATCH", f"{pulls}/{delivery.pull_request['number']}", **changed) if changed
                     else delivery.pull_request)
        else:
            shown = gates.github("POST", pulls, title=words.title, body=words.body, head=delivery.branch,
                                 base=delivery.base, draft=words.draft)
    except Failed as exc:
        raise Failed(f"the branch is on GitHub as you have it, its pull request is not. {exc}") from None
    told |= {"base": delivery.base, "pull_request": shown["html_url"], "number": shown["number"],
             "result": "updated" if delivery.pull_request else "opened"}
    missed = _dress(f"repos/{owner}/{name}", shown["number"], words)
    return {**told, "not_done": missed} if missed else told


def _dress(repository: str, number: int, words: Words) -> list[str]:
    """Give the pull request its labels and the person as its assignee. It is there already, so what fails is told."""
    missed, issue = [], f"{repository}/issues/{number}"
    for label in words.labels:
        try:
            gates.github("GET", f"{repository}/labels/{quote(label, safe='')}")  # one GitHub lacks it would make
            gates.github("POST", f"{issue}/labels", labels=[label])
        except Failed as exc:
            missed.append(f"label {label}: {exc}")
    if words.assign:
        try:
            gates.github("POST", f"{issue}/assignees", assignees=[gates.github("GET", "user")["login"]])
        except Failed as exc:
            missed.append(f"assignee: {exc}")
    return missed


def card_facts(delivery: Delivery) -> dict:
    """What a card shows of it, for a person who has only the card to go by."""
    shown = [commit.subject for commit in delivery.commits[:LISTED]]
    if len(delivery.commits) > LISTED:
        shown.append(f"and {len(delivery.commits) - LISTED} more")
    return {"repository": str(delivery.copy.repository), "branch": f"{delivery.branch} → {delivery.base}",
            "commits": shown, "files": len(delivery.files)}


def digest_of(delivery: Delivery) -> str:
    """All that a yes on a card covers, as text."""
    return json.dumps([str(delivery.copy.repository), delivery.branch, delivery.commit, delivery.there, delivery.words],
                      ensure_ascii=False)
