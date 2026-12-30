#!/usr/bin/env python3
"""cron-sync — reconcile a profile's ``cron.d/`` manifests into Hermes' cron store.

A tracked cron job is a directory ``<HERMES_HOME>/cron.d/<name>/`` holding ``job.yaml``
(schedule, mode, prompt, skills, delivery) and, when the job runs a script, an executable
``run.sh``. The directory is a link into a repository (public or private) or a real directory
the profile wrote for itself; cron-sync records which it was. Hermes' ``jobs.json`` is only
ever derived from these directories, never edited by hand:

  * every manifest has exactly one job carrying ``managed.manifest == <name>``; it is created
    when missing and its definition fields are rewritten when they differ from the manifest;
  * a managed job whose manifest is gone is paused with reason ``ORPHAN_REASON`` (removed only
    with ``--prune``), and resumed when the manifest returns;
  * a job without a ``managed`` marker is never touched; one that shares a manifest's name is
    reported as a conflict until ``adopt`` stamps the marker on it;
  * what a person does to a job of the profile's own in the app, or with ``hermes cron``, goes into
    its directory first: a removed job takes the directory along, a changed one is written into it.

Hermes' scheduler runs only a script inside ``<HERMES_HOME>/scripts`` (real paths, no links),
so each ``run.sh`` is reached through a generated wrapper ``scripts/cron/<name>.sh``.

Run on ``hermes-python`` (the runtime's ``cron.jobs`` API does the writes under its lock).
The shape every manifest kind shares (names, sources, wrappers, the marker) is ``manifestlib``.
"""

from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import os
import shutil
import sys
from contextlib import contextmanager
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any, Callable, Iterator, Optional


def _load_sibling(name: str, filename: str):
    if name not in sys.modules:
        spec = importlib.util.spec_from_file_location(name, Path(__file__).resolve().parent / filename)
        module = importlib.util.module_from_spec(spec)
        sys.modules[name] = module
        spec.loader.exec_module(module)
    return sys.modules[name]


lib = _load_sibling("hermes_manifestlib", "manifestlib.py")
yaml = lib.yaml
ManifestError = lib.ManifestError
MARKER = lib.MARKER
NAME_RE = lib.NAME_RE

MANIFEST_DIR = "cron.d"
MANIFEST_FILE = "job.yaml"
RUN_SCRIPT = "run.sh"
WRAPPER_DIR = "cron"
STORE_DIR = "cron"  # the runtime's, in the home
RECORD_FILE = "last-sync.json"  # beside the store: what the last sync left there for each local manifest
ORPHAN_REASON = "cron-sync: manifest removed"
MANIFEST_PAUSE_REASON = "cron-sync: paused by manifest"
OWN_PAUSE_REASONS = frozenset({ORPHAN_REASON, MANIFEST_PAUSE_REASON})
MODES = ("no_agent", "prompt", "monitor")
# The runtime's Inbox delivery target (cron/inbox.py): it files an agent run's session, so a
# script-only job cannot name it. The runtime is not imported here; the rule is kept in step by hand.
INBOX_TARGET = "inbox"
KNOWN_KEYS = frozenset({
    "schedule", "mode", "prompt", "skills", "deliver", "failure_deliver", "repeat", "paused",
    "monitor_url", "workdir", "context_from", "enabled_toolsets", "attach_to_session", "origin",
    "timezone", "catch_up", "jitter_seconds", "wrap_response",
})
# Keys only a profile's own (local) manifest may carry: they name the conversation the job was
# asked in, so a tracked manifest never holds them (test_cron_manifests refuses it).
LOCAL_ONLY_KEYS = frozenset({"origin"})
# The job-record fields a manifest owns; everything else (run state, counters, origin) is Hermes'.
DEFINITION_FIELDS = (
    "schedule", "no_agent", "script", "monitor_script", "monitor_url", "prompt", "skills",
    "deliver", "failure_deliver", "repeat", "workdir", "context_from", "enabled_toolsets",
    "attach_to_session", "timezone", "catch_up", "jitter_seconds", "wrap_response",
)
# Of these, the ones with a mode or a file behind them: changed on the job alone, a manifest cannot hold
# them, so there the manifest wins.
SHAPE_FIELDS = frozenset({"no_agent", "script", "monitor_script", "monitor_url"})


@dataclass
class Manifest:
    name: str
    path: Path
    source: str  # "repo" (the directory is a link) or "local" (a real directory)
    spec: dict[str, Any]
    run_script: Optional[Path]

    @property
    def mode(self) -> str:
        return self.spec["mode"]

    @property
    def paused(self) -> Optional[bool]:
        return self.spec.get("paused")

    def wrapper_name(self) -> str:
        return f"{WRAPPER_DIR}/{self.name}.sh"

    def definition(self) -> dict[str, Any]:
        """The job-record fields this manifest asks for (the comparison and update payload)."""
        script = self.wrapper_name() if self.run_script else None
        spec = self.spec
        return {
            "schedule": spec["schedule"],
            "no_agent": self.mode == "no_agent",
            "script": script if self.mode != "monitor" else None,
            "monitor_script": script if self.mode == "monitor" else None,
            "monitor_url": spec.get("monitor_url") if self.mode == "monitor" else None,
            "prompt": (spec.get("prompt") or "").strip(),
            "skills": list(spec.get("skills") or []),
            "deliver": spec.get("deliver") or "local",
            "failure_deliver": spec.get("failure_deliver"),
            "repeat": spec.get("repeat"),
            "workdir": spec.get("workdir"),
            "context_from": list(spec["context_from"]) if spec.get("context_from") else None,
            "enabled_toolsets": list(spec["enabled_toolsets"]) if spec.get("enabled_toolsets") is not None else None,
            "attach_to_session": spec.get("attach_to_session"),
            "timezone": spec.get("timezone"),
            "catch_up": spec.get("catch_up"),
            "jitter_seconds": spec.get("jitter_seconds"),
            "wrap_response": spec.get("wrap_response"),
        }


