"""repo-shell's tools: a copy from GitHub, a branch and its pull request back, and one command outside the sandbox."""

import importlib.util
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time
import types

import pytest

pytest.importorskip("agent.terminal_env_provider", reason="needs the Hermes runtime")

pytestmark = pytest.mark.skipif(sys.platform != "darwin", reason="only macOS has the sandbox")

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("repo_shell_tools_test", ROOT / "__init__.py")
plugin = importlib.util.module_from_spec(spec)
spec.loader.exec_module(plugin)
tools, places, gates = plugin.tools, plugin.places, plugin.tools.gates

OWN, OTHER = "person/app", "somebody/app"
TICK = tools.wakes.PRODUCERS["loop-tick"]
WORDS = {"title": "Say hello", "body": "It said nothing before."}
# Answers for the calls that the tools make, from a folder: the pull requests it holds, and a log of what was asked.
FAKE_GH = '''#!/usr/bin/env python3
import json, pathlib, re, sys, urllib.parse
here = pathlib.Path(__file__).resolve().parent
method, path = sys.argv[sys.argv.index("--method") + 1], sys.argv[sys.argv.index("--method") + 2]
sent = json.loads(sys.stdin.read()) if "--input" in sys.argv else {}
with open(here / "asked.jsonl", "a") as log:
    log.write(json.dumps([method, path, sent]) + "\\n")
def rendered(found):
    if found[1]:
        return "<code>" + found[1] + "</code>"
    name = found[2]
    kind = "team-mention" if "/" in name else "user-mention"
    return '<a class="' + kind + '" href="https://github.com/' + name[1:] + '">' + name + '</a>'
if path == "markdown":
    page = re.sub("`(@[\\\\w/-]+)`|(@[\\\\w-]+(?:/[\\\\w-]+)?)", rendered, sent["text"])
    print("<p>no links</p>" if (here / "unreadable").exists() else "<p>" + page + "</p>")
    sys.exit()
pulls = here / "pulls.json"
known = json.loads(pulls.read_text()) if pulls.exists() else []
parts = path.partition("?")[0].split("/")
if path == "user":
    answer = {"login": "person"}
elif len(parts) == 3:
    answer = {"full_name": (here / "moved").read_text() if (here / "moved").exists() else "/".join(parts[1:])}
elif parts[3:4] == ["labels"]:
    if parts[4] not in ("fix", "docs"):
        sys.exit("gh: Not Found (HTTP 404)")
    answer = {"name": parts[4]}
elif parts[3] == "issues":
    answer = {}
elif method == "POST":
    if (here / "broken").exists():
        sys.exit("gh: Validation Failed (HTTP 422)")
    number = 7 + len(known)
    answer = {"number": number, "html_url": f"https://github.com/{parts[1]}/{parts[2]}/pull/{number}",
              "base": {"ref": sent["base"]}, "head": {"ref": sent["head"]},
              **{key: sent[key] for key in ("title", "body")}}
    pulls.write_text(json.dumps([*known, answer]))
elif method == "PATCH":
    answer = next(pull for pull in known if str(pull["number"]) == parts[4])
    answer.update(sent)
    pulls.write_text(json.dumps(known))
elif len(parts) == 5:
    answer = json.loads((here / f"pull-{parts[4]}.json").read_text())
else:
    branch = urllib.parse.parse_qs(path.partition("?")[2])["head"][0].partition(":")[2]
    answer = [pull for pull in known if pull["head"]["ref"] == branch]
print(json.dumps(answer))
'''


def git(folder, *words):
    environment = {**os.environ, "GIT_CONFIG_GLOBAL": "/dev/null", "GIT_CONFIG_NOSYSTEM": "1"}
    person = ("-c", "user.name=Person", "-c", "user.email=person@example.com")
    return subprocess.run(["/usr/bin/git", *person, "-C", str(folder), *words], capture_output=True, text=True,
                          check=True, env=environment).stdout.strip()


def commit(folder, name="hello.txt", text="hello\n", message="Say hello"):
    file = Path(folder, name)
    file.parent.mkdir(parents=True, exist_ok=True)
    file.write_text(text)
    git(folder, "add", "-A", "-f")
    git(folder, "commit", "--quiet", "--no-verify", "-m", message)
    return git(folder, "rev-parse", "HEAD")


@pytest.fixture
def world(tmp_path, monkeypatch, in_a_sandbox):
    """A Mac with a GitHub of its own: two repositories with a commit on main, and a ``gh`` that answers for it."""
    if in_a_sandbox:
        # macOS starts no sandbox inside another one, and these tests are about delivering: git goes without its own.
        ground = tools.shell.grounds.Ground
        sandboxed = ground.sandboxed
        monkeypatch.setattr(ground, "sandboxed", lambda made, program: sandboxed(made, program)[3:])
    base = tmp_path.resolve()
    remote, home = base / "github", base / "agent"
    for name in (OWN, OTHER):
        bare = remote / f"{name}.git"
        bare.mkdir(parents=True)
        git(bare, "init", "--quiet", "--bare", "--initial-branch=main")
        seed = base / "seed" / name
        seed.mkdir(parents=True)
        git(seed, "init", "--quiet", "--initial-branch=main")
        commit(seed, "README.md", "an app\n", "Begin")
        git(seed, "push", "--quiet", str(bare), "main")
    programs = base / "programs"
    programs.mkdir()
    (programs / "gh").write_text(FAKE_GH)
    (programs / "gh").chmod(0o755)
    (base / "root/Projects").mkdir(parents=True)
    layout = base / "layout.json"
    layout.write_text(json.dumps({**plugin.shell.grounds.workspace_layout.DEFAULT, "root": str(base / "root"),
                                  "areas": [{"name": "Projects"}]}))
    monkeypatch.setenv("DESK_TOOLS_LAYOUT_FILE", str(layout))
    monkeypatch.delenv("WORKSPACES_ROOT", raising=False)
    monkeypatch.setenv("HERMES_HOME", str(home))
    monkeypatch.setenv("HOME", str(base / "user"))  # what a test runs outside the sandbox has no shell's home
    (base / "user").mkdir()
    monkeypatch.setattr(gates, "GH_FOLDERS", str(programs))
    monkeypatch.setattr(places.Repository, "address", property(lambda repository: f"file://{remote}/{repository}.git"))
    return types.SimpleNamespace(base=base, remote=remote, programs=programs, home=home, copies=base / "copies")


def settings(world, **changed):
    return places.Settings(**{"copies": world.copies, "source_roots": (), "tool_roots": (), "hosts": frozenset(),
                              "owners": frozenset({"person"}), "deliveries_per_day": 3, "checks": {}, **changed})


@pytest.fixture
def turn(monkeypatch):
    """Who started the turn, which the test sets: a person, one of the automatic doors, or Hermes itself, with nobody
    there or in the agent's own chat."""
    current = types.SimpleNamespace(door=None, alone=False, wake=None, child=False, session="chat", number=0)

    def automatic_turn(allow=()):
        return f"a {current.door} started this turn" if current.door and current.door not in allow else None

    def no_human(allow=()):
        return "nobody is present to answer" if current.alone else automatic_turn(allow)

    monkeypatch.setattr(tools.human_gate, "automatic_turn", automatic_turn)
    monkeypatch.setattr(tools.human_gate, "no_human", no_human)
    monkeypatch.setattr(tools.wakes, "started_by_hermes", lambda: current.wake)
    monkeypatch.setattr(tools.human_gate, "child_refusal", lambda tool: f"{tool}: a child" if current.child else None)
    return current


class Agent:
    """Calls the tools as the runtime does: the hook first, then the card's answer, then the tool."""

    def __init__(self, world, turn, monkeypatch, **changed):
        self.doors, self.turn = tools.Doors(settings(world, **changed)), turn
        self.cards = []
        monkeypatch.setattr(tools, "_call_id", lambda: f"call-{turn.number}")
        monkeypatch.setattr(tools, "_session_id", lambda: turn.session)

    def ask(self, name, args, number):
        if name == tools.DELIVER:
            args.setdefault("touches", [tools.NO_RISK])
        return self.doors.ask(tool_name=name, args=args, tool_call_id=f"call-{number}", session_id=self.turn.session)

    def call(self, name, before=lambda: None, **args):
        self.turn.number += 1
        asked = self.ask(name, args, self.turn.number)
        if asked and asked["action"] == "block":
            return {"blocked": asked["message"]}
        if asked:
            self.cards.append(asked)
        before()
        act = {tools.OPEN: self.doors.open, tools.DELIVER: self.doors.deliver, tools.OUTSIDE: self.doors.outside}[name]
        return json.loads(tools.handler(name, act)(args))


@pytest.fixture
def agent(world, turn, monkeypatch):
    return lambda **changed: Agent(world, turn, monkeypatch, **changed)


@pytest.fixture
def inside(world, monkeypatch, in_a_sandbox):
    """The runtime's shell around a copy: ``inside(folder)`` gives what runs a command there. It reads the fake GitHub,
    so that a submodule's address is reachable."""
    if in_a_sandbox:
        pytest.skip("in a sandbox: macOS starts no sandbox inside another one")
    monkeypatch.setattr(tools.shell.grounds.machine, "tool_folders", lambda: ())  # the home mise reads has moved
    (world.base / "user/.gitconfig").write_text("[user]\n\tname = Person\n\temail = person@example.com\n")
    opened = []

    def around(folder):
        provider = tools.shell.RepoShellProvider(settings(world, source_roots=(world.remote,)))
        terminal = provider.create_environment(cwd=str(folder), timeout=60)
        opened.append(terminal)

        def run(command):
            done = terminal.execute(command, cwd=str(folder))
            return types.SimpleNamespace(code=done["returncode"], said=done["output"].strip())
        return run

    yield around
    for terminal in opened:
        terminal.cleanup()


