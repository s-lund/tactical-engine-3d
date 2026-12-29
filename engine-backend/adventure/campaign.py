"""Durable owner of the district interpreter; no legacy world or UI registration.

One row atomically owns party, campaign progress, RNG and precombat recovery.
Travel executes the reviewed IR; site views never construct fresh local sessions.
"""
from __future__ import annotations

from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path
import json
import random
from typing import Any, Callable
from uuid import uuid4

from adventure.campaign_regions import (
    RegionalSnapshot,
    active_regional_location as _active_regional_location,
    sync_active_region_from_state,
    validate_legacy_sidecar_consistency,
    validate_regional_snapshot,
)
from adventure.campaign_state import (CampaignRecord, PackagePin, RandomState, Snapshot,
                                      SiteHistory, fingerprint, join_migration, upgrade_migration,
                                      validate_snapshot)
from adventure.campaign_store import CampaignStore, CampaignConflict
from adventure.composition_current import CompositionError, Package, initial_entries
from adventure.district import TABLES, DistrictSession, IntentError, Work
from adventure.loader import load_candidate
from storage_records import RecordUnavailable


def capture(state, rng) -> Snapshot:
    copied = state.model_copy(deep=True)
    # Clear exclude=True per-arena visibility caches on hero units so in-memory
    # Snapshots (e.g. ReplayStore) equal their JSON-deserialized counterparts.
    # Leave native_scene_receipts untouched: NativeSceneReceipt intentionally
    # serializes complete unit caches via _complete_native_unit.
    for unit in copied.party.units.values():
        unit.unlit_cells = set()
        unit.obscured_cells = set()
        unit.lightly_obscured_cells = set()
        unit.terrain_cover = {}
    return Snapshot(state=copied, rng=RandomState.capture(rng))


def pin(package: Package) -> PackagePin:
    return PackagePin(id=package.id, version=package.ir.package_version, fingerprint=package.fingerprint())


def pinned_districts(record: CampaignRecord, available) -> list[Package]:
    """Match every pinned district, in pinned order, to an exact available package.

    `available` may offer several versions of one package (a current one and a
    retired one kept readable for upgrades); only the exact pin is used."""
    result = []
    for expected in record.packages[1:]:
        versions = [package for package in available if package.id == expected.id]
        if not versions:
            raise RecordUnavailable(f'campaign_package_missing: {expected.id}; original save preserved')
        package = next((p for p in versions if pin(p) == expected), None)
        if package is None:
            raise RecordUnavailable(f'campaign_package_mismatch: {expected.id}; original save preserved')
        result.append(package)
    return result


class JoinDeferred(ValueError):
    """The campaign is not at a quiet exploration checkpoint; nothing was written."""


def join_districts(store: CampaignStore, instance_id: str, primary: Package, available,
                   readable=()) -> CampaignRecord:
    """Explicit versioned migration: pin newly registered districts to a campaign.

    Only an exploration checkpoint with no recovery point, interrupted combat or
    defeat can join; otherwise JoinDeferred. The primary and every existing pin
    stay byte-identical; new package-owned state starts from its declared initial
    entries. The whole candidate record is validated against the composed
    program before one compare-and-swap commit, so a refused, stale or corrupt
    migration leaves the stored source record untouched. `readable` offers retired
    package versions that existing pins may still name (BM17); they never join.
    """
    record = store.get(instance_id)
    if pin(primary) != record.packages[0]:
        raise RecordUnavailable('campaign_package_mismatch: original save preserved')
    current = pinned_districts(record, [*available, *readable])
    pinned = {row.id for row in record.packages}
    new = [p for p in available if p.id not in pinned and p.ir.campaign == record.campaign_id]
    if not new:
        return record
    state = record.snapshot.state
    if record.interrupted_combat or record.precombat is not None or state.mode != 'explore':
        raise JoinDeferred('district_join_requires_exploration_checkpoint')
    try:
        probe = CampaignSession(primary.ir, state.party, catalog=primary.catalog,
                                bindings=primary.bindings, districts=[*current, *new],
                                rng=random.Random(0), _restore_state=state)
    except (CompositionError, ValueError) as exc:
        raise RecordUnavailable(f'district_join_refused: {exc}; original save preserved') from exc
    joined = state.model_copy(deep=True)
    for package in new:
        entries = initial_entries(package.ir)
        for key in ('quests', 'flags', 'sources', 'caches', 'traps', 'containers', 'encounters',
                    'actor_outcomes', 'authored_spans', 'authored_objects', 'monster_webs',
                    'web_aftermath_positions'):
            target = getattr(joined, key)
            if target.keys() & entries[key].keys():
                raise RecordUnavailable('district_join_refused: state already owns a district entity; '
                                        'original save preserved')
            target.update(entries[key])
        joined.known_locations |= entries['known_locations']
    joined.revision = record.revision + 1
    snapshot = Snapshot(state=joined, rng=record.snapshot.rng.model_copy(deep=True))
    try:
        validate_snapshot(snapshot, probe)
        migrated = CampaignRecord.model_validate_json(json.dumps({
            **record.model_dump(mode='json'), 'revision': joined.revision,
            'packages': [*record.model_dump(mode='json')['packages'],
                         *(pin(p).model_dump(mode='json') for p in new)],
            'migrations': [*record.migrations, *(join_migration(p.id, p.ir.package_version) for p in new)],
            'snapshot': snapshot.model_dump(mode='json')},allow_nan=False))
    except ValueError as exc:
        raise RecordUnavailable(f'district_join_refused: {exc}; original save preserved') from exc
    store.migrate(migrated, expected_revision=record.revision)
    return migrated


