"""Chat references point at the plugin skills and restate none of their mechanics."""

import json
from pathlib import Path
import re
import unittest


ROOT = Path(__file__).resolve().parents[1]
HERMES = ROOT.parents[3]
REFERENCES = ROOT / "chat/references"
TECHNIC = HERMES / "profiles/assistant/skills/technic/account-operations/SKILL.md"
PINNED = json.loads((HERMES / "scripts/external-plugins.json").read_text())

# A plugin skill is found through the skill index. The technic names one only
# where it opens a route beside a service's tools, so the count stays small.
EXCEPTION_SKILLS = 3

MECHANICS = {
    "messaging.md": ("uncertain", ".unpacked", "JIDs", "4096"),
    "whatsapp.md": ("JIDs", "read receipts", ".unpacked", "uncertain"),
    "signal.md": ("uncertain", "look on the phone"),
    "telegram.md": ("4096", "sent_like_this", "duplicate: true", "`around`", ".unpacked"),
    "discord.md": ("15 minutes", ".unpacked", "uncertain", "Role changes are asked"),
    "x.md": ("rate_limited", "read_at", "reuses what is already there"),
    "git.md": ("never forces", "`conflicts`"),
    "cloudflare.md": ("CLOUDFLARE_API_TOKEN", "`audit`", "ISO 8601"),
    "stripe.md": ("minor units", "UNCERTAIN", "preview=true"),
}

# Mechanics of the services whose reference gave way to the technic.
MOVED = ("newer_than", "age -d", "XLSX", "there is no default", "unauthenticated",
         "always private", "search budget")

MESSAGING = ("whatsapp.md", "signal.md", "telegram.md", "discord.md")

SHARED = ('suggest "once"', ".agent/<YYYYMMDD>-<job>/", "workspace-layout.md", "relay its next step")

SKILLS = {
    "whatsapp.md": "whatsapp-tools:",
    "signal.md": "signal-tools:",
    "telegram.md": "telegram-tools:",
    "discord.md": "discord-tools:",
    "x.md": "x-tools:",
    "git.md": "git-tools:",
    "cloudflare.md": "cloudflare-tools:",
    "stripe.md": "stripe-access:",
}


def reference(name):
    return (REFERENCES / name).read_text()


def plugin_skills(text):
    named = set(re.findall(r"\b([a-z]+-tools):([a-z][a-z-]*)", text))
    return named | set(re.findall(r'skill_view\(name="([a-z-]+):([a-z-]+)"', text))


def shipped(plugin, skill):
    if plugin in PINNED:
        return skill in PINNED[plugin]["skills"]
    return bool(list((HERMES / "plugins").glob(f"**/{plugin}/skills/{skill}/SKILL.md")))


class ChatReferenceMechanics(unittest.TestCase):
    def test_chat_references_keep_no_plugin_mechanics(self):
        for name, phrases in MECHANICS.items():
            text = reference(name)
            for phrase in phrases:
                with self.subTest(name, phrase=phrase):
                    self.assertNotIn(phrase, text)

    def test_whatsapp_loads_its_accounts_technic(self):
        self.assertIn('skill_view(name="whatsapp-accounts")', reference("whatsapp.md"))

    def test_every_plugin_skill_chat_names_exists(self):
        for path in (ROOT / "chat/SKILL.md", *sorted(REFERENCES.glob("*.md"))):
            for plugin, skill in sorted(plugin_skills(path.read_text())):
                with self.subTest(path.name, skill=f"{plugin}:{skill}"):
                    self.assertTrue(shipped(plugin, skill), f"{plugin}:{skill}")

    def test_chat_references_still_name_the_plugin_skills(self):
        for name, prefix in SKILLS.items():
            with self.subTest(name):
                self.assertIn(prefix, reference(name))

    def test_messaging_references_share_one_leaf(self):
        shared = reference("messaging.md")
        for phrase in SHARED:
            with self.subTest("messaging.md", phrase=phrase):
                self.assertIn(phrase, shared)
        for name in MESSAGING:
            text = reference(name)
            with self.subTest(name):
                self.assertIn("`messaging.md`", text)
            for phrase in SHARED:
                with self.subTest(name, phrase=phrase):
                    self.assertNotIn(phrase, text)


class AccountOperations(unittest.TestCase):
    """The technic holds what the Assistant adds around a tool call, not the tool's skill."""

    def setUp(self):
        self.text = TECHNIC.read_text()

    def test_the_kernel_requires_it_before_an_account_tool(self):
        self.assertIn('skill_view(name="account-operations")', (ROOT / "SKILL.md").read_text())

    def test_it_restates_no_plugin_mechanics(self):
        for phrase in sorted({phrase for phrases in (*MECHANICS.values(), MOVED) for phrase in phrases}):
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
                       "no write whose plugin skill says it asks every time",
                       'suggest answering "once"',
                       "send through one of their messaging accounts",
                       "never after a refusal", ".agent/<YYYYMMDD>-<job>/", "workspace-layout.md",
                       'skill_view(name="screen-listen:listen")'):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, text)

    def test_a_service_it_covers_keeps_no_chat_reference(self):
        chat = (ROOT / "chat/SKILL.md").read_text()
        for name in ("google.md", "youtube.md"):
            with self.subTest(name):
                self.assertFalse((REFERENCES / name).exists())
                self.assertNotIn(f"references/{name}", chat)
        self.assertIn('skill_view(name="account-operations")', chat)


if __name__ == "__main__":
    unittest.main()
