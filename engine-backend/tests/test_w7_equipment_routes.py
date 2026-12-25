"""W7 coverage of the accepted equipment adaptation; see docs/equipment-rewards.md.

These seeded integration routes do not certify normal UI combat playthroughs.
Equipment / Carrying Capacity, rules/SRD_CC_v5.2.pdf; see NOTICE.
"""
from collections import Counter
import random

import pytest

import gear
from adventure.catalog import load_adventure
from adventure.world import WorldSession
from models import CharacterDraft, CharacterRecord, ItemStack, WorldDoAction
from persist import JsonStore, set_store
from srd.character import finalize_character
from srd.dice import Dice, ScriptedRng
from test_party_persistence import api, start  # Reuse isolated disk/API fixture.


ROSTERS = [('wizard',), ('rogue', 'ranger'), ('fighter', 'barbarian', 'paladin'),
           ('fighter', 'wizard', 'cleric', 'rogue')]


def records(classes):
    result = []
    for index, cls in enumerate(classes):
        record = finalize_character(CharacterDraft(name=f'W7 {cls}', species_id='human',
            background_id='soldier', class_id=cls))
        record.id = f'w7-{index}'
        result.append(record)
    return result


def act(w, command):
    return w.apply(WorldDoAction(action_id='gear:' + command))


def stock(w):
    return {s.id: Counter({i: sum(x.qty for x in s.record.carried if x.id == i)
                          for i in {x.id for x in s.record.carried}}) for s in w.party_slots}


def restore(w):
    # JSON roundtrip, fresh records and fresh world: no shared mutable state.
    return WorldSession(ir=w.ir, party=[CharacterRecord.model_validate_json(s.record.model_dump_json())
                        for s in w.party_slots], snapshot=type(w.snapshot()).model_validate_json(w.snapshot().model_dump_json()))


@pytest.mark.parametrize('classes', ROSTERS, ids=['solo-caster', 'ranged-pair', 'melee-trio', 'mixed-four'])
@pytest.mark.parametrize('first,second', [('drowned_mill', 'hollowbeck'), ('hollowbeck', 'drowned_mill')])
def test_cache_collect_equip_restart_and_second_adventure(api, classes, first, second):
    import main
    client, store = api
    ids = []
    for record in records(classes):
        store.put_character(record)
        ids.append(record.id)
    response = client.post('/parties', json={'name': 'W7 expedition', 'character_ids': ids})
    assert response.status_code == 200, response.text
    party = response.json()
    initial = start(client, party, first)
    w = main.world_session
    cache = next(c for c in w.ir.containers if c.gear_pool)
    # Seed the authored reward location, not a full adventure playthrough.
    w.location_id = cache.location
    w.revealed_containers.add(cache.id)
    w._open_container(cache.id, 'open')
    source = 'cache.' + cache.id
    items = w.equipment_state['sources'][source]['items']
    assert sum(items.values()) == 1 and set(items) <= set(cache.gear_pool)
    reward = next(iter(items))
    before = stock(w)

    def command(text):
        response = client.post('/game/action', json={'action': WorldDoAction(action_id='gear:' + text).model_dump()})
        assert response.status_code == 200, response.text
        return response.json()

    command('loot:' + source + ':*')
    after = stock(w)
    assert sum(after[i][reward] - before[i][reward] for i in ids) == 1
    owner = next(s.record for s in w.party_slots if after[s.id][reward] > before[s.id][reward])
    if reward == 'studded_leather':
        recipient = next(s.record for s in w.party_slots if s.record.equipped.armor == 'leather')
        if recipient.id != owner.id:
            command(f'transfer:{owner.id}:{reward}:{recipient.id}')
        old_ac = w._resource_units()[recipient.id].armor_class
        command(f'equip:{recipient.id}:armor:{reward}')
        assert w._resource_units()[recipient.id].armor_class == old_ac + 1
    else:
        assert reward in gear.options(owner, 'main_hand'), 'Reward must have an equipment consumer'
        command(f'equip:{owner.id}:main_hand:{reward}:1')
        command(f'switch:{owner.id}:1')
        assert w._resource_units()[owner.id].attack_name == gear.name(reward)
    expected = {s.id: (s.record.equipped.model_dump(), s.record.carried) for s in w.party_slots}
    expected_hp = dict(w.party_hp)
    assert client.post('/saves').status_code == 200
    set_store(JsonStore(store.root))
    main.world_session = None
    loaded = client.post(f"/saves/{initial['save_id']}/load")
    assert loaded.status_code == 200, loaded.text
    command('loot:' + source + ':*')
    for s in main.world_session.party_slots:
        assert (s.record.equipped.model_dump(), s.record.carried) == expected[s.id]
    assert main.world_session.party_hp == expected_hp
    party = client.get(f"/parties/{party['id']}").json()
    start(client, party, second)
    for s in main.world_session.party_slots:
        assert (s.record.equipped.model_dump(), s.record.carried) == expected[s.id]
    assert source not in main.world_session.equipment_state['sources']


@pytest.mark.parametrize('scenario', ['drowned_mill', 'hollowbeck'])
@pytest.mark.parametrize('classes', ROSTERS)
def test_regional_cache_has_no_filler_when_every_candidate_is_owned(scenario, classes):
    w = WorldSession(ir=load_adventure(scenario), party=records(classes), rng=random.Random(7))
    cache = next(c for c in w.ir.containers if c.gear_pool)
    for slot in w.party_slots:
        slot.record.carried.extend(ItemStack(id=i, name=gear.name(i)) for i in cache.gear_pool)
    w._cache_reward(cache)
    assert 'cache.' + cache.id not in w.equipment_state['sources']


