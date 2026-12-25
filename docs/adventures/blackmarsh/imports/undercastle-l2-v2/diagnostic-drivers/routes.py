"""DIAGNOSTIC COPY (not frozen, not gate evidence) of the frozen routes.py; changed lines are marked DIAGNOSTIC."""
"""BM21 frozen route checks for one raw level-two import (oracle cases BM-L2-01..33).

Each check names the oracle case(s) it exercises. Intents resolve by reviewed
label (harness.py). `win` is a labelled SYNTHETIC settlement where a fight is
not the subject; so are the labelled direct state edits below (a full level-one
status, a dead hero, an earlier drain, all heroes at 0 HP). Real seeded fights
are in fights.py. Rules: Gameplay Toolbox → Traps → Poisoned Darts; Equipment →
Lock, Iron Spikes; Resting → Short Rest, Long Rest; Monsters → Experience
Points; rules/SRD_CC_v5.2.pdf; see NOTICE.
"""
import pytest

import harness  # noqa: F401  (backend import path and candidate selection first)
from adventure.district_progression import advancement_views
from undercastle_l2_support import act as level_one_act  # registered @3 action IDs, unchanged
from harness import (CHAPEL, DARTS, GATE, L2, admitted, back_to_gate, castellan_reached, chart, clear, clear_hall,
                     descend, exit_to, exits, go, here_declared, labels, level_one, light, listed, lit_hall,
                     message_ids, offer, paragraphs, pick, promote, search_until, session, source_of, source_status, talk,
                     talk_if, to_gate_and_talk, unchanged, win, xp)

L2_QUESTS = ('quest.bmu2.chart', 'quest.bmu2.ledger', 'quest.bmu2.notes')
ROOMS = ('descent', 'hall', 'archive', 'ring', 'cistern', 'castellan', 'workroom')


def l2_untouched(s):
    assert all(s.state.quests[q] == 'unavailable' for q in L2_QUESTS)
    assert 'fact.bmu2.admitted' not in s.state.campaign_facts
    assert not {f for f in s.state.facts if f.startswith('observation.bmu2.')}


def buy_spikes(s, hero='ada'):
    go(s, 'loc.bm.harbor')
    go(s, 'loc.bmu.dax')
    s.buy('shop.bmu.dax', 'iron_spikes_10', hero, expected_revision=s.state.revision)
    go(s, 'loc.bm.harbor')
    go(s, GATE)


def spikes(s):
    return sum(i.qty for r in s.state.party.records.values() for i in r.carried if i.id == 'iron_spikes')


def potions(s, hero):
    return sum(1 for i in s.state.party.records[hero].stash if i.id == 'item.potion_healing')


# ------------------------------------------------------------ the offer (L2-01..07)

def test_L2_01_no_offer_while_level_one_is_active_even_with_the_chapel_charted():
    s = session()
    go(s, 'loc.bm.temple')
    talk(s, 'actor.bm.mara')
    act = level_one_act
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
    go(s, GATE)
    talk(s, 'actor.bmu.ilvaren')
    assert 'bmu2.choice.ask_seal' not in labels(s)  # level-one chart not yet offered
    act(s, 'action.bmu.accept_commission')
    for place in ('loc.bmu.stair', 'loc.bmu.ossuary'):
        go(s, place)
    act(s, 'action.bmu.attack_ossuary', confirmed=True)
    win(s, 'encounter.bmu.ossuary')
    go(s, CHAPEL)
    talk(s, 'actor.bmu.sefton')
    act(s, 'action.bmu.let_leave')
    act(s, 'action.bmu.chart_chapel')
    view = s.view()
    assert view.description.id.startswith('bmu.') and 'loc.bmu2.descent' not in exits(s)
    for place in ('loc.bmu.ossuary', 'loc.bmu.stair', GATE):
        go(s, place)
    talk(s, 'actor.bmu.ilvaren')
    assert s.state.quests['quest.bmu.chart'] == 'active'
    assert 'bmu2.choice.ask_seal' not in labels(s)
    l2_untouched(s)


def test_L2_02_full_level_one_with_the_chapel_charted_earns_the_offer_at_no_cost():
    s = session()
    level_one(s)
    s._work.state.quests['quest.bmu.chart'] = 'full'  # SYNTHETIC: full status on the real partial route
    talk(s, 'actor.bmu.ilvaren')
    before = s.state
    view = pick(s, 'bmu2.choice.ask_seal')
    assert message_ids(view) == ['bmu2.ilvaren.offer'] and s.state.quests[L2] == 'offered'
    assert s.state.elapsed_rounds == before.elapsed_rounds and s.state.party == before.party
    assert {k: v for k, v in s.state.quests.items() if not k.startswith('quest.bmu2.')} == {
        k: v for k, v in before.quests.items() if not k.startswith('quest.bmu2.')}


def test_L2_03_partial_level_one_with_the_chapel_charted_earns_the_offer():
    s = session()
    level_one(s)
    assert s.state.quests['quest.bmu.chart'] == 'partial' and 'observation.bmu.chapel' in s.state.facts
    view = offer(s)
    assert message_ids(view) == ['bmu2.ilvaren.offer'] and s.state.quests[L2] == 'offered'


def test_L2_04_no_offer_after_a_partial_without_the_chapel():
    s = session()
    level_one(s, 'uncharted')
    assert s.state.quests['quest.bmu.chart'] == 'partial' and 'observation.bmu.chapel' not in s.state.facts
    talk(s, 'actor.bmu.ilvaren')
    assert 'bmu2.choice.ask_seal' not in labels(s)
    unchanged(s, lambda: pick(s, 'bmu2.choice.ask_seal'))
    l2_untouched(s)


