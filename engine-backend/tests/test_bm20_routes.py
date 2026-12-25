"""BM20: seeded routes for every BM19 paper route of the lower works.

Hand-authored level-two development fixture (candidate v5), composed after the
registered opening and blackmarsh_undercastle@3. `win` is a labelled SYNTHETIC
probe used where a fight is not the subject; real fights and the exact
creatures are in test_bm20_creatures.py. Rules: Gameplay Toolbox → Traps →
Poisoned Darts; Equipment → Lock, Iron Spikes; Resting → Short Rest;
rules/SRD_CC_v5.2.pdf; see NOTICE.
"""
import pytest

from adventure.district import IntentError
from adventure.district_progression import advancement_views
from undercastle_l2_support import (DARTS, act, admitted, back_to_gate, clear_hall, descend, go, hp, level_one, light,
                                    offered, promote, search_until, session, talk, win)

L2 = 'quest.bmu2.chart'


def xp(s):
    return {key: r.xp for key, r in s.state.party.records.items()}


def journal(s):
    return {q.id for q in s.view().quests}


def message_ids(view):
    return [m.id for m in view.messages]


def lit_hall(seed=7):
    s = session(seed)
    admitted(s)
    descend(s)
    clear_hall(s)
    light(s)
    return s


def buy_spikes(s):
    go(s, 'loc.bm.harbor')
    go(s, 'loc.bmu.dax')
    s.buy('shop.bmu.dax', 'iron_spikes_10', 'ada', expected_revision=s.state.revision)
    go(s, 'loc.bm.harbor')
    go(s, 'loc.bmu.gate')


def unchanged(s, action):
    before, rng = s.state, s.rng_state()
    with pytest.raises((IntentError, ValueError)):
        action()
    assert s.state == before and s.rng_state() == rng


# ------------------------------------------------------------ the offer

def test_no_offer_after_level_one_was_abandoned():
    s = session()
    level_one(s, 'abandoned')
    talk(s, 'actor.bmu.ilvaren')
    assert 'action.bmu2.ask_seal' not in offered(s)
    assert s.state.quests[L2] == 'unavailable' and L2 not in journal(s)


def test_no_offer_until_the_chapel_is_charted_even_after_settling():
    s = session()
    level_one(s, 'uncharted')
    assert s.state.quests['quest.bmu.chart'] == 'partial' and 'observation.bmu.chapel' not in s.state.facts
    talk(s, 'actor.bmu.ilvaren')
    assert 'action.bmu2.ask_seal' not in offered(s)
    for place in ('loc.bmu.stair', 'loc.bmu.ossuary', 'loc.bmu.chapel'):
        go(s, place)
    act(s, 'action.bmu.chart_chapel')
    for place in ('loc.bmu.ossuary', 'loc.bmu.stair', 'loc.bmu.gate'):
        go(s, place)
    talk(s, 'actor.bmu.ilvaren')
    assert 'action.bmu2.ask_seal' in offered(s)


def test_leaving_undecided_keeps_the_offer_and_the_journal_hides_the_writings():
    s = session()
    level_one(s)
    promote(s)
    talk(s, 'actor.bmu.ilvaren')
    view = act(s, 'action.bmu2.ask_seal')
    assert message_ids(view) == ['bmu2.ilvaren.offer'] and s.state.quests[L2] == 'offered'
    assert L2 in journal(s) and not journal(s) & {'quest.bmu2.ledger', 'quest.bmu2.notes'}
    act(s, 'action.bmu.leave_gate')
    assert s.state.quests[L2] == 'offered' and s.state.dialogue_actor is None
    talk(s, 'actor.bmu.ilvaren')
    assert 'action.bmu2.accept_commission' in offered(s) and 'action.bmu2.ask_seal' not in offered(s)


