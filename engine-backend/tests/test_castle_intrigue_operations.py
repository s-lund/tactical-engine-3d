"""Deterministic operations tests for Castle Blackmarsh Intrigue & Deeper Undercastle (L6–10)."""
from __future__ import annotations

import pytest

from adventure.castle_intrigue_operations import CastleIntrigueSession
from adventure.k1_factions import is_factual_gate_satisfied


def test_castle_intrigue_full_noncombat_path_exact_200k_xp_and_7_viz():
    """Full noncombat playthrough across all 6 establishments, 3 Grey Sea isles & 3 deep vaults yields exact 200,000 XP & 7 Shared Viz."""
    s = CastleIntrigueSession.new_slice1(party_gp=1500)
    assert "faction.bm.honorable_men" in s.state.k1_factions.standings
    assert s.state.location_id == "loc.bmci.merry_legs_hall"

    # Merry Legs hub
    s.hear_merry_legs_briefing()
    s.eavesdrop_honorable_men_alcove()
    assert s.state.party_xp == 14_000

    # Temple of Thoth
    s.travel_to("loc.bmci.temple_of_thoth")
    s.decipher_deep_vault_tally_thoth()
    assert is_factual_gate_satisfied(s.state.k1_factions, "fact.bmci.thoth_vault_translation")

    # Emporium of the Strange & Arcane
    s.travel_to("loc.bmci.emporium_arcane")
    s.consult_thil_emporium()

    # Abrams Wharves & Blackmarsh Company of Adventurers
    s.travel_to("loc.bmci.abrams_caravan_quarter")
    s.audit_thanes_caravan_ledger()
    s.charter_abrams_coaster()
    assert s.state.abrams_charter_active is True

    # Grey Sea Isles (Driftwood -> Thornbrush -> Sandstone)
    s.travel_to("loc.bmci.driftwood_isle")
    s.search_driftwood_shipwreck()
    assert s.state.royal_seal_recovered is True

    s.travel_to("loc.bmci.thornbrush_island")
    s.calm_thornbrush_boar_trails()

    s.travel_to("loc.bmci.sandstone_island")
    s.infiltrate_sandstone_chasms()
    assert s.state.viz_ledger.total_viz == 2
    assert s.state.slice2_unlocked is True

    # Return to town -> Temple of Thoth (authenticate Royal Seal) -> Honorable Men Cellar (parley)
    s.travel_to("loc.bmci.abrams_caravan_quarter")
    s.travel_to("loc.bmci.temple_of_thoth")
    s.authenticate_royal_seal_thoth()
    s.travel_to("loc.bmci.honorable_men_cellar")
    s.parley_honorable_men_cellar()
    assert s.state.party_xp == 80_000  # Exact Slice 1 L6->L8 budget!

    # Slice 2 — Deeper Undercastle beyond loc.bmu2.workroom
    s.travel_to("loc.bmci.temple_of_thoth")
    s.travel_to("loc.bmci.deep_vault_gallery")
    s.unseal_deep_vault_stair()
    s.bind_construct_gallery_passphrase()

    s.travel_to("loc.bmci.deep_vault_scriptorium")
    s.survey_blood_scriptorium()
    s.banish_scriptorium_mirror_daylight()
    assert s.state.viz_ledger.total_viz == 4

    s.travel_to("loc.bmci.deep_vault_crucible")
    s.inspect_crucible_plinth()
    assert is_factual_gate_satisfied(s.state.k1_factions, "fact.bmci.helmet_unconfirmed_empty_plinth")
    s.stabilize_crucible_shutdown()
    assert s.state.viz_ledger.total_viz == 7

    s.seal_civic_accord("civic_compact_amnesty")
    assert s.state.party_xp == 200_000  # Exact Slice 1 + Slice 2 L6->L10 budget!
    assert s.state.arc_debriefed is True

    # Snapshot round-trip
    restored = CastleIntrigueSession.from_snapshot_json(s.dump_snapshot_json())
    assert restored.state == s.state


def test_castle_intrigue_combat_path_100pct_xp_parity_and_supplies():
    """Combat resolution across all 6 fights achieves exact 100% XP parity with noncombat routes."""
    s = CastleIntrigueSession.new_slice1(party_gp=2500)
    s.hear_merry_legs_briefing()
    s.eavesdrop_honorable_men_alcove()
    s.travel_to("loc.bmci.temple_of_thoth")
    s.decipher_deep_vault_tally_thoth()
    s.buy_establishment_supply("antitoxin_tonic")
    s.arm_tactical_prep("antitoxin_tonic")
    assert s.state.antitoxin_armed is True

    s.travel_to("loc.bmci.emporium_arcane")
    s.consult_thil_emporium()
    s.buy_establishment_supply("alchemist_tinder")
    s.arm_tactical_prep("alchemist_tinder")

    s.travel_to("loc.bmci.abrams_caravan_quarter")
    s.audit_thanes_caravan_ledger()
    s.charter_abrams_coaster()
    s.travel_to("loc.bmci.driftwood_isle")
    s.search_driftwood_shipwreck()
    s.travel_to("loc.bmci.thornbrush_island")
    s.record_thornbrush_combat_victory()
    s.travel_to("loc.bmci.sandstone_island")
    s.record_sandstone_combat_victory()
    s.travel_to("loc.bmci.abrams_caravan_quarter")
    s.travel_to("loc.bmci.temple_of_thoth")
    s.authenticate_royal_seal_thoth()
    s.travel_to("loc.bmci.honorable_men_cellar")
    s.record_honorable_men_combat_victory()
    assert s.state.party_xp == 80_000

    s.travel_to("loc.bmci.merry_legs_hall")
    s.rest("long")
    s.travel_to("loc.bmci.deep_vault_gallery")
    s.unseal_deep_vault_stair()
    s.record_gallery_combat_victory()
    s.travel_to("loc.bmci.deep_vault_scriptorium")
    s.survey_blood_scriptorium()
    s.record_scriptorium_combat_victory()
    s.travel_to("loc.bmci.deep_vault_crucible")
    s.inspect_crucible_plinth()
    s.record_crucible_combat_victory()
    s.seal_civic_accord("council_and_thoth")
    assert s.state.party_xp == 200_000
    assert s.state.viz_ledger.total_viz == 7

    with pytest.raises(ValueError, match="civic_accord_already_sealed"):
        s.seal_civic_accord("council_and_thoth")
