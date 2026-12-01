from __future__ import annotations

import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


class ModuleManifestTest(unittest.TestCase):
    def test_four_modules_have_independent_entries_versions_and_contracts(self):
        manifest = json.loads((ROOT / "manifest.json").read_text(encoding="utf-8"))
        self.assertEqual("my-voice.modules/1", manifest["schema"])
        self.assertRegex(manifest["version"], r"^\d+\.\d+\.\d+$")
        self.assertEqual({"voice_profile", "writing_engine", "creative_direction", "document_renderer"},
                         set(manifest["modules"]))
        for name, spec in manifest["modules"].items():
            with self.subTest(module=name):
                self.assertRegex(spec["version"], r"^\d+\.\d+\.\d+$")
                self.assertTrue(spec["inputs"])
                self.assertTrue(spec["outputs"])
                entry = ROOT / spec["entry"]
                self.assertTrue(entry.is_file())
                text = entry.read_text(encoding="utf-8")
                self.assertIn("name: my-voice-" + name.replace("_", "-"), text)
                self.assertNotIn("阅读根 SKILL", text)

    def test_module_entry_paths_stay_inside_modules(self):
        manifest = json.loads((ROOT / "manifest.json").read_text(encoding="utf-8"))
        for spec in manifest["modules"].values():
            path = (ROOT / spec["entry"]).resolve()
            self.assertIn((ROOT / "modules").resolve(), path.parents)


if __name__ == "__main__":
    unittest.main()
