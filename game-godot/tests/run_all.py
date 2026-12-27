#!/usr/bin/env python3
"""Single entrypoint for the Godot 4.7.2 client test suite.

Usage:
    python game-godot/tests/run_all.py [--tier headless|parity|core|visual|packed|all]
    python game-godot/tests/run_all.py --only connection,playback,metric
    python game-godot/tests/run_all.py --list
    python game-godot/tests/run_all.py --dry-run

Tiers:
    headless  Core Godot headless checks (connection, playback, movements, demos, equipment, menus, metric)
    parity    Browser-vs-Godot parity checks (same_body, same_heroes, same_levels, same_sounds, same_choices, same_story, same_campaign)
    core      headless + parity (default)
    visual    Real-window Vulkan visual checks (live_gear, compare_ned -> tmp/visual-checks/godot-run-all/)
    packed    Standalone pack.py + packed.py checks (sandbox + hollowbeck:partial) in an external temp dir
    all       headless + parity + visual + packed
"""
from __future__ import annotations

import argparse
from dataclasses import dataclass
import glob
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time

HERE = Path(__file__).resolve().parent
GAME = HERE.parent
PROJECT = GAME.parent
BACKEND_VENV_PY = (
    PROJECT / "engine-backend/.venv/Scripts/python.exe"
    if os.name == "nt"
    else PROJECT / "engine-backend/.venv/bin/python"
)

TIERS: tuple[str, ...] = ("headless", "parity", "core", "visual", "packed", "all")


@dataclass(frozen=True)
class CheckSpec:
    name: str
    tier: str
    description: str
    requires_models: bool = False
    requires_heroes: bool = False
    requires_workshop: bool = False
    requires_psutil: bool = False


CHECKS: tuple[CheckSpec, ...] = (
    # headless (~3-4 min)
    CheckSpec("connection", "headless", "Session transport, 409 retry, idempotency, server crash restart"),
    CheckSpec("playback", "headless", "Walk/cancel/win/lose/auto-end-turn and attack hit timing across combatant models"),
    CheckSpec("movements", "headless", "Every animation clip of every delivered 3D model", requires_models=True),
    CheckSpec("demos", "headless", "All 77+ backend demonstrations open cleanly and stand on their tiles"),
    CheckSpec("equipment", "headless", "Step 8: 277 hand combinations, 18 holds, 4 armors, 12 classes x 3 bodies, set switching", requires_heroes=True),
    CheckSpec("menus", "headless", "Credits, menus, creator, appearance, keyboard, errors, restarts, and saves in one run"),
    CheckSpec("metric", "headless", "Metric unit conversion across server/story texts and 68+ wordings"),
    # parity (~8 min)
    CheckSpec("same_body", "parity", "8 custom heroes compared point-by-point with workshop-3d figure.js", requires_heroes=True, requires_workshop=True),
    CheckSpec("same_heroes", "parity", "12-class character creator + menus parity against browser components"),
    CheckSpec("same_levels", "parity", "12-class level-up & spell-choice parity against browser components"),
    CheckSpec("same_sounds", "parity", "2,400 mixed combat/step sound parity + stereo/mute checks"),
    CheckSpec("same_choices", "parity", "Battle controls, clicks, keys, previews & 92/92 demos/cases parity"),
    CheckSpec("same_story", "parity", "Drowned Mill & Hollowbeck WorldHUD/SiteMap/Equipment parity"),
    CheckSpec("same_campaign", "parity", "Blackmarsh districts, Herbarium, Borders, Legacy & B6 saves parity"),
    # visual (~1 min, requires real Vulkan window)
    CheckSpec("live_gear", "visual", "Live Vulkan Step 8 equipment playtest (sandbox, story swap, torch, drop)", requires_heroes=True),
    CheckSpec("compare_ned", "visual", "Live Vulkan 2D vs 3D side-by-side comparison render (npc_ned)", requires_models=True),
    # packed (~6 min, packs outside repo and runs standalone)
    CheckSpec("packed", "packed", "Standalone pack.py + packed.py (sandbox + Hollowbeck save/resume)", requires_psutil=True),
)

CHECK_BY_NAME: dict[str, CheckSpec] = {c.name: c for c in CHECKS}


def find_godot(explicit: str | None = None) -> str | None:
    candidates: list[str | None] = [
        explicit,
        os.environ.get("GODOT"),
        shutil.which("Godot_v4.7.2-stable_win64_console.exe"),
        shutil.which("godot_console"),
        shutil.which("godot"),
    ]
    local_app = os.environ.get("LOCALAPPDATA", "")
    if local_app:
        candidates.extend(
            sorted(
                glob.glob(
                    os.path.join(
                        local_app,
                        "Microsoft",
                        "WinGet",
                        "Packages",
                        "GodotEngine*",
                        "Godot*console.exe",
                    )
                ),
                reverse=True,
            )
        )
    for item in candidates:
        if item and os.path.exists(item):
            return item
    return None


