"""Versioned campaign checkpoint contract, separate from candidate and legacy saves.

The current snapshot owns one portable party. Precombat is a historical recovery
point, never a second live owner. SRD-derived resources retain repository NOTICE.
"""
from __future__ import annotations

from collections import OrderedDict
import hashlib
import json
import random
from copy import deepcopy
from threading import RLock
from typing import Annotated, Literal
from uuid import UUID

from pydantic import Field, field_validator, model_validator, ValidationInfo

from adventure import candidate as c
from adventure import district_state as d
from adventure.road_memory import RoadMemory

Nat = Annotated[int, Field(strict=True, ge=0)]


class RandomState(d.Model):
    version: Literal[3] = 3
    words: list[Annotated[int, Field(strict=True, ge=0, le=2**32 - 1)]] = Field(min_length=625, max_length=625)
    gaussian: float | None = None

    @field_validator('version', mode='before')
    @classmethod
    def integer_version(cls, value):
        if type(value) is not int:
            raise ValueError('invalid_random_version')
        return value

    @model_validator(mode='after')
    def valid_state(self):
        if type(self.version) is not int or self.words[-1] > 624:
            raise ValueError('invalid_random_state')
        if self.gaussian is not None:
            import math
            if not math.isfinite(self.gaussian):
                raise ValueError('invalid_random_cache')
        random.Random().setstate(self.as_tuple())
        return self

    def as_tuple(self):
        return self.version, tuple(self.words), self.gaussian

    @classmethod
    def capture(cls, state):
        return cls(version=state[0], words=list(state[1]), gaussian=state[2])


class Snapshot(d.Model):
    state: d.State
    rng: RandomState

    @model_validator(mode='before')
    @classmethod
    def complete_snapshot(cls, value, info: ValidationInfo):
        # A missing ledger/resource field is damage, not permission to refill
        # defaults. Version one writes complete snapshots; migration is explicit.
        if info.context and info.context.get('_verified_complete_json'):
            return value
        if isinstance(value, dict) and isinstance(value.get('state'), dict):
            state = value['state']
            from game_botanical_scene_elapsed import validate_complete_area_origin_shape
            validate_complete_area_origin_shape(state,json_mode=info.mode=='json')
            def complete(data, normalized):
                t = type(normalized)
                if t is dict:
                    if type(data) is not dict or data.keys() != normalized.keys():
                        if not isinstance(data, dict) or data.keys() != normalized.keys():
                            raise ValueError('incomplete_campaign_snapshot')
                    for key in normalized:
                        complete(data[key], normalized[key])
                elif t is list:
                    if type(data) is not list or len(data) != len(normalized):
                        if not isinstance(data, list) or len(data) != len(normalized):
                            raise ValueError('incomplete_campaign_snapshot')
                    for original, parsed in zip(data, normalized):
                        complete(original, parsed)
                elif isinstance(normalized, dict):
                    if not isinstance(data, dict) or data.keys() != normalized.keys():
                        raise ValueError('incomplete_campaign_snapshot')
                    for key in normalized:
                        complete(data[key], normalized[key])
                elif isinstance(normalized, list):
                    if not isinstance(data, list) or len(data) != len(normalized):
                        raise ValueError('incomplete_campaign_snapshot')
                    for original, parsed in zip(data, normalized):
                        complete(original, parsed)
            # Recurse into caches, statuses, item stacks and every nested model:
            # e.g. a missing collected flag must never default to fresh loot.
            parsed = (d.State.model_validate_json(json.dumps(state,allow_nan=False))
                      if info.mode == 'json' else d.State.model_validate(state))
            complete(state, parsed.model_dump(mode='json'))
            if isinstance(value.get('rng'), dict):
                complete(value['rng'], RandomState.model_validate(value['rng']).model_dump(mode='json'))
        return value


RECORD_V1_TO_V2 = 'record-v1-to-v2'
RECORD_V2_TO_V3 = 'record-v2-to-v3'
RECORD_V3_TO_V4 = 'record-v3-to-v4'
RECORD_V4_TO_V5 = 'record-v4-to-v5'
RECORD_V5_TO_V6 = 'record-v5-to-v6'
RECORD_V6_TO_V7 = 'record-v6-to-v7'
RECORD_V7_TO_V8 = 'record-v7-to-v8'
RECORD_V8_TO_V9 = 'record-v8-to-v9'
RECORD_V9_TO_V10 = 'record-v9-to-v10'
RECORD_V10_TO_V11 = 'record-v10-to-v11'
RECORD_V11_TO_V12 = 'record-v11-to-v12'
RECORD_V12_TO_V13 = 'record-v12-to-v13'
RECORD_V13_TO_V14 = 'record-v13-to-v14'
RECORD_V14_TO_V15 = 'record-v14-to-v15'
CURRENT_SCHEMA = 15
SCHEMA6_STATE_DEFAULTS = {
    'authored_spans': {}, 'authored_objects': {},
    'monster_webs': {}, 'web_aftermath_positions': {},
}


