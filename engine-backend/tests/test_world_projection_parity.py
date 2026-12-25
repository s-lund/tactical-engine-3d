"""Parity and read-only immutability tests for WorldSession view projection (W1).

Verifies that:
1. WorldSession.to_state() and adventure.world_projection.project_state() produce
   identical views across Drowned Mill and Hollowbeck before/after combat, defeat
   recovery, short/long rest, and standalone save reload.
2. Repeated reads never mutate world state, spend resources, alter party/game
   light fields, or advance RNG.
3. Standalone exploration saves remain independent of campaign SQLite storage
   and normal legacy exploration HTTP routes stay unchanged.
"""

from __future__ import annotations

from copy import deepcopy
import random

from fastapi.testclient import TestClient

from adventure.catalog import load_adventure
from adventure.world import WorldSession
from adventure.world_projection import project_state
from models import (
    AcceptDefeatAction,
    CharacterDraft,
    ConfirmDeploymentAction,
    DecideAction,
    GameState,
    InitiativeOrderAction,
    SaveRecord,
    SettleCombatAction,
    SettleMoveAction,
)
from persist import JsonStore, now_iso, set_store
from srd.character import finalize_character
from srd.dying import mark_zero_hp


def _make_saved_party():
    specs = [
        ("hero-1", "Aldric", "human", "", "medium", "soldier", "fighter"),
        ("hero-2", "Seren", "human", "", "medium", "acolyte", "cleric"),
        ("hero-3", "Lyra", "elf", "high_elf", "medium", "sage", "wizard"),
        ("hero-4", "Vex", "halfling", "", "small", "criminal", "rogue"),
    ]
    return [
        finalize_character(
            CharacterDraft(
                name=name,
                species_id=species,
                lineage=lineage,
                size=size,
                background_id=bg,
                class_id=cls,
            ),
            character_id=cid,
        )
        for cid, name, species, lineage, size, bg, cls in specs
    ]


def _capture_world_fingerprint(world: WorldSession) -> dict:
    """Capture all mutable state + RNG on a WorldSession without mutating it."""
    return {
        "rng_state": world.rng.getstate(),
        "mode": world.mode,
        "location_id": world.location_id,
        "visited_locations": sorted(world.visited_locations),
        "currency": world.currency,
        "elapsed_rounds": world.elapsed_rounds,
        "last_rest_round": world.last_rest_round,
        "short_rest_unit_ids": list(world.short_rest_unit_ids),
        "inventory": dict(world.inventory),
        "flags": sorted(world.flags),
        "knowledge": sorted(world.knowledge),
        "log": list(world.log),
        "log_new_start": world.log_new_start,
        "log_new_heading": world.log_new_heading,
        "dialogue_actor": world.dialogue_actor,
        "dialogue_node": world.dialogue_node,
        "cleared_encounters": sorted(world.cleared_encounters),
        "open_obstacles": sorted(world.open_obstacles),
        "open_gates": sorted(world.open_gates),
        "opened": sorted(world.opened),
        "revealed_containers": sorted(world.revealed_containers),
        "searched": sorted(world.searched),
        "used_interactables": sorted(world.used_interactables),
        "clues": sorted(world.clues),
        "party_conditions": sorted(world.party_conditions),
        "prisoners": dict(world.prisoners),
        "escort": sorted(world.escort),
        "equipment_state": deepcopy(world.equipment_state),
        "utility_prompt": deepcopy(world._utility_prompt),
        "reaction_state": deepcopy(getattr(world, "reaction_state", None)),
        "quest_states": dict(world.quest_states),
        "party_xp": world.party_xp,
        "party_level": world.party_level,
        "wand_charges": world.wand_charges,
        "party_hp": {k: tuple(v) for k, v in sorted(world.party_hp.items())},
        "party_combatants": {
            k: u.model_dump(mode="json") for k, u in sorted(world.party_combatants.items())
        },
        "party_records": {
            slot.id: slot.record.model_dump(mode="json")
            for slot in world.party_slots
            if slot.record is not None
        },
        "game_w4_held_torch_ids": sorted(getattr(world.game, "w4_held_torch_ids", ())),
        "game_w4_continual_flame_purse_ok": getattr(
            world.game, "w4_continual_flame_purse_ok", None
        ),
        "game_units": {
            k: u.model_dump(mode="json") for k, u in sorted(world.game.units.items())
        },
    }