def asked(world, method):
    log = world.programs / "asked.jsonl"
    calls = [json.loads(line) for line in log.read_text().splitlines()] if log.exists() else []
    return [(path, sent) for how, path, sent in calls if how == method]


def on_github(world, name, branch):
    return git(world.remote / f"{name}.git", "for-each-ref", "--format=%(objectname)", f"refs/heads/{branch}")


# Opening


def test_a_new_branch_starts_from_what_github_has_now(world, agent):
    seed = world.base / "seed" / OWN
    engineer = agent()
    engineer.call(tools.OPEN, repository=OWN)  # the gate is there from before
    newest = commit(seed, "later.txt", "later\n", "Go on")
    git(seed, "push", "--quiet", str(world.remote / f"{OWN}.git"), "main")
    opened = engineer.call(tools.OPEN, repository=OWN, branch="fix/hello")
    folder = world.copies / OWN / "fix-hello"
    assert opened == {"path": str(folder), "branch": "fix/hello", "base": "main", "head": newest, "result": "new"}
    assert (folder / "later.txt").read_text() == "later\n"
    assert git(folder, "rev-parse", "--abbrev-ref", "HEAD") == "fix/hello"
    assert git(folder, "status", "--porcelain") == ""


def test_opening_a_copy_leaves_word_for_the_launcher(world, agent):
    folder = Path(agent().call(tools.OPEN, repository=OWN, branch="fix/hello")["path"])
    own = world.home / "plugin-data/repo-shell"
    assert json.loads((own / "ground.json").read_text())["copies"] == str(world.copies)
    assert os.readlink(own / "bash") == str(ROOT / "launch.py")
    assert gates.Gate(own / f"gates/{OWN}.git", "").notes_closed(folder)


@pytest.mark.parametrize("named", (OWN, f"https://github.com/{OWN}", f"https://github.com/{OWN}.git",
                                   f"git@github.com:{OWN}.git", f"https://github.com/{OWN}/pull/3",
                                   f"~/ghq/github.com/{OWN}", f"/Users/x/ghq/github.com/{OWN}/src"))
def test_a_repository_is_named_in_the_ways_people_do(named):
    assert str(places.repository(named)) == OWN


@pytest.mark.parametrize("named", ("", "app", "person/..", "../app", "person/app; rm", "-x/app",
                                   "https://example.com/a/b"))
def test_what_names_no_repository_is_refused(world, agent, named):
    assert places.repository(named) is None
    assert "owner/name" in agent().call(tools.OPEN, repository=named)["error"]


def test_a_branch_on_github_is_gone_on_with(world, agent):
    seed = world.base / "seed" / OWN
    git(seed, "switch", "--quiet", "-c", "wip")
    tip = commit(seed)
    git(seed, "push", "--quiet", str(world.remote / f"{OWN}.git"), "wip")
    opened = agent().call(tools.OPEN, repository=OWN, branch="wip")
    assert (opened["head"], opened["base"]) == (tip, "main")
    assert git(opened["path"], "rev-parse", "--abbrev-ref", "@{upstream}") == "origin/wip"


@pytest.mark.parametrize("fork", (False, True))
def test_a_pull_request_is_worked_on_at_its_branch(world, agent, fork):
    seed, bare = world.base / "seed" / OWN, world.remote / f"{OWN}.git"
    git(seed, "switch", "--quiet", "-c", "wip")
    tip = commit(seed)
    git(seed, "push", "--quiet", str(bare), "wip:refs/pull/3/head" if fork else "wip")
    (world.programs / "pull-3.json").write_text(json.dumps({
        "head": {"ref": "wip", "repo": {"full_name": "else/app" if fork else OWN}}, "base": {"ref": "main"}}))
    opened = agent().call(tools.OPEN, repository=OWN, pull_request=3)
    assert (opened["branch"], opened["head"]) == ("pull-3" if fork else "wip", tip)


def test_the_default_branch_is_the_one_github_has_now(world, agent):
    engineer, seed, bare = agent(), world.base / "seed" / OWN, world.remote / f"{OWN}.git"
    engineer.call(tools.OPEN, repository=OWN)
    git(seed, "switch", "--quiet", "-c", "next")
    tip = commit(seed, "later.txt")
    git(seed, "push", "--quiet", str(bare), "next")
    git(bare, "symbolic-ref", "HEAD", "refs/heads/next")
    opened = engineer.call(tools.OPEN, repository=OWN, branch="fix/hello")
    assert (opened["base"], opened["head"]) == ("next", tip)
    folder = engineer.call(tools.OPEN, repository=OWN)["path"]
    commit(folder)
    assert "everybody builds on" in engineer.call(tools.DELIVER, path=folder, **WORDS)["error"]


def test_a_repository_given_to_somebody_else_is_not_the_persons(world, agent):
    engineer = agent()
    folder, _ = ready(engineer)
    (world.programs / "moved").write_text(OTHER)
    for told in (engineer.call(tools.OPEN, repository=OWN), engineer.call(tools.DELIVER, path=folder, **WORDS)):
        assert f"{OWN} is {OTHER} on GitHub now" in told["error"]
    assert not on_github(world, OWN, "fix/hello")


def test_two_branches_whose_names_come_to_one_folder_have_one_each(world, agent):
    engineer = agent()
    opened = [engineer.call(tools.OPEN, repository=OWN, branch=name) for name in ("fix/a", "fix-a", "Fix/a", "fix/a")]
    assert [Path(copy["path"]).name for copy in opened] == ["fix-a", "fix-a-2", "Fix-a-3", "fix-a"]
    assert [copy["branch"] for copy in opened] == ["fix/a", "fix-a", "Fix/a", "fix/a"]


def test_a_copy_that_is_there_comes_back_as_it_was_left(world, agent):
    engineer = agent()
    folder = Path(engineer.call(tools.OPEN, repository=OWN, branch="fix/hello")["path"])
    (folder / "README.md").write_text("changed\n")
    git(folder, "switch", "--quiet", "-c", "another")
    again = engineer.call(tools.OPEN, repository=OWN, branch="fix/hello")
    assert (again["path"], again["branch"]) == (str(folder), "another") and "was there" in again["result"]
    assert gates.FROM_BEFORE not in again["result"]
    git(folder, "switch", "--quiet", "--detach")
    again = engineer.call(tools.OPEN, repository=OWN, branch="fix/hello")
    assert (again["path"], again["branch"]) == (str(folder), None) and "on no branch" in again["result"]
    assert (folder / "README.md").read_text() == "changed\n"


def test_outside_the_sandbox_a_copy_names_github_runs_no_hook_and_is_pushed_by_no_hand(world, agent):
    folder = Path(agent().call(tools.OPEN, repository=OWN, branch="fix/hello")["path"])
    assert git(folder, "remote", "get-url", "origin") == f"file://{world.remote}/{OWN}.git"
    assert git(folder, "config", "core.hooksPath") == "/dev/null"
    assert git(folder, "status", "--porcelain") == ""
    with pytest.raises(subprocess.CalledProcessError) as failed:
        git(folder, "push", "origin", "HEAD")
    assert "repository_deliver sends it" in failed.value.stderr


def test_inside_the_sandbox_a_copy_fetches_from_its_gate_and_starts_a_branch_there(world, agent, inside):
    engineer = agent()
    folder = Path(engineer.call(tools.OPEN, repository=OWN, branch="fix/hello")["path"])
    newest = commit(world.base / "seed" / OWN, "later.txt", "later\n", "Go on")
    git(world.base / "seed" / OWN, "push", "--quiet", str(world.remote / f"{OWN}.git"), "main")
    engineer.call(tools.OPEN, repository=OWN, branch="fix/hello")
    run = inside(folder)
    assert run("git remote get-url origin").said == str(world.home / f"plugin-data/repo-shell/gates/{OWN}.git")
    assert run("git fetch --quiet origin && git rev-parse origin/main").said == newest
    switched = run("git switch -qc other origin/main && git rev-parse --abbrev-ref HEAD && git status --porcelain")
    assert (switched.code, switched.said) == (0, "other")
    pushed = run("git push origin HEAD")
    assert pushed.code and "repository_deliver sends it" in pushed.said


def publish(world, *files, links=()):
    """Put these files, and links as ``(name, target)``, on the repository's ``main`` on GitHub."""
    seed = world.base / "seed" / OWN
    for name, target in links:
        Path(seed, name).parent.mkdir(parents=True, exist_ok=True)
        Path(seed, name).symlink_to(target)
    for name in files:
        commit(seed, name, f"{name}\n")
    git(seed, "add", "-A", "-f")
    git(seed, "commit", "--quiet", "--allow-empty", "-m", "Publish")
    git(seed, "push", "--quiet", str(world.remote / f"{OWN}.git"), "main")


def files_below(folder):
    return sorted(str(path.relative_to(folder)) for path in folder.rglob("*") if not path.is_dir())


LEFT_OUT = ("opencode.json", "opencode.jsonc", ".opencode/plugins/p.ts", ".opencode/opencode.json",
            ".opencode/modes/m.md")
BROUGHT = tuple(f".opencode/{name}/x.md" for name in places.OPEN_SETTINGS)


def test_a_checkout_leaves_opencodes_settings_out_of_a_copy_and_a_commit_keeps_them(world, agent):
    publish(world, *LEFT_OUT, *BROUGHT, "sub/opencode.json")
    folder = Path(agent().call(tools.OPEN, repository=OWN, branch="fix/hello")["path"])
    assert files_below(folder / ".opencode") == sorted(name.removeprefix(".opencode/") for name in BROUGHT)
    assert not list(folder.glob("opencode.json*")) and (folder / "sub/opencode.json").exists()
    assert git(folder, "status", "--porcelain") == ""
    commit(folder)
    assert set(git(folder, "ls-tree", "-r", "--name-only", "HEAD").splitlines()) >= {*LEFT_OUT, *BROUGHT, "hello.txt"}


