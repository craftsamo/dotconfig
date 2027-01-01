"""card_calls: what a card's run files on GitHub, through the guard's own hook, with a stand-in for ``gh``."""

import importlib.util
import json
from pathlib import Path
import sys
import time

import pytest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("github_tools_guard_card_test", ROOT / "__init__.py")
plugin = importlib.util.module_from_spec(spec)
spec.loader.exec_module(plugin)
card_spec = importlib.util.spec_from_file_location("card_run", ROOT.parents[1] / "_shared" / "tests" / "card_run.py")
cards = importlib.util.module_from_spec(card_spec)
card_spec.loader.exec_module(cards)

human_gate = plugin.card_saves.human_gate
REAL_CHILD_REFUSAL = human_gate.child_refusal
card_calls = plugin.card_calls
CREATE, COMMENT = card_calls.CREATE, card_calls.COMMENT
OWN = "example/project"
UNCHECKED_REPOSITORY = "example/other"      # one of the person's own that no program looks at
ADDRESS = f"https://github.com/{OWN}"
RENDERED = "as GitHub would"        # the stand-in links every name of the text it is sent
GH = f"""#!{sys.executable}
import json, re, sys
from pathlib import Path
here = Path(__file__).resolve().parent
path = sys.argv[4]
sent = json.load(sys.stdin) if "--input" in sys.argv else {{}}
with open(here / "asked", "a") as log:
    log.write(json.dumps([path.lower(), sent.get("variables", sent or None)]) + "\\n")
answer = json.loads((here / "answers.json").read_text()).get(path.lower())
if answer is None:
    sys.exit("gh: Not Found (HTTP 404)")
def link(found):
    kind = "team-mention js-team-mention" if "/" in found[0] else "user-mention"
    return ('<a class="' + kind + ' notranslate" data-hovercard-type="user" href="https://github.com/'
            + found[0][1:] + '">' + found[0] + '</a>')
if answer == {RENDERED!r}:
    print("<p>" + re.sub(r"@[\\w-]+(?:/[\\w-]+)?", link, sent["text"]) + "</p>")
else:
    print(answer if path == "markdown" else json.dumps(answer))
"""
KNOWN_LINK = '<a class="user-mention notranslate" href="https://github.com/github">@github</a>'
# The person's own, made for commit messages: it leaves out a line that begins with ``#``.
PROGRAM = """#!/bin/sh
[ "$1" = message ] || exit 0
git config --get remote.origin.url >> "$0.asked" 2>/dev/null
grep -v "^#" "$2" | grep -q private-name && { echo "a private name" >&2; exit 1; }
exit 0
"""


def executable(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)
    path.chmod(0o755)


def group(logins, total=None):
    return {"totalCount": len(logins) if total is None else total, "nodes": [{"login": login} for login in logins]}


def issue(author="Viewer", kind="User", participants=(), assignees=()):
    return {"author": {"__typename": kind, "login": author}, "participants": group(participants),
            "assignees": group(assignees)}


def read_of(found):
    return {"data": {"viewer": {"login": "Viewer"}, "repository": {"issue": found}}}


def on_github(home, graphql=read_of(issue()), now=OWN, markdown=RENDERED):
    """What the stand-in answers: the name the repository has now, the read of its issue and the rendering of a text,
    or a failure where ``graphql`` or ``markdown`` is None."""
    answers = {f"repos/{OWN}": {"full_name": now},
               f"repos/{UNCHECKED_REPOSITORY}": {"full_name": UNCHECKED_REPOSITORY}, "graphql": graphql,
               "markdown": markdown}
    (home / "answers.json").write_text(json.dumps(answers))


def settings(home, **values):
    entry = {"settings": values}
    (home / "config.yaml").write_text(json.dumps({"plugins": {"entries": {"terminal/repo-shell": entry}}}))


@pytest.fixture(autouse=True)
def isolated(monkeypatch, tmp_path):
    """A home of the profile's own with its settings, the person's program and the stand-in for ``gh``."""
    monkeypatch.setenv("HOME", str(tmp_path / "home"))
    monkeypatch.setenv("HERMES_HOME", str(tmp_path))
    monkeypatch.delenv("HERMES_KANBAN_TASK", raising=False)
    monkeypatch.setattr(plugin.human_gate, "inbound_peer", lambda: False)
    monkeypatch.setattr(card_calls.gates, "GH_FOLDERS", str(tmp_path))
    executable(tmp_path / "gh", GH)
    executable(tmp_path / "home" / "check", PROGRAM)
    settings(tmp_path, owners=["Example"], checks={"Example/Project": "~/check"})
    on_github(tmp_path)
    return tmp_path


