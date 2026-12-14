"""Tests for validate_hands_routing (Assistant commissioning workflows <->
installed hands leaves coverage check) plus a real runtime-discovery regression for every
installed hands leaf across all three hands profiles. No generic generated
catalog is built here: expected leaf names always come from an actual
on-disk scan of the candidate under test, never a hardcoded literal list."""

from __future__ import annotations

import importlib.util
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from .assistant_entry_fixtures import workflow_rel

SCRIPT = Path(__file__).resolve().parents[1] / "validate-profile-skills.py"
SPEC = importlib.util.spec_from_file_location("validate_profile_skills_hands_routing", SCRIPT)
assert SPEC and SPEC.loader
VALIDATOR = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(VALIDATOR)


def _leaves(*triples: tuple[str, str, str]) -> dict[str, dict[str, Path]]:
    """Build a hands_leaves mapping (profile -> {name: Path}) from (profile,
    subject, name) triples; the leaf path mirrors <verb>/<subject>/SKILL.md,
    since validate_hands_routing derives the subject from the parent dir."""
    result: dict[str, dict[str, Path]] = {}
    for profile, subject, name in triples:
        verb = name.split("-", 1)[0]
        result.setdefault(profile, {})[name] = Path(f"/fake/{profile}/{subject}/{verb}/SKILL.md")
    return result


def _table(*subjects: str) -> dict[str, str]:
    """The workflow table of a candidate that registers a ``commission-<subject>`` for each of ``subjects``."""
    return {f"commission-{subject}": f"creative/commission/{subject}" for subject in subjects}


