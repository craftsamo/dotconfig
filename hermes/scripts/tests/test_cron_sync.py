"""cron-sync: manifests under cron.d/ are the only source of a profile's tracked cron jobs.

Runs against the real runtime cron API (``cron.jobs``) routed into a temporary profile home, so
the marker round-trip and the invariants Hermes enforces at create/update are proven on the
runtime that will run the jobs, not on a stub.
"""

from __future__ import annotations

import importlib.util
import io
import json
import stat
import os
import subprocess
import sys
import threading
from datetime import datetime, timedelta
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parents[1] / "cron-sync.py"
SPEC = importlib.util.spec_from_file_location("cron_sync", SCRIPT)
assert SPEC and SPEC.loader
S = importlib.util.module_from_spec(SPEC)
sys.modules["cron_sync"] = S  # dataclasses resolve their annotations through sys.modules
SPEC.loader.exec_module(S)

jobs_api = pytest.importorskip("cron.jobs")


def write_job(root: Path, name: str, spec: dict, run: str | None = "#!/bin/sh\necho hi\n",
              *, executable: bool = True, link_from: Path | None = None) -> Path:
    """A manifest directory; ``link_from`` makes cron.d/<name> a link into that directory
    (the shape install.sh gives a repository job)."""
    target = (link_from / name) if link_from else (root / S.MANIFEST_DIR / name)
    target.mkdir(parents=True)
    (target / S.MANIFEST_FILE).write_text(S.yaml.safe_dump(spec), encoding="utf-8")
    if run is not None:
        script = target / S.RUN_SCRIPT
        script.write_text(run, encoding="utf-8")
        if executable:
            script.chmod(0o755)
    if link_from:
        (root / S.MANIFEST_DIR).mkdir(parents=True, exist_ok=True)
        (root / S.MANIFEST_DIR / name).symlink_to(target)
    return target


@pytest.fixture
def home(tmp_path: Path) -> Path:
    h = tmp_path / "profiles" / "assistant"
    (h / "scripts").mkdir(parents=True)
    (h / S.MANIFEST_DIR).mkdir()
    return h


def jobs_of(home: Path) -> list[dict]:
    with jobs_api.use_cron_store(home):
        return jobs_api.load_jobs()


def job(home: Path, name: str) -> dict:
    found = [j for j in jobs_of(home) if j.get(S.MARKER, {}).get("manifest") == name]
    assert len(found) == 1, found
    return found[0]


def sync(home: Path, **kw):
    kw.setdefault("check", False)
    kw.setdefault("prune", False)
    return S.sync_home(home, **kw)


# ---------------------------------------------------------------------------
# Manifest validation
# ---------------------------------------------------------------------------

def test_each_mode_loads_and_maps_to_the_runtime_fields(home: Path):
    write_job(home, "snap", {"schedule": "0 */6 * * *", "mode": "no_agent", "deliver": "push"})
    write_job(home, "watch", {"schedule": "*/15 * * * *", "mode": "monitor", "prompt": "Report.",
                              "skills": ["watcher:interpret"]})
    write_job(home, "page", {"schedule": "1h", "mode": "monitor", "prompt": "Report.",
                             "monitor_url": "https://example.com/status"}, run=None)
    write_job(home, "digest", {"schedule": "every monday 9am", "mode": "prompt", "skills": ["digest"]})
    manifests, errors = S.load_manifests(home)
    assert errors == []
    by = {m.name: m.definition() for m in manifests}
    assert by["snap"]["no_agent"] and by["snap"]["script"] == "cron/snap.sh" and by["snap"]["deliver"] == "push"
    assert by["watch"]["monitor_script"] == "cron/watch.sh" and by["watch"]["script"] is None
    assert by["watch"]["skills"] == ["watcher:interpret"] and by["watch"]["prompt"] == "Report."
    assert by["page"]["monitor_url"] == "https://example.com/status" and by["page"]["monitor_script"] is None
    assert by["digest"]["script"] == "cron/digest.sh" and not by["digest"]["no_agent"]
    assert all(m.source == "local" for m in manifests)


@pytest.mark.parametrize("name,spec,run,executable,message", [
    ("Bad Name", {"schedule": "1h", "mode": "no_agent"}, "x", True, "directory name"),
    ("a", {"mode": "no_agent"}, "x", True, "`schedule` is required"),
    ("a", {"schedule": "1h", "mode": "weird"}, "x", True, "`mode` must be one of"),
    ("a", {"schedule": "1h", "mode": "no_agent"}, None, True, "needs run.sh"),
    ("a", {"schedule": "1h", "mode": "no_agent", "prompt": "p"}, "x", True, "runs no model"),
    ("a", {"schedule": "1h", "mode": "prompt"}, "x", True, "needs `prompt` or `skills`"),
    ("a", {"schedule": "1h", "mode": "monitor", "prompt": "p"}, None, True, "exactly one of"),
    ("a", {"schedule": "1h", "mode": "monitor", "prompt": "p", "monitor_url": "https://x"}, "x", True, "exactly one of"),
    ("a", {"schedule": "1h", "mode": "monitor", "prompt": "p", "monitor_url": "ftp://x"}, None, True, "http(s)"),
    ("a", {"schedule": "1h", "mode": "prompt", "prompt": "p", "monitor_url": "https://x"}, None, True, "belongs to mode monitor"),
    ("a", {"schedule": "1h", "mode": "no_agent", "extra": 1}, "x", True, "unknown key"),
    ("a", {"schedule": "in 30m", "mode": "no_agent"}, "x", True, "relative one-shot"),
    ("a", {"schedule": "1h", "mode": "no_agent"}, "x", False, "must be executable"),
    ("a", {"schedule": "1h", "mode": "no_agent", "repeat": 0}, "x", True, "positive integer"),
    ("a", {"schedule": "1h", "mode": "no_agent", "paused": "yes"}, "x", True, "true or false"),
    ("a", {"schedule": "1h", "mode": "prompt", "skills": "digest"}, None, True, "list of non-empty"),
])
def test_a_broken_manifest_fails_by_name(home: Path, name, spec, run, executable, message):
    write_job(home, name, spec, run, executable=executable)
    _manifests, errors = S.load_manifests(home)
    assert len(errors) == 1 and errors[0].startswith(f"{name}:") and message in errors[0], errors


def test_a_broken_manifest_blocks_neither_the_others_nor_its_own_job(home: Path):
    write_job(home, "good", {"schedule": "1h", "mode": "no_agent"})
    write_job(home, "bad", {"schedule": "1h", "mode": "no_agent"})
    sync(home)
    assert {j["name"] for j in jobs_of(home)} == {"good", "bad"}
    (home / S.MANIFEST_DIR / "bad" / S.MANIFEST_FILE).write_text("mode: [", encoding="utf-8")
    plan, done = sync(home)
    assert plan.errors and plan.errors[0].startswith("bad:")
    assert plan.orphan_pause == [] and job(home, "bad")["enabled"]


