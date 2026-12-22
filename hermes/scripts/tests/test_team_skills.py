"""The team's skills pass: every agent's skills, public and overlay, against its configurations.

Fixture trees are written under ``tmp_path`` (a public ``hermes/`` root and an overlay's); configurations are
JSON, a YAML subset. The real tree is checked as it is. Agent, plugin and skill names in fixtures are
neutral: no private name is spelled here.
"""

from __future__ import annotations

import importlib.util
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

SCRIPTS = Path(__file__).resolve().parents[1]
HERMES = SCRIPTS.parent


def load(name: str, filename: str):
    if name not in sys.modules:
        spec = importlib.util.spec_from_file_location(name, SCRIPTS / filename)
        assert spec and spec.loader
        module = importlib.util.module_from_spec(spec)
        sys.modules[name] = module
        spec.loader.exec_module(module)
    return sys.modules[name]


skills_pass = load("hermes_team_skills", "team_skills.py")
team = sys.modules["hermes_team_ownership"]
source_tree = sys.modules["hermes_source_tree"]

AGENT = "example"
OTHER = "other"

PLUGIN_SOURCE = '''\
from pathlib import Path

SKILLS = {"read": {"example", "other"}, "manage": {"example"}}
OWNER_SKILLS = {"manage"}


def register_skills(ctx, profile):
    owner = ctx.get_config("owner", "example")
    for name, audience in SKILLS.items():
        if (profile != owner) if name in OWNER_SKILLS else (profile not in audience):
            continue
        from agent.skill_utils import parse_frontmatter

        path = Path(__file__).resolve().parent / "skills" / name / "SKILL.md"
        meta, _ = parse_frontmatter(path.read_text(encoding="utf-8"))
        ctx.register_skill(name, path, description=meta["description"], frontmatter=meta)
'''


def put(path: Path, text: str = "") -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


def document(name: str | None, description: str | None = "Does a thing.", body: str = "Body.\n") -> str:
    lines = ["---"]
    if name is not None:
        lines.append(f"name: {name}")
    if description is not None:
        lines.append(f"description: {description}")
    return "\n".join([*lines, "---", body])


def config(enabled=(), entries=None, external=(), auto_load=None) -> dict:
    data: dict = {"plugins": {"enabled": list(enabled)}, "skills": {"external_dirs": [str(path) for path in external]}}
    if entries is not None:
        data["plugins"]["entries"] = entries
    if auto_load is not None:
        data["skills"]["auto_load"] = auto_load
    return data


class Tree:
    """A public ``hermes/`` root and an overlay's under ``tmp_path``; the overlay counts once it has a file."""

    def __init__(self, tmp_path: Path) -> None:
        self.public = tmp_path / "public" / "hermes"
        self.overlay = tmp_path / "overlay" / "hermes"
        self.public.mkdir(parents=True)
        self.tmp = tmp_path

    def skills_dir(self, root: Path, agent: str = AGENT) -> Path:
        return source_tree.team_dir(root) / agent / "skills"

    def skill(
        self, rel: str, *, name: str | None = "", overlay: bool = False, agent: str = AGENT, description="Does a thing.",
        body: str | None = None,
    ) -> Path:
        """``<skills>/<rel>/SKILL.md``, named after its directory unless ``name`` says otherwise.

        The body differs from skill to skill unless given: byte-identical copies are one skill to the runtime.
        """
        root = self.overlay if overlay else self.public
        declared = Path(rel).name if name == "" else name
        text = f"Body of {rel} ({agent}).\n" if body is None else body
        return put(self.skills_dir(root, agent) / rel / "SKILL.md", document(declared, description, text))

    def reference(self, rel: str, text: str, *, overlay: bool = False, agent: str = AGENT) -> Path:
        return put(self.skills_dir(self.overlay if overlay else self.public, agent) / rel, text)

    def config(self, data: dict, *, overlay: bool = False, agent: str = AGENT) -> Path:
        root = self.overlay if overlay else self.public
        filename = "config.yaml" if overlay else "config.example.yaml"
        return put(source_tree.team_dir(root) / agent / filename, json.dumps(data))

    def plugin(
        self, plugin_id: str, skills: tuple[str, ...] = ("read", "manage"), source: str = PLUGIN_SOURCE, overlay: bool = False
    ) -> Path:
        directory = (self.overlay if overlay else self.public) / "plugins" / plugin_id
        put(directory / "plugin.yaml", json.dumps({"name": plugin_id.rsplit("/", 1)[-1]}))
        put(directory / "__init__.py", source)
        for skill in skills:
            put(directory / "skills" / skill / "SKILL.md", document(skill, "Plugin skill."))
        return directory

    def pins(self, data: dict, *, overlay: bool = False) -> None:
        path = self.overlay / "external-plugins.json" if overlay else self.public / "scripts" / "external-plugins.json"
        put(path, json.dumps(data))

    def external(self, *skills: str, directory: str = "external") -> Path:
        root = self.tmp / directory
        for skill in skills:
            put(root / skill / "SKILL.md", document(skill, body=f"In {directory}.\n"))
        root.mkdir(parents=True, exist_ok=True)
        return root

    def sources(self):
        return team.Sources(self.public, self.overlay if self.overlay.is_dir() else None)

    def check(self) -> tuple[list[str], int]:
        errors: list[str] = []
        count = skills_pass.validate_team_skills(errors, self.sources())
        return errors, count


@pytest.fixture
def tree(tmp_path: Path) -> Tree:
    return Tree(tmp_path)


def mentions(errors: list[str], *texts: str) -> bool:
    return any(all(text in error for text in texts) for error in errors)


def only(errors: list[str], *texts: str) -> None:
    """Exactly one error, and it says all of ``texts``."""
    assert len(errors) == 1 and mentions(errors, *texts), errors


# ── a good tree and the real one ─────────────────────────────────────────────


def test_a_good_tree_passes_and_counts_its_skills(tree: Tree) -> None:
    external = tree.external("shared-lookup")
    tree.plugin("web3/example-plugin")
    tree.pins({"third-party": {"skills": ["service"]}})
    tree.config(
        config(["example-plugin", "third-party"], external=[external], auto_load=["kernel", "third-party:service"]),
    )
    tree.skill(
        "kernel",
        body=(
            'Load skill_view(name="shared-lookup"), skill_view(name="worker") and skill_view(name="example-plugin:read").\n'
            'Read skill_view(name="worker", file_path="references/guide.md") and [the guide](references/guide.md).\n'
            'Also skill_view(name="third-party:service") and a template skill_view(name="<name>").\n'
        ),
    )
    tree.reference("kernel/references/guide.md", "Back to [the kernel](../SKILL.md); see https://example.com/x and [here](#top).\n")
    tree.skill("workflows/worker", body='Needs skill_view(name="kernel") and the path form skill_view(name="workflows/worker").\n')
    tree.reference("workflows/worker/references/guide.md", 'skill_view(name="kernel", file_path="references/guide.md")\n')
    tree.skill("private-one", overlay=True, body='skill_view(name="kernel")\n')
    tree.config(config(["example-plugin", "third-party"], external=[external]), overlay=True)
    errors, count = tree.check()
    assert errors == [] and count == 3