def test_L2_04_contract_offer_follows_state_once_the_chapel_is_charted_after_a_partial():
    """Contract precondition (full or partial, and the chapel charted) read as state."""
    s = session()
    level_one(s, 'uncharted')
    for place in ('loc.bmu.stair', 'loc.bmu.ossuary', CHAPEL):
        go(s, place)
    level_one_act(s, 'action.bmu.chart_chapel')
    for place in ('loc.bmu.ossuary', 'loc.bmu.stair', GATE):
        go(s, place)
    talk(s, 'actor.bmu.ilvaren')
    assert 'bmu2.choice.ask_seal' in labels(s)


def test_L2_04_no_offer_after_level_one_was_abandoned():
    s = session()
    level_one(s, 'abandoned')
    for place in ('loc.bmu.stair', 'loc.bmu.ossuary'):
        go(s, place)
    s._work.state.facts.add('observation.bmu.chapel')  # SYNTHETIC: the chapel charted afterwards
    for place in ('loc.bmu.stair', GATE):
        go(s, place)
    talk(s, 'actor.bmu.ilvaren')
    assert 'bmu2.choice.ask_seal' not in labels(s)
    unchanged(s, lambda: pick(s, 'bmu2.choice.ask_seal'))
    l2_untouched(s)


def test_L2_05_acceptance_at_level_three_unseals_the_chapel_and_opens_the_stair():
    s = session()
    level_one(s)
    promote(s, level=3)
    offer(s)
    clock = s.state.elapsed_rounds
    view = pick(s, 'bmu2.choice.accept_commission')
    assert message_ids(view) == ['bmu2.ilvaren.accepted']
    assert 'fact.bmu2.admitted' in s.state.campaign_facts and s.state.quests[L2] == 'active'
    assert s.state.quests['quest.bmu2.ledger'] == s.state.quests['quest.bmu2.notes'] == 'unavailable'
    assert s.state.elapsed_rounds == clock
    for place in ('loc.bmu.stair', 'loc.bmu.ossuary', CHAPEL):
        go(s, place)
    assert s.view().description.id == 'bmu2.chapel.unsealed'
    stair = exit_to(s, 'loc.bmu2.descent')
    assert stair.label.id == 'bmu2.name.descent' and stair.duration_rounds == 10


def test_L2_06_novice_warning_precedes_acceptance_and_never_refuses():
    s = session()
    level_one(s)
    promote(s, level=2)
    offer(s)
    view = pick(s, 'bmu2.choice.accept_commission')
    assert message_ids(view) == ['bmu2.ilvaren.warning_novice', 'bmu2.ilvaren.accepted']
    assert 'fact.bmu2.admitted' in s.state.campaign_facts and s.state.quests[L2] == 'active'


def test_L2_06_a_dead_hero_below_level_three_does_not_warn():
    s = session()
    level_one(s)
    promote(s, level=3)
    s._work.state.party.records['shade'].class_level = 2  # SYNTHETIC: one level-2 hero ...
    s._work.state.party.units['shade'].dead = True  # ... who is dead
    offer(s)
    view = pick(s, 'bmu2.choice.accept_commission')
    assert message_ids(view) == ['bmu2.ilvaren.accepted']


def test_L2_07_leaving_undecided_keeps_the_offer():
    s = session()
    level_one(s)
    promote(s)
    offer(s)
    assert s.state.quests[L2] == 'offered'
    go(s, 'loc.bm.harbor')
    go(s, GATE)
    assert s.state.quests[L2] == 'offered' and 'fact.bmu2.admitted' not in s.state.campaign_facts
    talk(s, 'actor.bmu.ilvaren')
    assert 'bmu2.choice.accept_commission' in labels(s) and 'bmu2.choice.ask_seal' not in labels(s)


# ------------------------------------------------------------ descent and hall (L2-08..10)

def test_L2_08_descent_is_dim_charted_once_without_light_and_offers_no_rest():
    s = session()
    admitted(s)
    descend(s, 'descent')
    assert s.view().description.id == 'bmu2.descent.description'
    clock = s.state.elapsed_rounds
    chart(s)
    assert s.state.elapsed_rounds == clock + 10
    assert 'bmu2.choice.chart' not in labels(s)
    assert s.rest_profile(s.state) is None


def test_L2_09_hall_is_guarded_with_attack_and_withdraw_only():
    s = session()
    admitted(s)
    descend(s)
    assert s.state.mode == 'explore'  # no fight on arrival
    assert s.view().description.id == 'bmu2.hall.guarded'
    assert labels(s) == {'bmu2.choice.attack_hall', 'bmu2.choice.withdraw'}
    attack = next(c for c in s.view().actions if c.label.id == 'bmu2.choice.attack_hall')
    assert attack.confirmation.id == 'bmu2.warning.attack_hall'
    assert exits(s) == {'loc.bmu2.descent'}
    unchanged(s, lambda: pick(s, 'bmu2.choice.attack_hall'))  # confirmation required
    before = s.state
    pick(s, 'bmu2.choice.withdraw')
    assert s.state.mode == 'explore' and s.state.encounters['encounter.bmu2.hall'] == 'unresolved'
    keep = {'revision': 0, 'dialogue_actor': None, 'messages': []}
    assert s.state.model_copy(update=keep) == before.model_copy(update=keep)
    light(s)
    assert s.view().description.id == 'bmu2.hall.guarded'  # whatever the light


