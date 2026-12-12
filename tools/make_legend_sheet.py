#!/usr/bin/env python3
"""Create colour swatch sheets and CSV templates for map legends."""

from __future__ import annotations

import csv
import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = ROOT / "work" / "legend_sheets"

SHEETS = {
    "political": {
        "palette": ROOT / "palettes" / "political_colors.json",
        "columns": 8,
        "csv_fields": ["id", "color", "pixels", "name", "province"],
    },
    "climate": {
        "palette": ROOT / "palettes" / "climate_colors.json",
        "columns": 6,
        "csv_fields": ["id", "color", "pixels", "climate"],
    },
}

SWATCH_W = 190
SWATCH_H = 110
PADDING = 8
HEADER_H = 28


def load_font(size: int) -> ImageFont.ImageFont:
    candidates = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/liberation2/LiberationSans-Regular.ttf",
    ]
    for path in candidates:
        if Path(path).is_file():
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    font = load_font(13)
    small = load_font(11)

    for name, config in SHEETS.items():
        payload = json.loads(config["palette"].read_text())
        colors = payload["colors"]

        columns = config["columns"]
        rows = (len(colors) + columns - 1) // columns
        width = columns * SWATCH_W + (columns + 1) * PADDING
        height = HEADER_H + rows * SWATCH_H + (rows + 1) * PADDING

        sheet = Image.new("RGB", (width, height), (245, 245, 245))
        draw = ImageDraw.Draw(sheet)
        draw.text((PADDING, PADDING), f"{name.title()} legend - {len(colors)} colours", fill=(0, 0, 0), font=font)

        for index, entry in enumerate(colors):
            col = index % columns
            row = index // columns
            x = PADDING + col * (SWATCH_W + PADDING)
            y = HEADER_H + PADDING + row * (SWATCH_H + PADDING)

            rgb = tuple(entry["rgb"])
            draw.rectangle((x, y, x + SWATCH_W - 1, y + 55), fill=rgb, outline=(0, 0, 0))
            draw.text((x + 3, y + 60), f"#{index:03d}  {entry['color']}", fill=(0, 0, 0), font=font)
            draw.text((x + 3, y + 78), f"pixels: {entry['pixels']}", fill=(60, 60, 60), font=small)

        sheet_path = OUT_DIR / f"{name}_swatches.png"
        sheet.save(sheet_path)
        print(f"Wrote {sheet_path}")

        csv_path = OUT_DIR / f"{name}_legend.csv"
        with csv_path.open("w", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=config["csv_fields"])
            writer.writeheader()
            for index, entry in enumerate(colors):
                row = {
                    "id": index,
                    "color": entry["color"],
                    "pixels": entry["pixels"],
                }
                for field in config["csv_fields"]:
                    row.setdefault(field, "")
                writer.writerow(row)
        print(f"Wrote {csv_path}")


if __name__ == "__main__":
    main()
