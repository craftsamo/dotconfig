"""Client reference contracts, not live LLM, rendering or gateway evidence.

Run: HERMES_PRIVATE_ROOT=<paired-private-checkout> python3 -m unittest discover -s
hermes/profiles/assistant/skills/pipeline/tests
"""

import importlib.util
from pathlib import Path
import re
import tempfile
import unittest

from _entries import (
    CREATIVE_REFERENCES, CREATIVE_SUBJECTS, CREATIVE_TECHNIC, ENTRIES, KERNEL, RETIRED_CREATIVE_ENTRIES, SKILLS,
    creative_docs, creative_parts, creative_reference, creative_section, technic, workflow,
)
from _pair import PUBLIC_ROOT

TECHNIC_DIR = technic(CREATIVE_TECHNIC)
TECHNIC_SKILL = TECHNIC_DIR / "SKILL.md"
# The Client guides: the subjects whose workflow opens with one, and the technic's UI guide.
GUIDED_SUBJECTS = {
    "icon", "emoji", "mascot", "reimagine", "kit", "card", "clip",
    "music-video", "ad", "tour", "explainer-video", "speech", "sfx",
    "music", "mix",
}
GUIDES = GUIDED_SUBJECTS | {"ui-design"}


def text(path):
    return " ".join(path.read_text(encoding="utf-8").split())


def flat(raw):
    return " ".join(raw.split())


def guide(name):
    """A Client guide as written: a workflow's guide half for its subject, `ui-design.md` for the UI guide."""
    if name == "ui-design":
        return (TECHNIC_DIR / "references/ui-design.md").read_text(encoding="utf-8")
    return creative_parts(name)[0]


def creative_skills():
    """The creative-commissioning technic's SKILL.md and every creative workflow's."""
    return [path for path in creative_docs() if path.name == "SKILL.md"]


def commissioning(subject):
    """A workflow's commissioning half, whitespace-flattened."""
    return flat(creative_parts(subject)[1])


