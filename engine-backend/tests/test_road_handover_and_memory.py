"""Tests for The Road to the Castle: handover, memory, remarks, road stops, and six text edits.

Rules authority:
  - Rules Glossary -> Long Rest, rules/SRD_CC_v5.2.pdf, p. 185
  - Magic Items -> Wand of Magic Missiles, rules/SRD_CC_v5.2.pdf, p. 248
  - Spell Descriptions -> Commune with Nature, rules/SRD_CC_v5.2.pdf, pp. 116-117
"""
from __future__ import annotations

import json
from pathlib import Path
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from adventure.campaign_store import CampaignStore
from adventure.catalog import load_adventure
from adventure.road_handover import BARGE_TOTAL_ROUNDS, preview_handover
from adventure.road_memory import PartyRoadProgress, RoadStopRecord
from adventure.world import WorldSession
from models import CharacterRecord, ItemStack, SaveRecord, StashItem
from persist import JsonStore, get_store, set_store
from test_campaign_api import current, intent, party as make_party, travel
from test_session_runtime import Tab

ROOT = Path(__file__).resolve().parents[2]


@pytest.fixture
def client(tmp_path):
    import main

    set_store(JsonStore(tmp_path))
    with TestClient(main.app) as result:
        yield result
    set_store(None)


def _create_saved_party(tab: Tab, name: str = "Ash Valley Band"):
    contract = json.loads((ROOT / "docs/focused-party-builds.json").read_text(encoding="utf-8"))
    ids = []
    for member in contract["members"]:
        r = tab.post("/characters", member["draft"])
        assert r.status_code == 200, r.text
        ids.append(r.json()["id"])
    r = tab.post("/parties", {"name": name, "character_ids": ids})
    assert r.status_code == 200, r.text
    return r.json()


def _seed_party_post_mill(
    party_id: str,
    *,
    money_cp: int = 165,
    wheel_running: bool = True,
    wren_flag: str | None = "flag.promised_wren",
    extra_inventory: dict[str, int] | None = None,
    wand_charges: int = 0,
    wand_bearer_id: str | None = None,
) -> tuple[dict, str]:
    """Attach a realistic completed Drowned Mill save + party supplies to `party_id`."""
    store = get_store()
    saved = store.get_party(party_id)
    world = WorldSession(ir=load_adventure("drowned_mill"), party=[m.model_copy(deep=True) for m in saved.members])
    if wheel_running:
        world.flags.add("flag.wheel_running")
        world.flags.add("flag.kessel_departed")
        world.flags.add("flag.quest_complete")
    if wren_flag:
        world.flags.add(wren_flag)
    world.inventory = {
        "item.ration": 2,
        "item.pry_bar": 1,
        "item.strongbox_key": 1,
        "item.ledger": 1,
        "item.wheel_key": 1,
        "item.foremans_seal": 1,
        **(extra_inventory or {}),
    }
    world.wand_charges = wand_charges
    world.wand_bearer_id = wand_bearer_id
    # Damage hero 0 and spend a slot so we prove barge Long Rest recovers them.
    u0 = world._resource_units()[saved.members[0].id]
    world.party_hp[saved.members[0].id] = (max(1, u0.hp_max - 5), u0.hp_max)
    world.elapsed_rounds = 1200
    world.last_rest_round = 1200  # Just finished a rest -> proves 16h interval isn't violated!
    from parties import checkpoint

    save_id = str(uuid4())
    saved.adventure_history = ["drowned_mill"]
    updated, save = checkpoint(world, saved, save_id, "drowned_mill")
    updated.money_cp = money_cp
    save.party_snapshot = updated
    store.commit_party(updated, save)
    return updated.model_dump(mode="json"), save_id


