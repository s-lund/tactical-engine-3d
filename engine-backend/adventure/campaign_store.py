"""Atomic district campaign records and revision-bound regional snapshots.

Separate from legacy character/save files. Supports both `PRAGMA user_version = 1`
(legacy `campaigns`-only databases, opened read-only without mutating bytes) and
`PRAGMA user_version = 2` (`campaigns` + `campaign_regions` in one SQLite database
and one `BEGIN IMMEDIATE` transaction per commit).
"""
from __future__ import annotations

from collections import OrderedDict
from contextlib import closing, contextmanager
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import sqlite3
import tempfile
from threading import RLock
from typing import Any, Iterator, Literal

from pydantic import BaseModel, ConfigDict, ValidationError

from adventure.campaign_live_storage import (
    LIVE_CHECKPOINT_TABLE,
    PREFERENCES_TABLE,
    CampaignPreferences,
    LiveCheckpointIndex,
    PreferenceRead,
    TableStatus,
    check_optional_table,
    create_optional_table,
    decode_preferences,
    default_preferences,
    index_from_row,
    may_replace,
    payload_sha256,
)
from adventure.campaign_regions import (
    LEGACY_ARC_SIDECAR_FILENAME,
    RegionalSnapshot,
    _canonicalize,
    _strict_json_loads,
    decode_regional_snapshot_json,
    read_legacy_arc_sidecar_snapshot,
    validate_legacy_sidecar_consistency,
    validate_owner_region_ledger_completeness,
    validate_regional_snapshot,
)
from adventure.campaign_state import CampaignRecord, CURRENT_SCHEMA, upgrade_migration
from storage_records import RecordUnavailable


_DECODE_CACHE_LOCK = RLock()
_DECODED_RECORD_CACHE: OrderedDict[str, CampaignRecord] = OrderedDict()
_DECODED_REGION_CACHE: OrderedDict[str, RegionalSnapshot] = OrderedDict()
_DECODE_CACHE_MAX = 64


class CampaignConflict(ValueError):
    """A write conflicts with an existing owner, identity, or revision."""


class LiveCheckpointRead(BaseModel):
    """Read-only view of one optional `campaign_live_checkpoints` row (never raises for damage)."""
    model_config = ConfigDict(extra="forbid", frozen=True)
    table_status: TableStatus
    row_present: bool
    index: LiveCheckpointIndex | None = None
    payload: Any = None


class CampaignEntry(BaseModel):
    """A listing entry preserves visibility of unavailable rows without loading them.

    `region`, `preferences` and `live_checkpoint` come from the same read snapshot
    as `record`, so recovery choices are never assessed across two revisions.
    """
    model_config = ConfigDict(extra="forbid")
    id: str
    record: CampaignRecord | None = None
    unavailable_reason: str | None = None
    region: RegionalSnapshot | None = None
    preferences: PreferenceRead | None = None
    live_checkpoint: LiveCheckpointRead | None = None


_IDENTITY = ("schema_version", "format", "id", "party_id", "campaign_id", "packages", "migrations", "road_memory")
# Readable record schemas. Versions 1–12 are upgraded in memory by the explicit
# campaign_state.migrate_record_payload; writes always use the current version.
_CURRENT = CURRENT_SCHEMA
_READABLE = tuple(range(1, _CURRENT + 1))

DB_VERSION_V1 = 1
DB_VERSION_CURRENT = 2
_SUPPORTED_DB_VERSIONS = (DB_VERSION_V1, DB_VERSION_CURRENT)

_COLUMNS = {
    "id": ("TEXT", 1, 1), "party_id": ("TEXT", 1, 0),
    "revision": ("INTEGER", 1, 0), "payload": ("TEXT", 1, 0),
}
_COLUMNS_V2 = {
    **_COLUMNS,
    "region_required": ("INTEGER", 1, 0),
}
_REGION_COLUMNS = {
    "campaign_id": ("TEXT", 1, 1),
    "revision": ("INTEGER", 1, 0),
    "payload": ("TEXT", 1, 0),
}
_REGION_REVISION_CHECK_RE = re.compile(r"check\s*\(\s*revision\s*>=\s*0\s*\)", re.IGNORECASE)
_REGION_REQUIRED_CHECK_RE = re.compile(
    r"check\s*\(\s*region_required\s+in\s*\(\s*0\s*,\s*1\s*\)\s*\)",
    re.IGNORECASE,
)


def validate_campaign_migration(previous: CampaignRecord, record: CampaignRecord) -> None:
    """Apply the same identity and pin rules to staged and stored migrations."""
    fixed = [key for key in _IDENTITY if key not in {"packages", "migrations"}]
    if any(getattr(previous, key) != getattr(record, key) for key in fixed):
        raise CampaignConflict("Campaign ownership and package identity are immutable.")
    appended = record.migrations[len(previous.migrations):]
    if (len(record.packages) < len(previous.packages)
            or record.migrations[:len(previous.migrations)] != previous.migrations
            or not appended):
        raise CampaignConflict("A migration may only append new pins and markers.")
    for index, (before, after) in enumerate(zip(previous.packages, record.packages)):
        if before != after and (index == 0 or before.id != after.id or after.version <= before.version
                                or upgrade_migration(before.id, before.version, after.version)
                                not in appended):
            raise CampaignConflict("A pin may only change through its own upgrade migration.")