def find_node() -> str:
    return shutil.which("node") or "node"


def find_backend_python() -> str:
    if BACKEND_VENV_PY.is_file():
        return str(BACKEND_VENV_PY)
    return sys.executable


def find_psutil_python() -> str | None:
    for candidate in (sys.executable, shutil.which("python"), str(BACKEND_VENV_PY)):
        if not candidate or not os.path.exists(candidate):
            continue
        probe = subprocess.run(
            [candidate, "-c", "import psutil"],
            capture_output=True,
            text=True,
        )
        if probe.returncode == 0:
            return candidate
    return None


def select_checks(tier: str, only_raw: list[str] | None = None) -> list[CheckSpec]:
    if only_raw:
        names: list[str] = []
        for token in only_raw:
            for part in token.split(","):
                name = part.strip()
                if name:
                    if name not in CHECK_BY_NAME:
                        valid = ", ".join(c.name for c in CHECKS)
                        raise ValueError(f"Unknown Godot check {name!r}; valid checks: {valid}")
                    if name not in names:
                        names.append(name)
        return [CHECK_BY_NAME[n] for n in names]

    allowed: set[str]
    if tier == "core":
        allowed = {"headless", "parity"}
    elif tier == "all":
        allowed = {"headless", "parity", "visual", "packed"}
    else:
        allowed = {tier}
    return [c for c in CHECKS if c.tier in allowed]


def skip_reason(spec: CheckSpec) -> str | None:
    if spec.requires_models and not (GAME / "models").is_dir():
        return "game-godot/models/ not present (run import_models.py)"
    if spec.requires_heroes and not (GAME / "heroes/heroes.json").is_file():
        return "game-godot/heroes/ not present (run import_bodies.py)"
    if spec.requires_workshop and not (PROJECT / "workshop-3d").is_dir():
        return "workshop-3d/ not present locally"
    if spec.requires_psutil and find_psutil_python() is None:
        return "psutil not available in Python"
    return None


def build_command(spec: CheckSpec, godot: str, visual_dir: Path) -> list[str]:
    node = find_node()
    be_py = find_backend_python()
    name = spec.name
    if name in ("connection", "playback", "movements", "demos"):
        return [godot, "--headless", "--path", str(GAME), "--script", f"res://tests/{name}.gd"]
    if name in ("equipment", "menus"):
        return [godot, "--headless", "--path", str(GAME), f"res://tests/{name}.tscn"]
    if name == "metric":
        return [be_py, str(HERE / "metric.py"), godot]
    if name.startswith("same_"):
        return [node, str(HERE / f"{name}.mjs"), godot]
    if name == "live_gear":
        out = visual_dir / "live_gear"
        data = visual_dir / "live_gear_data"
        return [
            godot,
            "--path",
            str(GAME),
            "--resolution",
            "1920x1080",
            "res://tests/live_gear.tscn",
            "--",
            "--data",
            str(data),
            "--out",
            str(out),
        ]
    if name == "compare_ned":
        return [
            godot,
            "--path",
            str(GAME),
            "res://scenes/compare.tscn",
            "--",
            "--kind",
            "npc_ned",
            "--shot",
            str(visual_dir / "compare_npc_ned.jpg"),
            "--light",
            "dusk",
        ]
    raise ValueError(f"Unsupported direct command check: {name}")


