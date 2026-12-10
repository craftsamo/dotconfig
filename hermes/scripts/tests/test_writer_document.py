"""Document contracts: source fidelity is not runtime or rendering evidence."""

import importlib.util
from pathlib import Path
import re

import pytest
import hermes_yaml as yaml


HERMES = Path(__file__).resolve().parents[2]
WRITER_SKILLS = HERMES / "profiles/writer/skills"
PIPELINE = WRITER_SKILLS / "pipeline"
GITHUB_ISSUE = WRITER_SKILLS / "github/issue/SKILL.md"
GITHUB_MARKDOWN = WRITER_SKILLS / "technic/github-markdown/SKILL.md"
FORMATS = [
    "readme", "guide", "reference", "report", "minutes", "proposal",
    "slides", "release-notes", "issue",
]
# The formats whose guidance is a local reference; the others are served by a workflow.
WORKFLOW_FORMATS = {"issue": "github-issue"}
REFERENCE_FORMATS = [name for name in FORMATS if name not in WORKFLOW_FORMATS]
VERBS = ("write", "edit", "analyze")
ISSUE_SHARED_HEADING = "## GitHub issues"
ISSUE_OPERATION_HEADINGS = {verb: f"## {verb.capitalize()} (`{verb}-document`)" for verb in VERBS}
ON_GITHUB = "### On GitHub"
ISSUE_RECOVERY = "${HERMES_SKILL_DIR}/../../../github/issue/SKILL.md"
MARKDOWN_RECOVERY = "${HERMES_SKILL_DIR}/../../technic/github-markdown/SKILL.md"
GITHUB_MARKDOWN_REFERENCES = [
    "https://docs.github.com/en/get-started/writing-on-github/getting-started-with-writing-and-formatting-on-github/basic-writing-and-formatting-syntax",
    "https://docs.github.com/en/get-started/writing-on-github/working-with-advanced-formatting/autolinked-references-and-urls",
    "https://docs.github.com/en/get-started/writing-on-github/working-with-advanced-formatting/about-tasklists",
    "https://docs.github.com/en/get-started/writing-on-github/working-with-advanced-formatting/creating-a-permanent-link-to-a-code-snippet",
    "https://docs.github.com/en/get-started/writing-on-github/working-with-advanced-formatting/organizing-information-with-collapsed-sections",
]


def content(path):
    return " ".join(path.read_text().split())


def flat_text(text):
    return " ".join(text.split())


def issue_sections():
    """The workflow text, its shared section and one section per operation, split at the `## ` headings."""
    text = GITHUB_ISSUE.read_text()
    headings = [ISSUE_SHARED_HEADING, *ISSUE_OPERATION_HEADINGS.values()]
    starts = [text.index(f"\n{heading}\n") + 1 for heading in headings]
    assert starts == sorted(starts)
    ends = [*starts[1:], len(text)]
    parts = {heading: text[start:end] for heading, start, end in zip(headings, starts, ends)}
    assert [line for line in text.splitlines() if line.startswith("## ")] == headings
    return text, parts[ISSUE_SHARED_HEADING], {
        verb: parts[heading] for verb, heading in ISSUE_OPERATION_HEADINGS.items()
    }


def issue_guidance(verb):
    """The block the old `references/issue.md` held, read from the workflow's operation section.

    That is the section's text before `### On GitHub`, without its operation heading and with its
    `### ` headings read as the `## ` headings they were.
    """
    section = issue_sections()[2][verb]
    assert section.count(f"\n{ON_GITHUB}\n") == 1
    moved = section.split("\n", 1)[1].split(f"\n{ON_GITHUB}\n", 1)[0]
    return re.sub(r"(?m)^### ", "## ", moved)


def guidance(verb, name):
    """The guidance text for a document format: its local reference, or the workflow's moved block."""
    if name in WORKFLOW_FORMATS:
        return issue_guidance(verb)
    return (PIPELINE / "document" / verb / f"references/{name}.md").read_text()


