"""Typed regional arc-adapter contract for Blackmarsh L5+ campaign arcs (R6 Task A1a).

Defines the shared protocol, explicit shared-resource snapshot, staged arc slice
snapshot, typed entry/resume/command/projection/combat-setup/settlement operations,
typed error hierarchy matching `campaign_api` HTTP semantics, and adapter registry.

Design boundaries:
- Zero direct SQLite or sidecar storage reads/writes (adapters never import
  `sqlite3`, `ArcStore`, `CampaignStore`, or `persist`).
- Revision checking, CAS durability, and reward/ledger application to `Work.state`
  remain strictly under the common coordinator (`campaign_arcs.py` +
  `CampaignSession._transaction_with_region`).
- Zero imports from `campaign_arcs`, `campaign_api_models`, `campaign_player`,
  `campaign_api`, or the frontend visualizer so every arc adapter and wire model can
  depend on this module without circular imports.

Rules authority: `rules/SRD_CC_v5.2.pdf` only (attribution in `NOTICE`).
"""
from __future__ import annotations

from fast_copy import deepcopy
from dataclasses import dataclass, field
import random
from typing import Annotated, Any, Literal, Protocol, TypeVar, runtime_checkable

from pydantic import BaseModel, ConfigDict, Field, ValidationError

from adventure.campaign_regions import ActiveArc, ArcName, ArcSlice
from adventure.campaign_store import CampaignConflict
from adventure.district import IntentError
from adventure.k1_factions import FactionLedgerState
from adventure.k3_travel import TravelLedgerState
from storage_records import RecordUnavailable

StrictInt = Annotated[int, Field(strict=True)]
NatInt = Annotated[int, Field(strict=True, ge=0)]
PosInt = Annotated[int, Field(strict=True, gt=0)]
StrictStr = Annotated[str, Field(strict=True)]
StrictBool = Annotated[bool, Field(strict=True)]

ArcTarget = Literal["hub", "borders", "legacy", "raven", "vasan", "smoking_bay", "ostrobard", "dragon_mountain", "western_wilds", "southern_frontier", "greywoods_shire", "northeast_wilds", "castle_intrigue"]
ArcCombatMode = Literal["combat", "holmgang"]
ArcEntryTransition = Literal[
    "fresh",
    "resumed",
    "promoted_slice2",
    "preserved_slice2_over_slice1",
]
ArcSettlementKind = Literal["victory", "defeat", "retreat", "concede"]
ArcRestRecoveryKind = Literal["none", "short", "long"]

DESTRUCTIVE_TRANSITION_PARAMS: frozenset[str] = frozenset(
    {
        "reset",
        "force",
        "force_reset",
        "force_downgrade",
        "downgrade",
        "overwrite",
        "fresh",
        "restart",
        "clear",
    }
)


class _StrictContractModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


_ModelT = TypeVar("_ModelT", bound=BaseModel)


# ---------------------------------------------------------------------------
# Typed Error Contracts (Preserve campaign_api HTTP 400 / 409 Semantics)
# ---------------------------------------------------------------------------


class ArcAdapterError(IntentError):
    """Base validation/command rejection raised by regional arc adapters (HTTP 400)."""

    http_status: int = 400

    def __init__(
        self,
        message: str,
        *,
        code: str | None = None,
        arc: str | None = None,
        method: str | None = None,
        http_status: int = 400,
    ) -> None:
        super().__init__(message)
        self.code = code or message.split(":", 1)[0]
        self.arc = arc
        self.method = method
        self.http_status = http_status


class ArcUnknownCommandError(ArcAdapterError):
    """Raised when a command/method is unknown or not allowlisted for the arc/slice (HTTP 400)."""


class ArcInvalidParamsError(ArcAdapterError):
    """Raised when command/entry parameters fail strict typed validation (HTTP 400)."""


class ArcTransitionRejectedError(ArcAdapterError):
    """Raised when an arc state transition or precondition is disallowed (HTTP 400)."""


class ArcStateConflictError(CampaignConflict):
    """Raised on revision, owner, or active-combat conflict (HTTP 409)."""

    http_status: int = 409

    def __init__(
        self,
        message: str,
        *,
        code: str | None = None,
        arc: str | None = None,
        method: str | None = None,
    ) -> None:
        super().__init__(message)
        self.code = code or message.split(":", 1)[0]
        self.arc = arc
        self.method = method


