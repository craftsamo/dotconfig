"""note work routes to the skills note-access ships; Chat keeps only what is its own."""

from pathlib import Path
import unittest

import hermes_yaml as yaml

from _entries import ENTRIES, KERNEL, technic, workflow
from _pair import PUBLIC_ROOT



def public_root() -> Path:
    return PUBLIC_ROOT


class NoteRouting(unittest.TestCase):
    def test_the_skills_exist_and_take_no_save_packages(self):
        skills = public_root() / "hermes/plugins/social/note-access/skills"
        texts = {}
        for name in ("read", "check-format", "draft"):
            text = (skills / name / "SKILL.md").read_text()
            meta = yaml.safe_load(text.split("---", 2)[1])
            self.assertEqual(meta["name"], name)
            self.assertNotIn("save package", text)
            self.assertFalse((skills / name / "references/save-package.md").exists())
            texts[name] = text
        self.assertIn("no exception", " ".join(texts["read"].split()))
        self.assertIn("`check`", texts["check-format"])
        self.assertIn("preview", texts["draft"])

    def test_chat_keeps_no_note_reference_and_the_skills_chain_themselves(self):
        self.assertNotIn("references/note.md", (KERNEL / "SKILL.md").read_text())
        self.assertFalse((KERNEL / "references/note.md").exists())
        skills = public_root() / "hermes/plugins/social/note-access/skills"
        draft = " ".join((skills / "draft/SKILL.md").read_text().split())
        self.assertIn("`note-access:read`", draft)
        self.assertIn("`note-access:check-format`; load both before saving", draft)

    def test_service_drafts_saves_every_destination_itself(self):
        drafts = " ".join((technic("service-drafts") / "SKILL.md").read_text().split())
        for route in ('skill_view(name="x-draft-post")',
                      'skill_view(name="x-draft-article")',
                      'skill_view(name="substack-tools:publishing")',
                      'skill_view(name="note-access:draft")', 'skill_view(name="zenn-dev")'):
            self.assertIn(route, drafts)
        self.assertIn("Never use Marketer's browser or another login profile", drafts)
        campaign = " ".join((workflow("plan-campaign") / "SKILL.md").read_text().split())
        marketing = " ".join((technic("marketing-commissioning") / "SKILL.md").read_text().split())
        for body in (drafts, campaign, marketing):
            self.assertNotIn("save-package", body)
            self.assertNotIn("files[].sha256", body)
        self.assertIn('`service-drafts` technic, loaded with `skill_view(name="service-drafts")`', campaign)
        plan = marketing.split("## Plan", 1)[1].split("## Execute", 1)[0]
        self.assertIn("Marketer is the strategy advisor", plan)
        self.assertIn("You own the execution plan", plan)
        for body in (campaign, marketing):
            self.assertNotIn("Marketer operates its existing browser profile", body)
        self.assertTrue((public_root() / "hermes/profiles/assistant/skills/technic/x-draft-post/SKILL.md").is_file())
        self.assertTrue((public_root() / "hermes/profiles/assistant/skills/technic/x-draft-article/SKILL.md").is_file())
        self.assertTrue((public_root() / "hermes/profiles/assistant/skills/technic/zenn-dev/SKILL.md").is_file())

    def test_marketing_accepts_in_the_technics_execute(self):
        self.assertNotIn("qa-marketing", ENTRIES)
        marketing = " ".join((technic("marketing-commissioning") / "SKILL.md").read_text().split())
        execute = marketing.split("## Execute", 1)[1]
        for phrase in ("its acceptance is your own",
                       "a strategy here or a review in `review-content`",
                       "Approval of a proposal does not prove demand"):
            self.assertIn(phrase, execute)
        drafts = " ".join((technic("service-drafts") / "SKILL.md").read_text().split())
        for phrase in ("a saved draft is not a published post or a marketing success",
                       "observed, never inferred"):
            self.assertIn(phrase, drafts)
        # The package rule sits in the consent step, before the request it governs.
        consent = drafts.split("1. **Consent.**", 1)[1].split("2. **Save**", 1)[0]
        for phrase in ("passed your independent writing QA",
                       "the media, factual and legal evidence it needs",
                       "never a local rewrite",
                       "go to the user with the consent request, not dropped"):
            self.assertIn(phrase, consent)
        ops = " ".join((technic("service-drafts") / "references/publish-ops.md").read_text().split())
        verification = ops.split("## Verification", 1)[1].split("## Uncertainty and incidents", 1)[0]
        for phrase in ("Reopen the same object, by the private identity",
                       "every other attachment",
                       "confirm unpublished status from an actual status surface",
                       "a fresh `draft` read",
                       "sharing or preview link"):
            self.assertIn(phrase, verification)


if __name__ == "__main__":
    unittest.main()
