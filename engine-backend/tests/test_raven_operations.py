"""Unit, mechanic & atomic-invariant tests for ``adventure/raven_operations.py`` and YAML fixtures.

Verifies:
1. Both ``blackmarsh_raven_slice1.yaml`` & ``blackmarsh_raven_slice2.yaml`` validate against
   the approved ``blackmarsh_raven`` text catalog and ``RAVEN_BY_ID`` creatures.
2. Wessex Keep (1602) Fire-gear shop enforces SRD 5.2 pricing, standing discount, stock, gold, & capacity.
3. Hook-triggered ``clock.bmr.hydra_drive`` stays dormant until field deployment, ticks strictly on
   committed rounds, escalates at 57,600 rounds, and defuses when 1905/1701 resolves.
4. Deterministic Rest boundaries, 1905 sabotage cooldowns, 1701 safe retreat & Fire seal, loot/zero-monster
   gear rules, non-hidden plot documents, optional Perception caches, and atomic failure invariance.
"""
from __future__ import annotations

from pathlib import Path
import random

import pytest

from adventure.raven_operations import (
    HYDRA_DRIVE_DEADLINE_ROUNDS,
    ROUNDS_PER_DAY,
    ROUNDS_PER_HOUR,
    ROUNDS_PER_LONG_REST,
    RavenHeroState,
    RavenSlice1State,
    RavenSlice2State,
    accept_slice1_commission,
    accept_slice2_commission,
    acquire_kinkaris_ledger,
    advance_slave_uprising,
    buy_wessex_supply,
    collect_cache,
    collect_document,
    deliver_document,
    observe_site,
    offer_slice1_commission,
    offer_slice2_commission,
    resolve_1701_hydra,
    resolve_1807_elana,
    resolve_1905_combat,
    resolve_1911_bateaters,
    resolve_2109_tribute_place,
    resolve_2207_bloodcrushers,
    retreat_from_hydra_cave,
    sabotage_1905_camp,
    settle_slice1_commission,
    split_raven_commanders,
    take_rest,
    travel,
    validate_raven_development_fixture,
)

REPO_ROOT = Path(__file__).resolve().parents[2]
SLICE1_YAML = REPO_ROOT / "engine-backend/adventure/fixtures/development/blackmarsh_raven_slice1.yaml"
SLICE2_YAML = REPO_ROOT / "engine-backend/adventure/fixtures/development/blackmarsh_raven_slice2.yaml"
TEXT_ROOT = REPO_ROOT / "content/text"


def _heroes(*, level: int = 6, no_fire_magic: bool = True) -> list[RavenHeroState]:
    return [
        RavenHeroState(
            id="garret",
            name="Garret",
            class_kit="fighter",
            level=level,
            hp=54,
            hp_max=54,
            strength=18,
            dexterity=14,
            athletics_proficient=True,
        ),
        RavenHeroState(
            id="kestrel",
            name="Kestrel",
            class_kit="ranger",
            level=level,
            hp=48,
            hp_max=48,
            strength=12,
            dexterity=18,
            wisdom=14,
            stealth_proficient=True,
            perception_proficient=True,
        ),
        RavenHeroState(
            id="dawn",
            name="Dawn",
            class_kit="cleric" if no_fire_magic else "wizard",
            level=level,
            hp=44,
            hp_max=44,
            strength=14,
            intelligence=18,
            wisdom=18,
            charisma=14,
            has_fire_magic=not no_fire_magic,
            persuasion_proficient=True,
        ),
        RavenHeroState(
            id="cora",
            name="Cora",
            class_kit="rogue",
            level=level,
            hp=44,
            hp_max=44,
            strength=10,
            dexterity=18,
            charisma=14,
            stealth_proficient=True,
            sleight_of_hand_proficient=True,
            perception_proficient=True,
            deception_proficient=True,
        ),
    ]