class ArcCorruptStateError(RecordUnavailable):
    """Raised when a stored regional arc snapshot is incomplete or corrupt (HTTP 409)."""

    http_status: int = 409

    def __init__(
        self,
        message: str,
        *,
        code: str | None = None,
        arc: str | None = None,
    ) -> None:
        super().__init__(message)
        self.code = code or message.split(":", 1)[0]
        self.arc = arc


# ---------------------------------------------------------------------------
# Strict Parameter & Guard Helpers
# ---------------------------------------------------------------------------


def clone_rng(rng: random.Random) -> random.Random:
    """Return an independent Random instance with identical PRNG state."""
    cloned = random.Random()
    cloned.setstate(rng.getstate())
    return cloned


def reject_destructive_params(
    params: dict[str, Any],
    *,
    arc: ArcName,
    method: str,
    code_prefix: str | None = None,
) -> None:
    """Reject destructive reset/downgrade parameters without mutating state."""
    destructive = sorted(k for k in params if k in DESTRUCTIVE_TRANSITION_PARAMS)
    if destructive:
        prefix = code_prefix or f"destructive_{arc}_transition_rejected"
        raise ArcTransitionRejectedError(
            f"{prefix}:{','.join(destructive)}",
            code=prefix,
            arc=arc,
            method=method,
        )


def validate_typed_params(
    schema: type[_ModelT],
    params: Any,
    *,
    arc: ArcName,
    method: str,
    code_prefix: str | None = None,
) -> _ModelT:
    """Validate raw command parameters against a strict Pydantic model."""
    prefix = code_prefix or f"invalid_{arc}_params"
    if not isinstance(params, dict):
        raise ArcInvalidParamsError(
            f"{prefix}:params_must_be_object",
            code=prefix,
            arc=arc,
            method=method,
        )
    try:
        return schema.model_validate(params)
    except ValidationError as exc:
        raise ArcInvalidParamsError(
            f"{prefix}:{exc.errors()[0].get('msg', 'validation_failed')}",
            code=prefix,
            arc=arc,
            method=method,
        ) from exc


# ---------------------------------------------------------------------------
# Explicit Shared-Resource & Staged Arc Snapshot Inputs
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class ArcHeroSnapshot:
    """Read-only snapshot of one campaign hero passed to arc adapters."""

    id: str
    name: str
    class_kit: str
    class_level: int
    hp: int
    hp_max: int
    hp_max_reduction: int
    dead: bool
    strength: int
    dexterity: int
    constitution: int
    intelligence: int
    wisdom: int
    charisma: int
    proficiency_bonus: int
    skills: tuple[str, ...] = ()
    carried_item_ids: tuple[str, ...] = ()
    granted_abilities: tuple[str, ...] = ()
    conditions: tuple[str, ...] = ()


