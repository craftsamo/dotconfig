"""The technics the pipeline reaches by name exist under that name."""

import unittest

import hermes_yaml as yaml

from _entries import KERNEL, SKILLS, technic, workflow


TECHNIC = SKILLS / "technic"
# Technic name -> the pipeline documents that call it.
CALLERS = {
    "cron-jobs": (KERNEL / "SKILL.md",),
    "message-reply": (KERNEL / "SKILL.md", technic("writer-commissioning") / "SKILL.md",
                      workflow("chat-message") / "SKILL.md", workflow("mail-message") / "SKILL.md"),
    "gmail-draft": (workflow("mail-message") / "SKILL.md",),
}


class NamedProceduresTest(unittest.TestCase):
    def test_each_technic_declares_the_name_its_callers_use(self):
        for name, callers in CALLERS.items():
            with self.subTest(technic=name):
                text = (TECHNIC / name / "SKILL.md").read_text(encoding="utf-8")
                _, frontmatter, _ = text.split("---\n", 2)
                self.assertEqual(yaml.safe_load(frontmatter)["name"], name)
                for caller in callers:
                    self.assertIn(f'skill_view(name="{name}")',
                                  caller.read_text(encoding="utf-8"), caller)


if __name__ == "__main__":
    unittest.main()
