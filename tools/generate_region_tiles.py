#!/usr/bin/env python3
"""Build mapDict.json (region -> tile indices) from politic tiles."""

from __future__ import annotations

import json
from collections import defaultdict
from pathlib import Path

import numpy as np
from PIL import Image

from world_config import MAP_OUT, TILE_X, TILE_Y

TILES = MAP_OUT / "Tiles"
OUT = MAP_OUT / "mapDict.json"


def decode_region(r: int, g: int, b: int) -> int:
    if r == g == b:
        value = g
    elif g == 255 and b == 255:
        value = g + r
    elif r == 255 and b == 255:
        value = g + 509
    else:
        value = 0
    return 31 if value == 0 else value - 128


def main() -> None:
    regions: dict[int, set[int]] = defaultdict(set)
    missing = 0
    for y in range(TILE_Y):
        for x in range(TILE_X):
            path = TILES / f"politic_{x}_{y}.png"
            if not path.is_file():
                missing += 1
                continue
            tile = np.asarray(Image.open(path).convert("RGBA"))
            opaque = tile[:, :, 3] > 0
            colors = np.unique(tile[opaque].reshape(-1, 4), axis=0)
            for color in colors:
                region = decode_region(*map(int, color[:3]))
                regions[region].add(x + y * TILE_X)

    payload = {str(region): sorted(tiles) for region, tiles in sorted(regions.items())}
    OUT.write_text(json.dumps(payload) + "\n")
    print(f"Wrote {OUT} with {len(payload)} regions; missing tiles={missing}")


if __name__ == "__main__":
    main()