def test_L2_10_hall_victory_pays_once_salvages_skeletons_and_offers_a_short_rest():
    s = session()
    admitted(s)
    descend(s)
    unchanged(s, lambda: s.rest('short', expected_revision=s.state.revision))
    start = xp(s)
    clear_hall(s)
    assert s.state.encounters['encounter.bmu2.hall'] == 'combat'
    assert {k: v - start[k] for k, v in xp(s).items()} == {k: 125 for k in start}  # 500 party XP
    assert s.state.salvage['encounter.bmu2.hall'] == {'shortbow': 6, 'shortsword': 6}
    assert s.view().description.id == 'bmu2.hall.cleared'
    assert exits(s) == {'loc.bmu2.descent', 'loc.bmu2.archive', 'loc.bmu2.ring', 'loc.bmu2.cistern'}
    assert 'bmu2.choice.attack_hall' not in labels(s)
    profile = s.rest_profile(s.state)
    assert profile.short_rest and profile.long_rest_gp is None
    unchanged(s, lambda: s.rest('long', expected_revision=s.state.revision))
    clock = s.state.elapsed_rounds
    s.rest('short', expected_revision=s.state.revision)
    assert s.state.elapsed_rounds == clock + 600
    s.finish_rest(expected_revision=s.state.revision)
    go(s, 'loc.bmu2.descent')
    go(s, 'loc.bmu2.hall')
    assert s.view().description.id == 'bmu2.hall.cleared' and xp(s) == {k: v + 125 for k, v in start.items()}
    assert s.state.mode == 'explore' and 'bmu2.choice.attack_hall' not in labels(s)


# ------------------------------------------------------------ the dart passage (L2-11..15)

def test_L2_11_L2_12_unsearched_crossings_fire_three_times_then_the_tubes_are_empty():
    s = lit_hall(seed=11)
    assert exit_to(s, 'loc.bmu2.archive').confirmation is None  # no warning while unfound
    fired = []
    for destination in ('loc.bmu2.archive', 'loc.bmu2.hall', 'loc.bmu2.archive'):
        before = s.state
        view = go(s, destination)
        losses = {k: before.party.units[k].hp - u.hp for k, u in s.state.party.units.items()}
        damage = {loss for loss in losses.values() if loss}
        assert len(damage) <= 1 and all(1 <= d <= 18 for d in damage)  # rolled once per firing
        fired.append(message_ids(view))
        if len(fired) < 3:
            assert s.state.traps[DARTS].status == 'armed' and s.state.traps[DARTS].triggers == len(fired)
    assert fired[0] == fired[1] == ['bmu2.darts.fire']
    assert fired[2] == ['bmu2.darts.fire', 'bmu2.darts.empty']
    assert s.state.traps[DARTS].status == 'inert' and s.state.traps[DARTS].triggers == 3
    before = s.state.party.units
    view = go(s, 'loc.bmu2.hall')
    assert message_ids(view) == [] and s.state.party.units == before and s.state.traps[DARTS].triggers == 3


def test_L2_11_a_successful_save_takes_no_damage():
    """Across seeds, a firing where some heroes lose HP and others lose none shows
    that a success takes nothing (no half damage)."""
    seen_mixed = False
    for seed in range(1, 15):
        s = lit_hall(seed=seed)
        before = s.state.party.units
        go(s, 'loc.bmu2.archive')
        losses = [before[k].hp - u.hp for k, u in s.state.party.units.items()]
        hit = {loss for loss in losses if loss}
        assert len(hit) <= 1
        if hit and 0 in losses:
            seen_mixed = True
            break
    assert seen_mixed


def test_L2_13_search_from_the_hall_finds_both_and_warns_before_crossing():
    s = lit_hall()
    results = []
    for _ in range(20):
        clock = s.state.elapsed_rounds
        view = pick(s, 'bmu2.choice.search_passage_hall')
        assert s.state.elapsed_rounds == clock + 10
        results.append(message_ids(view))
        if s.state.traps[DARTS].found:
            break
    assert set(s.state.traps[DARTS].found) == {t.id for t in next(t for t in s.program.traps if t.id == DARTS).discovery.tiers}  # DIAGNOSTIC: candidate tier IDs
    assert results[-1] == ['bmu2.search.found'] and all(r == ['bmu2.search.nothing'] for r in results[:-1])
    assert exit_to(s, 'loc.bmu2.archive').confirmation.id == 'bmu2.warning.darts_cross'
    unchanged(s, lambda: go(s, 'loc.bmu2.archive'))  # confirmation required while armed and found
    pick(s, 'bmu2.choice.search_passage_hall')  # repeatable; the best discovery is kept
    assert set(s.state.traps[DARTS].found) == {t.id for t in next(t for t in s.program.traps if t.id == DARTS).discovery.tiers}  # DIAGNOSTIC: candidate tier IDs


def test_L2_13_a_failed_search_reports_nothing_and_finds_nothing():
    for seed in range(1, 30):
        s = lit_hall(seed=seed)
        view = pick(s, 'bmu2.choice.search_passage_hall')
        if not s.state.traps[DARTS].found:
            assert message_ids(view) == ['bmu2.search.nothing']
            return
    pytest.fail('no failing search in 29 seeds')


def test_L2_14_search_and_wedge_from_the_archive_after_an_unsearched_crossing():
    s = session()
    admitted(s)
    buy_spikes(s)
    descend(s)
    clear_hall(s)
    light(s)
    go(s, 'loc.bmu2.archive')
    assert s.state.traps[DARTS].triggers == 1
    search_until(s, 'bmu2.choice.search_passage_archive')
    count, clock = spikes(s), s.state.elapsed_rounds
    view = pick(s, 'bmu2.choice.wedge_darts_archive')
    assert message_ids(view) == ['bmu2.darts.wedged'] and s.state.traps[DARTS].status == 'disarmed'
    assert spikes(s) == count - 1 and s.state.elapsed_rounds == clock + 10
    before = s.state.party.units
    view = go(s, 'loc.bmu2.hall')
    assert message_ids(view) == [] and s.state.party.units == before and s.state.traps[DARTS].triggers == 1
    assert not labels(s) & {'bmu2.choice.wedge_darts_hall', 'bmu2.choice.plug_darts_hall'}


