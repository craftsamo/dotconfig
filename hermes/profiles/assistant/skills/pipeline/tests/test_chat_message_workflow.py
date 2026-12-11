"""A chat message has its own workflow: Writer's chat message, then copy-ready text, or a send when the user says so."""

import re
import unittest

import hermes_yaml as yaml

from _entries import KERNEL, technic, workflow

SEND_TOOLS = ("telegram_message_send", "discord_message_send", "whatsapp_message_send", "signal_message_send",
              "telegram_file_send", "discord_file_send", "whatsapp_file_send", "signal_file_send", "send_message")
TECHNIC_ROOT = "${HERMES_SKILL_DIR}/../../../technic"


def text(path):
    return " ".join(path.read_text().split())


def chat_message():
    return text(workflow("chat-message") / "SKILL.md")


def section(body, heading, next_heading=None):
    """The flattened text under `## heading`, up to the next heading when one is named."""
    tail = body.split(f"## {heading} ", 1)[1]
    return tail.split(f"## {next_heading} ", 1)[0] if next_heading else tail


def frontmatter(path):
    return yaml.safe_load(path.read_text().split("---\n", 2)[1])


class ChatMessageWorkflowTest(unittest.TestCase):
    def test_frontmatter_names_the_workflow(self):
        data = frontmatter(workflow("chat-message") / "SKILL.md")
        self.assertEqual(data["name"], "chat-message")
        self.assertTrue(data["description"].startswith("Chat message: settle, commission and accept"))
        self.assertIn("hand over copy-ready text, or send it when the user says so", data["description"])
        self.assertTrue(data["description"].endswith("Not email or social posts."))
        self.assertEqual(data["version"], "1.0.0")
        self.assertEqual(data["author"], "CraftSamo")
        self.assertEqual(data["license"], "MIT")
        self.assertEqual(data["metadata"]["hermes"], {"category": "pipeline", "tags": ["chat", "message", "writing"]})

    def test_read_before_work_recovers_the_kernel_and_the_workflow(self):
        raw = (workflow("chat-message") / "SKILL.md").read_text()
        block = " ".join(re.search(r"<ReadBeforeWork>(.*?)</ReadBeforeWork>", raw, re.S)[1].split())
        self.assertEqual(re.findall(r"skill_view\([^)]*\)", block), ['skill_view(name="assistant-pipeline")'])
        self.assertIn("use read_file on `${HERMES_SKILL_DIR}/../../../pipeline/SKILL.md`.", block)
        self.assertIn("Recover this workflow and its own references from ${HERMES_SKILL_DIR} likewise.", block)

    def test_header_names_the_writer_type_channel_and_qa(self):
        self.assertIn("Writer type `message` (channel `chat`) · QA `prose`", chat_message())

    def test_workflow_requires_writer_commissioning_alone(self):
        body = chat_message()
        call = 'skill_view(name="writer-commissioning")'
        self.assertEqual(body.count(call), 1)
        self.assertIn(f"(its file is `{TECHNIC_ROOT}/writer-commissioning/SKILL.md`)", body)
        self.assertIn("this workflow holds what a chat message adds, in Plan and in Execute.", body)
        self.assertNotIn("article-commissioning", body)

    def test_use_briefs_the_chat_channel_and_covers_edit_and_analysis(self):
        use = section(chat_message(), "Use", "Client decisions")
        self.assertIn("a reply to one they received, or a new one", use)
        self.assertIn("revising or assessing a chat message the user wrote is this workflow too, with an edit or "
                      "an analysis through Writer's `chat-message` workflow", use)
        self.assertIn("Commission it (write, edit or analyze) with `channel: chat`: Writer then applies its chat "
                      "rules.", use)

    def test_use_prepares_a_reply_with_the_message_reply_technic_only(self):
        use = section(chat_message(), "Use", "Client decisions")
        self.assertIn('the "Prepare" section of the `message-reply` technic '
                      f'(`skill_view(name="message-reply")`; its file is `{TECHNIC_ROOT}/message-reply/SKILL.md`).',
                      use)
        self.assertNotIn("drafting", use)

    def test_only_sanitized_context_reaches_writer(self):
        use = section(chat_message(), "Use", "Client decisions")
        self.assertIn("The technic's Safety rules hold for the brief too: Writer gets only the context the "
                      "reply needs, summarized, never raw registry records.", use)
        self.assertLess(use.index("message-reply/SKILL.md"), use.index("The technic's Safety rules"))
        self.assertLess(use.index("The technic's Safety rules"), use.index("Interpreting a received message"))

    def test_use_leaves_interpretation_mail_and_posts_elsewhere(self):
        use = section(chat_message(), "Use", "Client decisions")
        self.assertIn("Interpreting a received message with no reply to write stays with that technic in Chat.", use)
        self.assertIn("A mail is the `mail-message` workflow and an X post the `x-post` workflow; any other social "
                      "post has no Writer workflow, so the Assistant writes it itself, following the section "
                      "\"When no Writer workflow serves the deliverable\" of `writer-commissioning`.", use)

    def test_client_decisions_add_the_four_chat_decisions_in_order(self):
        decisions = section(chat_message(), "Client decisions", "Acceptance")
        self.assertTrue(decisions.startswith("Beyond what every writing job settles:"))
        bullets = ("- **The message answered.**", "- **Variants.**", "- **The user's own draft.**",
                   "- **Where it goes.**")
        for bullet in bullets:
            self.assertEqual(decisions.count(bullet), 1, bullet)
        self.assertEqual(sorted(bullets, key=decisions.index), list(bullets))

    def test_the_brief_takes_supplied_context_first_and_never_the_whole_history(self):
        decisions = section(chat_message(), "Client decisions", "Acceptance")
        answered = decisions.split("- **The message answered.**", 1)[1].split("- **Variants.**", 1)[0]
        self.assertIn("the brief carries the part of the exchange the reply needs, taken from what the user "
                      "supplied", answered)
        self.assertIn("or read through its account's tools when that is not enough", answered)
        self.assertIn("never the whole history", answered)

    def test_variants_are_one_to_three_for_a_reply_in_the_users_voice(self):
        decisions = section(chat_message(), "Client decisions", "Acceptance")
        variants = decisions.split("- **Variants.**", 1)[1].split("- **The user's own draft.**", 1)[0]
        self.assertIn("For a reply, Writer drafts 1–3 variants (e.g. concise / warm / firm) in the user's voice, "
                      "reflecting the interpretation.", variants)

    def test_writer_edits_the_users_own_draft_and_keeps_one_that_works(self):
        decisions = section(chat_message(), "Client decisions", "Acceptance")
        draft = decisions.split("- **The user's own draft.**", 1)[1].split("- **Where it goes.**", 1)[0]
        self.assertIn('For "does this work?" about a draft the user wrote, Writer edits it', draft)
        self.assertIn("the draft is the edit's `source`, and its `changes` are only what keeps the draft from "
                      "working for the purpose and stance the user settled", draft)
        self.assertIn("A draft that already works comes back unchanged.", draft)

    def test_where_it_goes_is_the_text_alone_or_a_send_the_user_asked_for(self):
        decisions = section(chat_message(), "Client decisions", "Acceptance")
        where = decisions.split("- **Where it goes.**", 1)[1]
        self.assertIn("The text alone, for the user to send, or sent by you when the user says so", where)
        self.assertIn("a reply or a new message alike", where)
        self.assertIn("then which account when more than one is set up, and which chat.", where)
        self.assertIn("Sending needs an account whose own tools can send there; without one, the text alone.", where)

    def test_acceptance_checks_the_text_to_send_and_takes_an_analysis_as_a_report(self):
        acceptance = section(chat_message(), "Acceptance", "Hand off")
        self.assertTrue(acceptance.startswith("Beyond the acceptance of `writer-commissioning`"))
        self.assertIn("a written or edited message comes back as exactly the text to send, one per variant",
                      acceptance)
        self.assertIn("a reply answers the message it names with the stance the user settled", acceptance)
        self.assertIn("an analysis comes back as a report with no replacement message.", acceptance)

    def test_hand_off_points_to_the_copy_ready_output(self):
        hand_off = section(chat_message(), "Hand off", "Copy-ready output")
        self.assertIn('A written or edited message ends with copy-ready blocks, as "Copy-ready output" below says.',
                      hand_off)

    def test_hand_off_answers_a_does_this_work_question_first(self):
        hand_off = section(chat_message(), "Hand off", "Copy-ready output")
        self.assertIn('When the user asks "does this work?" about their own draft, answer that first and give one '
                      "revised version.", hand_off)

    def test_hand_off_says_a_draft_that_works_needs_no_revision(self):
        hand_off = section(chat_message(), "Hand off", "Copy-ready output")
        self.assertIn("When Writer's edit left the draft unchanged, the answer is that it works, with no revised "
                      "version.", hand_off)

    def test_hand_off_never_sends_on_its_own(self):
        hand_off = section(chat_message(), "Hand off", "Copy-ready output")
        self.assertIn("**Never send on your own.** The user approves the final text; send it only when they tell "
                      "you to send that text through that account, else the user sends it.", hand_off)
        self.assertIn("A WhatsApp, Signal, Discord or Telegram reply the user tells you to send goes through that "
                      'account\'s tools, under `skill_view(name="account-operations")`.', hand_off)

    def test_an_analysis_ends_with_the_report_and_sends_nothing(self):
        hand_off = section(chat_message(), "Hand off", "Copy-ready output")
        self.assertIn("An analysis ends with the accepted report and sends nothing.", hand_off)

    def test_copy_ready_output_gives_each_variant_its_own_block_of_exactly_the_text_to_send(self):
        output = section(chat_message(), "Copy-ready output")
        self.assertIn("Put every variant in its own fenced block tagged `text`, holding exactly the text to send",
                      output)
        self.assertIn("Label it on the line above", output)
        self.assertIn("no Markdown inside the block", output)
        self.assertIn("If the text itself contains three backticks, fence it with four.", output)
        self.assertIn("Put the interpretation first, the variants after it", output)
        self.assertIn("a long reply becomes one file delivered by path instead", output)
        self.assertIn("````markdown", output)

    def test_workflow_names_no_send_tool(self):
        body = chat_message()
        for send in SEND_TOOLS:
            self.assertNotIn(send, body)

    def test_the_technics_it_names_exist_under_those_names(self):
        for name in ("message-reply", "writer-commissioning"):
            self.assertEqual(frontmatter(technic(name) / "SKILL.md")["name"], name)


