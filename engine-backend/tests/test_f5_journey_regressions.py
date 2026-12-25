"""Failures from normal F5 journeys; controlled regressions are not journey evidence."""
import pytest

from adventure.world import WorldSession


@pytest.mark.parametrize('wiped', [False, True])
def test_kessel_undertow_does_not_survive_encounter_checkpoint(wiped):
    world = WorldSession()
    world.location_id = 'loc.wheel_pit'
    world._start_combat(world.ir.encounter('encounter.kessel'))
    hero = next(u for u in world.game.units.values() if u.controller == 'player')
    hero.conditions.extend(['restrained', 'drowning', 'poisoned'])
    world.game.combat_wiped = wiped
    world._finish_combat()
    for session in (world, WorldSession(snapshot=world.snapshot())):
        recovered = session._resource_units()[hero.id]
        assert 'drowning' not in recovered.conditions
        assert 'restrained' not in recovered.conditions
        assert 'poisoned' in recovered.conditions


def test_undertow_cleanup_preserves_separate_source_owned_restraint():
    world = WorldSession()
    world.location_id = 'loc.wheel_pit'
    world._start_combat(world.ir.encounter('encounter.kessel'))
    hero = next(u for u in world.game.units.values() if u.controller == 'player')
    hero.conditions.extend(['restrained', 'drowning'])
    hero.status_sources.append({'spell': 'test_restraint', 'source': hero.id,
                                'conditions': ['restrained']})
    world._finish_combat()
    recovered = world._resource_units()[hero.id]
    assert 'drowning' not in recovered.conditions
    assert 'restrained' in recovered.conditions


@pytest.mark.parametrize('magical_sleep', [False, True])
def test_authored_healing_recovers_only_zero_hp_unconsciousness(magical_sleep):
    # Dropping to 0 Hit Points / Unconscious, rules/SRD_CC_v5.2.pdf; NOTICE.
    from srd.dying import mark_zero_hp
    world = WorldSession()
    hero = next(iter(world._resource_units().values()))
    hero.hp = 0
    mark_zero_hp(hero)
    hero.death_successes = 2
    if magical_sleep:
        hero.status_sources.append({'spell': 'sleep', 'source': 'other',
                                    'conditions': ['unconscious']})
    world.party_hp[hero.id] = (3, hero.hp_max)
    for session in (world, WorldSession(snapshot=world.snapshot())):
        recovered = session._resource_units()[hero.id]
        assert recovered.hp == 3
        assert not any(s['spell'] == 'zero_hp' for s in recovered.status_sources)
        assert ('unconscious' in recovered.conditions) == magical_sleep
        assert 'downed' not in recovered.conditions
        assert recovered.death_successes == 0


def test_dropped_weapon_keeps_retrieval_requirement_without_old_arena_tile():
    from adventure.resources import arena_copy, durable_copy
    from models import Vec2
    world = WorldSession()
    hero = next(iter(world._resource_units().values()))
    hero.dropped_weapon = True
    hero.dropped_weapon_at = Vec2(x=4, y=4)
    saved = durable_copy(hero)
    assert saved.dropped_weapon and saved.dropped_weapon_at is None
    placed = arena_copy(hero, hero)
    assert placed.dropped_weapon and placed.dropped_weapon_at is None
    assert hero.dropped_weapon_at == Vec2(x=4, y=4)


def test_effect_ids_distinguish_vex_targets_from_the_same_attacker():
    from srd.effects import collect_unit_effects
    hero = next(iter(WorldSession()._resource_units().values()))
    hero.mastery_marks = [
        {'kind': 'vex', 'source': hero.id, 'target': target}
        for target in ('first_enemy', 'second_enemy')
    ]
    effects = collect_unit_effects(hero, [hero])
    ids = [effect.id for effect in effects]
    assert len(ids) == len(set(ids))