class CampaignStore:
    """Persist campaign, owned party, recovery checkpoint and regional state in one SQLite DB.

    Each operation opens its own connection. The database write lock covers the
    read/validate/write sequence, so independent server/store instances cannot
    silently overwrite a newer campaign. Existing `user_version = 1` databases
    remain readable without mutating file bytes on open or read-only operations,
    and upgrade atomically to `user_version = 2` on the first regional write.
    """

    def __init__(self, root: Path, *, read_only: bool = False):
        self._read_only = bool(read_only)
        root_path = Path(root)
        self.path = root_path / "campaigns.sqlite3"
        if self._read_only:
            if not self.path.exists():
                raise FileNotFoundError(f"Source campaigns database not found: {self.path}")
            if not self.path.is_file():
                raise self._unavailable("database path is unavailable")
            if self.path.stat().st_size == 0:
                raise self._unavailable("database is empty or uninitialized")
            with self._connection() as connection:
                with self._read_snapshot(connection):
                    integrity = connection.execute("PRAGMA quick_check").fetchone()
                    if integrity is None or str(integrity[0]).lower() != "ok":
                        raise self._unavailable("database is damaged or unavailable")
            return
        root_path.mkdir(parents=True, exist_ok=True)
        with self._connection() as connection:
            version = connection.execute("PRAGMA user_version").fetchone()[0]
            if version not in (0, *_SUPPORTED_DB_VERSIONS):
                raise self._unavailable("unsupported database version")
            if version == 0:
                connection.execute("BEGIN IMMEDIATE")
                # Recheck after acquiring the lock: another initializer may have won.
                version = connection.execute("PRAGMA user_version").fetchone()[0]
                if version == 0:
                    tables = connection.execute(
                        "SELECT name FROM sqlite_master WHERE name NOT LIKE 'sqlite_%'"
                    ).fetchall()
                    if tables:
                        raise self._unavailable("unversioned database contains tables")
                    self._create_campaigns_table(connection, with_region_required=True)
                    self._create_regions_table(connection)
                    connection.execute(f"PRAGMA user_version = {DB_VERSION_CURRENT}")
                self._check_schema(connection)
                self._commit(connection)
            else:
                # Existing v1/v2 database: validate strictly read-only in one snapshot without touching file bytes.
                with self._read_snapshot(connection):
                    pass

    @classmethod
    def open_readonly(cls, root: Path) -> CampaignStore:
        """Open an existing `campaigns.sqlite3` strictly read-only without initializing or mutating it."""
        return cls(root, read_only=True)

    @staticmethod
    def _create_campaigns_table(connection: sqlite3.Connection, *, with_region_required: bool = False) -> None:
        if with_region_required:
            connection.execute(
                "CREATE TABLE campaigns (id TEXT PRIMARY KEY NOT NULL, "
                "party_id TEXT UNIQUE NOT NULL, revision INTEGER NOT NULL "
                "CHECK (revision >= 0), payload TEXT NOT NULL, "
                "region_required INTEGER NOT NULL DEFAULT 0 CHECK (region_required IN (0, 1)))"
            )
        else:
            connection.execute(
                "CREATE TABLE campaigns (id TEXT PRIMARY KEY NOT NULL, "
                "party_id TEXT UNIQUE NOT NULL, revision INTEGER NOT NULL "
                "CHECK (revision >= 0), payload TEXT NOT NULL)"
            )

    @staticmethod
    def _create_regions_table(connection: sqlite3.Connection) -> None:
        connection.execute(
            "CREATE TABLE campaign_regions ("
            "campaign_id TEXT PRIMARY KEY NOT NULL REFERENCES campaigns(id), "
            "revision INTEGER NOT NULL CHECK (revision >= 0), "
            "payload TEXT NOT NULL)"
        )

    def _upgrade_v1_to_v2(self, connection: sqlite3.Connection) -> None:
        """Upgrade a `user_version = 1` database to v2 inside an active `BEGIN IMMEDIATE`."""
        self._create_regions_table(connection)
        connection.execute(
            "ALTER TABLE campaigns ADD COLUMN region_required INTEGER NOT NULL DEFAULT 0 "
            "CHECK (region_required IN (0, 1))"
        )
        connection.execute(f"PRAGMA user_version = {DB_VERSION_CURRENT}")
        self._check_schema(connection)

    def _unavailable(self, reason: str) -> RecordUnavailable:
        return RecordUnavailable(f"{self.path.name}: {reason}; records were preserved.")

    @contextmanager
    def _connection(self) -> Iterator[sqlite3.Connection]:
        connection = None
        try:
            if self._read_only:
                uri = f"{self.path.resolve().as_uri()}?mode=ro"
                connection = sqlite3.connect(uri, uri=True, timeout=5, isolation_level=None)
            else:
                connection = sqlite3.connect(self.path, timeout=5, isolation_level=None)
            connection.row_factory = sqlite3.Row
            connection.execute("PRAGMA foreign_keys = ON")
            yield connection
        except sqlite3.IntegrityError as exc:
            raise CampaignConflict("Campaign or party identity already exists.") from exc
        except sqlite3.DatabaseError as exc:
            raise self._unavailable("database is damaged or unavailable") from exc
        finally:
            if connection is not None:
                if connection.in_transaction:
                    connection.rollback()
                connection.close()

    @contextmanager
    def _read_snapshot(self, connection: sqlite3.Connection) -> Iterator[int]:
        """Validate schema and read campaign/regional rows under one read-only SQLite snapshot.

        Acquires a read-only SHARED snapshot (`BEGIN DEFERRED` + `SELECT 1 FROM sqlite_master`)
        without writing any bytes (preserving v1 byte identity), validates the schema once,
        and releases the transaction before Python decoding runs.
        """
        connection.execute("BEGIN DEFERRED")
        try:
            connection.execute("SELECT 1 FROM sqlite_master LIMIT 1").fetchone()
            yield self._check_schema(connection)
        finally:
            if connection.in_transaction:
                connection.rollback()

    def _check_schema(self, connection: sqlite3.Connection) -> int:
        version = connection.execute("PRAGMA user_version").fetchone()[0]
        if version not in _SUPPORTED_DB_VERSIONS:
            raise self._unavailable("unsupported database version")
        columns = connection.execute("PRAGMA table_info(campaigns)").fetchall()
        actual = {column["name"]: (column["type"], column["notnull"], column["pk"])
                  for column in columns}
        if version == DB_VERSION_V1:
            if actual != _COLUMNS:
                raise self._unavailable("database schema is damaged or incompatible")
        elif actual not in (_COLUMNS, _COLUMNS_V2):
            raise self._unavailable("database schema is damaged or incompatible")
        unique_columns = set()
        for index in connection.execute("PRAGMA index_list(campaigns)").fetchall():
            if index["unique"] and not index["partial"]:
                # PRAGMA's table-valued form accepts bound identifiers as values.
                names = connection.execute(
                    "SELECT name FROM pragma_index_info(?) ORDER BY seqno", (index["name"],)
                ).fetchall()
                unique_columns.add(tuple(row["name"] for row in names))
        if not {("id",), ("party_id",)} <= unique_columns:
            raise self._unavailable("database ownership constraints are missing")
        if version == DB_VERSION_V1:
            unexpected_regions = connection.execute(
                "SELECT 1 FROM sqlite_master WHERE type='table' AND name='campaign_regions'"
            ).fetchone()
            if unexpected_regions is not None:
                raise self._unavailable("database schema is damaged or incompatible")
            return DB_VERSION_V1

        region_columns = connection.execute("PRAGMA table_info(campaign_regions)").fetchall()
        actual_region = {column["name"]: (column["type"], column["notnull"], column["pk"])
                         for column in region_columns}
        if actual_region != _REGION_COLUMNS:
            raise self._unavailable("regional database schema is damaged or incompatible")
        region_unique = set()
        for index in connection.execute("PRAGMA index_list(campaign_regions)").fetchall():
            if index["unique"] and not index["partial"]:
                names = connection.execute(
                    "SELECT name FROM pragma_index_info(?) ORDER BY seqno", (index["name"],)
                ).fetchall()
                region_unique.add(tuple(row["name"] for row in names))
        if ("campaign_id",) not in region_unique:
            raise self._unavailable("regional database ownership constraints are missing")
        foreign_keys = {
            (row["table"], row["from"], row["to"])
            for row in connection.execute("PRAGMA foreign_key_list(campaign_regions)").fetchall()
        }
        if ("campaigns", "campaign_id", "id") not in foreign_keys:
            raise self._unavailable("regional database ownership constraints are missing")
        ddl_row = connection.execute(
            "SELECT sql FROM sqlite_master WHERE type='table' AND name='campaign_regions'"
        ).fetchone()
        ddl = ddl_row["sql"] if ddl_row is not None and isinstance(ddl_row["sql"], str) else ""
        if not _REGION_REVISION_CHECK_RE.search(ddl):
            raise self._unavailable("regional database ownership constraints are missing")
        campaigns_ddl_row = connection.execute(
            "SELECT sql FROM sqlite_master WHERE type='table' AND name='campaigns'"
        ).fetchone()
        campaigns_ddl = (
            campaigns_ddl_row["sql"]
            if campaigns_ddl_row is not None and isinstance(campaigns_ddl_row["sql"], str)
            else ""
        )
        if actual != _COLUMNS_V2 or not _REGION_REQUIRED_CHECK_RE.search(campaigns_ddl):
            raise self._unavailable("regional database ownership constraints are missing")
        return DB_VERSION_CURRENT

    def _decode(self, row: sqlite3.Row, *, copy: bool = True) -> CampaignRecord:
        try:
            raw_payload = row["payload"]
            if isinstance(raw_payload, str):
                with _DECODE_CACHE_LOCK:
                    cached = _DECODED_RECORD_CACHE.get(raw_payload)
                    if cached is not None:
                        _DECODED_RECORD_CACHE.move_to_end(raw_payload)
                if cached is not None:
                    if (cached.id != row["id"] or cached.party_id != row["party_id"]
                            or cached.revision != row["revision"]):
                        raise ValueError("Indexed identity/revision differs from record")
                    if not copy:
                        return cached
                    return CampaignRecord.model_validate_json(
                        raw_payload, context={"_verified_complete_json": True}
                    )
            data = _strict_json_loads(raw_payload)
            if not isinstance(data, dict):
                raise ValueError("Expected an object")
            if type(data.get("schema_version")) is not int or data["schema_version"] not in _READABLE:
                raise ValueError("Unsupported record version")
            if type(data.get("revision")) is not int:
                raise ValueError("Invalid revision")
            record = CampaignRecord.model_validate_json(raw_payload)
            if (record.id != row["id"] or record.party_id != row["party_id"]
                    or record.revision != row["revision"]):
                raise ValueError("Indexed identity/revision differs from record")
            if isinstance(raw_payload, str) and data["schema_version"] == _CURRENT:
                cached_copy = CampaignRecord.model_validate_json(
                    raw_payload, context={"_verified_complete_json": True}
                )
                with _DECODE_CACHE_LOCK:
                    _DECODED_RECORD_CACHE[raw_payload] = cached_copy
                    _DECODED_RECORD_CACHE.move_to_end(raw_payload)
                    while len(_DECODED_RECORD_CACHE) > _DECODE_CACHE_MAX:
                        _DECODED_RECORD_CACHE.popitem(last=False)
            return record
        except (ValueError, TypeError, UnicodeError, ValidationError) as exc:
            raise self._unavailable("record is damaged or incompatible") from exc

    def _row_region_required(self, row: sqlite3.Row, version: int) -> bool:
        if version == DB_VERSION_V1:
            return False
        flag = row["region_required"]
        if type(flag) is not int or flag not in (0, 1):
            raise self._unavailable("regional ownership flag is damaged or incompatible")
        return flag == 1

    def _mark_region_required(
        self,
        connection: sqlite3.Connection,
        campaign_id: str,
        revision: int,
    ) -> None:
        result = connection.execute(
            "UPDATE campaigns SET region_required=1 WHERE id=? AND revision=?",
            (campaign_id, revision),
        )
        if result.rowcount != 1:
            raise CampaignConflict("Campaign revision changed; reload before retrying.")

    def _decode_region(
        self,
        row: sqlite3.Row | dict[str, Any],
        record: CampaignRecord,
        *,
        copy: bool = True,
    ) -> RegionalSnapshot:
        try:
            row_campaign_id = row["campaign_id"]
            row_revision = row["revision"]
            raw_payload = row["payload"]
            if type(row_campaign_id) is not str or type(row_revision) is not int or row_revision < 0:
                raise ValueError("Invalid indexed regional identity or revision")
            if not isinstance(raw_payload, str):
                raise ValueError("Regional payload must be JSON text")
            with _DECODE_CACHE_LOCK:
                cached = _DECODED_REGION_CACHE.get(raw_payload)
                if cached is not None:
                    _DECODED_REGION_CACHE.move_to_end(raw_payload)
            if cached is not None:
                if cached.campaign_id != row_campaign_id or cached.revision != row_revision:
                    raise ValueError("Indexed regional identity/revision differs from payload")
                if cached.campaign_id != record.id or cached.revision != record.revision:
                    raise ValueError("Regional snapshot identity/revision differs from campaign record")
                validate_owner_region_ledger_completeness(record, cached)
                return cached.model_copy(deep=True) if copy else cached
            snapshot = decode_regional_snapshot_json(raw_payload)
            if snapshot.campaign_id != row_campaign_id or snapshot.revision != row_revision:
                raise ValueError("Indexed regional identity/revision differs from payload")
            if snapshot.campaign_id != record.id or snapshot.revision != record.revision:
                raise ValueError("Regional snapshot identity/revision differs from campaign record")
            validate_owner_region_ledger_completeness(record, snapshot)
            with _DECODE_CACHE_LOCK:
                _DECODED_REGION_CACHE[raw_payload] = snapshot.model_copy(deep=True)
                _DECODED_REGION_CACHE.move_to_end(raw_payload)
                while len(_DECODED_REGION_CACHE) > _DECODE_CACHE_MAX:
                    _DECODED_REGION_CACHE.popitem(last=False)
            return snapshot
        except (ValueError, TypeError, UnicodeError, ValidationError) as exc:
            raise self._unavailable("regional record is damaged or incompatible") from exc

    def _decode_joined_region_for_record(
        self,
        row: sqlite3.Row,
        version: int,
        record: CampaignRecord,
        *,
        region_required: bool,
        copy: bool = True,
    ) -> RegionalSnapshot | None:
        if version == DB_VERSION_V1:
            self._validate_unimported_legacy_sidecar(record)
            return None
        has_region = bool(row["has_region"])
        if not has_region:
            if region_required:
                raise self._unavailable("required authoritative regional record is missing")
            self._validate_unimported_legacy_sidecar(record)
            return None
        if not region_required:
            raise self._unavailable("regional ownership flag disagrees with regional record")
        return self._decode_region(
            {
                "campaign_id": row["region_campaign_id"],
                "revision": row["region_revision"],
                "payload": row["region_payload"],
            },
            record,
            copy=copy,
        )

    def _validate_unimported_legacy_sidecar(self, record: CampaignRecord) -> RegionalSnapshot | None:
        """Fail closed if an un-imported legacy `campaign_arcs.sqlite3` is damaged or split.

        Never creates, modifies, or deletes `campaign_arcs.sqlite3`. Only consulted when
        `campaigns.sqlite3` does not yet hold an authoritative `campaign_regions` row for
        `record.id`; once imported, `campaigns.sqlite3` is authoritative and sidecar rows
        are ignored. Returns the validated legacy snapshot (if a row exists) so write
        paths can atomically import and preserve regional state in one transaction.
        """
        sidecar_path = self.path.parent / LEGACY_ARC_SIDECAR_FILENAME
        if not sidecar_path.exists():
            return None
        snapshot = read_legacy_arc_sidecar_snapshot(
            self.path.parent,
            record.id,
            campaign_id=record.id,
            revision=record.revision,
            source="legacy_arc_sidecar",
        )
        if snapshot is not None:
            validate_legacy_sidecar_consistency(record, snapshot)
        return snapshot

    def _resolve_region_for_write(
        self,
        connection: sqlite3.Connection,
        version: int,
        record: CampaignRecord,
        *,
        region_required: bool,
    ) -> tuple[RegionalSnapshot | None, RegionalSnapshot | None]:
        """Return `(authoritative_region, unimported_legacy_region)` inside a write transaction."""
        if version == DB_VERSION_CURRENT:
            region_row = connection.execute(
                "SELECT * FROM campaign_regions WHERE campaign_id=?", (record.id,)
            ).fetchone()
            if region_row is not None:
                if not region_required:
                    raise self._unavailable("regional ownership flag disagrees with regional record")
                return self._decode_region(region_row, record), None
            if region_required:
                raise self._unavailable("required authoritative regional record is missing")
        legacy = self._validate_unimported_legacy_sidecar(record)
        return None, legacy

    def _load_region_for_record(
        self,
        connection: sqlite3.Connection,
        version: int,
        record: CampaignRecord,
        *,
        region_required: bool,
    ) -> RegionalSnapshot | None:
        if version == DB_VERSION_V1:
            self._validate_unimported_legacy_sidecar(record)
            return None
        region_row = connection.execute(
            "SELECT * FROM campaign_regions WHERE campaign_id=?", (record.id,)
        ).fetchone()
        if region_row is None:
            if region_required:
                raise self._unavailable("required authoritative regional record is missing")
            self._validate_unimported_legacy_sidecar(record)
            return None
        if not region_required:
            raise self._unavailable("regional ownership flag disagrees with regional record")
        return self._decode_region(region_row, record)

    @staticmethod
    def _validated(record: CampaignRecord) -> CampaignRecord:
        # Revalidate even model_copy/model_construct inputs before storing them.
        if type(getattr(record, "schema_version", None)) is not int or record.schema_version != _CURRENT:
            raise ValueError("Unsupported campaign record version")
        if type(getattr(record, "revision", None)) is not int:
            raise ValueError("Invalid campaign record revision")
        raw = record.model_dump_json()
        with _DECODE_CACHE_LOCK:
            cached = _DECODED_RECORD_CACHE.get(raw)
            if cached is not None:
                _DECODED_RECORD_CACHE.move_to_end(raw)
        if cached is not None:
            return CampaignRecord.model_validate_json(
                raw, context={"_verified_complete_json": True}
            )
        validated = CampaignRecord.model_validate_json(raw)
        cached_copy = CampaignRecord.model_validate_json(
            raw, context={"_verified_complete_json": True}
        )
        with _DECODE_CACHE_LOCK:
            _DECODED_RECORD_CACHE[raw] = cached_copy
            _DECODED_RECORD_CACHE.move_to_end(raw)
            while len(_DECODED_RECORD_CACHE) > _DECODE_CACHE_MAX:
                _DECODED_RECORD_CACHE.popitem(last=False)
        return validated

    @staticmethod
    def _validated_region_for(
        record: CampaignRecord,
        region: RegionalSnapshot | None,
    ) -> RegionalSnapshot | None:
        if region is None:
            return None
        validated = validate_regional_snapshot(region)
        if validated.campaign_id != record.id:
            raise CampaignConflict("Regional snapshot campaign_id must match campaign record id.")
        if validated.revision != record.revision:
            raise CampaignConflict("Regional snapshot revision must match campaign record revision.")
        CampaignStore._check_proposed_ledgers(record, validated)
        return validated

    @staticmethod
    def _check_proposed_ledgers(record: CampaignRecord, region: RegionalSnapshot) -> None:
        try:
            validate_owner_region_ledger_completeness(record, region)
        except ValueError as exc:
            raise CampaignConflict("Regional ledgers disagree with the proposed campaign.") from exc

    def _write(self, connection: sqlite3.Connection, record: CampaignRecord,
               expected_revision: int | None) -> None:
        """Transaction-local write seam; failures, including after SQL, roll back."""
        payload = record.model_dump_json()
        if expected_revision is None:
            connection.execute(
                "INSERT INTO campaigns (id, party_id, revision, payload) VALUES (?, ?, ?, ?)",
                (record.id, record.party_id, record.revision, payload),
            )
        else:
            result = connection.execute(
                "UPDATE campaigns SET revision=?, payload=? WHERE id=? AND revision=?",
                (record.revision, payload, record.id, expected_revision),
            )
            if result.rowcount != 1:
                raise CampaignConflict("Campaign revision changed; reload before retrying.")

    def _write_region(
        self,
        connection: sqlite3.Connection,
        region: RegionalSnapshot,
        expected_revision: int | None,
    ) -> None:
        """Transaction-local regional write seam; failures roll back both tables."""
        payload = region.canonical_json()
        with _DECODE_CACHE_LOCK:
            _DECODED_REGION_CACHE[payload] = region.model_copy(deep=True)
            _DECODED_REGION_CACHE.move_to_end(payload)
            while len(_DECODED_REGION_CACHE) > _DECODE_CACHE_MAX:
                _DECODED_REGION_CACHE.popitem(last=False)
        if expected_revision is None:
            connection.execute(
                "INSERT INTO campaign_regions (campaign_id, revision, payload) VALUES (?, ?, ?)",
                (region.campaign_id, region.revision, payload),
            )
        else:
            result = connection.execute(
                "UPDATE campaign_regions SET revision=?, payload=? WHERE campaign_id=? AND revision=?",
                (region.revision, payload, region.campaign_id, expected_revision),
            )
            if result.rowcount != 1:
                raise CampaignConflict("Campaign revision changed; reload before retrying.")

    def _write_preferences(self, connection: sqlite3.Connection, prefs: CampaignPreferences) -> None:
        """Transaction-local preferences write seam; failures roll back the entire transaction."""
        connection.execute(
            "INSERT INTO campaign_preferences (campaign_id, payload) VALUES (?, ?) "
            "ON CONFLICT(campaign_id) DO UPDATE SET payload = excluded.payload",
            (prefs.campaign_id, prefs.canonical_json()),
        )

    def _write_live_checkpoint(
        self,
        connection: sqlite3.Connection,
        index: LiveCheckpointIndex,
        payload: str,
    ) -> None:
        """Transaction-local live checkpoint write seam; failures roll back all tables."""
        connection.execute(
            "INSERT INTO campaign_live_checkpoints "
            "(campaign_id, party_id, revision, event_count, checkpoint_id, owner, "
            "engine_fingerprint, payload_sha256, payload) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?) "
            "ON CONFLICT(campaign_id) DO UPDATE SET "
            "party_id = excluded.party_id, "
            "revision = excluded.revision, "
            "event_count = excluded.event_count, "
            "checkpoint_id = excluded.checkpoint_id, "
            "owner = excluded.owner, "
            "engine_fingerprint = excluded.engine_fingerprint, "
            "payload_sha256 = excluded.payload_sha256, "
            "payload = excluded.payload",
            (
                index.campaign_id,
                index.party_id,
                index.revision,
                index.event_count,
                index.checkpoint_id,
                index.owner,
                index.engine_fingerprint,
                index.payload_sha256,
                payload,
            ),
        )

    def _delete_live_checkpoint(self, connection: sqlite3.Connection, campaign_id: str) -> bool:
        """Transaction-local live checkpoint retirement seam."""
        result = connection.execute(
            "DELETE FROM campaign_live_checkpoints WHERE campaign_id=?",
            (campaign_id,),
        )
        return result.rowcount > 0

    def _read_preferences_in_tx(
        self,
        connection: sqlite3.Connection,
        campaign_id: str,
    ) -> PreferenceRead:
        """Read-only preference lookup inside an existing snapshot or transaction (never raises for damage)."""
        status = check_optional_table(connection, PREFERENCES_TABLE)
        if status == "absent":
            return decode_preferences(None, campaign_id)
        if status == "damaged":
            return PreferenceRead(
                preferences=default_preferences(campaign_id),
                source="damaged",
                reason="Live combat autosave settings are damaged, so autosaving is off. "
                       "The expedition and its before-combat checkpoint are unaffected.",
            )
        row = connection.execute(
            "SELECT payload FROM campaign_preferences WHERE campaign_id=?",
            (campaign_id,),
        ).fetchone()
        return decode_preferences(row["payload"] if row is not None else None, campaign_id)

    def _read_live_checkpoint_in_tx(
        self,
        connection: sqlite3.Connection,
        campaign_id: str,
    ) -> LiveCheckpointRead:
        """Read-only live checkpoint lookup inside an existing snapshot or transaction (never raises for damage)."""
        status = check_optional_table(connection, LIVE_CHECKPOINT_TABLE)
        if status == "absent":
            return LiveCheckpointRead(table_status="absent", row_present=False)
        if status == "damaged":
            return LiveCheckpointRead(
                table_status="damaged",
                row_present=True,
                index=None,
                payload=None,
            )
        row = connection.execute(
            "SELECT campaign_id, party_id, revision, event_count, checkpoint_id, owner, "
            "engine_fingerprint, payload_sha256, payload "
            "FROM campaign_live_checkpoints WHERE campaign_id=?",
            (campaign_id,),
        ).fetchone()
        if row is None:
            return LiveCheckpointRead(table_status="ok", row_present=False)
        return LiveCheckpointRead(
            table_status="ok",
            row_present=True,
            index=index_from_row(row),
            payload=row["payload"],
        )

    @staticmethod
    def _prepare_live_checkpoint(
        live_checkpoint: Any,
        *,
        campaign_id: str,
        party_id: str,
        revision: int,
    ) -> tuple[LiveCheckpointIndex, str]:
        """Validate and serialize a proposed live checkpoint before writing."""
        try:
            payload = live_checkpoint.canonical_json()
            proposed = live_checkpoint.index(payload)
        except Exception as exc:
            raise ValueError("Invalid live combat checkpoint payload.") from exc
        if not isinstance(payload, str) or not isinstance(proposed, LiveCheckpointIndex):
            raise ValueError("Invalid live combat checkpoint index or payload.")
        if proposed.payload_sha256 != payload_sha256(payload):
            raise ValueError("Live combat checkpoint payload digest mismatch.")
        if (
            proposed.campaign_id != campaign_id
            or proposed.party_id != party_id
            or proposed.revision != revision
        ):
            raise CampaignConflict(
                "Live combat checkpoint identity or revision does not match committed campaign."
            )
        return proposed, payload

    @staticmethod
    def _existing_live_row_intact(existing: LiveCheckpointRead) -> bool:
        """Fast integrity check so damaged stored rows are replaceable by `any_owner_commit`."""
        if not existing.row_present or existing.index is None or not isinstance(existing.payload, str):
            return False
        idx = existing.index
        if payload_sha256(existing.payload) != idx.payload_sha256:
            return False
        try:
            data = _strict_json_loads(existing.payload)
        except (ValueError, TypeError, UnicodeError):
            return False
        if not isinstance(data, dict):
            return False
        return (
            data.get("campaign_id") == idx.campaign_id
            and data.get("party_id") == idx.party_id
            and data.get("revision") == idx.revision
            and data.get("checkpoint_id") == idx.checkpoint_id
            and data.get("owner") == idx.owner
            and data.get("engine_fingerprint") == idx.engine_fingerprint
        )

    def _commit(self, connection: sqlite3.Connection) -> None:
        """Transaction-local commit seam; failures before commit roll back both tables."""
        connection.commit()

    def create(self, record: CampaignRecord) -> None:
        self.create_with_region(record, None)

    def create_with_region(self, record: CampaignRecord, region: RegionalSnapshot | None) -> None:
        """Create a campaign record and optional regional snapshot in one SQLite transaction."""
        if self._read_only:
            raise PermissionError("CampaignStore is opened read-only.")
        record = self._validated(record)
        validated_region = self._validated_region_for(record, region)
        with self._connection() as connection:
            connection.execute("BEGIN IMMEDIATE")
            version = self._check_schema(connection)
            if validated_region is not None and version == DB_VERSION_V1:
                self._upgrade_v1_to_v2(connection)
            self._write(connection, record, None)
            if validated_region is not None:
                self._write_region(connection, validated_region, None)
                self._mark_region_required(connection, record.id, record.revision)
            self._commit(connection)

    def get_revision_and_region(self, record_id: str) -> tuple[int, RegionalSnapshot | None]:
        """Strictly validate campaign + regional rows and return `(revision, region)` without deep-copying `record`."""
        with self._connection() as connection:
            with self._read_snapshot(connection) as version:
                if version == DB_VERSION_V1:
                    row = connection.execute("SELECT * FROM campaigns WHERE id=?", (record_id,)).fetchone()
                    orphan = None
                else:
                    row = connection.execute(
                        f"{self._JOINED_SELECT} WHERE c.id=?", (record_id,)
                    ).fetchone()
                    orphan = (
                        connection.execute(
                            "SELECT 1 FROM campaign_regions WHERE campaign_id=?", (record_id,)
                        ).fetchone()
                        if row is None
                        else None
                    )
        if row is None:
            if orphan is not None:
                raise self._unavailable("orphaned regional record")
            raise KeyError(record_id)
        record = self._decode(row, copy=False)
        region_required = self._row_region_required(row, version)
        region = self._decode_joined_region_for_record(row, version, record, region_required=region_required, copy=True)
        return record.revision, region

    def get_revision_verified(self, record_id: str) -> int:
        """Strictly validate stored campaign + regional rows and return the current revision without deep-copying."""
        with self._connection() as connection:
            with self._read_snapshot(connection) as version:
                if version == DB_VERSION_V1:
                    row = connection.execute("SELECT * FROM campaigns WHERE id=?", (record_id,)).fetchone()
                    orphan = None
                else:
                    row = connection.execute(
                        f"{self._JOINED_SELECT} WHERE c.id=?", (record_id,)
                    ).fetchone()
                    orphan = (
                        connection.execute(
                            "SELECT 1 FROM campaign_regions WHERE campaign_id=?", (record_id,)
                        ).fetchone()
                        if row is None
                        else None
                    )
        if row is None:
            if orphan is not None:
                raise self._unavailable("orphaned regional record")
            raise KeyError(record_id)
        record = self._decode(row, copy=False)
        region_required = self._row_region_required(row, version)
        self._decode_joined_region_for_record(row, version, record, region_required=region_required, copy=False)
        return record.revision

    def get(self, record_id: str) -> CampaignRecord:
        record, _ = self.get_with_region(record_id)
        return record

    def get_region(self, record_id: str) -> RegionalSnapshot | None:
        """Load and validate the revision-aligned regional snapshot for `record_id`, or None."""
        _, region = self.get_with_region(record_id)
        return region

    _JOINED_SELECT = (
        "SELECT c.id AS id, c.party_id AS party_id, c.revision AS revision, "
        "c.payload AS payload, c.region_required AS region_required, "
        "r.campaign_id AS region_campaign_id, r.revision AS region_revision, "
        "r.payload AS region_payload, "
        "(r.campaign_id IS NOT NULL OR r.revision IS NOT NULL OR r.payload IS NOT NULL) AS has_region "
        "FROM campaigns c LEFT JOIN campaign_regions r ON r.campaign_id = c.id"
    )

    def get_with_region(self, record_id: str) -> tuple[CampaignRecord, RegionalSnapshot | None]:
        """Load and strictly validate a campaign record and its regional snapshot from one SQLite snapshot."""
        with self._connection() as connection:
            with self._read_snapshot(connection) as version:
                if version == DB_VERSION_V1:
                    row = connection.execute("SELECT * FROM campaigns WHERE id=?", (record_id,)).fetchone()
                    orphan = None
                else:
                    row = connection.execute(
                        f"{self._JOINED_SELECT} WHERE c.id=?", (record_id,)
                    ).fetchone()
                    orphan = (
                        connection.execute(
                            "SELECT 1 FROM campaign_regions WHERE campaign_id=?", (record_id,)
                        ).fetchone()
                        if row is None
                        else None
                    )
        if row is None:
            if orphan is not None:
                raise self._unavailable("orphaned regional record")
            raise KeyError(record_id)
        record = self._decode(row)
        region_required = self._row_region_required(row, version)
        region = self._decode_joined_region_for_record(row, version, record, region_required=region_required)
        return record, region

    @staticmethod
    def _is_valid_precombat_defeat_restore(previous: CampaignRecord, record: CampaignRecord) -> bool:
        """Return True ONLY for an exact `restore_precombat` recovery from a defeated checkpoint."""
        if (
            previous.snapshot.state.mode != "defeated"
            or previous.precombat is None
            or record.precombat is not None
            or record.interrupted_combat
            or record.snapshot.state.mode != "explore"
        ):
            return False
        restored = record.snapshot.state.model_copy(
            update={"revision": previous.precombat.state.revision}
        )
        restored_json = json.dumps(
            _canonicalize(restored.model_dump(mode="python")),
            sort_keys=True,
            separators=(",", ":"),
        )
        precombat_json = json.dumps(
            _canonicalize(previous.precombat.state.model_dump(mode="python")),
            sort_keys=True,
            separators=(",", ":"),
        )
        return restored_json == precombat_json and record.snapshot.rng == previous.precombat.rng

    @staticmethod
    def _validate_ordinary_carryover_region(
        previous: CampaignRecord,
        record: CampaignRecord,
        carried: RegionalSnapshot,
    ) -> RegionalSnapshot:
        """Validate that an ordinary (non-regional) put/migrate preserves regional invariants.

        Enforced uniformly regardless of whether `carried` came from an authoritative v2
        `campaign_regions` row or an un-imported legacy `campaign_arcs.sqlite3` sidecar.
        """
        candidate_region = carried.with_revision(record.revision)
        try:
            validate_legacy_sidecar_consistency(record, candidate_region)
        except RecordUnavailable as exc:
            raise CampaignConflict(
                f"Ordinary campaign update conflicts with active regional arc state: {exc}"
            ) from exc
        if candidate_region.active_arc != "none":
            before = previous.snapshot.state
            after = record.snapshot.state
            drifts: list[str] = []
            if after.location != before.location:
                drifts.append("location")
            if after.elapsed_rounds != before.elapsed_rounds:
                drifts.append("elapsed_rounds")
            if after.party.currency_gp != before.party.currency_gp:
                drifts.append("currency_gp")
            if after.mode != before.mode or (record.interrupted_combat and not previous.interrupted_combat):
                drifts.append("mode")
            if after.k1_factions != before.k1_factions:
                drifts.append("k1_factions")
            if after.k3_travel != before.k3_travel:
                drifts.append("k3_travel")
            if drifts:
                raise CampaignConflict(
                    f"Ordinary campaign update conflicts with active {candidate_region.active_arc} "
                    f"regional arc ({', '.join(drifts)} changed)."
                )
        elif (
            record.snapshot.state.elapsed_rounds < previous.snapshot.state.elapsed_rounds
            and not CampaignStore._is_valid_precombat_defeat_restore(previous, record)
        ):
            raise CampaignConflict(
                "Ordinary campaign update cannot rewind elapsed_rounds "
                f"({previous.snapshot.state.elapsed_rounds} -> {record.snapshot.state.elapsed_rounds}) "
                "while carrying parked regional progress."
            )
        return candidate_region

    def get_preferences(self, record_id: str) -> PreferenceRead:
        """Read-only lookup of per-campaign live combat autosave preferences (never mutates DB)."""
        with self._connection() as connection:
            with self._read_snapshot(connection) as version:
                row = connection.execute("SELECT id FROM campaigns WHERE id=?", (record_id,)).fetchone()
                orphan = (
                    connection.execute(
                        "SELECT 1 FROM campaign_regions WHERE campaign_id=?", (record_id,)
                    ).fetchone()
                    if row is None and version == DB_VERSION_CURRENT
                    else None
                )
                if row is None:
                    if orphan is not None:
                        raise self._unavailable("orphaned regional record")
                    raise KeyError(record_id)
                return self._read_preferences_in_tx(connection, record_id)

    def get_live_checkpoint(self, record_id: str) -> LiveCheckpointRead:
        """Read-only lookup of the optional live combat checkpoint row (never mutates DB or raises for damage)."""
        with self._connection() as connection:
            with self._read_snapshot(connection) as version:
                row = connection.execute("SELECT id FROM campaigns WHERE id=?", (record_id,)).fetchone()
                orphan = (
                    connection.execute(
                        "SELECT 1 FROM campaign_regions WHERE campaign_id=?", (record_id,)
                    ).fetchone()
                    if row is None and version == DB_VERSION_CURRENT
                    else None
                )
                if row is None:
                    if orphan is not None:
                        raise self._unavailable("orphaned regional record")
                    raise KeyError(record_id)
                return self._read_live_checkpoint_in_tx(connection, record_id)

    def get_with_live_state(
        self, record_id: str
    ) -> tuple[CampaignRecord, RegionalSnapshot | None, PreferenceRead, LiveCheckpointRead]:
        """Read campaign, regional snapshot, preferences, and live checkpoint in one read-only snapshot."""
        with self._connection() as connection:
            with self._read_snapshot(connection) as version:
                if version == DB_VERSION_V1:
                    row = connection.execute("SELECT * FROM campaigns WHERE id=?", (record_id,)).fetchone()
                    orphan = None
                else:
                    row = connection.execute(
                        f"{self._JOINED_SELECT} WHERE c.id=?", (record_id,)
                    ).fetchone()
                    orphan = (
                        connection.execute(
                            "SELECT 1 FROM campaign_regions WHERE campaign_id=?", (record_id,)
                        ).fetchone()
                        if row is None
                        else None
                    )
                if row is None:
                    if orphan is not None:
                        raise self._unavailable("orphaned regional record")
                    raise KeyError(record_id)
                prefs = self._read_preferences_in_tx(connection, record_id)
                live_row = self._read_live_checkpoint_in_tx(connection, record_id)
        record = self._decode(row)
        region_required = self._row_region_required(row, version)
        region = self._decode_joined_region_for_record(row, version, record, region_required=region_required)
        return record, region, prefs, live_row

    def set_live_combat_autosave(self, record_id: str, *, enabled: bool) -> CampaignPreferences:
        """Atomically toggle per-campaign live combat autosave without changing `campaigns.revision`.

        When `enabled=False`, disables the preference and retires any stored live checkpoint row
        for `record_id` in the same `BEGIN IMMEDIATE` transaction. When creating an optional table
        on a `user_version = 1` database, upgrades `1 -> 2` inside the same transaction first.
        """
        if self._read_only:
            raise PermissionError("CampaignStore is opened read-only.")
        if type(enabled) is not bool:
            raise ValueError("live_combat_autosave must be a strict boolean.")
        prefs = CampaignPreferences(campaign_id=record_id, live_combat_autosave=enabled)
        with self._connection() as connection:
            connection.execute("BEGIN IMMEDIATE")
            version = self._check_schema(connection)
            row = connection.execute("SELECT * FROM campaigns WHERE id=?", (record_id,)).fetchone()
            if row is None:
                if version == DB_VERSION_CURRENT:
                    orphan = connection.execute(
                        "SELECT 1 FROM campaign_regions WHERE campaign_id=?", (record_id,)
                    ).fetchone()
                    if orphan is not None:
                        raise self._unavailable("orphaned regional record")
                raise KeyError(record_id)
            self._decode(row)
            pref_status = check_optional_table(connection, PREFERENCES_TABLE)
            if pref_status == "damaged":
                raise self._unavailable("preferences table is damaged or incompatible")
            if pref_status == "absent":
                if version == DB_VERSION_V1:
                    self._upgrade_v1_to_v2(connection)
                    version = DB_VERSION_CURRENT
                create_optional_table(connection, PREFERENCES_TABLE)
            self._write_preferences(connection, prefs)
            if not enabled and check_optional_table(connection, LIVE_CHECKPOINT_TABLE) == "ok":
                self._delete_live_checkpoint(connection, record_id)
            self._commit(connection)
        return prefs

    def put_live_checkpoint(
        self,
        live_checkpoint: Any,
        *,
        expected_revision: int,
        parent_checkpoint_id: str | None = None,
        existing_checkpoint_available: bool = True,
    ) -> bool:
        """Atomically publish a same-revision live checkpoint (regional combat actions).

        When live combat autosave is disabled for the campaign, performs zero writes and returns False.
        When enabled, verifies durable `(revision, party_id)` and `may_replace(...)` inside one
        `BEGIN IMMEDIATE` transaction before upserting `campaign_live_checkpoints`.
        """
        if self._read_only:
            raise PermissionError("CampaignStore is opened read-only.")
        if type(expected_revision) is not int or expected_revision < 0:
            raise CampaignConflict("Expected revision must be a nonnegative integer.")
        try:
            payload = live_checkpoint.canonical_json()
            proposed = live_checkpoint.index(payload)
        except Exception as exc:
            raise ValueError("Invalid live combat checkpoint payload.") from exc
        if not isinstance(payload, str) or not isinstance(proposed, LiveCheckpointIndex):
            raise ValueError("Invalid live combat checkpoint index or payload.")
        if proposed.payload_sha256 != payload_sha256(payload):
            raise ValueError("Live combat checkpoint payload digest mismatch.")
        if proposed.revision != expected_revision:
            raise CampaignConflict("Live combat checkpoint revision must match expected revision.")
        parent_id = (
            parent_checkpoint_id
            if parent_checkpoint_id is not None
            else getattr(live_checkpoint, "parent_checkpoint_id", None)
        )
        with self._connection() as connection:
            connection.execute("BEGIN IMMEDIATE")
            version = self._check_schema(connection)
            row = connection.execute(
                "SELECT * FROM campaigns WHERE id=?", (proposed.campaign_id,)
            ).fetchone()
            if row is None:
                if version == DB_VERSION_CURRENT:
                    orphan = connection.execute(
                        "SELECT 1 FROM campaign_regions WHERE campaign_id=?",
                        (proposed.campaign_id,),
                    ).fetchone()
                    if orphan is not None:
                        raise self._unavailable("orphaned regional record")
                raise KeyError(proposed.campaign_id)
            durable = self._decode(row)
            if durable.revision != expected_revision:
                raise CampaignConflict("Campaign revision changed; reload before retrying.")
            if durable.party_id != proposed.party_id:
                raise CampaignConflict("Live combat checkpoint party_id does not match campaign owner.")
            pref_read = self._read_preferences_in_tx(connection, durable.id)
            if not pref_read.preferences.live_combat_autosave:
                return False
            cp_status = check_optional_table(connection, LIVE_CHECKPOINT_TABLE)
            if cp_status == "damaged":
                raise self._unavailable("live checkpoint table is damaged or incompatible")
            if cp_status == "absent":
                if version == DB_VERSION_V1:
                    self._upgrade_v1_to_v2(connection)
                    version = DB_VERSION_CURRENT
                create_optional_table(connection, LIVE_CHECKPOINT_TABLE)
                existing = LiveCheckpointRead(table_status="ok", row_present=False)
            else:
                existing = self._read_live_checkpoint_in_tx(connection, durable.id)
            existing_avail = bool(existing_checkpoint_available) and self._existing_live_row_intact(existing)
            if not may_replace(
                existing.index,
                existing_row_present=existing.row_present,
                existing_available=existing_avail,
                proposed=proposed,
                durable_revision_before=durable.revision,
                durable_revision_after=durable.revision,
                durable_party_id=durable.party_id,
                parent_checkpoint_id=parent_id,
            ):
                raise CampaignConflict("Live checkpoint owner or successor mismatch.")
            self._write_live_checkpoint(connection, proposed, payload)
            self._commit(connection)
            return True

    def clear_live_checkpoint(
        self,
        record_id: str,
        *,
        expected_revision: int | None = None,
    ) -> bool:
        """Retire a campaign's live checkpoint row without advancing `campaigns.revision`.

        Used for explicit regional precombat rewind (where the durable record at launch revision
        is already the pre-battle state). Never creates optional tables or mutates a v1 DB.
        """
        if self._read_only:
            raise PermissionError("CampaignStore is opened read-only.")
        if expected_revision is not None and (type(expected_revision) is not int or expected_revision < 0):
            raise CampaignConflict("Expected revision must be a nonnegative integer.")
        with self._connection() as connection:
            connection.execute("BEGIN IMMEDIATE")
            version = self._check_schema(connection)
            row = connection.execute("SELECT * FROM campaigns WHERE id=?", (record_id,)).fetchone()
            if row is None:
                if version == DB_VERSION_CURRENT:
                    orphan = connection.execute(
                        "SELECT 1 FROM campaign_regions WHERE campaign_id=?", (record_id,)
                    ).fetchone()
                    if orphan is not None:
                        raise self._unavailable("orphaned regional record")
                raise KeyError(record_id)
            durable = self._decode(row)
            if expected_revision is not None and durable.revision != expected_revision:
                raise CampaignConflict("Campaign revision changed; reload before retrying.")
            if check_optional_table(connection, LIVE_CHECKPOINT_TABLE) != "ok":
                return False
            deleted = self._delete_live_checkpoint(connection, record_id)
            self._commit(connection)
            return deleted

    def _update_with_region(
        self,
        record: CampaignRecord,
        region: RegionalSnapshot | None,
        *,
        expected_revision: int,
        migration: bool,
        live_checkpoint: Any | None = None,
        parent_checkpoint_id: str | None = None,
        existing_checkpoint_available: bool = True,
    ) -> None:
        if self._read_only:
            raise PermissionError("CampaignStore is opened read-only.")
        record = self._validated(record)
        validated_region = self._validated_region_for(record, region)
        if type(expected_revision) is not int or expected_revision < 0:
            raise CampaignConflict("Expected revision must be a nonnegative integer.")
        if record.revision != expected_revision + 1:
            raise CampaignConflict("Campaign revision must advance exactly once.")
        prepared_live: tuple[LiveCheckpointIndex, str] | None = None
        if live_checkpoint is not None:
            prepared_live = self._prepare_live_checkpoint(
                live_checkpoint,
                campaign_id=record.id,
                party_id=record.party_id,
                revision=record.revision,
            )
        parent_id = (
            parent_checkpoint_id
            if parent_checkpoint_id is not None
            else (getattr(live_checkpoint, "parent_checkpoint_id", None) if live_checkpoint is not None else None)
        )
        with self._connection() as connection:
            connection.execute("BEGIN IMMEDIATE")
            version = self._check_schema(connection)
            row = connection.execute("SELECT * FROM campaigns WHERE id=?", (record.id,)).fetchone()
            if row is None:
                if version == DB_VERSION_CURRENT:
                    orphan = connection.execute(
                        "SELECT 1 FROM campaign_regions WHERE campaign_id=?", (record.id,)
                    ).fetchone()
                    if orphan is not None:
                        raise self._unavailable("orphaned regional record")
                raise KeyError(record.id)
            previous = self._decode(row)
            region_required = self._row_region_required(row, version)
            existing_region, legacy_region = self._resolve_region_for_write(
                connection, version, previous, region_required=region_required
            )
            if previous.revision != expected_revision:
                raise CampaignConflict("Campaign revision changed; reload before retrying.")
            if migration:
                validate_campaign_migration(previous, record)
            elif any(getattr(previous, key) != getattr(record, key) for key in _IDENTITY):
                raise CampaignConflict("Campaign ownership and package identity are immutable.")

            target_region: RegionalSnapshot | None = None
            region_expected_revision: int | None = None
            if validated_region is not None:
                if version == DB_VERSION_V1:
                    self._upgrade_v1_to_v2(connection)
                    version = DB_VERSION_CURRENT
                target_region = validated_region
                region_expected_revision = expected_revision if existing_region is not None else None
            elif existing_region is not None:
                # Non-regional updates preserve existing regional progress ONLY when active-arc
                # and cross-ledger invariants hold; reject drifting updates before any write.
                target_region = self._validate_ordinary_carryover_region(
                    previous, record, existing_region
                )
                region_expected_revision = expected_revision
            elif legacy_region is not None:
                # Ordinary put/migrate on an un-imported legacy campaign with a validated sidecar:
                # verify candidate consistency BEFORE upgrading or writing, then atomically upgrade
                # v1 -> v2 (if needed) and import the regional snapshot in the same transaction.
                target_region = self._validate_ordinary_carryover_region(
                    previous, record, legacy_region
                )
                if version == DB_VERSION_V1:
                    self._upgrade_v1_to_v2(connection)
                    version = DB_VERSION_CURRENT
                region_expected_revision = None

            self._write(connection, record, expected_revision)
            if target_region is not None:
                self._write_region(connection, target_region, region_expected_revision)
                self._mark_region_required(connection, record.id, record.revision)

            if prepared_live is not None:
                pref_read = self._read_preferences_in_tx(connection, record.id)
                if pref_read.preferences.live_combat_autosave:
                    proposed, payload = prepared_live
                    cp_status = check_optional_table(connection, LIVE_CHECKPOINT_TABLE)
                    if cp_status == "damaged":
                        raise self._unavailable("live checkpoint table is damaged or incompatible")
                    if cp_status == "absent":
                        if version == DB_VERSION_V1:
                            self._upgrade_v1_to_v2(connection)
                            version = DB_VERSION_CURRENT
                        create_optional_table(connection, LIVE_CHECKPOINT_TABLE)
                        existing_live = LiveCheckpointRead(table_status="ok", row_present=False)
                    else:
                        existing_live = self._read_live_checkpoint_in_tx(connection, record.id)
                    existing_avail = (
                        bool(existing_checkpoint_available)
                        and self._existing_live_row_intact(existing_live)
                    )
                    if not may_replace(
                        existing_live.index,
                        existing_row_present=existing_live.row_present,
                        existing_available=existing_avail,
                        proposed=proposed,
                        durable_revision_before=previous.revision,
                        durable_revision_after=record.revision,
                        durable_party_id=record.party_id,
                        parent_checkpoint_id=parent_id,
                    ):
                        raise CampaignConflict("Live checkpoint owner or successor mismatch.")
                    self._write_live_checkpoint(connection, proposed, payload)
                elif check_optional_table(connection, LIVE_CHECKPOINT_TABLE) == "ok":
                    self._delete_live_checkpoint(connection, record.id)
            elif check_optional_table(connection, LIVE_CHECKPOINT_TABLE) == "ok":
                # Non-combat commit, victory, defeat, withdrawal, concession, or precombat recovery
                # retires any previous live checkpoint atomically in the same transaction.
                self._delete_live_checkpoint(connection, record.id)

            self._commit(connection)

    def put(
        self,
        record: CampaignRecord,
        *,
        expected_revision: int,
        live_checkpoint: Any | None = None,
        parent_checkpoint_id: str | None = None,
        existing_checkpoint_available: bool = True,
    ) -> None:
        self._update_with_region(
            record,
            None,
            expected_revision=expected_revision,
            migration=False,
            live_checkpoint=live_checkpoint,
            parent_checkpoint_id=parent_checkpoint_id,
            existing_checkpoint_available=existing_checkpoint_available,
        )

    def put_with_region(
        self,
        record: CampaignRecord,
        region: RegionalSnapshot | None,
        *,
        expected_revision: int,
        live_checkpoint: Any | None = None,
        parent_checkpoint_id: str | None = None,
        existing_checkpoint_available: bool = True,
    ) -> None:
        """Atomically commit an updated campaign record, optional regional snapshot, and optional live checkpoint."""
        self._update_with_region(
            record,
            region,
            expected_revision=expected_revision,
            migration=False,
            live_checkpoint=live_checkpoint,
            parent_checkpoint_id=parent_checkpoint_id,
            existing_checkpoint_available=existing_checkpoint_available,
        )

    def migrate(
        self,
        record: CampaignRecord,
        *,
        expected_revision: int,
        live_checkpoint: Any | None = None,
        parent_checkpoint_id: str | None = None,
        existing_checkpoint_available: bool = True,
    ) -> None:
        """Commit an explicit versioned migration (for example a district join).

        Identity and owner stay byte-identical; new pins and migration markers may
        only be appended. An existing district pin may change only to a later
        version of the same package, and only when this commit appends that
        pin's `upgrade-district-v1` marker (BM17). Like put, the database write
        lock covers read/validate/write, so a refused, stale or corrupt
        migration leaves the stored source record untouched. Any existing
        regional snapshot is preserved with its revision kept aligned.
        """
        self._update_with_region(
            record,
            None,
            expected_revision=expected_revision,
            migration=True,
            live_checkpoint=live_checkpoint,
            parent_checkpoint_id=parent_checkpoint_id,
            existing_checkpoint_available=existing_checkpoint_available,
        )

    def migrate_with_region(
        self,
        record: CampaignRecord,
        region: RegionalSnapshot | None,
        *,
        expected_revision: int,
        live_checkpoint: Any | None = None,
        parent_checkpoint_id: str | None = None,
        existing_checkpoint_available: bool = True,
    ) -> None:
        """Atomically commit an explicit versioned migration together with a regional snapshot."""
        self._update_with_region(
            record,
            region,
            expected_revision=expected_revision,
            migration=True,
            live_checkpoint=live_checkpoint,
            parent_checkpoint_id=parent_checkpoint_id,
            existing_checkpoint_available=existing_checkpoint_available,
        )

    def import_region(self, region: RegionalSnapshot, *, expected_revision: int) -> bool:
        """Idempotently import a regional snapshot for an existing campaign at `expected_revision`.

        Returns True if the regional row was newly inserted (upgrading a v1 DB to v2
        inside the same `BEGIN IMMEDIATE` transaction if needed), or False if the
        campaign already has an authoritative validated regional row (never clobbering
        newer progress).
        """
        validated_region = validate_regional_snapshot(region)
        if type(expected_revision) is not int or expected_revision < 0:
            raise CampaignConflict("Expected revision must be a nonnegative integer.")
        if validated_region.revision != expected_revision:
            raise CampaignConflict("Regional snapshot revision must match expected campaign revision.")
        with self._connection() as connection:
            connection.execute("BEGIN IMMEDIATE")
            version = self._check_schema(connection)
            row = connection.execute(
                "SELECT * FROM campaigns WHERE id=?", (validated_region.campaign_id,)
            ).fetchone()
            if row is None:
                if version == DB_VERSION_CURRENT:
                    orphan = connection.execute(
                        "SELECT 1 FROM campaign_regions WHERE campaign_id=?",
                        (validated_region.campaign_id,),
                    ).fetchone()
                    if orphan is not None:
                        raise self._unavailable("orphaned regional record")
                raise KeyError(validated_region.campaign_id)
            previous = self._decode(row)
            region_required = self._row_region_required(row, version)
            existing_region = self._load_region_for_record(
                connection, version, previous, region_required=region_required
            )
            if previous.revision != expected_revision:
                raise CampaignConflict("Campaign revision changed; reload before retrying.")
            if existing_region is not None:
                return False
            self._check_proposed_ledgers(previous, validated_region)
            if version == DB_VERSION_V1:
                self._upgrade_v1_to_v2(connection)
            self._write_region(connection, validated_region, None)
            self._mark_region_required(connection, validated_region.campaign_id, validated_region.revision)
            self._commit(connection)
            return True

    def list_records(self) -> list[CampaignRecord]:
        with self._connection() as connection:
            with self._read_snapshot(connection) as version:
                if version == DB_VERSION_V1:
                    rows = connection.execute("SELECT * FROM campaigns ORDER BY id").fetchall()
                    orphan = None
                else:
                    rows = connection.execute(f"{self._JOINED_SELECT} ORDER BY c.id").fetchall()
                    orphan = connection.execute(
                        "SELECT campaign_id FROM campaign_regions "
                        "WHERE campaign_id NOT IN (SELECT id FROM campaigns) LIMIT 1"
                    ).fetchone()
        records = []
        for row in rows:
            record = self._decode(row)
            region_required = self._row_region_required(row, version)
            self._decode_joined_region_for_record(row, version, record, region_required=region_required)
            records.append(record)
        if orphan is not None:
            raise self._unavailable("orphaned regional record")
        return records

    def list_entries(self) -> list[CampaignEntry]:
        with self._connection() as connection:
            with self._read_snapshot(connection) as version:
                if version == DB_VERSION_V1:
                    rows = connection.execute("SELECT * FROM campaigns ORDER BY id").fetchall()
                    orphans = []
                else:
                    rows = connection.execute(f"{self._JOINED_SELECT} ORDER BY c.id").fetchall()
                    orphans = connection.execute(
                        "SELECT campaign_id FROM campaign_regions "
                        "WHERE campaign_id NOT IN (SELECT id FROM campaigns) ORDER BY campaign_id"
                    ).fetchall()
                live_state = {
                    row["id"]: (
                        self._read_preferences_in_tx(connection, row["id"]),
                        self._read_live_checkpoint_in_tx(connection, row["id"]),
                    )
                    for row in rows
                }
        entries = []
        for row in rows:
            try:
                record = self._decode(row)
                region_required = self._row_region_required(row, version)
                region = self._decode_joined_region_for_record(
                    row, version, record, region_required=region_required
                )
                preferences, live_checkpoint = live_state[row["id"]]
                entries.append(CampaignEntry(
                    id=row["id"], record=record, region=region,
                    preferences=preferences, live_checkpoint=live_checkpoint,
                ))
            except RecordUnavailable as exc:
                entries.append(CampaignEntry(id=row["id"], unavailable_reason=str(exc)))
        for orphan in orphans:
            entries.append(
                CampaignEntry(
                    id=orphan["campaign_id"],
                    unavailable_reason=str(self._unavailable("orphaned regional record")),
                )
            )
        if orphans:
            entries.sort(key=lambda entry: entry.id)
        return entries