# ---------------------------------------------------------------------------
# Manifests
# ---------------------------------------------------------------------------

_text = lib.text_field


def validate_spec(name: str, spec: Any, run_script: Optional[Path]) -> dict[str, Any]:
    """Check one manifest's shape against the invariants Hermes enforces at create time (and a
    few this layout adds), so a broken manifest fails here with its name rather than at the
    runtime's API with a job id. Returns the cleaned spec."""
    lib.check_name(name)
    if not isinstance(spec, dict):
        raise ManifestError(f"{name}: {MANIFEST_FILE} must be a mapping")
    unknown = sorted(set(spec) - KNOWN_KEYS)
    if unknown:
        raise ManifestError(f"{name}: unknown key(s) {', '.join(unknown)}")
    clean: dict[str, Any] = {}
    schedule = _text(spec.get("schedule"), "schedule", name)
    if not schedule:
        raise ManifestError(f"{name}: `schedule` is required")
    if schedule.lower().startswith("in "):
        raise ManifestError(
            f"{name}: relative one-shot schedules (`in 30m`) re-derive on every sync; use a timestamp")
    clean["schedule"] = schedule
    mode = spec.get("mode")
    if mode not in MODES:
        raise ManifestError(f"{name}: `mode` must be one of {', '.join(MODES)}")
    clean["mode"] = mode
    prompt = _text(spec.get("prompt"), "prompt", name)
    skills = lib.string_list(spec.get("skills"), "skills", name)
    monitor_url = _text(spec.get("monitor_url"), "monitor_url", name)
    if mode == "no_agent":
        if run_script is None:
            raise ManifestError(f"{name}: mode no_agent needs {RUN_SCRIPT} (the script is the job)")
        if prompt or skills:
            raise ManifestError(f"{name}: mode no_agent runs no model; drop `prompt` and `skills`")
        if monitor_url:
            raise ManifestError(f"{name}: `monitor_url` belongs to mode monitor")
    else:
        if not prompt and not skills:
            raise ManifestError(f"{name}: mode {mode} needs `prompt` or `skills`")
        if mode == "monitor":
            if bool(run_script) == bool(monitor_url):
                raise ManifestError(
                    f"{name}: mode monitor needs exactly one of {RUN_SCRIPT} or `monitor_url`")
            if monitor_url and not monitor_url.lower().startswith(("http://", "https://")):
                raise ManifestError(f"{name}: `monitor_url` must be http(s)")
        elif monitor_url:
            raise ManifestError(f"{name}: `monitor_url` belongs to mode monitor")
    if prompt:
        clean["prompt"] = prompt
    if skills:
        clean["skills"] = skills
    if monitor_url:
        clean["monitor_url"] = monitor_url
    for key in ("deliver", "failure_deliver", "workdir", "timezone"):
        value = _text(spec.get(key), key, name)
        if value:
            clean[key] = value
    if mode == "no_agent" and any(
            part.strip().lower() == INBOX_TARGET
            for key in ("deliver", "failure_deliver") for part in clean.get(key, "").split(",")):
        raise ManifestError(
            f"{name}: deliver 'inbox' needs an agent run: a no_agent (script-only) job writes no run "
            "session for the Inbox to file, so every fire would fail delivery; use 'push', 'local' or a "
            "platform target instead")
    for key in ("repeat", "jitter_seconds"):
        value = spec.get(key)
        if value is not None:
            if not isinstance(value, int) or isinstance(value, bool) or value < 1:
                raise ManifestError(f"{name}: `{key}` must be a positive integer")
            clean[key] = value
    for key in ("paused", "attach_to_session", "catch_up", "wrap_response"):
        value = lib.bool_field(spec.get(key), key, name)
        if value is not None:
            clean[key] = value
    for key in ("context_from", "enabled_toolsets"):
        value = lib.string_list(spec.get(key), key, name)
        if value is not None:
            clean[key] = value  # [] is kept: an explicit zero-tool allowlist
    if mode == "no_agent" and (clean.get("context_from") or clean.get("enabled_toolsets") is not None
                               or clean.get("attach_to_session") is not None):
        raise ManifestError(
            f"{name}: mode no_agent runs no model; drop `context_from`, `enabled_toolsets`, "
            "`attach_to_session`")
    origin = spec.get("origin")
    if origin is not None:
        if not isinstance(origin, dict) or not origin.get("platform") or not origin.get("chat_id"):
            raise ManifestError(f"{name}: `origin` must be a mapping with `platform` and `chat_id`")
        clean["origin"] = {k: (None if v is None else str(v)) for k, v in origin.items()}
    return clean