class CreativeHandoffTest(unittest.TestCase):
    def test_initial_client_guides_are_substantive_and_routed(self):
        index = creative_section("plan")
        for name in sorted(GUIDES):
            with self.subTest(guide=name):
                body = guide(name)
                route = ("(references/ui-design.md)" if name == "ui-design"
                         else f"(../../creative/commission/{name}/SKILL.md)")
                self.assertIn(route, index)
                for heading in ("Use", "Client decisions", "References", "Acceptance"):
                    section = body.split(f"## {heading}\n", 1)[1].split("\n## ", 1)[0]
                    self.assertGreater(len(section.split()), 20, (name, heading))
                self.assertNotRegex(
                    body,
                    r"metadata\.hermes|approval_sha256|max_calls|image_generate|"
                    r"video_generate|\bengine:|\d{3,4}[x\u00d7]\d{3,4}",
                )

    def test_guides_are_not_a_capability_catalog(self):
        plan = creative_section("plan")
        self.assertIn("A missing guide is NOT evidence", plan)
        self.assertIn("the installed hands leaves confirm the actual scope", plan)
        self.assertIn("not a live capability catalog", plan)
        self.assertFalse((workflow("commission-card").parent / "character-music-video").exists())
        for subject in GUIDED_SUBJECTS:
            self.assertTrue((workflow(f"commission-{subject}") / "SKILL.md").is_file(), subject)

    def test_questions_are_not_a_mandatory_production_form(self):
        plan = creative_section("plan")
        self.assertIn("Ask only unresolved questions", plan)
        self.assertIn("not forms to make the user complete", plan)
        self.assertIn("An incomplete creative direction is a valid brief for Creator", plan)
        self.assertIn("Commission directly when the user's own words settle every required field",
                      creative_section("execute"))

    def test_reference_search_is_conditional_and_research_can_finish(self):
        research = creative_reference("reference-research.md")
        self.assertIn("Skip extra searching", research)
        self.assertIn("2-4 candidates overall", research)
        self.assertIn("A research-only request ends with the comparison", research)
        self.assertIn("A search snippet is only a lead", research)
        self.assertIn("mark it uninspected", research)
        self.assertIn("suggested:", research)
        self.assertIn("user-decided:", research)
        self.assertIn("open:", research)

    def test_reference_evidence_does_not_authorize_upload(self):
        research = creative_reference("reference-research.md")
        self.assertIn("inspiration only; production reuse/upload not authorized", research)
        self.assertIn("Neither Assistant's brief shape nor a capture path conveys consent", research)
        execute = creative_section("execute")
        self.assertIn("explicit consent for that asset and operation", execute)
        self.assertIn('A path, a public URL, a direction choice or "use this" is not consent', execute)
        self.assertIn("an omitted permission is unknown, not yes", execute)
        self.assertIn("Missing permission blocks the affected operation", execute)
        self.assertIn("Research examples are inspiration, never production inputs", execute)

    def test_handoff_and_transport_keep_client_boundary(self):
        execute = creative_section("execute")
        self.assertIn("You are the only client of the media hands", execute)
        for line in ("skill: <verb>-<subject>", "intent: new | revise", "deliver: <absolute durable directory>",
                     "budget: <grant>", "form:"):
            self.assertIn(line, execute)
        self.assertIn('specialist_call(target="creator", kind="inquiry")', execute)
        self.assertIn("Never send a design of your own for it to fill in", execute)
        for hand in ("image-creator", "video-creator", "audio-creator"):
            self.assertIn(f"`{hand}`", execute)
        self.assertIn('specialist_call(target="<hands>", message=<the text>, kind="work")', execute)
        self.assertIn("Transport grants nothing", execute)
        self.assertIn("never retry an unknown result or switch backends", execute)
        self.assertIn("never add form keys", execute)

    def test_approval_relay_preserves_authority_and_identity(self):
        execute = creative_section("execute")
        for phrase in (
            "relay the user's decision in the same conversation",
            "Never compute, refresh or invent a hash",
            "A Budget line is not proposal approval, and proposal approval is not more spend",
            "An approved study is not an approved final",
            "Never invent an approval",
        ):
            self.assertIn(phrase, execute)

    def test_analysis_preview_and_final_are_distinct(self):
        inspection = creative_reference("inspection.md")
        self.assertIn("Analysis findings can be the final deliverable", inspection)
        self.assertIn("A proposal/preview is an approval stop", inspection)
        self.assertIn("Never present an input or reference example", inspection)
        self.assertIn("rather than mandating duplicate measurements", inspection)
        self.assertIn("Required failures block acceptance", inspection)
        self.assertIn("not a listening verdict", inspection)

    def test_hands_reference_catalog_routes_to_engineering(self):
        plan = creative_section("plan")
        self.assertIn("(../../engineering/change/repository/SKILL.md)", plan)
        self.assertIn("Producing media stays with the hands", plan)
        self.assertIn("Assessing, adding to, or improving managed hands reference catalogs", plan)
        self.assertIn("whether the user wants an asset or a managed reference change", plan)
        self.assertIn("not by words such as card, icon, style or reference alone", plan)
        target = (workflow("change-repository") / "SKILL.md").resolve()
        self.assertEqual((TECHNIC_DIR / "../../engineering/change/repository/SKILL.md").resolve(), target)
        self.assertTrue(target.is_file(), target)

    def test_dependencies_and_publish_are_not_duplicated(self):
        plan = creative_section("plan")
        self.assertIn("never opens a duplicate job for the same unit", plan)
        self.assertIn("passed unchanged", plan)
        self.assertIn("Keep service-side drafts with the `service-drafts` technic", plan)
        explainer = flat(guide("explainer-video"))
        self.assertIn("does not mean \"no character\"", explainer)
        self.assertIn("do not duplicate their requests", explainer)
        self.assertIn("not a completed musical deliverable", flat(guide("music-video")))

    def test_legacy_shelves_are_gone_and_never_a_fallback(self):
        for skill in creative_skills():
            self.assertFalse((skill.parent / "references/legacy").exists(), skill)
            self.assertNotIn("references/legacy", text(skill))
        self.assertNotIn("references/legacy", creative_reference("inspection.md"))
        self.assertIn("never a fallback after a failed current Card job", flat(guide("card")))
        self.assertIn("fall back to an archived method", creative_section("execute"))
        for name in ("generated-video", "html-motion", "composite-media", "pixel-art", "pixel-video"):
            self.assertFalse((TECHNIC_DIR / "references" / f"{name}.md").exists())
        # A retired guide is not a workflow of its own; pixel-art is one, with no Client guide.
        for name in ("generated-video", "html-motion", "composite-media", "pixel-video"):
            self.assertFalse((workflow("commission-card").parent / name).exists(), name)
        self.assertEqual(creative_parts("pixel-art")[0], "")

    def test_retired_house_rules_have_no_active_references(self):
        docs = creative_docs()
        for skill in (TECHNIC_SKILL, workflow("commission-card") / "SKILL.md", workflow("commission-mix") / "SKILL.md"):
            self.assertIn(skill, docs)
        for path in docs:
            self.assertNotRegex(
                path.read_text(encoding="utf-8"),
                r"house-formats/|expressions/|production-facts\.md",
                path,
            )

    def test_creative_has_no_card_units(self):
        for skill in creative_skills():
            frontmatter = skill.read_text(encoding="utf-8").split("---", 2)[1]
            self.assertNotIn("card_units", frontmatter, skill)
            self.assertNotIn("assignee:", frontmatter, skill)
            self.assertNotIn("runtime_cap", frontmatter, skill)

    def test_retention_does_not_delete_frozen_work(self):
        ops = creative_reference("media-ops.md")
        self.assertIn("Acceptance is not blanket permission", ops)
        self.assertIn("frozen bundle, proposal, receipt or original input", ops)

    def test_common_modes_preserve_creative_approval_and_evidence_rules(self):
        kernel = text(KERNEL / "SKILL.md")
        self.assertNotIn("There is no second approval gate", kernel)
        self.assertIn("does not waive a capability's later exact-proposal", kernel)
        self.assertIn("consultation and reference research alone authorize no production",
                      creative_section("plan"))
        self.assertIn("do not apply this inspection floor or feedback loop to ordinary completions", kernel)
        self.assertIn("does not authorize deletion of original inputs", kernel)

    def test_normal_creative_completion_delivers_without_broker_inspection(self):
        # Static routing contract, not a real-model selection test.
        root = text(KERNEL / "SKILL.md")
        execute = creative_section("execute")
        inspection = creative_reference("inspection.md")
        self.assertIn("Plan -> Execute -> Deliver", root)
        self.assertIn("Other domains' QA is unchanged", root)
        self.assertIn("Normal completion ends in delivery", execute)
        self.assertIn("run no inspection pass of your own and do not ask Creator to review", execute)
        self.assertNotIn("`qa-creative`", root)
        self.assertNotIn("`qa-creative`", execute)
        self.assertIn("runs only on an explicit user inspection request, inside `creative-commissioning`", root)
        self.assertIn("Inspect media only on an explicit user inspection request", execute)
        self.assertIn("For the brief check, read [inspection.md](references/inspection.md) before inspecting",
                      execute)
        self.assertIn("Inspect the named artifacts and criteria once, then return findings", execute)
        self.assertIn("Do not chain inspections, launch an autonomous correction or iterate until acceptable",
                      execute)
        self.assertIn("The feedback loop in the kernel's `<QualityAssurance>` does not apply here", execute)
        self.assertIn("(references/inspection.md)", execute)
        self.assertIn("A required failure still blocks final readiness and dependent use", execute)
        self.assertIn("attach the actual file when supported", execute)
        self.assertIn("composition and progression", execute)
        ops = creative_reference("media-ops.md")
        self.assertIn("No separate QA acceptance is required before showing a candidate", ops)
        self.assertNotIn("creative/qa/SKILL.md", ops)
        self.assertIn("Do not dispatch repairs from this inspection", inspection)
        self.assertIn("Apply the floor in the kernel's `<QualityAssurance>`", inspection)

    def test_resident_handoff_distinguishes_outcome_from_authority_source(self):
        # Static contract check only, not live model behavior: the doc must
        # require separating WHO decided (with its source/scope) from the
        # agent's own outcome/choice, key meaning only, not an exact sentence.
        resident = text(KERNEL / "references/execute/resident-sessions.md")
        self.assertIn("separate the user's actual decision (source, affected proposal and scope), "
                       "your implementation choice and an unapproved suggestion", resident)
        self.assertIn("or renew an old grant on resume", resident)

    def test_creative_continuation_preserves_human_authority(self):
        execute = creative_section("execute")
        self.assertIn("The user's pick is a human decision; record it separately from "
                      "Creator's recommendation", execute)
        self.assertIn("Creator's output is advice: it approves nothing, releases no spend", execute)
        self.assertIn("Keep the original purpose, audience and must-keep conditions in every dependent form",
                      execute)
        resident = text(KERNEL / "references/execute/resident-sessions.md")
        self.assertIn("separate the user's actual decision (source, affected proposal and scope), "
                      "your implementation choice and an unapproved suggestion", resident)

    def test_qa_version_binding_prevents_latest_saved_assumption(self):
        qa = text(KERNEL / "SKILL.md")
        self.assertIn("Reconcile assembled versions", qa)
        self.assertIn("A local file, approved preview, completed transport and reopened remote "
                       "draft are distinct states", qa)
        self.assertIn("Do not claim the latest version was saved because an earlier one was", qa)

    def test_resident_reference_leaves_tool_behavior_to_the_plugin_skill(self):
        resident = text(KERNEL / "references/execute/resident-sessions.md")
        kernel = text(KERNEL / "SKILL.md")
        skill_ref = 'skill_view(name="specialist-call:manage-conversations")'
        self.assertIn(skill_ref, resident)
        self.assertIn(skill_ref, kernel)
        self.assertIn("the plugin skill's status table says what its status permits", resident)
        self.assertIn("An uncertain one (`unknown`, `interrupted`, a timeout) follows the skill's "
                      "\"Uncertain results\" before any resend, close or replacement", resident)
        self.assertNotIn("requires a recorded dead process group", resident)
        self.assertNotIn("Do not signal stored PIDs or steal locks", resident)

    def test_user_listening_is_attributed_criterion_evidence(self):
        speech = flat(guide("speech"))
        self.assertIn("file/version, criterion and user's actual observation", speech)
        self.assertIn("not your own listening verdict", speech)
        self.assertIn("A general \"accepted\" is not a listening observation", creative_reference("inspection.md"))

    def test_card_revision_pairs_with_real_public_authored_path(self):
        # The Client remains outcome-led; execute the paired producer's validator
        # rather than only checking that two documents claim the feature exists.
        client = flat(guide("card"))
        self.assertIn("existing editable source", client)
        self.assertIn("Your implementation choice is not the user's scope change", client)
        self.assertNotIn("layout_html", client)
        self.assertNotIn("copy_blocks", client)
        root = PUBLIC_ROOT / "hermes"
        helper = root / "profiles/image-creator/skills/pipeline/scripts/card.py"
        loader = importlib.util.spec_from_file_location("paired_card", helper)
        card = importlib.util.module_from_spec(loader)
        loader.loader.exec_module(card)
        with tempfile.TemporaryDirectory(prefix="paired-card-") as work:
            source = Path(work) / "layout.html"
            source.write_text('<style>h1{text-align:center;font-size:108px}</style>'
                              '<section data-card-tile="1"><h1 data-card-copy="title">Exact title</h1></section>')
            spec = {"title": "Exact title", "destination": "1500x600", "style": "Existing centered design",
                    "layout_html": str(source)}
            self.assertEqual(card.validate(spec, "create")["width"], 1500)
            source.write_text(source.read_text().replace("Exact title", "Changed title"))
            with self.assertRaisesRegex(ValueError, "copy differs"):
                card.validate(spec, "create")
        build = commissioning("card")
        self.assertIn('authored-layout/custom-style Card', build)
        self.assertIn('kind="work"', build)


