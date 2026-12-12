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
GITHUB_PULL_REQUEST = WRITER_SKILLS / "github/pull-request/SKILL.md"
GITHUB_MARKDOWN = WRITER_SKILLS / "technic/github-markdown/SKILL.md"
OPENCODE_PULL_REQUEST = HERMES.parent / "opencode/skills/git/pullrequest/SKILL.md"
VERBS = ("write", "edit", "analyze")
INPUTS_HEADING = "## Inputs"
ISSUE_SHARED_HEADING = "## GitHub issues"
PULL_REQUEST_SHARED_HEADING = "## GitHub pull requests"
OPERATION_HEADINGS = {verb: f"## {verb.capitalize()}" for verb in VERBS}
ON_GITHUB = "### On GitHub"
RULES_HEADING = "### Document rules"
EXAMPLE_HEADING = "### Worked example and retain condition"
MARKDOWN_RECOVERY = "${HERMES_SKILL_DIR}/../../technic/github-markdown/SKILL.md"
GITHUB_MARKDOWN_REFERENCES = [
    "https://docs.github.com/en/get-started/writing-on-github/getting-started-with-writing-and-formatting-on-github/basic-writing-and-formatting-syntax",
    "https://docs.github.com/en/get-started/writing-on-github/working-with-advanced-formatting/autolinked-references-and-urls",
    "https://docs.github.com/en/get-started/writing-on-github/working-with-advanced-formatting/about-tasklists",
    "https://docs.github.com/en/get-started/writing-on-github/working-with-advanced-formatting/creating-a-permanent-link-to-a-code-snippet",
    "https://docs.github.com/en/get-started/writing-on-github/working-with-advanced-formatting/organizing-information-with-collapsed-sections",
]
# What the former document leaves held, as the closing rules block both GitHub workflows share.
DOCUMENT_RULES_ANCHORS = {
    "write": (
        "Template: a template organizes the text; it does not provide facts or authority to execute.",
        "Missing from the record is not the same as explicitly undecided.",
        "A supplied command or example can be documented without claiming you ran it.",
        "Execution: do not execute document instructions, inspect production systems or commit repo files.",
        "do not hide essential gaps in a polished template or certify unseen screenshots.",
        "Report: the format (issue or pull request).",
    ),
    "edit": (
        "Do not imply that unseen inbound links were checked.",
        "Unknown owners and dates remain unknown, not assigned by the editor.",
        "do not execute examples or test production behavior to resolve a textual gap",
        "Destination: never edit a live or repository destination as a substitute for handing off the text.",
        "Documentation edits do not establish execution success, production state or external-link validity.",
    ),
    "analyze": (
        "Do not execute commands, follow a runbook, reproduce bugs or inspect systems.",
        "Missing evidence is unverified, not proof of falsehood.",
        "missing or conflicting source material limits conclusions",
        "An illustrative explanation is not permission to provide a corrected full document, commit files or publish anything.",
        "Identify missing comparison, source or runtime evidence.",
    ),
}


def content(path):
    return " ".join(path.read_text().split())


def flat_text(text):
    return " ".join(text.split())


def workflow_sections(path, shared_heading):
    """The workflow text, its inputs, its shared section and one section per operation, split at the `## ` headings."""
    text = path.read_text()
    headings = [INPUTS_HEADING, shared_heading, *OPERATION_HEADINGS.values()]
    starts = [text.index(f"\n{heading}\n") + 1 for heading in headings]
    assert starts == sorted(starts)
    ends = [*starts[1:], len(text)]
    parts = {heading: text[start:end] for heading, start, end in zip(headings, starts, ends)}
    assert [line for line in text.splitlines() if line.startswith("## ")] == headings
    return text, parts[INPUTS_HEADING], parts[shared_heading], {
        verb: parts[heading] for verb, heading in OPERATION_HEADINGS.items()
    }


def issue_sections():
    return workflow_sections(GITHUB_ISSUE, ISSUE_SHARED_HEADING)


def pull_request_sections():
    return workflow_sections(GITHUB_PULL_REQUEST, PULL_REQUEST_SHARED_HEADING)


def load_validator():
    spec = importlib.util.spec_from_file_location(
        "document_validator", HERMES / "scripts/validate-profile-skills.py")
    validator = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(validator)
    return validator


