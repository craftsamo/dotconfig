from __future__ import annotations

import importlib.util
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from .assistant_entry_fixtures import workflow_rel

SCRIPT = Path(__file__).resolve().parents[1] / "validate-profile-skills.py"
SPEC = importlib.util.spec_from_file_location("validate_profile_skills", SCRIPT)
assert SPEC and SPEC.loader
VALIDATOR = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(VALIDATOR)


GUIDE_BODY = (
    "## Use\n\nBody.\n\n"
    "## Client decisions\n\nBody.\n\n"
    "## References\n\nBody.\n\n"
    "## Acceptance\n\nBody.\n"
)
TECHNIC_SKILL = "technic/creative-commissioning/SKILL.md"


class CreativeClientReferencesTestCase(unittest.TestCase):
    """Creative alignment: the creative-commissioning technic exists; a creative
    workflow carries all four client-facing guide headings or none, and the
    technic's references/ui-design.md carries all four; local document
    references (Markdown links and backtick paths) in the workflows and the
    technic are checked, confined to the directories the kernel, entries and
    workflows own and that technic, and never point at a retired shelf. Every
    fixture is synthetic, below a patched ASSISTANT_SKILLS / HERMES_ROOT."""

    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.hermes_root = Path(self._tmp.name)
        root_patcher = mock.patch.object(VALIDATOR, "HERMES_ROOT", self.hermes_root)
        root_patcher.start()
        self.addCleanup(root_patcher.stop)

        self.skills_dir = self.hermes_root / "profiles" / "assistant" / "skills"
        self.skills_dir.mkdir(parents=True)
        skills_patcher = mock.patch.object(
            VALIDATOR, "ASSISTANT_SKILLS", self.skills_dir
        )
        skills_patcher.start()
        self.addCleanup(skills_patcher.stop)

    def technic(self, rel: str = "SKILL.md") -> str:
        """A path inside the creative-commissioning technic, relative to the skills directory."""
        return f"{VALIDATOR.ASSISTANT_CREATIVE_COMMISSIONING_DIR}/{rel}"

    def card(self, rel: str = "SKILL.md") -> str:
        """A path inside commission-card, relative to the skills directory."""
        return workflow_rel(VALIDATOR, "commission-card", rel)

    def story(self, rel: str = "SKILL.md") -> str:
        """A path inside commission-story, which carries no Client guide."""
        return workflow_rel(VALIDATOR, "commission-story", rel)

    def write(self, rel: str, text: str) -> Path:
        path = self.skills_dir / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        return path

    def build_valid_tree(self) -> None:
        self.write(
            self.technic(),
            "Routes [reference-research](references/reference-research.md), "
            "[ui-design](references/ui-design.md), [media-ops](references/media-ops.md), "
            "[inspection](references/inspection.md) and [card](../../creative/commission/card/SKILL.md).\n",
        )
        self.write(self.technic("references/reference-research.md"), "# reference research\n")
        self.write(self.technic("references/ui-design.md"), GUIDE_BODY)
        self.write(self.technic("references/media-ops.md"), "# media ops\n")
        self.write(self.technic("references/inspection.md"), "# inspection\n")
        self.write(
            self.card(),
            "[commissioning](../../../technic/creative-commissioning/SKILL.md) first; "
            "[research](../../../technic/creative-commissioning/references/reference-research.md).\n\n"
            + GUIDE_BODY
            + "\n## Leaves\n\nBody.\n",
        )
        self.write(
            self.story(),
            "[commissioning](../../../technic/creative-commissioning/SKILL.md) first; "
            "it carries no Client guide.\n\n## Leaves\n\nBody.\n",
        )

    def validate(self) -> list[str]:
        errors: list[str] = []
        VALIDATOR.validate_creative_alignment(errors)
        return errors

    def test_valid_tree_passes(self) -> None:
        self.build_valid_tree()
        self.assertEqual([], self.validate())

    def test_the_technic_must_exist(self) -> None:
        self.build_valid_tree()
        (self.skills_dir / self.technic()).unlink()
        errors = self.validate()
        self.assertEqual(f"creative commissioning technic missing: {TECHNIC_SKILL}", errors[0])
        # The workflows that link to it are broken too.
        self.assertEqual(
            sorted(f"creative reference is broken: ../../../technic/creative-commissioning/SKILL.md in {rel}"
                   for rel in (self.card(), self.story())),
            sorted(errors[1:]),
        )

    def test_a_reference_the_technic_does_not_route_is_reported(self) -> None:
        self.build_valid_tree()
        self.write(self.technic("references/notes.md"), "# Notes\n")
        self.assertEqual(
            ["creative commissioning technic SKILL.md does not route references/notes.md"], self.validate()
        )

    def test_the_technic_holds_skill_and_references_and_nothing_else(self) -> None:
        self.build_valid_tree()
        self.write(self.technic("extra.md"), "# Extra\n")
        self.write(self.technic("scripts/run.py"), "print()\n")
        self.write(self.technic(".DS_Store"), "editor metadata\n")
        self.assertEqual(
            [f"unexpected creative commissioning technic child: {self.technic(name)}"
             for name in ("extra.md", "scripts")],
            self.validate(),
        )

    def test_the_technic_references_are_flat_markdown(self) -> None:
        self.build_valid_tree()
        self.write(self.technic("references/data.json"), "{}\n")
        self.write(self.technic("references/group/notes.md"), "# Nested\n")
        self.write(self.technic("references/.DS_Store"), "editor metadata\n")
        self.skills_dir.joinpath(self.technic("SKILL.md")).write_text(
            (self.skills_dir / self.technic("SKILL.md")).read_text() + "references/data.json references/group\n"
        )
        self.assertEqual(
            sorted([f"non-markdown reference: {self.technic('references/data.json')}",
                    "no nesting below creative commissioning technic references: "
                    f"{self.technic('references/group')}"]),
            sorted(self.validate()),
        )

    def test_a_routed_index_among_the_technic_references_is_refused(self) -> None:
        """A flat `references/index.md` is a retired entry's shape: it belongs in SKILL.md."""
        self.build_valid_tree()
        self.write(self.technic("references/index.md"), "# Index\n")
        self.skills_dir.joinpath(self.technic("SKILL.md")).write_text(
            (self.skills_dir / self.technic("SKILL.md")).read_text() + "references/index.md\n"
        )
        self.assertEqual(
            [f"creative commissioning technic index must be promoted to SKILL.md: {self.technic('references/index.md')}"],
            self.validate(),
        )

    def test_the_technic_may_not_contain_a_symlink(self) -> None:
        self.build_valid_tree()
        outside = Path(self._tmp.name) / "outside.md"
        outside.write_text("# Outside\n", encoding="utf-8")
        link = self.skills_dir / self.technic("references/linked.md")
        link.symlink_to(outside)
        self.assertEqual(
            [f"creative commissioning technic must not contain symlinks: {self.technic('references/linked.md')}"],
            self.validate(),
        )

    def test_a_symlinked_technic_directory_is_refused_and_is_no_link_target(self) -> None:
        self.build_valid_tree()
        real = self.skills_dir / "technic/moved"
        (self.skills_dir / "technic/creative-commissioning").rename(real)
        (self.skills_dir / "technic/creative-commissioning").symlink_to(real, target_is_directory=True)
        errors = self.validate()
        self.assertIn(
            "creative commissioning technic must not contain symlinks: technic/creative-commissioning", errors
        )
        # The workflows' links into it resolve to a directory that is no root, so they escape.
        self.assertIn(
            "creative reference escapes the pipeline: ../../../technic/creative-commissioning/SKILL.md in "
            f"{self.card()}",
            errors,
        )
        self.assertNotIn(real.resolve(), VALIDATOR.assistant_link_roots(self.skills_dir))

    def test_a_symlinked_technic_shelf_is_no_link_root_either(self) -> None:
        self.build_valid_tree()
        elsewhere = Path(self._tmp.name) / "elsewhere"
        (self.skills_dir / "technic").rename(elsewhere)
        (self.skills_dir / "technic").symlink_to(elsewhere, target_is_directory=True)
        self.assertNotIn((elsewhere / "creative-commissioning").resolve(), VALIDATOR.assistant_link_roots())
        errors = self.validate()
        for rel in (self.card(), self.story()):
            self.assertIn(
                f"creative reference escapes the pipeline: ../../../technic/creative-commissioning/SKILL.md in {rel}",
                errors,
            )

    def test_the_real_technic_directory_is_a_link_root(self) -> None:
        self.build_valid_tree()
        technic_dir = self.skills_dir.resolve() / VALIDATOR.ASSISTANT_CREATIVE_COMMISSIONING_DIR
        self.assertIn(technic_dir, VALIDATOR.assistant_link_roots())
        self.assertNotIn(technic_dir.parent, VALIDATOR.assistant_link_roots())

    def test_an_empty_tree_reports_only_the_missing_technic(self) -> None:
        self.assertEqual([f"creative commissioning technic missing: {TECHNIC_SKILL}"], self.validate())

    def test_a_workflow_without_a_guide_passes(self) -> None:
        self.build_valid_tree()
        self.write(self.card(), "# Commission card, no guide\n")
        self.assertEqual([], self.validate())

    def test_a_registered_workflow_without_a_skill_is_the_tree_validators_to_report(self) -> None:
        self.build_valid_tree()
        (self.skills_dir / self.story()).unlink()
        self.assertEqual([], self.validate())

    def test_the_technics_references_other_than_ui_design_are_not_guides(self) -> None:
        self.build_valid_tree()
        for name in ("reference-research.md", "media-ops.md", "inspection.md"):
            with self.subTest(reference=name):
                self.write(self.technic(f"references/{name}"), "# no headings\n")
                self.assertEqual([], self.validate())

    def test_a_workflow_with_some_guide_headings_reports_each_missing_one(self) -> None:
        self.build_valid_tree()
        self.write(self.card(), "## Use\n\nBody.\n")
        self.assertEqual(
            [f"creative guide missing heading {heading!r}: {self.card()}"
             for heading in ("## Client decisions", "## References", "## Acceptance")],
            self.validate(),
        )

    def test_missing_client_sections_reported(self) -> None:
        self.build_valid_tree()
        self.write(
            self.card(),
            "## Use\n\nBody.\n\n## References\n\nBody.\n\n## Acceptance\n\nBody.\n",
        )
        self.assertEqual(
            [f"creative guide missing heading '## Client decisions': {self.card()}"], self.validate()
        )

    def test_a_heading_is_the_whole_line(self) -> None:
        self.build_valid_tree()
        self.write(self.card(), GUIDE_BODY.replace("## Acceptance", "## Acceptance criteria"))
        self.assertEqual(
            [f"creative guide missing heading '## Acceptance': {self.card()}"], self.validate()
        )

    def test_the_technics_ui_guide_must_carry_all_four_headings(self) -> None:
        self.build_valid_tree()
        ui = self.technic("references/ui-design.md")
        self.write(ui, "# no headings\n")
        self.assertEqual(
            [f"creative guide missing heading {heading!r}: {ui}"
             for heading in VALIDATOR.CREATIVE_GUIDE_HEADINGS],
            self.validate(),
        )
        self.write(ui, GUIDE_BODY.replace("## References\n\nBody.\n\n", ""))
        self.assertEqual([f"creative guide missing heading '## References': {ui}"], self.validate())

    def test_template_paths_are_not_concrete_links(self) -> None:
        self.build_valid_tree()
        self.write(
            self.technic("references/reference-research.md"),
            "Template: `../<deliverable>.md`; actual: `ui-design.md#units`.",
        )
        self.assertEqual([], self.validate())

    def test_reference_names_can_contain_retired_words(self) -> None:
        self.build_valid_tree()
        self.write(self.technic("references/facial-expressions.md"), "# example")
        self.write(
            self.technic("references/reference-research.md"),
            "See `facial-expressions.md`.",
        )
        errors: list[str] = []
        VALIDATOR.validate_creative_references(self.skills_dir, errors)
        self.assertEqual([], errors)

    def test_stale_relative_backtick_path_fails(self) -> None:
        self.build_valid_tree()
        self.write(
            self.technic("references/reference-research.md"),
            "# r\n\nSee `../references/missing.md`.\n",
        )
        self.assertEqual(
            ["creative reference is broken: ../references/missing.md in "
             f"{self.technic('references/reference-research.md')}"],
            self.validate(),
        )

    def test_a_broken_link_in_a_workflow_or_the_technic_is_reported_with_its_document(self) -> None:
        self.build_valid_tree()
        for rel, link in (
            (self.card(), "../story/missing.md"),
            (self.card(), "../../../technic/creative-commissioning/references/missing.md"),
            (self.story(), "../card/gone.md"),
            (self.technic(), "../../creative/commission/card/gone.md"),
            (self.technic(), "references/gone.md"),
        ):
            with self.subTest(rel=rel, link=link):
                path = self.write(rel, (self.skills_dir / rel).read_text() + f"\n[bad]({link})\n")
                self.assertEqual([f"creative reference is broken: {link} in {rel}"], self.validate())
                path.write_text(path.read_text().replace(f"\n[bad]({link})\n", ""))
        self.assertEqual([], self.validate())

    def test_escape_path_rejected(self) -> None:
        self.build_valid_tree()
        self.write(
            self.technic("references/reference-research.md"),
            "# r\n\nSee `../../../../../../outside/index.md`.\n",
        )
        errors = self.validate()
        self.assertTrue(
            any("creative reference escapes the pipeline" in e for e in errors),
            errors,
        )

    def test_a_workflow_may_not_reach_another_technic_or_the_technic_s_namesake(self) -> None:
        self.build_valid_tree()
        self.write("technic/other/references/notes.md", "# Another technic's reference\n")
        original = (self.skills_dir / self.card()).read_text()
        for link in ("../../../technic/other/references/notes.md",
                     "../../../technic/creative-commissioning-other/SKILL.md",
                     "../../../technic/SKILL.md"):
            with self.subTest(link=link):
                self.write(self.card(), original + f"\n[bad]({link})\n")
                self.assertEqual([f"creative reference escapes the pipeline: {link} in {self.card()}"],
                                 self.validate())
        self.write(self.card(), original)
        self.write(self.technic("references/media-ops.md"), "See [notes](../../other/references/notes.md).\n")
        self.assertEqual(
            ["creative reference escapes the pipeline: ../../other/references/notes.md in "
             f"{self.technic('references/media-ops.md')}"],
            self.validate(),
        )

    def test_the_technic_may_link_the_domains_the_pipeline_owns(self) -> None:
        self.build_valid_tree()
        self.write("engineering/change/repository/SKILL.md", "# Change repository\n")
        self.write("research/sweep/list/SKILL.md", "# Sweep\n")
        self.write("pipeline/references/execute/resident-sessions.md", "# Sessions\n")
        self.write(
            self.technic(),
            "[engineering](../../engineering/change/repository/SKILL.md) "
            "[research](../../research/sweep/list/SKILL.md) "
            "[sessions](../../pipeline/references/execute/resident-sessions.md) "
            "[card](../../creative/commission/card/SKILL.md) "
            "references/reference-research.md references/ui-design.md references/media-ops.md "
            "references/inspection.md\n",
        )
        self.assertEqual([], self.validate())

    def test_documents_beside_the_creative_ones_are_not_read_here(self) -> None:
        self.build_valid_tree()
        self.write("technic/other/SKILL.md", "[bad](references/gone.md) `../expressions/mood.md`\n")
        self.write(workflow_rel(VALIDATOR, "commission-card", "../../plan/stray.md"), "[bad](gone.md)\n")
        self.write("creative/plan/SKILL.md", "[bad](references/gone.md)\n")
        self.assertEqual([], self.validate())

    def test_a_workflow_s_own_references_are_read(self) -> None:
        self.build_valid_tree()
        self.write(self.card("references/notes.md"), "[bad](gone.md) `../expressions/mood.md`\n")
        self.assertEqual(
            [f"creative reference points at a retired shelf '../expressions/mood.md': {self.card('references/notes.md')}",
             f"creative reference is broken: gone.md in {self.card('references/notes.md')}"],
            sorted(self.validate(), reverse=True),
        )

    def test_retired_shelf_reference_rejected(self) -> None:
        self.build_valid_tree()
        self.write(
            self.card(),
            GUIDE_BODY + "\nSee `../expressions/mood.md` for the old palette.\n",
        )
        errors = self.validate()
        self.assertTrue(
            any(
                "creative reference points at a retired shelf" in e for e in errors
            ),
            errors,
        )

    def test_legacy_shelf_reference_rejected(self) -> None:
        self.build_valid_tree()
        self.write(self.technic("references/legacy/raster-image.md"), "# r\n")
        self.write(
            self.technic("references/reference-research.md"),
            "See `legacy/raster-image.md`.\n",
        )
        # The shelf itself is refused twice over: a retired link, and a directory below references/.
        self.assertEqual(
            sorted(["creative reference points at a retired shelf 'legacy/raster-image.md': "
                    f"{self.technic('references/reference-research.md')}",
                    "creative commissioning technic SKILL.md does not route references/legacy",
                    "no nesting below creative commissioning technic references: "
                    f"{self.technic('references/legacy')}"]),
            sorted(self.validate()),
        )

    def test_produced_artifact_filenames_are_not_treated_as_references(self) -> None:
        self.build_valid_tree()
        self.write(
            self.card(),
            GUIDE_BODY + "\nThe deliverable is written to `proposal.md`.\n",
        )
        self.assertEqual([], self.validate())

    def test_code_output_paths_are_not_document_references(self) -> None:
        self.build_valid_tree()
        self.write(
            self.card(),
            GUIDE_BODY + "\n```sh\ncommand --out `OUTPUT/report.md`\n```\n",
        )
        self.assertEqual([], self.validate())

    def test_runtime_fallback_paths_are_not_relative_document_links(self) -> None:
        self.build_valid_tree()
        path = self.skills_dir / self.technic()
        path.write_text(path.read_text() + '\nUse read_file on '
                        '`${HERMES_SKILL_DIR}/../../references/workspace-layout.md`.\n')
        path = self.skills_dir / self.card()
        path.write_text(path.read_text() + '\nUse read_file on '
                        '`${HERMES_SKILL_DIR}/../../../technic/creative-commissioning/SKILL.md`.\n')
        self.assertEqual([], self.validate())

    def test_skill_md_mentions_are_not_treated_as_references(self) -> None:
        self.build_valid_tree()
        self.write(
            self.card(),
            GUIDE_BODY + "\nSee `pipeline/icon/generate/SKILL.md`.\n",
        )
        self.assertEqual([], self.validate())

    def test_valid_markdown_link_and_backtick_reference_pass(self) -> None:
        self.build_valid_tree()
        self.write(
            self.technic("references/media-ops.md"),
            "See [research](reference-research.md) and `reference-research.md`.\n",
        )
        self.assertEqual([], self.validate())


if __name__ == "__main__":
    unittest.main()
