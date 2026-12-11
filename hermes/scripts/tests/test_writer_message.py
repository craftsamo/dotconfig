"""Message text contracts preserve intent without implying sending or UI work."""

import importlib.util
from pathlib import Path
import re

import pytest
import hermes_yaml as yaml


HERMES = Path(__file__).resolve().parents[2]
PIPELINE = HERMES / "profiles/writer/skills/pipeline"
MAIL_MESSAGE = HERMES / "profiles/writer/skills/mail/message/SKILL.md"
CHAT_MESSAGE = HERMES / "profiles/writer/skills/chat/message/SKILL.md"
INPUTS_HEADING = "## Inputs"
MAIL_SHARED_HEADING = "## Emails"
MAIL_PLAIN_TEXT_RULE = (
    "Write the body as plain text. Do not assume Markdown or HTML will render: "
    "emphasis, lists and links stay plain text, and a link is written as its full URL."
)
OPERATION_HEADINGS = {
    "write": "## Write",
    "edit": "## Edit",
    "analyze": "## Analyze",
}
RULES_HEADING = "### Message rules"
CRAFT = {
    "email": ("subject", "sender stance", "requested reply", "refusal"),
    "chat": ("contextual unit", "referents", "greeting"),
}
# What the former message leaves held, as the closing rules block both message workflows share.
MESSAGE_RULES_ANCHORS = {
    "write": (
        "Stance: if a reply's accept, decline or commitment is undecided, ask rather than choosing it",
        "politeness or warmth must not add an apology, admission, agreement, deadline or promise",
        "keep sensitive details and unnecessary private context out of both the text and the report.",
        "Do not hide review notes in HTML comments.",
        "A timeout does not prove failure or non-delivery",
        "Drafting never sends or edits a live message; the message was not sent.",
    ),
    "edit": (
        "Do not change a refusal to a delay, a possibility to a promise, or uncertainty to a definite state",
        'Shortening must not turn "result unknown" into "not sent"',
        "compare the revision with the original, including untouched fields",
        "do not send, recall or edit a live or already sent message.",
        "Do not imply that any message was sent or recalled.",
    ),
    "analyze": (
        "Do not claim to know how the recipient feels, diagnose the sender, or assign unstated motives.",
        "do not quote private details beyond what the analysis needs or leak secrets into the report.",
        "Reply: do not compose an unsolicited reply, change a system or send anything.",
        "The report needs no new greeting, apology, requested action or replacement reply",
        "the analysis grants no sending authority.",
    ),
}


def load_validator():
    spec = importlib.util.spec_from_file_location(
        "message_validator", HERMES / "scripts/validate-profile-skills.py")
    validator = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(validator)
    return validator


def flat_text(text):
    return " ".join(text.split())


def workflow_sections(path, shared_heading=None):
    """The workflow text, its inputs, its shared section (None without one) and one section body
    per operation, split at the `## ` headings."""
    text = path.read_text()
    headings = [INPUTS_HEADING, *([shared_heading] if shared_heading else []), *OPERATION_HEADINGS.values()]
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
        parts[INPUTS_HEADING],
        parts[shared_heading] if shared_heading else None,
        {verb: parts[heading] for verb, heading in OPERATION_HEADINGS.items()},
    )


def mail_sections():
    return workflow_sections(MAIL_MESSAGE, MAIL_SHARED_HEADING)


def chat_sections():
    return workflow_sections(CHAT_MESSAGE)


def split_rules(section):
    """An operation's craft text and its closing `### Message rules` block."""
    assert section.count(f"\n{RULES_HEADING}\n") == 1
    craft, rules = section.split(f"\n{RULES_HEADING}\n")
    return craft, rules


def test_message_generic_rules_live_in_the_kernel():
    kernel = flat_text((PIPELINE / "SKILL.md").read_text())
    for rule in (
        "Politeness or warmth does not add an apology, agreement, promise or stance the requester did not decide.",
        "shortening never turns a possibility into a promise or a hedge into a guarantee",
        "never overwrite the source or edit a live, published or sent original.",
        "Text changed after approval needs renewed approval of this version",
        "A bounded question does not require a full writing brief.",
        "Text alone does not establish a reader's reaction, the sender's intent or motive",
        "The analysis is a report, not a new text",
    ):
        assert rule in kernel, rule


@pytest.mark.parametrize("verb", OPERATION_HEADINGS)
def test_message_rules_block_is_the_same_in_mail_and_chat(verb):
    mail = mail_sections()[3][verb]
    chat = chat_sections()[3][verb]
    mail_rules = split_rules(mail)[1]
    chat_rules = split_rules(chat)[1]
    assert mail_rules.strip() and mail_rules == chat_rules
    assert mail.endswith(mail_rules) and chat.endswith(chat_rules)
    assert [line for line in mail_rules.splitlines() if line.startswith("#")] == []


@pytest.mark.parametrize("verb", OPERATION_HEADINGS)
def test_message_rules_keep_stance_protection_and_the_sending_boundary(verb):
    rules = flat_text(split_rules(mail_sections()[3][verb])[1])
    for anchor in MESSAGE_RULES_ANCHORS[verb]:
        assert anchor in rules, (verb, anchor)