def test_the_real_team_tree_passes() -> None:
    errors: list[str] = []
    count = skills_pass.validate_team_skills(errors)
    assert errors == [] and count >= 0


def test_a_tree_with_no_agent_checks_nothing(tree: Tree) -> None:
    assert tree.check() == ([], 0)


# ── frontmatter ──────────────────────────────────────────────────────────────


def test_frontmatter_must_parse_and_name_and_describe_the_skill(tree: Tree) -> None:
    tree.config(config())
    bare = put(tree.skills_dir(tree.public) / "bare" / "SKILL.md", "Just text.\n")
    broken = put(tree.skills_dir(tree.public) / "broken" / "SKILL.md", "---\nname: [\n---\nBody\n")
    nameless = tree.skill("nameless", name=None)
    undescribed = tree.skill("undescribed", description=None)
    blank = tree.skill("blank", description="''")
    errors, count = tree.check()
    assert count == 5
    assert mentions(errors, f"agent {AGENT}", "missing or invalid frontmatter", str(bare))
    assert mentions(errors, f"agent {AGENT}", "frontmatter cannot be read", str(broken))
    assert mentions(errors, f"agent {AGENT}", "needs a name", str(nameless))
    assert mentions(errors, f"agent {AGENT}", "needs a description", str(undescribed))
    assert mentions(errors, f"agent {AGENT}", "needs a description", str(blank))
    assert len(errors) == 5, errors


def test_the_overlay_skills_get_the_same_checks(tree: Tree) -> None:
    tree.config(config())
    bare = put(tree.skills_dir(tree.overlay) / "bare" / "SKILL.md", "Just text.\n")
    errors, _ = tree.check()
    only(errors, "missing or invalid frontmatter", str(bare))


def test_hidden_and_cache_directories_hold_no_skills(tree: Tree) -> None:
    tree.config(config())
    put(tree.skills_dir(tree.public) / ".hidden" / "SKILL.md", "no frontmatter")
    put(tree.skills_dir(tree.public) / "kernel" / "__pycache__" / "SKILL.md", "no frontmatter")
    put(tree.skills_dir(tree.public) / "kernel" / "node_modules" / "pkg" / "SKILL.md", "no frontmatter")
    tree.skill("kernel")
    assert tree.check() == ([], 1)


# ── links ────────────────────────────────────────────────────────────────────


def test_no_link_may_sit_below_the_skills(tree: Tree) -> None:
    tree.config(config())
    tree.skill("kernel")
    target = tree.tmp / "elsewhere"
    target.mkdir()
    put(target / "note.md", "x")
    os.symlink(target, tree.skills_dir(tree.public) / "linked-dir")
    os.symlink(target / "note.md", tree.skills_dir(tree.public) / "kernel" / "linked-file.md")
    tree.skill("overlay-one", overlay=True)
    os.symlink(target, tree.skills_dir(tree.overlay) / "overlay-link")
    errors, _ = tree.check()
    assert mentions(errors, f"agent {AGENT}", "links", "linked-dir")
    assert mentions(errors, f"agent {AGENT}", "links", "linked-file.md")
    assert mentions(errors, f"agent {AGENT}", "links", "overlay-link")
    assert len(errors) == 3, errors


def test_the_skills_directory_itself_may_not_be_a_link(tree: Tree) -> None:
    tree.config(config())
    real = tree.tmp / "real-skills"
    put(real / "kernel" / "SKILL.md", document("kernel"))
    skills = tree.skills_dir(tree.public)
    skills.parent.mkdir(parents=True, exist_ok=True)
    os.symlink(real, skills)
    errors, count = tree.check()
    only(errors, f"agent {AGENT}", "must not be a link", str(skills))
    assert count == 0


def test_a_hidden_entry_is_skipped_even_when_it_is_a_link(tree: Tree) -> None:
    tree.config(config())
    tree.skill("kernel")
    os.symlink(tree.tmp, tree.skills_dir(tree.public) / ".store")
    assert tree.check() == ([], 1)


# ── names ────────────────────────────────────────────────────────────────────


def test_a_name_is_unique_across_public_and_overlay(tree: Tree) -> None:
    tree.config(config())
    public = tree.skill("group-a/one")
    overlay = tree.skill("group-b/one", overlay=True)
    errors, _ = tree.check()
    only(errors, f"agent {AGENT}", "skill name one is not unique", str(public), str(overlay))


def test_a_declared_name_is_unique(tree: Tree) -> None:
    tree.config(config())
    tree.skill("first", name="shared-name")
    tree.skill("second", name="shared-name", overlay=True)
    tree.skill("third", name="first")
    errors, _ = tree.check()
    only(errors, "skill name shared-name is not unique")


def test_skills_may_share_a_directory_name_when_their_declared_names_differ(tree: Tree) -> None:
    """``writing/chat/message`` and ``writing/mail/message``, as the live Writer lays them out."""
    tree.config(config())
    tree.skill("writing/chat/message", name="chat-message")
    tree.skill("writing/mail/message", name="mail-message")
    tree.skill("user", body='skill_view(name="chat-message") skill_view(name="writing/mail/message")\n')
    assert tree.check() == ([], 3)


def test_a_reference_through_a_shared_directory_name_is_ambiguous(tree: Tree) -> None:
    tree.config(config(auto_load=["message"]))
    tree.skill("writing/chat/message", name="chat-message")
    tree.skill("writing/mail/message", name="mail-message")
    doc = tree.skill("user", body='skill_view(name="message")\n')
    errors, _ = tree.check()
    assert mentions(errors, 'skill_view(name="message")', "names an ambiguous skill alias message", "use its declared name", str(doc))
    assert mentions(errors, "skills.auto_load entry 'message'", "names an ambiguous skill alias message")
    assert len(errors) == 2, errors


