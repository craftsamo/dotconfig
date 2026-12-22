"""The team's media agents' hands leaves: the live leaf checks on ``<team>/<agent>/skills/pipeline/``.

Fixture trees are temporary ``hermes/`` roots; agent and subject names are neutral.
"""

from __future__ import annotations

import importlib.util
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "validate-profile-skills.py"
SPEC = importlib.util.spec_from_file_location("validate_profile_skills_team_hands", SCRIPT)
assert SPEC and SPEC.loader
VALIDATOR = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(VALIDATOR)
TEAM = VALIDATOR._load_sibling("hermes_team_ownership", "team_ownership.py")
SOURCE_TREE = VALIDATOR._load_sibling("hermes_source_tree", "source_tree.py")

AGENT = "audio-creator"
OTHER = "video-creator"
LEAF = (
    "---\n"
    "name: {name}\n"
    "description: One clip made by a model.\n"
    "metadata:\n"
    "  hermes:\n"
    "    category: hands\n"
    "    hands: {hands}\n"
    "    cost: free\n"
    "    output: clip.wav\n"
    "    form:\n"
    "{form}"
    "---\n<Procedure>\n</Procedure>\n"
)
FORM = "      what_for: {required: true}\n      note: {required: false}\n"


class TeamHandsTest(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.hermes = Path(self._tmp.name) / "hermes"
        self.hermes.mkdir()

    def skills(self, agent: str) -> Path:
        return SOURCE_TREE.team_dir(self.hermes) / agent / "skills"

    def leaf(self, agent: str, rel: str, name: str, form: str = FORM, hands: str | None = None) -> Path:
        path = self.skills(agent) / "pipeline" / rel / "SKILL.md"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(LEAF.format(name=name, hands=hands or agent, form=form), encoding="utf-8")
        return path

    def validate(self) -> tuple[dict[str, str], list[str]]:
        errors: list[str] = []
        served = VALIDATOR.validate_team_hands(errors, TEAM.Sources(self.hermes, None))
        return served, errors

    def test_valid_leaf_passes_and_maps_its_subject(self) -> None:
        self.leaf(AGENT, "speech/generate", "generate-speech")
        self.leaf(OTHER, "clip/generate", "generate-clip")
        served, errors = self.validate()
        self.assertEqual([], errors)
        self.assertEqual({"speech": AGENT, "clip": OTHER}, served)

    def test_leaf_at_the_wrong_depth_is_reported(self) -> None:
        self.leaf(AGENT, "speech/generate/app", "generate-speech-app")
        _, errors = self.validate()
        self.assertEqual(1, len(errors), errors)
        self.assertTrue(errors[0].startswith(f"agent {AGENT}: "), errors)
        self.assertIn("<subject>/<verb>/SKILL.md", errors[0])

    def test_name_path_mismatch_is_reported(self) -> None:
        self.leaf(AGENT, "speech/generate", "generate-voice")
        _, errors = self.validate()
        self.assertTrue(any("frontmatter name must be generate-speech" in e for e in errors), errors)

    def test_hands_of_another_agent_is_reported(self) -> None:
        self.leaf(AGENT, "speech/generate", "generate-speech", hands=OTHER)
        _, errors = self.validate()
        self.assertTrue(any(f"hands must be {AGENT}" in e for e in errors), errors)

    def test_form_field_without_note_or_required_is_reported(self) -> None:
        self.leaf(AGENT, "speech/generate", "generate-speech", form="      what_for: {label: x}\n")
        _, errors = self.validate()
        self.assertTrue(any("carry a `note` field" in e for e in errors), errors)
        self.assertTrue(any("must set required" in e for e in errors), errors)

    def test_subject_served_by_two_agents_is_reported(self) -> None:
        self.leaf(AGENT, "speech/generate", "generate-speech")
        self.leaf(OTHER, "speech/edit", "edit-speech")
        served, errors = self.validate()
        self.assertEqual(1, len(errors), errors)
        self.assertIn(f"subject speech is owned by both {OTHER} and {AGENT}", errors[0])
        self.assertEqual({"speech": OTHER}, served)

    def test_no_commissioning_workflow_and_a_technic_shelf_pass(self) -> None:
        self.leaf(AGENT, "speech/generate", "generate-speech")
        technic = self.skills(AGENT) / "technic" / "tool" / "SKILL.md"
        technic.parent.mkdir(parents=True)
        technic.write_text("---\nname: tool\ndescription: x\n---\n", encoding="utf-8")
        _, errors = self.validate()
        self.assertEqual([], errors)

    def test_subject_reference_is_not_a_leaf(self) -> None:
        self.leaf(AGENT, "speech/generate", "generate-speech")
        brief = self.skills(AGENT) / "pipeline" / "speech" / "references" / "brief.md"
        brief.parent.mkdir(parents=True)
        brief.write_text("# brief\n", encoding="utf-8")
        _, errors = self.validate()
        self.assertEqual([], errors)

    def test_agent_without_a_team_directory_is_skipped(self) -> None:
        self.assertEqual(({}, []), self.validate())

    def test_the_real_team_passes(self) -> None:
        errors: list[str] = []
        VALIDATOR.validate_team_hands(errors, TEAM.Sources(Path(__file__).resolve().parents[2], None))
        self.assertEqual([], errors)


if __name__ == "__main__":
    unittest.main()
