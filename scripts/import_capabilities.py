"""Machine-readable, exact-name requirements inventory for adventure import."""
import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "engine-backend"))
from adventure.srd_ref import SRD_CREATURE_KIND, SRD_ITEMS
from srd.abilities import ABILITIES
from capabilities import COSMETIC, PASSIVE_CONTEXT


def inventory():
    return {
        "schema_version": 1,
        "rules_source": "rules/SRD_CC_v5.2.1.pdf",
        "notice": (ROOT / "NOTICE").read_text(encoding="utf-8").strip(),
        "policy": "Exact references only. Unknown requirements require implementation or an explicitly reviewed adaptation. No nearest-name substitution.",
        "limitations": ["Curated adventure reference resolver; not a general stat-block reader.",
                        "Catalog resolver availability does not certify source fidelity, balance, or complete player journeys.",
                        "See docs/combat-engine-work.md for bounded cover, death saves, areas and tactical sight. Elevation overlays do not author heights; arbitrary stat blocks, area shapes and full subclasses are not certified."],
        "creatures": {name: {"kind": kind, "status": "curated-reference", "limitation": "Bounded engine creature sheet; does not certify every printed trait."} for name, kind in sorted(SRD_CREATURE_KIND.items())},
        "items": {name: {"status": "curated-reference", "limitation": "One-charge casting only; upcasting unavailable." if name == "Wand of Magic Missiles" else "Implemented healing consumable; party/personal ownership rules apply."} for name in sorted(SRD_ITEMS)},
        "abilities": {key: {"status": "passive/context" if key in PASSIVE_CONTEXT else "disabled" if a.disabled_reason else "presentation-only" if key in COSMETIC else "bounded-resolver", "limitation": PASSIVE_CONTEXT[key] + " Import requires review of the requested context." if key in PASSIVE_CONTEXT else a.disabled_reason or ("Cosmetic feedback only." if key in COSMETIC else "Class, level, resources and valid targets still restrict use.")} for key, a in sorted(ABILITIES.items())},
    }


def requirements_report(requirements):
    catalog = inventory()
    if not isinstance(requirements, dict) or set(requirements) - {"creatures", "items", "abilities"}:
        raise ValueError("Requirements must contain only creatures, items, abilities lists")
    result = []
    for category, names in requirements.items():
        if not isinstance(names, list) or not all(isinstance(n, str) for n in names):
            raise ValueError(f"{category} must be a list of exact names")
        for name in names:
            entry = catalog[category].get(name)
            result.append({"category": category, "reference": name, **(entry or {"status": "unresolved", "limitation": "No exact registered reference; implementation or reviewed adaptation required."})})
    # An implemented passive is not an arbitrary executable story operation.
    # Preserve the review gate until the import contract can express its context.
    return {"schema_version": 1, "requirements": result, "blocked": any(row["status"] in {"unresolved", "disabled", "presentation-only", "passive/context"} for row in result)}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true")
    parser.add_argument("--requirements", type=Path)
    args = parser.parse_args()
    if args.requirements:
        report = requirements_report(json.loads(args.requirements.read_text(encoding="utf-8")))
        print(json.dumps(report, indent=2))
        raise SystemExit(report["blocked"])
    target = ROOT / "docs/import-capabilities.json"
    expected = json.dumps(inventory(), indent=2, ensure_ascii=False) + "\n"
    if args.write:
        target.write_text(expected, encoding="utf-8")
    if not target.exists() or target.read_text(encoding="utf-8") != expected:
        raise SystemExit("Stale importer inventory; run scripts/import_capabilities.py --write")
    print("PASS: importer creature/item/ability inventory")
