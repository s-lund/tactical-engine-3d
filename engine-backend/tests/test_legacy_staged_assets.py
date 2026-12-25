"""Asset integrity & sync checks for Blackmarsh L5+ combatant & scene packages.

Validates every integrated Legacy scene painting and all completed Blackmarsh L5+
combatant sprite packages (``darkheart_wraith``, ``wraith``, ``coven_warlock``,
``ochre_jelly``, ``black_pudding``) against ``assets_index.json``,
``map-visualizer/lib/generated-assets.ts``, and ``map-visualizer/public/assets/``
with pure stdlib PNG IHDR + SHA-256 verification.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import struct

REPO_ROOT = Path(__file__).resolve().parents[2]
PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"
PNG_COLOR_RGB = 2
PNG_COLOR_RGBA = 6


def _read_png_ihdr(path: Path) -> tuple[int, int, int, int]:
    data = path.read_bytes()
    assert data[:8] == PNG_SIGNATURE, f"{path} is not a valid PNG"
    chunk_len, chunk_type = struct.unpack(">I4s", data[8:16])
    assert chunk_type == b"IHDR" and chunk_len == 13, f"{path} malformed IHDR"
    width, height, bit_depth, color_type = struct.unpack(">IIBB", data[16:26])
    return width, height, bit_depth, color_type


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def test_integrated_scene_paintings_match_index_and_public_copies() -> None:
    manifest_path = REPO_ROOT / "assets/scenes/blackmarsh_legacy/proposed-bindings.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    assert manifest["status"] == "integrated"
    assert manifest["runtime_integrated"] is True
    assert manifest["public_assets_created"] is True

    index = json.loads((REPO_ROOT / "assets_index.json").read_text(encoding="utf-8"))
    assets = manifest["assets"]
    assert len(assets) == 6
    seen_locations: set[str] = set()
    for entry in assets:
        p = REPO_ROOT / entry["source_path"]
        assert p.is_file(), f"Missing scene {entry['source_path']}"
        width, height, bit_depth, color_type = _read_png_ihdr(p)
        assert (width, height) == (1536, 1024)
        assert bit_depth == 8 and color_type == PNG_COLOR_RGB
        expected_sha = _sha256(p)
        assert expected_sha == entry["sha256"]

        idx_key = entry["source_path"].removeprefix("assets/")
        assert idx_key in index and index[idx_key]["status"] == "indexed"
        pub = REPO_ROOT / "map-visualizer/public" / entry["source_path"]
        assert pub.is_file() and _sha256(pub) == expected_sha
        seen_locations.add(entry["proposed_consumer_location_id"])

    assert seen_locations == {
        "loc.bml.bluff_overlook",
        "loc.bml.gatehouse",
        "loc.bml.scriptorium",
        "loc.bml.sanctum",
        "site.bml.conclave",
        "loc.bml.coven_shrine",
    }


def test_darkheart_wraith_all_four_poses_and_portrait_synced_to_public() -> None:
    manifest_path = REPO_ROOT / "assets/sprites/enemies/darkheart_wraith/proposed-bindings.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    assert manifest["status"] == "integrated"
    assert manifest["runtime_integrated"] is True
    assert manifest["public_assets_created"] is True

    index = json.loads((REPO_ROOT / "assets_index.json").read_text(encoding="utf-8"))
    sheets = manifest["sheets"]
    assert set(sheets.keys()) == {"idle", "attack", "defend", "hit"}
    for pose, entry in sheets.items():
        p = REPO_ROOT / entry["source_path"]
        assert p.is_file(), f"Missing Darkheart {pose} sheet"
        width, height, bit_depth, color_type = _read_png_ihdr(p)
        assert (width, height) == (2048, 256)
        assert bit_depth == 8 and color_type == PNG_COLOR_RGBA
        assert entry["binary_alpha"] is True
        assert entry["check_sheet"] == "PASS"
        expected_sha = _sha256(p)
        assert expected_sha == entry["sha256"]

        idx_key = entry["source_path"].removeprefix("assets/")
        assert idx_key in index and index[idx_key]["kind"] == "darkheart_wraith"
        pub = REPO_ROOT / "map-visualizer/public" / entry["source_path"]
        assert pub.is_file() and _sha256(pub) == expected_sha

    raw_dir = REPO_ROOT / "assets/sprites/enemies/darkheart_wraith/raw_frames"
    directions = ["S", "SW", "W", "NW", "N", "NE", "E", "SE"]
    for pose in ("idle", "attack", "defend", "hit"):
        prefix = "darkheart_wraith" if pose == "idle" else f"darkheart_wraith_{pose}"
        for idx_i, direction in enumerate(directions):
            frame_path = raw_dir / f"{prefix}_{idx_i}_{direction}.png"
            assert frame_path.is_file(), f"Missing frame {frame_path.name}"
            width, height, bit_depth, color_type = _read_png_ihdr(frame_path)
            assert (width, height) == (256, 256)
            assert bit_depth == 8 and color_type == PNG_COLOR_RGBA

    portrait = manifest["portrait"]
    pp = REPO_ROOT / portrait["source_path"]
    assert pp.is_file()
    pw, ph, pbits, pcolor = _read_png_ihdr(pp)
    assert (pw, ph) == (384, 512) and pbits == 8 and pcolor == PNG_COLOR_RGB
    assert _sha256(pp) == portrait["sha256"]
    pub_p = REPO_ROOT / "map-visualizer/public" / portrait["source_path"]
    assert pub_p.is_file() and _sha256(pub_p) == portrait["sha256"]


def test_wraith_and_coven_warlock_all_four_poses_and_portraits_integrated() -> None:
    index = json.loads((REPO_ROOT / "assets_index.json").read_text(encoding="utf-8"))
    generated_ts = (REPO_ROOT / "map-visualizer/lib/generated-assets.ts").read_text(encoding="utf-8")
    directions = ["S", "SW", "W", "NW", "N", "NE", "E", "SE"]

    for key in ("wraith", "coven_warlock"):
        manifest_path = REPO_ROOT / f"assets/sprites/enemies/{key}/proposed-bindings.json"
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        assert manifest["status"] == "integrated"
        assert manifest["runtime_integrated"] is True
        assert manifest["public_assets_created"] is True

        sheets = manifest["sheets"]
        assert set(sheets.keys()) == {"idle", "attack", "defend", "hit"}
        for pose, entry in sheets.items():
            p = REPO_ROOT / entry["source_path"]
            assert p.is_file(), f"Missing {key} {pose} sheet"
            width, height, bit_depth, color_type = _read_png_ihdr(p)
            assert (width, height) == (2048, 256)
            assert bit_depth == 8 and color_type == PNG_COLOR_RGBA
            assert entry["binary_alpha"] is True
            assert entry["check_sheet"] == "PASS"
            expected_sha = _sha256(p)
            assert expected_sha == entry["sha256"]

            idx_key = entry["source_path"].removeprefix("assets/")
            assert idx_key in index and index[idx_key]["kind"] == key
            pub = REPO_ROOT / "map-visualizer/public" / entry["source_path"]
            assert pub.is_file() and _sha256(pub) == expected_sha

        raw_dir = REPO_ROOT / f"assets/sprites/enemies/{key}/raw_frames"
        for pose in ("idle", "attack", "defend", "hit"):
            prefix = key if pose == "idle" else f"{key}_{pose}"
            for idx_i, direction in enumerate(directions):
                frame_path = raw_dir / f"{prefix}_{idx_i}_{direction}.png"
                assert frame_path.is_file(), f"Missing frame {frame_path.name}"
                width, height, bit_depth, color_type = _read_png_ihdr(frame_path)
                assert (width, height) == (256, 256)
                assert bit_depth == 8 and color_type == PNG_COLOR_RGBA

        portrait = manifest["portrait"]
        pp = REPO_ROOT / portrait["source_path"]
        assert pp.is_file()
        pw, ph, pbits, pcolor = _read_png_ihdr(pp)
        assert (pw, ph) == (384, 512) and pbits == 8 and pcolor == PNG_COLOR_RGB
        expected_sha = _sha256(pp)
        assert expected_sha == portrait["sha256"]

        idx_p = portrait["source_path"].removeprefix("assets/")
        binding_groups = {b["group"] for b in index[idx_p]["frontend_bindings"]}
        assert {"NPC_PORTRAITS", "PORTRAITS"} <= binding_groups
        pub_p = REPO_ROOT / "map-visualizer/public" / portrait["source_path"]
        assert pub_p.is_file() and _sha256(pub_p) == expected_sha
        assert f'  "{key}":' in generated_ts


def test_borders_ooze_packages_ochre_jelly_and_black_pudding_integrated() -> None:
    index = json.loads((REPO_ROOT / "assets_index.json").read_text(encoding="utf-8"))
    generated_ts = (REPO_ROOT / "map-visualizer/lib/generated-assets.ts").read_text(encoding="utf-8")
    directions = ["S", "SW", "W", "NW", "N", "NE", "E", "SE"]

    for key in ("ochre_jelly", "black_pudding"):
        base_rel = f"sprites/enemies/{key}/{key}"
        for pose, suffix in (("idle", ""), ("attack", "_attack"), ("defend", "_defend"), ("hit", "_hit")):
            rel = f"{base_rel}/{key}{suffix}_spritesheet_2048x256.png"
            src = REPO_ROOT / "assets" / rel
            pub = REPO_ROOT / "map-visualizer/public/assets" / rel
            assert src.is_file() and pub.is_file()
            w, h, bits, color = _read_png_ihdr(src)
            assert (w, h) == (2048, 256) and bits == 8 and color == PNG_COLOR_RGBA
            assert _sha256(src) == _sha256(pub)
            assert rel in index and index[rel]["kind"] == key

        raw_dir = REPO_ROOT / "assets" / base_rel / "raw_frames"
        for pose in ("idle", "attack", "defend", "hit"):
            prefix = key if pose == "idle" else f"{key}_{pose}"
            for idx_i, direction in enumerate(directions):
                frame_path = raw_dir / f"{prefix}_{idx_i}_{direction}.png"
                assert frame_path.is_file(), f"Missing frame {frame_path.name}"
                w, h, bits, color = _read_png_ihdr(frame_path)
                assert (w, h) == (256, 256) and bits == 8 and color == PNG_COLOR_RGBA

        port_rel = f"sprites/portraits/{key}/{key}_portrait.png"
        src_p = REPO_ROOT / "assets" / port_rel
        pub_p = REPO_ROOT / "map-visualizer/public/assets" / port_rel
        assert src_p.is_file() and pub_p.is_file()
        pw, ph, pbits, pcolor = _read_png_ihdr(src_p)
        assert (pw, ph) == (384, 512) and pbits == 8 and pcolor == PNG_COLOR_RGB
        assert _sha256(src_p) == _sha256(pub_p)
        assert port_rel in index and index[port_rel]["frontend_bindings"] == [{"group": "PORTRAITS", "id": key}]
        assert f'  "{key}":' in generated_ts
