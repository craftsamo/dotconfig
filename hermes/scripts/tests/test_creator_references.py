from __future__ import annotations

import importlib.util
import re
import tempfile
import unittest
from pathlib import Path
from unittest import mock


SCRIPT = Path(__file__).resolve().parents[1] / "validate-profile-skills.py"
SPEC = importlib.util.spec_from_file_location("validate_profile_skills", SCRIPT)
assert SPEC and SPEC.loader
VALIDATOR = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(VALIDATOR)

# Creator's workflows by the hands profile that serves each subject. This copy is independent of the
# validator's CREATOR_WORKFLOW_DIRS, which the registry tests below check against it.
HANDS_SUBJECTS = {
    "image-creator": ("card", "icon", "emoji", "mascot", "reimagine", "kit", "diagram", "pixel-art", "illustration"),
    "video-creator": ("clip", "music-video", "ad", "tour", "explainer-video", "promotion", "master", "story",
                      "pixel-animation"),
    "audio-creator": ("speech", "sfx", "music", "mix"),
}
WORKFLOWS = {
    f"advise-{subject}": f"advise/{subject}" for subjects in HANDS_SUBJECTS.values() for subject in subjects
}

# What every workflow's <ReadBeforeWork> must say, kept apart from the validator's phrase list.
READ_PHRASES = (
    'skill_view(name="creator-pipeline")',
    "${HERMES_SKILL_DIR}/../../pipeline/SKILL.md",
    "the full `creator-pipeline` kernel",
    "as Creator",
    "on each inbound turn or completion",
    "before a change of procedure, subject or scope",
    "current context",
    "reuse full-body instructions",
    "never a past load, preload or summary",
    "${HERMES_SKILL_DIR}/SKILL.md",
    "The kernel's `<Propose>` or `<Revise>` procedure",
    "does not restart the job or grant anything",
    "unchanged",
    "the earlier body is unavailable",
    "read_file",
    "next_offset",
    "If the body remains missing, stop the affected action",
)

READ_BLOCK = """<ReadBeforeWork>

When executing this workflow as Creator, on each inbound turn or completion and
before a change of procedure, subject or scope, require the full
`creator-pipeline` kernel and this workflow in the current context; reuse
full-body instructions only while present in the current context, never a past
load, preload or summary. Before work, including direct entry, load the kernel
if its full body is missing:

```text
skill_view(name="creator-pipeline")
```

The kernel's `<Propose>` or `<Revise>` procedure is the procedure this workflow
specializes. Loading instructions does not restart the job or grant anything.

If skill_view returns unchanged while the earlier body is unavailable, use
read_file on `${HERMES_SKILL_DIR}/../../pipeline/SKILL.md` for the kernel and
`${HERMES_SKILL_DIR}/SKILL.md` for this workflow. Follow next_offset until the
required body is complete. Do not evade dedup with alternate paths or
artificial ranges. If the body remains missing, stop the affected action and
report it.

</ReadBeforeWork>"""

WORKFLOW = """---
name: advise-{subject}
description: >-
  {description}
version: 1.0.0
metadata:
  hermes:
    category: {category}
    tags: [creator, advise, {subject}]
---

{read_block}

{heading}

Creator's workflow for one subject: what {hands}'s {subject} leaves can
express. {procedures}; this workflow
holds what this subject adds.

Read the [kernel](../../pipeline/SKILL.md) first.
"""

PROCEDURES = "The kernel's `<Propose>` or `<Revise>` procedure applies"

KERNEL = """---
name: creator-pipeline
description: Fixture kernel.
version: {version}
---
<Goal>
</Goal>
<Workflows>
{links}
</Workflows>
<Propose>
</Propose>
<Revise>
</Revise>
"""


