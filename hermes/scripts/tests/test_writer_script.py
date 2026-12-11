"""Script text and analysis never masquerade as performed production evidence."""

import importlib.util
from pathlib import Path
import re

import pytest
import hermes_yaml as yaml

from .assistant_paths import entry


HERMES = Path(__file__).resolve().parents[2]
WRITER_SKILLS = HERMES / "profiles/writer/skills"
PIPELINE = WRITER_SKILLS / "pipeline"
SCRIPT_PRODUCTION = WRITER_SKILLS / "technic/script-production/SKILL.md"
KINDS = ["narration", "screenplay", "storyboard", "comic", "slides"]
VERBS = ("write", "edit", "analyze")
INPUTS_HEADING = "## Inputs"
OPERATION_HEADINGS = {verb: f"## {verb.capitalize()}" for verb in VERBS}
CRAFT_HEADING = "### Craft Decisions"
EXAMPLE_HEADING = "### Worked Example (Fictional, MATERIAL-COMPLETE)"
PRODUCTION_RECOVERY = "${HERMES_SKILL_DIR}/../../technic/script-production/SKILL.md"
# The first line of each section and its first `QA:` line, as they stood in the former references.
SECTION_PINS = {
    ("narration", "write"): (
        "Write for the intended listener using the supplied content and pronunciation",
        "QA: spoken payload contains only intended words and matches the approved text;"),
    ("narration", "edit"): (
        "Keep the requested voice, meaning, qualifications and protected words while",
        "QA: compare the exact old/new words and all requested exports; untouched"),
    ("narration", "analyze"): (
        "Quote the words supporting observations about explanation, voice or flow.",
        "QA: observations answer the question and identify the relevant text. The report"),
    ("comic", "write"): (
        "Use the released page/panel structure, cast and required lettering fields.",
        "QA: IDs/order, speaker attribution and verbatim lettering match the brief;"),
    ("comic", "edit"): (
        "Apply changes to the named page/panel IDs and fields. Preserve speaker identity,",
        "QA: compare changed and untouched panels, protected text, attribution and"),
    ("comic", "analyze"): (
        "Use panel/page IDs and speaker/field quotations to discuss story structure,",
        "QA: comparisons inspect both scripts; observations and proposed improvements"),
    ("storyboard", "write"): (
        "Describe the requested shots/units with stable IDs and the producer's fields.",
        "QA: unit order and required transitions are coherent, exact text is isolated,"),
    ("storyboard", "edit"): (
        "Identify the exact shots/fields the edit covers. Preserve stable IDs and the",
        "QA: the revised sequence is coherent and its exports match the master. Changed"),
    ("storyboard", "analyze"): (
        "Anchor sequence, action and transition observations to actual shot IDs and",
        "QA: conclusions reflect the inspected text and known production contract."),
    ("screenplay", "write"): (
        "Use the supplied scene format, cast, setting and story scope. Identify scenes",
        "QA: scene IDs/order, speaker attribution and story continuity are clear; required"),
    ("screenplay", "edit"): (
        "Preserve the approved scene IDs, cast, voice and story constraints while",
        "QA: read the full revision against the original, including untouched fields."),
    ("screenplay", "analyze"): (
        "Describe scene structure, dialogue, character knowledge or continuity with",
        "QA: the report's observations are grounded and its limits explicit. It needs"),
    ("slides", "write"): (
        "Bind each unit to the actual slide/page ID. Separate on-screen wording from",
        "QA: narration and on-screen text agree, page mappings are unambiguous and notes"),
    ("slides", "edit"): (
        "Edit the named page IDs and narration/display fields. Keep existing page IDs",
        "QA: compare visible/spoken fields and mappings with the original and supplied"),
    ("slides", "analyze"): (
        "Read the mapped page IDs and separate visible text, spoken narration and notes.",
        "QA: findings identify the relevant page/field, distinguish observation from"),
}
CRAFT_ANCHORS = {
    "narration": ("blue return box", "lid", "read-aloud", "spoken", "notes"),
    "comic": ("P10", "P20", "Speaker:", "Dialogue:", "key", "balloon fit"),
    "storyboard": ("S10", "S20", "transition", "lamp", "descriptive plan"),
    "screenplay": ("SC10 - INT. HALL - DAY", "ADA", "BEN", "subtext", "SUPPLIED voice"),
    "slides": ("SL10", "East branch", "April", "May", "chart", "Duration"),
}


