"""Defined causal checks for the Root-composed quiet movement release.

These synthetic authored fixtures use actual creation, first entry, plans,
queued resolvers, Native intervals and transactions; they are not earned-player
or visual acceptance. Movement pp13-14, Reactions p10, Opportunity Attacks p15,
Climbing p178, Speed p188, rules/SRD_CC_v5.2.pdf; see NOTICE.
"""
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


def make_session(*, gallery=False, lighting='bright', native=(11, 7), seed=5, store=None,
                 source_geometry=None):
    """Synthetic source, genuine factory birth/travel; no assigned turn or position."""
    raw = cache_package()
    raw['encounters'][0]['geometry'] = (geometry(gallery=gallery) if source_geometry is None
                                      else source_geometry)
    raw['encounters'][0]['combatants'][0].update(x=native[0], y=native[1], facing='S')
    raw['encounters'][0]['resolution_reward_variants'] = dict(combat='won')
    raw['routes'][0]['duration_rounds'] = 1
    next(row for row in raw['locations'] if row['id'] == 'room')['lighting'] = lighting
    raw['measured_scenes'] = [dict(location='room', encounter='encounter.probe',
        initial_deployment=dict(kind='existing_southern_formation',
            origin=dict(x=6, y=12), support_feet=0))]
    raw['object_placements'] = [dict(object='object.cabinet', location='room',
        encounter='encounter.probe', position=dict(x=5, y=10), footprint_w=1,
        footprint_h=1, support_feet=0, foot_feet=0, body_feet=5, solid=True,
        cover_degree='half', target_sample_offset_feet=5)]
    raw['actions'].append(action('finish.encounter.probe',
        [dict(op='resolve_encounter', encounter='encounter.probe', method='combat')],
        where='room', trigger='combat_resolved', encounter='encounter.probe'))
    ir = validate(raw)
    records = [finalize_character(CharacterDraft(name=key, species_id='human',
        background_id='soldier', class_id=key), character_id=key)
        for key in ('fighter', 'sorcerer', 'cleric', 'rogue')]
    kwargs = dict(catalog=catalog(), rng=random.Random(seed))
    session = (DistrictSession(ir, records, **kwargs) if store is None else
               CampaignSession.create(store, ir, records, **kwargs))
    session.execute('accept', expected_revision=session.state.revision)
    assert 'room' not in session.state.visited_locations
    session.travel('door', expected_revision=session.state.revision)
    assert session._work.game is None and session.state.mode == 'explore'
    assert len(session.state.native_scene_receipts['room'].units) == 1
    return session


def receipt(session, hero='fighter'):
    return next(row for row in session.state.scene_positions['room'].heroes if row.hero_id == hero)


def target(x, y, height=0):
    return QuietGroundTarget(x=x, y=y, z=0, support_feet=height)


def begin(session, destination, hero='fighter'):
    return session.begin_quiet_movement(QuietMoveBegin(type='quiet_move_begin', hero=hero,
        target=destination), expected_revision=session.state.revision)


def ack(session, view, action=None):
    pending, game = view.pending, view.game
    assert pending is not None and not pending.finished
    if action is None:
        if game.pending_decision is not None:
            action = QuietDecide(type='decide', decision_id=game.pending_decision.id,
                                 option_id='skip')
        else:
            assert game.playback is not None
            action = (QuietSettleMove(type='settle_move') if game.playback.kind == 'move'
                      else QuietSettleCombat(type='settle_combat'))
    return session.continue_quiet_movement(QuietMoveContinue(type='quiet_move_continue',
        transaction_id=pending.transaction_id, movement_revision=pending.movement_revision,
        action=action, playback_id=game.playback.id if game.playback else None,
        playback_epoch=game.playback_epoch), expected_revision=session.state.revision)


def drain(session, view):
    for _ in range(128):
        if view is None or view.pending is None:
            return view
        view = ack(session, view)
    raise AssertionError('Quiet movement must reach a real committed boundary')


def snapshot(session):
    return _pin(session._work.state), session.rng_state(), session._work


def test_first_entry_read_and_preexecution_cancel_preserve_real_baseline():
    session = make_session()
    assert (receipt(session).x, receipt(session).y) == (6, 12)
    before = snapshot(session)
    a, b = session.quiet_movement_view(hero='fighter'), session.quiet_movement_view(hero='fighter')
    assert a == b and a.pending is None
    assert target(6, 11) in [row.target for row in a.destinations]
    assert snapshot(session) == before
    view = begin(session, target(6, 11))
    assert view.game.mode == 'explore' and view.game.initiative_order == []
    assert view.game.combat_actions == [] and view.game.deployment_pending is False
    assert snapshot(session) == before  # Playback has not published a new State.
    view = ack(session, view, QuietCancelMove(type='cancel_move', stop=_QuietXY(x=6, y=12)))
    assert view.pending is None and snapshot(session) == before


