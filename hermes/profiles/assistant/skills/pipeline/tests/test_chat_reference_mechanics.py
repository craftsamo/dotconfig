"""Chat references point at the plugin skills and restate none of their mechanics."""

import json
from pathlib import Path
import re
import unittest


ROOT = Path(__file__).resolve().parents[1]
HERMES = ROOT.parents[3]
REFERENCES = ROOT / "chat/references"
PINNED = json.loads((HERMES / "scripts/external-plugins.json").read_text())

MECHANICS = {
    "messaging.md": ("uncertain", ".unpacked", "JIDs", "4096"),
    "whatsapp.md": ("JIDs", "read receipts", ".unpacked", "uncertain"),
    "signal.md": ("uncertain", "look on the phone"),
    "telegram.md": ("4096", "sent_like_this", "duplicate: true", "`around`", ".unpacked"),
    "discord.md": ("15 minutes", ".unpacked", "uncertain", "Role changes are asked"),
    "x.md": ("rate_limited", "read_at", "reuses what is already there"),
    "google.md": ("newer_than", "age -d", "XLSX", "there is no default", "unauthenticated"),
    "youtube.md": ("always private", "search budget"),
    "git.md": ("never forces", "`conflicts`"),
    "cloudflare.md": ("CLOUDFLARE_API_TOKEN", "`audit`", "ISO 8601"),
    "stripe.md": ("minor units", "UNCERTAIN", "preview=true"),
}

MESSAGING = ("whatsapp.md", "signal.md", "telegram.md", "discord.md")

SHARED = ('suggest "once"', ".agent/<YYYYMMDD>-<job>/", "workspace-layout.md", "relay its next step")

SKILLS = {
    "whatsapp.md": "whatsapp-tools:",
    "signal.md": "signal-tools:",
    "telegram.md": "telegram-tools:",
    "discord.md": "discord-tools:",
    "x.md": "x-tools:",
    "google.md": "google-tools:",
    "youtube.md": "google-tools:youtube",
    "git.md": "git-tools:",
    "cloudflare.md": "cloudflare-tools:",
    "stripe.md": "stripe-access:",
}


def reference(name):
    return (REFERENCES / name).read_text()


class ChatReferenceMechanics(unittest.TestCase):
    def test_chat_references_keep_no_plugin_mechanics(self):
        for name, phrases in MECHANICS.items():
            text = reference(name)
            for phrase in phrases:
                with self.subTest(name, phrase=phrase):
                    self.assertNotIn(phrase, text)

    def test_account_leaves_load_their_private_technic(self):
        for name, technic in (("whatsapp.md", "whatsapp-accounts"), ("discord.md", "discord-accounts")):
            with self.subTest(name):
                self.assertIn(f'skill_view(name="{technic}")', reference(name))

    def test_every_plugin_skill_chat_names_exists(self):
        for path in (ROOT / "chat/SKILL.md", *sorted(REFERENCES.glob("*.md"))):
            text = path.read_text()
            named = set(re.findall(r"\b([a-z]+-tools):([a-z][a-z-]*)", text))
            named |= set(re.findall(r'skill_view\(name="([a-z-]+):([a-z-]+)"', text))
            for plugin, skill in sorted(named):
                with self.subTest(path.name, skill=f"{plugin}:{skill}"):
                    if plugin in PINNED:
                        self.assertIn(skill, PINNED[plugin]["skills"])
                    else:
                        found = list((HERMES / "plugins").glob(f"**/{plugin}/skills/{skill}/SKILL.md"))
                        self.assertTrue(found, f"{plugin}:{skill}")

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


if __name__ == "__main__":
    unittest.main()
