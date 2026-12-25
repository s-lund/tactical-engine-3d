"""Fog Cloud / Entangle, rules/SRD_CC_v5.2.pdf; attribution: NOTICE."""
import pytest
from models import CastAction, ArmAction, SettleCombatAction, Vec2, Vec3, Unit
from srd.abilities import get_ability
from srd.hide import observer_can_see
from srd.dice import ScriptedRng
from test_status_spells import battle


def area(game, hero, spell, aim, slot=1):
    game.apply(CastAction(unit_id=hero.id, ability_id=spell, target=Vec2(x=aim[0],y=aim[1]), slot_level=slot))
    state = game.apply(CastAction(unit_id=hero.id, ability_id=spell, confirm=True))
    if state.playback:
        game.apply(SettleCombatAction())
    return game.to_state()


def test_empty_fog_preview_cancel_and_upcast_match_actual_area():
    game, hero, enemy = battle()
    preview = game.apply(CastAction(unit_id=hero.id, ability_id='fog_cloud', target=Vec2(x=1,y=1), slot_level=2))
    assert not hero.area_effects and hero.action_available and hero.spell_slots_2 == 10
    cells = {(t.x,t.y) for t in preview.ability_tiles}
    # Level-2 Fog Cloud has Euclidean radius 8 squares (40 ft): cardinals (9,1)/(1,9)
    # and interior diagonal (6,6) are inside; square corner (9,9) at ~11.31 sq is out.
    assert (9,1) in cells and (1,9) in cells and (6,6) in cells
    assert (9,9) not in cells and (10,10) not in cells
    game.apply(ArmAction(unit_id=hero.id))
    assert hero.action_available and not hero.area_effects
    state = area(game, hero, 'fog_cloud', (1,1),2)
    assert {(t.x,t.y) for t in state.areas[0].tiles} == cells
    assert hero.spell_slots_2 == 9 and not hero.action_available


def test_entangle_initial_save_caster_exemption_escape_and_entry():
    game, hero, enemy = battle([1])
    state = area(game, hero, 'entangle',(6,5))
    assert 'restrained' in enemy.conditions and 'restrained' not in hero.conditions
    assert len(state.areas[0].tiles) == 16
    assert (8,8) in game._move_layers(hero)[2]
    entrant = enemy.model_copy(deep=True, update={'id':'entrant','conditions':[], 'status_sources':[], 'managed_conditions':[], 'position':Vec3(x=8,y=8,z=0)})
    game.units[entrant.id] = entrant
    game.to_state()
    assert 'restrained' not in entrant.conditions
    enemy.controller = 'player'
    game.selected_unit_id = enemy.id
    game.rng = ScriptedRng([20])
    game.apply(CastAction(unit_id=enemy.id, ability_id='escape_entangle'))
    assert 'restrained' not in enemy.conditions and hero.area_effects


def test_fog_visibility_and_concentration_cleanup():
    game, hero, enemy = battle()
    area(game, hero, 'fog_cloud',(7,6))
    assert not observer_can_see(hero, enemy, game.units.values())
    assert next(u for u in game.to_state().units if u.id == enemy.id).concealed
    hero.senses = ['truesight']
    assert not observer_can_see(hero, enemy, game.units.values())
    hero.senses = ['blindsight']
    assert observer_can_see(hero, enemy, game.units.values())
    hero.senses = []
    game._end_concentration(hero.id)
    assert not game.to_state().areas and observer_can_see(hero, enemy, game.units.values())


def test_overlapping_sources_persist_independently_and_copy_roundtrip():
    game, hero, enemy = battle()
    area(game, hero, 'fog_cloud',(7,6))
    other = hero.model_copy(deep=True, update={'id':'other','position':Vec3(x=6,y=7,z=0)})
    other.area_effects[0].id = 'other-area'
    other.area_effects[0].source_id = other.id
    game.units[other.id] = Unit.model_validate(other.model_dump())
    assert len(game.to_state().areas) == 2
    game._end_concentration(hero.id)
    assert len(game.to_state().areas) == 1 and not observer_can_see(hero, enemy, game.units.values())
    game.disperse_fog({(7,6)})
    assert not game.to_state().areas


def test_entangle_immunity_does_not_cancel_useful_terrain():
    game, hero, enemy = battle([])
    enemy.condition_immunities = ['restrained']
    state = area(game,hero,'entangle',(6,5))
    assert 'restrained' not in enemy.conditions and state.areas


@pytest.mark.parametrize('kit,spell', [('wizard','fog_cloud'),('druid','entangle'),('ranger','entangle')])
def test_new_areas_are_available_through_normal_spell_selection(kit, spell):
    from srd.spell_access import eligible
    assert spell in eligible(kit,1) and get_ability(spell).disabled_reason is None
