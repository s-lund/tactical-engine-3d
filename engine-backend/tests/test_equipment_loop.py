"""Equipment/Carrying Capacity/Breaking Objects, rules/SRD_CC_v5.2.pdf; see NOTICE.
Accepted cache, loot and preset contracts are in docs/equipment-rewards.md.
"""
import random
import pytest

import gear
from adventure.world import WorldSession
from adventure.catalog import load_adventure
from models import CharacterDraft, ItemStack, WorldDoAction
from srd.character import finalize_character
from srd.dice import Dice, ScriptedRng


def world(record_id=None):
    record = finalize_character(CharacterDraft(name='Ada', species_id='human',
        background_id='soldier', class_id='fighter'))
    if record_id is not None:
        record.id = record_id
    record.carried.append(ItemStack(id='longbow', name='Longbow'))
    return WorldSession(party=[record], rng=random.Random(7))


def action(w, text):
    return w.apply(WorldDoAction(action_id='gear:' + text))


def test_two_sets_persist_without_duplicate_weight_or_resource_reset():
    w = world()
    record = w.party_slots[0].record
    actor = w._resource_units()[record.id]
    actor.hp = 3
    w.party_hp[record.id] = (3, actor.hp_max)
    before = gear.weight(record)
    action(w, f'equip:{record.id}:main_hand:longbow:1')
    action(w, f'switch:{record.id}:1')
    assert actor.hp == 3
    assert actor.attack_kind == 'ranged_weapon'
    assert gear.weight(record) == before
    restored = WorldSession(ir=w.ir, party=[record.model_copy(deep=True)], snapshot=w.snapshot())
    assert restored.party_slots[0].record.equipped.active_set == 1
    assert restored._resource_units()[record.id].attack_name == 'Longbow'


def test_two_handed_conflict_is_atomic():
    w = world()
    r = w.party_slots[0].record
    r.carried.append(ItemStack(id='shield', name='Shield'))
    before = r.model_dump()
    with pytest.raises(ValueError, match='two-handed'):
        action(w, f'equip:{r.id}:off_hand:shield:0')
    assert r.model_dump() == before


def test_loot_overflow_stays_at_source_and_cannot_duplicate_after_reload():
    w = world()
    r = w.party_slots[0].record
    r.strength = 1
    w._source('test', 'Test cache', ['chain_mail'])
    action(w, 'loot:test:*')
    assert w.equipment_state['sources']['test']['items']['chain_mail'] == 1
    r.strength = 30
    action(w, 'loot:test:*')
    assert w.equipment_state['sources']['test']['items']['chain_mail'] == 0
    restored = WorldSession(ir=w.ir, party=[r], snapshot=w.snapshot())
    count = sum(i.qty for i in r.carried if i.id == 'chain_mail')
    action(restored, 'loot:test:*')
    assert sum(i.qty for i in r.carried if i.id == 'chain_mail') == count


def test_failed_perception_is_persisted_until_authored_change():
    w = world()
    c = w.ir.container('container.emergency_cache')
    w.location_id = c.location
    w.dice = Dice(ScriptedRng([1]))
    w._perceive_caches()
    assert c.id not in w.revealed_containers
    restored = WorldSession(ir=w.ir, party=[w.party_slots[0].record], snapshot=w.snapshot())
    restored.dice = Dice(ScriptedRng([]))
    restored._perceive_caches()
    assert c.id not in restored.revealed_containers
    restored.flags.add(c.retry_flag)
    restored.dice = Dice(ScriptedRng([20]))
    restored._perceive_caches()
    assert c.id in restored.revealed_containers


def test_trap_fires_once_and_cache_reward_is_region_bounded():
    w = world()
    w.ir = load_adventure('hollowbeck')
    c = w.ir.containers[0]
    w.location_id = c.location
    actor = w._party_actors()[0]
    hp = actor.hp
    w._cache_trap(c)
    w._cache_trap(c)
    assert actor.hp == hp - c.trap_damage
    w._cache_reward(c)
    items = w.equipment_state['sources']['cache.' + c.id]['items']
    assert set(items) <= set(c.gear_pool)
    assert sum(items.values()) == 1


def test_salvage_uses_actual_dead_unit_gear_only():
    w = world()
    from models import Unit, Vec3
    dead = Unit(id='dead', name='Cultist', kind='cultist', controller='ai', hp=0, position=Vec3(x=0,y=0,z=0),
                recoverable_gear=['sickle','leather'])
    living = dead.model_copy(update={'id':'living','hp':5})
    w._salvage([dead,living], 'test')
    assert w.equipment_state['sources']['encounter.test']['items'] == {'sickle':1,'leather':1}


