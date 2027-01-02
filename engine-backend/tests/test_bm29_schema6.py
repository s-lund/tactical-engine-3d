"""Closed State6 migration/storage probes, using real isolated SQLite stores.

Legacy shapes below are explicitly synthetic; existing genuine fixtures remain
unchanged. G1 State6; SRD_CC_v5.2.pdf Giant Spider350–351; see NOTICE.
"""
from copy import deepcopy
import json
import subprocess
import sys

import pytest

from adventure.campaign_state import (CampaignRecord, RECORD_V5_TO_V6,
    SCHEMA6_STATE_DEFAULTS, SCHEMA13_STATE_DEFAULTS, validate_snapshot, CURRENT_SCHEMA, RECORD_V6_TO_V7, RECORD_V7_TO_V8, RECORD_V8_TO_V9, RECORD_V9_TO_V10, RECORD_V10_TO_V11, RECORD_V11_TO_V12, RECORD_V12_TO_V13, RECORD_V13_TO_V14, RECORD_V14_TO_V15, _v5_to_v6, _v6_to_v7, _v7_to_v8, _v8_to_v9, _v9_to_v10, _v10_to_v11, _v11_to_v12, _v12_to_v13, _v13_to_v14, _v14_to_v15)
from models import SCHEMA12_RECORD_DEFAULTS, SCHEMA12_UNIT_DEFAULTS, SCHEMA14_UNIT_DEFAULTS, SCHEMA15_ITEM_STACK_DEFAULTS
from adventure.campaign_state import migrate_record_payload
from adventure.campaign_store import CampaignStore
from campaign_manual_saves import _legacy_shape
from storage_records import RecordUnavailable
from test_bm26a_persistence import complete_record
from test_campaign_store import payload, replace_payload
from test_district import opening


def old_five(value):
    data = value.model_dump(mode='json')
    data['schema_version'] = 5
    for name in ('snapshot', 'precombat'):
        if data.get(name):
            assert data[name]['state'].pop('scene_positions') == {}
            assert data[name]['state'].pop('native_scene_receipts') == {}
            assert data[name]['state'].pop('native_corpse_stamps') == {}
            for field in SCHEMA6_STATE_DEFAULTS:
                del data[name]['state'][field]
            for field in SCHEMA13_STATE_DEFAULTS:
                data[name]['state'].pop(field, None)
            data[name]['state'].pop('merchants', None)
            data[name]['state'].pop('next_acquired_seq', None)
            for hero in data[name]['state']['party']['units'].values():
                for field in SCHEMA12_UNIT_DEFAULTS:
                    hero.pop(field, None)
                for field in SCHEMA14_UNIT_DEFAULTS:
                    hero.pop(field, None)
                hero.pop('wild_shape_forms', None)
            for rec in data[name]['state']['party']['records'].values():
                for field in SCHEMA12_RECORD_DEFAULTS:
                    rec.pop(field, None)
                rec.pop('wild_shape_forms', None)
                for stack in rec.get('carried', ()):
                    for field in SCHEMA15_ITEM_STACK_DEFAULTS:
                        stack.pop(field, None)
    return data