def test_L2_14_search_and_wedge_from_the_hall_make_the_crossing_safe():
    s = session()
    admitted(s)
    buy_spikes(s)
    descend(s)
    clear_hall(s)
    light(s)
    search_until(s, 'bmu2.choice.search_passage_hall')
    view = pick(s, 'bmu2.choice.wedge_darts_hall')
    assert message_ids(view) == ['bmu2.darts.wedged']
    before = s.state.party.units
    view = go(s, 'loc.bmu2.archive')
    assert message_ids(view) == [] and s.state.party.units == before and s.state.traps[DARTS].triggers == 0
    assert not labels(s) & {'bmu2.choice.wedge_darts_archive', 'bmu2.choice.plug_darts_archive'}


def test_L2_15_without_spikes_only_the_ten_minute_plug_disarms():
    s = lit_hall(seed=5)
    assert spikes(s) == 0
    search_until(s, 'bmu2.choice.search_passage_hall')
    assert 'bmu2.choice.wedge_darts_hall' not in labels(s)
    unchanged(s, lambda: pick(s, 'bmu2.choice.wedge_darts_hall'))
    clock, rng = s.state.elapsed_rounds, s.rng_state()
    view = pick(s, 'bmu2.choice.plug_darts_hall')
    assert message_ids(view) == ['bmu2.darts.plugged'] and s.state.elapsed_rounds == clock + 100
    assert s.state.traps[DARTS].status == 'disarmed'
    assert 'bmu2.choice.search_passage_hall' in labels(s)  # search stays repeatable
    before = s.state.party.units
    go(s, 'loc.bmu2.archive')
    assert s.state.party.units == before and s.state.traps[DARTS].triggers == 0


def test_L2_15_plug_from_the_archive_after_a_crossing():
    s = lit_hall(seed=5)
    go(s, 'loc.bmu2.archive')
    search_until(s, 'bmu2.choice.search_passage_archive', tier='holes')
    view = pick(s, 'bmu2.choice.plug_darts_archive')
    assert message_ids(view) == ['bmu2.darts.plugged'] and s.state.traps[DARTS].status == 'disarmed'
    go(s, 'loc.bmu2.hall')
    assert s.state.traps[DARTS].triggers == 1


# ------------------------------------------------------------ archive and coffer (L2-16..19)

def into_archive(seed=5):
    s = lit_hall(seed)
    go(s, 'loc.bmu2.archive')
    return s


def test_L2_16_the_dark_archive_shows_and_offers_nothing():
    s = into_archive()
    s.light('snuff', 'ember', 'torch', expected_revision=s.state.revision)
    view = s.view()
    assert view.description.id == 'bmu2.archive.dark' and not view.paragraphs and not view.actions
    assert not listed(s, 'item.bmu2.ledger')
    for label in ('bmu2.choice.chart', 'bmu2.choice.search_passage_archive', 'bmu2.choice.pick_coffer',
                  'bmu2.choice.force_coffer', 'bmu2.choice.take_ledger'):
        unchanged(s, lambda label=label: pick(s, label, hero='shade', confirmed=True))


def test_L2_17_ledger_request_starts_on_pickup_and_delivery_pays_once():
    s = into_archive()
    assert s.view().description.id == 'bmu2.archive.lit'
    assert 'bmu2.ledger.found' in paragraphs(s) and listed(s, 'item.bmu2.ledger')
    assert s.state.quests['quest.bmu2.ledger'] == 'unavailable'
    clock = s.state.elapsed_rounds
    pick(s, 'bmu2.choice.take_ledger', hero='ada')
    assert s.state.elapsed_rounds == clock and source_status(s, 'item.bmu2.ledger') == 'carried'
    assert s.state.quests['quest.bmu2.ledger'] == 'active'
    assert 'bmu2.ledger.found' not in paragraphs(s)
    s.leave_source(source_of(s, 'item.bmu2.ledger').id, expected_revision=s.state.revision)
    assert source_status(s, 'item.bmu2.ledger') == 'available' and s.state.quests['quest.bmu2.ledger'] == 'active'
    pick(s, 'bmu2.choice.take_ledger', hero='ada')
    assert source_status(s, 'item.bmu2.ledger') == 'carried'
    to_gate_and_talk(s)
    assert s.state.quests[L2] == 'active'
    gp, start = s.state.party.currency_gp, xp(s)
    view = pick(s, 'bmu2.choice.deliver_ledger')
    assert message_ids(view) == ['bmu2.ilvaren.ledger'] and s.state.quests['quest.bmu2.ledger'] == 'delivered'
    assert s.state.party.currency_gp == gp + 40 and {k: v - start[k] for k, v in xp(s).items()} == {k: 150 for k in start}
    assert source_status(s, 'item.bmu2.ledger') != 'carried' and s.state.quests[L2] == 'active'
    unchanged(s, lambda: pick(s, 'bmu2.choice.deliver_ledger'))


def test_L2_17_delivery_needs_the_ledger_actually_carried():
    s = into_archive()
    pick(s, 'bmu2.choice.take_ledger', hero='ada')
    s.leave_source(source_of(s, 'item.bmu2.ledger').id, expected_revision=s.state.revision)
    to_gate_and_talk(s)
    assert 'bmu2.choice.deliver_ledger' not in labels(s)
    unchanged(s, lambda: pick(s, 'bmu2.choice.deliver_ledger'))


