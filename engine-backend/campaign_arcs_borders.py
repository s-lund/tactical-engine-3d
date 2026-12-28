"""Borders regional arc adapter conforming to `campaign_arc_contract.py` (R6 Task A1b).

Adapts Blackmarsh — Rangers & Disputed Borders (Slice 1 + Slice 2) onto the unified
`RegionalArcAdapter` protocol with zero direct SQLite/storage coupling and zero
imports from `campaign_arcs`, `campaign_api_models`, `campaign_player`, or `campaign_api`.

Design boundaries:
- All entry, resume, command execution, view projection, combat setup, and combat
  settlement/retreat/concede operations run on cloned state/resources and return
  explicit staged snapshots and `ArcResourceDelta` objects.
- Preserves P5 non-destructive Slice 2 resume, lossless Slice 1 -> Slice 2 promotion,
  and strict allowlist / typed parameter validation (HTTP 400 on rejection).
- Rules authority: `rules/SRD_CC_v5.2.pdf` only (attribution in `NOTICE`).
"""
from __future__ import annotations

from copy import deepcopy
from typing import Annotated, Any, Literal

from pydantic import BaseModel, ConfigDict, Field, ValidationError

from adventure.borders_operations import (
    VALID_BORDERS_SLICES,
    BordersSlice1Session,
    BordersSlice2Session,
    load_slice1_fixture,
    resolve_borders_slice_entry,
)
from adventure.k1_factions import (
    BLACKMARSH_ALL_KNOWLEDGE,
    BLACKMARSH_FACTIONS,
    ReportStance,
    adjusted_service_cost_gp,
    faction_price_multiplier,
    is_rumor_refuted,
)
from adventure.k3_travel import (
    BLACKMARSH_BORDERS_ALL_LEGS,
    BLACKMARSH_BORDERS_CLOCKS,
    BLACKMARSH_BORDERS_LARGE_FORCES,
    BLACKMARSH_BORDERS_SIGNALS,
    BLACKMARSH_BORDERS_SLICE1_LEGS,
    BLACKMARSH_BORDERS_SLICE2_LEGS,
    CampSpellProtection,
    LargeForceState,
    inspect_party_camp_spells,
)
from campaign_arc_contract import (
    ArcAdapterDescriptor,
    ArcCombatResultInput,
    ArcCombatSetup,
    ArcCombatSetupOutcome,
    ArcCombatSetupRequest,
    ArcCombatantSpec,
    ArcCommandOutcome,
    ArcCommandRequest,
    ArcCorruptStateError,
    ArcEntryOutcome,
    ArcEntryRequest,
    ArcEntryTransition,
    ArcInvalidParamsError,
    ArcLaunchIntentSpec,
    ArcProjectedAction,
    ArcProjectedOption,
    ArcProjectionOutcome,
    ArcProjectionRequest,
    ArcResourceDelta,
    ArcRestRecoveryKind,
    ArcResumeOutcome,
    ArcResumeRequest,
    ArcSettlementOutcome,
    ArcSharedResources,
    ArcSlice,
    ArcSliceSnapshot,
    ArcTransitionRejectedError,
    ArcUnknownCommandError,
    NatInt,
    StrictBool,
    StrictInt,
    StrictStr,
    ValidatedArcCommand,
    reject_destructive_params,
    validate_typed_params,
)

# ---------------------------------------------------------------------------
# Synced Borders Scene, Portrait, Method & Encounter Constants
# ---------------------------------------------------------------------------

BORDERS_MAP_URL = "/assets/scenes/blackmarsh_borders/borders_region_map-v1.png"
BORDERS_SLICE2_MAP_URL = "/assets/scenes/blackmarsh_borders/wizards_ooze_keep-v1.png"

BORDERS_SCENES: dict[str, str] = {
    "loc.bm.harbor": "/assets/scenes/blackmarsh_borders/borders_region_map-v1.png",
    "loc.bmb1.fishing_dock": "/assets/scenes/blackmarsh_borders/fishing_island_tower-v1.png",
    "loc.bmb1.signal_tower": "/assets/scenes/blackmarsh_borders/fishing_island_tower-v1.png",
    "loc.bmb1.inuacus_gate": "/assets/scenes/blackmarsh_borders/inuacus_keep-v1.png",
    "loc.bmb1.inuacus_hall": "/assets/scenes/blackmarsh_borders/inuacus_keep-v1.png",
    "loc.bmb1.blackoak_gate": "/assets/scenes/blackmarsh_borders/blackoak_castle-v1.png",
    "loc.bmb1.blackoak_hall": "/assets/scenes/blackmarsh_borders/blackoak_castle-v1.png",
    "loc.bmb1.blackoak_stores": "/assets/scenes/blackmarsh_borders/blackoak_castle-v1.png",
    "loc.bmb1.caravan_ridge": "/assets/scenes/blackmarsh_borders/muncaester_caravan-v1.png",
    "loc.bmb1.caravan_wagons": "/assets/scenes/blackmarsh_borders/muncaester_caravan-v1.png",
    "loc.bmb1.caravan_hollow": "/assets/scenes/blackmarsh_borders/muncaester_caravan-v1.png",
    "loc.bmb2.keep_portico": "/assets/scenes/blackmarsh_borders/wizards_ooze_keep-v1.png",
    "loc.bmb2.keep_alembic_wing": "/assets/scenes/blackmarsh_borders/wizards_ooze_keep-v1.png",
    "loc.bmb2.keep_great_hall": "/assets/scenes/blackmarsh_borders/wizards_ooze_keep-v1.png",
    "loc.bmb2.march_ridge": "/assets/scenes/blackmarsh_borders/sigrun_march_road-v1.png",
    "loc.bmb2.march_baggage": "/assets/scenes/blackmarsh_borders/sigrun_march_road-v1.png",
    "loc.bmb2.march_command": "/assets/scenes/blackmarsh_borders/sigrun_march_road-v1.png",
    "loc.bmb2.jorvik_gate": "/assets/scenes/blackmarsh_borders/jorvik_manor-v1.png",
    "loc.bmb2.jorvik_market": "/assets/scenes/blackmarsh_borders/jorvik_manor-v1.png",
    "loc.bmb2.jorvik_manor": "/assets/scenes/blackmarsh_borders/jorvik_manor-v1.png",
}

BORDERS_PORTRAITS: dict[str, tuple[str, str, str]] = {
    "halvor": (
        "Harbormaster Halvor",
        "Fishing Island Watch-Captain",
        "/assets/sprites/portraits/harbormaster_halvor/harbormaster_halvor_portrait.png",
    ),
    "causari": (
        "Sir Causari",
        "Inuacus Keep Commander",
        "/assets/sprites/portraits/sir_causari/sir_causari_portrait.png",
    ),
    "sinerian": (
        "High Captain Sinerian",
        "Blackmarsh Rangers",
        "/assets/sprites/portraits/high_captain_sinerian/high_captain_sinerian_portrait.png",
    ),
    "sigrun": (
        "Sigrun the Boneless",
        "Brigand Warleader",
        "/assets/sprites/portraits/sigrun_the_boneless/sigrun_the_boneless_portrait.png",
    ),
    "maracan": (
        "Lord Maracan",
        "Lord of Jorvik",
        "/assets/sprites/portraits/lord_maracan/lord_maracan_portrait.png",
    ),
    "troll": (
        "Caravan Troll",
        "Muncaester Caravan Site",
        "/assets/sprites/portraits/troll/troll_portrait.png",
    ),
    "ochre_jelly": (
        "Ochre Jelly",
        "Shattered Alembic Wing",
        "/assets/sprites/portraits/ochre_jelly/ochre_jelly_portrait.png",
    ),
    "black_pudding": (
        "Black Pudding",
        "Ruined Great Hall",
        "/assets/sprites/portraits/black_pudding/black_pudding_portrait.png",
    ),
}

BORDERS_SLICE1_ALLOWED_METHODS: frozenset[str] = frozenset({
    "move_local",
    "travel_regional",
    "camp_rest",
    "cast_create_food_and_water",
    "buy_from_doran",
    "accept_signal_watch",
    "light_south_signal_tower",
    "resolve_shore_scouts",
    "settle_signal_watch",
    "hear_causari_rumor10",
    "inspect_inuacus_muster",
    "question_sir_causari",
    "file_causari_witness_report",
    "accept_caravan_commission",
    "claim_ranger_scout_intel",
    "resolve_troll_pack_with_srd_check",
    "collect_muncaester_ledger",
    "inspect_caravan_cache",
    "settle_caravan_commission",
})

BORDERS_SLICE2_ALLOWED_METHODS: frozenset[str] = frozenset({
    "move_local",
    "travel_regional",
    "advance_time",
    "inspect_keep_plaque",
    "resolve_ochre_jelly_encounter",
    "resolve_black_pudding_encounter",
    "cast_mending_on_gear",
    "settle_ooze_bounty",
    "accept_sigrun_dispatch",
    "resolve_sigrun_stage1_vanguard",
    "resolve_sigrun_stage2_baggage",
    "resolve_sigrun_stage3_command",
    "settle_sigrun_bounty",
    "resolve_blackoak_palisade_defense",
    "inspect_jorvik_market",
    "buy_jorvik_market_item",
    "brief_grand_kingdom_envoy",
    "negotiate_maracan_accord",
    "confront_maracan_retainers",
})

BORDERS_METHOD_ALIASES: dict[str, str] = {
    "camp_wilderness": "camp_rest",
    "buy_doran_item": "buy_from_doran",
    "resolve_troll_encounter": "resolve_troll_pack_with_srd_check",
}

BORDERS_PRESERVED_SLICE2_NOTE = (
    "Your Borders expedition has already moved on to Bright Ruins, Brigand March & Jorvik; "
    "resumed your current campaign instead of restarting the earlier watch."
)

