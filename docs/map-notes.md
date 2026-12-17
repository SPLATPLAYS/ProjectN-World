# Map notes

## Source maps

- Political: `source/political/new_political.png`, 27000×13500 RGBA
- Climate: `source/climate/New_Biomes.png`, 27000×13500 RGBA
- Heightmap: `source/heightmap/HoN_Tamriel_v3.png`, 27000×13500 RGBA

The heightmap uses RGB grayscale for elevation and alpha for the land mask. Its land mask overlaps the political map by approximately 99.2%, so all three are treated as an aligned set.

Height values should be preserved rather than normalised to the full 0–255 range, so mountains keep their intended absolute height. The taller terrain limit belongs to the engine, not the source image.

## Runtime world size

Target:

```text
27008 × 13504 map pixels
422 × 211 tiles of 64×64
```

The source is 27000 pixels wide. The build pads 8 pixels of ocean on the right so the world divides evenly into 64×64 tiles.

This padding is a runtime chunking decision, not a map-content decision. The source maps remain 27000×13500.

## Current test world

The current build target uses:

```text
27008 × 13504 map pixels
422 × 211 tiles
```



## Region map

Daggerfall-style worlds need a region index for every map pixel, not text
labels. The runtime reads the region index, then looks up the region name and
metadata.

The labelled reference image is useful for extracting names, but it is not the
runtime map. We need a table like:

```json
{
  "id": 0,
  "name": "Daggerfall",
  "color": "#ff0000",
  "province": "High Rock",
  "race": "Breton",
  "temple": 0,
  "borders": [1, 2, 3]
}
```

The build step then writes each region ID into the encoded `politic_*` tiles.

## Heightmap build

`tools/import_heightmap.py` pads the 27000×13500 source to 27008×13504, fills
enclosed holes, closes small coastal disagreements with the political map, and
writes `woods`/`woodsLarge` tiles.

The source heights are preserved by default. Use `--gamma`, `--scale`, or
`--curve` while testing a stronger mountain profile. The generated combined map,
stats, and shaded preview are written under `work/`.

## Still missing

- Names and metadata for the 240 generated placeholder political regions.
- Meaning of the red lines (rivers, roads, or borders).
- Separate water mask for lakes and rivers above sea level.

## Planned pipeline

```text
source maps
    -> pad to 27008×13504
    -> palette mapping
    -> generate politic_* and climate_* tiles
    -> generate placeholder heightmap (temporary)
    -> write runtime data to ProjectN-AdditionalFiles
```

The real heightmap replaces only the placeholder heightmap step. The political and climate pipeline stays the same.