class CreatorWorkflowFixture(unittest.TestCase):
    """Creator's advisor tree: a kernel, one `advise/<subject>` workflow per hands subject, and no technic.

    The expected subjects are collected from a synthetic hands tree below a patched HERMES_ROOT, and the
    workflow table is patched to the two subjects the fixture serves.
    """

    SERVED = {"image-creator": "icon", "video-creator": "clip"}

    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.hermes_root = Path(self._tmp.name)
        for target, value in (
            ("HERMES_ROOT", self.hermes_root),
            ("HERMES_HOME_ROOT", self.hermes_root / ".hermes"),
            ("CREATOR_WORKFLOW_DIRS", {f"advise-{s}": f"advise/{s}" for s in self.SERVED.values()}),
        ):
            patcher = mock.patch.object(VALIDATOR, target, value)
            patcher.start()
            self.addCleanup(patcher.stop)
        for target in ("validate_git_boundary", "validate_plugin_enabled"):
            patcher = mock.patch.object(VALIDATOR, target)
            patcher.start()
            self.addCleanup(patcher.stop)
        self.skills = self.hermes_root / "profiles" / "creator" / "skills"
        self.pipeline_dir = self.skills / "pipeline"
        self.pipeline_dir.mkdir(parents=True)
        (self.skills / "technic").mkdir()

    def write(self, rel: str, text: str) -> Path:
        path = self.skills / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        return path

    def hands_leaf(self, hands: str, verb: str, subject: str) -> Path:
        path = (
            self.hermes_root / "profiles" / hands / "skills"
            / "pipeline" / subject / verb / "SKILL.md"
        )
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(f"---\nname: {verb}-{subject}\n---\n", encoding="utf-8")
        return path

    def write_kernel(self, version: str = "11.0.0", links: str | None = None) -> None:
        if links is None:
            links = "\n".join(f"[advise-{s}](../advise/{s}/SKILL.md)" for s in self.SERVED.values())
        self.write("pipeline/SKILL.md", KERNEL.format(version=version, links=links))

    def write_workflow(
        self,
        subject: str,
        hands: str,
        *,
        description: str | None = None,
        category: str = "creative",
        heading: str | None = None,
        procedures: str = PROCEDURES,
    ) -> Path:
        return self.write(
            f"advise/{subject}/SKILL.md",
            WORKFLOW.format(
                subject=subject, hands=hands, category=category, read_block=READ_BLOCK,
                description=f"Advise {subject}: fixture." if description is None else description,
                heading=f"# {hands}: {subject}" if heading is None else heading,
                procedures=procedures,
            ),
        )

    def build_valid_tree(self) -> None:
        for hands, subject in self.SERVED.items():
            self.hands_leaf(hands, "generate", subject)
            self.write_workflow(subject, hands)
        self.write_kernel()

    def workflow_path(self, subject: str) -> Path:
        return self.skills / "advise" / subject / "SKILL.md"

    def validate(self) -> list[str]:
        errors: list[str] = []
        VALIDATOR.validate_worker("creator", errors)
        return errors

    def break_read_phrase(self, subject: str, phrase: str) -> None:
        """Replace every occurrence of ``phrase`` inside the workflow's <ReadBeforeWork> block."""
        path = self.workflow_path(subject)
        doc = path.read_text(encoding="utf-8")
        match = re.search(r"<ReadBeforeWork>(.*?)</ReadBeforeWork>", doc, re.S)
        assert match
        pattern = re.compile(r"\s+".join(re.escape(word) for word in phrase.split()))
        block, count = pattern.subn("REDACTED", match.group(1))
        assert count, phrase
        path.write_text(doc[: match.start(1)] + block + doc[match.end(1):], encoding="utf-8")


