#!/usr/bin/env python3
"""Compare product-ux-ui rendered reports, findings, geometry and density."""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import sys
from collections import Counter
from pathlib import Path

SCHEMA = "product-ux-ui.rendered-audit/1"
REPORT_SCHEMA = "product-ux-ui.rendered-diff/1"
DENSITY_METRICS = ("text_chars_per_100k_px", "text_blocks_per_viewport", "controls_per_viewport")


def load_report(path):
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(data, dict) or data.get("schema") != SCHEMA:
        raise ValueError("expected " + SCHEMA + ": " + str(path))
    if not isinstance(data.get("findings"), list):
        raise ValueError("findings must be an array: " + str(path))
    viewport = data.get("viewport")
    if not isinstance(viewport, dict) or not all(isinstance(viewport.get(key), (int, float)) for key in ("width", "height")):
        raise ValueError("viewport width and height are required: " + str(path))
    snapshot = data.get("snapshot")
    if not isinstance(snapshot, dict) or not isinstance(snapshot.get("elements"), list) or not isinstance(snapshot.get("metrics"), dict):
        raise ValueError("report has no rendered snapshot; recapture it with the current browser_ui_probe.js: " + str(path))
    for index, finding in enumerate(data["findings"]):
        if not isinstance(finding, dict) or finding.get("severity") not in ("error", "warning"):
            raise ValueError("invalid finding at %s[%d]" % (path, index))
        if not finding.get("check_id") or not finding.get("target"):
            raise ValueError("finding check_id and target are required at %s[%d]" % (path, index))
    for index, element in enumerate(snapshot["elements"]):
        if not isinstance(element, dict) or not element.get("key") or element.get("kind") not in ("control", "region"):
            raise ValueError("invalid snapshot element at %s[%d]" % (path, index))
        rect = element.get("rect")
        if not isinstance(rect, dict) or not all(isinstance(rect.get(key), (int, float)) for key in ("x", "y", "width", "height")):
            raise ValueError("invalid element rectangle at %s[%d]" % (path, index))
    return data


def finding_map(report):
    occurrences = Counter()
    result = {}
    for finding in report["findings"]:
        base = "|".join((str(finding.get("rule_id", "")), finding["check_id"], finding["target"]))
        occurrences[base] += 1
        identity = base + "|" + str(occurrences[base])
        fingerprint = hashlib.sha256(identity.encode("utf-8")).hexdigest()[:16]
        result[fingerprint] = finding
    return result


def element_map(report):
    occurrences = Counter()
    result = {}
    for element in report["snapshot"]["elements"]:
        key = element["key"]
        occurrences[key] += 1
        identity = key + "#" + str(occurrences[key])
        result[identity] = element
    return result


def percent_change(old, new):
    if old == 0:
        return 0.0 if new == 0 else 100.0
    return round((new - old) / abs(old) * 100, 1)


