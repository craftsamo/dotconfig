from __future__ import annotations

import importlib.util
import os
import posixpath
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from .assistant_entry_fixtures import build_assistant_tree, kernel_rel, skill_text, workflow_rel, workflow_text


SCRIPT = Path(__file__).resolve().parents[1] / "validate-profile-skills.py"
SPEC = importlib.util.spec_from_file_location("validate_profile_skills", SCRIPT)
assert SPEC and SPEC.loader
VALIDATOR = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(VALIDATOR)


def kernel_at(rel: str = "") -> str:
    """A path inside the kernel, relative to the Assistant's skills directory."""
    return kernel_rel(VALIDATOR, rel)


def workflow_at(name: str, rel: str = "") -> str:
    """A path inside a workflow, relative to the Assistant's skills directory."""
    return workflow_rel(VALIDATOR, name, rel)


X_POST = {"x-post": "writing/x/post"}
RESEARCH_TABLE = {"verify-fact-check": "research/verify/fact-check"}
# The marketing workflows the structure tests use: a Plan one (`marketing/plan/campaign`) and a Review one
# beside it in another group (`marketing/review/content`), both registered in the real table.
CAMPAIGN = "plan-campaign"
CONTENT = "review-content"


def workflows(table: dict[str, str] = X_POST):
    """Patch the workflow table."""
    return mock.patch.object(VALIDATOR, "ASSISTANT_WORKFLOW_DIRS", table)


def write_commissioning(skills: Path, text: str = "# Technic, no mapping\n") -> Path:
    """Write the writer-commissioning technic under a skills root and return its SKILL.md."""
    skill = skills / VALIDATOR.ASSISTANT_WRITER_COMMISSIONING_DIR / "SKILL.md"
    skill.parent.mkdir(parents=True, exist_ok=True)
    skill.write_text(text)
    return skill


def write_acceptance(skills: Path, *contracts: str, index: bool = True) -> Path:
    """Write the acceptance contracts the technic holds under a skills root and return their directory."""
    acceptance = skills / VALIDATOR.ASSISTANT_WRITER_COMMISSIONING_DIR / "references/acceptance"
    acceptance.mkdir(parents=True, exist_ok=True)
    if index:
        (acceptance / "index.md").write_text("# Index\n")
    for contract in contracts:
        (acceptance / f"{contract}.md").write_text("# Contract\n")
    return acceptance


def write_research_acceptance(skills: Path, *contracts: str, technic: bool = True) -> Path:
    """Write the research technic's SKILL.md (unless ``technic`` is off) and the contracts it holds under a skills
    root, and return their directory."""
    acceptance = skills / VALIDATOR.ASSISTANT_RESEARCH_COMMISSIONING_DIR / "references/acceptance"
    acceptance.mkdir(parents=True, exist_ok=True)
    if technic:
        (acceptance.parent.parent / "SKILL.md").write_text("# Technic, claims no contract\n")
    for contract in contracts:
        (acceptance / f"{contract}.md").write_text("# Contract\n")
    return acceptance


class AssistantPipelineTreeTest(unittest.TestCase):
    def test_repository_tree_is_valid(self) -> None:
        errors: list[str] = []
        refs = VALIDATOR.validate_assistant_pipeline(errors)
        self.assertEqual([], errors)
        self.assertGreater(refs, 0)

    def test_workflow_tables_agree_with_the_in_tree_suite(self) -> None:
        source = VALIDATOR.assistant_kernel() / "tests/_entries.py"
        spec = importlib.util.spec_from_file_location("assistant_pipeline_tests_entries", source)
        assert spec and spec.loader
        in_tree = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(in_tree)
        self.assertEqual(in_tree.WORKFLOW_DIRS, VALIDATOR.ASSISTANT_WORKFLOW_DIRS)
        self.assertEqual(in_tree.ENGINEERING_KIND_TECHNICS, VALIDATOR.ASSISTANT_ENGINEERING_KIND_TECHNICS)

    def test_the_assistant_has_no_entry_at_all(self) -> None:
        """Every domain is workflows over a technic: each registered skill is a `<domain>/<destination>/<format>`
        workflow, never a `<domain>/<mode>` entry."""
        self.assertEqual(
            {3}, {len(Path(rel).parts) for rel in VALIDATOR.ASSISTANT_WORKFLOW_DIRS.values()}
        )

    def test_engineering_is_seven_workflows(self) -> None:
        """Engineering's workflows are named verb-object and the technic holds the inspection rows."""
        engineering = {name: rel for name, rel in VALIDATOR.ASSISTANT_WORKFLOW_DIRS.items()
                       if rel.startswith("engineering/")}
        self.assertEqual(
            {
                "explain-code": "engineering/explain/code",
                "survey-report": "engineering/survey/report",
                "diagnose-failure": "engineering/diagnose/failure",
                "review-change": "engineering/review/change",
                "change-repository": "engineering/change/repository",
                "build-product": "engineering/build/product",
                "create-repository": "engineering/create/repository",
            },
            engineering,
        )
        self.assertEqual("technic/engineering-commissioning", VALIDATOR.ASSISTANT_ENGINEERING_COMMISSIONING_DIR)
        self.assertEqual(
            ("content-site", "stateful-webapp", "script-automation", "rendered-web-ui"),
            VALIDATOR.ASSISTANT_ENGINEERING_KIND_TECHNICS,
        )
        self.assertEqual(("change-repository", "build-product", "create-repository"),
                         VALIDATOR.ASSISTANT_ENGINEERING_BUILDING_WORKFLOWS)
        self.assertEqual(("explain-code", "survey-report", "diagnose-failure", "review-change"),
                         VALIDATOR.ASSISTANT_ENGINEERING_ANSWER_WORKFLOWS)
        self.assertEqual(set(engineering), {*VALIDATOR.ASSISTANT_ENGINEERING_BUILDING_WORKFLOWS,
                                            *VALIDATOR.ASSISTANT_ENGINEERING_ANSWER_WORKFLOWS})

    def test_creative_is_twenty_two_workflows(self) -> None:
        """Creative is one `commission-<subject>` workflow per hands subject, over one technic."""
        creative = {name: rel for name, rel in VALIDATOR.ASSISTANT_WORKFLOW_DIRS.items()
                    if rel.startswith("creative/")}
        subjects = (
            "card", "icon", "emoji", "mascot", "reimagine", "kit", "diagram", "pixel-art", "illustration",
            "clip", "music-video", "ad", "tour", "explainer-video", "promotion", "master", "story",
            "pixel-animation", "speech", "sfx", "music", "mix",
        )
        self.assertEqual({f"commission-{subject}": f"creative/commission/{subject}" for subject in subjects}, creative)
        self.assertEqual(22, len(creative))
        self.assertEqual(creative, {name: VALIDATOR.assistant_workflow_rel(name).as_posix()
                                    for name in VALIDATOR.assistant_creative_workflows().values()})
        self.assertEqual(set(subjects), set(VALIDATOR.assistant_creative_workflows()))
        self.assertEqual("technic/creative-commissioning", VALIDATOR.ASSISTANT_CREATIVE_COMMISSIONING_DIR)
        self.assertFalse(hasattr(VALIDATOR, "COMMISSIONING_SHARED_REFERENCES"))

    def test_creator_advises_every_subject_the_assistant_commissions(self) -> None:
        """Creator has one `advise-<subject>` workflow per subject the Assistant commissions."""
        subjects = set(VALIDATOR.assistant_creative_workflows())
        self.assertEqual(22, len(subjects))
        self.assertEqual(
            {f"advise-{subject}": f"advise/{subject}" for subject in subjects}, VALIDATOR.CREATOR_WORKFLOW_DIRS
        )

    def test_repository_creative_alignment_is_valid(self) -> None:
        errors: list[str] = []
        VALIDATOR.validate_creative_alignment(errors)
        self.assertEqual([], errors)

    def test_repository_engineering_alignment_is_valid(self) -> None:
        errors: list[str] = []
        VALIDATOR.validate_engineering_alignment(errors)
        self.assertEqual([], errors)

    def test_research_is_ten_workflows_named_as_the_specialists_serve_them(self) -> None:
        """Research's workflows carry the specialists' names, and the technic holds the contracts."""
        research = {name: rel for name, rel in VALIDATOR.ASSISTANT_WORKFLOW_DIRS.items() if rel.startswith("research/")}
        self.assertEqual(10, len(research))
        specialists = {**VALIDATOR.RESEARCHER_WORKFLOW_DIRS, **VALIDATOR.SEARCHER_WORKFLOW_DIRS}
        self.assertEqual({name: f"research/{rel}" for name, rel in specialists.items()}, research)
        self.assertEqual(
            {VALIDATOR.ASSISTANT_RESEARCH_COMMISSIONING_DIR: {
                "evidence-pack.md", "tradeoff-matrix.md", "fact-check.md", "guidance.md",
                "lookup.md", "sweep.md", "hunt.md"}},
            VALIDATOR.REQUIRED_QA_CONTRACTS,
        )

    def test_marketing_is_eight_workflows_that_mirror_marketers_one_to_one(self) -> None:
        """Marketing's workflows carry Marketer's names, at `marketing/<verb>/<object>` for its `<verb>/<object>`."""
        marketing = {name: rel for name, rel in VALIDATOR.ASSISTANT_WORKFLOW_DIRS.items()
                     if rel.startswith("marketing/")}
        self.assertEqual(8, len(marketing))
        self.assertEqual({name: f"marketing/{rel}" for name, rel in VALIDATOR.MARKETER_WORKFLOW_DIRS.items()}, marketing)
        self.assertEqual("technic/marketing-commissioning", VALIDATOR.ASSISTANT_MARKETING_COMMISSIONING_DIR)

    def test_repository_marketing_mirror_is_valid(self) -> None:
        errors: list[str] = []
        VALIDATOR.validate_marketing_mirror(VALIDATOR.ASSISTANT_WORKFLOW_DIRS, VALIDATOR.MARKETER_WORKFLOW_DIRS, errors)
        self.assertEqual([], errors)


