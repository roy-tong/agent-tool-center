#!/usr/bin/env python3
from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "scripts" / "product_ui_audit.py"
sys.path.insert(0, str(SCRIPT.parent))
import design_preferences as prefs  # noqa: E402


def run_cli(*args):
    result = subprocess.run([sys.executable, str(SCRIPT), *args], capture_output=True, text=True)
    return result.returncode, json.loads(result.stdout) if result.stdout.strip() else {}, result.stderr


def decision_args(store, statement="高密度来自一致行高，不缩小点击区。", scenario="桌面订单列表"):
    return (
        "--key", "compact-order-rows",
        "--statement", statement,
        "--scenario", scenario,
        "--exception", "触控设备使用至少 44px 的舒适目标。",
        "--evidence", "订单列表改版走查 2026-12-28",
        "--confirmed-by", "test-user",
        "--confirmed-at", "2026-12-28T10:00:00Z",
        "--platform", "web",
        "--component", "order-table",
        "--store", str(store),
    )


class DesignPreferenceTests(unittest.TestCase):
    def test_missing_store_lists_defaults_without_creating_a_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            store = Path(tmp) / "missing.jsonl"
            code, result, _ = run_cli("preferences", "list", "--store", str(store))
            self.assertEqual(code, 0)
            self.assertEqual(result["counts"], {"default": 10, "active": 0, "retracted": 0, "decisions": 0})
            self.assertFalse(store.exists())

    def test_repeated_confirmation_accumulates_without_duplicating_rule(self):
        with tempfile.TemporaryDirectory() as tmp:
            store = Path(tmp) / "decisions.jsonl"
            for _ in range(2):
                code, result, error = run_cli("preferences", "record", *decision_args(store))
                self.assertEqual(code, 0, error)
            self.assertEqual(result["counts"]["active"], 1)
            self.assertEqual(result["counts"]["decisions"], 2)
            preference = result["personal_preferences"][0]
            self.assertEqual(preference["confirmation_count"], 2)
            self.assertEqual(preference["scenario"], "桌面订单列表")
            self.assertIn("44px", preference["exceptions"][0])
            self.assertEqual(len(store.read_text(encoding="utf-8").splitlines()), 2)

    def test_changed_content_requires_revise_and_history_is_preserved(self):
        with tempfile.TemporaryDirectory() as tmp:
            store = Path(tmp) / "decisions.jsonl"
            self.assertEqual(run_cli("preferences", "record", *decision_args(store))[0], 0)
            changed = decision_args(store, statement="桌面订单行固定 48px。")
            code, _, error = run_cli("preferences", "record", *changed)
            self.assertEqual(code, 1)
            self.assertIn("use revise", error)
            code, result, error = run_cli("preferences", "revise", *changed)
            self.assertEqual(code, 0, error)
            self.assertEqual(result["personal_preferences"][0]["revision"], 2)
            self.assertEqual(result["personal_preferences"][0]["confirmation_count"], 1)
            self.assertEqual(result["counts"]["decisions"], 2)

    def test_retract_keeps_audit_trail_and_removes_active_rule(self):
        with tempfile.TemporaryDirectory() as tmp:
            store = Path(tmp) / "decisions.jsonl"
            run_cli("preferences", "record", *decision_args(store))
            code, result, error = run_cli(
                "preferences", "retract", "compact-order-rows",
                "--reason", "移动端订单列表需要不同密度。",
                "--confirmed-by", "test-user", "--confirmed-at", "2026-12-28T11:00:00Z",
                "--store", str(store),
            )
            self.assertEqual(code, 0, error)
            self.assertEqual(result["counts"]["active"], 0)
            self.assertEqual(result["counts"]["retracted"], 1)
            self.assertEqual(result["retracted"][0]["retraction_reason"], "移动端订单列表需要不同密度。")
            self.assertEqual(run_cli("preferences", "retract", "compact-order-rows", "--reason", "再次", "--confirmed-by", "test-user", "--store", str(store))[0], 1)

    def test_explicit_scenario_exception_evidence_and_time_are_required(self):
        base = {
            "schema": prefs.DECISION_SCHEMA,
            "key": "valid-key", "statement": "规则", "scenario": "场景", "exceptions": ["例外"],
            "evidence": "走查记录", "confirmed_by": "tester", "confirmed_at": "2026-12-28T10:00:00Z",
            "status": "active", "revision": 1,
        }
        for field in ("scenario", "exceptions", "evidence", "confirmed_at"):
            candidate = dict(base)
            candidate[field] = [] if field == "exceptions" else ""
            with self.subTest(field=field), self.assertRaises(ValueError):
                prefs.validate_record(candidate)

    def test_builtin_defaults_match_skill_r01_r10(self):
        skill = (ROOT / "SKILL.md").read_text(encoding="utf-8")
        defaults = prefs.load_defaults()
        self.assertEqual([item["key"] for item in defaults], ["R%02d" % index for index in range(1, 11)])
        for item in defaults:
            self.assertIn(item["statement"], skill)
            self.assertTrue(item["scenario"])
            self.assertTrue(item["exceptions"])


if __name__ == "__main__":
    unittest.main()