def test_L2_18_forcing_the_coffer_warns_then_fights_the_cistern_in_the_archive():
    s = into_archive()
    force = next(c for c in s.view().actions if c.label.id == 'bmu2.choice.force_coffer')
    assert force.confirmation.id == 'bmu2.warning.force_coffer'
    unchanged(s, lambda: pick(s, 'bmu2.choice.force_coffer'))
    before = s.state
    view = pick(s, 'bmu2.choice.force_coffer', confirmed=True)
    assert s.state.mode == 'combat' and s.state.active_encounter == 'encounter.bmu2.cistern'
    assert s._work.checkpoint[0].elapsed_rounds == before.elapsed_rounds  # checkpoint precedes forcing
    assert s.state.elapsed_rounds == before.elapsed_rounds + 100
    assert 'bmu2.coffer.forced' in message_ids(view)
    win(s, 'encounter.bmu2.cistern')
    assert s.state.encounters['encounter.bmu2.cistern'] == 'combat' and s.state.location == 'loc.bmu2.archive'
    assert s.state.containers['container.bmu2.coffer'].status == 'open'
    go(s, 'loc.bmu2.hall', confirmed=True)
    go(s, 'loc.bmu2.cistern')
    assert s.view().description.id == 'bmu2.cistern.cleared' and 'bmu2.choice.attack_cistern' not in labels(s)
    assert 'loc.bmu2.castellan' in exits(s)


def test_L2_18_forcing_after_the_cistern_is_quiet():
    s = lit_hall()
    go(s, 'loc.bmu2.cistern')
    clear(s, 'bmu2.choice.attack_cistern', 'encounter.bmu2.cistern')
    go(s, 'loc.bmu2.hall')
    go(s, 'loc.bmu2.archive')
    assert next(c for c in s.view().actions if c.label.id == 'bmu2.choice.force_coffer').confirmation is None
    pick(s, 'bmu2.choice.force_coffer')
    assert s.state.mode == 'explore' and s.state.containers['container.bmu2.coffer'].opened_by == 'force'


def test_L2_19_the_coffer_is_picked_with_thieves_tools_and_collected_once():
    s = into_archive()
    gp = s.state.party.currency_gp
    for _ in range(15):
        clock = s.state.elapsed_rounds
        pick(s, 'bmu2.choice.pick_coffer', hero='shade')
        assert s.state.elapsed_rounds == clock + 10
        if s.state.containers['container.bmu2.coffer'].status == 'open':
            break
    assert s.state.containers['container.bmu2.coffer'].opened_by == 'pick'
    assert s.state.mode == 'explore' and s.state.party.currency_gp == gp
    s.collect_container('container.bmu2.coffer', 'shade', expected_revision=s.state.revision)
    assert s.state.party.currency_gp == gp + 90 and potions(s, 'shade') == 1
    unchanged(s, lambda: s.collect_container('container.bmu2.coffer', 'shade', expected_revision=s.state.revision))


def test_L2_19_picking_needs_a_hero_with_thieves_tools():
    s = into_archive()
    unchanged(s, lambda: pick(s, 'bmu2.choice.pick_coffer', hero='ada'))


# ------------------------------------------------------------ binding room (L2-20..22)

def test_L2_20_the_dark_binding_room_offers_nothing_and_rechecks_light():
    s = lit_hall()
    s.light('snuff', 'ember', 'torch', expected_revision=s.state.revision)
    go(s, 'loc.bmu2.ring')
    view = s.view()
    assert view.description.id == 'bmu2.ring.dark'  # DIAGNOSTIC: the oracle forbids attack, chart and take only
    assert not labels(s) & {'bmu2.choice.attack_ring', 'bmu2.choice.chart', 'bmu2.choice.take_notes'}
    assert not listed(s, 'item.bmu2.notes')
    unchanged(s, lambda: pick(s, 'bmu2.choice.attack_ring', confirmed=True))
    unchanged(s, lambda: pick(s, 'bmu2.choice.chart'))
    unchanged(s, lambda: pick(s, 'bmu2.choice.take_notes', hero='ada'))


def test_L2_21_the_ring_is_charted_unfought_and_its_specters_stay():
    s = lit_hall()
    go(s, 'loc.bmu2.ring')
    assert s.view().description.id == 'bmu2.ring.bound' and 'bmu2.notes.found' in paragraphs(s)
    assert {'bmu2.choice.attack_ring', 'bmu2.choice.chart'} <= labels(s)
    assert 'bmu2.choice.take_notes' not in labels(s)
    unchanged(s, lambda: pick(s, 'bmu2.choice.take_notes', hero='ada'))
    chart(s)
    assert s.state.encounters['encounter.bmu2.ring'] == 'unresolved' and s.state.mode == 'explore'
    go(s, 'loc.bmu2.hall')
    assert s.state.mode == 'explore'
    go(s, 'loc.bmu2.ring')
    assert 'bmu2.choice.attack_ring' in labels(s) and s.state.mode == 'explore'


def test_L2_22_winning_the_ring_frees_the_notes_and_their_request():
    s = lit_hall()
    go(s, 'loc.bmu2.ring')
    attack = next(c for c in s.view().actions if c.label.id == 'bmu2.choice.attack_ring')
    assert attack.confirmation.id == 'bmu2.warning.attack_ring'
    start = xp(s)
    pick(s, 'bmu2.choice.attack_ring', confirmed=True)
    assert s.state.mode == 'combat' and s.state.active_encounter == 'encounter.bmu2.ring'
    assert {c.creature.srd_ref for c in s.encounters['encounter.bmu2.ring'].combatants} == {'Specter'}
    win(s, 'encounter.bmu2.ring')
    assert {k: v - start[k] for k, v in xp(s).items()} == {k: 150 for k in start}
    assert s.view().description.id == 'bmu2.ring.cleared' and 'bmu2.choice.attack_ring' not in labels(s)
    assert not s.state.salvage.get('encounter.bmu2.ring')
    assert s.state.quests['quest.bmu2.notes'] == 'unavailable'
    pick(s, 'bmu2.choice.take_notes', hero='ada')
    assert s.state.quests['quest.bmu2.notes'] == 'active' and source_status(s, 'item.bmu2.notes') == 'carried'
    to_gate_and_talk(s)
    gp, start = s.state.party.currency_gp, xp(s)
    view = pick(s, 'bmu2.choice.deliver_notes')
    assert message_ids(view) == ['bmu2.ilvaren.notes'] and s.state.quests['quest.bmu2.notes'] == 'delivered'
    assert s.state.party.currency_gp == gp + 40 and {k: v - start[k] for k, v in xp(s).items()} == {k: 150 for k in start}
    unchanged(s, lambda: pick(s, 'bmu2.choice.deliver_notes'))


