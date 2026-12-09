"""Article contract checks; source syntax is not a rendered-platform test."""

import importlib.util
from pathlib import Path

import pytest
import hermes_yaml as yaml


HERMES = Path(__file__).resolve().parents[2]
WRITER_SKILLS = HERMES / "profiles/writer/skills"
PIPELINE = WRITER_SKILLS / "pipeline"
X_ARTICLE = WRITER_SKILLS / "writing/x/article/SKILL.md"
SHARED_HEADING = "## X Articles"
OPERATION_HEADINGS = {
    "write": "## Write (`write-article`)",
    "edit": "## Edit (`edit-article`)",
    "analyze": "## Analyze (`analyze-article`)",
}
OFFICIAL_REFERENCE = "https://help.x.com/en/using-x/articles"
NATURAL_JAPANESE = "https://github.com/coji/natural-japanese/blob/v1.5.0/skills/natural-japanese/references/"
# Clauses that only some of the original X Article references stated, or stated with
# another force: none of them may be lifted into the section every operation reads.
OPERATION_ONLY = (
    "2026-10-01", "2026-09-08", "markdown", "toolbar", "editor", "thread", "long post", "table", "hook",
    "promotional", "no-op", "eligib", "subscription", "figure", "marker", "unverified", "example",
    "retain", "qa evidence", "local adaptation", "locally authored", "standalone", "caveat",
)
# The platform-specific step each leaf writes in its own voice: what leads into the
# workflow's loading sentence, and what follows it for the other destinations.
LEAF_STEPS = {
    "write": (
        "2. For `platform: x-article`, load",
        "Otherwise read only the selected destination: [note](references/note.md), "
        "[Zenn](references/zenn.md) or [blog](references/blog.md). For an unspecified/custom "
        "destination, retain its stated constraints and use a portable source draft for the rest; "
        "do not silently coerce it into a known platform or promise rendering.",
    ),
    "edit": (
        "3. For `platform: x-article`, load",
        "Otherwise read the matching destination guidance only: [note](references/note.md), "
        "[Zenn](references/zenn.md) or [blog](references/blog.md). An unknown/custom destination "
        "retains the supplied constraints; do not guess its markup support or silently convert "
        "the article to a post.",
    ),
    "analyze": (
        "For platform-specific assessment of `platform: x-article`, load",
        "For platform-specific assessment of another platform, read only [note](references/note.md), "
        "[Zenn](references/zenn.md) "
        "or [blog](references/blog.md). Unknown/custom destination behavior is not inferred from "
        "a familiar platform.",
    ),
}
LOADING_STEP = (
    "the `x-article` workflow with `skill_view(name=\"x-article\")` and apply its shared section and "
    "this operation's section only. If `skill_view` returns unchanged without the earlier body, "
    "recover it with `read_file` on `${HERMES_SKILL_DIR}/../../../writing/x/article/SKILL.md`, "
    "following `next_offset`."
)


def flat_text(text):
    return " ".join(text.split())


def x_article_sections():
    """The workflow text, its shared section and one section per operation, split at the `## ` headings."""
    text = X_ARTICLE.read_text()
    headings = [SHARED_HEADING, *OPERATION_HEADINGS.values()]
    starts = [text.index(f"\n{heading}\n") + 1 for heading in headings]
    assert starts == sorted(starts)
    ends = [*starts[1:], len(text)]
    parts = {heading: text[start:end] for heading, start, end in zip(headings, starts, ends)}
    assert [line for line in text.splitlines() if line.startswith("## ")] == headings
    return text, parts[SHARED_HEADING], {verb: parts[heading] for verb, heading in OPERATION_HEADINGS.items()}