def card_run(monkeypatch, kept=tuple(card_calls.ARGUMENTS), child=False):
    """A card's run with an answer kept for each tool named."""
    keys = [f'github-tools:{tool}:["{OWN}"]' for tool in kept]
    cards.card_run(monkeypatch, human_gate, REAL_CHILD_REFUSAL, keys, child)


@pytest.fixture
def card(monkeypatch, isolated):
    card_run(monkeypatch)
    return isolated


def create(**args):
    return plugin.gate(tool_name=CREATE, args={"repo": OWN, "title": "A title", "body": "Words."} | args)


def comment(**args):
    return plugin.gate(tool_name=COMMENT, args={"issue": f"{OWN}#12", "body": "Words."} | args)


def reason(directive):
    assert directive and directive["action"] == "block"
    return directive["message"]


def asked(home):
    """What ``gh`` was asked, each with its variables."""
    log = home / "asked"
    return [json.loads(line) for line in log.read_text().splitlines()] if log.exists() else []


def paths(home):
    return [path for path, _ in asked(home)]


def rendered(home):
    """What the renderer was sent, each request whole."""
    return [sent for path, sent in asked(home) if path == "markdown"]


def shown(home):
    """The repository the person's program was told, once for each time it was run."""
    log = home / "home" / "check.asked"
    return log.read_text().lower().splitlines() if log.exists() else []


@pytest.mark.parametrize("named", (OWN, "Example/Project", ADDRESS, f" {OWN} "))
def test_a_card_files_an_issue_in_the_persons_own_repository(card, named):
    assert create(repo=named, labels=["bug"]) is None
    assert paths(card) == [f"repos/{OWN}", "markdown", "markdown"]
    assert shown(card) == [f"{ADDRESS}.git"]


@pytest.mark.parametrize("args", (
    {}, {"issue": f"{ADDRESS}/issues/12"}, {"issue": f"{ADDRESS}/issues/12#issuecomment-3"},
    {"issue": "12", "repo": OWN}, {"issue": "#12", "repo": ADDRESS}, {"repo": "Example/Project"},
), ids=str)
def test_a_card_comments_on_an_issue_there(card, args):
    assert comment(**args) is None
    assert paths(card) == [f"repos/{OWN}", "graphql", "markdown"]
    [_, [_, variables], _] = asked(card)
    assert [variables["owner"].lower(), variables["name"].lower(), variables["number"]] == ["example", "project", 12]
    assert shown(card) == [f"{ADDRESS}.git"]


def test_an_argument_that_holds_nothing_is_not_given(card):
    assert create(assignees=[], milestone="", create_milestone=False, kind="  ", parent=None, fields={}) is None


@pytest.mark.parametrize("tool, args, words", (
    (create, {"repo": "somebody/project"}, "somebody/project is not the person's own repository"),
    (comment, {"issue": "somebody/project#1"}, "somebody/project is not the person's own repository"),
    (create, {"repo": None}, "names no repository, and a card never takes the working tree's"),
    (comment, {"issue": "12"}, "names no repository, and a card never takes the working tree's"),
    (comment, {"repo": UNCHECKED_REPOSITORY}, "names two repositories"),
    (create, {"repo": "project"}, "`repo` names no repository"),
    (create, {"repo": [OWN]}, "`repo` names no repository"),
    (create, {"repo": f"{ADDRESS}/../../somebody/project"}, "`repo` names no repository"),
    (create, {"repo": "example/.."}, "`repo` names no repository"),
    (comment, {"issue": f"{ADDRESS}/issues/12/../../../../somebody/project/issues/1"}, "`issue` is not"),
    (comment, {"issue": f"{ADDRESS}/pull/12"}, "`issue` is not"),
    (comment, {"issue": ""}, "`issue` is not"),
))
def test_a_card_files_only_in_one_repository_of_the_persons_own_that_the_call_names(card, tool, args, words):
    assert words in reason(tool(**args))
    assert not asked(card) and not shown(card)


@pytest.mark.parametrize("tool, name, value", (
    (create, "assignees", ["somebody"]), (create, "milestone", "v1"), (create, "create_milestone", True),
    (create, "kind", "bug"), (create, "parent", "1"), (create, "blocked_by", ["2"]), (create, "project", "1"),
    (create, "fields", {"Status": "Todo"}), (create, "issue_fields", {"Effort": 1}),
    (create, "added_later", 0), (comment, "title", "A title"), (comment, "edit_last", True),
))
def test_a_card_gives_no_other_argument(card, tool, name, value):
    message = reason(tool(**{name: value}))
    assert f"it also gives {name}." in message and message.endswith(f"Make the call again without {name}.")
    assert not asked(card)


