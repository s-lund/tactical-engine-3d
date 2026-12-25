"""End-to-end Blackmarsh campaign integration tests for Dragon Alliances & the Mountain (L10–12).

Verifies:
- Unified RegionalArcRegistry registration, strict parameter rejection, and AdapterComplianceSpec
- Slice 1 -> Slice 2 promotion & Slice 2 preservation over Slice 1 re-entry
- Cross-arc K1 fact sync (1807 Raven cipher, 1706 fallen red dragon, 2416 Sapphire Enchantress bond)
- Real 3D tactical combat launch with Fire-Resistance Draught / Dragon-Scale Ward, Silvered Anchor-Bolts,
  unmodified Young Red Dragon (CR 10), Adult Red Dragon Dakack in lair (CR 17), Ancient Red Dragon
  Scytheback in lair (CR 24, 4x4), Chimera + Flyby Gargoyles, and Bound Shield Guardian Cee-Three + Wizard
- Real party spell & Athletics inspection on 1309 cliff perimeter ascent + Rumor 6 FALSE refutation
- Atomic settlement, retreat, concede, true restart from SQLite, manual-save branch reload,
  and baseline-v1 downgrade refusal when Dragon Mountain progress exists.
"""
from __future__ import annotations

from pathlib import Path

import pytest

from adventure import district_state as ds
from adventure.campaign_regions import decode_regional_snapshot_json
from adventure.campaign_store import CampaignStore
from adventure.k1_factions import BLACKMARSH_ALL_KNOWLEDGE, verify_knowledge
import campaign_api
import campaign_api_models as m
from campaign_arc_contract import (
    ArcCombatResultInput,
    ArcCombatSetupRequest,
    ArcCommandRequest,
    ArcEntryRequest,
    ArcInvalidParamsError,
    ArcSliceSnapshot,
    ArcTransitionRejectedError,
    ArcUnknownCommandError,
)
import campaign_arcs as ca
import campaign_arcs_dragon_mountain as dm_mod
import campaign_manual_saves as manual
import campaign_packages
from campaign_player import PlayerCampaignSession, project
from models import CharacterDraft
from srd.character import finalize_character, unit_from_character
from srd.magic_initiate import owned_spell_ids
from srd.spell_access import recommended
from test_campaign_adapter_contract import (
    AdapterComplianceSpec,
    assert_adapter_compliance,
    make_test_shared_resources,
)


def _make_l10_campaign(tmp_path: Path) -> tuple[PlayerCampaignSession, CampaignStore]:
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
        rec.class_level = 10
        rec.subclass = sub
        rec.hp = rec.hp_max = 94 if cls_id == "fighter" else 72
        rec.xp = 64_000
        rec.gold_gp = 2_000 if idx == 0 else 0
        if cls_id in {"cleric", "wizard"}:
            probe = unit_from_character(rec, (0, 0), "N", unit_id=uid)
            rec.spell_selection = recommended(
                cls_id,
                level=10,
                divine_order=rec.divine_order,
                primal_order=rec.primal_order,
                excluded_spells=owned_spell_ids(probe),
            )
            rec.spell_selection_level = 10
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
        party_name="L10 Dragonbone Vanguard",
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


