"""Marketing is eight workflows mirroring Marketer's over one commissioning technic, with no entry of its own."""

import os
import re
import unittest

import hermes_yaml as yaml

from _entries import (
    KERNEL, MARKETING_TECHNIC as TECHNIC, MARKETING_TECHNIC_RECOVERY as TECHNIC_RECOVERY, SKILLS, WORKFLOW_DIRS,
    campaign_sections, marketing_sections, technic, workflow,
)
from _pair import PUBLIC_ROOT

MARKETER_SKILLS = PUBLIC_ROOT / "hermes/profiles/marketer/skills"
MARKETING_REFERENCES = ("funnel.md", "marketing-state.md", "offer-channels.md")
# What named the Plan and Execute entries of the marketing domain, which no longer exist: no document may
# point at them.
RETIRED_ENTRIES = ("plan-marketing", "execute-marketing", "marketing execute", "marketing's entries",
                   "marketing/plan/skill.md", "marketing/execute/")
# The Execute list of the campaign workflow, in order.
CAMPAIGN_STEPS = ("1. **Direction**", "2. **Parts.**", "3. **Marketing review (optional)**",
                  "4. **Consent, save and delivery**")
# The campaign's Parts step as it moved from the Execute entry, from its label to its last sentence.
PARTS_END = "Analysis is decision input, not publishable copy."
PARTS_STEP = (
    "**Parts.** Release each Writer unit through the workflow for that part's own destination and format where "
    "the index lists one (`x-post` for an X post or thread, `x-article` for an X Article, `note-article` for a "
    "note article, `zenn-article` for a Zenn article, `substack-article` for a Substack post), with Marketer's "
    "decided claims, conditions and evidence carried in. A part no Writer workflow serves (copy such as landing "
    "pages, promotional mail and announcements, and any other post or article) you write yourself, in your own "
    "turn, per the section \"When no Writer workflow serves the deliverable\" of `writer-commissioning` "
    "(`skill_view(name=\"writer-commissioning\")`), with the same decided claims, conditions and evidence and no "
    "Writer acceptance. Media goes through "
    "[creative Execute](../../../technic/creative-commissioning/SKILL.md) with its own budget and approval. "
    "Perform independent writing QA on Writer's text with the shared requester contract (\"Acceptance\" in "
    "`writer-commissioning`, which the workflow loads); Writer self-review is not acceptance. The job consumes "
    "accepted text unchanged, with its post IDs and media mapping; findings go back to the same Writer, never "
    "local shortening, claim removal or stronger urgency. Text you wrote yourself is checked against the same "
    "claims and evidence before consent, and changes to it are yours. A required medium the text depends on and "
    "nobody has supplied is a dependency with a named owner, never a silently dropped placeholder. " + PARTS_END
)
# What `review-content` says of a review the user asks for on its own, and of the campaign's optional review.
REVIEW_ON_ITS_OWN = (
    "A review the user asks for on its own goes to Marketer's `review-content` workflow with the actual artifact "
    "the user names (a candidate, which may not be accepted yet, a saved draft or a published piece). Read its "
    "findings as \"Direction\" in `marketing-commissioning` says: they are advice, a defect goes back to its "
    "producer through you, and a clean review is not acceptance."
)
CAMPAIGN_REVIEW = (
    "**Marketing review (optional).** For a consequential piece, ask Marketer's `review-content` workflow on the "
    "accepted package: fit, claims, platform and legal triage. Read it as \"Direction\" in "
    "`marketing-commissioning` says. Its findings are advice; a defect goes back to its producer through you, "
    "and a clean review is not acceptance."
)
# The technic's pointer to where the job's acceptance lives, and the sentence its intro ends on.
ACCEPTANCE_POINTER = ("Marketing remains resident-only. Follow \"Execute\" below; the job's acceptance is in the "
                      "workflow that owns the deliverable.")
DETAIL_REFERENCES = "Read only applicable detail references below."
# The three references as they moved from the Plan entry, whitespace-normalized.
REFERENCE_BODIES = {
    "funnel.md": (
        "# Journey diagnosis pointer Give Marketer the observed problem and available source data. Its Plan and "
        "Analyze modes distinguish reach, relevance, trust, offer fit, friction and measurement failure; do not "
        "presume every poor result is a funnel leak. No mandatory sales funnel for relationship or learning "
        "goals. Follow [the plan](../SKILL.md), not a second local strategy procedure."
    ),
    "marketing-state.md": (
        "# Marketing record pointer Marketer owns the strategy record through marketer-pipeline "
        "references/state.md. Give it the existing private project/job path when known; agree on one when "
        "durable work needs it. Actual facts, accounts, drafts, approvals and reader records stay outside both "
        "config repositories. Keep facts, hypotheses and user decisions distinct; the fact ledger needs "
        "traceable sources, never plausible filler. Your own task records hold what you execute: released "
        "units, acceptance, exact save consent and the saved draft's identity. When the work follows a "
        "Marketer plan, pass the saved draft's identity and what the user later published back to Marketer, so "
        "its record stays current. Reuse existing positioning.md, offers.md, channels.md, facts.md, "
        "non-goals.md, decisions.md, kpi.md and experiments.md without rewriting history or forcing a schema "
        "conversion. Old Publish grants are historical, not authority for new work."
    ),
    "offer-channels.md": (
        "# Offer and channel pointer Marketer's `plan-offer` and `plan-channels` workflows own these choices. "
        "Relay existing offerings, delivery capacity, constraints and user priorities; an unknown offer is "
        "valid. Do not impose high-ticket-first pricing, a product ladder or a mandatory channel sequence. "
        "Price/term/spend commitments still need the user. Use [the plan](../SKILL.md)."
    ),
}