def _s1(*, level: int = 6, gold: int = 600, no_fire_magic: bool = True) -> RavenSlice1State:
    return RavenSlice1State(heroes=_heroes(level=level, no_fire_magic=no_fire_magic), gold_gp=gold)


def test_development_fixtures_validate_against_approved_text_and_creatures():
    s1 = validate_raven_development_fixture(SLICE1_YAML, TEXT_ROOT)
    s2 = validate_raven_development_fixture(SLICE2_YAML, TEXT_ROOT)
    assert s1["id"] == "blackmarsh_raven_slice1"
    assert s2["id"] == "blackmarsh_raven_slice2"
    assert s1["strict_locks"]["rumor_12_canonical_truth"] is True
    assert s1["strict_locks"]["rumor_13_stays_false"] is True
    assert s1["strict_locks"]["greywood_distinct_from_raven"] is True
    assert s2["strict_locks"]["scytheback_2105_intel_only_no_boss"] is True
    assert s2["three_lever_model"]["levers"] == [
        "tribute_chain_disrupted",
        "slave_uprising_ready",
        "raven_council_split",
    ]


def test_wessex_shop_fire_gear_standing_discount_capacity_and_scroll_rules():
    """Wessex counter enforces standing discounts, stock exhaustion, STR weight caps, and SRD scroll legality."""
    st = _s1(gold=600)
    # Cordial (+25 standing) -> 0.90x on 50 gp Alchemist's Fire = 45 gp
    res = buy_wessex_supply(st, "alchemists_fire", "garret")
    assert res.gp_delta == -45
    assert res.state.heroes[0].inventory["alchemists_fire"] == 1
    assert res.state.shop_stock["alchemists_fire"] == 5

    # Oil bundle (10 flasks for 1 SP each = 1 GP base, floored cleanly at 1 GP)
    res2 = buy_wessex_supply(res.state, "oil_bundle_10", "garret")
    assert res2.gp_delta == -1
    assert res2.state.heroes[0].inventory["oil_flask"] == 10

    # Torch bundle (10 torches for 1 GP)
    res3 = buy_wessex_supply(res2.state, "torch_bundle_10", "garret")
    assert res3.state.heroes[0].inventory["torch"] == 10

    # Carry capacity limit enforced strictly on low-STR hero (STR 10 -> 150 lb cap)
    heavy_cora = res3.state.model_copy(deep=True)
    heavy_cora.heroes[3].add_item("plate", 2)  # 130 lb used of 150 lb
    # Adding 3rd oil bundle (10 lb -> 140 lb) ok; 4th? Actually add 10-lb bundles up to limit:
    heavy_cora.heroes[3].add_item("chain_shirt", 1)  # 150 lb exact
    snap = heavy_cora.model_dump()
    with pytest.raises(ValueError, match="carry_capacity_exceeded:cora:oil_flask"):
        buy_wessex_supply(heavy_cora, "oil_bundle_10", "cora")
    assert heavy_cora.model_dump() == snap

    # Scroll class eligibility follows exact SRD 5.2 rules
    heroes = _heroes(no_fire_magic=True)
    assert heroes[0].can_cast_scroll("scroll_fireball") is False  # Fighter cannot cast Arcane Fireball scroll
    assert heroes[2].can_cast_scroll("scroll_fireball") is False  # Cleric cannot cast Fireball scroll
    wiz_party = _heroes(no_fire_magic=False)
    assert wiz_party[2].can_cast_scroll("scroll_fireball") is True
    assert wiz_party[2].can_cast_scroll("scroll_wall_of_fire") is True


