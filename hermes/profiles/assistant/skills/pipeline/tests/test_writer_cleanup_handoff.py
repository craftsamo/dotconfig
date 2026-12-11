"""Writing acceptance uses workflow evidence; Writer informs only through a released unit."""

import unittest

import hermes_yaml as yaml

from _entries import SKILLS, technic, workflow
from _pair import PUBLIC_ROOT, private_config
from _writer_acceptance import acceptance_text

WRITING_WORKFLOWS = ("x-post", "x-article", "note-article", "zenn-article", "substack-article", "mail-message",
                     "chat-message", "github-issue", "github-pull-request")
WRITER_SKILLS = PUBLIC_ROOT / "hermes/profiles/writer/skills"
# The skill root the Assistant used to mount to read Writer's pipeline.
WRITER_HOME_FRAGMENT = "profiles/writer"
# Writer's operation leaves and its consultation entry, retired with the workflow-only Writer.
RETIRED_WRITER_ENTRIES = tuple(
    f"{verb}-{kind}" for kind in ("article", "document", "message", "copy", "script", "post")
    for verb in ("write", "edit", "analyze")
) + ("consult-writer",)


def text(path):
    return " ".join(path.read_text().split())


def writer_skill_names():
    """Every skill Writer holds, by its frontmatter name: its kernel and its workflows."""
    return {
        yaml.safe_load(path.read_text().split("---", 2)[1])["name"]
        for path in WRITER_SKILLS.rglob("SKILL.md")
    }


class WriterCleanupHandoffTest(unittest.TestCase):
    def assert_config_reaches_no_writer_skill(self, config):
        self.assertFalse(config.is_symlink(), "Inspect this checkout's config")
        skills = yaml.safe_load(config.read_text())["skills"]
        for directory in skills["external_dirs"]:
            self.assertNotIn(WRITER_HOME_FRAGMENT, directory, directory)
        disabled = set(skills["disabled"])
        # The Assistant never mounts Writer, so it hides none of its skills: a workflow named like one of
        # Writer's (`x-post`) is the Assistant's own and must stay visible.
        self.assertEqual(disabled & writer_skill_names(), set())
        self.assertEqual(disabled & set(RETIRED_WRITER_ENTRIES), set())
        self.assertNotIn("writer-pipeline", disabled)

    def test_the_example_assistant_reaches_no_writer_skill_and_hides_no_retired_name(self):
        self.assert_config_reaches_no_writer_skill(SKILLS.parent / "config.example.yaml")

    def test_private_assistant_reaches_no_writer_skill_and_hides_no_retired_name(self):
        self.assert_config_reaches_no_writer_skill(private_config())  # skipped without the paired checkout

    def test_writer_holds_only_workflows_and_its_kernel(self):
        names = writer_skill_names()
        self.assertIn("writer-pipeline", names)
        self.assertEqual(names & set(RETIRED_WRITER_ENTRIES), set())

    def test_writer_informs_only_through_a_released_unit(self):
        for name in WRITING_WORKFLOWS:
            self.assertIn('skill_view(name="writer-commissioning")',
                          text(workflow(name) / "SKILL.md"))
        commissioning = text(technic("writer-commissioning") / "SKILL.md")
        self.assertNotIn("consult-writer", commissioning)
        self.assertIn("There is no advice-only turn", commissioning)
        self.assertIn("Read the full output as planning input, not an approved draft or a writing-QA pass",
                      commissioning)
        gate = acceptance_text("index.md")
        self.assertIn("explicitly released outline is an artifact", gate)

    def test_old_lint_and_assess_routes_are_absent(self):
        docs = [*(path for name in WRITING_WORKFLOWS for path in sorted(workflow(name).rglob("*.md"))),
                technic("writer-commissioning") / "SKILL.md"]
        for name in WRITING_WORKFLOWS:
            self.assertIn(workflow(name) / "SKILL.md", docs)
        retired_routes = (
            "japanese-writing/scripts/", "references/legacy.md",
            "references/assess.md", "references/inspection/",
            "its assess route", "Legacy Japanese deliverables only",
        )
        for path in docs:
            body = path.read_text()
            for retired in retired_routes:
                self.assertNotIn(retired, body, (path, retired))
        for name in ("index.md", "prose.md", "script.md"):
            body = acceptance_text(name)
            for retired in retired_routes:
                self.assertNotIn(retired, body, (name, retired))

    def test_all_family_gates_still_require_independent_evidence(self):
        gate = acceptance_text("index.md")
        for family in ("post", "article", "document", "message", "script"):
            self.assertIn(f"Served {family} gate", gate)
        self.assertNotIn("Served copy gate", gate)
        self.assertIn("NOT verified", gate)
        self.assertIn("not a claimed pass count", gate)
        self.assertIn("only if the released request explicitly asked", gate)
        self.assertIn("unknown family/operation returns for a contract decision", gate)


if __name__ == "__main__":
    unittest.main()
