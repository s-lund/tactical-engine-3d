"""All-down stable-party recovery UX for Drowned Mill and Hollowbeck (R2/F6/K3).

Death Saving Throws and Stabilizing rules remain unchanged (rules/SRD_CC_v5.2.pdf;
see NOTICE). Accept defeat and mid-combat load recovery only unlock while every
hero in an active WorldSession fight is at 0 HP.
"""

from __future__ import annotations

import random

import pytest
from fastapi.testclient import TestClient

from adventure.catalog import load_adventure
from adventure.world import WorldSession
from game import GameSession
from models import (
    AcceptDefeatAction,
    ConfirmDeploymentAction,
    DecideAction,
    EndTurnAction,
    InitiativeOrderAction,
    PendingDecisionView,
    DecisionOption,
)
from persist import JsonStore, set_store
from srd.dying import mark_zero_hp


@pytest.fixture
def api(tmp_path, monkeypatch):
    import main

    store = JsonStore(tmp_path)
    set_store(store)
    rt = main.current_runtime()
    monkeypatch.setattr(rt, "world_session", None)
    monkeypatch.setattr(rt, "campaign_session", None)
    monkeypatch.setattr(rt, "active_save_id", None)
    monkeypatch.setattr(rt, "active_scenario_id", None)
    with TestClient(main.app) as client:
        yield client, store
    set_store(None)


def _create_party(client: TestClient) -> dict:
    ids = []
    for name, kit in [("Aldric", "fighter"), ("Seren", "cleric"), ("Vex", "rogue")]:
        res = client.post(
            "/characters",
            json={"name": name, "species_id": "human", "background_id": "sage", "class_id": kit},
        )
        assert res.status_code == 200, res.text
        ids.append(res.json()["id"])
    res = client.post("/parties", json={"name": "Ash Watch", "character_ids": ids})
    assert res.status_code == 200, res.text
    return res.json()


def _finish_setup(world: WorldSession) -> None:
    world.apply(ConfirmDeploymentAction())
    while world.game.pending_decision is not None:
        world.apply(DecideAction(decision_id=world.game.pending_decision.id, option_id="skip"))
    while world.game.initiative_ties:
        world.apply(InitiativeOrderAction(unit_ids=list(world.game.initiative_ties[0])))
    while (pb := world.to_state().playback) is not None:
        from models import SettleCombatAction, SettleMoveAction
        world.apply(SettleCombatAction() if pb.kind == "combat" else SettleMoveAction())


def _down_all_heroes(game: GameSession, *, stabilize_all: bool = True, kill_first: bool = False) -> None:
    heroes = [u for u in game.units.values() if u.controller == "player"]
    assert heroes
    for idx, hero in enumerate(heroes):
        hero.hp = 0
        mark_zero_hp(hero)
        if kill_first and idx == 0:
            hero.dead = True
            hero.stable = False
        elif stabilize_all:
            hero.stable = True
            hero.dead = False