class HandsRoutingSandboxTest(unittest.TestCase):
    """Fixture-based unit tests: ASSISTANT_SKILLS is monkeypatched to a
    temporary tree for the whole test, so no live repo file is ever written,
    and ASSISTANT_WORKFLOW_DIRS to the commissioning workflows the case registers."""

    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        self._original_root = VALIDATOR.ASSISTANT_SKILLS
        VALIDATOR.ASSISTANT_SKILLS = self.root

    def tearDown(self) -> None:
        VALIDATOR.ASSISTANT_SKILLS = self._original_root
        self._tmp.cleanup()

    def raw_workflow(self, subject: str, text: str) -> None:
        """Write the SKILL.md of ``commission-<subject>`` under its registered directory, as given."""
        path = self.root / workflow_rel(VALIDATOR, f"commission-{subject}", "SKILL.md")
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    def workflow(self, subject: str, text: str, before: str = "") -> None:
        """Write ``commission-<subject>``: ``before`` (its opener and Client guide), then its commissioning ``text``
        under the ``## Leaves`` heading."""
        self.raw_workflow(subject, f"{before}## Leaves\n\n{text}")

    def check(self, leaves, *registered: str) -> list[str]:
        errors: list[str] = []
        with patch.object(VALIDATOR, "ASSISTANT_WORKFLOW_DIRS", _table(*registered)):
            VALIDATOR.validate_hands_routing(leaves, errors)
        return errors

    def test_an_unregistered_subject_reports_no_commissioning_workflow(self) -> None:
        errors = self.check(_leaves(("audio-creator", "mix", "create-mix")))
        self.assertEqual(["hands subject has no commissioning workflow: audio-creator/mix"], errors)

    def test_a_registered_workflow_without_a_skill_is_the_tree_validators_to_report(self) -> None:
        self.assertEqual([], self.check(_leaves(("audio-creator", "mix", "create-mix")), "mix"))

    def test_clean_workflow_reports_nothing(self) -> None:
        self.workflow("mix", "| a mix | create-mix |\n")
        self.assertEqual([], self.check(_leaves(("audio-creator", "mix", "create-mix")), "mix"))

    def test_a_leaf_named_only_in_the_client_guide_or_the_frontmatter_is_not_named(self) -> None:
        leaves = _leaves(("audio-creator", "mix", "create-mix"))
        message = ["commissioning workflow does not name installed leaf: audio-creator: create-mix"]
        self.workflow("mix", "Nothing here.\n", before="---\ndescription: create-mix\n---\n## Use\n\ncreate-mix.\n\n")
        self.assertEqual(message, self.check(leaves, "mix"))
        self.workflow("mix", "create-mix\n", before="---\ndescription: create-mix\n---\n## Use\n\ncreate-mix.\n\n")
        self.assertEqual([], self.check(leaves, "mix"))

    def test_a_workflow_without_a_leaves_heading_names_no_leaf(self) -> None:
        leaves = _leaves(("audio-creator", "mix", "create-mix"))
        message = ["commissioning workflow does not name installed leaf: audio-creator: create-mix"]
        self.raw_workflow("mix", "## Use\n\ncreate-mix\n\n## Choosing and filling\n\ncreate-mix\n")
        self.assertEqual(message, self.check(leaves, "mix"))
        # The heading is a whole line of its own, not a word inside a sentence.
        self.raw_workflow("mix", "See ## Leaves and create-mix.\n## Leaves again\ncreate-mix\n")
        self.assertEqual(message, self.check(leaves, "mix"))

    def test_missing_subject_workflow_reported(self) -> None:
        self.workflow("mix", "create-mix\n")
        errors = self.check(
            _leaves(("audio-creator", "mix", "create-mix"), ("audio-creator", "sfx", "generate-sfx")), "mix"
        )
        self.assertEqual(["hands subject has no commissioning workflow: audio-creator/sfx"], errors)

    def test_orphan_workflow_without_hands_subject_reported(self) -> None:
        self.workflow("mix", "create-mix\n")
        self.workflow("pixel-art", "# nothing serves this\n")
        errors = self.check(_leaves(("audio-creator", "mix", "create-mix")), "mix", "pixel-art")
        self.assertEqual(["commissioning workflow has no hands subject: commission-pixel-art"], errors)

    def test_leaf_not_named_in_its_workflow_reported(self) -> None:
        self.workflow("mix", "create-mix\n")
        errors = self.check(
            _leaves(("audio-creator", "mix", "create-mix"), ("audio-creator", "mix", "edit-mix")), "mix"
        )
        self.assertEqual(["commissioning workflow does not name installed leaf: audio-creator: edit-mix"], errors)

    def test_leaf_name_must_match_whole_word(self) -> None:
        self.workflow("mix", "create-mix-extra\n")
        errors = self.check(_leaves(("audio-creator", "mix", "create-mix")), "mix")
        self.assertEqual(["commissioning workflow does not name installed leaf: audio-creator: create-mix"], errors)

    def test_the_technics_references_and_unregistered_directories_are_not_subjects(self) -> None:
        technic = self.root / VALIDATOR.ASSISTANT_CREATIVE_COMMISSIONING_DIR / "references"
        technic.mkdir(parents=True)
        (technic / "media-ops.md").write_text("# shared\n", encoding="utf-8")
        self.workflow("mix", "create-mix\n")
        # A directory the registry does not list is no workflow: only the table decides what is registered.
        stray = self.root / "creative/commission/pixel-art"
        stray.mkdir(parents=True)
        (stray / "SKILL.md").write_text("# not registered\n", encoding="utf-8")
        self.assertEqual([], self.check(_leaves(("audio-creator", "mix", "create-mix")), "mix"))

    def test_only_workflows_under_creative_commission_commission_a_subject(self) -> None:
        errors: list[str] = []
        table = {**_table("mix"), "x-post": "writing/x/post", "build-product": "engineering/build/product"}
        self.workflow("mix", "create-mix\n")
        with patch.object(VALIDATOR, "ASSISTANT_WORKFLOW_DIRS", table):
            VALIDATOR.validate_hands_routing(_leaves(("audio-creator", "mix", "create-mix")), errors)
            self.assertEqual({"mix": "commission-mix"}, VALIDATOR.assistant_creative_workflows())
        self.assertEqual([], errors)

    def test_multiple_profiles_report_independently(self) -> None:
        self.workflow("card", "create-card\n")
        errors = self.check(
            _leaves(("image-creator", "card", "create-card"), ("video-creator", "clip", "generate-clip")), "card"
        )
        self.assertEqual(["hands subject has no commissioning workflow: video-creator/clip"], errors)

    def test_every_message_is_reported_once_in_its_order(self) -> None:
        self.workflow("mix", "no leaf named here\n")
        errors = self.check(
            _leaves(("audio-creator", "mix", "create-mix"), ("audio-creator", "sfx", "generate-sfx")),
            "mix", "pixel-art",
        )
        self.assertEqual(
            ["hands subject has no commissioning workflow: audio-creator/sfx",
             "commissioning workflow has no hands subject: commission-pixel-art",
             "commissioning workflow does not name installed leaf: audio-creator: create-mix"],
            errors,
        )


