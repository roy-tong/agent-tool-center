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
        anchor_path = ROOT / anchor
        self.assertTrue(anchor_path.is_file())
        anchor_text = anchor_path.read_text(encoding="utf-8")
        self.assertIn("Blog、文章与公众号", anchor_text)
        self.assertIn("明确不影响", anchor_text)
        for author in ("王小波", "史铁生", "当年明月", "刘慈欣"):
            self.assertIn(author, anchor_text)
        for name in ("voice_profile", "writing_engine"):
            self.assertIn(anchor, manifest["modules"][name].get("references") or [])

    def test_work_and_daily_calibration_anchors_present(self):
        calibration = (ROOT / "references/voice-calibration.md").read_text(encoding="utf-8")
        business = (ROOT / "references/business-language.md").read_text(encoding="utf-8")
        for token in ("去 AI 味", "去技术味", "投资人", "用户视角", "未来可能性", "门禁"):
            self.assertIn(token, calibration)
        for token in ("用户 / 客户视角", "投资人视角", "未来可能性", "门禁"):
            self.assertIn(token, business)


if __name__ == "__main__":
    unittest.main()