BORDERS_ENCOUNTER_TITLES: dict[str, str] = {
    "encounter.bmb1.shore_scouts": "Raider Shore Scouts",
    "encounter.bmb1.troll_wagon_pack": "Muncaester Caravan Trolls",
    "encounter.bmb1.troll_prowlers": "Perimeter Prowler Trolls",
    "encounter.bmb1.troll_carrion_pair": "Carrion-Pit Trolls",
    "encounter.bmb2.ochre_jellies": "Alembic Wing Ochre Jellies",
    "encounter.bmb2.black_pudding": "Great Hall Black Pudding",
    "encounter.bm.0107.vanguard": "Sigrun's Vanguard Outriders",
    "encounter.bm.0107.supply_train": "Brigand Supply Train",
    "encounter.bm.0107.sigrun_command": "Sigrun's Command Tent",
    "encounter.bmb2.maracan_court": "Lord Maracan's Retainers",
}

_PORTRAIT_KEYS_BY_LOC: dict[str, list[str]] = {
    "loc.bmb1.fishing_dock": ["halvor"],
    "loc.bmb1.signal_tower": ["halvor"],
    "loc.bmb1.inuacus_gate": ["causari"],
    "loc.bmb1.inuacus_hall": ["causari"],
    "loc.bmb1.blackoak_gate": ["sinerian"],
    "loc.bmb1.blackoak_hall": ["sinerian"],
    "loc.bmb1.blackoak_stores": ["sinerian"],
    "loc.bmb1.caravan_ridge": ["troll"],
    "loc.bmb1.caravan_wagons": ["troll"],
    "loc.bmb1.caravan_hollow": ["troll"],
    "loc.bmb2.keep_portico": ["ochre_jelly"],
    "loc.bmb2.keep_alembic_wing": ["ochre_jelly"],
    "loc.bmb2.keep_great_hall": ["black_pudding"],
    "loc.bmb2.march_ridge": ["sigrun"],
    "loc.bmb2.march_baggage": ["sigrun"],
    "loc.bmb2.march_command": ["sigrun"],
    "loc.bmb2.jorvik_gate": ["maracan"],
    "loc.bmb2.jorvik_market": ["maracan"],
    "loc.bmb2.jorvik_manor": ["maracan"],
}

_ENTRY_TRANSITION_MAP: dict[str, ArcEntryTransition] = {
    "created_slice1": "fresh",
    "created_slice2": "fresh",
    "resumed_slice1": "resumed",
    "resumed_slice2": "resumed",
    "promoted_slice1_to_slice2": "promoted_slice2",
    "preserved_slice2_over_slice1": "preserved_slice2_over_slice1",
}


# ---------------------------------------------------------------------------
# Strict Command Parameter Schemas (Zero Implicit Coercion, Extra Forbidden)
# ---------------------------------------------------------------------------


class _StrictParams(BaseModel):
    model_config = ConfigDict(extra="forbid")


class _EmptyParams(_StrictParams):
    pass


class _StartCombatParams(_StrictParams):
    encounter_id: StrictStr = Field(min_length=1)


class _Slice1MoveLocalParams(_StrictParams):
    destination: StrictStr = Field(min_length=1)


class _Slice2MoveLocalParams(_StrictParams):
    target_location: StrictStr | None = Field(default=None, min_length=1)
    destination: StrictStr | None = Field(default=None, min_length=1)


class _Slice1TravelParams(_StrictParams):
    leg_id: StrictStr = Field(min_length=1)
    reverse: StrictBool = False
    scouting_succeeded: StrictBool = False


class _Slice2TravelParams(_StrictParams):
    leg_id: StrictStr = Field(min_length=1)
    reverse: StrictBool = False


class _CampRestParams(_StrictParams):
    rest_kind: Literal["short", "long"]
    interrupt_chance_pct: Annotated[int, Field(strict=True, ge=0, le=100)] = 25
    watch_perception_succeeded: StrictBool = False


class _OfferIdParams(_StrictParams):
    offer_id: StrictStr = Field(min_length=1)


class _LightSignalParams(_StrictParams):
    wait_for_relay: StrictBool = True


class _ShoreScoutsParams(_StrictParams):
    method: Literal["combat", "deterred"]


class _WitnessReportParams(_StrictParams):
    stance: ReportStance


class _TrollPackParams(_StrictParams):
    encounter_id: Literal[
        "encounter.bmb1.troll_wagon_pack",
        "encounter.bmb1.troll_prowlers",
        "encounter.bmb1.troll_carrion_pair",
    ]
    used_fire_or_acid: StrictBool
    method: Literal["combat", "driven_off"] = "combat"


class _InspectCacheParams(_StrictParams):
    best_perception_total: StrictInt


class _AdvanceTimeParams(_StrictParams):
    delta_rounds: NatInt


class _CastMendingParams(_StrictParams):
    weapon_id: StrictStr | None = Field(default=None, min_length=1)
    armor_id: StrictStr | None = Field(default=None, min_length=1)


class _OchreJellyParams(_StrictParams):
    primary_damage_type: StrictStr = Field(default="bludgeoning", min_length=1)


class _BlackPuddingParams(_StrictParams):
    split_damage_type: StrictStr = Field(default="bludgeoning", min_length=1)
    melee_nonmagical_hits: NatInt = 0
    pseudopod_hits_on_armor: NatInt = 0
    weapon_id: StrictStr = Field(default="longsword", min_length=1)
    armor_id: StrictStr = Field(default="chain_mail", min_length=1)
    armor_base_ac: StrictInt = 16


class _SigrunStage2Params(_StrictParams):
    method: Literal["combat", "sabotage"] = "combat"
    stealth_total: StrictInt = 0
    use_oil_or_fire: StrictBool = False


class _SigrunStage3Params(_StrictParams):
    method: Literal["combat", "parley_surrender"] = "combat"
    captains_down: StrictBool = True
    sigrun_bloodied: StrictBool = True


_SLICE1_PARAM_SCHEMAS: dict[str, type[BaseModel]] = {
    "move_local": _Slice1MoveLocalParams,
    "travel_regional": _Slice1TravelParams,
    "camp_rest": _CampRestParams,
    "cast_create_food_and_water": _EmptyParams,
    "buy_from_doran": _OfferIdParams,
    "accept_signal_watch": _EmptyParams,
    "light_south_signal_tower": _LightSignalParams,
    "resolve_shore_scouts": _ShoreScoutsParams,
    "settle_signal_watch": _EmptyParams,
    "hear_causari_rumor10": _EmptyParams,
    "inspect_inuacus_muster": _EmptyParams,
    "question_sir_causari": _EmptyParams,
    "file_causari_witness_report": _WitnessReportParams,
    "accept_caravan_commission": _EmptyParams,
    "claim_ranger_scout_intel": _EmptyParams,
    "resolve_troll_pack_with_srd_check": _TrollPackParams,
    "collect_muncaester_ledger": _EmptyParams,
    "inspect_caravan_cache": _InspectCacheParams,
    "settle_caravan_commission": _EmptyParams,
    "start_tactical_combat": _StartCombatParams,
}

_SLICE2_PARAM_SCHEMAS: dict[str, type[BaseModel]] = {
    "move_local": _Slice2MoveLocalParams,
    "travel_regional": _Slice2TravelParams,
    "advance_time": _AdvanceTimeParams,
    "inspect_keep_plaque": _EmptyParams,
    "resolve_ochre_jelly_encounter": _OchreJellyParams,
    "resolve_black_pudding_encounter": _BlackPuddingParams,
    "cast_mending_on_gear": _CastMendingParams,
    "settle_ooze_bounty": _EmptyParams,
    "accept_sigrun_dispatch": _EmptyParams,
    "resolve_sigrun_stage1_vanguard": _EmptyParams,
    "resolve_sigrun_stage2_baggage": _SigrunStage2Params,
    "resolve_sigrun_stage3_command": _SigrunStage3Params,
    "settle_sigrun_bounty": _EmptyParams,
    "resolve_blackoak_palisade_defense": _EmptyParams,
    "inspect_jorvik_market": _EmptyParams,
    "buy_jorvik_market_item": _OfferIdParams,
    "brief_grand_kingdom_envoy": _EmptyParams,
    "negotiate_maracan_accord": _EmptyParams,
    "confront_maracan_retainers": _EmptyParams,
    "start_tactical_combat": _StartCombatParams,
}


# ---------------------------------------------------------------------------
# Internal Cloned Session Synchronization & Projection Helpers
# ---------------------------------------------------------------------------


def _cloned_units(resources: ArcSharedResources) -> dict[str, Any]:
    return {k: deepcopy(v) for k, v in resources.party_units.items()}


def _snapshot_goodberry_counts(units: dict[str, Any]) -> dict[str, int]:
    counts: dict[str, int] = {}
    for hid, unit in units.items():
        mods = getattr(unit, "spell_modifiers", None)
        if isinstance(mods, dict):
            berries = mods.get("goodberries")
            if isinstance(berries, dict):
                counts[hid] = max(0, int(berries.get("count", 0)))
    return counts


def _diff_goodberries_consumed(before: dict[str, int], after: dict[str, int]) -> dict[str, int]:
    consumed: dict[str, int] = {}
    for hid, start_count in before.items():
        spent = start_count - after.get(hid, 0)
        if spent > 0:
            consumed[hid] = spent
    return consumed


def _sync_shared_ledgers_into_session(
    bsess: BordersSlice1Session | BordersSlice2Session,
    resources: ArcSharedResources,
) -> None:
    bsess.state.party_gp = resources.party_gp
    bsess.state.elapsed_rounds = max(bsess.state.elapsed_rounds, resources.elapsed_rounds)
    if resources.k1_factions.standings:
        bsess.state.k1_factions = resources.k1_factions.model_copy(deep=True)
    if resources.k3_travel.clocks:
        bsess.state.k3_travel = resources.k3_travel.model_copy(deep=True)
    if "force.bm.0107.sigrun" not in bsess.state.k3_travel.large_forces:
        bsess.state.k3_travel.large_forces["force.bm.0107.sigrun"] = LargeForceState(
            force_id="force.bm.0107.sigrun",
            nominal_force_size=115,
            clock_id="clock.bm.0107.sigrun_march",
        )


