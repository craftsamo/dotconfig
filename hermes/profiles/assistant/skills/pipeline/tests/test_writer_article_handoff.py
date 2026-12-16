"""Article-source acceptance must not imply editor/media completion."""

import unittest

import hermes_yaml as yaml

from _entries import technic, workflow
from _writer_acceptance import acceptance_raw, acceptance_text


def text(path):
    return " ".join(path.read_text().split())


def x_article():
    return text(workflow("x-article") / "SKILL.md")


def article_technic():
    return text(technic("article-commissioning") / "SKILL.md")


class WriterArticleHandoffTest(unittest.TestCase):
    def test_article_technic_selects_the_operation_for_the_destinations_workflow(self):
        article = article_technic()
        self.assertIn("## Operation", article)
        self.assertIn("Select write, edit or analyze for the destination's Writer workflow from the requested "
                      "outcome.", article)
        for leaf in ("write-article", "edit-article", "analyze-article"):
            self.assertNotIn(leaf, article)
        self.assertIn("not generation or capture", article)

    def test_x_article_workflow_keeps_the_prose_qa_and_loads_the_article_technic(self):
        article = x_article()
        self.assertIn("QA `prose`", article)
        self.assertEqual(article.count('skill_view(name="article-commissioning")'), 1)

    def test_article_technic_is_generic_and_the_x_workflow_holds_none_of_it(self):
        technic_path = technic("article-commissioning") / "SKILL.md"
        raw = technic_path.read_text()
        metadata = yaml.safe_load(raw.split("---\n", 2)[1])
        self.assertEqual(metadata["name"], "article-commissioning")
        self.assertEqual(metadata["metadata"]["hermes"]["category"], "technic")
        # The skill index shows only the start of a description: it must say when to use the technic.
        self.assertTrue(metadata["description"].startswith("Use only when an article workflow loads it"))
        article = article_technic()
        self.assertIn("`writer-commissioning`", article)
        self.assertIn("This technic interprets `writer-commissioning`'s decision core by operation.", article)
        for x_specific in ("X Article", "x-draft-article", "`x-post`"):
            self.assertNotIn(x_specific, article)
        workflow_text = x_article()
        for heading in ("Client decisions", "References", "Acceptance", "The unit loop"):
            self.assertNotIn(f"## {heading}", workflow_text)

    def test_x_article_workflow_hands_x_posts_to_the_post_workflow(self):
        article = x_article()
        self.assertIn("X posts and threads are the `x-post` workflow.", article)
        self.assertIn("book chapters published as an X Article", article)
        self.assertIn("this workflow holds what an X Article adds, in Plan and in Execute.", article)
        self.assertIn("## Use", article)

    def test_article_technic_hands_off_unfinished_source_drafts(self):
        article = article_technic()
        self.assertIn("Served articles are commissioned as Writer's article workflow (write, edit or analyze) "
                      "for the destination that loaded this technic.", article)
        self.assertIn("Article source drafts → the named consumer with production notes and "
                      "unresolved asset/editor dependencies intact.", article)

    def test_x_article_workflow_hands_off_finishing_to_x_draft_article(self):
        self.assertIn("Finishing the draft in X's editor is the `service-drafts` technic's gated work, through the "
                      "`x-draft-article` technic into a draft the user created; the user publishes.",
                      x_article())

    def test_served_article_gate_is_not_legacy_review(self):
        gate = acceptance_raw("index.md")
        served = gate.split("## Served article gate", 1)[1].split("## Outline gate", 1)[0]
        self.assertIn("do not require four legacy passes", " ".join(served.split()))
        self.assertNotIn("scripts/lint.py", served)
        self.assertIn("Analysis is judged as a report", served)

    def test_source_acceptance_does_not_certify_finishing(self):
        prose = acceptance_text("prose.md")
        self.assertIn("text-only scope actually released", prose)
        self.assertIn("not call it publication-ready", prose)
        self.assertIn("Never delete a marker", prose)
        self.assertIn("Article analysis (an analysis of an article workflow)", prose)
        self.assertIn("unresolved asset/editor dependencies intact", article_technic())

    def test_article_technic_separates_decisions_and_reference_evidence(self):
        article = article_technic()
        for heading in ("Client decisions", "References", "Acceptance"):
            self.assertIn(f"## {heading}", article)
        self.assertIn("Keep editorial decisions here", article)
        self.assertIn("Writer owns the craft within the decided purpose", article)
        self.assertIn("factual sources separate from examples", article)
        self.assertIn("observed evidence, suggested direction, user decisions and open choices", article)
        self.assertIn("Research is not mandatory", article)
        # Writer is not consulted for advice: structure and voice are settled with the user.
        self.assertIn("Settle structure and voice with the user", article)
        self.assertNotIn("Writer can advise", article)
        self.assertNotIn("asset_policy", article)

    def test_bounded_article_work_does_not_restart_new_writing(self):
        article = article_technic()
        self.assertIn("`scope: proofread`", article)
        self.assertIn("`scope: wording`", article)
        self.assertIn("no new outline, tone samples, reader research", article)
        self.assertIn("scope that conflicts with the request needs clarification", article)
        index = text(technic("writer-commissioning") / "SKILL.md")
        self.assertIn("does not require every new-writing decision", index)
        self.assertIn("existing text as its unit", article)
        self.assertIn("Accept a checked no-change result", article)

    def test_proofreading_acceptance_preserves_scope_and_report_only_work(self):
        gate = acceptance_text("index.md")
        self.assertIn("generic new-writing outline/full gate below does not add", gate)
        self.assertIn("edits within a proofread or wording scope", gate)
        self.assertIn("Structure/rewrite units retain their applicable full gate", gate)
        self.assertIn("Explicitly requested factual checks still require evidence", gate)
        prose = acceptance_text("prose.md")
        self.assertIn("For `scope: proofread`", prose)
        self.assertIn("A no-change result is valid", prose)
        self.assertIn("not permission to guess a replacement", prose)
        self.assertIn("do not commission external fact-checking", prose)
        self.assertIn("For proofreading-focused analysis", prose)
        self.assertIn("report is not replacement text", prose)


if __name__ == "__main__":
    unittest.main()
