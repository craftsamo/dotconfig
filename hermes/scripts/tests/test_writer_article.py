"""Article contract checks; source syntax is not a rendered-platform test."""

import importlib.util
import json
from pathlib import Path
import re

import pytest
import hermes_yaml as yaml


HERMES = Path(__file__).resolve().parents[2]
WRITER_SKILLS = HERMES / "profiles/writer/skills"
PIPELINE = WRITER_SKILLS / "pipeline"
ARTICLE_APPROACH = WRITER_SKILLS / "technic/article-approach"
ARTICLE_ASSETS = WRITER_SKILLS / "technic/article-assets"
X_ARTICLE = WRITER_SKILLS / "x/article/SKILL.md"
NOTE_ARTICLE = WRITER_SKILLS / "note/article/SKILL.md"
ZENN_ARTICLE = WRITER_SKILLS / "zenn/article/SKILL.md"
SUBSTACK_ARTICLE = WRITER_SKILLS / "substack/article/SKILL.md"
INPUTS_HEADING = "## Inputs"
SHARED_HEADING = "## X Articles"
NOTE_SHARED_HEADING = "## note articles"
ZENN_SHARED_HEADING = "## Zenn articles"
SUBSTACK_SHARED_HEADING = "## Substack posts"
OPERATION_HEADINGS = {
    "write": "## Write",
    "edit": "## Edit",
    "analyze": "## Analyze",
}
OFFICIAL_REFERENCE = "https://help.x.com/en/using-x/articles"
NOTE_OFFICIAL_REFERENCES = (
    "https://www.help-note.com/hc/ja/articles/360012426133",
    "https://www.help-note.com/hc/ja/articles/4410617032217",
)
ZENN_OFFICIAL_REFERENCE = "https://zenn.dev/zenn/articles/markdown-guide"
NATURAL_JAPANESE = "https://github.com/coji/natural-japanese/blob/v1.5.0/skills/natural-japanese/references/"
# Clauses that only some of the original X Article references stated, or stated with
# another force: none of them may be lifted into the section every operation reads.
OPERATION_ONLY = (
    "2026-10-01", "2026-09-08", "markdown", "toolbar", "editor", "thread", "long post", "table", "hook",
    "promotional", "no-op", "eligib", "subscription", "figure", "marker", "unverified", "example",
    "retain", "qa evidence", "local adaptation", "locally authored", "standalone", "caveat",
)
# The two technics every article workflow names, and where each recovers from.
ARTICLE_TECHNICS = {
    "article-approach": ARTICLE_APPROACH,
    "article-assets": ARTICLE_ASSETS,
}
APPROACHES = ("explanation", "tutorial", "experience", "comparison")
# What the former article leaves held, as each operation's closing rules block all four workflows share.
ARTICLE_RULES_ANCHORS = {
    "write": (
        "Write the article so the title/opening promise is supported by the body.",
        "do not require every article to start with a conclusion or end with a CTA.",
        "writing code snippets does not prove they were executed.",
        "Missing assets under `supplied-only` (the default) require a decision;",
        "Never generate, capture or upload media.",
        "Do not claim a Markdown source file was imported, previewed or published.",
        "Check: every insertion marker resolves to a uniquely identified production note.",
        "Never hide notes in HTML comments or silently discard unresolved requirements.",
        "Claim no publication, working embed, live preview or asset-generation result.",
    ),
    "edit": (
        "Select the edit scope from the request:",
        "is a `Q<n>:` question, not a silent pick.",
        "A bounded proofreading or wording pass on an existing article needs no new outline, tone or reader research.",
        "Quotations, code, URLs, identifiers, asset markers and any `must_keep` content stay unchanged",
        "is flagged, not silently corrected by inference.",
        "Line breaks, blank lines, indentation and a trailing newline are the source's existing form",
        "Finding no qualifying errors is a legitimate no-op:",
        "never report an identical copy you did not verify, and a retyped article is not a copy.",
        "the delivered text and any new-path output remain byte-identical to the source, layout included",
        "Check: unrequested layout changes count as edits:",
        "include a short before/after and reason for corrections",
        "Do not imply a live edit, successful preview, media creation or publication.",
    ),
    "analyze": (
        "Describe voice without inventing author identity, experience or intent.",
        "When the question or `focus` requests proofreading",
        "Distinguish a definite error from an uncertain issue or an optional style suggestion;",
        "This report never edits the source and delivers no replacement article;",
        "as independently verified fact, and no finding is fabricated to fill out the requested depth.",
        "Do not access live analytics or execute code from the article.",
        "Check: original text and production notes are unchanged.",
        "Do not pretend to have inspected absent media.",
    ),
}
# The technic references, with the concepts each must keep. Each holds a local, evidence-oriented craft.
ARTICLE_CRAFT_CASES = [
    (ARTICLE_APPROACH, "explanation", ("function before the term", "copy may be out of date")),
    (ARTICLE_APPROACH, "tutorial", ("precondition before the action", "no supplied recovery")),
    (ARTICLE_APPROACH, "experience", ("participant's interpretation", "need not be conclusion-first")),
    (ARTICLE_APPROACH, "comparison", ("same axes for every option", "On the same 100-file workload")),
    (ARTICLE_ASSETS, "write", ("supplied file only", "caption", "alt text", "State: needs-assets")),
    (ARTICLE_ASSETS, "edit", ("State: needs-assets", "caption", "alt text", "no-op")),
    (ARTICLE_ASSETS, "analyze", ("Source: not supplied", "alt text", "no replacement article")),
]
# The former X Article, note and Zenn references are the operation sections of their workflows.
ARTICLE_WORKFLOW_CRAFT_CASES = [
    ("x-article", "write", ("compact standalone context", "promotional hook is not")),
    ("x-article", "edit", ("standalone section context", "title promise", "no-op")),
    ("x-article", "analyze", ("standalone context", "title promise", "no replacement article")),
    ("note-article", "write", ("epistemic strength", "source draft", "section pacing")),
    ("note-article", "edit", ("epistemic strength", "story pacing", "byte-identical no-op")),
    ("note-article", "analyze", ("epistemic strength", "section pacing", "no replacement article")),
    ("zenn-article", "write", ("which expression supports which claim", "valid supplied Markdown")),
    ("zenn-article", "edit", ("code/claim relationship", "valid supplied Markdown", "no-op")),
    ("zenn-article", "analyze", ("code/claim relationship", "Reader impact", "without editing code")),
]


def flat_text(text):
    return " ".join(text.split())


def workflow_parts(path, shared_heading):
    """The workflow text, its inputs, its shared section and one full section per operation, split at the
    `## ` headings."""
    text = path.read_text()
    headings = [INPUTS_HEADING, shared_heading, *OPERATION_HEADINGS.values()]
    starts = [text.index(f"\n{heading}\n") + 1 for heading in headings]
    assert starts == sorted(starts)
    ends = [*starts[1:], len(text)]
    parts = {heading: text[start:end] for heading, start, end in zip(headings, starts, ends)}
    assert [line for line in text.splitlines() if line.startswith("## ")] == headings
    return (
        text,
        parts[INPUTS_HEADING],
        parts[shared_heading],
        {verb: parts[heading] for verb, heading in OPERATION_HEADINGS.items()},
    )


