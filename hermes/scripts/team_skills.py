"""team_skills — check the skills of every agent of the team's tree.

An agent's skills are ``<agent>/skills/`` under the team directory (``source_tree.team_dir``) of the public
tree, plus the same directory of the private overlay when it is present. Its configurations are the tracked
``config.example.yaml`` and the overlay's ``config.yaml`` (``team_ownership.agent_configs``). This pass
checks, for each agent, with the reasons the checks come from:

- every ``SKILL.md`` has frontmatter that parses and names the skill and describes it (the generic part
  of the live ``validate_skill``; the shelf rules of the live profiles do not apply);
- no link anywhere below ``skills/``: Hermes and the staging root link whole entries of the tree, so a link
  inside it points out of what a checkout holds;
- no entry of the public ``skills/`` has the name of one of the overlay's: the staging root links the
  immediate children of both, the overlay's last, and a link replaces the one before it, so the public
  entry (and every skill below it) would be gone from the staged home;
- declared names are unique across the agent's skills (public and overlay), and an own skill's declared
  name is none of its configurations' ``skills.external_dirs`` skills (it would shadow it); two external
  skills may not declare one name either. A directory name or a relative path shared by several skills
  is no error (the runtime indexes every skill under its declared name, directory name and relative path,
  and leaves a shared alias ambiguous): only a reference that needs such an alias is reported;
- every ``skill_view(name=...)`` in a ``SKILL.md`` and its ``references/**/*.md`` resolves for the agent
  under each of its configurations, by the runtime's precedence (its own skills before
  ``skills.external_dirs``; an alias shared by different skills of one tier is ambiguous, identical
  copies are not): one of its skills, a skill of an ``external_dirs`` entry, or a
  ``<plugin>:<skill>`` that an enabled plugin ships to it (the plugin's own ``register_skills``, run with
  the configuration's settings in a process of its own, ``plugin_audience.py``, decides its audience); a
  ``file_path`` names a file the local skill, own or external, has;
- a skill the configuration names in ``skills.auto_load`` resolves the same way;
- every local Markdown link of the skills names a file inside the agent's skills.

The plugins are those the staging root links: the public tree's and the overlay's (``<overlay>/plugins``),
and the pinned third-party packages of ``scripts/external-plugins.json`` and the overlay's
``external-plugins.json``. A plugin at the same place in both trees is the overlay's, whose link replaces
the public one; the same name at two places, or a package in both manifests, is reported.

A relative ``external_dirs`` entry resolves against the agent's directory of the team tree
(``<team>/<agent>/``), as the runtime resolves it against the agent's home (``../image-creator/skills/pipeline``
is the sibling agent's pipeline); an entry that leaves the team directory is reported. An absolute or ``~``
entry is as written.

The skills of an ``external_dirs`` entry are listed as the runtime's scan lists them
(``skill_files.indexed_skill_files``): symlinked directories are followed (a curated store holds links), loops
and the runtime's excluded and support directories are pruned. The agent's own skills still hold no link.

An ``external_dirs`` entry that is absent on this machine contributes no names, as in the live checks;
a reference that resolves nowhere is then not reported, since the missing directory may hold it.

The Assistant-specific rules of the live ``hermes/profiles/`` tree are not run here.

Loaded by path from ``validate-profile-skills.py`` and the tests (``scripts/`` is not a package).
"""

from __future__ import annotations

import hashlib
import importlib.util
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any, NamedTuple


def _load_sibling(name: str, filename: str):
    if name not in sys.modules:
        spec = importlib.util.spec_from_file_location(name, Path(__file__).resolve().parent / filename)
        module = importlib.util.module_from_spec(spec)
        sys.modules[name] = module
        spec.loader.exec_module(module)
    return sys.modules[name]


skill_files = _load_sibling("hermes_skill_files", "skill_files.py")
team = _load_sibling("hermes_team_ownership", "team_ownership.py")
source_tree = team.source_tree

