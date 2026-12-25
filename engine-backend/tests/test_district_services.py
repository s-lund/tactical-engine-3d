"""Transaction service ownership tests; reused SRD 5.2 resolvers, see NOTICE."""
import random

import pytest

import gear
from adventure.candidate import Candidate
from adventure.district_state import Cache, Party, Source, State
from adventure.district_services import (
    arcane_rest, collect_cache, collect_salvage, elapse, eligible, equip_gear, finish_rest, has_light,
    inspect_cache, leave_source, light_control, rest, source_load,
    spend_rest_die, take_source, transfer_gear, transfer_source,
)
from models import CharacterDraft, ItemStack
from srd.character import finalize_character, unit_from_character
from srd.dice import ScriptedRng
from test_candidate import entity, package


def setup():
    data = package()
    data['caches'] = [entity('cache', location='room', perception_dc=12,
        policy='first_lit_inspection_each_living_member_no_retry',
        gear_pool=['studded_leather', 'shortbow', 'thieves_tools'],
        selection='one_missing_usable_or_none_frozen_on_discovery', reward_note='Test')]
    ir = Candidate.model_validate(data)
    records = {key: finalize_character(CharacterDraft(name=key, species_id='human',
        background_id='soldier', class_id='fighter'), character_id=key) for key in ('a', 'b')}
    for record in records.values():
        record.tools.append('thieves_tools')
    units = {key: unit_from_character(record, (0, 0), 'S', key) for key, record in records.items()}
    state = State(instance_id='test', package_id=ir.id, location='room',
        party=Party(records=records, units=units), quests={}, flags={}, encounters={},
        actor_outcomes={}, sources={'bundle_source': Source(status='available')}, caches={'cache': Cache()})
    return state, ir


def light(state, fuel=10):
    record = state.party.records['a']
    record.carried.append(ItemStack(id='torch', name='Torch'))
    gear.normalize(record)
    record.equipped.weapon_sets[0].main_hand = 'torch'
    record.equipped.weapon_sets[0].off_hand = None
    record.light_state = {'lit': 'torch', 'fuel': {'torch': fuel}}


def test_light_query_is_pure_and_rejects_ineligible_or_short_fuel():
    state, _ = setup()
    light(state)
    before = state.model_dump()
    assert has_light(state, 10)
    assert not has_light(state, 11)
    assert state.model_dump() == before
    state.party.units['a'].conditions.append('stunned')
    assert not has_light(state, 1)
    state.party.units['a'].conditions = ['blinded']
    assert eligible(state, 'a') and not eligible(state, 'a', visual=True)
    assert has_light(state, 1)


def test_elapsed_fuel_and_timed_effects_share_one_clock_without_resource_refill():
    state, _ = setup()
    light(state, 10)
    unit = state.party.units['a']
    unit.conditions.append('poisoned')
    unit.timed_conditions['poisoned'] = 3
    unit.hp -= 1
    old_hp = unit.hp
    elapse(state, 10, random.Random(1))
    assert state.elapsed_rounds == 10 and unit.hp == old_hp
    assert 'poisoned' not in unit.conditions and not unit.timed_conditions
    assert not has_light(state, 0)
    record = state.party.records['a']
    assert not any(item.id == 'torch' for item in record.carried)
    assert record.equipped.weapon_sets[0].main_hand is None


def test_capacity_failure_leaves_source_intact_transfer_and_leave_preserve_identity():
    state, ir = setup()
    for record in state.party.records.values():
        record.strength = 1
    before = state.model_dump()
    with pytest.raises(ValueError, match='capacity'):
        take_source(state, ir, 'bundle_source')
    assert state.model_dump() == before
    for record in state.party.records.values():
        record.strength = 20
    load = source_load(state, ir, 'a')
    take_source(state, ir, 'bundle_source', 'a')
    assert source_load(state, ir, 'a') == load + 5
    with pytest.raises(ValueError):
        take_source(state, ir, 'bundle_source')
    transfer_source(state, ir, 'bundle_source', 'b')
    assert source_load(state, ir, 'a') == load
    state.location = 'hub'
    leave_source(state, ir, 'bundle_source')
    assert state.sources['bundle_source'] == Source(status='available')
    with pytest.raises(ValueError):
        take_source(state, ir, 'bundle_source')
    state.location = 'room'
    take_source(state, ir, 'bundle_source')
    assert len(state.sources) == 1