def load_manifest(directory: Path) -> Manifest:
    name = directory.name
    spec = lib.read_spec(directory, MANIFEST_FILE)
    run = lib.executable_script(directory, RUN_SCRIPT)
    clean = validate_spec(name, spec, run)
    return Manifest(name=name, path=directory, source=lib.source_of(directory), spec=clean, run_script=run)


def load_manifests(home: Path) -> tuple[list[Manifest], list[str]]:
    """Every manifest under ``<home>/cron.d``, plus the errors of the ones that cannot load (a
    broken manifest never blocks the others, and never pauses its job as an orphan)."""
    manifests: list[Manifest] = []
    errors: list[str] = []
    for child, error in lib.iter_manifest_dirs(home / MANIFEST_DIR, "job"):
        if error:
            errors.append(error)
            continue
        try:
            manifests.append(load_manifest(child))
        except ManifestError as exc:
            errors.append(str(exc))
    return manifests, errors


# ---------------------------------------------------------------------------
# Wrappers
# ---------------------------------------------------------------------------

def wrapper_text(name: str) -> str:
    """``scripts/cron/<name>.sh``: exports the owning profile's home and execs the manifest's
    run.sh under it (``manifestlib.wrapper_text``)."""
    return lib.wrapper_text("cron-sync", MANIFEST_DIR, name, RUN_SCRIPT)


def sync_wrappers(home: Path, manifests: list[Manifest], broken: set[str], write: bool) -> list[str]:
    """Write ``scripts/cron/<name>.sh`` for every manifest with a run script and drop the ones
    no manifest names any more. A manifest in trouble (``broken``) keeps the wrapper it has: its job is
    left as it was and may still run it. Returns the changes (made, or pending under --check)."""
    wanted = {f"{m.name}.sh": wrapper_text(m.name) for m in manifests if m.run_script}
    for name in broken:
        if (home / "scripts" / WRAPPER_DIR / f"{name}.sh").is_file():
            wanted[f"{name}.sh"] = wrapper_text(name)
    return lib.sync_wrappers(home, WRAPPER_DIR, wanted, write)


# ---------------------------------------------------------------------------
# Reconciliation
# ---------------------------------------------------------------------------

@dataclass
class Taken:
    """A local manifest as its job was changed by hand: ``spec`` is what its file will say."""
    manifest: Manifest
    spec: dict[str, Any]
    fields: list[str]


@dataclass
class Plan:
    home: Path
    drop: list[Manifest] = field(default_factory=list)
    take: list[Taken] = field(default_factory=list)
    create: list[Manifest] = field(default_factory=list)
    update: list[tuple[Manifest, dict[str, Any], dict[str, Any]]] = field(default_factory=list)
    pause: list[tuple[Manifest, dict[str, Any]]] = field(default_factory=list)
    resume: list[tuple[Manifest, dict[str, Any]]] = field(default_factory=list)
    restamp: list[tuple[Manifest, dict[str, Any]]] = field(default_factory=list)
    orphan_pause: list[dict[str, Any]] = field(default_factory=list)
    orphan_remove: list[dict[str, Any]] = field(default_factory=list)
    conflicts: list[str] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)
    wrappers: list[str] = field(default_factory=list)
    skipped: list[str] = field(default_factory=list)

    def pending(self) -> bool:
        return bool(
            self.drop or self.take or self.create or self.update or self.pause or self.resume
            or self.restamp or self.orphan_pause or self.orphan_remove or self.wrappers)

    def failed(self) -> bool:
        return bool(self.conflicts or self.errors)

    def troubled(self) -> set[str]:
        """The manifests with an error or a conflict: every finding begins with its manifest's name."""
        return {finding.split(":", 1)[0] for finding in self.errors + self.conflicts}


def _runtime():
    """The runtime's cron API, imported late so a manifest-only command (``add``, ``validate``)
    needs no Hermes."""
    from cron import jobs  # hermes-agent on sys.path (hermes-python)
    return jobs


def _marker(manifest: Manifest, now: str) -> dict[str, str]:
    return lib.marker(manifest.name, manifest.source, now)


def _plain(schedule: Any) -> Any:
    """A schedule as two of them compare: a one-shot is its instant, whatever it was asked for as."""
    if isinstance(schedule, dict) and schedule.get("kind") == "once":
        return {"kind": "once", "run_at": schedule.get("run_at")}
    return schedule


def _stored_definition(job: dict[str, Any]) -> dict[str, Any]:
    """The job's current definition in the manifest's terms, so the two compare directly."""
    return {
        "schedule": _plain(job.get("schedule")),
        "no_agent": bool(job.get("no_agent")),
        "script": job.get("script") or None,
        "monitor_script": job.get("monitor_script") or None,
        "monitor_url": job.get("monitor_url") or None,
        "prompt": (job.get("prompt") or "").strip(),
        "skills": list(job.get("skills") or []),
        "deliver": job.get("deliver") or "local",
        "failure_deliver": job.get("failure_deliver") or None,
        "repeat": (job.get("repeat") or {}).get("times"),
        "workdir": job.get("workdir") or None,
        "context_from": list(job["context_from"]) if job.get("context_from") else None,
        "enabled_toolsets": list(job["enabled_toolsets"]) if job.get("enabled_toolsets") is not None else None,
        "attach_to_session": job.get("attach_to_session"),
        "timezone": job.get("timezone") or None,
        "catch_up": job.get("catch_up"),
        "jitter_seconds": job.get("jitter_seconds") or None,
        "wrap_response": job.get("wrap_response"),
    }


