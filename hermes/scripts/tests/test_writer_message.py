"""Message text contracts preserve intent without implying sending or UI work."""

import importlib.util
from pathlib import Path

import pytest
import hermes_yaml as yaml


HERMES = Path(__file__).resolve().parents[2]
PIPELINE = HERMES / "profiles/writer/skills/pipeline"
MAIL_MESSAGE = HERMES / "profiles/writer/skills/mail/message/SKILL.md"
CHAT_MESSAGE = HERMES / "profiles/writer/skills/chat/message/SKILL.md"
CHANNELS = ["email", "chat", "notification", "ui", "error"]
# The channels a workflow serves and the workflow for each; every other channel keeps a local reference.
CHANNEL_WORKFLOWS = {"email": "mail-message", "chat": "chat-message"}
WORKFLOW_FILES = {"email": MAIL_MESSAGE, "chat": CHAT_MESSAGE}
LOCAL_CHANNELS = [channel for channel in CHANNELS if channel not in CHANNEL_WORKFLOWS]
MAIL_SHARED_HEADING = "## Emails"
MAIL_PLAIN_TEXT_RULE = (
    "Write the body as plain text. Do not assume Markdown or HTML will render: "
    "emphasis, lists and links stay plain text, and a link is written as its full URL."
)
OPERATION_HEADINGS = {
    "write": "## Write (`write-message`)",
    "edit": "## Edit (`edit-message`)",
    "analyze": "## Analyze (`analyze-message`)",
}
RECOVERY = {
    "email": "${HERMES_SKILL_DIR}/../../../mail/message/SKILL.md",
    "chat": "${HERMES_SKILL_DIR}/../../../chat/message/SKILL.md",
}
LOAD_CLAUSES = {
    "email": 'load the `mail-message` workflow with `skill_view(name="mail-message")`',
    "chat": 'load the `chat-message` workflow with `skill_view(name="chat-message")`',
}
APPLY_SECTIONS = (
    "Apply the workflow's shared section, where it has one, and this "
    "operation's section only. If `skill_view` returns unchanged without the "
    "earlier body, recover the mail workflow with `read_file` on "
    f"`{RECOVERY['email']}`, or the chat workflow with `read_file` on "
    f"`{RECOVERY['chat']}`, following `next_offset`."
)
CRAFT = {
    "email": ("subject", "sender stance", "requested reply", "refusal"),
    "chat": ("contextual unit", "referents", "greeting"),
    "notification": ("state", "impact", "action", "task-essential", "response"),
    "ui": ("action", "object", "helper", "before", "rendered fit", "implement controls"),
    "error": (
        "known result", "unknown outcome", "field", "empty", "invalid",
        "retry safety", "blame",
    ),
}


def content(path):
    return " ".join(path.read_text().split())


def load_validator():
    spec = importlib.util.spec_from_file_location(
        "message_validator", HERMES / "scripts/validate-profile-skills.py")
    validator = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(validator)
    return validator


def workflow_sections(path, shared_heading=None):
    """The workflow text, its shared section (None without one) and one section body per operation,
    split at the `## ` headings."""
    text = path.read_text()
    headings = [*([shared_heading] if shared_heading else []), *OPERATION_HEADINGS.values()]
    starts = [text.index(f"\n{heading}\n") + 1 for heading in headings]
    assert starts == sorted(starts)
    assert [line for line in text.splitlines() if line.startswith("## ")] == headings
    ends = [*starts[1:], len(text)]
    parts = {
        heading: text[start:end].split("\n", 1)[1].strip("\n")
        for heading, start, end in zip(headings, starts, ends)
    }
    return (
        text,
        parts[shared_heading] if shared_heading else None,
        {verb: parts[heading] for verb, heading in OPERATION_HEADINGS.items()},
    )


def mail_sections():
    return workflow_sections(MAIL_MESSAGE, MAIL_SHARED_HEADING)


def chat_sections():
    return workflow_sections(CHAT_MESSAGE)


@pytest.mark.parametrize("verb", ["write", "edit", "analyze"])
def test_message_form_and_channel_references(verb):
    root = PIPELINE / "message" / verb
    text = (root / "SKILL.md").read_text()
    assert text.index("---", 3) + 3 < 4000
    data = yaml.safe_load(text.split("---", 2)[1])
    assert data["name"] == f"{verb}-message"
    meta = data["metadata"]["hermes"]
    assert meta["category"] == "writing"
    assert meta["output"]
    assert "hands" not in meta and "cost" not in meta
    form = meta["form"]
    assert form["channel"]["options"] == CHANNELS
    assert form["channel"]["other"] is True
    assert form["channel"]["references"] == "references/*.md"
    assert form["channel"]["workflows"] == CHANNEL_WORKFLOWS
    assert form["channel"]["required"] is (verb == "write")
    assert form["humanizer"]["options"] == ["yes", "no"]
    assert "explicit" in form["humanizer"]["label"]
    expected = {"recipient", "purpose", "channel"} if verb == "write" else {
        "source", "changes" if verb == "edit" else "question"
    }
    assert {key for key, field in form.items() if field["required"]} == expected
    assert all(isinstance(field["required"], bool) for field in form.values())
    assert "note" in form
    for channel in LOCAL_CHANNELS:
        reference = root / "references" / f"{channel}.md"
        assert reference.is_file()
        assert f"](references/{channel}.md)" in text
        assert "QA:" in reference.read_text()
    for section in ("Procedure", "QA", "Report"):
        assert f"<{section}>" in text and f"</{section}>" in text
    assert "scripts/lint.py" not in text


