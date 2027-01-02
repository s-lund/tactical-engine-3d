#!/usr/bin/env python3
"""Audits content/items/registry.json against workshop-3d 3D assets and 2D item icons.

Generates docs/gear-parity.md showing:
- dedicated 3D models vs tinted stand-ins vs plain stand-ins vs icon-only items
- missing dedicated 3D models (worklist for future 3D asset waves)
- unwired playable 3D workshop outfits & held meshes ready to adopt (target: 0)
- intentionally excluded non-equipment / monster-overlay / captive-NPC workshop assets

Usage:
  uv run --project engine-backend --locked python scripts/gear_parity.py --write
  uv run --project engine-backend --locked python scripts/gear_parity.py --check
"""
from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REGISTRY_PATH = ROOT / "content/items/registry.json"
GEAR_JSON_PATH = ROOT / "workshop-3d/bodies/out/gear.json"
HELD_DIR = ROOT / "workshop-3d/bodies/out/held"
OUT_MD = ROOT / "docs/gear-parity.md"

# Intentionally non-equipment / partial monster-overlay / captive-NPC workshop sets.
# Keep separate from unwired playable gear so new player-wearable 3D gear surfaces immediately.
EXCLUDED_OUTFIT_SETS: dict[str, str] = {
    "arcane_cuffs": "Partial overlay (forearm cuffs only; no torso or leg garment)",
    "barrel_iron": "Monster-only partial overlay (living-barrel rusty pauldrons & vambraces only)",
    "basalt_guard": "Monster-only partial overlay (bare-body fire-elemental pieces; helm_basalt_horned wired standalone)",
    "brute_bonds": "Monster-only prisoner restraints (chained wrist shackles & tattered breeches)",
    "ember_guard": "Monster-only partial overlay (girdle & vambraces only; dressed version wired as salamander)",
    "golem_bonds": "Monster-only stitched flesh-golem restraints & wrist chains",
    "npc_hessian": "Captive NPC outfit (iron slave collar & wrist shackles)",
    "npc_ned": "Captive NPC outfit (iron slave collar & rope wrist binds)",
    "npc_sela": "Captive NPC dress (iron slave collar & rope wrist binds)",
    "npc_tam": "Captive NPC tunic (iron slave collar & rope wrist binds)",
    "tide_raider": "Monster-only sparse aquatic overlay (single strapped pauldron & kelp loincloth; bare chest/legs)",
    "wight": "Undead monster-only armor set with stowed bow",
    "wren": "Specific NPC barefoot ragged peasant dress",
    "zombie": "Undead monster-only bloodstained burial shift",
}

# Intentionally non-equipment held GLBs (ammunition & weapon-animation sub-parts).
EXCLUDED_HELD_MESHES: dict[str, str] = {
    "arrow": "Bow animation / ammunition projectile sub-part",
    "bolt": "Crossbow animation / ammunition projectile sub-part",
    "flail_ball": "Flail animated head sub-part",
    "goat_claw": "Crossbow goat's-foot reloading claw sub-part",
    "goat_lever": "Crossbow goat's-foot reloading lever sub-part",
}


