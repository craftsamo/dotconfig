"""The requester-acceptance rubric has one public definition; Writer links to it
but never runs it as self-QA, and it names no private caller-pipeline path."""

from pathlib import Path


HERMES = Path(__file__).resolve().parents[2]
PIPELINE = HERMES / "profiles/writer/skills/pipeline"
ACCEPTANCE = PIPELINE / "references/acceptance"


def text(name):
    return " ".join((ACCEPTANCE / name).read_text().split())


def raw(name):
    return (ACCEPTANCE / name).read_text()


def test_acceptance_docs_exist_as_a_flat_set():
    assert {p.name for p in ACCEPTANCE.glob("*.md")} == {"index.md", "prose.md", "script.md"}


def test_skill_links_to_acceptance_but_does_not_self_qa():
    kernel = (PIPELINE / "SKILL.md").read_text()
    assert "[references/acceptance/index.md](references/acceptance/index.md)" in kernel
    assert "never runs it as self-QA" in kernel
    assert "This is self-review, never independent acceptance or approval to publish or send." in " ".join(kernel.split())
    # The kernel links to it; it does not duplicate the rubric table.
    assert "| Naturalness |" not in kernel
    assert "at most two corrective returns" not in kernel


def test_acceptance_is_self_contained_no_private_pipeline_paths():
    index_raw = raw("index.md")
    for private_marker in (
        "../../plan/", "../../execute/", "assistant-pipeline",
        "marketing-state.md", "Plan/requester",
    ):
        assert private_marker not in index_raw
    # Only internal, same-directory or same-skill links remain.
    for name in ("prose.md", "script.md"):
        assert raw(name).count("../..") == 0


def test_common_floor_is_inlined_not_cross_referenced():
    index = text("index.md")
    assert "## Common floor" in raw("index.md")
    assert "Inspect the actual artifact" in index
    assert "Cannot verify" in index or "Cannot verify \u2260 pass" in index
    assert "Never repair" in index


def test_all_six_families_and_three_operations_present():
    index = text("index.md")
    for family in ("post", "article", "document", "message", "copy", "script"):
        assert f"Served {family} gate" in index
    prose = text("prose.md")
    for family in ("Post", "Article", "Document", "Message", "Copy"):
        assert f"### {family} scoring anchors" in prose
        assert f"write-{family.lower()}" in prose or f"write-{family.lower()}" in index
    script = text("script.md")
    assert "write-script" in script or "write-script" in index
    for verb in ("write", "edit", "analyze"):
        assert f"`{verb}-" in index or f"`{verb}-" in prose


def test_document_acceptance_covers_pull_request_text():
    assert (
        "observed versus expected behavior for issues, and supplied check results and closing "
        "references for pull request text."
    ) in text("prose.md")
    lines = raw("prose.md").splitlines()
    issue = next(i for i, line in enumerate(lines) if line.startswith("| Issue |"))
    row = lines[issue + 1]
    assert row.startswith("| Pull request |") and "  " not in row
    assert "A check nobody ran is reported as passed" in row
    assert "a closing keyword claims an issue the change does not complete" in row


def test_evidence_anchored_rubric_and_ceiling_are_intact():
    index = text("index.md")
    for axis in ("Naturalness", "Density and concision", "Function and navigation",
                 "Logical clarity", "Integrity", "Demonstration"):
        assert f"| {axis} |" in index
    for anchor in ("95-100", "90-94", "80-89", "below 80", "unverified"):
        assert f"| {anchor} |" in index
    assert "every applicable axis is at least 90" in index
    assert "the mean of the scored axes is at least 92" in index
    assert "Never average away an axis below 90" in index
    assert "Never demand a rewrite only to raise a passing score" in index
    assert "Purpose and fidelity are hard gates" in index
    assert "fails the unit regardless of scores" in index
    assert "excluded from the mean" in index
    assert "unverified with no numeric score" in index
    assert "at most two corrective returns per released unit" in index
    assert "does not reset the budget" in index
    assert "Escalation is not acceptance" in index


def test_assessor_is_the_requester_not_a_named_profile():
    index = text("index.md")
    assert "The requester scores its own reading" in index
    assert "Assistant scores" not in index
    assert "Assistant" not in raw("index.md")
    assert "The requester performs a read-only inspection" in text("prose.md")
    assert "The orchestrating assistant" not in raw("prose.md")


def test_who_reads_this_names_every_caller_and_stays_self_contained():
    index = text("index.md")
    assert "## Who reads this" in raw("index.md")
    for caller in ("assistant", "creator"):
        assert caller in index
    assert "It needs no other file from this or any other profile" in index
    assert "Writer does not run this contract as self-QA" in index
