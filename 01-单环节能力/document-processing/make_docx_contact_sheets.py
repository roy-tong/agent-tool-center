from __future__ import annotations

import argparse
import math
import shutil
import subprocess
from pathlib import Path
from typing import List, Optional

from PIL import Image, ImageDraw, ImageFont


def natural_page_key(path: Path) -> int:
    return int(path.stem.split("-")[-1])


def montage_command() -> Optional[List[str]]:
    if shutil.which("magick"):
        return ["magick", "montage"]
    if shutil.which("montage"):
        return ["montage"]
    return None


def montage_batch(batch: list[Path], output: Path, columns: int, rows: int,
                  page_width: int, executable: list[str]) -> None:
    command = executable + [
        "-background", "#e6e7e9", "-fill", "#111111", "-pointsize", "14",
        "-geometry", f"{page_width}x+24+24", "-tile", f"{columns}x{rows}",
    ]
    for page in batch:
        command.extend(["-label", page.stem, str(page)])
    command.append(str(output))
    completed = subprocess.run(command, capture_output=True, text=True)
    if completed.returncode != 0:
        raise RuntimeError(f"ImageMagick montage failed: {completed.stderr.strip()[-500:]}")


def pillow_batch(batch: list[Path], output: Path, columns: int, rows: int,
                 page_width: int) -> None:
    rendered: list[tuple[Path, Image.Image]] = []
    max_height = 0
    for page in batch:
        image = Image.open(page).convert("RGB")
        height = round(image.height * page_width / image.width)
        image = image.resize((page_width, height), Image.Resampling.LANCZOS)
        rendered.append((page, image))
        max_height = max(max_height, height)

    margin = 24
    label_height = 28
    sheet_width = margin + columns * (page_width + margin)
    cell_height = label_height + max_height + margin
    sheet_height = margin + rows * cell_height
    sheet = Image.new("RGB", (sheet_width, sheet_height), "#e6e7e9")
    draw = ImageDraw.Draw(sheet)
    font = ImageFont.load_default()
    for index, (page, image) in enumerate(rendered):
        row, col = divmod(index, columns)
        x = margin + col * (page_width + margin)
        y = margin + row * cell_height
        draw.text((x, y), page.stem, fill="#111111", font=font)
        sheet.paste(image, (x, y + label_height))
    sheet.save(output, quality=92)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("render_dir", type=Path)
    parser.add_argument("--columns", type=int, default=2)
    parser.add_argument("--rows", type=int, default=2)
    parser.add_argument("--page-width", type=int, default=700)
    parser.add_argument("--engine", choices=("auto", "montage", "pillow"), default="auto")
    args = parser.parse_args()
    if min(args.columns, args.rows, args.page_width) < 1:
        raise SystemExit("columns, rows, and page-width must be positive integers")

    pages = sorted(args.render_dir.glob("page-*.png"), key=natural_page_key)
    if not pages:
        raise SystemExit(f"No rendered pages found in {args.render_dir}")
    executable = montage_command()
    if args.engine == "montage" and not executable:
        raise SystemExit("ImageMagick is required: brew install imagemagick")
    engine = "montage" if executable and args.engine in ("auto", "montage") else "pillow"

    out_dir = args.render_dir / "contact_sheets"
    out_dir.mkdir(exist_ok=True)
    batch_size = args.columns * args.rows
    for batch_no in range(math.ceil(len(pages) / batch_size)):
        batch = pages[batch_no * batch_size: (batch_no + 1) * batch_size]
        output = out_dir / f"sheet-{batch_no + 1:02d}.png"
        if engine == "montage":
            montage_batch(batch, output, args.columns, args.rows, args.page_width, executable)
        else:
            pillow_batch(batch, output, args.columns, args.rows, args.page_width)
        print(output)


if __name__ == "__main__":
    main()
