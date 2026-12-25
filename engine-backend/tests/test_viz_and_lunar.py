"""Tests for Blackmarsh Viz Economy (RTF L43–46, L133, L250–259, L386) & Lunar Calendar."""
from __future__ import annotations

import pytest

from adventure.lunar_calendar import (
    ROUNDS_PER_DAY,
    count_full_moons_crossed,
    full_moon_cycle_key,
    lunar_snapshot,
    rounds_to_advance_to_full_moon,
)
from adventure.viz_economy import (
    MAZARDAN_OFFER_GP,
    VIZ_CLUB_ENTRY_FEE_GP,
    VIZ_CRAFT_VALUE_GP,
    VizLedger,
    active_pillar_tier,
    craft_or_commission_with_viz,
    grant_viz,
    infuse_submerged_pillar,
    sell_viz_to_mazardan,
    spend_viz_for_spell,
    unlock_viz_club_access,
)


def test_viz_grants_are_idempotent_and_slotless_casting_scales_by_spell_level():
    ledger = VizLedger()
    ledger, added = grant_viz(ledger, source_id="src.1112", amount=6, form="imperial_crate")
    assert added == 6 and ledger.total_viz == 6
    # Repeat claim is a no-op
    ledger, added2 = grant_viz(ledger, source_id="src.1112", amount=6, form="imperial_crate")
    assert added2 == 0 and ledger.total_viz == 6

    # RTF L46: 1 Viz for L1, 2 for L2, 3 for L3
    ledger, cost = spend_viz_for_spell(ledger, spell_level=3, spell_id="water_breathing")
    assert cost == 3 and ledger.total_viz == 3 and ledger.spent_spell_casts == 1

    with pytest.raises(ValueError, match="insufficient_viz"):
        spend_viz_for_spell(ledger, spell_level=4, spell_id="freedom_of_movement")


def test_mazardan_200gp_offer_viz_club_and_100gp_crafting():
    ledger = VizLedger()
    ledger, _ = grant_viz(ledger, source_id="src.test", amount=10, form="iridescent_rock")

    # Rumor 7 partial truth: 200 gp/Viz, not 1,000 gp
    ledger, gp, note = sell_viz_to_mazardan(ledger, amount=2)
    assert gp == 2 * MAZARDAN_OFFER_GP == 400
    assert "200 gp/Viz" in note
    assert ledger.total_viz == 8

    # Craft +1 Piercing Reef Trident (600 gp) using 4 Viz (= 400 gp) + 200 gp top-up
    ledger, v_used, gp_used, spec = craft_or_commission_with_viz(
        ledger, item_id="trident_of_the_reef_plus1", viz_to_spend=4, party_gp=500
    )
    assert v_used == 4 and gp_used == 600 - 4 * VIZ_CRAFT_VALUE_GP == 200
    assert spec.item_id in ledger.permanent_items

    # Viz Club gated item fails before membership
    with pytest.raises(ValueError, match="viz_club_membership_required"):
        craft_or_commission_with_viz(ledger, item_id="cloak_of_the_tides", viz_to_spend=4, party_gp=2000)

    # Pay 1,000 gp non-member entrance fee (RTF L259)
    ledger, fee, _ = unlock_viz_club_access(ledger, party_gp=1500, by_invitation=False)
    assert fee == VIZ_CLUB_ENTRY_FEE_GP and ledger.viz_club_member

    ledger, v_used2, gp_used2, _ = craft_or_commission_with_viz(
        ledger, item_id="cloak_of_the_tides", viz_to_spend=4, party_gp=1000
    )
    assert v_used2 == 4 and gp_used2 == 800
    assert "cloak_of_the_tides" in ledger.permanent_items


def test_2410_six_submerged_pillars_progressive_tiers():
    ledger = VizLedger()
    ledger, _ = grant_viz(ledger, source_id="src.pillars", amount=6, form="moonlit_seashell")

    ledger, t1 = infuse_submerged_pillar(ledger, count=2, current_round=100)
    assert t1 is not None and t1.tier == 1 and t1.grants_water_breathing_blessing
    assert ledger.pillar_blessing_until_round > 100

    ledger, t2 = infuse_submerged_pillar(ledger, count=2, current_round=200)
    assert t2 is not None and t2.tier == 2 and t2.weakens_maelstrom_0909

    ledger, t3 = infuse_submerged_pillar(ledger, count=2, current_round=300)
    assert t3 is not None and t3.tier == 3 and t3.disrupts_skeleton_lattice_2714
    assert active_pillar_tier(6) == t3

    with pytest.raises(ValueError, match="all_six_pillars_already_infused"):
        infuse_submerged_pillar(ledger, count=1, current_round=400)


def test_lunar_calendar_28_day_cycle_and_full_moon_keys():
    snap0 = lunar_snapshot(0, offset_days=11)
    assert snap0.phase == "waxing_gibbous"
    assert not snap0.is_full_moon
    assert snap0.days_until_full_moon == 3
    assert full_moon_cycle_key("2114", 0, offset_days=11) is None

    adv = rounds_to_advance_to_full_moon(0, offset_days=11)
    assert adv == 3 * ROUNDS_PER_DAY
    snap_fm = lunar_snapshot(adv, offset_days=11)
    assert snap_fm.is_full_moon and snap_fm.illumination_pct == 100 and snap_fm.spring_tide
    key0 = full_moon_cycle_key("2114", adv, offset_days=11)
    assert key0 == "2114.full_moon.cycle_0"

    # Next Full Moon occurs 28 days later with distinct cycle key
    next_cycle_round = adv + 28 * ROUNDS_PER_DAY
    key1 = full_moon_cycle_key("2114", next_cycle_round, offset_days=11)
    assert key1 == "2114.full_moon.cycle_1"
    assert count_full_moons_crossed(0, next_cycle_round, offset_days=11) == 2
