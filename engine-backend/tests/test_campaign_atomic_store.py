"""R6 Task P1: single-owner atomic storage contract and regional snapshot tests.

Verifies `adventure/campaign_regions.py` and `adventure/campaign_store.py` against
`docs/restructuring/save-compatibility.md` Section 4.1:
- Typed regional snapshot validation & legacy `StoredArcRecord` conversion (all 5 arcs + S1 fixtures)
- Single-transaction rollback on failures between SQL writes and before `COMMIT`
- Concurrent writer compare-and-swap (exactly one winner, zero split state)
- Non-regional `put` / `migrate` preservation of existing regional progress & aligned revisions
- Legacy `PRAGMA user_version = 1` read-only byte-identity & transactional v1 -> v2 upgrade
- Fail-closed rejection & byte preservation for corrupt payloads, revision drift, orphans, and damaged schemas

All tests run on disposable `tmp_path` directories and never modify real saves or S1 fixtures.
Existing SRD 5.2 consumers are exercised unchanged; see repository `NOTICE`.
"""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from functools import lru_cache
import hashlib
import json
from pathlib import Path
import shutil
import sqlite3
from threading import Barrier
from uuid import uuid4

from pydantic import ValidationError
import pytest

from adventure.borders_operations import BordersSlice1Session, BordersSlice2Session
from adventure.campaign_regions import (
    CURRENT_REGION_SCHEMA,
    REGION_FORMAT,
    BordersArcSnapshot,
    LegacyArcSnapshot,
    RavenArcSnapshot,
    RegionalMessages,
    RegionalSnapshot,
    RegionMigrationProvenance,
    SmokingBayArcSnapshot,
    VasanArcSnapshot,
    decode_regional_snapshot_json,
    validate_regional_snapshot,
    validate_stored_arc_payload,
)
from adventure.campaign_state import (
    CampaignRecord,
    PackagePin,
    RandomState,
    Snapshot,
    join_migration,
    upgrade_migration,
)
from adventure.campaign_store import (
    DB_VERSION_CURRENT,
    DB_VERSION_V1,
    CampaignConflict,
    CampaignStore,
)
from adventure.legacy_operations import LegacySlice1Session
from adventure.raven_operations import RavenCampaignSession
from adventure.smoking_bay_operations import SmokingBaySession
from adventure.vasan_operations import VasanSlice1Session, VasanSlice2Session
from campaign_arcs import StoredArcRecord, _ensure_k1_k3_initialized
from storage_records import RecordUnavailable
from test_district import opening

FIXTURES_ROOT = Path(__file__).resolve().parent / "fixtures" / "restructuring"


@lru_cache(maxsize=1)
def _opening_template() -> tuple[dict, dict]:
    session = opening()
    # A regional campaign owns the complete registries before its first arc.
    state = session.state.model_copy(deep=True)
    _ensure_k1_k3_initialized(state)
    return (
        state.model_dump(mode="json"),
        RandomState.capture(session.rng_state()).model_dump(mode="json"),
    )


def _new_record() -> CampaignRecord:
    state_json, rng_json = _opening_template()
    instance_id = str(uuid4())
    state_copy = json.loads(json.dumps(state_json))
    state_copy["instance_id"] = instance_id
    return CampaignRecord.model_validate(
        {
            "id": instance_id,
            "party_id": str(uuid4()),
            "campaign_id": "blackmarsh",
            "packages": [
                {
                    "id": state_copy["package_id"],
                    "version": 1,
                    "fingerprint": "a" * 64,
                }
            ],
            "revision": state_copy["revision"],
            "snapshot": {"state": state_copy, "rng": json.loads(json.dumps(rng_json))},
        }
    )


def _advanced(value: CampaignRecord, *, elapsed_delta: int = 10) -> CampaignRecord:
    updated = value.model_copy(deep=True)
    updated.revision += 1
    updated.snapshot.state.revision += 1
    updated.snapshot.state.elapsed_rounds += elapsed_delta
    return updated


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _borders_region(
    record: CampaignRecord,
    *,
    slice_name: str = "slice1",
    location: str | None = None,
    sigrun_accepted: bool = False,
    active_arc: str = "borders",
    provenance: RegionMigrationProvenance | None = None,
) -> RegionalSnapshot:
    if slice_name == "slice1":
        sess = BordersSlice1Session()
        messages = ["Entered Borders Slice 1."]
    else:
        sess = BordersSlice2Session()
        sess.state.sigrun_dispatch_accepted = sigrun_accepted
        messages = ["Entered Borders Slice 2."]
    if location is not None:
        sess.state.location = location
    owner = record.snapshot.state
    sess.state.elapsed_rounds = owner.elapsed_rounds
    sess.state.party_gp = owner.party.currency_gp
    sess.state.k1_factions = owner.k1_factions.model_copy(deep=True)
    sess.state.k3_travel = owner.k3_travel.model_copy(deep=True)
    stored = StoredArcRecord(
        active_arc=active_arc,  # type: ignore[arg-type]
        borders_slice=slice_name,  # type: ignore[arg-type]
        borders_json=sess.dump_snapshot_json(),
        borders_messages=messages,
    )
    return RegionalSnapshot.from_stored_arc(
        stored,
        campaign_id=record.id,
        revision=record.revision,
        provenance=provenance,
    )


def _all_five_arcs_region(record: CampaignRecord, *, active_arc: str = "smoking_bay") -> RegionalSnapshot:
    b2 = BordersSlice2Session()
    b2.state.sigrun_dispatch_accepted = True
    leg = LegacySlice1Session()
    owner = record.snapshot.state
    b2.state.k1_factions = owner.k1_factions.model_copy(deep=True)
    b2.state.k3_travel = owner.k3_travel.model_copy(deep=True)
    leg.k1_factions = owner.k1_factions.model_copy(deep=True)
    leg.k3_travel = owner.k3_travel.model_copy(deep=True)
    r2 = RavenCampaignSession(slice_id="slice2")
    r2.state.slave_revolt_tier = 2
    v2 = VasanSlice2Session.create_standalone()
    sb2 = SmokingBaySession(slice_unlocked=2)
    sb2.state.party_gp = owner.party.currency_gp
    stored = StoredArcRecord(
        active_arc=active_arc,  # type: ignore[arg-type]
        borders_slice="slice2",
        borders_json=b2.dump_snapshot_json(),
        borders_messages=["Borders Slice 2 active."],
        legacy_json=leg.dump_snapshot_json(),
        legacy_messages=["Legacy Slice 1 tracked."],
        raven_slice="slice2",
        raven_json=r2.dump_snapshot_json(),
        raven_messages=["Raven Slice 2 tracked."],
        raven_shared_consumables={"item.torch": 4, "item.alchemists_fire": 2},
        vasan_slice="slice2",
        vasan_json=json.dumps(v2.export_schema13_payload(), sort_keys=True),
        vasan_messages=["Vasan Slice 2 tracked."],
        smoking_bay_slice="slice2",
        smoking_bay_json=json.dumps(sb2.export_schema13_payload(), sort_keys=True),
        smoking_bay_messages=["Smoking Bay Slice 2 active."],
    )
    return RegionalSnapshot.from_stored_arc(
        stored,
        campaign_id=record.id,
        revision=record.revision,
        provenance=RegionMigrationProvenance(
            source="legacy_arc_sidecar",
            source_owner_id=record.id,
            source_file="campaign_arcs.sqlite3",
            source_sha256="b" * 64,
            imported_at_revision=record.revision,
        ),
    )


