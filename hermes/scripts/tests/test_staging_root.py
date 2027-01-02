"""staging-root.sh and the staging gateway launcher: the agent team's second Hermes root.

Every case runs with a fake HOME under ``tmp_path`` and stand-ins for ``launchctl``, ``lsof`` and the
pinned installer of third-party packages (``make_home``), so nothing real is touched: no ``~/.hermes``,
no ``~/.hermes-staging``, no LaunchAgent, no gateway, no plugin install. Two source trees are installed
from: this checkout (an agent with no directory in its tree gets a bare configuration) and a small
fixture tree whose agents have configurations, personas, skills, scripts, jobs and routes. Agent and
plugin names in fixtures are neutral.
"""

from __future__ import annotations

import importlib.util
import json
import os
import plistlib
import shutil
import stat
import subprocess
import sys
from pathlib import Path

import pytest

HERMES = Path(__file__).resolve().parents[2]
SCRIPTS = HERMES / "scripts"


def load(name: str, filename: str):
    if name not in sys.modules:
        spec = importlib.util.spec_from_file_location(name, SCRIPTS / filename)
        assert spec and spec.loader
        module = importlib.util.module_from_spec(spec)
        sys.modules[name] = module
        spec.loader.exec_module(module)
    return sys.modules[name]


team = load("hermes_team_ownership", "team_ownership.py")
yaml = team.yaml

LABEL = "ai.hermes.staging"
URL = "https://example.tailnet.ts.net:9443"
STAGING_SCRIPT = "scripts/staging-root.sh"
PROGRAM = "launchd/bin/hermes-gateway-staging"
TEMPLATE = f"launchd/{LABEL}.plist.tmpl"
SOURCE_FILES = (
    STAGING_SCRIPT, "scripts/team-profile-meta.py", "scripts/team_ownership.py", "scripts/team_plugins.py",
    "scripts/external-plugins.py", "scripts/skill_files.py", "scripts/source_tree.py", TEMPLATE, PROGRAM,
)
MOBILE_CONNECTOR = "hermes-mobile-app-connector"
JOB_DIRS = {"cron.d", "webhook.d", "cron"}
# The packages of the fixture tree's manifest, in manifest order.
PINNED = ("pkg-one", "pkg-two", "pkg-three")
# bootout-lag holds how many prints still find the job loaded after a bootout, as launchd does while
# the gateway stops; no-process leaves a loaded job without a process, as after a failed launch.
LAUNCHCTL_STUB = """#!/bin/sh
printf 'launchctl %s\\n' "$*" >> "$HOME/launchctl.log"
case "$1" in
  print)
    if [ -f "$HOME/.unloading" ]; then
      left=$(cat "$HOME/.unloading")
      if [ "$left" -gt 0 ]; then echo $((left - 1)) > "$HOME/.unloading"; exit 0; fi
      rm -f "$HOME/.unloading" "$HOME/.loaded"
    fi
    [ -f "$HOME/.loaded" ] ;;
  bootstrap) : > "$HOME/.loaded" ;;
  bootout)
    if [ -f "$HOME/bootout-lag" ]; then cp "$HOME/bootout-lag" "$HOME/.unloading"; else rm -f "$HOME/.loaded"; fi ;;
  list)
    printf '99\\t0\\tcom.example.%s.other\\n' "ai.hermes.staging"
    if [ -f "$HOME/.loaded" ] && [ -f "$HOME/no-process" ]; then
      printf '%s\\t78\\t%s\\n' - ai.hermes.staging
    elif [ -f "$HOME/.loaded" ]; then
      printf '4242\\t0\\tai.hermes.staging\\n'
    fi
    exit 0 ;;
esac
"""
SLEEP_STUB = """#!/bin/sh
printf 'sleep %s\\n' "$*" >> "$HOME/sleep.log"
"""
LSOF_STUB = """#!/bin/sh
[ -f "$HOME/lsof.out" ] && cat "$HOME/lsof.out"
exit 0
"""
# The pinned installer, called as `--hermes-home DIR install NAME...`: it logs the call and how many
# agent configurations the root held by then (packages come before the homes that enable them, so
# none may exist yet), then installs each name as the runtime does: a git checkout
# at the pinned commit in DIR/plugins/NAME and its pinned record in .install-metadata.json (the pin comes
# from the manifest beside it, else DIR's local.json). A name listed in `installer-fails` (all of them
# when the file is empty) is not installed and the exit status is 1, as after a failed install.
INSTALLER_STUB = """#!__PYTHON__
import json, os, subprocess, sys
from pathlib import Path

home, names = Path(sys.argv[2]), sys.argv[4:]
bin_dir = Path(os.environ["HOME"]) / "bin"
configs = len(list((home / "profiles").rglob("config.yaml")))
with open(bin_dir / "installer.log", "a") as log:
    log.write(" ".join(sys.argv[1:]) + f" configs={configs}\\n")
pins = {}
for manifest in (Path(__file__).resolve().parent / "external-plugins.json", home / "plugin-data" / "external-plugins" / "local.json"):
    if manifest.exists():
        pins.update(json.loads(manifest.read_text()))
fails = bin_dir / "installer-fails"
failing = set(fails.read_text().split()) if fails.exists() else set()
refused = [name for name in names if fails.exists() and (not failing or name in failing)]
metadata_file = home / "plugins" / ".install-metadata.json"
metadata = json.loads(metadata_file.read_text()) if metadata_file.exists() else {}
for name in names:
    if name in refused:
        continue
    package = home / "plugins" / name
    package.mkdir(parents=True, exist_ok=True)
    (package / "plugin.yaml").write_text(f"name: {name}\\n")
    subprocess.run(["git", "init", "-q", str(package)], check=True)
    (package / ".git" / "HEAD").write_text(pins[name]["commit"] + "\\n")
    metadata[name] = {"pinned": True, "revision": pins[name]["commit"], "source": pins[name]["repo"]}
metadata_file.write_text(json.dumps(metadata))
if refused:
    print(f"pinned installer: hermes plugins install exited 1 for {' '.join(refused)}", file=sys.stderr)
    sys.exit(1)
""".replace("__PYTHON__", sys.executable)
KEYSTOW_ENV_STUB = """#!/bin/sh
{
  printf 'HERMES_HOME=%s\\n' "$HERMES_HOME"
  printf 'LOCK=%s\\n' "$HERMES_GATEWAY_LOCK_DIR"
  printf 'SUPERVISED=%s\\n' "$HERMES_SUPERVISED_CHILD"
  printf 'ARGS=%s\\n' "$*"
} > "$HOME/gateway-call"
"""


# --- fixtures ------------------------------------------------------------------------------------


def stub(path: Path, text: str) -> None:
    path.write_text(text, encoding="utf-8")
    path.chmod(0o755)


def make_home(base: Path) -> Path:
    """A fake HOME with stand-in launchctl, lsof, sleep and pinned installer first on the PATH the script gets."""
    home = base.resolve() / "home"
    (home / "bin").mkdir(parents=True)
    stub(home / "bin" / "launchctl", LAUNCHCTL_STUB)
    stub(home / "bin" / "lsof", LSOF_STUB)
    stub(home / "bin" / "sleep", SLEEP_STUB)
    stub(home / "bin" / "pinned-installer", INSTALLER_STUB)
    # The live checkout's manifest, beside its installer: this checkout's pins and the fixture tree's.
    write_json(home / "bin" / "external-plugins.json", {**json.loads((SCRIPTS / "external-plugins.json").read_text()),
                                                         **pinned_manifest(*PINNED)})
    return home


@pytest.fixture
def home(tmp_path: Path) -> Path:
    return make_home(tmp_path)


def run(home: Path, *args: str, tree: Path = HERMES, **extra: str | None) -> subprocess.CompletedProcess:
    """staging-root.sh of ``tree`` with the fake HOME; a ``None`` value leaves that variable out."""
    env: dict[str, str | None] = {
        "HOME": str(home),
        "PATH": f"{home / 'bin'}:/usr/bin:/bin",
        "STAGING_PYTHON": sys.executable,
        "STAGING_PUBLIC_URL": URL,
        "STAGING_PLUGIN_INSTALLER": str(home / "bin" / "pinned-installer"),
        "PYTHONPATH": os.environ.get("PYTHONPATH", ""),
        **extra,
    }
    return subprocess.run(
        ["sh", str(tree / STAGING_SCRIPT), *args],
        env={key: value for key, value in env.items() if value is not None},
        capture_output=True,
        text=True,
    )


def calls(home: Path) -> list[str]:
    log = home / "launchctl.log"
    return log.read_text().splitlines() if log.exists() else []


def sleeps(home: Path) -> list[str]:
    log = home / "sleep.log"
    return log.read_text().splitlines() if log.exists() else []


def installer_calls(home: Path) -> list[str]:
    log = home / "bin" / "installer.log"
    return log.read_text().splitlines() if log.exists() else []


def staging_of(home: Path) -> Path:
    return home / ".hermes-staging"


def load_yaml(path: Path) -> dict:
    return yaml.safe_load(path.read_text(encoding="utf-8")) or {}


def public_agents() -> list[str]:
    names = load_yaml(HERMES / "agents" / "ownership.yaml")["agents"]
    return [name for name in names if name != "default"]


def agents_without_a_tree() -> list[str]:
    """The agents of this checkout's table that have no directory in its team tree: they get a bare configuration."""
    return [name for name in public_agents() if not (HERMES / "agents" / name).is_dir()]


def tree_entries(root: Path):
    """Every name below root, links not followed: ``(path, is_link)``."""
    for directory, dirs, files in os.walk(root, followlinks=False):
        for name in [*dirs, *files]:
            path = Path(directory) / name
            yield path, path.is_symlink()


