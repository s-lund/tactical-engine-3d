"""Grappling / Moving around Other Creatures, rules/SRD_CC_v5.2.pdf; NOTICE."""
import pytest
from models import CastAction, Vec3
from srd.dice import Dice, ScriptedRng
from srd.grapple import apply_grapple, refresh_grapples
from srd.status import attack_flags, sync_status
from test_status_spells import battle


def test_grapple_speed_escape_choice_and_resource_spend():
    game, hero, enemy = battle([20])
    apply_grapple(enemy, hero, game.units.values(), dc=10, free_hands=1)
    game._recompute_reachable(hero)
    assert not game._reachable
    before = hero.movement_remaining
    game.apply(CastAction(unit_id=hero.id, ability_id='escape_grapple_acrobatics'))
    assert 'grappled' not in hero.conditions and not hero.action_available
    assert hero.movement_remaining == before and game._reachable


def test_grapple_sources_break_on_distance_and_incapacitation():
    game, hero, enemy = battle()
    second = enemy.model_copy(deep=True, update={'id':'second', 'position':Vec3(x=8,y=7,z=0)})
    game.units[second.id] = second
    for source in (enemy, second):
        apply_grapple(source, hero, game.units.values(), dc=10, free_hands=1)
    assert attack_flags(hero, enemy, game.units.values())[1]
    enemy.position = Vec3(x=0,y=0,z=0)
    refresh_grapples(game.units.values())
    assert 'grappled' in hero.conditions and len(hero.status_sources) == 1
    game._hurt(second, second.hp, Dice(ScriptedRng([])))
    assert 'grappled' not in hero.conditions


def test_grapple_limits_and_immunity():
    game, hero, enemy = battle()
    enemy.condition_immunities = ['grappled']
    with pytest.raises(ValueError, match='cannot be Grappled'):
        apply_grapple(hero, enemy, game.units.values(), dc=10, free_hands=1)
    enemy.condition_immunities = []
    with pytest.raises(ValueError, match='free hand'):
        apply_grapple(hero, enemy, game.units.values(), dc=10, free_hands=0)
    enemy.size = 'huge'
    with pytest.raises(ValueError, match='too large'):
        apply_grapple(hero, enemy, game.units.values(), dc=10, free_hands=1)


def test_movement_enemy_size_and_incapacitation_exceptions():
    game, hero, enemy = battle()
    tile = (enemy.position.x, enemy.position.y)
    assert tile in game._move_layers(hero)[0]
    enemy.conditions = ['incapacitated']
    blocked, no_stand, hard = game._move_layers(hero)
    assert tile not in blocked and tile in no_stand and tile in hard
    enemy.conditions = []
    enemy.size = 'tiny'
    blocked, no_stand, hard = game._move_layers(hero)
    assert tile not in blocked and tile in no_stand and tile not in hard


def test_condition_immunity_filters_managed_and_legacy_sources():
    game, hero, enemy = battle()
    enemy.condition_immunities = ['poisoned', 'paralyzed']
    enemy.conditions = ['poisoned']
    game._add_status(hero, enemy, 'hold_person', ['paralyzed'])
    sync_status(enemy)
    assert not set(enemy.conditions) & {'poisoned', 'paralyzed', 'incapacitated'}


def test_grapple_action_drag_playback_and_release():
    from models import MoveAction, SettleMoveAction, Vec2
    game,hero,enemy=battle([1]*100)
    hero.free_hands=1
    game.apply(CastAction(unit_id=hero.id,ability_id='grapple',target_id=enemy.id))
    assert 'grappled' in enemy.conditions and not hero.action_available
    game.apply(CastAction(unit_id=hero.id,ability_id='toggle_drag'))
    before=hero.movement_remaining
    state=game.apply(MoveAction(unit_id=hero.id,target=Vec2(x=7,y=8)))
    assert state.playback.companions[enemy.id][-1]==Vec2(x=7,y=7)
    game.apply(SettleMoveAction())
    assert hero.movement_remaining==before-2
    assert enemy.position.y==7 and 'grappled' in enemy.conditions
    game.apply(CastAction(unit_id=hero.id,ability_id='release_grapple',target_id=enemy.id))
    assert 'grappled' not in enemy.conditions


def test_forced_movement_breaks_hold_instead_of_dragging():
    game,hero,enemy=battle()
    apply_grapple(hero,enemy,game.units.values(),dc=12,free_hands=1)
    hero.dragging=True
    game._apply_walk(hero,[(7,7),(7,8),(7,9)],['S','S'],2,forced=True)
    assert enemy.position.y==6 and 'grappled' not in enemy.conditions