# ---------------------------------------------------------------------------
# Create, wrappers, idempotence
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("schedule, message", [
    ("2020-01-01T09:00:00", "in the past"),  # the runtime takes no one-shot whose time is over
    ("every blue moon", "Invalid duration"),
])
def test_a_manifest_the_runtime_refuses_blocks_neither_the_others_nor_its_own_job(home: Path, schedule, message):
    path = write_job(home, "bad", {"schedule": "1h", "mode": "prompt", "prompt": "p"}, run=None)
    write_job(home, "new", {"schedule": schedule, "mode": "prompt", "prompt": "p"}, run=None)
    write_job(home, "good", {"schedule": "1h", "mode": "prompt", "prompt": "p"}, run=None)
    plan, done = sync(home)
    assert [e.split(":")[0] for e in plan.errors] == ["new"] and message in plan.errors[0]
    assert sorted(j["name"] for j in jobs_of(home)) == ["bad", "good"]
    (path / S.MANIFEST_FILE).write_text(
        S.yaml.safe_dump({"schedule": schedule, "mode": "prompt", "prompt": "p"}), encoding="utf-8")
    plan, done = sync(home)
    assert sorted(e.split(":")[0] for e in plan.errors) == ["bad", "new"] and done == []
    assert job(home, "bad")["enabled"] and job(home, "bad")["schedule"]["minutes"] == 60


@pytest.mark.parametrize("text", ["schedule: every blue moon\nmode: no_agent\n", "mode: ["])
def test_a_manifest_in_trouble_keeps_the_wrapper_its_job_runs(home: Path, text):
    path = write_job(home, "snap", {"schedule": "1h", "mode": "no_agent"})
    sync(home)
    (path / S.MANIFEST_FILE).write_text(text, encoding="utf-8")
    plan, done = sync(home)
    assert plan.errors and plan.wrappers == [] and (home / "scripts" / job(home, "snap")["script"]).is_file()


def test_a_job_whose_new_definition_is_refused_keeps_its_wrapper(home: Path):
    path = write_job(home, "snap", {"schedule": "1h", "mode": "no_agent"})
    sync(home)
    (path / S.RUN_SCRIPT).unlink()
    (path / S.MANIFEST_FILE).write_text(
        S.yaml.safe_dump({"schedule": "1h", "mode": "prompt", "prompt": "p", "workdir": "/nowhere/at/all"}), encoding="utf-8")
    plan, done = sync(home)
    assert plan.errors and done == [] and plan.wrappers == []
    assert (home / "scripts" / job(home, "snap")["script"]).is_file()


@pytest.mark.parametrize("before, after", [(None, True), (True, None), (True, False)])
def test_nothing_more_is_done_to_a_job_whose_new_definition_is_refused(home: Path, before, after):
    spec = {"schedule": "1h", "mode": "prompt", "prompt": "p"}
    path = write_job(home, "mine", {**spec, "paused": before} if before is not None else spec, run=None)
    sync(home)
    enabled = job(home, "mine")["enabled"]
    refused = {**spec, "schedule": "2020-01-01T09:00:00", "workdir": "/nowhere/at/all"}
    (path / S.MANIFEST_FILE).write_text(
        S.yaml.safe_dump({**refused, "paused": after} if after is not None else refused), encoding="utf-8")
    plan, done = sync(home)
    assert len(plan.errors) == 1 and done == [] and job(home, "mine")["enabled"] is enabled


def test_a_job_is_not_half_changed_by_a_refusal(home: Path):
    """The runtime takes a past time for a paused job and refuses only its resume."""
    spec = {"schedule": "2099-01-01T09:00:00", "mode": "prompt", "prompt": "old", "paused": True}
    path = write_job(home, "once", spec, run=None)
    sync(home)
    before = jobs_of(home)
    (path / S.MANIFEST_FILE).write_text(S.yaml.safe_dump(
        {**spec, "schedule": "2020-01-01T09:00:00", "prompt": "new", "paused": False}), encoding="utf-8")
    plan, done = sync(home)
    assert len(plan.errors) == 1 and "in the past" in plan.errors[0] and done == [] and jobs_of(home) == before
    (path / S.MANIFEST_FILE).write_text(S.yaml.safe_dump(spec), encoding="utf-8")
    plan, done = sync(home)
    assert done == [] and plan.errors == [] and jobs_of(home) == before


def test_a_pause_that_can_no_longer_be_lifted_is_the_manifest_s_own_error(home: Path):
    write_job(home, "once", {"schedule": "2099-01-01T09:00:00", "mode": "prompt", "prompt": "p", "paused": True}, run=None)
    sync(home)
    past = {"kind": "once", "run_at": "2020-01-01T09:00:00+00:00", "display": "once"}
    with jobs_api.use_cron_store(home):
        jobs_api.update_job(job(home, "once")["id"], {"schedule": past})
    (home / S.MANIFEST_DIR / "once" / S.MANIFEST_FILE).write_text(
        S.yaml.safe_dump({"schedule": past["run_at"], "mode": "prompt", "prompt": "p", "paused": False}), encoding="utf-8")
    write_job(home, "z-later", {"schedule": "1h", "mode": "prompt", "prompt": "p"}, run=None)
    plan, done = sync(home)
    assert len(plan.errors) == 1 and plan.errors[0].startswith("once: Cannot resume")
    assert any(d.startswith("created z-later") for d in done)


def test_sync_creates_marked_jobs_and_executable_wrappers_at_the_real_script(home: Path):
    run = write_job(home, "snap", {"schedule": "0 */6 * * *", "mode": "no_agent", "deliver": "push"})
    plan, done = sync(home)
    assert done == [f"created snap ({job(home, 'snap')['id']}, local)"]
    j = job(home, "snap")
    assert j["no_agent"] and j["script"] == "cron/snap.sh" and j["deliver"] == "push"
    assert j[S.MARKER]["manifest"] == "snap" and j[S.MARKER]["source"] == "local" and j[S.MARKER]["synced_at"]
    assert j["enabled"] and j["next_run_at"]
    wrapper = home / "scripts" / "cron" / "snap.sh"
    assert wrapper.stat().st_mode & stat.S_IXUSR
    text = wrapper.read_text()
    # Reached through the manifest's path under the home, never a checkout path baked in.
    assert 'exec "$HERMES_HOME/cron.d/snap/run.sh" "$@"' in text and "do not edit" in text
    assert str(run) not in text
    # The wrapper names the owning profile for the script it execs.
    assert 'HERMES_HOME="$(cd "$(dirname "$0")/../.." && pwd)"' in text and "export HERMES_HOME" in text


