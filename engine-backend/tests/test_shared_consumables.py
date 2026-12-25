"""Inventory ownership policy. Healing rules remain covered by test_l2_features.

SRD material used by the existing character/attack fixtures: see NOTICE.
"""

import pytest
from turn_helpers import api_turn
from fastapi.testclient import TestClient

import main
from consumables import POTION
from models import BackgroundAsi, CharacterDraft, CharacterRecord, StashItem
from persist import JsonStore, set_store
from srd.character import finalize_character
from srd.dice import ScriptedRng


def potion():
    return StashItem(id=POTION, name="Potion of Healing")


@pytest.fixture
def campaign(tmp_path, monkeypatch):
    store = JsonStore(tmp_path)
    set_store(store)
    for name in ("Rook", "Ash"):
        record = finalize_character(CharacterDraft(
            name=name, species_id="human", background_id="soldier", class_id="fighter",
            background_asi=BackgroundAsi(mode="plus2_plus1", plus2="strength", plus1="constitution"),
        ))
        store.put_character(record)
    monkeypatch.setattr(main, "world_session", None)
    monkeypatch.setattr(main, "session", main.GameSession())
    monkeypatch.setattr(main, "active_save_id", None)
    monkeypatch.setattr(main, "active_scenario_id", None)
    client = TestClient(main.app)
    ids = [record.id for record in store.list_characters()]
    assert client.post("/game/start", json={"scenario_id": "drowned_mill", "party_ids": ids}).status_code == 200
    yield client, store, ids
    set_store(None)


def act(client, **action):
    return client.post("/game/action", json={"action": action})


def stock(qty):
    world = main.world_session
    world.inventory[POTION] = qty
    world.item_types[POTION] = "consumable"
    world.item_names[POTION] = "Potion of Healing"


def transfer(client, hero, direction="take", item=POTION):
    return act(client, type="world", action_id=f"stash:{direction}:{hero}:{item}")


def enter(client):
    assert act(client, type="world", action_id="travel:loc.grain_store").status_code == 200
    # Inventory fixture: distant dogs hold position while heroes spend resources.
    main.world_session.game.ai_policy = 'hold_and_shoot'
    assert act(client, type="confirm_deployment").status_code == 200
    for unit in main.world_session.game.units.values():
        if unit.controller == "player":
            unit.hp = 1


def drink(client, hero):
    api_turn(client, hero)
    assert act(client, type="select", unit_id=hero).status_code == 200
    return act(client, type="cast", unit_id=hero, ability_id="potion_healing", target_id=hero)


def test_one_shared_potion_cannot_be_consumed_by_two_heroes(campaign):
    client, _, ids = campaign
    stock(1)
    enter(client)
    assert drink(client, ids[0]).status_code == 200
    assert main.world_session.inventory.get(POTION, 0) == 0
    assert act(client, type="settle_combat").status_code == 200
    other = main.world_session.game.units[ids[1]]
    hp = other.hp
    assert drink(client, ids[1]).status_code == 400
    assert other.hp == hp and other.bonus_available
    assert other.feature_uses["potion_healing"] == 0


def test_shared_first_then_own_stash_and_immediate_save(campaign):
    client, store, ids = campaign
    stock(3)
    assert transfer(client, ids[0]).status_code == 200
    assert transfer(client, ids[1]).status_code == 200
    assert len(store.get_character(ids[0]).stash) == 1
    enter(client)
    assert drink(client, ids[0]).status_code == 200
    assert len(store.get_character(ids[0]).stash) == 1
    assert act(client, type="settle_combat").status_code == 200
    assert drink(client, ids[1]).status_code == 200
    assert store.get_character(ids[1]).stash == []  # Already persisted during animation.
    assert len(store.get_character(ids[0]).stash) == 1
    assert act(client, type="settle_combat").status_code == 200
    assert act(client, type="settle_combat").status_code == 200
    assert store.get_character(ids[1]).stash == []