def test_force_tracks_durability_and_warned_alarm_survives_reload():
    w = world()
    c = w.ir.container('container.strongbox')
    w.location_id = c.location
    w.revealed_containers.add(c.id)
    w.dice = Dice(ScriptedRng([1, 20, 6, 6, 6, 6]))
    w._open_container(c.id, 'force')
    assert c.id not in w.opened
    assert w.equipment_state['durability'][c.id] == 10
    w._open_container(c.id, 'force')
    assert c.id in w.opened
    restored = WorldSession(ir=w.ir, party=[w.party_slots[0].record], snapshot=w.snapshot())
    assert restored.equipment_state['alerted']['encounter.kessel']


def test_combat_switch_spends_action_preserves_damage_and_rejects_pending():
    # Initiative rolls are assigned in ID order; a random UUID changes who
    # receives the seeded rolls. This equipment test requires the hero's turn.
    w = world(record_id='000-equipment-hero')
    r = w.party_slots[0].record
    action(w, f'equip:{r.id}:main_hand:longbow:1')
    w._start_combat(w.ir.encounter('encounter.dogs'))
    w.game.rng = ScriptedRng([20] + [1] * 20)
    if getattr(w.game, 'deployment_pending', False):
        from models import ConfirmDeploymentAction
        w.apply(ConfirmDeploymentAction())
    assert w.game.active_unit_id == r.id
    unit = w.game.units[r.id]
    unit.hp = 2
    unit.bonus_available = False
    action(w, f'switch:{r.id}:1')
    assert not unit.action_available and not unit.bonus_available
    assert unit.hp == 2 and unit.attack_kind == 'ranged_weapon'
    with pytest.raises(ValueError, match='available Action'):
        action(w, f'switch:{r.id}:0')


def test_shared_supplies_count_and_overflow_is_recoverable():
    w = world()
    r = w.party_slots[0].record
    r.strength = 1
    w._grant_item('item.pry_bar')
    assert w.inventory.get('item.pry_bar',0) == 0
    assert w.equipment_state['sources']['overflow.' + w.location_id]['items']['item.pry_bar'] == 1
    r.strength = 30
    action(w, 'loot:overflow.' + w.location_id + ':*')
    assert w.inventory['item.pry_bar'] == 1
    assert w._cargo_loads()[0][r.id] >= gear.weight(r) + 5


def test_new_adventure_requires_reward_review_and_safe_keys():
    from adventure.rewards import validate_rewards
    w = world()
    validate_rewards(w.ir)
    w.ir.adventure.reward_review = ''
    with pytest.raises(ValueError, match='reward_review'):
        validate_rewards(w.ir)


def test_different_offhand_uses_its_own_damage_profile():
    w = world()
    r = w.party_slots[0].record
    r.carried.extend([ItemStack(id='scimitar',name='Scimitar'), ItemStack(id='dagger',name='Dagger')])
    action(w, f'equip:{r.id}:main_hand:scimitar:1')
    action(w, f'equip:{r.id}:off_hand:dagger:1')
    action(w, f'switch:{r.id}:1')
    unit = w._resource_units()[r.id]
    assert unit.attack_name == 'Scimitar'
    assert unit.offhand_profile['attack_name'] == 'Dagger'
    assert unit.offhand_profile['damage_die'] == 4


def test_shield_melee_set_switches_to_bow_with_correct_ac():
    w = world(record_id='a-hero')
    r = w.party_slots[0].record
    r.carried.extend([ItemStack(id='longsword',name='Longsword'), ItemStack(id='shield',name='Shield')])
    action(w, f'equip:{r.id}:main_hand:longsword:0')
    action(w, f'equip:{r.id}:off_hand:shield:0')
    action(w, f'equip:{r.id}:main_hand:longbow:1')
    w._start_combat(w.ir.encounter('encounter.dogs'))
    # This test owns gear economy, not random Initiative/UUID ordering.
    w.game.rng = ScriptedRng([20] + [1]*100)
    if getattr(w.game, 'deployment_pending', False):
        from models import ConfirmDeploymentAction
        w.apply(ConfirmDeploymentAction())
    unit = w.game.units[r.id]
    armor = unit.armor_class
    action(w, f'switch:{r.id}:1')
    assert unit.armor_class == armor - 2
    assert unit.attack_name == 'Longbow' and not unit.action_available


def test_currency_weight_does_not_change_between_adventure_denominations():
    w = world()
    w.currency = 110  # Mill silver accounting: eleven gold worth.
    before = w._cargo_loads()[0]
    w.ir = load_adventure('hollowbeck')
    w.currency = 11
    assert w._cargo_loads()[0] == before
