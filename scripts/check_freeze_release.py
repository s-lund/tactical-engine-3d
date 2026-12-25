"""Check a frozen manifest together with its recorded, user-approved release.

The historical freeze file stays byte-identical. A release record names the
exact frozen hash of each released path; every other frozen path must still
match byte-for-byte. A release cannot add paths or disagree with the freeze.
A later release names the one it `supersedes` and must include all its paths.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]


def sha256_lf(path: Path) -> str:
    return hashlib.sha256(path.read_text(encoding="utf-8").encode("utf-8")).hexdigest()


def check(release_path: Path) -> list[str]:
    release = json.loads(release_path.read_text(encoding="utf-8"))
    freeze_path = ROOT / release["freeze"]
    freeze = json.loads(freeze_path.read_text(encoding="utf-8"))
    frozen = {row["path"]: row["sha256_lf"] for row in freeze["files"]}
    released = {row["path"]: row["sha256_lf"] for row in release["released"]}
    if not released or len(released) != len(release["released"]):
        raise ValueError("Release must name nonempty, unique paths")
    if "supersedes" in release:
        # A later release repeats every earlier released path with the same frozen hash.
        earlier = json.loads((ROOT / release["supersedes"]).read_text(encoding="utf-8"))
        if earlier["freeze"] != release["freeze"] or any(
                released.get(row["path"]) != row["sha256_lf"] for row in earlier["released"]):
            raise ValueError("Release must include the release it supersedes")
    for path, digest in released.items():
        if frozen.get(path) != digest:
            raise ValueError(f"Release does not match the frozen record: {path}")
    for path, digest in frozen.items():
        if path in released:
            continue
        target = (ROOT / path).resolve()
        if not target.is_relative_to(ROOT) or not target.is_file():
            raise ValueError(f"Freeze path missing or outside repository: {path}")
        if sha256_lf(target) != digest:
            raise ValueError(f"Frozen input changed: {path}; review/version, do not refresh blindly")
    return sorted(released)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("release", type=Path)
    args = parser.parse_args(argv)
    try:
        released = check(args.release)
    except (OSError, ValueError, KeyError) as exc:
        print(f"FAIL: {exc}")
        return 1
    print(f"PASS: frozen file hashes match except {len(released)} recorded release(s): {', '.join(released)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