@pytest.mark.parametrize("verb", ["write", "edit", "analyze"])
def test_article_form_and_platform_references(verb):
    path = PIPELINE / "article" / verb / "SKILL.md"
    text = path.read_text()
    assert text.index("---", 3) + 3 < 4000
    data = yaml.safe_load(text.split("---", 2)[1])
    assert data["name"] == f"{verb}-article"
    meta = data["metadata"]["hermes"]
    assert meta["category"] == "writing"
    assert meta["output"]
    form = meta["form"]
    platform = form["platform"]
    assert platform["options"] == ["x-article", "note", "zenn", "blog"]
    assert platform["other"] is True
    assert platform["references"] == "references/*.md"
    assert platform["workflows"] == {"x-article": "x-article"}
    assert form["humanizer"]["options"] == ["yes", "no"]
    for option in platform["options"]:
        # An option a workflow serves has no local reference of its own.
        assert (path.parent / "references" / f"{option}.md").is_file() != (option in platform["workflows"]), option
    for section in ("Procedure", "QA", "Report"):
        assert f"<{section}>" in text and f"</{section}>" in text
    assert "scripts/lint.py" not in text


@pytest.mark.parametrize("verb", ["write", "edit", "analyze"])
def test_article_leaf_loads_x_article_through_the_workflow_and_keeps_the_rest_local(verb):
    leaf_dir = PIPELINE / "article" / verb
    text = (leaf_dir / "SKILL.md").read_text()
    flat = flat_text(text)
    lead, tail = LEAF_STEPS[verb]
    assert f"{lead} {LOADING_STEP} {tail}" in flat
    assert "](references/x-article.md)" not in text and "[X Article]" not in text
    recovery = "${HERMES_SKILL_DIR}/../../../writing/x/article/SKILL.md"
    assert text.count(recovery) == 1
    assert (leaf_dir / recovery.removeprefix("${HERMES_SKILL_DIR}/")).resolve() == X_ARTICLE.resolve()
    block = flat_text(text.split("<ReadBeforeWork>", 1)[1].split("</ReadBeforeWork>", 1)[0])
    assert "A Client reading a form, reference or workflow for briefing" in block
    assert "Read only the detail references or workflow selected below." in block


def test_article_routes_and_approaches_exist():
    kernel = (PIPELINE / "SKILL.md").read_text()
    for verb in ("write", "edit", "analyze"):
        assert f"](article/{verb}/SKILL.md)" in kernel
    root = PIPELINE / "article/write"
    data = yaml.safe_load((root / "SKILL.md").read_text().split("---", 2)[1])
    for approach in data["metadata"]["hermes"]["form"]["approach"]["options"]:
        assert (root / "references/approach" / f"{approach}.md").is_file()


def test_asset_requirements_remain_separate_from_published_text():
    assets = " ".join((PIPELINE / "article/write/references/production/assets.md").read_text().split())
    for kind in ("image", "embed", "table"):
        assert f"[[{kind}:id]]" in assets
    assert "<draft-stem>.production.md" in assets
    assert "not generation, capture, upload" in assets
    assert "never delete one merely" in assets
    assert "Text acceptance does not verify the final render" in assets


@pytest.mark.parametrize("verb", ["write", "edit", "analyze"])
def test_production_record_contract_agrees_across_operations(verb):
    root = PIPELINE / "article" / verb
    assets = (root / "references/production/assets.md").read_text()
    for field in ("ID", "Kind", "Placement", "Purpose", "Source", "Requirements", "State"):
        assert f"`{field}`" in assets
    for kind in ("image", "embed", "table"):
        assert f"[[{kind}:id]]" in assets
    assert "](references/production/assets.md)" in (root / "SKILL.md").read_text()


def test_platform_input_models_are_not_conflated():
    refs = PIPELINE / "article/write/references"
    zenn = (refs / "zenn.md").read_text()
    note = " ".join((refs / "note.md").read_text().split())
    assert not (refs / "x-article.md").exists()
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
    for verb in ("write", "edit", "analyze"):
        reference = " ".join((PIPELINE / "article" / verb / "references/note.md").read_text().split())
        assert "`check`" in reference, verb
    spec = importlib.util.spec_from_file_location("note_access_for_writer", HERMES / "plugins/social/note-access/__init__.py")
    plugin = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(plugin)
    assert plugin.PROFILES["writer"] == plugin.na.OFFLINE == ("check",)


