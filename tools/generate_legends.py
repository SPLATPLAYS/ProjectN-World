#!/usr/bin/env python3
"""Generate stable political and climate legends for the imported world.

The political colors already named in ``political.csv`` keep their IDs and
names. Remaining opaque colors receive deterministic placeholder rows so every
land pixel can be encoded without silently falling back to region 0.
"""

from __future__ import annotations

import csv
from pathlib import Path

import numpy as np
from PIL import Image

from world_config import BACKGROUND_COLOR

Image.MAX_IMAGE_PIXELS = None

ROOT = Path(__file__).resolve().parents[1]
POLITICAL = ROOT / "source" / "political" / "new_political.png"
POLITICAL_INPUT = ROOT / "source" / "political" / "political_legend.csv"
if not POLITICAL_INPUT.is_file():
    POLITICAL_INPUT = ROOT / "source" / "political" / "political.csv"
POLITICAL_OUT = ROOT / "source" / "political" / "political_legend.csv"
BIOMES = ROOT / "source" / "climate" / "New_Biomes.png"
CLIMATE_OUT = ROOT / "source" / "climate" / "climate_legend.csv"

# Provisional mapping for the simplified nine-colour biome source. These names
# can be edited without changing tile encoding.
CLIMATE_MAP = {
    (0xbe, 0xa7, 0x8f): ("Steppes", 232),
    (0x00, 0xbe, 0x01): ("Woodlands", 231),
    (0x75, 0x9b, 0x8e): ("Swamp", 228),
    (0xc0, 0x8f, 0xbf): ("Mountain", 226),
    (0x00, 0x98, 0x19): ("Rainforest", 227),
    (0xe6, 0xc3, 0xe6): ("MountainWoods", 230),
    (0xd9, 0xd9, 0xd9): ("Subtropical", 229),
    (0xff, 0xff, 0xff): ("Desert", 224),
    (0xb4, 0xb4, 0xb4): ("Maquis", 233),
}


def hex_color(rgb: tuple[int, int, int]) -> str:
    return "#{:02x}{:02x}{:02x}".format(*rgb)


def opaque_colors(path: Path) -> tuple[np.ndarray, dict[tuple[int, int, int], int]]:
    pixels = np.asarray(Image.open(path).convert("RGBA"))
    rgb = pixels[:, :, :3]
    background = np.all(rgb == np.array(BACKGROUND_COLOR, dtype=np.uint8), axis=2)
    land = (pixels[:, :, 3] > 127) & ~background
    colors = rgb[land]
    unique, counts = np.unique(colors, axis=0, return_counts=True)
    result = {
        (int(c[0]), int(c[1]), int(c[2])): int(n)
        for c, n in zip(unique, counts)
    }
    return pixels, result


def main() -> None:
    _, counts = opaque_colors(POLITICAL)

    rows = []
    used_ids = set()
    used_colors = set()
    with POLITICAL_INPUT.open(newline="") as stream:
        for row in csv.DictReader(stream):
            rid = int(row["id"])
            color = row["color"].lower()
            rgb = tuple(int(color[i : i + 2], 16) for i in (1, 3, 5))
            if rgb not in counts:
                continue
            rows.append(
                {
                    "id": rid,
                    "color": color,
                    "pixels": counts[rgb],
                    "name": row["name"],
                    "province": row["province"],
                }
            )
            used_ids.add(rid)
            used_colors.add(rgb)

    next_id = max(used_ids) + 1
    remaining = sorted(
        (rgb for rgb in counts if rgb not in used_colors),
        key=lambda rgb: (-counts[rgb], rgb),
    )
    for rgb in remaining:
        while next_id in used_ids:
            next_id += 1
        rows.append(
            {
                "id": next_id,
                "color": hex_color(rgb),
                "pixels": counts[rgb],
                "name": f"Region {next_id}",
                "province": "Unknown",
            }
        )
        used_ids.add(next_id)
        next_id += 1

    rows.sort(key=lambda row: row["id"])
    POLITICAL_OUT.parent.mkdir(parents=True, exist_ok=True)
    with POLITICAL_OUT.open("w", newline="") as stream:
        writer = csv.DictWriter(
            stream, fieldnames=["id", "color", "pixels", "name", "province"]
        )
        writer.writeheader()
        writer.writerows(rows)

    _, biome_counts = opaque_colors(BIOMES)
    missing = sorted(set(biome_counts) - set(CLIMATE_MAP))
    extra = sorted(set(CLIMATE_MAP) - set(biome_counts))
    if missing or extra:
        raise SystemExit(f"Biome legend mismatch: missing={missing} extra={extra}")

    with CLIMATE_OUT.open("w", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(["color", "pixels", "climate", "value"])
        for rgb in sorted(biome_counts, key=lambda c: (-biome_counts[c], c)):
            climate, value = CLIMATE_MAP[rgb]
            writer.writerow([hex_color(rgb), biome_counts[rgb], climate, value])

    print(f"Wrote {POLITICAL_OUT} ({len(rows)} regions)")
    print(f"Wrote {CLIMATE_OUT} ({len(biome_counts)} climates)")


if __name__ == "__main__":
    main()