@pytest.mark.parametrize('level,warned', [(2, True), (3, False)])
def test_novice_warning_before_acceptance(level, warned):
    s = session()
    level_one(s)
    promote(s, level=level)
    talk(s, 'actor.bmu.ilvaren')
    act(s, 'action.bmu2.ask_seal')
    view = act(s, 'action.bmu2.accept_commission')
    expected = ['bmu2.ilvaren.warning_novice', 'bmu2.ilvaren.accepted'] if warned else ['bmu2.ilvaren.accepted']
    assert message_ids(view) == expected
    assert 'fact.bmu2.admitted' in s.state.campaign_facts and s.state.quests[L2] == 'active'


def test_admission_unseals_the_chapel_and_opens_the_broken_stair():
    s = session()
    level_one(s)
    for place in ('loc.bmu.stair', 'loc.bmu.ossuary', 'loc.bmu.chapel'):
        go(s, place)
    view = s.view()
    assert view.description.id == 'bmu.chapel.after_departed'
    assert 'loc.bmu2.descent' not in {e.destination for e in view.exits}
    for place in ('loc.bmu.ossuary', 'loc.bmu.stair', 'loc.bmu.gate'):
        go(s, place)
    promote(s)
    talk(s, 'actor.bmu.ilvaren')
    act(s, 'action.bmu2.ask_seal')
    act(s, 'action.bmu2.accept_commission')
    for place in ('loc.bmu.stair', 'loc.bmu.ossuary', 'loc.bmu.chapel'):
        go(s, place)
    view = s.view()
    assert view.description.id == 'bmu2.chapel.unsealed'
    exit_ = next(e for e in view.exits if e.destination == 'loc.bmu2.descent')
    assert exit_.label.id == 'bmu2.name.descent' and exit_.duration_rounds == 10


# ------------------------------------------------------------ descent and hall

def test_descent_is_charted_without_light_and_withdrawal_starts_nothing():
    s = session()
    admitted(s)
    descend(s, 'descent')
    assert s.view().description.id == 'bmu2.descent.description'
    clock = s.state.elapsed_rounds
    act(s, 'action.bmu2.chart_descent')
    assert 'observation.bmu2.descent' in s.state.facts and s.state.elapsed_rounds == clock + 10
    assert 'action.bmu2.chart_descent' not in offered(s)  # once only
    assert s.rest_profile(s.state) is None
    go(s, 'loc.bmu2.hall')
    assert s.view().description.id == 'bmu2.hall.guarded'
    assert offered(s) == {'action.bmu2.attack_hall', 'action.bmu2.withdraw_hall'}
    unchanged(s, lambda: act(s, 'action.bmu2.attack_hall'))  # confirmation required
    before = s.state
    act(s, 'action.bmu2.withdraw_hall')
    assert s.state.mode == 'explore' and s.state.encounters['encounter.bmu2.hall'] == 'unresolved'
    assert s.state.model_copy(update={'revision': 0}) == before.model_copy(update={'revision': 0})


def test_hall_victory_opens_three_exits_a_short_rest_and_skeleton_salvage():
    s = session()
    admitted(s)
    descend(s)
    assert {e.destination for e in s.view().exits} == {'loc.bmu2.descent'}
    unchanged(s, lambda: s.rest('short', expected_revision=s.state.revision))
    start = xp(s)
    clear_hall(s)
    assert s.state.encounters['encounter.bmu2.hall'] == 'combat'
    assert {k: v - start[k] for k, v in xp(s).items()} == {k: 125 for k in start}  # 500 party XP
    assert s.state.salvage['encounter.bmu2.hall'] == {'shortbow': 6, 'shortsword': 6}
    view = s.view()
    assert view.description.id == 'bmu2.hall.cleared'
    assert {e.destination for e in view.exits} == {'loc.bmu2.descent', 'loc.bmu2.archive', 'loc.bmu2.ring',
                                                   'loc.bmu2.cistern'}
    profile = s.rest_profile(s.state)
    assert profile.short_rest and profile.long_rest_gp is None
    unchanged(s, lambda: s.rest('long', expected_revision=s.state.revision))
    clock = s.state.elapsed_rounds
    s.rest('short', expected_revision=s.state.revision)
    assert s.state.elapsed_rounds == clock + 600 and s.state.short_rest_heroes


