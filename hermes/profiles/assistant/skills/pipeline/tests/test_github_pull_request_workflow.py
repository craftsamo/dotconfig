"""A GitHub pull request's text has its own workflow: one Writer pass, then the GitHub step publishes it."""

import unittest

from _entries import (
    ENTRY_ROOT, KERNEL, engineering_reference as reference, engineering_section as section, technic, workflow,
)
from _writer_acceptance import acceptance_dir


def text(path):
    return " ".join(path.read_text().split())


def pull_request():
    return text(workflow("github-pull-request") / "SKILL.md")


class GithubPullRequestWorkflowTest(unittest.TestCase):
    def test_workflow_declares_its_qa_contract_and_loads_commissioning(self):
        body = pull_request()
        self.assertIn("Writer type `document` (format `pull-request`) · QA `prose`", body)
        self.assertTrue((acceptance_dir() / "prose.md").is_file())
        self.assertEqual(body.count('skill_view(name="writer-commissioning")'), 1)
        self.assertIn("this workflow holds what a pull request's text adds, in Plan and in Execute.", body)

    def test_workflow_covers_a_text_the_user_asks_for_on_a_pushed_branch_or_an_existing_pull_request(self):
        body = pull_request()
        self.assertIn("A title and body the user asks to have written, reworked or reviewed: for a branch that "
                      "is already pushed and that the user names, or for a pull request that exists, open or "
                      "merged.", body)

    def test_workflow_leaves_builds_chat_merges_reviews_and_comments_out(self):
        body = pull_request()
        self.assertIn("A build run's own pull requests.", body)
        self.assertIn("This workflow adds no pass to a build's delivery.", body)
        self.assertIn("(`engineering-commissioning`'s Execute)", body)
        self.assertIn("a defect in that text goes back to the run", body)
        self.assertIn("A pull request opened with words the user gives, or a one-line fix to a text.", body)
        self.assertIn("That stays Chat's and loads no workflow.", body)
        self.assertIn("A merge's subject and body", body)
        self.assertIn("`references/merge.md`", body)
        self.assertIn("a review**, which is never written for the user, and comments.", body)

    def test_workflow_names_its_three_operations_and_their_boundaries(self):
        body = pull_request()
        self.assertIn("Writer's `github-pull-request` workflow, with the operation:", body)
        for operation in ("- Write:", "- Edit:", "- Analyze:"):
            self.assertIn(operation, body)
        self.assertIn("That draft is the one pass; it is not proofread again.", body)
        self.assertIn("The original stays in the job directory and is never overwritten.", body)
        self.assertIn("Wording is the default; structure changes or a new purpose need explicit release.", body)
        self.assertIn("An analysis is never a text to publish.", body)

    def test_workflow_settles_facts_closing_and_tier_before_release(self):
        body = pull_request()
        self.assertIn("gathered with your own reads (`github_pr_read`, the terminal reads `account-operations` "
                      "allows, or an OpenCode read run)", body)
        self.assertIn("Writer documents them; it does not read the repository, run a check or judge the code.",
                      body)
        self.assertIn("`Closes #N` only for the pull request that completes the issue, `Refs #N` for any other",
                      body)
        self.assertIn("Writer never chooses between them.", body)
        self.assertIn("the exact words are agreed with the user before the call", body)
        self.assertIn("They are style, not evidence.", body)
        self.assertIn("`humanizer` only when explicitly requested; default off.", body)

    def test_workflow_sends_gaps_to_whoever_holds_the_evidence(self):
        body = pull_request()
        self.assertIn("One `specialist_call` to `writer` (`kind: \"work\"`) per text.", body)
        self.assertIn("Neither you nor Writer fills it.", body)
        self.assertIn("through a further turn of the same Writer session, not a second commission", body)

    def test_workflow_accepts_by_comparison_and_text_hygiene_without_certifying_the_change(self):
        body = pull_request()
        self.assertIn("Read the actual file under the writing QA gate, not only Writer's report.", body)
        self.assertIn("compare the protected content with the original or the facts", body)
        self.assertIn("against the `github` technic's `references/text-hygiene.md`: no item it names may remain.",
                      body)
        self.assertIn("A text-only acceptance does not certify that the description matches the change, that a "
                      "check ran or that CI is green.", body)
        self.assertIn("Acceptance is not publication", body)

    def test_workflow_hands_the_accepted_text_to_the_github_step_on_its_own_card(self):
        body = pull_request()
        self.assertIn("The accepted text goes unchanged to the GitHub step, on its own card: `github_pr_create` "
                      "for a pushed branch, `github_pr_edit` for an existing pull request", body)
        self.assertIn("keep the replaced text in the job directory", body)
        self.assertIn("no pull request is opened or edited by Writer's pass or by accepting its text", body)
        self.assertIn("Writer never opens, edits or comments on a pull request and never reads the repository.",
                      body)

    def test_workflow_stops_on_a_changed_text_and_publishes_nothing_for_an_analysis(self):
        body = pull_request()
        self.assertIn("when its text changed since the copy Writer worked from, stop and take the difference to "
                      "the user instead of overwriting it", body)
        self.assertIn("An analysis ends with its findings to the user and publishes nothing.", body)

    def test_workflow_leaves_issue_bodies_and_other_documents_to_their_owners(self):
        body = pull_request()
        self.assertIn("This workflow covers a pull request's title and body only.", body)
        self.assertIn("An issue body is the `github-issue` workflow's", body)
        self.assertIn("other documents have no Writer workflow, so the Assistant writes them itself, following "
                      "the section \"When no Writer workflow serves the deliverable\" of `writer-commissioning`",
                      body)

    def test_the_github_technic_sends_a_text_to_write_or_rework_to_the_workflow(self):
        technic_text = text(technic("github") / "references/pull-requests.md")
        self.assertIn("A text the user asks to have written or reworked", technic_text)
        self.assertIn("goes through the `github-pull-request` workflow first "
                      "(`skill_view(name=\"github-pull-request\")`)", technic_text)
        self.assertIn("A build run's own text is not that case: Execute reads it and opens the pull request as "
                      "reported.", technic_text)

    def test_the_github_technic_publishes_an_accepted_text_and_not_a_review(self):
        technic_text = text(technic("github") / "references/pull-requests.md")
        self.assertIn("An accepted text is published by the call here; a review's findings go to the user and "
                      "publish nothing.", technic_text)

    def test_the_kernel_routes_a_pull_request_text_to_its_workflow_and_keeps_opening_separate(self):
        kernel = text(KERNEL / "SKILL.md")
        self.assertIn("A title and body the user asks to have written, reworked or reviewed is writing: it goes "
                      "to its workflow first, and opening or editing the pull request stays a separate step on "
                      "its own card.", kernel)
        self.assertIn("So does opening a pull request for a branch that is already pushed and that the user names",
                      kernel)

    def test_github_ops_names_the_workflow_in_both_pull_request_rows(self):
        ops = reference("github-ops.md")
        self.assertEqual(ops.count("`github-pull-request` workflow"), 2)
        self.assertIn("through `github_pr_create`, when the user asks; a title and body they want written for it "
                      "go through the `github-pull-request` workflow first", ops)
        self.assertIn("(a text they want reworked or reviewed goes through the `github-pull-request` workflow "
                      "first)", ops)

    def test_plan_qa_and_the_issue_workflow_name_the_workflow(self):
        plan = section("plan")
        self.assertIn("a pull request text the user asks for is the `github-pull-request` workflow", plan)
        inspection = reference("inspection.md")
        self.assertIn("`github-issue`, `github-pull-request`)", inspection)
        issue = text(workflow("github-issue") / "SKILL.md")
        self.assertIn("A pull request's title and body are the `github-pull-request` workflow's", issue)

    def test_the_build_flow_still_opens_its_pull_requests_as_the_run_reported_them(self):
        execute = section("execute")
        self.assertIn("`head`, `base`, `title` and `body` as the run reported them", execute)
        self.assertNotIn("github-pull-request", execute)

    def test_writing_has_no_entry_to_hold_the_pull_request_row(self):
        for mode in ("plan", "execute", "qa"):
            self.assertFalse((ENTRY_ROOT / "writing" / mode).exists(), mode)


if __name__ == "__main__":
    unittest.main()