def procedure(verb):
    text = (PIPELINE / "document" / verb / "SKILL.md").read_text()
    return flat_text(text.split("<Procedure>", 1)[1].split("</Procedure>", 1)[0])


@pytest.mark.parametrize("verb", VERBS)
def test_document_form_and_local_format_references(verb):
    root = PIPELINE / "document" / verb
    text = (root / "SKILL.md").read_text()
    assert text.index("---", 3) + 3 < 4000
    data = yaml.safe_load(text.split("---", 2)[1])
    assert data["name"] == f"{verb}-document"
    meta = data["metadata"]["hermes"]
    assert meta["category"] == "writing"
    assert meta["output"]
    assert "cost" not in meta and "hands" not in meta
    form = meta["form"]
    assert form["format"]["options"] == FORMATS
    assert form["format"]["other"] is True
    assert form["format"]["references"] == "references/*.md"
    assert form["format"]["workflows"] == WORKFLOW_FORMATS
    assert form["format"]["required"] is (verb == "write")
    assert form["humanizer"]["options"] == ["yes", "no"]
    assert "explicit" in form["humanizer"]["label"]
    assert all(isinstance(field["required"], bool) for field in form.values())
    assert "note" in form
    expected = {"purpose", "reader", "format"} if verb == "write" else {
        "source", "changes" if verb == "edit" else "question"
    }
    assert {key for key, field in form.items() if field["required"]} == expected
    for name in REFERENCE_FORMATS:
        reference = root / "references" / f"{name}.md"
        assert reference.is_file()
        assert f"](references/{name}.md)" in text
        assert "QA:" in reference.read_text()
    for name, workflow in WORKFLOW_FORMATS.items():
        assert not (root / "references" / f"{name}.md").exists()
        assert f"](references/{name}.md)" not in text
        flat = procedure(verb)
        assert f'`skill_view(name="{workflow}")`' in flat
        assert f"`read_file` on `{ISSUE_RECOVERY}`" in flat
        assert text.count(ISSUE_RECOVERY) == 1
        assert (root / ISSUE_RECOVERY.removeprefix("${HERMES_SKILL_DIR}/")).resolve() == GITHUB_ISSUE.resolve()
    for section in ("Procedure", "QA", "Report"):
        assert f"<{section}>" in text and f"</{section}>" in text
    assert "scripts/lint.py" not in text


def test_document_kernel_routes_existing_brief_names():
    kernel = content(PIPELINE / "SKILL.md")
    for verb in ("write", "edit", "analyze"):
        assert f"](document/{verb}/SKILL.md)" in kernel
    assert "documentation or business-document" in kernel
    assert "Factual release notes belong here" in kernel
    assert "](script/write/SKILL.md)" in kernel
    assert "](copy/write/SKILL.md)" in kernel


@pytest.mark.parametrize("verb", ["write", "edit", "analyze"])
def test_minutes_do_not_turn_missing_records_into_decisions(verb):
    text = content(PIPELINE / "document" / verb / "references/minutes.md").lower()
    assert "record" in text and "owner" in text and "deadline" in text
    assert "agreement" in text or "decision" in text
    assert "missing from the record" in text or "absent deadline" in text


def test_edit_protects_structure_and_execution_status():
    text = content(PIPELINE / "document/edit/SKILL.md")
    assert "Untouched sections and protected content stay unchanged" in text
    assert "Do not imply that unseen inbound links were checked" in text
    assert "Do not execute examples" in text
    assert "Never overwrite the source without authorization" in text


def test_analysis_gates_report_not_an_imaginary_new_document():
    text = content(PIPELINE / "document/analyze/SKILL.md")
    assert "Apply QA to the report" in text
    assert "does not require a full new-document brief" in text
    assert "analysis report need not contain a new README quick start" in text
    assert "Keep original files unchanged" in text
    assert "Missing evidence is unverified, not proof of falsehood" in text


