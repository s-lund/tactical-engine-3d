"""End-to-end Blackmarsh campaign integration tests for Castle Blackmarsh Intrigue & Deeper Undercastle (L6–10).

Verifies:
- Unified RegionalArcRegistry registration, strict parameter rejection, zero direct storage coupling,
  and full AdapterComplianceSpec conformance
- Slice 1 -> Slice 2 promotion & Slice 2 preservation over Slice 1 re-entry
- Castle Blackmarsh hub hook (`hub:castle_intrigue:enter`)
- All 6 town establishments (Merry Legs Banquet Hall, Temple of Thoth, Emporium of the Strange &
  Arcane, Abrams Company, Blackmarsh Company of Adventurers, Company of Honorable Men + sole
  remaining source faction `faction.bm.honorable_men`)
- All 3 unkeyed Grey Sea islands (Driftwood Isle gold royal seal, Thornbrush Island thorny maze &
  boars, Sandstone Island Sheltered Bay smugglers +2 Viz & wax deep-vault key)
- Deeper Undercastle Slice 2 completing deferred `legacy/PLAN.md` follow-up (Construct Gallery,
  Sunken Blood-Scriptorium preserving Rumor 13 FALSE, Sealed Viz Crucible keeping the mind-control
  helmet unconfirmed, and Governor Tyrilas's Civic Accord at 200,000 party XP)
- 6-way bidirectional shared VizLedger sync across Smoking Bay, Western Wilds, Southern Frontier,
  Greywoods & Shire, Northeast Wilds, and Castle Intrigue (+7 Shared Viz)
- Real 3D tactical combat launch, Castle Intrigue prep buff application & clean post-battle cleanup
  (including Shadow Strength drain restoration), live Clay Golem (2x2) combat victory settlement,
  true SQLite restart, v8 snapshot decode, baseline-v1 downgrade refusal, and ?check=<kind> demos
  (`honorable_assassin`, `flesh_golem`, `vault_mimic`, `vampire_spawn`, `clay_golem`).
"""
from __future__ import annotations

from pathlib import Path

import pytest

from adventure import district_state as ds
from adventure.campaign_regions import decode_regional_snapshot_json
from adventure.campaign_store import CampaignStore
import campaign_api
import campaign_api_models as m
from campaign_arc_contract import (
    ArcCombatResultInput,
    ArcCombatSetupRequest,
    ArcCommandRequest,
    ArcEntryRequest,
    ArcSliceSnapshot,
)
import campaign_arcs as ca
import campaign_arcs_castle_intrigue as ci_mod
import campaign_manual_saves as manual
import campaign_packages
from campaign_player import PlayerCampaignSession, project
from game import GameSession
from models import CharacterDraft
from srd.character import finalize_character, unit_from_character
from srd.magic_initiate import owned_spell_ids
from srd.spell_access import recommended
from test_campaign_adapter_contract import (
    AdapterComplianceSpec,
    assert_adapter_compliance,
    make_test_shared_resources,
)