def test_hook_triggered_hydra_drive_clock_and_rest_boundaries():
    """clock.bmr.hydra_drive stays dormant before field deployment, ticks strictly on rounds, and enforces rest rules."""
    st = _s1(gold=200)
    # Charter back and forth between Harbor and Wessex Keep pre-hook never starts drive clock!
    st = travel(st, "loc.bm.harbor").state
    assert st.clock_rounds == 4800
    assert st.hydra_drive_clock_status == "dormant"
    assert st.hydra_drive_elapsed_rounds == 0

    st = travel(st, "loc.bmr.wessex_keep").state
    st = accept_slice1_commission(offer_slice1_commission(st).state).state
    # Still at Wessex Keep preparation/Long Rest -> clock remains dormant!
    st = take_rest(st, "long").state
    assert st.hydra_drive_clock_status == "dormant"
    assert st.hydra_drive_elapsed_rounds == 0
    assert st.gold_gp == 190  # 10 gp keep hospitality before crisis settles

    # Deploying into 1905 Pine Ridge activates the hook-triggered clock!
    st_ridge = travel(st, "loc.bmr.rinisar_ridge")
    st = st_ridge.state
    assert st.hydra_drive_clock_status == "ticking"
    assert st.hydra_drive_elapsed_rounds == 3600

    # Ridge permits Short Rest (600 rounds) but refuses Long Rest
    st = take_rest(st, "short").state
    assert st.hydra_drive_elapsed_rounds == 3600 + ROUNDS_PER_HOUR
    snap = st.model_dump()
    with pytest.raises(ValueError, match="long_rest_requires_sanctuary"):
        take_rest(st, "long")
    assert st.model_dump() == snap

    # Entering 1701 Hydra Cave refuses both Short and Long Rest
    st = travel(st, "loc.bmr.hydra_approach").state
    st = travel(st, "loc.bmr.hydra_cave").state
    for kind in ("short", "long"):
        with pytest.raises(ValueError):
            take_rest(st, kind)

    # Simulate passing 4 days cleanly -> escalates without soft-locking!
    st_near_deadline = st.model_copy(deep=True)
    st_near_deadline.hydra_drive_elapsed_rounds = HYDRA_DRIVE_DEADLINE_ROUNDS - 500
    st_back = retreat_from_hydra_cave(st_near_deadline).state
    rested = take_rest(st_back, "short")
    assert rested.state.hydra_drive_clock_status == "escalated"
    assert "bmr.msg.clock_escalated" in rested.text_ids


def test_1905_sabotage_cooldown_1701_fire_seal_and_monster_zero_gear():
    """Verify sabotage cooldowns, oil fire alternative, fire seal requirements, and zero gear on Hydra."""
    st = accept_slice1_commission(offer_slice1_commission(_s1()).state).state
    st = buy_wessex_supply(st, "oil_bundle_10", "cora").state
    st = travel(st, "loc.bmr.rinisar_ridge").state

    # Find a seed that fails Garret's unproficient Stealth DC 14 sabotage attempt
    failed = None
    for seed in range(1, 50):
        probe = sabotage_1905_camp(st, "garret", "stealth", "full_rout", rng=random.Random(seed))
        if not probe.details["succeeded"]:
            failed = probe.state
            break
    assert failed is not None
    assert "sabotage_1905:garret" in failed.failed_cooldowns

    # Garret blocked until Short Rest; Cora with Stealth+Oil CAN try right away!
    with pytest.raises(ValueError, match="hero_must_short_rest_before_retry"):
        sabotage_1905_camp(failed, "garret", "stealth", "full_rout", rng=random.Random(2))

    # Find winning seed for Cora using oil_fire
    routed = None
    for seed in range(1, 50):
        probe = sabotage_1905_camp(failed, "cora", "oil_fire", "full_rout", rng=random.Random(seed))
        if probe.details["succeeded"]:
            routed = probe
            break
    assert routed is not None
    assert routed.xp_awarded == 3200
    assert routed.state.hydra_drive_clock_status == "defused"
    assert routed.state.fact_hydra_drive_broken is True
    assert routed.state.heroes[3].inventory["oil_flask"] == 9  # 1 oil consumed

    # Cannot double-clear or collect alerted combat XP afterward
    st_camp = travel(routed.state, "loc.bmr.rinisar_camp").state
    with pytest.raises(ValueError, match="1905_camp_already_resolved"):
        resolve_1905_combat(st_camp)

    # Dispatches rest openly (never hidden behind Perception)
    disp = collect_document(st_camp, "item.bmr.rinisar_dispatch", "cora")
    assert disp.state.heroes[3].inventory["item.bmr.rinisar_dispatch"] == 1

    # Enter 1701 Hydra Cave and resolve via direct combat -> Hydra drops ZERO manufactured gear
    st_cave = travel(travel(travel(disp.state, "loc.bmr.rinisar_ridge").state, "loc.bmr.hydra_approach").state, "loc.bmr.hydra_cave").state
    hydra_win = resolve_1701_hydra(st_cave, "combat", hp_damage_by_hero={"garret": 24})
    assert hydra_win.xp_awarded == 3900
    assert hydra_win.details["lootable_gear"] == []


