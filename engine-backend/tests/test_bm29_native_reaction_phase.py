"""Actual reaction-phase diagnostics for the joined Quiet/Native runtime.

Reactions p10, Opportunity Attacks p15, Death Saving Throws pp17-18,
rules/SRD_CC_v5.2.pdf; NOTICE. Synthetic initial authored fixtures, actual
resolvers/owners/transactions; no earned, persistence or visual acceptance.
"""
from collections import Counter
from copy import deepcopy
import random
import sqlite3

import pytest

from adventure import district_services as services
from game import GameSession
from game_botanical_quiet import current_quiet_geometry_owner
from game_botanical_scene_elapsed import NativeElapsedOwner, current_native_elapsed
from srd.dice import Dice
from srd.opportunity import can_make_opportunity
from test_bm29_native_scene_elapsed import (
    actual_cast, complete, elapse, native, source_session,
    start_combat, combat_until, combat_step,
)
from test_bm29_quiet_movement import (
    make_session, begin, ack, drain, target, snapshot,
)
from game_botanical_quiet_movement import QuietCancelMove, _QuietXY


ECONOMY = ('action_available', 'bonus_available', 'movement_remaining',
           'spell_slots_1', 'spell_slots_2', 'spell_slots_3', 'feature_uses')


def economy(unit):
    return {key: deepcopy(getattr(unit, key)) for key in ECONOMY}


def actual_origin_attempt(session):
    """Resolve the real origin OA; cancel only its unexecuted physical tail."""
    view = begin(session, target(6, 13))
    assert view.game.playback is not None and view.game.playback.kind == 'combat'
    for _ in range(16):
        if view.pending is None or view.game.playback is not None and view.game.playback.kind == 'move':
            break
        view = ack(session, view)
    else:
        raise AssertionError('Actual origin OA did not settle')
    if view.pending is not None:
        view = ack(session, view, QuietCancelMove(type='cancel_move', stop=_QuietXY(x=6, y=12)))
    assert view.pending is None
    return view


def test_actual_origin_oa_is_spent_then_recovers_only_at_owned_elapsed_start(monkeypatch):
    # Choose initial RNG, not an attack result. A real natural1 first OA keeps
    # this level1 diagnostic actor eligible for a second actual attempt.
    for seed in range(1, 129):
        # The spider's full 2x2 body stays east of the cabinet at (5, 10).
        session = make_session(native=(6, 10), seed=seed)
        expected = random.Random()
        expected.setstate(session.rng_state())
        if expected.randint(1, 20) == 1:
            break
    else:
        raise AssertionError('No bounded initial natural1 fixture')
    observed = []
    original = services.elapse

    def watch(state, rounds, rng, **kwargs):
        quiet = current_quiet_geometry_owner(kwargs['work'], kwargs['program'])
        actor = quiet.game.units['enemy']
        assert actor.reaction_available is False  # The real OA already resolved.
        before = economy(actor)
        result = original(state, rounds, rng, **kwargs)
        assert actor.reaction_available is True
        assert economy(actor) == before  # No Action/Bonus/movement/slot/use reset.
        observed.append((kwargs['work'], state.elapsed_rounds))
        return result

    monkeypatch.setattr(services, 'elapse', watch)
    before = snapshot(session)
    first_clock = session.state.elapsed_rounds
    a, b = session.quiet_movement_view(), session.quiet_movement_view()
    assert a == b and snapshot(session) == before
    actual_origin_attempt(session)
    first_work = session._work
    assert session.state.elapsed_rounds == first_clock + 1
    assert session.state.native_scene_receipts['room'].units[0].reaction_available is True
    assert session.state.party.units['fighter'].hp > 0
    after = snapshot(session)
    session.quiet_movement_view()
    assert snapshot(session) == after
    actual_origin_attempt(session)  # A second genuine OA spends the recovered use.
    second_work = session._work
    assert session.state.elapsed_rounds == first_clock + 2
    assert [(work, clock) for work, clock in observed if work is first_work] == [(first_work, first_clock + 1)]
    assert [(work, clock) for work, clock in observed if work is second_work] == [(second_work, first_clock + 2)]


