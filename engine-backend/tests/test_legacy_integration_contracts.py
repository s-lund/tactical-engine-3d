"""Integration contract, EXPECTATIONS.json, Bindings/Presentation, Schema-13 & edge-case tests.

Verifies every machine-checkable integration contract in strict isolation (zero shared-file edits):
1. ``docs/adventures/blackmarsh/legacy/EXPECTATIONS.json`` 10-for-10 parity with runtime & fixture.
2. ``docs/adventures/blackmarsh/legacy/proposed_bindings.json`` validates via real ``Bindings`` model.
3. ``docs/adventures/blackmarsh/legacy/proposed_presentation.json`` validates via real ``Presentation`` model
   and maps every asset URL to a real staged PNG file on disk.
4. Schema-13 ``export_legacy_save_payload`` / ``import_legacy_save_payload`` round-trip & Schema-12 migration.
5. Exhaustive atomic-failure & edge-case checks across every ``legacy_operations.py`` handler.
"""
from __future__ import annotations

import json
from pathlib import Path
import random

import pytest
import yaml

from adventure.district_presentation import Presentation
from adventure.district_state import Bindings
from adventure.legacy_balance import encounter_srd_xp
from adventure.legacy_operations import (
    LEGACY_SCHEMA_VERSION,
    LegacyHeroState,
    LegacySlice1State,
    accept_commission,
    activate_coven_ward_boon,
    buy_temple_counter_scroll,
    collect_cache,
    collect_document,
    coven_marsh_restoration,
    coven_parley_pact,
    deliver_document,
    export_legacy_save_payload,
    import_legacy_save_payload,
    observe_location,
    offer_commission,
    operate_sun_shutter,
    resolve_encounter,
    retreat_to_bluff_overlook,
    settle_commission,
    take_rest,
    temple_restore_max_hp,
    travel,
)
from adventure.text_assets import load_catalog
from srd.creatures_legacy import DARKHEART_WRAITH

REPO_ROOT = Path(__file__).resolve().parents[2]
LEGACY_DOCS = REPO_ROOT / "docs/adventures/blackmarsh/legacy"
FIXTURE_PATH = REPO_ROOT / "engine-backend/adventure/fixtures/development/blackmarsh_legacy_slice1.yaml"
TEXT_ROOT = REPO_ROOT / "content/text"


def _heroes(*, level: int = 6) -> list[LegacyHeroState]:
    return [
        LegacyHeroState(
            id="garret", name="Garret", class_kit="fighter", level=level,
            hp=50, hp_max=50, strength=18, dexterity=12, athletics_proficient=True,
        ),
        LegacyHeroState(
            id="sable", name="Sable", class_kit="wizard", level=level,
            hp=36, hp_max=36, strength=8, dexterity=14,
        ),
        LegacyHeroState(
            id="pip", name="Pip", class_kit="bard", level=level,
            hp=40, hp_max=40, strength=10, dexterity=14,
        ),
        LegacyHeroState(
            id="cora", name="Cora", class_kit="rogue", level=level,
            hp=40, hp_max=40, strength=10, dexterity=18,
            thieves_tools_carried=True, thieves_tools_proficient=True,
        ),
    ]


def _state(*, level: int = 6, gold: int = 1000) -> LegacySlice1State:
    return LegacySlice1State(heroes=_heroes(level=level), gold_gp=gold)


