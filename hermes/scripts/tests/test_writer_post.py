"""Structural safeguards for the post family; behavioral trials remain separate."""

import importlib.util
from pathlib import Path
import re

import pytest
import hermes_yaml as yaml


HERMES = Path(__file__).resolve().parents[2]
WRITER_SKILLS = HERMES / "profiles/writer/skills"
PIPELINE = WRITER_SKILLS / "pipeline"
X_POST = WRITER_SKILLS / "writing/x/post/SKILL.md"
SHARED_HEADING = "## X posts and threads"
OPERATION_HEADINGS = {
    "write": "## Write (`write-post`)",
    "edit": "## Edit (`edit-post`)",
    "analyze": "## Analyze (`analyze-post`)",
}
NATURAL_JAPANESE = "https://github.com/coji/natural-japanese/blob/v1.5.0/skills/natural-japanese/references/"
ONS = "https://service-manual.ons.gov.uk/content/content-types/social-media"
# Clauses that only one or two of the original X references stated, or stated with
# another force: none of them may be lifted into the section every operation reads.
OPERATION_ONLY = (
    "composer", "logged-in", "selectively", "use [", "local adaptation", "weighted", "markdown",
    "plain text", "x article", "ordered", "emoji", "hashtag", "cta is", "qualif", "caveat",
    "understandable alone", "stand alone", "measure", "unverified", "worked example",
    "craft decisions", "```", "handles", "metrics", "no-op", "revised",
)


@pytest.mark.parametrize("verb", ["write", "edit", "analyze"])
def test_post_form_survives_discovery_window(verb):
    path = PIPELINE / "post" / verb / "SKILL.md"
    text = path.read_text()
    header = text.split("---", 2)[1]
    assert text.index("---", 3) + 3 < 4000
    data = yaml.safe_load(header)
    assert data["name"] == f"{verb}-post"
    meta = data["metadata"]["hermes"]
    assert meta["category"] == "writing"
    assert meta["output"]
    assert meta["form"]["platform"]["options"] == ["x", "instagram"]
    assert meta["form"]["humanizer"]["options"] == ["yes", "no"]
    assert meta["form"]["platform"]["workflows"] == {"x": "x-post"}
    assert (path.parent / "references/instagram.md").is_file()
    assert not (path.parent / "references/x.md").exists()
    assert not re.search(r"\buv run\b|scripts/lint\.py|scripts/outline\.py", text)
    for section in ("Procedure", "QA", "Report"):
        assert f"<{section}>" in text and f"</{section}>" in text


def leaf_dir(verb):
    return PIPELINE / "post" / verb


@pytest.mark.parametrize("verb", ["write", "edit", "analyze"])
def test_post_leaf_loads_x_through_the_workflow_and_keeps_instagram_local(verb):
    text = (leaf_dir(verb) / "SKILL.md").read_text()
    flat = flat_text(text)
    assert "](references/x.md)" not in text
    recovery = "${HERMES_SKILL_DIR}/../../../writing/x/post/SKILL.md"
    assert (
        "For `platform: x`, load the `x-post` workflow with `skill_view(name=\"x-post\")` "
        "and apply its shared section and this operation's section only. "
        "If `skill_view` returns unchanged without the earlier body, recover it with "
        f"`read_file` on `{recovery}`, following `next_offset`. "
        "For `platform: instagram`, read only [Instagram](references/instagram.md)."
    ) in flat
    assert text.count(recovery) == 1
    assert (leaf_dir(verb) / recovery.removeprefix("${HERMES_SKILL_DIR}/")).resolve() == X_POST.resolve()
    block = flat_text(text.split("<ReadBeforeWork>", 1)[1].split("</ReadBeforeWork>", 1)[0])
    assert "A Client reading a form, reference or workflow for briefing" in block
    assert "Read only the detail references or workflow selected below." in block


def test_post_family_is_routed_without_generic_fallback():
    kernel = (PIPELINE / "SKILL.md").read_text()
    for verb in ("write", "edit", "analyze"):
        assert f"](post/{verb}/SKILL.md)" in kernel
    assert (PIPELINE / "consult-writer/SKILL.md").is_file()
    assert "If no installed leaf fits, return the unsupported scope" in kernel