def write_json(path: Path, data) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data), encoding="utf-8")


def write(path: Path, text: str = "") -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


def pinned_manifest(*names: str) -> dict:
    """A manifest of third-party packages in the installer's schema (the script reads only the names)."""
    return {name: {"repo": f"owner/{name}", "version": "1.0.0", "commit": "a" * 40} for name in names}


def enabling(*names: str) -> str:
    """A configuration whose ``plugins.enabled`` lists the plugins named."""
    return "model:\n  default: some-model\nplugins:\n  enabled:\n" + "".join(f"    - {name}\n" for name in names)


def make_tree(base: Path, live_paths: bool = False) -> Path:
    """A small ``hermes/`` of its own: this checkout's scripts, a table of two agents, and for ``alpha``
    a configuration, a persona, skills, a script, a job and a route. Returns the ``hermes/`` directory."""
    hermes = base / "tree" / "hermes"
    for rel in SOURCE_FILES:
        (hermes / rel).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(HERMES / rel, hermes / rel)
    shutil.copy2(HERMES / "config.example.yaml", hermes / "config.example.yaml")
    write(hermes / ".no-bundled-skills")
    write_json(hermes / "scripts" / "external-plugins.json", pinned_manifest(*PINNED))
    write_json(hermes / "agents" / "ownership.yaml", {"agents": {
        "alpha": {"title": "Alpha", "domain": "The first agent."},
        "beta": {"title": "Beta", "domain": "The second agent."},
        "default": {"title": "Hermes", "domain": "Neutral host."},
    }})
    config = [
        "model:", "  default: alpha-model", "  provider: anthropic",
        "secrets:", "  command: '\"$HOME/.config/hermes/scripts/profile-secrets.sh\" alpha'",
        "skills:", "  external_dirs:", "    - ~/.hermes/local/engine",
    ]
    if live_paths:
        config.append("    - ~/.hermes/profiles/other/skills")
    write(hermes / "agents" / "alpha" / "config.example.yaml", "\n".join(config) + "\n")
    write(hermes / "agents" / "alpha" / "SOUL.example.md", "Alpha's voice.\n")
    write(hermes / "agents" / "alpha" / "skills" / "pipeline" / "greet" / "SKILL.md", "greet\n")
    write(hermes / "agents" / "alpha" / "scripts" / "nested" / "helper.sh", "#!/bin/sh\n")
    write(hermes / "agents" / "alpha" / "cron.d" / "nightly" / "job.yaml", "schedule: never\n")
    write(hermes / "agents" / "alpha" / "webhook.d" / "hook" / "route.yaml", "events: []\n")
    write(hermes / "plugins" / "grp" / "p1" / "plugin.yaml", "name: p1\n")
    write(hermes / "plugins" / "grp" / "_shared" / "code.py")
    write(hermes / "plugins" / "flat" / "plugin.yaml", "name: flat\n")
    write(hermes / "plugins" / "_shared" / "code.py")
    (hermes / "plugins" / "grp" / "__pycache__").mkdir()
    stub(hermes / "scripts" / "keystow-env.sh", KEYSTOW_ENV_STUB)
    return hermes


def make_overlay(base: Path) -> Path:
    """An overlay checkout: an agent of its own, a real configuration and a technic for ``alpha``, a plugin."""
    hermes = base / "overlay" / "hermes"
    write_json(hermes / "agents" / "ownership.yaml", {"agents": {"extra": {"title": "Extra", "domain": "Private things."}}})
    write(hermes / "agents" / "extra" / "config.yaml", "model:\n  default: extra-model\n")
    write(hermes / "agents" / "extra" / "SOUL.md", "Extra's voice.\n")
    write(hermes / "agents" / "alpha" / "config.yaml", "# overlay-marker\nmodel:\n  default: private-model\n")
    write(hermes / "agents" / "alpha" / "skills" / "technic" / "private" / "SKILL.md", "private\n")
    write(hermes / "plugins" / "grp" / "extra-plugin" / "plugin.yaml", "name: extra-plugin\n")
    write(hermes / "plugins" / "own-group" / "q1" / "plugin.yaml", "name: q1\n")
    return hermes


@pytest.fixture(scope="module")
def installed(tmp_path_factory: pytest.TempPathFactory):
    """One real install from this checkout, read by the cases that only look."""
    home = make_home(tmp_path_factory.mktemp("installed"))
    done = run(home, "install")
    assert done.returncode == 0, done.stderr
    return home, staging_of(home), done


# --- the root's location is pinned -------------------------------------------------------------


def overlapping(home: Path, overlay: Path) -> dict[str, str]:
    """Places the staging root must never be: the live home and checkout, an ancestor of them, this checkout, the overlay."""
    return {
        "the live home": str(home / ".hermes"),
        "inside the live home": str(home / ".hermes" / "staging"),
        "HOME itself": str(home),
        "the root of the filesystem": "/",
        "the config directory": str(home / ".config" / "staging"),
        "the live checkout": str(home / "ghq/github.com/craftsamo/dotconfig"),
        "inside the live checkout": str(home / "ghq/github.com/craftsamo/dotconfig/stage"),
        "this checkout": str(HERMES.parent / "stage"),
        "the overlay": str(overlay / "stage"),
    }


def test_the_root_may_not_be_or_hold_a_live_path(home: Path, tmp_path: Path):
    overlay = make_overlay(tmp_path).parent
    for what, target in overlapping(home, overlay).items():
        done = run(home, "install", STAGING_HOME=target, HERMES_PRIVATE_ROOT=str(overlay))
        assert done.returncode == 1 and "never uses" in done.stderr, (what, done.stderr)
    assert not (home / ".hermes").exists() and not (home / ".config").exists() and not (HERMES.parent / "stage").exists()
    assert sorted(p.name for p in home.iterdir()) == ["bin"]


def test_a_link_to_the_live_home_is_followed_before_the_check(home: Path):
    (home / ".hermes").mkdir()
    (home / "linked").symlink_to(home / ".hermes")
    done = run(home, "install", STAGING_HOME=str(home / "linked" / "staging"))
    assert done.returncode == 1 and "never uses" in done.stderr
    assert list((home / ".hermes").iterdir()) == []


def test_a_dangling_link_is_no_place_to_install(home: Path):
    (home / "linked").symlink_to(home / "nowhere")
    done = run(home, "install", STAGING_HOME=str(home / "linked"))
    assert done.returncode == 1 and "cannot use" in done.stderr
    assert not (home / "nowhere").exists()


@pytest.mark.parametrize("command", ["install", "start", "stop", "status", "uninstall"])
def test_every_subcommand_is_pinned_to_the_same_check(home: Path, command: str):
    done = run(home, command, STAGING_HOME=str(home / ".hermes"))
    assert done.returncode == 1 and "never uses" in done.stderr
    assert calls(home) == []


@pytest.mark.parametrize("value", ["relative/path", "~x/y", "/tmp/a/../b", "/tmp/a//b", "/tmp/./b"])
def test_a_root_is_an_absolute_path_without_dot_components(home: Path, value: str):
    done = run(home, "install", STAGING_HOME=value)
    assert done.returncode == 1 and "staging-root:" in done.stderr
    assert sorted(p.name for p in home.iterdir()) == ["bin"]


def test_a_tilde_root_is_expanded_against_home(home: Path):
    done = run(home, "install", "--dry-run", STAGING_HOME="~/elsewhere")
    assert done.returncode == 0, done.stderr
    assert f"would create {home / 'elsewhere'}/" in done.stdout


def test_install_needs_a_public_https_url_and_a_free_port(home: Path):
    cases = [
        ({"STAGING_PUBLIC_URL": None}, "STAGING_PUBLIC_URL is required"),
        ({"STAGING_PUBLIC_URL": "http://host.ts.net:9443"}, "must be an https:// address"),
        ({"STAGING_PUBLIC_URL": "https://host.ts.net:9443/"}, "trailing slash"),
        ({"STAGING_PUBLIC_URL": "https://user@host.ts.net"}, "no credentials"),
        ({"STAGING_PORT": "9120"}, "the live Webapp's port"),
        ({"STAGING_PORT": "80"}, "between 1024 and 65535"),
        ({"STAGING_PORT": "abc"}, "must be a number"),
    ]
    for env, message in cases:
        done = run(home, "install", **env)
        assert done.returncode == 1 and message in done.stderr, (env, done.stderr)
    assert sorted(p.name for p in home.iterdir()) == ["bin"]


# --- dry run -------------------------------------------------------------------------------------


def test_a_dry_run_names_what_it_would_make_and_touches_nothing(home: Path):
    done = run(home, "install", "--dry-run")
    assert done.returncode == 0, done.stderr
    staging = staging_of(home)
    out = done.stdout
    assert "dry run" in out
    for path in (staging, staging / "logs", staging / "gateway-locks", staging / "profiles", staging / "plugins"):
        assert f"would create {path}/" in out, path
    assert f"would write {staging / 'config.yaml'}" in out
    assert f"would link {staging / 'plugins' / 'stripe-access'} -> {HERMES / 'plugins' / 'stripe-access'}" in out
    assert f"would link {staging / 'plugins' / 'guards' / 'skill-topology'} -> {HERMES / 'plugins' / 'guards' / 'skill-topology'}" in out
    for agent in public_agents():
        assert f"would write {staging / 'profiles' / agent / 'config.yaml'}" in out, agent
        assert f"would write {staging / 'profiles' / agent / 'profile.yaml'}" in out, agent
    assert f"would write {home / 'Library' / 'LaunchAgents' / (LABEL + '.plist')}" in out
    assert sorted(p.name for p in home.iterdir()) == ["bin"]
    assert calls(home) == []


# --- what an install makes ------------------------------------------------------------------------