def test_mill_accept_defeat_restores_exact_precombat_checkpoint():
    world = WorldSession(ir=load_adventure("drowned_mill"), rng=random.Random(42))
    assert world.location_id == "loc.mill_floor"
    world.inventory["item.potion_of_healing"] = 1
    before_snapshot = world.snapshot()
    before_rng = world.rng.getstate()

    # Entering loc.grain_store immediately triggers encounter.dogs.
    state = world.do("travel:loc.grain_store")
    assert state.mode == "combat"
    assert state.accept_defeat is None
    _finish_setup(world)
    assert world.to_state().accept_defeat is None

    # Standing or partially-down party cannot concede.
    heroes = [u for u in world.game.units.values() if u.controller == "player"]
    for hero in heroes[:-1]:
        hero.hp = 0
        mark_zero_hp(hero)
        hero.stable = True
    assert world.to_state().accept_defeat is None
    with pytest.raises(ValueError, match="every hero is down"):
        world.apply(AcceptDefeatAction(confirmed=True))

    # Spend resources & mutate combat state before dropping the last hero.
    world.elapsed_rounds += 4
    world.inventory["item.potion_of_healing"] = 0
    world.flags.add("flag.alarm_raised")
    heroes[-1].hp = 0
    mark_zero_hp(heroes[-1])
    heroes[-1].stable = True
    heroes[0].dead = True
    heroes[0].stable = False

    offered = world.to_state()
    assert offered.mode == "combat"
    assert offered.accept_defeat is not None
    assert offered.accept_defeat.label == "Accept defeat…"
    assert "before the fight began" in offered.accept_defeat.confirmation

    # Unconfirmed concession is rejected without mutating state.
    with pytest.raises(ValueError, match="Confirm"):
        world.apply(AcceptDefeatAction(confirmed=False))
    assert world.mode == "combat"

    # Pending decision blocks accept_defeat until resolved.
    world.game.pending_decision = PendingDecisionView(
        id=99,
        unit_id=heroes[1].id,
        label="Pending",
        detail="Resolve first",
        options=[DecisionOption(id="skip", label="Skip")],
    )
    assert world.to_state().accept_defeat is None
    with pytest.raises(ValueError, match="every hero is down"):
        world.apply(AcceptDefeatAction(confirmed=True))
    world.game.pending_decision = None

    # Confirmed concession rewinds cleanly to the precombat exploration checkpoint.
    restored = world.apply(AcceptDefeatAction(confirmed=True))
    assert restored.mode == "explore"
    assert restored.accept_defeat is None
    assert world.location_id == "loc.mill_floor"
    assert not world.quest_failed
    assert "flag.party_wiped" not in world.flags
    assert "flag.alarm_raised" not in world.flags
    assert world.snapshot() == before_snapshot
    assert world.rng.getstate() == before_rng

    # Re-entering the grain store still starts the uncleared encounter normally.
    reentered = world.do("travel:loc.grain_store")
    assert reentered.mode == "combat"
    assert reentered.accept_defeat is None


def test_death_rules_unchanged_and_recovery_clears_offer():
    world = WorldSession(ir=load_adventure("drowned_mill"), rng=random.Random(7))
    world.do("travel:loc.grain_store")
    _finish_setup(world)
    _down_all_heroes(world.game, stabilize_all=False, kill_first=False)
    assert world.to_state().accept_defeat is not None

    # Player can still keep ending turns to roll death saves normally.
    after_turn = world.apply(EndTurnAction())
    assert after_turn.mode in {"combat", "explore"}

    # If a hero regains positive HP, the concede offer disappears immediately.
    if world.mode == "combat":
        hero = next(u for u in world.game.units.values() if u.controller == "player")
        hero.hp = 1
        hero.dead = False
        hero.stable = False
        assert world.to_state().accept_defeat is None
        with pytest.raises(ValueError, match="every hero is down"):
            world.apply(AcceptDefeatAction(confirmed=True))


def test_standalone_sandbox_never_offers_accept_defeat():
    game = GameSession(rng=random.Random(3))
    game.reset()
    game.begin_deployment()
    game.confirm_deployment()
    while game.pending_decision is not None:
        game.apply(DecideAction(decision_id=game.pending_decision.id, option_id="skip"))
    while game.initiative_ties:
        game.apply(InitiativeOrderAction(unit_ids=list(game.initiative_ties[0])))
    _down_all_heroes(game, stabilize_all=True)
    assert game.pending_decision is None
    assert game.to_state().accept_defeat is None
    with pytest.raises(ValueError, match="only available in adventures"):
        game.apply(AcceptDefeatAction(confirmed=True))