@pytest.mark.parametrize('destination,rounds', [(target(6, 11), 1), (target(6, 0), 2)])
def test_actual_ground_cost_once_and_retained_positions_without_economy_refill(destination, rounds):
    session = make_session()
    clock, revision = session.state.elapsed_rounds, session.state.revision
    old = session._work.state.party.units['fighter']
    economy = (old.action_available, old.bonus_available, old.movement_remaining,
               old.spell_slots_1, deepcopy(old.feature_uses))
    view = begin(session, destination)
    assert view.game.playback.kind == 'move' and len(view.game.playback.path) >= 2
    drain(session, view)
    row, unit = receipt(session), session._work.state.party.units['fighter']
    assert (row.x, row.y, row.absolute_feet) == (destination.x, destination.y, destination.support_feet)
    assert session.state.elapsed_rounds == clock + rounds
    assert session.state.revision == revision + 1
    assert session._work.game is None
    assert (unit.action_available, unit.bonus_available, unit.movement_remaining,
            unit.spell_slots_1, unit.feature_uses) == economy


def test_actual_interval_uses_original_owned_graph_and_does_not_replace_transaction_work(monkeypatch):
    session = make_session()
    from adventure import district_services as services
    from game_botanical_quiet import current_quiet_geometry_owner
    from game_botanical_scene_elapsed import current_native_elapsed
    original = services.elapse
    observed = []

    def watch(state, rounds, rng, **kwargs):
        work, program = kwargs['work'], kwargs['program']
        quiet = current_quiet_geometry_owner(work, program)
        native = current_native_elapsed(state, rng)
        actor = state.party.units['fighter']
        graph = (work, work.state, work.rng, work.game, state.party.units, state.party.records,
                 actor, state.party.records['fighter'], quiet, native)
        assert work is not session._work and work.state is state and work.rng is rng
        assert quiet.game.units['fighter'] is actor
        assert quiet.game.consumable_stock.characters['fighter'] is state.party.records['fighter']
        assert native.current_game is quiet.game and native.work is work
        result = original(state, rounds, rng, **kwargs)
        after = (work, work.state, work.rng, work.game, state.party.units, state.party.records,
                 actor, state.party.records['fighter'], quiet, native)
        assert all(first is last for first, last in zip(graph, after, strict=True))
        assert quiet.game.units['fighter'] is actor
        observed.append((work, rounds))
        return result

    monkeypatch.setattr(services, 'elapse', watch)  # Observe, execute the original resolver.
    drain(session, begin(session, target(6, 0)))
    assert observed and all(rounds == 1 for _, rounds in observed)
    assert sum(work is session._work for work, _ in observed) == 2  # The final real Work's two intervals.


def test_gallery_crossing_lands_atomic_edge_before_tick_and_preserves_two_round_total(monkeypatch):
    session = make_session(gallery=True)
    drain(session, begin(session, target(3, 8)))
    assert (receipt(session).x, receipt(session).y) == (3, 8)
    clock = session.state.elapsed_rounds
    observed = []
    original = _Execution._tick

    def watch(execution):
        position = execution.current_point()
        before = execution.state.elapsed_rounds
        result = original(execution)
        observed.append((execution.work, position, before))
        return result

    monkeypatch.setattr(_Execution, '_tick', watch)
    choices = session.quiet_movement_view(hero='fighter').destinations
    destination = next(row for row in choices if row.target == target(3, 0, 10))
    assert destination.cost_squares == 12 and destination.duration_rounds == 2
    drain(session, begin(session, destination.target))
    assert session.state.elapsed_rounds == clock + 2
    assert (receipt(session).x, receipt(session).y, receipt(session).absolute_feet) == (3, 0, 10)
    actual = [point for work, point, _ in observed if work is session._work]
    assert len(actual) == 2 and actual[0].y == 2 and actual[0].support_feet == 10
    assert (actual[-1].x, actual[-1].y, actual[-1].support_feet) == (3, 0, 10)


