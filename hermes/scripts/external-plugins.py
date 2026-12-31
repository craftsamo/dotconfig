#!/usr/bin/env python3
"""external-plugins — pin and install the third-party Hermes plugins the runtime fetches itself.

``external-plugins.json`` lists each third-party plugin by name with its GitHub ``repo``, the
released ``version``, the full ``commit`` that release was cut at, the ``skills`` it ships (the
profile validator accepts a ``skill_view`` naming them), the dotconfig plugins it ``requires``
(the validator refuses a profile that enables it without them), the package setting that refuses
its writes while one of them is not loaded (``requires_setting``; the validator refuses a profile
that does not name them there) and, when OpenCode loads the same
release from npm, the ``npm`` package. A plugin that lives in a subdirectory of its repository names
it in ``subdir`` (a relative path, no ``..``); the install identifier is then ``<repo>#<subdir>``.
install.sh cannot link these: their source is not in this
repository, so the runtime's own installer clones them at the pinned commit into
``<HERMES_HOME>/plugins/<name>`` (keeping ``.git``) and records the pin under the plugin's name in
``<HERMES_HOME>/plugins/.install-metadata.json``.

Besides the tracked manifest, an optional private manifest of the same schema is read from
``<HERMES_HOME>/plugin-data/external-plugins/local.json`` (the private overlay links it there) and
merged in. A missing file is fine, an invalid one is an error, and a name in both manifests is an
error.

  * ``status``  — print one line per plugin: ``ok``, ``missing``, ``unpinned`` (the metadata holds
    no pinned revision) or ``differs (installed <short>, pinned <short>)``; exit 0 only when all
    are ok. Read-only. A ``subdir`` plugin has no ``.git``: it is installed when its directory
    exists, and its revision is the metadata record's alone.
  * ``install [name ...]`` — run ``hermes plugins install <repo> --ref <commit> --force --no-enable``
    for every plugin (or the named ones) that is not ok, then re-check. ``--force`` replaces the
    directory and accepts the scan's "caution" verdict (a prebuilt bundle over 1 MB). Never add
    ``--no-deps``: the runtime then refuses to replace a plugin any profile enables. The command gets
    no terminal to ask on, so a release that needs new Python packages is refused, leaving the
    installed one in place, and an offer to install Node packages is declined (a release carries its
    built ``dist/``). Refused (exit 2) unless this script runs from the live checkout, never a task
    worktree.

Both commands take ``--hermes-home`` (default ``$HERMES_HOME`` or ``~/.hermes``). The npm version
must match the pinned ``version`` in ``opencode/opencode.jsonc``: both sides share one account
state, so a test checks it.

Run on ``hermes-python``.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
from pathlib import Path
from typing import Any, Callable, Optional

MANIFEST = Path(__file__).resolve().parent / "external-plugins.json"
METADATA_FILE = ".install-metadata.json"
LIVE_CHECKOUT = Path("~/.config/hermes")
SHORT_SHA = 7
REPO_RE = re.compile(r"^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+$")
COMMIT_RE = re.compile(r"^[0-9a-f]{40}$")
VERSION_RE = re.compile(r"^\d+\.\d+\.\d+$")
NAME_RE = re.compile(r"^[a-z0-9][a-z0-9_-]*$")
REQUIRED_KEYS = ("repo", "version", "commit")
LOCAL_MANIFEST = Path("plugin-data") / "external-plugins" / "local.json"

OK = "ok"
MISSING = "missing"
UNPINNED = "unpinned"
EXIT_NOT_LIVE = 2


class ManifestError(ValueError):
    pass


def validate_manifest(data: Any) -> dict[str, dict[str, Any]]:
    if not isinstance(data, dict) or not data:
        raise ManifestError("manifest must be a non-empty object")
    for name, entry in data.items():
        if not NAME_RE.match(name):
            raise ManifestError(f"{name}: bad plugin name")
        if not isinstance(entry, dict):
            raise ManifestError(f"{name}: entry must be an object")
        for key in REQUIRED_KEYS:
            if not isinstance(entry.get(key), str):
                raise ManifestError(f"{name}: missing {key}")
        if not REPO_RE.match(entry["repo"]):
            raise ManifestError(f"{name}: repo must be owner/name")
        if not VERSION_RE.match(entry["version"]):
            raise ManifestError(f"{name}: version must be N.N.N")
        if not COMMIT_RE.match(entry["commit"]):
            raise ManifestError(f"{name}: commit must be 40 lowercase hex")
        npm = entry.get("npm")
        if npm is not None and not (isinstance(npm, str) and npm.startswith("@")):
            raise ManifestError(f"{name}: npm must be a scoped package name")
        for key in ("skills", "requires"):
            names = entry.get(key, [])
            if not (isinstance(names, list) and all(isinstance(n, str) and NAME_RE.match(n) for n in names)):
                raise ManifestError(f"{name}: {key} must be a list of names")
        setting = entry.get("requires_setting")
        if setting is not None and not (isinstance(setting, str) and NAME_RE.match(setting)):
            raise ManifestError(f"{name}: requires_setting must be a setting name")
        subdir = entry.get("subdir")
        if subdir is not None and not valid_subdir(subdir):
            raise ManifestError(f"{name}: subdir must be a relative path inside the repo")
    return data


def valid_subdir(subdir: Any) -> bool:
    if not isinstance(subdir, str) or not subdir or subdir.startswith("/"):
        return False
    return all(part not in ("", ".", "..") for part in subdir.split("/"))


def load_manifest(path: Path = MANIFEST) -> dict[str, dict[str, Any]]:
    return validate_manifest(json.loads(path.read_text(encoding="utf-8")))


def load_merged_manifest(hermes_home: Path, path: Path = MANIFEST) -> dict[str, dict[str, Any]]:
    """The tracked manifest plus the optional private one under ``hermes_home``."""
    manifest = load_manifest(path)
    local_path = hermes_home / LOCAL_MANIFEST
    if not local_path.exists():
        return manifest
    local = load_manifest(local_path)
    shared = sorted(set(manifest) & set(local))
    if shared:
        raise ManifestError(f"{', '.join(shared)}: in both the tracked and the private manifest")
    return {**manifest, **local}


def default_hermes_home() -> Path:
    return Path(os.environ.get("HERMES_HOME") or "~/.hermes").expanduser()


def read_metadata(hermes_home: Path) -> dict[str, Any]:
    try:
        data = json.loads((hermes_home / "plugins" / METADATA_FILE).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def git_head(plugin_dir: Path) -> Optional[str]:
    try:
        out = subprocess.run(
            ["git", "-C", str(plugin_dir), "rev-parse", "HEAD"],
            capture_output=True, text=True, check=True,
        ).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return None
    return out or None


def compute_status(entry: dict[str, Any], record: Any, head: Optional[str]) -> str:
    """Status of one plugin from its metadata record and the installed checkout's HEAD."""
    if head is None:
        return MISSING
    if not isinstance(record, dict) or not record.get("pinned") or not record.get("revision"):
        return UNPINNED
    pinned = entry["commit"]
    if record["revision"] != pinned or head != pinned:
        installed = head if head != pinned else record["revision"]
        return f"differs (installed {installed[:SHORT_SHA]}, pinned {pinned[:SHORT_SHA]})"
    return OK


