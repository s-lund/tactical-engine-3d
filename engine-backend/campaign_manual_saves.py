"""Immutable named saves: typed exploration baseline plus deterministic intents.

Replay reconstructs combat queues and decision closures without pickle or code
in save files. It runs against an isolated memory store and verifies state before
publishing a new campaign branch. Autosave records retain their existing format.
"""
from contextlib import closing
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import shutil
import sqlite3
import tempfile
from typing import Annotated, Literal
from uuid import uuid4

from pydantic import Field, ValidationError, field_validator, model_validator
from combat_rules_version import (
    COMBAT_RULES_VERSION,
    DISTRICT_MECHANICAL_DIGEST_KIND,
    combat_rules_fingerprint,
    mechanical_combat_snapshot_for_work,
    mechanical_pending_revival_snapshot,
)
from models import SCHEMA5_UNIT_DEFAULTS

from adventure.campaign_regions import (
    LEGACY_ARC_SIDECAR_FILENAME,
    RegionDigestShape,
    RegionalSnapshot,
    RegionMigrationProvenance,
    _strict_json_loads,
    decode_regional_snapshot_dict,
    read_legacy_arc_sidecar_snapshot,
    validate_legacy_sidecar_consistency,
    validate_owner_region_ledger_completeness,
    validate_regional_snapshot,
)
from adventure.campaign_state import (
    CampaignRecord,
    CURRENT_SCHEMA,
    RandomState,
    SCHEMA6_STATE_DEFAULTS,
    validate_snapshot,
)
from adventure.k1_factions import FactionLedgerState
from adventure.k3_travel import TravelLedgerState
from adventure.campaign_store import (
    CampaignConflict,
    LegacyCampaignExportResult,
    _prepare_campaigns_legacy_v1_export,
    _write_and_verify_staged_campaigns_v1,
)
import campaign_api_models as m
from campaign_packages import package
from campaign_player import PlayerCampaignSession
from runtime_ids import identities
from storage_records import RecordUnavailable

LEGACY_MANUAL_SAVE_FORMAT = 1
CURRENT_MANUAL_SAVE_FORMAT = 2
READABLE_MANUAL_SAVE_FORMATS: tuple[int, ...] = (
    LEGACY_MANUAL_SAVE_FORMAT,
    CURRENT_MANUAL_SAVE_FORMAT,
)


class IntentEvent(m.Strict):
    kind: Literal['intent'] = 'intent'
    request: m.IntentRequest
    identities: list[str]


class CombatEvent(m.Strict):
    kind: Literal['combat'] = 'combat'
    request: m.CombatRequest
    identities: list[str]


Event = Annotated[IntentEvent | CombatEvent, Field(discriminator='kind')]


class SaveRequest(m.Strict):
    name: str = Field(min_length=1, max_length=80)
    revision: Annotated[int, Field(strict=True, ge=0)]

    @field_validator('name')
    @classmethod
    def clean_name(cls, value):
        value = value.strip()
        if not value or any(ord(c) < 32 for c in value):
            raise ValueError('Enter a save name without control characters.')
        return value


class LoadRequest(m.Strict):
    recovery: Literal['default', 'precombat'] = 'default'


class Summary(m.Strict):
    id: str
    name: str
    created_at: str
    party_name: str
    location: str
    mode: str
    unavailable_reason: str | None = None
    can_load: bool = True
    can_load_precombat: bool = False
    rules_version: int | None = None


INCOMPATIBLE_MANUAL_SAVE_PRECOMBAT_REASON = (
    'This saved fight or decision needs an earlier rules version of the engine. '
    'You can still load from before it started.'
)
INCOMPATIBLE_MANUAL_SAVE_REASON = (
    'This saved fight or decision needs an earlier rules version of the engine. '
    'The original save was preserved.'
)
ManualDigestKind = Literal['legacy-view-v1', 'district-mechanical-v1']


class ManualSave(m.Strict):
    """Digest version N hashes the campaign-record schema-N state shape (1:
    before campaign facts; 2: before trap/container state and item quality;
    3: before Hit Point maximum reductions; 4: before the closed L5 Unit fields;
    5: before the four botanical State tables; 8: before object Burning and
    measured area-origin fields; 9: before the two area shapes were combined;
    10: before the critical-hit flag moved into the usage ledger).
    Origins upgrade explicitly via CampaignRecord; combat/pending replays are
    pinned to `COMBAT_RULES_VERSION` (`engine_fingerprint`) and verified by a
    mechanical-only digest (`district-mechanical-v1`).

    `format_version`:
    - `1` (legacy pre-P3 saves, default when absent): no embedded regional snapshot;
      regional state (if any) is resolved read-only from legacy `campaign_arcs.sqlite3`.
    - `2` (P3 atomic saves): self-contained; embeds optional `RegionalSnapshot`
      covered by the versioned integrity `digest` and never consults `campaign_arcs.sqlite3`.
    """
    version: Literal[1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15] = CURRENT_SCHEMA
    format_version: Literal[1, 2] = LEGACY_MANUAL_SAVE_FORMAT
    summary: Summary
    origin: CampaignRecord
    events: list[Event]
    regional_snapshot: RegionalSnapshot | None = None
    digest: str = Field(pattern=r'^[0-9a-f]{64}$')
    digest_kind: ManualDigestKind = 'legacy-view-v1'
    engine_fingerprint: str = Field(pattern=r'^[0-9a-f]{64}$')
    rules_version: Annotated[int, Field(strict=True, ge=1)] | None = None

    @field_validator('version', mode='before')
    @classmethod
    def version_is_integer(cls, value):
        if type(value) is not int:
            raise ValueError('invalid_manual_save_version')
        return value

    @field_validator('format_version', mode='before')
    @classmethod
    def format_version_is_integer(cls, value):
        if type(value) is not int:
            raise ValueError('invalid_manual_save_format_version')
        return value

    @field_validator('rules_version', mode='before')
    @classmethod
    def rules_version_is_integer(cls, value):
        if value is not None and type(value) is not int:
            raise ValueError('invalid_manual_save_rules_version')
        return value

    @model_validator(mode='before')
    @classmethod
    def strict_embedded_region_keys(cls, value):
        if isinstance(value, dict):
            raw_region = value.get('regional_snapshot')
            if isinstance(raw_region, dict):
                return {**value, 'regional_snapshot': decode_regional_snapshot_dict(raw_region)}
        return value

    @model_validator(mode='after')
    def validate_format_and_region(self):
        if self.format_version == LEGACY_MANUAL_SAVE_FORMAT:
            if self.regional_snapshot is not None:
                raise ValueError('legacy_manual_save_cannot_embed_regional_snapshot')
            if self.rules_version is not None or self.digest_kind != 'legacy-view-v1':
                raise ValueError('legacy_manual_save_cannot_embed_rules_metadata')
            return self
        if self.rules_version is not None and self.engine_fingerprint != combat_rules_fingerprint(self.rules_version):
            raise ValueError('manual_save_rules_version_mismatch')
        if self.regional_snapshot is not None:
            validated = validate_regional_snapshot(self.regional_snapshot)
            if validated.campaign_id != self.origin.id:
                raise ValueError('manual_save_regional_campaign_id_mismatch')
            if validated.revision < self.origin.revision:
                raise ValueError('manual_save_regional_revision_below_origin')
            if not self.events and validated.revision != self.origin.revision:
                raise ValueError('manual_save_regional_revision_mismatch')
            if not self.events:
                validate_owner_region_ledger_completeness(self.origin, validated)
            self.regional_snapshot = validated
        return self