def split_rules(verb, section):
    """An operation's craft text and its closing `Article <verb> rules:` block."""
    marker = f"\nArticle {verb} rules:\n"
    assert section.count(marker) == 1, verb
    craft, rules = section.split(marker)
    return craft, rules


def workflow_sections(path, shared_heading):
    """The workflow text, its shared section and one section per operation without its rules block:
    what the former platform references held."""
    text, _, shared, sections = workflow_parts(path, shared_heading)
    return text, shared, {verb: split_rules(verb, section)[0] for verb, section in sections.items()}


def x_article_sections():
    return workflow_sections(X_ARTICLE, SHARED_HEADING)


def note_article_sections():
    return workflow_sections(NOTE_ARTICLE, NOTE_SHARED_HEADING)


def zenn_article_sections():
    return workflow_sections(ZENN_ARTICLE, ZENN_SHARED_HEADING)


def substack_article_sections():
    return workflow_sections(SUBSTACK_ARTICLE, SUBSTACK_SHARED_HEADING)


ARTICLE_WORKFLOWS = {
    "x-article": (X_ARTICLE, SHARED_HEADING),
    "note-article": (NOTE_ARTICLE, NOTE_SHARED_HEADING),
    "zenn-article": (ZENN_ARTICLE, ZENN_SHARED_HEADING),
    "substack-article": (SUBSTACK_ARTICLE, SUBSTACK_SHARED_HEADING),
}
ARTICLE_WORKFLOW_SECTIONS = {
    "x-article": x_article_sections,
    "note-article": note_article_sections,
    "zenn-article": zenn_article_sections,
}


def operation_inputs(inputs):
    """The text under each `**Write**`, `**Edit**` and `**Analyze**` lead-in of an Inputs section."""
    leads = [line for line in inputs.splitlines() if line.startswith("**")]
    assert leads == ["**Write**", "**Edit**", "**Analyze**"]
    _, write, edit, analyze = re.split(r"\*\*(?:Write|Edit|Analyze)\*\*", inputs)
    return {"write": write, "edit": edit, "analyze": analyze}


@pytest.mark.parametrize("verb", OPERATION_HEADINGS)
def test_article_rules_block_is_the_same_in_all_four_workflows(verb):
    rules = {}
    for name, (path, shared_heading) in ARTICLE_WORKFLOWS.items():
        section = workflow_parts(path, shared_heading)[3][verb]
        rules[name] = split_rules(verb, section)[1]
        assert section.endswith(rules[name]), name
        assert [line for line in rules[name].splitlines() if line.startswith("#")] == [], name
    assert rules["x-article"].strip()
    assert len(set(rules.values())) == 1, {name: len(block) for name, block in rules.items()}


@pytest.mark.parametrize("verb", OPERATION_HEADINGS)
def test_article_rules_keep_scope_protection_and_the_no_publication_boundary(verb):
    section = workflow_parts(X_ARTICLE, SHARED_HEADING)[3][verb]
    rules = flat_text(split_rules(verb, section)[1])
    for anchor in ARTICLE_RULES_ANCHORS[verb]:
        assert anchor in rules, (verb, anchor)


def test_article_rules_blocks_are_operation_specific():
    sections = workflow_parts(X_ARTICLE, SHARED_HEADING)[3]
    assert len({split_rules(verb, section)[1] for verb, section in sections.items()}) == 3


def test_article_edit_scope_and_analyze_focus_name_proofreading_in_the_inputs():
    kernel = flat_text((PIPELINE / "SKILL.md").read_text())
    assert "`scope`: `wording` by default; `structure` or `rewrite` only when explicitly authorized." in kernel
    for name, (path, shared_heading) in ARTICLE_WORKFLOWS.items():
        by_verb = operation_inputs(workflow_parts(path, shared_heading)[1])
        edit = flat_text(by_verb["edit"])
        assert "`scope`: also `proofread`, only when proofreading is actually requested;" in edit, name
        assert "the default is `wording`" in edit, name
        assert "proofreading" in flat_text(by_verb["analyze"]), name


@pytest.mark.parametrize("name", ARTICLE_WORKFLOWS)
def test_article_inputs_lead_each_operation_and_mark_the_required_fields(name):
    path, shared_heading = ARTICLE_WORKFLOWS[name]
    by_verb = operation_inputs(workflow_parts(path, shared_heading)[1])
    for field in ("topic", "reader", "purpose"):
        assert f"- `{field}` (required)" in by_verb["write"], (name, field)
    assert "(required)" not in by_verb["edit"] and "(required)" not in by_verb["analyze"]
    assert "`approach`: `explanation`, `tutorial`, `experience` or `comparison`" in flat_text(by_verb["write"])
    for field in ("changes", "scope", "approved_outline", "production_notes", "assets", "must_keep"):
        assert f"- `{field}`" in by_verb["edit"], (name, field)
    for field in ("focus", "production_notes", "assets"):
        assert f"- `{field}`" in by_verb["analyze"], (name, field)


@pytest.mark.parametrize("name", ARTICLE_WORKFLOWS)
def test_article_workflows_name_both_technics_and_their_recovery_paths(name):
    path, _ = ARTICLE_WORKFLOWS[name]
    text = path.read_text()
    flat = flat_text(text)
    for technic, directory in ARTICLE_TECHNICS.items():
        assert f'`skill_view(name="{technic}")`' in flat, (name, technic)
        recovery = f"${{HERMES_SKILL_DIR}}/../../technic/{technic}/SKILL.md"
        assert text.count(f"`{recovery}`") == 1, (name, technic)
        assert (path.parent / recovery.removeprefix("${HERMES_SKILL_DIR}/")).resolve() == (directory / "SKILL.md").resolve()
    assert 'file_path="references/<approach>.md"' in flat
    assert 'file_path="references/<write|edit|analyze>.md"' in flat
    assert "this workflow wins" in flat


def test_article_technics_serve_every_approach_and_operation_without_leaf_references():
    approach = flat_text((ARTICLE_APPROACH / "SKILL.md").read_text())
    for name in APPROACHES:
        assert (ARTICLE_APPROACH / "references" / f"{name}.md").is_file()
        assert f'file_path="references/{name}.md"' in approach
    assets = flat_text((ARTICLE_ASSETS / "SKILL.md").read_text())
    for verb in OPERATION_HEADINGS:
        assert (ARTICLE_ASSETS / "references" / f"{verb}.md").is_file()
        assert f'file_path="references/{verb}.md"' in assets
    assert sorted(path.name for path in (ARTICLE_APPROACH / "references").iterdir()) == sorted(
        f"{name}.md" for name in APPROACHES)
    assert sorted(path.name for path in (ARTICLE_ASSETS / "references").iterdir()) == sorted(
        f"{verb}.md" for verb in OPERATION_HEADINGS)
    for technic in (ARTICLE_APPROACH, ARTICLE_ASSETS):
        data = yaml.safe_load((technic / "SKILL.md").read_text().split("---", 2)[1])
        assert data["name"] == technic.name
        assert data["metadata"]["hermes"]["category"] == "technic"
        assert (data["version"], data["author"], data["license"]) == ("1.0.0", "CraftSamo", "MIT")
        assert "never selected on its own" in flat_text(data["description"])


