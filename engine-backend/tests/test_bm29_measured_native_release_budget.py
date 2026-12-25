"""Real Web release retains paid movement, without starting a fresh turn.

Giant Spider, Restrained, Speed and Fly, rules/SRD_CC_v5.2.pdf; see NOTICE.
These diagnostic level-five encounters are not earned-player acceptance.
"""
import pytest

from srd.dice import Dice
from test_native_measured_composed import drain, genuine_ai_web, paid_airborne


@pytest.mark.parametrize('height', [5, 10, 15])
def test_destroying_actual_native_web_restores_only_unspent_flight(height):
    game, state, caster, target = paid_airborne(height=height)
    ledger = game._measured_ledger(target)
    spent = ledger.spent
    assert spent == height / 5
    key = genuine_ai_web(game, target)
    drain(game)
    game.to_state()
    assert 'restrained' in target.conditions and target.movement_remaining == 0
    assert ledger.spent == spent
    owner = game._native_web_context().state
    clock, rng = state.elapsed_rounds, game.rng.getstate()
    caster_slots = caster.spell_slots_3

    taken = game._hurt(game.units[key], 5, Dice(game.rng), damage_type='fire')

    assert taken == 10 and state.monster_webs[key].hp == 0
    assert 'restrained' not in target.conditions
    assert target.movement_mode == 'flight'
    assert caster.concentrating_ability == 'fly' and caster.spell_slots_3 == caster_slots
    assert target.movement_remaining == 12 - spent
    assert game._measured_ledger(target) is ledger and ledger.spent == spent
    assert ledger.projected_remaining == target.movement_remaining
    assert game._native_web_context().state is owner is state
    assert state.elapsed_rounds == clock and game.rng.getstate() == rng


def test_destroying_one_of_two_actual_native_webs_keeps_other_restraint():
    game, state, _, target = paid_airborne(height=10)
    first = genuine_ai_web(game, target)
    drain(game)
    source = game.units['enemy.other']
    game.initiative_index = 5
    game._start_individual_turn(source)
    # The bounded AI deliberately skips already restrained heroes. Exercise
    # the real printed-action resolver directly for this source interaction;
    # do not claim a two-Web AI journey or change its accepted target policy.
    assert game.plan_monster_web_action(source, [target]) is None
    game.rng.seed(1)
    resolved = game.resolve_monster_web(source.id, target.id)
    assert resolved is not None and resolved.resolved and resolved.outcome == 'hit'
    assert not source.action_available
    second = next(key for key, row in game._native_web_rows() if row.hp and key != first)
    ledger = game._measured_ledger(target)
    assert ledger.spent == 2 and target.movement_remaining == 0

    game._hurt(game.units[first], 5, Dice(game.rng), damage_type='fire')

    assert state.monster_webs[first].hp == 0 and state.monster_webs[second].hp == 5
    assert 'restrained' in target.conditions and target.movement_remaining == 0
    assert ledger.spent == 2
    game._hurt(game.units[second], 5, Dice(game.rng), damage_type='fire')
    assert state.monster_webs[second].hp == 0 and 'restrained' not in target.conditions
    assert ledger.spent == 2 and target.movement_remaining == 10