def content(path):
    return " ".join(path.read_text().split())


def workflow_path(kind):
    return WRITER_SKILLS / "script" / kind / "SKILL.md"


def workflow_sections(kind):
    """The workflow text, its inputs and one section body per operation, split at the `## ` headings."""
    text = workflow_path(kind).read_text()
    headings = [INPUTS_HEADING, *OPERATION_HEADINGS.values()]
    starts = [text.index(f"\n{heading}\n") + 1 for heading in headings]
    assert starts == sorted(starts)
    assert [line for line in text.splitlines() if line.startswith("## ")] == headings
    ends = [*starts[1:], len(text)]
    parts = {
        heading: text[start:end].split("\n", 1)[1].strip("\n")
        for heading, start, end in zip(headings, starts, ends)
    }
    return text, parts[INPUTS_HEADING], {verb: parts[heading] for verb, heading in OPERATION_HEADINGS.items()}


def load_validator():
    spec = importlib.util.spec_from_file_location(
        "script_validator", HERMES / "scripts/validate-profile-skills.py")
    validator = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(validator)
    return validator


def content_of(text):
    return " ".join(text.split())


def technic_shared():
    """The shared rules of the `script-production` technic, flattened."""
    text = SCRIPT_PRODUCTION.read_text()
    return content_of(text.split("\n## Shared rules\n", 1)[1].split("\n## By operation\n", 1)[0])


def technic_operation(verb):
    """One operation's rules of the `script-production` technic, flattened."""
    text = SCRIPT_PRODUCTION.read_text().split("\n## By operation\n", 1)[1]
    after = text.split(f"\n### {verb.capitalize()}\n", 1)[1]
    return content_of(after.split("\n### ", 1)[0])


@pytest.mark.parametrize("kind", KINDS)
def test_script_workflow_is_listed_and_holds_the_script_operations(kind):
    validator = load_validator()
    assert validator.WRITER_WORKFLOW_DIRS[f"script-{kind}"] == f"script/{kind}"
    assert workflow_path(kind) == WRITER_SKILLS / validator.WRITER_WORKFLOW_DIRS[f"script-{kind}"] / "SKILL.md"
    text, _, _ = workflow_sections(kind)
    data = yaml.safe_load(text.split("---", 2)[1])
    assert data["name"] == f"script-{kind}"
    assert (data["version"], data["author"], data["license"]) == ("1.0.0", "CraftSamo", "MIT")
    assert data["metadata"]["hermes"]["category"] == "writing"
    assert data["metadata"]["hermes"]["tags"] == ["writing", "script", kind]
    assert "with the kernel's procedure for the operation" in content_of(data["description"])
    heading = text.split("\n# ", 1)[1].split("\n", 1)[0]
    intro = content_of(text.split(f"\n# {heading}\n", 1)[1].split(INPUTS_HEADING, 1)[0])
    assert "The kernel's Write, Edit and Analyze procedures apply" in intro
    assert "Apply the section for the current operation only." in intro
    block = content_of(text.split("<ReadBeforeWork>", 1)[1].split("</ReadBeforeWork>", 1)[0])
    assert "${HERMES_SKILL_DIR}/../../pipeline/SKILL.md" in block
    assert "A Client reading this workflow for briefing does not execute this procedure" in block


def test_script_workflows_share_one_inputs_section():
    inputs = {kind: workflow_sections(kind)[1] for kind in KINDS}
    assert inputs["narration"].strip()
    assert len(set(inputs.values())) == 1, [kind for kind, text in inputs.items() if text != inputs["narration"]]