@pytest.mark.parametrize('portable', [False, True])
def test_current_portable_foreign_and_untimed_bodies_start_once_without_other_refills(monkeypatch, portable):
    session = source_session(two_rooms=not portable)
    if portable:
        session.travel(session.program.routes[0].id, expected_revision=session.state.revision)
        assert session.state.location == 'hub' and session.state.native_scene_receipts.keys() == {'room'}
    phases = []
    original = GameSession._native_death_save

    def observe(game, unit, dice):
        # The active transaction owns its own original Work, not session._work.
        from game_botanical_scene_elapsed import _game_owner
        owner = _game_owner(game)
        if owner is not None and owner.processing:
            assert game.units[unit.id] is unit
            assert unit is owner.units()[unit.id]
            assert not unit.concentrating_ability and not unit.status_sources and not unit.timed_conditions
            phases.append((owner.work, owner.round_end, unit.id, game is owner.party_simulation,
                           economy(unit), unit))
        return original(game, unit, dice)

    monkeypatch.setattr(GameSession, '_native_death_save', observe)
    rng = session.rng_state() if hasattr(session, 'rng_state') else session._work.rng.getstate()
    clock = session.state.elapsed_rounds
    elapse(session, 2)
    rows = [row for row in phases if row[0] is session._work]
    expected_ids = set(session.state.party.units) | {
        unit.id for receipt in session.state.native_scene_receipts.values() for unit in receipt.units}
    assert Counter((round_end, uid) for _, round_end, uid, *_ in rows) == Counter(
        (end, uid) for end in (clock + 1, clock + 2) for uid in expected_ids)
    assert all(economy(unit) == before for _, _, _, _, before, unit in rows)
    assert all(unit.reaction_available for _, _, _, _, _, unit in rows)
    assert session._work.rng.getstate() == rng
    assert all(primary for _, _, uid, primary, *_ in rows if uid in session.state.party.units)
    assert any(not primary for _, _, uid, primary, *_ in rows if uid.startswith('enemy'))


@pytest.mark.parametrize('portable', [False, True])
def test_actual_party_death_save_natural20_recovers_reaction_without_a_fake_turn(portable):
    # Real initial seed selection. No RNG replacement, injected save result,
    # changed controller, native spell grant, or raw readiness assignment.
    for seed in range(1, 257):
        session = source_session(seed=seed)
        if portable:
            session.travel(session.program.routes[0].id, expected_revision=session.state.revision)

        def drop(work):
            quiet = current_quiet_geometry_owner(work, session.program)
            game = quiet.game if quiet is not None else services._simulation(work.state, work.rng)
            actor = game.units['fighter']
            game._hurt(actor, actor.hp, Dice(work.rng))
            services._sync_hp(work.state)

        session._transaction(session.state.revision, drop)
        expected = random.Random()
        expected.setstate(session._work.rng.getstate())
        first, second = expected.randint(1, 20), expected.randint(1, 20)
        if 10 <= first < 20 and second == 20:
            break
    else:
        raise AssertionError('No bounded genuine death-save seed pair')
    actor = session.state.party.units['fighter']
    assert actor.hp == 0 and not actor.dead
    before = economy(actor)
    elapse(session)
    actor = session.state.party.units['fighter']
    assert actor.hp == 0 and not actor.dead and actor.reaction_available is False
    assert economy(actor) == before
    rng = session._work.rng.getstate()
    session._transaction(session.state.revision, lambda work: None)
    assert session.state.party.units['fighter'].reaction_available is False
    assert session._work.rng.getstate() == rng
    elapse(session)
    actor = session.state.party.units['fighter']
    assert actor.hp == 1 and not actor.dead and 'downed' not in actor.conditions
    assert actor.reaction_available is True and economy(actor) == before
    assert session._work.rng.getstate() == expected.getstate()
    assert session.state.party.records['fighter'].hp == 1


def test_native_hp0_death_has_no_own_start_and_preserves_complete_corpse():
    session = source_session()

    def kill(work):
        game = current_quiet_geometry_owner(work, session.program).game
        actor = game.units['enemy']
        game._hurt(actor, actor.hp + actor.hp_max, Dice(work.rng))
        current_native_elapsed(work.state, work.rng)._sync_outcomes()

    session._transaction(session.state.revision, kill)
    corpse, rng = complete(native(session)), session._work.rng.getstate()
    assert corpse['dead'] and corpse['hp'] == 0
    assert can_make_opportunity(native(session)) is False
    elapse(session, 2)
    assert complete(native(session)) == corpse
    assert can_make_opportunity(native(session)) is False
    assert session._work.rng.getstate() == rng


