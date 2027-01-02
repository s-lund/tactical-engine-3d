"""BM26a explicit closed migrations and real store/restart/refusal behavior.

Actual BM15 fixture bytes stay unchanged. Other legacy-shaped inputs below are
labelled synthetic fault probes. SRD resources/Dead/Spellcasting from
rules/SRD_CC_v5.2.pdf; see NOTICE. No live player data or gameplay acceptance.
"""
from copy import deepcopy
import json
from pathlib import Path
import sqlite3
import subprocess
import sys

import pytest

from adventure.campaign_state import (CampaignRecord, CURRENT_SCHEMA, RECORD_V4_TO_V5,
                                      RECORD_V5_TO_V6, RECORD_V6_TO_V7, RECORD_V7_TO_V8,
                                      RECORD_V8_TO_V9, RECORD_V9_TO_V10, RECORD_V10_TO_V11,
                                      RECORD_V11_TO_V12, RECORD_V12_TO_V13, RECORD_V13_TO_V14,
                                      RECORD_V14_TO_V15, SCHEMA6_STATE_DEFAULTS, SCHEMA13_STATE_DEFAULTS)
from adventure.campaign_store import CampaignStore
from campaign_manual_saves import ManualStore, load
from models import (SCHEMA5_UNIT_DEFAULTS, SCHEMA12_RECORD_DEFAULTS, SCHEMA12_UNIT_DEFAULTS,
                    SCHEMA14_UNIT_DEFAULTS, SCHEMA15_ITEM_STACK_DEFAULTS, DroppedHeldItem, SaveRecord, SavedParty,
                    Unit, Vec2, Vec3, WorldSnapshot)
from persist import JsonStore
from storage_records import RecordUnavailable
from test_bm17_upgrade import BM15, install, install_manual, stored
from test_campaign_store import record, replace_payload


def complete_record():
    current = record()
    current.precombat = current.snapshot.model_copy(deep=True)
    current.revision += 1
    current.snapshot.state.revision += 1
    return current


def old_four(value):
    # SYNTHETIC legacy-shaped record, generated only for schema-four faults.
    data = value.model_dump(mode='json')
    data['schema_version'] = 4
    for key in ('snapshot', 'precombat'):
        if data.get(key):
            assert data[key]['state'].pop('scene_positions') == {}
            assert data[key]['state'].pop('native_scene_receipts') == {}
            assert data[key]['state'].pop('native_corpse_stamps') == {}
            for field in SCHEMA6_STATE_DEFAULTS:
                data[key]['state'].pop(field)
            for field in SCHEMA13_STATE_DEFAULTS:
                data[key]['state'].pop(field, None)
            data[key]['state'].pop('merchants', None)
            data[key]['state'].pop('next_acquired_seq', None)
            for hero in data[key]['state']['party']['units'].values():
                for field in SCHEMA5_UNIT_DEFAULTS:
                    hero.pop(field)
                for field in SCHEMA12_UNIT_DEFAULTS:
                    hero.pop(field, None)
                for field in SCHEMA14_UNIT_DEFAULTS:
                    hero.pop(field, None)
                hero.pop('wild_shape_forms', None)
            for rec in data[key]['state']['party']['records'].values():
                for field in SCHEMA12_RECORD_DEFAULTS:
                    rec.pop(field, None)
                rec.pop('wild_shape_forms', None)
                for stack in rec.get('carried', ()):
                    for field in SCHEMA15_ITEM_STACK_DEFAULTS:
                        stack.pop(field, None)
    return data


def test_genuine_bm15_records_migrate_recursive_snapshots_without_rewriting(tmp_path):
    for name in BM15['campaigns']:
        identity = install(tmp_path, name)
        before = stored(tmp_path, identity)
        current = CampaignStore(tmp_path).get(identity)
        assert current.schema_version == CURRENT_SCHEMA == 15
        assert current.migrations[-11:] == [RECORD_V4_TO_V5, RECORD_V5_TO_V6, RECORD_V6_TO_V7,
                                          RECORD_V7_TO_V8, RECORD_V8_TO_V9, RECORD_V9_TO_V10, RECORD_V10_TO_V11,
                                          RECORD_V11_TO_V12, RECORD_V12_TO_V13, RECORD_V13_TO_V14, RECORD_V14_TO_V15]
        assert CampaignRecord.model_validate_json(current.model_dump_json()) == current
        for checkpoint in (current.snapshot, current.precombat):
            if checkpoint:
                for hero in checkpoint.state.party.units.values():
                    assert {key: getattr(hero, key) for key in SCHEMA5_UNIT_DEFAULTS} == SCHEMA5_UNIT_DEFAULTS
        assert CampaignStore(tmp_path).get(identity) == current
        assert stored(tmp_path, identity) == before == BM15['campaigns'][name]


