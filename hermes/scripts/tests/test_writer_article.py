"""Article contract checks; source syntax is not a rendered-platform test."""

import importlib.util
import json
from pathlib import Path

import pytest
import hermes_yaml as yaml


HERMES = Path(__file__).resolve().parents[2]
WRITER_SKILLS = HERMES / "profiles/writer/skills"
PIPELINE = WRITER_SKILLS / "pipeline"
X_ARTICLE = WRITER_SKILLS / "x/article/SKILL.md"
NOTE_ARTICLE = WRITER_SKILLS / "note/article/SKILL.md"
ZENN_ARTICLE = WRITER_SKILLS / "zenn/article/SKILL.md"
SUBSTACK_ARTICLE = WRITER_SKILLS / "substack/article/SKILL.md"
SHARED_HEADING = "## X Articles"
NOTE_SHARED_HEADING = "## note articles"
ZENN_SHARED_HEADING = "## Zenn articles"
SUBSTACK_SHARED_HEADING = "## Substack posts"
OPERATION_HEADINGS = {
    "write": "## Write (`write-article`)",
    "edit": "## Edit (`edit-article`)",
    "analyze": "## Analyze (`analyze-article`)",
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
# The platform-specific step each leaf writes in its own voice: the sentence that loads
# either workflow, and what follows the recovery clause for the other destinations.
LOAD_X_ARTICLE = 'load the `x-article` workflow with `skill_view(name="x-article")`'
LOAD_NOTE_ARTICLE = 'load the `note-article` workflow with `skill_view(name="note-article")`'
LOAD_ZENN_ARTICLE = 'load the `zenn-article` workflow with `skill_view(name="zenn-article")`'
LOAD_SUBSTACK_ARTICLE = 'load the `substack-article` workflow with `skill_view(name="substack-article")`'
LEAF_STEPS = {
    "write": (
        f"2. For `platform: x-article`, {LOAD_X_ARTICLE}; for `platform: note`, {LOAD_NOTE_ARTICLE}; "
        f"for `platform: zenn`, {LOAD_ZENN_ARTICLE}; for `platform: substack`, {LOAD_SUBSTACK_ARTICLE}.",
        "For `platform: blog`, read only [blog](references/blog.md). For an unspecified/custom "
        "destination, retain its stated constraints and use a portable source draft for the rest; "
        "do not silently coerce it into a known platform or promise rendering.",
    ),
    "edit": (
        f"3. For `platform: x-article`, {LOAD_X_ARTICLE}; for `platform: note`, {LOAD_NOTE_ARTICLE}; "
        f"for `platform: zenn`, {LOAD_ZENN_ARTICLE}; for `platform: substack`, {LOAD_SUBSTACK_ARTICLE}.",
        "For `platform: blog`, read only [blog](references/blog.md). An unknown/custom destination "
        "retains the supplied constraints; do not guess its markup support or silently convert "
        "the article to a post.",
    ),
    "analyze": (
        f"For platform-specific assessment of `platform: x-article`, {LOAD_X_ARTICLE}; for "
        f"platform-specific assessment of `platform: note`, {LOAD_NOTE_ARTICLE}; for "
        f"platform-specific assessment of `platform: zenn`, {LOAD_ZENN_ARTICLE}; for "
        f"platform-specific assessment of `platform: substack`, {LOAD_SUBSTACK_ARTICLE}.",
        "For platform-specific assessment of `platform: blog`, read only [blog](references/blog.md). "
        "Unknown/custom destination behavior is not inferred from a familiar platform.",
    ),
}
X_RECOVERY = "${HERMES_SKILL_DIR}/../../../x/article/SKILL.md"
NOTE_RECOVERY = "${HERMES_SKILL_DIR}/../../../note/article/SKILL.md"
ZENN_RECOVERY = "${HERMES_SKILL_DIR}/../../../zenn/article/SKILL.md"
SUBSTACK_RECOVERY = "${HERMES_SKILL_DIR}/../../../substack/article/SKILL.md"
RECOVERY_STEP = (
    "Apply the workflow's shared section and this operation's section only. If `skill_view` "
    "returns unchanged without the earlier body, recover the X Article workflow with `read_file` "
    f"on `{X_RECOVERY}`, the note workflow with `read_file` on `{NOTE_RECOVERY}`, "
    f"the Zenn workflow with `read_file` on `{ZENN_RECOVERY}`, "
    f"or the Substack workflow with `read_file` on `{SUBSTACK_RECOVERY}`, following `next_offset`."
)


def flat_text(text):
    return " ".join(text.split())


def x_article_sections():
    return workflow_sections(X_ARTICLE, SHARED_HEADING)


def note_article_sections():
    return workflow_sections(NOTE_ARTICLE, NOTE_SHARED_HEADING)


def zenn_article_sections():
    return workflow_sections(ZENN_ARTICLE, ZENN_SHARED_HEADING)


def substack_article_sections():
    return workflow_sections(SUBSTACK_ARTICLE, SUBSTACK_SHARED_HEADING)


def workflow_sections(path, shared_heading):
    """The workflow text, its shared section and one section per operation, split at the `## ` headings."""
    text = path.read_text()
    headings = [shared_heading, *OPERATION_HEADINGS.values()]
    starts = [text.index(f"\n{heading}\n") + 1 for heading in headings]
    assert starts == sorted(starts)
    ends = [*starts[1:], len(text)]
    parts = {heading: text[start:end] for heading, start, end in zip(headings, starts, ends)}
    assert [line for line in text.splitlines() if line.startswith("## ")] == headings
    return text, parts[shared_heading], {verb: parts[heading] for verb, heading in OPERATION_HEADINGS.items()}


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
    assert platform["options"] == ["x-article", "note", "zenn", "substack", "blog"]
    assert platform["other"] is True
    assert platform["references"] == "references/*.md"
    assert platform["workflows"] == {
        "x-article": "x-article", "note": "note-article", "zenn": "zenn-article", "substack": "substack-article",
    }
    assert form["humanizer"]["options"] == ["yes", "no"]
    for option in platform["options"]:
        # An option a workflow serves has no local reference of its own.
        assert (path.parent / "references" / f"{option}.md").is_file() != (option in platform["workflows"]), option
    for section in ("Procedure", "QA", "Report"):
        assert f"<{section}>" in text and f"</{section}>" in text
    assert "scripts/lint.py" not in text


@pytest.mark.parametrize("verb", ["write", "edit", "analyze"])
def test_article_leaf_loads_the_article_workflows_and_keeps_the_rest_local(verb):
    leaf_dir = PIPELINE / "article" / verb
    text = (leaf_dir / "SKILL.md").read_text()
    flat = flat_text(text)
    loading, tail = LEAF_STEPS[verb]
    assert f"{loading} {RECOVERY_STEP} {tail}" in flat
    assert "](references/x-article.md)" not in text and "[X Article]" not in text
    assert "](references/note.md)" not in text and "](references/zenn.md)" not in text
    assert "](references/substack.md)" not in text
    for recovery, workflow in (
        (X_RECOVERY, X_ARTICLE), (NOTE_RECOVERY, NOTE_ARTICLE), (ZENN_RECOVERY, ZENN_ARTICLE),
        (SUBSTACK_RECOVERY, SUBSTACK_ARTICLE),
    ):
        assert text.count(recovery) == 1
        assert (leaf_dir / recovery.removeprefix("${HERMES_SKILL_DIR}/")).resolve() == workflow.resolve()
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
    zenn = zenn_article_sections()[2]["write"]
    assert not any((refs / f"{name}.md").exists() for name in ("x-article", "note", "zenn", "substack"))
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
    ("write", "production/assets", ("supplied file only", "caption", "alt text", "State: needs-assets")),
    ("edit", "blog", ("house notation", "proofread", "verified no-op", "Protected quotations")),
    ("edit", "production/assets", ("State: needs-assets", "caption", "alt text", "no-op")),
    ("analyze", "blog", ("house notation", "Reader impact", "no replacement article")),
    ("analyze", "production/assets", ("Source: not supplied", "alt text", "no replacement article")),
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
ARTICLE_WORKFLOW_SECTIONS = {
    "x-article": x_article_sections,
    "note-article": note_article_sections,
    "zenn-article": zenn_article_sections,
}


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
    assert len(expected) == len(ARTICLE_CRAFT_CASES) == 10
    assert actual == expected
    assert not any(reference in ("x-article", "note", "zenn", "substack") for _, reference, _ in ARTICLE_CRAFT_CASES)
    for workflow in ARTICLE_WORKFLOW_SECTIONS:
        assert [verb for name, verb, _ in ARTICLE_WORKFLOW_CRAFT_CASES if name == workflow] == list(OPERATION_HEADINGS)
    assert len(ARTICLE_CRAFT_CASES) + len(ARTICLE_WORKFLOW_CRAFT_CASES) == 19


@pytest.mark.parametrize("verb,reference,concepts", ARTICLE_CRAFT_CASES)
def test_article_reference_has_local_evidence_oriented_craft(verb, reference, concepts):
    path = PIPELINE / "article" / verb / "references" / f"{reference}.md"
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


def test_x_article_workflow_is_listed_and_names_the_article_leaves():
    validator = load_validator()
    assert validator.WRITER_WORKFLOW_DIRS["x-article"] == "x/article"
    assert X_ARTICLE == WRITER_SKILLS / validator.WRITER_WORKFLOW_DIRS["x-article"] / "SKILL.md"
    text, _, _ = x_article_sections()
    data = yaml.safe_load(text.split("---", 2)[1])
    assert data["name"] == "x-article"
    assert data["description"].startswith("X Article:")
    assert "Not X posts or threads, note, Zenn, Substack or blog articles" in flat_text(data["description"])
    assert (data["version"], data["author"], data["license"]) == ("1.0.0", "CraftSamo", "MIT")
    assert data["metadata"]["hermes"]["category"] == "writing"
    assert data["metadata"]["hermes"]["tags"] == ["writing", "x", "article"]
    for verb in OPERATION_HEADINGS:
        assert f"`{verb}-article`" in text
    intro = flat_text(text.split("# X Article", 1)[1].split(SHARED_HEADING, 1)[0])
    assert 'Apply "X Articles" and the section for the current operation only.' in intro
    assert "holds loading and recovery rules, not X Article craft" in intro
    block = flat_text(text.split("<ReadBeforeWork>", 1)[1].split("</ReadBeforeWork>", 1)[0])
    assert "${HERMES_SKILL_DIR}/../../pipeline/SKILL.md" in block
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


def test_note_article_workflow_is_listed_and_names_the_article_leaves():
    validator = load_validator()
    assert validator.WRITER_WORKFLOW_DIRS["note-article"] == "note/article"
    assert NOTE_ARTICLE == WRITER_SKILLS / validator.WRITER_WORKFLOW_DIRS["note-article"] / "SKILL.md"
    text, _, _ = note_article_sections()
    data = yaml.safe_load(text.split("---", 2)[1])
    assert data["name"] == "note-article"
    assert data["description"].startswith("note article:")
    assert "Not X Articles, Zenn, Substack or blog articles" in flat_text(data["description"])
    assert (data["version"], data["author"], data["license"]) == ("1.0.0", "CraftSamo", "MIT")
    assert data["metadata"]["hermes"]["category"] == "writing"
    assert data["metadata"]["hermes"]["tags"] == ["writing", "note", "article"]
    for verb in OPERATION_HEADINGS:
        assert f"`{verb}-article`" in text
    intro = flat_text(text.split("# note article", 1)[1].split(NOTE_SHARED_HEADING, 1)[0])
    assert 'Apply "note articles" and the section for the current operation only.' in intro
    assert "holds loading and recovery rules, not note article craft" in intro
    block = flat_text(text.split("<ReadBeforeWork>", 1)[1].split("</ReadBeforeWork>", 1)[0])
    assert "${HERMES_SKILL_DIR}/../../pipeline/SKILL.md" in block
    assert "A Client reading a form, reference or workflow for briefing" in block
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


def test_zenn_article_workflow_is_listed_and_names_the_article_leaves():
    validator = load_validator()
    assert validator.WRITER_WORKFLOW_DIRS["zenn-article"] == "zenn/article"
    assert ZENN_ARTICLE == WRITER_SKILLS / validator.WRITER_WORKFLOW_DIRS["zenn-article"] / "SKILL.md"
    text, _, _ = zenn_article_sections()
    data = yaml.safe_load(text.split("---", 2)[1])
    assert data["name"] == "zenn-article"
    assert data["description"].startswith("Zenn article:")
    assert "Not X Articles, note, Substack or blog articles" in flat_text(data["description"])
    assert (data["version"], data["author"], data["license"]) == ("1.0.0", "CraftSamo", "MIT")
    assert data["metadata"]["hermes"]["category"] == "writing"
    assert data["metadata"]["hermes"]["tags"] == ["writing", "zenn", "article"]
    for verb in OPERATION_HEADINGS:
        assert f"`{verb}-article`" in text
    intro = flat_text(text.split("# Zenn article", 1)[1].split(ZENN_SHARED_HEADING, 1)[0])
    assert 'Apply "Zenn articles" and the section for the current operation only.' in intro
    assert "holds loading and recovery rules, not Zenn article craft" in intro
    block = flat_text(text.split("<ReadBeforeWork>", 1)[1].split("</ReadBeforeWork>", 1)[0])
    assert "${HERMES_SKILL_DIR}/../../pipeline/SKILL.md" in block
    assert "A Client reading a form, reference or workflow for briefing" in block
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


def test_zenn_article_leaves_no_longer_carry_zenn_references():
    for verb in OPERATION_HEADINGS:
        assert not (PIPELINE / "article" / verb / "references/zenn.md").exists(), verb
        assert (PIPELINE / "article" / verb / "references/blog.md").is_file(), verb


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


def test_substack_article_workflow_is_listed_and_names_the_article_leaves():
    validator = load_validator()
    assert validator.WRITER_WORKFLOW_DIRS["substack-article"] == "substack/article"
    assert SUBSTACK_ARTICLE == WRITER_SKILLS / validator.WRITER_WORKFLOW_DIRS["substack-article"] / "SKILL.md"
    text, _, _ = substack_article_sections()
    data = yaml.safe_load(text.split("---", 2)[1])
    assert data["name"] == "substack-article"
    assert data["description"].startswith("Substack article:")
    assert "Not Notes, X Articles, note, Zenn or blog articles" in flat_text(data["description"])
    assert (data["version"], data["author"], data["license"]) == ("1.0.0", "CraftSamo", "MIT")
    assert data["metadata"]["hermes"]["category"] == "writing"
    assert data["metadata"]["hermes"]["tags"] == ["writing", "substack", "article"]
    for verb in OPERATION_HEADINGS:
        assert f"`{verb}-article`" in text
    intro = flat_text(text.split("# Substack article", 1)[1].split(SUBSTACK_SHARED_HEADING, 1)[0])
    assert 'Apply "Substack posts" and the section for the current operation only.' in intro
    assert "holds loading and recovery rules, not Substack article craft" in intro
    block = flat_text(text.split("<ReadBeforeWork>", 1)[1].split("</ReadBeforeWork>", 1)[0])
    assert "${HERMES_SKILL_DIR}/../../pipeline/SKILL.md" in block
    assert "A Client reading a form, reference or workflow for briefing" in block
    assert "Substack article rules" in block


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
    body = text.split("# Substack article", 1)[1].lower()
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


def test_substack_article_leaves_serve_substack_through_the_workflow_only():
    for verb in OPERATION_HEADINGS:
        assert not (PIPELINE / "article" / verb / "references/substack.md").exists(), verb
        assert (PIPELINE / "article" / verb / "references/blog.md").is_file(), verb
    description = yaml.safe_load((PIPELINE / "article/write/SKILL.md").read_text().split("---", 2)[1])["description"]
    assert "for Zenn, note, X Articles, Substack or a blog" in flat_text(description)
