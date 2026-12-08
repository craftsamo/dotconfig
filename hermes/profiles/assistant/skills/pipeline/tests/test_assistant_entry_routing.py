"""Assert real entry documents and dependencies, not runtime routing behavior."""

from pathlib import Path
import re
import unittest

import hermes_yaml as yaml

from _entries import ENTRIES, entry_dir
from _pair import private_config


ROOT = Path(__file__).resolve().parents[1]
# What the operating contract says of a mode that has no entry to recover through.
CHAT_ROUTING = ("select the mode. Chat has no entry: the `assistant-pipeline` kernel's `<Chat>` "
                "section is all of it.",
                "the kernel is `~/.hermes/profiles/assistant/skills/pipeline/SKILL.md`")


class AssistantEntryRoutingTest(unittest.TestCase):
    def document(self, name):
        text = (ROOT / entry_dir(name) / "SKILL.md").read_text(encoding="utf-8")
        self.assertTrue(text.startswith("---\n"), name)
        _, frontmatter, body = text.split("---\n", 2)
        blocks = re.findall(r"<ReadBeforeWork>(.*?)</ReadBeforeWork>", body, re.S)
        self.assertEqual(len(blocks), 1, name)
        return yaml.safe_load(frontmatter), body, " ".join(blocks[0].split())

    def test_every_entry_has_actual_discovery_metadata(self):
        self.assertEqual({p.parent.relative_to(ROOT).as_posix()
                          for p in list(ROOT.glob("*/SKILL.md")) + list(ROOT.glob("*/*/SKILL.md"))},
                         {entry_dir(name) for name in ENTRIES})
        prefixes = set()
        for name, (mode, capability) in ENTRIES.items():
            with self.subTest(entry=name):
                metadata, _, _ = self.document(name)
                self.assertEqual(metadata["name"], name)
                self.assertEqual(metadata["version"],
                                 "2.0.0" if name == "execute-creative"
                                 or name.endswith("-engineering") else "1.0.0")
                self.assertEqual(metadata["author"], "CraftSamo")
                self.assertEqual(metadata["license"], "MIT")
                self.assertEqual(metadata["metadata"]["hermes"]["category"], "pipeline")
                self.assertEqual(metadata["metadata"]["hermes"]["tags"],
                                 [mode, capability])
                description = metadata["description"]
                self.assertIsInstance(description, str)
                phase = "QA" if mode == "quality-assurance" else mode.capitalize()
                expected = f"{phase} {capability}: "
                self.assertTrue(description.startswith(expected), description)
                self.assertGreater(len(description), len(expected))
                self.assertLessEqual(len(description), 1024)
                self.assertNotIn(description[:60], prefixes)
                prefixes.add(description[:60])

    def test_every_entry_depends_on_the_kernel_alone(self):
        for name in ENTRIES:
            with self.subTest(entry=name):
                _, _, contract = self.document(name)
                self.assertIn("When the kernel body is missing, load:", contract)
                self.assertNotIn("common mode procedure", contract)
                self.assertEqual(re.findall(r"skill_view\([^)]*\)", contract),
                                 ['skill_view(name="assistant-pipeline")'])

    def test_creative_inspiration_is_visible_before_reading_the_body(self):
        metadata, _, _ = self.document("plan-creative")
        prefix = metadata["description"][:57]
        self.assertIn("media intent", prefix)
        self.assertIn("inspiration comparisons", prefix)

    def test_writing_scripts_are_visible_before_reading_the_body(self):
        metadata, _, _ = self.document("plan-writing")
        prefix = metadata["description"][:57]
        self.assertIn("scripts", prefix)
        self.assertIn("storyboards", prefix)

    def test_reuse_requires_current_full_body_not_a_summary(self):
        for name in ENTRIES:
            with self.subTest(entry=name):
                _, _, contract = self.document(name)
                self.assertIn("Reuse full-body instructions only while present in the current context, "
                              "not a past load or summary.", contract)
                self.assertIn("Re-evaluate the entry when the request, mode or domain changes, "
                              "including within a turn.", contract)
                self.assertIn("These dependencies also apply to direct entry.", contract)
                self.assertIn("Loading does not restart an approved plan or expand a grant.", contract)

    def test_missing_instructions_recover_or_stop_never_infer_a_pass(self):
        for name in ENTRIES:
            with self.subTest(entry=name):
                _, _, contract = self.document(name)
                fallback = "`${HERMES_SKILL_DIR}/../../SKILL.md`"
                self.assertIn("If a tool returns unchanged while the earlier body is unavailable, "
                              "use read_file on " + fallback + ".", contract)
                self.assertIn("Recover this entry and its own references from ${HERMES_SKILL_DIR} likewise.",
                              contract)
                self.assertIn("Follow next_offset until the whole required document is available; "
                              "do not invent alternate paths or ranges to evade dedup.", contract)
                self.assertIn("If the required instructions remain missing, stop the affected action "
                              "and report it, never infer a pass.", contract)

    def test_entries_reference_shared_bodies_without_copying_them(self):
        kernel = (ROOT / "SKILL.md").read_text(encoding="utf-8")
        sections = {}
        for tag in ("Chat", "Plan", "Execute", "QualityAssurance"):
            found = re.search(rf"^<{tag}>\n(.*?)^</{tag}>$", kernel, re.S | re.M)
            self.assertIsNotNone(found, tag)
            sections[tag] = " ".join(found.group(1).split())
            self.assertTrue(sections[tag], tag)
        for name in ENTRIES:
            for tag, shared in sections.items():
                with self.subTest(entry=name, section=tag):
                    for path in (ROOT / entry_dir(name)).rglob("*.md"):
                        self.assertNotIn(shared, " ".join(path.read_text(encoding="utf-8").split()), path)

    def test_the_kernel_holds_chat_whole(self):
        """Chat has no entry: the kernel sorts the request itself, and names a
        plugin skill for no service (the skill index lists them)."""
        kernel = (ROOT / "SKILL.md").read_text(encoding="utf-8")
        found = re.search(r"^<Chat>\n(.*?)^</Chat>$", kernel, re.S | re.M)
        self.assertIsNotNone(found)
        chat = " ".join(found.group(1).split())
        for needle in ("no specialist session is dispatched from it",
                       "An in-turn `delegate_task` lookup is not a dispatch",
                       "`session_search` with no arguments", "Never pass `profile`",
                       'skill_view(name="message-reply")', 'skill_view(name="cron-jobs")',
                       "`references/execute/lookups.md`",
                       'skill_view(name="account-operations")`, "A project\'s own tooling"',
                       "**Code.**", "**A job's record on GitHub.**", "**A Substack release.**",
                       "Promote by what the work is, not by how long it takes",
                       'skill_view(name="video-inspection")',
                       "Your own work stays in Chat however many turns or tool calls it takes"):
            with self.subTest(needle=needle):
                self.assertIn(needle, chat)
        named = re.findall(r'skill_view\(name="[a-z0-9-]+:[a-z-]+"\)|\b[a-z0-9]+-(?:tools|access):[a-z<]', chat)
        self.assertEqual(named, [])
        self.assertFalse((ROOT / "chat").exists())
        selection = " ".join(kernel.split())
        self.assertIn("select the mode. Chat has no entry", selection)
        self.assertIn("In every other mode, select the relevant entry", selection)

    def operating_contract_routes_chat(self, config):
        prompt = " ".join(config.read_text(encoding="utf-8").split())
        for needle in CHAT_ROUTING:
            with self.subTest(needle=needle):
                self.assertIn(needle, prompt)
        self.assertNotIn("chat-assistant", prompt)

    def test_the_operating_contract_routes_chat_to_the_kernel(self):
        self.operating_contract_routes_chat(ROOT.parents[1] / "config.example.yaml")

    def test_the_private_contract_routes_chat_the_same(self):
        self.operating_contract_routes_chat(private_config())  # skipped without the paired checkout

    def test_no_document_names_a_retired_mode_index(self):
        for mode in ("plan", "execute", "quality-assurance"):
            index = f"references/{mode}/index.md"
            self.assertFalse((ROOT / index).exists(), index)
            for path in ROOT.rglob("*.md"):
                with self.subTest(index=index, path=path.relative_to(ROOT).as_posix()):
                    self.assertNotIn(index, path.read_text(encoding="utf-8"))

    def test_tests_do_not_introduce_discoverable_skills(self):
        self.assertEqual(list((ROOT / "tests").rglob("SKILL.md")), [])


if __name__ == "__main__":
    unittest.main()
