"""TKT-124 contract: opt-in live combat checkpoints beside precombat recovery.

The durable precombat snapshot (`CampaignRecord.precombat`) stays the always-on
recovery point. When a campaign opts in, each committed combat revision may also
publish ONE optional live checkpoint that lets a fresh process rebuild the fight
by verified deterministic replay (the same machinery as event-bearing manual
saves: typed intents, no pickle, no code). The full policy, state table and
storage rules are in docs/live-combat-checkpoints.md; this module holds:

* `LiveCombatCheckpoint`: the versioned payload and its owner/revision binding.
* `assess_live_checkpoint`: read-only classification that never raises for
  damage and never touches the independent precombat record.
* `recovery_options`: the strict API choices built from that assessment.
* `build_district_checkpoint`: capture from a live district combat session.
* `restore_live_checkpoint`: the player-facing resume entry for either owner.
* `CheckpointModel` / `apply_event`: an executable state-transition model that
  names, for every transition, the recoverable revision and who may replace it.
"""
from __future__ import annotations

from copy import deepcopy
from dataclasses import dataclass, replace
from datetime import datetime, timezone
import hashlib
import json
from typing import Annotated, Any, Literal
from uuid import UUID, uuid4

from pydantic import Field, ValidationError, field_validator, model_validator

import campaign_api_models as m
from adventure.campaign_live_storage import (
    CHECKPOINT_FORMAT,
    CHECKPOINT_SCHEMA,
    LiveCheckpointIndex,
    LiveOwner,
    payload_sha256,
)
from adventure.campaign_regions import (
    RegionDigestShape,
    RegionalSnapshot,
    _canonicalize,
    _strict_json_loads,
    decode_regional_snapshot_dict,
    validate_regional_snapshot,
)
from adventure.campaign_state import CampaignRecord, PackagePin, RandomState
from campaign_manual_saves import CombatEvent, Event, IntentEvent
from combat_rules_version import (
    COMBAT_RULES_VERSION,
    DISTRICT_LEGACY_DIGEST_KIND,
    DISTRICT_MECHANICAL_DIGEST_KIND,
    REGIONAL_LEGACY_DIGEST_KIND,
    REGIONAL_MECHANICAL_DIGEST_KIND,
    combat_rules_fingerprint,
    mechanical_regional_snapshot,
)

Hex64 = Annotated[str, Field(pattern=r'^[0-9a-f]{64}$')]
Nat = Annotated[int, Field(strict=True, ge=0)]
DigestKind = Literal[
    'district-manual-v1',
    'regional-arena-v1',
    'district-mechanical-v1',
    'regional-mechanical-v1',
]
ArcId = Literal['borders', 'legacy', 'raven', 'vasan', 'smoking_bay', 'ostrobard', 'dragon_mountain', 'western_wilds', 'southern_frontier', 'greywoods_shire', 'northeast_wilds', 'castle_intrigue']


def canonical_sha256(model: Any) -> str:
    """Hash-seed independent SHA-256 of a Pydantic model (sets sorted, keys ordered)."""
    data = _canonicalize(model.model_dump(mode='python'))
    return hashlib.sha256(json.dumps(
        data, sort_keys=True, separators=(',', ':'), ensure_ascii=False, allow_nan=False,
    ).encode('utf-8')).hexdigest()


def region_sha256_matches(region: RegionalSnapshot | None, expected_sha256: str | None) -> bool:
    """Verify `expected_sha256` against current or lossless historical regional snapshot shapes."""
    if region is None:
        return expected_sha256 is None
    if expected_sha256 is None:
        return False
    for shape in ('v8', *region.historical_digest_shapes()):
        candidate = hashlib.sha256(region.canonical_json_for_shape(shape).encode('utf-8')).hexdigest()
        if candidate == expected_sha256:
            return True
    return False


def _uuid(value: str, code: str) -> str:
    try:
        if str(UUID(value)) == value:
            return value
    except (TypeError, ValueError, AttributeError):
        pass
    raise ValueError(code)