class CreatorWorkflowTreeTestCase(CreatorWorkflowFixture):
    def test_valid_tree_passes(self) -> None:
        self.build_valid_tree()
        self.assertEqual([], self.validate())

    def test_multiple_verbs_one_subject_deduped(self) -> None:
        self.hands_leaf("image-creator", "generate", "icon")
        self.hands_leaf("image-creator", "edit", "icon")
        subjects = VALIDATOR.collect_hands_subjects()
        self.assertEqual({"icon"}, subjects["image-creator"])

    # ── the kernel ───────────────────────────────────────────────────

    def test_other_versions_rejected(self) -> None:
        for version in ("7.0.0", "9.0.0", "10.0.0", "12.0.0"):
            with self.subTest(version=version):
                self.build_valid_tree()
                self.write_kernel(version=version)
                self.assertIn(f"creator pipeline must be version 11: {version.split('.')[0]}", self.validate())

    def test_invalid_or_missing_version_is_rejected(self) -> None:
        self.build_valid_tree()
        self.write_kernel(version="v11.0.0")
        self.assertIn("creator pipeline must be version 11: None", self.validate())
        self.write("pipeline/SKILL.md", KERNEL.replace("version: {version}\n", "").format(links=""))
        self.assertIn("creator pipeline must be version 11: None", self.validate())

    def test_kernel_missing_section_rejected(self) -> None:
        for tag in ("Workflows", "Propose", "Revise"):
            with self.subTest(tag=tag):
                self.build_valid_tree()
                kernel = self.pipeline_dir / "SKILL.md"
                kernel.write_text(kernel.read_text().replace(f"</{tag}>", ""))
                self.assertIn(f"creator kernel must own the <{tag}> section", self.validate())

    def test_kernel_must_route_every_workflow(self) -> None:
        self.build_valid_tree()
        kernel = self.pipeline_dir / "SKILL.md"
        kernel.write_text(kernel.read_text().replace("[advise-clip](../advise/clip/SKILL.md)", ""))
        self.assertIn("creator kernel does not route advise-clip", self.validate())

    def test_kernel_must_link_every_workflow_not_only_write_its_path(self) -> None:
        link = "[advise-clip](../advise/clip/SKILL.md)"
        message = "creator kernel does not link workflow in <Workflows>: advise-clip"
        for label, replacement in (
            ("the bare parenthesized path", "advise-clip (../advise/clip/SKILL.md)"),
            ("another label", "[the clip workflow](../advise/clip/SKILL.md)"),
            ("a code span", "`[advise-clip](../advise/clip/SKILL.md)`"),
            ("a double-backtick span", "``[advise-clip](../advise/clip/SKILL.md)``"),
            ("a span holding a single backtick", "`` ` [advise-clip](../advise/clip/SKILL.md) ``"),
            ("a comment", "<!-- [advise-clip](../advise/clip/SKILL.md) -->"),
        ):
            with self.subTest(label=label):
                self.build_valid_tree()
                kernel = self.pipeline_dir / "SKILL.md"
                kernel.write_text(kernel.read_text().replace(link, replacement))
                errors = self.validate()
                self.assertIn(message, errors)
                self.assertNotIn("creator kernel does not route advise-clip", errors)
        with self.subTest(label="outside <Workflows>"):
            self.build_valid_tree()
            kernel = self.pipeline_dir / "SKILL.md"
            kernel.write_text(kernel.read_text().replace(link, "").replace("<Propose>\n", f"<Propose>\n{link}\n"))
            errors = self.validate()
            self.assertIn(message, errors)
            self.assertNotIn("creator kernel does not route advise-clip", errors)
        with self.subTest(label="in <Workflows>"):
            self.build_valid_tree()
            self.assertNotIn(message, self.validate())

    def test_a_hidden_workflows_section_links_nothing(self) -> None:
        """The tags stay in the raw text, so the shared check passes; no section is left in the prose."""
        message = "creator kernel does not link workflow in <Workflows>: {}"
        for label, opening, closing in (
            ("a comment", "<!--\n<Workflows>", "</Workflows>\n-->"),
            ("a comment on the tag lines", "<!-- <Workflows>", "</Workflows> -->"),
            ("a fence", "```text\n<Workflows>", "</Workflows>\n```"),
            ("a tilde fence", "~~~\n<Workflows>", "</Workflows>\n~~~"),
        ):
            with self.subTest(label=label):
                self.build_valid_tree()
                kernel = self.pipeline_dir / "SKILL.md"
                kernel.write_text(
                    kernel.read_text().replace("<Workflows>", opening, 1).replace("</Workflows>", closing, 1)
                )
                errors = self.validate()
                for name in ("advise-icon", "advise-clip"):
                    self.assertIn(message.format(name), errors)
                self.assertNotIn("creator kernel must own the <Workflows> section", errors)
                self.assertNotIn("creator kernel does not route advise-clip", errors)

    def test_a_comment_inside_a_fence_or_a_fence_inside_a_comment_hides_nothing_more(self) -> None:
        message = "creator kernel does not link workflow in <Workflows>"
        self.build_valid_tree()
        kernel = self.pipeline_dir / "SKILL.md"
        original = kernel.read_text()
        # A `<!--` inside a fence opens no comment, so the section after it still counts.
        kernel.write_text(original.replace("<Workflows>", "```text\n<!--\n```\n<Workflows>", 1))
        self.assertFalse([e for e in self.validate() if e.startswith(message)])
        # A fence marker inside a comment opens no fence.
        kernel.write_text(original.replace("<Workflows>", "<!-- ``` -->\n<Workflows>", 1))
        self.assertFalse([e for e in self.validate() if e.startswith(message)])

    def test_a_missing_workflows_tag_is_reported_by_the_shared_check_only(self) -> None:
        for tag in ("<Workflows>", "</Workflows>"):
            with self.subTest(tag=tag):
                self.build_valid_tree()
                kernel = self.pipeline_dir / "SKILL.md"
                kernel.write_text(kernel.read_text().replace(tag, ""))
                errors = self.validate()
                self.assertIn("creator kernel must own the <Workflows> section", errors)
                self.assertFalse([e for e in errors if "does not link workflow" in e])

    def test_retired_entries_rejected(self) -> None:
        self.build_valid_tree()
        for name in ("propose", "revise", "plan", "build", "qa"):
            self.write(f"pipeline/{name}/SKILL.md", f"---\nname: {name}-creator\n---\n")
        errors = self.validate()
        prefix = "retired Creator entry under pipeline/ (workflows sit at <verb>/<subject>): "
        for name in ("propose", "revise", "plan", "build", "qa"):
            self.assertIn(prefix + str(self.pipeline_dir / name / "SKILL.md"), errors)

    def test_references_are_retired(self) -> None:
        """No document sits beside the kernel: the capability references became workflows."""
        for rel in (
            "references/image-creator/icon.md",
            "references/video-creator/clip.md",
            "references/notes.txt",
            "references/image-creator/extra/nested.md",
        ):
            with self.subTest(rel=rel):
                self.build_valid_tree()
                self.write(f"pipeline/{rel}", "# Retired\n")
                self.assertIn(f"unexpected creator document: {rel}", self.validate())

    # ── the workflows ────────────────────────────────────────────────

    def test_missing_workflow_rejected(self) -> None:
        self.build_valid_tree()
        self.workflow_path("clip").unlink()
        self.assertIn(f"missing creator workflow skill: {self.workflow_path('clip')}", self.validate())

    def test_unlisted_workflow_rejected(self) -> None:
        self.build_valid_tree()
        rogue = self.write("advise/rogue/SKILL.md", "---\nname: advise-rogue\n---\n")
        errors = self.validate()
        self.assertIn(f"unexpected creator workflow skill: {rogue}", errors)
        self.assertIn(f"unexpected skill root: {rogue}", errors)

    def test_workflow_with_children_rejected(self) -> None:
        self.build_valid_tree()
        self.write("advise/icon/references/styles.md", "# Styles\n")
        self.write("advise/clip/notes.md", "# Notes\n")
        errors = self.validate()
        self.assertIn("unexpected creator workflow child: advise-icon/references", errors)
        self.assertIn("unexpected creator workflow child: advise-clip/notes.md", errors)

    def test_workflow_description_must_start_with_advise_subject(self) -> None:
        for description in ("Propose icon: wrong verb.", "Advise clip: wrong subject.", "advise icon: wrong case.",
                            "Icons, advised: not frontloaded."):
            with self.subTest(description=description):
                self.build_valid_tree()
                self.write_workflow("icon", "image-creator", description=description)
                self.assertIn(
                    'creator workflow description must start with "Advise icon:": advise-icon', self.validate()
                )
        self.build_valid_tree()
        self.write_workflow("icon", "image-creator", description="")
        errors = self.validate()
        self.assertIn('creator workflow description must start with "Advise icon:": advise-icon', errors)
        self.assertIn(f"creator workflow must carry a description: {self.workflow_path('icon')}", errors)

    def test_workflow_must_apply_the_kernel_procedures(self) -> None:
        message = "creator workflow must apply the kernel's <Propose> or <Revise> procedure: advise-icon"
        for procedures in (
            "The kernel's `<Plan>` or `<Revise>` procedure applies",
            "The kernel's `<Propose>` procedure applies",
            "The kernel applies",
        ):
            with self.subTest(procedures=procedures):
                self.build_valid_tree()
                self.write_workflow("icon", "image-creator", procedures=procedures)
                self.assertIn(message, self.validate())
        self.build_valid_tree()
        self.assertNotIn(message, self.validate())

    def test_workflow_missing_read_phrase_rejected(self) -> None:
        for phrase in READ_PHRASES:
            with self.subTest(phrase=phrase):
                self.build_valid_tree()
                self.break_read_phrase("icon", phrase)
                self.assertIn(f"creator ReadBeforeWork missing {phrase}: {self.workflow_path('icon')}", self.validate())

    def test_workflow_wrong_name_or_category_rejected(self) -> None:
        self.build_valid_tree()
        path = self.workflow_path("icon")
        path.write_text(path.read_text().replace("name: advise-icon", "name: wrong-name"))
        self.assertIn(f"frontmatter name must be advise-icon: {path}", self.validate())
        self.write_workflow("icon", "image-creator", category="marketing")
        self.assertIn(f"metadata.hermes.category must be creative: {path}", self.validate())

    def test_duplicate_skill_name_rejected(self) -> None:
        self.build_valid_tree()
        learned = self.hermes_root / ".hermes/profiles/creator/skills/learned/advise-icon/SKILL.md"
        learned.parent.mkdir(parents=True)
        learned.write_text("---\nname: advise-icon\ndescription: Duplicate.\n---\n")
        self.assertIn("duplicate creator skill name: advise-icon", self.validate())

    def test_symlink_in_the_advise_shelf_rejected(self) -> None:
        self.build_valid_tree()
        (self.skills / "advise/icon/link.md").symlink_to(self.workflow_path("icon"))
        self.assertTrue(any("creator advise shelf must not contain symlinks" in e for e in self.validate()))

    # ── hands parity ─────────────────────────────────────────────────

    def test_hands_subject_without_workflow_reported(self) -> None:
        self.build_valid_tree()
        self.hands_leaf("image-creator", "generate", "mascot")
        self.assertIn("hands subject has no creator workflow: image-creator/mascot", self.validate())

    def test_workflow_without_hands_subject_reported(self) -> None:
        self.build_valid_tree()
        self.write_workflow("mascot", "image-creator")
        self.write_kernel(links="[advise-icon](../advise/icon/SKILL.md)\n[advise-clip](../advise/clip/SKILL.md)\n"
                                "[advise-mascot](../advise/mascot/SKILL.md)")
        with mock.patch.dict(VALIDATOR.CREATOR_WORKFLOW_DIRS, {"advise-mascot": "advise/mascot"}):
            self.assertIn("creator workflow has no hands subject: advise-mascot", self.validate())

    def test_workflow_heading_must_name_the_hands_that_serves_the_subject(self) -> None:
        message = 'creator workflow must open with "# image-creator: icon": advise-icon'
        for heading in ("# video-creator: icon", "# icon", "# image-creator: icon, extended", "image-creator: icon"):
            with self.subTest(heading=heading):
                self.build_valid_tree()
                self.write_workflow("icon", "image-creator", heading=heading)
                self.assertIn(message, self.validate())

    def test_workflow_heading_inside_a_fence_is_no_heading(self) -> None:
        self.build_valid_tree()
        self.write_workflow("icon", "image-creator", heading="```text\n# image-creator: icon\n```")
        self.assertIn('creator workflow must open with "# image-creator: icon": advise-icon', self.validate())

    def test_workflow_heading_follows_the_leaf_not_the_hands_next_door(self) -> None:
        """Where the leaves for a subject move to another hands profile, the heading must move with them."""
        self.build_valid_tree()
        (self.hermes_root / "profiles/video-creator/skills/pipeline/clip/generate/SKILL.md").unlink()
        self.hands_leaf("image-creator", "generate", "clip")
        self.assertIn('creator workflow must open with "# image-creator: clip": advise-clip', self.validate())

    # ── links ────────────────────────────────────────────────────────

    def test_broken_link_rejected(self) -> None:
        self.build_valid_tree()
        path = self.workflow_path("icon")
        path.write_text(path.read_text() + "\nSee [missing](missing.md).\n")
        self.assertTrue(any(e.startswith("broken creator link: missing.md in") for e in self.validate()))

    def test_link_escaping_the_skills_root_rejected(self) -> None:
        self.build_valid_tree()
        path = self.workflow_path("icon")
        path.write_text(path.read_text() + "\nSee [outside](../../../../outside.md).\n")
        self.assertTrue(any("creator link escapes the skills root" in e for e in self.validate()))

    def test_kernel_link_cannot_escape(self) -> None:
        self.build_valid_tree()
        kernel = self.pipeline_dir / "SKILL.md"
        kernel.write_text(kernel.read_text() + "[escape](../../../outside.md)\n")
        self.assertTrue(any("creator link escapes the skills root" in e for e in self.validate()))

    def test_link_titles_and_angle_brackets_are_parsed(self) -> None:
        self.build_valid_tree()
        path = self.workflow_path("icon")
        path.write_text(
            path.read_text()
            + 'See [double](../clip/SKILL.md "title") and [single](../clip/SKILL.md \'title\') and '
            "[angle](<../clip/SKILL.md>).\n"
        )
        self.assertEqual([], self.validate())

    def test_link_title_does_not_leak_into_path(self) -> None:
        self.build_valid_tree()
        path = self.workflow_path("icon")
        path.write_text(path.read_text() + 'See [missing](missing.md "a title with (parens)").\n')
        self.assertTrue(any(e.startswith("broken creator link: missing.md in") for e in self.validate()))

    def test_anchor_and_web_links_are_skipped(self) -> None:
        self.build_valid_tree()
        path = self.workflow_path("icon")
        path.write_text(path.read_text() + "See [top](#top) and [docs](https://example.com/docs).\n")
        self.assertEqual([], self.validate())


