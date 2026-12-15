"""Marketing writes copy itself, checked against its decided claims; Writer's units are accepted and passed on whole."""

import unittest

from _entries import (
    MARKETING_TECHNIC, RETIRED_WRITING_POINTERS, campaign_sections, marketing_sections, technic, workflow,
)
from _writer_acceptance import acceptance_raw, acceptance_text

POINTER = '"When no Writer workflow serves the deliverable"'
# The destinations the campaign workflow's Execute and Plan send to a Writer workflow.
MARKETING_WORKFLOWS = ("x-post", "x-article", "note-article", "zenn-article", "substack-article")
# The copy the Assistant writes itself, as the campaign workflow's Execute and Plan name it.
OWN_COPY = "copy such as landing pages, promotional mail and announcements, and any other post or article"


def text(path):
    return " ".join(path.read_text().split())


def campaign():
    """The campaign workflow whole, frontmatter included."""
    return text(workflow("plan-campaign") / "SKILL.md")


def execution():
    """The campaign workflow's Execute list."""
    return campaign_sections()[1]


def planning():
    """The campaign workflow's Plan: the released units and the save paragraph."""
    return campaign_sections()[0]


def marketing():
    """The marketing-commissioning technic whole."""
    return text(technic(MARKETING_TECHNIC) / "SKILL.md")


class WriterCopyHandoffTest(unittest.TestCase):
    def test_copy_is_not_commissioned_from_writer(self):
        for body in (campaign(), marketing(), text(technic("writer-commissioning") / "SKILL.md")):
            for retired in ("write-copy", "edit-copy", "analyze-copy", "QA `prose` for article, copy,"):
                self.assertNotIn(retired, body)
        gate = acceptance_text("index.md")
        prose = acceptance_text("prose.md")
        self.assertNotIn("Served copy gate", gate)
        self.assertNotIn("Copy scoring anchors", prose)
        for row in ("Landing page", "Promotional email", "Announcement", "Instagram", "Notification", "UI", "Error"):
            self.assertNotIn(f"| {row} |", prose)

    def test_the_campaign_workflow_executes_writer_texts_through_the_destinations_workflow(self):
        body = execution()
        self.assertIn("Release each Writer unit through the workflow for that part's own destination and format "
                      "where the index lists one", body)
        for name in MARKETING_WORKFLOWS:
            self.assertIn(f"`{name}`", body)
        self.assertIn("with Marketer's decided claims, conditions and evidence carried in", body)
        self.assertIn("Perform independent writing QA on Writer's text with the shared requester contract", body)
        self.assertIn("Writer self-review is not acceptance", body)
        self.assertIn("The job consumes accepted text unchanged, with its post IDs and media mapping", body)
        self.assertIn("findings go back to the same Writer", body)
        self.assertIn("a named owner", body)
        self.assertIn("No Publish/P1 grant", marketing_sections()[1])
        self.assertIn("each text part through the workflow for its own destination and format", planning())

    def test_marketing_writes_copy_itself_with_no_writer_acceptance(self):
        body = execution()
        self.assertIn(f"A part no Writer workflow serves ({OWN_COPY}) you write yourself, in your own turn, per "
                      f"the section {POINTER} of `writer-commissioning` "
                      "(`skill_view(name=\"writer-commissioning\")`), with the same decided claims, conditions "
                      "and evidence and no Writer acceptance.", body)
        plan = planning()
        self.assertIn(f"else ({OWN_COPY}) written by you yourself, per the technic's \"When no Writer workflow "
                      "serves the deliverable\" (`skill_view(name=\"writer-commissioning\")`)", plan)
        self.assertIn("the text you write yourself where no Writer workflow serves it",
                      marketing_sections()[0])

    def test_own_copy_is_checked_against_the_decided_claims_and_evidence_before_consent(self):
        body = execution()
        self.assertIn("Text you wrote yourself is checked against the same claims and evidence before consent, "
                      "and changes to it are yours.", body)
        self.assertIn("Ask only for a package that has passed your independent writing QA on Writer's text, or "
                      "your own check of text you wrote yourself", text(technic("service-drafts") / "SKILL.md"))
        # The Assistant's own check never grants what Writer's acceptance withholds: publication stays out.
        self.assertIn("exact remote-save consent, never publication", campaign())

    def test_marketing_owns_the_claims_and_evidence_whichever_route_carries_them(self):
        planning_text = planning()
        for rule in ("resolves to an entry of the project's fact ledger",
                     "the applicable entries are pasted in",
                     "Voice anchors, required and banned terms and the default tone come from the positioning "
                     "record when one exists, without overriding a voice the user decided",
                     "boundaries and offer cadence are decided in the campaign plan, never by Writer"):
            self.assertIn(rule, planning_text)
        self.assertIn("You release those as Writer or hands units, or write a part yourself where no Writer "
                      "workflow serves it; independently accept or check them and save the agreed drafts.",
                      campaign())

    def test_the_campaign_workflow_points_at_the_commissioning_technic_and_owns_its_rules(self):
        for body in (execution(), planning()):
            self.assertIn(POINTER, body)
            self.assertIn('skill_view(name="writer-commissioning")', body)
        for body in (campaign(), marketing()):
            for pointer in RETIRED_WRITING_POINTERS:
                self.assertNotIn(pointer, body)

    def test_part_handoff_is_verbatim_after_independent_acceptance(self):
        commissioning = text(technic("writer-commissioning") / "SKILL.md")
        self.assertIn("Changed approved text requires renewed acceptance and applicable downstream approval",
                      commissioning)
        self.assertIn("do not edit the part yourself or waive its renewed acceptance/approval", commissioning)
        self.assertIn("carry the finished text unchanged to the named consumer", commissioning)
        gate = acceptance_raw("index.md")
        self.assertIn("A part fails its CONSUMER's needs", " ".join(gate.split()))
        self.assertIn("the consumer never edits the part", " ".join(gate.split()))
        # Consumers take the accepted Writer text unchanged: the campaign workflow above, engineering below.
        self.assertIn("The accepted body goes to engineering unchanged",
                      text(workflow("github-issue") / "SKILL.md"))


if __name__ == "__main__":
    unittest.main()