def _desired(manifest: Manifest, jobs_api) -> dict[str, Any]:
    """The definition the manifest asks for, in the store's terms (its schedule as the runtime reads it)."""
    desired = manifest.definition()
    desired["schedule"] = _plain(jobs_api.parse_schedule(desired["schedule"], timezone=desired["timezone"]))
    if desired["schedule"].get("kind") == "once" and desired["repeat"] is None:
        desired["repeat"] = 1  # what create_job derives for a one-shot
    return desired


def _is_over(schedule: dict[str, Any], jobs_api) -> bool:
    """Whether a one-shot's time has passed: the runtime makes and resumes no such job."""
    return schedule.get("kind") == "once" and jobs_api.compute_next_run(schedule) is None


def _diff(manifest: Manifest, job: dict[str, Any], jobs_api) -> dict[str, Any]:
    """The update payload that brings ``job`` to the manifest: empty when nothing differs."""
    desired, stored = _desired(manifest, jobs_api), _stored_definition(job)
    updates = {key: desired[key] for key in DEFINITION_FIELDS if desired[key] != stored[key]}
    if "schedule" in updates:
        updates["schedule"] = manifest.spec["schedule"]  # the runtime reads it itself
    return updates


def _is_paused(job: dict[str, Any]) -> bool:
    return not job.get("enabled", True)


def _is_finished(job: dict[str, Any], jobs_api) -> bool:
    """Whether the runtime refuses to pause ``job`` as finished: terminal and not a recurring job
    stuck in an error that clears. Every runtime refuses it (``pause_job`` goes through
    ``update_job``, which will not turn a terminal job into a paused one). A runtime without
    the two predicates skips nothing."""
    is_terminal = getattr(jobs_api, "is_terminal_job", None)
    is_recoverable = getattr(jobs_api, "_is_recoverable_error_job", None)
    if is_terminal is None or is_recoverable is None:
        return False
    return is_terminal(job) and not is_recoverable(job)


def _readable(manifests: list[Manifest], errors: list[str], jobs_api) -> list[Manifest]:
    """The manifests whose schedule the runtime can read. Another is an error of its own, as one that
    cannot load is."""
    readable: list[Manifest] = []
    for manifest in manifests:
        try:
            jobs_api.parse_schedule(manifest.spec["schedule"], timezone=manifest.spec.get("timezone"))
        except ValueError as exc:
            errors.append(f"{manifest.name}: {exc}")
        else:
            readable.append(manifest)
    return readable


def build_plan(home: Path, manifests: list[Manifest], errors: list[str], jobs: list[dict[str, Any]],
               jobs_api, *, prune: bool) -> Plan:
    plan = Plan(home=home, errors=list(errors))
    managed: dict[str, list[dict[str, Any]]] = {}
    for job in jobs:
        marker = job.get(MARKER)
        if isinstance(marker, dict) and marker.get("manifest"):
            managed.setdefault(str(marker["manifest"]), []).append(job)
    by_manifest: dict[str, dict[str, Any]] = {}
    for name, found in managed.items():
        if len(found) == 1:
            by_manifest[name] = found[0]
        else:  # two jobs claim one manifest (a crashed create, a doubled adopt): a person decides
            ids = ", ".join(j["id"] for j in found)
            plan.conflicts.append(
                f"{name}: {len(found)} jobs carry its marker ({ids}); remove all but one with `hermes cron remove`")
    unmanaged_by_name: dict[str, list[dict[str, Any]]] = {}
    for job in jobs:
        if not isinstance(job.get(MARKER), dict):
            unmanaged_by_name.setdefault(str(job.get("name") or ""), []).append(job)

    for manifest in manifests:
        if len(managed.get(manifest.name, ())) > 1:
            continue
        job = by_manifest.pop(manifest.name, None)
        if job is None:
            same_name = unmanaged_by_name.get(manifest.name)
            if same_name:
                ids = ", ".join(j["id"] for j in same_name)
                plan.conflicts.append(
                    f"{manifest.name}: an unmanaged job of that name exists ({ids}); "
                    f"`cron-sync adopt {manifest.name}` takes it over, or rename one of them")
                continue
            plan.create.append(manifest)
            continue
        updates = _diff(manifest, job, jobs_api)
        if updates:
            plan.update.append((manifest, job, updates))
        if job[MARKER].get("source") != manifest.source:
            plan.restamp.append((manifest, job))
        paused = _is_paused(job)
        if manifest.paused is True and not paused:
            if _is_finished(job, jobs_api):
                plan.skipped.append(f"{manifest.name}: pause skipped, the job has finished")
            else:
                plan.pause.append((manifest, job))
        elif manifest.paused is False and paused:
            plan.resume.append((manifest, job))
        elif manifest.paused is None and paused and job.get("paused_reason") in OWN_PAUSE_REASONS:
            plan.resume.append((manifest, job))  # a pause of the sync's own is the sync's to lift

    failed_names = {e.split(":", 1)[0] for e in errors}
    for name, job in by_manifest.items():
        if name in failed_names:
            continue  # a manifest that failed to load is not gone
        if prune:
            plan.orphan_remove.append(job)
        elif _is_finished(job, jobs_api):
            plan.skipped.append(f"{name}: orphan pause skipped, the job has finished ({job['id']})")
        elif not (_is_paused(job) and job.get("paused_reason") == ORPHAN_REASON):
            plan.orphan_pause.append(job)
    return plan


