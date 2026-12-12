#!/usr/bin/env python3
"""Render a deck brief to one self-contained HTML file.

Brief schema: ``my-taste.deck-brief/1``. Each slide selects a component from
``registry/index.json`` and supplies its data. CSS and the small motion runtime
are inlined so the output can be opened, printed or handed to Folovo without a
build step or a web server.

Example:
    python3 registry/render_deck.py --brief deck.json --out deck.html
    python3 registry/render_deck.py --brief deck.json --check
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))

from components import RENDERERS, render  # noqa: E402
import render_creative  # noqa: E402

SCHEMA = "my-taste.deck-brief/1"
CREATIVE_SCHEMA = "my-taste.creative-brief/1"
DECK_SCHEMAS = (SCHEMA, "my-voice.deck-brief/1")
CREATIVE_SCHEMAS = (CREATIVE_SCHEMA, "my-voice.creative-brief/1")
PAGE_MODES = ("standard", "composition", "custom")


def load_json(path: Path) -> Any:
    return json.loads(path.expanduser().read_text(encoding="utf-8"))


def inline_css() -> str:
    return f"<style>\n{component_css()}\n</style>"


def component_css() -> str:
    css_files = [
        ROOT / "assets" / "themes.css",
        ROOT / "assets" / "deck.css",
        HERE / "components.css",
        ROOT / "assets" / "motion.css",
    ]
    return "\n".join(path.read_text(encoding="utf-8") for path in css_files if path.exists())


def inline_js() -> str:
    js_files = [ROOT / "assets" / "deck.js", ROOT / "assets" / "motion.js"]
    js = "\n".join(path.read_text(encoding="utf-8") for path in js_files if path.exists())
    return f"<script>\n{js}\n</script>"


def validate_brief(brief: Dict[str, Any]) -> List[str]:
    if isinstance(brief, dict) and brief.get("schema") in CREATIVE_SCHEMAS:
        return render_creative.validate_brief(brief)
    problems: List[str] = []
    if brief.get("schema") not in DECK_SCHEMAS:
        problems.append(f"schema 必须是 {SCHEMA} 或 {CREATIVE_SCHEMA}")
    slides = brief.get("slides")
    if not isinstance(slides, list) or not slides:
        problems.append("slides 必须是非空数组")
        return problems
    for index, slide in enumerate(slides, start=1):
        if not isinstance(slide, dict):
            problems.append(f"第 {index} 页不是对象")
            continue
        mode = str(slide.get("mode") or "standard").lower()
        if mode not in PAGE_MODES:
            problems.append(f"第 {index} 页 mode 未知：{mode}")
            continue
        if mode in ("standard", "composition"):
            component = slide.get("component")
            if component not in RENDERERS:
                problems.append(f"第 {index} 页组件不存在：{component}")
            if not isinstance(slide.get("data"), dict):
                problems.append(f"第 {index} 页缺少 data 对象")
        if mode == "custom":
            if not isinstance(slide.get("html"), str) or not slide["html"].strip():
                problems.append(f"第 {index} 页 custom 模式缺少 html")
        if slide.get("theme") not in (None, "", "light", "dark"):
            problems.append(f"第 {index} 页 theme 必须是 light/dark，或留空继承根主题")
    return problems


def _inner_section(html: str) -> str:
    start = html.find(">")
    end = html.rfind("</section>")
    if html.lstrip().startswith("<section") and 0 < start < end:
        return html[start + 1:end]
    return html


def _scoped_css(index: int, css: str) -> str:
    text = str(css or "").strip()
    if not text:
        return ""
    return '@scope ([data-page-index="%d"]) { %s }' % (index, text)


def _page_body(slide: Dict[str, Any], index: int, total: int,
               deck_meta: Dict[str, Any]) -> tuple:
    mode = str(slide.get("mode") or "standard").lower()
    if mode == "custom":
        return str(slide.get("html") or ""), str(slide.get("css") or "")
    data = dict(slide.get("data") or {})
    data.setdefault("brand", deck_meta["brand"])
    component = str(slide["component"])
    rendered = render(component, data, page=index, total=total, deck=deck_meta)
    return _inner_section(rendered), str(slide.get("css") or "")


def _mixed_css() -> str:
    css_files = [
        ROOT / "assets" / "themes.css",
        HERE / "components.css",
        ROOT / "assets" / "motion.css",
    ]
    return "\n".join(path.read_text(encoding="utf-8") for path in css_files if path.exists())


def _render_mixed_deck(brief: Dict[str, Any], slides: List[Dict[str, Any]],
                       deck_meta: Dict[str, Any], theme: str) -> str:
    """One stage runtime for standard, composition and custom pages."""
    total = len(slides)
    creative_slides = []
    css_parts = [_mixed_css()]
    for index, slide in enumerate(slides, start=1):
        body, page_css = _page_body(slide, index, total, deck_meta)
        mode = str(slide.get("mode") or "standard").lower()
        style = slide.get("style") if isinstance(slide.get("style"), dict) else {}
        style_attr = " ".join("--%s:%s;" % (_escape(str(key)), _escape(str(value)))
                              for key, value in style.items())
        creative_slides.append({
            "html": (
                '<div class="page-body" data-page-mode="%s" data-page-index="%d" style="%s">%s</div>'
                % (_escape(mode), index, style_attr, body)
            ),
            "theme": str(slide.get("theme") or ("dark" if theme != "light" else "light")),
        })
        css_parts.append(_scoped_css(index, page_css))
    creative_brief = {
        "schema": CREATIVE_SCHEMA,
        "title": brief.get("title") or "",
        "subtitle": brief.get("subtitle") or "",
        "theme": theme,
        "css": "\n".join(css_parts) + "\n.page-body{height:100%;display:flex;flex-direction:column}",
        "slides": creative_slides,
    }
    return render_creative.render_creative(creative_brief)


def render_deck(brief: Dict[str, Any], theme_override: Optional[str] = None) -> str:
    problems = validate_brief(brief)
    if problems:
        raise ValueError("；".join(problems))
    if brief.get("schema") in CREATIVE_SCHEMAS:
        if theme_override:
            brief = dict(brief, theme=theme_override)
        return render_creative.render_creative(brief)
    theme = theme_override or brief.get("theme") or "executive-editorial"
    deck_meta = {
        "brand": brief.get("brand") or "MY TASTE / DECK",
        "title": brief.get("title") or "",
        "audience": brief.get("audience") or "",
        "date": brief.get("date") or "",
        "source_note": brief.get("source_note") or "",
    }
    slides = brief["slides"]
    if any(str(slide.get("mode") or "standard").lower() != "standard" for slide in slides):
        return _render_mixed_deck(brief, slides, deck_meta, theme)
    total = len(slides)
    rendered = []
    for index, slide in enumerate(slides, start=1):
        data = dict(slide.get("data") or {})
        data.setdefault("brand", deck_meta["brand"])
        component = str(slide["component"])
        slide_html = render(component, data, page=index, total=total, deck=deck_meta)
        # Keep the component identity on the rendered section so the audit and the
        # presenter can see layout repetition without reverse-engineering classes.
        slide_html = slide_html.replace(
            '<section class="slide',
            f'<section data-component="{_escape(component)}" class="slide',
            1,
        )
        rendered.append(slide_html)
    title = brief.get("title") or "my-taste deck"
    subtitle = brief.get("subtitle") or ""
    meta = " · ".join(
        str(value) for value in [brief.get("audience"), brief.get("date")] if value
    )
    return f"""<!doctype html>
