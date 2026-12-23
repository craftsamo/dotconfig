"""skill_files — the readers of skill files that the validator and the team pass share.

``validate-profile-skills.py`` checks the live ``profiles/`` tree and ``team_skills.py`` the agent team's;
both read a skill's frontmatter, its ``skill_view`` calls and its Markdown links, list the skills a directory
holds and the skills plugins ship, and take the third-party plugins from ``scripts/external-plugins.json``.
This module is where each of those is written once. It holds no rule of either tree and no path of its own:
every function takes the directory it reads.

Loaded by path (``scripts/`` is not a package): the validator, ``team_skills.py`` and the tests do it with
``importlib``.
"""

from __future__ import annotations

import json
import os
import re
from pathlib import Path
from typing import Any

try:  # Hermes' YAML 1.1 reader when run on the Hermes test interpreter (no PyYAML there)
    import hermes_yaml as yaml
except ImportError:  # `uv run --script` with the inline PyYAML dependency
    import yaml

# Parts of a path below a skills root that hold no skill: caches and installed packages.
SKIPPED_SKILL_PARTS = {"__pycache__", "node_modules"}
SKILL_FILE = "SKILL.md"
# The runtime's own lists (agent/skill_utils.py EXCLUDED_SKILL_DIRS, SKILL_SUPPORT_DIRS), which its skill scan
# prunes: directories it never enters, and the support directories of a skill package.
RUNTIME_EXCLUDED_DIRS = frozenset((
    ".git", ".github", ".hub", ".archive", ".curator_backups", ".locks", ".hermes-dist",
    ".venv", "venv", "node_modules", "site-packages", "__pycache__",
    ".tox", ".nox", ".pytest_cache", ".mypy_cache", ".ruff_cache",
))
RUNTIME_SUPPORT_DIRS = frozenset(("references", "templates", "assets", "scripts"))
SKILL_VIEW_NAME = re.compile(r'skill_view\(name="([^"]*)"\)')
# A `skill_view` call that names a plugin skill: `<plugin>:<skill>`, whatever follows the name.
QUALIFIED_SKILL_CALL = re.compile(r'skill_view\(name="([A-Za-z0-9_-]+):([A-Za-z0-9_-]+)"')
# A `skill_view` call with its name and, when it has one, its `file_path`.
SKILL_VIEW_CALL = re.compile(r'skill_view\(name="([^"]*)"(?:\s*,\s*file_path="([^"]*)")?')
LOCAL_LINK = re.compile(
    r"\]\(\s*(<[^>]*>|[^\s)]+)(?:\s+(?:\"[^\"]*\"|'[^']*'))?\s*\)"
)
EXTERNAL_PLUGINS_FILE = "external-plugins.json"


def parse_frontmatter(text: str) -> dict[str, Any]:
    """The mapping a document opens with between ``---`` lines; empty when it has none or it is no mapping."""
    text = text.lstrip("\ufeff")
    if not text.startswith("---\n"):
        return {}
    end = text.find("\n---\n", 4)
    if end == -1:
        return {}
    data = yaml.safe_load(text[4:end])
    return data if isinstance(data, dict) else {}


def frontmatter(path: Path) -> dict[str, Any]:
    return parse_frontmatter(path.read_text(encoding="utf-8"))


def skill_frontmatter(path: Path, errors: list[str]) -> dict[str, Any] | None:
    """A skill's frontmatter, or None (reported) when it has none that parses to a mapping."""
    data = frontmatter(path)
    if not data:
        errors.append(f"missing or invalid frontmatter: {path}")
        return None
    return data


def hermes_category(data: dict[str, Any]) -> str | None:
    metadata = data.get("metadata")
    if not isinstance(metadata, dict):
        return None
    hermes = metadata.get("hermes")
    if not isinstance(hermes, dict):
        return None
    category = hermes.get("category")
    return str(category) if category is not None else None


def is_visible(parts: tuple[str, ...]) -> bool:
    """Whether no part of a path below a skills root is hidden or one of ``SKIPPED_SKILL_PARTS``."""
    return not any(part.startswith(".") or part in SKIPPED_SKILL_PARTS for part in parts)


