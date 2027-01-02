#!/usr/bin/env python3
"""Build crisp 256x256 RGBA catalog item icons for the SRD 5.2.1 item & shop system.

Pipeline:
  1. 3D-backed items (rendered_3d / tinted_3d):
     - Vectorized NumPy 2x-supersampled (512->256) deferred PBR Z-buffer rasterizer
       directly reading glTF 2.0 `.glb` meshes from `workshop-3d/bodies/out/held/`
       and `workshop-3d/bodies/out/gear/male/` (including multi-piece armor outfits).
     - Uses embedded baseColor, metallicRoughness, occlusion, vertex COLOR_0, and
       emissive/BLEND passes (torch/lantern/lamp flames & translucent horn windows)
       with 3-point studio lighting + procedural softbox environment reflections.
     - Magic variants (`tinted_3d`) apply `shader_fx` metallic grades, inner Fresnel
       rim glow, bounded outer elemental aura, and signature particles/arcs/flares.
  2. Painterly 2D items (`painted_2d`, 65 unique items):
     - Bespoke supersampled 512->256 RGBA illustrations using SDF normal-shaded glass,
       subsurface liquid gradients, bubbles, cork/wax/gold filigree, faceted gems,
       brushed-metal bevels, leather grain, and directional studio highlights.
  3. L0–L9 Spell Scrolls (67 curated shop/combat SRD scrolls + `scroll_generic`):
     - Aged rolled parchment scroll on wooden dowels with rarity-colored wax seal
       and neatly framed spell emblem from `assets/sprites/abilities/icons/<spell>.png`.
  4. Manifest update:
     - Adds/updates ONLY `sprites/items/catalog/<icon_key>.png` entries in
       `assets_index.json` with `ITEM_ICONS` bindings (never touching existing entries).

Usage:
  .\\mcp-skills\\.venv\\Scripts\\python.exe scripts/build_item_icons.py
  .\\mcp-skills\\.venv\\Scripts\\python.exe scripts/build_item_icons.py --contact-sheet path/to/sheet.png
"""
from __future__ import annotations

import argparse
import io
import json
import math
import struct
import time
import zlib
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageEnhance, ImageFilter

ROOT = Path(__file__).resolve().parents[1]
REGISTRY_PATH = ROOT / "content/items/registry.json"
SPELLS_PATH = ROOT / "engine-backend/srd/spell_lists.json"
GEAR_JSON_PATH = ROOT / "workshop-3d/bodies/out/gear.json"
HELD_DIR = ROOT / "workshop-3d/bodies/out/held"
GEAR_MALE_DIR = ROOT / "workshop-3d/bodies/out/gear/male"
THUMBS_DIR = ROOT / "workshop-3d/bodies/out/thumbs"
ABILITY_ICONS_DIR = ROOT / "assets/sprites/abilities/icons"
OUT_DIR = ROOT / "assets/sprites/items/catalog"
ASSETS_INDEX_PATH = ROOT / "assets_index.json"

ICON_SIZE = 256
SUPERSAMPLE = 512

# Curated SRD L0–L9 Spell Scrolls stocked across Temple/Thil/Legacy/Vasan/Smoking Bay
# plus iconic combat/utility scrolls across every tier.
CURATED_SCROLL_SPELLS: tuple[str, ...] = (
    # Cantrip / L1
    "mending",
    "bless",
    "burning_hands",
    "cure_wounds",
    "detect_magic",
    "entangle",
    "faerie_fire",
    "guiding_bolt",
    "healing_word",
    "identify",
    "mage_armor",
    "magic_missile",
    "shield",
    "sleep",
    # L2
    "aid",
    "darkvision",
    "hold_person",
    "invisibility",
    "lesser_restoration",
    "mirror_image",
    "misty_step",
    "pass_without_trace",
    "scorching_ray",
    "shatter",
    "spiritual_weapon",
    "web",
    # L3
    "call_lightning",
    "counterspell",
    "daylight",
    "dispel_magic",
    "fireball",
    "fly",
    "haste",
    "hypnotic_pattern",
    "lightning_bolt",
    "remove_curse",
    "revivify",
    "slow",
    "spirit_guardians",
    "water_breathing",
    # L4
    "aura_of_life",
    "banishment",
    "death_ward",
    "dimension_door",
    "freedom_of_movement",
    "greater_invisibility",
    "ice_storm",
    "polymorph",
    "wall_of_fire",
    # L5
    "cone_of_cold",
    "greater_restoration",
    "hold_monster",
    "mass_cure_wounds",
    "raise_dead",
    "wall_of_force",
    # L6
    "chain_lightning",
    "globe_of_invulnerability",
    "heal",
    "sunbeam",
    # L7–L8
    "maze",
    # L9
    "foresight",
    "meteor_swarm",
    "power_word_heal",
    "power_word_kill",
    "time_stop",
    "true_resurrection",
    "wish",
)

SCROLL_LEVEL_RARITY: dict[int, str] = {
    0: "common",
    1: "common",
    2: "uncommon",
    3: "uncommon",
    4: "rare",
    5: "rare",
    6: "very_rare",
    7: "very_rare",
    8: "very_rare",
    9: "legendary",
}

# =============================================================================
# 1. VECTORIZED NUMPY PBR GLB RASTERIZER
# =============================================================================

_COMP_DTYPE = {
    5120: np.int8,
    5121: np.uint8,
    5122: np.int16,
    5123: np.uint16,
    5125: np.uint32,
    5126: np.float32,
}
_TYPE_CNT = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT4": 16}

# Cache parsed GLB meshes to avoid reloading shared base meshes across magic variants.
_GLB_CACHE: dict[Path, list[dict[str, Any]]] = {}
_BASE_RENDER_CACHE: dict[tuple[Any, ...], Image.Image] = {}
_EXTERNAL_TEX_CACHE: dict[Path, np.ndarray | None] = {}


def _read_accessor(j: dict[str, Any], bin_data: bytes, idx: int) -> np.ndarray:
    acc = j["accessors"][idx]
    bv = j["bufferViews"][acc["bufferView"]]
    offset = bv.get("byteOffset", 0) + acc.get("byteOffset", 0)
    dtype = np.dtype(_COMP_DTYPE[acc["componentType"]])
    cnt = _TYPE_CNT[acc["type"]]
    n = acc["count"]
    stride = bv.get("byteStride", dtype.itemsize * cnt)
    if stride == dtype.itemsize * cnt:
        arr = np.frombuffer(bin_data, dtype=dtype, count=n * cnt, offset=offset)
        arr = arr.reshape((n, cnt)) if cnt > 1 else arr
    else:
        raw = np.frombuffer(bin_data, dtype=np.uint8, count=n * stride, offset=offset).reshape((n, stride))
        arr = np.frombuffer(raw[:, : dtype.itemsize * cnt].tobytes(), dtype=dtype)
        arr = arr.reshape((n, cnt)) if cnt > 1 else arr
    if acc.get("normalized", False):
        if acc["componentType"] == 5121:
            return arr.astype(np.float32) / 255.0
        if acc["componentType"] == 5123:
            return arr.astype(np.float32) / 65535.0
    return arr


def _load_glb_image(j: dict[str, Any], bin_data: bytes, tex_idx: int, glb_path: Path) -> np.ndarray | None:
    tex = j.get("textures", [])[tex_idx]
    src = tex.get("source")
    if src is None:
        return None
    img_meta = j["images"][src]
    if "bufferView" in img_meta:
        bv = j["bufferViews"][img_meta["bufferView"]]
        off = bv.get("byteOffset", 0)
        raw = bin_data[off : off + bv["byteLength"]]
        im = Image.open(io.BytesIO(raw)).convert("RGBA")
        return np.asarray(im, dtype=np.float32) / 255.0
    uri = img_meta.get("uri")
    if isinstance(uri, str):
        if uri.startswith("data:"):
            import base64

            _, b64 = uri.split(",", 1)
            im = Image.open(io.BytesIO(base64.b64decode(b64))).convert("RGBA")
            return np.asarray(im, dtype=np.float32) / 255.0
        tex_path = (glb_path.parent / uri).resolve()
        if tex_path not in _EXTERNAL_TEX_CACHE:
            if tex_path.exists():
                im = Image.open(tex_path).convert("RGBA")
                _EXTERNAL_TEX_CACHE[tex_path] = np.asarray(im, dtype=np.float32) / 255.0
            else:
                _EXTERNAL_TEX_CACHE[tex_path] = None
        return _EXTERNAL_TEX_CACHE[tex_path]
    return None


