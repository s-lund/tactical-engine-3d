"""Fit 8 source renders into mage-matching 256 cells and a 2048x256 sheet."""

from __future__ import annotations

import argparse
import shutil
from collections import deque
from pathlib import Path

from PIL import Image, ImageChops, ImageFilter

from asset_review import clear_seeded_voids, load_void_seeds, save_contact_sheet

FRAME_SIZE = 256
SHEET_W = 2048
TARGET_HEIGHT = 210
TOP_PADDING = 31
FOOT_GAP = 15
DIRECTIONS = ["S", "SW", "W", "NW", "N", "NE", "E", "SE"]
BG_LUMA = 8
SHADOW_LUMA = 24
SHADOW_MIN_Y_FRAC = 0.88
ALPHA_CUTOFF = 96
LUMA_FLOOR = 32


def _luma(pixel: tuple[int, int, int, int]) -> int:
    r, g, b, _a = pixel
    return (r + g + b) // 3


def _is_void(pixel: tuple[int, int, int, int], limit: int) -> bool:
    r, g, b, a = pixel
    if a < 8:
        return True
    return _luma((r, g, b, a)) <= limit and max(r, g, b) - min(r, g, b) <= 14


def _flood(image: Image.Image, predicate) -> list[list[bool]]:
    width, height = image.size
    pixels = image.load()
    seen = [[False] * width for _ in range(height)]
    queue: deque[tuple[int, int]] = deque()

    def push(x: int, y: int) -> None:
        if 0 <= x < width and 0 <= y < height and not seen[y][x]:
            if predicate(pixels[x, y]):
                seen[y][x] = True
                queue.append((x, y))

    for x in range(width):
        push(x, 0)
        push(x, height - 1)
    for y in range(height):
        push(0, y)
        push(width - 1, y)

    while queue:
        x, y = queue.popleft()
        push(x + 1, y)
        push(x - 1, y)
        push(x, y + 1)
        push(x, y - 1)
    return seen


def punch_background(image: Image.Image) -> Image.Image:
    """Clear edge-connected void. Do not tunnel into dark clothing."""
    rgba = image.convert("RGBA")
    width, height = rgba.size
    void = _flood(rgba, lambda p: _is_void(p, BG_LUMA))
    pixels = rgba.load()
    min_shadow_y = int(height * SHADOW_MIN_Y_FRAC)

    def is_contact_shadow(pixel: tuple[int, int, int, int], x: int, y: int) -> bool:
        if void[y][x]:
            return True
        if y < min_shadow_y:
            return False
        r, g, b, a = pixel
        if a < 8:
            return True
        if _luma(pixel) > SHADOW_LUMA:
            return False
        return max(r, g, b) - min(r, g, b) <= 10

    seen = [row[:] for row in void]
    queue: deque[tuple[int, int]] = deque()
    for y in range(height):
        for x in range(width):
            if seen[y][x]:
                queue.append((x, y))
    while queue:
        x, y = queue.popleft()
        for nx, ny in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
            if 0 <= nx < width and 0 <= ny < height and not seen[ny][nx]:
                if is_contact_shadow(pixels[nx, ny], nx, ny):
                    seen[ny][nx] = True
                    queue.append((nx, ny))

    out = rgba.copy()
    out_px = out.load()
    for y in range(height):
        for x in range(width):
            if seen[y][x]:
                out_px[x, y] = (0, 0, 0, 0)
    return out


def binarize_alpha(image: Image.Image, cutoff: int = ALPHA_CUTOFF) -> Image.Image:
    out = image.copy()
    pixels = out.load()
    width, height = out.size
    for y in range(height):
        for x in range(width):
            r, g, b, a = pixels[x, y]
            if a < cutoff:
                pixels[x, y] = (0, 0, 0, 0)
            else:
                pixels[x, y] = (r, g, b, 255)
    return out


def thicken_and_lift(
    image: Image.Image, *, luma_floor: int = LUMA_FLOOR
) -> Image.Image:
    alpha = image.getchannel("A")
    grown = alpha.filter(ImageFilter.MaxFilter(3))
    ring = ImageChops.subtract(grown, alpha)
    out = image.copy()
    pixels = out.load()
    ring_px = ring.load()
    width, height = out.size
    for y in range(height):
        for x in range(width):
            r, g, b, a = pixels[x, y]
            if ring_px[x, y] > 0:
                pixels[x, y] = (22, 18, 14, 255)
                continue
            if a < 255:
                continue
            lum = (r + g + b) / 3
            if lum < luma_floor:
                scale = luma_floor / max(lum, 1)
                pixels[x, y] = (
                    min(255, int(r * scale)),
                    min(255, int(g * scale)),
                    min(255, int(b * scale)),
                    255,
                )
    return out


