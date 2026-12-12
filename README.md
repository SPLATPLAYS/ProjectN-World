# ProjectN-World

Source repository for the ProjectN world map.

This repo holds the editable world source. The game does **not** read these files directly. A build step converts them into the runtime data under `ProjectN-AdditionalFiles/ARENA2/Maps`.

## Current source maps

| File | Size | Purpose |
|---|---:|---|
| `source/political/new_political.png` | 15000×8000 | Political regions |
| `source/climate/New_Biomes.png` | 15000×8000 | Climate / biomes |
| `source/heightmap/HoN_Tamriel_v3.png` | 15000×8000 | Heightmap |
| `source/reference/new_political_with_labels.png` | 15000×8000 | Reference only; region names overlaid |

The two maps are aligned to the same canvas. Their land masks overlap by about 99.3%.

## World size

Target runtime world size:

```text
15040 × 8000 map pixels
235 × 125 tiles of 64×64
```

The source maps are 15000×8000, so the build pads 40 pixels of ocean on the right. This keeps the existing 64×64 tile system without changing tile dimensions.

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

Generate padded 15040×8000 maps:

```bash
python3 tools/pad_maps.py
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

- Heightmap at 15040×8000.
- Climate colour legend.
- Political region colour legend and full region list.
- Confirmation of what the red lines represent.

Until the heightmap exists, the runtime can use a generated placeholder heightmap derived from the land mask and climate zones.