def test_cache_needs_lit_inspection_rolls_once_and_freezes_optional_loot():
    state, ir = setup()
    rng = ScriptedRng([20, 1])
    with pytest.raises(ValueError, match='light'):
        inspect_cache(state, ir, 'cache', rng)
    assert not state.caches['cache'].attempted
    light(state)
    inspect_cache(state, ir, 'cache', rng)
    cache = state.caches['cache']
    assert cache.revealed and [r.d20 for r in cache.rolls] == [20, 1]
    assert cache.item is not None
    selected = cache.item
    state.party.records['a'].equipped.weapon = 'shortbow'
    with pytest.raises(ValueError):
        inspect_cache(state, ir, 'cache', rng)
    assert cache.item == selected
    for record in state.party.records.values():
        record.strength = 1
    before = state.model_dump()
    with pytest.raises(ValueError, match='capacity'):
        collect_cache(state, ir, 'cache')
    assert state.model_dump() == before
    state.party.records['b'].strength = 20
    count = sum(item.qty for item in state.party.records['b'].carried if item.id == selected)
    collect_cache(state, ir, 'cache', 'b')
    assert cache.collected
    assert sum(item.qty for item in state.party.records['b'].carried if item.id == selected) == count + 1
    with pytest.raises(ValueError):
        collect_cache(state, ir, 'cache', 'b')


def test_failed_cache_and_blinded_member_do_not_get_retry_or_free_roll():
    state, ir = setup()
    light(state)
    state.party.units['b'].conditions.append('blinded')
    inspect_cache(state, ir, 'cache', ScriptedRng([1]))
    assert len(state.caches['cache'].rolls) == 1
    assert state.caches['cache'].attempted and not state.caches['cache'].revealed
    state.party.units['b'].conditions.clear()
    with pytest.raises(ValueError):
        inspect_cache(state, ir, 'cache', ScriptedRng([20, 20]))


def test_no_useful_cache_item_produces_no_filler():
    state, ir = setup()
    light(state)
    for record in state.party.records.values():
        for item in ir.caches[0].gear_pool:
            record.carried.append(ItemStack(id=item, name=gear.name(item)))
    inspect_cache(state, ir, 'cache', ScriptedRng([20, 20]))
    assert state.caches['cache'].revealed and state.caches['cache'].item is None
    with pytest.raises(ValueError):
        collect_cache(state, ir, 'cache')


def test_combat_elapsed_touches_owned_fuel_and_clock_without_ticking_units():
    state, _ = setup()
    light(state, 1)
    state.mode = 'combat'
    unit = state.party.units['a']
    unit.hp = 0
    unit.conditions = ['poisoned']
    unit.timed_conditions = {'poisoned': 3}
    before = {key: unit.model_dump() for key, unit in state.party.units.items()}
    elapse(state, 1, combat=True)
    assert state.elapsed_rounds == 1 and state.mode == 'combat'
    assert {key: unit.model_dump() for key, unit in state.party.units.items()} == before
    assert 'lit' not in state.party.records['a'].light_state


def test_light_control_consumes_owned_supplies_at_authored_fire_once():
    state, ir = setup()
    record = state.party.records['a']
    from srd.carried_light import PACK_LIGHTS
    pack = next(item.id for item in record.carried if 'torch' in PACK_LIGHTS.get(item.id, {}))
    light_control(state, ir, 'unpack', 'a', pack, random.Random(1))
    assert state.elapsed_rounds == 1
    record.carried = [item for item in record.carried if item.id != 'tinderbox']
    equip_gear(state, ir, 'a', 'main_hand', None)
    equip_gear(state, ir, 'a', 'off_hand', 'torch')
    before = state.model_dump()
    with pytest.raises(ValueError, match='Tinderbox'):
        light_control(state, ir, 'ignite', 'a', 'torch', random.Random(1))
    assert state.model_dump() == before
    next(loc for loc in ir.locations if loc.id == state.location).kindling_fire = True
    light_control(state, ir, 'ignite', 'a', 'torch', random.Random(1))
    assert state.elapsed_rounds == 2 and has_light(state, 599)
    with pytest.raises(ValueError):
        light_control(state, ir, 'ignite', 'a', 'torch', random.Random(1))
    light_control(state, ir, 'snuff', 'a', 'torch', random.Random(1))
    assert state.elapsed_rounds == 3 and not has_light(state, 0)
    assert record.light_state['fuel']['torch'] == 599