def engine_fingerprint():
    """Explicit combat rules fingerprint (compiled constant; works without `.py` files)."""
    return combat_rules_fingerprint()


def _validate_manual_save_json(raw: str) -> ManualSave:
    """Strictly parse and validate a serialized ManualSave JSON payload.

    Uses `_strict_json_loads` to reject duplicate keys, NaN/Infinity, and non-int
    booleans on top-level/regional fields, then delegates to `model_validate_json`
    so JSON arrays in measured-scene `scene_positions` and `native_scene_receipts`
    deserialize natively into Pydantic `tuple` fields.
    """
    data = _strict_json_loads(raw)
    if not isinstance(data, dict):
        raise ValueError('Expected a manual save object.')
    if 'version' in data and type(data['version']) is not int:
        raise ValueError('invalid_manual_save_version')
    if 'format_version' in data and type(data['format_version']) is not int:
        raise ValueError('invalid_manual_save_format_version')
    raw_region = data.get('regional_snapshot')
    if isinstance(raw_region, dict):
        decode_regional_snapshot_dict(raw_region)
    return ManualSave.model_validate_json(raw)


class ManualStore:
    def __init__(self, root: Path, *, read_only: bool = False):
        self._read_only = bool(read_only)
        self.root = Path(root)
        self.path = self.root / 'campaign_manual_saves.sqlite3'
        if self._read_only:
            return
        self.root.mkdir(parents=True, exist_ok=True)
        if not self.path.exists():
            with closing(sqlite3.connect(self.path, timeout=5, isolation_level=None)) as db:
                db.execute('BEGIN IMMEDIATE')
                try:
                    db.execute('CREATE TABLE IF NOT EXISTS saves (id TEXT PRIMARY KEY, payload TEXT NOT NULL)')
                    db.commit()
                except Exception:
                    if db.in_transaction:
                        db.rollback()
                    raise

    @classmethod
    def open_readonly(cls, root: Path) -> 'ManualStore':
        """Open `campaign_manual_saves.sqlite3` strictly read-only without creating or mutating it."""
        return cls(root, read_only=True)

    def _unavailable(self, reason: str) -> RecordUnavailable:
        return RecordUnavailable(f'{self.path.name}: {reason}; records were preserved.')

    def _open_readonly(self) -> sqlite3.Connection:
        uri = f'{self.path.resolve().as_uri()}?mode=ro'
        return sqlite3.connect(uri, uri=True, timeout=5)

    def _check_saves_table(self, db: sqlite3.Connection) -> None:
        if db.execute('PRAGMA user_version').fetchone()[0] != 0:
            raise self._unavailable('unsupported manual save database version')
        table = db.execute(
            "SELECT 1 FROM sqlite_master WHERE type='table' AND name='saves'"
        ).fetchone()
        if table is None:
            raise self._unavailable('manual save database is missing saves table')
        cols = {
            row[1]: (str(row[2]).upper(), int(row[5]), int(row[3]))
            for row in db.execute('PRAGMA table_info(saves)').fetchall()
        }
        if set(cols) != {'id', 'payload'} or cols['id'][:2] != ('TEXT', 1) or cols['payload'] != ('TEXT', 0, 1):
            raise self._unavailable('manual save database schema is damaged or incompatible')

    def _write(self, db: sqlite3.Connection, save: ManualSave, payload: str) -> None:
        """Transaction-local write seam; failures roll back the atomic manual save write."""
        db.execute('INSERT INTO saves (id, payload) VALUES (?, ?)', (save.summary.id, payload))

    def _commit(self, db: sqlite3.Connection) -> None:
        """Transaction-local commit seam; failures before commit roll back."""
        db.commit()

    def create(self, save: ManualSave):
        if self._read_only:
            raise PermissionError('ManualStore is opened read-only.')
        validated = _validate_manual_save_json(save.model_dump_json())
        payload = validated.model_dump_json()
        db = None
        try:
            db = sqlite3.connect(self.path, timeout=5, isolation_level=None)
            db.execute('BEGIN IMMEDIATE')
            table = db.execute(
                "SELECT 1 FROM sqlite_master WHERE type='table' AND name='saves'"
            ).fetchone()
            if table is None:
                existing = db.execute(
                    "SELECT 1 FROM sqlite_master WHERE name NOT LIKE 'sqlite_%'"
                ).fetchone()
                if existing is not None:
                    raise self._unavailable('manual save database schema is damaged or incompatible')
                db.execute('CREATE TABLE saves (id TEXT PRIMARY KEY, payload TEXT NOT NULL)')
            else:
                self._check_saves_table(db)
            self._write(db, validated, payload)
            self._commit(db)
        except sqlite3.IntegrityError as exc:
            raise CampaignConflict('Manual save identity already exists.') from exc
        except sqlite3.DatabaseError as exc:
            raise self._unavailable('manual save database is damaged or unavailable') from exc
        finally:
            if db is not None:
                if db.in_transaction:
                    db.rollback()
                db.close()

    def get(self, save_id: str) -> ManualSave:
        if not self.path.exists():
            raise KeyError(save_id)
        if not self.path.is_file():
            raise self._unavailable('manual save database path is unavailable')
        try:
            with closing(self._open_readonly()) as db:
                self._check_saves_table(db)
                row = db.execute('SELECT payload FROM saves WHERE id=?', (save_id,)).fetchone()
        except RecordUnavailable:
            raise
        except sqlite3.DatabaseError as exc:
            raise self._unavailable('manual save database is damaged or unavailable') from exc
        if row is None:
            raise KeyError(save_id)
        return self._decode_row(save_id, row[0])

    @staticmethod
    def _decode_row(save_id: str, payload: str) -> ManualSave:
        if not isinstance(save_id, str) or not isinstance(payload, str):
            raise RecordUnavailable('Manual save payload is damaged; the original was preserved.')
        try:
            result = _validate_manual_save_json(payload)
        except (ValueError, TypeError, UnicodeError, ValidationError) as exc:
            raise RecordUnavailable(
                'This save is damaged or incompatible. Its original record was preserved.'
            ) from exc
        if result.summary.id != save_id:
            raise RecordUnavailable('Manual save identity is damaged; the original was preserved.')
        return result

    def read_export_rows(self) -> list[tuple[str, str, ManualSave]]:
        """Decode every row in one read snapshot. Replay eligibility is a separate check."""
        if not self.path.exists():
            return []
        try:
            if not self.path.is_file() or self.path.stat().st_size == 0:
                raise self._unavailable('manual save database is empty or unavailable')
            with closing(self._open_readonly()) as db:
                db.execute('BEGIN DEFERRED')
                self._check_saves_table(db)
                if db.execute('PRAGMA quick_check').fetchall() != [('ok',)]:
                    raise self._unavailable('manual save database is damaged')
                return [
                    (save_id, payload, self._decode_row(save_id, payload))
                    for save_id, payload in db.execute('SELECT id, payload FROM saves ORDER BY rowid ASC')
                ]
        except (OSError, sqlite3.DatabaseError) as exc:
            raise self._unavailable('manual save database is damaged or unavailable') from exc

    def summaries(self):
        if not self.path.exists():
            return []
        try:
            with closing(self._open_readonly()) as db:
                self._check_saves_table(db)
                ids = [r[0] for r in db.execute('SELECT id FROM saves ORDER BY rowid DESC')]
        except (RecordUnavailable, sqlite3.DatabaseError) as exc:
            return [Summary(
                id='manual-saves-unavailable',
                name='Unavailable saves',
                created_at='',
                party_name='',
                location='',
                mode='',
                unavailable_reason=str(exc),
            )]
        has_legacy_sidecar = (self.root / LEGACY_ARC_SIDECAR_FILENAME).exists()
        current_fp = engine_fingerprint()
        rows = []
        for save_id in ids:
            try:
                save = self.get(save_id)
                legacy_region = None
                if save.format_version == LEGACY_MANUAL_SAVE_FORMAT and has_legacy_sidecar:
                    legacy_region = read_legacy_arc_sidecar_snapshot(
                        self.root,
                        save_id,
                        campaign_id=save.origin.id,
                        revision=save.origin.revision,
                        source='manual_save_branch',
                    )
                    if legacy_region is not None and not save.events:
                        validate_legacy_sidecar_consistency(save.origin, legacy_region)
                if save.events and save.engine_fingerprint != current_fp:
                    precombat_ok = _can_offer_precombat_fallback(save, legacy_region=legacy_region)
                    reason = (
                        INCOMPATIBLE_MANUAL_SAVE_PRECOMBAT_REASON
                        if precombat_ok
                        else INCOMPATIBLE_MANUAL_SAVE_REASON
                    )
                    rows.append(save.summary.model_copy(update={
                        'unavailable_reason': reason,
                        'can_load': False,
                        'can_load_precombat': precombat_ok,
                        'rules_version': save.rules_version,
                    }))
                else:
                    rows.append(save.summary.model_copy(update={
                        'can_load': True,
                        'can_load_precombat': False,
                        'rules_version': save.rules_version,
                    }))
            except ValueError as exc:
                reason = (
                    str(exc)
                    if isinstance(exc, RecordUnavailable) and LEGACY_ARC_SIDECAR_FILENAME in str(exc)
                    else 'This save is damaged or incompatible. Its original record was preserved.'
                )
                rows.append(Summary(id=save_id, name='Unavailable save', created_at='',
                    party_name='', location='', mode='', unavailable_reason=reason,
                    can_load=False, can_load_precombat=False))
        return rows