def _seed_hollowbeck_save(
    party_id: str,
    *,
    flags: set[str],
    prisoners: dict[str, str] | None = None,
    clock_elapsed: int = 4,
    extra_inventory: dict[str, int] | None = None,
    wand_charges: int = 0,
    wand_bearer_id: str | None = None,
    hero_xp: int = 1000,
) -> dict:
    store = get_store()
    saved = store.get_party(party_id)
    world = WorldSession(ir=load_adventure("hollowbeck"), party=[m.model_copy(deep=True) for m in saved.members])
    world.flags.update(flags)
    if prisoners:
        world.prisoners.update(prisoners)
    world.clock_elapsed = clock_elapsed
    world.inventory = {**saved.inventory, **(extra_inventory or {})}
    world.wand_charges = wand_charges
    world.wand_bearer_id = wand_bearer_id
    world.hero_xp = {m.id: hero_xp for m in saved.members}
    from parties import checkpoint

    save_id = str(uuid4())
    if "hollowbeck" not in saved.adventure_history:
        saved.adventure_history.append("hollowbeck")
    updated, save = checkpoint(world, saved, save_id, "hollowbeck")
    store.commit_party(updated, save)
    return updated.model_dump(mode="json")


def test_mill_handover_sorts_bag_rounds_coins_rests_and_preserves_source(client):
    tab = Tab(client)
    created = _create_saved_party(tab)
    post_mill, _ = _seed_party_post_mill(
        created["id"],
        money_cp=251,  # 2 gp 5 sp 1 cp -> rounds up to 3 gp
        extra_inventory={"item.potion_healing": 2, "item.holy_symbol": 1},
    )

    # Strict direct POST /campaigns without handover still rejects shared supplies.
    direct = tab.post("/campaigns", {"party_id": post_mill["id"], "party_revision": post_mill["revision"]})
    assert direct.status_code == 400

    # Preview returns sorted categories cleanly without mutating the saved party.
    prev = tab.post(
        "/campaigns/handover/preview",
        {"party_id": post_mill["id"], "party_revision": post_mill["revision"]},
    )
    assert prev.status_code == 200, prev.text
    p = prev.json()
    assert p["can_depart"] is True
    assert p["gold_before_gp"] == 2
    assert p["remainder_cp"] == 51
    assert p["gold_after_gp"] == 3
    assert p["day_after"] == p["day_before"] + 1
    assert {k["id"] for k in p["keepsakes"]} == {"item.ledger", "item.foremans_seal"}
    assert [row["id"] for row in p["eaten_on_barge"]] == ["item.ration"]
    assert sum(row["qty"] for row in p["potions"]) == 2
    assert any(row["id"] == "holy_symbol" for row in p["carried_items"])
    assert {"item.pry_bar", "item.strongbox_key", "item.wheel_key"} <= {r["id"] for r in p["left_behind"]}
    assert len(p["rested_heroes"]) == 4

    # Confirm handover and enter Castle Blackmarsh.
    entered = tab.post(
        "/campaigns",
        {
            "party_id": post_mill["id"],
            "party_revision": post_mill["revision"],
            "handover": {},
        },
    )
    assert entered.status_code == 200, entered.text
    camp = entered.json()

    # Original party is 100% unchanged on disk.
    after_party = get_store().get_party(post_mill["id"])
    assert after_party.money_cp == 251
    assert after_party.inventory["item.ledger"] == 1
    assert after_party.revision == post_mill["revision"]

    # Campaign received rounded gold, barge Long Rest recovery, keepsakes, potions in stash, and barge arrival.
    assert camp["view"]["currency_gp"] == 3
    assert camp["party"][0]["unit"]["hp"] == camp["party"][0]["unit"]["hp_max"]
    total_stash_potions = sum(
        1 for h in camp["party"] for s in h["record"]["stash"] if s["id"] == "item.potion_healing"
    )
    assert total_stash_potions == 2
    assert any(
        any(i["id"] == "holy_symbol" for i in h["record"]["carried"])
        for h in camp["party"]
    )
    assert {k["id"] for k in camp["keepsakes"]} == {"item.ledger", "item.foremans_seal"}
    assert camp["road_arrival"] is not None
    assert "Ashgate flour" in camp["road_arrival"]["text"]
    assert camp["road_arrival"]["art_url"] == "/assets/scenes/blackmarsh_road/barge_marsh-v1.png"

    # Harbor quay remarks include stamped sack and Wren thanking the party.
    remark_ids = {r["id"] for r in camp["road_remarks"]}
    assert remark_ids == {"road.quay.stamped_sack", "road.quay.wren.promised"}

    # Barge Long Rest obeys the 16-hour interval cleanly at the temple/inn.
    assert camp["rest"]["wait_rounds"] == 0 or camp["rest"]["last_rest_round"] == 1200 + BARGE_TOTAL_ROUNDS
    temple = travel(tab, "temple", view=camp)
    # After first action (revision > 0), barge arrival card retires cleanly.
    assert temple["road_arrival"] is None
    # Talking to Mara Venn adds her flour remark on first conversation.
    mara = intent(tab, {"type": "talk", "actor": "actor.bm.mara"}, view=temple)
    assert [r["id"] for r in mara["road_remarks"]] == ["road.mara.mill_running"]
    assert "carried flour" in mara["road_remarks"][0]["text"]