def test_the_wrapper_hands_the_script_its_profile_home(home: Path, tmp_path: Path):
    write_job(home, "who", {"schedule": "1h", "mode": "no_agent"},
              run='#!/bin/sh\nprintf "%s\\n%s" "$HERMES_HOME" "$(cd "$(dirname "$0")" && pwd -P)"\n',
              link_from=tmp_path / "repo")
    sync(home)
    out = subprocess.run([str(home / "scripts" / "cron" / "who.sh")], capture_output=True, text=True,
                         env={"PATH": "/usr/bin:/bin"}, check=True).stdout.splitlines()
    assert Path(out[0]).resolve() == home.resolve()
    assert Path(out[1]) == (tmp_path / "repo" / "who").resolve()  # pwd -P still finds the checkout


def test_a_second_sync_changes_nothing_and_check_reports_in_sync(home: Path, capsys):
    write_job(home, "snap", {"schedule": "0 */6 * * *", "mode": "no_agent"})
    sync(home)
    before = jobs_of(home)
    plan, done = sync(home)
    assert done == [] and plan.wrappers == [] and not plan.pending()
    assert jobs_of(home) == before
    assert S.main(["--home", str(home), "--check"]) == 0
    assert "in sync" in capsys.readouterr().out


def test_check_writes_nothing_and_exits_nonzero_when_pending(home: Path, capsys):
    write_job(home, "snap", {"schedule": "0 */6 * * *", "mode": "no_agent"})
    assert S.main(["--home", str(home), "--check"]) == 1
    out = capsys.readouterr().out
    assert "would create snap (local)" in out and "would write wrapper" in out
    assert jobs_of(home) == [] and not (home / "scripts" / "cron").exists()


def test_a_monitor_manifest_sets_monitor_script_and_a_url_one_sets_monitor_url(home: Path):
    write_job(home, "watch", {"schedule": "15m", "mode": "monitor", "prompt": "Report."})
    write_job(home, "page", {"schedule": "1h", "mode": "monitor", "prompt": "Report.",
                             "monitor_url": "https://example.com/status"}, run=None)
    sync(home)
    assert job(home, "watch")["monitor_script"] == "cron/watch.sh" and not job(home, "watch")["script"]
    assert job(home, "page")["monitor_url"] == "https://example.com/status"
    assert not (home / "scripts" / "cron" / "page.sh").exists()


# ---------------------------------------------------------------------------
# The manifest is the truth
# ---------------------------------------------------------------------------

def test_an_edited_manifest_updates_only_the_definition(home: Path):
    write_job(home, "snap", {"schedule": "0 */6 * * *", "mode": "no_agent"})
    sync(home)
    first = job(home, "snap")
    (home / S.MANIFEST_DIR / "snap" / S.MANIFEST_FILE).write_text(
        S.yaml.safe_dump({"schedule": "0 */3 * * *", "mode": "no_agent", "deliver": "push"}),
        encoding="utf-8")
    plan, done = sync(home)
    assert done == ["updated snap: deliver, schedule"]
    after = job(home, "snap")
    assert after["id"] == first["id"] and after["created_at"] == first["created_at"]
    assert after["schedule"]["expr"] == "0 */3 * * *" and after["deliver"] == "push"


def test_an_out_of_band_edit_of_a_repository_job_is_reverted(home: Path, tmp_path: Path):
    write_job(home, "snap", {"schedule": "0 */6 * * *", "mode": "no_agent"}, link_from=tmp_path / "repo")
    sync(home)
    with jobs_api.use_cron_store(home):
        jobs_api.update_job(job(home, "snap")["id"], {"schedule": "0 9 * * *", "deliver": "push"})
    plan, done = sync(home)
    assert done == ["updated snap: deliver, schedule"]
    assert job(home, "snap")["schedule"]["expr"] == "0 */6 * * *"


def test_a_one_shot_manifest_does_not_update_forever(home: Path):
    write_job(home, "once", {"schedule": "2099-01-01T09:00:00", "mode": "no_agent"})
    sync(home)
    assert job(home, "once")["repeat"]["times"] == 1
    plan, done = sync(home)
    assert done == []


def test_the_marker_survives_the_runtime_update_path(home: Path):
    """A continuity check: ``managed`` is not a field the runtime knows, so an upstream that
    started dropping unknown keys on update would silently orphan every tracked job."""
    write_job(home, "snap", {"schedule": "1h", "mode": "no_agent"})
    sync(home)
    j = job(home, "snap")
    with jobs_api.use_cron_store(home):
        jobs_api.update_job(j["id"], {"schedule": "2h"})
        jobs_api.pause_job(j["id"], "by hand")
        jobs_api.resume_job(j["id"])
        jobs_api.trigger_job(j["id"])
    assert job(home, "snap")[S.MARKER] == j[S.MARKER]


# ---------------------------------------------------------------------------
# Pause, orphans, prune
# ---------------------------------------------------------------------------

def test_paused_in_the_manifest_is_honoured_both_ways(home: Path):
    write_job(home, "snap", {"schedule": "1h", "mode": "no_agent", "paused": True})
    sync(home)
    j = job(home, "snap")
    assert not j["enabled"] and j["paused_reason"] == S.MANIFEST_PAUSE_REASON and j["next_run_at"] is None
    (home / S.MANIFEST_DIR / "snap" / S.MANIFEST_FILE).write_text(
        S.yaml.safe_dump({"schedule": "1h", "mode": "no_agent", "paused": False}), encoding="utf-8")
    plan, done = sync(home)
    assert done == ["resumed snap"] and job(home, "snap")["enabled"]


def test_dropping_paused_from_the_manifest_lifts_the_pause_the_sync_made(home: Path):
    write_job(home, "snap", {"schedule": "1h", "mode": "no_agent", "paused": True})
    sync(home)
    (home / S.MANIFEST_DIR / "snap" / S.MANIFEST_FILE).write_text(
        S.yaml.safe_dump({"schedule": "1h", "mode": "no_agent"}), encoding="utf-8")
    plan, done = sync(home)
    assert done == ["resumed snap"] and job(home, "snap")["enabled"]


def test_two_jobs_with_one_marker_are_a_conflict_left_to_a_person(home: Path):
    write_job(home, "snap", {"schedule": "1h", "mode": "no_agent"})
    sync(home)
    with jobs_api.use_cron_store(home):
        twin = jobs_api.create_job(None, "1h", name="snap", script="x.sh", no_agent=True)
        jobs_api.update_job(twin["id"], {S.MARKER: {"manifest": "snap", "source": "local", "synced_at": "x"}})
    plan, done = sync(home)
    assert plan.conflicts and "2 jobs carry its marker" in plan.conflicts[0]
    assert done == [] and plan.orphan_pause == [] and len(jobs_of(home)) == 2


def test_a_hand_pause_is_kept_unless_the_manifest_says_otherwise(home: Path):
    write_job(home, "snap", {"schedule": "1h", "mode": "no_agent"})
    sync(home)
    with jobs_api.use_cron_store(home):
        jobs_api.pause_job(job(home, "snap")["id"], "investigating")
    plan, done = sync(home)
    assert done == [] and not job(home, "snap")["enabled"]