class ReplayStore:
    """No disk publication during replay, including per-action autosaves."""
    def __init__(self, record, *, region: RegionalSnapshot | None = None):
        self.record = record.model_copy(deep=True)
        self._staged_region: RegionalSnapshot | None = (
            validate_regional_snapshot(region) if region is not None else None
        )

    def get(self, record_id):
        if record_id != self.record.id:
            raise KeyError(record_id)
        return self.record.model_copy(deep=True)

    def get_region(self, record_id) -> RegionalSnapshot | None:
        if record_id != self.record.id:
            raise KeyError(record_id)
        if self._staged_region is None:
            return None
        return self._staged_region.model_copy(deep=True)

    def get_with_region(self, record_id) -> tuple[CampaignRecord, RegionalSnapshot | None]:
        return self.get(record_id), self.get_region(record_id)

    def put(self, record, *, expected_revision):
        self.put_with_region(record, None, expected_revision=expected_revision)

    def put_with_region(self, record, region: RegionalSnapshot | None, *, expected_revision):
        if self.record.revision != expected_revision or record.revision != expected_revision + 1:
            raise CampaignConflict('Replay revision mismatch.')
        validated_record = CampaignRecord.model_validate_json(record.model_dump_json())
        if region is not None:
            validated_region = validate_regional_snapshot(region)
            if validated_region.campaign_id != validated_record.id:
                raise CampaignConflict('Regional snapshot campaign_id must match campaign record id.')
            if validated_region.revision != validated_record.revision:
                raise CampaignConflict('Regional snapshot revision must match campaign record revision.')
            self._staged_region = validated_region
        elif self._staged_region is not None:
            self._staged_region = self._staged_region.with_revision(validated_record.revision)
        self.record = validated_record

    def migrate(self, record, *, expected_revision):
        self.migrate_with_region(record, None, expected_revision=expected_revision)

    def migrate_with_region(self, record, region: RegionalSnapshot | None, *, expected_revision):
        from adventure.campaign_store import validate_campaign_migration
        validate_campaign_migration(self.get(record.id), record)
        self.put_with_region(record, region, expected_revision=expected_revision)


def prepare(session):
    """Keep only the current encounter/pending check's action history."""
    if (session._work.state.mode != 'combat' and session._pending_check is None
            and getattr(session,'_pending_object_round',None) is None
            and getattr(session,'_pending_quiet_movement',None) is None
            and session._work.revival_game is None):
        session._manual_origin = session.saved_record()
        session._manual_events = []


def record_event(session, request, dispatch):
    from session_runtime import current_runtime
    current_runtime()
    prepare(session)
    with identities() as generated:
        previous_inflight = getattr(session, '_inflight_manual_event', None)
        session._inflight_manual_event = (request, generated)
        try:
            dispatch(session, request)
        finally:
            session._inflight_manual_event = previous_inflight
    if hasattr(session, '_manual_origin'):
        event = (CombatEvent if isinstance(request, m.CombatRequest) else IntentEvent)
        session._manual_events.append(event(request=request.model_copy(deep=True), identities=generated))


# State fields each later record schema introduced, with the value its explicit
# migration assigns. An older save verifies only while they still hold that value.
_STATE_ADDED = {2: {'campaign_facts': set()}, 3: {'traps': {}, 'containers': {}},
                6: SCHEMA6_STATE_DEFAULTS, 7: {'native_corpse_stamps': {}},
                8: {'scene_positions': {}, 'native_scene_receipts': {}},
                13: {
                    'k1_factions': FactionLedgerState().model_dump(mode='python'),
                    'k3_travel': TravelLedgerState().model_dump(mode='python'),
                },
                15: {'merchants': {}, 'next_acquired_seq': 1}}
