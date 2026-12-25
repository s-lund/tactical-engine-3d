"""Carve a bole-only trunk cell from a leafless trunk + canopy measurement.

Keeps a fitted vertical column (root flare at the foot). Drops foliage,
twig crowns, and pale canopy outlines so zoomed-in LOD is trunk only.
"""

from __future__ import annotations

import argparse
import shutil
from pathlib import Path

from PIL import Image

FRAME = 256
FOOT = 15
DIRECTIONS = ["S", "SW", "W", "NW", "N", "NE", "E", "SE"]
CENTER_X = 128

# Minimum bole height so a pine is not just a 20px stub under needles.
MIN_BOLE = {"oak_tree": 68, "birch_tree": 108, "pine_tree": 92}
MAX_BOLE = {"oak_tree": 78, "birch_tree": 138, "pine_tree": 100}
MAX_HALF = {"oak_tree": 32, "birch_tree": 16, "pine_tree": 10}


def is_foliage(r: int, g: int, b: int) -> bool:
    return g >= r + 10 and g >= b + 6 and g > 40


def is_pale_outline(r: int, g: int, b: int) -> bool:
    return min(r, g, b) > 190 and max(r, g, b) - min(r, g, b) < 24


def is_wood(r: int, g: int, b: int, a: int) -> bool:
    if a < 255:
        return False
    if is_foliage(r, g, b) or is_pale_outline(r, g, b):
        return False
    return True


def wood_span(pixels, y: int) -> tuple[int, int] | None:
    xs = [x for x in range(FRAME) if is_wood(*pixels[x, y])]
    if not xs:
        return None
    return min(xs), max(xs)


def measure_bole(canopy: Image.Image, stem: str) -> tuple[int, int]:
    """Return (half_width, bole_height) from the canopy cell."""
    pixels = canopy.load()
    foot_y = FRAME - FOOT - 1
    halfs: list[int] = []
    last_good = foot_y
    for y in range(foot_y, 20, -1):
        span = wood_span(pixels, y)
        if span is None:
            greens = sum(
                1
                for x in range(FRAME)
                if canopy.getpixel((x, y))[3] == 255
                and is_foliage(*canopy.getpixel((x, y))[:3])
            )
            if greens > 8:
                break
            continue
        left, right = span
        half = max(right - CENTER_X, CENTER_X - left, 1)
        if halfs:
            typical = sorted(halfs)[len(halfs) // 2]
            if half > typical * 2.4 and y < foot_y - 12:
                break
        halfs.append(half)
        last_good = y
        greens = sum(
            1
            for x in range(left, right + 1)
            if is_foliage(*pixels[x, y][:3])
        )
        woods = right - left + 1
        if woods > 0 and greens > woods * 0.55:
            break

    half_w = MAX_HALF[stem]
    lower = [h for i, h in enumerate(halfs) if i < max(6, len(halfs) // 3)] or halfs
    if lower:
        lower.sort()
        half_w = max(8, lower[len(lower) // 2])
    half_w = min(MAX_HALF[stem], half_w)
    height = foot_y - last_good + 1
    height = max(MIN_BOLE[stem], min(MAX_BOLE[stem], height))
    return half_w, height


def carve_bole(
    trunk: Image.Image, half_w: int, bole_h: int
) -> Image.Image:
    out = Image.new("RGBA", (FRAME, FRAME), (0, 0, 0, 0))
    src = trunk.load()
    dst = out.load()
    foot_y = FRAME - FOOT - 1
    top_y = foot_y - bole_h + 1
    root_y = foot_y - 18
    for y in range(top_y, FRAME):
        t = 0.0 if bole_h <= 1 else (foot_y - y) / bole_h
        allow = half_w + int(half_w * 0.55 * max(0.0, (y - root_y) / 18)) if y >= root_y else half_w
        allow = max(allow, half_w)
        for x in range(FRAME):
            r, g, b, a = src[x, y]
            if not is_wood(r, g, b, a):
                continue
            if abs(x - CENTER_X) > allow:
                continue
            dst[x, y] = (r, g, b, 255)
    box = out.split()[-1].getbbox()
    if box is not None:
        left, _top, right, _bottom = box
        cx = (left + right - 1) / 2
        shift = int(round(CENTER_X - cx))
        if shift != 0:
            shifted = Image.new("RGBA", (FRAME, FRAME), (0, 0, 0, 0))
            shifted.paste(out, (shift, 0), out)
            return shifted
    return out


def stitch(frames: list[Image.Image]) -> Image.Image:
    sheet = Image.new("RGBA", (2048, FRAME), (0, 0, 0, 0))
    for i, frame in enumerate(frames):
        sheet.paste(frame, (i * FRAME, 0), frame)
    return sheet


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stem", required=True)
    parser.add_argument("--asset-dir", required=True, type=Path)
    args = parser.parse_args()
    asset_dir = args.asset_dir.resolve()
    stem = args.stem
    frames_dir = asset_dir / "raw_frames"
    cells: list[Image.Image] = []
    for index, direction in enumerate(DIRECTIONS):
        canopy = Image.open(
            frames_dir / f"{stem}_{index}_{direction}.png"
        ).convert("RGBA")
        trunk = Image.open(
            frames_dir / f"{stem}_trunk_{index}_{direction}.png"
        ).convert("RGBA")
        half_w, bole_h = measure_bole(canopy, stem)
        carved = carve_bole(trunk, half_w, bole_h)
        dest = frames_dir / f"{stem}_trunk_{index}_{direction}.png"
        carved.save(dest)
        cells.append(carved)
        print(f"{dest.name} half_w={half_w} bole_h={bole_h}")

    sheet = stitch(cells)
    sheet_path = asset_dir / f"{stem}_trunk_spritesheet_2048x256.png"
    sheet.save(sheet_path)
    repo = asset_dir
    while repo != repo.parent:
        if (repo / "assets_index.json").exists() and (repo / "map-visualizer").is_dir():
            break
        repo = repo.parent
    rel = asset_dir.relative_to(repo / "assets")
    public = repo / "map-visualizer" / "public" / "assets" / rel
    public.mkdir(parents=True, exist_ok=True)
    (public / "raw_frames").mkdir(parents=True, exist_ok=True)
    shutil.copy2(sheet_path, public / sheet_path.name)
    for path in frames_dir.glob(f"{stem}_trunk_*.png"):
        shutil.copy2(path, public / "raw_frames" / path.name)
    print(f"wrote {sheet_path.name}")


if __name__ == "__main__":
    main()