@dataclass
class ArcSharedResources:
    """Explicit shared campaign resources passed by the coordinator to arc adapters.

    Adapters treat `party_units`, `party_records`, `k1_factions`, `k3_travel`, and
    `rng` as staged inputs and NEVER write directly to SQLite or live `CampaignSession`.
    """

    campaign_id: str
    revision: int
    location: str
    mode: str
    elapsed_rounds: int
    party_gp: int
    party_xp_remainder: int
    party_units: dict[str, Any]
    party_records: dict[str, Any]
    k1_factions: FactionLedgerState
    k3_travel: TravelLedgerState
    rng: random.Random
    hub_locations: frozenset[str] = field(default_factory=frozenset)
    harbor_text: tuple[str, str] | None = None
    last_rest_round: int | None = None
    heroes: tuple[ArcHeroSnapshot, ...] = ()

    def __post_init__(self) -> None:
        if not self.heroes and self.party_units and self.party_records:
            built: list[ArcHeroSnapshot] = []
            for hid in sorted(self.party_records):
                rec = self.party_records[hid]
                unit = self.party_units[hid]
                built.append(
                    ArcHeroSnapshot(
                        id=hid,
                        name=str(getattr(rec, "name", hid)),
                        class_kit=str(getattr(unit, "class_kit", "")),
                        class_level=int(getattr(unit, "class_level", 1)),
                        hp=int(getattr(unit, "hp", 0)),
                        hp_max=int(getattr(unit, "hp_max", 0)),
                        hp_max_reduction=int(getattr(unit, "hp_max_reduction", 0)),
                        dead=bool(getattr(unit, "dead", False)),
                        strength=int(getattr(unit, "strength", 10)),
                        dexterity=int(getattr(unit, "dexterity", 10)),
                        constitution=int(getattr(unit, "constitution", 10)),
                        intelligence=int(getattr(unit, "intelligence", 10)),
                        wisdom=int(getattr(unit, "wisdom", 10)),
                        charisma=int(getattr(unit, "charisma", 10)),
                        proficiency_bonus=int(getattr(unit, "proficiency_bonus", 2)),
                        skills=tuple(getattr(rec, "skills", ()) or ()),
                        carried_item_ids=tuple(
                            str(getattr(item, "id", item))
                            for item in (getattr(rec, "carried", ()) or ())
                        ),
                        granted_abilities=tuple(getattr(unit, "granted_abilities", ()) or ()),
                        conditions=tuple(getattr(unit, "conditions", ()) or ()),
                    )
                )
            self.heroes = tuple(built)

    def clone(self) -> ArcSharedResources:
        """Return an isolated deep copy with an independent cloned PRNG."""
        return ArcSharedResources(
            campaign_id=self.campaign_id,
            revision=self.revision,
            location=self.location,
            mode=self.mode,
            elapsed_rounds=self.elapsed_rounds,
            party_gp=self.party_gp,
            party_xp_remainder=self.party_xp_remainder,
            party_units={k: deepcopy(v) for k, v in self.party_units.items()},
            party_records={k: deepcopy(v) for k, v in self.party_records.items()},
            k1_factions=self.k1_factions.model_copy(deep=True),
            k3_travel=self.k3_travel.model_copy(deep=True),
            rng=clone_rng(self.rng),
            hub_locations=self.hub_locations,
            harbor_text=self.harbor_text,
            last_rest_round=self.last_rest_round,
            heroes=self.heroes,
        )

    @classmethod
    def from_campaign_state(
        cls,
        state: Any,
        *,
        campaign_id: str = "",
        revision: int | None = None,
        rng: random.Random | None = None,
        hub_locations: frozenset[str] = frozenset(),
        harbor_text: tuple[str, str] | None = None,
    ) -> ArcSharedResources:
        """Construct an isolated deep-copied shared-resource snapshot from `State`."""
        resolved_rev = int(getattr(state, "revision", 0) if revision is None else revision)
        raw_k1 = getattr(state, "k1_factions", None)
        raw_k3 = getattr(state, "k3_travel", None)
        k1 = raw_k1.model_copy(deep=True) if isinstance(raw_k1, FactionLedgerState) else FactionLedgerState()
        k3 = raw_k3.model_copy(deep=True) if isinstance(raw_k3, TravelLedgerState) else TravelLedgerState()
        return cls(
            campaign_id=str(campaign_id),
            revision=resolved_rev,
            location=str(getattr(state, "location", "")),
            mode=str(getattr(state, "mode", "explore")),
            elapsed_rounds=int(getattr(state, "elapsed_rounds", 0)),
            party_gp=int(getattr(state.party, "currency_gp", 0)),
            party_xp_remainder=int(getattr(state.party, "xp_remainder", 0)),
            party_units={k: deepcopy(v) for k, v in state.party.units.items()},
            party_records={k: deepcopy(v) for k, v in state.party.records.items()},
            k1_factions=k1,
            k3_travel=k3,
            rng=clone_rng(rng) if rng is not None else random.Random(0),
            hub_locations=frozenset(hub_locations),
            harbor_text=harbor_text,
            last_rest_round=getattr(state, "last_rest_round", None),
        )


class ArcSliceSnapshot(_StrictContractModel):
    """Typed staged snapshot for a single regional arc (isolated from other arcs)."""

    arc: ArcName
    slice: ArcSlice | None = None
    snapshot_json: StrictStr | None = None
    messages: list[StrictStr] = Field(default_factory=list)
    shared_consumables: dict[StrictStr, NatInt] = Field(default_factory=dict)


# ---------------------------------------------------------------------------
# Typed Resource Deltas, Launch Specs, Combat Setup & Staged Outcomes
# ---------------------------------------------------------------------------