def test_script_inputs_lead_each_operation_and_mark_the_required_fields():
    inputs = workflow_sections("narration")[1]
    assert "The format is this workflow." in content_of(inputs)
    assert [line for line in inputs.splitlines() if line.startswith("**")] == [
        "**Write**", "**Edit**", "**Analyze**"]
    _, write, edit, analyze = re.split(r"\*\*(?:Write|Edit|Analyze)\*\*", inputs)
    for field in ("audience", "purpose"):
        assert f"- `{field}` (required)" in write, field
    assert "(required)" not in edit and "(required)" not in analyze
    for field in ("producer_format", "source_story", "speakers", "duration", "unit_limits"):
        assert f"- `{field}`" in write, field
    for field in ("target_units", "producer_format", "speakers", "duration", "unit_limits"):
        assert f"- `{field}`" in edit, field
    for field in ("producer_format", "unit_limits", "timing_evidence"):
        assert f"- `{field}`" in analyze, field
    assert "format" not in [line.split("`")[1] for line in inputs.splitlines() if line.startswith("- `")]


@pytest.mark.parametrize("kind", KINDS)
def test_script_workflow_requires_the_production_technic(kind):
    path = workflow_path(kind)
    text = path.read_text()
    flat = content_of(text)
    assert 'skill_view(name="script-production")' in flat
    assert text.count(f"`{PRODUCTION_RECOVERY}`") == 2
    assert (path.parent / PRODUCTION_RECOVERY.removeprefix("${HERMES_SKILL_DIR}/")).resolve() == SCRIPT_PRODUCTION.resolve()
    block = content_of(text.split("<ReadBeforeWork>", 1)[1].split("</ReadBeforeWork>", 1)[0])
    assert "the `script-production` technic in the current context" in block
    assert "It holds what every script kind shares" in flat


def test_script_production_technic_is_a_technic_the_workflows_name():
    data = yaml.safe_load(SCRIPT_PRODUCTION.read_text().split("---", 2)[1])
    assert data["name"] == "script-production"
    assert data["metadata"]["hermes"]["category"] == "technic"
    assert (data["version"], data["author"], data["license"]) == ("1.0.0", "CraftSamo", "MIT")
    assert "never selected on its own" in content_of(data["description"])
    text = SCRIPT_PRODUCTION.read_text()
    assert [line for line in text.splitlines() if line.startswith("## ")] == ["## Shared rules", "## By operation"]
    assert [line for line in text.split("## By operation", 1)[1].splitlines() if line.startswith("### ")] == [
        "### Write", "### Edit", "### Analyze"]
    assert "<ReadBeforeWork>" not in text
    assert "references/" not in text


def test_kernel_holds_the_generic_script_boundaries():
    kernel = content(PIPELINE / "SKILL.md")
    assert "Run no legacy inspection, catalog, script or pass count" in kernel
    assert "The analysis is a report, not a new text" in kernel
    assert "never overwrite the source or edit a live, published or sent original." in kernel
    assert "Text changed after approval needs renewed approval of this version" in kernel
    assert "earlier rendering, timing or preview evidence is not verification of the revised words." in kernel


def test_write_separates_spoken_text_and_exports():
    flat = technic_shared()
    assert "the input file contains only intended words" in flat
    assert "no heading, speaker label, Markdown fence, stage direction or QA receipt" in flat
    assert "separate same-stem `.production.md`" in flat
    assert "checking equality with the master" in flat
    assert "A small plain narration needs no forced scene table" in flat
    assert "Fictional invention belongs only inside the agreed story freedom" in flat
    write = technic_operation("write")
    assert "verbatim words are separable from every instruction" in write
    assert "Raw spoken files contain only intended text" in write
    assert "No HTML-comment hiding assumption." in write


def test_edit_preserves_ids_and_invalidates_stale_evidence():
    shared = technic_shared()
    assert "never speak that marker or compact/reuse the IDs" in shared
    assert "old-to-new mapping accepted by the requester and consumer" in shared
    text = technic_operation("edit")
    assert "including untouched units" in text
    assert "no stale export may be delivered" in text
    assert "A changed approved script needs renewed approval" in text
    assert "dependent renders, audio and timing evidence are not automatically valid" in text
    assert "wording changes are not authorization to select a voice engine" in text.lower()