class CreatorWorkerRootsTestCase(CreatorWorkflowFixture):
    def test_worker_allows_only_the_kernel_and_the_workflows(self) -> None:
        self.build_valid_tree()
        (self.skills / "learned").mkdir()
        errors: list[str] = []
        count, _ = VALIDATOR.validate_worker("creator", errors)
        self.assertEqual([], errors)
        self.assertEqual(2, count)
        self.write("rogue-creator/SKILL.md", "---\nname: rogue-creator\n---\n")
        VALIDATOR.validate_worker("creator", errors)
        self.assertTrue(any("unexpected skill root" in e for e in errors), errors)

    def test_creator_workflows_are_managed_and_checked_for_untracked_files(self) -> None:
        self.build_valid_tree()
        managed: list[Path] = []
        with mock.patch.object(VALIDATOR, "validate_git_boundary", lambda paths, learned, found: managed.extend(paths)):
            VALIDATOR.validate_worker("creator", [])
        self.assertEqual({"pipeline", "technic", "advise"}, {path.name for path in managed})
        self.assertTrue(all(path.parent == self.skills for path in managed))

        calls: list[list[str]] = []

        class Done:
            stdout = ""

        with mock.patch.object(VALIDATOR.subprocess, "run", lambda command, **kwargs: calls.append(command) or Done()):
            VALIDATOR.untracked_managed_files()
        self.assertIn("hermes/profiles/creator/skills/advise/**", calls[0])