class MessageReplyRoutingTest(unittest.TestCase):
    def test_message_reply_description_interprets_and_leaves_a_reply_to_the_workflows(self):
        description = frontmatter(technic("message-reply") / "SKILL.md")["description"]
        self.assertTrue(description.startswith("Use when the user brings a message they received (Telegram, DM, "
                                               "email, chat) to interpret:"))
        self.assertIn("the chat-message or mail-message workflow", description)
        self.assertIn("It never sends on its own.", description)
        self.assertNotIn("draft copy-ready replies", description)

    def test_message_reply_intro_interprets_and_names_the_workflow_for_a_reply(self):
        body = text(technic("message-reply") / "SKILL.md")
        self.assertIn("explain what it means, never send on your own", body)
        self.assertIn("`chat-message` for a chat message, `mail-message` for a mail", body)
        self.assertIn("which uses the Prepare section below", body)
        self.assertIn('`writer-commissioning` (`skill_view(name="writer-commissioning")`)', body)

    def test_message_reply_keeps_the_preparation_and_safety_only(self):
        body = text(technic("message-reply") / "SKILL.md")
        for heading in ("## Prepare", "## Safety"):
            self.assertEqual(body.count(heading), 1, heading)
        for heading in ("## Draft", "## Copy-ready output"):
            self.assertNotIn(heading, body)
        self.assertNotIn("**Never send on your own.**", body)
        self.assertNotIn("Draft 1–3 variants", body)

    def test_the_kernel_sends_a_chat_message_or_a_mail_to_its_workflow(self):
        raw = (KERNEL / "SKILL.md").read_text()
        chat = " ".join(re.search(r"^<Chat>\n(.*?)^</Chat>$", raw, re.S | re.M)[1].split())
        self.assertIn("**A received message** to interpret", chat)
        self.assertIn('`skill_view(name="message-reply")`', chat)
        self.assertIn("A chat message or a mail to write or answer", chat)
        self.assertIn("`chat-message` or `mail-message`", chat)
        kernel = text(KERNEL / "SKILL.md")
        self.assertNotIn("A received message** to interpret, or a chat message to answer", kernel)
        # The tier table names the same inline work as the Chat bullet.
        self.assertIn("a received message to interpret,", kernel)
        self.assertNotIn("or a chat message to answer", kernel)
        # Interpreting is the inline work left; a reply is a writing job.
        self.assertIn("received messages to interpret", kernel)
        self.assertNotIn("message replies", kernel)


if __name__ == "__main__":
    unittest.main()