@pytest.mark.parametrize("tool, args, name", (
    (create, {"body": "Ask @somebody."}, "@somebody"),
    (create, {"body": "Ask @example/team."}, "@example/team"),
    (create, {"title": "Ask @somebody"}, "@somebody"),
    (create, {"title": "    @somebody"}, "@somebody"),
    (create, {"body": "@github"}, "@github"),
    (comment, {"body": "@somebody, @Example and @somebody"}, "@somebody"),
))
def test_a_card_notifies_nobody_but_the_person(card, tool, args, name):
    message = reason(tool(**args))
    assert f"GitHub would notify {name} in the person's name. Nothing was posted." in message
    assert message.endswith("Leave such a name out, or put it in code marks, and make the call again.")


@pytest.mark.parametrize("page", (
    "<p>@github</p>\n<p>Words.</p>",
    '<p><a class="user-mention" href="https://github.com/somebody">@somebody</a></p>',
    f"<p>{KNOWN_LINK.replace('user-mention', 'issue-link')}</p>",
    "",
), ids=("the known name unlinked", "another name first", "no link of a mention", "nothing"))
def test_a_rendering_that_cannot_be_read_blocks(card, page):
    on_github(card, markdown=page)
    assert "does not show whom it would notify" in reason(create())
    assert not filed(card)


def test_a_rendering_that_fails_blocks(card):
    on_github(card, markdown=None)
    assert reason(create()).startswith(f"{CREATE}: not done. GitHub: ")
    assert not filed(card)


def test_only_the_links_of_mentions_are_names(card):
    """A link a text brought along could only add a name, which refuses the call; it takes none away."""
    page = (f'<p dir="auto">{KNOWN_LINK}</p>\n<p dir="auto"><a class="issue-link" href="{ADDRESS}/issues/1">#1</a> '
            '<a href="https://github.com/somebody">@somebody</a> &lt;a class="user-mention"&gt;@somebody&lt;/a&gt; '
            "<code>@somebody</code></p>")
    on_github(card, markdown=page)
    assert create() is None


def test_a_team_is_read_whatever_its_link_carries(card):
    team = ('<a class="team-mention js-team-mention notranslate" data-permission-text="a > b" data-org="example" '
            'href="https://github.com/orgs/example/teams/team">@example/team</a>')
    on_github(card, markdown=f"<p>{KNOWN_LINK}</p>\n<p>{team}</p>")
    assert "GitHub would notify @example/team " in reason(create())


def test_the_persons_own_name_is_no_reason_to_refuse(card):
    assert create(title="For @example", body="And @Example.") is None


def test_the_renderer_gets_title_and_text_apart_each_behind_the_known_name(card):
    """In one request a title of three back quotes would make code of the whole text, and hide its names."""
    assert reason(create(title="```", body="@somebody"))
    assert rendered(card) == [{"text": f"@github\n\n{part}", "mode": "gfm", "context": OWN}
                              for part in ("```", "@somebody")]


def test_no_text_reaches_the_renderer_where_an_earlier_check_refuses(card):
    token = "ghp_" + "a1" * 18
    for directive in (create(body=f"@somebody {token}"), create(body="@somebody /oc"),
                      create(body="@somebody private-name"), create(repo="somebody/project")):
        assert reason(directive)
    on_github(card, read_of(issue(author="somebody")))
    assert reason(comment(body="@somebody"))
    on_github(card, now="example/renamed")
    assert reason(create(body="@somebody"))
    assert not rendered(card)


@pytest.mark.parametrize("tool, args, word", (
    (create, {"body": "/oc build it"}, "/oc"),
    (create, {"body": "Then /oc"}, "/oc"),
    (create, {"body": "> /opencode"}, "/opencode"),
    (create, {"body": "```\n/deploy\n```"}, "/deploy"),
    (create, {"body": "x\t/oc"}, "/oc"),
    (create, {"body": "x\r/oc"}, "/oc"),
    (create, {"body": "x\u3000/oc"}, "/oc"),
    (create, {"body": "x\ufeff/oc"}, "/oc"),
    (create, {"body": "    at /app/index.js"}, "/app"),
    (create, {"title": "Fix /login"}, "/login"),
    (comment, {"body": "/opencode"}, "/opencode"),
))
def test_a_card_gives_no_command_to_a_workflow_or_a_bot(card, tool, args, word):
    message = reason(tool(**args))
    assert f"A workflow or a bot may take {word} for a command where it stands" in message
    assert "nothing blank before the slash" in message and message.endswith("and make the call again.")
    assert not asked(card) and not shown(card)


