"""TKT-124 storage contract for opt-in live combat checkpoints (no engine imports).

Two OPTIONAL tables live beside `campaigns` and `campaign_regions` in the same
`campaigns.sqlite3`, so one `BEGIN IMMEDIATE` transaction can publish a campaign
revision and its paired live checkpoint together (docs/live-combat-checkpoints.md).

* `campaign_preferences` holds the per-campaign `live_combat_autosave` setting.
  A missing table, missing row or damaged row means OFF.
* `campaign_live_checkpoints` holds at most one live checkpoint per campaign.
  Indexed columns (owner, revision, event count, rules-version fingerprint in
  `engine_fingerprint`) are readable without decoding the payload, so stale,
  foreign or damaged rows are classified and replaced without ever touching
  the independent precombat record.

`PRAGMA user_version` deliberately stays 2: a rolled-back build that predates
these tables still opens the database and simply ignores them. The payload is
versioned by `format` + `schema_version`; the live payload model itself is
`campaign_live_checkpoint.LiveCombatCheckpoint`.
"""
from __future__ import annotations

import hashlib
import json
import re
import sqlite3
from typing import Annotated, Any, Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, StrictBool, StrictStr, ValidationError, field_validator

PREFERENCES_TABLE = 'campaign_preferences'
LIVE_CHECKPOINT_TABLE = 'campaign_live_checkpoints'
OPTIONAL_TABLES = (PREFERENCES_TABLE, LIVE_CHECKPOINT_TABLE)
REQUIRED_DB_VERSION = 2  # Unchanged on purpose; see module docstring.

PREFERENCES_FORMAT = 'campaign-preferences'
PREFERENCES_SCHEMA = 1
CHECKPOINT_FORMAT = 'campaign-live-combat-checkpoint'
CHECKPOINT_SCHEMA = 1
READABLE_CHECKPOINT_SCHEMAS: tuple[int, ...] = (CHECKPOINT_SCHEMA,)

LiveOwner = Literal['district', 'regional']
LIVE_OWNERS: tuple[str, ...] = ('district', 'regional')

PREFERENCES_DDL = (
    'CREATE TABLE campaign_preferences ('
    'campaign_id TEXT PRIMARY KEY NOT NULL REFERENCES campaigns(id), '
    'payload TEXT NOT NULL)'
)
LIVE_CHECKPOINT_DDL = (
    'CREATE TABLE campaign_live_checkpoints ('
    'campaign_id TEXT PRIMARY KEY NOT NULL REFERENCES campaigns(id), '
    'party_id TEXT NOT NULL, '
    'revision INTEGER NOT NULL CHECK (revision >= 0), '
    'event_count INTEGER NOT NULL CHECK (event_count >= 1), '
    'checkpoint_id TEXT NOT NULL, '
    "owner TEXT NOT NULL CHECK (owner IN ('district', 'regional')), "
    'engine_fingerprint TEXT NOT NULL, '
    'payload_sha256 TEXT NOT NULL, '
    'payload TEXT NOT NULL)'
)
# PRAGMA table_info: name -> (declared type, notnull, pk)
PREFERENCES_COLUMNS = {'campaign_id': ('TEXT', 1, 1), 'payload': ('TEXT', 1, 0)}
LIVE_CHECKPOINT_COLUMNS = {
    'campaign_id': ('TEXT', 1, 1),
    'party_id': ('TEXT', 1, 0),
    'revision': ('INTEGER', 1, 0),
    'event_count': ('INTEGER', 1, 0),
    'checkpoint_id': ('TEXT', 1, 0),
    'owner': ('TEXT', 1, 0),
    'engine_fingerprint': ('TEXT', 1, 0),
    'payload_sha256': ('TEXT', 1, 0),
    'payload': ('TEXT', 1, 0),
}
_EXPECTED = {PREFERENCES_TABLE: PREFERENCES_COLUMNS, LIVE_CHECKPOINT_TABLE: LIVE_CHECKPOINT_COLUMNS}
_DDL = {PREFERENCES_TABLE: PREFERENCES_DDL, LIVE_CHECKPOINT_TABLE: LIVE_CHECKPOINT_DDL}
_HEX64 = re.compile(r'^[0-9a-f]{64}$')

TableStatus = Literal['absent', 'ok', 'damaged']
Hex64 = Annotated[str, Field(pattern=r'^[0-9a-f]{64}$')]
Nat = Annotated[int, Field(strict=True, ge=0)]


def _uuid(value: str, code: str) -> str:
    try:
        if str(UUID(value)) == value:
            return value
    except (TypeError, ValueError, AttributeError):
        pass
    raise ValueError(code)


def payload_sha256(payload: str) -> str:
    """Integrity hash stored beside the payload; mismatch classifies as damaged."""
    return hashlib.sha256(payload.encode('utf-8')).hexdigest()


class _Strict(BaseModel):
    model_config = ConfigDict(extra='forbid', frozen=True)


class CampaignPreferences(_Strict):
    """Per-campaign player preference. Absent row == `live_combat_autosave=False`."""
    format: Literal['campaign-preferences'] = PREFERENCES_FORMAT
    schema_version: Literal[1] = PREFERENCES_SCHEMA
    campaign_id: StrictStr
    live_combat_autosave: StrictBool = False

    @field_validator('schema_version', mode='before')
    @classmethod
    def _integer_schema(cls, value):
        if type(value) is not int:
            raise ValueError('invalid_preferences_schema_version')
        return value

    @field_validator('campaign_id')
    @classmethod
    def _campaign_uuid(cls, value):
        return _uuid(value, 'invalid_preferences_campaign_id')

    def canonical_json(self) -> str:
        return json.dumps(self.model_dump(mode='json'), sort_keys=True, separators=(',', ':'))


