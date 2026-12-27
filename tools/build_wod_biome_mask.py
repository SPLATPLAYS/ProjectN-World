#!/usr/bin/env python3
"""Build the ProjectN WOD terrain biome control mask.

Output channels follow WOD's BiomeMap convention:
  R = mountain weight
  G = desert / dune weight
  B = hill weight

The mask is intentionally low resolution (4096x2048): biome controls only
need to steer the procedural generator at regional scale. Source climate and
relief maps are ProjectN's 27008x13504 maps from the ProjectN-World worktree.

Usage:
  python3 tools/build_wod_biome_mask.py
  python3 tools/build_wod_biome_mask.py --climate work/climate_27008x13504.png \
      --heightmap work/heightmap_27008x13504.png \
      --output ../ProjectN-master/Assets/StreamingAssets/ProjectN/WodTerrain/v1/biome_mask.png

Defaults read the generated 27008x13504 work maps and write into the
sibling ProjectN-master StreamingAssets folder.
"""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
from PIL import Image

Image.MAX_IMAGE_PIXELS = None

ROOT = Path(__file__).resolve().parents[1]
WORK = ROOT / "work"
DEFAULT_CLIMATE = WORK / "climate_27008x13504.png"
DEFAULT_HEIGHTMAP = WORK / "heightmap_27008x13504.png"
DEFAULT_OUTPUT = ROOT.parent / "ProjectN-master" / "Assets" / "StreamingAssets" / "ProjectN" / "WodTerrain" / "v1" / "biome_mask.png"

TARGET_W = 4096
TARGET_H = 2048
WORLD_W = 27008
WORLD_H = 13504
OCEAN_RGB = (0, 32, 192)

# Soft climate -> (mountain, desert, hills) weights. Values are deliberately
# kept below WOD's hard saturation points so boundaries feather naturally.
CLIMATE_WEIGHTS = {
    (190, 167, 143): (0.000, 0.080, 0.080),  # Steppes
    (0, 152, 25):    (0.020, 0.000, 0.110),  # Rainforest
    (0, 190, 1):     (0.020, 0.000, 0.100),  # Woodlands
    (117, 155, 142): (0.000, 0.000, 0.030),  # Swamp
    (192, 143, 191): (0.300, 0.000, 0.020),  # Mountain
    (230, 195, 230): (0.200, 0.000, 0.050),  # MountainWoods
    (217, 217, 217): (0.040, 0.040, 0.110),  # Subtropical
    (255, 255, 255): (0.000, 0.650, 0.000),  # Desert
    (180, 180, 180): (0.060, 0.100, 0.080),  # Maquis
}

CLIMATE_NAMES = {
    (190, 167, 143): "Steppes",
    (0, 152, 25): "Rainforest",
    (0, 190, 1): "Woodlands",
    (117, 155, 142): "Swamp",
    (192, 143, 191): "Mountain",
    (230, 195, 230): "MountainWoods",
    (217, 217, 217): "Subtropical",
    (255, 255, 255): "Desert",
    (180, 180, 180): "Maquis",
}

