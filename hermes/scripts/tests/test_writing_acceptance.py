"""The requester-acceptance rubric has one definition, held by the Assistant's
writer-commissioning technic; Writer never runs it as self-QA, and it names no
private caller-pipeline path."""

from pathlib import Path


HERMES = Path(__file__).resolve().parents[2]
WRITER_SKILLS = HERMES / "profiles/writer/skills"
PIPELINE = WRITER_SKILLS / "pipeline"
COMMISSIONING = HERMES / "profiles/assistant/skills/technic/writer-commissioning"
ACCEPTANCE = COMMISSIONING / "references/acceptance"
SERVED_FAMILIES = ("post", "article", "document", "message", "script")
RETIRED_DELIVERABLES = ("copy", "instagram", "blog", "notification")


def text(name):
    return " ".join((ACCEPTANCE / name).read_text().split())


def raw(name):
    return (ACCEPTANCE / name).read_text()


def commissioning():
    return " ".join((COMMISSIONING / "SKILL.md").read_text().split())


def test_acceptance_docs_exist_as_a_flat_set():
    assert {p.name for p in ACCEPTANCE.glob("*.md")} == {"index.md", "prose.md", "script.md"}
    assert not [p for p in ACCEPTANCE.rglob("*") if p.is_dir()]


def test_acceptance_lives_under_the_commissioning_technic_not_writer():
    assert not (PIPELINE / "references").exists()
    assert not list(WRITER_SKILLS.rglob("acceptance"))
    assert ACCEPTANCE.relative_to(HERMES).parts[:3] == ("profiles", "assistant", "skills")


def test_technic_loads_every_contract_file_through_its_own_name():
    body = commissioning()
    for stem in ("index", "prose", "script"):
        assert (
            f'skill_view(name="writer-commissioning", file_path="references/acceptance/{stem}.md")' in body
        )
    assert "The acceptance contract is this technic's own" in body
    # The contract is not read through Writer's skill, whose kernel holds none of it.
    assert 'skill_view(name="writer-pipeline", file_path=' not in body


def test_missing_contract_blocks_acceptance_rather_than_passing_it():
    body = commissioning()
    assert "this acceptance is BLOCKED" in body
    assert "Do not fall back to a generic review, invent criteria or accept on Writer's self-report alone" in body
    assert "return the unit unresolved rather than deliver a guessed pass" in body


def test_kernel_does_not_link_to_acceptance_and_does_not_self_qa():
    kernel = (PIPELINE / "SKILL.md").read_text()
    flat = " ".join(kernel.split())
    assert "references/acceptance" not in kernel
    assert "Writer never runs it as self-QA" in flat
    assert "This is self-review, never independent acceptance or approval to publish or send." in flat
    # The kernel does not duplicate the rubric.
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
    assert "Cannot verify" in index or "Cannot verify ≠ pass" in index
    assert "Never repair" in index


def test_five_served_families_and_three_operations_present():
    index = text("index.md")
    assert "All five writing families" in index
    for family in SERVED_FAMILIES:
        assert f"## Served {family} gate" in raw("index.md")
    prose = text("prose.md")
    for family in ("Post", "Article", "Document", "Message"):
        assert f"### {family} scoring anchors" in prose
    assert "### Script scoring anchors" in text("script.md")
    for family in ("Post", "Article", "Document", "Message"):
        assert f"## {family} draft (a write or edit of" in prose
        assert f"## {family} analysis (an analysis of" in prose
    script = text("script.md")
    assert "## Script draft (a script workflow's write or edit)" in script
    assert "## Script analysis (a script workflow's analysis)" in script


def test_no_copy_or_other_unserved_deliverable_is_gated():
    index = text("index.md").lower()
    prose = text("prose.md").lower()
    script = text("script.md").lower()
    assert "served copy gate" not in index
    assert "### copy scoring anchors" not in prose
    for retired in RETIRED_DELIVERABLES:
        assert retired not in index, retired
        assert retired not in script, retired
    for retired in ("instagram", "blog", "notification"):
        assert retired not in prose, retired
    # Operation leaves of the retired shape name no contract branch.
    for contract in (index, prose, script):
        assert "`write-" not in contract and "`edit-" not in contract and "`analyze-" not in contract


def test_contract_branches_name_installed_writer_workflows_only():
    served = {
        "x-post", "x-article", "note-article", "zenn-article", "substack-article",
        "mail-message", "chat-message", "github-issue", "github-pull-request",
        "script-narration", "script-screenplay", "script-storyboard", "script-comic", "script-slides",
    }
    installed = {
        f"{path.parent.parent.name}-{path.parent.name}"
        for destination in WRITER_SKILLS.iterdir()
        if destination.is_dir() and destination.name not in {"pipeline", "technic", "learned"}
        for path in destination.glob("*/SKILL.md")
    }
    assert installed == served
    index = text("index.md")
    for workflow in ("x-post", "mail-message", "chat-message", "github-issue",
                     "github-pull-request", "script-narration", "script-slides"):
        assert f"`{workflow}`" in index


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


def test_document_branch_serves_issues_and_pull_requests_alone():
    prose = text("prose.md")
    assert "## Document draft (a write or edit of `github-issue` or `github-pull-request`)" in prose
    assert "## Document analysis (an analysis of `github-issue` or `github-pull-request`)" in prose
    assert "Served document gate" in text("index.md")
    assert "documentation" not in text("index.md").lower()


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
    assert "The requester performs a read-only inspection" in text("prose.md")
    assert "The orchestrating assistant" not in raw("prose.md")


def test_who_reads_this_names_the_assistant_and_stays_self_contained():
    index = text("index.md")
    assert "## Who reads this" in raw("index.md")
    section = index.split("## Who reads this", 1)[1]
    assert "The Assistant, as Writer's requester" in section
    assert "the broker lets only the Assistant commission Writer" in section
    assert "creator" not in section.lower()
    assert "It needs no other file from this or any other profile" in section
    assert "Writer does not run this contract as self-QA" in section


def test_a_deliverable_no_workflow_serves_is_written_by_the_assistant_without_acceptance():
    body = commissioning()
    section = body.split("## When no Writer workflow serves the deliverable", 1)[1].split("## Boundaries", 1)[0]
    assert "is written by you, in your own turn" in section
    assert "No Writer commission and no Writer acceptance apply" in section
    assert "this technic's acceptance contract does not gate it" in section
    for deliverable in ("copy", "an Instagram caption", "a blog article", "a notification",
                        "interface or error text", "a document other than a GitHub issue or pull request"):
        assert deliverable in section, deliverable
    assert "never a generic brief and never permission to create another skill" in body