def test_the_root_configuration_serves_the_webapp_on_loopback_and_nothing_else(installed):
    _home, staging, _done = installed
    config_path = staging / "config.yaml"
    assert config_path.is_file() and not config_path.is_symlink()
    config = load_yaml(config_path)
    assert config["webapp"] == {"enabled": True, "host": "127.0.0.1", "port": 9220, "public_url": URL}
    assert config["gateway"]["multiplex_profiles"] is True
    assert config["platforms"] == {"webhook": {"enabled": False}, "a2a": {"enabled": False}}
    assert config["kanban"] == {"dispatch_in_gateway": False}
    assert config["cron"]["provider"] == ""
    assert "hooks" not in config and "telegram" not in config and "discord" not in config
    example = load_yaml(HERMES / "config.example.yaml")
    assert config["model"] == example["model"] and config["fallback_providers"] == example["fallback_providers"]
    assert config["hosted_rooms"] == example["hosted_rooms"]
    assert config["_config_version"] == example["_config_version"]
    assert config["secrets"]["command"]["command"] == f'"{SCRIPTS}/profile-secrets.sh" default'
    assert config_path.stat().st_mode & 0o077 == 0


def home_rules(config: dict) -> None:
    """What test_example_configs.py asks of every home, and the agent team adds."""
    disabled = config["agent"]["disabled_toolsets"]
    assert {"catalog", "project"} <= set(disabled)
    assert MOBILE_CONNECTOR in config["plugins"]["enabled"] and "mobile_device" in disabled
    assert config["plugins"]["enabled"].count("keystow-interactive") == 1
    assert config["plugins"]["auto_apply"] is False
    assert config["agent"]["bot_mode_protocol"] is True


def agent_rules(config: dict) -> None:
    """A named home holds the rules above and none of the root's listeners."""
    home_rules(config)
    assert "webapp" not in config and "platforms" not in config and "gateway" not in config


def test_the_root_configuration_keeps_the_rules_every_home_keeps(installed):
    home_rules(load_yaml(installed[1] / "config.yaml"))


@pytest.mark.parametrize("agent", agents_without_a_tree())
def test_an_agent_without_a_tree_gets_a_bare_configuration_that_passes_the_table(installed, agent: str):
    _home, staging, _done = installed
    path = staging / "profiles" / agent / "config.yaml"
    assert path.is_file() and not path.is_symlink()
    config = load_yaml(path)
    agent_rules(config)
    example = load_yaml(HERMES / "config.example.yaml")
    assert config["model"] == example["model"] and config["fallback_providers"] == example["fallback_providers"]
    assert config["secrets"]["command"]["command"] == f'"{SCRIPTS}/profile-secrets.sh" {agent}'
    errors: list[str] = []
    table = team.build_table(team.Sources(HERMES, None), errors)
    assert table is not None and errors == []
    pins = team.plugin_pins(team.Sources(HERMES, None))
    team.validate_agent_config(agent, path, table, team.plugin_ids(HERMES), pins, errors)
    assert errors == []


@pytest.mark.parametrize("agent", public_agents())
def test_every_agent_has_a_real_profile_yaml_from_the_table(installed, agent: str):
    _home, staging, _done = installed
    path = staging / "profiles" / agent / "profile.yaml"
    assert path.is_file() and not path.is_symlink()
    data = load_yaml(path)
    table = load_yaml(HERMES / "agents" / "ownership.yaml")["agents"][agent]
    assert data["ui_meta"]["hermes-bots"]["title"] == table["title"]
    assert data["description"] == " ".join(table["domain"].split()) and len(data["description"]) <= 160
    assert data["description_auto"] is False
    assert not (staging / "profile.yaml").exists()  # default is the root, which install leaves to the runtime


def test_the_roster_is_the_table_without_default_and_nothing_else(installed):
    _home, staging, _done = installed
    assert sorted(p.name for p in (staging / "profiles").iterdir()) == sorted(public_agents())


def test_plugins_are_linked_the_way_the_public_installer_lays_them_out(installed):
    _home, staging, _done = installed
    plugins = staging / "plugins"
    assert plugins.is_dir() and not plugins.is_symlink()
    for plugin_id in team.plugin_ids(HERMES).values():
        link = plugins / plugin_id
        assert link.is_symlink() and link.resolve() == (HERMES / "plugins" / plugin_id).resolve(), plugin_id
        if "/" in plugin_id:
            assert (plugins / plugin_id.split("/")[0]).is_dir() and not (plugins / plugin_id.split("/")[0]).is_symlink()
    shared = plugins / "_shared"
    assert shared.is_symlink() and shared.resolve() == (HERMES / "plugins" / "_shared").resolve()
    assert (plugins / "web3" / "_shared").is_symlink()
    assert not any((plugins / "web3").glob("__pycache__"))


def test_third_party_packages_are_never_linked_from_the_tree_or_the_live_root(installed):
    home, staging, done = installed
    pinned = json.loads((SCRIPTS / "external-plugins.json").read_text())
    own = {plugin_id.split("/")[-1] for plugin_id in team.plugin_ids(HERMES).values()}
    assert pinned and all(not (staging / "plugins" / name).is_symlink() for name in pinned if name not in own)
    assert not own & set(pinned)
    assert "[third-party plugins]" in done.stdout
    assert not (home / ".hermes").exists()


def test_each_agent_home_links_the_roots_plugins_and_no_job_directory_exists_anywhere(installed):
    _home, staging, _done = installed
    for agent in public_agents():
        link = staging / "profiles" / agent / "plugins"
        assert link.is_symlink() and link.resolve() == (staging / "plugins").resolve()
    found = {path.name for path, _link in tree_entries(staging)} & JOB_DIRS
    assert found == set()


def test_every_link_points_into_this_checkout_or_the_root_itself(installed):
    _home, staging, _done = installed
    for path, is_link in tree_entries(staging):
        if is_link:
            target = Path(os.readlink(path))
            assert target.is_absolute() and str(target).startswith((str(HERMES.parent), str(staging))), (path, target)


def test_nothing_else_of_the_machine_is_written(installed):
    home, staging, _done = installed
    assert sorted(p.name for p in home.iterdir()) == [".hermes-staging", "Library", "bin", "launchctl.log"]
    assert not (home / ".hermes").exists() and not (home / ".config").exists()
    assert [p.name for p in (home / "Library").iterdir()] == ["LaunchAgents"]
    assert [p.name for p in (home / "Library" / "LaunchAgents").iterdir()] == [f"{LABEL}.plist"]
    assert sorted(p.name for p in staging.iterdir() if p.name != "plugins") == [".no-bundled-skills", "config.yaml", "gateway-locks", "logs", "profiles"]


def test_the_launchagent_is_the_staging_label_and_launcher_and_is_disabled_until_start(installed):
    home, staging, _done = installed
    plist = home / "Library" / "LaunchAgents" / f"{LABEL}.plist"
    data = plistlib.loads(plist.read_bytes())
    assert data["Label"] == LABEL
    assert data["ProgramArguments"] == [str(HERMES / PROGRAM)]
    assert data["EnvironmentVariables"] == {"STAGING_HOME": str(staging)}
    assert data["StandardOutPath"] == data["StandardErrorPath"] == str(staging / "logs" / "gateway-staging.log")
    assert data["KeepAlive"] == {"SuccessfulExit": False} and data["RunAtLoad"] is True
    assert stat.S_IMODE(plist.stat().st_mode) == 0o644
    target = f"gui/{os.getuid()}/{LABEL}"
    assert calls(home) == [f"launchctl print {target}", f"launchctl disable {target}"]


def test_the_launcher_pins_the_staging_root_and_runs_a_sessions_only_gateway():
    for rel in (PROGRAM, STAGING_SCRIPT, "scripts/team-profile-meta.py"):
        assert os.access(HERMES / rel, os.X_OK), rel
    for rel in (PROGRAM, STAGING_SCRIPT):
        assert subprocess.run(["sh", "-n", str(HERMES / rel)]).returncode == 0
    program = (HERMES / PROGRAM).read_text()
    assert "gateway run --sessions-only --external-supervisor" in program
    assert "keystow-env.sh\" run gateway --" in program
    assert program.index('export HERMES_HOME="$here"') < program.index("export PATH=") < program.index("export HERMES_SUPERVISED_CHILD")
    assert 'HERMES_GATEWAY_LOCK_DIR="$here/gateway-locks"' in program


def test_nothing_here_names_the_live_gateway():
    for rel in (PROGRAM, STAGING_SCRIPT, TEMPLATE):
        assert "ai.hermes.multiplex" not in (HERMES / rel).read_text(), rel


# --- running it again -------------------------------------------------------------------------


def test_a_second_install_changes_nothing_that_hermes_or_the_person_owns(home: Path):
    assert run(home, "install").returncode == 0
    staging = staging_of(home)
    config, profile = staging / "config.yaml", staging / "profiles" / "writer" / "profile.yaml"
    config.write_text(config.read_text() + "edited: true\n")
    profile.write_text("description: edited in the Webapp\nedited: true\n")
    before = {path: path.read_bytes() for path, is_link in tree_entries(staging) if not is_link and path.is_file()}
    del before[profile]
    done = run(home, "install")
    assert done.returncode == 0, done.stderr
    assert {path: path.read_bytes() for path in before} == before
    assert f"kept {config}" in done.stdout and f"updated {profile}" in done.stdout
    data = load_yaml(profile)
    row = load_yaml(HERMES / "agents" / "ownership.yaml")["agents"]["writer"]
    assert data["edited"] is True and data["description"] == " ".join(row["domain"].split())