_ITEM_ADDED = {
    3: {'quality': None},
    15: {
        'instance_id': None, 'identified': True, 'attuned': False,
        'charges': None, 'acquired_round': 0, 'acquired_seq': 0,
    },
}
_HERO_ADDED = {
    4: {'hp_max_reduction': 0},  # BM20, on party records and units
    12: {'advancement_feats': {}, 'level_choices': {}, 'magical_discoveries': []},
}
_UNIT_ADDED = {
    5: SCHEMA5_UNIT_DEFAULTS,
    12: {
        'spell_slots_4': 0, 'spell_slots_4_max': 0,
        'spell_slots_5': 0, 'spell_slots_5_max': 0,
        'spell_slots_6': 0, 'spell_slots_6_max': 0,
    },
    14: {
        'spell_slots_7': 0, 'spell_slots_7_max': 0,
        'spell_slots_8': 0, 'spell_slots_8_max': 0,
        'spell_slots_9': 0, 'spell_slots_9_max': 0,
    },
}


def _legacy_shape(state, version, *, c2_shape='feature_latch'):
    unit_latch = version == 10 or c2_shape in {'full', 'wave_a'}
    omit_empty_area_meta = c2_shape in {'wave_a', 'before_c2'}
    if version < 11 and (unit_latch or omit_empty_area_meta):
        from game_botanical_scene_elapsed import historical_c2_save_shape
        state = historical_c2_save_shape(state, unit_latch=unit_latch,
                                         omit_empty_area_meta=omit_empty_area_meta)
    if version < 9:
        from game_botanical_scene_elapsed import historical_schema8_additive_shape
        state = historical_schema8_additive_shape(state)
    for schema in range(version + 1, CURRENT_SCHEMA + 1):
        for key, migrated in _STATE_ADDED.get(schema, {}).items():
            if state.get(key) == migrated:
                state.pop(key)
        for key, migrated in _ITEM_ADDED.get(schema, {}).items():
            for record in state.get('party', {}).get('records', {}).values():
                for stack in record.get('carried', ()):
                    if stack.get(key, migrated) == migrated:
                        stack.pop(key, None)
        for key, migrated in _HERO_ADDED.get(schema, {}).items():
            for table in ('records', 'units'):
                for row in state['party'][table].values():
                    if row.get(key, migrated) == migrated:
                        row.pop(key, None)
        for key, migrated in _UNIT_ADDED.get(schema, {}).items():
            for row in state['party']['units'].values():
                if row.get(key, migrated) == migrated:
                    row.pop(key, None)
            if schema in (12, 14) and isinstance(state.get('native_scene_receipts'), dict):
                for receipt in state['native_scene_receipts'].values():
                    if isinstance(receipt, dict):
                        for bucket in ('units', 'dead_bodies'):
                            for row in receipt.get(bucket, ()):
                                if isinstance(row, dict) and row.get(key, migrated) == migrated:
                                    row.pop(key, None)
        if schema == 12 and isinstance(state.get('native_scene_receipts'), dict):
            for key, migrated in _HERO_ADDED.get(12, {}).items():
                for receipt in state['native_scene_receipts'].values():
                    if isinstance(receipt, dict):
                        for bucket in ('units', 'dead_bodies'):
                            for row in receipt.get(bucket, ()):
                                if isinstance(row, dict) and row.get(key, migrated) == migrated:
                                    row.pop(key, None)
            for receipt in state['native_scene_receipts'].values():
                if isinstance(receipt, dict):
                    for bucket in ('units', 'dead_bodies'):
                        for row in receipt.get(bucket, ()):
                            if isinstance(row, dict) and row.get('wild_shape_forms') is None:
                                row.pop('wild_shape_forms', None)
    return state


def _can_offer_precombat_fallback(
    save: ManualSave,
    *,
    legacy_region: RegionalSnapshot | None = None,
) -> bool:
    """True when an incompatible event-bearing save holds a valid quiet origin to load before combat."""
    if not save.events:
        return False
    origin = save.origin
    if origin.interrupted_combat or origin.snapshot.state.mode != 'explore':
        return False
    try:
        if save.format_version == CURRENT_MANUAL_SAVE_FORMAT:
            if save.regional_snapshot is not None:
                if save.regional_snapshot.active_arc != 'none':
                    return False
                aligned = save.regional_snapshot.with_revision(origin.revision)
                validate_legacy_sidecar_consistency(origin, aligned)
                validate_owner_region_ledger_completeness(origin, aligned)
        elif legacy_region is not None:
            if legacy_region.active_arc != 'none':
                return False
            validate_legacy_sidecar_consistency(origin, legacy_region)
            validate_owner_region_ledger_completeness(origin, legacy_region)
    except ValueError:
        return False
    return True


def digest_for_work(
    session,
    work,
    version=CURRENT_SCHEMA,
    *,
    c2_shape='feature_latch',
    regional: RegionalSnapshot | None = None,
    region_shape: RegionDigestShape = 'v8',
    pending_check=None,
    digest_kind: ManualDigestKind | None = None,
):
    game = work.game
    revival = work.revival_game
    state = _legacy_shape(work.state.model_dump(mode='python'), version,
                          c2_shape=c2_shape)
    rng_dump = RandomState.capture(work.rng.getstate()).model_dump()
    if game is None and pending_check is None and revival is None:
        data = [state, rng_dump, None, None]
    else:
        effective_kind: ManualDigestKind = (
            DISTRICT_MECHANICAL_DIGEST_KIND if digest_kind is None else digest_kind
        )
        if effective_kind == DISTRICT_MECHANICAL_DIGEST_KIND:
            combat = mechanical_combat_snapshot_for_work(session, work) if game else None
            pending = pending_check.view.model_dump(mode='python', exclude={'id'}) if pending_check else None
            if revival is not None:
                pending = mechanical_pending_revival_snapshot(revival)
            data = [DISTRICT_MECHANICAL_DIGEST_KIND, state, rng_dump, combat, pending]
        else:
            # Legacy UI-projection digest retained for backwards verification / v1 export.
            combat = (
                session._combat_state_for_work(work).model_dump(mode='python', exclude={'playback_epoch'})
                if game
                else None
            )
            pending = pending_check.view.model_dump(mode='python', exclude={'id'}) if pending_check else None
            if revival is not None:
                pending = {'revivify': revival._decision_data['attempt'].model_dump(),
                           'decision': revival.pending_decision.model_dump()}
                frame = getattr(revival, '_quiet_revival_frame', None)
                if frame is not None:
                    from game_c5_revivify_quiet_scene import QuietSceneRevivalFrame
                    if type(frame) is not QuietSceneRevivalFrame:
                        raise ValueError('quiet_revival_typed_server_offer_required')
                    pending['quiet_scene'] = frame.model_dump()
            data = [state, rng_dump, combat, pending]
    if regional is not None:
        validated_region = validate_regional_snapshot(regional)
        data.append({'regional_snapshot_v1': validated_region.canonical_json_for_shape(region_shape)})
    # Sets must hash identically across fresh Python processes.
    return hashlib.sha256(json.dumps(_canonical(data), sort_keys=True, separators=(',', ':')).encode()).hexdigest()