def test_release_status_and_slides_are_not_publication_claims():
    release = content(PIPELINE / "document/write/references/release-notes.md")
    assert "planned, unreleased and shipped" in release
    assert "Do not infer a release date" in release
    slides = content(PIPELINE / "document/write/references/slides.md")
    assert "not a rendered deck" in slides
    assert "Source text alone cannot prove legibility" in slides


@pytest.mark.parametrize("name", FORMATS)
def test_format_guidance_is_operation_specific(name):
    texts = {guidance(verb, name) for verb in VERBS}
    assert len(texts) == 3


@pytest.mark.parametrize("verb", ["write", "edit", "analyze"])
def test_report_craft_has_grounded_examples_and_scope_limits(verb):
    reference = content(PIPELINE / "document" / verb / "references/report.md")
    assert "## Worked example and counterexample" in reference
    assert all(value in reference for value in ("30", "50", "respondents"))
    assert "v1.5.0" in reference
    assert "QA:" in reference
    assert "customer" in reference


def test_report_operations_do_not_conflate_correction_and_analysis():
    edit = content(PIPELINE / "document/edit/references/report.md")
    analysis = content(PIPELINE / "document/analyze/references/report.md")
    assert "leave it unchanged" in edit
    assert "outside scope" in edit
    assert "unavailable source" in analysis
    assert "do not declare the 60% false" in analysis


def test_guide_example_does_not_invent_navigation():
    guide = content(PIPELINE / "document/write/references/guide.md")
    assert "The documented action is to select Archive and confirm" in guide
    assert "open Project settings" not in guide


@pytest.mark.parametrize("verb", ["write", "edit", "analyze"])
@pytest.mark.parametrize("name", [name for name in FORMATS if name != "report"])
def test_document_craft_has_decisions_examples_and_pinned_attribution(verb, name):
    text = guidance(verb, name)
    craft, heading, example = text.partition(
        "\n## Worked example and retain condition\n"
    )
    assert heading
    opening, decision_heading, decisions = craft.partition("\n## ")
    assert opening.strip() and decision_heading
    assert "\n\n" in decisions and decisions.split("\n\n", 1)[1].strip()
    teaching, qa = example.split("\nQA:", 1)
    assert "Fictional teaching material:" in teaching
    assert "retain" in teaching.lower()
    assert qa.split("\nSource:", 1)[0].strip()
    assert "local applications, not upstream quotations" in text
    assert (
        "https://github.com/coji/natural-japanese/blob/v1.5.0/"
        "skills/natural-japanese/references/"
    ) in text


@pytest.mark.parametrize("name", [name for name in FORMATS if name != "report"])
def test_document_craft_keeps_edit_and_analysis_boundaries(name):
    edit = flat_text(guidance("edit", name))
    assert "untouched sections and protected content unchanged" in edit
    assert "no-op is legitimate" in edit
    example = edit.split("## Worked example and retain condition", 1)[1]
    assert example.index("Before:") < example.index("After:") < example.index("QA:")
    analysis = flat_text(guidance("analyze", name))
    assert "replacement draft" in analysis
    assert all(term in analysis for term in (
        "actual defect", "missing evidence", "optional preference",
    ))
    example = analysis.split("## Worked example and retain condition", 1)[1]
    positions = [example.index(label) for label in (
        "Quote:", "Source:", "Mismatch:", "Consequence:", "QA:",
    )]
    assert positions == sorted(positions)