@contextmanager
def _own_trouble(plan: Plan, name: str) -> Iterator[None]:
    """One manifest's change. What the runtime refuses (a one-shot whose time is past, a job with nothing
    to run) is that manifest's error; the others go on."""
    try:
        yield
    except ValueError as exc:
        plan.errors.append(f"{name}: {exc}")


def apply_plan(plan: Plan, jobs_api, now: str) -> list[str]:
    done: list[str] = []
    for manifest in plan.drop:
        shutil.rmtree(manifest.path, ignore_errors=True)
        done.append(f"dropped {manifest.name}: its job was removed")
    for taken in plan.take:
        (taken.manifest.path / MANIFEST_FILE).write_text(
            yaml.safe_dump(taken.spec, sort_keys=False, allow_unicode=True), encoding="utf-8")
        done.append(f"took over {taken.manifest.name}: {', '.join(taken.fields)}")
    for manifest in plan.create:
        d = manifest.definition()
        kwargs: dict[str, Any] = dict(
            prompt=d["prompt"], schedule=d["schedule"], name=manifest.name, repeat=d["repeat"],
            deliver=d["deliver"], skills=d["skills"], script=d["script"], no_agent=d["no_agent"],
            monitor_script=d["monitor_script"], monitor_url=d["monitor_url"],
            failure_deliver=d["failure_deliver"], workdir=d["workdir"],
            context_from=d["context_from"], enabled_toolsets=d["enabled_toolsets"],
            attach_to_session=d["attach_to_session"], timezone=d["timezone"], catch_up=d["catch_up"],
            jitter_seconds=d["jitter_seconds"], wrap_response=d["wrap_response"],
            origin=manifest.spec.get("origin"),
        )
        if manifest.paused is True:
            kwargs.update(paused=True, paused_reason=MANIFEST_PAUSE_REASON)
        with _own_trouble(plan, manifest.name):
            job = jobs_api.create_job(**kwargs)
            jobs_api.update_job(job["id"], {MARKER: _marker(manifest, now)})
            done.append(f"created {manifest.name} ({job['id']}, {manifest.source})")
    for manifest, job, updates in plan.update:
        with _own_trouble(plan, manifest.name):
            if "schedule" in updates and _is_over(_desired(manifest, jobs_api)["schedule"], jobs_api):
                # for a paused job the runtime would take it, and refuse its resume only
                raise ValueError(f"one-shot time {updates['schedule']} is in the past")
            jobs_api.update_job(job["id"], {**updates, MARKER: _marker(manifest, now)})
            done.append(f"updated {manifest.name}: {', '.join(sorted(updates))}")
    refused = plan.troubled()  # a job whose new definition was refused stays as it was, its pause included
    restamp, pause, resume = ([pair for pair in pairs if pair[0].name not in refused]
                              for pairs in (plan.restamp, plan.pause, plan.resume))
    for manifest, job in restamp:
        jobs_api.update_job(job["id"], {MARKER: _marker(manifest, now)})
        done.append(f"restamped {manifest.name} as {manifest.source}")
    for manifest, job in pause:
        with _own_trouble(plan, manifest.name):
            jobs_api.pause_job(job["id"], MANIFEST_PAUSE_REASON)
            done.append(f"paused {manifest.name} (manifest)")
    for manifest, job in resume:
        with _own_trouble(plan, manifest.name):
            jobs_api.resume_job(job["id"])
            done.append(f"resumed {manifest.name}")
    for job in plan.orphan_pause:
        jobs_api.pause_job(job["id"], ORPHAN_REASON)
        done.append(f"paused orphan {job['name']} ({job['id']}): manifest removed")
    for job in plan.orphan_remove:
        jobs_api.remove_job(job["id"])
        done.append(f"removed orphan {job['name']} ({job['id']})")
    return done


def render(plan: Plan, done: Optional[list[str]]) -> str:
    lines: list[str] = []
    lines.extend(f"ERROR manifest {e}" for e in plan.errors)
    lines.extend(f"CONFLICT {c}" for c in plan.conflicts)
    lines.extend(f"SKIPPED {s}" for s in plan.skipped)
    if done is not None:
        lines.extend(f"  {d}" for d in done)
        lines.extend(f"  {w}" for w in plan.wrappers)
        if not done and not plan.wrappers and not plan.failed():
            lines.append("  in sync")
        return "\n".join(lines)
    lines.extend(f"  would drop {m.name}: its job was removed" for m in plan.drop)
    lines.extend(f"  would take over {t.manifest.name}: {', '.join(t.fields)}" for t in plan.take)
    lines.extend(f"  would create {m.name} ({m.source})" for m in plan.create)
    lines.extend(f"  would update {m.name}: {', '.join(sorted(u))}" for m, _j, u in plan.update)
    lines.extend(f"  would restamp {m.name} as {m.source}" for m, _j in plan.restamp)
    lines.extend(f"  would pause {m.name} (manifest)" for m, _j in plan.pause)
    lines.extend(f"  would resume {m.name}" for m, _j in plan.resume)
    lines.extend(f"  would pause orphan {j['name']} ({j['id']})" for j in plan.orphan_pause)
    lines.extend(f"  would remove orphan {j['name']} ({j['id']})" for j in plan.orphan_remove)
    lines.extend(f"  would write {w}" for w in plan.wrappers)
    if not plan.pending() and not plan.failed():
        lines.append("  in sync")
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# What happened to a local job outside its manifest
# ---------------------------------------------------------------------------