SKILLS_DIR = "skills"
SKILL_FILE = "SKILL.md"
REFERENCES_DIR = "references"
MARKDOWN_SUFFIX = ".md"
REQUIRED_FRONTMATTER = ("name", "description")
# What the staging root leaves out when it links the children of a skills directory (staging-root.sh).
STAGING_SKIPPED = "__pycache__"
# A name, path or link that holds one of these is a template or an example, not a reference to check.
PLACEHOLDER_CHARS = "<>{}$*"
# The process that asks a plugin for its audience, and how long it may take (an import of the plugin included).
AUDIENCE_PROBE = Path(__file__).resolve().parent / "plugin_audience.py"
PROBE_TIMEOUT = 10
# The environment the probe keeps (and every ``LC_*``): what the interpreter needs to start and to find the
# runtime it imports (the Hermes test interpreter finds ``hermes_yaml`` through ``PYTHONPATH``).
PROBE_ENV_KEPT = ("PATH", "LANG", "LANGUAGE", "TMPDIR", "PYTHONPATH")
# The overlay's manifest of pinned third-party packages, at the root of its ``hermes/`` (as staging-root.sh reads it).
OVERLAY_PINS_FILE = "external-plugins.json"


class SkillsTree(NamedTuple):
    """One skills directory of an agent, walked without following links."""

    root: Path
    skills: list[Path]
    docs: list[Path]
    replaced: frozenset[str] = frozenset()


class Catalog(NamedTuple):
    """The skills of one agent as the staged home holds them, each indexed as the runtime indexes it.

    ``aliases`` maps every name ``skill_view`` matches (the declared name, the directory name, the path
    below the skills directory) to the skills that carry it; ``declared`` only the declared names.
    """

    aliases: dict[str, list[Path]]
    declared: dict[str, list[Path]]


def _declared_name(path: Path) -> str:
    """A skill's declared name, the directory name when it declares none (as the runtime reads it)."""
    return skill_files.skill_names(path)[-1]


def _alias_keys(path: Path, root: Path) -> set[str]:
    return {_declared_name(path), path.parent.name, path.parent.relative_to(root).as_posix()}


def _add_distinct(index: dict[str, list[Path]], key: str, path: Path) -> None:
    found = index.setdefault(key, [])
    if all(path.resolve() != other.resolve() for other in found):
        found.append(path)


def _same_skill(paths: list[Path]) -> bool:
    """Whether the files are one skill: one file behind the links, or byte-identical copies."""
    try:
        if len({path.resolve() for path in paths}) == 1:
            return True
        return len({hashlib.sha256(path.read_bytes()).hexdigest() for path in paths}) == 1
    except OSError:
        return False


def _pick(candidates: list[Path]) -> Path | None:
    """The skill an alias resolves to among ``candidates`` of one tier, None when it is ambiguous.

    As the runtime's ``pick_skill_candidate``: a lone candidate wins, identical copies resolve to the
    shallowest, anything else is ambiguous.
    """
    if len(candidates) == 1:
        return candidates[0]
    if _same_skill(candidates):
        return min(candidates, key=lambda path: (len(path.parts), str(path)))
    return None


def _has_placeholder(value: str) -> bool:
    return any(char in value for char in PLACEHOLDER_CHARS)


# ── the skills directories ───────────────────────────────────────────────────