class LiveCombatCheckpoint(m.Strict):
    """Schema 1 live combat checkpoint paired with exactly one committed revision.

    Binding (all must hold before activation, TKT-126/127):
    * owner: `campaign_id`/`party_id` equal the durable `CampaignRecord`;
    * revision: `revision` equals the durable record revision, and
      `record_sha256`/`region_sha256` equal the canonical durable record and
      regional snapshot at that revision;
    * packages: `packages` equal the record's exact ordered pins;
    * build: `engine_fingerprint` equals `campaign_manual_saves.engine_fingerprint()`
      exactly (no cross-build replay, no automatic conversion);
    * replay: replaying `events` from `origin` (+ `origin_region`) in an isolated
      store reproduces the durable record/region, the RNG state `rng` and `digest`.

    District owner: `origin` is the quiet manual-save origin captured before the
    encounter and `events` is the existing district manual event stream.
    Regional owner: `origin` is the record before the launch command; `events`
    starts with that one regional launch intent followed by the regional staged
    combat actions. Regional events are kept in their own stream and are never
    injected into the district manual history.
    """
    format: Literal['campaign-live-combat-checkpoint'] = CHECKPOINT_FORMAT
    schema_version: Literal[1] = CHECKPOINT_SCHEMA
    checkpoint_id: str
    parent_checkpoint_id: str | None = None
    campaign_id: str
    party_id: str
    revision: Nat
    record_sha256: Hex64
    region_sha256: Hex64 | None = None
    packages: list[PackagePin] = Field(min_length=1)
    owner: LiveOwner
    encounter_id: str = Field(min_length=1)
    arc: ArcId | None = None
    origin: CampaignRecord
    origin_region: RegionalSnapshot | None = None
    events: list[Event] = Field(min_length=1)
    rng: RandomState
    digest: Hex64
    digest_kind: DigestKind
    engine_fingerprint: Hex64
    rules_version: Annotated[int, Field(strict=True, ge=1)] | None = None
    created_at: str = Field(min_length=1)

    @model_validator(mode='before')
    @classmethod
    def _strict_region_keys(cls, value):
        if isinstance(value, dict) and isinstance(value.get('origin_region'), dict):
            return {**value, 'origin_region': decode_regional_snapshot_dict(value['origin_region'])}
        return value

    @field_validator('schema_version', mode='before')
    @classmethod
    def _integer_schema(cls, value):
        if type(value) is not int:
            raise ValueError('invalid_live_checkpoint_schema_version')
        return value

    @field_validator('rules_version', mode='before')
    @classmethod
    def _integer_rules_version(cls, value):
        if value is not None and type(value) is not int:
            raise ValueError('invalid_live_checkpoint_rules_version')
        return value

    @field_validator('checkpoint_id', 'parent_checkpoint_id', 'campaign_id', 'party_id')
    @classmethod
    def _uuids(cls, value):
        return value if value is None else _uuid(value, 'invalid_live_checkpoint_identity')

    @model_validator(mode='after')
    def _bound(self):
        origin = self.origin
        if origin.id != self.campaign_id or origin.party_id != self.party_id:
            raise ValueError('live_checkpoint_origin_owner')
        if origin.packages != self.packages:
            raise ValueError('live_checkpoint_origin_packages')
        if origin.interrupted_combat or origin.snapshot.state.mode != 'explore':
            raise ValueError('live_checkpoint_origin_not_quiet')
        if self.parent_checkpoint_id == self.checkpoint_id:
            raise ValueError('live_checkpoint_self_parent')
        if self.origin_region is not None:
            region = validate_regional_snapshot(self.origin_region)
            if region.campaign_id != self.campaign_id or region.revision != origin.revision:
                raise ValueError('live_checkpoint_origin_region_binding')
        if self.rules_version is not None and self.engine_fingerprint != combat_rules_fingerprint(self.rules_version):
            raise ValueError('live_checkpoint_rules_version_mismatch')
        if self.owner == 'district':
            if self.arc is not None or self.digest_kind not in (DISTRICT_LEGACY_DIGEST_KIND, DISTRICT_MECHANICAL_DIGEST_KIND):
                raise ValueError('live_checkpoint_district_shape')
            if not origin.revision < self.revision:
                raise ValueError('live_checkpoint_district_revision')
        else:
            if self.arc is None or self.digest_kind not in (REGIONAL_LEGACY_DIGEST_KIND, REGIONAL_MECHANICAL_DIGEST_KIND):
                raise ValueError('live_checkpoint_regional_shape')
            if origin.revision + 1 != self.revision or self.origin_region is None:
                raise ValueError('live_checkpoint_regional_launch_revision')
            first, rest = self.events[0], self.events[1:]
            if (not isinstance(first, IntentEvent) or first.request.intent.type != 'regional_arc'
                    or first.request.intent.arc != self.arc or first.request.revision != origin.revision):
                raise ValueError('live_checkpoint_regional_launch_event')
            if not all(isinstance(event, CombatEvent) for event in rest):
                raise ValueError('live_checkpoint_regional_stream')
        return self

    @property
    def event_count(self) -> int:
        return len(self.events)

    def canonical_json(self) -> str:
        return self.model_dump_json()

    def index(self, payload: str | None = None) -> LiveCheckpointIndex:
        """Indexed columns for `campaign_live_checkpoints`."""
        payload = self.canonical_json() if payload is None else payload
        return LiveCheckpointIndex(
            campaign_id=self.campaign_id, party_id=self.party_id, revision=self.revision,
            event_count=self.event_count, checkpoint_id=self.checkpoint_id, owner=self.owner,
            engine_fingerprint=self.engine_fingerprint, payload_sha256=payload_sha256(payload),
        )


def decode_checkpoint(raw: Any) -> LiveCombatCheckpoint:
    """Strict decode (duplicate keys, NaN and non-object payloads rejected)."""
    data = _strict_json_loads(raw)
    if not isinstance(data, dict):
        raise ValueError('live_checkpoint_must_be_object')
    if 'schema_version' in data and type(data['schema_version']) is not int:
        raise ValueError('invalid_live_checkpoint_schema_version')
    if isinstance(data.get('origin_region'), dict):
        decode_regional_snapshot_dict(data['origin_region'])
    return LiveCombatCheckpoint.model_validate_json(raw)


# ---------------------------------------------------------------------------
# Read-only assessment
# ---------------------------------------------------------------------------

REASONS: dict[str, str] = {
    'disabled': 'Live combat autosave is off for this expedition.',
    'stale': 'The live combat save no longer matches this expedition. '
             'The before-combat checkpoint is still available.',
    'incompatible_build': 'This live combat save needs the engine version that created it. '
                          'The before-combat checkpoint is still available.',
    'incompatible_packages': 'This live combat save was made with different adventure content. '
                             'The before-combat checkpoint is still available.',
    'owner_mismatch': 'This live combat save belongs to a different expedition. '
                      'The before-combat checkpoint is still available.',
    'damaged': 'The live combat save is damaged. The before-combat checkpoint is still available.',
}


LIVE_RECOVERY_UNAVAILABLE = 'No live combat save is available for this expedition.'
REPLAY_FAILED = 'The live combat save failed verification. The before-combat checkpoint is still available.'


class LiveAssessment(m.Strict):
    status: m.LiveCheckpointStatus | None = None  # None: no live checkpoint stored
    revision: int | None = None
    checkpoint_id: str | None = None
    owner: LiveOwner | None = None
    encounter_id: str | None = None
    event_count: int | None = None

    @property
    def reason(self) -> str | None:
        return None if self.status in (None, 'available') else REASONS[self.status]


def classify(
    *, row_present: bool, index_ok: bool = True, owner_ok: bool = True,
    revision_ok: bool = True, build_ok: bool = True, payload_ok: bool = True,
    binding_ok: bool = True, packages_ok: bool = True, setting_on: bool = True,
) -> m.LiveCheckpointStatus | None:
    """Single precedence order shared by the real assessment and the model."""
    if not row_present:
        return None
    for ok, status in ((index_ok, 'damaged'), (owner_ok, 'owner_mismatch'), (revision_ok, 'stale'),
                       (build_ok, 'incompatible_build'), (payload_ok, 'damaged'),
                       (binding_ok, 'stale'), (packages_ok, 'incompatible_packages'),
                       (setting_on, 'disabled')):
        if not ok:
            return status
    return 'available'


