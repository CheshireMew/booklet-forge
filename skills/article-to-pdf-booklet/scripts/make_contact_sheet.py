#!/usr/bin/env python3
"""Create contact sheets for image folders so screenshots can be mapped to steps."""

from __future__ import annotations

import argparse
from pathlib import Path

from PIL import Image, ImageDraw


IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".webp"}


def collect_images(folder: Path) -> list[Path]:
    return sorted(path for path in folder.rglob("*") if path.suffix.lower() in IMAGE_EXTS)


def make_sheet(images: list[Path], out_path: Path, cols: int, cell_w: int, cell_h: int) -> None:
    rows = max(1, (len(images) + cols - 1) // cols)
    sheet = Image.new("RGB", (cols * cell_w, rows * cell_h), "white")
    draw = ImageDraw.Draw(sheet)

    for index, path in enumerate(images):
        with Image.open(path) as original:
            image = original.convert("RGB")
            size = original.size
        image.thumbnail((cell_w - 20, cell_h - 50))
        x = (index % cols) * cell_w + 10
        y = (index // cols) * cell_h + 36
        label = f"{path.name} {size[0]}x{size[1]}"
        draw.text((x, y - 28), label, fill=(0, 0, 0))
        sheet.paste(image, (x, y))

    out_path.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out_path, quality=92)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folders", nargs="+", type=Path, help="Folders to scan for images")
    parser.add_argument("--out", type=Path, default=Path("contact-sheets"), help="Output folder")
    parser.add_argument("--cols", type=int, default=3)
    parser.add_argument("--cell-width", type=int, default=280)
    parser.add_argument("--cell-height", type=int, default=230)
    args = parser.parse_args()

    for folder in args.folders:
        images = collect_images(folder)
        if not images:
            print(f"no images: {folder}")
            continue
        out_path = args.out / f"{folder.name}-contact-sheet.jpg"
        make_sheet(images, out_path, args.cols, args.cell_width, args.cell_height)
        print(out_path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