class CreativeCommissioningTests(unittest.TestCase):
    """Creative has no entries, like engineering: a workflow per subject over one commissioning technic."""

    def test_the_commissioning_technic_has_plan_and_execute_sections_at_one_level(self):
        text = (technic(CREATIVE_TECHNIC) / "SKILL.md").read_text()
        self.assertEqual(re.findall(r"^## (Plan|Execute)$", text, re.MULTILINE), ["Plan", "Execute"])
        plan, execute = text.split("\n## Execute\n", 1)
        self.assertEqual(re.findall(r"^#{2,} (.+)$", plan, re.MULTILINE),
                         ["Plan", "Choose the conversation, not a production leaf", "Client decisions",
                          "References and dependencies", "Handoff"])
        self.assertEqual(re.findall(r"^#{2,} (.+)$", execute, re.MULTILINE),
                         ["Subject workflows", "Choosing the leaf", "Consulting Creator", "Filling the form",
                          "The handoff text", "Transport", "Supervising", "Direct delivery", "Requested inspection"])

    def test_the_commissioning_technic_holds_the_four_references_and_links_every_workflow(self):
        commissioning = technic(CREATIVE_TECHNIC)
        self.assertEqual(sorted(path.name for path in (commissioning / "references").iterdir()),
                         sorted(CREATIVE_REFERENCES))
        body = (commissioning / "SKILL.md").read_text()
        execute = creative_section("execute")
        for subject in CREATIVE_SUBJECTS:
            with self.subTest(subject=subject):
                link = f"../../creative/commission/{subject}/SKILL.md"
                self.assertIn(f"]({link})", execute)
                self.assertEqual((commissioning / link).resolve(), (workflow(f"commission-{subject}") / "SKILL.md").resolve())
        for name in CREATIVE_REFERENCES:
            self.assertIn(f"](references/{name})", body, name)

    def test_the_kernel_routes_creative_through_its_workflows_and_technic(self):
        kernel = text(KERNEL / "SKILL.md")
        self.assertIn("In every other mode, select the workflow the index lists for the deliverable", kernel)
        for retired in ("select the relevant entry", "`plan-` or `execute-` entry", "Creative has no entries"):
            self.assertNotIn(retired, kernel)
        sentence = kernel.split("Creative: a creative job", 1)[1].split("Marketing:", 1)[0]
        self.assertIn("`creative-commissioning`", sentence)
        self.assertIn("`commission-card` under `creative/commission`", sentence)
        self.assertIn("\"Choose the conversation, not a production leaf\"", sentence)
        self.assertIn('skill_view(name="creative-commissioning")', sentence)
        self.assertIn("`${HERMES_SKILL_DIR}/../technic/creative-commissioning/SKILL.md`", sentence)
        for needle in ("inside `creative-commissioning`, never as a routine stage",
                       "promote it to `creative-commissioning`'s Execute, whose \"Requested inspection\"",
                       "its check is `creative-commissioning`'s delivery check",
                       "For creative, use direct delivery in `creative-commissioning`"):
            with self.subTest(needle=needle):
                self.assertIn(needle, kernel)

    def test_no_assistant_skill_names_a_retired_creative_entry(self):
        tests = KERNEL / "tests"
        for path in sorted(SKILLS.rglob("*")):
            if not path.is_file() or path.is_relative_to(tests) or "__pycache__" in path.parts:
                continue
            body = path.read_text(errors="ignore")
            for name in RETIRED_CREATIVE_ENTRIES:
                with self.subTest(path=path.relative_to(SKILLS).as_posix(), entry=name):
                    self.assertNotIn(name, body)
        self.assertEqual([name for name in ENTRIES if name.endswith("-creative")], [])
        for old in ("plan", "execute"):
            self.assertFalse((SKILLS / "creative" / old).exists(), old)


if __name__ == "__main__":
    unittest.main()
