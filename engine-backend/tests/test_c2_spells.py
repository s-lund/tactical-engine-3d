"""Named Spell Descriptions, rules/SRD_CC_v5.2.pdf; attribution: NOTICE."""
import pytest
from tests.test_status_spells import battle
from models import CastAction, Vec2
from srd.dice import ScriptedRng, Dice
from srd.status import charmed_by, attack_flags
from srd.hide import observer_can_see


def cast(game, caster, spell, creature=None, **kwargs):
    return game.apply(CastAction(unit_id=caster.id, ability_id=spell,
        target_id=creature.id if creature else None, **kwargs))


@pytest.mark.parametrize('spell,aim,damage', [
    ('burning_hands', (7, 5), 3), ('thunderwave', (6, 4), 2), ('shatter', (7, 4), 3)])
def test_area_preview_cancel_and_damage(spell, aim, damage):
    game, caster, target = battle()
    before = caster.spell_slots_1, caster.spell_slots_2, target.hp
    state = cast(game, caster, spell, target=Vec2(x=aim[0], y=aim[1]))
    assert state.ability_tiles and caster.action_available
    assert (caster.spell_slots_1, caster.spell_slots_2, target.hp) == before
    cast(game, caster, spell, confirm=True)
    assert target.hp == before[2] - damage
    assert not caster.action_available


def test_area_cannot_exclude_ally_or_mutate_resources_on_invalid_confirm():
    game, caster, target = battle()
    target.controller = 'player'
    cast(game, caster, 'burning_hands', target=Vec2(x=7, y=5))
    with pytest.raises(ValueError, match='cannot be excluded'):
        cast(game, caster, 'burning_hands', confirm=True, target_ids=[])
    assert caster.action_available and caster.spell_slots_1 == 10
    cast(game, caster, 'burning_hands', confirm=True)
    assert target.hp == 97


def test_thunderwave_pushes_until_obstacle_without_spending_target_movement():
    game, caster, target = battle()
    from models import Unit, Vec3
    game.units['wall'] = Unit(id='wall', name='Wall', kind='huge_boulder',
        controller='scenery', position=Vec3(x=7, y=4))
    before = target.movement_remaining
    cast(game, caster, 'thunderwave', target=Vec2(x=6, y=4), confirm=True)
    assert (target.position.x, target.position.y) == (7, 5)
    assert target.movement_remaining == before


def test_faerie_fire_follows_target_and_suppresses_without_ending_invisibility():
    game, caster, target = battle()
    game._add_status(target, target, 'invisibility', ['invisible'], concentration=True)
    assert not observer_can_see(caster, target, game.units.values())
    cast(game, caster, 'faerie_fire', target=Vec2(x=6, y=3), confirm=True)
    target.position.x = 10
    assert 'invisible' in target.conditions
    assert observer_can_see(caster, target, game.units.values())
    assert attack_flags(caster, target, game.units.values())[0]
    game._end_concentration(caster.id)
    assert not observer_can_see(caster, target, game.units.values())


def test_animal_friendship_type_duration_immunity_and_allied_damage():
    game, caster, target = battle()
    with pytest.raises(ValueError):
        cast(game, caster, 'animal_friendship', target)
    assert caster.action_available
    target.creature_type = 'beast'
    cast(game, caster, 'animal_friendship', target)
    assert charmed_by(target, caster)
    assert target.status_sources[-1]['rounds'] == 14400
    game._status_tick('player')
    assert target.status_sources[-1]['rounds'] == 14399
    game._hurt(target, 1, Dice(ScriptedRng([10])), source=caster)
    assert not charmed_by(target, caster)


@pytest.mark.parametrize('spell,condition', [('ray_of_frost', 'frost_slow'), ('chill_touch', 'healing_blocked'), ('ray_of_sickness', 'poisoned')])
def test_attack_riders_expire_on_exact_source_turn_boundary(spell, condition):
    game, caster, target = battle([15]*2 + [1]*100 if spell != 'chill_touch' else [15] + [1]*100)
    cast(game, caster, spell, target)
    assert condition in target.conditions
    game._status_tick('ai', end=True)
    assert condition in target.conditions
    if spell != 'ray_of_frost':
        game._status_tick('player', end=True)
        assert condition in target.conditions
        game._status_tick('player', end=True)
    else:
        game._status_tick('player')
    assert condition not in target.conditions