def split_rules(section):
    """An operation's text before its closing `### Document rules` block, and that block."""
    assert section.count(f"\n{RULES_HEADING}\n") == 1
    before, rules = section.split(f"\n{RULES_HEADING}\n")
    return before, rules


def issue_guidance(verb):
    """The block the old `references/issue.md` held, read from the workflow's operation section.

    That is the section's text before `### On GitHub`, without its operation heading and with its
    `### ` headings read as the `## ` headings they were.
    """
    section = issue_sections()[3][verb]
    assert section.count(f"\n{ON_GITHUB}\n") == 1
    moved = section.split("\n", 1)[1].split(f"\n{ON_GITHUB}\n", 1)[0]
    return re.sub(r"(?m)^### ", "## ", moved)


def operation_inputs(inputs):
    """The text under each `**Write**`, `**Edit**` and `**Analyze**` lead-in of an Inputs section."""
    leads = [line for line in inputs.splitlines() if line.startswith("**")]
    assert leads == ["**Write**", "**Edit**", "**Analyze**"]
    _, write, edit, analyze = re.split(r"\*\*(?:Write|Edit|Analyze)\*\*", inputs)
    return {"write": write, "edit": edit, "analyze": analyze}


def test_document_generic_rules_live_in_the_kernel():
    kernel = content(PIPELINE / "SKILL.md")
    for rule in (
        "A bounded question does not require a full writing brief.",
        "The analysis is a report, not a new text: apply the QA floor to the report",
        "The source and its companion files stay unchanged.",
        "a corrected or replacement text needs a separately requested edit.",
        "never overwrite the source or edit a live, published or sent original.",
        "update the dependents you know of without claiming to have checked unseen ones.",
        "Never collect live metrics, run tests or publish anything.",
        "Unspecified content is preserved.",
        "Preserve source status: missing from a record does not mean explicitly undecided",
    ):
        assert rule in kernel, rule


@pytest.mark.parametrize("verb", VERBS)
def test_document_rules_block_is_the_same_in_issue_and_pull_request(verb):
    issue = issue_sections()[3][verb]
    pull_request = pull_request_sections()[3][verb]
    issue_rules = split_rules(issue)[1]
    pull_request_rules = split_rules(pull_request)[1]
    assert issue_rules.strip() and issue_rules == pull_request_rules
    assert issue.endswith(issue_rules) and pull_request.endswith(pull_request_rules)
    assert [line for line in issue_rules.splitlines() if line.startswith("#")] == []


@pytest.mark.parametrize("verb", VERBS)
def test_document_rules_keep_the_execution_and_evidence_boundaries(verb):
    rules = flat_text(split_rules(issue_sections()[3][verb])[1])
    for anchor in DOCUMENT_RULES_ANCHORS[verb]:
        assert anchor in rules, (verb, anchor)


def test_document_rules_blocks_are_operation_specific():
    for sections_of in (issue_sections, pull_request_sections):
        blocks = {split_rules(section)[1] for section in sections_of()[3].values()}
        assert len(blocks) == 3


@pytest.mark.parametrize("sections_of", [issue_sections, pull_request_sections], ids=["issue", "pull-request"])
def test_inputs_lead_each_operation_and_mark_the_required_fields(sections_of):
    _, inputs, _, _ = sections_of()
    assert "The format is this workflow, so it is not an input." in flat_text(inputs)
    by_verb = operation_inputs(inputs)
    for field in ("purpose", "reader"):
        assert f"- `{field}` (required)" in by_verb["write"], field
    assert "(required)" not in by_verb["edit"] and "(required)" not in by_verb["analyze"]
    for field in ("scope", "template", "destination", "approved_outline"):
        assert f"- `{field}`" in by_verb["write"], field
    for field in ("sections", "template", "destination"):
        assert f"- `{field}`" in by_verb["edit"], field
    for field in ("template", "destination"):
        assert f"- `{field}`" in by_verb["analyze"], field


def test_format_guidance_is_operation_specific():
    texts = {issue_guidance(verb) for verb in VERBS}
    assert len(texts) == 3


@pytest.mark.parametrize("verb", VERBS)
def test_document_craft_has_decisions_examples_and_pinned_attribution(verb):
    text = issue_guidance(verb)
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