def test_zero_hp_party_refused_and_mixed_party_obeys_srd_long_rest_rule(client):
    tab = Tab(client)
    created = _create_saved_party(tab)
    store = get_store()
    saved = store.get_party(created["id"])

    # Direct all-0-HP party MUST be refused at the castle gate (DESIGN Appendix).
    for m in saved.members:
        m.hp = 0
    store.put_party(saved)
    direct = tab.post("/campaigns", {"party_id": saved.id, "party_revision": saved.revision})
    assert direct.status_code == 400
    assert "conscious" in direct.text.lower()

    prev = tab.post("/campaigns/handover/preview", {"party_id": saved.id, "party_revision": saved.revision})
    assert prev.status_code == 200
    assert prev.json()["can_depart"] is False
    assert prev.json()["blockers"]

    # Mixed party: hero 0 at 0 HP (stable), others >= 1 HP -> only living heroes gain barge Long Rest (SRD p. 185).
    created2 = _create_saved_party(tab, "Mixed Band")
    post_mill, _ = _seed_party_post_mill(created2["id"], money_cp=100)
    saved2 = store.get_party(post_mill["id"])
    saved2.members[0].hp = 0
    saved2.combatants[saved2.members[0].id].hp = 0
    saved2.combatants[saved2.members[0].id].stable = True
    store.put_party(saved2)

    prev2 = tab.post("/campaigns/handover/preview", {"party_id": saved2.id, "party_revision": saved2.revision})
    assert prev2.status_code == 200
    pj = prev2.json()
    assert pj["can_depart"] is True
    assert pj["unrested_heroes"] == [saved2.members[0].name]
    assert len(pj["rested_heroes"]) == 3

    entered = tab.post(
        "/campaigns",
        {"party_id": saved2.id, "party_revision": saved2.revision, "handover": {}},
    )
    assert entered.status_code == 200, entered.text
    camp = entered.json()
    h0 = next(h for h in camp["party"] if h["record"]["id"] == saved2.members[0].id)
    h1 = next(h for h in camp["party"] if h["record"]["id"] == saved2.members[1].id)
    assert h0["unit"]["hp"] == 0
    assert h1["unit"]["hp"] == h1["unit"]["hp_max"]