def test_asset_requirements_remain_separate_from_published_text():
    assets = flat_text((ARTICLE_ASSETS / "references/write.md").read_text())
    for kind in ("image", "embed", "table"):
        assert f"[[{kind}:id]]" in assets
    assert "<draft-stem>.production.md" in assets
    assert "not generation, capture, upload" in assets
    assert "never delete one merely" in assets
    assert "Text acceptance does not verify the final render" in assets


@pytest.mark.parametrize("verb", OPERATION_HEADINGS)
def test_production_record_contract_agrees_across_operations(verb):
    assets = (ARTICLE_ASSETS / "references" / f"{verb}.md").read_text()
    for field in ("ID", "Kind", "Placement", "Purpose", "Source", "Requirements", "State"):
        assert f"`{field}`" in assets
    for kind in ("image", "embed", "table"):
        assert f"[[{kind}:id]]" in assets
    assert f'file_path="references/{verb}.md"' in (ARTICLE_ASSETS / "SKILL.md").read_text()


def test_platform_input_models_are_not_conflated():
    zenn = zenn_article_sections()[2]["write"]
    note = flat_text(note_article_sections()[2]["write"])
    _, _, sections = x_article_sections()
    x = flat_text(sections["write"])
    assert "Input is Markdown source" in zenn
    assert "`note` tool's dialect" in note and "`check` action" in note
    assert "| Tables | No note form, and a table row is refused" in note
    assert "dedicated rich-text editor" in x
    assert "not a long post or a thread" in x
    assert "do not promise raw Markdown import" in x


def test_writer_checks_note_format_through_the_tool_only():
    config = yaml.safe_load((HERMES / "profiles/writer/config.example.yaml").read_text())
    assert "note-access" in config["plugins"]["enabled"] and "note_access" in config["toolsets"]
    for platform, names in config["platform_toolsets"].items():
        assert ("note_access" in names) == (platform in ("cli", "a2a")), platform
    for verb, section in note_article_sections()[2].items():
        assert "`check`" in flat_text(section), verb
    spec = importlib.util.spec_from_file_location("note_access_for_writer", HERMES / "plugins/social/note-access/__init__.py")
    plugin = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(plugin)
    assert plugin.PROFILES["writer"] == plugin.na.OFFLINE == ("check",)


def test_article_craft_cases_cover_every_technic_reference_and_the_workflow():
    expected = {directory / "references" / f"{reference}.md" for directory, reference, _ in ARTICLE_CRAFT_CASES}
    actual = {
        path
        for directory in (ARTICLE_APPROACH, ARTICLE_ASSETS)
        for path in (directory / "references").rglob("*.md")
    }
    assert len(expected) == len(ARTICLE_CRAFT_CASES) == 7
    assert actual == expected
    for workflow in ARTICLE_WORKFLOW_SECTIONS:
        assert [verb for name, verb, _ in ARTICLE_WORKFLOW_CRAFT_CASES if name == workflow] == list(OPERATION_HEADINGS)
    assert len(ARTICLE_CRAFT_CASES) + len(ARTICLE_WORKFLOW_CRAFT_CASES) == 16


@pytest.mark.parametrize("directory,reference,concepts", ARTICLE_CRAFT_CASES)
def test_article_technic_reference_has_local_evidence_oriented_craft(directory, reference, concepts):
    path = directory / "references" / f"{reference}.md"
    assert_evidence_oriented_craft(path.read_text(), concepts)


@pytest.mark.parametrize("workflow,verb,concepts", ARTICLE_WORKFLOW_CRAFT_CASES)
def test_article_workflow_section_has_local_evidence_oriented_craft(workflow, verb, concepts):
    _, _, sections = ARTICLE_WORKFLOW_SECTIONS[workflow]()
    assert_evidence_oriented_craft(sections[verb], concepts)


def assert_evidence_oriented_craft(source, concepts):
    text = " ".join(source.split())
    assert len(source.splitlines()) <= 90
    for marker in ("Locally authored example", "Retain:", "QA evidence:"):
        assert marker in text
    assert "Reason:" in text or "Finding:" in text
    assert "If " in text
    assert "Local adaptation of" in text
    assert "https://github.com/coji/natural-japanese/blob/v1.5.0/skills/natural-japanese/references/" in text
    for concept in concepts:
        assert concept in text
    for upstream_workflow in ("scripts/lint.py", "eval-rubric.md", "90 points", "92 points"):
        assert upstream_workflow not in text


def load_validator():
    spec = importlib.util.spec_from_file_location(
        "article_validator", HERMES / "scripts/validate-profile-skills.py")
    validator = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(validator)
    return validator


def test_x_article_workflow_is_listed_and_holds_the_article_operations():
    validator = load_validator()
    assert validator.WRITER_WORKFLOW_DIRS["x-article"] == "x/article"
    assert X_ARTICLE == WRITER_SKILLS / validator.WRITER_WORKFLOW_DIRS["x-article"] / "SKILL.md"
    text, _, _ = x_article_sections()
    data = yaml.safe_load(text.split("---", 2)[1])
    assert data["name"] == "x-article"
    assert data["description"].startswith("X Article:")
    assert "Not X posts or threads, note, Zenn, Substack or blog articles" in flat_text(data["description"])
    assert (data["version"], data["author"], data["license"]) == ("2.0.0", "CraftSamo", "MIT")
    assert data["metadata"]["hermes"]["category"] == "writing"
    assert data["metadata"]["hermes"]["tags"] == ["writing", "x", "article"]
    intro = flat_text(text.split("# X Article", 1)[1].split(INPUTS_HEADING, 1)[0])
    assert "The kernel's Write, Edit and Analyze procedures apply" in intro
    assert 'Apply "X Articles" and the section for the current operation only.' in intro
    assert "holds loading and recovery rules, not X Article craft" in intro
    block = flat_text(text.split("<ReadBeforeWork>", 1)[1].split("</ReadBeforeWork>", 1)[0])
    assert "${HERMES_SKILL_DIR}/../../pipeline/SKILL.md" in block
    assert "A Client reading this workflow for briefing does not execute this procedure" in block
    assert text.count(OFFICIAL_REFERENCE) == 1


