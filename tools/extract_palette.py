#!/usr/bin/env python3
"""Extract colour tables from the source maps.

The tables are data for the future palette mapping step. They do not assign
climate or region IDs yet.
"""

from __future__ import annotations

import json
from collections import Counter
from pathlib import Path

import numpy as np
from PIL import Image

Image.MAX_IMAGE_PIXELS = None

ROOT = Path(__file__).resolve().parents[1]

SOURCES = {
    "political": ROOT / "source" / "political" / "new_political.png",
    "climate": ROOT / "source" / "climate" / "New_Biomes.png",
}


def hex_color(rgb: tuple[int, int, int]) -> str:
    return "#{:02x}{:02x}{:02x}".format(*rgb)


def main() -> None:
    out_dir = ROOT / "palettes"
    out_dir.mkdir(parents=True, exist_ok=True)

    for name, path in SOURCES.items():
        image = Image.open(path).convert("RGBA")
        pixels = np.asarray(image)

        alpha = pixels[:, :, 3] > 0
        white = (
            (pixels[:, :, 0] > 245)
            & (pixels[:, :, 1] > 245)
            & (pixels[:, :, 2] > 245)
        )
        land = alpha & ~white

        colors = pixels[land][:, :3]
        counts = Counter(map(tuple, colors.tolist()))

        entries = [
            {"color": hex_color(rgb), "rgb": list(rgb), "pixels": count}
            for rgb, count in counts.most_common()
        ]

        payload = {
            "source": str(path.relative_to(ROOT)),
            "image_size": list(image.size),
            "land_pixels": int(land.sum()),
            "unique_colors": len(entries),
            "colors": entries,
        }

        out_path = out_dir / f"{name}_colors.json"
        out_path.write_text(json.dumps(payload, indent=2) + "\n")
        print(f"{path.name}: {len(entries)} colours -> {out_path.name}")


if __name__ == "__main__":
    main()
