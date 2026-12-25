"""Paint 3:4 HUD busts for Hollowbeck village NPCs. Explore-only until world models exist."""

from __future__ import annotations

import json
import shutil
from pathlib import Path

from PIL import Image, ImageDraw

REPO = Path(__file__).resolve().parents[4]
OUT = REPO / "assets" / "sprites" / "portraits" / "npc"
PUBLIC = REPO / "map-visualizer" / "public" / "assets" / "sprites" / "portraits" / "npc"
INDEX_PATHS = (
    REPO / "assets_index.json",
    REPO / "map-visualizer" / "public" / "assets" / "assets_index.json",
)

W, H = 384, 512

NPCS: dict[str, dict[str, object]] = {
    "bettan": {"skin": (168, 132, 108), "hair": (42, 32, 28), "cloth": (72, 48, 36), "trim": (110, 86, 48)},
    "kellow": {"skin": (176, 140, 112), "hair": (90, 70, 48), "cloth": (48, 52, 44), "trim": (120, 80, 40)},
    "ilve": {"skin": (180, 148, 124), "hair": (180, 168, 150), "cloth": (88, 86, 92), "trim": (200, 196, 188)},
    "hallam": {"skin": (150, 118, 92), "hair": (32, 28, 24), "cloth": (70, 58, 48), "trim": (140, 90, 40)},
    "wat": {"skin": (160, 128, 96), "hair": (120, 108, 88), "cloth": (56, 48, 40), "trim": (40, 36, 32)},
    "tam": {"skin": (158, 122, 98), "hair": (36, 30, 26), "cloth": (64, 52, 44), "trim": (90, 70, 50)},
    "sela": {"skin": (186, 154, 128), "hair": (70, 48, 36), "cloth": (92, 70, 58), "trim": (140, 120, 100)},
    "ned": {"skin": (164, 130, 104), "hair": (48, 40, 34), "cloth": (60, 56, 50), "trim": (80, 76, 70)},
    "hessian": {"skin": (148, 116, 90), "hair": (28, 24, 22), "cloth": (50, 46, 42), "trim": (70, 64, 58)},
    "vale": {"skin": (170, 140, 118), "hair": (36, 32, 30), "cloth": (40, 38, 44), "trim": (90, 70, 50)},
}


def paint(stem: str) -> Image.Image:
    pal = NPCS[stem]
    skin = pal["skin"]  # type: ignore[assignment]
    hair = pal["hair"]  # type: ignore[assignment]
    cloth = pal["cloth"]  # type: ignore[assignment]
    trim = pal["trim"]  # type: ignore[assignment]
    img = Image.new("RGB", (W, H), (12, 12, 14))
    draw = ImageDraw.Draw(img)
    draw.rectangle((40, 280, 344, 512), fill=cloth)
    draw.rectangle((40, 280, 344, 310), fill=trim)
    draw.ellipse((96, 70, 288, 290), fill=skin)
    draw.ellipse((90, 40, 294, 180), fill=hair)
    draw.ellipse((140, 150, 178, 178), fill=(24, 20, 18))
    draw.ellipse((206, 150, 244, 178), fill=(24, 20, 18))
    draw.arc((150, 200, 234, 250), 20, 160, fill=(80, 50, 44), width=3)
    return img


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    PUBLIC.mkdir(parents=True, exist_ok=True)
    for stem in NPCS:
        img = paint(stem)
        dest = OUT / f"{stem}_portrait.png"
        img.save(dest)
        shutil.copy2(dest, PUBLIC / dest.name)
        print(f"wrote {dest.relative_to(REPO)}")
    rels = [f"sprites/portraits/npc/{stem}_portrait.png" for stem in NPCS]
    for path in INDEX_PATHS:
        data = json.loads(path.read_text(encoding="utf-8"))
        for stem, rel in zip(NPCS, rels, strict=True):
            data[rel] = {
                "type": "image",
                "status": "indexed",
                "kind": stem,
                "category": "portraits",
                "asset_id": f"asset.npc.{stem}",
                "role": "portrait",
                "frames": 1,
                "note": "Hollowbeck NPC HUD bust. Explore-only.",
            }
        path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
