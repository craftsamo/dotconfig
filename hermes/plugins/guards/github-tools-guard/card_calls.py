"""card_calls: what an issue or a comment that a Kanban card's run files may hold.

Such a text is public at once where the repository is, in the person's name, and nobody reads it first. ``look`` judges
what the call itself shows; ``ask`` judges what only GitHub and the person's own program can tell, and is asked once a
kept answer let the call on; ``take`` then counts the call against the day's number. Whose repositories are the person's
and which program looks at one are the settings of ``terminal/repo-shell`` in the running profile's ``config.yaml``. All
three raise ``Refused``, whose text is the whole message of the block.
"""

from __future__ import annotations

from collections.abc import Mapping
import importlib.util
from pathlib import Path
import re
import sys
import tempfile
from typing import NamedTuple

import hermes_yaml as yaml

PLUGINS = Path(__file__).resolve().parents[2]
REPO_SHELL = PLUGINS / "terminal" / "repo-shell"
SHELL_KEY = "terminal/repo-shell"
CREATE, COMMENT = "github_issue_create", "github_issue_comment"
# The arguments a card's call may give. Any other that holds something is refused, one a later release adds included.
ARGUMENTS = {CREATE: ("repo", "title", "body", "labels"), COMMENT: ("repo", "issue", "body")}
NAMES_SHOWN = 5             # how many names of a kind a message lists
CHECK_SECONDS = 20          # the runtime drops a hook after 30, and blocks every tool call while it skips a guard
FILINGS_PER_DAY = 20        # the issues and comments that cards file, both together
COUNT_FOLDER = Path("plugin-data", "github-tools-guard")     # in the agent's home, so each agent has its own number
COUNTED_IN = "filings"
# A slash and a letter where a workflow or a bot looks for its command: at the start or after a blank, U+FEFF being one
# to JavaScript. They read the text as it is written, so code counts too.
_COMMAND = re.compile(r"(?<![^\s\ufeff])/[A-Za-z][\w-]*")

# The forms a repository and an issue are read in, and no others: the package reads an address as a browser does, so
# what follows one (``..`` above all) could lead it to another repository than the one seen here.
_PAIR = r"([^/\s#?]+)/([^/\s#?]+)"
_REPOSITORY = re.compile(rf"(?:https://github\.com/)?{_PAIR}")
_NUMBER = re.compile(r"#?([0-9]+)")
_ISSUES = (re.compile(rf"{_PAIR}#([0-9]+)"),
           re.compile(rf"https://github\.com/{_PAIR}/issues/([0-9]+)(?:/|#issuecomment-[0-9]+)?"))

# Who a comment on an issue would tell of it.
_PEOPLE = """query($owner: String!, $name: String!, $number: Int!) {
  viewer { login }
  repository(owner: $owner, name: $name) {
    issue(number: $number) {
      author { __typename login }
      participants(first: 100) { totalCount nodes { login } }
      assignees(first: 100) { totalCount nodes { login } }
    }
  }
}"""


def _load(name: str, path: Path):
    if name not in sys.modules:
        spec = importlib.util.spec_from_file_location(name, path)
        module = importlib.util.module_from_spec(spec)
        sys.modules[name] = module
        spec.loader.exec_module(module)
    return sys.modules[name]


places = _load("hermes_repo_shell_places", REPO_SHELL / "places.py")
gates = _load("hermes_repo_shell_gate", REPO_SHELL / "gate.py")
leaks = _load("hermes_repo_shell_leaks", REPO_SHELL / "leaks.py")
daily_count = _load("hermes_daily_count", PLUGINS / "_shared" / "daily_count.py")


class Refused(Exception):
    """A call of a card's run that is not made; its text is the whole message."""

    def __init__(self, tool: str, reason: str, mend: str | None = None) -> None:
        then = mend or "Leave the text in the card's folder and say in the summary what waits."
        super().__init__(f"{tool}: not done. {reason.rstrip('.')}. Nothing was posted. {then}")


