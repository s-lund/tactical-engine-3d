"""Shared BM20 drivers for the level-two development fixture (candidate v5).

The fixture is hand-authored (adventure/fixtures/development/), not a BM21
import. Sessions compose the registered opening, the registered
blackmarsh_undercastle@3 and the fixture, in that order. Heroes are the focused
quartet contract builds (docs/focused-party-builds.json). Rules: SRD 5.2
(rules/SRD_CC_v5.2.pdf); see NOTICE.

SYNTHETIC steps are labelled where they occur: the quartet's entry XP (the
level-one full route ends at 1,025 each; tests grant it and then confirm the
real level-up intents), and `win`, which drops every declared foe when a fight
is not the subject. Real seeded fights live in test_bm20_creatures.py.
"""
from __future__ import annotations

import json
from pathlib import Path
import random

from adventure import district_services as services
from adventure.district import DistrictSession
from adventure.district_progression import advancement_views
from campaign_packages import package, undercastle_l2_development_package, undercastle_package
from models import CharacterDraft, LevelUpAction, SpellSelection
from srd.character import finalize_character
from srd.carried_light import PACK_LIGHTS

ROOT = Path(__file__).resolve().parents[2]
BUILD = json.loads((ROOT / 'docs/focused-party-builds.json').read_text(encoding='utf-8'))
DARTS = 'trap.bmu2.darts'
ROOMS = ('descent', 'hall', 'archive', 'ring', 'cistern', 'castellan', 'workroom')


def quartet():
    return [finalize_character(CharacterDraft(**m['draft']), character_id=m['draft']['name'].lower())
            for m in BUILD['members']]


def districts():
    return [undercastle_package(), undercastle_l2_development_package()]


def session(seed=7, party=None):
    ir, catalog, bindings, _ = package()
    return DistrictSession(ir, party or quartet(), catalog=catalog, bindings=bindings,
                           districts=districts(), rng=random.Random(seed))


def skip_optional(s, view):
    """Optional resource decisions (Use/Skip) are skipped: the policy of these drivers."""
    while view.pending_check is not None:
        view = s.decide_check(view.pending_check.id, 'skip', expected_revision=s.state.revision)
    return view


def act(s, action_id, **kwargs):
    return skip_optional(s, s.execute(action_id, expected_revision=s.state.revision, **kwargs))


def go(s, destination, **kwargs):
    route = next(r.id for r in s.program.routes if {r.start, r.end} == {s.state.location, destination})
    return skip_optional(s, s.travel(route, expected_revision=s.state.revision, **kwargs))


def talk(s, actor):
    return s.talk(actor, expected_revision=s.state.revision)


def offered(s):
    return {a.id for a in s.view().actions}


def light(s, hero='ember'):
    """Unpack, equip and light a torch as a player would."""
    record = s.state.party.records[hero]
    if not any(i.id == 'torch' for i in record.carried):
        pack = next(i.id for i in record.carried if i.id in PACK_LIGHTS)
        s.light('unpack', hero, pack, expected_revision=s.state.revision)
    s.equip(hero, 'main_hand', 'torch', expected_revision=s.state.revision)
    if s.state.party.records[hero].light_state.get('lit') != 'torch':
        s.light('ignite', hero, 'torch', expected_revision=s.state.revision)


def ensure_light(s):
    if services.has_light(s.state, 100):
        return
    for hero in ('ember', 'ada', 'dawn', 'shade'):
        if services.eligible(s.state, hero):
            light(s, hero)
            if services.has_light(s.state, 100):
                return


def promote(s, xp=1025, level=3):
    """SYNTHETIC entry XP (labelled): the level-one full route's total, then the
    real level-up intents with each focused build's reviewed choices."""
    for record in s._work.state.party.records.values():
        record.xp = xp
    for _ in range(level - 1):
        for view in advancement_views(s):
            if view.target_level <= view.current_level:
                continue
            member = next(m for m in BUILD['members'] if m['draft']['name'].lower() == view.unit_id)
            step = member['advancement'][str(view.target_level)]
            spells = SpellSelection.model_validate(step['spells']) if 'spells' in step else None
            s.level_up(LevelUpAction(unit_id=view.unit_id, target_level=view.target_level, revision=view.revision,
                                     choices=step['choices'], selection=spells),
                       expected_revision=s.state.revision)


def win(s, encounter):
    """SYNTHETIC probe: every declared foe drops dead, then normal settlement."""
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