def test_x_article_shared_section_holds_only_what_all_three_originals_state_alike():
    _, shared, _ = x_article_sections()
    flat = flat_text(shared)
    allowed = [SHARED_HEADING, f"Official reference: {OFFICIAL_REFERENCE}"]
    assert flat == flat_text("\n".join(allowed))
    for phrase in OPERATION_ONLY:
        assert phrase not in flat.lower(), phrase


# Each clause and the operations whose original reference stated it. A clause only one or
# two of them stated, or stated with another force, stays in its own sections.
OPERATION_ONLY_CLAUSES = (
    ("do not promise raw Markdown import", {"write", "edit"}),
    ("Do not drop a supported element because the voice is casual.", {"write"}),
    ("never drop a supported element because the voice is casual", {"edit"}),
    ("Subscription requirements can change", {"write"}),
    ("interleaves figures", {"write"}),
    ("needs-assets", {"write"}),
    ("Preserve the title, section structure and media/embed relationships", {"edit"}),
    ("Renaming the title or reorganizing sections requires the corresponding scope", {"edit"}),
    ("no-op", {"edit"}),
    ("Reader impact", {"analyze"}),
    ("A source draft does not prove Markdown import", {"analyze"}),
    ("A missing follow appeal is not a defect.", {"analyze"}),
    ("Do not add a follow appeal", {"edit"}),
    ("checked 2026-09-08", {"edit", "analyze"}),
    ("Editor controls observed 2026-10-01", {"write", "edit", "analyze"}),
    ("rendering of each", {"write", "edit", "analyze"}),
    ("keep headings, emphasis and links on the words they belong to", {"edit"}),
    ("Proofread scope leaves optional phrasing and layout untouched", {"edit"}),
    ("A saved copy can be older than the live page", {"write"}),
    ("where a table would serve is a fair finding", {"analyze"}),
)


@pytest.mark.parametrize("clause,verbs", OPERATION_ONLY_CLAUSES)
def test_x_article_operation_clauses_stay_in_their_own_sections(clause, verbs):
    _, shared, sections = x_article_sections()
    assert clause not in flat_text(shared)
    assert {verb for verb, section in sections.items() if clause in flat_text(section)} == verbs


def test_x_article_operation_sections_keep_the_example_structure():
    _, _, sections = x_article_sections()
    subsections = {
        "write": "### Deliver the Title's Promise",
        "edit": "### Tighten Context Without Expanding the Promise",
        "analyze": "### Inspect Promise and Standalone Context",
    }
    for verb, section in sections.items():
        flat = flat_text(section)
        assert [line for line in section.splitlines() if line.startswith("### ")] == [subsections[verb]], verb
        assert flat.count("Locally authored example") == 1 and "Retain:" in flat and "QA evidence:" in flat
        assert "Reason:" in flat or "Finding:" in flat
        assert "and the example are locally authored." in flat or "context choices and the example" in flat
        assert f"]({NATURAL_JAPANESE}writing-constitution.md)" in section, verb
        assert OFFICIAL_REFERENCE not in section and "Official reference" not in section


def test_x_article_write_section_keeps_write_wording_and_force():
    _, _, sections = x_article_sections()
    section = sections["write"]
    flat = flat_text(section)
    assert "An X Article uses the dedicated rich-text editor. It is not a long post or a thread; " \
           "do not promise raw Markdown import." in flat
    assert "The canonical source is Markdown, and each element is applied with the editor's own " \
           "control when the article is assembled." in flat
    assert "Editor controls observed 2026-10-01 (toolbar and the 挿入 menu; rendering of each was not " \
           "separately tested):" in flat
    assert "| Expression | Editor control | Source handling |" in flat
    assert "| Headings | 本文 style menu | `##` / `###` headings |" in flat
    assert "| Links | Toolbar | Markdown links on the words they belong to, not bare URL lines |" in flat
    assert "| Link preview card | 挿入 → リンクのプレビュー | A URL on its own line only when a card is " \
           "wanted; say so in the notes |" in flat
    assert "| Math | 挿入 → LaTeX | `$...$` / `$$...$$` only for a real formula |" in flat
    assert "| Images, GIFs | 挿入 → メディア / GIF画像 | `[[image:id]]` marker at the claim it supports, " \
           "with production notes |" in flat
    assert "| X post embed | 挿入 → ポスト | `[[embed:id]]` marker with the post URL in the notes |" in flat
    assert "| Emoji | Toolbar | Plain text; use only if the voice does |" in flat
    assert "| Image alt/caption, HTML/comments | Not observed | Record the desired content; assume no " \
           "hidden comments |" in flat
    assert section.count("\n| ") == 16
    assert "a comparison readers check goes in a table, a calculation can be a formula or code, a cited " \
           "source is a link." in flat
    assert "plan them as markers even when no asset exists yet, and report needs-assets." in flat
    assert "Keep the opening understandable outside the article's full context, but do not turn every " \
           "article into a promotional hook." in flat
    assert "do not split the draft into posts to fit an assumed limit. A request for a thread belongs to " \
           "the `x-post` workflow instead." in flat
    assert "Provide readable source plus any required editor operations, not a claim of uploaded rich text." in flat
    assert "Article eligibility and account-specific capabilities must be checked before publishing." in flat
    assert "neither this skill nor a successful source draft grants access or approval." in flat
    assert 'Title: "Why a saved page can show yesterday\'s information."' in flat
    assert "A promotional hook is not a required opening." in flat
    assert "A conclusion can stop at the supported implication without a follow, subscribe or purchase " \
           "appeal." in flat
    assert "Keep rich-text assembly and account access explicitly unverified." in flat
    assert "(informative openings, bounded endings)" in flat and "(paragraph orientation)" in flat
    assert f"]({NATURAL_JAPANESE}readability-principles.md)" in section
    assert "Before:" not in section and "Title quote:" not in section and "no-op" not in flat


def test_x_article_edit_section_keeps_edit_wording_and_force():
    _, _, sections = x_article_sections()
    section = sections["edit"]
    flat = flat_text(section)
    assert "Keep the source as an article, not a thread or long post. Preserve the title, section " \
           "structure and media/embed relationships unless changes are requested." in flat
    assert "Text edits do not alter a live X Article or carry publication approval forward." in flat
    assert "The dedicated editor is rich text; do not promise raw Markdown import." in flat
    assert "Editor controls observed 2026-10-01 (rendering of each not separately tested): the toolbar " \
           "has bold/italic/strikethrough, quote, bulleted and numbered lists and links; the 挿入 menu has " \
           "link preview, table, code, LaTeX, divider, media, GIF and post embed." in flat
    assert "record editor steps outside the body." in flat
    assert "When the edit scope covers structure or formatting, numbers or conditions readers compare " \
           "belong in a table; never drop a supported element because the voice is casual." in flat
    assert "Alt text and account eligibility stay unverified." in flat
    assert 'Documentary source: the official reference in "X Articles" (checked 2026-09-08) plus the ' \
           "editor observation above." in flat
    assert "If wording scope includes an opening that relies on a distant antecedent, restore compact " \
           "standalone section context from the source." in flat
    assert "an unclear title promise can be reported without silently changing protected wording." in flat
    assert "Do not turn a restrained opening into a mandatory promotional hook." in flat
    assert 'Before: "This explains why it still looks old."' in flat
    assert 'After: "Reusing the saved page explains why the displayed page can look old."' in flat
    assert 'Preserve "can" if the source allows other causes' in flat
    assert "Do not add a follow appeal, cut essential reasoning to post length, or manufacture a thread." in flat
    assert "Proofread scope leaves optional phrasing and layout untouched; a no-op is valid after " \
           "comparing the delivered bytes." in flat
    assert "Quotations, links and asset markers remain protected rather than becoming collateral edits " \
           "during shortening." in flat
    assert "Report any out-of-scope title/body mismatch as a finding, not an applied rewrite or a " \
           "predicted engagement gain. Source completion leaves editor work unverified." in flat
    assert "(useful openings without inflated certainty)" in flat and "(selective changes)" in flat
    assert f"]({NATURAL_JAPANESE}revision-guide.md)" in section
    assert "Subscription" not in flat and "interleaves" not in flat and "Title quote:" not in section
    assert "canonical source is Markdown" not in flat and "x-post" not in flat