def text(path):
    return " ".join(path.read_text().split())


def marketing():
    return text(technic(TECHNIC) / "SKILL.md")


def marketing_workflows():
    """The Assistant's marketing workflows: name -> its path under the skills root."""
    return {name: rel for name, rel in WORKFLOW_DIRS.items() if rel.startswith("marketing/")}


def marketer_name(rel):
    """The name Marketer's workflow at the same `<verb>/<object>` gives itself."""
    _, verb, subject = rel.split("/")
    raw = (MARKETER_SKILLS / verb / subject / "SKILL.md").read_text()
    return yaml.safe_load(raw.split("---", 2)[1])["name"]


def opening(name):
    """The first paragraph under the workflow's title, whitespace-flattened."""
    raw = (workflow(name) / "SKILL.md").read_text()
    return " ".join(raw.split("\n# ", 1)[1].split("\n\n")[1].split())


def campaign():
    return text(workflow("plan-campaign") / "SKILL.md")


def links(path):
    """The relative file links of a Markdown document, resolved against its directory."""
    return [(target, (path.parent / target.split("#", 1)[0]).resolve())
            for target in re.findall(r"\]\(([^)\s]+)\)", path.read_text()) if not target.startswith("http")]


class MarketingWorkflowsTest(unittest.TestCase):
    def test_the_eight_workflows_sit_where_the_registry_says_with_marketers_names(self):
        self.assertEqual(marketing_workflows(), {
            "plan-discovery": "marketing/plan/discovery",
            "plan-positioning": "marketing/plan/positioning",
            "plan-offer": "marketing/plan/offer",
            "plan-channels": "marketing/plan/channels",
            "plan-campaign": "marketing/plan/campaign",
            "review-strategy": "marketing/review/strategy",
            "review-content": "marketing/review/content",
            "analyze-outcomes": "marketing/analyze/outcomes",
        })
        marketer = {path.parent.relative_to(MARKETER_SKILLS).as_posix()
                    for path in MARKETER_SKILLS.glob("*/*/SKILL.md") if path.parts[-3] != "technic"}
        self.assertEqual(marketer, {rel.split("/", 1)[1] for rel in marketing_workflows().values()})
        for name, rel in marketing_workflows().items():
            with self.subTest(workflow=name):
                self.assertTrue((workflow(name) / "SKILL.md").is_file())
                self.assertEqual(marketer_name(rel), name)

    def test_each_opening_paragraph_names_marketers_workflow_and_the_technic_with_its_path(self):
        for name in marketing_workflows():
            with self.subTest(workflow=name):
                paragraph = opening(name)
                self.assertIn(f"Marketer serves it through its `{name}` workflow", paragraph)
                self.assertIn(f"`{TECHNIC}` technic", paragraph)
                self.assertIn(f'`skill_view(name="{TECHNIC}")`', paragraph)
                self.assertIn(f"(its file is `{TECHNIC_RECOVERY}`)", paragraph)
                self.assertEqual(os.path.normpath(workflow(name) / TECHNIC_RECOVERY.split("}/", 1)[1]),
                                 str(technic(TECHNIC) / "SKILL.md"))

    def test_every_relative_link_of_a_marketing_skill_resolves(self):
        paths = [workflow(name) / "SKILL.md" for name in marketing_workflows()] + [technic(TECHNIC) / "SKILL.md"]
        for path in paths:
            for target, resolved in links(path):
                with self.subTest(path=path.relative_to(SKILLS).as_posix(), link=target):
                    self.assertTrue(resolved.is_file(), resolved)

    def test_the_campaign_plan_holds_the_released_units_and_the_save_paragraph(self):
        plan, _ = campaign_sections()
        self.assertIn("Turn the agreed direction into released units:", plan)
        bullets = re.findall(r"- (each text part through the workflow for its own destination and format|"
                             r"what Marketing owns in those briefs, whichever route carries them|"
                             r"the destination: service, account, content type and create or update of a named "
                             r"draft)", plan)
        self.assertEqual(len(bullets), 3, bullets)
        self.assertLess(plan.index("- each text part"), plan.index("- what Marketing owns"))
        self.assertLess(plan.index("- what Marketing owns"), plan.index("- the destination:"))
        self.assertIn("media through [creative Plan](../../../technic/creative-commissioning/SKILL.md)", plan)
        self.assertIn("each message is its own piece unit", plan)
        self.assertIn("The destination is a service-side unpublished draft, not only a local manuscript, unless the "
                      "user asks for the text alone.", plan)
        self.assertIn("You save every destination yourself after exact consent: X posts, X Articles and Zenn in "
                      "your own browser, Substack and note through their tools and cards. The route per destination "
                      "lives in the `service-drafts` technic's Save step; plan only which destination and target. "
                      "Never use Marketer's browser or another login profile.", plan)
        self.assertIn("No publishing, scheduling, sending or shared preview links, regardless of any old Publish/P1 "
                      "grant.", plan)

    def test_the_campaign_execute_lists_direction_parts_review_and_the_save_in_order(self):
        _, execute = campaign_sections()
        positions = []
        for step in CAMPAIGN_STEPS:
            self.assertEqual(execute.count(step), 1, step)
            positions.append(execute.index(step))
        self.assertEqual(positions, sorted(positions))
        self.assertIn("1. **Direction** follows \"Execute\" in `marketing-commissioning`.", execute)
        self.assertIn("2. **Parts.** Release each Writer unit through the workflow for that part's own destination "
                      "and format where the index lists one", execute)
        parts = "**Parts.**" + execute.split("**Parts.**", 1)[1].split(PARTS_END, 1)[0] + PARTS_END
        self.assertEqual(parts, PARTS_STEP)
        self.assertIn("3. **Marketing review (optional)** is the [review-content](../../review/content/SKILL.md) "
                      "workflow.", execute)

    def test_the_campaign_save_step_gives_the_service_drafts_path_one_level_deeper_than_the_old_entry(self):
        raw = (workflow("plan-campaign") / "SKILL.md").read_text()
        step = " ".join(raw.split("4. **Consent, save and delivery**", 1)[1].split())
        self.assertIn('follow the `service-drafts` technic, loaded with `skill_view(name="service-drafts")`', step)
        path = "${HERMES_SKILL_DIR}/../../../technic/service-drafts/SKILL.md"
        self.assertIn(f"read `{path}`", step)
        self.assertEqual(os.path.normpath(workflow("plan-campaign") / path.split("}/", 1)[1]),
                         str(technic("service-drafts") / "SKILL.md"))
        self.assertNotIn("${HERMES_SKILL_DIR}/../../technic/service-drafts", campaign())
        self.assertEqual(campaign().count('skill_view(name="service-drafts")'), 1)

    def test_content_review_positioning_and_outcomes_carry_their_moved_text(self):
        review = text(workflow("review-content") / "SKILL.md")
        self.assertIn(REVIEW_ON_ITS_OWN + " ## In a campaign " + CAMPAIGN_REVIEW, review)
        self.assertEqual(review.count("## In a campaign"), 1)
        positioning = text(workflow("plan-positioning") / "SKILL.md")
        self.assertIn("Route audience/identity/differentiation questions to Marketer's `plan-positioning` workflow "
                      "(`plan-discovery` when direction is unknown). Supply actual context, evidence and personal "
                      "non-goals. Do not invent a persona, force a fixed niche or decide the strategy here.",
                      positioning)
        outcomes = text(workflow("analyze-outcomes") / "SKILL.md")
        for sentence in ("Marketer collects observations and interprets them through its `analyze-outcomes` "
                         "workflow, reading the same tools you do.",
                         "No automatic cron, budget change or new draft is authorized merely by requesting a review.",
                         "Check source/period/definition, zero versus unavailable or failed measurement, facts "
                         "versus hypotheses and the usefulness of the proposed next decision.",
                         "Sparse data can remain inconclusive; zero proposals is legitimate.",
                         "For journey diagnosis, see "
                         "[funnel](../../../technic/marketing-commissioning/references/funnel.md)."):
            self.assertIn(sentence, outcomes)

    def test_offer_and_channels_share_one_reference_in_the_technic(self):
        reference = technic(TECHNIC) / "references/offer-channels.md"
        for name, other in (("plan-offer", "plan-channels"), ("plan-channels", "plan-offer")):
            with self.subTest(workflow=name):
                body = text(workflow(name) / "SKILL.md")
                link = "[offer/channels](../../../technic/marketing-commissioning/references/offer-channels.md)"
                self.assertIn(link, body)
                self.assertIn(f"which this workflow shares with `{other}`", body)
                self.assertEqual((workflow(name) / link.split("(", 1)[1].rstrip(")")).resolve(), reference.resolve())

    def test_the_technic_is_named_and_filed_as_a_technic_with_a_plan_and_an_execute(self):
        raw = (technic(TECHNIC) / "SKILL.md").read_text()
        meta = yaml.safe_load(raw.split("---", 2)[1])
        self.assertEqual(meta["name"], TECHNIC)
        self.assertEqual(meta["metadata"]["hermes"]["category"], "technic")
        self.assertNotIn("<ReadBeforeWork>", raw)
        self.assertEqual(re.findall(r"^## .+$", raw, re.M), ["## Plan", "## Execute"])
        plan, execute = marketing_sections()
        for sentence in ("Marketer is the strategy advisor", "You own the execution plan",
                         "`specialist_call(target=\"marketer\", kind=\"inquiry\")`", "Marketer returns briefs, not "
                         "started work.", ACCEPTANCE_POINTER):
            self.assertIn(sentence, plan)
        self.assertNotIn("which also holds the job's acceptance", marketing())
        intro = marketing().split("## Plan", 1)[0]
        self.assertTrue(intro.rstrip().endswith(DETAIL_REFERENCES), intro)
        for sentence in ("You run marketing work; Marketer advises.", "its acceptance is your own",
                         "**Direction.** Unknown strategy goes to Marketer's Plan, not a spec-gap loop."):
            self.assertIn(sentence, execute)

    def test_the_technic_links_its_three_references_and_holds_exactly_them(self):
        directory = technic(TECHNIC)
        self.assertEqual(sorted(path.name for path in (directory / "references").iterdir()),
                         sorted(MARKETING_REFERENCES))
        plan, _ = marketing_sections()
        for name in MARKETING_REFERENCES:
            self.assertIn(f"](references/{name})", plan, name)

    def test_the_references_moved_unchanged(self):
        self.assertEqual(set(REFERENCE_BODIES), set(MARKETING_REFERENCES))
        for name, expected in REFERENCE_BODIES.items():
            with self.subTest(reference=name):
                self.assertEqual(text(technic(TECHNIC) / "references" / name), expected)

    def test_the_technic_closes_on_the_publish_boundaries_and_the_analysis_handoff(self):
        _, execute = marketing_sections()
        raw_execute = (technic(TECHNIC) / "SKILL.md").read_text().split("## Execute", 1)[1].strip()
        closing = " ".join(raw_execute.split("\n\n")[-1].split())
        self.assertIn("No Publish/P1 grant, publishing, scheduling, sending/test-send or sharing-link generation "
                      "belongs to a marketing job", closing)
        ops = "[service drafts](../service-drafts/references/publish-ops.md)"
        self.assertIn(f"\"Boundaries\" in {ops} has the whole list", closing)
        self.assertEqual((technic(TECHNIC) / "../service-drafts/references/publish-ops.md").resolve(),
                         (technic("service-drafts") / "references/publish-ops.md").resolve())
        self.assertIn("Results questions go to Marketer's `analyze-outcomes` workflow "
                      "([analysis handoff](../../marketing/analyze/outcomes/SKILL.md)).", closing)
        self.assertLess(execute.index("**Direction.**"), execute.index("No Publish/P1 grant"))

    def test_the_kernel_starts_an_unsettled_marketing_request_from_the_technics_plan(self):
        kernel = text(KERNEL / "SKILL.md")
        self.assertIn("Marketing: a marketing request whose deliverable is not settled yet starts from "
                      "`marketing-commissioning`'s \"Plan\" (`skill_view(name=\"marketing-commissioning\")`; if it "
                      "returns unchanged while the body is missing, read "
                      "`${HERMES_SKILL_DIR}/../technic/marketing-commissioning/SKILL.md`)", kernel)
        self.assertTrue((KERNEL / ".." / "technic" / TECHNIC / "SKILL.md").is_file())

    def test_no_skill_names_a_retired_marketing_entry(self):
        tests = KERNEL / "tests"
        for path in sorted(SKILLS.rglob("*")):
            if not path.is_file() or path.is_relative_to(tests) or "__pycache__" in path.parts:
                continue
            body = " ".join(path.read_text(errors="ignore").split()).lower()
            for retired in RETIRED_ENTRIES:
                with self.subTest(path=path.relative_to(SKILLS).as_posix(), retired=retired):
                    self.assertNotIn(retired, body)
        for gone in ("plan/SKILL.md", "plan/references", "execute"):
            self.assertFalse((SKILLS / "marketing" / gone).exists(), gone)
        self.assertEqual(sorted(path.name for path in (SKILLS / "marketing").iterdir()),
                         ["analyze", "plan", "review"])


if __name__ == "__main__":
    unittest.main()
