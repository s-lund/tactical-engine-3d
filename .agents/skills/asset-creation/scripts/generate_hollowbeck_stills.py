"""Paint Hollowbeck explore stills (1536×1024) and copy into the visualizer.

Visualizer-only. Distinct rooms so tavern/cemetery/mine do not share mill timber.
"""

from __future__ import annotations

import json
import shutil
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

REPO = Path(__file__).resolve().parents[4]
STILL_ROOT = REPO / "assets" / "sprites" / "environments"
PUBLIC_ROOT = REPO / "map-visualizer" / "public" / "assets" / "sprites" / "environments"
INDEX_PATHS = (
    REPO / "assets_index.json",
    REPO / "map-visualizer" / "public" / "assets" / "assets_index.json",
)

W, H = 1536, 1024

# loc suffix → (palette dark, mid, lite, kind for ground tiles)
ROOMS: dict[str, tuple[tuple[int, int, int], tuple[int, int, int], tuple[int, int, int], str]] = {
    "tavern": ((28, 18, 12), (62, 38, 22), (120, 88, 48), "plank"),
    "street": ((22, 24, 26), (48, 52, 50), (90, 92, 78), "dirt"),
    "chapel": ((18, 18, 22), (42, 40, 46), (88, 82, 72), "stone"),
    "smithy": ((24, 14, 10), (70, 32, 18), (140, 70, 28), "stone"),
    "grounds": ((20, 24, 18), (46, 52, 32), (86, 90, 48), "dirt"),
    "desecrated_row": ((18, 20, 16), (40, 42, 30), (78, 74, 52), "dirt"),
    "shed": ((22, 18, 14), (54, 42, 28), (96, 78, 48), "plank"),
    "crypt": ((14, 14, 16), (32, 34, 38), (64, 62, 58), "stone"),
    "m1": ((16, 16, 14), (38, 36, 28), (70, 64, 42), "stone"),
    "m2": ((14, 16, 18), (32, 38, 40), (58, 70, 68), "stone"),
    "m3": ((12, 18, 22), (28, 42, 48), (48, 72, 78), "stone"),
    "m4": ((16, 14, 12), (40, 32, 24), (72, 58, 36), "stone"),
    "m5": ((18, 16, 14), (44, 36, 28), (80, 62, 40), "stone"),
    "m6": ((10, 10, 12), (28, 26, 24), (90, 70, 36), "stone"),
    "m7": ((12, 12, 14), (34, 30, 28), (68, 52, 40), "stone"),
}


def _noise(h: int, w: int, seed: int, scale: float) -> np.ndarray:
    rng = np.random.default_rng(seed)
    small = max(4, int(min(h, w) / scale))
    base = rng.random((small, small))
    img = Image.fromarray((base * 255).astype(np.uint8), mode="L")
    return np.asarray(img.resize((w, h), Image.Resampling.BICUBIC), dtype=np.float32) / 255.0