def digest(
    session,
    version=CURRENT_SCHEMA,
    *,
    c2_shape='feature_latch',
    regional: RegionalSnapshot | None = None,
    region_shape: RegionDigestShape = 'v8',
    digest_kind: ManualDigestKind | None = None,
):
    return digest_for_work(
        session,
        session._work,
        version,
        c2_shape=c2_shape,
        regional=regional,
        region_shape=region_shape,
        pending_check=session._pending_check,
        digest_kind=digest_kind,
    )


def _exploration_origin_digest(
    origin: CampaignRecord,
    version: int = CURRENT_SCHEMA,
    *,
    regional: RegionalSnapshot | None = None,
    region_shape: RegionDigestShape = 'v8',
) -> str:
    """Compute the canonical quiet-save digest directly from a quiet save origin."""
    state = _legacy_shape(origin.snapshot.state.model_dump(mode='python'), version)
    data = [state, origin.snapshot.rng.model_dump(mode='python'), None, None]
    if regional is not None:
        validated_region = validate_regional_snapshot(regional)
        data.append({'regional_snapshot_v1': validated_region.canonical_json_for_shape(region_shape)})
    return hashlib.sha256(
        json.dumps(_canonical(data), sort_keys=True, separators=(',', ':')).encode()
    ).hexdigest()


def _validate_quiet_session_against_origin(
    session,
    origin: CampaignRecord,
    *,
    region: RegionalSnapshot | None,
) -> None:
    """Reject live/origin/durable/regional divergence before serializing a quiet named save."""
    if origin.interrupted_combat:
        raise RecordUnavailable(
            'Quiet manual save origin has interrupted combat; records were preserved.'
        )
    if (
        session._work.game is not None
        or session._pending_check is not None
        or session._work.revival_game is not None
        or getattr(session, '_pending_object_round', None) is not None
        or getattr(session, '_pending_quiet_movement', None) is not None
    ):
        raise RecordUnavailable(
            'Quiet manual save cannot be written during active combat or pending decisions; records were preserved.'
        )
    if (
        origin.id != session.instance_id
        or origin.revision != session.state.revision
        or origin.snapshot.state.revision != origin.revision
    ):
        raise RecordUnavailable(
            'Quiet manual save origin identity or revision disagrees with live session; records were preserved.'
        )
    try:
        validate_snapshot(origin.snapshot, session)
        if origin.precombat is not None:
            validate_snapshot(origin.precombat, session)
    except ValueError as exc:
        raise RecordUnavailable(
            f'Quiet manual save origin snapshot is invalid ({exc}); records were preserved.'
        ) from exc
    durable = session._store.get(session.instance_id)
    if _canonical_json(durable) != _canonical_json(origin):
        raise RecordUnavailable(
            'Quiet manual save origin disagrees with committed campaign record; records were preserved.'
        )
    live_state = session.state
    live_rng = RandomState.capture(session._work.rng.getstate())
    if _canonical_json(live_state) != _canonical_json(origin.snapshot.state):
        raise RecordUnavailable(
            'Quiet manual save live state disagrees with save origin; records were preserved.'
        )
    if live_rng != origin.snapshot.rng:
        raise RecordUnavailable(
            'Quiet manual save live RNG disagrees with save origin; records were preserved.'
        )
    if region is not None:
        validate_legacy_sidecar_consistency(origin, region)


def _canonical_json(model) -> str:
    return json.dumps(
        _canonical(model.model_dump(mode='python')),
        sort_keys=True,
        separators=(',', ':'),
    )


def _canonical(value):
    if isinstance(value, dict):
        return {k: _canonical(v) for k, v in value.items()}
    if isinstance(value, (set, frozenset)):
        return sorted((_canonical(v) for v in value), key=lambda v: json.dumps(v, sort_keys=True))
    if isinstance(value, (list, tuple)):
        return [_canonical(v) for v in value]
    return value


def write(session, body: SaveRequest, root: Path):
    with session._lock:
        session.require_no_object_round()
        if getattr(session, '_arc_combat', None) is not None:
            raise ValueError('Finish or retreat from this tactical battle before writing a manual save.')
        session._before_intent()
        if body.revision != session.state.revision:
            raise CampaignConflict('Expedition changed before saving.')
        prepare(session)
        if not hasattr(session, '_manual_origin'):
            raise ValueError('This encounter began before manual saves were available. Finish it before saving.')
        from campaign_arcs import read_authoritative_region
        region = read_authoritative_region(session, allow_legacy_fallback=True, include_provenance=True)
        if region is not None:
            region = validate_regional_snapshot(region)
            if region.campaign_id != session.instance_id:
                raise CampaignConflict('Regional snapshot campaign_id must match campaign record id.')
            if region.revision != session.state.revision:
                raise CampaignConflict('Regional snapshot revision must match campaign record revision.')
        if not session._manual_events:
            _validate_quiet_session_against_origin(session, session._manual_origin, region=region)
        view = session.view()
        current_fp = engine_fingerprint()
        rules_ver = COMBAT_RULES_VERSION if current_fp == combat_rules_fingerprint() else None
        digest_kind: ManualDigestKind = (
            DISTRICT_MECHANICAL_DIGEST_KIND if session._manual_events else 'legacy-view-v1'
        )
        summary = Summary(
            id=str(uuid4()),
            name=body.name,
            created_at=datetime.now(timezone.utc).isoformat(),
            party_name=session.saved_record().party_name,
            location=session.texts[session.locations[session.state.location].name.text_id].text,
            mode=view.mode,
            can_load=True,
            can_load_precombat=False,
            rules_version=rules_ver,
        )
        save = ManualSave(
            format_version=CURRENT_MANUAL_SAVE_FORMAT,
            summary=summary,
            origin=session._manual_origin,
            events=session._manual_events,
            regional_snapshot=region,
            digest=digest(session, regional=region, digest_kind=digest_kind),
            digest_kind=digest_kind,
            engine_fingerprint=current_fp,
            rules_version=rules_ver,
        )
        validated_save = _validate_manual_save_json(save.model_dump_json())
        if not validated_save.events:
            _validate_quiet_session_against_origin(
                session,
                validated_save.origin,
                region=validated_save.regional_snapshot,
            )
            expected_origin_digest = _exploration_origin_digest(
                validated_save.origin,
                validated_save.version,
                regional=validated_save.regional_snapshot,
            )
            if validated_save.digest != expected_origin_digest:
                raise RecordUnavailable(
                    'Quiet manual save digest disagrees with save origin; records were preserved.'
                )
        ManualStore(root).create(validated_save)
        return summary


def load(save_id, root, campaign_store, dispatch):
    """Load the saved package pins through the existing standalone interface."""
    session, _ = load_branch(save_id, root, campaign_store, dispatch)
    return session


