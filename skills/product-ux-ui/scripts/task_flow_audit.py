#!/usr/bin/env python3
"""Deterministic task-flow review for product-ux-ui."""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

SCHEMA = "product-ux-ui.task-flow/1"
REPORT_SCHEMA = "product-ux-ui.task-flow-audit/1"
UNCHECKED = "UNCHECKED"


def norm(value):
    return " ".join(str(value or "").split()).strip()


def template():
    return {
        "schema": SCHEMA,
        "task": {
            "id": "replace-with-task-id",
            "actor": "谁在使用",
            "goal": "要完成什么",
            "completion_signal": "什么可见结果代表完成",
        },
        "steps": [
            {
                "id": "enter",
                "action": "填写必要信息",
                "kind": "input",
                "inputs": [{"key": "field_key", "label": "字段名"}],
                "observed": True,
            },
            {
                "id": "submit",
                "action": "提交并得到结果",
                "kind": "submit",
                "feedback": "替换为实际看到的反馈",
                "completion_observed": False,
                "repeat_submission": UNCHECKED,
                "observed": True,
            },
        ],
    }


def load_flow(path):
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(data, dict) or data.get("schema") != SCHEMA:
        raise ValueError("expected " + SCHEMA)
    task = data.get("task")
    if not isinstance(task, dict):
        raise ValueError("task must be an object")
    for key in ("id", "actor", "goal", "completion_signal"):
        if not norm(task.get(key)):
            raise ValueError("task.%s is required" % key)
    steps = data.get("steps")
    if not isinstance(steps, list) or not steps:
        raise ValueError("steps must be a non-empty array")
    ids = set()
    for index, step in enumerate(steps):
        if not isinstance(step, dict):
            raise ValueError("steps[%d] must be an object" % index)
        for key in ("id", "action"):
            if not norm(step.get(key)):
                raise ValueError("steps[%d].%s is required" % (index, key))
        if step["id"] in ids:
            raise ValueError("duplicate step id: " + step["id"])
        ids.add(step["id"])
        inputs = step.get("inputs", [])
        if not isinstance(inputs, list):
            raise ValueError("steps[%d].inputs must be an array" % index)
        for item in inputs:
            if not isinstance(item, (str, dict)) or (isinstance(item, dict) and not norm(item.get("key"))):
                raise ValueError("each input needs a stable key")
        if not isinstance(step.get("observed", True), bool):
            raise ValueError("steps[%d].observed must be true or false" % index)
        if "back_cost" in step and (not isinstance(step["back_cost"], int) or isinstance(step["back_cost"], bool) or step["back_cost"] < 0):
            raise ValueError("steps[%d].back_cost must be a non-negative integer" % index)
    return data


def input_key(item):
    if isinstance(item, str):
        key = norm(item)
        if not key:
            raise ValueError("each input needs a stable key")
        return key, key
    return norm(item["key"]), norm(item.get("label")) or norm(item["key"])


def tri_state(value):
    if value is True or value is False:
        return value
    if norm(value).upper() == UNCHECKED:
        return UNCHECKED
    return UNCHECKED


