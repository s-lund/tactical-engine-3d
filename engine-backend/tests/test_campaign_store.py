"""SQLite campaign ownership, compare-and-swap, and failure preservation."""
import json
import sqlite3
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

import pytest

from adventure.campaign_store import CampaignConflict, CampaignStore
from campaign_test_data import opening_campaign_record
from storage_records import RecordUnavailable


def record():
    return opening_campaign_record()


def advanced(value):
    updated = value.model_copy(deep=True)
    updated.revision += 1
    updated.snapshot.state.revision += 1
    updated.snapshot.state.elapsed_rounds += 10
    return updated


def payload(store, record_id):
    with sqlite3.connect(store.path) as connection:
        return connection.execute("SELECT payload FROM campaigns WHERE id=?", (record_id,)).fetchone()[0]


def replace_payload(store, record_id, contents):
    with sqlite3.connect(store.path) as connection:
        connection.execute("UPDATE campaigns SET payload=? WHERE id=?", (contents, record_id))


def test_complete_record_round_trip_and_isolated_return_values(tmp_path):
    store = CampaignStore(tmp_path)
    value = record()
    store.create(value)
    restarted = CampaignStore(tmp_path)
    assert restarted.get(value.id) == value
    assert restarted.list_records() == [value]
    returned = restarted.get(value.id)
    returned.snapshot.state.party.records.clear()
    assert store.get(value.id) == value
    assert sorted(p.name for p in tmp_path.iterdir()) == ["campaigns.sqlite3"]


def test_two_store_handles_compare_and_swap_prevents_lost_updates(tmp_path):
    first, second = CampaignStore(tmp_path), CampaignStore(tmp_path)
    value = record()
    first.create(value)
    stale = second.get(value.id)
    updated = advanced(first.get(value.id))
    first.put(updated, expected_revision=value.revision)
    with pytest.raises(CampaignConflict, match="revision changed"):
        second.put(advanced(stale), expected_revision=stale.revision)
    assert second.get(value.id) == updated


def test_simultaneous_writers_publish_only_one_revision(tmp_path):
    first, second = CampaignStore(tmp_path), CampaignStore(tmp_path)
    value = record()
    first.create(value)
    barrier = Barrier(2)

    def update(store):
        current = store.get(value.id)
        barrier.wait(timeout=5)
        try:
            store.put(advanced(current), expected_revision=current.revision)
            return "published"
        except CampaignConflict:
            return "stale"

    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(update, (first, second)))
    assert sorted(results) == ["published", "stale"]
    assert first.get(value.id) == advanced(value)


@pytest.mark.parametrize("operation", ["create", "put"])
def test_failure_after_sql_write_rolls_back_whole_record(tmp_path, monkeypatch, operation):
    store = CampaignStore(tmp_path)
    value = record()
    if operation == "put":
        store.create(value)
    original = store._write

    def fail(connection, changed, expected_revision):
        original(connection, changed, expected_revision)
        raise OSError("injected disk failure after write")

    monkeypatch.setattr(store, "_write", fail)
    with pytest.raises(OSError, match="injected"):
        if operation == "create":
            store.create(value)
        else:
            store.put(advanced(value), expected_revision=value.revision)
    restarted = CampaignStore(tmp_path)
    assert restarted.list_records() == ([value] if operation == "put" else [])


def test_duplicate_campaign_and_party_are_rejected_without_overwrite(tmp_path):
    store = CampaignStore(tmp_path)
    value = record()
    store.create(value)
    with pytest.raises(CampaignConflict):
        store.create(value)
    duplicate_party = record().model_copy(update={"party_id": value.party_id})
    with pytest.raises(CampaignConflict):
        store.create(duplicate_party)
    assert store.list_records() == [value]


@pytest.mark.parametrize("field,new_value", [
    ("party_id", "c252cb0a-304e-4cfb-b276-06621c1bd604"),
    ("campaign_id", "another-campaign"), ("package_id", "another-package"),
    ("package_version", 2), ("package_fingerprint", "b" * 64),
])
def test_owned_identity_cannot_change(tmp_path, field, new_value):
    store = CampaignStore(tmp_path)
    value = record()
    store.create(value)
    changed = advanced(value)
    if field.startswith("package_"):
        key = {"package_id": "id", "package_version": "version", "package_fingerprint": "fingerprint"}[field]
        changed.packages = [changed.packages[0].model_copy(update={key: new_value})]
    else:
        setattr(changed, field, new_value)
    if field == "package_id":
        changed.snapshot.state.package_id = new_value
    with pytest.raises(CampaignConflict, match="immutable"):
        store.put(changed, expected_revision=value.revision)
    assert store.get(value.id) == value


@pytest.mark.parametrize("revision_delta", [0, 2])
def test_update_must_advance_exactly_one_revision(tmp_path, revision_delta):
    store = CampaignStore(tmp_path)
    value = record()
    store.create(value)
    changed = value.model_copy(deep=True)
    changed.revision += revision_delta
    changed.snapshot.state.revision += revision_delta
    with pytest.raises(CampaignConflict, match="exactly once"):
        store.put(changed, expected_revision=value.revision)
    assert store.get(value.id) == value