def _assert_read_only_projection(world: WorldSession) -> GameState:
    """Assert to_state() and project_state() match and repeated reads are 100% pure."""
    before = _capture_world_fingerprint(world)
    state_1 = world.to_state()
    state_2 = project_state(world)
    state_3 = world.to_state()
    after = _capture_world_fingerprint(world)

    dump_1 = state_1.model_dump(mode="json")
    assert dump_1 == state_2.model_dump(mode="json")
    assert dump_1 == state_3.model_dump(mode="json")
    assert after == before
    return state_1


def _finish_combat_setup(world: WorldSession) -> None:
    world.apply(ConfirmDeploymentAction())
    while world.game.pending_decision is not None:
        world.apply(
            DecideAction(decision_id=world.game.pending_decision.id, option_id="skip")
        )
    while world.game.initiative_ties:
        world.apply(InitiativeOrderAction(unit_ids=list(world.game.initiative_ties[0])))
    while (pb := world.to_state().playback) is not None:
        world.apply(SettleCombatAction() if pb.kind == "combat" else SettleMoveAction())


def _down_all_heroes_stable(world: WorldSession) -> None:
    heroes = [u for u in world.game.units.values() if u.controller == "player"]
    assert heroes
    for hero in heroes:
        hero.hp = 0
        mark_zero_hp(hero)
        hero.stable = True
        hero.dead = False


def _win_current_combat(world: WorldSession) -> None:
    assert world.mode == "combat"
    for unit in list(world.game.units.values()):
        if unit.controller == "ai" and not unit.bystander:
            unit.hp = 0
            world.game._remove_dead(unit.id)
    world.game._check_combat_over()
    assert world.game.combat_over
    world._finish_combat()
    assert world.mode == "explore"


def _save_and_reload_standalone(
    tmp_path,
    *,
    adventure_id: str,
    world: WorldSession,
    party,
    rng_seed: int,
) -> WorldSession:
    store = JsonStore(tmp_path)
    save = SaveRecord(
        id=f"save-{adventure_id}",
        title=f"{adventure_id} checkpoint",
        updated_at=now_iso(),
        scenario_id=adventure_id,
        party_ids=[rec.id for rec in party],
        world=world.snapshot(),
    )
    store.put_save(save)
    # Standalone saves stay in JsonStore; no campaign SQLite database is created.
    assert not list(tmp_path.rglob("*.sqlite"))
    assert not list(tmp_path.rglob("*.db"))

    loaded = store.get_save(save.id)
    assert loaded.world is not None
    return WorldSession(
        ir=load_adventure(adventure_id),
        rng=random.Random(rng_seed),
        party=[rec.model_copy(deep=True) for rec in party],
        snapshot=loaded.world,
    )