def load_glb_primitives(path: Path) -> list[dict[str, Any]]:
    cached = _GLB_CACHE.get(path)
    if cached is not None:
        return cached
    data = path.read_bytes()
    clen, _ = struct.unpack_from("<II", data, 12)
    j = json.loads(data[20 : 20 + clen].decode("utf-8"))
    b_off = 20 + clen
    blen, _ = struct.unpack_from("<II", data, b_off)
    bin_data = data[b_off + 8 : b_off + 8 + blen]

    tex_cache: dict[int, np.ndarray | None] = {}

    def get_tex(tinfo: dict[str, Any] | None) -> np.ndarray | None:
        if not tinfo or "index" not in tinfo:
            return None
        ti = int(tinfo["index"])
        if ti not in tex_cache:
            tex_cache[ti] = _load_glb_image(j, bin_data, ti, path)
        return tex_cache[ti]

    mats = j.get("materials", [])
    prims: list[dict[str, Any]] = []
    for mesh in j.get("meshes", []):
        for pr in mesh.get("primitives", []):
            attrs = pr.get("attributes", {})
            if "POSITION" not in attrs:
                continue
            pos = _read_accessor(j, bin_data, attrs["POSITION"]).astype(np.float32)
            if "indices" in pr:
                idx = _read_accessor(j, bin_data, pr["indices"]).astype(np.int32).reshape(-1, 3)
            else:
                n = (len(pos) // 3) * 3
                idx = np.arange(n, dtype=np.int32).reshape(-1, 3)
            if len(idx) == 0:
                continue

            if "NORMAL" in attrs:
                nrm = _read_accessor(j, bin_data, attrs["NORMAL"]).astype(np.float32)
            else:
                v0, v1, v2 = pos[idx[:, 0]], pos[idx[:, 1]], pos[idx[:, 2]]
                fn = np.cross(v1 - v0, v2 - v0)
                nrm = np.zeros_like(pos)
                np.add.at(nrm, idx[:, 0], fn)
                np.add.at(nrm, idx[:, 1], fn)
                np.add.at(nrm, idx[:, 2], fn)
                nl = np.linalg.norm(nrm, axis=1, keepdims=True)
                nrm = np.where(nl > 1e-6, nrm / np.maximum(nl, 1e-6), np.array([0.0, 0.0, 1.0], np.float32))

            uv = (
                _read_accessor(j, bin_data, attrs["TEXCOORD_0"]).astype(np.float32)
                if "TEXCOORD_0" in attrs
                else np.zeros((len(pos), 2), dtype=np.float32)
            )
            if "COLOR_0" in attrs:
                col = _read_accessor(j, bin_data, attrs["COLOR_0"]).astype(np.float32)
                col_rgb = col[:, :3] if col.shape[1] >= 3 else np.ones((len(pos), 3), dtype=np.float32)
            else:
                col_rgb = None

            mat_i = pr.get("material")
            mat = mats[mat_i] if (mat_i is not None and mat_i < len(mats)) else {}
            pbr = mat.get("pbrMetallicRoughness", {})
            bcf = np.array(pbr.get("baseColorFactor", [1.0, 1.0, 1.0, 1.0]), dtype=np.float32)
            if len(bcf) == 3:
                bcf = np.append(bcf, 1.0)
            base_tex = get_tex(pbr.get("baseColorTexture"))
            base_tex_lin = np.power(np.clip(base_tex[..., :3], 0.0, 1.0), 2.2) if base_tex is not None else None
            base_tex_a = base_tex[..., 3] if base_tex is not None else None
            mr_tex = get_tex(pbr.get("metallicRoughnessTexture"))
            occ_tex = get_tex(mat.get("occlusionTexture"))
            emissive = np.array(mat.get("emissiveFactor", [0.0, 0.0, 0.0]), dtype=np.float32)

            prims.append(
                {
                    "pos": pos,
                    "nrm": nrm,
                    "uv": uv,
                    "col": col_rgb,
                    "idx": idx,
                    "bcf": bcf,
                    "base_tex_lin": base_tex_lin,
                    "base_tex_a": base_tex_a,
                    "mr_tex": mr_tex,
                    "occ_tex": occ_tex,
                    "metallic": float(pbr.get("metallicFactor", 0.0 if base_tex is None else 0.25)),
                    "roughness": float(pbr.get("roughnessFactor", 0.6)),
                    "emissive": emissive,
                    "alpha_mode": mat.get("alphaMode", "OPAQUE"),
                    "double_sided": bool(mat.get("doubleSided", True)),
                    "mat_name": str(mat.get("name", "")),
                }
            )
    _GLB_CACHE[path] = prims
    return prims


def _rot_matrix(yaw_deg: float = 0.0, pitch_deg: float = 0.0, roll_deg: float = 0.0) -> np.ndarray:
    """Euler Y -> X -> Z rotation matrix (right-handed, +Y up, +Z toward viewer)."""
    cy, sy = math.cos(math.radians(yaw_deg)), math.sin(math.radians(yaw_deg))
    cx, sx = math.cos(math.radians(pitch_deg)), math.sin(math.radians(pitch_deg))
    cz, sz = math.cos(math.radians(roll_deg)), math.sin(math.radians(roll_deg))
    ry = np.array([[cy, 0.0, sy], [0.0, 1.0, 0.0], [-sy, 0.0, cy]], dtype=np.float32)
    rx = np.array([[1.0, 0.0, 0.0], [0.0, cx, -sx], [0.0, sx, cx]], dtype=np.float32)
    rz = np.array([[cz, -sz, 0.0], [sz, cz, 0.0], [0.0, 0.0, 1.0]], dtype=np.float32)
    return rz @ rx @ ry


def _sample_tex_bilinear(tex: np.ndarray, u: np.ndarray, v: np.ndarray) -> np.ndarray:
    h, w = tex.shape[:2]
    uf = np.mod(u, 1.0) * (w - 1)
    vf = np.mod(v, 1.0) * (h - 1)
    x0 = np.floor(uf).astype(np.int32)
    y0 = np.floor(vf).astype(np.int32)
    x1 = (x0 + 1) % w
    y1 = (y0 + 1) % h
    fx = (uf - x0).astype(np.float32)
    fy = (vf - y0).astype(np.float32)
    if tex.ndim == 3:
        fx = fx[:, None]
        fy = fy[:, None]
    c00 = tex[y0, x0]
    c10 = tex[y0, x1]
    c01 = tex[y1, x0]
    c11 = tex[y1, x1]
    return (c00 * (1.0 - fx) + c10 * fx) * (1.0 - fy) + (c01 * (1.0 - fx) + c11 * fx) * fy


def _pbr_shade_pixels(
    nrm: np.ndarray,
    albedo: np.ndarray,
    rough: np.ndarray,
    metal: np.ndarray,
    ao: np.ndarray,
    emissive: np.ndarray,
    back_facing: np.ndarray | None = None,
) -> np.ndarray:
    """Studio 3-point PBR + procedural softbox HDRI reflection shading (linear RGB)."""
    # Normalize normal and orient toward viewer (+Z)
    nl = np.linalg.norm(nrm, axis=1, keepdims=True)
    n = nrm / np.maximum(nl, 1e-6)
    flipped = n[:, 2] < 0.0
    if back_facing is not None:
        flipped = flipped | back_facing
    n = np.where(n[:, 2:3] < 0.0, -n, n)
    back_dim = np.where(flipped, 0.72, 1.0)[:, None].astype(np.float32)

    rough = np.clip(rough, 0.10, 0.98)[:, None]
    metal = np.clip(metal, 0.0, 1.0)[:, None]
    ao_c = np.clip(ao, 0.25, 1.0)[:, None]

    nv = np.clip(n[:, 2:3], 0.002, 1.0)
    f0 = (1.0 - metal) * 0.04 + metal * albedo
    fresnel = f0 + (1.0 - f0) * np.power(1.0 - nv, 5.0)
    kd = (1.0 - metal) * albedo

    # Studio lights: warm key upper-left-front, cool fill right-front, crisp top-right rim
    lights = (
        (np.array([-0.48, 0.64, 0.60], np.float32), np.array([2.25, 2.15, 2.02], np.float32)),
        (np.array([0.72, 0.22, 0.66], np.float32), np.array([0.92, 1.02, 1.18], np.float32)),
        (np.array([0.36, 0.76, -0.54], np.float32), np.array([1.25, 1.20, 1.15], np.float32)),
        (np.array([-0.68, -0.35, 0.64], np.float32), np.array([0.42, 0.40, 0.46], np.float32)),
    )

    color = np.zeros_like(albedo)
    spec_pow = np.clip(2.0 / (rough**4 + 1e-4) - 2.0, 6.0, 196.0)
    spec_norm = (spec_pow + 2.0) / 14.0

    for ldir, lcol in lights:
        ld = ldir / np.linalg.norm(ldir)
        ndotl = np.clip(n @ ld, 0.0, 1.0)[:, None]
        # Soft wrap diffuse for richer organic/leather/cloth forms
        wrap_diff = np.clip((n @ ld + 0.22) / 1.22, 0.0, 1.0)[:, None]
        hvec = ld + np.array([0.0, 0.0, 1.0], np.float32)
        hvec /= np.linalg.norm(hvec)
        ndoth = np.clip(n @ hvec, 0.0, 1.0)[:, None]
        spec = fresnel * np.power(ndoth, spec_pow) * spec_norm * (0.35 + 0.65 * ndotl)
        color += (kd * wrap_diff * 0.68 + spec * 0.85) * lcol[None, :]

    # Procedural studio softbox environment reflection (makes metals gleam like Cycles!)
    rx = 2.0 * nv[:, 0] * n[:, 0]
    ry = 2.0 * nv[:, 0] * n[:, 1]
    rz = 2.0 * nv[:, 0] * n[:, 2] - 1.0

    # Overhead softbox strip + upper-left warm key box + subtle horizon contrast band
    sky_grad = np.clip(0.5 + 0.5 * ry, 0.0, 1.0)
    horizon_band = np.exp(-np.square((ry + 0.12) / (0.18 + 0.35 * rough[:, 0])))
    top_box = np.exp(-np.square((ry - 0.72) / (0.24 + 0.35 * rough[:, 0]))) * (
        0.55 + 0.45 * np.clip(-rx + 0.4, 0.0, 1.0)
    )
    side_box = np.exp(-np.square((rx - 0.68) / (0.28 + 0.35 * rough[:, 0]))) * np.clip(ry + 0.5, 0.0, 1.0)
    env_rgb = (
        np.array([0.24, 0.26, 0.30], np.float32)[None, :]
        + sky_grad[:, None] * np.array([0.38, 0.40, 0.46], np.float32)[None, :]
        - horizon_band[:, None] * (0.28 * (1.0 - rough)) * np.array([0.85, 0.85, 0.85], np.float32)[None, :]
        + top_box[:, None] * (1.55 - 0.85 * rough) * np.array([1.08, 1.04, 0.96], np.float32)[None, :]
        + side_box[:, None] * (0.72 - 0.35 * rough) * np.array([0.82, 0.92, 1.08], np.float32)[None, :]
    )
    env_rgb = np.maximum(env_rgb, 0.04)
    color += fresnel * env_rgb * (1.10 - 0.50 * rough) * ao_c

    # Hemisphere ambient + subtle silhouette Fresnel rim for crisp dark-UI pop
    hemi = (
        np.array([0.22, 0.20, 0.19], np.float32)[None, :] * (1.0 - (0.5 + 0.5 * n[:, 1:2]))
        + np.array([0.46, 0.48, 0.54], np.float32)[None, :] * (0.5 + 0.5 * n[:, 1:2])
    )
    rim = np.power(1.0 - nv, 3.0) * 0.26 * (0.4 + 0.6 * np.clip(n[:, 1:2] + 0.5, 0.0, 1.0))
    color = color * back_dim + kd * hemi * ao_c * 0.72 + rim * (0.45 + 0.55 * albedo) + emissive[None, :]
    return color


def _aces_srgb(lin: np.ndarray) -> np.ndarray:
    c = np.maximum(lin, 0.0)
    mapped = (c * (2.51 * c + 0.03)) / (c * (2.43 * c + 0.59) + 0.14)
    return np.power(np.clip(mapped, 0.0, 1.0), 1.0 / 2.2)


def _rasterize_prim_fragments(
    sx: np.ndarray,
    sy: np.ndarray,
    sz: np.ndarray,
    idx: np.ndarray,
    size: int,
    z_test_buf: np.ndarray,
    max_batch_pixels: int = 420_000,
):
    """Yield batches of (flat_px, tri_ids, z, w0, w1, back_facing) that beat z_test_buf."""
    i0, i1, i2 = idx[:, 0], idx[:, 1], idx[:, 2]
    v0x, v0y, z0 = sx[i0], sy[i0], sz[i0]
    v1x, v1y, z1 = sx[i1], sy[i1], sz[i1]
    v2x, v2y, z2 = sx[i2], sy[i2], sz[i2]

    denom = (v1x - v0x) * (v2y - v0y) - (v2x - v0x) * (v1y - v0y)
    bx0 = np.clip(np.floor(np.minimum(np.minimum(v0x, v1x), v2x)).astype(np.int32), 0, size - 1)
    bx1 = np.clip(np.ceil(np.maximum(np.maximum(v0x, v1x), v2x)).astype(np.int32), 0, size - 1)
    by0 = np.clip(np.floor(np.minimum(np.minimum(v0y, v1y), v2y)).astype(np.int32), 0, size - 1)
    by1 = np.clip(np.ceil(np.maximum(np.maximum(v0y, v1y), v2y)).astype(np.int32), 0, size - 1)

    valid = (np.abs(denom) > 1e-4) & (bx1 >= bx0) & (by1 >= by0)
    tri_all = np.flatnonzero(valid)
    if len(tri_all) == 0:
        return

    bw_all = bx1[tri_all] - bx0[tri_all] + 1
    bh_all = by1[tri_all] - by0[tri_all] + 1
    npix_all = (bw_all * bh_all).astype(np.int64)

    # Walk in memory-bounded batches
    start = 0
    n_valid = len(tri_all)
    while start < n_valid:
        acc = 0
        end = start
        while end < n_valid and (acc == 0 or acc + int(npix_all[end]) <= max_batch_pixels):
            acc += int(npix_all[end])
            end += 1

        tris_b = tri_all[start:end]
        npix_b = npix_all[start:end].astype(np.int32)
        bw_b = bw_all[start:end]
        bx0_b = bx0[tris_b]
        by0_b = by0[tris_b]
        start = end

        total = int(npix_b.sum())
        if total <= 0:
            continue
        tri_rep = np.repeat(tris_b, npix_b)
        offsets = np.cumsum(npix_b, dtype=np.int32) - npix_b
        local = np.arange(total, dtype=np.int32) - np.repeat(offsets, npix_b)
        bw_rep = np.repeat(bw_b, npix_b)
        px_i = np.repeat(bx0_b, npix_b) + (local % bw_rep)
        py_i = np.repeat(by0_b, npix_b) + (local // bw_rep)

        px = px_i.astype(np.float32) + 0.5
        py = py_i.astype(np.float32) + 0.5

        t_v0x, t_v0y = v0x[tri_rep], v0y[tri_rep]
        t_v1x, t_v1y = v1x[tri_rep], v1y[tri_rep]
        t_v2x, t_v2y = v2x[tri_rep], v2y[tri_rep]
        inv_d = 1.0 / denom[tri_rep]

        w0 = ((t_v1x - px) * (t_v2y - py) - (t_v2x - px) * (t_v1y - py)) * inv_d
        w1 = ((t_v2x - px) * (t_v0y - py) - (t_v0x - px) * (t_v2y - py)) * inv_d
        w2 = 1.0 - w0 - w1

        inside = (w0 >= -2e-4) & (w1 >= -2e-4) & (w2 >= -2e-4)
        if not np.any(inside):
            continue

        tri_m = tri_rep[inside]
        px_m = px_i[inside]
        py_m = py_i[inside]
        w0_m = np.clip(w0[inside], 0.0, 1.0)
        w1_m = np.clip(w1[inside], 0.0, 1.0)
        w2_m = np.clip(1.0 - w0_m - w1_m, 0.0, 1.0)

        z = w0_m * z0[tri_m] + w1_m * z1[tri_m] + w2_m * z2[tri_m]
        flat = py_m * size + px_m
        zmask = z > z_test_buf[flat]
        if not np.any(zmask):
            continue

        yield (
            flat[zmask],
            tri_m[zmask],
            z[zmask],
            w0_m[zmask],
            w1_m[zmask],
            denom[tri_m[zmask]] > 0.0,
        )


def render_glb_scene(
    glb_paths: list[Path],
    yaw_deg: float = 0.0,
    pitch_deg: float = 0.0,
    roll_deg: float = 0.0,
    fill_frac: float = 0.85,
    size: int = SUPERSAMPLE,
    x_stretch: float = 1.0,
    y_crop: tuple[float, float] | None = None,
    add_shadow: bool = True,
    pair_compact_x: float | None = None,
) -> Image.Image:
    """Render one or more GLBs into a crisp RGBA image at `ICON_SIZE` via 2x supersampling."""
    rot = _rot_matrix(yaw_deg=yaw_deg, pitch_deg=pitch_deg, roll_deg=roll_deg)

    opaque_prims: list[dict[str, Any]] = []
    blend_prims: list[dict[str, Any]] = []
    all_pts = []

    # Optional left/right pairing compaction (brings wide T-pose gloves/gauntlets/bracers side-by-side)
    pair_shift_l = 0.0
    pair_shift_r = 0.0
    if pair_compact_x is not None:
        xs_l, xs_r = [], []
        for path in glb_paths:
            for pr in load_glb_primitives(path):
                px = pr["pos"][:, 0]
                if np.any(px < 0.0):
                    xs_l.append(px[px < 0.0])
                if np.any(px >= 0.0):
                    xs_r.append(px[px >= 0.0])
        if xs_l and xs_r:
            l_max = float(np.concatenate(xs_l).max())
            r_min = float(np.concatenate(xs_r).min())
            pair_shift_l = -pair_compact_x - l_max
            pair_shift_r = pair_compact_x - r_min

    for path in glb_paths:
        for pr in load_glb_primitives(path):
            pos = pr["pos"]
            if pair_compact_x is not None:
                pos = pos.copy()
                is_r = pos[:, 0] >= 0.0
                pos[is_r, 0] += pair_shift_r
                pos[~is_r, 0] += pair_shift_l
                # Slight vertical & depth stagger for heroic RPG pair framing
                pos[is_r, 1] -= 0.025
                pos[is_r, 2] += 0.020
            if y_crop is not None:
                # Filter triangles outside vertical band (useful for focusing torso armor)
                y_lo, y_hi = y_crop
                tri_y = pos[pr["idx"], 1].mean(axis=1)
                keep = (tri_y >= y_lo) & (tri_y <= y_hi)
                if not np.any(keep):
                    continue
                idx = pr["idx"][keep]
            else:
                idx = pr["idx"]

            rpos = pos @ rot.T
            if x_stretch != 1.0:
                rpos = rpos.copy()
                rpos[:, 0] *= x_stretch
            rnrm = pr["nrm"] @ rot.T
            entry = {**pr, "rpos": rpos, "rnrm": rnrm, "idx": idx}
            # Include only vertices actually referenced by kept triangles for tight framing
            used_v = rpos[idx.reshape(-1)]
            all_pts.append(used_v)
            if pr["alpha_mode"] == "BLEND":
                blend_prims.append(entry)
            else:
                opaque_prims.append(entry)

    if not all_pts:
        return Image.new("RGBA", (ICON_SIZE, ICON_SIZE), (0, 0, 0, 0))

    pts = np.concatenate(all_pts, axis=0)
    xmin, ymin = float(pts[:, 0].min()), float(pts[:, 1].min())
    xmax, ymax = float(pts[:, 0].max()), float(pts[:, 1].max())
    cx, cy = 0.5 * (xmin + xmax), 0.5 * (ymin + ymax)
    span = max(xmax - xmin, ymax - ymin, 1e-5)
    scale = (size * fill_frac) / span

    # Pass 1: Opaque G-buffer
    n_pix = size * size
    z_buf = np.full(n_pix, -1e9, dtype=np.float32)
    g_prim = np.full(n_pix, -1, dtype=np.int32)
    g_tri = np.zeros(n_pix, dtype=np.int32)
    g_w0 = np.zeros(n_pix, dtype=np.float32)
    g_w1 = np.zeros(n_pix, dtype=np.float32)
    g_back = np.zeros(n_pix, dtype=bool)

    for p_idx, pr in enumerate(opaque_prims):
        rp = pr["rpos"]
        sx = (rp[:, 0] - cx) * scale + size * 0.5
        sy = (cy - rp[:, 1]) * scale + size * 0.5
        sz = rp[:, 2]
        for flat, tri_m, z, w0_m, w1_m, back_m in _rasterize_prim_fragments(sx, sy, sz, pr["idx"], size, z_buf):
            order = np.argsort(z, kind="mergesort")
            flat_o = flat[order]
            z_buf[flat_o] = z[order]
            g_prim[flat_o] = p_idx
            g_tri[flat_o] = tri_m[order]
            g_w0[flat_o] = w0_m[order]
            g_w1[flat_o] = w1_m[order]
            g_back[flat_o] = back_m[order]

    # Deferred shading for opaque winners
    lin_rgb = np.zeros((n_pix, 3), dtype=np.float32)
    alpha_buf = np.zeros(n_pix, dtype=np.float32)

    for p_idx, pr in enumerate(opaque_prims):
        px_idx = np.flatnonzero(g_prim == p_idx)
        if len(px_idx) == 0:
            continue
        tris = g_tri[px_idx]
        w0 = g_w0[px_idx]
        w1 = g_w1[px_idx]
        w2 = np.clip(1.0 - w0 - w1, 0.0, 1.0)
        vi = pr["idx"][tris]
        i0, i1, i2 = vi[:, 0], vi[:, 1], vi[:, 2]

        nrm = (
            w0[:, None] * pr["rnrm"][i0]
            + w1[:, None] * pr["rnrm"][i1]
            + w2[:, None] * pr["rnrm"][i2]
        )
        u = w0 * pr["uv"][i0, 0] + w1 * pr["uv"][i1, 0] + w2 * pr["uv"][i2, 0]
        v = w0 * pr["uv"][i0, 1] + w1 * pr["uv"][i1, 1] + w2 * pr["uv"][i2, 1]

        albedo = np.broadcast_to(pr["bcf"][:3], (len(px_idx), 3)).copy()
        if pr["base_tex_lin"] is not None:
            albedo *= _sample_tex_bilinear(pr["base_tex_lin"], u, v)
        if pr["col"] is not None:
            vcol = (
                w0[:, None] * pr["col"][i0]
                + w1[:, None] * pr["col"][i1]
                + w2[:, None] * pr["col"][i2]
            )
            albedo *= vcol

        rough = np.full(len(px_idx), pr["roughness"], dtype=np.float32)
        metal = np.full(len(px_idx), pr["metallic"], dtype=np.float32)
        ao = np.ones(len(px_idx), dtype=np.float32)
        if pr["mr_tex"] is not None:
            mr = _sample_tex_bilinear(pr["mr_tex"], u, v)
            rough *= mr[:, 1]
            metal *= mr[:, 2]
            if pr["occ_tex"] is pr["mr_tex"]:
                ao = mr[:, 0]
        if pr["occ_tex"] is not None and pr["occ_tex"] is not pr["mr_tex"]:
            ao = _sample_tex_bilinear(pr["occ_tex"][..., 0], u, v)

        shaded = _pbr_shade_pixels(nrm, albedo, rough, metal, ao, pr["emissive"], g_back[px_idx])
        lin_rgb[px_idx] = shaded
        alpha_buf[px_idx] = 1.0

    # Pass 2: Translucent / BLEND primitives (e.g. lantern horn window, torch/lamp flames)
    if blend_prims:
        b_chunks = []
        for p_idx, pr in enumerate(blend_prims):
            rp = pr["rpos"]
            sx = (rp[:, 0] - cx) * scale + size * 0.5
            sy = (cy - rp[:, 1]) * scale + size * 0.5
            sz = rp[:, 2]
            for flat, tri_m, z, w0_m, w1_m, back_m in _rasterize_prim_fragments(sx, sy, sz, pr["idx"], size, z_buf):
                vi = pr["idx"][tri_m]
                i0, i1, i2 = vi[:, 0], vi[:, 1], vi[:, 2]
                w2_m = np.clip(1.0 - w0_m - w1_m, 0.0, 1.0)
                nrm = w0_m[:, None] * pr["rnrm"][i0] + w1_m[:, None] * pr["rnrm"][i1] + w2_m[:, None] * pr["rnrm"][i2]
                u = w0_m * pr["uv"][i0, 0] + w1_m * pr["uv"][i1, 0] + w2_m * pr["uv"][i2, 0]
                v = w0_m * pr["uv"][i0, 1] + w1_m * pr["uv"][i1, 1] + w2_m * pr["uv"][i2, 1]
                albedo = np.broadcast_to(pr["bcf"][:3], (len(flat), 3)).copy()
                a_src = np.full(len(flat), float(pr["bcf"][3]), dtype=np.float32)
                if pr["base_tex_lin"] is not None:
                    albedo *= _sample_tex_bilinear(pr["base_tex_lin"], u, v)
                    a_src *= _sample_tex_bilinear(pr["base_tex_a"], u, v)
                rough = np.full(len(flat), pr["roughness"], dtype=np.float32)
                metal = np.full(len(flat), pr["metallic"], dtype=np.float32)
                ao = np.ones(len(flat), dtype=np.float32)
                # Boost flame emissive so torch/lantern fires look warmly radiant!
                em = pr["emissive"] * (2.6 if "flame" in pr["mat_name"] else 1.5)
                col = _pbr_shade_pixels(nrm, albedo, rough, metal, ao, em, back_m)
                b_chunks.append((flat, z, col, np.clip(a_src, 0.0, 1.0)))

        if b_chunks:
            all_flat = np.concatenate([c[0] for c in b_chunks])
            all_z = np.concatenate([c[1] for c in b_chunks])
            all_col = np.concatenate([c[2] for c in b_chunks])
            all_a = np.concatenate([c[3] for c in b_chunks])
            # Keep closest translucent sample per pixel for clean blending
            order = np.argsort(all_z, kind="mergesort")
            flat_o = all_flat[order]
            col_o = all_col[order]
            a_o = all_a[order]
            # Deduplicate keeping farthest-to-nearest up to 2 layers: keep nearest cleanly
            _, rev_idx = np.unique(flat_o[::-1], return_index=True)
            keep = len(flat_o) - 1 - rev_idx
            kf = flat_o[keep]
            ka = a_o[keep][:, None]
            kc = col_o[keep]
            dst_a = alpha_buf[kf][:, None]
            out_a = ka + dst_a * (1.0 - ka)
            out_c = (kc * ka + lin_rgb[kf] * dst_a * (1.0 - ka)) / np.maximum(out_a, 1e-5)
            lin_rgb[kf] = out_c
            alpha_buf[kf] = out_a[:, 0]

    srgb = _aces_srgb(lin_rgb).reshape(size, size, 3)
    alpha = np.clip(alpha_buf.reshape(size, size), 0.0, 1.0)

    # Premultiplied Lanczos downsample avoids dark fringes on transparent edges!
    rgba_hi = np.zeros((size, size, 4), dtype=np.float32)
    rgba_hi[..., :3] = srgb * alpha[..., None]
    rgba_hi[..., 3] = alpha

    im_hi = Image.fromarray((np.clip(rgba_hi, 0.0, 1.0) * 255.0).astype(np.uint8), mode="RGBA")
    im_lo = im_hi.resize((ICON_SIZE, ICON_SIZE), Image.Resampling.LANCZOS)
    arr = np.asarray(im_lo, dtype=np.float32) / 255.0
    a_lo = arr[..., 3:4]
    rgb_lo = np.where(a_lo > 1e-4, arr[..., :3] / np.maximum(a_lo, 1e-4), 0.0)
    out = np.concatenate([np.clip(rgb_lo, 0.0, 1.0), np.clip(a_lo, 0.0, 1.0)], axis=-1)
    img = Image.fromarray((out * 255.0).astype(np.uint8), mode="RGBA")

    if add_shadow:
        img = add_soft_drop_shadow(img, offset=(2, 4), blur=5.0, opacity=0.36)
    return img


def add_soft_drop_shadow(
    img: Image.Image,
    offset: tuple[int, int] = (2, 4),
    blur: float = 5.0,
    opacity: float = 0.36,
) -> Image.Image:
    """Composite a subtle soft grounding shadow strictly behind the item."""
    a = img.split()[3]
    sh_alpha = a.filter(ImageFilter.GaussianBlur(blur))
    sh_alpha = sh_alpha.point(lambda p: int(p * opacity))
    shadow = Image.new("RGBA", img.size, (8, 6, 10, 0))
    shadow.putalpha(sh_alpha)
    shifted = Image.new("RGBA", img.size, (0, 0, 0, 0))
    shifted.paste(shadow, offset)
    # Taper shadow cleanly to zero at outermost 3px border so nothing ever clips
    return Image.alpha_composite(shifted, img)


def _border_fade_mask(size: int = ICON_SIZE, margin: int = 8) -> np.ndarray:
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float32)
    dx = np.minimum(xx, (size - 1) - xx)
    dy = np.minimum(yy, (size - 1) - yy)
    d = np.minimum(dx, dy)
    return np.clip(d / float(margin), 0.0, 1.0)


# =============================================================================
# 2. MAGIC / ELEMENTAL SHADER FX COMPOSITOR (`tinted_3d` + glowing items)
# =============================================================================


def _hex_to_rgb01(h: str) -> tuple[float, float, float]:
    h = h.lstrip("#")
    return int(h[0:2], 16) / 255.0, int(h[2:4], 16) / 255.0, int(h[4:6], 16) / 255.0


def _draw_star_glint(
    draw: ImageDraw.ImageDraw,
    cx: float,
    cy: float,
    r: float,
    color: tuple[int, int, int],
    alpha: int = 235,
) -> None:
    """Draw a crisp 4-point RPG sparkle star with soft core."""
    pts = [
        (cx, cy - r),
        (cx + r * 0.20, cy - r * 0.20),
        (cx + r, cy),
        (cx + r * 0.20, cy + r * 0.20),
        (cx, cy + r),
        (cx - r * 0.20, cy + r * 0.20),
        (cx - r, cy),
        (cx - r * 0.20, cy - r * 0.20),
    ]
    draw.polygon(pts, fill=(*color, alpha))
    cr = max(1.5, r * 0.22)
    draw.ellipse((cx - cr, cy - cr, cx + cr, cy + cr), fill=(255, 255, 255, min(255, alpha + 20)))


def apply_shader_fx(
    base_img: Image.Image,
    shader_fx: dict[str, Any],
    item_id: str,
    category: str,
) -> Image.Image:
    """Apply metallic grade, luminous inner rim, outer elemental aura, and signature particles."""
    preset = str(shader_fx.get("preset", "none"))
    if preset in ("none", "dax"):
        return base_img

    arr = np.asarray(base_img, dtype=np.float32) / 255.0
    rgb = arr[..., :3].copy()
    alpha = arr[..., 3].copy()
    mask_obj = alpha > 0.12

    metal_tint = np.array(shader_fx.get("metal_tint", [1.0, 1.0, 1.0]), dtype=np.float32)
    emissive = np.array(shader_fx.get("emissive", [1.0, 0.85, 0.5]), dtype=np.float32)
    strength = float(shader_fx.get("strength", 0.35))
    aura_hex = shader_fx.get("aura_light")
    aura_rgb = np.array(_hex_to_rgb01(aura_hex), dtype=np.float32) if aura_hex else emissive

    # Subtle per-named-item signature tint overrides so named items with shared base+preset diverge!
    sig_tag = None
    if "weapon_of_warning" in item_id:
        sig_tag = "warning"
        emissive = np.array([0.55, 0.92, 1.0], np.float32)
        aura_rgb = np.array([0.38, 0.85, 1.0], np.float32)
        strength = max(strength, 0.42)
    elif "dragon_slayer" in item_id:
        sig_tag = "dragon"
        metal_tint = np.array([1.35, 0.92, 0.62], np.float32)
        emissive = np.array([1.0, 0.42, 0.16], np.float32)
        aura_rgb = np.array([1.0, 0.38, 0.12], np.float32)
        strength = 0.62
    elif "giant_slayer" in item_id:
        sig_tag = "giant"
        metal_tint = np.array([0.92, 1.12, 1.32], np.float32)
        emissive = np.array([0.55, 0.85, 1.0], np.float32)
        aura_rgb = np.array([0.45, 0.80, 1.0], np.float32)
        strength = 0.58
    elif item_id == "sentinel_shield":
        sig_tag = "sentinel"
        emissive = np.array([1.0, 0.88, 0.42], np.float32)
        aura_rgb = np.array([1.0, 0.86, 0.35], np.float32)
        strength = 0.48
    elif item_id == "shield_of_the_cavalier":
        sig_tag = "cavalier"
        metal_tint = np.array([1.15, 1.15, 1.35], np.float32)
        emissive = np.array([0.58, 0.78, 1.0], np.float32)
        aura_rgb = np.array([0.42, 0.68, 1.0], np.float32)
        strength = 0.54
    elif item_id == "cloak_of_invisibility":
        # Make slightly ethereal/silvery translucent!
        rgb = rgb * 0.78 + np.array([0.22, 0.24, 0.32], np.float32) * 0.38
        alpha = np.where(alpha > 0.05, alpha * 0.82, alpha)
    elif item_id == "cloak_of_displacement":
        sig_tag = "displacement"

    # 1. Metallic color grading biased toward midtones/highlights (preserves crisp shadows!)
    lum = 0.299 * rgb[..., 0] + 0.587 * rgb[..., 1] + 0.114 * rgb[..., 2]
    grade_w = np.clip(0.32 + 0.68 * np.power(np.clip(lum, 0.0, 1.0), 0.75), 0.0, 1.0)[..., None]
    grade_str = {"plus1": 0.42, "plus2": 0.68, "plus3": 0.92}.get(preset, 0.86)
    graded = rgb * (1.0 + (metal_tint - 1.0) * grade_w * grade_str)

    # 2. Inner Fresnel rim glow computed from silhouette alpha gradient
    a_img = Image.fromarray((np.clip(alpha, 0.0, 1.0) * 255.0).astype(np.uint8), mode="L")
    erode_k = 3 if preset == "plus1" else 5
    eroded = np.asarray(a_img.filter(ImageFilter.MinFilter(erode_k)), dtype=np.float32) / 255.0
    eroded_blur = np.asarray(
        Image.fromarray((eroded * 255.0).astype(np.uint8), mode="L").filter(ImageFilter.GaussianBlur(2.4 if preset == "plus1" else 3.0)),
        dtype=np.float32,
    ) / 255.0
    inner_rim = np.clip(alpha - eroded_blur, 0.0, 1.0) * alpha

    # Distinct visual staircase for +1 / +2 / +3 while keeping armor/blade surface detail legible!
    if preset == "plus1" and sig_tag is None:
        rim_gain = 0.34
        em_wash = 0.06 * np.power(np.clip(lum, 0.0, 1.0), 1.4)[..., None]
        aura_intensity = 0.22
    elif preset == "plus2" and sig_tag is None:
        rim_gain = 0.58 if category != "armor" else 0.48
        em_wash = 0.14 * np.power(np.clip(lum, 0.0, 1.0), 1.3)[..., None]
        aura_intensity = 0.42
    elif preset == "plus3" and sig_tag is None:
        rim_gain = 0.88 if category != "armor" else 0.72
        em_wash = 0.22 * np.power(np.clip(lum, 0.0, 1.0), 1.25)[..., None]
        aura_intensity = 0.66
    else:
        rim_gain = min(1.25, 0.42 + strength * 0.82)
        em_wash = min(0.30, strength * 0.22) * np.power(np.clip(lum, 0.0, 1.0), 1.3)[..., None]
        aura_intensity = min(0.92, 0.24 + strength * 0.68)

    tinted_rgb = np.clip(
        graded + inner_rim[..., None] * emissive[None, None, :] * rim_gain + em_wash * emissive[None, None, :],
        0.0,
        1.0,
    )

    # Subtle double-image ghost echo for Cloak of Displacement
    fg = Image.fromarray(
        (np.concatenate([tinted_rgb, alpha[..., None]], axis=-1) * 255.0).astype(np.uint8), mode="RGBA"
    )
    if sig_tag == "displacement":
        ghost = fg.copy()
        ga = np.asarray(ghost, dtype=np.float32)
        ga[..., 0] = np.clip(ga[..., 0] * 0.65 + 95, 0, 255)
        ga[..., 1] = np.clip(ga[..., 1] * 0.55 + 60, 0, 255)
        ga[..., 2] = np.clip(ga[..., 2] * 0.90 + 130, 0, 255)
        ga[..., 3] *= 0.36
        g_im = Image.fromarray(ga.astype(np.uint8), mode="RGBA")
        canvas = Image.new("RGBA", fg.size, (0, 0, 0, 0))
        canvas.paste(g_im, (-10, 4), g_im)
        fg = Image.alpha_composite(canvas, fg)

    # 3. Outer bounded elemental aura (two-tier tight halo + wide soft glow)
    border_fade = _border_fade_mask(ICON_SIZE, margin=10)
    tight = np.asarray(a_img.filter(ImageFilter.GaussianBlur(5.0)), dtype=np.float32) / 255.0
    wide = np.asarray(a_img.filter(ImageFilter.GaussianBlur(14.0)), dtype=np.float32) / 255.0
    aura_a = np.clip((tight * 0.62 + wide * 0.44) * aura_intensity, 0.0, 0.85) * border_fade
    aura_col = np.clip(aura_rgb * 1.12, 0.0, 1.0)
    aura_arr = np.zeros((ICON_SIZE, ICON_SIZE, 4), dtype=np.float32)
    aura_arr[..., :3] = aura_col[None, None, :]
    aura_arr[..., 3] = aura_a
    aura_im = Image.fromarray((aura_arr * 255.0).astype(np.uint8), mode="RGBA")

    out = Image.alpha_composite(aura_im, fg)

    # 4. Signature procedural sparkles / flames / frost / lightning / wisps
    ys, xs = np.nonzero(mask_obj)
    if len(xs) == 0:
        return out
    x0, x1, y0, y1 = int(xs.min()), int(xs.max()), int(ys.min()), int(ys.max())
    rng = np.random.default_rng(zlib.crc32(item_id.encode("utf-8")) % (2**31))

    fx_layer = Image.new("RGBA", (ICON_SIZE, ICON_SIZE), (0, 0, 0, 0))
    draw = ImageDraw.Draw(fx_layer)

    def pick_edge_points(count: int, bias_top_right: bool = False) -> list[tuple[float, float]]:
        edge_ys, edge_xs = np.nonzero(inner_rim > 0.18)
        if len(edge_xs) < count:
            edge_xs, edge_ys = xs, ys
        if bias_top_right and len(edge_xs) > 20:
            scores = edge_xs.astype(np.float32) - edge_ys.astype(np.float32)
            top = np.argsort(scores)[-max(count * 8, len(scores) // 3) :]
            edge_xs, edge_ys = edge_xs[top], edge_ys[top]
        picks = rng.choice(len(edge_xs), size=min(count, len(edge_xs)), replace=False)
        return [(float(edge_xs[i]), float(edge_ys[i])) for i in picks]

    if preset in ("plus1", "plus2", "plus3"):
        n_stars = {"plus1": 2, "plus2": 3, "plus3": 5}[preset]
        col = (255, 232, 155) if sig_tag is None else tuple(int(c * 255) for c in np.clip(aura_rgb * 1.15, 0, 1))
        for i, (px, py) in enumerate(pick_edge_points(n_stars, bias_top_right=(category == "weapon"))):
            r = (10 if i == 0 else 7) + (2 if preset == "plus3" else 0)
            _draw_star_glint(draw, px, py, r, col, alpha=230)
    elif preset == "fire":
        # Molten flame wisps + glowing amber embers rising near the blade/edge
        for px, py in pick_edge_points(14, bias_top_right=(category == "weapon")):
            h = float(rng.uniform(10, 24))
            w = float(rng.uniform(4, 8))
            lean = float(rng.uniform(-4, 6))
            flame = [
                (px - w, py + 2),
                (px - w * 0.4, py - h * 0.55),
                (px + lean, py - h),
                (px + w * 0.5, py - h * 0.45),
                (px + w, py + 2),
            ]
            draw.polygon(flame, fill=(255, 118, 22, 165))
            core = [(px - w * 0.45, py), (px + lean * 0.6, py - h * 0.62), (px + w * 0.45, py)]
            draw.polygon(core, fill=(255, 235, 120, 210))
        for px, py in pick_edge_points(12):
            ex = px + float(rng.uniform(-16, 16))
            ey = py - float(rng.uniform(4, 24))
            er = float(rng.uniform(1.4, 3.0))
            draw.ellipse((ex - er, ey - er, ex + er, ey + er), fill=(255, 185, 65, 220))
        fx_glow = fx_layer.filter(ImageFilter.GaussianBlur(3.0))
        fx_layer = Image.alpha_composite(fx_glow, fx_layer)
    elif preset == "cold":
        for px, py in pick_edge_points(10, bias_top_right=(category == "weapon")):
            r = float(rng.uniform(6, 12))
            _draw_star_glint(draw, px, py, r, (185, 242, 255), alpha=230)
            # 45-degree crystal cross lines
            d = r * 0.55
            draw.line((px - d, py - d, px + d, py + d), fill=(215, 250, 255, 175), width=1)
            draw.line((px - d, py + d, px + d, py - d), fill=(215, 250, 255, 175), width=1)
    elif preset == "lightning":
        pts = pick_edge_points(6, bias_top_right=(category == "weapon"))
        pts.sort(key=lambda p: p[0] - p[1])
        for i in range(len(pts) - 1):
            p0, p1 = pts[i], pts[i + 1]
            if math.hypot(p1[0] - p0[0], p1[1] - p0[1]) > 140:
                continue
            segs = [p0]
            for s in range(1, 5):
                t = s / 5.0
                jx = p0[0] + (p1[0] - p0[0]) * t + float(rng.uniform(-9, 9))
                jy = p0[1] + (p1[1] - p0[1]) * t + float(rng.uniform(-9, 9))
                segs.append((jx, jy))
            segs.append(p1)
            draw.line(segs, fill=(105, 195, 255, 210), width=4)
            draw.line(segs, fill=(235, 250, 255, 245), width=2)
        fx_layer = Image.alpha_composite(fx_layer.filter(ImageFilter.GaussianBlur(3.2)), fx_layer)
    elif preset == "radiant":
        # Sunburst radiant rays around upper-right / center
        pts = pick_edge_points(5, bias_top_right=(category == "weapon"))
        for i, (px, py) in enumerate(pts):
            _draw_star_glint(draw, px, py, 16 if i == 0 else 9, (255, 245, 175), alpha=245)
        fx_layer = Image.alpha_composite(fx_layer.filter(ImageFilter.GaussianBlur(2.5)), fx_layer)
    elif preset in ("force", "arcane"):
        col = (210, 165, 255) if preset == "force" else (188, 145, 255)
        for px, py in pick_edge_points(11):
            ex = px + float(rng.uniform(-14, 14))
            ey = py + float(rng.uniform(-14, 14))
            r = float(rng.uniform(2.0, 4.2))
            draw.ellipse((ex - r, ey - r, ex + r, ey + r), fill=(*col, 210))
        for px, py in pick_edge_points(3, bias_top_right=(category == "weapon")):
            _draw_star_glint(draw, px, py, 10, col, alpha=235)
        fx_layer = Image.alpha_composite(fx_layer.filter(ImageFilter.GaussianBlur(2.2)), fx_layer)
    elif preset == "thunder":
        cx_o, cy_o = 0.5 * (x0 + x1), 0.5 * (y0 + y1)
        for rad, alp in ((34, 110), (54, 72)):
            draw.arc((cx_o - rad, cy_o - rad, cx_o + rad, cy_o + rad), 200, 340, fill=(145, 195, 255, alp), width=3)
            draw.arc((cx_o - rad, cy_o - rad, cx_o + rad, cy_o + rad), 25, 155, fill=(145, 195, 255, alp), width=3)
        for px, py in pick_edge_points(4, bias_top_right=True):
            _draw_star_glint(draw, px, py, 9, (180, 215, 255), alpha=230)
        fx_layer = Image.alpha_composite(fx_layer.filter(ImageFilter.GaussianBlur(2.0)), fx_layer)
    elif preset in ("necrotic", "acid"):
        col = (120, 240, 110) if preset == "necrotic" else (165, 248, 70)
        for px, py in pick_edge_points(10):
            ex = px + float(rng.uniform(-12, 12))
            ey = py + float(rng.uniform(-12, 16))
            r = float(rng.uniform(2.0, 4.5))
            draw.ellipse((ex - r, ey - r, ex + r, ey + r), fill=(*col, 190))
        fx_layer = Image.alpha_composite(fx_layer.filter(ImageFilter.GaussianBlur(2.5)), fx_layer)
    elif preset == "water":
        for px, py in pick_edge_points(12):
            ex = px + float(rng.uniform(-14, 14))
            ey = py + float(rng.uniform(-14, 14))
            r = float(rng.uniform(2.5, 5.5))
            draw.ellipse((ex - r, ey - r, ex + r, ey + r), outline=(145, 245, 255, 200), width=1)
            draw.ellipse((ex - r * 0.4, ey - r * 0.5, ex, ey - r * 0.1), fill=(235, 255, 255, 220))
    elif preset in ("mithral", "adamantine"):
        col = (210, 232, 255) if preset == "mithral" else (160, 185, 215)
        for px, py in pick_edge_points(3, bias_top_right=True):
            _draw_star_glint(draw, px, py, 9, col, alpha=215)

    return Image.alpha_composite(out, fx_layer)


# =============================================================================
# 3. 3D ITEM CAMERA & OUTFIT COMPOSITION CONFIG
# =============================================================================

# Slots to include when rendering an armor `outfit` icon (focused upper-body torso/armor silhouette)
_ARMOR_UPPER_SLOTS = frozenset(
    {
        "torso_under",
        "torso",
        "torso_over",
        "torso_mail",
        "torso_plate",
        "surcoat",
        "chest",
        "chest_strap",
        "shoulders",
        "arms",
        "forearms",
        "belt",
        "waist",
        "waist_extra",
        "hips",
        "hips_front",
        "hips_skirt",
        "neck",
        "cloak",
    }
)
# Custom piece selections for exotic outfits where the signature armor is specific pieces
_OUTFIT_CUSTOM_PIECES: dict[str, tuple[list[str], tuple[float, float] | None]] = {
    "kobold_warrior": (["shirt_olive", "harness_kobold_fang_in_kobold_warrior"], (0.72, 1.56)),
    "salamander": (
        ["shirt_olive", "girdle_salamander_bronze_in_salamander", "bracers_salamander_iron_in_salamander"],
        (0.70, 1.48),
    ),
    "shelleater_chief": (
        ["shirt_olive", "pauldrons_shelleater_in_shelleater_chief", "belt_shelleater_in_shelleater_chief"],
        (0.76, 1.62),
    ),
    "wizard_of_the_isle": (
        [
            "robe_wizard_celestial",
            "belt_wizard_isle_in_wizard_of_the_isle",
            "medallion_wizard_in_wizard_of_the_isle",
            "cloak_wizard_hooded_over_robe_wizard_celestial_over_belt_wizard_isle",
        ],
        (0.32, 1.58),
    ),
    "naomi": (
        ["gown_naomi", "belt_naomi_in_naomi", "cloak_naomi_over_gown_naomi_over_belt_naomi"],
        (0.32, 1.58),
    ),
    "dryad": (["dress_dryad_leaf"], (0.42, 1.55)),
}


def render_3d_item(item: dict[str, Any], gear_data: dict[str, Any]) -> Image.Image:
    """Render any `rendered_3d` or `tinted_3d` registry item cleanly to 256x256 RGBA."""
    m = item["mesh_ref"]
    kind = m["kind"]
    mid = m["id"]
    cat = item["category"]
    fx = item.get("shader_fx") or {"preset": "none"}
    has_fx = fx.get("preset", "none") not in ("none", "dax")
    # Slightly smaller fill for glowing magic items so outer aura breathes cleanly inside 256x256
    pad_scale = 0.94 if has_fx else 1.0

    cache_key: tuple[Any, ...]
    if kind == "held":
        glb = HELD_DIR / f"{mid}.glb"
        if cat == "shield" or mid.startswith("shield_"):
            # Shields face +Z in held space; render slight 3/4 hero angle
            yaw, pitch, roll, fill, x_stretch = -22.0, 10.0, -6.0, 0.84 * pad_scale, 1.0
        elif mid in ("lantern_hooded", "lamp_oil"):
            yaw, pitch, roll, fill, x_stretch = -26.0, 12.0, 0.0, 0.82 * pad_scale, 1.0
        elif mid == "torch":
            yaw, pitch, roll, fill, x_stretch = -18.0, 8.0, -34.0, 0.86 * pad_scale, 1.0
        elif mid.startswith("bow_"):
            yaw, pitch, roll, fill, x_stretch = 14.0, 6.0, -40.0, 0.88 * pad_scale, 1.0
        elif mid == "crossbow_light":
            yaw, pitch, roll, fill, x_stretch = -20.0, 18.0, -36.0, 0.88 * pad_scale, 1.0
        elif mid in ("javelin", "staff_quarter"):
            # Ultra-slender shafts get gentle cross-axis widening so they stay crisp at 48x48
            yaw, pitch, roll, fill, x_stretch = 16.0, 6.0, -44.0, 0.90 * pad_scale, 1.65
        elif mid == "rapier":
            yaw, pitch, roll, fill, x_stretch = 20.0, 7.0, -42.0, 0.89 * pad_scale, 1.35
        elif mid.startswith(("spear_", "trident", "glaive", "halberd", "staff_", "harpoon_")) or mid == "axe_long":
            yaw, pitch, roll, fill, x_stretch = 16.0, 6.0, -44.0, 0.90 * pad_scale, 1.25
        elif mid in ("club",):
            # Differentiate greatclub slightly in angle/bulk from club!
            is_great = item["id"] == "greatclub"
            yaw, pitch, roll, fill, x_stretch = (24.0 if is_great else 16.0), 8.0, -40.0, (0.88 if is_great else 0.78) * pad_scale, (1.35 if is_great else 1.0)
        else:
            # Swords, daggers, axes, hammers, maces, flails, sickles, picks, cleavers
            yaw, pitch, roll, fill, x_stretch = 18.0, 7.0, -41.0, 0.88 * pad_scale, 1.0

        cache_key = ("held", mid, yaw, pitch, roll, round(fill, 3), round(x_stretch, 2))
        if cache_key not in _BASE_RENDER_CACHE:
            _BASE_RENDER_CACHE[cache_key] = render_glb_scene(
                [glb],
                yaw_deg=yaw,
                pitch_deg=pitch,
                roll_deg=roll,
                fill_frac=fill,
                x_stretch=x_stretch,
            )
        base_img = _BASE_RENDER_CACHE[cache_key]

    elif kind == "head":
        glb = GEAR_MALE_DIR / f"{mid}.glb"
        # Circlets look great tilted slightly down so the full ring + shell/gem shows clearly
        if "circlet" in mid:
            yaw, pitch, roll, fill = -22.0, 24.0, -4.0, 0.84 * pad_scale
        elif "beret" in mid:
            yaw, pitch, roll, fill = -28.0, 14.0, -6.0, 0.84 * pad_scale
        else:
            yaw, pitch, roll, fill = -26.0, 8.0, 0.0, 0.82 * pad_scale
        cache_key = ("head", mid, yaw, pitch, roll, round(fill, 3))
        if cache_key not in _BASE_RENDER_CACHE:
            _BASE_RENDER_CACHE[cache_key] = render_glb_scene(
                [glb], yaw_deg=yaw, pitch_deg=pitch, roll_deg=roll, fill_frac=fill
            )
        base_img = _BASE_RENDER_CACHE[cache_key]

    elif kind == "cloak":
        glb = GEAR_MALE_DIR / f"{mid}.glb"
        # Rear 3/4 view (156 deg) showcases the full dramatic flowing cape + hood/shoulders!
        yaw, pitch, roll, fill = 156.0, 10.0, 0.0, 0.84 * pad_scale
        cache_key = ("cloak", mid, yaw, pitch, roll, round(fill, 3))
        if cache_key not in _BASE_RENDER_CACHE:
            _BASE_RENDER_CACHE[cache_key] = render_glb_scene(
                [glb], yaw_deg=yaw, pitch_deg=pitch, roll_deg=roll, fill_frac=fill
            )
        base_img = _BASE_RENDER_CACHE[cache_key]

    elif kind == "outfit":
        pieces_meta = gear_data["pieces"]
        items_meta = gear_data["items"]
        if mid in _OUTFIT_CUSTOM_PIECES:
            chosen_pieces, y_crop = _OUTFIT_CUSTOM_PIECES[mid]
        else:
            male_pieces = gear_data["sets"][mid]["wears"]["male"]
            chosen_pieces = []
            for p in male_pieces:
                p_item = pieces_meta.get(p, {}).get("item", p)
                slot = items_meta.get(p_item, {}).get("slot", "")
                if slot in _ARMOR_UPPER_SLOTS and slot != "cloak":
                    chosen_pieces.append(p)
            if not chosen_pieces:
                chosen_pieces = list(male_pieces)
            y_crop = (0.68, 1.62)
        glbs = [GEAR_MALE_DIR / f"{p}.glb" for p in chosen_pieces if (GEAR_MALE_DIR / f"{p}.glb").exists()]
        yaw, pitch, roll, fill = -20.0, 8.0, 0.0, 0.85 * pad_scale
        cache_key = ("outfit", mid, round(fill, 3))
        if cache_key not in _BASE_RENDER_CACHE:
            _BASE_RENDER_CACHE[cache_key] = render_glb_scene(
                glbs, yaw_deg=yaw, pitch_deg=pitch, roll_deg=roll, fill_frac=fill, y_crop=y_crop
            )
        base_img = _BASE_RENDER_CACHE[cache_key]
    else:
        raise ValueError(f"Unsupported 3D mesh_ref kind: {kind} for {item['id']}")

    # Special warm halo for lit mundane torch / lantern / lamp
    if mid in ("torch", "lantern_hooded", "lamp_oil"):
        glow = Image.new("RGBA", (ICON_SIZE, ICON_SIZE), (0, 0, 0, 0))
        gd = ImageDraw.Draw(glow)
        cx_g, cy_g, rad = (176, 74, 56) if mid == "torch" else (128, 134, 62)
        gd.ellipse((cx_g - rad, cy_g - rad, cx_g + rad, cy_g + rad), fill=(255, 165, 55, 125))
        glow = glow.filter(ImageFilter.GaussianBlur(18))
        base_img = Image.alpha_composite(glow, base_img)

    if has_fx:
        return apply_shader_fx(base_img, fx, item["id"], cat)
    return base_img


# =============================================================================
# 4. PAINTERLY 2D ICON ENGINE (65 BESPOKE ITEMS AT 512x512 -> 256x256 RGBA)
# =============================================================================


def _down_and_shadow(hi: Image.Image, shadow: bool = True) -> Image.Image:
    im = hi.resize((ICON_SIZE, ICON_SIZE), Image.Resampling.LANCZOS)
    return add_soft_drop_shadow(im, offset=(2, 4), blur=5.0, opacity=0.38) if shadow else im


def _new_hi() -> Image.Image:
    return Image.new("RGBA", (SUPERSAMPLE, SUPERSAMPLE), (0, 0, 0, 0))


def _apply_painterly_volume(im: Image.Image, bevel_strength: float = 0.24, grain_strength: float = 0.028, seed: int = 19) -> Image.Image:
    """Add sculpted 3D bevel normals, top-left warm studio lighting, and tactile grain to 2D shapes."""
    arr = np.asarray(im, dtype=np.float32) / 255.0
    rgb = arr[..., :3]
    a = arr[..., 3]
    S = im.width
    # Smooth alpha field -> approximate 3D pillowed surface normal (gx, gy)
    a_blur = np.asarray(im.split()[3].filter(ImageFilter.GaussianBlur(8.0)), dtype=np.float32) / 255.0
    gy, gx = np.gradient(a_blur)
    # Top-left light direction (-0.65, -0.75)
    light_bevel = np.clip(-(gx * 0.65 + gy * 0.75) * 14.0, -1.0, 1.0)
    # Global soft studio gradient across icon (brighter top-left, grounded bottom-right)
    yy, xx = np.mgrid[0:S, 0:S].astype(np.float32) / float(S)
    grad_l = 1.08 - 0.24 * (0.55 * xx + 0.45 * yy)
    # Organic painterly canvas/leather micro-grain
    rng = np.random.default_rng(seed)
    g = rng.normal(0.0, grain_strength, (S // 2, S // 2)).astype(np.float32)
    g = np.asarray(Image.fromarray(((g + 0.5) * 255).clip(0, 255).astype(np.uint8)).resize((S, S), Image.Resampling.BILINEAR), np.float32) / 255.0 - 0.5
    shaded = rgb * (grad_l + bevel_strength * light_bevel)[..., None] + np.maximum(0.0, light_bevel)[..., None] * (bevel_strength * 0.35) + g[..., None]
    out = np.concatenate([np.clip(shaded, 0.0, 1.0), a[..., None]], axis=-1)
    return Image.fromarray((out * 255.0).astype(np.uint8), mode="RGBA")


def _composite_glow(base: Image.Image, color: tuple[int, int, int], center: tuple[float, float], radius: float, opacity: float = 0.55) -> Image.Image:
    S = base.width
    yy, xx = np.mgrid[0:S, 0:S].astype(np.float32)
    d = np.hypot(xx - center[0], yy - center[1]) / max(radius, 1.0)
    g = np.exp(-2.4 * d * d) * opacity * _border_fade_mask(S, margin=max(12, S // 24))
    arr = np.zeros((S, S, 4), dtype=np.float32)
    arr[..., 0] = color[0] / 255.0
    arr[..., 1] = color[1] / 255.0
    arr[..., 2] = color[2] / 255.0
    arr[..., 3] = np.clip(g, 0.0, 1.0)
    gl = Image.fromarray((arr * 255.0).astype(np.uint8), mode="RGBA")
    return Image.alpha_composite(gl, base)


def _shade_bottle_sdf(
    shape: str,
    liq_bot: tuple[int, int, int],
    liq_top: tuple[int, int, int],
    glow_col: tuple[int, int, int],
    glass_tint: tuple[int, int, int] = (210, 225, 240),
    fill_level: float = 0.62,
    stopper: str = "cork",
    trim: str = "none",
    emblem: str = "none",
    bubbles: int = 8,
    seed: int = 1,
    translucent_ghost: bool = False,
) -> Image.Image:
    """Physically-inspired 3D-shaded glass potion bottle with liquid, meniscus, bubbles, stopper & trim."""
    S = SUPERSAMPLE
    yy, xx = np.mgrid[0:S, 0:S].astype(np.float32)
    # Normalized bottle coordinate space: x in [-1, 1], y in [-1, 1] (+y down)
    nx = (xx - S * 0.5) / (S * 0.44)
    ny = (yy - S * 0.54) / (S * 0.44)

    # Profile half-width w(ny) for distinct bottle silhouettes
    if shape == "round":
        # Classic spherical apothecary bulb + slender neck
        body = np.sqrt(np.maximum(0.0, 0.62**2 - (ny - 0.14) ** 2))
        neck = np.where((ny >= -0.70) & (ny <= -0.35), 0.17 + 0.03 * np.exp(-((ny + 0.68) / 0.05) ** 2), 0.0)
        lip = np.where((ny >= -0.74) & (ny <= -0.64), 0.23, 0.0)
        hw = np.maximum(np.maximum(body, neck), lip)
        y_top, y_bot = -0.74, 0.76
    elif shape == "teardrop":
        t = np.clip((ny + 0.66) / 1.42, 0.0, 1.0)
        body = np.where((ny >= -0.66) & (ny <= 0.76), 0.68 * np.sin(np.power(t, 0.85) * math.pi) * (0.45 + 0.72 * t), 0.0)
        neck = np.where((ny >= -0.74) & (ny <= -0.45), 0.16, 0.0)
        lip = np.where((ny >= -0.78) & (ny <= -0.68), 0.22, 0.0)
        hw = np.maximum(np.maximum(body, neck), lip)
        y_top, y_bot = -0.78, 0.76
    elif shape == "faceted":
        # Octagonal crystal decanter
        body = np.where(
            (ny >= -0.36) & (ny <= 0.76),
            np.minimum(0.60, 0.88 - np.abs(ny - 0.20) * 0.88),
            0.0,
        )
        neck = np.where((ny >= -0.72) & (ny <= -0.32), 0.16, 0.0)
        lip = np.where((ny >= -0.76) & (ny <= -0.66), 0.24, 0.0)
        hw = np.maximum(np.maximum(body, neck), lip)
        y_top, y_bot = -0.76, 0.76
    elif shape == "amphora":
        # Royal grand curved chalice-amphora with wide shoulder & tapered foot
        t = np.clip((ny + 0.50) / 1.24, 0.0, 1.0)
        body = np.where(
            (ny >= -0.45) & (ny <= 0.74),
            0.60 * np.sin(np.power(t, 0.72) * math.pi) + 0.14 * np.exp(-((ny - 0.68) / 0.10) ** 2),
            0.0,
        )
        neck = np.where((ny >= -0.74) & (ny <= -0.38), 0.15, 0.0)
        lip = np.where((ny >= -0.78) & (ny <= -0.67), 0.25, 0.0)
        hw = np.maximum(np.maximum(body, neck), lip)
        y_top, y_bot = -0.78, 0.74
    elif shape == "tall_vial":
        # Sleek tall apothecary cylinder/carafe
        shoulder = np.where((ny >= -0.46) & (ny <= 0.74), 0.36 * np.clip((ny + 0.48) * 3.0, 0.45, 1.0), 0.0)
        base_round = np.where(ny > 0.60, np.sqrt(np.maximum(0.0, 0.36**2 - (ny - 0.60) ** 2 * 3.2)), shoulder)
        body = np.where(ny > 0.60, np.minimum(shoulder, base_round), shoulder)
        neck = np.where((ny >= -0.74) & (ny <= -0.40), 0.14, 0.0)
        lip = np.where((ny >= -0.78) & (ny <= -0.68), 0.20, 0.0)
        hw = np.maximum(np.maximum(body, neck), lip)
        y_top, y_bot = -0.78, 0.76
    elif shape == "squat":
        # Heavy stout iron-bound flask / giant jug
        body = np.where(
            (ny >= -0.26) & (ny <= 0.74),
            0.66 * np.sqrt(np.maximum(0.0, 1.0 - np.power((ny - 0.24) / 0.54, 4.0))),
            0.0,
        )
        neck = np.where((ny >= -0.64) & (ny <= -0.22), 0.21, 0.0)
        lip = np.where((ny >= -0.68) & (ny <= -0.58), 0.28, 0.0)
        hw = np.maximum(np.maximum(body, neck), lip)
        y_top, y_bot = -0.68, 0.74
    elif shape == "heart":
        # Sleek symmetrical heart-shaped crystal vitality flask
        hx = np.abs(nx) * 1.06
        hy = -(ny - 0.14)
        val = hx**2 + (hy - 0.46 * np.power(np.maximum(hx, 0.0), 0.72)) ** 2
        inside_h = val <= 0.36
        neck = np.where((ny >= -0.72) & (ny <= -0.34), 0.15, 0.0)
        lip = np.where((ny >= -0.76) & (ny <= -0.66), 0.22, 0.0)
        hw = np.maximum(np.maximum(np.where(inside_h, 0.60, 0.0), neck), lip)
        y_top, y_bot = -0.76, 0.76
    elif shape == "flared":
        # Conical Erlenmeyer alchemical flask
        t = np.clip((ny + 0.34) / 1.08, 0.0, 1.0)
        body = np.where((ny >= -0.34) & (ny <= 0.74), 0.17 + 0.50 * np.power(t, 0.85), 0.0)
        body = np.where(ny > 0.62, body * np.sqrt(np.maximum(0.0, 1.0 - ((ny - 0.62) / 0.14) ** 2)), body)
        neck = np.where((ny >= -0.74) & (ny <= -0.30), 0.16, 0.0)
        lip = np.where((ny >= -0.78) & (ny <= -0.68), 0.23, 0.0)
        hw = np.maximum(np.maximum(body, neck), lip)
        y_top, y_bot = -0.78, 0.76
    else:  # "bolt" / sleek angled speed flask
        t = np.clip((ny + 0.44) / 1.18, 0.0, 1.0)
        body = np.where((ny >= -0.44) & (ny <= 0.74), 0.50 * np.power(np.maximum(0.0, np.sin(t * math.pi)), 0.75) + 0.08 * np.sin(t * 6.0), 0.0)
        neck = np.where((ny >= -0.74) & (ny <= -0.38), 0.15, 0.0)
        lip = np.where((ny >= -0.78) & (ny <= -0.68), 0.21, 0.0)
        hw = np.maximum(np.maximum(body, neck), lip)
        y_top, y_bot = -0.78, 0.74

    if shape == "heart":
        hx = np.abs(nx) * 1.06
        hy = -(ny - 0.14)
        val = hx**2 + (hy - 0.46 * np.power(np.maximum(hx, 0.0), 0.72)) ** 2
        inside_body = val <= 0.36
        inside_neck = (np.abs(nx) <= 0.15) & (ny >= -0.72) & (ny <= -0.22)
        inside_lip = (np.abs(nx) <= 0.22) & (ny >= -0.76) & (ny <= -0.66)
        inside = inside_body | inside_neck | inside_lip
        rad_n = np.where(inside_body, np.clip(np.sqrt(np.clip(val / 0.36, 0.0, 1.0)), 0.0, 1.0), np.clip(np.abs(nx) / 0.22, 0.0, 1.0))
    else:
        inside = (hw > 0.01) & (np.abs(nx) <= hw) & (ny >= y_top) & (ny <= y_bot)
        rad_n = np.clip(np.abs(nx) / np.maximum(hw, 1e-4), 0.0, 1.0)

    # Smooth 3D cylinder/sphere surface normal for glass reflections & Fresnel
    snx = np.clip(nx / np.maximum(hw, 0.12), -1.0, 1.0)
    if shape == "faceted":
        # Quantize normal horizontally into crisp crystal facets!
        snx = np.round(snx * 2.5) / 2.5
    sny = np.clip((ny - 0.12) * 0.65, -0.85, 0.85)
    snz = np.sqrt(np.maximum(0.05, 1.0 - np.clip(snx**2 + sny**2, 0.0, 0.95)))

    fresnel = np.power(1.0 - snz, 2.6)
    glass_wall = np.clip((rad_n - 0.82) / 0.18, 0.0, 1.0)

    # Liquid volume (inside glass wall, below curved meniscus)
    liq_y = y_bot - (y_bot - (-0.38)) * fill_level
    meniscus = liq_y + 0.035 * np.cos(rad_n * math.pi * 0.5)
    in_liq = inside & (ny >= meniscus) & (rad_n <= 0.90)
    near_meniscus = inside & (np.abs(ny - meniscus) < 0.035) & (rad_n <= 0.90)

    lb = np.array(liq_bot, np.float32) / 255.0
    lt = np.array(liq_top, np.float32) / 255.0
    gt = np.array(glass_tint, np.float32) / 255.0

    # Vertical gradient + rich jewel-toned subsurface core inside liquid
    liq_t = np.clip((y_bot - ny) / max(y_bot - liq_y, 0.1), 0.0, 1.0)[..., None]
    core_glow = np.exp(-2.4 * (rad_n**2 + ((ny - (liq_y + y_bot) * 0.52) / 0.45) ** 2))[..., None]
    liq_col = lb * (1.0 - liq_t) + lt * liq_t + core_glow * (lt * 0.36 + 0.08)
    # Darken near bottom & outer edge for rich 3D depth
    liq_col *= (0.56 + 0.50 * snz)[..., None]
    # Bright glowing meniscus rim
    liq_col = np.where(near_meniscus[..., None], np.clip(liq_col * 1.38 + 0.16, 0.0, 1.0), liq_col)

    # Empty upper glass chamber
    empty_col = gt * (0.28 + 0.42 * fresnel)[..., None]

    # Combine glass + liquid + crisp glass rim + specular softbox highlights
    rgb = np.where(in_liq[..., None], liq_col, empty_col)
    # Glass edge thickness & Fresnel reflection
    rgb = rgb * (1.0 - glass_wall[..., None] * 0.45) + gt * (fresnel[..., None] * 0.55 + glass_wall[..., None] * 0.32)

    # Left crisp curved specular highlight strip + right subtle rim bounce
    spec_l = np.exp(-((snx + 0.52) / 0.14) ** 2) * np.clip(1.0 - np.abs(ny - 0.02) / 0.62, 0.0, 1.0)
    spec_l2 = np.exp(-((snx + 0.56) / 0.05) ** 2) * np.clip(1.0 - np.abs(ny - 0.08) / 0.42, 0.0, 1.0)
    spec_r = np.exp(-((snx - 0.72) / 0.12) ** 2) * np.clip(1.0 - np.abs(ny - 0.18) / 0.55, 0.0, 1.0)
    rgb = np.clip(rgb + spec_l[..., None] * 0.36 + spec_l2[..., None] * 0.52 + spec_r[..., None] * 0.22 * gt, 0.0, 1.0)

    # Crisp dark glass contour outline so bottle reads sharply at 48x48
    rim_outline = (rad_n > 0.92) & inside
    rgb = np.where(rim_outline[..., None], rgb * 0.45 + gt * 0.12, rgb)

    # Alpha: rich opaque liquid, semi-translucent empty glass, ethereal ghost mode for invisibility
    alpha = np.where(
        inside,
        np.where(in_liq, 0.96, np.clip(0.36 + fresnel * 0.55 + glass_wall * 0.40, 0.0, 0.95)),
        0.0,
    )
    if translucent_ghost:
        alpha *= 0.68
        rgb = rgb * 0.72 + np.array([0.78, 0.86, 0.96], np.float32) * 0.28

    arr = np.concatenate([np.clip(rgb, 0.0, 1.0), np.clip(alpha, 0.0, 1.0)[..., None]], axis=-1)
    im = Image.fromarray((arr * 255.0).astype(np.uint8), mode="RGBA")

    # Add luminous aura behind glowing potions
    im = _composite_glow(im, glow_col, (S * 0.5, S * 0.58), S * 0.34, opacity=0.45)

    # Draw ALL bubbles, stoppers, trims & emblems onto a fresh RGBA overlay so alpha blends properly!
    ov = _new_hi()
    draw = ImageDraw.Draw(ov)
    rng = np.random.default_rng(seed)

    # Internal rising bubbles (bright translucent glass beads!)
    for _ in range(bubbles):
        by = float(rng.uniform(liq_y + 0.08, y_bot - 0.12))
        bx = float(rng.uniform(-0.34, 0.34))
        px = S * 0.5 + bx * S * 0.44
        py = S * 0.54 + by * S * 0.44
        ix, iy = int(np.clip(px, 0, S - 1)), int(np.clip(py, 0, S - 1))
        if not in_liq[iy, ix]:
            continue
        br = float(rng.uniform(4.5, 10.5))
        draw.ellipse((px - br, py - br, px + br, py + br), fill=(255, 255, 255, 68), outline=(255, 255, 255, 185), width=2)
        draw.ellipse((px - br * 0.55, py - br * 0.55, px - br * 0.05, py - br * 0.05), fill=(255, 255, 255, 240))

    # Stopper at top of neck
    sy_top = S * 0.54 + y_top * S * 0.44
    cx = S * 0.5
    if stopper == "cork":
        pts = [(cx - 32, sy_top + 12), (cx - 38, sy_top - 40), (cx + 38, sy_top - 40), (cx + 32, sy_top + 12)]
        draw.polygon(pts, fill=(168, 118, 72, 255), outline=(88, 56, 30, 255), width=3)
        draw.ellipse((cx - 38, sy_top - 48, cx + 38, sy_top - 30), fill=(196, 146, 94, 255), outline=(92, 60, 32, 255), width=3)
        for _ in range(14):
            gx = cx + float(rng.uniform(-26, 26))
            gy = sy_top + float(rng.uniform(-34, 4))
            draw.ellipse((gx - 2, gy - 2, gx + 2, gy + 2), fill=(112, 74, 42, 165))
    elif stopper == "wax_red":
        draw.polygon([(cx - 30, sy_top + 14), (cx - 36, sy_top - 38), (cx + 36, sy_top - 38), (cx + 30, sy_top + 14)], fill=(175, 28, 36, 255), outline=(95, 14, 18, 255), width=3)
        draw.ellipse((cx - 42, sy_top - 46, cx + 42, sy_top - 22), fill=(215, 42, 48, 255), outline=(105, 16, 22, 255), width=3)
        for dx, dh in ((-26, 34), (-6, 22), (18, 42)):
            draw.rounded_rectangle((cx + dx - 8, sy_top - 6, cx + dx + 8, sy_top + dh), radius=7, fill=(192, 32, 38, 255))
    elif stopper in ("gold_jewel", "crown_gold"):
        if stopper == "crown_gold":
            # Ornate attached golden royal shoulder-handles cradling the amphora neck!
            draw.rounded_rectangle((cx - 64, sy_top + 56, cx + 64, sy_top + 86), radius=12, fill=(224, 174, 62, 255), outline=(112, 74, 18, 255), width=4)
            for sgn in (-1, 1):
                wing = [
                    (cx + sgn * 48, sy_top + 64),
                    (cx + sgn * 124, sy_top + 28),
                    (cx + sgn * 140, sy_top + 68),
                    (cx + sgn * 106, sy_top + 124),
                    (cx + sgn * 62, sy_top + 114),
                    (cx + sgn * 50, sy_top + 82),
                ]
                draw.polygon(wing, fill=(238, 190, 74, 255), outline=(118, 78, 18, 255), width=4)
                draw.line([(cx + sgn * 62, sy_top + 74), (cx + sgn * 122, sy_top + 52)], fill=(255, 244, 176, 235), width=5)
        draw.rounded_rectangle((cx - 46, sy_top - 6, cx + 46, sy_top + 20), radius=8, fill=(228, 178, 66, 255), outline=(112, 76, 22, 255), width=3)
        draw.polygon([(cx, sy_top - 68), (cx + 28, sy_top - 34), (cx + 16, sy_top - 4), (cx - 16, sy_top - 4), (cx - 28, sy_top - 34)], fill=(*liq_top, 255), outline=(145, 92, 26, 255), width=3)
        draw.polygon([(cx, sy_top - 62), (cx - 14, sy_top - 34), (cx, sy_top - 16)], fill=(255, 245, 228, 165))
    elif stopper == "silver_sun":
        draw.rounded_rectangle((cx - 42, sy_top - 4, cx + 42, sy_top + 18), radius=7, fill=(210, 220, 232, 255), outline=(92, 102, 118, 255), width=3)
        _draw_star_glint(draw, cx, sy_top - 34, 34, (235, 244, 255), alpha=255)
        draw.ellipse((cx - 14, sy_top - 48, cx + 14, sy_top - 20), fill=(180, 230, 255, 255), outline=(110, 128, 148, 255), width=3)
    elif stopper == "iron":
        draw.rounded_rectangle((cx - 48, sy_top - 26, cx + 48, sy_top + 14), radius=8, fill=(98, 106, 118, 255), outline=(42, 46, 52, 255), width=4)
        draw.ellipse((cx - 24, sy_top - 46, cx + 24, sy_top - 12), fill=(138, 146, 158, 255), outline=(48, 52, 58, 255), width=3)
    elif stopper == "wick":
        # Alchemist's fire waxed cork + blazing lit fuse wick
        draw.rounded_rectangle((cx - 34, sy_top - 24, cx + 34, sy_top + 14), radius=6, fill=(145, 76, 36, 255), outline=(68, 34, 16, 255), width=3)
        draw.line([(cx, sy_top - 24), (cx + 14, sy_top - 52), (cx + 32, sy_top - 66)], fill=(195, 162, 108, 255), width=8)
        draw.ellipse((cx + 16, sy_top - 90, cx + 52, sy_top - 48), fill=(255, 110, 18, 225))
        draw.ellipse((cx + 24, sy_top - 80, cx + 44, sy_top - 56), fill=(255, 238, 120, 255))
    elif stopper == "shell":
        # Scalloped pearl shell stopper for water breathing
        draw.pieslice((cx - 42, sy_top - 54, cx + 42, sy_top + 24), 180, 360, fill=(225, 238, 240, 255), outline=(88, 118, 128, 255), width=3)
        for ang in (-40, -18, 0, 18, 40):
            dx = math.sin(math.radians(ang)) * 34
            dy = -math.cos(math.radians(ang)) * 34
            draw.line([(cx, sy_top - 2), (cx + dx, sy_top - 6 + dy)], fill=(132, 168, 178, 220), width=3)
    elif stopper == "silver_leaf":
        draw.rounded_rectangle((cx - 36, sy_top - 10, cx + 36, sy_top + 12), radius=6, fill=(185, 200, 195, 255), outline=(72, 92, 86, 255), width=3)
        draw.polygon([(cx, sy_top - 54), (cx + 26, sy_top - 22), (cx, sy_top - 4), (cx - 26, sy_top - 22)], fill=(108, 225, 148, 255), outline=(42, 112, 68, 255), width=3)

    # Decorative trims & emblems
    if trim == "gold_bands":
        draw.arc((cx - 120, S * 0.44, cx + 120, S * 0.72), 12, 168, fill=(238, 190, 72, 245), width=10)
        draw.arc((cx - 122, S * 0.44, cx + 122, S * 0.72), 14, 166, fill=(255, 242, 170, 190), width=3)
    elif trim == "iron_bands":
        for yy_b in (S * 0.50, S * 0.70):
            draw.arc((cx - 135, yy_b - 28, cx + 135, yy_b + 38), 10, 170, fill=(84, 92, 102, 245), width=14)
            draw.arc((cx - 135, yy_b - 28, cx + 135, yy_b + 38), 15, 165, fill=(168, 178, 192, 180), width=3)
    elif trim == "wings":
        # Feathered cyan-white wings for Potion of Flying
        for sgn in (-1, 1):
            wpts = [
                (cx + sgn * 72, S * 0.48),
                (cx + sgn * 172, S * 0.30),
                (cx + sgn * 184, S * 0.42),
                (cx + sgn * 145, S * 0.54),
                (cx + sgn * 162, S * 0.58),
                (cx + sgn * 116, S * 0.68),
                (cx + sgn * 76, S * 0.62),
            ]
            draw.polygon(wpts, fill=(230, 248, 255, 245), outline=(92, 152, 192, 255), width=4)
            draw.line([(cx + sgn * 84, S * 0.52), (cx + sgn * 164, S * 0.38)], fill=(255, 255, 255, 220), width=4)
    elif trim == "cord":
        draw.line([(cx - 48, sy_top + 28), (cx + 48, sy_top + 28)], fill=(158, 124, 78, 255), width=10)
        draw.line([(cx - 44, sy_top + 38), (cx + 44, sy_top + 38)], fill=(138, 106, 62, 255), width=8)

    # Central emblem / rune shard / lightning arc
    em_y = S * 0.61
    if emblem == "giant_rune":
        # Glowing suspended giant shard + carved rune
        shard = [(cx, em_y - 44), (cx + 26, em_y - 8), (cx + 12, em_y + 44), (cx - 16, em_y + 34), (cx - 24, em_y - 12)]
        draw.polygon(shard, fill=(255, 245, 210, 150), outline=(255, 255, 240, 235), width=3)
        draw.line([(cx - 6, em_y - 24), (cx - 6, em_y + 26)], fill=(255, 255, 255, 240), width=5)
        draw.line([(cx - 6, em_y - 18), (cx + 14, em_y - 4), (cx - 6, em_y + 10)], fill=(255, 255, 255, 240), width=4)
    elif emblem == "bolt":
        bolt = [(cx + 14, em_y - 54), (cx - 24, em_y + 4), (cx + 2, em_y + 4), (cx - 16, em_y + 56), (cx + 28, em_y - 8), (cx + 2, em_y - 8)]
        draw.polygon(bolt, fill=(255, 252, 185, 240), outline=(255, 195, 45, 255), width=3)
    elif emblem == "flame":
        fl = [(cx, em_y - 46), (cx + 30, em_y + 10), (cx + 16, em_y + 42), (cx, em_y + 26), (cx - 16, em_y + 42), (cx - 30, em_y + 10)]
        draw.polygon(fl, fill=(255, 238, 128, 225), outline=(255, 120, 25, 230), width=3)
    elif emblem == "frost":
        for ang in (0, 60, 120):
            dx, dy = math.cos(math.radians(ang)) * 36, math.sin(math.radians(ang)) * 36
            draw.line([(cx - dx, em_y - dy), (cx + dx, em_y + dy)], fill=(235, 252, 255, 235), width=5)
    elif emblem == "cross":
        draw.rounded_rectangle((cx - 10, em_y - 38, cx + 10, em_y + 38), radius=4, fill=(255, 252, 240, 235))
        draw.rounded_rectangle((cx - 34, em_y - 10, cx + 34, em_y + 10), radius=4, fill=(255, 252, 240, 235))
    elif emblem == "star":
        _draw_star_glint(draw, cx, em_y, 38, (255, 244, 175), alpha=245)

    im = Image.alpha_composite(im, ov)
    return _down_and_shadow(im)


def _paint_ring(
    band_col: tuple[int, int, int],
    band_hi: tuple[int, int, int],
    gem_col: tuple[int, int, int],
    gem_hi: tuple[int, int, int],
    aura_col: tuple[int, int, int],
    style: str = "faceted",
) -> Image.Image:
    """Rich 3D-shaded angled metallic ring with multi-faceted jewel setting and luminous aura."""
    S = SUPERSAMPLE
    yy, xx = np.mgrid[0:S, 0:S].astype(np.float32)
    # Tilted ring ellipse (classic 3/4 RPG ring perspective)
    cx, cy = S * 0.50, S * 0.57
    rx, ry = S * 0.30, S * 0.24
    # Distance to tilted torus ring in 2D
    ang = np.arctan2((yy - cy) / ry, (xx - cx) / rx)
    ring_x = cx + rx * np.cos(ang)
    ring_y = cy + ry * np.sin(ang)
    d_tube = np.hypot(xx - ring_x, yy - ring_y)
    # Slight thicker band in front (bottom) than back (top) for 3D perspective
    tube_r = 26.0 + 7.0 * np.sin(ang)
    in_band = d_tube <= tube_r

    # Cylindrical tube normal for realistic gold/silver specular reflections
    t_norm = np.clip((d_tube / np.maximum(tube_r, 1.0)), 0.0, 1.0)
    # Signed across tube cross-section
    dot_out = ((xx - ring_x) * np.cos(ang) + (yy - ring_y) * np.sin(ang)) / np.maximum(tube_r, 1.0)
    nx_t = np.clip(dot_out * np.cos(ang) - 0.35 * np.sin(ang), -1.0, 1.0)
    ny_t = np.clip(dot_out * np.sin(ang) + 0.35 * np.cos(ang), -1.0, 1.0)
    nz_t = np.sqrt(np.maximum(0.06, 1.0 - np.clip(t_norm**2, 0.0, 0.94)))

    # Key light top-left, rim bottom-right
    ndotl = np.clip(-0.55 * nx_t - 0.65 * ny_t + 0.62 * nz_t, 0.0, 1.0)
    spec = np.power(np.clip(-0.35 * nx_t - 0.55 * ny_t + 0.78 * nz_t, 0.0, 1.0), 18.0)
    rim_b = np.power(1.0 - nz_t, 2.5) * 0.45

    bc = np.array(band_col, np.float32) / 255.0
    bh = np.array(band_hi, np.float32) / 255.0
    # Slight twist/engraving modulation on metallic band
    engrave = (1.0 + 0.09 * np.sin(ang * 18.0))[..., None] if style in ("twisted", "braided", "vines") else 1.0
    # Darken back half of ring slightly for depth
    depth_f = 0.74 + 0.28 * np.clip(np.sin(ang) * 0.5 + 0.5, 0.0, 1.0)
    band_rgb = np.clip((bc * (0.35 + 0.78 * ndotl)[..., None] + bh * (spec * 1.15 + rim_b * 0.35)[..., None]) * engrave * depth_f[..., None], 0.0, 1.0)
    # Dark metallic outer contour
    edge_dark = np.clip((t_norm - 0.86) / 0.14, 0.0, 1.0)
    band_rgb *= (1.0 - 0.55 * edge_dark)[..., None]

    arr = np.zeros((S, S, 4), dtype=np.float32)
    arr[..., :3] = np.where(in_band[..., None], band_rgb, 0.0)
    arr[..., 3] = np.where(in_band, 1.0, 0.0)
    im = Image.fromarray((arr * 255.0).astype(np.uint8), mode="RGBA")
    im = _composite_glow(im, aura_col, (cx, S * 0.30), S * 0.28, opacity=0.58)

    draw = ImageDraw.Draw(im)
    # Ornate bezel + crown prongs at top of ring (cx, cy - ry)
    gx, gy = cx, cy - ry - 6
    # Gold/silver setting cradle
    draw.ellipse((gx - 68, gy - 54, gx + 68, gy + 54), fill=(*band_col, 255), outline=(45, 34, 22, 255), width=5)
    draw.ellipse((gx - 58, gy - 44, gx + 58, gy + 44), fill=(*band_hi, 255))

    if style == "pearl":
        # Luminous spherical iridescent pearl in setting
        py_g, px_g = np.mgrid[0:S, 0:S].astype(np.float32)
        dr = np.hypot(px_g - gx, py_g - gy)
        pr = 48.0
        in_p = dr <= pr
        pnx = (px_g - gx) / pr
        pny = (py_g - gy) / pr
        pnz = np.sqrt(np.maximum(0.0, 1.0 - np.clip(pnx**2 + pny**2, 0.0, 1.0)))
        gc = np.array(gem_col, np.float32) / 255.0
        gh = np.array(gem_hi, np.float32) / 255.0
        p_diff = np.clip(-0.45 * pnx - 0.55 * pny + 0.72 * pnz, 0.0, 1.0)
        p_spec = np.power(np.clip(-0.35 * pnx - 0.50 * pny + 0.80 * pnz, 0.0, 1.0), 28.0)
        irid = np.stack([0.12 * np.sin(pnx * 4.0 + 1.0), 0.14 * np.cos(pny * 4.0), 0.14 * np.sin((pnx + pny) * 3.5)], axis=-1)
        p_rgb = np.clip(gc * (0.45 + 0.65 * p_diff)[..., None] + gh * p_spec[..., None] + irid * (1.0 - pnz[..., None]), 0.0, 1.0)
        parr = np.zeros((S, S, 4), dtype=np.float32)
        parr[..., :3] = p_rgb
        parr[..., 3] = np.where(in_p, 1.0, 0.0)
        im = Image.alpha_composite(im, Image.fromarray((parr * 255.0).astype(np.uint8), mode="RGBA"))
        draw = ImageDraw.Draw(im)
    else:
        # Multi-faceted brilliant cut gemstone (octagon/diamond crown + dark pavilion + table highlight)
        outer = [
            (gx, gy - 54),
            (gx + 44, gy - 32),
            (gx + 54, gy),
            (gx + 44, gy + 32),
            (gx, gy + 50),
            (gx - 44, gy + 32),
            (gx - 54, gy),
            (gx - 44, gy - 32),
        ]
        table = [
            (gx, gy - 26),
            (gx + 22, gy - 14),
            (gx + 26, gy),
            (gx + 22, gy + 14),
            (gx, gy + 24),
            (gx - 22, gy + 14),
            (gx - 26, gy),
            (gx - 22, gy - 14),
        ]
        gc = np.array(gem_col, np.float32)
        gh = np.array(gem_hi, np.float32)
        # Shade each crown facet differently for crystal depth!
        facet_gains = (1.35, 1.15, 0.72, 0.52, 0.64, 0.88, 1.22, 1.48)
        for i in range(8):
            j = (i + 1) % 8
            col = tuple(int(np.clip(c * facet_gains[i], 0, 255)) for c in gc)
            draw.polygon([outer[i], outer[j], table[j], table[i]], fill=(*col, 255))
        draw.polygon(table, fill=tuple(int(np.clip(c, 0, 255)) for c in (gc * 0.55 + gh * 0.50)) + (255,))
        # Crisp bright specular highlight across upper-left table (alpha-composited!)
        hl = _new_hi()
        ImageDraw.Draw(hl).polygon([table[7], table[0], table[1], (gx - 4, gy - 2)], fill=(255, 255, 255, 180))
        im = Image.alpha_composite(im, hl)
        draw = ImageDraw.Draw(im)
        draw.polygon(outer, outline=(36, 26, 20, 255), width=4)

    # 4 sculpted metal prongs holding the gem + crisp specular star glint (alpha-composited!)
    ov = _new_hi()
    od = ImageDraw.Draw(ov)
    for px_o, py_o in ((-42, -30), (42, -30), (-42, 30), (42, 30)):
        od.ellipse((gx + px_o - 10, gy + py_o - 10, gx + px_o + 10, gy + py_o + 10), fill=(*band_hi, 255), outline=(60, 44, 24, 255), width=3)
    _draw_star_glint(od, gx - 24, gy - 28, 28, gem_hi, alpha=245)
    im = Image.alpha_composite(im, ov)
    return _down_and_shadow(im)


def _paint_wand(
    wood_dark: tuple[int, int, int],
    wood_light: tuple[int, int, int],
    ring_col: tuple[int, int, int],
    tip_col: tuple[int, int, int],
    aura_col: tuple[int, int, int],
    style: str = "crystal",
) -> Image.Image:
    """Painterly diagonal magic wand / legendary scepter rod (lower-left handle -> upper-right focus tip)."""
    S = SUPERSAMPLE
    im = _new_hi()
    # Draw horizontally in temp canvas then rotate +42° (pointing upper-right) for ultra-clean shading!
    yy, xx = np.mgrid[0:S, 0:S].astype(np.float32)
    # Wand runs from x=76 (pommel) to x=415 (tip), centered at y=256
    t = np.clip((xx - 76.0) / 338.0, 0.0, 1.0)
    # Gentle organic gnarl for web wand, fluted taper for war mage, stout scepter for rod
    center_y = S * 0.5 + (
        10.0 * np.sin(t * 7.5) if style == "web" else 4.0 * np.sin(t * 10.0) if style == "fire" else 0.0
    )
    half_h = (22.0 - 10.0 * t) if style != "rod" else (24.0 - 4.0 * t + 7.0 * np.exp(-((t - 0.85) / 0.08) ** 2))
    dy = yy - center_y
    in_shaft = (xx >= 76.0) & (xx <= 406.0) & (np.abs(dy) <= half_h)

    ny_s = np.clip(dy / np.maximum(half_h, 1.0), -1.0, 1.0)
    nz_s = np.sqrt(np.maximum(0.05, 1.0 - ny_s**2))
    # Wood/ivory grain + cylindrical shading
    grain = 0.92 + 0.08 * np.sin(xx * 0.08 + dy * 0.35)
    spiral = (0.85 + 0.25 * np.sin(xx * 0.14 + ny_s * 3.5))[..., None] if style in ("plus3", "rod", "lightning") else 1.0
    wd = np.array(wood_dark, np.float32) / 255.0
    wl = np.array(wood_light, np.float32) / 255.0
    ndotl = np.clip(-0.68 * ny_s + 0.74 * nz_s, 0.0, 1.0)
    spec = np.power(np.clip(-0.55 * ny_s + 0.83 * nz_s, 0.0, 1.0), 14.0)
    shaft_rgb = np.clip((wd * (1.0 - ndotl)[..., None] + wl * ndotl[..., None] + 0.25 * spec[..., None]) * grain[..., None] * spiral, 0.0, 1.0)
    # Dark wood outline
    shaft_rgb *= (1.0 - 0.55 * np.clip((np.abs(ny_s) - 0.84) / 0.16, 0.0, 1.0))[..., None]

    # Metallic bands/ferrules along shaft
    band_xs = (94, 152, 342, 386) if style != "rod" else (96, 178, 266, 354)
    rc = np.array(ring_col, np.float32) / 255.0
    in_band = np.zeros_like(in_shaft)
    for bx in band_xs:
        in_band |= (np.abs(xx - bx) <= (10.0 if style == "rod" else 7.5)) & (np.abs(dy) <= half_h + 4.5)
    band_rgb = np.clip(rc * (0.45 + 0.72 * ndotl)[..., None] + 0.55 * spec[..., None], 0.0, 1.0)

    arr = np.zeros((S, S, 4), dtype=np.float32)
    arr[..., :3] = np.where(in_band[..., None], band_rgb, np.where(in_shaft[..., None], shaft_rgb, 0.0))
    arr[..., 3] = np.where(in_shaft | in_band, 1.0, 0.0)
    wand_h = Image.fromarray((arr * 255.0).astype(np.uint8), mode="RGBA")
    draw = ImageDraw.Draw(wand_h)

    # Pommel cap at x=74
    draw.ellipse((56, S * 0.5 - 24, 92, S * 0.5 + 24), fill=(*ring_col, 255), outline=(48, 34, 18, 255), width=4)

    # Focus tip at x=420 (distinct silhouette per wand/rod!)
    tx, ty = 422.0, S * 0.5
    if style == "rod":
        # Legendary golden phoenix/sunburst ankh crown for Rod of Resurrection
        for ang in range(0, 360, 30):
            r_out = 72 if ang % 60 == 0 else 50
            x2 = tx + math.cos(math.radians(ang)) * r_out
            y2 = ty + math.sin(math.radians(ang)) * r_out
            draw.line([(tx, ty), (x2, y2)], fill=(255, 224, 95, 240), width=7 if ang % 60 == 0 else 4)
        draw.ellipse((tx - 46, ty - 46, tx + 46, ty + 46), fill=(240, 192, 68, 255), outline=(128, 86, 20, 255), width=5)
        draw.ellipse((tx - 28, ty - 28, tx + 28, ty + 28), fill=(255, 248, 205, 255))
        _draw_star_glint(draw, tx, ty, 44, (255, 250, 210), alpha=255)
    elif style == "fire":
        # Blazing caged ruby flame orb
        draw.ellipse((tx - 38, ty - 38, tx + 38, ty + 38), fill=(235, 68, 18, 255), outline=(135, 38, 12, 255), width=4)
        draw.ellipse((tx - 24, ty - 24, tx + 24, ty + 24), fill=(255, 196, 52, 255))
        draw.ellipse((tx - 12, ty - 14, tx + 10, ty + 8), fill=(255, 248, 210, 240))
        # Scorched brass claw prongs
        for sgn in (-1, 1):
            draw.line([(388, ty + sgn * 18), (tx + 18, ty + sgn * 36)], fill=(*ring_col, 255), width=7)
    elif style == "lightning":
        # Forked storm quartz prongs with crackling arc
        draw.polygon([(392, ty - 14), (tx + 42, ty - 38), (tx + 12, ty - 6)], fill=(175, 232, 255, 255), outline=(52, 118, 175, 255), width=3)
        draw.polygon([(392, ty + 14), (tx + 42, ty + 38), (tx + 12, ty + 6)], fill=(175, 232, 255, 255), outline=(52, 118, 175, 255), width=3)
        bolt = [(tx + 30, ty - 28), (tx + 12, ty - 8), (tx + 36, ty + 4), (tx + 28, ty + 28)]
        draw.line(bolt, fill=(105, 200, 255, 235), width=8)
        draw.line(bolt, fill=(245, 252, 255, 255), width=3)
    elif style == "web":
        # Gossamer spider-silk web fanning around silver dew-crystal tip
        for a in (-65, -32, 0, 32, 65):
            x2 = tx + math.cos(math.radians(a)) * 66
            y2 = ty + math.sin(math.radians(a)) * 66
            draw.line([(tx - 12, ty), (x2, y2)], fill=(230, 242, 248, 195), width=3)
        for rad in (24, 42, 58):
            draw.arc((tx - 12 - rad, ty - rad, tx - 12 + rad, ty + rad), -65, 65, fill=(225, 240, 248, 185), width=3)
        draw.polygon([(tx - 18, ty), (tx + 8, ty - 20), (tx + 34, ty), (tx + 8, ty + 20)], fill=(215, 240, 248, 255), outline=(92, 122, 138, 255), width=3)
    elif style == "missiles":
        # Violet force crystal + 3 darting arcane missile darts!
        draw.polygon([(392, ty), (tx + 14, ty - 22), (tx + 48, ty), (tx + 14, ty + 22)], fill=(*tip_col, 255), outline=(82, 48, 155, 255), width=4)
        draw.polygon([(404, ty), (tx + 14, ty - 12), (tx + 38, ty)], fill=(240, 230, 255, 200))
        for ox, oy in ((18, -54), (56, -26), (34, 48)):
            _draw_star_glint(draw, tx + ox, ty + oy, 20, (195, 165, 255), alpha=245)
    else:
        # War Mage +1 / +2 / +3 escalating crystal focus
        sz = 24 if style == "plus1" else 32 if style == "plus2" else 42
        draw.polygon([(390, ty), (tx + 10, ty - sz), (tx + sz + 26, ty), (tx + 10, ty + sz)], fill=(*tip_col, 255), outline=(120, 78, 18, 255), width=4)
        draw.polygon([(402, ty), (tx + 10, ty - sz * 0.55), (tx + sz + 16, ty)], fill=(255, 252, 225, 200))
        if style == "plus3":
            for sgn in (-1, 1):
                draw.arc((tx - 24, ty - 52, tx + 64, ty + 52), -70 if sgn < 0 else 10, -10 if sgn < 0 else 70, fill=(255, 225, 115, 240), width=6)

    # Rotate wand +40 deg (so tip points upper-right!)
    rot_w = wand_h.rotate(40, resample=Image.Resampling.BICUBIC, expand=False)
    # Add radiant glow around tip position after rotation
    rad_a = math.radians(40)
    dx_t = (tx - S * 0.5)
    tip_rx = S * 0.5 + dx_t * math.cos(rad_a)
    tip_ry = S * 0.5 - dx_t * math.sin(rad_a)
    im = _composite_glow(rot_w, aura_col, (tip_rx, tip_ry), S * 0.28, opacity=0.62)
    draw2 = ImageDraw.Draw(im)
    _draw_star_glint(draw2, tip_rx + 8, tip_ry - 8, 26 if style in ("rod", "plus3") else 18, tip_col, alpha=240)
    return _down_and_shadow(im)


def _paint_belt_3d(item_id: str, glb_name: str, preset: str, metal_tint: list[float], emissive: list[float], aura_hex: str, strength: float) -> Image.Image:
    """Render a Giant Strength Belt from a real 3D belt GLB + glowing giant-rune enchantment."""
    glb = GEAR_MALE_DIR / f"{glb_name}.glb"
    base = render_glb_scene([glb], yaw_deg=-18.0, pitch_deg=18.0, roll_deg=0.0, fill_frac=0.80)
    fx = {
        "preset": preset,
        "metal_tint": metal_tint,
        "emissive": emissive,
        "strength": strength,
        "aura_light": aura_hex,
    }
    return apply_shader_fx(base, fx, item_id, "apparel")


def _paint_boots_3d(item_id: str, glb_name: str, preset: str, metal_tint: list[float], emissive: list[float], aura_hex: str, strength: float, style: str) -> Image.Image:
    """Render magic boots from a real 3D boots GLB + signature FX / sculpted wings / speed trails."""
    glb = GEAR_MALE_DIR / f"{glb_name}.glb"
    base = render_glb_scene([glb], yaw_deg=-28.0, pitch_deg=10.0, roll_deg=0.0, fill_frac=0.80, pair_compact_x=0.012)
    fx = {
        "preset": preset,
        "metal_tint": metal_tint,
        "emissive": emissive,
        "strength": strength,
        "aura_light": aura_hex,
    }
    out = apply_shader_fx(base, fx, item_id, "apparel")
    if style in ("winged", "speed", "striding"):
        ov = Image.new("RGBA", (ICON_SIZE, ICON_SIZE), (0, 0, 0, 0))
        d = ImageDraw.Draw(ov)
        if style == "winged":
            # Sculpted golden-ivory feathered wings flaring cleanly off the boot ankles!
            for bx, by, sc, sgn in ((188, 128, 0.95, 1), (88, 118, 0.72, -1)):
                wing = [
                    (bx, by + 6 * sc),
                    (bx + sgn * 56 * sc, by - 46 * sc),
                    (bx + sgn * 44 * sc, by - 14 * sc),
                    (bx + sgn * 62 * sc, by - 10 * sc),
                    (bx + sgn * 38 * sc, by + 8 * sc),
                    (bx + sgn * 50 * sc, by + 16 * sc),
                    (bx + sgn * 18 * sc, by + 24 * sc),
                    (bx - sgn * 4 * sc, by + 16 * sc),
                ]
                d.polygon(wing, fill=(248, 244, 230, 250), outline=(148, 118, 56, 255), width=2)
                d.line([(bx + sgn * 4, by + 6), (bx + sgn * 46 * sc, by - 32 * sc)], fill=(255, 224, 118, 230), width=3)
        elif style == "speed":
            for y_off, ln in ((-22, 64), (-2, 78), (18, 52)):
                d.line([(92, 148 + y_off), (92 - ln, 148 + y_off - 8)], fill=(255, 192, 48, 225), width=5)
                d.line([(92, 148 + y_off), (92 - ln * 0.8, 148 + y_off - 7)], fill=(255, 248, 185, 245), width=2)
            ov = Image.alpha_composite(ov.filter(ImageFilter.GaussianBlur(2.0)), ov)
        elif style == "striding":
            d.arc((52, 188, 206, 230), 10, 170, fill=(108, 245, 152, 225), width=4)
            d.arc((74, 204, 186, 238), 15, 165, fill=(195, 255, 212, 195), width=3)
            ov = Image.alpha_composite(ov.filter(ImageFilter.GaussianBlur(2.0)), ov)
        out = Image.alpha_composite(out, ov)
    return out


def _paint_hands_3d(item_id: str, glb_names: list[str], preset: str, metal_tint: list[float], emissive: list[float], aura_hex: str, strength: float, wind_arc: bool = False) -> Image.Image:
    """Render magic gauntlets, bracers & gloves from real 3D paired GLB meshes + FX."""
    glbs = [GEAR_MALE_DIR / f"{g}.glb" for g in glb_names]
    base = render_glb_scene(glbs, yaw_deg=-16.0, pitch_deg=12.0, roll_deg=0.0, fill_frac=0.80, pair_compact_x=0.015)
    fx = {
        "preset": preset,
        "metal_tint": metal_tint,
        "emissive": emissive,
        "strength": strength,
        "aura_light": aura_hex,
    }
    out = apply_shader_fx(base, fx, item_id, "apparel")
    if wind_arc:
        ov = Image.new("RGBA", (ICON_SIZE, ICON_SIZE), (0, 0, 0, 0))
        d = ImageDraw.Draw(ov)
        d.arc((36, 40, 220, 178), 195, 345, fill=(125, 238, 255, 230), width=5)
        d.arc((52, 56, 204, 164), 205, 335, fill=(235, 252, 255, 230), width=2)
        ov = Image.alpha_composite(ov.filter(ImageFilter.GaussianBlur(2.2)), ov)
        out = Image.alpha_composite(out, ov)
    return out


def _paint_amulet(
    metal_col: tuple[int, int, int],
    metal_hi: tuple[int, int, int],
    gem_col: tuple[int, int, int],
    gem_hi: tuple[int, int, int],
    aura_col: tuple[int, int, int],
    shape: str = "heart_medallion",
) -> Image.Image:
    """Hanging chain + ornate metallic amulet / periapt with glowing faceted jewel."""
    S = SUPERSAMPLE
    im = _new_hi()
    draw = ImageDraw.Draw(im)
    cx = S * 0.50

    for i in range(16):
        t = i / 15.0
        for sgn in (-1, 1):
            x = cx + sgn * (12 + 128 * (1.0 - t) ** 1.15)
            y = 56 + 158 * (t**0.95)
            draw.ellipse((x - 10, y - 10, x + 10, y + 10), outline=(*metal_col, 255), width=6)

    py = 316.0
    draw.ellipse((cx - 20, py - 118, cx + 20, py - 74), fill=(*metal_col, 255), outline=(48, 36, 20, 255), width=5)

    ov = _new_hi()
    od = ImageDraw.Draw(ov)

    if shape == "heart_medallion":
        draw.ellipse((cx - 102, py - 94, cx + 102, py + 98), fill=(*metal_col, 255), outline=(58, 38, 16, 255), width=7)
        draw.ellipse((cx - 86, py - 78, cx + 86, py + 82), fill=(*metal_hi, 255), outline=(128, 86, 28, 255), width=4)
        draw.ellipse((cx - 72, py - 64, cx + 72, py + 68), fill=(72, 16, 22, 255))
        heart = [(cx, py + 54), (cx - 56, py - 6), (cx - 46, py - 44), (cx - 14, py - 48), (cx, py - 24), (cx + 14, py - 48), (cx + 46, py - 44), (cx + 56, py - 6)]
        draw.polygon(heart, fill=(*gem_col, 255), outline=(255, 165, 175, 255), width=4)
        od.polygon([(cx, py - 20), (cx - 34, py - 36), (cx - 40, py - 6), (cx, py + 28)], fill=(*gem_hi, 175))
    elif shape == "poison_periapt":
        outer = [(cx, py - 106), (cx + 88, py - 10), (cx, py + 114), (cx - 88, py - 10)]
        draw.polygon(outer, fill=(*metal_col, 255), outline=(42, 48, 52, 255), width=6)
        inner = [(cx, py - 84), (cx + 68, py - 8), (cx, py + 90), (cx - 68, py - 8)]
        draw.polygon(inner, fill=(*gem_col, 255), outline=(*metal_hi, 255), width=5)
        od.polygon([(cx, py - 74), (cx - 52, py - 8), (cx, py + 22)], fill=(*gem_hi, 165))
        od.polygon([(cx, py - 36), (cx + 28, py - 8), (cx, py + 38), (cx - 28, py - 8)], fill=(215, 255, 225, 155))
    else:
        drop = [(cx, py - 100), (cx + 72, py - 12), (cx + 84, py + 44), (cx + 46, py + 96), (cx, py + 108), (cx - 46, py + 96), (cx - 84, py + 44), (cx - 72, py - 12)]
        draw.polygon(drop, fill=(*metal_col, 255), outline=(72, 42, 20, 255), width=6)
        drop_in = [(cx, py - 74), (cx + 54, py - 4), (cx + 60, py + 38), (cx, py + 84), (cx - 60, py + 38), (cx - 54, py - 4)]
        draw.polygon(drop_in, fill=(*gem_col, 255), outline=(*metal_hi, 255), width=4)
        od.rounded_rectangle((cx - 10, py - 36, cx + 10, py + 48), radius=4, fill=(255, 252, 228, 245))
        od.rounded_rectangle((cx - 38, py - 6, cx + 38, py + 14), radius=4, fill=(255, 252, 228, 245))

    im = _apply_painterly_volume(im, bevel_strength=0.28, grain_strength=0.018, seed=31)
    im = Image.alpha_composite(im, ov)
    im = _composite_glow(im, aura_col, (cx, py), 165, opacity=0.55)
    ov2 = _new_hi()
    _draw_star_glint(ImageDraw.Draw(ov2), cx - 22, py - 24, 26, gem_hi, alpha=245)
    im = Image.alpha_composite(im, ov2)
    return _down_and_shadow(im)


def _paint_pearl(core_col: tuple[int, int, int], rim_col: tuple[int, int, int], aura_col: tuple[int, int, int], sea_swirl: bool = False) -> Image.Image:
    """Large lustrous iridescent pearl orb with swirling magical currents."""
    S = SUPERSAMPLE
    yy, xx = np.mgrid[0:S, 0:S].astype(np.float32)
    cx, cy, rad = S * 0.5, S * 0.5, S * 0.31
    dx, dy = (xx - cx) / rad, (yy - cy) / rad
    r2 = dx * dx + dy * dy
    inside = r2 <= 1.0
    nz = np.sqrt(np.maximum(0.0, 1.0 - np.clip(r2, 0.0, 1.0)))

    cc = np.array(core_col, np.float32) / 255.0
    rc = np.array(rim_col, np.float32) / 255.0
    diff = np.clip(-0.42 * dx - 0.52 * dy + 0.75 * nz, 0.0, 1.0)
    spec = np.power(np.clip(-0.34 * dx - 0.48 * dy + 0.82 * nz, 0.0, 1.0), 36.0)
    fres = np.power(1.0 - nz, 2.2)
    # Pearlescent rainbow sheen
    ang = np.arctan2(dy, dx)
    irid = np.stack(
        [
            0.16 * np.sin(ang * 2.0 + r2 * 4.0),
            0.14 * np.sin(ang * 2.0 + r2 * 4.0 + 2.1),
            0.18 * np.sin(ang * 2.0 + r2 * 4.0 + 4.2),
        ],
        axis=-1,
    )
    rgb = np.clip(cc * (0.42 + 0.68 * diff)[..., None] + rc * fres[..., None] * 0.72 + irid * (0.45 + 0.55 * fres)[..., None] + spec[..., None] * 1.15, 0.0, 1.0)
    # Soft dark rim
    rgb *= (1.0 - 0.38 * np.clip((np.sqrt(np.clip(r2, 0, 2)) - 0.90) / 0.10, 0.0, 1.0))[..., None]
    arr = np.zeros((S, S, 4), dtype=np.float32)
    arr[..., :3] = np.where(inside[..., None], rgb, 0.0)
    arr[..., 3] = np.where(inside, 1.0, 0.0)
    im = Image.fromarray((arr * 255.0).astype(np.uint8), mode="RGBA")
    im = _composite_glow(im, aura_col, (cx, cy), S * 0.42, opacity=0.60)
    ov = _new_hi()
    draw = ImageDraw.Draw(ov)
    if sea_swirl:
        draw.arc((64, 152, 448, 356), 15, 195, fill=(105, 248, 255, 220), width=9)
        draw.arc((78, 168, 434, 340), 205, 350, fill=(255, 224, 118, 205), width=6)
    else:
        draw.arc((74, 166, 438, 346), 12, 185, fill=(220, 188, 255, 200), width=6)
    _draw_star_glint(draw, cx - 58, cy - 68, 34, (255, 255, 255), alpha=250)
    im = Image.alpha_composite(im, ov)
    return _down_and_shadow(im)


def _paint_gear_item(item_id: str) -> Image.Image:
    """Bespoke painterly 2D icons for all mundane/wondrous gear & consumables."""
    S = SUPERSAMPLE
    im = _new_hi()
    draw = ImageDraw.Draw(im)
    cx, cy = S * 0.5, S * 0.5

    if item_id == "diamond_300gp":
        # Brilliant multi-faceted white-ice diamond with prismatic gleams
        im = _composite_glow(im, (145, 225, 255), (cx, cy), S * 0.40, opacity=0.55)
        draw = ImageDraw.Draw(im)
        top_l, top_r = (146, 134), (366, 134)
        mid_l, mid_r = (66, 218), (446, 218)
        bot = (256, 432)
        c_l, c_r = (182, 218), (330, 218)
        # Pavilion facets
        draw.polygon([mid_l, c_l, bot], fill=(132, 196, 238, 255))
        draw.polygon([c_l, c_r, bot], fill=(195, 235, 255, 255))
        draw.polygon([c_r, mid_r, bot], fill=(96, 162, 216, 255))
        # Crown facets
        draw.polygon([mid_l, top_l, c_l], fill=(215, 245, 255, 255))
        draw.polygon([top_l, top_r, c_r, c_l], fill=(242, 252, 255, 255))
        draw.polygon([top_r, mid_r, c_r], fill=(168, 216, 248, 255))
        # Internal specular streaks & outlines
        draw.polygon([(176, 146), (295, 146), (262, 206), (192, 206)], fill=(255, 255, 255, 220))
        draw.polygon([(205, 222), (256, 222), (256, 404)], fill=(240, 252, 255, 165))
        outline_pts = [top_l, top_r, mid_r, bot, mid_l, top_l]
        draw.line(outline_pts, fill=(48, 86, 128, 255), width=6)
        for a, b in ((mid_l, mid_r), (top_l, c_l), (top_r, c_r), (c_l, bot), (c_r, bot)):
            draw.line([a, b], fill=(72, 122, 168, 215), width=4)
        _draw_star_glint(draw, 162, 154, 44, (255, 255, 255), alpha=255)
        _draw_star_glint(draw, 376, 216, 26, (215, 245, 255), alpha=235)
        return _down_and_shadow(im)

    if item_id == "bead_of_nourishment":
        return _paint_pearl((236, 198, 132), (255, 242, 198), (255, 215, 128), sea_swirl=False)

    if item_id == "sending_stones":
        # Pair of polished slate-jade oval stones linked by glowing arcane runes
        im = _composite_glow(im, (118, 232, 245), (cx, cy), S * 0.40, opacity=0.45)
        for ox, oy, tilt, col_a, col_b in ((174, 280, -18, (72, 96, 104), (126, 162, 168)), (336, 238, 16, (66, 88, 98), (118, 152, 162))):
            st = _new_hi()
            sd = ImageDraw.Draw(st)
            sd.ellipse((158, 132, 354, 380), fill=(*col_a, 255), outline=(28, 36, 40, 255), width=7)
            ov = _new_hi()
            od = ImageDraw.Draw(ov)
            od.ellipse((174, 148, 320, 326), fill=(*col_b, 165))
            od.ellipse((194, 164, 272, 248), fill=(198, 232, 236, 110))
            st = _apply_painterly_volume(Image.alpha_composite(st, ov), bevel_strength=0.30, grain_strength=0.024, seed=42)
            rune = _new_hi()
            rd = ImageDraw.Draw(rune)
            rd.arc((212, 206, 300, 294), 20, 340, fill=(135, 248, 255, 245), width=8)
            rd.line([(256, 188), (256, 314)], fill=(135, 248, 255, 245), width=7)
            rd.ellipse((242, 238, 270, 266), fill=(235, 255, 255, 255))
            st = Image.alpha_composite(st, rune)
            st = st.rotate(tilt, resample=Image.Resampling.BICUBIC)
            im = Image.alpha_composite(im, st.transform(st.size, Image.Transform.AFFINE, (1, 0, 256 - ox, 0, 1, 256 - oy)))
        ov2 = _new_hi()
        od2 = ImageDraw.Draw(ov2)
        od2.arc((168, 168, 344, 330), 210, 330, fill=(155, 250, 255, 220), width=6)
        od2.arc((168, 182, 344, 344), 30, 150, fill=(155, 250, 255, 220), width=6)
        im = Image.alpha_composite(im, ov2)
        return _down_and_shadow(im)

    if item_id == "crowbar":
        # Bold, heavy forged dark-iron hooked pry bar angled diagonally
        t_im = _new_hi()
        td = ImageDraw.Draw(t_im)
        bar = [
            (58, 236), (366, 228), (416, 244), (446, 292), (424, 322),
            (388, 286), (358, 274), (58, 276), (34, 256),
        ]
        td.polygon(bar, fill=(96, 104, 116, 255), outline=(24, 26, 30, 255), width=7)
        ov = _new_hi()
        od = ImageDraw.Draw(ov)
        od.line([(54, 244), (366, 238), (426, 284)], fill=(208, 218, 232, 225), width=10)
        od.polygon([(34, 256), (96, 238), (96, 274)], fill=(205, 216, 228, 200))
        od.line([(416, 298), (438, 314)], fill=(30, 32, 36, 255), width=7)
        t_im = _apply_painterly_volume(Image.alpha_composite(t_im, ov), bevel_strength=0.34, grain_strength=0.030, seed=51)
        im = t_im.rotate(40, resample=Image.Resampling.BICUBIC)
        return _down_and_shadow(im)

    if item_id == "iron_spikes":
        for dx, dy, ang, dark in ((-52, -16, 38, 0.80), (-16, -4, 42, 0.94), (20, 8, 46, 1.0), (54, 22, 50, 0.88)):
            sp = _new_hi()
            sd = ImageDraw.Draw(sp)
            c1 = tuple(int(c * dark) for c in (86, 92, 102))
            c2 = tuple(int(c * dark) for c in (176, 186, 198))
            sd.polygon([(242, 86), (270, 86), (266, 360), (256, 426), (246, 360)], fill=(*c1, 255), outline=(26, 28, 32, 255), width=5)
            sd.polygon([(246, 92), (256, 92), (256, 412), (249, 358)], fill=(*c2, 255))
            sd.rounded_rectangle((228, 68, 284, 96), radius=8, fill=(*c2, 255), outline=(30, 32, 36, 255), width=5)
            sp = sp.rotate(-ang, resample=Image.Resampling.BICUBIC)
            im = Image.alpha_composite(im, sp.transform(sp.size, Image.Transform.AFFINE, (1, 0, -dx, 0, 1, -dy)))
        ov = _new_hi()
        od = ImageDraw.Draw(ov)
        od.line([(186, 206), (326, 314)], fill=(168, 134, 84, 255), width=16)
        od.line([(178, 222), (318, 330)], fill=(142, 108, 64, 255), width=12)
        od.line([(186, 206), (326, 314)], fill=(214, 182, 128, 220), width=4)
        im = _apply_painterly_volume(Image.alpha_composite(im, ov), bevel_strength=0.28, grain_strength=0.025, seed=52)
        return _down_and_shadow(im)

    if item_id == "rope":
        for ring_i, (rx, ry, w) in enumerate(((162, 132, 34), (124, 98, 32), (84, 66, 28))):
            draw.ellipse((cx - rx, cy - ry + 6, cx + rx, cy + ry + 6), outline=(88, 62, 34, 255), width=w + 8)
            draw.ellipse((cx - rx, cy - ry, cx + rx, cy + ry), outline=(176, 138, 86, 255), width=w)
            ov = _new_hi()
            od = ImageDraw.Draw(ov)
            od.ellipse((cx - rx + 4, cy - ry - 4, cx + rx - 4, cy + ry - 4), outline=(224, 188, 128, 185), width=max(8, w // 3))
            n_t = 28 - ring_i * 6
            for k in range(n_t):
                a = (k / n_t) * math.tau
                px, py = cx + math.cos(a) * rx, cy + math.sin(a) * ry
                tx, ty = -math.sin(a) * 10, math.cos(a) * 10
                nx_r, ny_r = math.cos(a) * (w * 0.45), math.sin(a) * (w * 0.45)
                od.line([(px - nx_r - tx * 0.5, py - ny_r - ty * 0.5), (px + nx_r + tx * 0.5, py + ny_r + ty * 0.5)], fill=(112, 82, 46, 185), width=4)
            im = Image.alpha_composite(im, ov)
            draw = ImageDraw.Draw(im)
        draw.rounded_rectangle((cx + 96, cy - 36, cx + 196, cy + 36), radius=14, fill=(154, 114, 64, 255), outline=(74, 50, 26, 255), width=5)
        for yw in (-16, 0, 16):
            draw.line([(cx + 104, cy + yw), (cx + 188, cy + yw)], fill=(208, 172, 112, 255), width=5)
        im = _apply_painterly_volume(im, bevel_strength=0.26, grain_strength=0.032, seed=53)
        return _down_and_shadow(im)

    if item_id == "thieves_tools":
        draw.rounded_rectangle((68, 134, 444, 392), radius=24, fill=(84, 58, 42, 255), outline=(32, 22, 16, 255), width=7)
        draw.rounded_rectangle((84, 152, 428, 374), radius=16, fill=(108, 76, 52, 255))
        draw.rounded_rectangle((68, 256, 444, 392), radius=20, fill=(68, 46, 32, 255), outline=(32, 22, 16, 255), width=6)
        draw.line([(84, 272), (428, 272)], fill=(176, 136, 84, 255), width=4)
        tools = [
            [(132, 268), (132, 108), (154, 96), (158, 108), (144, 118), (144, 268)],
            [(192, 268), (192, 102), (208, 114), (200, 126), (210, 138), (204, 150), (204, 268)],
            [(254, 268), (254, 96), (308, 96), (308, 114), (270, 114), (270, 268)],
            [(328, 268), (324, 116), (344, 116), (348, 268)],
        ]
        for pts in tools:
            draw.polygon(pts, fill=(198, 210, 224, 255), outline=(46, 52, 62, 255), width=4)
        draw.line([(390, 268), (390, 162)], fill=(192, 156, 78, 255), width=10)
        draw.ellipse((358, 94, 424, 160), fill=(196, 226, 242, 255), outline=(192, 150, 62, 255), width=8)
        draw.line([(374, 112), (404, 142)], fill=(255, 255, 255, 255), width=5)
        draw.rounded_rectangle((224, 304, 288, 354), radius=8, fill=(224, 176, 74, 255), outline=(88, 62, 20, 255), width=5)
        draw.rounded_rectangle((238, 316, 274, 342), radius=4, fill=(64, 44, 32, 255))
        im = _apply_painterly_volume(im, bevel_strength=0.28, grain_strength=0.030, seed=54)
        return _down_and_shadow(im)

    if item_id == "healers_kit":
        draw.arc((186, 68, 326, 174), 180, 360, fill=(92, 58, 34, 255), width=18)
        draw.rounded_rectangle((74, 134, 438, 412), radius=34, fill=(128, 76, 44, 255), outline=(44, 26, 16, 255), width=7)
        draw.rounded_rectangle((90, 148, 422, 264), radius=24, fill=(162, 100, 58, 255), outline=(56, 34, 20, 255), width=5)
        for sx in (148, 364):
            draw.rounded_rectangle((sx - 18, 134, sx + 18, 404), radius=6, fill=(84, 48, 28, 255), outline=(36, 20, 12, 255), width=4)
            draw.rounded_rectangle((sx - 24, 248, sx + 24, 288), radius=6, fill=(228, 182, 78, 255), outline=(92, 66, 22, 255), width=4)
        draw.ellipse((194, 212, 318, 336), fill=(242, 234, 214, 255), outline=(112, 82, 52, 255), width=5)
        draw.rounded_rectangle((242, 232, 270, 316), radius=5, fill=(198, 36, 42, 255))
        draw.rounded_rectangle((214, 260, 298, 288), radius=5, fill=(198, 36, 42, 255))
        draw.ellipse((340, 98, 422, 162), fill=(238, 232, 216, 255), outline=(118, 108, 90, 255), width=5)
        draw.ellipse((362, 114, 400, 144), fill=(198, 188, 168, 255))
        im = _apply_painterly_volume(im, bevel_strength=0.28, grain_strength=0.028, seed=55)
        return _down_and_shadow(im)

    if item_id == "trail_rations":
        draw.ellipse((68, 206, 444, 414), fill=(182, 152, 104, 255), outline=(78, 58, 34, 255), width=7)
        draw.ellipse((86, 218, 426, 392), fill=(214, 184, 132, 255))
        draw.ellipse((88, 134, 296, 308), fill=(186, 118, 52, 255), outline=(76, 44, 18, 255), width=6)
        draw.ellipse((106, 148, 268, 258), fill=(222, 158, 82, 255))
        for kx in (148, 188, 228):
            draw.line([(kx, 162), (kx - 16, 214)], fill=(128, 72, 28, 255), width=7)
        draw.polygon([(224, 258), (412, 226), (402, 346), (224, 354)], fill=(246, 198, 64, 255), outline=(118, 78, 18, 255), width=6)
        draw.polygon([(224, 258), (336, 194), (412, 226)], fill=(255, 224, 106, 255), outline=(118, 78, 18, 255), width=5)
        for hx, hy, hr in ((276, 296, 14), (338, 280, 18), (366, 322, 11)):
            draw.ellipse((hx - hr, hy - hr, hx + hr, hy + hr), fill=(208, 148, 32, 255))
        draw.ellipse((116, 256, 232, 372), fill=(198, 38, 36, 255), outline=(78, 16, 16, 255), width=6)
        ov = _new_hi()
        ImageDraw.Draw(ov).ellipse((134, 272, 182, 316), fill=(255, 148, 118, 175))
        im = Image.alpha_composite(im, ov)
        draw = ImageDraw.Draw(im)
        draw.line([(174, 258), (186, 228)], fill=(86, 54, 26, 255), width=7)
        draw.polygon([(184, 236), (218, 220), (206, 250)], fill=(88, 168, 58, 255), outline=(38, 86, 24, 255), width=3)
        im = _apply_painterly_volume(im, bevel_strength=0.28, grain_strength=0.026, seed=56)
        return _down_and_shadow(im)

    raise ValueError(f"Unhandled gear item_id: {item_id}")


def render_painted_2d(item: dict[str, Any]) -> Image.Image:
    """Dispatch each of the 65 `painted_2d` registry items to its bespoke painterly artwork."""
    iid = item["id"]

    # --- Healing Potions (4 escalating tiers) ---
    if iid == "item.potion_healing":
        return _shade_bottle_sdf("round", (152, 14, 26), (242, 46, 58), (255, 58, 68), fill_level=0.66, stopper="cork", bubbles=6, seed=101)
    if iid == "potion_greater_healing":
        return _shade_bottle_sdf("teardrop", (174, 16, 32), (255, 58, 72), (255, 72, 84), fill_level=0.72, stopper="wax_red", trim="cord", bubbles=9, seed=102)
    if iid == "potion_superior_healing":
        return _shade_bottle_sdf("faceted", (188, 18, 42), (255, 78, 96), (255, 92, 112), fill_level=0.76, stopper="gold_jewel", trim="gold_bands", bubbles=12, seed=103)
    if iid == "potion_supreme_healing":
        return _shade_bottle_sdf("amphora", (205, 18, 46), (255, 128, 88), (255, 185, 78), fill_level=0.80, stopper="crown_gold", trim="gold_bands", emblem="star", bubbles=15, seed=104)

    # --- Buff Potions & Elixirs (16 items) ---
    if iid == "potion_of_heroism":
        return _shade_bottle_sdf("amphora", (22, 64, 196), (242, 186, 46), (255, 200, 68), fill_level=0.74, stopper="gold_jewel", trim="gold_bands", emblem="star", bubbles=12, seed=111)
    if iid == "potion_of_invisibility":
        return _shade_bottle_sdf("teardrop", (124, 148, 178), (216, 232, 248), (178, 212, 248), glass_tint=(220, 234, 250), fill_level=0.60, stopper="silver_sun", bubbles=7, seed=112, translucent_ghost=True)
    if iid == "potion_of_invulnerability":
        return _shade_bottle_sdf("squat", (56, 68, 88), (176, 194, 216), (146, 184, 224), glass_tint=(172, 188, 208), fill_level=0.72, stopper="iron", trim="iron_bands", bubbles=5, seed=113)
    if iid == "potion_of_speed":
        return _shade_bottle_sdf("bolt", (216, 108, 12), (255, 228, 48), (255, 206, 38), fill_level=0.74, stopper="gold_jewel", emblem="bolt", bubbles=14, seed=114)
    if iid == "potion_of_flying":
        return _shade_bottle_sdf("teardrop", (32, 138, 226), (168, 236, 255), (105, 208, 255), glass_tint=(205, 238, 255), fill_level=0.68, stopper="silver_sun", trim="wings", bubbles=12, seed=115)
    if iid == "potion_of_vitality":
        return _shade_bottle_sdf("heart", (176, 16, 42), (255, 96, 56), (255, 86, 82), fill_level=0.76, stopper="gold_jewel", trim="gold_bands", bubbles=10, seed=116)
    if iid == "elixir_of_health":
        return _shade_bottle_sdf("tall_vial", (204, 52, 82), (255, 196, 186), (255, 205, 175), glass_tint=(232, 242, 250), fill_level=0.78, stopper="silver_sun", emblem="cross", bubbles=10, seed=117)
    if iid == "potion_of_resistance_fire":
        return _shade_bottle_sdf("flared", (185, 38, 12), (255, 158, 32), (255, 112, 28), fill_level=0.68, stopper="wax_red", emblem="flame", bubbles=10, seed=118)
    if iid == "potion_of_resistance_cold":
        return _shade_bottle_sdf("faceted", (20, 98, 188), (134, 228, 255), (96, 212, 255), glass_tint=(194, 236, 255), fill_level=0.70, stopper="silver_sun", emblem="frost", bubbles=8, seed=119)
    if iid == "potion_of_resistance_acid":
        return _shade_bottle_sdf("flared", (58, 148, 18), (176, 248, 42), (138, 244, 38), glass_tint=(186, 232, 176), fill_level=0.66, stopper="cork", bubbles=14, seed=120)
    if iid == "potion_of_resistance_lightning":
        return _shade_bottle_sdf("tall_vial", (38, 56, 192), (118, 208, 255), (104, 182, 255), fill_level=0.72, stopper="silver_sun", emblem="bolt", bubbles=10, seed=121)
    if iid == "potion_of_resistance_poison":
        return _shade_bottle_sdf("faceted", (26, 118, 52), (114, 232, 112), (76, 220, 96), glass_tint=(174, 218, 184), fill_level=0.70, stopper="silver_leaf", bubbles=10, seed=122)
    if iid == "potion_of_hill_giant_strength":
        return _shade_bottle_sdf("squat", (124, 68, 24), (222, 148, 52), (224, 146, 48), fill_level=0.74, stopper="cork", trim="cord", emblem="giant_rune", bubbles=7, seed=123)
    if iid == "potion_of_frost_giant_strength":
        return _shade_bottle_sdf("squat", (28, 92, 168), (128, 216, 255), (96, 202, 255), glass_tint=(194, 230, 248), fill_level=0.76, stopper="iron", trim="iron_bands", emblem="giant_rune", bubbles=8, seed=124)
    if iid == "potion_of_fire_giant_strength":
        return _shade_bottle_sdf("squat", (162, 26, 12), (255, 132, 24), (255, 98, 22), fill_level=0.78, stopper="iron", trim="iron_bands", emblem="giant_rune", bubbles=10, seed=125)
    if iid == "potion_of_water_breathing":
        return _shade_bottle_sdf("round", (12, 122, 152), (78, 232, 224), (66, 222, 220), glass_tint=(184, 236, 238), fill_level=0.72, stopper="shell", bubbles=16, seed=126)

    # --- Mundane Consumable Flasks (4 items) ---
    if iid == "oil_flask":
        return _shade_bottle_sdf("round", (126, 82, 18), (218, 164, 48), (195, 145, 42), glass_tint=(212, 198, 164), fill_level=0.68, stopper="cork", trim="cord", bubbles=3, seed=127)
    if iid == "alchemists_fire":
        return _shade_bottle_sdf("round", (196, 46, 10), (255, 184, 34), (255, 118, 24), fill_level=0.74, stopper="wick", emblem="flame", bubbles=12, seed=128)
    if iid == "antitoxin":
        return _shade_bottle_sdf("tall_vial", (22, 132, 68), (104, 236, 146), (82, 220, 126), glass_tint=(196, 236, 210), fill_level=0.72, stopper="silver_leaf", bubbles=8, seed=129)
    if iid == "holy_water":
        return _shade_bottle_sdf("faceted", (68, 158, 238), (206, 244, 255), (156, 224, 255), glass_tint=(222, 242, 255), fill_level=0.74, stopper="silver_sun", emblem="star", bubbles=9, seed=130)

    # --- Rings (8 items) ---
    if iid == "ring_of_protection":
        return _paint_ring((218, 174, 72), (255, 236, 158), (48, 118, 238), (168, 218, 255), (105, 182, 255), style="faceted")
    if iid == "ring_of_resistance_fire":
        return _paint_ring((212, 148, 56), (255, 216, 128), (218, 36, 36), (255, 168, 92), (255, 104, 32), style="twisted")
    if iid == "ring_of_resistance_cold":
        return _paint_ring((176, 194, 214), (236, 246, 255), (42, 172, 238), (192, 248, 255), (102, 218, 255), style="faceted")
    if iid == "ring_of_resistance_acid":
        return _paint_ring((178, 146, 78), (232, 206, 136), (198, 238, 156), (242, 255, 212), (148, 238, 68), style="pearl")
    if iid == "ring_of_resistance_poison":
        return _paint_ring((146, 152, 166), (212, 218, 232), (148, 56, 208), (225, 162, 255), (142, 215, 112), style="twisted")
    if iid == "ring_of_evasion":
        return _paint_ring((178, 198, 186), (234, 248, 238), (38, 188, 96), (168, 255, 198), (92, 238, 145), style="braided")
    if iid == "ring_of_free_action":
        return _paint_ring((226, 196, 112), (255, 242, 185), (124, 218, 236), (238, 252, 255), (138, 236, 248), style="pearl")
    if iid == "ring_of_regeneration":
        return _paint_ring((218, 142, 108), (255, 208, 176), (226, 28, 64), (255, 162, 182), (255, 86, 106), style="vines")

    # --- Amulets & Periapts (3 items) ---
    if iid == "amulet_of_health":
        return _paint_amulet((222, 172, 62), (255, 234, 148), (216, 28, 48), (255, 154, 168), (255, 76, 86), shape="heart_medallion")
    if iid == "periapt_of_proof_against_poison":
        return _paint_amulet((174, 186, 196), (234, 244, 250), (34, 162, 78), (156, 252, 184), (82, 236, 128), shape="poison_periapt")
    if iid == "periapt_of_wound_closure":
        return _paint_amulet((214, 148, 86), (255, 218, 162), (186, 62, 66), (255, 218, 186), (255, 206, 124), shape="teardrop")

    # --- Gauntlets, Bracers & Gloves (4 items, 3D PBR paired renders + magic FX) ---
    if iid == "gauntlets_of_ogre_power":
        return _paint_hands_3d(iid, ["gauntlets_gothic_in_harness"], "plus2", [1.28, 1.05, 0.72], [1.0, 0.62, 0.20], "#ff9d36", 0.56)
    if iid == "bracers_of_defense":
        return _paint_hands_3d(iid, ["vambraces_sun_guard"], "arcane", [0.95, 1.12, 1.38], [0.42, 0.76, 1.0], "#62baff", 0.64)
    if iid == "gloves_of_thievery":
        return _paint_hands_3d(iid, ["gloves_leather"], "stealth", [0.76, 0.80, 0.92], [0.58, 0.68, 0.88], "#8ea4d6", 0.34)
    if iid == "gloves_of_missile_snaring":
        return _paint_hands_3d(iid, ["gloves_leather", "bracers_buckled"], "water", [1.18, 0.96, 0.82], [0.45, 0.92, 1.0], "#68e8ff", 0.44, wind_arc=True)

    # --- Belts (3 Giant Strength tiers, 3D PBR belt renders + elemental giant FX) ---
    if iid == "belt_of_hill_giant_strength":
        return _paint_belt_3d(iid, "belt_dwarven", "plus2", [1.26, 1.08, 0.76], [1.0, 0.76, 0.32], "#f2b84b", 0.48)
    if iid == "belt_of_frost_giant_strength":
        return _paint_belt_3d(iid, "belt_broad_frame", "cold", [0.82, 1.14, 1.38], [0.38, 0.84, 1.0], "#5ed4ff", 0.72)
    if iid == "belt_of_fire_giant_strength":
        return _paint_belt_3d(iid, "belt_brute_iron", "fire", [1.34, 0.78, 0.46], [1.0, 0.38, 0.10], "#ff6a26", 0.84)

    # --- Boots (4 items, 3D PBR paired boot renders + signature FX / sculpted wings) ---
    if iid == "boots_of_elvenkind":
        return _paint_boots_3d(iid, "boots_folded", "stealth", [0.76, 1.16, 0.84], [0.35, 0.86, 0.48], "#5ad87a", 0.38, style="elven")
    if iid == "boots_of_speed":
        return _paint_boots_3d(iid, "boots_tall", "plus2", [1.38, 0.82, 0.68], [1.0, 0.74, 0.24], "#ffbe3b", 0.54, style="speed")
    if iid == "boots_of_striding_and_springing":
        return _paint_boots_3d(iid, "boots_laced", "plus1", [1.06, 1.18, 0.88], [0.46, 0.94, 0.58], "#6ef08f", 0.44, style="striding")
    if iid == "winged_boots":
        return _paint_boots_3d(iid, "boots_cuffed", "radiant", [1.22, 1.18, 0.96], [0.76, 0.92, 1.0], "#9ee2ff", 0.52, style="winged")

    # --- Wondrous Pearls (2 items) ---
    if iid == "pearl_of_power":
        return _paint_pearl((222, 212, 238), (204, 164, 255), (178, 134, 255), sea_swirl=False)
    if iid == "pearl_of_viz_power":
        return _paint_pearl((72, 188, 222), (156, 248, 255), (68, 226, 242), sea_swirl=True)

    # --- Wands & Legendary Rod (8 items) ---
    if iid == "wand_of_magic_missiles":
        return _paint_wand((42, 34, 58), (94, 82, 128), (196, 206, 224), (168, 142, 255), (146, 114, 255), style="missiles")
    if iid == "wand_of_web":
        return _paint_wand((122, 114, 102), (186, 178, 164), (184, 196, 204), (218, 242, 252), (184, 226, 242), style="web")
    if iid == "wand_of_fireballs":
        return _paint_wand((68, 28, 20), (138, 56, 32), (212, 148, 54), (255, 136, 36), (255, 96, 24), style="fire")
    if iid == "wand_of_lightning_bolts":
        return _paint_wand((78, 86, 102), (146, 158, 182), (208, 142, 82), (134, 222, 255), (96, 188, 255), style="lightning")
    if iid == "wand_of_the_war_mage_plus1":
        return _paint_wand((92, 56, 32), (156, 104, 62), (206, 164, 72), (242, 206, 112), (235, 192, 88), style="plus1")
    if iid == "wand_of_the_war_mage_plus2":
        return _paint_wand((56, 38, 30), (112, 76, 56), (228, 184, 72), (255, 212, 86), (255, 186, 58), style="plus2")
    if iid == "wand_of_the_war_mage_plus3":
        return _paint_wand((196, 184, 156), (244, 236, 214), (242, 198, 76), (255, 236, 136), (255, 212, 88), style="plus3")
    if iid == "rod_of_resurrection":
        return _paint_wand((208, 192, 152), (252, 244, 218), (242, 194, 66), (255, 244, 178), (255, 218, 92), style="rod")

    # --- Adventuring Gear & Wondrous (remaining items) ---
    return _paint_gear_item(iid)


# =============================================================================
# 5. L0–L9 SPELL SCROLL COMPOSITOR
# =============================================================================

_RARITY_WAX: dict[str, tuple[tuple[int, int, int], tuple[int, int, int], tuple[int, int, int]]] = {
    "common": ((176, 34, 38), (228, 68, 66), (210, 168, 96)),
    "uncommon": ((28, 136, 84), (72, 206, 138), (92, 216, 152)),
    "rare": ((38, 86, 196), (92, 156, 255), (104, 176, 255)),
    "very_rare": ((132, 48, 186), (206, 118, 255), (192, 124, 255)),
    "legendary": ((218, 152, 28), (255, 224, 96), (255, 208, 76)),
}

_SCROLL_BASE_CACHE: dict[str, Image.Image] = {}


def _build_scroll_base(rarity: str) -> Image.Image:
    """Create a rich, 3D-shaded aged parchment scroll with rolled dowels & rarity wax seal."""
    cached = _SCROLL_BASE_CACHE.get(rarity)
    if cached is not None:
        return cached

    S = SUPERSAMPLE
    yy, xx = np.mgrid[0:S, 0:S].astype(np.float32)

    # Aged parchment sheet (slight wavy organic edge, warm fiber texture, shaded curl at top & bottom)
    wave_l = 98.0 + 5.0 * np.sin(yy * 0.035) + 3.0 * np.cos(yy * 0.07)
    wave_r = 414.0 + 5.0 * np.sin(yy * 0.032 + 1.2) + 3.0 * np.cos(yy * 0.068)
    in_sheet = (xx >= wave_l) & (xx <= wave_r) & (yy >= 88.0) & (yy <= 424.0)

    rng = np.random.default_rng(404)
    grain = rng.normal(0.0, 0.028, (S // 2, S // 2)).astype(np.float32)
    grain = np.asarray(Image.fromarray(((grain + 0.5) * 255).clip(0, 255).astype(np.uint8)).resize((S, S), Image.Resampling.BILINEAR), np.float32) / 255.0 - 0.5

    # Warm parchment gradient + subtle vignette edges + top/bottom roll shadows
    edge_x = np.minimum(xx - wave_l, wave_r - xx)
    edge_dark = np.clip(edge_x / 36.0, 0.0, 1.0)
    top_sh = np.clip((yy - 88.0) / 48.0, 0.0, 1.0)
    bot_sh = np.clip((424.0 - yy) / 48.0, 0.0, 1.0)
    curl_shade = (0.72 + 0.28 * np.minimum(top_sh, bot_sh)) * (0.84 + 0.16 * edge_dark)

    p_col = np.array([0.92, 0.84, 0.67], np.float32) * curl_shade[..., None] + grain[..., None]
    # Subtle antique stain near corners
    p_col[..., 0] = np.clip(p_col[..., 0], 0.0, 1.0)
    p_col[..., 1] = np.clip(p_col[..., 1] * (0.96 + 0.04 * edge_dark), 0.0, 1.0)
    p_col[..., 2] = np.clip(p_col[..., 2] * (0.90 + 0.10 * edge_dark), 0.0, 1.0)
    # Dark ink border around edge of parchment
    is_edge = in_sheet & (edge_x < 5.5)
    p_col = np.where(is_edge[..., None], p_col * 0.42, p_col)

    arr = np.zeros((S, S, 4), dtype=np.float32)
    arr[..., :3] = np.where(in_sheet[..., None], p_col, 0.0)
    arr[..., 3] = np.where(in_sheet, 1.0, 0.0)
    im = Image.fromarray((arr * 255.0).astype(np.uint8), mode="RGBA")
    ov = _new_hi()
    draw = ImageDraw.Draw(ov)

    # Decorative thin dark-sepia double ink border + faux arcane calligraphy lines above/below emblem
    draw.rounded_rectangle((116, 118, 396, 394), radius=10, outline=(104, 72, 42, 185), width=3)
    for lx0, lx1, ly in ((142, 370, 134), (160, 352, 148), (154, 344, 368), (176, 326, 380)):
        draw.line([(lx0, ly), (lx1, ly)], fill=(116, 84, 52, 135), width=3)

    # Top and bottom rolled parchment cylinders + wooden dowel finials with brass caps
    for ry, is_top in ((82, True), (430, False)):
        draw.rounded_rectangle((46, ry - 15, 466, ry + 15), radius=8, fill=(92, 56, 30, 255), outline=(38, 22, 12, 255), width=5)
        for ex in (56, 456):
            draw.ellipse((ex - 16, ry - 20, ex + 16, ry + 20), fill=(214, 168, 66, 255), outline=(82, 56, 18, 255), width=4)
        draw.rounded_rectangle((84, ry - 28, 428, ry + 28), radius=24, fill=(216, 192, 146, 255), outline=(74, 52, 30, 255), width=5)
        draw.rounded_rectangle((94, ry - 20, 418, ry - 2), radius=10, fill=(244, 228, 188, 255))
        draw.rounded_rectangle((94, ry + 8, 418, ry + 22), radius=8, fill=(176, 148, 104, 255))
        for sx in (96, 416):
            draw.arc((sx - 12, ry - 18, sx + 12, ry + 18), 0, 360, fill=(92, 64, 38, 235), width=3)

    # Rarity-colored embossed wax seal at lower-right corner
    wax_d, wax_h, aura = _RARITY_WAX.get(rarity, _RARITY_WAX["common"])
    wx, wy = 368, 366
    draw.polygon([(wx - 14, wy + 18), (wx - 34, wy + 72), (wx - 12, wy + 58), (wx + 2, wy + 74), (wx + 8, wy + 20)], fill=(*wax_d, 255), outline=(48, 14, 16, 255), width=3)
    draw.polygon([(wx + 8, wy + 18), (wx + 22, wy + 72), (wx + 36, wy + 54), (wx + 50, wy + 68), (wx + 28, wy + 16)], fill=(*wax_d, 255), outline=(48, 14, 16, 255), width=3)
    pts = []
    for k in range(18):
        a = k / 18.0 * math.tau
        rad = 42.0 + 4.5 * math.sin(k * 2.7)
        pts.append((wx + math.cos(a) * rad, wy + math.sin(a) * rad))
    draw.polygon(pts, fill=(*wax_d, 255), outline=(52, 18, 18, 255), width=4)
    draw.ellipse((wx - 28, wy - 28, wx + 28, wy + 28), fill=(*wax_h, 255), outline=(*wax_d, 255), width=4)
    _draw_star_glint(draw, wx, wy, 18, (255, 246, 218), alpha=240)
    im = Image.alpha_composite(im, ov)

    if rarity in ("rare", "very_rare", "legendary"):
        im = _composite_glow(im, aura, (256, 256), 220, opacity=0.36 if rarity == "rare" else 0.48)

    _SCROLL_BASE_CACHE[rarity] = im
    return im


def render_scroll_icon(spell_id: str | None, rarity: str = "common") -> Image.Image:
    """Composite a spell's ability icon cleanly inside a framed parchment scroll medallion."""
    im = _build_scroll_base(rarity).copy()
    draw = ImageDraw.Draw(im)
    cx, cy = 256, 256
    wax_d, wax_h, aura = _RARITY_WAX.get(rarity, _RARITY_WAX["common"])

    # Medallion frame centered on the parchment
    rad = 94
    draw.ellipse((cx - rad - 8, cy - rad - 8, cx + rad + 8, cy + rad + 8), fill=(82, 54, 30, 235))
    draw.ellipse((cx - rad - 4, cy - rad - 4, cx + rad + 4, cy + rad + 4), outline=(*wax_h, 235), width=5)

    if spell_id is None:
        # Generic arcane scroll sigil centerpiece
        draw.ellipse((cx - rad, cy - rad, cx + rad, cy + rad), fill=(46, 36, 52, 235))
        draw.ellipse((cx - 72, cy - 72, cx + 72, cy + 72), outline=(242, 206, 118, 220), width=4)
        tri1 = [(cx, cy - 68), (cx + 60, cy + 36), (cx - 60, cy + 36)]
        tri2 = [(cx, cy + 68), (cx + 60, cy - 36), (cx - 60, cy - 36)]
        draw.polygon(tri1, outline=(255, 222, 132, 230), width=5)
        draw.polygon(tri2, outline=(255, 222, 132, 230), width=5)
        _draw_star_glint(draw, cx, cy, 34, (255, 240, 178), alpha=245)
    else:
        ab_path = ABILITY_ICONS_DIR / f"{spell_id}.png"
        if ab_path.exists():
            ab = Image.open(ab_path).convert("RGBA")
            # Detect whether ability icon has transparent background or dark opaque background
            ab_arr = np.asarray(ab, dtype=np.float32)
            corner_a = float(ab_arr[0, 0, 3])
            is_transparent = corner_a < 32.0
            # Dark richly-tinted medallion backdrop so both bright & dark spell icons pop crisply!
            bg_col = (44, 34, 28, 235) if is_transparent else (18, 16, 20, 255)
            draw.ellipse((cx - rad, cy - rad, cx + rad, cy + rad), fill=bg_col)

            # Resize ability icon cleanly inside circular mask
            inner_d = rad * 2 - 6
            ab_rs = ab.resize((inner_d, inner_d), Image.Resampling.LANCZOS)
            mask = Image.new("L", (inner_d, inner_d), 0)
            ImageDraw.Draw(mask).ellipse((2, 2, inner_d - 2, inner_d - 2), fill=255)
            patch = Image.new("RGBA", (inner_d, inner_d), (0, 0, 0, 0))
            patch.paste(ab_rs, (0, 0), mask)
            im.alpha_composite(patch, (cx - inner_d // 2, cy - inner_d // 2))
            # Crisp inner brass ring over clipped edge
            draw = ImageDraw.Draw(im)
            draw.ellipse((cx - rad + 2, cy - rad + 2, cx + rad - 2, cy + rad - 2), outline=(218, 182, 108, 225), width=4)

    return _down_and_shadow(im)


# =============================================================================
# 6. MANIFEST UPDATE & CONTACT SHEET GENERATOR
# =============================================================================


def update_assets_index(generated: list[dict[str, str]]) -> tuple[int, int]:
    """Safely add/update ONLY `sprites/items/catalog/*` entries in `assets_index.json`."""
    idx = json.loads(ASSETS_INDEX_PATH.read_text(encoding="utf-8"))

    # Gather existing non-catalog ITEM_ICONS IDs to guarantee zero overwrites/collisions
    protected_ids: set[str] = set()
    for key, meta in idx.items():
        if key.startswith("sprites/items/catalog/"):
            continue
        for b in meta.get("frontend_bindings", []):
            if b.get("group") == "ITEM_ICONS":
                protected_ids.add(b["id"])

    added = 0
    updated = 0
    for rec in generated:
        icon_key = rec["icon_key"]
        if icon_key in protected_ids:
            raise RuntimeError(f"Refusing to collide with existing ITEM_ICONS id: {icon_key}")
        rel_key = f"sprites/items/catalog/{icon_key}.png"
        entry = {
            "description": rec["description"],
            "frame_size": [ICON_SIZE, ICON_SIZE],
            "frames": 1,
            "frontend_bindings": [
                {
                    "group": "ITEM_ICONS",
                    "id": icon_key,
                }
            ],
            "role": "item_icon",
            "status": "indexed",
            "type": "image",
        }
        if rel_key in idx:
            updated += 1
        else:
            added += 1
        idx[rel_key] = entry

    ASSETS_INDEX_PATH.write_text(json.dumps(idx, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return added, updated


def build_contact_sheet(icon_keys: list[str], out_path: Path, cols: int = 8, cell: int = 148) -> None:
    """Create a labeled contact sheet on dark BG3-style slots + checkerboard sample row."""
    rows = math.ceil(len(icon_keys) / cols)
    pad = 10
    label_h = 22
    w = cols * (cell + pad) + pad
    h = rows * (cell + label_h + pad) + pad
    sheet = Image.new("RGBA", (w, h), (22, 20, 18, 255))
    draw = ImageDraw.Draw(sheet)

    for i, key in enumerate(icon_keys):
        r, c = divmod(i, cols)
        x = pad + c * (cell + pad)
        y = pad + r * (cell + label_h + pad)
        # Checkerboard on first column to visually confirm crisp alpha transparency
        if c == 0:
            sq = 12
            for cy_i in range(0, cell, sq):
                for cx_i in range(0, cell, sq):
                    col = (46, 44, 42, 255) if ((cx_i // sq + cy_i // sq) % 2 == 0) else (66, 62, 58, 255)
                    draw.rectangle((x + cx_i, y + cy_i, min(x + cell, x + cx_i + sq), min(y + cell, y + cy_i + sq)), fill=col)
        else:
            draw.rounded_rectangle((x, y, x + cell, y + cell), radius=8, fill=(32, 29, 27, 255), outline=(72, 62, 50, 255), width=2)

        p = OUT_DIR / f"{key}.png"
        if p.exists():
            ic = Image.open(p).convert("RGBA").resize((cell - 12, cell - 12), Image.Resampling.LANCZOS)
            sheet.alpha_composite(ic, (x + 6, y + 6))
        draw.text((x + 4, y + cell + 4), key[:21], fill=(224, 214, 194, 255))

    out_path.parent.mkdir(parents=True, exist_ok=True)
    sheet.convert("RGB").save(out_path, format="PNG")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--contact-sheet", type=Path, default=None, help="Optional path to save sample visual contact sheet PNG")
    parser.add_argument("--no-index", action="store_true", help="Skip updating assets_index.json")
    parser.add_argument("--reuse-3d", action="store_true", help="Reuse existing 3D PNGs on disk when iterating on 2D/scroll icons")
    args = parser.parse_args()

    t0 = time.perf_counter()
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    reg = json.loads(REGISTRY_PATH.read_text(encoding="utf-8"))
    gear_data = json.loads(GEAR_JSON_PATH.read_text(encoding="utf-8"))
    spells_data = json.loads(SPELLS_PATH.read_text(encoding="utf-8"))["spells"]

    generated: list[dict[str, str]] = []
    counts = {"rendered_3d": 0, "tinted_3d": 0, "painted_2d": 0, "scroll": 0}

    # 1. Build all 243 canonical registry items
    for item in reg["items"]:
        icon_key = item["icon_key"]
        src = item["icon_source"]
        out_file = OUT_DIR / f"{icon_key}.png"
        if src in ("rendered_3d", "tinted_3d"):
            if args.reuse_3d and out_file.exists():
                counts[src] += 1
                generated.append(
                    {
                        "icon_key": icon_key,
                        "description": f"{item['name']} ({item['category']}, {item['rarity']}) 256x256 catalog item icon.",
                    }
                )
                continue
            img = render_3d_item(item, gear_data)
            counts[src] += 1
        elif src == "painted_2d":
            img = render_painted_2d(item)
            counts["painted_2d"] += 1
        else:
            raise ValueError(f"Unknown icon_source {src!r} for {item['id']}")

        assert img.size == (ICON_SIZE, ICON_SIZE) and img.mode == "RGBA"
        img.save(out_file, format="PNG", optimize=True)
        generated.append(
            {
                "icon_key": icon_key,
                "description": f"{item['name']} ({item['category']}, {item['rarity']}) 256x256 catalog item icon.",
            }
        )

    # 2. Build `scroll_generic` + curated L0–L9 Spell Scrolls
    gen_scroll = render_scroll_icon(None, rarity="common")
    gen_scroll.save(OUT_DIR / "scroll_generic.png", format="PNG", optimize=True)
    counts["scroll"] += 1
    generated.append(
        {
            "icon_key": "scroll_generic",
            "description": "Generic Spell Scroll fallback (scroll, common) 256x256 catalog item icon.",
        }
    )

    for sid in CURATED_SCROLL_SPELLS:
        if sid not in spells_data:
            continue
        info = spells_data[sid]
        lvl = int(info["level"])
        rarity = SCROLL_LEVEL_RARITY.get(lvl, "rare")
        icon_key = f"scroll_{sid}"
        s_img = render_scroll_icon(sid, rarity=rarity)
        s_img.save(OUT_DIR / f"{icon_key}.png", format="PNG", optimize=True)
        counts["scroll"] += 1
        generated.append(
            {
                "icon_key": icon_key,
                "description": f"Spell Scroll ({info['name']}, L{lvl}, {rarity}) 256x256 catalog item icon.",
            }
        )

    elapsed = time.perf_counter() - t0
    print(
        f"Generated {len(generated)} icons in {elapsed:.1f}s "
        f"(rendered_3d={counts['rendered_3d']}, tinted_3d={counts['tinted_3d']}, "
        f"painted_2d={counts['painted_2d']}, scroll={counts['scroll']})"
    )

    if not args.no_index:
        added, updated = update_assets_index(generated)
        print(f"Updated assets_index.json: added={added}, updated={updated}")

    if args.contact_sheet is not None:
        sample_keys = [
            # 3D mundane weapons & gear
            "longsword", "greataxe", "longbow", "light_crossbow", "spear", "staff_orrery", "shield_heater", "hooded_lantern",
            # Magic tinted weapons & shields
            "longsword_plus1", "longsword_plus2", "longsword_plus3", "flame_tongue_longsword",
            "frost_brand_longsword", "sun_blade", "javelin_of_lightning", "spellguard_shield",
            # Outfits, helms & cloaks
            "plate", "plate_plus2", "mithral_plate", "adamantine_plate",
            "isle_wizard_robe", "helm_barbute", "helm_of_telepathy", "cloak_of_the_tides",
            # More cloaks/heads/outfits + healing potions
            "cloak_of_protection", "cloak_crimson_war", "circlet_of_blasting", "headband_of_intellect",
            "item_potion_healing", "potion_greater_healing", "potion_superior_healing", "potion_supreme_healing",
            # Buff potions & flasks
            "potion_of_heroism", "potion_of_invisibility", "potion_of_invulnerability", "potion_of_speed",
            "potion_of_flying", "potion_of_fire_giant_strength", "alchemists_fire", "holy_water",
            # Rings, amulets, hands, belts, boots
            "ring_of_protection", "ring_of_resistance_fire", "ring_of_resistance_cold", "amulet_of_health",
            "gauntlets_of_ogre_power", "bracers_of_defense", "belt_of_fire_giant_strength", "winged_boots",
            # Wands, rod, wondrous, gear
            "wand_of_fireballs", "wand_of_lightning_bolts", "wand_of_web", "rod_of_resurrection",
            "pearl_of_viz_power", "sending_stones", "thieves_tools", "diamond_300gp",
            # Scrolls across all rarities
            "scroll_generic", "scroll_cure_wounds", "scroll_fireball", "scroll_lightning_bolt",
            "scroll_revivify", "scroll_cone_of_cold", "scroll_sunbeam", "scroll_wish",
        ]
        build_contact_sheet(sample_keys, args.contact_sheet, cols=8)
        print(f"Saved contact sheet: {args.contact_sheet}")


if __name__ == "__main__":
    main()
