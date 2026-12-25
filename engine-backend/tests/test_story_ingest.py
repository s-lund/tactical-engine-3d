"""Ingest harness: Part 1 extract, structural diff, mill-bleed. No live LLM."""

from __future__ import annotations

import sys
from pathlib import Path

import yaml

from adventure.srd_ref import UnresolvedSrdRef, resolve_creature

REPO = Path(__file__).resolve().parents[2]
SCRIPTS = REPO / ".agents" / "skills" / "story-to-game" / "scripts"
sys.path.insert(0, str(SCRIPTS))

from extract_part import extract_part  # noqa: E402
from structural_diff import mill_bleed, structural_ids  # noqa: E402

MILL_STORY = REPO / "story" / "fixture-drowned-mill.md"
HOLLOW_STORY = REPO / "story" / "fixture-hollowbeck.md"
MILL_YAML = REPO / "engine-backend" / "adventure" / "fixtures" / "drowned_mill.yaml"
HOLLOW_YAML = REPO / "engine-backend" / "adventure" / "fixtures" / "hollowbeck.yaml"


def test_extract_part1_from_both_fixtures() -> None:
    mill = extract_part(MILL_STORY.read_text(encoding="utf-8"), 1)
    hollow = extract_part(HOLLOW_STORY.read_text(encoding="utf-8"), 1)
    assert mill.startswith("## PART 1")
    assert hollow.startswith("## PART 1")
    assert "ashgate" in mill.lower() or "mill" in mill.lower()
    assert "eleven crossings" not in hollow.lower()
    assert "bettan" in hollow.lower()


def test_golden_yaml_matches_itself() -> None:
    for path in (MILL_YAML, HOLLOW_YAML):
        payload = yaml.safe_load(path.read_text(encoding="utf-8"))
        ids = structural_ids(payload)
        assert ids == structural_ids(payload)
        assert "loc.tavern" in ids or path.name == "drowned_mill.yaml"
        if path.name == "hollowbeck.yaml":
            assert "loc.tavern" in ids
            assert "gate.mine_located" in ids


def test_missing_node_fails_structural_diff() -> None:
    payload = yaml.safe_load(HOLLOW_YAML.read_text(encoding="utf-8"))
    golden = structural_ids(payload)
    payload["locations"] = [
        loc for loc in payload["locations"] if loc.get("id") != "loc.tavern"
    ]
    missing = golden - structural_ids(payload)
    assert "loc.tavern" in missing


def test_mill_bleed_rejected_in_hollowbeck_candidate() -> None:
    raw = HOLLOW_YAML.read_text(encoding="utf-8")
    assert mill_bleed(raw) is False
    assert mill_bleed(raw + "\n# eleven crossings\n") is True


def test_bad_srd_ref_fails_loud() -> None:
    try:
        resolve_creature("Skelleton")
    except UnresolvedSrdRef as exc:
        assert "Skelleton" in str(exc)
    else:
        raise AssertionError("expected UnresolvedSrdRef")


def test_skeleton_srd_maps_to_burial_kind() -> None:
    assert resolve_creature("Skeleton") == "burial_skeleton"
