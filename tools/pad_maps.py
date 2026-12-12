#!/usr/bin/env python3
"""Pad the 15000x8000 source maps to the 15040x8000 runtime world size."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

from PIL import Image

Image.MAX_IMAGE_PIXELS = None

ROOT = Path(__file__).resolve().parents[1]
SOURCE_SIZE = (15000, 8000)
TARGET_SIZE = (15040, 8000)
PAD_COLOR = (255, 255, 255, 255)

SOURCES = {
    "political": ROOT / "source" / "political" / "new_political.png",
    "climate": ROOT / "source" / "climate" / "New_Biomes.png",
}


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def main() -> None:
    out_dir = ROOT / "work"
    out_dir.mkdir(parents=True, exist_ok=True)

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

        out_path = out_dir / f"{name}_{TARGET_SIZE[0]}x{TARGET_SIZE[1]}.png"
        padded.save(out_path)
        manifest["maps"][name] = {
            "source": str(path.relative_to(ROOT)),
            "source_sha256": sha256(path),
            "output": str(out_path.relative_to(ROOT)),
        }
        print(f"{path.name} -> {out_path.name}")

    manifest_path = out_dir / "maps.json"
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n")
    print(f"Wrote {manifest_path}")


if __name__ == "__main__":
    main()