class Call(NamedTuple):
    """A call that holds what a card may file."""

    tool: str
    repository: object          # places.Repository, one of the person's own
    number: int | None          # the issue a comment goes to
    title: str
    body: str
    owners: frozenset[str]      # whose repositories are the person's, in lower case
    program: str | None         # the person's own for this repository


def _settings() -> tuple[frozenset[str], dict[str, str]]:
    """Whose repositories are the person's, in lower case, and the person's program for each repository that has one.
    A file or a setting that cannot be read raises."""
    from hermes_constants import get_hermes_home

    config = yaml.safe_load((Path(get_hermes_home()) / "config.yaml").read_text(encoding="utf-8")) or {}
    entry = ((config.get("plugins") or {}).get("entries") or {}).get(SHELL_KEY) or {}
    settings = entry.get("settings") or {}
    owners, checks = settings.get("owners", []), settings.get("checks", {})
    if not isinstance(owners, list) or not isinstance(checks, dict) \
            or not all(isinstance(text, str) for text in [*owners, *checks, *checks.values()]):
        raise ValueError(f"{SHELL_KEY}: settings.owners or settings.checks cannot be read")
    return (frozenset(owner.lower() for owner in owners if owner),
            {name.lower(): str(Path(program).expanduser()) for name, program in checks.items()})


def _given(value) -> bool:
    """Whether an argument holds something: a model fills one it has nothing for with an empty value."""
    if value is None or value is False:
        return False
    if isinstance(value, str):
        return bool(value.strip())
    return value != [] and value != {}


def _repository(owner: str, name: str):
    """The repository of these two names, or None where GitHub could have none of that name."""
    if re.fullmatch(places.OWNER, owner) and re.fullmatch(places.NAME, name) and not name.lower().endswith(".git"):
        return places.Repository(owner, name)
    return None


def _named(tool: str, args: Mapping) -> tuple[object, int | None]:
    """The one repository the call names, in ``repo`` or in ``issue``, and the number of a comment's issue."""
    named, number = [], None
    if _given(value := args.get("repo")):
        found = _REPOSITORY.fullmatch(value.strip()) if isinstance(value, str) else None
        if not found or not (repository := _repository(*found.groups())):
            raise Refused(tool, "`repo` names no repository", "Give it as owner/name and make the call again.")
        named.append(repository)
    if tool == COMMENT:
        value = args.get("issue")
        text = value.strip() if isinstance(value, str) else ""
        if bare := _NUMBER.fullmatch(text):
            number = int(bare[1])
        elif found := next(filter(None, (form.fullmatch(text) for form in _ISSUES)), None):
            if not (repository := _repository(found[1], found[2])):
                raise Refused(tool, "`issue` names no repository", "Give it as owner/name#12 and make the call again.")
            named.append(repository)
            number = int(found[3])
        else:
            raise Refused(tool, "`issue` is not 12, #12, owner/name#12 or the issue's URL",
                          "Give it in one of those forms and make the call again.")
    if not named:
        raise Refused(tool, "This call names no repository, and a card never takes the working tree's",
                      "Name it in `repo` as owner/name and make the call again.")
    if len({str(repository).lower() for repository in named}) > 1:
        raise Refused(tool, f"This call names two repositories, {' and '.join(map(str, named))}",
                      "Name one and make the call again.")
    return named[0], number


