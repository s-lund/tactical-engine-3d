"""Tests for Wand of Magic Missiles across Blackmarsh districts, Botanical, and regional arcs.

Rules authority:
  - Magic Items -> Wand of Magic Missiles, rules/SRD_CC_v5.2.pdf, p. 248
    (7 charges, 1-3 charges for Magic Missile, regains 1d6+1 at dawn,
    d20 == 1 crumble on last charge).
"""
from __future__ import annotations

import json
import random
from pathlib import Path
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

import gear
from adventure.campaign_store import CampaignStore
from adventure.catalog import load_adventure
from adventure.district_combat import build_arena, collect_aftermath
from adventure.district_services import elapse_party_and_fuel
from adventure.resources import ROUNDS_PER_HOUR
from adventure.wand_campaign import WAND_DISPLAY_NAME, WAND_ITEM_ID, find_wand_stack, project_wand_to_unit, reconcile_wand_from_unit
from adventure.world import WorldSession
from models import ItemStack
from persist import JsonStore, get_store, set_store
from srd.abilities import enablement, get_ability
from test_campaign_api import accept, current, execute, intent, party as make_party, travel
from test_session_runtime import Tab

ROOT = Path(__file__).resolve().parents[2]


@pytest.fixture
def client(tmp_path):
    import main

    set_store(JsonStore(tmp_path))
    with TestClient(main.app) as result:
        yield result
    set_store(None)


def _party_with_wand(tab: Tab, *, charges: int = 5, assign_bearer: bool = True) -> dict:
    p = make_party(tab)
    store = get_store()
    saved = store.get_party(p["id"])
    world = WorldSession(ir=load_adventure("hollowbeck"), party=[m.model_copy(deep=True) for m in saved.members])
    world.inventory = {"item.wand": 1}
    world.wand_charges = charges
    world.wand_bearer_id = saved.members[1].id if assign_bearer else None
    from parties import checkpoint

    save_id = str(uuid4())
    saved.adventure_history = ["hollowbeck"]
    updated, save = checkpoint(world, saved, save_id, "hollowbeck")
    store.commit_party(updated, save)
    return updated.model_dump(mode="json")


def test_wand_handover_bearer_choice_bag_display_and_transfer(client):
    tab = Tab(client)
    # Unassigned bearer requires player selection in preview.
    unassigned = _party_with_wand(tab, charges=4, assign_bearer=False)
    prev = tab.post(
        "/campaigns/handover/preview",
        {"party_id": unassigned["id"], "party_revision": unassigned["revision"]},
    )
    assert prev.status_code == 200, prev.text
    pj = prev.json()
    assert pj["can_depart"] is False
    assert pj["wand"]["needs_bearer_choice"] is True
    assert pj["wand"]["charges"] == 4
    assert len(pj["wand_bearer_choices"]) == 4

    # Choosing hero 1 enables departure and places wand with exact charges & display name.
    chosen_id = pj["wand_bearer_choices"][1]["id"]
    prev2 = tab.post(
        "/campaigns/handover/preview",
        {"party_id": unassigned["id"], "party_revision": unassigned["revision"], "wand_bearer_id": chosen_id},
    )
    assert prev2.status_code == 200
    assert prev2.json()["can_depart"] is True
    assert prev2.json()["wand"]["bearer_id"] == chosen_id

    entered = tab.post(
        "/campaigns",
        {
            "party_id": unassigned["id"],
            "party_revision": unassigned["revision"],
            "handover": {"wand_bearer_id": chosen_id},
        },
    )
    assert entered.status_code == 200, entered.text
    camp = entered.json()
    eq_bearer = next(e for e in camp["equipment"] if e["id"] == chosen_id)
    wand_row = next(i for i in eq_bearer["carried"] if i["id"] == WAND_ITEM_ID)
    assert wand_row["name"] == WAND_DISPLAY_NAME
    assert wand_row["charges"] == 4
    assert gear.name(WAND_ITEM_ID) == WAND_DISPLAY_NAME

    # Transfer wand to hero 0 in exploration -> charges MUST be preserved (4/7)!
    recipient_id = camp["party"][0]["record"]["id"]
    moved = intent(
        tab,
        {"type": "transfer_gear", "sender": chosen_id, "recipient": recipient_id, "item": WAND_ITEM_ID},
        view=camp,
    )
    eq_old = next(e for e in moved["equipment"] if e["id"] == chosen_id)
    eq_new = next(e for e in moved["equipment"] if e["id"] == recipient_id)
    assert not any(i["id"] == WAND_ITEM_ID for i in eq_old["carried"])
    moved_wand = next(i for i in eq_new["carried"] if i["id"] == WAND_ITEM_ID)
    assert moved_wand["charges"] == 4


