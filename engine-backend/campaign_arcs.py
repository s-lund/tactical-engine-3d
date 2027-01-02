"""Campaign-integrated Blackmarsh L5+ regional arcs unified via `RegionalArcRegistry` (R6 Task A4a).

Preserves `CURRENT_SCHEMA = 13` and all frozen historical package pins (`opening`,
`undercastle@3`, `lower_works`, `blackmarsh_botanical@1`) while syncing real party
HP, `hp_max_reduction`, XP, gold, elapsed rounds, Schema-13 `k1_factions` & `k3_travel`
ledgers, and live 3D `GameSession` tactical combat into normal Blackmarsh campaigns
through the five registered regional arc adapters (`borders`, `legacy`, `raven`,
`vasan`, `smoking_bay`).

Hard constraints respected:
- All synced Blackmarsh L5+ combatant sprites (`troll`, `ochre_jelly`, `black_pudding`,
  `darkheart_wraith`, `wraith`, `coven_warlock`) spawn natively on the 3D battle map.
- `rumor.bm.10` and `rumor.bm.13` remain strictly FALSE (never promoted to `verified_true`).
- Zero SRD 5.2 creature downscaling; Legacy Slice 2 (`0913` deeper Undercastle) stays deferred.
- All rules grounded exclusively in `rules/SRD_CC_v5.2.pdf` (attribution in `NOTICE`).
"""
from __future__ import annotations

from contextlib import closing, contextmanager
from fast_copy import deepcopy
from dataclasses import dataclass
import hashlib
import json
from pathlib import Path
import random
import sqlite3
from typing import Any, Callable, Literal

from pydantic import BaseModel, ConfigDict, Field, ValidationError

import gear
from adventure import district_services as services
from adventure.campaign import REGION_ARC_COMBAT_UNCHANGED, create_campaign_branch_with_region
from adventure.campaign_regions import (
    RegionalSnapshot,
    RegionMigrationProvenance,
    read_legacy_arc_sidecar_snapshot,
    validate_legacy_sidecar_consistency,
    validate_shared_ledgers,
)
from adventure.campaign_store import CampaignConflict, CampaignStore
from storage_records import RecordUnavailable
from adventure.k1_factions import (
    BLACKMARSH_ALL_KNOWLEDGE,
    BLACKMARSH_BASELINE_KNOWLEDGE,
    BLACKMARSH_CASTLE_INTRIGUE_FACTIONS,
    BLACKMARSH_CASTLE_INTRIGUE_KNOWLEDGE,
    BLACKMARSH_DRAGON_MOUNTAIN_KNOWLEDGE,
    BLACKMARSH_FACTIONS,
    BLACKMARSH_GREYWOODS_SHIRE_FACTIONS,
    BLACKMARSH_GREYWOODS_SHIRE_KNOWLEDGE,
    BLACKMARSH_NORTHEAST_WILDS_KNOWLEDGE,
    BLACKMARSH_OSTROBARD_KNOWLEDGE,
    BLACKMARSH_SOUTHERN_FRONTIER_KNOWLEDGE,
    BLACKMARSH_WESTERN_WILDS_FACTIONS,
    BLACKMARSH_WESTERN_WILDS_KNOWLEDGE,
    FactionStanding,
    KnowledgeEntry,
    initialize_faction_ledger,
    tier_for_reputation,
)
from adventure.k3_travel import (
    BLACKMARSH_ALL_LARGE_FORCES,
    BLACKMARSH_BASELINE_LARGE_FORCES,
    BLACKMARSH_BORDERS_CLOCKS,
    BLACKMARSH_BORDERS_SIGNALS,
    BLACKMARSH_CASTLE_INTRIGUE_CLOCKS,
    BLACKMARSH_CASTLE_INTRIGUE_LARGE_FORCES,
    BLACKMARSH_DRAGON_MOUNTAIN_CLOCKS,
    BLACKMARSH_GREYWOODS_SHIRE_CLOCKS,
    BLACKMARSH_GREYWOODS_SHIRE_LARGE_FORCES,
    BLACKMARSH_NORTHEAST_WILDS_CLOCKS,
    BLACKMARSH_NORTHEAST_WILDS_LARGE_FORCES,
    BLACKMARSH_OSTROBARD_CLOCKS,
    BLACKMARSH_RAVEN_CLOCKS,
    BLACKMARSH_SMOKING_BAY_CLOCKS,
    BLACKMARSH_SOUTHERN_FRONTIER_CLOCKS,
    BLACKMARSH_SOUTHERN_FRONTIER_LARGE_FORCES,
    BLACKMARSH_VASAN_CLOCKS,
    BLACKMARSH_WESTERN_WILDS_CLOCKS,
    BLACKMARSH_WESTERN_WILDS_LARGE_FORCES,
    AwayClockState,
    LargeForceState,
    initialize_travel_ledger,
)
from campaign_arc_contract import (
    ArcCombatResultInput,
    ArcCombatSetup,
    ArcCommandRequest,
    ArcEntryRequest,
    ArcLaunchIntentSpec,
    ArcName,
    ArcProjectionOutcome,
    ArcProjectionRequest,
    ArcResourceDelta,
    ArcSettlementOutcome,
    ArcSharedResources,
    ArcSliceSnapshot,
    RegionalArcAdapter,
    RegionalArcRegistry,
)
from campaign_arcs_borders import (
    BORDERS_MAP_URL,
    BORDERS_PORTRAITS,
    BORDERS_SCENES,
    build_borders_adapter,
)
from campaign_arcs_legacy import (
    LEGACY_LOCATION_NAMES,
    LEGACY_MAP_URL,
    LEGACY_PORTRAITS,
    LEGACY_SCENES,
    build_legacy_adapter,
)
from campaign_arcs_raven import (
    RAVEN_HQ_MAP_URL,
    RAVEN_LOCATION_NAMES,
    RAVEN_MAP_URL,
    RAVEN_PORTRAITS,
    RAVEN_SCENES,
    build_raven_adapter,
)
from campaign_arc_scenery import regional_formation, regional_obstacles
from campaign_arcs_smoking_bay import (
    SMOKING_BAY_MAP_URL,
    SMOKING_BAY_PORTRAITS,
    SMOKING_BAY_SCENES,
    build_smoking_bay_adapter,
)
from campaign_arcs_ostrobard import (
    OSTROBARD_MAP_URL,
    OSTROBARD_PORTRAITS,
    OSTROBARD_SCENES,
    build_ostrobard_adapter,
)
from campaign_arcs_dragon_mountain import (
    DRAGON_MOUNTAIN_MAP_URL,
    DRAGON_MOUNTAIN_PORTRAITS,
    DRAGON_MOUNTAIN_SCENES,
    build_dragon_mountain_adapter,
)
from campaign_arcs_western_wilds import (
    WESTERN_WILDS_MAP_URL,
    WESTERN_WILDS_PORTRAITS,
    WESTERN_WILDS_SCENES,
    build_western_wilds_adapter,
)
from campaign_arcs_southern_frontier import (
    SOUTHERN_FRONTIER_MAP_URL,
    SOUTHERN_FRONTIER_PORTRAITS,
    SOUTHERN_FRONTIER_SCENES,
    build_southern_frontier_adapter,
)
from campaign_arcs_greywoods_shire import (
    GREYWOODS_SHIRE_MAP_URL,
    GREYWOODS_SHIRE_PORTRAITS,
    GREYWOODS_SHIRE_SCENES,
    build_greywoods_shire_adapter,
)
from campaign_arcs_northeast_wilds import (
    NORTHEAST_WILDS_MAP_URL,
    NORTHEAST_WILDS_PORTRAITS,
    NORTHEAST_WILDS_SCENES,
    build_northeast_wilds_adapter,
)
from campaign_arcs_castle_intrigue import (
    CASTLE_INTRIGUE_MAP_URL,
    CASTLE_INTRIGUE_PORTRAITS,
    CASTLE_INTRIGUE_SCENES,
    build_castle_intrigue_adapter,
)
from campaign_arcs_vasan import (
    VASAN_MAP_URL,
    VASAN_PORTRAITS,
    VASAN_SCENES,
    build_vasan_adapter,
)
from adventure.resources import arena_copy, durable_copy, stand_outside_combat
from consumables import ConsumableStock
from deployment import deployment_origin, party_spawn_slots
from game import GameSession
from models import Unit, Vec3
from srd.carried_light import projection
from srd.creatures_borders import (
    BORDERS_BLOCKS,
    BORDERS_BY_ID,
    BORDERS_STANDIN_KINDS,
    apply_borders_block,
)
from srd.creatures_legacy import (
    LEGACY_BY_ID,
    LEGACY_STANDIN_KINDS,
    apply_legacy_block,
    resolve_legacy_creature,
)
from srd.creatures_raven import (
    RAVEN_BY_ID,
    RAVEN_EXACT_BLOCKS,
    RAVEN_PHASE1_KINDS,
    apply_raven_block,
)
from srd.monsters import BLOCKS, apply_block
from srd.monsters_v5 import V5_BLOCKS, V5_KINDS, apply_v5_block
from srd.sheets import SHEETS, apply_sheet


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


# ---------------------------------------------------------------------------
# Hub Locations
# ---------------------------------------------------------------------------

CASTLE_HUB_LOCATIONS: frozenset[str] = frozenset({
    "loc.bm.harbor",
    "loc.bm.temple",
    "loc.bm.inn",
    "loc.bm.market",
    "loc.bm.hall",
    "loc.bmu.gate",
})

# ---------------------------------------------------------------------------
# Durable Sidecar Store (Schema-13 Safe, Survives Restart & Manual-Save Branch)
# ---------------------------------------------------------------------------


class StoredArcRecord(_Strict):
    active_arc: Literal["none", "borders", "legacy", "raven", "vasan", "smoking_bay", "ostrobard", "dragon_mountain", "western_wilds", "southern_frontier", "greywoods_shire", "northeast_wilds", "castle_intrigue"] = "none"
    borders_slice: Literal["slice1", "slice2"] | None = None
    borders_json: str | None = None
    borders_messages: list[str] = Field(default_factory=list)
    legacy_json: str | None = None
    legacy_messages: list[str] = Field(default_factory=list)
    raven_slice: Literal["slice1", "slice2"] | None = None
    raven_json: str | None = None
    raven_messages: list[str] = Field(default_factory=list)
    raven_shared_consumables: dict[str, int] = Field(default_factory=dict)
    vasan_slice: Literal["slice1", "slice2"] | None = None
    vasan_json: str | None = None
    vasan_messages: list[str] = Field(default_factory=list)
    smoking_bay_slice: Literal["slice1", "slice2"] | None = None
    smoking_bay_json: str | None = None
    smoking_bay_messages: list[str] = Field(default_factory=list)
    ostrobard_slice: Literal["slice1", "slice2"] | None = None
    ostrobard_json: str | None = None
    ostrobard_messages: list[str] = Field(default_factory=list)
    dragon_mountain_slice: Literal["slice1", "slice2"] | None = None
    dragon_mountain_json: str | None = None
    dragon_mountain_messages: list[str] = Field(default_factory=list)
    western_wilds_slice: Literal["slice1", "slice2"] | None = None
    western_wilds_json: str | None = None
    western_wilds_messages: list[str] = Field(default_factory=list)
    southern_frontier_slice: Literal["slice1", "slice2"] | None = None
    southern_frontier_json: str | None = None
    southern_frontier_messages: list[str] = Field(default_factory=list)
    greywoods_shire_slice: Literal["slice1", "slice2"] | None = None
    greywoods_shire_json: str | None = None
    greywoods_shire_messages: list[str] = Field(default_factory=list)
    northeast_wilds_slice: Literal["slice1", "slice2"] | None = None
    northeast_wilds_json: str | None = None
    northeast_wilds_messages: list[str] = Field(default_factory=list)
    castle_intrigue_slice: Literal["slice1", "slice2"] | None = None
    castle_intrigue_json: str | None = None
    castle_intrigue_messages: list[str] = Field(default_factory=list)


class ArcPlaybackConflict(CampaignConflict):
    """A regional combat playback acknowledgment no longer matches the live arena."""


@dataclass
class RegionalLiveStream:
    """In-memory replayable event stream owned by an active staged regional arena (TKT-127).

    Kept completely separate from district `_manual_events` so regional actions
    never inject synthetic events into district manual-save history.
    """

    origin: Any
    origin_region: RegionalSnapshot
    events: list[Any]
    parent_checkpoint_id: str | None = None


@contextmanager
def _capture_identities():
    """Capture runtime_ids generated in this block without clobbering an active outer context."""
    import runtime_ids

    active = runtime_ids._ids.get()
    if active is not None:
        buf, _ = active
        start = len(buf)
        captured: list[str] = []
        yield captured
        captured.extend(buf[start:])
        return
    with runtime_ids.identities() as generated:
        yield generated


class ArcStore:
    """Legacy sidecar reader & Wave-3 manual-save bridge (no live runtime writes).

    Live regional progress is owned atomically by `CampaignStore` (`campaigns.sqlite3`).
    `ArcStore.get(...)` strictly reads `campaign_arcs.sqlite3` read-only without
    creating or mutating the file. `ArcStore.copy(...)` bridges unmodified
    `campaign_manual_saves.py` during Wave 3 before P3 removes sidecar copies.
    """

    def __init__(self, root: Path) -> None:
        self.root = Path(root)
        self.path = self.root / "campaign_arcs.sqlite3"

    @staticmethod
    def _ensure_table(db: sqlite3.Connection) -> None:
        db.execute(
            "CREATE TABLE IF NOT EXISTS arc_states ("
            "owner_id TEXT PRIMARY KEY, "
            "payload TEXT NOT NULL)"
        )

    def _read_raw_readonly(self, owner_id: str) -> str | None:
        if not self.path.is_file():
            return None
        uri = f"{self.path.resolve().as_uri()}?mode=ro"
        with closing(sqlite3.connect(uri, uri=True)) as db:
            table = db.execute(
                "SELECT 1 FROM sqlite_master WHERE type='table' AND name='arc_states'"
            ).fetchone()
            if table is None:
                return None
            row = db.execute(
                "SELECT payload FROM arc_states WHERE owner_id=?",
                (owner_id,),
            ).fetchone()
        return str(row[0]) if row is not None else None

    def get(self, owner_id: str) -> StoredArcRecord:
        raw = self._read_raw_readonly(owner_id)
        if raw is None:
            return StoredArcRecord()
        return StoredArcRecord.model_validate_json(raw)

    def put(self, owner_id: str, record: StoredArcRecord) -> None:
        self.root.mkdir(parents=True, exist_ok=True)
        with closing(sqlite3.connect(self.path)) as db:
            self._ensure_table(db)
            db.execute(
                "INSERT OR REPLACE INTO arc_states (owner_id, payload) VALUES (?, ?)",
                (owner_id, record.model_dump_json()),
            )
            db.commit()

    def copy(self, src_owner_id: str, dst_owner_id: str) -> None:
        payload: str | None = None
        # Wave-3 transitional bridge for unmodified `campaign_manual_saves.py`
        # (retired by P3 in Wave 4): prefer authoritative `CampaignStore` regional
        # progress when present, falling back read-only to legacy `campaign_arcs.sqlite3`.
        campaigns_db = self.root / "campaigns.sqlite3"
        if campaigns_db.is_file():
            try:
                region = CampaignStore(self.root).get_region(src_owner_id)
            except KeyError:
                region = None
            if region is not None:
                payload = region.to_stored_arc_json()
        if payload is None:
            payload = self._read_raw_readonly(src_owner_id)
        if payload is not None:
            self.root.mkdir(parents=True, exist_ok=True)
            with closing(sqlite3.connect(self.path)) as db:
                self._ensure_table(db)
                db.execute(
                    "INSERT OR REPLACE INTO arc_states (owner_id, payload) VALUES (?, ?)",
                    (dst_owner_id, payload),
                )
                db.commit()


def _store_root(session) -> Path:
    explicit = getattr(session, "_arc_store_root", None)
    if explicit is not None:
        return Path(explicit)
    store = getattr(session, "_store", None)
    if store is not None and hasattr(store, "path"):
        return Path(store.path).parent
    from persist import get_store
    return get_store().root