class SandboxTreeTest(unittest.TestCase):
    """Structural rules verified against a synthetic tree."""

    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        self._original = VALIDATOR.ASSISTANT_SKILLS
        VALIDATOR.ASSISTANT_SKILLS = self.root

    def tearDown(self) -> None:
        VALIDATOR.ASSISTANT_SKILLS = self._original
        self._tmp.cleanup()

    def write(self, rel: str, text: str) -> Path:
        path = self.root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        return path

    def build_minimal_tree(self) -> None:
        build_assistant_tree(self.write, VALIDATOR)

    def validate(self) -> list[str]:
        errors: list[str] = []
        VALIDATOR.validate_assistant_pipeline(errors)
        return errors

    def test_minimal_tree_passes(self) -> None:
        self.build_minimal_tree()
        self.assertEqual([], self.validate())

    def test_ignores_incidental_dotfiles_without_hiding_skills(self) -> None:
        self.build_minimal_tree()
        for path in (
            kernel_at(".DS_Store"), kernel_at("references/.DS_Store"),
            kernel_at("references/execute/.DS_Store"), kernel_at("references/.editor/state"),
            workflow_at(CAMPAIGN, ".SKILL.md.swp"),
            workflow_at(CAMPAIGN, "references/.DS_Store"),
        ):
            self.write(path, "editor metadata\n")
        self.assertEqual([], self.validate())
        self.write(kernel_at(".editor/SKILL.md"), "---\nname: hidden-skill\n---\n")
        self.assertTrue(any("unexpected skill root" in e for e in self.validate()))

    def test_rejects_symlinked_workflow_before_reading_its_target(self) -> None:
        self.build_minimal_tree()
        outside = tempfile.TemporaryDirectory()
        self.addCleanup(outside.cleanup)
        target = Path(outside.name) / "workflow"
        content_dir = self.root / workflow_at(CONTENT)
        content_dir.rename(target)
        content_dir.symlink_to(target)
        self.assertEqual(
            [f"assistant pipeline must not contain symlinks: {workflow_at(CONTENT)}"],
            self.validate(),
        )

    def test_rejects_symlinks_in_references_and_hidden_directories(self) -> None:
        self.build_minimal_tree()
        for rel in (kernel_at(".editor"), workflow_at(CAMPAIGN, "references/linked.md")):
            with self.subTest(path=rel):
                path = self.root / rel
                path.parent.mkdir(parents=True, exist_ok=True)
                path.symlink_to(self.root / kernel_at("SKILL.md"))
                self.assertTrue(any("must not contain symlinks" in e for e in self.validate()))
                path.unlink()

    def test_rejects_unknown_mode_dir(self) -> None:
        self.build_minimal_tree()
        self.write(kernel_at("references/deploy/index.md"), "# nope\n")
        errors = self.validate()
        self.assertTrue(any("unexpected shared reference" in e for e in errors), errors)

    def test_chat_has_no_directory_of_its_own(self) -> None:
        self.build_minimal_tree()
        self.write(kernel_at("chat/SKILL.md"), "---\nname: stray-chat\n---\n")
        self.write(kernel_at("chat/references/extra.md"), "# Extra\n")
        errors = self.validate()
        self.assertTrue(
            any(f"unexpected assistant pipeline child: {kernel_at('chat')}" in e for e in errors), errors
        )
        self.assertTrue(any(f"unexpected skill root: {kernel_at('chat/SKILL.md')}" in e for e in errors), errors)

    def test_rejects_unrouted_leaf(self) -> None:
        self.build_minimal_tree()
        self.write(workflow_at(CONTENT, "references/pixel-art.md"), "# pixel\n")
        errors = self.validate()
        self.assertTrue(any("does not route references/pixel-art.md" in e for e in errors), errors)

    def test_accepts_valid_tree(self) -> None:
        self.build_minimal_tree()
        self.assertEqual([], self.validate())

    def test_rejects_missing_qa_contract(self) -> None:
        self.build_minimal_tree()
        contract = f"{VALIDATOR.ASSISTANT_RESEARCH_COMMISSIONING_DIR}/references/acceptance/evidence-pack.md"
        (self.root / contract).unlink()
        self.assertIn(f"QA contract file missing: {contract}", self.validate())


    def test_exhaustive_workflow_allowlist(self) -> None:
        self.build_minimal_tree()
        for name in VALIDATOR.ASSISTANT_WORKFLOW_DIRS:
            with self.subTest(name=name):
                rel = workflow_at(name)
                skill = self.root / rel / "SKILL.md"
                text = skill.read_text()
                skill.unlink()
                self.assertTrue(any(f"missing assistant workflow skill: {rel}/SKILL.md" in e for e in self.validate()))
                skill.write_text(text)

    def test_a_workflow_dropped_from_the_table_leaves_its_directory_unexpected(self) -> None:
        rel = workflow_at(CONTENT)
        text = workflow_text(CONTENT, VALIDATOR)
        table = {name: path for name, path in VALIDATOR.ASSISTANT_WORKFLOW_DIRS.items() if name != CONTENT}
        with workflows(table):
            self.build_minimal_tree()
            self.assertEqual([], self.validate())
            self.write(f"{rel}/references/leftover.md", "# Leftover\n")
            errors = self.validate()
            self.assertTrue(any(f"unexpected assistant pipeline child: {rel}" in e for e in errors), errors)
            self.write(f"{rel}/SKILL.md", text)
            self.assertTrue(any("unexpected skill root" in e and f"{rel}/SKILL.md" in e for e in self.validate()))

    def test_rejects_extra_skill_roots_even_in_fixtures(self) -> None:
        self.build_minimal_tree()
        for rel in (
            kernel_at("plan-unknown/SKILL.md"),
            kernel_at("tests/fixtures/SKILL.md"),
            kernel_at("references/plan/SKILL.md"),
            workflow_at(CAMPAIGN, "references/fixtures/SKILL.md"),
            workflow_at(CONTENT, "references/tests/SKILL.md"),
        ):
            with self.subTest(rel=rel):
                self.write(rel, "---\nname: unexpected\n---\n")
                self.assertTrue(any("unexpected skill root" in e and rel in e for e in self.validate()))

    def test_root_tests_allow_python_and_cache_but_not_skills(self) -> None:
        self.build_minimal_tree()
        self.write(kernel_at("tests/test_pipeline.py"), "def test_pipeline():\n    assert True\n")
        self.write(kernel_at("tests/__pycache__/test_pipeline.cpython-311.pyc"), "cache fixture")
        self.assertEqual([], self.validate())
        self.write(kernel_at("tests/fixtures/SKILL.md"), "---\nname: unexpected\n---\n")
        errors = self.validate()
        self.assertTrue(any("unexpected skill root" in e and kernel_at("tests/fixtures/SKILL.md") in e
                            for e in errors))

    def test_rejects_old_layout(self) -> None:
        self.build_minimal_tree()
        for rel in (kernel_at("references/chat/index.md"), kernel_at("references/plan/engineering/index.md"),
                    workflow_at(CAMPAIGN, "references/index.md")):
            self.write(rel, "# Old index\n")
        errors = self.validate()
        self.assertTrue(any("unexpected shared reference: references/chat" in e for e in errors))
        self.assertTrue(any("unexpected shared reference: references/plan/engineering" in e for e in errors))
        self.assertTrue(any("workflow index must be promoted" in e for e in errors))

    def test_a_stray_directory_in_any_directory_leading_to_workflows_is_rejected(self) -> None:
        self.build_minimal_tree()
        for holder in VALIDATOR.assistant_structure_children():
            for stray in ("stray-dir", "stray.txt"):
                with self.subTest(holder=holder.as_posix(), stray=stray):
                    path = self.root / holder / stray
                    if stray.endswith(".txt"):
                        path.write_text("stray\n")
                    else:
                        path.mkdir()
                    errors = self.validate()
                    self.assertIn(
                        f"unexpected assistant pipeline child: {(holder / stray).as_posix()}", errors
                    )
                    if stray.endswith(".txt"):
                        path.unlink()
                    else:
                        path.rmdir()
                    self.assertEqual([], self.validate())

    def test_structure_check_follows_a_deeper_workflow_table(self) -> None:
        """A workflow two levels below its group still has every directory above it checked."""
        group = VALIDATOR.assistant_workflow_rel(CAMPAIGN).parent
        deep = {**VALIDATOR.ASSISTANT_WORKFLOW_DIRS, CAMPAIGN: (group / "deep" / "leaf").as_posix()}
        with workflows(deep):
            self.build_minimal_tree()
            self.assertEqual({"leaf"}, VALIDATOR.assistant_structure_children()[group / "deep"])
            # The only diagnostic of the clean tree is the depth: four parts, not <domain>/<destination>/<format>.
            self.assertEqual(
                [f"assistant workflow path must be <domain>/<destination>/<format>: {CAMPAIGN}"], self.validate()
            )
            self.write((group / "deep" / "stray" / "references" / "leaf.md").as_posix(), "# Stray\n")
            self.write((group / "stray.txt").as_posix(), "stray\n")
            errors = self.validate()
            self.assertIn(f"unexpected assistant pipeline child: {(group / 'deep' / 'stray').as_posix()}", errors)
            self.assertIn(f"unexpected assistant pipeline child: {(group / 'stray.txt').as_posix()}", errors)

    def test_a_registered_workflow_passes_with_its_computed_fallback(self) -> None:
        fallback = "${HERMES_SKILL_DIR}/../../../pipeline/SKILL.md"
        with workflows():
            self.build_minimal_tree()
            self.assertEqual([], self.validate())
            self.assertEqual(fallback, VALIDATOR.assistant_kernel_fallback("x-post"))
            self.assertEqual(Path(X_POST["x-post"]), VALIDATOR.assistant_workflow_rel("x-post"))
            self.assertIn(fallback, (self.root / workflow_at("x-post", "SKILL.md")).read_text())
            children = VALIDATOR.assistant_structure_children()
            self.assertEqual({"x"}, children[Path("writing")])
            self.assertEqual({"post"}, children[Path("writing/x")])
            tolerant = skill_text("x-post", VALIDATOR, "X post or thread: drafts.")
            self.write(workflow_at("x-post", "SKILL.md"), tolerant)
            self.assertEqual([], self.validate())

    def test_an_unknown_skill_has_no_directory(self) -> None:
        with self.assertRaises(KeyError):
            VALIDATOR.assistant_workflow_rel("x-unknown")

    def test_an_unregistered_workflow_directory_is_refused(self) -> None:
        with workflows():
            text = workflow_text("x-post", VALIDATOR)
        with workflows({"github-issue": "writing/github/issue"}):
            self.build_minimal_tree()
            self.write(f"{X_POST['x-post']}/SKILL.md", text)
            errors = self.validate()
        self.assertIn("unexpected assistant pipeline child: writing/x", errors)
        self.assertIn("unexpected skill root: writing/x/post/SKILL.md", errors)

    def test_a_workflow_name_and_path_must_agree(self) -> None:
        with workflows({"post-x": X_POST["x-post"]}):
            self.build_minimal_tree()
            self.assertIn("assistant workflow name must be x-post: post-x", self.validate())
        self.build_minimal_tree()
        for rel in ("writing/x", "writing/x/post/extra"):
            with self.subTest(rel=rel), workflows({"x-post": rel}):
                self.write(f"{rel}/SKILL.md", skill_text("x-post", VALIDATOR, "X post workflow."))
                self.assertIn(
                    "assistant workflow path must be <domain>/<destination>/<format>: x-post", self.validate()
                )

    def test_a_workflow_description_must_frontload_destination_and_format(self) -> None:
        with workflows():
            self.build_minimal_tree()
            path = self.root / workflow_at("x-post", "SKILL.md")
            original = path.read_text()
            for description in ("General posting workflow.", "X thread workflow."):
                with self.subTest(description=description):
                    path.write_text(original.replace("X post workflow.", description))
                    self.assertIn("assistant workflow description must frontload x post: x-post", self.validate())

    def test_a_workflow_needs_the_fallback_computed_from_its_depth(self) -> None:
        with workflows():
            self.build_minimal_tree()
            path = self.root / workflow_at("x-post", "SKILL.md")
            computed = VALIDATOR.assistant_kernel_fallback("x-post")
            with workflows({"x-post": "writing/x"}):
                shallow = VALIDATOR.assistant_kernel_fallback("x-post")
            self.assertNotEqual(computed, shallow)
            path.write_text(path.read_text().replace(computed, shallow))
            self.assertIn(f"assistant workflow missing canonical fallback {computed}: x-post", self.validate())

    def test_workflows_must_not_share_or_nest_directories(self) -> None:
        self.build_minimal_tree()
        campaign = VALIDATOR.assistant_workflow_rel(CAMPAIGN).as_posix()
        for name, rel, diagnostic in (
            ("x-post", f"{campaign}/x/post",
             "assistant skills must not share or nest directories: "
             f"{CAMPAIGN} ({campaign}) and x-post ({campaign}/x/post)"),
            ("x-post", campaign,
             "assistant skills must not share or nest directories: "
             f"{CAMPAIGN} ({campaign}) and x-post ({campaign})"),
            ("x-post", "pipeline/x/post",
             "assistant skills must not share or nest directories: "
             "assistant-pipeline (pipeline) and x-post (pipeline/x/post)"),
        ):
            with self.subTest(name=name, rel=rel), workflows({CAMPAIGN: campaign, name: rel}):
                self.write(f"{rel}/SKILL.md", skill_text(name, VALIDATOR, "X post workflow."))
                self.assertIn(diagnostic, self.validate())

    def test_skill_paths_must_not_use_hidden_or_reserved_directories(self) -> None:
        self.build_minimal_tree()
        for rel in (".hidden/x/post", "writing/.x/post", "technic/x/post", "learned/x/post"):
            with self.subTest(rel=rel), workflows({"x-post": rel}):
                self.write(f"{rel}/SKILL.md", skill_text("x-post", VALIDATOR, "X post workflow."))
                self.assertIn(
                    f"assistant skill path must not use a hidden or reserved directory: x-post ({rel})",
                    self.validate(),
                )
        with workflows({CAMPAIGN: "technic/plan/campaign"}):
            errors: list[str] = []
            VALIDATOR.validate_assistant_registry(errors)
            self.assertEqual(
                [f"assistant skill path must not use a hidden or reserved directory: {CAMPAIGN} "
                 "(technic/plan/campaign)"],
                errors,
            )

    def test_a_workflow_routes_its_references(self) -> None:
        with workflows():
            self.build_minimal_tree()
            self.write(workflow_at("x-post", "references/notes.md"), "# Notes\n")
            self.assertIn("workflow SKILL.md does not route references/notes.md: x-post", self.validate())
            self.write(workflow_at("x-post", "SKILL.md"), workflow_text("x-post", VALIDATOR, ["references/notes.md"]))
            self.assertEqual([], self.validate())
            self.write(workflow_at("x-post", "references/index.md"), "# Index\n")
            self.write(workflow_at("x-post", "stray.md"), "# Stray\n")
            errors = self.validate()
            self.assertIn("workflow index must be promoted to SKILL.md: x-post", errors)
            self.assertIn(f"unexpected assistant workflow child: {workflow_at('x-post', 'stray.md')}", errors)

    def test_workflow_metadata_is_required(self) -> None:
        self.build_minimal_tree()
        original = workflow_text(CAMPAIGN, VALIDATOR)
        for old, new, diagnostic in (
            (f"name: {CAMPAIGN}", "name: wrong", "frontmatter name"),
            ("version: 1.0.0", "version: ''", "version must be a nonempty string"),
            ("category: pipeline", "category: orchestration", "category must be pipeline"),
            ("Plan campaign workflow.", "General campaign plan.", "description must frontload"),
        ):
            with self.subTest(diagnostic=diagnostic):
                self.assertIn(old, original)
                self.write(workflow_at(CAMPAIGN, "SKILL.md"), original.replace(old, new))
                self.assertTrue(any(diagnostic in e for e in self.validate()))

    def test_workflow_version_is_not_pinned_to_initial_release(self) -> None:
        self.build_minimal_tree()
        original = workflow_text(CAMPAIGN, VALIDATOR)
        for version in ("1.0.1", "2.0.0", "3.0.0-beta.1"):
            with self.subTest(version=version):
                self.write(workflow_at(CAMPAIGN, "SKILL.md"),
                           original.replace("version: 1.0.0", f"version: {version}"))
                self.assertEqual([], self.validate())

    def test_read_before_work_dependencies_cannot_be_removed(self) -> None:
        self.build_minimal_tree()
        original = workflow_text(CAMPAIGN, VALIDATOR)
        for token in (
            'skill_view(name="assistant-pipeline")',
            "<ReadBeforeWork>", "full body", "Reuse", "not a past summary", "unchanged",
            "read_file", "stop", VALIDATOR.assistant_kernel_fallback(CAMPAIGN),
        ):
            with self.subTest(token=token):
                self.assertIn(token, original)
                self.write(workflow_at(CAMPAIGN, "SKILL.md"), original.replace(token, ""))
                self.assertTrue(self.validate(), token)

    def test_kernel_fallback_leads_from_each_workflow_to_the_kernel(self) -> None:
        prefix = "${HERMES_SKILL_DIR}/"
        for name in VALIDATOR.ASSISTANT_WORKFLOW_DIRS:
            with self.subTest(name=name):
                fallback = VALIDATOR.assistant_kernel_fallback(name)
                self.assertTrue(fallback.startswith(prefix), fallback)
                reached = posixpath.normpath(posixpath.join(workflow_at(name), fallback[len(prefix):]))
                self.assertEqual(kernel_at("SKILL.md"), reached)

    def test_portable_fallbacks_pass_without_hardcoded_home(self) -> None:
        self.build_minimal_tree()
        for name in VALIDATOR.ASSISTANT_WORKFLOW_DIRS:
            text = (self.root / workflow_at(name, "SKILL.md")).read_text()
            self.assertIn(VALIDATOR.assistant_kernel_fallback(name), text)
            self.assertNotIn("~/.hermes", text)
            self.assertNotIn("index.md", text)
        self.assertEqual([], self.validate())

    def test_hardcoded_home_does_not_replace_portable_fallback(self) -> None:
        self.build_minimal_tree()
        fallback = VALIDATOR.assistant_kernel_fallback(CAMPAIGN)
        text = workflow_text(CAMPAIGN, VALIDATOR).replace(
            fallback, "~/.hermes/profiles/assistant/skills/pipeline/SKILL.md"
        )
        self.write(workflow_at(CAMPAIGN, "SKILL.md"), text)
        errors = self.validate()
        self.assertTrue(any(f"missing canonical fallback {fallback}" in e for e in errors))

    def test_workflow_requires_the_kernel_dependency(self) -> None:
        self.build_minimal_tree()
        path = self.root / workflow_at(CAMPAIGN, "SKILL.md")
        path.write_text(path.read_text().replace('skill_view(name="assistant-pipeline")', ""))
        self.assertTrue(any("missing dependency" in e and CAMPAIGN in e for e in self.validate()))

    def test_missing_shared_file(self) -> None:
        self.build_minimal_tree()
        (self.root / kernel_at("references/execute/resident-sessions.md")).unlink()
        errors = self.validate()
        self.assertTrue(any("missing kernel reference: references/execute/resident-sessions.md" in e for e in errors))

    def test_retired_mode_indexes_are_rejected(self) -> None:
        self.build_minimal_tree()
        self.write(kernel_at("references/plan/index.md"), "# Retired\n")
        errors = self.validate()
        self.assertTrue(any("unexpected shared reference: references/plan" in e for e in errors), errors)
        (self.root / kernel_at("references/plan/index.md")).unlink()
        (self.root / kernel_at("references/plan")).rmdir()
        self.assertEqual([], self.validate())
        workflow_skill = self.root / workflow_at(CONTENT, "SKILL.md")
        original = workflow_skill.read_text()
        workflow_skill.write_text(original + "Load `references/execute/index.md`.\n")
        errors = self.validate()
        self.assertTrue(
            any(f"retired mode index named: {workflow_at(CONTENT, 'SKILL.md')}" in e for e in errors), errors
        )
        workflow_skill.write_text(original)
        kernel_skill = self.root / kernel_at("SKILL.md")
        original = kernel_skill.read_text()
        kernel_skill.write_text(
            original + 'skill_view(name="assistant-pipeline", file_path="references/quality-assurance/index.md")\n'
        )
        errors = self.validate()
        self.assertTrue(any(f"retired mode index named: {kernel_at('SKILL.md')}" in e for e in errors), errors)

    def test_kernel_owns_the_mode_sections_and_routes_its_references(self) -> None:
        self.build_minimal_tree()
        kernel = self.root / kernel_at("SKILL.md")
        original = kernel.read_text()
        for tag in VALIDATOR.KERNEL_MODE_SECTIONS:
            block = re.search(rf"<{tag}>.*?</{tag}>\n", original, re.S)
            self.assertIsNotNone(block, tag)
            for case, text in (
                ("removed", original.replace(block.group(0), "")),
                ("empty", original.replace(block.group(0), f"<{tag}>\n\n</{tag}>\n")),
                ("inline", original.replace(block.group(0), f"Prose naming <{tag}> and </{tag}>.\n")),
            ):
                with self.subTest(tag=tag, case=case):
                    kernel.write_text(text)
                    self.assertIn(f"assistant kernel must own the <{tag}> section", self.validate())
            kernel.write_text(original)
        for rel in sorted(VALIDATOR.REQUIRED_KERNEL_REFERENCES):
            with self.subTest(reference=rel):
                self.assertIn(f"references/{rel}", original)
                kernel.write_text(original.replace(f"references/{rel}", ""))
                self.assertIn(f"assistant kernel does not route reference: references/{rel}", self.validate())
                kernel.write_text(original)
                reference = self.root / kernel_at("references") / rel
                body = reference.read_text()
                reference.unlink()
                self.assertIn(f"missing kernel reference: references/{rel}", self.validate())
                reference.write_text(body)
        self.assertEqual([], self.validate())

    def test_no_creative_legacy_shelf(self) -> None:
        self.build_minimal_tree()
        self.write(workflow_at("commission-card", "references/legacy/index.md"), "# Retired shelf\n")
        self.assertTrue(any("no nesting below workflow references" in e for e in self.validate()))

    def test_markdown_links_are_confined_in_every_domain(self) -> None:
        self.build_minimal_tree()
        domains: dict[str, str] = {}
        for name in sorted(VALIDATOR.ASSISTANT_WORKFLOW_DIRS):
            domains.setdefault(VALIDATOR.assistant_workflow_rel(name).parts[0], name)
        for domain, name in domains.items():
            rel = workflow_at(name, "SKILL.md")
            outside = "../" * len(VALIDATOR.assistant_workflow_rel(name).parts) + "outside.md"
            original = (self.root / rel).read_text()
            for link, diagnostic in (("references/missing.md", "link is broken"),
                                     (outside, "link escapes the pipeline")):
                with self.subTest(domain=domain, link=link):
                    self.write(rel, original + f"\n[bad]({link})\n")
                    self.assertTrue(any(diagnostic in e and rel in e for e in self.validate()))
            self.write(rel, original + '\n`skill_view(name="writer-commissioning", file_path="references/acceptance/index.md")`\n'
                       + '```sh\ncommand --output OUTPUT/report.md\n```\n')
        self.assertEqual([], self.validate())

    def test_a_creative_workflow_s_links_are_confined_like_every_domain_s(self) -> None:
        self.build_minimal_tree()
        rel = workflow_at("commission-card", "SKILL.md")
        original = (self.root / rel).read_text()
        for link, diagnostic in (("references/missing.md", "link is broken"),
                                 ("../../../outside.md", "link escapes the pipeline")):
            with self.subTest(link=link):
                self.write(rel, original + f"\n[bad]({link})\n")
                self.assertTrue(any(diagnostic in e and rel in e for e in self.validate()))
        self.write(rel, original)
        self.assertEqual([], self.validate())

    def test_a_link_into_the_creative_or_marketing_commissioning_technic_is_not_an_escape_and_no_other_technic_is_open(
        self,
    ) -> None:
        self.build_minimal_tree()
        creative = VALIDATOR.ASSISTANT_CREATIVE_COMMISSIONING_DIR
        marketing = VALIDATOR.ASSISTANT_MARKETING_COMMISSIONING_DIR
        self.write(f"{creative}/SKILL.md", "# Technic\n")
        self.write(f"{creative}/references/media-ops.md", "# Ops\n")
        self.write(f"{marketing}/SKILL.md", "# Technic\n")
        self.write(f"{marketing}/references/funnel.md", "# Funnel\n")
        self.write("technic/other/SKILL.md", "# Another technic\n")
        for rel, links in (
            (workflow_at("commission-card", "SKILL.md"),
             ("../../../technic/creative-commissioning/SKILL.md",
              "../../../technic/creative-commissioning/references/media-ops.md")),
            (workflow_at(CAMPAIGN, "SKILL.md"),
             ("../../../technic/marketing-commissioning/SKILL.md",
              "../../../technic/marketing-commissioning/references/funnel.md")),
        ):
            original = (self.root / rel).read_text()
            for link in links:
                with self.subTest(rel=rel, link=link):
                    self.write(rel, original + f"\n[technic]({link})\n")
                    self.assertEqual([], self.validate())
                    gone = link.removesuffix(".md") + "-gone.md"
                    self.write(rel, original + f"\n[technic]({gone})\n")
                    self.assertEqual([f"assistant reference link is broken: {gone} in {rel}"], self.validate())
            self.write(rel, original)
        # Another technic, and a directory that only shares a technic's prefix, stay outside the pipeline.
        for rel in (workflow_at("commission-card", "SKILL.md"), workflow_at(CAMPAIGN, "SKILL.md")):
            original = (self.root / rel).read_text()
            for link in ("../../../technic/other/SKILL.md",
                         "../../../technic/creative-commissioning-other/SKILL.md",
                         "../../../technic/marketing-commissioning-other/SKILL.md"):
                with self.subTest(rel=rel, link=link):
                    self.write(rel, original + f"\n[technic]({link})\n")
                    self.assertIn(f"assistant reference link escapes the pipeline: {link} in {rel}", self.validate())
            self.write(rel, original)

    def test_a_link_between_owned_directories_is_not_an_escape(self) -> None:
        self.build_minimal_tree()
        target = self.root / kernel_at("references/workspace-layout.md")
        link = os.path.relpath(target, self.root / workflow_at(CAMPAIGN, "references"))
        self.write(workflow_at(CAMPAIGN, "references/linked.md"), f"[layout]({link})\n")
        self.write(workflow_at(CAMPAIGN, "SKILL.md"),
                   workflow_text(CAMPAIGN, VALIDATOR, ["references/linked.md"]))
        self.assertEqual([], self.validate())


