"""Assert real entry documents and dependencies, not runtime routing behavior."""

import os
import re
import unittest

import hermes_yaml as yaml

from _entries import (
    ENTRIES, ENTRY_DIRS, ENTRY_ROOT, KERNEL, SKILLS, WORKFLOW_DIRS, entry, entry_docs, kernel_docs,
    kernel_fallback, owned_dirs, technic, workflow,
)
from _pair import private_config


# What the operating contract says of a mode that has no entry to recover through.
CHAT_ROUTING = ("select the mode. Chat has no entry: the `assistant-pipeline` kernel's `<Chat>` "
                "section is all of it.",
                "the kernel is `~/.hermes/profiles/assistant/skills/pipeline/SKILL.md`")
# What the operating contract says of a workflow that serves a deliverable, of writing no
# workflow covers (the Assistant writes it itself) and of where a Writer job's acceptance lives.
WORKFLOW_ROUTING = ("Where the index lists a workflow for the deliverable's destination and format",
                    "an entry or workflow names its own canonical fallback",
                    "the workflow that owns the deliverable",
                    "Writing has no entries: a writing deliverable no workflow covers is yours to write in your "
                    "own turn, per the `writer-commissioning` technic.",
                    "the `writer-commissioning` technic "
                    "`~/.hermes/profiles/assistant/skills/technic/writer-commissioning/SKILL.md`, and an entry or "
                    "workflow names its own canonical fallback",
                    "for a Writer job's prose or script, the `writer-commissioning` technic's acceptance "
                    "references")
# The entry's or the workflow's own words in its ReadBeforeWork block.
RE_EVALUATE = {"entry": "Re-evaluate the entry when the request, mode or domain changes, including within a turn.",
               "workflow": "Re-evaluate the workflow when the request, mode or deliverable changes, "
                           "including within a turn."}
RECOVER = {"entry": "Recover this entry and its own references from ${HERMES_SKILL_DIR} likewise.",
           "workflow": "Recover this workflow and its own references from ${HERMES_SKILL_DIR} likewise."}
SKILLS_WITH_KIND = (*((name, "entry") for name in ENTRIES), *((name, "workflow") for name in WORKFLOW_DIRS))
# The technic each domain's workflows load, by the domain their path starts with.
COMMISSIONING_TECHNICS = {"writing": "writer-commissioning", "research": "research-commissioning"}
ARTICLE_COMMISSIONING_CALL = 'skill_view(name="article-commissioning")'
# The workflows that load the article technic beside the writing one.
ARTICLE_WORKFLOWS = ("x-article", "note-article", "zenn-article", "substack-article")


def skill_dir(name):
    """The directory of an entry or a workflow."""
    return workflow(name) if name in WORKFLOW_DIRS else entry(name)


def skill_docs(name):
    """Every Markdown file under an entry or a workflow."""
    return sorted(skill_dir(name).rglob("*.md"))


