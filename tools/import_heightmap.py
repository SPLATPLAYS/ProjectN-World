#!/usr/bin/env python3
"""Convert the source heightmap into ProjectN woods tiles.

The source heightmap is the Lady Nerevar Tamriel relief. It is an 8-bit
greyscale heightmap with an alpha land mask. The political map is used only to
close small coastal gaps where the two masks disagree; it does not replace the
height source.
"""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage

from world_config import (
    BACKGROUND_COLOR,
    HEIGHTMAP,
    HEIGHTMAP_OUT,
    POLITICAL,
    SOURCE_SIZE,
    TARGET_SIZE,
    TILE_DIM,
    TILE_X,
    TILE_Y,
)

Image.MAX_IMAGE_PIXELS = None

ROOT = Path(__file__).resolve().parents[1]
SOURCE = HEIGHTMAP
LARGE_SCALE = 5
ALPHA_LAND_THRESHOLD = 127
MIN_LAND_HEIGHT = 4


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def load_source(source: Path) -> tuple[np.ndarray, np.ndarray]:
    image = Image.open(source).convert("RGBA")
    if image.size != SOURCE_SIZE:
        raise SystemExit(f"{source} is {image.size}, expected {SOURCE_SIZE}")

    pixels = np.asarray(image)
    gray = pixels[:, :, 0].copy()
    alpha = pixels[:, :, 3].copy()
    if alpha.min() == 255:
        alpha = np.where(gray > 3, 255, 0).astype(np.uint8)
    return gray, alpha


def load_political_mask(political: Path) -> np.ndarray | None:
    if not political.is_file():
        print(f"Warning: {political} not found; skipping coastal gap fill", flush=True)
        return None

    image = Image.open(political).convert("RGBA")
    if image.size != SOURCE_SIZE:
        print(f"Warning: {political} is {image.size}; skipping coastal gap fill", flush=True)
        return None

    pixels = np.asarray(image)
    rgb = pixels[:, :, :3]
    background = np.all(rgb == np.array(BACKGROUND_COLOR, dtype=np.uint8), axis=2)
    return (pixels[:, :, 3] > ALPHA_LAND_THRESHOLD) & ~background


def fill_heightmap(
    gray: np.ndarray,
    alpha: np.ndarray,
    political_land: np.ndarray | None,
    fill_distance: int,
) -> tuple[np.ndarray, np.ndarray, dict]:
    """Fill holes and small coastal gaps, returning height, land and stats."""
    source_land = alpha > ALPHA_LAND_THRESHOLD
    source_valid = source_land & (gray > 3)
    source_holes = ndimage.binary_fill_holes(source_land) & ~source_land

    # Start with the source alpha mask. Enclosed transparent areas are usually
    # lakes, not missing data, so only fill a hole when the political map also
    # says it is land.
    land = source_land.copy()
    if political_land is not None:
        land |= source_holes & political_land

        # Political land can close small disagreements between the two source
        # maps, but never fill a political lake or river.
        if fill_distance > 0:
            distance = ndimage.distance_transform_edt(~source_land)
            land |= political_land & (distance <= fill_distance)

    valid = land & (gray > 3)
    if not valid.any():
        raise SystemExit("No valid land pixels found in the heightmap")

    # Copy the nearest valid elevation into every gap. Every political gap in
    # the current source is within a few pixels of real terrain, so this extends
    # the coast rather than inventing large landmasses.
    indices = ndimage.distance_transform_edt(~valid, return_distances=False, return_indices=True)
    filled = gray.copy()
    missing = land & ~valid
    filled[missing] = gray[indices[0][missing], indices[1][missing]]

    # Keep land just above the ocean threshold even after a height curve.
    filled[land & (filled < MIN_LAND_HEIGHT)] = MIN_LAND_HEIGHT
    filled[~land] = 0

    stats = {
        "source_land_pixels": int(source_land.sum()),
        "source_height_pixels": int(source_valid.sum()),
        "output_land_pixels": int(land.sum()),
        "filled_pixels": int(missing.sum()),
        "filled_enclosed_holes": int((land & source_holes).sum()),
        "preserved_enclosed_water_pixels": int((source_holes & ~land).sum()),
        "filled_coastal_pixels": int((land & ~source_land & ~source_holes).sum()),
    }
    return filled, land, stats