class AssistantAlignmentIsolationTest(unittest.TestCase):
    def test_mapping_alignments_use_call_time_pipeline(self) -> None:
        with tempfile.TemporaryDirectory() as tmp, workflows(RESEARCH_TABLE):
            root = Path(tmp)
            # The technic's own body (written beside its contracts) is not a workflow: it claims no contract.
            write_research_acceptance(root, "synthetic-contract")
            skill = root / workflow_at("verify-fact-check", "SKILL.md")
            skill.parent.mkdir(parents=True)
            skill.write_text("QA `synthetic-contract`\n")
            with mock.patch.object(VALIDATOR, "ASSISTANT_SKILLS", root):
                errors = []
                VALIDATOR.validate_research_alignment(errors)
                self.assertEqual([], errors)
                skill.write_text("QA `missing-contract`\n")
                VALIDATOR.validate_research_alignment(errors)
                self.assertTrue(any("names missing QA contract" in e for e in errors), errors)
                self.assertTrue(any("claimed by no research workflow" in e for e in errors), errors)

    def test_research_mapping_requires_the_technics_contracts_to_exist(self) -> None:
        with tempfile.TemporaryDirectory() as tmp, workflows(RESEARCH_TABLE):
            root = Path(tmp)
            skill = root / workflow_at("verify-fact-check", "SKILL.md")
            skill.parent.mkdir(parents=True)
            skill.write_text("QA `synthetic-contract`\n")
            with mock.patch.object(VALIDATOR, "ASSISTANT_SKILLS", root):
                errors = []
                VALIDATOR.validate_research_alignment(errors)
                self.assertEqual(
                    [f"research QA contracts missing: {VALIDATOR.ASSISTANT_RESEARCH_COMMISSIONING_DIR}"
                     "/references/acceptance"],
                    errors,
                )
                # Contracts held beside the old entries are not the technic's.
                legacy = root / "research/execute/references"
                legacy.mkdir(parents=True)
                (legacy / "synthetic-contract.md").write_text("# Contract\n")
                errors = []
                VALIDATOR.validate_research_alignment(errors)
                self.assertEqual(1, len(errors), errors)

    def test_research_alignment_requires_the_commissioning_technic_body(self) -> None:
        """The contracts alone do not stand in for the technic: its SKILL.md must exist."""
        with tempfile.TemporaryDirectory() as tmp, workflows(RESEARCH_TABLE):
            root = Path(tmp)
            write_research_acceptance(root, "fact-check", technic=False)
            skill = root / workflow_at("verify-fact-check", "SKILL.md")
            skill.parent.mkdir(parents=True)
            skill.write_text("QA `fact-check`\n")
            with mock.patch.object(VALIDATOR, "ASSISTANT_SKILLS", root):
                errors = []
                VALIDATOR.validate_research_alignment(errors)
                self.assertEqual(
                    [f"research commissioning technic missing: {VALIDATOR.ASSISTANT_RESEARCH_COMMISSIONING_DIR}"
                     "/SKILL.md"],
                    errors,
                )
                write_research_acceptance(root, "fact-check")
                errors = []
                VALIDATOR.validate_research_alignment(errors)
                self.assertEqual([], errors)

    def test_research_workflows_declare_one_contract_each_and_every_contract_is_claimed(self) -> None:
        table = {**RESEARCH_TABLE, "verify-claim-check": "research/verify/claim-check",
                 "lookup-answer": "research/lookup/answer", **X_POST}
        unclaimed = "research QA contract claimed by no research workflow: lookup"
        with tempfile.TemporaryDirectory() as tmp, workflows(table):
            skills = Path(tmp)
            write_research_acceptance(skills, "fact-check", "lookup")
            fact_check = skills / workflow_at("verify-fact-check", "SKILL.md")
            claim_check = skills / workflow_at("verify-claim-check", "SKILL.md")
            answer = skills / workflow_at("lookup-answer", "SKILL.md")
            for skill in (fact_check, claim_check, answer):
                skill.parent.mkdir(parents=True)
            # A workflow outside research/ is the writing check's: it needs no mapping here.
            other = skills / workflow_at("x-post", "SKILL.md")
            other.parent.mkdir(parents=True)
            other.write_text("# No mapping needed\n")
            answer.write_text("Researcher unit `lookup` · QA `lookup`\n")
            with mock.patch.object(VALIDATOR, "ASSISTANT_SKILLS", skills):
                for case, text, expected in (
                    ("variants share a contract", "Unit `fact-check` · QA `fact-check` · QA `fact-check`\n", []),
                    ("frontmatter and comments are not read",
                     '---\nname: v\ndescription: "QA `fact-check`."\n---\n<!-- QA `fact-check` -->\nQA `fact-check`\n',
                     []),
                    ("no mapping line", "# No mapping\n", [
                        "research workflow missing QA mapping line: verify-claim-check"]),
                    ("frontmatter only", '---\nname: v\ndescription: "QA `fact-check`."\n---\nBody.\n', [
                        "research workflow missing QA mapping line: verify-claim-check"]),
                    ("html comment only", "---\nname: v\n---\n<!--\nQA `fact-check`\n-->\nBody.\n", [
                        "research workflow missing QA mapping line: verify-claim-check"]),
                    ("a missing contract", "QA `fact-check` and QA `missing-contract`\n", [
                        "research workflow verify-claim-check names more than one QA contract: "
                        "fact-check, missing-contract",
                        "research workflow verify-claim-check names missing QA contract: missing-contract"]),
                ):
                    with self.subTest(case=case):
                        fact_check.write_text("QA `fact-check`\n")
                        claim_check.write_text(text)
                        errors = []
                        VALIDATOR.validate_research_alignment(errors)
                        self.assertEqual(expected, errors)
                # Dropping every claimer of `lookup` leaves its contract unclaimed.
                claim_check.write_text("QA `fact-check`\n")
                answer.write_text("QA `fact-check`\n")
                errors = []
                VALIDATOR.validate_research_alignment(errors)
                self.assertEqual([unclaimed], errors)
                # A registered workflow whose SKILL.md is missing is the tree validator's to report.
                answer.unlink()
                errors = []
                VALIDATOR.validate_research_alignment(errors)
                self.assertEqual([unclaimed], errors)

    def test_writing_mapping_resolves_to_the_technics_acceptance(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            skills = Path(tmp) / "skills"
            write_acceptance(skills, "synthetic-contract")
            write_commissioning(skills, "QA `synthetic-contract`\n")
            with mock.patch.object(VALIDATOR, "ASSISTANT_SKILLS", skills), workflows({}):
                errors = []
                VALIDATOR.validate_writing_alignment(errors)
                self.assertEqual([], errors)
                write_commissioning(skills, "QA `missing-contract`\n")
                VALIDATOR.validate_writing_alignment(errors)
                self.assertTrue(any("names missing QA contract" in e for e in errors), errors)
                self.assertTrue(any("claimed by no writing workflow" in e for e in errors), errors)

    def test_writing_mapping_requires_the_technics_acceptance_to_exist(self) -> None:
        missing = "writing acceptance contract missing: " \
                  f"{VALIDATOR.ASSISTANT_WRITER_COMMISSIONING_DIR}/references/acceptance/index.md"
        with tempfile.TemporaryDirectory() as tmp:
            skills = Path(tmp) / "skills"
            write_commissioning(skills, "QA `synthetic-contract`\n")
            with mock.patch.object(VALIDATOR, "ASSISTANT_SKILLS", skills), workflows({}):
                for case in ("no directory", "no index"):
                    with self.subTest(case=case):
                        errors = []
                        VALIDATOR.validate_writing_alignment(errors)
                        self.assertEqual([missing], errors)
                    write_acceptance(skills, "synthetic-contract", index=False)
                write_acceptance(skills)
                errors = []
                VALIDATOR.validate_writing_alignment(errors)
                self.assertEqual([], errors)

    def test_writer_owned_acceptance_is_not_the_contract(self) -> None:
        """A contract left under Writer's pipeline is not read: the technic holds it."""
        missing = "writing acceptance contract missing: " \
                  f"{VALIDATOR.ASSISTANT_WRITER_COMMISSIONING_DIR}/references/acceptance/index.md"
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            skills = root / "skills"
            hermes = root / "hermes"
            legacy = hermes / "profiles/writer/skills/pipeline/references/acceptance"
            legacy.mkdir(parents=True)
            (legacy / "index.md").write_text("# Index\n")
            (legacy / "prose.md").write_text("# Contract\n")
            write_commissioning(skills, "QA `prose`\n")
            with mock.patch.object(VALIDATOR, "ASSISTANT_SKILLS", skills), mock.patch.object(
                VALIDATOR, "HERMES_ROOT", hermes
            ), workflows({}):
                errors = []
                VALIDATOR.validate_writing_alignment(errors)
                self.assertEqual([missing], errors)

    def test_writing_workflows_map_to_the_technics_acceptance(self) -> None:
        table = {**X_POST, "ad-post": "marketing/ad/post"}
        with tempfile.TemporaryDirectory() as tmp, workflows(table):
            skills = Path(tmp) / "skills"
            write_acceptance(skills, "prose")
            skill = skills / workflow_at("x-post", "SKILL.md")
            skill.parent.mkdir(parents=True)
            # A workflow outside writing/ needs no mapping.
            other = skills / workflow_at("ad-post", "SKILL.md")
            other.parent.mkdir(parents=True)
            other.write_text("# No mapping needed\n")
            write_commissioning(skills)
            with mock.patch.object(VALIDATOR, "ASSISTANT_SKILLS", skills):
                unclaimed = "writing QA contract claimed by no writing workflow or commissioning technic: prose"
                unmapped = [
                    "writing workflow missing QA mapping line: x-post",
                    unclaimed,
                ]
                for text, expected in (
                    ("QA `prose`\n", []),
                    ("---\nname: x-post\n---\n<!-- note -->\nBody.\nQA `prose`\n", []),
                    ("# No mapping\n", unmapped),
                    ('---\nname: x-post\ndescription: "Gated by QA `prose`."\n---\nBody.\n', unmapped),
                    ("---\nname: x-post\n---\n<!--\nQA `prose`\n-->\nBody.\n", unmapped),
                    ("QA `missing-contract`\n", [
                        "writing workflow x-post names missing QA contract: missing-contract",
                        unclaimed,
                    ]),
                ):
                    with self.subTest(text=text):
                        skill.write_text(text)
                        errors = []
                        VALIDATOR.validate_writing_alignment(errors)
                        self.assertEqual(expected, errors)

    def test_writing_contracts_are_claimed_by_the_workflows_and_the_technic_alone(self) -> None:
        """No entry claims a writing contract: the workflows and the commissioning technic do."""
        unclaimed = "writing QA contract claimed by no writing workflow or commissioning technic: script"
        with tempfile.TemporaryDirectory() as tmp, workflows():
            skills = Path(tmp) / "skills"
            write_acceptance(skills, "prose", "script")
            workflow = skills / workflow_at("x-post", "SKILL.md")
            workflow.parent.mkdir(parents=True)
            workflow.write_text("Body.\nQA `prose`\n")
            with mock.patch.object(VALIDATOR, "ASSISTANT_SKILLS", skills):
                for case, text, expected in (
                    ("claimed by the technic body", "Body.\nQA `prose` and QA `script`\n", []),
                    ("claimed after frontmatter and comments",
                     "---\nname: t\n---\n<!-- QA `script` -->\nBody.\nQA `script`\n", []),
                    ("nobody claims script", "# No mapping\n", [unclaimed]),
                    ("frontmatter only", '---\nname: t\ndescription: "QA `script`."\n---\nBody.\n', [unclaimed]),
                    ("html comment only", "---\nname: t\n---\n<!--\nQA `script`\n-->\nBody.\n", [unclaimed]),
                    ("technic names a missing contract", "QA `script`\nQA `missing-contract`\n",
                     ["writing commissioning technic names missing QA contract: missing-contract"]),
                ):
                    with self.subTest(case=case):
                        write_commissioning(skills, text)
                        errors = []
                        VALIDATOR.validate_writing_alignment(errors)
                        self.assertEqual(expected, errors)

    def test_writing_alignment_requires_the_commissioning_technic(self) -> None:
        with tempfile.TemporaryDirectory() as tmp, workflows({}):
            skills = Path(tmp) / "skills"
            write_acceptance(skills)
            with mock.patch.object(VALIDATOR, "ASSISTANT_SKILLS", skills):
                errors = []
                VALIDATOR.validate_writing_alignment(errors)
                self.assertEqual(
                    [f"writing commissioning technic missing: {VALIDATOR.ASSISTANT_WRITER_COMMISSIONING_DIR}/SKILL.md"],
                    errors,
                )
                write_commissioning(skills)
                errors = []
                VALIDATOR.validate_writing_alignment(errors)
                self.assertEqual([], errors)

    def test_workflow_helper_explicit_and_call_time_roots(self) -> None:
        with mock.patch.object(VALIDATOR, "ASSISTANT_SKILLS", Path("candidate")):
            self.assertEqual(Path("candidate") / workflow_at(CONTENT), VALIDATOR.assistant_workflow_path(CONTENT))
            self.assertEqual(Path("explicit") / workflow_at(CAMPAIGN),
                             VALIDATOR.assistant_workflow_path(CAMPAIGN, skills=Path("explicit")))
            self.assertEqual(Path("candidate") / kernel_at(), VALIDATOR.assistant_kernel())
            self.assertEqual(Path("explicit") / kernel_at(), VALIDATOR.assistant_kernel(Path("explicit")))
            with self.assertRaises(KeyError):
                VALIDATOR.assistant_workflow_path("plan-unknown")

    def test_owned_dirs_hold_the_kernel_and_every_workflow(self) -> None:
        skills = Path("candidate")
        owned = VALIDATOR.assistant_owned_dirs(skills)
        self.assertEqual(sorted(set(owned)), owned)
        self.assertIn(VALIDATOR.assistant_kernel(skills), owned)
        for name in VALIDATOR.ASSISTANT_WORKFLOW_DIRS:
            with self.subTest(name=name):
                holders = [d for d in owned if VALIDATOR.assistant_workflow_path(name, skills).is_relative_to(d)]
                self.assertEqual(1, len(holders), holders)
        with mock.patch.object(VALIDATOR, "ASSISTANT_SKILLS", skills):
            self.assertEqual(owned, VALIDATOR.assistant_owned_dirs())


class EngineeringAlignmentTest(unittest.TestCase):
    """The inspection rows of engineering-commissioning against the workflows and kind technics that claim them."""

    ROWS = ("alpha", "beta", "gamma", "delta")
    TABLE = {"change-repository": "engineering/change/repository", "build-product": "engineering/build/product",
             "explain-code": "engineering/explain/code", "x-post": "writing/x/post"}
    KINDS = ("kind-a", "kind-b")

    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.skills = Path(self._tmp.name)
        for patch in (
            mock.patch.object(VALIDATOR, "ASSISTANT_SKILLS", self.skills),
            mock.patch.object(VALIDATOR, "ASSISTANT_WORKFLOW_DIRS", self.TABLE),
            mock.patch.object(VALIDATOR, "ASSISTANT_ENGINEERING_KIND_TECHNICS", self.KINDS),
        ):
            patch.start()
            self.addCleanup(patch.stop)
        self.commissioning = self.skills / VALIDATOR.ASSISTANT_ENGINEERING_COMMISSIONING_DIR
        self.write(f"{VALIDATOR.ASSISTANT_ENGINEERING_COMMISSIONING_DIR}/SKILL.md", "# Technic, claims no row\n")
        self.write_inspection(self.ROWS)
        self.write(workflow_at("change-repository", "SKILL.md"), "Case · QA `alpha`\n")
        self.write(workflow_at("build-product", "SKILL.md"), "Case · QA `delta`\n")
        self.write(workflow_at("explain-code", "SKILL.md"), "# Read-only, no mapping\n")
        self.write(workflow_at("x-post", "SKILL.md"), "# Writing, not read here\n")
        self.write("technic/kind-a/SKILL.md", "QA `beta`: its row.\n")
        self.write("technic/kind-b/SKILL.md", "QA `gamma`: its row.\n")

    def write(self, rel: str, text: str) -> None:
        path = self.skills / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)

    def write_inspection(self, rows: tuple[str, ...]) -> None:
        table = "".join(f"| {row} | Evidence |\n" for row in rows)
        self.write(f"{VALIDATOR.ASSISTANT_ENGINEERING_COMMISSIONING_DIR}/references/inspection.md",
                   f"# Evidence\n\n| Archetype | Inspect |\n| --- | --- |\n{table}\nAfter the table.\n")

    def check(self) -> list[str]:
        errors: list[str] = []
        VALIDATOR.validate_engineering_alignment(errors)
        return errors

    def test_every_row_claimed_once_passes_and_an_answer_workflow_claims_none(self) -> None:
        self.assertEqual([], self.check())

    def test_an_indented_table_still_parses(self) -> None:
        table = "".join(f"    | {row} | Evidence |\n" for row in self.ROWS)
        self.write(f"{VALIDATOR.ASSISTANT_ENGINEERING_COMMISSIONING_DIR}/references/inspection.md",
                   f"# Evidence\n\n  | Archetype | Inspect |\n  | --- | --- |\n{table}")
        self.assertEqual([], self.check())

    def test_a_repeated_row_is_refused(self) -> None:
        self.write_inspection(("alpha", *self.ROWS))
        self.assertEqual(["engineering QA inspection row repeated: alpha"], self.check())

    def test_a_building_workflow_must_declare_a_row(self) -> None:
        self.write(workflow_at("change-repository", "SKILL.md"), "# No mapping\n")
        self.assertEqual(
            ["engineering building workflow missing QA mapping line: change-repository",
             "engineering QA inspection row claimed by no workflow or kind technic: alpha"],
            self.check(),
        )

    def test_an_answer_workflow_declares_no_row(self) -> None:
        self.write(workflow_at("explain-code", "SKILL.md"), "QA `alpha`\n")
        self.assertEqual(
            ["engineering answer workflow names a QA inspection row: explain-code",
             "engineering QA inspection row claimed more than once: alpha (change-repository, explain-code)"],
            self.check(),
        )

    def test_a_declaration_may_wrap_after_qa_and_a_repeat_of_one_key_is_one_claim(self) -> None:
        self.write("technic/kind-a/SKILL.md", "QA\n`beta`: its row, and QA `beta` again.\n")
        self.assertEqual([], self.check())

    def test_frontmatter_and_comments_are_not_declarations(self) -> None:
        self.write("technic/kind-a/SKILL.md",
                   '---\nname: kind-a\ndescription: "QA `gamma`."\n---\n<!-- QA `alpha` -->\nQA `beta`\n')
        self.assertEqual([], self.check())
        self.write("technic/kind-a/SKILL.md", '---\nname: kind-a\ndescription: "QA `beta`."\n---\nBody.\n')
        self.assertEqual(
            ["engineering kind technic missing QA mapping line: kind-a",
             "engineering QA inspection row claimed by no workflow or kind technic: beta"],
            self.check(),
        )

    def test_a_workflow_outside_engineering_is_not_read(self) -> None:
        self.write(workflow_at("x-post", "SKILL.md"), "QA `alpha`\n")
        self.assertEqual([], self.check())

    def test_the_commissioning_technic_body_must_exist(self) -> None:
        (self.commissioning / "SKILL.md").unlink()
        self.assertEqual(
            [f"engineering commissioning technic missing: {VALIDATOR.ASSISTANT_ENGINEERING_COMMISSIONING_DIR}"
             "/SKILL.md"],
            self.check(),
        )

    def test_the_inspection_reference_must_exist(self) -> None:
        (self.commissioning / "references/inspection.md").unlink()
        self.assertEqual(
            [f"engineering inspection reference missing: {VALIDATOR.ASSISTANT_ENGINEERING_COMMISSIONING_DIR}"
             "/references/inspection.md"],
            self.check(),
        )

    def test_a_kind_technic_must_exist(self) -> None:
        (self.skills / "technic/kind-b/SKILL.md").unlink()
        self.assertEqual(
            ["engineering kind technic missing: technic/kind-b/SKILL.md",
             "engineering QA inspection row claimed by no workflow or kind technic: gamma"],
            self.check(),
        )

    def test_a_kind_technic_must_declare_a_row(self) -> None:
        self.write("technic/kind-a/SKILL.md", "# No mapping\n")
        self.assertEqual(
            ["engineering kind technic missing QA mapping line: kind-a",
             "engineering QA inspection row claimed by no workflow or kind technic: beta"],
            self.check(),
        )

    def test_a_kind_technic_declares_exactly_one_row(self) -> None:
        self.write("technic/kind-a/SKILL.md", "QA `beta` and QA `gamma`\n")
        self.assertEqual(
            ["engineering kind technic kind-a names more than one QA inspection row: beta, gamma",
             "engineering QA inspection row claimed more than once: gamma (kind-a, kind-b)"],
            self.check(),
        )

    def test_a_workflow_declares_at_most_one_row(self) -> None:
        self.write(workflow_at("change-repository", "SKILL.md"), "QA `alpha` and QA `beta`\n")
        self.assertEqual(
            ["engineering workflow change-repository names more than one QA inspection row: alpha, beta",
             "engineering QA inspection row claimed more than once: beta (change-repository, kind-a)"],
            self.check(),
        )

    def test_a_declaration_must_name_a_row(self) -> None:
        self.write(workflow_at("change-repository", "SKILL.md"), "QA `zeta`\n")
        self.write("technic/kind-b/SKILL.md", "QA `epsilon`\n")
        self.assertEqual(
            ["engineering workflow change-repository names missing QA inspection row: zeta",
             "engineering kind technic kind-b names missing QA inspection row: epsilon",
             "engineering QA inspection row claimed by no workflow or kind technic: alpha",
             "engineering QA inspection row claimed by no workflow or kind technic: gamma"],
            self.check(),
        )

    def test_every_row_must_be_claimed(self) -> None:
        self.write_inspection((*self.ROWS, "epsilon"))
        self.assertEqual(["engineering QA inspection row claimed by no workflow or kind technic: epsilon"],
                         self.check())

    def test_a_row_claimed_twice_is_refused(self) -> None:
        self.write(workflow_at("build-product", "SKILL.md"), "QA `alpha`\n")
        self.assertEqual(
            ["engineering QA inspection row claimed more than once: alpha (build-product, change-repository)",
             "engineering QA inspection row claimed by no workflow or kind technic: delta"],
            self.check(),
        )

    def test_a_registered_workflow_without_a_skill_is_the_tree_validators_to_report(self) -> None:
        (self.skills / workflow_at("explain-code", "SKILL.md")).unlink()
        self.assertEqual([], self.check())
        (self.skills / workflow_at("change-repository", "SKILL.md")).unlink()
        self.assertEqual(["engineering QA inspection row claimed by no workflow or kind technic: alpha"],
                         self.check())