def test_drowned_mill_combat_defeat_recovery_rest_and_save_reload_parity(tmp_path) -> None:
    party = _make_saved_party()
    world = WorldSession(
        ir=load_adventure("drowned_mill"),
        rng=random.Random(42),
        party=party,
    )

    # 1. Before combat
    before_combat = _assert_read_only_projection(world)
    assert before_combat.mode == "explore"
    assert before_combat.world is not None
    assert before_combat.world.location_id == "loc.mill_floor"
    assert len(before_combat.party) == 4
    precombat_rng = world.rng.getstate()

    # 2. Enter combat (loc.grain_store triggers encounter.dogs)
    world.do("travel:loc.grain_store")
    assert world.mode == "combat"
    in_deploy = _assert_read_only_projection(world)
    assert in_deploy.mode == "combat"
    assert in_deploy.world is not None
    assert in_deploy.world.encounter_id == "encounter.dogs"
    assert in_deploy.accept_defeat is None

    _finish_combat_setup(world)
    in_combat = _assert_read_only_projection(world)
    assert in_combat.mode == "combat"
    assert in_combat.accept_defeat is None

    # 3. Defeat recovery (all heroes down & stable -> AcceptDefeatAction)
    _down_all_heroes_stable(world)
    defeat_offer_state = _assert_read_only_projection(world)
    assert defeat_offer_state.accept_defeat is not None

    world.apply(AcceptDefeatAction(confirmed=True))
    after_defeat = _assert_read_only_projection(world)
    assert after_defeat.mode == "explore"
    assert after_defeat.accept_defeat is None
    assert after_defeat.world is not None
    assert after_defeat.world.location_id == "loc.mill_floor"
    assert after_defeat.world.model_dump(mode="json") == before_combat.world.model_dump(mode="json")
    assert world.rng.getstate() == precombat_rng

    # 4. Win combat
    world.do("travel:loc.grain_store")
    assert world.mode == "combat"
    _win_current_combat(world)
    after_victory = _assert_read_only_projection(world)
    assert after_victory.mode == "explore"
    assert after_victory.world is not None
    assert after_victory.world.location_id == "loc.grain_store"
    assert after_victory.world.encounter_id is None
    assert "encounter.dogs" in world.cleared_encounters

    # 5. Short rest & Long rest in a rest-allowed Mill room
    world.do("travel:loc.mill_floor")
    fighter_id = party[0].id
    hp_cur, hp_max = world.party_hp[fighter_id]
    world.party_hp[fighter_id] = (max(1, hp_cur - 4), hp_max)
    world._sync_projection_state()

    pre_rest = _assert_read_only_projection(world)
    assert pre_rest.world is not None
    action_ids = {a.id for a in pre_rest.world.actions}
    assert "short-rest:start" in action_ids
    assert "rest:long" in action_ids

    world.do("short-rest:start")
    mid_short_rest = _assert_read_only_projection(world)
    assert mid_short_rest.world is not None
    assert any(a.id == f"short-rest:die:{fighter_id}" for a in mid_short_rest.world.actions)
    world.do(f"short-rest:die:{fighter_id}")
    _assert_read_only_projection(world)
    world.do("short-rest:finish")
    after_short_rest = _assert_read_only_projection(world)
    assert after_short_rest.world is not None
    assert "short-rest:finish" not in {a.id for a in after_short_rest.world.actions}

    world.do("rest:long")
    after_long_rest = _assert_read_only_projection(world)
    assert after_long_rest.party[0].hp == hp_max

    # 6. Standalone save reload parity
    reloaded = _save_and_reload_standalone(
        tmp_path,
        adventure_id="drowned_mill",
        world=world,
        party=party,
        rng_seed=42,
    )
    reloaded_state = _assert_read_only_projection(reloaded)
    assert reloaded_state.mode == after_long_rest.mode
    assert reloaded_state.world.model_dump(mode="json") == after_long_rest.world.model_dump(mode="json")
    assert [m.model_dump(mode="json") for m in reloaded_state.party] == [
        m.model_dump(mode="json") for m in after_long_rest.party
    ]
    assert [a.model_dump(mode="json") for a in reloaded_state.advancement] == [
        a.model_dump(mode="json") for a in after_long_rest.advancement
    ]


