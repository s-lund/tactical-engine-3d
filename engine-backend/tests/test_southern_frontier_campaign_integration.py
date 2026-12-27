"""End-to-end Blackmarsh campaign integration tests for Southern Frontier & Swamp Monolith (L6–10).

Verifies:
- Unified RegionalArcRegistry registration, strict parameter rejection, and AdapterComplianceSpec
- Slice 1 -> Slice 2 promotion & Slice 2 preservation over Slice 1 re-entry
- Castle Blackmarsh hub hook, 1518 Sir Dennis Langre suspecting Jorvik's Maracan, 1217 Hill Giant Steading,
  1306 Smuggler Fishing Isles, 1014 Chimera Nesting Island, 1609 Shelleater Kobold Clans, and 1709
  Full-Moon Weretiger Monolith reusing the 28-day Lunar Calendar + linking to 1309 Mountain That Fell stone
- Dynamic Full-Moon scene swap (`weretiger_monolith_fullmoon_1709-v1.png`) and bidirectional shared VizLedger
  sync with Western Wilds Oldan Hold (0217)
- Real 3D tactical combat launch with Huge 3×3 Hill Giant, Large 2×2 Chimera, Shelleater Kobolds, and Large 2×2
  Hybrid Weretiger plus Norbury tactical prep buffs & clean post-battle cleanup
- True restart from SQLite, manual-save reload, baseline-v1 downgrade refusal when Southern Frontier progress
  exists, optional_arc_packages registration, and ?check=<kind> demos (`hill_giant`, `weretiger`, `shelleater_chief`, `chimera`).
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
import campaign_arcs_southern_frontier as sf_mod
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
        party_name="L8 Norbury Frontier Wardens",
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


def test_southern_frontier_adapter_contract_compliance() -> None:
    adapter = sf_mod.build_southern_frontier_adapter()
    spec = AdapterComplianceSpec(
        adapter=adapter,
        fresh_snapshot=ArcSliceSnapshot(arc="southern_frontier"),
        resources_factory=lambda seed: make_test_shared_resources(seed=seed, level=8, party_gp=1500),
        entry_request=ArcEntryRequest(method="enter_southern_frontier", params={"slice": "slice1"}),
        slice2_entry_request=ArcEntryRequest(method="advance_southern_frontier_slice2", advance_slice2=True),
        slice1_downgrade_request=ArcEntryRequest(method="enter_southern_frontier", params={"slice": "slice1"}),
        invalid_entry_requests=[
            ArcEntryRequest(method="enter_southern_frontier", params={"slice": "slice9"}),
            ArcEntryRequest(method="enter_southern_frontier", params={"slice": "slice1", "reset": True}),
            ArcEntryRequest(method="enter_southern_frontier", params={"slice": "slice1", "extra_junk": 1}),
        ],
        valid_command_sequence=[
            ArcCommandRequest(method="brief_sir_dennis_1518", params={}),
            ArcCommandRequest(method="audit_maracan_dispatches_1518", params={}),
            ArcCommandRequest(method="buy_norbury_supply", params={"item_id": "fire_ward_oil"}),
            ArcCommandRequest(method="arm_tactical_prep", params={"item_id": "fire_ward_oil"}),
            ArcCommandRequest(method="travel_to", params={"destination": "loc.bmsf.hill_giant_steading_1217"}),
            ArcCommandRequest(method="scout_giant_steading_1217", params={}),
        ],
        unknown_commands=[
            ArcCommandRequest(method="nonexistent_sf_command", params={}),
            ArcCommandRequest(method="examine_monolith_stone_1709", params={}),  # Slice 2 only when in Slice 1!
        ],
        invalid_param_commands=[
            ArcCommandRequest(method="travel_to", params={"destination": ""}),
            ArcCommandRequest(method="buy_norbury_supply", params={"item_id": "fire_ward_oil", "extra": True}),
            ArcCommandRequest(method="broker_smuggler_charter_1306", params={"stance": "pirate_king"}),
        ],
        rejected_commands=[
            ArcCommandRequest(method="seal_slice1_charter_1518", params={}),
        ],
        pre_combat_commands=[
            ArcCommandRequest(method="travel_to", params={"destination": "loc.bmsf.hill_giant_steading_1217"}),
        ],
        combat_setup_request=ArcCombatSetupRequest(encounter_id="encounter.bmsf.1217_hill_giants"),
        victory_result=ArcCombatResultInput(
            encounter_id="encounter.bmsf.1217_hill_giants",
            title="Westwall Hill Giant Gate Vanguard",
            won=True,
            can_withdraw=True,
        ),
        defeat_result=ArcCombatResultInput(
            encounter_id="encounter.bmsf.1217_hill_giants",
            title="Westwall Hill Giant Gate Vanguard",
            won=False,
            can_withdraw=True,
        ),
        retreat_result=ArcCombatResultInput(
            encounter_id="encounter.bmsf.1217_hill_giants",
            title="Westwall Hill Giant Gate Vanguard",
            won=False,
            can_withdraw=True,
        ),
        concede_result=ArcCombatResultInput(
            encounter_id="encounter.bmsf.1217_hill_giants",
            title="Westwall Hill Giant Gate Vanguard",
            won=False,
            can_withdraw=True,
        ),
    )
    assert_adapter_compliance(spec)


def test_southern_frontier_full_campaign_journey_lunar_monolith_combat_viz_and_restart(tmp_path: Path) -> None:
    session, store = _make_l8_campaign(tmp_path)

    # Castle Blackmarsh hub exposes Southern Frontier hook.
    v0 = project(session)
    assert v0.regional_arcs is not None
    assert any(h.id == "hub:southern_frontier:enter" for h in v0.regional_arcs.hub_hooks)

    # Enter Slice 1 at 1518 Norbury Castle.
    v = _send_arc(session, "hub", "enter_southern_frontier", {"slice": "slice1"})
    assert v.regional_arcs is not None
    assert v.regional_arcs.active_arc == "southern_frontier"
    sf = v.regional_arcs.southern_frontier
    assert sf is not None and sf.hex_code == "1518"

    # Brief Sir Dennis, audit Maracan's dispatches, buy Fire-Ward & Silvered Moon-Oil.
    _send_arc(session, "southern_frontier", "brief_sir_dennis_1518")
    _send_arc(session, "southern_frontier", "audit_maracan_dispatches_1518")
    _send_arc(session, "southern_frontier", "buy_norbury_supply", {"item_id": "fire_ward_oil"})
    _send_arc(session, "southern_frontier", "buy_norbury_supply", {"item_id": "giant_bane_caltrops"})
    _send_arc(session, "southern_frontier", "arm_tactical_prep", {"item_id": "giant_bane_caltrops"})

    # 1217 Hill Giant Steading: launch live 3D Huge 3x3 Hill Giant combat & verify prep buffs + retreat cleanup.
    _send_arc(session, "southern_frontier", "travel_to", {"destination": "loc.bmsf.hill_giant_steading_1217"})
    v_fight = _send_arc(
        session,
        "southern_frontier",
        "start_tactical_combat",
        {"encounter_id": "encounter.bmsf.1217_hill_giants"},
    )
    assert v_fight.combat is not None
    giants = [u for u in v_fight.combat.units if u.kind == "hill_giant"]
    assert len(giants) == 2
    assert all(u.footprint_w == 3 and u.footprint_h == 3 for u in giants)
    heroes_in_fight = [u for u in v_fight.combat.units if u.controller == "player"]
    assert all("sf_giant_bane" in u.conditions for u in heroes_in_fight)

    # Withdraw cleanly and verify temporary sf_giant_bane buff cleaned up!
    ca.retreat_active_arc_combat(session, expected_revision=session.state.revision)
    assert all("sf_giant_bane" not in u.conditions for u in session.state.party.units.values())

    # Resolve 1217 & 1306 noncombat, seal Slice 1 Charter (unlocks Slice 2).
    _send_arc(session, "southern_frontier", "stampede_giant_steading_1217")
    _send_arc(session, "southern_frontier", "travel_to", {"destination": "loc.bmsf.smuggler_isles_1306"})
    _send_arc(session, "southern_frontier", "broker_smuggler_charter_1306", {"stance": "channel_truce"})
    _send_arc(session, "southern_frontier", "travel_to", {"destination": "loc.bmsf.norbury_castle_1518"})
    v_s2 = _send_arc(session, "southern_frontier", "seal_slice1_charter_1518")
    assert v_s2.regional_arcs is not None and v_s2.regional_arcs.southern_frontier is not None
    assert v_s2.regional_arcs.southern_frontier.slice == "slice2"

    # Slice 2: 1014 Chimera Island (Fire-Ward Oil armed + live 3D Chimera combat verify -> withdraw -> smoke salvage).
    _send_arc(session, "southern_frontier", "arm_tactical_prep", {"item_id": "fire_ward_oil"})
    _send_arc(session, "southern_frontier", "travel_to", {"destination": "loc.bmsf.chimera_island_1014"})
    v_ch = _send_arc(
        session,
        "southern_frontier",
        "start_tactical_combat",
        {"encounter_id": "encounter.bmsf.1014_chimera_pair"},
    )
    assert v_ch.combat is not None
    chimeras = [u for u in v_ch.combat.units if u.kind == "chimera"]
    assert len(chimeras) == 2
    assert all("sf_fire_ward" in u.conditions for u in v_ch.combat.units if u.controller == "player")
    ca.retreat_active_arc_combat(session, expected_revision=session.state.revision)
    _send_arc(session, "southern_frontier", "smoke_salvage_chimera_1014")

    # 1609 Shelleater Kobold Clans -> live 3D ambush check (shelleater_chief + kobold_warrior) -> withdraw -> arbitrate.
    _send_arc(session, "southern_frontier", "travel_to", {"destination": "loc.bmsf.shelleater_clans_1609"})
    v_sh = _send_arc(
        session,
        "southern_frontier",
        "start_tactical_combat",
        {"encounter_id": "encounter.bmsf.1609_shelleater_ambush"},
    )
    assert v_sh.combat is not None
    assert any(u.kind == "shelleater_chief" for u in v_sh.combat.units)
    assert any(u.kind == "kobold_warrior" for u in v_sh.combat.units)
    ca.retreat_active_arc_combat(session, expected_revision=session.state.revision)
    _send_arc(session, "southern_frontier", "arbitrate_shelleater_clans_1609")

    # 1709 Full-Moon Weretiger Monolith: examine stone (1309 link), wait for Full Moon, verify scene swap + rites + Viz!
    v_1709 = _send_arc(session, "southern_frontier", "travel_to", {"destination": "loc.bmsf.weretiger_monolith_1709"})
    sf_pre = v_1709.regional_arcs.southern_frontier
    assert sf_pre is not None
    _send_arc(session, "southern_frontier", "examine_monolith_stone_1709")
    if not sf_pre.is_full_moon:
        assert "weretiger_monolith_1709-v1.png" in sf_pre.scene_url
        v_1709 = _send_arc(session, "southern_frontier", "wait_for_full_moon_1709")
    sf_moon = v_1709.regional_arcs.southern_frontier
    assert sf_moon is not None and sf_moon.is_full_moon is True
    assert "weretiger_monolith_fullmoon_1709-v1.png" in sf_moon.scene_url
    assert "elves, humans, halflings, dwarves, orcs, goblins, and kobolds" in sf_moon.description.lower()

    # Launch live 3D Full-Moon Weretiger combat & verify Large 2x2 hybrid weretigers -> withdraw -> peaceful accord.
    v_wt = _send_arc(
        session,
        "southern_frontier",
        "start_tactical_combat",
        {"encounter_id": "encounter.bmsf.1709_weretiger_monolith"},
    )
    assert v_wt.combat is not None
    weretigers = [u for u in v_wt.combat.units if u.kind == "weretiger"]
    assert len(weretigers) == 3
    assert all(u.footprint_w == 2 and u.footprint_h == 2 for u in weretigers)
    ca.retreat_active_arc_combat(session, expected_revision=session.state.revision)

    _send_arc(session, "southern_frontier", "watch_full_moon_rites_1709")
    v_accord = _send_arc(session, "southern_frontier", "parley_monolith_accord_1709")
    assert v_accord.regional_arcs.southern_frontier.viz_total == 3

    # Final debrief at 1518 Norbury Castle.
    _send_arc(session, "southern_frontier", "travel_to", {"destination": "loc.bmsf.norbury_castle_1518"})
    v_end = _send_arc(session, "southern_frontier", "debrief_southern_frontier_1518")
    assert v_end.regional_arcs.southern_frontier.party_xp == 200_000
    assert v_end.regional_arcs.southern_frontier.ending_text is not None

    # Verify Southern Frontier-only snapshot refuses baseline-v1 downgrade before entering any other arc.
    sf_only_region = session.saved_region()
    assert sf_only_region is not None and sf_only_region.southern_frontier is not None
    with pytest.raises(ValueError, match="southern_frontier_cannot_downgrade_to_baseline_v1"):
        sf_only_region.to_baseline_v1_stored_arc_dict()

    # Shared Viz syncs cleanly into Western Wilds (0217 Oldan Hold)!
    _send_arc(session, "hub", "return_to_castle")
    v_ww = _send_arc(session, "hub", "enter_western_wilds", {"slice": "slice1"})
    assert v_ww.regional_arcs.western_wilds is not None
    assert v_ww.regional_arcs.western_wilds.viz_total == 3

    # True SQLite restart & v5 snapshot decode.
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
    assert region is not None and region.southern_frontier is not None
    assert decode_regional_snapshot_json(region.canonical_json()) == region


def test_southern_frontier_check_demos_place_all_new_creatures() -> None:
    from demo_catalog import DEMO_METHODS

    for demo_key, expected_kind, expected_fp in (
        ("hill_giant", "hill_giant", 3),
        ("weretiger", "weretiger", 2),
        ("shelleater_chief", "shelleater_chief", 1),
        ("chimera", "chimera", 2),
        ("kobold_warrior", "kobold_warrior", 1),
    ):
        gs = GameSession()
        getattr(gs, DEMO_METHODS[demo_key])()
        matches = [u for u in gs.units.values() if u.kind == expected_kind]
        assert len(matches) == 1, f"Demo {demo_key} did not spawn {expected_kind}"
        assert matches[0].footprint_w == expected_fp and matches[0].footprint_h == expected_fp