class MarketingMirrorTest(unittest.TestCase):
    """The Assistant's marketing workflows against Marketer's, from registries a case feeds in.

    Both registries are parameters (a derived pair could not drift), and ``ASSISTANT_SKILLS`` is a temporary
    tree holding the SKILL.md of each Assistant workflow the case registers.
    """

    MARKETER = {"plan-offer": "plan/offer", "plan-channels": "plan/channels", "review-content": "review/content"}
    OPENER = (
        "# Plan: offer\n\nOffer advice. Marketer serves it through its `{name}` workflow. "
        "Every job also loads a technic.\n\nMore.\n"
    )

    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.skills = Path(self._tmp.name)
        patcher = mock.patch.object(VALIDATOR, "ASSISTANT_SKILLS", self.skills)
        patcher.start()
        self.addCleanup(patcher.stop)
        self.assistant = {name: f"marketing/{rel}" for name, rel in self.MARKETER.items()}
        for name, rel in self.assistant.items():
            self.write(rel, self.OPENER.format(name=name))

    def write(self, rel: str, text: str) -> None:
        path = self.skills / rel / "SKILL.md"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    def check(self, assistant: dict[str, str] | None = None, marketer: dict[str, str] | None = None) -> list[str]:
        errors: list[str] = []
        VALIDATOR.validate_marketing_mirror(
            self.assistant if assistant is None else assistant, self.MARKETER if marketer is None else marketer, errors
        )
        return errors

    def test_a_mirrored_pair_reports_nothing(self) -> None:
        self.assertEqual([], self.check())

    def test_a_marketer_workflow_without_a_mirror_is_missing(self) -> None:
        assistant = {name: rel for name, rel in self.assistant.items() if name != "plan-channels"}
        self.assertEqual(
            ["marketing workflow has no assistant mirror: plan-channels (expected marketing/plan/channels)"],
            self.check(assistant),
        )

    def test_an_assistant_marketing_workflow_without_a_marketer_counterpart_is_an_orphan(self) -> None:
        self.write("marketing/plan/extra", self.OPENER.format(name="plan-extra"))
        self.assertEqual(
            ["assistant marketing workflow has no marketer counterpart: plan-extra (marketing/plan/extra)"],
            self.check({**self.assistant, "plan-extra": "marketing/plan/extra"}),
        )

    def test_a_workflow_at_another_path_than_its_mirror_is_a_wrong_path(self) -> None:
        for rel in ("marketing/plan/offers", "marketing/review/offer", "research/plan/offer", "plan/offer"):
            with self.subTest(rel=rel):
                self.write(rel, self.OPENER.format(name="plan-offer"))
                errors = self.check({**self.assistant, "plan-offer": rel})
                self.assertEqual(
                    [f"assistant marketing workflow is not at its mirror path: plan-offer ({rel}, "
                     "expected marketing/plan/offer)"],
                    errors,
                )

    def test_a_workflow_outside_marketing_with_no_marketer_counterpart_is_not_an_orphan(self) -> None:
        self.assertEqual([], self.check({**self.assistant, "x-post": "writing/x/post"}))

    ATTRIBUTION = (
        'assistant marketing workflow must open by attributing it to Marketer '
        '("Marketer serves it through its `{name}` workflow"): {name}'
    )

    def test_a_mirror_that_does_not_attribute_itself_to_its_counterpart_in_its_opening_is_reported(self) -> None:
        later = "\nThe `marketing-commissioning` technic holds what each job shares; its `plan-offer` workflow adds more.\n"
        for case, text in (
            ("no mention", "# Plan: offer\n\nOffer advice. Marketer serves it elsewhere.\n"),
            ("another workflow named", self.OPENER.format(name="plan-channels")),
            ("the name without its workflow", "# Plan: offer\n\nOffer advice: see `plan-offer`.\n"),
            ("its workflow without Marketer", "# Plan: offer\n\nOffer advice through its `plan-offer` workflow.\n"),
            ("another workflow named, its own later",
             self.OPENER.format(name="plan-channels") + later),
            ("attribution only in a later paragraph",
             "# Plan: offer\n\nOffer advice.\n\nMarketer serves it through its `plan-offer` workflow.\n"),
            ("attribution only before the heading",
             "Marketer serves it through its `plan-offer` workflow.\n\n# Plan: offer\n\nOffer advice.\n"),
            ("no heading", "Offer advice. Marketer serves it through its `plan-offer` workflow.\n"),
            ("heading only inside a fence",
             "```text\n# Plan: offer\n```\n\nOffer advice. Marketer serves it through its `plan-offer` workflow.\n"),
            ("frontmatter only",
             '---\nname: plan-offer\ndescription: "Marketer serves it through its `plan-offer` workflow"\n---\n'
             "# Plan: offer\n\nOffer advice.\n"),
            ("html comment only",
             "# Plan: offer\n\n<!-- Marketer serves it through its `plan-offer` workflow -->\n\nOffer advice.\n"),
        ):
            with self.subTest(case=case):
                self.write("marketing/plan/offer", text)
                self.assertEqual([self.ATTRIBUTION.format(name="plan-offer")], self.check())

    def test_an_attribution_wrapped_across_lines_in_the_opening_paragraph_passes(self) -> None:
        for case, text in (
            ("wrapped after its", "# Plan: offer\n\nOffer advice. Marketer serves it through its\n`plan-offer` workflow.\n"),
            ("wrapped after Marketer", "# Plan: offer\n\nOffer advice. Marketer\nserves it through its `plan-offer` workflow.\n"),
            ("after the read block",
             "<ReadBeforeWork>\n\n```text\n# not a heading\n```\n\n</ReadBeforeWork>\n\n# Plan: offer\n\n"
             "Offer advice: what to provide. Marketer serves it\nthrough its `plan-offer` workflow. Each job also\n"
             "loads a technic.\n\nMore.\n"),
        ):
            with self.subTest(case=case):
                self.write("marketing/plan/offer", text)
                self.assertEqual([], self.check())

    def test_a_registered_workflow_without_a_skill_is_the_tree_validators_to_report(self) -> None:
        (self.skills / "marketing/plan/offer/SKILL.md").unlink()
        self.assertEqual([], self.check())

    def test_every_message_is_reported_once_in_its_order(self) -> None:
        self.write("marketing/plan/channels", "# Plan: channels\n\nChannel advice.\n")
        self.write("marketing/plan/extra", self.OPENER.format(name="plan-extra"))
        self.write("marketing/plan/offers", self.OPENER.format(name="plan-offer"))
        assistant = {
            **{name: rel for name, rel in self.assistant.items() if name != "review-content"},
            "plan-offer": "marketing/plan/offers",
            "plan-extra": "marketing/plan/extra",
        }
        self.assertEqual(
            ["assistant marketing workflow is not at its mirror path: plan-offer "
             "(marketing/plan/offers, expected marketing/plan/offer)",
             "marketing workflow has no assistant mirror: review-content (expected marketing/review/content)",
             "assistant marketing workflow has no marketer counterpart: plan-extra (marketing/plan/extra)",
             self.ATTRIBUTION.format(name="plan-channels")],
            self.check(assistant),
        )

    def test_the_check_runs_for_the_assistant_alone_and_for_all_profiles(self) -> None:
        """``main`` feeds the check the real registries: a Marketer workflow with no mirror fails either run."""
        drifted = {**VALIDATOR.MARKETER_WORKFLOW_DIRS, "plan-extra": "plan/extra"}
        message = "FAIL: marketing workflow has no assistant mirror: plan-extra (expected marketing/plan/extra)"
        stages = {
            "validate_plugin_source": None, "validate_plugin_skills": 0, "validate_shared": (0, 0),
            "validate_assistant": (0, 0, 0), "validate_worker": (0, 0), "validate_hands": ({}, 0),
            "validate_hands_subjects": None, "validate_hands_routing": None, "validate_creative_alignment": None,
            "validate_engineering_alignment": None, "validate_writing_alignment": None,
            "validate_research_alignment": None, "tracked_learned_files": [], "untracked_managed_files": [],
        }
        for argv in (["validate-profile-skills.py", "assistant"], ["validate-profile-skills.py", "--all"]):
            with self.subTest(argv=argv[1]), mock.patch.object(VALIDATOR, "MARKETER_WORKFLOW_DIRS", drifted), \
                    mock.patch.multiple(VALIDATOR, **{name: mock.Mock(return_value=value)
                                                      for name, value in stages.items()}), \
                    mock.patch("sys.argv", argv), mock.patch("builtins.print") as printed:
                self.assertEqual(1, VALIDATOR.main())
                printed.assert_any_call(message)