def visible_skill_files(root: Path) -> list[Path]:
    """Every ``SKILL.md`` below ``root`` that no hidden or skipped directory holds, sorted."""
    if not root.is_dir():
        return []
    return [path for path in sorted(root.rglob("SKILL.md")) if is_visible(path.relative_to(root).parts)]


def _is_ancestor_or_same(candidate: str, path: str) -> bool:
    return candidate == path or os.path.commonpath((candidate, path)) == candidate


def indexed_skill_files(root: Path) -> list[Path]:
    """Every ``SKILL.md`` below ``root`` as the runtime's skill scan finds it, sorted.

    Mirrors ``iter_skill_index_files`` of the runtime (``agent/skill_utils.py``): the walk follows
    symlinked directories and skips ``RUNTIME_EXCLUDED_DIRS``, the support directories of a directory that
    holds a ``SKILL.md`` (``RUNTIME_SUPPORT_DIRS``), and any symlinked directory whose target is the
    directory it sits in, one of its ancestors or an ancestor along the links followed so far (self-loops,
    upward links and mutual cycles; sibling links to one target are all kept). Hidden directories stay
    out, as in ``visible_skill_files``. Paths are logical (below ``root``, through the links). Unlike
    ``visible_skill_files`` this follows links; the live validator keeps using that one.
    """
    if not root.is_dir():
        return []
    found: list[str] = []
    # Logical directory -> the real ancestors collected across link jumps along the active branch.
    ancestors: dict[str, tuple[str, ...]] = {}
    for directory, dirnames, filenames in os.walk(root, followlinks=True):
        chain = ancestors.pop(directory, ())
        holds_skill = SKILL_FILE in filenames
        kept: list[str] = []
        real_directory: str | None = None
        for name in dirnames:
            if name.startswith(".") or name in RUNTIME_EXCLUDED_DIRS or (holds_skill and name in RUNTIME_SUPPORT_DIRS):
                continue
            child = os.path.join(directory, name)
            if os.path.islink(child):
                if real_directory is None:
                    real_directory = os.path.normcase(os.path.realpath(directory))
                real_child = os.path.normcase(os.path.realpath(child))
                known = chain if real_directory in chain else (*chain, real_directory)
                if any(_is_ancestor_or_same(real_child, ancestor) for ancestor in known):
                    continue
                ancestors[child] = (*known, real_child)
            elif chain:
                ancestors[child] = chain
            kept.append(name)
        dirnames[:] = kept
        if holds_skill:
            found.append(os.path.join(directory, SKILL_FILE))
    return [Path(path) for path in sorted(found)]


def skill_names(path: Path) -> list[str]:
    """What ``skill_view`` matches a skill by: its directory name, then its frontmatter ``name`` if it has one."""
    names = [path.parent.name]
    try:
        declared = frontmatter(path).get("name")
    except (OSError, UnicodeDecodeError, yaml.YAMLError):
        return names
    if isinstance(declared, str) and declared.strip():
        names.append(declared.strip())
    return names


def skill_dir_names(root: Path) -> dict[str, Path]:
    """Name -> SKILL.md for every visible skill below ``root``, keyed by both
    directory name and frontmatter ``name`` (``skill_view`` matches either)."""
    names: dict[str, Path] = {}
    for path in visible_skill_files(root):
        for name in skill_names(path):
            names.setdefault(name, path)
    return names


def markdown_links(doc: Path) -> list[tuple[str, Path]]:
    """Local (non-web, non-anchor-only) Markdown links in doc, as
    (raw link text, resolved target path)."""
    return links_in_text(doc.read_text(encoding="utf-8"), doc.parent)


def links_in_text(text: str, base: Path) -> list[tuple[str, Path]]:
    """The links ``markdown_links`` reads from ``text``, resolved against the directory ``base``."""
    links: list[tuple[str, Path]] = []
    for raw in LOCAL_LINK.findall(text):
        link = raw.strip()
        if link.startswith("<") and link.endswith(">"):
            link = link[1:-1]
        if not link or link.startswith("#"):
            continue
        if re.match(r"^[a-zA-Z][a-zA-Z0-9+.-]*:", link):
            continue  # scheme (http:, https:, mailto:, ...)
        target = link.split("#", 1)[0]
        if not target:
            continue
        links.append((link, (base / target).resolve()))
    return links


