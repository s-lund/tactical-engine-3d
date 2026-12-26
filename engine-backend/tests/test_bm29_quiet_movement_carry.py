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