def test_hollowbeck_combat_defeat_recovery_rest_and_save_reload_parity(tmp_path) -> None:
    party = _make_saved_party()
    world = WorldSession(
        ir=load_adventure("hollowbeck"),
        rng=random.Random(77),
        party=party,
    )

    # 1. Tavern & dialogue before combat
    start_state = _assert_read_only_projection(world)
    assert start_state.mode == "explore"
    assert start_state.world is not None
    assert start_state.world.location_id == "loc.tavern"
    assert start_state.world.quests == []

    world.do("talk:actor.bettan")
    dialogue_state = _assert_read_only_projection(world)
    assert dialogue_state.world is not None
    assert dialogue_state.world.dialogue is not None
    assert dialogue_state.world.dialogue.speaker == "actor.bettan"
    assert dialogue_state.world.dialogue.speaker_name == "Bettan Rus"

    world.do("dialogue:opt.accept")
    world.do("dialogue:opt.leave_terms")
    accepted_state = _assert_read_only_projection(world)
    assert accepted_state.world is not None
    assert accepted_state.world.dialogue is None
    assert len(accepted_state.world.quests) == 1

    # 2. Travel to cemetery grounds and trigger combat at desecrated_row
    world.do("travel:loc.street")
    world.do("travel:loc.grounds")
    before_combat = _assert_read_only_projection(world)
    precombat_rng = world.rng.getstate()

    world.do("travel:loc.desecrated_row")
    assert world.mode == "combat"
    combat_state = _assert_read_only_projection(world)
    assert combat_state.world is not None
    assert combat_state.world.encounter_id == "encounter.row_skeletons"

    # 3. Defeat recovery back to loc.grounds
    _finish_combat_setup(world)
    _down_all_heroes_stable(world)
    offer_state = _assert_read_only_projection(world)
    assert offer_state.accept_defeat is not None

    world.apply(AcceptDefeatAction(confirmed=True))
    recovered_state = _assert_read_only_projection(world)
    assert recovered_state.mode == "explore"
    assert recovered_state.world is not None
    assert recovered_state.world.location_id == "loc.grounds"
    assert recovered_state.world.model_dump(mode="json") == before_combat.world.model_dump(mode="json")
    assert world.rng.getstate() == precombat_rng

    # 4. Win combat at desecrated_row
    world.do("travel:loc.desecrated_row")
    assert world.mode == "combat"
    _win_current_combat(world)
    after_victory = _assert_read_only_projection(world)
    assert after_victory.mode == "explore"
    assert after_victory.world is not None
    assert after_victory.world.location_id == "loc.desecrated_row"
    assert any(a.id == "examine:clue.tailings" for a in after_victory.world.actions)

    # 5. Return to tavern, rest (spending 1 gp on long rest), verify repeated reads spend nothing
    world.do("travel:loc.grounds")
    world.do("travel:loc.street")
    world.do("travel:loc.tavern")
    fighter_id = party[0].id
    hp_cur, hp_max = world.party_hp[fighter_id]
    world.party_hp[fighter_id] = (max(1, hp_cur - 3), hp_max)
    world._sync_projection_state()

    tavern_before_rest = _assert_read_only_projection(world)
    assert tavern_before_rest.world is not None
    gold_before = world.currency
    long_rest_action = next(
        a for a in tavern_before_rest.world.actions if a.verb == "service" and "rest" in a.label.lower() and "long" in a.label.lower()
    )
    # Repeated reads must not spend gold or advance elapsed_rounds.
    assert world.currency == gold_before

    world.do(long_rest_action.id)
    tavern_after_rest = _assert_read_only_projection(world)
    assert tavern_after_rest.world is not None
    assert world.currency == gold_before - 1
    assert tavern_after_rest.party[0].hp == hp_max

    # 6. Standalone save reload parity
    reloaded = _save_and_reload_standalone(
        tmp_path,
        adventure_id="hollowbeck",
        world=world,
        party=party,
        rng_seed=77,
    )
    reloaded_state = _assert_read_only_projection(reloaded)
    assert reloaded_state.mode == tavern_after_rest.mode
    assert reloaded_state.world.model_dump(mode="json") == tavern_after_rest.world.model_dump(mode="json")
    assert [m.model_dump(mode="json") for m in reloaded_state.party] == [
        m.model_dump(mode="json") for m in tavern_after_rest.party
    ]
    assert [a.model_dump(mode="json") for a in reloaded_state.advancement] == [
        a.model_dump(mode="json") for a in tavern_after_rest.advancement
    ]


