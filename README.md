# ProjectN-World

Source repository for the ProjectN world map.

This repo holds the editable world source. The game does **not** read these files directly. A build step converts them into runtime data under `ProjectN-FullData/GameFiles/ARENA2/Maps`.

## Current source maps

| File | Size | Purpose |
|---|---:|---|
| `source/political/new_political.png` | 27000×13500 | Political regions |
| `source/climate/New_Biomes.png` | 27000×13500 | Climate / biomes |
| `source/heightmap/HoN_Tamriel_v3.png` | 27000×13500 | Heightmap |
| `source/political/political.csv` | — | Named High Rock / Hammerfell regions |
| `source/political/political_legend.csv` | — | Full generated 371-colour political legend |
| `source/climate/climate_legend.csv` | — | 9-colour biome legend |

The two maps are aligned to the same canvas. Their land masks overlap by about 99.3%.

## World size

Target runtime world size:

```text
27008 × 13504 map pixels
422 × 211 tiles of 64×64
```

The source maps are 27000×13500, so the build pads 8 pixels of ocean on the right. This keeps the 64×64 tile system without changing tile dimensions.

## Layout

```text
source/
  political/      political map source
  climate/        climate map source
palettes/         extracted colour tables
tools/            import/build/validation scripts
work/             generated files (ignored by git)
docs/             design notes
```

## Commands

Install the Python dependencies:

```bash
python3 -m pip install -r requirements.txt
```

Generate the full legends and padded 27008×13504 political/climate maps:

```bash
python3 tools/generate_legends.py
python3 tools/pad_maps.py
```

Build the heightmap preview, fill gaps, and write the combined map:

```bash
python3 tools/import_heightmap.py --preview-only
```

Generate political/climate tiles, the heightmap tiles, region lookup, and overviews:

```bash
python3 tools/import_maps.py
python3 tools/import_heightmap.py --output work/maps_27008x13504/Tiles
python3 tools/generate_region_tiles.py
python3 tools/build_overviews.py
```

Extract colour tables:

```bash
python3 tools/extract_palette.py
```

## Region map

The runtime does not use text labels. It needs a region-index map where every
pixel resolves to a region ID. The labelled image is a reference for building
the colour-to-region table.

For every region we need:

- a unique region ID
- its fill colour in the political map
- its display name
- its province/continent
- its dominant race/culture
- its temple and border metadata

Once that table exists, the build step can encode each region ID into the
runtime `politic_*` tiles.

## Still needed

- Names and metadata for the 240 generated placeholder political regions.
- Confirmation of what the red lines represent.
- A water mask for lakes and rivers above sea level.

The heightmap build now fills enclosed holes and small coastal disagreements with
the political map before writing tiles. The source elevation range is preserved
by default; `--gamma`, `--scale`, and `--curve` can be used to test a stronger
mountain profile without editing the source image.