def _prints(definition: dict[str, Any]) -> dict[str, str]:
    """A print of each field: the record is compared, never read back, so it need not repeat a prompt."""
    return {key: hashlib.sha256(json.dumps(value, sort_keys=True).encode("utf-8")).hexdigest()[:16]
            for key, value in definition.items()}


def read_record(home: Path) -> dict[str, dict[str, Any]]:
    """What the last sync left in the store for each local manifest: ``{name: {"job", "synced_at", "dir",
    "definition", "paused"}}``, the job's id, the stamp in its marker, the inode of the directory it was
    made from, and what the manifest asked for."""
    try:
        record = json.loads((home / STORE_DIR / RECORD_FILE).read_text(encoding="utf-8"))
        return {name: seen for name, seen in record.items() if seen["job"] and isinstance(seen["definition"], dict)}
    except (OSError, ValueError, AttributeError, KeyError, TypeError):
        return {}  # unreadable: nothing is taken over, as at a first sync


def _save_record(home: Path, record: dict[str, dict[str, Any]]) -> None:
    path = home / STORE_DIR / RECORD_FILE
    if not record:
        path.unlink(missing_ok=True)
        return
    draft = path.with_suffix(".tmp")
    draft.write_text(json.dumps(record, indent=1, sort_keys=True), encoding="utf-8")
    os.replace(draft, path)


def write_record(plan: Plan, manifests: list[Manifest], last: dict[str, dict[str, Any]], jobs_api,
                 now: str) -> None:
    """Keep what this sync leaves in the store. A manifest in trouble keeps what stood there before.

    Two things tell a later sync a person's change from a store that was damaged or put back to an older
    state. A job is stamped anew whenever its entry here changes, so that an older copy of it shows. And it
    gets its output directory now, not at its first run: the runtime removes that together with the job."""
    troubled = plan.troubled()
    record = {name: seen for name, seen in last.items() if name in troubled}
    jobs = {marker["manifest"]: job for job in jobs_api.load_jobs() if (marker := lib.marker_of(job))}
    for manifest in manifests:
        job = jobs.get(manifest.name)
        if job is None or manifest.source != "local" or manifest.name in troubled:
            continue
        entry = {"job": job["id"], "dir": manifest.path.stat().st_ino, "paused": manifest.paused is True,
                 "definition": _prints(_desired(manifest, jobs_api))}
        seen, stamp = last.get(manifest.name), job[MARKER].get("synced_at")
        changed = entry != {key: (seen or {}).get(key) for key in entry}
        if changed and stamp != now and not _is_finished(job, jobs_api):
            jobs_api.update_job(job["id"], {MARKER: _marker(manifest, now)})
            stamp = now
        record[manifest.name] = {**entry, "synced_at": stamp}
        (jobs_api.get_cron_output_dir() / job["id"]).mkdir(mode=0o700, parents=True, exist_ok=True)
    if record != last:
        _save_record(plan.home, record)


def _is_gone(manifest: Manifest, seen: dict[str, Any], jobs: list[dict[str, Any]], jobs_api) -> bool:
    """Whether the job on record was removed: by a person, whose removal takes its output directory along, or
    by the runtime, which clears a one-shot after its run, or once it missed its time, and leaves a trace of
    either there. A job that is missing otherwise was lost with its store and is to be made anew. So is one
    whose directory is no longer the one on record, or asks for something else by now."""
    desired = _desired(manifest, jobs_api)
    if (any(job["id"] == seen["job"] for job in jobs) or manifest.path.stat().st_ino != seen.get("dir")
            or _prints(desired) != seen["definition"]):
        return False
    output = jobs_api.get_cron_output_dir() / str(seen["job"])
    if not output.exists():
        return True
    at = desired["schedule"].get("run_at")  # a one-shot's
    return at is not None and any(
        trace.stat().st_mtime >= datetime.fromisoformat(at).timestamp() for trace in output.iterdir())


def _schedule_text(schedule: Any, jobs_api) -> Optional[str]:
    """How a manifest writes the schedule a job holds: a text the runtime reads as that very schedule."""
    for key in ("display", "expr", "run_at"):
        text = (schedule or {}).get(key)
        try:
            if text and _plain(jobs_api.parse_schedule(text)) == schedule:
                return text
        except ValueError:
            continue
    return None


def _take_over(manifest: Manifest, job: dict[str, Any], seen: dict[str, Any], jobs_api) -> Optional[Taken]:
    """``manifest`` with what was changed on its job since the last sync, or None when that is nothing, or
    nothing a manifest can hold. A field the manifest changed as well stays the manifest's, and a job that
    carries another stamp than the one on record is an older copy of it: there the manifest is right."""
    if job[MARKER].get("synced_at") != seen.get("synced_at"):
        return None
    stored, was = _stored_definition(job), seen["definition"]
    has, asks = _prints(stored), _prints(_desired(manifest, jobs_api))
    changed = {key: stored[key] for key in DEFINITION_FIELDS
               if key not in SHAPE_FIELDS and has[key] != was.get(key) and asks[key] == was.get(key)}
    schedule = _schedule_text(changed.pop("schedule", None), jobs_api)
    if schedule:
        changed["schedule"] = schedule
    spec, fields = dict(lib.read_spec(manifest.path, MANIFEST_FILE)), list(changed)
    for key, value in changed.items():
        if value is None or (value in ("", []) and key != "enabled_toolsets"):  # [] there: no tool at all
            spec.pop(key, None)
        else:
            spec[key] = value
    if manifest.paused is True and seen.get("paused") is True and not _is_paused(job):
        del spec["paused"]
        fields.append("paused")
    if not fields:
        return None
    try:
        clean = validate_spec(manifest.name, spec, manifest.run_script)
    except ManifestError:
        return None
    return Taken(Manifest(manifest.name, manifest.path, manifest.source, clean, manifest.run_script),
                 spec, sorted(fields))