def test_x_article_analyze_section_keeps_analyze_wording_and_force():
    _, _, sections = x_article_sections()
    section = sections["analyze"]
    flat = flat_text(section)
    assert "Assess a complete article rather than imposing single-post brevity or thread structure." in flat
    assert "engagement and conversion do not follow from wording alone." in flat
    assert "X Articles use a dedicated rich-text editor. A source draft does not prove Markdown import, " \
           "working media embeds or current account eligibility." in flat
    assert "Editor controls observed 2026-10-01 cover bold/italic/strikethrough, quote, lists and links " \
           "on the toolbar, and link preview, table, code, LaTeX, divider, media, GIF and post embed in " \
           "the 挿入 menu; rendering of each was not separately tested." in flat
    assert "A comparison readers must check that sits in prose where a table would serve is a fair " \
           "finding. The alt/caption workflow remains unverified." in flat
    assert "Keep text analysis separate from unperformed editor/visual checks." in flat
    assert "Do not publish a test or fetch account analytics under an article-analysis request." in flat
    assert 'Documentary source (checked 2026-09-08): the official reference in "X Articles".' in flat
    assert "do not require a promotional hook or assume the article needs conversion-oriented copy." in flat
    assert 'Title quote: "Make every page load instantly."' in flat
    assert "Reader impact: the expected outcome exceeds the explanation's support." in flat
    assert "A missing follow appeal is not a defect." in flat
    assert "do not recommend a thread solely because the source is long." in flat
    assert "Keep source and notes unchanged and deliver no replacement article;" in flat
    assert "source analysis establishes neither editor rendering nor account eligibility." in flat
    assert "(supported openings and conclusions)" in flat and "(paragraph orientation)" in flat
    assert f"]({NATURAL_JAPANESE}readability-principles.md)" in section
    assert "do not promise raw Markdown import" not in flat and "Subscription" not in flat
    assert "Before:" not in section and "never drop" not in flat and "Do not drop" not in flat
    assert "marker" not in flat and "no-op" not in flat


def test_note_article_workflow_is_listed_and_holds_the_article_operations():
    validator = load_validator()
    assert validator.WRITER_WORKFLOW_DIRS["note-article"] == "note/article"
    assert NOTE_ARTICLE == WRITER_SKILLS / validator.WRITER_WORKFLOW_DIRS["note-article"] / "SKILL.md"
    text, _, _ = note_article_sections()
    data = yaml.safe_load(text.split("---", 2)[1])
    assert data["name"] == "note-article"
    assert data["description"].startswith("note article:")
    assert "Not X Articles, Zenn, Substack or blog articles" in flat_text(data["description"])
    assert (data["version"], data["author"], data["license"]) == ("2.0.0", "CraftSamo", "MIT")
    assert data["metadata"]["hermes"]["category"] == "writing"
    assert data["metadata"]["hermes"]["tags"] == ["writing", "note", "article"]
    intro = flat_text(text.split("# note article", 1)[1].split(INPUTS_HEADING, 1)[0])
    assert "The kernel's Write, Edit and Analyze procedures apply" in intro
    assert 'Apply "note articles" and the section for the current operation only.' in intro
    assert "holds loading and recovery rules, not note article craft" in intro
    block = flat_text(text.split("<ReadBeforeWork>", 1)[1].split("</ReadBeforeWork>", 1)[0])
    assert "${HERMES_SKILL_DIR}/../../pipeline/SKILL.md" in block
    assert "A Client reading this workflow for briefing does not execute this procedure" in block
    for url in NOTE_OFFICIAL_REFERENCES:
        assert text.count(url) == 1


# Clauses that only some note operations stated, or stated with another force; the
# shared section holds only the official references.
NOTE_OPERATION_ONLY = (
    "2026-09-08", "note-block", "assets.st-note.com", "title", "no-op", "byte-identical", "reader impact",
    "epistemic strength", "retain", "qa evidence", "local adaptation", "locally authored", "example",
    "anecdote", "needs-assets", "editor", "`check`", "marker", "table",
)


def test_note_article_shared_section_holds_only_the_official_references():
    _, shared, _ = note_article_sections()
    flat = flat_text(shared)
    allowed = [NOTE_SHARED_HEADING, "Official references:", *(f"- {url}" for url in NOTE_OFFICIAL_REFERENCES)]
    assert flat == flat_text("\n".join(allowed))
    for phrase in NOTE_OPERATION_ONLY:
        assert phrase not in flat.lower(), phrase


NOTE_OPERATION_ONLY_CLAUSES = (
    ("the requester saves it, never Writer", {"write"}),
    ("The title is not part of the body", {"write"}),
    ("never a `#` title line", {"write"}),
    ("a relative path is read from ~/Workspaces", {"write"}),
    ("Embeds, files, sounds, a paid line", {"write"}),
    ("needs-assets", {"write"}),
    ("Run `check` on the delivered file", {"write"}),
    ("a passed check is a format verdict, not a page-render one", {"write"}),
    ("Do not add a personal anecdote", {"write"}),
    ("note-block:", {"edit"}),
    ("assets.st-note.com", {"edit"}),
    ("A request for a warmer voice does not authorize a new anecdote", {"edit"}),
    ("an existing table needs the requester's choice of a list or an image", {"edit"}),
    ("byte-identical", {"edit"}),
    ("no-op", {"edit"}),
    ("In proofread scope", {"edit"}),
    ("Run the `note` tool's `check` on the revised file", {"edit"}),
    ("not a presumed note genre", {"analyze"}),
    ("already note's stored form", {"analyze"}),
    ("Do not infer sincerity", {"analyze"}),
    ("Reader impact", {"analyze"}),
    ("the tool's `check` action is the evidence", {"analyze"}),
    ("A passed format check is not evidence of how the published page reads.", {"analyze"}),
    ("In description mode", {"analyze"}),
    ("checked 2026-09-08", {"edit", "analyze"}),
    ("epistemic strength", {"write", "edit", "analyze"}),
)