def _create_legacy_v1_db(root: Path, initial: CampaignRecord) -> Path:
    """Create a genuine `PRAGMA user_version = 1` DB containing only `campaigns`."""
    path = root / "campaigns.sqlite3"
    with sqlite3.connect(path) as db:
        db.execute(
            "CREATE TABLE campaigns (id TEXT PRIMARY KEY NOT NULL, "
            "party_id TEXT UNIQUE NOT NULL, revision INTEGER NOT NULL "
            "CHECK (revision >= 0), payload TEXT NOT NULL)"
        )
        db.execute(
            "INSERT INTO campaigns (id, party_id, revision, payload) VALUES (?, ?, ?, ?)",
            (initial.id, initial.party_id, initial.revision, initial.model_dump_json()),
        )
        db.execute("PRAGMA user_version = 1")
    return path


def _db_tables(path: Path) -> set[str]:
    with sqlite3.connect(path) as db:
        rows = db.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'").fetchall()
        return {row[0] for row in rows}


def _db_user_version(path: Path) -> int:
    with sqlite3.connect(path) as db:
        return int(db.execute("PRAGMA user_version").fetchone()[0])


# ---------------------------------------------------------------------------
# 1. Typed RegionalSnapshot validation & legacy StoredArcRecord conversion
# ---------------------------------------------------------------------------


def test_regional_snapshot_round_trips_all_five_arcs_and_legacy_conversion():
    rec = _new_record()
    snap = _all_five_arcs_region(rec)
    assert snap.schema_version == CURRENT_REGION_SCHEMA
    assert snap.format == REGION_FORMAT
    assert snap.has_progress() is True

    raw = snap.canonical_json()
    decoded = decode_regional_snapshot_json(raw)
    assert decoded == snap
    assert decoded.borders is not None and decoded.borders.state.sigrun_dispatch_accepted is True
    assert decoded.raven is not None and decoded.raven.payload.raven_state.slave_revolt_tier == 2
    assert decoded.raven_shared_consumables == {"item.alchemists_fire": 2, "item.torch": 4}

    legacy_dict = decoded.to_stored_arc_dict()
    legacy_obj = StoredArcRecord.model_validate(legacy_dict)
    assert legacy_obj.active_arc == "smoking_bay"
    assert legacy_obj.borders_slice == "slice2"
    assert legacy_obj.raven_slice == "slice2"
    assert legacy_obj.vasan_slice == "slice2"
    assert legacy_obj.smoking_bay_slice == "slice2"

    # Re-loading every underlying arc session proves lossless round-trip.
    b2 = BordersSlice2Session.from_snapshot_json(legacy_obj.borders_json)
    assert b2.state.sigrun_dispatch_accepted is True
    LegacySlice1Session.from_snapshot_json(legacy_obj.legacy_json)
    r2 = RavenCampaignSession.from_snapshot_json(legacy_obj.raven_json)
    assert r2.state.slave_revolt_tier == 2
    VasanSlice2Session.from_schema13_payload(json.loads(legacy_obj.vasan_json))
    SmokingBaySession.from_payload(json.loads(legacy_obj.smoking_bay_json))

    reimported = RegionalSnapshot.from_stored_arc(
        legacy_obj, campaign_id=rec.id, revision=rec.revision, provenance=snap.provenance
    )
    assert reimported == snap


@pytest.mark.parametrize("bundle_name", ["regional_borders", "regional_smoking_bay", "regional_vasan"])
def test_s1_baseline_regional_sidecars_convert_cleanly_without_modifying_fixtures(bundle_name):
    sidecar_path = FIXTURES_ROOT / bundle_name / "campaign_arcs.sqlite3"
    before_sha = _sha256(sidecar_path)
    with sqlite3.connect(sidecar_path) as db:
        rows = db.execute("SELECT owner_id, payload FROM arc_states ORDER BY owner_id").fetchall()
    assert len(rows) == 2
    for owner_id, raw_payload in rows:
        snap = RegionalSnapshot.from_stored_arc_json(
            raw_payload,
            campaign_id=owner_id,
            revision=3,
            provenance=RegionMigrationProvenance(
                source="legacy_arc_sidecar",
                source_owner_id=owner_id,
                source_file="campaign_arcs.sqlite3",
                source_sha256=before_sha,
                imported_at_revision=3,
            ),
        )
        assert snap.has_progress() is True
        decoded = decode_regional_snapshot_json(snap.canonical_json())
        assert decoded == snap
        legacy = StoredArcRecord.model_validate(decoded.to_stored_arc_dict())
        original = StoredArcRecord.model_validate_json(raw_payload)
        assert legacy.active_arc == original.active_arc
        assert RegionalSnapshot.from_stored_arc(
            legacy, campaign_id=owner_id, revision=3, provenance=snap.provenance
        ) == snap
    assert _sha256(sidecar_path) == before_sha


def test_empty_stored_arc_converts_cleanly_with_no_progress():
    cid = str(uuid4())
    snap = RegionalSnapshot.from_stored_arc(StoredArcRecord(), campaign_id=cid, revision=0)
    assert snap.active_arc == "none"
    assert snap.has_progress() is False
    assert StoredArcRecord.model_validate(snap.to_stored_arc_dict()) == StoredArcRecord()


def test_with_revision_and_rebind_return_isolated_validated_copies():
    rec = _new_record()
    snap = _borders_region(rec, slice_name="slice2", sigrun_accepted=True)
    bumped = snap.with_revision(5)
    assert bumped.revision == 5 and snap.revision == 0
    assert bumped.campaign_id == rec.id
    assert bumped.borders is not None and bumped.borders.state.sigrun_dispatch_accepted is True

    new_id = str(uuid4())
    prov = RegionMigrationProvenance(source="manual_save_branch", source_owner_id=rec.id, imported_at_revision=5)
    rebound = bumped.rebind(campaign_id=new_id, revision=2, provenance=prov)
    assert rebound.campaign_id == new_id and rebound.revision == 2
    assert rebound.provenance == prov
    assert bumped.campaign_id == rec.id and bumped.provenance is None