def assess_live_checkpoint(
    record: CampaignRecord,
    region: RegionalSnapshot | None,
    *,
    index: LiveCheckpointIndex | None,
    row_present: bool,
    payload: Any,
    current_engine_fingerprint: str,
    setting_on: bool,
) -> LiveAssessment:
    """Classify one stored row against the durable record; never raises for damage.

    `index` is `campaign_live_storage.index_from_row(row)` (None if the indexed
    columns are damaged). Payload decoding happens only after cheap index checks,
    so a foreign/stale/other-build row is reported precisely, and any payload
    damage is isolated to the optional live choice.
    """
    if not row_present:
        return LiveAssessment()
    if index is None:
        return LiveAssessment(status='damaged')
    base = dict(revision=index.revision, checkpoint_id=index.checkpoint_id, owner=index.owner,
                event_count=index.event_count)
    owner_ok = index.campaign_id == record.id and index.party_id == record.party_id
    revision_ok = index.revision == record.revision
    build_ok = index.engine_fingerprint == current_engine_fingerprint
    status = classify(row_present=True, owner_ok=owner_ok, revision_ok=revision_ok, build_ok=build_ok)
    if status != 'available':
        return LiveAssessment(status=status, **base)
    try:
        if not isinstance(payload, str) or payload_sha256(payload) != index.payload_sha256:
            raise ValueError('live_checkpoint_payload_hash')
        checkpoint = decode_checkpoint(payload)
        if checkpoint.index(payload) != index:
            raise ValueError('live_checkpoint_index_mismatch')
    except (ValueError, TypeError, UnicodeError, ValidationError):
        return LiveAssessment(status='damaged', **base)
    base['encounter_id'] = checkpoint.encounter_id
    if checkpoint.owner == 'district':
        phase_ok = (record.interrupted_combat and record.precombat is not None
                    and record.snapshot.state.active_encounter in (None, checkpoint.encounter_id))
    else:
        phase_ok = (not record.interrupted_combat and region is not None
                    and region.active_arc == checkpoint.arc)
    status = classify(
        row_present=True,
        binding_ok=(phase_ok and checkpoint.record_sha256 == canonical_sha256(record)
                    and region_sha256_matches(region, checkpoint.region_sha256)),
        packages_ok=checkpoint.packages == record.packages,
        setting_on=setting_on,
    )
    return LiveAssessment(status=status, **base)


def recovery_options(record: CampaignRecord, assessment: LiveAssessment | None = None) -> list[m.RecoveryOption]:
    """Explicit restore choices; precombat stays available whatever the live data.

    District interrupted combat always exposes its durable `record.precombat`
    rewind. A regional fight whose launch revision has a stored live checkpoint
    (valid, disabled, build-mismatched or damaged) also exposes an explicit
    before-combat fallback (`kind='precombat'`) that opens the committed launch
    revision without the staged arena and retires the live row.
    """
    options: list[m.RecoveryOption] = []
    if assessment is not None and assessment.status is not None:
        options.append(m.RecoveryOption(
            kind='live_checkpoint', available=assessment.status == 'available',
            revision=record.revision, checkpoint_id=assessment.checkpoint_id,
            owner=assessment.owner, encounter_id=assessment.encounter_id,
            rewinds_combat=False, status=assessment.status, reason=assessment.reason,
        ))
    if record.interrupted_combat and record.precombat is not None:
        options.append(m.RecoveryOption(
            kind='precombat', available=True, revision=record.revision,
            encounter_id=assessment.encounter_id if assessment is not None else None,
            owner='district', rewinds_combat=True,
        ))
    elif (
        record.snapshot.state.mode == 'explore'
        and assessment is not None
        and assessment.status not in (None, 'stale', 'owner_mismatch')
    ):
        options.append(m.RecoveryOption(
            kind='precombat', available=True, revision=record.revision,
            encounter_id=assessment.encounter_id,
            owner=assessment.owner or 'regional', rewinds_combat=True,
        ))
    return options


# ---------------------------------------------------------------------------
# District and regional capture (used by TKT-126 / TKT-127 publication)
# ---------------------------------------------------------------------------

def _regional_combat_digest_for(
    state: Any,
    work_rng: Any,
    ctx: Any,
    *,
    region: RegionalSnapshot,
    digest_kind: Literal['regional-arena-v1', 'regional-mechanical-v1'] = REGIONAL_MECHANICAL_DIGEST_KIND,
    region_shape: RegionDigestShape = 'v8',
) -> str:
    """Pure canonical regional digest over staged or live regional state."""
    if ctx is None or getattr(ctx, 'game', None) is None:
        raise ValueError('live_checkpoint_requires_active_regional_combat')
    validated_region = validate_regional_snapshot(region)
    if digest_kind == REGIONAL_MECHANICAL_DIGEST_KIND:
        data = [
            REGIONAL_MECHANICAL_DIGEST_KIND,
            state.model_dump(mode='python'),
            RandomState.capture(work_rng.getstate()).model_dump(mode='python'),
            mechanical_regional_snapshot(ctx),
            {'regional_snapshot_v1': validated_region.canonical_json_for_shape(region_shape)},
        ]
    else:
        arena = deepcopy(ctx.game).to_state().model_dump(mode='python', exclude={'playback_epoch'})
        arc_combat = {
            'arc': ctx.arc,
            'encounter_id': ctx.encounter_id,
            'title': ctx.title,
            'can_retreat_bluff': bool(ctx.can_retreat_bluff),
            'can_withdraw': bool(ctx.can_withdraw),
            'sunlight_active': bool(ctx.sunlight_active),
            'coven_ward_active': bool(ctx.coven_ward_active),
            'mode': ctx.mode,
            'holmgang_leader_id': ctx.holmgang_leader_id,
            'arena': arena,
            'arena_rng': RandomState.capture(ctx.game.rng.getstate()).model_dump(mode='python'),
        }
        data = [
            state.model_dump(mode='python'),
            RandomState.capture(work_rng.getstate()).model_dump(mode='python'),
            arc_combat,
            {'regional_snapshot_v1': validated_region.canonical_json_for_shape(region_shape)},
        ]
    return hashlib.sha256(
        json.dumps(_canonicalize(data), sort_keys=True, separators=(',', ':'),
                   ensure_ascii=False, allow_nan=False).encode('utf-8')
    ).hexdigest()


