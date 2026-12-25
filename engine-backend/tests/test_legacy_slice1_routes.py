"""End-to-end deterministic route tests for Blackmarsh — Atacyl's Legacy Slice 1.

Exercises every scenario in ``docs/adventures/blackmarsh/legacy/EXPECTATIONS.json``:
- L5 Partial Reconnaissance + Safe Bluff Retreat + 1214 Peaceful Parley
- Full L6–7 Purge Route (exact 20,500 party XP, Rumor 13 disproved, Slice 2 vault hook, K1 hooks)
- Optional Hostile 1214 Confrontation (exact 2,000 XP parity, Coven services permanently closed)
- No-Cleric full journey with Life Drain, Short Rest retreat, Coven Marsh Restoration, and Marsh-Ward Charm
- Zero duplicate payouts, atomic refusals, and Rumor 13 strict falsehood
"""
from __future__ import annotations

import pytest

from adventure.legacy_operations import (
    LegacyHeroState,
    LegacySlice1State,
    accept_commission,
    activate_coven_ward_boon,
    collect_cache,
    collect_document,
    coven_marsh_restoration,
    coven_parley_pact,
    deliver_document,
    emit_k1_faction_hooks,
    observe_location,
    offer_commission,
    resolve_encounter,
    retreat_to_bluff_overlook,
    settle_commission,
    take_rest,
    travel,
)


def _quartet(level: int = 6, *, no_cleric: bool = False) -> LegacySlice1State:
    kits = (
        [("garret", "fighter"), ("sable", "wizard"), ("pip", "bard"), ("cora", "rogue")]
        if no_cleric
        else [("ada", "fighter"), ("ember", "sorcerer"), ("dawn", "cleric"), ("shade", "rogue")]
    )
    heroes = [
        LegacyHeroState(
            id=hid,
            name=hid.title(),
            class_kit=kit,
            level=level,
            hp=44,
            hp_max=44,
            strength=16,
            dexterity=16,
            athletics_proficient=(kit == "fighter"),
            thieves_tools_carried=(kit == "rogue"),
            thieves_tools_proficient=(kit == "rogue"),
        )
        for hid, kit in kits
    ]
    return LegacySlice1State(heroes=heroes, gold_gp=500)


def test_route_l5_partial_recon_and_safe_retreat():
    """L5 party earned after 0814 scouts 0918 outer ruins, withdraws safely, and settles Partial Recon."""
    st = _quartet(level=5)
    res = offer_commission(st)
    assert "bml.mara.l5_warning" in res.text_ids
    st = accept_commission(res.state).state

    st = travel(st, "loc.bmu.gate").state
    st = travel(st, "loc.bml.bluff_overlook").state
    st = observe_location(st).state
    st = travel(st, "loc.bml.gatehouse").state
    st = resolve_encounter(st, "encounter.bml.gatehouse", drain_by_hero={"ember": 11}).state
    st = observe_location(st).state

    # Safe withdrawal back to sunlit Bluff Overlook preserves Life Drain (no silent refill!)
    ret = retreat_to_bluff_overlook(st)
    assert ret.state.location == "loc.bml.bluff_overlook"
    assert ret.state.heroes[1].hp_max_reduction == 11

    # Return to Castle Blackmarsh & settle Partial Recon (150 gp + 1,500 XP)
    st = travel(ret.state, "loc.bmu.gate").state
    st = travel(st, "loc.bm.temple").state
    settled = settle_commission(st, "partial")
    assert settled.xp_awarded == 1500
    assert settled.gold_delta == 150
    assert settled.state.quest_conclave == "partial"
    assert settled.state.party_xp_earned == 1200 + 1500

    # Cannot re-settle for duplicate XP/gold
    with pytest.raises(ValueError, match="commission_not_active"):
        settle_commission(settled.state, "partial")