def _legacy_store_root(session) -> Path | None:
    explicit = getattr(session, "_arc_store_root", None)
    if explicit is not None:
        return Path(explicit)
    store = getattr(session, "_store", None)
    if store is not None:
        if hasattr(store, "path"):
            return Path(store.path).parent
        return None
    return None


def _arc_store(session) -> ArcStore:
    return ArcStore(_store_root(session))


def read_legacy_arc_record(root: Path, owner_id: str) -> tuple[StoredArcRecord | None, str | None]:
    """Read one legacy `campaign_arcs.sqlite3` row strictly read-only (exported for P3)."""
    arc_store = ArcStore(root)
    try:
        raw = arc_store._read_raw_readonly(owner_id)
    except sqlite3.DatabaseError as exc:
        raise RecordUnavailable(
            f"{arc_store.path.name}: legacy regional database is damaged or unavailable; records were preserved."
        ) from exc
    if raw is None:
        return None, None
    try:
        stored = StoredArcRecord.model_validate_json(raw)
    except (ValueError, ValidationError) as exc:
        raise RecordUnavailable(
            f"{arc_store.path.name}: legacy regional record is damaged or incompatible; records were preserved."
        ) from exc
    sha256 = hashlib.sha256(arc_store.path.read_bytes()).hexdigest()
    return stored, sha256


def read_authoritative_region(
    session,
    *,
    allow_legacy_fallback: bool = True,
    include_provenance: bool = False,
) -> RegionalSnapshot | None:
    """Resolve the authoritative `RegionalSnapshot` bound to `session`'s revision (exported for P2/P3/P4).

    Precedence:
    1. Staged pre-commit probe override (`session._staged_region`) when attached.
    2. Single-snapshot `(durable_record, durable_region)` from `CampaignStore.get_with_region`
       (or `ReplayStore`):
       - When `durable_record.revision == session_rev`: returns `durable_region`, or falls back
         strictly read-only to `campaign_arcs.sqlite3` if `durable_region is None`.
       - When `durable_record.revision != session_rev` (normal concurrent write by another session):
         never mixes revisions and never reports `RecordUnavailable`; returns the session's
         revision-bound `_region_snapshot` if captured at `session_rev`, or raises `CampaignConflict`.
    3. Read-only fallback to legacy `campaign_arcs.sqlite3` when no store is attached — never
       creates, mutates, or deletes `campaign_arcs.sqlite3`.
    """
    if hasattr(session, "_staged_region"):
        staged = session._staged_region
        return staged.model_copy(deep=True) if staged is not None else None

    instance_id = getattr(session, "instance_id", None)
    if not instance_id:
        return None

    record = getattr(session, "_record", None)
    session_rev = int(record.revision) if record is not None else int(session.state.revision)

    store = getattr(session, "_store", None)
    if store is not None:
        if hasattr(store, "get_revision_and_region"):
            durable_rev, durable_region = store.get_revision_and_region(instance_id)
            if durable_rev != session_rev:
                if getattr(session, "_region_snapshot_revision", None) == session_rev:
                    cached = getattr(session, "_region_snapshot", None)
                    if cached is None:
                        return None
                    if not include_provenance and cached.provenance is not None:
                        return cached.model_copy(deep=True, update={"provenance": None})
                    return cached.model_copy(deep=True)
                raise CampaignConflict("Campaign revision changed; reload before retrying.")
            if durable_region is not None:
                return durable_region
        elif hasattr(store, "get_with_region"):
            durable_record, durable_region = store.get_with_region(instance_id)
            if durable_record.revision != session_rev:
                if getattr(session, "_region_snapshot_revision", None) == session_rev:
                    cached = getattr(session, "_region_snapshot", None)
                    if cached is None:
                        return None
                    if not include_provenance and cached.provenance is not None:
                        return cached.model_copy(deep=True, update={"provenance": None})
                    return cached.model_copy(deep=True)
                raise CampaignConflict("Campaign revision changed; reload before retrying.")
            if durable_region is not None:
                return durable_region
        elif hasattr(store, "get_region"):
            region = store.get_region(instance_id)
            if region is not None:
                if region.revision != session_rev:
                    raise CampaignConflict("Campaign revision changed; reload before retrying.")
                return region
        else:
            staged_in_store = getattr(store, "_staged_region", None)
            if isinstance(staged_in_store, RegionalSnapshot) and staged_in_store.campaign_id == instance_id:
                if staged_in_store.revision != session_rev:
                    raise CampaignConflict("Campaign revision changed; reload before retrying.")
                return staged_in_store.model_copy(deep=True)

    if not allow_legacy_fallback:
        return None

    root = _legacy_store_root(session)
    if root is None:
        return None
    snapshot = read_legacy_arc_sidecar_snapshot(
        root,
        instance_id,
        campaign_id=instance_id,
        revision=session_rev,
        source="legacy_arc_sidecar",
    )
    if snapshot is None:
        return None
    if record is not None and record.revision == session_rev:
        validate_legacy_sidecar_consistency(record, snapshot)
    if not include_provenance:
        return snapshot.model_copy(update={"provenance": None})
    return snapshot


def _load_working_arc_record(session) -> tuple[StoredArcRecord, RegionMigrationProvenance | None]:
    region = read_authoritative_region(session, allow_legacy_fallback=True, include_provenance=True)
    if region is None:
        return StoredArcRecord(), None
    # Validate live work before seeding defaults or syncing it over a parked copy.
    try:
        validate_shared_ledgers(session._work.state, region)
    except ValueError as exc:
        raise RecordUnavailable("Regional ledgers are incomplete; records were preserved.") from exc
    return StoredArcRecord.model_validate(region.to_stored_arc_dict()), region.provenance


def _read_stored_arc_for_projection(session) -> StoredArcRecord:
    region = read_authoritative_region(session, allow_legacy_fallback=True, include_provenance=False)
    if region is None:
        return StoredArcRecord()
    return StoredArcRecord.model_validate(region.to_stored_arc_dict())


# ---------------------------------------------------------------------------
# Backend-Authoritative Projection Models (Dumb Frontend Renders Directly)
# ---------------------------------------------------------------------------


class ArcOptionView(_Strict):
    id: str
    arc: Literal["borders", "legacy", "raven", "vasan", "smoking_bay", "ostrobard", "dragon_mountain", "western_wilds", "southern_frontier", "greywoods_shire", "northeast_wilds", "castle_intrigue"]
    slice: Literal["slice1", "slice2"]
    title: str
    subtitle: str
    level_band: list[int]
    map_url: str
    started: bool = False
    active: bool = False
    launch_intent: ArcLaunchIntentSpec | None = None


class ArcPortraitView(_Strict):
    id: str
    name: str
    role: str
    url: str


class ArcActionButton(_Strict):
    id: str
    label: str
    detail: str | None = None
    arc: Literal["hub", "borders", "legacy", "raven", "vasan", "smoking_bay", "ostrobard", "dragon_mountain", "western_wilds", "southern_frontier", "greywoods_shire", "northeast_wilds", "castle_intrigue"]
    method: str
    params: dict[str, Any] = Field(default_factory=dict)
    enabled: bool = True
    reason: str | None = None
    category: str = "action"
    variant: Literal["default", "combat", "travel", "primary", "warning"] = "default"


class ArcFactionRow(_Strict):
    faction_id: str
    name: str
    leader: str | None
    reputation: int
    tier: str
    price_multiplier: float
    known: bool


class ArcKnowledgeRow(_Strict):
    knowledge_id: str
    summary: str
    status: str
    canonical_truth: str
    evidence_note: str | None = None


class ArcWitnessReportRow(_Strict):
    report_id: str
    subject_id: str
    recipient_faction: str
    stance: str
    filed_round: int


class ArcClockRow(_Strict):
    clock_id: str
    label: str
    status: str
    elapsed_rounds: int
    deadline_rounds: int
    stage: int
    max_stages: int
    stages_fired: list[str] = Field(default_factory=list)


class ArcSignalRow(_Strict):
    signal_id: str
    origin_hex: str
    status: str
    relay_destinations: list[str]
    arrived_destinations: list[str]


class ArcLargeForceRow(_Strict):
    force_id: str
    nominal_force_size: int
    completed_stages: list[str]
    morale_disruption: int
    signal_warned: bool
    resolved: bool
    outcome: str | None = None


class ArcCampStatus(_Strict):
    rations_days: int
    water_days: int
    tiny_hut_active: bool
    rope_trick_active: bool
    alarm_active: bool
    alarm_mode: str | None = None
    goodberries_available: int
    create_food_active: bool
    last_camp_shelter: str | None = None
    last_camp_note: str | None = None


class ArcShutterRow(_Strict):
    shutter_id: str
    location: str
    opened: bool
    dc: int
    heroes_on_cooldown: list[str] = Field(default_factory=list)


class ArcScrollRow(_Strict):
    spell_id: str
    label: str
    price_gp: int
    stock: int
    eligible_heroes: list[str] = Field(default_factory=list)


class BordersArcView(_Strict):
    slice: Literal["slice1", "slice2"]
    location_id: str
    location_name: str
    description: str
    scene_url: str
    map_url: str
    portraits: list[ArcPortraitView]
    party_xp: int
    party_gp: int
    elapsed_rounds: int
    quests: dict[str, str]
    encounters: dict[str, str]
    factions: list[ArcFactionRow]
    knowledge: list[ArcKnowledgeRow]
    witness_reports: list[ArcWitnessReportRow]
    clocks: list[ArcClockRow]
    signals: list[ArcSignalRow]
    large_forces: list[ArcLargeForceRow]
    camp: ArcCampStatus
    travel_legs: list[ArcActionButton]
    local_exits: list[ArcActionButton]
    actions: list[ArcActionButton]
    messages: list[str]
    can_advance_slice2: bool = False


class LegacyArcView(_Strict):
    location_id: str
    location_name: str
    description: str
    scene_url: str
    map_url: str
    portraits: list[ArcPortraitView]
    party_xp: int
    party_gp: int
    clock_rounds: int
    quests: dict[str, str]
    encounters: dict[str, str]
    rumor13_status: str
    coven_ward_boon: bool
    coven_ward_consumed: bool
    active_ward_encounter: str | None = None
    shutters: list[ArcShutterRow]
    scroll_shop: list[ArcScrollRow]
    restoration_needed_heroes: list[dict[str, Any]]
    local_exits: list[ArcActionButton]
    actions: list[ArcActionButton]
    messages: list[str]


class RavenArcView(_Strict):
    slice: Literal["slice1", "slice2"]
    location_id: str
    location_name: str
    description: str
    scene_url: str
    map_url: str
    portraits: list[ArcPortraitView]
    party_xp: int
    party_gp: int
    clock_rounds: int
    quests: dict[str, str]
    encounters: dict[str, str]
    rumor12_status: str
    hydra_drive_status: str
    hydra_drive_elapsed_rounds: int
    hydra_drive_deadline_rounds: int
    ostrobards_standing: int
    raven_standing: int
    fact_hydra_drive_broken: bool
    fact_rinisar_split: bool
    fact_hydra_sealed: bool
    slave_revolt_tier: int = 0
    active_hq_levers: int = 0
    kinkaris_resolution: str = "unresolved"
    kinkaris_skimming_known: bool = False
    bateaters_halted: bool = False
    bloodcrushers_halted: bool = False
    suduk_allied: bool = False
    raven_council_split: bool = False
    observations: list[str]
    documents_collected: list[str]
    documents_delivered: list[str]
    shared_consumables: dict[str, int]
    factions: list[ArcFactionRow]
    knowledge: list[ArcKnowledgeRow]
    clocks: list[ArcClockRow]
    travel_legs: list[ArcActionButton]
    actions: list[ArcActionButton]
    messages: list[str]
    can_advance_slice2: bool = False


class VasanArcView(_Strict):
    """Vasan Succession & Coastal Conflict (L6–10) campaign workspace (campaign_arcs_vasan.py)."""

    slice: Literal["slice1", "slice2"]
    title: str
    location_id: str
    location_name: str
    description: str
    scene_url: str
    map_url: str
    portraits: list[ArcPortraitView]
    party_xp: int
    party_gp: int
    elapsed_rounds: int
    rations_days: int
    quests: dict[str, str]
    succession_outcome: str
    grain_pledge: str
    npc_status: dict[str, str]
    signet_status: str
    omens_read: list[str]
    factions: list[ArcFactionRow]
    knowledge: list[ArcKnowledgeRow]
    clocks: list[ArcClockRow]
    large_forces: list[ArcLargeForceRow]
    travel_legs: list[ArcActionButton]
    actions: list[ArcActionButton]
    messages: list[str]
    ending_text: str | None = None
    can_advance_slice2: bool = False


class SmokingBayArcView(_Strict):
    """Smoking Bay Exploration & Viz (L8–12) campaign workspace (campaign_arcs_smoking_bay.py)."""

    slice: Literal["slice1", "slice2"]
    title: str
    location_id: str
    location_name: str
    hex_code: str
    depth_feet: int
    description: str
    scene_url: str
    map_url: str
    portraits: list[ArcPortraitView]
    party_xp: int
    party_gp: int
    elapsed_rounds: int
    viz_total: int
    viz_by_form: dict[str, int]
    viz_club_member: bool
    viz_club_invited: bool
    pillars_infused: int
    pillar_tier_title: str
    water_breathing_active: bool
    dive_warnings: list[str]
    lunar_phase: str
    lunar_illumination_pct: int
    is_full_moon: bool
    days_until_full_moon: int
    campaign_day: int
    site_status: dict[str, str]
    factions: list[ArcFactionRow]
    knowledge: list[ArcKnowledgeRow]
    clocks: list[ArcClockRow]
    travel_legs: list[ArcActionButton]
    actions: list[ArcActionButton]
    messages: list[str]


class OstrobardArcView(_Strict):
    """Ostrobard Heartland & Dragonbane (L5–10) campaign workspace (campaign_arcs_ostrobard.py)."""

    slice: Literal["slice1", "slice2"]
    title: str
    location_id: str
    location_name: str
    hex_code: str
    description: str
    scene_url: str
    map_url: str
    portraits: list[ArcPortraitView]
    party_xp: int
    party_gp: int
    elapsed_rounds: int
    rations_days: int
    supply_stock: dict[str, int]
    pyrocantha_armed: bool
    feather_charm_armed: bool
    camden_cold_iron_forged: bool
    dragonbane_volley_enlisted: bool
    roc_distraction_active: bool
    tourney_rumor_refuted: bool
    muncaester_ledger_available: bool
    site_status: dict[str, str]
    factions: list[ArcFactionRow]
    knowledge: list[ArcKnowledgeRow]
    clocks: list[ArcClockRow]
    travel_legs: list[ArcActionButton]
    actions: list[ArcActionButton]
    messages: list[str]
    ending_text: str | None = None
    can_advance_slice2: bool = False


class DragonMountainArcView(_Strict):
    """Dragon Alliances & the Mountain (L10–12) campaign workspace (campaign_arcs_dragon_mountain.py)."""

    slice: Literal["slice1", "slice2"]
    title: str
    location_id: str
    location_name: str
    hex_code: str
    description: str
    scene_url: str
    map_url: str
    portraits: list[ArcPortraitView]
    party_xp: int
    party_gp: int
    elapsed_rounds: int
    rations_days: int
    viz_collected: int
    supply_stock: dict[str, int]
    fire_resistance_armed: bool
    anchor_bolts_armed: bool
    dragon_scale_ward_owned: bool
    naomi_tide_chart_owned: bool
    slopes_1309_ascended: bool
    slopes_1309_ascent_method: str
    riddle_06_refuted: bool
    raven_cipher_known: bool
    fallen_dragon_known: bool
    sapphire_bond_known: bool
    site_status: dict[str, str]
    factions: list[ArcFactionRow]
    knowledge: list[ArcKnowledgeRow]
    clocks: list[ArcClockRow]
    travel_legs: list[ArcActionButton]
    actions: list[ArcActionButton]
    messages: list[str]
    ending_text: str | None = None
    can_advance_slice2: bool = False