class ArcHeroDelta(_StrictContractModel):
    """Staged per-hero resource/vitality changes applied by the coordinator."""

    hp: NatInt | None = None
    hp_max: NatInt | None = None
    hp_max_reduction: NatInt | None = None
    dead: StrictBool | None = None


class ArcResourceDelta(_StrictContractModel):
    """Typed shared-resource delta returned by adapters for coordinator application."""

    xp_delta: NatInt = 0
    gold_gp_delta: StrictInt = 0
    sync_gold: StrictBool = False
    elapsed_rounds_delta: NatInt = 0
    rest_recovery: ArcRestRecoveryKind = "none"
    update_last_rest_round: StrictBool = False
    recover_all_downed_to_1hp: StrictBool = False
    hero_updates: dict[StrictStr, ArcHeroDelta] = Field(default_factory=dict)
    goodberries_consumed: dict[StrictStr, PosInt] = Field(default_factory=dict)
    k1_factions: FactionLedgerState | None = None
    k3_travel: TravelLedgerState | None = None
    work_notes: list[StrictStr] = Field(default_factory=list)


class ArcLaunchIntentSpec(_StrictContractModel):
    """Typed backend launch intent payload for arc cards and hub hooks."""

    type: Literal["regional_arc"] = "regional_arc"
    arc: ArcTarget
    method: StrictStr = Field(min_length=1)
    params: dict[StrictStr, Any] = Field(default_factory=dict)


class ArcCombatantSpec(_StrictContractModel):
    """Typed enemy combatant spawn specification for regional 3D combat."""

    actor_id: StrictStr = Field(min_length=1)
    name: StrictStr = Field(min_length=1)
    creature_ref: StrictStr = Field(min_length=1)
    x: StrictInt | None = None
    y: StrictInt | None = None


class ArcUnderwaterConfig(_StrictContractModel):
    """Typed SRD 5.2 underwater combat configuration (Smoking Bay)."""

    depth_feet: NatInt
    rough_water: StrictBool = False
    pillar_blessing_active: StrictBool = False
    water_breathing_active: StrictBool = False
    has_cloak_of_the_tides: StrictBool = False
    has_trident_of_the_reef: StrictBool = False


class ArcOstrobardPrepConfig(_StrictContractModel):
    """Typed Ostrobard Heartland & Dragonbane tactical preparation configuration."""

    pyrocantha_salve_active: StrictBool = False
    feather_charm_active: StrictBool = False
    camden_cold_iron_active: StrictBool = False
    dragonbane_volley_active: StrictBool = False


class ArcDragonMountainPrepConfig(_StrictContractModel):
    """Typed Dragon Alliances & the Mountain (L10–12) tactical preparation configuration."""

    fire_resistance_active: StrictBool = False
    anchor_bolts_active: StrictBool = False
    in_lair: StrictBool = False
    bound_guardian_pair: tuple[StrictStr, StrictStr] | None = None


class ArcWesternWildsPrepConfig(_StrictContractModel):
    """Typed Western Wilds & Oldan Hold (L6–11) tactical preparation configuration."""

    acid_resistance_active: StrictBool = False
    thunder_bomb_active: StrictBool = False
    viz_alloy_edge_active: StrictBool = False
    in_lair: StrictBool = False


class ArcSouthernFrontierPrepConfig(_StrictContractModel):
    """Typed Southern Frontier & Swamp Monolith (L6–10) tactical preparation configuration."""

    fire_ward_active: StrictBool = False
    silver_edge_active: StrictBool = False
    giant_bane_active: StrictBool = False
    bog_waders_active: StrictBool = False


class ArcGreywoodsShirePrepConfig(_StrictContractModel):
    """Typed Greywoods, Stardell Falls & Halfling Shire (L5–9) tactical preparation configuration."""

    viz_flask_active: StrictBool = False
    antivenom_active: StrictBool = False
    ash_ward_active: StrictBool = False
    alkali_lime_active: StrictBool = False


class ArcNortheastWildsPrepConfig(_StrictContractModel):
    """Typed Northeast Wilds & Crimson Hills (L7–11) tactical preparation configuration."""

    moon_salts_active: StrictBool = False
    pixie_bells_active: StrictBool = False
    ant_balm_active: StrictBool = False
    cold_iron_pitch_active: StrictBool = False