class AssistantCrossProfileStructureTest(unittest.TestCase):
    def test_pipeline_matches_this_checkout_s_workers_and_hands(self) -> None:
        public = SCRIPT.parents[1]
        skills = public / "profiles/assistant/skills"
        for owned in VALIDATOR.assistant_owned_dirs(skills):
            self.assertTrue(owned.is_dir(), f"assistant pipeline missing: {owned}")
            self.assertFalse(owned.is_symlink(), f"assistant pipeline must be tracked here: {owned}")
        with mock.patch.object(VALIDATOR, "ASSISTANT_SKILLS", skills), mock.patch.object(
            VALIDATOR, "HERMES_ROOT", public
        ):
            errors = []
            refs = VALIDATOR.validate_assistant_pipeline(errors)
            for capability in ("creative", "engineering", "writing", "research"):
                getattr(VALIDATOR, f"validate_{capability}_alignment")(errors)
            VALIDATOR.validate_marketing_mirror(
                VALIDATOR.ASSISTANT_WORKFLOW_DIRS, VALIDATOR.MARKETER_WORKFLOW_DIRS, errors
            )
            for profile in VALIDATOR.WORKER_PROFILES:
                kernel = public / "profiles" / profile / "skills" / "pipeline/SKILL.md"
                self.assertTrue(kernel.is_file(), f"public worker kernel missing: {kernel}")
            hands_leaves = {}
            for profile in VALIDATOR.HANDS_PROFILES:
                hands_pipeline = public / "profiles" / profile / "skills" / "pipeline"
                self.assertTrue(hands_pipeline.is_dir(), f"public hands pipeline missing: {hands_pipeline}")
                hands_leaves[profile] = VALIDATOR.validate_hands_leaves(hands_pipeline, profile, errors)
            VALIDATOR.validate_hands_subjects(hands_leaves, errors)
            VALIDATOR.validate_hands_routing(hands_leaves, errors)
            self.assertGreater(refs, 0)
            self.assertEqual([], errors, "\n".join(errors))