def test_a_removed_manifest_pauses_its_job_and_a_restored_one_resumes_it(home: Path, tmp_path: Path):
    write_job(home, "snap", {"schedule": "1h", "mode": "no_agent"})
    sync(home)
    directory = home / S.MANIFEST_DIR / "snap"
    parked = tmp_path / "parked"
    directory.rename(parked)
    plan, done = sync(home)
    j = job(home, "snap")
    assert done == [f"paused orphan snap ({j['id']}): manifest removed"]
    assert not j["enabled"] and j["paused_reason"] == S.ORPHAN_REASON
    assert plan.wrappers == ["drop wrapper scripts/cron/snap.sh"]
    assert not (home / "scripts" / "cron" / "snap.sh").exists()
    plan, done = sync(home)
    assert done == []  # already paused as an orphan: nothing to repeat
    parked.rename(directory)
    plan, done = sync(home)
    assert done == ["resumed snap"] and job(home, "snap")["enabled"]
    assert (home / "scripts" / "cron" / "snap.sh").exists()


def _set_state(home: Path, name: str, state: str, **fields) -> dict:
    """Put a synced job into ``state`` straight in the store, as a finished run leaves it."""
    j = job(home, name)
    with jobs_api.use_cron_store(home):
        jobs = jobs_api.load_jobs()
        for stored in jobs:
            if stored["id"] == j["id"]:
                stored.update(state=state, **fields)
        jobs_api.save_jobs(jobs)
    return job(home, name)


def test_the_runtime_refuses_to_pause_a_finished_job(home: Path):
    """The premise of the skip: it holds on every runtime, so the sync must not plan the pause."""
    write_job(home, "snap", {"schedule": "1h", "mode": "no_agent"})
    sync(home)
    finished = _set_state(home, "snap", "completed", enabled=False)
    with jobs_api.use_cron_store(home), pytest.raises(ValueError):
        jobs_api.pause_job(finished["id"], S.ORPHAN_REASON)
    assert job(home, "snap")["state"] == "completed"


def test_a_finished_orphan_is_not_paused_and_the_sync_completes(home: Path, tmp_path: Path):
    write_job(home, "snap", {"schedule": "1h", "mode": "no_agent"})
    write_job(home, "kept", {"schedule": "1h", "mode": "no_agent"})
    sync(home)
    done_job = _set_state(home, "snap", "completed", enabled=False)
    (home / S.MANIFEST_DIR / "snap").rename(tmp_path / "parked")
    plan, done = sync(home)
    assert plan.orphan_pause == [] and plan.errors == []
    assert plan.skipped == [f"snap: orphan pause skipped, the job has finished ({done_job['id']})"]
    assert done == [] and job(home, "snap")["state"] == "completed"
    assert "SKIPPED snap: orphan pause skipped" in S.render(plan, done)


def test_a_recoverable_error_orphan_is_still_paused(home: Path, tmp_path: Path):
    write_job(home, "snap", {"schedule": "1h", "mode": "no_agent"})
    sync(home)
    _set_state(home, "snap", "error")
    (home / S.MANIFEST_DIR / "snap").rename(tmp_path / "parked")
    plan, done = sync(home)
    j = job(home, "snap")
    assert plan.skipped == [] and len(plan.orphan_pause) == 1
    assert done == [f"paused orphan snap ({j['id']}): manifest removed"]
    assert not j["enabled"] and j["paused_reason"] == S.ORPHAN_REASON


def test_a_manifest_pause_on_a_finished_job_does_not_abort(home: Path):
    write_job(home, "snap", {"schedule": "1h", "mode": "no_agent"})
    sync(home)
    _set_state(home, "snap", "completed")
    (home / S.MANIFEST_DIR / "snap" / S.MANIFEST_FILE).write_text(
        S.yaml.safe_dump({"schedule": "1h", "mode": "no_agent", "paused": True}), encoding="utf-8")
    plan, done = sync(home)
    assert plan.pause == [] and plan.errors == []
    assert plan.skipped == ["snap: pause skipped, the job has finished"]
    assert job(home, "snap")["state"] == "completed"


def test_a_finished_orphan_counts_as_in_sync_from_the_cli(home: Path, tmp_path: Path, capsys):
    write_job(home, "snap", {"schedule": "1h", "mode": "no_agent"})
    sync(home)
    done_job = _set_state(home, "snap", "completed", enabled=False)
    (home / S.MANIFEST_DIR / "snap").rename(tmp_path / "parked")
    skipped = f"SKIPPED snap: orphan pause skipped, the job has finished ({done_job['id']})"
    # The first apply still drops the orphan's wrapper; after it the skip is the plan's only item.
    assert S.main(["--home", str(home)]) == 0
    out = capsys.readouterr().out
    assert skipped in out and "paused orphan" not in out
    for argv in (["--home", str(home), "--check"], ["--home", str(home)]):
        assert S.main(argv) == 0
        out = capsys.readouterr().out
        assert skipped in out and "would pause" not in out and out.rstrip().endswith("in sync")
    assert job(home, "snap")["state"] == "completed"


def test_a_manifest_pause_on_a_finished_job_counts_as_in_sync_from_the_cli(home: Path, capsys):
    write_job(home, "snap", {"schedule": "1h", "mode": "no_agent"})
    sync(home)
    _set_state(home, "snap", "completed")
    (home / S.MANIFEST_DIR / "snap" / S.MANIFEST_FILE).write_text(
        S.yaml.safe_dump({"schedule": "1h", "mode": "no_agent", "paused": True}), encoding="utf-8")
    skipped = "SKIPPED snap: pause skipped, the job has finished"
    for argv in (["--home", str(home), "--check"], ["--home", str(home)]):
        assert S.main(argv) == 0
        out = capsys.readouterr().out
        assert skipped in out and "would pause" not in out and out.rstrip().endswith("in sync")
    assert job(home, "snap")["state"] == "completed"


def test_prune_removes_orphans_and_their_output(home: Path, tmp_path: Path):
    write_job(home, "snap", {"schedule": "1h", "mode": "no_agent"})
    sync(home)
    j = job(home, "snap")
    (home / S.MANIFEST_DIR / "snap").rename(tmp_path / "parked")
    plan, done = sync(home, prune=True)
    assert done == [f"removed orphan snap ({j['id']})"]
    assert jobs_of(home) == []


# ---------------------------------------------------------------------------
# Unmanaged jobs, conflicts, adoption
# ---------------------------------------------------------------------------

