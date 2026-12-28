#!/usr/bin/env python3
"""Zero-dependency regression tests for product_ui_audit.py."""
from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent.parent / "scripts" / "product_ui_audit.py"
sys.path.insert(0, str(SCRIPT.parent))
import product_ui_audit as audit_mod  # noqa: E402


def run_cli(*args: str) -> tuple[int, dict]:
    res = subprocess.run([sys.executable, str(SCRIPT), *args], capture_output=True, text=True)
    data = json.loads(res.stdout) if res.stdout.strip() else {}
    return res.returncode, data


class ProductUiAuditTests(unittest.TestCase):
    def test_wrapped_label_and_select_textarea_and_prefixes(self):
        html = """<!doctype html>
<html><body>
  <label>邮箱 <input type="email" name="email" placeholder="请输入邮箱"></label>
  <label>备注 <textarea name="note" placeholder="name@example.com"></textarea></label>
  <select name="region"><option>CN</option></select>
  <textarea name="orphan"></textarea>
  <input type="checkbox" name="agree">
  <input type="image" src="go.png" alt="搜索">
</body></html>
"""
        report = audit_mod.Audit("form.html", html, external_css=False).run()
        checks = [(f["check_id"], f["target"]) for f in report["findings"]]
        # Wrapped label must NOT trigger input_label
        self.assertNotIn(("input_label", "input:email"), checks)
        self.assertNotIn(("input_label", "textarea:note"), checks)
        self.assertNotIn(("input_label", "input:go.png"), checks)
        # Wrapped label MUST still trigger R02 duplicate_placeholder for "请输入邮箱"
        self.assertIn(("duplicate_placeholder", "input:email"), checks)
        # Unlabeled select, textarea, checkbox MUST trigger input_label
        self.assertIn(("input_label", "select:region"), checks)
        self.assertIn(("input_label", "textarea:orphan"), checks)
        self.assertIn(("input_label", "input:agree"), checks)

    def test_grandchild_nested_interactive_and_aria_hidden_icon_button(self):
        html = """<!doctype html>
<html><body>
  <a href="/order/1"><div><button type="button">删除订单</button></div></a>
  <button type="button"><span aria-hidden="true">×</span></button>
  <button type="button" aria-label="关闭弹窗"><span aria-hidden="true">×</span></button>
  <div onclick="save()">保存修改</div>
  <li onclick="openRow()"><span>订单 #1001</span></li>
</body></html>
"""
        report = audit_mod.Audit("nested.html", html, external_css=False).run()
        by_check = {}
        for f in report["findings"]:
            by_check.setdefault(f["check_id"], []).append(f)
        self.assertIn("nested_interactive", by_check)
        self.assertEqual(len(by_check["control_name"]), 1)
        self.assertIn("fake_button", by_check)
        self.assertEqual(by_check["fake_button"][0]["severity"], "error")
        self.assertIn("row_native_action", by_check)

    def test_css_ignores_script_and_scans_external_stylesheet_with_line_numbers(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            css = root / "app.css"
            css.write_text(
                "/* .card { border-left: 4px solid red; } */\n"
                ".order-row {\n"
                "  border-left: 4px solid #2563eb;\n"
                "}\n"
                "button:focus {\n"
                "  outline: none;\n"
                "}\n",
                encoding="utf-8",
            )
            page = root / "index.html"
            page.write_text(
                '<!doctype html><html><head><link rel="stylesheet" href="app.css"></head>'
                '<body><script>const x = { ".card": { borderLeft: "4px solid red" } };</script>'
                '<main><button type="button">创建项目</button></main></body></html>',
                encoding="utf-8",
            )
            code, report = run_cli("audit", str(page))
            self.assertEqual(code, 0)
            self.assertEqual(report["static_verdict"], "PASS_WITH_GAP")
            self.assertEqual(report["verdict"], "UNPROVEN")
            css_findings = [f for f in report["findings"] if f["file"].endswith("app.css")]
            self.assertEqual({f["check_id"] for f in css_findings}, {"decorative_css_border", "css_focus_outline"})
            lines = {f["check_id"]: f["line"] for f in css_findings}
            self.assertEqual(lines["decorative_css_border"], 3)
            self.assertEqual(lines["css_focus_outline"], 6)

    def test_focus_visible_replacement_does_not_false_positive(self):
        html = """<!doctype html>
<html><head><style>
button:focus { outline: none; }
button:focus-visible { outline: 2px solid #2563eb; }
</style></head><body><button type="button">保存修改</button></body></html>
"""
        report = audit_mod.Audit("ok.html", html, external_css=False).run()
        self.assertEqual(report["findings"], [])
        self.assertEqual(report["static_verdict"], "PASS")
        self.assertEqual(report["verdict"], "UNPROVEN")

    def test_tailwind_and_r04_generic_actions(self):
        html = """<!doctype html>
<html><body>
  <div class="list-item border-l-4 border-indigo-500">项目 A</div>
  <button type="button" class="outline-none">点击这里</button>
  <button type="button" aria-label="删除项目 A">删除</button>
  <button type="button">确定</button>
  <div class="animate-pulse h-4 w-24"></div>
</body></html>
"""
        report = audit_mod.Audit("tw.html", html, external_css=False).run()
        checks = [f["check_id"] for f in report["findings"]]
        self.assertIn("decorative_row_border", checks)
        self.assertIn("focus_outline", checks)
        self.assertEqual(checks.count("generic_action"), 2)  # 点击这里 & 确定; aria-label-qualified 删除 allowed
        self.assertIn("skeleton_hidden", checks)
        self.assertIn("loading_status", checks)

    def test_jsx_and_vue_support(self):
        tsx = """export function Card() {
  return (
    <div className="row" onClick={() => openItem(1)}>
      <img src="hero.png" />
      <label htmlFor="title">标题</label>
      <input id="title" placeholder="请输入标题" />
    </div>
  );
}
"""
        report = audit_mod.Audit("Card.tsx", tsx, external_css=False).run()
        checks = {f["check_id"] for f in report["findings"]}
        self.assertIn("row_native_action", checks)
        self.assertIn("image_alt", checks)
        self.assertIn("duplicate_placeholder", checks)
        self.assertNotIn("input_label", checks)

        vue = """<script setup>
const fake = { ".card": { borderLeft: "4px solid red" } };
</script>
<template>
  <button type="button">提交</button>
</template>
"""
        vreport = audit_mod.Audit("Panel.vue", vue, external_css=False).run()
        self.assertEqual([f["check_id"] for f in vreport["findings"]], ["generic_action"])
        self.assertEqual(vreport["findings"][0]["line"], 5)

    def test_fingerprint_stability_across_diff_when_fixing_first_unnamed_input(self):
        old_html = """<!doctype html><html><body>
  <input name="email" type="email">
  <input name="phone" type="tel">
  <input name="company" type="text">
</body></html>"""
        new_html = """<!doctype html><html><body>
  <label for="email">邮箱</label><input id="email" name="email" type="email">
  <input name="phone" type="tel">
  <input name="company" type="text">
</body></html>"""
        old_rep = audit_mod.Audit("old.html", old_html, external_css=False).run()
        new_rep = audit_mod.Audit("new.html", new_html, external_css=False).run()
        delta = audit_mod.diff(old_rep, new_rep)
        self.assertEqual(delta["counts"]["resolved"], 1)
        self.assertEqual(delta["counts"]["new"], 0)
        self.assertEqual(delta["counts"]["persisting"], 2)
        self.assertEqual(delta["resolved"][0]["target"], "input:email")
        self.assertEqual({f["target"] for f in delta["persisting"]}, {"input:phone", "input:company"})

    def test_directory_audit_skips_node_modules(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "node_modules").mkdir()
            (root / "node_modules" / "lib.html").write_text("<img src='a.png'>", encoding="utf-8")
            (root / "app.html").write_text("<button type='button'>保存修改</button>", encoding="utf-8")
            code, report = run_cli("audit", str(root))
            self.assertEqual(code, 0)
            self.assertEqual(report["files_scanned"], 1)
            self.assertEqual(report["findings"], [])

    def test_svelte_top_level_markup_and_vue_nested_templates(self):
        svelte = """<script>const example = '<input>';</script>
<label for="mail">邮箱</label><input id="mail" placeholder="请输入邮箱">
<select id="city"><option>上海</option></select>
<div on:click={save}>提交申请</div>
<style>.card { border-left: 4px solid red }</style>"""
        vue = """<template><template v-if="ok"><span>OK</span></template>
<div @click.stop="save">保存</div>
<li v-on:click="open">项目</li><button></button></template>"""
        for path, html, expected in [
            ("form.svelte", svelte, [("duplicate_placeholder", 2), ("input_label", 3),
                                      ("fake_button", 4), ("decorative_css_border", 5)]),
            ("form.vue", vue, [("fake_button", 2), ("row_native_action", 3), ("control_name", 3)]),
        ]:
            with self.subTest(path=path):
                findings = audit_mod.Audit(path, html).run()["findings"]
                self.assertEqual([(f["check_id"], f["line"]) for f in findings], expected)

    def test_diff_severity_escalation_is_a_regression(self):
        reports = [audit_mod.Audit("ui.html", f'<div id="open" {attrs} onclick="open()">打开</div>').run()
                   for attrs in ['role="button" tabindex="0"', '']]
        with tempfile.TemporaryDirectory() as tmp:
            files = [Path(tmp) / name for name in ("old.json", "new.json")]
            for path, report in zip(files, reports):
                path.write_text(json.dumps(report), encoding="utf-8")
            code, delta = run_cli("diff", *map(str, files))
            self.assertEqual(code, 2)
            self.assertEqual(delta["verdict"], "FAIL")
            self.assertEqual(delta["counts"]["new_error"], 1)
            self.assertEqual(delta["escalated"][0]["target"], "div:open")
            self.assertEqual(run_cli("diff", *map(str, reversed(files)))[0], 0)

    def test_external_css_is_optional_and_only_relative_stylesheets_are_scanned(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            css = root / "theme.css"
            css.write_text("button {outline:none}")
            (root / "other.txt").write_text(".card {border-left:4px solid blue}")
            page = root / "app.html"
            page.write_text(f'<link rel="stylesheet" href="{css}">'
                            '<link rel="stylesheet" href="other.txt">')
            self.assertEqual(audit_mod.audit_target(page)["findings"], [])
            page.write_text('<link rel="stylesheet" href="./theme.css?v=3#top">')
            self.assertEqual(len(audit_mod.audit_target(page)["findings"]), 1)
            self.assertEqual(run_cli("audit", str(page), "--no-external-css")[1]["findings"], [])

    def test_css_focus_scoped_to_selector_and_all_removals_reported(self):
        html = """<style>
button:focus { outline: none; }
a:focus-visible { outline: none; box-shadow: none; }
.bad, .good {border: 1px solid grey; outline: 0}
.good:focus-visible { outline: 2px solid blue }
</style><button class="focus-visible:outline-none">发送邮件</button>"""
        findings = audit_mod.Audit("focus.html", html).run()["findings"]
        self.assertEqual([f["line"] for f in findings if f["check_id"] == "css_focus_outline"], [2, 3, 4])
        self.assertIn("focus_outline", [f["check_id"] for f in findings])

    def test_control_names_labels_and_interactive_descendants(self):
        html = """<label for="other">邮箱<input id="mail"></label>
<label>账号<input id="one"><input id="two"></label>
<a id="anchor"></a><button>设置<span><input type="hidden"><select aria-label="城市"></select></span></button>
<span id="hint" hidden>保存草稿</span><button aria-labelledby="hint"></button>
<input type="submit"><input type="reset"><input type="button">"""
        findings = audit_mod.Audit("controls.html", html).run()["findings"]
        self.assertEqual([(f["check_id"], f["target"]) for f in findings],
                         [("input_label", "input:mail"), ("input_label", "input:two"),
                          ("nested_interactive", "select:城市"), ("control_name", "input:button")])

    def test_empty_scan_and_invalid_reports_are_execution_errors(self):
        with tempfile.TemporaryDirectory() as tmp:
            bad = Path(tmp) / "bad.json"
            bad.write_text(json.dumps({"schema": audit_mod.SCHEMA, "findings": [{}]}))
            self.assertEqual(run_cli("audit", tmp), (1, {}))
            self.assertEqual(run_cli("audit", str(bad)), (1, {}))
            result = subprocess.run([sys.executable, str(SCRIPT), "diff", str(bad), str(bad)],
                                    capture_output=True, text=True)
            self.assertEqual(result.returncode, 1)
            self.assertNotIn("Traceback", result.stderr)


if __name__ == "__main__":
    unittest.main()
