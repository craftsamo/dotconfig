"""A Writer job is commissioned as Writer's workflow with an operation, and its acceptance contract lives with the Assistant.

No operation leaf, no type leaf and no Writer-side acceptance path is left; the contract is the
writer-commissioning technic's own `references/acceptance/`.
"""

import re
import unittest

from _entries import SKILLS, entry, technic, workflow
from _pair import PUBLIC_ROOT
from _writer_acceptance import ACCEPTANCE_REL, ACCEPTANCE_STEMS, acceptance_dir, acceptance_raw, acceptance_text

# The workflows that name Writer's own workflow where they brief it.
NAMED_WORKFLOWS = ("x-post", "mail-message", "chat-message", "github-issue", "github-pull-request")
# The workflows that load the article technic, which commissions Writer's article workflow for them.
ARTICLE_WORKFLOWS = ("x-article", "note-article", "zenn-article", "substack-article")
# Each served family's gate in the contract, the heading of its draft and analysis branches, and the workflows it names.
BRANCHES = {
    "post": ("prose.md", "## Post draft (a write or edit of `x-post`)",
             "## Post analysis (an analysis of `x-post`)", ("x-post",)),
    "article": ("prose.md", "## Article draft (a write or edit of an article workflow)",
                "## Article analysis (an analysis of an article workflow)", ARTICLE_WORKFLOWS),
    "document": ("prose.md", "## Document draft (a write or edit of `github-issue` or `github-pull-request`)",
                 "## Document analysis (an analysis of `github-issue` or `github-pull-request`)",
                 ("github-issue", "github-pull-request")),
    "message": ("prose.md", "## Message draft (a write or edit of `mail-message` or `chat-message`)",
                "## Message analysis (an analysis of `mail-message` or `chat-message`)",
                ("mail-message", "chat-message")),
    "script": ("script.md", "## Script draft (a script workflow's write or edit)",
               "## Script analysis (a script workflow's analysis)",
               ("script-narration", "script-screenplay", "script-storyboard", "script-comic", "script-slides")),
}
# A retired operation leaf, as the contract and the workflows used to label a branch with.
RETIRED_LEAF = re.compile(r"\b(?:write|edit|analyze)-(?:article|document|message|post|copy|script)\b|consult-writer")


def text(path):
    return " ".join(path.read_text().split())


def writing_docs():
    """Every Markdown file under the Assistant's writing workflows."""
    return sorted((SKILLS / "writing").rglob("*.md"))


class AcceptanceLocationTest(unittest.TestCase):
    def test_the_contract_lives_with_the_commissioning_technic(self):
        root = technic("writer-commissioning") / ACCEPTANCE_REL
        self.assertEqual(acceptance_dir(), root)
        self.assertEqual(sorted(path.name for path in root.iterdir()),
                         sorted(f"{stem}.md" for stem in ACCEPTANCE_STEMS))
        self.assertFalse((PUBLIC_ROOT / "hermes/profiles/writer/skills/pipeline/references/acceptance").exists())

    def test_the_technic_reads_it_by_its_own_name_never_through_writers_pipeline(self):
        skill = text(technic("writer-commissioning") / "SKILL.md")
        for stem in ACCEPTANCE_STEMS:
            self.assertIn(f'skill_view(name="writer-commissioning", file_path="{ACCEPTANCE_REL}/{stem}.md")',
                          skill)
        for path in sorted(SKILLS.rglob("*.md")):
            with self.subTest(path=path.relative_to(SKILLS).as_posix()):
                self.assertNotIn('skill_view(name="writer-pipeline"', text(path))

    def test_the_contract_names_the_assistant_as_its_only_reader(self):
        who = acceptance_text("index.md").split("## Who reads this", 1)[1]
        self.assertIn("The Assistant, as Writer's requester", who)
        self.assertIn("It needs no other file from this or any other profile", who)
        self.assertIn("Writer does not run this contract as self-QA", who)

    def test_the_contract_keeps_the_prose_and_script_names_the_workflows_declare(self):
        for name in (*NAMED_WORKFLOWS, *ARTICLE_WORKFLOWS):
            with self.subTest(workflow=name):
                self.assertIn("QA `prose`", text(workflow(name) / "SKILL.md"))
        contract = acceptance_text("index.md")
        self.assertIn("| Prose (article, document, message, post; including analysis reports) | `prose.md` |",
                      contract)
        self.assertIn("| Script drafts and script-analysis reports (operation-specific branches) | `script.md` |",
                      contract)

    def test_every_served_family_has_a_gate_and_branches_labelled_by_workflow(self):
        index = acceptance_raw("index.md")
        for family, (stem, draft, analysis, workflows) in BRANCHES.items():
            with self.subTest(family=family):
                self.assertIn(f"## Served {family} gate", index)
                gate = " ".join(index.split(f"## Served {family} gate", 1)[1].split("\n## ", 1)[0].split())
                for name in workflows:
                    self.assertIn(f"`{name}`", gate)
                contract = acceptance_raw(stem)
                self.assertIn(draft, contract)
                self.assertIn(analysis, contract)

    def test_no_branch_or_gate_is_labelled_by_a_retired_leaf(self):
        for stem in ACCEPTANCE_STEMS:
            with self.subTest(file=stem):
                self.assertIsNone(RETIRED_LEAF.search(acceptance_raw(f"{stem}.md")))

    def test_the_contract_serves_only_what_a_writer_workflow_serves(self):
        everything = " ".join(acceptance_text(f"{stem}.md") for stem in ACCEPTANCE_STEMS)
        for retired in ("Served copy gate", "Instagram", "Notification", "blog", "Landing page", "README", "Minutes",
                        "Proposal", "Release notes", "interface or error"):
            self.assertNotIn(retired, everything)
        self.assertIn("Unmapped requests", everything)
        self.assertIn("A deliverable no Writer workflow serves is written by the Assistant itself and this "
                      "contract does not gate it", everything)


