#!/usr/bin/env python3
"""The daily alert of what waits for the person's answer.

Prints, as Markdown, the writes of skills and the changes of memory of every profile that no
conversation shows, then the memory files that are nearly full or cannot be read, or nothing when
there is none: the runtime announces nowhere what the review after a conversation leaves waiting.
The Assistant's `pending-writes` job runs it.
Contract: docs/ops/skills.md "Skills" and docs/ops/memory.md "The alert".
"""

from datetime import datetime
import importlib.util
import json
import os
from pathlib import Path
import re
import sys
from typing import NamedTuple

ID_RE = re.compile(r"[0-9a-f]{8}")
MAX_LINES_PER_PROFILE = 10
MAX_SUMMARY_CHARS = 160
# The share of its limit from which a memory file is nearly full.
FULL = 0.8
# A summary is model-written text, shown in a code span, where no link, tag or MEDIA: line in it acts.
SPAN_SAFE = str.maketrans({"`": "'"})


def _load_sibling(name: str, filename: str):
    if name not in sys.modules:
        spec = importlib.util.spec_from_file_location(name, Path(__file__).resolve().parent / filename)
        module = importlib.util.module_from_spec(spec)
        sys.modules[name] = module
        spec.loader.exec_module(module)
    return sys.modules[name]


learned = _load_sibling("hermes_learned_memory", "learned_memory.py")


class Staged(NamedTuple):
    """One kind of staged write: the directory under ``pending/`` it waits in and how the alert words it."""

    subsystem: str
    noun: str
    answers: str


STAGED = (
    Staged(
        "skills",
        "skill write",
        "`/skills diff <id>` shows the change, `/skills approve <id>` or `/skills reject <id>` settles it.",
    ),
    Staged("memory", "memory change", "`/memory approve <id>` or `/memory reject <id>` settles it."),
)


class Write(NamedTuple):
    """One pending write."""

    id: str
    summary: str
    created_at: float | None


def clean_summary(value: object) -> str:
    """The summary as one short line that cannot end its code span."""
    text = " ".join(value.split()).translate(SPAN_SAFE) if isinstance(value, str) else ""
    if len(text) > MAX_SUMMARY_CHARS:
        text = text[: MAX_SUMMARY_CHARS - 1] + "…"
    return text or "(no summary)"


def usable_time(value: object) -> float | None:
    """``value`` when it is epoch seconds that name a date, else None."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    try:
        datetime.fromtimestamp(value)
    except (OverflowError, OSError, ValueError):
        return None
    return value


def pending_writes(home: Path, subsystem: str) -> list[Write]:
    """The pending writes of one kind in one home, oldest first.

    A record that cannot be read is listed with its file: the runtime's ``pending`` command skips it,
    so nobody else tells.
    """
    writes = []
    for path in sorted((home / "pending" / subsystem).glob("*.json")):
        if not ID_RE.fullmatch(path.stem):
            continue
        try:
            record = json.loads(path.read_text(encoding="utf-8-sig"))
        except FileNotFoundError:
            continue  # answered since the directory was listed
        except (OSError, ValueError):
            record = None
        if not isinstance(record, dict) or record.get("id") != path.stem:
            record = {"summary": f"cannot be read: {path}"}
        writes.append(Write(path.stem, clean_summary(record.get("summary")), usable_time(record.get("created_at"))))
    return sorted(writes, key=lambda write: float("-inf") if write.created_at is None else write.created_at)


def section(staged: Staged, profile: str, writes: list[Write]) -> str:
    """One profile's part of a block of writes."""
    lines = [f"**{profile}**"]
    for write in writes[:MAX_LINES_PER_PROFILE]:
        since = "" if write.created_at is None else f", since {datetime.fromtimestamp(write.created_at):%Y-%m-%d}"
        lines.append(f"- `{write.id}`: `{write.summary}`{since}")
    if len(writes) > MAX_LINES_PER_PROFILE:
        lines.append(f"- and {len(writes) - MAX_LINES_PER_PROFILE} more: `/{staged.subsystem} pending`")
    return "\n".join(lines)


def report(staged: Staged, waiting: list[tuple[str, list[Write]]]) -> str:
    """The block of the alert for the profiles that have writes of one kind waiting."""
    total = sum(len(writes) for _, writes in waiting)
    if total == 1:
        headline = f"1 {staged.noun} waits for your answer: {waiting[0][0]}"
    else:
        counts = ", ".join(f"{profile} {len(writes)}" for profile, writes in waiting)
        headline = f"{total} {staged.noun}s wait for your answer: {counts}"
    footer = f"Answer in that agent's chat: {staged.answers}"
    return "\n\n".join([headline, *(section(staged, profile, writes) for profile, writes in waiting), footer])


def file_reports(homes: list[tuple[str, Path]]) -> list[str]:
    """The blocks of the alert for the memory files that are nearly full, and for those that cannot be read."""
    stores = [(profile, store) for profile, home in homes for store in learned.stores(home)]
    full = [
        f"{profile} {store.path.name} ({store.used:,} of {store.limit:,} characters)"
        for profile, store in stores
        if store.used / store.limit >= FULL
    ]
    broken = [f"`{store.path}`" for _, store in stores if not store.readable]
    blocks = []
    if full:
        lead = "1 memory file is" if len(full) == 1 else f"{len(full)} memory files are"
        footer = "Ask OpenCode to review what the agents learned: hermes/docs/ops/memory.md."
        blocks.append(f"{lead} nearly full: {', '.join(full)}\n\n{footer}")
    if broken:
        lead = "1 memory file" if len(broken) == 1 else f"{len(broken)} memory files"
        blocks.append(f"{lead} cannot be read, so the agent remembers nothing of it: {', '.join(broken)}")
    return blocks


def main() -> None:
    home = Path(os.environ.get("HERMES_HOME") or Path.home() / ".hermes")
    homes = learned.profile_homes(learned.hermes_root(home))
    blocks = []
    for staged in STAGED:
        found = [(profile, pending_writes(path, staged.subsystem)) for profile, path in homes]
        waiting = [(profile, writes) for profile, writes in found if writes]
        if waiting:
            blocks.append(report(staged, waiting))
    blocks += file_reports(homes)
    if blocks:
        print("\n\n".join(blocks))


if __name__ == "__main__":
    main()
