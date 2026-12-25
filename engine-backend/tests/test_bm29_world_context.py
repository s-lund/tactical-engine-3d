"""Actual Program/State6 corruption probes, without operation consumer doubles.

Clearly synthetic snapshots, not generated or earned-player acceptance.
G1 repair/preparation; Giant Spider, rules/SRD_CC_v5.2.pdf pp350–351; NOTICE.
The independent BM25a review cases are adapted to a zero-HeroOperation package.
"""
import pytest

from adventure import candidate_v6 as c
from adventure.botanical_state import AuthoredSpanState, RepairAttempt, MonsterWebState, WebContactCell
from adventure.campaign_state import Snapshot, RandomState, validate_snapshot
from adventure.district import DistrictSession
from adventure.district_state import Roll
from test_bm26b_contract import raw_package
from test_candidate import action, catalog, entity
from test_district import heroes


def session():
    raw = raw_package(battle=True)
    raw['authored_spans'] = [entity('span.probe', endpoints=['hub', 'room'],
        detour_locations=['hub', 'room'], gap_feet=5, runup_feet=10, drop_feet=2,
        scout_rounds=20, repair_rounds=100, preparation_rounds=100, detour_rounds=100,
        repair_dc=10, repair_ability='dexterity', repair_skill='sleight_of_hand',
        rope_item='rope', spikes_item='iron_spikes', spikes_consumed=2, initial_phase='prepared')]
    raw['actions'].append(action('combat.finish',
        [dict(op='resolve_encounter', encounter='encounter.probe', method='combat')],
        where='room', trigger='combat_resolved', encounter='encounter.probe'))
    return DistrictSession(c.Candidate.model_validate(raw), heroes(2), catalog=catalog())


def checkpoint(host, state):
    return Snapshot(state=state, rng=RandomState.capture(host.rng_state()))


def span_state(case, *, valid):
    first_end = 100 if valid or case != 'first_attempt' else 1
    first = RepairAttempt(revision=0,
        roll=Roll(hero='hero-0', d20=1, total=2, success=False), ended_round=first_end)
    if case == 'first_attempt':
        return first_end, AuthoredSpanState(phase='needs_preparation',
            preparation_revision=0, attempts=[first])
    if case == 'prepared_too_soon':
        return 200 if valid else 101, AuthoredSpanState(phase='prepared',
            preparation_revision=1, attempts=[first])
    second_end = 300 if valid else 101
    second = RepairAttempt(revision=1,
        roll=Roll(hero='hero-0', d20=2, total=3, success=False), ended_round=second_end)
    return second_end, AuthoredSpanState(phase='needs_preparation',
        preparation_revision=1, attempts=[first, second])


@pytest.mark.parametrize('case', ['first_attempt', 'prepared_too_soon', 'retry_too_soon'])
def test_actual_declared_clock_minima_accept_valid_and_refuse_impossible_history(case):
    host = session()
    valid = host.state
    valid.elapsed_rounds, valid.authored_spans['span.probe'] = span_state(case, valid=True)
    validate_snapshot(checkpoint(host, valid), host)
    bad = host.state
    bad.elapsed_rounds, bad.authored_spans['span.probe'] = span_state(case, valid=False)
    with pytest.raises(ValueError, match='campaign_repair_.*clock'):
        validate_snapshot(checkpoint(host, bad), host)


def live_web_snapshot():
    host = session()
    host.execute('accept', expected_revision=host.state.revision)
    host.travel('door', expected_revision=host.state.revision)
    state = host.state
    state.encounters['encounter.probe'] = 'combat'
    state.actor_outcomes['enemy'] = 'dead'
    state.web_aftermath_positions = {
        'hero-0': WebContactCell(x=3, y=3, height_feet=0),
        'hero-1': WebContactCell(x=5, y=3, height_feet=0),
    }
    key = 'web.bmb.probe.1'
    state.monster_webs[key] = MonsterWebState(owner_actor='enemy',
        encounter='encounter.probe', location='room', target_hero='hero-0',
        contact_cells=[WebContactCell(x=3, y=3, height_feet=0)], hp=5,
        created_round=state.elapsed_rounds, destroyed_round=None)
    unit = state.party.units['hero-0']
    unit.status_sources.append(dict(spell='monster_web', source=key, side='ai',
        conditions=['restrained'], rounds=0, dc=13))
    unit.conditions.append('restrained')
    unit.managed_conditions.append('restrained')
    return host, state


@pytest.mark.parametrize('projection', ['conditions', 'managed_conditions'])
def test_live_web_accepts_actual_projection_and_refuses_either_missing_half(projection):
    host, valid = live_web_snapshot()
    validate_snapshot(checkpoint(host, valid), host)
    bad = valid.model_copy(deep=True)
    setattr(bad.party.units['hero-0'], projection, [])
    with pytest.raises(ValueError, match='campaign_web_condition_projection'):
        validate_snapshot(checkpoint(host, bad), host)