def compare(old, new, move_threshold=8, density_threshold=25):
    if not isinstance(move_threshold, (int, float)) or move_threshold < 0:
        raise ValueError("move_threshold must be non-negative")
    if not isinstance(density_threshold, (int, float)) or density_threshold < 0:
        raise ValueError("density_threshold must be non-negative")
    for key in ("width", "height"):
        if old["viewport"][key] != new["viewport"][key]:
            raise ValueError("viewport %s differs (%s vs %s); recapture both reports at the same size" % (key, old["viewport"][key], new["viewport"][key]))
    if old["snapshot"].get("truncated") or new["snapshot"].get("truncated"):
        raise ValueError("snapshot is truncated; narrow the audited page or state before comparing")

    old_findings = finding_map(old)
    new_findings = finding_map(new)
    resolved = [item for key, item in old_findings.items() if key not in new_findings]
    added = [item for key, item in new_findings.items() if key not in old_findings]
    persisting = [item for key, item in new_findings.items() if key in old_findings]
    escalated = [
        item for key, item in new_findings.items()
        if key in old_findings and item["severity"] == "error" and old_findings[key]["severity"] != "error"
    ]
    new_errors = sum(item["severity"] == "error" for item in added) + len(escalated)
    new_warnings = sum(item["severity"] == "warning" for item in added)

    old_elements = element_map(old)
    new_elements = element_map(new)
    added_elements = [item for key, item in new_elements.items() if key not in old_elements]
    removed_elements = [item for key, item in old_elements.items() if key not in new_elements]
    layout_changes = []
    for key, current in new_elements.items():
        if key not in old_elements:
            continue
        previous = old_elements[key]
        a = previous["rect"]
        b = current["rect"]
        dx = round(b["x"] - a["x"], 1)
        dy = round(b["y"] - a["y"], 1)
        dw = round(b["width"] - a["width"], 1)
        dh = round(b["height"] - a["height"], 1)
        distance = round(math.hypot(dx, dy), 1)
        moved = distance > move_threshold
        resized = abs(dw) > move_threshold or abs(dh) > move_threshold
        if not moved and not resized:
            continue
        layout_changes.append({
            "key": key,
            "kind": current["kind"],
            "name": current.get("name"),
            "change": "moved_and_resized" if moved and resized else ("moved" if moved else "resized"),
            "from": a,
            "to": b,
            "delta": {"x": dx, "y": dy, "width": dw, "height": dh},
            "distance_px": distance,
        })

    old_metrics = old["snapshot"]["metrics"]
    new_metrics = new["snapshot"]["metrics"]
    density = {}
    density_changes = []
    for key in DENSITY_METRICS:
        before = old_metrics.get(key)
        after = new_metrics.get(key)
        if not isinstance(before, (int, float)) or not isinstance(after, (int, float)):
            raise ValueError("snapshot metric %s must be numeric in both reports" % key)
        change = round(after - before, 1)
        percent = percent_change(before, after)
        density[key] = {"old": before, "new": after, "delta": change, "percent_change": percent}
        if abs(percent) >= density_threshold and change != 0:
            density_changes.append({"metric": key, **density[key]})

    review_findings = []
    for item in added:
        review_findings.append({
            "check_id": "new_" + item["check_id"],
            "severity": item["severity"],
            "target": item["target"],
            "message": "新版新增问题：" + str(item.get("message", item["check_id"])),
            "suggestion": item.get("suggestion"),
        })
    for item in escalated:
        review_findings.append({
            "check_id": "escalated_" + item["check_id"],
            "severity": "error",
            "target": item["target"],
            "message": "原有问题升级为 error：" + str(item.get("message", item["check_id"])),
            "suggestion": item.get("suggestion"),
        })
    for item in removed_elements:
        if item["kind"] == "control":
            review_findings.append({
                "check_id": "removed_control", "severity": "warning", "target": item["key"],
                "message": "新版不再包含原控件「%s」，需确认任务入口是否被移除或改名。" % (item.get("name") or item["key"]),
                "suggestion": "若只是改名，使用稳定的 data-ux-id；若有意删除，确认主任务仍有等价入口。",
            })
    for item in layout_changes:
        if item["kind"] == "control" and item["distance_px"] > move_threshold:
            review_findings.append({
                "check_id": "control_moved", "severity": "warning", "target": item["key"],
                "message": "控件「%s」移动 %s CSS px。" % (item.get("name") or item["key"], item["distance_px"]),
                "suggestion": "核对位移是否符合改版意图，以及肌肉记忆、加载稳定性和移动端操作是否受影响。",
            })
    for item in density_changes:
        review_findings.append({
            "check_id": "density_shift", "severity": "warning", "target": item["metric"],
            "message": "信息密度指标 %s 变化 %s%%（%s → %s）。" % (item["metric"], item["percent_change"], item["old"], item["new"]),
            "suggestion": "结合任务判断信息是否过密或被过度隐藏；密度指标只作复核线索。",
        })

    new_warning_total = sum(item["severity"] == "warning" for item in review_findings)
    comparison_verdict = "FAIL" if new_errors else ("PASS_WITH_GAP" if new_warning_total else "PASS")
    return {
        "schema": REPORT_SCHEMA,
        "verdict": "FAIL" if new_errors else "UNPROVEN",
        "comparison_verdict": comparison_verdict,
        "source": {"old_url": old.get("url"), "new_url": new.get("url"), "viewport": new["viewport"]},
        "counts": {
            "new": len(added),
            "resolved": len(resolved),
            "persisting": len(persisting),
            "escalated": len(escalated),
            "new_error": new_errors,
            "new_warning": new_warnings,
            "review_candidates": sum(item["check_id"] in ("removed_control", "control_moved", "density_shift") for item in review_findings),
            "added_elements": len(added_elements),
            "removed_elements": len(removed_elements),
            "layout_changes": len(layout_changes),
        },
        "finding_diff": {"new": added, "resolved": resolved, "persisting": persisting, "escalated": escalated},
        "element_diff": {"added": added_elements, "removed": removed_elements},
        "layout_changes": layout_changes,
        "density": density,
        "findings": review_findings,
        "boundary": "DOM finding, geometry and density diff only. It is not a pixel comparison or proof of better UX; intentional redesign changes need human review.",
    }


def main(argv=None):
    parser = argparse.ArgumentParser(prog="product_ui_audit.py render-diff")
    parser.add_argument("old")
    parser.add_argument("new")
    parser.add_argument("--move-threshold", type=float, default=8, help="CSS px movement/resize review threshold")
    parser.add_argument("--density-threshold", type=float, default=25, help="Absolute density percentage review threshold")
    args = parser.parse_args(argv)
    try:
        result = compare(load_report(args.old), load_report(args.new), args.move_threshold, args.density_threshold)
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        print("rendered_ui_compare: " + str(exc), file=sys.stderr)
        return 1
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 2 if result["counts"]["new_error"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
