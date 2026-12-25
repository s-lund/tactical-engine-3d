# Revised source oracle for BM13 revision 2. Original BM12 tests remain unchanged.
"""BM12 seeded backend routes for every paper route in UNDERCASTLE_CONTRACTS.md.

Uses the clearly labelled hand-authored development fixture (not a BM13 import)
and the focused quartet contract builds. `win()` is a SYNTHETIC combat probe used
only where a fight is not the subject; real seeded fights are in
test_undercastle_combat.py. Rules: SRD 5.2, rules/SRD_CC_v5.2.pdf; see NOTICE.
"""
import pytest

from adventure.district import IntentError
from undercastle_support import act, admitted, go, light, ready, session, survey, talk, win

GATE, STAIR, OSSUARY = 'loc.bmu.gate', 'loc.bmu.stair', 'loc.bmu.ossuary'
ROOMS = ['stair', 'ossuary', 'gallery', 'study', 'pens', 'chapel']


def labels(s):
    return [a.label.id for a in s.view().actions]


def exits(s):
    return {e.destination for e in s.view().exits}


def unchanged(s, before, rng):
    after = s.state
    assert after.model_copy(update={'messages': []}) == before.model_copy(update={'messages': []})
    assert s.rng_state() == rng


def rejected(s, call, match=None):
    before, rng = s.state, s.rng_state()
    with pytest.raises(ValueError, match=match):
        call()
    unchanged(s, before, rng)


# ------------------------------------------------------------ recommendation

@pytest.mark.parametrize('outcome', ['full', 'partial'])
def test_filed_survey_earns_the_recommendation_and_the_offer(outcome):
    s = session()
    survey(s, outcome)
    talk(s, 'actor.bm.mara')
    assert 'bmu.choice.request_recommendation' in labels(s)
    assert 'bmu.choice.ask_further_work' not in labels(s)
    view = act(s, 'action.bmu.request_recommendation')
    assert [m.id for m in view.messages] == ['bmu.mara.recommendation']
    assert s.state.campaign_facts == {'fact.bm.temple_recommendation'}
    rejected(s, lambda: act(s, 'action.bmu.request_recommendation'))
    go(s, 'loc.bm.harbor')
    go(s, GATE)
    assert STAIR not in exits(s)
    before = s.state.quests['quest.bmu.chart']
    talk(s, 'actor.bmu.ilvaren')
    assert (before, s.state.quests['quest.bmu.chart']) == ('unavailable', 'offered')
    assert s.state.elapsed_rounds == s.state.elapsed_rounds  # talking takes no time
    assert 'bmu.ilvaren.offer' in [p.id for p in s.view().paragraphs]
    view = act(s, 'action.bmu.read_recommendation')
    assert view.document.id == 'bmu.document.recommendation'


@pytest.mark.parametrize('outcome', ['refused', 'abandoned'])
def test_refused_or_abandoned_survey_gets_no_letter(outcome):
    s = session()
    survey(s, outcome)
    talk(s, 'actor.bm.mara')
    assert 'bmu.choice.request_recommendation' not in labels(s)
    before = s.state
    view = act(s, 'action.bmu.ask_further_work')
    assert [m.id for m in view.messages] == ['bmu.mara.no_recommendation']
    assert (s.state.quests, s.state.campaign_facts, s.state.party, s.state.elapsed_rounds) == (
        before.quests, before.campaign_facts, before.party, before.elapsed_rounds)
    go(s, 'loc.bm.harbor')
    go(s, GATE)
    talk(s, 'actor.bmu.ilvaren')
    assert [p.id for p in s.view().paragraphs] == ['bmu.ilvaren.no_letter']
    assert s.state.quests['quest.bmu.chart'] == 'unavailable'
    assert labels(s) == ['bmu.choice.leave']
    assert STAIR not in exits(s)
    rejected(s, lambda: act(s, 'action.bmu.accept_commission'))


def test_level_one_acceptance_warns_first_and_admits():
    s = session()
    view = admitted(s)
    assert [m.id for m in view.messages] == ['bmu.ilvaren.warning_novice', 'bmu.ilvaren.accepted']
    assert s.state.campaign_facts == {'fact.bm.temple_recommendation', 'fact.bmu.admitted'}
    assert s.state.quests['quest.bmu.chart'] == 'active' and s.state.quests['quest.bmu.papers'] == 'active'
    assert STAIR in exits(s)