@pytest.mark.parametrize("verb", ["write", "edit", "analyze"])
def test_workflow_channels_are_served_by_their_message_workflows(verb):
    root = PIPELINE / "message" / verb
    text = (root / "SKILL.md").read_text()
    procedure = " ".join(text.split("<Procedure>", 1)[1].split("</Procedure>", 1)[0].split())
    for channel in CHANNEL_WORKFLOWS:
        assert f"`channel: {channel}`" in procedure
        assert LOAD_CLAUSES[channel] in procedure
    assert APPLY_SECTIONS in procedure
    # A leaf that loads a workflow lets a Client read it for briefing, as the post and article leaves do.
    block = " ".join(text.split("<ReadBeforeWork>", 1)[1].split("</ReadBeforeWork>", 1)[0].split())
    assert "A Client reading a form, reference or workflow for briefing" in block
    assert "Read only the detail references or workflow selected below." in block
    for channel, recovery in RECOVERY.items():
        assert text.count(recovery) == 1
        assert (root / recovery.removeprefix("${HERMES_SKILL_DIR}/")).resolve() == WORKFLOW_FILES[channel].resolve()
        # An option a workflow serves has no local reference of its own, and no link to one.
        assert not (root / f"references/{channel}.md").exists()
        assert f"](references/{channel}.md)" not in text
    for channel in LOCAL_CHANNELS:
        assert f"](references/{channel}.md)" in procedure


def test_message_routing_does_not_capture_other_capabilities():
    kernel = content(PIPELINE / "SKILL.md")
    for verb in ("write", "edit", "analyze"):
        assert f"](message/{verb}/SKILL.md)" in kernel
    assert "Social posts and promotional mail are separate subjects" in kernel
    assert "not contact resolution, system diagnosis, interface implementation or sending" in kernel


def test_write_preserves_stance_and_protects_reports():
    text = content(PIPELINE / "message/write/SKILL.md")
    assert "Politeness or warmth must not add an apology" in text
    assert "both the body and report" in text
    assert "Do not invent HTML comment hiding" in text
    assert "unseen images cannot be claimed as inspected" in text


def test_edit_does_not_change_outcome_or_untouched_fields():
    text = content(PIPELINE / "message/edit/SKILL.md")
    assert '"result unknown" into "not sent"' in text
    assert "including untouched fields" in text
    assert "do not overwrite the source without authorization" in text.lower()
    assert "A changed approved draft needs renewed approval" in text


def test_analysis_reports_readings_not_motives_or_replies():
    text = content(PIPELINE / "message/analyze/SKILL.md")
    assert "do not require a full writing brief" in text.lower()
    assert "Do not claim to know how the recipient feels" in text
    assert "Do not compose an unsolicited reply" in text
    assert "it needs no new greeting" in text


@pytest.mark.parametrize("verb", ["write", "edit", "analyze"])
def test_error_guidance_does_not_invent_recovery_or_safety(verb):
    text = content(PIPELINE / "message" / verb / "references/error.md").lower()
    assert "retry" in text and "evidence" in text
    assert "result" in text or "non-delivery" in text
    assert "secret" in text or "sensitive" in text


@pytest.mark.parametrize("channel", LOCAL_CHANNELS)
def test_channel_references_are_operation_specific(channel):
    texts = {
        (PIPELINE / "message" / verb / f"references/{channel}.md").read_text()
        for verb in ("write", "edit", "analyze")
    }
    assert len(texts) == 3


@pytest.mark.parametrize("sections_of", [mail_sections, chat_sections], ids=["email", "chat"])
def test_workflow_sections_are_operation_specific(sections_of):
    _, _, sections = sections_of()
    assert len(set(sections.values())) == 3


@pytest.mark.parametrize("verb", ["write", "edit", "analyze"])
@pytest.mark.parametrize("channel", LOCAL_CHANNELS)
def test_message_craft_has_grounded_examples_and_operation_boundaries(verb, channel):
    reference = PIPELINE / "message" / verb / f"references/{channel}.md"
    assert_message_craft(reference.read_text(), verb, channel, "##")


@pytest.mark.parametrize("verb", ["write", "edit", "analyze"])
def test_email_craft_has_grounded_examples_and_operation_boundaries(verb):
    _, _, sections = mail_sections()
    assert_message_craft(sections[verb], verb, "email", "###")