def test_fresh_speed_refuses_only_unaffordable_link_and_keeps_ordinary_ground_moves():
    session = make_session(gallery=True)
    # Diagnostic initial Speed adaptation, no turn/placement/source manipulation.
    session._transaction(session.state.revision,
        lambda work: setattr(work.state.party.units['fighter'], 'movement_max', 4))
    choices = session.quiet_movement_view(hero='fighter').destinations
    assert target(6, 11) in [row.target for row in choices]
    assert not any(row.target.support_feet == 10 for row in choices)
    before = snapshot(session)
    with pytest.raises(ValueError, match='atomic_link_exceeds_actual_speed'):
        begin(session, target(3, 0, 10))
    assert snapshot(session) == before
    drain(session, begin(session, target(6, 11)))


def test_origin_oa_resolves_then_cancel_costs_one_real_round_and_retains_consequences():
    session = make_session(native=(6, 10))  # Same 5ft origin reach, clear of the cabinet.
    before = session.state
    view = begin(session, target(6, 13))
    assert view.game.playback is not None and view.game.playback.kind == 'combat'
    assert snapshot(session)[0] == _pin(before)  # Actual resolver staged, no premature publication.
    # Settle the real attack/its offered defensive decisions. If it actually
    # incapacitates, final interrupted settlement already pays the same floor.
    for _ in range(16):
        if view.pending is None or view.game.playback is not None and view.game.playback.kind == 'move':
            break
        view = ack(session, view)
    else:
        raise AssertionError('Actual origin OA did not reach an acknowledgement boundary')
    if view.pending is not None:
        view = ack(session, view, QuietCancelMove(type='cancel_move', stop=_QuietXY(x=6, y=12)))
    assert view.pending is None
    assert session.state.elapsed_rounds == before.elapsed_rounds + 1
    assert (receipt(session).x, receipt(session).y) == (6, 12)
    assert session.rng_state() != random.Random(5).getstate()


def test_strict_inputs_reject_paths_costs_bools_and_unjoined_actions():
    valid = dict(type='quiet_move_begin', hero='fighter',
                 target=dict(kind='ground', x=6, y=11, z=0, support_feet=0))
    for extra in ('path', 'duration_rounds', 'speed', 'source', 'game'):
        with pytest.raises(ValidationError):
            QuietMoveBegin.model_validate({**valid, extra: 1})
    for invalid in (True, -1, 1.5):
        value = deepcopy(valid)
        value['target']['x'] = invalid
        with pytest.raises(ValidationError):
            QuietMoveBegin.model_validate(value)
    with pytest.raises(ValidationError):
        QuietMoveContinue.model_validate(dict(type='quiet_move_continue', transaction_id='test',
            movement_revision=0, action=dict(type='end_turn', unit_id='fighter')))


def test_stale_private_revision_epoch_and_baseline_are_no_spend():
    session = make_session()
    view = begin(session, target(6, 11))
    baseline, capsule = snapshot(session), session._pending_quiet_movement
    arguments = dict(type='quiet_move_continue', transaction_id=view.pending.transaction_id,
        movement_revision=view.pending.movement_revision, action=QuietSettleMove(type='settle_move'),
        playback_id=view.game.playback.id, playback_epoch=view.game.playback_epoch)
    for override, error in ((dict(movement_revision=100), 'stale_pending_revision'),
            (dict(playback_id=100000), 'stale_playback'), (dict(playback_epoch='stale'), 'stale_playback')):
        with pytest.raises(ValueError, match=error):
            session.continue_quiet_movement(QuietMoveContinue(**{**arguments, **override}),
                expected_revision=session.state.revision)
        assert snapshot(session) == baseline and session._pending_quiet_movement is capsule
    session._pending_quiet_movement = replace(capsule, baseline=deepcopy(capsule.baseline))
    with pytest.raises(ValueError, match='original_committed_baseline_changed'):
        session.continue_quiet_movement(QuietMoveContinue(**arguments),
            expected_revision=session.state.revision)
    assert snapshot(session) == baseline


def test_pending_replay_hash_tampering_cannot_admit_an_equal_body_or_commit():
    session = make_session()
    view = begin(session, target(6, 11))
    baseline = snapshot(session)
    capsule = session._pending_quiet_movement
    forged = replace(capsule.steps[0], signature='0' * 64)
    session._pending_quiet_movement = replace(capsule, steps=(forged,))
    with pytest.raises(ValueError, match='replay_prefix_changed'):
        ack(session, view)
    assert snapshot(session) == baseline


def test_equal_pending_copy_has_no_registration_and_no_movement_permission(monkeypatch):
    session = make_session()
    original = _Execution.validate_move
    refused = []

    def watch(execution, pending, **kwargs):
        duplicate = deepcopy(pending)
        assert duplicate == pending and duplicate is not pending
        assert original(execution, duplicate, **kwargs) is False
        refused.append(duplicate)
        return original(execution, pending, **kwargs)

    monkeypatch.setattr(_Execution, 'validate_move', watch)
    drain(session, begin(session, target(6, 11)))
    assert refused and (receipt(session).x, receipt(session).y) == (6, 11)


