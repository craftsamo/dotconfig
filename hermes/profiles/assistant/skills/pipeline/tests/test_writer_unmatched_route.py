"""A deliverable no Writer workflow serves is written by the Assistant itself, per the commissioning technic.

No Writer commission and no Writer acceptance apply to it: the technic's section holds the procedure and
every caller points there by name.
"""

import unittest

import hermes_yaml as yaml

from _entries import ENTRY_ROOT, KERNEL, SKILLS, technic, workflow

HEADING = "## When no Writer workflow serves the deliverable"
POINTER = "\"When no Writer workflow serves the deliverable\""
# The section's name before the Assistant took over the deliverables no Writer workflow serves.
RETIRED_POINTER = "When no workflow covers the deliverable"
# How much of a description the skill index shows before the body is read.
INDEX_WIDTH = 57
WRITER_TYPES = ("article", "document", "message", "post", "script")


def flat(path):
    return " ".join(path.read_text().split())


def section():
    body = (technic("writer-commissioning") / "SKILL.md").read_text()
    _, found, rest = body.partition(HEADING)
    assert found, "the technic has no section for a deliverable no Writer workflow serves"
    return " ".join(rest.split("\n## ", 1)[0].split())


def callers():
    """Every document that sends the Assistant to the section, as the file it lives in."""
    return {
        "kernel": KERNEL / "SKILL.md",
        "plan-campaign": workflow("plan-campaign") / "SKILL.md",
        "engineering-commissioning": technic("engineering-commissioning") / "SKILL.md",
        "content-site": technic("content-site") / "SKILL.md",
        "engineering inspection": technic("engineering-commissioning") / "references/inspection.md",
        "commission-diagram": workflow("commission-diagram") / "SKILL.md",
        "video-inspection": technic("video-inspection") / "SKILL.md",
        "message-reply": technic("message-reply") / "SKILL.md",
        **{name: workflow(name) / "SKILL.md"
           for name in ("github-issue", "github-pull-request", "chat-message", "mail-message", "note-article",
                        "zenn-article", "substack-article")},
    }