def test_post_policy_does_not_expand_tools_or_publish():
    config = yaml.safe_load((HERMES / "profiles/writer/config.example.yaml").read_text())
    assert "terminal" not in config["toolsets"]
    assert "a2a" not in config["toolsets"]
    source = (PIPELINE / "post/analyze/SKILL.md").read_text()
    assert "not revised post" in source
    assert "not as a" in source and "new post" in source
    assert "Never change the" in source and "source" in source


def test_marketer_review_never_stands_in_for_writer_acceptance():
    root = HERMES / "profiles/marketer/skills/pipeline"
    review = " ".join((root / "review/SKILL.md").read_text().split())
    content = " ".join((root / "review/references/content.md").read_text().split())
    assert "a clean review is not acceptance" in review
    assert "neither repairs the target" in review
    assert "the shared writing contract it applies to Writer's work is not repeated here" in content
    assert "Do not score prose craft, shorten, strengthen, add urgency or run a humanizer" in content


@pytest.mark.parametrize("verb", ["write", "edit", "analyze"])
def test_instagram_reference_craft_coverage(verb):
    path = PIPELINE / "post" / verb / "references/instagram.md"
    text = path.read_text()
    flat = " ".join(text.split())
    assert len(text.splitlines()) <= 90
    for marker in ("## Craft Decisions", "MATERIAL-COMPLETE", "Rationale:",
                   "Retain:", "Counterexample:", "QA:", "LOCAL adaptation"):
        assert marker in text, (path, marker)
    example = text.split("## Worked Example", 1)[1].split("LOCAL adaptation", 1)[0]
    assert example.index("Supplied material:") < example.index("Creative-fiction allowance:")
    assert example.index("Creative-fiction allowance:") < example.index("```text")
    assert example.count("```text") == 1 and example.count("```") == 2
    assert "QA:" in example and "unverified" in example
    assert re.search(r"\bif\b", flat, re.IGNORECASE)
    for anchor in ("C10", "I10", "Ground floor only", "alt", "fictional inspection record"):
        assert anchor.lower() in flat.lower(), (path, anchor)
    for source in ("writing-constitution.md", "genre-notes.md", "revision-guide.md"):
        assert f"]({NATURAL_JAPANESE}{source})" in text
    assert ONS in text
    assert "https://www.w3.org/WAI/tutorials/images/informative/" in text
    assert "communications.gov.uk" not in text
    assert "growth promise" in flat and "unseen" in flat
    if verb == "write":
        assert "Draft" in example
    elif verb == "edit":
        assert "Original" in example and "Revised" in example and "no-op" in text
        assert "protected" in example and "unchanged" in example
    else:
        for marker in ("Finding:", "Evidence:", "Consequence:", "unchanged"):
            assert marker in example, (path, marker)
        assert "without replacement" in flat
        assert "Revised" not in example


def test_instagram_destination_table_and_documentary_check_survive():
    text = (PIPELINE / "post/write/references/instagram.md").read_text()
    assert "Documentary check: 2026-09-08. No logged-in composer test was performed." in text
    assert "| Expression | Draft representation |" in text
    assert "Markdown" in text
    assert "Universal clickability is unverified" in text
    assert "https://www.facebook.com/help/instagram/442418472487929" in text


def x_sections():
    """The workflow text, its shared section and one section per operation, split at the `## ` headings."""
    text = X_POST.read_text()
    headings = [SHARED_HEADING, *OPERATION_HEADINGS.values()]
    starts = [text.index(f"\n{heading}\n") + 1 for heading in headings]
    assert starts == sorted(starts)
    ends = [*starts[1:], len(text)]
    parts = {heading: text[start:end] for heading, start, end in zip(headings, starts, ends)}
    assert [line for line in text.splitlines() if line.startswith("## ")] == headings
    return text, parts[SHARED_HEADING], {verb: parts[heading] for verb, heading in OPERATION_HEADINGS.items()}


def flat_text(text):
    return " ".join(text.split())


