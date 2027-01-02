"""BM20: Hit Point maximum reductions persist; the level-two package joins a chain.

Record schema 4 (record-v3-to-v4) adds each hero's reduction; genuine BM15-engine
payloads (tests/fixtures/bm15_saves.json) prove the migration. The level-two
package is the hand-authored development fixture, registered only inside these
tests. Rules: Playing the Game → Healing; Rules Glossary → Long Rest, Short
Rest; Character Creation → Level Advancement; rules/SRD_CC_v5.2.pdf; see NOTICE.
"""
import json
import subprocess
import sys

import pytest

import campaign_packages
from adventure.campaign import join_districts
from adventure.campaign_state import RECORD_V3_TO_V4, RECORD_V4_TO_V5, RECORD_V5_TO_V6, CampaignRecord
from adventure.campaign_store import CampaignStore
from adventure.district_progression import advancement_views
from campaign_manual_saves import ManualStore
from campaign_packages import (primary_package, retired_undercastle_package, undercastle_l2_development_package,
                               undercastle_package)
from models import LevelUpAction, SpellSelection
from persist import get_store
from srd.drain import normal_hp_max, reduce_hp_max
from storage_records import RecordUnavailable
from test_bm17_upgrade import BM15, ROOT, install, stored
from test_campaign_api import client  # noqa: F401 (fixture)
from test_session_runtime import Tab
from undercastle_l2_support import (BUILD, act, admitted, back_to_gate, campaign, clear_hall, descend, go, light,
                                    resume_campaign, session)

L2_MARKER = 'join-district-v1:blackmarsh_undercastle_l2@1'


@pytest.fixture
def registered(monkeypatch):
    l2 = undercastle_l2_development_package()
    monkeypatch.setattr(campaign_packages, 'registered_districts', lambda: [undercastle_package(), l2])
    return l2


def drained(s, hero='ada', amount=6, injury=4):
    """SYNTHETIC (labelled): a hero whose maximum an earlier drain lowered, then
    some ordinary damage, written on the durable unit at an exploration point."""
    unit = s._work.state.party.units[hero]
    reduce_hp_max(unit, amount)
    unit.hp -= injury
    record = s._work.state.party.records[hero]
    record.hp, record.hp_max, record.hp_max_reduction = unit.hp, unit.hp_max, unit.hp_max_reduction
    return unit.hp_max


def reductions(state):
    return {key: (u.hp_max, u.hp_max_reduction) for key, u in state.party.units.items()}


# ------------------------------------------------------------ record schema 4

def test_genuine_bm15_autosaves_migrate_to_schema_four_without_reductions(tmp_path):
    for name in BM15['campaigns']:
        record_id = install(tmp_path, name)
        record = CampaignStore(tmp_path).get(record_id)
        from copy import deepcopy
        from adventure import campaign_state as cs
        legacy = json.loads(BM15['campaigns'][name])
        assert legacy['schema_version'] == 3
        historical_six = deepcopy(legacy)
        for step in (cs._v3_to_v4, cs._v4_to_v5, cs._v5_to_v6,):
            historical_six = step(historical_six)
        assert historical_six['schema_version'] == 6
        expected_seven = deepcopy(historical_six)
        expected_seven['schema_version'] = 7
        expected_seven['migrations'] = [*historical_six['migrations'], cs.RECORD_V6_TO_V7]
        for key in ('snapshot', 'precombat'):
            if expected_seven.get(key) is not None:
                assert 'native_corpse_stamps' not in historical_six[key]['state']
                expected_seven[key]['state']['native_corpse_stamps'] = {}
        expected_eight = deepcopy(expected_seven)
        expected_eight['schema_version'] = 8
        expected_eight['migrations'] = [*expected_seven['migrations'], cs.RECORD_V7_TO_V8]
        for key in ('snapshot', 'precombat'):
            if expected_eight.get(key) is not None:
                assert {'scene_positions', 'native_scene_receipts'}.isdisjoint(expected_seven[key]['state'])
                expected_eight[key]['state']['scene_positions'] = {}
                expected_eight[key]['state']['native_scene_receipts'] = {}
        assert cs._v7_to_v8(deepcopy(expected_seven)) == expected_eight
        assert record == CampaignRecord.model_validate(cs._v8_to_v9(deepcopy(expected_eight)))
        assert legacy == json.loads(BM15['campaigns'][name])
        assert record.schema_version == cs.CURRENT_SCHEMA == 15
        assert historical_six['migrations'][-3:] == [RECORD_V3_TO_V4, RECORD_V4_TO_V5, RECORD_V5_TO_V6]
        assert record.migrations[-12:] == [RECORD_V3_TO_V4, RECORD_V4_TO_V5, RECORD_V5_TO_V6,
                                         cs.RECORD_V6_TO_V7, cs.RECORD_V7_TO_V8, cs.RECORD_V8_TO_V9, cs.RECORD_V9_TO_V10, cs.RECORD_V10_TO_V11, cs.RECORD_V11_TO_V12, cs.RECORD_V12_TO_V13, cs.RECORD_V13_TO_V14, cs.RECORD_V14_TO_V15]
        for snapshot in (record.snapshot, record.precombat):
            if snapshot is None:
                continue
            party = snapshot.state.party
            assert all(u.hp_max_reduction == 0 for u in party.units.values())
            assert all(r.hp_max_reduction == 0 for r in party.records.values())
        assert stored(tmp_path, record_id) == BM15['campaigns'][name]  # reading writes nothing


