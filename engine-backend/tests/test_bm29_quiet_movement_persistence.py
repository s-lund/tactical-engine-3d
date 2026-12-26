"""Split companion suite for ``test_bm29_quiet_movement.py`` (parallel verify balance; 0 dropped tests)."""
from copy import deepcopy
from dataclasses import replace
import random

import pytest
from pydantic import ValidationError

from adventure.district import DistrictSession
from adventure.campaign import CampaignSession
from adventure.campaign_store import CampaignStore
from game_botanical_quiet_movement import (
    QuietMoveBegin, QuietMoveContinue, QuietGroundTarget, QuietSettleMove,
    QuietSettleCombat, QuietCancelMove, QuietDecide, _QuietXY, _Execution,
    _pin,
)
from models import CharacterDraft
from srd.character import finalize_character
from test_bm26b_contract import geometry
from test_candidate import action, catalog
from test_candidate_v8 import cache_package, validate

from test_bm29_quiet_movement import (
    ack,
    begin,
    carry_fixture,
    drain,
    fear_transit_geometry,
    install_carry_damage_probe,
    make_session,
    paid_retained_quiet_top,
    receipt,
    snapshot,
    target,
    two_link_carry_geometry,
)


def test_completed_movement_is_saved_by_actual_store_and_resumed_from_committed_receipt(tmp_path):
    store = CampaignStore(tmp_path)
    session = make_session(store=store)
    drain(session, begin(session, target(6, 11)))
    record = store.get(session.instance_id)
    assert record.snapshot.state.scene_positions['room'] == session.state.scene_positions['room']
    # Parent owns separate-process and named-load acceptance; an in-process
    # durable record read alone must never be labelled restart acceptance.
    assert record.snapshot.state.elapsed_rounds == session.state.elapsed_rounds


def test_actual_native_fear_retreat_rechecks_new_ally_transit_threat_and_retains_prefix(monkeypatch):
    """Typed Fear state fixture; original Native interval physically moves the OA observer.

    Fear p130 / Frightened p182 and Opportunity Attacks p15,
    rules/SRD_CC_v5.2.pdf. This supplies an explicit initial status carrier,
    not spell access, a paid cast, new monster ability or an OA permission flag.
    """
    from adventure import district_services as services
    from adventure.botanical_volume_navigation import volume_ground_frame
    from game_botanical_quiet import current_quiet_geometry_owner
    from game_botanical_quiet_movement import _transit_interrupts_supported
    from game_c5_fear import FEAR_ABILITY
    session = make_session(native=(11, 6), source_geometry=fear_transit_geometry())
    # Genuine quiet moves retain their actual receipts; no body is teleported.
    caster_destination = target(14, 6)
    drain(session, begin(session, caster_destination, hero='sorcerer'))
    caster = receipt(session, 'sorcerer')
    assert (caster.x, caster.y) == (14, 9)  # The corner reveals the native observer.
    drain(session, begin(session, caster_destination, hero='sorcerer'))
    drain(session, begin(session, target(6, 5), hero='cleric'))
    assert (receipt(session, 'sorcerer').x, receipt(session, 'sorcerer').y) == (14, 6)
    assert (receipt(session, 'cleric').x, receipt(session, 'cleric').y) == (6, 5)

    def fear_state(work):
        frame = current_quiet_geometry_owner(work, session.program).game
        caster, observer = frame.units['sorcerer'], frame.units['enemy']
        frame._begin_concentration(caster, FEAR_ABILITY, [observer])
        frame._add_status(caster, observer, 'fear', ['frightened'], concentration=True, slot=3)

    session._transaction(session.state.revision, fear_state)
    before = session.state
    original_elapse = services.elapse
    physical = []

    def watch(state, rounds, rng, **kwargs):
        quiet = current_quiet_geometry_owner(kwargs['work'], kwargs['program'])
        observer = quiet.game.units['enemy']
        start = observer.position.model_copy(deep=True)
        result = original_elapse(state, rounds, rng, **kwargs)
        frame = volume_ground_frame(quiet.game, state.party.units['fighter'])
        unsupported = not _transit_interrupts_supported(quiet.game,
            state.party.units['fighter'], frame, [(6, 6), (6, 5), (6, 4)])
        hits = quiet.game._botanical_opportunity_hits(state.party.units['fighter'],
            [(6, 6), (6, 5), (6, 4)], list(quiet.game.units.values()))
        physical.append((kwargs['work'], start, observer.position.model_copy(deep=True), unsupported, hits))
        return result

    monkeypatch.setattr(services, 'elapse', watch)  # Observe the real Fear retreat and real current OA query.
    view = begin(session, target(6, 0))
    assert view.pending.completed_cost_squares == 0
    drain(session, view)
    assert session.state.mode == 'explore' and session.state.elapsed_rounds == before.elapsed_rounds + 1
    assert session.state.revision == before.revision + 1
    assert (receipt(session).x, receipt(session).y) == (6, 6)
    assert (receipt(session, 'cleric').x, receipt(session, 'cleric').y) == (6, 5)
    final = [row for row in physical if row[0] is session._work]
    assert len(final) == 1 and final[0][1] != final[0][2]
    assert (final[0][2].x, final[0][2].y) == (7, 6)
    assert final[0][3] and final[0][4] and final[0][4][0][0] == 1
    assert session._pending_quiet_movement is None and session._work.game is None
    native = session.state.native_scene_receipts['room']
    assert (native.units[0].position.x, native.units[0].position.y) == (7, 6)
    assert native.elapsed_rounds == session.state.elapsed_rounds