def test_atomic_refusals_across_slice1_and_slice2():
    """Every illegal transition refuses cleanly without mutating the caller's state."""
    st = _s1(gold=10)
    snap = st.model_dump()
    with pytest.raises(ValueError, match="insufficient_gold_for_wessex_supply"):
        buy_wessex_supply(st, "alchemists_fire", "garret")
    assert st.model_dump() == snap

    # Sealed 1701 cave cannot be sealed before 1905 drive broken, and forbids bank cache once sealed
    st_ok = accept_slice1_commission(offer_slice1_commission(_s1(gold=500)).state).state
    st_ok = buy_wessex_supply(st_ok, "oil_bundle_10", "garret").state
    st_cave = travel(travel(st_ok, "loc.bmr.hydra_approach").state, "loc.bmr.hydra_cave").state
    with pytest.raises(ValueError, match="hydra_seal_requires_1905_drive_broken"):
        resolve_1701_hydra(st_cave, "fire_seal", hero_id="garret")

    # TPK guard rejects victory payout if all living heroes drop to 0 HP
    with pytest.raises(ValueError, match="party_defeated_no_victory_payout"):
        resolve_1701_hydra(
            st_cave,
            "combat",
            hp_damage_by_hero={"garret": 54, "kestrel": 48, "dawn": 44, "cora": 44},
        )

    # Slice 2 forced truce strictly requires >= 2 levers active!
    s2 = accept_slice2_commission(offer_slice2_commission(RavenSlice2State(heroes=_heroes(level=8), gold_gp=500)).state).state
    s2_sanctum = travel(travel(travel(s2, "loc.bmr.bateater_hollow").state, "loc.bmr.tribute_gate").state, "loc.bmr.raven_ravines").state
    s2_sanctum = travel(s2_sanctum, "loc.bmr.elana_sanctum").state
    snap2 = s2_sanctum.model_dump()
    with pytest.raises(ValueError, match="forced_truce_requires_at_least_two_active_levers"):
        resolve_1807_elana(s2_sanctum, "forced_truce")
    assert s2_sanctum.model_dump() == snap2

    # Standalone Slice 2 cannot walk from raven_ravines into dead-end rinisar_ridge without s1 charter!
    s2_ravines = travel(travel(travel(s2, "loc.bmr.bateater_hollow").state, "loc.bmr.tribute_gate").state, "loc.bmr.raven_ravines").state
    snap_rav = s2_ravines.model_dump()
    with pytest.raises(ValueError, match="route_locked:quest.bmr.hydra_crisis"):
        travel(s2_ravines, "loc.bmr.rinisar_ridge")
    assert s2_ravines.model_dump() == snap_rav

    # With both s1 and s2 active, rinisar_ridge <-> raven_ravines shortcut works cleanly.
    s2_both = s2_ravines.model_copy(update={"quest_hydra_crisis": "full"})
    s2_at_ridge = travel(s2_both, "loc.bmr.rinisar_ridge").state
    assert s2_at_ridge.location == "loc.bmr.rinisar_ridge"
    assert travel(s2_at_ridge, "loc.bmr.raven_ravines").state.location == "loc.bmr.raven_ravines"
