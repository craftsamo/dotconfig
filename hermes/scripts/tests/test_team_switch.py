"""team-switch.py: the switch to the agent team's homes and its rollback, over a temporary HOME.

Each test builds a HOME with a public and an overlay checkout (real Git, each with a bare origin whose main then
gets the switch commit), old homes and a root. The migration, the ownership table and the plugin check are the
real scripts; the installer, the two syncs, the suppression script and ``hermes`` are stubs that follow their
contracts and record their calls. Agent names are neutral, as in ``test_team_state.py``.
"""

from __future__ import annotations

import hashlib
import importlib.util
import json
import os
import re
import shutil
import sqlite3
import stat
import subprocess
import sys
import textwrap
from contextlib import closing, contextmanager
from pathlib import Path

import pytest

SCRIPTS = Path(__file__).resolve().parents[1]
HERMES = SCRIPTS.parent


def load(name: str, filename: str):
    if name not in sys.modules:
        spec = importlib.util.spec_from_file_location(name, SCRIPTS / filename)
        assert spec and spec.loader
        module = importlib.util.module_from_spec(spec)
        sys.modules[name] = module
        spec.loader.exec_module(module)
    return sys.modules[name]


helpers = load("hermes_test_team_state_helpers", "tests/test_team_state.py")
state, yaml = helpers.state, helpers.yaml
put, write_data = helpers.put, helpers.write_data
switch = load("hermes_team_switch", "team-switch.py")

SWITCH_STEPS = [name for name, _step in switch.SWITCH_STEPS]
ROLLBACK_STEPS = [name for name, _step in switch.ROLLBACK_STEPS]

REAL_SCRIPTS = (
    "team-switch.py", "source_tree.py", "team-state-migrate.py", "team_state.py", "team_state_apply.py",
    "team_ownership.py", "team-profile-meta.py", "team_plugins.py", "external-plugins.py",
)
PUBLIC_AGENTS = ("lead", "writer", "engineer", "default")
ALL_HOMES = ["engineer", "lead", "teller", "writer"]
OLD_NAMES = ("lead", "writer")
ENTRIES = {("lead", "alpha entry"): "lead", ("lead", "beta entry"): "writer", ("lead", "# alpha"): "writer"}
EXCLUDED = ("local", "installs", "backups", "cache", "tools", "node", "chrome-agent", "chrome-debug", "bootstrap-cache", "logs")
RESTORED_FILES = (
    "state.db", "shared-state.db", "kanban.db", "kanban.db-wal", "sessions/one.json", "channel_directory.json",
    "bot_relay/peer.json", "gateway/routes.json", "processes.json",
)
SIGN_INS = ("auth.json", "shared/token", "webapp/registration.json", "gateway-connections.json", "plugin-data/kit/state.json")

STUB_NOTES = """
def note(home, name):
    \"\"\"Say whether the root is held, and write wherever a variable of the person's shell would have sent us.\"\"\"
    from gateway.runtime_ownership import OwnershipConflict, exclusive_maintenance
    try:
        with exclusive_maintenance([home / ".hermes"]):
            state = "free"
    except OwnershipConflict:
        state = "held"
    with open(home / "lock.log", "a") as log:
        log.write(f"{name} {state}\\n")
    for variable, value in os.environ.items():
        if value.startswith(str(home.parent / "sentinel")):
            Path(value).mkdir(parents=True, exist_ok=True)
            (Path(value) / f"{name}-{variable}").write_text("written")
"""

INSTALL_STUB = """\
import json, os, signal, sys
from pathlib import Path
""" + STUB_NOTES + """
public = Path(__file__).resolve().parent
home = Path(os.environ["HOME"])
root = home / ".hermes"
note(home, "install")
tree = (public / "hermes" / "installed-tree").read_text().strip()
checkouts = [public]
if os.environ.get("PRIVATE_DOTCONFIG"):
    checkouts.append(Path(os.environ["PRIVATE_DOTCONFIG"]))
with open(home / "calls.log", "a") as log:
    log.write(f"install {tree}\\n")
if (home / "fail-install").exists():
    print("  ok: a link that is fine")
    print("WARN: something is in the way")
    sys.exit(1)


def link(target, dest):
    if dest.is_symlink():
        dest.unlink()
    dest.symlink_to(target)


def write_new(path, text):
    if not path.exists():
        path.write_text(text)


other = "profiles" if tree == "agents" else "agents"
for made in (root / "profiles").iterdir():
    for entry in [*made.iterdir(), *(made / "skills").glob("*")]:
        if entry.is_symlink() and any(os.readlink(entry).startswith(f"{c}/hermes/{other}/") for c in checkouts):
            print(f"ERROR: {made.name} is wired from the other tree")
            sys.exit(1)
(root / "plugins").mkdir(exist_ok=True)
for checkout in checkouts:
    for source in sorted((checkout / "hermes" / tree).glob("*")):
        if not source.is_dir():
            continue
        made = root / "profiles" / source.name
        (made / "skills").mkdir(parents=True, exist_ok=True)
        write_new(made / "config.yaml", f"# {tree} {source.name}\\n")
        write_new(made / "SOUL.md", f"{source.name}\\n")
        victim = home / "kill-install"
        if victim.exists() and victim.read_text() == source.name:
            victim.unlink()
            os.kill(os.getpid(), signal.SIGKILL)
        link(root / "plugins", made / "plugins")
        for skill in sorted((source / "skills").glob("*")):
            link(skill, made / "skills" / skill.name)
        if tree == "agents":
            write_new(made / "profile.yaml", f"description: {source.name}\\n")
            link(public / "hermes" / ".no-bundled-skills", made / ".no-bundled-skills")
        else:
            link(source / ".no-bundled-skills", made / ".no-bundled-skills")
(root / "skills").mkdir(exist_ok=True)
adapter = root / "skills" / "pipeline"
if tree == "profiles":
    link(public / "hermes" / "skills" / "pipeline", adapter)
elif adapter.is_symlink():
    adapter.unlink()
routes = root / "webhook_subscriptions.json"
data = json.loads(routes.read_text()) if routes.exists() else {}
data["tree"] = tree
routes.write_text(json.dumps(data, sort_keys=True))
"""

RECORDING_STUB = """\
import os, sys
from pathlib import Path
""" + STUB_NOTES + """
home = Path(os.environ["HOME"])
name = Path(__file__).stem
note(home, name)
with open(home / "calls.log", "a") as log:
    log.write(" ".join([name, *sys.argv[1:]]) + "\\n")
sys.exit(1 if (home / f"fail-{name}").exists() else 0)
"""