def test_terminal_mode_edit_without_completed_service_phase_has_no_capture_authority():
    session = make_session()
    before = snapshot(session)

    def forged(work):
        # An arbitrary mode edit cannot stand in for a genuine elapsed/death
        # outcome, even inside the original quiet transaction and Game.
        work.state.mode = 'defeated'

    with pytest.raises(ValueError, match='actual_completed_quiet_defeat_required'):
        session._transaction(session.state.revision, forged)
    assert snapshot(session) == before


def test_actual_origin_oa_then_adversarial_slow_carrier_rechecks_current_full_prefix(monkeypatch):
    """Real OA, adversarial supported Slow carrier primitive; no Spider Slow grant.

    This tests the validator seam. It does not claim a current monster applies
    Slow; actual supported-effect dynamic Speed integration remains a hold.
    """
    from game_botanical_quiet_movement import _Execution
    original, seen = _Execution.validate_move, []

    def slowed(current, pending, **kwargs):
        if current.oa_seen and pending.path == [(3, 3), (3, 2)] and current.actor.hp > 0:
            current.actor.mastery_marks.append(dict(kind='slow', source='adversarial_fixture', ends=1))
            assert current.speed() == 4  # Existing actual effective_speed primitive.
            assert current.plan.edges[pending.first].cost_squares == 5
            result = original(current, pending, **kwargs)
            assert result is False
            seen.append(current.work)
            return result
        return original(current, pending, **kwargs)

    monkeypatch.setattr(_Execution, 'validate_move', slowed)
    for seed in range(1, 65):
        session = make_session(gallery=True, native=(4, 3), seed=seed)
        drain(session, begin(session, target(3, 3)))
        baseline, position = session.state, receipt(session)
        view = begin(session, target(3, 2, 10))
        assert view.game.playback.kind == 'combat'
        drain(session, view)
        if any(work is session._work for work in seen):
            break
    else:
        raise AssertionError('Bounded genuine OA rolls did not leave a conscious actor for the Speed guard')
    assert seen and any(work is session._work for work in seen)
    assert (receipt(session).x, receipt(session).y, receipt(session).absolute_feet) == (
        position.x, position.y, position.absolute_feet)
    assert session.state.elapsed_rounds == baseline.elapsed_rounds + 1  # Resolved origin OA, zero step.