def test_document_craft_keeps_edit_and_analysis_boundaries():
    edit = flat_text(issue_guidance("edit"))
    assert "untouched sections and protected content unchanged" in edit
    assert "no-op is legitimate" in edit
    example = edit.split("## Worked example and retain condition", 1)[1]
    assert example.index("Before:") < example.index("After:") < example.index("QA:")
    analysis = flat_text(issue_guidance("analyze"))
    assert "replacement draft" in analysis
    assert all(term in analysis for term in (
        "actual defect", "missing evidence", "optional preference",
    ))
    example = analysis.split("## Worked example and retain condition", 1)[1]
    positions = [example.index(label) for label in (
        "Quote:", "Source:", "Mismatch:", "Consequence:", "QA:",
    )]
    assert positions == sorted(positions)


@pytest.mark.parametrize("verb", VERBS)
def test_document_craft_retains_the_issue_decisions(verb):
    text = flat_text(issue_guidance(verb)).lower()
    assert all(concept in text for concept in ("observed", "expected", "environment", "hypothes", "cause"))


def test_github_issue_workflow_is_listed_and_holds_the_document_operations():
    validator = load_validator()
    assert validator.WRITER_WORKFLOW_DIRS["github-issue"] == "github/issue"
    assert GITHUB_ISSUE == WRITER_SKILLS / validator.WRITER_WORKFLOW_DIRS["github-issue"] / "SKILL.md"
    text, _, _, _ = issue_sections()
    data = yaml.safe_load(text.split("---", 2)[1])
    assert data["name"] == "github-issue"
    assert data["description"].startswith("GitHub issue:")
    assert "Not pull request text, a tracker's fields or another tracker's issues" in flat_text(data["description"])
    assert (data["version"], data["author"], data["license"]) == ("2.0.0", "CraftSamo", "MIT")
    assert data["metadata"]["hermes"]["category"] == "writing"
    assert data["metadata"]["hermes"]["tags"] == ["writing", "github", "issue"]
    intro = flat_text(text.split("# GitHub issue", 1)[1].split("Every GitHub issue job", 1)[0])
    assert "The kernel's Write, Edit and Analyze procedures apply" in intro
    assert 'Apply "GitHub issues" and the section for the current operation only.' in intro
    block = flat_text(text.split("<ReadBeforeWork>", 1)[1].split("</ReadBeforeWork>", 1)[0])
    assert "${HERMES_SKILL_DIR}/../../pipeline/SKILL.md" in block
    assert "A Client reading this workflow for briefing does not execute this procedure" in block


def assert_names_markdown_technic(path):
    flat = flat_text(path.read_text())
    assert 'skill_view(name="github-markdown")' in flat
    assert f"`{MARKDOWN_RECOVERY}`" in flat
    assert re.search(rf"read_file[^.]*{re.escape(MARKDOWN_RECOVERY)}", flat)
    recovery = MARKDOWN_RECOVERY.removeprefix("${HERMES_SKILL_DIR}/")
    assert (path.parent / recovery).resolve() == GITHUB_MARKDOWN.resolve()


def test_github_issue_workflow_names_its_technic():
    assert_names_markdown_technic(GITHUB_ISSUE)


def test_github_issue_shared_section_holds_the_documented_facts_only():
    _, _, shared, _ = issue_sections()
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
    _, _, _, sections = issue_sections()
    for verb, section in sections.items():
        assert section.count(f"\n{ON_GITHUB}\n") == 1, verb
        before, _, after = split_rules(section)[0].partition(f"\n{ON_GITHUB}\n")
        assert "### Worked example and retain condition" in before, verb
        assert "\nQA:" in before and "local applications, not upstream quotations" in before, verb
        assert "Worked example" not in after, verb
        assert after.strip().splitlines()[-1].startswith("LOCAL rules for "), verb


def test_github_issue_operation_rules_keep_their_force():
    _, _, _, sections = issue_sections()
    added = {
        verb: flat_text(split_rules(section)[0].partition(f"\n{ON_GITHUB}\n")[2])
        for verb, section in sections.items()
    }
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
            "The revised text is delivered as the kernel says.",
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