@pytest.mark.parametrize("verb", ["write", "edit", "analyze"])
@pytest.mark.parametrize(("name", "concepts"), [
    ("readme", ("entry", "quick start", "expected", "command")),
    ("guide", ("prerequisite", "action", "result", "recovery", "warning")),
    ("reference", ("omitted", "empty", "unknown", "default", "schema", "return")),
    ("minutes", ("decision", "proposal", "owner", "action", "deadline", "record")),
    ("proposal", ("decision", "same axes", "provisional", "condition", "cost")),
    ("slides", ("topic", "message line", "evidence", "speaker notes")),
    ("release-notes", ("behavior", "planned", "unreleased", "shipped", "action")),
    ("issue", ("observed", "expected", "environment", "hypothes", "cause")),
])
def test_document_craft_retains_format_specific_decisions(verb, name, concepts):
    text = flat_text(guidance(verb, name)).lower()
    assert all(concept in text for concept in concepts)


def test_document_kernel_names_the_workflow_a_format_can_select():
    kernel = content(PIPELINE / "SKILL.md")
    assert (
        "The format selects the leaf's local guidance, or the workflow the leaf names for that format."
    ) in kernel
    assert "The format selects only the leaf's local guidance" not in kernel


def test_github_issue_workflow_is_listed_and_names_the_document_leaves():
    spec = importlib.util.spec_from_file_location(
        "document_validator", HERMES / "scripts/validate-profile-skills.py")
    validator = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(validator)
    assert validator.WRITER_WORKFLOW_DIRS["github-issue"] == "github/issue"
    assert GITHUB_ISSUE == WRITER_SKILLS / validator.WRITER_WORKFLOW_DIRS["github-issue"] / "SKILL.md"
    text, _, _ = issue_sections()
    data = yaml.safe_load(text.split("---", 2)[1])
    assert data["name"] == "github-issue"
    assert data["description"].startswith("GitHub issue:")
    assert "Not pull request text, a tracker's fields or another tracker's issues" in flat_text(data["description"])
    assert (data["version"], data["author"], data["license"]) == ("1.0.0", "CraftSamo", "MIT")
    assert data["metadata"]["hermes"]["category"] == "writing"
    assert data["metadata"]["hermes"]["tags"] == ["writing", "github", "issue"]
    for verb in VERBS:
        assert f"`{verb}-document`" in text
    intro = flat_text(text.split("# GitHub issue", 1)[1].split(ISSUE_SHARED_HEADING, 1)[0])
    assert 'Apply "GitHub issues" and the section for the current operation only.' in intro
    block = flat_text(text.split("<ReadBeforeWork>", 1)[1].split("</ReadBeforeWork>", 1)[0])
    assert "${HERMES_SKILL_DIR}/../../pipeline/SKILL.md" in block
    assert "A Client reading a form, reference or workflow for briefing" in block


def test_github_issue_workflow_names_its_technic():
    text, _, _ = issue_sections()
    flat = flat_text(text)
    assert 'skill_view(name="github-markdown")' in flat
    assert f"`{MARKDOWN_RECOVERY}`" in flat
    assert re.search(rf"read_file[^.]*{re.escape(MARKDOWN_RECOVERY)}", flat)
    recovery = MARKDOWN_RECOVERY.removeprefix("${HERMES_SKILL_DIR}/")
    assert (GITHUB_ISSUE.parent / recovery).resolve() == GITHUB_MARKDOWN.resolve()


def test_github_issue_shared_section_holds_the_documented_facts_only():
    _, shared, _ = issue_sections()
    allowed = [
        ISSUE_SHARED_HEADING,
        "Documentary check: 2026-12-10.",
        "Official references:",
        "- https://docs.github.com/en/communities/using-templates-to-encourage-useful-issues-and-pull-requests/about-issue-and-pull-request-templates",
        "- https://docs.github.com/en/communities/using-templates-to-encourage-useful-issues-and-pull-requests/syntax-for-issue-forms",
        "- https://docs.github.com/en/issues/tracking-your-work-with-issues/using-issues/adding-sub-issues",
        "- https://docs.github.com/en/issues/tracking-your-work-with-issues/using-issues/managing-issue-types",
        "A repository can supply issue templates and issue forms; a form's answers are "
        "converted to Markdown in the issue's body.",
        "An issue's parent and sub-issues and its type are GitHub's own relations and "
        "fields, set outside its text.",
    ]
    assert flat_text(shared) == flat_text("\n".join(allowed))