def test_unmanaged_jobs_are_never_touched(home: Path):
    with jobs_api.use_cron_store(home):
        own = jobs_api.create_job("remind me", "1h", name="reminder")
    write_job(home, "snap", {"schedule": "1h", "mode": "no_agent"})
    plan, done = sync(home)
    assert len(done) == 1
    with jobs_api.use_cron_store(home):
        assert jobs_api.get_job(own["id"]) == own
    plan, done = sync(home, prune=True)
    with jobs_api.use_cron_store(home):
        assert jobs_api.get_job(own["id"]) == own


def test_a_same_named_unmanaged_job_is_a_conflict_until_adopted(home: Path):
    with jobs_api.use_cron_store(home):
        old = jobs_api.create_job(None, "0 */6 * * *", name="snap", script="x-snapshot.sh", no_agent=True)
    write_job(home, "snap", {"schedule": "0 */6 * * *", "mode": "no_agent", "deliver": "push"})
    plan, done = sync(home)
    assert plan.conflicts and "cron-sync adopt snap" in plan.conflicts[0]
    assert done == [] and len(jobs_of(home)) == 1 and S.MARKER not in jobs_of(home)[0]
    assert S.adopt(home, "snap").startswith(f"adopted snap ({old['id']}, local)")
    plan, done = sync(home)
    assert done == ["updated snap: deliver, script"]
    j = job(home, "snap")
    assert j["id"] == old["id"] and j["script"] == "cron/snap.sh" and j["deliver"] == "push"
    with pytest.raises(S.ManifestError, match="already managed"):
        S.adopt(home, "snap")


def test_adopt_refuses_an_ambiguous_name(home: Path):
    with jobs_api.use_cron_store(home):
        jobs_api.create_job("a", "1h", name="snap")
        jobs_api.create_job("b", "1h", name="snap")
    write_job(home, "snap", {"schedule": "1h", "mode": "prompt", "prompt": "a"}, run=None)
    with pytest.raises(S.ManifestError, match="2 unmanaged"):
        S.adopt(home, "snap")


# ---------------------------------------------------------------------------
# Source: repository link vs local directory
# ---------------------------------------------------------------------------

def test_a_linked_manifest_is_repo_and_a_moved_one_is_restamped(home: Path, tmp_path: Path):
    repo = tmp_path / "repo" / "cron.d"
    write_job(home, "snap", {"schedule": "1h", "mode": "no_agent"}, link_from=repo)
    sync(home)
    assert job(home, "snap")[S.MARKER]["source"] == "repo"
    wrapper = (home / "scripts" / "cron" / "snap.sh").read_text()
    assert str(repo) not in wrapper  # the checkout is reached through the link, never named
    # Promotion in reverse: the link becomes a real directory (a local copy).
    link = home / S.MANIFEST_DIR / "snap"
    link.unlink()
    write_job(home, "snap", {"schedule": "1h", "mode": "no_agent"})
    plan, done = sync(home)
    assert done == ["restamped snap as local"]
    assert job(home, "snap")[S.MARKER]["source"] == "local"


# ---------------------------------------------------------------------------
# Local manifests: add, remove, prune-completed
# ---------------------------------------------------------------------------

def test_write_local_validates_before_leaving_anything_behind(home: Path):
    with pytest.raises(S.ManifestError, match="needs run.sh"):
        S.write_local(home, "job", {"schedule": "1h", "mode": "no_agent"}, None)
    assert not (home / S.MANIFEST_DIR / "job").exists()
    directory = S.write_local(home, "job", {"schedule": "1h", "mode": "no_agent"}, "#!/bin/sh\necho x\n")
    assert (directory / S.RUN_SCRIPT).stat().st_mode & stat.S_IXUSR
    assert S.yaml.safe_load((directory / S.MANIFEST_FILE).read_text()) == {"schedule": "1h", "mode": "no_agent"}
    with pytest.raises(S.ManifestError, match="already exists"):
        S.write_local(home, "job", {"schedule": "1h", "mode": "no_agent"}, "x")
    sync(home)
    assert job(home, "job")[S.MARKER]["source"] == "local"
    S.remove_local(home, "job")
    plan, done = sync(home)
    assert done[0].startswith("paused orphan job")


def test_a_thread_title_key_is_refused_as_unknown(home: Path):
    write_job(home, "fix", {"schedule": "0 0 29 2 *", "mode": "prompt", "prompt": "Fix it.",
                            "attach_to_session": True, "thread_title": "Dependency fix"})
    manifests, errors = S.load_manifests(home)
    assert manifests == []
    assert len(errors) == 1 and errors[0].startswith("fix:") and "unknown key(s) thread_title" in errors[0]


def test_a_local_manifest_carries_the_conversation_and_the_agent_fields(home: Path):
    write_job(home, "gate", {
        "schedule": "*/15 * * * *", "mode": "prompt", "prompt": "Follow the gate report.",
        "deliver": "origin", "attach_to_session": True, "enabled_toolsets": ["skills"],
        "context_from": ["self"],
        "origin": {"platform": "slack", "chat_id": "-100", "thread_id": "7", "chat_name": None},
    })
    sync(home)
    j = job(home, "gate")
    assert j["origin"] == {"platform": "slack", "chat_id": "-100", "thread_id": "7", "chat_name": None}
    assert j["deliver"] == "origin" and j["attach_to_session"] is True
    assert j["enabled_toolsets"] == ["skills"] and j["context_from"] == ["self"]
    plan, done = sync(home)
    assert done == []
    (home / S.MANIFEST_DIR / "gate" / S.MANIFEST_FILE).write_text(S.yaml.safe_dump({
        "schedule": "*/15 * * * *", "mode": "prompt", "prompt": "Follow the gate report.",
        "deliver": "origin", "enabled_toolsets": [], "origin": {"platform": "slack", "chat_id": "-100"},
    }), encoding="utf-8")
    plan, done = sync(home)
    assert done == ["updated gate: attach_to_session, context_from, enabled_toolsets"]
    assert job(home, "gate")["enabled_toolsets"] == []  # an explicit zero-tool allowlist survives


@pytest.mark.parametrize("spec,message", [
    ({"schedule": "1h", "mode": "no_agent", "enabled_toolsets": ["x"]}, "runs no model"),
    ({"schedule": "1h", "mode": "prompt", "prompt": "p", "origin": {"platform": "slack"}}, "`origin` must be"),
    ({"schedule": "1h", "mode": "prompt", "prompt": "p", "context_from": "self"}, "list of non-empty"),
    ({"schedule": "1h", "mode": "prompt", "prompt": "p", "attach_to_session": "yes"}, "true or false"),
])
def test_the_agent_fields_are_checked(home: Path, spec, message):
    write_job(home, "a", spec)
    _manifests, errors = S.load_manifests(home)
    assert len(errors) == 1 and message in errors[0], errors


@pytest.mark.parametrize("key,value", [
    ("deliver", "inbox"), ("deliver", "Push, INBOX"), ("failure_deliver", "inbox"),
])
def test_a_script_only_job_never_names_the_inbox(home: Path, key, value):
    write_job(home, "snap", {"schedule": "1h", "mode": "no_agent", key: value})
    _manifests, errors = S.load_manifests(home)
    assert len(errors) == 1 and errors[0].startswith("snap:") and "needs an agent run" in errors[0], errors