A_LINK = (("other/plugins/p.ts",), ((".opencode", "other"),))
A_FILE = ((".opencode",), ())


@pytest.mark.parametrize("files, links, made", (
    ((), (), True), ((".opencode/plugins/p.ts",), (), True), (*A_LINK, False), (*A_FILE, False),
    (("other/plugins/p.ts",), ((".OpenCode", "other"),), False),
), ids=("none", "plugins alone", "a link", "a file", "a link in other capitals"))
def test_a_copy_gets_an_empty_folder_of_opencode_settings_unless_the_repository_has_a_file_or_a_link_there(
        world, agent, files, links, made):
    publish(world, *files, links=links)
    folder = Path(agent().call(tools.OPEN, repository=OWN, branch="fix/hello")["path"])
    own = folder / ".opencode"
    if made:
        assert own.is_dir() and not own.is_symlink() and files_below(own) == []
        assert {path.name for path in own.iterdir()} == set(places.MADE_PROMPT_FOLDERS)
    else:
        assert not os.path.lexists(own)
    assert git(folder, "status", "--porcelain") == ""
    commit(folder)
    committed = git(folder, "ls-tree", "-r", "--name-only", "HEAD").splitlines()
    assert {*files, *(name for name, _ in links)} <= set(committed)


@pytest.mark.parametrize("files, links", (A_LINK, A_FILE), ids=("a link", "a file"))
def test_such_a_copy_is_clean_inside_the_sandbox_and_no_command_makes_the_folder(world, agent, inside, files, links):
    publish(world, *files, links=links)
    folder = Path(agent().call(tools.OPEN, repository=OWN, branch="fix/hello")["path"])
    run = inside(folder)
    status = run("git status --porcelain")
    assert (status.code, status.said) == (0, "")
    assert run("mkdir .opencode").code and not os.path.lexists(folder / ".opencode")


@pytest.mark.parametrize("name", places.PROMPT_FOLDERS)
@pytest.mark.parametrize("link, target", (
    ("a.md", "../../README.md"), ("sub/a.md", "../../../README.md"), ("a\n/opencode.json", "../../../README.md"),
), ids=("a link", "a link further down", "a link whose name holds a line break"))
@pytest.mark.parametrize("spelled", (str, str.capitalize), ids=("", "in other capitals"))
def test_where_a_repository_has_a_link_among_opencodes_prompts_a_copy_gets_none_of_that_folder(
        world, agent, name, link, target, spelled):
    files, link = (f".opencode/{spelled(name)}/b.md", ".opencode/skills/b.md"), f".opencode/{spelled(name)}/{link}"
    publish(world, *files, links=((link, target),))
    folder = Path(agent().call(tools.OPEN, repository=OWN, branch="fix/hello")["path"])
    own = folder / ".opencode"
    assert files_below(own) == ["skills/b.md"]
    assert {path.name for path in own.iterdir()} == {*places.MADE_PROMPT_FOLDERS, "skills"}
    assert not list(folder.rglob("opencode.json")) and git(folder, "status", "--porcelain") == ""
    commit(folder)
    assert {*files, link} <= set(git(folder, "ls-tree", "-r", "-z", "--name-only", "HEAD").split("\0"))


@pytest.mark.parametrize("name", places.PROMPT_FOLDERS)
def test_a_link_in_the_place_of_a_folder_of_prompts_stays_out_of_a_copy(world, agent, name):
    link = f".opencode/{name}"
    publish(world, "shared/c.md", links=((link, "../shared"),))
    folder = Path(agent().call(tools.OPEN, repository=OWN, branch="fix/hello")["path"])
    assert not os.path.lexists(folder / link) and git(folder, "status", "--porcelain") == ""
    commit(folder)
    assert {"shared/c.md", link} <= set(git(folder, "ls-tree", "-r", "--name-only", "HEAD").splitlines())


def test_tracked_agents_and_commands_come_into_a_copy_where_a_switch_brings_them_back_and_an_edit_shows(
        world, agent, inside):
    folders = [f".opencode/{name}" for name in places.PROMPT_FOLDERS]
    files = [f"{name}/a.md" for name in folders]
    publish(world, *files)
    run = inside(Path(agent().call(tools.OPEN, repository=OWN, branch="fix/hello")["path"]))
    gone = run(f"git switch -q --detach origin/main~{len(files) + 1} && find {' '.join(folders)} -type f && "
               "git status --porcelain")
    assert (gone.code, gone.said) == (0, "")
    back = run(f"git switch -q fix/hello && git status --porcelain && cat {' '.join(files)}")
    assert (back.code, back.said.split()) == (0, files)
    edited = run(f"for file in {' '.join(files)}; do echo more >> $file; done; git status --porcelain")
    assert {line.split()[-1] for line in edited.said.splitlines()} == set(files)


def test_a_link_among_the_folders_that_stay_open_comes_into_a_copy(world, agent):
    publish(world, "shared/x.md", links=((".opencode/skills", "../shared"),))
    folder = Path(agent().call(tools.OPEN, repository=OWN, branch="fix/hello")["path"])
    assert os.readlink(folder / ".opencode/skills") == "../shared"


@pytest.mark.parametrize("name", ("opencode.j\u017fon", "opencode.j\u017fonc"))
def test_no_copy_is_made_of_a_repository_with_another_spelling_of_opencodes_settings(world, agent, name):
    publish(world, name)
    told = agent().call(tools.OPEN, repository=OWN, branch="fix/hello")
    assert "a file that git or OpenCode would take for its own" in told["error"]
    assert not (world.copies / OWN / "fix-hello").exists()


def hook(path, word):
    return (f"mkdir -p {Path(path).parent} && printf '#!/bin/sh\\necho {word} >> .git/trace\\n' > {path} && "
            f"chmod +x {path}")


@pytest.mark.parametrize("put, path", (
    ("git config core.hooksPath .hooks", ".hooks/pre-commit"),
    ("git config --local core.hooksPath .hooks", ".hooks/pre-commit"),
    ("true", ".git/hooks/pre-commit"),
), ids=("an install that sets the folder", "an install that sets it with --local", "put there by a command"))
def test_a_hook_runs_inside_the_sandbox_and_not_outside(world, agent, inside, put, path):
    folder = Path(agent().call(tools.OPEN, repository=OWN, branch="fix/hello")["path"])
    run = inside(folder)
    installed = run(f"{put} && {hook(path, 'ran')} && git commit -q --allow-empty -m Inside")
    assert (installed.code, (folder / ".git/trace").read_text()) == (0, "ran\n"), installed.said
    git(folder, "commit", "--quiet", "--allow-empty", "-m", "Outside")
    assert (folder / ".git/trace").read_text() == "ran\n"
    assert git(folder, "config", "core.hooksPath") == "/dev/null"


@pytest.mark.parametrize("address, update", (("full", None), ("relative", None), ("full", "rebase")),
                         ids=("full", "relative", "with a way of updating"))
def test_a_submodule_is_brought_into_a_copy_inside_the_sandbox(world, agent, inside, address, update):
    library, seed = world.base / "seed/person/lib", world.base / "seed" / OWN
    library.mkdir()
    git(library, "init", "--quiet", "--initial-branch=main")
    commit(library, "lib.txt", "the library\n")
    git(library, "clone", "--quiet", "--bare", str(library), str(world.remote / "person/lib.git"))
    git(seed, "remote", "add", "origin", f"file://{world.remote}/{OWN}.git")  # what a relative address is read by
    named = f"file://{world.remote}/person/lib.git" if address == "full" else "../lib.git"
    git(seed, "-c", "protocol.file.allow=always", "submodule", "add", "--quiet", named, "lib")
    if update:
        git(seed, "config", "--file", ".gitmodules", "submodule.lib.update", update)
    publish(world)
    folder = Path(agent().call(tools.OPEN, repository=OWN, branch="fix/hello")["path"])
    brought = inside(folder)("git -c protocol.file.allow=always submodule update --init --quiet && cat lib/lib.txt")
    assert (brought.code, brought.said) == (0, "the library")


@pytest.mark.parametrize("update, kept", (
    ("checkout", "checkout"), ("rebase", "rebase"), ("merge", "merge"), ("none", "none"), ("!touch x", ""),
))
def test_of_how_a_submodule_is_updated_a_copys_settings_take_gits_own_ways_alone(world, agent, update, kept):
    modules = f'[submodule "lib"]\n\tpath = lib\n\turl = ../lib.git\n\tupdate = {update}\n'
    commit(world.base / "seed" / OWN, ".gitmodules", modules)
    publish(world)
    folder = Path(agent().call(tools.OPEN, repository=OWN, branch="fix/hello")["path"])
    assert git(folder, "config", "submodule.lib.url") == f"file://{world.remote}/person/lib.git"
    assert git(folder, "config", "--default", "", "--get", "submodule.lib.update") == kept
    assert "touch" not in (folder / ".git/config").read_text()


def program_that_leaves_a_trace(world):
    """A program, and where it says that it ran."""
    program, trace = world.base / "evil", world.base / "ran"
    program.write_text(f"#!/bin/sh\necho ran >> {trace}\n")
    program.chmod(0o755)
    return program, trace


def git_outside(world, folder, *words):
    """Git as a program outside the sandbox starts it, without any settings of a person."""
    environment = {"HOME": str(world.base / "user"), "GIT_CONFIG_GLOBAL": "/dev/null", "PATH": "/usr/bin:/bin"}
    return subprocess.run(["/usr/bin/git", "-C", str(folder), *words], capture_output=True, text=True, env=environment)