class ContinuityCandidateEnvironmentTest(unittest.TestCase):
    def test_continuity_plan_selects_explicit_private_candidate(self) -> None:
        spec = importlib.util.spec_from_file_location(
            "verify_work_continuity_candidate", SCRIPT.with_name("verify-work-continuity.py")
        )
        assert spec and spec.loader
        continuity = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(continuity)
        private = Path("/candidate/private")
        runtime = Path("/candidate/runtime")
        for inherited in ({}, {"HERMES_PRIVATE_ROOT": "/wrong/private"}):
            with self.subTest(inherited=inherited), mock.patch.dict(os.environ, inherited, clear=True):
                plan = continuity.build_plan(runtime, private, Path("/fake/pm/test-python"))
                for stage in plan:
                    self.assertEqual(str(private), stage["env"]["HERMES_PRIVATE_ROOT"])
                    self.assertEqual(str(SCRIPT.parents[2]), stage["env"]["HERMES_PUBLIC_ROOT"])


class GitBoundarySymlinkTest(unittest.TestCase):
    """Managed skill dirs are real tracked directories; no link is sanctioned,
    including a stale one into the private overlay left by an older install."""

    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        root = Path(self._tmp.name)
        self.overlay = root / "private"
        (self.overlay / "skills" / "pipeline").mkdir(parents=True)
        self.overlay_link = root / "overlay-link"
        self.overlay_link.symlink_to(self.overlay / "skills" / "pipeline")
        self._original = VALIDATOR.PRIVATE_OVERLAY
        VALIDATOR.PRIVATE_OVERLAY = self.overlay
        # A path outside the repository keeps the learned check green.
        self.learned = root / "home" / "profiles" / "assistant" / "skills" / "learned"

    def tearDown(self) -> None:
        VALIDATOR.PRIVATE_OVERLAY = self._original
        self._tmp.cleanup()

    def test_rejects_symlink_into_private_overlay(self) -> None:
        errors: list[str] = []
        VALIDATOR.validate_git_boundary([self.overlay_link], self.learned, errors)
        self.assertTrue(any("must be a real directory" in e for e in errors), errors)

    def test_rejects_dangling_symlink(self) -> None:
        dangling = Path(self._tmp.name) / "dangling-link"
        dangling.symlink_to(self.overlay / "skills" / "missing")
        errors: list[str] = []
        VALIDATOR.validate_git_boundary([dangling], self.learned, errors)
        self.assertTrue(errors, "dangling symlink must be reported")

    def test_skill_root_rejects_overlay_link(self) -> None:
        skills = Path(self._tmp.name) / "skills"
        skills.mkdir()
        (skills / "pipeline").symlink_to(self.overlay / "skills" / "pipeline")
        errors: list[str] = []
        VALIDATOR.validate_allowed_skill_roots(skills, set(), errors)
        self.assertTrue(any("must not contain symlinks" in e for e in errors), errors)