def test_real_paid_fear_does_not_refill_a_reaction_spent_before_its_continuation(monkeypatch):
    # The real Cone includes allies. Move the real fighter into it by ordinary
    # quiet movement, then pay the actual spell and let real saves decide.
    for seed in range(1, 65):
        session = source_session(seed=seed, area_spell='fear')
        drain(session, begin(session, target(6, 9)))
        actual_cast(session, 'fear')
        affected = [session.state.party.units['fighter'], native(session)]
        if all(any(row.get('spell') == 'fear' for row in unit.status_sources) for unit in affected):
            break
    else:
        raise AssertionError('No bounded paid two-recipient Fear fixture')
    assert session.state.party.units['sorcerer'].spell_slots_3 == 1  # Genuine L5 rank3 payment.
    oa, continuations = [], []
    original_attack = GameSession._resolve_held_weapon
    original_start = GameSession._start_individual_turn

    def attack(game, attacker_id, defender_id, **kwargs):
        before = game.units[attacker_id].reaction_available
        result = original_attack(game, attacker_id, defender_id, **kwargs)
        if kwargs.get('opportunity') and attacker_id == 'enemy' and defender_id == 'fighter' and result is not None:
            assert before is True and game.units[attacker_id].reaction_available is False
            oa.append((game, game.units[attacker_id]))
        return result

    def start(game, unit):
        from game_botanical_scene_elapsed import _game_owner
        owner = _game_owner(game)
        follows_paid_oa = bool(owner is not None and owner.turn is not None and unit.id == 'enemy'
                              and any(prior is game and actor is unit for prior, actor in oa))
        if follows_paid_oa:
            assert unit.reaction_available is False
        result = original_start(game, unit)
        if follows_paid_oa:
            assert unit.reaction_available is False
            continuations.append(unit)
        return result

    monkeypatch.setattr(GameSession, '_resolve_held_weapon', attack)
    monkeypatch.setattr(GameSession, '_start_individual_turn', start)
    clock = session.state.elapsed_rounds
    elapse(session)
    assert oa and continuations
    assert session.state.elapsed_rounds == clock + 1
    assert native(session).reaction_available is False


@pytest.mark.parametrize('portable', [False, True])
@pytest.mark.parametrize('corruption', [
    'duplicate_frame', 'omit_frame', 'fake_equal_frame', 'missing_party',
    'clone_party', 'clone_record', 'alias_unit_key', 'clone_foreign', 'duplicate_unit_id',
])
def test_invalid_complete_partition_refuses_before_death_save_rng_or_grant(monkeypatch, portable, corruption):
    session = source_session(two_rooms=not portable)
    if portable:
        session.travel(session.program.routes[0].id, expected_revision=session.state.revision)
    before, rng = deepcopy(session._work.state), session._work.rng.getstate()
    original_frames = NativeElapsedOwner._frames
    original_save = GameSession._native_death_save
    saves = []

    def observe(game, unit, dice):
        saves.append(unit)
        return original_save(game, unit, dice)

    def corrupt(owner, simulation):
        frames = original_frames(owner, simulation)
        if corruption == 'duplicate_frame':
            return [*frames, frames[0]]
        if corruption == 'omit_frame':
            return frames[:-1]
        if corruption == 'fake_equal_frame':
            return [deepcopy(frames[0]), *frames[1:]]
        if corruption == 'missing_party':
            del frames[0].units['fighter']
        elif corruption == 'clone_party':
            frames[0].units['fighter'] = frames[0].units['fighter'].model_copy(deep=True)
        elif corruption == 'clone_record':
            owner.records['fighter'] = owner.records['fighter'].model_copy(deep=True)
        elif corruption == 'alias_unit_key':
            frames[0].units['diagnostic_alias'] = frames[0].units['fighter']
        elif corruption == 'duplicate_unit_id':
            next(unit for unit in frames[-1].units.values() if unit.controller == 'ai').id = 'fighter'
        else:
            unit = next(unit for unit in frames[-1].units.values() if unit.controller == 'ai')
            frames[-1].units[unit.id] = unit.model_copy(deep=True)
        return frames

    monkeypatch.setattr(NativeElapsedOwner, '_frames', corrupt)
    monkeypatch.setattr(GameSession, '_native_death_save', observe)
    with pytest.raises(ValueError, match='^native_elapsed_(?:original_round_resources|actual_round_partition|complete_actual_round_units|exact_current_resource_custody|detached_source_identity)_required$'):
        elapse(session)
    assert saves == []
    assert session._work.state == before and session._work.rng.getstate() == rng
    assert session._work.game is None


def test_same_real_interval_cannot_start_a_second_time_before_service_debit(monkeypatch):
    session = source_session(two_rooms=True)
    original = NativeElapsedOwner._run_round_frames
    refused = []

    def watch(owner, frames, origin, rounds):
        result = original(owner, frames, origin, rounds)
        before, rng = deepcopy(owner.state), owner.rng.getstate()
        with pytest.raises(ValueError, match='^native_elapsed_reaction_start_already_consumed$'):
            original(owner, frames, origin, rounds)
        assert owner.state == before and owner.rng.getstate() == rng
        refused.append(owner.work)
        return result

    monkeypatch.setattr(NativeElapsedOwner, '_run_round_frames', watch)
    elapse(session, 2)
    assert refused == [session._work]


