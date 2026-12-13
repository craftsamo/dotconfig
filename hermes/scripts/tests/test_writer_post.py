"""Structural safeguards for the X post workflow; behavioral trials remain separate."""

import importlib.util
from pathlib import Path
import re

import pytest
import hermes_yaml as yaml


HERMES = Path(__file__).resolve().parents[2]
WRITER_SKILLS = HERMES / "profiles/writer/skills"
PIPELINE = WRITER_SKILLS / "pipeline"
X_POST = WRITER_SKILLS / "x/post/SKILL.md"
INPUTS_HEADING = "## Inputs"
SHARED_HEADING = "## X posts and threads"
OPERATION_HEADINGS = {
    "write": "## Write",
    "edit": "## Edit",
    "analyze": "## Analyze",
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


def x_sections():
    """The workflow text, its inputs, its shared section and one section per operation, split at the `## ` headings."""
    text = X_POST.read_text()
    headings = [INPUTS_HEADING, SHARED_HEADING, *OPERATION_HEADINGS.values()]
    starts = [text.index(f"\n{heading}\n") + 1 for heading in headings]
    assert starts == sorted(starts)
    ends = [*starts[1:], len(text)]
    parts = {heading: text[start:end] for heading, start, end in zip(headings, starts, ends)}
    assert [line for line in text.splitlines() if line.startswith("## ")] == headings
    return (
        text,
        parts[INPUTS_HEADING],
        parts[SHARED_HEADING],
        {verb: parts[heading] for verb, heading in OPERATION_HEADINGS.items()},
    )


def split_rules(verb, section):
    """An operation's craft text and its trailing `Post <verb> rules:` block."""
    marker = f"\nPost {verb} rules:\n"
    assert section.count(marker) == 1, verb
    craft, rules = section.split(marker)
    return craft, rules


def x_craft():
    """The operation sections without their rules block: what the former X references held."""
    return {verb: split_rules(verb, section)[0] for verb, section in x_sections()[3].items()}


def x_rules():
    return {verb: split_rules(verb, section)[1] for verb, section in x_sections()[3].items()}


def flat_text(text):
    return " ".join(text.split())


def test_post_policy_does_not_expand_tools_or_publish():
    config = yaml.safe_load((HERMES / "profiles/writer/config.example.yaml").read_text())
    assert "terminal" not in config["toolsets"]
    assert "a2a" not in config["toolsets"]
    analyze = flat_text(x_sections()[3]["analyze"])
    assert "Return the analysis, not revised post bodies." in analyze
    assert "a corrected draft requires a separately requested edit" in analyze
    assert "Never collect live metrics, run a test post or publish anything." in analyze
    kernel = flat_text((PIPELINE / "SKILL.md").read_text())
    assert "The analysis is a report, not a new text" in kernel
    assert "The source and its companion files stay unchanged." in kernel
    assert "Never collect live metrics, run tests or publish anything." in kernel


def test_marketer_review_never_stands_in_for_writer_acceptance():
    skills = HERMES / "profiles/marketer/skills"
    kernel = (skills / "pipeline/SKILL.md").read_text()
    review = " ".join(re.search(r"<Review>(.*?)</Review>", kernel, re.S).group(1).split())
    content = " ".join((skills / "review/content/SKILL.md").read_text().split())
    assert "a clean review is not acceptance" in review
    assert "neither repairs the target" in review
    assert "the shared writing contract it applies to Writer's work is not repeated here" in content
    assert "Do not score prose craft, shorten, strengthen, add urgency or run a humanizer" in content


def test_marketer_advises_on_copy_without_writing_or_accepting_it():
    marketer = HERMES / "profiles/marketer"
    review = flat_text((marketer / "skills/review/content/SKILL.md").read_text())
    assert "Do not score prose craft, shorten, strengthen, add urgency or run a humanizer" in review
    assert "let the client return it to the producer" in review
    assert "PASONA" not in review
    config = yaml.safe_load((marketer / "config.example.yaml").read_text())
    prompt = flat_text(config["agent"]["system_prompt"])
    assert "never a replacement manuscript" in prompt
    assert "references/acceptance/index.md" not in prompt
    assert "writer/skills/pipeline" not in str(config["skills"]["external_dirs"])
    kernel = flat_text((marketer / "skills/pipeline/SKILL.md").read_text())
    assert "Writer authors X post, article and script text through its workflows and Creator makes media" in kernel
    assert "both commissioned and accepted by the client; the client writes copy itself" in kernel
    assert "never a substitute public manuscript" in kernel
    assert "legacy copy craft" not in kernel


def test_x_workflow_is_listed_and_holds_the_post_operations():
    spec = importlib.util.spec_from_file_location(
        "post_validator", HERMES / "scripts/validate-profile-skills.py")
    validator = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(validator)
    assert validator.WRITER_WORKFLOW_DIRS["x-post"] == "x/post"
    assert X_POST == WRITER_SKILLS / validator.WRITER_WORKFLOW_DIRS["x-post"] / "SKILL.md"
    text, _, _, _ = x_sections()
    data = yaml.safe_load(text.split("---", 2)[1])
    assert data["name"] == "x-post"
    assert data["description"].startswith("X post or thread:")
    assert "Not X Articles or Instagram captions" in flat_text(data["description"])
    assert (data["version"], data["author"], data["license"]) == ("2.0.0", "CraftSamo", "MIT")
    assert data["metadata"]["hermes"]["category"] == "writing"
    assert data["metadata"]["hermes"]["tags"] == ["writing", "x", "post"]
    intro = flat_text(text.split("# X post", 1)[1].split(INPUTS_HEADING, 1)[0])
    assert "The kernel's Write, Edit and Analyze procedures apply" in intro
    assert 'Apply "X posts and threads" and the section for the current operation only.' in intro
    block = flat_text(text.split("<ReadBeforeWork>", 1)[1].split("</ReadBeforeWork>", 1)[0])
    assert "${HERMES_SKILL_DIR}/../../pipeline/SKILL.md" in block
    assert "A Client reading this workflow for briefing does not execute this procedure" in block


def test_x_inputs_lead_each_operation_and_mark_the_required_fields():
    _, inputs, _, _ = x_sections()
    leads = [line for line in inputs.splitlines() if line.startswith("**")]
    assert leads == ["**Write**", "**Edit**", "**Analyze**"]
    write, edit, analyze = (part.split("\n", 1)[1] for part in inputs.split("\n**")[1:])
    for field in ("message", "audience", "format"):
        assert f"- `{field}` (required)" in write, field
    assert "(required)" not in edit and "(required)" not in analyze
    for field in ("post_ids", "media", "mentions", "hashtags"):
        assert f"- `{field}`" in edit, field
    for field in ("focus", "context", "format", "media"):
        assert f"- `{field}`" in analyze, field
    assert "Instagram" not in inputs and "platform" not in inputs


def test_x_shared_section_holds_only_what_all_three_originals_state_alike():
    _, _, shared, _ = x_sections()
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
    for verb, section in x_craft().items():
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
    section = x_craft()["write"]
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
    section = x_craft()["edit"]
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
    section = x_craft()["analyze"]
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


# What the former post leaves held, as each operation's closing rules block.
POST_RULES_ANCHORS = {
    "write": (
        "For a thread, assign stable post IDs and preserve the intended order.",
        "A thread consists of separate X posts.",
        "Use supplied handles; propose hashtags only if requested, without padding",
        "Distinguish inspected media from a supplied description; never claim to have seen unavailable material.",
        "A missing required asset remains needs-media; do not remove its marker to pretend completion.",
        "Check: plain-text bodies contain no unintended Markdown formatting or production markers.",
        "A text draft may be delivered with those gaps explicitly open; it is not an accepted post.",
        "Report: whether the draft is a single post or a thread;",
        "obtains exact remote-save consent before service-side draft entry.",
    ),
    "edit": (
        "Identify the changed post IDs and the protected text, claims, IDs, order and media.",
        "Re-read the whole thread in context, not only the altered sentence.",
        "report the ID mapping rather than silently renumbering everything.",
        "Unrequested posts remain unchanged.",
        "Do not describe unseen material as observed, or imply the media was edited by this text operation.",
        "Otherwise unverified; no platform-fit claim from an estimated count.",
        "State that no live post was changed.",
    ),
    "analyze": (
        "Anchor observations in exact wording, post IDs and the visible order.",
        "Tone does not prove how an audience reacted.",
        "Return the analysis, not revised post bodies.",
        "a corrected draft requires a separately requested edit.",
        "Never collect live metrics, run a test post or publish anything.",
        "Check: cite the post ID for each substantive finding.",
        "Report: no corrected post or publication is implied.",
    ),
}


@pytest.mark.parametrize("verb", OPERATION_HEADINGS)
def test_x_operation_ends_with_its_rules_block(verb):
    section = x_sections()[3][verb]
    _, rules = split_rules(verb, section)
    assert section.rstrip().endswith(rules.rstrip())
    items = [line for line in rules.splitlines() if line.startswith("- ")]
    assert items, verb
    flat = flat_text(rules)
    for anchor in POST_RULES_ANCHORS[verb]:
        assert anchor in flat, (verb, anchor)
    for other in OPERATION_HEADINGS:
        if other != verb:
            assert f"Post {other} rules:" not in section


def test_x_rules_blocks_stay_in_their_own_operations():
    rules = {verb: flat_text(block) for verb, block in x_rules().items()}
    assert "Report: no corrected post" not in rules["write"] + rules["edit"]
    assert "assign stable post IDs" not in rules["edit"] + rules["analyze"]
    assert "Re-read the whole thread" not in rules["write"] + rules["analyze"]
    for clause in ("Return the analysis", "Anchor observations"):
        assert clause not in rules["write"] + rules["edit"], clause