@pytest.mark.parametrize("clause,verbs", NOTE_OPERATION_ONLY_CLAUSES)
def test_note_article_operation_clauses_stay_in_their_own_sections(clause, verbs):
    _, shared, sections = note_article_sections()
    assert clause not in flat_text(shared)
    assert {verb for verb, section in sections.items() if clause in flat_text(section)} == verbs


def test_note_article_operation_sections_keep_the_example_structure():
    _, _, sections = note_article_sections()
    subsections = {
        "write": "### Give the Story Appropriate Space",
        "edit": "### Preserve the Voice While Clarifying",
        "analyze": "### Read Voice and Pacing as Evidence",
    }
    pointers = {
        "write": 'Sources: the official references in "note articles".',
        "edit": 'Documentary sources (checked 2026-09-08): the official references in "note articles".',
        "analyze": 'Documentary sources (checked 2026-09-08): the official references in "note articles".',
    }
    local_notes = {
        "write": "note pacing and the example are locally authored.",
        "edit": "note-specific handling and the example are local.",
        "analyze": "note assessment and the example are locally authored.",
    }
    second_sources = {"write": "revision-guide", "edit": "revision-guide", "analyze": "writing-constitution"}
    for verb, section in sections.items():
        flat = flat_text(section)
        assert [line for line in section.splitlines() if line.startswith("### ")] == [subsections[verb]], verb
        assert flat.count("Locally authored example") == 1 and "Retain:" in flat and "QA evidence:" in flat
        assert "Reason:" in flat or "Finding:" in flat
        assert pointers[verb] in flat and local_notes[verb] in flat
        assert f"]({NATURAL_JAPANESE}genre-notes.md)" in section, verb
        assert f"]({NATURAL_JAPANESE}{second_sources[verb]}.md)" in section, verb
        assert "Official reference" not in section
        assert not any(url in section for url in NOTE_OFFICIAL_REFERENCES)


def test_note_article_write_section_keeps_write_wording_and_force():
    _, _, sections = note_article_sections()
    section = sections["write"]
    flat = flat_text(section)
    assert "A note draft is saved from Markdown in the `note` tool's dialect, so the source draft is " \
           "written in it; the requester saves it, never Writer." in flat
    assert "its `check` action (`path` = the draft file, or `body`) says whether a save would accept " \
           "the format, without contacting note or the user's account." in flat
    assert "The title is not part of the body: name it separately (the requester passes it as `title`)." in flat
    assert "The body starts at its first `##` heading or paragraph, never a `#` title line." in flat
    assert "| Headings | `##` and `###` only; a deeper level becomes `###` or bold text |" in flat
    assert "| Tables | No note form, and a table row is refused: a list, or a separate image-of-table " \
           "asset job |" in flat
    assert "| Embeds, files, sounds, a paid line | The user adds them in the browser after the save: " \
           "record them as editor operations |" in flat
    assert section.count("\n| ") == 8
    assert "Write image paths in full: a relative path is read from ~/Workspaces, not from the draft's " \
           "folder." in flat
    assert "markers keep the draft needs-assets and are refused by a save; `check` lists them under " \
           "`markers`. Never drop one to make the check pass." in flat
    assert "Do not add a personal anecdote, emotional confession or subscription appeal by default." in flat
    assert "Without the `note` tool in this run, say the format check was not run." in flat
    assert "a passed check is a format verdict, not a page-render one." in flat
    assert "Before:" not in section and "no-op" not in flat and "note-block" not in flat


def test_note_article_edit_section_keeps_edit_wording_and_force():
    _, _, sections = note_article_sections()
    section = sections["edit"]
    flat = flat_text(section)
    assert "A draft read from note marks embeds, files and sounds as `[label](note-block:…)` lines: keep " \
           "each where it is, since removing the line removes the block." in flat
    assert "Keep its image lines with `https://assets.st-note.com/…` addresses as they are too: an update " \
           "keeps such an image only where the draft already has it." in flat
    assert "Preserve existing editor intent when revising a source draft: link targets, quote/code " \
           "boundaries, headings, captions and alt text are distinct content, not decorative punctuation " \
           "to strip indiscriminately." in flat
    assert "tables, HTML comments and unresolved insertion markers are refused by a save. Do not introduce " \
           "any of them." in flat
    assert "an existing table needs the requester's choice of a list or an image, not a silent " \
           "conversion." in flat
    assert "A request for a warmer voice does not authorize a new anecdote or personal emotion. Keep " \
           "actual experiences and the original level of certainty." in flat
    assert "with no qualifying errors, deliver a verified byte-identical no-op, including line breaks." in flat
    assert "a no-op is checked too but never changed to pass." in flat
    assert "The output remains a source draft, not a saved or live note edit." in flat
    assert "the requester saves it" not in flat and "needs-assets" not in flat and "Reader impact" not in flat


def test_note_article_analyze_section_keeps_analyze_wording_and_force():
    _, _, sections = note_article_sections()
    section = sections["analyze"]
    flat = flat_text(section)
    assert "Analyze the article's actual account and voice, not a presumed note genre." in flat
    assert "Quote the passages that support an observation about intimacy, restraint or progression." in flat
    assert "Do not infer sincerity, biographical truth or the audience's reaction from prose alone." in flat
    assert "an article the requester read from note with its `note` tool is already note's stored form, " \
           "a source file is not." in flat
    assert "When the question covers format, the tool's `check` action is the evidence: errors a save " \
           "would refuse (tables, HTML comments, `#`/`####` headings, nested lists)" in flat
    assert "Embeds, sounds and a paid line are added in the browser and are not judged from the source." in flat
    assert "Finding: the heading raises the body's epistemic strength from a tentative single-day " \
           "observation to a general causal assertion." in flat
    assert "Reader impact: someone skimming headings could take an uncertain experience as advice backed " \
           "by proof." in flat
    assert "A passed format check is not evidence of how the published page reads." in flat
    assert "Keep article and notes unchanged, deliver no replacement article, and state which " \
           "page/editor evidence is unavailable instead of inferring rendered pacing." in flat
    assert "Before:" not in section and "no-op" not in flat and "note-block" not in flat
    assert "Run `check`" not in flat and "the requester saves it" not in flat