def build_district_checkpoint_from_work(
    session,
    work,
    record: CampaignRecord,
    region: RegionalSnapshot | None,
    *,
    events: list[Event],
    parent_checkpoint_id: str | None = None,
) -> LiveCombatCheckpoint:
    """Capture a district live checkpoint from a staged or committed `Work` and `CampaignRecord`.

    Used inside `CampaignSession._before_publish(work)` so the durable record and
    live checkpoint commit in ONE atomic SQLite transaction (TKT-125/TKT-126).
    Publishes nothing; never mutates `work` or live session state.
    """
    import campaign_manual_saves as manual

    if getattr(session, '_arc_combat', None) is not None:
        raise ValueError('regional_combat_uses_regional_checkpoint')
    if work.state.mode != 'combat' or work.game is None:
        raise ValueError('live_checkpoint_requires_active_district_combat')
    origin = getattr(session, '_manual_origin', None)
    event_list = list(events or ())
    if origin is None or not event_list:
        raise ValueError('live_checkpoint_requires_event_stream')
    if record.revision != work.state.revision or not record.interrupted_combat:
        raise ValueError('live_checkpoint_requires_committed_combat_revision')
    if region is not None:
        region = validate_regional_snapshot(region)
        if region.campaign_id != record.id or region.revision != record.revision:
            raise ValueError('live_checkpoint_region_binding')
    current_fp = manual.engine_fingerprint()
    rules_ver = COMBAT_RULES_VERSION if current_fp == combat_rules_fingerprint() else None
    return LiveCombatCheckpoint(
        checkpoint_id=str(uuid4()),
        parent_checkpoint_id=parent_checkpoint_id,
        campaign_id=record.id,
        party_id=record.party_id,
        revision=record.revision,
        record_sha256=canonical_sha256(record),
        region_sha256=canonical_sha256(region) if region is not None else None,
        packages=[pin.model_copy() for pin in record.packages],
        owner='district',
        encounter_id=work.state.active_encounter,
        origin=origin.model_copy(deep=True),
        origin_region=region.with_revision(origin.revision) if region is not None else None,
        events=[event.model_copy(deep=True) for event in event_list],
        rng=RandomState.capture(work.rng.getstate()),
        digest=manual.digest_for_work(
            session,
            work,
            regional=region,
            pending_check=None,
            digest_kind=DISTRICT_MECHANICAL_DIGEST_KIND,
        ),
        digest_kind=DISTRICT_MECHANICAL_DIGEST_KIND,
        engine_fingerprint=current_fp,
        rules_version=rules_ver,
        created_at=datetime.now(timezone.utc).isoformat(),
    )


def regional_combat_digest(
    session,
    *,
    region: RegionalSnapshot,
    digest_kind: Literal['regional-arena-v1', 'regional-mechanical-v1'] = REGIONAL_MECHANICAL_DIGEST_KIND,
    region_shape: RegionDigestShape = 'v8',
) -> str:
    """Canonical regional digest over campaign state, region and staged arena.

    Uses a deep-copied arena so taking or verifying a checkpoint never refreshes
    visibility/discovery on the live game or alters the next roll. `playback_epoch`
    is excluded because each live resume rotates it after verified replay.
    """
    ctx = getattr(session, '_arc_combat', None)
    return _regional_combat_digest_for(
        session.state,
        session._work.rng,
        ctx,
        region=region,
        digest_kind=digest_kind,
        region_shape=region_shape,
    )


def build_district_checkpoint(session, *, parent_checkpoint_id: str | None = None) -> LiveCombatCheckpoint:
    """Capture the live checkpoint for the session's last committed combat revision.

    Pure read of in-memory evidence: the manual origin/event stream the session
    already keeps, the committed record/region, RNG and the existing manual-save
    digest. Publishes nothing; storage pairs it with the revision (TKT-125).
    """
    from campaign_arcs import read_authoritative_region

    with session._lock:
        region = read_authoritative_region(session, allow_legacy_fallback=True, include_provenance=True)
        return build_district_checkpoint_from_work(
            session,
            session._work,
            session.saved_record(),
            region,
            events=list(getattr(session, '_manual_events', None) or ()),
            parent_checkpoint_id=parent_checkpoint_id,
        )