def test_memory_survives_save_load_branch_and_direct_castle_stays_unchanged(client):
    tab = Tab(client)
    # 1) Direct castle start has zero remarks, zero keepsakes, zero arrival card, and road_memory omitted from disk JSON.
    fresh = _create_saved_party(tab, "Direct Castle")
    direct = tab.post("/campaigns", {"party_id": fresh["id"], "party_revision": fresh["revision"]})
    assert direct.status_code == 200, direct.text
    dc = direct.json()
    assert dc["keepsakes"] == []
    assert dc["road_arrival"] is None
    assert dc["road_remarks"] == []
    cstore = CampaignStore(get_store().root)
    raw_rec = cstore.get(dc["id"])
    assert raw_rec.road_memory is None
    assert "road_memory" not in raw_rec.model_dump(mode="json")

    # 2) Road party with Mill + Hollowbeck keepsakes persists across named manual save and branch-on-load.
    road_p = _create_saved_party(tab, "Memory Band")
    _seed_party_post_mill(road_p["id"], wren_flag=None)  # Wren left hungry
    hb = _seed_hollowbeck_save(
        road_p["id"],
        flags={"flag.quest_accepted", "flag.quest_complete", "flag.vale_dead", "flag.prisoner_returned"},
        prisoners={"actor.tam": "returned", "actor.sela": "returned", "actor.ned": "returned", "actor.hessian": "returned"},
        extra_inventory={"item.sphere": 1},
        hero_xp=1000,
    )
    entered = tab.post("/campaigns", {"party_id": hb["id"], "party_revision": hb["revision"], "handover": {}})
    assert entered.status_code == 200, entered.text
    camp = entered.json()
    assert {k["id"] for k in camp["keepsakes"]} == {"item.ledger", "item.foremans_seal", "item.sphere"}
    # Quay shows stamped sack, Wren left hungry, AND Southlander freed!
    assert {r["id"] for r in camp["road_remarks"]} == {
        "road.quay.stamped_sack",
        "road.quay.wren.left_hungry",
        "road.quay.southlander.freed",
    }
    # Pending Hollowbeck level-up (1000 XP -> L2 -> L3) is offered inside Blackmarsh.
    assert any(row["ready"] for row in camp["advancement"])

    # Manual save + load branch preserves road_memory and keepsakes!
    ms = tab.post(f"/campaigns/{camp['id']}/saves", {"name": "Harbor arrival", "revision": camp["revision"]})
    assert ms.status_code == 200, ms.text
    save_id = ms.json()["id"]
    loaded = tab.post(f"/campaign-saves/{save_id}/load", {})
    assert loaded.status_code == 200, loaded.text
    branch = loaded.json()
    assert branch["id"] != camp["id"]
    assert {k["id"] for k in branch["keepsakes"]} == {"item.ledger", "item.foremans_seal", "item.sphere"}
    # Hollowbeck saved takes precedence over Mill running in Mara's single remark.
    temple = travel(tab, "temple", view=branch)
    mara = intent(tab, {"type": "talk", "actor": "actor.bm.mara"}, view=temple)
    assert [r["id"] for r in mara["road_remarks"]] == ["road.mara.hollowbeck_saved"]


@pytest.mark.parametrize(
    "hb_flags,clock_elapsed,expected_mara_id",
    [
        ({"flag.quest_accepted", "flag.vale_bargain", "flag.quest_complete"}, 4, "road.mara.hollowbeck_silent"),
        ({"flag.quest_accepted", "flag.too_late"}, 12, "road.mara.hollowbeck_too_late"),
        ({"flag.quest_accepted"}, 4, "road.mara.hollowbeck_silent"),  # abandoned after accepting
    ],
)
def test_mara_four_endings_and_barge_ashgate_fallback(client, hb_flags, clock_elapsed, expected_mara_id):
    tab = Tab(client)
    p = _create_saved_party(tab, f"Endings {expected_mara_id}")
    hb = _seed_hollowbeck_save(p["id"], flags=hb_flags, clock_elapsed=clock_elapsed)
    entered = tab.post("/campaigns", {"party_id": hb["id"], "party_revision": hb["revision"], "handover": {}})
    assert entered.status_code == 200, entered.text
    camp = entered.json()
    assert "Ashgate" in camp["road_arrival"]["text"]
    temple = travel(tab, "temple", view=camp)
    mara = intent(tab, {"type": "talk", "actor": "actor.bm.mara"}, view=temple)
    assert [r["id"] for r in mara["road_remarks"]] == [expected_mara_id]