class CreatorRegistryTestCase(unittest.TestCase):
    """The registry and the tree as committed: 22 workflows and one kernel."""

    def test_registry_is_the_twenty_two_workflows(self) -> None:
        self.assertEqual(22, len(WORKFLOWS))
        self.assertEqual(WORKFLOWS, VALIDATOR.CREATOR_WORKFLOW_DIRS)
        self.assertEqual(["advise"], VALIDATOR.creator_workflow_destinations())
        self.assertEqual("creator-pipeline", VALIDATOR.CREATOR_KERNEL_NAME)
        self.assertEqual(("Workflows", "Propose", "Revise"), VALIDATOR.CREATOR_KERNEL_SECTIONS)
        self.assertEqual(11, VALIDATOR.CREATOR_PIPELINE_MAJOR)

    def test_registry_follows_the_hands_subjects_on_disk(self) -> None:
        self.assertEqual(
            {hands: set(subjects) for hands, subjects in HANDS_SUBJECTS.items()},
            VALIDATOR.collect_hands_subjects(),
        )

    def test_the_entries_and_references_are_gone(self) -> None:
        for retired in ("CREATOR_ENTRIES", "validate_creator_references", "validate_creator_reference_links"):
            self.assertFalse(hasattr(VALIDATOR, retired), retired)

    def test_the_tree_validates_as_twenty_two_workflows(self) -> None:
        with mock.patch.object(VALIDATOR, "HERMES_HOME_ROOT", Path(tempfile.gettempdir()) / "creator-no-learned"), \
                mock.patch.object(VALIDATOR, "validate_git_boundary"):
            errors: list[str] = []
            self.assertEqual((22, 0), VALIDATOR.validate_worker("creator", errors))
        self.assertEqual([], errors)
        self.assertEqual("creator=22 workflows and technics/0 learned", VALIDATOR.worker_summary("creator", 22, 0))

    def test_the_shelf_has_no_technics_beside_the_kernel_procedures(self) -> None:
        shelf = VALIDATOR.creator_shelf()
        self.assertEqual("creator", shelf.role)
        self.assertEqual("creative", shelf.category)
        self.assertEqual(("verb", "subject"), shelf.part_names)
        self.assertEqual("creator-pipeline", shelf.kernel_name)
        self.assertIs(VALIDATOR.CREATOR_WORKFLOW_DIRS, shelf.workflows)
        self.assertEqual(("Workflows", "Propose", "Revise"), shelf.kernel_sections)
        self.assertEqual((), shelf.operation_headings)
        self.assertEqual("", shelf.technic_mark)
        self.assertFalse(shelf.templated_technics)
        self.assertEqual((), shelf.kernel_references)
        self.assertEqual((), shelf.kernel_helpers)
        self.assertEqual((), shelf.expected_technics)
        self.assertIsNone(shelf.technic_name)
        self.assertIsNone(shelf.required_technics)
        self.assertFalse(shelf.kernel_links_technics or shelf.kernel_names_technics)
        self.assertEqual("", VALIDATOR.WorkflowShelf._field_defaults["technic_mark"])


if __name__ == "__main__":
    unittest.main()