def build_report() -> tuple[str, list[str]]:
    reg = json.loads(REGISTRY_PATH.read_text(encoding="utf-8"))
    items: list[dict] = reg["items"]
    gear_json = json.loads(GEAR_JSON_PATH.read_text(encoding="utf-8")) if GEAR_JSON_PATH.exists() else {"sets": {}, "pieces": {}, "items": {}}
    known_sets = set(gear_json.get("sets", {}).keys())
    known_pieces = set(gear_json.get("pieces", {}).keys())
    known_held = {p.stem for p in HELD_DIR.glob("*.glb")} if HELD_DIR.exists() else set()

    errors: list[str] = []
    used_sets: set[str] = set()
    used_held: set[str] = set()
    used_pieces: set[str] = set()

    status_counts = Counter()
    cat_counts = Counter()
    standins: list[dict] = []

    for row in items:
        status_counts[row["model_status"]] += 1
        cat_counts[row["category"]] += 1
        mref = row.get("mesh_ref") or {}
        kind, mid = mref.get("kind", "none"), mref.get("id")
        if kind == "outfit" and mid:
            used_sets.add(mid)
            if known_sets and mid not in known_sets:
                errors.append(f"{row['id']}: missing 3D outfit set '{mid}' in workshop-3d/bodies/out/gear.json")
            if mid in EXCLUDED_OUTFIT_SETS:
                errors.append(f"{row['id']}: outfit '{mid}' is wired in registry.json but still listed in EXCLUDED_OUTFIT_SETS")
        elif kind == "held" and mid:
            used_held.add(mid)
            if known_held and mid not in known_held:
                errors.append(f"{row['id']}: missing 3D held mesh '{mid}.glb' in workshop-3d/bodies/out/held/")
            if mid in EXCLUDED_HELD_MESHES:
                errors.append(f"{row['id']}: held mesh '{mid}' is wired in registry.json but still listed in EXCLUDED_HELD_MESHES")
        elif kind in {"head", "cloak"} and mid:
            used_pieces.add(mid)
            if known_pieces and mid not in known_pieces:
                errors.append(f"{row['id']}: missing 3D slot piece '{mid}' in workshop-3d/bodies/out/gear.json")
        if row["model_status"] in {"standin", "tinted_standin"}:
            standins.append(row)

    present_excluded_sets = sorted(known_sets & set(EXCLUDED_OUTFIT_SETS))
    present_excluded_held = sorted(known_held & set(EXCLUDED_HELD_MESHES))
    playable_sets = known_sets - set(EXCLUDED_OUTFIT_SETS)
    playable_held = known_held - set(EXCLUDED_HELD_MESHES)
    unwired_sets = sorted(playable_sets - used_sets)
    unwired_held = sorted(playable_held - used_held)
    waves_list = reg.get("waves") or []

    lines = [
        "# Gear, Magic Items & 3D Asset Parity Report",
        "",
        f"Generated from `content/items/registry.json` (`{reg.get('srd_pin')}`) by `scripts/gear_parity.py`.",
        "",
        "## Summary",
        "",
        f"- **Total registered items:** `{len(items)}` (plus dynamic L0–L9 `spell_scroll:<spell_id>` entries)",
        f"- **Active declarative waves:** " + (", ".join(f"`{w}`" for w in waves_list) if waves_list else "_none_"),
        f"- **3D model status:** dedicated `{status_counts['dedicated']}` · tinted stand-in `{status_counts['tinted_standin']}` · plain stand-in `{status_counts['standin']}` · 2D icon-only `{status_counts['icon_only']}`",
        f"- **Categories:** " + ", ".join(f"{k} `{v}`" for k, v in sorted(cat_counts.items())),
        f"- **Playable workshop 3D outfits wired / total:** `{len(used_sets)}` / `{len(playable_sets)}` (`{len(unwired_sets)}` unwired · `{len(present_excluded_sets)}` non-equipment excluded)",
        f"- **Playable workshop 3D held meshes wired / total:** `{len(used_held)}` / `{len(playable_held)}` (`{len(unwired_held)}` unwired · `{len(present_excluded_held)}` non-equipment excluded)",
        f"- **Workshop 3D standalone head/cloak pieces wired:** `{len(used_pieces)}`",
        "",
        "## Items Using Stand-In or Shader-Tinted 3D Models (Dedicated 3D Backlog)",
        "",
        "| Item ID | Name | Rarity | Status | Base 3D Mesh | Shader FX |",
        "| --- | --- | --- | --- | --- | --- |",
    ]
    for r in sorted(standins, key=lambda x: (x["category"], x["rarity"], x["id"])):
        mref = r["mesh_ref"]
        fx = r["shader_fx"].get("preset", "none")
        lines.append(
            f"| `{r['id']}` | {r['name']} | {r['rarity']} | `{r['model_status']}` | `{mref['kind']}:{mref['id']}` | `{fx}` |"
        )

    lines += [
        "",
        "## Unwired Playable Workshop 3D Assets Available for Future Waves",
        "",
        f"- **Unwired playable 3D outfit sets ({len(unwired_sets)}):** " + (", ".join(f"`{s}`" for s in unwired_sets) or "_none_"),
        f"- **Unwired playable 3D held meshes ({len(unwired_held)}):** " + (", ".join(f"`{h}`" for h in unwired_held) or "_none_"),
        "",
        "## Intentionally Excluded Non-Equipment / Monster / NPC Workshop Assets",
        "",
        "| Asset Kind | Workshop ID | Reason |",
        "| --- | --- | --- |",
    ]
    for s in present_excluded_sets:
        lines.append(f"| `outfit` | `{s}` | {EXCLUDED_OUTFIT_SETS[s]} |")
    for h in present_excluded_held:
        lines.append(f"| `held` | `{h}` | {EXCLUDED_HELD_MESHES[h]} |")
    lines.append("")
    return "\n".join(lines), errors


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--write", action="store_true")
    ap.add_argument("--check", action="store_true")
    args = ap.parse_args()
    text, errors = build_report()
    if errors:
        for e in errors:
            print("ERROR:", e, file=sys.stderr)
        return 1
    if args.write:
        OUT_MD.write_text(text, encoding="utf-8")
        print(f"Wrote {OUT_MD}")
        return 0
    if args.check:
        if not OUT_MD.exists() or OUT_MD.read_text(encoding="utf-8") != text:
            print("docs/gear-parity.md is stale; run python scripts/gear_parity.py --write", file=sys.stderr)
            return 1
        print("PASS: docs/gear-parity.md matches content/items/registry.json")
        return 0
    print(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