def test_transfer_capacity_rejection_and_location_owned_overflow_survive_reload():
    w = WorldSession(party=records(('wizard', 'fighter')), rng=random.Random(7))
    donor, recipient = [s.record for s in w.party_slots]
    donor.carried.append(ItemStack(id='chain_mail', name='Chain Mail'))
    recipient.strength = 1
    before = stock(w)
    with pytest.raises(ValueError, match='cannot carry'):
        act(w, f'transfer:{donor.id}:chain_mail:{recipient.id}')
    assert stock(w) == before
    act(w, f'drop:{donor.id}:chain_mail')
    location = w.location_id
    source = 'dropped.' + location
    donor.strength = 1
    act(w, f'loot:{source}:*')
    assert w.equipment_state['sources'][source]['items']['chain_mail'] == 1
    w = restore(w)
    w.location_id = next(loc.id for loc in w.ir.locations if loc.id != location)
    assert all(row['id'] != source for row in w._loot_views())
    with pytest.raises(ValueError, match='not here'):
        act(w, f'loot:{source}:*')
    w.location_id = location
    w.party_slots[1].record.strength = 30
    act(w, f'loot:{source}:*')
    collected = stock(w)
    assert collected[recipient.id]['chain_mail'] == before[recipient.id]['chain_mail'] + 1
    assert collected[donor.id]['chain_mail'] == before[donor.id]['chain_mail'] - 1
    act(w, f'loot:{source}:*')
    assert stock(w) == collected


def test_failed_lock_then_quiet_key_preserves_alarm_and_essential_rewards():
    w = WorldSession(party=records(('rogue', 'wizard')), rng=random.Random(7))
    c = w.ir.container('container.strongbox')
    w.location_id = c.location
    w.revealed_containers.add(c.id)
    w.party_slots[0].record.carried.append(ItemStack(id='thieves_tools', name="Thieves' Tools"))
    w.dice = Dice(ScriptedRng([1] * 10))
    w._open_container(c.id, 'pick')
    assert c.id not in w.opened
    w = restore(w)
    assert not w.equipment_state['alerted']
    w._grant_item('item.strongbox_key')
    w._open_container(c.id, 'key')
    assert c.id in w.opened
    assert w.inventory['item.ledger'] == 1 and w.inventory['item.wheel_key'] == 1
    assert not w.equipment_state['alerted'] and not w.equipment_state['durability']
    w = restore(w)
    before = dict(w.inventory)
    with pytest.raises(ValueError, match='Already open'):
        w._open_container(c.id, 'key')
    assert w.inventory == before


@pytest.mark.parametrize('roll,result', [(1, 'triggered'), (20, 'disarmed')])
def test_disarm_outcome_persists_and_opening_cannot_damage_twice(roll, result):
    w = WorldSession(ir=load_adventure('hollowbeck'), party=records(('rogue', 'cleric')), rng=random.Random(7))
    c = w.ir.containers[0]
    w.location_id = c.location
    w.party_slots[0].record.carried.append(ItemStack(id='thieves_tools', name="Thieves' Tools"))
    before = sum(hp for hp, maximum in w.party_hp.values())
    w.dice = Dice(ScriptedRng([roll] * 10))
    w._cache_trap(c, disarm=True)
    assert w.equipment_state['traps'][c.id] == result
    assert sum(hp for hp, maximum in w.party_hp.values()) == before - (c.trap_damage if roll == 1 else 0)
    w = restore(w)
    hp = dict(w.party_hp)
    w._cache_trap(c, disarm=True)
    w._open_container(c.id, 'open')
    assert w.party_hp == hp


@pytest.mark.parametrize('classes', ROSTERS)
@pytest.mark.parametrize('scenario,encounter', [('drowned_mill', 'encounter.bandits'),
                                               ('hollowbeck', 'encounter.row_skeletons')])
def test_authored_encounter_salvage_collect_and_reload_conserve_items(classes, scenario, encounter):
    w = WorldSession(ir=load_adventure(scenario), party=records(classes), rng=random.Random(7))
    w._start_combat(w.ir.encounter(encounter))
    expected = Counter()
    for unit in w.game.units.values():
        if unit.controller == 'ai' and not unit.bystander:
            expected.update(unit.recoverable_gear)
            unit.hp = 0  # Seed victory; this test covers the handoff, not combat resolution.
    assert expected, 'Use an authored encounter with physical salvage'
    w.game._check_surrender()
    w.game._check_combat_over()
    assert w.game.combat_over
    w._finish_combat()
    source = 'encounter.' + encounter
    assert w.equipment_state['sources'][source]['items'] == dict(expected)
    before = sum(stock(w).values(), Counter())
    act(w, f'loot:{source}:*')
    w = restore(w)
    after = sum(stock(w).values(), Counter())
    remaining = Counter(w.equipment_state['sources'][source]['items'])
    assert after + remaining == before + expected
    act(w, f'loot:{source}:*')
    assert sum(stock(w).values(), Counter()) + Counter(w.equipment_state['sources'][source]['items']) == before + expected
