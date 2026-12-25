"""Lift HUD ability-icon midtones; keep the #000000 void.

One-shot exposure pass for grimdark thumbnails that recede at 28px.
Do not re-run on already-lifted files.
"""

from __future__ import annotations

import shutil
from pathlib import Path

from PIL import Image

REPO = Path(__file__).resolve().parents[4]
ROOT = REPO / "assets" / "sprites" / "abilities" / "icons"
PUBLIC = REPO / "map-visualizer" / "public" / "assets" / "sprites" / "abilities" / "icons"

GAMMA = 0.62
GAIN = 1.35
FILL = 0.22
SAT = 1.15
VOID_MAX = 8


def _brighten(im: Image.Image) -> Image.Image:
    im = im.convert("RGBA")
    px = im.load()
    assert px is not None
    width, height = im.size
    for y in range(height):
        for x in range(width):
            r, g, b, a = px[x, y]
            peak = r if r >= g else g
            if b > peak:
                peak = b
            if peak <= VOID_MAX:
                continue
            rf = min(255.0, ((r / 255.0) ** GAMMA) * GAIN * 255.0)
            gf = min(255.0, ((g / 255.0) ** GAMMA) * GAIN * 255.0)
            bf = min(255.0, ((b / 255.0) ** GAMMA) * GAIN * 255.0)
            rf = rf + (255.0 - rf) * FILL
            gf = gf + (255.0 - gf) * FILL
            bf = bf + (255.0 - bf) * FILL
            luma = 0.299 * rf + 0.587 * gf + 0.114 * bf
            rf = luma + (rf - luma) * SAT
            gf = luma + (gf - luma) * SAT
            bf = luma + (bf - luma) * SAT
            px[x, y] = (
                max(0, min(255, int(rf + 0.5))),
                max(0, min(255, int(gf + 0.5))),
                max(0, min(255, int(bf + 0.5))),
                a,
            )
    return im


def main() -> None:
    ROOT.mkdir(parents=True, exist_ok=True)
    PUBLIC.mkdir(parents=True, exist_ok=True)
    paths = sorted(ROOT.glob("*.png"))
    if not paths:
        raise SystemExit(f"no icons in {ROOT}")
    for src in paths:
        img = Image.open(src)
        out = _brighten(img)
        out.save(src)
        shutil.copy2(src, PUBLIC / src.name)
        print(f"brightened {src.name}")


if __name__ == "__main__":
    main()