HERMES_STUB = """\
import json, os, sqlite3, sys
from pathlib import Path

args = sys.argv[1:]
assert args[:2] == ["sessions", "export"] and args[3:] == ["--format", "md", "--redact", "--min-messages", "1"], args
out, home = Path(args[2]), Path(os.environ["HERMES_HOME"])
out.mkdir(parents=True, exist_ok=True)
with open(Path(os.environ["HOME"]) / "calls.log", "a") as log:
    log.write(f"hermes {home}\\n")
db = sqlite3.connect(home / "state.db")
for session, title in db.execute("SELECT id, title FROM sessions WHERE ended_at IS NOT NULL AND message_count >= 1"):
    if title == "break":
        sys.exit(1)
    shown = json.dumps(title.replace("sk-secret", "[redacted]"))
    (out / f"{session}-x.md").write_text(f'---\\nsession_id: "{session}"\\ntitle: {shown}\\n---\\n')
"""

HOLDER = """\
import sys
from pathlib import Path
from gateway.runtime_ownership import exclusive_maintenance

with exclusive_maintenance([Path(sys.argv[1])]):
    print("held", flush=True)
    sys.stdin.read()
"""

PS_STUB = """\
#!/bin/sh
cat <<'EOF'
  11 ttys001  /x/python3 -I -c import os\\012from hermes_cli.main import main chat
  12 ??       /Applications/Hermes.app/Contents/MacOS/Hermes
  13 ttys002  /x/node --expose-gc /y/ui-tui/dist/entry.js
  14 ttys003  /x/bin/hermes -p writer
  15 ??       /x/python3 -I -c from hermes_cli.main import main gateway run --accept-hooks
  16 ttys004  /x/python3 -I -c from hermes_cli.main import main gateway run
  17 ttys005  vim /x/.config/hermes
  18 ??       /x/python3 -I -c from hermes_cli.main import main cron list
EOF
"""

INJECT = """\
import contextlib, importlib.util, sys

script, command, step, when = sys.argv[1:]
spec = importlib.util.spec_from_file_location("team_switch_under_test", script)
module = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = module
spec.loader.exec_module(module)


def broken(original):
    def run(ctx):
        if when == "after":
            original(ctx)
        raise module.SwitchError("injected failure")
    return run


attribute = "SWITCH_STEPS" if command == "switch" else "ROLLBACK_STEPS"
setattr(module, attribute, tuple((name, broken(f) if name == step else f) for name, f in getattr(module, attribute)))

if when == "impatient":
    module.FETCH_TIMEOUT = 1
if when == "reclaimed":
    real, taken = module.root_reservation, []

    @contextlib.contextmanager
    def reclaimed(paths):
        taken.append(paths)
        if len(taken) > 1:
            raise module.SwitchError("pid 1 owns the root")
        with real(paths):
            yield

    module.root_reservation = reclaimed
sys.exit(module.main([command]))
"""


def executable(path: Path, text: str) -> Path:
    put(path.parent, path.name, text).chmod(0o755)
    return path


def make_db(path: Path, sessions: list[tuple]) -> None:
    """``(id, title, started_at, ended_at, message_count)`` rows in a database in WAL mode, as Hermes keeps it."""
    with closing(sqlite3.connect(path)) as db:
        db.execute("PRAGMA journal_mode=WAL")
        db.execute("CREATE TABLE sessions (id TEXT PRIMARY KEY, title TEXT, started_at REAL, ended_at REAL, message_count INTEGER)")
        db.executemany("INSERT INTO sessions VALUES (?, ?, ?, ?, ?)", sessions)
        db.commit()


def tree_of(root: Path) -> dict:
    """Every path under ``root`` with its kind, mode and content (a link: its target)."""
    found = {}
    for path in sorted(root.rglob("*")):
        info = path.lstat()
        mode = stat.S_IMODE(info.st_mode)
        if stat.S_ISLNK(info.st_mode):
            found[str(path.relative_to(root))] = ("link", os.readlink(path))
        elif stat.S_ISDIR(info.st_mode):
            found[str(path.relative_to(root))] = ("dir", mode)
        else:
            found[str(path.relative_to(root))] = ("file", mode, hashlib.sha256(path.read_bytes()).hexdigest())
    return found


class World:
    def __init__(self, base: Path):
        self.base = base
        self.home = base / "home"
        self.public = self.home / "ghq" / "github.com" / "craftsamo" / "dotconfig"
        self.overlay = self.public.parent / "private-dotconfig"
        self.root = self.home / ".hermes"
        self.profiles = self.root / "profiles"
        self.work = self.home / ".hermes-switch"
        self.hold_file = self.home / ".local" / "state" / "hermes" / "ai.hermes.multiplex.hold"
        kept = {key: value for key, value in os.environ.items() if not key.startswith(("HERMES_", "GIT_", "XDG_"))}
        self.env = {**kept, "HOME": str(self.home), "PATH": f"{base / 'bin'}{os.pathsep}{os.environ['PATH']}", "GIT_CONFIG_NOSYSTEM": "1"}
        self.inject = executable(base / "inject.py", INJECT)
        executable(base / "bin" / "hermes", f"#!{sys.executable}\n{HERMES_STUB}")

    def git(self, repo: Path, *args: str) -> str:
        command = ["git", "-C", str(repo), "-c", "user.name=t", "-c", "user.email=t@example.invalid", *args]
        return subprocess.run(command, env=self.env, check=True, capture_output=True, text=True).stdout.strip()

    def head(self, repo: Path) -> str:
        return self.git(repo, "rev-parse", "HEAD")

    def publish(self, name: str, message: str, files: dict[str, str]) -> None:
        """Commit ``files`` in the author's clone and push them to the origin's main."""
        author = self.base / "author" / name
        for rel, text in files.items():
            put(author, rel, text)
        self.git(author, "add", "-A")
        self.git(author, "commit", "-qm", message)
        self.git(author, "push", "-q", "origin", "main")

    def make_checkout(self, name: str, checkout: Path, prepare) -> None:
        author, origin = self.base / "author" / name, self.base / "origins" / f"{name}.git"
        author.mkdir(parents=True)
        origin.mkdir(parents=True)
        self.git(origin, "init", "-q", "--bare", "-b", "main")
        self.git(author, "init", "-q", "-b", "main")
        self.git(author, "remote", "add", "origin", str(origin))
        prepare(author)
        self.publish(name, "before the switch", {})
        checkout.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run(["git", "clone", "-q", str(origin), str(checkout)], env=self.env, check=True, capture_output=True)

    def script(self) -> Path:
        return self.public / "hermes" / "scripts" / "team-switch.py"

    def run(self, command: str) -> subprocess.CompletedProcess:
        return subprocess.run([sys.executable, str(self.script()), command], env=self.env, capture_output=True, text=True, check=False)

    def ok(self, command: str) -> str:
        proc = self.run(command)
        assert proc.returncode == 0, proc.stdout + proc.stderr
        return proc.stdout

    def injected(self, command: str, step: str, when: str) -> subprocess.CompletedProcess:
        argv = [sys.executable, str(self.inject), str(self.script()), command, step, when]
        return subprocess.run(argv, env=self.env, capture_output=True, text=True, check=False)

    def fail_at(self, command: str, step: str, when: str = "after") -> str:
        proc = self.injected(command, step, when)
        assert proc.returncode == 1 and f"failed at step {step}: injected failure" in proc.stderr, proc.stdout + proc.stderr
        return proc.stderr

    def hold(self) -> None:
        put(self.hold_file.parent, self.hold_file.name, "held\n")

    def review(self, owners: dict | None = None) -> None:
        """Run ``check`` and fill the review file in as the person would."""
        self.run("check")
        path = self.work / "state" / "review.yaml"
        data = yaml.safe_load(path.read_text(encoding="utf-8"))
        chosen = {**ENTRIES, **(owners or {})}
        for kind in ("memories", "skills"):
            for item in data[kind]:
                item["owner"] = chosen.get((item["from"], item["preview"]), item["owner"])
        path.write_text(state.review_text(data), encoding="utf-8")

    def calls(self) -> list[str]:
        log = self.home / "calls.log"
        return log.read_text().splitlines() if log.exists() else []

    def lock_notes(self) -> list[str]:
        """What each stub found of the root's reservation when it ran; the log starts over."""
        log = self.home / "lock.log"
        notes = log.read_text().splitlines()
        log.unlink()
        return notes

    def revisions(self) -> dict:
        return json.loads((self.work / "revisions.json").read_text())

    def names(self, directory: Path) -> list[str]:
        return sorted(path.name for path in directory.iterdir() if not path.name.startswith(".")) if directory.is_dir() else []

    def team_table(self, names) -> dict:
        return {"agents": {name: {"title": name.title(), "domain": f"{name} work"} for name in names}}


