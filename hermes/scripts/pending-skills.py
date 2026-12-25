#!/usr/bin/env python3
"""The daily alert of the skill writes that wait for the person's answer.

Prints the pending skill writes of every profile as Markdown, or nothing when none waits:
the runtime announces nowhere what the review after a conversation leaves waiting. The
Assistant's `pending-skills` job runs it.
Contract: docs/ops/skills.md "Skills".
"""

from datetime import datetime
import json
import os
from pathlib import Path
import re
from typing import NamedTuple

ROOT_PROFILE = "default"
ID_RE = re.compile(r"[0-9a-f]{8}")
MAX_LINES_PER_PROFILE = 10
MAX_SUMMARY_CHARS = 160
# A summary is model-written text, shown in a code span, where no link, tag or MEDIA: line in it acts.
SPAN_SAFE = str.maketrans({"`": "'"})


class Write(NamedTuple):
    """One pending skill write."""

    id: str
    summary: str
    created_at: float | None


def hermes_root(home: Path) -> Path:
    """The Hermes root ``home`` belongs to: itself, or above ``profiles/`` for a profile home."""
    return home.parent.parent if home.parent.name == "profiles" else home


def profile_homes(root: Path) -> list[tuple[str, Path]]:
    """``(profile name, home)``: the root home, then each profile directory by name."""
    profiles = root / "profiles"
    named = sorted(profiles.iterdir()) if profiles.is_dir() else []
    return [(ROOT_PROFILE, root)] + [
        (home.name, home) for home in named if home.is_dir() and not home.name.startswith(".")
    ]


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


def pending_writes(home: Path) -> list[Write]:
    """The pending skill writes of one home, oldest first.

    A record that cannot be read is listed with its file: ``/skills pending`` skips it, so nobody else tells.
    """
    writes = []
    for path in sorted((home / "pending" / "skills").glob("*.json")):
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


def section(profile: str, writes: list[Write]) -> str:
    """One profile's block of the alert."""
    lines = [f"**{profile}**"]
    for write in writes[:MAX_LINES_PER_PROFILE]:
        since = "" if write.created_at is None else f", since {datetime.fromtimestamp(write.created_at):%Y-%m-%d}"
        lines.append(f"- `{write.id}`: `{write.summary}`{since}")
    if len(writes) > MAX_LINES_PER_PROFILE:
        lines.append(f"- and {len(writes) - MAX_LINES_PER_PROFILE} more: `/skills pending`")
    return "\n".join(lines)


def report(waiting: list[tuple[str, list[Write]]]) -> str:
    """The alert for the profiles that have writes waiting."""
    total = sum(len(writes) for _, writes in waiting)
    if total == 1:
        headline = f"1 skill write waits for your answer: {waiting[0][0]}"
    else:
        counts = ", ".join(f"{profile} {len(writes)}" for profile, writes in waiting)
        headline = f"{total} skill writes wait for your answer: {counts}"
    footer = (
        "Answer in that agent's chat: `/skills diff <id>` shows the change, "
        "`/skills approve <id>` or `/skills reject <id>` settles it."
    )
    return "\n\n".join([headline, *(section(profile, writes) for profile, writes in waiting), footer])


def main() -> None:
    home = Path(os.environ.get("HERMES_HOME") or Path.home() / ".hermes")
    found = [(profile, pending_writes(path)) for profile, path in profile_homes(hermes_root(home))]
    waiting = [(profile, writes) for profile, writes in found if writes]
    if waiting:
        print(report(waiting))


if __name__ == "__main__":
    main()