class LegacySidecarMigrationResult(BaseModel):
    """Structured audit result returned by `migrate_legacy_arc_sidecar`."""

    model_config = ConfigDict(extra="forbid")
    campaign_id: str
    status: Literal["absent", "already_imported", "imported"]
    revision: int
    region: RegionalSnapshot | None = None
    source_sha256: str | None = None


def import_legacy_sidecar_if_present(
    root: Path,
    campaign_store: CampaignStore,
    campaign_id: str,
) -> RegionalSnapshot | None:
    """Explicitly and idempotently import one legacy `campaign_arcs.sqlite3` row into `campaigns.sqlite3`.

    Contract (`docs/restructuring/save-compatibility.md` Section 4.3):
    - `campaign_arcs.sqlite3` absent -> clean no-op (`None`).
    - `campaign_arcs.sqlite3` present, no row for `campaign_id` -> clean no-op (`None`).
    - Already imported (`campaigns.sqlite3` holds authoritative `campaign_regions` row) ->
      idempotent no-op (`None`); stale legacy sidecar bytes never clobber newer progress.
    - Healthy un-imported legacy row -> read-only parse, strict inner arc validation,
      campaign consistency cross-check, atomic `CampaignStore.import_region` with
      `RegionMigrationProvenance` (never modifying or deleting `campaign_arcs.sqlite3`).
    - Corrupt DB, missing `arc_states`, invalid JSON, unknown extra fields, malformed
      inner arc JSON, unsupported future schema version, or split-store mismatch ->
      fail closed with `RecordUnavailable`, preserving all files byte-identical.
    """
    record, existing_region = campaign_store.get_with_region(campaign_id)
    if existing_region is not None:
        return None
    snapshot = read_legacy_arc_sidecar_snapshot(
        Path(root),
        campaign_id,
        campaign_id=record.id,
        revision=record.revision,
        source="legacy_arc_sidecar",
    )
    if snapshot is None:
        return None
    validate_legacy_sidecar_consistency(record, snapshot)
    imported = campaign_store.import_region(snapshot, expected_revision=record.revision)
    if not imported:
        return None
    return snapshot


