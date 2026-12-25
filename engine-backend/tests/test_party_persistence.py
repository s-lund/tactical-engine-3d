"""Saved-party and checkpoint storage regression tests."""
import pytest

from models import SaveRecord
from persist import JsonStore


@pytest.fixture
def api(tmp_path, monkeypatch):
    import main
    from fastapi.testclient import TestClient
    from persist import set_store
    store = JsonStore(tmp_path)
    set_store(store)
    monkeypatch.setattr(main, 'world_session', None)
    monkeypatch.setattr(main, 'active_save_id', None)
    monkeypatch.setattr(main, 'active_scenario_id', None)
    with TestClient(main.app) as client:
        yield client, store
    set_store(None)


def created_party(client):
    ids = []
    for name, kit in [('Aldric', 'fighter'), ('Lyra', 'wizard')]:
        response = client.post('/characters', json=dict(name=name, species_id='human', background_id='sage', class_id=kit))
        assert response.status_code == 200, response.text
        ids.append(response.json()['id'])
    response = client.post('/parties', json=dict(name='The Wayfarers', character_ids=ids))
    assert response.status_code == 200, response.text
    return response.json()


def start(client, party, scenario):
    response = client.post(f"/parties/{party['id']}/adventures", json=dict(scenario_id=scenario, revision=party['revision']))
    assert response.status_code == 200, response.text
    return response.json()


def test_interrupted_save_replacement_preserves_last_good_checkpoint(tmp_path, monkeypatch):
    from pathlib import Path
    store = JsonStore(tmp_path)
    original = SaveRecord(id='checkpoint', title='Before', scenario_id='drowned_mill',
        party_ids=[], updated_at='2026-09-07T00:00:00Z')
    store.put_save(original)
    updated = original.model_copy(update={'title': 'After'})
    def interrupted(*args, **kwargs):
        raise OSError('Simulated interrupted replacement')
    monkeypatch.setattr(Path, 'replace', interrupted)
    with pytest.raises(OSError):
        store.put_save(updated)
    assert store.get_save(original.id) == original


def test_checkpoint_members_survive_library_edits_and_deletion(api):
    client, store = api
    party = created_party(client)
    initial = start(client, party, 'drowned_mill')
    first, second = [member['id'] for member in party['members']]
    store.delete_character(first)
    edited = store.get_character(second)
    edited.name = 'Changed library name'
    store.put_character(edited)
    loaded = client.post(f"/saves/{initial['save_id']}/load")
    assert loaded.status_code == 200, loaded.text
    assert loaded.json()['party'] == initial['party']
    assert store.get_character(second).name == 'Changed library name'