def test_a_relative_path_resolves_where_the_directory_name_is_shared(tree: Tree) -> None:
    tree.config(config())
    tree.skill("writing/chat/message", name="chat-message", body="Chat.\n")
    tree.skill("writing/mail/message", name="mail-message")
    tree.reference("writing/chat/message/references/guide.md", "x\n")
    tree.skill(
        "user",
        body=(
            'skill_view(name="writing/chat/message") '
            'skill_view(name="writing/chat/message", file_path="references/guide.md") '
            'skill_view(name="writing/mail/message", file_path="references/guide.md")\n'
        ),
    )
    errors, _ = tree.check()
    only(errors, 'name="writing/mail/message", file_path="references/guide.md"', "names a file the skill does not have")


def test_identical_copies_are_not_ambiguous(tree: Tree) -> None:
    tree.config(config())
    tree.skill("a/copy", description="Same.", body="Same body.\n")
    tree.skill("b/copy", description="Same.", body="Same body.\n", overlay=True)
    tree.skill("user", body='skill_view(name="copy")\n')
    assert tree.check() == ([], 3)


def test_an_own_skill_wins_an_alias_over_the_external_dirs(tree: Tree) -> None:
    external = tree.external()
    put(external / "a" / "message" / "SKILL.md", document("external-a"))
    put(external / "b" / "message" / "SKILL.md", document("external-b"))
    tree.config(config(external=[external]))
    tree.skill("writing/message", name="own-message")
    tree.skill("user", body='skill_view(name="message")\n')
    assert tree.check() == ([], 2)


def test_a_shared_alias_of_the_external_dirs_is_ambiguous(tree: Tree) -> None:
    external = tree.external()
    put(external / "a" / "message" / "SKILL.md", document("external-a"))
    put(external / "b" / "message" / "SKILL.md", document("external-b"))
    tree.config(config(external=[external]))
    tree.skill("user", body='skill_view(name="message") skill_view(name="a/message") skill_view(name="external-b")\n')
    errors, _ = tree.check()
    only(errors, 'skill_view(name="message")', "names an ambiguous skill alias message")


def test_an_own_directory_name_may_equal_an_external_declared_name(tree: Tree) -> None:
    """Only the declared name shadows an external skill; a directory name is an alias the own skill wins."""
    external = tree.external("lookup")
    tree.config(config(external=[external]))
    tree.skill("tools/lookup", name="own-lookup")
    assert tree.check() == ([], 1)


def test_the_same_name_of_two_agents_is_no_duplicate(tree: Tree) -> None:
    tree.config(config())
    tree.config(config(), agent=OTHER)
    tree.skill("kernel")
    tree.skill("kernel", agent=OTHER)
    assert tree.check() == ([], 2)


def test_an_entry_in_both_trees_hides_the_public_one(tree: Tree) -> None:
    tree.config(config())
    tree.skill("shared/hidden-skill", body="Public.\n")
    tree.skill("shared/visible-skill", overlay=True)
    tree.skill("user", body='skill_view(name="hidden-skill")\n')
    errors, count = tree.check()
    assert count == 3
    assert mentions(errors, f"agent {AGENT}", "shared is in both the public and the overlay skills")
    assert mentions(errors, 'skill_view(name="hidden-skill")', "names no skill of the agent")
    assert len(errors) == 2, errors


def test_a_skill_at_the_same_path_in_both_trees_is_one_collision(tree: Tree) -> None:
    tree.config(config())
    tree.skill("kernel")
    tree.skill("kernel", overlay=True)
    errors, count = tree.check()
    only(errors, "kernel is in both the public and the overlay skills")
    assert count == 2


def test_a_name_is_unique_across_the_external_dirs(tree: Tree) -> None:
    external = tree.external("lookup", "other-lookup")
    tree.config(config(external=[external]))
    own = tree.skill("lookup")
    tree.skill("unrelated")
    errors, _ = tree.check()
    only(errors, f"agent {AGENT}", "skill name lookup is not unique", str(own), "skills.external_dirs")


def test_an_external_dir_that_lists_the_agents_own_skill_is_no_duplicate(tree: Tree) -> None:
    tree.skill("kernel")
    tree.config(config(external=[tree.skills_dir(tree.public)]))
    assert tree.check() == ([], 1)


def test_two_external_skills_of_one_name_are_a_duplicate(tree: Tree) -> None:
    first = tree.external("lookup", "unique", directory="ext-a")
    second = tree.external("lookup", directory="ext-b")
    tree.config(config(external=[first, second]))
    tree.skill("kernel")
    errors, _ = tree.check()
    only(errors, f"agent {AGENT}", "skill name lookup is not unique in skills.external_dirs", "ext-a", "ext-b")


def test_one_external_skill_reached_twice_is_no_duplicate(tree: Tree) -> None:
    external = tree.external("lookup")
    tree.config(config(external=[external, external, external.parent / "external" / ".." / "external"]))
    tree.skill("kernel")
    assert tree.check() == ([], 1)


def test_two_external_skills_of_one_name_in_one_dir_are_a_duplicate(tree: Tree) -> None:
    external = tree.external("lookup")
    put(external / "nested" / "lookup" / "SKILL.md", document("lookup"))
    tree.config(config(external=[external]))
    tree.skill("kernel")
    errors, _ = tree.check()
    only(errors, "skill name lookup is not unique in skills.external_dirs")


def test_each_configuration_has_its_own_external_dirs(tree: Tree) -> None:
    external = tree.external("lookup")
    tree.config(config())
    overlay_config = tree.config(config(external=[external]), overlay=True)
    tree.skill("lookup")
    errors, _ = tree.check()
    only(errors, "skill name lookup is not unique", str(overlay_config))


# ── skill_view ───────────────────────────────────────────────────────────────


def test_a_skill_view_resolves_to_a_skill_of_the_agent_or_of_its_external_dirs(tree: Tree) -> None:
    tree.config(config(external=[tree.external("shared-lookup")]))
    tree.skill(
        "kernel",
        body='skill_view(name="kernel") skill_view(name="shared-lookup") skill_view(name="missing-skill")\n',
    )
    errors, _ = tree.check()
    only(errors, f"agent {AGENT}", 'skill_view(name="missing-skill")', "names no skill of the agent", "config.example.yaml")


def test_the_references_are_read_too_and_the_error_names_their_file(tree: Tree) -> None:
    tree.config(config())
    tree.skill("kernel")
    reference = tree.reference("kernel/references/deep/guide.md", 'skill_view(name="nowhere")\n')
    tree.reference("kernel/notes.md", 'skill_view(name="not-read")\n')
    errors, _ = tree.check()
    only(errors, 'skill_view(name="nowhere")', str(reference))