class WesternWildsArcView(_Strict):
    """Western Wilds & Oldan Hold (L6–11) campaign workspace (campaign_arcs_western_wilds.py)."""

    slice: Literal["slice1", "slice2"]
    title: str
    location_id: str
    location_name: str
    hex_code: str
    description: str
    scene_url: str
    map_url: str
    portraits: list[ArcPortraitView]
    party_xp: int
    party_gp: int
    elapsed_rounds: int
    rations_days: int
    viz_total: int
    viz_sold: int
    viz_by_form: dict[str, int]
    bolzak_commissions_owned: list[str]
    supply_stock: dict[str, int]
    acid_resistance_armed: bool
    thunder_bomb_armed: bool
    viz_alloy_edge_armed: bool
    banquet_attended: bool
    graptar_warhammer_owned: bool
    sword_of_law_blessing: bool
    gamli_ingot_recovered: bool
    ruchill_0616_crossed: bool
    ruchill_0616_cross_method: str
    site_status: dict[str, str]
    factions: list[ArcFactionRow]
    knowledge: list[ArcKnowledgeRow]
    clocks: list[ArcClockRow]
    travel_legs: list[ArcActionButton]
    actions: list[ArcActionButton]
    messages: list[str]
    ending_text: str | None = None
    can_advance_slice2: bool = False


class SouthernFrontierArcView(_Strict):
    """Southern Frontier & Swamp Monolith (L6–10) workspace (campaign_arcs_southern_frontier.py)."""

    slice: Literal["slice1", "slice2"]
    title: str
    location_id: str
    location_name: str
    hex_code: str
    description: str
    scene_url: str
    map_url: str
    portraits: list[ArcPortraitView]
    party_xp: int
    party_gp: int
    elapsed_rounds: int
    rations_days: int
    campaign_day: int
    lunar_phase: str
    lunar_illumination_pct: int
    is_full_moon: bool
    days_until_full_moon: int
    viz_total: int
    supply_stock: dict[str, int]
    fire_ward_armed: bool
    silver_edge_armed: bool
    giant_bane_armed: bool
    bog_waders_armed: bool
    smuggler_tide_chart_owned: bool
    maracan_dispatches_audited: bool
    mountain_1309_stone_linked: bool
    all_races_weretigers_witnessed: bool
    site_status: dict[str, str]
    factions: list[ArcFactionRow]
    knowledge: list[ArcKnowledgeRow]
    clocks: list[ArcClockRow]
    travel_legs: list[ArcActionButton]
    actions: list[ArcActionButton]
    messages: list[str]
    ending_text: str | None = None
    can_advance_slice2: bool = False


class GreywoodsShireArcView(_Strict):
    """Greywoods, Stardell Falls & Halfling Shire (L5–9) workspace (campaign_arcs_greywoods_shire.py)."""

    slice: Literal["slice1", "slice2"]
    title: str
    location_id: str
    location_name: str
    hex_code: str
    stardell_view: Literal["towers_and_falls", "temple_behind_falls"]
    description: str
    scene_url: str
    map_url: str
    portraits: list[ArcPortraitView]
    party_xp: int
    party_gp: int
    elapsed_rounds: int
    rations_days: int
    viz_total: int
    supply_stock: dict[str, int]
    viz_flask_armed: bool
    antivenom_armed: bool
    ash_ward_armed: bool
    alkali_lime_armed: bool
    holbein_painting_status: Literal["uncommissioned", "requested", "sketched_at_falls", "delivered"]
    rumor03_closed: bool
    rumor04_refuted: bool
    silvanus_temple_visited: bool
    site_status: dict[str, str]
    factions: list[ArcFactionRow]
    knowledge: list[ArcKnowledgeRow]
    clocks: list[ArcClockRow]
    travel_legs: list[ArcActionButton]
    actions: list[ArcActionButton]
    messages: list[str]
    ending_text: str | None = None
    can_advance_slice2: bool = False


class NortheastWildsArcView(_Strict):
    """Northeast Wilds & Crimson Hills (L7–11) workspace (campaign_arcs_northeast_wilds.py)."""

    slice: Literal["slice1", "slice2"]
    title: str
    location_id: str
    location_name: str
    hex_code: str
    warren_view: Literal["river_valley", "queens_chamber"]
    description: str
    scene_url: str
    map_url: str
    portraits: list[ArcPortraitView]
    party_xp: int
    party_gp: int
    elapsed_rounds: int
    rations_days: int
    campaign_day: int
    lunar_phase: str
    lunar_illumination_pct: int
    is_full_moon: bool
    days_until_full_moon: int
    viz_total: int
    ant_eggs_sorted: int
    ant_egg_viz_yielded: int
    rumor18_refuted: bool
    pixie_pollen_musk_owned: bool
    castle_raven_log_recovered: bool
    castle_stone_linked: bool
    supply_stock: dict[str, int]
    moon_salts_armed: bool
    pixie_bells_armed: bool
    ant_balm_armed: bool
    cold_iron_pitch_armed: bool
    site_status: dict[str, str]
    factions: list[ArcFactionRow]
    knowledge: list[ArcKnowledgeRow]
    clocks: list[ArcClockRow]
    travel_legs: list[ArcActionButton]
    actions: list[ArcActionButton]
    messages: list[str]
    ending_text: str | None = None
    can_advance_slice2: bool = False


class CastleIntrigueArcView(_Strict):
    """Castle Blackmarsh Intrigue & Deeper Undercastle (L6–10) workspace (campaign_arcs_castle_intrigue.py)."""

    slice: Literal["slice1", "slice2"]
    title: str
    location_id: str
    location_name: str
    hex_code: str
    description: str
    scene_url: str
    map_url: str
    portraits: list[ArcPortraitView]
    party_xp: int
    party_gp: int
    elapsed_rounds: int
    viz_total: int
    viz_club_member: bool
    abrams_charter_active: bool
    royal_seal_recovered: bool
    royal_seal_verified: bool
    deep_vault_wax_key_owned: bool
    deep_vault_unsealed: bool
    civic_accord_choice: str
    supply_stock: dict[str, int]
    antitoxin_armed: bool
    sun_lens_armed: bool
    vault_anchor_armed: bool
    alchemist_tinder_armed: bool
    site_status: dict[str, str]
    factions: list[ArcFactionRow]
    knowledge: list[ArcKnowledgeRow]
    clocks: list[ArcClockRow]
    travel_legs: list[ArcActionButton]
    actions: list[ArcActionButton]
    messages: list[str]
    ending_text: str | None = None
    can_advance_slice2: bool = False


class ArcCombatBanner(_Strict):
    arc: Literal["borders", "legacy", "raven", "vasan", "smoking_bay", "ostrobard", "dragon_mountain", "western_wilds", "southern_frontier", "greywoods_shire", "northeast_wilds", "castle_intrigue"]
    encounter_id: str
    title: str
    can_retreat_bluff: bool = False
    can_withdraw: bool = False
    sunlight_active: bool = False
    coven_ward_active: bool = False


class RegionalArcsView(_Strict):
    active_arc: Literal["none", "borders", "legacy", "raven", "vasan", "smoking_bay", "ostrobard", "dragon_mountain", "western_wilds", "southern_frontier", "greywoods_shire", "northeast_wilds", "castle_intrigue"] = "none"
    party_min_level: int
    party_max_level: int
    at_castle_hub: bool
    castle_location: str
    available_arcs: list[ArcOptionView]
    hub_hooks: list[ArcActionButton]
    borders: BordersArcView | None = None
    legacy: LegacyArcView | None = None
    raven: RavenArcView | None = None
    vasan: VasanArcView | None = None
    smoking_bay: SmokingBayArcView | None = None
    ostrobard: OstrobardArcView | None = None
    dragon_mountain: DragonMountainArcView | None = None
    western_wilds: WesternWildsArcView | None = None
    southern_frontier: SouthernFrontierArcView | None = None
    greywoods_shire: GreywoodsShireArcView | None = None
    northeast_wilds: NortheastWildsArcView | None = None
    castle_intrigue: CastleIntrigueArcView | None = None
    active_combat: ArcCombatBanner | None = None


@dataclass
class ArcCombatContext:
    arc: Literal["borders", "legacy", "raven", "vasan", "smoking_bay", "ostrobard", "dragon_mountain", "western_wilds", "southern_frontier", "greywoods_shire", "northeast_wilds", "castle_intrigue"]
    encounter_id: str
    title: str
    game: GameSession
    can_retreat_bluff: bool = False
    can_withdraw: bool = False
    sunlight_active: bool = False
    coven_ward_active: bool = False
    mode: str = "combat"
    holmgang_leader_id: str | None = None


# ---------------------------------------------------------------------------
# Party & Ledger Synchronization Helpers
# ---------------------------------------------------------------------------


def _sync_gold_to_state(state, new_gp: int) -> None:
    new_gp = max(0, int(new_gp))
    state.party.currency_gp = new_gp
    first = sorted(state.party.records)[0]
    for hid, rec in state.party.records.items():
        rec.gold_gp = new_gp if hid == first else 0


def _award_party_xp_to_state(state, delta_xp: int) -> None:
    if delta_xp <= 0:
        return
    living = [hid for hid in sorted(state.party.records) if not state.party.units[hid].dead]
    if not living:
        return
    total = delta_xp + state.party.xp_remainder
    share, rem = divmod(total, len(living))
    for hid in living:
        state.party.records[hid].xp += share
    state.party.xp_remainder = rem


_CORE_CAMPAIGN_KNOWLEDGE = {
    **BLACKMARSH_BASELINE_KNOWLEDGE,
    **BLACKMARSH_OSTROBARD_KNOWLEDGE,
    **BLACKMARSH_DRAGON_MOUNTAIN_KNOWLEDGE,
}


def _ensure_k1_k3_initialized(
    state,
    *,
    include_western_wilds: bool = False,
    include_southern_frontier: bool = False,
    include_greywoods_shire: bool = False,
    include_northeast_wilds: bool = False,
    include_castle_intrigue: bool = False,
) -> None:
    if not state.k1_factions.standings:
        state.k1_factions = initialize_faction_ledger(
            BLACKMARSH_FACTIONS,
            _CORE_CAMPAIGN_KNOWLEDGE,
            initially_known_factions={
                "faction.bm.rangers",
                "faction.bm.greywood_court",
                "faction.bm.temple_thor",
                "faction.bm.ostrobards",
            },
        )
    else:
        for fid, fdef in BLACKMARSH_FACTIONS.items():
            if fid not in state.k1_factions.standings:
                rep = fdef.initial_reputation
                state.k1_factions.standings[fid] = FactionStanding(
                    faction_id=fid,
                    reputation=rep,
                    tier=tier_for_reputation(rep),
                    known_to_party=(fid == "faction.bm.ostrobards"),
                )
        for kid in _CORE_CAMPAIGN_KNOWLEDGE:
            if kid not in state.k1_factions.knowledge:
                state.k1_factions.knowledge[kid] = KnowledgeEntry(knowledge_id=kid, status="unheard")
    if include_western_wilds or "faction.bm.northern_company" in state.k1_factions.standings:
        for fid, fdef in BLACKMARSH_WESTERN_WILDS_FACTIONS.items():
            if fid not in state.k1_factions.standings:
                rep = fdef.initial_reputation
                state.k1_factions.standings[fid] = FactionStanding(
                    faction_id=fid,
                    reputation=rep,
                    tier=tier_for_reputation(rep),
                    known_to_party=True,
                )
        for kid in BLACKMARSH_WESTERN_WILDS_KNOWLEDGE:
            if kid not in state.k1_factions.knowledge:
                state.k1_factions.knowledge[kid] = KnowledgeEntry(knowledge_id=kid, status="unheard")
    if include_southern_frontier or any(k in state.k1_factions.knowledge for k in BLACKMARSH_SOUTHERN_FRONTIER_KNOWLEDGE):
        for kid in BLACKMARSH_SOUTHERN_FRONTIER_KNOWLEDGE:
            if kid not in state.k1_factions.knowledge:
                state.k1_factions.knowledge[kid] = KnowledgeEntry(knowledge_id=kid, status="unheard")
    if (
        include_greywoods_shire
        or "faction.bm.newcombe_shire" in state.k1_factions.standings
        or any(k in state.k1_factions.knowledge for k in BLACKMARSH_GREYWOODS_SHIRE_KNOWLEDGE)
    ):
        for fid, fdef in BLACKMARSH_GREYWOODS_SHIRE_FACTIONS.items():
            if fid not in state.k1_factions.standings:
                state.k1_factions.standings[fid] = FactionStanding(
                    faction_id=fid,
                    reputation=fdef.initial_reputation,
                    tier=tier_for_reputation(fdef.initial_reputation),
                    known_to_party=True,
                )
        for kid in BLACKMARSH_GREYWOODS_SHIRE_KNOWLEDGE:
            if kid not in state.k1_factions.knowledge:
                state.k1_factions.knowledge[kid] = KnowledgeEntry(knowledge_id=kid, status="unheard")
    if include_northeast_wilds or any(k in state.k1_factions.knowledge for k in BLACKMARSH_NORTHEAST_WILDS_KNOWLEDGE):
        for kid in BLACKMARSH_NORTHEAST_WILDS_KNOWLEDGE:
            if kid not in state.k1_factions.knowledge:
                state.k1_factions.knowledge[kid] = KnowledgeEntry(knowledge_id=kid, status="unheard")
    if (
        include_castle_intrigue
        or "faction.bm.honorable_men" in state.k1_factions.standings
        or any(k in state.k1_factions.knowledge for k in BLACKMARSH_CASTLE_INTRIGUE_KNOWLEDGE)
    ):
        for fid, fdef in BLACKMARSH_CASTLE_INTRIGUE_FACTIONS.items():
            if fid not in state.k1_factions.standings:
                state.k1_factions.standings[fid] = FactionStanding(
                    faction_id=fid,
                    reputation=fdef.initial_reputation,
                    tier=tier_for_reputation(fdef.initial_reputation),
                    known_to_party=True,
                )
        for kid in BLACKMARSH_CASTLE_INTRIGUE_KNOWLEDGE:
            if kid not in state.k1_factions.knowledge:
                state.k1_factions.knowledge[kid] = KnowledgeEntry(knowledge_id=kid, status="unheard")
    if not state.k3_travel.clocks:
        all_clocks = {
            **BLACKMARSH_BORDERS_CLOCKS,
            **BLACKMARSH_RAVEN_CLOCKS,
            **BLACKMARSH_VASAN_CLOCKS,
            **BLACKMARSH_SMOKING_BAY_CLOCKS,
            **BLACKMARSH_OSTROBARD_CLOCKS,
            **BLACKMARSH_DRAGON_MOUNTAIN_CLOCKS,
        }
        seeded = initialize_travel_ledger(
            clocks=all_clocks,
            signals=BLACKMARSH_BORDERS_SIGNALS,
            large_forces=BLACKMARSH_BASELINE_LARGE_FORCES,
            initial_rations_days=6,
            initial_water_days=6,
        )
        # Preserve any already-recorded supplies/travel_log while seeding clocks/signals.
        seeded.supplies.rations_days = max(seeded.supplies.rations_days, state.k3_travel.supplies.rations_days)
        seeded.supplies.water_days = max(seeded.supplies.water_days, state.k3_travel.supplies.water_days)
        if state.k3_travel.supplies.conjured_food_until_round is not None:
            seeded.supplies.conjured_food_until_round = state.k3_travel.supplies.conjured_food_until_round
        if state.k3_travel.supplies.conjured_water_until_round is not None:
            seeded.supplies.conjured_water_until_round = state.k3_travel.supplies.conjured_water_until_round
        seeded.travel_log = list(state.k3_travel.travel_log)
        state.k3_travel = seeded
    else:
        for cid, cspec in {
            **BLACKMARSH_RAVEN_CLOCKS,
            **BLACKMARSH_VASAN_CLOCKS,
            **BLACKMARSH_SMOKING_BAY_CLOCKS,
            **BLACKMARSH_OSTROBARD_CLOCKS,
            **BLACKMARSH_DRAGON_MOUNTAIN_CLOCKS,
        }.items():
            if cid not in state.k3_travel.clocks:
                state.k3_travel.clocks[cid] = AwayClockState(
                    clock_id=cid,
                    status="dormant",
                    trigger_mode=cspec.trigger_mode,
                    deadline_rounds=cspec.deadline_rounds,
                    max_stages=len(cspec.stage_ids),
                )
        for fid, size in (
            ("force.bmr.bateaters_1911", 105),
            ("force.bmr.bloodcrushers_2207", 243),
            ("force.bmr.slaves_1807", 200),
            ("force.bmr.raven_1807", 158),
        ):
            if fid not in state.k3_travel.large_forces:
                state.k3_travel.large_forces[fid] = LargeForceState(force_id=fid, nominal_force_size=size)
        if "force.bm.1406.egil_fleet" not in state.k3_travel.large_forces:
            state.k3_travel.large_forces["force.bm.1406.egil_fleet"] = LargeForceState(
                force_id="force.bm.1406.egil_fleet", nominal_force_size=150, clock_id="clock.bm.1406.sunrise_raid"
            )
    if include_western_wilds or any(c in state.k3_travel.clocks for c in BLACKMARSH_WESTERN_WILDS_CLOCKS):
        for cid, cspec in BLACKMARSH_WESTERN_WILDS_CLOCKS.items():
            if cid not in state.k3_travel.clocks:
                state.k3_travel.clocks[cid] = AwayClockState(
                    clock_id=cid,
                    status="dormant",
                    trigger_mode=cspec.trigger_mode,
                    deadline_rounds=cspec.deadline_rounds,
                    max_stages=len(cspec.stage_ids),
                )
        for fid, (size, cid) in BLACKMARSH_WESTERN_WILDS_LARGE_FORCES.items():
            if fid not in state.k3_travel.large_forces:
                state.k3_travel.large_forces[fid] = LargeForceState(
                    force_id=fid,
                    nominal_force_size=size,
                    clock_id=cid,
                )
    if include_southern_frontier or any(c in state.k3_travel.clocks for c in BLACKMARSH_SOUTHERN_FRONTIER_CLOCKS):
        for cid, cspec in BLACKMARSH_SOUTHERN_FRONTIER_CLOCKS.items():
            if cid not in state.k3_travel.clocks:
                state.k3_travel.clocks[cid] = AwayClockState(
                    clock_id=cid,
                    status="dormant",
                    trigger_mode=cspec.trigger_mode,
                    deadline_rounds=cspec.deadline_rounds,
                    max_stages=len(cspec.stage_ids),
                )
        for fid, (size, cid) in BLACKMARSH_SOUTHERN_FRONTIER_LARGE_FORCES.items():
            if fid not in state.k3_travel.large_forces:
                state.k3_travel.large_forces[fid] = LargeForceState(
                    force_id=fid,
                    nominal_force_size=size,
                    clock_id=cid,
                )
    if include_greywoods_shire or any(c in state.k3_travel.clocks for c in BLACKMARSH_GREYWOODS_SHIRE_CLOCKS):
        for cid, cspec in BLACKMARSH_GREYWOODS_SHIRE_CLOCKS.items():
            if cid not in state.k3_travel.clocks:
                state.k3_travel.clocks[cid] = AwayClockState(
                    clock_id=cid,
                    status="dormant",
                    trigger_mode=cspec.trigger_mode,
                    deadline_rounds=cspec.deadline_rounds,
                    max_stages=len(cspec.stage_ids),
                )
        for fid, (size, cid) in BLACKMARSH_GREYWOODS_SHIRE_LARGE_FORCES.items():
            if fid not in state.k3_travel.large_forces:
                state.k3_travel.large_forces[fid] = LargeForceState(
                    force_id=fid,
                    nominal_force_size=size,
                    clock_id=cid,
                )
    if include_northeast_wilds or any(c in state.k3_travel.clocks for c in BLACKMARSH_NORTHEAST_WILDS_CLOCKS):
        for cid, cspec in BLACKMARSH_NORTHEAST_WILDS_CLOCKS.items():
            if cid not in state.k3_travel.clocks:
                state.k3_travel.clocks[cid] = AwayClockState(
                    clock_id=cid,
                    status="dormant",
                    trigger_mode=cspec.trigger_mode,
                    deadline_rounds=cspec.deadline_rounds,
                    max_stages=len(cspec.stage_ids),
                )
        for fid, (size, cid) in BLACKMARSH_NORTHEAST_WILDS_LARGE_FORCES.items():
            if fid not in state.k3_travel.large_forces:
                state.k3_travel.large_forces[fid] = LargeForceState(
                    force_id=fid,
                    nominal_force_size=size,
                    clock_id=cid,
                )
    if include_castle_intrigue or any(c in state.k3_travel.clocks for c in BLACKMARSH_CASTLE_INTRIGUE_CLOCKS):
        for cid, cspec in BLACKMARSH_CASTLE_INTRIGUE_CLOCKS.items():
            if cid not in state.k3_travel.clocks:
                state.k3_travel.clocks[cid] = AwayClockState(
                    clock_id=cid,
                    status="dormant",
                    trigger_mode=cspec.trigger_mode,
                    deadline_rounds=cspec.deadline_rounds,
                    max_stages=len(cspec.stage_ids),
                )
        for fid, (size, cid) in BLACKMARSH_CASTLE_INTRIGUE_LARGE_FORCES.items():
            if fid not in state.k3_travel.large_forces:
                state.k3_travel.large_forces[fid] = LargeForceState(
                    force_id=fid,
                    nominal_force_size=size,
                    clock_id=cid,
                )


