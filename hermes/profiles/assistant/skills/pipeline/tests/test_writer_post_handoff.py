"""Keep the post-family handoff gated without a generic inspection fallback."""

import re
import unittest

from _entries import entry, workflow
from _public_writer_acceptance import public_acceptance_dir, public_raw, public_text


def text(path):
    return " ".join(path.read_text().split())


class WriterPostHandoffTest(unittest.TestCase):
    def test_post_plan_has_existing_qa_contract(self):
        plan = text(entry("plan-writing") / "references/post.md")
        self.assertIn("QA `prose`", plan)
        self.assertIn("`references/post.md`", text(entry("plan-writing") / "SKILL.md"))
        for verb in ("write", "edit", "analyze"):
            self.assertIn(f"`{verb}-post`", plan)

    def test_x_post_workflow_has_existing_qa_contract_and_all_leaves(self):
        post = text(workflow("x-post") / "SKILL.md")
        self.assertIn("QA `prose`", post)
        for verb in ("write", "edit", "analyze"):
            self.assertIn(f"`{verb}-post`", post)

    def test_the_plan_entry_hands_x_work_to_the_workflows(self):
        index = text(entry("plan-writing") / "SKILL.md")
        leaves = index.split("## Leaves — pick by type", 1)[1].split("Each leaf names its QA contract", 1)[0]
        table, after = leaves.split("| Instagram feed/reel caption | `references/post.md` |", 1)
        self.assertNotIn("X single", table)
        self.assertNotIn("X Article", table)
        self.assertTrue(after.strip().startswith(
            "X posts and threads, X Articles and GitHub Issue bodies are their own workflows, `x-post`, "
            "`x-article` and `github-issue`: select those instead of this entry."), after)
        self.assertNotIn("X/Instagram", index)
        post = text(entry("plan-writing") / "references/post.md")
        self.assertIn("X posts and threads are the `x-post` workflow and X Articles the `x-article` workflow",
                      post)
        self.assertIn("# Instagram Post Text", post)
        self.assertNotIn("X single", post)
        self.assertNotIn("Social Post", post)

    def test_x_post_workflow_owns_the_x_part_of_the_post_text(self):
        post = text(workflow("x-post") / "SKILL.md")
        self.assertIn("X Articles are the `x-article` workflow; private replies are not feed posts.", post)
        self.assertIn("X single or long post, or thread", post)
        self.assertIn("Post text does not create an image or authorize media generation", post)
        self.assertIn("Served X post work selects `write-post`, `edit-post` or `analyze-post` under "
                      "this workflow.", post)
        self.assertIn("X post drafts → marketing Execute unchanged, with post IDs and attachment "
                      "assignments, after writing QA.", post)
        self.assertIn("Missing media or required unverified checks block a complete publishable-unit claim",
                      post)
        self.assertIn("an X draft is saved through the `x-draft-post` technic", post)
        self.assertNotIn("Instagram publication", post)
        guide = text(entry("plan-writing") / "references/post.md")
        self.assertIn("Instagram feed or reel caption", guide)
        self.assertIn("Instagram publication remains unavailable", guide)
        execute = text(entry("execute-writing") / "SKILL.md")
        self.assertIn("Instagram post drafts → marketing Execute unchanged", execute)
        self.assertNotIn("X/Instagram", execute)

    def test_analysis_is_not_gated_as_a_new_post(self):
        gate = public_text("index.md")
        self.assertIn("`analyze-post` uses its analysis-report branch", gate)
        self.assertIn("An analysis is not a post", gate)
        self.assertIn("not solely the Writer's reported name", gate)

    def test_served_gate_does_not_run_legacy_inspection(self):
        gate = public_raw("index.md")
        served = gate.split("## Served post gate", 1)[1].split("## Outline gate", 1)[0]
        self.assertNotRegex(served, r"uv run|scripts/lint\.py")
        self.assertIn("only if", served)
        self.assertIn("explicitly asked", served)
        self.assertNotIn("japanese-writing/scripts/", gate)

    def test_campaign_releases_writer_dependency_first(self):
        campaign = text(entry("plan-marketing") / "references/campaign.md")
        self.assertIn("You release those as Writer/hands units, independently accept them", campaign)
        execute = text(entry("execute-marketing") / "SKILL.md")
        self.assertIn("findings go back to the same Writer", execute)
        self.assertIn("independent writing QA", execute)

    def test_all_writing_plan_qa_mappings_resolve(self):
        leaves = sorted((entry("plan-writing") / "references").glob("*.md"))
        self.assertTrue(leaves)
        leaves += [workflow(name) / "SKILL.md" for name in ("x-post", "x-article", "github-issue")]
        for leaf in leaves:
            match = re.search(r"QA `([a-z-]+)`", leaf.read_text())
            self.assertIsNotNone(match, leaf)
            self.assertTrue((public_acceptance_dir() / f"{match[1]}.md").is_file())


if __name__ == "__main__":
    unittest.main()