def test_acid_splash_is_a_cantrip_and_success_without_potent_does_no_damage():
    game, caster, target = battle([1, 20]*50)
    caster.intelligence = 3
    before = target.hp
    cast(game, caster, 'acid_splash', target=Vec2(x=7, y=5), confirm=True)
    assert target.hp == before
    assert caster.spell_slots_1 == caster.spell_slots_2 == 10


def test_false_life_upcast_does_not_stack():
    game, caster, target = battle()
    caster.temp_hp = 8
    cast(game, caster, 'false_life', slot_level=2, confirm=True)
    assert caster.temp_hp == 11
    assert caster.spell_slots_2 == 9


@pytest.mark.parametrize('spell,property_name', [('burning_hands', 'object_flammable'),
    ('thunderwave', 'object_unsecured'), ('faerie_fire', None), ('shatter', 'object_damageable')])
def test_authored_objects_are_affected_without_creatures(spell, property_name):
    game, caster, target = battle()
    target.controller = 'scenery'
    target.cover_degree = 'none'
    if property_name:
        setattr(target, property_name, True)
    aim = Vec2(x=6,y=4) if spell=='thunderwave' else Vec2(x=7,y=5)
    cast(game, caster, spell, target=aim, confirm=True)
    if spell == 'burning_hands':
        assert target.object_burning
    elif spell == 'thunderwave':
        assert target.position.y==4 and game.environment_events==['thunderwave_noise']
    elif spell == 'faerie_fire':
        assert 'faerie_fire' in target.conditions
        assert any(e.id=='faerie_fire' for e in game.to_state().units[-1].effects)
    else:
        assert target.hp==97


def test_animal_friendship_lifetime_survives_source_removal_and_world_save():
    from adventure.world import WorldSession
    game, caster, target = battle()
    target.creature_type = 'beast'
    cast(game, caster, 'animal_friendship', target)
    del game.units[caster.id]
    game._status_tick('ai', unit_id=target.id)
    assert target.status_sources[0]['rounds']==14399
    game.arena_encounter_id = 'encounter.test'
    world = WorldSession()
    world.game = game
    world._sync_party_hp()
    key = 'encounter.test:enemy'
    assert world.creature_spell_effects[key][0]['rounds']==14399
    restored = WorldSession(snapshot=world.snapshot())
    restored._elapse(100)
    assert restored.creature_spell_effects[key][0]['rounds']==14299
    restored._elapse(14299)
    assert key not in restored.creature_spell_effects
    del game.units[target.id]
    game.units[caster.id] = caster
    world._sync_party_hp()
    assert key not in world.creature_spell_effects


def test_protection_is_source_typed_and_does_not_remove_existing_charm():
    from srd.status import protected_condition, active_sources
    from srd.saves import resolve_save
    game,caster,target=battle()
    game._add_status(target,caster,'charm_person',['charmed'],rounds=10)
    cast(game,caster,'protection_from_evil_and_good',caster)
    assert charmed_by(caster,target)
    target.creature_type='undead'
    assert protected_condition(caster,target,'charmed')
    assert attack_flags(target,caster,game.units.values())[1]
    save=resolve_save(Dice(ScriptedRng([1,20])),target=caster,source=target,
        score=10,dc=15,ability='WIS',condition='charmed')
    assert save.advantage and save.success
    game._add_status(target,caster,'animal_friendship',['charmed'],rounds=10)
    assert not any(e['spell']=='animal_friendship' for e in active_sources(caster))
    target.creature_type='humanoid'
    assert not protected_condition(caster,target,'frightened')
    game._end_concentration(caster.id)
    assert 'protection_from_evil_and_good' not in caster.conditions