def test_five_migration_changes_only_four_empty_tables_in_both_snapshots():
    value = complete_record()
    for checkpoint in (value.snapshot, value.precombat):
        unit = next(iter(checkpoint.state.party.units.values()))
        unit.hp = 1
        checkpoint.state.party.records[unit.id].hp = 1
        unit.spell_slots_1 = unit.spell_slots_2 = unit.spell_slots_3 = 0
        unit.sorcerous_restoration_used = True
    old = old_five(value)
    original = deepcopy(old)
    migrated = CampaignRecord.model_validate(old)
    assert old == original
    assert migrated.schema_version == CURRENT_SCHEMA == 15
    assert migrated.migrations == [*value.migrations, RECORD_V5_TO_V6, RECORD_V6_TO_V7, RECORD_V7_TO_V8, RECORD_V8_TO_V9, RECORD_V9_TO_V10, RECORD_V10_TO_V11, RECORD_V11_TO_V12, RECORD_V12_TO_V13, RECORD_V13_TO_V14, RECORD_V14_TO_V15]
    # Check the actual raw migration before set-valued fields are rebuilt by
    # Pydantic. JSON order of known/visited-location sets is not stored history;
    # every ordered list and resource still compares exactly, without sorting.
    result = _v5_to_v6(deepcopy(old))
    assert result['schema_version'] == 6
    successor = migrate_record_payload(deepcopy(old))
    assert successor['schema_version'] == CURRENT_SCHEMA
    historical_seven = _v6_to_v7(deepcopy(result))
    assert historical_seven['schema_version'] == 7
    expected_eight = _v7_to_v8(deepcopy(historical_seven))
    assert expected_eight['schema_version'] == 8
    assert successor == _v14_to_v15(_v13_to_v14(_v12_to_v13(_v11_to_v12(_v10_to_v11(_v9_to_v10(_v8_to_v9(deepcopy(expected_eight))))))))
    assert successor['migrations'] == [*result['migrations'], RECORD_V6_TO_V7, RECORD_V7_TO_V8, RECORD_V8_TO_V9, RECORD_V9_TO_V10, RECORD_V10_TO_V11, RECORD_V11_TO_V12, RECORD_V12_TO_V13, RECORD_V13_TO_V14, RECORD_V14_TO_V15]
    for name in ('snapshot', 'precombat'):
        assert successor[name]['state'].pop('merchants') == {}
        assert successor[name]['state'].pop('next_acquired_seq') == 1
        for field in SCHEMA13_STATE_DEFAULTS:
            assert successor[name]['state'].pop(field) == SCHEMA13_STATE_DEFAULTS[field]
        assert successor[name]['state'].pop('scene_positions') == {}
        assert successor[name]['state'].pop('native_scene_receipts') == {}
        assert successor[name]['state'].pop('native_corpse_stamps') == {}
        for hero in successor[name]['state']['party']['units'].values():
            for field in SCHEMA12_UNIT_DEFAULTS:
                assert hero.pop(field) == SCHEMA12_UNIT_DEFAULTS[field]
            for field in SCHEMA14_UNIT_DEFAULTS:
                assert hero.pop(field) == SCHEMA14_UNIT_DEFAULTS[field]
            assert 'wild_shape_forms' not in hero
        for rec in successor[name]['state']['party']['records'].values():
            for field in SCHEMA12_RECORD_DEFAULTS:
                assert rec.pop(field) == SCHEMA12_RECORD_DEFAULTS[field]
            assert 'wild_shape_forms' not in rec
            for stack in rec.get('carried', ()):
                for field in SCHEMA15_ITEM_STACK_DEFAULTS:
                    assert stack.pop(field) == SCHEMA15_ITEM_STACK_DEFAULTS[field]
    assert successor['migrations'].pop() == RECORD_V14_TO_V15
    assert successor['migrations'].pop() == RECORD_V13_TO_V14
    assert successor['migrations'].pop() == RECORD_V12_TO_V13
    assert successor['migrations'].pop() == RECORD_V11_TO_V12
    assert successor['migrations'].pop() == RECORD_V10_TO_V11
    assert successor['migrations'].pop() == RECORD_V9_TO_V10
    assert successor['migrations'].pop() == RECORD_V8_TO_V9
    successor['schema_version'] = 6
    successor['migrations'].pop()
    successor['migrations'].pop()
    assert successor == result
    for name in ('snapshot', 'precombat'):
        for field in SCHEMA6_STATE_DEFAULTS:
            assert result[name]['state'].pop(field) == {}
    result['schema_version'] = 5
    result['migrations'].pop()
    assert result == original


@pytest.mark.parametrize('checkpoint', ['snapshot', 'precombat'])
@pytest.mark.parametrize('field', list(SCHEMA6_STATE_DEFAULTS))
def test_current_missing_table_refuses_read_write_without_repairing_bytes(tmp_path, checkpoint, field):
    value = complete_record()
    store = CampaignStore(tmp_path)
    store.create(value)
    data = value.model_dump(mode='json')
    del data[checkpoint]['state'][field]
    raw = json.dumps(data)
    replace_payload(store, value.id, raw)
    with pytest.raises(RecordUnavailable):
        store.get(value.id)
    updated = value.model_copy(deep=True)
    updated.revision += 1
    updated.snapshot.state.revision += 1
    with pytest.raises(RecordUnavailable):
        store.put(updated, expected_revision=value.revision)
    assert payload(store, value.id) == raw


