#!/usr/bin/env python3
"""Generate design/tokens.json from assets/themes.css.

The CSS is the runtime source; tokens.json is the machine-readable mirror used
by design tools and agents. Run this after changing a theme, then run
check_tokens.py to verify parity and contrast.

Usage:
    python3 design/build_tokens.py
"""

from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
THEMES_CSS = ROOT / "assets" / "themes.css"
OUT = ROOT / "design" / "tokens.json"

THEMES = [
    "executive-editorial",
    "venture-narrative",
    "product-minimalism",
    "technical-precision",
    "research-intelligence",
    "brand-keynote",
    "gallery-monolith",
    "runway-monochrome",
    "maison-oxblood",
]

COLOR_KEYS = [
    "bg", "surface", "surface-2", "ink", "ink-2", "ink-3", "line",
    "accent", "accent-ink", "accent-soft",
    "data-1", "data-2", "data-3", "data-4", "data-5",
    "cover-bg", "cover-ink", "cover-ink-2", "cover-line", "cover-accent",
    "success", "warning", "danger", "info",
]

THEME_BLOCK = re.compile(r'\[data-theme="([^"]+)"\]\s*\{(.*?)\}', re.DOTALL)
DECL = re.compile(r"--([a-z0-9-]+)\s*:\s*([^;]+);")


def read_declarations() -> dict[str, dict[str, str]]:
    css = THEMES_CSS.read_text()
    themes: dict[str, dict[str, str]] = {}
    for theme, body in THEME_BLOCK.findall(css):
        bucket = themes.setdefault(theme, {})
        for key, value in DECL.findall(body):
            bucket[key.strip()] = value.strip()
    return themes


def color_tokens(values: dict[str, str], name: str) -> dict[str, dict]:
    missing = [key for key in COLOR_KEYS if key not in values]
    if missing:
        raise SystemExit(f"{name}: missing tokens: {', '.join(missing)}")
    return {
        key: {"$type": "color", "$value": values[key]}
        for key in COLOR_KEYS
    }


def main() -> None:
    declarations = read_declarations()
    themes = {
        name: color_tokens(declarations[name], name)
        for name in THEMES
    }
    radius = {
        name: {
            "$type": "dimension",
            "$value": declarations[name].get("radius", "2px"),
        }
        for name in THEMES
    }

    data = {
        "$schema": "https://design-tokens.github.io/community-group/format/",
        "name": "my-taste deck system",
        "version": "2.6.0",
        "color": {
            "themes": themes,
        },
        "typography": {
            "family": {
                "sans": {"$type": "fontFamily", "$value": [
                    "PingFang SC", "Hiragino Sans GB", "Noto Sans SC",
                    "Source Han Sans SC", "Microsoft YaHei", "system-ui", "sans-serif",
                ]},
                "serif": {"$type": "fontFamily", "$value": [
                    "Songti SC", "Noto Serif SC", "Source Han Serif SC", "Georgia", "serif",
                ]},
                "mono": {"$type": "fontFamily", "$value": [
                    "SF Mono", "JetBrains Mono", "Menlo", "Consolas", "monospace",
                ]},
            },
            "scale": {
                "display": {"$type": "dimension", "$value": "96px"},
                "headline": {"$type": "dimension", "$value": "50px"},
                "subhead": {"$type": "dimension", "$value": "34px"},
                "lead": {"$type": "dimension", "$value": "24px"},
                "body": {"$type": "dimension", "$value": "19px"},
                "small": {"$type": "dimension", "$value": "16px"},
                "label": {"$type": "dimension", "$value": "14px"},
                "source": {"$type": "dimension", "$value": "14px"},
            },
            "weight": {
                "regular": {"$type": "fontWeight", "$value": 400},
                "medium": {"$type": "fontWeight", "$value": 500},
                "semibold": {"$type": "fontWeight", "$value": 600},
                "bold": {"$type": "fontWeight", "$value": 700},
            },
        },
        "spacing": {
            "slide-x": {"$type": "dimension", "$value": "88px"},
            "slide-y": {"$type": "dimension", "$value": "68px"},
            "gutter": {"$type": "dimension", "$value": "24px"},
            "section": {"$type": "dimension", "$value": "48px"},
            "stack": {"$type": "dimension", "$value": "24px"},
        },
        "radius": radius,
        "motion": {
            "duration": {
                "fast": {"$type": "duration", "$value": "200ms"},
                "base": {"$type": "duration", "$value": "300ms"},
                "slow": {"$type": "duration", "$value": "500ms"},
                "chart": {"$type": "duration", "$value": "560ms"},
            },
            "easing": {
                "standard": {"$type": "cubicBezier", "$value": [0.2, 0.7, 0.2, 1]},
            },
        },
    }

    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n")
    print(f"Wrote {OUT.relative_to(ROOT)} — {len(THEMES)} themes, {len(COLOR_KEYS)} color tokens each")


if __name__ == "__main__":
    main()