def public_files(world: World, author: Path) -> None:
    for name in REAL_SCRIPTS:
        (author / "hermes" / "scripts").mkdir(parents=True, exist_ok=True)
        shutil.copy2(SCRIPTS / name, author / "hermes" / "scripts" / name)
    for name in ("cron-sync.py", "webhook-sync.py", "claude-code-suppression.py"):
        put(author, f"hermes/scripts/{name}", RECORDING_STUB)
    put(author, "hermes/scripts/external-plugins.json", "{}\n")
    launcher = "hermes/launchd/bin/hermes-gateway-multiplex"
    put(author, launcher, (HERMES.parent / launcher).read_bytes())
    put(author, "hermes/installed-tree", "profiles\n")
    put(author, "hermes/.no-bundled-skills", "")
    put(author, "hermes/skills/pipeline/SKILL.md", "adapter")
    write_data(author / "hermes" / "agents" / "ownership.yaml", world.team_table(PUBLIC_AGENTS))
    write_data(author / "hermes" / "agents" / "state-map.yaml", helpers.PUBLIC_MAP)
    for name in PUBLIC_AGENTS[:-1]:
        put(author, f"hermes/agents/{name}/skills/team-{name}/SKILL.md", name)
    for name in OLD_NAMES:
        put(author, f"hermes/profiles/{name}/skills/old-{name}/SKILL.md", name)
        put(author, f"hermes/profiles/{name}/.no-bundled-skills", "")
    executable(author / "bin" / "hermes-python", f'#!/bin/sh\nexec "{sys.executable}" "$@"\n')
    executable(author / "install.sh", '#!/bin/sh\nexec "$(dirname "$0")/bin/hermes-python" "$(dirname "$0")/install_stub.py"\n')
    put(author, "install_stub.py", INSTALL_STUB)
    put(author, ".gitignore", "__pycache__/\n")


def overlay_files(world: World, author: Path) -> None:
    write_data(author / "hermes" / "agents" / "ownership.yaml", world.team_table(["teller"]))
    write_data(author / "hermes" / "agents" / "state-map.yaml", helpers.OVERLAY_MAP)
    put(author, "hermes/agents/teller/skills/team-teller/SKILL.md", "teller")


def make_root(world: World) -> None:
    root = world.root
    for rel in (*RESTORED_FILES, *SIGN_INS):
        put(root, rel, f"before: {rel}")
    put(root, "config.yaml", "root: config")
    put(root, "webhook_subscriptions.json", json.dumps({"hand": "made"}))
    for name in EXCLUDED:
        put(root, f"{name}/big.bin", "rebuildable")
    put(world.base, "outside/secret", "outside the root")
    (root / "outside-link").symlink_to(world.base / "outside")
    os.mkfifo(root / "control.fifo")
    (root / "auth.json").chmod(0o600)


def make_old_homes(world: World) -> None:
    """The old homes as the installer left them, with what Hermes and the person added since."""
    world.profiles.mkdir(parents=True)
    env = {**world.env, "PRIVATE_DOTCONFIG": str(world.overlay)}
    subprocess.run([str(world.public / "install.sh")], env=env, check=True, capture_output=True)
    lead, writer = world.profiles / "lead", world.profiles / "writer"
    put(lead, "memories/MEMORY.md", "alpha entry\n§\nbeta entry")
    put(lead, "memories/USER.md", "the person")
    put(lead, "records/a.json", "{}")
    put(lead, "plans/p.md", "plan of lead")
    put(lead, "skills/learned/alpha/SKILL.md", "# alpha")
    put(lead, "skills/learned/alpha/run.sh", "#!/bin/sh\n").chmod(0o755)
    put(lead, "auth.json", "old home sign-in").chmod(0o600)
    put(writer, "memories/MEMORY.md", "writer entry")
    put(writer, "plans/w.md", "plan of writer")
    make_db(lead / "state.db", [("a", "open talk", 2000.0, None, 2), ("b", "uses sk-secret", 1000.0, 1500.0, 3), ("c", "empty", 3000.0, None, 0)])
    make_db(writer / "state.db", [("d", "writer talk", 1000.0, 1100.0, 1)])
    (world.home / "calls.log").unlink()
    (world.home / "lock.log").unlink()


@pytest.fixture
def world(tmp_path: Path) -> World:
    made = World(tmp_path.resolve())
    made.make_checkout("public", made.public, lambda author: public_files(made, author))
    made.make_checkout("overlay", made.overlay, lambda author: overlay_files(made, author))
    (made.home / ".config").mkdir(parents=True)
    (made.home / ".config" / "hermes").symlink_to(made.public / "hermes")
    make_root(made)
    make_old_homes(made)
    made.publish("public", "the switch", {"hermes/installed-tree": "agents\n"})
    made.publish("overlay", "the switch", {"switched": "yes\n"})
    return made