def test_api_all_down_allows_load_and_accept_defeat_in_hollowbeck(api):
    import main

    client, store = api
    party = _create_party(client)
    started = client.post(
        f"/parties/{party['id']}/adventures",
        json={"scenario_id": "hollowbeck", "revision": party["revision"]},
    )
    assert started.status_code == 200, started.text
    save_id = started.json()["save_id"]
    assert save_id

    # Move from tavern -> street -> cemetery grounds (exploration autosaved), then into combat.
    for action_id in ("travel:loc.street", "travel:loc.grounds"):
        res = client.post("/game/action", json={"action": {"type": "world", "action_id": action_id}})
        assert res.status_code == 200, res.text
        assert res.json()["mode"] == "explore"

    pre_fight_state = client.get("/game/state").json()
    assert pre_fight_state["world"]["location_id"] == "loc.grounds"
    pre_fight_hp = {m["id"]: m["hp"] for m in pre_fight_state["party"]}

    res = client.post("/game/action", json={"action": {"type": "world", "action_id": "travel:loc.desecrated_row"}})
    assert res.status_code == 200, res.text
    assert res.json()["mode"] == "combat"
    assert res.json()["accept_defeat"] is None

    # Mid-combat with standing heroes: Load, Save, and Accept Defeat are all blocked.
    assert client.post(f"/saves/{save_id}/load").status_code == 409
    assert client.post("/saves").status_code == 409
    assert client.post("/game/action", json={"action": {"type": "accept_defeat", "confirmed": True}}).status_code == 400

    # Drop all heroes to 0 HP (1 dead, 2 stabilized) — the F5 stable-party state.
    world = main.current_runtime().world_session
    assert world is not None
    _down_all_heroes(world.game, stabilize_all=True, kill_first=True)
    # Also mutate an in-combat carried/record value to prove load & accept_defeat both revert it.
    world.party_slots[0].record.hp = 0

    down_state = client.get("/game/state").json()
    assert down_state["mode"] == "combat"
    assert down_state["accept_defeat"]["label"] == "Accept defeat…"

    # Saving during combat and starting a new adventure stay blocked; loading the checkpoint now succeeds.
    assert client.post("/saves").status_code == 409
    assert client.post(
        f"/parties/{party['id']}/adventures",
        json={"scenario_id": "drowned_mill", "revision": store.get_party(party["id"]).revision},
    ).status_code == 409

    loaded = client.post(f"/saves/{save_id}/load")
    assert loaded.status_code == 200, loaded.text
    loaded_body = loaded.json()
    assert loaded_body["mode"] == "explore"
    assert loaded_body["world"]["location_id"] == "loc.grounds"
    assert loaded_body["saved_party_id"] == party["id"]
    assert loaded_body["saved_party_name"] == "Ash Watch"
    assert {m["id"]: m["hp"] for m in loaded_body["party"]} == pre_fight_hp

    # Re-enter combat, drop all heroes to 0 HP stabilized again, and recover via Accept defeat.
    res = client.post("/game/action", json={"action": {"type": "world", "action_id": "travel:loc.desecrated_row"}})
    assert res.status_code == 200, res.text
    assert res.json()["mode"] == "combat"
    world = main.current_runtime().world_session
    assert world is not None
    _down_all_heroes(world.game, stabilize_all=True, kill_first=True)

    # Unconfirmed fails with 400.
    assert client.post("/game/action", json={"action": {"type": "accept_defeat", "confirmed": False}}).status_code == 400

    # Confirmed rewinds to loc.grounds and persists cleanly.
    conceded = client.post("/game/action", json={"action": {"type": "accept_defeat", "confirmed": True}})
    assert conceded.status_code == 200, conceded.text
    conceded_body = conceded.json()
    assert conceded_body["mode"] == "explore"
    assert conceded_body["accept_defeat"] is None
    assert conceded_body["can_save"] is True
    assert conceded_body["world"]["location_id"] == "loc.grounds"
    assert {m["id"]: m["hp"] for m in conceded_body["party"]} == pre_fight_hp

    # Persisted save reflects the restored precombat checkpoint (not a wipe).
    saved_record = store.get_save(save_id)
    assert saved_record.world is not None
    assert saved_record.world.mode == "explore"
    assert saved_record.world.location_id == "loc.grounds"
    assert saved_record.world.quest_failed is False
    assert "flag.party_wiped" not in saved_record.world.flags