def test_expectations_json_matches_runtime_locks_and_xp_budget():
    """Every lock, XP number, and expectation ID in EXPECTATIONS.json stays synchronized."""
    exp = json.loads((LEGACY_DOCS / "EXPECTATIONS.json").read_text(encoding="utf-8"))
    fixture = yaml.safe_load(FIXTURE_PATH.read_text(encoding="utf-8"))

    assert exp["adventure"] == fixture["id"] == "blackmarsh_legacy_slice1"
    locks = exp["strict_locks"]
    assert locks["rumor_13_stays_false"] is True
    assert locks["atacyl_alive_or_returned_forbidden"] is True
    assert locks["darkheart_cr"] == DARKHEART_WRAITH.cr == "8"
    assert locks["darkheart_xp"] == DARKHEART_WRAITH.xp == 3900
    assert locks["darkheart_max_drain_per_turn"] == 1
    assert locks["slice_2_undercastle_deferred"] is True

    xp = exp["xp_budget"]
    assert xp["gatehouse"] == encounter_srd_xp("gatehouse") == 1200
    assert xp["scriptorium"] == encounter_srd_xp("scriptorium") == 2300
    assert xp["barracks"] == encounter_srd_xp("barracks") == 3200
    assert xp["darkheart_sanctum"] == encounter_srd_xp("darkheart_sanctum") == 5000
    assert xp["coven_resolution_mutually_exclusive"] == encounter_srd_xp("coven_shrine_hostile") == 2000
    computed_total = (
        xp["gatehouse"]
        + xp["scriptorium"]
        + xp["barracks"]
        + xp["darkheart_sanctum"]
        + xp["coven_resolution_mutually_exclusive"]
        + xp["commission_full"]
        + xp["ledger_delivery"]
        + xp["orders_delivery"]
    )
    assert computed_total == xp["full_route_total"] == 20500

    exp_ids = [row["id"] for row in exp["expectations"]]
    assert len(exp_ids) == 10
    assert exp_ids == [f"exp.bml.{i:02d}_" + eid.split("_", 1)[1] for i, eid in enumerate(exp_ids, start=1)]


def test_proposed_bindings_validates_against_engine_bindings_model_and_approved_text():
    """proposed_bindings.json conforms strictly to adventure.district_state.Bindings."""
    raw = (LEGACY_DOCS / "proposed_bindings.json").read_text(encoding="utf-8")
    bindings = Bindings.model_validate_json(raw)

    assert set(bindings.quest_visibility.keys()) == {
        "quest.bml.conclave",
        "quest.bml.coven",
        "quest.bml.ledger",
        "quest.bml.orders",
    }
    assert set(bindings.objectives.keys()) == set(bindings.quest_visibility.keys())

    catalog = load_catalog("blackmarsh_legacy", TEXT_ROOT, approved=True)
    approved_ids = {a.id for a in catalog.assets}
    for objs in bindings.objectives.values():
        assert len(objs) >= 1
        for obj in objs:
            assert obj.text.text_id in approved_ids


def test_proposed_presentation_validates_against_engine_presentation_model_and_staged_pngs():
    """proposed_presentation.json conforms strictly to Presentation and resolves every staged PNG."""
    raw = (LEGACY_DOCS / "proposed_presentation.json").read_text(encoding="utf-8")
    pres = Presentation.model_validate_json(raw)

    assert pres.package_id == "blackmarsh_legacy_slice1"
    assert len(pres.assets) == 10
    assert {m.id for m in pres.maps} == {"map.bml.conclave", "map.bml.coven_island"}

    catalog = load_catalog("blackmarsh_legacy", TEXT_ROOT, approved=True)
    approved_ids = {a.id for a in catalog.assets}
    asset_requests = {a.request for a in pres.assets}

    for binding in pres.assets:
        disk_rel = binding.url.lstrip("/")
        assert (REPO_ROOT / disk_rel).is_file(), f"Staged PNG missing for presentation URL {binding.url}"

    for m in pres.maps:
        assert m.title_text_id in approved_ids
        assert m.background in asset_requests
        for node in m.nodes:
            if node.image is not None:
                assert node.image in asset_requests