# ------------------------------------------------------------ the dart passage

def test_unsearched_crossings_fire_three_times_then_the_tubes_are_empty():
    s = lit_hall(seed=11)
    fired = []
    for destination in ('loc.bmu2.archive', 'loc.bmu2.hall', 'loc.bmu2.archive'):
        before = hp(s)
        view = go(s, destination)
        losses = {key: before[key] - after for key, after in hp(s).items()}
        damage = {loss for loss in losses.values() if loss}
        # Darts and each dart's 1d6 are rolled once per firing: every hero who
        # fails takes the same amount (1–18); a success takes nothing.
        assert len(damage) <= 1 and all(1 <= d <= 18 for d in damage)
        fired.append(message_ids(view))
        assert s.state.mode == 'explore'
    assert fired[0] == fired[1] == ['bmu2.darts.fire']
    assert fired[2] == ['bmu2.darts.fire', 'bmu2.darts.empty']
    record = s.state.traps[DARTS]
    assert record.status == 'inert' and record.triggers == 3
    before = hp(s)
    view = go(s, 'loc.bmu2.hall')
    assert message_ids(view) == [] and hp(s) == before and s.state.traps[DARTS].triggers == 3


def test_search_then_wedge_from_the_hall_makes_the_crossing_safe():
    s = session()
    admitted(s)
    buy_spikes(s)
    descend(s)
    clear_hall(s)
    light(s)
    search_until(s, 'action.bmu2.search_darts_hall')
    assert set(s.state.traps[DARTS].found) == {'holes', 'plate'}
    assert message_ids(s.view()) == ['bmu2.search.found']
    exit_ = next(e for e in s.view().exits if e.destination == 'loc.bmu2.archive')
    assert exit_.confirmation.id == 'bmu2.warning.darts_cross'
    unchanged(s, lambda: go(s, 'loc.bmu2.archive'))  # confirmation required while armed and found
    spikes = sum(i.qty for i in s.state.party.records['ada'].carried if i.id == 'iron_spikes')
    view = act(s, 'action.bmu2.wedge_darts_hall')
    assert message_ids(view) == ['bmu2.darts.wedged'] and s.state.traps[DARTS].status == 'disarmed'
    assert sum(i.qty for i in s.state.party.records['ada'].carried if i.id == 'iron_spikes') == spikes - 1
    before = hp(s)
    view = go(s, 'loc.bmu2.archive')
    assert message_ids(view) == [] and hp(s) == before and s.state.traps[DARTS].triggers == 0
    assert not offered(s) & {'action.bmu2.wedge_darts_archive', 'action.bmu2.plug_darts_archive'}


def test_cross_unsearched_then_search_and_plug_from_the_archive():
    s = lit_hall(seed=5)
    go(s, 'loc.bmu2.archive')
    assert s.state.traps[DARTS].triggers == 1 and s.state.traps[DARTS].status == 'armed'
    search_until(s, 'action.bmu2.search_darts_archive')
    clock = s.state.elapsed_rounds
    view = act(s, 'action.bmu2.plug_darts_archive')  # no item, no roll, ten authored minutes
    assert message_ids(view) == ['bmu2.darts.plugged'] and s.state.elapsed_rounds == clock + 100
    assert s.state.traps[DARTS].status == 'disarmed'
    before = hp(s)
    go(s, 'loc.bmu2.hall')
    assert hp(s) == before and s.state.traps[DARTS].triggers == 1
    assert not offered(s) & {'action.bmu2.wedge_darts_hall', 'action.bmu2.plug_darts_hall'}