<html lang="zh-CN" data-theme="{theme}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{_escape(title)}</title>
<meta name="description" content="{_escape(subtitle)}">
{inline_css()}
</head>
<body class="deck" data-deck="{_escape(brief.get("id") or "deck")}">
<main class="deck-body">
{''.join(rendered)}
</main>
{inline_js()}
</body>
</html>
"""


def _escape(value: str) -> str:
    import html

    return html.escape(str(value or ""), quote=True)


def write_notes(brief: Dict[str, Any], path: Path) -> None:
    lines = [f"# {brief.get('title') or 'Deck'} · 讲者备注", ""]
    if brief.get("subtitle"):
        lines.extend([brief["subtitle"], ""])
    for index, slide in enumerate(brief.get("slides") or [], start=1):
        data = slide.get("data") or {}
        heading = data.get("title") or data.get("statement") or slide.get("component")
        lines.append(f"## {index:02d} · {heading}")
        lines.append("")
        lines.append(f"- 组件：`{slide.get('component')}`")
        if data.get("source"):
            lines.append(f"- 来源：{data['source']}")
        if slide.get("notes"):
            lines.append(f"- 讲述：{slide['notes']}")
        lines.append("")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines), encoding="utf-8")


def write_manifest(brief: Dict[str, Any], path: Path, html_path: Path, theme: str) -> None:
    payload = {
        "schema": "my-taste.deck-manifest/1",
        "title": brief.get("title") or "",
        "theme": theme,
        "slide_count": len(brief.get("slides") or []),
        "components": [slide.get("component") for slide in brief.get("slides") or []],
        "page_modes": (["custom" for _ in brief.get("slides") or []]
                       if brief.get("schema") in CREATIVE_SCHEMAS else
                       [str(slide.get("mode") or "standard").lower()
                        for slide in brief.get("slides") or []]),
        "html": str(html_path),
        "generated_at": brief.get("date") or "",
    }
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("--brief", help="deck brief JSON")
    parser.add_argument("--probe", action="store_true",
                        help="print renderer version, schemas, page modes and executable hash")
    parser.add_argument("--out", help="output HTML path")
    parser.add_argument("--theme", help="override brief theme")
    parser.add_argument("--notes-out", help="write speaker notes Markdown")
    parser.add_argument("--manifest-out", help="write manifest JSON")
    parser.add_argument("--check", action="store_true", help="validate only")
    parser.add_argument("--json", action="store_true", help="print a JSON result")
    args = parser.parse_args(argv)

    if args.probe:
        import hashlib
        manifest = ROOT / "manifest.json"
        version = ""
        if manifest.is_file():
            try:
                version = str(json.loads(manifest.read_text(encoding="utf-8")).get("version") or "")
            except ValueError:
                version = ""
        executable = Path(__file__).resolve()
        print(json.dumps({
            "schema": "my-taste.renderer-probe/1",
            "version": version,
            "schemas": [SCHEMA, CREATIVE_SCHEMA],
            "page_modes": list(PAGE_MODES),
            "executable": str(executable),
            "sha256": "sha256:" + hashlib.sha256(executable.read_bytes()).hexdigest(),
        }, ensure_ascii=False, indent=2))
        return 0
    if not args.brief:
        parser.error("--brief is required unless --probe is used")
    brief_path = Path(args.brief).expanduser().resolve()
    brief = load_json(brief_path)
    problems = validate_brief(brief)
    if args.check:
        if args.json:
            print(json.dumps({"ok": not problems, "problems": problems}, ensure_ascii=False, indent=2))
        else:
            print("OK" if not problems else "\n".join(f"- {item}" for item in problems))
        return 0 if not problems else 1
    if problems:
        print("deck brief 校验失败：", file=sys.stderr)
        for item in problems:
            print(f"- {item}", file=sys.stderr)
        return 2

    out = Path(args.out).expanduser().resolve()
    out.parent.mkdir(parents=True, exist_ok=True)
    html = render_deck(brief, theme_override=args.theme)
    out.write_text(html, encoding="utf-8")
    theme = args.theme or brief.get("theme") or "executive-editorial"
    if args.notes_out:
        write_notes(brief, Path(args.notes_out).expanduser().resolve())
    if args.manifest_out:
        write_manifest(brief, Path(args.manifest_out).expanduser().resolve(), out, theme)
    result = {
        "ok": True,
        "html": str(out),
        "theme": theme,
        "slides": len(brief.get("slides") or []),
        "bytes": out.stat().st_size,
        "components": [slide.get("component") for slide in brief.get("slides") or []],
    }
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print(f"已生成 {out}（{result['slides']} 页，{result['bytes'] // 1024} KB，theme={theme}）")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
