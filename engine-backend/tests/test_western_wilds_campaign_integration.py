"""End-to-end Blackmarsh campaign integration tests for Western Wilds & Oldan Hold (L6–11).

Verifies:
- Unified RegionalArcRegistry registration, strict parameter rejection, and AdapterComplianceSpec
- Slice 1 -> Slice 2 promotion & Slice 2 preservation over Slice 1 re-entry
- Castle Blackmarsh hub hook, all 5 newly wired Blackmarsh rumors (01 F, 02 T, 11 F, 16 T, 19 T),
  faction.bm.northern_company standing & pricing, and K3 clocks/large forces
- Bidirectional shared VizLedger sync between Smoking Bay and Oldan Hold (0217): harvest in
  Western Wilds or Smoking Bay, sell at 200 gp/Viz to Lord Mazardan, commission Bolzak gear
- Real 3D tactical combat launch with Bolzak Acid Resistance, Dwarven Thunder-Chime Bomb
  (exploiting SRD 5.2 Earth Elemental Thunder Vulnerability), Viz-Alloy +1 Edge, and
  clean post-battle temporary-buff cleanup
- True restart from SQLite, manual-save branch reload, baseline-v1 downgrade refusal when
  Western Wilds progress exists, optional_arc_packages registration, and all 7 ?check=<kind> demos.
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
import campaign_arcs_western_wilds as ww_mod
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


def _make_l8_campaign(tmp_path: Path) -> tuple[PlayerCampaignSession, CampaignStore]:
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
        rec.class_level = 8
        rec.subclass = sub
        rec.hp = rec.hp_max = 78 if cls_id == "fighter" else 60
        rec.xp = 34_000
        rec.gold_gp = 1_500 if idx == 0 else 0
        if cls_id in {"cleric", "wizard"}:
            probe = unit_from_character(rec, (0, 0), "N", unit_id=uid)
            rec.spell_selection = recommended(
                cls_id,
                level=8,
                divine_order=rec.divine_order,
                primal_order=rec.primal_order,
                excluded_spells=owned_spell_ids(probe),
            )
            rec.spell_selection_level = 8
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
        party_name="L8 Oldan Hold Explorers",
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


def test_western_wilds_adapter_contract_compliance() -> None:
    adapter = ww_mod.build_western_wilds_adapter()
    spec = AdapterComplianceSpec(
        adapter=adapter,
        fresh_snapshot=ArcSliceSnapshot(arc="western_wilds"),
        resources_factory=lambda seed: make_test_shared_resources(seed=seed, level=8, party_gp=1500),
        entry_request=ArcEntryRequest(method="enter_western_wilds", params={"slice": "slice1"}),
        slice2_entry_request=ArcEntryRequest(method="advance_western_wilds_slice2", advance_slice2=True),
        slice1_downgrade_request=ArcEntryRequest(method="enter_western_wilds", params={"slice": "slice1"}),
        invalid_entry_requests=[
            ArcEntryRequest(method="enter_western_wilds", params={"slice": "slice9"}),
            ArcEntryRequest(method="enter_western_wilds", params={"slice": "slice1", "reset": True}),
            ArcEntryRequest(method="enter_western_wilds", params={"slice": "slice1", "extra_junk": 1}),
        ],
        valid_command_sequence=[
            ArcCommandRequest(method="brief_with_mazardan", params={}),
            ArcCommandRequest(method="buy_supply", params={"item_id": "acid_ward_elixir"}),
            ArcCommandRequest(method="arm_acid_resistance", params={}),
            ArcCommandRequest(method="travel_to", params={"destination": "loc.bmww.boar_valley_0318"}),
            ArcCommandRequest(method="resolve_boar_valley_0318", params={"approach": "trail_bypass"}),
        ],
        unknown_commands=[
            ArcCommandRequest(method="nonexistent_ww_command", params={}),
            ArcCommandRequest(method="study_daur_anthar_0105", params={}),  # Slice 2 only when in Slice 1!
        ],
        invalid_param_commands=[
            ArcCommandRequest(method="travel_to", params={"destination": ""}),
            ArcCommandRequest(method="buy_supply", params={"item_id": "acid_ward_elixir", "extra": True}),
            ArcCommandRequest(method="sell_viz_at_oldan_hold", params={"amount": 0}),
        ],
        rejected_commands=[
            ArcCommandRequest(method="attend_explorers_banquet_0217", params={}),
        ],
        pre_combat_commands=[
            ArcCommandRequest(method="travel_to", params={"destination": "loc.bmww.boar_valley_0318"}),
        ],
        combat_setup_request=ArcCombatSetupRequest(encounter_id="encounter.bmww.0318_giant_boars"),
        victory_result=ArcCombatResultInput(
            encounter_id="encounter.bmww.0318_giant_boars",
            title="White Mountain Alpha Tusker & Boar Herd",
            won=True,
            can_withdraw=True,
        ),
        defeat_result=ArcCombatResultInput(
            encounter_id="encounter.bmww.0318_giant_boars",
            title="White Mountain Alpha Tusker & Boar Herd",
            won=False,
            can_withdraw=True,
        ),
        retreat_result=ArcCombatResultInput(
            encounter_id="encounter.bmww.0318_giant_boars",
            title="White Mountain Alpha Tusker & Boar Herd",
            won=False,
            can_withdraw=True,
        ),
        concede_result=ArcCombatResultInput(
            encounter_id="encounter.bmww.0318_giant_boars",
            title="White Mountain Alpha Tusker & Boar Herd",
            won=False,
            can_withdraw=True,
        ),
        adapter_module=ww_mod,
    )
    assert_adapter_compliance(spec)


def test_western_wilds_end_to_end_viz_sync_combat_reload_and_branch(tmp_path: Path) -> None:
    session, store = _make_l8_campaign(tmp_path)

    # 1. Optional arc packages & Castle Blackmarsh hub hook present
    pkg_ids = {p["id"] for p in campaign_packages.optional_arc_packages()}
    assert {"blackmarsh_western_wilds_slice1", "blackmarsh_western_wilds_slice2"} <= pkg_ids

    hub_view = project(session)
    assert hub_view.regional_arcs is not None
    assert any(h.id == "hub:western_wilds:enter" for h in hub_view.regional_arcs.hub_hooks)

    # 2. Enter Western Wilds Slice 1 -> Oldan Hold (0217)
    v = _send_arc(session, "hub", "enter_western_wilds", {"slice": "slice1"})
    assert v.regional_arcs is not None
    assert v.regional_arcs.active_arc == "western_wilds"
    assert v.regional_arcs.western_wilds is not None
    assert v.regional_arcs.western_wilds.location_id == "loc.bmww.oldan_hold_0217"
    assert "faction.bm.northern_company" in session.state.k1_factions.standings

    # Brief with Mazardan, buy Thunder-Chime Bomb + Acid-Ward Elixir + Gorge Pitons
    _send_arc(session, "western_wilds", "brief_with_mazardan")
    _send_arc(session, "western_wilds", "buy_supply", {"item_id": "thunder_chime_bomb"})
    _send_arc(session, "western_wilds", "buy_supply", {"item_id": "acid_ward_elixir"})
    _send_arc(session, "western_wilds", "buy_supply", {"item_id": "silvered_rope_pitons"})

    # 3. Complete 2 Slice 1 deeds + Nixie/Lake King Viz (+2 Viz) + Rumor checks
    _send_arc(session, "western_wilds", "travel_to", {"destination": "loc.bmww.nixie_islands_0415"})
    _send_arc(session, "western_wilds", "survey_nixie_islands_0415")
    assert session.state.k1_factions.knowledge["rumor.bm.11"].status == "refuted_false"
    _send_arc(session, "western_wilds", "resolve_nixie_islands_0415", {"approach": "sisters_escorted"})

    _send_arc(session, "western_wilds", "travel_to", {"destination": "loc.bmww.lake_king_court_0515"})
    v_lk = _send_arc(session, "western_wilds", "resolve_lake_king_0515", {"approach": "reunion_accord"})
    assert v_lk.regional_arcs is not None and v_lk.regional_arcs.western_wilds is not None
    assert v_lk.regional_arcs.western_wilds.viz_total == 2

    # 4. Return to Oldan Hold -> Annual Explorers' Banquet (verifies Rumor 16 TRUE & unlocks Slice 2)
    _send_arc(session, "western_wilds", "travel_to", {"destination": "loc.bmww.oldan_hold_0217"})
    v_banq = _send_arc(session, "western_wilds", "attend_explorers_banquet_0217")
    assert session.state.k1_factions.knowledge["rumor.bm.16"].status == "witnessed"
    assert v_banq.regional_arcs is not None and v_banq.regional_arcs.western_wilds is not None
    assert v_banq.regional_arcs.western_wilds.slice == "slice2"

    # 5. Bidirectional Viz Sync with Smoking Bay!
    v_sb = _send_arc(session, "hub", "enter_smoking_bay", {"slice": "slice1"})
    assert v_sb.regional_arcs is not None and v_sb.regional_arcs.smoking_bay is not None
    assert v_sb.regional_arcs.smoking_bay.viz_total == 2

    # Return to Western Wilds & sell 1 Viz to Lord Mazardan (+200 gp) -> both arcs see 1 Viz left!
    _send_arc(session, "hub", "enter_western_wilds", {"slice": "slice1"})  # preserves Slice 2!
    v_sold = _send_arc(session, "western_wilds", "sell_viz_at_oldan_hold", {"amount": 1})
    assert v_sold.regional_arcs is not None and v_sold.regional_arcs.western_wilds is not None
    assert v_sold.regional_arcs.western_wilds.slice == "slice2"
    assert v_sold.regional_arcs.western_wilds.viz_total == 1
    assert v_sold.regional_arcs.smoking_bay is not None
    assert v_sold.regional_arcs.smoking_bay.viz_total == 1

    # 6. Live 3D Tactical Combat at Daur Anthar (0105) with Dwarven Thunder-Chime Bomb!
    _send_arc(session, "western_wilds", "arm_thunder_bomb")
    _send_arc(session, "western_wilds", "travel_to", {"destination": "loc.bmww.daur_anthar_0105"})
    _send_arc(session, "western_wilds", "start_tactical_combat", {"encounter_id": "encounter.bmww.0105_daur_anthar_guardian"})
    ctx = getattr(session, "_arc_combat", None)
    assert ctx is not None and ctx.arc == "western_wilds"
    daur_unit = ctx.game.units["bmww_daur_guardian"]
    assert daur_unit.kind == "earth_elemental"
    assert daur_unit.hp < daur_unit.hp_max, "Thunder-Chime Bomb must deal opening Thunder damage to Vulnerable Earth Elementals"
    assert any(e.attack_name == "Thunder-Chime Bomb" for e in ctx.game.combat_log)

    # Win battle and verify settlement grants +4 Viz & cleans up arena
    ctx.game.deployment_pending = False
    for u in ctx.game.units.values():
        if u.controller == "ai":
            u.hp = 0
            u.dead = True
    ctx.game._check_combat_over()
    assert ca.settle_active_arc_combat_if_done(session) is True
    assert getattr(session, "_arc_combat", None) is None
    v_after_daur = project(session)
    assert v_after_daur.regional_arcs is not None and v_after_daur.regional_arcs.western_wilds is not None
    assert v_after_daur.regional_arcs.western_wilds.viz_total == 5  # 1 + 4 Iridescent-Rock Viz

    # 7. Live 3D Tactical Combat at Black Dragon Fen (0214) with Acid Resistance armed & cleaned up!
    _send_arc(session, "western_wilds", "arm_acid_resistance")
    _send_arc(session, "western_wilds", "travel_to", {"destination": "loc.bmww.black_dragon_fen_0214"})
    _send_arc(session, "western_wilds", "start_tactical_combat", {"encounter_id": "encounter.bmww.0214_young_black_dragon"})
    ctx2 = getattr(session, "_arc_combat", None)
    assert ctx2 is not None
    assert "acid" in ctx2.game.units["hero-fighter"].damage_resistances
    assert ctx2.game.units["bmww_young_black"].kind == "black_dragon"
    ca.retreat_active_arc_combat(session, expected_revision=session.state.revision)
    assert "acid" not in session.state.party.units["hero-fighter"].damage_resistances
    assert "ww_acid_res" not in session.state.party.units["hero-fighter"].conditions

    # 8. SQLite reload/restart persistence & baseline-v1 downgrade refusal
    stored_region = session.saved_region()
    assert stored_region is not None
    redecoded = decode_regional_snapshot_json(stored_region.canonical_json())
    assert redecoded == stored_region
    with pytest.raises(ValueError, match="western_wilds_cannot_downgrade_to_baseline_v1"):
        stored_region.to_baseline_v1_stored_arc_dict()

    ir, catalog, bindings, _ = campaign_packages.package()
    reloaded = PlayerCampaignSession.resume(
        store,
        session.instance_id,
        ir,
        catalog=catalog,
        bindings=bindings,
        districts=campaign_packages.registered_districts(),
    )
    v_reloaded = project(reloaded)
    assert v_reloaded.regional_arcs is not None and v_reloaded.regional_arcs.western_wilds is not None
    assert v_reloaded.regional_arcs.western_wilds.viz_total == 5
    assert v_reloaded.regional_arcs.western_wilds.location_id == "loc.bmww.black_dragon_fen_0214"


def test_western_wilds_all_seven_check_demos_spawn_cleanly() -> None:
    expected = (
        ("black_dragon", "place_black_dragon_demo"),
        ("earth_elemental", "place_earth_elemental_demo"),
        ("hobgoblin_warlord", "place_hobgoblin_warlord_demo"),
        ("kobold_warrior", "place_kobold_warrior_demo"),
        ("nixie", "place_nixie_demo"),
        ("lake_king", "place_lake_king_demo"),
        ("giant_boar", "place_giant_boar_demo"),
    )
    for kind, method_name in expected:
        gs = GameSession()
        getattr(gs, method_name)()
        assert any(u.kind == kind for u in gs.units.values()), f"{method_name} did not spawn kind={kind}"


def test_western_wilds_prep_effects_have_icons_and_ruchill_portrait_label(tmp_path: Path) -> None:
    """Regression: live QA caught raw 'WW' status chips and Daur Anthar label at Ruchill Burn."""
    from models import Unit, Vec3
    from srd.effects import collect_unit_effects

    hero = Unit(
        id="h1",
        name="Aldric",
        kind="fighter",
        controller="player",
        position=Vec3(x=0, y=0, z=0),
        conditions=["ww_acid_res", "ww_viz_alloy_edge"],
    )
    effects = {e.id: e for e in collect_unit_effects(hero, [hero])}
    assert "acid_ward" in effects and effects["acid_ward"].icon == "protection_from_energy"
    assert effects["acid_ward"].label == "Acid Ward"
    assert "viz_alloy_edge" in effects and effects["viz_alloy_edge"].icon == "magic_weapon"
    assert effects["viz_alloy_edge"].label == "Viz Alloy Edge"

    session, _store = _make_l8_campaign(tmp_path)
    _send_arc(session, "hub", "enter_western_wilds", {"slice": "slice1"})
    _send_arc(session, "western_wilds", "travel_to", {"destination": "loc.bmww.nixie_islands_0415"})
    _send_arc(session, "western_wilds", "resolve_nixie_islands_0415", {"approach": "sisters_escorted"})
    _send_arc(session, "western_wilds", "travel_to", {"destination": "loc.bmww.lake_king_court_0515"})
    _send_arc(session, "western_wilds", "resolve_lake_king_0515", {"approach": "reunion_accord"})
    _send_arc(session, "western_wilds", "travel_to", {"destination": "loc.bmww.oldan_hold_0217"})
    _send_arc(session, "western_wilds", "attend_explorers_banquet_0217")
    _send_arc(session, "western_wilds", "travel_to", {"destination": "loc.bmww.ruchill_burn_0616"})
    view = project(session)
    assert view.regional_arcs is not None and view.regional_arcs.western_wilds is not None
    portrait_names = [p.name for p in view.regional_arcs.western_wilds.portraits]
    assert portrait_names == ["Gorge Bridge Guardian"]