@pytest.mark.parametrize("sections_of", [mail_sections, chat_sections], ids=["email", "chat"])
def test_workflow_sections_are_operation_specific(sections_of):
    sections = sections_of()[3]
    assert len(set(sections.values())) == 3
    assert len({split_rules(section)[0] for section in sections.values()}) == 3
    assert len({split_rules(section)[1] for section in sections.values()}) == 3


@pytest.mark.parametrize("sections_of", [mail_sections, chat_sections], ids=["email", "chat"])
def test_inputs_lead_each_operation_and_mark_the_required_fields(sections_of):
    _, inputs, _, _ = sections_of()
    assert [line for line in inputs.splitlines() if line.startswith("**")] == [
        "**Write**", "**Edit**", "**Analyze**",
    ]
    assert "The channel is this workflow, so it is not an input." in flat_text(inputs)
    _, write, edit, analyze = re.split(r"\*\*(?:Write|Edit|Analyze)\*\*", inputs)
    for field in ("recipient", "purpose"):
        assert f"- `{field}` (required)" in write, field
    assert "(required)" not in edit and "(required)" not in analyze
    for field in ("context", "stance", "action", "state", "available_actions"):
        assert f"`{field}`" in write, field
    assert "`context`" in analyze


@pytest.mark.parametrize("verb", OPERATION_HEADINGS)
def test_email_craft_has_grounded_examples_and_operation_boundaries(verb):
    assert_message_craft(split_rules(mail_sections()[3][verb])[0], verb, "email")


@pytest.mark.parametrize("verb", OPERATION_HEADINGS)
def test_chat_craft_has_grounded_examples_and_operation_boundaries(verb):
    assert_message_craft(split_rules(chat_sections()[3][verb])[0], verb, "chat")


def assert_message_craft(raw, verb, channel):
    """Check one operation's craft text (before its rules block) for a channel."""
    text = " ".join(raw.split()).lower()
    assert 40 <= len(raw.splitlines()) <= 90
    assert raw.count("\nQA:") == 1
    for marker in (
        "### Craft decisions", "### Worked example", "Fictional material:",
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
    example = raw.split("### Worked example", 1)[1].split("Retain:", 1)[0]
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
    _, _, shared, _ = mail_sections()
    assert " ".join(shared.split()) == MAIL_PLAIN_TEXT_RULE


def test_chat_workflow_has_no_shared_section():
    assert chat_sections()[2] is None


def test_mail_message_workflow_is_listed_and_holds_the_message_operations():
    validator = load_validator()
    assert validator.WRITER_WORKFLOW_DIRS["mail-message"] == "mail/message"
    assert MAIL_MESSAGE == (
        HERMES / "profiles/writer/skills" / validator.WRITER_WORKFLOW_DIRS["mail-message"] / "SKILL.md")
    text, _, _, _ = mail_sections()
    data = yaml.safe_load(text.split("---", 2)[1])
    assert data["name"] == "mail-message"
    assert data["description"].startswith("Email, a new mail or a reply:")
    assert "Not chat messages or promotional mail" in " ".join(data["description"].split())
    assert (data["version"], data["author"], data["license"]) == ("2.0.0", "CraftSamo", "MIT")
    assert data["metadata"]["hermes"]["category"] == "writing"
    assert data["metadata"]["hermes"]["tags"] == ["writing", "mail", "message"]
    intro = " ".join(text.split("# Email", 1)[1].split(INPUTS_HEADING, 1)[0].split())
    assert "The kernel's Write, Edit and Analyze procedures apply" in intro
    assert 'Apply "Emails" and the section for the current operation only.' in intro
    assert "holds loading and recovery rules, not mail craft" in intro
    block = " ".join(text.split("<ReadBeforeWork>", 1)[1].split("</ReadBeforeWork>", 1)[0].split())
    assert "${HERMES_SKILL_DIR}/../../pipeline/SKILL.md" in block
    assert "A Client reading this workflow for briefing does not execute this procedure" in block


def test_chat_message_workflow_is_listed_and_holds_the_message_operations():
    validator = load_validator()
    assert validator.WRITER_WORKFLOW_DIRS["chat-message"] == "chat/message"
    assert CHAT_MESSAGE == (
        HERMES / "profiles/writer/skills" / validator.WRITER_WORKFLOW_DIRS["chat-message"] / "SKILL.md")
    text, _, shared, _ = chat_sections()
    assert shared is None
    data = yaml.safe_load(text.split("---", 2)[1])
    assert data["name"] == "chat-message"
    assert data["description"].startswith("Chat message, usually a reply:")
    assert "Not email or social posts" in " ".join(data["description"].split())
    assert (data["version"], data["author"], data["license"]) == ("2.0.0", "CraftSamo", "MIT")
    assert data["metadata"]["hermes"]["category"] == "writing"
    assert data["metadata"]["hermes"]["tags"] == ["writing", "chat", "message"]
    intro = " ".join(text.split("# Chat", 1)[1].split(INPUTS_HEADING, 1)[0].split())
    assert "The kernel's Write, Edit and Analyze procedures apply" in intro
    assert "Apply the section for the current operation only." in intro
    assert "holds loading and recovery rules, not chat craft" in intro
    block = " ".join(text.split("<ReadBeforeWork>", 1)[1].split("</ReadBeforeWork>", 1)[0].split())
    assert "${HERMES_SKILL_DIR}/../../pipeline/SKILL.md" in block
    assert "A Client reading this workflow for briefing does not execute this procedure" in block
