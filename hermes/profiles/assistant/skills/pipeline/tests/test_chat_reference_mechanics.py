"""Chat references point at the plugin skills and restate none of their mechanics."""

from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[1]
REFERENCES = ROOT / "chat/references"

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


class ChatReferenceMechanics(unittest.TestCase):
    def test_chat_references_keep_no_plugin_mechanics(self):
        for name, phrases in MECHANICS.items():
            text = (REFERENCES / name).read_text()
            for phrase in phrases:
                with self.subTest(name, phrase=phrase):
                    self.assertNotIn(phrase, text)

    def test_private_accounts_are_named_by_technic_only(self):
        for name, technic in (("whatsapp.md", "whatsapp-accounts"), ("discord.md", "discord-accounts")):
            with self.subTest(name):
                self.assertIn(f'skill_view(name="{technic}")', (REFERENCES / name).read_text())

    def test_chat_references_still_name_the_plugin_skills(self):
        for name, prefix in SKILLS.items():
            with self.subTest(name):
                self.assertIn(prefix, (REFERENCES / name).read_text())

    def test_messaging_references_share_one_leaf(self):
        shared = (REFERENCES / "messaging.md").read_text()
        for phrase in SHARED:
            with self.subTest("messaging.md", phrase=phrase):
                self.assertIn(phrase, shared)
        for name in MESSAGING:
            text = (REFERENCES / name).read_text()
            with self.subTest(name):
                self.assertIn("`messaging.md`", text)
            for phrase in SHARED:
                with self.subTest(name, phrase=phrase):
                    self.assertNotIn(phrase, text)


if __name__ == "__main__":
    unittest.main()
