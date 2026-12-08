"""The accounts technic holds what the Assistant adds around a tool call, and none of the
tools' mechanics; every plugin skill the Chat entry names exists."""

import json
from pathlib import Path
import re
import unittest


ROOT = Path(__file__).resolve().parents[1]
HERMES = ROOT.parents[3]
REFERENCES = ROOT / "chat/references"
TECHNIC = HERMES / "profiles/assistant/skills/technic/account-operations/SKILL.md"
# The technics Chat's inline work is done by, which name plugin skills too.
PROCEDURES = tuple(TECHNIC.parents[1] / name / "SKILL.md" for name in ("cron-jobs", "message-reply"))
PINNED = json.loads((HERMES / "scripts/external-plugins.json").read_text())

# A plugin skill is found through the skill index. The technic names one only
# where it opens a route beside a service's tools, so the count stays small.
EXCEPTION_SKILLS = 3

# Mechanics of the plugin skills. The Chat references were cleared of them before they gave
# way to the technic, which must not take them back.
MOVED = ("newer_than", "age -d", "XLSX", "there is no default", "unauthenticated",
         "always private", "search budget", "uncertain", ".unpacked", "JIDs", "4096",
         "read receipts", "look on the phone", "sent_like_this", "duplicate: true",
         "`around`", "15 minutes", "Role changes are asked", "rate_limited", "read_at",
         "reuses what is already there", "CLOUDFLARE_API_TOKEN", "`audit`", "ISO 8601",
         "minor units", "UNCERTAIN", "preview=true", "note-block", "20 MB",
         "never forces", "`conflicts`")


def plugin_skills(text):
    named = set(re.findall(r"\b([a-z]+-tools):([a-z][a-z-]*)", text))
    named |= set(re.findall(r"`([a-z0-9]+(?:-[a-z0-9]+)+):([a-z][a-z-]*)`", text))
    return named | set(re.findall(r'skill_view\(name="([a-z-]+):([a-z-]+)"', text))


def shipped(plugin, skill):
    if plugin in PINNED:
        return skill in PINNED[plugin]["skills"]
    return bool(list((HERMES / "plugins").glob(f"**/{plugin}/skills/{skill}/SKILL.md")))


class ChatPluginSkillNames(unittest.TestCase):
    def test_every_plugin_skill_chat_names_exists(self):
        for path in (ROOT / "chat/SKILL.md", *PROCEDURES):
            for plugin, skill in sorted(plugin_skills(path.read_text())):
                with self.subTest(path.parent.name, skill=f"{plugin}:{skill}"):
                    self.assertTrue(shipped(plugin, skill), f"{plugin}:{skill}")


class AccountOperations(unittest.TestCase):
    """The technic holds what the Assistant adds around a tool call, not the tool's skill."""

    def setUp(self):
        self.text = TECHNIC.read_text()

    def test_the_kernel_requires_it_before_an_account_tool(self):
        self.assertIn('skill_view(name="account-operations")', (ROOT / "SKILL.md").read_text())

    def test_it_restates_no_plugin_mechanics(self):
        for phrase in sorted(MOVED):
            with self.subTest(phrase=phrase):
                self.assertNotIn(phrase, self.text)

    def test_it_is_no_index_of_plugin_skills(self):
        named = set(re.findall(r"\b([a-z0-9]+(?:-[a-z0-9]+)+):([a-z][a-z-]*)", self.text))
        self.assertLessEqual(len(named), EXCEPTION_SKILLS, sorted(named))
        for plugin, skill in sorted(named):
            with self.subTest(skill=f"{plugin}:{skill}"):
                self.assertTrue(shipped(plugin, skill), f"{plugin}:{skill}")

    def test_it_holds_the_rules_no_plugin_skill_could_know(self):
        text = " ".join(self.text.split())
        for phrase in ('skill_view(name="whatsapp-accounts")', "are not your bots",
                       "their own test server and its test channels", "ask; never pick one",
                       "never promise the user a fresh card",
                       "only what it cannot reach, such as the text of an unpublished draft",
                       'suggest answering "once"',
                       "send through one of their messaging accounts",
                       "never after a refusal", ".agent/<YYYYMMDD>-<job>/", "workspace-layout.md",
                       'skill_view(name="screen-listen:listen")',
                       "For the user's own posts and mentions, pass",
                       "takes effect only once the gateway has restarted",
                       "is opened only when the user asks",
                       "Marketer reads X, note, Substack, Stripe, YouTube and Cloudflare itself",
                       'skill_view(name="x-draft-post")', 'skill_view(name="x-draft-article")',
                       "`x_search`, a search of its own beside the X tools",
                       'Before any change there, load `skill_view(name="github")`',
                       'skill_view(name="github-tracking")', "`git pull --ff-only`",
                       "removed only once its work has landed",
                       "for a job's record and for a single item asked for in Chat alike"):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, text)

    def test_it_owns_the_project_tooling_rule(self):
        text = " ".join(self.text.split())
        for phrase in ("## A project's own tooling",
                       "Never replay a script's steps one by one through the",
                       "run its dry run first when it has one",
                       "Hermes' own configuration is never such a project"):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, text)
        chat = " ".join((ROOT / "chat/SKILL.md").read_text().split())
        self.assertIn('skill_view(name="account-operations")`, "A project\'s own tooling"', chat)

    def test_a_service_it_covers_keeps_no_chat_reference(self):
        chat = (ROOT / "chat/SKILL.md").read_text()
        for name in ("google.md", "youtube.md", "messaging.md", "whatsapp.md", "signal.md",
                     "telegram.md", "discord.md", "x.md", "note.md", "substack.md",
                     "stripe.md", "cloudflare.md", "web3.md", "github.md", "git.md"):
            with self.subTest(name):
                self.assertFalse((REFERENCES / name).exists())
                self.assertNotIn(f"references/{name}", chat)
        self.assertIn('skill_view(name="account-operations")', chat)


if __name__ == "__main__":
    unittest.main()