def restore_district_live_checkpoint(
    store,
    instance_id: str,
    *,
    revision: int,
    checkpoint_id: str,
    dispatch,
    ir=None,
    catalog=None,
    bindings=None,
    districts=None,
):
    """Verify and reconstruct a live district combat session after restart (TKT-126).

    Performs zero writes to `store` (`campaigns.sqlite3` or `campaign_live_checkpoints`):
    1. Reads durable `(record, region, prefs, live_row)` in one read-only snapshot.
    2. Rejects stale `revision` or mismatched `checkpoint_id` (`CampaignConflict`)
       and unavailable/tampered/incompatible checkpoints (`RecordUnavailable`) before replay.
    3. Replays `checkpoint.events` in an isolated `ReplayStore(origin, region=origin_region)`.
    4. Verifies post-replay `saved_record`, `saved_region`, `rng`, and `digest` before
       binding the real store, restoring `_manual_origin`/`_manual_events`/`_live_checkpoint_id`,
       and rotating `_playback_epoch` so pre-restart playback acks cannot settle twice.
    """
    from adventure.campaign_store import CampaignConflict
    from campaign_combat import PLAYBACK_ACK_ACTION_TYPES
    import campaign_manual_saves as manual
    import campaign_packages
    from campaign_packages import package as load_primary_package
    from campaign_player import PlayerCampaignSession
    from runtime_ids import identities
    from session_runtime import current_runtime
    from storage_records import RecordUnavailable

    if type(revision) is not int or revision < 0:
        raise CampaignConflict('Campaign revision changed; reload before retrying.')
    try:
        normalized_cp_id = _uuid(checkpoint_id, 'invalid_live_checkpoint_identity')
    except ValueError as exc:
        raise CampaignConflict('Live combat checkpoint changed; reload before retrying.') from exc

    record, region, pref_read, live_read = store.get_with_live_state(instance_id)
    if record.revision != revision:
        raise CampaignConflict('Campaign revision changed; reload before retrying.')

    current_fp = manual.engine_fingerprint()
    assessment = assess_live_checkpoint(
        record,
        region,
        index=live_read.index,
        row_present=live_read.row_present,
        payload=live_read.payload,
        current_engine_fingerprint=current_fp,
        setting_on=pref_read.preferences.live_combat_autosave,
    )
    if assessment.status != 'available':
        raise RecordUnavailable(assessment.reason or 'No live combat save is available for this expedition.')
    if assessment.owner != 'district':
        raise RecordUnavailable('Live combat checkpoint belongs to a different combat owner.')
    if assessment.revision != record.revision or assessment.checkpoint_id != normalized_cp_id:
        raise CampaignConflict('Live combat checkpoint changed; reload before retrying.')

    try:
        checkpoint = decode_checkpoint(live_read.payload)
    except (ValueError, TypeError, UnicodeError, ValidationError) as exc:
        raise RecordUnavailable(REASONS['damaged']) from exc

    if (
        checkpoint.owner != 'district'
        or checkpoint.campaign_id != record.id
        or checkpoint.party_id != record.party_id
        or checkpoint.revision != record.revision
        or checkpoint.checkpoint_id != normalized_cp_id
        or checkpoint.engine_fingerprint != current_fp
    ):
        raise RecordUnavailable(REASONS['damaged'])

    current_runtime()
    if ir is None:
        ir, pkg_catalog, pkg_bindings, _ = load_primary_package()
        if catalog is None:
            catalog = pkg_catalog
        if bindings is None:
            bindings = pkg_bindings
    if districts is None:
        districts = campaign_packages.readable_districts()

    replay_store = manual.ReplayStore(checkpoint.origin, region=checkpoint.origin_region)
    try:
        replayed = PlayerCampaignSession.resume(
            replay_store,
            checkpoint.origin.id,
            ir,
            catalog=catalog,
            bindings=bindings,
            districts=districts,
        )
        for event in checkpoint.events:
            with identities(event.identities):
                if isinstance(event, CombatEvent):
                    action_type = getattr(event.request.action, 'type', None)
                    if action_type in PLAYBACK_ACK_ACTION_TYPES:
                        game = replayed._work.game
                        pending = None if game is None else getattr(game, '_pending', None)
                        if (
                            game is None
                            or pending is None
                            or isinstance(event.request.playback_id, bool)
                            or event.request.playback_id != pending.id
                        ):
                            raise ValueError('live_checkpoint_replay_playback_mismatch')
                dispatch(replayed, event.request)
    except RecordUnavailable:
        raise
    except Exception as exc:
        raise RecordUnavailable(
            'Live combat replay failed verification. The before-combat checkpoint is still available.'
        ) from exc

    replayed_record = replayed.saved_record()
    replayed_region = replayed.saved_region()
    expected_digest_kind = (
        DISTRICT_MECHANICAL_DIGEST_KIND
        if checkpoint.digest_kind == DISTRICT_MECHANICAL_DIGEST_KIND
        else 'legacy-view-v1'
    )
    digest_ok = manual.digest(replayed, regional=region, digest_kind=expected_digest_kind) == checkpoint.digest
    if not digest_ok and region is not None:
        for shape in region.historical_digest_shapes():
            if manual.digest(replayed, regional=region, region_shape=shape, digest_kind=expected_digest_kind) == checkpoint.digest:
                digest_ok = True
                break
    if (
        replayed.state.mode != 'combat'
        or replayed._work.game is None
        or replayed.state.active_encounter != checkpoint.encounter_id
        or replayed_record != record
        or canonical_sha256(replayed_record) != checkpoint.record_sha256
        or replayed_region != region
        or not region_sha256_matches(replayed_region, checkpoint.region_sha256)
        or RandomState.capture(replayed._work.rng.getstate()) != checkpoint.rng
        or not digest_ok
    ):
        raise RecordUnavailable(
            'Live combat replay state did not match the saved checkpoint. '
            'The before-combat checkpoint is still available.'
        )

    # Activation: bind the real store without publishing any new revision or save,
    # restore the encounter event stream + parent checkpoint chain, and rotate
    # playback_epoch so pre-restart tabs cannot double-settle a pending animation.
    replayed._store = store
    replayed._record = record.model_copy(deep=True)
    replayed._region_snapshot = region.model_copy(deep=True) if region is not None else None
    replayed._region_snapshot_revision = record.revision
    replayed._manual_origin = checkpoint.origin.model_copy(deep=True)
    replayed._manual_events = [event.model_copy(deep=True) for event in checkpoint.events]
    replayed._live_checkpoint_id = checkpoint.checkpoint_id
    replayed._work.game._playback_epoch = str(uuid4())
    return replayed


def restore_live_checkpoint(store, instance_id: str, *, revision: int, checkpoint_id: str, dispatch):
    """Restore the stored live fight through its owner's verified replay (TKT-128).

    The echoed `(revision, checkpoint_id)` must match the durable expedition, then
    unavailable data is refused with its assessed player-facing reason. The owner's
    restore repeats every check against its own snapshot; nothing here writes.
    """
    import campaign_manual_saves as manual
    from adventure.campaign_store import CampaignConflict
    from campaign_combat import restore_regional_live_checkpoint
    from storage_records import RecordUnavailable

    record, region, preferences, live = store.get_with_live_state(instance_id)
    if record.revision != revision:
        raise CampaignConflict('Campaign revision changed; reload before retrying.')
    if not live.row_present:
        raise RecordUnavailable(LIVE_RECOVERY_UNAVAILABLE)
    if live.index is not None and live.index.checkpoint_id != checkpoint_id:
        raise CampaignConflict('Live combat checkpoint changed; reload before retrying.')
    assessment = assess_live_checkpoint(
        record, region, index=live.index, row_present=live.row_present, payload=live.payload,
        current_engine_fingerprint=manual.engine_fingerprint(),
        setting_on=preferences.preferences.live_combat_autosave,
    )
    if assessment.status != 'available':
        raise RecordUnavailable(assessment.reason)
    try:
        if assessment.owner == 'regional':
            return restore_regional_live_checkpoint(
                store, instance_id, revision=revision, checkpoint_id=checkpoint_id)
        return restore_district_live_checkpoint(
            store, instance_id, revision=revision, checkpoint_id=checkpoint_id, dispatch=dispatch)
    except RecordUnavailable as exc:
        if str(exc).startswith('live_checkpoint_'):  # Internal replay codes are not player text.
            raise RecordUnavailable(REPLAY_FAILED) from exc
        raise