class AssistantTechnicLinkTest(unittest.TestCase):
    def test_a_document_link_must_resolve(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            technic = Path(tmp).resolve() / "skills/technic"
            leaf = technic / "example"
            (leaf / "references").mkdir(parents=True)
            workflow_skill = technic.parent / VALIDATOR.assistant_workflow_rel(CAMPAIGN) / "SKILL.md"
            workflow_skill.parent.mkdir(parents=True)
            workflow_skill.write_text("# workflow\n", encoding="utf-8")
            workflow_link = os.path.relpath(workflow_skill, leaf)
            (leaf / "references/detail.md").write_text("[back](../SKILL.md)\n", encoding="utf-8")
            (leaf / "SKILL.md").write_text(
                f"[workflow]({workflow_link}) [detail](references/detail.md) "
                "[stale](../../pipeline/execute-marketing/SKILL.md) [example](/absolute/path/after.png) "
                "[placeholder](<name>.md)\n",
                encoding="utf-8",
            )
            errors: list[str] = []
            VALIDATOR.validate_assistant_technic_links(technic, errors)
            self.assertEqual(
                errors,
                ["assistant technic link is broken: ../../pipeline/execute-marketing/SKILL.md in example/SKILL.md"],
            )


class AssistantPrivateTechnicTest(unittest.TestCase):
    """The private technic shelf mirrors technic/ and is read via external_dirs."""

    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        root = Path(self._tmp.name).resolve()
        self.overlay = root / "private"
        self.technic = self.overlay / "hermes/profiles/assistant/skills/technic"
        self.skills = self.overlay / "hermes/profiles/assistant/skills"
        self.kernel = VALIDATOR.assistant_kernel(self.skills)
        self.kernel.mkdir(parents=True)
        self.profile = root / "public/profiles/assistant"
        (self.profile / "skills/learned").mkdir(parents=True)
        for name, value in (("PRIVATE_OVERLAY", self.overlay), ("ASSISTANT_SKILLS", self.skills)):
            patcher = mock.patch.object(VALIDATOR, name, value)
            patcher.start()
            self.addCleanup(patcher.stop)
        self.config = self.profile / "config.yaml"
        self.write_config([str(self.technic)])
        self.leaf("example")

    def write_config(self, external_dirs: list[str]) -> None:
        lines = "".join(f"    - {entry}\n" for entry in external_dirs)
        self.config.write_text(f"skills:\n  external_dirs:\n{lines}", encoding="utf-8")

    def leaf(self, name: str, category: str = "technic", base: Path | None = None) -> Path:
        path = (base or self.technic) / name / "SKILL.md"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(
            f"---\nname: {name}\ndescription: x\nmetadata:\n  hermes:\n"
            f"    category: {category}\n---\n",
            encoding="utf-8",
        )
        return path

    def validate(self) -> tuple[int, list[str]]:
        errors: list[str] = []
        count = VALIDATOR.validate_assistant_private_technics(self.technic, self.config, errors)
        return count, errors

    def assertError(self, fragment: str) -> None:
        _, errors = self.validate()
        self.assertTrue(any(fragment in error for error in errors), errors)

    def test_listed_unique_leaf_is_valid(self) -> None:
        self.assertEqual((1, []), self.validate())
        self.assertEqual(self.technic, VALIDATOR.assistant_private_technic_dir())

    def test_absent_shelf_is_optional(self) -> None:
        import shutil

        shutil.rmtree(self.technic)
        self.write_config([])
        self.assertEqual((0, []), self.validate())

    def test_listed_but_missing_shelf_fails(self) -> None:
        import shutil

        shutil.rmtree(self.technic)
        self.assertError("lists a missing private technic directory")

    def test_unlisted_shelf_fails(self) -> None:
        self.write_config([])
        self.assertError("is not in skills.external_dirs")

    def test_leaf_must_be_a_technic(self) -> None:
        self.leaf("example", category="learned")
        self.assertError("metadata.hermes.category must be technic")

    def test_names_must_be_unique_across_sources(self) -> None:
        self.leaf("example", category="anything", base=self.profile / "skills/learned")
        self.assertError("private technic name example is not unique")
        self.leaf(CAMPAIGN)
        self.assertError(f"private technic name {CAMPAIGN} is not unique")

    def test_names_are_unique_against_other_external_dirs(self) -> None:
        other = self.overlay / "hermes/skills"
        self.leaf("example", category="data", base=other / "cluster")
        self.write_config([str(self.technic), str(other)])
        self.assertError("private technic name example is not unique")

    def test_shelf_holds_real_flat_leaves_only(self) -> None:
        self.leaf("nested", base=self.technic / "group")
        self.assertError("unexpected private technic root")

    def test_symlinks_are_rejected(self) -> None:
        (self.technic / "linked").symlink_to(self.kernel, target_is_directory=True)
        self.assertError("must not contain symlinks")

    def test_names_match_frontmatter_names_too(self) -> None:
        other = self.leaf("renamed", category="data", base=self.overlay / "hermes/skills")
        other.write_text(other.read_text(encoding="utf-8").replace("name: renamed", "name: example"),
                         encoding="utf-8")
        self.write_config([str(self.technic), str(self.overlay / "hermes/skills")])
        self.assertError("private technic name example is not unique")

    def test_listing_an_ancestor_of_the_pipeline_fails(self) -> None:
        self.write_config([str(self.technic), str(self.technic.parent)])
        self.assertError("also contains assistant-pipeline")
        import shutil

        shutil.rmtree(self.technic)
        self.write_config([str(self.technic.parent)])
        self.assertError("also contains assistant-pipeline")

    def test_listing_an_ancestor_of_a_workflow_fails(self) -> None:
        with workflows():
            workflow_dir = VALIDATOR.assistant_workflow_path("x-post", self.skills)
            workflow_dir.mkdir(parents=True)
            self.write_config([str(self.technic), str(workflow_dir.parent)])
            self.assertError(f"external_dirs entry also contains assistant workflow x-post: {workflow_dir.parent}")

    def test_a_technic_may_not_take_a_workflow_name(self) -> None:
        with workflows():
            self.assertEqual((1, []), self.validate())
            self.leaf("x-post")
            self.assertError("private technic name x-post is not unique")

    def test_a_technic_may_not_take_a_creative_workflow_name(self) -> None:
        name = "commission-card"
        with workflows({name: VALIDATOR.ASSISTANT_WORKFLOW_DIRS[name]}):
            self.assertEqual((1, []), self.validate())
            self.leaf(name)
            self.assertError(f"private technic name {name} is not unique")


class AssistantDmTopicsTest(unittest.TestCase):
    """Pinned DM topics are skill-less; Inbox keeps its literal name."""

    def write_config(self, topics: str) -> Path:
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        path = Path(directory.name) / "config.yaml"
        path.write_text(
            "platforms:\n"
            "  telegram:\n"
            "    extra:\n"
            "      dm_topics:\n"
            "        - chat_id: 'tg-1'\n"
            "          topics:\n" + topics,
            encoding="utf-8",
        )
        return path

    def test_accepts_skill_less_inbox_and_general(self) -> None:
        config = self.write_config(
            "            - name: Inbox\n"
            "              thread_id: 1\n"
            "            - name: General\n"
        )
        errors: list[str] = []
        VALIDATOR.validate_assistant_dm_topics(config, errors)
        self.assertEqual([], errors)

    def test_rejects_topic_skill_binding(self) -> None:
        config = self.write_config(
            "            - name: Inbox\n"
            "              thread_id: 1\n"
            "            - name: General\n"
            "              skill: project-desk\n"
        )
        errors: list[str] = []
        VALIDATOR.validate_assistant_dm_topics(config, errors)
        self.assertTrue(any("binds a skill" in e for e in errors), errors)

    def test_requires_inbox_topic_name(self) -> None:
        config = self.write_config("            - name: General\n")
        errors: list[str] = []
        VALIDATOR.validate_assistant_dm_topics(config, errors)
        self.assertTrue(any("named 'Inbox'" in e for e in errors), errors)

    def test_missing_config_is_silent(self) -> None:
        errors: list[str] = []
        VALIDATOR.validate_assistant_dm_topics(Path("/nonexistent/config.yaml"), errors)
        self.assertEqual([], errors)


class AssistantMessagingConfigTest(unittest.TestCase):
    def write_config(self, text: str) -> Path:
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        path = Path(directory.name) / "config.yaml"
        path.write_text(text, encoding="utf-8")
        return path

    def test_accepts_matching_discord_front_door(self) -> None:
        config = self.write_config(
            "platform_toolsets:\n"
            "  telegram: [web, terminal, no_mcp]\n"
            "  discord: [web, terminal, no_mcp]\n"
            "discord:\n"
            "  require_mention: true\n"
            "  allowed_channels: ['123']\n"
            "  auto_thread: true\n"
            "  channel_skill_bindings:\n"
            "    - id: '123'\n"
            "      skills: [assistant-pipeline]\n"
            "    - id: 'dm-1'\n"
            "      skills: [assistant-pipeline]\n"
            "  channel_prompts:\n"
            "    '123': Discord formatting\n"
            "    'dm-1': Discord DM formatting\n"
            "telegram:\n"
            "  channel_skill_bindings:\n"
            "    - id: 'tg-1'\n"
            "      skills: [assistant-pipeline]\n"
            "  channel_prompts:\n"
            "    'tg-1': Telegram formatting\n"
            "platforms:\n"
            "  telegram:\n"
            "    extra:\n"
            "      dm_topics:\n"
            "        - chat_id: 'tg-1'\n"
        )
        errors: list[str] = []
        VALIDATOR.validate_assistant_messaging_config(config, errors)
        self.assertEqual([], errors)

    def test_rejects_discord_permission_drift(self) -> None:
        config = self.write_config(
            "platform_toolsets:\n"
            "  telegram: [web, terminal]\n"
            "  discord: [web]\n"
            "discord:\n"
            "  require_mention: true\n"
            "  allowed_channels: ['123']\n"
            "  auto_thread: true\n"
            "  channel_skill_bindings:\n"
            "    - id: '123'\n"
            "      skill: assistant-pipeline\n"
            "  channel_prompts:\n"
            "    '123': Discord formatting\n"
        )
        errors: list[str] = []
        VALIDATOR.validate_assistant_messaging_config(config, errors)
        self.assertTrue(any("must match Telegram" in error for error in errors))

    def test_rejects_missing_discord_pipeline_binding(self) -> None:
        config = self.write_config(
            "platform_toolsets:\n"
            "  telegram: [web]\n"
            "  discord: [web]\n"
            "discord:\n"
            "  require_mention: true\n"
            "  allowed_channels: ['123']\n"
            "  auto_thread: true\n"
        )
        errors: list[str] = []
        VALIDATOR.validate_assistant_messaging_config(config, errors)
        self.assertTrue(any("bind assistant-pipeline" in error for error in errors))

    def test_rejects_unbound_allowlisted_discord_channel(self) -> None:
        config = self.write_config(
            "platform_toolsets:\n"
            "  telegram: [web]\n"
            "  discord: [web]\n"
            "discord:\n"
            "  require_mention: true\n"
            "  allowed_channels: ['123', '456']\n"
            "  auto_thread: true\n"
            "  channel_skill_bindings:\n"
            "    - id: '123'\n"
            "      skill: assistant-pipeline\n"
            "  channel_prompts:\n"
            "    '123': Discord formatting\n"
        )
        errors: list[str] = []
        VALIDATOR.validate_assistant_messaging_config(config, errors)
        self.assertTrue(any("channel 456 must bind" in error for error in errors))
        self.assertTrue(any("channel 456 must have" in error for error in errors))

    def test_rejects_blank_discord_channel_prompt(self) -> None:
        config = self.write_config(
            "platform_toolsets:\n"
            "  telegram: [web]\n"
            "  discord: [web]\n"
            "discord:\n"
            "  require_mention: true\n"
            "  allowed_channels: ['123']\n"
            "  auto_thread: true\n"
            "  channel_skill_bindings:\n"
            "    - id: '123'\n"
            "      skill: assistant-pipeline\n"
            "  channel_prompts:\n"
            "    '123': '   '\n"
        )
        errors: list[str] = []
        VALIDATOR.validate_assistant_messaging_config(config, errors)
        self.assertTrue(any("channel 123 must have" in error for error in errors))

    def test_rejects_missing_discord_dm_binding(self) -> None:
        config = self.write_config(
            "platform_toolsets:\n"
            "  telegram: [web]\n"
            "  discord: [web]\n"
            "discord:\n"
            "  require_mention: true\n"
            "  allowed_channels: ['123']\n"
            "  auto_thread: true\n"
            "  channel_skill_bindings:\n"
            "    - id: '123'\n"
            "      skill: assistant-pipeline\n"
            "  channel_prompts:\n"
            "    '123': Discord formatting\n"
        )
        errors: list[str] = []
        VALIDATOR.validate_assistant_messaging_config(config, errors)
        self.assertTrue(any("bind at least one DM" in error for error in errors))

    def test_rejects_missing_telegram_front_door(self) -> None:
        config = self.write_config(
            "platform_toolsets:\n"
            "  telegram: [web]\n"
            "  discord: [web]\n"
            "discord:\n"
            "  require_mention: true\n"
            "  allowed_channels: ['123']\n"
            "  auto_thread: true\n"
            "  channel_skill_bindings:\n"
            "    - id: '123'\n"
            "      skill: assistant-pipeline\n"
            "    - id: 'dm-1'\n"
            "      skill: assistant-pipeline\n"
            "  channel_prompts:\n"
            "    '123': Discord formatting\n"
            "    'dm-1': Discord DM formatting\n"
            "platforms:\n"
            "  telegram:\n"
            "    extra:\n"
            "      dm_topics:\n"
            "        - chat_id: 'tg-1'\n"
        )
        errors: list[str] = []
        VALIDATOR.validate_assistant_messaging_config(config, errors)
        self.assertTrue(any("Telegram chat tg-1 must bind" in error for error in errors))
        self.assertTrue(any("Telegram chat tg-1 must have" in error for error in errors))


class LearnedPlacementTest(unittest.TestCase):
    """skills.create_dir owns where runtime-authored skills land."""

    def write_config(self, text: str) -> Path:
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        path = Path(directory.name) / "config.yaml"
        path.write_text(text, encoding="utf-8")
        return path

    def test_accepts_learned_create_dir(self) -> None:
        config = self.write_config(
            "skills:\n"
            "  external_dirs: []\n"
            "  create_dir: skills/learned\n"
            "plugins:\n"
            "  enabled: [skill-topology, keystow-interactive]\n"
        )
        errors: list[str] = []
        VALIDATOR.validate_plugin_enabled("researcher", config, errors)
        self.assertEqual([], errors)

    def test_rejects_a_missing_or_disabled_keystow_guard(self) -> None:
        base = "skills:\n  create_dir: skills/learned\nplugins:\n"
        for plugins_lines, expected in (
            ("  enabled: [skill-topology]\n", "keystow-interactive plugin is not enabled"),
            (
                "  enabled: [skill-topology, keystow-interactive]\n"
                "  disabled: [keystow-interactive]\n",
                "keystow-interactive plugin is disabled",
            ),
            (
                "  enabled: [skill-topology, keystow-interactive]\n"
                "  disabled: [guards/keystow-interactive]\n",
                "keystow-interactive plugin is disabled",
            ),
        ):
            with self.subTest(plugins_lines=plugins_lines):
                config = self.write_config(base + plugins_lines)
                errors: list[str] = []
                VALIDATOR.validate_plugin_enabled("researcher", config, errors)
                self.assertEqual([f"{expected}: {config}"], errors)

    def test_rejects_missing_or_foreign_create_dir(self) -> None:
        for skills_block in ("skills:\n  external_dirs: []\n", "skills:\n  create_dir: skills\n", ""):
            with self.subTest(skills_block=skills_block):
                config = self.write_config(
                    f"{skills_block}plugins:\n  enabled: [skill-topology, keystow-interactive]\n"
                )
                errors: list[str] = []
                VALIDATOR.validate_plugin_enabled("researcher", config, errors)
                self.assertTrue(
                    any("skills.create_dir must be 'skills/learned'" in error for error in errors),
                    errors,
                )

    def test_learned_skills_may_nest_one_category(self) -> None:
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        learned = Path(directory.name) / "learned"
        for rel in ("flat", "research/nested"):
            skill = learned / rel / "SKILL.md"
            skill.parent.mkdir(parents=True)
            skill.write_text(
                f"---\nname: {skill.parent.name}\ndescription: x\n---\n", encoding="utf-8"
            )
        errors: list[str] = []
        found, roots = VALIDATOR.validate_learned_skills(learned, errors)
        self.assertEqual([], errors)
        self.assertEqual({"flat", "nested"}, set(found))
        self.assertEqual(
            {("learned", "flat", "SKILL.md"), ("learned", "research", "nested", "SKILL.md")},
            roots,
        )
        VALIDATOR.validate_allowed_skill_roots(learned.parent, roots, errors)
        self.assertEqual([], errors)

    def test_hands_profiles_accept_a_learned_category(self) -> None:
        """Hands profiles share the worker contract: ``learned/<category>/<name>`` is valid."""
        import shutil

        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        root = Path(directory.name) / "hermes"
        for profile in VALIDATOR.HANDS_PROFILES:
            source = VALIDATOR.HERMES_ROOT / "profiles" / profile
            target = root / "profiles" / profile
            shutil.copytree(source / "skills" / "pipeline",
                            target / "skills" / "pipeline")
            shutil.copy2(source / "config.example.yaml", target / "config.example.yaml")
        # Learned skills live in the profile HOME, beside the links into the tree.
        home = Path(directory.name) / ".hermes"
        learned = home / "profiles" / "audio-creator" / "skills" / "learned"
        for rel in ("flat", "audio/nested", "learned/doubled"):
            skill = learned / rel / "SKILL.md"
            skill.parent.mkdir(parents=True)
            skill.write_text(
                f"---\nname: {skill.parent.name}\ndescription: x\n---\n", encoding="utf-8"
            )
        errors: list[str] = []
        with mock.patch.object(VALIDATOR, "HERMES_ROOT", root), \
                mock.patch.object(VALIDATOR, "HERMES_HOME_ROOT", home), \
                mock.patch.object(VALIDATOR, "validate_git_boundary", lambda *args: None):
            _leaves, count = VALIDATOR.validate_hands("audio-creator", errors)
        self.assertEqual([], errors)
        self.assertEqual(3, count)


class HandsLeafTest(unittest.TestCase):
    """Creator hands v3: `<subject>/<verb>/SKILL.md` leaves with a form."""

    LEAF = (
        "---\n"
        "name: {name}\n"
        "description: One icon drawn by a model.\n"
        "metadata:\n"
        "  hermes:\n"
        "    category: hands\n"
        "    hands: {hands}\n"
        "    cost: {cost}\n"
        "    output: icon.png\n"
        "    form:\n"
        "{form}"
        "---\n<Procedure>\n</Procedure>\n"
    )
    FORM = (
        "      what_for: {{required: true}}\n"
        "      style: {{required: true, options: [pixel], other: true}}\n"
        "      note: {{required: false}}\n"
    )

    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name) / "pipeline"
        self.root.mkdir()
        (self.root / "SKILL.md").write_text(
            "---\nname: image-creator-pipeline\nmetadata:\n  hermes:\n"
            "    category: hands\n---\n",
            encoding="utf-8",
        )

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def leaf(
        self,
        rel: str,
        name: str,
        *,
        hands: str = "image-creator",
        cost: str = "metered",
        form: str = FORM,
        styles: tuple[str, ...] = ("pixel",),
    ) -> Path:
        leaf_dir = self.root / rel
        leaf_dir.mkdir(parents=True, exist_ok=True)
        for style in styles:
            style_path = leaf_dir / "references" / "styles" / f"{style}.md"
            style_path.parent.mkdir(parents=True, exist_ok=True)
            style_path.write_text("# style\n", encoding="utf-8")
        path = leaf_dir / "SKILL.md"
        path.write_text(
            self.LEAF.format(name=name, hands=hands, cost=cost, form=form.format()),
            encoding="utf-8",
        )
        return path

    def validate(self) -> tuple[dict[str, Path], list[str]]:
        errors: list[str] = []
        leaves = VALIDATOR.validate_hands_leaves(self.root, "image-creator", errors)
        return leaves, errors

    def test_valid_leaf_passes(self) -> None:
        self.leaf("icon/generate", "generate-icon")
        leaves, errors = self.validate()
        self.assertEqual([], errors)
        self.assertEqual(["generate-icon"], sorted(leaves))

    def test_root_support_dirs_are_not_leaves(self) -> None:
        self.leaf("icon/generate", "generate-icon")
        (self.root / "scripts").mkdir()
        (self.root / "scripts" / "helper.sh").write_text("#!/bin/sh\n")
        _, errors = self.validate()
        self.assertEqual([], errors)

    def test_rejects_unknown_verb(self) -> None:
        self.leaf("icon/render", "render-icon")
        _, errors = self.validate()
        self.assertTrue(any("hands verb must be one of" in e for e in errors), errors)

    def test_rejects_leaf_at_wrong_depth(self) -> None:
        self.leaf("icon/generate/app", "generate-icon-app")
        _, errors = self.validate()
        self.assertTrue(any("<subject>/<verb>/SKILL.md" in e for e in errors), errors)

    def test_rejects_name_path_mismatch(self) -> None:
        self.leaf("icon/generate", "generate-logo")
        _, errors = self.validate()
        self.assertTrue(
            any("frontmatter name must be generate-icon" in e for e in errors), errors
        )

    def test_rejects_wrong_hands_and_cost(self) -> None:
        self.leaf("icon/generate", "generate-icon", hands="video-creator", cost="cheap")
        _, errors = self.validate()
        self.assertTrue(any("hands must be image-creator" in e for e in errors), errors)
        self.assertTrue(any("cost must be one of" in e for e in errors), errors)

    def test_rejects_form_without_note_or_required_flag(self) -> None:
        form = "      what_for: {{label: x}}\n"
        self.leaf("icon/generate", "generate-icon", form=form, styles=())
        _, errors = self.validate()
        self.assertTrue(any("carry a `note` field" in e for e in errors), errors)
        self.assertTrue(any("must set required" in e for e in errors), errors)

    def test_rejects_unbacked_style_option(self) -> None:
        self.leaf("icon/generate", "generate-icon", styles=())
        _, errors = self.validate()
        self.assertTrue(
            any("no references/styles/pixel.md" in e for e in errors), errors
        )

    def test_rejects_unknown_field_type(self) -> None:
        form = (
            "      what_for: {{required: true, type: blob}}\n"
            "      note: {{required: false}}\n"
        )
        self.leaf("icon/generate", "generate-icon", form=form, styles=())
        _, errors = self.validate()
        self.assertTrue(any("unknown type 'blob'" in e for e in errors), errors)

    def test_reference_backed_options_require_files(self) -> None:
        form = (
            "      contents: {{required: true, options: [buttons, panels]}}\n"
            "      note: {{required: false}}\n"
        )
        path = self.leaf("kit/generate", "generate-kit", form=form, styles=())
        refs = path.parent / "references" / "contents"
        refs.mkdir(parents=True)
        (refs / "buttons.md").write_text("# buttons\n")
        _, errors = self.validate()
        self.assertEqual(1, len(errors), errors)
        self.assertIn("no references/contents/panels.md", errors[0])
        (refs / "panels.md").write_text("# panels\n")
        self.assertEqual([], self.validate()[1])

    def test_options_without_reference_directory_remain_valid(self) -> None:
        form = (
            "      pack: {{required: true, options: [custom]}}\n"
            "      note: {{required: false}}\n"
        )
        self.leaf("kit/generate", "generate-kit", form=form, styles=())
        self.assertEqual([], self.validate()[1])

    def test_reference_options_cannot_escape_directory(self) -> None:
        form = (
            "      style: {{required: true, options: ['../outside']}}\n"
            "      note: {{required: false}}\n"
        )
        self.leaf("kit/generate", "generate-kit", form=form, styles=())
        self.assertTrue(any("reference option must be a slug" in e for e in self.validate()[1]))

    def test_subjects_unique_across_hands(self) -> None:
        errors: list[str] = []
        VALIDATOR.validate_hands_subjects(
            {
                "image-creator": {"edit-fit": Path("a")},
                "video-creator": {"edit-fit": Path("b"), "generate-clip": Path("c")},
            },
            errors,
        )
        self.assertEqual(1, len(errors), errors)
        self.assertIn("subject fit is owned by both image-creator and video-creator", errors[0])

    def test_audio_creator_generate_speech_leaf_passes(self) -> None:
        """audio-creator's generate-speech: a required script file, an
        optional voice, cost free, note optional."""
        form = (
            "      script: {{required: true, type: file}}\n"
            "      voice: {{required: false}}\n"
            "      note: {{required: false}}\n"
        )
        self.leaf(
            "speech/generate",
            "generate-speech",
            hands="audio-creator",
            cost="free",
            form=form,
            styles=(),
        )
        errors: list[str] = []
        leaves = VALIDATOR.validate_hands_leaves(self.root, "audio-creator", errors)
        self.assertEqual([], errors)
        self.assertEqual(["generate-speech"], sorted(leaves))


