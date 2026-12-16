"""A Zenn article has its own workflow: Writer's source draft, then the service-drafts technic's gated save on Zenn."""

import unittest

from _entries import campaign_sections, technic, workflow

# The sentences of the article technic that the workflow must not repeat.
TECHNIC_SENTENCES = (
    "A purpose need not be a one-sentence sales claim.",
    "Proofreading or typo-only correction releases minimal correction",
    "Compare real examples only when requested",
    "Does the actual text answer the agreed reader's question",
    "Accept a checked no-change result",
    "Findings only, with the original unchanged",
    "unchanged output is a valid proofreading result",
)


def text(path):
    return " ".join(path.read_text().split())


def zenn_article():
    return text(workflow("zenn-article") / "SKILL.md")


def section(body, heading, next_heading=None):
    """The flattened text under `## heading`, up to the next heading when one is named."""
    tail = body.split(f"## {heading} ", 1)[1]
    return tail.split(f"## {next_heading} ", 1)[0] if next_heading else tail


class ZennArticleWorkflowTest(unittest.TestCase):
    def test_header_names_the_writer_type_platform_and_qa(self):
        body = zenn_article()
        self.assertIn("Writer type `article` (platform `zenn`) · QA `prose`", body)

    def test_workflow_loads_both_technics_once_in_order(self):
        body = zenn_article()
        first = 'skill_view(name="writer-commissioning")'
        second = 'skill_view(name="article-commissioning")'
        self.assertEqual(body.count(first), 1)
        self.assertEqual(body.count(second), 1)
        self.assertLess(body.index(first), body.index(second))
        self.assertIn("this workflow holds what a Zenn article adds, in Plan and in Execute.", body)

    def test_use_briefs_zenn_and_hands_other_platforms_on(self):
        use = section(zenn_article(), "Use", "Client decisions")
        self.assertIn("Brief them with `platform: zenn`", use)
        self.assertIn("it has no Zenn tool, so no check of the platform is claimed", use)
        self.assertIn("X Articles are the `x-article` workflow, note articles the `note-article` workflow and "
                      "Substack posts the `substack-article` workflow", use)
        self.assertIn('a blog article has no Writer workflow, so the Assistant writes it itself, following the '
                      'section "When no Writer workflow serves the deliverable" of `writer-commissioning`', use)

    def test_an_analysis_of_a_published_article_reads_it_and_decides_nothing(self):
        use = section(zenn_article(), "Use", "Client decisions")
        self.assertIn("An analysis of a published Zenn article reads it as a public page through the web "
                      "tools, as `zenn-dev` says, and needs none of the decisions below.", use)

    def test_client_decisions_add_the_four_zenn_decisions(self):
        decisions = section(zenn_article(), "Client decisions", "Acceptance")
        self.assertTrue(decisions.startswith("Beyond what every article settles"))
        for bullet in ("- **Kind.**", "- **Type and topics.**", "- **Images.**", "- **Target.**"):
            self.assertEqual(decisions.count(bullet), 1)
        for phrase in ("so Writer adds no Zenn CLI frontmatter (a repository-managed source keeps its own)",
                       "This route never saves a Scrap, a Book or GitHub-synchronized content",
                       "can notify its members even unpublished", "the user's separate decision",
                       "no expertise or tags added to reach more readers"):
            self.assertIn(phrase, decisions)

    def test_images_keep_what_a_draft_holds_and_leave_approval_to_the_save(self):
        decisions = section(zenn_article(), "Client decisions", "Acceptance")
        images = decisions.split("- **Images.**", 1)[1].split("- **Target.**", 1)[0]
        self.assertIn("each with its alt text and, where wanted, a caption kept apart from it", images)
        self.assertIn("an update keeps the images and supported embeds the draft already holds, unless the "
                      "agreed change covers them", images)
        self.assertIn("Approving them is part of the save's consent.", images)
        self.assertIn("never silently removed", images)
        # How an image is approved belongs to the save route, not here.
        self.assertNotIn("hash", images)

    def test_an_update_starts_from_markdown_read_before_consent(self):
        decisions = section(zenn_article(), "Client decisions", "Acceptance")
        target = decisions.split("- **Target.**", 1)[1]
        self.assertIn("A new draft, or a named existing draft.", target)
        self.assertIn("An update starts from that draft's current Markdown, which comes before consent from "
                      "the user or from a read that opens no editor; without it the update waits.", target)
        self.assertIn("Writer's edit starts from that text.", target)

    def test_acceptance_keeps_syntax_reasoning_and_runs_apart(self):
        acceptance = section(zenn_article(), "Acceptance", "Hand off")
        self.assertTrue(acceptance.startswith("Beyond the article acceptance"))
        for phrase in ("keeps the source's Markdown syntax, its code-to-claim reasoning and anything actually "
                       "run apart: a fenced example is not a test, and no run output is invented.",
                       "An edit leaves protected code, links, image sources and metadata as they were unless "
                       "the scope includes them.",
                       "A source-level check certifies neither execution nor a rendered Zenn page; a draft's "
                       "rendered page is seen only in `zenn-dev`'s proof after the save."):
            self.assertIn(phrase, acceptance)
        # An analysis leaving the article as it is, and a checked no-op, are the article technic's.
        for repeated in ("**Analyze:**", "stays unchanged", "no-op"):
            self.assertNotIn(repeated, acceptance)

    def test_hand_off_saves_only_when_asked_and_the_user_publishes(self):
        hand_off = section(zenn_article(), "Hand off")
        for phrase in ("When the user asked for the article as a draft on Zenn",
                       "the `service-drafts` technic's gated work from its Consent step on",
                       'skill_view(name="zenn-dev")', "unpublished personal Article of the user's Zenn account",
                       "a request for the text alone saves nothing", "the user publishes in the browser"):
            self.assertIn(phrase, hand_off)

    def test_workflow_repeats_nothing_of_the_article_technic(self):
        body = zenn_article()
        article = text(technic("article-commissioning") / "SKILL.md")
        for sentence in TECHNIC_SENTENCES:
            self.assertIn(sentence, article)
            self.assertNotIn(sentence, body)

    def test_the_step_it_hands_to_exists_in_service_drafts(self):
        drafts = text(technic("service-drafts") / "SKILL.md")
        self.assertEqual(drafts.count("**Consent.**"), 1)
        self.assertLess(drafts.index("**Consent.**"), drafts.index("**Save**"))
        self.assertIn("- **Zenn:** confirm once more with `clarify` right before opening the editor",
                      drafts.split("**Consent.**", 1)[1].split("**Save**", 1)[0])
        self.assertIn('- Zenn: `skill_view(name="zenn-dev")`.', drafts.split("**Save**", 1)[1])

    def test_the_campaign_workflow_plan_and_execute_release_a_zenn_article_through_it(self):
        dispatch = ("(`x-post` for an X post or thread, `x-article` for an X Article, `note-article` for a "
                    "note article, `zenn-article` for a Zenn article, `substack-article` for a Substack post)")
        plan, execute = campaign_sections()
        for stage, section in (("Plan", plan), ("Execute", execute)):
            self.assertIn(dispatch, section, stage)


if __name__ == "__main__":
    unittest.main()
