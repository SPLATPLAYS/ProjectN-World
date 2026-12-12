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

## Still missing

- Heightmap at 15040×8000.
- Climate colour-to-value mapping.
- Political colour-to-region mapping.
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