@pytest.mark.parametrize("hostile_id", ["../outside", "a/b", "a\\b", "C:outside", "..",
                                        "a\x00b", "' OR 1=1; DROP TABLE campaigns; --"])
def test_hostile_lookup_ids_are_only_sql_values(tmp_path, hostile_id):
    store = CampaignStore(tmp_path / "store")
    value = record()
    store.create(value)
    with pytest.raises(KeyError):
        store.get(hostile_id)
    assert store.get(value.id) == value
    assert [p.name for p in tmp_path.iterdir()] == ["store"]


@pytest.mark.parametrize("contents", ["{broken", "[]", "{\"schema_version\": 2}",
                                     "{\"schema_version\": true}", b"\xff"])
def test_damaged_payload_is_preserved_on_read_and_write(tmp_path, contents):
    store = CampaignStore(tmp_path)
    value = record()
    store.create(value)
    replace_payload(store, value.id, contents)
    with pytest.raises(RecordUnavailable, match="preserved"):
        store.get(value.id)
    with pytest.raises(RecordUnavailable, match="preserved"):
        store.put(advanced(value), expected_revision=value.revision)
    assert payload(store, value.id) == contents


@pytest.mark.parametrize("field,new_value", [
    ("id", "4d9a99fb-c1e5-4bc6-89ee-d745d2eb2f39"),
    ("party_id", "4d9a99fb-c1e5-4bc6-89ee-d745d2eb2f39"), ("revision", 7),
    ("schema_version", True), ("revision", True),
])
def test_valid_looking_payload_must_match_indexed_identity(tmp_path, field, new_value):
    store = CampaignStore(tmp_path)
    value = record()
    store.create(value)
    data = value.model_dump(mode="json")
    data[field] = new_value
    if field == "id":
        data["snapshot"]["state"]["instance_id"] = new_value
    if field == "revision":
        data["snapshot"]["state"]["revision"] = new_value
    contents = json.dumps(data)
    replace_payload(store, value.id, contents)
    with pytest.raises(RecordUnavailable, match="preserved"):
        store.get(value.id)
    assert payload(store, value.id) == contents


def test_future_database_schema_is_preserved_and_rejected_by_existing_handle(tmp_path):
    store = CampaignStore(tmp_path)
    value = record()
    store.create(value)
    with sqlite3.connect(store.path) as connection:
        connection.execute("PRAGMA user_version = 99")
    before = store.path.read_bytes()
    for action in (lambda: CampaignStore(tmp_path), lambda: store.get(value.id),
                   lambda: store.put(advanced(value), expected_revision=value.revision)):
        with pytest.raises(RecordUnavailable, match="preserved"):
            action()
    assert store.path.read_bytes() == before


@pytest.mark.parametrize("contents", [b"not a database", b"SQLite format 3\0broken"])
def test_damaged_database_is_never_reset(tmp_path, contents):
    path = tmp_path / "campaigns.sqlite3"
    path.write_bytes(contents)
    with pytest.raises(RecordUnavailable, match="preserved"):
        CampaignStore(tmp_path)
    assert path.read_bytes() == contents


def test_unversioned_existing_database_is_not_adopted(tmp_path):
    path = tmp_path / "campaigns.sqlite3"
    with sqlite3.connect(path) as connection:
        connection.execute("CREATE TABLE historical (payload TEXT)")
        connection.execute("INSERT INTO historical VALUES ('preserve me')")
    before = path.read_bytes()
    with pytest.raises(RecordUnavailable, match="preserved"):
        CampaignStore(tmp_path)
    assert path.read_bytes() == before


def test_database_missing_unique_party_constraint_is_preserved(tmp_path):
    path = tmp_path / "campaigns.sqlite3"
    with sqlite3.connect(path) as connection:
        connection.execute("CREATE TABLE campaigns (id TEXT PRIMARY KEY NOT NULL, "
                           "party_id TEXT NOT NULL, revision INTEGER NOT NULL, payload TEXT NOT NULL)")
        connection.execute("PRAGMA user_version = 1")
    before = path.read_bytes()
    with pytest.raises(RecordUnavailable, match="ownership constraints"):
        CampaignStore(tmp_path)
    assert path.read_bytes() == before


def test_listing_keeps_healthy_campaign_accessible_beside_unavailable_rows(tmp_path):
    store = CampaignStore(tmp_path)
    good, damaged = record(), record()
    store.create(good)
    store.create(damaged)
    replace_payload(store, damaged.id, "{broken")
    entries = {entry.id: entry for entry in store.list_entries()}
    assert entries[good.id].record == good
    assert entries[good.id].unavailable_reason is None
    assert entries[damaged.id].record is None
    assert "preserved" in entries[damaged.id].unavailable_reason
    assert store.get(good.id) == good
    assert payload(store, damaged.id) == "{broken"