def test_pending_operation_blocks_unrelated_transactions_optional_cancel_and_lifecycle():
    session = make_session()
    view = begin(session, target(6, 11))
    before = snapshot(session)
    for mutate in (lambda: session.require_no_object_round(),
                   lambda: session.cancel(expected_revision=session.state.revision),
                   lambda: session.travel('door', expected_revision=session.state.revision)):
        with pytest.raises(ValueError, match='finish_current_movement_first'):
            mutate()
        assert snapshot(session) == before
    drain(session, view)


def test_failed_publication_retains_exact_baseline_and_pending_trace_for_retry(monkeypatch):
    session = make_session()
    view = begin(session, target(6, 11))
    before, capsule = snapshot(session), session._pending_quiet_movement
    original = session._before_publish

    def fail(work):
        raise OSError('diagnostic publication failure')

    monkeypatch.setattr(session, '_before_publish', fail)
    with pytest.raises(OSError, match='publication failure'):
        ack(session, view)
    assert snapshot(session) == before and session._pending_quiet_movement is capsule
    monkeypatch.setattr(session, '_before_publish', original)
    drain(session, ack(session, view))
    assert (receipt(session).x, receipt(session).y) == (6, 11)


def test_source_darkness_is_projected_in_quiet_frame_and_no_light_is_not_daylight():
    session = make_session(lighting='dark')
    view = session.quiet_movement_view(hero='fighter')
    # All four diagnostic heroes are human, with no carried light activated.
    assert not any(unit.id == 'enemy' for unit in view.game.units)
    assert target(6, 11) in [row.target for row in view.destinations]


def test_owned_pack_light_and_fuel_spend_the_actual_two_rounds_once():
    from srd.carried_light import PACK_LIGHTS
    session = make_session()
    record = session.state.party.records['fighter']
    pack = next(item.id for item in record.carried if 'torch' in PACK_LIGHTS.get(item.id, {}))
    session.light('unpack', 'fighter', pack, expected_revision=session.state.revision)
    session.equip('fighter', 'main_hand', 'torch', expected_revision=session.state.revision)
    session.light('ignite', 'fighter', 'torch', expected_revision=session.state.revision)
    before = session.state
    drain(session, begin(session, target(6, 0)))
    assert session.state.elapsed_rounds == before.elapsed_rounds + 2
    assert session.state.party.records['fighter'].light_state['fuel']['torch'] == (
        before.party.records['fighter'].light_state['fuel']['torch'] - 2)
    assert session.state.party.records['fighter'].carried == before.party.records['fighter'].carried


def test_dispatch_accepts_typed_quiet_intents_and_keeps_actual_campaign_revision():
    # Real campaign dispatcher/schema definition, not HTTP or visual evidence.
    import campaign_api_models as models
    from campaign_api import dispatch
    session = make_session()
    revision = session.state.revision
    request = models.IntentRequest.model_validate(dict(revision=revision,
        intent=dict(type='quiet_move_begin', hero='fighter',
                    target=dict(kind='ground', x=6, y=11, z=0, support_feet=0))))
    dispatch(session, request)
    assert session.state.revision == revision
    drain(session, session.quiet_movement_view())
    assert session.state.revision == revision + 1


def test_completed_movement_is_saved_by_actual_store_and_resumed_from_committed_receipt(tmp_path):
    store = CampaignStore(tmp_path)
    session = make_session(store=store)
    drain(session, begin(session, target(6, 11)))
    record = store.get(session.instance_id)
    assert record.snapshot.state.scene_positions['room'] == session.state.scene_positions['room']
    # Parent owns separate-process and named-load acceptance; an in-process
    # durable record read alone must never be labelled restart acceptance.
    assert record.snapshot.state.elapsed_rounds == session.state.elapsed_rounds