def test_edit_article_proofread_scope_enum_default_and_routing_contract():
    path = PIPELINE / "article/edit/SKILL.md"
    text = path.read_text()
    data = yaml.safe_load(text.split("---", 2)[1])
    scope = data["metadata"]["hermes"]["form"]["scope"]
    assert scope["options"] == ["proofread", "wording", "structure", "rewrite"]
    assert "Default wording" in scope["label"]
    assert "proofreading" in data["description"].lower()
    procedure = " ".join(text.split("<Procedure>", 1)[1].split("</Procedure>", 1)[0].split())
    assert "proofreading, typo-only" in procedure
    assert "`Q<n>:` question" in procedure
    assert "selects `analyze-article`" in procedure
    assert "needs no new outline, tone or reader research" in procedure


def test_edit_article_protection_and_no_op_report_contract():
    path = PIPELINE / "article/edit/SKILL.md"
    text = path.read_text()
    procedure = " ".join(text.split("<Procedure>", 1)[1].split("</Procedure>", 1)[0].split())
    qa = text.split("<QA>", 1)[1].split("</QA>", 1)[0]
    report = text.split("<Report>", 1)[1].split("</Report>", 1)[0]
    for protected in ("Quotations,", "code, URLs, identifiers, asset markers", "`must_keep`"):
        assert protected in procedure
    assert "not silently corrected by inference" in procedure
    assert "legitimate no-op" in procedure
    assert "no changes were made" in procedure
    assert "Line breaks, blank lines, indentation and a trailing newline" in procedure
    assert "never report an identical copy you did not verify" in procedure
    assert "A no-op" in qa
    assert "byte-identical to the source, layout included" in qa
    assert "Unrequested layout changes count as edits" in qa
    assert "before/after and reason" in report


def test_analyze_article_proofreading_focus_keeps_existing_modes_and_source_unchanged():
    path = PIPELINE / "article/analyze/SKILL.md"
    text = path.read_text()
    data = yaml.safe_load(text.split("---", 2)[1])
    form = data["metadata"]["hermes"]["form"]
    assert form["mode"]["options"] == ["describe", "review", "compare"]
    assert form["focus"]["type"] == "text"
    assert "options" not in form["focus"]
    assert "proofreading" in data["description"]
    assert "proofreading" in form["focus"]["label"]
    procedure = " ".join(text.split("<Procedure>", 1)[1].split("</Procedure>", 1)[0].split())
    assert "definite error from an uncertain issue" in procedure
    assert "question or `focus` requests proofreading" in procedure
    assert "delivers no replacement article" in procedure
    assert "not as independently verified fact" in procedure
    assert "Original text and production notes are unchanged" in text


ARTICLE_CRAFT_CASES = [
    ("write", "approach/explanation", ("function before the term", "copy may be out of date")),
    ("write", "approach/tutorial", ("precondition before the action", "no supplied recovery")),
    ("write", "approach/experience", ("participant's interpretation", "need not be conclusion-first")),
    ("write", "approach/comparison", ("same axes for every option", "On the same 100-file workload")),
    ("write", "blog", ("audience and house notation", "preserve supplied usage")),
    ("write", "zenn", ("which expression supports which claim", "valid supplied Markdown")),
    ("write", "note", ("epistemic strength", "source draft", "section pacing")),
    ("write", "production/assets", ("supplied file only", "caption", "alt text", "State: needs-assets")),
    ("edit", "blog", ("house notation", "proofread", "verified no-op", "Protected quotations")),
    ("edit", "zenn", ("code/claim relationship", "valid supplied Markdown", "no-op")),
    ("edit", "note", ("epistemic strength", "story pacing", "byte-identical no-op")),
    ("edit", "production/assets", ("State: needs-assets", "caption", "alt text", "no-op")),
    ("analyze", "blog", ("house notation", "Reader impact", "no replacement article")),
    ("analyze", "zenn", ("code/claim relationship", "Reader impact", "without editing code")),
    ("analyze", "note", ("epistemic strength", "section pacing", "no replacement article")),
    ("analyze", "production/assets", ("Source: not supplied", "alt text", "no replacement article")),
]
# X Article's former references are the operation sections of the `x-article` workflow.
ARTICLE_WORKFLOW_CRAFT_CASES = [
    ("write", ("compact standalone context", "promotional hook is not")),
    ("edit", ("standalone section context", "title promise", "no-op")),
    ("analyze", ("standalone context", "title promise", "no replacement article")),
]