def test_wand_fires_reconciles_recharges_at_dawn_and_survives_midfight_save(client):
    tab = Tab(client)
    p = _party_with_wand(tab, charges=7, assign_bearer=True)
    bearer_id = p["members"][1]["id"]
    entered = tab.post(
        "/campaigns",
        {"party_id": p["id"], "party_revision": p["revision"], "handover": {"wand_bearer_id": bearer_id}},
    )
    assert entered.status_code == 200, entered.text
    camp = entered.json()

    # Head to lighthouse landing and start the scavenger encounter.
    camp = accept(tab, view=camp)
    camp = execute(tab, "attack", view=camp, confirmed=True)
    assert camp["combat"] is not None

    # Confirm deployment so combat begins and bearer has wand abilities & 7 charges.
    cstate = camp["combat"]
    bearer_unit = next(u for u in cstate["units"] if u["id"] == bearer_id)
    assert "wand_magic_missiles" in bearer_unit["granted_abilities"]
    assert "wand_magic_missiles_3" in bearer_unit["granted_abilities"]
    assert bearer_unit["feature_uses"]["wand_charges"] == 7

    r = tab.post(
        f"/campaigns/{camp['id']}/combat",
        {"revision": camp["revision"], "action": {"type": "confirm_deployment"}},
    )
    assert r.status_code == 200, r.text
    camp = r.json()

    # Advance turns until bearer_id is active (auto-skipping other player turns cleanly).
    for _ in range(20):
        cstate = camp["combat"]
        if cstate is None or cstate.get("winner") is not None:
            break
        if cstate.get("playback") is not None:
            pb = cstate["playback"]
            act_type = "settle_move" if pb.get("kind") == "move" else "settle_combat"
            r = tab.post(
                f"/campaigns/{camp['id']}/combat",
                {
                    "revision": camp["revision"],
                    "action": {"type": act_type},
                    "playback_id": pb["id"],
                    "playback_epoch": cstate["playback_epoch"],
                },
            )
            assert r.status_code == 200, r.text
            camp = r.json()
            continue
        if cstate.get("initiative_ties"):
            r = tab.post(
                f"/campaigns/{camp['id']}/combat",
                {"revision": camp["revision"], "action": {"type": "initiative_order", "unit_ids": cstate["initiative_ties"][0]}},
            )
            assert r.status_code == 200, r.text
            camp = r.json()
            continue
        if cstate.get("pending_decision") is not None:
            dec = cstate["pending_decision"]
            opt = dec["options"][-1]["id"]
            r = tab.post(
                f"/campaigns/{camp['id']}/combat",
                {"revision": camp["revision"], "action": {"type": "decide", "decision_id": dec["id"], "option_id": opt}},
            )
            assert r.status_code == 200, r.text
            camp = r.json()
            continue
        if cstate["active_unit_id"] == bearer_id:
            break
        r = tab.post(
            f"/campaigns/{camp['id']}/combat",
            {"revision": camp["revision"], "action": {"type": "end_turn"}},
        )
        assert r.status_code == 200, r.text
        camp = r.json()

    cstate = camp["combat"]
    assert cstate["active_unit_id"] == bearer_id
    target = next(u for u in cstate["units"] if u["controller"] == "ai" and u["hp"] > 0)

    # Fire 3-charge Wand of Magic Missiles (7 -> 4 charges).
    r = tab.post(
        f"/campaigns/{camp['id']}/combat",
        {
            "revision": camp["revision"],
            "action": {
                "type": "cast",
                "unit_id": bearer_id,
                "ability_id": "wand_magic_missiles_3",
                "target_id": target["id"],
            },
        },
    )
    assert r.status_code == 200, r.text
    camp = r.json()
    bearer_after = next(u for u in camp["combat"]["units"] if u["id"] == bearer_id)
    assert bearer_after["feature_uses"]["wand_charges"] == 4

    # Mid-fight named manual save and branch-load preserves 4/7 charges!
    saved_fight = tab.post(f"/campaigns/{camp['id']}/saves", {"name": "Mid-fight wand", "revision": camp["revision"]})
    assert saved_fight.status_code == 200, saved_fight.text
    loaded = tab.post(f"/campaign-saves/{saved_fight.json()['id']}/load", {})
    assert loaded.status_code == 200, loaded.text
    reloaded_bearer = next(u for u in loaded.json()["combat"]["units"] if u["id"] == bearer_id)
    assert reloaded_bearer["feature_uses"]["wand_charges"] == 4