def schema13_state_defaults() -> dict:
    """Empty Schema-13 K1/K3 ledger defaults for lossless v12 -> v13 migration."""
    from adventure.k1_factions import FactionLedgerState
    from adventure.k3_travel import TravelLedgerState
    return {
        'k1_factions': FactionLedgerState().model_dump(mode='json'),
        'k3_travel': TravelLedgerState().model_dump(mode='json'),
    }


SCHEMA13_STATE_DEFAULTS = schema13_state_defaults()
SCHEMA15_STATE_DEFAULTS = {'merchants': {}, 'next_acquired_seq': 1}


def join_migration(package_id: str, version: int) -> str:
    return f'join-district-v1:{package_id}@{version}'


def upgrade_migration(package_id: str, source: int, target: int) -> str:
    """BM17: an existing district pin moves to a later version of that package."""
    return f'upgrade-district-v1:{package_id}@{source}->{target}'


def _states(data):
    for key in ('snapshot', 'precombat'):
        snapshot = data.get(key)
        if isinstance(snapshot, dict) and isinstance(snapshot.get('state'), dict):
            yield key, snapshot


def _v1_to_v2(value):
    """Schema 1 pinned one package through flat package_* fields and had no
    campaign facts. Move that pin, unchanged, to packages[0]."""
    if any(key in value for key in ('packages', 'migrations')):
        raise ValueError('invalid_v1_campaign_record')
    data = dict(value)
    try:
        pin = dict(id=data.pop('package_id'), version=data.pop('package_version'),
                   fingerprint=data.pop('package_fingerprint'))
    except KeyError as exc:
        raise ValueError('incomplete_v1_campaign_record') from exc
    for key, snapshot in _states(data):
        state = dict(snapshot['state'])
        if 'campaign_facts' in state:
            raise ValueError('invalid_v1_campaign_state')
        state['campaign_facts'] = []
        data[key] = {**snapshot, 'state': state}
    return {**data, 'schema_version': 2, 'packages': [pin], 'migrations': [RECORD_V1_TO_V2]}


def _v2_to_v3(value):
    """Schema 3 (BM12) adds v2 trap/container state and item quality."""
    data = dict(value)
    for key, snapshot in _states(data):
        state = dict(snapshot['state'])
        if 'traps' in state or 'containers' in state:
            raise ValueError('invalid_v2_campaign_state')
        state['traps'], state['containers'] = {}, {}
        party = state.get('party')
        if isinstance(party, dict) and isinstance(party.get('records'), dict):
            records = {}
            for hero, record in party['records'].items():
                if isinstance(record, dict) and isinstance(record.get('carried'), list):
                    stacks = []
                    for stack in record['carried']:
                        if isinstance(stack, dict):
                            if 'quality' in stack:
                                raise ValueError('invalid_v2_item_stack')
                            stack = {**stack, 'quality': None}
                        stacks.append(stack)
                    record = {**record, 'carried': stacks}
                records[hero] = record
            state['party'] = {**party, 'records': records}
        data[key] = {**snapshot, 'state': state}
    migrations = data.get('migrations')
    if not isinstance(migrations, list):
        raise ValueError('invalid_v2_campaign_record')
    return {**data, 'schema_version': 3, 'migrations': [*migrations, RECORD_V2_TO_V3]}


def _v3_to_v4(value):
    """Schema 4 (BM20) adds each hero's Hit Point maximum reduction to the
    portable record and durable unit. Nothing lowered a maximum before BM20, so
    the migrated value is 0 (srd/drain.py)."""
    data = dict(value)
    for key, snapshot in _states(data):
        state = dict(snapshot['state'])
        party = state.get('party')
        if isinstance(party, dict):
            party = dict(party)
            for table in ('records', 'units'):
                rows = party.get(table)
                if not isinstance(rows, dict):
                    continue
                migrated = {}
                for hero, row in rows.items():
                    if isinstance(row, dict):
                        if 'hp_max_reduction' in row:
                            raise ValueError('invalid_v3_campaign_state')
                        row = {**row, 'hp_max_reduction': 0}
                    migrated[hero] = row
                party[table] = migrated
            state['party'] = party
        data[key] = {**snapshot, 'state': state}
    migrations = data.get('migrations')
    if not isinstance(migrations, list):
        raise ValueError('invalid_v3_campaign_record')
    return {**data, 'schema_version': 4, 'migrations': [*migrations, RECORD_V3_TO_V4]}