def level_one(s, outcome='partial'):
    """Level one through real intents: survey, recommendation, admission, the
    stair charted, the ossuary (synthetic win), the loyalists departing, the
    chapel charted (unless `uncharted`), and a filed partial report.
    `outcome='abandoned'` abandons the commission at the gate."""
    go(s, 'loc.bm.temple')
    talk(s, 'actor.bm.mara')
    act(s, 'action.bm.accept_survey')
    go(s, 'loc.bm.harbor')
    go(s, 'loc.bm.landing')
    act(s, 'action.bm.record_exterior')
    go(s, 'loc.bm.harbor')
    go(s, 'loc.bm.temple')
    talk(s, 'actor.bm.mara')
    act(s, 'action.bm.partial_report', confirmed=True)
    talk(s, 'actor.bm.mara')
    act(s, 'action.bmu.request_recommendation')
    go(s, 'loc.bm.harbor')
    go(s, 'loc.bmu.gate')
    talk(s, 'actor.bmu.ilvaren')
    act(s, 'action.bmu.accept_commission')
    if outcome == 'abandoned':
        talk(s, 'actor.bmu.ilvaren')
        act(s, 'action.bmu.report_abandoned', confirmed=True)
        return
    go(s, 'loc.bmu.stair')
    act(s, 'action.bmu.chart_stair')  # dim: no light needed
    go(s, 'loc.bmu.ossuary')
    act(s, 'action.bmu.attack_ossuary', confirmed=True)
    win(s, 'encounter.bmu.ossuary')
    go(s, 'loc.bmu.chapel')
    talk(s, 'actor.bmu.sefton')
    act(s, 'action.bmu.let_leave')
    if outcome != 'uncharted':
        act(s, 'action.bmu.chart_chapel')
    go(s, 'loc.bmu.ossuary')
    go(s, 'loc.bmu.stair')
    go(s, 'loc.bmu.gate')
    talk(s, 'actor.bmu.ilvaren')
    act(s, 'action.bmu.report_partial', confirmed=True)


def admitted(s, *, promote_to=3):
    """Level one, promotion, then the level-two offer accepted at the gate."""
    level_one(s)
    if promote_to:
        promote(s, level=promote_to)
    talk(s, 'actor.bmu.ilvaren')
    act(s, 'action.bmu2.ask_seal')
    return act(s, 'action.bmu2.accept_commission')


def descend(s, room='hall'):
    """Gate → chapel → broken stair (→ hall)."""
    for place in ('loc.bmu.stair', 'loc.bmu.ossuary', 'loc.bmu.chapel', 'loc.bmu2.descent'):
        go(s, place)
    if room != 'descent':
        go(s, 'loc.bmu2.hall')


def clear_hall(s):
    act(s, 'action.bmu2.attack_hall', confirmed=True)
    win(s, 'encounter.bmu2.hall')


def search_until(s, action, limit=20):
    for _ in range(limit):
        if 'plate' in s.state.traps[DARTS].found:
            return
        act(s, action)
    raise AssertionError(f'darts not found in {limit} searches')


def hp(s):
    return {key: unit.hp for key, unit in s.state.party.units.items()}


def campaign(store, seed=7, party=None):
    """A stored CampaignSession pinning the opening, @3 and the fixture."""
    from adventure.campaign import CampaignSession
    ir, catalog, bindings, _ = package()
    return CampaignSession.create(store, ir, party or quartet(), catalog=catalog, bindings=bindings,
                                  districts=districts(), rng=random.Random(seed))


def resume_campaign(store, record_id):
    from adventure.campaign import CampaignSession
    ir, catalog, bindings, _ = package()
    return CampaignSession.resume(store, record_id, ir, catalog=catalog, bindings=bindings, districts=districts())


def back_to_gate(s):
    path = {'loc.bmu2.hall': 'loc.bmu2.descent', 'loc.bmu2.descent': 'loc.bmu.chapel',
            'loc.bmu.chapel': 'loc.bmu.ossuary', 'loc.bmu.ossuary': 'loc.bmu.stair', 'loc.bmu.stair': 'loc.bmu.gate',
            'loc.bmu2.archive': 'loc.bmu2.hall', 'loc.bmu2.ring': 'loc.bmu2.hall', 'loc.bmu2.cistern': 'loc.bmu2.hall',
            'loc.bmu2.castellan': 'loc.bmu2.cistern', 'loc.bmu2.workroom': 'loc.bmu2.castellan'}
    while s.state.location != 'loc.bmu.gate':
        go(s, path[s.state.location], confirmed=True)
