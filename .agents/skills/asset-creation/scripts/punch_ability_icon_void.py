"""Punch near-black void to alpha on already-brightened HUD icons."""

from __future__ import annotations

import time
from pathlib import Path

from PIL import Image

REPO = Path(__file__).resolve().parents[4]
ROOT = REPO / "assets" / "sprites" / "abilities" / "icons"
PUBLIC = REPO / "map-visualizer" / "public" / "assets" / "sprites" / "abilities" / "icons"
VOID = 12
FEATHER = 18


def punch(im: Image.Image) -> Image.Image:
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
            if peak <= VOID:
                px[x, y] = (0, 0, 0, 0)
            elif peak < VOID + FEATHER:
                na = int(255 * (peak - VOID) / FEATHER)
                px[x, y] = (r, g, b, min(a, na))
    return im


def _write(path: Path, img: Image.Image) -> None:
    tmp = path.with_suffix(".tmp.png")
    img.save(tmp)
    for attempt in range(8):
        try:
            tmp.replace(path)
            return
        except OSError:
            time.sleep(0.3 * (attempt + 1))
    img.save(path)
    tmp.unlink(missing_ok=True)


def _copy(src: Path, dest: Path) -> None:
    dest.parent.mkdir(parents=True, exist_ok=True)
    data = src.read_bytes()
    tmp = dest.with_suffix(".tmp.png")
    for attempt in range(8):
        try:
            tmp.write_bytes(data)
            tmp.replace(dest)
            return
        except OSError:
            if tmp.exists():
                tmp.unlink(missing_ok=True)
            time.sleep(0.3 * (attempt + 1))
    dest.write_bytes(data)


def main() -> None:
    for src in sorted(ROOT.glob("*.png")):
        if src.name.endswith(".tmp.png"):
            continue
        out = punch(Image.open(src))
        _write(src, out)
        _copy(src, PUBLIC / src.name)
        print(f"punched {src.name}")


if __name__ == "__main__":
    main()