def test_article_craft_cases_cover_every_reference_and_the_workflow():
    expected = {
        PIPELINE / "article" / verb / "references" / f"{reference}.md"
        for verb, reference, _ in ARTICLE_CRAFT_CASES
    }
    actual = {
        path
        for verb in ("write", "edit", "analyze")
        for path in (PIPELINE / "article" / verb / "references").rglob("*.md")
    }
    assert len(expected) == len(ARTICLE_CRAFT_CASES) == 16
    assert actual == expected
    assert not any(reference == "x-article" for _, reference, _ in ARTICLE_CRAFT_CASES)
    assert [verb for verb, _ in ARTICLE_WORKFLOW_CRAFT_CASES] == list(OPERATION_HEADINGS)
    assert len(ARTICLE_CRAFT_CASES) + len(ARTICLE_WORKFLOW_CRAFT_CASES) == 19


@pytest.mark.parametrize("verb,reference,concepts", ARTICLE_CRAFT_CASES)
def test_article_reference_has_local_evidence_oriented_craft(verb, reference, concepts):
    path = PIPELINE / "article" / verb / "references" / f"{reference}.md"
    assert_evidence_oriented_craft(path.read_text(), concepts)


@pytest.mark.parametrize("verb,concepts", ARTICLE_WORKFLOW_CRAFT_CASES)
def test_x_article_section_has_local_evidence_oriented_craft(verb, concepts):
    _, _, sections = x_article_sections()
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


def test_x_article_workflow_is_listed_and_names_the_article_leaves():
    spec = importlib.util.spec_from_file_location(
        "article_validator", HERMES / "scripts/validate-profile-skills.py")
    validator = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(validator)
    assert validator.WRITER_WORKFLOW_DIRS["x-article"] == "writing/x/article"
    assert X_ARTICLE == WRITER_SKILLS / validator.WRITER_WORKFLOW_DIRS["x-article"] / "SKILL.md"
    text, _, _ = x_article_sections()
    data = yaml.safe_load(text.split("---", 2)[1])
    assert data["name"] == "x-article"
    assert data["description"].startswith("X Article:")
    assert "Not X posts or threads, note, Zenn or blog articles" in flat_text(data["description"])
    assert (data["version"], data["author"], data["license"]) == ("1.0.0", "CraftSamo", "MIT")
    assert data["metadata"]["hermes"]["category"] == "writing"
    assert data["metadata"]["hermes"]["tags"] == ["writing", "x", "article"]
    for verb in OPERATION_HEADINGS:
        assert f"`{verb}-article`" in text
    intro = flat_text(text.split("# X Article", 1)[1].split(SHARED_HEADING, 1)[0])
    assert 'Apply "X Articles" and the section for the current operation only.' in intro
    assert "holds loading and recovery rules, not X Article craft" in intro
    block = flat_text(text.split("<ReadBeforeWork>", 1)[1].split("</ReadBeforeWork>", 1)[0])
    assert "${HERMES_SKILL_DIR}/../../../pipeline/SKILL.md" in block
    assert "A Client reading a form, reference or workflow for briefing" in block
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
           "the Post family instead." in flat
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
    assert "canonical source is Markdown" not in flat and "Post family" not in flat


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