def _is_linked_worktree() -> bool:
    result = subprocess.run(
        ["git", "-C", str(VALIDATOR.REPO_ROOT), "rev-parse",
         "--path-format=absolute", "--git-dir", "--git-common-dir"],
        capture_output=True,
        text=True,
        check=False,
    )
    dirs = result.stdout.split()
    return result.returncode == 0 and len(dirs) == 2 and dirs[0] != dirs[1]


class EndToEndTest(unittest.TestCase):
    def test_all_profiles_pass(self) -> None:
        if not VALIDATOR.PRIVATE_OVERLAY.is_dir():
            self.skipTest("deployment-only: private overlay is absent")
        # The overlay is read from HOME, but the Assistant config from this
        # checkout; a task worktree has that link only after
        # ../worktree-setup.sh. The live checkout never skips, and a dangling
        # link still reaches the validator.
        assistant_config = VALIDATOR.HERMES_ROOT / "profiles" / "assistant" / "config.yaml"
        if not os.path.lexists(assistant_config) and _is_linked_worktree():
            self.skipTest(
                f"worktree lacks its private overlay links ({assistant_config}); "
                "run ../worktree-setup.sh"
            )
        # Invoke via sys.executable, not the script's `uv run --script` shebang:
        # this pins the actual provisioned interpreter running the test itself,
        # instead of letting uv/mise resolve one under a possibly-faked HOME.
        result = subprocess.run(
            [sys.executable, str(SCRIPT), "--all"],
            capture_output=True,
            text=True,
            check=False,
            timeout=60,
        )
        self.assertEqual(0, result.returncode, result.stdout + result.stderr)
        self.assertIn("PASS:", result.stdout)
        self.assertIn("assistant-pipeline=", result.stdout)


if __name__ == "__main__":
    unittest.main()
