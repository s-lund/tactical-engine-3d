"""Faults must preserve recoverable records, including unsupported versions."""
import json

import pytest

from models import SaveRecord
from persist import JsonStore
from storage_records import RecordUnavailable, read_transaction


def checkpoint():
    return SaveRecord(id='checkpoint', title='Before', scenario_id='drowned_mill',
                      party_ids=[], updated_at='2026-09-08T00:00:00Z')


def test_unversioned_save_reads_without_rewriting(tmp_path):
    store = JsonStore(tmp_path)
    record = checkpoint()
    data = record.model_dump()
    data.pop('schema_version')
    path = store.saves_dir / 'checkpoint.json'
    original = json.dumps(data)
    path.write_text(original)
    assert store.get_save('checkpoint') == record
    assert path.read_text() == original


@pytest.mark.parametrize('contents', ['{broken', '[]', '{"schema_version": 2}', '{"schema_version": true}'])
def test_bad_record_cannot_be_loaded_or_overwritten(tmp_path, contents):
    store = JsonStore(tmp_path)
    path = store.saves_dir / 'checkpoint.json'
    path.write_text(contents)
    with pytest.raises(RecordUnavailable, match='preserved'):
        store.get_save('checkpoint')
    with pytest.raises(RecordUnavailable, match='preserved'):
        store.put_save(checkpoint())
    assert path.read_text() == contents


@pytest.mark.parametrize('record_id', ['../outside', 'a/b', 'a\\b', 'C:outside', '..', 'a\x00b'])
def test_invalid_identifiers_cannot_escape_store(tmp_path, record_id):
    store = JsonStore(tmp_path)
    with pytest.raises(KeyError):
        store.put_save(checkpoint().model_copy(update={'id': record_id}))
    assert not list(store.saves_dir.iterdir())


def test_bad_journal_is_preserved_before_any_materialization(tmp_path):
    store = JsonStore(tmp_path)
    journal = tmp_path / 'party-transaction.json'
    original = '{"party": {}, "save": {"schema_version": 99}}'
    journal.write_text(original)
    with pytest.raises(RecordUnavailable, match='preserved'):
        store.list_saves()
    assert journal.read_text() == original
    assert not list(store.parties_dir.iterdir())
    assert not list(store.saves_dir.iterdir())


def test_transaction_rejects_boolean_version(tmp_path):
    journal = tmp_path / 'journal.json'
    data = checkpoint().model_dump()
    data['schema_version'] = True
    journal.write_text(json.dumps({'save': data}))
    with pytest.raises(RecordUnavailable):
        read_transaction(journal, {'save': SaveRecord})


@pytest.mark.parametrize('contents', [
    b'{broken', b'[]', b'{"schema_version": 2}', b'{"schema_version": true}',
    b'\xff', b'{"id": "wrong-id"}',
])
def test_unavailable_save_does_not_hide_healthy_checkpoint(tmp_path, contents):
    store = JsonStore(tmp_path)
    good = checkpoint()
    store.put_save(good)
    path = store.saves_dir / 'unavailable.json'
    path.write_bytes(contents)
    summaries = store.list_saves()
    assert [summary.id for summary in summaries] == ['checkpoint', 'unavailable']
    assert summaries[0].unavailable_reason is None
    assert summaries[0].title == good.title
    assert summaries[1].unavailable_reason
    assert 'preserved' in summaries[1].unavailable_reason
    assert summaries[1].party_names == []
    assert summaries[1].updated_at == ''
    assert store.get_save(good.id) == good
    with pytest.raises(RecordUnavailable):
        store.get_save('unavailable')
    assert path.read_bytes() == contents


def test_save_listing_does_not_hide_storage_failures(tmp_path, monkeypatch):
    store = JsonStore(tmp_path)
    store.put_save(checkpoint())
    def fail_read(path):
        raise PermissionError('Cannot read storage')
    monkeypatch.setattr(store, '_read_save', fail_read)
    with pytest.raises(PermissionError):
        store.list_saves()