def test_road_screen_api_hollowbeck_first_leave_midway_and_once_only(client):
    tab = Tab(client)
    p = _create_saved_party(tab, "Road Walkers")

    # Initial road state shows track-north intro and all 3 stops available.
    r = tab.client.get(f"/parties/{p['id']}/road", headers={"X-Game-Session": tab.session_id})
    assert r.status_code == 200, r.text
    road = r.json()
    assert road["intro_seen"] is False
    assert [s["id"] for s in road["stops"]] == ["drowned_mill", "hollowbeck", "blackmarsh_opening"]
    assert all(s["can_enter"] for s in road["stops"])

    # Mark intro seen.
    seen = tab.post(f"/parties/{p['id']}/road/intro-seen", {})
    assert seen.status_code == 200
    assert seen.json()["intro_seen"] is True

    # Enter Hollowbeck FIRST via road.
    started = tab.post(
        f"/parties/{p['id']}/road/start",
        {"scenario_id": "hollowbeck", "revision": p["revision"]},
    )
    assert started.status_code == 200, started.text
    # Accept Bettan's work or leave mid-way after confirming.
    latest_party = get_store().get_party(p["id"])
    # Unconfirmed leave is rejected cleanly.
    unconf = tab.post(
        f"/parties/{p['id']}/road/leave",
        {"revision": latest_party.revision, "confirmed": False},
    )
    assert unconf.status_code == 400
    left = tab.post(
        f"/parties/{p['id']}/road/leave",
        {"revision": latest_party.revision, "confirmed": True},
    )
    assert left.status_code == 200, left.text
    road_after = left.json()
    hb_stop = next(s for s in road_after["stops"] if s["id"] == "hollowbeck")
    mill_stop = next(s for s in road_after["stops"] if s["id"] == "drowned_mill")
    assert hb_stop["can_enter"] is False
    assert hb_stop["status"] == "abandoned"
    assert mill_stop["can_enter"] is True

    # Trying to enter Hollowbeck a second time via road is refused (409).
    again = tab.post(
        f"/parties/{p['id']}/road/start",
        {"scenario_id": "hollowbeck", "revision": road_after["party_revision"]},
    )
    assert again.status_code == 409

    # Mill is still enterable after Hollowbeck!
    mill_start = tab.post(
        f"/parties/{p['id']}/road/start",
        {"scenario_id": "drowned_mill", "revision": road_after["party_revision"]},
    )
    assert mill_start.status_code == 200, mill_start.text


def test_six_mill_and_hollowbeck_text_changes():
    mill_ir = load_adventure("drowned_mill")
    hb_ir = load_adventure("hollowbeck")
    floor = mill_ir.location("loc.mill_floor")
    assert "small wheel" in floor.description_seed.lower()

    m1 = hb_ir.location("loc.m1")
    assert "small wheel" in m1.description_seed.lower()
    assert "empty" in m1.description_seed.lower()

    day4 = next(t for t in hb_ir.clock.thresholds if t.at == 6)
    assert day4.narrative == "The last of the flour is gone. The prisoners stop being fed."

    southlander = next(a for a in hb_ir.actors if a.id == "actor.hessian")
    assert southlander.name == "The Southlander"

    from adventure.arena import _BYSTANDER_NAME
    from srd.w4_social import NPC_THOUGHT_PROFILES
    from adventure.world_spells_l4_l6.commune_with_nature import DEFAULT_REGION_FACTS

    assert _BYSTANDER_NAME["actor.hessian"] == "The Southlander"
    assert "The Southlander" in NPC_THOUGHT_PROFILES["actor.hessian"]["surface"]
    assert "Ashgate" in DEFAULT_REGION_FACTS["drowned_mill"][1][0].summary
    assert "eastern mine" in next(
        f.summary for f in DEFAULT_REGION_FACTS["hollowbeck"][1] if f.category == "prevalent_mineral"
    )


def _enter_castle_intrigue(tab: Tab, camp: dict, slice_name: str = "slice1") -> dict:
    return intent(
        tab,
        {
            "type": "regional_arc",
            "arc": "hub",
            "method": "enter_castle_intrigue",
            "params": {"slice": slice_name},
        },
        view=camp,
    )