def test_four_individual_items_scrolls_transfer_back_and_combat_guard(campaign):
    client, store, ids = campaign
    stock(4)
    world = main.world_session
    world.inventory["item.scroll_test"] = 1
    world.item_types["item.scroll_test"] = "scroll"
    world.item_names["item.scroll_test"] = "Sealed scroll"
    assert transfer(client, ids[0], item="item.scroll_test").status_code == 200
    for _ in range(3):
        assert transfer(client, ids[0]).status_code == 200
    assert len(store.get_character(ids[0]).stash) == 4
    assert transfer(client, ids[0]).status_code == 400
    assert transfer(client, ids[0], item="item.pry_bar").status_code == 400
    assert transfer(client, ids[0], "return", "item.scroll_test").status_code == 200
    assert world.inventory["item.scroll_test"] == 1
    assert transfer(client, ids[0]).status_code == 200
    enter(client)
    before = store.get_character(ids[0]).stash
    assert transfer(client, ids[0], "return").status_code == 400
    assert store.get_character(ids[0]).stash == before
    assert all(not view.actions for view in world.to_state().world.stashes)


def test_stash_follows_character_into_new_group_and_old_save_does_not_restore_it(campaign):
    client, store, ids = campaign
    stock(1)
    old_id = main.active_save_id
    assert transfer(client, ids[0]).status_code == 200
    enter(client)
    assert drink(client, ids[0]).status_code == 200
    assert store.get_character(ids[0]).stash == []
    assert client.post(f"/saves/{old_id}/load").status_code == 200
    assert main.world_session.party_slots[0].record.stash == []
    assert main.world_session.inventory.get(POTION, 0) == 0
    stock(1)
    assert transfer(client, ids[0]).status_code == 200
    assert client.post("/game/start", json={"scenario_id": "hollowbeck", "party_ids": [ids[0]]}).status_code == 200
    assert len(main.world_session.party_slots[0].record.stash) == 1
    assert transfer(client, ids[0], "return").status_code == 200
    assert store.get_character(ids[0]).stash == []
    assert main.world_session.inventory[POTION] == 1


def test_export_before_checkpoint_loot_is_not_duplicated(campaign):
    client, store, ids = campaign
    original = store.get_save(main.active_save_id).world
    stock(1)
    assert transfer(client, ids[0]).status_code == 200
    save = store.get_save(main.active_save_id)
    save.world = original
    store.put_save(save)
    assert client.post(f"/saves/{save.id}/load").status_code == 200
    world = main.world_session
    assert world.inventory[POTION] == -1
    world._grant_item(POTION)  # Reacquiring the same loot pays the earlier export.
    assert world.inventory.get(POTION, 0) == 0
    assert transfer(client, ids[0]).status_code == 400


def test_character_edit_preserves_stash(campaign):
    client, store, ids = campaign
    stock(1)
    assert transfer(client, ids[0]).status_code == 200
    draft = CharacterDraft(
        name="Renamed", species_id="human", background_id="soldier", class_id="fighter",
        background_asi=BackgroundAsi(mode="plus2_plus1", plus2="strength", plus1="constitution"),
    )
    assert client.patch(f"/characters/{ids[0]}", json=draft.model_dump()).status_code == 200
    assert len(store.get_character(ids[0]).stash) == 1


def test_sandbox_consumption_persists_portable_stash(campaign):
    client, store, ids = campaign
    stock(1)
    assert transfer(client, ids[0]).status_code == 200
    assert client.post("/game/start", json={"scenario_id": "sandbox", "party_ids": [ids[0]]}).status_code == 200
    # Persistence fixture: enemy attacks must not randomly defeat the solo
    # hero before its first turn. Keep real Initiative and settlement paths.
    main.session.rng = ScriptedRng([1] * 200)
    assert act(client, type="confirm_deployment").status_code == 200
    api_turn(client, ids[0])
    main.session.units[ids[0]].hp = 1
    assert drink(client, ids[0]).status_code == 200
    assert store.get_character(ids[0]).stash == []


