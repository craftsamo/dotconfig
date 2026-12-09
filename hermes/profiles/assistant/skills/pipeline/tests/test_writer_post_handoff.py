"""Keep the post-family handoff gated without a generic inspection fallback."""

import re
import unittest

from _entries import WORKFLOW_DIRS, entry, technic, workflow
from _public_writer_acceptance import public_acceptance_dir, public_raw, public_text


def text(path):
    return " ".join(path.read_text().split())


class WriterPostHandoffTest(unittest.TestCase):
    def test_x_post_workflow_has_existing_qa_contract_and_all_leaves(self):
        post = text(workflow("x-post") / "SKILL.md")
        self.assertIn("QA `prose`", post)
        for verb in ("write", "edit", "analyze"):
            self.assertIn(f"`{verb}-post`", post)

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

    def test_all_writing_qa_mappings_resolve(self):
        claimers = [workflow(name) / "SKILL.md" for name in WORKFLOW_DIRS]
        claimers.append(technic("writer-commissioning") / "SKILL.md")
        for claimer in claimers:
            contracts = re.findall(r"QA `([a-z-]+)`", claimer.read_text())
            self.assertTrue(contracts, claimer)
            for contract in contracts:
                self.assertTrue((public_acceptance_dir() / f"{contract}.md").is_file(), (claimer, contract))


if __name__ == "__main__":
    unittest.main()