def _ci_action(tab: Tab, camp: dict, method: str, params: dict | None = None) -> dict:
    return intent(
        tab,
        {
            "type": "regional_arc",
            "arc": "castle_intrigue",
            "method": method,
            "params": dict(params or {}),
        },
        view=camp,
    )


def test_step10_castle_intrigue_thanes_and_kestrel_full_road_payoffs(client):
    tab = Tab(client)
    road_p = _create_saved_party(tab, "Step 10 Full Road Band")
    _seed_party_post_mill(road_p["id"], money_cp=50000, wheel_running=True, wren_flag="flag.promised_wren")
    hb = _seed_hollowbeck_save(
        road_p["id"],
        flags={"flag.quest_accepted", "flag.quest_complete", "flag.vale_dead", "flag.prisoner_returned"},
        prisoners={
            "actor.tam": "returned",
            "actor.sela": "returned",
            "actor.ned": "returned",
            "actor.hessian": "returned",
        },
        extra_inventory={"item.sphere": 1},
        hero_xp=1000,
    )
    entered = tab.post("/campaigns", {"party_id": hb["id"], "party_revision": hb["revision"], "handover": {}})
    assert entered.status_code == 200, entered.text
    camp = entered.json()

    # Enter Castle Intrigue Slice 1 at Merry Legs Banquet Hall: no road remarks leak here.
    ci_ml = _enter_castle_intrigue(tab, camp, "slice1")
    assert ci_ml["regional_arcs"]["active_arc"] == "castle_intrigue"
    assert ci_ml["regional_arcs"]["castle_intrigue"]["location_id"] == "loc.bmci.merry_legs_hall"
    assert ci_ml["road_remarks"] == []

    # Visit Abrams Wharves & Adventurers' Caravan Yard: Matthew Thanes reacts to ledger/wheel stamp + returned scout.
    ci_yard = _ci_action(tab, ci_ml, "travel_to", {"destination": "loc.bmci.abrams_caravan_quarter"})
    assert [r["id"] for r in ci_yard["road_remarks"]] == [
        "road.thanes.wheel_stamp_ledger",
        "road.thanes.southlander_returned",
    ]
    wheel_r, scout_r = ci_yard["road_remarks"]
    assert wheel_r["speaker"] == "actor.bmci.thanes"
    assert wheel_r["portrait_key"] == "matthew_thanes"
    assert wheel_r["portrait_url"] == "/assets/sprites/portraits/matthew_thanes/matthew_thanes_portrait.png"
    assert "small wheel" in wheel_r["text"] and "Company of Honorable Men" in wheel_r["text"]
    assert "waiting cart" in wheel_r["text"]
    assert scout_r["speaker"] == "actor.bmci.thanes"
    assert "Southland scout" in scout_r["text"] and "Corrin Vale" in scout_r["text"]

    # Revisit continuity: remarks remain accurate after auditing Thanes's ledger.
    ci_audited = _ci_action(tab, ci_yard, "audit_thanes_caravan_ledger")
    assert [r["id"] for r in ci_audited["road_remarks"]] == [
        "road.thanes.wheel_stamp_ledger",
        "road.thanes.southlander_returned",
    ]

    # Visit Temple of Thoth: High Archivist Kestrel reacts to the grey sphere keepsake.
    ci_thoth = _ci_action(tab, ci_audited, "travel_to", {"destination": "loc.bmci.temple_of_thoth"})
    assert [r["id"] for r in ci_thoth["road_remarks"]] == ["road.kestrel.grey_sphere"]
    kestrel_r = ci_thoth["road_remarks"][0]
    assert kestrel_r["speaker"] == "actor.bmci.kestrel"
    assert kestrel_r["portrait_key"] == "high_archivist_kestrel"
    assert kestrel_r["portrait_url"] == "/assets/sprites/portraits/high_archivist_kestrel/high_archivist_kestrel_portrait.png"
    assert "grey sphere" in kestrel_r["text"]
    assert "buried cube" in kestrel_r["text"] and "The Mountain That Fell" in kestrel_r["text"]
    assert "never proof" in kestrel_r["text"] and "stays closed" in kestrel_r["text"]
    # Zero raw four-digit hex codes or Atacyl link in player-facing copy.
    for forbidden in ("2401", "1309", "0913", "Atacyl"):
        assert forbidden not in kestrel_r["text"]

    # Revisit continuity after paying Kestrel's library charter.
    ci_thoth_paid = _ci_action(tab, ci_thoth, "decipher_deep_vault_tally_thoth")
    assert [r["id"] for r in ci_thoth_paid["road_remarks"]] == ["road.kestrel.grey_sphere"]

    # Manual save + load branch inside Castle Intrigue preserves Kestrel's and Thanes's remarks!
    ms = tab.post(f"/campaigns/{ci_thoth_paid['id']}/saves", {"name": "Thoth with sphere", "revision": ci_thoth_paid["revision"]})
    assert ms.status_code == 200, ms.text
    loaded = tab.post(f"/campaign-saves/{ms.json()['id']}/load", {})
    assert loaded.status_code == 200, loaded.text
    branch = loaded.json()
    assert [r["id"] for r in branch["road_remarks"]] == ["road.kestrel.grey_sphere"]

    # Other Castle Intrigue locations (e.g. Emporium) show no stray road remarks.
    ci_emp = _ci_action(tab, branch, "travel_to", {"destination": "loc.bmci.emporium_arcane"})
    assert ci_emp["road_remarks"] == []

    # Active tactical combat inside Castle Intrigue suppresses exploration road remarks.
    ci_cellar = _ci_action(tab, ci_emp, "travel_to", {"destination": "loc.bmci.honorable_men_cellar"})
    assert ci_cellar["road_remarks"] == []
    ci_combat = _ci_action(
        tab,
        ci_cellar,
        "start_tactical_combat",
        {"encounter_id": "encounter.bmci.honorable_men_cellar"},
    )
    assert ci_combat["combat"] is not None
    assert ci_combat["road_remarks"] == []
    ci_after_retreat = _ci_action(tab, ci_combat, "retreat_active_combat")

    # Returning to Castle Blackmarsh Harbor restores the quay remarks cleanly.
    back_hub = intent(
        tab,
        {"type": "regional_arc", "arc": "hub", "method": "return_to_castle", "params": {}},
        view=ci_after_retreat,
    )
    assert {r["id"] for r in back_hub["road_remarks"]} == {
        "road.quay.stamped_sack",
        "road.quay.wren.promised",
        "road.quay.southlander.freed",
    }

    # Unrelated regional arcs show zero road remarks.
    in_borders = intent(
        tab,
        {"type": "regional_arc", "arc": "hub", "method": "enter_borders", "params": {"slice": "slice1"}},
        view=back_hub,
    )
    assert in_borders["road_remarks"] == []