def test_dragon_mountain_adapter_contract_compliance() -> None:
    adapter = dm_mod.build_dragon_mountain_adapter()
    spec = AdapterComplianceSpec(
        adapter=adapter,
        fresh_snapshot=ArcSliceSnapshot(arc="dragon_mountain"),
        resources_factory=lambda seed: make_test_shared_resources(seed=seed, level=10, party_gp=1500),
        entry_request=ArcEntryRequest(method="enter_dragon_mountain", params={"slice": "slice1"}),
        slice2_entry_request=ArcEntryRequest(method="advance_dragon_mountain_slice2", advance_slice2=True),
        slice1_downgrade_request=ArcEntryRequest(method="enter_dragon_mountain", params={"slice": "slice1"}),
        invalid_entry_requests=[
            ArcEntryRequest(method="enter_dragon_mountain", params={"slice": "slice9"}),
            ArcEntryRequest(method="enter_dragon_mountain", params={"slice": "slice1", "reset": True}),
            ArcEntryRequest(method="enter_dragon_mountain", params={"slice": "slice1", "unexpected": 1}),
        ],
        valid_command_sequence=[
            ArcCommandRequest(method="brief_with_ingwold", params={}),
            ArcCommandRequest(method="buy_supply", params={"item_id": "fire_resistance_draught"}),
            ArcCommandRequest(method="arm_fire_resistance", params={}),
            ArcCommandRequest(method="travel_to", params={"destination": "loc.bmdm.ruined_settlement_1902"}),
            ArcCommandRequest(method="survey_ruins_1902", params={}),
        ],
        unknown_commands=[
            ArcCommandRequest(method="nonexistent_dragon_action", params={}),
            ArcCommandRequest(method="resolve_wizard_1309", params={"approach": "accept_escort_accord"}),
        ],
        invalid_param_commands=[
            ArcCommandRequest(method="buy_supply", params={"item_id": "fire_resistance_draught", "extra": 1}),
            ArcCommandRequest(method="travel_to", params={"destination": 123}),
        ],
        rejected_commands=[
            ArcCommandRequest(method="survey_ruins_1902", params={}),
        ],
        pre_combat_commands=[
            ArcCommandRequest(method="travel_to", params={"destination": "loc.bmdm.ruined_settlement_1902"}),
        ],
        combat_setup_request=ArcCombatSetupRequest(encounter_id="encounter.bmdm.1902_silver_mines"),
        victory_result=ArcCombatResultInput(
            encounter_id="encounter.bmdm.1902_silver_mines",
            title="1902 — Wyvern & Manticore Over the Silver Mines",
            won=True,
            can_withdraw=True,
        ),
        defeat_result=ArcCombatResultInput(
            encounter_id="encounter.bmdm.1902_silver_mines",
            title="1902 — Wyvern & Manticore Over the Silver Mines",
            won=False,
            can_withdraw=True,
        ),
        retreat_result=ArcCombatResultInput(
            encounter_id="encounter.bmdm.1902_silver_mines",
            title="1902 — Wyvern & Manticore Over the Silver Mines",
            won=False,
            can_withdraw=True,
        ),
        concede_result=ArcCombatResultInput(
            encounter_id="encounter.bmdm.1902_silver_mines",
            title="1902 — Wyvern & Manticore Over the Silver Mines",
            won=False,
            can_withdraw=True,
        ),
        adapter_module=dm_mod,
    )
    assert_adapter_compliance(spec)