class WriterUnmatchedRouteTest(unittest.TestCase):
    def test_description_names_the_procedure_in_the_index(self):
        body = (technic("writer-commissioning") / "SKILL.md").read_text()
        description = yaml.safe_load(body.split("---\n", 2)[1])["description"]
        self.assertIn("also the procedure for a deliverable no Writer workflow serves, which you write yourself",
                      description)
        for writer_type in WRITER_TYPES:
            self.assertIn(writer_type, description[:INDEX_WIDTH].lower())
        self.assertLessEqual(len(description), 1024)

    def test_writing_has_no_entries_and_the_kernel_points_at_the_section(self):
        for mode in ("plan", "execute", "qa"):
            self.assertFalse((ENTRY_ROOT / "writing" / mode).exists(), mode)
        kernel = " ".join((KERNEL / "SKILL.md").read_text().split())
        self.assertIn("Writing: a writing deliverable no Writer workflow serves is written by "
                      f"you, following `writer-commissioning`'s {POINTER} (`skill_view(name=\"writer-commissioning\")`; "
                      "if it returns unchanged while the body is missing, read "
                      "`${HERMES_SKILL_DIR}/../technic/writer-commissioning/SKILL.md`)", kernel)
        self.assertNotIn("Writing has no entries", kernel)
        self.assertTrue((KERNEL / ".." / "technic" / "writer-commissioning" / "SKILL.md").is_file())

    def test_the_kernel_applies_no_writer_acceptance_to_it(self):
        kernel = " ".join((KERNEL / "SKILL.md").read_text().split())
        self.assertIn("writing no Writer workflow serves, you wrote it yourself: no Writer acceptance applies "
                      f"(`writer-commissioning`'s {POINTER})", kernel)
        self.assertNotIn("acceptance against Writer's public contract", kernel)

    def test_section_says_the_assistant_writes_it_with_no_writer_commission_or_acceptance(self):
        body = section()
        self.assertIn("A deliverable whose destination and format no Writer workflow serves", body)
        for example in ("copy", "an Instagram caption", "a blog article", "a notification",
                        "interface or error text", "a document other than a GitHub issue or pull request"):
            self.assertIn(example, body)
        self.assertIn("is written by you, in your own turn, as copy-ready text or as the file the flow asks for",
                      body)
        self.assertIn("No Writer commission and no Writer acceptance apply, and this technic's acceptance "
                      "contract does not gate it", body)
        self.assertIn("A Japanese text follows `writing-tools:japanese-writing`", body)

    def test_section_commissions_nothing_and_holds_no_writer_contract(self):
        body = section()
        for retired in ("`write-", "`edit-", "analyze-<type>", "specialist_call", "QA `prose`", "QA `script`",
                        "through \"Acceptance\" below", "consult Writer", "Writer type (", "type leaf",
                        "the leaf's form"):
            self.assertNotIn(retired, body)

    def test_a_text_class_without_a_workflow_is_settled_with_the_user_never_briefed_generically(self):
        body = section()
        self.assertIn("**Settle** with the user the destination, the format and the decision core above, one "
                      "`clarify` round at most", body)
        grounding = flat(technic("writer-commissioning") / "SKILL.md")
        self.assertIn("Work no Writer workflow serves is not commissioned: it follows the section below, never a "
                      "generic brief and never permission to create another skill", grounding)

    def test_handoff_rule_lives_in_the_technic(self):
        body = section()
        self.assertIn("carry the finished text unchanged to the named consumer, with its companion files and "
                      "open items: production notes, open asset or editor dependencies, source gaps and "
                      "unperformed checks", body)
        self.assertIn("A missing fact or a missing required asset goes back to the owner of that evidence or "
                      "asset, named", body)
        self.assertNotIn("Writer's session", body)

    def test_reference_example_rules_live_in_the_technic(self):
        body = section()
        self.assertIn("only when asked or to settle an open direction", body)
        self.assertIn("skip the search for a settled revision or a simple proofread", body)
        self.assertIn("A substantial collection goes through the research route", body)
        self.assertIn("Inspect the example's actual text, not a snippet", body)
        self.assertIn("where it is, what was observed, what to borrow or avoid and what could not be "
                      "read: an unread example is marked uninspected", body)
        self.assertIn("never its wording or claims", body)
        self.assertIn("does not become a standing template", body)

    def test_reply_and_message_rules_live_in_the_technic(self):
        body = section()
        self.assertIn("`message-reply` technic (`skill_view(name=\"message-reply\")`)", body)
        self.assertIn("may supply scoped context from its Prepare section", body)
        self.assertIn("under its own People/Project permission rules", body)
        self.assertIn("it is not loaded merely because the output is a message", body)
        self.assertIn("The text carries only the sanitized context it needs, never raw registry records", body)
        self.assertIn("the requester or the separately authorized sender or implementation owner, never "
                      "treated as sent to the presumed recipient", body)

    def test_marketing_work_takes_its_records_from_marketing_in_one_pointer(self):
        body = section()
        item = next(part for part in body.split("- **") if part.startswith("Marketing work"))
        for record in ("fact ledger", "positioning record", "campaign plan"):
            self.assertIn(record, item)
        self.assertIn("a sequence's boundaries and cadence", item)
        self.assertIn("the finished text goes back to the marketing job's workflow (`plan-campaign`) unchanged", item)
        self.assertIn("Marketing's workflows own those steps", item)
        self.assertNotIn("Marketing's entries", item)
        self.assertNotIn("Marketing's Execute", item)
        self.assertLessEqual(item.count(". "), 1)

    def test_a_recurring_destination_and_format_is_proposed_as_a_workflow(self):
        self.assertIn("when the same destination and format keeps coming back, propose a workflow for it",
                      section())

    def test_every_caller_points_at_the_section_by_its_current_name(self):
        for name, path in callers().items():
            with self.subTest(caller=name):
                self.assertIn(POINTER.strip('"'), flat(path))

    def test_no_document_keeps_the_retired_section_name(self):
        docs = sorted(path for path in SKILLS.rglob("*.md") if "tests" not in path.relative_to(SKILLS).parts)
        self.assertTrue(docs)
        for path in docs:
            with self.subTest(path=path.relative_to(SKILLS).as_posix()):
                self.assertNotIn(RETIRED_POINTER, flat(path))


if __name__ == "__main__":
    unittest.main()
