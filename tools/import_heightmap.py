#!/usr/bin/env python3
"""Convert the source heightmap into ProjectN woods tiles."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np
from PIL import Image

Image.MAX_IMAGE_PIXELS = None

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "source" / "heightmap" / "HoN_Tamriel_v3.png"

SOURCE_SIZE = (15000, 8000)
TARGET_SIZE = (15040, 8000)
TILE_DIM = 64
LARGE_SCALE = 5
TILE_X = TARGET_SIZE[0] // TILE_DIM
TILE_Y = TARGET_SIZE[1] // TILE_DIM
ALPHA_LAND_THRESHOLD = 127


def load_heightmap() -> Image.Image:
    image = Image.open(SOURCE).convert("RGBA")
    if image.size != SOURCE_SIZE:
        raise SystemExit(f"{SOURCE} is {image.size}, expected {SOURCE_SIZE}")

    alpha = np.asarray(image.getchannel("A"))
    gray = np.asarray(image.getchannel("R")).copy()
    gray[alpha <= ALPHA_LAND_THRESHOLD] = 0

    padded = np.zeros((TARGET_SIZE[1], TARGET_SIZE[0]), dtype=np.uint8)
    padded[:, : SOURCE_SIZE[0]] = gray
    return Image.fromarray(padded, mode="L")


def save_tile(heightmap: Image.Image, x: int, y: int, out_dir: Path, large: bool) -> None:
    left = x * TILE_DIM
    top = y * TILE_DIM
    tile = heightmap.crop((left, top, left + TILE_DIM, top + TILE_DIM))

    small_path = out_dir / f"woods_{x}_{y}.png"
    tile.convert("RGBA").save(small_path)

    if large:
        large_tile = tile.resize(
            (TILE_DIM * LARGE_SCALE, TILE_DIM * LARGE_SCALE),
            Image.Resampling.BICUBIC,
        )
        large_tile.convert("RGBA").save(out_dir / f"woodsLarge_{x}_{y}.png")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, default=ROOT / "work" / "tiles")
    parser.add_argument("--tiles", help="Comma-separated x,y pairs, e.g. 140,57;141,57")
    parser.add_argument("--limit", type=int, default=0, help="Stop after this many tiles")
    parser.add_argument("--no-large", action="store_true", help="Skip woodsLarge tiles")
    parser.add_argument("--preview", action="store_true", help="Write a stitched preview for the selected tiles")
    args = parser.parse_args()

    out_dir = args.output
    out_dir.mkdir(parents=True, exist_ok=True)

    print(f"Loading {SOURCE.name}...", flush=True)
    heightmap = load_heightmap()

    if args.tiles:
        tiles = []
        for pair in args.tiles.split(";"):
            x, y = (int(part) for part in pair.split(","))
            tiles.append((x, y))
    else:
        tiles = [(x, y) for y in range(TILE_Y) for x in range(TILE_X)]

    if args.limit:
        tiles = tiles[: args.limit]

    print(f"Writing {len(tiles)} tile(s) to {out_dir}", flush=True)
    for index, (x, y) in enumerate(tiles, start=1):
        if not (0 <= x < TILE_X and 0 <= y < TILE_Y):
            print(f"Skipping out-of-range tile {x},{y}", flush=True)
            continue
        save_tile(heightmap, x, y, out_dir, not args.no_large)
        if index % 500 == 0 or index == len(tiles):
            print(f"  {index}/{len(tiles)}", flush=True)

    if args.preview and args.tiles:
        xs = [x for x, _ in tiles]
        ys = [y for _, y in tiles]
        min_x, max_x = min(xs), max(xs)
        min_y, max_y = min(ys), max(ys)
        width = (max_x - min_x + 1) * TILE_DIM
        height = (max_y - min_y + 1) * TILE_DIM
        preview = Image.new("L", (width, height), 0)
        for x, y in tiles:
            tile = Image.open(out_dir / f"woods_{x}_{y}.png")
            preview.paste(tile, ((x - min_x) * TILE_DIM, (y - min_y) * TILE_DIM))
        preview_path = out_dir / "preview.png"
        preview.save(preview_path)
        print(f"Wrote {preview_path}", flush=True)


if __name__ == "__main__":
    main()