def test_a_second_install_points_the_secrets_helper_at_the_tree_in_use(home: Path):
    """A root installed from a worktree that is gone reads its secrets again from the tree in use; only
    that path changes in a configuration Hermes or the person kept."""
    assert run(home, "install").returncode == 0
    staging = staging_of(home)
    helper = str(HERMES / "scripts" / "profile-secrets.sh")
    configs = [staging / "config.yaml", staging / "profiles" / "writer" / "config.yaml"]
    for config in configs:
        config.write_text(config.read_text().replace(helper, "/gone/worktree/hermes/scripts/profile-secrets.sh")
                          + "edited: true\n")
    done = run(home, "install")
    assert done.returncode == 0, done.stderr
    for config in configs:
        text = config.read_text()
        assert helper in text and "/gone/worktree" not in text and text.endswith("edited: true\n")
        assert f"pointed {config} at {helper}" in done.stdout


def test_a_linked_profile_yaml_or_config_is_refused_and_left_alone(home: Path, tmp_path: Path):
    assert run(home, "install").returncode == 0
    staging = staging_of(home)
    target = write(tmp_path / "outside.yaml", "outside: true\n")
    for name in ("profile.yaml", "config.yaml"):
        (staging / "profiles" / "writer" / name).unlink()
        (staging / "profiles" / "writer" / name).symlink_to(target)
    done = run(home, "install")
    assert done.returncode == 1
    assert "is a link" in done.stderr
    assert target.read_text() == "outside: true\n"


def test_a_real_file_where_a_link_belongs_is_not_replaced(home: Path):
    assert run(home, "install").returncode == 0
    staging = staging_of(home)
    link = staging / "plugins" / "stripe-access"
    link.unlink()
    link.mkdir()
    done = run(home, "install")
    assert done.returncode == 1 and f"{link} exists and is not a link" in done.stderr
    assert link.is_dir() and not link.is_symlink()


# --- an install from a tree with agents, and from the overlay's -------------------------------------------------


def test_an_agents_own_files_are_copied_linked_and_never_written_through(tmp_path: Path):
    home = make_home(tmp_path)
    tree = make_tree(tmp_path)
    done = run(home, "install", tree=tree.parent / "hermes")
    assert done.returncode == 0, done.stderr
    staging = staging_of(home)
    alpha = staging / "profiles" / "alpha"
    config = alpha / "config.yaml"
    assert config.is_file() and not config.is_symlink()
    text = config.read_text()
    assert f'"{tree}/scripts/profile-secrets.sh" alpha' in text and "$HOME/.config/hermes" not in text
    assert "alpha-model" in text and "~/.hermes/local/engine" in text
    soul = alpha / "SOUL.md"
    assert soul.read_text() == "Alpha's voice.\n" and not soul.is_symlink()
    skill = alpha / "skills" / "pipeline"
    assert (alpha / "skills").is_dir() and not (alpha / "skills").is_symlink()
    assert skill.is_symlink() and os.readlink(skill) == str(tree / "agents" / "alpha" / "skills" / "pipeline")
    helper = alpha / "scripts" / "nested" / "helper.sh"
    assert helper.read_text() == "#!/bin/sh\n" and not helper.is_symlink()
    assert load_yaml(staging / "profiles" / "beta" / "config.yaml")["secrets"]["command"]["command"].endswith("profile-secrets.sh\" beta")
    assert {path.name for path, _link in tree_entries(staging)} & JOB_DIRS == set()
    assert load_yaml(alpha / "profile.yaml")["ui_meta"]["hermes-bots"]["title"] == "Alpha"


def test_plugins_of_a_tree_follow_the_public_layout_and_skip_caches(tmp_path: Path):
    home = make_home(tmp_path)
    tree = make_tree(tmp_path)
    assert run(home, "install", tree=tree).returncode == 0
    plugins = staging_of(home) / "plugins"
    assert os.readlink(plugins / "flat") == str(tree / "plugins" / "flat")
    assert os.readlink(plugins / "_shared") == str(tree / "plugins" / "_shared")
    assert (plugins / "grp").is_dir() and not (plugins / "grp").is_symlink()
    assert os.readlink(plugins / "grp" / "p1") == str(tree / "plugins" / "grp" / "p1")
    assert os.readlink(plugins / "grp" / "_shared") == str(tree / "plugins" / "grp" / "_shared")
    assert not (plugins / "grp" / "__pycache__").exists()


def test_a_dangling_link_into_the_tree_is_pruned_and_a_real_plugin_is_left(tmp_path: Path):
    home = make_home(tmp_path)
    tree = make_tree(tmp_path)
    assert run(home, "install", tree=tree).returncode == 0
    plugins = staging_of(home) / "plugins"
    (plugins / "grp" / "gone").symlink_to(tree / "plugins" / "grp" / "gone")
    (plugins / "elsewhere").symlink_to(tmp_path / "nowhere")
    (plugins / "runtime-installed").mkdir()
    assert run(home, "install", tree=tree).returncode == 0
    assert not (plugins / "grp" / "gone").is_symlink()
    assert (plugins / "elsewhere").is_symlink() and (plugins / "runtime-installed").is_dir()


def test_the_links_of_a_deleted_skills_directory_are_pruned_and_the_homes_own_skills_stay(tmp_path: Path):
    home = make_home(tmp_path)
    tree = make_tree(tmp_path)
    assert run(home, "install", tree=tree).returncode == 0
    skills = staging_of(home) / "profiles" / "alpha" / "skills"
    learned = write(skills / "learned" / "x" / "SKILL.md", "learned\n")
    own = write(skills / ".usage.json", "{}\n")
    assert (skills / "pipeline").is_symlink()
    shutil.rmtree(tree / "agents" / "alpha" / "skills")
    done = run(home, "install", tree=tree)
    assert done.returncode == 0, done.stderr
    assert not os.path.lexists(skills / "pipeline")
    assert learned.read_text() == "learned\n" and own.read_text() == "{}\n"


def test_the_overlay_adds_agents_plugins_skills_and_its_real_configuration(tmp_path: Path):
    home = make_home(tmp_path)
    tree = make_tree(tmp_path)
    overlay = make_overlay(tmp_path)
    done = run(home, "install", tree=tree, HERMES_PRIVATE_ROOT=str(overlay.parent))
    assert done.returncode == 0, done.stderr
    staging = staging_of(home)
    assert (staging / "profiles" / "extra" / "config.yaml").read_text() == "model:\n  default: extra-model\n"
    assert (staging / "profiles" / "extra" / "SOUL.md").read_text() == "Extra's voice.\n"
    assert load_yaml(staging / "profiles" / "extra" / "profile.yaml")["ui_meta"]["hermes-bots"]["title"] == "Extra"
    assert "overlay-marker" in (staging / "profiles" / "alpha" / "config.yaml").read_text()
    skills = staging / "profiles" / "alpha" / "skills"
    assert os.readlink(skills / "technic") == str(overlay / "agents" / "alpha" / "skills" / "technic")
    assert os.readlink(skills / "pipeline") == str(tree / "agents" / "alpha" / "skills" / "pipeline")
    plugins = staging / "plugins"
    assert os.readlink(plugins / "grp" / "extra-plugin") == str(overlay / "plugins" / "grp" / "extra-plugin")
    assert os.readlink(plugins / "grp" / "p1") == str(tree / "plugins" / "grp" / "p1")
    assert (plugins / "own-group").is_dir() and not (plugins / "own-group").is_symlink()
    assert os.readlink(plugins / "own-group" / "q1") == str(overlay / "plugins" / "own-group" / "q1")


def overlay_with_data_in_a_group(tmp_path: Path) -> Path:
    """The overlay keeps data directories in a group, one at a public plugin's slot (``grp/p1``), one of its
    own (``grp/data-only``), and a code directory (``own-group/_shared``)."""
    overlay = make_overlay(tmp_path)
    write(overlay / "plugins" / "grp" / "p1" / "facts.py", "# data, not a plugin\n")
    write(overlay / "plugins" / "grp" / "data-only" / "roster.json", "{}")
    write(overlay / "plugins" / "own-group" / "_shared" / "code.py")
    return overlay


def test_an_overlay_directory_that_is_no_plugin_never_replaces_a_public_plugin_or_gets_linked(tmp_path: Path):
    home = make_home(tmp_path)
    tree = make_tree(tmp_path)
    overlay = overlay_with_data_in_a_group(tmp_path)
    done = run(home, "install", tree=tree, HERMES_PRIVATE_ROOT=str(overlay.parent))
    assert done.returncode == 0, done.stderr
    grp = staging_of(home) / "plugins" / "grp"
    assert os.readlink(grp / "p1") == str(tree / "plugins" / "grp" / "p1")
    assert not (grp / "data-only").exists() and not (grp / "data-only").is_symlink()
    assert os.readlink(grp / "extra-plugin") == str(overlay / "plugins" / "grp" / "extra-plugin")
    assert os.readlink(grp / "_shared") == str(tree / "plugins" / "grp" / "_shared")
    assert os.readlink(staging_of(home) / "plugins" / "own-group" / "_shared") == str(overlay / "plugins" / "own-group" / "_shared")
    linked = {os.readlink(path) for path, is_link in tree_entries(staging_of(home)) if is_link}
    assert not any(target.startswith(str(overlay / "plugins" / "grp" / "p1")) or "data-only" in target for target in linked)