def test_party_carries_xp_money_equipment_loot_and_spending_to_second_adventure(api):
    import main
    from models import StashItem
    client, store = api
    party = created_party(client)
    templates = [m.model_dump() for m in store.list_characters()]
    state = start(client, party, 'drowned_mill')
    first_save = state['save_id']
    world = main.world_session
    world._award('fixture', 601)
    world.currency = 83  # Silver: must become 8 gp 3 sp, not 83 gp.
    world.inventory['item.potion_healing'] = 2
    world.item_types['item.potion_healing'] = 'consumable'
    world.item_names['item.potion_healing'] = 'Potion of Healing'
    world.inventory['item.wand'] = 1
    world.item_types['item.wand'] = 'magic_item'
    world.item_names['item.wand'] = 'Wand of Magic Missiles'
    world.wand_charges = 3
    wizard = world._resource_units()[party['members'][1]['id']]
    wizard.spell_slots_1 = 0
    world.elapsed_rounds = 1000
    world.last_rest_round = 990
    world.party_slots[1].record.stash.append(StashItem(id='item.potion_healing',name='Potion of Healing',type='consumable'))
    assert client.post('/saves').status_code == 200
    old_checkpoint = store.get_save(first_save).model_dump()
    party = client.get(f"/parties/{party['id']}").json()
    state = start(client, party, 'hollowbeck')
    carried = main.world_session
    assert state['saved_party_id'] == party['id']
    assert [view['xp'] for view in state['advancement']] == [300, 300]
    assert carried.party_xp == 601 and carried.xp_remainder == 1
    assert carried.currency == 8 and carried.currency_remainder_cp == 30
    assert state['world']['currency_display'] == '8 gp · 3 sp · 0 cp'
    assert carried.inventory['item.potion_healing'] == 2 and carried.wand_charges == 3
    assert carried._resource_units()[wizard.id].spell_slots_1 == 0
    assert carried.elapsed_rounds == 1000 and carried.last_rest_round == 990
    assert carried.party_slots[0].record.equipped == world.party_slots[0].record.equipped
    assert len(carried.party_slots[1].record.stash) == 1
    assert store.get_save(first_save).world == SaveRecord.model_validate(old_checkpoint).world
    assert [m.model_dump() for m in store.list_characters()] == templates
    # Restart the store and replace session state: the checkpoint must be sufficient.
    from persist import set_store
    set_store(JsonStore(store.root))
    main.world_session = None
    response = client.post(f"/saves/{state['save_id']}/load")
    assert response.status_code == 200, response.text
    assert main.world_session._resource_units()[wizard.id].spell_slots_1 == 0
    assert main.world_session.wand_charges == 3


def test_old_adventure_branches_without_rewinding_latest_party(api):
    import main
    client, store = api
    party = created_party(client)
    old = start(client, party, 'drowned_mill')
    party = client.get(f"/parties/{party['id']}").json()
    new = start(client, party, 'hollowbeck')
    main.world_session._award('later', 1000)
    main.world_session.currency = 100
    client.post('/saves')
    latest = store.get_party(party['id']).model_dump()
    original_save = store.get_save(old['save_id']).model_dump()
    response = client.post(f"/saves/{old['save_id']}/load")
    assert response.status_code == 200, response.text
    branch = response.json()
    assert branch['saved_party_id'] != party['id'] and branch['save_id'] != old['save_id']
    assert 'branch' in branch['party_notice']
    main.world_session._award('branch', 50)
    client.post('/saves')
    assert store.get_party(party['id']).model_dump() == latest
    assert store.get_save(old['save_id']).model_dump() == original_save
    assert store.get_save(new['save_id']).party_id == party['id']


def test_independent_parties_stale_departure_and_combat_guard(api):
    import main
    client, store = api
    first = created_party(client)
    second = client.post('/parties', json=dict(name='Other party', character_ids=[m['id'] for m in first['members']])).json()
    start(client, first, 'drowned_mill')
    assert client.post(f"/parties/{first['id']}/adventures", json=dict(scenario_id='hollowbeck',revision=first['revision'])).status_code == 409
    main.world_session.do('travel:loc.grain_store')
    assert client.post(f"/parties/{second['id']}/adventures", json=dict(scenario_id='hollowbeck',revision=second['revision'])).status_code == 409
    assert store.get_party(second['id']).revision == 0
    assert client.post('/game/start', json=dict(scenario_id='sandbox', party_ids=[m['id'] for m in first['members']])).status_code == 409


def test_party_journal_recovers_both_records_after_interrupted_materialization(api, monkeypatch):
    client, store = api
    party = created_party(client)
    state = start(client, party, 'drowned_mill')
    updated = store.get_party(party['id'])
    updated.money_cp = 1234
    updated.revision += 1
    save = store.get_save(state['save_id'])
    save.party_snapshot = updated.model_copy(deep=True)
    replace = store._replace_json
    def interrupted(path, content):
        if path.parent == store.saves_dir:
            raise OSError('Interrupted after party write')
        replace(path, content)
    monkeypatch.setattr(store, '_replace_json', interrupted)
    store.commit_party(updated, save)
    assert (store.root / 'party-transaction.json').exists()
    restarted = JsonStore(store.root)
    assert restarted.get_party(party['id']).money_cp == 1234
    assert restarted.get_save(save.id).party_snapshot == updated
    assert not (store.root / 'party-transaction.json').exists()


