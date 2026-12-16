"""Saving an approved package as a service draft is a technic of its own, loaded by name by whatever produced it."""

import unittest

import hermes_yaml as yaml

from _entries import technic, workflow

# The article workflows: each hands only the save to the technic, from its Consent step on.
ARTICLE_HANDOFFS = {
    "x-article": "Finishing the draft in X's editor is the `service-drafts` technic's gated work, through the "
                 "`x-draft-article` technic",
    "note-article": "saving the accepted source is the `service-drafts` technic's gated work from its Consent "
                    "step on, through `skill_view(name=\"note-access:draft\")`",
    "zenn-article": "saving the accepted source is the `service-drafts` technic's gated work from its Consent "
                    "step on, through `skill_view(name=\"zenn-dev\")`",
    "substack-article": "saving the accepted source is the `service-drafts` technic's gated work from its "
                        "Consent step on, through `skill_view(name=\"substack-tools:publishing\")`",
}
# Where the other skills point at the technic for the save: the technic, then the file holding the sentence.
OTHER_POINTERS = (
    ("creative-commissioning", "SKILL.md", "Keep service-side drafts with the `service-drafts` technic"),
    ("creative-commissioning", "references/inspection.md",
     "Service-side drafts are saved through the `service-drafts` technic"),
    ("creative-commissioning", "references/media-ops.md", "The `service-drafts` technic saves approved"),
    ("research-commissioning", "SKILL.md",
     "Approved service drafts are saved through the `service-drafts` technic"),
    ("writer-commissioning", "SKILL.md", "the `service-drafts` technic saves approved service-side drafts only"),
)


def text(path):
    return " ".join(path.read_text().split())


def drafts():
    return text(technic("service-drafts") / "SKILL.md")