def _make_l6_campaign(tmp_path: Path) -> tuple[PlayerCampaignSession, CampaignStore]:
    ir, catalog, bindings, _ = campaign_packages.package()
    store = CampaignStore(tmp_path)
    units = {}
    records = {}
    specs = [
        ("hero-fighter", "Aldric", "fighter", "champion", "soldier"),
        ("hero-cleric", "Bryn", "cleric", "life_domain", "acolyte"),
        ("hero-mage", "Lyra", "wizard", "evoker", "sage"),
        ("hero-rogue", "Tamsin", "rogue", "thief", "criminal"),
    ]
    for idx, (uid, name, cls_id, sub, bg) in enumerate(specs):
        rec = finalize_character(
            CharacterDraft(name=name, species_id="human", background_id=bg, class_id=cls_id),
            character_id=uid,
        )
        rec.class_level = 6
        rec.subclass = sub
        rec.hp = rec.hp_max = 60 if cls_id == "fighter" else 48
        rec.xp = 14_000
        rec.gold_gp = 3_500 if idx == 0 else 0
        if cls_id in {"cleric", "wizard"}:
            probe = unit_from_character(rec, (0, 0), "N", unit_id=uid)
            rec.spell_selection = recommended(
                cls_id,
                level=6,
                divine_order=rec.divine_order,
                primal_order=rec.primal_order,
                excluded_spells=owned_spell_ids(probe),
            )
            rec.spell_selection_level = 6
        records[uid] = rec
        u = unit_from_character(rec, (0, 0), "N", unit_id=uid)
        u.hp = u.hp_max = rec.hp_max
        units[uid] = u
    party = ds.Party(records=records, units=units, currency_gp=3_500, xp_remainder=0)
    session = PlayerCampaignSession.create(
        store,
        ir,
        party,
        catalog=catalog,
        bindings=bindings,
        party_name="L6 Castle Blackmarsh Auditors",
        districts=campaign_packages.registered_districts(),
    )
    return session, store


def _send_arc(session: PlayerCampaignSession, arc: str, method: str, params: dict | None = None):
    req = m.IntentRequest(
        revision=session.state.revision,
        intent=m.RegionalArcIntent(type="regional_arc", arc=arc, method=method, params=dict(params or {})),  # type: ignore[arg-type]
    )
    manual.record_event(session, req, campaign_api.dispatch)
    return project(session)


def test_castle_intrigue_adapter_contract_compliance() -> None:
    adapter = ci_mod.build_castle_intrigue_adapter()
    spec = AdapterComplianceSpec(
        adapter=adapter,
        adapter_module=ci_mod,
        fresh_snapshot=ArcSliceSnapshot(arc="castle_intrigue"),
        resources_factory=lambda seed: make_test_shared_resources(seed=seed, level=6, party_gp=3500),
        entry_request=ArcEntryRequest(method="enter_castle_intrigue", params={"slice": "slice1"}),
        slice2_entry_request=ArcEntryRequest(method="advance_castle_intrigue_slice2", advance_slice2=True),
        slice1_downgrade_request=ArcEntryRequest(method="enter_castle_intrigue", params={"slice": "slice1"}),
        invalid_entry_requests=[
            ArcEntryRequest(method="enter_castle_intrigue", params={"slice": "slice9"}),
            ArcEntryRequest(method="enter_castle_intrigue", params={"slice": "slice1", "reset": True}),
            ArcEntryRequest(method="enter_castle_intrigue", params={"slice": "slice1", "extra_junk": 1}),
        ],
        valid_command_sequence=[
            ArcCommandRequest(method="hear_merry_legs_briefing", params={}),
            ArcCommandRequest(method="eavesdrop_honorable_men_alcove", params={}),
            ArcCommandRequest(method="travel_to", params={"destination": "loc.bmci.temple_of_thoth"}),
            ArcCommandRequest(method="decipher_deep_vault_tally_thoth", params={}),
            ArcCommandRequest(method="buy_establishment_supply", params={"item_id": "antitoxin_tonic"}),
        ],
        unknown_commands=[
            ArcCommandRequest(method="nonexistent_ci_command", params={}),
            ArcCommandRequest(method="unseal_deep_vault_stair", params={}),  # Slice 2 only when in Slice 1!
        ],
        invalid_param_commands=[
            ArcCommandRequest(method="travel_to", params={"destination": ""}),
            ArcCommandRequest(method="buy_establishment_supply", params={"item_id": "antitoxin_tonic", "extra": True}),
            ArcCommandRequest(method="rest", params={"kind": "eternal"}),
        ],
        rejected_commands=[
            ArcCommandRequest(method="parley_honorable_men_cellar", params={}),
        ],
        pre_combat_commands=[
            ArcCommandRequest(method="hear_merry_legs_briefing", params={}),
            ArcCommandRequest(method="eavesdrop_honorable_men_alcove", params={}),
            ArcCommandRequest(method="travel_to", params={"destination": "loc.bmci.honorable_men_cellar"}),
        ],
        combat_setup_request=ArcCombatSetupRequest(encounter_id="encounter.bmci.honorable_men_cellar"),
        victory_result=ArcCombatResultInput(
            encounter_id="encounter.bmci.honorable_men_cellar",
            title="Company of Honorable Men Cellar Raid",
            won=True,
            can_withdraw=True,
        ),
        defeat_result=ArcCombatResultInput(
            encounter_id="encounter.bmci.honorable_men_cellar",
            title="Company of Honorable Men Cellar Raid",
            won=False,
            can_withdraw=True,
        ),
        retreat_result=ArcCombatResultInput(
            encounter_id="encounter.bmci.honorable_men_cellar",
            title="Company of Honorable Men Cellar Raid",
            won=False,
            can_withdraw=True,
        ),
        concede_result=ArcCombatResultInput(
            encounter_id="encounter.bmci.honorable_men_cellar",
            title="Company of Honorable Men Cellar Raid",
            won=False,
            can_withdraw=True,
        ),
    )
    assert_adapter_compliance(spec)


