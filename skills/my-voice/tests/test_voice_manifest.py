from __future__ import annotations

import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class VoiceManifestTest(unittest.TestCase):
    def test_voice_manifest_declares_only_language_and_writing_modules(self):
        manifest = json.loads((ROOT / "manifest.json").read_text(encoding="utf-8"))
        self.assertEqual("my-voice.modules/1", manifest["schema"])
        self.assertRegex(manifest["version"], r"^\d+\.\d+\.\d+$")
        self.assertEqual({"voice_profile", "writing_engine"}, set(manifest["modules"]))
        for name, spec in manifest["modules"].items():
            with self.subTest(module=name):
                self.assertRegex(spec["version"], r"^\d+\.\d+\.\d+$")
                self.assertTrue(spec["inputs"])
                self.assertTrue(spec["outputs"])
                entry = ROOT / spec["entry"]
                self.assertTrue(entry.is_file())
                text = entry.read_text(encoding="utf-8")
                self.assertIn("name: my-voice-" + name.replace("_", "-"), text)
                for ref in spec.get("references") or []:
                    self.assertTrue((ROOT / ref).is_file(), f"missing reference {ref}")

    def test_voice_module_paths_stay_inside_modules_dir(self):
        manifest = json.loads((ROOT / "manifest.json").read_text(encoding="utf-8"))
        for spec in manifest["modules"].values():
            path = (ROOT / spec["entry"]).resolve()
            self.assertIn((ROOT / "modules").resolve(), path.parents)

    def test_essay_style_anchor_is_declared_and_present(self):
        manifest = json.loads((ROOT / "manifest.json").read_text(encoding="utf-8"))
        anchor = "references/essay-style-anchor.md"
        self.assertTrue((ROOT / anchor).is_file())
        for name in ("voice_profile", "writing_engine"):
            self.assertIn(anchor, manifest["modules"][name].get("references") or [])


if __name__ == "__main__":
    unittest.main()