def migrate_legacy_arc_sidecar(
    root: Path,
    campaign_id: str,
    *,
    campaign_store: CampaignStore | None = None,
) -> LegacySidecarMigrationResult:
    """Migrate one campaign's legacy `campaign_arcs.sqlite3` sidecar row into `campaigns.sqlite3`."""
    root_path = Path(root)
    store = CampaignStore(root_path) if campaign_store is None else campaign_store
    record, existing_region = store.get_with_region(campaign_id)
    if existing_region is not None:
        return LegacySidecarMigrationResult(
            campaign_id=campaign_id,
            status="already_imported",
            revision=record.revision,
            region=existing_region,
            source_sha256=(
                existing_region.provenance.source_sha256
                if existing_region.provenance is not None
                else None
            ),
        )
    snapshot = read_legacy_arc_sidecar_snapshot(
        root_path,
        campaign_id,
        campaign_id=record.id,
        revision=record.revision,
        source="legacy_arc_sidecar",
    )
    if snapshot is None:
        return LegacySidecarMigrationResult(
            campaign_id=campaign_id,
            status="absent",
            revision=record.revision,
            region=None,
            source_sha256=None,
        )
    validate_legacy_sidecar_consistency(record, snapshot)
    imported = store.import_region(snapshot, expected_revision=record.revision)
    if not imported:
        current_record, current_region = store.get_with_region(campaign_id)
        return LegacySidecarMigrationResult(
            campaign_id=campaign_id,
            status="already_imported",
            revision=current_record.revision,
            region=current_region,
            source_sha256=(
                current_region.provenance.source_sha256
                if current_region is not None and current_region.provenance is not None
                else None
            ),
        )
    return LegacySidecarMigrationResult(
        campaign_id=campaign_id,
        status="imported",
        revision=record.revision,
        region=snapshot,
        source_sha256=(
            snapshot.provenance.source_sha256
            if snapshot.provenance is not None
            else None
        ),
    )