@pytest.mark.parametrize('checkpoint', ['snapshot', 'precombat'])
@pytest.mark.parametrize('missing', list(SCHEMA5_UNIT_DEFAULTS))
def test_current_campaign_requires_every_closed_key(tmp_path, checkpoint, missing):
    value = complete_record()
    store = CampaignStore(tmp_path)
    store.create(value)
    data = value.model_dump(mode='json')
    unit = next(iter(data[checkpoint]['state']['party']['units'].values()))
    del unit[missing]
    original = json.dumps(data)
    replace_payload(store, value.id, original)
    with pytest.raises(RecordUnavailable):
        store.get(value.id)
    updated = value.model_copy(deep=True)
    updated.revision += 1
    updated.snapshot.state.revision += 1
    with pytest.raises(RecordUnavailable):
        store.put(updated, expected_revision=value.revision)
    assert stored(tmp_path, value.id) == original


def test_four_migration_preserves_spending_drop_and_unknown_death_time():
    value = complete_record()
    data = old_four(value)
    for key in ('snapshot', 'precombat'):
        unit = next(iter(data[key]['state']['party']['units'].values()))
        unit.update(dead=True, hp=0, dropped_weapon=True, spell_slots_1=0, spell_slots_2=0)
    migrated = CampaignRecord.model_validate(data)
    for checkpoint in (migrated.snapshot, migrated.precombat):
        unit = next(iter(checkpoint.state.party.units.values()))
        assert unit.dead and unit.hp == 0 and unit.death_round is None
        assert unit.dropped_weapon and not unit.dropped_held_items
        assert unit.spell_slots_1 == unit.spell_slots_2 == unit.spell_slots_3 == 0
    corrupted = deepcopy(data)
    next(iter(corrupted['precombat']['state']['party']['units'].values()))['death_round'] = None
    with pytest.raises(ValueError, match='invalid_v4_campaign_state'):
        CampaignRecord.model_validate(corrupted)


def test_future_campaign_is_refused_with_original_bytes_preserved(tmp_path):
    value = complete_record()
    store = CampaignStore(tmp_path)
    store.create(value)
    data = value.model_dump(mode='json')
    data['schema_version'] = CURRENT_SCHEMA+1
    original = json.dumps(data)
    replace_payload(store, value.id, original)
    with pytest.raises(RecordUnavailable):
        store.get(value.id)
    assert stored(tmp_path, value.id) == original


def json_party():
    hero = Unit(id='hero', name='Hero', kind='fighter', controller='player', position=Vec3(x=0, y=0))
    return SavedParty(id='party', name='Party', members=[], combatants={'hero': hero}, updated_at='now')


def json_save():
    party = json_party()
    return SaveRecord(id='save', title='Save', scenario_id='drowned_mill', party_ids=[], updated_at='now',
        party_snapshot=party, world=WorldSnapshot(location_id='mill', party_combatants=party.combatants))


def old_json(value):
    # SYNTHETIC JSON schema-one shape; original engine supported sparse v1 JSON.
    data = value.model_dump(mode='json')
    data['schema_version'] = 1
    for bag in (data.get('combatants'), (data.get('world') or {}).get('party_combatants')):
        if bag:
            for hero in bag.values():
                for field in SCHEMA5_UNIT_DEFAULTS:
                    hero.pop(field)
    if data.get('party_snapshot'):
        data['party_snapshot'] = old_json(value.party_snapshot)
    return data


def test_json_one_upgrades_both_bags_and_reads_are_idempotent_without_writes(tmp_path):
    store = JsonStore(tmp_path)
    value = json_save()
    data = old_json(value)
    data['world']['party_combatants']['hero'].update(dropped_weapon=True, dead=True, hp=0)
    original = json.dumps(data)
    path = store.saves_dir / 'save.json'
    path.write_text(original, encoding='utf-8')
    migrated = store.get_save('save')
    assert migrated.schema_version == migrated.party_snapshot.schema_version == 2
    unit = migrated.world.party_combatants['hero']
    assert unit.dead and unit.hp == 0 and unit.death_round is None and unit.dropped_weapon
    assert store.get_save('save') == migrated and path.read_text(encoding='utf-8') == original
    store.put_save(migrated)
    assert store.get_save('save') == migrated