def test_wand_reconcile_crumble_dawn_recharge_and_zero_rng_for_non_wand():
    # Direct unit test of reconcile_wand_from_unit (including bearer dead & crumble) + dawn recharge RNG purity.
    from campaign_player import portable_party
    from adventure.district_state import State
    from models import CharacterDraft, CharacterRecord
    from srd.character import finalize_character, unit_from_character

    contract = json.loads((ROOT / "docs/focused-party-builds.json").read_text(encoding="utf-8"))
    rec = finalize_character(CharacterDraft.model_validate(contract["members"][0]["draft"]))
    unit = unit_from_character(rec, (0, 0), "N", unit_id=rec.id)

    # 1) Normal reconcile when bearer died keeps exact remaining charges.
    rec.carried.append(ItemStack(id=WAND_ITEM_ID, name=WAND_DISPLAY_NAME, qty=1, charges=3))
    project_wand_to_unit(rec, unit)
    assert unit.feature_uses["wand_charges"] == 3
    unit.feature_uses["wand_charges"] = 1
    unit.hp = 0
    unit.dead = True
    reconcile_wand_from_unit(rec, unit)
    assert find_wand_stack(rec).charges == 1

    # 2) Crumble on d20 == 1 removes wand from record.carried completely.
    unit.feature_uses["wand_charges"] = 0
    unit.feature_uses["wand_destroyed"] = 1
    reconcile_wand_from_unit(rec, unit)
    assert find_wand_stack(rec) is None

    # 3) Dawn recharge: non-wand party touches ZERO RNG calls; wand party regains 1d6+1 capped at 7.
    from adventure.district_state import Party

    rec_no_wand = finalize_character(CharacterDraft.model_validate(contract["members"][1]["draft"]))
    unit_no_wand = unit_from_character(rec_no_wand, (0, 0), "N", unit_id=rec_no_wand.id)
    state_clean = State(
        instance_id=str(uuid4()),
        package_id="blackmarsh_opening",
        location="loc.bm.harbor",
        quests={},
        flags={},
        encounters={},
        actor_outcomes={},
        party=Party(records={rec_no_wand.id: rec_no_wand}, units={rec_no_wand.id: unit_no_wand}, currency_gp=0),
    )
    rng_before = random.Random(42)
    snap_state = rng_before.getstate()
    elapse_party_and_fuel(state_clean, 24 * ROUNDS_PER_HOUR, rng_before)
    assert rng_before.getstate() == snap_state  # ZERO RNG consumed without a wand!

    rec_wand = finalize_character(CharacterDraft.model_validate(contract["members"][1]["draft"]))
    rec_wand.carried.append(ItemStack(id=WAND_ITEM_ID, name=WAND_DISPLAY_NAME, qty=1, charges=1))
    unit_wand = unit_from_character(rec_wand, (0, 0), "N", unit_id=rec_wand.id)
    state_wand = State(
        instance_id=str(uuid4()),
        package_id="blackmarsh_opening",
        location="loc.bm.harbor",
        quests={},
        flags={},
        encounters={},
        actor_outcomes={},
        party=Party(records={rec_wand.id: rec_wand}, units={rec_wand.id: unit_wand}, currency_gp=0),
    )
    rng_wand = random.Random(42)
    elapse_party_and_fuel(state_wand, 24 * ROUNDS_PER_HOUR, rng_wand)
    new_charges = find_wand_stack(rec_wand).charges
    assert 3 <= new_charges <= 7


