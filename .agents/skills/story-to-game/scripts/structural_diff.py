"""Compare adventure mechanics, ignoring only explicitly narrative scalar fields."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Any

import yaml

BACKEND = Path(__file__).resolve().parents[4] / "engine-backend"
if str(BACKEND) not in sys.path:
    sys.path.insert(0, str(BACKEND))

from adventure.text_assets import resolve_text_assets

NARRATIVE_KEYS = {
    "description_seed",
    "description",
    "hook",
    "text",
    "note",
    "intent",
    "line",
    "visibility_note",
    "epilogue",
    "difficulty_note",
}

MILL_BLEED = "eleven crossings"
DECLARATION_KEYS = {"quests", "locations", "actors", "encounters", "items", "flags",
                    "containers", "obstacles", "interactables", "clues", "gates", "dialogues"}


def _ids(node: Any, prefix: str = "") -> set[str]:
    found: set[str] = set()
    if isinstance(node, dict):
        node_id = node.get("id")
        if isinstance(node_id, str) and node_id:
            found.add(node_id)
        srd = node.get("srd_ref")
        if isinstance(srd, str) and srd:
            found.add(f"srd:{srd}")
        for key, value in node.items():
            if key in NARRATIVE_KEYS:
                continue
            found.update(_ids(value, f"{prefix}.{key}" if prefix else key))
    elif isinstance(node, list):
        for item in node:
            found.update(_ids(item, prefix))
    return found


def structural_ids(payload: dict[str, Any]) -> set[str]:
    return _ids(payload)


def mill_bleed(text: str) -> bool:
    return MILL_BLEED in text.lower()


def semantic_diff(candidate: Any, golden: Any, path: str = "$", *, _narrative: bool = False) -> list[str]:
    """Return precise missing/extra/changed paths; preserve executable list order.

    Root ID collections are declarations, so their order is irrelevant. Nested
    lists (especially effects and ordered outcomes) retain order and duplicates.
    Narrative keys only exempt strings/null, never nested executable content.
    """
    if _narrative and isinstance(candidate, (str, type(None))) and isinstance(golden, (str, type(None))):
        return []
    if type(candidate) is not type(golden):
        return [f"{path}: expected {golden!r}, got {candidate!r}"]
    if isinstance(golden, dict):
        differences = []
        for key in sorted(golden.keys() | candidate.keys(), key=str):
            child = f"{path}.{key}"
            if key not in candidate or key not in golden:
                value = golden[key] if key in golden else candidate[key]
                if key in NARRATIVE_KEYS and isinstance(value, (str, type(None))):
                    continue
                differences.append(f"{child}: {'missing' if key not in candidate else 'extra'} {value!r}")
            else:
                differences.extend(semantic_diff(candidate[key], golden[key], child, _narrative=key in NARRATIVE_KEYS))
        return differences
    if isinstance(golden, list):
        # Only top-level declaration tables may be reordered. Duplicate IDs
        # deliberately fall back to positional comparison instead of collapsing.
        def declarations(items):
            return (bool(items) and all(isinstance(v, dict) and isinstance(v.get("id"), str) for v in items)
                    and len({v["id"] for v in items}) == len(items))
        if path in {f"$.{key}" for key in DECLARATION_KEYS} and declarations(candidate) and declarations(golden):
            return semantic_diff({v["id"]: v for v in candidate}, {v["id"]: v for v in golden}, path)
        differences = []
        if len(candidate) != len(golden):
            differences.append(f"{path}: expected {len(golden)} entries, got {len(candidate)}")
        for index, (left, right) in enumerate(zip(candidate, golden)):
            differences.extend(semantic_diff(left, right, f"{path}[{index}]"))
        return differences
    return [] if candidate == golden else [f"{path}: expected {golden!r}, got {candidate!r}"]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("candidate", type=Path)
    parser.add_argument("golden", type=Path)
    args = parser.parse_args()
    raw = args.candidate.read_text(encoding="utf-8")
    if "hollowbeck" in args.golden.name.lower() and mill_bleed(raw):
        print("mill-bleed: Hollowbeck candidate contains 'eleven crossings'")
        return 1
    candidate = yaml.safe_load(raw)
    golden = yaml.safe_load(args.golden.read_text(encoding="utf-8"))
    if not isinstance(candidate, dict) or not isinstance(golden, dict):
        print("both files must be YAML mappings")
        return 1
    # Resolve only validated presentation references; executable structures still
    # compare exactly. Never exempt arbitrary dictionaries under narrative keys.
    candidate = resolve_text_assets(candidate)
    golden = resolve_text_assets(golden)
    if "hollowbeck" in args.golden.name.lower() and mill_bleed(yaml.safe_dump(candidate)):
        print("mill-bleed: Hollowbeck candidate text catalog contains 'eleven crossings'")
        return 1
    differences = semantic_diff(candidate, golden)
    if differences:
        for difference in differences:
            print(difference)
        return 1
    print("OK")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
