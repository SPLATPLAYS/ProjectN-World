#!/usr/bin/env python3
"""Generate placeholder political/climate tiles until real legends exist."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
from PIL import Image

Image.MAX_IMAGE_PIXELS = None

ROOT = Path(__file__).resolve().parents[1]
POLITICAL = ROOT / "source" / "political" / "new_political.png"
CLIMATE = ROOT / "source" / "climate" / "New_Biomes.png"

SOURCE_SIZE = (15000, 8000)
TARGET_SIZE = (15040, 8000)
TILE_DIM = 64
TILE_X = TARGET_SIZE[0] // TILE_DIM
TILE_Y = TARGET_SIZE[1] // TILE_DIM

CLIMATE_VALUES = list(range(224, 234))  # Desert .. Maquis, Ocean stays 223
WHITE = (255, 255, 255)


def pad_nearest(image: Image.Image) -> Image.Image:
    if image.size != SOURCE_SIZE:
        raise SystemExit(f"Unexpected source size {image.size}")
    padded = Image.new("RGBA", TARGET_SIZE, (255, 255, 255, 255))
    padded.paste(image.convert("RGBA"), (0, 0))
    return padded


def color_key(pixel: tuple[int, int, int, int]) -> str:
    return "#{:02x}{:02x}{:02x}".format(pixel[0], pixel[1], pixel[2])


def dominant_colors(image: Image.Image) -> list[tuple[int, int, int]]:
    pixels = np.asarray(image)
    alpha = pixels[:, :, 3] > 0
    white = (
        (pixels[:, :, 0] > 245)
        & (pixels[:, :, 1] > 245)
        & (pixels[:, :, 2] > 245)
    )
    land = alpha & ~white
    colors, counts = np.unique(pixels[land][:, :3], axis=0, return_counts=True)
    order = np.argsort(-counts)
    return [tuple(int(channel) for channel in colors[i]) for i in order]


def encode_politic(value: int) -> tuple[int, int, int, int]:
    # Matches PoliticData.ConvertToMatrix.
    if value <= 254:
        return (value, value, value, 255)
    if value <= 510:
        return (value - 255, 255, 255, 255)
    return (255, 255, value - 509, 255)


def political_lookup(image: Image.Image) -> dict[tuple[int, int, int], int]:
    colors = dominant_colors(image)
    lookup = {}
    for index, rgb in enumerate(colors):
        lookup[rgb] = index
    return lookup


def climate_lookup(image: Image.Image) -> dict[tuple[int, int, int], int]:
    colors = dominant_colors(image)
    lookup = {}
    for index, rgb in enumerate(colors):
        lookup[rgb] = CLIMATE_VALUES[index % len(CLIMATE_VALUES)]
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
            alpha = tile[:, :, 3]
            white = (rgb[:, :, 0] > 245) & (rgb[:, :, 1] > 245) & (rgb[:, :, 2] > 245)
            water = (alpha == 0) | white

            flat = rgb.reshape(-1, 3)
            keys = (flat[:, 0].astype(np.uint32) << 16) | (flat[:, 1].astype(np.uint32) << 8) | flat[:, 2]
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
    parser.add_argument("--output", type=Path, default=ROOT / "work" / "maps_placeholder")
    parser.add_argument("--tiles", help="Comma-separated x,y pairs for a test run")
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

    political = pad_nearest(Image.open(POLITICAL))
    climate = pad_nearest(Image.open(CLIMATE))

    political_map = political_lookup(political)
    climate_map = climate_lookup(climate)

    palette_dir = out_dir / "palettes"
    palette_dir.mkdir(parents=True, exist_ok=True)
    (palette_dir / "political_placeholder.json").write_text(
        json.dumps(
            {"regions": [{"id": i, "color": color_key((*rgb, 255))} for rgb, i in political_map.items()]},
            indent=2,
        )
        + "\n"
    )
    (palette_dir / "climate_placeholder.json").write_text(
        json.dumps(
            {"climates": [{"color": color_key((*rgb, 255)), "value": v} for rgb, v in climate_map.items()]},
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
        (out_dir / "mapDict.json").write_text("{}\n")
    print(f"Done: {out_dir}", flush=True)


if __name__ == "__main__":
    main()