def test_a_schema_three_record_that_already_has_a_reduction_is_damage():
    data = json.loads(BM15['campaigns']['study_stranded'])
    hero = next(iter(data['snapshot']['state']['party']['units'].values()))
    hero['hp_max_reduction'] = 0
    with pytest.raises(ValueError, match='invalid_v3_campaign_state'):
        CampaignRecord.model_validate(data)


# ------------------------------------------------------------ the chain

def test_level_two_cannot_join_a_campaign_still_on_undercastle_two(tmp_path):
    record_id = install(tmp_path, 'study_stranded')  # pinned blackmarsh_undercastle@2
    before = stored(tmp_path, record_id)
    with pytest.raises(RecordUnavailable, match='district_join_refused'):
        join_districts(CampaignStore(tmp_path), record_id, primary_package(),
                       [undercastle_l2_development_package()], readable=[retired_undercastle_package()])
    assert stored(tmp_path, record_id) == before


def test_resume_upgrades_to_three_then_joins_level_two_and_manual_saves_keep_all_pins(client, registered):
    root = get_store().root
    record_id = install(root, 'study_stranded')
    tab = Tab(client)
    response = tab.post(f'/campaigns/{record_id}/resume', {})
    assert response.status_code == 200, response.text
    view = response.json()
    record = CampaignStore(root).get(view['id'])
    assert [(p.id, p.version) for p in record.packages] == [
        ('blackmarsh_opening', 1), ('blackmarsh_undercastle', 3), ('blackmarsh_undercastle_l2', 1)]
    upgrade = record.migrations.index('upgrade-district-v1:blackmarsh_undercastle@2->3')
    assert record.migrations.index(L2_MARKER) > upgrade
    state = record.snapshot.state
    assert state.quests['quest.bmu2.chart'] == 'unavailable' and state.traps['trap.bmu2.darts'].status == 'armed'
    assert state.traps['trap.bmu.statue'] == CampaignRecord.model_validate_json(
        BM15['campaigns']['study_stranded']).snapshot.state.traps['trap.bmu.statue']
    response = tab.post(f"/campaigns/{view['id']}/saves", {'name': 'Three packages', 'revision': view['revision']})
    assert response.status_code == 200, response.text
    save = ManualStore(root).get(response.json()['id'])
    from adventure.campaign_state import CURRENT_SCHEMA
    from campaign_manual_saves import ReplayStore, digest, engine_fingerprint
    from campaign_player import PlayerCampaignSession
    assert save.version == CURRENT_SCHEMA == 15 and [p.id for p in save.origin.packages] == [
        'blackmarsh_opening', 'blackmarsh_undercastle', 'blackmarsh_undercastle_l2']
    assert save.origin == record and save.events == []
    assert save.engine_fingerprint == engine_fingerprint()
    ir, catalog, bindings, _ = campaign_packages.package()
    proof = PlayerCampaignSession.resume(ReplayStore(save.origin), save.origin.id, ir,
        catalog=catalog, bindings=bindings, districts=campaign_packages.readable_districts())
    assert digest(proof, save.version) == save.digest
    import sqlite3
    with sqlite3.connect(ManualStore(root).path) as db:
        named_payload = db.execute('SELECT payload FROM saves WHERE id=?', (save.summary.id,)).fetchone()[0]
    original_campaign_payload = stored(root, record.id)
    loaded = tab.post(f"/campaign-saves/{save.summary.id}/load", {})
    assert loaded.status_code == 200, loaded.text
    branch = CampaignStore(root).get(loaded.json()['id'])
    assert branch.id != record.id and branch.packages == record.packages
    expected_snapshot = record.snapshot.model_copy(deep=True)
    expected_snapshot.state.instance_id = branch.id
    assert branch.snapshot == expected_snapshot and branch.precombat == record.precombat
    assert ManualStore(root).get(save.summary.id) == save
    with sqlite3.connect(ManualStore(root).path) as db:
        assert db.execute('SELECT payload FROM saves WHERE id=?', (save.summary.id,)).fetchone()[0] == named_payload
    assert stored(root, record.id) == original_campaign_payload