@pytest.mark.parametrize('publication_failure', [False, True])
def test_actual_origin_oa_then_elapsed_terminal_defeat_commits_once_and_keeps_store_boundary(
        tmp_path, monkeypatch, publication_failure):
    """Explicit damage-state fixture; the actual OA and death-save rolls decide.

    Dropping to 0 Hit Points / Death Saving Throws pp17-18 and Opportunity
    Attacks p15, rules/SRD_CC_v5.2.pdf. No native ability or dice result is added.
    This proves a terminal boundary and its ordinary checkpoint guard, not an
    earned casualty route, a new recovery policy or separate-process restart.
    """
    from adventure import district_services as services
    from game_botanical_quiet import current_quiet_geometry_owner
    from game_botanical_scene_elapsed import current_native_elapsed
    from srd.dice import Dice
    original_elapse = services.elapse
    observed = []

    def watch(state, rounds, rng, **kwargs):
        work, program = kwargs['work'], kwargs['program']
        quiet = current_quiet_geometry_owner(work, program)
        if quiet is None:
            return original_elapse(state, rounds, rng, **kwargs)
        native = current_native_elapsed(state, rng)
        assert native is not None
        graph = (work, state, rng, work.game, state.party.units, state.party.records,
                 tuple(state.party.units.values()), tuple(state.party.records.values()))
        before_hp = tuple(unit.hp for unit in state.party.units.values())
        result = original_elapse(state, rounds, rng, **kwargs)
        assert work.state is state and work.rng is rng and work.game is graph[3]
        assert state.party.units is graph[4] and state.party.records is graph[5]
        assert all(a is b for a, b in zip(graph[6], state.party.units.values(), strict=True))
        assert all(a is b for a, b in zip(graph[7], state.party.records.values(), strict=True))
        assert native.current_game is quiet.game and native.work is work
        observed.append((work, rounds, before_hp, state.mode, state.elapsed_rounds))
        return result

    monkeypatch.setattr(services, 'elapse', watch)  # Observe; execute the real service.
    # Natural misses and a natural-20 death save remain real. Search a bounded
    # deterministic seed set for the casualty outcome instead of forcing rolls.
    for seed in range(1, 33):
        store = CampaignStore(tmp_path / str(seed))
        session = make_session(native=(6, 10), seed=seed, store=store)

        def casualties(work):
            frame = current_quiet_geometry_owner(work, session.program).game
            for key, unit in work.state.party.units.items():
                amount = unit.hp - 1 if key == 'fighter' else unit.hp + unit.hp_max
                frame._hurt(unit, amount, Dice(work.rng))
            services._sync_hp(work.state)

        session._transaction(session.state.revision, casualties)
        assert session.state.mode == 'explore'
        assert session.state.party.units['fighter'].hp == 1
        assert all(unit.dead for key, unit in session.state.party.units.items() if key != 'fighter')
        before, baseline = session.state, snapshot(session)
        view = begin(session, target(6, 13))
        assert view.game.playback.kind == 'combat'  # Genuine origin departure trigger.
        original_publish = session._before_publish
        rejected = []

        def publish(work):
            if publication_failure and work.state.mode == 'defeated' and not rejected:
                rejected.append(work)
                raise OSError('diagnostic terminal publication failure')
            return original_publish(work)

        monkeypatch.setattr(session, '_before_publish', publish)
        try:
            drain(session, view)
        except OSError as error:
            assert str(error) == 'diagnostic terminal publication failure'
            assert publication_failure and snapshot(session) == baseline
            assert session._pending_quiet_movement is not None
            stored = store.get(session.instance_id).snapshot.state
            assert stored.elapsed_rounds == before.elapsed_rounds and stored.mode == 'explore'
            drain(session, session.quiet_movement_view())
        if session.state.mode == 'defeated':
            break
    else:
        raise AssertionError('Bounded actual OA/death-save seeds produced no terminal casualty')

    assert session.state.elapsed_rounds == before.elapsed_rounds + 1
    assert session.state.revision == before.revision + 1
    assert all(unit.hp <= 0 or unit.dead for unit in session.state.party.units.values())
    assert all(record.hp == session.state.party.units[key].hp
               for key, record in session.state.party.records.items())
    assert (receipt(session).x, receipt(session).y) == (6, 12)  # Actual origin OA stopped movement.
    assert session.state.native_scene_receipts['room'].elapsed_rounds == session.state.elapsed_rounds
    assert session._pending_quiet_movement is None and session._work.game is None
    assert session.quiet_movement_view() is None
    final = [row for row in observed if row[0] is session._work]
    assert len(final) == 1 and final[0][1] == 1 and final[0][3] == 'defeated'
    assert all(hp <= 0 for hp in final[0][2])  # Actual attack downed the final survivor before elapsed.
    assert bool(rejected) is publication_failure
    durable = store.get(session.instance_id).snapshot.state
    assert durable.mode == 'defeated' and durable.elapsed_rounds == session.state.elapsed_rounds
    assert durable.party == session.state.party
    assert durable.scene_positions == session.state.scene_positions
    assert durable.native_scene_receipts == session.state.native_scene_receipts
    session.require_no_object_round()  # The terminal operation released its pending fence.
    unchanged = snapshot(session)
    with pytest.raises(ValueError, match='defeat_checkpoint_required'):
        session.restore_precombat(expected_revision=session.state.revision)
    assert snapshot(session) == unchanged  # Quiet movement never manufactures a combat checkpoint.


