"""The technics the pipeline reaches by name exist under that name."""

from pathlib import Path
import unittest

import hermes_yaml as yaml


ROOT = Path(__file__).resolve().parents[1]
TECHNIC = ROOT.parent / "technic"
# Technic name -> the pipeline documents that call it.
CALLERS = {
    "cron-jobs": ("SKILL.md", "chat/SKILL.md"),
    "message-reply": ("chat/SKILL.md", "writing/plan/references/message.md"),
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
                                  (ROOT / caller).read_text(encoding="utf-8"), caller)


if __name__ == "__main__":
    unittest.main()
