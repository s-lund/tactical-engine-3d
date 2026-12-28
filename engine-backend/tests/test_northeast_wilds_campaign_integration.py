"""End-to-end Blackmarsh campaign integration tests for Northeast Wilds & Crimson Hills (L7–11).

Verifies:
- Unified RegionalArcRegistry registration, strict parameter rejection, zero direct storage coupling,
  and full AdapterComplianceSpec conformance
- Slice 1 -> Slice 2 promotion & Slice 2 preservation over Slice 1 re-entry
- Castle Blackmarsh hub hook (`hub:northeast_wilds:enter`)
- 2306 Crimson Hills Ravine (15 Castle Taldane berserkers vs. 30 Bloodcrusher orcs; explicit Rumor 18
  FALSE refutation; live Besieged <-> Relieved scene swap)
- 2203 Pixie Village (85 canopy pixies & Huge 3x3 Treant; riddle truce & Pixie Pollen-Musk)
- 2201 Cursed Black-Stone Castle (direct reuse of `adventure/lunar_calendar.py`; live Daylight <->
  Full-Moon scene/narration/portrait swap; Raven century-old fate & 1309/1709 star-fallen stone link)
- 2401 Giant Ant Warrens & Buried 10'×10'×10' Cube (300 giant ants; live Exterior <-> Queen's Chamber
  view swap; exact 1-in-20 ant egg -> Viz yield [60 -> +3 Viz]; Stone Golem threshold sentinel climax)
- 5-way bidirectional shared VizLedger sync across Smoking Bay, Western Wilds, Southern Frontier,
  Greywoods & Shire, and Northeast Wilds (total 7 Shared Viz)
- Real 3D tactical combat launch, Northeast Wilds prep buff application & clean post-battle cleanup,
  live Stone Golem combat victory settlement, true SQLite restart, v7 snapshot decode, baseline-v1
  downgrade refusal, and ?check=<kind> demos (`pixie_sprite`, `treant`, `cursed_ghost`, `giant_ant`,
  `stone_golem`).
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
import campaign_arcs_northeast_wilds as nw_mod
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
        rec.gold_gp = 2_000 if idx == 0 else 0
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
    party = ds.Party(records=records, units=units, currency_gp=2_000, xp_remainder=0)
    session = PlayerCampaignSession.create(
        store,
        ir,
        party,
        catalog=catalog,
        bindings=bindings,
        party_name="L7 Northeast Frontier Wardens",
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


def test_northeast_wilds_adapter_contract_compliance() -> None:
    adapter = nw_mod.build_northeast_wilds_adapter()
    spec = AdapterComplianceSpec(
        adapter=adapter,
        adapter_module=nw_mod,
        fresh_snapshot=ArcSliceSnapshot(arc="northeast_wilds"),
        resources_factory=lambda seed: make_test_shared_resources(seed=seed, level=7, party_gp=1800),
        entry_request=ArcEntryRequest(method="enter_northeast_wilds", params={"slice": "slice1"}),
        slice2_entry_request=ArcEntryRequest(method="advance_northeast_wilds_slice2", advance_slice2=True),
        slice1_downgrade_request=ArcEntryRequest(method="enter_northeast_wilds", params={"slice": "slice1"}),
        invalid_entry_requests=[
            ArcEntryRequest(method="enter_northeast_wilds", params={"slice": "slice9"}),
            ArcEntryRequest(method="enter_northeast_wilds", params={"slice": "slice1", "reset": True}),
            ArcEntryRequest(method="enter_northeast_wilds", params={"slice": "slice1", "extra_junk": 1}),
        ],
        valid_command_sequence=[
            ArcCommandRequest(method="scout_crimson_ravine_2306", params={}),
            ArcCommandRequest(method="buy_field_supply", params={"item_id": "cold_iron_pitch"}),
            ArcCommandRequest(method="arm_tactical_prep", params={"item_id": "cold_iron_pitch"}),
            ArcCommandRequest(method="travel_to", params={"destination": "loc.bmnw.pixie_village_2203"}),
            ArcCommandRequest(method="observe_pixie_village_2203", params={}),
        ],
        unknown_commands=[
            ArcCommandRequest(method="nonexistent_nw_command", params={}),
            ArcCommandRequest(method="inspect_black_stone_castle_2201", params={}),  # Slice 2 only when in Slice 1!
        ],
        invalid_param_commands=[
            ArcCommandRequest(method="travel_to", params={"destination": ""}),
            ArcCommandRequest(method="buy_field_supply", params={"item_id": "cold_iron_pitch", "extra": True}),
            ArcCommandRequest(method="rest", params={"kind": "eternal"}),
        ],
        rejected_commands=[
            ArcCommandRequest(method="seal_slice1_warrant_2306", params={}),
        ],
        pre_combat_commands=[
            ArcCommandRequest(method="scout_crimson_ravine_2306", params={}),
        ],
        combat_setup_request=ArcCombatSetupRequest(encounter_id="encounter.bmnw.2306_crimson_ravine"),
        victory_result=ArcCombatResultInput(
            encounter_id="encounter.bmnw.2306_crimson_ravine",
            title="Bloodcrusher Encirclement on the Crimson Hills Spur",
            won=True,
            can_withdraw=True,
        ),
        defeat_result=ArcCombatResultInput(
            encounter_id="encounter.bmnw.2306_crimson_ravine",
            title="Bloodcrusher Encirclement on the Crimson Hills Spur",
            won=False,
            can_withdraw=True,
        ),
        retreat_result=ArcCombatResultInput(
            encounter_id="encounter.bmnw.2306_crimson_ravine",
            title="Bloodcrusher Encirclement on the Crimson Hills Spur",
            won=False,
            can_withdraw=True,
        ),
        concede_result=ArcCombatResultInput(
            encounter_id="encounter.bmnw.2306_crimson_ravine",
            title="Bloodcrusher Encirclement on the Crimson Hills Spur",
            won=False,
            can_withdraw=True,
        ),
    )
    assert_adapter_compliance(spec)


def test_northeast_wilds_full_campaign_journey_rumor18_lunar_cube_combat_viz_and_restart(tmp_path: Path) -> None:
    session, store = _make_l7_campaign(tmp_path)

    # Castle Blackmarsh hub exposes Northeast Wilds hook.
    v0 = project(session)
    assert v0.regional_arcs is not None
    assert any(h.id == "hub:northeast_wilds:enter" for h in v0.regional_arcs.hub_hooks)

    # Enter Slice 1 at 2306 Crimson Hills Ravine.
    v = _send_arc(session, "hub", "enter_northeast_wilds", {"slice": "slice1"})
    assert v.regional_arcs is not None
    assert v.regional_arcs.active_arc == "northeast_wilds"
    nw = v.regional_arcs.northeast_wilds
    assert nw is not None and nw.hex_code == "2306"
    assert nw.scene_url == nw_mod.NORTHEAST_WILDS_SCENES["loc.bmnw.crimson_hills_2306"]
    assert nw.rumor18_refuted is False

    # Scout twin ravines -> explicitly refutes Rumor 18 (FALSE).
    v_scout = _send_arc(session, "northeast_wilds", "scout_crimson_ravine_2306")
    assert v_scout.regional_arcs.northeast_wilds.rumor18_refuted is True

    # Buy all four tactical field supplies at Halvdan's camp.
    for item_id in ("cold_iron_pitch", "pixie_honey_bells", "silvered_moon_salts", "alkali_ant_balm"):
        _send_arc(session, "northeast_wilds", "buy_field_supply", {"item_id": item_id})

    # Arm Pitch-Soaked Torch Bundle -> launch live 3D Ravine Orc combat -> verify buff & retreat cleanup.
    _send_arc(session, "northeast_wilds", "arm_tactical_prep", {"item_id": "cold_iron_pitch"})
    v_ravine_cbt = _send_arc(
        session,
        "northeast_wilds",
        "start_tactical_combat",
        {"encounter_id": "encounter.bmnw.2306_crimson_ravine"},
    )
    assert v_ravine_cbt.combat is not None
    ai_units = [u for u in v_ravine_cbt.combat.units if u.controller == "ai"]
    assert len(ai_units) == 4
    assert all("nw_cold_iron_pitch" in u.conditions for u in v_ravine_cbt.combat.units if u.controller == "player")
    ca.retreat_active_arc_combat(session, expected_revision=session.state.revision)
    assert all("nw_cold_iron_pitch" not in u.conditions for u in session.state.party.units.values())

    # Parley-relieve ridge -> verify live Besieged -> Relieved scene swap!
    v_relieved = _send_arc(session, "northeast_wilds", "parley_ravine_escape_2306")
    nw_rel = v_relieved.regional_arcs.northeast_wilds
    assert nw_rel.scene_url == nw_mod.NORTHEAST_WILDS_SCENES["loc.bmnw.crimson_hills_2306:relieved"]
    assert nw_rel.scene_url != nw.scene_url

    # 2203 Pixie Village: observe -> arm Silvered Bells -> live 3D Huge Treant + 4x Sprites -> withdraw -> riddle truce.
    _send_arc(session, "northeast_wilds", "travel_to", {"destination": "loc.bmnw.pixie_village_2203"})
    _send_arc(session, "northeast_wilds", "observe_pixie_village_2203")
    _send_arc(session, "northeast_wilds", "arm_tactical_prep", {"item_id": "pixie_honey_bells"})
    v_pixie_cbt = _send_arc(
        session,
        "northeast_wilds",
        "start_tactical_combat",
        {"encounter_id": "encounter.bmnw.2203_pixie_canopy"},
    )
    assert v_pixie_cbt.combat is not None
    treants = [u for u in v_pixie_cbt.combat.units if u.kind == "treant"]
    sprites = [u for u in v_pixie_cbt.combat.units if u.kind == "pixie_sprite"]
    assert len(treants) == 1 and treants[0].footprint_w == 3 and treants[0].footprint_h == 3
    assert len(sprites) == 4
    assert all("nw_pixie_bells" in u.conditions for u in v_pixie_cbt.combat.units if u.controller == "player")
    ca.retreat_active_arc_combat(session, expected_revision=session.state.revision)
    assert all("nw_pixie_bells" not in u.conditions for u in session.state.party.units.values())

    v_truce = _send_arc(session, "northeast_wilds", "play_pixie_riddles_2203")
    assert v_truce.regional_arcs.northeast_wilds.pixie_pollen_musk_owned is True

    # Return to 2306 Crimson Hills -> Seal March Warrant (unlocks Slice 2 at 100,000 party XP!).
    _send_arc(session, "northeast_wilds", "travel_to", {"destination": "loc.bmnw.crimson_hills_2306"})
    v_s2 = _send_arc(session, "northeast_wilds", "seal_slice1_warrant_2306")
    nw_s2 = v_s2.regional_arcs.northeast_wilds
    assert nw_s2 is not None and nw_s2.slice == "slice2" and nw_s2.party_xp == 100_000

    # Slice 2: 2201 Cursed Black-Stone Castle -> Daylight -> Inspect -> Wait for Full Moon -> live scene swap!
    v_2201 = _send_arc(session, "northeast_wilds", "travel_to", {"destination": "loc.bmnw.black_stone_castle_2201"})
    nw_day = v_2201.regional_arcs.northeast_wilds
    assert nw_day.hex_code == "2201"
    assert nw_day.is_full_moon is False
    assert nw_day.scene_url == nw_mod.NORTHEAST_WILDS_SCENES["loc.bmnw.black_stone_castle_2201"]

    v_insp = _send_arc(session, "northeast_wilds", "inspect_black_stone_castle_2201")
    assert v_insp.regional_arcs.northeast_wilds.castle_raven_log_recovered is True
    assert v_insp.regional_arcs.northeast_wilds.castle_stone_linked is True

    v_fm = _send_arc(session, "northeast_wilds", "wait_for_full_moon_2201")
    nw_fm = v_fm.regional_arcs.northeast_wilds
    assert nw_fm.is_full_moon is True
    assert nw_fm.scene_url == nw_mod.NORTHEAST_WILDS_SCENES["loc.bmnw.black_stone_castle_2201:fullmoon"]
    assert nw_fm.scene_url != nw_day.scene_url

    # Arm Moon-Ward Salts -> live 3D Full-Moon Curse Host combat -> verify buff & retreat cleanup -> consecrate (+2 Viz).
    _send_arc(session, "northeast_wilds", "arm_tactical_prep", {"item_id": "silvered_moon_salts"})
    v_fm_cbt = _send_arc(
        session,
        "northeast_wilds",
        "start_tactical_combat",
        {"encounter_id": "encounter.bmnw.2201_cursed_castle_fullmoon"},
    )
    assert v_fm_cbt.combat is not None
    ghosts = [u for u in v_fm_cbt.combat.units if u.kind == "cursed_ghost"]
    assert len(ghosts) == 2
    assert any(u.kind == "wraith" for u in v_fm_cbt.combat.units)
    assert all("nw_moon_salts" in u.conditions for u in v_fm_cbt.combat.units if u.controller == "player")
    ca.retreat_active_arc_combat(session, expected_revision=session.state.revision)
    assert all("nw_moon_salts" not in u.conditions for u in session.state.party.units.values())

    v_cons = _send_arc(session, "northeast_wilds", "consecrate_black_stone_castle_2201")
    assert v_cons.regional_arcs.northeast_wilds.viz_total == 2

    # 2401 Giant Ant Warrens: exterior -> survey -> descend to Queen's Chamber (live view swap!).
    v_2401 = _send_arc(session, "northeast_wilds", "travel_to", {"destination": "loc.bmnw.ant_warrens_2401"})
    nw_ext = v_2401.regional_arcs.northeast_wilds
    assert nw_ext.warren_view == "river_valley"
    assert nw_ext.scene_url == nw_mod.NORTHEAST_WILDS_SCENES["loc.bmnw.ant_warrens_2401"]

    _send_arc(session, "northeast_wilds", "survey_ant_warrens_2401")
    v_ch = _send_arc(session, "northeast_wilds", "toggle_warren_view_2401", {"view": "queens_chamber"})
    nw_ch = v_ch.regional_arcs.northeast_wilds
    assert nw_ch.warren_view == "queens_chamber"
    assert nw_ch.scene_url == nw_mod.NORTHEAST_WILDS_SCENES["loc.bmnw.ant_warrens_2401:chamber"]
    assert nw_ch.scene_url != nw_ext.scene_url

    # Arm Formic-Proof Chalk & Lye Balm -> live 3D Huge Ant Queen + Ankhegs + Scorpions -> withdraw -> cull 60 eggs (+3 Viz).
    _send_arc(session, "northeast_wilds", "arm_tactical_prep", {"item_id": "alkali_ant_balm"})
    v_ant_cbt = _send_arc(
        session,
        "northeast_wilds",
        "start_tactical_combat",
        {"encounter_id": "encounter.bmnw.2401_ant_queen_chamber"},
    )
    assert v_ant_cbt.combat is not None
    ant_units = [u for u in v_ant_cbt.combat.units if u.kind == "giant_ant"]
    assert len(ant_units) == 5
    huge_queens = [u for u in ant_units if u.footprint_w == 3 and u.footprint_h == 3]
    large_guards = [u for u in ant_units if u.footprint_w == 2 and u.footprint_h == 2]
    assert len(huge_queens) == 1 and len(large_guards) == 4
    assert all("nw_ant_balm" in u.conditions for u in v_ant_cbt.combat.units if u.controller == "player")
    ca.retreat_active_arc_combat(session, expected_revision=session.state.revision)
    assert all("nw_ant_balm" not in u.conditions for u in session.state.party.units.values())

    v_eggs = _send_arc(session, "northeast_wilds", "cull_ant_eggs_pollen_2401")
    nw_eggs = v_eggs.regional_arcs.northeast_wilds
    assert nw_eggs.ant_eggs_sorted == 60
    assert nw_eggs.ant_egg_viz_yielded == 3
    assert nw_eggs.viz_total == 5

    # Buried 10'x10'x10' Cube Threshold Sentinel: live 3D Stone Golem combat victory & settlement (+2 Viz = 7)!
    v_golem_cbt = _send_arc(
        session,
        "northeast_wilds",
        "start_tactical_combat",
        {"encounter_id": "encounter.bmnw.2401_cube_sentinel"},
    )
    assert v_golem_cbt.combat is not None
    golems = [u for u in v_golem_cbt.combat.units if u.kind == "stone_golem"]
    assert len(golems) == 1 and golems[0].footprint_w == 2 and golems[0].footprint_h == 2
    assert golems[0].hp_max == 220 and golems[0].armor_class == 18

    game = session._arc_combat.game
    game.deployment_pending = False
    for u in game.units.values():
        if u.controller == "ai":
            u.hp = 0
            u.dead = True
    game._check_combat_over()
    assert ca.settle_active_arc_combat_if_done(session) is True
    v_after_golem = project(session)
    assert v_after_golem.combat is None
    assert v_after_golem.regional_arcs.northeast_wilds.viz_total == 7

    # Return to cleared 2201 Black-Stone Castle & seal Chronicle -> 248,000 party XP + ending!
    _send_arc(session, "northeast_wilds", "travel_to", {"destination": "loc.bmnw.black_stone_castle_2201"})
    v_end = _send_arc(session, "northeast_wilds", "debrief_northeast_wilds")
    nw_end = v_end.regional_arcs.northeast_wilds
    assert nw_end.party_xp == 248_000
    assert nw_end.viz_total == 7
    assert nw_end.rumor18_refuted is True
    assert nw_end.ending_text is not None

    # Verify Northeast-Wilds-only snapshot refuses baseline-v1 downgrade before entering any other arc.
    nw_only_region = session.saved_region()
    assert nw_only_region is not None and nw_only_region.northeast_wilds is not None
    with pytest.raises(ValueError, match="northeast_wilds_cannot_downgrade_to_baseline_v1"):
        nw_only_region.to_baseline_v1_stored_arc_dict()

    # 5-way bidirectional VizLedger sync propagates 7 Viz cleanly across Greywoods, Southern Frontier, Western Wilds & Smoking Bay!
    for enter_method, attr_name in (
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

    # True SQLite restart & v7 snapshot decode.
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
    assert region is not None and region.northeast_wilds is not None
    assert decode_regional_snapshot_json(region.canonical_json()) == region


def test_northeast_wilds_check_demos_place_all_five_creatures() -> None:
    from demo_catalog import DEMO_METHODS

    for demo_key, expected_kind, expected_fp in (
        ("pixie_sprite", "pixie_sprite", 1),
        ("treant", "treant", 3),
        ("cursed_ghost", "cursed_ghost", 1),
        ("giant_ant", "giant_ant", 2),
        ("stone_golem", "stone_golem", 2),
    ):
        gs = GameSession()
        getattr(gs, DEMO_METHODS[demo_key])()
        matches = [u for u in gs.units.values() if u.kind == expected_kind]
        assert len(matches) == 1, f"Demo {demo_key} did not spawn {expected_kind}"
        assert matches[0].footprint_w == expected_fp and matches[0].footprint_h == expected_fp