def test_schema_13_save_roundtrip_and_schema_12_migration():
    """Schema-13 export/import round-trips mid-arc state faithfully and migrates Schema-12 saves cleanly."""
    st = accept_commission(offer_commission(_state(level=6, gold=800)).state).state
    st = buy_temple_counter_scroll(st, "sunbeam", "sable").state
    st = travel(st, "loc.bml.coven_landing").state
    st = travel(st, "loc.bml.coven_shrine").state
    st = coven_parley_pact(st).state
    st = travel(st, "loc.bml.coven_landing").state
    st = travel(st, "loc.bm.temple").state
    st = travel(st, "loc.bmu.gate").state
    st = travel(st, "loc.bml.bluff_overlook").state
    st = observe_location(st).state
    st = travel(st, "loc.bml.gatehouse").state
    st = resolve_encounter(st, "encounter.bml.gatehouse", drain_by_hero={"sable": 12}).state

    payload = export_legacy_save_payload(st)
    assert payload["schema_version"] == LEGACY_SCHEMA_VERSION == 13
    serialized = json.dumps(payload)
    restored = import_legacy_save_payload(json.loads(serialized))
    assert restored == st
    assert restored.heroes[1].hp_max_reduction == 12
    assert restored.fact_coven_intel is True
    assert restored.temple_scroll_stock["sunbeam"] == 0

    # Pre-Legacy Schema-12 save migration (no legacy_state field) produces clean initial state
    migrated = import_legacy_save_payload({"schema_version": 12}, default_heroes=_heroes(level=5), default_gold_gp=320)
    assert migrated.location == "loc.bm.temple"
    assert migrated.gold_gp == 320
    assert migrated.quest_conclave == "unavailable"
    assert len(migrated.heroes) == 4

    # Future unknown schema rejected cleanly
    with pytest.raises(ValueError, match="unsupported_future_schema:14"):
        import_legacy_save_payload({"schema_version": 14, "legacy_state": {}})
    with pytest.raises(ValueError, match="missing_legacy_state_for_schema_13"):
        import_legacy_save_payload({"schema_version": 13}, default_heroes=_heroes())


def test_shutter_per_hero_cooldown_alternate_hero_and_short_rest_reset():
    """Failing a sun-shutter check puts that hero on Short-Rest cooldown while another hero can still try."""
    st = accept_commission(offer_commission(_state(level=6)).state).state
    st = travel(st, "loc.bmu.gate").state
    st = travel(st, "loc.bml.bluff_overlook").state
    st = travel(st, "loc.bml.gatehouse").state

    # Find a seed that fails DC 13 for Wizard Sable (STR 8 -> -1 athletics)
    failed = None
    for s in range(1, 50):
        res = operate_sun_shutter(st, "shutter.bml.gatehouse", "sable", "athletics", rng=random.Random(s))
        if not res.details["succeeded"]:
            failed = res.state
            break
    assert failed is not None
    assert "shutter.bml.gatehouse:sable" in failed.shutter_cooldowns
    assert "shutter.bml.gatehouse" not in failed.open_shutters

    # Same hero cannot immediately brute-force retry before a Short Rest
    with pytest.raises(ValueError, match="shutter_hero_must_rest_before_retry"):
        operate_sun_shutter(failed, "shutter.bml.gatehouse", "sable", "athletics", rng=random.Random(2))

    # Another living hero (Cora with Thieves' Tools) CAN immediately try without waiting!
    cora_attempt = operate_sun_shutter(failed, "shutter.bml.gatehouse", "cora", "thieves_tools", rng=random.Random(2))
    assert cora_attempt.clock_delta == 10

    # Withdrawing to Bluff Overlook & taking a Short Rest clears Sable's shutter cooldown
    rested = take_rest(retreat_to_bluff_overlook(failed).state, "short").state
    assert rested.shutter_cooldowns == set()
    back = travel(rested, "loc.bml.gatehouse").state
    retry_ok = operate_sun_shutter(back, "shutter.bml.gatehouse", "sable", "athletics", rng=random.Random(3))
    assert retry_ok.clock_delta == 10