def _verify_manual_save_source(
    save_id: str,
    save: ManualSave,
    root_path: Path,
    *,
    dispatch=None,
) -> tuple[PlayerCampaignSession, CampaignRecord, RegionalSnapshot | None, RegionMigrationProvenance | None, str]:
    """Verify manual save engine fingerprint, replay events, digest, and regional consistency.

    Shared by `load_branch` and `export_to_legacy_v1_layout` so reverse export can never
    bypass digest verification, strip/alter embedded regional data, or weaken replay gates.
    """
    if save.events and save.engine_fingerprint != engine_fingerprint():
        raise ValueError(
            'This combat or pending-decision save needs the engine version that created it. '
            'The original save was preserved.'
        )
    if save.events and dispatch is None:
        raise RecordUnavailable(
            'campaign_manual_saves.sqlite3: event-bearing save requires dispatch to verify replay integrity; '
            'records were preserved.'
        )
    from session_runtime import current_runtime
    current_runtime()
    ir, catalog, bindings, _ = package()
    import campaign_packages
    session = PlayerCampaignSession.resume(
        ReplayStore(save.origin),
        save.origin.id,
        ir,
        catalog=catalog,
        bindings=bindings,
        districts=campaign_packages.readable_districts(),
    )
    for event in save.events:
        with identities(event.identities):
            dispatch(session, event.request)
    embedded_region = save.regional_snapshot
    matched_c2_shape = 'feature_latch'
    matches = (
        digest(session, save.version, regional=embedded_region, digest_kind=save.digest_kind)
        == save.digest
    )
    # Earlier lineages omit C2-only fields. Only exact migration defaults
    # may be omitted, and only for historical quiet saves.
    if not matches and save.version < 10 and not save.events and embedded_region is None:
        # Wave A already had the weapon-hit latch and predated area metadata.
        historical_shapes = ('full', 'wave_a', 'before_c2') if save.version == 8 else ('before_c2',)
        for shape in historical_shapes:
            if digest(session, save.version, c2_shape=shape) == save.digest:
                matches = True
                matched_c2_shape = shape
                break
    # Earlier regional snapshot shapes omit optional arcs added later (v2: since 1a178fd
    # with ostrobard and without dragon_mountain; v1: before 1a178fd without either).
    # Accept an older shape only for quiet saves where every omitted arc is strictly empty.
    if not matches and not save.events and embedded_region is not None:
        for region_shape in embedded_region.historical_digest_shapes():
            if digest(session, save.version, regional=embedded_region, region_shape=region_shape) == save.digest:
                matches = True
                break
    if not matches:
        raise ValueError('This save does not match the current engine. The original save was preserved.')

    # Resolve regional state BEFORE forking or exporting:
    # - Format v2 is self-contained and never reads legacy campaign_arcs.sqlite3.
    # - Format v1 reads legacy campaign_arcs.sqlite3 strictly READ-ONLY, validates
    #   inner arc JSON and record consistency, and fails closed on damage/mismatch.
    record_before_fork = session.saved_record()
    resolved_region: RegionalSnapshot | None = None
    branch_provenance: RegionMigrationProvenance | None = None
    if save.format_version == CURRENT_MANUAL_SAVE_FORMAT:
        if embedded_region is not None:
            validated_embedded = validate_regional_snapshot(embedded_region)
            if validated_embedded.campaign_id != record_before_fork.id:
                raise RecordUnavailable(
                    'campaign_manual_saves.sqlite3: embedded regional campaign_id disagrees with save origin; records were preserved.'
                )
            if validated_embedded.revision != record_before_fork.revision:
                raise RecordUnavailable(
                    'campaign_manual_saves.sqlite3: embedded regional revision disagrees with replayed state; records were preserved.'
                )
            if not save.events:
                validate_legacy_sidecar_consistency(record_before_fork, validated_embedded)
            resolved_region = validated_embedded
            branch_provenance = RegionMigrationProvenance(
                source='manual_save_branch',
                source_owner_id=save_id,
                source_file='campaign_manual_saves.sqlite3',
                imported_at_revision=record_before_fork.revision,
            )
    else:
        legacy_region = read_legacy_arc_sidecar_snapshot(
            root_path,
            save_id,
            campaign_id=record_before_fork.id,
            revision=record_before_fork.revision,
            source='manual_save_branch',
        )
        if legacy_region is not None:
            validate_legacy_sidecar_consistency(record_before_fork, legacy_region)
            resolved_region = legacy_region
            branch_provenance = legacy_region.provenance

    return session, record_before_fork, resolved_region, branch_provenance, matched_c2_shape


def _verify_manual_save_precombat_origin(
    save_id: str,
    save: ManualSave,
    root_path: Path,
) -> tuple[PlayerCampaignSession, CampaignRecord, RegionalSnapshot | None, RegionMigrationProvenance | None]:
    """Validate and reconstruct the quiet pre-fight origin of an event-bearing manual save."""
    if not save.events:
        raise ValueError('This save is not a mid-fight or pending-decision save.')
    origin = save.origin
    if origin.interrupted_combat or origin.snapshot.state.mode != 'explore':
        raise ValueError(
            'This save has no quiet before-combat origin available. The original save was preserved.'
        )
    from session_runtime import current_runtime
    current_runtime()
    ir, catalog, bindings, _ = package()
    import campaign_packages
    session = PlayerCampaignSession.resume(
        ReplayStore(origin),
        origin.id,
        ir,
        catalog=catalog,
        bindings=bindings,
        districts=campaign_packages.readable_districts(),
    )
    record_before_fork = session.saved_record()
    resolved_region: RegionalSnapshot | None = None
    branch_provenance: RegionMigrationProvenance | None = None
    if save.format_version == CURRENT_MANUAL_SAVE_FORMAT:
        if save.regional_snapshot is not None:
            validated_embedded = validate_regional_snapshot(save.regional_snapshot)
            if validated_embedded.campaign_id != record_before_fork.id:
                raise RecordUnavailable(
                    'campaign_manual_saves.sqlite3: embedded regional campaign_id disagrees with save origin; records were preserved.'
                )
            if validated_embedded.active_arc != 'none':
                raise ValueError(
                    'This save cannot fall back before combat while a regional arc is active. '
                    'The original save was preserved.'
                )
            aligned = validated_embedded.with_revision(record_before_fork.revision)
            validate_legacy_sidecar_consistency(record_before_fork, aligned)
            validate_owner_region_ledger_completeness(record_before_fork, aligned)
            resolved_region = aligned
            branch_provenance = RegionMigrationProvenance(
                source='manual_save_branch',
                source_owner_id=save_id,
                source_file='campaign_manual_saves.sqlite3',
                imported_at_revision=record_before_fork.revision,
            )
    else:
        legacy_region = read_legacy_arc_sidecar_snapshot(
            root_path,
            save_id,
            campaign_id=record_before_fork.id,
            revision=record_before_fork.revision,
            source='manual_save_branch',
        )
        if legacy_region is not None:
            if legacy_region.active_arc != 'none':
                raise ValueError(
                    'This save cannot fall back before combat while a regional arc is active. '
                    'The original save was preserved.'
                )
            validate_legacy_sidecar_consistency(record_before_fork, legacy_region)
            validate_owner_region_ledger_completeness(record_before_fork, legacy_region)
            resolved_region = legacy_region
            branch_provenance = legacy_region.provenance
    return session, record_before_fork, resolved_region, branch_provenance