class ArcCastleIntriguePrepConfig(_StrictContractModel):
    """Typed Castle Blackmarsh Intrigue & Deeper Undercastle (L6–10) tactical preparation configuration."""

    antitoxin_active: StrictBool = False
    sun_lens_active: StrictBool = False
    vault_anchor_active: StrictBool = False
    alchemist_tinder_active: StrictBool = False


class ArcCombatSetup(_StrictContractModel):
    """Declarative staged tactical arena specification produced by an arc adapter."""

    arc: ArcName
    encounter_id: StrictStr = Field(min_length=1)
    title: StrictStr = Field(min_length=1)
    combatant_specs: list[ArcCombatantSpec] = Field(min_length=1)
    sunlight_active: StrictBool = False
    coven_ward_active: StrictBool = False
    enemy_surprised: StrictBool = False
    party_surprised: StrictBool = False
    can_retreat_bluff: StrictBool = False
    can_withdraw: StrictBool = True
    mode: ArcCombatMode = "combat"
    holmgang_leader_id: StrictStr | None = None
    shared_consumables: dict[StrictStr, NatInt] = Field(default_factory=dict)
    underwater: ArcUnderwaterConfig | None = None
    ostrobard_prep: ArcOstrobardPrepConfig | None = None
    dragon_mountain_prep: ArcDragonMountainPrepConfig | None = None
    western_wilds_prep: ArcWesternWildsPrepConfig | None = None
    southern_frontier_prep: ArcSouthernFrontierPrepConfig | None = None
    greywoods_shire_prep: ArcGreywoodsShirePrepConfig | None = None
    northeast_wilds_prep: ArcNortheastWildsPrepConfig | None = None
    castle_intrigue_prep: ArcCastleIntriguePrepConfig | None = None
    ragnar_sober: StrictBool | None = None
    extra_logs: list[tuple[StrictStr, StrictStr, StrictStr]] = Field(default_factory=list)


# ---------------------------------------------------------------------------
# Typed Operation Requests & Staged Outcomes (6 Core Operations)
# ---------------------------------------------------------------------------


class ArcEntryRequest(_StrictContractModel):
    """1. Entry / slice promotion request."""

    method: StrictStr = Field(min_length=1, default="enter")
    requested_slice: ArcSlice | None = None
    advance_slice2: StrictBool = False
    params: dict[StrictStr, Any] = Field(default_factory=dict)


class ArcEntryOutcome(_StrictContractModel):
    """Staged outcome of entering or promoting a regional arc."""

    arc: ArcName
    effective_slice: ArcSlice | None = None
    transition: ArcEntryTransition
    activate_arc: StrictBool = True
    staged_snapshot: ArcSliceSnapshot
    resource_delta: ArcResourceDelta = Field(default_factory=ArcResourceDelta)
    messages: list[StrictStr] = Field(default_factory=list)
    rng_state: Any = None


class ArcResumeRequest(_StrictContractModel):
    """2. Resume / rehydration request for an existing stored arc snapshot."""

    requested_slice: ArcSlice | None = None
    strict: StrictBool = True


class ArcResumeOutcome(_StrictContractModel):
    """Staged outcome of resuming/synchronizing an existing regional arc snapshot."""

    arc: ArcName
    present: StrictBool
    effective_slice: ArcSlice | None = None
    staged_snapshot: ArcSliceSnapshot
    resource_delta: ArcResourceDelta = Field(default_factory=ArcResourceDelta)
    messages: list[StrictStr] = Field(default_factory=list)
    rng_state: Any = None


class ArcCommandRequest(_StrictContractModel):
    """3. Command validation & execution request."""

    method: StrictStr = Field(min_length=1)
    params: dict[StrictStr, Any] = Field(default_factory=dict)
    hub_hook: StrictBool = False


class ValidatedArcCommand(_StrictContractModel):
    """Normalized, validated command metadata prior to execution."""

    arc: ArcName
    method: StrictStr = Field(min_length=1)
    canonical_method: StrictStr = Field(min_length=1)
    params: dict[StrictStr, Any] = Field(default_factory=dict)
    hub_hook: StrictBool = False
    is_combat_launch: StrictBool = False
    is_slice_advance: StrictBool = False


class ArcCommandOutcome(_StrictContractModel):
    """Staged outcome of applying a validated command to an arc snapshot."""

    arc: ArcName
    method: StrictStr = Field(min_length=1)
    activate_arc: StrictBool = True
    staged_snapshot: ArcSliceSnapshot
    resource_delta: ArcResourceDelta = Field(default_factory=ArcResourceDelta)
    combat_setup: ArcCombatSetup | None = None
    messages: list[StrictStr] = Field(default_factory=list)
    rng_state: Any = None