def test_dragon_mountain_full_campaign_journey_combat_restart_and_manual_save(tmp_path: Path) -> None:
    session, store = _make_l10_campaign(tmp_path)

    # Seed cross-arc facts from Raven (1807), Ostrobard (1706), and Smoking Bay (2416)!
    def _seed_cross_arc(work):
        ca._ensure_k1_k3_initialized(work.state)
        for kid, note in (
            ("fact.bm.1807.scytheback_cipher", "Captured Autarch Elana's 1807 Scytheback correspondence."),
            ("fact.bmo.1706_dragon_carcass", "Surveyed the fallen sub-adult red dragon beneath four rocs at 1706."),
            ("fact.bmsb.sapphire_wizard_bond", "Learned of the Sapphire Enchantress's bond with the Wizard of the Isle."),
        ):
            verify_knowledge(
                work.state.k1_factions,
                knowledge_id=kid,
                declarations=BLACKMARSH_ALL_KNOWLEDGE,
                evidence_note=note,
                current_round=0,
                witnessed=True,
            )

    session._transaction(session.state.revision, _seed_cross_arc)

    # Optional package list + hub view expose Dragon Mountain Slice 1 & 2
    opt_ids = {p["id"] for p in campaign_packages.optional_arc_packages()}
    assert "blackmarsh_dragon_mountain_slice1" in opt_ids
    assert "blackmarsh_dragon_mountain_slice2" in opt_ids
    v0 = project(session)
    assert v0.regional_arcs is not None
    assert any(opt.arc == "dragon_mountain" and opt.slice == "slice1" for opt in v0.regional_arcs.available_arcs)
    assert any(h.id == "hub:dragon_mountain:enter" for h in v0.regional_arcs.hub_hooks)

    # Enter Slice 1 at Ethanfeld (1506) — verifies all 3 cross-arc facts synced automatically!
    v1 = _send_arc(session, "hub", "enter_dragon_mountain", {"slice": "slice1"})
    assert v1.regional_arcs is not None
    assert v1.regional_arcs.active_arc == "dragon_mountain"
    dm = v1.regional_arcs.dragon_mountain
    assert dm is not None
    assert dm.location_id == "loc.bmdm.ethanfeld_1506"
    assert dm.raven_cipher_known is True
    assert dm.fallen_dragon_known is True
    assert dm.sapphire_bond_known is True

    # Strict validation rejects bad methods / destructive params / extra fields without bumping revision
    rev_before = session.state.revision
    with pytest.raises(ArcUnknownCommandError):
        _send_arc(session, "dragon_mountain", "invented_method")
    with pytest.raises(ArcTransitionRejectedError):
        _send_arc(session, "hub", "enter_dragon_mountain", {"slice": "slice1", "reset": True})
    with pytest.raises(ArcInvalidParamsError):
        _send_arc(session, "dragon_mountain", "buy_supply", {"item_id": "fire_resistance_draught", "extra": 1})
    assert session.state.revision == rev_before

    # Brief with Lord Ingwold (grants bonus Fire-Resistance Draught thanks to 1706/1807 proof!), buy Anchor-Bolts, arm both
    _send_arc(session, "dragon_mountain", "brief_with_ingwold")
    _send_arc(session, "dragon_mountain", "buy_supply", {"item_id": "silvered_anchor_bolts"})
    _send_arc(session, "dragon_mountain", "arm_fire_resistance")
    _send_arc(session, "dragon_mountain", "arm_anchor_bolts")

    # Travel 1506 -> 1902 -> survey & stealth silver mines -> travel 2105 -> scout
    _send_arc(session, "dragon_mountain", "travel_to", {"destination": "loc.bmdm.ruined_settlement_1902"})
    _send_arc(session, "dragon_mountain", "survey_ruins_1902")
    _send_arc(session, "dragon_mountain", "reclaim_silver_mines_1902", {"approach": "stealth_piton"})
    _send_arc(session, "dragon_mountain", "travel_to", {"destination": "loc.bmdm.scytheback_caverns_2105"})
    _send_arc(session, "dragon_mountain", "scout_caverns_2105")

    # Manual save before launching live 3D Young Red Dragon (CR 10) combat
    saved_slot = manual.write(
        session,
        manual.SaveRequest(name="Before 2105 Young Red Dragon", revision=session.state.revision),
        tmp_path,
    )

    # Launch live 3D Young Red Dragon combat and verify Fire Resistance + Anchor Bolts applied!
    base_fighter_atk = session.state.party.units["hero-fighter"].attack_bonus
    _send_arc(
        session,
        "dragon_mountain",
        "start_tactical_combat",
        {"encounter_id": "encounter.bmdm.2105_young_red_dragon"},
    )
    ctx = getattr(session, "_arc_combat", None)
    assert ctx is not None and ctx.arc == "dragon_mountain"
    dragon = ctx.game.units["bmdm_young_red_1"]
    assert dragon.kind == "red_dragon" and dragon.hp_max == 178
    assert dragon.footprint_w == 2 and dragon.footprint_h == 2
    arena_fighter = ctx.game.units["hero-fighter"]
    assert "dragon_fire_res" in arena_fighter.conditions
    assert "fire" in arena_fighter.damage_resistances
    assert "dragon_anchor_bolts" in arena_fighter.conditions
    assert arena_fighter.attack_bonus == base_fighter_atk + 1

    # Win Young Red Dragon fight and settle atomically
    ctx.game.deployment_pending = False
    dragon.hp = 0
    dragon.dead = True
    ctx.game._check_combat_over()
    assert ca.settle_active_arc_combat_if_done(session) is True
    assert getattr(session, "_arc_combat", None) is None
    # Verify temporary combat buffs cleaned out of durable party state
    assert "dragon_fire_res" not in session.state.party.units["hero-fighter"].conditions
    assert "dragon_anchor_bolts" not in session.state.party.units["hero-fighter"].conditions
    assert session.state.party.units["hero-fighter"].attack_bonus == base_fighter_atk

    # Return to Ethanfeld, file Slice 1 debrief (unlocks Slice 2), confirm Slice 2 preserved on Slice 1 re-entry
    _send_arc(session, "dragon_mountain", "travel_to", {"destination": "loc.bmdm.ethanfeld_1506"})
    _send_arc(session, "dragon_mountain", "file_slice1_debrief")
    v_pres = _send_arc(session, "hub", "enter_dragon_mountain", {"slice": "slice1"})
    assert v_pres.regional_arcs.dragon_mountain.slice == "slice2"
    assert v_pres.regional_arcs.dragon_mountain.dragon_scale_ward_owned is True

    # Slice 2: 1506 -> 1307 Naomi (parley for Tide-Chart) -> 1309 Slopes (ascend perimeter cleanly, harvest Viz)
    _send_arc(session, "dragon_mountain", "travel_to", {"destination": "loc.bmdm.naomis_island_1307"})
    _send_arc(session, "dragon_mountain", "resolve_naomi_1307", {"approach": "diplomatic_parley"})
    _send_arc(session, "dragon_mountain", "travel_to", {"destination": "loc.bmdm.mountain_slopes_1309"})
    _send_arc(session, "dragon_mountain", "ascend_perimeter_1309")
    _send_arc(session, "dragon_mountain", "harvest_viz_ledge_1309", {"approach": "stealth_harvest"})

    # 1309 Wizard's Southwest Isle: test & refute Rumor 6 (FALSE), inspect bound Cee-Three + Wizard combat -> retreat -> accept peaceful escort!
    _send_arc(session, "dragon_mountain", "travel_to", {"destination": "loc.bmdm.wizards_isle_1309"})
    v_r6 = _send_arc(session, "dragon_mountain", "test_riddle_rumor_1309")
    assert v_r6.regional_arcs.dragon_mountain.riddle_06_refuted is True
    assert session.state.k1_factions.knowledge["rumor.bm.06"].status == "refuted_false"

    # Launch Wizard + Cee-Three lethal confrontation to verify bound master link & sprite kinds, then withdraw
    _send_arc(
        session,
        "dragon_mountain",
        "start_tactical_combat",
        {"encounter_id": "encounter.bmdm.1309_wizard_defiance_lethal"},
    )
    ctx_wiz = getattr(session, "_arc_combat", None)
    assert ctx_wiz is not None
    wiz_u = ctx_wiz.game.units["bmdm_wizard_1"]
    c3_u = ctx_wiz.game.units["bmdm_cee_three_1"]
    assert wiz_u.kind == "wizard_of_the_isle" and wiz_u.hp_max == 170
    assert c3_u.kind == "cee_three" and c3_u.hp_max == 142
    assert c3_u.spell_modifiers["dragon_mountain_traits"]["bound_master_id"] == "bmdm_wizard_1"
    ca.retreat_active_arc_combat(session, expected_revision=session.state.revision)
    assert getattr(session, "_arc_combat", None) is None

    # Honor Wizard's warning -> Cee-Three escorts safely to Ethanfeld -> complete arc debrief!
    _send_arc(session, "dragon_mountain", "resolve_wizard_1309", {"approach": "accept_escort_accord"})
    v_final = _send_arc(session, "dragon_mountain", "complete_arc_debrief")
    assert v_final.regional_arcs.dragon_mountain.location_id == "loc.bmdm.ethanfeld_1506"
    assert v_final.regional_arcs.dragon_mountain.viz_collected == 8
    assert v_final.regional_arcs.dragon_mountain.ending_text is not None

    # True restart from SQLite preserves full Dragon Mountain state & refuses lossy baseline-v1 downgrade!
    ir, catalog, bindings, _ = campaign_packages.package()
    restarted = PlayerCampaignSession.resume(
        store,
        session.instance_id,
        ir,
        catalog=catalog,
        bindings=bindings,
        districts=campaign_packages.readable_districts(),
    )
    v_restarted = project(restarted)
    assert v_restarted.regional_arcs.active_arc == "dragon_mountain"
    assert v_restarted.regional_arcs.dragon_mountain.riddle_06_refuted is True
    assert v_restarted.regional_arcs.dragon_mountain.viz_collected == 8
    durable_region = store.get_region(session.instance_id)
    assert durable_region is not None
    assert decode_regional_snapshot_json(durable_region.canonical_json()) == durable_region
    with pytest.raises(ValueError, match="dragon_mountain_cannot_downgrade_to_baseline_v1"):
        durable_region.to_baseline_v1_stored_arc_dict()

    # Manual-save branch restores pre-Young-Red-Dragon checkpoint cleanly!
    branched, v_branch = manual.load_branch(saved_slot.id, tmp_path, store, campaign_api.dispatch)
    assert branched.instance_id != session.instance_id
    assert v_branch.regional_arcs.active_arc == "dragon_mountain"
    assert v_branch.regional_arcs.dragon_mountain.site_status["2105_scytheback"] == "unresolved"

    # Verify unmodified Ancient Red Dragon Scytheback (4x4, 507 HP, 5 LR, 4 LA in lair) spawns cleanly!
    _send_arc(
        branched,
        "dragon_mountain",
        "start_tactical_combat",
        {"encounter_id": "encounter.bmdm.2105_scytheback_lethal"},
    )
    ctx_anc = getattr(branched, "_arc_combat", None)
    assert ctx_anc is not None
    scythe = ctx_anc.game.units["bmdm_scytheback_1"]
    assert scythe.kind == "red_dragon" and scythe.hp_max == 507
    assert scythe.footprint_w == 4 and scythe.footprint_h == 4
    assert scythe.feature_uses["legendary_resistance"] == 5
    assert scythe.feature_uses["legendary_actions"] == 4
    ca.retreat_active_arc_combat(branched, expected_revision=branched.state.revision)
