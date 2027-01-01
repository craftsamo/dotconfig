"""The tracked cron manifests: every profiles/<p>/cron.d/<name>/ and agents/<p>/cron.d/<name>/ in
this repository must load through cron-sync exactly as the installed link will, and its run.sh must
be executable in Git (the wrapper execs it by path, so a lost mode bit fails only at the first tick).
"""

from __future__ import annotations

import importlib.util
import subprocess
import sys
from pathlib import Path

HERMES_ROOT = Path(__file__).resolve().parents[2]
TREE_NAMES = ("profiles", "agents")
TREES = tuple(HERMES_ROOT / name for name in TREE_NAMES)
SCRIPT = HERMES_ROOT / "scripts" / "cron-sync.py"
SPEC = importlib.util.spec_from_file_location("cron_sync_manifests", SCRIPT)
assert SPEC and SPEC.loader
S = importlib.util.module_from_spec(SPEC)
sys.modules["cron_sync_manifests"] = S
SPEC.loader.exec_module(S)


def manifest_dirs() -> list[Path]:
    return sorted(d for tree in TREES for d in tree.glob(f"*/{S.MANIFEST_DIR}/*") if d.is_dir())


def test_every_tracked_manifest_loads():
    assert manifest_dirs(), "no tracked job was found"
    errors = []
    for profile in sorted(p for tree in TREES for p in tree.glob("*") if (p / S.MANIFEST_DIR).is_dir()):
        _manifests, found = S.load_manifests(profile)
        errors.extend(f"{profile.relative_to(HERMES_ROOT)}/{e}" for e in found)
    assert errors == []


def test_run_scripts_are_executable_in_git():
    out = subprocess.run(
        ["git", "ls-files", "-s", "--", *(f"{name}/*/{S.MANIFEST_DIR}/*/{S.RUN_SCRIPT}" for name in TREE_NAMES)],
        cwd=HERMES_ROOT, capture_output=True, text=True, check=True).stdout
    modes = {line.split()[3]: line.split()[0] for line in out.splitlines()}
    tracked = {str(d.relative_to(HERMES_ROOT) / S.RUN_SCRIPT) for d in manifest_dirs()
               if (d / S.RUN_SCRIPT).is_file()}
    assert set(modes) == tracked, "every run.sh is tracked"
    assert all(mode == "100755" for mode in modes.values()), modes


def test_a_manifest_directory_holds_only_its_job():
    allowed = {S.MANIFEST_FILE, S.RUN_SCRIPT}
    for d in manifest_dirs():
        extra = sorted(p.name for p in d.iterdir() if p.name not in allowed)
        assert extra == [], f"{d}: {extra}"


def test_a_tracked_manifest_names_no_conversation():
    """`origin` is the chat a profile's own job was asked in: machine-local by nature."""
    for d in manifest_dirs():
        spec = S.yaml.safe_load((d / S.MANIFEST_FILE).read_text(encoding="utf-8")) or {}
        assert not (set(spec) & S.LOCAL_ONLY_KEYS), d


def test_a_manifest_in_the_tracked_shape_loads(tmp_path: Path):
    """The repository may track no job, so the shape the tracked ones must have is loaded from a fixture."""
    profile = tmp_path / "profile"
    job = profile / S.MANIFEST_DIR / "sample"
    job.mkdir(parents=True)
    (job / S.MANIFEST_FILE).write_text('schedule: "0 */6 * * *"\nmode: no_agent\n', encoding="utf-8")
    run = job / S.RUN_SCRIPT
    run.write_text("#!/bin/sh\nexit 0\n", encoding="utf-8")
    run.chmod(0o755)

    manifests, errors = S.load_manifests(profile)
    assert errors == []
    assert len(manifests) == 1 and manifests[0].name == "sample"
    assert manifests[0].spec == {"schedule": "0 */6 * * *", "mode": "no_agent"}
    assert manifests[0].run_script == run


def test_no_tracked_script_registers_its_own_job():
    """A job's definition lives in cron.d/<name>/job.yaml, never in a `hermes cron create`
    command quoted in a script header (that is what cron-sync replaced)."""
    for script in sorted(path for tree in TREES for path in tree.glob("*/scripts/**/*")):
        if script.is_file():
            text = script.read_text(encoding="utf-8", errors="replace")
            assert "cron create" not in text, script