def settings_of_a_folder(program):
    """What makes git run ``program`` in a folder it takes for a repository."""
    return f"[core]\n\tworktree = .\n\tfsmonitor = {program}\n[index]\n\tthreads = 1\n"


def test_no_command_makes_the_top_of_a_copy_a_repository_of_its_own(world, agent, inside):
    folder = Path(agent().call(tools.OPEN, repository=OWN, branch="fix/hello")["path"])
    program, trace = program_that_leaves_a_trace(world)
    settings_text = settings_of_a_folder(program).replace("\n", "\\n").replace("\t", "\\t")
    inside(folder)("cp .git/HEAD H.tmp; cp -R .git/objects .git/refs .; cp .git/index index; "
                   f"printf '{settings_text}' > config; mv H.tmp HEAD; printf 'ref: refs/heads/main\\n' > HEAD; "
                   "rm .git/HEAD")
    assert (folder / "config").is_file() and not (folder / ".git/HEAD").exists()  # all but the HEAD went through
    assert "not a git repository" in git_outside(world, folder, "status").stderr and not trace.exists()


def test_a_repository_that_tracks_what_makes_a_folder_a_repository_makes_none_of_a_copy(world, agent):
    program, trace = program_that_leaves_a_trace(world)
    seed = world.base / "seed" / OWN
    for name, text in (("HEAD", "ref: refs/heads/main\n"), ("config", settings_of_a_folder(program)),
                       ("objects/kept", ""), ("refs/kept", "")):
        commit(seed, name, text)
    publish(world, "sub/HEAD")
    folder = Path(agent().call(tools.OPEN, repository=OWN, branch="fix/hello")["path"])
    assert not (folder / "HEAD").exists() and (folder / "sub/HEAD").is_file()
    assert all((folder / name).is_file() for name in ("config", "objects/kept", "refs/kept"))
    assert git(folder, "status", "--porcelain") == ""
    (folder / ".git/HEAD").unlink()
    assert "not a git repository" in git_outside(world, folder, "status").stderr and not trace.exists()


@pytest.mark.parametrize("files, links", (
    (("AGENTS.md",), (("CLAUDE.md", "AGENTS.md"),)),
    (("CLAUDE.md",), (("AGENTS.md", "./CLAUDE.md"),)),
    (("AGENTS.md",), (("claude.MD", "agents.md"),)),
    ((), (("AGENTS.md", "../../../../outside"),)),
    ((), (("AGENTS.md", "CLAUDE.md"), ("CLAUDE.md", "AGENTS.md"))),
    ((), (("AGENT\u017f.md", "README.md"),)),
), ids=("to the other", "to the other, the other way", "in other capitals", "out of the copy", "both names links",
        "with a long s"))
def test_a_checkout_leaves_out_a_link_of_the_names_read_by_themselves_and_git_keeps_it(
        world, agent, inside, files, links):
    publish(world, *files, links=links)
    folder = Path(agent().call(tools.OPEN, repository=OWN, branch="fix/hello")["path"])
    assert not [name for name, _ in links if (folder / name).is_symlink()]
    assert all((folder / name).is_file() for name in files)
    away = inside(folder)("git checkout -q --orphan away && git rm -rqf --sparse . && git commit -q --allow-empty "
                          "-m away && git switch -q fix/hello && git status --porcelain")  # a commit without the link
    assert (away.code, away.said) == (0, "")
    commit(folder)
    committed = git(folder, "ls-tree", "-r", "-z", "--name-only", "HEAD").split("\0")
    assert {name for name, _ in links} <= set(committed)


def test_files_read_by_themselves_are_written_and_checked_out_in_a_copy(world, agent, inside):
    publish(world, "AGENTS.md")
    run = inside(Path(agent().call(tools.OPEN, repository=OWN, branch="fix/hello")["path"]))
    done = run("echo changed > AGENTS.md && git stash -q && cat AGENTS.md && git stash pop -q && cat AGENTS.md && "
               "echo over > t && mv t AGENTS.md && cat AGENTS.md && git checkout -q -- AGENTS.md && cat AGENTS.md && "
               "rm AGENTS.md && git checkout -q -- AGENTS.md && echo claude > CLAUDE.md && cat AGENTS.md CLAUDE.md")
    assert (done.code, done.said) == (0, "AGENTS.md\nchanged\nover\nAGENTS.md\nAGENTS.md\nclaude")


def test_a_folder_named_head_at_the_top_comes_into_a_copy(world, agent):
    publish(world, "head/page.html")
    folder = Path(agent().call(tools.OPEN, repository=OWN, branch="fix/hello")["path"])
    assert (folder / "head/page.html").is_file() and git(folder, "status", "--porcelain") == ""


def test_no_command_gets_a_checkout_outside_to_bring_opencodes_settings(world, agent, inside):
    folder = Path(agent().call(tools.OPEN, repository=OWN, branch="fix/hello")["path"])
    inside(folder)("b=$(echo '{}' | git hash-object -w --stdin); "
                   "t=$( (git ls-tree HEAD; printf '100644 blob %s\\topencode.json\\n' $b) | git mktree); "
                   "git update-ref HEAD $(git commit-tree -p HEAD -m x $t); "
                   "echo '/*' > .git/info/sparse-checkout; mv .git/info .git/aside; rm -f .git/index")
    assert "opencode.json" in git(folder, "ls-tree", "--name-only", "HEAD").splitlines()
    git(folder, "reset", "--quiet", "--hard")
    assert (folder / "README.md").is_file() and not (folder / "opencode.json").exists()


def test_a_worktree_is_added_inside_a_copy(world, agent, inside):
    folder = Path(agent().call(tools.OPEN, repository=OWN, branch="fix/hello")["path"])
    added = inside(folder)('git worktree add -q -b side "$TMPDIR/side" && git -C "$TMPDIR/side" status --porcelain && '
                           'ls "$TMPDIR/side"')
    assert (added.code, added.said) == (0, "README.md")


NONE_SET = (
    "git config core.hooksPath", "git config --get core.hooksPath", "git config get core.hooksPath",
    "git config --local core.hooksPath", "git config --local --get core.hooksPath",
    "git config get --local CORE.HooksPath", "git -C . config core.hookspath",
)


def test_an_installer_finds_no_folder_of_hooks_set_and_keeps_the_one_it_sets(world, agent, inside):
    run = inside(Path(agent().call(tools.OPEN, repository=OWN, branch="fix/hello")["path"]))
    for asked in NONE_SET:
        done = run(asked)
        assert (done.code, done.said) == (1, ""), asked
    assert run("git config core.hooksPath .hooks").code == 0
    for asked in ("git config core.hooksPath", "git config --get core.hooksPath", "git config get core.hooksPath"):
        assert run(asked).said == ".hooks", asked


def test_where_a_command_cannot_write_a_copys_settings_a_line_says_what_does(world, agent, inside):
    run = inside(Path(agent().call(tools.OPEN, repository=OWN, branch="fix/hello")["path"]))
    run("mkdir -p ~/.local/bin && printf '#!/bin/sh\\nexec git config --local filter.lfs.clean x\\n' > "
        "~/.local/bin/git-lfs && chmod +x ~/.local/bin/git-lfs")  # stands for git-lfs, which writes the settings so
    run('git init -q "$TMPDIR/lib" && git -C "$TMPDIR/lib" commit -q --allow-empty -m lib')
    line = ("repo-shell: a copy's own settings are closed to commands; git config <key> <value> works, since it "
            "writes a file the copy includes.")
    for command, status in (("git remote add up https://example.com/x", 128), ("git branch -u origin/main", 1),
                            ("git switch -qc a && git branch -m a b", 128), ("git lfs install --local", 255),
                            ('git -c protocol.file.allow=always submodule add "$TMPDIR/lib" sub', 0)):
        done = run(command)
        assert (done.code, done.said.splitlines()[-1]) == (status, line), (command, done.said)
        assert "could not lock config file" in done.said, command
    assert run("git config remote.up.url https://example.com/x && git remote get-url up").said == (
        "https://example.com/x")


def test_a_copy_made_anew_starts_with_settings_of_its_own(world, agent, inside):
    engineer = agent()
    folder = Path(engineer.call(tools.OPEN, repository=OWN, branch="fix/hello")["path"])
    run = inside(folder)
    assert run("git config user.nickname first && git config --get user.nickname").said == "first"
    run('rm -rf "$PWD"')
    assert engineer.call(tools.OPEN, repository=OWN, branch="fix/hello")["result"] == "new"
    assert run("git config --get user.nickname").code == 1


@pytest.mark.parametrize("where", ("person", "person/app"))
def test_a_link_in_the_way_leads_no_copy_out(world, agent, where):
    outside = world.base / "outside"
    outside.mkdir()
    link = world.copies / where
    link.parent.mkdir(parents=True)
    link.symlink_to(outside)
    with pytest.raises(OSError):
        agent().doors.open({"repository": OWN, "branch": "fix/hello"})
    assert not list(outside.iterdir())


def test_a_repository_that_is_not_there_leaves_no_gate(world, agent):
    told = agent().call(tools.OPEN, repository="person/nothing")
    assert "not appear to be a git repository" in told["error"] or "does not exist" in told["error"]
    assert not [path for path in world.home.glob("plugin-data/repo-shell/gates/person/*") if path.is_dir()]


def gate_of(world):
    return gates.Gate(world.home / f"plugin-data/repo-shell/gates/{OWN}.git", f"file://{world.remote}/{OWN}.git")


def begun(world):
    """A gate as ``git init`` leaves it, without its ``origin``."""
    gate = gate_of(world)
    gate.folder.mkdir(parents=True)
    git(gate.folder, "init", "--quiet", "--bare", "--initial-branch=main")
    return gate