def test_zenn_article_workflow_is_listed_and_holds_the_article_operations():
    validator = load_validator()
    assert validator.WRITER_WORKFLOW_DIRS["zenn-article"] == "zenn/article"
    assert ZENN_ARTICLE == WRITER_SKILLS / validator.WRITER_WORKFLOW_DIRS["zenn-article"] / "SKILL.md"
    text, _, _ = zenn_article_sections()
    data = yaml.safe_load(text.split("---", 2)[1])
    assert data["name"] == "zenn-article"
    assert data["description"].startswith("Zenn article:")
    assert "Not X Articles, note, Substack or blog articles" in flat_text(data["description"])
    assert (data["version"], data["author"], data["license"]) == ("2.0.0", "CraftSamo", "MIT")
    assert data["metadata"]["hermes"]["category"] == "writing"
    assert data["metadata"]["hermes"]["tags"] == ["writing", "zenn", "article"]
    intro = flat_text(text.split("# Zenn article", 1)[1].split(INPUTS_HEADING, 1)[0])
    assert "The kernel's Write, Edit and Analyze procedures apply" in intro
    assert 'Apply "Zenn articles" and the section for the current operation only.' in intro
    assert "holds loading and recovery rules, not Zenn article craft" in intro
    block = flat_text(text.split("<ReadBeforeWork>", 1)[1].split("</ReadBeforeWork>", 1)[0])
    assert "${HERMES_SKILL_DIR}/../../pipeline/SKILL.md" in block
    assert "A Client reading this workflow for briefing does not execute this procedure" in block
    assert text.count(ZENN_OFFICIAL_REFERENCE) == 1


# Clauses that only some Zenn operations stated; the shared section holds only the official reference.
ZENN_OPERATION_ONLY = (
    "2026-09-08", "no-op", "reader impact", "retain", "qa evidence", "local adaptation", "locally authored",
    "example", "frontmatter", "preview", "table", "snippet",
)


def test_zenn_article_shared_section_holds_only_the_official_reference():
    _, shared, _ = zenn_article_sections()
    flat = flat_text(shared)
    allowed = [ZENN_SHARED_HEADING, "Official reference:", f"- {ZENN_OFFICIAL_REFERENCE}"]
    assert flat == flat_text("\n".join(allowed))
    for phrase in ZENN_OPERATION_ONLY:
        assert phrase not in flat.lower(), phrase


ZENN_OPERATION_ONLY_CLAUSES = (
    ("Input is Markdown source. Documentary check: 2026-09-08", {"write"}),
    ("editor-bound article", {"write"}),
    ("Do not invent successful command output or require Zenn CLI frontmatter", {"write"}),
    ("Connect Code to the Claim", {"write"}),
    ("Preserve existing fenced code, link destinations", {"edit"}),
    ("Moving a heading can invalidate internal links", {"edit"}),
    ("repository-managed", {"edit"}),
    ("Clarify the Code's Meaning", {"edit"}),
    ("A no-op preserves source bytes and layout", {"edit"}),
    ("The official guide documents Markdown and Zenn extensions", {"analyze"}),
    ("Do not run code merely because it appears in the article", {"analyze"}),
    ("Test the Explanation Against Its Snippet", {"analyze"}),
    ("Reader impact", {"analyze"}),
    ("without editing code", {"analyze"}),
    ("unperformed Zenn preview", {"analyze"}),
    ("checked 2026-09-08", {"edit", "analyze"}),
)


@pytest.mark.parametrize("clause,verbs", ZENN_OPERATION_ONLY_CLAUSES)
def test_zenn_article_operation_clauses_stay_in_their_own_sections(clause, verbs):
    _, shared, sections = zenn_article_sections()
    assert clause not in flat_text(shared)
    assert {verb for verb, section in sections.items() if clause in flat_text(section)} == verbs


def test_zenn_article_operation_sections_keep_the_example_structure():
    _, _, sections = zenn_article_sections()
    subsections = {
        "write": "### Connect Code to the Claim",
        "edit": "### Clarify the Code's Meaning",
        "analyze": "### Test the Explanation Against Its Snippet",
    }
    pointers = {
        "write": 'Source: the official reference in "Zenn articles".',
        "edit": 'Documentary source (checked 2026-09-08; no preview test): the official reference in "Zenn articles".',
        "analyze": 'Documentary source (checked 2026-09-08): the official reference in "Zenn articles".',
    }
    local_notes = {
        "write": "Zenn decisions and the example are local, not upstream platform advice.",
        "edit": "Zenn preservation rules and the example are local adaptations.",
        "analyze": "Zenn analysis choices and the example are local adaptations.",
    }
    sources = {
        "write": ("readability-principles", "genre-notes"),
        "edit": ("readability-principles", "revision-guide"),
        "analyze": ("readability-principles", "genre-notes"),
    }
    for verb, section in sections.items():
        flat = flat_text(section)
        assert [line for line in section.splitlines() if line.startswith("### ")] == [subsections[verb]], verb
        assert flat.count("Locally authored example") == 1 and "Retain:" in flat and "QA evidence:" in flat
        assert "Reason:" in flat or "Finding:" in flat
        assert pointers[verb] in flat and local_notes[verb] in flat
        for source in sources[verb]:
            assert f"]({NATURAL_JAPANESE}{source}.md)" in section, (verb, source)
        assert "Official reference" not in section and ZENN_OFFICIAL_REFERENCE not in section


def test_zenn_article_write_section_keeps_write_wording_and_force():
    _, _, sections = zenn_article_sections()
    section = sections["write"]
    flat = flat_text(section)
    assert "Input is Markdown source. Documentary check: 2026-09-08, against the official guide below; " \
           "no editor preview or publishing test was performed." in flat
    assert "| Arbitrary HTML | Not assumed supported; use documented syntax or another representation |" in flat
    assert section.count("\n| ") == 11
    assert "Do not invent successful command output or require Zenn CLI frontmatter when the delivery is " \
           "an editor-bound article." in flat
    assert "no memorized character or image cap is a platform guarantee." in flat
    assert "Source-level checks do not certify execution or a rendered Zenn page." in flat
    assert "Before:" not in section and "no-op" not in flat and "Reader impact" not in flat


def test_zenn_article_edit_section_keeps_edit_wording_and_force():
    _, _, sections = zenn_article_sections()
    section = sections["edit"]
    flat = flat_text(section)
    assert "A prose edit does not authorize changing code behavior or adding fabricated execution output." in flat
    assert "Zenn accepts Markdown, including tables and documented extensions." in flat
    assert "If the source is repository-managed, preserve its supplied frontmatter and file conventions." in flat
    assert "Unresolved image/table/embed IDs remain production dependencies." in flat
    assert 'Before: "This counts them."' in flat
    assert "A no-op preserves source bytes and layout." in flat
    assert "Clearer prose cannot supply missing evidence." in flat
    assert "Reader impact" not in flat and "Input is Markdown source" not in flat


def test_zenn_article_analyze_section_keeps_analyze_wording_and_force():
    _, _, sections = zenn_article_sections()
    section = sections["analyze"]
    flat = flat_text(section)
    assert "Separate technical reasoning from Markdown syntax and verified execution." in flat
    assert "a syntactically plausible source is not an observed preview." in flat
    assert "Arbitrary HTML is not assumed; a documented syntax feature is not an executed preview." in flat
    assert "Finding: the expression counts list entries rather than characters within each entry." in flat
    assert "report the mismatch without editing code or providing a replacement article." in flat
    assert "Leave source and production notes unchanged;" in flat
    assert "Before:" not in section and "no-op" not in flat and "Input is Markdown source" not in flat


