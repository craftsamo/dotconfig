#!/usr/bin/env python3
"""The wake gate of Marketer's weekly X-ranking watch.

Compares the published defaults of github.com/xai-org/x-algorithm with what it saw
last, which it keeps under HERMES_LOCAL. Contract: docs/x-tools.md "Ranking watch".
"""

import argparse
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
import sys
import tempfile
import urllib.error
import urllib.request

REPO = "xai-org/x-algorithm"
REF = "main"
TIMEOUT = 30
USER_AGENT = "hermes-x-ranking-watch"

PARAM_RE = re.compile(r'param!\(\s*(\w+),\s*([^,]+?),\s*"[^"]*",\s*([\s\S]*?)\);')
# The values a snapshot holds, each with the form ``compare`` reads.
VALUE_KINDS = {"params": dict, "max_post_age": str, "notable_updates": list, "filters": list, "sources": list}


class WatchError(Exception):
    """Raised when ranking watch cannot fetch, parse, or evaluate ranking data."""


def fetch(url: str) -> str:
    """Fetch text from a URL with timeout and User-Agent; raise WatchError on failure."""
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT) as resp:
            return resp.read().decode("utf-8")
    except Exception as e:
        raise WatchError(f"fetch failed for {url}: {e}") from e


def head_commit(ref: str = REF) -> tuple[str, str]:
    """GET commit API JSON and return (full sha, committer date ISO string)."""
    url = f"https://api.github.com/repos/{REPO}/commits/{ref}"
    raw = fetch(url)
    try:
        data = json.loads(raw)
        sha = data["sha"]
        date = data["commit"]["committer"]["date"]
        return sha, date
    except Exception as e:
        raise WatchError(f"invalid commit response from {url}: {e}") from e


def parse_params(text: str) -> dict[str, str]:
    """Parse every param!(Name, Type, "key", default); macro in param.rs."""
    params = {}
    for match in PARAM_RE.finditer(text):
        name = match.group(1)
        default = " ".join(match.group(3).split())
        params[name] = default
    return params


def watched(params: dict[str, str]) -> dict[str, str]:
    """Filter params for watched ranking metrics, returned sorted by key."""
    res = {}
    for k, v in params.items():
        if (
            k.endswith("Weight")
            or k.endswith("WeightBoost")
            or k.startswith("ColdStart")
            or k.startswith("Enable")
            or k in ("PhoenixScoresResultSize", "PopularPostsMaxResults")
        ):
            res[k] = v
    return {k: res[k] for k in sorted(res)}


def parse_max_post_age(config_rs: str) -> str:
    """Extract and collapse the right-hand side of pub const MAX_POST_AGE: u64 = ...;."""
    m = re.search(r"pub\s+const\s+MAX_POST_AGE\s*:\s*u64\s*=\s*([^;]+);", config_rs)
    if not m:
        raise WatchError("MAX_POST_AGE not found in config.rs")
    return " ".join(m.group(1).split())


def parse_updates(readme: str) -> list[str]:
    """Extract ### headings under the ## Notable Updates section of README."""
    m = re.search(r"(?m)^##\s+Notable Updates\s*$", readme)
    if not m:
        return []
    rest = readme[m.end():]
    next_section = re.search(r"(?m)^##\s+", rest)
    if next_section:
        section_text = rest[:next_section.start()]
    else:
        section_text = rest
    headings = []
    for line in section_text.splitlines():
        if line.startswith("### "):
            headings.append(line[4:].strip())
    return headings


def list_dir(tree: list[str], prefix: str) -> list[str]:
    """Return sorted file basenames directly under prefix ending in .rs, excluding mod.rs."""
    if not prefix.endswith("/"):
        prefix = prefix + "/"
    res = []
    for path in tree:
        if path.startswith(prefix):
            rel = path[len(prefix):]
            if "/" not in rel and rel.endswith(".rs") and rel != "mod.rs":
                res.append(rel)
    return sorted(res)