def load_branch(
    save_id,
    root,
    campaign_store,
    dispatch,
    *,
    join_registered=None,
    recovery: Literal['default', 'precombat'] = 'default',
):
    """Prepare one complete outgoing branch and its view before publishing."""
    root_path = Path(root)
    save = ManualStore(root_path).get(save_id)
    branch_notice: str | None = None
    if recovery == 'precombat':
        session, record_before_fork, resolved_region, branch_provenance = (
            _verify_manual_save_precombat_origin(save_id, save, root_path)
        )
        branch_events: list[Event] = []
        branch_notice = 'Loaded from before this fight. The original save was preserved.'
    else:
        session, record_before_fork, resolved_region, branch_provenance, _ = _verify_manual_save_source(
            save_id,
            save,
            root_path,
            dispatch=dispatch,
        )
        branch_events = save.events
    ir, catalog, bindings, _ = package()
    import campaign_packages

    # Fork only after validation. No current expedition or named save is rewound.
    new_id, party_id = str(uuid4()), str(uuid4())
    record = record_before_fork
    origin = (
        record.model_copy(deep=True)
        if recovery == 'precombat' or not branch_events
        else save.origin.model_copy(deep=True)
    )
    for row in (record, origin):
        row.id, row.party_id = new_id, party_id
        row.snapshot.state.instance_id = new_id
        if row.precombat:
            row.precombat.state.instance_id = new_id
    session._work.state.instance_id = new_id
    if session._work.checkpoint:
        session._work.checkpoint[0].instance_id = new_id
    session._manual_origin, session._manual_events = origin, branch_events

    rebound_region: RegionalSnapshot | None = None
    if resolved_region is not None:
        rebound_region = resolved_region.rebind(
            campaign_id=new_id,
            revision=record.revision,
            provenance=branch_provenance,
        )

    staged = ReplayStore(record, region=rebound_region)
    session._store, session._record = staged, record
    if session._work.game:
        session._work.game._playback_epoch = str(uuid4())
    if join_registered is not None and session.state.mode == 'explore' and session._pending_check is None:
        # Validate upgrades, joins and projections on the unpublished branch.
        # A failed operation must never leave a selectable half-loaded branch.
        upgraded = join_registered(new_id, campaign_store=staged)
        migrated = staged.get(new_id)
        if migrated.packages != record.packages:
            session = PlayerCampaignSession.resume(staged, new_id, ir, catalog=catalog,
                bindings=bindings, districts=campaign_packages.readable_districts())
            session.announce(campaign_packages.upgrade_notes(upgraded, session.state))
            prepare(session)
            record = migrated
            rebound_region = staged.get_region(new_id)

    if rebound_region is not None and rebound_region.revision != record.revision:
        rebound_region = rebound_region.with_revision(record.revision)

    # Validate outgoing CampaignView on a disposable probe and publish campaign + region
    # in ONE single atomic SQLite transaction (zero writes to campaign_arcs.sqlite3).
    from campaign_player import publish_campaign_branch
    session, result = publish_campaign_branch(
        session,
        campaign_store,
        record,
        rebound_region,
        notice=branch_notice,
    )
    return session, result


class LegacyLayoutExportResult(m.Strict):
    """Audit report returned by `export_to_legacy_v1_layout` full rollback exporter."""

    source_root: str
    target_root: str
    campaigns: LegacyCampaignExportResult | None = None
    manual_save_ids: list[str]
    exported_manual_arc_ids: list[str]
    manual_saves_sha256: str | None = None
    arcs_sha256: str | None = None