def test_github_issue_operation_sections_keep_the_moved_block_before_on_github():
    _, _, sections = issue_sections()
    for verb, section in sections.items():
        assert section.count(f"\n{ON_GITHUB}\n") == 1, verb
        before, _, after = section.partition(f"\n{ON_GITHUB}\n")
        assert "### Worked example and retain condition" in before, verb
        assert "\nQA:" in before and "local applications, not upstream quotations" in before, verb
        assert "Worked example" not in after, verb
        assert after.strip().splitlines()[-1].startswith("LOCAL rules for "), verb


def test_github_issue_operation_rules_keep_their_force():
    _, _, sections = issue_sections()
    added = {verb: flat_text(section.partition(f"\n{ON_GITHUB}\n")[2]) for verb, section in sections.items()}
    anchors = {
        "write": [
            "No status or phase label in a title.",
            "a gap to report, not a section to drop or pad",
            "no status line",
            "A bug's reproduction steps are not checks and take no boxes.",
            "`github-markdown`",
        ],
        "edit": [
            "Protected unless the request names the change.",
            "every link, address, number, date, hash, version and identifier",
            "A request to proofread is the minimal correction within the wording scope.",
            "leave both as they are and report it",
            "The revised text is delivered as the leaf says.",
        ],
        "analyze": [
            "a required section left empty for lack of evidence is a gap",
            "when the question asks how the body reads as one",
            "no supplied template or convention asks for it",
        ],
    }
    for verb, verb_anchors in anchors.items():
        for anchor in verb_anchors:
            assert anchor in added[verb], (verb, anchor)


def assert_no_padded_table_line(path):
    for line in path.read_text().splitlines():
        if line.startswith("|"):
            assert "  " not in line, line


def assert_references_listed(path):
    lines = path.read_text().splitlines()
    assert lines[lines.index("Official references:") + 1].startswith("- https://"), path


def test_github_issue_workflow_has_no_padded_table_and_lists_its_references():
    assert_no_padded_table_line(GITHUB_ISSUE)
    assert_references_listed(GITHUB_ISSUE)


def test_github_markdown_technic_front_matter_and_sources():
    text = GITHUB_MARKDOWN.read_text()
    data = yaml.safe_load(text.split("---", 2)[1])
    assert data["name"] == "github-markdown"
    assert data["metadata"]["hermes"]["category"] == "technic"
    assert (data["version"], data["author"], data["license"]) == ("1.0.0", "CraftSamo", "MIT")
    assert data["description"].strip()
    assert "Documentary check: 2026-12-10" in text
    for url in GITHUB_MARKDOWN_REFERENCES:
        assert f"- {url}\n" in text, url


def test_github_markdown_technic_sections_and_independence_from_the_leaves():
    text = GITHUB_MARKDOWN.read_text()
    headings = [line for line in text.splitlines() if line.startswith("## ")]
    assert headings == [
        "## What GitHub does with a form", "## Choices among the forms",
        "## Write", "## Edit", "## Analyze",
    ]
    assert "<ReadBeforeWork>" not in text
    for verb in VERBS:
        assert f"{verb}-document" not in text
    flat = flat_text(text)
    for anchor in [
        "Unless the request names the change, every form above is protected content",
        "only the full SHA is documented to link",
        "an added mention can notify",
        "unless the brief or a supplied convention makes it a requirement",
    ]:
        assert anchor in flat, anchor
    assert_no_padded_table_line(GITHUB_MARKDOWN)
    assert "| --- | --- |" in text.splitlines()
    assert [line for line in text.splitlines() if re.fullmatch(r"\|[ :|-]*-[ :|-]*", line)] == ["| --- | --- |"]
    assert_references_listed(GITHUB_MARKDOWN)
