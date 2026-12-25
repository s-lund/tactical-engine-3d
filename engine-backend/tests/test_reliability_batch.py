"""Deterministic QA, queue transport, generated assets and import requirements."""
import json
from pathlib import Path
import random
import subprocess
import sys

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))
from demo_catalog import DEMO_METHODS
from game import GameSession, PendingMove, PendingCombat
from qa_fixtures import CASES, verify_case
from import_capabilities import requirements_report, inventory
from sync_assets import sync
from srd.dice import ScriptedRng


@pytest.mark.parametrize("name", sorted(DEMO_METHODS))
def test_every_catalog_demo_reproduces_complete_state(name):
    sessions = [GameSession(random.Random(193)) for _ in range(2)]
    for session in sessions:
        getattr(session, DEMO_METHODS[name])()
    assert sessions[0].to_state().model_dump() == sessions[1].to_state().model_dump()


@pytest.mark.parametrize("encounter", ["attacking", "defended", "stumble"])
@pytest.mark.parametrize("approach", ["N", "S", "E", "W"])
def test_seed_owns_entire_map_and_reset_sequence(encounter, approach):
    a, b = GameSession(random.Random(301)), GameSession(random.Random(301))
    for _ in range(3):
        assert a.reset(encounter=encounter, approach=approach).model_dump() == b.reset(encounter=encounter, approach=approach).model_dump()
    c = GameSession(random.Random(302))
    assert a.to_state().model_dump() != c.to_state().model_dump()


@pytest.mark.parametrize("name", CASES)
def test_named_expected_outcomes(name):
    verify_case(name)


def test_scripted_dice_survive_placement_unchanged():
    rng = ScriptedRng([20, 3])
    GameSession(rng)
    assert [rng.randint(1, 20), rng.randint(1, 6)] == [20, 3]


def test_queue_skips_invalid_events_and_copies_paths():
    session = GameSession(random.Random(3))
    path, facings = [(6, 12), (6, 11)], ["N"]
    session._queue_move("fighter-1", path, facings, cancellable=True)
    path.clear()
    facings.clear()
    first = session._pending.id
    assert session._playback_model().path[1].y == 11
    session._enqueue(PendingCombat(attacker_id="missing", defender_id="missing"))
    session._queue_move("fighter-1", [(6, 11), (6, 10)], ["N"], cancellable=False)
    with pytest.raises(ValueError, match="playback"):
        session._require_no_pending()
    # Settle the first real walk before activating the next segment. Interrupt
    # validation now rejects a queued segment whose origin was never reached.
    session._settle_move()
    assert isinstance(session._pending, PendingMove)
    assert session._pending.id > first
    assert not session._playback_queue


def test_import_reports_unknown_disabled_and_cosmetic_without_substitution():
    result = requirements_report({"creatures": ["Skeleton", "skeleton", "Skeleton Archer"], "abilities": ["fire_bolt", "thunderwave", "thaumaturgy"]})
    assert result["blocked"]
    assert [r["status"] for r in result["requirements"]] == ["curated-reference", "unresolved", "unresolved", "bounded-resolver", "bounded-resolver", "presentation-only"]
    assert inventory()["items"]["Wand of Magic Missiles"]["limitation"].startswith("One-charge")


def test_import_distinguishes_passives_without_certifying_story_context():
    result = requirements_report({"abilities": ["expertise", "scholar", "deft_explorer", "jack_of_all_trades"]})
    assert result["blocked"]  # Context review still required, not absent mechanics.
    assert all(row["status"] == "passive/context" for row in result["requirements"])
    assert all("implemented" in row["limitation"] for row in result["requirements"])
    assert not requirements_report({"abilities": ["fire_bolt"]})["blocked"]


def test_asset_generation_preserves_metadata_and_detects_drift(tmp_path):
    (tmp_path / "scripts").mkdir()
    (tmp_path / "scripts/asset_mapping_types.json").write_text('{"IDLE":"Record<string, string>"}')
    (tmp_path / "assets").mkdir()
    (tmp_path / "assets/a.png").write_bytes(b"source")
    manifest = {"a.png": {"notes": "Keep rich identity", "frontend_bindings": [{"group": "IDLE", "id": "example"}]}}
    source = tmp_path / "assets_index.json"
    source.write_text(json.dumps(manifest))
    before = source.read_bytes()
    assert len(sync(tmp_path, write=True)) == 3
    assert sync(tmp_path) == [] and source.read_bytes() == before
    (tmp_path / "map-visualizer/public/assets/a.png").write_bytes(b"broken")
    assert sync(tmp_path) == [str(Path("map-visualizer/public/assets/a.png"))]
    manifest["../escape.png"] = {}
    source.write_text(json.dumps(manifest))
    with pytest.raises(ValueError, match="Unsafe"):
        sync(tmp_path, write=True)
    assert (tmp_path / "map-visualizer/public/assets/a.png").read_bytes() == b"broken"


def test_full_decode_rejects_truncated_image_with_valid_header(tmp_path):
    source = next((ROOT / "assets").rglob("*.png"))
    broken = tmp_path / "broken.png"
    broken.write_bytes(source.read_bytes()[:32])
    result = subprocess.run(["node", str(ROOT / "scripts/decode_assets.cjs"), str(broken)], capture_output=True, text=True, timeout=30)
    assert result.returncode == 1 and "broken.png" in result.stderr
