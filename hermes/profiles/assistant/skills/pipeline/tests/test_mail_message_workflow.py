"""An email has its own workflow: Writer's mail, then the text itself or a Gmail draft saved by the technic."""

import re
import unittest

import hermes_yaml as yaml

from _entries import KERNEL, technic, workflow

# The sentence `message-reply` held before the workflow took it over.
SUBJECT_BLOCK = "An email gets a separate `text` block for the subject, then the body."
CHAT_BULLET = ('- **A received message** to interpret, or a chat message to answer ("what does this mean?", '
               'help replying, "does this work?") — `skill_view(name="message-reply")`. A mail to write or '
               'answer is the `mail-message` workflow.')
REPLY_DESCRIPTION = (
    "Use when the user brings a message they received (Telegram, DM, email, chat) to interpret, or a chat "
    "message to answer: resolve the sender in the workspace registry, scope the context, and draft "
    "copy-ready replies in the user's voice. A mail to write or answer is the mail-message workflow, which "
    "uses this skill's preparation. It never sends on its own."
)
TECHNIC_ROOT = "${HERMES_SKILL_DIR}/../../../technic"


def text(path):
    return " ".join(path.read_text().split())


def mail_message():
    return text(workflow("mail-message") / "SKILL.md")


def section(body, heading, next_heading=None):
    """The flattened text under `## heading`, up to the next heading when one is named."""
    tail = body.split(f"## {heading} ", 1)[1]
    return tail.split(f"## {next_heading} ", 1)[0] if next_heading else tail


def frontmatter(path):
    return yaml.safe_load(path.read_text().split("---\n", 2)[1])


