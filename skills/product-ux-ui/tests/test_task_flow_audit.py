#!/usr/bin/env python3
from __future__ import annotations

import copy
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent.parent / "scripts" / "product_ui_audit.py"
sys.path.insert(0, str(SCRIPT.parent))
import task_flow_audit as flow_mod  # noqa: E402


def make_flow(steps):
    return {
        "schema": flow_mod.SCHEMA,
        "task": {"id": "create", "actor": "运营", "goal": "创建项目", "completion_signal": "新项目出现在列表"},
        "steps": steps,
    }


def valid_flow():
    return make_flow([
        {"id": "enter", "action": "填写名称", "kind": "input", "inputs": [{"key": "name", "label": "项目名称"}]},
        {"id": "submit", "action": "创建项目", "kind": "submit", "feedback": "已创建项目", "completion_observed": True, "repeat_submission": "prevented"},
    ])


def run_cli(*args):
    result = subprocess.run([sys.executable, str(SCRIPT), *args], capture_output=True, text=True)
    return result.returncode, json.loads(result.stdout) if result.stdout.strip() else {}


class TaskFlowAuditTests(unittest.TestCase):
    def test_complete_flow_reports_metrics_without_overclaiming_acceptance(self):
        result = flow_mod.audit_flow(valid_flow())
        self.assertEqual(result["flow_verdict"], "PASS")
        self.assertEqual(result["verdict"], "UNPROVEN")
        self.assertEqual(result["findings"], [])
        self.assertEqual(result["metrics"]["observed_steps"], 2)
        self.assertEqual(result["metrics"]["unique_input_fields"], 1)
        self.assertTrue(result["metrics"]["completion_observed"])

    def test_repeated_input_and_step_threshold_are_review_findings(self):
        steps = [
            {"id": "s%d" % index, "action": "步骤 %d" % index, "kind": "input", "inputs": ["email" if index < 3 else "field%d" % index]}
            for index in range(8)
        ]
        steps.append({"id": "done", "action": "完成", "completion_observed": True})
        result = flow_mod.audit_flow(make_flow(steps))
        checks = {item["check_id"]: item for item in result["findings"]}
        self.assertEqual(checks["step_count"]["severity"], "warning")
        self.assertEqual(checks["repeated_input"]["evidence"]["steps"], ["s0", "s1", "s2"])
        self.assertEqual(result["metrics"]["repeated_input_fields"], 1)
        self.assertEqual(result["metrics"]["observed_steps"], 9)

    def test_back_failure_duplicate_and_destructive_risks_fail(self):
        result = flow_mod.audit_flow(make_flow([
            {"id": "back", "action": "返回修改", "kind": "back", "back_cost": 2, "preserves_input": False},
            {"id": "error", "action": "保存失败", "kind": "error", "preserves_input": False, "recovery": {"retry": False, "undo": False, "alternative": False}},
            {"id": "submit", "action": "创建订单", "kind": "submit", "feedback": "已创建", "repeat_submission": "allowed"},
            {"id": "delete", "action": "永久删除", "kind": "confirm", "destructive": True, "reversible": False, "confirmation": {"present": True, "object": "订单", "consequence": ""}},
        ]))
        checks = {item["check_id"]: item for item in result["findings"]}
        self.assertEqual(checks["back_loses_input"]["severity"], "error")
        self.assertEqual(checks["error_loses_input"]["severity"], "error")
        self.assertEqual(checks["failure_recovery"]["severity"], "error")
        self.assertEqual(checks["duplicate_submission"]["severity"], "error")
        self.assertEqual(checks["unsafe_destructive_action"]["priority"], "P0")
        self.assertEqual(result["verdict"], "FAIL")
        self.assertEqual(result["metrics"]["back_cost_total"], 2)

    def test_reversible_destructive_action_prefers_undo_not_extra_confirmation(self):
        flow = valid_flow()
        flow["steps"].append({"id": "delete", "action": "删除草稿", "destructive": True, "reversible": True, "recovery": {"undo": False}})
        result = flow_mod.audit_flow(flow)
        self.assertEqual([item["check_id"] for item in result["findings"]], ["missing_undo"])
        self.assertEqual(result["verdict"], "UNPROVEN")

    def test_unobserved_states_are_unchecked_not_passed(self):
        flow = valid_flow()
        flow["steps"][0]["observed"] = False
        flow["steps"][1]["completion_observed"] = False
        flow["steps"][1]["repeat_submission"] = "UNCHECKED"
        result = flow_mod.audit_flow(flow)
        self.assertEqual(result["verdict"], "UNPROVEN")
        self.assertEqual(result["counts"]["unchecked"], 3)
        self.assertTrue(all(item["status"] == "UNCHECKED" for item in result["findings"]))

    def test_cli_template_and_invalid_input(self):
        code, template = run_cli("flow", "--template")
        self.assertEqual(code, 0)
        self.assertEqual(template["schema"], flow_mod.SCHEMA)
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "flow.json"
            path.write_text(json.dumps({"schema": flow_mod.SCHEMA, "task": {}, "steps": []}), encoding="utf-8")
            self.assertEqual(run_cli("flow", str(path)), (1, {}))
            flow = valid_flow()
            path.write_text(json.dumps(flow), encoding="utf-8")
            code, result = run_cli("flow", str(path))
            self.assertEqual(code, 0)
            self.assertEqual(result["schema"], flow_mod.REPORT_SCHEMA)

    def test_load_rejects_duplicate_step_ids_and_bad_back_cost(self):
        flow = valid_flow()
        duplicate = copy.deepcopy(flow)
        duplicate["steps"].append(duplicate["steps"][0])
        for candidate in (duplicate, make_flow([{"id": "back", "action": "返回", "back_cost": -1}])):
            with tempfile.TemporaryDirectory() as tmp:
                path = Path(tmp) / "bad.json"
                path.write_text(json.dumps(candidate), encoding="utf-8")
                with self.assertRaises(ValueError):
                    flow_mod.load_flow(path)


if __name__ == "__main__":
    unittest.main()
