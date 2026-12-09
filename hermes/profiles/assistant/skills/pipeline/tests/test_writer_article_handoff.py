"""Article-source acceptance must not imply editor/media completion."""

import unittest

from _entries import entry, technic, workflow
from _public_writer_acceptance import public_raw, public_text


def text(path):
    return " ".join(path.read_text().split())


class WriterArticleHandoffTest(unittest.TestCase):
    def test_plan_names_article_leaves_and_existing_qa(self):
        plan = text(entry("plan-writing") / "references/article.md")
        self.assertIn("QA `prose`", plan)
        for verb in ("write", "edit", "analyze"):
            self.assertIn(f"`{verb}-article`", plan)
        self.assertIn("not generation or capture", plan)

    def test_x_article_workflow_names_article_leaves_and_existing_qa(self):
        article = text(workflow("x-article") / "SKILL.md")
        self.assertIn("QA `prose`", article)
        for verb in ("write", "edit", "analyze"):
            self.assertIn(f"`{verb}-article`", article)
        self.assertIn("not generation or capture", article)

    def test_article_guide_and_workflow_hand_x_work_to_each_other(self):
        plan = text(entry("plan-writing") / "references/article.md")
        self.assertIn("X Articles are the `x-article` workflow and X posts and threads the `x-post` workflow",
                      plan)
        self.assertNotIn("X Articles are included", plan)
        article = text(workflow("x-article") / "SKILL.md")
        self.assertIn("X posts and threads are the `x-post` workflow.", article)
        self.assertIn("book chapters published as an X Article", article)
        self.assertIn("this workflow is the type leaf for an X Article and holds what it adds, in Plan and "
                      "in Execute; it interprets the technic's decision core by operation.", article)
        index = text(entry("plan-writing") / "SKILL.md")
        self.assertIn("For the article pilot, [article.md](references/article.md) interprets the "
                      "technic's decision core by operation.", index)

    def test_x_article_workflow_hands_off_unfinished_source_drafts(self):
        article = text(workflow("x-article") / "SKILL.md")
        self.assertIn("Served X Articles select `write-article`, `edit-article` or `analyze-article` "
                      "under this workflow.", article)
        self.assertIn("X Article source drafts → the named consumer with production notes and "
                      "unresolved asset/editor dependencies intact.", article)
        self.assertIn("Finishing the draft in X's editor is marketing Execute's gated work, through the "
                      "`x-draft-article` technic into a draft the user created; the user publishes.", article)
        execution = text(entry("execute-writing") / "SKILL.md")
        self.assertIn("Article source drafts → the named consumer", execution)

    def test_served_article_gate_is_not_legacy_review(self):
        gate = public_raw("index.md")
        served = gate.split("## Served article gate", 1)[1].split("## Outline gate", 1)[0]
        self.assertIn("do not require four legacy passes", " ".join(served.split()))
        self.assertNotIn("scripts/lint.py", served)
        self.assertIn("Analysis is judged as a report", served)

    def test_source_acceptance_does_not_certify_finishing(self):
        prose = public_text("prose.md")
        self.assertIn("text-only scope actually released", prose)
        self.assertIn("not call it publication-ready", prose)
        self.assertIn("Never delete a marker", prose)
        self.assertIn("Article analysis (analyze-article)", prose)
        execution = text(entry("execute-writing") / "SKILL.md")
        self.assertIn("unresolved asset/editor dependencies intact", execution)

    def test_article_client_guide_separates_decisions_and_reference_evidence(self):
        plan = text(entry("plan-writing") / "references/article.md")
        for heading in ("Use", "Client decisions", "References", "Acceptance"):
            self.assertIn(f"## {heading}", plan)
        self.assertIn("Keep editorial decisions here", plan)
        self.assertIn("Writer interprets its form", plan)
        self.assertIn("factual sources separate from examples", plan)
        self.assertIn("observed evidence, suggested direction, user decisions and open choices", plan)
        self.assertIn("research is not mandatory", plan)
        self.assertNotIn("asset_policy", plan)

    def test_bounded_article_work_does_not_restart_new_writing(self):
        plan = text(entry("plan-writing") / "references/article.md")
        self.assertIn("`scope: proofread`", plan)
        self.assertIn("`scope: wording`", plan)
        self.assertIn("no new outline, tone samples, reader research", plan)
        self.assertIn("scope that conflicts with the request needs clarification", plan)
        index = text(technic("writer-commissioning") / "SKILL.md")
        self.assertIn("does not require every new-writing decision", index)
        execution = text(entry("execute-writing") / "SKILL.md")
        self.assertIn("existing text as its unit", execution)
        self.assertIn("Accept a checked no-change result", execution)

    def test_proofreading_acceptance_preserves_scope_and_report_only_work(self):
        gate = public_text("index.md")
        self.assertIn("generic new-writing outline/full gate below does not add", gate)
        self.assertIn("edits within a proofread or wording scope", gate)
        self.assertIn("Structure/rewrite units retain their applicable full gate", gate)
        self.assertIn("Explicitly requested factual checks still require evidence", gate)
        prose = public_text("prose.md")
        self.assertIn("For `scope: proofread`", prose)
        self.assertIn("A no-change result is valid", prose)
        self.assertIn("not permission to guess a replacement", prose)
        self.assertIn("do not commission external fact-checking", prose)
        self.assertIn("For proofreading-focused analysis", prose)
        self.assertIn("report is not replacement text", prose)


if __name__ == "__main__":
    unittest.main()
