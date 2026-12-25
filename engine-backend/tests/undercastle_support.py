"""Shared BM12 route drivers for the undercastle development fixture.

Hand-authored development fixture, not a BM13 import. Heroes are the focused
quartet contract builds (docs/focused-party-builds.json) at level 1 unless a
test labels a synthetic change. Rules: SRD 5.2 (rules/SRD_CC_v5.2.pdf); NOTICE.
"""
from __future__ import annotations

import json
from pathlib import Path
import random

from adventure.district import DistrictSession
from campaign_packages import package, undercastle_development_package
from models import CharacterDraft
from srd.character import finalize_character

ROOT = Path(__file__).resolve().parents[2]
HEROES = ('ada', 'ember', 'dawn', 'shade')


def quartet():
    contract = json.loads((ROOT / 'docs/focused-party-builds.json').read_text(encoding='utf-8'))
    return [finalize_character(CharacterDraft(**m['draft']), character_id=m['draft']['name'].lower())
            for m in contract['members']]


def district():
    return undercastle_development_package()


def session(seed=7, party=None):
    ir, catalog, bindings, _ = package()
    return DistrictSession(ir, party or quartet(), catalog=catalog, bindings=bindings,
                           districts=[district()], rng=random.Random(seed))


def act(s, action_id, **kwargs):
    return s.execute(action_id, expected_revision=s.state.revision, **kwargs)


def go(s, destination, **kwargs):
    route = next(r.id for r in s.program.routes
                 if {r.start, r.end} == {s.state.location, destination})
    return s.travel(route, expected_revision=s.state.revision, **kwargs)


def talk(s, actor):
    return s.talk(actor, expected_revision=s.state.revision)


def light(s, hero='ember'):
    record = s.state.party.records[hero]
    if not any(i.id == 'torch' for i in record.carried):
        pack = next(i.id for i in record.carried if i.id in {'dungeoneers_pack', 'explorers_pack'})
        s.light('unpack', hero, pack, expected_revision=s.state.revision)
    s.equip(hero, 'main_hand', 'torch', expected_revision=s.state.revision)
    s.light('ignite', hero, 'torch', expected_revision=s.state.revision)


def survey(s, outcome='full'):
    """Drive the opening survey to a filed/refused/abandoned outcome."""
    go(s, 'loc.bm.temple')
    talk(s, 'actor.bm.mara')
    if outcome == 'refused':
        act(s, 'action.bm.refuse_survey', confirmed=True)
        return
    act(s, 'action.bm.accept_survey')
    if outcome == 'abandoned':
        act(s, 'action.bm.abandon_survey', confirmed=True)
        return
    go(s, 'loc.bm.harbor')
    go(s, 'loc.bm.landing')
    act(s, 'action.bm.record_exterior')
    if outcome == 'full':
        act(s, 'action.bm.agree_scavengers')
        for place in ('loc.bm.tower', 'loc.bm.beacon'):
            go(s, place)
        act(s, 'action.bm.record_beacon')
        for place in ('loc.bm.tower', 'loc.bm.lower'):
            go(s, place)
        act(s, 'action.bm.record_lower')
        for place in ('loc.bm.tower', 'loc.bm.landing'):
            go(s, place)
    go(s, 'loc.bm.harbor')
    go(s, 'loc.bm.temple')
    talk(s, 'actor.bm.mara')
    act(s, 'action.bm.full_report' if outcome == 'full' else 'action.bm.partial_report', confirmed=True)


def admitted(s, outcome='full'):
    survey(s, outcome)
    talk(s, 'actor.bm.mara')
    act(s, 'action.bmu.request_recommendation')
    go(s, 'loc.bm.harbor')
    go(s, 'loc.bmu.gate')
    talk(s, 'actor.bmu.ilvaren')
    return act(s, 'action.bmu.accept_commission')


def win(s, encounter):
    """SYNTHETIC probe: every declared foe drops dead, then normal settlement.

    Used only where a route needs a resolved fight and the fight itself is not
    the subject; real seeded fights are exercised separately.
    """
    from models import ConfirmDeploymentAction, SettleCombatAction
    game = s._work.game
    if game.deployment_pending:
        s.combat(ConfirmDeploymentAction(), expected_revision=s.state.revision)
        game = s._work.game
    for spec in s.encounters[encounter].combatants:
        unit = game.units[spec.actor]
        unit.hp, unit.dead = 0, True
    game._pending, game._playback_queue, game.initiative_ties = None, [], []
    game.pending_decision, game._decision_queue = None, []
    game._check_combat_over()
    s.combat(SettleCombatAction(), expected_revision=s.state.revision)


def level_two(s):
    """Confirm the earned level-2 advancement from the quartet contract builds."""
    from adventure.district_progression import advancement_views
    from models import LevelUpAction, SpellSelection
    contract = json.loads((ROOT / 'docs/focused-party-builds.json').read_text(encoding='utf-8'))
    members = {m['draft']['name'].lower(): m for m in contract['members']}
    for hero in HEROES:
        view = next(v for v in advancement_views(s) if v.unit_id == hero)
        step = members[hero]['advancement'][str(view.target_level)]
        s.level_up(LevelUpAction(unit_id=hero, target_level=view.target_level, revision=view.revision,
                                 choices=step['choices'],
                                 selection=SpellSelection.model_validate(step['spells']) if 'spells' in step else None),
                   expected_revision=s.state.revision)


def ready(s):
    """Intended quartet at the gate: full survey, level 2, rested, admitted."""
    admitted(s)
    level_two(s)
    go(s, 'loc.bm.harbor')
    go(s, 'loc.bm.temple')
    s.rest('long', expected_revision=s.state.revision)
    go(s, 'loc.bm.harbor')
    go(s, 'loc.bmu.gate')
