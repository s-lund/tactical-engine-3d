"""Simple item stills: crowbar, lantern, key, grey sphere, wand, potion, stone door."""

from __future__ import annotations

import json
import shutil
from pathlib import Path

from PIL import Image, ImageDraw

REPO = Path(__file__).resolve().parents[4]
OUT = REPO / "assets" / "sprites" / "items" / "hollowbeck"
PUBLIC = REPO / "map-visualizer" / "public" / "assets" / "sprites" / "items" / "hollowbeck"
INDEX_PATHS = (
    REPO / "assets_index.json",
    REPO / "map-visualizer" / "public" / "assets" / "assets_index.json",
)

SIZE = 256


def _base() -> tuple[Image.Image, ImageDraw.ImageDraw]:
    img = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
    return img, ImageDraw.Draw(img)


def crowbar() -> Image.Image:
    img, draw = _base()
    draw.rectangle((118, 40, 138, 210), fill=(90, 90, 96, 255))
    draw.polygon([(90, 36), (140, 36), (140, 70), (70, 90)], fill=(80, 80, 86, 255))
    return img


def lantern() -> Image.Image:
    img, draw = _base()
    draw.rectangle((108, 70, 148, 190), fill=(70, 58, 40, 255))
    draw.rectangle((116, 86, 140, 150), fill=(180, 140, 60, 255))
    draw.arc((112, 48, 144, 86), 200, 340, fill=(90, 90, 90, 255), width=6)
    return img


def key() -> Image.Image:
    img, draw = _base()
    draw.ellipse((96, 70, 160, 134), outline=(160, 140, 70, 255), width=10)
    draw.rectangle((124, 128, 136, 210), fill=(160, 140, 70, 255))
    draw.rectangle((136, 170, 158, 182), fill=(160, 140, 70, 255))
    draw.rectangle((136, 190, 150, 202), fill=(160, 140, 70, 255))
    return img


def sphere() -> Image.Image:
    img, draw = _base()
    draw.ellipse((68, 68, 188, 188), fill=(90, 92, 96, 255))
    draw.ellipse((88, 88, 130, 130), fill=(120, 122, 126, 255))
    return img


def wand() -> Image.Image:
    img, draw = _base()
    draw.polygon([(128, 36), (142, 70), (132, 210), (120, 210), (114, 70)], fill=(90, 70, 48, 255))
    draw.ellipse((118, 28, 138, 52), fill=(140, 140, 148, 255))
    return img


def potion() -> Image.Image:
    img, draw = _base()
    draw.rectangle((118, 50, 138, 78), fill=(160, 160, 150, 255))
    draw.polygon([(96, 90), (160, 90), (148, 200), (108, 200)], fill=(140, 50, 48, 255))
    return img


def stone_door() -> Image.Image:
    img, draw = _base()
    draw.rectangle((70, 40, 186, 220), fill=(70, 68, 64, 255))
    draw.ellipse((110, 110, 146, 146), fill=(40, 40, 42, 255))
    return img


ITEMS = {
    "crowbar": crowbar,
    "lantern": lantern,
    "crypt_key": key,
    "sphere": sphere,
    "wand": wand,
    "potion": potion,
    "stone_door": stone_door,
}


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    PUBLIC.mkdir(parents=True, exist_ok=True)
    for stem, fn in ITEMS.items():
        dest = OUT / f"{stem}.png"
        fn().save(dest)
        shutil.copy2(dest, PUBLIC / dest.name)
        print(f"wrote {dest.relative_to(REPO)}")
    for path in INDEX_PATHS:
        data = json.loads(path.read_text(encoding="utf-8"))
        for stem in ITEMS:
            rel = f"sprites/items/hollowbeck/{stem}.png"
            data[rel] = {
                "type": "image",
                "status": "indexed",
                "kind": stem,
                "category": "items",
                "asset_id": f"asset.item.{stem}",
                "role": "icon",
                "frames": 1,
                "note": "Hollowbeck prop icon. Sphere has no glow.",
            }
        path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