def test_links_an_earlier_run_made_to_data_are_repointed_or_removed(tmp_path: Path):
    home = make_home(tmp_path)
    tree = make_tree(tmp_path)
    overlay = overlay_with_data_in_a_group(tmp_path)
    assert run(home, "install", tree=tree, HERMES_PRIVATE_ROOT=str(overlay.parent)).returncode == 0
    grp = staging_of(home) / "plugins" / "grp"
    (grp / "p1").unlink()
    (grp / "p1").symlink_to(overlay / "plugins" / "grp" / "p1")
    (grp / "data-only").symlink_to(overlay / "plugins" / "grp" / "data-only")
    (grp / "peer-note").symlink_to(overlay / "plugins" / "grp" / "data-only" / "roster.json")
    dry = run(home, "install", "--dry-run", tree=tree, HERMES_PRIVATE_ROOT=str(overlay.parent))
    assert f"would remove {grp / 'data-only'}" in dry.stdout and (grp / "data-only").is_symlink()
    assert os.readlink(grp / "p1") == str(overlay / "plugins" / "grp" / "p1")
    done = run(home, "install", tree=tree, HERMES_PRIVATE_ROOT=str(overlay.parent))
    assert done.returncode == 0, done.stderr
    assert os.readlink(grp / "p1") == str(tree / "plugins" / "grp" / "p1")
    assert not (grp / "data-only").is_symlink() and not (grp / "peer-note").is_symlink()
    assert os.readlink(grp / "_shared") == str(tree / "plugins" / "grp" / "_shared")


def test_paths_that_still_reach_the_live_home_are_reported(tmp_path: Path):
    home = make_home(tmp_path)
    tree = make_tree(tmp_path, live_paths=True)
    done = run(home, "install", tree=tree)
    assert done.returncode == 1
    assert "names paths of the live home or checkout" in done.stderr and "line 9" in done.stderr
    assert (staging_of(home) / "profiles" / "alpha" / "config.yaml").is_file()


def test_a_live_browser_identity_is_never_seeded(tmp_path: Path):
    home = make_home(tmp_path)
    tree = make_tree(tmp_path)
    overlay = make_overlay(tmp_path)
    config = overlay / "agents" / "extra" / "config.yaml"
    identity = config.read_text() + "browser:\n  use_real_profile: true\n  real_profile_pin: Profile 1\n"
    seeded = config.read_text()
    config.write_text(identity)
    done = run(home, "install", tree=tree, HERMES_PRIVATE_ROOT=str(overlay.parent))
    assert done.returncode == 1 and "names a live browser identity" in done.stderr
    assert not (staging_of(home) / "profiles" / "extra").exists()
    assert (staging_of(home) / "profiles" / "alpha" / "config.yaml").is_file()

    config.write_text(seeded)
    assert run(home, "install", tree=tree, HERMES_PRIVATE_ROOT=str(overlay.parent)).returncode == 0
    config.write_text(identity)
    done = run(home, "install", tree=tree, HERMES_PRIVATE_ROOT=str(overlay.parent))
    assert done.returncode == 0, done.stderr
    assert (staging_of(home) / "profiles" / "extra" / "config.yaml").read_text() == seeded


def test_an_overlay_checkout_that_is_absent_is_no_error(tmp_path: Path):
    home = make_home(tmp_path)
    tree = make_tree(tmp_path)
    done = run(home, "install", tree=tree, HERMES_PRIVATE_ROOT=str(tmp_path / "no-overlay"))
    assert done.returncode == 0, done.stderr
    assert not (staging_of(home) / "profiles" / "extra").exists()


# --- third-party packages ----------------------------------------------------------------------------


def install_call(home: Path, *names: str, configs: int = 0) -> str:
    """The line the stand-in installer logs for one call: this root as its home and the names to install."""
    return f"--hermes-home {staging_of(home)} install {' '.join(names)} configs={configs}"


def tree_enabling(tmp_path: Path, *names: str) -> Path:
    """The fixture tree whose ``alpha`` example configuration enables the plugins named."""
    tree = make_tree(tmp_path)
    write(tree / "agents" / "alpha" / "config.example.yaml", enabling(*names))
    return tree


def test_the_packages_the_agents_enable_are_installed_in_one_call_before_any_agent_home_has_a_configuration(tmp_path: Path):
    home = make_home(tmp_path)
    tree = tree_enabling(tmp_path, "pkg-three", "skill-topology", "pkg-one", "pkg-one-guard", "not-a-package")
    done = run(home, "install", tree=tree)
    assert done.returncode == 0, done.stderr
    assert installer_calls(home) == [install_call(home, "pkg-one", "pkg-three")]
    assert f"{home / 'bin' / 'pinned-installer'} --hermes-home {staging_of(home)} install pkg-one pkg-three" in done.stdout
    assert (staging_of(home) / "profiles" / "alpha" / "config.yaml").is_file()


def test_a_rerun_asks_the_installer_again_which_decides_from_its_own_checks(tmp_path: Path):
    home = make_home(tmp_path)
    tree = tree_enabling(tmp_path, "pkg-one")
    assert run(home, "install", tree=tree).returncode == 0
    assert run(home, "install", tree=tree).returncode == 0
    first, second = installer_calls(home)
    assert first == install_call(home, "pkg-one")
    assert second.startswith(f"--hermes-home {staging_of(home)} install pkg-one configs=") and second != first


def test_the_overlays_real_configuration_decides_over_the_trees_example_and_its_agents_count(tmp_path: Path):
    home = make_home(tmp_path)
    tree = tree_enabling(tmp_path, "pkg-one")
    overlay = make_overlay(tmp_path)
    write(overlay / "agents" / "alpha" / "config.yaml", enabling("pkg-two"))
    write(overlay / "agents" / "extra" / "config.yaml", enabling("pkg-three"))
    done = run(home, "install", tree=tree, HERMES_PRIVATE_ROOT=str(overlay.parent))
    assert done.returncode == 0, done.stderr
    assert installer_calls(home) == [install_call(home, "pkg-two", "pkg-three")]


def test_an_agent_without_a_configuration_enables_nothing(tmp_path: Path):
    home = make_home(tmp_path)
    tree = make_tree(tmp_path)
    (tree / "agents" / "alpha" / "config.example.yaml").unlink()
    done = run(home, "install", tree=tree)
    assert done.returncode == 0, done.stderr
    assert installer_calls(home) == [] and "nothing to install" in done.stdout


def test_no_enabled_package_means_no_installer_call_and_no_need_for_one(tmp_path: Path):
    home = make_home(tmp_path)
    tree = tree_enabling(tmp_path, "skill-topology", "pkg-one-guard")
    done = run(home, "install", tree=tree, STAGING_PLUGIN_INSTALLER=str(home / "missing"))
    assert done.returncode == 0, done.stderr
    assert installer_calls(home) == [] and "nothing to install" in done.stdout


PROVIDER_CONFIGS = {
    "model": "model:\n  default: m\n  provider: own-pkg\n",
    "fallback": "model:\n  default: m\n  provider: anthropic\nfallback_providers:\n  - provider: anthropic\n    model: m\n  - provider: own-pkg\n    model: m\n",
    "auxiliary": "model:\n  default: m\n  provider: anthropic\nauxiliary:\n  compression:\n    provider: own-pkg\n    model: m\n",
}


def overlay_with_private_package(tmp_path: Path, config: str) -> Path:
    """An overlay whose real ``alpha`` configuration is ``config`` and whose private manifest pins ``own-pkg``."""
    overlay = make_overlay(tmp_path)
    write_json(overlay / "external-plugins.json", pinned_manifest("own-pkg"))
    write(overlay / "agents" / "alpha" / "config.yaml", config)
    return overlay


@pytest.mark.parametrize("where", sorted(PROVIDER_CONFIGS))
def test_a_package_a_configuration_names_only_as_a_model_provider_is_installed(tmp_path: Path, where: str):
    home = make_home(tmp_path)
    overlay = overlay_with_private_package(tmp_path, PROVIDER_CONFIGS[where])
    done = run(home, "install", tree=make_tree(tmp_path), HERMES_PRIVATE_ROOT=str(overlay.parent))
    assert done.returncode == 0, done.stderr
    assert installer_calls(home) == [install_call(home, "own-pkg")]


def test_a_provider_that_is_in_no_manifest_installs_and_blocks_nothing(tmp_path: Path):
    home = make_home(tmp_path)
    overlay = overlay_with_private_package(tmp_path, "model:\n  default: m\n  provider: anthropic\n")
    done = run(home, "install", tree=make_tree(tmp_path), HERMES_PRIVATE_ROOT=str(overlay.parent))
    assert done.returncode == 0, done.stderr
    assert installer_calls(home) == [] and "no new home" not in done.stderr
    assert (staging_of(home) / "profiles" / "alpha" / "config.yaml").is_file()


def test_an_agent_whose_provider_package_is_not_in_place_gets_no_new_home(tmp_path: Path):
    home = make_home(tmp_path)
    overlay = overlay_with_private_package(tmp_path, PROVIDER_CONFIGS["model"])
    write(home / "bin" / "installer-fails")
    done = run(home, "install", tree=make_tree(tmp_path), HERMES_PRIVATE_ROOT=str(overlay.parent))
    assert done.returncode == 1
    assert "agent alpha is given no new home in this run" in done.stderr and "it needs own-pkg" in done.stderr
    staging = staging_of(home)
    assert not (staging / "profiles" / "alpha").exists()
    assert (staging / "profiles" / "beta" / "profile.yaml").is_file()


def test_a_dry_run_prints_the_installer_command_and_runs_nothing(tmp_path: Path):
    home = make_home(tmp_path)
    tree = tree_enabling(tmp_path, "pkg-one", "pkg-two")
    done = run(home, "install", "--dry-run", tree=tree)
    assert done.returncode == 0, done.stderr
    assert f"would run: {home / 'bin' / 'pinned-installer'} --hermes-home {staging_of(home)} install pkg-one pkg-two" in done.stdout
    assert installer_calls(home) == []
    assert sorted(p.name for p in home.iterdir()) == ["bin"]