def test_interrupted_transfer_materialization_recovers_both_owners(campaign, monkeypatch):
    client, store, ids = campaign
    stock(1)
    save = store.get_save(main.active_save_id)
    character = store.get_character(ids[0])
    character.stash = [potion()]
    save.world.inventory.pop(POTION, None)
    save.stash_transfers = {POTION: 1}
    save.world.stash_transfers = {POTION: 1}
    replace = store._replace_json
    def interrupted(path, text):
        if path.parent == store.saves_dir:
            raise OSError("Interrupted after writing character")
        replace(path, text)
    monkeypatch.setattr(store, "_replace_json", interrupted)
    store.commit_stash_transfer(character, save)
    assert (store.root / "inventory-transaction.json").exists()
    reopened = JsonStore(store.root)
    assert len(reopened.get_character(ids[0]).stash) == 1
    assert reopened.get_save(save.id).stash_transfers == {POTION: 1}
    assert reopened.get_save(save.id).world.inventory.get(POTION, 0) == 0
    assert not (store.root / "inventory-transaction.json").exists()


def test_rewound_checkpoint_cannot_duplicate_exports(campaign):
    client, store, ids = campaign
    stock(1)
    assert client.post("/saves").status_code == 200
    original = store.get_save(main.active_save_id).world
    assert transfer(client, ids[0]).status_code == 200
    current = store.get_save(main.active_save_id)
    current.world = original  # Simulate loading an older world checkpoint.
    store.put_save(current)
    for _ in range(2):
        assert client.post(f"/saves/{current.id}/load").status_code == 200
        assert main.world_session.inventory.get(POTION, 0) == 0
        assert transfer(client, ids[0]).status_code == 400
        assert len(store.get_character(ids[0]).stash) == 1


def test_invalid_cast_and_failed_personal_save_do_not_heal_or_spend(campaign, monkeypatch):
    client, store, ids = campaign
    stock(1)
    assert transfer(client, ids[0]).status_code == 200
    enter(client)
    hero = main.world_session.game.units[ids[0]]
    hero.hp = hero.hp_max
    assert drink(client, ids[0]).status_code == 400
    assert hero.bonus_available and len(store.get_character(ids[0]).stash) == 1
    hero.hp = 1
    def fail(_record):
        raise OSError("Disk full")
    monkeypatch.setattr(store, "put_character", fail)
    assert drink(client, ids[0]).status_code == 503
    assert hero.hp == 1 and hero.bonus_available
    assert len(store.get_character(ids[0]).stash) == 1


def test_legacy_character_defaults_to_empty_stash_and_capacity_is_validated(campaign):
    _, store, ids = campaign
    data = store.get_character(ids[0]).model_dump()
    data.pop("stash")
    assert CharacterRecord.model_validate(data).stash == []
    data["stash"] = [potion().model_dump()] * 5
    with pytest.raises(ValueError):
        CharacterRecord.model_validate(data)


def test_real_attack_completion_and_checkpoint_keep_remaining_stock(campaign):
    client, _, ids = campaign
    stock(2)
    enter(client)
    assert drink(client, ids[0]).status_code == 200
    assert act(client, type="settle_combat").status_code == 200
    world = main.world_session
    game = world.game
    # A bounded encounter fixture: one adjacent, injured enemy. Finish via the
    # normal attack and playback settlement path, never by calling _finish_combat.
    hero = game.units[ids[0]]
    enemy = next(unit for unit in game.units.values() if unit.controller == "ai")
    enemy.hp = 1
    enemy.position.x, enemy.position.y = hero.position.x, hero.position.y - 1
    game.units = {ids[0]: hero, ids[1]: game.units[ids[1]], enemy.id: enemy}
    game.rng = ScriptedRng([20] + [6] * 20)
    assert act(client, type="attack", unit_id=hero.id, target_id=enemy.id).status_code == 200
    for _ in range(10):
        if world.mode == "explore":
            break
        assert act(client, type="settle_combat").status_code == 200
    assert world.mode == "explore"
    assert world.inventory[POTION] == 1
    save_id = main.active_save_id
    assert client.post(f"/saves/{save_id}/load").status_code == 200
    assert main.world_session.inventory[POTION] == 1