def audit_flow(flow, max_steps=7):
    if not isinstance(max_steps, int) or isinstance(max_steps, bool) or max_steps < 1:
        raise ValueError("max_steps must be a positive integer")
    findings = []
    fingerprints = Counter()

    def add(check_id, severity, priority, step_id, message, suggestion, evidence=None, unchecked=False):
        base = "|".join((check_id, norm(step_id), norm(evidence)))
        fingerprints[base] += 1
        findings.append({
            "rule_id": "FLOW",
            "check_id": check_id,
            "severity": severity,
            "priority": priority,
            "step_id": step_id or None,
            "message": message,
            "suggestion": suggestion,
            "evidence": evidence,
            "status": UNCHECKED if unchecked else "OBSERVED",
            "id": check_id + ":" + hashlib.sha256((base + "|" + str(fingerprints[base])).encode("utf-8")).hexdigest()[:16],
        })

    steps = flow["steps"]
    observed = [s for s in steps if s.get("observed", True)]
    for step in steps:
        if not step.get("observed", True):
            add("step_unchecked", "warning", "P2", step["id"], "该步骤只有计划或静态描述，尚未实际走查。", "执行该步骤并记录真实反馈、输入保留和返回行为。", step["action"], True)

    if len(observed) > max_steps:
        add(
            "step_count", "warning", "P2", None,
            "主任务实测 %d 步，超过默认复核线 %d 步。" % (len(observed), max_steps),
            "逐步骤检查能否合并、自动带出或延后低频信息；该数值是复核线，不是通用上限。",
            {"observed_steps": len(observed), "review_threshold": max_steps},
        )

    field_steps = defaultdict(list)
    field_labels = {}
    for step in observed:
        seen_in_step = set()
        for item in step.get("inputs", []):
            key, label = input_key(item)
            field_labels[key] = label
            if key not in seen_in_step:
                field_steps[key].append(step["id"])
                seen_in_step.add(key)
    repeated = {key: ids for key, ids in field_steps.items() if len(ids) > 1}
    for key, ids in repeated.items():
        add(
            "repeated_input", "warning", "P1", ids[-1],
            "字段「%s」在 %d 个步骤中重复输入。" % (field_labels[key], len(ids)),
            "自动带出已确认内容；只有信息变化或安全确有需要时才要求重输。",
            {"field_key": key, "steps": ids},
        )

    back_cost_total = 0
    for step in observed:
        kind = norm(step.get("kind")).lower() or "action"
        if kind == "back" or "back_cost" in step:
            cost = step.get("back_cost", 1 if kind == "back" else 0)
            back_cost_total += cost
            if cost > 1:
                add("back_cost", "warning", "P1", step["id"], "返回需要 %d 步，回改成本偏高。" % cost,
                    "保留上下文并提供直接回到待改步骤的入口，修正后能回到原进度。", {"back_cost": cost})
            preserved = tri_state(step.get("preserves_input", UNCHECKED))
            if preserved is False:
                add("back_loses_input", "error", "P1", step["id"], "返回后已输入内容丢失。", "保留已填内容，只有用户明确重置时才清空。")
            elif preserved == UNCHECKED:
                add("back_input_unchecked", "warning", "P2", step["id"], "返回后是否保留输入尚未实测。", "输入可识别测试内容，返回后逐字段复核。", unchecked=True)

        is_error = kind == "error" or step.get("error") is True
        if is_error:
            preserved = tri_state(step.get("preserves_input", UNCHECKED))
            if preserved is False:
                add("error_loses_input", "error", "P1", step["id"], "失败后已输入内容丢失。", "失败时保留输入，焦点到首个错误并提供原位重试。")
            elif preserved == UNCHECKED:
                add("error_input_unchecked", "warning", "P2", step["id"], "失败后的输入保留尚未实测。", "制造一次真实或受控失败，核对已填内容。", unchecked=True)
            recovery = step.get("recovery") if isinstance(step.get("recovery"), dict) else {}
            paths = [recovery.get(key) is True for key in ("retry", "undo", "alternative")]
            if not any(paths):
                unchecked_recovery = any(tri_state(recovery.get(key, UNCHECKED)) == UNCHECKED for key in ("retry", "undo", "alternative"))
                add("failure_recovery", "warning" if unchecked_recovery else "error", "P1", step["id"],
                    "失败状态没有已确认的恢复路径。" if unchecked_recovery else "失败状态没有重试、撤销或替代路径。",
                    "提供保留上下文的重试；不可重试时给撤销或明确替代路径。", unchecked=unchecked_recovery)

        if kind == "submit":
            if not norm(step.get("feedback")):
                add("missing_feedback", "warning", "P1", step["id"], "提交后未记录明确结果反馈。", "说明哪个动作完成、结果在哪里、下一步是什么；失败时给恢复方法。")
            repeat = norm(step.get("repeat_submission", UNCHECKED)).upper()
            if step.get("side_effects", True) and repeat == "ALLOWED":
                add("duplicate_submission", "error", "P1", step["id"], "重复提交会产生重复业务动作。", "请求开始后禁用重复提交，并由服务端保证幂等。")
            elif step.get("side_effects", True) and repeat == UNCHECKED:
                add("duplicate_submission_unchecked", "warning", "P2", step["id"], "重复提交是否被阻止尚未实测。", "连续触发两次，核对按钮状态与业务记录数量。", unchecked=True)

        if step.get("destructive") is True:
            recovery = step.get("recovery") if isinstance(step.get("recovery"), dict) else {}
            reversible = step.get("reversible") is True
            if reversible and recovery.get("undo") is not True:
                add("missing_undo", "warning", "P1", step["id"], "可撤销的危险操作没有明确撤销入口。", "优先提供撤销，并用反馈说明撤销时限与结果。")
            if not reversible:
                confirmation = step.get("confirmation") if isinstance(step.get("confirmation"), dict) else {}
                complete = confirmation.get("present") is True and norm(confirmation.get("object")) and norm(confirmation.get("consequence"))
                if not complete:
                    add("unsafe_destructive_action", "error", "P0", step["id"], "不可撤销操作没有说清对象与后果的一次确认。", "确认中写清具体对象和不可逆后果，按钮使用明确动作。")

    completed = any(step.get("completion_observed") is True for step in observed)
    if not completed:
        add("completion_unchecked", "warning", "P1", None, "尚未观察到任务完成信号：%s。" % flow["task"]["completion_signal"],
            "走到真实完成态并记录可见结果；计划中的完成不算实测。", unchecked=True)

    errors = sum(item["severity"] == "error" for item in findings)
    warnings = sum(item["severity"] == "warning" for item in findings)
    unchecked = sum(item["status"] == UNCHECKED for item in findings)
    flow_verdict = "FAIL" if errors else ("PASS_WITH_GAP" if findings else "PASS")
    return {
        "schema": REPORT_SCHEMA,
        "task": flow["task"],
        "verdict": "FAIL" if errors else "UNPROVEN",
        "flow_verdict": flow_verdict,
        "counts": {"error": errors, "warning": warnings, "unchecked": unchecked},
        "metrics": {
            "observed_steps": len(observed),
            "planned_or_unchecked_steps": len(steps) - len(observed),
            "unique_input_fields": len(field_steps),
            "repeated_input_fields": len(repeated),
            "back_steps": sum(norm(s.get("kind")).lower() == "back" for s in observed),
            "back_cost_total": back_cost_total,
            "completion_observed": completed,
        },
        "findings": findings,
        "manual_checks": [
            {"check_id": "keyboard_flow", "status": UNCHECKED, "instruction": "仅用键盘完成同一任务并记录阻断点。"},
            {"check_id": "named_acceptance", "status": UNCHECKED, "instruction": "由具名用户或负责人确认任务可接受。"},
        ],
        "boundary": "Audits recorded task-flow observations only. Unobserved states and human acceptance remain UNPROVEN.",
    }


def main(argv=None):
    parser = argparse.ArgumentParser(prog="product_ui_audit.py flow")
    parser.add_argument("report", nargs="?", help=SCHEMA + " JSON")
    parser.add_argument("--template", action="store_true", help="Print an input template")
    parser.add_argument("--max-steps", type=int, default=7, help="Step-count review threshold, not a universal limit")
    args = parser.parse_args(argv)
    if args.template:
        print(json.dumps(template(), ensure_ascii=False, indent=2))
        return 0
    if not args.report:
        parser.error("report is required unless --template is used")
    try:
        result = audit_flow(load_flow(args.report), max_steps=args.max_steps)
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        print("task_flow_audit: " + str(exc), file=sys.stderr)
        return 1
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 2 if result["counts"]["error"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