def test_x_workflow_is_listed_and_names_the_post_leaves():
    spec = importlib.util.spec_from_file_location(
        "post_validator", HERMES / "scripts/validate-profile-skills.py")
    validator = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(validator)
    assert validator.WRITER_WORKFLOW_DIRS == {"x-post": "writing/x/post"}
    assert X_POST == WRITER_SKILLS / validator.WRITER_WORKFLOW_DIRS["x-post"] / "SKILL.md"
    text, _, _ = x_sections()
    data = yaml.safe_load(text.split("---", 2)[1])
    assert data["name"] == "x-post"
    assert data["description"].startswith("X post or thread:")
    assert "Not X Articles or Instagram captions" in flat_text(data["description"])
    assert (data["version"], data["author"], data["license"]) == ("1.0.0", "CraftSamo", "MIT")
    assert data["metadata"]["hermes"]["category"] == "writing"
    assert data["metadata"]["hermes"]["tags"] == ["writing", "x", "post"]
    for verb in OPERATION_HEADINGS:
        assert f"`{verb}-post`" in text
    intro = flat_text(text.split("# X post", 1)[1].split(SHARED_HEADING, 1)[0])
    assert 'Apply "X posts and threads" and the section for the current operation only.' in intro
    block = flat_text(text.split("<ReadBeforeWork>", 1)[1].split("</ReadBeforeWork>", 1)[0])
    assert "${HERMES_SKILL_DIR}/../../../pipeline/SKILL.md" in block
    assert "A Client reading a form, reference or workflow for briefing" in block


def test_x_shared_section_holds_only_what_all_three_originals_state_alike():
    _, shared, _ = x_sections()
    flat = flat_text(shared)
    allowed = [
        SHARED_HEADING,
        "Documentary check: 2026-09-08.",
        "Official references:",
        "- https://help.x.com/en/using-x/how-to-post",
        "- https://help.x.com/en/using-x/create-a-thread",
        f"[ONS social media]({ONS}) supports standalone posts and main/context thread roles, "
        "not current limits or mandatory CTAs/counts.",
        "No conclusion-first template or personal anecdote is imported.",
        "Japanese review follows the `writing-tools:japanese-writing` workflow.",
    ]
    assert flat == flat_text("\n".join(allowed))
    for phrase in OPERATION_ONLY:
        assert phrase not in flat.lower(), phrase
    assert "articles" not in flat and "Instagram" not in flat


def test_x_operation_sections_keep_the_example_structure():
    _, _, sections = x_sections()
    for verb, section in sections.items():
        flat = flat_text(section)
        assert "### Craft decisions" in section, verb
        example = section.split("### Worked example", 1)[1].split("LOCAL adaptation", 1)[0]
        assert "MATERIAL-COMPLETE" in example.splitlines()[0]
        for marker in ("Supplied material:", "Creative-fiction allowance:", "Rationale:",
                       "Retain:", "Counterexample:", "QA:"):
            assert marker in example, (verb, marker)
        assert example.index("Supplied material:") < example.index("Creative-fiction allowance:")
        assert example.index("Creative-fiction allowance:") < example.index("```text")
        assert example.count("```text") == 1 and example.count("```") == 2
        assert "unverified" in example and "P10" in example and "P20" in example
        assert re.search(r"\bif\b", flat, re.IGNORECASE)
        for anchor in ("West shuttle", "trial", "standalone", "subject", "qualifier"):
            assert anchor.lower() in flat.lower(), (verb, anchor)
        assert "LOCAL adaptation; upstream has no specialized" in flat
        for source in ("writing-constitution.md", "genre-notes.md", "revision-guide.md"):
            assert f"]({NATURAL_JAPANESE}{source})" in section, (verb, source)
        assert "Official references" not in section and ONS not in section


