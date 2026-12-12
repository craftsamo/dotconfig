"""Script acceptance verifies text boundaries, not an imagined media result."""

import unittest

from _entries import technic
from _writer_acceptance import acceptance_dir, acceptance_raw, acceptance_text

SCRIPT_WORKFLOWS = ("script-narration", "script-screenplay", "script-storyboard", "script-comic", "script-slides")


def text(path):
    return " ".join(path.read_text().split())


class WriterScriptHandoffTest(unittest.TestCase):
    def test_scripts_are_accepted_against_the_script_contract(self):
        commissioning = text(technic("writer-commissioning") / "SKILL.md")
        self.assertIn("`prose.md` gates reader-facing prose (QA `prose`: post, article, document, message), "
                      "`script.md` producer-facing scripts (QA `script`: the script workflows)", commissioning)
        self.assertTrue((acceptance_dir() / "script.md").is_file())

    def test_the_gate_names_every_script_workflow(self):
        index = acceptance_raw("index.md")
        served = " ".join(index.split("## Served script gate", 1)[1].split("## Outline gate", 1)[0].split())
        for name in SCRIPT_WORKFLOWS:
            self.assertIn(f"`{name}`", served)

    def test_gate_routes_analysis_before_draft_requirements(self):
        index = acceptance_raw("index.md")
        served = index.split("## Served script gate", 1)[1].split("## Outline gate", 1)[0]
        self.assertNotIn("scripts/lint.py", served)
        self.assertIn("an analysis of one uses its analysis-report branch", " ".join(served.split()))
        self.assertIn("never require the analysis report".lower(), served.lower())
        self.assertIn("Humanizer is explicit-request only", served)
        self.assertIn("NOT verified", served)

    def test_draft_gate_inspects_raw_exports_and_ids(self):
        gate = acceptance_text("script.md")
        self.assertIn("raw speech file contains words only", gate)
        self.assertIn("retired IDs outside verbatim text", gate)
        self.assertIn("requester and consumer", gate)
        self.assertIn("a stale export is not the revised script", gate)
        self.assertIn("Old timing/media evidence may not cover revised words", gate)
        self.assertIn("Do not research new facts, render, synthesize or publish in QA", gate)

    def test_analysis_report_is_not_a_script_part(self):
        gate = acceptance_raw("script.md")
        analysis = " ".join(gate.split("## Script analysis", 1)[1].split("## Evidence", 1)[0].split())
        self.assertIn("no new scenes, dialogue, speaker roster, narration export", analysis)
        self.assertIn("not a production part", analysis)
        self.assertIn("descriptions need not invent faults", analysis)


if __name__ == "__main__":
    unittest.main()
