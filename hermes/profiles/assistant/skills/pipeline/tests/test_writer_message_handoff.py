"""Message acceptance preserves intent without sending or expanding private access."""

import unittest

from _entries import technic
from _public_writer_acceptance import public_raw, public_text


def text(path):
    return " ".join(path.read_text().split())


class WriterMessageHandoffTest(unittest.TestCase):
    def test_personal_context_does_not_expand_writer_authority(self):
        commissioning = text(technic("writer-commissioning") / "SKILL.md")
        self.assertIn("does not replace", commissioning)
        self.assertIn("People/Project permission rules", commissioning)
        self.assertIn("Writer receives only the sanitized context it needs", commissioning)
        self.assertIn("never raw registry records", commissioning)

    def test_message_gate_is_not_legacy_review_or_sending(self):
        gate = public_raw("index.md")
        served = gate.split("## Served message gate", 1)[1].split("## Outline gate", 1)[0]
        self.assertNotIn("scripts/lint.py", served)
        normalized = " ".join(served.split())
        self.assertIn("never legacy lint or four-pass counts", normalized)
        self.assertIn("Analysis is a report, not a new message", normalized)
        self.assertIn("NOT verified", normalized)

    def test_intent_and_unknown_state_survive_acceptance(self):
        prose = public_text("prose.md")
        self.assertIn("preserve accept/decline/defer decisions", prose)
        self.assertIn("available retry is not proof of safe repetition", prose)
        self.assertIn("Text acceptance is not sending approval", prose)
        self.assertIn("reports must not expose secrets", prose)

    def test_analysis_is_not_a_replacement_reply(self):
        prose = public_raw("prose.md")
        analysis = prose.split("## Message analysis (analyze-message)", 1)[1].split("## Unmapped requests", 1)[0]
        self.assertIn("report needs no new greeting", analysis)
        self.assertIn("unsolicited replacement message", analysis)
        commissioning = text(technic("writer-commissioning") / "SKILL.md")
        self.assertIn("never treated as sent to the presumed recipient", commissioning)


if __name__ == "__main__":
    unittest.main()