class MailMessageWorkflowTest(unittest.TestCase):
    def test_frontmatter_names_the_workflow(self):
        data = frontmatter(workflow("mail-message") / "SKILL.md")
        self.assertEqual(data["name"], "mail-message")
        self.assertTrue(data["description"].startswith("Mail message: settle, commission and accept"))
        self.assertIn("save it as a Gmail draft; sending stays the user's", data["description"])
        self.assertEqual(data["version"], "1.0.0")
        self.assertEqual(data["author"], "CraftSamo")
        self.assertEqual(data["license"], "MIT")
        self.assertEqual(data["metadata"]["hermes"], {"category": "pipeline", "tags": ["mail", "message", "writing"]})

    def test_read_before_work_recovers_the_kernel_and_the_workflow(self):
        raw = (workflow("mail-message") / "SKILL.md").read_text()
        block = " ".join(re.search(r"<ReadBeforeWork>(.*?)</ReadBeforeWork>", raw, re.S)[1].split())
        self.assertEqual(re.findall(r"skill_view\([^)]*\)", block), ['skill_view(name="assistant-pipeline")'])
        self.assertIn("use read_file on `${HERMES_SKILL_DIR}/../../../pipeline/SKILL.md`.", block)
        self.assertIn("Recover this workflow and its own references from ${HERMES_SKILL_DIR} likewise.", block)

    def test_header_names_the_writer_type_channel_and_qa(self):
        self.assertIn("Writer type `message` (channel `email`) · QA `prose`", mail_message())

    def test_workflow_requires_writer_commissioning_alone(self):
        body = mail_message()
        call = 'skill_view(name="writer-commissioning")'
        self.assertEqual(body.count(call), 1)
        self.assertIn(f"(its file is `{TECHNIC_ROOT}/writer-commissioning/SKILL.md`)", body)
        self.assertIn("this workflow is the type leaf for an email and holds what it adds, in Plan and in "
                      "Execute.", body)
        self.assertNotIn("article-commissioning", body)

    def test_use_briefs_the_email_channel_and_covers_edit_and_analysis(self):
        use = section(mail_message(), "Use", "Client decisions")
        self.assertIn("a new mail, or a reply to one they received", use)
        self.assertIn("revising or assessing a mail the user wrote is this workflow too, with Writer's edit or "
                      "analysis", use)
        self.assertIn("Brief them with `channel: email`: Writer then applies its mail rules, which keep the "
                      "body plain text.", use)

    def test_use_prepares_a_reply_with_the_message_reply_technic_only(self):
        use = section(mail_message(), "Use", "Client decisions")
        self.assertIn('the "Prepare" section of the `message-reply` technic '
                      f'(`skill_view(name="message-reply")`; its file is `{TECHNIC_ROOT}/message-reply/SKILL.md`)',
                      use)
        self.assertIn("its drafting is not this workflow's.", use)

    def test_only_sanitized_context_reaches_writer(self):
        use = section(mail_message(), "Use", "Client decisions")
        self.assertIn("The technic's Safety rules hold for the brief too: Writer gets only the context the "
                      "reply needs, summarized, never raw registry records.", use)
        self.assertLess(use.index("its drafting is not this workflow's"), use.index("The technic's Safety rules"))
        self.assertLess(use.index("The technic's Safety rules"), use.index("Interpreting a received mail"))

    def test_use_leaves_interpretation_chat_and_promotion_elsewhere(self):
        use = section(mail_message(), "Use", "Client decisions")
        self.assertIn("Interpreting a received mail with no reply to write stays with that technic in Chat.", use)
        self.assertIn("Chat messages are not this workflow, and promotional mail is the copy family's.", use)

    def test_client_decisions_add_the_six_mail_decisions_in_order(self):
        decisions = section(mail_message(), "Client decisions", "Acceptance")
        self.assertTrue(decisions.startswith("Beyond what every writing job settles:"))
        bullets = ("- **Recipients.**", "- **Subject.**", "- **The mail answered.**", "- **Signature.**",
                   "- **Attachments.**", "- **Where it goes.**")
        for bullet in bullets:
            self.assertEqual(decisions.count(bullet), 1, bullet)
        self.assertEqual(sorted(bullets, key=decisions.index), list(bullets))

    def test_each_client_decision_says_what_the_user_settles(self):
        decisions = section(mail_message(), "Client decisions", "Acceptance")
        for phrase in ("To, Cc and Bcc, settled with the user, never guessed from the mail read.",
                       "Writer invents none.",
                       "Only the files the user names.",
                       "which account when more than one is set up"):
            self.assertIn(phrase, decisions)

    def test_a_reply_needs_no_subject_unless_the_user_wants_one(self):
        decisions = section(mail_message(), "Client decisions", "Acceptance")
        subject = decisions.split("- **Subject.**", 1)[1].split("- **The mail answered.**", 1)[0]
        self.assertIn("Its own field, settled with the text; a reply needs none unless the user wants one.", subject)
        self.assertNotIn("keeps the original's", subject)

    def test_the_brief_takes_supplied_context_first_and_never_the_whole_thread(self):
        decisions = section(mail_message(), "Client decisions", "Acceptance")
        answered = decisions.split("- **The mail answered.**", 1)[1].split("- **Signature.**", 1)[0]
        self.assertIn("the brief carries the part the reply needs, taken from what the user supplied", answered)
        self.assertIn("or read through its account's tools when that is not enough or the reply is saved in "
                      "its thread", answered)
        self.assertIn("never the whole thread", answered)

    def test_a_named_draft_keeps_what_the_user_did_not_change(self):
        decisions = section(mail_message(), "Client decisions", "Acceptance")
        where = decisions.split("- **Where it goes.**", 1)[1]
        self.assertIn("a new draft or a named existing one", where)
        self.assertIn("For a named draft, Writer's edit starts from its text, read first, and the user settles "
                      "what else changes; the rest stays as it is.", where)

    def test_acceptance_checks_a_mail_and_takes_an_analysis_as_a_report(self):
        acceptance = section(mail_message(), "Acceptance", "Hand off")
        self.assertTrue(acceptance.startswith("Beyond the acceptance of `writer-commissioning`"))
        self.assertIn("a written or edited mail comes back with the subject and the body as separate fields, "
                      "the body in plain text", acceptance)
        self.assertIn("a reply answers the mail it names with the stance the user settled", acceptance)
        self.assertIn("an analysis comes back as a report with no replacement mail.", acceptance)

    def test_hand_off_gives_copy_ready_blocks_for_the_text_alone(self):
        hand_off = section(mail_message(), "Hand off")
        self.assertIn("A request for the text alone ends with copy-ready blocks. " + SUBJECT_BLOCK, hand_off)
        self.assertIn("Each block holds exactly the text to paste, with no label, quote marks or notes inside; "
                      "a long mail becomes one file delivered by path.", hand_off)

    def test_hand_off_saves_a_draft_through_the_technic_and_sends_nothing(self):
        hand_off = section(mail_message(), "Hand off")
        self.assertIn("When the user asked for a Gmail draft, save the accepted mail with the `gmail-draft` "
                      'technic (`skill_view(name="gmail-draft")`; its file is '
                      f"`{TECHNIC_ROOT}/gmail-draft/SKILL.md`).", hand_off)
        self.assertIn("Nothing is sent: sending is a separate request, under `account-operations`' rule for "
                      "mail sent in the user's name.", hand_off)

    def test_an_analysis_ends_with_the_report_and_saves_nothing(self):
        hand_off = section(mail_message(), "Hand off")
        self.assertIn("An analysis ends with the accepted report and saves nothing.", hand_off)

    def test_workflow_calls_no_send_tool(self):
        body = mail_message()
        for send in ("google_gmail_send", "google_gmail_draft_create", "google_gmail_draft_edit", "send_message"):
            self.assertNotIn(send, body)

    def test_the_technics_it_names_exist_under_those_names(self):
        for name in ("message-reply", "gmail-draft", "writer-commissioning"):
            self.assertEqual(frontmatter(technic(name) / "SKILL.md")["name"], name)


class MessageReplyRoutingTest(unittest.TestCase):
    def test_message_reply_answers_chat_and_leaves_a_mail_to_the_workflow(self):
        path = technic("message-reply") / "SKILL.md"
        self.assertEqual(frontmatter(path)["description"], REPLY_DESCRIPTION)
        body = text(path)
        self.assertIn("draft replies to chat messages in the user's voice. A mail to write or answer goes to "
                      "the `mail-message` workflow, which uses the Prepare section below.", body)
        self.assertNotIn(SUBJECT_BLOCK, body)
        for heading in ("## Prepare", "## Draft", "## Copy-ready output", "## Safety"):
            self.assertEqual(body.count(heading), 1, heading)

    def test_the_kernel_sends_a_mail_to_the_workflow(self):
        kernel = text(KERNEL / "SKILL.md")
        self.assertIn(" ".join(CHAT_BULLET.split()), kernel)
        self.assertNotIn("A received message** to interpret or answer", kernel)
        # The tier table names the same inline work as the Chat bullet.
        self.assertIn("a received message to interpret or a chat message to answer", kernel)
        self.assertNotIn("a received message to interpret or answer", kernel)


if __name__ == "__main__":
    unittest.main()
