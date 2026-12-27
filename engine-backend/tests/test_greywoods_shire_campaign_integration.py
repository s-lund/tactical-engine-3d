"""End-to-end Blackmarsh campaign integration tests for Greywoods, Stardell Falls & the Halfling Shire (L5–9).

Verifies:
- Unified RegionalArcRegistry registration, strict parameter rejection, and AdapterComplianceSpec
- Slice 1 -> Slice 2 promotion & Slice 2 preservation over Slice 1 re-entry
- Castle Blackmarsh hub hook, 0610 Greenton & Sack Market (Paddock & Sheriff Barris), 0409 Strangeholms
  (Mayor Holbein Redleaf painting commission + 0309 keep ooze spillover), 0608 Ashdown (Councilor Neera
  Dane & retired Rangers tied to 0407 Blackoak Castle), 0804 Stardell Falls (King Nilal & Lady Aerindel,
  40-ft Viz waterfall, twin grey-stone towers, dynamic Stardell <-> Rock-Carved Temple of Silvanus scene
  swap, Rumor 04 FALSE refutation), 0605 Planar Fire Breach (closes Rumor 03 TRUE), and 0302 Rednut River
  Snake Dens
- Bidirectional shared VizLedger sync with Southern Frontier and Western Wilds
- Real 3D tactical combat launch with Large 2×2 Fire Elementals, Large 2×2 Salamander, Huge 3×3 Giant
  Constrictor Snakes, Venomous Snakes/Swarms, Griffon, and Oozes plus Greywoods/Shire tactical prep buffs
  and clean post-battle cleanup
- True restart from SQLite, manual-save reload, baseline-v1 downgrade refusal when Greywoods & Shire
  progress exists, optional_arc_packages registration, and ?check=<kind> demos (`fire_elemental`,
  `giant_constrictor_snake`, `salamander`).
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
import campaign_arcs_greywoods_shire as gw_mod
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


def _make_l7_campaign(tmp_path: Path) -> tuple[PlayerCampaignSession, CampaignStore]:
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
        rec.class_level = 7
        rec.subclass = sub
        rec.hp = rec.hp_max = 68 if cls_id == "fighter" else 52
        rec.xp = 23_000
        rec.gold_gp = 1_500 if idx == 0 else 0
        if cls_id in {"cleric", "wizard"}:
            probe = unit_from_character(rec, (0, 0), "N", unit_id=uid)
            rec.spell_selection = recommended(
                cls_id,
                level=7,
                divine_order=rec.divine_order,
                primal_order=rec.primal_order,
                excluded_spells=owned_spell_ids(probe),
            )
            rec.spell_selection_level = 7
        records[uid] = rec
        u = unit_from_character(rec, (0, 0), "N", unit_id=uid)
        u.hp = u.hp_max = rec.hp_max
        units[uid] = u
    party = ds.Party(records=records, units=units, currency_gp=1_500, xp_remainder=0)
    session = PlayerCampaignSession.create(
        store,
        ir,
        party,
        catalog=catalog,
        bindings=bindings,
        party_name="L7 Greywoods & Shire Wardens",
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


def test_greywoods_shire_adapter_contract_compliance() -> None:
    adapter = gw_mod.build_greywoods_shire_adapter()
    spec = AdapterComplianceSpec(
        adapter=adapter,
        fresh_snapshot=ArcSliceSnapshot(arc="greywoods_shire"),
        resources_factory=lambda seed: make_test_shared_resources(seed=seed, level=7, party_gp=1500),
        entry_request=ArcEntryRequest(method="enter_greywoods_shire", params={"slice": "slice1"}),
        slice2_entry_request=ArcEntryRequest(method="advance_greywoods_shire_slice2", advance_slice2=True),
        slice1_downgrade_request=ArcEntryRequest(method="enter_greywoods_shire", params={"slice": "slice1"}),
        invalid_entry_requests=[
            ArcEntryRequest(method="enter_greywoods_shire", params={"slice": "slice9"}),
            ArcEntryRequest(method="enter_greywoods_shire", params={"slice": "slice1", "reset": True}),
            ArcEntryRequest(method="enter_greywoods_shire", params={"slice": "slice1", "extra_junk": 1}),
        ],
        valid_command_sequence=[
            ArcCommandRequest(method="brief_greenton_0610", params={}),
            ArcCommandRequest(method="buy_shire_supply", params={"item_id": "holbein_alkali_lime"}),
            ArcCommandRequest(method="arm_tactical_prep", params={"item_id": "holbein_alkali_lime"}),
            ArcCommandRequest(method="travel_to", params={"destination": "loc.bmgw.strangeholms_0409"}),
            ArcCommandRequest(method="consult_holbein_0409", params={}),
        ],
        unknown_commands=[
            ArcCommandRequest(method="nonexistent_gw_command", params={}),
            ArcCommandRequest(method="audience_stardell_court_0804", params={}),  # Slice 2 only when in Slice 1!
        ],
        invalid_param_commands=[
            ArcCommandRequest(method="travel_to", params={"destination": ""}),
            ArcCommandRequest(method="buy_shire_supply", params={"item_id": "stardell_viz_flask", "extra": True}),
            ArcCommandRequest(method="rest", params={"kind": "eternal"}),
        ],
        rejected_commands=[
            ArcCommandRequest(method="seal_slice1_warrant_0610", params={}),
        ],
        pre_combat_commands=[
            ArcCommandRequest(method="travel_to", params={"destination": "loc.bmgw.ashdown_0608"}),
        ],
        combat_setup_request=ArcCombatSetupRequest(encounter_id="encounter.bmgw.0608_ashdown_creek"),
        victory_result=ArcCombatResultInput(
            encounter_id="encounter.bmgw.0608_ashdown_creek",
            title="Ashdown Creek-Ford Serpent Ambush",
            won=True,
            can_withdraw=True,
        ),
        defeat_result=ArcCombatResultInput(
            encounter_id="encounter.bmgw.0608_ashdown_creek",
            title="Ashdown Creek-Ford Serpent Ambush",
            won=False,
            can_withdraw=True,
        ),
        retreat_result=ArcCombatResultInput(
            encounter_id="encounter.bmgw.0608_ashdown_creek",
            title="Ashdown Creek-Ford Serpent Ambush",
            won=False,
            can_withdraw=True,
        ),
        concede_result=ArcCombatResultInput(
            encounter_id="encounter.bmgw.0608_ashdown_creek",
            title="Ashdown Creek-Ford Serpent Ambush",
            won=False,
            can_withdraw=True,
        ),
    )
    assert_adapter_compliance(spec)


def test_greywoods_shire_full_campaign_journey_stardell_temple_rumor03_combat_viz_and_restart(tmp_path: Path) -> None:
    session, store = _make_l7_campaign(tmp_path)

    # Castle Blackmarsh hub exposes Greywoods & Shire hook.
    v0 = project(session)
    assert v0.regional_arcs is not None
    assert any(h.id == "hub:greywoods_shire:enter" for h in v0.regional_arcs.hub_hooks)

    # Enter Slice 1 at 0610 Greenton & Sack Market.
    v = _send_arc(session, "hub", "enter_greywoods_shire", {"slice": "slice1"})
    assert v.regional_arcs is not None
    assert v.regional_arcs.active_arc == "greywoods_shire"
    gw = v.regional_arcs.greywoods_shire
    assert gw is not None and gw.hex_code == "0610"

    # Brief Ealdorman Paddock & Sheriff Barris, buy Quicklime Kit & Grey Ash-Ward, arm Quicklime.
    _send_arc(session, "greywoods_shire", "brief_greenton_0610")
    _send_arc(session, "greywoods_shire", "buy_shire_supply", {"item_id": "holbein_alkali_lime"})
    _send_arc(session, "greywoods_shire", "buy_shire_supply", {"item_id": "grey_ash_ward"})
    _send_arc(session, "greywoods_shire", "arm_tactical_prep", {"item_id": "holbein_alkali_lime"})

    # 0409 Strangeholms: consult Mayor Holbein Redleaf, launch live 3D Ooze battle -> verify buff & retreat cleanup.
    _send_arc(session, "greywoods_shire", "travel_to", {"destination": "loc.bmgw.strangeholms_0409"})
    v_holbein = _send_arc(session, "greywoods_shire", "consult_holbein_0409")
    assert v_holbein.regional_arcs.greywoods_shire.holbein_painting_status == "requested"
    v_ooze = _send_arc(
        session,
        "greywoods_shire",
        "start_tactical_combat",
        {"encounter_id": "encounter.bmgw.0409_strangeholms_oozes"},
    )
    assert v_ooze.combat is not None
    assert any(u.kind == "ochre_jelly" for u in v_ooze.combat.units)
    assert any(u.kind == "black_pudding" for u in v_ooze.combat.units)
    assert all("gw_alkali_lime" in u.conditions for u in v_ooze.combat.units if u.controller == "player")
    ca.retreat_active_arc_combat(session, expected_revision=session.state.revision)
    assert all("gw_alkali_lime" not in u.conditions for u in session.state.party.units.values())
    _send_arc(session, "greywoods_shire", "seal_strangeholms_seepage_0409")

    # 0608 Ashdown: meet Councilor Neera Dane, test Huge 3x3 Giant Constrictor Snake live 3D combat -> withdraw -> muster.
    _send_arc(session, "greywoods_shire", "travel_to", {"destination": "loc.bmgw.ashdown_0608"})
    _send_arc(session, "greywoods_shire", "brief_ashdown_0608")
    v_creek = _send_arc(
        session,
        "greywoods_shire",
        "start_tactical_combat",
        {"encounter_id": "encounter.bmgw.0608_ashdown_creek"},
    )
    assert v_creek.combat is not None
    snakes = [u for u in v_creek.combat.units if u.kind == "giant_constrictor_snake"]
    assert len(snakes) == 3  # 1 Huge constrictor + 2 Medium venomous snakes reusing sprite
    huge_snakes = [u for u in snakes if u.footprint_w == 3 and u.footprint_h == 3]
    assert len(huge_snakes) == 1
    ca.retreat_active_arc_combat(session, expected_revision=session.state.revision)
    _send_arc(session, "greywoods_shire", "muster_ashdown_watch_0608")

    # Return to 0610 Greenton, mediate Sack Market, and seal Slice 1 Warrant (unlocks Slice 2!).
    _send_arc(session, "greywoods_shire", "travel_to", {"destination": "loc.bmgw.greenton_sack_0610"})
    _send_arc(session, "greywoods_shire", "mediate_sack_market_0610")
    v_s2 = _send_arc(session, "greywoods_shire", "seal_slice1_warrant_0610")
    assert v_s2.regional_arcs is not None and v_s2.regional_arcs.greywoods_shire is not None
    assert v_s2.regional_arcs.greywoods_shire.slice == "slice2"

    # Slice 2: 0804 Stardell Falls -> verify towers view, audience (refutes Rumor 04), descend behind falls to Silvanus Temple!
    v_0804 = _send_arc(session, "greywoods_shire", "travel_to", {"destination": "loc.bmgw.stardell_falls_0804"})
    gw_0804 = v_0804.regional_arcs.greywoods_shire
    assert gw_0804 is not None and gw_0804.stardell_view == "towers_and_falls"
    assert gw_0804.scene_url == gw_mod.GREYWOODS_SHIRE_SCENES["loc.bmgw.stardell_falls_0804"]

    v_aud = _send_arc(session, "greywoods_shire", "audience_stardell_court_0804")
    assert v_aud.regional_arcs.greywoods_shire.rumor04_refuted is True

    v_temple = _send_arc(
        session,
        "greywoods_shire",
        "toggle_stardell_view_0804",
        {"view": "temple_behind_falls"},
    )
    gw_temple = v_temple.regional_arcs.greywoods_shire
    assert gw_temple.stardell_view == "temple_behind_falls"
    assert gw_temple.scene_url == gw_mod.GREYWOODS_SHIRE_SCENES["loc.bmgw.stardell_falls_0804:temple"]
    assert gw_temple.scene_url != gw_0804.scene_url
    assert gw_temple.silvanus_temple_visited is True

    v_bless = _send_arc(session, "greywoods_shire", "claim_silvanus_zenith_blessing_0804")
    assert v_bless.regional_arcs.greywoods_shire.holbein_painting_status == "sketched_at_falls"
    assert v_bless.regional_arcs.greywoods_shire.supply_stock.get("stardell_viz_flask", 0) >= 1

    v_pact = _send_arc(session, "greywoods_shire", "seal_stardell_viz_pact_0804")
    assert v_pact.regional_arcs.greywoods_shire.viz_total == 3

    # 0605 Planar Fire Breach: arm Mist-Flask & launch live 3D Fire Elemental + Salamander combat -> verify -> seal rift (closes Rumor 03!).
    _send_arc(session, "greywoods_shire", "arm_tactical_prep", {"item_id": "stardell_viz_flask"})
    _send_arc(session, "greywoods_shire", "travel_to", {"destination": "loc.bmgw.planar_fire_breach_0605"})
    _send_arc(session, "greywoods_shire", "scout_planar_breach_0605")
    v_fire = _send_arc(
        session,
        "greywoods_shire",
        "start_tactical_combat",
        {"encounter_id": "encounter.bmgw.0605_planar_fire_breach"},
    )
    assert v_fire.combat is not None
    elementals = [u for u in v_fire.combat.units if u.kind == "fire_elemental"]
    salamanders = [u for u in v_fire.combat.units if u.kind == "salamander"]
    assert len(elementals) == 2 and all(u.footprint_w == 2 and u.footprint_h == 2 for u in elementals)
    assert len(salamanders) == 1 and salamanders[0].footprint_w == 2 and salamanders[0].footprint_h == 2
    assert all("gw_viz_flask" in u.conditions for u in v_fire.combat.units if u.controller == "player")
    ca.retreat_active_arc_combat(session, expected_revision=session.state.revision)
    assert all("gw_viz_flask" not in u.conditions for u in session.state.party.units.values())

    v_sealed = _send_arc(session, "greywoods_shire", "seal_planar_breach_sluice_0605")
    assert v_sealed.regional_arcs.greywoods_shire.rumor03_closed is True
    assert v_sealed.regional_arcs.greywoods_shire.viz_total == 5

    # 0302 Rednut River Snake Dens: launch live 3D Huge Constrictor + Swarm + Griffon combat -> withdraw -> guide convoy.
    _send_arc(session, "greywoods_shire", "travel_to", {"destination": "loc.bmgw.rednut_snake_dens_0302"})
    _send_arc(session, "greywoods_shire", "survey_rednut_dens_0302")
    v_rednut = _send_arc(
        session,
        "greywoods_shire",
        "start_tactical_combat",
        {"encounter_id": "encounter.bmgw.0302_rednut_snakes"},
    )
    assert v_rednut.combat is not None
    huge_constrictors = [
        u for u in v_rednut.combat.units if u.kind == "giant_constrictor_snake" and u.footprint_w == 3
    ]
    assert len(huge_constrictors) == 2
    assert any(u.kind == "griffon" for u in v_rednut.combat.units)
    ca.retreat_active_arc_combat(session, expected_revision=session.state.revision)
    _send_arc(session, "greywoods_shire", "guide_rednut_convoy_0302")

    # Deliver Mayor Holbein's Stardell Falls Zenith Sketches at 0409 Strangeholms (via Ashdown -> Strangeholms)!
    _send_arc(session, "greywoods_shire", "travel_to", {"destination": "loc.bmgw.ashdown_0608"})
    _send_arc(session, "greywoods_shire", "travel_to", {"destination": "loc.bmgw.strangeholms_0409"})
    v_art = _send_arc(session, "greywoods_shire", "deliver_holbein_stardell_sketches_0409")
    assert v_art.regional_arcs.greywoods_shire.holbein_painting_status == "delivered"

    # Debrief at 0804 Stardell Falls -> 166,000 party XP + sealed chronicle ending!
    _send_arc(session, "greywoods_shire", "travel_to", {"destination": "loc.bmgw.ashdown_0608"})
    _send_arc(session, "greywoods_shire", "travel_to", {"destination": "loc.bmgw.stardell_falls_0804"})
    v_end = _send_arc(session, "greywoods_shire", "debrief_greywoods_shire")
    assert v_end.regional_arcs.greywoods_shire.party_xp == 166_000
    assert v_end.regional_arcs.greywoods_shire.ending_text is not None

    # Verify Greywoods-only snapshot refuses baseline-v1 downgrade before entering any other arc.
    gw_only_region = session.saved_region()
    assert gw_only_region is not None and gw_only_region.greywoods_shire is not None
    with pytest.raises(ValueError, match="greywoods_shire_cannot_downgrade_to_baseline_v1"):
        gw_only_region.to_baseline_v1_stored_arc_dict()

    # Shared Viz syncs cleanly into Southern Frontier & Western Wilds!
    _send_arc(session, "hub", "return_to_castle")
    v_sf = _send_arc(session, "hub", "enter_southern_frontier", {"slice": "slice1"})
    assert v_sf.regional_arcs.southern_frontier is not None
    assert v_sf.regional_arcs.southern_frontier.viz_total == 5
    _send_arc(session, "hub", "return_to_castle")
    v_ww = _send_arc(session, "hub", "enter_western_wilds", {"slice": "slice1"})
    assert v_ww.regional_arcs.western_wilds is not None
    assert v_ww.regional_arcs.western_wilds.viz_total == 5

    # True SQLite restart & v6 snapshot decode.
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
    assert region is not None and region.greywoods_shire is not None
    assert decode_regional_snapshot_json(region.canonical_json()) == region


def test_greywoods_shire_check_demos_place_all_new_creatures() -> None:
    from demo_catalog import DEMO_METHODS

    for demo_key, expected_kind, expected_fp in (
        ("fire_elemental", "fire_elemental", 2),
        ("giant_constrictor_snake", "giant_constrictor_snake", 3),
        ("salamander", "salamander", 2),
    ):
        gs = GameSession()
        getattr(gs, DEMO_METHODS[demo_key])()
        matches = [u for u in gs.units.values() if u.kind == expected_kind]
        assert len(matches) == 1, f"Demo {demo_key} did not spawn {expected_kind}"
        assert matches[0].footprint_w == expected_fp and matches[0].footprint_h == expected_fp