def walk_skills(agent: str, root: Path, errors: list[str]) -> SkillsTree:
    """The ``SKILL.md`` files and Markdown documents below ``root``; every link found is reported, none followed.

    What the live validator skips (``skill_files.is_visible``: hidden entries, caches) is skipped here too.
    """
    skills: list[Path] = []
    docs: list[Path] = []
    if root.is_symlink():
        errors.append(f"agent {agent}: the skills directory must not be a link: {root}")
        return SkillsTree(root, skills, docs)
    for directory, dirnames, filenames in os.walk(root):
        base = Path(directory)
        dirnames[:] = sorted(name for name in dirnames if skill_files.is_visible((name,)))
        for name in dirnames:
            if (base / name).is_symlink():
                errors.append(f"agent {agent}: skills must not contain links: {base / name}")
        for name in sorted(filenames):
            path = base / name
            if not skill_files.is_visible((name,)):
                continue
            if path.is_symlink():
                errors.append(f"agent {agent}: skills must not contain links: {path}")
            elif path.suffix == MARKDOWN_SUFFIX:
                docs.append(path)
                if name == SKILL_FILE:
                    skills.append(path)
    return SkillsTree(root, skills, docs)


def _staged_children(root: Path) -> set[str]:
    """The entries of a skills directory the staging root links: what its glob finds, less the cache."""
    return {path.name for path in root.iterdir() if not path.name.startswith(".") and path.name != STAGING_SKIPPED}


def agent_trees(agent: str, sources: team.Sources, errors: list[str]) -> list[SkillsTree]:
    """The agent's skills directories that exist, public first; the public one records what the overlay replaces."""
    roots = [
        source_tree.team_dir(hermes) / agent / SKILLS_DIR
        for hermes in (sources.hermes, sources.overlay)
        if hermes is not None
    ]
    trees = [walk_skills(agent, root, errors) for root in roots if os.path.lexists(root)]
    if len(trees) == 2 and all(tree.root.is_dir() and not tree.root.is_symlink() for tree in trees):
        public, overlay = trees
        shared = _staged_children(public.root) & _staged_children(overlay.root)
        for name in sorted(shared):
            errors.append(
                f"agent {agent}: {name} is in both the public and the overlay skills; the staged home links the"
                f" overlay's and the public one is gone: {public.root / name} and {overlay.root / name}"
            )
        trees[0] = public._replace(replaced=frozenset(shared))
    return trees


def _staged_skills(trees: list[SkillsTree]) -> list[Path]:
    """The ``SKILL.md`` files the staged home holds: those of every tree, less the public ones the overlay replaces."""
    return [
        path
        for tree in trees
        for path in tree.skills
        if path.relative_to(tree.root).parts[0] not in tree.replaced
    ]


def _check_frontmatter(agent: str, path: Path, errors: list[str]) -> None:
    found: list[str] = []
    try:
        data = skill_files.skill_frontmatter(path, found)
    except (OSError, UnicodeDecodeError, skill_files.yaml.YAMLError) as exc:
        data = None
        found.append(f"frontmatter cannot be read ({type(exc).__name__}): {path}")
    if data is not None:
        for key in REQUIRED_FRONTMATTER:
            value = data.get(key)
            if not (isinstance(value, str) and value.strip()):
                found.append(f"frontmatter needs a {key}: {path}")
    errors.extend(f"agent {agent}: {message}" for message in found)


def _catalog(agent: str, trees: list[SkillsTree], errors: list[str]) -> Catalog:
    """Every staged skill under each alias; a declared name two different skills share is reported.

    A directory name or a relative path two skills share is no error by itself: the runtime leaves that
    alias ambiguous and the skill is loaded by its declared name (``Reach.problem`` reports a reference
    that needs the alias).
    """
    aliases: dict[str, list[Path]] = {}
    declared: dict[str, list[Path]] = {}
    for tree in trees:
        for path in _staged_skills([tree]):
            for key in _alias_keys(path, tree.root):
                _add_distinct(aliases, key, path)
            _add_distinct(declared, _declared_name(path), path)
    for name, paths in sorted(declared.items()):
        if len(paths) > 1 and not _same_skill(paths):
            errors.append(f"agent {agent}: skill name {name} is not unique: {' and '.join(map(str, paths))}")
    return Catalog(aliases, declared)


