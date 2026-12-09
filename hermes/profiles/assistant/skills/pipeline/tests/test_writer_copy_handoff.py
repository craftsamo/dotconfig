"""Copy gates preserve claims and terms without accepting analysis as a draft."""

import unittest

from _entries import entry
from _public_writer_acceptance import public_raw, public_text


def text(path):
    return " ".join(path.read_text().split())


class WriterCopyHandoffTest(unittest.TestCase):
    def test_plan_routes_three_copy_leaves(self):
        plan = text(entry("plan-writing") / "references/copy.md")
        index = text(entry("plan-writing") / "SKILL.md")
        self.assertIn("QA `prose`", plan)
        for verb in ("write", "edit", "analyze"):
            self.assertIn(f"`{verb}-copy`", plan)
            self.assertIn(f"`{verb}-copy`", index)
        self.assertIn("existing `marketing-copy` briefs", plan)
        self.assertIn("custom destination", plan)

    def test_adjacent_families_and_conditional_action(self):
        plan = text(entry("plan-writing") / "references/copy.md")
        for reference in ("post.md", "message.md", "documentation.md"):
            self.assertIn(f"`{reference}`", plan)
        self.assertIn("X posts and threads use the `x-post` workflow and Instagram captions `post.md`", plan)
        self.assertIn("X post copy sent through this route instead of the `x-post` workflow", plan)
        self.assertIn("An awareness announcement need not have a CTA", plan)
        self.assertIn("offer corrections require supporting evidence", plan)
        self.assertIn("other social platforms keep marketing Execute's existing drafting contract", plan)

    def test_marketing_controller_releases_accepted_copy_parts(self):
        execution = text(entry("execute-marketing") / "SKILL.md")
        for verb in ("write", "edit", "analyze"):
            self.assertIn(f"{verb}-copy", execution)
        self.assertIn("independent writing QA", execution)
        self.assertIn("Release each Writer unit through the workflow for that part's own destination and format",
                      execution)
        planning = text(entry("plan-marketing") / "SKILL.md")
        self.assertIn("each text part through the workflow for its own destination and format", planning)
        self.assertIn("consumes accepted text unchanged", execution)
        self.assertIn("findings go back to the same Writer", execution)
        self.assertIn("No Publish/P1 grant", execution)

    def test_marketing_falls_back_to_the_commissioning_technic_and_owns_its_rules(self):
        execution = " ".join(text(entry("execute-marketing") / "SKILL.md").split())
        planning = " ".join(text(entry("plan-marketing") / "SKILL.md").split())
        for body in (execution, planning):
            self.assertIn('"When no workflow covers the deliverable"', body)
            self.assertIn('skill_view(name="writer-commissioning")', body)
            self.assertNotIn("writing/plan", body)
            self.assertNotIn("writing/execute", body)
        self.assertIn("with its post IDs and media mapping", execution)
        self.assertIn("a named owner", execution)
        for rule in ("resolves to an entry of the project's fact ledger",
                     "the applicable entries are pasted in",
                     "Voice anchors, required and banned terms and the default tone come from the positioning "
                     "record when one exists, without overriding a voice the user decided",
                     "boundaries and offer cadence are decided in the campaign plan, never by Writer"):
            self.assertIn(rule, planning)

    def test_copy_gate_uses_operation_and_evidence(self):
        gate = public_raw("index.md")
        served = gate.split("## Served copy gate", 1)[1].split("## Outline gate", 1)[0]
        self.assertNotIn("scripts/lint.py", served)
        for verb in ("write", "edit", "analyze"):
            self.assertIn(f"`{verb}-copy`", served)
        self.assertIn("NOT verified", served)
        self.assertIn("Humanizer is explicit-request only", served)
        self.assertIn("not a new sales page requiring a CTA", served)
        self.assertNotIn("japanese-writing/scripts/", gate)

    def test_copy_draft_protects_terms_and_does_not_certify_performance(self):
        prose = public_text("prose.md")
        self.assertIn("Protected conditions must remain associated", prose)
        self.assertIn("authorized edit scope and untouched fields", prose)
        self.assertIn("not fail an awareness announcement solely for lacking a CTA", prose)
        self.assertIn("legal compliance or conversion lift", prose)
        self.assertIn("independent QA never rewrites the copy", prose)

    def test_analysis_needs_no_new_copy_and_script_remains_legacy(self):
        prose = public_text("prose.md")
        self.assertIn("report needs no new headline, offer, testimonial, CTA", prose)
        self.assertIn("unsolicited replacement draft", prose)
        self.assertIn("scripts still use `script.md`", prose)

    def test_part_handoff_is_verbatim_after_independent_acceptance(self):
        execution = text(entry("execute-writing") / "SKILL.md")
        for verb in ("write", "edit", "analyze"):
            self.assertIn(f"`{verb}-copy`", execution)
        self.assertIn("consumer after independent writing QA", execution)
        self.assertIn("no local shortening or humanizer rewrite", execution)
        self.assertIn("changed approved text needs renewed approval", execution)
        self.assertIn("analyze-copy report is decision input, not publishable copy", execution)


if __name__ == "__main__":
    unittest.main()