RELIEF_MOUNTAIN = 0.140
RELIEF_HILLS = 0.100
RELIEF_START = 60.0
RELIEF_RANGE = 120.0


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--climate", type=Path, default=DEFAULT_CLIMATE)
    parser.add_argument("--heightmap", type=Path, default=DEFAULT_HEIGHTMAP)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--width", type=int, default=TARGET_W)
    parser.add_argument("--height", type=int, default=TARGET_H)
    args = parser.parse_args()

    climate = Image.open(args.climate).convert("RGB")
    heightmap = Image.open(args.heightmap)
    if climate.size != (WORLD_W, WORLD_H):
        raise SystemExit(f"climate map is {climate.size}, expected {(WORLD_W, WORLD_H)}")
    if heightmap.size != (WORLD_W, WORLD_H):
        raise SystemExit(f"heightmap is {heightmap.size}, expected {(WORLD_W, WORLD_H)}")

    climate_small = np.asarray(climate.resize((args.width, args.height), Image.NEAREST), dtype=np.uint8)
    height_small = np.asarray(
        heightmap.resize((args.width, args.height), Image.BOX).convert("RGBA"), dtype=np.uint8
    )
    elevation = height_small[:, :, 0].astype(np.float32)

    out = np.zeros((args.height, args.width, 3), dtype=np.uint8)
    coverage = {}
    land = 0
    for rgb, weights in CLIMATE_WEIGHTS.items():
        mask = np.all(climate_small == np.array(rgb, dtype=np.uint8), axis=2)
        count = int(mask.sum())
        if count == 0:
            continue
        land += count
        coverage[CLIMATE_NAMES[rgb]] = {
            "pixels": count,
            "share_of_land": round(count / max(1, int(np.any(climate_small != OCEAN_RGB, axis=2).sum())), 4),
            "weights": {"mountain": weights[0], "desert": weights[1], "hills": weights[2]},
        }
        relief = np.clip((elevation - RELIEF_START) / RELIEF_RANGE, 0.0, 1.0)
        red = np.clip(weights[0] + RELIEF_MOUNTAIN * relief, 0.0, 1.0)
        green = np.full_like(relief, weights[1])
        blue = np.clip(weights[2] + RELIEF_HILLS * relief, 0.0, 1.0)
        out[mask, 0] = np.rint(red[mask] * 255.0).astype(np.uint8)
        out[mask, 1] = np.rint(green[mask] * 255.0).astype(np.uint8)
        out[mask, 2] = np.rint(blue[mask] * 255.0).astype(np.uint8)

    known_masks = [
        np.all(climate_small == np.array(rgb, dtype=np.uint8), axis=2)
        for rgb in CLIMATE_WEIGHTS
    ]
    known_masks.append(np.all(climate_small == np.array(OCEAN_RGB, dtype=np.uint8), axis=2))
    unknown = ~np.any(np.stack(known_masks, axis=0), axis=0)
    unknown_count = int(unknown.sum())
    if unknown_count:
        raise SystemExit(f"{unknown_count} pixels use colours outside the climate legend and ocean background")

    args.output.parent.mkdir(parents=True, exist_ok=True)
    image = Image.fromarray(out, mode="RGB")
    image.save(args.output, optimize=True)

    manifest = {
        "format": "ProjectN WOD biome control mask v1",
        "source_world": [WORLD_W, WORLD_H],
        "mask_size": [args.width, args.height],
        "channels": {"r": "mountain", "g": "desert", "b": "hills"},
        "color_space": "linear data (not sRGB)",
        "origin": "image row 0 = north. Runtime v = mapY - fy, where v=0 is north; sample uv.y = 1 - v/WorldHeight so north reads image row 0.",
        "sampling": "bilinear clamp; texel centers at (x+0.5)/width, (y+0.5)/height",
        "climate_source": str(args.climate),
        "climate_sha256": sha256(args.climate),
        "heightmap_source": str(args.heightmap),
        "heightmap_sha256": sha256(args.heightmap),
        "relief": {
            "start_gray": RELIEF_START,
            "range_gray": RELIEF_RANGE,
            "mountain_add": RELIEF_MOUNTAIN,
            "hills_add": RELIEF_HILLS,
        },
        "coverage": coverage,
        "mountain_active_share_of_land": round(float((out[:, :, 0] >= 50).sum()) / max(1, land), 4),
        "mountain_full_share_of_land": round(float((out[:, :, 0] >= 64).sum()) / max(1, land), 4),
        "mask_sha256": sha256(args.output),
        "ocean_padding_px": {"right": 8, "bottom": 4},
        "notes": "ProjectN climate/relief derived; WOD old-world 5000x2500 maps are not used.",
    }
    manifest_path = args.output.with_suffix(".json")
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n")

    print(f"wrote {args.output} ({args.width}x{args.height})")
    print(f"wrote {manifest_path}")
    for name, data in coverage.items():
        print(f"  {name:14s} {data['share_of_land']*100:5.1f}%  {data['weights']}")


if __name__ == "__main__":
    main()