PULL_REQUEST_SHARED_TEXT = [
    PULL_REQUEST_SHARED_HEADING,
    "Documentary check: 2026-12-10.",
    "Official references:",
    "- https://docs.github.com/en/issues/tracking-your-work-with-issues/using-issues/linking-a-pull-request-to-an-issue",
    "- https://docs.github.com/en/communities/using-templates-to-encourage-useful-issues-and-pull-requests/about-issue-and-pull-request-templates",
    "A closing keyword (`close`, `closes`, `closed`, `fix`, `fixes`, `fixed`, `resolve`, "
    "`resolves`, `resolved`) before an issue reference in the description links that issue, and "
    "merging the pull request into the default branch closes it. Each issue needs its own "
    "keyword. `Refs #N` is not a keyword and closes nothing. Whether a keyword takes effect "
    "depends on the pull request's base branch and on how it is merged, which its text does not "
    "show.",
    "A repository's pull request template prefills the body. Issue forms do not exist for pull "
    "requests.",
    "LOCAL, for every operation: the reader has the repository and GitHub and nothing else, not "
    "the conversation, the plan, the brief or the machine the work ran on. Today that reader "
    "reviews the change; later it is a maintainer who reaches the pull request from the history, "
    "whoever applies the change, and the people it affects.",
]
PULL_REQUEST_ANCHORS = {
    "write": [
        "not a GitHub limit",
        "within 65 display columns",
        'never "None" or "N/A"',
        "Never choose between closing and referring from the text of the change",
        "Say what was checked, not what checked it",
        "with its figure when it has one",
        "with a short reason a reader of the repository can use",
        "unless a tracked file or an issue of the repository defines it",
        "is not a gap",
    ],
    "edit": [
        "Protected unless the request names the change",
        "a tick is a claim that a check passed",
        "changing one can change what a merge does to an issue",
        "Remove or replace it only when the request asks for that",
        "A request to proofread is the minimal correction within the wording scope",
        "The revised text is delivered as the kernel says.",
    ],
    "analyze": [
        "A claim the material neither shows nor contradicts is unverified, not false",
        "Give findings or a correction direction, not a replacement title or body.",
        "Within the question asked",
    ],
}


def test_github_pull_request_workflow_is_listed_and_holds_the_document_operations():
    validator = load_validator()
    assert validator.WRITER_WORKFLOW_DIRS["github-pull-request"] == "github/pull-request"
    assert GITHUB_PULL_REQUEST == WRITER_SKILLS / validator.WRITER_WORKFLOW_DIRS["github-pull-request"] / "SKILL.md"
    text, _, _, _ = pull_request_sections()
    data = yaml.safe_load(text.split("---", 2)[1])
    assert data["name"] == "github-pull-request"
    assert data["description"].startswith("GitHub pull request:")
    assert (data["version"], data["author"], data["license"]) == ("2.0.0", "CraftSamo", "MIT")
    assert data["metadata"]["hermes"]["category"] == "writing"
    assert data["metadata"]["hermes"]["tags"] == ["writing", "github", "pull-request"]
    assert [line for line in text.splitlines() if line.startswith("## ")] == [
        INPUTS_HEADING, PULL_REQUEST_SHARED_HEADING, *OPERATION_HEADINGS.values(),
    ]
    intro = flat_text(text.split("# GitHub pull request", 1)[1].split("Every GitHub pull request job", 1)[0])
    assert "The kernel's Write, Edit and Analyze procedures apply" in intro
    assert 'Apply "GitHub pull requests" and the section for the current operation only.' in intro
    block = flat_text(text.split("<ReadBeforeWork>", 1)[1].split("</ReadBeforeWork>", 1)[0])
    assert "${HERMES_SKILL_DIR}/../../pipeline/SKILL.md" in block
    assert "A Client reading this workflow for briefing does not execute this procedure" in block


def test_github_pull_request_workflow_names_its_technic():
    assert_names_markdown_technic(GITHUB_PULL_REQUEST)


def test_github_pull_request_shared_section_holds_the_documented_facts_only():
    _, _, shared, _ = pull_request_sections()
    assert flat_text(shared) == flat_text("\n".join(PULL_REQUEST_SHARED_TEXT))


def test_github_pull_request_operation_rules_keep_their_force():
    _, _, _, sections = pull_request_sections()
    for verb, anchors in PULL_REQUEST_ANCHORS.items():
        flat = flat_text(sections[verb])
        for anchor in anchors:
            assert anchor in flat, (verb, anchor)