def test_route_full_purge_with_coven_alliance_exact_20500_xp_and_k1_hooks():
    """Full Slice 1 route (0918 + 1214 peaceful parley) hits exact 20,500 party XP & refutes Rumor 13."""
    st = _quartet(level=6)
    st = accept_commission(offer_commission(st).state).state

    # 1. Visit 1214 Surviving Coven first -> peaceful parley & anti-Darkheart pact (+2,000 XP)
    st = travel(st, "loc.bml.coven_landing").state
    st = travel(st, "loc.bml.coven_shrine").state
    assert st.quest_coven == "met"
    parley = coven_parley_pact(st)
    st = parley.state
    assert parley.xp_awarded == 2000
    assert st.quest_coven == "allied"
    assert st.fact_coven_intel is True
    assert st.fact_coven_ward_boon is True
    assert st.fact_rumor13_refuted is True

    # Cannot double-dip hostile Coven combat after peaceful parley!
    with pytest.raises(ValueError, match="coven_already_allied"):
        resolve_encounter(st, "encounter.bml.coven_shrine")

    # Return to hub and march to 0918 Bluff Overlook
    st = travel(st, "loc.bml.coven_landing").state
    st = travel(st, "loc.bm.temple").state
    st = travel(st, "loc.bmu.gate").state
    st = travel(st, "loc.bml.bluff_overlook").state
    st = observe_location(st).state

    # 2. Gatehouse (+1,200 XP)
    st = travel(st, "loc.bml.gatehouse").state
    st = resolve_encounter(st, "encounter.bml.gatehouse").state

    # 3. Scriptorium (+2,300 XP) + Conclave Ledger + Scriptorium Cache (140 gp)
    st = travel(st, "loc.bml.scriptorium").state
    st = resolve_encounter(st, "encounter.bml.scriptorium").state
    assert st.quest_ledger == "unavailable"
    st = collect_document(st, "item.bml.conclave_ledger", "ada").state
    assert st.quest_ledger == "active"
    st = collect_cache(st, "cache.bml.scriptorium", "shade").state

    # 4. Barracks (+3,200 XP)
    st = travel(st, "loc.bml.gatehouse").state
    st = travel(st, "loc.bml.barracks").state
    st = resolve_encounter(st, "encounter.bml.barracks").state

    # 5. Darkheart's War-Sanctum (+5,000 XP) protected by Elder Maren's Marsh-Ward Charm!
    st = travel(st, "loc.bml.sanctum").state
    st = activate_coven_ward_boon(st, "encounter.bml.darkheart").state
    dh = resolve_encounter(st, "encounter.bml.darkheart", drain_by_hero={"ember": 24})
    st = dh.state
    assert dh.details["ward_protected"] is True
    assert st.heroes[1].hp_max_reduction == 0  # Marsh-Ward Charm prevented drain!
    assert "bml.darkheart.challenge" in dh.text_ids

    # Collect Darkheart's Campaign Orders + Sanctum War-Chest (360 gp)
    st = collect_document(st, "item.bml.darkheart_orders", "ada").state
    assert st.quest_orders == "active"
    st = collect_cache(st, "cache.bml.sanctum", "ada").state

    # 6. Return to Castle Blackmarsh -> Deliver Ledger & Orders to Ilvaren, Settle Full Purge with Mara
    st = retreat_to_bluff_overlook(st).state
    st = travel(st, "loc.bmu.gate").state
    st = deliver_document(st, "item.bml.conclave_ledger").state
    st = deliver_document(st, "item.bml.darkheart_orders").state
    assert st.quest_ledger == "delivered"
    assert st.quest_orders == "delivered"
    assert st.fact_rumor13_refuted is True
    assert st.fact_slice2_vault_hook is True  # Slice 2 hook planted cleanly!

    st = travel(st, "loc.bm.temple").state
    final = settle_commission(st, "full").state
    assert final.quest_conclave == "full"
    # Exact full-route budget: 2000 + 1200 + 2300 + 3200 + 5000 + 1200 + 1600 + 4000 = 20,500 XP!
    assert final.party_xp_earned == 20500
    assert all(h.xp == 6750 + 5125 for h in final.heroes)

    # K1 handoff hooks cleanly report Rumor 13 disproved, 0918 cleared, 1214 allied, Rangers signal
    hooks = {h.key: h.status for h in emit_k1_faction_hooks(final)}
    assert hooks["blackmarsh.rumor.13"] == "disproved_false"
    assert hooks["blackmarsh.hex.0918"] == "cleared"
    assert hooks["blackmarsh.hex.1214"] == "allied"
    assert hooks["blackmarsh.faction.rangers"] == "bluff_threat_broken_report_ready"