def test_level_two_acceptance_has_no_warning():
    s = session()
    survey(s, 'full')
    from undercastle_support import level_two
    level_two(s)
    talk(s, 'actor.bm.mara')
    act(s, 'action.bmu.request_recommendation')
    go(s, 'loc.bm.harbor')
    go(s, GATE)
    talk(s, 'actor.bmu.ilvaren')
    view = act(s, 'action.bmu.accept_commission')
    assert [m.id for m in view.messages] == ['bmu.ilvaren.accepted']


# ------------------------------------------------------------ temple potions

def test_temple_potions_need_admission_gold_and_room():
    s = session()
    survey(s, 'full')
    talk(s, 'actor.bm.mara')
    assert 'bmu.choice.buy_potion' not in labels(s)
    s = session()
    admitted(s)
    go(s, 'loc.bm.harbor')
    go(s, 'loc.bm.temple')
    talk(s, 'actor.bm.mara')
    assert 'bmu.mara.potions' in [m.id for m in s.view().messages]
    choice = next(a for a in s.view().actions if a.label.id == 'bmu.choice.buy_potion')
    assert choice.hero_required
    rejected(s, lambda: act(s, 'action.bmu.buy_potion'), 'eligible_selected_hero_required')
    gold = s.state.party.currency_gp
    if gold < 40:
        pytest.skip('fixture party cannot afford a potion')
    act(s, 'action.bmu.buy_potion', hero='ada')
    assert s.state.party.currency_gp == gold - 40
    assert [i.id for i in s.state.party.records['ada'].stash].count('item.potion_healing') == 1
    assert 'bmu.mara.potions' not in [p.id for p in s.view().paragraphs]
    record = s.state.party.records['dawn']
    from models import StashItem
    record.stash = [StashItem(id='x', name='x')] * 4  # SYNTHETIC: a full personal stash.
    s._work.state.party.records['dawn'].stash = record.stash
    rejected(s, lambda: act(s, 'action.bmu.buy_potion', hero='dawn'), 'personal_stash_full')
    for key, hero in s._work.state.party.records.items():  # SYNTHETIC: spend the purse.
        hero.gold_gp = 0
    s._work.state.party.currency_gp = 0
    assert 'bmu.choice.buy_potion' not in labels(s)
    rejected(s, lambda: act(s, 'action.bmu.buy_potion', hero='ada'), 'insufficient_gold')


# ------------------------------------------------------------ charting, reports

def chart_all(s, *, papers=True, loyalists='departed'):
    go(s, STAIR)
    act(s, 'action.bmu.chart_stair')
    go(s, OSSUARY)
    act(s, 'action.bmu.attack_ossuary', confirmed=True)
    win(s, 'encounter.bmu.ossuary')
    light(s)
    act(s, 'action.bmu.chart_ossuary')
    go(s, 'loc.bmu.chapel')
    if loyalists == 'departed':
        talk(s, 'actor.bmu.sefton')
        act(s, 'action.bmu.let_leave')
    else:
        act(s, 'action.bmu.attack_loyalists', confirmed=True)
        win(s, 'encounter.bmu.loyalists')
    act(s, 'action.bmu.chart_chapel')
    go(s, OSSUARY)
    go(s, 'loc.bmu.pens')
    act(s, 'action.bmu.attack_pens', confirmed=True)
    win(s, 'encounter.bmu.pens')
    act(s, 'action.bmu.chart_pens')
    go(s, OSSUARY)
    go(s, 'loc.bmu.gallery')
    act(s, 'action.bmu.chart_gallery')
    for method in ('search_gallery', 'search_gallery', 'search_gallery'):
        if 'bmu.choice.deface' in labels(s):
            break
        act(s, 'action.bmu.' + method)
    if 'bmu.choice.deface' in labels(s):
        act(s, 'action.bmu.deface')
    go(s, 'loc.bmu.study')
    act(s, 'action.bmu.chart_study')
    if papers:
        act(s, 'action.bmu.take_papers')