def test_a_failed_install_is_reported_by_name_and_the_rest_goes_on_without_the_agents_that_need_it(tmp_path: Path):
    home = make_home(tmp_path)
    tree = tree_enabling(tmp_path, "pkg-one", "pkg-three")
    write(home / "bin" / "installer-fails")
    done = run(home, "install", tree=tree)
    assert done.returncode == 1
    assert "the pinned installer exited 1 for: pkg-one pkg-three" in done.stderr
    assert "agent alpha is given no new home in this run" in done.stderr and "pkg-one pkg-three" in done.stderr
    staging = staging_of(home)
    assert not (staging / "profiles" / "alpha").exists()
    assert (staging / "profiles" / "beta" / "profile.yaml").is_file()
    assert (home / "Library" / "LaunchAgents" / f"{LABEL}.plist").is_file()


def test_a_failed_install_does_not_block_the_retry_and_the_agent_is_seeded_then(tmp_path: Path):
    """A failed run leaves no home that enables the missing package; the next run installs it and seeds the agent."""
    home = make_home(tmp_path)
    tree = tree_enabling(tmp_path, "pkg-one", "pkg-two")
    fails = write(home / "bin" / "installer-fails", "pkg-two\n")
    first = run(home, "install", tree=tree)
    assert first.returncode == 1
    staging = staging_of(home)
    assert (staging / "plugins" / "pkg-one").is_dir() and not (staging / "plugins" / "pkg-two").exists()
    assert not (staging / "profiles" / "alpha").exists()
    assert "it needs pkg-two, not installed at its pin" in first.stderr
    fails.unlink()
    second = run(home, "install", tree=tree)
    assert second.returncode == 0, second.stderr
    # beta's home, seeded by the first run, is the one configuration there by the second call
    assert installer_calls(home) == [install_call(home, "pkg-one", "pkg-two"), install_call(home, "pkg-one", "pkg-two", configs=1)]
    assert (staging / "plugins" / "pkg-two" / "plugin.yaml").is_file()
    assert (staging / "profiles" / "alpha" / "config.yaml").is_file()
    assert (staging / "profiles" / "alpha" / "profile.yaml").is_file()


def test_an_existing_home_of_an_agent_that_enables_a_missing_package_is_left_as_it_is(tmp_path: Path):
    home = make_home(tmp_path)
    tree = make_tree(tmp_path)
    assert run(home, "install", tree=tree).returncode == 0
    alpha = staging_of(home) / "profiles" / "alpha"
    (alpha / "SOUL.md").unlink()
    write(tree / "agents" / "alpha" / "config.example.yaml", enabling("pkg-one"))
    write(home / "bin" / "installer-fails")
    done = run(home, "install", tree=tree)
    assert done.returncode == 1 and "agent alpha is given no new home in this run" in done.stderr
    assert not (alpha / "SOUL.md").exists()
    assert (alpha / "config.yaml").is_file() and (alpha / "profile.yaml").is_file()


def test_a_missing_or_unrunnable_installer_is_reported_and_installs_nothing(tmp_path: Path):
    home = make_home(tmp_path)
    tree = tree_enabling(tmp_path, "pkg-two")
    done = run(home, "install", tree=tree, STAGING_PLUGIN_INSTALLER=str(home / "missing"))
    assert done.returncode == 1
    assert f"beside {home / 'missing'}" in done.stderr
    assert not (staging_of(home) / "profiles" / "alpha").exists()
    unrunnable = write(home / "bin" / "not-executable")
    done = run(home, "install", tree=tree, STAGING_PLUGIN_INSTALLER=str(unrunnable))
    assert done.returncode == 1
    assert f"{unrunnable} (not installed: pkg-two)" in done.stderr
    assert not (staging_of(home) / "profiles" / "alpha").exists()


def test_the_installer_defaults_to_the_live_checkouts(tmp_path: Path):
    home = make_home(tmp_path)
    tree = tree_enabling(tmp_path, "pkg-one")
    live = home / ".config" / "hermes" / "scripts" / "external-plugins.py"
    live.parent.mkdir(parents=True)
    shutil.copy2(home / "bin" / "external-plugins.json", live.parent)
    stub(live, INSTALLER_STUB)
    done = run(home, "install", tree=tree, STAGING_PLUGIN_INSTALLER=None)
    assert done.returncode == 0, done.stderr
    assert installer_calls(home) == [install_call(home, "pkg-one")]
    assert f"{live} --hermes-home" in done.stdout


def test_the_overlays_private_manifest_is_linked_into_the_root_and_its_names_are_installed(tmp_path: Path):
    home = make_home(tmp_path)
    tree = tree_enabling(tmp_path, "pkg-two")
    overlay = make_overlay(tmp_path)
    manifest = overlay / "external-plugins.json"
    write_json(manifest, pinned_manifest("own-pkg"))
    write(overlay / "agents" / "alpha" / "config.yaml", enabling("own-pkg", "pkg-two"))
    done = run(home, "install", tree=tree, HERMES_PRIVATE_ROOT=str(overlay.parent))
    assert done.returncode == 0, done.stderr
    link = staging_of(home) / "plugin-data" / "external-plugins" / "local.json"
    assert link.is_symlink() and os.readlink(link) == str(manifest)
    assert installer_calls(home) == [install_call(home, "pkg-two", "own-pkg")]
    assert not (home / ".hermes").exists()


def test_the_private_manifest_is_only_linked_where_the_overlay_has_one_and_a_stale_link_goes(tmp_path: Path):
    home = make_home(tmp_path)
    tree = make_tree(tmp_path)
    overlay = make_overlay(tmp_path)
    assert run(home, "install", tree=tree, HERMES_PRIVATE_ROOT=str(overlay.parent)).returncode == 0
    assert not (staging_of(home) / "plugin-data").exists()
    manifest = overlay / "external-plugins.json"
    write_json(manifest, pinned_manifest("own-pkg"))
    assert run(home, "install", tree=tree, HERMES_PRIVATE_ROOT=str(overlay.parent)).returncode == 0
    link = staging_of(home) / "plugin-data" / "external-plugins" / "local.json"
    assert link.is_symlink()
    manifest.unlink()
    assert run(home, "install", tree=tree, HERMES_PRIVATE_ROOT=str(overlay.parent)).returncode == 0
    assert not link.is_symlink()


def test_a_dry_run_says_it_would_link_the_private_manifest_and_makes_nothing(tmp_path: Path):
    home = make_home(tmp_path)
    tree = make_tree(tmp_path)
    overlay = make_overlay(tmp_path)
    write_json(overlay / "external-plugins.json", pinned_manifest("own-pkg"))
    done = run(home, "install", "--dry-run", tree=tree, HERMES_PRIVATE_ROOT=str(overlay.parent))
    assert done.returncode == 0, done.stderr
    link = staging_of(home) / "plugin-data" / "external-plugins" / "local.json"
    assert f"would link {link} -> {overlay / 'external-plugins.json'}" in done.stdout
    assert sorted(p.name for p in home.iterdir()) == ["bin"]


def test_an_installed_package_directory_is_left_alone_by_the_links_and_the_pruning(tmp_path: Path):
    home = make_home(tmp_path)
    tree = tree_enabling(tmp_path, "pkg-one")
    assert run(home, "install", tree=tree).returncode == 0
    plugins = staging_of(home) / "plugins"
    package = plugins / "pkg-one"
    write(package / "plugin.yaml", "name: pkg-one\n")
    (package / "stale").symlink_to(tree / "plugins" / "gone")
    write(plugins / ".install-metadata.json", "{}")
    done = run(home, "install", tree=tree)
    assert done.returncode == 0, done.stderr
    assert "WARN" not in done.stderr and "pruned" not in done.stdout
    assert package.is_dir() and not package.is_symlink() and (package / "plugin.yaml").read_text() == "name: pkg-one\n"
    assert (package / "stale").is_symlink() and (plugins / ".install-metadata.json").is_file()


def test_a_broken_configuration_is_reported_and_installs_no_package(tmp_path: Path):
    home = make_home(tmp_path)
    tree = tree_enabling(tmp_path, "pkg-one")
    write(tree / "agents" / "alpha" / "config.example.yaml", "plugins: [unclosed\n")
    done = run(home, "install", tree=tree)
    assert done.returncode == 1 and "none installed" in done.stderr
    assert installer_calls(home) == []


def overlay_enabling(tmp_path: Path, *names: str) -> Path:
    """An overlay whose real ``alpha`` configuration enables the plugins named (it wins over the tree's example)."""
    overlay = make_overlay(tmp_path)
    write(overlay / "agents" / "alpha" / "config.yaml", enabling(*names))
    return overlay


def test_a_linked_plugins_directory_stops_the_installer_and_every_agent_home(tmp_path: Path):
    """alpha enables a package and beta is bare: neither gets a home whose `plugins` would follow the link."""
    home = make_home(tmp_path)
    tree = tree_enabling(tmp_path, "pkg-one")
    live_plugins = home / "live-plugins"
    live_plugins.mkdir()
    staging_of(home).mkdir()
    (staging_of(home) / "plugins").symlink_to(live_plugins)
    done = run(home, "install", tree=tree)
    assert done.returncode == 1
    assert "is a link, not a directory" in done.stderr and "is not a real directory" in done.stderr
    assert "no agent home is seeded in this run" in done.stderr
    assert installer_calls(home) == []
    assert list(live_plugins.iterdir()) == [] and (staging_of(home) / "plugins").is_symlink()
    assert list((staging_of(home) / "profiles").iterdir()) == []
    assert "[agent " not in done.stdout