def look(tool: str, args) -> Call:
    """The call as far as it shows itself, with nothing asked outside; raises ``Refused``."""
    if tool not in ARGUMENTS:
        raise Refused(tool, "A card's run has no check for this call")
    owners, checks = _settings()
    if not owners:
        raise Refused(tool, f"No repository is the person's own here: the settings of {SHELL_KEY} name no owner")
    args = args if isinstance(args, Mapping) else {}
    if extra := ", ".join(sorted(name for name, value in args.items()
                                 if name not in ARGUMENTS[tool] and _given(value))):
        raise Refused(tool, f"In a card this call gives only {', '.join(ARGUMENTS[tool])}, and it also gives {extra}",
                      f"Make the call again without {extra}.")
    repository, number = _named(tool, args)
    if repository.owner.lower() not in owners:
        raise Refused(tool, f"{repository} is not the person's own repository")
    title, body = (args.get(name) or "" for name in ("title", "body"))
    if not isinstance(title, str) or not isinstance(body, str):
        raise Refused(tool, "`title` and `body` are text", "Make the call again with them as text.")
    if words := list(dict.fromkeys(_COMMAND.findall(f"{title}\n{body}"))):
        raise Refused(tool, f"A workflow or a bot may take {', '.join(words[:NAMES_SHOWN])} for a command where it "
                            "stands", "Leave it out, or write it in code marks or quotes with nothing blank before the "
                                      "slash, as in `/settings` or \"/api/users\", and make the call again.")
    if kinds := leaks.kinds(f"{title}\n{body}"):
        raise Refused(tool, f"The text holds what looks like a credential ({', '.join(kinds)})",
                      "Take it out and make the call again.")
    return Call(tool, repository, number, title, body, owners, checks.get(str(repository).lower()))


def _others(call: Call) -> list[str]:
    """Who but the person would be told of a comment on the call's issue: whoever opened it, takes part in it or is
    assigned to it. Raises ``Refused`` where the issue cannot be read or more take part than one read lists."""
    answer = gates.github("POST", "graphql", query=_PEOPLE, variables={
        "owner": call.repository.owner, "name": call.repository.name, "number": call.number})
    found = answer.get("data") or {}
    issue = (found.get("repository") or {}).get("issue")
    if answer.get("errors") or not issue:
        raise Refused(call.tool, f"Issue {call.number} of {call.repository} could not be read")
    listed = (issue["participants"], issue["assignees"])
    if any(group["totalCount"] > len(group["nodes"]) for group in listed):
        raise Refused(call.tool, "More take part in that issue than can be listed, and a comment would reach them")
    own = {found["viewer"]["login"].lower(), *call.owners}
    logins = [node["login"] for group in listed for node in group["nodes"]]
    author = issue["author"] or {}
    if author.get("__typename") != "Bot":
        logins.append(author.get("login") or "a deleted account")
    return list(dict.fromkeys(login for login in logins if login.lower() not in own))


def ask(call: Call) -> None:
    """What only GitHub and the person's program can tell about a call that ``look`` passed; raises ``Refused``."""
    try:
        with gates.within(CHECK_SECONDS):
            gates.check_name(call.repository)
            if call.number is not None and (others := _others(call)):
                raise Refused(call.tool, f"{', '.join(others[:NAMES_SHOWN])} opened, took part in or is assigned to "
                                         "that issue, and a comment would reach them in the person's name")
            if call.program:
                with tempfile.TemporaryDirectory() as folder:
                    gate = gates.Gate(Path(folder, "gate.git"), call.repository.address)
                    gate.make()         # the program tells the repository by its origin
                    gate.check_words(call.program, f"{call.title}\n\n{call.body}")
            # Last, since the text leaves for GitHub here. Each part is rendered by itself: a block one leaves open
            # would hide the names of the other.
            names = [name for part in (call.title.strip(), call.body) if part
                     for name in gates.mentioned(call.repository, part)]
            if names := list(dict.fromkeys(name for name in names if name[1:].lower() not in call.owners)):
                raise Refused(call.tool, f"GitHub would notify {', '.join(names[:NAMES_SHOWN])} in the person's name",
                              "Leave such a name out, or put it in code marks, and make the call again.")
    except gates.Failed as exc:
        raise Refused(call.tool, str(exc)) from None


def take(call: Call, session_id: str, tool_call_id) -> None:
    """Take one of the day's number for a call that ``ask`` let on; raises ``Refused`` where none is left. A count that
    cannot be read or written raises as it is."""
    from hermes_constants import get_hermes_home

    used = daily_count.add(Path(get_hermes_home()) / COUNT_FOLDER, COUNTED_IN, FILINGS_PER_DAY,
                           daily_count.call_id(session_id, tool_call_id))
    if used is not None:
        raise Refused(call.tool, f"{used} of today's {FILINGS_PER_DAY} issues and comments from cards are used, and the "
                                 "next ones open at midnight")