# ------------------------------------------------------------ cistern, castellan, workroom (L2-24..27)

def test_L2_24_the_cistern_is_guarded_in_any_light_and_pays_once_without_salvage():
    s = lit_hall()
    s.light('snuff', 'ember', 'torch', expected_revision=s.state.revision)
    go(s, 'loc.bmu2.cistern')
    assert s.state.mode == 'explore' and s.view().description.id == 'bmu2.cistern.guarded'
    assert 'loc.bmu2.castellan' not in exits(s)
    attack = next(c for c in s.view().actions if c.label.id == 'bmu2.choice.attack_cistern')
    assert attack.confirmation.id == 'bmu2.warning.attack_cistern'
    start = xp(s)
    clear(s, 'bmu2.choice.attack_cistern', 'encounter.bmu2.cistern')
    assert {k: v - start[k] for k, v in xp(s).items()} == {k: 175 for k in start}  # 700 party XP
    assert not s.state.salvage.get('encounter.bmu2.cistern')
    assert s.view().description.id == 'bmu2.cistern.cleared' and 'loc.bmu2.castellan' in exits(s)


def test_L2_25_the_castellan_challenges_on_the_first_arrival_only():
    s = lit_hall()
    arrival = castellan_reached(s)
    assert s.state.mode == 'explore' and s.view().description.id == 'bmu2.castellan.guarded'
    first = message_ids(arrival) + message_ids(talk_if(s, 'actor.bmu2.thale'))
    assert first.count('bmu2.thale.challenge') == 1
    assert {'bmu2.choice.attack_castellan', 'bmu2.choice.withdraw'} <= labels(s)
    assert 'bmu2.choice.chart' not in labels(s)
    attack = next(c for c in s.view().actions if c.label.id == 'bmu2.choice.attack_castellan')
    assert attack.confirmation.id == 'bmu2.warning.attack_castellan'
    assert exits(s) == {'loc.bmu2.cistern'}
    pick(s, 'bmu2.choice.withdraw')
    assert s.state.mode == 'explore'
    go(s, 'loc.bmu2.cistern')
    second = message_ids(go(s, 'loc.bmu2.castellan'))
    second += message_ids(talk_if(s, 'actor.bmu2.thale'))
    assert 'bmu2.thale.challenge' not in second and s.view().description.id == 'bmu2.castellan.guarded'


def test_L2_26_the_castellan_victory_pays_once_and_leaves_only_studded_leather():
    s = lit_hall()
    castellan_reached(s)
    talk_if(s, 'actor.bmu2.thale')
    start = xp(s)
    pick(s, 'bmu2.choice.attack_castellan', confirmed=True)
    refs = sorted(c.creature.srd_ref for c in s.encounters['encounter.bmu2.castellan'].combatants)
    assert refs == ['Ghoul', 'Ghoul', 'Wight', 'Zombie', 'Zombie', 'Zombie', 'Zombie']
    win(s, 'encounter.bmu2.castellan')
    assert {k: v - start[k] for k, v in xp(s).items()} == {k: 325 for k in start}  # 1,300 party XP
    assert s.state.salvage['encounter.bmu2.castellan'] == {'studded_leather': 1}
    assert s.view().description.id == 'bmu2.castellan.cleared' and 'loc.bmu2.workroom' in exits(s)


def to_workroom(seed=7):
    s = lit_hall(seed)
    castellan_reached(s)
    talk_if(s, 'actor.bmu2.thale')
    clear(s, 'bmu2.choice.attack_castellan', 'encounter.bmu2.castellan')
    go(s, 'loc.bmu2.workroom')
    return s


def test_L2_27_the_workroom_chest_is_forced_quietly_and_collected_once():
    s = to_workroom()
    assert s.view().description.id == 'bmu2.workroom.lit' and exits(s) == {'loc.bmu2.castellan'}
    chart(s)
    force = next(c for c in s.view().actions if c.label.id == 'bmu2.choice.force_chest')
    assert force.confirmation is None
    gp, clock = s.state.party.currency_gp, s.state.elapsed_rounds
    view = pick(s, 'bmu2.choice.force_chest')
    assert s.state.mode == 'explore' and s.state.elapsed_rounds == clock + 100
    assert 'bmu2.chest.forced' in message_ids(view)
    s.collect_container('container.bmu2.chest', 'dawn', expected_revision=s.state.revision)
    assert s.state.party.currency_gp == gp + 160 and potions(s, 'dawn') == 2
    unchanged(s, lambda: s.collect_container('container.bmu2.chest', 'dawn', expected_revision=s.state.revision))


def test_L2_27_the_chest_can_be_picked_and_the_dark_workroom_hides_it():
    s = to_workroom()
    s.light('snuff', 'ember', 'torch', expected_revision=s.state.revision)
    assert s.view().description.id == 'bmu2.workroom.dark' and not s.view().actions
    unchanged(s, lambda: pick(s, 'bmu2.choice.pick_chest', hero='shade'))
    s.light('ignite', 'ember', 'torch', expected_revision=s.state.revision)
    for _ in range(15):
        pick(s, 'bmu2.choice.pick_chest', hero='shade')
        if s.state.containers['container.bmu2.chest'].status == 'open':
            break
    assert s.state.containers['container.bmu2.chest'].opened_by == 'pick'