class ArcProjectionRequest(_StrictContractModel):
    """4. Read-only view projection request."""

    active_arc: ActiveArc = "none"
    at_castle_hub: StrictBool = False
    campaign_mode: StrictStr = "explore"


class ArcProjectedOption(_StrictContractModel):
    """Projected launcher card emitted by an adapter with backend-provided launch intent."""

    id: StrictStr = Field(min_length=1)
    arc: ArcName
    slice: ArcSlice
    title: StrictStr
    subtitle: StrictStr
    level_band: list[StrictInt]
    map_url: StrictStr
    started: StrictBool = False
    active: StrictBool = False
    launch_intent: ArcLaunchIntentSpec


class ArcProjectedAction(_StrictContractModel):
    """Projected action button / hub hook emitted by an adapter."""

    id: StrictStr = Field(min_length=1)
    label: StrictStr
    detail: StrictStr | None = None
    arc: ArcTarget
    method: StrictStr = Field(min_length=1)
    params: dict[StrictStr, Any] = Field(default_factory=dict)
    enabled: StrictBool = True
    reason: StrictStr | None = None
    category: StrictStr = "action"
    variant: Literal["default", "combat", "travel", "primary", "warning"] = "default"


class ArcProjectionOutcome(_StrictContractModel):
    """Read-only view projection output for one regional arc."""

    arc: ArcName
    available_options: list[ArcProjectedOption] = Field(default_factory=list)
    hub_hooks: list[ArcProjectedAction] = Field(default_factory=list)
    arc_view: Any | None = None
    can_advance_slice2: StrictBool = False


class ArcCombatSetupRequest(_StrictContractModel):
    """5. Tactical combat setup request."""

    encounter_id: StrictStr = Field(min_length=1)
    mode: ArcCombatMode = "combat"
    params: dict[StrictStr, Any] = Field(default_factory=dict)


class ArcCombatSetupOutcome(_StrictContractModel):
    """Staged outcome of setting up a regional tactical battle."""

    arc: ArcName
    activate_arc: StrictBool = True
    staged_snapshot: ArcSliceSnapshot
    resource_delta: ArcResourceDelta = Field(default_factory=ArcResourceDelta)
    combat_setup: ArcCombatSetup
    messages: list[StrictStr] = Field(default_factory=list)
    rng_state: Any = None


class ArcCombatResultInput(_StrictContractModel):
    """6. Resolved/aborted tactical combat input handed back to the arc adapter."""

    encounter_id: StrictStr = Field(min_length=1)
    title: StrictStr = Field(min_length=1)
    won: StrictBool
    mode: ArcCombatMode = "combat"
    holmgang_leader_id: StrictStr | None = None
    holmgang_leader_yielded: StrictBool = False
    fire_or_acid_used: StrictBool = False
    combat_log_texts: list[StrictStr] = Field(default_factory=list)
    shared_consumables: dict[StrictStr, NatInt] = Field(default_factory=dict)
    can_retreat_bluff: StrictBool = False
    can_withdraw: StrictBool = False


class ArcSettlementOutcome(_StrictContractModel):
    """Staged outcome of settling, retreating from, or conceding regional combat."""

    arc: ArcName
    outcome_kind: ArcSettlementKind
    staged_snapshot: ArcSliceSnapshot
    resource_delta: ArcResourceDelta = Field(default_factory=ArcResourceDelta)
    messages: list[StrictStr] = Field(default_factory=list)
    rng_state: Any = None


# ---------------------------------------------------------------------------
# Adapter Descriptor, Protocol & Registry (Zero Registry Edits for A2/A3)
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class ArcAdapterDescriptor:
    """Static metadata describing one regional arc adapter's capabilities."""

    arc: ArcName
    supported_slices: tuple[ArcSlice, ...]
    entry_methods: tuple[str, ...]
    slice2_advance_methods: tuple[str, ...] = ()
    combat_launch_method: str = "start_tactical_combat"
    method_aliases: dict[str, str] = field(default_factory=dict)
    allowed_methods_by_slice: dict[str, frozenset[str]] = field(default_factory=dict)