def fear_transit_geometry():
    """Authored narrow strips admit the real small heroes and large native body."""
    open_cells = {(6, y) for y in range(15)}
    open_cells |= {(x, y) for x in range(7, 15) for y in (6, 7)}
    open_cells |= {(14, y) for y in range(6, 13)}
    open_cells |= {(x, 12) for x in range(6, 15)}
    open_cells |= {(x, y) for x in range(6, 9) for y in (13, 14)}
    open_cells.add((5, 10))  # Real cabinet placement remains on authored floor.
    return dict(profile='uniform-stand-surfaces-v1',
        surfaces=[dict(x=x, y=y, height_feet=0) for x, y in sorted(open_cells)],
        blocked_cells=[dict(x=x, y=y) for x in range(15) for y in range(15)
                       if (x, y) not in open_cells], ceiling_feet=None, climb_links=[])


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


def two_link_carry_geometry():
    """Synthetic 10ft ridge: two real 25ft atomic edges, then 5ft tail.

    This is a diagnostic geometry fixture, not a new Blackmarsh route or source
    amendment. It uses the existing typed/authored atomic-link engine primitive.
    """
    result = geometry(gallery=True)
    # The full raised row and north boundary walls require both links. The
    # northern floor stays at 0ft within the released 0/10ft, 20ft-ceiling shape.
    for row in result['surfaces']:
        row['height_feet'] = 10 if row['y'] == 2 else 0
    result['climb_links'] = [dict(id=f'carry.{y}', footprint=1,
        start=dict(x=3, y=y), end=dict(x=3, y=y-1), swept_columns=[3],
        vertical_feet=10, horizontal_feet=5, normal_cost_feet=25,
        climb_cost_feet=15, bidirectional=True) for y in (3, 2)]
    return result


def carry_fixture(seed, store=None):
    """Normal creation/entry/walk; explicit low-HP damage setup, no ability grant."""
    from adventure import district_services as services
    from game_botanical_quiet import current_quiet_geometry_owner
    from srd.carried_light import PACK_LIGHTS
    from srd.dice import Dice
    session = make_session(seed=seed, store=store, source_geometry=two_link_carry_geometry())
    drain(session, begin(session, target(3, 3)))
    record = session.state.party.records['fighter']
    pack = next(item.id for item in record.carried if 'torch' in PACK_LIGHTS.get(item.id, {}))
    session.light('unpack', 'fighter', pack, expected_revision=session.state.revision)
    session.equip('fighter', 'main_hand', 'torch', expected_revision=session.state.revision)
    session.light('ignite', 'fighter', 'torch', expected_revision=session.state.revision)

    def low_hp(work):
        game = current_quiet_geometry_owner(work, session.program).game
        for key, unit in work.state.party.units.items():
            amount = unit.hp - 1 if key == 'fighter' else unit.hp + unit.hp_max
            game._hurt(unit, amount, Dice(work.rng))
        services._sync_hp(work.state)

    session._transaction(session.state.revision, low_hp)
    assert (receipt(session).x, receipt(session).y) == (3, 3)
    assert session.state.party.units['fighter'].hp == 1
    assert all(unit.dead for key, unit in session.state.party.units.items() if key != 'fighter')
    return session