def test_darkness_hides_the_archive_and_refuses_light_actions():
    s = lit_hall(seed=5)
    go(s, 'loc.bmu2.archive')
    s.light('snuff', 'ember', 'torch', expected_revision=s.state.revision)
    view = s.view()
    assert view.description.id == 'bmu2.archive.dark' and not view.paragraphs
    assert not offered(s)
    unchanged(s, lambda: act(s, 'action.bmu2.chart_archive'))
    unchanged(s, lambda: act(s, 'action.bmu2.search_darts_archive'))


# ------------------------------------------------------------ containers

def into_archive(seed=5):
    s = lit_hall(seed)
    go(s, 'loc.bmu2.archive')
    return s


def test_the_coffer_lock_is_picked_with_thieves_tools_and_collected_once():
    s = into_archive()
    assert s.view().description.id == 'bmu2.archive.lit'
    gp = s.state.party.currency_gp
    for _ in range(12):
        act(s, 'action.bmu2.pick_coffer', hero='shade')
        if s.state.containers['container.bmu2.coffer'].status == 'open':
            break
    assert s.state.containers['container.bmu2.coffer'].opened_by == 'pick'
    assert 'bmu2.coffer.contents' in {p.id for p in s.view().paragraphs}
    s.collect_container('container.bmu2.coffer', 'shade', expected_revision=s.state.revision)
    assert s.state.party.currency_gp == gp + 90
    assert sum(1 for i in s.state.party.records['shade'].stash if i.id == 'item.potion_healing') == 1
    unchanged(s, lambda: s.collect_container('container.bmu2.coffer', 'shade', expected_revision=s.state.revision))


def test_forcing_the_coffer_previews_noise_and_fights_the_cistern_in_the_archive():
    s = into_archive()
    choice = next(a for a in s.view().actions if a.id == 'action.bmu2.force_coffer')
    assert choice.confirmation.id == 'bmu2.warning.force_coffer'
    unchanged(s, lambda: act(s, 'action.bmu2.force_coffer'))
    before = s.state
    act(s, 'action.bmu2.force_coffer', confirmed=True)
    assert s.state.mode == 'combat' and s.state.active_encounter == 'encounter.bmu2.cistern'
    assert s._work.checkpoint[0].elapsed_rounds == before.elapsed_rounds  # checkpoint precedes forcing
    win(s, 'encounter.bmu2.cistern')
    assert s.state.encounters['encounter.bmu2.cistern'] == 'combat' and s.state.location == 'loc.bmu2.archive'
    assert s.state.containers['container.bmu2.coffer'].status == 'open'


def test_forcing_after_the_cistern_is_quiet_has_no_noise():
    s = lit_hall()
    go(s, 'loc.bmu2.cistern')
    act(s, 'action.bmu2.attack_cistern', confirmed=True)
    win(s, 'encounter.bmu2.cistern')
    go(s, 'loc.bmu2.hall')
    go(s, 'loc.bmu2.archive')
    choice = next(a for a in s.view().actions if a.id == 'action.bmu2.force_coffer')
    assert choice.confirmation is None
    act(s, 'action.bmu2.force_coffer')
    assert s.state.mode == 'explore' and s.state.containers['container.bmu2.coffer'].opened_by == 'force'


def test_the_workroom_chest_is_forced_quietly():
    s = lit_hall()
    go(s, 'loc.bmu2.cistern')
    act(s, 'action.bmu2.attack_cistern', confirmed=True)
    win(s, 'encounter.bmu2.cistern')
    go(s, 'loc.bmu2.castellan')
    talk(s, 'actor.bmu2.thale')
    act(s, 'action.bmu2.attack_castellan', confirmed=True)
    win(s, 'encounter.bmu2.castellan')
    go(s, 'loc.bmu2.workroom')
    assert s.view().description.id == 'bmu2.workroom.lit'
    choice = next(a for a in s.view().actions if a.id == 'action.bmu2.force_chest')
    assert choice.confirmation is None
    gp = s.state.party.currency_gp
    act(s, 'action.bmu2.force_chest')
    assert s.state.mode == 'explore'
    s.collect_container('container.bmu2.chest', 'dawn', expected_revision=s.state.revision)
    assert s.state.party.currency_gp == gp + 160
    assert sum(1 for i in s.state.party.records['dawn'].stash if i.id == 'item.potion_healing') == 2