def test_read_only_projection_with_direct_hp_overlay_does_not_mutate_combatants() -> None:
    world = WorldSession(ir=load_adventure("drowned_mill"), rng=random.Random(19))
    fighter_id = world.party_slots[0].id
    original_combatant_hp = world.party_combatants[fighter_id].hp
    hp_max = world.party_hp[fighter_id][1]

    # Directly poke world.party_hp without calling apply(); projection must reflect it
    # without mutating world.party_combatants.
    world.party_hp[fighter_id] = (max(1, hp_max - 5), hp_max)
    before_rng = world.rng.getstate()

    state_a = world.to_state()
    state_b = project_state(world)

    assert state_a.model_dump(mode="json") == state_b.model_dump(mode="json")
    assert state_a.party[0].hp == max(1, hp_max - 5)
    assert world.party_combatants[fighter_id].hp == original_combatant_hp
    assert world.rng.getstate() == before_rng


def test_projection_does_not_mutate_typed_traps_in_equipment_state() -> None:
    from adventure.ir import TrapIR

    ir = load_adventure("drowned_mill").model_copy(deep=True)
    ir.traps.append(
        TrapIR(
            id="trap.test_wire",
            kind="poisoned_darts",
            location="loc.mill_floor",
            label="Tripwire",
            detect_dc=12,
            disarm_dc=12,
        )
    )
    world = WorldSession(ir=ir, rng=random.Random(31), party=_make_saved_party())
    world.equipment_state.pop("typed_traps", None)

    before = _capture_world_fingerprint(world)
    state = _assert_read_only_projection(world)
    assert state.world is not None
    assert "typed_traps" not in world.equipment_state
    assert _capture_world_fingerprint(world) == before


def test_projection_does_not_mutate_expired_w4_w5_spells() -> None:
    party = _make_saved_party()
    world = WorldSession(ir=load_adventure("hollowbeck"), rng=random.Random(32), party=party)
    caster_id = party[2].id  # Lyra (wizard)
    world.elapsed_rounds = 650
    world.equipment_state["rope_trick"] = {
        "location": world.location_id,
        "caster_id": caster_id,
        "expires_round": 600,
    }
    world.equipment_state["alarms"] = [
        {
            "location": world.location_id,
            "caster_id": caster_id,
            "mode": "mental",
            "expires_round": 600,
        }
    ]
    world.equipment_state["zone_of_truth"] = {
        "location": world.location_id,
        "caster_id": caster_id,
        "expires_round": 600,
    }
    world.equipment_state["tiny_hut"] = {
        "location": world.location_id,
        "caster_id": caster_id,
        "expires_round": 600,
    }
    world.party_combatants[caster_id].status_sources.append(
        {"spell": "rope_trick", "conditions": ["concealed"]}
    )

    before = _capture_world_fingerprint(world)
    state = _assert_read_only_projection(world)
    assert state.world is not None
    # Expired Rope Trick must not offer inside-Rope-Trick short rest, yet equipment_state stays untouched.
    assert not any("Rope Trick" in a.label for a in state.world.actions)
    assert "rope_trick" in world.equipment_state
    assert "alarms" in world.equipment_state
    assert "zone_of_truth" in world.equipment_state
    assert "tiny_hut" in world.equipment_state
    assert _capture_world_fingerprint(world) == before


def test_projection_does_not_clear_ineligible_utility_prompt() -> None:
    party = _make_saved_party()
    world = WorldSession(ir=load_adventure("drowned_mill"), rng=random.Random(33), party=party)
    caster_id = party[2].id
    prompt_payload = {
        "kind": "augury",
        "caster_id": caster_id,
        "title": "Augury",
        "body": "Weal or woe",
    }
    world._utility_prompt = deepcopy(prompt_payload)
    # Mark caster downed directly in party_hp without calling apply().
    _, hp_max = world.party_hp[caster_id]
    world.party_hp[caster_id] = (0, hp_max)

    before = _capture_world_fingerprint(world)
    state = _assert_read_only_projection(world)
    assert state.world is not None
    assert state.world.utility_prompt is None
    assert world._utility_prompt == prompt_payload
    assert _capture_world_fingerprint(world) == before