@pytest.mark.parametrize("text", (
    "`/settings` returns 404", "src/app.ts", "and/or", "1 / 2", '"/api/users"', "https://a.example/path", "a // b",
))
def test_a_slash_that_no_command_begins_with_passes(card, text):
    assert create(body=text) is None
    assert comment(body=text) is None


def test_a_card_files_no_credential(card):
    token = "ghp_" + "a1" * 18
    message = reason(create(body=f"It is {token}."))
    assert "GitHub token" in message and token not in message
    assert not asked(card) and not shown(card)


def test_a_card_files_nothing_under_a_name_the_repository_left(card):
    on_github(card, now="example/renamed")
    assert "is example/renamed on GitHub now" in reason(create())
    assert not shown(card)


@pytest.mark.parametrize("found, who", (
    (issue(author="somebody"), "somebody"),
    (issue(participants=["Viewer", "somebody"]), "somebody"),
    (issue(assignees=["somebody"]), "somebody"),
    ({**issue(), "author": None}, "a deleted account"),
), ids=("opened by", "taken part in", "assigned to", "a deleted author"))
def test_a_comment_reaches_nobody_else(card, found, who):
    on_github(card, read_of(found))
    assert f"{who} opened, took part in or is assigned to that issue" in reason(comment())
    assert not shown(card)


@pytest.mark.parametrize("field", ("participants", "assignees"))
def test_more_people_than_one_read_lists_are_somebody_else(card, field):
    on_github(card, read_of({**issue(), field: group(["Viewer"] * 100, total=101)}))
    assert "More take part in that issue than can be listed" in reason(comment())


@pytest.mark.parametrize("found", (
    issue(author="dependabot", kind="Bot"),
    issue(author="example", participants=["viewer", "Example"], assignees=["Viewer"]),
), ids=("a bot's", "the person's own"))
def test_a_comment_goes_where_only_the_person_would_be_told(card, found):
    on_github(card, read_of(found))
    assert comment() is None


@pytest.mark.parametrize("graphql", (
    None, read_of(None), {"data": {"viewer": {"login": "Viewer"}, "repository": None}},
    {**read_of(issue()), "errors": [{"message": "partial"}]},
), ids=("gh fails", "no issue", "no repository", "an error beside it"))
def test_an_issue_that_cannot_be_read_takes_no_comment(card, graphql):
    on_github(card, graphql)
    assert reason(comment()).startswith(f"{COMMENT}: not done.")
    assert not shown(card)


@pytest.mark.parametrize("tool, words", (
    (create, {"body": "For private-name."}),
    (create, {"body": "## For private-name\n\nWords."}),
    (create, {"title": "# private-name"}),
    (create, {"body": "Words.\r# private-name"}),
    (comment, {"body": "# private-name"}),
))
def test_the_persons_program_has_the_last_word(card, tool, words):
    assert "check refuses it: a private name" in reason(tool(**words))


def test_a_repository_without_a_program_is_looked_at_by_none(card):
    assert create(repo=UNCHECKED_REPOSITORY, body="private-name") is None
    assert not shown(card)


@pytest.mark.parametrize("tool", sorted(set(plugin.LABELS) - set(card_calls.ARGUMENTS)))
def test_a_card_makes_no_other_github_write_whatever_is_kept(monkeypatch, isolated, tool):
    card_run(monkeypatch, kept=(*card_calls.ARGUMENTS, tool))
    assert reason(plugin.gate(tool_name=tool, args={"repo": OWN})) == human_gate.refusal(tool, "this is a Kanban run")
    assert not asked(isolated)


def test_checks_that_take_longer_than_one_call_may_file_nothing(monkeypatch, card):
    monkeypatch.setattr(card_calls, "CHECK_SECONDS", 3)
    executable(card / "home" / "check", "#!/bin/sh\nsleep 30; true\n")
    started = time.monotonic()
    assert "check did not answer within" in reason(create())
    assert time.monotonic() - started < 10
    assert not filed(card) and not rendered(card)


def filed(home):
    """How many calls are counted against today's number."""
    count = home / "plugin-data" / "github-tools-guard" / "filings.json"
    return len(json.loads(count.read_text())["calls"]) if count.exists() else 0


def test_cards_file_twenty_a_day_issues_and_comments_together(card):
    for number in range(20):
        assert (create if number % 2 else comment)() is None
    for tool in (create, comment):
        message = reason(tool())
        assert "20 of today's 20 issues and comments from cards are used, and the next ones open at midnight" in message
    assert filed(card) == 20