@pytest.mark.parametrize('cost', [2, 3])
def test_paid_retained_top_egress_full_cost_must_fit_fresh_speed_in_plan_view_begin_and_revalidate(
        monkeypatch, cost):
    """Grid Entering a Square p13, rules/SRD_CC_v5.2.pdf; see NOTICE.

    Prone/Speed/terrain below are explicitly adversarial initial primitives,
    not granted abilities or an earned effect route. Actual top provenance is
    the frozen paid SupportFlight chain and ordinary aftermath/quiet hydration.
    """
    from game_botanical_object_support import current_object_support
    from game_botanical_support_egress import plan_support_egress, revalidate_support_egress
    from game_botanical_quiet import current_quiet_geometry_owner
    session = paid_retained_quiet_top()
    original_init = _Execution.__init__

    def init(current, *args, **kwargs):
        original_init(current, *args, **kwargs)
        current.actor.conditions.append('prone')  # Adversarial uncommitted Crawling fixture.
        if cost == 3:
            current.game.difficult_terrain.add((4, 10))  # Explicit terrain primitive fixture.

    monkeypatch.setattr(_Execution, '__init__', init)

    def initial(work):
        actor = work.state.party.units['fighter']
        actor.movement_max = 1  # Diagnostic fresh Speed, not an earned reduction.

    session._transaction(session.state.revision, initial)
    before = snapshot(session)
    view = session.quiet_movement_view(hero='fighter')
    assert target(4, 10) not in [row.target for row in view.destinations]
    assert snapshot(session) == before
    with pytest.raises(ValueError, match='actual_fresh_speed_required'):
        begin(session, target(4, 10))
    assert snapshot(session) == before
    assert getattr(session, '_pending_quiet_movement', None) is None

    def exactly_enough(work):
        work.state.party.units['fighter'].movement_max = cost

    session._transaction(session.state.revision, exactly_enough)
    view = session.quiet_movement_view(hero='fighter')
    choice = next(row for row in view.destinations if row.target == target(4, 10))
    assert choice.cost_squares == cost and choice.duration_rounds == 1

    def pure_revalidation(work):
        game = current_quiet_geometry_owner(work, session.program).game
        actor = work.state.party.units['fighter']
        actor.conditions.append('prone')  # This speculative fixture does not bypass committed standing.
        if cost == 3:
            game.difficult_terrain.add((4, 10))
        plan = plan_support_egress(game, actor, (4, 10))
        assert plan.cost_squares == cost and current_object_support(game, actor).top_feet == 5
        actor.movement_max = 1  # Adversarial interrupt primitive, no fictional monster Slow.
        unchanged, rng = deepcopy((work.state, game.units, game._botanical_object_supports)), work.rng.getstate()
        with pytest.raises(ValueError, match='actual_fresh_speed_required'):
            revalidate_support_egress(game, actor, plan)
        assert (work.state, game.units, game._botanical_object_supports) == unchanged
        assert work.rng.getstate() == rng and current_object_support(game, actor).top_feet == 5
        actor.movement_max = cost

    session._transaction(session.state.revision, pure_revalidation)
    before = session.state
    actor = before.party.units['fighter']
    economy = (actor.action_available, actor.bonus_available, actor.reaction_available,
               actor.movement_remaining, actor.spell_slots_3)
    drain(session, begin(session, target(4, 10)))
    row, actor = receipt(session), session.state.party.units['fighter']
    assert (row.x, row.y, row.absolute_feet) == (4, 10, 0) and row.object_support is None
    assert session.state.elapsed_rounds == before.elapsed_rounds + 1
    assert actor.hp == before.party.units['fighter'].hp  # Actual5ft fall, no damage.
    assert (actor.action_available, actor.bonus_available, actor.reaction_available,
            actor.movement_remaining, actor.spell_slots_3) == economy
