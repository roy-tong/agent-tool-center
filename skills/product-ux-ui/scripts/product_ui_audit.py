#!/usr/bin/env python3
"""Zero-dependency static UX/UI & A11Y auditor for product-ux-ui (R01-R10).

Supports HTML, Vue/Svelte SFC templates, basic JSX/TSX markup, local linked
stylesheets, and directory batch audits. Produces `product-ux-ui.audit/1` JSON
with stable fingerprints and regression diffs.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
from collections import Counter
from html.parser import HTMLParser
from pathlib import Path

SCHEMA = "product-ux-ui.audit/1"
SUPPORTED_EXTS = {".html", ".htm", ".jsx", ".tsx", ".vue", ".svelte"}
SKIP_DIRS = {"node_modules", ".git", "dist", "build", ".next", ".nuxt", "vendor", "__pycache__", ".venv", "venv"}
VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "param", "source", "track", "wbr"}
NON_TEXT_TAGS = {"script", "style", "template", "noscript"}
ALWAYS_GENERIC_ACTIONS = {
    "确定", "确认", "提交", "好的", "是", "否", "点击这里", "点这里", "点此",
    "ok", "okay", "submit", "yes", "no", "click here",
}
CONTEXTUAL_GENERIC_ACTIONS = {
    "删除", "详情", "查看更多", "了解更多",
    "delete", "details", "learn more", "read more",
}
GENERIC_ACTIONS = ALWAYS_GENERIC_ACTIONS | CONTEXTUAL_GENERIC_ACTIONS
NORMAL_STATUS = {
    "正常", "完成", "已完成", "在线", "已启用", "成功",
    "active", "complete", "completed", "success", "healthy", "enabled", "normal",
}
REDUNDANT_PREFIXES = (
    "请输入你的", "请输入您的", "请输入", "请填写你的", "请填写您的", "请填写",
    "请选择", "输入", "填写", "please enter your ", "please enter ",
    "enter your ", "enter ", "type your ", "type ", "select ",
)
JSX_ATTR_MAP = {
    "classname": "class",
    "htmlfor": "for",
    "onclick": "onclick",
    "tabindex": "tabindex",
    "arialabel": "aria-label",
    "arialabelledby": "aria-labelledby",
    "ariadescribedby": "aria-describedby",
    "ariahidden": "aria-hidden",
    "readonly": "readonly",
}
MANUAL = {
    "R01": "确认列表色条是否有状态或分组含义，无意义装饰已删除。",
    "R02": "确认帮助、tooltip 与 placeholder 不复读可见名称。",
    "R03": "用键盘验证单层弹窗、焦点圈定、Escape 与焦点返回。",
    "R04": "确认按钮写清动作与结果，错误和空态说人话。",
    "R05": "逐模块确认与当前任务相关，低频功能渐进披露。",
    "R06": "确认高强调标签只给需要注意或处理的异常。",
    "R07": "慢网实测媒体与异步内容加载，主按钮和正文不跳动。",
    "R08": "验证整行点击仍保留原生动作、键盘、焦点与文字选择。",
    "R09": "记录 2–3 个成熟产品的同任务对照与采用理由。",
    "R10": "叠加加载前后截图，确认一套骨架且区域与内容同构。",
}


def norm(value):
    return re.sub(r"\s+", " ", str(value or "")).strip()


def key_text(value):
    return norm(value).lower().strip("。.!！?？:： ")


def strip_redundant_prefix(text):
    value = key_text(text)
    for prefix in REDUNDANT_PREFIXES:
        if value.startswith(prefix):
            return key_text(value[len(prefix):])
    return value


def is_redundant_copy(candidate, label):
    cand_key = key_text(candidate)
    label_key = key_text(label)
    if not cand_key or not label_key:
        return False
    return cand_key == label_key or strip_redundant_prefix(cand_key) == label_key


def strip_css_comments(css_text):
    return re.sub(r"/\*[\s\S]*?\*/", lambda m: "\n" * m.group(0).count("\n"), css_text)


def preprocess_jsx_attrs(raw):
    """Sanitize JSX `attr={...}` expressions so `=>` does not break HTMLParser, preserving line numbers."""
    out = []
    i = 0
    n = len(raw)
    in_tag = False
    quote = None
    while i < n:
        ch = raw[i]
        if quote:
            out.append(ch)
            if ch == "\\" and i + 1 < n:
                out.append(raw[i + 1])
                i += 2
                continue
            if ch == quote:
                quote = None
            i += 1
            continue
        if not in_tag:
            if ch == "<" and i + 1 < n and (raw[i + 1].isalpha() or raw[i + 1] in ("/", "!")):
                in_tag = True
            out.append(ch)
            i += 1
            continue
        # Inside a tag
        if ch in ('"', "'"):
            quote = ch
            out.append(ch)
            i += 1
            continue
        if ch == ">":
            in_tag = False
            out.append(ch)
            i += 1
            continue
        if ch == "=" and i + 1 < n:
            j = i + 1
            while j < n and raw[j] in (" ", "\t"):
                j += 1
            if j < n and raw[j] == "{":
                depth = 0
                k = j
                inner_quote = None
                while k < n:
                    c = raw[k]
                    if inner_quote:
                        if c == "\\" and k + 1 < n:
                            k += 2
                            continue
                        if c == inner_quote:
                            inner_quote = None
                    else:
                        if c in ('"', "'", "`"):
                            inner_quote = c
                        elif c == "{":
                            depth += 1
                        elif c == "}":
                            depth -= 1
                            if depth == 0:
                                k += 1
                                break
                    k += 1
                expr = raw[j + 1:k - 1]
                newlines = "\n" * raw[i:k].count("\n")
                literal = expr.strip()
                if (len(literal) >= 2 and literal[0] == literal[-1] and literal[0] in ('"', "'")) or re.fullmatch(r"\d+(?:\.\d+)?", literal):
                    val = literal.strip("\"'")
                else:
                    val = "__expr__"
                out.append(f'="{val}"{newlines}')
                i = k
                continue
        out.append(ch)
        i += 1
    return "".join(out)


class Node:
    def __init__(self, tag, attrs=None, parent=None, line=0, jsx=False):
        self.tag = tag
        raw_attrs = {}
        for k, v in (attrs or []):
            key = k.lower()
            if jsx and key in JSX_ATTR_MAP:
                key = JSX_ATTR_MAP[key]
            if re.fullmatch(r"(?:@click|v-on:click|on:click)(?:[.|][\w-]+)*", key):
                key = "onclick"
            raw_attrs[key] = "" if v is None else v
        self.attrs = raw_attrs
        self.parent = parent
        self.children = []
        self.line = line
        self.data = []
        self.raw_data = []

    def text(self):
        if self.tag in NON_TEXT_TAGS:
            return ""
        parts = list(self.data)
        for child in self.children:
            if child.tag not in NON_TEXT_TAGS:
                parts.append(child.text())
        return norm(" ".join(parts))

    def accessible_text(self, exclude=None, *, referenced=False):
        if self is exclude or self.tag in NON_TEXT_TAGS:
            return ""
        if not referenced and (self.attrs.get("aria-hidden") == "true" or "hidden" in self.attrs):
            return ""
        if self.tag == "img":
            return norm(self.attrs.get("alt", ""))
        parts = list(self.data)
        for child in self.children:
            if child is exclude:
                continue
            if child.tag in ("option",) and exclude is not None:
                continue
            parts.append(child.accessible_text(exclude=exclude))
        return norm(" ".join(parts))

    def raw_text(self):
        return "".join(self.raw_data)

    def ancestors(self):
        node = self.parent
        while node is not None:
            yield node
            node = node.parent

    def signature(self):
        value = (
            self.attrs.get("data-ux-id")
            or self.attrs.get("id")
            or self.attrs.get("name")
            or self.attrs.get("src")
            or self.attrs.get("href")
            or self.attrs.get("aria-label")
            or self.attrs.get("placeholder")
            or self.accessible_text()
            or self.text()
            or self.attrs.get("type")
        )
        value = key_text(value)[:80]
        return self.tag + (":" + value if value else "")


class TreeParser(HTMLParser):
    def __init__(self, jsx=False):
        super().__init__(convert_charrefs=True)
        self.jsx = jsx
        self.root = Node("document", jsx=jsx)
        self.current = self.root
        self.nodes = []

    def handle_starttag(self, tag, attrs):
        node = Node(tag.lower(), attrs, self.current, self.getpos()[0], jsx=self.jsx)
        self.current.children.append(node)
        self.nodes.append(node)
        if node.tag not in VOID:
            self.current = node

    def handle_startendtag(self, tag, attrs):
        node = Node(tag.lower(), attrs, self.current, self.getpos()[0], jsx=self.jsx)
        self.current.children.append(node)
        self.nodes.append(node)

    def handle_endtag(self, tag):
        tag_l = tag.lower()
        node = self.current
        while node is not self.root:
            if node.tag == tag_l:
                self.current = node.parent or self.root
                return
            node = node.parent

    def handle_data(self, data):
        self.current.raw_data.append(data)
        if norm(data):
            self.current.data.append(norm(data))


def is_interactive_node(node):
    if node.tag == "input":
        return node.attrs.get("type", "").lower() != "hidden"
    if node.tag in ("button", "summary", "select", "textarea"):
        return True
    if node.tag == "a" and "href" in node.attrs:
        return True
    if node.attrs.get("role") in ("button", "link"):
        return True
    return False


def is_clickable_container(node):
    attrs = node.attrs
    classes = attrs.get("class", "").lower()
    is_row_like = (
        node.tag in ("tr", "li")
        or (node.tag in ("div", "article", "section") and bool(re.search(r"\b(?:row|list-item|item|card)\b", classes)))
    )
    if not is_row_like:
        return False
    tabindex = attrs.get("tabindex", "")
    keyboard_focusable = "tabindex" in attrs and tabindex.strip() != "-1"
    return "onclick" in attrs or attrs.get("role") == "button" or keyboard_focusable


def is_tailwind_left_border(classes):
    return bool(re.search(r"(?:^|\s)(?:[a-z0-9-]+:)?border-[ls]-(?:[248]|\[[^\]]+\])(?:\s|$)", classes))


def is_tailwind_outline_removed(classes):
    has_remove = bool(re.search(r"(?:^|\s)(?:(?:focus|focus-visible):)?outline-none(?:\s|$)", classes))
    if not has_remove:
        return False
    has_replacement = bool(re.search(r"(?:^|\s)(?:focus-visible|focus):(?:ring|outline-(?!none)|border-)", classes))
    return not has_replacement


def is_skeleton_node(node):
    classes = node.attrs.get("class", "").lower()
    if "skeleton" in classes:
        return True
    if re.search(r"(?:^|\s)animate-pulse(?:\s|$)", classes):
        if not node.accessible_text() and node.attrs.get("role") not in ("status", "alert"):
            return True
    return False


class Audit:
    def __init__(self, path, raw, *, external_css=True, scope_prefix=""):
        self.path = str(path)
        self.scope_prefix = scope_prefix
        self.external_css = external_css
        self.raw = raw
        ext = Path(path).suffix.lower()
        self.is_jsx = ext in (".jsx", ".tsx")
        # HTMLParser treats scripts/styles as raw text. Keeping the entire SFC
        # preserves Svelte siblings, nested Vue templates and source lines.
        prepared = preprocess_jsx_attrs(raw) if self.is_jsx else raw
        parser = TreeParser(jsx=self.is_jsx)
        parser.feed(prepared)
        parser.close()
        self.nodes = parser.nodes
        self.findings = []

    def add(self, rule, severity, node, message, suggestion, code=None, *, file_override=None, line_override=None):
        target = node.signature() if isinstance(node, Node) else str(node)
        line = line_override if line_override is not None else (node.line if isinstance(node, Node) else 0)
        file_path = str(file_override) if file_override else self.path
        parts = [rule, code or rule, target]
        if self.scope_prefix:
            parts.insert(0, self.scope_prefix)
        base = "|".join(parts)
        self.findings.append({
            "rule_id": rule,
            "check_id": code or rule,
            "severity": severity,
            "file": file_path,
            "line": line,
            "target": target,
            "message": message,
            "suggestion": suggestion,
            "_base": base,
        })

    def resolve_label(self, node, labels_by_for, by_id):
        """Return (visible_label_text, accessible_name_text)."""
        attrs = node.attrs
        visible_label = labels_by_for.get(attrs.get("id"), "")
        if not visible_label:
            for anc in node.ancestors():
                if anc.tag == "label":
                    if "for" not in anc.attrs:
                        first = next((d for d in self.descendants(anc)
                                      if d.tag in ("button", "meter", "output", "progress", "select", "textarea")
                                      or (d.tag == "input" and d.attrs.get("type", "").lower() != "hidden")), None)
                        if first is node:
                            visible_label = anc.accessible_text(exclude=node)
                    break
        labelledby = ""
        if attrs.get("aria-labelledby"):
            pieces = [by_id[i].accessible_text(referenced=True) for i in attrs["aria-labelledby"].split() if i in by_id]
            labelledby = norm(" ".join(p for p in pieces if p))
        if not visible_label and labelledby:
            visible_label = labelledby
        accessible_name = (
            visible_label
            or labelledby
            or norm(attrs.get("aria-label", ""))
            or norm(attrs.get("title", ""))
        )
        return visible_label, accessible_name

    def run(self):
        labels_by_for = {
            n.attrs.get("for"): n.accessible_text()
            for n in self.nodes
            if n.tag == "label" and n.attrs.get("for")
        }
        by_id = {n.attrs.get("id"): n for n in self.nodes if n.attrs.get("id")}

        for n in self.nodes:
            attrs = n.attrs
            classes = attrs.get("class", "").lower()
            a11y_text = n.accessible_text()
            raw_visible_text = n.text()

            # Images
            if n.tag == "img" and "alt" not in attrs and attrs.get("role") != "presentation" and attrs.get("aria-hidden") != "true":
                self.add("A11Y", "error", n, "图片缺少 alt；装饰图应显式隐藏。", "补充有意义的 alt，或装饰图使用 alt=\"\" / aria-hidden。", "image_alt")
            if n.tag == "img":
                sized = bool(attrs.get("width")) and bool(attrs.get("height"))
                ratio = "aspect-ratio" in attrs.get("style", "").replace(" ", "") or bool(re.search(r"\baspect-(?:square|video|\[|\d)", classes))
                if not (sized or ratio):
                    self.add("R07", "warning", n, "HTML 未见图片宽高或 aspect-ratio；若外部 CSS 已预留需渲染复核。", "写真实 width/height，或用正确 aspect-ratio 容器，慢网复测。", "media_dimensions")

            # Embedded media
            if n.tag in ("video", "iframe"):
                sized = bool(attrs.get("width")) and bool(attrs.get("height"))
                ratio = "aspect-ratio" in attrs.get("style", "").replace(" ", "") or bool(re.search(r"\baspect-(?:square|video|\[|\d)", classes))
                if not (sized or ratio):
                    self.add("R07", "warning", n, "异步媒体未见固定尺寸。", "预留 width/height 或 aspect-ratio，避免加载推移。", "embedded_media_dimensions")

            # Duplicate title on buttons/links
            if n.tag in ("button", "a") and attrs.get("title") and a11y_text and is_redundant_copy(attrs["title"], a11y_text):
                self.add("R02", "warning", n, "title 复读可见按钮/链接文字。", "删除重复 title，或只补充新的后果与约束。", "duplicate_title")

            # Form controls: input, select, textarea
            if n.tag in ("input", "select", "textarea"):
                input_type = attrs.get("type", "text").lower() if n.tag == "input" else n.tag
                if not (n.tag == "input" and input_type in ("hidden", "submit", "button", "reset")):
                    visible_label, accessible_name = self.resolve_label(n, labels_by_for, by_id)
                    if n.tag in ("input", "textarea") and attrs.get("placeholder") and visible_label:
                        if is_redundant_copy(attrs["placeholder"], visible_label):
                            self.add("R02", "warning", n, "placeholder 复读字段标签。", "placeholder 改为格式示例，或删除。", "duplicate_placeholder")
                    described = attrs.get("aria-describedby", "").split()
                    if visible_label and any(is_redundant_copy(by_id[i].accessible_text(), visible_label) for i in described if i in by_id):
                        self.add("R02", "warning", n, "帮助文字复读字段标签。", "帮助文字只补充格式、约束或后果。", "duplicate_help")
                    if n.tag == "input" and input_type == "image":
                        named = bool(norm(attrs.get("alt", "")) or accessible_name)
                    else:
                        named = bool(accessible_name)
                    if not named:
                        self.add("A11Y", "error", n, "表单控件没有持久可访问标签。", "使用 label for / 包裹式 label，或正确的 aria-labelledby / aria-label；placeholder 不算标签。", "input_label")

            # Action controls (button, a, input[type=submit|button|reset])
            is_input_btn = n.tag == "input" and attrs.get("type", "").lower() in ("submit", "button", "reset")
            if n.tag == "button" or (n.tag == "a" and "href" in attrs) or is_input_btn:
                action_text = attrs.get("value", "") if is_input_btn else a11y_text
                aria_label = norm(attrs.get("aria-label", ""))
                labelledby_text = ""
                if attrs.get("aria-labelledby"):
                    labelledby_text = norm(" ".join(by_id[i].accessible_text(referenced=True) for i in attrs["aria-labelledby"].split() if i in by_id))
                action_key = key_text(action_text)
                qualified_aria = (
                    (aria_label and key_text(aria_label) not in GENERIC_ACTIONS and key_text(aria_label) != action_key)
                    or (labelledby_text and key_text(labelledby_text) not in GENERIC_ACTIONS and key_text(labelledby_text) != action_key)
                )
                if action_key in ALWAYS_GENERIC_ACTIONS or (action_key in CONTEXTUAL_GENERIC_ACTIONS and not qualified_aria):
                    self.add("R04", "warning", n, "按钮或链接名称没有说清动作对象或结果。", "改为「保存修改 / 创建项目 / 删除草稿 / 查看账单详情」等具体结果。", "generic_action")
                # Browsers supply a localized default when value is omitted.
                default_action = is_input_btn and "value" not in attrs and attrs["type"].lower() in ("submit", "reset")
                if not default_action and not norm(action_text) and not aria_label and not labelledby_text and not norm(attrs.get("title", "")):
                    self.add("A11Y", "error", n, "按钮或链接没有可访问名称。", "写可见文字或 aria-label（纯装饰图标用 aria-hidden=true）。", "control_name")

            # Nested dialog (R03)
            is_dialog = n.tag == "dialog" or attrs.get("role") in ("dialog", "alertdialog")
            if is_dialog and any(a.tag == "dialog" or a.attrs.get("role") in ("dialog", "alertdialog") for a in n.ancestors()):
                self.add("R03", "error", n, "检测到嵌套对话框。", "改为原位展开、非模态浮层、替换当前内容或独立页面。", "nested_dialog")

            # Clickable row / card (R08)
            clickable_container = is_clickable_container(n)
            if clickable_container:
                native = [d for d in self.descendants(n) if d.tag == "button" or (d.tag == "a" and "href" in d.attrs)]
                if not native:
                    self.add("R08", "error", n, "整行/整卡点击没有内置原生链接或按钮。", "在主单元格保留真实 a/button，整行点击仅作增强。", "row_native_action")
                elif len(native) > 1:
                    self.add("R08", "warning", n, "可点击行含多个原生动作，需复核误触与冒泡。", "区分主/次操作，次操作提高层级并阻止冒泡，必要时缩小行点击区。", "row_multiple_actions")

            # Fake button on non-interactive tags
            if not clickable_container and n.tag in ("div", "span", "p", "i", "svg", "img") and "onclick" in attrs:
                native_child = any(d.tag == "button" or (d.tag == "a" and "href" in d.attrs) for d in self.descendants(n))
                if not native_child:
                    has_kb_role = attrs.get("role") in ("button", "link") and attrs.get("tabindex", "").strip() == "0"
                    if has_kb_role:
                        self.add("A11Y", "warning", n, "使用非原生元素模拟按钮，建议改用原生 button/a。", "优先用原生 <button> 或 <a href>，避免重复维护键盘与焦点语义。", "fake_button")
                    else:
                        self.add("A11Y", "error", n, "检测到非原生可点击元素（缺键盘与语义角色）。", "改用原生 <button> 或 <a href>，不要用 div/span onclick 重建按钮。", "fake_button")

            # Loud badge on normal status (R06)
            if any(token in classes for token in ("badge", "lozenge", "pill", "chip", "tag", "status")):
                loud = re.search(r"bold|bright|solid|success|green|primary|accent|danger|warning|bg-(?:green|emerald|teal|blue|indigo|red|amber|orange)-[4-9]00", classes)
                if loud and key_text(raw_visible_text) in NORMAL_STATUS:
                    self.add("R06", "warning", n, "正常状态使用了高强调标签候选。", "正常状态改正文或中性样式，高强调只给需处理异常。", "loud_normal_status")

            # Decorative left border on inline style or Tailwind class (R01)
            if n.tag in ("li", "tr") or re.search(r"list|item|row|card", classes):
                style = attrs.get("style", "")
                match = re.search(r"(?:border-left|border-inline-start)\s*:\s*([^;]+)", style, re.I)
                has_other_sides = bool(re.search(r"(?:border-right|border-inline-end)\s*:", style, re.I))
                if (match and not re.match(r"^(0|none)\b", match.group(1).strip(), re.I) and not has_other_sides) or is_tailwind_left_border(classes):
                    self.add("R01", "warning", n, "列表/卡片左侧边框候选；需确认是否纯装饰。", "无状态或分组含义则删除，优先用间距与对齐。", "decorative_row_border")

            # Skeleton node accessibility (R10)
            if is_skeleton_node(n) and attrs.get("aria-hidden") != "true":
                self.add("R10", "warning", n, "骨架节点未对辅助技术隐藏。", "装饰骨架 aria-hidden=true，并用独立 role=status 通知加载。", "skeleton_hidden")

            # Nested interactive elements across any ancestor depth (A11Y)
            if is_interactive_node(n) and any(is_interactive_node(a) for a in n.ancestors()):
                self.add("A11Y", "error", n, "检测到嵌套交互元素。", "保留一个原生交互元素，不嵌套 a / button / summary；整行点击改用 stretched link。", "nested_interactive")

            # Inline or Tailwind outline removal without focus replacement
            style = attrs.get("style", "")
            if (re.search(r"outline\s*:\s*(none|0)", style, re.I) and "focus" not in style) or is_tailwind_outline_removed(classes):
                self.add("A11Y", "warning", n, "移除默认 outline，未见焦点替代样式。", "保留 outline 或提供清晰 :focus-visible 替代。", "focus_outline")

            # Viewport zoom restriction
            if n.tag == "meta" and attrs.get("name", "").lower() == "viewport":
                content = attrs.get("content", "").replace(" ", "").lower()
                if "user-scalable=no" in content or re.search(r"maximum-scale=1(?:\.0+)?(?:$|,)", content):
                    self.add("A11Y", "error", n, "页面禁止或限制用户缩放。", "移除 user-scalable=no 与 maximum-scale=1。", "zoom_disabled")

        self.scan_css()
        self.scan_loading()
        return self.report()

    @staticmethod
    def descendants(node):
        for child in node.children:
            yield child
            yield from Audit.descendants(child)

    def _scan_css_chunk(self, css_text, file_path, base_line):
        cleaned = strip_css_comments(css_text)
        rules = list(re.finditer(r"([^{}@][^{}]*)\{([^{}]*)\}", cleaned, re.S))
        for match in rules:
            selector, body = match.group(1), match.group(2)
            if not re.search(r"\b(li|tr)\b|\.[\w-]*(?:list|item|row|card)", selector, re.I):
                continue
            border = re.search(r"(?:border-left|border-inline-start)\s*:\s*([^;]+)", body, re.I)
            has_other_sides = bool(re.search(r"(?:border-right|border-inline-end)\s*:", body, re.I))
            if border and not re.match(r"^(0|none)\b", border.group(1).strip(), re.I) and not has_other_sides:
                line_no = base_line + cleaned.count("\n", 0, match.start(2) + border.start())
                self.add(
                    "R01", "warning", norm(selector)[:80],
                    "CSS 中的列表左侧边框候选；语义需人工确认。",
                    "纯装饰则删除；状态标记需同时有文字或形状。",
                    "decorative_css_border",
                    file_override=file_path,
                    line_override=line_no,
                )
        # Match simple selectors within this stylesheet. An unrelated focus
        # style must not silence every outline removal in the file.
        def focus_key(selector):
            return norm(re.sub(r":focus(?:-visible)?\b", "", selector)).strip() or "*"

        def replacement(body, *, focus_rule):
            for prop, value in re.findall(r"(?:^|;)\s*(outline|box-shadow|border(?:-color)?)\s*:\s*([^;]+)", body, re.I):
                if not focus_rule and prop.lower() != "box-shadow":
                    continue
                value = value.strip().lower()
                if not re.match(r"(?:none|transparent)\b", value) and (
                    prop.lower() == "box-shadow" or not re.match(r"0(?:px)?(?:\s|$)", value)
                ):
                    return True
            return False

        replacements = {
            focus_key(part) for match in rules if replacement(match.group(2), focus_rule=True)
            for part in match.group(1).split(",") if ":focus-visible" in part
        }
        for match in rules:
            selector, body = match.group(1), match.group(2)
            out_m = re.search(r"\boutline\s*:\s*(?:none|0(?:px)?)\b", body, re.I)
            if not out_m or replacement(body, focus_rule=":focus" in selector):
                continue
            if "*" in replacements or all(focus_key(part) in replacements for part in selector.split(",")):
                continue
            line_no = base_line + cleaned.count("\n", 0, match.start(2) + out_m.start())
            self.add(
                "A11Y", "warning", norm(selector)[:80] or "stylesheet",
                "CSS 移除 outline，未见 :focus-visible 或 box-shadow 焦点替代。",
                "用 :focus-visible 提供清晰替代，不要裸写 outline: none。",
                "css_focus_outline",
                file_override=file_path,
                line_override=line_no,
            )

    def scan_css(self):
        # 1. Inline <style> tags only (never <script> or HTML body)
        for n in self.nodes:
            if n.tag == "style":
                css_text = n.raw_text()
                if css_text:
                    self._scan_css_chunk(css_text, self.path, n.line)
        # 2. Local <link rel="stylesheet" href="...">
        if not self.external_css:
            return
        base_dir = Path(self.path).parent
        seen_css = set()
        for n in self.nodes:
            if n.tag != "link":
                continue
            rel = n.attrs.get("rel", "").lower().split()
            href = n.attrs.get("href", "").strip()
            if "stylesheet" not in rel or not href:
                continue
            if re.match(r"^(?:[a-z][a-z0-9+.-]*:|/)", href, re.I):
                continue
            clean_href = href.split("?", 1)[0].split("#", 1)[0]
            if Path(clean_href).suffix.lower() != ".css":
                continue
            css_path = (base_dir / clean_href).resolve()
            if css_path in seen_css or not css_path.is_file():
                continue
            seen_css.add(css_path)
            try:
                css_text = css_path.read_text(encoding="utf-8")
            except OSError:
                continue
            self._scan_css_chunk(css_text, str(css_path), 1)

    def scan_loading(self):
        skeleton_nodes = [n for n in self.nodes if is_skeleton_node(n)]
        spinner_nodes = [
            n for n in self.nodes
            if re.search(r"spinner|progress", n.attrs.get("class", "").lower()) or n.attrs.get("role") == "progressbar"
        ]
        if skeleton_nodes and spinner_nodes:
            self.add(
                "R10", "warning", skeleton_nodes[0],
                "同页同时出现骨架与 spinner/progress，需确认是否表示不同操作。",
                "整页加载只用一套骨架；另一指示器只用于独立操作或真实进度。",
                "mixed_loading",
            )
        if skeleton_nodes and not any(n.attrs.get("role") in ("status", "alert") or n.attrs.get("aria-live") for n in self.nodes):
            self.add(
                "R10", "warning", skeleton_nodes[0],
                "页面有骨架但未见程序可读的加载状态。",
                "增加合适的 role=status / aria-live，并避免重复播报。",
                "loading_status",
            )

    def report(self):
        return finalize_report(self.path, self.findings)


def finalize_report(target, raw_findings, *, files_scanned=None):
    seen = Counter()
    clean = []
    for f in raw_findings:
        item = dict(f)
        base = item.pop("_base")
        seen[base] += 1
        fingerprint = base + "|" + str(seen[base])
        item["fingerprint"] = hashlib.sha256(fingerprint.encode("utf-8")).hexdigest()[:16]
        item["id"] = item["check_id"] + ":" + item["fingerprint"]
        clean.append(item)
    errors = sum(f["severity"] == "error" for f in clean)
    warnings = sum(f["severity"] == "warning" for f in clean)
    static_verdict = "FAIL" if errors else ("PASS_WITH_GAP" if warnings else "PASS")
    result = {
        "schema": SCHEMA,
        "target": str(target),
        "verdict": "FAIL" if errors else "UNPROVEN",
        "static_verdict": static_verdict,
        "counts": {"error": errors, "warning": warnings, "unchecked": len(MANUAL)},
        "findings": clean,
        "manual_checks": [{"rule_id": rule, "status": "UNCHECKED", "instruction": text} for rule, text in MANUAL.items()],
        "boundary": "Static markup/CSS heuristics only. Rendered interaction, task flow and aesthetic review remain UNPROVEN until performed.",
    }
    if files_scanned is not None:
        result["files_scanned"] = files_scanned
    return result


def audit_target(target_path, *, external_css=True):
    target = Path(target_path)
    if target.is_file():
        if target.suffix.lower() not in SUPPORTED_EXTS:
            raise ValueError(f"unsupported UI file: {target}")
        return Audit(str(target), target.read_text(encoding="utf-8"), external_css=external_css).run()
    if target.is_dir():
        def raise_walk_error(exc):
            raise exc

        files = []
        for root, dirs, names in os.walk(target, onerror=raise_walk_error):
            dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
            for name in names:
                path = Path(root) / name
                if path.suffix.lower() in SUPPORTED_EXTS and path.is_file():
                    files.append(path)
        files.sort()
        if not files:
            raise ValueError(f"no supported UI files in: {target}")
        all_findings = []
        for path in files:
            rel = path.relative_to(target).as_posix()
            auditor = Audit(str(path), path.read_text(encoding="utf-8"), external_css=external_css, scope_prefix=rel)
            auditor.run()
            all_findings.extend(auditor.findings)
        return finalize_report(str(target), all_findings, files_scanned=len(files))
    raise FileNotFoundError(f"target not found: {target_path}")


def load_report(path):
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(data, dict) or data.get("schema") != SCHEMA or not isinstance(data.get("findings"), list):
        raise ValueError("unexpected audit report schema")
    seen = set()
    for f in data["findings"]:
        fp = f.get("fingerprint") if isinstance(f, dict) else None
        if not isinstance(fp, str) or not fp or fp in seen or f.get("severity") not in ("error", "warning"):
            raise ValueError(f"invalid or duplicate finding in {path}")
        seen.add(fp)
    return data


def diff(old, new):
    old_map = {f["fingerprint"]: f for f in old["findings"]}
    new_map = {f["fingerprint"]: f for f in new["findings"]}
    resolved = [f for k, f in old_map.items() if k not in new_map]
    added = [f for k, f in new_map.items() if k not in old_map]
    persisting = [f for k, f in new_map.items() if k in old_map]
    escalated = [f for f in persisting if f["severity"] == "error"
                 and old_map[f["fingerprint"]]["severity"] != "error"]
    new_errors = sum(f["severity"] == "error" for f in added) + len(escalated)
    new_warnings = sum(f.get("severity") == "warning" for f in added)
    return {
        "schema": SCHEMA + ".diff",
        "verdict": "FAIL" if new_errors else ("PASS_WITH_GAP" if new_warnings else "PASS"),
        "counts": {"new": len(added), "resolved": len(resolved), "persisting": len(persisting), "new_error": new_errors},
        "new": added,
        "resolved": resolved,
        "persisting": persisting,
        "escalated": escalated,
        "boundary": "Static finding diff only. Visual and task regressions require rendered comparison.",
    }


def main(argv=None):
    command_args = list(sys.argv[1:] if argv is None else argv)
    if command_args and command_args[0] in ("flow", "render-diff", "preferences"):
        command = command_args.pop(0)
        if command == "flow":
            import task_flow_audit
            return task_flow_audit.main(command_args)
        if command == "render-diff":
            import rendered_ui_compare
            return rendered_ui_compare.main(command_args)
        import design_preferences
        return design_preferences.main(command_args)

    parser = argparse.ArgumentParser(prog="product_ui_audit.py")
    sub = parser.add_subparsers(dest="command", required=True)
    audit_p = sub.add_parser("audit")
    audit_p.add_argument("target", help="UI file (.html/.jsx/.tsx/.vue/.svelte) or directory")
    audit_p.add_argument("--no-external-css", action="store_true", help="Do not resolve local <link rel=stylesheet> files")
    diff_p = sub.add_parser("diff")
    diff_p.add_argument("old")
    diff_p.add_argument("new")
    sub.add_parser("flow", help="Audit a recorded product task flow")
    sub.add_parser("render-diff", help="Compare two rendered reports")
    sub.add_parser("preferences", help="List, record, revise or retract design preferences")
    args = parser.parse_args(command_args)
    try:
        if args.command == "audit":
            report = audit_target(args.target, external_css=not args.no_external_css)
        else:
            report = diff(load_report(args.old), load_report(args.new))
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        print("product_ui_audit: " + str(exc), file=sys.stderr)
        return 1
    print(json.dumps(report, ensure_ascii=False, indent=2))
    if args.command == "audit":
        return 2 if report["counts"]["error"] else 0
    return 2 if report["counts"]["new_error"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