def _v4_to_v5(value):
    """BM26a closed L5 durable keys; legacy death time remains unknown.

    Both current and precombat snapshots gain the exact reviewed additions.
    Existing dropped_weapon obligations and every spent resource remain intact.
    """
    from models import SCHEMA5_UNIT_DEFAULTS
    data = dict(value)
    for key, snapshot in _states(data):
        state = dict(snapshot['state'])
        party = state.get('party')
        if isinstance(party, dict) and isinstance(party.get('units'), dict):
            units = {}
            for hero, row in party['units'].items():
                if isinstance(row, dict):
                    if SCHEMA5_UNIT_DEFAULTS.keys() & row.keys():
                        raise ValueError('invalid_v4_campaign_state')
                    row = {**row, **deepcopy(SCHEMA5_UNIT_DEFAULTS)}
                units[hero] = row
            state['party'] = {**party, 'units': units}
        data[key] = {**snapshot, 'state': state}
    migrations = data.get('migrations')
    if not isinstance(migrations, list):
        raise ValueError('invalid_v4_campaign_record')
    return {**data, 'schema_version': 5, 'migrations': [*migrations, RECORD_V4_TO_V5]}


def migrate_record_payload(value):
    """Explicit, versioned upgrades of a stored record payload to the current schema.

    Each step adds exactly the fields its schema introduced; a payload that
    already contains a later field is damage. Any other missing field still
    fails the complete-snapshot check: no default is invented for damaged data.
    """
    if not isinstance(value, dict) or type(value.get('schema_version')) is not int:
        return value
    if value['schema_version'] == 1:
        value = _v1_to_v2(value)
    if value['schema_version'] == 2:
        value = _v2_to_v3(value)
    if value['schema_version'] == 3:
        value = _v3_to_v4(value)
    if value['schema_version'] == 4:
        value = _v4_to_v5(value)
    if value['schema_version'] == 5:
        value = _v5_to_v6(value)
    if value['schema_version'] == 6:
        value = _v6_to_v7(value)
    if value['schema_version'] == 7:
        value = _v7_to_v8(value)
    if value['schema_version'] == 8:
        value = _v8_to_v9(value)
    if value['schema_version'] == 9:
        value = _v9_to_v10(value)
    if value['schema_version'] == 10:
        value = _v10_to_v11(value)
    if value['schema_version'] == 11:
        value = _v11_to_v12(value)
    if value['schema_version'] == 12:
        value = _v12_to_v13(value)
    if value['schema_version'] == 13:
        value = _v13_to_v14(value)
    if value['schema_version'] == 14:
        value = _v14_to_v15(value)
    return value



def _v8_to_v9(value):
    """One explicit successor: absent Burning and area origin remain unknown.

    Existing non-null records are preserved and strictly parsed afterwards.
    No geometry, body, source, resource, timer or visited authority is inferred.
    Complete current/precombat Units, native living/dead rows and represented
    form backups receive only the missing additive area-origin field.
    """
    from game_botanical_scene_elapsed import propose_legacy_area_origin_migration
    data = propose_legacy_area_origin_migration(value)
    for _, snapshot in _states(data):
        objects = snapshot['state'].get('authored_objects')
        if type(objects) is not dict:
            raise ValueError('invalid_v8_campaign_object_table')
        for record in objects.values():
            if type(record) is not dict or set(record) not in ({'hp'},{'hp','burning'}):
                raise ValueError('invalid_v8_campaign_object_record')
            if 'burning' not in record:
                record['burning'] = None
    migrations = data.get('migrations')
    if type(migrations) is not list:
        raise ValueError('invalid_v8_campaign_record')
    return {**data,'schema_version':9,'migrations':[*migrations,RECORD_V8_TO_V9]}


def _v9_to_v10(value):
    """Add the empty C2 area metadata and unspent weapon-hit latch."""
    from game_botanical_scene_elapsed import _serialized_area_rows, _serialized_unit_rows

    data = deepcopy(value)
    for _, snapshot in _states(data):
        state = snapshot['state']
        for unit in _serialized_unit_rows(state):
            uses = unit.get('feature_uses')
            if type(uses) is not dict:
                raise ValueError('invalid_legacy_weapon_hit_custody')
            unit.setdefault('last_weapon_hit_critical', bool(uses.get('last_weapon_hit_critical', 0)))
        for area in _serialized_area_rows(state):
            area.setdefault('meta', {})  # C2's schema 8 already wrote this field.
    migrations = data.get('migrations')
    if type(migrations) is not list:
        raise ValueError('invalid_v9_campaign_record')
    return {**data, 'schema_version': 10, 'migrations': [*migrations, RECORD_V9_TO_V10]}


