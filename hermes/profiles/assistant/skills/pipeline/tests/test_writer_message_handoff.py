"""Message acceptance preserves intent without sending or expanding private access."""

import unittest

from _entries import technic, workflow
from _writer_acceptance import acceptance_raw, acceptance_text


def text(path):
    return " ".join(path.read_text().split())


class WriterMessageHandoffTest(unittest.TestCase):
    def test_personal_context_does_not_expand_writer_authority(self):
        commissioning = text(technic("writer-commissioning") / "SKILL.md")
        self.assertIn("under its own People/Project permission rules", commissioning)
        self.assertIn("it is not loaded merely because the output is a message", commissioning)
        self.assertIn("The text carries only the sanitized context it needs", commissioning)
        self.assertIn("never raw registry records", commissioning)
        # What reaches Writer is what the message workflow's brief carries.
        for name in ("mail-message", "chat-message"):
            self.assertIn("Writer gets only the context the reply needs, summarized, never raw registry records",
                          text(workflow(name) / "SKILL.md"), name)

    def test_message_gate_is_not_legacy_review_or_sending(self):
        gate = acceptance_raw("index.md")
        served = gate.split("## Served message gate", 1)[1].split("## Outline gate", 1)[0]
        self.assertNotIn("scripts/lint.py", served)
        normalized = " ".join(served.split())
        self.assertIn("never legacy lint or four-pass counts", normalized)
        self.assertIn("Analysis is a report, not a new message", normalized)
        self.assertIn("NOT verified", normalized)

    def test_intent_and_unknown_state_survive_acceptance(self):
        prose = acceptance_text("prose.md")
        self.assertIn("preserve accept/decline/defer decisions", prose)
        self.assertIn("A missing response is not proof of non-delivery", prose)
        self.assertIn("Text acceptance is not sending approval", prose)
        self.assertIn("reports must not expose secrets", prose)

    def test_analysis_is_not_a_replacement_reply(self):
        prose = acceptance_raw("prose.md")
        analysis = prose.split("## Message analysis (an analysis of `mail-message` or `chat-message`)", 1)[1] \
            .split("## Unmapped requests", 1)[0]
        self.assertIn("report needs no new greeting", analysis)
        self.assertIn("unsolicited replacement message", analysis)
        commissioning = text(technic("writer-commissioning") / "SKILL.md")
        self.assertIn("never treated as sent to the presumed recipient", commissioning)


if __name__ == "__main__":
    unittest.main()
