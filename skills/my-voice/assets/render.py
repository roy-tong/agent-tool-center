#!/usr/bin/env python3
"""Render HTML deck slides to PNG/PDF with local Chrome and audit geometry.

Examples:
    python3 assets/render.py assets/layouts --out /tmp/deck-png --format png
    python3 assets/render.py assets/layouts/evidence.html --audit
    python3 assets/render.py assets/layouts --out /tmp/deck-pdf --format pdf

PNG captures the 1600x900 viewport, so use one slide per HTML file. PDF prints
all slides in a file. Audit mode adds ?audit=1, reads the JSON emitted by deck.js,
and exits non-zero when overflow, footer overlap, or text below 12px is found.
"""

from __future__ import annotations

import argparse
import html
import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from urllib.parse import urlencode


CHROME_CANDIDATES = [
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    "/Applications/Chromium.app/Contents/MacOS/Chromium",
    "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
    "/usr/bin/google-chrome",
    "/usr/bin/google-chrome-stable",
    "/usr/bin/chromium",
    "/usr/bin/chromium-browser",
    "google-chrome",
    "chromium",
    "msedge",
]

AUDIT_RE = re.compile(
    r'<script(?=[^>]*id="deck-audit")(?=[^>]*type="application/json")[^>]*>(.*?)</script>',
    re.DOTALL | re.IGNORECASE,
)


def find_chrome() -> str:
    for candidate in CHROME_CANDIDATES:
        if candidate and Path(candidate).exists():
            return candidate
        resolved = shutil.which(candidate) if "/" not in candidate else None
        if resolved:
            return resolved
    raise SystemExit(
        "Chrome/Chromium not found. Install Chrome or pass --chrome /path/to/browser."
    )


def collect_files(targets: list[str]) -> list[Path]:
    files: list[Path] = []
    for target in targets:
        path = Path(target).expanduser().resolve()
        if path.is_file() and path.suffix.lower() in {".html", ".htm"}:
            files.append(path)
        elif path.is_dir():
            files.extend(sorted(p for p in path.glob("*.html")))
        else:
            raise SystemExit(f"Not an HTML file or directory: {target}")
    if not files:
        raise SystemExit("No HTML files found.")
    return files


def file_url(path: Path, params: dict[str, str]) -> str:
    url = path.as_uri()
    if params:
        url += "?" + urlencode(params)
    return url


def chrome_base(chrome: str, profile: str) -> list[str]:
    return [
        chrome,
        "--headless=new",
        "--disable-gpu",
        "--hide-scrollbars",
        "--no-first-run",
        "--no-default-browser-check",
        f"--user-data-dir={profile}",
        "--force-device-scale-factor=1",
        "--window-size=1600,900",
        "--virtual-time-budget=2200",
        "--run-all-compositor-stages-before-draw",
    ]


def run(cmd: list[str], what: str) -> subprocess.CompletedProcess[str]:
    result = subprocess.run(cmd, capture_output=True, text=True, timeout=90)
    if result.returncode != 0:
        detail = (result.stderr or result.stdout).strip().splitlines()
        tail = "\n".join(detail[-6:]) if detail else "no output"
        raise SystemExit(f"{what} failed (exit {result.returncode}):\n{tail}")
    return result


def render_one(
    chrome: str,
    source: Path,
    out_dir: Path,
    fmt: str,
    theme: str | None,
) -> Path:
    params = {"static": "1"}
    if theme:
        params["theme"] = theme
    url = file_url(source, params)
    suffix = ".png" if fmt == "png" else ".pdf"
    target = out_dir / f"{source.stem}{suffix}"

    with tempfile.TemporaryDirectory(prefix="myvoice-render-") as profile:
        cmd = chrome_base(chrome, profile)
        if fmt == "png":
            cmd.append(f"--screenshot={target}")
        else:
            cmd.extend(["--no-pdf-header-footer", f"--print-to-pdf={target}"])
        cmd.append(url)
        run(cmd, f"Render {source.name} -> {target.name}")

    if not target.exists() or target.stat().st_size == 0:
        raise SystemExit(f"Render produced no file: {target}")
    return target


def audit_one(chrome: str, source: Path, theme: str | None) -> dict:
    params = {"audit": "1", "static": "1"}
    if theme:
        params["theme"] = theme
    url = file_url(source, params)

    with tempfile.TemporaryDirectory(prefix="myvoice-audit-") as profile:
        cmd = chrome_base(chrome, profile)
        cmd.append("--dump-dom")
        cmd.append(url)
        result = run(cmd, f"Audit {source.name}")

    match = AUDIT_RE.search(result.stdout)
    if not match:
        raise SystemExit(
            f"Audit JSON missing for {source.name}. Check that deck.js is loaded and ?audit=1 works."
        )
    payload = json.loads(html.unescape(match.group(1)))
    return payload


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("targets", nargs="+", help="HTML files or directories")
    parser.add_argument("--out", default="rendered", help="Output directory (default: ./rendered)")
    parser.add_argument("--format", choices=["png", "pdf"], default="png")
    parser.add_argument("--audit", action="store_true", help="Run geometry audit instead of rendering")
    parser.add_argument("--theme", help="Override data-theme, e.g. venture-narrative")
    parser.add_argument("--chrome", help="Path to Chrome/Chromium executable")
    args = parser.parse_args()

    chrome = args.chrome or find_chrome()
    files = collect_files(args.targets)

    if args.audit:
        failures = 0
        for source in files:
            payload = audit_one(chrome, source, args.theme)
            issues = payload.get("issues", [])
            if issues:
                failures += 1
                print(f"FAIL {source.name}  theme={payload.get('theme')}  issues={len(issues)}")
                for issue in issues:
                    where = issue.get("rect") or {}
                    print(
                        f"  - slide {issue.get('slide')}: {issue.get('type')} "
                        f"({issue.get('text', '')!r}) {where}"
                    )
            else:
                print(f"OK   {source.name}  theme={payload.get('theme')}")
        print(f"\nAudited {len(files)} file(s); {failures} with issues.")
        return 1 if failures else 0

    out_dir = Path(args.out).expanduser().resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    for source in files:
        target = render_one(chrome, source, out_dir, args.format, args.theme)
        print(f"{source.name} -> {target}  ({target.stat().st_size // 1024} KB)")
    print(f"\nRendered {len(files)} file(s) to {out_dir}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