def rest_profile(state, ir, cost=0):
    from adventure.candidate import Rest
    next(loc for loc in ir.locations if loc.id == state.location).rest = Rest(
        profile='existing_srd52_hub_rest', short_rest=True, long_rest_gp=cost)
    state.party.currency_gp = sum(record.gold_gp for record in state.party.records.values())


def test_hub_short_rest_spends_time_without_hp_refill_then_individual_die():
    state, ir = setup()
    rest_profile(state, ir)
    unit = state.party.units['a']
    unit.hp = 1
    unit.feature_uses['second_wind'] = 0
    original_money = state.party.currency_gp
    rest(state, ir, 'short', random.Random(1))
    assert state.elapsed_rounds == 600 and unit.hp == 1
    assert unit.feature_uses['second_wind'] == 1
    assert state.party.currency_gp == original_money
    spent = spend_rest_die(state, 'a', ScriptedRng([4]))
    assert unit.hp == 1 + spent and unit.hit_dice_spent == 1
    finish_rest(state)
    with pytest.raises(ValueError, match='not_resting'):
        spend_rest_die(state, 'a', ScriptedRng([4]))


def test_long_rest_fee_cooldown_no_resurrection_and_no_ongoing_damage_bypass():
    state, ir = setup()
    rest_profile(state, ir, 1)
    unit = state.party.units['a']
    unit.hp = 1
    unit.hit_dice_spent = 1
    unit.feature_uses['second_wind'] = 0
    dead = state.party.units['b']
    dead.hp = 0
    dead.dead = True
    unit.conditions.append('acid_arrow')
    before = state.model_dump()
    with pytest.raises(ValueError, match='ongoing_damage'):
        rest(state, ir, 'long', random.Random(1))
    assert state.model_dump() == before
    unit.conditions.remove('acid_arrow')
    money = state.party.currency_gp
    rest(state, ir, 'long', random.Random(1))
    assert state.elapsed_rounds == 4800 and state.last_rest_round == 4800
    assert unit.hp == unit.hp_max and unit.hit_dice_spent == 0
    assert unit.feature_uses['second_wind'] == 2
    assert state.party.currency_gp == money - 1 == sum(r.gold_gp for r in state.party.records.values())
    assert dead.hp == 0 and dead.dead
    rest(state, ir, 'long', random.Random(1))
    assert state.elapsed_rounds == 4800 + 24 * 600


def test_unaffordable_rest_rejects_without_time_or_resource_changes():
    state, ir = setup()
    rest_profile(state, ir, 1)
    for record in state.party.records.values():
        record.gold_gp = 0
    state.party.currency_gp = 0
    before = state.model_dump()
    with pytest.raises(ValueError, match='currency'):
        rest(state, ir, 'long', random.Random(1))
    assert state.model_dump() == before
    rest_profile(state, ir, 0)
    rest(state, ir, 'long', random.Random(1))
    assert state.elapsed_rounds == 4800


def test_arcane_rest_once_per_long_rest_and_preparation_window():
    state, ir = setup()
    record = finalize_character(CharacterDraft(name='Wizard', species_id='human',
        background_id='sage', class_id='wizard'), character_id='a')
    state.party.records['a'] = record
    unit = unit_from_character(record, (0, 0), 'S', 'a')
    state.party.units['a'] = unit
    rest_profile(state, ir)
    unit.spell_slots_1 = 0
    rest(state, ir, 'short', random.Random(1))
    assert unit.spell_slots_1 == 0
    arcane_rest(state, 'a', 1, 0)
    assert unit.spell_slots_1 == 1
    with pytest.raises(ValueError):
        arcane_rest(state, 'a', 1, 0)
    finish_rest(state)
    rest(state, ir, 'long', random.Random(1))
    assert unit.spell_rest_pending and not unit.feature_uses.get('arcane_recovery_used')


