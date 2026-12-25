"""Check reviewed text catalogs and ratchet supported inline adventure prose.

Use --inspect CATALOG to print fingerprints for a completed editorial review.
This command never approves text or refreshes the legacy allowance automatically.
"""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "engine-backend"))

from adventure.ir import AdventureIR
from adventure.text_assets import load_catalog, read_yaml, resolve_text_assets, walk_slots
from adventure.text_supplements import SUPPLEMENTS, load_supplement, load_supplemented


def inline_inventory(fixtures: Path) -> dict[str, str]:
    entries = {}
    for path in sorted(fixtures.glob("*.yaml")):
        for address, _, value in walk_slots(read_yaml(path)):
            if isinstance(value, str) and value.strip():
                entries[f"{path.stem}:{address}"] = hashlib.sha256(value.encode("utf-8")).hexdigest()
    return entries


def check(root: Path = ROOT) -> list[str]:
    errors = []
    catalogs = root / "content/text"
    fixtures = root / "engine-backend/adventure/fixtures"
    loaded = []
    for path in sorted(catalogs.glob("*.yaml")):
        try:
            catalog = load_catalog(path.stem, catalogs)
            loaded.append(catalog)
            for asset in catalog.assets:
                record = (root / asset.review.record).resolve()
                if not record.is_relative_to(root.resolve()) or not record.is_file():
                    errors.append(f"{asset.id}: missing local editorial review record")
        except (ValueError, OSError) as exc:
            errors.append(f"{path.name}: {exc}")
    # Reviewed supplements (BM17) add assets to a frozen catalog, never replace one.
    for path in sorted((catalogs / SUPPLEMENTS).glob("*.yaml")):
        try:
            layer = load_supplement(path.stem, catalogs)
            load_supplemented(layer.id, [path.stem], catalogs)
            for asset in layer.assets:
                record = (root / asset.review.record).resolve()
                if not record.is_relative_to(root.resolve()) or not record.is_file():
                    errors.append(f"{asset.id}: missing local editorial review record")
        except (ValueError, OSError) as exc:
            errors.append(f"{SUPPLEMENTS}/{path.name}: {exc}")
    # A speaker profile copied into several catalogs (for example Mara in the
    # opening and undercastle catalogs) must stay identical (BM12).
    from adventure.composition import speaker_profile_issues
    errors.extend(speaker_profile_issues(loaded))
    for path in sorted(fixtures.glob("*.yaml")):
        try:
            AdventureIR.model_validate(resolve_text_assets(read_yaml(path), catalogs))
        except (ValueError, OSError) as exc:
            errors.append(f"{path.name}: {exc}")
    allowed = json.loads((catalogs / "legacy-inline.json").read_text(encoding="utf-8"))
    actual = inline_inventory(fixtures)
    for key, digest in actual.items():
        if allowed.get(key) != digest:
            errors.append(f"{key}: new/changed inline text; migrate to a reviewed text asset")
    for key in allowed.keys() - actual.keys():
        errors.append(f"{key}: remove migrated/deleted text from legacy-inline.json")
    return errors


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--inspect", metavar="CATALOG", help="Print current review fingerprints; allow drafts")
    parser.add_argument("--supplement", action="store_true", help="--inspect names a text supplement")
    args = parser.parse_args()
    if args.inspect:
        catalog = (load_supplement(args.inspect, approved=False) if args.supplement
                   else load_catalog(args.inspect, approved=False))
        for asset in catalog.assets:
            print(f"{asset.id} {catalog.digest(asset)} {asset.review.status}")
        return 0
    errors = check()
    print("\n".join(errors) if errors else "PASS: reviewed text assets and legacy prose inventory")
    return bool(errors)


if __name__ == "__main__":
    raise SystemExit(main())