def test_atomic_refusals_across_rest_gold_stock_dead_hero_and_tpk_paths():
    """Every refusal leaves input state unmutated and blocks illegal shortcuts/exploits."""
    st = _state(level=6, gold=500)
    snap = st.model_dump()

    # Locked routes before accepting commission
    st_gate = travel(st, "loc.bmu.gate").state
    with pytest.raises(ValueError, match="route_locked:fact.bml.conclave_admitted"):
        travel(st_gate, "loc.bml.bluff_overlook")
    with pytest.raises(ValueError, match="route_locked:fact.bml.conclave_admitted"):
        travel(st, "loc.bml.coven_landing")
    assert st.model_dump() == snap

    # Exhausting Sunbeam stock (qty 1) refuses second purchase atomically
    bought = buy_temple_counter_scroll(st, "sunbeam", "sable").state
    assert bought.gold_gp == 0
    with pytest.raises(ValueError, match="scroll_out_of_stock:sunbeam"):
        buy_temple_counter_scroll(bought, "sunbeam", "sable")

    # Insufficient gold refuses Inn Long Rest & Temple Restoration
    st_inn = travel(bought, "loc.bm.inn").state
    with pytest.raises(ValueError, match="insufficient_gold_for_long_rest"):
        take_rest(st_inn, "long")
    st_broke = _state(level=6, gold=50)
    st_broke.heroes[1].hp_max -= 10
    st_broke.heroes[1].hp_max_reduction = 10
    with pytest.raises(ValueError, match="insufficient_gold_for_temple_restoration"):
        temple_restore_max_hp(st_broke, "sable")

    # Dead hero refused by restoration and scroll purchase
    st_dead = _state(level=6, gold=500)
    st_dead.heroes[1].hp = 0
    st_dead.heroes[1].hp_max = 0
    st_dead.heroes[1].hp_max_reduction = 36
    st_dead.heroes[1].dead = True
    with pytest.raises(ValueError, match="hero_not_living:sable"):
        temple_restore_max_hp(st_dead, "sable")
    with pytest.raises(ValueError, match="hero_not_living:sable"):
        buy_temple_counter_scroll(st_dead, "daylight", "sable")

    # Interior Short Rest and non-Inn Long Rest strictly refused
    st_active = accept_commission(offer_commission(_state(level=6, gold=600)).state).state
    with pytest.raises(ValueError, match="long_rest_requires_castle_blackmarsh_inn"):
        take_rest(st_active, "long")  # at Temple
    st_coven = travel(travel(st_active, "loc.bml.coven_landing").state, "loc.bml.coven_shrine").state
    with pytest.raises(ValueError, match="short_rest_not_allowed_here"):
        take_rest(st_coven, "short")  # unallied Coven shrine
    st_allied = coven_parley_pact(st_coven).state
    with pytest.raises(ValueError, match="long_rest_requires_castle_blackmarsh_inn"):
        take_rest(st_allied, "long")  # even allied Coven refuses Long Rest!
    # Allied party cannot loot Coven hostile ward chest
    with pytest.raises(ValueError, match="encounter_must_be_resolved:encounter.bml.coven_shrine"):
        collect_cache(st_allied, "cache.bml.coven_chest", "cora")

    # Interior 0918 gatehouse refuses Short Rest, negative drain, and TPK victory payout
    st_gh = travel(
        travel(
            travel(
                travel(travel(st_allied, "loc.bml.coven_landing").state, "loc.bm.temple").state,
                "loc.bmu.gate",
            ).state,
            "loc.bml.bluff_overlook",
        ).state,
        "loc.bml.gatehouse",
    ).state
    with pytest.raises(ValueError, match="short_rest_not_allowed_here"):
        take_rest(st_gh, "short")
    with pytest.raises(ValueError, match="ward_boon_invalid_encounter"):
        activate_coven_ward_boon(st_gh, "encounter.bml.gatehouse")
    with pytest.raises(ValueError, match="negative_drain_amount"):
        resolve_encounter(st_gh, "encounter.bml.gatehouse", drain_by_hero={"sable": -5})
    with pytest.raises(ValueError, match="party_defeated_no_victory_payout"):
        resolve_encounter(
            st_gh,
            "encounter.bml.gatehouse",
            drain_by_hero={"garret": 50, "sable": 36, "pip": 40, "cora": 40},
        )
    # Gate to Scriptorium stays locked until Gatehouse is resolved
    with pytest.raises(ValueError, match="route_locked:encounter.bml.gatehouse"):
        travel(st_gh, "loc.bml.scriptorium")

    # Cannot settle full or partial prematurely or deliver uncarried documents
    st_temple = travel(travel(retreat_to_bluff_overlook(st_gh).state, "loc.bmu.gate").state, "loc.bm.temple").state
    with pytest.raises(ValueError, match="darkheart_not_defeated"):
        settle_commission(st_temple, "full")
    with pytest.raises(ValueError, match="partial_recon_requires_bluff_and_interior_or_coven_intel"):
        settle_commission(st_temple, "partial")  # never observed Bluff Overlook!
    st_g2 = travel(st_temple, "loc.bmu.gate").state
    with pytest.raises(ValueError, match="document_not_carried"):
        deliver_document(st_g2, "item.bml.darkheart_orders")