def snapshot(commit: str | None = None) -> dict:
    """Read param.rs, config.rs, README.md, and tree at one commit; return snapshot dict."""
    sha, committed_at = head_commit(commit or REF)

    tree_url = f"https://api.github.com/repos/{REPO}/git/trees/{sha}?recursive=1"
    tree_raw = fetch(tree_url)
    try:
        tree_data = json.loads(tree_raw)
    except Exception as e:
        raise WatchError(f"invalid tree response from {tree_url}: {e}") from e

    if tree_data.get("truncated"):
        raise WatchError(f"git tree response from {tree_url} was truncated")

    paths = [item["path"] for item in tree_data.get("tree", []) if "path" in item]

    param_url = f"https://raw.githubusercontent.com/{REPO}/{sha}/home-mixer/params/param.rs"
    config_url = f"https://raw.githubusercontent.com/{REPO}/{sha}/home-mixer/params/config.rs"
    readme_url = f"https://raw.githubusercontent.com/{REPO}/{sha}/README.md"

    param_rs = fetch(param_url)
    config_rs = fetch(config_url)
    readme = fetch(readme_url)

    all_params = parse_params(param_rs)
    if len(all_params) < 50:
        raise WatchError(f"param.rs no longer parses: found only {len(all_params)} params")

    w_params = watched(all_params)
    max_post_age = parse_max_post_age(config_rs)
    notable_updates = parse_updates(readme)
    filters = list_dir(paths, "home-mixer/filters/")
    sources = list_dir(paths, "home-mixer/sources/")

    return {
        "commit": sha,
        "committed_at": committed_at,
        "values": {
            "filters": filters,
            "max_post_age": max_post_age,
            "notable_updates": notable_updates,
            "params": w_params,
            "sources": sources,
        },
    }


def compare(base_values: dict, cur_values: dict) -> list[str]:
    """Compare the values seen last with the current ones, returning human-readable diff lines."""
    lines = []

    base_params = base_values.get("params", {})
    cur_params = cur_values.get("params", {})
    all_keys = sorted(set(base_params) | set(cur_params))
    for k in all_keys:
        if k in base_params and k in cur_params:
            if base_params[k] != cur_params[k]:
                lines.append(f"changed {k}: {base_params[k]} → {cur_params[k]}")
        elif k in cur_params and k not in base_params:
            lines.append(f"added {k} = {cur_params[k]}")
        elif k in base_params and k not in cur_params:
            lines.append(f"removed {k} (was {base_params[k]})")

    base_age = base_values.get("max_post_age")
    cur_age = cur_values.get("max_post_age")
    if base_age != cur_age:
        lines.append(f"changed MAX_POST_AGE: {base_age} → {cur_age}")

    base_updates = base_values.get("notable_updates", [])
    cur_updates = cur_values.get("notable_updates", [])
    for h in cur_updates:
        if h not in base_updates:
            lines.append(f"new update heading: {h}")
    for h in base_updates:
        if h not in cur_updates:
            lines.append(f"removed update heading: {h}")

    base_filters = set(base_values.get("filters", []))
    cur_filters = set(cur_values.get("filters", []))
    for f in sorted(cur_filters - base_filters):
        lines.append(f"added filter {f}")
    for f in sorted(base_filters - cur_filters):
        lines.append(f"removed filter {f}")

    base_sources = set(base_values.get("sources", []))
    cur_sources = set(cur_values.get("sources", []))
    for s in sorted(cur_sources - base_sources):
        lines.append(f"added source {s}")
    for s in sorted(base_sources - cur_sources):
        lines.append(f"removed source {s}")

    return lines


def report(base: dict, cur: dict, lines: list[str]) -> str:
    """Format markdown report for Marketer."""
    base_sha = base.get("commit", "")
    cur_sha = cur.get("commit", "")
    base_short = base_sha[:7]
    cur_short = cur_sha[:7]
    base_date = base.get("committed_at", "")
    cur_date = cur.get("committed_at", "")
    bullets = "\n".join(f"- {line}" for line in lines)
    return (
        f"# X ranking defaults changed\n\n"
        f"Seen last: {base_short} ({base_date}) — now: {cur_short} ({cur_date})\n\n"
        f"https://github.com/{REPO}/compare/{base_sha}...{cur_sha}\n\n"
        f"{bullets}"
    )


