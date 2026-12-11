"""Retired routing must not re-enter through leaves, consultation or injected policy."""

from pathlib import Path
import re

import hermes_yaml as yaml


HERMES = Path(__file__).resolve().parents[2]
WRITER_SKILLS = HERMES / "profiles/writer/skills"
PIPELINE = WRITER_SKILLS / "pipeline"
RETIRED = ["legacy.md", "assess.md", "prose.md", "script.md", "review.md"]
# The operation leaves Writer served before its workflows held every operation, by family.
RETIRED_FAMILIES = ["post", "article", "document", "message", "copy", "script"]
RETIRED_ENTRY_NAMES = {
    f"{verb}-{family}" for verb in ("write", "edit", "analyze") for family in RETIRED_FAMILIES
} | {"consult-writer"}
# Shelves of a skills root that are not destinations: the kernel and the technics.
SHELVES = {"pipeline", "technic", "learned"}
DESTINATIONS = {"x", "note", "zenn", "substack", "mail", "chat", "github", "script"}


def content(path):
    return " ".join(path.read_text().split())


def entry_names():
    """The `name` of every skill under Writer's skills root."""
    return {
        yaml.safe_load(path.read_text().split("---", 2)[1])["name"]: path
        for path in WRITER_SKILLS.rglob("SKILL.md")
    }


def test_pipeline_holds_only_the_kernel_and_the_shared_acceptance_rubric():
    assert sorted(path.name for path in PIPELINE.iterdir()) == ["SKILL.md", "references"]
    assert sorted(path.name for path in (PIPELINE / "references").iterdir()) == ["acceptance"]
    assert sorted(path.name for path in (PIPELINE / "references/acceptance").glob("*.md")) == [
        "index.md", "prose.md", "script.md"
    ]
    assert [path for path in PIPELINE.rglob("SKILL.md")] == [PIPELINE / "SKILL.md"]
    kernel = (PIPELINE / "SKILL.md").read_text()
    for name in RETIRED:
        assert f"references/{name}" not in kernel


def test_retired_leaves_and_consultation_are_gone():
    for family in RETIRED_FAMILIES:
        assert not (PIPELINE / family).exists(), family
    assert not (PIPELINE / "consult-writer").exists()
    names = entry_names()
    assert not RETIRED_ENTRY_NAMES & names.keys(), RETIRED_ENTRY_NAMES & names.keys()
    assert not any(name.startswith(("write-", "edit-", "analyze-")) for name in names), names.keys()
    destinations = {path.name for path in WRITER_SKILLS.iterdir() if path.is_dir()} - SHELVES
    assert destinations == DESTINATIONS


def test_retired_capabilities_are_not_served_by_any_writer_skill():
    # The X post workflow still names Instagram, to say it is not served.
    for name, path in entry_names().items():
        text = path.read_text()
        assert "consult-writer" not in text, name
        assert "references/blog.md" not in text, name
        for retired in ("instagram", "landing-page", "marketing-copy"):
            assert retired not in text.lower() or name == "x-post", (name, retired)
    for path in WRITER_SKILLS.rglob("*"):
        assert path.stem not in {"blog", "instagram", "landing-page", "announcement", "release-notes"}, path


def test_kernel_names_no_family_leaf_or_consultation():
    kernel = (PIPELINE / "SKILL.md").read_text()
    flat = content(PIPELINE / "SKILL.md")
    assert not re.search(r"\]\((?:%s)/" % "|".join(RETIRED_FAMILIES), kernel)
    assert not re.search(r"\b(?:write|edit|analyze)-(?:%s)\b" % "|".join(RETIRED_FAMILIES), kernel)
    assert not re.search(r"\bleaf\b|\bfamil(?:y|ies)\b|consult", flat, re.IGNORECASE)
    for retired in ("technical-prose briefs", "documentation or business-document", "marketing-copy briefs",
                    "If no installed leaf fits"):
        assert retired not in flat
    assert "If no installed workflow fits, return the unsupported scope to the requester." in flat
    assert "other pre-draft advice returns to the requester as unsupported." in flat


def test_injected_policy_cannot_reactivate_legacy_workflows():
    config = yaml.safe_load((HERMES / "profiles/writer/config.example.yaml").read_text())
    policy = config["agent"]["system_prompt"]
    assert "consult" not in policy and "leaf" not in policy and "leaves" not in policy
    assert "On every inbound turn or completion" in policy
    assert "read_file" in policy and "next_offset" in policy
    assert "a past load, summary" in policy
    assert "not a new draft, outline or grant" in policy
    assert "no generic fallback or additional review pipeline" in policy
    assert "only on an explicit request" in policy
    assert "legacy contract" not in policy
    assert "TypeTable" not in policy
    assert "terminal" not in config["toolsets"]


def test_runtime_writer_files_do_not_reference_retired_paths():
    for path in WRITER_SKILLS.rglob("*.md"):
        text = path.read_text()
        for name in RETIRED:
            assert f"references/{name}" not in text, (path, name)
        assert "japanese-writing/scripts/" not in text, path
        assert "references/inspection/" not in text, path
        assert "retained legacy" not in " ".join(text.split()), path
        assert "references/consultation.md" not in text, path