def export_to_legacy_v1_layout(
    source_root: Path,
    target_root: Path,
    *,
    dispatch=None,
) -> LegacyLayoutExportResult:
    """Verified rollback exporter: convert post-cutover v2 saves back to Schema-13 v1 + sidecar.

    Exports `campaigns.sqlite3` (v2 -> v1 + `campaign_arcs.sqlite3`) and
    `campaign_manual_saves.sqlite3` (format v2 -> legacy 6-key format v1 +
    `campaign_arcs.sqlite3` rows) into a fresh `target_root`. Never modifies
    `source_root` and fails closed before writing on any damaged or non-downgradable row.
    """
    src = Path(source_root).resolve()
    dst = Path(target_root).resolve()
    if src == dst:
        raise ValueError('reverse_export_requires_distinct_target_root')
    if dst.exists():
        raise FileExistsError('reverse_export_target_must_not_exist')

    # 1. Strictly validate EVERY campaign and manual save in source_root read-only BEFORE
    #    converting, recomputing digests, or creating any staging directory.
    src_campaigns_db = src / 'campaigns.sqlite3'
    staged_campaign_inputs: tuple[list[tuple[CampaignRecord, RegionalSnapshot | None]], list[tuple[str, str]]] | None = None
    if src_campaigns_db.exists():
        staged_campaign_inputs = _prepare_campaigns_legacy_v1_export(src)

    src_manual_db = src / 'campaign_manual_saves.sqlite3'
    exported_manual_rows: list[tuple[str, str]] = []
    exported_manual_arcs: list[tuple[str, str]] = []
    verified_expectations: list[
        tuple[str, ManualSave, CampaignRecord, RegionalSnapshot | None, str, tuple, str]
    ] = []
    if src_manual_db.exists():
        manual_store = ManualStore.open_readonly(src)
        for save_id, raw_payload, save in manual_store.read_export_rows():
            try:
                src_session, src_record, src_region, _, matched_c2_shape = _verify_manual_save_source(
                    save_id,
                    save,
                    src,
                    dispatch=dispatch,
                )
            except RecordUnavailable:
                raise
            except ValueError as exc:
                raise RecordUnavailable(f'campaign_manual_saves.sqlite3: {exc}') from exc

            src_rng_state = src_session.rng_state()
            legacy_no_region_digest = digest(
                src_session,
                save.version,
                c2_shape=matched_c2_shape,
                regional=None,
                digest_kind='legacy-view-v1',
            )
            if src_region is not None:
                # Confirm lossless baseline-19d20985 representation BEFORE writing any output.
                baseline_arc_json = src_region.to_baseline_v1_stored_arc_json()
                exported_manual_arcs.append((save_id, baseline_arc_json))

            if save.format_version == LEGACY_MANUAL_SAVE_FORMAT:
                exported_manual_rows.append((save_id, raw_payload))
            else:
                legacy_digest = (
                    save.digest
                    if save.regional_snapshot is None and save.digest_kind == 'legacy-view-v1'
                    else legacy_no_region_digest
                )
                dumped = save.model_dump(mode='json')
                legacy_summary = {
                    k: dumped['summary'][k]
                    for k in ('id', 'name', 'created_at', 'party_name', 'location', 'mode', 'unavailable_reason')
                }
                legacy_payload = {
                    'version': dumped['version'],
                    'summary': legacy_summary,
                    'origin': dumped['origin'],
                    'events': dumped['events'],
                    'digest': legacy_digest,
                    'engine_fingerprint': dumped['engine_fingerprint'],
                }
                # Strictly confirm legacy 6-key payload validates under format v1.
                legacy_json = json.dumps(legacy_payload, allow_nan=False)
                _validate_manual_save_json(legacy_json)
                exported_manual_rows.append((save_id, legacy_json))

            verified_expectations.append(
                (save_id, save, src_record, src_region, legacy_no_region_digest, src_rng_state, matched_c2_shape)
            )

    # 2. Build and fully verify ALL target outputs inside a sibling staging directory on the
    #    same filesystem as target_root, then publish in ONE atomic directory rename (`os.rename`).
    dst.parent.mkdir(parents=True, exist_ok=True)
    staging_root = Path(tempfile.mkdtemp(prefix=f'.{dst.name}.export_staging_', dir=dst.parent))
    try:
        exported_campaign_ids: list[str] = []
        exported_campaign_arcs: list[str] = []
        exported_campaign_version: int | None = None
        if staged_campaign_inputs is not None:
            pairs, arc_rows = staged_campaign_inputs
            exported_campaign_arcs, exported_campaign_version = _write_and_verify_staged_campaigns_v1(
                staging_root,
                pairs,
                arc_rows,
            )
            exported_campaign_ids = [rec.id for rec, _ in pairs]

        staged_manual_db = staging_root / 'campaign_manual_saves.sqlite3'
        staged_arcs_db = staging_root / LEGACY_ARC_SIDECAR_FILENAME
        if exported_manual_rows:
            with closing(sqlite3.connect(staged_manual_db, isolation_level=None)) as mdb:
                mdb.execute('BEGIN IMMEDIATE')
                try:
                    mdb.execute('CREATE TABLE saves (id TEXT PRIMARY KEY, payload TEXT NOT NULL)')
                    for save_id, payload_json in exported_manual_rows:
                        mdb.execute('INSERT INTO saves (id, payload) VALUES (?, ?)', (save_id, payload_json))
                    mdb.commit()
                except Exception:
                    if mdb.in_transaction:
                        mdb.rollback()
                    raise
        if exported_manual_arcs:
            with closing(sqlite3.connect(staged_arcs_db, isolation_level=None)) as adb:
                adb.execute('BEGIN IMMEDIATE')
                try:
                    adb.execute('CREATE TABLE IF NOT EXISTS arc_states (owner_id TEXT PRIMARY KEY, payload TEXT NOT NULL)')
                    for owner_id, arc_json in exported_manual_arcs:
                        adb.execute(
                            'INSERT INTO arc_states (owner_id, payload) VALUES (?, ?)',
                            (owner_id, arc_json),
                        )
                    adb.commit()
                except Exception:
                    if adb.in_transaction:
                        adb.rollback()
                    raise

        # 3. Full post-export verification on staging_root: format v1, digest, replay,
        #    regional sidecar equivalence, and exact state/RNG equivalence.
        if verified_expectations:
            verify_store = ManualStore.open_readonly(staging_root)
            for (
                save_id,
                orig_save,
                orig_rec,
                orig_reg,
                expected_no_region_digest,
                expected_rng_state,
                matched_c2_shape,
            ) in verified_expectations:
                loaded = verify_store.get(save_id)
                if (
                    loaded.format_version != LEGACY_MANUAL_SAVE_FORMAT
                    or loaded.regional_snapshot is not None
                    or loaded.version != orig_save.version
                    or loaded.engine_fingerprint != orig_save.engine_fingerprint
                ):
                    raise RecordUnavailable(
                        'reverse_export_verification_failed: exported manual save is not valid legacy v1'
                    )
                try:
                    exp_session, exp_rec, exp_reg, _, _ = _verify_manual_save_source(
                        save_id,
                        loaded,
                        staging_root,
                        dispatch=dispatch,
                    )
                except RecordUnavailable:
                    raise
                except ValueError as exc:
                    raise RecordUnavailable(
                        f'reverse_export_verification_failed: exported manual save failed integrity check ({exc})'
                    ) from exc
                exp_digest = digest(
                    exp_session,
                    loaded.version,
                    c2_shape=matched_c2_shape,
                    regional=None,
                    digest_kind='legacy-view-v1',
                )
                if (
                    exp_rec != orig_rec
                    or exp_session.rng_state() != expected_rng_state
                    or exp_digest != expected_no_region_digest
                ):
                    raise RecordUnavailable(
                        'reverse_export_verification_failed: exported manual save state differs from source'
                    )
                if orig_reg is None:
                    if exp_reg is not None:
                        raise RecordUnavailable(
                            'reverse_export_verification_failed: unexpected regional sidecar exported for manual save'
                        )
                elif (
                    exp_reg is None
                    or exp_reg.to_baseline_v1_stored_arc_dict() != orig_reg.to_baseline_v1_stored_arc_dict()
                    or exp_reg.to_stored_arc_dict() != orig_reg.to_stored_arc_dict()
                ):
                    raise RecordUnavailable(
                        'reverse_export_verification_failed: exported manual save regional sidecar differs from source'
                    )

        # 4. Publish the complete verified layout atomically in ONE directory rename.
        os.rename(staging_root, dst)

        dst_campaigns_db = dst / 'campaigns.sqlite3'
        dst_manual_db = dst / 'campaign_manual_saves.sqlite3'
        dst_arcs_db = dst / LEGACY_ARC_SIDECAR_FILENAME
        published_arcs_sha = (
            hashlib.sha256(dst_arcs_db.read_bytes()).hexdigest() if dst_arcs_db.is_file() else None
        )
        final_campaigns = (
            LegacyCampaignExportResult(
                source_root=str(src),
                target_root=str(dst),
                campaign_ids=exported_campaign_ids,
                exported_arc_owner_ids=exported_campaign_arcs,
                target_db_user_version=exported_campaign_version,
                campaigns_sha256=hashlib.sha256(dst_campaigns_db.read_bytes()).hexdigest(),
                arcs_sha256=published_arcs_sha,
            )
            if staged_campaign_inputs is not None and exported_campaign_version is not None
            else None
        )
        return LegacyLayoutExportResult(
            source_root=str(src),
            target_root=str(dst),
            campaigns=final_campaigns,
            manual_save_ids=[save_id for save_id, _ in exported_manual_rows],
            exported_manual_arc_ids=[owner_id for owner_id, _ in exported_manual_arcs],
            manual_saves_sha256=(
                hashlib.sha256(dst_manual_db.read_bytes()).hexdigest() if dst_manual_db.is_file() else None
            ),
            arcs_sha256=published_arcs_sha,
        )
    finally:
        if staging_root.exists():
            shutil.rmtree(staging_root, ignore_errors=True)