def installed_head(
    entry: dict[str, Any],
    record: Any,
    plugin_dir: Path,
    head_reader: Callable[[Path], Optional[str]],
) -> Optional[str]:
    """The installed revision, or None when the plugin is not installed.

    A subdirectory install is copied without ``.git``, so its revision is the metadata record's
    (empty when the record holds none, which ``compute_status`` reads as unpinned).
    """
    if not entry.get("subdir"):
        return head_reader(plugin_dir)
    if not plugin_dir.is_dir():
        return None
    return record.get("revision") or "" if isinstance(record, dict) else ""


def collect_status(
    manifest: dict[str, dict[str, Any]],
    hermes_home: Path,
    head_reader: Callable[[Path], Optional[str]] = git_head,
) -> dict[str, str]:
    metadata = read_metadata(hermes_home)
    return {
        name: compute_status(
            entry,
            metadata.get(name),
            installed_head(entry, metadata.get(name), hermes_home / "plugins" / name, head_reader),
        )
        for name, entry in manifest.items()
    }


def is_live_checkout(script: Path, live: Path = LIVE_CHECKOUT) -> bool:
    """True when ``script`` lives under the live checkout (``~/.config/hermes``), not a worktree."""
    root = Path(os.path.realpath(live.expanduser()))
    return Path(os.path.realpath(script)).is_relative_to(root)


def install_command(entry: dict[str, Any]) -> list[str]:
    identifier = f"{entry['repo']}#{entry['subdir']}" if entry.get("subdir") else entry["repo"]
    return ["hermes", "plugins", "install", identifier, "--ref", entry["commit"],
            "--force", "--no-enable"]


def print_status(statuses: dict[str, str]) -> bool:
    for name, status in statuses.items():
        print(f"{name}: {status}")
    return all(status == OK for status in statuses.values())


def cmd_status(manifest: dict[str, dict[str, Any]], hermes_home: Path) -> int:
    return 0 if print_status(collect_status(manifest, hermes_home)) else 1


def cmd_install(manifest: dict[str, dict[str, Any]], hermes_home: Path, names: list[str]) -> int:
    unknown = [n for n in names if n not in manifest]
    if unknown:
        print(f"unknown plugin: {', '.join(unknown)}", file=sys.stderr)
        return 1
    if not is_live_checkout(Path(__file__)):
        print("install runs from the live checkout (~/.config/hermes) only, not a task worktree",
              file=sys.stderr)
        return EXIT_NOT_LIVE
    selected = {n: manifest[n] for n in (names or manifest)}
    env = {**os.environ, "HERMES_HOME": str(hermes_home)}
    for name, status in collect_status(selected, hermes_home).items():
        if status == OK:
            continue
        # Flushed: the installer writes to the same output itself, and a pipe would show this line after it.
        print(f"{name}: {status}; installing", flush=True)
        result = subprocess.run(install_command(selected[name]), env=env, stdin=subprocess.DEVNULL)
        if result.returncode != 0:
            print(f"{name}: hermes plugins install exited {result.returncode}", file=sys.stderr)
    return 0 if print_status(collect_status(selected, hermes_home)) else 1


def main(argv: Optional[list[str]] = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--hermes-home", type=Path, default=None)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("status", help="report each plugin against its pin")
    install = sub.add_parser("install", help="install the plugins that are not ok")
    install.add_argument("names", nargs="*")
    args = parser.parse_args(argv)
    hermes_home = (args.hermes_home or default_hermes_home()).expanduser()
    try:
        manifest = load_merged_manifest(hermes_home)
    except (OSError, ValueError) as exc:
        print(f"manifest: {exc}", file=sys.stderr)
        return 1
    if args.command == "status":
        return cmd_status(manifest, hermes_home)
    return cmd_install(manifest, hermes_home, args.names)


if __name__ == "__main__":
    sys.exit(main())