def test_nonrandom_timed_expiry_and_rest_do_not_consume_campaign_rng():
    state, ir = setup()
    unit = state.party.units['a']
    unit.conditions.append('poisoned')
    unit.timed_conditions['poisoned'] = 1
    unit.hp = 1
    rng = random.Random(29)
    before = rng.getstate()
    elapse(state, 1, rng)
    assert rng.getstate() == before
    assert state.party.records['a'].hp == 1
    rest_profile(state, ir)
    rest(state, ir, 'long', rng)
    assert rng.getstate() == before
    assert state.party.records['a'].hp == unit.hp == unit.hp_max


def test_gear_transfer_capacity_counts_bundle_and_forbids_loaded_light():
    state, ir = setup()
    record = state.party.records['a']
    record.carried.append(ItemStack(id='oil', name='Oil'))
    recipient = state.party.records['b']
    recipient.strength = 20
    ir.items[0].weight_lb = gear.capacity(recipient) - gear.weight(recipient) - 0.5
    take_source(state, ir, 'bundle_source', 'b')
    before = state.model_dump()
    with pytest.raises(ValueError, match='cannot carry'):
        transfer_gear(state, ir, 'a', 'b', 'oil')
    assert state.model_dump() == before
    leave_source(state, ir, 'bundle_source')
    count = sum(item.qty for item in recipient.carried if item.id == 'oil')
    transfer_gear(state, ir, 'a', 'b', 'oil')
    assert sum(item.qty for item in recipient.carried if item.id == 'oil') == count + 1
    light(state)
    before = state.model_dump()
    with pytest.raises(ValueError, match='loaded light'):
        transfer_gear(state, ir, 'a', 'b', 'torch')
    assert state.model_dump() == before
    with pytest.raises(ValueError, match='Extinguish'):
        equip_gear(state, ir, 'a', 'main_hand', None)
    assert state.model_dump() == before


def test_equipped_cache_armor_uses_owned_gear_and_preserves_spent_resources():
    state, ir = setup()
    record = state.party.records['a']
    record.carried.append(ItemStack(id='leather', name='Leather'))
    equip_gear(state, ir, 'a', 'armor', 'leather')
    light(state)
    inspect_cache(state, ir, 'cache', ScriptedRng([20, 20]))
    assert state.caches['cache'].item == 'studded_leather'
    collect_cache(state, ir, 'cache', 'a')
    unit = state.party.units['a']
    unit.hp = 1
    before_ac = unit.armor_class
    equip_gear(state, ir, 'a', 'armor', 'studded_leather')
    assert unit.hp == 1 and unit.armor_class == before_ac + 1


def test_salvage_requires_resolved_local_combat_and_remains_on_overflow():
    from test_candidate import add_encounter
    state, _ = setup()
    data = package()
    add_encounter(data)
    ir = Candidate.model_validate(data)
    state.salvage['encounter'] = {'shortsword': 1}
    state.encounters['encounter'] = 'peaceful'
    with pytest.raises(ValueError, match='unavailable'):
        collect_salvage(state, ir, 'encounter', 'shortsword')
    state.encounters['encounter'] = 'combat'
    state.location = 'hub'
    with pytest.raises(ValueError, match='unavailable'):
        collect_salvage(state, ir, 'encounter', 'shortsword')
    state.location = 'room'
    for record in state.party.records.values():
        record.strength = 1
    before = state.model_dump()
    with pytest.raises(ValueError, match='capacity'):
        collect_salvage(state, ir, 'encounter', 'shortsword')
    assert state.model_dump() == before
    record = state.party.records['a']
    record.strength = 20
    count = sum(item.qty for item in record.carried if item.id == 'shortsword')
    collect_salvage(state, ir, 'encounter', 'shortsword', 'a')
    assert state.salvage['encounter']['shortsword'] == 0
    assert sum(item.qty for item in record.carried if item.id == 'shortsword') == count + 1
    with pytest.raises(ValueError, match='unavailable'):
        collect_salvage(state, ir, 'encounter', 'shortsword', 'a')