def install_carry_damage_probe(monkeypatch):
    """Adversarial damage primitive at a genuine Native phase; no invented spell.

    The actual source has no demonstrated movable timed-effect cause for this
    all-down boundary. This callback tests debt/ownership/publication invariants
    with original _hurt, Dice, Native phases/death saves, fuel and clock. It is
    explicitly not an authored ability or earned-player acceptance.
    """
    from game import GameSession
    from game_botanical_quiet_movement import _CURRENT
    from srd.dice import Dice
    from adventure import district_services as services
    original_status, original_save, original_elapse = (GameSession._status_tick,
        GameSession._native_death_save, services.elapse)
    damage, saves, intervals = [], [], []

    def status(game, side, *, end=False, unit_id=None):
        current = _CURRENT.get()
        if (current is not None and current.game is game and current.native.processing
                and not end and side == 'player' and current.meter.elapsed == 0
                and current.meter.distance == 10 and current.actor.hp == 1):
            assert (current.actor.position.x, current.actor.position.y) == (3, 1)
            assert current.current_point().support_feet == 0
            assert [row.cost for row in current.completed_costs] == [5., 5.]
            assert current.speed() == 6
            game._hurt(current.actor, 1, Dice(current.rng))
            assert current.actor.hp == 0 and not current.actor.dead
            damage.append(current.work)
        return original_status(game, side, end=end, unit_id=unit_id)

    def death_save(game, unit, dice):
        current = _CURRENT.get()
        result = original_save(game, unit, dice)
        if current is not None and current.game is game and unit is current.actor:
            saves.append((current.work, current.native.round_end, result, unit.hp))
        return result

    def elapsed(state, rounds, rng, **kwargs):
        current = _CURRENT.get()
        start, rng_start = state.elapsed_rounds, rng.getstate()
        point = (current.current_point() if current is not None
                 and current.meter.distance == 10 else None)
        result = original_elapse(state, rounds, rng, **kwargs)
        if current is not None and current.meter.distance == 10:
            assert current.work is kwargs['work'] and current.state is state and current.rng is rng
            assert current.native.current_game is current.game is current.work.game
            assert current.game.units['fighter'] is current.actor
            assert current.native.clock == state.elapsed_rounds == start + 1 and rounds == 1
            assert current.game._pending is None and not current.game._playback_queue
            # The real interval may select defeat. Preserve its validated point
            # and check the actual unmoved ground body without reopening actions.
            assert (current.actor.position.x, current.actor.position.y) == (point.x, point.y)
            assert current.actor.movement_mode == 'ground' and current.actor.flight_altitude_feet == 0
            intervals.append((current.work, state.mode, current.actor.hp, start,
                state.elapsed_rounds, rng_start, rng.getstate(), point))
        return result

    monkeypatch.setattr(GameSession, '_status_tick', status)
    monkeypatch.setattr(GameSession, '_native_death_save', death_save)
    monkeypatch.setattr(services, 'elapse', elapsed)
    return damage, saves, intervals


@pytest.mark.parametrize('recovery', [False, True])
@pytest.mark.parametrize('publication_failure', [False, True])
def test_completed_two_atomic_links_settle_all_owed_native_rounds_before_terminal_publication(
        tmp_path, monkeypatch, recovery, publication_failure):
    """Actual all-down + natural20 branches; diagnostic primitive, not ability proof.

    Death Saving Throws pp17-18, rules/SRD_CC_v5.2.pdf; see NOTICE. The first
    interval's original damage downs the last survivor after completed 50ft;
    the second actual death save decides recovery. No remaining tail moves.
    """
    damage, saves, intervals = install_carry_damage_probe(monkeypatch)
    for seed in range(1, 129):
        session = carry_fixture(seed, CampaignStore(tmp_path / str(seed)))
        before, baseline = session.state, snapshot(session)
        view = begin(session, target(3, 0))
        original_publish, rejected = session._before_publish, []

        def publish(work):
            result = [row for row in saves if row[0] is work and row[2] is not None]
            actual_recovery = any('rolls 20 on a death save and regains' in row[2] for row in result)
            if publication_failure and actual_recovery is recovery and not rejected:
                rejected.append(work)
                raise OSError('diagnostic carry publication failure')
            return original_publish(work)

        monkeypatch.setattr(session, '_before_publish', publish)
        try:
            drain(session, view)
        except OSError as error:
            assert str(error) == 'diagnostic carry publication failure'
            assert snapshot(session) == baseline and session._pending_quiet_movement is not None
            stored = session._store.get(session.instance_id).snapshot.state
            assert stored == before
            drain(session, session.quiet_movement_view())
        final_saves = [row for row in saves if row[0] is session._work and row[2] is not None]
        actual_recovery = any('rolls 20 on a death save and regains' in row[2] for row in final_saves)
        if actual_recovery is recovery:
            break
    else:
        raise AssertionError('Bounded genuine RNG/death-save search did not cover requested carry outcome')
    actual = [row for row in intervals if row[0] is session._work]
    assert len(actual) == 2 and sum(work is session._work for work in damage) == 1
    assert actual[0][1:3] == ('explore', 0)  # Terminal selection deferred, actual HP retained.
    assert actual[1][1:3] == (('explore', 1) if recovery else ('defeated', 0))
    assert actual[0][4] == actual[1][3] and actual[-1][4] == before.elapsed_rounds + 2
    assert actual[1][5] != actual[1][6]  # Actual second-interval death-save RNG consumption.
    assert len(final_saves) == 1 and final_saves[0][1] == before.elapsed_rounds + 2
    assert all((row[7].x, row[7].y, row[7].support_feet) == (3, 1, 0) for row in actual)
    assert (receipt(session).x, receipt(session).y, receipt(session).absolute_feet) == (3, 1, 0)
    assert session.state.elapsed_rounds == before.elapsed_rounds + 2
    assert session.state.revision == before.revision + 1
    assert session.state.mode == ('explore' if recovery else 'defeated')
    assert session.state.party.units['fighter'].hp == int(recovery)
    assert session.state.party.records['fighter'].light_state['fuel']['torch'] == (
        before.party.records['fighter'].light_state['fuel']['torch'] - 2)
    assert session.state.native_scene_receipts['room'].elapsed_rounds == session.state.elapsed_rounds
    assert session._pending_quiet_movement is None and session._work.game is None
    assert bool(rejected) is publication_failure
    durable = session._store.get(session.instance_id).snapshot.state
    assert durable == session.state