def _v10_to_v11(value):
    """Move the C2 weapon critical latch into W4's existing usage ledger."""
    from game_botanical_scene_elapsed import _serialized_unit_rows

    data = deepcopy(value)
    key = 'last_weapon_hit_critical'
    for _, snapshot in _states(data):
        for unit in _serialized_unit_rows(snapshot['state']):
            critical = unit.pop(key, None)
            uses = unit.get('feature_uses')
            if type(critical) is not bool or type(uses) is not dict:
                raise ValueError('invalid_legacy_weapon_hit_custody')
            if key in uses and (type(uses[key]) is not int or uses[key] != int(critical)):
                raise ValueError('conflicting_legacy_weapon_hit_custody')
            if critical:
                uses[key] = 1
            else:
                uses.pop(key, None)
    migrations = data.get('migrations')
    if type(migrations) is not list:
        raise ValueError('invalid_v10_campaign_record')
    return {**data, 'schema_version': 11, 'migrations': [*migrations, RECORD_V10_TO_V11]}


def _v11_to_v12(value):
    """Schema 12 adds L6–L12 spell slots (ranks 4–6), multi-level feat records,
    durable L6–L12 class choices, Lore Magical Discoveries, and Wild Shape known
    forms. Both current and precombat snapshots migrate atomically."""
    from game_botanical_scene_elapsed import _serialized_unit_rows
    from models import SCHEMA12_RECORD_DEFAULTS, SCHEMA12_UNIT_DEFAULTS

    data = deepcopy(value)
    for _, snapshot in _states(data):
        state = snapshot['state']
        for unit in _serialized_unit_rows(state):
            if SCHEMA12_UNIT_DEFAULTS.keys() & unit.keys():
                raise ValueError('invalid_v11_campaign_state')
            unit.update(deepcopy(SCHEMA12_UNIT_DEFAULTS))
        # NativeSceneReceipt enforces complete Unit field sets including conditionally
        # excluded fields (wild_shape_forms); ordinary party rows stay byte-compatible
        # with exclude_if=None.
        receipts = state.get('native_scene_receipts')
        if isinstance(receipts, dict):
            for receipt in receipts.values():
                if isinstance(receipt, dict):
                    for bucket in ('units', 'dead_bodies'):
                        for row in receipt.get(bucket, ()):
                            if isinstance(row, dict):
                                row.setdefault('wild_shape_forms', None)
        party = state.get('party')
        if isinstance(party, dict) and isinstance(party.get('records'), dict):
            for record in party['records'].values():
                if isinstance(record, dict):
                    if SCHEMA12_RECORD_DEFAULTS.keys() & record.keys():
                        raise ValueError('invalid_v11_campaign_state')
                    record.update(deepcopy(SCHEMA12_RECORD_DEFAULTS))
    migrations = data.get('migrations')
    if type(migrations) is not list:
        raise ValueError('invalid_v11_campaign_record')
    return {**data, 'schema_version': 12, 'migrations': [*migrations, RECORD_V11_TO_V12]}


def _v12_to_v13(value):
    """Schema 13 adds K1 faction/knowledge/report ledger and K3 regional travel/clock/signal/camp ledger.

    Both current and precombat snapshots migrate atomically. Any Schema-12 save
    already holding `k1_factions` or `k3_travel` is rejected as damaged.
    """
    defaults = schema13_state_defaults()
    data = deepcopy(value)
    for _, snapshot in _states(data):
        state = snapshot['state']
        if defaults.keys() & state.keys():
            raise ValueError('invalid_v12_campaign_state')
        state.update(deepcopy(defaults))
    migrations = data.get('migrations')
    if type(migrations) is not list:
        raise ValueError('invalid_v12_campaign_record')
    return {**data, 'schema_version': 13, 'migrations': [*migrations, RECORD_V12_TO_V13]}