@runtime_checkable
class RegionalArcAdapter(Protocol):
    """Unified typed contract implemented by each regional arc adapter."""

    descriptor: ArcAdapterDescriptor

    def enter(
        self,
        snapshot: ArcSliceSnapshot,
        resources: ArcSharedResources,
        request: ArcEntryRequest,
    ) -> ArcEntryOutcome:
        """Validate and apply non-destructive arc entry or Slice 2 advancement."""

    def resume(
        self,
        snapshot: ArcSliceSnapshot,
        resources: ArcSharedResources,
        request: ArcResumeRequest,
    ) -> ArcResumeOutcome:
        """Rehydrate and synchronize an existing arc snapshot without resetting progress."""

    def validate_command(
        self,
        snapshot: ArcSliceSnapshot,
        resources: ArcSharedResources,
        request: ArcCommandRequest,
    ) -> ValidatedArcCommand:
        """Validate command allowlist and typed parameters with zero side effects."""

    def apply_command(
        self,
        snapshot: ArcSliceSnapshot,
        resources: ArcSharedResources,
        request: ArcCommandRequest,
    ) -> ArcCommandOutcome:
        """Execute a validated command on a cloned snapshot and return staged outcome."""

    def project_view(
        self,
        snapshot: ArcSliceSnapshot,
        resources: ArcSharedResources,
        request: ArcProjectionRequest,
    ) -> ArcProjectionOutcome:
        """Project read-only launcher options, hub hooks, and arc workspace view."""

    def setup_combat(
        self,
        snapshot: ArcSliceSnapshot,
        resources: ArcSharedResources,
        request: ArcCombatSetupRequest,
    ) -> ArcCombatSetupOutcome:
        """Validate and construct staged tactical combat setup for an encounter."""

    def settle_combat(
        self,
        snapshot: ArcSliceSnapshot,
        resources: ArcSharedResources,
        result: ArcCombatResultInput,
    ) -> ArcSettlementOutcome:
        """Stage victory or defeat aftermath without directly writing storage."""

    def retreat_combat(
        self,
        snapshot: ArcSliceSnapshot,
        resources: ArcSharedResources,
        result: ArcCombatResultInput,
    ) -> ArcSettlementOutcome:
        """Stage tactical withdrawal/retreat aftermath without writing storage."""

    def concede_combat(
        self,
        snapshot: ArcSliceSnapshot,
        resources: ArcSharedResources,
        result: ArcCombatResultInput,
        *,
        confirmed: bool,
        all_players_downed: bool,
    ) -> ArcSettlementOutcome:
        """Stage defeat concession aftermath after verifying confirmation & wipe."""


class RegionalArcRegistry:
    """In-memory adapter registry enforcing unique arc and entry-method ownership."""

    def __init__(self) -> None:
        self._adapters: dict[ArcName, RegionalArcAdapter] = {}
        self._entry_methods: dict[str, ArcName] = {}

    def register(self, adapter: RegionalArcAdapter) -> None:
        if not isinstance(adapter, RegionalArcAdapter):
            raise TypeError(f"invalid_arc_adapter_protocol:{type(adapter).__name__}")
        desc = adapter.descriptor
        if desc.arc in self._adapters:
            raise ValueError(f"duplicate_arc_adapter_registration:{desc.arc}")
        for method in desc.entry_methods:
            if method in self._entry_methods:
                raise ValueError(
                    f"duplicate_arc_entry_method:{method}:{self._entry_methods[method]}->{desc.arc}"
                )
        self._adapters[desc.arc] = adapter
        for method in desc.entry_methods:
            self._entry_methods[method] = desc.arc

    def get(self, arc: str) -> RegionalArcAdapter:
        if arc not in self._adapters:
            raise ArcUnknownCommandError(
                f"unknown_regional_arc:{arc}",
                code="unknown_regional_arc",
                arc=arc,
            )
        return self._adapters[arc]  # type: ignore[index]

    def resolve_entry_method(self, method: str) -> RegionalArcAdapter | None:
        arc = self._entry_methods.get(method)
        if arc is None:
            return None
        return self._adapters[arc]

    def adapters(self) -> tuple[RegionalArcAdapter, ...]:
        return tuple(self._adapters.values())

    def registered_arcs(self) -> tuple[ArcName, ...]:
        return tuple(self._adapters.keys())