def _read_docs(agent: str, trees: list[SkillsTree], errors: list[str]) -> dict[Path, str]:
    texts: dict[Path, str] = {}
    for tree in trees:
        for doc in tree.docs:
            try:
                texts[doc] = doc.read_text(encoding="utf-8")
            except (OSError, UnicodeDecodeError) as exc:
                errors.append(f"agent {agent}: document cannot be read ({type(exc).__name__}): {doc}")
    return texts


def _check_links(agent: str, trees: list[SkillsTree], texts: dict[Path, str], errors: list[str]) -> None:
    roots = [tree.root.resolve() for tree in trees]
    for doc, text in texts.items():
        for link, target in skill_files.links_in_text(text, doc.parent):
            if _has_placeholder(link):
                continue
            if not any(target.is_relative_to(root) for root in roots):
                errors.append(f"agent {agent}: link leaves the agent's skills: {link} in {doc}")
            elif not target.is_file():
                errors.append(f"agent {agent}: link is broken: {link} in {doc}")


# ── the plugins ──────────────────────────────────────────────────────────────


class PluginEntry(NamedTuple):
    """A plugin that ships skills: its directory, its key in ``plugins.entries`` and its skills."""

    directory: Path
    plugin_id: str
    skills: dict[str, Path]


class PluginIndex:
    """The plugins the staging root links and the third-party packages it installs, and each one's audience.

    The public tree's plugins come first and the overlay's after: at the same place (``<group>/<name>``)
    the overlay's replaces the public one, as its link does in the staged home. Only a directory with a
    ``plugin.yaml`` is a plugin (the staging root links nothing else of a group, bar ``_`` code
    directories): data the overlay keeps at a plugin's place hides nothing. A plugin of one name at two
    places, and a package in both manifests (which ``external-plugins.py`` refuses), are reported.
    """

    def __init__(self, sources: team.Sources, errors: list[str]) -> None:
        slots: dict[str, tuple[int, Path]] = {}
        for order, hermes in enumerate((sources.hermes, sources.overlay)):
            if hermes is not None:
                for slot, directory in skill_files.plugin_directories(hermes / "plugins", manifest_only=True).items():
                    slots[slot] = (order, directory)  # the overlay's link replaces the public one at its slot
        self.plugins: dict[str, PluginEntry] = {}
        for slot, (_, directory) in sorted(slots.items(), key=lambda item: item[1][0]):
            skills = {path.parent.name: path for path in sorted((directory / "skills").glob("*/SKILL.md"))}
            known = self.plugins.get(directory.name)
            if known is not None:
                errors.append(
                    f"plugin {directory.name} is at {known.plugin_id} and at {slot}, and both are staged:"
                    f" {known.directory} and {directory}"
                )
            self.plugins[directory.name] = PluginEntry(directory, slot, skills)
        self.pins = skill_files.external_plugin_pins(sources.hermes)
        if sources.overlay is not None:
            self.pins = {**self._overlay_pins(sources.overlay / OVERLAY_PINS_FILE, errors), **self.pins}
        self._answers: dict[tuple[str, str, str], set[str] | str] = {}

    def _overlay_pins(self, manifest: Path, errors: list[str]) -> dict[str, dict[str, Any]]:
        try:
            local = skill_files.read_pins(manifest)
        except (OSError, ValueError) as exc:
            errors.append(f"the overlay's external plugins manifest cannot be read ({type(exc).__name__}): {manifest}")
            return {}
        if not isinstance(local, dict):
            errors.append(f"the overlay's external plugins manifest must be an object: {manifest}")
            return {}
        for name in sorted(set(local) & set(self.pins)):
            errors.append(f"third-party plugin {name} is in both the tracked and the overlay's manifest: {manifest}")
        return local

    def audience(self, plugin: str, agent: str, entries: dict[str, Any]) -> set[str] | str:
        """The skills of ``plugin`` that its ``register_skills`` gives ``agent``, or why that cannot be told.

        ``entries`` is the configuration's ``plugins.entries``: the plugin reads its own settings there,
        among them the owner (``plugins/_shared/owner.py``). The answer comes from ``plugin_audience.py``
        run as a process of its own, once for each plugin, agent and settings.
        """
        entry = self.plugins[plugin]
        block = entries.get(entry.plugin_id)
        settings = block.get("settings") if isinstance(block, dict) else None
        settings_json = json.dumps(settings if isinstance(settings, dict) else {}, sort_keys=True, default=str)
        key = (plugin, agent, settings_json)
        if key not in self._answers:
            self._answers[key] = _probe(plugin, entry, agent, settings_json)
        return self._answers[key]