@pytest.mark.parametrize("spec,expected", [
    ({"deliver": "inbox"}, "inbox"),
    ({"deliver": "push"}, "push"),
    ({"deliver": "inbox,push"}, "inbox,push"),
    ({"deliver": "local", "failure_deliver": "push"}, "local"),
])
def test_an_agent_job_passes_its_inbox_and_push_delivery_through(home: Path, spec, expected):
    write_job(home, "report", {"schedule": "1h", "mode": "prompt", "prompt": "Report.", **spec})
    manifests, errors = S.load_manifests(home)
    assert errors == []
    definition = manifests[0].definition()
    assert definition["deliver"] == expected and definition["failure_deliver"] == spec.get("failure_deliver")
    write_job(home, "script", {"schedule": "1h", "mode": "no_agent", "deliver": "push", "failure_deliver": "push"})
    _manifests, errors = S.load_manifests(home)
    assert errors == []


def test_drop_local_removes_the_directory_and_only_its_job(home: Path, tmp_path: Path):
    write_job(home, "mine", {"schedule": "1h", "mode": "no_agent"})
    write_job(home, "other", {"schedule": "1h", "mode": "no_agent"})
    sync(home)
    (home / S.MANIFEST_DIR / "other").rename(tmp_path / "parked")  # an orphan that must stay
    mine_id = job(home, "mine")["id"]
    assert S.drop_local(home, "mine") == mine_id
    assert not (home / S.MANIFEST_DIR / "mine").exists()
    assert not (home / "scripts" / "cron" / "mine.sh").exists()
    assert [j["name"] for j in jobs_of(home)] == ["other"]


def test_remove_local_refuses_a_repository_job(home: Path, tmp_path: Path):
    write_job(home, "snap", {"schedule": "1h", "mode": "no_agent"}, link_from=tmp_path / "repo")
    with pytest.raises(S.ManifestError, match="repository job"):
        S.remove_local(home, "snap")
    assert (home / S.MANIFEST_DIR / "snap").is_symlink()


def test_prune_completed_drops_a_fired_local_one_shot_with_its_directory(home: Path, tmp_path: Path):
    write_job(home, "once", {"schedule": "2099-01-01T09:00:00", "mode": "no_agent"})
    write_job(home, "repo-once", {"schedule": "2099-01-01T09:00:00", "mode": "no_agent"},
              link_from=tmp_path / "repo")
    sync(home)
    once_id = job(home, "once")["id"]
    with jobs_api.use_cron_store(home):
        for name in ("once", "repo-once"):
            jobs_api.update_job(job(home, name)["id"], {"state": "completed", "enabled": False})
    assert S.prune_completed(home) == [f"pruned completed once ({once_id})"]
    assert not (home / S.MANIFEST_DIR / "once").exists()
    assert (home / S.MANIFEST_DIR / "repo-once").is_symlink()
    assert [j["name"] for j in jobs_of(home)] == ["repo-once"]


# ---------------------------------------------------------------------------
# What happens to a local job outside its manifest (the app and `hermes cron` change the store alone)
# ---------------------------------------------------------------------------

PROMPT_JOB = {"schedule": "0 18 * * *", "mode": "prompt", "prompt": "a sound", "deliver": "inbox"}


def by_hand(home: Path, name: str, change) -> None:
    with jobs_api.use_cron_store(home):
        change(job(home, name)["id"])


def spec_of(home: Path, name: str) -> dict:
    return S.yaml.safe_load((home / S.MANIFEST_DIR / name / S.MANIFEST_FILE).read_text(encoding="utf-8"))


def test_a_local_job_removed_by_hand_takes_its_directory_along(home: Path, capsys):
    write_job(home, "mine", {"schedule": "1h", "mode": "no_agent"})
    write_job(home, "other", {"schedule": "1h", "mode": "no_agent"})
    sync(home)
    by_hand(home, "mine", jobs_api.remove_job)
    assert S.main(["--home", str(home), "--check"]) == 1
    assert "would drop mine: its job was removed" in capsys.readouterr().out
    assert (home / S.MANIFEST_DIR / "mine").is_dir()
    plan, done = sync(home)
    assert done == ["dropped mine: its job was removed"] and plan.wrappers == ["drop wrapper scripts/cron/mine.sh"]
    assert not (home / S.MANIFEST_DIR / "mine").exists()
    assert sync(home)[1] == [] and [j["name"] for j in jobs_of(home)] == ["other"]


def test_a_repository_job_removed_by_hand_comes_back(home: Path, tmp_path: Path):
    write_job(home, "snap", {"schedule": "1h", "mode": "no_agent"}, link_from=tmp_path / "repo")
    sync(home)
    by_hand(home, "snap", jobs_api.remove_job)
    plan, done = sync(home)
    assert done == [f"created snap ({job(home, 'snap')['id']}, repo)"]


@pytest.mark.parametrize("left", [None, '{"jobs": null}', '{"jobs": []}'])
def test_a_store_that_lost_its_jobs_is_made_anew_from_the_directories(home: Path, left):
    """Deleted, damaged (the runtime repairs it to no jobs) or put back to before the jobs were made."""
    write_job(home, "mine", PROMPT_JOB, run=None)
    write_job(home, "once", {"schedule": "2099-01-01T09:00:00", "mode": "prompt", "prompt": "remind me"}, run=None)
    sync(home)
    store = home / "cron" / "jobs.json"
    store.unlink() if left is None else store.write_text(left)
    plan, done = sync(home)
    assert [d.split(" (")[0] for d in done] == ["created mine", "created once"] and spec_of(home, "mine") == PROMPT_JOB


def test_a_store_put_back_to_an_older_state_loses_no_directory(home: Path):
    write_job(home, "first", PROMPT_JOB, run=None)
    sync(home)
    older = (home / "cron" / "jobs.json").read_text(encoding="utf-8")
    write_job(home, "second", PROMPT_JOB, run=None)
    sync(home)
    (home / "cron" / "jobs.json").write_text(older, encoding="utf-8")
    plan, done = sync(home)
    assert [d.split(" (")[0] for d in done] == ["created second"]


def change_manifest(home: Path, name: str, **changes) -> None:
    (home / S.MANIFEST_DIR / name / S.MANIFEST_FILE).write_text(
        S.yaml.safe_dump({**spec_of(home, name), **changes}), encoding="utf-8")