def migrate_all_legacy_arc_sidecars(
    root: Path,
    *,
    campaign_store: CampaignStore | None = None,
) -> list[LegacySidecarMigrationResult]:
    """Deterministically import all legacy sidecar rows for every campaign in `root`."""
    root_path = Path(root)
    store = CampaignStore(root_path) if campaign_store is None else campaign_store
    # Validate all rows up front so a corrupt sibling fails closed before writing.
    records = store.list_records()
    return [
        migrate_legacy_arc_sidecar(root_path, rec.id, campaign_store=store)
        for rec in records
    ]


class LegacyCampaignExportResult(BaseModel):
    """Audit report returned by `export_campaigns_to_legacy_v1` rollback reverse exporter."""

    model_config = ConfigDict(extra="forbid")
    source_root: str
    target_root: str
    campaign_ids: list[str]
    exported_arc_owner_ids: list[str]
    target_db_user_version: int
    campaigns_sha256: str
    arcs_sha256: str | None = None


def _prepare_campaigns_legacy_v1_export(
    src: Path,
) -> tuple[list[tuple[CampaignRecord, RegionalSnapshot | None]], list[tuple[str, str]]]:
    """Read-only validation and baseline-19d20985 pre-conversion for `campaigns.sqlite3`."""
    src_campaigns_db = src / "campaigns.sqlite3"
    if not src_campaigns_db.exists():
        raise FileNotFoundError(f"Source campaigns database not found: {src_campaigns_db}")
    src_store = CampaignStore.open_readonly(src)
    records = src_store.list_records()
    pairs: list[tuple[CampaignRecord, RegionalSnapshot | None]] = []
    for rec in records:
        loaded_rec, loaded_reg = src_store.get_with_region(rec.id)
        if loaded_reg is None:
            loaded_reg = read_legacy_arc_sidecar_snapshot(
                src,
                loaded_rec.id,
                campaign_id=loaded_rec.id,
                revision=loaded_rec.revision,
                source="legacy_arc_sidecar",
            )
            if loaded_reg is not None:
                validate_legacy_sidecar_consistency(loaded_rec, loaded_reg)
        pairs.append((loaded_rec, loaded_reg))
    # Pre-convert all regional snapshots to baseline-19d20985-compatible JSON BEFORE creating any directory
    # so any non-lossless post-baseline progression refuses cleanly with zero output side effects.
    arc_rows = [(rec.id, reg.to_baseline_v1_stored_arc_json()) for rec, reg in pairs if reg is not None]
    return pairs, arc_rows