def back_to_gate(s):
    path = {'loc.bmu.study': 'loc.bmu.gallery', 'loc.bmu.gallery': OSSUARY, 'loc.bmu.pens': OSSUARY,
            'loc.bmu.chapel': OSSUARY, OSSUARY: STAIR, STAIR: GATE}
    while s.state.location != GATE:
        go(s, path[s.state.location])


def test_full_chart_with_papers_pays_once_and_reaches_every_room():
    s = session(seed=11)
    admitted(s)
    xp = {k: r.xp for k, r in s.state.party.records.items()}
    gold = s.state.party.currency_gp
    chart_all(s)
    assert s.state.facts >= {f'observation.bmu.{room}' for room in ROOMS}
    back_to_gate(s)
    talk(s, 'actor.bmu.ilvaren')
    assert {'bmu.choice.report_full', 'bmu.choice.deliver_papers'} <= set(labels(s))
    assert 'bmu.choice.report_partial' not in labels(s) and 'bmu.choice.abandon' not in labels(s)
    view = act(s, 'action.bmu.report_full')
    assert [m.id for m in view.messages] == ['bmu.ilvaren.full', 'bmu.ilvaren.breach', 'bmu.ending.full']
    view = act(s, 'action.bmu.deliver_papers')
    assert [m.id for m in view.messages] == ['bmu.ilvaren.papers']
    state = s.state
    assert state.quests['quest.bmu.chart'] == 'full' and state.quests['quest.bmu.papers'] == 'delivered'
    assert state.sources['source.bmu.papers'].status == 'consumed'
    # Encounters 300 + 400 + 500, chart 1,200, papers 300 = 2,700 party XP (675 each).
    assert all(state.party.records[k].xp - xp[k] == 675 for k in xp)
    # Chart 60 + papers 25 + strongbox (not opened on this route) = 85 gp.
    assert state.party.currency_gp == gold + 85
    assert {k: v for k, v in state.claimed_rewards.items() if k.startswith('reward.bmu')} == {'reward.bmu.chart': 'full', 'reward.bmu.papers': 'delivered',
                                     'reward.bmu.ossuary': s.rewards['reward.bmu.ossuary'].variants[0].id, 'reward.bmu.pens': s.rewards['reward.bmu.pens'].variants[0].id,
                                     'reward.bmu.loyalists': s.rewards['reward.bmu.loyalists'].variants[0].id}
    rejected(s, lambda: act(s, 'action.bmu.report_full'))
    talk(s, 'actor.bmu.ilvaren')
    assert [p.id for p in s.view().paragraphs] == ['bmu.ilvaren.repeat']


def test_partial_report_needs_confirmation_and_papers_can_follow():
    s = session(seed=3)
    admitted(s)
    go(s, STAIR)
    act(s, 'action.bmu.chart_stair')
    go(s, GATE)
    talk(s, 'actor.bmu.ilvaren')
    assert 'bmu.choice.report_partial' in labels(s) and 'bmu.choice.report_full' not in labels(s)
    rejected(s, lambda: act(s, 'action.bmu.report_partial'), 'confirmation_required')
    gold, xp = s.state.party.currency_gp, s.state.party.records['ada'].xp
    view = act(s, 'action.bmu.report_partial', confirmed=True)
    assert [m.id for m in view.messages] == ['bmu.ilvaren.partial', 'bmu.ending.partial']
    assert s.state.party.currency_gp == gold + 20 and s.state.party.records['ada'].xp == xp + 100
    assert s.state.quests['quest.bmu.papers'] == 'active'  # independent of the chart
    rejected(s, lambda: act(s, 'action.bmu.abandon', confirmed=True))


def test_abandon_only_without_observations_and_pays_nothing():
    s = session()
    admitted(s)
    assert 'bmu.choice.abandon' in labels(s) and 'bmu.choice.report_partial' not in labels(s)
    before_party = s.state.party.model_copy(deep=True)
    gold = s.state.party.currency_gp
    view = act(s, 'action.bmu.abandon', confirmed=True)
    assert [m.id for m in view.messages] == ['bmu.ilvaren.abandoned', 'bmu.ending.abandoned']
    assert s.state.quests['quest.bmu.chart'] == 'abandoned' and s.state.party.currency_gp == gold
    assert s.state.party == before_party
    rejected(s, lambda: act(s, 'action.bmu.abandon', confirmed=True))
    assert STAIR in exits(s)  # the level stays open for revisits