def _default_state() -> Path:
    """Return default path to the ranking watch state JSON file."""
    root = Path(os.environ.get("HERMES_LOCAL") or Path.home() / ".hermes" / "local")
    return root / "x-ranking-watch" / "state.json"


def _is_snapshot(value: object) -> bool:
    """Whether a part of the record can be compared and named; a record of an earlier form cannot."""
    if not isinstance(value, dict) or not isinstance(value.get("commit"), str):
        return False
    values = value.get("values")
    return isinstance(values, dict) and all(isinstance(values.get(name), kind) for name, kind in VALUE_KINDS.items())


def _read_state(state_path: Path) -> dict:
    """What was seen last and, after a report, what was seen before it; empty when nothing usable is kept."""
    try:
        state = json.loads(state_path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    if not isinstance(state, dict) or not _is_snapshot(state.get("seen")):
        return {}
    return state


def _write_state(state_path: Path, seen: dict, before: dict | None) -> bool:
    """Whether it was kept; a failure is only warned of, since a report must go out all the same."""
    temp_path: Path | None = None
    try:
        state_path.parent.mkdir(parents=True, exist_ok=True)
        state = {"seen": seen, "before": before, "written_at": datetime.now(timezone.utc).isoformat()}
        content = json.dumps(state, indent=2, ensure_ascii=False, sort_keys=True) + "\n"
        with tempfile.NamedTemporaryFile("w", dir=state_path.parent, delete=False, encoding="utf-8") as f:
            temp_path = Path(f.name)
            f.write(content)
        os.replace(temp_path, state_path)
        return True
    except OSError as e:
        if temp_path and temp_path.exists():
            try:
                temp_path.unlink()
            except OSError:
                pass
        sys.stderr.write(f"ranking_watch: warning: failed to write state to {state_path}: {e}\n")
        return False


def check(state_path: Path) -> str:
    """The report of what changed since the last look, or the word that nobody has to be woken."""
    state, now = _read_state(state_path), snapshot()
    seen = state.get("seen")
    lines = compare(seen["values"], now["values"]) if seen else []
    # A look without a change is kept too, so that the next report starts at the latest one.
    kept = _write_state(state_path, now, seen if lines else state.get("before"))
    if not seen and not kept:
        raise WatchError("a first look that is not kept would leave every later one without a word")
    return report(seen, now, lines) if lines else json.dumps({"wakeAgent": False})


def forget(state_path: Path) -> str:
    """Goes back to what was seen before the last report, so that the next look reports it again."""
    before = _read_state(state_path).get("before")
    if not _is_snapshot(before):
        return "nothing to forget"
    if not _write_state(state_path, before, None):
        raise WatchError("the last report could not be taken back")
    return f"back to {before['commit'][:7]}"


def _run(argv: list[str]) -> None:
    if not argv or argv[0].startswith("-"):
        args_to_parse = ["check", *argv]
    else:
        args_to_parse = argv

    parser = argparse.ArgumentParser(prog="x-ranking-watch.py", description="X ranking defaults watch")
    subparsers = parser.add_subparsers(dest="command", required=True)

    p_check = subparsers.add_parser("check", help="Report what changed since the last look")
    p_forget = subparsers.add_parser("forget", help="Have the next check report the last change again")
    for command in (p_check, p_forget):
        command.add_argument("--state", type=Path, default=_default_state(), help="Path to the watch's state JSON")

    p_show = subparsers.add_parser("show", help="Print snapshot JSON to stdout")
    p_show.add_argument("--commit", default=None, help="Pin to a specific commit SHA")

    opts = parser.parse_args(args_to_parse)
    if opts.command == "check":
        print(check(opts.state))
    elif opts.command == "forget":
        print(forget(opts.state))
    else:
        print(json.dumps(snapshot(commit=opts.commit), indent=2, ensure_ascii=False, sort_keys=True))


def main(argv: list[str] | None = None) -> None:
    if argv is None:
        argv = sys.argv[1:]
    try:
        _run(argv)
    except WatchError as e:
        sys.stderr.write(f"ranking_watch: {e}\n")
        sys.exit(1)


if __name__ == "__main__":
    main()
