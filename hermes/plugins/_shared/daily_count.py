"""daily_count: how often something was done today, for a number a day that takes an approval's place.

A call is counted before it runs, by an id of its own, in ``<folder>/<name>.json`` beside a lock. Whoever counts chooses
the folder, one of its own under the agent's Hermes home, so each agent has its own number. What cannot be read or
written raises: the caller refuses the call then, and never starts again from zero.

Shared by the plugins that hold such a number (each loads this file by path; it is not a plugin and has no manifest).
"""

from __future__ import annotations

import datetime
import fcntl
import json
import os
from pathlib import Path
from uuid import uuid4


def today() -> str:
    return datetime.date.today().isoformat()


def call_id(session_id, tool_call_id) -> str:
    """One name for one call: the runtime may ask twice about it, and an id of its own is unique in its chat alone."""
    if isinstance(tool_call_id, str) and tool_call_id:
        return f"{session_id}:{tool_call_id}"
    return uuid4().hex


def _read(path: Path, day: str) -> list[str]:
    """The ids of the calls counted on ``day``. A missing file is an empty day; any other file that is not a count
    raises."""
    try:
        text = path.read_text(encoding="utf-8")
    except FileNotFoundError:
        return []
    count = json.loads(text)
    counted_day, calls = count["day"], count["calls"]
    if not (isinstance(counted_day, str) and isinstance(calls, list) and all(isinstance(call, str) for call in calls)):
        raise ValueError(f"{path} is not a count of calls")
    return calls if counted_day == day else []


def used(folder: Path, name: str) -> int:
    """How many calls are counted today."""
    return len(_read(folder / f"{name}.json", today()))


def add(folder: Path, name: str, limit: int, call: str) -> int | None:
    """Count this call against today's number: None when it may run, else how many calls are already used. The lock
    spans the read and the write, since calls run at once in threads and in separate processes."""
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"{name}.json"
    with open(folder / f"{name}.lock", "a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        day = today()
        calls = _read(path, day)
        if call in calls:
            return None
        if len(calls) >= limit:
            return len(calls)
        temporary = path.with_suffix(".tmp")
        temporary.write_text(json.dumps({"day": day, "calls": [*calls, call]}), encoding="utf-8")
        os.replace(temporary, path)
    return None
