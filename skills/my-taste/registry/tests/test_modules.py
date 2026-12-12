from __future__ import annotations

import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


class ModuleManifestTest(unittest.TestCase):
    def test_taste_manifest_declares_only_visual_and_design_modules(self):
        for filename in ("manifest.json", "taste-manifest.json"):
            with self.subTest(manifest=filename):
                manifest = json.loads((ROOT / filename).read_text(encoding="utf-8"))
                self.assertEqual("my-taste.modules/1", manifest["schema"])
                self.assertRegex(manifest["version"], r"^\d+\.\d+\.\d+$")
                self.assertEqual({"creative_direction", "document_renderer"},
                                 set(manifest["modules"]))
                for name, spec in manifest["modules"].items():
                    self.assertRegex(spec["version"], r"^\d+\.\d+\.\d+$")
                    self.assertTrue(spec["inputs"])
                    self.assertTrue(spec["outputs"])
                    entry = ROOT / spec["entry"]
                    self.assertTrue(entry.is_file())
                    text = entry.read_text(encoding="utf-8")
                    self.assertIn("name: my-taste-" + name.replace("_", "-"), text)
                    self.assertNotIn("阅读根 SKILL", text)
                    for ref in spec.get("references") or []:
                        self.assertTrue((ROOT / ref).is_file(), f"missing reference {ref}")

    def test_module_entry_paths_stay_inside_modules(self):
        manifest = json.loads((ROOT / "manifest.json").read_text(encoding="utf-8"))
        for spec in manifest["modules"].values():
            path = (ROOT / spec["entry"]).resolve()
            self.assertIn((ROOT / "modules").resolve(), path.parents)


if __name__ == "__main__":
    unittest.main()
