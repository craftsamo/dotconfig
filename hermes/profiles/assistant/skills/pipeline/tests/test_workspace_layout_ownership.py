"""The shared workspace layout is public and read explicitly."""

from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[1]
REPO = ROOT.parents[4]
LAYOUT = ROOT / "references" / "workspace-layout.md"


class WorkspaceLayoutOwnershipTest(unittest.TestCase):
    def test_shared_layout_reference_owns_map_and_drafts(self):
        text = LAYOUT.read_text(encoding="utf-8")
        for needle in ("## Map", "## Drafts", "Projects/<Group>/", "Personal/<Group>/",
                       ".agent/<YYYYMMDD>-<job>/", ".inbox/", ".registry/", "workspace_registry",
                       "workspace_drafts", "Promotion is the only way into canon", "`legacy`"):
            self.assertIn(needle, text)

    def test_an_inbox_file_is_delivered_from_where_it_was_saved(self):
        text = " ".join(LAYOUT.read_text(encoding="utf-8").split())
        self.assertIn("When the user asks for the file in this chat, deliver it from that path "
                      "as it is, on a bare `MEDIA:/abs/path` line.", text)

    def test_areas_come_from_the_machine_layout_not_the_text(self):
        """The default names stay readable, but the reference says how to learn this machine's
        areas and which of them are sensitive, and the kernel points there."""
        text = " ".join(LAYOUT.read_text(encoding="utf-8").split())
        for needle in ("## Areas", "`ws-layout`", "**projects** area", "**sensitive**",
                       "Treat every area marked sensitive the way this text treats `Personal/`",
                       "Never create, rename or move an area"):
            self.assertIn(needle, text)
        kernel = " ".join((ROOT / "SKILL.md").read_text(encoding="utf-8").split())
        self.assertIn("`ws-layout` shows this machine's", kernel)

    def test_layout_owns_the_sensitive_area_rule(self):
        text = " ".join(LAYOUT.read_text(encoding="utf-8").split())
        for needle in ("## Sensitive areas",
                       "never paste raw values, balances, account numbers, holdings "
                       "or personal identifiers into chat or logs",
                       "without an explicit, specific OK from the user",
                       "owning Group in that area (`Personal/<Group>/.agent/<YYYYMMDD>-<job>/`)",
                       "only when no single Group of that area owns the output",
                       "never invent an engine"):
            self.assertIn(needle, text)
        self.assertFalse((ROOT / "chat" / "references").exists())

    def test_kernel_requires_reading_the_reference_explicitly(self):
        text = (ROOT / "SKILL.md").read_text(encoding="utf-8")
        self.assertIn("read_file", text)
        self.assertIn("${HERMES_SKILL_DIR}/references/workspace-layout.md", text)
        self.assertNotIn("~/Workspaces/AGENTS.md", text)

    def test_file_disposition_refs_read_the_public_layout_explicitly(self):
        layout = "~/.hermes/profiles/assistant/skills/pipeline/references/workspace-layout.md"
        ref = ROOT.parent / "technic" / "account-operations" / "SKILL.md"
        text = " ".join(ref.read_text(encoding="utf-8").split())
        self.assertNotIn("~/Workspaces/AGENTS.md", text, ref.name)
        self.assertIn(layout, text, ref.name)
        self.assertIn("read_file", text, ref.name)

    def test_registry_users_read_the_plugin_skill_explicitly(self):
        call = 'skill_view(name="workspace-registry:manage")'
        refs = [LAYOUT,
                ROOT.parent / "technic" / "message-reply" / "SKILL.md",
                ROOT / "engineering" / "execute" / "references" / "github-ops.md"]
        for ref in refs:
            text = " ".join(ref.read_text(encoding="utf-8").split())
            self.assertIn(call, text, ref.name)

    def test_plugin_skill_owns_procedures_not_layout(self):
        path = REPO / "hermes/plugins/workspace/workspace-registry/skills/manage/SKILL.md"
        self.assertTrue(path.is_file())
        text = path.read_text(encoding="utf-8")
        self.assertTrue(text.startswith("---\nname: manage\n"))
        for action in ("whois", "group_create", "repo_set", "link_repo"):
            self.assertIn(action, text)
        for needle in ("inbound A2A", "entire list", "not its directory", "status=missing"):
            self.assertIn(needle, text)
        for header in ("## Map", "## Drafts"):
            self.assertNotIn(header, text)
        self.assertNotIn("wsreg", text)
        self.assertNotIn(".registry", text)

    def test_draft_users_read_the_plugin_skill_explicitly(self):
        call = 'skill_view(name="workspace-drafts:inventory")'
        for ref in (LAYOUT, ROOT / "SKILL.md"):
            text = " ".join(ref.read_text(encoding="utf-8").split())
            self.assertIn(call, text, ref.name)

    def test_drafts_plugin_skill_owns_procedures_not_layout(self):
        path = REPO / "hermes/plugins/workspace/workspace-drafts/skills/inventory/SKILL.md"
        self.assertTrue(path.is_file())
        text = path.read_text(encoding="utf-8")
        self.assertTrue(text.startswith("---\nname: inventory\n"))
        for needle in ("summary", "list", "inbox", "read-only", "metadata", "inbound A2A",
                       "truncated", "status=partial", "AND"):
            self.assertIn(needle, text)
        for header in ("## Map", "## Drafts"):
            self.assertNotIn(header, text)
        self.assertNotRegex(text, r"(?m)^```(?:sh|bash|zsh|shell)\b")

    def test_public_installer_seeds_nothing_private_dependent(self):
        text = (REPO / "install.sh").read_text(encoding="utf-8")
        self.assertNotIn("Workspaces/AGENTS", text)


if __name__ == "__main__":
    unittest.main()