def build_staged_regional_checkpoint(
    *,
    work_state: Any,
    work_rng: Any,
    record: CampaignRecord,
    region: RegionalSnapshot,
    ctx: Any,
    origin: CampaignRecord,
    origin_region: RegionalSnapshot,
    events: list[Event],
    parent_checkpoint_id: str | None = None,
) -> LiveCombatCheckpoint:
    """Capture a regional live checkpoint from staged state BEFORE committing or publishing."""
    import campaign_manual_saves as manual

    if ctx is None or getattr(ctx, 'game', None) is None:
        raise ValueError('live_checkpoint_requires_active_regional_combat')
    if work_state.mode != 'explore':
        raise ValueError('regional_checkpoint_conflicts_with_district_mode')
    if not events:
        raise ValueError('live_checkpoint_requires_event_stream')
    if record.revision != work_state.revision or record.interrupted_combat:
        raise ValueError('live_checkpoint_requires_committed_regional_launch')
    validated_region = validate_regional_snapshot(region)
    if (
        validated_region.campaign_id != record.id
        or validated_region.revision != record.revision
        or validated_region.active_arc != ctx.arc
    ):
        raise ValueError('live_checkpoint_region_binding')
    validated_origin_region = validate_regional_snapshot(origin_region)
    current_fp = manual.engine_fingerprint()
    rules_ver = COMBAT_RULES_VERSION if current_fp == combat_rules_fingerprint() else None
    return LiveCombatCheckpoint(
        checkpoint_id=str(uuid4()),
        parent_checkpoint_id=parent_checkpoint_id,
        campaign_id=record.id,
        party_id=record.party_id,
        revision=record.revision,
        record_sha256=canonical_sha256(record),
        region_sha256=canonical_sha256(validated_region),
        packages=[pin.model_copy() for pin in record.packages],
        owner='regional',
        encounter_id=ctx.encounter_id,
        arc=ctx.arc,
        origin=origin.model_copy(deep=True),
        origin_region=validated_origin_region.model_copy(deep=True),
        events=[event.model_copy(deep=True) for event in events],
        rng=RandomState.capture(ctx.game.rng.getstate()),
        digest=_regional_combat_digest_for(
            work_state,
            work_rng,
            ctx,
            region=validated_region,
            digest_kind=REGIONAL_MECHANICAL_DIGEST_KIND,
        ),
        digest_kind=REGIONAL_MECHANICAL_DIGEST_KIND,
        engine_fingerprint=current_fp,
        rules_version=rules_ver,
        created_at=datetime.now(timezone.utc).isoformat(),
    )


def build_regional_checkpoint(
    session,
    *,
    origin: CampaignRecord,
    origin_region: RegionalSnapshot,
    events: list[Event],
    parent_checkpoint_id: str | None = None,
) -> LiveCombatCheckpoint:
    """Capture the live checkpoint for an active regional tactical arena (TKT-127).

    Regional combat actions run on `session._arc_combat` without advancing the
    launch `CampaignRecord.revision` or touching district `_manual_events`.
    `origin` and `origin_region` are the quiet state at `record.revision - 1`
    immediately before the launch command `events[0]`; `rng` is the arena's
    `ctx.game.rng` (which diverges from `session._work.rng` once staged actions
    deep-copy the context). Publishes nothing.
    """
    import campaign_manual_saves as manual
    from campaign_arcs import read_authoritative_region

    with session._lock:
        ctx = getattr(session, '_arc_combat', None)
        if ctx is None or getattr(ctx, 'game', None) is None:
            raise ValueError('live_checkpoint_requires_active_regional_combat')
        if session.state.mode != 'explore' or session._work.game is not None:
            raise ValueError('regional_checkpoint_conflicts_with_district_mode')
        if not events:
            raise ValueError('live_checkpoint_requires_event_stream')
        record = session.saved_record()
        if record.revision != session.state.revision or record.interrupted_combat:
            raise ValueError('live_checkpoint_requires_committed_regional_launch')
        region = read_authoritative_region(session, allow_legacy_fallback=True, include_provenance=True)
        if region is None:
            raise ValueError('regional_checkpoint_requires_authoritative_region')
        region = validate_regional_snapshot(region)
        if (region.campaign_id != record.id or region.revision != record.revision
                or region.active_arc != ctx.arc):
            raise ValueError('live_checkpoint_region_binding')
        validated_origin_region = validate_regional_snapshot(origin_region)
        current_fp = manual.engine_fingerprint()
        rules_ver = COMBAT_RULES_VERSION if current_fp == combat_rules_fingerprint() else None
        return LiveCombatCheckpoint(
            checkpoint_id=str(uuid4()),
            parent_checkpoint_id=parent_checkpoint_id,
            campaign_id=record.id,
            party_id=record.party_id,
            revision=record.revision,
            record_sha256=canonical_sha256(record),
            region_sha256=canonical_sha256(region),
            packages=[pin.model_copy() for pin in record.packages],
            owner='regional',
            encounter_id=ctx.encounter_id,
            arc=ctx.arc,
            origin=origin.model_copy(deep=True),
            origin_region=validated_origin_region.model_copy(deep=True),
            events=[event.model_copy(deep=True) for event in events],
            rng=RandomState.capture(ctx.game.rng.getstate()),
            digest=regional_combat_digest(
                session,
                region=region,
                digest_kind=REGIONAL_MECHANICAL_DIGEST_KIND,
            ),
            digest_kind=REGIONAL_MECHANICAL_DIGEST_KIND,
            engine_fingerprint=current_fp,
            rules_version=rules_ver,
            created_at=datetime.now(timezone.utc).isoformat(),
        )


