"""Tests for cross-platform skill mounting and SHA-256 drift verification."""
from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import sync_skills  # noqa: E402


class SkillSyncTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.base = Path(self.tmp.name)
        self.repo = self.base / "tool-center"
        (self.repo / "skills" / "alpha" / "refs").mkdir(parents=True)
        (self.repo / "skills" / "alpha" / "SKILL.md").write_text("# Alpha\n中文内容\n", encoding="utf-8")
        (self.repo / "skills" / "alpha" / "refs" / "note.txt").write_text("line one\n", encoding="utf-8")
        (self.repo / "skill-mounts.json").write_text(json.dumps({
            "format": "skill-mounts-v1",
            "skills": [{"name": "alpha", "source": "skills/alpha"}],
        }), encoding="utf-8")
        self.targets = self.base / "agent-skills"

    def tearDown(self):
        self.tmp.cleanup()

    def run_cli(self, *extra):
        proc = subprocess.run(
            [sys.executable, str(ROOT / "scripts" / "sync_skills.py"),
             "--repo-root", str(self.repo), "--target-dir", str(self.targets), *extra],
            capture_output=True, text=True,
        )
        return proc.returncode, proc.stdout, proc.stderr

    def test_copy_sync_receipt_and_check_detects_drift(self):
        rc, out, _ = self.run_cli("--mode", "copy")
        self.assertEqual(rc, 0, out)
        target = self.targets / "alpha"
        self.assertFalse(target.is_symlink())
        self.assertTrue((target / ".agent-tool-center-sync.json").is_file())
        rc, out, _ = self.run_cli("--check")
        self.assertEqual(rc, 0, out)

        (target / "refs" / "note.txt").write_text("tampered\n", encoding="utf-8")
        rc, out, _ = self.run_cli("--check")
        self.assertEqual(rc, 1, out)
        self.assertIn("changed_files:1", out)

    def test_hardlink_mode_links_inodes_and_check_passes(self):
        entries = sync_skills.load_manifest(self.repo)
        res = sync_skills.apply_entry(self.repo, entries[0], self.targets, mode="hardlink")
        self.assertEqual(res["mode"], "hardlink")
        src_ino = (self.repo / "skills" / "alpha" / "SKILL.md").stat().st_ino
        dst_ino = (self.targets / "alpha" / "SKILL.md").stat().st_ino
        self.assertEqual(src_ino, dst_ino)
        check = sync_skills.check_entry(self.repo, entries[0], self.targets)
        self.assertTrue(check["clean"], check)

    def test_auto_falls_back_to_copy_when_symlink_denied(self):
        entries = sync_skills.load_manifest(self.repo)
        with mock.patch("os.symlink", side_effect=OSError("privilege not held")):
            res = sync_skills.apply_entry(self.repo, entries[0], self.targets, mode="auto")
        self.assertEqual(res["mode"], "copy")
        target = self.targets / "alpha"
        self.assertTrue(target.is_dir() and not target.is_symlink())
        self.assertTrue((target / ".agent-tool-center-sync.json").is_file())
        self.assertEqual(self.run_cli("--check")[0], 0)

    def test_replacing_symlink_never_deletes_source_files(self):
        sentinel = self.base / "sentinel-skill"
        sentinel.mkdir()
        (sentinel / "SKILL.md").write_text("precious", encoding="utf-8")
        self.targets.mkdir()
        os.symlink(str(sentinel), str(self.targets / "alpha"), target_is_directory=True)

        rc, out, _ = self.run_cli("--mode", "copy")
        self.assertEqual(rc, 0, out)
        self.assertEqual((sentinel / "SKILL.md").read_text(encoding="utf-8"), "precious")
        self.assertFalse((self.targets / "alpha").is_symlink())

    def test_unmanaged_directory_protected_without_force(self):
        target = self.targets / "alpha"
        target.mkdir(parents=True)
        (target / "hand-edited.md").write_text("keep me", encoding="utf-8")
        rc, out, _ = self.run_cli("--mode", "copy")
        self.assertEqual(rc, 1, out)
        data = json.loads(out)
        self.assertEqual(data["status"], "FAIL")
        self.assertTrue((target / "hand-edited.md").is_file())

        rc, out, _ = self.run_cli("--mode", "copy", "--force")
        self.assertEqual(rc, 0, out)
        self.assertFalse((target / "hand-edited.md").exists())

    def test_verify_manifest_rejects_traversal_and_missing_skill_md(self):
        doc = {"format": "skill-mounts-v1", "skills": [{"name": "evil", "source": "../outside"}]}
        bad = self.repo / "bad.json"
        bad.write_text(json.dumps(doc), encoding="utf-8")
        proc = subprocess.run(
            [sys.executable, str(ROOT / "scripts" / "sync_skills.py"),
             "--repo-root", str(self.repo), "--manifest", str(bad), "--verify-manifest"],
            capture_output=True, text=True,
        )
        self.assertEqual(proc.returncode, 2)

    def test_real_repo_manifest_is_valid_and_mounts_readonly_checkable(self):
        proc = subprocess.run(
            [sys.executable, str(ROOT / "scripts" / "sync_skills.py"), "--verify-manifest"],
            capture_output=True, text=True,
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)


if __name__ == "__main__":
    unittest.main()
