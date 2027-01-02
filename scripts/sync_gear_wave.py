#!/usr/bin/env python3
"""One-command idempotent sync for declarative 3D gear waves (`content/items/waves/*.json`).

Runs the full drop-in gear wave pipeline in order:
  1. scripts/build_item_registry.py       -> validates & merges waves into content/items/registry.json
  2. scripts/build_item_icons.py          -> renders 256x256 3D/2D/scroll catalog icons & updates assets_index.json
  3. scripts/sync_assets.py --write       -> copies icons & regenerates map-visualizer/lib/generated-assets.ts
  4. scripts/gear_parity.py --write       -> refreshes docs/gear-parity.md parity & backlog report
  5. game-godot/tools/import_bodies.py --only shapes + game-godot/tools/import_art.py (unless --skip-godot)

Usage:
  uv run --project engine-backend --locked python scripts/sync_gear_wave.py
  uv run --project engine-backend --locked python scripts/sync_gear_wave.py --skip-godot
  uv run --project engine-backend --locked python scripts/sync_gear_wave.py --reuse-3d
"""
from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _has_imaging_deps(python_exe: str) -> bool:
    try:
        res = subprocess.run(
            [python_exe, "-c", "import PIL, numpy"],
            capture_output=True,
            text=True,
            timeout=15,
        )
        return res.returncode == 0
    except OSError:
        return False


def _resolve_imaging_python() -> str:
    """Locate a Python interpreter with Pillow + NumPy (supports main checkout & git worktrees)."""
    candidates: list[str] = [sys.executable]
    rel_venvs = (
        Path("mcp-skills/.venv/Scripts/python.exe"),
        Path("mcp-skills/.venv/bin/python"),
    )
    search_roots = [ROOT] + [p for p in ROOT.parents[:3]]
    for base in search_roots:
        for rel in rel_venvs:
            p = base / rel
            if p.is_file():
                candidates.append(str(p))
    for cmd in ("python", "python3"):
        found = shutil.which(cmd)
        if found:
            candidates.append(found)

    seen: set[str] = set()
    for exe in candidates:
        norm = str(Path(exe).resolve()) if Path(exe).exists() else exe
        if norm in seen:
            continue
        seen.add(norm)
        if _has_imaging_deps(exe):
            return exe
    raise RuntimeError(
        "No Python interpreter with Pillow and NumPy found for icon/Godot import steps. "
        "Install pillow & numpy or ensure mcp-skills/.venv is available."
    )


def _run_step(label: str, cmd: list[str], *, dry_run: bool = False) -> None:
    print(f"\n==> {label}", flush=True)
    print("    " + " ".join(cmd), flush=True)
    if dry_run:
        return
    t0 = time.perf_counter()
    res = subprocess.run(cmd, cwd=str(ROOT))
    if res.returncode != 0:
        raise SystemExit(f"FAILED ({res.returncode}) during: {label}")
    print(f"    OK ({time.perf_counter() - t0:.1f}s)", flush=True)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--skip-godot",
        action="store_true",
        help="Skip game-godot/tools/import_bodies.py and import_art.py (fast backend/browser iteration)",
    )
    parser.add_argument(
        "--no-godot-import",
        action="store_true",
        help="Pass --no-godot to import_bodies.py (builds heroes/*.bin & heroes.json without running godot --import)",
    )
    parser.add_argument(
        "--reuse-3d",
        action="store_true",
        help="Pass --reuse-3d to build_item_icons.py (reuses existing 3D PNGs on disk; only renders missing/new icons)",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Print planned pipeline commands without executing them",
    )
    args = parser.parse_args()

    backend_py = sys.executable
    imaging_py = backend_py if args.dry_run else _resolve_imaging_python()

    steps: list[tuple[str, list[str]]] = [
        (
            "1/5 Build canonical item registry (merging content/items/waves/*.json)",
            [backend_py, str(ROOT / "scripts/build_item_registry.py")],
        ),
        (
            "2/5 Render 256x256 item icons & update assets_index.json",
            [imaging_py, str(ROOT / "scripts/build_item_icons.py")] + (["--reuse-3d"] if args.reuse_3d else []),
        ),
        (
            "3/5 Sync public assets & frontend generated-assets.ts",
            [backend_py, str(ROOT / "scripts/sync_assets.py"), "--write"],
        ),
        (
            "4/5 Refresh docs/gear-parity.md parity report",
            [backend_py, str(ROOT / "scripts/gear_parity.py"), "--write"],
        ),
    ]

    if not args.skip_godot:
        import_bodies_cmd = [imaging_py, str(ROOT / "game-godot/tools/import_bodies.py"), "--only", "shapes"]
        if args.no_godot_import:
            import_bodies_cmd.append("--no-godot")
        steps.append(("5a/5 Import Godot 2D item icons & art", [imaging_py, str(ROOT / "game-godot/tools/import_art.py")]))
        steps.append(("5b/5 Import Godot 3D hero shapes, outfits, heads, cloaks & held gear (+ Godot import)", import_bodies_cmd))
    else:
        print("(--skip-godot enabled: skipping Godot import_bodies.py and import_art.py)")

    t_all = time.perf_counter()
    for label, cmd in steps:
        _run_step(label, cmd, dry_run=args.dry_run)

    print(f"\nGear wave sync complete in {time.perf_counter() - t_all:.1f}s.", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
