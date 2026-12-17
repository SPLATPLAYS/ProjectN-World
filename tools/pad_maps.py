#!/usr/bin/env python3
"""Pad the 6460x4992 source maps to the 6464x4992 runtime world size."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

from PIL import Image

from world_config import BACKGROUND_COLOR, CLIMATE, POLITICAL, SOURCE_SIZE, TARGET_SIZE, WORK

Image.MAX_IMAGE_PIXELS = None

PAD_COLOR = (*BACKGROUND_COLOR, 255)

SOURCES = {
    "political": POLITICAL,
    "climate": CLIMATE,
}


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def main() -> None:
    WORK.mkdir(parents=True, exist_ok=True)
    manifest = {
        "source_size": SOURCE_SIZE,
        "target_size": TARGET_SIZE,
        "pad": {"right": TARGET_SIZE[0] - SOURCE_SIZE[0], "color": PAD_COLOR},
        "maps": {},
    }

    for name, path in SOURCES.items():
        if not path.is_file():
            raise SystemExit(f"Missing source map: {path}")

        image = Image.open(path).convert("RGBA")
        if image.size != SOURCE_SIZE:
            raise SystemExit(f"{path} is {image.size}, expected {SOURCE_SIZE}")

        padded = Image.new("RGBA", TARGET_SIZE, PAD_COLOR)
        padded.paste(image, (0, 0))

        out_path = WORK / f"{name}_{TARGET_SIZE[0]}x{TARGET_SIZE[1]}.png"
        padded.save(out_path)
        manifest["maps"][name] = {
            "source": str(path.relative_to(WORK.parent)),
            "source_sha256": sha256(path),
            "output": str(out_path.relative_to(WORK.parent)),
            "output_sha256": sha256(out_path),
        }
        print(f"{path.name} -> {out_path.name}")

    manifest_path = WORK / "maps.json"
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n")
    print(f"Wrote {manifest_path}")


if __name__ == "__main__":
    main()
