#!/usr/bin/env python3
"""Build data-encoded travel-map overview images.

The travel map reads overview_politic.png as encoded region IDs,
overview_climate.png as the climate value in the green channel, and
overview_height.png as the height value in the green channel. These are data
layers, not decorative previews.
"""

from __future__ import annotations

import csv
from pathlib import Path

import numpy as np
from PIL import Image

from world_config import BACKGROUND_COLOR, HEIGHTMAP_OUT, MAP_OUT, TARGET_SIZE, WORK

Image.MAX_IMAGE_PIXELS = None

OUT = MAP_OUT / "Overviews"
WIDTH = 2000
HEIGHT = 1000


def color_key(rgb: tuple[int, int, int]) -> int:
    return (rgb[0] << 16) | (rgb[1] << 8) | rgb[2]


def load_legend(path: Path, field: str) -> dict[int, int]:
    lookup: dict[int, int] = {}
    with path.open(newline="") as stream:
        for row in csv.DictReader(stream):
            color = row["color"].lower()
            rgb = tuple(int(color[i : i + 2], 16) for i in (1, 3, 5))
            lookup[color_key(rgb)] = int(row[field])
    return lookup


def map_colors(pixels: np.ndarray, lookup: dict[int, int], default: int) -> np.ndarray:
    rgb = pixels[:, :, :3]
    keys = (
        (rgb[:, :, 0].astype(np.uint32) << 16)
        | (rgb[:, :, 1].astype(np.uint32) << 8)
        | rgb[:, :, 2]
    )
    values = np.full(rgb.shape[:2], default, dtype=np.uint16)
    for key, value in lookup.items():
        values[keys == key] = value
    return values


def resize_values(values: np.ndarray, mode: str, fill: int) -> np.ndarray:
    # Region IDs can exceed 255; keep 16-bit values through nearest resampling
    # so encode_politic() does not receive IDs truncated modulo 256.
    if values.size and int(values.max()) > 255:
        image = Image.fromarray(values.astype(np.uint16))
        resized = image.resize((WIDTH, HEIGHT), Image.Resampling.NEAREST)
        return np.asarray(resized, dtype=np.uint16)
    image = Image.fromarray(values.astype(np.uint8), mode="L")
    resized = image.resize((WIDTH, HEIGHT), Image.Resampling.NEAREST)
    return np.asarray(resized, dtype=np.uint8)


def encode_politic(values: np.ndarray, water: np.ndarray) -> np.ndarray:
    values = values.astype(np.uint16) + 128
    out = np.zeros((*values.shape, 4), dtype=np.uint8)
    out[:, :, 3] = 255
    gray = values <= 254
    mid = (values >= 255) & (values <= 510)
    high = values > 510
    out[gray, 0] = values[gray]
    out[gray, 1] = values[gray]
    out[gray, 2] = values[gray]
    out[mid, 0] = values[mid] - 255
    out[mid, 1] = 255
    out[mid, 2] = 255
    out[high, 0] = 255
    out[high, 1] = 255
    out[high, 2] = values[high] - 509
    out[water] = (0, 0, 0, 0)
    return out


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)

    political = np.asarray(Image.open(WORK / "political_27008x13504.png").convert("RGBA"))
    political_colors = load_legend(
        WORK.parent / "source" / "political" / "political_legend.csv", "id"
    )
    political_ids = map_colors(political, political_colors, 0)
    background = np.all(political[:, :, :3] == np.array(BACKGROUND_COLOR, dtype=np.uint8), axis=2)
    political_water = (political[:, :, 3] == 0) | background
    political_small = resize_values(political_ids, "L", 0)
    political_water_small = np.asarray(
        Image.fromarray(political_water.astype(np.uint8) * 255, mode="L").resize(
            (WIDTH, HEIGHT), Image.Resampling.NEAREST
        )
    ) > 127
    Image.fromarray(encode_politic(political_small, political_water_small), "RGBA").save(
        OUT / "overview_politic.png"
    )

    climate = np.asarray(Image.open(WORK / "climate_27008x13504.png").convert("RGBA"))
    climate_colors = load_legend(
        WORK.parent / "source" / "climate" / "climate_legend.csv", "value"
    )
    climate_values = map_colors(climate, climate_colors, 223)
    background = np.all(climate[:, :, :3] == np.array(BACKGROUND_COLOR, dtype=np.uint8), axis=2)
    climate_water = (climate[:, :, 3] == 0) | background
    climate_values[climate_water] = 223
    climate_small = resize_values(climate_values, "L", 223)
    Image.fromarray(climate_small, mode="L").save(OUT / "overview_climate.png")

    height = np.asarray(Image.open(HEIGHTMAP_OUT).convert("RGBA"))
    height_values = height[:, :, 0].astype(np.uint16)
    height_values[height[:, :, 3] == 0] = 0
    height_small = resize_values(height_values, "L", 0)
    Image.fromarray(height_small, mode="L").save(OUT / "overview_height.png")

    print(f"Wrote encoded overviews to {OUT}")


if __name__ == "__main__":
    main()