class UpgradeDeferred(ValueError):
    """The campaign is not at a quiet exploration checkpoint; nothing was written."""


STATE_TABLES = ('quests', 'flags', 'sources', 'caches', 'traps', 'containers', 'encounters', 'actor_outcomes')


def upgrade_districts(store: CampaignStore, instance_id: str, primary: Package, available,
                      upgrades) -> tuple[CampaignRecord, list[tuple[Package, Package]]]:
    """Explicit versioned migration: move exactly pinned districts to a successor.

    `upgrades` lists (retired, successor) package pairs; `available` offers the
    other pinned districts. Only an exploration checkpoint with no recovery
    point, interrupted combat or defeat upgrades; otherwise UpgradeDeferred.
    Every package-owned entity the stored state holds must exist in the
    successor under the same stable ID, and its state (trap searches and
    status, containers, encounters, discovery and the rest) carries over
    unchanged. Entities only the successor declares start from its initial
    entries. The primary and every other pin stay byte-identical. The whole
    candidate record is validated against the composed successor program
    before one compare-and-swap commit that appends one
    `upgrade-district-v1:<id>@<from>-><to>` marker per upgraded pin, so a
    refused, stale or corrupt migration leaves the stored source untouched.
    """
    record = store.get(instance_id)
    if pin(primary) != record.packages[0]:
        raise RecordUnavailable('campaign_package_mismatch: original save preserved')
    steps = [(old, new) for old, new in upgrades if pin(old) in record.packages[1:]]
    if not steps:
        return record, []
    for old, new in steps:
        if old.id != new.id or new.ir.package_version <= old.ir.package_version:
            raise RecordUnavailable(f'district_upgrade_refused: {old.id} has no later version; '
                                    'original save preserved')
    state = record.snapshot.state
    if record.interrupted_combat or record.precombat is not None or state.mode != 'explore':
        raise UpgradeDeferred('district_upgrade_requires_exploration_checkpoint')
    current = pinned_districts(record, [*available, *(old for old, _ in steps)])
    districts = [next((new for old, new in steps if pin(old) == pin(package)), package) for package in current]
    upgraded = state.model_copy(deep=True)
    for old, new in steps:
        before, after = initial_entries(old.ir), initial_entries(new.ir)
        for key in STATE_TABLES:
            stored = getattr(upgraded, key)
            missing = sorted(k for k in before[key] if k not in after[key])
            if missing:
                raise RecordUnavailable(f'district_upgrade_refused: {key} {missing} missing from '
                                        f'{new.id}@{new.ir.package_version}; original save preserved')
            if not before[key].keys() <= stored.keys():
                raise RecordUnavailable(f'district_upgrade_refused: stored {key} incomplete; '
                                        'original save preserved')
            for key_id, value in after[key].items():
                if key_id not in before[key]:
                    if key_id in stored:
                        raise RecordUnavailable('district_upgrade_refused: state already owns a new '
                                                'district entity; original save preserved')
                    stored[key_id] = value
    upgraded.revision = record.revision + 1
    snapshot = Snapshot(state=upgraded, rng=record.snapshot.rng.model_copy(deep=True))
    try:
        probe = CampaignSession(primary.ir, state.party, catalog=primary.catalog,
                                bindings=primary.bindings, districts=districts,
                                rng=random.Random(0), _restore_state=upgraded)
        validate_snapshot(snapshot, probe)
        data = record.model_dump(mode='json')
        migrated = CampaignRecord.model_validate_json(json.dumps({
            **data, 'revision': upgraded.revision,
            'packages': [data['packages'][0], *(pin(p).model_dump(mode='json') for p in districts)],
            'migrations': [*record.migrations, *(upgrade_migration(old.id, old.ir.package_version,
                                                                   new.ir.package_version) for old, new in steps)],
            'snapshot': snapshot.model_dump(mode='json')},allow_nan=False))
    except (CompositionError, ValueError) as exc:
        raise RecordUnavailable(f'district_upgrade_refused: {exc}; original save preserved') from exc
    store.migrate(migrated, expected_revision=record.revision)
    return migrated, steps


_UNSET = object()
REGION_ARC_COMBAT_UNCHANGED = _UNSET


@dataclass
class _StagedRegionCommit:
    """Ephemeral staging context for one atomic campaign + regional transaction."""

    resolve_region: Callable[[Work], RegionalSnapshot | None]
    arc_combat_specified: bool = False
    resolve_arc_combat: Callable[[], Any] | None = None
    pre_commit: Callable[[Work, RegionalSnapshot | None], None] | None = None
    resolve_live_checkpoint: Callable[[Work, CampaignRecord, RegionalSnapshot | None], Any] | None = None
    resolved_region: RegionalSnapshot | None = None
    resolved_arc_combat: Any = _UNSET
    resolved_live_checkpoint: Any = None
    region_resolved: bool = False
    pre_commit_ran: bool = False


