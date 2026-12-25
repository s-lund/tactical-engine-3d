"""Genuine completed free-Web target through actual API/Work/save consumers.

Reuses an explicit diagnostic frame and real failed Spider save/terminal damage;
not source admission, authored measured approach or earned-player acceptance.
Giant Spider p351, rules/SRD_CC_v5.2.pdf; see NOTICE.
"""
from adventure import candidate_v8 as c8
from adventure.composition_current import Package
import test_bm29_object_round_integrated_api as actual
from test_bm29_object_round_integrated_api import client
from test_candidate_v8 import as_v8


def test_completed_actual_free_round_records_repeatable_action_and_requested_target(client, monkeypatch):
    # The fixture's package lookup is replaced before its real construction;
    # consumers, owner, target selection, transaction and persistence stay real.
    # This override therefore needs to happen in the fixture dependency below.
    actual.test_actual_quiet_native_source_death_clock_persist_and_unarmed_release(
        client, ('enemy', 'enemy.other'), False)


import pytest


@pytest.fixture(autouse=True)
def successor_package_and_read_only_finish_observer(monkeypatch):
    original_packages, original_finish = actual.packages, actual.finish

    def packages():
        rows = original_packages()
        raw = as_v8(rows[-1].ir.model_dump(mode='json'))
        action = next(row for row in raw['actions'] if row['id'] == 'free.native')
        action['resolution']['success']['messages'] = [dict(text=dict(text_id='message'),
            when=dict(op='target_web_destroyed', encounter='encounter.probe'))]
        return [*rows[:-1], Package.of(c8.Candidate.model_validate(raw), rows[-1].catalog)]

    def finish(tab, **kwargs):
        session = actual.session_for(tab)
        pending = session._pending_object_round
        target = pending.intent.object_id if pending.action_id == 'free.native' else None
        if target is not None:
            assert session.state.monster_webs[target].hp > 0
        response = original_finish(tab, **kwargs)
        if target is not None and response.status_code == 200:
            assert session._work.operation_target == ('encounter.probe', target)
            assert 'free.native' in session.state.used_actions
            assert session.state.monster_webs[target].hp == 0
            assert session.state.monster_webs[target].destroyed_round is not None
            assert session.state.messages[0].text_id == 'message'
        return response

    monkeypatch.setattr(actual, 'packages', packages)
    monkeypatch.setattr(actual, 'finish', finish)