def _probe(plugin: str, entry: PluginEntry, agent: str, settings_json: str) -> set[str] | str:
    """Ask ``plugin_audience.py`` what ``entry``'s plugin registers for ``agent``; a failure is the reason, as text."""
    command = [sys.executable, "-B", str(AUDIENCE_PROBE), str(entry.directory.absolute()), entry.plugin_id, agent, settings_json]
    with tempfile.TemporaryDirectory() as scratch:
        work, home, hermes_home = (Path(scratch) / name for name in ("cwd", "home", "hermes-home"))
        for directory in (work, home, hermes_home):
            directory.mkdir()
        env = {key: value for key, value in os.environ.items() if key in PROBE_ENV_KEPT or key.startswith("LC_")}
        env.update(HOME=str(home), HERMES_HOME=str(hermes_home), PYTHONDONTWRITEBYTECODE="1")
        try:
            done = subprocess.run(
                command, capture_output=True, text=True, timeout=PROBE_TIMEOUT, cwd=work, stdin=subprocess.DEVNULL, env=env,
            )
        except subprocess.TimeoutExpired:
            return f"the plugin {plugin} did not answer within {PROBE_TIMEOUT} s"
        except OSError as exc:
            return f"the plugin {plugin} cannot be started ({type(exc).__name__}: {exc})"
    lines = done.stdout.strip().splitlines()
    try:
        answer = json.loads(lines[-1]) if lines else None
    except ValueError:
        answer = None
    if done.returncode != 0 or not isinstance(answer, dict):
        tail = done.stderr.strip().splitlines()[-1:] or ["no answer"]
        return f"the plugin {plugin} gave no answer (exit {done.returncode}): {tail[0][:200]}"
    if "error" in answer:
        return str(answer["error"])
    return set(answer.get("skills", []))


# ── what an agent can load ───────────────────────────────────────────────────


def external_mounts(
    agent: str, config: Path, data: dict[str, Any], sources: team.Sources, errors: list[str]
) -> list[Path]:
    """The directories of a configuration's ``skills.external_dirs``, as the agent's home sees them.

    The runtime resolves a relative entry against the agent's home; in the team tree that is
    ``<team>/<agent>/`` of the public tree (the staging root seeds one home per agent, so the overlay's
    configuration resolves there too). An absolute or ``~`` entry is as written. A relative entry that
    resolves outside the team directory is reported: the staged homes hold nothing there.
    """
    team_root = source_tree.team_dir(sources.hermes)
    home = team_root / agent
    resolved_team_root = team_root.resolve()
    mounts: list[Path] = []
    for entry in skill_files.external_dir_entries(data):
        path = skill_files.resolve_external_dir(entry, home)
        if not Path(entry).expanduser().is_absolute() and not path.is_relative_to(resolved_team_root):
            errors.append(
                f"agent {agent}: skills.external_dirs entry {entry} leaves the team tree"
                f" (it resolves against {home}): {config}"
            )
        mounts.append(path)
    return mounts


