"""Optional exploration replay reuses SRD 5.2 class checks; see NOTICE."""
from copy import deepcopy
import random
from types import SimpleNamespace

import pytest

from adventure.district_checks import decision, run_optional, signature
from adventure.district_services import roll_check
from adventure.resources import advance_level
from srd.checks import check_bonus
from tactical_checks import AwaitCheck, _checks
from test_district_services import setup


def baseline():
    state, _ = setup()
    advance_level(state.party.units['a'], 2)
    return SimpleNamespace(state=state, rng=random.Random(5))


def checking(dc, hero='a'):
    def mutate(work):
        result = roll_check(work.state, work.rng, hero, 'investigation', dc)
        work.state.attempts[hero] = result
        work.state.elapsed_rounds += 10
        return result
    return mutate


@pytest.mark.parametrize('choice', ['use', 'skip'])
def test_tactical_mind_replays_same_d20_and_spends_only_on_success(choice):
    base = baseline()
    unit = base.state.party.units['a']
    expected = deepcopy(base.rng)
    d20 = expected.randint(1, 20)
    dc = d20 + check_bonus(unit, 'investigation') + 1
    before, rng_before = base.state.model_dump(), base.rng.getstate()
    with pytest.raises(AwaitCheck) as caught:
        run_optional(deepcopy(base), checking(dc), [])
    pending = decision(caught.value)
    assert pending.kind == 'tactical_mind' and pending.d20 == d20
    assert pending.options == ('use', 'skip') and pending.hero == 'a'
    assert base.state.model_dump() == before and base.rng.getstate() == rng_before
    replay = deepcopy(base)
    result = run_optional(replay, checking(dc), [(signature(caught.value), choice)])
    assert result.d20 == d20 and result.success == (choice == 'use')
    assert replay.state.party.units['a'].feature_uses['second_wind'] == unit.feature_uses['second_wind'] - (choice == 'use')
    assert replay.state.elapsed_rounds == 10
    if choice == 'use':
        expected.randint(1, 10)
    assert replay.rng.getstate() == expected.getstate()
    assert _checks.get() is None


def test_failed_tactical_mind_bonus_spends_no_second_wind():
    base = baseline()
    with pytest.raises(AwaitCheck) as caught:
        run_optional(deepcopy(base), checking(30), [])
    replay = deepcopy(base)
    result = run_optional(replay, checking(30), [(signature(caught.value), 'use')])
    assert not result.success
    assert replay.state.party.units['a'].feature_uses == base.state.party.units['a'].feature_uses


def test_inspiration_then_tactical_mind_replays_each_answer_without_reroll():
    base = baseline()
    unit = base.state.party.units['a']
    unit.conditions.append('bardic_inspiration')
    unit.timed_conditions['bardic_inspiration'] = 100
    expected = deepcopy(base.rng)
    d20, inspiration = expected.randint(1, 20), expected.randint(1, 6)
    dc = d20 + check_bonus(unit, 'investigation') + inspiration + 1
    with pytest.raises(AwaitCheck) as first:
        run_optional(deepcopy(base), checking(dc), [])
    assert decision(first.value).kind == 'bardic_inspiration'
    assert decision(first.value).d20 == d20
    answers = [(signature(first.value), 'use')]
    with pytest.raises(AwaitCheck) as second:
        run_optional(deepcopy(base), checking(dc), answers)
    assert decision(second.value).kind == 'tactical_mind'
    assert decision(second.value).total == dc - 1
    assert 'bardic_inspiration' in base.state.party.units['a'].conditions
    answers.append((signature(second.value), 'use'))
    replay = deepcopy(base)
    result = run_optional(replay, checking(dc), answers)
    assert result.success and result.d20 == d20
    assert 'bardic_inspiration' not in replay.state.party.units['a'].conditions
    assert replay.state.party.units['a'].feature_uses['second_wind'] == unit.feature_uses['second_wind'] - 1
    expected.randint(1, 10)
    assert replay.rng.getstate() == expected.getstate()


def test_multiple_heroes_get_separate_replay_signatures():
    base = baseline()
    advance_level(base.state.party.units['b'], 2)
    def mutate(work):
        return [checking(30, hero)(work) for hero in ('a', 'b')]
    with pytest.raises(AwaitCheck) as first:
        run_optional(deepcopy(base), mutate, [])
    answers = [(signature(first.value), 'skip')]
    with pytest.raises(AwaitCheck) as second:
        run_optional(deepcopy(base), mutate, answers)
    assert decision(first.value).hero == 'a' and decision(second.value).hero == 'b'
    answers.append((signature(second.value), 'skip'))
    replay = deepcopy(base)
    results = run_optional(replay, mutate, answers)
    assert all(not result.success for result in results) and replay.state.elapsed_rounds == 20


def test_stale_signature_extra_answers_and_unknown_choice_fail():
    base = baseline()
    with pytest.raises(AwaitCheck) as caught:
        run_optional(deepcopy(base), checking(30), [])
    with pytest.raises(ValueError, match='changed'):
        run_optional(deepcopy(base), checking(29), [(signature(caught.value), 'use')])
    with pytest.raises(ValueError, match='unused'):
        run_optional(deepcopy(base), lambda work: None, [(signature(caught.value), 'skip')])
    with pytest.raises(ValueError, match='unsupported'):
        run_optional(deepcopy(base), checking(30), [(signature(caught.value), 'automatic')])
    assert _checks.get() is None