# ---------------------------------------------------------------------------
# Unified Regional Arc Adapter Registry & Common Coordinator (R6 Task A4a)
# ---------------------------------------------------------------------------

REGIONAL_ARC_REGISTRY = RegionalArcRegistry()
REGIONAL_ARC_REGISTRY.register(build_borders_adapter())
REGIONAL_ARC_REGISTRY.register(build_legacy_adapter())
REGIONAL_ARC_REGISTRY.register(build_raven_adapter())
REGIONAL_ARC_REGISTRY.register(build_vasan_adapter())
REGIONAL_ARC_REGISTRY.register(build_smoking_bay_adapter())
REGIONAL_ARC_REGISTRY.register(build_ostrobard_adapter())
REGIONAL_ARC_REGISTRY.register(build_dragon_mountain_adapter())
REGIONAL_ARC_REGISTRY.register(build_western_wilds_adapter())
REGIONAL_ARC_REGISTRY.register(build_southern_frontier_adapter())
REGIONAL_ARC_REGISTRY.register(build_greywoods_shire_adapter())
REGIONAL_ARC_REGISTRY.register(build_northeast_wilds_adapter())
REGIONAL_ARC_REGISTRY.register(build_castle_intrigue_adapter())


def get_regional_arc_registry() -> RegionalArcRegistry:
    """Return the active regional arc-adapter registry."""
    return REGIONAL_ARC_REGISTRY


_STORED_ARC_FIELDS: dict[ArcName, tuple[str | None, str, str, str | None]] = {
    "borders": ("borders_slice", "borders_json", "borders_messages", None),
    "legacy": (None, "legacy_json", "legacy_messages", None),
    "raven": ("raven_slice", "raven_json", "raven_messages", "raven_shared_consumables"),
    "vasan": ("vasan_slice", "vasan_json", "vasan_messages", None),
    "smoking_bay": ("smoking_bay_slice", "smoking_bay_json", "smoking_bay_messages", None),
    "ostrobard": ("ostrobard_slice", "ostrobard_json", "ostrobard_messages", None),
    "dragon_mountain": ("dragon_mountain_slice", "dragon_mountain_json", "dragon_mountain_messages", None),
    "western_wilds": ("western_wilds_slice", "western_wilds_json", "western_wilds_messages", None),
    "southern_frontier": ("southern_frontier_slice", "southern_frontier_json", "southern_frontier_messages", None),
    "greywoods_shire": ("greywoods_shire_slice", "greywoods_shire_json", "greywoods_shire_messages", None),
    "northeast_wilds": ("northeast_wilds_slice", "northeast_wilds_json", "northeast_wilds_messages", None),
    "castle_intrigue": ("castle_intrigue_slice", "castle_intrigue_json", "castle_intrigue_messages", None),
}


def _slice_snapshot_from_stored(stored: StoredArcRecord, arc: ArcName) -> ArcSliceSnapshot:
    slice_field, json_field, msg_field, cons_field = _STORED_ARC_FIELDS[arc]
    raw_json = getattr(stored, json_field)
    if slice_field is not None:
        raw_slice = getattr(stored, slice_field)
    else:
        raw_slice = "slice1" if raw_json else None
    consumables = dict(getattr(stored, cons_field)) if cons_field is not None else {}
    return ArcSliceSnapshot(
        arc=arc,
        slice=raw_slice,
        snapshot_json=raw_json,
        messages=list(getattr(stored, msg_field)),
        shared_consumables=consumables,
    )


def _sync_shared_viz_between_arcs(
    stored: StoredArcRecord,
    *,
    written_arc: ArcName,
    was_fresh: bool,
) -> None:
    """Bidirectionally sync the shared `VizLedger` across Smoking Bay, Oldan Hold (0217), and 1709 Monolith."""
    viz_specs: dict[str, tuple[str, str]] = {
        "smoking_bay": ("smoking_bay_json", "viz"),
        "western_wilds": ("western_wilds_json", "viz_ledger"),
        "southern_frontier": ("southern_frontier_json", "viz_ledger"),
        "greywoods_shire": ("greywoods_shire_json", "viz_ledger"),
        "northeast_wilds": ("northeast_wilds_json", "viz_ledger"),
        "castle_intrigue": ("castle_intrigue_json", "viz_ledger"),
    }
    if written_arc not in viz_specs:
        return
    src_field, src_key = viz_specs[written_arc]
    src_raw = getattr(stored, src_field)
    if not src_raw:
        return
    src_obj = json.loads(src_raw)
    if not isinstance(src_obj, dict) or not isinstance(src_obj.get(src_key), dict):
        return
    src_viz = src_obj[src_key]

    if was_fresh and int(src_viz.get("total_viz", 0)) == 0:
        for other_arc, (o_field, o_key) in viz_specs.items():
            if other_arc == written_arc:
                continue
            o_raw = getattr(stored, o_field)
            if not o_raw:
                continue
            o_obj = json.loads(o_raw)
            if isinstance(o_obj, dict) and isinstance(o_obj.get(o_key), dict) and int(o_obj[o_key].get("total_viz", 0)) > 0:
                src_obj[src_key] = deepcopy(o_obj[o_key])
                setattr(stored, src_field, json.dumps(src_obj, sort_keys=True))
                return
        return

    for other_arc, (o_field, o_key) in viz_specs.items():
        if other_arc == written_arc:
            continue
        o_raw = getattr(stored, o_field)
        if not o_raw:
            continue
        o_obj = json.loads(o_raw)
        if isinstance(o_obj, dict) and isinstance(o_obj.get(o_key), dict):
            o_obj[o_key] = deepcopy(src_viz)
            setattr(stored, o_field, json.dumps(o_obj, sort_keys=True))


def _write_slice_snapshot_to_stored(
    stored: StoredArcRecord,
    snap: ArcSliceSnapshot,
    *,
    activate_arc: bool = False,
) -> None:
    slice_field, json_field, msg_field, cons_field = _STORED_ARC_FIELDS[snap.arc]
    was_fresh = getattr(stored, json_field) is None
    if slice_field is not None:
        setattr(stored, slice_field, snap.slice)
    setattr(stored, json_field, snap.snapshot_json)
    setattr(stored, msg_field, list(snap.messages))
    if cons_field is not None:
        setattr(stored, cons_field, dict(snap.shared_consumables))
    if activate_arc:
        stored.active_arc = snap.arc
    _sync_shared_viz_between_arcs(stored, written_arc=snap.arc, was_fresh=was_fresh)


def _shared_resources_from_state(
    session,
    state,
    *,
    rng: random.Random | None = None,
    harbor_text: tuple[str, str] | None = None,
) -> ArcSharedResources:
    return ArcSharedResources.from_campaign_state(
        state,
        campaign_id=str(getattr(session, "instance_id", "") or ""),
        revision=int(state.revision),
        rng=rng,
        hub_locations=CASTLE_HUB_LOCATIONS,
        harbor_text=harbor_text,
    )


def _restore_conscious_state(unit: Unit) -> None:
    """Clear zero-HP dying/Unconscious conditions and stand up outside combat.

    SRD 5.2 Playing the Game -> Dropping to 0 Hit Points (pp. 17-18) and
    Rules Glossary -> Unconscious (p. 191), Prone (p. 186), rules/SRD_CC_v5.2.pdf;
    exploration standing boundary per learnings/2026-09-30-prone-after-recovery.md.
    """
    if unit.hp <= 0 or unit.dead:
        return
    from srd.dying import recover_consciousness

    recover_consciousness(unit)
    stand_outside_combat(unit)


def _stabilize_downed_party_on_victory(state, rng: random.Random) -> None:
    """Safety net for a won battle whose adapter does not itself wake downed heroes.

    SRD 5.2 Playing the Game -> Dropping to 0 Hit Points -> Falling Unconscious &
    Stabilizing a Character (pp. 17-18, rules/SRD_CC_v5.2.pdf): a Stable creature stops
    making Death Saving Throws and regains 1 Hit Point after 1d4 hours. Every shipped
    arc instead sets `recover_all_downed_to_1hp` on victory (regional adaptation,
    learnings/2026-12-28-regional-server-fixes.md); without that flag the victors must at
    least stabilize the fallen, or later travel time would run unassisted death saves.
    """
    from srd.dice import Dice
    from srd.dying import stabilize

    dice = Dice(rng)
    for hid in sorted(state.party.units):
        unit = state.party.units[hid]
        if not unit.dead and unit.hp <= 0 and not unit.stable:
            stabilize(unit, dice)


