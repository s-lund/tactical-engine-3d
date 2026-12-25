"""Declared diagnostic Fly registrations on actual Game/party Units.

Fly p133, Concentration p179, Flying p182, Hover p183, Combining Spell Effects
p106, Speed p188, rules/SRD_CC_v5.2.pdf; NOTICE. No casting/admission claim.
"""
from copy import deepcopy
from types import SimpleNamespace

import pytest
from pydantic import ValidationError

from game_botanical_flight_sources import FlyRegistration, checked_fly_source
from test_bm29a_arena import active, build


def actual():
    host, state = active(gallery=True)
    game = build(host, state)
    return game, game.units['sorcerer'], game.units['fighter']


def register(caster, target, *, slot=3, initial=100, remaining=99):
    caster.concentrating_ability = 'fly'
    caster.concentration_target_ids = [target.id]
    caster.concentration_rounds_left = remaining
    row = dict(spell='fly', source=caster.id, side=caster.controller,
        conditions=[], concentration=True, slot=slot, rounds=initial, dc=13,
        metamagic={})
    # A declared replacement removes that caster's predecessor row; retaining
    # its initial100 with a new200 clock would be genuine inconsistent data.
    target.status_sources = [effect for effect in target.status_sources
        if not (effect.get('spell') == 'fly' and effect.get('source') == caster.id)]
    target.status_sources.append(row)
    return row


def query_without_effects(game, target):
    before, rng = deepcopy(game.units), game.rng.getstate()
    try:
        return checked_fly_source(game, target)
    finally:
        assert game.units == before and game.rng.getstate() == rng


def test_real_party_source_projects_actual_clock_and_fixed_benefit():
    game, caster, target = actual()
    row = register(caster, target, remaining=73)
    source = query_without_effects(game, target)
    assert source.source_key == ('fly', caster.id)
    assert source.target_id == target.id and source.rounds_remaining == 73
    assert source.base_fly_speed_feet == source.effective_fly_speed_feet == 60
    assert source.hover is True and row['rounds'] == 100
    with pytest.raises(ValidationError):
        source.slot = 4
    assert 'fly' not in target.conditions


@pytest.mark.parametrize('key', ['spell', 'source', 'side', 'conditions',
    'concentration', 'slot', 'rounds', 'dc', 'metamagic'])
def test_closed_registration_requires_every_key(key):
    game, caster, target = actual()
    row = register(caster, target)
    del row[key]
    # Missing identity cannot be identified as a Fly row by the query; the
    # declared actual emitter still must pass this closed model.
    with pytest.raises(ValidationError):
        FlyRegistration.model_validate(row)
    if key != 'spell':
        with pytest.raises(ValueError, match='invalid_registration'):
            query_without_effects(game, target)


@pytest.mark.parametrize('key,value', [
    ('slot', True), ('slot', 2), ('slot', 10), ('slot', 99), ('slot', 3.0),
    ('rounds', True), ('rounds', 0), ('rounds', 201), ('dc', True),
    ('concentration', 1), ('concentration', False), ('conditions', ['flying']),
    ('side', 'enemy'), ('source', ''), ('hover', True), ('base_fly_speed_feet', 99),
])
def test_invalid_or_extra_source_data_refuses_without_effects(key, value):
    game, caster, target = actual()
    register(caster, target)[key] = value
    with pytest.raises(ValueError, match='invalid_registration'):
        query_without_effects(game, target)


@pytest.mark.parametrize('change', ['missing', 'dead', 'zero_hp', 'incapacitated',
    'expired', 'other_spell', 'wrong_target', 'wrong_side'])
def test_ended_or_inapplicable_provider_returns_no_source(change):
    game, caster, target = actual()
    register(caster, target)
    if change == 'missing':
        del game.units[caster.id]
    elif change == 'dead':
        caster.dead = True
    elif change == 'zero_hp':
        caster.hp = 0
    elif change == 'incapacitated':
        caster.conditions.append('incapacitated')
    elif change == 'expired':
        caster.concentration_rounds_left = 0
    elif change == 'other_spell':
        caster.concentrating_ability = 'fear'
    elif change == 'wrong_target':
        caster.concentration_target_ids = []
    elif change == 'wrong_side':
        target.status_sources[-1]['side'] = 'ai'
    assert query_without_effects(game, target) is None


def test_strongest_latest_selection_filters_ended_high_source_first():
    game, first, target = actual()
    second = game.units['cleric']
    register(first, target, slot=4)
    register(second, target, slot=3, remaining=87)
    assert query_without_effects(game, target).caster_id == first.id
    first.conditions.append('incapacitated')
    assert query_without_effects(game, target).caster_id == second.id
    first.conditions = []
    register(second, target, slot=4, initial=200, remaining=199)
    source = query_without_effects(game, target)
    assert source.caster_id == second.id and source.rounds_remaining == 199


def test_corrupt_live_clock_refuses_even_with_valid_other_provider():
    game, caster, target = actual()
    register(caster, target, remaining=101)
    register(game.units['cleric'], target)
    with pytest.raises(ValueError, match='corrupt_live_clock'):
        query_without_effects(game, target)


@pytest.mark.parametrize('clock', [True, False, 1.5, '10'])
def test_nonstrict_live_clock_is_not_silently_treated_as_expired(clock):
    game, caster, target = actual()
    register(caster, target)
    caster.concentration_rounds_left = clock
    with pytest.raises(ValueError, match='corrupt_live_clock'):
        query_without_effects(game, target)


def test_unrelated_legacy_status_does_not_become_flight_permission():
    game, _, target = actual()
    target.status_sources.append({'spell': 'legacy_diagnostic', 'other': 1})
    assert query_without_effects(game, target) is None


@pytest.mark.parametrize('condition', ['grappled', 'restrained', 'unconscious',
    'paralyzed', 'stunned', 'petrified'])
def test_actual_zero_speed_preserves_other_casters_hover(condition):
    game, caster, target = actual()
    register(caster, target)
    target.conditions.append(condition)
    source = query_without_effects(game, target)
    assert source.hover and source.effective_fly_speed_feet == 0


def test_speed_benefit_ignores_ground_capacity_spending_and_duplicate_slow():
    game, caster, target = actual()
    register(caster, target)
    target.movement_max, target.movement_remaining = 6, 0
    target.conditions.extend(['prone', 'incapacitated', 'frost_slow'])
    target.mastery_marks.extend([{'kind': 'slow', 'source': 'a'},
                                 {'kind': 'slow', 'source': 'b'}])
    source = query_without_effects(game, target)
    assert source.hover and source.effective_fly_speed_feet == 40
    target.aim_speed_locked = True
    assert query_without_effects(game, target).effective_fly_speed_feet == 0
    target.dead = True
    assert query_without_effects(game, target) is None


def test_fake_game_or_stale_actual_target_cannot_project_source():
    game, caster, target = actual()
    register(caster, target)
    with pytest.raises(ValueError, match='actual_game'):
        checked_fly_source(SimpleNamespace(units=game.units), target)
    with pytest.raises(ValueError, match='actual_target'):
        query_without_effects(game, target.model_copy(deep=True))


def test_caster_alias_cannot_rewrite_the_actual_source_identity():
    game, caster, target = actual()
    register(caster, target)
    caster.id = 'different.caster'
    game.units[caster.id] = caster
    with pytest.raises(ValueError, match='actual_caster'):
        query_without_effects(game, target)