def run_packed(godot: str, *, dry_run: bool) -> bool:
    py = find_psutil_python() or sys.executable
    out_dir = Path(tempfile.gettempdir()) / f"tactical-packed-verify-{os.getpid()}"
    cmds = [
        ("pack.py", [py, str(GAME / "tools/pack.py"), str(out_dir), "--godot", godot]),
        ("packed.py (sandbox)", [py, str(HERE / "packed.py"), str(out_dir)]),
        (
            "packed.py (hollowbeck:partial)",
            [
                py,
                str(HERE / "packed.py"),
                str(out_dir),
                "--adventure",
                "hollowbeck:partial",
                "--pace",
                "6",
                "--limit",
                "1500",
            ],
        ),
    ]
    if dry_run:
        for label, cmd in cmds:
            print(f"[dry-run] {label}: {' '.join(cmd)}", flush=True)
        return True
    try:
        for label, cmd in cmds:
            print(f"\n--- Godot packed: {label} ---", flush=True)
            started = time.monotonic()
            proc = subprocess.run(cmd, cwd=PROJECT)
            elapsed = time.monotonic() - started
            ok = proc.returncode == 0
            print(f"{'PASS' if ok else 'FAIL'}: {label} ({elapsed:.1f}s)", flush=True)
            if not ok:
                return False
        return True
    finally:
        if out_dir.exists():
            shutil.rmtree(out_dir, ignore_errors=True)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument(
        "--tier",
        choices=TIERS,
        default="core",
        help="Suite tier to run when --only is not given (default: core = headless + parity).",
    )
    parser.add_argument(
        "--only",
        action="append",
        metavar="CHECK[,CHECK...]",
        help="Run only named Godot check(s) (comma-separated or repeated).",
    )
    parser.add_argument("--godot", default=None, help="Explicit path to Godot 4.7.2 console executable.")
    parser.add_argument(
        "--visual-out",
        type=Path,
        default=PROJECT / "tmp/visual-checks/godot-run-all",
        help="Output folder for visual-tier screenshots.",
    )
    parser.add_argument(
        "--strict-prereqs",
        action="store_true",
        help="Fail instead of skipping when optional local assets (models/, heroes/, workshop-3d/) are absent.",
    )
    parser.add_argument("--list", action="store_true", help="List available Godot checks and exit.")
    parser.add_argument("--dry-run", action="store_true", help="Print planned commands without executing them.")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.list:
        for spec in CHECKS:
            print(f"{spec.name:14s} [{spec.tier:8s}]  {spec.description}")
        return 0

    try:
        selected = select_checks(args.tier, args.only)
    except ValueError as exc:
        parser.error(str(exc))

    godot = find_godot(args.godot)
    if not godot:
        if args.dry_run:
            godot = "<godot-console>"
        else:
            print(
                "FAIL: Godot 4.7.2 console executable not found. Install via winget or pass --godot / set GODOT.",
                file=sys.stderr,
            )
            return 1

    visual_dir = args.visual_out.resolve()
    if not args.dry_run and any(c.tier == "visual" for c in selected):
        visual_dir.mkdir(parents=True, exist_ok=True)
        (visual_dir / "live_gear").mkdir(parents=True, exist_ok=True)
        (visual_dir / "live_gear_data").mkdir(parents=True, exist_ok=True)

    print(
        f"Godot runner: {len(selected)} check(s) selected "
        f"({'--only' if args.only else f'tier={args.tier}'}) using {godot}",
        flush=True,
    )

    overall = time.monotonic()
    passed: list[tuple[str, float]] = []
    skipped: list[tuple[str, str]] = []
    failed: list[tuple[str, float]] = []

    for spec in selected:
        reason = skip_reason(spec)
        if reason is not None:
            if args.strict_prereqs:
                print(f"FAIL: {spec.name} prerequisite missing: {reason}", flush=True)
                failed.append((spec.name, 0.0))
                continue
            print(f"SKIP: {spec.name} ({reason})", flush=True)
            skipped.append((spec.name, reason))
            continue

        started = time.monotonic()
        if spec.name == "packed":
            ok = run_packed(godot, dry_run=args.dry_run)
        else:
            cmd = build_command(spec, godot, visual_dir)
            if args.dry_run:
                print(f"[dry-run] {spec.name}: {' '.join(cmd)}", flush=True)
                ok = True
            else:
                print(f"\n--- Godot check: {spec.name} [{spec.tier}] ---", flush=True)
                proc = subprocess.run(cmd, cwd=PROJECT)
                ok = proc.returncode == 0
                elapsed = time.monotonic() - started
                print(f"{'PASS' if ok else 'FAIL'}: {spec.name} ({elapsed:.1f}s)", flush=True)
        elapsed = time.monotonic() - started
        if ok:
            passed.append((spec.name, elapsed))
        else:
            failed.append((spec.name, elapsed))

    total_elapsed = time.monotonic() - overall
    print("\n=== Godot test summary ===", flush=True)
    for name, sec in passed:
        print(f"  PASS  {name:14s} ({sec:5.1f}s)", flush=True)
    for name, reason in skipped:
        print(f"  SKIP  {name:14s} ({reason})", flush=True)
    for name, sec in failed:
        print(f"  FAIL  {name:14s} ({sec:5.1f}s)", flush=True)
    print(
        f"Total: {len(passed)} passed, {len(skipped)} skipped, {len(failed)} failed ({total_elapsed:.1f}s)",
        flush=True,
    )
    if not args.dry_run and any(c.tier == "visual" for c in selected):
        print(f"Visual screenshots saved under: {visual_dir} (inspect every PNG/JPG manually)", flush=True)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