def _v13_to_v14(value):
    """Schema 14 adds L13–L20 Tier-4 spell slots (ranks 7–9) on serialized units.

    Both current and precombat snapshots migrate atomically. Any Schema-13 save
    already holding `spell_slots_7..9` fields is rejected as damaged.
    """
    from game_botanical_scene_elapsed import _serialized_unit_rows
    from models import SCHEMA14_UNIT_DEFAULTS

    data = deepcopy(value)
    for _, snapshot in _states(data):
        state = snapshot['state']
        for unit in _serialized_unit_rows(state):
            if SCHEMA14_UNIT_DEFAULTS.keys() & unit.keys():
                raise ValueError('invalid_v13_campaign_state')
            unit.update(deepcopy(SCHEMA14_UNIT_DEFAULTS))
    migrations = data.get('migrations')
    if type(migrations) is not list:
        raise ValueError('invalid_v13_campaign_record')
    return {**data, 'schema_version': 14, 'migrations': [*migrations, RECORD_V13_TO_V14]}


def _v14_to_v15(value):
    """Schema 15 adds merchant purses/buyback/stock, monotonic acquired_seq, and magic-item ItemStack fields.

    Both current and precombat snapshots migrate atomically. Any Schema-14 save
    already holding `merchants`, `next_acquired_seq`, or new Schema-15 ItemStack keys
    is rejected as damaged. Existing Schema-14 wand `charges` values are preserved.
    """
    from models import SCHEMA15_ITEM_STACK_DEFAULTS

    state_keys = set(SCHEMA15_STATE_DEFAULTS)
    new_stack_keys = set(SCHEMA15_ITEM_STACK_DEFAULTS) - {'charges'}
    data = deepcopy(value)
    for _, snapshot in _states(data):
        state = snapshot['state']
        if state_keys & state.keys():
            raise ValueError('invalid_v14_campaign_state')
        state.update(deepcopy(SCHEMA15_STATE_DEFAULTS))
        party = state.get('party')
        if isinstance(party, dict) and isinstance(party.get('records'), dict):
            for record in party['records'].values():
                if isinstance(record, dict) and isinstance(record.get('carried'), list):
                    for stack in record['carried']:
                        if isinstance(stack, dict):
                            if new_stack_keys & stack.keys():
                                raise ValueError('invalid_v14_campaign_state')
                            for key, default_val in SCHEMA15_ITEM_STACK_DEFAULTS.items():
                                stack.setdefault(key, deepcopy(default_val))
    migrations = data.get('migrations')
    if type(migrations) is not list:
        raise ValueError('invalid_v14_campaign_record')
    return {**data, 'schema_version': 15, 'migrations': [*migrations, RECORD_V14_TO_V15]}


def _v7_to_v8(value):
    """Two explicit empty scene tables; no visited authority is reconstructed.

    Source validation refuses already visited measured rooms lacking truthful
    rows. Those saves require a separate explicitly reviewed migration record.
    """
    data = dict(value)
    for key, snapshot in _states(data):
        state = dict(snapshot['state'])
        if {'scene_positions','native_scene_receipts'} & state.keys():
            raise ValueError('invalid_v7_campaign_state')
        data[key] = {**snapshot, 'state': {**state, 'scene_positions': {}, 'native_scene_receipts': {}}}
    migrations = data.get('migrations')
    if not isinstance(migrations, list):
        raise ValueError('invalid_v7_campaign_record')
    return {**data, 'schema_version': 8, 'migrations': [*migrations, RECORD_V7_TO_V8]}


def _v6_to_v7(value):
    data = dict(value)
    for key, snapshot in _states(data):
        state = dict(snapshot['state'])
        if 'native_corpse_stamps' in state:
            raise ValueError('invalid_v6_campaign_state')
        data[key] = {**snapshot, 'state': {**state, 'native_corpse_stamps': {}}}
    migrations = data.get('migrations')
    if not isinstance(migrations, list):
        raise ValueError('invalid_v6_campaign_record')
    return {**data, 'schema_version': 7, 'migrations': [*migrations, RECORD_V6_TO_V7]}


def _v5_to_v6(value):
    """Only the four closed botanical State tables, empty until an explicit join.

    Current and precombat snapshots migrate together. Future-field conflicts
    refuse; no party, resource, object, web or preparation is inferred on load.
    """
    data = dict(value)
    for key, snapshot in _states(data):
        state = dict(snapshot['state'])
        if SCHEMA6_STATE_DEFAULTS.keys() & state.keys():
            raise ValueError('invalid_v5_campaign_state')
        data[key] = {**snapshot, 'state': {**state, **deepcopy(SCHEMA6_STATE_DEFAULTS)}}
    migrations = data.get('migrations')
    if not isinstance(migrations, list):
        raise ValueError('invalid_v5_campaign_record')
    return {**data, 'schema_version': 6, 'migrations': [*migrations, RECORD_V5_TO_V6]}


