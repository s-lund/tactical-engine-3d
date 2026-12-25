"""Validate an 8-dir sheet against the mage cell + binary-alpha contract."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from PIL import Image

DIRECTIONS = ["S", "SW", "W", "NW", "N", "NE", "E", "SE"]
FRAME = 256
SHEET = (2048, 256)
TOP = 31
HEIGHT = 210
FOOT = 15
CENTER_X = 128.0


def alphas(image: Image.Image) -> set[int]:
    unique: set[int] = set()
    pixels = image.convert("RGBA").load()
    width, height = image.size
    for y in range(height):
        for x in range(width):
            unique.add(pixels[x, y][3])
            if len(unique) > 2:
                return unique
    return unique


def bbox(image: Image.Image) -> tuple[int, int, int, int]:
    box = image.convert("RGBA").split()[-1].getbbox()
    if box is None:
        raise ValueError("empty frame")
    return box


def foot_contact_x(image: Image.Image, band: int = 8) -> float:
    alpha = image.convert("RGBA").split()[-1]
    box = alpha.getbbox()
    if box is None:
        raise ValueError("empty frame")
    left, top, right, bottom = box
    pixels = alpha.load()
    total = 0
    weight = 0
    y0 = max(top, bottom - band)
    for y in range(y0, bottom):
        for x in range(left, right):
            a = pixels[x, y]
            if a:
                total += x * a
                weight += a
    if weight == 0:
        return (left + right - 1) / 2
    return total / weight


def check_frame(
    path: Path,
    errors: list[str],
    *,
    target_height: int = HEIGHT,
    pose: str = "idle",
    stem: str = "",
) -> None:
    image = Image.open(path)
    if image.size != (FRAME, FRAME):
        errors.append(f"{path.name}: size {image.size}, expected {(FRAME, FRAME)}")
        return
    found = alphas(image)
    if found - {0, 255}:
        errors.append(f"{path.name}: non-binary alpha {sorted(found)[:8]}")
    left, top, right, bottom = bbox(image)
    height = bottom - top
    cx = (left + right - 1) / 2
    expected_top = TOP + (HEIGHT - target_height)
    # Combat poses extend a weapon, so the opaque bbox is wider/shorter than idle.
    # Foot pad stays strict (standing point). Height/top/center are looser.
    # Trunk LOD sheets keep canopy scale, so they are shorter than the mage cell.
    if pose == "trunk":
        if abs((FRAME - bottom) - FOOT) > 2:
            errors.append(f"{path.name}: foot pad {FRAME - bottom}, expected ~{FOOT}")
        foot_x = foot_contact_x(image)
        if abs(foot_x - CENTER_X) > 8:
            errors.append(f"{path.name}: foot x {foot_x:.1f}, expected ~{CENTER_X}")
        if abs(cx - CENTER_X) > 10:
            errors.append(f"{path.name}: center x {cx:.1f}, expected ~{CENTER_X}")
        return
    top_tol = 2 if pose == "idle" else 8
    height_tol = 4 if pose == "idle" else 12
    # Standing point is the feet at x=128, not the silhouette centroid.
    # Long quadrupeds can have bbox center far from 128 once paws are planted.
    cx_tol = 40
    foot_tol = 3 if pose == "idle" else 8
    relaxed_heap = pose == "downed" or "downed" in stem
    if relaxed_heap:
        top_tol = 20
        height_tol = 28
        # A crumpled heap is wider than a planted stance; keep the pile on-tile.
        cx_tol = 50
        foot_tol = 36
    if abs(top - expected_top) > top_tol:
        errors.append(f"{path.name}: top {top}, expected ~{expected_top}")
    if abs(height - target_height) > height_tol:
        errors.append(f"{path.name}: height {height}, expected ~{target_height}")
    if abs((FRAME - bottom) - FOOT) > 2:
        errors.append(f"{path.name}: foot pad {FRAME - bottom}, expected ~{FOOT}")
    foot_x = foot_contact_x(image)
    if abs(foot_x - CENTER_X) > foot_tol:
        errors.append(f"{path.name}: foot x {foot_x:.1f}, expected ~{CENTER_X}")
    if abs(cx - CENTER_X) > cx_tol:
        errors.append(f"{path.name}: center x {cx:.1f}, expected ~{CENTER_X}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stem", required=True)
    parser.add_argument("--asset-dir", required=True, type=Path)
    parser.add_argument(
        "--pose",
        choices=("idle", "attack", "defend", "hit", "downed", "trunk"),
        default="idle",
    )
    parser.add_argument(
        "--target-height",
        type=int,
        default=HEIGHT,
        help="Expected opaque bbox height. Mage/trees 210; chest-high bushes ~148.",
    )
    args = parser.parse_args()
    asset_dir = args.asset_dir.resolve()
    stem = args.stem
    prefix = stem if args.pose == "idle" else f"{stem}_{args.pose}"
    errors: list[str] = []

    frames_dir = asset_dir / "raw_frames"
    for index, direction in enumerate(DIRECTIONS):
        path = frames_dir / f"{prefix}_{index}_{direction}.png"
        if not path.exists():
            errors.append(f"missing {path}")
            continue
        check_frame(
            path,
            errors,
            target_height=args.target_height,
            pose=args.pose,
            stem=stem,
        )

    sheet = asset_dir / f"{prefix}_spritesheet_2048x256.png"
    if not sheet.exists():
        errors.append(f"missing {sheet}")
    else:
        image = Image.open(sheet)
        if image.size != SHEET:
            errors.append(f"{sheet.name}: size {image.size}, expected {SHEET}")
        found = alphas(image)
        if found - {0, 255}:
            errors.append(f"{sheet.name}: non-binary alpha {sorted(found)[:8]}")

    if errors:
        print("FAIL")
        for line in errors:
            print(f"  {line}")
        sys.exit(1)
    print("PASS")
    print(f"  8 frames + sheet for {prefix} match mage cell and binary alpha")


if __name__ == "__main__":
    main()