def test_a_skill_view_is_checked_against_every_configuration(tree: Tree) -> None:
    external = tree.external("overlay-only")
    tree.config(config())
    overlay_config = tree.config(config(external=[external]), overlay=True)
    example_config = tree.public / "agents" / AGENT / "config.example.yaml"
    tree.skill("kernel", body='skill_view(name="overlay-only")\n')
    errors, _ = tree.check()
    only(errors, 'skill_view(name="overlay-only")', str(example_config))
    assert str(overlay_config) not in errors[0]


def test_a_template_name_is_no_reference(tree: Tree) -> None:
    tree.config(config())
    tree.skill("kernel", body='skill_view(name="<name>") skill_view(name="${NAME}") skill_view(name="a*")\n')
    assert tree.check() == ([], 1)


def test_a_missing_external_dir_leaves_a_reference_undecided(tree: Tree) -> None:
    tree.config(config(external=[tree.tmp / "absent"]))
    tree.skill("kernel", body='skill_view(name="in-the-absent-dir") skill_view(name="kernel", file_path="nope.md")\n')
    errors, _ = tree.check()
    only(errors, 'file_path="nope.md"', "names a file the skill does not have")


def test_a_file_path_of_an_external_skill_must_exist(tree: Tree) -> None:
    external = tree.external("shared-lookup")
    put(external / "shared-lookup" / "references" / "there.md", "x\n")
    tree.config(config(external=[external]))
    tree.skill(
        "kernel",
        body=(
            'skill_view(name="shared-lookup", file_path="references/there.md") '
            'skill_view(name="shared-lookup", file_path="references/gone.md") '
            'skill_view(name="shared-lookup", file_path="../other/SKILL.md")\n'
        ),
    )
    errors, _ = tree.check()
    assert mentions(errors, 'file_path="references/gone.md"', "names a file the skill does not have")
    assert mentions(errors, 'file_path="../other/SKILL.md"', "names a file the skill does not have")
    assert len(errors) == 2, errors


def test_an_absent_external_dir_leaves_a_file_path_unknown(tree: Tree) -> None:
    tree.config(config(external=[tree.tmp / "absent"]))
    tree.skill("kernel", body='skill_view(name="in-the-absent-dir", file_path="references/x.md")\n')
    assert tree.check() == ([], 1)


def test_a_file_path_may_be_found_in_either_of_two_external_skills(tree: Tree) -> None:
    first = tree.external("lookup", directory="ext-a")
    second = tree.external("lookup", directory="ext-b")
    put(second / "lookup" / "references" / "there.md", "x\n")
    tree.config(config(external=[first, second]))
    tree.skill("kernel", body='skill_view(name="lookup", file_path="references/there.md")\n')
    errors, _ = tree.check()
    only(errors, "is not unique in skills.external_dirs")


def test_a_file_path_names_a_file_of_the_local_skill(tree: Tree) -> None:
    tree.config(config())
    tree.skill(
        "kernel",
        body=(
            'skill_view(name="worker", file_path="references/there.md") '
            'skill_view(name="worker", file_path="references/gone.md") '
            'skill_view(name="worker", file_path="../kernel/SKILL.md") '
            'skill_view(name="worker", file_path="references/")\n'
        ),
    )
    tree.skill("worker")
    tree.reference("worker/references/there.md", "x\n")
    errors, _ = tree.check()
    assert mentions(errors, 'file_path="references/gone.md"', "names a file the skill does not have")
    assert mentions(errors, 'file_path="../kernel/SKILL.md"', "names a file the skill does not have")
    assert mentions(errors, 'file_path="references/"', "names a file the skill does not have")
    assert len(errors) == 3, errors


# ── plugin skills ────────────────────────────────────────────────────────────


def test_a_plugin_skill_needs_its_plugin_enabled(tree: Tree) -> None:
    tree.plugin("group/example-plugin")
    tree.config(config([]))
    tree.skill("kernel", body='skill_view(name="example-plugin:read")\n')
    errors, _ = tree.check()
    only(errors, f"agent {AGENT}", 'skill_view(name="example-plugin:read")', "does not enable", "example-plugin")


def test_a_plugin_skill_the_plugin_does_not_ship_is_refused(tree: Tree) -> None:
    tree.plugin("group/example-plugin")
    tree.config(config(["example-plugin"]))
    tree.skill("kernel", body='skill_view(name="example-plugin:write") skill_view(name="stranger:read")\n')
    errors, _ = tree.check()
    assert mentions(errors, "example-plugin:write", "names no skill that a plugin ships")
    assert mentions(errors, "stranger:read", "names no skill that a plugin ships")
    assert len(errors) == 2, errors


def test_a_plugin_skill_reaches_only_its_audience(tree: Tree) -> None:
    tree.plugin("group/example-plugin")
    tree.config(config(["example-plugin"]), agent=OTHER)
    tree.skill("kernel", agent=OTHER, body='skill_view(name="example-plugin:read") skill_view(name="example-plugin:manage")\n')
    errors, _ = tree.check()
    only(errors, f"agent {OTHER}", "example-plugin:manage", "does not give to the agent")


def test_the_owner_setting_moves_the_owner_skills(tree: Tree) -> None:
    tree.plugin("group/example-plugin")
    body = 'skill_view(name="example-plugin:manage")\n'
    tree.config(config(["example-plugin"], entries={"group/example-plugin": {"settings": {"owner": OTHER}}}))
    tree.skill("kernel", body=body)
    errors, _ = tree.check()
    only(errors, f"agent {AGENT}", "example-plugin:manage", "does not give to the agent")


def test_the_default_owner_gets_the_owner_skills(tree: Tree) -> None:
    tree.plugin("group/example-plugin")
    tree.config(config(["example-plugin"]))
    tree.skill("kernel", body='skill_view(name="example-plugin:manage", file_path="SKILL.md")\n')
    assert tree.check() == ([], 1)


def test_a_file_path_of_a_plugin_skill_must_exist(tree: Tree) -> None:
    tree.plugin("group/example-plugin")
    tree.config(config(["example-plugin"]))
    tree.skill("kernel", body='skill_view(name="example-plugin:read", file_path="references/none.md")\n')
    errors, _ = tree.check()
    only(errors, "example-plugin:read", "names a file the skill does not have")


def test_a_plugin_that_does_not_load_cannot_be_checked(tree: Tree) -> None:
    tree.plugin("group/broken-plugin", source='raise RuntimeError("no")\n')
    tree.config(config(["broken-plugin"]))
    tree.skill("kernel", body='skill_view(name="broken-plugin:read")\n')
    errors, _ = tree.check()
    only(errors, "broken-plugin:read", "cannot be checked", "does not load")


