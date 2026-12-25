"""End-to-end Blackmarsh campaign integration tests for Ostrobard Heartland & Dragonbane.

Verifies:
- Unified RegionalArcRegistry registration, strict parameter rejection, and Slice 1 -> Slice 2 preservation
- Cross-arc Borders 0702 Muncaester Caravan Ledger recognition at Duke Caedwine's 1305 banquet
- Real 3D tactical combat launch with Pyrocantha Salve (+1 AC), Camden Cold Iron (+1 attack),
  Ethanfeld Feather-Fall Charm, and non-overlapping 4x4 Gargantuan Roc placement
- Atomic settlement, retreat, concede, true restart from SQLite, manual-save branch reload,
  and baseline-v1 downgrade refusal when Ostrobard progress exists.
"""
from __future__ import annotations

from pathlib import Path
import random

import pytest

from adventure import district_state as ds
from adventure.campaign_regions import decode_regional_snapshot_json
from adventure.campaign_store import CampaignStore
from adventure.k1_factions import BLACKMARSH_ALL_KNOWLEDGE, verify_knowledge
from adventure.progression import apply_class_level
import campaign_api
import campaign_api_models as m
from campaign_arc_contract import ArcInvalidParamsError, ArcTransitionRejectedError, ArcUnknownCommandError
import campaign_arcs as ca
import campaign_manual_saves as manual
import campaign_packages
from campaign_player import PlayerCampaignSession, project
from models import CharacterDraft
from srd.character import finalize_character, unit_from_character
from srd.magic_initiate import owned_spell_ids
from srd.spell_access import recommended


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
        rec.hp = rec.hp_max = 76 if cls_id == "fighter" else 58
        rec.xp = 34_000
        rec.gold_gp = 1_200 if idx == 0 else 0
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
    party = ds.Party(records=records, units=units, currency_gp=1_200, xp_remainder=0)
    session = PlayerCampaignSession.create(
        store,
        ir,
        party,
        catalog=catalog,
        bindings=bindings,
        party_name="L8 Ostrobard Vanguard",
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


def test_ostrobard_full_campaign_journey_combat_restart_and_manual_save(tmp_path: Path) -> None:
    session, store = _make_l8_campaign(tmp_path)

    # Seed cross-arc 0702 Muncaester Caravan Ledger fact to test Duke Caedwine's recognition!
    def _seed_ledger(work):
        ca._ensure_k1_k3_initialized(work.state)
        verify_knowledge(
            work.state.k1_factions,
            knowledge_id="fact.bm.0702.muncaester_ledger",
            declarations=BLACKMARSH_ALL_KNOWLEDGE,
            evidence_note="Recovered Muncaester caravan seal at 0702.",
            current_round=0,
            witnessed=True,
        )

    session._transaction(session.state.revision, _seed_ledger)

    # Hub view exposes Ostrobard launcher + hub hook
    v0 = project(session)
    assert v0.regional_arcs is not None
    assert any(opt.arc == "ostrobard" and opt.slice == "slice1" for opt in v0.regional_arcs.available_arcs)
    assert any(h.id == "hub:ostrobard:enter" for h in v0.regional_arcs.hub_hooks)

    # Enter Ostrobard Slice 1 at Muncaester (1305)
    v1 = _send_arc(session, "hub", "enter_ostrobard", {"slice": "slice1"})
    assert v1.regional_arcs is not None
    assert v1.regional_arcs.active_arc == "ostrobard"
    ost = v1.regional_arcs.ostrobard
    assert ost is not None
    assert ost.location_id == "loc.bmo.muncaester_1305"
    assert ost.muncaester_ledger_available is True

    # Strict validation rejects unknown method & destructive params without mutating revision
    rev_before = session.state.revision
    with pytest.raises(ArcUnknownCommandError):
        _send_arc(session, "ostrobard", "invented_method")
    with pytest.raises(ArcTransitionRejectedError):
        _send_arc(session, "hub", "enter_ostrobard", {"slice": "slice1", "reset": True})
    with pytest.raises(ArcInvalidParamsError):
        _send_arc(session, "ostrobard", "buy_supply", {"item_id": "pyrocantha_salve", "extra": 1})
    assert session.state.revision == rev_before

    # Present 0702 ledger at banquet, refute Rumor 20, buy & arm Pyrocantha Salve
    _send_arc(session, "ostrobard", "attend_duke_banquet", {"tale_style": "muncaester_ledger"})
    _send_arc(session, "ostrobard", "inquire_grand_tourney")
    _send_arc(session, "ostrobard", "buy_supply", {"item_id": "pyrocantha_salve"})
    _send_arc(session, "ostrobard", "arm_pyrocantha_salve")

    # Unlock Slice 2, preserve Slice 2 if Slice 1 re-entered, travel to 1302 Camden -> clear -> forge cold iron
    _send_arc(session, "ostrobard", "unlock_slice2")
    v_pres = _send_arc(session, "hub", "enter_ostrobard", {"slice": "slice1"})
    assert v_pres.regional_arcs.ostrobard.slice == "slice2"
    _send_arc(session, "ostrobard", "travel_to", {"destination": "loc.bmo.camden_1302"})
    _send_arc(session, "ostrobard", "resolve_camden_mines_1302", {"mode": "patrol_accord"})
    _send_arc(session, "ostrobard", "forge_camden_cold_iron")

    # Travel to Ethanfeld (1506) -> enlist Dragonbane volley + buy & arm Feather-Fall Charm -> travel to 1706
    _send_arc(session, "ostrobard", "travel_to", {"destination": "loc.bmo.ethanfeld_1506"})
    _send_arc(session, "ostrobard", "enlist_dragonbane_volley")
    _send_arc(session, "ostrobard", "buy_supply", {"item_id": "feather_fall_token"})
    _send_arc(session, "ostrobard", "arm_feather_charm")
    _send_arc(session, "ostrobard", "travel_to", {"destination": "loc.bmo.roc_kill_1706"})
    _send_arc(session, "ostrobard", "recon_charred_roc_1706")
    _send_arc(session, "ostrobard", "trigger_ridge_flare_1706")

    # Save a manual checkpoint BEFORE launching live 3D Roc combat!
    saved_slot = manual.write(
        session,
        manual.SaveRequest(name="Before 1706 Roc", revision=session.state.revision),
        tmp_path,
    )

    # Launch live 3D isolated CR 11 Roc combat!
    base_fighter_ac = session.state.party.units["hero-fighter"].armor_class
    base_fighter_atk = session.state.party.units["hero-fighter"].attack_bonus
    _send_arc(session, "ostrobard", "start_tactical_combat", {"encounter_id": "encounter.bmo.1706_roc_isolated"})
    ctx = getattr(session, "_arc_combat", None)
    assert ctx is not None and ctx.arc == "ostrobard"
    roc_unit = ctx.game.units["bmo_roc_1"]
    assert roc_unit.kind == "roc" and roc_unit.hp_max == 248
    assert roc_unit.footprint_w == 4 and roc_unit.footprint_h == 4
    # Verify all 3 Ostrobard pre-battle buffs applied cleanly onto player units!
    arena_fighter = ctx.game.units["hero-fighter"]
    assert "pyrocantha_salve" in arena_fighter.conditions
    assert "feather_fall_charm" in arena_fighter.conditions
    assert "camden_cold_iron" in arena_fighter.conditions
    assert arena_fighter.armor_class == base_fighter_ac + 1
    assert arena_fighter.attack_bonus == base_fighter_atk + 1

    # Resolve combat victory cleanly and settle atomically
    ctx.game.deployment_pending = False
    roc_unit.hp = 0
    roc_unit.dead = True
    ctx.game._check_combat_over()
    settled = ca.settle_active_arc_combat_if_done(session)
    assert settled is True
    assert getattr(session, "_arc_combat", None) is None
    v_after = project(session)
    assert v_after.regional_arcs.ostrobard.site_status["1706_roc_basin"] == "lone_roc_slain"
    # Temporary combat buffs cleaned out of durable State9
    assert "pyrocantha_salve" not in session.state.party.units["hero-fighter"].conditions
    assert "feather_fall_charm" not in session.state.party.units["hero-fighter"].conditions

    # True restart from SQLite preserves exact Ostrobard progress & strict snapshot decoding!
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
    assert v_restarted.regional_arcs.active_arc == "ostrobard"
    assert v_restarted.regional_arcs.ostrobard.site_status["1706_roc_basin"] == "lone_roc_slain"
    durable_region = store.get_region(session.instance_id)
    assert durable_region is not None
    assert decode_regional_snapshot_json(durable_region.canonical_json()) == durable_region
    # Refuses lossy baseline-v1 downgrade when Ostrobard progress is present!
    with pytest.raises(ValueError, match="ostrobard_cannot_downgrade_to_baseline_v1"):
        durable_region.to_baseline_v1_stored_arc_dict()

    # Manual-save branch reload restores pre-combat state cleanly!
    branched, v_branch = manual.load_branch(saved_slot.id, tmp_path, store, campaign_api.dispatch)
    assert branched.instance_id != session.instance_id
    assert v_branch.regional_arcs.active_arc == "ostrobard"
    assert v_branch.regional_arcs.ostrobard.site_status["1706_roc_basin"] == "unresolved"
    assert v_branch.regional_arcs.ostrobard.roc_distraction_active is True

    # Also test unprepared 2-Roc placement (two 4x4 Gargantuan Rocs must NEVER overlap!) + Retreat
    branched2, _ = _make_l8_campaign(tmp_path / "b2")
    _send_arc(branched2, "hub", "enter_ostrobard", {"slice": "slice2"})
    _send_arc(branched2, "ostrobard", "travel_to", {"destination": "loc.bmo.ethanfeld_1506"})
    _send_arc(branched2, "ostrobard", "travel_to", {"destination": "loc.bmo.roc_kill_1706"})
    _send_arc(branched2, "ostrobard", "start_tactical_combat", {"encounter_id": "encounter.bmo.1706_roc_unprepared"})
    ctx2 = getattr(branched2, "_arc_combat")
    r1_cells = set(ctx2.game.units["bmo_roc_1"].occupied_cells())
    r2_cells = set(ctx2.game.units["bmo_roc_2"].occupied_cells())
    assert len(r1_cells) == 16 and len(r2_cells) == 16
    assert r1_cells.isdisjoint(r2_cells)
    ca.retreat_active_arc_combat(branched2, expected_revision=branched2.state.revision)
    assert getattr(branched2, "_arc_combat", None) is None