def _write_and_verify_staged_campaigns_v1(
    staging_root: Path,
    pairs: list[tuple[CampaignRecord, RegionalSnapshot | None]],
    arc_rows: list[tuple[str, str]],
) -> tuple[list[str], int]:
    """Write v1 `campaigns.sqlite3` + optional `campaign_arcs.sqlite3` into `staging_root` and verify read-only."""
    staged_campaigns_db = staging_root / "campaigns.sqlite3"
    staged_arcs_db = staging_root / LEGACY_ARC_SIDECAR_FILENAME
    with closing(sqlite3.connect(staged_campaigns_db, isolation_level=None)) as db:
        db.execute("BEGIN IMMEDIATE")
        try:
            CampaignStore._create_campaigns_table(db)
            db.execute(f"PRAGMA user_version = {DB_VERSION_V1}")
            for rec, _ in pairs:
                db.execute(
                    "INSERT INTO campaigns (id, party_id, revision, payload) VALUES (?, ?, ?, ?)",
                    (rec.id, rec.party_id, rec.revision, rec.model_dump_json()),
                )
            db.commit()
        except Exception:
            if db.in_transaction:
                db.rollback()
            raise

    exported_arcs: list[str] = []
    if arc_rows:
        with closing(sqlite3.connect(staged_arcs_db, isolation_level=None)) as adb:
            adb.execute("BEGIN IMMEDIATE")
            try:
                adb.execute(
                    "CREATE TABLE arc_states (owner_id TEXT PRIMARY KEY, payload TEXT NOT NULL)"
                )
                for owner_id, arc_json in arc_rows:
                    adb.execute(
                        "INSERT INTO arc_states (owner_id, payload) VALUES (?, ?)",
                        (owner_id, arc_json),
                    )
                    exported_arcs.append(owner_id)
                adb.commit()
            except Exception:
                if adb.in_transaction:
                    adb.rollback()
                raise

    # Post-export verification on staging_root: confirm v1 schema, exact records, and lossless sidecar round-trip.
    verified_store = CampaignStore.open_readonly(staging_root)
    with closing(sqlite3.connect(f"{staged_campaigns_db.resolve().as_uri()}?mode=ro", uri=True)) as vdb:
        v_version = int(vdb.execute("PRAGMA user_version").fetchone()[0])
        v_tables = {
            row[0]
            for row in vdb.execute(
                "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'"
            ).fetchall()
        }
    if v_version != DB_VERSION_V1 or v_tables != {"campaigns"}:
        raise RecordUnavailable("reverse_export_verification_failed: target campaigns DB is not valid v1")
    verified_records = verified_store.list_records()
    if verified_records != [rec for rec, _ in pairs]:
        raise RecordUnavailable("reverse_export_verification_failed: exported campaign records differ")
    for rec, orig_reg in pairs:
        exported_reg = read_legacy_arc_sidecar_snapshot(
            staging_root,
            rec.id,
            campaign_id=rec.id,
            revision=rec.revision,
            source="legacy_arc_sidecar",
        )
        if orig_reg is None:
            if exported_reg is not None:
                raise RecordUnavailable("reverse_export_verification_failed: unexpected arc row exported")
        else:
            if (
                exported_reg is None
                or exported_reg.to_baseline_v1_stored_arc_dict() != orig_reg.to_baseline_v1_stored_arc_dict()
                or exported_reg.to_stored_arc_dict() != orig_reg.to_stored_arc_dict()
            ):
                raise RecordUnavailable("reverse_export_verification_failed: exported regional state differs")
    return exported_arcs, v_version