def test_a_linked_plugins_directory_leaves_an_existing_home_as_it_is(tmp_path: Path):
    home = make_home(tmp_path)
    tree = make_tree(tmp_path)
    assert run(home, "install", tree=tree).returncode == 0
    staging = staging_of(home)
    soul = staging / "profiles" / "alpha" / "SOUL.md"
    soul.unlink()
    live_plugins = home / "live-plugins"
    live_plugins.mkdir()
    shutil.rmtree(staging / "plugins")
    (staging / "plugins").symlink_to(live_plugins)
    done = run(home, "install", tree=tree)
    assert done.returncode == 1 and "no agent home is seeded in this run" in done.stderr
    assert not soul.exists() and list(live_plugins.iterdir()) == []


@pytest.mark.parametrize("fails", ["mkdir", "ln"])
def test_a_failed_mkdir_or_link_for_the_private_manifest_stops_the_installer(tmp_path: Path, fails: str):
    """The check runs in an `if`, where `set -e` is off: the failure must not be read as success."""
    home = make_home(tmp_path)
    tree = make_tree(tmp_path)
    overlay = overlay_enabling(tmp_path, "pkg-one")
    write_json(overlay / "external-plugins.json", pinned_manifest("own-pkg"))
    target = "plugin-data" if fails == "mkdir" else "local.json"
    stub(home / "bin" / fails, f'#!/bin/sh\ncase "$*" in *{target}*) exit 1 ;; esac\nexec /bin/{fails} "$@"\n')
    done = run(home, "install", tree=tree, HERMES_PRIVATE_ROOT=str(overlay.parent))
    assert done.returncode == 1
    assert ("cannot create" if fails == "mkdir" else "cannot link") in done.stderr and target in done.stderr
    assert installer_calls(home) == []
    assert not (staging_of(home) / "plugin-data" / "external-plugins" / "local.json").is_symlink()


def test_a_manifest_directory_that_is_a_file_stops_the_installer(tmp_path: Path):
    home = make_home(tmp_path)
    tree = make_tree(tmp_path)
    overlay = overlay_enabling(tmp_path, "pkg-one")
    write_json(overlay / "external-plugins.json", pinned_manifest("own-pkg"))
    write(staging_of(home) / "plugin-data", "in the way")
    done = run(home, "install", tree=tree, HERMES_PRIVATE_ROOT=str(overlay.parent))
    assert done.returncode == 1 and "is a link or not a directory" in done.stderr
    assert installer_calls(home) == [] and (staging_of(home) / "plugin-data").read_text() == "in the way"


def test_a_link_that_is_reported_made_but_is_not_there_is_caught_by_the_read_back(tmp_path: Path):
    """Whatever the step reports, the installer runs only on a disk that holds the private manifest's link."""
    home = make_home(tmp_path)
    tree = make_tree(tmp_path)
    overlay = overlay_enabling(tmp_path, "pkg-one")
    write_json(overlay / "external-plugins.json", pinned_manifest("own-pkg"))
    stub(home / "bin" / "ln", '#!/bin/sh\ncase "$*" in *local.json*) exit 0 ;; esac\nexec /bin/ln "$@"\n')
    done = run(home, "install", tree=tree, HERMES_PRIVATE_ROOT=str(overlay.parent))
    assert done.returncode == 1 and "(it could not be made)" in done.stderr
    assert installer_calls(home) == []


@pytest.mark.parametrize("linked", ["plugin-data", "plugin-data/external-plugins"])
def test_a_linked_private_manifest_directory_stops_the_installer_and_is_never_walked(tmp_path: Path, linked: str):
    home = make_home(tmp_path)
    tree = make_tree(tmp_path)
    overlay = overlay_enabling(tmp_path, "pkg-one")
    stale = overlay / "gone.json"
    elsewhere = home / "elsewhere"
    (elsewhere / "external-plugins").mkdir(parents=True)
    (elsewhere / "external-plugins" / "local.json").symlink_to(stale)
    path = staging_of(home) / linked
    path.parent.mkdir(parents=True)
    path.symlink_to(elsewhere if linked == "plugin-data" else elsewhere / "external-plugins")
    for manifest in (True, False):
        if manifest:
            write_json(overlay / "external-plugins.json", pinned_manifest("own-pkg"))
        done = run(home, "install", tree=tree, HERMES_PRIVATE_ROOT=str(overlay.parent))
        assert done.returncode == 1 and "is a link or not a directory" in done.stderr
        assert installer_calls(home) == []
        assert path.is_symlink() and (elsewhere / "external-plugins" / "local.json").is_symlink()
        assert [p.name for p in (elsewhere / "external-plugins").iterdir()] == ["local.json"]
        (overlay / "external-plugins.json").unlink(missing_ok=True)


def test_a_private_manifest_link_left_by_another_tree_is_repointed_and_the_install_goes_on(tmp_path: Path):
    """A run from another tree (another overlay checkout) left the link pointing there, as it leaves every link."""
    home = make_home(tmp_path)
    tree = make_tree(tmp_path)
    overlay = overlay_enabling(tmp_path, "pkg-one")
    manifest = overlay / "external-plugins.json"
    write_json(manifest, pinned_manifest("own-pkg"))
    other = write(home / "other-overlay" / "external-plugins.json", "{}")
    link = staging_of(home) / "plugin-data" / "external-plugins" / "local.json"
    link.parent.mkdir(parents=True)
    link.symlink_to(other)
    dry = run(home, "install", "--dry-run", tree=tree, HERMES_PRIVATE_ROOT=str(overlay.parent))
    assert dry.returncode == 0, dry.stderr
    assert f"would link {link} -> {manifest}" in dry.stdout and os.readlink(link) == str(other)
    done = run(home, "install", tree=tree, HERMES_PRIVATE_ROOT=str(overlay.parent))
    assert done.returncode == 0, done.stderr
    assert os.readlink(link) == str(manifest) and other.read_text() == "{}"
    assert installer_calls(home) == [install_call(home, "pkg-one")]


def test_a_private_manifest_link_goes_when_the_overlay_has_no_manifest(tmp_path: Path):
    home = make_home(tmp_path)
    tree = make_tree(tmp_path)
    overlay = overlay_enabling(tmp_path, "pkg-one")
    other = write(home / "other-overlay" / "external-plugins.json", "{}")
    link = staging_of(home) / "plugin-data" / "external-plugins" / "local.json"
    link.parent.mkdir(parents=True)
    link.symlink_to(other)
    dry = run(home, "install", "--dry-run", tree=tree, HERMES_PRIVATE_ROOT=str(overlay.parent))
    assert dry.returncode == 0, dry.stderr
    assert f"would remove {link}" in dry.stdout and link.is_symlink()
    done = run(home, "install", tree=tree, HERMES_PRIVATE_ROOT=str(overlay.parent))
    assert done.returncode == 0, done.stderr
    assert not link.is_symlink() and not link.exists() and other.read_text() == "{}"
    assert installer_calls(home) == [install_call(home, "pkg-one")]


@pytest.mark.parametrize("overlay_has_manifest", [True, False])
def test_a_real_private_manifest_file_refuses_the_install_and_is_kept(tmp_path: Path, overlay_has_manifest: bool):
    home = make_home(tmp_path)
    tree = make_tree(tmp_path)
    overlay = overlay_enabling(tmp_path, "pkg-one")
    if overlay_has_manifest:
        write_json(overlay / "external-plugins.json", pinned_manifest("own-pkg"))
    local = write(staging_of(home) / "plugin-data" / "external-plugins" / "local.json", '{"mine": {}}')
    done = run(home, "install", tree=tree, HERMES_PRIVATE_ROOT=str(overlay.parent))
    assert done.returncode == 1 and "no third-party package is installed" in done.stderr
    assert installer_calls(home) == [] and local.read_text() == '{"mine": {}}' and not local.is_symlink()


def test_a_link_to_the_overlay_manifest_that_is_already_there_is_accepted(tmp_path: Path):
    home = make_home(tmp_path)
    tree = make_tree(tmp_path)
    overlay = overlay_enabling(tmp_path, "pkg-one")
    write_json(overlay / "external-plugins.json", pinned_manifest("own-pkg"))
    for _ in range(2):
        done = run(home, "install", tree=tree, HERMES_PRIVATE_ROOT=str(overlay.parent))
        assert done.returncode == 0, done.stderr
    assert len(installer_calls(home)) == 2


def test_a_package_the_live_checkout_pins_differently_is_not_installed_and_its_agents_wait(tmp_path: Path):
    home = make_home(tmp_path)
    tree = make_tree(tmp_path)
    overlay = overlay_enabling(tmp_path, "pkg-one", "pkg-two")
    write(overlay / "agents" / "extra" / "config.yaml", enabling("pkg-three"))
    live = json.loads((home / "bin" / "external-plugins.json").read_text())
    live["pkg-two"]["commit"] = "b" * 40
    write_json(home / "bin" / "external-plugins.json", live)
    done = run(home, "install", tree=tree, HERMES_PRIVATE_ROOT=str(overlay.parent))
    assert done.returncode == 1
    assert "this tree pins another for: pkg-two (merge the pin first; not installed)" in done.stderr
    assert installer_calls(home) == [install_call(home, "pkg-one", "pkg-three")]
    staging = staging_of(home)
    assert (staging / "plugins" / "pkg-one").is_dir() and not (staging / "plugins" / "pkg-two").exists()
    assert not (staging / "profiles" / "alpha").exists() and (staging / "profiles" / "extra" / "config.yaml").is_file()


def test_a_tracked_package_the_live_manifest_lacks_counts_as_another_pin(tmp_path: Path):
    home = make_home(tmp_path)
    tree = tree_enabling(tmp_path, "pkg-one")
    live = json.loads((home / "bin" / "external-plugins.json").read_text())
    del live["pkg-one"]
    write_json(home / "bin" / "external-plugins.json", live)
    done = run(home, "install", tree=tree)
    assert done.returncode == 1 and "this tree pins another for: pkg-one" in done.stderr
    assert installer_calls(home) == []