# ---------------------------------------------------------------------------
# Executable state-transition model (docs/live-combat-checkpoints.md, State table)
# ---------------------------------------------------------------------------

Phase = Literal['explore', 'district_combat', 'regional_combat', 'defeated']
Pending = Literal['none', 'decision', 'playback']
Replacer = Literal['none', 'owner_successor', 'any_owner_commit']
ModelEventName = Literal[
    'enable', 'disable', 'start_district_combat', 'district_action', 'pending_decision',
    'playback', 'playback_ack', 'start_regional_combat', 'regional_action', 'victory',
    'withdraw', 'defeat', 'concede', 'recover_defeat', 'restart', 'failed_write',
    'live_resume', 'precombat_recover', 'default_resume', 'old_build_write', 'build_change',
    'manual_branch',
]
MODEL_EVENTS: tuple[str, ...] = ModelEventName.__args__  # type: ignore[attr-defined]


class TransitionRefused(ValueError):
    """The model refuses this event in this state (the real API rejects it before mutation)."""


@dataclass(frozen=True)
class StoredCheckpoint:
    checkpoint_id: str
    owner: LiveOwner
    revision: int
    event_count: int
    build: str
    pending: Pending

    def order_key(self) -> tuple[int, int]:
        return self.revision, self.event_count


@dataclass(frozen=True)
class CheckpointModel:
    """Durable fields (revision ... checkpoint) plus the in-memory owning session."""
    revision: int = 0
    phase: Phase = 'explore'
    setting: bool | None = None  # None: legacy campaign, no stored preference (= off)
    precombat_revision: int | None = None  # revision of the precombat snapshot state
    checkpoint: StoredCheckpoint | None = None
    build: str = 'build-a'
    pending: Pending = 'none'
    session_live: bool = True
    arena_live: bool = False  # the session holds the combat arena in memory
    stream: int = 0  # events since origin held by the live session
    session_parent: str | None = None  # checkpoint id the session may succeed
    playback_epoch: int = 0
    seq: int = 0  # deterministic checkpoint id counter

    @property
    def setting_on(self) -> bool:
        return self.setting is True

    def live_status(self) -> m.LiveCheckpointStatus | None:
        cp = self.checkpoint
        if cp is None:
            return None
        bound_phase = 'district_combat' if cp.owner == 'district' else 'regional_combat'
        return classify(row_present=True, revision_ok=cp.revision == self.revision,
                        build_ok=cp.build == self.build, binding_ok=self.phase == bound_phase,
                        setting_on=self.setting_on)


@dataclass(frozen=True)
class Step:
    event: str
    state: CheckpointModel
    live_status: m.LiveCheckpointStatus | None
    live_revision: tuple[int, int] | None  # (revision, event_count) a live resume restores
    precombat_revision: int | None  # precombat snapshot revision an explicit rewind restores
    replaceable_by: Replacer
    published: bool
    retired: bool


def _replacer(state: CheckpointModel) -> Replacer:
    status = state.live_status()
    if status is None:
        return 'none'
    return 'owner_successor' if status == 'available' else 'any_owner_commit'


def _step(event: str, state: CheckpointModel, *, published: bool = False, retired: bool = False) -> Step:
    status = state.live_status()
    return Step(
        event=event, state=state, live_status=status,
        live_revision=state.checkpoint.order_key() if status == 'available' else None,
        # District combat: explicit precombat rewind; defeat: the existing in-game recover.
        precombat_revision=(state.precombat_revision
                            if state.phase in ('district_combat', 'defeated') else None),
        replaceable_by=_replacer(state), published=published, retired=retired,
    )


def _commit(state: CheckpointModel, *, owner: LiveOwner | None, revision: int, stream: int,
            pending: Pending = 'none', **changes) -> tuple[CheckpointModel, bool, bool]:
    """One durable commit. Covered combat commits publish (setting read in the same
    transaction); every other current-build commit deletes the row."""
    if not state.session_live:
        raise TransitionRefused('no_live_session')
    publish = owner is not None and state.setting_on
    if publish:
        seq = state.seq + 1
        cp_id = f'cp-{seq}'
        checkpoint = StoredCheckpoint(cp_id, owner, revision, stream, state.build, pending)
        new = replace(state, revision=revision, stream=stream, pending=pending, checkpoint=checkpoint,
                      session_parent=cp_id, seq=seq, **changes)
        return new, True, False
    retired = state.checkpoint is not None
    new = replace(state, revision=revision, stream=stream, pending=pending, checkpoint=None,
                  session_parent=None, **changes)
    return new, False, retired