# ------------------------------------------------------------ persistence of a drain

def test_real_ring_drain_survives_store_resume_and_a_true_restart(tmp_path):
    store = CampaignStore(tmp_path)
    s = campaign(store, seed=6)
    admitted(s)
    descend(s)
    clear_hall(s)
    light(s)
    go(s, 'loc.bmu2.ring')
    act(s, 'action.bmu2.attack_ring', confirmed=True)
    from test_district_combat_session import drive
    drive(s)
    assert s.state.mode == 'explore'
    after = reductions(s.state)
    assert any(red for _, red in after.values())
    record = store.get(s.instance_id)
    assert {k: (r.hp_max, r.hp_max_reduction) for k, r in record.snapshot.state.party.records.items()} == after
    assert reductions(resume_campaign(store, s.instance_id).state) == after
    script = """
import json, sys
from pathlib import Path
sys.path.insert(0, 'tests')
from adventure.campaign_store import CampaignStore
from undercastle_l2_support import resume_campaign
root, identity = sys.argv[1:]
s = resume_campaign(CampaignStore(Path(root)), identity)
print(json.dumps({k: [u.hp_max, u.hp_max_reduction] for k, u in s.state.party.units.items()}))
"""
    result = subprocess.run([sys.executable, '-c', script, str(tmp_path), s.instance_id],
                            cwd=ROOT / 'engine-backend', capture_output=True, text=True, timeout=180)
    assert result.returncode == 0, result.stderr
    assert {k: tuple(v) for k, v in json.loads(result.stdout.strip().splitlines()[-1]).items()} == after


def test_healing_and_hit_point_dice_stop_at_the_reduced_maximum():
    s = session()
    admitted(s)
    descend(s)
    clear_hall(s)
    light(s)
    maximum = drained(s, 'ada', amount=6, injury=4)
    assert maximum == 22
    s.heal('dawn', 'cure_wounds', 'ada', expected_revision=s.state.revision)
    ada = s.state.party.units['ada']
    assert ada.hp == ada.hp_max == 22 and ada.hp_max_reduction == 6
    assert s.state.party.records['ada'].hp_max_reduction == 6
    s.rest('short', expected_revision=s.state.revision)
    with pytest.raises(ValueError):
        s.spend_rest_die('ada', expected_revision=s.state.revision)  # already at the reduced maximum
    s.finish_rest(expected_revision=s.state.revision)
    assert reductions(s.state)['ada'] == (22, 6)


def test_advancement_while_drained_raises_the_normal_maximum_and_keeps_the_reduction():
    s = session()
    admitted(s)
    drained(s, 'ada', amount=6, injury=0)
    s._work.state.party.records['ada'].xp = 2700  # SYNTHETIC: level 4's threshold (labelled)
    view = next(v for v in advancement_views(s) if v.unit_id == 'ada')
    assert view.target_level == 4
    step = next(m for m in BUILD['members'] if m['draft']['name'] == 'Ada')['advancement']['4']
    s.level_up(LevelUpAction(unit_id='ada', target_level=4, revision=view.revision, choices=step['choices'],
                             selection=SpellSelection.model_validate(step['spells']) if 'spells' in step else None),
               expected_revision=s.state.revision)
    ada, record = s.state.party.units['ada'], s.state.party.records['ada']
    gained = ada.hp_max - 22
    assert gained > 0 and ada.hp_max_reduction == 6 and normal_hp_max(ada) == 28 + gained
    assert (record.hp_max, record.hp_max_reduction) == (ada.hp_max, 6)


def test_a_long_rest_in_town_restores_the_maximum():
    s = session()
    admitted(s)
    drained(s, 'ada', amount=6, injury=4)
    go(s, 'loc.bm.harbor')
    go(s, 'loc.bm.temple')
    s.rest('long', expected_revision=s.state.revision)
    ada = s.state.party.units['ada']
    assert (ada.hp, ada.hp_max, ada.hp_max_reduction) == (28, 28, 0)
    assert (s.state.party.records['ada'].hp_max, s.state.party.records['ada'].hp_max_reduction) == (28, 0)


def test_a_reduction_survives_leaving_the_district_back_to_the_town_without_resting():
    s = session()
    admitted(s)
    descend(s)
    clear_hall(s)
    drained(s, 'shade', amount=5, injury=0)
    back_to_gate(s)
    go(s, 'loc.bm.harbor')
    assert reductions(s.state)['shade'] == (19, 5)