@pytest.mark.parametrize("newer", [
    lambda home: change_manifest(home, "mine", schedule="0 19 * * *", prompt="newer"),
    lambda home: by_hand(home, "mine", lambda i: jobs_api.update_job(i, {"schedule": "0 19 * * *", "prompt": "newer"})),
])
def test_a_store_put_back_to_an_older_state_is_no_hand_edit(home: Path, newer):
    """The older record says what the job was before; what came later stands in the directory alone."""
    write_job(home, "mine", PROMPT_JOB, run=None)
    sync(home)
    older = (home / "cron" / "jobs.json").read_text(encoding="utf-8")
    newer(home)
    sync(home)
    (home / "cron" / "jobs.json").write_text(older, encoding="utf-8")
    sync(home)
    after = job(home, "mine")
    assert (after["schedule"]["expr"], after["prompt"]) == ("0 19 * * *", "newer")
    assert spec_of(home, "mine")["prompt"] == "newer" and sync(home)[1] == []


def test_a_store_put_back_to_before_a_pause_lifts_no_pause(home: Path):
    write_job(home, "mine", PROMPT_JOB, run=None)
    sync(home)
    older = (home / "cron" / "jobs.json").read_text(encoding="utf-8")
    change_manifest(home, "mine", paused=True)
    sync(home)
    (home / "cron" / "jobs.json").write_text(older, encoding="utf-8")
    sync(home)
    assert spec_of(home, "mine")["paused"] is True and not job(home, "mine")["enabled"]


@pytest.mark.parametrize("paused", [True, False])
def test_a_one_shot_that_never_ran_is_not_dropped_with_a_lost_store(home: Path, monkeypatch, paused):
    """It can run no more, which is said; its directory is all that is left of it. An output of a time when the job
    was another one does not count as its run."""
    write_job(home, "once", {**ONCE, **({"paused": True} if paused else {})}, run=None)
    sync(home)
    with jobs_api.use_cron_store(home):
        jobs_api.save_job_output(job(home, "once")["id"], "an earlier run, before it became a one-shot")
    (home / "cron" / "jobs.json").unlink()
    later = jobs_api._hermes_now() + timedelta(days=36500)
    monkeypatch.setattr(jobs_api, "_hermes_now", lambda: later)
    plan, done = sync(home)
    assert done == [] and "in the past" in plan.errors[0] and spec_of(home, "once")["prompt"] == "remind me"


def test_a_directory_written_anew_is_a_job_of_its_own(home: Path):
    write_job(home, "mine", {"schedule": "1h", "mode": "no_agent"})
    sync(home)
    S.drop_local(home, "mine")
    S.write_local(home, "mine", {"schedule": "1h", "mode": "no_agent"}, "#!/bin/sh\necho another\n")
    plan, done = sync(home)
    assert done == [f"created mine ({job(home, 'mine')['id']}, local)"]


def test_a_sync_never_acts_on_what_another_has_changed_meanwhile(home: Path, monkeypatch):
    """The installer's sync has seen that a job is gone; before it drops the directory, an agent registers a job
    of that name."""
    write_job(home, "mine", PROMPT_JOB, run=None)
    sync(home)
    by_hand(home, "mine", jobs_api.remove_job)
    planned, registered, apply = threading.Event(), threading.Event(), S.apply_plan

    def slow(plan, *args):
        if threading.current_thread().name == "installer":
            planned.set()
            registered.wait(1)
        return apply(plan, *args)

    def register():
        sync(home)
        S.write_local(home, "mine", {**PROMPT_JOB, "prompt": "another"}, None)
        sync(home)
        registered.set()

    monkeypatch.setattr(S, "apply_plan", slow)
    installer = threading.Thread(target=sync, args=(home,), name="installer")
    installer.start()
    assert planned.wait(10)
    agent = threading.Thread(target=register, name="agent")
    agent.start()
    installer.join(10)
    agent.join(10)
    assert spec_of(home, "mine")["prompt"] == job(home, "mine")["prompt"] == "another"


def test_a_directory_changed_since_its_job_was_removed_is_a_job_again(home: Path):
    path = write_job(home, "mine", PROMPT_JOB, run=None)
    sync(home)
    by_hand(home, "mine", jobs_api.remove_job)
    (path / S.MANIFEST_FILE).write_text(S.yaml.safe_dump({**PROMPT_JOB, "prompt": "another"}), encoding="utf-8")
    sync(home)
    assert job(home, "mine")["prompt"] == "another"


def test_a_job_that_lost_its_marker_is_not_taken_for_removed(home: Path):
    write_job(home, "mine", PROMPT_JOB, run=None)
    sync(home)
    by_hand(home, "mine", lambda i: jobs_api.update_job(i, {S.MARKER: None}))
    plan, done = sync(home)
    assert done == [] and "an unmanaged job of that name exists" in plan.conflicts[0]
    assert spec_of(home, "mine") == PROMPT_JOB
    assert "adopted" in S.adopt(home, "mine") and sync(home)[1] == []


def test_a_job_made_in_the_app_under_the_name_of_a_removed_one_is_the_persons(home: Path):
    write_job(home, "mine", PROMPT_JOB, run=None)
    sync(home)
    by_hand(home, "mine", jobs_api.remove_job)
    with jobs_api.use_cron_store(home):
        own = jobs_api.create_job("the person's", "1h", name="mine")
    plan, done = sync(home)
    assert done == ["dropped mine: its job was removed"] and plan.conflicts == []
    assert [j["id"] for j in jobs_of(home)] == [own["id"]] and sync(home)[1] == []


ONCE = {"schedule": "2099-01-01T09:00:00+00:00", "mode": "prompt", "prompt": "remind me"}


def cleared(home: Path, name: str, monkeypatch, *traces: str) -> None:
    """The runtime took the one-shot ``name`` off its store some days after its time, and left ``traces``."""
    with jobs_api.use_cron_store(home):
        found = job(home, name)["id"]
        for text in traces:
            path = jobs_api.save_job_output(found, text)
            os.utime(path, (datetime.fromisoformat(ONCE["schedule"]).timestamp() + 5,) * 2)
        jobs_api.save_jobs([j for j in jobs_api.load_jobs() if j["id"] != found], removed_ids={found})
    later = jobs_api._hermes_now() + timedelta(days=36500)
    monkeypatch.setattr(jobs_api, "_hermes_now", lambda: later)


def test_the_runtime_still_clears_a_finished_one_shot_and_leaves_its_output(home: Path):
    """What ``cleared`` stands for: a re-pin that changes this shows here."""
    write_job(home, "once", ONCE, run=None)
    sync(home)
    with jobs_api.use_cron_store(home):
        found = job(home, "once")["id"]
        jobs_api.save_job_output(found, "reminded")
        jobs_api.update_job(found, {"state": "completed", "enabled": False, "last_run_at": "2020-01-01T09:00:00+00:00"})
        records, gone = jobs_api.load_jobs(), set()
        assert jobs_api._sweep_completed_oneshots(records, jobs_api._hermes_now(), removed_ids=gone)
        assert gone == {found} and list((jobs_api.get_cron_output_dir() / found).iterdir())