def test_step10_castle_intrigue_permutations_missing_scout_no_ledger_no_sphere_and_direct_castle(client):
    tab = Tab(client)

    # 1) Direct Castle Blackmarsh start (no road memory): zero remarks at both Thanes and Kestrel.
    direct_p = _create_saved_party(tab, "Direct Castle CI")
    direct_camp = tab.post("/campaigns", {"party_id": direct_p["id"], "party_revision": direct_p["revision"]}).json()
    d_ci = _enter_castle_intrigue(tab, direct_camp, "slice1")
    d_yard = _ci_action(tab, d_ci, "travel_to", {"destination": "loc.bmci.abrams_caravan_quarter"})
    assert d_yard["road_remarks"] == []
    d_thoth = _ci_action(tab, d_yard, "travel_to", {"destination": "loc.bmci.temple_of_thoth"})
    assert d_thoth["road_remarks"] == []

    # 2) Hollowbeck-only without freeing Southlander and without taking the grey sphere.
    hb_miss_p = _create_saved_party(tab, "Hollowbeck Missing Scout")
    hb_miss = _seed_hollowbeck_save(
        hb_miss_p["id"],
        flags={"flag.quest_accepted", "flag.too_late"},
        prisoners={"actor.hessian": "captive"},
        clock_elapsed=12,
        extra_inventory={},
    )
    camp_miss = tab.post(
        "/campaigns",
        {"party_id": hb_miss["id"], "party_revision": hb_miss["revision"], "handover": {}},
    ).json()
    m_ci = _enter_castle_intrigue(tab, camp_miss, "slice1")
    m_yard = _ci_action(tab, m_ci, "travel_to", {"destination": "loc.bmci.abrams_caravan_quarter"})
    assert [r["id"] for r in m_yard["road_remarks"]] == [
        "road.thanes.wheel_stamp",
        "road.thanes.southlander_missing",
    ]
    assert "short one Southland scout" in m_yard["road_remarks"][1]["text"]
    assert "Company of Honorable Men" in m_yard["road_remarks"][0]["text"]
    m_thoth = _ci_action(tab, m_yard, "travel_to", {"destination": "loc.bmci.temple_of_thoth"})
    assert m_thoth["road_remarks"] == []

    # 3) Mill-only without ledger (and Hollowbeck skipped): wheel stamp only, no missing-scout or mine spoiler.
    mill_only_p = _create_saved_party(tab, "Mill Only No Ledger")
    mill_only, _ = _seed_party_post_mill(mill_only_p["id"], wheel_running=False, wren_flag="flag.wren_fed")
    store = get_store()
    sp = store.get_party(mill_only["id"])
    sp.inventory.pop("item.ledger", None)
    store.put_party(sp)
    camp_mill = tab.post(
        "/campaigns",
        {"party_id": sp.id, "party_revision": sp.revision, "handover": {}},
    ).json()
    mo_ci = _enter_castle_intrigue(tab, camp_mill, "slice1")
    mo_yard = _ci_action(tab, mo_ci, "travel_to", {"destination": "loc.bmci.abrams_caravan_quarter"})
    assert [r["id"] for r in mo_yard["road_remarks"]] == ["road.thanes.wheel_stamp"]
    assert "mine" not in mo_yard["road_remarks"][0]["text"].lower()
    mo_thoth = _ci_action(tab, mo_yard, "travel_to", {"destination": "loc.bmci.temple_of_thoth"})
    assert mo_thoth["road_remarks"] == []

    # 4) Hollowbeck-only with Southlander freed (not yet returned) + grey sphere, entered via Slice 2 -> walk up to Thoth.
    hb_freed_p = _create_saved_party(tab, "Hollowbeck Freed Sphere")
    hb_freed = _seed_hollowbeck_save(
        hb_freed_p["id"],
        flags={"flag.quest_accepted", "flag.vale_fled", "flag.hessian_alive_freed"},
        prisoners={"actor.hessian": "freed"},
        extra_inventory={"item.sphere": 1},
    )
    camp_freed = tab.post(
        "/campaigns",
        {"party_id": hb_freed["id"], "party_revision": hb_freed["revision"], "handover": {}},
    ).json()
    s2_ci = _enter_castle_intrigue(tab, camp_freed, "slice2")
    assert s2_ci["regional_arcs"]["castle_intrigue"]["location_id"] == "loc.bmci.deep_vault_gallery"
    assert s2_ci["road_remarks"] == []
    s2_thoth = _ci_action(tab, s2_ci, "travel_to", {"destination": "loc.bmci.temple_of_thoth"})
    assert [r["id"] for r in s2_thoth["road_remarks"]] == ["road.kestrel.grey_sphere"]
    s2_yard = _ci_action(tab, s2_thoth, "travel_to", {"destination": "loc.bmci.abrams_caravan_quarter"})
    assert [r["id"] for r in s2_yard["road_remarks"]] == [
        "road.thanes.wheel_stamp",
        "road.thanes.southlander_returned",
    ]