@pytest.mark.parametrize('bag', ['world', 'party_snapshot'])
@pytest.mark.parametrize('missing', list(SCHEMA5_UNIT_DEFAULTS))
def test_json_two_requires_every_key_in_each_nested_unit_bag(tmp_path, bag, missing):
    store = JsonStore(tmp_path)
    data = json_save().model_dump(mode='json')
    table = data['world']['party_combatants'] if bag == 'world' else data['party_snapshot']['combatants']
    del table['hero'][missing]
    original = json.dumps(data)
    path = store.saves_dir / 'save.json'
    path.write_text(original, encoding='utf-8')
    with pytest.raises(RecordUnavailable):
        store.get_save('save')
    with pytest.raises(RecordUnavailable):
        store.put_save(json_save())
    assert path.read_text(encoding='utf-8') == original


@pytest.mark.parametrize('location', ['party', 'world', 'party_snapshot'])
@pytest.mark.parametrize('missing', ['hp', 'position_z', 'drop_position'])
def test_current_json_recursively_requires_existing_and_nested_unit_fields(tmp_path, location, missing):
    store = JsonStore(tmp_path)
    value = json_party() if location == 'party' else json_save()
    data = value.model_dump(mode='json')
    if location == 'party':
        row = data['combatants']['hero']
        path, read, write = store.parties_dir / 'party.json', store.get_party, store.put_party
    else:
        row = (data['world']['party_combatants'] if location == 'world'
               else data['party_snapshot']['combatants'])['hero']
        path, read, write = store.saves_dir / 'save.json', store.get_save, store.put_save
    row['hp'] = 1
    if missing == 'hp':
        del row['hp']
    elif missing == 'position_z':
        del row['position']['z']
    else:
        row['dropped_held_items'] = [{'item_id': 'shield', 'held_slot': 'shield'}]
    original = json.dumps(data)
    path.write_text(original, encoding='utf-8')
    with pytest.raises(RecordUnavailable):
        read(value.id)
    with pytest.raises(RecordUnavailable):
        write(value)
    assert path.read_text(encoding='utf-8') == original


@pytest.mark.parametrize('kind', ['party', 'save'])
def test_sparse_legacy_json_one_normalizes_once_without_touching_original_bytes(tmp_path, kind):
    store = JsonStore(tmp_path)
    value = json_party() if kind == 'party' else json_save()
    data = old_json(value)
    sparse = {'id': 'hero', 'name': 'Hero', 'kind': 'fighter',
              'controller': 'player', 'position': {'x': 0, 'y': 0}, 'hp': 1}
    if kind == 'party':
        data['combatants'] = {'hero': sparse}
        path, read, write = store.parties_dir / 'party.json', store.get_party, store.put_party
    else:
        data['world']['party_combatants'] = {'hero': deepcopy(sparse)}
        data['party_snapshot']['combatants'] = {'hero': deepcopy(sparse)}
        path, read, write = store.saves_dir / 'save.json', store.get_save, store.put_save
    original = json.dumps(data)
    path.write_text(original, encoding='utf-8')
    migrated = read(value.id)
    assert migrated.schema_version == 2 and read(value.id) == migrated
    assert path.read_text(encoding='utf-8') == original
    unit = (migrated.combatants if kind == 'party'
            else migrated.world.party_combatants)['hero']
    assert unit.hp == 1 and unit.position.z == 0 and unit.spell_slots_3 == 0
    write(migrated)
    assert read(value.id) == migrated


def test_json_future_and_bad_transaction_preserve_all_original_participants(tmp_path):
    store = JsonStore(tmp_path)
    data = json_save().model_dump(mode='json')
    data['schema_version'] = 3
    original = json.dumps(data)
    path = store.saves_dir / 'save.json'
    path.write_text(original, encoding='utf-8')
    with pytest.raises(RecordUnavailable):
        store.get_save('save')
    assert path.read_text(encoding='utf-8') == original
    journal = tmp_path / 'party-transaction.json'
    damaged = json_save().model_dump(mode='json')
    del damaged['world']['party_combatants']['hero']['spell_slots_3']
    content = json.dumps({'party': json_party().model_dump(mode='json'), 'save': damaged})
    journal.write_text(content, encoding='utf-8')
    with pytest.raises(RecordUnavailable):
        JsonStore(tmp_path)
    assert journal.read_text(encoding='utf-8') == content
    assert not list(store.parties_dir.iterdir()) and path.read_text(encoding='utf-8') == original