@pytest.mark.parametrize('checkpoint', ['snapshot', 'precombat'])
@pytest.mark.parametrize('field', list(SCHEMA6_STATE_DEFAULTS))
def test_legacy_five_future_table_conflict_is_damage_not_a_default(checkpoint, field):
    data = old_five(complete_record())
    data[checkpoint]['state'][field] = {}
    with pytest.raises(ValueError, match='invalid_v5_campaign_state'):
        CampaignRecord.model_validate(data)


def test_true_new_process_reads_migration_without_rewriting_original(tmp_path):
    value = complete_record()
    store = CampaignStore(tmp_path)
    store.create(value)
    raw = json.dumps(old_five(value))
    replace_payload(store, value.id, raw)
    script = ('from pathlib import Path; from adventure.campaign_store import CampaignStore; '
              f'r=CampaignStore(Path({str(tmp_path)!r})).get({value.id!r}); '
              'print(r.model_dump_json())')
    out = subprocess.check_output([sys.executable, '-c', script], text=True)
    migrated = CampaignRecord.model_validate_json(out)
    assert migrated.schema_version == CURRENT_SCHEMA == 15
    assert migrated.migrations[-10:] == [RECORD_V5_TO_V6, RECORD_V6_TO_V7, RECORD_V7_TO_V8, RECORD_V8_TO_V9, RECORD_V9_TO_V10, RECORD_V10_TO_V11, RECORD_V11_TO_V12, RECORD_V12_TO_V13, RECORD_V13_TO_V14, RECORD_V14_TO_V15]
    assert migrated == CampaignRecord.model_validate(json.loads(raw))
    assert payload(store, value.id) == raw


def test_old_digest_cannot_hide_new_botanical_state():
    state = complete_record().snapshot.state.model_dump(mode='python')
    assert set(SCHEMA6_STATE_DEFAULTS) <= _legacy_shape(deepcopy(state), 6).keys()
    assert not set(SCHEMA6_STATE_DEFAULTS) & _legacy_shape(deepcopy(state), 5).keys()
    state['authored_objects']['phantom'] = {'hp': 9}
    # A nonempty new table remains in the hash input, so it cannot reproduce the
    # historical empty-table digest. Only exact explicit migration defaults strip.
    assert _legacy_shape(state, 5)['authored_objects'] == {'phantom': {'hp': 9}}


def test_actual_legacy_composed_program_rejects_undeclared_botanical_records():
    session = opening()
    value = complete_record().snapshot
    value.state = session.state
    validate_snapshot(value, session)
    value.state.authored_objects['phantom'] = __import__(
        'adventure.botanical_state', fromlist=['AuthoredObjectState']).AuthoredObjectState(hp=10)
    with pytest.raises(ValueError, match='object_burning_complete_source_table_required'):
        validate_snapshot(value, session)


def test_actual_legacy_party_rejects_dangling_monster_web_status():
    session = opening()
    value = complete_record().snapshot
    value.state = session.state
    unit = next(iter(value.state.party.units.values()))
    unit.status_sources.append({'spell': 'monster_web', 'source': 'web.bmb.gallery.1',
        'side': 'ai', 'conditions': ['restrained'], 'rounds': 0, 'dc': 13})
    with pytest.raises(ValueError, match='campaign_web_dangling_status'):
        validate_snapshot(value, session)


@pytest.mark.parametrize('header',[5,6])
def test_successor_native_table_under_legacy_header_refuses_without_repair(header):
    data = old_five(complete_record())
    if header == 6:
        data = _v5_to_v6(data)
    data['snapshot']['state']['native_corpse_stamps'] = {}
    before = deepcopy(data)
    with pytest.raises(ValueError,match='invalid_v6_campaign_state'):
        CampaignRecord.model_validate(data)
    assert data == before