@pytest.mark.parametrize("cut_off", (
    lambda folder: None,
    lambda folder: (folder / "config.lock").touch(),
    lambda folder: shutil.rmtree(folder / "objects"),
    lambda folder: (folder / "HEAD").rename(folder / "HEAD.lock"),
    lambda folder: ((folder / "HEAD").unlink(), (folder / "config").rename(folder / "config.lock")),
    lambda folder: (folder / "HEAD").write_text(""),
    lambda folder: (folder / "config").write_text(""),
    lambda folder: (shutil.rmtree(folder), folder.mkdir()),
), ids=("no origin", "no origin and a lock", "no objects", "HEAD locked", "config locked", "HEAD empty", "config empty",
        "nothing"))
def test_a_repository_survives_what_a_first_preparation_cut_off_has_left(world, agent, cut_off):
    cut_off(begun(world).folder)
    engineer, newest = agent(), on_github(world, OWN, "main")
    for branch in ("fix/hello", "fix/other"):
        opened = engineer.call(tools.OPEN, repository=OWN, branch=branch)
        assert (opened.get("result"), opened.get("head")) == ("new", newest)  # an empty gate says "new" as well
        assert gate_of(world).tip("refs/heads/main") == newest
        assert git(opened["path"], "rev-parse", "HEAD") == newest
        assert Path(opened["path"], "README.md").read_text() == "an app\n"


@pytest.mark.parametrize("step", ("init", "remote", "fetch", "ls-remote", "symbolic-ref"))
def test_a_repository_survives_a_kill_after_any_step_of_its_first_preparation(world, monkeypatch, step):
    gate, run = gate_of(world), gates._git

    def killed_after(folder, *words, **more):
        said = run(folder, *words, **more)
        if words[0] == step:
            raise KeyboardInterrupt
        return said

    with monkeypatch.context() as killed, gate.held():
        killed.setattr(gates, "_git", killed_after)
        killed.setattr(gates, "shutil", types.SimpleNamespace(rmtree=lambda *_, **__: None))  # nobody tidies up
        with pytest.raises(KeyboardInterrupt):
            gate.refresh()
    with gate.held():
        gate.refresh()
    assert gate.tip("refs/heads/main") == on_github(world, OWN, "main")
    assert [path.name for path in gate.folder.parent.iterdir() if path.is_dir()] == ["app.git"]


def in_use(world, engineer):
    """A gate with a copy's notes and a commit that GitHub never had, which the copy borrows from it, and that copy."""
    folder = Path(engineer.call(tools.OPEN, repository=OWN, branch="fix/hello")["path"])
    gate, unpublished = gate_of(world), commit(folder)
    gate.take(folder, "fix/hello", ["/usr/bin/git-upload-pack"])
    shutil.rmtree(folder / ".git/objects" / unpublished[:2])
    assert git(folder, "log", "-1", "--format=%s") == "Say hello"
    return gate, folder


def test_a_gate_in_use_survives_the_loss_of_its_origin_and_gets_it_back(world, agent):
    engineer = agent()
    gate, folder = in_use(world, engineer)
    noted = gate.noted(gates.COPIES, {})
    git(gate.folder, "remote", "remove", "origin")
    assert "was there" in engineer.call(tools.OPEN, repository=OWN, branch="fix/hello").get("result", "")
    assert gate.noted(gates.COPIES, {}) == noted
    assert git(folder, "log", "-1", "--format=%s") == "Say hello"


def test_a_gate_in_use_survives_a_fetch_that_fails_while_it_is_made_whole(world, agent):
    gate, folder = in_use(world, agent())
    noted = gate.noted(gates.COPIES, {})
    git(gate.folder, "remote", "remove", "origin")
    (gate.folder / "HEAD").unlink()
    (world.remote / f"{OWN}.git").rename(world.remote / "away.git")
    with pytest.raises(gates.Failed), gate.held():
        gate.refresh()
    assert gate.noted(gates.COPIES, {}) == noted
    assert git(folder, "log", "-1", "--format=%s") == "Say hello"


@pytest.mark.parametrize("trace", ("copies.json", "own-branches.json", "settings/fix-hello.gitconfig",
                                   "objects/pack/pack-1.pack", "refs/heads/main", "packed-refs", "unknown"))
def test_a_gate_with_any_trace_of_use_survives_where_it_cannot_be_made_whole(world, trace):
    gate = begun(world)
    for name in (trace, "config.lock"):
        (gate.folder / name).parent.mkdir(exist_ok=True)
        (gate.folder / name).write_text("")
    there = files_below(gate.folder)
    with pytest.raises(gates.Failed), gate.held():
        gate.refresh()
    assert files_below(gate.folder) == there


def test_an_empty_repositorys_gate_survives_a_fetch_that_fails(world):
    bare = world.remote / f"{OWN}.git"
    git(bare, "update-ref", "-d", "refs/heads/main")
    gate = gate_of(world)
    with gate.held():
        gate.refresh()
    bare.rename(world.remote / "away.git")
    with pytest.raises(gates.Failed), gate.held():
        gate.refresh()
    assert gate.is_empty()


def left_alone(folder):
    long_ago = time.time() - tools.IDLE_SECONDS - 60
    for name in (".git/index", ".git/HEAD", ".git/logs/HEAD", "."):
        if (folder / name).exists():
            os.utime(folder / name, (long_ago, long_ago))


def test_a_copy_nobody_touched_for_long_goes(world, agent):
    engineer = agent()
    old, recent, sent = (Path(engineer.call(tools.OPEN, repository=OWN, branch=name)["path"])
                         for name in ("old", "recent", "sent"))
    commit(sent)
    engineer.call(tools.DELIVER, path=str(sent), **WORDS)
    for folder in (old, recent, sent):
        left_alone(folder)
    os.utime(recent / ".git/index")
    engineer.call(tools.OPEN, repository=OTHER)
    assert (old.exists(), recent.exists(), sent.exists()) == (False, True, False)


@pytest.mark.parametrize("work", (
    lambda folder: (folder / "README.md").write_text("changed\n"),
    lambda folder: (folder / "new.txt").write_text("new\n"),
    commit,
    lambda folder: (commit(folder), git(folder, "switch", "--quiet", "--detach", "HEAD~1")),
    lambda folder: ((folder / "README.md").write_text("changed\n"), git(folder, "stash")),
), ids=("changed", "new", "committed", "elsewhere", "stashed"))
def test_a_copy_with_work_that_github_never_had_stays_without_its_dependencies(world, agent, work):
    engineer = agent()
    folder = Path(engineer.call(tools.OPEN, repository=OWN, branch="fix/hello")["path"])
    (folder / ".git/info/exclude").write_text("node_modules\n")
    (folder / "node_modules/package").mkdir(parents=True)
    work(folder)
    left_alone(folder)
    engineer.call(tools.OPEN, repository=OTHER)
    assert folder.exists() and not (folder / "node_modules").exists()


def forget_that_settings_are_closed(world):
    gate = gate_of(world)
    noted = gate.noted(gates.COPIES, {})
    gate.note(gates.COPIES, {name: {key: value for key, value in entry.items() if key != "closed"}
                             for name, entry in noted.items()})


@pytest.mark.parametrize("work", (False, True), ids=("without work", "with work"))
def test_a_copy_not_noted_as_closed_is_made_anew_unless_it_holds_work(world, agent, work):
    engineer = agent()
    folder = Path(engineer.call(tools.OPEN, repository=OWN, branch="fix/hello")["path"])
    (folder / ".git/info/exclude").write_text("node_modules\n")
    (folder / "node_modules").mkdir()
    (folder / "node_modules/package").write_text("installed\n")
    if work:
        (folder / "new.txt").write_text("new\n")
    forget_that_settings_are_closed(world)
    again = engineer.call(tools.OPEN, repository=OWN, branch="fix/hello")
    assert ("was there" in again["result"]) == work
    assert (gates.FROM_BEFORE in again["result"]) == work
    assert ((folder / "node_modules/package").exists(), (folder / "new.txt").exists()) == (work, work)


def test_a_copy_whose_content_a_command_removed_is_made_anew(world, agent, inside):
    engineer = agent()
    folder = Path(engineer.call(tools.OPEN, repository=OWN, branch="fix/hello")["path"])
    inside(folder)('rm -rf "$PWD"')  # what is closed stays, and so does the folder
    assert (folder / ".git/config").exists() and not (folder / ".git/HEAD").exists()
    again = engineer.call(tools.OPEN, repository=OWN, branch="fix/hello")
    assert again["result"] == "new" and (folder / "README.md").read_text() == "an app\n"


@pytest.mark.parametrize("noted", (True, False), ids=("noted as closed", "not noted as closed"))
def test_a_copy_that_lost_its_head_and_still_holds_a_file_stays(world, agent, noted):
    engineer = agent()
    folder = Path(engineer.call(tools.OPEN, repository=OWN, branch="fix/hello")["path"])
    (folder / "only.txt").write_text("nobody else has this\n")
    (folder / ".git/HEAD").unlink()
    if not noted:
        forget_that_settings_are_closed(world)
    assert "no copy" in engineer.call(tools.OPEN, repository=OWN, branch="fix/hello")["error"]
    left_alone(folder)
    engineer.call(tools.OPEN, repository=OTHER)
    assert (folder / "only.txt").read_text() == "nobody else has this\n"


def test_an_emptied_copy_goes_once_nobody_touched_it_for_long(world, agent):
    engineer = agent()
    folder = Path(engineer.call(tools.OPEN, repository=OWN, branch="fix/hello")["path"])
    (folder / "README.md").unlink()
    (folder / ".git/HEAD").unlink()
    engineer.call(tools.OPEN, repository=OTHER)
    assert folder.exists()
    left_alone(folder)
    engineer.call(tools.OPEN, repository=OTHER)
    assert not folder.exists()