def test_analysis_is_a_report_not_new_production():
    text = technic_operation("analyze")
    assert "does not require a complete writing brief" in text
    assert "Description need not invent faults" in text
    assert "this report needs no new scenes, dialogue, speaker roster, raw speech file" in text
    assert "Original scripts, IDs and exports remain unchanged" in text
    assert "Do not create media or mutate timing files" in text
    assert "An analysis report is not a script part for synthesis or rendering." in text


def test_narration_does_not_treat_estimated_timing_as_performance():
    _, _, sections = workflow_sections("narration")
    for verb, section in sections.items():
        text = content_of(section).lower()
        assert "words" in text and "notes" in text, verb
        assert "timing" in text or "duration" in text, verb
        assert "synthesis" in text or "production" in text, verb
        assert "600" not in text, verb  # A consumer limit is not a universal script rule.
    assert "600" not in content_of(SCRIPT_PRODUCTION.read_text())


def test_assistant_commissions_raw_approved_words_not_the_analysis():
    path = entry("execute-creative") / "references/speech.md"
    text = content(path)
    assert "a write or an edit through Writer's `script-narration` workflow (or the script workflow for the kind)" in text
    assert "an analysis report is not a speech part" in text
    assert "approved raw spoken-text file, not a structured master" in text
    assert "go back to Writer, not local rewriting" in text
    assert "A request for sectioning is not an automatic take grant" in text


@pytest.mark.parametrize("kind", KINDS)
def test_script_sections_are_operation_specific(kind):
    _, _, sections = workflow_sections(kind)
    assert len(set(sections.values())) == 3


@pytest.mark.parametrize("kind", KINDS)
@pytest.mark.parametrize("verb", VERBS)
def test_script_sections_keep_their_opening_and_qa_line(kind, verb):
    section = workflow_sections(kind)[2][verb]
    opening, qa = SECTION_PINS[(kind, verb)]
    assert section.splitlines()[0] == opening
    assert next(line for line in section.splitlines() if line.startswith("QA:")) == qa


@pytest.mark.parametrize("kind", KINDS)
@pytest.mark.parametrize("verb", VERBS)
def test_script_section_craft_coverage(kind, verb):
    anchors = CRAFT_ANCHORS[kind]
    section = workflow_sections(kind)[2][verb]
    flat = content_of(section)
    assert len(section.splitlines()) <= 90
    for marker in (CRAFT_HEADING, "MATERIAL-COMPLETE", "Rationale:",
                   "Retain:", "Counterexample:", "QA:", "LOCAL adaptation"):
        assert marker in section, (kind, verb, marker)
    assert [line for line in section.splitlines() if line.startswith("### ")] == [CRAFT_HEADING, EXAMPLE_HEADING]
    example = section.split("### Worked Example", 1)[1].split("LOCAL adaptation", 1)[0]
    assert example.index("Supplied material:") < example.index("Creative-fiction allowance:")
    assert example.index("Creative-fiction allowance:") < example.index("```text")
    assert example.count("```text") == 1 and example.count("```") == 2
    assert "QA:" in example and "unverified" in example
    assert re.search(r"\bif\b", flat, re.IGNORECASE)
    for anchor in anchors:
        assert anchor.lower() in flat.lower(), (kind, verb, anchor)
    base = "https://github.com/coji/natural-japanese/blob/v1.5.0/skills/natural-japanese/references/"
    for source in ("writing-constitution.md", "genre-notes.md", "revision-guide.md"):
        assert f"]({base}{source})" in section
    if kind in {"narration", "storyboard", "slides"}:
        assert "https://www.w3.org/WAI/media/av/" in section
    if kind == "screenplay":
        assert "https://www.bbc.co.uk/writers/resources/tips-and-advice/writing-radio-drama" in section
    if verb == "write":
        assert "Draft" in example
    elif verb == "edit":
        assert "Original" in example and "Revised" in example and "no-op" in section
        assert "protected" in flat.lower() or "untouched" in flat.lower()
    else:
        for marker in ("Finding:", "Evidence:", "Consequence:", "unchanged"):
            assert marker in example, (kind, marker)
        assert "without replacement" in flat
        assert "Revised" not in example