def test_regional_snapshot_rejects_malformed_extra_mismatched_and_non_strict_fields():
    cid = str(uuid4())

    # Invalid UUID / extra fields / bool-as-int / negative values / future schema
    with pytest.raises((ValueError, ValidationError)):
        RegionalSnapshot(campaign_id="not-a-uuid", revision=0)
    with pytest.raises((ValueError, ValidationError)):
        RegionalSnapshot.model_validate({"campaign_id": cid, "revision": 0, "unexpected": 1})
    with pytest.raises((ValueError, ValidationError)):
        RegionalSnapshot.model_validate({"campaign_id": cid, "revision": True})
    with pytest.raises((ValueError, ValidationError)):
        RegionalSnapshot.model_validate({"campaign_id": cid, "revision": -1})
    with pytest.raises((ValueError, ValidationError)):
        RegionalSnapshot.model_validate({"campaign_id": cid, "revision": 0, "schema_version": True})
    with pytest.raises((ValueError, ValidationError)):
        RegionalSnapshot.model_validate({"campaign_id": cid, "revision": 0, "schema_version": 2})
    with pytest.raises((ValueError, ValidationError)):
        RegionalSnapshot.model_validate({"campaign_id": cid, "revision": 0, "active_arc": "borders"})
    with pytest.raises((ValueError, ValidationError)):
        RegionalSnapshot.model_validate(
            {"campaign_id": cid, "revision": 0, "raven_shared_consumables": {"item.torch": True}}
        )
    with pytest.raises((ValueError, ValidationError)):
        RegionalSnapshot.model_validate(
            {"campaign_id": cid, "revision": 0, "raven_shared_consumables": {"item.torch": -1}}
        )
    with pytest.raises((ValueError, ValidationError)):
        RegionalSnapshot.model_validate(
            {"campaign_id": cid, "revision": 0, "raven_shared_consumables": {"": 1}}
        )

    # Legacy StoredArcRecord strictness: extra outer field, slice without json, slice mismatch, corrupt inner json
    with pytest.raises((ValueError, ValidationError)):
        validate_stored_arc_payload({"active_arc": "none", "bogus": 1})
    with pytest.raises((ValueError, ValidationError)):
        validate_stored_arc_payload({"active_arc": "none", "borders_slice": "slice1"})
    with pytest.raises((ValueError, ValidationError)):
        validate_stored_arc_payload(
            {"active_arc": "borders", "borders_slice": "slice1", "borders_json": BordersSlice2Session().dump_snapshot_json()}
        )
    with pytest.raises((ValueError, ValidationError)):
        validate_stored_arc_payload(
            {"active_arc": "raven", "raven_slice": "slice1", "raven_json": RavenCampaignSession(slice_id="slice2").dump_snapshot_json()}
        )
    with pytest.raises((ValueError, ValidationError)):
        validate_stored_arc_payload(
            {
                "active_arc": "vasan",
                "vasan_slice": "slice1",
                "vasan_json": json.dumps(VasanSlice2Session.create_standalone().export_schema13_payload()),
            }
        )
    with pytest.raises((ValueError, ValidationError)):
        validate_stored_arc_payload(
            {
                "active_arc": "smoking_bay",
                "smoking_bay_slice": "slice1",
                "smoking_bay_json": json.dumps(SmokingBaySession(slice_unlocked=2).export_schema13_payload()),
            }
        )
    # Extra field inside inner JSON payload
    sb_raw = SmokingBaySession(slice_unlocked=1).export_schema13_payload()
    sb_raw["extra_unknown_key"] = "bad"
    with pytest.raises((ValueError, ValidationError)):
        validate_stored_arc_payload(
            {"active_arc": "smoking_bay", "smoking_bay_slice": "slice1", "smoking_bay_json": json.dumps(sb_raw)}
        )
    # NaN in inner JSON payload
    with pytest.raises((ValueError, ValidationError)):
        RegionalSnapshot.from_stored_arc_json(
            '{"active_arc": "none", "borders_json": null, "bad_nan": NaN}',
            campaign_id=cid,
            revision=0,
        )
    # Missing top-level key in stored JSON payload
    valid_dict = RegionalSnapshot(campaign_id=cid, revision=0).canonical_dump()
    del valid_dict["provenance"]
    with pytest.raises(ValueError, match="missing or unknown"):
        decode_regional_snapshot_json(json.dumps(valid_dict))

    # Post-construction tampered snapshot caught by validate_regional_snapshot
    tampered = RegionalSnapshot.model_construct(
        schema_version=2, format=REGION_FORMAT, campaign_id=cid, revision=0, active_arc="none"
    )
    with pytest.raises((ValueError, ValidationError)):
        validate_regional_snapshot(tampered)


# ---------------------------------------------------------------------------
# 2. Failure injection & atomic rollback (ZERO split states)
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("fault_point", ["after_campaign_write", "before_region_sql", "after_region_sql", "before_commit"])
def test_create_with_region_fault_rolls_back_both_tables(tmp_path, monkeypatch, fault_point):
    store = CampaignStore(tmp_path)
    rec = _new_record()
    region = _borders_region(rec, slice_name="slice1", location="loc.bmb1.signal_tower")

    orig_write = store._write
    orig_write_region = store._write_region
    orig_commit = store._commit

    if fault_point == "after_campaign_write":
        def fail_write(conn, r, exp):
            orig_write(conn, r, exp)
            raise OSError("injected failure between campaigns write and campaign_regions write")
        monkeypatch.setattr(store, "_write", fail_write)
    elif fault_point == "before_region_sql":
        def fail_before_region(conn, reg, exp):
            raise OSError("injected failure right before campaign_regions SQL")
        monkeypatch.setattr(store, "_write_region", fail_before_region)
    elif fault_point == "after_region_sql":
        def fail_after_region(conn, reg, exp):
            orig_write_region(conn, reg, exp)
            raise OSError("injected failure after both SQL writes before COMMIT")
        monkeypatch.setattr(store, "_write_region", fail_after_region)
    else:
        def fail_commit(conn):
            raise OSError("injected failure at COMMIT")
        monkeypatch.setattr(store, "_commit", fail_commit)

    with pytest.raises(OSError, match="injected failure"):
        store.create_with_region(rec, region)

    # Fresh raw sqlite3 connection AND fresh CampaignStore see completely empty DB.
    with sqlite3.connect(store.path) as raw_db:
        assert raw_db.execute("SELECT COUNT(*) FROM campaigns").fetchone()[0] == 0
        assert raw_db.execute("SELECT COUNT(*) FROM campaign_regions").fetchone()[0] == 0
    restarted = CampaignStore(tmp_path)
    assert restarted.list_records() == []
    with pytest.raises(KeyError):
        restarted.get_with_region(rec.id)

    # Retrying once after fault clears publishes both cleanly.
    monkeypatch.undo()
    store.create_with_region(rec, region)
    loaded_rec, loaded_reg = CampaignStore(tmp_path).get_with_region(rec.id)
    assert loaded_rec == rec and loaded_reg == region


@pytest.mark.parametrize("had_existing_region", [False, True])
@pytest.mark.parametrize("fault_point", ["after_campaign_write", "before_region_sql", "after_region_sql", "before_commit"])
def test_put_with_region_fault_rolls_back_both_tables(tmp_path, monkeypatch, had_existing_region, fault_point):
    store = CampaignStore(tmp_path)
    v0 = _new_record()
    reg0 = _borders_region(v0, slice_name="slice1", location="loc.bm.harbor") if had_existing_region else None
    store.create_with_region(v0, reg0)

    v1 = _advanced(v0, elapsed_delta=1200)
    reg1 = _borders_region(v1, slice_name="slice1", location="loc.bmb1.signal_tower")

    orig_write = store._write
    orig_write_region = store._write_region

    if fault_point == "after_campaign_write":
        def fail_write(conn, r, exp):
            orig_write(conn, r, exp)
            raise OSError("injected failure after campaigns update")
        monkeypatch.setattr(store, "_write", fail_write)
    elif fault_point == "before_region_sql":
        def fail_before_region(conn, reg, exp):
            raise OSError("injected failure before region write")
        monkeypatch.setattr(store, "_write_region", fail_before_region)
    elif fault_point == "after_region_sql":
        def fail_after_region(conn, reg, exp):
            orig_write_region(conn, reg, exp)
            raise OSError("injected failure after region write")
        monkeypatch.setattr(store, "_write_region", fail_after_region)
    else:
        def fail_commit(conn):
            raise OSError("injected failure at COMMIT")
        monkeypatch.setattr(store, "_commit", fail_commit)

    with pytest.raises(OSError, match="injected failure"):
        store.put_with_region(v1, reg1, expected_revision=v0.revision)

    # Fresh raw sqlite3 connection sees 100% old version, zero split!
    with sqlite3.connect(store.path) as raw_db:
        c_row = raw_db.execute("SELECT revision FROM campaigns WHERE id=?", (v0.id,)).fetchone()
        r_row = raw_db.execute("SELECT revision FROM campaign_regions WHERE campaign_id=?", (v0.id,)).fetchone()
        assert c_row == (v0.revision,)
        if had_existing_region:
            assert r_row == (v0.revision,)
        else:
            assert r_row is None

    restarted = CampaignStore(tmp_path)
    loaded_rec, loaded_reg = restarted.get_with_region(v0.id)
    assert loaded_rec == v0
    assert loaded_reg == reg0

    # Retrying once after fault clears advances both atomically.
    monkeypatch.undo()
    store.put_with_region(v1, reg1, expected_revision=v0.revision)
    after_rec, after_reg = CampaignStore(tmp_path).get_with_region(v0.id)
    assert after_rec == v1 and after_reg == reg1