def test_legacy_import_preserves_original_and_library(api):
    import main
    client, store = api
    party = created_party(client)
    response = client.post('/game/start', json=dict(scenario_id='drowned_mill', party_ids=[m['id'] for m in party['members']]))
    assert response.status_code == 200
    main.world_session._award('legacy', 601)
    main.world_session.currency = 83
    client.post('/saves')
    old_id = response.json()['save_id']
    original = store.get_save(old_id)
    templates = store.list_characters()
    imported = client.post(f'/saves/{old_id}/import-party')
    assert imported.status_code == 200, imported.text
    assert imported.json()['save_id'] != old_id
    assert [v['xp'] for v in imported.json()['advancement']] == [300, 300]
    assert imported.json()['world']['currency_display'] == '8 gp · 3 sp · 0 cp'
    assert store.get_save(old_id) == original
    assert store.list_characters() == templates


def test_individual_xp_and_money_roundtrip(api):
    import main
    client, store = api
    party = created_party(client)
    record = store.get_party(party['id'])
    record.members[0].xp = 500
    record.members[1].xp = 100
    record.money_cp = 837
    store.put_party(record)
    start(client, party, 'drowned_mill')
    main.world_session._award('shared reward', 100)
    client.post('/saves')
    party = client.get(f"/parties/{party['id']}").json()
    state = start(client, party, 'hollowbeck')
    assert [v['xp'] for v in state['advancement']] == [550, 150]
    assert state['world']['currency_display'] == '8 gp · 3 sp · 7 cp'
    party = client.get(f"/parties/{party['id']}").json()
    state = start(client, party, 'drowned_mill')
    assert state['world']['currency_display'] == '8 gp · 3 sp · 7 cp'


def test_private_stash_transfer_rolls_back_if_commit_fails_and_carried_potion_works(api, monkeypatch):
    import main
    client, store = api
    party = created_party(client)
    start(client, party, 'hollowbeck')
    hero = party['members'][0]['id']
    world = main.world_session
    world.inventory['item.potion_healing'] = 2
    world.item_names['item.potion_healing'] = 'Potion of Healing'
    world.item_types['item.potion_healing'] = 'consumable'
    client.post('/saves')
    act = lambda **action: client.post('/game/action', json={'action': action})
    replace = store._replace_json
    def interrupted(path, content):
        if path.name == 'party-transaction.json':
            raise OSError('Disk unavailable before commit')
        replace(path, content)
    monkeypatch.setattr(store, '_replace_json', interrupted)
    response = act(type='world', action_id=f'stash:take:{hero}:item.potion_healing')
    assert response.status_code == 503, response.text
    assert main.world_session.inventory['item.potion_healing'] == 2
    assert main.world_session.party_slots[0].record.stash == []
    monkeypatch.setattr(store, '_replace_json', replace)
    assert act(type='world', action_id=f'stash:take:{hero}:item.potion_healing').status_code == 200
    assert len(store.get_party(party['id']).members[0].stash) == 1
    assert store.get_character(hero).stash == []
    party = client.get(f"/parties/{party['id']}").json()
    start(client, party, 'drowned_mill')
    assert act(type='world', action_id='travel:loc.grain_store').status_code == 200
    assert act(type='confirm_deployment').status_code == 200
    from turn_helpers import api_turn
    api_turn(client, hero)
    main.world_session.game.units[hero].hp = 1
    assert act(type='select', unit_id=hero).status_code == 200
    result = act(type='cast', unit_id=hero, ability_id='potion_healing', target_id=hero)
    assert result.status_code == 200, result.text
    assert main.world_session.inventory.get('item.potion_healing', 0) == 0
    assert main.world_session.game.units[hero].hp > 1