def _create_fresh_session(
    resources: ArcSharedResources,
    slice_name: ArcSlice,
) -> BordersSlice1Session | BordersSlice2Session:
    units = _cloned_units(resources)
    party_size = max(1, min(4, len(units)))
    if slice_name == "slice1":
        bsess: BordersSlice1Session | BordersSlice2Session = BordersSlice1Session(
            units=units,
            party_gp=resources.party_gp,
            party_size=party_size,
            seed=42,
        )
    else:
        bsess = BordersSlice2Session(
            units=units,
            party_gp=resources.party_gp,
            party_size=party_size,
            seed=107,
        )
    _sync_shared_ledgers_into_session(bsess, resources)
    return bsess


def _load_session(
    snapshot: ArcSliceSnapshot,
    resources: ArcSharedResources,
) -> BordersSlice1Session | BordersSlice2Session | None:
    if not snapshot.snapshot_json:
        if snapshot.slice is not None:
            raise ArcCorruptStateError(
                f"missing_stored_borders_snapshot:{snapshot.slice!r}",
                code="missing_stored_borders_snapshot",
                arc="borders",
            )
        return None
    if snapshot.slice not in VALID_BORDERS_SLICES:
        raise ArcCorruptStateError(
            f"invalid_stored_borders_slice:{snapshot.slice!r}",
            code="invalid_stored_borders_slice",
            arc="borders",
        )
    units = _cloned_units(resources)
    party_size = max(1, min(4, len(units)))
    try:
        if snapshot.slice == "slice1":
            bsess: BordersSlice1Session | BordersSlice2Session = BordersSlice1Session.from_snapshot_json(
                snapshot.snapshot_json,
                units=units,
            )
        else:
            bsess = BordersSlice2Session.from_snapshot_json(
                snapshot.snapshot_json,
                units=units,
                party_size=party_size,
            )
    except (ValidationError, ValueError) as exc:
        raise ArcCorruptStateError(
            f"corrupt_borders_snapshot:{exc}",
            code="corrupt_borders_snapshot",
            arc="borders",
        ) from exc
    _sync_shared_ledgers_into_session(bsess, resources)
    return bsess


def _portraits_for_location(loc_id: str) -> list[dict[str, str]]:
    out: list[dict[str, str]] = []
    for key in _PORTRAIT_KEYS_BY_LOC.get(loc_id, []):
        name, role, url = BORDERS_PORTRAITS[key]
        out.append({"id": key, "name": name, "role": role, "url": url})
    return out


def _format_command_messages(
    bsess: BordersSlice1Session | BordersSlice2Session,
    actual_method: str,
    result: Any,
) -> list[str]:
    if isinstance(result, str):
        return [result]
    if hasattr(result, "model_dump"):
        dumped = result.model_dump(mode="json")
        if actual_method == "camp_rest":
            return [
                f"{dumped['rest_kind'].title()} rest ({dumped['shelter_kind'].replace('_', ' ')}): "
                + ("completed undisturbed" if dumped["completed_undisturbed"] else "interrupted by night ambush")
                + (f", provisions: {dumped['provision_source']}" if dumped.get("provision_source") != "none" else "")
                + (f", blocked by {dumped['interrupt_blocked_by']}" if dumped.get("interrupt_blocked_by") else "")
                + (f", surprise prevented by {dumped['surprise_prevented_by']}" if dumped.get("surprise_prevented_by") else "")
                + "."
            ]
        if actual_method == "travel_regional":
            miles = int(dumped["hexes"]) * 5
            return [
                f"Traveled {miles} miles ({dumped['mode'].replace('_', ' ')}, provisions: {dumped['provision_source']}).",
                bsess.current_description(),
            ]
        return [bsess.current_description()]
    if isinstance(result, dict):
        summary_parts: list[str] = []
        if result.get("text"):
            summary_parts.append(str(result["text"]))
        if result.get("dialogue"):
            summary_parts.append(str(result["dialogue"]))
        if result.get("narration"):
            summary_parts.append(str(result["narration"]))
        if actual_method == "cast_mending_on_gear":
            repaired = [k.replace("_", " ").title() for k, ok in result.items() if ok]
            if repaired:
                summary_parts.append(f"Mending restored corroded gear: {', '.join(repaired)}.")
        if actual_method == "resolve_black_pudding_encounter":
            details = []
            if result.get("weapon_penalty"):
                details.append(f"nonmagical weapon {result['weapon_penalty']} hit")
            if result.get("armor_ac"):
                details.append(f"nonmagical armor now AC {result['armor_ac']}")
            if details:
                summary_parts.append(
                    f"Corrosive Form & Dissolving Pseudopod applied ({', '.join(details)}) — cast Mending to repair."
                )
        if result.get("xp"):
            summary_parts.append(f"Awarded {result['xp']} party XP.")
        if result.get("regenerated"):
            summary_parts.append(
                f"Troll regenerated to {result.get('troll_hp_after_regen', 15)} HP — Fire or Acid is required to finish it!"
            )
        return summary_parts or [bsess.current_description()]
    return [bsess.current_description()]


def _action_dict(
    *,
    id: str,
    label: str,
    arc: str = "borders",
    method: str,
    params: dict[str, Any] | None = None,
    detail: str | None = None,
    enabled: bool = True,
    reason: str | None = None,
    category: str = "action",
    variant: str = "default",
) -> dict[str, Any]:
    return {
        "id": id,
        "label": label,
        "detail": detail,
        "arc": arc,
        "method": method,
        "params": dict(params or {}),
        "enabled": enabled,
        "reason": reason,
        "category": category,
        "variant": variant,
    }