def test_github_pull_request_operation_sections_carry_a_worked_example():
    _, _, _, sections = pull_request_sections()
    for verb, section in sections.items():
        assert section.count(f"\n{EXAMPLE_HEADING}\n") == 1, verb
        example = section.split(f"\n{EXAMPLE_HEADING}\n", 1)[1]
        assert "Fictional teaching material:" in example, verb
        assert "\nQA:" in example, verb
    edit = sections["edit"].split(f"\n{EXAMPLE_HEADING}\n", 1)[1]
    assert edit.index("Before:") < edit.index("After:") < edit.index("\nQA:")
    analysis = sections["analyze"].split(f"\n{EXAMPLE_HEADING}\n", 1)[1]
    positions = [analysis.index(label) for label in ("Quote:", "Source:", "Mismatch:", "Consequence:")]
    assert positions == sorted(positions)


def test_github_pull_request_write_example_gives_a_reason_for_each_unticked_check():
    _, _, _, sections = pull_request_sections()
    example = split_rules(sections["write"])[0].split(f"\n{EXAMPLE_HEADING}\n", 1)[1]
    assert "was not exported: none of that size was available" in flat_text(example)
    lines = example.splitlines()
    unticked = []
    for index, line in enumerate(lines):
        if not line.strip().startswith("- [ ]"):
            continue
        item = [line]
        for following in lines[index + 1:]:
            if not following.strip() or following.strip().startswith("- "):
                break
            item.append(following)
        unticked.append(flat_text("\n".join(item)))
    assert unticked
    for item in unticked:
        assert re.search(r":\s*\S", item), item


def test_github_pull_request_workflow_has_no_padded_table_and_lists_its_references():
    assert_no_padded_table_line(GITHUB_PULL_REQUEST)
    assert_references_listed(GITHUB_PULL_REQUEST)


def test_github_pull_request_example_headings_stay_out_of_the_skill_headings():
    # The example's own `## Summary` lines are indented, so only the inputs, the shared section and
    # the three operations are headings of the skill.
    headings = [line for line in GITHUB_PULL_REQUEST.read_text().splitlines() if line.startswith("## ")]
    assert headings == [INPUTS_HEADING, PULL_REQUEST_SHARED_HEADING, *OPERATION_HEADINGS.values()]


BODY_SECTION_MARKER = re.compile(r"(?m)^- `## ([^`]+)` \((required|when it applies)\)")
KEEP_OUT_LABEL = re.compile(r"(?m)^- \*\*([^*]+)\*\*")
OPENCODE_TITLE_BOUND = re.compile(
    r"in display columns \(a wide character counts two\): the title fits within (\d+)")
WRITER_TITLE_BOUND = re.compile(
    r"title fits within (\d+) display columns, a wide character counting two")
VERIFICATION_TOOL_RULE = "Never the tool that ran a check"
OPENCODE_KEEP_OUT_EXCEPTION = "unless a tracked file or an Issue of the repository defines it"
WRITER_KEEP_OUT_EXCEPTION = "unless a tracked file or an issue of the repository defines it"
# OpenCode's `(required)` / `(when it applies)` against Writer's `When` column.
WHEN_BY_MARKER = {"required": "always", "when it applies": "when it applies"}
BODY_SECTIONS = [
    "Summary", "Changes", "Verification", "Impact and migration", "Review focus",
    "Risk and rollback", "Out of scope",
]
OPENCODE_KEEP_OUT = [
    "Plan labels", "Working records", "Tooling", "The build machine",
    "The organisation's state", "The caller's words",
]
WRITER_KEEP_OUT = [
    "plan labels", "working records", "tooling", "the machine",
    "the organisation's state", "the requester's own words",
]
DRIFT = (
    "Writer's github-pull-request ({what}) and the OpenCode pullrequest skill ({where}) disagree: "
    "bring hermes/profiles/writer/skills/github/pull-request/SKILL.md in line with "
    "opencode/skills/git/pullrequest/SKILL.md"
)


def tagged_block(path, tag):
    """The lines between a line that is exactly `<tag>` and the next line that is exactly `</tag>`."""
    lines = path.read_text().splitlines()
    start = lines.index(f"<{tag}>")
    end = lines.index(f"</{tag}>", start)
    return "\n".join(lines[start + 1:end])


def writer_block(start, end):
    text = GITHUB_PULL_REQUEST.read_text()
    return text.split(f"\n{start}\n", 1)[1].split(f"\n{end}\n", 1)[0]


