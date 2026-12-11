"""Writing no workflow covers follows the commissioning technic, not a generic brief."""

import unittest

import hermes_yaml as yaml

from _entries import ENTRY_ROOT, KERNEL, technic

HEADING = "## When no workflow covers the deliverable"
POINTER = "\"When no workflow covers the deliverable\""
# How much of a description the skill index shows before the body is read.
INDEX_WIDTH = 57
WRITER_TYPES = ("article", "copy", "document", "message", "post", "script")


def section():
    body = (technic("writer-commissioning") / "SKILL.md").read_text()
    _, found, rest = body.partition(HEADING)
    assert found, "the technic has no section for writing no workflow covers"
    return " ".join(rest.split("\n## ", 1)[0].split())


class WriterUnmatchedRouteTest(unittest.TestCase):
    def test_description_names_the_procedure_in_the_index(self):
        body = (technic("writer-commissioning") / "SKILL.md").read_text()
        description = yaml.safe_load(body.split("---\n", 2)[1])["description"]
        self.assertIn("holds the procedure for writing no workflow covers", description)
        for writer_type in (*WRITER_TYPES, "storyboard"):
            self.assertIn(writer_type, description[:INDEX_WIDTH].lower())
        self.assertLessEqual(len(description), 1024)

    def test_writing_has_no_entries_and_the_kernel_points_at_the_section(self):
        for mode in ("plan", "execute", "qa"):
            self.assertFalse((ENTRY_ROOT / "writing" / mode).exists(), mode)
        kernel = " ".join((KERNEL / "SKILL.md").read_text().split())
        self.assertIn("Writing has no entries: a writing deliverable no workflow covers follows "
                      f"`writer-commissioning`'s {POINTER} (`skill_view(name=\"writer-commissioning\")`; if it "
                      "returns unchanged while the body is missing, read "
                      "`${HERMES_SKILL_DIR}/../technic/writer-commissioning/SKILL.md`)", kernel)
        self.assertTrue((KERNEL / ".." / "technic" / "writer-commissioning" / "SKILL.md").is_file())
        self.assertIn("the contract is `writer-commissioning`'s acceptance against Writer's public contract",
                      kernel)

    def test_section_applies_to_a_deliverable_no_workflow_covers(self):
        body = section()
        self.assertIn("destination and format no workflow in the skill index covers", body)
        self.assertIn("Writer type (article, copy, document, message, post or script)", body)
        self.assertIn("consult Writer before deciding", body)

    def test_section_commissions_against_the_leaf_and_declares_both_contracts(self):
        body = section()
        for verb in ("write-", "edit-", "analyze-<type>"):
            self.assertIn(f"`{verb}", body)
        self.assertIn("read that leaf's form as the input contract", body)
        self.assertIn("QA `prose` for article, copy, document, message and post", body)
        self.assertIn("QA `script` for script", body)
        self.assertIn("through \"Acceptance\" below", body)

    def test_no_leaf_rule_lives_in_the_technic(self):
        self.assertIn("A text class Writer has no leaf for is clarified with the user, never a generic "
                      "brief or route", section())

    def test_handoff_rule_lives_in_the_technic(self):
        body = section()
        self.assertIn("carry the accepted part unchanged to the named consumer, with its companion "
                      "files and open items: production notes, open asset or editor dependencies, "
                      "source gaps and unperformed checks", body)
        self.assertIn("The consumer never retrieves anything from Writer's session", body)
        self.assertIn("A missing fact or a missing required asset goes back to the owner of that "
                      "evidence or asset, named", body)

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
        self.assertIn("under its own People/Project permission rules, which commissioning Writer does not "
                      "replace", body)
        self.assertIn("it is not loaded merely because the output is a message", body)
        self.assertIn("Writer receives only the sanitized context it needs, never raw registry records", body)
        self.assertIn("the requester or the separately authorized sender or implementation owner, never "
                      "treated as sent to the presumed recipient", body)

    def test_marketing_work_takes_its_records_from_marketing_in_one_pointer(self):
        body = section()
        item = next(part for part in body.split("- **") if part.startswith("Marketing work"))
        for record in ("fact ledger", "positioning record", "campaign plan"):
            self.assertIn(record, item)
        self.assertIn("a sequence's boundaries and cadence", item)
        self.assertIn("the accepted text goes back to Marketing's Execute unchanged", item)
        self.assertIn("Marketing's entries own those steps", item)
        self.assertLessEqual(item.count(". "), 1)

    def test_a_recurring_destination_and_format_is_proposed_as_a_workflow(self):
        self.assertIn("when the same destination and format keeps coming back, propose a workflow for it",
                      section())


if __name__ == "__main__":
    unittest.main()