def test_a_dry_run_names_the_differing_pins_too(tmp_path: Path):
    home = make_home(tmp_path)
    tree = tree_enabling(tmp_path, "pkg-one", "pkg-two")
    live = json.loads((home / "bin" / "external-plugins.json").read_text())
    live["pkg-one"]["commit"] = "b" * 40
    write_json(home / "bin" / "external-plugins.json", live)
    done = run(home, "install", "--dry-run", tree=tree)
    assert "this tree pins another for: pkg-one" in done.stderr
    assert f"install pkg-two" in done.stdout and installer_calls(home) == []


# --- the job ---------------------------------------------------------------------------------------


def test_start_needs_an_install(home: Path):
    done = run(home, "start")
    assert done.returncode == 1 and "run install first" in done.stderr
    assert calls(home) == []


def test_start_stop_and_uninstall_name_only_the_staging_label(home: Path):
    assert run(home, "install").returncode == 0
    domain, target = f"gui/{os.getuid()}", f"gui/{os.getuid()}/{LABEL}"
    plist = home / "Library" / "LaunchAgents" / f"{LABEL}.plist"
    (home / "launchctl.log").unlink()

    done = run(home, "start")
    assert done.returncode == 0 and f"started {LABEL} (pid 4242" in done.stdout
    assert calls(home) == [f"launchctl print {target}", f"launchctl enable {target}", f"launchctl bootstrap {domain} {plist}", "launchctl list"]
    assert run(home, "start").stdout.strip() == f"{LABEL} is already running (pid 4242)"
    assert not any(call.startswith("launchctl bootstrap") for call in calls(home)[4:])

    (home / "launchctl.log").unlink()
    assert run(home, "stop").returncode == 0
    assert calls(home) == [f"launchctl print {target}", f"launchctl bootout {target}", f"launchctl print {target}", f"launchctl disable {target}"]
    (home / "launchctl.log").unlink()
    assert "is not loaded" in run(home, "stop").stdout
    assert calls(home) == [f"launchctl print {target}", f"launchctl disable {target}"]

    assert run(home, "start").returncode == 0
    (home / "launchctl.log").unlink()
    done = run(home, "uninstall")
    assert done.returncode == 0 and not plist.exists() and staging_of(home).is_dir()
    assert calls(home) == [f"launchctl print {target}", f"launchctl bootout {target}", f"launchctl print {target}", f"launchctl enable {target}"]
    assert f"rm -rf {staging_of(home)}" in done.stdout
    assert sleeps(home) == []


def test_stop_returns_once_launchd_has_let_the_job_go_so_a_start_right_after_loads_it(home: Path):
    """bootout returns while the gateway may still be stopping; a start in that window found the job
    loaded and started nothing."""
    assert run(home, "install").returncode == 0
    assert run(home, "start").returncode == 0
    write(home / "bootout-lag", "2")
    done = run(home, "stop")
    assert done.returncode == 0, done.stderr
    assert sleeps(home) == ["sleep 1", "sleep 1"] and f"unloaded {LABEL}" in done.stdout
    (home / "launchctl.log").unlink()
    done = run(home, "start")
    assert done.returncode == 0 and f"started {LABEL} (pid 4242" in done.stdout
    assert any(call.startswith("launchctl bootstrap") for call in calls(home))


def test_stop_and_uninstall_give_up_when_the_job_stays_loaded(home: Path):
    assert run(home, "install").returncode == 0
    assert run(home, "start").returncode == 0
    write(home / "bootout-lag", "100")
    for command in ("stop", "uninstall"):
        (home / "sleep.log").unlink(missing_ok=True)
        done = run(home, command, STAGING_STOP_WAIT="3")
        assert done.returncode == 1 and f"{LABEL} is still loaded after 3s" in done.stderr
        assert len(sleeps(home)) == 3
    assert (home / "Library" / "LaunchAgents" / f"{LABEL}.plist").exists()


def test_start_fails_while_no_gateway_process_runs(home: Path):
    assert run(home, "install").returncode == 0
    write(home / "no-process", "")
    done = run(home, "start", STAGING_START_WAIT="2")
    assert done.returncode == 1 and len(sleeps(home)) == 2
    assert f"{LABEL} is loaded but its gateway is not running (last exit 78)" in done.stderr
    done = run(home, "start", STAGING_START_WAIT="0")  # loaded already, still no process
    assert done.returncode == 1 and "is loaded but its gateway is not running" in done.stderr
    assert "already running" not in done.stdout


@pytest.mark.parametrize("name", ["STAGING_STOP_WAIT", "STAGING_START_WAIT"])
def test_the_waits_are_whole_seconds(home: Path, name: str):
    done = run(home, "status", **{name: "1.5"})
    assert done.returncode == 1 and "must be whole seconds" in done.stderr


def test_no_launchctl_call_or_message_names_the_live_gateway(home: Path):
    outputs = [run(home, "install")]
    for command in ("start", "status", "stop", "uninstall"):
        outputs.append(run(home, command))
    text = "\n".join([*calls(home), *(o.stdout + o.stderr for o in outputs)])
    assert "multiplex" not in text.replace("multiplex_profiles", "")
    for line in calls(home):
        assert line.startswith("launchctl list") or f"/{LABEL}" in line or line.endswith(f"{LABEL}.plist"), line


def pid_record(pid: int) -> str:
    return json.dumps({"pid": pid, "kind": "hermes-gateway", "argv": ["hermes", "gateway", "run", "--sessions-only"]})


def test_status_reads_the_job_the_gateways_own_files_and_the_port(home: Path):
    assert run(home, "install").returncode == 0
    staging = staging_of(home)
    assert run(home, "status").returncode == 3  # installed, not loaded, nothing running
    assert run(home, "start").returncode == 0
    write(staging / "gateway.pid", pid_record(os.getpid()))
    write(staging / "gateway_state.json", json.dumps({"gateway_state": "running", "pid": 1}))
    write(home / "lsof.out", f"p{os.getpid()}\nf12\n")
    done = run(home, "status")
    assert done.returncode == 0, done.stdout
    assert f"{LABEL} loaded (pid 4242, last exit 0)" in done.stdout  # not the decoy whose label merely contains it
    assert f"pid {os.getpid()} alive" in done.stdout and "running (gateway_state.json)" in done.stdout
    assert "port 9220 is served by the gateway" in done.stdout


def test_status_tells_a_dead_pid_and_a_stranger_on_the_port(home: Path):
    assert run(home, "install").returncode == 0
    assert run(home, "start").returncode == 0
    staging = staging_of(home)
    dead = subprocess.Popen(["true"])
    dead.wait()
    write(staging / "gateway.pid", pid_record(dead.pid))
    write(home / "lsof.out", "p1\n")
    done = run(home, "status")
    assert done.returncode == 3
    assert f"names {dead.pid}, which is not running" in done.stdout
    assert "port 9220 is held by pid 1, not the staging gateway" in done.stdout


# --- the launcher ----------------------------------------------------------------------------------


def launcher_env(home: Path, **extra: str) -> dict[str, str]:
    return {"HOME": str(home), "PATH": f"{home / 'bin'}:/usr/bin:/bin", **extra}


def run_launcher(tree: Path, home: Path, **extra: str) -> subprocess.CompletedProcess:
    return subprocess.run([str(tree / PROGRAM)], env=launcher_env(home, **extra), capture_output=True, text=True)


def test_the_launcher_exports_the_staging_home_and_lock_dir_and_starts_a_sessions_only_gateway(tmp_path: Path):
    home = make_home(tmp_path)
    tree = make_tree(tmp_path)
    staging = home / ".hermes-staging"
    staging.mkdir()
    done = run_launcher(tree, home, STAGING_HOME=str(staging), HERMES_AGENT_DIR=str(tmp_path / "runtime"))
    assert done.returncode == 0, done.stderr
    call = dict(line.split("=", 1) for line in (home / "gateway-call").read_text().splitlines())
    assert call["HERMES_HOME"] == str(staging) and call["LOCK"] == str(staging / "gateway-locks")
    assert call["SUPERVISED"] == "1"
    assert call["ARGS"] == f"run gateway -- {tmp_path / 'runtime'}/.hermes/bin/hermes gateway run --sessions-only --external-supervisor"
    assert (staging / "gateway-locks").is_dir()
    assert not (home / ".hermes").exists()


def test_the_launcher_defaults_to_the_staging_directory_of_home(tmp_path: Path):
    home = make_home(tmp_path)
    tree = make_tree(tmp_path)
    (home / ".hermes-staging").mkdir()
    assert run_launcher(tree, home).returncode == 0
    assert f"HERMES_HOME={home / '.hermes-staging'}" in (home / "gateway-call").read_text()


@pytest.mark.parametrize("where", [".hermes", ".hermes/staging", "."])
def test_the_launcher_refuses_the_live_home_inside_it_and_around_it(tmp_path: Path, where: str):
    home = make_home(tmp_path)
    tree = make_tree(tmp_path)
    (home / ".hermes" / "staging").mkdir(parents=True)
    done = run_launcher(tree, home, STAGING_HOME=str(home / where) if where != "." else str(home))
    assert done.returncode == 78 and "refusing" in done.stderr
    assert not (home / "gateway-call").exists()


def test_the_launcher_refuses_a_root_that_was_never_installed(tmp_path: Path):
    home = make_home(tmp_path)
    tree = make_tree(tmp_path)
    done = run_launcher(tree, home, STAGING_HOME=str(home / "never-made"))
    assert done.returncode == 78 and "run scripts/staging-root.sh install" in done.stderr
    assert not (home / "never-made").exists() and not (home / "gateway-call").exists()