@pytest.mark.parametrize("fault_point", ["before_region_sql", "before_commit"])
def test_migrate_with_region_fault_rolls_back_both_tables(tmp_path, monkeypatch, fault_point):
    store = CampaignStore(tmp_path)
    v0 = _new_record()
    reg0 = _borders_region(v0, slice_name="slice1", location="loc.bm.harbor")
    store.create_with_region(v0, reg0)

    v1 = _advanced(v0)
    v1.packages.append(PackagePin(id="blackmarsh_undercastle", version=2, fingerprint="c" * 64))
    v1.migrations.append(join_migration("blackmarsh_undercastle", 2))
    reg1 = _borders_region(v1, slice_name="slice1", location="loc.bmb1.fishing_dock")

    if fault_point == "before_region_sql":
        monkeypatch.setattr(store, "_write_region", lambda conn, reg, exp: (_ for _ in ()).throw(OSError("injected")))
    else:
        monkeypatch.setattr(store, "_commit", lambda conn: (_ for _ in ()).throw(OSError("injected")))

    with pytest.raises(OSError, match="injected"):
        store.migrate_with_region(v1, reg1, expected_revision=v0.revision)

    loaded_rec, loaded_reg = CampaignStore(tmp_path).get_with_region(v0.id)
    assert loaded_rec == v0 and loaded_reg == reg0


def test_ordinary_put_fault_during_region_sync_rolls_back_both_tables(tmp_path, monkeypatch):
    store = CampaignStore(tmp_path)
    v0 = _new_record()
    reg0 = _borders_region(v0, slice_name="slice2", sigrun_accepted=True)
    store.create_with_region(v0, reg0)

    monkeypatch.setattr(store, "_write_region", lambda conn, reg, exp: (_ for _ in ()).throw(OSError("sync failure")))
    with pytest.raises(OSError, match="sync failure"):
        store.put(_advanced(v0, elapsed_delta=0), expected_revision=v0.revision)

    restarted = CampaignStore(tmp_path)
    loaded_rec, loaded_reg = restarted.get_with_region(v0.id)
    assert loaded_rec == v0 and loaded_reg == reg0


# ---------------------------------------------------------------------------
# 3. Concurrent writers racing on put_with_region / put / import_region
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("seed_region", [False, True])
def test_concurrent_put_with_region_has_single_winner_and_consistent_pair(tmp_path, seed_region):
    first, second = CampaignStore(tmp_path), CampaignStore(tmp_path)
    v0 = _new_record()
    reg0 = _borders_region(v0, slice_name="slice1", location="loc.bm.harbor") if seed_region else None
    first.create_with_region(v0, reg0)
    barrier = Barrier(2)

    specs = [
        (first, 1200, "loc.bmb1.signal_tower"),
        (second, 2400, "loc.bmb1.inuacus_gate"),
    ]

    def race(args):
        store, delta, loc = args
        current = store.get(v0.id)
        cand_rec = _advanced(current, elapsed_delta=delta)
        cand_reg = _borders_region(cand_rec, slice_name="slice1", location=loc)
        barrier.wait(timeout=5)
        try:
            store.put_with_region(cand_rec, cand_reg, expected_revision=current.revision)
            return ("published", cand_rec, cand_reg)
        except CampaignConflict:
            return ("stale", None, None)

    with ThreadPoolExecutor(max_workers=2) as pool:
        outcomes = list(pool.map(race, specs))

    statuses = sorted(item[0] for item in outcomes)
    assert statuses == ["published", "stale"]
    winner_rec, winner_reg = next((item[1], item[2]) for item in outcomes if item[0] == "published")

    restarted = CampaignStore(tmp_path)
    stored_rec, stored_reg = restarted.get_with_region(v0.id)
    assert stored_rec == winner_rec
    assert stored_reg == winner_reg
    assert stored_rec.revision == stored_reg.revision == v0.revision + 1


def test_concurrent_ordinary_put_vs_put_with_region_never_splits(tmp_path):
    first, second = CampaignStore(tmp_path), CampaignStore(tmp_path)
    v0 = _new_record()
    reg0 = _borders_region(v0, slice_name="slice1", location="loc.bm.harbor", active_arc="none")
    first.create_with_region(v0, reg0)
    barrier = Barrier(2)

    def ordinary_writer():
        cur = first.get(v0.id)
        nxt = _advanced(cur, elapsed_delta=60)
        barrier.wait(timeout=5)
        try:
            first.put(nxt, expected_revision=cur.revision)
            return ("ordinary", nxt, reg0.with_revision(nxt.revision))
        except CampaignConflict:
            return ("stale", None, None)

    def regional_writer():
        cur = second.get(v0.id)
        nxt = _advanced(cur, elapsed_delta=1200)
        reg = _borders_region(nxt, slice_name="slice1", location="loc.bmb1.signal_tower")
        barrier.wait(timeout=5)
        try:
            second.put_with_region(nxt, reg, expected_revision=cur.revision)
            return ("regional", nxt, reg)
        except CampaignConflict:
            return ("stale", None, None)

    with ThreadPoolExecutor(max_workers=2) as pool:
        f1 = pool.submit(ordinary_writer)
        f2 = pool.submit(regional_writer)
        results = [f1.result(), f2.result()]

    winners = [row for row in results if row[0] != "stale"]
    assert len(winners) == 1
    _, expected_rec, expected_reg = winners[0]
    stored_rec, stored_reg = CampaignStore(tmp_path).get_with_region(v0.id)
    assert stored_rec == expected_rec and stored_reg == expected_reg


def test_concurrent_import_region_imports_exactly_once(tmp_path):
    first, second = CampaignStore(tmp_path), CampaignStore(tmp_path)
    v0 = _new_record()
    first.create(v0)
    reg_a = _borders_region(v0, slice_name="slice1", location="loc.bmb1.signal_tower")
    reg_b = _borders_region(v0, slice_name="slice1", location="loc.bmb1.inuacus_gate")
    barrier = Barrier(2)

    def run_import(args):
        store, reg = args
        barrier.wait(timeout=5)
        return store.import_region(reg, expected_revision=v0.revision), reg

    with ThreadPoolExecutor(max_workers=2) as pool:
        outcomes = list(pool.map(run_import, [(first, reg_a), (second, reg_b)]))

    assert sorted(flag for flag, _ in outcomes) == [False, True]
    winner_reg = next(reg for flag, reg in outcomes if flag)
    assert CampaignStore(tmp_path).get_region(v0.id) == winner_reg


# ---------------------------------------------------------------------------
# 4. Non-regional put / migrate preserve existing regional progress
# ---------------------------------------------------------------------------