# ------------------------------------------------------------ fights and writings

def test_castellan_challenges_once_and_leaves_only_studded_leather():
    s = lit_hall()
    go(s, 'loc.bmu2.cistern')
    act(s, 'action.bmu2.attack_cistern', confirmed=True)
    win(s, 'encounter.bmu2.cistern')
    assert s.state.salvage['encounter.bmu2.cistern'] == {}
    go(s, 'loc.bmu2.castellan')
    assert s.view().description.id == 'bmu2.castellan.guarded'
    assert message_ids(talk(s, 'actor.bmu2.thale')) == ['bmu2.thale.challenge']
    assert offered(s) == {'action.bmu2.attack_castellan', 'action.bmu2.withdraw_castellan'}
    assert message_ids(talk(s, 'actor.bmu2.thale')) == []  # first arrival only
    act(s, 'action.bmu2.attack_castellan', confirmed=True)
    win(s, 'encounter.bmu2.castellan')
    assert s.state.salvage['encounter.bmu2.castellan'] == {'studded_leather': 1}
    assert s.view().description.id == 'bmu2.castellan.cleared'
    assert 'loc.bmu2.workroom' in {e.destination for e in s.view().exits}


def test_binding_room_needs_light_to_attack_and_its_notes_need_the_fight():
    s = lit_hall()
    s.light('snuff', 'ember', 'torch', expected_revision=s.state.revision)
    go(s, 'loc.bmu2.ring')
    assert s.view().description.id == 'bmu2.ring.dark' and not offered(s)
    unchanged(s, lambda: act(s, 'action.bmu2.attack_ring', confirmed=True))  # the backend rechecks light
    s.light('ignite', 'ember', 'torch', expected_revision=s.state.revision)
    view = s.view()
    assert view.description.id == 'bmu2.ring.bound' and 'bmu2.notes.found' in {p.id for p in view.paragraphs}
    assert offered(s) == {'action.bmu2.attack_ring', 'action.bmu2.withdraw_ring', 'action.bmu2.chart_ring'}
    act(s, 'action.bmu2.chart_ring')  # from the threshold, fight unresolved
    assert 'observation.bmu2.ring' in s.state.facts
    unchanged(s, lambda: act(s, 'action.bmu2.take_notes_first'))
    act(s, 'action.bmu2.attack_ring', confirmed=True)
    win(s, 'encounter.bmu2.ring')
    assert s.view().description.id == 'bmu2.ring.cleared'
    assert 'quest.bmu2.notes' not in journal(s)
    act(s, 'action.bmu2.take_notes_first')
    assert s.state.quests['quest.bmu2.notes'] == 'active' and 'quest.bmu2.notes' in journal(s)
    assert s.state.sources['source.bmu2.notes'].status == 'carried'


def test_ledger_request_starts_on_the_first_pickup_and_survives_a_return_to_the_stand():
    s = into_archive()
    assert 'bmu2.ledger.found' in {p.id for p in s.view().paragraphs}
    assert 'quest.bmu2.ledger' not in journal(s)
    act(s, 'action.bmu2.take_ledger_first')
    assert s.state.quests['quest.bmu2.ledger'] == 'active' and 'quest.bmu2.ledger' in journal(s)
    s.leave_source('source.bmu2.ledger', expected_revision=s.state.revision)
    assert s.state.sources['source.bmu2.ledger'].status == 'available'
    assert 'action.bmu2.take_ledger_first' not in offered(s)
    act(s, 'action.bmu2.take_ledger_again')
    assert s.state.sources['source.bmu2.ledger'].status == 'carried'
    for place in ('loc.bmu2.hall', 'loc.bmu2.descent', 'loc.bmu.chapel', 'loc.bmu.ossuary', 'loc.bmu.stair',
                  'loc.bmu.gate'):
        go(s, place, confirmed=True)
    gp, start = s.state.party.currency_gp, xp(s)
    talk(s, 'actor.bmu.ilvaren')
    view = act(s, 'action.bmu2.deliver_ledger')
    assert message_ids(view) == ['bmu2.ilvaren.ledger'] and s.state.quests['quest.bmu2.ledger'] == 'delivered'
    assert s.state.party.currency_gp == gp + 40
    assert {k: v - start[k] for k, v in xp(s).items()} == {k: 150 for k in start}