def _apply_resource_delta(
    session,
    work,
    delta: ArcResourceDelta,
    *,
    rng_state: Any = None,
    revive_dead: bool = True,
) -> None:
    """Apply one adapter's staged delta to the campaign state.

    `recover_all_downed_to_1hp` wakes every surviving hero at 0 HP. After a lost, conceded,
    or abandoned battle (`revive_dead=True`) regrouping also brings fallen heroes back; a
    victory passes `revive_dead=False`, because winning is not resurrection: heroes who died
    or whose Hit Point maximum was drained to 0 stay dead (SRD 5.2 Playing the Game ->
    Dropping to 0 Hit Points, pp. 17-18, rules/SRD_CC_v5.2.pdf).
    """
    st = work.state
    # Apply per-hero Goodberry consumption atomically BEFORE elapsed-time cleanup
    # so zeroed entries are removed and expiry/rations fallback match legacy order.
    if delta.goodberries_consumed:
        for hid, spent in delta.goodberries_consumed.items():
            if spent <= 0 or hid not in st.party.units:
                continue
            unit = st.party.units[hid]
            mods = getattr(unit, "spell_modifiers", None)
            if not isinstance(mods, dict):
                continue
            berries = mods.get("goodberries")
            if not isinstance(berries, dict):
                continue
            remaining = max(0, int(berries.get("count", 0)) - spent)
            if remaining > 0:
                berries["count"] = remaining
            else:
                mods.pop("goodberries", None)
    if delta.xp_delta > 0:
        _award_party_xp_to_state(st, delta.xp_delta)
    if delta.gold_gp_delta != 0 or delta.sync_gold:
        _sync_gold_to_state(st, st.party.currency_gp + delta.gold_gp_delta)
    # SRD 5.2 Rules Glossary -> Short Rest (p. 187) & Long Rest (p. 185),
    # rules/SRD_CC_v5.2.pdf: "To start a Short/Long Rest, you must have at least
    # 1 Hit Point." Snapshot eligible participants BEFORE elapsed time ticks
    # natural 1d4-hour stable recovery, matching district_services.rest().
    rest_participants = (
        {hid for hid, u in st.party.units.items() if u.hp > 0 and not u.dead}
        if delta.rest_recovery in {"short", "long"}
        else set()
    )
    # Regroup recovery (defeat/concede/retreat) applies BEFORE any withdrawal
    # elapse (e.g. Raven Hydra Cave 1-round retreat) so regrouped heroes clear
    # zero-HP conditions before time advances and cannot roll bogus death saves.
    if delta.recover_all_downed_to_1hp:
        for hid, u in st.party.units.items():
            if not revive_dead and (u.dead or u.hp_max <= 0):
                continue
            if u.dead or u.hp <= 0:
                u.dead = False
                u.death_round = None
                u.death_cause = "unknown"
                st.native_corpse_stamps.pop(hid, None)
                if u.hp_max <= 0:
                    if u.hp_max_reduction > 0:
                        u.hp_max_reduction = max(0, u.hp_max_reduction - 1)
                    u.hp_max = 1
                    st.party.records[hid].hp_max = u.hp_max
                    st.party.records[hid].hp_max_reduction = u.hp_max_reduction
                u.hp = max(1, min(u.hp_max, 1))
                st.party.records[hid].hp = u.hp
                _restore_conscious_state(u)
            if hasattr(st, "native_corpse_stamps") and not u.dead:
                st.native_corpse_stamps.pop(hid, None)
    if delta.elapsed_rounds_delta > 0:
        services.elapse(st, delta.elapsed_rounds_delta, work.rng, program=session.program, work=work, advance_k3=False)
        for u in st.party.units.values():
            stand_outside_combat(u)
    for hid, hdelta in delta.hero_updates.items():
        if hid in st.party.units and hid in st.party.records:
            u = st.party.units[hid]
            r = st.party.records[hid]
            if hdelta.hp is not None:
                u.hp = hdelta.hp
                r.hp = hdelta.hp
            if hdelta.hp_max is not None:
                u.hp_max = hdelta.hp_max
                r.hp_max = hdelta.hp_max
            if hdelta.hp_max_reduction is not None:
                u.hp_max_reduction = hdelta.hp_max_reduction
                r.hp_max_reduction = hdelta.hp_max_reduction
            if hdelta.dead is not None:
                u.dead = hdelta.dead
                if not u.dead:
                    u.death_round = None
                    u.death_cause = "unknown"
                    st.native_corpse_stamps.pop(hid, None)
            if u.hp > 0 and not u.dead:
                _restore_conscious_state(u)
    if delta.rest_recovery == "long":
        from adventure.resources import recover

        for hid, u in st.party.units.items():
            if hid in rest_participants and u.hp > 0 and not u.dead:
                recover(u, u.model_copy(deep=True))
                st.party.records[hid].hp, st.party.records[hid].hp_max = u.hp, u.hp_max
                st.party.records[hid].hp_max_reduction = u.hp_max_reduction
        if delta.update_last_rest_round:
            st.last_rest_round = st.elapsed_rounds
    elif delta.rest_recovery == "short":
        from adventure.resources import recover_short_rest

        for hid, u in st.party.units.items():
            if hid in rest_participants and u.hp > 0 and not u.dead:
                recover_short_rest(u)
    if delta.k1_factions is not None:
        st.k1_factions = delta.k1_factions.model_copy(deep=True)
    if delta.k3_travel is not None:
        st.k3_travel = delta.k3_travel.model_copy(deep=True)
    if getattr(delta, "awarded_items", None):
        import gear
        from models import ItemStack
        from srd.gear_pool import item_name as pool_item_name

        records = list(st.party.records.values())
        for item_id in delta.awarded_items:
            if not records:
                break
            living = [
                r
                for r in records
                if (u := st.party.units.get(r.id)) is not None and not u.dead and u.hp > 0
            ]
            pool = living or records
            recipient = max(pool, key=lambda r: gear.capacity(r) - gear.weight(r))
            display = pool_item_name(item_id)
            existing = next(
                (stack for stack in recipient.carried if stack.id == item_id and stack.quality is None),
                None,
            )
            if existing is not None:
                existing.qty += 1
            else:
                recipient.carried.append(ItemStack(id=item_id, name=display))
            work.notes.append(f"Received {display} ({recipient.name}).")
    if delta.work_notes:
        work.notes.extend(delta.work_notes)
    if rng_state is not None:
        work.rng.setstate(rng_state)


# Shelleater kobolds rig their causeway between the two sides (blackmarsh_southern_frontier).
BOG_SNARE_ROWS: dict[str, tuple[int, ...]] = {
    "encounter.bmsf.1609_shelleater_ambush": (6, 7),
}


def _build_arc_combat_context(st, rng: random.Random, setup: ArcCombatSetup) -> ArcCombatContext:
    from srd.regional_preps import shift_gear_bonus

    specs = [(c.actor_id, c.name, c.creature_ref) for c in setup.combatant_specs]
    # The Solar-Prism Lantern shines from the heroes who carry it and has its own log line.
    # Only opened sun-shutters light the room itself, and with it every foe.
    lantern = setup.castle_intrigue_prep is not None and setup.castle_intrigue_prep.sun_lens_active
    arena = _build_arc_arena(
        st,
        rng,
        encounter_id=setup.encounter_id,
        title=setup.title,
        combatant_specs=specs,
        sunlight_active=setup.sunlight_active and not lantern,
        coven_ward_active=setup.coven_ward_active,
        enemy_surprised=setup.enemy_surprised,
        party_surprised=setup.party_surprised,
        shared_consumables=setup.shared_consumables or None,
    )
    if setup.encounter_id in BOG_SNARE_ROWS:
        # Playing the Game -> Difficult Terrain, rules/SRD_CC_v5.2.pdf p. 14 ("shallow bogs").
        # It slows both sides; Bog-Wader Stakes free their wearer (game_movement._move_layers).
        arena.difficult_terrain |= {
            (x, y) for y in BOG_SNARE_ROWS[setup.encounter_id] for x in range(arena.grid.width)
        }
        arena._push_log(
            "buff",
            actor="Causeway",
            text="Snare lines and shell-pits cross the causeway: Difficult Terrain between the two sides.",
        )
    if setup.ragnar_sober is not None:
        ragnar = arena.units.get("bmv_king_ragnar_1")
        if ragnar is not None:
            from srd.creatures_vasan import apply_ragnar_stupor_state

            apply_ragnar_stupor_state(ragnar, sober=setup.ragnar_sober)
    if setup.mode == "holmgang" and setup.holmgang_leader_id is not None:
        arena.surrender_trigger = "holmgang_yield"
        arena.holmgang_leader_id = setup.holmgang_leader_id
    if setup.underwater is not None:
        uw = setup.underwater
        for u in arena.units.values():
            if u.controller == "player":
                if uw.water_breathing_active and "water_breathing" not in u.conditions:
                    u.conditions.append("water_breathing")
                if uw.has_cloak_of_the_tides and "cloak_of_the_tides" not in u.conditions:
                    u.conditions.append("cloak_of_the_tides")
                if uw.has_trident_of_the_reef and u.attack_kind == "melee":
                    u.damage_type = "piercing"
                    if "magic_weapon" not in u.conditions:
                        u.conditions.append("magic_weapon")
        arena.configure_underwater_arena(
            depth_feet=uw.depth_feet,
            rough_water=uw.rough_water,
            pillar_blessing_active=uw.pillar_blessing_active,
        )
    if setup.ostrobard_prep is not None:
        prep = setup.ostrobard_prep
        for u in arena.units.values():
            if u.controller == "player":
                if prep.pyrocantha_salve_active and "pyrocantha_salve" not in u.conditions:
                    u.conditions.append("pyrocantha_salve")
                    shift_gear_bonus(u, "armor_class", 1)
                if prep.feather_charm_active and "feather_fall_charm" not in u.conditions:
                    u.conditions.append("feather_fall_charm")
                if prep.camden_cold_iron_active and "camden_cold_iron" not in u.conditions:
                    u.conditions.append("camden_cold_iron")
                    shift_gear_bonus(u, "attack_bonus", 1)
    if setup.dragon_mountain_prep is not None:
        dm_prep = setup.dragon_mountain_prep
        for u in arena.units.values():
            if u.controller == "player":
                if dm_prep.fire_resistance_active and "dragon_fire_res" not in u.conditions:
                    u.conditions.append("dragon_fire_res")
                    if "fire" not in u.damage_resistances:
                        u.damage_resistances.append("fire")
                        u.spell_modifiers = {
                            **(u.spell_modifiers or {}),
                            "dragon_mountain_temp_fire_res": {"active": True},
                        }
                if dm_prep.anchor_bolts_active and "dragon_anchor_bolts" not in u.conditions:
                    u.conditions.append("dragon_anchor_bolts")
                    shift_gear_bonus(u, "attack_bonus", 1)
        if dm_prep.bound_guardian_pair is not None:
            guardian_id, master_id = dm_prep.bound_guardian_pair
            guardian = arena.units.get(guardian_id)
            if guardian is not None:
                mods = dict(getattr(guardian, "spell_modifiers", None) or {})
                traits = dict(mods.get("dragon_mountain_traits") or {})
                traits["bound_master_id"] = master_id
                mods["dragon_mountain_traits"] = traits
                guardian.spell_modifiers = mods
    if setup.western_wilds_prep is not None:
        ww_prep = setup.western_wilds_prep
        for u in arena.units.values():
            if u.controller == "player":
                if ww_prep.acid_resistance_active and "ww_acid_res" not in u.conditions:
                    u.conditions.append("ww_acid_res")
                    if "acid" not in u.damage_resistances:
                        u.damage_resistances.append("acid")
                        u.spell_modifiers = {
                            **(u.spell_modifiers or {}),
                            "western_wilds_temp_acid_res": {"active": True},
                        }
                if ww_prep.viz_alloy_edge_active and "ww_viz_alloy_edge" not in u.conditions:
                    u.conditions.append("ww_viz_alloy_edge")
                    shift_gear_bonus(u, "attack_bonus", 1)
        if ww_prep.thunder_bomb_active:
            from srd.dice import Dice
            tdice = Dice(arena.rng)
            base_thunder = tdice.roll(4, 8)
            for enemy in sorted(arena.units.values(), key=lambda x: x.id):
                if enemy.controller == "ai" and enemy.hp > 0 and not enemy.dead:
                    if "thunder" in getattr(enemy, "damage_vulnerabilities", ()):
                        dealt = arena._hurt(enemy, base_thunder, tdice, damage_type="thunder")
                        arena._push_log(
                            "damage",
                            actor="Dwarven Thunder-Chime Bomb",
                            target=enemy.name,
                            damage=dealt,
                            attack_name="Thunder-Chime Bomb",
                            text=f"Resonant Bolzak thunder cracks {enemy.name} for {dealt} Thunder damage (Vulnerable)!",
                        )
    if setup.southern_frontier_prep is not None:
        sf_prep = setup.southern_frontier_prep
        for u in arena.units.values():
            if u.controller == "player":
                if sf_prep.fire_ward_active and "sf_fire_ward" not in u.conditions:
                    u.conditions.append("sf_fire_ward")
                    if "fire" not in u.damage_resistances:
                        u.damage_resistances.append("fire")
                        u.spell_modifiers = {
                            **(u.spell_modifiers or {}),
                            "southern_frontier_temp_fire_res": {"active": True},
                        }
                if sf_prep.silver_edge_active and "sf_silver_edge" not in u.conditions:
                    u.conditions.append("sf_silver_edge")
                    shift_gear_bonus(u, "attack_bonus", 1)
                if sf_prep.giant_bane_active and "sf_giant_bane" not in u.conditions:
                    u.conditions.append("sf_giant_bane")
                    shift_gear_bonus(u, "armor_class", 1)
                    if "poisoned" not in u.save_advantages:
                        u.save_advantages.append("poisoned")
                        u.spell_modifiers = {
                            **(u.spell_modifiers or {}),
                            "southern_frontier_temp_poison_adv": {"active": True},
                        }
                if sf_prep.bog_waders_active and "sf_bog_waders" not in u.conditions:
                    u.conditions.append("sf_bog_waders")
    if setup.greywoods_shire_prep is not None:
        gw_prep = setup.greywoods_shire_prep
        for u in arena.units.values():
            if u.controller == "player":
                if gw_prep.viz_flask_active and "gw_viz_flask" not in u.conditions:
                    u.conditions.append("gw_viz_flask")
                    if "fire" not in u.damage_resistances:
                        u.damage_resistances.append("fire")
                        u.spell_modifiers = {
                            **(u.spell_modifiers or {}),
                            "greywoods_temp_fire_res": {"active": True},
                        }
                if gw_prep.antivenom_active and "gw_antivenom" not in u.conditions:
                    u.conditions.append("gw_antivenom")
                    shift_gear_bonus(u, "armor_class", 1)
                    if "poisoned" not in u.save_advantages:
                        u.save_advantages.append("poisoned")
                        u.spell_modifiers = {
                            **(u.spell_modifiers or {}),
                            "greywoods_temp_poison_adv": {"active": True},
                        }
                if gw_prep.ash_ward_active and "gw_ash_ward" not in u.conditions:
                    u.conditions.append("gw_ash_ward")
                    shift_gear_bonus(u, "attack_bonus", 1)
                    if "fire" not in u.damage_resistances:
                        u.damage_resistances.append("fire")
                        u.spell_modifiers = {
                            **(u.spell_modifiers or {}),
                            "greywoods_temp_fire_res": {"active": True},
                        }
                if gw_prep.alkali_lime_active and "gw_alkali_lime" not in u.conditions:
                    # Oozes only, so srd.regional_preps reads it from the condition per target.
                    u.conditions.append("gw_alkali_lime")
    if setup.northeast_wilds_prep is not None:
        nw_prep = setup.northeast_wilds_prep
        for u in arena.units.values():
            if u.controller == "player":
                if nw_prep.moon_salts_active and "nw_moon_salts" not in u.conditions:
                    u.conditions.append("nw_moon_salts")
                    if "necrotic" not in u.damage_resistances:
                        u.damage_resistances.append("necrotic")
                        u.spell_modifiers = {
                            **(u.spell_modifiers or {}),
                            "northeast_temp_necrotic_res": {"active": True},
                        }
                if nw_prep.pixie_bells_active and "nw_pixie_bells" not in u.conditions:
                    u.conditions.append("nw_pixie_bells")
                    shift_gear_bonus(u, "armor_class", 1)
                if nw_prep.ant_balm_active and "nw_ant_balm" not in u.conditions:
                    u.conditions.append("nw_ant_balm")
                    shift_gear_bonus(u, "attack_bonus", 1)
                    if "acid" not in u.damage_resistances:
                        u.damage_resistances.append("acid")
                        u.spell_modifiers = {
                            **(u.spell_modifiers or {}),
                            "northeast_temp_acid_res": {"active": True},
                        }
                if nw_prep.cold_iron_pitch_active and "nw_cold_iron_pitch" not in u.conditions:
                    u.conditions.append("nw_cold_iron_pitch")
    if setup.castle_intrigue_prep is not None:
        ci_prep = setup.castle_intrigue_prep
        for u in arena.units.values():
            if u.controller == "player":
                if ci_prep.antitoxin_active and "ci_antitoxin_tonic" not in u.conditions:
                    u.conditions.append("ci_antitoxin_tonic")
                    if "poison" not in u.damage_resistances:
                        u.damage_resistances.append("poison")
                        u.spell_modifiers = {
                            **(u.spell_modifiers or {}),
                            "castle_intrigue_temp_poison_res": {"active": True},
                        }
                    if "poisoned" not in u.save_advantages:
                        u.save_advantages.append("poisoned")
                        u.spell_modifiers = {
                            **(u.spell_modifiers or {}),
                            "castle_intrigue_temp_poison_adv": {"active": True},
                        }
                if ci_prep.sun_lens_active and "ci_thoth_sun_lens" not in u.conditions:
                    u.conditions.append("ci_thoth_sun_lens")
                if ci_prep.vault_anchor_active and "ci_vault_anchor_ward" not in u.conditions:
                    u.conditions.append("ci_vault_anchor_ward")
                    shift_gear_bonus(u, "attack_bonus", 1)
                if ci_prep.alchemist_tinder_active and "ci_alchemist_tinder" not in u.conditions:
                    u.conditions.append("ci_alchemist_tinder")
    for log_kind, log_actor, log_text in setup.extra_logs:
        arena._push_log(log_kind, actor=log_actor, text=log_text)
    # Projection refreshes sight and discovery. Make that part of the launch, not of
    # whoever reads the view first, so verified replay reaches the same arena.
    arena.to_state()
    return ArcCombatContext(
        arc=setup.arc,
        encounter_id=setup.encounter_id,
        title=setup.title,
        game=arena,
        can_retreat_bluff=setup.can_retreat_bluff,
        can_withdraw=setup.can_withdraw,
        sunlight_active=setup.sunlight_active,
        coven_ward_active=setup.coven_ward_active,
        mode=setup.mode,
        holmgang_leader_id=setup.holmgang_leader_id,
    )