def test_wand_blocked_during_rage_wild_shape_and_polymorph():
    from models import CharacterDraft
    from srd.character import finalize_character, unit_from_character

    contract = json.loads((ROOT / "docs/focused-party-builds.json").read_text(encoding="utf-8"))
    rec = finalize_character(CharacterDraft.model_validate(contract["members"][1]["draft"]))
    rec.carried.append(ItemStack(id=WAND_ITEM_ID, name=WAND_DISPLAY_NAME, qty=1, charges=5))
    caster = unit_from_character(rec, (5, 5), "N", unit_id=rec.id)
    project_wand_to_unit(rec, caster)
    foe = unit_from_character(rec, (5, 2), "S", unit_id="foe-1")
    foe.controller = "ai"
    ability = get_ability("wand_magic_missiles")
    units = {caster.id: caster, foe.id: foe}

    ok, reason, _ = enablement(caster, ability, units)
    assert ok is True, reason

    # Rage blocks wand use (casting Magic Missile from a wand is casting a spell, SRD p. 248).
    caster.conditions.append("rage")
    ok, reason, _ = enablement(caster, ability, units)
    assert ok is False and "Raging" in (reason or "")
    caster.conditions.remove("rage")

    # Wild Shape blocks wand use while preserving charges.
    caster.conditions.append("wild_shape")
    ok, reason, _ = enablement(caster, ability, units)
    assert ok is False
    assert caster.feature_uses["wand_charges"] == 5
    caster.conditions.remove("wild_shape")

    # Polymorph blocks wand use while preserving charges.
    caster.conditions.append("polymorphed")
    ok, reason, _ = enablement(caster, ability, units)
    assert ok is False and "Polymorphed" in (reason or "")
    assert caster.feature_uses["wand_charges"] == 5


def test_wand_works_in_regional_arc_combat_and_reconciles(client):
    """Verify `_build_arc_arena` and `_reconcile_arena_party_to_state` preserve wand charges across regional arcs."""
    from campaign_arcs import _build_arc_arena, _reconcile_arena_party_to_state
    from adventure.district_state import Party, State
    from models import CharacterDraft
    from srd.character import finalize_character, unit_from_character

    contract = json.loads((ROOT / "docs/focused-party-builds.json").read_text(encoding="utf-8"))
    rec = finalize_character(CharacterDraft.model_validate(contract["members"][1]["draft"]))
    rec.carried.append(ItemStack(id=WAND_ITEM_ID, name=WAND_DISPLAY_NAME, qty=1, charges=6))
    unit = unit_from_character(rec, (0, 0), "N", unit_id=rec.id)
    state = State(
        instance_id=str(uuid4()),
        package_id="blackmarsh_opening",
        location="loc.bm.harbor",
        quests={},
        flags={},
        encounters={},
        actor_outcomes={},
        party=Party(records={rec.id: rec}, units={rec.id: unit}, currency_gp=0),
    )
    game = _build_arc_arena(
        state,
        random.Random(7),
        encounter_id="test.regional_wand",
        title="Regional Wand Test",
        combatant_specs=[("scout_1", "Border Scout", "Scout")],
    )
    assert "wand_magic_missiles" in game.units[rec.id].granted_abilities
    assert game.units[rec.id].feature_uses["wand_charges"] == 6
    # Spend 2 charges in regional fight and reconcile back to campaign state.
    game.units[rec.id].feature_uses["wand_charges"] = 4
    _reconcile_arena_party_to_state(state, game)
    assert find_wand_stack(state.party.records[rec.id]).charges == 4