def _build_borders_view_dict(
    resources: ArcSharedResources,
    bsess: BordersSlice1Session | BordersSlice2Session,
    messages: list[str],
) -> dict[str, Any]:
    is_s1 = isinstance(bsess, BordersSlice1Session)
    slice_name: ArcSlice = "slice1" if is_s1 else "slice2"
    loc_id = bsess.state.location
    loc_map = bsess.locations if is_s1 else bsess.locs_by_id
    loc = loc_map[loc_id]
    loc_name = bsess.texts.get(loc.name.text_id, loc_id)
    loc_desc = bsess.current_description()
    if loc_id == "loc.bm.harbor" and resources.harbor_text is not None:
        loc_name, loc_desc = resources.harbor_text

    factions: list[dict[str, Any]] = []
    for fid, fdef in BLACKMARSH_FACTIONS.items():
        st_row = bsess.state.k1_factions.standings.get(fid)
        rep = st_row.reputation if st_row else fdef.initial_reputation
        tier = st_row.tier if st_row else "neutral"
        known = st_row.known_to_party if st_row else False
        factions.append(
            {
                "faction_id": fid,
                "name": fdef.name,
                "leader": fdef.leader_name,
                "reputation": rep,
                "tier": tier,
                "price_multiplier": faction_price_multiplier(bsess.state.k1_factions, fid),
                "known": known,
            }
        )

    knowledge: list[dict[str, Any]] = []
    for kid, entry in bsess.state.k1_factions.knowledge.items():
        if entry.status == "unheard":
            continue
        decl = BLACKMARSH_ALL_KNOWLEDGE.get(kid)
        if decl is None:
            continue
        knowledge.append(
            {
                "knowledge_id": kid,
                "summary": decl.summary,
                "status": entry.status,
                "canonical_truth": decl.canonical_truth,
                "evidence_note": entry.evidence_note,
            }
        )

    reports = [
        {
            "report_id": r.report_id,
            "subject_id": r.subject_id,
            "recipient_faction": r.recipient_faction,
            "stance": r.stance,
            "filed_round": r.filed_round,
        }
        for r in bsess.state.k1_factions.witness_reports.values()
    ]

    clocks = [
        {
            "clock_id": cid,
            "label": BLACKMARSH_BORDERS_CLOCKS[cid].label,
            "status": c.status,
            "elapsed_rounds": c.elapsed_rounds,
            "deadline_rounds": c.deadline_rounds,
            "stage": c.stage,
            "max_stages": c.max_stages,
            "stages_fired": list(c.stages_fired),
        }
        for cid, c in bsess.state.k3_travel.clocks.items()
        if cid in BLACKMARSH_BORDERS_CLOCKS
    ]

    signals = [
        {
            "signal_id": sid,
            "origin_hex": BLACKMARSH_BORDERS_SIGNALS[sid].origin_hex if sid in BLACKMARSH_BORDERS_SIGNALS else "0912",
            "status": s.status,
            "relay_destinations": (
                list(BLACKMARSH_BORDERS_SIGNALS[sid].relay_destinations)
                if sid in BLACKMARSH_BORDERS_SIGNALS
                else []
            ),
            "arrived_destinations": list(s.arrived_destinations),
        }
        for sid, s in bsess.state.k3_travel.signals.items()
    ]

    large_forces = [
        {
            "force_id": fid,
            "nominal_force_size": f.nominal_force_size,
            "completed_stages": list(f.completed_stages),
            "morale_disruption": f.morale_disruption,
            "signal_warned": f.signal_warned,
            "resolved": f.resolved,
            "outcome": f.outcome,
        }
        for fid, f in bsess.state.k3_travel.large_forces.items()
        if fid in BLACKMARSH_BORDERS_LARGE_FORCES
    ]

    prot: CampSpellProtection = inspect_party_camp_spells(
        resources.party_units,
        location_id=loc_id,
        current_round=bsess.state.elapsed_rounds,
        supplies=bsess.state.k3_travel.supplies,
    )
    active_camp = bsess.state.k3_travel.active_camp
    camp = {
        "rations_days": bsess.state.k3_travel.supplies.rations_days,
        "water_days": bsess.state.k3_travel.supplies.water_days,
        "tiny_hut_active": prot.tiny_hut_active,
        "rope_trick_active": prot.rope_trick_active,
        "alarm_active": prot.alarm_active,
        "alarm_mode": prot.alarm_mode,
        "goodberries_available": prot.goodberries_available,
        "create_food_active": prot.create_food_active,
        "last_camp_shelter": active_camp.shelter_kind if active_camp else None,
        "last_camp_note": (
            f"Blocked by {active_camp.interrupt_blocked_by}"
            if active_camp and active_camp.interrupt_blocked_by
            else f"Alerted by {active_camp.surprise_prevented_by}"
            if active_camp and active_camp.surprise_prevented_by
            else None
        ),
    }

    local_exits: list[dict[str, Any]] = []
    for dest in loc.local_exits:
        dest_loc = loc_map[dest]
        exit_enabled = True
        exit_reason: str | None = None
        if (
            is_s1
            and dest == "loc.bmb1.caravan_hollow"
            and bsess.state.encounters.get("encounter.bmb1.troll_wagon_pack") == "unresolved"
        ):
            exit_enabled = False
            exit_reason = "Clear the caravan trolls before entering Carrion Hollow."
        local_exits.append(
            _action_dict(
                id=f"local:{dest}",
                label=f"Move to {bsess.texts.get(dest_loc.name.text_id, dest)}",
                method="move_local",
                params={"destination" if is_s1 else "target_location": dest},
                enabled=exit_enabled,
                reason=exit_reason,
                category="local_exit",
                variant="travel",
            )
        )

    legs_dict = BLACKMARSH_BORDERS_SLICE1_LEGS if is_s1 else BLACKMARSH_BORDERS_SLICE2_LEGS
    if not is_s1:
        legs_dict = {
            **BLACKMARSH_BORDERS_SLICE2_LEGS,
            "leg.bm.0913_to_0407": BLACKMARSH_BORDERS_ALL_LEGS["leg.bm.0913_to_0407"],
        }
    travel_legs: list[dict[str, Any]] = []
    for leg_id, spec in legs_dict.items():
        if spec.origin == loc_id:
            if spec.destination not in loc_map:
                continue
            dest_name = bsess.texts.get(loc_map[spec.destination].name.text_id, spec.destination)
            miles = spec.hexes * 5
            cost_note = f" · {spec.charter_cost_gp} gp charter" if spec.charter_cost_gp else ""
            travel_legs.append(
                _action_dict(
                    id=f"leg:{leg_id}:fwd",
                    label=f"Travel to {dest_name} ({miles} mi · {spec.mode.replace('_', ' ')}{cost_note})",
                    detail=spec.distant_warning_note,
                    method="travel_regional",
                    params={
                        "leg_id": leg_id,
                        "reverse": False,
                        **({"scouting_succeeded": True} if is_s1 and spec.distant_warning_note else {}),
                    },
                    enabled=bsess.state.party_gp >= spec.charter_cost_gp,
                    reason=f"Requires {spec.charter_cost_gp} gp charter." if bsess.state.party_gp < spec.charter_cost_gp else None,
                    category="travel_leg",
                    variant="travel",
                )
            )
        elif spec.destination == loc_id:
            if spec.origin not in loc_map:
                continue
            orig_name = bsess.texts.get(loc_map[spec.origin].name.text_id, spec.origin)
            miles = spec.hexes * 5
            cost_note = f" · {spec.charter_cost_gp} gp charter" if spec.charter_cost_gp else ""
            travel_legs.append(
                _action_dict(
                    id=f"leg:{leg_id}:rev",
                    label=f"Return to {orig_name} ({miles} mi{cost_note})",
                    method="travel_regional",
                    params={"leg_id": leg_id, "reverse": True},
                    enabled=bsess.state.party_gp >= spec.charter_cost_gp,
                    reason=f"Requires {spec.charter_cost_gp} gp charter." if bsess.state.party_gp < spec.charter_cost_gp else None,
                    category="travel_leg",
                    variant="travel",
                )
            )

    actions: list[dict[str, Any]] = []
    if is_s1:
        s1 = bsess.state
        raider_clk = s1.k3_travel.clocks.get("clock.bm.0912.raider_watch")
        raider_open = raider_clk is None or raider_clk.status != "expired"
        if loc_id == "loc.bmb1.fishing_dock":
            if raider_open and s1.quests.get("quest.bmb1.signal_watch") == "offered":
                actions.append(
                    _action_dict(
                        id="b1:accept_signal",
                        label="Accept Halvor's Signal-Watch Commission",
                        method="accept_signal_watch",
                        variant="primary",
                    )
                )
            elif (
                raider_open
                and s1.quests.get("quest.bmb1.signal_watch") == "active"
                and s1.k3_travel.signals["signal.bm.0912.south_tower"].status == "relayed"
                and s1.encounters["encounter.bmb1.shore_scouts"] != "unresolved"
            ):
                actions.append(
                    _action_dict(
                        id="b1:settle_signal",
                        label="Report Signal Relay & Claim Halvor's Bounty",
                        method="settle_signal_watch",
                        variant="primary",
                    )
                )
        if loc_id == "loc.bmb1.signal_tower":
            if s1.k3_travel.signals["signal.bm.0912.south_tower"].status == "unlit":
                actions.append(
                    _action_dict(
                        id="b1:light_signal",
                        label="Light South Watchtower Signal Fire (Relays to Castle Blackmarsh & Inuacus Keep)",
                        method="light_south_signal_tower",
                        params={"wait_for_relay": True},
                        variant="primary",
                    )
                )
            if s1.encounters["encounter.bmb1.shore_scouts"] == "unresolved":
                actions.append(
                    _action_dict(
                        id="b1:combat_shore",
                        label="Engage Raider Shore Scouts",
                        method="start_tactical_combat",
                        params={"encounter_id": "encounter.bmb1.shore_scouts"},
                        variant="combat",
                    )
                )
                if s1.k3_travel.signals["signal.bm.0912.south_tower"].status == "relayed":
                    actions.append(
                        _action_dict(
                            id="b1:deter_shore",
                            label="Deter Shore Scouts with Relayed Beacon",
                            method="resolve_shore_scouts",
                            params={"method": "deterred"},
                            variant="primary",
                        )
                    )
        if loc_id == "loc.bmb1.inuacus_gate":
            if s1.k1_factions.knowledge.get("rumor.bm.10", None) is None or s1.k1_factions.knowledge["rumor.bm.10"].status == "unheard":
                actions.append(
                    _action_dict(
                        id="b1:hear_r10",
                        label="Listen to Garrison Rumor 10 (Sir Causari)",
                        method="hear_causari_rumor10",
                    )
                )
            if not s1.flags.get("read_inuacus_muster"):
                actions.append(
                    _action_dict(
                        id="b1:muster",
                        label="Inspect Inuacus Garrison Muster Roll",
                        method="inspect_inuacus_muster",
                    )
                )
        if loc_id == "loc.bmb1.inuacus_hall":
            if not s1.flags.get("questioned_causari"):
                actions.append(
                    _action_dict(
                        id="b1:question_causari",
                        label="Question Sir Causari Directly (Refutes False Rumor 10)",
                        method="question_sir_causari",
                        variant="primary",
                    )
                )
        if loc_id in {"loc.bm.harbor", "loc.bmb1.blackoak_hall"}:
            if is_rumor_refuted(s1.k1_factions, "rumor.bm.10") and "report.bmb1.causari_rumor10" not in s1.k1_factions.witness_reports:
                actions.append(
                    _action_dict(
                        id="b1:report_truth",
                        label="File Truthful Witness Report on Sir Causari (Greywood + Inuacus + Rangers)",
                        method="file_causari_witness_report",
                        params={"stance": "truthful"},
                        variant="primary",
                    )
                )
                actions.append(
                    _action_dict(
                        id="b1:report_slant",
                        label="File Slanted Witness Report on Sir Causari",
                        method="file_causari_witness_report",
                        params={"stance": "slanted"},
                    )
                )
        if loc_id == "loc.bmb1.blackoak_hall":
            if s1.quests.get("quest.bmb1.caravan_smoke") == "offered":
                actions.append(
                    _action_dict(
                        id="b1:accept_caravan",
                        label="Accept High Captain Sinerian's Muncaester Caravan Commission",
                        method="accept_caravan_commission",
                        variant="primary",
                    )
                )
            if s1.quests.get("quest.bmb1.caravan_smoke") == "active" and "item.bmb1.muncaester_ledger" in s1.inventory:
                actions.append(
                    _action_dict(
                        id="b1:settle_caravan",
                        label="Deliver Muncaester Ledger to Sinerian (Claim Bounty)",
                        method="settle_caravan_commission",
                        variant="primary",
                    )
                )
        if loc_id == "loc.bmb1.blackoak_stores":
            store = bsess.fixture.doran_store
            for offer in store.offers:
                price = adjusted_service_cost_gp(s1.k1_factions, store.faction_id, offer.base_gp)
                actions.append(
                    _action_dict(
                        id=f"b1:buy:{offer.id}",
                        label=f"Buy {offer.item.replace('_', ' ').title()} — {price} gp (Rangers standing)",
                        method="buy_from_doran",
                        params={"offer_id": offer.id},
                        enabled=s1.party_gp >= price,
                        reason=f"Requires {price} gp." if s1.party_gp < price else None,
                        category="shop",
                    )
                )
        if loc_id == "loc.bmb1.caravan_wagons":
            if s1.encounters["encounter.bmb1.troll_wagon_pack"] == "unresolved":
                actions.append(
                    _action_dict(
                        id="b1:combat_troll_wagons",
                        label="Engage the Two Caravan Trolls",
                        detail="Trolls regenerate 15 HP per turn unless hit by Acid or Fire; heavy Slashing wounds can sever limbs.",
                        method="start_tactical_combat",
                        params={"encounter_id": "encounter.bmb1.troll_wagon_pack"},
                        variant="combat",
                    )
                )
                actions.append(
                    _action_dict(
                        id="b1:quick_troll_wagons",
                        label="Resolve Caravan Trolls with Fire/Acid Suppression",
                        method="resolve_troll_pack_with_srd_check",
                        params={
                            "encounter_id": "encounter.bmb1.troll_wagon_pack",
                            "used_fire_or_acid": True,
                            "method": "combat",
                        },
                    )
                )
            else:
                if "item.bmb1.muncaester_ledger" not in s1.inventory:
                    actions.append(
                        _action_dict(
                            id="b1:ledger",
                            label="Recover Muncaester Trade Ledger",
                            method="collect_muncaester_ledger",
                            variant="primary",
                        )
                    )
                if not s1.cache_collected.get("cache.bmb1.caravan_strongbox"):
                    actions.append(
                        _action_dict(
                            id="b1:strongbox",
                            label="Search Caravan Strongbox (DC 14 Perception)",
                            method="inspect_caravan_cache",
                            params={"best_perception_total": 16},
                        )
                    )
        if loc_id == "loc.bmb1.caravan_hollow":
            if s1.encounters["encounter.bmb1.troll_prowlers"] == "unresolved":
                actions.append(
                    _action_dict(
                        id="b1:combat_prowlers",
                        label="Engage the Two Perimeter Prowler Trolls",
                        method="start_tactical_combat",
                        params={"encounter_id": "encounter.bmb1.troll_prowlers"},
                        variant="combat",
                    )
                )
                actions.append(
                    _action_dict(
                        id="b1:quick_prowlers",
                        label="Resolve Perimeter Prowlers with Fire/Acid",
                        method="resolve_troll_pack_with_srd_check",
                        params={
                            "encounter_id": "encounter.bmb1.troll_prowlers",
                            "used_fire_or_acid": True,
                            "method": "combat",
                        },
                    )
                )
            if s1.encounters["encounter.bmb1.troll_carrion_pair"] == "unresolved":
                actions.append(
                    _action_dict(
                        id="b1:combat_carrion",
                        label="Engage the Two Carrion-Pit Trolls",
                        method="start_tactical_combat",
                        params={"encounter_id": "encounter.bmb1.troll_carrion_pair"},
                        variant="combat",
                    )
                )
                if s1.encounters["encounter.bmb1.troll_wagon_pack"] != "unresolved":
                    actions.append(
                        _action_dict(
                            id="b1:drive_carrion",
                            label="Drive Off Carrion-Pit Trolls with Fire Brands (2,400 XP)",
                            method="resolve_troll_pack_with_srd_check",
                            params={
                                "encounter_id": "encounter.bmb1.troll_carrion_pair",
                                "used_fire_or_acid": True,
                                "method": "driven_off",
                            },
                            variant="primary",
                        )
                    )
        actions.append(
            _action_dict(
                id="b1:rest_short",
                label="Camp Short Rest (1 hour)",
                method="camp_rest",
                params={"rest_kind": "short", "interrupt_chance_pct": 25},
                category="camp",
            )
        )
        actions.append(
            _action_dict(
                id="b1:rest_long",
                label="Camp Long Rest (8 hours · Honors Tiny Hut, Alarm & Goodberry)",
                method="camp_rest",
                params={"rest_kind": "long", "interrupt_chance_pct": 25},
                category="camp",
            )
        )
    else:
        s2 = bsess.state
        sig_clk = s2.k3_travel.clocks.get("clock.bm.0107.sigrun_march")
        sigrun_expired = bool(sig_clk and sig_clk.status == "expired")
        if loc_id == "loc.bmb1.blackoak_hall":
            if not s2.sigrun_dispatch_accepted and not sigrun_expired:
                actions.append(
                    _action_dict(
                        id="b2:accept_sigrun",
                        label="Accept Sinerian's Dispatch on Sigrun's March (Activates 3-Day Clock)",
                        method="accept_sigrun_dispatch",
                        variant="primary",
                    )
                )
            if "item.bmb2.containment_ledger" in s2.inventory and not s2.ooze_bounty_settled:
                actions.append(
                    _action_dict(
                        id="b2:settle_ooze",
                        label="Report Ruined Keep Cleared to Sinerian (+2,000 XP, 150 gp)",
                        method="settle_ooze_bounty",
                        variant="primary",
                    )
                )
            if s2.k3_travel.clocks["clock.bm.0107.sigrun_march"].status == "resolved" and not s2.sigrun_bounty_settled:
                actions.append(
                    _action_dict(
                        id="b2:settle_sigrun",
                        label="Claim Sigrun's March Bounty from Sinerian (+3,500 XP, 250 gp)",
                        method="settle_sigrun_bounty",
                        variant="primary",
                    )
                )
        if loc_id == "loc.bmb1.blackoak_gate":
            sig_clk = s2.k3_travel.clocks.get("clock.bm.0107.sigrun_march")
            if sig_clk and sig_clk.status == "expired" and not s2.sigrun_bounty_settled:
                actions.append(
                    _action_dict(
                        id="b2:palisade",
                        label="Defend Blackoak Palisade Against Sigrun's Assault",
                        method="resolve_blackoak_palisade_defense",
                        variant="combat",
                    )
                )
        if loc_id == "loc.bmb2.keep_portico" and not s2.keep_plaque_inspected:
            actions.append(
                _action_dict(
                    id="b2:plaque",
                    label="Inspect Acid-Pitted Bright Empire Keep Plaque (+1,000 XP)",
                    method="inspect_keep_plaque",
                    variant="primary",
                )
            )
        if loc_id == "loc.bmb2.keep_alembic_wing" and s2.encounters.get("encounter.bmb2.ochre_jellies") == "unresolved":
            actions.append(
                _action_dict(
                    id="b2:combat_jellies",
                    label="Engage the Two Ochre Jellies",
                    detail="Avoid Slashing and Lightning damage — both split an ochre jelly in two.",
                    method="start_tactical_combat",
                    params={"encounter_id": "encounter.bmb2.ochre_jellies"},
                    variant="combat",
                )
            )
            actions.append(
                _action_dict(
                    id="b2:quick_jellies",
                    label="Resolve Ochre Jellies (Tactical Bludgeoning)",
                    method="resolve_ochre_jelly_encounter",
                    params={"primary_damage_type": "bludgeoning"},
                )
            )
        if loc_id == "loc.bmb2.keep_great_hall" and s2.encounters.get("encounter.bmb2.black_pudding") == "unresolved":
            actions.append(
                _action_dict(
                    id="b2:combat_pudding",
                    label="Engage the Great Hall Black Pudding",
                    detail="Corrosive Form degrades nonmagical weapons; Dissolving Pseudopod corrodes nonmagical armor.",
                    method="start_tactical_combat",
                    params={"encounter_id": "encounter.bmb2.black_pudding"},
                    variant="combat",
                )
            )
            actions.append(
                _action_dict(
                    id="b2:quick_pudding",
                    label="Resolve Black Pudding (With Acid Corrosion Check)",
                    method="resolve_black_pudding_encounter",
                    params={
                        "split_damage_type": "bludgeoning",
                        "melee_nonmagical_hits": 1,
                        "pseudopod_hits_on_armor": 1,
                    },
                )
            )
        for wid, wstate in s2.corroded_weapons.items():
            if wstate.attack_penalty < 0 and not wstate.destroyed:
                actions.append(
                    _action_dict(
                        id=f"b2:mend_w:{wid}",
                        label=f"Cast Mending on Corroded {wid.replace('_', ' ').title()} ({wstate.attack_penalty} hit)",
                        method="cast_mending_on_gear",
                        params={"weapon_id": wid},
                        variant="primary",
                    )
                )
        for aid, astate in s2.corroded_armors.items():
            if astate.ac_penalty < 0 and not astate.destroyed:
                actions.append(
                    _action_dict(
                        id=f"b2:mend_a:{aid}",
                        label=f"Cast Mending on Corroded {aid.replace('_', ' ').title()} ({astate.ac_penalty} AC)",
                        method="cast_mending_on_gear",
                        params={"armor_id": aid},
                        variant="primary",
                    )
                )
        if loc_id == "loc.bmb2.march_ridge" and not sigrun_expired and s2.encounters.get("encounter.bm.0107.vanguard") == "unresolved":
            actions.append(
                _action_dict(
                    id="b2:combat_s1",
                    label="Ambush Sigrun's Vanguard Outriders",
                    method="start_tactical_combat",
                    params={"encounter_id": "encounter.bm.0107.vanguard"},
                    variant="combat",
                )
            )
            actions.append(
                _action_dict(
                    id="b2:quick_s1",
                    label="Break Vanguard Outriders Without Pitched Battle",
                    method="resolve_sigrun_stage1_vanguard",
                    variant="primary",
                )
            )
        if loc_id == "loc.bmb2.march_baggage" and not sigrun_expired and s2.encounters.get("encounter.bm.0107.supply_train") == "unresolved":
            s1_done = s2.encounters.get("encounter.bm.0107.vanguard") != "unresolved"
            actions.append(
                _action_dict(
                    id="b2:combat_s2",
                    label="Raid the Brigand Supply Train",
                    method="start_tactical_combat",
                    params={"encounter_id": "encounter.bm.0107.supply_train"},
                    enabled=s1_done,
                    reason=None if s1_done else "Clear Sigrun's Vanguard Outriders first.",
                    variant="combat",
                )
            )
            actions.append(
                _action_dict(
                    id="b2:sabotage_s2",
                    label="Sabotage the Brigand Baggage Wagons",
                    method="resolve_sigrun_stage2_baggage",
                    params={"method": "sabotage", "use_oil_or_fire": True},
                    enabled=s1_done,
                    reason=None if s1_done else "Clear Sigrun's Vanguard Outriders first.",
                    variant="primary",
                )
            )
        if loc_id == "loc.bmb2.march_command" and not sigrun_expired and s2.encounters.get("encounter.bm.0107.sigrun_command") == "unresolved":
            s2_done = s2.encounters.get("encounter.bm.0107.supply_train") != "unresolved"
            actions.append(
                _action_dict(
                    id="b2:combat_s3",
                    label="Strike Sigrun's Command Tent",
                    method="start_tactical_combat",
                    params={"encounter_id": "encounter.bm.0107.sigrun_command"},
                    enabled=s2_done,
                    reason=None if s2_done else "Disrupt the Brigand Supply Train first.",
                    variant="combat",
                )
            )
            actions.append(
                _action_dict(
                    id="b2:parley_s3",
                    label="Force Sigrun's Withdrawal by Parley",
                    method="resolve_sigrun_stage3_command",
                    params={"method": "parley_surrender"},
                    enabled=s2_done,
                    reason=None if s2_done else "Disrupt the Brigand Supply Train first.",
                    variant="primary",
                )
            )
        if loc_id == "loc.bmb2.jorvik_market":
            if not s2.jorvik_intel_verified:
                actions.append(
                    _action_dict(
                        id="b2:inspect_market",
                        label="Observe Jorvik Market & Grand Kingdom Scouts (+1,000 XP)",
                        method="inspect_jorvik_market",
                        variant="primary",
                    )
                )
            if s2.jorvik_resolution is None:
                prop_ok = s2.k1_factions.knowledge.get("fact.bm.1316.maracan_propaganda")
                acc_ok = s2.k1_factions.knowledge.get("fact.bm.0407.rangers_multiracial_accord")
                has_evidence = bool(
                    prop_ok
                    and prop_ok.status in {"verified_true", "witnessed"}
                    and acc_ok
                    and acc_ok.status in {"verified_true", "witnessed"}
                )
                actions.append(
                    _action_dict(
                        id="b2:envoy",
                        label="Brief Grand Kingdom Envoy Master Corin with Verified Evidence",
                        method="brief_grand_kingdom_envoy",
                        enabled=has_evidence,
                        reason=(
                            None
                            if has_evidence
                            else "Observe Jorvik Market and verify Blackoak's multiracial Ranger garrison first."
                        ),
                        variant="primary",
                    )
                )
            for offer in bsess.fixture.jorvik_market.offers:
                price = adjusted_service_cost_gp(s2.k1_factions, bsess.fixture.jorvik_market.faction_id, offer.base_gp)
                actions.append(
                    _action_dict(
                        id=f"b2:buy:{offer.id}",
                        label=f"Buy {offer.item.replace('_', ' ').title()} — {price} gp (Jorvik standing)",
                        method="buy_jorvik_market_item",
                        params={"offer_id": offer.id},
                        enabled=s2.party_gp >= price,
                        reason=f"Requires {price} gp." if s2.party_gp < price else None,
                        category="shop",
                    )
                )
        if loc_id == "loc.bmb2.jorvik_manor" and s2.jorvik_resolution is None:
            actions.append(
                _action_dict(
                    id="b2:accord",
                    label="Negotiate Cold-Peace Trade Accord with Lord Maracan",
                    method="negotiate_maracan_accord",
                    variant="primary",
                )
            )
            actions.append(
                _action_dict(
                    id="b2:combat_maracan",
                    label="Confront Lord Maracan's Retainers",
                    method="start_tactical_combat",
                    params={"encounter_id": "encounter.bmb2.maracan_court"},
                    variant="combat",
                )
            )

    quests = (
        dict(bsess.state.quests)
        if is_s1
        else {
            "quest.bmb2.ooze_keep": (
                "completed" if "reward.bmb2.ooze_bounty" in bsess.state.claimed_rewards else "active"
            ),
            "quest.bmb2.sigrun_march": (
                "completed"
                if "reward.bmb2.sigrun_bounty" in bsess.state.claimed_rewards
                else ("active" if bsess.state.sigrun_dispatch_accepted else "offered")
            ),
            "quest.bmb2.jorvik_politics": (
                "completed" if "reward.bmb2.jorvik_outcome" in bsess.state.claimed_rewards else "active"
            ),
        }
    )

    return {
        "slice": slice_name,
        "location_id": loc_id,
        "location_name": loc_name,
        "description": loc_desc,
        "scene_url": BORDERS_SCENES.get(loc_id, BORDERS_MAP_URL),
        "map_url": BORDERS_MAP_URL,
        "portraits": _portraits_for_location(loc_id),
        "party_xp": bsess.state.party_xp,
        "party_gp": bsess.state.party_gp,
        "elapsed_rounds": bsess.state.elapsed_rounds,
        "quests": quests,
        "encounters": dict(bsess.state.encounters),
        "factions": factions,
        "knowledge": knowledge,
        "witness_reports": reports,
        "clocks": clocks,
        "signals": signals,
        "large_forces": large_forces,
        "camp": camp,
        "travel_legs": travel_legs,
        "local_exits": local_exits,
        "actions": actions,
        "messages": list(messages[-4:]),
        "can_advance_slice2": is_s1,
    }