class WorkflowCommissioningTest(unittest.TestCase):
    def test_workflows_commission_writers_workflow_by_name_with_an_operation(self):
        for name in NAMED_WORKFLOWS:
            with self.subTest(workflow=name):
                self.assertIn(f"Writer's `{name}` workflow", text(workflow(name) / "SKILL.md"))
        for name in ARTICLE_WORKFLOWS:
            with self.subTest(workflow=name):
                self.assertIn('skill_view(name="article-commissioning")', text(workflow(name) / "SKILL.md"))
        self.assertIn("Writer's article workflow (write, edit or analyze) for the destination that loaded this "
                      "technic", text(technic("article-commissioning") / "SKILL.md"))

    def test_the_receipt_is_writers_report_not_a_leaf_name(self):
        post = text(workflow("x-post") / "SKILL.md")
        self.assertIn("Writer's report is the actual artifact path", post)
        self.assertNotIn("receipt is the leaf name", post)
        self.assertIn("reports post IDs, media mapping and applicable criterion evidence", post)

    def test_the_commissioning_technic_briefs_a_workflow_and_an_operation(self):
        body = text(technic("writer-commissioning") / "SKILL.md")
        self.assertIn("The brief names the Writer workflow and the operation (write, edit or analyze)", body)
        self.assertIn("Start the session with the brief fixed by the type's workflow and the operation", body)

    def test_no_type_leaf_is_left_in_the_writing_workflows(self):
        docs = [*writing_docs(), technic("writer-commissioning") / "SKILL.md",
                technic("article-commissioning") / "SKILL.md", technic("message-reply") / "SKILL.md"]
        for path in docs:
            with self.subTest(path=path.relative_to(SKILLS).as_posix()):
                body = text(path)
                self.assertNotIn("type leaf", body)
                self.assertIsNone(re.search(r"\bleaf\b", body))
                self.assertIsNone(RETIRED_LEAF.search(body))

    def test_every_writing_workflow_holds_what_its_deliverable_adds(self):
        for name in (*NAMED_WORKFLOWS, *ARTICLE_WORKFLOWS):
            with self.subTest(workflow=name):
                body = text(workflow(name) / "SKILL.md")
                self.assertRegex(body, r"this workflow holds what (?:an?|the) [^.]+ adds, in Plan and in Execute\.")

    def test_creative_scripts_go_to_the_script_workflow_for_their_kind(self):
        speech = text(entry("execute-creative") / "references/speech.md")
        self.assertIn("a write or an edit through Writer's `script-narration` workflow (or the script workflow "
                      "for the kind); an analysis report is not a speech part", speech)
        video = text(entry("execute-creative") / "references/explainer-video.md")
        self.assertIn("text through Writer's `script-narration` workflow (write; never you composing the script "
                      "yourself)", video)
        story = text(entry("execute-creative") / "references/story.md")
        self.assertIn("script through Writer's `script-screenplay` workflow, write (every spoken and on-screen "
                      "line)", story)
        self.assertIn("- `script`: Writer's `script-screenplay` workflow (write); a changed line means a new "
                      "storyboard.", story)
        self.assertIn("`script-storyboard` for a storyboard", text(entry("plan-creative") / "references/ui-design.md"))
        self.assertIn("`script-narration` workflow writes it",
                      text(entry("plan-creative") / "references/explainer-video.md"))
        self.assertIn("through its `script-narration` workflow", text(entry("plan-creative") / "references/speech.md"))
        for path in sorted((SKILLS / "creative").rglob("*.md")):
            with self.subTest(path=path.relative_to(SKILLS).as_posix()):
                self.assertIsNone(RETIRED_LEAF.search(text(path)))

    def test_a_video_inspection_report_is_not_a_writer_commission(self):
        execute = text(entry("execute-creative") / "SKILL.md")
        self.assertIn("an optional written report, which you write yourself", execute)
        self.assertNotIn("optional Writer report", execute)


if __name__ == "__main__":
    unittest.main()