def test_castle_intrigue_full_campaign_journey_establishments_isles_deep_vaults_viz_and_restart(tmp_path: Path) -> None:
    session, store = _make_l6_campaign(tmp_path)

    # Castle Blackmarsh hub exposes Castle Intrigue hook.
    v0 = project(session)
    assert v0.regional_arcs is not None
    assert any(h.id == "hub:castle_intrigue:enter" for h in v0.regional_arcs.hub_hooks)

    # Enter Slice 1 at Merry Legs Banquet Hall.
    v = _send_arc(session, "hub", "enter_castle_intrigue", {"slice": "slice1"})
    assert v.regional_arcs is not None
    assert v.regional_arcs.active_arc == "castle_intrigue"
    ci = v.regional_arcs.castle_intrigue
    assert ci is not None and ci.location_id == "loc.bmci.merry_legs_hall"
    assert any(f.faction_id == "faction.bm.honorable_men" for f in ci.factions)

    # 1. Merry Legs Banquet Hall sunset floor show & eavesdrop alcove.
    _send_arc(session, "castle_intrigue", "hear_merry_legs_briefing")
    _send_arc(session, "castle_intrigue", "eavesdrop_honorable_men_alcove")

    # 2. Temple of Thoth library research (deep-vault tally) + apothecary preps.
    _send_arc(session, "castle_intrigue", "travel_to", {"destination": "loc.bmci.temple_of_thoth"})
    _send_arc(session, "castle_intrigue", "decipher_deep_vault_tally_thoth")
    _send_arc(session, "castle_intrigue", "buy_establishment_supply", {"item_id": "antitoxin_tonic"})
    _send_arc(session, "castle_intrigue", "buy_establishment_supply", {"item_id": "thoth_sun_lens"})

    # 3. Emporium of the Strange & Arcane: consult Thil, buy Emporium preps, join Viz Club.
    _send_arc(session, "castle_intrigue", "travel_to", {"destination": "loc.bmci.emporium_arcane"})
    _send_arc(session, "castle_intrigue", "consult_thil_emporium")
    _send_arc(session, "castle_intrigue", "buy_establishment_supply", {"item_id": "alchemist_tinder"})
    _send_arc(session, "castle_intrigue", "buy_establishment_supply", {"item_id": "vault_anchor_ward"})
    v_vc = _send_arc(session, "castle_intrigue", "join_viz_club_at_emporium")
    assert v_vc.regional_arcs.castle_intrigue.viz_club_member is True

    # 4. Abrams Wharves & Adventurers' Caravan Yard: Matthew Thanes audit + John Abrams charter.
    _send_arc(session, "castle_intrigue", "travel_to", {"destination": "loc.bmci.abrams_caravan_quarter"})
    _send_arc(session, "castle_intrigue", "audit_thanes_caravan_ledger")
    v_charter = _send_arc(session, "castle_intrigue", "charter_abrams_coaster")
    assert v_charter.regional_arcs.castle_intrigue.abrams_charter_active is True

    # 5. Company of Honorable Men cellars: arm Antitoxin -> live 3D Assassin combat -> retreat -> civic truce.
    _send_arc(session, "castle_intrigue", "travel_to", {"destination": "loc.bmci.honorable_men_cellar"})
    _send_arc(session, "castle_intrigue", "arm_tactical_prep", {"item_id": "antitoxin_tonic"})
    v_hm_cbt = _send_arc(
        session,
        "castle_intrigue",
        "start_tactical_combat",
        {"encounter_id": "encounter.bmci.honorable_men_cellar"},
    )
    assert v_hm_cbt.combat is not None
    assert any(u.kind == "honorable_assassin" for u in v_hm_cbt.combat.units if u.controller == "ai")
    assert all("ci_antitoxin_tonic" in u.conditions for u in v_hm_cbt.combat.units if u.controller == "player")
    ca.retreat_active_arc_combat(session, expected_revision=session.state.revision)
    assert all("ci_antitoxin_tonic" not in u.conditions for u in session.state.party.units.values())
    _send_arc(session, "castle_intrigue", "parley_honorable_men_cellar")

    # 6. Grey Sea Isles via Abrams Coaster: Driftwood Isle -> Thornbrush Island -> Sandstone Island (+2 Viz & key).
    _send_arc(session, "castle_intrigue", "travel_to", {"destination": "loc.bmci.abrams_caravan_quarter"})
    _send_arc(session, "castle_intrigue", "travel_to", {"destination": "loc.bmci.driftwood_isle"})
    v_seal = _send_arc(session, "castle_intrigue", "search_driftwood_shipwreck")
    assert v_seal.regional_arcs.castle_intrigue.royal_seal_recovered is True

    _send_arc(session, "castle_intrigue", "travel_to", {"destination": "loc.bmci.thornbrush_island"})
    _send_arc(session, "castle_intrigue", "calm_thornbrush_boar_trails")

    _send_arc(session, "castle_intrigue", "travel_to", {"destination": "loc.bmci.sandstone_island"})
    v_s2 = _send_arc(session, "castle_intrigue", "infiltrate_sandstone_chasms")
    ci_s2 = v_s2.regional_arcs.castle_intrigue
    assert ci_s2.deep_vault_wax_key_owned is True
    assert ci_s2.viz_total == 2
    assert ci_s2.slice == "slice2"

    # Return to Castle Blackmarsh -> authenticate Royal Seal at Thoth (completes 80,000 Slice 1 XP!) -> descend!
    _send_arc(session, "castle_intrigue", "travel_to", {"destination": "loc.bmci.abrams_caravan_quarter"})
    _send_arc(session, "castle_intrigue", "travel_to", {"destination": "loc.bmci.temple_of_thoth"})
    v_ver = _send_arc(session, "castle_intrigue", "authenticate_royal_seal_thoth")
    assert v_ver.regional_arcs.castle_intrigue.royal_seal_verified is True
    assert v_ver.regional_arcs.castle_intrigue.party_xp == 80_000

    # 7. Deeper Undercastle — Construct Gallery (Flesh Golem + Mimics + Specters).
    _send_arc(session, "castle_intrigue", "travel_to", {"destination": "loc.bmci.deep_vault_gallery"})
    _send_arc(session, "castle_intrigue", "unseal_deep_vault_stair")
    v_gal_cbt = _send_arc(
        session,
        "castle_intrigue",
        "start_tactical_combat",
        {"encounter_id": "encounter.bmci.deep_vault_constructs"},
    )
    assert v_gal_cbt.combat is not None
    assert any(u.kind == "flesh_golem" for u in v_gal_cbt.combat.units)
    assert any(u.kind == "vault_mimic" for u in v_gal_cbt.combat.units)
    ca.retreat_active_arc_combat(session, expected_revision=session.state.revision)
    _send_arc(session, "castle_intrigue", "bind_construct_gallery_passphrase")

    # 8. Sunken Blood-Scriptorium (Vampire Spawn + Shadows with Solar-Prism Lantern + STR drain cleanup check!).
    _send_arc(session, "castle_intrigue", "travel_to", {"destination": "loc.bmci.deep_vault_scriptorium"})
    _send_arc(session, "castle_intrigue", "survey_blood_scriptorium")
    _send_arc(session, "castle_intrigue", "arm_tactical_prep", {"item_id": "thoth_sun_lens"})
    v_scr_cbt = _send_arc(
        session,
        "castle_intrigue",
        "start_tactical_combat",
        {"encounter_id": "encounter.bmci.deep_vault_scriptorium"},
    )
    assert v_scr_cbt.combat is not None
    assert any(u.kind == "vampire_spawn" for u in v_scr_cbt.combat.units)
    assert all("ci_thoth_sun_lens" in u.conditions for u in v_scr_cbt.combat.units if u.controller == "player")
    # Simulate Shadow STR drain inside arena and confirm reconcile restores exact Strength on exit!
    fighter_id = "hero-fighter"
    orig_str = session.state.party.units[fighter_id].strength
    arena_fighter = session._arc_combat.game.units[fighter_id]
    arena_fighter.strength = max(1, orig_str - 3)
    arena_fighter.spell_modifiers = {**(arena_fighter.spell_modifiers or {}), "ci_str_drain": 3}
    ca.retreat_active_arc_combat(session, expected_revision=session.state.revision)
    assert session.state.party.units[fighter_id].strength == orig_str
    assert "ci_str_drain" not in (session.state.party.units[fighter_id].spell_modifiers or {})
    assert all("ci_thoth_sun_lens" not in u.conditions for u in session.state.party.units.values())

    v_ban = _send_arc(session, "castle_intrigue", "banish_scriptorium_mirror_daylight")
    assert v_ban.regional_arcs.castle_intrigue.viz_total == 4

    # 9. Atacyl's Sealed Viz Crucible: inspect empty velvet plinth -> arm Vault-Anchor & Fire-Flasks -> live 3D Clay Golem (2x2) victory!
    _send_arc(session, "castle_intrigue", "travel_to", {"destination": "loc.bmci.deep_vault_crucible"})
    _send_arc(session, "castle_intrigue", "inspect_crucible_plinth")
    _send_arc(session, "castle_intrigue", "arm_tactical_prep", {"item_id": "vault_anchor_ward"})
    _send_arc(session, "castle_intrigue", "arm_tactical_prep", {"item_id": "alchemist_tinder"})
    v_cru_cbt = _send_arc(
        session,
        "castle_intrigue",
        "start_tactical_combat",
        {"encounter_id": "encounter.bmci.deep_vault_crucible"},
    )
    assert v_cru_cbt.combat is not None
    clay_golems = [u for u in v_cru_cbt.combat.units if u.kind == "clay_golem"]
    assert len(clay_golems) == 1 and clay_golems[0].footprint_w == 2 and clay_golems[0].footprint_h == 2
    assert clay_golems[0].hp_max == 123 and clay_golems[0].armor_class == 14
    assert all(
        "ci_vault_anchor_ward" in u.conditions and "ci_alchemist_tinder" in u.conditions
        for u in v_cru_cbt.combat.units
        if u.controller == "player"
    )

    game = session._arc_combat.game
    game.deployment_pending = False
    for u in game.units.values():
        if u.controller == "ai":
            u.hp = 0
            u.dead = True
    game._check_combat_over()
    assert ca.settle_active_arc_combat_if_done(session) is True
    v_after_clay = project(session)
    assert v_after_clay.combat is None
    assert v_after_clay.regional_arcs.castle_intrigue.viz_total == 7

    # 10. Seal Governor Tyrilas's Civic Accord at Merry Legs -> 200,000 party XP + ending!
    _send_arc(session, "castle_intrigue", "travel_to", {"destination": "loc.bmci.deep_vault_scriptorium"})
    _send_arc(session, "castle_intrigue", "travel_to", {"destination": "loc.bmci.deep_vault_gallery"})
    _send_arc(session, "castle_intrigue", "travel_to", {"destination": "loc.bmci.merry_legs_hall"})
    v_end = _send_arc(session, "castle_intrigue", "seal_civic_accord", {"choice": "council_and_thoth"})
    ci_end = v_end.regional_arcs.castle_intrigue
    assert ci_end.party_xp == 200_000
    assert ci_end.viz_total == 7
    assert ci_end.civic_accord_choice == "council_and_thoth"
    assert ci_end.ending_text is not None

    # Castle-Intrigue-only snapshot refuses baseline-v1 downgrade before entering any other arc.
    ci_only_region = session.saved_region()
    assert ci_only_region is not None and ci_only_region.castle_intrigue is not None
    with pytest.raises(ValueError, match="castle_intrigue_cannot_downgrade_to_baseline_v1"):
        ci_only_region.to_baseline_v1_stored_arc_dict()

    # 6-way bidirectional VizLedger sync propagates 7 Shared Viz across all 5 other Viz-capable arcs!
    for enter_method, attr_name in (
        ("enter_northeast_wilds", "northeast_wilds"),
        ("enter_greywoods_shire", "greywoods_shire"),
        ("enter_southern_frontier", "southern_frontier"),
        ("enter_western_wilds", "western_wilds"),
        ("enter_smoking_bay", "smoking_bay"),
    ):
        _send_arc(session, "hub", "return_to_castle")
        v_other = _send_arc(session, "hub", enter_method, {"slice": "slice1"})
        other_view = getattr(v_other.regional_arcs, attr_name)
        assert other_view is not None
        assert other_view.viz_total == 7

    # True SQLite restart & v8 snapshot decode.
    ir, catalog, bindings, _ = campaign_packages.package()
    reopened = PlayerCampaignSession.resume(
        store,
        session.instance_id,
        ir,
        catalog=catalog,
        bindings=bindings,
        districts=campaign_packages.registered_districts(),
    )
    region = reopened.saved_region()
    assert region is not None and region.castle_intrigue is not None
    assert decode_regional_snapshot_json(region.canonical_json()) == region