def test_x_write_section_keeps_write_wording_and_force():
    _, _, sections = x_sections()
    section = sections["write"]
    flat = flat_text(section)
    assert "Draft" in section.split("### Worked example", 1)[1]
    assert "No logged-in composer test was performed." in flat
    assert "| Body and line breaks | Plain text |" in flat
    assert "| Thread | Ordered, individually identifiable post bodies |" in flat
    assert "| X Article | A different rich-text editor; not a long post or thread |" in flat
    for row in ("Lists", "Links", "Emphasis, headings, code, tables", "Media"):
        assert f"| {row} |" in section, row
    assert "do not emit `[label](URL)` as native formatting" in flat
    assert "Preserve uncertainty and qualifications when splitting a claim across posts; do not put " \
           "the qualification only in a later post if the earlier one becomes misleading." in flat
    assert "Long-post eligibility, media limits and weighted character counting depend on the " \
           "publishing surface/account." in flat
    assert "Do not hard-code remembered limits or assume a plain character count models URL handling." in flat
    assert "The publishing owner checks actual fit; an unverified limit is not an invitation to post a test." in flat
    assert "https://help.x.com/en/using-x/articles" in section
    assert "Make each unit understandable alone: include its essential subject and claim qualifier" in flat
    assert "Use an action/destination only when requested; no mandatory hashtag or CTA." in flat
    assert "Core information must remain textual, not depend on emoji or color alone." in flat
    assert "Do not force a hook, sales pitch or CTA on a factual update." in flat
    assert "upstream has no specialized X-post guide. Selectively use" in flat
    assert "for supplied voice and selective changes." in flat
    assert "applying this to meaningful emoji is a local adaptation" in flat
    assert "Original" not in section and "Revised" not in section and "Finding:" not in section


def test_x_edit_section_keeps_edit_wording_and_force():
    _, _, sections = x_sections()
    section = sections["edit"]
    flat = flat_text(section)
    example = section.split("### Worked example", 1)[1]
    assert "Original" in example and "Revised" in example and "no-op" in example
    assert "protected" in example and "unchanged" in example
    assert "old/new ID mapping" in flat
    assert "A request to shorten post 2 does not authorize changes to post 1" in flat
    assert "Do not move a caveat to a later post if the first post becomes misleading on its own." in flat
    assert "Retain actual handles and URLs unless a replacement was requested." in flat
    assert "Treat bodies as plain text, not Markdown rendered by a browser." in flat
    assert "Current long-post permissions and weighted limits belong to the publishing surface; " \
           "measure with an available reliable method or leave fit unverified." in flat
    assert "Editing a draft never updates a live post or carries over its Publish approval." in flat
    assert "The documentary check is not a composer test." in flat
    assert "logged-in" not in flat
    assert "When shortening a named post, preserve enough subject and qualification" in flat
    assert "relocate the caveat to a later reply to save characters" in flat
    assert "A no-op is valid when the post already works; neither hashtag nor CTA is a mandatory " \
           "improvement." in flat
    assert "Keep core information in text, not exclusively in emoji or image color." in flat
    assert "upstream has no specialized X-post-edit guide. Use" in flat
    assert "Selectively" not in section
    assert "for selective changes and supplied voice" in flat
    assert "selective judgment" not in flat
    assert "Make each unit understandable alone" not in flat


def test_x_analyze_section_keeps_analyze_wording_and_force():
    _, _, sections = x_sections()
    section = sections["analyze"]
    flat = flat_text(section)
    example = section.split("### Worked example", 1)[1]
    for marker in ("Finding:", "Evidence:", "Consequence:", "unchanged"):
        assert marker in example, marker
    assert "Revised" not in example
    assert "For a thread, quote post IDs and inspect its actual order." in flat
    assert "claims retain qualifications when individual posts are read alone" in flat
    assert "without requiring a sales hook or CTA" in flat
    assert "A long post is not an X Article. Account features and limits are not inferable from text alone." in flat
    assert "can establish only the visible content" in flat
    assert "supplied metrics need their time window and definitions" in flat
    assert "do not collect metrics or publish a test under this analysis request" in flat
    assert "inspect the essential subject and qualifier when read alone" in flat
    assert "quote what was lost and the evidence needed to recover it" in flat
    assert "A missing hashtag or CTA is not a defect unless required by the brief." in flat
    assert "Check core text without relying on emoji." in flat
    assert "Give findings without replacement bodies" in flat
    assert "separate from textual clarity evidence" in flat
    assert "Do not generate a corrected thread or infer audience reaction." in flat
    assert "upstream has no specialized X-post-analysis guide. Use" in flat
    assert "Selectively" not in section
    assert "for selective judgment and supplied voice" in flat
    assert "selective changes" not in flat
    for clause in ("composer", "Markdown", "weighted", "caveat", "later post", "color",
                   "Make each unit understandable alone", "mandatory"):
        assert clause not in flat, clause