def export_campaigns_to_legacy_v1(
    source_root: Path,
    target_root: Path,
) -> LegacyCampaignExportResult:
    """Verified reverse exporter: convert v2 `campaigns.sqlite3` back to Schema-13 v1 + `campaign_arcs.sqlite3`.

    Used for post-cutover rollback recovery (`docs/restructuring/save-compatibility.md` Section 4.3)
    without discarding player progress made after cutover. Opens `source_root` strictly read-only,
    refuses existing targets, stages beside `target_root` on the same filesystem, and publishes
    the complete verified directory in one atomic `os.rename`.
    """
    src = Path(source_root).resolve()
    dst = Path(target_root).resolve()
    if src == dst:
        raise ValueError("reverse_export_requires_distinct_target_root")
    if dst.exists():
        raise FileExistsError("reverse_export_target_must_not_exist")

    # Strictly validate EVERY present source database read-only BEFORE creating any staging directory.
    # Import locally because the manual save reader also uses CampaignStore.
    from campaign_manual_saves import ManualStore

    ManualStore.open_readonly(src).read_export_rows()
    pairs, arc_rows = _prepare_campaigns_legacy_v1_export(src)

    # Stage beside target_root on the exact same filesystem and publish atomically in one directory rename.
    dst.parent.mkdir(parents=True, exist_ok=True)
    staging_root = Path(tempfile.mkdtemp(prefix=f".{dst.name}.export_staging_", dir=dst.parent))
    try:
        exported_arcs, v_version = _write_and_verify_staged_campaigns_v1(staging_root, pairs, arc_rows)
        os.rename(staging_root, dst)

        dst_campaigns_db = dst / "campaigns.sqlite3"
        dst_arcs_db = dst / LEGACY_ARC_SIDECAR_FILENAME
        return LegacyCampaignExportResult(
            source_root=str(src),
            target_root=str(dst),
            campaign_ids=[rec.id for rec, _ in pairs],
            exported_arc_owner_ids=exported_arcs,
            target_db_user_version=v_version,
            campaigns_sha256=hashlib.sha256(dst_campaigns_db.read_bytes()).hexdigest(),
            arcs_sha256=hashlib.sha256(dst_arcs_db.read_bytes()).hexdigest() if dst_arcs_db.is_file() else None,
        )
    finally:
        if staging_root.exists():
            shutil.rmtree(staging_root, ignore_errors=True)