# ---------------------------------------------------------------------------
# BordersArcAdapter (Implements `RegionalArcAdapter`)
# ---------------------------------------------------------------------------


class BordersArcAdapter:
    """Typed `RegionalArcAdapter` implementation for Blackmarsh Borders (Slice 1 + 2)."""

    descriptor = ArcAdapterDescriptor(
        arc="borders",
        supported_slices=("slice1", "slice2"),
        entry_methods=("enter_borders", "advance_borders_slice2"),
        slice2_advance_methods=("advance_borders_slice2",),
        combat_launch_method="start_tactical_combat",
        method_aliases=dict(BORDERS_METHOD_ALIASES),
        allowed_methods_by_slice={
            "slice1": frozenset(BORDERS_SLICE1_ALLOWED_METHODS | {"start_tactical_combat"}),
            "slice2": frozenset(BORDERS_SLICE2_ALLOWED_METHODS | {"start_tactical_combat"}),
        },
    )

    def enter(
        self,
        snapshot: ArcSliceSnapshot,
        resources: ArcSharedResources,
        request: ArcEntryRequest,
    ) -> ArcEntryOutcome:
        reject_destructive_params(
            request.params,
            arc="borders",
            method=request.method,
            code_prefix="destructive_borders_transition_rejected",
        )
        is_advance = bool(request.advance_slice2 or request.method == "advance_borders_slice2")
        allowed_keys = set() if is_advance else {"slice"}
        extra_keys = sorted(k for k in request.params if k not in allowed_keys)
        if extra_keys:
            raise ArcInvalidParamsError(
                f"unexpected_borders_entry_params:{','.join(extra_keys)}",
                code="unexpected_borders_entry_params",
                arc="borders",
                method=request.method,
            )

        if is_advance:
            req_slice: str = "slice2"
        elif "slice" in request.params:
            raw_slice = request.params["slice"]
            if type(raw_slice) is not str or raw_slice not in VALID_BORDERS_SLICES:
                raise ArcInvalidParamsError(
                    f"invalid_borders_slice:{raw_slice!r}",
                    code="invalid_borders_slice",
                    arc="borders",
                    method=request.method,
                )
            req_slice = raw_slice
        elif request.requested_slice is not None:
            req_slice = request.requested_slice
        else:
            req_slice = snapshot.slice or "slice1"

        units = _cloned_units(resources)
        try:
            bsess, effective_slice, outcome = resolve_borders_slice_entry(
                current_slice=snapshot.slice,
                current_snapshot_json=snapshot.snapshot_json,
                requested_slice=req_slice,
                units=units,
                party_gp=resources.party_gp,
                party_size=max(1, min(4, len(units))),
            )
        except ValueError as exc:
            msg = str(exc)
            if msg.startswith(("invalid_stored_borders_slice", "missing_stored_borders_snapshot")):
                raise ArcCorruptStateError(msg, arc="borders") from exc
            raise ArcInvalidParamsError(msg, arc="borders", method=request.method) from exc

        _sync_shared_ledgers_into_session(bsess, resources)

        if outcome == "preserved_slice2_over_slice1":
            messages = [BORDERS_PRESERVED_SLICE2_NOTE, bsess.current_description()]
        else:
            messages = [bsess.current_description()]

        staged = ArcSliceSnapshot(
            arc="borders",
            slice=effective_slice,
            snapshot_json=bsess.dump_snapshot_json(),
            messages=messages,
        )
        return ArcEntryOutcome(
            arc="borders",
            effective_slice=effective_slice,
            transition=_ENTRY_TRANSITION_MAP[outcome],
            activate_arc=True,
            staged_snapshot=staged,
            resource_delta=ArcResourceDelta(
                k1_factions=bsess.state.k1_factions.model_copy(deep=True),
                k3_travel=bsess.state.k3_travel.model_copy(deep=True),
            ),
            messages=list(messages),
        )

    def resume(
        self,
        snapshot: ArcSliceSnapshot,
        resources: ArcSharedResources,
        request: ArcResumeRequest,
    ) -> ArcResumeOutcome:
        if snapshot.snapshot_json is None:
            if snapshot.slice is not None and request.strict:
                raise ArcCorruptStateError(
                    f"missing_stored_borders_snapshot:{snapshot.slice!r}",
                    code="missing_stored_borders_snapshot",
                    arc="borders",
                )
            return ArcResumeOutcome(
                arc="borders",
                present=False,
                staged_snapshot=snapshot.model_copy(deep=True),
            )
        bsess = _load_session(snapshot, resources)
        assert bsess is not None
        effective_slice: ArcSlice = "slice1" if isinstance(bsess, BordersSlice1Session) else "slice2"
        staged = ArcSliceSnapshot(
            arc="borders",
            slice=effective_slice,
            snapshot_json=bsess.dump_snapshot_json(),
            messages=list(snapshot.messages),
        )
        return ArcResumeOutcome(
            arc="borders",
            present=True,
            effective_slice=effective_slice,
            staged_snapshot=staged,
            resource_delta=ArcResourceDelta(
                k1_factions=bsess.state.k1_factions.model_copy(deep=True),
                k3_travel=bsess.state.k3_travel.model_copy(deep=True),
            ),
            messages=list(staged.messages),
        )

    def validate_command(
        self,
        snapshot: ArcSliceSnapshot,
        resources: ArcSharedResources,
        request: ArcCommandRequest,
    ) -> ValidatedArcCommand:
        if request.method in self.descriptor.slice2_advance_methods:
            reject_destructive_params(
                request.params,
                arc="borders",
                method=request.method,
                code_prefix="destructive_borders_transition_rejected",
            )
            if request.params:
                extra = sorted(request.params)
                raise ArcInvalidParamsError(
                    f"unexpected_borders_entry_params:{','.join(extra)}",
                    code="unexpected_borders_entry_params",
                    arc="borders",
                    method=request.method,
                )
            return ValidatedArcCommand(
                arc="borders",
                method=request.method,
                canonical_method=request.method,
                params={},
                hub_hook=request.hub_hook,
                is_slice_advance=True,
            )

        effective_slice: ArcSlice = snapshot.slice if snapshot.slice in VALID_BORDERS_SLICES else "slice1"
        canonical_method = BORDERS_METHOD_ALIASES.get(request.method, request.method)
        allowed = self.descriptor.allowed_methods_by_slice.get(effective_slice, frozenset())
        if canonical_method not in allowed:
            raise ArcUnknownCommandError(
                f"unknown_borders_action:{request.method}",
                code="unknown_borders_action",
                arc="borders",
                method=request.method,
            )
        reject_destructive_params(
            request.params,
            arc="borders",
            method=request.method,
            code_prefix="destructive_borders_transition_rejected",
        )
        schemas = _SLICE1_PARAM_SCHEMAS if effective_slice == "slice1" else _SLICE2_PARAM_SCHEMAS
        schema = schemas[canonical_method]
        validated = validate_typed_params(
            schema,
            request.params,
            arc="borders",
            method=request.method,
            code_prefix="invalid_borders_params",
        )
        normalized = validated.model_dump()
        if effective_slice == "slice2" and canonical_method == "move_local":
            target = normalized.pop("target_location")
            dest = normalized.pop("destination")
            if target is not None and dest is not None:
                raise ArcInvalidParamsError(
                    "invalid_borders_params:provide_only_one_destination_field",
                    code="invalid_borders_params",
                    arc="borders",
                    method=request.method,
                )
            chosen = target if target is not None else dest
            if chosen is None:
                raise ArcInvalidParamsError(
                    "invalid_borders_params:target_location_required",
                    code="invalid_borders_params",
                    arc="borders",
                    method=request.method,
                )
            normalized = {"target_location": chosen}

        return ValidatedArcCommand(
            arc="borders",
            method=request.method,
            canonical_method=canonical_method,
            params=normalized,
            hub_hook=request.hub_hook,
            is_combat_launch=(canonical_method == self.descriptor.combat_launch_method),
        )

    def apply_command(
        self,
        snapshot: ArcSliceSnapshot,
        resources: ArcSharedResources,
        request: ArcCommandRequest,
    ) -> ArcCommandOutcome:
        validated = self.validate_command(snapshot, resources, request)
        if validated.is_slice_advance:
            entry_out = self.enter(
                snapshot,
                resources,
                ArcEntryRequest(method=request.method, advance_slice2=True, params=dict(request.params)),
            )
            return ArcCommandOutcome(
                arc="borders",
                method=request.method,
                activate_arc=entry_out.activate_arc,
                staged_snapshot=entry_out.staged_snapshot,
                resource_delta=entry_out.resource_delta,
                messages=entry_out.messages,
                rng_state=entry_out.rng_state,
            )

        if validated.is_combat_launch:
            setup_out = self.setup_combat(
                snapshot,
                resources,
                ArcCombatSetupRequest(encounter_id=validated.params["encounter_id"]),
            )
            return ArcCommandOutcome(
                arc="borders",
                method=request.method,
                activate_arc=setup_out.activate_arc,
                staged_snapshot=setup_out.staged_snapshot,
                resource_delta=setup_out.resource_delta,
                combat_setup=setup_out.combat_setup,
                messages=setup_out.messages,
                rng_state=setup_out.rng_state,
            )

        bsess = _load_session(snapshot, resources)
        if bsess is None:
            bsess = _create_fresh_session(resources, "slice1")
        effective_slice: ArcSlice = "slice1" if isinstance(bsess, BordersSlice1Session) else "slice2"

        xp_before = bsess.state.party_xp
        gp_before = bsess.state.party_gp
        rounds_before = bsess.state.elapsed_rounds
        berries_before = _snapshot_goodberry_counts(bsess.units)

        try:
            result = getattr(bsess, validated.canonical_method)(**validated.params)
        except ValueError as exc:
            raise ArcTransitionRejectedError(
                str(exc),
                arc="borders",
                method=request.method,
            ) from exc

        berries_after = _snapshot_goodberry_counts(bsess.units)
        goodberries_consumed = _diff_goodberries_consumed(berries_before, berries_after)
        xp_delta = max(0, bsess.state.party_xp - xp_before)
        gp_delta = bsess.state.party_gp - gp_before
        rounds_delta = max(0, bsess.state.elapsed_rounds - rounds_before)

        rest_recovery: ArcRestRecoveryKind = "none"
        update_last_rest_round = False
        if validated.canonical_method == "camp_rest" and getattr(result, "completed_undisturbed", False):
            kind = getattr(result, "rest_kind", "")
            if kind == "long":
                rest_recovery = "long"
                update_last_rest_round = True
            elif kind == "short":
                rest_recovery = "short"

        messages = _format_command_messages(bsess, validated.canonical_method, result)
        staged = ArcSliceSnapshot(
            arc="borders",
            slice=effective_slice,
            snapshot_json=bsess.dump_snapshot_json(),
            messages=messages,
        )
        return ArcCommandOutcome(
            arc="borders",
            method=request.method,
            activate_arc=True,
            staged_snapshot=staged,
            resource_delta=ArcResourceDelta(
                xp_delta=xp_delta,
                gold_gp_delta=gp_delta,
                sync_gold=True,
                elapsed_rounds_delta=rounds_delta,
                rest_recovery=rest_recovery,
                update_last_rest_round=update_last_rest_round,
                goodberries_consumed=goodberries_consumed,
                k1_factions=bsess.state.k1_factions.model_copy(deep=True),
                k3_travel=bsess.state.k3_travel.model_copy(deep=True),
            ),
            messages=list(messages),
        )

    def project_view(
        self,
        snapshot: ArcSliceSnapshot,
        resources: ArcSharedResources,
        request: ArcProjectionRequest,
    ) -> ArcProjectionOutcome:
        bsess = _load_session(snapshot, resources) if snapshot.snapshot_json else None
        borders_in_slice2 = snapshot.slice == "slice2" and bool(snapshot.snapshot_json)

        available_options: list[ArcProjectedOption] = []
        if not borders_in_slice2:
            available_options.append(
                ArcProjectedOption(
                    id="blackmarsh_borders_slice1",
                    arc="borders",
                    slice="slice1",
                    title="Rangers & Disputed Borders — Northern Watch & Trolls",
                    subtitle="Blackoak Castle, Muncaester Troll Caravan, Fishing Island Signals & Inuacus Keep",
                    level_band=[5, 7],
                    map_url=BORDERS_MAP_URL,
                    started=(snapshot.slice == "slice1" and bool(snapshot.snapshot_json)),
                    active=(request.active_arc == "borders" and snapshot.slice == "slice1"),
                    launch_intent=ArcLaunchIntentSpec(
                        arc="hub",
                        method="enter_borders",
                        params={"slice": "slice1"},
                    ),
                )
            )
        available_options.append(
            ArcProjectedOption(
                id="blackmarsh_borders_slice2",
                arc="borders",
                slice="slice2",
                title="Rangers & Disputed Borders — Bright Ruins, Brigand March & Jorvik",
                subtitle="Ruined Wizard's Keep, Sigrun's Brigand March & Jorvik Court",
                level_band=[6, 7],
                map_url=BORDERS_SLICE2_MAP_URL,
                started=borders_in_slice2,
                active=(request.active_arc == "borders" and snapshot.slice == "slice2"),
                launch_intent=ArcLaunchIntentSpec(
                    arc="hub",
                    method="enter_borders",
                    params={"slice": "slice2"},
                ),
            )
        )

        hub_hooks: list[ArcProjectedAction] = []
        if request.campaign_mode == "explore" and request.active_arc == "none" and request.at_castle_hub:
            b_slice: ArcSlice = snapshot.slice if snapshot.slice in VALID_BORDERS_SLICES else "slice1"
            resume_part = "Northern Watch" if b_slice == "slice1" else "Brigand March & Jorvik"
            hub_hooks.append(
                ArcProjectedAction(
                    id="hub:borders:enter",
                    label=(
                        f"Rangers & Disputed Borders (Resume — {resume_part})"
                        if snapshot.snapshot_json
                        else "Rangers & Disputed Borders (Levels 5–7)"
                    ),
                    detail=(
                        "Blackoak Castle, Muncaester Caravan, Fishing Island Signals, "
                        "Inuacus Keep, Ruined Wizard's Keep, Sigrun's March & Jorvik."
                    ),
                    arc="hub",
                    method="enter_borders",
                    params={"slice": b_slice},
                    variant="travel",
                )
            )

        arc_view = (
            _build_borders_view_dict(resources, bsess, list(snapshot.messages))
            if bsess is not None
            else None
        )
        return ArcProjectionOutcome(
            arc="borders",
            available_options=available_options,
            hub_hooks=hub_hooks,
            arc_view=arc_view,
            can_advance_slice2=isinstance(bsess, BordersSlice1Session),
        )

    def setup_combat(
        self,
        snapshot: ArcSliceSnapshot,
        resources: ArcSharedResources,
        request: ArcCombatSetupRequest,
    ) -> ArcCombatSetupOutcome:
        bsess = _load_session(snapshot, resources)
        if bsess is None:
            bsess = _create_fresh_session(resources, "slice1")
        effective_slice: ArcSlice = "slice1" if isinstance(bsess, BordersSlice1Session) else "slice2"

        enc_id = request.encounter_id
        enc_map = bsess.encounters_by_id if isinstance(bsess, BordersSlice1Session) else bsess.encs_by_id
        if enc_id not in enc_map:
            raise ArcTransitionRejectedError(
                f"unknown_borders_encounter:{enc_id}",
                code="unknown_borders_encounter",
                arc="borders",
                method="start_tactical_combat",
            )
        if bsess.state.encounters.get(enc_id) != "unresolved":
            raise ArcTransitionRejectedError(
                "encounter_already_resolved",
                code="encounter_already_resolved",
                arc="borders",
                method="start_tactical_combat",
            )
        enc = enc_map[enc_id]
        if bsess.state.location != enc.location:
            raise ArcTransitionRejectedError(
                f"not_at_encounter_location:{enc.location}",
                code="not_at_encounter_location",
                arc="borders",
                method="start_tactical_combat",
            )
        if isinstance(bsess, BordersSlice2Session):
            if enc_id in {
                "encounter.bm.0107.vanguard",
                "encounter.bm.0107.supply_train",
                "encounter.bm.0107.sigrun_command",
            }:
                sig_clk = bsess.state.k3_travel.clocks.get("clock.bm.0107.sigrun_march")
                if sig_clk is not None and sig_clk.status == "expired":
                    raise ArcTransitionRejectedError(
                        "sigrun_clock_expired_defend_blackoak_palisade",
                        code="sigrun_clock_expired_defend_blackoak_palisade",
                        arc="borders",
                        method="start_tactical_combat",
                    )
                if (
                    enc_id == "encounter.bm.0107.supply_train"
                    and bsess.state.encounters.get("encounter.bm.0107.vanguard") == "unresolved"
                ):
                    raise ArcTransitionRejectedError(
                        "sigrun_stage1_required_first",
                        code="sigrun_stage1_required_first",
                        arc="borders",
                        method="start_tactical_combat",
                    )
                if (
                    enc_id == "encounter.bm.0107.sigrun_command"
                    and bsess.state.encounters.get("encounter.bm.0107.supply_train") == "unresolved"
                ):
                    raise ArcTransitionRejectedError(
                        "sigrun_stage2_required_first",
                        code="sigrun_stage2_required_first",
                        arc="borders",
                        method="start_tactical_combat",
                    )
            if enc_id == "encounter.bmb2.maracan_court" and bsess.state.jorvik_resolution is not None:
                raise ArcTransitionRejectedError(
                    f"jorvik_already_resolved:{bsess.state.jorvik_resolution}",
                    code="jorvik_already_resolved",
                    arc="borders",
                    method="start_tactical_combat",
                )

        combatant_specs = [
            ArcCombatantSpec(actor_id=c.actor, name=f"{c.srd_ref} {i + 1}", creature_ref=c.srd_ref)
            for i, c in enumerate(enc.combatants)
        ]
        pending_app = bsess.state.k3_travel.pending_approach
        enemy_surprised = bool(pending_app and pending_app.encounter_id == enc_id and pending_app.enemy_surprised)
        party_surprised = bool(pending_app and pending_app.encounter_id == enc_id and pending_app.party_surprised)
        bsess.state.k3_travel.pending_approach = None

        pretty_title = BORDERS_ENCOUNTER_TITLES.get(enc_id, enc_id.split(".")[-1].replace("_", " ").title())
        staged = ArcSliceSnapshot(
            arc="borders",
            slice=effective_slice,
            snapshot_json=bsess.dump_snapshot_json(),
            messages=list(snapshot.messages),
        )
        return ArcCombatSetupOutcome(
            arc="borders",
            activate_arc=True,
            staged_snapshot=staged,
            resource_delta=ArcResourceDelta(
                k3_travel=bsess.state.k3_travel.model_copy(deep=True),
            ),
            combat_setup=ArcCombatSetup(
                arc="borders",
                encounter_id=enc_id,
                title=pretty_title,
                combatant_specs=combatant_specs,
                enemy_surprised=enemy_surprised,
                party_surprised=party_surprised,
                can_withdraw=True,
            ),
            messages=list(staged.messages),
        )

    def settle_combat(
        self,
        snapshot: ArcSliceSnapshot,
        resources: ArcSharedResources,
        result: ArcCombatResultInput,
    ) -> ArcSettlementOutcome:
        if not result.won:
            note = f"Defeated in {result.title}. The party regroups safely to prepare another approach."
            staged = ArcSliceSnapshot(
                arc="borders",
                slice=snapshot.slice,
                snapshot_json=snapshot.snapshot_json,
                messages=[note],
            )
            return ArcSettlementOutcome(
                arc="borders",
                outcome_kind="defeat",
                staged_snapshot=staged,
                resource_delta=ArcResourceDelta(recover_all_downed_to_1hp=True),
                messages=[note],
            )

        bsess = _load_session(snapshot, resources)
        if bsess is None:
            note = f"Victory in {result.title}!"
            return ArcSettlementOutcome(
                arc="borders",
                outcome_kind="victory",
                staged_snapshot=ArcSliceSnapshot(
                    arc="borders",
                    slice=snapshot.slice,
                    snapshot_json=snapshot.snapshot_json,
                    messages=[note],
                ),
                resource_delta=ArcResourceDelta(recover_all_downed_to_1hp=True),
                messages=[note],
            )

        effective_slice: ArcSlice = "slice1" if isinstance(bsess, BordersSlice1Session) else "slice2"
        xp_before = bsess.state.party_xp
        gp_before = bsess.state.party_gp
        eid = result.encounter_id
        try:
            if isinstance(bsess, BordersSlice1Session):
                if eid == "encounter.bmb1.shore_scouts":
                    bsess.resolve_shore_scouts(method="combat")
                elif eid in {
                    "encounter.bmb1.troll_wagon_pack",
                    "encounter.bmb1.troll_prowlers",
                    "encounter.bmb1.troll_carrion_pair",
                }:
                    bsess.resolve_troll_pack_with_srd_check(eid, used_fire_or_acid=True, method="combat")  # type: ignore[arg-type]
            else:
                if eid == "encounter.bmb2.ochre_jellies":
                    bsess.resolve_ochre_jelly_encounter(primary_damage_type="bludgeoning")
                elif eid == "encounter.bmb2.black_pudding":
                    bsess.resolve_black_pudding_encounter(
                        split_damage_type="bludgeoning",
                        melee_nonmagical_hits=0,
                        pseudopod_hits_on_armor=0,
                    )
                elif eid == "encounter.bm.0107.vanguard":
                    bsess.resolve_sigrun_stage1_vanguard()
                elif eid == "encounter.bm.0107.supply_train":
                    bsess.resolve_sigrun_stage2_baggage(method="combat")
                elif eid == "encounter.bm.0107.sigrun_command":
                    bsess.resolve_sigrun_stage3_command(method="combat")
                elif eid == "encounter.bmb2.maracan_court":
                    bsess.confront_maracan_retainers()
        except ValueError as exc:
            raise ArcTransitionRejectedError(str(exc), arc="borders", method="settle_combat") from exc

        xp_delta = max(0, bsess.state.party_xp - xp_before)
        gp_delta = bsess.state.party_gp - gp_before
        note = f"Victory in {result.title}! Earned {xp_delta} party XP."
        staged = ArcSliceSnapshot(
            arc="borders",
            slice=effective_slice,
            snapshot_json=bsess.dump_snapshot_json(),
            messages=[note],
        )
        return ArcSettlementOutcome(
            arc="borders",
            outcome_kind="victory",
            staged_snapshot=staged,
            resource_delta=ArcResourceDelta(
                recover_all_downed_to_1hp=True,
                xp_delta=xp_delta,
                gold_gp_delta=gp_delta,
                sync_gold=True,
                k1_factions=bsess.state.k1_factions.model_copy(deep=True),
                k3_travel=bsess.state.k3_travel.model_copy(deep=True),
            ),
            messages=[note],
        )

    def retreat_combat(
        self,
        snapshot: ArcSliceSnapshot,
        resources: ArcSharedResources,
        result: ArcCombatResultInput,
    ) -> ArcSettlementOutcome:
        if not (result.can_retreat_bluff or result.can_withdraw):
            raise ArcTransitionRejectedError(
                "retreat_not_available",
                code="retreat_not_available",
                arc="borders",
                method="retreat",
            )
        note = f"Withdrew tactically from {result.title} to regroup and prepare counterplay."
        staged = ArcSliceSnapshot(
            arc="borders",
            slice=snapshot.slice,
            snapshot_json=snapshot.snapshot_json,
            messages=[note],
        )
        return ArcSettlementOutcome(
            arc="borders",
            outcome_kind="retreat",
            staged_snapshot=staged,
            resource_delta=ArcResourceDelta(recover_all_downed_to_1hp=True),
            messages=[note],
        )

    def concede_combat(
        self,
        snapshot: ArcSliceSnapshot,
        resources: ArcSharedResources,
        result: ArcCombatResultInput,
        *,
        confirmed: bool,
        all_players_downed: bool,
    ) -> ArcSettlementOutcome:
        if confirmed is not True:
            raise ArcTransitionRejectedError(
                "confirmation_required",
                code="confirmation_required",
                arc="borders",
                method="accept_defeat",
            )
        if not all_players_downed:
            raise ArcTransitionRejectedError(
                "accept_defeat_unavailable",
                code="accept_defeat_unavailable",
                arc="borders",
                method="accept_defeat",
            )
        note = f"Conceded {result.title}. The party regroups safely to rest and prepare another approach."
        staged = ArcSliceSnapshot(
            arc="borders",
            slice=snapshot.slice,
            snapshot_json=snapshot.snapshot_json,
            messages=[note],
        )
        return ArcSettlementOutcome(
            arc="borders",
            outcome_kind="concede",
            staged_snapshot=staged,
            resource_delta=ArcResourceDelta(recover_all_downed_to_1hp=True),
            messages=[note],
        )


def build_borders_adapter() -> BordersArcAdapter:
    """Return a fresh `BordersArcAdapter` instance for registry registration."""
    return BordersArcAdapter()
