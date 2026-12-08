import importlib.util
import json
from pathlib import Path
import re
import unittest
from urllib.parse import unquote


ROOT = Path(__file__).resolve().parents[1]
PLUGIN = ROOT / "plugins/pdftoaudio-study-guide"


class StudyPackageTests(unittest.TestCase):
    def test_companion_is_discoverable_by_both_hosts(self):
        for catalog in (".agents/plugins/marketplace.json", ".claude-plugin/marketplace.json"):
            with self.subTest(catalog=catalog):
                entries = json.loads((ROOT / catalog).read_text())["plugins"]
                names = [entry["name"] for entry in entries]
                self.assertIn("pdftoaudio-podcast", names)
                self.assertIn("pdftoaudio-study-guide", names)
                self.assertEqual(len(names), len(set(names)))

    def test_packaged_references_are_present_and_contained(self):
        skills = list(PLUGIN.glob("skills/*/SKILL.md"))
        self.assertTrue(skills, "study skills must ship with the companion plugin")
        for doc in PLUGIN.rglob("*.md"):
            for target in re.findall(r"\[[^\]]+\]\(([^)]+)\)", doc.read_text()):
                if "://" in target or target.startswith("#"):
                    continue
                resolved = (doc.parent / unquote(target.split("#")[0])).resolve()
                with self.subTest(doc=doc, target=target):
                    self.assertTrue(resolved.is_relative_to(PLUGIN.resolve()))
                    self.assertTrue(resolved.is_file(), "missing packaged reference")

    def test_shipped_marketplace_is_consistent(self):
        spec = importlib.util.spec_from_file_location("shipped_validate", ROOT / "validate.py")
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        self.assertEqual(module.validate(ROOT), [])


if __name__ == "__main__":
    unittest.main()