def follow_jobs(manifests: list[Manifest], jobs: list[dict[str, Any]], last: dict[str, dict[str, Any]],
                jobs_api) -> tuple[list[Manifest], list[Manifest], list[Taken]]:
    """The manifests the sync goes on with, those to drop and those to rewrite, after what was done to a
    local job outside its manifest since the last sync. A person removes, changes or resumes a job in the
    app or with ``hermes cron``, which touch the store alone, and the runtime clears a finished one-shot
    by itself: without this the next sync would undo the one and stumble over the other. A manifest of a
    repository follows nothing: the repository says what its job is."""
    kept: list[Manifest] = []
    drop: list[Manifest] = []
    take: list[Taken] = []
    for manifest in manifests:
        seen = last.get(manifest.name) if manifest.source == "local" else None
        if seen is not None:
            own = [j for j in jobs if (lib.marker_of(j) or {}).get("manifest") == manifest.name]
            if not own and _is_gone(manifest, seen, jobs, jobs_api):
                drop.append(manifest)
                continue
            taken = _take_over(manifest, own[0], seen, jobs_api) if len(own) == 1 else None
            if taken:
                take.append(taken)
                manifest = taken.manifest
        kept.append(manifest)
    return kept, drop, take


def _with_home(home: Path, fn: Callable[[Any], Any]) -> Any:
    """Run ``fn(jobs_api)`` with the runtime pointed at ``home``: its cron store and the
    ``HERMES_HOME`` the rest of the runtime reads, without touching the process environment."""
    jobs_api = _runtime()

    def run():
        with jobs_api.use_cron_store(home):
            return fn(jobs_api)

    return lib.with_home(home, run)


def sync_home(home: Path, *, check: bool, prune: bool) -> tuple[Plan, Optional[list[str]]]:
    """Reconcile one profile home. Under ``check`` nothing is written and the plan says what
    would be; otherwise the loadable manifests are applied even when another one failed (the
    failure is reported, and the exit status says so). The store's lock is held from the first read to
    the last write: another sync (an agent's beside the installer's) or the app would otherwise change
    what this one has already decided on."""
    home = home.expanduser().resolve()

    def run(jobs_api):
        with jobs_api._jobs_lock():
            last = read_record(home)
            loaded, errors = load_manifests(home)
            loaded = _readable(loaded, errors, jobs_api)
            jobs = jobs_api.load_jobs()
            manifests, drop, take = follow_jobs(loaded, jobs, last, jobs_api)
            plan = build_plan(home, manifests, errors, jobs, jobs_api, prune=prune)
            plan.drop, plan.take = drop, take
            now = jobs_api._hermes_now().isoformat()
            done = None if check else apply_plan(plan, jobs_api, now)
            plan.wrappers = sync_wrappers(home, manifests, plan.troubled(), write=not check)
            if not check:
                write_record(plan, manifests, last, jobs_api, now)
            return plan, done

    return _with_home(home, run)


def adopt(home: Path, name: str) -> str:
    """Stamp the unmanaged job named ``name`` as the manifest's job (then a sync brings its
    definition to the manifest). Refuses when the name is ambiguous or already managed."""
    home = home.expanduser().resolve()
    manifest = load_manifest(home / MANIFEST_DIR / name)

    def run(jobs_api):
        jobs = jobs_api.load_jobs()
        if any(isinstance(j.get(MARKER), dict) and j[MARKER].get("manifest") == name for j in jobs):
            raise ManifestError(f"{name}: already managed")
        candidates = [j for j in jobs if j.get("name") == name and not isinstance(j.get(MARKER), dict)]
        if len(candidates) != 1:
            raise ManifestError(f"{name}: {len(candidates)} unmanaged job(s) of that name; need exactly one")
        job = candidates[0]
        jobs_api.update_job(job["id"], {MARKER: _marker(manifest, jobs_api._hermes_now().isoformat())})
        return f"adopted {name} ({job['id']}, {manifest.source}); run a sync to apply the manifest"

    return _with_home(home, run)


def prune_completed(home: Path) -> list[str]:
    """Remove local one-shot jobs that have fired (state completed) together with their manifest
    directories: a throwaway job the profile wrote for itself is finished once it ran."""
    home = home.expanduser().resolve()

    def run(jobs_api):
        done: list[str] = []
        for job in jobs_api.load_jobs():
            marker = job.get(MARKER)
            if not isinstance(marker, dict) or marker.get("source") != "local":
                continue
            if job.get("state") != "completed":
                continue
            directory = home / MANIFEST_DIR / str(marker.get("manifest"))
            jobs_api.remove_job(job["id"])
            if directory.is_dir() and not directory.is_symlink():
                shutil.rmtree(directory)
            done.append(f"pruned completed {job['name']} ({job['id']})")
        return done

    return _with_home(home, run)