# ------------------------------------------------------------ settlements

def chart(s, room):
    act(s, f'action.bmu2.chart_{room}')
    assert f'observation.bmu2.{room}' in s.state.facts


def test_partial_report_of_the_descent_and_hall():
    s = session()
    admitted(s)
    descend(s, 'descent')
    chart(s, 'descent')
    go(s, 'loc.bmu2.hall')
    clear_hall(s)
    light(s)
    chart(s, 'hall')
    back_to_gate(s)
    talk(s, 'actor.bmu.ilvaren')
    assert {'action.bmu2.report_partial'} <= offered(s) and 'action.bmu2.report_full' not in offered(s)
    unchanged(s, lambda: act(s, 'action.bmu2.report_partial'))
    gp = s.state.party.currency_gp
    view = act(s, 'action.bmu2.report_partial', confirmed=True)
    assert message_ids(view) == ['bmu2.ilvaren.partial', 'bmu2.ending.partial']
    assert s.state.quests[L2] == 'partial' and s.state.party.currency_gp == gp + 40
    assert xp(s) == {k: 1350 for k in xp(s)}  # 1,025 + 125 (hall) + 200 (partial)


def test_full_route_reaches_level_four_with_both_writings():
    """All four fights (SYNTHETIC wins), every room charted, both writings delivered."""
    s = session()
    admitted(s)
    gp = s.state.party.currency_gp
    descend(s, 'descent')
    chart(s, 'descent')
    go(s, 'loc.bmu2.hall')
    clear_hall(s)
    light(s)
    chart(s, 'hall')
    s.rest('short', expected_revision=s.state.revision)
    s.finish_rest(expected_revision=s.state.revision)
    light(s)  # the hour-long rest burned the torch out
    go(s, 'loc.bmu2.ring')
    chart(s, 'ring')
    act(s, 'action.bmu2.attack_ring', confirmed=True)
    win(s, 'encounter.bmu2.ring')
    act(s, 'action.bmu2.take_notes_first')
    go(s, 'loc.bmu2.hall')
    go(s, 'loc.bmu2.cistern')
    act(s, 'action.bmu2.attack_cistern', confirmed=True)
    win(s, 'encounter.bmu2.cistern')
    chart(s, 'cistern')
    go(s, 'loc.bmu2.castellan')
    talk(s, 'actor.bmu2.thale')
    act(s, 'action.bmu2.attack_castellan', confirmed=True)
    win(s, 'encounter.bmu2.castellan')
    chart(s, 'castellan')
    go(s, 'loc.bmu2.workroom')
    chart(s, 'workroom')
    act(s, 'action.bmu2.force_chest')
    s.collect_container('container.bmu2.chest', 'dawn', expected_revision=s.state.revision)
    for place in ('loc.bmu2.castellan', 'loc.bmu2.cistern', 'loc.bmu2.hall'):
        go(s, place)
    go(s, 'loc.bmu2.archive')
    assert s.rest_profile(s.state) is None
    chart(s, 'archive')
    act(s, 'action.bmu2.take_ledger_first')
    act(s, 'action.bmu2.force_coffer')
    s.collect_container('container.bmu2.coffer', 'shade', expected_revision=s.state.revision)
    back_to_gate(s)
    talk(s, 'actor.bmu.ilvaren')
    assert 'action.bmu2.report_full' in offered(s) and 'action.bmu2.report_partial' not in offered(s)
    view = act(s, 'action.bmu2.report_full')
    assert message_ids(view) == ['bmu2.ilvaren.full', 'bmu2.ilvaren.rubble', 'bmu2.ending.full']
    act(s, 'action.bmu2.deliver_ledger')
    act(s, 'action.bmu2.deliver_notes')
    # 500 + 700 + 600 + 1,300 + 2,700 + 600 + 600 = 7,000 party XP; 1,025 → 2,775 each.
    assert xp(s) == {k: 2775 for k in xp(s)}
    assert s.state.party.currency_gp == gp + 120 + 40 + 40 + 90 + 160
    assert all(view.target_level == 4 for view in advancement_views(s))
    talk(s, 'actor.bmu.ilvaren')
    assert 'action.bmu2.ask_lower' in offered(s) and not offered(s) & {'action.bmu2.report_full', 'action.bmu2.ask_seal'}
    assert message_ids(act(s, 'action.bmu2.ask_lower')) == ['bmu2.ilvaren.repeat']