def test_ordinary_put_and_migrate_preserve_existing_regional_snapshot_and_align_revision(tmp_path):
    store = CampaignStore(tmp_path)
    v0 = _new_record()
    reg0 = _all_five_arcs_region(v0, active_arc="none")
    store.create_with_region(v0, reg0)

    # Ordinary non-regional put advances campaign revision 0 -> 1
    v1 = _advanced(v0, elapsed_delta=30)
    store.put(v1, expected_revision=0)
    got1, got_reg1 = CampaignStore(tmp_path).get_with_region(v0.id)
    assert got1 == v1
    assert got_reg1 == reg0.with_revision(1)
    assert got_reg1 is not None and got_reg1.borders is not None
    assert got_reg1.borders.state.sigrun_dispatch_accepted is True
    assert got_reg1.raven_shared_consumables == {"item.alchemists_fire": 2, "item.torch": 4}

    # Ordinary non-regional migrate (district join) advances 1 -> 2
    v2 = _advanced(v1, elapsed_delta=10)
    v2.packages.append(PackagePin(id="blackmarsh_undercastle", version=2, fingerprint="c" * 64))
    v2.migrations.append(join_migration("blackmarsh_undercastle", 2))
    store.migrate(v2, expected_revision=1)
    got2, got_reg2 = CampaignStore(tmp_path).get_with_region(v0.id)
    assert got2 == v2
    assert got_reg2 == reg0.with_revision(2)

    # Ordinary non-regional migrate (BM17 district upgrade) advances 2 -> 3
    v3 = _advanced(v2, elapsed_delta=10)
    v3.packages[1] = PackagePin(id="blackmarsh_undercastle", version=3, fingerprint="d" * 64)
    v3.migrations.append(upgrade_migration("blackmarsh_undercastle", 2, 3))
    store.migrate(v3, expected_revision=2)
    got3, got_reg3 = CampaignStore(tmp_path).get_with_region(v0.id)
    assert got3 == v3
    assert got_reg3 == reg0.with_revision(3)

    # Explicit put_with_region(..., None) and migrate_with_region(..., None) ALSO preserve existing region.
    v4 = _advanced(v3, elapsed_delta=10)
    store.put_with_region(v4, None, expected_revision=3)
    got4, got_reg4 = CampaignStore(tmp_path).get_with_region(v0.id)
    assert got4 == v4 and got_reg4 == reg0.with_revision(4)

    v5 = _advanced(v4, elapsed_delta=10)
    v5.packages.append(PackagePin(id="blackmarsh_botanical", version=1, fingerprint="e" * 64))
    v5.migrations.append(join_migration("blackmarsh_botanical", 1))
    store.migrate_with_region(v5, None, expected_revision=4)
    got5, got_reg5 = CampaignStore(tmp_path).get_with_region(v0.id)
    assert got5 == v5 and got_reg5 == reg0.with_revision(5)


# ---------------------------------------------------------------------------
# 5. Legacy PRAGMA user_version = 1 compatibility & atomic v1 -> v2 upgrade
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("fixture_name", ["exploration", "legacy_schema12_exploration"])
def test_s1_user_version_1_baseline_opens_read_only_with_zero_byte_changes(tmp_path, fixture_name):
    src = FIXTURES_ROOT / fixture_name / "campaigns.sqlite3"
    dst = tmp_path / "campaigns.sqlite3"
    shutil.copy2(src, dst)
    before_sha = _sha256(dst)
    assert _db_user_version(dst) == DB_VERSION_V1
    assert _db_tables(dst) == {"campaigns"}

    store = CampaignStore(tmp_path)
    records = store.list_records()
    entries = store.list_entries()
    assert len(records) == 1 and len(entries) == 1
    rec = records[0]
    assert store.get(rec.id) == rec
    assert store.get_region(rec.id) is None
    assert store.get_with_region(rec.id) == (rec, None)

    # Zero byte modifications on open and all read-only operations!
    assert _sha256(dst) == before_sha
    assert _db_user_version(dst) == DB_VERSION_V1
    assert _db_tables(dst) == {"campaigns"}


def test_v1_database_supports_ordinary_updates_and_atomic_upgrade_with_rollback(tmp_path, monkeypatch):
    v0 = _new_record()
    db_path = _create_legacy_v1_db(tmp_path, v0)
    before_sha = _sha256(db_path)

    # Read-only open does not touch file bytes.
    store = CampaignStore(tmp_path)
    assert store.get_with_region(v0.id) == (v0, None)
    assert _sha256(db_path) == before_sha

    # Ordinary non-regional put keeps user_version = 1 cleanly.
    v1 = _advanced(v0)
    store.put(v1, expected_revision=0)
    assert _db_user_version(db_path) == DB_VERSION_V1
    assert _db_tables(db_path) == {"campaigns"}
    assert store.get_with_region(v0.id) == (v1, None)

    # First regional write with injected failure rolls back BOTH data AND v1->v2 DDL upgrade!
    v2 = _advanced(v1, elapsed_delta=1200)
    reg2 = _borders_region(v2, slice_name="slice1", location="loc.bmb1.signal_tower")
    monkeypatch.setattr(store, "_commit", lambda conn: (_ for _ in ()).throw(OSError("crash before commit")))
    with pytest.raises(OSError, match="crash before commit"):
        store.put_with_region(v2, reg2, expected_revision=1)

    assert _db_user_version(db_path) == DB_VERSION_V1
    assert _db_tables(db_path) == {"campaigns"}
    assert CampaignStore(tmp_path).get_with_region(v0.id) == (v1, None)

    # Retry succeeds and upgrades atomically to user_version = 2.
    monkeypatch.undo()
    store.put_with_region(v2, reg2, expected_revision=1)
    assert _db_user_version(db_path) == DB_VERSION_CURRENT
    assert _db_tables(db_path) == {"campaigns", "campaign_regions"}
    assert CampaignStore(tmp_path).get_with_region(v0.id) == (v2, reg2)


def test_v1_import_region_from_s1_regional_borders_bundle_is_atomic_and_idempotent(tmp_path, monkeypatch):
    src_dir = FIXTURES_ROOT / "regional_borders"
    shutil.copy2(src_dir / "campaigns.sqlite3", tmp_path / "campaigns.sqlite3")
    shutil.copy2(src_dir / "campaign_arcs.sqlite3", tmp_path / "campaign_arcs.sqlite3")
    arcs_sha_before = _sha256(tmp_path / "campaign_arcs.sqlite3")

    store = CampaignStore(tmp_path)
    rec = store.list_records()[0]
    assert store.get_region(rec.id) is None

    with sqlite3.connect(tmp_path / "campaign_arcs.sqlite3") as arc_db:
        raw_arc = arc_db.execute("SELECT payload FROM arc_states WHERE owner_id=?", (rec.id,)).fetchone()[0]
    imported = RegionalSnapshot.from_stored_arc_json(
        raw_arc,
        campaign_id=rec.id,
        revision=rec.revision,
        provenance=RegionMigrationProvenance(
            source="legacy_arc_sidecar",
            source_owner_id=rec.id,
            source_file="campaign_arcs.sqlite3",
            source_sha256=arcs_sha_before,
            imported_at_revision=rec.revision,
        ),
    )

    # Inject pre-commit failure on v1 import -> rolls back cleanly to v1!
    monkeypatch.setattr(store, "_commit", lambda conn: (_ for _ in ()).throw(OSError("import crash")))
    with pytest.raises(OSError, match="import crash"):
        store.import_region(imported, expected_revision=rec.revision)
    assert _db_user_version(tmp_path / "campaigns.sqlite3") == DB_VERSION_V1
    assert _db_tables(tmp_path / "campaigns.sqlite3") == {"campaigns"}

    # Clean import upgrades to v2 and returns True.
    monkeypatch.undo()
    assert store.import_region(imported, expected_revision=rec.revision) is True
    assert _db_user_version(tmp_path / "campaigns.sqlite3") == DB_VERSION_CURRENT
    assert CampaignStore(tmp_path).get_region(rec.id) == imported

    # Re-running import_region with stale/different data is idempotent (returns False, never clobbers).
    alt = _borders_region(rec, slice_name="slice1", location="loc.bm.harbor")
    assert store.import_region(alt, expected_revision=rec.revision) is False
    assert CampaignStore(tmp_path).get_region(rec.id) == imported

    # Legacy sidecar remains SHA-256 byte-identical!
    assert _sha256(tmp_path / "campaign_arcs.sqlite3") == arcs_sha_before


# ---------------------------------------------------------------------------
# 6. Mismatched owner/revision, damaged payloads, drift, orphans, damaged schemas
# ---------------------------------------------------------------------------