def _combat_result_input_from_ctx(ctx: ArcCombatContext, *, won: bool) -> ArcCombatResultInput:
    game = ctx.game
    log_texts = [entry.text for entry in game.combat_log]
    fire_or_acid = any(
        any(tok in text.lower() for tok in ("fire", "torch", "alchemist", "acid"))
        for text in log_texts
    )
    leader = game.units.get(ctx.holmgang_leader_id or "") if ctx.holmgang_leader_id else None
    leader_yielded = bool(leader is not None and leader.surrendered and leader.hp > 0)
    shared = (
        {k: int(v) for k, v in game.consumable_stock.shared.items() if int(v) > 0}
        if game.consumable_stock is not None
        else {}
    )
    return ArcCombatResultInput(
        encounter_id=ctx.encounter_id,
        title=ctx.title,
        won=won,
        mode="holmgang" if ctx.mode == "holmgang" else "combat",
        holmgang_leader_id=ctx.holmgang_leader_id,
        holmgang_leader_yielded=leader_yielded,
        fire_or_acid_used=fire_or_acid,
        combat_log_texts=log_texts,
        shared_consumables=shared,
        can_retreat_bluff=ctx.can_retreat_bluff,
        can_withdraw=ctx.can_withdraw,
    )


def _dispatch_adapter_entry(
    session,
    work,
    stored: StoredArcRecord,
    adapter: RegionalArcAdapter,
    *,
    method: str,
    params: dict[str, Any],
) -> None:
    snap = _slice_snapshot_from_stored(stored, adapter.descriptor.arc)
    resources = _shared_resources_from_state(session, work.state, rng=work.rng)
    advance_s2 = method in adapter.descriptor.slice2_advance_methods
    outcome = adapter.enter(
        snap,
        resources,
        ArcEntryRequest(method=method, advance_slice2=advance_s2, params=dict(params)),
    )
    _apply_resource_delta(session, work, outcome.resource_delta, rng_state=outcome.rng_state)
    _write_slice_snapshot_to_stored(stored, outcome.staged_snapshot, activate_arc=outcome.activate_arc)


def _dispatch_adapter_command(
    session,
    work,
    stored: StoredArcRecord,
    adapter: RegionalArcAdapter,
    *,
    method: str,
    params: dict[str, Any],
    new_combat: list[ArcCombatContext],
) -> None:
    snap = _slice_snapshot_from_stored(stored, adapter.descriptor.arc)
    resources = _shared_resources_from_state(session, work.state, rng=work.rng)
    # Pass raw parameters unchanged so strict adapter schemas validate every key
    # (never strip or coerce `_hub_hook` or other keys prior to validation).
    outcome = adapter.apply_command(
        snap,
        resources,
        ArcCommandRequest(method=method, params=dict(params), hub_hook=False),
    )
    _apply_resource_delta(session, work, outcome.resource_delta, rng_state=outcome.rng_state)
    _write_slice_snapshot_to_stored(stored, outcome.staged_snapshot, activate_arc=outcome.activate_arc)
    if outcome.combat_setup is not None:
        new_combat.append(_build_arc_combat_context(work.state, work.rng, outcome.combat_setup))


# ---------------------------------------------------------------------------
# Live Tactical Combat Launch & Settlement (Real 3D Battle Arena!)
# ---------------------------------------------------------------------------


def _bare_enemy(actor_id: str, name: str, kind: str, x: int, y: int) -> Unit:
    """A unit with art and a place but no rules of its own, for a stat block to fill.

    Never put a sandbox class sheet under a stat block: whatever the block does not set
    (Savage Attacker, a class kit, class cantrips) would survive into the creature's rules.
    """
    return Unit(
        id=actor_id,
        name=name,
        kind=kind,  # type: ignore[arg-type]
        controller="ai",
        position=Vec3(x=x, y=y, z=0),
        facing="S",
    )


def _spawn_enemy_unit(actor_id: str, name: str, ref_or_id: str, x: int, y: int) -> Unit:
    if ref_or_id.startswith("vasan:"):
        from campaign_arcs_vasan import spawn_vasan_unit

        return spawn_vasan_unit(actor_id, name, ref_or_id.removeprefix("vasan:"), x, y)
    if ref_or_id.startswith("smoking_bay:"):
        from campaign_arcs_smoking_bay import spawn_smoking_bay_unit

        return spawn_smoking_bay_unit(actor_id, name, ref_or_id.removeprefix("smoking_bay:"), x, y)
    if ref_or_id.startswith("ostrobard:"):
        from campaign_arcs_ostrobard import spawn_ostrobard_unit

        return spawn_ostrobard_unit(actor_id, name, ref_or_id.removeprefix("ostrobard:"), x, y)
    if ref_or_id.startswith("dragon_mountain:"):
        from campaign_arcs_dragon_mountain import spawn_dragon_mountain_unit

        return spawn_dragon_mountain_unit(actor_id, name, ref_or_id.removeprefix("dragon_mountain:"), x, y)
    if ref_or_id.startswith("western_wilds:"):
        from campaign_arcs_western_wilds import spawn_western_wilds_unit

        return spawn_western_wilds_unit(actor_id, name, ref_or_id.removeprefix("western_wilds:"), x, y)
    if ref_or_id.startswith("southern_frontier:"):
        from campaign_arcs_southern_frontier import spawn_southern_frontier_unit

        return spawn_southern_frontier_unit(actor_id, name, ref_or_id.removeprefix("southern_frontier:"), x, y)
    if ref_or_id.startswith("greywoods_shire:"):
        from campaign_arcs_greywoods_shire import spawn_greywoods_shire_unit

        return spawn_greywoods_shire_unit(actor_id, name, ref_or_id.removeprefix("greywoods_shire:"), x, y)
    if ref_or_id.startswith("northeast_wilds:"):
        from campaign_arcs_northeast_wilds import spawn_northeast_wilds_unit

        return spawn_northeast_wilds_unit(actor_id, name, ref_or_id.removeprefix("northeast_wilds:"), x, y)
    if ref_or_id.startswith("castle_intrigue:"):
        from campaign_arcs_castle_intrigue import spawn_castle_intrigue_unit

        return spawn_castle_intrigue_unit(actor_id, name, ref_or_id.removeprefix("castle_intrigue:"), x, y)
    if ref_or_id in BORDERS_BY_ID:
        blk = BORDERS_BY_ID[ref_or_id]
        kind = BORDERS_STANDIN_KINDS[blk.srd_ref]
        u = _bare_enemy(actor_id, name, kind, x, y)
        apply_borders_block(u, blk)
        return u
    if ref_or_id in BORDERS_BLOCKS:
        blk = BORDERS_BLOCKS[ref_or_id]
        kind = BORDERS_STANDIN_KINDS[blk.srd_ref]
        u = _bare_enemy(actor_id, name, kind, x, y)
        apply_borders_block(u, blk)
        return u
    # Raven exact SRD 5.2 & X1 blocks
    if ref_or_id in RAVEN_BY_ID or ref_or_id in RAVEN_EXACT_BLOCKS:
        r_blk = RAVEN_BY_ID[ref_or_id] if ref_or_id in RAVEN_BY_ID else RAVEN_EXACT_BLOCKS[ref_or_id]
        kind = RAVEN_PHASE1_KINDS.get(r_blk.id, "troll")
        u = _bare_enemy(actor_id, name, kind, x, y)
        apply_raven_block(u, r_blk)
        return u
    # Legacy or reused SRD 5.2 creature
    blk = resolve_legacy_creature(ref_or_id)
    if blk.srd_ref in V5_BLOCKS:
        kind = V5_KINDS[blk.srd_ref]
        u = _bare_enemy(actor_id, name, kind, x, y)
        apply_v5_block(u, V5_BLOCKS[blk.srd_ref])
        return u
    if blk.id in LEGACY_BY_ID and blk.id not in {"skeleton", "zombie", "cultist", "cultist_fanatic", "specter", "wight"}:
        kind = LEGACY_STANDIN_KINDS.get(blk.srd_ref, "wraith")
        if blk.id == "darkheart_wraith":
            kind = "darkheart_wraith"
        elif blk.id == "coven_warlock":
            kind = "coven_warlock"
        elif blk.id == "wraith":
            kind = "wraith"
        u = _bare_enemy(actor_id, name, kind, x, y)
        apply_legacy_block(u, blk)
        return u
    if blk.srd_ref in BLOCKS:
        kind = blk.id if blk.id in SHEETS else "skeleton"
        u = apply_sheet(Unit(id=actor_id, name=name, kind=kind, controller="ai", position=Vec3(x=x, y=y, z=0), facing="S"))
        apply_block(u, BLOCKS[blk.srd_ref])
        return u
    raise ValueError(f"unsupported_arc_creature:{ref_or_id}")


def _build_arc_arena(
    state,
    rng: random.Random,
    *,
    encounter_id: str,
    title: str,
    combatant_specs: list[tuple[str, str, str]],
    sunlight_active: bool = False,
    coven_ward_active: bool = False,
    enemy_surprised: bool = False,
    party_surprised: bool = False,
    shared_consumables: dict[str, int] | None = None,
) -> GameSession:
    game = GameSession(random.Random(0))
    width, height, spawn_coords = regional_formation(encounter_id)
    game.reset_arena(width, height)
    game.ai_policy = "tactical"
    game.rng = rng
    game.campaign_round_origin = state.elapsed_rounds
    origin = deployment_origin(width, height, "attacking", "S")
    slots = party_spawn_slots(origin, "attacking", "S")
    records = [r.model_copy(deep=True) for r in state.party.records.values()]
    record_by_id = {r.id: r for r in records}
    shared_bag = dict(shared_consumables or {})

    for saved, (tile, facing) in zip(state.party.units.values(), slots):
        placement = saved.model_copy(update={"position": Vec3(x=tile[0], y=tile[1], z=0), "facing": facing})
        unit = arena_copy(saved, placement)
        rec = record_by_id[unit.id]
        if not unit.wild_shape_backup:
            gear.apply_stats(rec, unit, rec)
        unit.carried_light = projection(rec)
        if not unit.carried_light and not unit.wild_shape_backup and shared_bag.get("item.torch", 0) > 0:
            unit.carried_light = {"item": "torch", "bright": 4, "total": 8, "rounds": 600}
        unit.species_id = rec.species_id
        from adventure.wand_campaign import project_wand_to_unit
        project_wand_to_unit(rec, unit)
        if coven_ward_active:
            # 1214 Coven Marsh-Ward Charm: protects against max-HP drain for this assault.
            if "aura_of_life" not in unit.conditions:
                unit.conditions.append("aura_of_life")
            unit.status_sources.append({
                "spell": "aura_of_life",
                "source": "coven_marsh_ward",
                "conditions": ["aura_of_life"],
                "side": "player",
                "rounds": 100,
            })
        game.units[unit.id] = unit

    # Reserve terrain before spawning enemies, familiars or steeds.
    for obstacle in regional_obstacles(encounter_id):
        game.units[obstacle.id] = obstacle

    # Place enemies cleanly along the northern half, respecting 2x2, 3x3, and 4x4 footprints!
    occupied_cells: set[tuple[int, int]] = set()
    for u in game.units.values():
        occupied_cells.update(u.occupied_cells())
    for idx, (actor_id, label, ref) in enumerate(combatant_specs):
        sx, sy = spawn_coords[idx % len(spawn_coords)]
        enemy = _spawn_enemy_unit(actor_id, label, ref, sx, sy)
        fw, fh = enemy.footprint_w, enemy.footprint_h

        def _fits(px: int, py: int) -> bool:
            if px < 0 or py < 0 or px + fw > width or py + fh > height:
                return False
            return all((px + dx, py + dy) not in occupied_cells for dx in range(fw) for dy in range(fh))

        if not _fits(sx, sy):
            placed = False
            for cand_x, cand_y in spawn_coords:
                if _fits(cand_x, cand_y):
                    enemy.position = Vec3(x=cand_x, y=cand_y, z=0)
                    placed = True
                    break
            if not placed:
                for cand_y in range(1, max(2, height - fh)):
                    for cand_x in range(1, max(2, width - fw)):
                        if _fits(cand_x, cand_y):
                            enemy.position = Vec3(x=cand_x, y=cand_y, z=0)
                            placed = True
                            break
                    if placed:
                        break
        occupied_cells.update(enemy.occupied_cells())
        if sunlight_active:
            enemy.conditions.append("in_sunlight")
        game.units[enemy.id] = enemy

    game.consumable_stock = ConsumableStock(shared_bag, records)
    game._refresh_consumables()
    game.clear_combat_log()
    game.arena_encounter_id = encounter_id
    game.mark_arena_started()
    game.begin_deployment(encounter="attacking", approach="S")
    if enemy_surprised:
        game.surprised_unit_ids |= {u.id for u in game.units.values() if u.controller == "ai"}
    if party_surprised:
        game.surprised_unit_ids |= set(state.party.units)
    game._spawn_party_familiars()
    game._spawn_party_steeds()
    if sunlight_active:
        game._push_log("buff", actor="Sun-Shutter", text="Opened skylight sun-shutters flood the chamber with natural daylight — Sunlight Sensitivity applies!")
    if coven_ward_active:
        game._push_log("buff", actor="Marsh-Ward Charm", text="Elder Maren's Coven Marsh-Ward Charm shields the party against Hit Point maximum reduction!")
    return game


# Regional preps that changed a number on the hero at launch, and by which field.
_PREP_GEAR_BONUSES: dict[str, str] = {
    "pyrocantha_salve": "armor_class",
    "camden_cold_iron": "attack_bonus",
    "dragon_anchor_bolts": "attack_bonus",
    "ww_viz_alloy_edge": "attack_bonus",
    "sf_silver_edge": "attack_bonus",
    "sf_giant_bane": "armor_class",
    "gw_antivenom": "armor_class",
    "gw_ash_ward": "attack_bonus",
    "nw_pixie_bells": "armor_class",
    "nw_ant_balm": "attack_bonus",
    "ci_vault_anchor_ward": "attack_bonus",
}

_PREP_CONDITIONS = frozenset(_PREP_GEAR_BONUSES) | {
    "feather_fall_charm",
    "dragon_fire_res",
    "ww_acid_res",
    "sf_fire_ward",
    "sf_bog_waders",
    "gw_viz_flask",
    "gw_alkali_lime",
    "nw_moon_salts",
    "nw_cold_iron_pitch",
    "ci_antitoxin_tonic",
    "ci_thoth_sun_lens",
    "ci_alchemist_tinder",
}

# States that only mean something inside the arena.
_ARENA_CONDITIONS = frozenset({
    "dodge",
    "disengage",
    "burning",
    "oil_coated",
    "underwater",
    "suffocating",
    "whelmed",
    "pillar_tide_blessing",
    "fire_aversion",
    # Sorcerer -> Innate Sorcery, rules/SRD_CC_v5.2.pdf p. 65: it lasts one minute.
    "innate_sorcery",
})

# Conditions a foe can leave behind. Kept after the fight only while a remaining source
# (an ally's effect, or a trap that still has rounds to run) holds them.
_FOE_CONDITIONS = frozenset({
    "charmed",
    "frightened",
    "slowed",
    "paralyzed",
    "stunned",
    "hypnotic_pattern",
})

# Curses, diseases and quests outlast the foe that caused them (Spell Descriptions,
# rules/SRD_CC_v5.2.pdf), so the party still has to have them removed.
_LASTING_FOE_SPELLS = frozenset({"bestow_curse", "contagion", "geas"})