class PreferenceRead(_Strict):
    """Never raises for damage: damaged/missing preferences read as OFF plus a reason."""
    preferences: CampaignPreferences
    source: Literal['absent', 'stored', 'damaged']
    reason: str | None = None


def default_preferences(campaign_id: str) -> CampaignPreferences:
    return CampaignPreferences(campaign_id=campaign_id)


def decode_preferences(raw: Any, campaign_id: str) -> PreferenceRead:
    """Decode one stored row; a missing row is `raw=None`."""
    if raw is None:
        return PreferenceRead(preferences=default_preferences(campaign_id), source='absent')
    try:
        from adventure.campaign_regions import _strict_json_loads
        data = _strict_json_loads(raw)
        if not isinstance(data, dict):
            raise ValueError('preferences_must_be_object')
        prefs = CampaignPreferences.model_validate(data)
        if prefs.campaign_id != campaign_id:
            raise ValueError('preferences_owner_mismatch')
        return PreferenceRead(preferences=prefs, source='stored')
    except (ValueError, TypeError, UnicodeError, ValidationError):
        return PreferenceRead(
            preferences=default_preferences(campaign_id), source='damaged',
            reason='Live combat autosave settings are damaged, so autosaving is off. '
                   'The expedition and its before-combat checkpoint are unaffected.')


class LiveCheckpointIndex(_Strict):
    """Indexed columns of one `campaign_live_checkpoints` row (payload excluded)."""
    campaign_id: StrictStr
    party_id: StrictStr
    revision: Nat
    event_count: Annotated[int, Field(strict=True, ge=1)]
    checkpoint_id: StrictStr
    owner: LiveOwner
    engine_fingerprint: Hex64
    payload_sha256: Hex64

    @field_validator('campaign_id', 'party_id', 'checkpoint_id')
    @classmethod
    def _uuids(cls, value):
        return _uuid(value, 'invalid_live_checkpoint_identity')

    def order_key(self) -> tuple[int, int]:
        """Monotonic publication order: district revisions advance, regional actions
        advance `event_count` at the same launch revision."""
        return self.revision, self.event_count


def index_from_row(row: Any) -> LiveCheckpointIndex | None:
    """Return the indexed identity of a row, or None if its columns are damaged."""
    try:
        return LiveCheckpointIndex(**{key: row[key] for key in LiveCheckpointIndex.model_fields})
    except (KeyError, IndexError, TypeError, ValueError, ValidationError):
        return None


def check_optional_table(connection: sqlite3.Connection, table: str) -> TableStatus:
    """Classify one optional table. Damage disables the optional feature only; it
    never makes `campaigns`/`campaign_regions` (or precombat recovery) unavailable."""
    if table not in _EXPECTED:
        raise ValueError(f'unknown_optional_table:{table}')
    row = connection.execute(
        "SELECT sql FROM sqlite_master WHERE type='table' AND name=?", (table,)
    ).fetchone()
    if row is None:
        return 'absent'
    columns = {
        info[1]: (str(info[2]).upper(), int(info[3]), int(info[5]))
        for info in connection.execute(f'PRAGMA table_info({table})').fetchall()
    }
    if columns != _EXPECTED[table]:
        return 'damaged'
    keys = {
        (fk[2], fk[3], fk[4])
        for fk in connection.execute(f'PRAGMA foreign_key_list({table})').fetchall()
    }
    if ('campaigns', 'campaign_id', 'id') not in keys:
        return 'damaged'
    return 'ok'


def create_optional_table(connection: sqlite3.Connection, table: str) -> None:
    """Create a missing optional table inside the caller's `BEGIN IMMEDIATE`."""
    connection.execute(_DDL[table])


def may_replace(
    existing: LiveCheckpointIndex | None,
    *,
    existing_row_present: bool,
    existing_available: bool = True,
    proposed: LiveCheckpointIndex,
    durable_revision_before: int,
    durable_revision_after: int,
    durable_party_id: str,
    parent_checkpoint_id: str | None,
) -> bool:
    """Who may replace the stored live checkpoint (evaluated inside the writer's
    `BEGIN IMMEDIATE`, after the campaign compare-and-swap succeeded).

    Only the owning session may publish: the proposal must be bound to the
    revision the same transaction commits, for the stored owner, without moving
    durable revisions backward. Then:
    * no row, a damaged row, or any non-`available` row (`existing_available=False`,
      stale revision/party/campaign, or `engine_fingerprint` mismatch) is replaceable
      by `any_owner_commit`;
    * an `available` regional row is bound to its staged battle at
      `durable_revision_before`: same-revision (`N -> N`) regional updates require
      `owner_successor`, while any revision-advancing commit (`N -> N+1`, e.g. starting
      a new fight after a read-only `default` resume) supersedes it;
    * otherwise, a valid `available` row is replaceable only by its own successor:
      the proposer names it as parent and the publication order strictly advances.
    """
    if (
        durable_revision_after < durable_revision_before
        or proposed.revision != durable_revision_after
        or proposed.party_id != durable_party_id
    ):
        return False
    if not existing_row_present or existing is None or not existing_available:
        return True
    if (
        existing.campaign_id != proposed.campaign_id
        or existing.party_id != durable_party_id
        or existing.revision != durable_revision_before
        or existing.engine_fingerprint != proposed.engine_fingerprint
    ):
        return True
    if existing.owner == 'regional' and durable_revision_after > durable_revision_before:
        return True
    return existing.checkpoint_id == parent_checkpoint_id and existing.order_key() < proposed.order_key()


def is_hex64(value: Any) -> bool:
    return isinstance(value, str) and bool(_HEX64.match(value))
