#!/usr/bin/env python3
"""Generate political/climate tiles for the 6464x4992 ProjectN world."""

from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path

import numpy as np
from PIL import Image

from world_config import (
    BACKGROUND_COLOR,
    CLIMATE,
    CLIMATE_LEGEND,
    LOCATIONS_OUT,
    MAP_OUT,
    POLITICAL,
    POLITICAL_LEGEND,
    SOURCE_SIZE,
    TARGET_SIZE,
    TILE_DIM,
    TILE_X,
    TILE_Y,
    TILES_OUT,
)

Image.MAX_IMAGE_PIXELS = None


def pad_transparent(image: Image.Image) -> Image.Image:
    if image.size != SOURCE_SIZE:
        raise SystemExit(f"Unexpected source size {image.size}")
    padded = Image.new("RGBA", TARGET_SIZE, (*BACKGROUND_COLOR, 255))
    padded.paste(image.convert("RGBA"), (0, 0))
    return padded

def is_background(rgb: np.ndarray) -> np.ndarray:
    return np.all(rgb == np.array(BACKGROUND_COLOR, dtype=np.uint8), axis=2)


def color_key(pixel: tuple[int, int, int]) -> str:
    return "#{:02x}{:02x}{:02x}".format(*pixel)


def read_color_legend(path: Path, key_field: str = "id") -> dict[tuple[int, int, int], int]:
    lookup = {}
    with path.open(newline="") as stream:
        for row in csv.DictReader(stream):
            color = row["color"].lower()
            rgb = tuple(int(color[i : i + 2], 16) for i in (1, 3, 5))
            lookup[rgb] = int(row[key_field])
    return lookup


def write_tiles(
    image: Image.Image,
    lookup: dict[tuple[int, int, int], int],
    kind: str,
    out_dir: Path,
    tiles: list[tuple[int, int]] | None = None,
) -> None:
    pixels = np.asarray(image)
    selected = tiles or [(x, y) for y in range(TILE_Y) for x in range(TILE_X)]
    for x, y in selected:
        tile = pixels[
            y * TILE_DIM : (y + 1) * TILE_DIM,
            x * TILE_DIM : (x + 1) * TILE_DIM,
        ]
        rgb = tile[:, :, :3]
        water = (tile[:, :, 3] == 0) | is_background(rgb)

        flat = rgb.reshape(-1, 3)
        keys = (
            (flat[:, 0].astype(np.uint32) << 16)
            | (flat[:, 1].astype(np.uint32) << 8)
            | flat[:, 2]
        )
        unique_keys, inverse = np.unique(keys, return_inverse=True)
        values = np.zeros(len(unique_keys), dtype=np.uint16)
        for i, key in enumerate(unique_keys):
            key_tuple = (int(key >> 16), int((key >> 8) & 0xFF), int(key & 0xFF))
            values[i] = lookup.get(key_tuple, 0 if kind == "politic" else 223)
        mapped = values[inverse].reshape(TILE_DIM, TILE_DIM)

        out = np.zeros((TILE_DIM, TILE_DIM, 4), dtype=np.uint8)
        out[:, :, 3] = 255
        if kind == "politic":
            values_out = mapped.astype(np.uint16) + 128
            gray = values_out <= 254
            mid = (values_out >= 255) & (values_out <= 510)
            high = values_out > 510
            out[gray, 0] = values_out[gray]
            out[gray, 1] = values_out[gray]
            out[gray, 2] = values_out[gray]
            out[mid, 0] = values_out[mid] - 255
            out[mid, 1] = 255
            out[mid, 2] = 255
            out[high, 0] = 255
            out[high, 1] = 255
            out[high, 2] = values_out[high] - 509
            out[water] = (0, 0, 0, 0)
        else:
            out[:, :, 0] = mapped
            out[:, :, 1] = mapped
            out[:, :, 2] = mapped
            out[water] = (223, 223, 223, 255)

        Image.fromarray(out, "RGBA").save(out_dir / f"{kind}_{x}_{y}.png")


def write_placeholder_locations(out_dir: Path) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    for y in range(TILE_Y):
        for x in range(TILE_X):
            tile_index = x + y * TILE_X
            payload = {
                "Name": str(tile_index),
                "LocationCount": 0,
                "MapNames": [],
                "MapTable": [],
                "MapIdLookup": {},
                "MapNameLookup": {},
                "Locations": [],
            }
            (out_dir / f"map{tile_index:05d}.json").write_text(json.dumps(payload))


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, default=MAP_OUT)
    parser.add_argument("--tiles", help="Comma-separated x,y pairs")
    parser.add_argument("--skip-locations", action="store_true")
    args = parser.parse_args()

    tiles = None
    if args.tiles:
        tiles = []
        for pair in args.tiles.split(";"):
            x, y = (int(part) for part in pair.split(","))
            tiles.append((x, y))

    out_dir = args.output
    tiles_dir = out_dir / "Tiles"
    locations_dir = out_dir / "Locations"
    tiles_dir.mkdir(parents=True, exist_ok=True)

    political = pad_transparent(Image.open(POLITICAL))
    climate = pad_transparent(Image.open(CLIMATE))

    political_map = read_color_legend(POLITICAL_LEGEND, "id")
    climate_map = read_color_legend(CLIMATE_LEGEND, "value")

    palette_dir = out_dir / "palettes"
    palette_dir.mkdir(parents=True, exist_ok=True)
    (palette_dir / "political_placeholder.json").write_text(
        json.dumps(
            {
                "regions": [
                    {"id": value, "color": color_key(rgb)}
                    for rgb, value in sorted(political_map.items(), key=lambda item: item[1])
                ]
            },
            indent=2,
        )
        + "\n"
    )
    (palette_dir / "climate_placeholder.json").write_text(
        json.dumps(
            {
                "climates": [
                    {"color": color_key(rgb), "value": value}
                    for rgb, value in sorted(climate_map.items(), key=lambda item: item[1])
                ]
            },
            indent=2,
        )
        + "\n"
    )

    print(f"Political colours: {len(political_map)}", flush=True)
    print(f"Climate colours:   {len(climate_map)}", flush=True)

    print("Writing political tiles...", flush=True)
    write_tiles(political, political_map, "politic", tiles_dir, tiles)
    print("Writing climate tiles...", flush=True)
    write_tiles(climate, climate_map, "climate", tiles_dir, tiles)
    if not args.skip_locations:
        print("Writing placeholder locations...", flush=True)
        write_placeholder_locations(locations_dir)
        (out_dir / "mapDictOld.json").write_text("{}\n")

    print(f"Done: {out_dir}", flush=True)


if __name__ == "__main__":
    main()