@pytest.fixture
def ready(world: World) -> World:
    """The review filled in, the targets recorded and the gateway held down."""
    world.review()
    world.ok("check")
    world.hold()
    return world


def assert_switched(world: World) -> None:
    assert world.names(world.profiles) == ALL_HOMES
    assert world.names(world.work / "homes") == list(OLD_NAMES)
    for repo, origin in ((world.public, "public"), (world.overlay, "overlay")):
        assert world.head(repo) == world.head(world.base / "author" / origin)
    assert (world.profiles / "writer" / "skills" / "learned" / "alpha" / "run.sh").stat().st_mode & 0o777 == 0o755
    assert "beta entry" in (world.profiles / "writer" / "memories" / "MEMORY.md").read_text()
    assert (world.profiles / "teller" / "records" / "a.json").read_text() == "{}"
    assert (world.profiles / "engineer" / "memories" / "USER.md").read_text() == "the person"


def starting_point(world: World) -> dict:
    return {
        "homes": tree_of(world.profiles),
        "root": {rel: (world.root / rel).read_bytes() for rel in (*RESTORED_FILES, *SIGN_INS, "webhook_subscriptions.json", "config.yaml")},
        "commits": {"public": world.head(world.public), "overlay": world.head(world.overlay)},
    }


def assert_rolled_back(world: World, before: dict) -> None:
    assert tree_of(world.profiles) == before["homes"]
    for rel, content in before["root"].items():
        assert (world.root / rel).read_bytes() == content, rel
    assert {"public": world.head(world.public), "overlay": world.head(world.overlay)} == before["commits"]
    assert world.names(world.work / "homes") == []


def assert_untouched(world: World, before: dict) -> None:
    assert_rolled_back(world, before)
    assert not (world.work / "root").exists()


def use_after_switch(world: World) -> None:
    """What a running gateway changes after the switch."""
    for rel in ("state.db", "sessions/one.json", "processes.json"):
        put(world.root, rel, f"after: {rel}")
    put(world.root, "state.db-wal", "a journal of the new database")
    for rel in SIGN_INS:
        (world.root / rel).write_text(f"rotated: {rel}")


# --- the whole way there and back ------------------------------------------------------------------------


def test_the_step_names():
    assert SWITCH_STEPS == [
        "down", "preconditions", "revisions", "root-copy", "checkouts", "homes-out", "install", "homes-check",
        "suppression", "migrate", "skills", "sync-check",
    ]
    assert ROLLBACK_STEPS == ["down", "record", "homes-back", "root-files", "checkouts", "install", "sync-check", "verify"]


def test_a_switch_and_its_rollback(ready: World):
    """The old homes come back with the same files, modes and link targets, and the restored root files with the
    same bytes and modes. What may differ: file and directory times; the links the installer makes again (same
    target); ``webhook_subscriptions.json``, which the rollback's installer rewrites from what was restored; the
    sign-ins and registrations, which stay as they are now; and the runtime's caches and logs.
    """
    before = starting_point(ready)
    modes = {rel: stat.S_IMODE((ready.root / rel).stat().st_mode) for rel in RESTORED_FILES}
    output = ready.ok("switch")
    assert_switched(ready)
    assert output.splitlines()[-1] == f"next: {switch.START_COMMAND}" and "total:" in output
    assert ready.revisions() == {"commits": before["commits"], "homes": list(OLD_NAMES)}
    calls = ready.calls()
    assert calls[0] == "install agents"
    assert calls[1].startswith("claude-code-suppression --root ") and calls[1].endswith("--fix")
    assert calls[2:] == ["cron-sync --check", "webhook-sync --check"]
    assert ready.lock_notes() == ["install held", "claude-code-suppression held", "cron-sync held", "webhook-sync held"]
    assert stat.S_IMODE(ready.work.stat().st_mode) == 0o700
    journal = [json.loads(line) for line in (ready.work / "journal.jsonl").read_text().splitlines()]
    assert [entry["step"] for entry in journal] == SWITCH_STEPS

    use_after_switch(ready)
    output = ready.ok("rollback")
    assert ready.lock_notes() == ["install held", "cron-sync held", "webhook-sync held"]
    assert tree_of(ready.profiles) == before["homes"]
    for rel in (*RESTORED_FILES, "config.yaml"):
        assert (ready.root / rel).read_bytes() == before["root"][rel], rel
    assert {rel: stat.S_IMODE((ready.root / rel).stat().st_mode) for rel in RESTORED_FILES} == modes
    for rel in SIGN_INS:
        assert (ready.root / rel).read_text() == f"rotated: {rel}"
    assert json.loads((ready.root / "webhook_subscriptions.json").read_text()) == {"hand": "made", "tree": "profiles"}
    assert not (ready.root / "state.db-wal").exists()
    assert os.readlink(ready.root / "skills" / "pipeline") == str(ready.public / "hermes" / "skills" / "pipeline")
    assert {"public": ready.head(ready.public), "overlay": ready.head(ready.overlay)} == before["commits"]
    assert "kept as they are now" in output and "revert it" in output
    assert output.splitlines()[-1] == f"next: {switch.START_COMMAND}"
    displaced = list((ready.work / "returned").glob("*/root/state.db"))
    assert [path.read_text() for path in displaced] == ["after: state.db"]
    assert len(list((ready.work / "returned").glob("*/root/state.db-wal"))) == 1
    assert sorted(path.name for path in (ready.work / "returned").glob("*/homes/*")) == ALL_HOMES
    assert ready.names(ready.work / "homes") == []


def test_the_copy_of_the_root_leaves_out_what_is_big_or_special(ready: World):
    ready.ok("switch")
    copy = ready.work / "root"
    for name in (*EXCLUDED, "profiles", "control.fifo"):
        assert not os.path.lexists(copy / name), name
    assert os.readlink(copy / "outside-link") == str(ready.base / "outside")
    assert stat.S_IMODE((copy / "auth.json").stat().st_mode) == 0o600
    assert (copy / "state.db").read_text() == "before: state.db"
    assert (copy / "state.db").stat().st_mtime_ns // 1000 == (ready.root / "state.db").stat().st_mtime_ns // 1000
    assert (copy / "gateway" / "routes.json").is_file()


@pytest.mark.parametrize("step", SWITCH_STEPS)
def test_a_switch_that_failed_after_a_step_continues_on_a_rerun(ready: World, step: str):
    before = starting_point(ready)
    message = ready.fail_at("switch", step)
    if step != "down":
        assert "run `switch` again, or run `rollback`" in message and "homes now:" in message
    ready.ok("switch")
    assert_switched(ready)
    assert ready.revisions() == {"commits": before["commits"], "homes": list(OLD_NAMES)}