@pytest.mark.parametrize("verb", ["write", "edit", "analyze"])
def test_chat_craft_has_grounded_examples_and_operation_boundaries(verb):
    _, _, sections = chat_sections()
    assert_message_craft(sections[verb], verb, "chat", "###")


def assert_message_craft(raw, verb, channel, level):
    """Check one operation's craft text for a channel; `level` is the heading mark of its subsections."""
    text = " ".join(raw.split()).lower()
    assert 40 <= len(raw.splitlines()) <= 90
    assert raw.count("\nQA:") == 1
    for marker in (
        f"{level} Craft decisions", f"{level} Worked example", "Fictional material:",
        "Why:", "Retain:", "Counterexample:", "QA evidence:",
    ):
        assert marker in raw
    for concept in CRAFT[channel]:
        assert concept in text
    for source in ("writing-constitution", "revision-guide"):
        assert (
            "https://github.com/coji/natural-japanese/blob/v1.5.0/"
            f"skills/natural-japanese/references/{source}.md"
        ) in text
    assert "local adaptation" in text and "examples" in text
    assert "not upstream" in text or "no upstream" in text
    example = raw.split(f"{level} Worked example", 1)[1].split("Retain:", 1)[0]
    output = {"write": "Draft", "edit": "Revision", "analyze": "Finding:"}[verb]
    assert example.index("Fictional material:") < example.index(output)
    if verb == "edit":
        for protection in ("authorized changes", "protect intent", "no-op"):
            assert protection in text
    if verb == "analyze":
        for protection in ("quote", "evidence", "mismatch", "consequence", "replacement"):
            assert protection in text
        assert "Revision:" not in example and "Draft:" not in example
    assert "eval-rubric.md" not in text and "scripts/lint.py" not in text


def test_mail_shared_section_holds_only_the_plain_text_rule():
    _, shared, _ = mail_sections()
    assert " ".join(shared.split()) == MAIL_PLAIN_TEXT_RULE


def test_mail_message_workflow_is_listed_and_names_the_message_leaves():
    validator = load_validator()
    assert validator.WRITER_WORKFLOW_DIRS["mail-message"] == "mail/message"
    assert MAIL_MESSAGE == (
        HERMES / "profiles/writer/skills" / validator.WRITER_WORKFLOW_DIRS["mail-message"] / "SKILL.md")
    text, _, _ = mail_sections()
    data = yaml.safe_load(text.split("---", 2)[1])
    assert data["name"] == "mail-message"
    assert data["description"].startswith("Email, a new mail or a reply:")
    assert "Not chat messages or promotional mail" in " ".join(data["description"].split())
    assert (data["version"], data["author"], data["license"]) == ("1.0.0", "CraftSamo", "MIT")
    assert data["metadata"]["hermes"]["category"] == "writing"
    assert data["metadata"]["hermes"]["tags"] == ["writing", "mail", "message"]
    for verb in OPERATION_HEADINGS:
        assert f"`{verb}-message`" in text
    intro = " ".join(text.split("# Email", 1)[1].split(MAIL_SHARED_HEADING, 1)[0].split())
    assert 'Apply "Emails" and the section for the current operation only.' in intro
    assert "holds loading and recovery rules, not mail craft" in intro
    block = " ".join(text.split("<ReadBeforeWork>", 1)[1].split("</ReadBeforeWork>", 1)[0].split())
    assert "${HERMES_SKILL_DIR}/../../pipeline/SKILL.md" in block
    assert "A Client reading a form, reference or workflow for briefing" in block
    assert "mail rules" in block


def test_chat_message_workflow_is_listed_and_names_the_message_leaves():
    validator = load_validator()
    assert validator.WRITER_WORKFLOW_DIRS["chat-message"] == "chat/message"
    assert CHAT_MESSAGE == (
        HERMES / "profiles/writer/skills" / validator.WRITER_WORKFLOW_DIRS["chat-message"] / "SKILL.md")
    text, shared, _ = chat_sections()
    assert shared is None
    data = yaml.safe_load(text.split("---", 2)[1])
    assert data["name"] == "chat-message"
    assert data["description"].startswith("Chat message, usually a reply:")
    assert "Not email or social posts" in " ".join(data["description"].split())
    assert (data["version"], data["author"], data["license"]) == ("1.0.0", "CraftSamo", "MIT")
    assert data["metadata"]["hermes"]["category"] == "writing"
    assert data["metadata"]["hermes"]["tags"] == ["writing", "chat", "message"]
    for verb in OPERATION_HEADINGS:
        assert f"`{verb}-message`" in text
    intro = " ".join(text.split("# Chat", 1)[1].split(OPERATION_HEADINGS["write"], 1)[0].split())
    assert "Apply the section for the current operation only." in intro
    assert "holds loading and recovery rules, not chat craft" in intro
    block = " ".join(text.split("<ReadBeforeWork>", 1)[1].split("</ReadBeforeWork>", 1)[0].split())
    assert "${HERMES_SKILL_DIR}/../../pipeline/SKILL.md" in block
    assert "A Client reading a form, reference or workflow for briefing" in block
    assert "chat rules" in block