def test_rejects_mismatched_owner_and_revision_without_mutating_store(tmp_path):
    store = CampaignStore(tmp_path)
    v0 = _new_record()
    other = _new_record()

    wrong_owner = _borders_region(other, slice_name="slice1").with_revision(v0.revision)
    wrong_rev = _borders_region(v0, slice_name="slice1").with_revision(v0.revision + 1)

    with pytest.raises(CampaignConflict, match="campaign_id"):
        store.create_with_region(v0, wrong_owner)
    with pytest.raises(CampaignConflict, match="revision"):
        store.create_with_region(v0, wrong_rev)
    assert store.list_records() == []

    store.create(v0)
    v1 = _advanced(v0)
    with pytest.raises(CampaignConflict, match="campaign_id"):
        store.put_with_region(v1, _borders_region(other).with_revision(1), expected_revision=0)
    with pytest.raises(CampaignConflict, match="revision"):
        store.put_with_region(v1, _borders_region(v0).with_revision(0), expected_revision=0)
    with pytest.raises(CampaignConflict, match="revision"):
        store.import_region(_borders_region(v0).with_revision(1), expected_revision=0)
    with pytest.raises(CampaignConflict, match="revision changed"):
        store.import_region(_borders_region(v0).with_revision(1), expected_revision=1)
    assert store.get_with_region(v0.id) == (v0, None)


def test_hostile_and_unknown_ids_raise_key_error(tmp_path):
    store = CampaignStore(tmp_path)
    v0 = _new_record()
    store.create(v0)
    for bad_id in ("../outside", "' OR 1=1; DROP TABLE campaign_regions; --", str(uuid4())):
        with pytest.raises(KeyError):
            store.get_region(bad_id)
        with pytest.raises(KeyError):
            store.get_with_region(bad_id)
    assert store.get_with_region(v0.id) == (v0, None)


@pytest.mark.parametrize(
    "corrupt_payload",
    [
        "{broken",
        "[]",
        b"\xff",
        json.dumps({"schema_version": 2}),
        json.dumps({"schema_version": True}),
    ],
)
def test_damaged_regional_payload_is_rejected_and_preserved_on_read_and_write(tmp_path, corrupt_payload):
    store = CampaignStore(tmp_path)
    healthy = _new_record()
    damaged = _new_record()
    store.create_with_region(healthy, _borders_region(healthy))
    store.create_with_region(damaged, _borders_region(damaged))

    with sqlite3.connect(store.path) as raw_db:
        raw_db.execute("UPDATE campaign_regions SET payload=? WHERE campaign_id=?", (corrupt_payload, damaged.id))

    for op in (
        lambda: store.get(damaged.id),
        lambda: store.get_region(damaged.id),
        lambda: store.get_with_region(damaged.id),
        lambda: store.put(_advanced(damaged), expected_revision=0),
        lambda: store.put_with_region(_advanced(damaged), _borders_region(_advanced(damaged)), expected_revision=0),
        lambda: store.list_records(),
    ):
        with pytest.raises(RecordUnavailable, match="preserved"):
            op()

    # Damaged bytes are preserved intact.
    with sqlite3.connect(store.path) as raw_db:
        stored_bytes = raw_db.execute(
            "SELECT payload FROM campaign_regions WHERE campaign_id=?", (damaged.id,)
        ).fetchone()[0]
    assert stored_bytes == corrupt_payload

    # list_entries preserves access to healthy sibling campaigns while surfacing the damaged row!
    entries = {entry.id: entry for entry in store.list_entries()}
    assert entries[healthy.id].record == healthy and entries[healthy.id].unavailable_reason is None
    assert entries[damaged.id].record is None and "preserved" in (entries[damaged.id].unavailable_reason or "")
    assert store.get_with_region(healthy.id) == (healthy, _borders_region(healthy))


def test_revision_drift_between_campaigns_and_campaign_regions_raises_record_unavailable(tmp_path):
    store = CampaignStore(tmp_path)
    v0 = _new_record()
    v1 = _advanced(v0)
    store.create_with_region(v0, _borders_region(v0))
    store.put_with_region(v1, _borders_region(v1), expected_revision=0)

    # Tamper campaign_regions back to revision 0 while campaigns stays at revision 1!
    drifted = _borders_region(v0)
    with sqlite3.connect(store.path) as raw_db:
        raw_db.execute(
            "UPDATE campaign_regions SET revision=?, payload=? WHERE campaign_id=?",
            (0, drifted.canonical_json(), v0.id),
        )
    before = store.path.read_bytes()

    for op in (
        lambda: store.get(v0.id),
        lambda: store.get_region(v0.id),
        lambda: store.get_with_region(v0.id),
        lambda: store.put(_advanced(v1), expected_revision=1),
        lambda: store.put_with_region(_advanced(v1), _borders_region(_advanced(v1)), expected_revision=1),
    ):
        with pytest.raises(RecordUnavailable, match="preserved"):
            op()
    assert store.path.read_bytes() == before


def test_orphaned_regional_row_is_surfaced_and_rejected(tmp_path):
    store = CampaignStore(tmp_path)
    healthy = _new_record()
    store.create(healthy)
    orphan_rec = _new_record()
    orphan_reg = _borders_region(orphan_rec)

    with sqlite3.connect(store.path) as raw_db:
        raw_db.execute("PRAGMA foreign_keys = OFF")
        raw_db.execute(
            "INSERT INTO campaign_regions (campaign_id, revision, payload) VALUES (?, ?, ?)",
            (orphan_reg.campaign_id, orphan_reg.revision, orphan_reg.canonical_json()),
        )

    for op in (
        lambda: store.get(orphan_rec.id),
        lambda: store.get_region(orphan_rec.id),
        lambda: store.get_with_region(orphan_rec.id),
        lambda: store.list_records(),
    ):
        with pytest.raises(RecordUnavailable, match="orphaned"):
            op()

    entries = {entry.id: entry for entry in store.list_entries()}
    assert entries[healthy.id].record == healthy and entries[healthy.id].unavailable_reason is None
    assert entries[orphan_rec.id].record is None and "orphaned" in (entries[orphan_rec.id].unavailable_reason or "")