def test_a_one_shot_the_runtime_cleared_goes_with_its_directory(home: Path, monkeypatch):
    """After its run, or after it was missed with the machine off: either leaves a trace from its time on."""
    write_job(home, "once", ONCE, run=None)
    write_job(home, "daily", PROMPT_JOB, run=None)
    sync(home)
    cleared(home, "once", monkeypatch, "reminded")
    plan, done = sync(home)
    assert done == ["dropped once: its job was removed"] and plan.errors == []


def test_a_hand_edit_of_a_local_job_is_written_into_its_manifest(home: Path):
    write_job(home, "mine", {**PROMPT_JOB, "context_from": ["self"], "paused": False}, run=None)
    sync(home)
    by_hand(home, "mine", lambda i: jobs_api.update_job(i, {
        "schedule": "every monday 9am", "prompt": "a bright sound", "deliver": "push", "repeat": {"times": 3, "completed": 0},
        "context_from": None, "enabled_toolsets": [], "attach_to_session": False, "catch_up": False}))
    plan, done = sync(home)
    assert done == [
        "took over mine: attach_to_session, catch_up, context_from, deliver, enabled_toolsets, prompt, repeat, "
        "schedule"]
    assert spec_of(home, "mine") == {
        "schedule": "every monday 9am", "mode": "prompt", "prompt": "a bright sound", "deliver": "push", "repeat": 3,
        "enabled_toolsets": [], "attach_to_session": False, "catch_up": False, "paused": False}
    after = job(home, "mine")
    assert after["schedule"]["expr"] == "0 9 * * 1" and after["prompt"] == "a bright sound"
    assert sync(home)[1] == []


@pytest.mark.parametrize("schedule", ["2099-01-01T09:00:00+00:00", "in 30m"])
def test_a_hand_edit_to_a_one_shot_is_kept_as_its_instant(home: Path, schedule):
    write_job(home, "mine", PROMPT_JOB, run=None)
    sync(home)
    by_hand(home, "mine", lambda i: jobs_api.update_job(i, {"schedule": schedule}))
    instant = job(home, "mine")["schedule"]["run_at"]
    plan, done = sync(home)
    assert done == ["took over mine: repeat, schedule"]
    assert spec_of(home, "mine")["schedule"] == instant and spec_of(home, "mine")["repeat"] == 1
    assert job(home, "mine")["schedule"]["run_at"] == instant and sync(home)[1] == []


def test_where_both_changed_the_manifest_wins_field_by_field(home: Path):
    path = write_job(home, "mine", PROMPT_JOB, run=None)
    sync(home)
    by_hand(home, "mine", lambda i: jobs_api.update_job(i, {"schedule": "0 19 * * *", "prompt": "the app's"}))
    (path / S.MANIFEST_FILE).write_text(S.yaml.safe_dump({**PROMPT_JOB, "prompt": "the manifest's"}), encoding="utf-8")
    plan, done = sync(home)
    assert done == ["took over mine: schedule", "updated mine: prompt"]
    assert spec_of(home, "mine") == {**PROMPT_JOB, "schedule": "0 19 * * *", "prompt": "the manifest's"}
    assert job(home, "mine")["schedule"]["expr"] == "0 19 * * *" and job(home, "mine")["prompt"] == "the manifest's"


def test_a_hand_edit_no_manifest_can_hold_is_reverted(home: Path):
    write_job(home, "mine", PROMPT_JOB, run=None)
    sync(home)
    (home / "scripts" / "x.sh").write_text("echo x\n")
    by_hand(home, "mine", lambda i: jobs_api.update_job(i, {"script": "x.sh", "prompt": ""}))  # a script and nothing to do
    plan, done = sync(home)
    assert done == ["updated mine: prompt, script"] and spec_of(home, "mine") == PROMPT_JOB


def test_a_pause_of_the_manifest_lifted_by_hand_stays_lifted(home: Path):
    write_job(home, "mine", {**PROMPT_JOB, "paused": True}, run=None)
    sync(home)
    by_hand(home, "mine", jobs_api.resume_job)
    plan, done = sync(home)
    assert done == ["took over mine: paused"] and spec_of(home, "mine") == PROMPT_JOB and job(home, "mine")["enabled"]


def test_the_record_holds_no_prompt_and_only_local_jobs(home: Path, tmp_path: Path):
    write_job(home, "mine", {**PROMPT_JOB, "prompt": "a private word"}, run=None)
    write_job(home, "snap", PROMPT_JOB, run=None, link_from=tmp_path / "repo")
    sync(home)
    record = home / S.STORE_DIR / S.RECORD_FILE
    assert list(json.loads(record.read_text())) == ["mine"] and "private" not in record.read_text()
    S.drop_local(home, "mine")
    sync(home)
    assert not record.exists()


@pytest.mark.parametrize("text", ["", "[]", '{"mine": 1}', '{"mine": {"job": "x", "definition": null}}'])
def test_a_record_that_cannot_be_read_takes_nothing_over(home: Path, text):
    write_job(home, "mine", PROMPT_JOB, run=None)
    sync(home)
    (home / S.STORE_DIR / S.RECORD_FILE).write_text(text)
    by_hand(home, "mine", jobs_api.remove_job)
    assert sync(home)[1] == [f"created mine ({job(home, 'mine')['id']}, local)"]


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def test_the_cli_walks_every_profile_with_a_cron_d(tmp_path: Path, monkeypatch, capsys):
    monkeypatch.setenv("HERMES_DIR", str(tmp_path))
    a = tmp_path / "profiles" / "assistant"
    b = tmp_path / "profiles" / "writer"
    (a / "scripts").mkdir(parents=True)
    (b / "scripts").mkdir(parents=True)
    write_job(a, "snap", {"schedule": "1h", "mode": "no_agent"})
    assert S.main([]) == 0
    out = capsys.readouterr().out
    assert "[assistant]" in out and "created snap" in out and "[writer]" not in out
    assert S.main(["validate"]) == 0
    assert "ok snap (no_agent, local)" in capsys.readouterr().out


def test_add_and_remove_from_the_cli(home: Path, monkeypatch, capsys, tmp_path: Path):
    script = tmp_path / "run.sh"
    script.write_text("#!/bin/sh\necho x\n")
    monkeypatch.setattr("sys.stdin", io.StringIO(json.dumps({"schedule": "1h", "mode": "no_agent"})))
    assert S.main(["--home", str(home), "add", "job", "--run-script", str(script)]) == 0
    assert (home / S.MANIFEST_DIR / "job" / S.RUN_SCRIPT).read_text() == "#!/bin/sh\necho x\n"
    assert S.main(["--home", str(home), "remove", "job"]) == 0
    assert not (home / S.MANIFEST_DIR / "job").exists()
    assert S.main(["--home", str(home), "remove", "job"]) == 1
    assert "no such local job" in capsys.readouterr().err
