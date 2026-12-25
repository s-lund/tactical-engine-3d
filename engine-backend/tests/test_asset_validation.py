"""The root asset gate must reject broken manifests with actionable paths."""

import importlib.util
import json
from pathlib import Path
import struct

import pytest

spec = importlib.util.spec_from_file_location(
    "validate_assets", Path(__file__).resolve().parents[2] / "scripts/validate_assets.py")
validator = importlib.util.module_from_spec(spec)
spec.loader.exec_module(validator)


def fixture(root, meta=None, image=None):
    key = "sprites/example.png"
    manifest = {key: meta if meta is not None else {"frames": 8, "frame_size": [256, 256]}}
    data = image if image is not None else b"\x89PNG\r\n\x1a\n" + struct.pack(">I", 13) + b"IHDR" + struct.pack(">II", 2048, 256)
    for base in (root / "assets", root / "map-visualizer/public/assets"):
        path = base / key
        path.parent.mkdir(parents=True)
        path.write_bytes(data)
    (root / "assets_index.json").write_text(json.dumps(manifest))
    (root / "map-visualizer/public/assets/assets_index.json").write_text(json.dumps(manifest))
    return key


def test_matching_sheet_headers_and_bytes_pass(tmp_path):
    fixture(tmp_path)
    assert validator.validate(tmp_path) == []


@pytest.mark.parametrize("damage,expected", [
    ("missing", "example.png"), ("bytes", "bytes differ"),
    ("manifest", "assets_index.json differ"),
])
def test_missing_and_divergent_copies_fail(tmp_path, damage, expected):
    key = fixture(tmp_path)
    public = tmp_path / "map-visualizer/public/assets"
    if damage == "missing":
        (tmp_path / "assets" / key).unlink()
    elif damage == "bytes":
        with (public / key).open("ab") as stream:
            stream.write(b"changed")
    else:
        (public / "assets_index.json").write_text(json.dumps({key: {}}))
    assert any(expected in error for error in validator.validate(tmp_path))


def test_dimensions_and_dangling_pose_fail(tmp_path):
    fixture(tmp_path, {"frames": 7, "frame_size": [256, 256], "poses": {"hit": "missing.png"}})
    errors = validator.validate(tmp_path)
    assert any("manifest expects" in error for error in errors)
    assert any("unindexed asset" in error for error in errors)


def test_legacy_jpeg_portrait_uses_content_dimensions(tmp_path):
    # SOI + baseline SOF header: dimensions 384x512, despite the .png path.
    data = b"\xff\xd8\xff\xc0" + struct.pack(">HBHHB", 8, 8, 512, 384, 0)
    fixture(tmp_path, {"role": "portrait"}, data)
    assert validator.validate(tmp_path) == []


def test_corrupt_header_fails(tmp_path):
    fixture(tmp_path, image=b"not an image")
    assert any("malformed image header" in error for error in validator.validate(tmp_path))


def test_portrait_and_billboard_bindings_cannot_cross(tmp_path):
    portrait_png = b"\x89PNG\r\n\x1a\n" + struct.pack(">I", 13) + b"IHDR" + struct.pack(">II", 384, 512)
    valid_root = tmp_path / "valid_portrait"
    fixture(
        valid_root,
        {"role": "portrait", "frontend_bindings": [{"group": "PORTRAITS", "id": "fighter"}]},
        portrait_png,
    )
    assert validator.validate(valid_root) == []

    bad_portrait_root = tmp_path / "portrait_to_idle"
    fixture(
        bad_portrait_root,
        {"role": "portrait", "frontend_bindings": [{"group": "IDLE", "id": "fighter"}]},
        portrait_png,
    )
    assert any("must not bind to grid billboard group IDLE" in err for err in validator.validate(bad_portrait_root))

    bad_sheet_root = tmp_path / "sheet_to_portrait"
    fixture(
        bad_sheet_root,
        {"frames": 8, "frame_size": [256, 256], "frontend_bindings": [{"group": "PORTRAITS", "id": "fighter"}]},
    )
    assert any("requires role 'portrait'" in err for err in validator.validate(bad_sheet_root))

    sync_spec = importlib.util.spec_from_file_location(
        "sync_assets", Path(__file__).resolve().parents[2] / "scripts/sync_assets.py"
    )
    sync_mod = importlib.util.module_from_spec(sync_spec)
    sync_spec.loader.exec_module(sync_mod)
    for case_root in (bad_sheet_root, bad_portrait_root):
        (case_root / "scripts").mkdir(exist_ok=True)
        (case_root / "scripts/asset_mapping_types.json").write_text(
            json.dumps({"IDLE": "Record<string, string>", "PORTRAITS": "Record<string, string>"}),
            encoding="utf-8",
        )
    with pytest.raises(ValueError, match="requires role 'portrait'"):
        sync_mod.outputs(bad_sheet_root)
    with pytest.raises(ValueError, match="cannot bind to non-portrait group IDLE"):
        sync_mod.outputs(bad_portrait_root)
