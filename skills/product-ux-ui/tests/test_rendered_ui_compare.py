#!/usr/bin/env python3
from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent.parent / "scripts" / "product_ui_audit.py"
sys.path.insert(0, str(SCRIPT.parent))
import rendered_ui_compare as compare_mod  # noqa: E402


def element(key="control:button:id:save", kind="control", name="保存修改", x=10, y=20, width=100, height=40):
    return {"key": key, "kind": kind, "tag": "button", "role": None, "name": name, "rect": {"x": x, "y": y, "width": width, "height": height}}


def report(findings=None, elements=None, metrics=None):
    return {
        "schema": compare_mod.SCHEMA,
        "url": "file:///product.html",
        "viewport": {"width": 1280, "height": 800},
        "findings": findings or [],
        "snapshot": {
            "metrics": metrics or {"text_chars_per_100k_px": 100, "text_blocks_per_viewport": 10, "controls_per_viewport": 5},
            "elements": [element()] if elements is None else elements,
        },
    }


def finding(check="control_name", severity="error", target="button#save"):
    return {"rule_id": "A11Y", "check_id": check, "severity": severity, "target": target, "message": check, "suggestion": "修复"}


def run_cli(*args):
    result = subprocess.run([sys.executable, str(SCRIPT), *args], capture_output=True, text=True)
    return result.returncode, json.loads(result.stdout) if result.stdout.strip() else {}


class RenderedUiCompareTests(unittest.TestCase):
    def test_identical_reports_have_no_regression(self):
        result = compare_mod.compare(report(), report())
        self.assertEqual(result["comparison_verdict"], "PASS")
        self.assertEqual(result["verdict"], "UNPROVEN")
        self.assertEqual(result["counts"]["new_error"], 0)
        self.assertEqual(result["layout_changes"], [])

    def test_control_geometry_and_density_changes_are_review_candidates(self):
        old = report(metrics={"text_chars_per_100k_px": 100, "text_blocks_per_viewport": 10, "controls_per_viewport": 5})
        new = report(
            elements=[element(x=50, y=60, width=80, height=30)],
            metrics={"text_chars_per_100k_px": 150, "text_blocks_per_viewport": 10, "controls_per_viewport": 5},
        )
        result = compare_mod.compare(old, new)
        self.assertEqual(result["layout_changes"][0]["change"], "moved_and_resized")
        self.assertEqual(result["layout_changes"][0]["distance_px"], 56.6)
        self.assertEqual(result["density"]["text_chars_per_100k_px"]["percent_change"], 50.0)
        self.assertEqual({item["check_id"] for item in result["findings"]}, {"control_moved", "density_shift"})
        self.assertEqual(result["comparison_verdict"], "PASS_WITH_GAP")

    def test_removed_control_is_reported_but_added_region_is_not_an_error(self):
        old = report(elements=[element(), element(key="region:main:id:main", kind="region", name=None)])
        new = report(elements=[element(key="region:main:id:main", kind="region", name=None), element(key="control:button:id:new", name="新操作")])
        result = compare_mod.compare(old, new)
        self.assertEqual(result["counts"]["removed_elements"], 1)
        self.assertEqual(result["counts"]["added_elements"], 1)
        self.assertEqual(result["findings"][0]["check_id"], "removed_control")
        self.assertEqual(result["counts"]["new_error"], 0)

    def test_new_and_escalated_errors_fail_and_reverse_passes(self):
        old = report(findings=[finding(severity="warning")])
        new = report(findings=[finding(severity="error"), finding(check="input_label", target="input#email")])
        result = compare_mod.compare(old, new)
        self.assertEqual(result["counts"]["new_error"], 2)
        self.assertEqual(result["counts"]["escalated"], 1)
        self.assertEqual(result["comparison_verdict"], "FAIL")
        reverse = compare_mod.compare(new, old)
        self.assertEqual(reverse["counts"]["new_error"], 0)
        self.assertEqual(reverse["counts"]["resolved"], 1)

    def test_duplicate_findings_match_by_occurrence_not_array_position(self):
        old = report(findings=[finding(severity="warning"), finding(severity="warning")])
        new = report(findings=[finding(severity="error"), finding(severity="warning")])
        result = compare_mod.compare(old, new)
        self.assertEqual(result["counts"]["new_error"], 1)
        self.assertEqual(result["counts"]["persisting"], 2)

    def test_viewport_mismatch_and_legacy_reports_are_execution_errors(self):
        old = report()
        new = report()
        new["viewport"]["width"] = 390
        with self.assertRaisesRegex(ValueError, "viewport width differs"):
            compare_mod.compare(old, new)
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "legacy.json"
            legacy = report()
            del legacy["snapshot"]
            path.write_text(json.dumps(legacy), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "recapture"):
                compare_mod.load_report(path)

    def test_truncated_snapshot_is_not_a_valid_comparison(self):
        old = report()
        new = report()
        new["snapshot"]["truncated"] = True
        with self.assertRaisesRegex(ValueError, "truncated"):
            compare_mod.compare(old, new)

    def test_cli_exit_codes_and_invalid_threshold(self):
        with tempfile.TemporaryDirectory() as tmp:
            old_path = Path(tmp) / "old.json"
            new_path = Path(tmp) / "new.json"
            old_path.write_text(json.dumps(report()), encoding="utf-8")
            new_path.write_text(json.dumps(report(findings=[finding()])), encoding="utf-8")
            code, result = run_cli("render-diff", str(old_path), str(new_path))
            self.assertEqual(code, 2)
            self.assertEqual(result["schema"], compare_mod.REPORT_SCHEMA)
            self.assertEqual(run_cli("render-diff", str(new_path), str(old_path))[0], 0)
            self.assertEqual(run_cli("render-diff", str(old_path), str(old_path), "--move-threshold", "-1"), (1, {}))


if __name__ == "__main__":
    unittest.main()