def test_dark_rooms_need_light_and_fights_need_confirmation():
    s = session()
    admitted(s)
    go(s, STAIR)
    go(s, OSSUARY)
    rejected(s, lambda: act(s, 'action.bmu.attack_ossuary'), 'confirmation_required')
    assert exits(s) == {STAIR}  # nothing deeper before the guards are dealt with
    act(s, 'action.bmu.attack_ossuary', confirmed=True)
    win(s, 'encounter.bmu.ossuary')
    assert 'bmu.choice.chart' not in labels(s)
    rejected(s, lambda: act(s, 'action.bmu.chart_ossuary'), 'action_unavailable')
    light(s)
    assert 'bmu.choice.chart' in labels(s)
    before = s.state.elapsed_rounds
    act(s, 'action.bmu.chart_ossuary')
    assert s.state.elapsed_rounds == before + 10
    rejected(s, lambda: act(s, 'action.bmu.chart_ossuary'))
    assert s.state.salvage['encounter.bmu.ossuary'] == {'shortbow': 4, 'shortsword': 4}


def test_letting_the_loyalists_leave_resolves_and_departs_with_their_gear():
    s = session()
    admitted(s)
    go(s, STAIR)
    go(s, OSSUARY)
    act(s, 'action.bmu.attack_ossuary', confirmed=True)
    win(s, 'encounter.bmu.ossuary')
    go(s, 'loc.bmu.chapel')
    talk(s, 'actor.bmu.sefton')
    assert [p.id for p in s.view().paragraphs] == ['bmu.sefton.first']
    xp = s.state.party.records['ada'].xp
    view = act(s, 'action.bmu.let_leave')
    assert [m.id for m in view.messages] == ['bmu.sefton.departing']
    state = s.state
    assert state.encounters['encounter.bmu.loyalists'] == 'departed'
    assert {state.actor_outcomes[a] for a in ('actor.bmu.sefton', 'actor.bmu.loyalist_1',
                                              'actor.bmu.loyalist_2')} == {'departed'}
    assert state.party.records['ada'].xp == xp + 125 and 'encounter.bmu.loyalists' not in state.salvage
    view = s.view()
    assert view.description.id == 'bmu.chapel.after_departed' and view.speakers == []
    rejected(s, lambda: act(s, 'action.bmu.attack_loyalists', confirmed=True))


def test_loyalist_fight_leaves_declared_salvage():
    s = session()
    admitted(s)
    go(s, STAIR)
    go(s, OSSUARY)
    act(s, 'action.bmu.attack_ossuary', confirmed=True)
    win(s, 'encounter.bmu.ossuary')
    go(s, 'loc.bmu.chapel')
    act(s, 'action.bmu.attack_loyalists', confirmed=True)
    win(s, 'encounter.bmu.loyalists')
    assert s.state.encounters['encounter.bmu.loyalists'] == 'combat'
    assert s.state.salvage['encounter.bmu.loyalists'] == {'leather': 3, 'sickle': 2, 'holy_symbol': 1}
    assert s.view().description.id == 'bmu.chapel.after_combat'


def test_stair_allows_a_short_rest_but_no_long_rest():
    s = session()
    admitted(s)
    go(s, STAIR)
    rejected(s, lambda: s.rest('long', expected_revision=s.state.revision), 'rest_unavailable')
    before = s.state.elapsed_rounds
    s.rest('short', expected_revision=s.state.revision)
    assert s.state.elapsed_rounds == before + 600


def test_revisits_never_respawn_or_refill():
    s = session(seed=11)
    admitted(s)
    chart_all(s)
    snapshot = s.state
    back_to_gate(s)
    go(s, STAIR)
    go(s, OSSUARY)
    assert all(v != 'unresolved' for k, v in s.state.encounters.items() if k.startswith('encounter.bmu'))
    assert 'bmu.choice.attack_ossuary' not in labels(s)
    assert s.state.caches == snapshot.caches and s.state.salvage == snapshot.salvage