def test_a_plugin_without_register_skills_cannot_be_checked(tree: Tree) -> None:
    tree.plugin("group/quiet-plugin", source="SKILLS = {}\n")
    tree.config(config(["quiet-plugin"]))
    tree.skill("kernel", body='skill_view(name="quiet-plugin:read")\n')
    errors, _ = tree.check()
    only(errors, "quiet-plugin:read", "has no register_skills")


def test_a_third_party_plugin_skill_is_named_by_its_pin(tree: Tree) -> None:
    tree.pins({"third-party": {"skills": ["service"]}})
    tree.config(config(["third-party"]))
    tree.skill("kernel", body='skill_view(name="third-party:service") skill_view(name="third-party:other")\n')
    errors, _ = tree.check()
    only(errors, "third-party:other", "names no skill that a plugin ships")
    tree.config(config([]))
    errors, _ = tree.check()
    assert mentions(errors, "third-party:service", "does not enable")


def test_the_probe_lends_the_plugin_the_runtime_function_where_there_is_none(tree: Tree, tmp_path: Path) -> None:
    """Without ``agent.skill_utils`` (blocked in the probe's own process), ``register_skills`` still runs."""
    directory = tree.plugin("group/example-plugin")
    code = (
        "import runpy, sys\n"
        "sys.modules['agent'] = None\n"
        "sys.modules['agent.skill_utils'] = None\n"
        "sys.argv = ['plugin_audience.py', *sys.argv[1:]]\n"
        "runpy.run_path(%r, run_name='__main__')\n" % str(SCRIPTS / "plugin_audience.py")
    )
    done = subprocess.run(
        [sys.executable, "-B", "-c", code, str(directory), "group/example-plugin", OTHER, "{}"],
        capture_output=True, text=True, cwd=tmp_path, check=False,
    )
    assert json.loads(done.stdout.strip().splitlines()[-1]) == {"skills": ["read"]}, done.stderr


def test_a_plugin_runs_in_a_process_of_its_own(tree: Tree) -> None:
    """Its imports, its modules and its bytecode stay out of the validator's process and the tree."""
    source = (
        "import sys, types\nfrom pathlib import Path\n"
        "sys.modules['leaky_child'] = types.ModuleType('leaky_child')\n"
        "Path(__file__).with_name('marker.txt').write_text('imported')\n"
        + PLUGIN_SOURCE
    )
    directory = tree.plugin("group/example-plugin", source=source)
    tree.config(config(["example-plugin"]))
    tree.skill("kernel", body='skill_view(name="example-plugin:read")\n')
    before = set(sys.modules)
    assert tree.check() == ([], 1)
    assert (directory / "marker.txt").read_text() == "imported", "the plugin did run"
    assert "leaky_child" not in sys.modules
    assert not [name for name in set(sys.modules) - before if name.startswith("hermes_plugin") or "plugin_audience" in name]
    assert not list(directory.rglob("__pycache__"))


def test_a_plugin_may_import_its_own_modules_relatively(tree: Tree) -> None:
    """It is imported as the runtime imports a directory plugin: a package, so ``from .x import`` resolves."""
    directory = tree.plugin("group/example-plugin", source="from .helpers import MARK\nfrom . import more\n" + PLUGIN_SOURCE)
    put(directory / "helpers.py", "MARK = 1\n")
    put(directory / "more.py", "from .helpers import MARK as OTHER_MARK\n")
    tree.config(config(["example-plugin"]))
    tree.skill("kernel", body='skill_view(name="example-plugin:read")\n')
    assert tree.check() == ([], 1)