class AssistantEntryRoutingTest(unittest.TestCase):
    def document(self, name):
        text = (skill_dir(name) / "SKILL.md").read_text(encoding="utf-8")
        self.assertTrue(text.startswith("---\n"), name)
        _, frontmatter, body = text.split("---\n", 2)
        blocks = re.findall(r"<ReadBeforeWork>(.*?)</ReadBeforeWork>", body, re.S)
        self.assertEqual(len(blocks), 1, name)
        return yaml.safe_load(frontmatter), body, " ".join(blocks[0].split())

    def test_every_entry_has_actual_discovery_metadata(self):
        self.assertEqual({p.parent.relative_to(ENTRY_ROOT).as_posix()
                          for directory in owned_dirs()
                          for p in directory.rglob("SKILL.md")
                          if p != KERNEL / "SKILL.md" and not p.is_relative_to(KERNEL / "tests")},
                         {*ENTRY_DIRS.values(), *WORKFLOW_DIRS.values()})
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

    def test_every_workflow_has_actual_discovery_metadata(self):
        prefixes = {self.document(name)[0]["description"][:60] for name in ENTRIES}
        for name, rel in WORKFLOW_DIRS.items():
            with self.subTest(workflow=name):
                domain, destination, output_format = rel.split("/")
                self.assertEqual(name, f"{destination}-{output_format}")
                metadata, _, _ = self.document(name)
                self.assertEqual(metadata["name"], name)
                self.assertEqual(metadata["version"], "1.0.0")
                self.assertEqual(metadata["author"], "CraftSamo")
                self.assertEqual(metadata["license"], "MIT")
                self.assertEqual(metadata["metadata"]["hermes"]["category"], "pipeline")
                self.assertEqual(metadata["metadata"]["hermes"]["tags"],
                                 [destination, output_format, domain])
                description = metadata["description"]
                self.assertIsInstance(description, str)
                expected = f"{destination} {output_format}"
                self.assertTrue(description.lower().startswith(expected), description)
                self.assertGreater(len(description), len(expected))
                self.assertLessEqual(len(description), 1024)
                self.assertNotIn(description[:60], prefixes)
                prefixes.add(description[:60])

    def test_every_workflow_loads_the_commissioning_technic_from_its_own_path(self):
        for name, rel in WORKFLOW_DIRS.items():
            with self.subTest(workflow=name):
                technic_name = COMMISSIONING_TECHNICS[rel.split("/")[0]]
                call = f'skill_view(name="{technic_name}")'
                _, body, contract = self.document(name)
                self.assertNotIn(call, contract)
                flat = " ".join(body.split())
                self.assertEqual(flat.count(call), 1)
                relative = re.search(r"\(its file is `\$\{HERMES_SKILL_DIR\}/([^`]+)`\)", flat)
                self.assertIsNotNone(relative, name)
                self.assertEqual(os.path.normpath(workflow(name) / relative[1]),
                                 str(technic(technic_name) / "SKILL.md"))
        commissioning = " ".join((technic("writer-commissioning") / "SKILL.md").read_text(encoding="utf-8").split())
        self.assertIn("stay with the workflow that loads it.", commissioning)
        self.assertIn("The workflow that loaded this technic is the type's workflow, which adds the type's "
                      "decisions, receipt and handoff; for a deliverable no Writer workflow serves, the "
                      "procedure is the section \"When no Writer workflow serves the deliverable\" below.",
                      commissioning)
        self.assertNotIn("type leaf", commissioning)
        self.assertNotIn("entry or workflow", commissioning)

    def test_article_workflows_load_the_article_technic_from_its_own_path(self):
        technic_skill = technic("article-commissioning") / "SKILL.md"
        naming = []
        for name in WORKFLOW_DIRS:
            _, body, contract = self.document(name)
            flat = " ".join(body.split())
            if "article-commissioning" not in flat:
                continue
            naming.append(name)
            with self.subTest(workflow=name):
                self.assertNotIn(ARTICLE_COMMISSIONING_CALL, contract)
                self.assertEqual(flat.count(ARTICLE_COMMISSIONING_CALL), 1)
                after = flat.split(ARTICLE_COMMISSIONING_CALL, 1)[1]
                relative = re.match(r".*?\(its file is `\$\{HERMES_SKILL_DIR\}/([^`]+)`\)", after)
                self.assertIsNotNone(relative, name)
                self.assertEqual(os.path.normpath(workflow(name) / relative[1]), str(technic_skill))
        self.assertEqual(sorted(naming), sorted(ARTICLE_WORKFLOWS))

    def test_every_entry_and_workflow_depends_on_the_kernel_alone(self):
        for name, kind in SKILLS_WITH_KIND:
            with self.subTest(**{kind: name}):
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
        text = (technic("writer-commissioning") / "SKILL.md").read_text(encoding="utf-8")
        metadata = yaml.safe_load(text.split("---\n", 2)[1])
        prefix = metadata["description"][:57].lower()
        for writer_type in ("article", "document", "message", "post", "script"):
            self.assertIn(writer_type, prefix)
        # Copy has no Writer workflow: the index must not promise it before the body is read.
        self.assertNotIn("copy", prefix)

    def test_reuse_requires_current_full_body_not_a_summary(self):
        for name, kind in SKILLS_WITH_KIND:
            with self.subTest(**{kind: name}):
                _, _, contract = self.document(name)
                self.assertIn("Reuse full-body instructions only while present in the current context, "
                              "not a past load or summary.", contract)
                self.assertIn(RE_EVALUATE[kind], contract)
                self.assertIn("These dependencies also apply to direct entry.", contract)
                self.assertIn("Loading does not restart an approved plan or expand a grant.", contract)

    def test_missing_instructions_recover_or_stop_never_infer_a_pass(self):
        for name, kind in SKILLS_WITH_KIND:
            with self.subTest(**{kind: name}):
                _, _, contract = self.document(name)
                fallback = "`${HERMES_SKILL_DIR}/" + kernel_fallback(name) + "`"
                self.assertIn("If a tool returns unchanged while the earlier body is unavailable, "
                              "use read_file on " + fallback + ".", contract)
                self.assertIn(RECOVER[kind], contract)
                self.assertIn("Follow next_offset until the whole required document is available; "
                              "do not invent alternate paths or ranges to evade dedup.", contract)
                self.assertIn("If the required instructions remain missing, stop the affected action "
                              "and report it, never infer a pass.", contract)

    def test_entries_reference_shared_bodies_without_copying_them(self):
        kernel = (KERNEL / "SKILL.md").read_text(encoding="utf-8")
        sections = {}
        for tag in ("Chat", "Plan", "Execute", "QualityAssurance"):
            found = re.search(rf"^<{tag}>\n(.*?)^</{tag}>$", kernel, re.S | re.M)
            self.assertIsNotNone(found, tag)
            sections[tag] = " ".join(found.group(1).split())
            self.assertTrue(sections[tag], tag)
        for name in (*ENTRIES, *WORKFLOW_DIRS):
            for tag, shared in sections.items():
                with self.subTest(skill=name, section=tag):
                    for path in skill_docs(name):
                        self.assertNotIn(shared, " ".join(path.read_text(encoding="utf-8").split()), path)

    def test_the_kernel_holds_chat_whole(self):
        """Chat has no entry: the kernel sorts the request itself, and names a
        plugin skill for no service (the skill index lists them)."""
        kernel = (KERNEL / "SKILL.md").read_text(encoding="utf-8")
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
        self.assertFalse((KERNEL / "chat").exists())
        selection = " ".join(kernel.split())
        self.assertIn("select the mode. Chat has no entry", selection)
        self.assertIn("In every other mode, select the relevant entry", selection)
        for needle in ("select that workflow instead",
                       "a workflow `../<domain>/<destination>/<format>/SKILL.md`",
                       "load the workflow that owns the deliverable"):
            with self.subTest(needle=needle):
                self.assertIn(needle, selection)

    def operating_contract_routes_chat(self, config):
        prompt = " ".join(config.read_text(encoding="utf-8").split())
        for needle in (*CHAT_ROUTING, *WORKFLOW_ROUTING):
            with self.subTest(needle=needle):
                self.assertIn(needle, prompt)
        self.assertNotIn("chat-assistant", prompt)

    def test_the_operating_contract_routes_chat_to_the_kernel(self):
        self.operating_contract_routes_chat(SKILLS.parent / "config.example.yaml")

    def test_the_private_contract_routes_chat_the_same(self):
        self.operating_contract_routes_chat(private_config())  # skipped without the paired checkout

    def test_no_document_names_a_retired_mode_index(self):
        docs = kernel_docs() + entry_docs() + [path for name in WORKFLOW_DIRS for path in skill_docs(name)]
        # Every entry's and workflow's SKILL.md is scanned, so a missing or moved one cannot pass silently.
        self.assertEqual(sorted(p for p in docs if p.name == "SKILL.md"),
                         sorted([KERNEL / "SKILL.md",
                                 *(skill_dir(name) / "SKILL.md" for name in (*ENTRIES, *WORKFLOW_DIRS))]))
        for mode in ("plan", "execute", "quality-assurance"):
            index = f"references/{mode}/index.md"
            self.assertFalse((KERNEL / index).exists(), index)
            for path in docs:
                with self.subTest(index=index, path=path.relative_to(SKILLS).as_posix()):
                    self.assertNotIn(index, path.read_text(encoding="utf-8"))

    def test_tests_do_not_introduce_discoverable_skills(self):
        self.assertEqual(list((KERNEL / "tests").rglob("SKILL.md")), [])


if __name__ == "__main__":
    unittest.main()