class PackagePin(d.Model):
    """Exact package identity pinned by a campaign. Never rewritten, except that
    an explicit, recorded upgrade migration may replace a district pin with a
    later version of the same package (BM17)."""
    id: str = Field(pattern=r'^[a-z][a-z0-9_.-]*$')
    version: Annotated[int, Field(strict=True, ge=1)]
    fingerprint: str = Field(pattern=r'^[0-9a-f]{64}$')


class CampaignRecord(d.Model):
    """Schema 14: adds L13–L20 Tier-4 spell slots (ranks 7–9) on units.

    The ordered package pins retain their identities; packages[0] is the primary.

    Schema 1–13 payloads are upgraded explicitly before complete validation.
    Schema 5 closes the reviewed quartet L5 slots/rest/death/drop/flight keys.
    Schema 6 adds only the four reviewed typed botanical State tables.
    Schema 12 adds L6–L12 spell slots (4–6), multi-level feats, durable choices, and Wild Shape forms.
    Schema 13 adds K1 faction/knowledge/witness ledger and K3 regional travel/clock/signal/camp ledger.
    Schema 14 adds L13–L20 spell slots (ranks 7–9).
    Schema 15 adds merchant purses/buyback/stock and magic-item ItemStack fields (instance_id, identified, attuned, charges, acquired_round, acquired_seq).
    """
    schema_version: Literal[15] = 15
    format: Literal['district-campaign'] = 'district-campaign'
    id: str
    party_id: str
    party_name: str = ''
    campaign_id: str
    packages: list[PackagePin] = Field(min_length=1)
    migrations: list[str] = Field(default_factory=list)
    revision: Nat = 0
    snapshot: Snapshot
    precombat: Snapshot | None = None
    interrupted_combat: bool = False
    road_memory: RoadMemory | None = Field(default=None, exclude_if=lambda value: value is None)

    @model_validator(mode='before')
    @classmethod
    def upgrade(cls, value):
        return migrate_record_payload(value)

    @field_validator('schema_version', mode='before')
    @classmethod
    def version_is_integer(cls, value):
        if type(value) is not int:
            raise ValueError('invalid_campaign_version')
        return value

    @field_validator('id', 'party_id')
    @classmethod
    def durable_id(cls, value):
        if str(UUID(value)) != value:
            raise ValueError('invalid_campaign_identity')
        return value

    @property
    def package_id(self) -> str:
        return self.packages[0].id

    @property
    def package_version(self) -> int:
        return self.packages[0].version

    @property
    def package_fingerprint(self) -> str:
        return self.packages[0].fingerprint

    @model_validator(mode='after')
    def consistent_envelope(self):
        if len({pin.id for pin in self.packages}) != len(self.packages):
            raise ValueError('campaign_duplicate_package')
        if len(set(self.migrations)) != len(self.migrations):
            raise ValueError('campaign_duplicate_migration')
        current = self.snapshot.state
        if current.instance_id != self.id or current.package_id != self.package_id:
            raise ValueError('campaign_snapshot_identity')
        if current.mode == 'combat':
            raise ValueError('live_combat_not_serializable')
        if type(current.revision) is not int or not 0 <= current.revision <= self.revision:
            raise ValueError('campaign_snapshot_revision')
        if not self.interrupted_combat and current.revision != self.revision:
            raise ValueError('campaign_current_revision')
        if self.interrupted_combat and (current.mode != 'explore' or self.precombat != self.snapshot):
            raise ValueError('interrupted_combat_requires_checkpoint')
        if current.mode == 'defeated' and current.active_encounter is not None and self.precombat is None:
            raise ValueError('defeat_requires_checkpoint')
        if self.precombat:
            previous = self.precombat.state
            if (previous.instance_id != self.id or previous.package_id != self.package_id
                    or previous.mode != 'explore' or previous.active_encounter is not None
                    or previous.revision >= self.revision
                    or previous.party.records.keys() != current.party.records.keys()):
                raise ValueError('campaign_precombat_identity')
        return self


class SiteHistory(d.Model):
    """Read projection: references the campaign and party, contains no resource bag."""
    id: str
    source_key: str
    campaign_instance_id: str
    party_id: str
    active: bool
    known_locations: set[str]
    visited_locations: set[str]
    actors: dict[str, str]
    encounters: dict[str, str]
    sources: dict[str, d.Source]
    caches: dict[str, d.Cache]