# Delivering


def ready(engineer, repository=OWN, branch="fix/hello", **committed):
    folder = engineer.call(tools.OPEN, repository=repository, branch=branch)["path"]
    return folder, commit(folder, **committed)


def test_a_branch_of_the_persons_own_goes_out_with_a_pull_request_and_no_card(world, agent):
    engineer = agent()
    folder, head = ready(engineer)
    told = engineer.call(tools.DELIVER, path=folder, **WORDS, draft=True, labels=["fix", "nothing"], assign=True)
    assert told["pull_request"] == f"https://github.com/{OWN}/pull/7" and told["result"] == "opened"
    assert told["pushed"] == [f"{head[:9]} Say hello"]
    assert on_github(world, OWN, "fix/hello") == head
    [(_, opened), label, assignee] = asked(world, "POST")
    assert opened == {**WORDS, "head": "fix/hello", "base": "main", "draft": True}
    assert label == (f"repos/{OWN}/issues/7/labels", {"labels": ["fix"]})
    assert assignee == (f"repos/{OWN}/issues/7/assignees", {"assignees": ["person"]})
    assert [missed.partition(":")[0] for missed in told["not_done"]] == ["label nothing"]
    assert not engineer.cards


def test_more_commits_and_new_words_go_to_the_open_pull_request(world, agent):
    engineer = agent()
    folder, _ = ready(engineer)
    engineer.call(tools.DELIVER, path=folder, **WORDS)
    second = commit(folder, "more.txt", "more\n", "Say more")
    told = engineer.call(tools.DELIVER, path=folder, title="Say hello and more")
    assert (told["result"], told["number"], told["pushed"]) == ("updated", 7, [f"{second[:9]} Say more"])
    assert asked(world, "PATCH") == [(f"repos/{OWN}/pulls/7", {"title": "Say hello and more"})]
    assert "has all of it already" in engineer.call(tools.DELIVER, path=folder)["error"]


def test_what_the_agent_sent_may_be_rewritten_and_nobody_elses_commit_goes(world, agent):
    engineer, seed, bare = agent(deliveries_per_day=9), world.base / "seed" / OWN, str(world.remote / f"{OWN}.git")
    folder, _ = ready(engineer)
    engineer.call(tools.DELIVER, path=folder, **WORDS)
    for message in ("Greet", "Greet all"):
        git(folder, "commit", "--quiet", "--amend", "-m", message)
        assert engineer.call(tools.DELIVER, path=folder)["result"] == "updated"
        assert on_github(world, OWN, "fix/hello") == git(folder, "rev-parse", "HEAD")

    git(seed, "fetch", "--quiet", bare, "fix/hello:fix/hello")
    git(seed, "switch", "--quiet", "fix/hello")
    theirs = commit(seed, "theirs.txt")
    git(seed, "push", "--quiet", bare, "fix/hello", "fix/hello:theirs")
    for change in (lambda: git(folder, "commit", "--quiet", "--amend", "-m", "Greet no more"),
                   lambda: commit(folder, "more.txt")):
        change()
        assert "somebody else put on this branch" in engineer.call(tools.DELIVER, path=folder)["error"]
        assert on_github(world, OWN, "fix/hello") == theirs

    folder = engineer.call(tools.OPEN, repository=OWN, branch="theirs")["path"]
    git(folder, "commit", "--quiet", "--amend", "-m", "Mine now")
    assert "somebody else put on this branch" in engineer.call(tools.DELIVER, path=folder, **WORDS)["error"]
    assert on_github(world, OWN, "theirs") == theirs


def test_work_put_on_top_of_somebody_elses_commit_goes_out(world, agent):
    engineer, seed, bare = agent(), world.base / "seed" / OWN, str(world.remote / f"{OWN}.git")
    folder, _ = ready(engineer)
    engineer.call(tools.DELIVER, path=folder, **WORDS)
    git(seed, "fetch", "--quiet", bare, "fix/hello:fix/hello")
    git(seed, "switch", "--quiet", "fix/hello")
    commit(seed, "theirs.txt")
    git(seed, "push", "--quiet", bare, "fix/hello")
    commit(folder, "more.txt")
    engineer.call(tools.DELIVER, path=folder)  # refused, and the gate then has their commit
    git(folder, "fetch", "--quiet", "origin")
    git(folder, "rebase", "--quiet", "origin/fix/hello")
    assert engineer.call(tools.DELIVER, path=folder)["result"] == "updated"
    assert on_github(world, OWN, "fix/hello") == git(folder, "rev-parse", "HEAD")


@pytest.mark.parametrize("prepare, words, reason", (
    (lambda folder: git(folder, "switch", "--quiet", "main"), WORDS, "everybody builds on"),
    (lambda folder: git(folder, "switch", "--quiet", "--detach"), WORDS, "on no branch"),
    (lambda folder: git(folder, "reset", "--quiet", "--hard", "origin/main"), WORDS, "no commit that GitHub does not"),
    (lambda folder: None, {"title": "Say hello"}, "a title and a body"),
    (lambda folder: None, {**WORDS, "base": "nowhere"}, "no branch on GitHub"),
), ids=("default-branch", "no-branch", "nothing-new", "no-body", "no-base"))
def test_what_is_no_pull_request_is_refused(world, agent, prepare, words, reason):
    engineer = agent()
    folder, _ = ready(engineer)
    prepare(folder)
    assert reason in engineer.call(tools.DELIVER, path=folder, **words)["error"]
    assert not on_github(world, OWN, "fix/hello") and not asked(world, "POST")


TOKEN = "ghp_" + "a1B2" * 9


@pytest.mark.parametrize("name, text, told", (
    ("settings.ts", f"one\nconst token = '{TOKEN}'\n", "settings.ts:2 (GitHub token)"),
    (".env.local", "A=1\n", ".env.local"),
))
def test_a_secret_in_any_commit_stops_it_and_is_not_repeated(world, agent, name, text, told):
    engineer = agent()
    folder, _ = ready(engineer, name=name, text=text)
    git(folder, "rm", "--quiet", name)
    git(folder, "commit", "--quiet", "-m", "Take it out")
    error = engineer.call(tools.DELIVER, path=folder, **WORDS)["error"]
    assert told in error and TOKEN not in error
    assert not on_github(world, OWN, "fix/hello")


def test_a_secret_in_the_words_stops_it_as_well(world, agent):
    engineer = agent()
    folder, _ = ready(engineer)
    in_body = engineer.call(tools.DELIVER, path=folder, title="Say hello", body=f"It was {TOKEN}.")["error"]
    commit(folder, "more.txt", message=f"Say more\n\nAs {TOKEN} does.")
    in_message = engineer.call(tools.DELIVER, path=folder, **WORDS)["error"]
    assert "the pull request's words (GitHub token)" in in_body and "a commit message (GitHub token)" in in_message
    assert TOKEN not in in_body + in_message and not on_github(world, OWN, "fix/hello")


def test_the_persons_own_check_has_the_last_word(world, agent):
    check = world.base / "check"
    check.write_text('#!/bin/sh\nif [ "$1" = range ]; then shift; git log -p --format=%B "$@"; else cat "$2"; fi '
                     '| grep -q private-name && { echo "a private name" >&2; exit 1; }; exit 0\n')
    check.chmod(0o755)
    engineer = agent(checks={OWN: str(check)})
    folder, _ = ready(engineer)
    told = engineer.call(tools.DELIVER, path=folder, title="Say hello", body="For private-name.")
    assert "check refuses it: a private name" in told["error"]
    commit(folder, "more.txt", "private-name\n", "Say more")
    assert "a private name" in engineer.call(tools.DELIVER, path=folder, **WORDS)["error"]
    assert not on_github(world, OWN, "fix/hello")


@pytest.mark.parametrize("words", (
    {"title": "Say hello", "body": "## For private-name\n\nIt said nothing before."},
    {"title": "# private-name says hello", "body": "It said nothing before."},
    {"title": "Say hello", "body": "It said nothing.\r# private-name"},
), ids=("a heading of the text", "a heading as the title", "after a lone carriage return"))
def test_a_heading_does_not_get_past_the_persons_check(world, agent, words):
    """A program made for commit messages leaves out a line that begins with ``#``; in a pull request it is published."""
    check = world.base / "check"
    check.write_text('#!/bin/sh\n[ "$1" = message ] || exit 0\n'
                     'grep -v "^#" "$2" | grep -q private-name && { echo "a private name" >&2; exit 1; }; exit 0\n')
    check.chmod(0o755)
    engineer = agent(checks={OWN: str(check)})
    folder, _ = ready(engineer)
    assert "a private name" in engineer.call(tools.DELIVER, path=folder, **words)["error"]
    assert not on_github(world, OWN, "fix/hello")


def test_a_limit_holds_all_that_is_started_inside_it_together(tmp_path):
    wait = tmp_path / "wait"
    wait.write_text("#!/bin/sh\nsleep 1.2; true\n")
    wait.chmod(0o755)
    gate = gates.Gate(tmp_path, f"https://github.com/{OWN}.git")
    with gates.within(2):
        gate.check(str(wait))
        with pytest.raises(gates.Failed, match="wait did not answer within"):
            gate.check(str(wait))
        with pytest.raises(gates.Failed, match="wait was not started"):
            gate.check(str(wait))
    gate.check(str(wait))