@pytest.mark.parametrize(
    "setup_sql,user_version,match",
    [
        # Future user_version = 3
        (
            [
                "CREATE TABLE campaigns (id TEXT PRIMARY KEY NOT NULL, party_id TEXT UNIQUE NOT NULL, revision INTEGER NOT NULL CHECK (revision >= 0), payload TEXT NOT NULL)",
                "CREATE TABLE campaign_regions (campaign_id TEXT PRIMARY KEY NOT NULL REFERENCES campaigns(id), revision INTEGER NOT NULL CHECK (revision >= 0), payload TEXT NOT NULL)",
            ],
            3,
            "unsupported database version",
        ),
        # v1 DB unexpectedly containing campaign_regions
        (
            [
                "CREATE TABLE campaigns (id TEXT PRIMARY KEY NOT NULL, party_id TEXT UNIQUE NOT NULL, revision INTEGER NOT NULL CHECK (revision >= 0), payload TEXT NOT NULL)",
                "CREATE TABLE campaign_regions (campaign_id TEXT PRIMARY KEY NOT NULL REFERENCES campaigns(id), revision INTEGER NOT NULL CHECK (revision >= 0), payload TEXT NOT NULL)",
            ],
            1,
            "damaged or incompatible",
        ),
        # v2 DB missing campaign_regions table
        (
            [
                "CREATE TABLE campaigns (id TEXT PRIMARY KEY NOT NULL, party_id TEXT UNIQUE NOT NULL, revision INTEGER NOT NULL CHECK (revision >= 0), payload TEXT NOT NULL)",
            ],
            2,
            "regional database schema",
        ),
        # v2 DB where campaign_regions lacks PRIMARY KEY
        (
            [
                "CREATE TABLE campaigns (id TEXT PRIMARY KEY NOT NULL, party_id TEXT UNIQUE NOT NULL, revision INTEGER NOT NULL CHECK (revision >= 0), payload TEXT NOT NULL)",
                "CREATE TABLE campaign_regions (campaign_id TEXT NOT NULL REFERENCES campaigns(id), revision INTEGER NOT NULL CHECK (revision >= 0), payload TEXT NOT NULL)",
            ],
            2,
            "regional database",
        ),
        # v2 DB where campaign_regions lacks FOREIGN KEY
        (
            [
                "CREATE TABLE campaigns (id TEXT PRIMARY KEY NOT NULL, party_id TEXT UNIQUE NOT NULL, revision INTEGER NOT NULL CHECK (revision >= 0), payload TEXT NOT NULL)",
                "CREATE TABLE campaign_regions (campaign_id TEXT PRIMARY KEY NOT NULL, revision INTEGER NOT NULL CHECK (revision >= 0), payload TEXT NOT NULL)",
            ],
            2,
            "regional database ownership constraints",
        ),
        # v2 DB where campaign_regions lacks CHECK (revision >= 0)
        (
            [
                "CREATE TABLE campaigns (id TEXT PRIMARY KEY NOT NULL, party_id TEXT UNIQUE NOT NULL, revision INTEGER NOT NULL CHECK (revision >= 0), payload TEXT NOT NULL)",
                "CREATE TABLE campaign_regions (campaign_id TEXT PRIMARY KEY NOT NULL REFERENCES campaigns(id), revision INTEGER NOT NULL, payload TEXT NOT NULL)",
            ],
            2,
            "regional database ownership constraints",
        ),
        # v2 DB where campaign_regions has an unexpected column
        (
            [
                "CREATE TABLE campaigns (id TEXT PRIMARY KEY NOT NULL, party_id TEXT UNIQUE NOT NULL, revision INTEGER NOT NULL CHECK (revision >= 0), payload TEXT NOT NULL)",
                "CREATE TABLE campaign_regions (campaign_id TEXT PRIMARY KEY NOT NULL REFERENCES campaigns(id), revision INTEGER NOT NULL CHECK (revision >= 0), payload TEXT NOT NULL, extra TEXT)",
            ],
            2,
            "regional database schema",
        ),
    ],
)
def test_damaged_or_future_database_schema_is_rejected_and_preserved(tmp_path, setup_sql, user_version, match):
    db_path = tmp_path / "campaigns.sqlite3"
    with sqlite3.connect(db_path) as db:
        for stmt in setup_sql:
            db.execute(stmt)
        db.execute(f"PRAGMA user_version = {user_version}")
    before = db_path.read_bytes()

    with pytest.raises(RecordUnavailable, match=match):
        CampaignStore(tmp_path)
    assert db_path.read_bytes() == before


def test_brand_new_store_single_file_v2_and_isolated_return_values(tmp_path):
    store = CampaignStore(tmp_path)
    assert sorted(p.name for p in tmp_path.iterdir()) == ["campaigns.sqlite3"]
    assert _db_user_version(store.path) == DB_VERSION_CURRENT
    assert _db_tables(store.path) == {"campaigns", "campaign_regions"}

    v0 = _new_record()
    reg0 = _all_five_arcs_region(v0)
    store.create_with_region(v0, reg0)

    got_rec, got_reg = store.get_with_region(v0.id)
    assert got_rec == v0 and got_reg == reg0
    assert got_reg is not None
    # Mutating returned copies must never leak back into SQLite or subsequent reads.
    got_rec.snapshot.state.party.records.clear()
    got_reg.messages.borders.append("mutated")
    got_reg.raven_shared_consumables["item.torch"] = 999
    if got_reg.borders is not None:
        got_reg.borders.state.sigrun_dispatch_accepted = False

    fresh_rec, fresh_reg = CampaignStore(tmp_path).get_with_region(v0.id)
    assert fresh_rec == v0 and fresh_reg == reg0
    assert store.get_region(v0.id) == reg0


def test_canonical_json_is_deterministic_across_set_insertion_orders():
    cid = str(uuid4())
    v_a = VasanSlice1Session.create_new()
    for fact in ("fact.bmv.z_last", "fact.bmv.a_first", "fact.bmv.m_mid"):
        v_a.state.facts.add(fact)
    v_b = VasanSlice1Session.create_new()
    for fact in ("fact.bmv.m_mid", "fact.bmv.z_last", "fact.bmv.a_first"):
        v_b.state.facts.add(fact)

    snap_a = RegionalSnapshot.from_stored_arc(
        StoredArcRecord(
            active_arc="vasan",
            vasan_slice="slice1",
            vasan_json=json.dumps(v_a.export_schema13_payload(), sort_keys=True),
        ),
        campaign_id=cid,
        revision=0,
    )
    snap_b = RegionalSnapshot.from_stored_arc(
        StoredArcRecord(
            active_arc="vasan",
            vasan_slice="slice1",
            vasan_json=json.dumps(v_b.export_schema13_payload(), sort_keys=True),
        ),
        campaign_id=cid,
        revision=0,
    )
    assert snap_a.canonical_json() == snap_b.canonical_json()


@pytest.mark.parametrize("operation", ["create_with_region", "migrate_with_region"])
def test_v1_create_and_migrate_with_region_upgrade_atomically_and_roll_back_on_fault(
    tmp_path, monkeypatch, operation
):
    seed = _new_record()
    db_path = _create_legacy_v1_db(tmp_path, seed)
    store = CampaignStore(tmp_path)

    if operation == "create_with_region":
        target_rec = _new_record()
        target_reg = _borders_region(target_rec, slice_name="slice1", location="loc.bmb1.signal_tower")
        invoke = lambda: store.create_with_region(target_rec, target_reg)
    else:
        target_rec = _advanced(seed)
        target_rec.packages.append(PackagePin(id="blackmarsh_undercastle", version=2, fingerprint="c" * 64))
        target_rec.migrations.append(join_migration("blackmarsh_undercastle", 2))
        target_reg = _borders_region(target_rec, slice_name="slice1", location="loc.bmb1.signal_tower")
        invoke = lambda: store.migrate_with_region(target_rec, target_reg, expected_revision=seed.revision)

    monkeypatch.setattr(store, "_commit", lambda conn: (_ for _ in ()).throw(OSError("v1 upgrade crash")))
    with pytest.raises(OSError, match="v1 upgrade crash"):
        invoke()

    assert _db_user_version(db_path) == DB_VERSION_V1
    assert _db_tables(db_path) == {"campaigns"}
    assert CampaignStore(tmp_path).list_records() == [seed]

    monkeypatch.undo()
    invoke()
    assert _db_user_version(db_path) == DB_VERSION_CURRENT
    assert _db_tables(db_path) == {"campaigns", "campaign_regions"}
    assert CampaignStore(tmp_path).get_with_region(target_rec.id) == (target_rec, target_reg)


def test_existing_v1_store_handle_sees_peer_v1_to_v2_upgrade(tmp_path):
    v0 = _new_record()
    _create_legacy_v1_db(tmp_path, v0)
    reader = CampaignStore(tmp_path)
    writer = CampaignStore(tmp_path)
    assert reader.get_with_region(v0.id) == (v0, None)

    v1 = _advanced(v0, elapsed_delta=1200)
    reg1 = _borders_region(v1, slice_name="slice1", location="loc.bmb1.signal_tower")
    writer.put_with_region(v1, reg1, expected_revision=0)

    # Pre-existing handle opened during v1 immediately reads upgraded v2 state.
    assert reader.get_with_region(v0.id) == (v1, reg1)
    assert reader.get_region(v0.id) == reg1