def load_mapping(path: Path) -> dict[str, Any] | None:
    """A YAML file's top-level mapping, or None when it cannot be read or is no mapping."""
    try:
        data = yaml.safe_load(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, yaml.YAMLError):
        return None
    return data if isinstance(data, dict) else None


def external_dir_entries(config: dict[str, Any]) -> list[str]:
    """The non-empty string entries of ``skills.external_dirs`` of a parsed configuration, stripped."""
    skills_cfg = config.get("skills")
    entries = skills_cfg.get("external_dirs") if isinstance(skills_cfg, dict) else None
    if not isinstance(entries, list):
        return []
    return [entry.strip() for entry in entries if isinstance(entry, str) and entry.strip()]


def resolve_external_dir(entry: str, base: Path | None = None) -> Path:
    """One ``skills.external_dirs`` entry, expanded and resolved.

    A relative entry resolves against ``base`` when given (as the runtime resolves it against the agent's
    home), else against the working directory.
    """
    path = Path(entry).expanduser()
    if base is not None and not path.is_absolute():
        path = base / path
    return path.resolve()


def external_dirs(config: dict[str, Any], base: Path | None = None) -> list[Path]:
    """``skills.external_dirs`` of a parsed configuration, each entry expanded and resolved (see ``resolve_external_dir``)."""
    return [resolve_external_dir(entry, base) for entry in external_dir_entries(config)]


def plugin_directories(
    plugins: Path, errors: list[str] | None = None, *, manifest_only: bool = False
) -> dict[str, Path]:
    """``{slot: plugin directory}`` for the plugins under ``plugins``, in directory order.

    A plugin sits at ``plugins/<name>`` or ``plugins/<group>/<name>`` (its slot, ``<name>`` or
    ``<group>/<name>``, the key of ``plugins.entries``) and is recognized by its ``plugin.yaml`` or
    its skills; the slot may be a symlink to an installed plugin directory. Only the root and one
    group level are scanned. A dangling link in a slot is an error.

    With ``manifest_only`` only a directory that holds a ``plugin.yaml`` is a plugin, and a ``_``-prefixed
    directory is code, never a plugin or a group: what the staging root links. Other directories (data
    kept at a plugin's place) are no slot.
    """
    found: dict[str, Path] = {}

    def scan(directory: Path, prefix: str) -> None:
        for child in sorted(directory.iterdir()):
            if child.is_symlink() and not child.exists():
                if errors is not None:
                    errors.append(f"dangling plugin directory link: {child}")
                continue
            if not child.is_dir():
                continue
            if manifest_only and child.name.startswith("_"):
                continue
            if (child / "plugin.yaml").is_file() or (
                not manifest_only and any((child / "skills").glob("*/SKILL.md"))
            ):
                found[f"{prefix}{child.name}"] = child
            elif not prefix and not child.is_symlink():
                scan(child, f"{child.name}/")

    if plugins.is_dir():
        scan(plugins, "")
    return found


def plugin_skill_files(plugins: Path, errors: list[str] | None = None) -> dict[str, dict[str, Path]]:
    """``{plugin dir name: {skill: SKILL.md}}`` for skills shipped by the plugins under ``plugins``.

    Only each plugin's ``skills/*/SKILL.md`` is read (``plugin_directories`` finds the plugins). Skills are
    read only at runtime and registered as ``<plugin name>:<skill>``.
    """
    found: dict[str, dict[str, Path]] = {}
    for directory in plugin_directories(plugins, errors).values():
        for path in sorted((directory / "skills").glob("*/SKILL.md")):
            found.setdefault(directory.name, {})[path.parent.name] = path
    return found


def read_pins(manifest: Path) -> dict[str, dict[str, Any]]:
    """The third-party plugins a manifest pins, by name; none when the file is absent."""
    return json.loads(manifest.read_text(encoding="utf-8")) if manifest.is_file() else {}


def external_plugin_pins(hermes: Path) -> dict[str, dict[str, Any]]:
    """The third-party plugins ``<hermes>/scripts/external-plugins.json`` pins, by name; none without it."""
    return read_pins(hermes / "scripts" / EXTERNAL_PLUGINS_FILE)