def test_projection_does_not_mutate_unnormalized_weapon_sets() -> None:
    party = _make_saved_party()
    world = WorldSession(ir=load_adventure("drowned_mill"), rng=random.Random(34), party=party)
    record = world.party_slots[0].record
    assert record is not None
    record.equipped.weapon_sets = []

    before = _capture_world_fingerprint(world)
    state = _assert_read_only_projection(world)
    assert state.world is not None
    assert len(state.world.equipment) == 4
    assert world.party_slots[0].record is not None
    assert world.party_slots[0].record.equipped.weapon_sets == []
    assert _capture_world_fingerprint(world) == before


def test_legacy_exploration_http_routes_unchanged(tmp_path, monkeypatch) -> None:
    import main

    store = JsonStore(tmp_path)
    set_store(store)
    rt = main.current_runtime()
    monkeypatch.setattr(rt, "world_session", None)
    monkeypatch.setattr(rt, "campaign_session", None)
    monkeypatch.setattr(rt, "active_save_id", None)
    monkeypatch.setattr(rt, "active_scenario_id", None)

    try:
        with TestClient(main.app) as client:
            char_ids = []
            for name, kit in [("Aldric", "fighter"), ("Seren", "cleric"), ("Vex", "rogue")]:
                c_res = client.post(
                    "/characters",
                    json={"name": name, "species_id": "human", "background_id": "sage", "class_id": kit},
                )
                assert c_res.status_code == 200, c_res.text
                char_ids.append(c_res.json()["id"])
            p_res = client.post("/parties", json={"name": "Parity Watch", "character_ids": char_ids})
            assert p_res.status_code == 200, p_res.text
            party = p_res.json()

            # Start Drowned Mill via legacy exploration route
            res = client.post(
                f"/parties/{party['id']}/adventures",
                json={"scenario_id": "drowned_mill", "revision": party["revision"]},
            )
            assert res.status_code == 200, res.text
            assert res.json().get("save_id")

            # Repeated GET /game/state calls must return identical views without mutating world or RNG
            assert rt.world_session is not None
            before = _capture_world_fingerprint(rt.world_session)
            g1 = client.get("/game/state")
            g2 = client.get("/game/state")
            assert g1.status_code == 200 and g2.status_code == 200
            started = g1.json()
            assert started["mode"] == "explore"
            assert started["world"]["location_id"] == "loc.mill_floor"
            assert g2.json() == started
            assert _capture_world_fingerprint(rt.world_session) == before

            # Travel via /game/action, save via /saves, and reload via /saves/{id}/load
            act = client.post(
                "/game/action", json={"action": {"type": "world", "action_id": "travel:loc.loft"}}
            )
            assert act.status_code == 200, act.text
            assert act.json()["world"]["location_id"] == "loc.loft"

            saved = client.post("/saves")
            assert saved.status_code == 200, saved.text
            save_id = saved.json()["id"]

            loaded = client.post(f"/saves/{save_id}/load")
            assert loaded.status_code == 200, loaded.text
            assert loaded.json()["world"]["location_id"] == "loc.loft"

            # Start Hollowbeck via legacy exploration route and verify repeated GET /game/state
            party_now = client.get(f"/parties/{party['id']}").json()
            hb = client.post(
                f"/parties/{party['id']}/adventures",
                json={"scenario_id": "hollowbeck", "revision": party_now["revision"]},
            )
            assert hb.status_code == 200, hb.text
            before_hb = _capture_world_fingerprint(rt.world_session)
            hb_g1 = client.get("/game/state")
            hb_g2 = client.get("/game/state")
            assert hb_g1.status_code == 200 and hb_g2.status_code == 200
            assert hb_g1.json()["world"]["location_id"] == "loc.tavern"
            assert hb_g1.json() == hb_g2.json()
            assert _capture_world_fingerprint(rt.world_session) == before_hb
    finally:
        set_store(None)