# ------------------------------------------------------------ settlements (L2-28..31)

def test_L2_29_partial_report_of_the_descent_and_hall_is_terminal():
    s = session()
    admitted(s)
    descend(s, 'descent')
    chart(s)
    go(s, 'loc.bmu2.hall')
    clear_hall(s)
    light(s)
    chart(s)
    to_gate_and_talk(s)
    assert 'bmu2.choice.report_partial' in labels(s)
    assert not labels(s) & {'bmu2.choice.report_full', 'bmu2.choice.abandon'}
    report = next(c for c in s.view().actions if c.label.id == 'bmu2.choice.report_partial')
    assert report.confirmation.id == 'bmu2.warning.partial'
    unchanged(s, lambda: pick(s, 'bmu2.choice.report_partial'))
    gp = s.state.party.currency_gp
    view = pick(s, 'bmu2.choice.report_partial', confirmed=True)
    assert message_ids(view) == ['bmu2.ilvaren.partial', 'bmu2.ending.partial']
    assert s.state.quests[L2] == 'partial' and s.state.party.currency_gp == gp + 40
    assert xp(s) == {k: 1350 for k in xp(s)}  # 1,025 + 125 (hall) + 200 (partial)
    talk(s, 'actor.bmu.ilvaren')
    assert not labels(s) & {'bmu2.choice.report_full', 'bmu2.choice.report_partial', 'bmu2.choice.abandon'}
    descend(s, 'descent')  # the stair stays open
    assert s.state.location == 'loc.bmu2.descent'


def full_route(s):
    descend(s, 'descent')
    chart(s)
    go(s, 'loc.bmu2.hall')
    clear_hall(s)
    light(s)
    chart(s)
    s.rest('short', expected_revision=s.state.revision)
    s.finish_rest(expected_revision=s.state.revision)
    light(s)  # the hour-long rest burned the torch out
    go(s, 'loc.bmu2.ring')
    chart(s)
    clear(s, 'bmu2.choice.attack_ring', 'encounter.bmu2.ring')
    pick(s, 'bmu2.choice.take_notes', hero='ada')
    go(s, 'loc.bmu2.hall')
    go(s, 'loc.bmu2.cistern')
    clear(s, 'bmu2.choice.attack_cistern', 'encounter.bmu2.cistern')
    chart(s)
    go(s, 'loc.bmu2.castellan')
    talk_if(s, 'actor.bmu2.thale')
    clear(s, 'bmu2.choice.attack_castellan', 'encounter.bmu2.castellan')
    chart(s)
    go(s, 'loc.bmu2.workroom')
    chart(s)
    pick(s, 'bmu2.choice.force_chest')
    s.collect_container('container.bmu2.chest', 'dawn', expected_revision=s.state.revision)
    for place in ('loc.bmu2.castellan', 'loc.bmu2.cistern', 'loc.bmu2.hall', 'loc.bmu2.archive'):
        go(s, place)
    assert s.rest_profile(s.state) is None
    chart(s)
    pick(s, 'bmu2.choice.take_ledger', hero='ember')
    pick(s, 'bmu2.choice.force_coffer')
    s.collect_container('container.bmu2.coffer', 'shade', expected_revision=s.state.revision)


def test_L2_28_L2_31_full_route_reaches_level_four_with_both_writings():
    """All four fights (SYNTHETIC wins), every room charted, both writings delivered."""
    s = session()
    admitted(s)
    gp = s.state.party.currency_gp
    full_route(s)
    to_gate_and_talk(s)
    assert 'bmu2.choice.report_full' in labels(s)
    assert not labels(s) & {'bmu2.choice.report_partial', 'bmu2.choice.abandon'}
    view = pick(s, 'bmu2.choice.report_full')
    assert message_ids(view) == ['bmu2.ilvaren.full', 'bmu2.ilvaren.rubble', 'bmu2.ending.full']
    assert s.state.quests[L2] == 'full'
    talk_if(s, 'actor.bmu.ilvaren')
    pick(s, 'bmu2.choice.deliver_ledger')
    pick(s, 'bmu2.choice.deliver_notes')
    # 500 + 700 + 600 + 1,300 + 2,700 + 600 + 600 = 7,000 party XP; 1,025 → 2,775 each.
    assert xp(s) == {k: 2775 for k in xp(s)}
    assert s.state.party.currency_gp == gp + 120 + 40 + 40 + 90 + 160
    assert sum(potions(s, k) for k in s.state.party.records) == 3
    assert all(v.target_level == 4 for v in advancement_views(s))
    assert all(r.class_level == 3 for r in s.state.party.records.values())  # no assignment
    talk_if(s, 'actor.bmu.ilvaren')
    assert 'bmu2.choice.ask_lower' in labels(s)
    assert not labels(s) & {'bmu2.choice.report_full', 'bmu2.choice.ask_seal'}
    assert message_ids(pick(s, 'bmu2.choice.ask_lower')) == ['bmu2.ilvaren.repeat']
    descend(s)  # stair open; revisits spawn nothing
    assert s.view().description.id == 'bmu2.hall.cleared' and s.state.mode == 'explore'


def test_L2_28_no_rubble_line_without_the_workroom():
    """Full needs all seven rooms, so a full report always includes the workroom;
    the partial route never shows the rubble line (checked in L2-29)."""
    s = session()
    admitted(s)
    descend(s, 'descent')
    chart(s)
    to_gate_and_talk(s)
    view = pick(s, 'bmu2.choice.report_partial', confirmed=True)
    assert 'bmu2.ilvaren.rubble' not in message_ids(view)