def test_route_hostile_coven_parity_and_consequences():
    """Attacking 1214 yields exact 2,000 SRD XP parity + ward chest, permanently closing Coven aid."""
    st = _quartet(level=6)
    st = accept_commission(offer_commission(st).state).state
    st = travel(st, "loc.bml.coven_landing").state
    st = travel(st, "loc.bml.coven_shrine").state

    fight = resolve_encounter(st, "encounter.bml.coven_shrine")
    st = fight.state
    assert fight.xp_awarded == 2000
    assert st.quest_coven == "hostile_resolved"
    assert st.fact_rumor13_refuted is True
    assert st.fact_coven_intel is False
    assert st.fact_coven_ward_boon is False

    # Loot Coven ward chest (180 gp + Daylight & Greater Restoration scrolls)
    chest = collect_cache(st, "cache.bml.coven_chest", "ember")
    assert chest.gold_delta == 180
    assert "spell_scroll:daylight" in chest.state.heroes[1].carried_items
    assert "spell_scroll:greater_restoration" in chest.state.heroes[1].carried_items

    # Parley & Coven Marsh Restoration are permanently unavailable
    with pytest.raises(ValueError, match="coven_already_destroyed"):
        coven_parley_pact(chest.state)
    with pytest.raises(ValueError, match="coven_alliance_required"):
        coven_marsh_restoration(chest.state, "ember")


def test_route_no_cleric_drain_and_coven_marsh_restoration_loop():
    """No-Cleric party suffers real Life Drain in Barracks and recovers via 60 gp allied Coven restoration."""
    st = _quartet(level=6, no_cleric=True)
    st = accept_commission(offer_commission(st).state).state
    # Ally with 1214 Coven
    st = travel(st, "loc.bml.coven_landing").state
    st = travel(st, "loc.bml.coven_shrine").state
    st = coven_parley_pact(st).state
    # Short rest is allowed at allied Coven shrine
    st = take_rest(st, "short").state
    st = travel(st, "loc.bml.coven_landing").state
    st = travel(st, "loc.bm.temple").state
    st = travel(st, "loc.bmu.gate").state
    st = travel(st, "loc.bml.bluff_overlook").state
    st = travel(st, "loc.bml.gatehouse").state
    st = resolve_encounter(st, "encounter.bml.gatehouse").state
    st = travel(st, "loc.bml.barracks").state
    # Take real Wraith Life Drain on Wizard Sable (-22 max HP!)
    st = resolve_encounter(st, "encounter.bml.barracks", drain_by_hero={"sable": 22}).state
    assert st.heroes[1].hp_max == 22
    assert st.heroes[1].hp_max_reduction == 22

    # Retreat to Bluff Overlook -> return to 1214 Coven -> pay 60 gp for Coven Marsh Restoration!
    st = retreat_to_bluff_overlook(st).state
    st = travel(st, "loc.bmu.gate").state
    st = travel(st, "loc.bm.temple").state
    st = travel(st, "loc.bml.coven_landing").state
    st = travel(st, "loc.bml.coven_shrine").state
    restored = coven_marsh_restoration(st, "sable")
    assert restored.gold_delta == -60
    assert restored.state.heroes[1].hp_max == 44
    assert restored.state.heroes[1].hp_max_reduction == 0