def test_a_plugin_sees_a_minimal_environment_with_temporary_homes(tree: Tree, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("TEAM_SKILLS_PROBE_SECRET", "secret")
    source = (
        "import json, os\nfrom pathlib import Path\n"
        "seen = {key: os.environ.get(key) for key in ('HOME', 'HERMES_HOME', 'TEAM_SKILLS_PROBE_SECRET', 'PATH')}\n"
        "seen['cwd'] = os.getcwd()\n"
        "Path(seen['HOME'], 'written-by-plugin').write_text('x')\n"
        "Path(__file__).with_name('seen.json').write_text(json.dumps(seen))\n"
        + PLUGIN_SOURCE
    )
    directory = tree.plugin("group/example-plugin", source=source)
    tree.config(config(["example-plugin"]))
    tree.skill("kernel", body='skill_view(name="example-plugin:read")\n')
    assert tree.check() == ([], 1)
    seen = json.loads((directory / "seen.json").read_text())
    assert seen["TEAM_SKILLS_PROBE_SECRET"] is None and seen["PATH"]
    for key in ("HOME", "HERMES_HOME", "cwd"):
        assert seen[key] != os.environ.get(key) and not Path(seen[key]).exists(), key
        assert not Path(seen[key]).is_relative_to(tree.tmp), key


def test_a_plugin_that_hangs_times_out_into_the_error(tree: Tree, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(skills_pass, "PROBE_TIMEOUT", 1)
    tree.plugin("group/slow-plugin", source="import time\ntime.sleep(60)\n")
    tree.config(config(["slow-plugin"]))
    tree.skill("kernel", body='skill_view(name="slow-plugin:read")\n')
    errors, _ = tree.check()
    only(errors, "slow-plugin:read", "cannot be checked", "slow-plugin", "did not answer within 1 s")


def test_a_plugin_that_crashes_the_probe_is_reported(tree: Tree) -> None:
    tree.plugin("group/dying-plugin", source="import os\nos._exit(3)\n")
    tree.config(config(["dying-plugin"]))
    tree.skill("kernel", body='skill_view(name="dying-plugin:read")\n')
    errors, _ = tree.check()
    only(errors, "dying-plugin:read", "cannot be checked", "gave no answer", "exit 3")


def test_the_audience_is_asked_once_for_each_plugin_agent_and_settings(tree: Tree) -> None:
    source = (
        "from pathlib import Path\n"
        "marker = Path(__file__).with_name('runs.txt')\n"
        "marker.write_text(marker.read_text() + 'x' if marker.exists() else 'x')\n"
        + PLUGIN_SOURCE
    )
    directory = tree.plugin("group/example-plugin", source=source)
    tree.config(config(["example-plugin"]))
    tree.skill("one", body='skill_view(name="example-plugin:read") skill_view(name="example-plugin:manage")\n')
    tree.skill("two", body='skill_view(name="example-plugin:read")\n')
    tree.config(config(["example-plugin"]), overlay=True)
    assert tree.check() == ([], 2)
    assert (directory / "runs.txt").read_text() == "x"


# ── plugins and packages of the overlay ──────────────────────────────────────


def test_an_overlay_plugin_skill_resolves_for_an_overlay_agent(tree: Tree) -> None:
    tree.plugin("group/private-plugin", overlay=True)
    tree.config(config(["private-plugin"]), overlay=True)
    tree.skill("kernel", overlay=True, body='skill_view(name="private-plugin:read")\n')
    assert tree.check() == ([], 1)


def test_an_overlay_plugin_skill_needs_its_plugin_enabled_and_its_audience(tree: Tree) -> None:
    tree.plugin("group/private-plugin", overlay=True)
    tree.config(config([]), overlay=True)
    tree.config(config(["private-plugin"]), overlay=True, agent=OTHER)
    tree.skill("kernel", overlay=True, body='skill_view(name="private-plugin:read")\n')
    tree.skill("kernel", overlay=True, agent=OTHER, body='skill_view(name="private-plugin:manage")\n')
    errors, _ = tree.check()
    assert mentions(errors, f"agent {AGENT}", "private-plugin:read", "does not enable")
    assert mentions(errors, f"agent {OTHER}", "private-plugin:manage", "does not give to the agent")
    assert len(errors) == 2, errors


def test_the_overlay_plugin_replaces_the_public_one_at_the_same_place(tree: Tree) -> None:
    tree.plugin("group/shared-plugin", source=PLUGIN_SOURCE.replace('"example", "other"', '"nobody"'))
    tree.plugin("group/shared-plugin", overlay=True)
    tree.config(config(["shared-plugin"]))
    tree.skill("kernel", body='skill_view(name="shared-plugin:read")\n')
    assert tree.check() == ([], 1), "the overlay's plugin, whose audience holds the agent, is the one staged"


def test_an_overlay_plugin_without_skills_still_replaces_the_public_one(tree: Tree) -> None:
    tree.plugin("group/shared-plugin")
    tree.plugin("group/shared-plugin", skills=(), overlay=True)
    tree.config(config(["shared-plugin"]))
    tree.skill("kernel", body='skill_view(name="shared-plugin:read")\n')
    errors, _ = tree.check()
    only(errors, "shared-plugin:read", "names no skill that a plugin ships")


def test_overlay_data_at_a_plugin_place_hides_nothing(tree: Tree) -> None:
    """A directory without ``plugin.yaml`` is no plugin: the staging root does not link it over the public one."""
    tree.plugin("workspace/workspace-registry")
    put(tree.overlay / "plugins" / "workspace" / "workspace-registry" / "peer_checks.py", "CHECKS = []\n")
    put(tree.overlay / "plugins" / "workspace" / "_shared" / "helper.py", "X = 1\n")
    tree.config(config(["workspace-registry"]))
    tree.skill("kernel", body='skill_view(name="workspace-registry:read")\n')
    assert tree.check() == ([], 1)


def test_a_top_level_code_directory_is_no_plugin_even_with_a_manifest(tree: Tree) -> None:
    tree.plugin("_shared-code")
    tree.config(config(["_shared-code"]))
    tree.skill("kernel", body='skill_view(name="_shared-code:read")\n')
    errors, _ = tree.check()
    only(errors, "names no skill that a plugin ships")


def test_a_public_plugin_stays_where_the_overlay_has_another_slot(tree: Tree) -> None:
    tree.plugin("group/shared-plugin")
    tree.plugin("other-group/different-plugin", skills=(), overlay=True)
    tree.config(config(["shared-plugin"]))
    tree.skill("kernel", body='skill_view(name="shared-plugin:read")\n')
    assert tree.check() == ([], 1)


def test_a_plugin_name_at_two_places_is_reported(tree: Tree) -> None:
    tree.plugin("one/twin-plugin")
    tree.plugin("two/twin-plugin", overlay=True)
    errors, _ = tree.check()
    only(errors, "plugin twin-plugin is at one/twin-plugin and at two/twin-plugin")


def test_an_overlay_pinned_package_skill_resolves_when_enabled(tree: Tree) -> None:
    tree.pins({"public-package": {"skills": ["service"]}})
    tree.pins({"private-package": {"skills": ["service"]}}, overlay=True)
    tree.config(config(["private-package"]), overlay=True, agent="extra")
    tree.skill("kernel", overlay=True, agent="extra", body='skill_view(name="private-package:service")\n')
    assert tree.check() == ([], 1)
    tree.config(config(["public-package"]), overlay=True, agent="extra")
    errors, _ = tree.check()
    only(errors, "private-package:service", "does not enable")


def test_an_overlay_package_skill_the_pin_does_not_list_is_refused(tree: Tree) -> None:
    tree.pins({"private-package": {"skills": ["service"]}}, overlay=True)
    tree.config(config(["private-package"]), overlay=True, agent="extra")
    tree.skill("kernel", overlay=True, agent="extra", body='skill_view(name="private-package:other")\n')
    errors, _ = tree.check()
    only(errors, "private-package:other", "names no skill that a plugin ships")


def test_a_package_in_both_manifests_is_reported_and_the_tracked_pin_stands(tree: Tree) -> None:
    tree.pins({"twin-package": {"skills": ["service"]}})
    tree.pins({"twin-package": {"skills": ["other"]}}, overlay=True)
    errors, _ = tree.check()
    only(errors, "twin-package", "in both the tracked and the overlay's manifest")


def test_an_unreadable_overlay_manifest_is_reported(tree: Tree) -> None:
    put(tree.overlay / "external-plugins.json", "{not json")
    errors, _ = tree.check()
    only(errors, "overlay's external plugins manifest cannot be read")


# ── auto_load ────────────────────────────────────────────────────────────────


def test_a_skill_the_configuration_loads_must_exist(tree: Tree) -> None:
    tree.config(config(auto_load=["kernel", "ghost"]))
    tree.skill("kernel")
    errors, _ = tree.check()
    only(errors, f"agent {AGENT}", "skills.auto_load", "'ghost'", "names no skill of the agent", "config.example.yaml")


def test_auto_load_is_checked_for_an_agent_without_skills(tree: Tree) -> None:
    tree.config(config(auto_load=["ghost"]))
    errors, count = tree.check()
    only(errors, "skills.auto_load", "'ghost'")
    assert count == 0


def test_auto_load_is_a_list_of_names(tree: Tree) -> None:
    tree.config(config(auto_load="kernel"))
    only(tree.check()[0], "skills.auto_load must be a list")
    tree.config(config(auto_load=[1]))
    only(tree.check()[0], "skills.auto_load must be a list")
    tree.config({"skills": None})
    assert tree.check()[0] == []


def test_auto_load_may_name_an_external_or_a_plugin_skill(tree: Tree) -> None:
    tree.plugin("group/example-plugin")
    tree.config(config(["example-plugin"], external=[tree.external("shared-lookup")], auto_load=["shared-lookup", "example-plugin:read"]))
    assert tree.check() == ([], 0)


def test_the_overlay_configuration_loads_the_overlay_skills(tree: Tree) -> None:
    tree.config(config())
    tree.config(config(auto_load=["private-one"]), overlay=True)
    tree.skill("kernel")
    tree.skill("private-one", overlay=True)
    assert tree.check() == ([], 2)


# ── relative external_dirs entries ───────────────────────────────────────────

SIBLING_PIPELINE = f"../{OTHER}/skills/pipeline"


def sibling_pipeline(tree: Tree) -> None:
    """``OTHER`` serves one leaf, ``generate-speech``, as the media agents' pipelines do."""
    tree.config(config(), agent=OTHER)
    tree.skill("pipeline/speech/generate", name="generate-speech", agent=OTHER)


def test_a_relative_mount_resolves_to_the_sibling_agents_directory(tree: Tree) -> None:
    sibling_pipeline(tree)
    tree.config(config(external=[SIBLING_PIPELINE], auto_load=["generate-speech"]))
    tree.skill("kernel", body='skill_view(name="generate-speech") skill_view(name="speech/generate")\n')
    assert tree.check() == ([], 2)


def test_a_relative_mount_does_not_depend_on_the_working_directory(tree: Tree, monkeypatch: pytest.MonkeyPatch) -> None:
    sibling_pipeline(tree)
    tree.config(config(external=[SIBLING_PIPELINE]))
    tree.skill("kernel", body='skill_view(name="generate-speech")\n')
    monkeypatch.chdir(tree.tmp)
    assert tree.check() == ([], 2)


def test_a_relative_mount_counts_for_name_uniqueness(tree: Tree) -> None:
    sibling_pipeline(tree)
    tree.config(config(external=[SIBLING_PIPELINE]))
    own = tree.skill("own/generate-speech")
    errors, _ = tree.check()
    only(errors, f"agent {AGENT}", "skill name generate-speech is not unique", str(own), "skills.external_dirs")


def test_a_skill_of_the_sibling_is_unknown_without_the_mount(tree: Tree) -> None:
    sibling_pipeline(tree)
    tree.config(config())
    tree.skill("kernel", body='skill_view(name="generate-speech")\n')
    errors, _ = tree.check()
    only(errors, f"agent {AGENT}", 'skill_view(name="generate-speech")', "names no skill of the agent")


def test_a_relative_mount_of_the_overlay_configuration_resolves_in_the_public_team_directory(tree: Tree) -> None:
    sibling_pipeline(tree)
    tree.config(config())
    overlay_config = tree.config(config(external=[SIBLING_PIPELINE]), overlay=True)
    tree.skill("kernel", body='skill_view(name="generate-speech")\n')
    errors, _ = tree.check()
    only(errors, 'skill_view(name="generate-speech")', "config.example.yaml")
    assert str(overlay_config) not in errors[0]


def test_a_relative_mount_that_leaves_the_team_tree_is_reported(tree: Tree) -> None:
    config_path = tree.config(config(external=["../../outside", "../.."]))
    tree.skill("kernel")
    errors, _ = tree.check()
    assert mentions(errors, f"agent {AGENT}", "../../outside", "leaves the team tree", str(config_path))
    assert mentions(errors, f"agent {AGENT}", "../..", "leaves the team tree", str(config_path))
    assert len(errors) == 2, errors


def test_a_relative_mount_inside_the_team_tree_is_no_escape(tree: Tree) -> None:
    tree.config(config(external=["skills", "../elsewhere"]))
    assert tree.check() == ([], 0)


def test_an_absolute_or_home_mount_is_as_written(tree: Tree, monkeypatch: pytest.MonkeyPatch) -> None:
    home = tree.tmp / "home"
    put(home / ".store" / "lookup" / "SKILL.md", document("lookup"))
    monkeypatch.setenv("HOME", str(home))
    tree.config(config(external=["~/.store", tree.external("shared-lookup")]))
    tree.skill("kernel", body='skill_view(name="lookup") skill_view(name="shared-lookup")\n')
    assert tree.check() == ([], 1)


def test_the_readers_of_the_live_tree_resolve_against_the_working_directory(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    skill_files = sys.modules["hermes_skill_files"]
    monkeypatch.chdir(tmp_path)
    data = {"skills": {"external_dirs": [" ~/a ", "/abs/b", "rel/c", "", 3]}}
    expected = [Path("~/a").expanduser().resolve(), Path("/abs/b").resolve(), (tmp_path / "rel" / "c").resolve()]
    assert skill_files.external_dirs(data) == expected
    base = tmp_path / "home"
    assert skill_files.external_dirs(data, base) == [expected[0], expected[1], (base / "rel" / "c").resolve()]
    assert skill_files.external_dirs({"skills": None}, base) == []


# ── linked skills of an external mount ───────────────────────────────────────


def curated_store(tree: Tree, *skills: str) -> tuple[Path, Path]:
    """A mount holding links to skill directories kept elsewhere (as ``~/.agents/skills`` does)."""
    store, kept = tree.tmp / "store", tree.tmp / "kept"
    store.mkdir()
    for skill in skills:
        put(kept / skill / "SKILL.md", document(skill, body=f"Kept: {skill}.\n"))
        os.symlink(kept / skill, store / skill)
    return store, kept


def test_a_linked_skill_directory_of_an_external_mount_is_found(tree: Tree) -> None:
    store, kept = curated_store(tree, "curated")
    put(kept / "curated" / "references" / "core.md", "x\n")
    tree.config(config(external=[store], auto_load=["curated"]))
    tree.skill("kernel", body='skill_view(name="curated", file_path="references/core.md") skill_view(name="curated")\n')
    assert tree.check() == ([], 1)


def test_a_linked_external_skill_counts_for_name_uniqueness(tree: Tree) -> None:
    store, _ = curated_store(tree, "curated")
    tree.config(config(external=[store]))
    own = tree.skill("own/curated")
    errors, _ = tree.check()
    only(errors, "skill name curated is not unique", str(own), "skills.external_dirs")


def test_a_linked_directory_of_a_group_is_followed_below_the_mount(tree: Tree) -> None:
    store, _ = curated_store(tree, "curated")
    outer = tree.tmp / "outer"
    outer.mkdir()
    os.symlink(store, outer / "group")
    tree.config(config(external=[outer]))
    tree.skill("kernel", body='skill_view(name="curated") skill_view(name="group/curated")\n')
    assert tree.check() == ([], 1)


def test_a_link_loop_in_an_external_mount_is_pruned(tree: Tree) -> None:
    store, kept = curated_store(tree, "curated")
    os.symlink(store, store / "self")
    os.symlink(store.parent, store / "up")
    os.symlink(kept, store / "mirror")
    os.symlink(store, kept / "curated" / "back")
    first, second = tree.tmp / "cycle-a", tree.tmp / "cycle-b"
    first.mkdir()
    second.mkdir()
    put(first / "inner" / "SKILL.md", document("inner"))
    os.symlink(second, first / "to-b")
    os.symlink(first, second / "to-a")
    tree.config(config(external=[store, first]))
    tree.skill("kernel", body='skill_view(name="curated") skill_view(name="inner")\n')
    errors, _ = tree.check()
    assert errors == [], errors


def test_a_skill_reached_by_sibling_links_is_kept(tree: Tree) -> None:
    store, kept = curated_store(tree, "curated")
    os.symlink(kept / "curated", store / "twin")
    tree.config(config(external=[store]))
    tree.skill("kernel", body='skill_view(name="curated") skill_view(name="twin")\n')
    assert tree.check() == ([], 1)


def test_a_link_to_an_excluded_directory_is_not_followed(tree: Tree) -> None:
    store, kept = curated_store(tree, "curated")
    put(kept / "hidden-away" / "SKILL.md", document("hidden-away"))
    for excluded in ("node_modules", "venv", "site-packages"):
        os.symlink(kept, store / excluded)
    tree.config(config(external=[store]))
    tree.skill("kernel", body='skill_view(name="hidden-away")\n')
    errors, _ = tree.check()
    assert mentions(errors, 'skill_view(name="hidden-away")', "names no skill of the agent"), errors


def test_the_support_directories_of_an_external_skill_hold_no_skills(tree: Tree) -> None:
    external = tree.external("curated")
    put(external / "curated" / "references" / "nested" / "SKILL.md", document("nested"))
    put(external / "curated" / "scripts" / "SKILL.md", document("scripted"))
    put(external / "plain" / "references" / "SKILL.md", document("plain-ref"))
    tree.config(config(external=[external]))
    tree.skill("kernel", body='skill_view(name="nested") skill_view(name="scripted") skill_view(name="plain-ref")\n')
    errors, _ = tree.check()
    assert mentions(errors, 'skill_view(name="nested")') and mentions(errors, 'skill_view(name="scripted")'), errors
    assert not mentions(errors, 'skill_view(name="plain-ref")'), errors
    assert len(errors) == 2, errors


def test_the_own_skills_of_an_agent_still_hold_no_link(tree: Tree) -> None:
    store, _ = curated_store(tree, "curated")
    tree.config(config())
    tree.skill("kernel")
    os.symlink(store / "curated", tree.skills_dir(tree.public) / "curated")
    errors, _ = tree.check()
    only(errors, f"agent {AGENT}", "must not contain links", "curated")


# ── markdown links ───────────────────────────────────────────────────────────


def test_a_relative_link_names_a_file_inside_the_agents_skills(tree: Tree) -> None:
    tree.config(config())
    tree.skill("kernel", body="[ok](references/guide.md) [gone](references/gone.md) [dir](references/) [up](../../../../escape.md)\n")
    tree.reference("kernel/references/guide.md", "[back](../SKILL.md#top) [web](https://example.com) [mail](mailto:a@example.com) [self](#x)\n")
    put(tree.public / "escape.md", "x")
    errors, _ = tree.check()
    assert mentions(errors, f"agent {AGENT}", "link is broken", "references/gone.md")
    assert mentions(errors, f"agent {AGENT}", "link is broken: references/ in")
    assert mentions(errors, f"agent {AGENT}", "link leaves the agent's skills", "../../../../escape.md")
    assert len(errors) == 3, errors


def test_a_link_between_the_public_and_the_overlay_skills_is_inside(tree: Tree) -> None:
    tree.config(config())
    overlay_doc = tree.reference("private-one/references/notes.md", "x\n", overlay=True)
    tree.skill("private-one", overlay=True)
    relative = os.path.relpath(overlay_doc, tree.skills_dir(tree.public) / "kernel")
    tree.skill("kernel", body=f"[notes]({relative})\n")
    assert tree.check() == ([], 2)


def test_a_templated_link_is_an_example(tree: Tree) -> None:
    tree.config(config())
    tree.skill("kernel", body="[x](references/<name>.md) [y](${HERMES_SKILL_DIR}/a.md) [z](references/*.md)\n")
    assert tree.check() == ([], 1)


def test_every_markdown_file_of_the_skills_has_its_links_checked(tree: Tree) -> None:
    tree.config(config())
    tree.skill("kernel")
    stray = tree.reference("kernel/notes.md", "[gone](gone.md)\n")
    errors, _ = tree.check()
    only(errors, "link is broken", str(stray))


# ── configuration and agents ─────────────────────────────────────────────────


def test_skills_need_a_configuration_to_be_checked_against(tree: Tree) -> None:
    tree.skill("kernel")
    errors, count = tree.check()
    only(errors, f"agent {AGENT} has skills but no configuration")
    assert count == 1


def test_an_overlay_only_agent_is_checked(tree: Tree) -> None:
    tree.config(config(), overlay=True, agent="extra")
    tree.skill("lonely", overlay=True, agent="extra", body='skill_view(name="ghost")\n')
    errors, count = tree.check()
    only(errors, "agent extra", 'skill_view(name="ghost")')
    assert count == 1


def test_an_unreadable_configuration_is_left_to_the_ownership_pass(tree: Tree) -> None:
    put(tree.public / "agents" / AGENT / "config.example.yaml", "- not\n- a mapping\n")
    tree.skill("kernel", body='skill_view(name="ghost")\n')
    errors, count = tree.check()
    assert errors == [] and count == 1


def test_an_unreadable_document_is_reported_once(tree: Tree) -> None:
    tree.config(config())
    tree.skill("kernel")
    stray = tree.skills_dir(tree.public) / "kernel" / "references" / "binary.md"
    stray.parent.mkdir(parents=True)
    stray.write_bytes(b"\xff\xfe\x00bad")
    errors, _ = tree.check()
    only(errors, "document cannot be read", str(stray))


# ── the validator ────────────────────────────────────────────────────────────


def test_the_validator_reports_the_skill_count_of_the_team_pass() -> None:
    spec = importlib.util.spec_from_file_location("validate_profile_skills_team_skills", SCRIPTS / "validate-profile-skills.py")
    assert spec and spec.loader
    validator = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(validator)
    errors: list[str] = []
    agents, capabilities, count = validator.validate_team(errors)
    assert errors == [] and capabilities > 0 and agents >= 0 and count >= 0
