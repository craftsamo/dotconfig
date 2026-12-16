"""A Substack article has its own workflow: Writer's source, then the service-drafts technic's gated save as a Substack draft."""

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


def substack_article():
    return text(workflow("substack-article") / "SKILL.md")


def section(body, heading, next_heading=None):
    """The flattened text under `## heading`, up to the next heading when one is named."""
    tail = body.split(f"## {heading} ", 1)[1]
    return tail.split(f"## {next_heading} ", 1)[0] if next_heading else tail


class SubstackArticleWorkflowTest(unittest.TestCase):
    def test_header_names_the_writer_type_platform_and_qa(self):
        body = substack_article()
        self.assertIn("Writer type `article` (platform `substack`) · QA `prose`", body)

    def test_workflow_loads_both_technics_once_in_order(self):
        body = substack_article()
        first = 'skill_view(name="writer-commissioning")'
        second = 'skill_view(name="article-commissioning")'
        self.assertEqual(body.count(first), 1)
        self.assertEqual(body.count(second), 1)
        self.assertLess(body.index(first), body.index(second))
        self.assertIn("this workflow holds what a Substack article adds, in Plan and in Execute.", body)

    def test_use_briefs_substack_and_hands_other_work_on(self):
        use = section(substack_article(), "Use", "Client decisions")
        self.assertIn("Brief them with `platform: substack`", use)
        self.assertIn("it cannot run the save's conversion, so its format check is by reading", use)
        self.assertIn("A Note is not this workflow.", use)
        self.assertIn("the `x-article` workflow, note articles the `note-article` workflow and Zenn articles "
                      "the `zenn-article` workflow", use)
        self.assertIn('a blog article has no Writer workflow, so the Assistant writes it itself, following the '
                      'section "When no Writer workflow serves the deliverable" of `writer-commissioning`', use)

    def test_an_analysis_of_a_published_post_reads_it_and_decides_nothing(self):
        use = section(substack_article(), "Use", "Client decisions")
        self.assertIn("An analysis of a published post reads its text with the Substack read tools and needs "
                      "none of the decisions below.", use)

    def test_client_decisions_add_the_five_substack_decisions(self):
        decisions = section(substack_article(), "Client decisions", "Acceptance")
        self.assertTrue(decisions.startswith("Beyond what every article settles"))
        for bullet in ("- **Title and subtitle.**", "- **Publication.**", "- **Images.**", "- **Target.**",
                       "- **Audience and release.**"):
            self.assertEqual(decisions.count(bullet), 1)

    def test_title_and_publication_are_settled_with_the_user(self):
        decisions = section(substack_article(), "Client decisions", "Acceptance")
        title = decisions.split("- **Title and subtitle.**", 1)[1].split("- **Publication.**", 1)[0]
        # A title is required when a draft is created; an update gives only the fields that change.
        self.assertIn("Fields of their own, settled with the text; a new draft needs a title.", title)
        publication = decisions.split("- **Publication.**", 1)[1].split("- **Images.**", 1)[0]
        self.assertIn("the primary one unless named", publication)
        self.assertIn("which account when more than one is set up", publication)

    def test_images_stand_alone_and_a_local_one_is_part_of_the_save_consent(self):
        decisions = section(substack_article(), "Client decisions", "Acceptance")
        images = decisions.split("- **Images.**", 1)[1].split("- **Target.**", 1)[0]
        self.assertIn("each standing alone: a local file under `~/Workspaces` or an `https://` address", images)
        self.assertIn("A local image makes the save ask every time, and approving it is part of the save's "
                      "consent.", images)

    def test_an_update_starts_from_the_whole_markdown_and_revision_read(self):
        decisions = section(substack_article(), "Client decisions", "Acceptance")
        target = decisions.split("- **Target.**", 1)[1].split("- **Audience and release.**", 1)[0]
        self.assertIn("a named existing draft that the read shows is neither published nor scheduled (those "
                      "are out of scope)", target)
        self.assertIn("An update names the revision it read and gives only what changes.", target)
        # Only a new body needs the whole Markdown; a title or subtitle change does not.
        self.assertIn("A new body starts from the draft's whole Markdown as read with `substack_draft_read` "
                      "`view`, and Writer's edit starts from that text", target)
        self.assertIn("a body the read clipped stays the user's in Substack's editor, though its title or "
                      "subtitle alone can still change", target)
        self.assertIn("A marked block goes only when the user approves removing it, and the brief names it for "
                      "Writer.", target)

    def test_audience_and_release_stay_the_users(self):
        decisions = section(substack_article(), "Client decisions", "Acceptance")
        release = decisions.split("- **Audience and release.**", 1)[1]
        # A new draft has no audience to keep: it takes the default the card shows.
        self.assertIn("A new draft gets the default audience, everyone, as the save's card shows", release)
        self.assertIn("an update leaves the audience as it is: this job never sets it.", release)
        self.assertIn("Who can read the post, publishing, scheduling and email are the user's, in Chat or in "
                      "Substack.", release)

    def test_acceptance_names_the_reading_check_and_the_saves_conversion(self):
        acceptance = section(substack_article(), "Acceptance", "Hand off")
        self.assertTrue(acceptance.startswith("Beyond the article acceptance"))
        # What Writer reports differs by operation, as its Substack sections say.
        for phrase in ("for a written source, a format check made by reading",
                       "for an edit, a whole body with every marker line as read, apart from a block approved "
                       "for removal",
                       "for an analysis, format findings only where the question covers format"):
            self.assertIn(phrase, acceptance)
        # A conversion refusal goes back to Writer; a stale revision goes back through consent.
        for phrase in ("The save is the first to run Substack's conversion: a refused construct, named with its "
                       "line, goes back to Writer, or gets a markup-only fix as service drafts allow, never a "
                       "wording change.",
                       "A stale revision means reading the draft again and asking anew",
                       "any other failure follows the route's own failure rules"):
            self.assertIn(phrase, acceptance)
        # The read after the save proves only what it shows.
        for phrase in ("the fresh `view` is compared with the accepted source, a local image as the uploaded "
                       "image in its place",
                       "a view clipped past 40,000 characters proves only what it shows, and the rest is "
                       "reported as unverified"):
            self.assertIn(phrase, acceptance)
        # An analysis leaving the article as it is, and a checked no-op, are the article technic's.
        for repeated in ("**Analyze:**", "stays unchanged", "no-op"):
            self.assertNotIn(repeated, acceptance)

    def test_hand_off_saves_only_when_asked_and_the_user_releases(self):
        hand_off = section(substack_article(), "Hand off")
        for phrase in ("When the user asked for the post as a draft on Substack",
                       "the `service-drafts` technic's gated work from its Consent step on",
                       'skill_view(name="substack-tools:publishing")',
                       "into an unpublished draft of the user's publication",
                       "a request for the text alone saves nothing",
                       "Nothing is published, scheduled or emailed; the user releases it."):
            self.assertIn(phrase, hand_off)

    def test_workflow_repeats_nothing_of_the_article_technic(self):
        body = substack_article()
        article = text(technic("article-commissioning") / "SKILL.md")
        for sentence in TECHNIC_SENTENCES:
            self.assertIn(sentence, article)
            self.assertNotIn(sentence, body)

    def test_the_step_it_hands_to_exists_in_service_drafts(self):
        drafts = text(technic("service-drafts") / "SKILL.md")
        self.assertEqual(drafts.count("**Consent.**"), 1)
        self.assertLess(drafts.index("**Consent.**"), drafts.index("**Save**"))
        self.assertIn("- **A tool route (note, Substack):** the tool's card",
                      drafts.split("**Consent.**", 1)[1].split("**Save**", 1)[0])
        self.assertIn('- Substack: the `substack_draft_create` / `substack_draft_update` tools, per '
                      '`skill_view(name="substack-tools:publishing")` (Write);', drafts.split("**Save**", 1)[1])

    def test_the_campaign_workflow_plan_and_execute_release_a_substack_post_through_it(self):
        dispatch = ("`note-article` for a note article, `zenn-article` for a Zenn article, `substack-article` "
                    "for a Substack post)")
        plan, execute = campaign_sections()
        for stage, section in (("Plan", plan), ("Execute", execute)):
            self.assertIn(dispatch, section, stage)


if __name__ == "__main__":
    unittest.main()