def _foe_effect_outlasts_fight(entry: dict) -> bool:
    """Whether a foe's status entry goes on after the arena has closed.

    A real spell with its own running time and no Concentration does: exploration time counts
    it down. A monster trait, a spell the absent foe would have to concentrate on, and anything
    that is about the foe itself (Charmed, Frightened) or slows the hero does not.
    """
    from srd.abilities import ABILITIES

    spell = entry.get("spell")
    if spell in _LASTING_FOE_SPELLS:
        return True
    return (
        spell in ABILITIES
        and bool(entry.get("rounds"))
        and not entry.get("concentration")
        and not {"charmed", "frightened", "slowed"} & set(entry.get("conditions") or ())
    )


# Their creatures exist only in the arena, and the caster is their only target.
_ARENA_CREATURE_SPELLS = frozenset({"animate_objects", "summon_dragon"})


def _clear_combat_only_effects(unit: Unit, party_ids: set[str]) -> None:
    """End what a finished arena did to one hero. Works on the settlement copy only.

    A foe's Charm, Frightful Presence, Horrific Visage or Slow lasts at most a minute, and
    the foe is dead or left behind. Effects from the party's own spells stay and run out with
    exploration time, as after a district fight.
    """
    from srd.status import active_sources, sync_status

    unit.status_sources = [
        e for e in unit.status_sources
        if e.get("side") != "ai"
        or e.get("source") in party_ids
        or _foe_effect_outlasts_fight(e)
    ]
    sync_status(unit)
    for name, source in list(unit.timed_condition_sources.items()):
        if source and source not in party_ids and name in _FOE_CONDITIONS:
            unit.timed_condition_sources.pop(name)
            unit.timed_conditions.pop(name, None)
    # Ask the sources, not `managed_conditions`: that list also holds the Incapacitated which
    # `sync_status` derives from a Paralyzed that is itself about to go (Hold Person).
    held = {c for e in active_sources(unit) for c in e.get("conditions", ())} | set(unit.timed_conditions)
    leftovers = _FOE_CONDITIONS - held
    disabling = {"paralyzed", "stunned", "hypnotic_pattern"}
    if (
        unit.hp > 0
        and leftovers & disabling & set(unit.conditions)
        and not held & {"incapacitated", "paralyzed", "stunned", "unconscious", "petrified"}
    ):
        leftovers |= {"incapacitated"}
    if unit.spell_modifiers.pop("wyvern_sting", None) and "poisoned" not in held:
        # Monsters -> Wyvern, Sting (p. 340): Poisoned until the wyvern's next turn.
        leftovers |= {"poisoned"}
    dropped = leftovers | _ARENA_CONDITIONS
    unit.conditions = [c for c in unit.conditions if c not in dropped]
    unit.managed_conditions = [c for c in unit.managed_conditions if c not in dropped]
    for name in _ARENA_CONDITIONS:
        unit.timed_conditions.pop(name, None)
    if "frightened" not in unit.conditions:
        unit.frightened_of = ""
    unit.mastery_marks = []
    unit.mastery_used = []
    unit.guiding_bolt_advantage_sides = 0


def _restore_drained_strength(unit: Unit, before: Unit) -> None:
    """Undo a Shadow's Draining Swipe: the hero has the Strength from before the fight again.

    In Wild Shape the hero's own Strength sits in the backup and the Beast has its own, so a
    druid who changed shape during the fight needs both put right (Druid -> Wild Shape, p. 42,
    rules/SRD_CC_v5.2.pdf).
    """
    from srd.wild_shape import active_form

    own = before.wild_shape_backup.get("strength", before.strength)
    form = active_form(unit)
    if form is None:
        unit.strength = own
        return
    unit.strength = form.scores[0]
    unit.wild_shape_backup = {**unit.wild_shape_backup, "strength": own}


def _return_dive_gear(rec, unit: Unit) -> None:
    """Take off what the Smoking Bay dive lent: breath, tidal cloak and Reef Trident.

    The next dive hands them out again from the arc's own state. A Water Breathing or Magic
    Weapon spell keeps its own source or timer, so it stays.
    """
    lent = {"cloak_of_the_tides"}
    if "water_breathing" not in unit.managed_conditions:
        lent.add("water_breathing")
    trident = (
        "magic_weapon" in unit.conditions
        and "magic_weapon" not in unit.timed_conditions
        and unit.concentrating_ability != "magic_weapon"
    )
    if trident:
        lent.add("magic_weapon")
    unit.conditions = [c for c in unit.conditions if c not in lent]
    if trident and not unit.wild_shape_backup:
        gear.apply_stats(rec, unit, rec)  # The trident had changed the damage type.


def _end_arena_concentration(game: GameSession, party_ids: set[str]) -> None:
    """End each hero's Concentration whose targets, area or creatures stay behind in the arena.

    Rules Glossary -> Concentration (p. 179), rules/SRD_CC_v5.2.pdf. The districts have the
    same rule (`adventure/district_combat.py`): a spell on the party itself goes on.
    """
    for uid in party_ids:
        unit = game.units[uid]
        held = [area for area in unit.area_effects if not area.meta.get("non_concentration")]
        if held or unit.concentrating_ability in _ARENA_CREATURE_SPELLS:
            game._end_concentration(uid)
        elif unit.concentration_target_ids:
            unit.concentration_target_ids = [i for i in unit.concentration_target_ids if i in party_ids]
            if not unit.concentration_target_ids:
                game._end_concentration(uid)


def _reconcile_arena_party_to_state(state, game: GameSession, stored: StoredArcRecord | None = None) -> None:
    """Copy real combat HP, hp_max_reduction, spell slots, consumables, and corroded gear back to State9.

    Never mutates the live `game.units` in place so failed staging or commits leave the arena untouched.
    """
    from srd.regional_preps import shift_gear_bonus
    from srd.status import remove_status

    party_ids = set(state.party.units)
    game = deepcopy(game)  # Ending a spell reaches other units, so work on a whole copy.
    _end_arena_concentration(game, party_ids)
    for uid in party_ids:
        unit = game.units[uid]
        remove_status(unit, spell="grapple")
        # Clear arena-bound Grappled/Restrained conditions (e.g. Ostrobard Griffon Rend
        # and Roc Talons; Rules Glossary -> Grappled p. 182, Restrained p. 187,
        # rules/SRD_CC_v5.2.pdf) so defeated/escaped grapples cannot persist past combat.
        remove_status(unit, condition="grappled")
        remove_status(unit, condition="restrained")
        unit.dragging = False
        # Clear temporary Coven ward aura copy after the single sanctified encounter.
        unit.status_sources = [e for e in unit.status_sources if not (e.get("spell") == "aura_of_life" and e.get("source") == "coven_marsh_ward")]
        for prep, field in _PREP_GEAR_BONUSES.items():
            if prep in unit.conditions:
                shift_gear_bonus(unit, field, -1)
        unit.conditions = [c for c in unit.conditions if c not in _PREP_CONDITIONS]
        _clear_combat_only_effects(unit, party_ids)
        _return_dive_gear(state.party.records[uid], unit)
        if isinstance(unit.spell_modifiers, dict):
            unit.spell_modifiers.pop("ostrobard_grapple", None)
            unit.spell_modifiers.pop("gw_constrict_grapple", None)
            unit.spell_modifiers.pop("nw_mandible_grapple", None)
            unit.spell_modifiers.pop("ci_adhesive_grapple", None)
            unit.spell_modifiers.pop("ci_vampire_grapple", None)
            if unit.spell_modifiers.pop("ci_str_drain", None):
                _restore_drained_strength(unit, state.party.units[uid])
            if unit.spell_modifiers.pop("dragon_mountain_temp_fire_res", None):
                unit.damage_resistances = [r for r in unit.damage_resistances if r != "fire"]
            if unit.spell_modifiers.pop("western_wilds_temp_acid_res", None):
                unit.damage_resistances = [r for r in unit.damage_resistances if r != "acid"]
            if unit.spell_modifiers.pop("southern_frontier_temp_fire_res", None):
                unit.damage_resistances = [r for r in unit.damage_resistances if r != "fire"]
            if unit.spell_modifiers.pop("southern_frontier_temp_poison_adv", None):
                unit.save_advantages = [s for s in unit.save_advantages if s != "poisoned"]
            if unit.spell_modifiers.pop("greywoods_temp_fire_res", None):
                unit.damage_resistances = [r for r in unit.damage_resistances if r != "fire"]
            if unit.spell_modifiers.pop("greywoods_temp_poison_adv", None):
                unit.save_advantages = [s for s in unit.save_advantages if s != "poisoned"]
            if unit.spell_modifiers.pop("northeast_temp_necrotic_res", None):
                unit.damage_resistances = [r for r in unit.damage_resistances if r != "necrotic"]
            if unit.spell_modifiers.pop("northeast_temp_acid_res", None):
                unit.damage_resistances = [r for r in unit.damage_resistances if r != "acid"]
            if unit.spell_modifiers.pop("castle_intrigue_temp_poison_res", None):
                unit.damage_resistances = [r for r in unit.damage_resistances if r != "poison"]
            if unit.spell_modifiers.pop("castle_intrigue_temp_poison_adv", None):
                unit.save_advantages = [s for s in unit.save_advantages if s != "poisoned"]
        if not any(e.get("spell") == "aura_of_life" for e in unit.status_sources):
            unit.conditions = [c for c in unit.conditions if c != "aura_of_life"]
        stand_outside_combat(unit)
        rec = state.party.records[uid]
        rec.hp, rec.hp_max = unit.hp, unit.hp_max
        rec.hp_max_reduction = unit.hp_max_reduction
        from adventure.wand_campaign import reconcile_wand_from_unit
        reconcile_wand_from_unit(rec, unit)
        if game.consumable_stock is not None and uid in game.consumable_stock.characters:
            rec.stash = [i.model_copy(deep=True) for i in game.consumable_stock.characters[uid].stash]
        copied = durable_copy(unit)
        existing = state.party.units[uid]
        for field_name in type(existing).model_fields:
            setattr(existing, field_name, deepcopy(getattr(copied, field_name)))
    if stored is not None and game.consumable_stock is not None and stored.active_arc == "raven":
        stored.raven_shared_consumables = {k: int(v) for k, v in game.consumable_stock.shared.items() if int(v) > 0}


def _apply_combat_settlement_via_adapter(
    session,
    work,
    stored: StoredArcRecord,
    ctx: ArcCombatContext,
    *,
    won: bool,
    invoke: Callable[
        [RegionalArcAdapter, ArcSliceSnapshot, ArcSharedResources, ArcCombatResultInput],
        ArcSettlementOutcome,
    ],
) -> None:
    st = work.state
    adapter = REGIONAL_ARC_REGISTRY.get(ctx.arc)
    _reconcile_arena_party_to_state(st, ctx.game, stored)
    snap = _slice_snapshot_from_stored(stored, ctx.arc)
    resources = _shared_resources_from_state(session, st, rng=work.rng)
    result_input = _combat_result_input_from_ctx(ctx, won=won)
    outcome = invoke(adapter, snap, resources, result_input)
    if won and not outcome.resource_delta.recover_all_downed_to_1hp:
        _stabilize_downed_party_on_victory(st, work.rng)
    _apply_resource_delta(
        session,
        work,
        outcome.resource_delta,
        rng_state=outcome.rng_state,
        revive_dead=not won,
    )
    if won:
        from adventure.merchants import grant_encounter_magic_loot
        magic_notes = grant_encounter_magic_loot(st, ctx.encounter_id, rng=work.rng)
        if magic_notes:
            work.notes.extend(magic_notes)
    _write_slice_snapshot_to_stored(stored, outcome.staged_snapshot)


def _settle_arc_combat_ctx(
    session,
    ctx: ArcCombatContext,
    *,
    expected_revision: int | None = None,
) -> bool:
    """Atomically settle one resolved regional combat context (`Work`, `RNG`, `RegionalSnapshot`)."""
    from adventure.district_combat import resolved as arena_resolved

    if not arena_resolved(ctx.game):
        return False

    with session._lock:
        target_revision = session._work.state.revision if expected_revision is None else expected_revision
        won = not ctx.game.combat_wiped
        staged_holder: list[tuple[StoredArcRecord, RegionMigrationProvenance | None] | None] = [None]

        def mutate(work):
            stored, provenance = _load_working_arc_record(session)
            _apply_combat_settlement_via_adapter(
                session,
                work,
                stored,
                ctx,
                won=won,
                invoke=lambda adapter, snap, res, ri: adapter.settle_combat(snap, res, ri),
            )
            staged_holder[0] = (stored, provenance)

        def resolve_region(work) -> RegionalSnapshot:
            entry = staged_holder[0]
            if entry is None:
                raise ValueError("staged_regional_settlement_missing")
            stored, provenance = entry
            return RegionalSnapshot.from_stored_arc(
                stored,
                campaign_id=session.instance_id,
                revision=work.state.revision,
                provenance=provenance,
            )

        session._transaction_with_region(
            target_revision,
            mutate,
            region=resolve_region,
            arc_combat=None,
        )
        return True


def settle_active_arc_combat_if_done(session, *, expected_revision: int | None = None) -> bool:
    """If an active Borders/Legacy/Raven/Vasan/Smoking Bay tactical arena has finished, reconcile outcome atomically."""
    with session._lock:
        ctx: ArcCombatContext | None = getattr(session, "_arc_combat", None)
        if ctx is None:
            return False
        return _settle_arc_combat_ctx(session, ctx, expected_revision=expected_revision)


def stage_and_commit_arc_combat_action(
    session,
    action,
    *,
    expected_revision: int,
    playback_id: int | None = None,
    playback_epoch: str | None = None,
    validate_playback: bool = True,
):
    """Validate revision & durable owner, stage regional combat action, and commit/settle atomically.

    Exported for P4 (`campaign_api.py`, `session_runtime.py`, `campaign_combat.py`):
    1. Validates `expected_revision == session.state.revision` and durable owner
       revision in `CampaignStore` BEFORE touching the live `_arc_combat` arena.
    2. Validates `playback_id` and `playback_epoch` on playback ack actions.
    3. Applies `action` on a deep-copied disposable arena so rejected actions or
       failed outgoing projections/settlements NEVER leak live mutations.
    4. If combat continues: validates outgoing `CampaignView` via `project_staged_view`,
       then publishes `session._arc_combat = staged_ctx` and returns `(view, False)`.
    5. If combat finished: settles outcome + rewards + regional snapshot in ONE
       atomic `CampaignStore.put_with_region` transaction, clears `session._arc_combat = None`
       ONLY after commit succeeds, and returns `(view, True)`.
    """
    from adventure.district import IntentError
    from adventure.district_combat import resolved as arena_resolved
    import campaign_api_models as api_models
    from campaign_live_checkpoint import build_staged_regional_checkpoint
    from campaign_manual_saves import CombatEvent
    from campaign_player import project, project_staged_view
    from models import GameAction
    from pydantic import TypeAdapter
    from runtime_ids import identities

    with session._lock:
        session.validate_revision_and_owner(expected_revision)
        ctx: ArcCombatContext | None = getattr(session, "_arc_combat", None)
        if ctx is None:
            raise IntentError("no_active_combat")
        if isinstance(action, dict):
            action = TypeAdapter(GameAction).validate_python(action)
        action_type = getattr(action, "type", None)
        if validate_playback and action_type in {"settle_move", "settle_combat", "cancel_move"}:
            if (
                ctx.game._pending is None
                or playback_id != ctx.game._pending.id
                or playback_epoch != ctx.game._playback_epoch
            ):
                raise ArcPlaybackConflict("That animation has already ended. Refresh the expedition.")
        staged_ctx = deepcopy(ctx)
        with _capture_identities() as generated:
            staged_ctx.game.apply(action)
            staged_ctx.game.to_state()  # Same reason as at launch: reads must add nothing.
        if arena_resolved(staged_ctx.game):
            _settle_arc_combat_ctx(session, staged_ctx, expected_revision=expected_revision)
            return project(session), True
        view = project_staged_view(session, staged_arc_combat=staged_ctx)
        stream: RegionalLiveStream | None = getattr(session, "_arc_combat_live", None)
        next_events: list[Any] | None = None
        next_parent_id: str | None = None
        if stream is not None:
            combat_req = api_models.CombatRequest(
                revision=expected_revision,
                action=action,
                playback_id=playback_id,
                playback_epoch=playback_epoch,
            )
            next_events = [
                *stream.events,
                CombatEvent(request=combat_req.model_copy(deep=True), identities=list(generated)),
            ]
            store = getattr(session, "_store", None)
            # With autosave off the store would refuse the row anyway. The stream above
            # still grows, so a checkpoint is complete as soon as the player turns it on.
            if (
                store is not None
                and hasattr(store, "put_live_checkpoint")
                and store.get_preferences(session.instance_id).preferences.live_combat_autosave
            ):
                durable_record = session.saved_record()
                durable_region = read_authoritative_region(
                    session, allow_legacy_fallback=True, include_provenance=True
                )
                if durable_region is None:
                    raise ValueError("regional_checkpoint_requires_authoritative_region")
                candidate_cp = build_staged_regional_checkpoint(
                    work_state=session._work.state,
                    work_rng=session._work.rng,
                    record=durable_record,
                    region=durable_region,
                    ctx=staged_ctx,
                    origin=stream.origin,
                    origin_region=stream.origin_region,
                    events=next_events,
                    parent_checkpoint_id=stream.parent_checkpoint_id,
                )
                published = store.put_live_checkpoint(
                    candidate_cp,
                    expected_revision=expected_revision,
                    parent_checkpoint_id=stream.parent_checkpoint_id,
                )
                next_parent_id = candidate_cp.checkpoint_id if published else None
        session._arc_combat = staged_ctx
        if stream is not None and next_events is not None:
            stream.events = next_events
            stream.parent_checkpoint_id = next_parent_id
        return view, False


