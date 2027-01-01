"""external-plugins.py: manifest shape, OpenCode version agreement, status computation."""

from __future__ import annotations

import importlib.util
import json
import os
import re
import subprocess
import sys
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parents[1] / "external-plugins.py"
SPEC = importlib.util.spec_from_file_location("external_plugins", SCRIPT)
ep = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(ep)

OPENCODE_CONFIG = Path(__file__).resolve().parents[3] / "opencode" / "opencode.jsonc"
MANIFEST = ep.load_manifest()
PIN = "a" * 40


def _entry(commit: str = PIN) -> dict:
    return {"repo": "o/n", "version": "1.2.3", "commit": commit}


def _write_metadata(home: Path, data: dict) -> None:
    (home / "plugins").mkdir(parents=True, exist_ok=True)
    (home / "plugins" / ep.METADATA_FILE).write_text(json.dumps(data), encoding="utf-8")


@pytest.mark.parametrize("name", sorted(MANIFEST))
def test_manifest_entry_shape(name):
    entry = MANIFEST[name]
    assert re.fullmatch(r"[0-9a-f]{40}", entry["commit"])
    assert re.fullmatch(r"\d+\.\d+\.\d+", entry["version"])
    assert re.fullmatch(r"[^/\s]+/[^/\s]+", entry["repo"])
    if "npm" in entry:
        assert entry["npm"].startswith("@")


@pytest.mark.parametrize("name", [n for n, e in sorted(MANIFEST.items()) if "npm" in e])
def test_opencode_loads_the_pinned_release(name):
    entry = MANIFEST[name]
    text = OPENCODE_CONFIG.read_text(encoding="utf-8")
    found = re.findall(re.escape(entry["npm"]) + r"@([0-9][^\s\"']*)", text)
    assert found and set(found) == {entry["version"]}


def test_status_ok_missing_unpinned_differs():
    entry = _entry()
    good = {"pinned": True, "revision": PIN}
    assert ep.compute_status(entry, good, PIN) == "ok"
    assert ep.compute_status(entry, good, None) == "missing"
    assert ep.compute_status(entry, {"revision": PIN}, PIN) == "unpinned"
    assert ep.compute_status(entry, None, PIN) == "unpinned"
    other = "b" * 40
    assert ep.compute_status(entry, {"pinned": True, "revision": other}, other) == (
        "differs (installed bbbbbbb, pinned aaaaaaa)"
    )
    assert ep.compute_status(entry, good, other).startswith("differs (installed bbbbbbb")


def test_collect_status_reads_metadata_with_injected_head(tmp_path):
    manifest = {"one": _entry(), "two": _entry(), "three": _entry()}
    _write_metadata(tmp_path, {"one": {"pinned": True, "revision": PIN}, "two": {"pinned": True, "revision": PIN}})
    heads = {"one": PIN, "two": "c" * 40}
    result = ep.collect_status(manifest, tmp_path, lambda d: heads.get(d.name))
    assert result["one"] == "ok"
    assert result["two"].startswith("differs")
    assert result["three"] == "missing"


def _subdir_status(home: Path, record, *, installed: bool) -> str:
    manifest = {"sub-plugin": {**_entry(), "subdir": "plugins/x"}}
    if record is not None:
        _write_metadata(home, {"sub-plugin": record})
    if installed:
        (home / "plugins" / "sub-plugin").mkdir(parents=True)
    return ep.collect_status(manifest, home, lambda d: None)["sub-plugin"]


def test_subdir_plugin_is_ok_from_its_pinned_record(tmp_path):
    assert _subdir_status(tmp_path, {"pinned": True, "revision": PIN}, installed=True) == "ok"


def test_subdir_plugin_at_another_revision_differs(tmp_path):
    status = _subdir_status(tmp_path, {"pinned": True, "revision": "b" * 40}, installed=True)
    assert status == "differs (installed bbbbbbb, pinned aaaaaaa)"


def test_subdir_plugin_without_a_directory_is_missing(tmp_path):
    assert _subdir_status(tmp_path, {"pinned": True, "revision": PIN}, installed=False) == "missing"


@pytest.mark.parametrize("record", [None, {"revision": PIN}, {"pinned": True}])
def test_subdir_plugin_without_a_pinned_revision_is_unpinned(tmp_path, record):
    assert _subdir_status(tmp_path, record, installed=True) == "unpinned"


def test_live_checkout_check_false_under_temp_dir(tmp_path):
    script = tmp_path / "hermes" / "scripts" / "external-plugins.py"
    script.parent.mkdir(parents=True)
    script.touch()
    assert ep.is_live_checkout(script) is False
    assert ep.is_live_checkout(script, live=tmp_path / "hermes") is True


VALIDATOR_SPEC = importlib.util.spec_from_file_location(
    "external_plugins_validator", Path(__file__).resolve().parents[1] / "validate-profile-skills.py")
