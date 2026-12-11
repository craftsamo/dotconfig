"""Editorial scores supplement evidence; they never replace scope or approval.

The rubric itself lives with the requester that applies it, in the writer-commissioning technic's
`references/acceptance/` (see `_writer_acceptance.py`); this file also guards that the technic stays thin
instead of re-accumulating a second copy, and that writing has no entries of its own to hold one.
"""

import unittest

from _entries import ENTRIES, ENTRY_ROOT, technic
from _writer_acceptance import ACCEPTANCE_REL, ACCEPTANCE_STEMS, acceptance_raw, acceptance_text


def text(path):
    return " ".join(path.read_text().split())


class WriterScoringTest(unittest.TestCase):
    def test_scoring_has_one_definition_inside_existing_gate(self):
        for mode in ("plan", "execute", "qa"):
            self.assertNotIn(f"{mode}-writing", ENTRIES)
            self.assertFalse((ENTRY_ROOT / "writing" / mode).exists(), mode)
        self.assertTrue((technic("writer-commissioning") / "SKILL.md").is_file())
        rubric = acceptance_text("index.md")
        for axis in ("Naturalness", "Density and concision", "Function and navigation",
                     "Logical clarity", "Integrity", "Demonstration"):
            self.assertIn(f"| {axis} |", rubric)
        for anchor in ("95-100", "90-94", "80-89", "below 80", "unverified"):
            self.assertIn(f"| {anchor} |", rubric)
        self.assertIn("every applicable axis is at least 90", rubric)
        self.assertIn("the mean of the scored axes is at least 92", rubric)
        self.assertIn("Purpose and fidelity are hard gates", rubric)
        self.assertIn("Never average away", rubric)
        self.assertIn("v1.5.0", rubric)

    def test_scores_cannot_hide_missing_evidence_or_invent_scope(self):
        rubric = acceptance_text("index.md")
        self.assertIn("unverified with no numeric score", rubric)
        self.assertIn("not applicable with a reason", rubric)
        self.assertIn("A valid unchanged edit can score 95 or above", rubric)
        self.assertIn("Never demand invented findings", rubric)
        self.assertIn("Scores describe reader cost, never authorship", rubric)
        self.assertIn("neither user approval nor publication authorization", rubric)
        self.assertIn("do not assume Writer's profile-local references are loaded", rubric)

    def test_scoring_uses_released_scope_and_format_anchors(self):
        rubric = acceptance_text("index.md")
        self.assertIn("from the released request, not the output name", rubric)
        prose = acceptance_text("prose.md")
        self.assertIn("not the target document's quality", prose)
        for name in ("Issue", "Pull request", "Explanation", "Tutorial", "Experience", "Comparison",
                     "Destination", "Assets and notes"):
            self.assertIn(f"| {name} |", prose)

    def test_revision_budget_and_latest_candidate_are_explicit(self):
        commissioning = text(technic("writer-commissioning") / "SKILL.md")
        rubric = acceptance_text("index.md")
        self.assertIn("at most two corrective returns per released unit", rubric)
        self.assertIn("does not reset the budget", rubric)
        self.assertIn("Re-read the complete latest candidate", commissioning)
        self.assertIn("never a substitute for it", commissioning)
        self.assertIn("Escalation is not acceptance", rubric)
        self.assertIn("Before releasing the unit, communicate", commissioning)
        self.assertIn("Optional improvements on a passing score of 90-94", commissioning)
        headings = {line.lstrip("#").strip() for line in acceptance_raw("index.md").splitlines()
                    if line.startswith("#")}
        for heading in ("Evidence-anchored scoring", "Correction ceiling"):
            self.assertNotIn("../qa/SKILL.md#" + heading.lower().replace(" ", "-"), commissioning)
            self.assertIn(f'"{heading}" in the', commissioning)
            self.assertIn(heading, headings)
        self.assertIn("before acceptance", rubric)
        self.assertIn("explicit corrective release", rubric)
        self.assertIn("do not re-score the settled structure or tone", rubric)

    def test_all_families_are_scored_without_extending_production_authority(self):
        rubric = acceptance_text("index.md")
        self.assertIn("Post, Article, Document, Message and Script", rubric)
        self.assertNotIn("Copy and Script", rubric)
        self.assertIn("across write/edit/analyze", rubric)
        prose = acceptance_text("prose.md")
        script = acceptance_text("script.md")
        for family in ("Post", "Article", "Document", "Message"):
            self.assertIn(f"### {family} scoring anchors", prose)
        for name in ("X", "Email", "Chat"):
            self.assertIn(f"| {name} |", prose)
        for name in ("Narration", "Comic", "Storyboard", "Screenplay", "Slide-script"):
            self.assertIn(f"| {name} |", script)
        self.assertIn("never a claim of measured duration", script)
        self.assertIn("not a defect in the analysis itself", script)

    def test_commissioning_points_at_its_own_references_and_blocks_on_failure(self):
        skill = text(technic("writer-commissioning") / "SKILL.md")
        for stem in ACCEPTANCE_STEMS:
            self.assertIn(
                'skill_view(name="writer-commissioning", '
                f'file_path="{ACCEPTANCE_REL}/{stem}.md")', skill)
        self.assertNotIn("writer-pipeline", skill)
        self.assertIn("BLOCKED", skill)
        self.assertIn("do not copy", skill.lower())
        # None of the rubric text is duplicated in the technic's own body.
        self.assertNotIn("| Naturalness |", skill)
        self.assertNotIn("at most two corrective returns", skill)
        self.assertNotIn("30 satisfied respondents", skill)
        self.assertNotIn("Narration | Spoken order", skill)


if __name__ == "__main__":
    unittest.main()
