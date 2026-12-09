"""A GitHub issue body has its own workflow: one Writer pass, then engineering files it."""

import unittest

from _entries import entry, workflow
from _public_writer_acceptance import public_acceptance_dir


def text(path):
    return " ".join(path.read_text().split())


def issue():
    return text(workflow("github-issue") / "SKILL.md")


class GithubIssueWorkflowTest(unittest.TestCase):
    def test_workflow_declares_its_qa_contract_and_loads_commissioning(self):
        body = issue()
        self.assertIn("Writer type `document` (format `issue`) · QA `prose`", body)
        self.assertTrue((public_acceptance_dir() / "prose.md").is_file())
        self.assertEqual(body.count('skill_view(name="writer-commissioning")'), 1)
        self.assertIn("this workflow is the type leaf for a GitHub issue body and holds what it adds, in Plan "
                      "and in Execute.", body)
        for verb in ("write", "edit", "analyze"):
            self.assertIn(f"`{verb}-document`", body)

    def test_workflow_carries_the_writer_pass(self):
        body = issue()
        self.assertIn("one `specialist_call` to `writer` (`kind: \"work\"`, an `edit-document` of the body's "
                      "file: proofread with the minimal correction, every address, link, number, date, "
                      "identifier and code word untouched)", body)
        self.assertIn("a requirement that reads two ways, an acceptance line nobody could verify, a claim "
                      "stronger than its evidence", body)
        self.assertIn("Take a technical gap back to the plan session as its own call (with no plan session, to "
                      "the user or the owner of the evidence), a decision to the user, and the Assistant folds the "
                      "answers in; one round, not a second proofreading.", body)
        self.assertIn("The corrected file, with the answers folded in, is the one the Assistant accepts, the user "
                      "sees and engineering writes.", body)
        self.assertIn("Before an issue body (a parent, a unit at Draft, a unit rewritten to Fixed) goes to the "
                      "user or GitHub", body)

    def test_workflow_names_one_drafting_path_and_leaves_chat_its_single_issue(self):
        body = issue()
        self.assertIn("A single issue the user asks for in Chat, worded on its card, stays Chat's and loads no "
                      "workflow.", body)
        self.assertIn("the one pass on the Assistant's draft", body)
        self.assertIn("only when the user asks for Writer to write the body from supplied facts and evidence", body)
        self.assertIn("That draft is the one pass; it is not proofread again.", body)
        self.assertIn("An analysis is never a body to file.", body)

    def test_workflow_carries_the_issue_conditions_and_document_rules(self):
        body = issue()
        self.assertIn("observed and expected behavior, or the feature goal", body)
        self.assertIn("the reproduction and environment as supplied; sanitized evidence", body)
        self.assertIn("no bug investigation", body)
        self.assertIn("another issue used as a style example is not evidence", body)
        self.assertIn("never executes commands, reproduces, investigates or inspects a production system", body)
        self.assertIn("is a spec-gap, not permission to fill a plausible answer", body)
        self.assertIn("Conflicting sources go back for clarification, not silent reconciliation.", body)
        self.assertIn("Advice before any text exists remains a consultation", body)
        self.assertIn("A text-only acceptance does not certify runtime behavior", body)
        self.assertIn("Repository and GitHub actions stay engineering's", body)

    def test_workflow_hands_the_accepted_body_to_engineering_to_file(self):
        body = issue()
        self.assertIn("The accepted body goes to engineering unchanged", body)
        self.assertIn("engineering's filing steps write it to GitHub", body)
        self.assertIn("Acceptance is not filing", body)
        self.assertIn("the `github-tracking` technic", body)
        self.assertNotIn("skill_view(name=\"github-tracking\")", body)

    def test_documentation_guide_no_longer_holds_the_issue_row(self):
        guide = text(entry("plan-writing") / "references/documentation.md")
        self.assertNotIn("| issue |", guide)
        self.assertNotIn("sanitized evidence", guide)
        self.assertIn("A GitHub Issue body is its own workflow, `github-issue`.", guide)

    def test_github_ops_names_the_workflow_and_no_longer_spells_the_pass_out(self):
        ops = text(entry("execute-engineering") / "references/github-ops.md")
        self.assertIn("**Writer reads it once.** Before an issue body (a parent, a unit at Draft, a unit "
                      "rewritten to Fixed) goes to the user or GitHub, it goes through the `github-issue` "
                      "workflow (`skill_view(name=\"github-issue\")`)", ops)
        self.assertIn("through the `github-issue` workflow (`skill_view(name=\"github-issue\")`), agreed with", ops)
        self.assertNotIn("Writer's round done", ops)
        for spelled_out in ("edit-document", "an acceptance line nobody could verify", "one round, not a second"):
            self.assertNotIn(spelled_out, ops)
        for name in ("plan-engineering", "execute-engineering"):
            self.assertIn("`github-issue`", text(entry(name) / "SKILL.md"))

    def test_the_writing_plan_entry_sends_issue_bodies_to_the_workflow(self):
        raw = (entry("plan-writing") / "SKILL.md").read_text()
        document_row = next(line for line in raw.splitlines() if "| Document —" in line)
        self.assertNotIn("issue", document_row)
        index = " ".join(raw.split())
        self.assertIn("X posts and threads, X Articles and GitHub Issue bodies are their own workflows, "
                      "`x-post`, `x-article` and `github-issue`: select those instead of this entry.", index)


if __name__ == "__main__":
    unittest.main()