class Reach:
    """What ``skill_view`` can load for one agent under one of its configurations."""

    def __init__(
        self, agent: str, config: Path, data: dict[str, Any], catalog: Catalog, plugins: PluginIndex, mounts: list[Path]
    ) -> None:
        self.agent = agent
        self.config = config
        self.data = data
        self.catalog = catalog
        self.plugins = plugins
        section = data.get("plugins") if isinstance(data.get("plugins"), dict) else {}
        self.enabled = set(team.enabled_names(data))
        entries = section.get("entries")
        self.entries: dict[str, Any] = entries if isinstance(entries, dict) else {}
        self.external = Catalog({}, {})
        self.undecided = False
        for directory in mounts:
            if not directory.is_dir():
                self.undecided = True
                continue
            for path in skill_files.indexed_skill_files(directory):
                for key in _alias_keys(path, directory):
                    _add_distinct(self.external.aliases, key, path)
                _add_distinct(self.external.declared, _declared_name(path), path)

    def problem(self, name: str, file_path: str | None = None) -> str | None:
        """Why ``skill_view(name, file_path)`` finds nothing for the agent, or None when it resolves.

        A bare name is looked up as the runtime does: the agent's own skills first, then
        ``skills.external_dirs``; the first tier that holds the alias decides, and an alias that two
        different skills of that tier share is ambiguous.
        """
        if ":" in name:
            plugin, _, skill = name.partition(":")
            return self._plugin_problem(plugin, skill, file_path)
        for tier in (self.catalog, self.external):
            candidates = tier.aliases.get(name)
            if not candidates:
                continue
            found = _pick(candidates)
            if found is not None:
                return _missing_file(found.parent, file_path)
            if len(tier.declared.get(name, ())) > 1:
                return None  # a declared name two skills share: reported once, where it is
            return (
                f"names an ambiguous skill alias {name}: {' and '.join(map(str, candidates))},"
                " use its declared name"
            )
        if self.undecided:
            return None
        return "names no skill of the agent or of its skills.external_dirs"

    def _plugin_problem(self, plugin: str, skill: str, file_path: str | None) -> str | None:
        entry = self.plugins.plugins.get(plugin)
        shipped = entry.skills.get(skill) if entry is not None else None
        pinned = skill in (self.plugins.pins.get(plugin) or {}).get("skills", ())
        if not (plugin and skill) or (shipped is None and not pinned):
            return "names no skill that a plugin ships"
        if plugin not in self.enabled:
            return f"names a skill of the plugin {plugin}, which the configuration does not enable"
        if shipped is None:
            return None  # a third-party package: its pin lists the skills it ships, and it serves every profile
        audience = self.plugins.audience(plugin, self.agent, self.entries)
        if isinstance(audience, str):
            return f"names a plugin skill that cannot be checked: {audience}"
        if skill not in audience:
            return f"names a skill that the plugin {plugin} does not give to the agent"
        return _missing_file(shipped.parent, file_path)


def _missing_file(skill_dir: Path, file_path: str | None) -> str | None:
    """Why ``file_path`` is no file of the skill in ``skill_dir``, or None when it is (or names none)."""
    if not file_path or _has_placeholder(file_path):
        return None
    target = (skill_dir / file_path).resolve()
    if target.is_file() and target.is_relative_to(skill_dir.resolve()):
        return None
    return f"names a file the skill does not have: {file_path}"


# ── the references ───────────────────────────────────────────────────────────


def _view_call(name: str, file_path: str | None) -> str:
    return f'skill_view(name="{name}"' + (f', file_path="{file_path}")' if file_path else ")")


def _check_references(agent: str, reach: Reach, skills: list[Path], texts: dict[Path, str], errors: list[str]) -> None:
    """Every ``skill_view`` call of a skill's ``SKILL.md`` and ``references/**/*.md`` resolves under ``reach``."""
    for skill in skills:
        references = skill.parent / REFERENCES_DIR
        for doc, text in texts.items():
            if doc != skill and not doc.is_relative_to(references):
                continue
            calls = dict.fromkeys(skill_files.SKILL_VIEW_CALL.findall(text))
            for name, file_path in calls:
                if _has_placeholder(name):
                    continue
                problem = reach.problem(name, file_path or None)
                if problem:
                    errors.append(
                        f"agent {agent}: {_view_call(name, file_path or None)} {problem} (config {reach.config}): {doc}"
                    )