validator = importlib.util.module_from_spec(VALIDATOR_SPEC)
VALIDATOR_SPEC.loader.exec_module(validator)
team_ownership = validator.team_ownership


def test_a_plugin_is_enabled_only_with_the_guard_it_requires(tmp_path):
    required = {(name, needed) for name, entry in MANIFEST.items() for needed in entry.get("requires", ())}
    assert ("git-tools", "git-tools-guard") in required
    assert ("signal-tools", "signal-tools-guard") in required
    assert ("github-tools", "github-tools-guard") in required
    assert ("telegram-tools", "telegram-tools-guard") in required
    assert ("discord-tools", "discord-tools-guard") in required
    assert ("whatsapp-tools", "whatsapp-tools-guard") in required
    assert ("cloudflare-tools", "cloudflare-tools-guard") in required
    assert ("x-tools", "x-tools-guard") in required
    assert ("google-tools", "google-tools-guard") in required
    assert ("substack-tools", "substack-tools-guard") in required
    assert ("writing-tools", "writing-tools-guard") in required
    assert ("opencode-tools", "opencode-tools-guard") in required
    config = tmp_path / "config.yaml"
    base = ("skills:\n  create_dir: skills/learned\nplugins:\n  enabled:\n  - skill-topology\n"
            "  - keystow-interactive\n")
    named = "  entries:\n    github-tools:\n      settings:\n        require_plugins:\n        - github-tools-guard\n"
    config.write_text(base + "  - github-tools\n" + named, encoding="utf-8")
    errors: list[str] = []
    team_ownership.check_guards(validator.load_yaml(config), MANIFEST, config, errors)
    assert errors == [f"github-tools is enabled without github-tools-guard: {config}"]
    config.write_text(base + "  - github-tools\n  - github-tools-guard\n" + named, encoding="utf-8")
    errors = []
    team_ownership.check_guards(validator.load_yaml(config), MANIFEST, config, errors)
    assert errors == []


def test_a_plugin_names_its_guard_in_the_setting_that_requires_it(tmp_path):
    assert MANIFEST["git-tools"]["requires_setting"] == "require_plugins"
    assert MANIFEST["github-tools"]["requires_setting"] == "require_plugins"
    assert MANIFEST["signal-tools"]["requires_setting"] == "require_plugins"
    assert MANIFEST["telegram-tools"]["requires_setting"] == "require_plugins"
    assert MANIFEST["discord-tools"]["requires_setting"] == "require_plugins"
    assert MANIFEST["whatsapp-tools"]["requires_setting"] == "require_plugins"
    assert MANIFEST["cloudflare-tools"]["requires_setting"] == "require_plugins"
    assert MANIFEST["x-tools"]["requires_setting"] == "require_plugins"
    assert MANIFEST["google-tools"]["requires_setting"] == "require_plugins"
    assert MANIFEST["substack-tools"]["requires_setting"] == "require_plugins"
    assert MANIFEST["opencode-tools"]["requires_setting"] == "require_plugins"
    config = tmp_path / "config.yaml"
    base = ("skills:\n  create_dir: skills/learned\nplugins:\n  enabled:\n  - skill-topology\n"
            "  - keystow-interactive\n  - telegram-tools\n  - telegram-tools-guard\n")
    config.write_text(base, encoding="utf-8")
    errors: list[str] = []
    team_ownership.check_guards(validator.load_yaml(config), MANIFEST, config, errors)
    assert errors == [f"telegram-tools does not name telegram-tools-guard in require_plugins: {config}"]
    config.write_text(base + "  entries:\n    telegram-tools:\n      settings:\n        require_plugins:\n"
                      "        - telegram-tools-guard\n", encoding="utf-8")
    errors = []
    team_ownership.check_guards(validator.load_yaml(config), MANIFEST, config, errors)
    assert errors == []


def _write_local(home: Path, data) -> None:
    path = home / ep.LOCAL_MANIFEST
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(data if isinstance(data, str) else json.dumps(data), encoding="utf-8")


def test_private_manifest_is_merged(tmp_path):
    _write_local(tmp_path, {"example-provider": _entry()})
    merged = ep.load_merged_manifest(tmp_path)
    assert set(merged) == set(MANIFEST) | {"example-provider"}


def test_missing_private_manifest_is_fine(tmp_path):
    assert ep.load_merged_manifest(tmp_path) == MANIFEST


def test_a_name_in_both_manifests_is_refused(tmp_path):
    _write_local(tmp_path, {next(iter(MANIFEST)): _entry()})
    with pytest.raises(ep.ManifestError, match="both"):
        ep.load_merged_manifest(tmp_path)


def test_invalid_private_manifest_is_refused(tmp_path):
    _write_local(tmp_path, {"example-provider": {"repo": "o/n"}})
    with pytest.raises(ep.ManifestError):
        ep.load_merged_manifest(tmp_path)
    _write_local(tmp_path, "not json")
    with pytest.raises(ValueError):
        ep.load_merged_manifest(tmp_path)


