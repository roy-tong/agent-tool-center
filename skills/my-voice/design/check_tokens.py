#!/usr/bin/env python3
"""Verify assets/themes.css against design/tokens.json and WCAG contrast.

Usage:
    python3 design/check_tokens.py

Checks:
1. Every theme in tokens.json exists in themes.css with identical color values.
2. Text/background pairs meet the thresholds below.
3. Data colors are distinguishable from the background for graphic marks.

Exit code 1 if any token mismatch or contrast failure is found.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

from build_tokens import COLOR_KEYS, THEMES, read_declarations

ROOT = Path(__file__).resolve().parents[1]
TOKENS = ROOT / "design" / "tokens.json"

# (foreground, background, minimum ratio, what it covers)
CONTRAST_PAIRS = [
    ("ink", "bg", 7.0, "body text"),
    ("ink-2", "bg", 4.5, "secondary text"),
    ("ink-3", "bg", 4.5, "source / metadata"),
    ("accent", "bg", 4.5, "accent text"),
    ("accent-ink", "accent", 4.5, "text on accent"),
    ("cover-ink", "cover-bg", 7.0, "cover text"),
    ("cover-ink-2", "cover-bg", 4.5, "cover secondary text"),
    ("cover-accent", "cover-bg", 3.0, "cover accent / large text"),
    ("success", "bg", 4.5, "success label"),
    ("warning", "bg", 4.5, "warning label"),
    ("danger", "bg", 4.5, "danger label"),
    ("info", "bg", 4.5, "info label"),
    ("data-1", "bg", 3.0, "data mark"),
    ("data-2", "bg", 3.0, "data mark"),
    ("data-3", "bg", 3.0, "data mark"),
    ("data-4", "bg", 3.0, "data mark"),
    ("data-5", "bg", 3.0, "data mark"),
]


def hex_rgb(value: str) -> tuple[float, float, float]:
    value = value.strip()
    if not value.startswith("#"):
        raise ValueError(f"not a hex color: {value}")
    raw = value[1:]
    if len(raw) == 3:
        raw = "".join(ch * 2 for ch in raw)
    if len(raw) != 6:
        raise ValueError(f"not a 6-digit hex color: {value}")
    return tuple(int(raw[i:i + 2], 16) / 255 for i in (0, 2, 4))


def luminance(rgb: tuple[float, float, float]) -> float:
    def channel(c: float) -> float:
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4

    r, g, b = (channel(c) for c in rgb)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(fg: str, bg: str) -> float:
    l1, l2 = sorted((luminance(hex_rgb(fg)), luminance(hex_rgb(bg))), reverse=True)
    return (l1 + 0.05) / (l2 + 0.05)


def main() -> int:
    css = read_declarations()
    data = json.loads(TOKENS.read_text())
    token_themes = data["color"]["themes"]

    failures = 0

    for name in THEMES:
        print(f"\n{name}")
        if name not in css:
            print("  FAIL: theme missing from themes.css")
            failures += 1
            continue
        if name not in token_themes:
            print("  FAIL: theme missing from tokens.json")
            failures += 1
            continue

        mismatches = []
        for key in COLOR_KEYS:
            css_value = css[name].get(key, "").lower()
            token_value = str(token_themes[name].get(key, {}).get("$value", "")).lower()
            if css_value != token_value:
                mismatches.append(f"{key}: css {css_value or '—'} / token {token_value or '—'}")
        if mismatches:
            failures += 1
            print(f"  TOKEN MISMATCH ({len(mismatches)})")
            for item in mismatches:
                print(f"    - {item}")
        else:
            print(f"  tokens OK ({len(COLOR_KEYS)})")

        values = css[name]
        theme_failures = []
        for fg, bg, minimum, label in CONTRAST_PAIRS:
            if fg not in values or bg not in values:
                theme_failures.append(f"{label}: missing {fg}/{bg}")
                continue
            ratio = contrast(values[fg], values[bg])
            if ratio < minimum:
                theme_failures.append(
                    f"{label}: {fg} on {bg} = {ratio:.2f}:1 < {minimum:.1f}:1"
                )
        if theme_failures:
            failures += 1
            print(f"  CONTRAST FAIL ({len(theme_failures)})")
            for item in theme_failures:
                print(f"    - {item}")
        else:
            ratios = [contrast(values[fg], values[bg]) for fg, bg, _, _ in CONTRAST_PAIRS]
            print(f"  contrast OK ({len(CONTRAST_PAIRS)} pairs, min {min(ratios):.2f}:1)")

    print(f"\nSummary: {len(THEMES)} themes, {failures} theme(s) with failures")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