@pytest.mark.parametrize("step", SWITCH_STEPS)
def test_a_switch_that_failed_after_a_step_rolls_back(ready: World, step: str):
    before = starting_point(ready)
    ready.fail_at("switch", step)
    ready.ok("rollback")
    assert_rolled_back(ready, before)


@pytest.mark.parametrize("step", ROLLBACK_STEPS)
def test_a_rollback_that_failed_after_a_step_finishes_on_a_rerun(ready: World, step: str):
    before = starting_point(ready)
    ready.ok("switch")
    use_after_switch(ready)
    ready.fail_at("rollback", step)
    ready.ok("rollback")
    assert tree_of(ready.profiles) == before["homes"]
    assert (ready.root / "state.db").read_text() == "before: state.db"
    assert {"public": ready.head(ready.public), "overlay": ready.head(ready.overlay)} == before["commits"]


def test_a_second_rollback_does_not_put_the_old_copy_back_again(ready: World):
    ready.ok("switch")
    ready.ok("rollback")
    put(ready.root, "state.db", "used since the rollback")
    assert "not put back twice" in ready.ok("rollback")
    assert (ready.root / "state.db").read_text() == "used since the rollback"


def test_a_second_switch_after_a_rollback_records_the_way_back_again(ready: World):
    first = starting_point(ready)
    ready.ok("switch")
    ready.ok("rollback")
    put(ready.root, "state.db", "used between the two switches")
    for repo in (ready.public, ready.overlay):
        ready.git(repo, "switch", "-q", "main")
    ready.ok("switch")
    assert_switched(ready)
    assert ready.revisions() == {"commits": first["commits"], "homes": list(OLD_NAMES)}
    assert (ready.work / "root" / "state.db").read_text() == "used between the two switches"
    assert len(list((ready.work / "returned").glob("*/leftover/root/state.db"))) == 1
    ready.ok("rollback")
    assert (ready.root / "state.db").read_text() == "used between the two switches"
    assert tree_of(ready.profiles) == first["homes"]


def test_a_rollback_displaces_what_was_not_there_before(ready: World):
    (ready.root / "channel_directory.json").unlink()
    ready.ok("switch")
    new = ("channel_directory.json", "state.db-shm", "kanban.db-shm", "shared-state.db-wal")
    for rel in new:
        put(ready.root, rel, "made by the team")
    output = ready.ok("rollback")
    assert "displaced, as they were not there before: " in output
    for rel in new:
        assert not os.path.lexists(ready.root / rel), rel
        assert list((ready.work / "returned").glob(f"*/root/{rel}")), rel


def test_a_rollback_with_nothing_switched(world: World):
    world.hold()
    assert "nothing to roll back" in world.ok("rollback")
    assert world.names(world.profiles) == list(OLD_NAMES)


def test_a_failed_installer_is_shown_and_the_rerun_continues(ready: World):
    flag = put(ready.home, "fail-install", "")
    proc = ready.run("switch")
    assert proc.returncode == 1 and "failed at step install" in proc.stderr
    assert "WARN: something is in the way" in proc.stderr and "a link that is fine" not in proc.stderr
    flag.unlink()
    ready.ok("switch")
    assert_switched(ready)


# --- the homes of before the switch -----------------------------------------------------------------------


@pytest.mark.parametrize("agent", ["engineer", "lead"])
@pytest.mark.parametrize("way", ["switch", "rollback"])
def test_an_installer_killed_before_a_new_homes_first_link(ready: World, agent: str, way: str):
    before = starting_point(ready)
    put(ready.home, "kill-install", agent)
    proc = ready.run("switch")
    assert proc.returncode == 1 and "install.sh exited -9" in proc.stderr, proc.stdout + proc.stderr
    partial = ready.profiles / agent
    assert (partial / "config.yaml").is_file() and not any(path.is_symlink() for path in partial.rglob("*"))
    assert f"{agent}: {ready.profiles} (new)" in proc.stderr
    ready.ok(way)
    if way == "switch":
        assert_switched(ready)
        assert (partial / ".no-bundled-skills").is_symlink()
    else:
        assert_rolled_back(ready, before)
        assert list((ready.work / "returned").glob(f"*/homes/{agent}/config.yaml"))


def test_a_new_home_that_is_no_agent_is_set_aside_by_the_rerun(ready: World):
    ready.fail_at("switch", "homes-out")
    put(ready.profiles, "stray/config.yaml", "left behind")
    ready.ok("switch")
    assert_switched(ready)
    assert list((ready.work / "returned").glob("*/homes/stray/config.yaml"))
    assert not (ready.work / "homes" / "stray").exists()


def test_a_recorded_home_that_is_nowhere_is_named(ready: World):
    ready.fail_at("switch", "checkouts")
    shutil.rmtree(ready.profiles / "writer")
    proc = ready.run("switch")
    assert proc.returncode == 1 and "a home recorded before the switch is nowhere: writer" in proc.stdout
    proc = ready.run("rollback")
    assert proc.returncode == 1 and "failed at step verify: homes recorded before the switch are nowhere: writer" in proc.stderr


def test_a_home_added_after_a_rollback_is_an_old_one_to_the_next_switch(ready: World):
    ready.ok("switch")
    ready.ok("rollback")
    put(ready.profiles, "extra/config.yaml", "made in the old setup")
    for repo in (ready.public, ready.overlay):
        ready.git(repo, "switch", "-q", "main")
    ready.ok("switch")
    assert ready.revisions()["homes"] == ["extra", *OLD_NAMES]
    assert (ready.work / "homes" / "extra" / "config.yaml").is_file()


def test_a_sync_that_is_not_in_step_stops_the_switch(ready: World):
    put(ready.home, "fail-webhook-sync", "")
    proc = ready.run("switch")
    assert proc.returncode == 1 and "webhook-sync.py --check exited 1" in proc.stderr


# --- refusals --------------------------------------------------------------------------------------------


def refused(world: World, *fragments: str, command: str = "switch") -> str:
    before = starting_point(world)
    proc = world.run(command)
    output = proc.stdout + proc.stderr
    assert proc.returncode == 1, output
    for fragment in fragments:
        assert fragment in output, output
    assert tree_of(world.profiles) == before["homes"]
    assert {"public": world.head(world.public), "overlay": world.head(world.overlay)} == before["commits"]
    assert not (world.work / "root").exists()
    return output


