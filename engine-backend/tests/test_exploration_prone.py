"""Conscious heroes stand at exploration boundaries; Speed 0 keeps them Prone.

Rules Glossary → Prone and Unconscious ("When this condition ends, you remain
Prone"; "If your Speed is 0, you can't right yourself"); Combat → Dropping to
0 Hit Points, rules/SRD_CC_v5.2.pdf. See NOTICE. Exploration has no movement
economy, so the player-approved adaptation (30 September 2026) stands a hero
who can move in every committed district exploration state (legacy: after
exploration time), when combat ends and at arena entry.
Synthetic state edits are boundary probes, never player journeys.
"""
import random

import pytest

from adventure.district_combat import build_arena, collect_aftermath
from adventure.resources import stand_outside_combat
from srd.dice import Dice
from srd.dying import mark_zero_hp, recover_consciousness, stabilize
from test_adventure_resources import win, world
from test_district_combat import settle, setup, synthetic_terminal
from undercastle_support import session
from models import ConfirmDeploymentAction


def downed(unit):
    unit.hp = 0
    mark_zero_hp(unit)
    assert {'prone', 'downed', 'unconscious'} <= set(unit.conditions)
    return unit


@pytest.mark.parametrize('blocker', ['grappled', 'restrained', 'paralyzed', 'stunned', 'petrified'])
def test_speed_zero_condition_keeps_a_conscious_hero_prone(blocker):
    _, state = setup()
    hero = next(iter(state.party.units.values()))
    hero.conditions = ['prone', blocker]
    stand_outside_combat(hero)
    assert 'prone' in hero.conditions


def test_only_conscious_heroes_stand():
    _, state = setup()
    a, b, c, d = state.party.units.values()
    a.conditions = ['poisoned', 'prone']
    downed(b)
    c.conditions, c.dead = ['prone'], True
    d.conditions = ['incapacitated', 'prone', 'unconscious']  # e.g. Sleep, HP > 0
    for unit in (a, b, c, d):
        stand_outside_combat(unit)
    assert a.conditions == ['poisoned']
    assert 'prone' in b.conditions and 'prone' in c.conditions and 'prone' in d.conditions


def travel_once(s):
    """One real district commit that spends exploration time (a route)."""
    route = next(r for r in s.program.routes if s.state.location in {r.start, r.end})
    before = s.state.elapsed_rounds
    s.travel(route.id, expected_revision=s.state.revision)
    assert s.state.elapsed_rounds == before + route.duration_rounds > 0


def test_district_stable_recovery_during_exploration_time_stands():
    s = session()
    hero = downed(s._work.state.party.units['ember'])
    stabilize(hero, Dice(random.Random(1)))
    hero.recovery_rounds = 1
    travel_once(s)
    hero = s.state.party.units['ember']
    assert hero.hp == 1
    assert not {'prone', 'downed', 'unconscious'} & set(hero.conditions)


def test_district_healing_then_committed_exploration_stands_only_the_conscious():
    # The BM18 shape: heal from 0 HP and recover consciousness inside a commit.
    s = session()
    ember = downed(s._work.state.party.units['ember'])
    ember.hp = 9
    recover_consciousness(ember)
    assert 'prone' in ember.conditions  # Unconscious ends; the hero remains Prone.
    dawn = downed(s._work.state.party.units['dawn'])
    stabilize(dawn, Dice(random.Random(1)))
    dawn.recovery_rounds = 10_000
    travel_once(s)
    assert 'prone' not in s.state.party.units['ember'].conditions
    assert s.state.party.units['ember'].hp == 9
    assert {'prone', 'unconscious'} <= set(s.state.party.units['dawn'].conditions)


def test_bm18_cure_wounds_wakes_and_stands_the_downed_hero(tmp_path):
    # The QA case: "Cure Wounds — Dawn heals <hero>" through the real heal intent.
    from test_bm15_player_integration import player_session
    s = player_session(tmp_path)
    stabilize(downed(s._work.state.party.units['ada']), Dice(random.Random(1)))  # SYNTHETIC.
    s.heal('dawn', 'cure_wounds', 'ada', expected_revision=s.state.revision)
    ada = s.state.party.units['ada']
    assert ada.hp > 0
    assert not {'prone', 'downed', 'unconscious'} & set(ada.conditions)


def test_district_aftermath_stands_toppled_heroes_but_not_unconscious_ones():
    ir, state = setup()
    game = build_arena(ir, state, random.Random(7), lambda key: key)
    synthetic_terminal(game, ir)
    toppled, fallen = list(state.party.units)[:2]
    game.units[toppled].conditions.append('prone')
    downed(game.units[fallen])
    stabilize(game.units[fallen], Dice(random.Random(1)))
    collect_aftermath(ir, state, game)
    assert state.mode == 'explore'
    assert 'prone' not in state.party.units[toppled].conditions
    assert {'prone', 'unconscious'} <= set(state.party.units[fallen].conditions)


def test_district_arena_entry_repairs_an_older_prone_checkpoint():
    ir, state = setup()
    stuck, fallen = list(state.party.units.values())[:2]
    stuck.conditions = ['prone']
    downed(fallen)
    stabilize(fallen, Dice(random.Random(1)))
    game = build_arena(ir, state, random.Random(7), lambda key: key)
    assert 'prone' not in game.units[stuck.id].conditions
    assert 'prone' in game.units[fallen.id].conditions
    game.apply(ConfirmDeploymentAction())
    settle(game)


def test_legacy_treatment_stands_the_recovered_hero():
    w = world('hollowbeck')
    w.location_id = 'loc.chapel'
    hero = downed(w._resource_units()['mage-1'])
    w.party_hp[hero.id] = (0, hero.hp_max)
    service = next(service for service in w.ir.services if service.effect == 'restore_hp')
    w.do(f'service:{service.id}')
    recovered = w._resource_units()[hero.id]
    assert recovered.hp == recovered.hp_max
    assert not {'prone', 'downed', 'unconscious'} & set(recovered.conditions)


def test_legacy_exploration_time_and_arena_entry_stand():
    w = world('hollowbeck')
    hero = w._resource_units()['fighter-1']
    hero.conditions = ['prone']
    w._elapse(1)
    assert 'prone' not in w._resource_units()[hero.id].conditions
    hero.conditions = ['prone']  # An older checkpoint that never elapsed.
    w._start_combat(w.ir.encounter('encounter.row_skeletons'))
    assert 'prone' not in w.game.units[hero.id].conditions


def test_legacy_aftermath_stands_a_toppled_hero():
    w = world()
    w.do('travel:loc.grain_store')
    if w.game.deployment_pending:
        w.game.confirm_deployment()
    mage = w.game.units['mage-1']  # Stays out of win()'s scripted attack.
    mage.conditions.append('prone')
    win(w)
    assert 'prone' not in w._resource_units()[mage.id].conditions
