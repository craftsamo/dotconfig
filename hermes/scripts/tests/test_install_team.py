"""../install.sh: the Hermes homes of the agents.

Every case runs a copy of the real ``install.sh`` in a small fixture checkout (``git init``, everything
added) with a temporary ``HOME``, so nothing real is touched. ``bin/hermes-python`` is a stand-in that
logs its arguments (cron-sync, webhook-sync) and runs ``team-profile-meta.py`` for real on this
interpreter; the private overlay is a stand-in script that logs its run and makes the home of an
agent only it has. Names in the fixtures are neutral.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[3]
# Without the shims of the person's PATH: nothing here may be wrapped or handed secrets.
SAFE_PATH = "/usr/bin:/bin:/usr/sbin:/sbin"
TEAM_SCRIPTS = ("team-profile-meta.py", "team_ownership.py", "source_tree.py", "skill_files.py")

PYTHON_STUB = """#!/bin/sh
if [ "$1" = --print ]; then
  [ ! -e "$HOME/no-runtime" ]
  exit
fi
printf 'hermes-python %s %s\\n' "${1##*/}" "$(shift; echo "$*")" >>"$HOME/calls.log"
case "$1" in
  */team-profile-meta.py)
    printf 'overlay=%s\\n' "${HERMES_PRIVATE_ROOT:-}" >>"$HOME/meta-env.log"
    exec "$TEST_PYTHON" "$@"
    ;;