def test_abandoning_without_charting_pays_nothing_and_deliveries_stay_open():
    s = session()
    admitted(s)
    gp, start = s.state.party.currency_gp, xp(s)
    talk(s, 'actor.bmu.ilvaren')
    assert 'action.bmu2.abandon' in offered(s)
    view = act(s, 'action.bmu2.abandon', confirmed=True)
    assert message_ids(view) == ['bmu2.ilvaren.abandoned', 'bmu2.ending.abandoned']
    assert s.state.quests[L2] == 'abandoned' and s.state.party.currency_gp == gp and xp(s) == start
    # Terminal states never reopen; the stair stays open and the ledger can still be delivered.
    descend(s)
    clear_hall(s)
    light(s)
    go(s, 'loc.bmu2.archive')
    act(s, 'action.bmu2.take_ledger_first')
    back_to_gate(s)
    talk(s, 'actor.bmu.ilvaren')
    assert not offered(s) & {'action.bmu2.report_full', 'action.bmu2.report_partial', 'action.bmu2.abandon'}
    act(s, 'action.bmu2.deliver_ledger')
    assert s.state.quests['quest.bmu2.ledger'] == 'delivered' and s.state.quests[L2] == 'abandoned'


def test_rejected_and_stale_intents_change_nothing():
    s = session()
    admitted(s)
    descend(s)
    unchanged(s, lambda: go(s, 'loc.bmu2.archive'))  # hall unresolved
    unchanged(s, lambda: act(s, 'action.bmu2.chart_hall'))
    unchanged(s, lambda: act(s, 'action.bmu2.resolve_hall'))  # engine callback only
    unchanged(s, lambda: s.execute('action.bmu2.attack_hall', expected_revision=s.state.revision - 1,
                                   confirmed=True))
    unchanged(s, lambda: act(s, 'action.bmu2.report_full'))  # not at the gate


def test_level_one_concession_covers_level_two_fights():
    """@3 declares Accept defeat with campaign scope; level two declares none.
    SYNTHETIC: every hero's arena HP is set to 0 to reach the offer."""
    from models import ConfirmDeploymentAction
    s = session()
    admitted(s)
    descend(s)
    before, rng = s.state, s.rng_state()
    act(s, 'action.bmu2.attack_hall', confirmed=True)
    s.combat(ConfirmDeploymentAction(), expected_revision=s.state.revision)
    assert s.view().accept_defeat is None
    for key in s.state.party.units:
        s._work.game.units[key].hp = 0
    offer = s.view().accept_defeat
    assert offer.label.id == 'bmu.choice.accept_defeat' and offer.confirmation.id == 'bmu.warning.accept_defeat'
    s.accept_defeat(expected_revision=s.state.revision, confirmed=True)
    assert s.state.model_copy(update={'revision': 0, 'messages': []}) == before.model_copy(
        update={'revision': 0, 'messages': []})
    assert s.rng_state() == rng