def apply_height_curve(
    gray: np.ndarray,
    land: np.ndarray,
    path: Path | None,
    gamma: float,
    scale: float,
) -> np.ndarray:
    if path is not None:
        if not path.is_file():
            raise SystemExit(f"Height curve not found: {path}")
        print(f"Loading height curve from {path}...", flush=True)
        lookup = np.asarray(Image.open(path).convert("L")).reshape(-1)
        if lookup.size != 256:
            raise SystemExit(f"Height curve must contain 256 samples, got {lookup.size}")
        out = lookup[gray]
    else:
        out = gray.astype(np.float32)

    if scale != 1.0:
        out = out.astype(np.float32) * scale

    if gamma != 1.0:
        out = 255.0 * np.power(np.clip(out, 0, 255) / 255.0, gamma)

    out = np.clip(out, 0, 255).astype(np.uint8)
    out[land & (out < MIN_LAND_HEIGHT)] = MIN_LAND_HEIGHT
    out[~land] = 0
    return out


def pad_to_target(values: np.ndarray, fill: int = 0) -> np.ndarray:
    if values.shape == (TARGET_SIZE[1], TARGET_SIZE[0]):
        return values
    if values.shape != (SOURCE_SIZE[1], SOURCE_SIZE[0]):
        raise SystemExit(f"Unexpected map size {values.shape[1]}x{values.shape[0]}")
    padded = np.full((TARGET_SIZE[1], TARGET_SIZE[0]), fill, dtype=values.dtype)
    padded[: values.shape[0], : values.shape[1]] = values
    return padded


def load_water_mask(path: Path) -> np.ndarray:
    image = Image.open(path).convert("L")
    values = np.asarray(image)
    if values.shape == (SOURCE_SIZE[1], SOURCE_SIZE[0]):
        return values > 127
    if values.shape == (TARGET_SIZE[1], TARGET_SIZE[0]):
        return values > 127
    raise SystemExit(f"Water mask is {image.size}, expected {SOURCE_SIZE} or {TARGET_SIZE}")


def write_output_map(heightmap: np.ndarray, land: np.ndarray, water: np.ndarray | None, out_path: Path) -> None:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    rgba = np.zeros((TARGET_SIZE[1], TARGET_SIZE[0], 4), dtype=np.uint8)
    rgba[:, :, 0] = heightmap
    rgba[:, :, 1] = heightmap
    rgba[:, :, 2] = np.where(water, 255, 0).astype(np.uint8) if water is not None else heightmap
    rgba[:, :, 3] = np.where(land, 255, 0).astype(np.uint8)
    Image.fromarray(rgba, "RGBA").save(out_path)
    print(f"Wrote {out_path}", flush=True)


def write_preview(heightmap: np.ndarray, land: np.ndarray, water: np.ndarray | None, out_path: Path, width: int = 1500) -> None:
    """Write a shaded colour preview of the generated map."""
    height = heightmap.astype(np.float32) / 255.0

    # Simple hillshade. The source is intentionally soft, so keep the effect
    # subtle rather than making the whole map look embossed.
    gy, gx = np.gradient(height)
    shade = 0.72 + np.clip((-gx - gy) * 18.0, -0.25, 0.25)
    shade = np.clip(shade, 0.35, 1.15)

    low = np.array([58, 96, 64], dtype=np.float32)
    mid = np.array([135, 128, 92], dtype=np.float32)
    high = np.array([218, 218, 208], dtype=np.float32)
    ocean = np.array([24, 52, 96], dtype=np.float32)

    t = np.clip(height, 0, 1)
    color = np.empty((*height.shape, 3), dtype=np.float32)
    lower = t < 0.55
    upper = ~lower
    color[lower] = low + (mid - low) * (t[lower, None] / 0.55)
    color[upper] = mid + (high - mid) * ((t[upper, None] - 0.55) / 0.45)
    color *= shade[:, :, None]
    color[~land] = ocean
    if water is not None:
        color[water] = (58, 126, 196)
    color = np.clip(color, 0, 255).astype(np.uint8)

    image = Image.fromarray(color, "RGB")
    out_height = max(1, round(width * TARGET_SIZE[1] / TARGET_SIZE[0]))
    image.resize((width, out_height), Image.Resampling.LANCZOS).save(out_path)
    print(f"Wrote {out_path}", flush=True)


def write_fill_preview(
    source_alpha: np.ndarray,
    land: np.ndarray,
    filled: np.ndarray,
    out_path: Path,
    width: int = 1500,
) -> None:
    source_land = source_alpha > ALPHA_LAND_THRESHOLD
    preview = np.zeros((TARGET_SIZE[1], TARGET_SIZE[0], 3), dtype=np.uint8)

    valid = source_land & (filled > 0)
    preview[valid] = (90, 90, 90)
    preview[land & ~valid] = (255, 90, 60)
    preview[~land] = (15, 25, 45)

    image = Image.fromarray(preview, "RGB")
    out_height = max(1, round(width * TARGET_SIZE[1] / TARGET_SIZE[0]))
    image.resize((width, out_height), Image.Resampling.NEAREST).save(out_path)
    print(f"Wrote {out_path}", flush=True)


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


