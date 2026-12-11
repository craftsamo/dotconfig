"""The Gmail draft technic holds what saving a mail as a draft adds, and none of the plugin skill's mechanics."""

import unittest

import hermes_yaml as yaml

from _entries import technic

# What `google-tools:gmail` states: limits, reply mechanics, clipping sizes and parameters.
PLUGIN_MECHANICS = ("20,000", "25 MiB", "Re: ", "reply_to", "message_id", "page_token", "include_spam_trash")
PLUGIN_CALL = 'skill_view(name="google-tools:gmail")'


def gmail_draft():
    return " ".join((technic("gmail-draft") / "SKILL.md").read_text().split())


def section(body, heading, next_heading=None):
    """The flattened text under `## heading`, up to the next heading when one is named."""
    tail = body.split(f"## {heading} ", 1)[1]
    return tail.split(f"## {next_heading} ", 1)[0] if next_heading else tail


class GmailDraftTechnicTest(unittest.TestCase):
    def test_frontmatter_names_the_technic(self):
        data = yaml.safe_load((technic("gmail-draft") / "SKILL.md").read_text().split("---\n", 2)[1])
        self.assertEqual(data["name"], "gmail-draft")
        self.assertTrue(data["description"].startswith("Use to save an accepted email as an unsent Gmail draft"))
        self.assertTrue(data["description"].endswith("How each Gmail tool is called is google-tools:gmail."))
        self.assertEqual(data["version"], "1.0.0")
        self.assertEqual(data["author"], "CraftSamo")
        self.assertEqual(data["license"], "MIT")
        self.assertEqual(data["metadata"]["hermes"], {"tags": ["gmail", "mail", "draft"], "category": "technic"})

    def test_it_loads_the_plugin_skill_before_the_first_call(self):
        body = gmail_draft()
        self.assertIn("load `skill_view(name=\"google-tools:gmail\")` before the first call; it is not repeated "
                      "here.", body)
        self.assertEqual(body.count(PLUGIN_CALL), 1)
        self.assertLess(body.index(PLUGIN_CALL), body.index("## Contract"))
        self.assertIn("The `mail-message` workflow owns what the mail says and to whom.", body)

    def test_contract_holds_the_three_rules(self):
        contract = section(gmail_draft(), "Contract", "Before saving")
        for phrase in ("**Only a draft.** The save makes or replaces an unsent draft; sending is a separate "
                       "request, under `account-operations`.",
                       "**Only the accepted mail.** The subject and the body are Writer's, as accepted; a "
                       "wording change goes back to Writer, never edited here.",
                       "**Plain text.** The body is saved as written, without `html`."):
            self.assertIn(phrase, contract)

    def test_before_saving_settles_the_request_account_target_and_mail(self):
        before = section(gmail_draft(), "Before saving", "Save")
        self.assertIn("1. The user asked for the mail as a Gmail draft; the save asks through its card, as "
                      "`account-operations` says for a write.", before)
        self.assertIn("2. Which account when more than one is set up, and a new draft or the named one to "
                      "replace.", before)
        self.assertIn("3. What the `mail-message` workflow settled: the recipients, the subject, the "
                      "attachments and, for a reply, the mail answered.", before)

    def test_a_replacement_takes_what_the_user_did_not_change_from_the_draft_as_read(self):
        before = section(gmail_draft(), "Before saving", "Save")
        self.assertIn('A replacement holds the whole draft again (`google-tools:gmail` "Drafts"), so every '
                      "recipient, attachment and the reply link the user did not ask to change are taken from "
                      "the draft as read", before)

    def test_a_replacement_stops_when_a_field_cannot_be_given_again(self):
        before = section(gmail_draft(), "Before saving", "Save")
        self.assertIn("when one cannot be given again (an attachment with no file in the upload folders, a "
                      "reply whose answered mail cannot be named), stop and ask.", before)

    def test_save_records_the_draft_id(self):
        save = section(gmail_draft(), "Save", "Prove it saved")
        self.assertIn("Create the draft, or replace the named one", save)
        self.assertIn("record the `draft_id` it returns.", save)

    def test_the_proof_compares_attachments_and_the_replys_thread(self):
        prove = section(gmail_draft(), "Prove it saved", "Recovery")
        self.assertIn("1. Read the saved draft and compare its subject, recipients, body and attachments with "
                      "the accepted mail, and for a reply that the draft sits in the answered mail's thread.",
                      prove)

    def test_the_proof_reports_what_it_does_not_cover_as_unverified(self):
        prove = section(gmail_draft(), "Prove it saved", "Recovery")
        self.assertIn("2. A clipped body proves only what it shows, and what the read does not return is not "
                      "proved: report both as unverified.", prove)
        for outcome in ("`draft-created`", "`draft-replaced`", "`save-uncertain`", "`blocked`"):
            self.assertIn(outcome, prove)
        self.assertIn("with the `draft_id`, what was compared and what stays unverified.", prove)

    def test_a_retry_waits_for_the_user(self):
        recovery = section(gmail_draft(), "Recovery")
        self.assertIn("follow the plugin skill's drafts rules, and save again only when the user says so, as "
                      "`account-operations` says after an uncertain outcome", recovery)
        self.assertIn("when several drafts could be the one, stop and ask.", recovery)

    def test_it_repeats_nothing_of_the_plugin_skill(self):
        body = gmail_draft()
        for mechanic in PLUGIN_MECHANICS:
            with self.subTest(mechanic=mechanic):
                self.assertNotIn(mechanic, body)


if __name__ == "__main__":
    unittest.main()