def _check_auto_load(agent: str, reach: Reach, errors: list[str]) -> None:
    """The skills the configuration loads at the start of a session exist for the agent."""
    skills_cfg = reach.data.get("skills")
    listed = skills_cfg.get("auto_load") if isinstance(skills_cfg, dict) else None
    if listed is None:
        return
    if not isinstance(listed, list) or not all(isinstance(name, str) for name in listed):
        errors.append(f"agent {agent}: skills.auto_load must be a list of skill names: {reach.config}")
        return
    for name in listed:
        problem = reach.problem(name)
        if problem:
            errors.append(f"agent {agent}: skills.auto_load entry {name!r} {problem}: {reach.config}")


def _check_external_names(agent: str, reach: Reach, errors: list[str]) -> None:
    """No declared name of the agent's skills is one of ``skills.external_dirs`` skills (the own skill would
    shadow it), and no two external skills declare the same name."""
    for name, paths in sorted(reach.catalog.declared.items()):
        for path in paths:
            for other in reach.external.declared.get(name, ()):
                if other.resolve() != path.resolve():
                    errors.append(
                        f"agent {agent}: skill name {name} is not unique: {path} and {other}"
                        f" (skills.external_dirs of {reach.config})"
                    )
    for name, found in sorted(reach.external.declared.items()):
        if len(found) > 1 and not _same_skill(found):
            errors.append(
                f"agent {agent}: skill name {name} is not unique in skills.external_dirs of {reach.config}:"
                f" {' and '.join(str(path) for path in found)}"
            )


# ── the pass ─────────────────────────────────────────────────────────────────


def _agent_names(sources: team.Sources, configs: dict[str, list[Path]]) -> list[str]:
    """The agents with a configuration or a skills directory, in either tree."""
    names = set(configs)
    for hermes in (sources.hermes, sources.overlay):
        directory = source_tree.team_dir(hermes) if hermes is not None else None
        if directory is None or not directory.is_dir():
            continue
        names.update(child.name for child in directory.iterdir() if child.is_dir() and os.path.lexists(child / SKILLS_DIR))
    return sorted(names)


def validate_agent_skills(
    agent: str, sources: team.Sources, config_paths: list[Path], plugins: PluginIndex, errors: list[str]
) -> int:
    """One agent's skills; returns how many ``SKILL.md`` files it holds."""
    trees = agent_trees(agent, sources, errors)
    skills = [path for tree in trees for path in tree.skills]
    for path in skills:
        _check_frontmatter(agent, path, errors)
    catalog = _catalog(agent, trees, errors)
    texts = _read_docs(agent, trees, errors)
    _check_links(agent, trees, texts, errors)
    if skills and not config_paths:
        errors.append(f"agent {agent} has skills but no configuration to check them against: {trees[0].root}")
    staged = _staged_skills(trees)
    for config in config_paths:
        data = skill_files.load_mapping(config)
        if data is None:
            continue  # the ownership pass reports a configuration that cannot be read
        reach = Reach(agent, config, data, catalog, plugins, external_mounts(agent, config, data, sources, errors))
        _check_external_names(agent, reach, errors)
        _check_references(agent, reach, staged, texts, errors)
        _check_auto_load(agent, reach, errors)
    return len(skills)


def validate_team_skills(errors: list[str], sources: team.Sources | None = None) -> int:
    """The skills pass: every agent of the team tree (public and overlay). Returns the ``SKILL.md`` files checked.

    A tree with no agent directory checks none.
    """
    sources = sources or team.default_sources()
    plugins = PluginIndex(sources, errors)
    configs: dict[str, list[Path]] = {}
    for agent, path in team.agent_configs(sources):
        configs.setdefault(agent, []).append(path)
    return sum(
        validate_agent_skills(agent, sources, configs.get(agent, []), plugins, errors)
        for agent in _agent_names(sources, configs)
    )
