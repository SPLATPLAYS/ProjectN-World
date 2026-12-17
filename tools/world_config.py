#!/usr/bin/env python3
"""Shared world geometry and source paths for the ProjectN map build."""

from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

SOURCE_SIZE = (27000, 13500)
TARGET_SIZE = (27008, 13504)
TILE_DIM = 64
TILE_X = TARGET_SIZE[0] // TILE_DIM
TILE_Y = TARGET_SIZE[1] // TILE_DIM
PAD_RIGHT = TARGET_SIZE[0] - SOURCE_SIZE[0]
PAD_BOTTOM = TARGET_SIZE[1] - SOURCE_SIZE[1]
BACKGROUND_COLOR = (0, 32, 192)

HEIGHTMAP = ROOT / "source" / "heightmap" / "HoN_Tamriel_v3.png"
POLITICAL = ROOT / "source" / "political" / "new_political.png"
POLITICAL_LEGEND = ROOT / "source" / "political" / "political_legend.csv"
CLIMATE = ROOT / "source" / "climate" / "New_Biomes.png"
CLIMATE_LEGEND = ROOT / "source" / "climate" / "climate_legend.csv"

WORK = ROOT / "work"
MAP_OUT = WORK / "maps_27008x13504"
TILES_OUT = MAP_OUT / "Tiles"
LOCATIONS_OUT = MAP_OUT / "Locations"
HEIGHTMAP_OUT = WORK / "heightmap_27008x13504.png"