def create_campaign_branch_with_region(
    store: CampaignStore,
    record: CampaignRecord,
    region: RegionalSnapshot | None = None,
    *,
    validate_branch: Callable[[CampaignRecord, RegionalSnapshot | None], Any] | None = None,
) -> tuple[CampaignRecord, RegionalSnapshot | None, Any]:
    """Validate and atomically persist a new campaign branch and optional regional snapshot.

    Exported for P3 (`campaign_manual_saves.py`): revalidates `record` and
    `region` together (`region.campaign_id == record.id` and
    `region.revision == record.revision`), runs optional `validate_branch`
    (such as outgoing `CampaignView` projection) BEFORE touching SQLite, then
    commits once via `store.create_with_region(...)`. Any validation, SQL, or
    commit failure leaves zero rows created in `campaigns` or `campaign_regions`.
    """
    validated_record = CampaignStore._validated(record)
    validated_region = CampaignStore._validated_region_for(validated_record, region)
    validation_result = None
    if validate_branch is not None:
        validation_result = validate_branch(validated_record, validated_region)
    store.create_with_region(validated_record, validated_region)
    return validated_record, validated_region, validation_result


class CampaignSession(DistrictSession):
    """Use create for a new independent branch, resume for an existing owner.

    Completed exploration intents autosave before returning. Live combat writes
    only a checkpoint + interrupted marker, never an arena or replay closure.
    """

    @classmethod
    def create(cls, store: CampaignStore, ir, party, *, party_name: str = '',
               elapsed_rounds: int = 0, last_rest_round: int | None = None,
               road_memory=None, **kwargs):
        return cls.create_with_region(
            store, ir, party, region=None, party_name=party_name,
            elapsed_rounds=elapsed_rounds, last_rest_round=last_rest_round,
            road_memory=road_memory, **kwargs,
        )

    @classmethod
    def create_with_region(cls, store: CampaignStore, ir, party, *,
                           region: RegionalSnapshot | None = None,
                           party_name: str = '', elapsed_rounds: int = 0,
                           last_rest_round: int | None = None,
                           road_memory=None, **kwargs):
        """Create a new campaign branch and optional regional snapshot in one SQLite transaction."""
        if 'instance_id' in kwargs or '_restore_state' in kwargs:
            raise ValueError('new_campaign_requires_new_identity')
        session = cls(ir, party, **kwargs)
        session._work.state.elapsed_rounds = elapsed_rounds
        session._work.state.last_rest_round = last_rest_round
        snapshot = capture(session._work.state, session._work.rng.getstate())
        validate_snapshot(snapshot, session)
        record = CampaignRecord(id=session.state.instance_id, party_id=str(uuid4()), party_name=party_name,
            campaign_id=ir.campaign, packages=session.pins(), snapshot=snapshot,
            road_memory=road_memory)
        record = CampaignStore._validated(record)
        for u in session._work.state.party.units.values():
            if type(u.movement_max) is int:
                u.movement_max = float(u.movement_max)
            if type(u.movement_remaining) is int:
                u.movement_remaining = float(u.movement_remaining)
        validated_region: RegionalSnapshot | None = None
        if region is not None:
            aligned = (
                region.rebind(campaign_id=record.id, revision=record.revision)
                if region.campaign_id != record.id or region.revision != record.revision
                else region
            )
            validated_region = CampaignStore._validated_region_for(record, aligned)
        session._staged_region = validated_region
        try:
            session._validate_create(record)
        finally:
            if hasattr(session, '_staged_region'):
                delattr(session, '_staged_region')
        if validated_region is None:
            store.create(record)
        else:
            store.create_with_region(record, validated_region)
        session._store, session._record = store, record
        session._region_snapshot = (
            validated_region.model_copy(deep=True) if validated_region is not None else None
        )
        session._region_snapshot_revision = record.revision
        session._live_checkpoint_id = None
        return session

    def _validate_create(self, record):
        """Player integrations validate their outgoing projection before creation."""

    @classmethod
    def create_from_file(cls, store: CampaignStore, path: Path, party, **kwargs):
        return cls.create(store, load_candidate(path), party, **kwargs)

    @classmethod
    def resume(cls, store: CampaignStore, instance_id: str, ir, *, catalog=None,
               bindings=None, recover_interrupted: bool = False, districts=()):
        """Resume exactly the pinned package set; `districts` may offer more,
        but only pinned ones are used. Joining is the separate join_districts."""
        if hasattr(store, 'get_with_region'):
            record, authoritative_region = store.get_with_region(instance_id)
        else:
            record = store.get(instance_id)
            staged_in_store = getattr(store, '_staged_region', None)
            authoritative_region = (
                staged_in_store.model_copy(deep=True)
                if isinstance(staged_in_store, RegionalSnapshot) and staged_in_store.campaign_id == instance_id
                else None
            )
        if authoritative_region is None and hasattr(store, 'path'):
            from adventure.campaign_regions import read_legacy_arc_sidecar_snapshot
            legacy_region = read_legacy_arc_sidecar_snapshot(
                Path(store.path).parent,
                instance_id,
                campaign_id=instance_id,
                revision=record.revision,
                source='legacy_arc_sidecar',
            )
            if legacy_region is not None:
                validate_legacy_sidecar_consistency(record, legacy_region)
                authoritative_region = legacy_region
        if (ir.campaign != record.campaign_id or ir.id != record.package_id
                or ir.package_version != record.package_version):
            raise RecordUnavailable('campaign_package_mismatch: original save preserved')
        rng = random.Random()
        rng.setstate(record.snapshot.rng.as_tuple())
        try:
            session = cls(ir, record.snapshot.state.party, catalog=catalog, bindings=bindings,
                          rng=rng, _restore_state=record.snapshot.state,
                          districts=pinned_districts(record, districts))
        except CompositionError as exc:
            raise RecordUnavailable(f'campaign_package_mismatch: {exc}; original save preserved') from exc
        if session.pins() != record.packages:
            raise RecordUnavailable('campaign_package_mismatch: original save preserved')
        try:
            validate_snapshot(record.snapshot, session)
            if record.precombat:
                validate_snapshot(record.precombat, session)
        except ValueError as exc:
            raise RecordUnavailable(f'campaign_state_incompatible: {exc}; original save preserved') from exc
        if record.interrupted_combat and not recover_interrupted:
            raise IntentError('interrupted_combat_requires_explicit_recovery')
        session._store, session._record = store, record
        session._region_snapshot = (
            authoritative_region.model_copy(deep=True) if authoritative_region is not None else None
        )
        session._region_snapshot_revision = record.revision
        session._live_checkpoint_id = None
        work = session._work
        if record.precombat:
            work.checkpoint = (record.precombat.state.model_copy(deep=True), record.precombat.rng.as_tuple())
        if record.interrupted_combat:
            # Recovery is an explicit new commit; old combat requests stay stale.
            work = Work(work.state.model_copy(deep=True), work.rng)
            work.state.revision = record.revision + 1
            session._view(work.state.model_copy(deep=True))
            with session._allow_active_arc_hero_management():
                session._before_publish(work)
        session._work = work
        return session

    @property
    def party_id(self) -> str:
        return self._record.party_id

    @property
    def instance_id(self) -> str:
        return self._record.id

    def validate_revision_and_owner(self, expected_revision: int) -> None:
        """Verify in-memory revision, durable store revision, and package definition under lock."""
        with self._lock:
            if type(expected_revision) is not int or expected_revision != self._work.state.revision:
                raise IntentError('stale_revision')
            self._before_intent()

    @contextmanager
    def _allow_active_arc_hero_management(self):
        previous = getattr(self, '_allow_active_arc_ordinary', False)
        self._allow_active_arc_ordinary = True
        try:
            yield
        finally:
            self._allow_active_arc_ordinary = previous

    @contextmanager
    def _allow_active_arc_field_service(self):
        prev_ordinary = getattr(self, '_allow_active_arc_ordinary', False)
        prev_field = getattr(self, '_allow_active_arc_field', False)
        self._allow_active_arc_ordinary = True
        self._allow_active_arc_field = True
        try:
            yield
        finally:
            self._allow_active_arc_ordinary = prev_ordinary
            self._allow_active_arc_field = prev_field

    def _current_region_for_projection(self) -> RegionalSnapshot | None:
        if not hasattr(self, '_record'):
            return None
        try:
            from campaign_arcs import read_authoritative_region
            return read_authoritative_region(
                self,
                allow_legacy_fallback=True,
                include_provenance=False,
            )
        except KeyError:
            return None

    def active_regional_arc(self) -> str:
        region = self._current_region_for_projection()
        return region.active_arc if region is not None else 'none'

    def active_regional_location(self) -> str | None:
        return _active_regional_location(self._current_region_for_projection())

    def _resolve_ordinary_region(self, *, include_provenance: bool = False) -> RegionalSnapshot | None:
        """Resolve validated regional state governing an ordinary (non-regional) transaction."""
        if getattr(self, '_active_region_stage', None) is not None or not hasattr(self, '_record'):
            return None
        from campaign_arcs import read_authoritative_region
        return read_authoritative_region(
            self,
            allow_legacy_fallback=True,
            include_provenance=include_provenance,
        )

    def _require_ordinary_intent_compatible(
        self,
        region: RegionalSnapshot | None,
        *,
        allow_hero_management: bool = False,
    ) -> None:
        if region is not None and region.active_arc != 'none' and not allow_hero_management:
            raise IntentError(
                f'Return to Castle Blackmarsh from the active {region.active_arc} regional arc '
                'before performing this action.'
            )

    def _build_candidate_record(self, work: Work) -> CampaignRecord:
        previous = self._record
        checkpoint_src = None if work.state.mode == 'explore' else work.checkpoint
        checkpoint = capture(*checkpoint_src) if checkpoint_src else None
        if work.state.mode == 'combat':
            if checkpoint is None:
                raise IntentError('combat_requires_durable_checkpoint')
            snapshot = checkpoint.model_copy(deep=True)
        else:
            snapshot = capture(work.state, work.rng.getstate())
        return CampaignRecord(
            id=previous.id,
            party_id=previous.party_id,
            party_name=previous.party_name,
            campaign_id=previous.campaign_id,
            packages=[row.model_copy() for row in previous.packages],
            migrations=list(previous.migrations),
            revision=work.state.revision,
            snapshot=snapshot,
            precombat=checkpoint,
            interrupted_combat=work.state.mode == 'combat',
            road_memory=(
                previous.road_memory.model_copy(deep=True)
                if previous.road_memory is not None
                else None
            ),
        )

    def _prepare_ordinary_region_with_record(self, work: Work) -> tuple[RegionalSnapshot | None, CampaignRecord | None]:
        """Resolve and validate the carried-over/imported regional snapshot plus candidate record."""
        current_region = self._resolve_ordinary_region(include_provenance=True)
        if current_region is None:
            return None, None
        candidate_region = current_region.with_revision(work.state.revision)
        if candidate_region.active_arc != 'none':
            allow_hero = bool(getattr(self, '_allow_active_arc_ordinary', False))
            allow_field = bool(getattr(self, '_allow_active_arc_field', False))
            before = self._work.state
            after = work.state
            if allow_field:
                if (
                    after.location != before.location
                    or after.mode != before.mode
                    or after.k1_factions != before.k1_factions
                ):
                    raise IntentError(
                        f'Return to Castle Blackmarsh from the active {candidate_region.active_arc} regional arc '
                        'before performing this action.'
                    )
                candidate_region = sync_active_region_from_state(after, candidate_region)
            elif (
                not allow_hero
                or after.location != before.location
                or after.elapsed_rounds != before.elapsed_rounds
                or after.party.currency_gp != before.party.currency_gp
                or after.mode != before.mode
                or after.k1_factions != before.k1_factions
                or after.k3_travel != before.k3_travel
            ):
                raise IntentError(
                    f'Return to Castle Blackmarsh from the active {candidate_region.active_arc} regional arc '
                    'before performing this action.'
                )
        candidate_record = self._build_candidate_record(work)
        try:
            validate_legacy_sidecar_consistency(candidate_record, candidate_region)
        except RecordUnavailable as exc:
            raise IntentError(
                f'Return to Castle Blackmarsh from the active {candidate_region.active_arc} regional arc '
                f'before performing this action ({exc}).'
            ) from exc
        return candidate_region, candidate_record

    def _prepare_ordinary_region_for_publish(self, work: Work) -> RegionalSnapshot | None:
        """Resolve and validate the carried-over/imported regional snapshot for an ordinary commit."""
        candidate_region, _ = self._prepare_ordinary_region_with_record(work)
        return candidate_region

    def _guard_no_active_regional_arc(self, expected_revision: int) -> None:
        with self._lock:
            if hasattr(self, '_record'):
                self.validate_revision_and_owner(expected_revision)
                region = self._resolve_ordinary_region(include_provenance=False)
                self._require_ordinary_intent_compatible(region, allow_hero_management=False)

    def _transaction(self, revision: int, mutate: Callable[[Work], None], **kwargs):
        with self._lock:
            checked_before_intent = False
            if getattr(self, '_active_region_stage', None) is None and hasattr(self, '_record'):
                if type(revision) is not int or revision != self._work.state.revision:
                    raise IntentError('stale_revision')
                self._before_intent()
                checked_before_intent = True
                if getattr(self, '_arc_combat', None) is not None:
                    raise IntentError('finish_active_arc_combat_first')
                region = self._resolve_ordinary_region(include_provenance=False)
                self._require_ordinary_intent_compatible(
                    region,
                    allow_hero_management=bool(getattr(self, '_allow_active_arc_ordinary', False)),
                )
            if checked_before_intent:
                self._skip_next_before_intent = True
            try:
                return super()._transaction(revision, mutate, **kwargs)
            finally:
                if checked_before_intent:
                    self._skip_next_before_intent = False

    def level_up(self, action, *, expected_revision: int):
        with self._allow_active_arc_hero_management():
            return super().level_up(action, expected_revision=expected_revision)

    def choose_spells(self, action, *, expected_revision: int):
        with self._allow_active_arc_hero_management():
            return super().choose_spells(action, expected_revision=expected_revision)

    def equip(self, hero: str, slot: str, item: str | None, *, expected_revision: int, preset: int = 0):
        with self._allow_active_arc_hero_management():
            return super().equip(hero, slot, item, expected_revision=expected_revision, preset=preset)

    def transfer_gear(self, sender: str, recipient: str, item: str, *, expected_revision: int, quality=None):
        with self._allow_active_arc_hero_management():
            return super().transfer_gear(sender, recipient, item, expected_revision=expected_revision, quality=quality)

    def light(self, operation: str, hero: str, item: str, *, expected_revision: int):
        with self._allow_active_arc_field_service():
            return super().light(operation, hero, item, expected_revision=expected_revision)

    def heal(self, hero: str, ability: str, target: str, *, expected_revision: int,
             slot_level: int | None = None):
        with self._allow_active_arc_field_service():
            return super().heal(hero, ability, target, expected_revision=expected_revision, slot_level=slot_level)

    def cast_utility(
        self,
        hero: str,
        spell: str,
        *,
        mode: str = "slot",
        target: str | None = None,
        confirmed: bool = False,
        expected_revision: int,
    ):
        from adventure.district_w4 import is_regional_utility_spell
        if is_regional_utility_spell(spell, mode):
            with self._allow_active_arc_field_service():
                return super().cast_utility(
                    hero,
                    spell,
                    mode=mode,
                    target=target,
                    confirmed=confirmed,
                    expected_revision=expected_revision,
                )
        return super().cast_utility(
            hero,
            spell,
            mode=mode,
            target=target,
            confirmed=confirmed,
            expected_revision=expected_revision,
        )

    def begin_quiet_cast(self, intent, *, expected_revision: int):
        self._guard_no_active_regional_arc(expected_revision)
        return super().begin_quiet_cast(intent, expected_revision=expected_revision)

    def begin_quiet_movement(self, intent, *, include_idle: bool = False, expected_revision: int):
        self._guard_no_active_regional_arc(expected_revision)
        return super().begin_quiet_movement(intent, include_idle=include_idle, expected_revision=expected_revision)

    def begin_object_round(self, action_id, operation, frame, *, confirmed: bool = False, expected_revision: int):
        self._guard_no_active_regional_arc(expected_revision)
        return super().begin_object_round(
            action_id, operation, frame, confirmed=confirmed, expected_revision=expected_revision
        )

    def _resolve_region_stage(self, work: Work) -> _StagedRegionCommit | None:
        stage: _StagedRegionCommit | None = getattr(self, '_active_region_stage', None)
        if stage is None:
            return None
        if not stage.region_resolved:
            candidate = stage.resolve_region(work)
            if candidate is not None:
                validated = validate_regional_snapshot(candidate)
                if validated.campaign_id != self._record.id:
                    raise CampaignConflict('Regional snapshot campaign_id must match campaign record id.')
                if validated.revision != work.state.revision:
                    raise CampaignConflict('Regional snapshot revision must match campaign record revision.')
                stage.resolved_region = validated
            else:
                stage.resolved_region = None
            if stage.arc_combat_specified and stage.resolve_arc_combat is not None:
                stage.resolved_arc_combat = stage.resolve_arc_combat()
            stage.region_resolved = True
        return stage

    def _transaction_with_region(
        self,
        revision: int,
        mutate: Callable[[Work], None],
        *,
        region: RegionalSnapshot | Callable[[Work], RegionalSnapshot | None] | None = None,
        arc_combat: Any = _UNSET,
        resolve_arc_combat: Callable[[], Any] | None = None,
        pre_commit: Callable[[Work, RegionalSnapshot | None], None] | None = None,
        resolve_live_checkpoint: Callable[[Work, CampaignRecord, RegionalSnapshot | None], Any] | None = None,
        rest_choice: bool = False,
        optional: bool = False,
        answers: list | None = None,
        resume: bool = False,
        revival_choice: bool = False,
    ):
        """Stage campaign Work, RNG, and RegionalSnapshot together; commit once with CAS.

        Publishes live `_work`, `_record`, `_player_notes`, and `_arc_combat`
        ONLY AFTER outgoing validation and the single SQLite transaction succeed.
        """
        with self._lock:
            if getattr(self, '_active_region_stage', None) is not None:
                raise IntentError('nested_regional_transaction')
            if arc_combat is not _UNSET and resolve_arc_combat is not None:
                raise ValueError('specify_at_most_one_arc_combat_source')
            if callable(region):
                resolve_region = region
            else:
                fixed_region = region
                resolve_region = lambda _work: fixed_region
            arc_combat_specified = arc_combat is not _UNSET or resolve_arc_combat is not None
            if arc_combat is not _UNSET:
                fixed_arc_combat = arc_combat
                arc_combat_resolver: Callable[[], Any] | None = lambda: fixed_arc_combat
            else:
                arc_combat_resolver = resolve_arc_combat
            stage = _StagedRegionCommit(
                resolve_region=resolve_region,
                arc_combat_specified=arc_combat_specified,
                resolve_arc_combat=arc_combat_resolver,
                pre_commit=pre_commit,
                resolve_live_checkpoint=resolve_live_checkpoint,
            )
            self._active_region_stage = stage
            try:
                view = self._transaction(
                    revision,
                    mutate,
                    rest_choice=rest_choice,
                    optional=optional,
                    answers=answers,
                    resume=resume,
                    revival_choice=revival_choice,
                )
                if stage.arc_combat_specified and stage.region_resolved and stage.resolved_arc_combat is not _UNSET:
                    self._arc_combat = stage.resolved_arc_combat
                    if stage.resolved_arc_combat is None:
                        self._arc_combat_live = None
                return view
            finally:
                self._active_region_stage = None

    def _stage_district_live_checkpoint(
        self,
        work: Work,
        record: CampaignRecord,
        published_region: RegionalSnapshot | None,
    ) -> tuple[Any | None, str | None]:
        """Build an optional district live checkpoint for atomic commit in `_before_publish` (TKT-126).

        Returns `(None, None)` during replay (`ReplayStore`), when autosave is off,
        when leaving combat (`explore` / `defeated`), or during regional combat.
        """
        if not hasattr(self._store, 'get_preferences'):
            return None, None
        if (
            work.state.mode != 'combat'
            or work.game is None
            or getattr(self, '_arc_combat', None) is not None
        ):
            return None, None
        pref_read = self._store.get_preferences(self.instance_id)
        if not pref_read.preferences.live_combat_autosave:
            return None, None
        origin = getattr(self, '_manual_origin', None)
        inflight = getattr(self, '_inflight_manual_event', None)
        if origin is None or inflight is None:
            return None, None
        import campaign_api_models as m
        from campaign_live_checkpoint import build_district_checkpoint_from_work
        from campaign_manual_saves import CombatEvent, IntentEvent

        request, generated = inflight
        event_cls = CombatEvent if isinstance(request, m.CombatRequest) else IntentEvent
        candidate_events = [
            *(getattr(self, '_manual_events', None) or ()),
            event_cls(request=request.model_copy(deep=True), identities=list(generated)),
        ]
        parent_cp_id = getattr(self, '_live_checkpoint_id', None)
        checkpoint = build_district_checkpoint_from_work(
            self,
            work,
            record,
            published_region,
            events=candidate_events,
            parent_checkpoint_id=parent_cp_id,
        )
        return checkpoint, parent_cp_id

    def _before_publish(self, work: Work) -> None:
        if not hasattr(self, '_record'):
            raise IntentError('campaign_requires_create_or_resume')
        self._require_definition()
        stage = self._resolve_region_stage(work)
        if stage is None and getattr(self, '_arc_combat', None) is not None:
            raise IntentError('finish_active_arc_combat_first')
        prepared = getattr(self, '_prepared_ordinary_publish', None)
        if stage is None:
            if prepared is not None and prepared[0] is work:
                ordinary_region, prebuilt_record = prepared[1], prepared[2]
            else:
                ordinary_region, prebuilt_record = self._prepare_ordinary_region_with_record(work)
        else:
            ordinary_region, prebuilt_record = None, None
        if stage is not None and stage.pre_commit is not None and not stage.pre_commit_ran:
            stage.pre_commit(work, stage.resolved_region)
            stage.pre_commit_ran = True
        previous = self._record
        if work.state.mode == 'explore':
            work.checkpoint = None  # Victory/explicit recovery retires the old rewind.
        record = prebuilt_record if prebuilt_record is not None else self._build_candidate_record(work)
        validate_snapshot(record.snapshot, self)
        if record.precombat:
            validate_snapshot(record.precombat, self)
        # Canonicalize the durable record through the same JSON schema validation the store applies
        # so `self._record` never diverges from `self._store.get(...)`, and normalize `int` movement
        # fields in-place on `work.state` without replacing `work.state` or string identities.
        record = CampaignStore._validated(record)
        if work.state.mode != 'combat':
            for u in work.state.party.units.values():
                if type(u.movement_max) is int:
                    u.movement_max = float(u.movement_max)
                if type(u.movement_remaining) is int:
                    u.movement_remaining = float(u.movement_remaining)
        published_region: RegionalSnapshot | None = None
        district_live_cp = None
        regional_cp = None
        if stage is not None and stage.resolved_region is not None:
            published_region = stage.resolved_region
            district_live_cp, parent_cp_id = self._stage_district_live_checkpoint(work, record, published_region)
            if hasattr(self._store, 'put_with_region'):
                if (
                    stage.resolve_live_checkpoint is not None
                    and hasattr(self._store, 'put_live_checkpoint')
                ):
                    regional_cp = stage.resolve_live_checkpoint(work, record, stage.resolved_region)
                    stage.resolved_live_checkpoint = regional_cp
                put_live_cp = regional_cp if regional_cp is not None else district_live_cp
                put_parent_cp_id = None if regional_cp is not None else parent_cp_id
                if put_live_cp is not None:
                    self._store.put_with_region(
                        record,
                        stage.resolved_region,
                        expected_revision=previous.revision,
                        live_checkpoint=put_live_cp,
                        parent_checkpoint_id=put_parent_cp_id,
                    )
                else:
                    self._store.put_with_region(
                        record,
                        stage.resolved_region,
                        expected_revision=previous.revision,
                    )
            else:
                self._store.put(record, expected_revision=previous.revision)
                self._store._staged_region = stage.resolved_region
        else:
            sync_ordinary_region = (
                ordinary_region is not None
                and ordinary_region.active_arc != 'none'
                and bool(getattr(self, '_allow_active_arc_field', False))
            )
            if ordinary_region is not None:
                published_region = ordinary_region
            elif (
                getattr(self, '_region_snapshot_revision', None) == previous.revision
                and getattr(self, '_region_snapshot', None) is not None
            ):
                published_region = self._region_snapshot.with_revision(record.revision)
            district_live_cp, parent_cp_id = self._stage_district_live_checkpoint(work, record, published_region)
            if sync_ordinary_region and hasattr(self._store, 'put_with_region'):
                self._store.put_with_region(
                    record,
                    ordinary_region,
                    expected_revision=previous.revision,
                )
            elif district_live_cp is not None:
                self._store.put(
                    record,
                    expected_revision=previous.revision,
                    live_checkpoint=district_live_cp,
                    parent_checkpoint_id=parent_cp_id,
                )
            else:
                self._store.put(record, expected_revision=previous.revision)
            if not hasattr(self._store, 'put_with_region'):
                if sync_ordinary_region:
                    self._store._staged_region = ordinary_region
                else:
                    existing_in_mem = getattr(self._store, '_staged_region', None)
                    if (
                        isinstance(existing_in_mem, RegionalSnapshot)
                        and existing_in_mem.campaign_id == record.id
                    ):
                        published_region = existing_in_mem.with_revision(record.revision)
                        self._store._staged_region = published_region
        # Nothing fallible follows the durable commit before the Work publication.
        self._record = record
        self._region_snapshot = (
            published_region.model_copy(deep=True) if published_region is not None else None
        )
        self._region_snapshot_revision = record.revision
        self._live_checkpoint_id = (
            district_live_cp.checkpoint_id
            if district_live_cp is not None and regional_cp is None
            else None
        )

    def _before_intent(self) -> None:
        if getattr(self, '_skip_next_before_intent', False):
            self._skip_next_before_intent = False
            return
        if not hasattr(self, '_record'):
            raise IntentError('campaign_requires_create_or_resume')
        if hasattr(self._store, 'get_revision_verified'):
            stored_revision = self._store.get_revision_verified(self.instance_id)
        else:
            stored_revision = self._store.get(self.instance_id).revision
        if stored_revision != self._record.revision:
            raise CampaignConflict('Campaign revision changed; reload before retrying.')
        self._require_definition()

    def pins(self) -> list[PackagePin]:
        """Current identities; the primary keeps its (assignable) historical fields."""
        primary = PackagePin(id=self.ir.id, version=self.ir.package_version,
                             fingerprint=fingerprint(self.ir, self.catalog, self.bindings))
        return [primary, *(pin(package) for package in self.packages[1:])]

    def _require_definition(self) -> None:
        if self.pins() != self._record.packages:
            raise RecordUnavailable('campaign_package_changed: original save preserved')
        for name in TABLES:
            if getattr(self, name) != {row.id: row for row in getattr(self.program, name)}:
                raise RecordUnavailable('campaign_package_index_changed: original save preserved')
        if self.texts != {row.id: row for p in self.packages for row in p.catalog.assets}:
            raise RecordUnavailable('campaign_text_index_changed: original save preserved')

    def saved_record(self) -> CampaignRecord:
        """Read checkpoint evidence; never serializes a live arena/pending closure."""
        with self._lock:
            return self._record.model_copy(deep=True)

    def saved_region(self) -> RegionalSnapshot | None:
        """Read the authoritative regional snapshot bound to this session's revision (or staged probe)."""
        with self._lock:
            if hasattr(self, '_staged_region'):
                staged = self._staged_region
                return staged.model_copy(deep=True) if staged is not None else None
            store = getattr(self, '_store', None)
            if store is None or not hasattr(self, '_record'):
                return None
            session_rev = self._record.revision
            if hasattr(store, 'get_with_region'):
                durable_record, durable_region = store.get_with_region(self.instance_id)
                if durable_record.revision != session_rev:
                    if getattr(self, '_region_snapshot_revision', None) == session_rev:
                        cached = getattr(self, '_region_snapshot', None)
                        return cached.model_copy(deep=True) if cached is not None else None
                    raise CampaignConflict('Campaign revision changed; reload before retrying.')
                if durable_region is not None:
                    return durable_region
                if getattr(self, '_region_snapshot_revision', None) == session_rev:
                    cached = getattr(self, '_region_snapshot', None)
                    return cached.model_copy(deep=True) if cached is not None else None
                return None
            if hasattr(store, 'get_region'):
                region = store.get_region(self.instance_id)
                if region is not None and region.revision != session_rev:
                    raise CampaignConflict('Campaign revision changed; reload before retrying.')
                return region
            staged = getattr(store, '_staged_region', None)
            if isinstance(staged, RegionalSnapshot) and staged.campaign_id == self.instance_id:
                if staged.revision != session_rev:
                    raise CampaignConflict('Campaign revision changed; reload before retrying.')
                return staged.model_copy(deep=True)
            return None

    def site_histories(self) -> list[SiteHistory]:
        with self._lock:
            state = self._work.state
            rows = []
            for site in self.program.sites:
                locations = {loc.id for loc in self.program.locations if loc.site == site.id}
                rows.append(SiteHistory(id=site.id, source_key=site.source_key,
                    campaign_instance_id=state.instance_id, party_id=self.party_id,
                    active=state.location in locations,
                    known_locations=state.known_locations & locations,
                    visited_locations=state.visited_locations & locations,
                    actors={a.id: state.actor_outcomes[a.id] for a in self.program.actors if a.location in locations},
                    encounters={e.id: state.encounters[e.id] for e in self.program.encounters
                                if e.location in locations},
                    sources={s.id: state.sources[s.id].model_copy(deep=True)
                             for s in self.program.item_sources if s.location in locations},
                    caches={c.id: state.caches[c.id].model_copy(deep=True)
                            for c in self.program.caches if c.location in locations}))
            return rows