def test_main_exits_1_on_a_collision(tmp_path, capsys):
    _write_local(tmp_path, {next(iter(MANIFEST)): _entry()})
    assert ep.main(["--hermes-home", str(tmp_path), "status"]) == 1
    assert "both" in capsys.readouterr().err


@pytest.mark.parametrize("subdir", ["plugins/x", "x"])
def test_subdir_accepts_a_relative_path(subdir):
    ep.validate_manifest({"one": {**_entry(), "subdir": subdir}})


@pytest.mark.parametrize("subdir", ["", "/abs", "../up", "a/../b", "a//b", ".", 3])
def test_subdir_refuses_an_unsafe_path(subdir):
    with pytest.raises(ep.ManifestError):
        ep.validate_manifest({"one": {**_entry(), "subdir": subdir}})


def test_install_command_names_the_subdir_only_when_set():
    plain = ep.install_command(_entry())
    assert plain[:4] == ["hermes", "plugins", "install", "o/n"]
    nested = ep.install_command({**_entry(), "subdir": "plugins/x"})
    assert nested[:4] == ["hermes", "plugins", "install", "o/n#plugins/x"]
    assert nested[4:6] == ["--ref", PIN]


def test_install_replaces_an_enabled_plugin_and_never_asks(tmp_path, monkeypatch):
    """The runtime refuses --no-deps for a plugin a profile enables, and asks its questions only on a terminal."""
    calls = []

    def fake_run(argv, **kwargs):
        calls.append((argv, kwargs))
        _write_metadata(tmp_path, {"sub-plugin": {"pinned": True, "revision": PIN}})
        return ep.subprocess.CompletedProcess(argv, 0)

    _write_metadata(tmp_path, {"sub-plugin": {"pinned": True, "revision": "b" * 40}})
    (tmp_path / "plugins" / "sub-plugin").mkdir()
    monkeypatch.setattr(ep, "is_live_checkout", lambda script: True)
    monkeypatch.setattr(ep.subprocess, "run", fake_run)
    manifest = {"sub-plugin": {**_entry(), "subdir": "plugins/x"}}
    assert ep.cmd_install(manifest, tmp_path, []) == 0
    [(argv, kwargs)] = calls
    assert argv[4:] == ["--ref", PIN, "--force", "--no-enable"]
    assert kwargs["stdin"] is ep.subprocess.DEVNULL
    assert kwargs["env"]["HERMES_HOME"] == str(tmp_path)


INSTALL_DRIVER = """
import importlib.util, json, sys
from pathlib import Path
spec = importlib.util.spec_from_file_location("external_plugins", sys.argv[1])
ep = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ep)
ep.is_live_checkout = lambda script: True
sys.exit(ep.cmd_install(json.loads(sys.argv[2]), Path(sys.argv[3]), []))
"""


def test_install_output_keeps_its_order_through_a_pipe(tmp_path):
    """The installer writes to the same pipe itself, so a line still in Python's buffer would come after it."""
    fake = tmp_path / "bin" / "hermes"
    fake.parent.mkdir()
    fake.write_text('#!/bin/sh\necho "installer: $*"\n[ "$3" != o/one ] || exit 3\n', encoding="utf-8")
    fake.chmod(0o755)
    env = {**os.environ, "PATH": f"{fake.parent}{os.pathsep}{os.environ['PATH']}"}
    env.pop("PYTHONUNBUFFERED", None)
    manifest = {name: {**_entry(), "repo": f"o/{name}"} for name in ("one", "two")}
    done = subprocess.run(
        [sys.executable, "-c", INSTALL_DRIVER, str(SCRIPT), json.dumps(manifest), str(tmp_path / "home")],
        env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, timeout=60,
    )
    assert done.stdout.splitlines() == [
        "one: missing; installing",
        f"installer: plugins install o/one --ref {PIN} --force --no-enable",
        "one: hermes plugins install exited 3",
        "two: missing; installing",
        f"installer: plugins install o/two --ref {PIN} --force --no-enable",
        "one: missing",
        "two: missing",
    ]
    assert done.returncode == 1


def test_requires_setting_must_be_a_setting_name():
    with pytest.raises(ep.ManifestError):
        ep.validate_manifest({"one": {**_entry(), "requires_setting": ["require_plugins"]}})


def test_the_skills_a_pin_lists_are_known_to_the_validator():
    errors: list[str] = []
    validator.validate_plugin_skills(errors)
    assert not [e for e in errors if any(f"{name}:" in e for name in ("signal-tools", "telegram-tools", "discord-tools",
                                                                         "whatsapp-tools", "cloudflare-tools",
                                                                         "x-tools", "google-tools",
                                                                         "substack-tools",
                                                                         "opencode-tools"))]