def apply_event(state: CheckpointModel, event: str) -> Step:
    """Apply one model event. Raises `TransitionRefused` where the API refuses."""
    if event not in MODEL_EVENTS:
        raise ValueError(f'unknown_model_event:{event}')
    s = state
    rev = s.revision
    if event == 'enable':
        return _step(event, replace(s, setting=True))
    if event == 'disable':
        # One transaction: preference off + live row deleted; campaign revision unchanged.
        return _step(event, replace(s, setting=False, checkpoint=None, session_parent=None),
                     retired=s.checkpoint is not None)
    if event == 'restart':
        return _step(event, replace(s, session_live=False, arena_live=False, stream=0, session_parent=None))
    if event == 'build_change':
        return _step(event, replace(s, build=s.build + "'", session_live=False, arena_live=False,
                                    stream=0, session_parent=None))
    if event == 'failed_write':
        # A rolled-back transaction leaves record + live row exactly as they were.
        if not s.session_live:
            raise TransitionRefused('no_live_session')
        return _step(event, s)
    if event == 'manual_branch':
        # Loading a manual save creates a NEW campaign (setting absent => off, no live
        # row). The source campaign, its precombat record and its live row are untouched.
        return _step(event, s)
    if event == 'old_build_write':
        # A rolled-back build ignores the optional tables: here it performs the
        # existing precombat recovery, leaving the live row bound to an old revision.
        if s.phase != 'district_combat':
            raise TransitionRefused('old_build_write_models_precombat_recovery')
        # The current build is then restarted (no live session until a resume).
        return _step(event, replace(s, revision=rev + 1, phase='explore', precombat_revision=None,
                                    pending='none', session_live=False, arena_live=False, stream=0,
                                    session_parent=None))
    quiet_exploration = s.session_live and (
        s.phase == 'explore' or (s.phase == 'regional_combat' and not s.arena_live)
    )
    if event == 'start_district_combat':
        if not quiet_exploration:
            raise TransitionRefused('combat_requires_quiet_exploration')
        new, pub, ret = _commit(s, owner='district', revision=rev + 1, stream=1, phase='district_combat',
                                precombat_revision=rev, arena_live=True)
        return _step(event, new, published=pub, retired=ret)
    if event in ('district_action', 'pending_decision', 'playback', 'playback_ack'):
        if s.phase != 'district_combat' or not s.arena_live:
            raise TransitionRefused('no_active_combat')
        if event == 'playback_ack' and s.pending != 'playback':
            raise TransitionRefused('playback_already_settled')
        if event != 'playback_ack' and s.pending == 'playback':
            raise TransitionRefused('playback_pending')
        pending: Pending = {'pending_decision': 'decision', 'playback': 'playback'}.get(event, 'none')
        new, pub, ret = _commit(s, owner='district', revision=rev + 1, stream=s.stream + 1, pending=pending)
        return _step(event, new, published=pub, retired=ret)
    if event == 'start_regional_combat':
        if not quiet_exploration:
            raise TransitionRefused('combat_requires_quiet_exploration')
        new, pub, ret = _commit(s, owner='regional', revision=rev + 1, stream=1, phase='regional_combat',
                                precombat_revision=None, arena_live=True)
        return _step(event, new, published=pub, retired=ret)
    if event == 'regional_action':
        if s.phase != 'regional_combat' or not s.arena_live:
            raise TransitionRefused('no_active_combat')
        if not s.setting_on:
            # Regional actions stay staged in memory; no durable write at all.
            return _step(event, replace(s, stream=s.stream + 1))
        # Checkpoint-only transaction under the campaign CAS at the launch revision.
        new, pub, ret = _commit(s, owner='regional', revision=rev, stream=s.stream + 1)
        return _step(event, new, published=pub, retired=ret)
    if event in ('victory', 'withdraw'):
        if s.phase not in ('district_combat', 'regional_combat') or not s.arena_live:
            raise TransitionRefused('no_active_combat')
        new, pub, ret = _commit(s, owner=None, revision=rev + 1, stream=0, phase='explore',
                                precombat_revision=None, arena_live=False)
        return _step(event, new, published=pub, retired=ret)
    if event == 'defeat':
        if s.phase not in ('district_combat', 'regional_combat') or not s.arena_live:
            raise TransitionRefused('no_active_combat')
        if s.phase == 'regional_combat':  # Regional defeat settles through its adapter.
            new, pub, ret = _commit(s, owner=None, revision=rev + 1, stream=0, phase='explore',
                                    arena_live=False)
        else:  # District defeat keeps the precombat record for explicit recovery.
            new, pub, ret = _commit(s, owner=None, revision=rev + 1, stream=0, phase='defeated',
                                    arena_live=False)
        return _step(event, new, published=pub, retired=ret)
    if event == 'concede':
        if s.phase not in ('district_combat', 'regional_combat') or not s.arena_live:
            raise TransitionRefused('accept_defeat_unavailable')
        new, pub, ret = _commit(s, owner=None, revision=rev + 1, stream=0, phase='explore',
                                precombat_revision=None, arena_live=False)
        return _step(event, new, published=pub, retired=ret)
    if event == 'recover_defeat':
        if s.phase != 'defeated':
            raise TransitionRefused('defeat_checkpoint_required')
        new, pub, ret = _commit(s, owner=None, revision=rev + 1, stream=0, phase='explore',
                                precombat_revision=None)
        return _step(event, new, published=pub, retired=ret)
    if event == 'precombat_recover':
        if s.arena_live or s.phase not in ('district_combat', 'regional_combat'):
            raise TransitionRefused('precombat_recovery_requires_interrupted_combat')
        if s.phase == 'regional_combat':
            # Durable (record, region) at launch rev is already the pre-battle state;
            # explicit rewind opens it without an arena and retires the live row.
            return _step(event, replace(s, phase='explore', pending='none', session_live=True,
                                        arena_live=False, stream=0, checkpoint=None,
                                        session_parent=None),
                         retired=s.checkpoint is not None)
        new, pub, ret = _commit(replace(s, session_live=True), owner=None, revision=rev + 1, stream=0,
                                phase='explore', precombat_revision=None, pending='none')
        return _step(event, new, published=pub, retired=ret)
    if event == 'live_resume':
        if s.arena_live:
            raise TransitionRefused('live_arena_already_active')
        if s.live_status() != 'available':
            raise TransitionRefused(f'live_checkpoint_{s.live_status() or "missing"}')
        cp = s.checkpoint
        # Reconstruction publishes nothing: same revision, fresh playback epoch.
        return _step(event, replace(s, session_live=True, arena_live=True, stream=cp.event_count,
                                    pending=cp.pending, session_parent=cp.checkpoint_id,
                                    playback_epoch=s.playback_epoch + 1))
    if event == 'default_resume':
        if s.arena_live:
            raise TransitionRefused('live_arena_already_active')
        if s.phase == 'district_combat':
            raise TransitionRefused('interrupted_combat_requires_explicit_recovery')
        # Quiet/defeated campaigns resume as today; a regional fight resumes at its
        # launch revision without an arena (existing behaviour, read-only, so the
        # live row stays recoverable until a commit advances the revision).
        return _step(event, replace(s, session_live=True, stream=0, session_parent=None))
    raise AssertionError(event)  # pragma: no cover


def run_model(events: list[str], state: CheckpointModel | None = None) -> list[Step]:
    steps, current = [], state or CheckpointModel()
    for event in events:
        step = apply_event(current, event)
        steps.append(step)
        current = step.state
    return steps