_FP_CACHE_LOCK = RLock()
_FP_SEEN: OrderedDict[tuple[int, int, int], None] = OrderedDict()
_FP_SEEN_MAX = 256
_FP_CACHE: OrderedDict[tuple[int, int, int], tuple] = OrderedDict()
_FP_CACHE_MAX = 64


def fingerprint(ir, catalog, bindings) -> str:
    key = (id(ir), id(catalog), id(bindings))
    with _FP_CACHE_LOCK:
        cached = _FP_CACHE.get(key)
        if cached is not None and cached[0] is ir and cached[1] is catalog and cached[2] is bindings:
            guard = cached[3]
            try:
                ok = guard.unchanged()
            except (AttributeError, RuntimeError, TypeError):
                ok = False
            if ok:
                _FP_CACHE.move_to_end(key)
                return cached[4]
            _FP_CACHE.pop(key, None)
        seen_before = key in _FP_SEEN
        if not seen_before:
            _FP_SEEN[key] = None
            while len(_FP_SEEN) > _FP_SEEN_MAX:
                _FP_SEEN.popitem(last=False)
        else:
            _FP_SEEN.move_to_end(key)
    guard = None
    if seen_before:
        from adventure.program_identity import compile_graph_storage_guard
        guard = compile_graph_storage_guard(
            (ir, catalog, bindings),
            node_limit=100_000,
            max_node_limit=100_000,
            reuse_program_guard=False,
            strict_models=False,
            allow_enums_and_paths=True,
        )
    payload = [obj.model_dump(mode='json') for obj in (ir, catalog, bindings)]
    digest = hashlib.sha256(json.dumps(payload, sort_keys=True, separators=(',', ':'),
                                       ensure_ascii=False, allow_nan=False).encode('utf-8')).hexdigest()
    if guard is not None:
        try:
            clean = guard.unchanged()
        except (AttributeError, RuntimeError, TypeError):
            clean = False
        if clean:
            with _FP_CACHE_LOCK:
                _FP_CACHE[key] = (ir, catalog, bindings, guard, digest)
                _FP_CACHE.move_to_end(key)
                while len(_FP_CACHE) > _FP_CACHE_MAX:
                    _FP_CACHE.popitem(last=False)
    return digest