def test_castle_intrigue_check_demos_place_all_five_creatures() -> None:
    from demo_catalog import DEMO_METHODS

    for demo_key, expected_kind, expected_fp in (
        ("honorable_assassin", "honorable_assassin", 1),
        ("flesh_golem", "flesh_golem", 1),
        ("vault_mimic", "vault_mimic", 1),
        ("vampire_spawn", "vampire_spawn", 1),
        ("clay_golem", "clay_golem", 2),
    ):
        gs = GameSession()
        getattr(gs, DEMO_METHODS[demo_key])()
        matches = [u for u in gs.units.values() if u.kind == expected_kind]
        assert len(matches) == 1, f"Demo {demo_key} did not spawn {expected_kind}"
        assert matches[0].footprint_w == expected_fp and matches[0].footprint_h == expected_fp


def test_castle_intrigue_prep_effect_descriptions_avoid_title_duplication() -> None:
    """Regression test from live Playwright HUD inspection: active effect summaries omit redundant title prefixes."""
    from srd.effects import _BUFF_ROWS

    for key in ("ci_antitoxin_tonic", "ci_thoth_sun_lens", "ci_vault_anchor_ward", "ci_alchemist_tinder"):
        label, summary, _icon = _BUFF_ROWS[key]
        display_title = label.replace("_", " ").title()
        assert not summary.lower().startswith(display_title.lower()), f"{key} summary repeats title: {summary!r}"
        assert ":" not in summary, f"{key} has redundant colon prefix: {summary!r}"