@pytest.mark.parametrize('kind', ['party', 'save'])
def test_current_json_cannot_erase_an_entire_durable_unit_bag(kind):
    if kind == 'party':
        data = json_party().model_dump(mode='json')
        del data['combatants']
        model = SavedParty
    else:
        data = json_save().model_dump(mode='json')
        del data['world']['party_combatants']
        model = SaveRecord
    with pytest.raises(ValueError, match='incomplete_json_unit_bag'):
        model.model_validate(data)


def test_spent_rank_three_rest_marker_and_drop_survive_a_true_process_restart(tmp_path):
    value = json_save()
    hero = value.world.party_combatants['hero']
    hero.spell_slots_3_max, hero.spell_slots_3 = 2, 0
    hero.sorcerous_restoration_used = True
    hero.death_round, hero.death_cause = 32, 'combat'
    hero.dropped_held_items = [DroppedHeldItem(item_id='shield', held_slot='shield', position=None)]
    store = JsonStore(tmp_path)
    store.put_save(value)
    code = """
import json, sys
from pathlib import Path
from persist import JsonStore
u = JsonStore(Path(sys.argv[1])).get_save('save').world.party_combatants['hero']
print(json.dumps([u.spell_slots_3, u.spell_slots_3_max, u.sorcerous_restoration_used,
                  u.death_round, u.death_cause, [h.item_id for h in u.dropped_held_items]]))
"""
    result = subprocess.run([sys.executable, '-c', code, str(tmp_path)],
        cwd=Path(__file__).resolve().parents[1], capture_output=True, text=True, timeout=60)
    assert result.returncode == 0, result.stderr
    assert json.loads(result.stdout) == [0, 2, True, 32, 'combat', ['shield']]


def test_campaign_closed_fields_survive_true_restart_in_both_snapshots(tmp_path):
    value = complete_record()
    for checkpoint in (value.snapshot, value.precombat):
        unit = next(iter(checkpoint.state.party.units.values()))
        unit.spell_slots_3, unit.spell_slots_3_max = 0, 2
        unit.sorcerous_restoration_used = True
        unit.death_round, unit.death_cause = 32, 'combat'
        unit.dropped_weapon = True
        unit.dropped_held_items = [DroppedHeldItem(item_id='shield', held_slot='shield',
                                                  position=Vec2(x=2, y=3))]
        # SYNTHETIC structural state only; this does not certify Fly traversal.
        unit.flight_altitude_feet, unit.movement_mode = 10, 'flight'
    store = CampaignStore(tmp_path)
    store.create(value)
    before = stored(tmp_path, value.id)
    code = """
import json, sys
from pathlib import Path
from adventure.campaign_store import CampaignStore
r = CampaignStore(Path(sys.argv[1])).get(sys.argv[2])
rows = []
for checkpoint in (r.snapshot, r.precombat):
    u = next(iter(checkpoint.state.party.units.values()))
    rows.append([u.spell_slots_3, u.spell_slots_3_max, u.sorcerous_restoration_used,
                 u.death_round, u.death_cause, u.dropped_weapon,
                 u.dropped_held_items[0].model_dump(mode='json'),
                 u.flight_altitude_feet, u.movement_mode])
print(json.dumps(rows))
"""
    result = subprocess.run([sys.executable, '-c', code, str(tmp_path), value.id],
        cwd=Path(__file__).resolve().parents[1], capture_output=True, text=True, timeout=60)
    assert result.returncode == 0, result.stderr
    expected = [0, 2, True, 32, 'combat', True,
                {'item_id': 'shield', 'held_slot': 'shield', 'position': {'x': 2, 'y': 3}},
                10, 'flight']
    assert json.loads(result.stdout) == [expected, expected]
    assert stored(tmp_path, value.id) == before


def test_genuine_old_quiet_digest_loads_and_old_combat_stays_engine_bound(tmp_path):
    quiet = install_manual(tmp_path, 'study_stranded')
    before = BM15['manual_saves']['study_stranded']
    from campaign_api import dispatch
    session = load(quiet, tmp_path, CampaignStore(tmp_path), dispatch)
    assert session.saved_record().schema_version == CURRENT_SCHEMA == 15
    assert ManualStore(tmp_path).get(quiet).version == 3
    with sqlite3.connect(ManualStore(tmp_path).path) as db:
        assert db.execute('SELECT payload FROM saves WHERE id=?', (quiet,)).fetchone()[0] == before
    combat = install_manual(tmp_path, 'pens_combat')
    with pytest.raises(ValueError, match='engine version'):
        load(combat, tmp_path, CampaignStore(tmp_path), dispatch)