def test_no_hold(ready: World):
    ready.hold_file.unlink()
    for command in ("switch", "rollback"):
        if command == "rollback":
            put(ready.work, "revisions.json", json.dumps({"commits": {}, "homes": []}))
        refused(ready, "there is no hold file", "Nothing was changed.", command=command)


@pytest.mark.parametrize("record", ['{{"pid": {pid}, "kind": "gateway"}}', "{pid}\n"])
def test_a_live_gateway_pid(ready: World, record: str):
    put(ready.root, "gateway.pid", record.format(pid=os.getpid()))
    refused(ready, f"gateway.pid names pid {os.getpid()}")


@pytest.mark.parametrize("database", ["profiles/lead/state.db", "state.db", "shared-state.db", "kanban.db", "kanban.db-wal"])
def test_an_open_database(ready: World, database: str):
    with open(ready.root / database, "rb"):
        refused(ready, f"pid {os.getpid()}", f"has {ready.root / database} open")


def test_an_lsof_that_does_not_work(ready: World):
    executable(ready.base / "bin" / "lsof", "#!/bin/sh\necho 'lsof: broken' >&2\nexit 1\n")
    refused(ready, "lsof does not work", "lsof: broken")
    assert "BLOCK lsof does not work" in ready.run("check").stdout


@pytest.mark.parametrize("script", ["public/install.sh", "overlay/install.sh", "public/hermes/scripts/team-state-migrate.py"])
def test_an_earlier_run_that_still_goes_on(ready: World, script: str):
    checkout, rel = script.split("/", 1)
    path = (ready.public if checkout == "public" else ready.overlay) / rel
    survivor = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(60)", str(path)])
    try:
        refused(ready, f"pid {survivor.pid} is still running {path}")
    finally:
        survivor.kill()
        survivor.wait()


def test_a_dirty_checkout(ready: World):
    put(ready.public, "stray", "")
    refused(ready, "the public checkout is not clean")


def test_a_detached_checkout(ready: World):
    ready.git(ready.overlay, "switch", "-q", "--detach")
    refused(ready, "the overlay checkout is not on main (detached)")


def test_a_checkout_that_cannot_fast_forward(ready: World):
    ready.git(ready.public, "commit", "-q", "--allow-empty", "-m", "local work")
    refused(ready, "the public checkout cannot fast-forward to its recorded target, which is stale: run `check`")
    assert "BLOCK the public checkout is not fast-forwardable to origin/main" in ready.run("check").stdout


def test_the_switch_not_merged(ready: World):
    ready.publish("public", "revert", {"hermes/installed-tree": "profiles\n"})
    output = ready.ok("check")
    assert "NOTE origin/main:hermes/installed-tree does not say agents" in output
    assert not (ready.work / "targets.json").exists()
    refused(ready, "the public checkout has no recorded target: run `check`")


def test_a_switch_without_recorded_targets(world: World):
    world.review()
    world.hold()
    assert not (world.work / "targets.json").exists()
    refused(world, "the public checkout has no recorded target", "the overlay checkout has no recorded target")


def test_a_recorded_target_that_does_not_hold_the_switch(ready: World):
    targets = {"public": ready.head(ready.public), "overlay": ready.head(ready.overlay)}
    put(ready.work, "targets.json", json.dumps(targets))
    refused(ready, "the recorded public target does not say agents")
    put(ready.work, "targets.json", json.dumps({**targets, "overlay": "0" * 40}))
    refused(ready, "the overlay checkout does not hold its recorded target")


def test_the_switch_needs_no_network_once_check_has_recorded_it(ready: World):
    recorded = json.loads((ready.work / "targets.json").read_text())
    assert recorded == {name: ready.head(ready.base / "author" / name) for name in ("public", "overlay")}
    (ready.base / "origins").rename(ready.base / "unreachable")
    proc = ready.run("check")
    assert proc.returncode == 1 and "BLOCK the public checkout could not be fetched (git fetch failed:" in proc.stdout
    assert json.loads((ready.work / "targets.json").read_text()) == recorded
    ready.ok("switch")
    assert_switched(ready)


def test_a_fetch_asks_for_nothing_and_gives_up(world: World):
    ssh = executable(world.base / "ssh", '#!/bin/sh\necho "$GIT_TERMINAL_PROMPT $*" >>"$HOME/ssh.log"\nexec sleep 5\n')
    world.env["GIT_SSH_COMMAND"] = str(ssh)
    world.git(world.public, "remote", "set-url", "origin", "ssh://example.invalid/dotconfig.git")
    proc = world.injected("check", "none", "impatient")
    assert "BLOCK the public checkout could not be fetched (git fetch did not finish within 1s)" in proc.stdout
    assert (world.home / "ssh.log").read_text().startswith("0 -o BatchMode=yes ")


def test_an_entry_without_an_owner(world: World):
    world.hold()
    output = refused(world, "BLOCK no owner: memories entry", "of lead")
    assert "alpha entry" not in output and "beta entry" not in output


def test_the_working_directory_behind_a_link(world: World):
    (world.base / "elsewhere").mkdir()
    world.work.symlink_to(world.base / "elsewhere")
    world.hold()
    for command in ("check", "switch", "export"):
        proc = world.run(command)
        assert proc.returncode == 1 and "is a link" in proc.stdout + proc.stderr
    assert list((world.base / "elsewhere").iterdir()) == []


def test_an_old_home_that_is_already_in_the_recovery_place(ready: World):
    put(ready.work, "homes/lead/kept", "from somewhere else")
    refused(ready, f"{ready.work / 'homes' / 'lead'} is already there, but no switch that moved it is under way")
    assert (ready.work / "homes" / "lead" / "kept").read_text() == "from somewhere else"


def test_a_link_among_the_homes(ready: World):
    (ready.profiles / "linked").symlink_to(ready.base / "outside")
    refused(ready, "linked is a link; a home is moved only as a directory")


def test_a_checkout_that_holds_the_switch_with_no_record(ready: World):
    for repo in (ready.public, ready.overlay):
        ready.git(repo, "pull", "-q", "--ff-only")
    proc = ready.run("switch")
    assert proc.returncode == 1 and "no commits from before it are recorded" in proc.stderr
    assert ready.names(ready.profiles) == list(OLD_NAMES) and not (ready.work / "revisions.json").exists()


def test_a_script_that_is_not_the_configured_checkouts(world: World):
    link = world.home / ".config" / "hermes"
    link.unlink()
    link.symlink_to(world.base / "author" / "public" / "hermes")
    proc = world.run("check")
    assert proc.returncode == 1 and "does not resolve into the checkout" in proc.stdout


def test_an_overlay_outside_home(world: World):
    world.env["HERMES_PRIVATE_ROOT"] = str(world.base / "author" / "overlay")
    proc = world.run("switch")
    assert proc.returncode == 1 and "lies outside HOME" in proc.stderr


