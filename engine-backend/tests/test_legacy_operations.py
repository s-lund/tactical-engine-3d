"""Isolated unit & invariant tests for ``adventure/legacy_operations.py`` and Slice 1 fixture.

Verifies atomic transitions, rest boundaries, sun-shutter mechanics, Temple/Coven no-Cleric
restoration, strict SRD 5.2 scroll class disclosures, Rumor 13 lock, and fixture validation.
"""
from __future__ import annotations

from pathlib import Path
import random

import pytest

from adventure.legacy_operations import (
    LEGACY_K3_ROUTE_HOOKS,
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
    emit_k1_faction_hooks,
    observe_location,
    offer_commission,
    operate_sun_shutter,
    resolve_encounter,
    retreat_to_bluff_overlook,
    settle_commission,
    take_rest,
    temple_restore_max_hp,
    travel,
    validate_legacy_development_fixture,
)

REPO_ROOT = Path(__file__).resolve().parents[2]
FIXTURE_PATH = REPO_ROOT / "engine-backend/adventure/fixtures/development/blackmarsh_legacy_slice1.yaml"
TEXT_ROOT = REPO_ROOT / "content/text"


def _make_party(*, level: int = 5, gold: int = 1200, no_cleric: bool = False) -> LegacySlice1State:
    if no_cleric:
        heroes = [
            LegacyHeroState(
                id="garret", name="Garret", class_kit="fighter", level=level,
                hp=49, hp_max=49, strength=18, dexterity=14, athletics_proficient=True,
            ),
            LegacyHeroState(
                id="sable", name="Sable", class_kit="wizard", level=level,
                hp=34, hp_max=34, strength=8, dexterity=14,
            ),
            LegacyHeroState(
                id="pip", name="Pip", class_kit="bard", level=level,
                hp=38, hp_max=38, strength=10, dexterity=14,
            ),
            LegacyHeroState(
                id="cora", name="Cora", class_kit="rogue", level=level,
                hp=38, hp_max=38, strength=10, dexterity=18,
                thieves_tools_carried=True, thieves_tools_proficient=True,
            ),
        ]
    else:
        heroes = [
            LegacyHeroState(
                id="ada", name="Ada", class_kit="fighter", level=level,
                hp=49, hp_max=49, strength=18, dexterity=14, athletics_proficient=True,
            ),
            LegacyHeroState(
                id="ember", name="Ember", class_kit="sorcerer", level=level,
                hp=37, hp_max=37, strength=8, dexterity=14,
            ),
            LegacyHeroState(
                id="dawn", name="Dawn", class_kit="cleric", level=level,
                hp=38, hp_max=38, strength=14, dexterity=10,
            ),
            LegacyHeroState(
                id="shade", name="Shade", class_kit="rogue", level=level,
                hp=38, hp_max=38, strength=10, dexterity=18,
                thieves_tools_carried=True, thieves_tools_proficient=True,
            ),
        ]
    return LegacySlice1State(heroes=heroes, gold_gp=gold)


def test_development_fixture_validates_against_approved_text_catalog_and_creatures():
    raw = validate_legacy_development_fixture(FIXTURE_PATH, TEXT_ROOT)
    assert raw["id"] == "blackmarsh_legacy_slice1"
    assert raw["strict_locks"]["rumor_13_stays_false"] is True
    assert raw["strict_locks"]["slice_2_undercastle_deferred"] is True
    assert len(raw["encounters"]) == 5


def test_l5_warning_fires_for_l5_and_omits_for_l6():
    l5 = offer_commission(_make_party(level=5))
    assert "bml.mara.l5_warning" in l5.text_ids
    assert "bml.mara.rumor_caution" in l5.text_ids

    l6 = offer_commission(_make_party(level=6))
    assert "bml.mara.l5_warning" not in l6.text_ids
    assert "bml.mara.offer" in l6.text_ids