class ServiceDraftsTechnicTest(unittest.TestCase):
    def test_the_technic_is_named_and_filed_as_a_technic(self):
        raw = (technic("service-drafts") / "SKILL.md").read_text()
        meta = yaml.safe_load(raw.split("---", 2)[1])
        self.assertEqual(meta["name"], "service-drafts")
        self.assertEqual(meta["metadata"]["hermes"]["category"], "technic")
        self.assertNotIn("<ReadBeforeWork>", raw)
        self.assertIn("# Service drafts", raw)

    def test_it_holds_consent_save_and_deliver_in_order(self):
        body = drafts()
        for step in ("1. **Consent.**", "2. **Save**", "3. **Deliver.**"):
            self.assertEqual(body.count(step), 1, step)
        self.assertLess(body.index("1. **Consent.**"), body.index("2. **Save**"))
        self.assertLess(body.index("2. **Save**"), body.index("3. **Deliver.**"))

    def test_the_save_names_every_route(self):
        save = drafts().split("2. **Save**", 1)[1].split("3. **Deliver.**", 1)[0]
        for route in ('X post or thread: `skill_view(name="x-draft-post")`',
                      'X Article: `skill_view(name="x-draft-article")`',
                      "Substack: the `substack_draft_create` / `substack_draft_update` tools",
                      '`skill_view(name="substack-tools:publishing")`',
                      "note: the `note` tool, per `skill_view(name=\"note-access:draft\")`",
                      'Zenn: `skill_view(name="zenn-dev")`'):
            self.assertIn(route, save)

    def test_consent_points_at_where_the_text_was_accepted_and_at_the_save_step(self):
        consent = drafts().split("1. **Consent.**", 1)[1].split("2. **Save**", 1)[0]
        self.assertIn("(the workflow or job that released it; load `writer-commissioning` when its body is not "
                      "in context)", consent)
        self.assertIn("Load the destination's route skill from the Save step before you ask", consent)
        self.assertNotIn("step 2", consent)
        self.assertNotIn("step 5", consent)

    def test_it_links_the_reference_which_points_back_at_consent(self):
        directory = technic("service-drafts")
        self.assertIn("[service drafts](references/publish-ops.md)", drafts())
        ops = text(directory / "references/publish-ops.md")
        self.assertIn("[Service drafts](../SKILL.md) Consent step owns the order of consent", ops)
        self.assertNotIn("step 4", ops)
        self.assertFalse((technic("marketing-commissioning") / "references/publish-ops.md").exists())
        self.assertFalse((workflow("plan-campaign") / "references/publish-ops.md").exists())

    def test_the_campaign_workflow_hands_the_stage_to_the_technic(self):
        campaign = text(workflow("plan-campaign") / "SKILL.md")
        self.assertIn('**Consent, save and delivery** follow the `service-drafts` technic, loaded with '
                      '`skill_view(name="service-drafts")`', campaign)
        self.assertIn("${HERMES_SKILL_DIR}/../../../technic/service-drafts/SKILL.md", campaign)
        for step in ("**Consent.**", "**Save**", "**Deliver.**", "](references/publish-ops.md)"):
            self.assertNotIn(step, campaign)
        self.assertIn("lives in the `service-drafts` technic's Save step", campaign)
        self.assertNotIn("step 5", campaign)
        # The marketing technic links the reference, which lives in the technic that owns the save.
        marketing = text(technic("marketing-commissioning") / "SKILL.md")
        self.assertIn("\"Boundaries\" in [service drafts](../service-drafts/references/publish-ops.md) has the "
                      "whole list", marketing)
        for step in ("**Consent.**", "**Save**", "**Deliver.**"):
            self.assertNotIn(step, marketing)

    def test_the_trigger_is_any_accepted_package_the_user_wants_saved(self):
        raw = (technic("service-drafts") / "SKILL.md").read_text()
        description = yaml.safe_load(raw.split("---", 2)[1])["description"]
        self.assertIn("Use when the user wants an accepted package saved as a draft on a service, whoever produced "
                      "it (a service-bound writing workflow, creative or a marketing job, for example).",
                      description)
        self.assertIn("Any accepted package the user wants saved as a draft on a service goes through this "
                      "technic, whoever produced it;", drafts())

    def test_the_articles_hand_only_the_save_over(self):
        for name, sentence in ARTICLE_HANDOFFS.items():
            body = text(workflow(name) / "SKILL.md")
            self.assertIn(sentence, body, name)
            self.assertNotIn("marketing execute", body.lower(), name)

    def test_an_x_post_stays_a_marketing_part_and_hands_the_save_to_the_technic(self):
        body = text(workflow("x-post") / "SKILL.md")
        description = yaml.safe_load((workflow("x-post") / "SKILL.md").read_text().split("---", 2)[1])["description"]
        self.assertIn("then hand it to marketing.", description)
        self.assertNotIn("service-drafts", description)
        for sentence in (
            "The `plan-campaign` workflow checks actual platform fit, facts and legal constraints (Marketer's "
            "review is advice on these), and the `service-drafts` technic obtains exact-content remote-save "
            "approval. It saves service drafts only; the user publishes.",
            "X post drafts → the `plan-campaign` workflow unchanged, with post IDs and attachment assignments, "
            "after writing QA.",
            "The `plan-campaign` workflow consumes accepted bodies unchanged and owns platform inspection; "
            "remote-save consent and draft operations are the `service-drafts` technic's, and an X draft is "
            "saved through the `x-draft-post` technic.",
        ):
            self.assertIn(sentence, body)
        self.assertNotIn("marketing execute", body.lower())

    def test_other_skills_point_the_save_at_the_technic(self):
        skills = technic("service-drafts").parent
        for technic_name, rel, sentence in OTHER_POINTERS:
            self.assertIn(sentence, text(skills / technic_name / rel), (technic_name, rel))
        self.assertIn("supplies the `service-drafts` technic's remote-save consent",
                      text(workflow("commission-ad") / "SKILL.md"))


if __name__ == "__main__":
    unittest.main()
