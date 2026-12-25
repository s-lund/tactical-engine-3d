"""Fighter → Tactical Mind / Second Wind, rules/SRD_CC_v5.2.pdf; NOTICE."""
from copy import deepcopy
import random

import pytest

from adventure.world import WorldSession
from adventure.resources import advance_level, recover_short_rest, recover
from models import CharacterDraft, DecideAction, CastAction, SelectAction
from srd.character import finalize_character
from srd.dice import Dice, ScriptedRng
from test_status_spells import battle


def world(rolls, level=2, uses=2):
    record = finalize_character(CharacterDraft(name='Ada', species_id='human',
        background_id='soldier', class_id='fighter'))
    w = WorldSession(party=[record], rng=random.Random(7))
    unit = w._resource_units()[record.id]
    advance_level(unit, level)
    unit.feature_uses['second_wind'] = uses
    w.party_hp[unit.id] = (unit.hp, unit.hp_max)
    w.location_id = 'loc.sluice_gate'
    w.dice = Dice(ScriptedRng(rolls))
    return w, unit.id


def decide(host, option='use'):
    return host.apply(DecideAction(decision_id=host.to_state().pending_decision.id, option_id=option))


@pytest.mark.parametrize('rolls,option,success,remaining', [
    ([10, 8], 'use', True, 1), ([1, 1], 'use', False, 2),
    ([10], 'skip', False, 2),
])
def test_world_check_pauses_then_resolves_original_roll_once(rolls, option, success, remaining):
    w, uid = world(rolls)
    before = w.elapsed_rounds
    state = w.do('examine:obstacle.sluice')
    assert state.pending_decision.label == 'Tactical Mind'
    assert state.pending_decision.icon == 'tactical_mind'
    assert w.elapsed_rounds == before
    assert 'flag.knows_sluice_trick' not in w.flags
    assert w._resource_units()[uid].feature_uses['second_wind'] == 2
    assert w.to_state().pending_decision == state.pending_decision
    final = decide(w, option)
    assert final.pending_decision is None
    assert ('flag.knows_sluice_trick' in w.flags) == success
    assert w._resource_units()[uid].feature_uses['second_wind'] == remaining
    assert w.elapsed_rounds == before + 10
    assert sum('Investigation' in line and 'vs DC' in line for line in w.log) == 1
    assert w.dice._rng._rolls == []
    with pytest.raises(ValueError):
        w.apply(DecideAction(decision_id=state.pending_decision.id, option_id=option))
    assert w.elapsed_rounds == before + 10


@pytest.mark.parametrize('level,uses,roll', [(1,2,1), (2,0,1), (2,2,20)])
def test_no_offer_before_level_two_without_uses_or_on_success(level, uses, roll):
    w, uid = world([roll], level, uses)
    assert w.do('examine:obstacle.sluice').pending_decision is None
    assert w._resource_units()[uid].feature_uses['second_wind'] == uses


def test_pending_blocks_other_actions_saving_and_invalid_answers_without_mutation():
    w, uid = world([10, 8])
    state = w.do('examine:obstacle.sluice')
    for action in [DecideAction(decision_id=state.pending_decision.id+1, option_id='use'),
                   DecideAction(decision_id=state.pending_decision.id, option_id='bad'),
                   DecideAction(decision_id=state.pending_decision.id, option_id='skip', allocations={uid:1}),
                   SelectAction(unit_id=uid)]:
        with pytest.raises(ValueError):
            w.apply(action)
        assert w.to_state().pending_decision == state.pending_decision
        assert w._resource_units()[uid].feature_uses['second_wind'] == 2
    with pytest.raises(ValueError, match='Tactical Mind'):
        w.snapshot()
    # Live refresh and named-party transaction copies preserve the pending roll.
    w = deepcopy(w)
    decide(w)
    snapshot = w.snapshot()
    restored = WorldSession(ir=w.ir, party=[w.party_slots[0].record], snapshot=snapshot)
    assert restored._resource_units()[uid].feature_uses['second_wind'] == 1


