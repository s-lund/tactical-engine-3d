"""Read-only validation of rich manifests, image headers, and mirrored bytes."""

import hashlib
import json
from pathlib import Path, PurePosixPath
import struct
import sys

ROOT = Path(__file__).resolve().parents[1]
PORTRAIT_BINDING_GROUPS = frozenset({"PORTRAITS", "NPC_PORTRAITS"})
BILLBOARD_BINDING_GROUPS = frozenset({"IDLE", "POSES", "TRUNK"})


def image_size(data):
    # Some legacy .png paths contain JPEG data; browsers sniff the signature too.
    if len(data) >= 24 and data[:8] == b"\x89PNG\r\n\x1a\n" and data[12:16] == b"IHDR":
        return struct.unpack(">II", data[16:24])
    if data[:2] == b"\xff\xd8":
        offset = 2
        while offset + 4 <= len(data):
            if data[offset] != 255:
                break
            while offset < len(data) and data[offset] == 255:
                offset += 1
            if offset >= len(data):
                break
            marker = data[offset]
            offset += 1
            if marker in (0xD9, 0xDA):
                break
            if marker == 0x01 or 0xD0 <= marker <= 0xD7:
                continue
            if offset + 2 > len(data):
                break
            length = int.from_bytes(data[offset:offset + 2], "big")
            if length < 2 or offset + length > len(data):
                break
            if marker in (0xC0, 0xC1, 0xC2, 0xC3, 0xC5, 0xC6, 0xC7,
                          0xC9, 0xCA, 0xCB, 0xCD, 0xCE, 0xCF) and length >= 8:
                height, width = struct.unpack(">HH", data[offset + 3:offset + 7])
                return width, height
            offset += length
    raise ValueError("unsupported or malformed image header (expected PNG or JPEG)")


def validate(root=ROOT):
    errors = []
    source = root / "assets"
    public = root / "map-visualizer/public/assets"
    manifests = []
    for path in (root / "assets_index.json", public / "assets_index.json"):
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            if not isinstance(data, dict) or not data:
                raise ValueError("expected a nonempty path-to-metadata object")
            manifests.append(data)
        except (OSError, ValueError) as exc:
            errors.append(f"{path}: {exc}")
    if len(manifests) != 2:
        return errors
    manifest = manifests[0]
    if manifest != manifests[1]:
        errors.append("Source and public assets_index.json differ; synchronize rich metadata.")
    for key, meta in manifest.items():
        relative = PurePosixPath(key)
        if relative.is_absolute() or ".." in relative.parts or "\\" in key or ":" in key:
            errors.append(f"Unsafe asset path: {key}")
            continue
        if not isinstance(meta, dict):
            errors.append(f"{key}: metadata must be an object")
            continue
        poses = meta.get("poses", {})
        if not isinstance(poses, dict):
            errors.append(f"{key}: poses must be an object")
            poses = {}
        for pose, target in poses.items():
            if not isinstance(target, str) or target not in manifest:
                errors.append(f"{key}: pose {pose} references an unindexed asset: {target}")
        bindings = meta.get("frontend_bindings", [])
        if isinstance(bindings, list):
            role = meta.get("role")
            for binding in bindings:
                if not isinstance(binding, dict):
                    continue
                group = binding.get("group")
                if role == "portrait" and group in BILLBOARD_BINDING_GROUPS:
                    errors.append(f"{key}: portrait asset must not bind to grid billboard group {group}")
                elif role == "portrait" and group not in PORTRAIT_BINDING_GROUPS:
                    errors.append(f"{key}: portrait asset must bind only to portrait groups, got {group}")
                elif group in PORTRAIT_BINDING_GROUPS and role != "portrait":
                    errors.append(f"{key}: portrait binding group {group} requires role 'portrait'")
        contents = []
        for base in (source, public):
            path = base / key
            try:
                data = path.read_bytes()
                contents.append(data)
                width, height = image_size(data)
                if not width or not height:
                    raise ValueError("zero-sized image")
                if "frames" in meta and "frame_size" in meta:
                    fw, fh = meta["frame_size"]
                    expected = (meta["frames"] * fw, fh)
                    if (width, height) != expected:
                        errors.append(f"{path}: {width}x{height}; manifest expects {expected}")
                if meta.get("role") == "portrait" and width * 4 != height * 3:
                    errors.append(f"{path}: portrait must have 3:4 aspect, got {width}x{height}")
            except (OSError, ValueError, TypeError) as exc:
                errors.append(f"{path}: {exc}")
        if len(contents) == 2 and hashlib.sha256(contents[0]).digest() != hashlib.sha256(contents[1]).digest():
            errors.append(f"{key}: source/public bytes differ; synchronize the intended asset.")
    return errors


if __name__ == "__main__":
    failures = validate()
    for failure in failures:
        print(f"ERROR: {failure}")
    print(f"Asset validation: {'FAILED' if failures else 'PASS'}")
    sys.exit(bool(failures))