def paint_room(key: str) -> Image.Image:
    dark, mid, lite, _kind = ROOMS[key]
    seed = sum(ord(ch) for ch in key) * 17
    n1 = _noise(H, W, seed, 18)
    n2 = _noise(H, W, seed + 9, 7)
    yy = np.linspace(0, 1, H)[:, None]
    xx = np.linspace(0, 1, W)[None, :]
    sky = 0.12 + 0.18 * (1.0 - yy) + 0.08 * n1
    floor = 0.22 + 0.25 * n2 + 0.12 * np.clip((yy - 0.42) * 1.6, 0, 1)
    # Isometric diamond floor in the lower 2/3.
    cx, cy = 0.50, 0.62
    dx = np.abs(xx - cx) / 0.42
    dy = np.abs(yy - cy) / 0.28
    diamond = (dx + dy) < 1.0
    t = np.where(diamond, floor, sky)
    rgb = np.zeros((H, W, 3), dtype=np.float32)
    for i, (a, b) in enumerate(zip(dark, lite)):
        rgb[..., i] = a + (b - a) * t
    rgb = rgb * (0.85 + 0.3 * n1[..., None])
    # Furniture blocks per room.
    img = Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8), mode="RGB")
    draw = ImageDraw.Draw(img)
    if key == "tavern":
        # Hearth, bar, tables — readable as a public house, not a mill floor.
        draw.rectangle((180, 220, 1350, 420), fill=dark)  # back wall
        draw.rectangle((220, 260, 520, 400), fill=lite)  # hearth glow
        draw.rectangle((200, 400, 540, 520), fill=(40, 22, 14))
        draw.rectangle((560, 300, 1280, 380), fill=mid)  # bar
        draw.rectangle((580, 380, 1260, 500), fill=dark)
        for tx, ty in ((280, 620), (640, 680), (1000, 620), (480, 780)):
            draw.ellipse((tx, ty, tx + 220, ty + 90), fill=mid)
            draw.rectangle((tx + 90, ty + 70, tx + 130, ty + 140), fill=dark)
        draw.rectangle((1180, 200, 1280, 520), fill=(90, 40, 20))  # post
        draw.rectangle((260, 200, 340, 520), fill=(90, 40, 20))
    elif key == "street":
        draw.polygon([(200, 820), (760, 620), (1320, 820), (760, 980)], fill=lite)
        draw.polygon([(280, 800), (760, 660), (1240, 800), (760, 920)], fill=mid)
        draw.rectangle((180, 280, 420, 620), fill=dark)
        draw.rectangle((1120, 300, 1380, 640), fill=dark)
        draw.rectangle((480, 240, 700, 520), fill=(40, 38, 36))
        draw.rectangle((860, 220, 1080, 500), fill=(38, 36, 34))
    elif key == "chapel":
        draw.polygon([(768, 180), (980, 420), (556, 420)], fill=mid)
        draw.rectangle((620, 420, 916, 820), fill=dark)
        draw.rectangle((740, 620, 796, 820), fill=lite)
    elif key == "smithy":
        draw.rectangle((540, 560, 1000, 780), fill=dark)
        draw.ellipse((700, 480, 860, 620), fill=lite)
        draw.rectangle((1180, 360, 1280, 760), fill=mid)
    elif key in {"grounds", "desecrated_row"}:
        for i in range(9):
            gx = 280 + (i % 3) * 320
            gy = 480 + (i // 3) * 140
            draw.polygon([(gx, gy + 80), (gx + 70, gy), (gx + 140, gy + 80)], fill=mid)
            draw.rectangle((gx + 50, gy + 80, gx + 90, gy + 130), fill=dark)
    elif key == "shed":
        draw.rectangle((480, 360, 1080, 820), fill=mid)
        draw.rectangle((700, 520, 860, 820), fill=dark)
        draw.rectangle((520, 600, 640, 700), fill=lite)
    elif key == "crypt":
        draw.rectangle((360, 300, 1180, 860), fill=dark)
        draw.rectangle((700, 420, 840, 860), fill=mid)
        draw.ellipse((640, 200, 900, 380), fill=(40, 38, 36))
    elif key.startswith("m"):
        draw.rectangle((200, 240, 1336, 860), fill=dark)
        draw.polygon([(200, 860), (768, 520), (1336, 860)], fill=mid)
        if key == "m3":
            draw.ellipse((560, 640, 980, 860), fill=(30, 50, 58))
        if key == "m6":
            draw.ellipse((620, 360, 700, 440), fill=lite)
            draw.ellipse((900, 380, 980, 460), fill=lite)
        if key == "m7":
            draw.ellipse((700, 500, 840, 640), fill=(70, 70, 72))
            draw.rectangle((640, 620, 900, 700), fill=(50, 48, 46))
        else:
            draw.rectangle((240, 300, 400, 820), fill=mid)
            draw.rectangle((1140, 300, 1300, 820), fill=mid)
    return img


def _still_index(key: str) -> dict[str, object]:
    return {
        "type": "image",
        "status": "indexed",
        "kind": key,
        "category": "environments",
        "asset_id": f"asset.env.{key}",
        "derived_from": f"loc.{key}",
        "role": "location_illustration",
        "frames": 1,
        "still": True,
        "note": "Hollowbeck explore viewport + HUD thumbnail. Not used in sandbox.",
    }


def merge_index(keys: list[str]) -> None:
    for path in INDEX_PATHS:
        data = json.loads(path.read_text(encoding="utf-8"))
        for key in keys:
            rel = f"sprites/environments/{key}/{key}.png"
            data[rel] = {**data.get(rel, {}), **_still_index(key)}
        path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")


def main() -> None:
    written: list[str] = []
    for key in ROOMS:
        img = paint_room(key)
        dest_dir = STILL_ROOT / key
        dest_dir.mkdir(parents=True, exist_ok=True)
        dest = dest_dir / f"{key}.png"
        img.save(dest)
        public_dir = PUBLIC_ROOT / key
        public_dir.mkdir(parents=True, exist_ok=True)
        shutil.copy2(dest, public_dir / dest.name)
        written.append(key)
        print(f"wrote {dest.relative_to(REPO)}")
    merge_index(written)


if __name__ == "__main__":
    main()
