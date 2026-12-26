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