esac
"""

OVERLAY_STUB = """#!/bin/sh
printf 'overlay\\n' >>"$HOME/calls.log"
[ ! -e "$HOME/no-overlay-home" ] && mkdir -p "$HOME/.hermes/profiles/extra"
exit 0
"""


def write(path: Path, text: str = "x\n", executable: bool = False) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    if executable:
        path.chmod(0o755)
    return path


def table(*agents: str) -> str:
    return json.dumps({"agents": {name: {"title": name.title(), "domain": f"Work of {name}."} for name in agents}})


def make_checkout(root: Path) -> Path:
    repo = root / "dotconfig"
    for name in (
        "claude/CLAUDE.md", "claude/settings.json", "claude/keybindings.json", "claude/commands/a.md",
        "codex/AGENTS.md", "codex/prompts/a.md", "copilot/copilot-instructions.md", "copilot/mcp-config.json",
        "copilot/agents/a.md", "gemini/settings.json", "gemini/GEMINI.md", "gemini/commands/a.toml",
        "grok/config.toml", "grok/AGENTS.md", "git/gitconfig.example", "zsh/env.zsh", "zsh/config.zsh",
        "agents/skills/demo/SKILL.md", "opencode/cli.json", "opencode/agents/a.md", "opencode/skills/s/SKILL.md",
        "opencode/plugins/p.ts", "opencode/lib/agent-copies/opencode.jsonc",
        "hermes/config.example.yaml", "hermes/SOUL.example.md", "hermes/mcp.json", "hermes/.no-bundled-skills",
        "hermes/plugins/guards/demo/plugin.yaml",
        "hermes/agents/assistant/config.example.yaml", "hermes/agents/assistant/SOUL.example.md",
        "hermes/agents/assistant/skills/pipeline/SKILL.md", "hermes/agents/assistant/skills/writing/a/SKILL.md",
        "hermes/agents/assistant/webhook.d/ping/route.yaml",
        "hermes/agents/engineer/config.example.yaml", "hermes/agents/engineer/SOUL.example.md",
        "hermes/agents/engineer/skills/pipeline/SKILL.md", "hermes/agents/engineer/cron.d/tick/job.yaml",
        "hermes/agents/README.md",
    ):
        write(repo / name, f"{name}\n")
    write(repo / "hermes/plugins/_shared/workspace_init.py", "")
    # Seeded as ~/.gitconfig, which the next run's git reads.
    write(repo / "git/gitconfig.example", "# identity\n")
    write(repo / "hermes/agents/engineer/scripts/gate.sh", "#!/bin/sh\n", executable=True)
    write(repo / "hermes/agents/ownership.yaml", table("assistant", "engineer", "default"))
    (repo / "hermes/scripts").mkdir(parents=True, exist_ok=True)
    for name in TEAM_SCRIPTS:
        shutil.copy(REPO / "hermes/scripts" / name, repo / "hermes/scripts" / name)
    write(repo / "bin/hermes-python", PYTHON_STUB, executable=True)
    shutil.copy(REPO / "install.sh", repo / "install.sh")
    subprocess.run(["git", "init", "-q", str(repo)], check=True)
    subprocess.run(["git", "-C", str(repo), "add", "-A"], check=True)

    overlay = root / "private-dotconfig"
    write(overlay / "install.sh", OVERLAY_STUB, executable=True)
    write(overlay / "hermes/agents/ownership.yaml", table("extra"))
    return repo


class Machine:
    """A fixture checkout, its overlay stand-in and a temporary HOME."""

    def __init__(self, root: Path) -> None:
        self.repo = root / "dotconfig"
        self.overlay = root / "private-dotconfig"
        self.home = root / "home"
        self.home.mkdir()
        self.hermes = self.home / ".hermes"

    def install(self) -> subprocess.CompletedProcess[str]:
        env = {"HOME": str(self.home), "PATH": SAFE_PATH, "TEST_PYTHON": sys.executable,
               "PYTHONPATH": os.environ.get("PYTHONPATH", ""), "PYTHONDONTWRITEBYTECODE": "1"}
        return subprocess.run(["/bin/bash", str(self.repo / "install.sh")], env=env, capture_output=True, text=True)

    def listing(self, under: Path | None = None) -> dict[str, str]:
        """Every entry below ``under`` (HOME): its link target or content, with HOME spelled ``~``."""
        base = under or self.home
        found: dict[str, str] = {}
        for directory, dirs, files in os.walk(base):
            for name in dirs + files:
                path = Path(directory) / name
                key = str(path.relative_to(base))
                if path.is_symlink():
                    value = f"-> {os.readlink(path)}"
                elif path.is_dir():
                    value = "dir"
                else:
                    value = path.read_text(encoding="utf-8")
                if key not in ("calls.log", "meta-env.log"):
                    found[key] = value.replace(str(self.home), "~")
        return found

    def calls(self) -> list[str]:
        """Every recorded helper call in order, without its options."""
        log = self.home / "calls.log"
        return [line.split(" --")[0].rstrip() for line in log.read_text().splitlines()] if log.exists() else []

    def link(self, name: str) -> str:
        path = self.hermes / name
        assert path.is_symlink(), f"{path} is not a link"
        return os.readlink(path)


@pytest.fixture
def root(tmp_path: Path) -> Path:
    resolved = Path(os.path.realpath(tmp_path))
    make_checkout(resolved)
    return resolved


@pytest.fixture
def machine(root: Path) -> Machine:
    return Machine(root)


def ok(result: subprocess.CompletedProcess[str]) -> subprocess.CompletedProcess[str]:
    assert result.returncode == 0, result.stdout + result.stderr
    return result


def test_agents_builds_the_team_homes(machine: Machine):
    result = ok(machine.install())
    hermes = machine.repo / "hermes"
    for agent in ("assistant", "engineer"):
        home = f"profiles/{agent}"
        assert machine.link(f"{home}/.no-bundled-skills") == str(hermes / ".no-bundled-skills")
        assert machine.link(f"{home}/plugins") == str(machine.hermes / "plugins")
        assert machine.link(f"{home}/skills/pipeline") == str(hermes / f"agents/{agent}/skills/pipeline")
        for name in ("config.yaml", "SOUL.md", "profile.yaml"):
            path = machine.hermes / home / name
            assert path.is_file() and not path.is_symlink()
        assert (machine.hermes / home / "config.yaml").read_text() == f"hermes/agents/{agent}/config.example.yaml\n"
    assert machine.link("profiles/assistant/skills/writing") == str(hermes / "agents/assistant/skills/writing")
    assert machine.link("profiles/engineer/cron.d/tick") == str(hermes / "agents/engineer/cron.d/tick")
    assert machine.link("profiles/assistant/webhook.d/ping") == str(hermes / "agents/assistant/webhook.d/ping")
    gate = machine.hermes / "profiles/engineer/scripts/gate.sh"
    assert gate.is_file() and not gate.is_symlink()
    assert 'title: "Engineer"' in (machine.hermes / "profiles/engineer/profile.yaml").read_text()
    in_copies = machine.home / "Worktrees/engineer/opencode.jsonc"  # OpenCode's settings in Engineer's copies
    assert os.readlink(in_copies) == str(machine.repo / "opencode/lib/agent-copies/opencode.jsonc")
    assert 'title: "Extra"' in (machine.hermes / "profiles/extra/profile.yaml").read_text()
    assert 'title: "Default"' in (machine.hermes / "profile.yaml").read_text()
    assert not (machine.hermes / "skills").exists()
    assert (machine.home / "meta-env.log").read_text().splitlines() == [f"overlay={machine.overlay}"]
    assert "[profile.yaml]" in result.stdout


def test_a_changed_role_reaches_every_installed_home_the_roots_included(machine: Machine):
    ok(machine.install())
    root_profile = machine.hermes / "profile.yaml"
    root_profile.write_text(
        root_profile.read_text() + "    hidden: true\n_ui_meta_revisions:\n  hermes-bots: 1\n", encoding="utf-8")
    write(machine.repo / "hermes/agents/ownership.yaml", json.dumps({"agents": {
        name: {"title": f"New {name}", "domain": f"Changed work of {name}."}
        for name in ("assistant", "engineer", "default")
    }}))
    result = ok(machine.install())
    homes = {
        "default": machine.hermes,
        "assistant": machine.hermes / "profiles/assistant",
        "engineer": machine.hermes / "profiles/engineer",
    }
    for name, home in homes.items():
        assert f"updated {home / 'profile.yaml'}" in result.stdout
        text = (home / "profile.yaml").read_text()
        assert f"New {name}" in text and f"Changed work of {name}." in text
    assert "hidden: true" in root_profile.read_text() and "hermes-bots: 2" in root_profile.read_text()
    assert f"kept {machine.hermes / 'profiles/extra/profile.yaml'} (up to date)" in result.stdout


def test_agents_runs_the_overlay_then_profile_metadata_then_the_syncs(machine: Machine):
    ok(machine.install())
    calls = machine.calls()
    assert calls == [
        "overlay",
        "hermes-python team-profile-meta.py",
        "hermes-python cron-sync.py",
        "hermes-python webhook-sync.py",
    ]
    logged = (machine.home / "calls.log").read_text().splitlines()
    assert logged[1].endswith(f"--root {machine.hermes}")


def test_a_second_run_changes_nothing(machine: Machine):
    ok(machine.install())
    first = machine.listing()
    ok(machine.install())
    assert machine.listing() == first


def test_the_links_of_a_deleted_skills_directory_are_dropped(machine: Machine):
    ok(machine.install())
    skills = machine.hermes / "profiles/engineer/skills"
    write(skills / "learned/x/SKILL.md")
    write(skills / ".usage.json")
    assert (skills / "pipeline").is_symlink()
    subprocess.run(["git", "-C", str(machine.repo), "rm", "-r", "-q", "-f", "hermes/agents/engineer/skills"], check=True)
    ok(machine.install())
    assert not os.path.lexists(skills / "pipeline")
    assert (skills / "learned/x/SKILL.md").is_file() and (skills / ".usage.json").is_file()


@pytest.mark.parametrize("where", [
    "profiles/engineer/skills", "profiles/engineer/cron.d", "profiles/assistant/webhook.d", "plugins/guards",
])
def test_a_dangling_link_into_a_folder_the_repository_no_longer_has_is_dropped(machine: Machine, where: str):
    ok(machine.install())
    directory = machine.hermes / where
    (directory / "gone").symlink_to(machine.repo / "hermes/gone/x")
    # The overlay's path starts with the repository's parent, not with the repository.
    elsewhere = machine.overlay / "hermes/gone/x"
    (directory / "elsewhere").symlink_to(elsewhere)
    other = write(machine.home / "other/thing")
    (directory / "other").symlink_to(other)
    ok(machine.install())
    assert not os.path.lexists(directory / "gone")
    assert os.readlink(directory / "elsewhere") == str(elsewhere)
    assert os.readlink(directory / "other") == str(other)


def delete_as_a_pull_does(machine: Machine, rel: str) -> None:
    """Delete ``rel`` where its code has run: Git drops its files and leaves the bytecode, which it ignores."""
    write(machine.repo / ".gitignore", "__pycache__/\n")
    bytecode = write(machine.repo / rel / "__pycache__/x.pyc")
    subprocess.run(["git", "-C", str(machine.repo), "rm", "-r", "-q", "-f", rel], check=True)
    assert bytecode.is_file()


def test_the_link_of_a_deleted_plugin_is_dropped_though_its_bytecode_stays(machine: Machine):
    write(machine.repo / "hermes/plugins/guards/other/plugin.yaml")
    subprocess.run(["git", "-C", str(machine.repo), "add", "-A"], check=True)
    ok(machine.install())
    assert (machine.hermes / "plugins/guards/demo").is_symlink()
    delete_as_a_pull_does(machine, "hermes/plugins/guards/demo")
    ok(machine.install())
    assert os.listdir(machine.hermes / "plugins/guards") == ["other"]


def test_a_plugin_group_goes_with_its_last_link(machine: Machine):
    ok(machine.install())
    delete_as_a_pull_does(machine, "hermes/plugins/guards/demo")
    ok(machine.install())
    assert not os.path.lexists(machine.hermes / "plugins/guards")


def test_a_plugin_group_stays_for_what_the_overlay_links_into_it(machine: Machine):
    ok(machine.install())
    (machine.hermes / "plugins/guards/theirs").symlink_to(machine.overlay / "hermes/plugins/guards/theirs")
    delete_as_a_pull_does(machine, "hermes/plugins/guards/demo")
    ok(machine.install())
    assert os.listdir(machine.hermes / "plugins/guards") == ["theirs"]


@pytest.mark.parametrize("folder, name", (("agents", "a.md"), ("plugins", "p.ts"), ("skills", "s")))
def test_opencode_folders_take_what_lies_beside_the_tracked_ones(machine: Machine, folder: str, name: str):
    """Each is a folder of links, also where an older run left one link to the whole of it."""
    place = machine.home / ".config/opencode" / folder
    place.parent.mkdir(parents=True)
    place.symlink_to(machine.repo / "opencode" / folder)
    ok(machine.install())
    (place / "theirs").symlink_to(machine.overlay / "opencode" / folder / "theirs")
    ok(machine.install())
    assert not place.is_symlink() and sorted(os.listdir(place)) == sorted([name, "theirs"])
    assert os.readlink(place / name) == f"{machine.repo}/opencode/{folder}/{name}"


def test_what_the_repository_did_not_link_is_left_alone(machine: Machine):
    """A plugin the runtime installed, an empty folder, a plugin nobody has added to Git yet, an ignored folder."""
    write(machine.repo / ".gitignore", "node_modules/\n")
    write(machine.repo / "opencode/node_modules/p/index.js")
    unadded = write(machine.repo / "hermes/plugins/guards/new/plugin.yaml").parent
    ok(machine.install())
    write(machine.hermes / "plugins/installed/plugin.yaml")
    (machine.hermes / "plugins/empty").mkdir()
    (machine.hermes / "plugins/guards/new").symlink_to(unadded)
    before = machine.listing()
    assert before[".config/opencode/node_modules"] == f"-> {machine.repo}/opencode/node_modules"
    result = ok(machine.install())
    assert machine.listing() == before
    assert "pruned" not in result.stdout and "removed" not in result.stdout


def test_the_root_skills_are_left_alone(machine: Machine):
    skills = machine.hermes / "skills"
    write(skills / "learned/x/SKILL.md")
    (skills / "gone").symlink_to(machine.repo / "hermes/gone/x")
    before = machine.listing(skills)
    ok(machine.install())
    assert machine.listing(skills) == before


def test_a_missing_home_fails_the_profile_metadata_step_only(machine: Machine):
    write(machine.home / "no-overlay-home", "")
    result = machine.install()
    assert result.returncode == 1
    assert "the home does not exist" in result.stderr
    assert (machine.hermes / "profiles/engineer/profile.yaml").is_file()
    assert machine.calls()[-2:] == ["hermes-python cron-sync.py", "hermes-python webhook-sync.py"]


def test_without_a_runtime_the_profile_metadata_is_skipped(machine: Machine):
    write(machine.home / "no-runtime", "")
    result = ok(machine.install())
    profile = result.stdout.split("[profile.yaml]")[1].split("[cron]")[0]
    assert "skipped: no Hermes runtime" in profile
    assert not (machine.hermes / "profiles/engineer/profile.yaml").exists()
    assert machine.calls() == ["overlay"]


def test_a_home_keeps_the_persons_own_files(machine: Machine):
    home = machine.hermes / "profiles/engineer"
    write(home / "config.yaml", "mine\n")
    (home / "plugins").symlink_to(machine.hermes / "plugins")
    ok(machine.install())
    assert (home / "config.yaml").read_text() == "mine\n"
    assert (home / "skills/pipeline").is_symlink()