def concede_active_arc_combat(session, *, confirmed: bool, expected_revision: int) -> None:
    """Concede a defeated regional tactical battle cleanly without softlocking the expedition."""
    with session._lock:
        staged_holder: list[tuple[StoredArcRecord, RegionMigrationProvenance | None] | None] = [None]

        def mutate(work):
            ctx: ArcCombatContext | None = getattr(session, "_arc_combat", None)
            if ctx is None:
                raise ValueError("accept_defeat_unavailable")
            all_downed = not any(u.hp > 0 for u in ctx.game.units.values() if u.controller == "player")
            stored, provenance = _load_working_arc_record(session)
            _apply_combat_settlement_via_adapter(
                session,
                work,
                stored,
                ctx,
                won=False,
                invoke=lambda adapter, snap, res, ri: adapter.concede_combat(
                    snap,
                    res,
                    ri,
                    confirmed=confirmed,
                    all_players_downed=all_downed,
                ),
            )
            staged_holder[0] = (stored, provenance)

        def resolve_region(work) -> RegionalSnapshot:
            entry = staged_holder[0]
            if entry is None:
                raise ValueError("staged_regional_concession_missing")
            stored, provenance = entry
            return RegionalSnapshot.from_stored_arc(
                stored,
                campaign_id=session.instance_id,
                revision=work.state.revision,
                provenance=provenance,
            )

        session._transaction_with_region(
            expected_revision,
            mutate,
            region=resolve_region,
            arc_combat=None,
        )


def retreat_active_arc_combat(session, *, expected_revision: int) -> None:
    """Withdraw cleanly from an 0918 Legacy, Borders, Raven, Vasan, or Smoking Bay tactical battle."""
    with session._lock:
        staged_holder: list[tuple[StoredArcRecord, RegionMigrationProvenance | None] | None] = [None]

        def mutate(work):
            ctx: ArcCombatContext | None = getattr(session, "_arc_combat", None)
            if ctx is None:
                raise ValueError("retreat_not_available")
            stored, provenance = _load_working_arc_record(session)
            _apply_combat_settlement_via_adapter(
                session,
                work,
                stored,
                ctx,
                won=False,
                invoke=lambda adapter, snap, res, ri: adapter.retreat_combat(snap, res, ri),
            )
            staged_holder[0] = (stored, provenance)

        def resolve_region(work) -> RegionalSnapshot:
            entry = staged_holder[0]
            if entry is None:
                raise ValueError("staged_regional_retreat_missing")
            stored, provenance = entry
            return RegionalSnapshot.from_stored_arc(
                stored,
                campaign_id=session.instance_id,
                revision=work.state.revision,
                provenance=provenance,
            )

        session._transaction_with_region(
            expected_revision,
            mutate,
            region=resolve_region,
            arc_combat=None,
        )


# ---------------------------------------------------------------------------
# Atomic Regional Arc Intent Dispatcher (Unified Registry Coordinator)
# ---------------------------------------------------------------------------


def execute_regional_arc_intent(
    session,
    *,
    arc: Literal["hub", "borders", "legacy", "raven", "vasan", "smoking_bay", "ostrobard", "dragon_mountain", "western_wilds", "southern_frontier", "greywoods_shire", "northeast_wilds", "castle_intrigue"],
    method: str,
    params: dict[str, Any],
    expected_revision: int,
) -> None:
    """Execute one backend-authoritative Borders/Legacy/Raven/Vasan/Smoking Bay action atomically."""
    from runtime_ids import identities
    import campaign_api_models as api_models
    from campaign_live_checkpoint import build_staged_regional_checkpoint
    from campaign_manual_saves import IntentEvent

    staged_holder: list[tuple[StoredArcRecord, RegionMigrationProvenance | None] | None] = [None]
    new_combat: list[ArcCombatContext] = []
    launch_identities: list[str] = []
    launch_cp_holder: list[Any] = [None]
    origin_holder: list[Any] = [None, None]
    raw_params = dict(params)

    def _apply_intent(work, stored: StoredArcRecord, params: dict[str, Any]):
        st = work.state
        needs_ww = (
            arc == "western_wilds"
            or method in ("enter_western_wilds", "advance_western_wilds_slice2")
            or stored.western_wilds_json is not None
        )
        needs_sf = (
            arc == "southern_frontier"
            or method in ("enter_southern_frontier", "advance_southern_frontier_slice2")
            or stored.southern_frontier_json is not None
        )
        needs_gw = (
            arc == "greywoods_shire"
            or method in ("enter_greywoods_shire", "advance_greywoods_shire_slice2")
            or stored.greywoods_shire_json is not None
        )
        needs_nw = (
            arc == "northeast_wilds"
            or method in ("enter_northeast_wilds", "advance_northeast_wilds_slice2")
            or stored.northeast_wilds_json is not None
        )
        needs_ci = (
            arc == "castle_intrigue"
            or method in ("enter_castle_intrigue", "advance_castle_intrigue_slice2")
            or stored.castle_intrigue_json is not None
        )
        _ensure_k1_k3_initialized(
            st,
            include_western_wilds=needs_ww,
            include_southern_frontier=needs_sf,
            include_greywoods_shire=needs_gw,
            include_northeast_wilds=needs_nw,
            include_castle_intrigue=needs_ci,
        )

        # ---- Hub / arc switching ----
        if arc == "hub":
            if method == "return_to_castle":
                stored.active_arc = "none"
                return
            entry_adapter = REGIONAL_ARC_REGISTRY.resolve_entry_method(method)
            if entry_adapter is not None:
                _dispatch_adapter_entry(session, work, stored, entry_adapter, method=method, params=params)
                return
            raise ValueError(f"unknown_hub_arc_method:{method}")

        # ---- Registered regional arc adapters (Borders, Legacy, Raven, Vasan, Smoking Bay) ----
        adapter = REGIONAL_ARC_REGISTRY.get(arc)
        _dispatch_adapter_command(
            session,
            work,
            stored,
            adapter,
            method=method,
            params=params,
            new_combat=new_combat,
        )

    def mutate(work):
        stored, provenance = _load_working_arc_record(session)
        new_combat.clear()
        launch_identities.clear()
        origin_holder[0] = None
        origin_holder[1] = None
        with _capture_identities() as generated:
            _apply_intent(work, stored, dict(raw_params))
        # Promote Blackmarsh region-flag relics into real equippable ItemStack entries (idempotent).
        from adventure.merchants import promote_relic_to_carried
        if stored.smoking_bay_json:
            import json as _json_relic
            sb_raw = _json_relic.loads(stored.smoking_bay_json)
            for relic_id in (sb_raw.get("viz", {}).get("permanent_items") or ()):
                if relic_id in {"trident_of_the_reef_plus1", "cloak_of_the_tides", "pearl_of_viz_power"}:
                    promote_relic_to_carried(work.state, relic_id)
        if stored.western_wilds_json:
            import json as _json_relic
            ww_raw = _json_relic.loads(stored.western_wilds_json)
            for relic_id in (ww_raw.get("bolzak_commissions_owned") or ()):
                if relic_id == "bolzak_acid_mantle":
                    promote_relic_to_carried(work.state, relic_id)
        launch_identities.extend(generated)
        if new_combat:
            origin_record = session.saved_record()
            existing_origin_region = read_authoritative_region(
                session, allow_legacy_fallback=True, include_provenance=True
            )
            if existing_origin_region is not None and existing_origin_region.revision == origin_record.revision:
                origin_region = existing_origin_region.model_copy(deep=True)
            else:
                origin_region = RegionalSnapshot.from_stored_arc(
                    StoredArcRecord(),
                    campaign_id=session.instance_id,
                    revision=origin_record.revision,
                )
            origin_holder[0] = origin_record
            origin_holder[1] = origin_region
        staged_holder[0] = (stored, provenance)

    def resolve_region(work) -> RegionalSnapshot:
        entry = staged_holder[0]
        if entry is None:
            raise ValueError("staged_regional_intent_missing")
        stored, provenance = entry
        return RegionalSnapshot.from_stored_arc(
            stored,
            campaign_id=session.instance_id,
            revision=work.state.revision,
            provenance=provenance,
        )

    with session._lock:
        if getattr(session, "_arc_combat", None) is not None:
            if method == "retreat_active_combat":
                retreat_active_arc_combat(session, expected_revision=expected_revision)
                return
            session.validate_revision_and_owner(expected_revision)
            raise ValueError("finish_active_arc_combat_first")

        def _build_launch_event() -> IntentEvent:
            req = api_models.IntentRequest(
                revision=origin_holder[0].revision,
                intent=api_models.RegionalArcIntent(
                    type="regional_arc", arc=arc, method=method, params=dict(raw_params)
                ),
            )
            return IntentEvent(request=req, identities=list(launch_identities))

        def resolve_live_checkpoint(work, record, region):
            launch_cp_holder[0] = None
            if not new_combat or region is None or arc == "hub":
                return None
            cp = build_staged_regional_checkpoint(
                work_state=work.state,
                work_rng=work.rng,
                record=record,
                region=region,
                ctx=new_combat[0],
                origin=origin_holder[0],
                origin_region=origin_holder[1],
                events=[_build_launch_event()],
                parent_checkpoint_id=None,
            )
            launch_cp_holder[0] = cp
            return cp

        session._transaction_with_region(
            expected_revision,
            mutate,
            region=resolve_region,
            resolve_arc_combat=lambda: (new_combat[0] if new_combat else REGION_ARC_COMBAT_UNCHANGED),
            resolve_live_checkpoint=resolve_live_checkpoint,
        )
        if new_combat:
            published_id: str | None = None
            store = getattr(session, "_store", None)
            if launch_cp_holder[0] is not None and store is not None and hasattr(store, "get_live_checkpoint"):
                live_read = store.get_live_checkpoint(session.instance_id)
                if (
                    live_read.row_present
                    and live_read.index is not None
                    and live_read.index.checkpoint_id == launch_cp_holder[0].checkpoint_id
                ):
                    published_id = launch_cp_holder[0].checkpoint_id
            session._arc_combat_live = RegionalLiveStream(
                origin=origin_holder[0],
                origin_region=origin_holder[1],
                events=[_build_launch_event()],
                parent_checkpoint_id=published_id,
            )


# ---------------------------------------------------------------------------
# Backend-Authoritative View Builders
# ---------------------------------------------------------------------------


def project_regional_arcs(session, *, _state=None) -> RegionalArcsView:
    """Build the backend-authoritative 5-arc regional view embedded in CampaignView."""
    state = session.state if _state is None else _state
    stored = _read_stored_arc_for_projection(session)
    levels = [u.class_level for u in state.party.units.values()] or [1]
    at_hub = state.location in CASTLE_HUB_LOCATIONS

    harbor_text: tuple[str, str] | None = None
    if hasattr(session, "locations") and "loc.bm.harbor" in session.locations and hasattr(session, "texts"):
        hloc = session.locations["loc.bm.harbor"]
        hname = session.texts.get(hloc.name.text_id)
        desc_ref = getattr(hloc.description, "fallback", hloc.description)
        hdesc = session.texts.get(desc_ref.text_id) if hasattr(desc_ref, "text_id") else None
        if hname is not None and hdesc is not None:
            harbor_text = (hname.text, hdesc.text)

    proj_resources = _shared_resources_from_state(
        session,
        state,
        rng=random.Random(0),
        harbor_text=harbor_text,
    )
    proj_request = ArcProjectionRequest(
        active_arc=stored.active_arc,
        at_castle_hub=at_hub,
        campaign_mode=state.mode,
    )
    adapter_projections: dict[ArcName, ArcProjectionOutcome] = {
        reg_arc: REGIONAL_ARC_REGISTRY.get(reg_arc).project_view(
            _slice_snapshot_from_stored(stored, reg_arc),
            proj_resources,
            proj_request,
        )
        for reg_arc in REGIONAL_ARC_REGISTRY.registered_arcs()
    }

    available: list[ArcOptionView] = []
    for reg_arc in REGIONAL_ARC_REGISTRY.registered_arcs():
        for opt in adapter_projections[reg_arc].available_options:
            available.append(
                ArcOptionView(
                    id=opt.id,
                    arc=opt.arc,
                    slice=opt.slice,
                    title=opt.title,
                    subtitle=opt.subtitle,
                    level_band=list(opt.level_band),
                    map_url=opt.map_url,
                    started=opt.started,
                    active=opt.active,
                    launch_intent=opt.launch_intent,
                )
            )

    # Context-aware 0913 hub hooks mounted right onto Castle Blackmarsh locations!
    hub_hooks: list[ArcActionButton] = []
    if state.mode == "explore" and stored.active_arc == "none":
        for reg_arc in REGIONAL_ARC_REGISTRY.registered_arcs():
            hub_hooks.extend(
                ArcActionButton.model_validate(h.model_dump())
                for h in adapter_projections[reg_arc].hub_hooks
            )

    ctx: ArcCombatContext | None = getattr(session, "_arc_combat", None)
    combat_banner = (
        ArcCombatBanner(
            arc=ctx.arc,
            encounter_id=ctx.encounter_id,
            title=ctx.title,
            can_retreat_bluff=ctx.can_retreat_bluff,
            can_withdraw=ctx.can_withdraw,
            sunlight_active=ctx.sunlight_active,
            coven_ward_active=ctx.coven_ward_active,
        )
        if ctx is not None
        else None
    )

    def _adapter_view(arc_name: ArcName, view_cls: type[BaseModel]) -> Any:
        proj = adapter_projections.get(arc_name)
        if proj is None or proj.arc_view is None:
            return None
        return view_cls.model_validate(proj.arc_view)

    return RegionalArcsView(
        active_arc=stored.active_arc,
        party_min_level=min(levels),
        party_max_level=max(levels),
        at_castle_hub=at_hub,
        castle_location=state.location,
        available_arcs=available,
        hub_hooks=hub_hooks,
        borders=_adapter_view("borders", BordersArcView),
        legacy=_adapter_view("legacy", LegacyArcView),
        raven=_adapter_view("raven", RavenArcView),
        vasan=_adapter_view("vasan", VasanArcView),
        smoking_bay=_adapter_view("smoking_bay", SmokingBayArcView),
        ostrobard=_adapter_view("ostrobard", OstrobardArcView),
        dragon_mountain=_adapter_view("dragon_mountain", DragonMountainArcView),
        western_wilds=_adapter_view("western_wilds", WesternWildsArcView),
        southern_frontier=_adapter_view("southern_frontier", SouthernFrontierArcView),
        greywoods_shire=_adapter_view("greywoods_shire", GreywoodsShireArcView),
        northeast_wilds=_adapter_view("northeast_wilds", NortheastWildsArcView),
        castle_intrigue=_adapter_view("castle_intrigue", CastleIntrigueArcView),
        active_combat=combat_banner,
    )
