# Map notes

## Source maps

- Political: `source/political/new_political.png`, 15000×8000 RGBA
- Climate: `source/climate/New_Biomes.png`, 15000×8000 RGBA

Both maps use white as the background/water. Their land masks overlap by approximately 99.3%, so they are treated as an aligned pair.

## Runtime world size

Target:

```text
15040 × 8000 map pixels
235 × 125 tiles of 64×64
```

The source is 15000 pixels wide. The build pads 40 pixels of ocean on the right so the world divides evenly into 64×64 tiles.

This padding is a runtime chunking decision, not a map-content decision. The source maps remain 15000×8000.

## Current test world

The existing ProjectN test data uses:

```text
7680 × 6144 map pixels
120 × 96 tiles
```

That data is test-only and will be replaced by the Nirn world.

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

## Still missing

- Heightmap at 15040×8000.
- Climate colour-to-value mapping.
- Political colour-to-region mapping and full region list.
- Meaning of the red lines (rivers, roads, or borders).

## Planned pipeline

```text
source maps
    -> pad to 15040×8000
    -> palette mapping
    -> generate politic_* and climate_* tiles
    -> generate placeholder heightmap (temporary)
    -> write runtime data to ProjectN-AdditionalFiles
```

The real heightmap replaces only the placeholder heightmap step. The political and climate pipeline stays the same.