def validate_snapshot(snapshot: Snapshot, session) -> None:
    """Reject incompatible entity/owner references before installing any state."""
    state, ir = snapshot.state, session.program
    def require(test, code):
        if not test:
            raise ValueError(code)

    party = state.party
    from game_c5_aid import validate_aid_units
    validate_aid_units(party.units.values())
    ids = set(party.records)
    require(1 <= len(ids) <= ir.party_size and ids == set(party.units), 'campaign_party_members')
    require(party.currency_gp == sum(r.gold_gp for r in party.records.values()), 'campaign_party_currency')
    require(0 <= party.xp_remainder < len(ids), 'campaign_xp_remainder')
    for uid in ids:
        r, unit = party.records[uid], party.units[uid]
        require(r.id == unit.id == uid and unit.controller == 'player', 'campaign_hero_identity')
        require(r.class_id == unit.class_kit and r.class_level == unit.class_level, 'campaign_hero_build')
        require(r.hp == unit.hp and r.hp_max == unit.hp_max, 'campaign_hero_hp')
    from game_c5_revivify import matches_stamp
    require(state.native_corpse_stamps.keys() <= ids, 'campaign_corpse_owner')
    events = []
    for uid, stamp in state.native_corpse_stamps.items():
        require(matches_stamp(stamp, party.units[uid], party.records[uid])
                and stamp.death_round <= state.elapsed_rounds, 'campaign_corpse_provenance')
        events.append(stamp.death_event_id)
    require(len(events) == len(set(events)), 'campaign_corpse_event_identity')
    require(state.location in session.locations, 'campaign_location')
    require(set(state.quests) == set(session.quests), 'campaign_quests')
    require(all(value in session.quests[key].states for key, value in state.quests.items()), 'campaign_quest_state')
    for attr, index in [('flags', 'flags'), ('sources', 'item_sources'), ('caches', 'caches'),
                        ('traps', 'traps'), ('containers', 'containers'),
                        ('encounters', 'encounters'), ('actor_outcomes', 'actors')]:
        require(set(getattr(state, attr)) == set(getattr(session, index)), f'campaign_{attr}')
    require(state.facts <= session.facts.keys(), 'campaign_facts')
    require(state.campaign_facts <= session.campaign_facts.keys(), 'campaign_owned_facts')
    require(state.used_actions <= session.actions.keys(), 'campaign_actions')
    require(state.visited_locations <= state.known_locations <= session.locations.keys(), 'campaign_discovery')
    require(state.location in state.visited_locations, 'campaign_unvisited_location')
    require(state.elapsed_rounds >= 0 and (state.last_rest_round is None or
            0 <= state.last_rest_round <= state.elapsed_rounds), 'campaign_clock')
    require(len(set(state.short_rest_heroes)) == len(state.short_rest_heroes)
            and set(state.short_rest_heroes) <= ids, 'campaign_rest_owners')
    checks = {a.resolution.attempt for a in ir.actions if isinstance(a.resolution, c.SkillCheck)}
    require(state.attempts.keys() <= checks, 'campaign_attempts')
    for roll in [*state.attempts.values(), *(r for cache in state.caches.values() for r in cache.rolls)]:
        require(roll.hero in ids and 1 <= roll.d20 <= 20, 'campaign_roll_owner')
    for source in state.sources.values():
        require((source.carrier in ids) if source.status == 'carried' else source.carrier is None,
                'campaign_source_carrier')
    for key, cache in state.caches.items():
        require(not cache.revealed or cache.attempted, 'campaign_cache_attempt')
        require(not cache.collected or cache.revealed, 'campaign_cache_collection')
        require(cache.item is None or cache.item in session.caches[key].gear_pool, 'campaign_cache_item')
    for key, trap in state.traps.items():
        tiers = [t.id for t in session.traps[key].discovery.tiers]
        require(trap.found == [t for t in tiers if t in trap.found], 'campaign_trap_discovery')
        require(trap.status != 'inert' or trap.triggers > 0, 'campaign_trap_inert')
    for key, box in state.containers.items():
        require((box.status == 'open') == (box.opened_by is not None), 'campaign_container_state')
        require(not box.taken or box.status == 'open', 'campaign_container_taken')
    require(state.claimed_rewards.keys() <= session.rewards.keys(), 'campaign_reward_events')
    for key, variant in state.claimed_rewards.items():
        require(variant in {v.id for v in session.rewards[key].variants}, 'campaign_reward_variant')
    require(state.salvage.keys() <= session.encounters.keys(), 'campaign_salvage')
    for key, items in state.salvage.items():
        require(state.encounters[key] == 'combat', 'campaign_salvage_outcome')
        allowed = {}
        for actor in session.encounters[key].combatants:
            if state.actor_outcomes[actor.actor] != 'dead':
                continue
            for item in actor.recoverable_gear:
                allowed[item] = allowed.get(item, 0) + 1
        require(all(type(n) is int and 0 <= n <= allowed.get(item, -1) for item, n in items.items()),
                'campaign_salvage_quantity')
    require(state.mode != 'explore' or state.active_encounter is None, 'campaign_active_encounter')
    if state.mode == 'defeated' and state.active_encounter is not None:
        require(state.active_encounter in session.encounters, 'campaign_defeated_encounter')
    if state.dialogue_actor is not None:
        require(state.dialogue_actor in session.actors and
                session.actors[state.dialogue_actor].location == state.location, 'campaign_dialogue')
    if state.open_document is not None:
        require(session.document_available(state.open_document, state), 'campaign_document')
    require(all(ref.text_id in session.texts for ref in state.messages), 'campaign_messages')
    from adventure.botanical_persistence import validate_botanical_state
    validate_botanical_state(state, session)
    from adventure.botanical_scene_positions import validate_scene_position_table, validate_native_scene_table
    validate_scene_position_table(session.program,state)
    validate_native_scene_table(session.program,state)
    from game_botanical_scene_elapsed import validate_snapshot_area_origins
    validate_snapshot_area_origins(session.program,state)
    if state.k1_factions.standings or state.k1_factions.knowledge or state.k1_factions.witness_reports:
        from adventure.k1_factions import (
            BLACKMARSH_ALL_FACTIONS,
            BLACKMARSH_ALL_KNOWLEDGE,
            validate_faction_ledger,
        )
        validate_faction_ledger(
            state.k1_factions,
            factions=BLACKMARSH_ALL_FACTIONS,
            declarations=BLACKMARSH_ALL_KNOWLEDGE,
        )
    if state.k3_travel.clocks or state.k3_travel.signals:
        from adventure.k3_travel import (
            BLACKMARSH_ALL_CLOCKS,
            BLACKMARSH_BORDERS_SIGNALS,
            validate_travel_ledger,
        )
        validate_travel_ledger(
            state.k3_travel,
            clock_specs=BLACKMARSH_ALL_CLOCKS,
            signal_specs=BLACKMARSH_BORDERS_SIGNALS,
        )