# ---------------------------------------------------------------------------
# Local manifests (the profile's own jobs)
# ---------------------------------------------------------------------------

def write_local(home: Path, name: str, spec: dict[str, Any], run_script: Optional[str]) -> Path:
    """Create ``<home>/cron.d/<name>/`` as a real directory; a manifest that fails validation
    leaves nothing behind. Refuses an existing entry."""
    home = home.expanduser().resolve()
    directory = home / MANIFEST_DIR / name
    if directory.exists() or directory.is_symlink():
        raise ManifestError(f"{name}: already exists in {MANIFEST_DIR}/")
    lib.check_name(name)
    if not isinstance(spec, dict):
        raise ManifestError(f"{name}: spec must be a mapping")
    directory.mkdir(parents=True)
    try:
        (directory / MANIFEST_FILE).write_text(
            yaml.safe_dump(spec, sort_keys=False, allow_unicode=True), encoding="utf-8")
        if run_script is not None:
            run = directory / RUN_SCRIPT
            run.write_text(run_script, encoding="utf-8")
            run.chmod(0o755)
        load_manifest(directory)
    except Exception:
        shutil.rmtree(directory, ignore_errors=True)
        raise
    return directory


def remove_local(home: Path, name: str) -> Path:
    """Delete a local manifest directory (never a link: a repository's job is removed in the
    repository). The next sync pauses or prunes its job."""
    home = home.expanduser().resolve()
    directory = home / MANIFEST_DIR / name
    if directory.is_symlink():
        raise ManifestError(f"{name}: a repository job; remove it there and re-run install.sh")
    if not directory.is_dir():
        raise ManifestError(f"{name}: no such local job")
    shutil.rmtree(directory)
    return directory


def drop_local(home: Path, name: str) -> Optional[str]:
    """Remove a local job for good: its directory and its managed job (output included),
    without touching any other orphan. Returns the removed job's id, if it had one."""
    home = home.expanduser().resolve()
    remove_local(home, name)

    def run(jobs_api):
        for job in jobs_api.load_jobs():
            marker = job.get(MARKER)
            if isinstance(marker, dict) and marker.get("manifest") == name:
                jobs_api.remove_job(job["id"])
                return job["id"]
        return None

    job_id = _with_home(home, run)
    manifests, errors = load_manifests(home)
    sync_wrappers(home, manifests, {error.split(":", 1)[0] for error in errors}, write=True)
    return job_id


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

hermes_dir = lib.hermes_dir


def profile_homes(args: argparse.Namespace) -> list[Path]:
    return lib.profile_homes(args, MANIFEST_DIR)


def main(argv: Optional[list[str]] = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n", 1)[0])
    lib.add_scope_arguments(parser, MANIFEST_DIR)
    parser.add_argument("--check", action="store_true", help="sync: report what would change; write nothing")
    parser.add_argument("--prune", action="store_true", help="sync: remove orphan jobs instead of pausing them")
    sub = parser.add_subparsers(dest="command")
    sub.add_parser("sync", help="reconcile manifests into jobs.json (the default)")
    p_adopt = sub.add_parser("adopt", help="stamp an unmanaged job of the manifest's name as its job")
    p_adopt.add_argument("name")
    sub.add_parser("prune-completed", help="remove local one-shot jobs that have fired, with their directories")
    p_add = sub.add_parser("add", help="write a local manifest directory from a JSON spec on stdin")
    p_add.add_argument("name")
    p_add.add_argument("--run-script", help="file whose content becomes run.sh")
    p_remove = sub.add_parser("remove", help="delete a local manifest directory")
    p_remove.add_argument("name")
    sub.add_parser("validate", help="load every manifest and report errors; touches no job")
    args = parser.parse_args(argv)
    command = args.command or "sync"

    homes = profile_homes(args)
    if not homes:
        print("cron-sync: no profile with a cron.d/ directory", file=sys.stderr)
        return 0
    if command in ("adopt", "add", "remove") and not (args.profile or args.home):
        parser.error(f"{command} needs --profile or --home")
    rc = 0
    for home in homes:
        label = home.name
        try:
            if command == "sync":
                plan, done = sync_home(home, check=args.check, prune=args.prune)
                print(f"[{label}]\n{render(plan, done)}")
                if plan.failed() or (args.check and plan.pending()):
                    rc = 1
            elif command == "validate":
                manifests, errors = load_manifests(home.expanduser().resolve())
                print(f"[{label}]")
                for e in errors:
                    print(f"ERROR manifest {e}")
                for m in manifests:
                    print(f"  ok {m.name} ({m.mode}, {m.source})")
                if errors:
                    rc = 1
            elif command == "adopt":
                print(adopt(home, args.name))
            elif command == "prune-completed":
                for line in prune_completed(home):
                    print(f"  {line}")
            elif command == "add":
                spec = json.load(sys.stdin)
                run_script = Path(args.run_script).read_text(encoding="utf-8") if args.run_script else None
                print(f"  wrote {write_local(home, args.name, spec, run_script)}")
            elif command == "remove":
                print(f"  removed {remove_local(home, args.name)}")
        except ManifestError as exc:
            print(f"ERROR {exc}", file=sys.stderr)
            rc = 1
    return rc


if __name__ == "__main__":
    sys.exit(main())