def test_rest_policy_short_at_bluff_long_only_at_town_inn():
    st = accept_commission(offer_commission(_make_party(level=5)).state).state
    st = travel(st, "loc.bmu.gate").state
    st = travel(st, "loc.bml.bluff_overlook").state

    # Simulate Life Drain reduction + HP loss
    st.heroes[1].hp_max -= 18
    st.heroes[1].hp_max_reduction = 18
    st.heroes[1].hp = 5

    # Long Rest strictly refused at 0918 Bluff Overlook
    with pytest.raises(ValueError, match="long_rest_requires_castle_blackmarsh_inn"):
        take_rest(st, "long")

    # Short Rest allowed at Bluff Overlook, heals HP up to reduced max, NEVER clears hp_max_reduction!
    sr = take_rest(st, "short")
    assert sr.clock_delta == 600
    assert sr.state.heroes[1].hp > 5
    assert sr.state.heroes[1].hp <= sr.state.heroes[1].hp_max
    assert sr.state.heroes[1].hp_max_reduction == 18

    # Return to Castle Blackmarsh Inn -> Long Rest restores full hp_max and clears hp_max_reduction!
    st = travel(sr.state, "loc.bmu.gate").state
    st = travel(st, "loc.bm.inn").state
    lr = take_rest(st, "long")
    assert lr.gold_delta == -10
    assert lr.details["hp_max_restored"] == 18
    assert lr.state.heroes[1].hp_max_reduction == 0
    assert lr.state.heroes[1].hp == 37


def test_sun_shutter_dc_drops_with_coven_intel_and_refuses_repeat():
    st = accept_commission(offer_commission(_make_party(level=6)).state).state
    st = travel(st, "loc.bmu.gate").state
    st = travel(st, "loc.bml.bluff_overlook").state
    st = travel(st, "loc.bml.gatehouse").state
    st = resolve_encounter(st, "encounter.bml.gatehouse").state
    st = travel(st, "loc.bml.barracks").state
    st = resolve_encounter(st, "encounter.bml.barracks").state
    st = travel(st, "loc.bml.sanctum").state

    # Without Coven intel, Sanctum shutter DC is 15
    res_no_intel = operate_sun_shutter(st, "shutter.bml.sanctum", "ada", "athletics", rng=random.Random(1))
    assert res_no_intel.details["dc"] == 15

    # With Coven intel, Sanctum shutter DC drops to 12!
    st_intel = st.model_copy(deep=True)
    st_intel.fact_coven_intel = True
    # Find deterministic seed that passes DC 12
    for s in range(1, 50):
        res = operate_sun_shutter(st_intel, "shutter.bml.sanctum", "shade", "thieves_tools", rng=random.Random(s))
        assert res.details["dc"] == 12
        if res.details["succeeded"]:
            assert "shutter.bml.sanctum" in res.state.open_shutters
            with pytest.raises(ValueError, match="shutter_already_open"):
                operate_sun_shutter(res.state, "shutter.bml.sanctum", "shade", "thieves_tools")
            break
    else:
        pytest.fail("Expected at least one passing seed for DC 12 thieves_tools check")


def test_no_cleric_temple_scroll_disclosures_and_paid_restoration():
    st = _make_party(level=6, gold=1200, no_cleric=True)
    st.heroes[1].hp_max -= 16
    st.heroes[1].hp_max_reduction = 16
    st.heroes[1].hp = 18

    # Paid Temple Greater Restoration works with ZERO Cleric in party!
    restored = temple_restore_max_hp(st, "sable")
    assert restored.gold_delta == -120
    assert restored.state.heroes[1].hp_max_reduction == 0
    assert restored.state.heroes[1].hp_max == 34

    # Refuses cleanly if no reduction remains (atomic no gold spend)
    with pytest.raises(ValueError, match="hero_has_no_hp_max_reduction"):
        temple_restore_max_hp(restored.state, "sable")

    # Wizard buys legal Sunbeam scroll (500 gp) -> buyer_can_cast_srd True
    sb = buy_temple_counter_scroll(restored.state, "sunbeam", "sable")
    assert sb.gold_delta == -500
    assert sb.details["buyer_can_cast_srd"] is True
    assert "sable" in sb.details["legal_party_casters"]

    # Buying Aura of Life scroll in a no-Cleric/no-Paladin party discloses exact SRD class-list truth
    aol = buy_temple_counter_scroll(sb.state, "aura_of_life", "sable")
    assert aol.details["buyer_can_cast_srd"] is False
    assert aol.details["legal_party_casters"] == []
    assert set(aol.details["srd_classes"]) == {"cleric", "paladin"}


def test_k3_route_hooks_are_pure_and_well_formed():
    assert len(LEGACY_K3_ROUTE_HOOKS) == 2
    dest_hexes = {h.destination_hex for h in LEGACY_K3_ROUTE_HOOKS}
    assert dest_hexes == {"blackmarsh.hex.0918", "blackmarsh.hex.1214"}