@pytest.mark.parametrize('fault', ['scope_copy', 'foreign_work', 'extra_interval', 'remaining_route'])
def test_elapsed_carry_scope_refuses_copies_foreign_work_and_unowed_interval(monkeypatch, fault):
    import game_botanical_quiet_movement as quiet
    install_carry_damage_probe(monkeypatch)
    session = carry_fixture(4)
    baseline = snapshot(session)
    original = quiet.defer_completed_quiet_cost_terminal
    attempts = []

    def corrupt(native, simulation, endpoint, rounds):
        scope = quiet._SETTLEMENT.get()
        assert scope is not None and quiet._CURRENT.get()._settlement is scope
        assert not quiet._CURRENT.get().movable()  # Actual all-down body, even while mode remains explore.
        if fault == 'extra_interval':
            if attempts:
                return original(native, simulation, endpoint, rounds)
            from adventure.district_services import elapse_party_and_fuel
            attempts.append(scope)
            # Execute an actual unowed interval on the unpublished original
            # graph. Its genuine new marker/clock must fail the live scope.
            return elapse_party_and_fuel(scope.state, 1, scope.rng)
        if fault == 'remaining_route':
            attempts.append(scope)
            current = quiet._CURRENT.get()
            assert (current.actor.position.x, current.actor.position.y) == (3, 1)
            # Actual HP blocks physical scheduling; reentrant elapsed is refused.
            return current.schedule()
        replacement = replace(scope, **({'work': deepcopy(scope.work)} if fault == 'foreign_work' else {}))
        token = quiet._SETTLEMENT.set(replacement)
        attempts.append(replacement)
        try:
            return original(native, simulation, endpoint, rounds)
        finally:
            quiet._SETTLEMENT.reset(token)

    monkeypatch.setattr(quiet, 'defer_completed_quiet_cost_terminal', corrupt)
    view = begin(session, target(3, 0))
    with pytest.raises(ValueError, match='actual_completed_cost_settlement_required|actual_unsettled_interval_required|actual_completed_quiet_defeat_required'):
        drain(session, view)
    assert snapshot(session) == baseline
    assert session._pending_quiet_movement is not None
    assert quiet._CURRENT.get() is None and quiet._SETTLEMENT.get() is None
    assert original(None, None, 100000, 1) is False  # Detached/equal data cannot authorize any phase.
    assert attempts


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


def paid_retained_quiet_top():
    """Frozen SupportFlight paid_top chain, actual aftermath then quiet hydration.

    Inherits its labelled synthetic XP/diagnostic entry, real sequential L5
    advancement, genuine Draconic Fly access/cast/payment and physical landing.
    No raw top reference/altitude grants or substitute portable party maps.
    """
    from test_bm28_support_flight import paid_top
    from adventure.district_combat import collect_aftermath
    from srd.dice import Dice
    session, work, game, caster, actor = paid_top()
    game._end_concentration(caster.id)
    enemy = game.units['enemy']
    game._hurt(enemy, enemy.hp + enemy.hp_max, Dice(work.rng))
    game._check_combat_over()
    collect_aftermath(session.program, work.state, game, work=work)
    assert work.state.mode == 'explore'  # Selected by actual aftermath, never assigned.
    callback = next(row for row in session.program.actions if row.trigger == 'combat_resolved'
                    and row.encounter == work.state.active_encounter)
    session._effects(work, callback.resolution.result, None)
    work.state.used_actions.add(callback.id)
    work.state.active_encounter, work.game = None, None  # Retire the actually resolved combat.
    row = receipt(session)
    assert (row.x, row.y, row.absolute_feet) == (5, 10, 5) and row.object_support is not None
    assert session.state.party.units['sorcerer'].spell_slots_3 < session.state.party.units['sorcerer'].spell_slots_3_max
    return session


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
