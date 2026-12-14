"""Video inspections route to one technic that orchestrates, never produces;
its genre references name the items and the picture leaf."""

import json
from pathlib import Path
import unittest

import hermes_yaml as yaml

from _entries import CREATIVE_TECHNIC, KERNEL, RETIRED_WRITING_POINTERS, technic, workflow
from _pair import PUBLIC_ROOT


TECHNIC = PUBLIC_ROOT / "hermes/profiles/assistant/skills/technic/video-inspection"
CREATIVE = technic(CREATIVE_TECHNIC)
LOAD = 'skill_view(name="video-inspection")'


def flat(path: Path) -> str:
    return " ".join(path.read_text().split())


class VideoInspectionRouting(unittest.TestCase):
    def test_technic_is_a_technic_with_its_script_and_genre_references(self):
        text = (TECHNIC / "SKILL.md").read_text()
        meta = yaml.safe_load(text.split("---", 2)[1])
        self.assertEqual(meta["name"], "video-inspection")
        self.assertEqual(meta["metadata"]["hermes"]["category"], "technic")
        self.assertIn("Independent of the video's release state", " ".join(meta["description"].split()))
        self.assertTrue((TECHNIC / "scripts/inspection.py").is_file())
        body = flat(TECHNIC / "SKILL.md")
        for genre in ("explainer",):
            self.assertTrue((TECHNIC / f"references/{genre}.md").is_file(), genre)
            self.assertIn(f"](references/{genre}.md)", body, genre)
            catalog = json.loads((TECHNIC / f"references/{genre}.json").read_text())
            self.assertEqual(catalog["genre"], genre)
            self.assertTrue(catalog["aspects"])
        self.assertIn("Read the genre reference at step 1", body)
        for step in ("inspection.py aspects <genre>", "inspection.py init ledger.json --genre <genre>",
                     "inspection.py focus ledger.json focus-video.txt --route video-creator",
                     "ask that each finding name its item", "pass it as `--overlay <path>`"):
            self.assertIn(step, body)

    def test_entries_load_the_technic(self):
        for skill in (CREATIVE / "SKILL.md", KERNEL / "SKILL.md"):
            self.assertIn(LOAD, flat(skill), skill.parent.name)
        explainer = flat(workflow("commission-explainer-video") / "SKILL.md")
        self.assertIn("`video-inspection`", explainer.split("## Leaves", 1)[0])
        execute = flat(CREATIVE / "SKILL.md")
        self.assertIn("Choose by what the request asks before reading either", execute)
        self.assertIn("whoever made them, this job's own included | the `video-inspection` technic "
                      '("Choosing the leaf" above), and not the brief check |', execute)
        self.assertIn("| the brief check below, and not the `video-inspection` technic |", execute)
        self.assertIn("Videos the hands did not produce for this job always go to the `video-inspection` technic",
                      execute)
        self.assertIn('whose "Requested inspection" says which inspection it is', flat(KERNEL / "SKILL.md"))
        self.assertIn("`creative-commissioning`'s Execute, whose", flat(KERNEL / "SKILL.md"))
        self.assertIn("`video-inspection`", explainer.split("## Leaves", 1)[1])

    def test_the_technic_names_the_creative_technic_and_links_the_workflows_of_its_leaves(self):
        body = flat(TECHNIC / "SKILL.md")
        self.assertIn("`creative-commissioning`", body)
        for document, links in (
            (TECHNIC / "SKILL.md", {"../creative-commissioning/SKILL.md": CREATIVE / "SKILL.md",
                                    "../../creative/commission/speech/SKILL.md":
                                        workflow("commission-speech") / "SKILL.md",
                                    "../../creative/commission/card/SKILL.md":
                                        workflow("commission-card") / "SKILL.md"}),
            (TECHNIC / "references/explainer.md", {"../../../creative/commission/explainer-video/SKILL.md":
                                                   workflow("commission-explainer-video") / "SKILL.md"}),
        ):
            text = document.read_text()
            for link, target in links.items():
                with self.subTest(document=document.name, link=link):
                    self.assertIn(f"]({link})", text)
                    self.assertEqual((document.parent / link).resolve(), target.resolve())
                    self.assertTrue(target.is_file(), target)

    def test_owners_and_transports(self):
        text = flat(TECHNIC / "SKILL.md")
        for owner in ("the genre reference's analyze leaf", "Never do this check yourself or through `delegate_task`",
                      "inspection.py import", "`analyze-speech`", '`kind="work"`, at most five videos per conversation',
                      "`analyze-card`", "`destination: youtube-thumb` for a YouTube thumbnail",
                      "Searcher `lookup`, its `lookup-fact-pack` workflow",
                      "Researcher `fact-check` unit, its `verify-claim-check` workflow, through Creator",
                      "| Written report for the requester | you | written in your own turn from the ledger, "
                      "checked with `inspection.py check`; no Writer workflow serves it |",
                      "`prosody: yes` when voice is in scope",
                      "`captions` (the fetched `[m:ss]` transcript) when the language is Japanese",
                      "passes a line that names its item",
                      "never import a speech report as it is", "inspection.py triage-speech",
                      'skill_view(name="google-tools:sheets")', "inspection.py export", "inspection.py readback"):
            self.assertIn(owner, text)
        self.assertNotIn("primary-fact-pack", text)
        self.assertNotIn("technic: claim-check", text)
        self.assertNotIn('analyze-speech` with `kind="inquiry"', text)
        self.assertNotIn("analyze-explainer-video", text, "the picture leaf is the genre reference's, not the procedure's")
        for retired in ("write-document", "edit-document"):
            self.assertNotIn(retired, text, "the report is not a Writer commission")

    def test_the_explainer_reference_names_its_leaf_items_and_series(self):
        text = flat(TECHNIC / "references/explainer.md")
        for rule in ("video-creator's `analyze-explainer-video`", 'one `specialist_call(kind="work")` conversation per video',
                     "at most 600 seconds", "`remote_analysis`: `no` unless the user consented",
                     "`inspection.py aspects explainer`", "| Aspect | Kinds | Who looks |",
                     "likeness itself is the user's call", "never says whether a portrait looks like a real person",
                     'skill_view(name="explainer-series-notes")', "absent on a machine without it",
                     "never written into a learned skill", "overlay JSON for `init --overlay`"):
            self.assertIn(rule, text)

    def test_the_spreadsheet_is_the_users_channel(self):
        text = flat(TECHNIC / "SKILL.md")
        for rule in ("The spreadsheet is the channel between you and the user, nobody else",
                     "The user owns the answer and `memo`; you own `reply`",
                     "a claim of the defect that YES confirms",
                     "decide it yourself, since the user has said they cannot",
                     "never a local path", "send the sheet's URL, not a file",
                     "the spreadsheet stays between you and the user"):
            self.assertIn(rule, text)

    def test_the_picture_leaf_is_commissioned_and_bounded(self):
        commission = flat(workflow("commission-explainer-video") / "SKILL.md").split("## Leaves", 1)[1]
        self.assertIn("`analyze-explainer-video`", commission)
        self.assertIn('kind="work")`, one conversation per video', commission)
        self.assertIn("`remote_analysis` defaults to no", commission)
        leaf = flat(PUBLIC_ROOT / "hermes/profiles/video-creator/skills/pipeline/explainer-video/analyze/SKILL.md")
        for boundary in ("Never say whether a portrait looks like a real person", "List them; do not judge them",
                         "Text heights come from `measure`", "No thumbnail review"):
            self.assertIn(boundary, leaf)

    def test_requester_format_only_on_user_instruction(self):
        text = flat(TECHNIC / "SKILL.md")
        self.assertIn("recorded, not applied", text)
        self.assertIn("Use a requester's format only when the user told you to use it", text)

    def test_report_is_the_assistants_own_checked_against_the_ledger(self):
        text = flat(TECHNIC / "SKILL.md")
        self.assertIn("`writer-commissioning`'s section \"When no Writer workflow serves the deliverable\"", text)
        step = text.split("**Report, only when the user asks for one.**", 1)[1].split("10. **Deliver**", 1)[0]
        self.assertIn("No Writer workflow serves it: write the report yourself, in your own turn, as a file, "
                      "following the section \"When no Writer workflow serves the deliverable\" of "
                      "`writer-commissioning`", step)
        # The ledger, not Writer's report, is what the report is held to.
        self.assertIn("sources the ledger path", step)
        self.assertIn("never add, drop, merge away or strengthen a finding", step)
        self.assertIn("inspection.py check ledger.json <report path>", step)
        self.assertIn("Every mismatch it lists is fixed in the report and the check rerun.", step)
        self.assertIn("A finding changed after the report exists changes the ledger first, then the report.", step)
        for commission in ("specialist_call", "Writer workflow (", "same session", "edit-document", "write-document"):
            self.assertNotIn(commission, step)
        for pointer in RETIRED_WRITING_POINTERS:
            self.assertNotIn(pointer, text)

    def test_judgments_stay_with_the_user(self):
        text = flat(TECHNIC / "SKILL.md")
        self.assertIn("| Answers (seen, heard, checked), likeness, the final send | the user |", text)
        self.assertIn("leave the verdict to the user", text)
        self.assertIn("Nothing goes to the requester without the user's explicit OK", text)
        self.assertIn("Keep taste out of the ledger", text)


if __name__ == "__main__":
    unittest.main()