def save_water_tiles(water: np.ndarray, out_dir: Path) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    for y in range(TILE_Y):
        for x in range(TILE_X):
            tile = water[y * TILE_DIM : (y + 1) * TILE_DIM, x * TILE_DIM : (x + 1) * TILE_DIM]
            Image.fromarray(np.where(tile, 255, 0).astype(np.uint8), "L").save(out_dir / f"water_{x}_{y}.png")


def parse_tiles(value: str) -> list[tuple[int, int]]:
    tiles = []
    for pair in value.split(";"):
        x, y = (int(part) for part in pair.split(","))
        tiles.append((x, y))
    return tiles


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", type=Path, default=SOURCE)
    parser.add_argument("--political", type=Path, default=POLITICAL)
    parser.add_argument("--output", type=Path, default=ROOT / "work" / "tiles")
    parser.add_argument("--tiles", help="Comma-separated x,y pairs, e.g. 140,57;141,57")
    parser.add_argument("--limit", type=int, default=0, help="Stop after this many tiles")
    parser.add_argument("--no-large", action="store_true", help="Skip woodsLarge tiles")
    parser.add_argument("--preview", action="store_true", help="Write a stitched preview for the selected tiles")
    parser.add_argument("--preview-only", action="store_true", help="Write the map preview without generating tiles")
    parser.add_argument("--heightmap-out", type=Path, default=HEIGHTMAP_OUT)
    parser.add_argument("--no-heightmap-out", action="store_true", help="Do not write the combined heightmap PNG")
    parser.add_argument("--water-mask", type=Path, help="Optional source-size river/lake mask")
    parser.add_argument("--water-tiles", type=Path, help="Optional output directory for water_* tiles")
    parser.add_argument("--stats-out", type=Path, default=ROOT / "work" / "heightmap_stats.json")
    parser.add_argument("--fill-distance", type=int, default=8, help="Max coastal gap fill in source pixels")
    parser.add_argument("--gamma", type=float, default=1.0, help="Elevation curve exponent (1.0 preserves source)")
    parser.add_argument("--scale", type=float, default=1.0, help="Elevation multiplier before clipping")
    parser.add_argument("--curve", type=Path, help="Optional 256-entry grayscale lookup PNG")
    parser.add_argument("--no-fill", action="store_true", help="Do not fill coastal gaps")
    args = parser.parse_args()

    print(f"Loading {args.source.name}...", flush=True)
    gray, alpha = load_source(args.source)
    political_land = None if args.no_fill else load_political_mask(args.political)

    print("Filling heightmap gaps...", flush=True)
    filled, land, stats = fill_heightmap(
        gray,
        alpha,
        political_land,
        args.fill_distance,
    )
    filled = pad_to_target(filled)
    land = pad_to_target(land, False)
    padded_alpha = pad_to_target(alpha)
    water = None
    if args.water_mask:
        water = pad_to_target(load_water_mask(args.water_mask), False)
    heightmap_array = apply_height_curve(filled, land, args.curve, args.gamma, args.scale)

    land_values = heightmap_array[land]
    try:
        source_name = str(SOURCE.relative_to(ROOT))
    except ValueError:
        source_name = str(SOURCE)
    stats.update(
        {
            "source": source_name,
            "source_sha256": sha256(SOURCE),
            "target_size": list(TARGET_SIZE),
            "water_pixels": int(water.sum()) if water is not None else 0,
            "min_land_height": int(land_values.min()),
            "max_land_height": int(land_values.max()),
            "mean_land_height": round(float(land_values.mean()), 3),
            "percentiles": {
                str(percentile): round(float(np.percentile(land_values, percentile)), 2)
                for percentile in (1, 5, 25, 50, 75, 95, 99)
            },
            "gamma": args.gamma,
            "scale": args.scale,
        }
    )

    args.stats_out.parent.mkdir(parents=True, exist_ok=True)
    args.stats_out.write_text(json.dumps(stats, indent=2) + "\n")
    print(f"Wrote {args.stats_out}", flush=True)

    if not args.no_heightmap_out:
        write_output_map(heightmap_array, land, water, args.heightmap_out)

    preview_path = ROOT / "work" / "heightmap_preview.png"
    fill_preview_path = ROOT / "work" / "heightmap_fill_preview.png"
    write_preview(heightmap_array, land, water, preview_path)
    write_fill_preview(padded_alpha, land, filled, fill_preview_path)

    if args.water_tiles:
        if water is None:
            raise SystemExit("--water-tiles requires --water-mask")
        save_water_tiles(water, args.water_tiles)
        print(f"Wrote water tiles to {args.water_tiles}", flush=True)

    if args.preview_only:
        return

    out_dir = args.output
    out_dir.mkdir(parents=True, exist_ok=True)

    heightmap = Image.fromarray(heightmap_array, mode="L")
    if args.tiles:
        tiles = parse_tiles(args.tiles)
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
