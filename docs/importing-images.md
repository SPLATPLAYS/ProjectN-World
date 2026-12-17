# Importing map images

The Unity Map Editor is not required for map contributors. It is an internal
validation/editing tool and is slow on the full world.

The supported workflow is:

```text
paint the map in any image editor
        -> export a clean PNG
        -> run the import tool
        -> generated 64x64 tiles go into the game data
```

## Image requirements

- Canvas: `27000 x 13500` (build pads to `27008 x 13504`)
- Format: PNG, RGBA
- Background/ocean: white (`#ffffff`)
- No labels, text, borders, or annotations in the runtime map
- No antialiasing or soft edges
- Use flat fill colours only

A separate labelled image is fine as a reference, but do not use it as the
runtime source.

## Political map

- One unique flat colour per region.
- Every region must have a different colour.
- Keep the same colour for the same region across edits.
- Provide a legend:

```csv
color,name,province
#ff0000,Daggerfall,High Rock
#00ff00,Wayrest,High Rock
```

## Climate map

- One flat colour per climate type.
- Use the game climate names:

```text
Ocean
Desert
Savannah
Mountain
Rainforest
Swamp
Subtropical
MountainWoods
Woodlands
Steppes
Maquis
```

- Provide a legend:

```csv
color,climate
#264037,Swamp
#458941,Woodlands
#c892ff,Mountain
```

## Heightmap

- Canvas: `27000 x 13500` (build pads to `27008 x 13504`)
- Format: PNG, RGBA
- RGB: greyscale elevation (`0` is ocean)
- Alpha: land mask (`0` ocean, `255` land)

Keep the same vertical scale between edits. The importer preserves source
elevations by default; use `--gamma`, `--scale`, or a 256-entry `--curve` image
only when testing an intentional change to the mountain profile.

## Making a legend without an existing one

Run:

```bash
python3 tools/make_legend_sheet.py
```

This writes:

```text
work/legend_sheets/political_swatches.png
work/legend_sheets/political_legend.csv
work/legend_sheets/climate_swatches.png
work/legend_sheets/climate_legend.csv
```

Each CSV row already contains the swatch ID, hex colour, and pixel count.
Fill in the `name`/`province` or `climate` column and send the CSV back.
The swatch image is only a visual reference; the CSV is the actual legend.

## What happens next

The import tool:

1. Pads the image to `27008 x 13504`.
2. Maps each colour to its region ID or climate value.
3. Splits the result into 64x64 tiles.
4. Writes `politic_*` and `climate_*` tiles.
5. Generates preview images for checking alignment.

The heightmap is separate and still needs to be provided.
