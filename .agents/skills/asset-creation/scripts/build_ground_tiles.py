"""Sample still floors into small repeating arena albedos.

Crops a ground patch from each explore still, makes it tileable, and mixes in
a readable dirt/plank/stone structure color-matched from that patch. Output is
a 128x128 albedo: one repeat per combat cell (TILE_SIZE 1.5). Visualizer-only;
the engine does not own tile art.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import shutil
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

REPO = Path(__file__).resolve().parents[4]
STILL_ROOT = REPO / "assets" / "sprites" / "environments"
OUT_ROOT = REPO / "assets" / "sprites" / "terrain" / "ground"
PUBLIC_ROOT = REPO / "map-visualizer" / "public" / "assets" / "sprites" / "terrain" / "ground"
INDEX_PATHS = (
    REPO / "assets_index.json",
    REPO / "map-visualizer" / "public" / "assets" / "assets_index.json",
)

TILE = 128


@dataclass(frozen=True)
class StillSpec:
    key: str
    still: Path
    kind: str  # plank | dirt | stone
    # Fractional crop of the still (left, top, right, bottom) in 0..1.
    crop: tuple[float, float, float, float]


# Floor patches: lower-middle of each still, away from lantern bloom and void.
STILLS: tuple[StillSpec, ...] = (
    StillSpec(
        "mill_floor",
        STILL_ROOT / "mill_floor" / "mill_floor.png",
        "plank",
        (0.28, 0.52, 0.62, 0.86),
    ),
    StillSpec(
        "loft",
        STILL_ROOT / "loft" / "loft.png",
        "plank",
        (0.22, 0.48, 0.55, 0.82),
    ),
    StillSpec(
        "millers_room",
        STILL_ROOT / "millers_room" / "millers_room.png",
        "plank",
        (0.30, 0.58, 0.68, 0.92),
    ),
    StillSpec(
        "grain_store",
        STILL_ROOT / "grain_store" / "grain_store.png",
        "dirt",
        (0.32, 0.55, 0.68, 0.90),
    ),
    StillSpec(
        "sluice_closed",
        STILL_ROOT / "sluice_gate" / "sluice_closed.png",
        "stone",
        (0.18, 0.58, 0.48, 0.92),
    ),
    StillSpec(
        "sluice_open",
        STILL_ROOT / "sluice_gate" / "sluice_open.png",
        "stone",
        (0.18, 0.58, 0.48, 0.92),
    ),
    StillSpec(
        "undercroft_knee",
        STILL_ROOT / "undercroft" / "undercroft_knee.png",
        "stone",
        (0.22, 0.50, 0.55, 0.82),
    ),
    StillSpec(
        "undercroft_waist",
        STILL_ROOT / "undercroft" / "undercroft_waist.png",
        "stone",
        (0.22, 0.50, 0.55, 0.82),
    ),
    StillSpec(
        "wheel_jammed",
        STILL_ROOT / "wheel_pit" / "wheel_jammed.png",
        "stone",
        (0.08, 0.62, 0.42, 0.95),
    ),
    StillSpec(
        "wheel_turning",
        STILL_ROOT / "wheel_pit" / "wheel_turning.png",
        "stone",
        (0.08, 0.62, 0.42, 0.95),
    ),
    StillSpec(
        "tavern",
        STILL_ROOT / "tavern" / "tavern.png",
        "plank",
        (0.28, 0.52, 0.68, 0.88),
    ),
    StillSpec(
        "street",
        STILL_ROOT / "street" / "street.png",
        "dirt",
        (0.28, 0.58, 0.68, 0.92),
    ),
    StillSpec(
        "chapel",
        STILL_ROOT / "chapel" / "chapel.png",
        "stone",
        (0.30, 0.55, 0.68, 0.90),
    ),
    StillSpec(
        "smithy",
        STILL_ROOT / "smithy" / "smithy.png",
        "stone",
        (0.30, 0.55, 0.68, 0.90),
    ),
    StillSpec(
        "grounds",
        STILL_ROOT / "grounds" / "grounds.png",
        "dirt",
        (0.28, 0.55, 0.70, 0.90),
    ),
    StillSpec(
        "desecrated_row",
        STILL_ROOT / "desecrated_row" / "desecrated_row.png",
        "dirt",
        (0.28, 0.52, 0.70, 0.90),
    ),
    StillSpec(
        "shed",
        STILL_ROOT / "shed" / "shed.png",
        "plank",
        (0.30, 0.52, 0.68, 0.88),
    ),
    StillSpec(
        "crypt",
        STILL_ROOT / "crypt" / "crypt.png",
        "stone",
        (0.28, 0.50, 0.68, 0.88),
    ),
    StillSpec(
        "m1",
        STILL_ROOT / "m1" / "m1.png",
        "stone",
        (0.28, 0.52, 0.70, 0.88),
    ),
    StillSpec(
        "m2",
        STILL_ROOT / "m2" / "m2.png",
        "stone",
        (0.28, 0.52, 0.70, 0.88),
    ),
    StillSpec(
        "m3",
        STILL_ROOT / "m3" / "m3.png",
        "stone",
        (0.28, 0.55, 0.70, 0.90),
    ),
    StillSpec(
        "m4",
        STILL_ROOT / "m4" / "m4.png",
        "stone",
        (0.28, 0.52, 0.70, 0.88),
    ),
    StillSpec(
        "m5",
        STILL_ROOT / "m5" / "m5.png",
        "stone",
        (0.28, 0.52, 0.70, 0.88),
    ),
    StillSpec(
        "m6",
        STILL_ROOT / "m6" / "m6.png",
        "stone",
        (0.28, 0.50, 0.70, 0.88),
    ),
    StillSpec(
        "m7",
        STILL_ROOT / "m7" / "m7.png",
        "stone",
        (0.28, 0.52, 0.70, 0.88),
    ),
)


def _luma(rgb: np.ndarray) -> np.ndarray:
    return (
        0.2126 * rgb[..., 0] + 0.7152 * rgb[..., 1] + 0.0722 * rgb[..., 2]
    )


def _crop_frac(image: Image.Image, box: tuple[float, float, float, float]) -> Image.Image:
    width, height = image.size
    left, top, right, bottom = box
    return image.crop(
        (
            int(left * width),
            int(top * height),
            int(right * width),
            int(bottom * height),
        )
    )


def _wrap_value_noise(size: int, rng: np.random.Generator, freq: int) -> np.ndarray:
    """Bilinear value noise that tiles on a size×size torus."""
    grid = rng.random((freq, freq)).astype(np.float32)
    ys = np.linspace(0, freq, size, endpoint=False)
    xs = np.linspace(0, freq, size, endpoint=False)
    y0 = np.floor(ys).astype(np.int32)
    x0 = np.floor(xs).astype(np.int32)
    fy = (ys - y0).astype(np.float32)
    fx = (xs - x0).astype(np.float32)
    y0 %= freq
    x0 %= freq
    y1 = (y0 + 1) % freq
    x1 = (x0 + 1) % freq
    n00 = grid[np.ix_(y0, x0)]
    n10 = grid[np.ix_(y1, x0)]
    n01 = grid[np.ix_(y0, x1)]
    n11 = grid[np.ix_(y1, x1)]
    fy3 = fy[:, None]
    fx3 = fx[None, :]
    return (
        n00 * (1 - fy3) * (1 - fx3)
        + n10 * fy3 * (1 - fx3)
        + n01 * (1 - fy3) * fx3
        + n11 * fy3 * fx3
    )


def _fbm(size: int, rng: np.random.Generator, octaves: int = 4) -> np.ndarray:
    total = np.zeros((size, size), dtype=np.float32)
    amp = 0.5
    norm = 0.0
    freq = 4
    for _ in range(octaves):
        total += amp * _wrap_value_noise(size, rng, freq)
        norm += amp
        amp *= 0.5
        freq = min(freq * 2, 32)
    return total / max(norm, 1e-6)


def _palette(arr: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    flat = arr.reshape(-1, 3).astype(np.float32)
    luma = _luma(flat)
    order = np.argsort(luma)
    n = order.size
    dark = np.median(flat[order[: max(n // 5, 1)]], axis=0)
    mid = np.median(flat, axis=0)
    lite = np.median(flat[order[int(n * 0.75) :]], axis=0)
    # Keep arena dark so cyan/amber overlays still read.
    def clamp(c: np.ndarray, lo: float, hi: float) -> np.ndarray:
        y = float(_luma(c[None, :])[0])
        if y < lo:
            c = np.clip(c * (lo / max(y, 1.0)), 0, 255)
        if y > hi:
            c = np.clip(c * (hi / max(y, 1.0)), 0, 255)
        return c

    return clamp(dark, 12, 36), clamp(mid, 28, 62), clamp(lite, 48, 88)


def _mix(a: np.ndarray, b: np.ndarray, t: np.ndarray) -> np.ndarray:
    t3 = np.clip(t, 0, 1)[..., None]
    return a * (1.0 - t3) + b * t3


def _planks(size: int, dark: np.ndarray, mid: np.ndarray, lite: np.ndarray, rng: np.random.Generator) -> np.ndarray:
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float32)
    n_planks = 4
    plank_h = size / n_planks
    idx = (np.floor(yy / plank_h).astype(np.int32) % n_planks)
    # Gaps wrap: first and last rows are both gap when plank_h divides size.
    along = yy % plank_h
    gap = (along < 2.5) | (along > plank_h - 2.5)
    shades = np.stack(
        [
            _mix(mid[None, None], dark[None, None], rng.random() * 0.4 + 0.15)[0, 0]
            for _ in range(n_planks)
        ]
    )
    base = shades[idx]
    grain = _fbm(size, rng, octaves=5)
    # Periodic streaks along the plank (X wraps via sin of 2πx/size).
    wrap_x = np.sin(xx * (2.0 * np.pi / size) * 3.0)
    streak = 0.55 + 0.45 * wrap_x * (0.4 + 0.6 * grain)
    detail = 0.74 + 0.26 * grain * (0.5 + 0.5 * streak)
    rgb = base * detail[..., None]
    knots = _wrap_value_noise(size, rng, 8)
    rgb = _mix(rgb, lite[None, None], (knots > 0.84).astype(np.float32) * 0.16)
    rgb[gap] = dark * 0.5
    return np.clip(rgb, 0, 255)


def _dirt(size: int, dark: np.ndarray, mid: np.ndarray, lite: np.ndarray, rng: np.random.Generator) -> np.ndarray:
    n1 = _fbm(size, rng, 5)
    n2 = _fbm(size, rng, 4)
    pebbles = _wrap_value_noise(size, rng, 16)
    rgb = _mix(dark[None, None], mid[None, None], n1)
    rgb = _mix(rgb, lite[None, None], (n2 * 0.35 + (pebbles > 0.78).astype(np.float32) * 0.25))
    speckle = _wrap_value_noise(size, rng, 32)
    rgb = _mix(rgb, lite[None, None], (speckle > 0.93).astype(np.float32) * 0.28)
    wet = 0.88 + 0.12 * n2
    return np.clip(rgb * wet[..., None], 0, 255)


def _stone(size: int, dark: np.ndarray, mid: np.ndarray, lite: np.ndarray, rng: np.random.Generator) -> np.ndarray:
    cells = 4
    pts = rng.random((cells * cells, 2)).astype(np.float32) * size
    yy, xx = np.mgrid[0:size, 0:size]
    coords = np.stack([xx, yy], axis=-1).astype(np.float32)
    delta = coords[:, :, None, :] - pts[None, None, :, :]
    delta = np.abs(delta)
    delta = np.minimum(delta, size - delta)
    d2 = (delta ** 2).sum(axis=-1)
    nearest = np.argmin(d2, axis=-1)
    ordered = np.sort(d2, axis=-1)
    edge = (np.sqrt(ordered[..., 1]) - np.sqrt(ordered[..., 0])) < 3.2
    shade = 0.35 + 0.65 * _wrap_value_noise(size, rng, 6)
    cell_tone = ((nearest * 17 + 11) % 23) / 22.0
    t = np.clip(0.35 + 0.5 * cell_tone + 0.15 * shade, 0, 1)
    rgb = _mix(dark[None, None], mid[None, None], t)
    grit = _fbm(size, rng, 4)
    rgb = _mix(rgb, lite[None, None], grit * 0.32)
    rgb = _mix(rgb, dark[None, None], ((1.0 - grit) * 0.18))
    rgb[edge] = dark * 0.45
    sheen = (1.0 - edge.astype(np.float32)) * (_fbm(size, rng, 2) > 0.72).astype(
        np.float32
    )
    rgb = _mix(rgb, lite[None, None], sheen * 0.16)
    return np.clip(rgb, 0, 255)


def _color_match(src: np.ndarray, target: np.ndarray) -> np.ndarray:
    s = src.astype(np.float32)
    t = target.astype(np.float32)
    out = np.empty_like(s)
    for c in range(3):
        sm, ss = s[..., c].mean(), max(s[..., c].std(), 1.0)
        tm, ts = t[..., c].mean(), max(t[..., c].std(), 1.0)
        out[..., c] = (s[..., c] - sm) * min(ts / ss, 1.6) + tm
    return np.clip(out, 0, 255)


def build_tile(spec: StillSpec) -> Image.Image:
    still = Image.open(spec.still).convert("RGB")
    patch = _crop_frac(still, spec.crop)
    # Keep grain for palette stats; do not paste the perspective crop (seams).
    patch = patch.filter(ImageFilter.UnsharpMask(radius=1.2, percent=80, threshold=2))
    sampled = np.asarray(patch.resize((TILE, TILE), Image.Resampling.LANCZOS), dtype=np.uint8)
    dark, mid, lite = _palette(sampled)
    seed = int(hashlib.sha256(spec.key.encode()).hexdigest()[:8], 16)
    rng = np.random.default_rng(seed)
    if spec.kind == "plank":
        structured = _planks(TILE, dark, mid, lite, rng)
    elif spec.kind == "dirt":
        structured = _dirt(TILE, dark, mid, lite, rng)
    else:
        structured = _stone(TILE, dark, mid, lite, rng)
    tile = np.clip(_color_match(structured, sampled), 0, 255).astype(np.uint8)
    # Final luma clamp: dark mill floors, overlays still pop.
    y = _luma(tile.astype(np.float32))
    mean_y = float(y.mean())
    if mean_y > 70:
        tile = np.clip(tile.astype(np.float32) * (62.0 / mean_y), 0, 255).astype(np.uint8)
    if mean_y < 18:
        tile = np.clip(tile.astype(np.float32) * (26.0 / max(mean_y, 1.0)), 0, 255).astype(
            np.uint8
        )
    return Image.fromarray(tile, mode="RGB")


def _index_entry(key: str, kind: str) -> dict[str, object]:
    return {
        "type": "image",
        "status": "indexed",
        "kind": f"{key}_ground",
        "category": "terrain",
        "role": "arena_ground_tile",
        "derived_from": key,
        "still": False,
        "frames": 1,
        "frame_size": [TILE, TILE],
        "seamless": True,
        "texel_scale": "1 repeat per cell (TILE_SIZE 1.5)",
        "note": (
            f"Repeating {kind} albedo sampled from the {key} explore still. "
            "Visualizer paints on world XZ; engine cells stay 1."
        ),
    }


def merge_index(keys: list[str], kinds: dict[str, str]) -> None:
    for path in INDEX_PATHS:
        data = json.loads(path.read_text(encoding="utf-8"))
        for key in keys:
            rel = f"sprites/terrain/ground/{key}/{key}_tile.png"
            data[rel] = {**data.get(rel, {}), **_index_entry(key, kinds[key])}
        path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--keys", nargs="*", default=[spec.key for spec in STILLS])
    args = parser.parse_args()
    wanted = set(args.keys)
    kinds: dict[str, str] = {}
    written: list[str] = []
    for spec in STILLS:
        if spec.key not in wanted:
            continue
        if not spec.still.exists():
            raise SystemExit(f"missing still: {spec.still}")
        tile = build_tile(spec)
        dest_dir = OUT_ROOT / spec.key
        dest_dir.mkdir(parents=True, exist_ok=True)
        dest = dest_dir / f"{spec.key}_tile.png"
        tile.save(dest)
        public_dir = PUBLIC_ROOT / spec.key
        public_dir.mkdir(parents=True, exist_ok=True)
        shutil.copy2(dest, public_dir / dest.name)
        kinds[spec.key] = spec.kind
        written.append(spec.key)
        print(f"wrote {dest.relative_to(REPO)}")
    merge_index(written, kinds)
    print(f"merged {len(written)} tiles into both assets_index.json files")


if __name__ == "__main__":
    main()
