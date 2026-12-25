"""Tint existing 8-dir sheets into distinct Hollowbeck combatant kinds.

Burial-clothes undead (not mill goblins / armored fighters). Source sheets stay
in place; outputs are new stems under enemies/undead, enemies/cultists, etc.
"""

from __future__ import annotations

import json
import shutil
from pathlib import Path

import numpy as np
from PIL import Image

REPO = Path(__file__).resolve().parents[4]
PUBLIC = REPO / "map-visualizer" / "public" / "assets" / "sprites"
INDEX_PATHS = (
    REPO / "assets_index.json",
    REPO / "map-visualizer" / "public" / "assets" / "assets_index.json",
)

POSES = ("", "_attack", "_defend", "_hit", "_downed")


def _copy_tinted(src: Path, dest: Path, mul: tuple[float, float, float], add: tuple[float, float, float]) -> None:
    dest.parent.mkdir(parents=True, exist_ok=True)
    img = Image.open(src).convert("RGBA")
    arr = np.asarray(img).astype(np.float32)
    rgb = arr[..., :3] * np.array(mul, dtype=np.float32) + np.array(add, dtype=np.float32)
    out = np.concatenate([np.clip(rgb, 0, 255), arr[..., 3:4]], axis=-1)
    Image.fromarray(out.astype(np.uint8), mode="RGBA").save(dest)
    public_dest = PUBLIC / dest.relative_to(REPO / "assets" / "sprites")
    public_dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(dest, public_dest)


def _sheet(src_dir: Path, src_stem: str, pose: str) -> Path | None:
    name = f"{src_stem}{pose}_spritesheet_2048x256.png"
    path = src_dir / name
    if path.is_file():
        return path
    public = PUBLIC / src_dir.relative_to(REPO / "assets" / "sprites") / name
    return public if public.is_file() else None


def _portrait(src: Path, dest: Path, mul: tuple[float, float, float], add: tuple[float, float, float]) -> None:
    if not src.is_file():
        return
    _copy_tinted(src, dest, mul, add)


KINDS: list[dict[str, object]] = [
    {
        "kind": "zombie",
        "src_dir": REPO / "assets/sprites/enemies/skeletons/no_armor_sword",
        "src_stem": "skeleton",
        "dest_dir": REPO / "assets/sprites/enemies/undead/zombie",
        "dest_stem": "zombie",
        "mul": (0.55, 0.72, 0.42),
        "add": (18.0, 12.0, 4.0),
        "portrait_src": REPO / "assets/sprites/portraits/skeleton/skeleton_portrait.png",
    },
    {
        "kind": "ghoul",
        "src_dir": REPO / "assets/sprites/enemies/skeletons/no_armor_sword",
        "src_stem": "skeleton",
        "dest_dir": REPO / "assets/sprites/enemies/undead/ghoul",
        "dest_stem": "ghoul",
        "mul": (0.78, 0.62, 0.38),
        "add": (22.0, 8.0, 0.0),
        "portrait_src": REPO / "assets/sprites/portraits/skeleton/skeleton_portrait.png",
    },
    {
        "kind": "specter",
        "src_dir": REPO / "assets/sprites/characters/player/mage",
        "src_stem": "mage",
        "dest_dir": REPO / "assets/sprites/enemies/undead/specter",
        "dest_stem": "specter",
        "mul": (0.42, 0.52, 0.88),
        "add": (8.0, 12.0, 28.0),
        "portrait_src": REPO / "assets/sprites/portraits/mage/mage_portrait.png",
    },
    {
        "kind": "rat_swarm",
        "src_dir": REPO / "assets/sprites/enemies/dogs/scavenger",
        "src_stem": "scavenger_dog",
        "dest_dir": REPO / "assets/sprites/enemies/swarms/rat_swarm",
        "dest_stem": "rat_swarm",
        "mul": (0.48, 0.42, 0.36),
        "add": (10.0, 8.0, 4.0),
        "portrait_src": REPO / "assets/sprites/portraits/scavenger_dog/scavenger_dog_portrait.png",
    },
    {
        "kind": "cultist",
        "src_dir": REPO / "assets/sprites/enemies/bandits/short_sword",
        "src_stem": "bandit_short_sword",
        "dest_dir": REPO / "assets/sprites/enemies/cultists/cultist",
        "dest_stem": "cultist",
        "mul": (0.52, 0.46, 0.40),
        "add": (6.0, 4.0, 8.0),
        "portrait_src": REPO / "assets/sprites/portraits/bandit_short_sword/bandit_short_sword_portrait.png",
    },
    {
        "kind": "cultist_fanatic",
        "src_dir": REPO / "assets/sprites/characters/player/fighter",
        "src_stem": "fighter",
        "dest_dir": REPO / "assets/sprites/enemies/cultists/cultist_fanatic",
        "dest_stem": "cultist_fanatic",
        "mul": (0.38, 0.34, 0.32),
        "add": (12.0, 6.0, 4.0),
        "portrait_src": REPO / "assets/sprites/portraits/fighter/fighter_portrait.png",
    },
]


def _index_entry(kind: str, rel: str, role: str) -> dict[str, object]:
    return {
        "type": "image",
        "status": "indexed",
        "kind": kind,
        "category": "enemies",
        "asset_id": f"asset.{kind}.{role}",
        "role": role,
        "frames": 8 if "spritesheet" in rel else 1,
        "note": "Hollowbeck combatant (tinted from existing sheet; burial-clothes pass).",
    }


def merge_index(rels: list[tuple[str, str, str]]) -> None:
    for path in INDEX_PATHS:
        data = json.loads(path.read_text(encoding="utf-8"))
        for kind, rel, role in rels:
            data[rel] = {**data.get(rel, {}), **_index_entry(kind, rel, role)}
        path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")


def main() -> None:
    indexed: list[tuple[str, str, str]] = []
    for spec in KINDS:
        kind = str(spec["kind"])
        src_dir = Path(spec["src_dir"])  # type: ignore[arg-type]
        dest_dir = Path(spec["dest_dir"])  # type: ignore[arg-type]
        src_stem = str(spec["src_stem"])
        dest_stem = str(spec["dest_stem"])
        mul = spec["mul"]  # type: ignore[assignment]
        add = spec["add"]  # type: ignore[assignment]
        dest_dir.mkdir(parents=True, exist_ok=True)
        for pose in POSES:
            src = _sheet(src_dir, src_stem, pose)
            if src is None:
                continue
            dest = dest_dir / f"{dest_stem}{pose}_spritesheet_2048x256.png"
            _copy_tinted(src, dest, mul, add)  # type: ignore[arg-type]
            rel = str(dest.relative_to(REPO / "assets")).replace("\\", "/")
            role = "idle" if pose == "" else pose.lstrip("_")
            indexed.append((kind, rel, role))
            print(f"wrote {rel}")
        portrait_src = Path(spec["portrait_src"])  # type: ignore[arg-type]
        portrait_dest = (
            REPO / "assets" / "sprites" / "portraits" / kind / f"{kind}_portrait.png"
        )
        _portrait(portrait_src, portrait_dest, mul, add)  # type: ignore[arg-type]
        if portrait_dest.is_file():
            rel = str(portrait_dest.relative_to(REPO / "assets")).replace("\\", "/")
            indexed.append((kind, rel, "portrait"))
            print(f"wrote {rel}")
    merge_index(indexed)


if __name__ == "__main__":
    main()