def test_the_next_day_opens_the_number_again(monkeypatch, card):
    monkeypatch.setattr(card_calls, "FILINGS_PER_DAY", 1)
    assert create() is None
    assert "1 of today's 1 " in reason(create())
    monkeypatch.setattr(card_calls.daily_count, "today", lambda: "2999-01-01")
    assert create() is None


def test_a_call_the_runtime_asks_about_twice_takes_one(card):
    args = {"repo": OWN, "title": "A title", "body": "Words."}
    for _ in range(2):
        assert plugin.gate(tool_name=CREATE, args=args, session_id="s1", tool_call_id="c1") is None
    assert filed(card) == 1
    assert plugin.gate(tool_name=CREATE, args=args, session_id="s1", tool_call_id="c2") is None
    assert filed(card) == 2


def test_a_refused_call_takes_none_of_the_number(card):
    on_github(card, read_of(issue(author="somebody")))
    for directive in (comment(), create(body="@somebody"), create(body="/oc"), create(body="private-name"),
                      create(repo="somebody/project")):
        assert reason(directive)
    assert filed(card) == 0


@pytest.mark.parametrize("place, text", (
    ("plugin-data/github-tools-guard/filings.json", "not a count"),
    ("plugin-data", "a file where the folder would be"),
), ids=("cannot be read", "cannot be written"))
def test_a_count_that_cannot_be_kept_blocks_the_call(card, place, text):
    (card / place).parent.mkdir(parents=True, exist_ok=True)
    (card / place).write_text(text)
    assert reason(create()) == plugin.UNCHECKED_MESSAGE


def test_without_a_kept_answer_only_the_persons_own_repository_is_offered(monkeypatch, isolated):
    card_run(monkeypatch, kept=())
    for tool, directive in ((CREATE, create()), (COMMENT, comment())):
        assert reason(directive).startswith(f"{tool}: not saved.") and 'answering "always"' in reason(directive)
    message = reason(create(repo="somebody/project"))
    assert "not the person's own" in message and "always" not in message
    assert not asked(isolated) and not shown(isolated) and not filed(isolated)


def test_a_child_and_a_peer_file_nothing_in_a_card_whatever_is_kept(monkeypatch, isolated):
    card_run(monkeypatch, child=True)
    assert reason(create()) and reason(comment())
    card_run(monkeypatch)
    monkeypatch.setattr(plugin.human_gate, "inbound_peer", lambda: True)
    assert reason(create()) == f"{CREATE} is not available to inbound A2A requests"
    assert not asked(isolated) and not shown(isolated)


def test_in_the_persons_own_turn_the_card_checks_nothing(monkeypatch, isolated):
    monkeypatch.setattr(human_gate, "no_human", lambda: None)
    monkeypatch.setattr(human_gate, "child_refusal", lambda tool: None)
    (isolated / "config.yaml").unlink()
    assert create(repo="somebody/project", body="@somebody /oc private-name", assignees=["somebody"]) is None
    assert comment(issue="12", body="@somebody") is None
    assert not asked(isolated) and not filed(isolated)


def test_every_github_tool_a_card_may_call_has_its_arguments_listed():
    listed = {tool for tool, package in plugin.card_saves.PACKAGE_TOOLS.items() if package == "github-tools"}
    assert set(card_calls.ARGUMENTS) == listed == {CREATE, COMMENT}


def test_a_tool_added_to_the_table_alone_is_blocked(monkeypatch, isolated):
    monkeypatch.setitem(plugin.card_saves.PACKAGE_TOOLS, "github_pr_create", "github-tools")
    card_run(monkeypatch, kept=("github_pr_create",))
    directive = plugin.gate(tool_name="github_pr_create", args={"repo": OWN})
    assert "no check for this call" in reason(directive)


@pytest.mark.parametrize("values", ({}, {"owners": []}), ids=("no setting", "no owner"))
def test_without_an_owner_no_repository_is_the_persons_own(card, values):
    settings(card, **values)
    assert "name no owner" in reason(create())
    assert not asked(card)


@pytest.mark.parametrize("text", (
    "plugins: [\n", None,
    '{"plugins": {"entries": {"terminal/repo-shell": {"settings": {"owners": "example"}}}}}',
), ids=("not YAML", "no file", "a name for a list"))
def test_settings_that_cannot_be_read_block(card, text):
    config = card / "config.yaml"
    if text is None:
        config.unlink()
    else:
        config.write_text(text)
    assert reason(create()) == plugin.UNCHECKED_MESSAGE
    assert not asked(card)
