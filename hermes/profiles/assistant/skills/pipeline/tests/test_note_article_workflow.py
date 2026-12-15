"""A note article has its own workflow: Writer's source draft, then the service-drafts technic's gated save on note."""

import unittest

from _entries import technic, workflow

# The sentences of the article technic that the workflow must not repeat.
TECHNIC_SENTENCES = (
    "A purpose need not be a one-sentence sales claim.",
    "Proofreading or typo-only correction releases minimal correction",
    "Compare real examples only when requested",
    "Does the actual text answer the agreed reader's question",
    "Accept a checked no-change result",
)


def text(path):
    return " ".join(path.read_text().split())


def note_article():
    return text(workflow("note-article") / "SKILL.md")


def section(body, heading, next_heading=None):
    """The flattened text under `## heading`, up to the next heading when one is named."""
    tail = body.split(f"## {heading} ", 1)[1]
    return tail.split(f"## {next_heading} ", 1)[0] if next_heading else tail


class NoteArticleWorkflowTest(unittest.TestCase):
    def test_header_names_the_writer_type_platform_and_qa(self):
        body = note_article()
        self.assertIn("Writer type `article` (platform `note`) · QA `prose`", body)

    def test_workflow_loads_both_technics_once_in_order(self):
        body = note_article()
        first = 'skill_view(name="writer-commissioning")'
        second = 'skill_view(name="article-commissioning")'
        self.assertEqual(body.count(first), 1)
        self.assertEqual(body.count(second), 1)
        self.assertLess(body.index(first), body.index(second))
        self.assertIn("this workflow holds what a note article adds, in Plan and in Execute.", body)

    def test_use_briefs_note_and_hands_other_platforms_on(self):
        use = section(note_article(), "Use", "Client decisions")
        self.assertIn("Brief them with `platform: note`", use)
        self.assertIn("X Articles are the `x-article` workflow, Zenn articles the `zenn-article` workflow and "
                      "Substack posts the `substack-article` workflow", use)
        self.assertIn('a blog article has no Writer workflow, so the Assistant writes it itself, following the '
                      'section "When no Writer workflow serves the deliverable" of `writer-commissioning`', use)

    def test_client_decisions_add_the_four_note_decisions(self):
        decisions = section(note_article(), "Client decisions", "Acceptance")
        self.assertTrue(decisions.startswith("Beyond what every article settles"))
        for bullet in ("- **Title.**", "- **Images.**", "- **Browser-only blocks.**", "- **Target.**"):
            self.assertEqual(decisions.count(bullet), 1)
        for phrase in ("never as a `#` line", "a web address is never uploaded", "1280:670",
                       "editor operations", "whole title and body the save replaces", "a paid area"):
            self.assertIn(phrase, decisions)

    def test_an_update_keeps_what_the_draft_already_holds(self):
        decisions = section(note_article(), "Client decisions", "Acceptance")
        # Local files and browser-only blocks are the rules for what is new; an update keeps the rest.
        self.assertIn("A new image is a local file under ~/Workspaces", decisions)
        self.assertIn("New embeds, files, sounds and a paid line are added by the user in the browser", decisions)
        self.assertIn("a named existing draft the `note` tool can update", decisions)
        self.assertIn("or one too long to read whole is the user's to edit in the browser", decisions)
        self.assertIn("An update starts from the draft as read from note: its `[…](note-block:…)` lines "
                      "(embeds, files, sounds) and the images it already has stay where they are", decisions)

    def test_acceptance_asks_for_the_note_check_by_operation(self):
        acceptance = section(note_article(), "Acceptance", "Hand off")
        self.assertTrue(acceptance.startswith("Beyond the article acceptance"))
        for operation in ("- **Write:**", "- **Edit:**", "- **Analyze:**"):
            self.assertEqual(acceptance.count(operation), 1)
        write = acceptance.split("- **Write:**", 1)[1].split("- **Edit:**", 1)[0]
        edit = acceptance.split("- **Edit:**", 1)[1].split("- **Analyze:**", 1)[0]
        analyze = acceptance.split("- **Analyze:**", 1)[1]
        self.assertIn("the check on the delivered file, `ready` with no `markers`", write)
        self.assertIn("each `as_typed` item kept on purpose or rewritten in a note form", write)
        self.assertIn("the check on the revised file, a no-op included", edit)
        self.assertIn("What the scope does not cover stays as it was and is reported, not changed.", edit)
        self.assertIn("the check only where the question covers format; the article stays unchanged.", analyze)
        for phrase in ("the report says the check was not run", "never deleted to pass the check",
                       "format verdict"):
            self.assertIn(phrase, analyze)

    def test_hand_off_saves_only_when_asked_and_the_user_publishes(self):
        hand_off = section(note_article(), "Hand off")
        for phrase in ("When the user asked for the article as a draft on note",
                       "the `service-drafts` technic's gated work from its Consent step on",
                       'skill_view(name="note-access:draft")', "main note account",
                       "a request for the text alone saves nothing", "the user publishes in the browser"):
            self.assertIn(phrase, hand_off)

    def test_workflow_repeats_nothing_of_the_article_technic(self):
        body = note_article()
        article = text(technic("article-commissioning") / "SKILL.md")
        for sentence in TECHNIC_SENTENCES:
            self.assertIn(sentence, article)
            self.assertNotIn(sentence, body)

    def test_the_step_it_hands_to_exists_in_service_drafts(self):
        # The note route itself is pinned by test_note_routing; this pins the step the workflow names.
        drafts = text(technic("service-drafts") / "SKILL.md")
        self.assertEqual(drafts.count("**Consent.**"), 1)
        self.assertLess(drafts.index("**Consent.**"), drafts.index("**Save**"))


if __name__ == "__main__":
    unittest.main()
