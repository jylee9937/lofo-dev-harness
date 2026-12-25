"""Tests for the human-facing docs. Run: python3 -m unittest discover -s tests"""
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
KOREAN = [ROOT / "README.md", ROOT / "docs" / "workflow.md", ROOT / "hooks" / "README.md",
          *sorted((ROOT / "skills").glob("*/README.md"))]


def english(path):
    return path.with_name(path.stem + ".en.md")


class Docs(unittest.TestCase):
    def test_every_doc_has_both_languages(self):
        for path in KOREAN:
            with self.subTest(path=path.relative_to(ROOT)):
                self.assertTrue(english(path).is_file())
                count = [len(re.findall(r"^#+ ", p.read_text(encoding="utf-8"), re.M)) for p in (path, english(path))]
                self.assertEqual(count[0], count[1], "the two languages have different sections")

    def test_relative_links_exist(self):
        for path in KOREAN + [english(p) for p in KOREAN]:
            for link in re.findall(r"\]\(([^)\s]+)\)", path.read_text(encoding="utf-8")):
                if re.match(r"https?:|#", link):
                    continue
                with self.subTest(path=path.relative_to(ROOT), link=link):
                    self.assertTrue((path.parent / link.split("#")[0]).exists())

    def test_readme_lists_every_skill(self):
        for path in (ROOT / "README.md", ROOT / "README.en.md"):
            text = path.read_text(encoding="utf-8")
            for skill in (ROOT / "skills").glob("*/SKILL.md"):
                self.assertIn(f"[`{skill.parent.name}`](skills/{skill.parent.name}/", text)


if __name__ == "__main__":
    unittest.main()