def test_substack_article_workflow_is_listed_and_holds_the_article_operations():
    validator = load_validator()
    assert validator.WRITER_WORKFLOW_DIRS["substack-article"] == "substack/article"
    assert SUBSTACK_ARTICLE == WRITER_SKILLS / validator.WRITER_WORKFLOW_DIRS["substack-article"] / "SKILL.md"
    text, _, _ = substack_article_sections()
    data = yaml.safe_load(text.split("---", 2)[1])
    assert data["name"] == "substack-article"
    assert data["description"].startswith("Substack article:")
    assert "Not Notes, X Articles, note, Zenn or blog articles" in flat_text(data["description"])
    assert (data["version"], data["author"], data["license"]) == ("2.0.0", "CraftSamo", "MIT")
    assert data["metadata"]["hermes"]["category"] == "writing"
    assert data["metadata"]["hermes"]["tags"] == ["writing", "substack", "article"]
    intro = flat_text(text.split("# Substack article", 1)[1].split(INPUTS_HEADING, 1)[0])
    assert "The kernel's Write, Edit and Analyze procedures apply" in intro
    assert 'Apply "Substack posts" and the section for the current operation only.' in intro
    assert "holds loading and recovery rules, not Substack article craft" in intro
    block = flat_text(text.split("<ReadBeforeWork>", 1)[1].split("</ReadBeforeWork>", 1)[0])
    assert "${HERMES_SKILL_DIR}/../../pipeline/SKILL.md" in block
    assert "A Client reading this workflow for briefing does not execute this procedure" in block
    assert "every technic it names" in block


# The shared section's rules, one bullet each, by the distinctions each must keep from the pinned
# `substack-tools` documentation.
SUBSTACK_RULES = (
    ("The source is Markdown the requester saves as a draft through its own tools",
     "Writer has no Substack tool and cannot run the save's conversion"),
    ("The title and the subtitle are fields of their own, not lines of the body",
     "A new draft needs a title (spaces around it dropped, not blank, at most 280 characters)",
     "a body (not blank, at most 200,000 characters)",
     "the subtitle is optional, at most 400, and a blank one leaves none, or clears it on an update"),
    ("Write ordinary Markdown.", "A backslash at the end of a line is a line break inside a paragraph."),
    ("Where Markdown's own emphasis marks cannot stand (beside Japanese brackets or punctuation)",
     "may be written as `<strong>`, `<em>`, `<s>`, `<code>`, `<sub>` or `<sup>`; they mean the same"),
    ("refuses the whole save before anything is sent",
     "HTML that is neither a marker comment nor one of those six tags", "an image inside a line of text",
     "an image whose source is neither an `https://` address nor a local path", "a link with a title",
     "a footnote that nothing refers to", "The refusal names them with their lines, at most 20."),
    ("An image stands alone in its paragraph.", "an `https://` address, which is left as it is",
     "in a folder the requester's save may read",
     "at most 15 MiB, at most 20 files in one save, a file named twice uploaded once"),
    ("`<!-- substack-node:v1 … -->` stands where something Markdown has no word for is",
     "`<!-- substack-attrs:v1 … -->`, on the line after a block",
     "keep them exactly as read and where they are, never write, decode, edit or move one, never invent one, "
     "and drop one only where the brief says the person approved removing that whole block"),
    ("`substack-tools 0.2.0` has no table rule: a pipe table is read as paragraph text, not as a table.",),
)
# The release the rules were checked against: a re-pin, even to another commit of the same version,
# means checking them again against that release's skills, docs and parser.
SUBSTACK_TOOLS_PIN = ("0.2.0", "40eee7d70a03ef3b9785aed53a36a4907c6446b6")
# Writing advice and the shapes of the moved-text workflows: the Substack workflow holds format rules only.
SUBSTACK_NO_ADVICE = (
    "example", "tone", "newsletter", "subscriber", "email", "structure", "retain", "qa evidence",
    "locally authored", "local adaptation", "natural-japanese", "reader impact", "no-op",
)


def test_substack_article_shared_section_holds_the_format_rules_and_their_sources():
    text, shared, sections = substack_article_sections()
    flat = flat_text(shared)
    for rule in SUBSTACK_RULES:
        for phrase in rule:
            assert phrase in flat, phrase
            assert not any(phrase in flat_text(section) for section in sections.values()), phrase
    assert shared.count("\n- ") == len(SUBSTACK_RULES)
    pin = json.loads((HERMES / "scripts/external-plugins.json").read_text())["substack-tools"]
    assert (pin["version"], pin["commit"]) == SUBSTACK_TOOLS_PIN
    version = pin["version"]
    sources = flat.split("Sources:", 1)[1]
    assert f"`substack-tools {version}`" in sources
    for source in ("`substack-publishing`", "`substack-drafts`", "`docs/conventions.md` \"Drafts and Markdown\"",
                   "`src/core/document/parser.ts`"):
        assert source in sources, source
    # The format rules and the operations' own text carry no writing advice; the inputs, the technics'
    # loading paragraphs and the closing rules blocks are shared by every article workflow.
    body = "\n".join([shared, *sections.values()]).lower()
    for phrase in SUBSTACK_NO_ADVICE:
        assert phrase not in body, phrase
    assert not any(line.startswith("### ") for line in text.splitlines())


SUBSTACK_OPERATION_ONLY_CLAUSES = (
    ('Write the body to "Substack posts" and deliver the title and the subtitle apart from it.', {"write"}),
    ("Nothing in Writer's run converts the source as the save does", {"write"}),
    ("the report says the source was checked against that section by reading", {"write"}),
    ("the requester's save is the first conversion, and its refusal names refused constructs with their "
     "lines", {"write"}),
    ("An edit of a saved draft starts from its whole Markdown as the requester read it from Substack, "
     "never from a read whose body was clipped", {"edit"}),
    ("a body over 40,000 characters is cut at the end of a block, and the rest of the draft would be lost",
     {"edit"}),
    ("A changed body replaces the whole old one, so the delivered body is complete and keeps every marker "
     "line exactly as read and where it was", {"edit"}),
    ("apart from a block the brief says the person approved removing", {"edit"}),
    ("the save refuses any other loss, change or addition of a block carried whole in a `substack-node` "
     "marker", {"edit"}),
    ("A title or a subtitle is delivered only when the edit changes it.", {"edit"}),
    ("Where the question covers format, name each construct the save would refuse, with its line, "
     "and each marker line as one to keep.", {"analyze"}),
)


@pytest.mark.parametrize("clause,verbs", SUBSTACK_OPERATION_ONLY_CLAUSES)
def test_substack_article_operation_clauses_stay_in_their_own_sections(clause, verbs):
    _, shared, sections = substack_article_sections()
    assert clause not in flat_text(shared)
    assert {verb for verb, section in sections.items() if clause in flat_text(section)} == verbs
