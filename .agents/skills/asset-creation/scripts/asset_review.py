"""Reviewed enclosed-void seeds and contact sheets; never modify source renders."""
from __future__ import annotations

import json
import math
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw


def load_void_seeds(path: Path | None) -> dict:
    if path is None:
        return {}
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError("Void manifest must map PNG basenames to normalized [x, y] seeds")
    for name, seeds in data.items():
        if not isinstance(name, str) or "/" in name or "\\" in name or not name.endswith(".png"):
            raise ValueError(f"Invalid frame basename: {name!r}")
        if not isinstance(seeds, list):
            raise ValueError(f"{name}: expected a list of seeds")
        for seed in seeds:
            if not isinstance(seed, list) or len(seed) != 2 or any(
                isinstance(v, bool) or not isinstance(v, (int, float))
                or not math.isfinite(v) or not 0 <= v < 1 for v in seed
            ):
                raise ValueError(f"{name}: seed must contain two finite coordinates in [0, 1)")
    return data


def clear_seeded_voids(image: Image.Image, seeds: list, *, name: str = "frame") -> Image.Image:
    """Clear only reviewed 4-connected regions with max RGB <= 8 (or existing alpha 0).

    Color alone cannot distinguish a bow gap from black armor. Seed selection and
    the resulting contact sheet still require visual review.
    """
    rgba = image.convert("RGBA")
    if not seeds:
        return rgba
    r, g, b, alpha = rgba.split()
    maximum = ImageChops.lighter(ImageChops.lighter(r, g), b)
    mask = maximum.point(lambda v: 255 if v <= 8 else 0)
    mask = ImageChops.lighter(mask, alpha.point(lambda v: 255 if v == 0 else 0))
    for u, v in seeds:
        point = (min(rgba.width - 1, round(u * rgba.width)),
                 min(rgba.height - 1, round(v * rgba.height)))
        value = mask.getpixel(point)
        if value == 255:
            ImageDraw.floodfill(mask, point, 128, thresh=0)
        elif value != 128:
            raise ValueError(f"{name}: seed {(u, v)} at {point} is not background")
    keep = mask.point(lambda v: 0 if v == 128 else 255)
    rgba.putalpha(ImageChops.darker(alpha, keep))
    return rgba


def save_contact_sheet(frames: list[Image.Image], labels: list[str], path: Path) -> None:
    """Show every direction on gray and checkerboard, at native cell resolution."""
    if len(frames) != len(labels) or not frames:
        raise ValueError("Provide one label per frame")
    preview = Image.new("RGB", (4 * 256, ((len(frames) + 3) // 4) * 540), "#3f3f46")
    draw = ImageDraw.Draw(preview)
    for i, (frame, label) in enumerate(zip(frames, labels)):
        x, y = (i % 4) * 256, (i // 4) * 540
        draw.text((x + 6, y + 4), label, fill="white")
        preview.paste(frame, (x, y + 24), frame)
        for cy in range(0, 256, 16):
            for cx in range(0, 256, 16):
                color = "#78716c" if (cx // 16 + cy // 16) % 2 else "#b8b5b0"
                draw.rectangle((x + cx, y + 280 + cy, x + cx + 15, y + 280 + cy + 15), fill=color)
        preview.paste(frame, (x, y + 280), frame)
    path.parent.mkdir(parents=True, exist_ok=True)
    preview.save(path)