@pytest.mark.parametrize("tamper_field", ["campaign_id", "revision"])
def test_indexed_vs_payload_mismatch_in_campaign_regions_raises_record_unavailable(tmp_path, tamper_field):
    store = CampaignStore(tmp_path)
    v0 = _new_record()
    reg0 = _borders_region(v0)
    store.create_with_region(v0, reg0)

    tampered_data = reg0.canonical_dump()
    if tamper_field == "campaign_id":
        tampered_data["campaign_id"] = str(uuid4())
    else:
        tampered_data["revision"] = 9
    tampered_json = json.dumps(tampered_data, sort_keys=True)
    with sqlite3.connect(store.path) as raw_db:
        raw_db.execute("UPDATE campaign_regions SET payload=? WHERE campaign_id=?", (tampered_json, v0.id))
    before = store.path.read_bytes()

    with pytest.raises(RecordUnavailable, match="preserved"):
        store.get_region(v0.id)
    with pytest.raises(RecordUnavailable, match="preserved"):
        store.get_with_region(v0.id)
    assert store.path.read_bytes() == before


def test_sqlite_operational_error_during_region_write_rolls_back_and_raises_record_unavailable(tmp_path, monkeypatch):
    store = CampaignStore(tmp_path)
    v0 = _new_record()
    reg0 = _borders_region(v0, slice_name="slice1", location="loc.bm.harbor")
    store.create_with_region(v0, reg0)

    v1 = _advanced(v0, elapsed_delta=600)
    reg1 = _borders_region(v1, slice_name="slice1", location="loc.bmb1.signal_tower")

    def disk_error(conn, region, expected_revision):
        raise sqlite3.OperationalError("database or disk is full")

    monkeypatch.setattr(store, "_write_region", disk_error)
    with pytest.raises(RecordUnavailable, match="preserved"):
        store.put_with_region(v1, reg1, expected_revision=0)

    assert CampaignStore(tmp_path).get_with_region(v0.id) == (v0, reg0)


# ---------------------------------------------------------------------------
# 7. Blocker 5 regressions: single-snapshot consistent reads under concurrency
# ---------------------------------------------------------------------------


def test_blocker5_get_with_region_list_records_and_list_entries_single_snapshot_under_interleaving(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
):
    """A writer committing between campaign decode and regional reads must never produce mixed revisions or false RecordUnavailable."""
    import threading

    writer = CampaignStore(tmp_path)
    reader = CampaignStore(tmp_path)

    v0 = _new_record()
    reg0 = _borders_region(v0, slice_name="slice1", location="loc.bmb1.signal_tower")
    writer.create_with_region(v0, reg0)
    sibling = _new_record()
    writer.create(sibling)

    # 1. Deterministic hook interleaving during get_with_region: writer commits v0 -> v1 on first _decode call!
    v1 = _advanced(v0, elapsed_delta=1200)
    reg1 = _borders_region(v1, slice_name="slice1", location="loc.bmb1.fishing_dock")
    orig_decode = CampaignStore._decode
    fired = {"get": False, "list": False, "entries": False}

    def interleave_on_get(self, row):
        rec = orig_decode(self, row)
        if self is reader and not fired["get"] and rec.id == v0.id:
            fired["get"] = True
            writer.put_with_region(v1, reg1, expected_revision=0)
        return rec

    monkeypatch.setattr(CampaignStore, "_decode", interleave_on_get)
    got_rec, got_reg = reader.get_with_region(v0.id)
    monkeypatch.undo()

    assert fired["get"] is True
    assert got_rec.revision == 0
    assert got_reg is not None and got_reg.revision == 0
    assert got_reg.borders is not None and got_reg.borders.state.location == "loc.bmb1.signal_tower"
    # Fresh read after commit sees complete revision 1!
    fresh_rec, fresh_reg = CampaignStore(tmp_path).get_with_region(v0.id)
    assert fresh_rec.revision == 1 and fresh_reg == reg1

    # 2. Deterministic hook interleaving during list_records: writer updates v1 -> v2 AND inserts a new campaign+region!
    v2 = _advanced(v1, elapsed_delta=600)
    reg2 = _borders_region(v2, slice_name="slice1", location="loc.bmb1.inuacus_gate")
    new_camp = _new_record()
    new_reg = _borders_region(new_camp, slice_name="slice1", location="loc.bm.harbor")

    def interleave_on_list_records(self, row):
        rec = orig_decode(self, row)
        if self is reader and not fired["list"]:
            fired["list"] = True
            writer.put_with_region(v2, reg2, expected_revision=1)
            writer.create_with_region(new_camp, new_reg)
        return rec

    monkeypatch.setattr(CampaignStore, "_decode", interleave_on_list_records)
    listed_records = reader.list_records()
    monkeypatch.undo()

    assert fired["list"] is True
    listed_by_id = {r.id: r for r in listed_records}
    assert listed_by_id[v0.id].revision == 1
    assert sibling.id in listed_by_id

    # 3. Deterministic hook interleaving during list_entries: writer updates v2 -> v3 AND creates another campaign+region!
    v3 = _advanced(v2, elapsed_delta=600)
    reg3 = _borders_region(v3, slice_name="slice1", location="loc.bmb1.blackoak_gate")
    new_camp2 = _new_record()
    new_reg2 = _borders_region(new_camp2, slice_name="slice1", location="loc.bm.harbor")

    def interleave_on_list_entries(self, row):
        rec = orig_decode(self, row)
        if self is reader and not fired["entries"]:
            fired["entries"] = True
            writer.put_with_region(v3, reg3, expected_revision=2)
            writer.create_with_region(new_camp2, new_reg2)
        return rec

    monkeypatch.setattr(CampaignStore, "_decode", interleave_on_list_entries)
    entries = reader.list_entries()
    monkeypatch.undo()

    assert fired["entries"] is True
    assert all(e.unavailable_reason is None and e.record is not None for e in entries)
    entries_by_id = {e.id: e.record for e in entries}
    assert entries_by_id[v0.id].revision == 2

    # 4. Deterministic two-thread v1 -> v2 upgrade concurrency (Event-synchronized, zero sleeps!):
    v1_dir = tmp_path / "v1_upgrade_race"
    v1_dir.mkdir()
    v1_seed = _new_record()
    _create_legacy_v1_db(v1_dir, v1_seed)
    v1_reader = CampaignStore(v1_dir)
    v1_writer = CampaignStore(v1_dir)

    schema_checked = threading.Event()
    writer_started = threading.Event()
    orig_check_schema = CampaignStore._check_schema

    def pause_inside_read_snapshot(self, conn):
        ver = orig_check_schema(self, conn)
        if self is v1_reader and not schema_checked.is_set():
            schema_checked.set()
            assert writer_started.wait(timeout=5)
        return ver

    v1_next = _advanced(v1_seed, elapsed_delta=1200)
    v1_next_reg = _borders_region(v1_next, slice_name="slice1", location="loc.bmb1.signal_tower")
    writer_err: list[Exception] = []

    def run_upgrade_writer():
        assert schema_checked.wait(timeout=5)
        writer_started.set()
        try:
            v1_writer.put_with_region(v1_next, v1_next_reg, expected_revision=0)
        except Exception as exc:
            writer_err.append(exc)

    monkeypatch.setattr(CampaignStore, "_check_schema", pause_inside_read_snapshot)
    t = threading.Thread(target=run_upgrade_writer)
    t.start()
    try:
        r_rec, r_reg = v1_reader.get_with_region(v1_seed.id)
    finally:
        t.join(timeout=10)
        monkeypatch.undo()

    assert not writer_err, f"Concurrent writer failed: {writer_err}"
    assert r_rec == v1_seed and r_reg is None
    after_rec, after_reg = CampaignStore(v1_dir).get_with_region(v1_seed.id)
    assert after_rec == v1_next and after_reg == v1_next_reg