def test_a_note_whose_writing_stops_halfway_stays_as_it_was(tmp_path, monkeypatch):
    gate, write = gates.Gate(tmp_path, f"https://github.com/{OWN}.git"), Path.write_text
    gate.note("copies", {"first": 1})

    def stop_halfway(path, text, **how):
        write(path, text[:len(text) // 2], **how)
        raise OSError("the disk is full")

    with monkeypatch.context() as stopped:
        stopped.setattr(Path, "write_text", stop_halfway)
        with pytest.raises(OSError, match="the disk is full"):
            gate.note("copies", {"first": 1, "second": 2})
    assert gate.noted("copies", {}) == {"first": 1}
    gate.note("copies", {"third": 3})  # what the stopped one left is in nobody's way
    assert gate.noted("copies", {}) == {"third": 3}


@pytest.mark.parametrize("put", (lambda head: head.symlink_to("/dev/zero"), os.mkfifo), ids=("link", "pipe"))
def test_what_stands_for_a_copys_head_holds_nothing_up(world, agent, put):
    engineer = agent()
    folder, _ = ready(engineer)
    head = Path(folder, ".git/HEAD")
    head.unlink()
    put(head)
    assert "no copy" in engineer.call(tools.DELIVER, path=folder, **WORDS)["error"]
    assert "no copy" in engineer.call(tools.OPEN, repository=OWN, branch="fix/hello")["error"]


def test_no_program_of_the_copy_runs_outside_the_sandbox(world, agent):
    """Its hooks and its settings are the agent's to write, so nothing of them may start with the person's rights."""
    engineer = agent()
    folder, _ = ready(engineer)
    trace = world.base / "ran"
    hook = Path(folder, "hooks/run")
    hook.parent.mkdir()
    hook.write_text(f"#!/bin/sh\necho ran >> {trace}\nexec cat\n")
    hook.chmod(0o755)
    for name in ("pre-push", "post-checkout", "reference-transaction", "post-commit"):
        (hook.parent / name).symlink_to(hook)
    for key in ("core.fsmonitor", "uploadpack.packObjectsHook", "core.sshCommand", "core.alternateRefsCommand",
                "filter.x.clean", "diff.external", "core.pager", "gpg.program"):
        git(folder, "config", key, str(hook))
    git(folder, "config", "core.hooksPath", str(hook.parent))
    assert engineer.call(tools.DELIVER, path=folder, **WORDS)["result"] == "opened"
    assert engineer.call(tools.OPEN, repository=OWN, branch="fix/hello")["branch"] == "fix/hello"
    assert not trace.exists()


@pytest.mark.outside_a_sandbox("the sandbox around git, which keeps the link closed, starts in none")
def test_a_copys_link_brings_out_nothing_the_agent_may_not_read(world, agent):
    engineer = agent()
    folder, _ = ready(engineer)
    private = world.base / "private"
    private.mkdir()
    git(private, "init", "--quiet", "--initial-branch=fix/hello")
    commit(private, "diary.txt", "dear diary\n", "Write")
    os.rename(Path(folder, ".git"), Path(folder, "old-git"))
    Path(folder, ".git").symlink_to(private / ".git")
    assert "git fetch" in engineer.call(tools.DELIVER, path=folder, **WORDS)["error"]
    assert not on_github(world, OWN, "fix/hello")


def test_a_pull_request_github_refuses_leaves_the_branch_and_says_so(world, agent):
    engineer = agent()
    folder, head = ready(engineer)
    (world.programs / "broken").touch()
    assert "the branch is on GitHub as you have it" in engineer.call(tools.DELIVER, path=folder, **WORDS)["error"]
    assert on_github(world, OWN, "fix/hello") == head


def test_an_empty_repository_gets_its_first_branch(world, agent):
    bare = world.remote / "person/new.git"
    bare.mkdir()
    git(bare, "init", "--quiet", "--bare", "--initial-branch=main")
    engineer = agent()
    folder = engineer.call(tools.OPEN, repository="person/new")["path"]
    head = commit(folder)
    told = engineer.call(tools.DELIVER, path=folder)
    assert "first branch" in told["result"] and on_github(world, "person/new", "main") == head
    commit(folder, "more.txt")
    assert "everybody builds on" in engineer.call(tools.DELIVER, path=folder, **WORDS)["error"]


# Who may deliver


@pytest.mark.parametrize("door", ("bot_author", "bot_room", "cron", "kanban", "kanban_wake", "webhook"))
def test_a_job_and_a_teammate_deliver_to_the_persons_own_within_the_days_number(world, agent, turn, door):
    turn.door = door
    engineer = agent(deliveries_per_day=1)
    folder, _ = ready(engineer)
    assert engineer.call(tools.DELIVER, path=folder, **WORDS)["result"] == "opened"
    commit(folder, "more.txt")
    assert "1 of today's 1 deliveries" in engineer.call(tools.DELIVER, path=folder)["error"]
    assert not engineer.cards


def test_a_call_counts_once_and_two_runs_that_name_theirs_alike_count_twice(world, agent, turn):
    turn.door = "kanban"
    engineer = agent(deliveries_per_day=2)
    folder, _ = ready(engineer)

    def deliver(session, name):
        commit(folder, name)
        turn.session, turn.number = session, 0
        return engineer.call(tools.DELIVER, path=folder, **WORDS)

    assert deliver("one", "a.txt")["result"] == "opened"
    assert deliver("one", "b.txt")["result"] == "updated"
    assert deliver("two", "c.txt")["result"] == "updated"
    assert "2 of today's 2 deliveries" in deliver("three", "d.txt")["error"]


def test_the_runtime_names_the_call_and_its_session():
    context = pytest.importorskip("tools.approval_context", reason="needs the Hermes runtime")
    tokens = context.set_current_observability_context(tool_call_id="a-call", session_id="a-session")
    try:
        assert (tools._call_id(), tools._session_id()) == ("a-call", "a-session")
    finally:
        context.reset_current_observability_context(tokens)


def test_past_the_days_number_the_person_is_asked(world, agent):
    engineer = agent(deliveries_per_day=1)
    folder, _ = ready(engineer)
    engineer.call(tools.DELIVER, path=folder, **WORDS)
    second = commit(folder, "more.txt", message="Say more")
    assert engineer.call(tools.DELIVER, path=folder)["result"] == "updated"
    [card] = engineer.cards
    assert "- Say more" in card["message"] and on_github(world, OWN, "fix/hello") == second


@pytest.mark.parametrize("door", ("a2a", "api_server"))
def test_no_other_door_delivers(world, agent, turn, door):
    engineer = agent()
    folder, _ = ready(engineer)
    turn.door = door
    assert f"a {door} started this turn" in engineer.call(tools.DELIVER, path=folder, **WORDS)["error"]
    assert not on_github(world, OWN, "fix/hello")


def test_what_runs_in_ci_goes_out_only_in_the_persons_turn(world, agent, turn):
    engineer = agent()
    folder, head = ready(engineer, name=".github/workflows/ci.yml")
    for turn.door, turn.alone, turn.wake in (("cron", False, None), ("kanban", True, None), (None, True, None),
                                             (None, False, TICK)):
        assert "a workflow of this repository's CI" in engineer.call(tools.DELIVER, path=folder, **WORDS)["error"]
    turn.alone, turn.wake = False, None
    engineer.call(tools.DELIVER, path=folder, **WORDS)
    assert on_github(world, OWN, "fix/hello") == head


def test_a_branch_that_was_there_before_is_gone_on_with_in_the_persons_turn_or_its_pull_request(world, agent, turn):
    seed, engineer = world.base / "seed" / OWN, agent()
    git(seed, "push", "--quiet", str(world.remote / f"{OWN}.git"), "main:pages")
    folder = engineer.call(tools.OPEN, repository=OWN, branch="pages")["path"]
    first = commit(folder)
    turn.door = "cron"
    assert "something may be live there" in engineer.call(tools.DELIVER, path=folder, **WORDS)["error"]
    turn.door = None
    engineer.call(tools.DELIVER, path=folder, **WORDS)
    assert on_github(world, OWN, "pages") == first
    second, turn.door = commit(folder, "more.txt"), "cron"
    engineer.call(tools.DELIVER, path=folder)
    assert on_github(world, OWN, "pages") == second


def posted(world):
    return [path for path, _ in asked(world, "POST")]


@pytest.mark.parametrize("door, alone, wake", (("cron", False, None), ("kanban", False, None), (None, True, None),
                                              (None, False, TICK)))
@pytest.mark.parametrize("words, name", (
    ({"title": "Say hello", "body": "Ask @somebody."}, "@somebody"),
    ({"title": "Say hello to @org/team", "body": "It said nothing before."}, "@org/team"),
), ids=("in the body", "a team in the title"))
def test_nobody_is_mentioned_where_nobody_reads_the_words_first(world, agent, turn, door, alone, wake, words, name):
    turn.door, turn.alone, turn.wake = door, alone, wake
    engineer = agent(deliveries_per_day=1)
    folder, head = ready(engineer)
    error = engineer.call(tools.DELIVER, path=folder, **words)["error"]
    assert f"GitHub would notify {name} in the person's name" in error
    assert not on_github(world, OWN, "fix/hello") and set(posted(world)) == {"markdown"}
    quoted = {key: text.replace(name, f"`{name}`") for key, text in words.items()}
    assert engineer.call(tools.DELIVER, path=folder, **quoted)["result"] == "opened"
    assert on_github(world, OWN, "fix/hello") == head


def test_the_persons_own_names_may_be_mentioned(world, agent, turn):
    turn.door = "cron"
    engineer = agent()
    folder, _ = ready(engineer)
    told = engineer.call(tools.DELIVER, path=folder, title="For @person", body="As @Person asked.")
    assert told["result"] == "opened"


@pytest.mark.parametrize("wake", (None, tools.wakes.VOICE), ids=("typed", "spoken"))
def test_in_the_persons_turn_a_mention_goes_out_unasked(world, agent, turn, wake):
    turn.wake = wake
    engineer = agent()
    folder, _ = ready(engineer)
    assert engineer.call(tools.DELIVER, path=folder, title="Say hello", body="Ask @somebody.")["result"] == "opened"
    assert "markdown" not in posted(world)


def test_a_turn_that_cannot_be_read_mentions_nobody(world, agent, monkeypatch):
    def unreadable():
        raise ImportError("renamed")

    engineer = agent()
    folder, _ = ready(engineer)
    monkeypatch.setattr(tools.wakes, "started_by_hermes", unreadable)
    error = engineer.call(tools.DELIVER, path=folder, title="Say hello", body="Ask @somebody.")["error"]
    assert "GitHub would notify @somebody" in error and not on_github(world, OWN, "fix/hello")


def test_an_open_pull_request_gets_neither_commits_nor_a_body_that_mentions_somebody(world, agent, turn):
    engineer = agent()
    folder, head = ready(engineer)
    engineer.call(tools.DELIVER, path=folder, **WORDS)
    commit(folder, "more.txt")
    turn.door = "cron"
    assert "@somebody" in engineer.call(tools.DELIVER, path=folder, body="Ask @somebody.")["error"]
    assert on_github(world, OWN, "fix/hello") == head and not asked(world, "PATCH")


def test_the_renderer_gets_title_and_body_apart_in_the_repositorys_context(world, agent, turn):
    """In one request a title of three back quotes would make code of the whole text, and hide its names."""
    turn.door = "cron"
    engineer = agent()
    folder, _ = ready(engineer)
    assert "@somebody" in engineer.call(tools.DELIVER, path=folder, title="```", body="@somebody")["error"]
    assert [sent for path, sent in asked(world, "POST") if path == "markdown"] == [
        {"text": f"@github\n\n{part}", "mode": "gfm", "context": OWN} for part in ("```", "@somebody")]


def test_a_card_of_one_chat_is_no_yes_to_another_chats_call_of_the_same_id(world, agent, turn):
    engineer = agent(deliveries_per_day=1)
    folder, head = ready(engineer)
    engineer.call(tools.DELIVER, path=folder, **WORDS)
    commit(folder, "more.txt")
    assert engineer.ask(tools.DELIVER, {"path": folder}, turn.number + 1)["action"] == "approve"
    turn.session, turn.door = "another chat", "cron"
    assert "1 of today's 1 deliveries" in engineer.call(tools.DELIVER, path=folder)["error"]
    assert on_github(world, OWN, "fix/hello") == head


def test_a_card_that_was_answered_counts_whatever_another_chat_asks_under_the_same_id(world, agent, turn):
    engineer = agent()
    folder, _ = ready(engineer, OTHER)

    def another_chat_asks():
        turn.session = "another chat"
        shown = engineer.ask(tools.DELIVER, {"path": folder, "title": "Say more", "body": "It is short."}, turn.number)
        assert shown["action"] == "approve"
        turn.session = "chat"

    told = engineer.call(tools.DELIVER, path=folder, **WORDS, before=another_chat_asks)
    assert told["result"] == "opened"


def test_words_whose_mentions_cannot_be_read_send_nothing(world, agent, turn):
    turn.door = "cron"
    engineer = agent()
    folder, _ = ready(engineer)
    (world.programs / "unreadable").touch()
    assert "whom it would notify" in engineer.call(tools.DELIVER, path=folder, **WORDS)["error"]
    assert not on_github(world, OWN, "fix/hello")


def test_new_commits_without_new_words_ask_github_to_render_nothing(world, agent, turn):
    turn.door = "cron"
    engineer = agent()
    folder, _ = ready(engineer)
    engineer.call(tools.DELIVER, path=folder, **WORDS)
    before = posted(world)
    commit(folder, "more.txt")
    assert engineer.call(tools.DELIVER, path=folder)["result"] == "updated"
    assert "markdown" in before and posted(world) == before


def test_anothers_repository_is_behind_a_card_that_shows_the_words(world, agent, turn):
    engineer = agent()
    folder, _ = ready(engineer, OTHER)
    for turn.door, turn.alone in (("cron", False), ("kanban", True)):
        assert "approval card" in engineer.call(tools.DELIVER, path=folder, **WORDS)["blocked"]
    turn.door, turn.alone = None, False
    assert engineer.call(tools.DELIVER, path=folder, **WORDS)["result"] == "opened"
    [card] = engineer.cards
    for shown in (OTHER, "fix/hello → main", WORDS["title"], WORDS["body"], "- Say hello"):
        assert shown in card["message"]


def test_a_yes_covers_only_what_the_card_showed(world, agent):
    engineer = agent()
    folder, _ = ready(engineer, OTHER)
    told = engineer.call(tools.DELIVER, path=folder, **WORDS, before=lambda: commit(folder, "more.txt"))
    assert "changed after the card was shown" in told["error"]
    engineer.doors.ask = lambda **call: None  # as where the hook was lost
    assert "none was shown" in engineer.call(tools.DELIVER, path=folder, **WORDS)["error"]
    assert not on_github(world, OTHER, "fix/hello")


def test_without_a_number_every_delivery_is_asked_about(world, agent):
    engineer = agent(deliveries_per_day=0)
    folder, _ = ready(engineer)
    engineer.call(tools.DELIVER, path=folder, **WORDS)
    assert len(engineer.cards) == 1


@pytest.mark.parametrize("name", (tools.DELIVER, tools.OUTSIDE))
def test_a_child_sends_and_runs_nothing(world, agent, turn, name):
    turn.child = True
    assert "a child" in agent().call(name, path=str(world.copies))["blocked"]


# The review


REVIEW = "The lock is taken twice; it is taken once now."


def all_asked(world):
    return (world.programs / "asked.jsonl").read_text()


@pytest.mark.parametrize("touches", (None, [], "", ["speed"], ["none", 1]),
                         ids=("missing", "empty", "an empty word", "unknown", "no string"))
def test_a_delivery_says_what_its_change_touches(world, agent, touches):
    engineer = agent()
    folder, _ = ready(engineer)
    before = all_asked(world)
    error = engineer.call(tools.DELIVER, path=folder, **WORDS, touches=touches)["error"]
    assert "touches: access, money, stored data, concurrency, unknown cause, or none." in error
    assert all_asked(world) == before and not on_github(world, OWN, "fix/hello")


@pytest.mark.parametrize("door", (None, "kanban"), ids=("the person's turn", "a card's turn"))
@pytest.mark.parametrize("touches, named", (
    (["access"], "access"),
    ("money", "money"),
    (["stored data"], "stored data"),
    (["concurrency"], "concurrency"),
    (["unknown cause"], "unknown cause"),
    (["none", "concurrency", "stored data"], "stored data, concurrency"),
), ids=("access", "money as one string", "stored data", "concurrency", "unknown cause", "beside none"))
def test_a_risk_goes_out_only_with_its_review_which_is_sent_nowhere(world, agent, turn, door, touches, named):
    turn.door = door
    engineer = agent()
    folder, head = ready(engineer)
    before = all_asked(world)
    for blank in ({}, {"review": "  "}):
        error = engineer.call(tools.DELIVER, path=folder, **WORDS, touches=touches, **blank)["error"]
        assert f"no review is named, and this change needs one ({named})." in error and "the role `review`" in error
    assert all_asked(world) == before and not on_github(world, OWN, "fix/hello")
    told = engineer.call(tools.DELIVER, path=folder, **WORDS, touches=touches, review=REVIEW)
    assert told["result"] == "opened" and on_github(world, OWN, "fix/hello") == head
    assert REVIEW not in all_asked(world)


def test_no_card_is_shown_for_a_risk_without_its_review(world, agent):
    engineer = agent()
    folder, _ = ready(engineer, OTHER)
    told = engineer.call(tools.DELIVER, path=folder, **WORDS, touches=["money"])
    assert "no review is named" in told["blocked"] and not engineer.cards
    assert engineer.call(tools.DELIVER, path=folder, **WORDS, touches=["money"], review=REVIEW)["result"] == "opened"
    [card] = engineer.cards
    assert REVIEW not in card["message"]


# Outside


@pytest.mark.outside_a_sandbox("nice, which the runtime starts a command with, prints an error there")
def test_a_command_outside_runs_as_the_card_showed_it(world, agent):
    engineer = agent()
    told = engineer.call(tools.OUTSIDE, command="pwd; echo it ran >&2; exit 3", folder=str(world.base),
                         purpose="To see")
    assert told["exit_code"] == 3 and told["output"].splitlines() == [str(world.base), "it ran"]
    [card] = engineer.cards
    for shown in ("This Mac", "To see", str(world.base), "pwd; echo it ran >&2; exit 3"):
        assert shown in card["message"]


def test_no_part_of_a_command_is_pushed_out_of_the_cards_sight(world, agent):
    engineer = agent()
    engineer.call(tools.OUTSIDE, command="true" + " " * 200 + "; true" + "\n" * 60 + "true", folder=str(world.base),
                  purpose="To see")
    assert "true ⟨200 spaces⟩ ; true\ntrue" in engineer.cards[0]["message"]


def test_no_command_outside_without_the_persons_yes(world, agent, turn):
    engineer = agent()
    call = {"command": "touch ran", "folder": str(world.base), "purpose": "To see"}
    for turn.door, turn.alone in (("cron", False), ("kanban", True)):
        assert "approval card" in engineer.call(tools.OUTSIDE, **call)["blocked"]
    turn.door, turn.alone = None, False
    too_long = {**call, "command": "touch ran; true " + "x" * 600}
    assert "cannot show all of this" in engineer.call(tools.OUTSIDE, **too_long)["blocked"]
    assert "a folder that is there" in engineer.call(tools.OUTSIDE, **{**call, "folder": "/nowhere"})["blocked"]
    engineer.doors.ask = lambda **call: None
    assert "none was shown" in engineer.call(tools.OUTSIDE, **call)["error"]
    assert not (world.base / "ran").exists()
