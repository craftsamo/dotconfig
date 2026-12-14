"""The CLI adapter's entry discovery rule, run on an installed-shape skills root.

``hermes/skills/pipeline/SKILL.md`` tells the default profile how to find the
Assistant's entries under a live root: list the root's children, look inside
each domain link, and keep the non-hidden children other than ``pipeline``,
``technic`` and ``learned`` that hold a mode's ``SKILL.md`` or a workflow's
``<destination>/<format>/SKILL.md``. This test builds that root (links into a
checkout, beside what Hermes writes there) and holds the rule to the entry and
workflow tables.
"""

from __future__ import annotations

from pathlib import Path

from .assistant_paths import SKILLS, VALIDATOR, entry, owned_dirs, workflow

NOT_DOMAINS = {"pipeline", "technic", "learned"}
MODES = ("plan", "execute")
ENGINEERING_WORKFLOWS = {"explain-code", "survey-report", "diagnose-failure", "review-change", "change-repository",
                         "build-product", "create-repository"}
CREATIVE_WORKFLOWS = {
    f"commission-{subject}" for subject in (
        "card", "icon", "emoji", "mascot", "reimagine", "kit", "diagram", "pixel-art", "illustration",
        "clip", "music-video", "ad", "tour", "explainer-video", "promotion", "master", "story", "pixel-animation",
        "speech", "sfx", "music", "mix",
    )
}
FRONTMATTER = "---\nname: {name}\ndescription: Synthetic.\n---\n# Synthetic\n"


def write_skill(path: Path, name: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(FRONTMATTER.format(name=name), encoding="utf-8")


def frontmatter_name(skill: Path) -> str:
    for line in skill.read_text(encoding="utf-8").splitlines():
        if line.startswith("name:"):
            return line.split(":", 1)[1].strip()
    return ""


def discover(root: Path) -> dict[str, Path]:
    """The adapter's rule: entry or workflow name -> its directory, by listing the root's children."""
    found: dict[str, Path] = {}
    for domain in sorted(root.iterdir()):
        if domain.name.startswith(".") or domain.name in NOT_DOMAINS or not domain.is_dir():
            continue
        for mode in MODES:
            skill = domain / mode / "SKILL.md"
            if skill.is_file() and frontmatter_name(skill) == f"{mode}-{domain.name}":
                found[f"{mode}-{domain.name}"] = skill.parent
        for destination in sorted(domain.iterdir()):
            if destination.name in MODES or destination.name.startswith(".") or not destination.is_dir():
                continue
            for output_format in sorted(destination.iterdir()):
                skill = output_format / "SKILL.md"
                name = f"{destination.name}-{output_format.name}"
                if skill.is_file() and frontmatter_name(skill) == name:
                    found[name] = output_format
    return found


def test_discovery_finds_exactly_the_entries_through_links(tmp_path: Path) -> None:
    checkout = tmp_path / "checkout"
    root = tmp_path / "skills"
    root.mkdir()
    for directory in owned_dirs():
        copy = checkout / directory.relative_to(SKILLS)
        for path in directory.rglob("SKILL.md"):
            target = checkout / path.relative_to(SKILLS)
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(path.read_bytes())
        (root / directory.relative_to(SKILLS)).symlink_to(copy)
    write_skill(root / "learned/notes/SKILL.md", "notes")
    write_skill(root / "learned/review/plan/SKILL.md", "plan-review")
    write_skill(root / "writing/stray/leaf/SKILL.md", "stray-other")
    (root / "autonomous-ai-agents").mkdir()
    (root / "autonomous-ai-agents/DESCRIPTION.md").write_text("# Seeded\n", encoding="utf-8")
    (root / ".hub").mkdir()
    (root / ".usage.json").write_text("{}\n", encoding="utf-8")

    expected = {
        **{name: root / VALIDATOR.assistant_entry_rel(name) for name in VALIDATOR.ASSISTANT_ENTRIES},
        **{name: root / VALIDATOR.assistant_workflow_rel(name) for name in VALIDATOR.ASSISTANT_WORKFLOW_DIRS},
    }
    found = discover(root)
    assert found == expected
    # Engineering has seven workflows and no entry: no `engineering/<mode>` directory is discovered.
    assert {name for name, path in found.items() if path.relative_to(root).parts[0] == "engineering"} == (
        ENGINEERING_WORKFLOWS
    )
    assert not [name for name in VALIDATOR.ASSISTANT_ENTRIES if found[name].relative_to(root).parts[0] == "engineering"]
    # Creative has twenty-two workflows under `creative/commission` and no entry: no `creative/<mode>` is discovered.
    assert {name for name, path in found.items() if path.relative_to(root).parts[0] == "creative"} == (
        CREATIVE_WORKFLOWS
    )
    assert {path.relative_to(root).parts[:2] for name, path in found.items() if name in CREATIVE_WORKFLOWS} == {
        ("creative", "commission")
    }
    assert not [name for name in VALIDATOR.ASSISTANT_ENTRIES if found[name].relative_to(root).parts[0] == "creative"]
    # The creative-commissioning technic is a skill of the technic shelf, never discovered as an entry or workflow.
    assert "creative-commissioning" not in found
    assert {name: path.relative_to(root) for name, path in expected.items()} == {
        **{name: entry(name).relative_to(SKILLS) for name in VALIDATOR.ASSISTANT_ENTRIES},
        **{name: workflow(name).relative_to(SKILLS) for name in VALIDATOR.ASSISTANT_WORKFLOW_DIRS},
    }