def foreground_bbox(image: Image.Image) -> tuple[int, int, int, int]:
    box = image.split()[-1].getbbox()
    if box is None:
        raise ValueError("Frame has no foreground")
    return box


def foot_contact_x(image: Image.Image, band: int = 8) -> float:
    """Centroid X of the lowest opaque rows — the standing point, not bbox center."""
    alpha = image.split()[-1]
    box = alpha.getbbox()
    if box is None:
        return image.size[0] / 2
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


def _foot_aligned_paste(scaled: Image.Image) -> tuple[int, int]:
    """Plant feet on cell (128, 241). Do not center the silhouette bbox."""
    new_w, new_h = scaled.size
    paste_x = round(128.0 - foot_contact_x(scaled))
    paste_x = max(0, min(FRAME_SIZE - new_w, paste_x))
    paste_y = FRAME_SIZE - FOOT_GAP - new_h
    if paste_y < 0:
        paste_y = 0
    return paste_x, paste_y


def fit_to_mage_cell(
    image: Image.Image,
    *,
    target_height: int = TARGET_HEIGHT,
    luma_floor: int = LUMA_FLOOR,
) -> Image.Image:
    punched = punch_background(image)
    left, top, right, bottom = foreground_bbox(punched)
    cropped = punched.crop((left, top, right, bottom))
    src_w, src_h = cropped.size
    scale = target_height / src_h
    new_w = max(1, round(src_w * scale))
    new_h = target_height
    if new_w > FRAME_SIZE - 4:
        scale = (FRAME_SIZE - 4) / src_w
        new_w = FRAME_SIZE - 4
        new_h = max(1, round(src_h * scale))
    scaled = cropped.resize((new_w, new_h), Image.Resampling.LANCZOS)
    scaled = thicken_and_lift(binarize_alpha(scaled), luma_floor=luma_floor)
    cell = Image.new("RGBA", (FRAME_SIZE, FRAME_SIZE), (0, 0, 0, 0))
    paste_x, paste_y = _foot_aligned_paste(scaled)
    cell.paste(scaled, (paste_x, paste_y), scaled)
    return cell


def scale_for_mage_fit(
    image: Image.Image, *, target_height: int = TARGET_HEIGHT
) -> float:
    """Scale that fit_to_mage_cell would apply to this source."""
    punched = punch_background(image)
    left, top, right, bottom = foreground_bbox(punched)
    src_w, src_h = right - left, bottom - top
    scale = target_height / src_h
    new_w = max(1, round(src_w * scale))
    if new_w > FRAME_SIZE - 4:
        scale = (FRAME_SIZE - 4) / src_w
    return scale