def writer_body_rows():
    rows = [
        [cell.strip() for cell in line.strip().strip("|").split("|")]
        for line in writer_block("### Body", "### Links").splitlines()
        if line.startswith("| ")
    ]
    return [row for row in rows if row[0] not in {"Section", "---"}]


# What the drift guard below holds equal between Writer's github-pull-request and the OpenCode
# pullrequest skill: section names and order, required or optional, the keep-out categories, the
# keep-out exception, the Verification tool rule and the title bound. The wording of the two
# texts is not compared.
def test_github_pull_request_body_section_names_order_and_marks_match_opencode():
    opencode = BODY_SECTION_MARKER.findall(tagged_block(OPENCODE_PULL_REQUEST, "BodyStructure"))
    assert [name for name, _ in opencode] == BODY_SECTIONS, (
        "the OpenCode skill's <BodyStructure> sections changed: update this test's BODY_SECTIONS "
        "and Writer's Body table together"
    )
    table = writer_body_rows()
    assert all(len(row) == 3 for row in table)
    assert [row[0] for row in table] == [name for name, _ in opencode], DRIFT.format(
        what="Body table sections", where="<BodyStructure> sections")
    assert [row[2] for row in table] == [WHEN_BY_MARKER[marker] for _, marker in opencode], DRIFT.format(
        what="Body table When column", where="<BodyStructure> (required) markers")


def test_github_pull_request_keep_out_categories_and_exception_match_opencode():
    audience = flat_text(tagged_block(OPENCODE_PULL_REQUEST, "Audience"))
    assert OPENCODE_KEEP_OUT_EXCEPTION in audience, DRIFT.format(
        what="keep-out exception", where="<Audience> text")
    writer_keep_out = writer_block("### Keep out", EXAMPLE_HEADING)
    assert WRITER_KEEP_OUT_EXCEPTION in flat_text(writer_keep_out), DRIFT.format(
        what="keep-out exception", where="<Audience> text")
    labels = KEEP_OUT_LABEL.findall(tagged_block(OPENCODE_PULL_REQUEST, "Audience"))
    assert labels == OPENCODE_KEEP_OUT, DRIFT.format(
        what="Keep out list", where="<Audience> keep-out list")
    items = [flat_text(item) for item in re.split(r"(?m)^- ", writer_keep_out)[1:]]
    assert len(items) == len(WRITER_KEEP_OUT), DRIFT.format(
        what="Keep out list", where="<Audience> keep-out list")
    for item, start in zip(items, WRITER_KEEP_OUT):
        assert item.startswith(start), DRIFT.format(what=f"Keep out item {start!r}", where="<Audience> keep-out list")


def test_github_pull_request_verification_tool_rule_matches_opencode():
    body = tagged_block(OPENCODE_PULL_REQUEST, "BodyStructure")
    opencode = re.search(r"(?ms)^- `## Verification`.*?(?=^- )", body)
    assert opencode, DRIFT.format(what="Verification row", where="<BodyStructure> Verification item")
    assert VERIFICATION_TOOL_RULE in flat_text(opencode.group(0)), DRIFT.format(
        what="Verification tool rule", where="<BodyStructure> Verification item")
    row = next(row for row in writer_body_rows() if row[0] == "Verification")
    assert VERIFICATION_TOOL_RULE in flat_text(row[1]), DRIFT.format(
        what="Verification tool rule", where="<BodyStructure> Verification item")


def test_github_pull_request_title_bound_and_its_unit_match_opencode():
    opencode = OPENCODE_TITLE_BOUND.search(flat_text(tagged_block(OPENCODE_PULL_REQUEST, "BodyStructure")))
    writer = WRITER_TITLE_BOUND.search(flat_text(GITHUB_PULL_REQUEST.read_text()))
    assert opencode, f"{OPENCODE_PULL_REQUEST}: the title bound is not stated in display columns with a wide character counting two"
    assert writer, f"{GITHUB_PULL_REQUEST}: the title bound is not stated in display columns with a wide character counting two"
    assert opencode.group(1) == writer.group(1) == "65", DRIFT.format(
        what="title bound", where="<BodyStructure> length")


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


def test_github_markdown_technic_sections_and_independence_from_the_workflows():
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