def test_L2_30_abandoning_without_charting_pays_nothing_and_deliveries_stay_open():
    s = session()
    admitted(s)
    gp, start = s.state.party.currency_gp, xp(s)
    talk(s, 'actor.bmu.ilvaren')
    assert 'bmu2.choice.abandon' in labels(s)
    assert not labels(s) & {'bmu2.choice.report_full', 'bmu2.choice.report_partial'}
    unchanged(s, lambda: pick(s, 'bmu2.choice.abandon'))
    view = pick(s, 'bmu2.choice.abandon', confirmed=True)
    assert message_ids(view) == ['bmu2.ilvaren.abandoned', 'bmu2.ending.abandoned']
    assert s.state.quests[L2] == 'abandoned' and s.state.party.currency_gp == gp and xp(s) == start
    assert 'fact.bmu2.admitted' in s.state.campaign_facts
    descend(s)
    clear_hall(s)
    light(s)
    go(s, 'loc.bmu2.ring')
    assert 'bmu2.choice.attack_ring' in labels(s)  # still offered after settlement
    go(s, 'loc.bmu2.hall')
    go(s, 'loc.bmu2.archive')
    pick(s, 'bmu2.choice.take_ledger', hero='ada')
    to_gate_and_talk(s)
    assert not labels(s) & {'bmu2.choice.report_full', 'bmu2.choice.report_partial', 'bmu2.choice.abandon'}
    pick(s, 'bmu2.choice.deliver_ledger')
    assert s.state.quests['quest.bmu2.ledger'] == 'delivered' and s.state.quests[L2] == 'abandoned'


def test_L2_30_abandon_is_offered_only_with_nothing_charted():
    s = session()
    admitted(s)
    descend(s, 'descent')
    chart(s)
    to_gate_and_talk(s)
    assert 'bmu2.choice.abandon' not in labels(s)
    unchanged(s, lambda: pick(s, 'bmu2.choice.abandon', confirmed=True))


# ------------------------------------------------------------ concession and rejections (L2-32)

def test_L2_32_level_one_concession_covers_level_two_fights():
    """SYNTHETIC: every hero's arena HP is set to 0 to reach the offer."""
    from models import ConfirmDeploymentAction
    s = session()
    admitted(s)
    descend(s)
    before, rng = s.state, s.rng_state()
    pick(s, 'bmu2.choice.attack_hall', confirmed=True)
    s.combat(ConfirmDeploymentAction(), expected_revision=s.state.revision)
    assert s.view().accept_defeat is None  # not while any hero has HP
    for key in s.state.party.units:
        s._work.game.units[key].hp = 0
    offered = s.view().accept_defeat
    assert offered.label.id == 'bmu.choice.accept_defeat' and offered.confirmation.id == 'bmu.warning.accept_defeat'
    s.accept_defeat(expected_revision=s.state.revision, confirmed=True)
    keep = {'revision': 0, 'messages': []}
    assert s.state.model_copy(update=keep) == before.model_copy(update=keep) and s.rng_state() == rng


def test_contract_rejected_and_stale_intents_change_nothing():
    s = session()
    admitted(s)
    descend(s)
    unchanged(s, lambda: go(s, 'loc.bmu2.archive'))  # hall unresolved
    unchanged(s, lambda: pick(s, 'bmu2.choice.chart'))  # hall unresolved and dark
    for action in s.program.actions:
        if getattr(action, 'trigger', 'player') != 'player':
            unchanged(s, lambda action=action: s.execute(action.id, expected_revision=s.state.revision,
                                                         confirmed=True))
    attack = here_declared(s, 'bmu2.choice.attack_hall')[0]
    unchanged(s, lambda: s.execute(attack.id, expected_revision=s.state.revision - 1, confirmed=True))
    report = next(a for a in s.program.actions if a.label.text_id == 'bmu2.choice.report_full')
    unchanged(s, lambda: s.execute(report.id, expected_revision=s.state.revision))  # not at the gate


def test_contract_every_edge_costs_one_minute_both_ways_and_the_rubble_stair_is_closed():
    s = session()
    admitted(s)
    pairs = {frozenset((r.start, r.end)): r for r in s.program.routes
             if r.start.startswith('loc.bmu2.') or r.end.startswith('loc.bmu2.')}
    assert set(pairs) == {frozenset(p) for p in (
        (CHAPEL, 'loc.bmu2.descent'), ('loc.bmu2.descent', 'loc.bmu2.hall'), ('loc.bmu2.hall', 'loc.bmu2.archive'),
        ('loc.bmu2.hall', 'loc.bmu2.ring'), ('loc.bmu2.hall', 'loc.bmu2.cistern'),
        ('loc.bmu2.cistern', 'loc.bmu2.castellan'), ('loc.bmu2.castellan', 'loc.bmu2.workroom'))}
    assert all(r.duration_rounds == 10 for r in pairs.values())
    rooms = {loc.id: loc for loc in s.program.locations if loc.id.startswith('loc.bmu2.')}
    assert set(rooms) == {f'loc.bmu2.{r}' for r in ROOMS}
    assert rooms['loc.bmu2.descent'].lighting == 'dim'
    assert all(rooms[f'loc.bmu2.{r}'].lighting == 'dark' for r in ROOMS if r != 'descent')


def test_harness_composes_the_selected_raw_candidate():
    import harness
    import undercastle_l2_support as support
    composed = support.districts()
    assert composed[-1] is harness.candidate() and composed[-1].ir.id == 'blackmarsh_undercastle_l2'
    assert not composed[-1].bindings.quest_visibility and not composed[-1].bindings.objectives