# --- the root's reservation -------------------------------------------------------------------------------


@contextmanager
def holding(world: World):
    """Another process that owns the root, with the runtime's own reservation."""
    pytest.importorskip("gateway.runtime_ownership", reason="needs the Hermes runtime")
    command = [sys.executable, "-c", HOLDER, str(world.root)]
    holder = subprocess.Popen(command, env=world.env, stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
    try:
        assert holder.stdout.readline().strip() == "held"
        yield holder.pid
    finally:
        holder.stdin.close()
        holder.wait(timeout=30)


def test_a_root_owned_by_another_process_is_refused(ready: World):
    with holding(ready) as pid:
        refused(ready, f"pid {pid} owns {ready.root}", "close Hermes terminal UIs and the Desktop app")
    ready.ok("switch")
    with holding(ready) as pid:
        proc = ready.run("rollback")
        assert proc.returncode == 1 and f"pid {pid} owns" in proc.stderr
        assert_switched(ready)
    ready.ok("rollback")


@pytest.mark.parametrize("command", ["switch", "rollback"])
def test_a_root_taken_again_after_the_release_is_said(ready: World, command: str):
    if command == "rollback":
        ready.ok("switch")
    proc = ready.injected(command, "none", "reclaimed")
    assert proc.returncode == 1 and f"after {command} released the root: pid 1 owns the root" in proc.stderr
    assert "next:" not in proc.stdout


def test_the_gateway_lock_keeps_its_inode_and_no_gateway_file_is_copied(ready: World):
    for name, content in (("gateway.lock", "{}"), ("gateway.pid", "999999999"), ("gateway.sock", "")):
        put(ready.root, name, content)
    lock = ready.root / "gateway.lock"
    inode = lock.stat().st_ino
    ready.ok("switch")
    for name in ("gateway.lock", "gateway.pid", "gateway.sock"):
        assert not os.path.lexists(ready.work / "root" / name), name
    ready.ok("rollback")
    assert lock.stat().st_ino == inode
    assert not list((ready.work / "returned").rglob("gateway.lock"))


# --- check -----------------------------------------------------------------------------------------------


def test_check_notes_running_hermes_clients(world: World):
    world.review()
    executable(world.base / "bin" / "ps", PS_STUB)
    output = world.ok("check")
    noted = [line for line in output.splitlines() if "Hermes client" in line]
    assert [line.split("pid ")[1].split(";")[0] for line in noted] == ["11 (CLI)", "12 (Desktop app)", "13 (terminal UI)", "14 (CLI)"]


def test_check_passes_while_the_gateway_runs(world: World):
    world.review()
    put(world.root, "gateway.pid", str(os.getpid()))
    before = starting_point(world)
    output = world.ok("check")
    assert "BLOCK" not in output and "OK " in output
    assert all(line.startswith(("OK ", "BLOCK ", "NOTE ")) for line in output.splitlines())
    assert tree_of(world.profiles) == before["homes"] and world.head(world.public) == before["commits"]["public"]
    assert sorted(path.name for path in world.work.iterdir()) == ["state", "targets.json"]
    assert "OK the targets of the switch are recorded: public " in output and "NOTE the checks took " in output


def test_check_names_a_package_that_is_not_in_place(ready: World):
    put(ready.public, "hermes/scripts/external-plugins.json", json.dumps({"kit": {"repo": "o/kit", "commit": "a" * 40}}))
    put(ready.public, "hermes/agents/writer/config.example.yaml", json.dumps({"plugins": {"enabled": ["kit"]}}))
    proc = ready.run("check")
    assert proc.returncode == 1 and "BLOCK a third-party package is not in place (agent, package): writer kit" in proc.stdout


@pytest.mark.parametrize(
    ("rel", "fragment"),
    [
        ("writer/loose/notes.md", "belongs to no skill"),
        ("writer/SKILL.md", "belongs to no skill"),
        ("stranger/note/SKILL.md", "stranger is not an agent of the table"),
        ("default/note/SKILL.md", "default is not an agent of the table"),
        ("writer/alpha/SKILL.md", "mark that entry `drop`"),
    ],
)
def test_an_edited_skill_that_cannot_be_placed(ready: World, rel: str, fragment: str):
    put(ready.work / "skills", rel, "edited")
    refused(ready, fragment)


# --- what changed since the review, and what is still open -------------------------------------------------


def change_after_the_review(world: World) -> None:
    put(world.profiles / "lead", "skills/learned/alpha/run.sh", "#!/bin/sh\n# needle-words\n")
    put(world.profiles / "writer", "memories/MEMORY.md", "a newer entry of needle-words")


CHANGES = ("memories entry ", " of writer is new since", " of writer is gone since", "skills entry alpha of lead is changed since")


def test_a_change_since_the_check_stops_the_switch_once(ready: World):
    change_after_the_review(ready)
    output = refused(ready, *CHANGES, "look at it, then run `switch` again")
    assert "needle-words" not in output
    ready.ok("switch")
    assert (ready.profiles / "writer" / "skills" / "learned" / "alpha" / "run.sh").read_text() == "#!/bin/sh\n# needle-words\n"


def test_check_notes_a_change_since_the_review(ready: World):
    change_after_the_review(ready)
    output = ready.ok("check")
    noted = "\n".join(line for line in output.splitlines() if line.startswith("NOTE "))
    for fragment in CHANGES:
        assert fragment in noted, output
    assert "needle-words" not in output
    ready.ok("switch")


def test_an_owner_typed_without_quotes_is_read(ready: World):
    review = ready.work / "state" / "review.yaml"
    review.write_text(review.read_text().replace('owner: "writer"', "owner: writer"))
    ready.ok("switch")
    assert_switched(ready)


def test_check_notes_what_the_old_homes_still_have_open(world: World):
    put(world.profiles / "lead", "specialist-sessions/s1.json", json.dumps({"status": "running", "prompt": "private words"}))
    put(world.profiles / "lead", "web3-wallet/ledger.jsonl", json.dumps({"quote": "q1", "outcome": "unknown"}) + "\n")
    put(world.profiles / "lead", "unheard-of/notes", "private words")
    output = world.run("check").stdout
    assert "NOTE work in flight: 1 (lead specialist s1 (running))" in output
    assert "NOTE sends that ended unknown: 1 (lead quote q1)" in output
    assert "NOTE unmapped entries: " in output and "lead/unheard-of" in output and "private words" not in output


# --- the person's shell ------------------------------------------------------------------------------------


def test_variables_of_the_persons_shell_send_nothing_elsewhere(ready: World):
    """What the two installers, the workspace skeleton, the runtime's helpers and Git choose a destination by."""
    sentinel = ready.base / "sentinel"
    sentinel.mkdir()
    for name in (
        "HERMES_HOME", "HERMES_HOME_ROOT", "HERMES_DIR", "HERMES_PROFILE", "HERMES_ASSISTANT_HOME", "HERMES_LOCAL",
        "XDG_CONFIG_HOME", "WORKSPACES_ROOT", "WORKSPACES_LAYOUT", "DOTCONFIG", "PRIVATE_DOTCONFIG",
        "GIT_DIR", "GIT_WORK_TREE", "GIT_COMMON_DIR", "GIT_INDEX_FILE",
    ):
        ready.env[name] = str(sentinel / name.lower())
    ready.ok("check")
    ready.ok("switch")
    ready.ok("rollback")
    assert list(sentinel.rglob("*")) == []


# --- the runbook's commands ------------------------------------------------------------------------------


def runbook_blocks() -> list[str]:
    text = (HERMES / "agents" / "switch.md").read_text(encoding="utf-8")
    return [textwrap.dedent(block) for block in re.findall(r"^ *```sh\n(.*?)^ *```$", text, re.DOTALL | re.MULTILINE)]


def test_no_block_of_the_runbook_stops_and_starts_in_one_paste():
    blocks = runbook_blocks()
    stopping = [block for block in blocks if "gateway-launchctl.sh stop" in block]
    assert len(stopping) == 2 and not any("gateway-launchctl.sh start" in block for block in stopping)
    assert [block for block in blocks if "gateway-launchctl.sh start" in block]


@pytest.mark.parametrize("command", ["switch", "rollback"])
@pytest.mark.parametrize(("stop_status", "switch_status"), [(0, 1), (2, 0), (1, 0), (0, 0)])
def test_a_pasted_block_of_the_runbook_never_starts_the_gateway(tmp_path: Path, command: str, stop_status: int, switch_status: int):
    blocks = runbook_blocks()
    [definition] = [block for block in blocks if block.startswith("SWITCH=")]
    [pasted] = [block for block in blocks if "gateway-launchctl.sh stop" in block and f"$SWITCH {command}" in block]
    launcher = '#!/bin/sh\necho "$1" >>"$HOME/calls"\n[ "$1" != stop ] || exit ' + f"{stop_status}\n"
    executable(tmp_path / ".config" / "hermes" / "launchd" / "gateway-launchctl.sh", launcher)
    executable(tmp_path / "bin" / "hermes-python", f'#!/bin/sh\necho "$2" >>"$HOME/calls"\nexit {switch_status}\n')
    env = {"HOME": str(tmp_path), "PATH": f"{tmp_path / 'bin'}:/usr/bin:/bin"}
    subprocess.run(["/bin/zsh", "-f", "-c", definition + pasted], env=env, capture_output=True, check=False)
    assert (tmp_path / "calls").read_text().split() == (["stop", command] if stop_status == 0 else ["stop"])


# --- edited skills ---------------------------------------------------------------------------------------


def test_edited_skills_are_placed(ready: World):
    put(ready.work / "skills", "writer/notes/tidy/SKILL.md", "# tidy")
    put(ready.work / "skills", "writer/notes/tidy/run.sh", "#!/bin/sh\n").chmod(0o750)
    put(ready.work / "skills", "writer/notes/.DS_Store", "finder")
    put(ready.work / "skills", "writer/alpha/SKILL.md", "# alpha")
    ready.ok("switch")
    learned = ready.profiles / "writer" / "skills" / "learned"
    assert (learned / "notes" / "tidy" / "SKILL.md").read_text() == "# tidy"
    assert stat.S_IMODE((learned / "notes" / "tidy" / "run.sh").stat().st_mode) == 0o750
    assert not (learned / "notes" / ".DS_Store").exists()
    assert not list(learned.rglob("*.tmp"))


def test_a_different_file_in_the_place_of_an_edited_skill_stops(ready: World):
    put(ready.work / "skills", "writer/tidy/SKILL.md", "# tidy")
    put(ready.work / "skills", "writer/another/SKILL.md", "# another")
    ready.fail_at("switch", "migrate")
    learned = ready.profiles / "writer" / "skills" / "learned"
    put(learned, "tidy/SKILL.md", "something else")
    proc = ready.run("switch")
    assert proc.returncode == 1 and "already there and different" in proc.stderr
    assert (learned / "tidy" / "SKILL.md").read_text() == "something else" and not (learned / "another").exists()


# --- export and status -----------------------------------------------------------------------------------


def test_export_covers_open_and_ended_sessions_without_changing_the_home(world: World):
    database = world.profiles / "lead" / "state.db"
    content = database.read_bytes()
    output = world.ok("export")
    exported = world.work / "exports" / "lead"
    assert "OK lead: 2 sessions" in output and "OK writer: 1 sessions" in output
    assert sorted(path.name for path in exported.glob("*.md")) == ["a-x.md", "b-x.md", "index.md"]
    rows = (exported / "index.md").read_text().splitlines()[4:]
    assert [row.split("|")[2].strip() for row in rows] == ["open talk", "uses [redacted]"]
    assert rows[0] == "| 1970-01-01 00:33 | open talk | 2 | [open](a-x.md) |"
    assert database.read_bytes() == content
    with closing(sqlite3.connect(database)) as db:
        assert db.execute("SELECT ended_at FROM sessions WHERE id = 'a'").fetchone() == (None,)
    assert not (world.work / "exports" / ".work").exists()
    assert {line.split(" ", 1)[1] for line in world.calls()} == {str(world.work / "exports" / ".work")}


def test_export_finds_the_old_homes_after_the_switch_and_goes_on_after_a_failure(ready: World):
    ready.ok("switch")
    lead = ready.work / "homes" / "lead" / "state.db"
    with closing(sqlite3.connect(lead)) as db:
        db.execute("UPDATE sessions SET title = 'break' WHERE id = 'b'")
        db.commit()
    proc = ready.run("export")
    assert proc.returncode == 1 and "lead was not exported" in proc.stderr
    assert "OK writer: 1 sessions" in proc.stdout
    assert not (ready.work / "exports" / "lead").exists() and not (ready.work / "exports" / ".work").exists()
    assert ready.names(ready.work / "exports") == ["lead.new", "writer"]


def test_status_says_where_the_homes_are(ready: World):
    assert "held down" in ready.ok("status")
    ready.ok("switch")
    output = ready.ok("status")
    assert f"lead: {ready.profiles} (new)" in output and f"lead: {ready.work / 'homes'} (old)" in output
    assert "installed-tree of the checkout: agents" in output and "commits before the switch:" in output
