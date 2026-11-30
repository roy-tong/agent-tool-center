#!/usr/bin/env python3
"""Render a deck brief to one self-contained HTML file.

Brief schema: ``my-voice.deck-brief/1``. Each slide selects a component from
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

SCHEMA = "my-voice.deck-brief/1"


def load_json(path: Path) -> Any:
    return json.loads(path.expanduser().read_text(encoding="utf-8"))


def inline_css() -> str:
    css_files = [
        ROOT / "assets" / "themes.css",
        ROOT / "assets" / "deck.css",
        HERE / "components.css",
        ROOT / "assets" / "motion.css",
    ]
    css = "\n".join(path.read_text(encoding="utf-8") for path in css_files if path.exists())
    return f"<style>\n{css}\n</style>"


def inline_js() -> str:
    js_files = [ROOT / "assets" / "deck.js", ROOT / "assets" / "motion.js"]
    js = "\n".join(path.read_text(encoding="utf-8") for path in js_files if path.exists())
    return f"<script>\n{js}\n</script>"


def validate_brief(brief: Dict[str, Any]) -> List[str]:
    problems: List[str] = []
    if brief.get("schema") != SCHEMA:
        problems.append(f"schema 必须是 {SCHEMA}")
    slides = brief.get("slides")
    if not isinstance(slides, list) or not slides:
        problems.append("slides 必须是非空数组")
        return problems
    for index, slide in enumerate(slides, start=1):
        if not isinstance(slide, dict):
            problems.append(f"第 {index} 页不是对象")
            continue
        component = slide.get("component")
        if component not in RENDERERS:
            problems.append(f"第 {index} 页组件不存在：{component}")
        if not isinstance(slide.get("data"), dict):
            problems.append(f"第 {index} 页缺少 data 对象")
    return problems


def render_deck(brief: Dict[str, Any], theme_override: Optional[str] = None) -> str:
    problems = validate_brief(brief)
    if problems:
        raise ValueError("；".join(problems))
    theme = theme_override or brief.get("theme") or "executive-editorial"
    deck_meta = {
        "brand": brief.get("brand") or "MY VOICE / DECK",
        "title": brief.get("title") or "",
        "audience": brief.get("audience") or "",
        "date": brief.get("date") or "",
        "source_note": brief.get("source_note") or "",
    }
    slides = brief["slides"]
    total = len(slides)
    rendered = []
    for index, slide in enumerate(slides, start=1):
        data = dict(slide.get("data") or {})
        data.setdefault("brand", deck_meta["brand"])
        rendered.append(render(str(slide["component"]), data, page=index, total=total, deck=deck_meta))
    title = brief.get("title") or "my-voice deck"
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
        "schema": "my-voice.deck-manifest/1",
        "title": brief.get("title") or "",
        "theme": theme,
        "slide_count": len(brief.get("slides") or []),
        "components": [slide.get("component") for slide in brief.get("slides") or []],
        "html": str(html_path),
        "generated_at": brief.get("date") or "",
    }
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("--brief", required=True, help="deck brief JSON")
    parser.add_argument("--out", help="output HTML path")
    parser.add_argument("--theme", help="override brief theme")
    parser.add_argument("--notes-out", help="write speaker notes Markdown")
    parser.add_argument("--manifest-out", help="write manifest JSON")
    parser.add_argument("--check", action="store_true", help="validate only")
    parser.add_argument("--json", action="store_true", help="print a JSON result")
    args = parser.parse_args(argv)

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