class HandsRoutingLiveCandidateTest(unittest.TestCase):
    """Runs validate_hands + validate_hands_routing against THIS worktree's
    real, unmodified installed leaves and commissioning workflows -- catches a
    coverage regression (a subject or leaf missing from them) directly."""

    def test_every_installed_subject_has_exactly_one_registered_workflow(self) -> None:
        errors: list[str] = []
        owners: dict[str, str] = {}
        for profile in VALIDATOR.HANDS_PROFILES:
            leaves, _learned = VALIDATOR.validate_hands(profile, errors)
            for path in leaves.values():
                owners.setdefault(path.parent.parent.name, profile)
        self.assertEqual([], errors)
        workflows = VALIDATOR.assistant_creative_workflows()
        self.assertEqual(set(owners), set(workflows))
        self.assertEqual({f"commission-{subject}" for subject in owners}, set(workflows.values()))
        self.assertEqual(22, len(workflows))

    def test_real_commissioning_workflows_cover_installed_leaves(self) -> None:
        errors: list[str] = []
        hands_leaves: dict[str, dict[str, Path]] = {}
        for profile in VALIDATOR.HANDS_PROFILES:
            leaves, _learned = VALIDATOR.validate_hands(profile, errors)
            hands_leaves[profile] = leaves
        self.assertEqual([], errors, "validate_hands itself must be clean on the live candidate")
        self.assertTrue(all(hands_leaves.values()), "every hands profile must have installed leaves")
        routing_errors: list[str] = []
        VALIDATOR.validate_hands_routing(hands_leaves, routing_errors)
        self.assertEqual([], routing_errors)

    def test_mix_leaves_are_commissioned(self) -> None:
        errors: list[str] = []
        hands_leaves: dict[str, dict[str, Path]] = {}
        for profile in VALIDATOR.HANDS_PROFILES:
            leaves, _learned = VALIDATOR.validate_hands(profile, errors)
            hands_leaves[profile] = leaves
        self.assertEqual([], errors)
        for name in ("create-mix", "edit-mix", "analyze-mix"):
            self.assertIn(name, hands_leaves["audio-creator"])
        routing_errors: list[str] = []
        VALIDATOR.validate_hands_routing(hands_leaves, routing_errors)
        self.assertEqual([], routing_errors)


class HandsRuntimeDiscoveryTest(unittest.TestCase):
    """Real tools.skills_tool discovery, scoped to each hands profile's own
    skill root (never the live default search path/config), plus
    agent.skill_utils.parse_frontmatter against exactly the first 4000
    characters find_all_skills reads. This is a canonical-name regression
    check, NOT a blanket frontmatter-length cap: a leaf's total file length
    is unconstrained here, only whether its frontmatter fence closes before
    the runtime discovery cutoff."""

    def _installed_leaves(self, profile: str) -> dict[str, Path]:
        pipeline = VALIDATOR.HERMES_ROOT / "profiles" / profile / "skills" / "pipeline"
        leaves: dict[str, Path] = {}
        for path in sorted(pipeline.rglob("SKILL.md")):
            rel = path.relative_to(pipeline)
            if len(rel.parts) != 3:
                continue
            subject, verb, _ = rel.parts
            leaves[f"{verb}-{subject}"] = path
        return leaves

    def test_find_all_skills_discovers_every_leaf_once_with_real_names(self) -> None:
        import tools.skills_tool as skills_tool

        from .skill_roots import find_all_skills, search_dirs_name, search_dirs_result

        for profile in VALIDATOR.HANDS_PROFILES:
            with self.subTest(profile=profile):
                pipeline = VALIDATOR.HERMES_ROOT / "profiles" / profile / "skills" / "pipeline"
                expected = self._installed_leaves(profile)
                self.assertTrue(expected, f"{profile} must have installed hands leaves to discover")
                with patch.object(skills_tool, search_dirs_name(), return_value=search_dirs_result(pipeline)), \
                     patch.object(skills_tool, "_get_disabled_skill_names", return_value=set()), \
                     patch.object(skills_tool, "_SKILLS_CACHE", {}):
                    skills = find_all_skills()
                names = [s["name"] for s in skills]
                self.assertEqual(len(expected) + 1, len(names))  # + the pipeline root itself
                self.assertEqual(len(names), len(set(names)))
                self.assertIn(f"{profile}-pipeline", names)
                for expected_name in expected:
                    self.assertEqual(1, names.count(expected_name))
                # No generic verb/subject-only fallback name leaked through.
                for subject in {name.split("-", 1)[1] for name in expected}:
                    self.assertNotIn(subject, names)

    def test_frontmatter_name_survives_the_4000_char_discovery_cutoff(self) -> None:
        from agent.skill_utils import parse_frontmatter

        for profile in VALIDATOR.HANDS_PROFILES:
            with self.subTest(profile=profile):
                for name, path in self._installed_leaves(profile).items():
                    text = path.read_text(encoding="utf-8")
                    frontmatter, _ = parse_frontmatter(text[:4000])
                    self.assertEqual(
                        name, frontmatter.get("name"),
                        f"{path}: frontmatter must close before the runtime discovery "
                        "cutoff, or the leaf falls back to its parent directory name",
                    )


if __name__ == "__main__":
    unittest.main()