def test_retained_owner_after_scope_exit_has_no_phase_permission(monkeypatch):
    session = source_session()
    retained = []
    original = NativeElapsedOwner._run_round_frames

    def watch(owner, frames, origin, rounds):
        retained.append((owner, tuple(frames), origin, rounds))
        return original(owner, frames, origin, rounds)

    monkeypatch.setattr(NativeElapsedOwner, '_run_round_frames', watch)
    elapse(session)
    owner, frames, origin, rounds = retained[0]
    before, rng = deepcopy(owner.state), owner.rng.getstate()
    with pytest.raises(ValueError, match='^native_elapsed_current_source_work_graph_required$'):
        original(owner, frames, origin, rounds)
    assert owner.state == before and owner.rng.getstate() == rng


def test_exact_actual_body_without_real_service_call_cannot_start_a_quiet_phase():
    session = source_session()

    def refuse(work):
        owner = current_native_elapsed(work.state, work.rng)
        game = current_quiet_geometry_owner(work, session.program).game
        before, rng = deepcopy(work.state), work.rng.getstate()
        with pytest.raises(ValueError, match='^native_elapsed_actual_service_round_start_required$'):
            owner.run_rounds(game, 1)
        assert work.state == before and work.rng.getstate() == rng
        assert owner.interval is None and owner._reaction_started == set()

    session._transaction(session.state.revision, refuse)


@pytest.mark.parametrize('failure', ['cas', 'write'])
def test_reaction_interval_actual_store_failure_discards_state_rng_and_sqlite(monkeypatch, tmp_path, failure):
    from adventure.campaign_store import CampaignStore, CampaignConflict
    from storage_records import RecordUnavailable
    for seed in range(1, 129):
        store = CampaignStore(tmp_path / str(seed))
        session = make_session(native=(6, 10), seed=seed, store=store)
        expected = random.Random()
        expected.setstate(session.rng_state())
        if expected.randint(1, 20) == 1:
            break
    else:
        raise AssertionError('No bounded initial natural1 store fixture')
    before, rng = deepcopy(session._work.state), session._work.rng.getstate()
    with sqlite3.connect(store.path) as db:
        row = db.execute('SELECT * FROM campaigns WHERE id=?', (session.instance_id,)).fetchone()

    recovered, rejected_capsules = [], []
    original_elapse = services.elapse

    def observe(state, rounds, actual_rng, **kwargs):
        game = current_quiet_geometry_owner(kwargs['work'], kwargs['program']).game
        assert game.units['enemy'].reaction_available is False  # Real paid OA.
        result = original_elapse(state, rounds, actual_rng, **kwargs)
        assert game.units['enemy'].reaction_available is True
        recovered.append(kwargs['work'])
        return result

    def fail(*args, **kwargs):
        rejected_capsules.append(session._pending_quiet_movement)
        if failure == 'cas':
            raise CampaignConflict('diagnostic Reaction CAS failure')
        raise sqlite3.OperationalError('diagnostic Reaction write failure')

    view = begin(session, target(6, 13))
    assert view.game.playback.kind == 'combat'
    monkeypatch.setattr(services, 'elapse', observe)
    monkeypatch.setattr(store, 'put' if failure == 'cas' else '_write', fail)
    with pytest.raises(CampaignConflict if failure == 'cas' else RecordUnavailable) as exc:
        drain(session, view)
    if failure == 'write':
        assert type(exc.value.__cause__) is sqlite3.OperationalError
        assert str(exc.value.__cause__) == 'diagnostic Reaction write failure'
    assert session._work.state == before and session._work.rng.getstate() == rng
    assert recovered and rejected_capsules
    assert session._pending_quiet_movement is rejected_capsules[-1]
    with sqlite3.connect(store.path) as db:
        assert db.execute('SELECT * FROM campaigns WHERE id=?', (session.instance_id,)).fetchone() == row


def test_actual_combat_wrap_ticks_only_foreign_frames_and_keeps_active_arena_turn_owner(monkeypatch):
    session = source_session(two_rooms=True, combat_routes=True)
    start_combat(session)
    observed = []
    original = NativeElapsedOwner._run_round_frames

    def watch(owner, frames, origin, rounds):
        if owner.combat is not None:
            assert owner.combat.game not in frames
            assert all(not any(unit.controller == 'player' for unit in game.units.values()) for game in frames)
            assert {game.botanical_context.location for game in frames} == {'hub'}
            observed.append(owner.work)
        return original(owner, frames, origin, rounds)

    monkeypatch.setattr(NativeElapsedOwner, '_run_round_frames', watch)
    combat_until(session, lambda current: current._work.game.round_number >= 2)
    assert observed
