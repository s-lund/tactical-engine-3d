"""Fit 4 omnidirectional pulse frames into a 1024x256 orb sheet."""

from __future__ import annotations

import argparse
import shutil
import sys
from pathlib import Path

from PIL import Image

SKILL_SCRIPTS = Path(__file__).resolve().parent
sys.path.insert(0, str(SKILL_SCRIPTS))

from build_sheet import (  # noqa: E402
    ALPHA_CUTOFF,
    FRAME_SIZE,
    binarize_alpha,
    foreground_bbox,
    punch_background,
    thicken_and_lift,
)

PULSE_HEIGHTS = (58, 70, 86, 74)
SHEET_W = 1024
ORB_LUMA_FLOOR = 40


def fit_centered(
    image: Image.Image,
    target_height: int,
) -> Image.Image:
    punched = punch_background(image)
    left, top, right, bottom = foreground_bbox(punched)
    cropped = punched.crop((left, top, right, bottom))
    src_w, src_h = cropped.size
    scale = target_height / src_h
    new_w = max(1, round(src_w * scale))
    new_h = target_height
    if new_w > FRAME_SIZE - 8:
        scale = (FRAME_SIZE - 8) / src_w
        new_w = FRAME_SIZE - 8
        new_h = max(1, round(src_h * scale))
    scaled = cropped.resize((new_w, new_h), Image.Resampling.LANCZOS)
    scaled = thicken_and_lift(
        binarize_alpha(scaled, cutoff=ALPHA_CUTOFF), luma_floor=ORB_LUMA_FLOOR
    )
    cell = Image.new("RGBA", (FRAME_SIZE, FRAME_SIZE), (0, 0, 0, 0))
    paste_x = (FRAME_SIZE - new_w) // 2
    paste_y = (FRAME_SIZE - new_h) // 2
    cell.paste(scaled, (paste_x, paste_y), scaled)
    return cell


def stitch(frames: list[Image.Image]) -> Image.Image:
    sheet = Image.new("RGBA", (SHEET_W, FRAME_SIZE), (0, 0, 0, 0))
    for i, frame in enumerate(frames):
        sheet.paste(frame, (i * FRAME_SIZE, 0), frame)
    return sheet


def repo_root_from_asset(asset_dir: Path) -> Path:
    for parent in asset_dir.resolve().parents:
        if (parent / "assets_index.json").exists() and (parent / "map-visualizer").is_dir():
            return parent
    raise SystemExit(f"Could not find repo root above {asset_dir}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stem", default="mage_bolt")
    parser.add_argument(
        "--asset-dir",
        type=Path,
        default=Path("assets/sprites/projectiles/orb/mage_bolt"),
    )
    args = parser.parse_args()
    asset_dir = args.asset_dir.resolve()
    source = asset_dir / "source_renders"
    raw_dir = asset_dir / "raw_frames"
    raw_dir.mkdir(parents=True, exist_ok=True)
    frames: list[Image.Image] = []
    for i, height in enumerate(PULSE_HEIGHTS):
        src = source / f"{args.stem}_pulse_{i}.png"
        if not src.exists():
            raise SystemExit(f"Missing {src}")
        cell = fit_centered(Image.open(src).convert("RGBA"), height)
        raw_path = raw_dir / f"{args.stem}_pulse_{i}.png"
        cell.save(raw_path)
        left, top, right, bottom = foreground_bbox(cell)
        print(
            f"pulse {i}: bbox {right - left}x{bottom - top} "
            f"at ({left},{top})-({right},{bottom})"
        )
        frames.append(cell)
    sheet = stitch(frames)
    sheet_name = f"{args.stem}_spritesheet_1024x256.png"
    sheet_path = asset_dir / sheet_name
    sheet.save(sheet_path)
    print(f"wrote {sheet_path}")
    repo = repo_root_from_asset(asset_dir)
    public = (
        repo
        / "map-visualizer"
        / "public"
        / "assets"
        / "sprites"
        / "projectiles"
        / "orb"
        / args.stem
    )
    public.mkdir(parents=True, exist_ok=True)
    shutil.copy2(sheet_path, public / sheet_name)
    for raw in raw_dir.glob("*.png"):
        shutil.copy2(raw, public / raw.name)
    print(f"copied sheet to {public / sheet_name}")


if __name__ == "__main__":
    main()