def test_tactical_mind_shares_second_wind_recovery_and_never_heals():
    w, uid = world([10, 8], uses=1)
    w._resource_units()[uid].hp = 4
    w.party_hp[uid] = (4, w._resource_units()[uid].hp_max)
    w.do('examine:obstacle.sluice')
    decide(w)
    unit = w._resource_units()[uid]
    assert unit.hp == 4 and unit.feature_uses['second_wind'] == 0
    recover_short_rest(unit)
    assert unit.hp == 4 and unit.feature_uses['second_wind'] == 1
    recover(unit, w._fresh_party()[uid])
    assert unit.feature_uses['second_wind'] == 2


@pytest.mark.parametrize('option,rolls,escaped,uses', [
    ('use',[5,10],True,1), ('use',[1,1],False,2), ('skip',[5],False,2)])
def test_combat_escape_preserves_action_roll_and_resources(option, rolls, escaped, uses):
    g, unit, enemy = battle()
    unit.class_kit = 'fighter'
    unit.class_level = 2
    unit.strength = 16
    unit.feature_uses['second_wind'] = 2
    from srd.status import sync_status
    unit.status_sources = [dict(spell='entangle', source=enemy.id, dc=15,
        conditions=['restrained'], rounds=10)]
    sync_status(unit)
    g.rng = ScriptedRng(rolls)
    uid = unit.id
    state = g.apply(CastAction(unit_id=uid, ability_id='escape_entangle'))
    assert state.pending_decision.label == 'Tactical Mind'
    decide(g, option)
    unit = g.units[uid]
    assert ('restrained' not in unit.conditions) == escaped
    assert not unit.action_available and unit.bonus_available and unit.reaction_available
    assert unit.feature_uses['second_wind'] == uses
    assert g.rng._rolls == []


def test_multiple_failed_checks_in_one_search_resume_once_each():
    from models import SearchAction
    from srd.hide import apply_hide_success
    g, unit, enemy = battle()
    unit.class_kit, unit.class_level = 'fighter', 2
    unit.feature_uses['second_wind'] = 2
    unit.wisdom = 10
    unit.skills = []
    other = enemy.model_copy(deep=True)
    other.id = 'other'
    other.position.x += 2
    g.units[other.id] = other
    for target in (enemy, other):
        apply_hide_success(target, 15)
    g.rng = ScriptedRng([10, 5, 10, 5])
    initial = g.apply(SearchAction(unit_id=unit.id))
    second = decide(g)
    assert second.pending_decision.id > initial.pending_decision.id
    final = decide(g)
    assert final.pending_decision is None
    assert g.units[unit.id].feature_uses['second_wind'] == 0
    assert not g.units[unit.id].action_available
    assert g.rng._rolls == []


def test_real_level_reviews_preserve_uses_and_advertise_champion():
    from test_advancement import confirm
    w, uid = world([20], level=1, uses=0)
    w._award('fighter-levels', 2700)
    for level in (2, 3, 4):
        view = w.to_state().advancement[0]
        if level == 2:
            assert any('Tactical Mind' in gain for gain in view.gains)
        if level == 3:
            assert any('Champion:' in gain for gain in view.gains)
            assert not any('Subclass coverage' in line for line in view.limitations)
        confirm(w)
        unit = w._resource_units()[uid]
        assert unit.class_level == level
        assert unit.feature_uses['second_wind'] == (1 if level == 4 else 0)
        assert unit.subclass == ('champion' if level >= 3 else '')


def test_arena_reset_clears_suspended_check():
    g, unit, enemy = battle()
    unit.class_kit, unit.class_level = 'fighter', 2
    unit.feature_uses['second_wind'] = 2
    from srd.status import sync_status
    unit.status_sources = [dict(spell='entangle', source=enemy.id, dc=30,
        conditions=['restrained'], rounds=10)]
    sync_status(unit)
    g.rng = ScriptedRng([1])
    assert g.apply(CastAction(unit_id=unit.id, ability_id='escape_entangle')).pending_decision
    g.reset_arena(5, 5)
    assert getattr(g, '_tactical_resume', None) is None
    assert g.pending_decision is None