def fit_with_fixed_scale(
    image: Image.Image,
    scale: float,
    *,
    luma_floor: int = LUMA_FLOOR,
) -> Image.Image:
    """Foot-align at the given scale so a trunk sheet matches its canopy."""
    punched = punch_background(image)
    left, top, right, bottom = foreground_bbox(punched)
    cropped = punched.crop((left, top, right, bottom))
    src_w, src_h = cropped.size
    new_w = max(1, round(src_w * scale))
    new_h = max(1, round(src_h * scale))
    if new_w > FRAME_SIZE - 4:
        shrink = (FRAME_SIZE - 4) / src_w
        new_w = FRAME_SIZE - 4
        new_h = max(1, round(src_h * shrink))
    if new_h > TARGET_HEIGHT:
        shrink = TARGET_HEIGHT / new_h
        new_w = max(1, round(new_w * shrink))
        new_h = TARGET_HEIGHT
    scaled = cropped.resize((new_w, new_h), Image.Resampling.LANCZOS)
    scaled = thicken_and_lift(binarize_alpha(scaled), luma_floor=luma_floor)
    cell = Image.new("RGBA", (FRAME_SIZE, FRAME_SIZE), (0, 0, 0, 0))
    paste_x, paste_y = _foot_aligned_paste(scaled)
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
    parser.add_argument("--stem", required=True, help="File prefix, e.g. fighter")
    parser.add_argument(
        "--asset-dir",
        required=True,
        type=Path,
        help="Folder containing source_renders/",
    )
    parser.add_argument(
        "--pose",
        choices=("idle", "attack", "defend", "hit", "downed", "trunk"),
        default="idle",
        help="Combatants: idle plus attack/defend/hit. Trees: idle canopy plus trunk LOD.",
    )
    parser.add_argument(
        "--match-scale-stem",
        default=None,
        help="Use this stem's idle source scale (same dir) instead of fitting height. Trunk LOD.",
    )
    parser.add_argument(
        "--target-height",
        type=int,
        default=TARGET_HEIGHT,
        help="Foreground height in the 256 cell. Mage/trees use 210; chest-high bushes ~148.",
    )
    parser.add_argument(
        "--luma-floor",
        type=int,
        default=LUMA_FLOOR,
        help="Lift opaque pixels below this luma so they survive gray/brown tiles. Bushes ~52.",
    )
    parser.add_argument("--void-seeds", type=Path, help="Reviewed PNG basename -> normalized [x,y] seed lists")
    parser.add_argument("--contact-sheet", type=Path, help="Gray/checker preview; defaults to tmp/visual-checks/<prefix>_contact.png")
    parser.add_argument("--no-public-copy", action="store_true", help="Build locally for review without publishing to the visualizer")
    args = parser.parse_args()

    asset_dir = args.asset_dir.resolve()
    stem = args.stem
    prefix = stem if args.pose == "idle" else f"{stem}_{args.pose}"
    seeds = load_void_seeds(args.void_seeds)
    source_dir = asset_dir / "source_renders"
    for name in seeds:
        if not (source_dir / name).is_file():
            raise ValueError(f"Void manifest references missing source: {name}")
    frames_dir = asset_dir / "raw_frames"
    frames_dir.mkdir(parents=True, exist_ok=True)

    frames: list[Image.Image] = []

    def read_source(path: Path) -> Image.Image:
        with Image.open(path) as source:
            return clear_seeded_voids(source, seeds.get(path.name, []), name=path.name)

    for index, direction in enumerate(DIRECTIONS):
        src = source_dir / f"{prefix}_{index}_{direction}.png"
        if not src.exists():
            raise FileNotFoundError(src)
        if args.match_scale_stem:
            idle_src = source_dir / f"{args.match_scale_stem}_{index}_{direction}.png"
            if not idle_src.exists():
                raise FileNotFoundError(idle_src)
            scale = scale_for_mage_fit(
                read_source(idle_src), target_height=args.target_height
            )
            cell = fit_with_fixed_scale(
                read_source(src), scale, luma_floor=args.luma_floor
            )
        else:
            cell = fit_to_mage_cell(
                read_source(src),
                target_height=args.target_height,
                luma_floor=args.luma_floor,
            )
        frames.append(cell)

    # Validate every source/seed before replacing any output frame.
    for index, (direction, cell) in enumerate(zip(DIRECTIONS, frames)):
        dest = frames_dir / f"{prefix}_{index}_{direction}.png"
        cell.save(dest)
        print(f"wrote {dest.name} {cell.size}")

    sheet = stitch(frames)
    sheet_path = asset_dir / f"{prefix}_spritesheet_2048x256.png"
    sheet.save(sheet_path)
    print(f"wrote {sheet_path.name} {sheet.size}")

    repo = repo_root_from_asset(asset_dir)
    contact_path = args.contact_sheet or repo / "tmp" / "visual-checks" / f"{prefix}_contact.png"
    save_contact_sheet(frames, [f"{prefix} {d}" for d in DIRECTIONS], contact_path)
    print(f"review gray/checker preview: {contact_path}")
    if args.no_public_copy:
        return
    try:
        rel = asset_dir.relative_to(repo / "assets")
    except ValueError as exc:
        raise SystemExit(f"asset-dir must live under {repo / 'assets'}") from exc
    public_root = repo / "map-visualizer" / "public" / "assets" / rel
    public_frames = public_root / "raw_frames"
    public_frames.mkdir(parents=True, exist_ok=True)
    shutil.copy2(sheet_path, public_root / sheet_path.name)
    for frame_path in frames_dir.glob("*.png"):
        shutil.copy2(frame_path, public_frames / frame_path.name)
    print(f"copied into {public_root}")


if __name__ == "__main__":
    main()
