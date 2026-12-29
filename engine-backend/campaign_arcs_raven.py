"""Raven Pressure & Resistance regional arc adapter conforming to `campaign_arc_contract.py` (R6 Task A2).

Adapts Blackmarsh — Raven Pressure & Resistance (Slice 1: 1602 Wessex Keep,
1905 Rinisar's Camp, 1701 Hydra Tide-Cave; Slice 2: 1911 Bateaters, 2109 Tribute
Place, 2207 Bloodcrushers, 1807 Raven Sanctuary) onto the unified `RegionalArcAdapter`
protocol with zero direct SQLite/storage coupling and zero imports from
`campaign_arcs`, `campaign_api_models`, `campaign_player`, or `campaign_api`.

A4 Integration & Retirement Notes:
- Registry entry in `campaign_arcs.py`:
  `from campaign_arcs_raven import build_raven_adapter`
  `REGIONAL_ARC_REGISTRY.register(build_raven_adapter())`
- Legacy branching blocks in `campaign_arcs.py` to retire in A4 once registered:
  1. `_settle_arc_combat_ctx` Raven defeat fallback + `if ctx.arc == "raven":` victory branch
  2. `concede_active_arc_combat` `if ctx.arc == "raven":` fallback branch
  3. `retreat_active_arc_combat` `elif ctx.arc == "raven":` block
  4. `execute_regional_arc_intent` `if method == "enter_raven":`, `if method == "advance_raven_slice2":`, and `if arc == "raven":` branches
  5. `project_regional_arcs` Raven `started`/`active` option fallback, `hub:raven:enter` hook, and `_build_raven_view` fallback
  6. Raven-only helper functions (`_raven_scene_url`, `_build_raven_heroes_from_state`, `_sync_raven_to_k1_k3`, `_create_fresh_raven_session`, `_load_raven_session`, `_best_hero_id`, `_build_raven_view`)

Rules authority: `rules/SRD_CC_v5.2.pdf` only (attribution in `NOTICE`).
"""
from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

from adventure.k1_factions import (
    BLACKMARSH_ALL_KNOWLEDGE,
    BLACKMARSH_CORE_KNOWLEDGE,
    BLACKMARSH_FACTIONS,
    RAVEN_WITNESS_REPORTS,
    STANDING_PRICE_MULTIPLIERS,
    FactionStanding,
    KnowledgeEntry,
    WitnessReport,
    initialize_faction_ledger,
    tier_for_reputation,
)
from adventure.k3_travel import (
    BLACKMARSH_BASELINE_LARGE_FORCES,
    BLACKMARSH_BORDERS_CLOCKS,
    BLACKMARSH_BORDERS_SIGNALS,
    BLACKMARSH_OSTROBARD_CLOCKS,
    BLACKMARSH_RAVEN_CLOCKS,
    BLACKMARSH_SMOKING_BAY_CLOCKS,
    BLACKMARSH_VASAN_CLOCKS,
    AwayClockState,
    LargeForceState,
    initialize_travel_ledger,
)
from adventure.raven_balance import RAVEN_ENCOUNTERS
from adventure.raven_operations import (
    CACHES as RAVEN_CACHES,
    HYDRA_DRIVE_DEADLINE_ROUNDS,
    SLICE1_EDGES as RAVEN_SLICE1_EDGES,
    SLICE2_EXTRA_EDGES as RAVEN_SLICE2_EXTRA_EDGES,
    WESSEX_SHOP_CATALOG,
    RavenCampaignSession,
    RavenHeroState,
    RavenSlice1State,
    RavenSlice2State,
    _hero_has_fire_capability,
    _wessex_price_gp,
    wessex_price_multiplier,
)
from srd.creatures_raven import (
    ORC_BERSERKER,
    ORC_BRUISER,
    ORC_GUARD_VETERAN,
    ORC_RAIDER,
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
    StrictBool,
    StrictStr,
    ValidatedArcCommand,
    reject_destructive_params,
    validate_typed_params,
)

# ---------------------------------------------------------------------------
# Synced Raven Scene, Portrait, Location & Command Constants
# ---------------------------------------------------------------------------

RAVEN_MAP_URL = "/assets/scenes/blackmarsh_raven/raven_region_map-v1.png"
RAVEN_HQ_MAP_URL = "/assets/scenes/blackmarsh_raven/raven_hq_map-v1.png"

VALID_RAVEN_SLICES: frozenset[str] = frozenset({"slice1", "slice2"})

RAVEN_SCENES: dict[str, str] = {
    "loc.bm.harbor": "/assets/scenes/blackmarsh_raven/raven_region_map-v1.png",
    "loc.bmr.wessex_keep": "/assets/scenes/blackmarsh_raven/wessex_keep-v1.png",
    "loc.bmr.rinisar_ridge": "/assets/scenes/blackmarsh_raven/rinisar_ridge-v1.png",
    "loc.bmr.rinisar_camp": "/assets/scenes/blackmarsh_raven/rinisar_camp-v1.png",
    "loc.bmr.hydra_approach": "/assets/scenes/blackmarsh_raven/hydra_approach-v1.png",
    "loc.bmr.hydra_cave": "/assets/scenes/blackmarsh_raven/hydra_cave-v1.png",
    "loc.bmr.bateater_hollow": "/assets/scenes/blackmarsh_raven/bateater_hollow-v1.png",
    "loc.bmr.tribute_gate": "/assets/scenes/blackmarsh_raven/tribute_gate-v1.png",
    "loc.bmr.tribute_hall": "/assets/scenes/blackmarsh_raven/tribute_hall-v1.png",
    "loc.bmr.bloodcrusher_ledge": "/assets/scenes/blackmarsh_raven/bloodcrusher_ledge-v1.png",
    "loc.bmr.taldane_ridge": "/assets/scenes/blackmarsh_raven/taldane_ridge-v1.png",
    "loc.bmr.raven_ravines": "/assets/scenes/blackmarsh_raven/raven_ravines-v1.png",
    "loc.bmr.raven_stockade": "/assets/scenes/blackmarsh_raven/raven_stockade-v1.png",
    "loc.bmr.elana_sanctum": "/assets/scenes/blackmarsh_raven/elana_sanctum-v1.png",
}

RAVEN_PORTRAITS: dict[str, tuple[str, str, str]] = {
    "bedewald": ("Bedewald the Atheling", "Wessex Keep Marshal", "/assets/sprites/portraits/bedewald_atheling/bedewald_atheling_portrait.png"),
    "rinisar": ("Rinisar Anothil", "Raven Camp Commander", "/assets/sprites/portraits/rinisar_anothil/rinisar_anothil_portrait.png"),
    "hydra": ("Five-Headed Marsh Hydra", "Coastal Tide-Cave Monster", "/assets/sprites/portraits/hydra/hydra_portrait.png"),
    "bateater_elder": ("Elder Grak", "Bateater Hold Chieftain", "/assets/sprites/portraits/bateater_elder/bateater_elder_portrait.png"),
    "kinkaris": ("Commander Kinkaris", "Tribute Hall Warlord", "/assets/sprites/portraits/kinkaris/kinkaris_portrait.png"),
    "suduk": ("King Suduk", "Bloodcrusher Orc King", "/assets/sprites/portraits/king_suduk/king_suduk_portrait.png"),
    "gmung": ("Shaman G'mung", "Bloodcrusher Seer", "/assets/sprites/portraits/shaman_gmung/shaman_gmung_portrait.png"),
    "tarn": ("Tarn", "Stockade Foundry Smith", "/assets/sprites/portraits/tarn/tarn_portrait.png"),
    "elana": ("Autarch Elana", "Raven Sanctuary Autarch", "/assets/sprites/portraits/autarch_elana/autarch_elana_portrait.png"),
}

RAVEN_LOCATION_NAMES: dict[str, str] = {
    "loc.bm.harbor": "Castle Blackmarsh Harbor",
    "loc.bmr.wessex_keep": "Bedewald's Wessex Keep",
    "loc.bmr.rinisar_ridge": "Fen-Edge Watch Ridge",
    "loc.bmr.rinisar_camp": "Rinisar's Raven Camp",
    "loc.bmr.hydra_approach": "Stony Shelf Overlook",
    "loc.bmr.hydra_cave": "Flooded Hydra Tide-Cave",
    "loc.bmr.bateater_hollow": "Bateater Hollow",
    "loc.bmr.tribute_gate": "Tribute Place Outer Gate",
    "loc.bmr.tribute_hall": "Kinkaris's Tribute Hall",
    "loc.bmr.bloodcrusher_ledge": "Bloodcrusher Crag-Ledge",
    "loc.bmr.taldane_ridge": "Taldane Frontier Ridge",
    "loc.bmr.raven_ravines": "Raven Ravine Approach",
    "loc.bmr.raven_stockade": "Brotherhood Perimeter Stockade",
    "loc.bmr.elana_sanctum": "Autarch Elana's Inner Sanctum",
}

_FIRE_ABILITY_IDS: frozenset[str] = frozenset({
    "fire_bolt",
    "burning_hands",
    "produce_flame",
    "hurl_flame",
    "flame_blade",
    "flaming_sphere",
    "scorching_ray",
    "fireball",
    "wall_of_fire",
})

RAVEN_SLICE1_ALLOWED_METHODS: frozenset[str] = frozenset({
    "offer_slice1_commission",
    "accept_slice1_commission",
    "buy_wessex_supply",
    "travel",
    "take_rest",
    "observe_site",
    "sabotage_1905_camp",
    "resolve_1905_combat",
    "retreat_from_hydra_cave",
    "resolve_1701_hydra",
    "collect_document",
    "deliver_document",
    "collect_cache",
    "settle_slice1_commission",
})

RAVEN_SLICE2_ONLY_METHODS: frozenset[str] = frozenset({
    "offer_slice2_commission",
    "accept_slice2_commission",
    "resolve_1911_bateaters",
    "acquire_kinkaris_ledger",
    "resolve_2109_tribute_place",
    "resolve_2207_bloodcrushers",
    "advance_slave_uprising",
    "split_raven_commanders",
    "resolve_1807_elana",
    "settle_slice2_commission",
})


# ---------------------------------------------------------------------------
# Strict Command Parameter Schemas (Extra Forbidden, Zero Coercion)
# ---------------------------------------------------------------------------


class _StrictParams(BaseModel):
    model_config = ConfigDict(extra="forbid")


class _EmptyParams(_StrictParams):
    pass


class _StartCombatParams(_StrictParams):
    encounter_id: StrictStr = Field(min_length=1)


class _BuyWessexSupplyParams(_StrictParams):
    item_id: StrictStr = Field(min_length=1)
    hero_id: StrictStr = Field(min_length=1)


class _TravelParams(_StrictParams):
    destination: StrictStr = Field(min_length=1)


class _TakeRestParams(_StrictParams):
    kind: Literal["short", "long"]


class _Sabotage1905Params(_StrictParams):
    hero_id: StrictStr = Field(min_length=1)
    method: Literal["stealth", "sleight_of_hand", "oil_fire"]
    mode: Literal["split_only", "full_rout"]


class _Resolve1905CombatParams(_StrictParams):
    claim_loot: StrictBool = False


class _Resolve1701HydraParams(_StrictParams):
    method: Literal["combat", "fire_seal"]
    hero_id: StrictStr | None = Field(default=None, min_length=1)
    fire_applied: StrictBool | None = None


class _CollectDocumentParams(_StrictParams):
    item_id: StrictStr = Field(min_length=1)
    hero_id: StrictStr = Field(min_length=1)


class _DeliverDocumentParams(_StrictParams):
    item_id: StrictStr = Field(min_length=1)


class _CollectCacheParams(_StrictParams):
    cache_id: StrictStr = Field(min_length=1)
    hero_id: StrictStr = Field(min_length=1)


class _SettleCommissionParams(_StrictParams):
    mode: Literal["partial", "full", "abandon"]


class _Resolve1911BateatersParams(_StrictParams):
    method: Literal["parley", "skirmish"]
    hero_id: StrictStr | None = Field(default=None, min_length=1)


class _AcquireKinkarisLedgerParams(_StrictParams):
    hero_id: StrictStr = Field(min_length=1)
    method: Literal["steal", "claim_cleared"]


class _Resolve2109TributeParams(_StrictParams):
    method: Literal["blackmail_rout", "leveraged_combat", "direct_combat"]
    claim_loot: StrictBool = False


class _Resolve2207BloodcrushersParams(_StrictParams):
    method: Literal["alliance", "hostile_combat"]
    claim_loot: StrictBool = False


class _AdvanceSlaveUprisingParams(_StrictParams):
    step_id: Literal["smuggle_iron", "cut_overseer_chains", "rig_watch_bell"]
    hero_id: StrictStr = Field(min_length=1)


class _SplitRavenCommandersParams(_StrictParams):
    hero_id: StrictStr = Field(min_length=1)


class _Resolve1807ElanaParams(_StrictParams):
    method: Literal["combat", "forced_truce"]
    claim_loot: StrictBool = False


_RAVEN_PARAM_SCHEMAS: dict[str, type[_StrictParams]] = {
    "start_tactical_combat": _StartCombatParams,
    "offer_slice1_commission": _EmptyParams,
    "accept_slice1_commission": _EmptyParams,
    "buy_wessex_supply": _BuyWessexSupplyParams,
    "travel": _TravelParams,
    "take_rest": _TakeRestParams,
    "observe_site": _EmptyParams,
    "sabotage_1905_camp": _Sabotage1905Params,
    "resolve_1905_combat": _Resolve1905CombatParams,
    "retreat_from_hydra_cave": _EmptyParams,
    "resolve_1701_hydra": _Resolve1701HydraParams,
    "collect_document": _CollectDocumentParams,
    "deliver_document": _DeliverDocumentParams,
    "collect_cache": _CollectCacheParams,
    "settle_slice1_commission": _SettleCommissionParams,
    "offer_slice2_commission": _EmptyParams,
    "accept_slice2_commission": _EmptyParams,
    "resolve_1911_bateaters": _Resolve1911BateatersParams,
    "acquire_kinkaris_ledger": _AcquireKinkarisLedgerParams,
    "resolve_2109_tribute_place": _Resolve2109TributeParams,
    "resolve_2207_bloodcrushers": _Resolve2207BloodcrushersParams,
    "advance_slave_uprising": _AdvanceSlaveUprisingParams,
    "split_raven_commanders": _SplitRavenCommandersParams,
    "resolve_1807_elana": _Resolve1807ElanaParams,
    "settle_slice2_commission": _SettleCommissionParams,
}


# ---------------------------------------------------------------------------
# Internal Helpers (Zero Storage Coupling, Cloned Inputs Only)
# ---------------------------------------------------------------------------


def _raven_scene_url(rs: RavenSlice1State) -> str:
    loc_id = rs.location
    if loc_id == "loc.bmr.rinisar_camp":
        if "encounter.bmr.rinisar_camp" in rs.resolved_encounters:
            return "/assets/scenes/blackmarsh_raven/rinisar_camp_cleared-v1.png"
        if rs.fact_rinisar_split:
            return "/assets/scenes/blackmarsh_raven/rinisar_camp_split-v1.png"
        return "/assets/scenes/blackmarsh_raven/rinisar_camp-v1.png"
    if loc_id == "loc.bmr.hydra_cave":
        if rs.fact_hydra_sealed:
            return "/assets/scenes/blackmarsh_raven/hydra_cave_sealed-v1.png"
        if "encounter.bmr.hydra_cave" in rs.resolved_encounters:
            return "/assets/scenes/blackmarsh_raven/hydra_cave_cleared-v1.png"
        return "/assets/scenes/blackmarsh_raven/hydra_cave-v1.png"
    return RAVEN_SCENES.get(loc_id, RAVEN_MAP_URL)


def _ensure_ledgers(resources: ArcSharedResources) -> tuple[Any, Any]:
    k1 = resources.k1_factions.model_copy(deep=True)
    if not k1.standings:
        k1 = initialize_faction_ledger(
            BLACKMARSH_FACTIONS,
            BLACKMARSH_CORE_KNOWLEDGE,
            initially_known_factions={
                "faction.bm.rangers",
                "faction.bm.greywood_court",
                "faction.bm.temple_thor",
                "faction.bm.ostrobards",
            },
        )
    else:
        for fid, fdef in BLACKMARSH_FACTIONS.items():
            if fid not in k1.standings:
                rep = fdef.initial_reputation
                k1.standings[fid] = FactionStanding(
                    faction_id=fid,
                    reputation=rep,
                    tier=tier_for_reputation(rep),
                    known_to_party=(fid == "faction.bm.ostrobards"),
                )
        for kid in BLACKMARSH_CORE_KNOWLEDGE:
            if kid not in k1.knowledge:
                k1.knowledge[kid] = KnowledgeEntry(knowledge_id=kid, status="unheard")

    k3 = resources.k3_travel.model_copy(deep=True)
    if not k3.clocks:
        all_clocks = {
            **BLACKMARSH_BORDERS_CLOCKS,
            **BLACKMARSH_RAVEN_CLOCKS,
            **BLACKMARSH_VASAN_CLOCKS,
            **BLACKMARSH_SMOKING_BAY_CLOCKS,
            **BLACKMARSH_OSTROBARD_CLOCKS,
        }
        seeded = initialize_travel_ledger(
            clocks=all_clocks,
            signals=BLACKMARSH_BORDERS_SIGNALS,
            large_forces=BLACKMARSH_BASELINE_LARGE_FORCES,
            initial_rations_days=6,
            initial_water_days=6,
        )
        seeded.supplies.rations_days = max(seeded.supplies.rations_days, k3.supplies.rations_days)
        seeded.supplies.water_days = max(seeded.supplies.water_days, k3.supplies.water_days)
        if k3.supplies.conjured_food_until_round is not None:
            seeded.supplies.conjured_food_until_round = k3.supplies.conjured_food_until_round
        if k3.supplies.conjured_water_until_round is not None:
            seeded.supplies.conjured_water_until_round = k3.supplies.conjured_water_until_round
        seeded.travel_log = list(k3.travel_log)
        k3 = seeded
    else:
        for cid, cspec in {
            **BLACKMARSH_RAVEN_CLOCKS,
            **BLACKMARSH_VASAN_CLOCKS,
            **BLACKMARSH_SMOKING_BAY_CLOCKS,
            **BLACKMARSH_OSTROBARD_CLOCKS,
        }.items():
            if cid not in k3.clocks:
                k3.clocks[cid] = AwayClockState(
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
            if fid not in k3.large_forces:
                k3.large_forces[fid] = LargeForceState(force_id=fid, nominal_force_size=size)
        if "force.bm.1406.egil_fleet" not in k3.large_forces:
            k3.large_forces["force.bm.1406.egil_fleet"] = LargeForceState(
                force_id="force.bm.1406.egil_fleet",
                nominal_force_size=150,
                clock_id="clock.bm.1406.sunrise_raid",
            )
    return k1, k3


def _build_raven_heroes(
    resources: ArcSharedResources,
    prev_inventories: dict[str, dict[str, int]] | None = None,
) -> list[RavenHeroState]:
    heroes: list[RavenHeroState] = []
    prev_inv = prev_inventories or {}
    for hid in sorted(resources.party_records):
        rec = resources.party_records[hid]
        unit = resources.party_units[hid]
        spells = set(unit.granted_abilities or ())
        if rec.spell_selection is not None:
            spells.update(rec.spell_selection.cantrips or ())
            spells.update(rec.spell_selection.prepared or ())
        inv = dict(prev_inv.get(hid, {}))
        for st_item in rec.carried:
            inv.setdefault(st_item.id, max(1, int(getattr(st_item, "qty", 1))))
        heroes.append(
            RavenHeroState(
                id=hid,
                name=rec.name,
                class_kit=unit.class_kit,
                level=max(6, min(10, unit.class_level)),
                xp=rec.xp,
                hp=max(0, unit.hp),
                hp_max=max(1, unit.hp_max),
                strength=unit.strength,
                dexterity=unit.dexterity,
                intelligence=unit.intelligence,
                wisdom=unit.wisdom,
                charisma=unit.charisma,
                athletics_proficient=("athletics" in rec.skills),
                stealth_proficient=("stealth" in rec.skills),
                sleight_of_hand_proficient=("sleight_of_hand" in rec.skills),
                perception_proficient=("perception" in rec.skills),
                persuasion_proficient=("persuasion" in rec.skills),
                deception_proficient=("deception" in rec.skills),
                intimidation_proficient=("intimidation" in rec.skills),
                has_fire_magic=bool(spells & _FIRE_ABILITY_IDS),
                dead=bool(unit.dead),
                inventory=inv,
            )
        )
    return heroes


def _sync_raven_to_ledgers(resources: ArcSharedResources, rs: RavenSlice1State) -> tuple[Any, Any]:
    k1, k3 = _ensure_ledgers(resources)
    for fid, rep in (("faction.bm.ostrobards", rs.ostrobards_standing), ("faction.bm.raven", rs.raven_standing)):
        clamped = max(-100, min(100, int(rep)))
        k1.standings[fid] = FactionStanding(
            faction_id=fid,
            reputation=clamped,
            tier=tier_for_reputation(clamped),
            known_to_party=True,
            history=list(k1.standings[fid].history),
        )
    if rs.rumor_12_status == "verified_true":
        k1.knowledge["rumor.bm.12"] = KnowledgeEntry(
            knowledge_id="rumor.bm.12", status="verified_true", recorded_round=rs.clock_rounds
        )
    if rs.fact_hydra_drive_broken:
        k1.knowledge["fact.bm.1905.hydra_plot_broken"] = KnowledgeEntry(
            knowledge_id="fact.bm.1905.hydra_plot_broken", status="verified_true", recorded_round=rs.clock_rounds
        )
    if isinstance(rs, RavenSlice2State):
        if rs.fact_kinkaris_skimming_known:
            k1.knowledge["fact.bm.2109.kinkaris_skimming"] = KnowledgeEntry(
                knowledge_id="fact.bm.2109.kinkaris_skimming", status="verified_true", recorded_round=rs.clock_rounds
            )
        if rs.fact_scytheback_whisper:
            k1.knowledge["fact.bm.1807.scytheback_cipher"] = KnowledgeEntry(
                knowledge_id="fact.bm.1807.scytheback_cipher", status="verified_true", recorded_round=rs.clock_rounds
            )
    for rid in sorted(rs.witness_reports_filed):
        if rid in RAVEN_WITNESS_REPORTS and rid not in k1.witness_reports:
            spec = RAVEN_WITNESS_REPORTS[rid]
            k1.witness_reports[rid] = WitnessReport(
                report_id=rid,
                subject_id=spec.subject_id,
                recipient_faction=spec.recipient_faction,
                stance=spec.stance,
                filed_round=rs.clock_rounds,
            )

    clock = k3.clocks["clock.bmr.hydra_drive"]
    status_map = {"dormant": "dormant", "ticking": "active", "escalated": "expired", "defused": "resolved"}
    c_status = status_map[rs.hydra_drive_clock_status]
    elapsed_c = min(clock.deadline_rounds, max(0, rs.hydra_drive_elapsed_rounds)) if c_status != "dormant" else 0
    k3.clocks["clock.bmr.hydra_drive"] = AwayClockState(
        clock_id="clock.bmr.hydra_drive",
        status=c_status,  # type: ignore[arg-type]
        trigger_mode="hook_triggered",
        started_round=clock.started_round if clock.started_round is not None else (0 if c_status != "dormant" else None),
        elapsed_rounds=elapsed_c,
        deadline_rounds=clock.deadline_rounds,
        stage=min(clock.max_stages, len(clock.stages_fired)),
        max_stages=clock.max_stages,
        stages_fired=list(clock.stages_fired),
        resolution_outcome="defused" if rs.fact_hydra_drive_broken else None,
    )
    if isinstance(rs, RavenSlice2State):
        k3.large_forces["force.bmr.bateaters_1911"].resolved = rs.fact_bateaters_halted
        k3.large_forces["force.bmr.bloodcrushers_2207"].resolved = rs.fact_bloodcrushers_halted
        k3.large_forces["force.bmr.bloodcrushers_2207"].outcome = (
            "allied" if rs.fact_suduk_allied else ("defeated" if rs.fact_bloodcrushers_halted else None)
        )
        k3.large_forces["force.bmr.slaves_1807"].completed_stages = sorted(rs.completed_revolt_steps)
        k3.large_forces["force.bmr.slaves_1807"].resolved = rs.slave_revolt_tier >= 3
        k3.large_forces["force.bmr.slaves_1807"].morale_disruption = rs.slave_revolt_tier
        k3.large_forces["force.bmr.raven_1807"].resolved = "encounter.bmr.elana_sanctum" in rs.resolved_encounters
    return k1, k3


def _create_fresh_session(resources: ArcSharedResources, slice_name: ArcSlice = "slice1") -> RavenCampaignSession:
    k1, _ = _ensure_ledgers(resources)
    lvl = max(6, min(10, max((u.class_level for u in resources.party_units.values()), default=6)))
    rsess = RavenCampaignSession(
        slice_id=slice_name,
        party_level=lvl,
        party_gp=resources.party_gp,
        seed=1905 if slice_name == "slice1" else 1807,
    )
    rsess.rng = resources.rng
    rsess.state.heroes = _build_raven_heroes(resources)
    rsess.state.clock_rounds = resources.elapsed_rounds
    if "faction.bm.ostrobards" in k1.standings:
        rsess.state.ostrobards_standing = k1.standings["faction.bm.ostrobards"].reputation
    if "faction.bm.raven" in k1.standings:
        rsess.state.raven_standing = k1.standings["faction.bm.raven"].reputation
    return rsess


def _load_session(snapshot: ArcSliceSnapshot, resources: ArcSharedResources) -> RavenCampaignSession | None:
    if not snapshot.snapshot_json:
        return None
    try:
        rsess = RavenCampaignSession.from_snapshot_json(snapshot.snapshot_json)
    except Exception as exc:
        raise ArcCorruptStateError(
            f"corrupt_raven_snapshot:{exc}",
            code="corrupt_raven_snapshot",
            arc="raven",
        ) from exc
    prev_inv = {h.id: dict(h.inventory) for h in rsess.state.heroes}
    rsess.rng = resources.rng
    rsess.state.gold_gp = resources.party_gp
    rsess.state.clock_rounds = max(rsess.state.clock_rounds, resources.elapsed_rounds)
    rsess.state.heroes = _build_raven_heroes(resources, prev_inv)
    return rsess


def _best_hero_id(heroes: list[RavenHeroState], skill: str) -> str:
    living = [h for h in heroes if h.is_living()]
    if not living:
        return heroes[0].id
    return max(living, key=lambda h: (h.skill_bonus(skill), h.id)).id


def _action_dict(
    *,
    id: str,
    label: str,
    arc: str,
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
        "params": params or {},
        "enabled": enabled,
        "reason": reason,
        "category": category,
        "variant": variant,
    }


def _build_raven_view_dict(
    resources: ArcSharedResources,
    rsess: RavenCampaignSession,
    messages: list[str],
    shared_consumables: dict[str, int],
) -> dict[str, Any]:
    rs = rsess.state
    is_s2 = isinstance(rs, RavenSlice2State)
    loc_id = rs.location
    living = [h for h in rs.heroes if h.is_living()]
    lead_hero = living[0].id if living else rs.heroes[0].id
    rogue_hero = _best_hero_id(rs.heroes, "stealth")
    face_hero = (
        max(
            living,
            key=lambda h: (max(h.skill_bonus("persuasion"), h.skill_bonus("deception"), h.skill_bonus("intimidation")), h.id),
        ).id
        if living
        else lead_hero
    )
    perc_hero = _best_hero_id(rs.heroes, "perception")
    ath_hero = _best_hero_id(rs.heroes, "athletics")

    def _p(key: str) -> dict[str, str]:
        name, role, url = RAVEN_PORTRAITS[key]
        return {"id": key, "name": name, "role": role, "url": url}

    portraits = [_p("bedewald")]
    if loc_id in {"loc.bmr.rinisar_ridge", "loc.bmr.rinisar_camp"} and "encounter.bmr.rinisar_camp" not in rs.resolved_encounters:
        portraits.append(_p("rinisar"))
    if loc_id in {"loc.bmr.hydra_approach", "loc.bmr.hydra_cave"} and "encounter.bmr.hydra_cave" not in rs.resolved_encounters:
        portraits.append(_p("hydra"))
    if loc_id == "loc.bmr.bateater_hollow":
        portraits.append(_p("bateater_elder"))
    if loc_id in {"loc.bmr.tribute_gate", "loc.bmr.tribute_hall"} and "encounter.bmr.tribute_place" not in rs.resolved_encounters:
        portraits.append(_p("kinkaris"))
    if loc_id == "loc.bmr.bloodcrusher_ledge" and rs.resolved_encounters.get("encounter.bmr.bloodcrushers") != "hostile_combat":
        portraits.append(_p("suduk"))
        portraits.append(_p("gmung"))
    if loc_id == "loc.bmr.raven_stockade":
        portraits.append(_p("tarn"))
    if loc_id in {"loc.bmr.raven_ravines", "loc.bmr.raven_stockade", "loc.bmr.elana_sanctum"} and "encounter.bmr.elana_sanctum" not in rs.resolved_encounters:
        portraits.append(_p("elana"))

    all_edges = {**RAVEN_SLICE1_EDGES, **(RAVEN_SLICE2_EXTRA_EDGES if is_s2 else {})}
    travel_legs: list[dict[str, Any]] = []
    seen_dests: set[str] = set()
    for (a, b), (rounds, gkind, gkey, gp_cost) in all_edges.items():
        dest = b if a == loc_id else a if b == loc_id else None
        if dest is None or dest in seen_dests:
            continue
        seen_dests.add(dest)
        enabled = True
        reason = None
        if gkind == "quest_active" and gkey in {"s1", "s1_and_s2"} and rs.quest_hydra_crisis in {"unavailable", "offered"}:
            enabled = False
            reason = "Accept Bedewald's Wessex Hydra Charter first."
        elif gkind == "quest_active" and gkey in {"s2", "s1_and_s2"} and (not is_s2 or rs.quest_raven_resistance in {"unavailable", "offered"}):
            enabled = False
            reason = "Accept Bedewald's Eastern Resistance Commission first."
        elif rs.gold_gp < gp_cost:
            enabled = False
            reason = f"Requires {gp_cost} gp."
        hrs = rounds / 600.0
        dur_label = f"{int(hrs)} hr" if hrs >= 1 else f"{max(1, rounds // 10)} min"
        travel_legs.append(
            _action_dict(
                id=f"rv_travel:{dest}",
                label=f"Travel to {RAVEN_LOCATION_NAMES.get(dest, dest)} ({dur_label})",
                arc="raven",
                method="travel",
                params={"destination": dest},
                enabled=enabled,
                reason=reason,
                category="travel",
                variant="travel",
            )
        )

    actions: list[dict[str, Any]] = []
    if loc_id in {"loc.bm.harbor", "loc.bmr.wessex_keep"}:
        rest_cost = 0 if rs.quest_hydra_crisis == "full" else 10
        actions.append(
            _action_dict(
                id="rv:long_rest",
                label=f"Long Rest at Sanctuary ({'Free (Charter Ally)' if rest_cost == 0 else f'{rest_cost} gp'})",
                arc="raven",
                method="take_rest",
                params={"kind": "long"},
                enabled=rs.gold_gp >= rest_cost,
                reason=f"Requires {rest_cost} gp." if rs.gold_gp < rest_cost else None,
                category="rest",
                variant="primary",
            )
        )
    if loc_id in {"loc.bm.harbor", "loc.bmr.wessex_keep", "loc.bmr.rinisar_ridge", "loc.bmr.hydra_approach"} or (
        is_s2
        and (
            loc_id in {"loc.bmr.bateater_hollow", "loc.bmr.taldane_ridge"}
            or (loc_id == "loc.bmr.tribute_gate" and rs.fact_kinkaris_neutralized)
            or (loc_id == "loc.bmr.bloodcrusher_ledge" and (rs.fact_suduk_allied or rs.fact_bloodcrushers_halted))
        )
    ):
        actions.append(
            _action_dict(
                id="rv:short_rest",
                label="Take 1-Hour Short Rest",
                arc="raven",
                method="take_rest",
                params={"kind": "short"},
                category="rest",
            )
        )

    if loc_id == "loc.bmr.wessex_keep":
        if rs.quest_hydra_crisis == "unavailable":
            actions.append(_action_dict(id="rv:s1_offer", label="Brief with Bedewald on the Hydra Crisis", arc="raven", method="offer_slice1_commission", variant="primary"))
        elif rs.quest_hydra_crisis == "offered":
            actions.append(_action_dict(id="rv:s1_accept", label="Accept Wessex Hydra-Drive Charter", arc="raven", method="accept_slice1_commission", variant="primary"))
        if "item.bmr.rinisar_dispatch" in rs.documents_collected and "item.bmr.rinisar_dispatch" not in rs.documents_delivered:
            actions.append(_action_dict(id="rv:deliver_rinisar", label="Deliver Rinisar's Field Orders (+1,700 XP, +100 gp)", arc="raven", method="deliver_document", params={"item_id": "item.bmr.rinisar_dispatch"}, variant="primary"))
        if rs.quest_hydra_crisis in {"active", "partial"}:
            if "encounter.bmr.rinisar_camp" in rs.resolved_encounters and "encounter.bmr.hydra_cave" in rs.resolved_encounters:
                actions.append(_action_dict(id="rv:s1_settle_full", label="Settle Wessex Hydra Charter (+8,000 XP, +450 gp)", arc="raven", method="settle_slice1_commission", params={"mode": "full"}, variant="primary"))
            elif rs.quest_hydra_crisis == "active" and ("encounter.bmr.rinisar_camp" in rs.resolved_encounters or "encounter.bmr.hydra_cave" in rs.resolved_encounters):
                actions.append(_action_dict(id="rv:s1_settle_partial", label="File Partial Hydra Charter Report (+3,500 XP, +200 gp)", arc="raven", method="settle_slice1_commission", params={"mode": "partial"}))

        if is_s2:
            if rs.quest_raven_resistance == "unavailable":
                actions.append(_action_dict(id="rv:s2_offer", label="Plan Eastern Resistance with Bedewald", arc="raven", method="offer_slice2_commission", variant="primary"))
            elif rs.quest_raven_resistance == "offered":
                actions.append(_action_dict(id="rv:s2_accept", label="Accept Eastern Resistance Commission", arc="raven", method="accept_slice2_commission", variant="primary"))
            if "item.bmr.scytheback_cipher" in rs.documents_collected and "item.bmr.scytheback_cipher" not in rs.documents_delivered:
                actions.append(_action_dict(id="rv:deliver_scytheback", label="Deliver Scytheback Pact Cipher (+1,800 XP, +200 gp)", arc="raven", method="deliver_document", params={"item_id": "item.bmr.scytheback_cipher"}, variant="primary"))
            if rs.quest_raven_resistance in {"active", "partial"}:
                if "encounter.bmr.elana_sanctum" in rs.resolved_encounters:
                    actions.append(_action_dict(id="rv:s2_settle_full", label="Settle Raven Resistance Charter (+3,000 XP, +650 gp)", arc="raven", method="settle_slice2_commission", params={"mode": "full"}, variant="primary"))
                elif rs.quest_raven_resistance == "active" and rs.active_hq_levers() >= 1:
                    actions.append(_action_dict(id="rv:s2_settle_partial", label="File Partial Eastern Tribute Report (+1,500 XP, +250 gp)", arc="raven", method="settle_slice2_commission", params={"mode": "partial"}))
        elif rs.quest_hydra_crisis in {"partial", "full"}:
            actions.append(_action_dict(id="rv:enter_s2", label="March East: Orc Tribute & Raven Sanctuary (Levels 8–10)", arc="hub", method="advance_raven_slice2", variant="primary"))

        for item_id, spec in WESSEX_SHOP_CATALOG.items():
            stock = rs.shop_stock.get(item_id, 0)
            if stock <= 0:
                continue
            price = _wessex_price_gp(rs, int(spec["base_price_gp"]))
            grant_item = str(spec["grant_item"])
            grant_qty = int(spec["grant_qty"])
            carrier = next((h for h in living if h.can_carry_added(grant_item, grant_qty)), None)
            can_buy = rs.gold_gp >= price and carrier is not None
            buy_reason = (
                f"Requires {price} gp."
                if rs.gold_gp < price
                else ("Party carrying capacity is full." if carrier is None else None)
            )
            label_name = item_id.replace("_", " ").title()
            actions.append(
                _action_dict(
                    id=f"rv:shop:{item_id}",
                    label=f"Buy {label_name} — {price} gp ({stock} left)",
                    detail="Fire gear and healing stores stocked for battle against the hydra.",
                    arc="raven",
                    method="buy_wessex_supply",
                    params={"item_id": item_id, "hero_id": carrier.id if carrier else lead_hero},
                    enabled=can_buy,
                    reason=buy_reason,
                    category="shop",
                )
            )

    if loc_id == "loc.bmr.rinisar_ridge" and "obs.loc.bmr.rinisar_ridge" not in rs.observations:
        actions.append(_action_dict(id="rv:obs_1905", label="Scout Rinisar's Perimeter Ridge (+900 XP)", arc="raven", method="observe_site", variant="primary"))
    if loc_id == "loc.bmr.rinisar_camp" and "encounter.bmr.rinisar_camp" not in rs.resolved_encounters:
        ready_heroes = [h for h in living if f"sabotage_1905:{h.id}" not in rs.failed_cooldowns]
        preferred_saboteur = next((h for h in ready_heroes if h.id == rogue_hero), None) or (
            ready_heroes[0] if ready_heroes else None
        )
        has_party_oil = any(h.inventory.get("oil_flask", 0) > 0 for h in living)
        sab_hero = preferred_saboteur.id if preferred_saboteur is not None else rogue_hero
        sab_method = "oil_fire" if has_party_oil else "stealth"
        sab_enabled = preferred_saboteur is not None
        sab_reason = None if sab_enabled else "Take a short rest before retrying sabotage."
        if not rs.fact_rinisar_split:
            actions.append(
                _action_dict(
                    id="rv:sabotage_split",
                    label=f"Sabotage Rinisar's Camp ({'Torch & Oil Fire' if sab_method == 'oil_fire' else 'Stealth Infiltration'} — Split Force)",
                    arc="raven",
                    method="sabotage_1905_camp",
                    params={"hero_id": sab_hero, "method": sab_method, "mode": "split_only"},
                    enabled=sab_enabled,
                    reason=sab_reason,
                    variant="primary",
                )
            )
        actions.append(
            _action_dict(
                id="rv:sabotage_rout",
                label="Full Sabotage Rout: Stampede the Raven Camp",
                arc="raven",
                method="sabotage_1905_camp",
                params={"hero_id": sab_hero, "method": sab_method, "mode": "full_rout"},
                enabled=sab_enabled,
                reason=sab_reason,
            )
        )
        actions.append(
            _action_dict(
                id="rv:combat_1905",
                label="Engage Rinisar Anothil's Camp",
                arc="raven",
                method="start_tactical_combat",
                params={"encounter_id": "encounter.bmr.rinisar_camp"},
                category="combat",
                variant="combat",
            )
        )
    if loc_id == "loc.bmr.rinisar_camp" and "encounter.bmr.rinisar_camp" in rs.resolved_encounters and "item.bmr.rinisar_dispatch" not in rs.documents_collected:
        actions.append(_action_dict(id="rv:doc_rinisar", label="Collect Rinisar's Hydra-Drive Orders", arc="raven", method="collect_document", params={"item_id": "item.bmr.rinisar_dispatch", "hero_id": lead_hero}, variant="primary"))

    if loc_id == "loc.bmr.hydra_approach" and "obs.loc.bmr.hydra_approach" not in rs.observations:
        actions.append(_action_dict(id="rv:obs_1701", label="Survey Tidal Drag Marks & Fire Chimneys (+900 XP)", arc="raven", method="observe_site", variant="primary"))
    if loc_id == "loc.bmr.hydra_cave" and "encounter.bmr.hydra_cave" not in rs.resolved_encounters:
        actions.append(
            _action_dict(
                id="rv:combat_hydra",
                label="Confront the Five-Headed Marsh Hydra",
                detail="Severed heads regrow two for one unless seared with Fire damage. Tactical withdrawal remains open.",
                arc="raven",
                method="start_tactical_combat",
                params={"encounter_id": "encounter.bmr.hydra_cave"},
                category="combat",
                variant="combat",
            )
        )
        if rs.fact_hydra_drive_broken:
            fire_hero = next((h for h in living if _hero_has_fire_capability(h)), None)
            actions.append(
                _action_dict(
                    id="rv:seal_hydra",
                    label="Ignite & Seal the Hydra Tide-Cave with Oil & Fire",
                    arc="raven",
                    method="resolve_1701_hydra",
                    params={"method": "fire_seal", "hero_id": fire_hero.id if fire_hero else lead_hero},
                    enabled=fire_hero is not None,
                    reason=None if fire_hero is not None else "Requires fire magic, oil, alchemist's fire, or a torch.",
                    variant="primary",
                )
            )
        actions.append(
            _action_dict(
                id="rv:retreat_hydra",
                label="Order 1-Round Tactical Retreat to Stony Shelf",
                arc="raven",
                method="retreat_from_hydra_cave",
                category="retreat",
                variant="warning",
            )
        )

    for cid, cspec in RAVEN_CACHES.items():
        attempt_key = f"{cid}:{perc_hero}"
        if (
            loc_id == cspec["location"]
            and cid not in rs.caches_collected
            and cspec["requires_encounter"] in rs.resolved_encounters
            and (not cspec["forbids_mode"] or rs.resolved_encounters[cspec["requires_encounter"]] != cspec["forbids_mode"])
            and attempt_key not in rs.caches_attempted
        ):
            actions.append(
                _action_dict(
                    id=f"rv:cache:{cid}",
                    label=f"Search Hidden Cache (Perception DC {cspec['dc']})",
                    arc="raven",
                    method="collect_cache",
                    params={"cache_id": cid, "hero_id": perc_hero},
                )
            )

    if is_s2:
        if loc_id == "loc.bmr.bateater_hollow" and "encounter.bmr.bateaters" not in rs.resolved_encounters:
            actions.append(_action_dict(id="rv:parley_1911", label="Parley with Bateater Elders (Persuasion / Intimidation DC 14)", arc="raven", method="resolve_1911_bateaters", params={"method": "parley", "hero_id": face_hero}, variant="primary"))
            actions.append(_action_dict(id="rv:combat_1911", label="Fight the Bateater Vanguard (7 Warriors)", arc="raven", method="start_tactical_combat", params={"encounter_id": "encounter.bmr.bateaters"}, category="combat", variant="combat"))
        if loc_id == "loc.bmr.tribute_hall":
            if "item.bmr.kinkaris_double_ledger" not in rs.documents_collected:
                ledger_carrier = next(
                    (h for h in living if h.id == (lead_hero if rs.fact_kinkaris_neutralized else rogue_hero) and h.can_carry_added("item.bmr.kinkaris_double_ledger", 1)),
                    None,
                ) or next((h for h in living if h.can_carry_added("item.bmr.kinkaris_double_ledger", 1)), None)
                if rs.fact_kinkaris_neutralized:
                    actions.append(
                        _action_dict(
                            id="rv:claim_ledger",
                            label="Claim Kinkaris's Double-Ledger from Vault",
                            arc="raven",
                            method="acquire_kinkaris_ledger",
                            params={"hero_id": ledger_carrier.id if ledger_carrier else lead_hero, "method": "claim_cleared"},
                            enabled=ledger_carrier is not None,
                            reason="Party carrying capacity is full." if ledger_carrier is None else None,
                            variant="primary",
                        )
                    )
                else:
                    actions.append(
                        _action_dict(
                            id="rv:steal_ledger",
                            label="Lift Kinkaris's Secret Double-Ledger (Stealth / Sleight DC 14)",
                            arc="raven",
                            method="acquire_kinkaris_ledger",
                            params={"hero_id": ledger_carrier.id if ledger_carrier else rogue_hero, "method": "steal"},
                            enabled=ledger_carrier is not None,
                            reason="Party carrying capacity is full." if ledger_carrier is None else None,
                            variant="primary",
                        )
                    )
            if "encounter.bmr.tribute_place" not in rs.resolved_encounters:
                if rs.fact_kinkaris_skimming_known:
                    actions.append(_action_dict(id="rv:blackmail_kinkaris", label="Expose Double-Ledger & Force Kinkaris to Flee", arc="raven", method="resolve_2109_tribute_place", params={"method": "blackmail_rout"}, variant="primary"))
                actions.append(
                    _action_dict(
                        id="rv:combat_2109",
                        label=f"Confront Kinkaris ({'Divided Guard' if rs.fact_kinkaris_skimming_known else 'Full Garrison'})",
                        arc="raven",
                        method="start_tactical_combat",
                        params={"encounter_id": "encounter.bmr.tribute_place"},
                        category="combat",
                        variant="combat",
                    )
                )
        if loc_id == "loc.bmr.bloodcrusher_ledge" and "encounter.bmr.bloodcrushers" not in rs.resolved_encounters:
            has_proof = rs.fact_kinkaris_neutralized or "item.bmr.kinkaris_double_ledger" in rs.documents_collected
            actions.append(
                _action_dict(
                    id="rv:ally_suduk",
                    label="Show Kinkaris Proof & Forge Pact with King Suduk & G'mung (+5,500 XP)",
                    arc="raven",
                    method="resolve_2207_bloodcrushers",
                    params={"method": "alliance"},
                    enabled=has_proof,
                    reason=None if has_proof else "Requires proof of Kinkaris's downfall or his stolen double-ledger.",
                    variant="primary",
                )
            )
            actions.append(
                _action_dict(
                    id="rv:combat_2207",
                    label="Challenge King Suduk & Shaman G'mung's Honor Guard",
                    arc="raven",
                    method="start_tactical_combat",
                    params={"encounter_id": "encounter.bmr.bloodcrushers"},
                    category="combat",
                    variant="combat",
                )
            )
        if loc_id == "loc.bmr.taldane_ridge" and not rs.fact_taldane_observed:
            actions.append(_action_dict(id="rv:obs_2306", label="Scout Taldane Ridge & Trace Scytheback Ash-Scars", arc="raven", method="observe_site", variant="primary"))
        if loc_id == "loc.bmr.raven_ravines" and not rs.fact_raven_council_split:
            actions.append(
                _action_dict(
                    id="rv:split_council",
                    label="Sow Mutiny Between Elana's Captains (Deception / Persuasion)",
                    arc="raven",
                    method="split_raven_commanders",
                    params={"hero_id": face_hero},
                    variant="primary",
                )
            )
        if loc_id == "loc.bmr.raven_stockade":
            step_specs = (
                ("smuggle_iron", "Smuggle Cold Iron & Crowbars to Work-Gangs", rogue_hero),
                ("cut_overseer_chains", "Break Overseer Shackles (Athletics)", ath_hero),
                ("rig_watch_bell", "Signal Mass Escape on the Watch-Bell", rogue_hero),
            )
            for sid, slabel, hid in step_specs:
                if sid not in rs.completed_revolt_steps:
                    actions.append(
                        _action_dict(
                            id=f"rv:revolt:{sid}",
                            label=slabel,
                            arc="raven",
                            method="advance_slave_uprising",
                            params={"step_id": sid, "hero_id": hid},
                            variant="primary",
                        )
                    )
        if loc_id == "loc.bmr.elana_sanctum":
            if "encounter.bmr.elana_sanctum" not in rs.resolved_encounters:
                levers = rs.active_hq_levers()
                actions.append(
                    _action_dict(
                        id="rv:combat_1807",
                        label=f"Confront Autarch Elana ({levers}/3 Disruptions Active)",
                        arc="raven",
                        method="start_tactical_combat",
                        params={"encounter_id": "encounter.bmr.elana_sanctum"},
                        category="combat",
                        variant="combat",
                    )
                )
                actions.append(
                    _action_dict(
                        id="rv:truce_1807",
                        label="Coerce Brotherhood Evacuation & Scytheback Cipher Truce (+5,200 XP)",
                        arc="raven",
                        method="resolve_1807_elana",
                        params={"method": "forced_truce"},
                        enabled=levers >= 2,
                        reason=None if levers >= 2 else "Secure at least 2 of 3 advantages first (Orc Tribute, Captive Revolt, or Council Split).",
                        variant="primary",
                    )
                )
            elif "item.bmr.scytheback_cipher" not in rs.documents_collected:
                actions.append(
                    _action_dict(
                        id="rv:doc_scytheback",
                        label="Recover Elana's Scytheback Cipher",
                        arc="raven",
                        method="collect_document",
                        params={"item_id": "item.bmr.scytheback_cipher", "hero_id": lead_hero},
                        variant="primary",
                    )
                )

    k1 = resources.k1_factions
    k3 = resources.k3_travel
    factions = [
        {
            "faction_id": fid,
            "name": BLACKMARSH_FACTIONS[fid].name,
            "leader": BLACKMARSH_FACTIONS[fid].leader_name,
            "reputation": k1.standings[fid].reputation,
            "tier": k1.standings[fid].tier,
            "price_multiplier": (
                wessex_price_multiplier(rs.ostrobards_standing)
                if fid == "faction.bm.ostrobards"
                else STANDING_PRICE_MULTIPLIERS.get(k1.standings[fid].tier, 1.0)
            ),
            "known": k1.standings[fid].known_to_party,
        }
        for fid in ("faction.bm.ostrobards", "faction.bm.raven", "faction.bm.greywood_court", "faction.bm.rangers")
        if fid in k1.standings
    ]
    knowledge = [
        {
            "knowledge_id": kid,
            "summary": BLACKMARSH_ALL_KNOWLEDGE[kid].summary,
            "status": k1.knowledge[kid].status,
            "canonical_truth": BLACKMARSH_ALL_KNOWLEDGE[kid].canonical_truth,
            "evidence_note": k1.knowledge[kid].evidence_note,
        }
        for kid in (
            "rumor.bm.12",
            "fact.bm.1905.hydra_plot_broken",
            "fact.bm.2109.kinkaris_skimming",
            "fact.bm.1807.scytheback_cipher",
            "rumor.bm.13",
        )
        if kid in k1.knowledge and k1.knowledge[kid].status != "unheard"
    ]
    c_row = k3.clocks.get("clock.bmr.hydra_drive")
    clocks = [
        {
            "clock_id": "clock.bmr.hydra_drive",
            "label": "Rinisar's Hydra Drive",
            "status": c_row.status if c_row else rs.hydra_drive_clock_status,
            "elapsed_rounds": rs.hydra_drive_elapsed_rounds,
            "deadline_rounds": HYDRA_DRIVE_DEADLINE_ROUNDS,
            "stage": c_row.stage if c_row else 0,
            "max_stages": c_row.max_stages if c_row else 2,
            "stages_fired": list(c_row.stages_fired) if c_row else [],
        }
    ]

    quests: dict[str, str] = {
        "quest.bmr.hydra_crisis": rs.quest_hydra_crisis,
        "quest.bmr.rinisar_dispatch": rs.quest_rinisar_dispatch,
    }
    if is_s2:
        quests["quest.bmr.raven_resistance"] = rs.quest_raven_resistance
        quests["quest.bmr.scytheback_intel"] = rs.quest_scytheback_intel

    return {
        "slice": "slice2" if is_s2 else "slice1",
        "location_id": loc_id,
        "location_name": RAVEN_LOCATION_NAMES.get(loc_id, loc_id),
        "description": rsess.current_description(),
        "scene_url": _raven_scene_url(rs),
        "map_url": (
            RAVEN_HQ_MAP_URL
            if loc_id in {"loc.bmr.raven_ravines", "loc.bmr.raven_stockade", "loc.bmr.elana_sanctum"}
            else RAVEN_MAP_URL
        ),
        "portraits": portraits,
        "party_xp": rs.party_xp,
        "party_gp": rs.gold_gp,
        "clock_rounds": rs.clock_rounds,
        "quests": quests,
        "encounters": dict(rs.resolved_encounters),
        "rumor12_status": rs.rumor_12_status,
        "hydra_drive_status": rs.hydra_drive_clock_status,
        "hydra_drive_elapsed_rounds": rs.hydra_drive_elapsed_rounds,
        "hydra_drive_deadline_rounds": HYDRA_DRIVE_DEADLINE_ROUNDS,
        "ostrobards_standing": rs.ostrobards_standing,
        "raven_standing": rs.raven_standing,
        "fact_hydra_drive_broken": rs.fact_hydra_drive_broken,
        "fact_rinisar_split": rs.fact_rinisar_split,
        "fact_hydra_sealed": rs.fact_hydra_sealed,
        "slave_revolt_tier": rs.slave_revolt_tier if is_s2 else 0,
        "active_hq_levers": rs.active_hq_levers() if is_s2 else 0,
        "kinkaris_resolution": rs.kinkaris_resolution if is_s2 else "unresolved",
        "kinkaris_skimming_known": rs.fact_kinkaris_skimming_known if is_s2 else False,
        "bateaters_halted": rs.fact_bateaters_halted if is_s2 else False,
        "bloodcrushers_halted": rs.fact_bloodcrushers_halted if is_s2 else False,
        "suduk_allied": rs.fact_suduk_allied if is_s2 else False,
        "raven_council_split": rs.fact_raven_council_split if is_s2 else False,
        "observations": sorted(rs.observations),
        "documents_collected": sorted(rs.documents_collected),
        "documents_delivered": sorted(rs.documents_delivered),
        "shared_consumables": dict(shared_consumables),
        "factions": factions,
        "knowledge": knowledge,
        "clocks": clocks,
        "travel_legs": travel_legs,
        "actions": actions,
        "messages": list(messages[-4:]) or [rsess.current_description()],
        "can_advance_slice2": (not is_s2 and rs.quest_hydra_crisis in {"partial", "full"}),
    }


def _format_command_messages(
    rsess: RavenCampaignSession,
    method: str,
    res: Any,
    call_params: dict[str, Any],
) -> list[str]:
    texts = [row["text"] for row in rsess.resolve_texts(res.text_ids)]
    note_extra: list[str] = []
    if method == "buy_wessex_supply":
        note_extra.append(f"Purchased {str(call_params.get('item_id', '')).replace('_', ' ')} into party stores.")
    elif method == "sabotage_1905_camp":
        note_extra.append(
            "Sabotage roll succeeded!"
            if res.details.get("succeeded")
            else "Patrols alerted — the camp stands ready for direct battle!"
        )
    elif method == "resolve_1911_bateaters" and "succeeded" in res.details:
        note_extra.append(
            "Bateater Elders agreed to cut Raven tribute!"
            if res.details.get("succeeded")
            else "Parley stalled — Bateaters still demand a show of strength or proof."
        )
    elif method == "acquire_kinkaris_ledger":
        note_extra.append(
            "Secured Kinkaris's secret double-ledger proving chaotic skimming!"
            if res.details.get("succeeded")
            else "Could not lift the double-ledger undetected."
        )
    elif method in {"advance_slave_uprising", "split_raven_commanders"} and res.details:
        note_extra.append("Covert preparation succeeded!" if res.details.get("succeeded") else "Check fell short!")
    elif method == "collect_cache" and "found" in res.details:
        note_extra.append(
            f"Cache uncovered (+{res.gp_delta} gp)!"
            if res.details.get("found")
            else "Perception check missed hidden latch."
        )
    return texts or note_extra or [rsess.current_description()]


# ---------------------------------------------------------------------------
# RavenArcAdapter (Implements `RegionalArcAdapter`)
# ---------------------------------------------------------------------------


class RavenArcAdapter:
    """Typed `RegionalArcAdapter` implementation for Raven Pressure & Resistance (Slice 1 + 2)."""

    descriptor = ArcAdapterDescriptor(
        arc="raven",
        supported_slices=("slice1", "slice2"),
        entry_methods=("enter_raven", "advance_raven_slice2"),
        slice2_advance_methods=("advance_raven_slice2",),
        combat_launch_method="start_tactical_combat",
        method_aliases={},
        allowed_methods_by_slice={
            "slice1": frozenset(RAVEN_SLICE1_ALLOWED_METHODS | {"start_tactical_combat"}),
            "slice2": frozenset(RAVEN_SLICE1_ALLOWED_METHODS | RAVEN_SLICE2_ONLY_METHODS | {"start_tactical_combat"}),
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
            arc="raven",
            method=request.method,
            code_prefix="destructive_raven_transition_rejected",
        )
        is_advance = bool(request.advance_slice2 or request.method == "advance_raven_slice2")
        allowed_keys = set() if is_advance else {"slice"}
        extra_keys = sorted(k for k in request.params if k not in allowed_keys)
        if extra_keys:
            raise ArcInvalidParamsError(
                f"unexpected_raven_entry_params:{','.join(extra_keys)}",
                code="unexpected_raven_entry_params",
                arc="raven",
                method=request.method,
            )

        if is_advance:
            req_slice: ArcSlice = "slice2"
        elif "slice" in request.params:
            raw_slice = request.params["slice"]
            if type(raw_slice) is not str or raw_slice not in VALID_RAVEN_SLICES:
                raise ArcInvalidParamsError(
                    f"invalid_raven_slice:{raw_slice!r}",
                    code="invalid_raven_slice",
                    arc="raven",
                    method=request.method,
                )
            req_slice = raw_slice  # type: ignore[assignment]
        elif request.requested_slice is not None:
            if request.requested_slice not in VALID_RAVEN_SLICES:
                raise ArcInvalidParamsError(
                    f"invalid_raven_slice:{request.requested_slice!r}",
                    code="invalid_raven_slice",
                    arc="raven",
                    method=request.method,
                )
            req_slice = request.requested_slice
        else:
            req_slice = snapshot.slice if snapshot.slice in VALID_RAVEN_SLICES else "slice1"

        transition: ArcEntryTransition
        if snapshot.snapshot_json:
            rsess = _load_session(snapshot, resources)
            assert rsess is not None
            if req_slice == "slice2" and not isinstance(rsess.state, RavenSlice2State):
                rsess.promote_to_slice2()
                transition = "promoted_slice2"
            elif isinstance(rsess.state, RavenSlice2State) and req_slice == "slice1":
                transition = "preserved_slice2_over_slice1"
            else:
                transition = "resumed"
        else:
            rsess = _create_fresh_session(resources, req_slice)
            transition = "fresh"

        k1, k3 = _sync_raven_to_ledgers(resources, rsess.state)
        effective_slice: ArcSlice = "slice2" if isinstance(rsess.state, RavenSlice2State) else "slice1"
        messages = [rsess.current_description()]
        staged = ArcSliceSnapshot(
            arc="raven",
            slice=effective_slice,
            snapshot_json=rsess.dump_snapshot_json(),
            messages=messages,
            shared_consumables=dict(snapshot.shared_consumables),
        )
        return ArcEntryOutcome(
            arc="raven",
            effective_slice=effective_slice,
            transition=transition,
            activate_arc=True,
            staged_snapshot=staged,
            resource_delta=ArcResourceDelta(
                k1_factions=k1,
                k3_travel=k3,
            ),
            messages=list(messages),
            rng_state=rsess.rng.getstate(),
        )

    def resume(
        self,
        snapshot: ArcSliceSnapshot,
        resources: ArcSharedResources,
        request: ArcResumeRequest,
    ) -> ArcResumeOutcome:
        if request.requested_slice is not None and request.requested_slice not in VALID_RAVEN_SLICES:
            raise ArcInvalidParamsError(
                f"invalid_raven_slice:{request.requested_slice!r}",
                code="invalid_raven_slice",
                arc="raven",
                method="resume",
            )
        if snapshot.snapshot_json is None:
            if snapshot.slice is not None and request.strict:
                raise ArcCorruptStateError(
                    f"missing_stored_raven_snapshot:{snapshot.slice!r}",
                    code="missing_stored_raven_snapshot",
                    arc="raven",
                )
            return ArcResumeOutcome(
                arc="raven",
                present=False,
                staged_snapshot=snapshot.model_copy(deep=True),
            )
        rsess = _load_session(snapshot, resources)
        assert rsess is not None
        effective_slice: ArcSlice = "slice2" if isinstance(rsess.state, RavenSlice2State) else "slice1"
        k1, k3 = _sync_raven_to_ledgers(resources, rsess.state)
        staged = ArcSliceSnapshot(
            arc="raven",
            slice=effective_slice,
            snapshot_json=rsess.dump_snapshot_json(),
            messages=list(snapshot.messages),
            shared_consumables=dict(snapshot.shared_consumables),
        )
        return ArcResumeOutcome(
            arc="raven",
            present=True,
            effective_slice=effective_slice,
            staged_snapshot=staged,
            resource_delta=ArcResourceDelta(
                k1_factions=k1,
                k3_travel=k3,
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
                arc="raven",
                method=request.method,
                code_prefix="destructive_raven_transition_rejected",
            )
            if request.params:
                extra = sorted(request.params)
                raise ArcInvalidParamsError(
                    f"unexpected_raven_entry_params:{','.join(extra)}",
                    code="unexpected_raven_entry_params",
                    arc="raven",
                    method=request.method,
                )
            return ValidatedArcCommand(
                arc="raven",
                method=request.method,
                canonical_method=request.method,
                params={},
                hub_hook=request.hub_hook,
                is_slice_advance=True,
            )

        effective_slice: ArcSlice = snapshot.slice if snapshot.slice in VALID_RAVEN_SLICES else "slice1"
        allowed = self.descriptor.allowed_methods_by_slice[effective_slice]
        if request.method not in allowed:
            raise ArcUnknownCommandError(
                f"unknown_raven_action:{request.method}",
                code="unknown_raven_action",
                arc="raven",
                method=request.method,
            )
        reject_destructive_params(
            request.params,
            arc="raven",
            method=request.method,
            code_prefix="destructive_raven_transition_rejected",
        )
        schema = _RAVEN_PARAM_SCHEMAS[request.method]
        validated = validate_typed_params(
            schema,
            request.params,
            arc="raven",
            method=request.method,
            code_prefix="invalid_raven_params",
        )
        normalized = validated.model_dump(exclude_none=True)
        return ValidatedArcCommand(
            arc="raven",
            method=request.method,
            canonical_method=request.method,
            params=normalized,
            hub_hook=request.hub_hook,
            is_combat_launch=(request.method == self.descriptor.combat_launch_method),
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
                arc="raven",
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
                arc="raven",
                method=request.method,
                activate_arc=setup_out.activate_arc,
                staged_snapshot=setup_out.staged_snapshot,
                resource_delta=setup_out.resource_delta,
                combat_setup=setup_out.combat_setup,
                messages=setup_out.messages,
                rng_state=setup_out.rng_state,
            )

        rsess = _load_session(snapshot, resources)
        if rsess is None:
            init_slice: ArcSlice = snapshot.slice if snapshot.slice in VALID_RAVEN_SLICES else "slice1"
            rsess = _create_fresh_session(resources, init_slice)

        gp_before = rsess.state.gold_gp
        oil_before = sum(h.inventory.get("oil_flask", 0) for h in rsess.state.heroes)
        alch_before = sum(h.inventory.get("alchemists_fire", 0) for h in rsess.state.heroes)
        call_params = dict(validated.params)
        try:
            res = getattr(rsess, validated.canonical_method)(**call_params)
        except ValueError as exc:
            raise ArcTransitionRejectedError(
                str(exc),
                arc="raven",
                method=request.method,
            ) from exc

        shared_consumables = dict(snapshot.shared_consumables)
        if validated.canonical_method == "buy_wessex_supply":
            item_key = str(call_params.get("item_id", ""))
            spec = WESSEX_SHOP_CATALOG.get(item_key)
            if spec is not None:
                combat_map = {
                    "alchemists_fire": ("item.alchemists_fire", int(spec["grant_qty"])),
                    "oil_flask": ("item.oil_flask", int(spec["grant_qty"])),
                    "torch": ("item.torch", int(spec["grant_qty"])),
                    "potion_of_healing": ("item.potion_healing", int(spec["grant_qty"])),
                }
                g_item = str(spec["grant_item"])
                if g_item in combat_map:
                    cid, cqty = combat_map[g_item]
                    shared_consumables[cid] = shared_consumables.get(cid, 0) + cqty
        elif validated.canonical_method in {"sabotage_1905_camp", "resolve_1701_hydra"}:
            oil_spent = max(0, oil_before - sum(h.inventory.get("oil_flask", 0) for h in rsess.state.heroes))
            alch_spent = max(0, alch_before - sum(h.inventory.get("alchemists_fire", 0) for h in rsess.state.heroes))
            if oil_spent > 0 and shared_consumables.get("item.oil_flask", 0) > 0:
                shared_consumables["item.oil_flask"] = max(0, shared_consumables["item.oil_flask"] - oil_spent)
            if alch_spent > 0 and shared_consumables.get("item.alchemists_fire", 0) > 0:
                shared_consumables["item.alchemists_fire"] = max(0, shared_consumables["item.alchemists_fire"] - alch_spent)

        rest_recovery: ArcRestRecoveryKind = "none"
        update_last_rest_round = False
        if validated.canonical_method == "take_rest":
            if call_params.get("kind") == "long":
                rest_recovery = "long"
                update_last_rest_round = True
            elif call_params.get("kind") == "short":
                rest_recovery = "short"

        k1, k3 = _sync_raven_to_ledgers(resources, rsess.state)
        effective_slice: ArcSlice = "slice2" if isinstance(rsess.state, RavenSlice2State) else "slice1"
        messages = _format_command_messages(rsess, validated.canonical_method, res, call_params)
        staged = ArcSliceSnapshot(
            arc="raven",
            slice=effective_slice,
            snapshot_json=rsess.dump_snapshot_json(),
            messages=messages,
            shared_consumables=shared_consumables,
        )
        return ArcCommandOutcome(
            arc="raven",
            method=request.method,
            activate_arc=True,
            staged_snapshot=staged,
            resource_delta=ArcResourceDelta(
                xp_delta=max(0, int(res.xp_awarded)),
                gold_gp_delta=rsess.state.gold_gp - gp_before,
                sync_gold=True,
                elapsed_rounds_delta=max(0, int(res.clock_delta)),
                rest_recovery=rest_recovery,
                update_last_rest_round=update_last_rest_round,
                k1_factions=k1,
                k3_travel=k3,
            ),
            messages=list(messages),
            rng_state=rsess.rng.getstate(),
        )

    def project_view(
        self,
        snapshot: ArcSliceSnapshot,
        resources: ArcSharedResources,
        request: ArcProjectionRequest,
    ) -> ArcProjectionOutcome:
        rsess = _load_session(snapshot, resources) if snapshot.snapshot_json else None
        raven_slice: ArcSlice = (
            ("slice2" if isinstance(rsess.state, RavenSlice2State) else "slice1")
            if rsess is not None
            else (snapshot.slice if snapshot.slice in VALID_RAVEN_SLICES else "slice1")
        )
        started_s1 = bool(snapshot.snapshot_json) and raven_slice == "slice1"
        started_s2 = bool(snapshot.snapshot_json) and raven_slice == "slice2"

        available_options = [
            ArcProjectedOption(
                id="blackmarsh_raven_slice1",
                arc="raven",
                slice="slice1",
                title="Raven Pressure & Resistance — Wessex Keep & the Marsh Hydra",
                subtitle="Bedewald's Wessex Keep, Rinisar's Camp & Five-Headed Marsh Hydra",
                level_band=[6, 8],
                map_url=RAVEN_MAP_URL,
                started=started_s1,
                active=(request.active_arc == "raven" and raven_slice == "slice1"),
                launch_intent=ArcLaunchIntentSpec(
                    arc="hub",
                    method="enter_raven",
                    params={"slice": "slice1"},
                ),
            ),
            ArcProjectedOption(
                id="blackmarsh_raven_slice2",
                arc="raven",
                slice="slice2",
                title="Raven Pressure & Resistance — Orc Tribute & Raven Sanctuary",
                subtitle="Bateater & Bloodcrusher Orcs, Tribute Place & Autarch Elana's Sanctuary",
                level_band=[8, 10],
                map_url=RAVEN_HQ_MAP_URL,
                started=started_s2,
                active=(request.active_arc == "raven" and raven_slice == "slice2"),
                launch_intent=ArcLaunchIntentSpec(
                    arc="hub",
                    method="enter_raven",
                    params={"slice": "slice2"},
                ),
            ),
        ]

        hub_hooks: list[ArcProjectedAction] = []
        if request.campaign_mode == "explore" and request.active_arc == "none" and request.at_castle_hub:
            r_slice: ArcSlice = snapshot.slice if snapshot.slice in VALID_RAVEN_SLICES else "slice1"
            resume_part = "Wessex & Hydra" if r_slice == "slice1" else "Raven Sanctuary"
            hub_hooks.append(
                ArcProjectedAction(
                    id="hub:raven:enter",
                    label=(
                        f"Raven Pressure & Resistance (Resume — {resume_part})"
                        if snapshot.snapshot_json
                        else "Raven Pressure & Resistance (Levels 6–10)"
                    ),
                    detail=(
                        "Wessex Keep, Rinisar's Camp, the Marsh Hydra, "
                        "Bateater & Bloodcrusher Orcs, Tribute Place & Autarch Elana's Sanctuary."
                    ),
                    arc="hub",
                    method="enter_raven",
                    params={"slice": r_slice},
                    variant="travel",
                )
            )

        arc_view = (
            _build_raven_view_dict(resources, rsess, list(snapshot.messages), dict(snapshot.shared_consumables))
            if rsess is not None
            else None
        )
        can_adv = bool(
            rsess is not None
            and not isinstance(rsess.state, RavenSlice2State)
            and rsess.state.quest_hydra_crisis in {"partial", "full"}
        )
        return ArcProjectionOutcome(
            arc="raven",
            available_options=available_options,
            hub_hooks=hub_hooks,
            arc_view=arc_view,
            can_advance_slice2=can_adv,
        )

    def setup_combat(
        self,
        snapshot: ArcSliceSnapshot,
        resources: ArcSharedResources,
        request: ArcCombatSetupRequest,
    ) -> ArcCombatSetupOutcome:
        rsess = _load_session(snapshot, resources)
        if rsess is None:
            init_slice: ArcSlice = snapshot.slice if snapshot.slice in VALID_RAVEN_SLICES else "slice1"
            rsess = _create_fresh_session(resources, init_slice)

        enc_id = request.encounter_id
        rs = rsess.state
        loc = rs.location
        specs: list[ArcCombatantSpec] = []
        title = enc_id

        if enc_id == "encounter.bmr.rinisar_camp":
            if loc != "loc.bmr.rinisar_camp" or enc_id in rs.resolved_encounters:
                raise ArcTransitionRejectedError(
                    "rinisar_camp_combat_unavailable",
                    code="rinisar_camp_combat_unavailable",
                    arc="raven",
                    method="start_tactical_combat",
                )
            ekey = "rinisar_camp_split" if rs.fact_rinisar_split else "rinisar_camp_alerted"
            blocks, title = RAVEN_ENCOUNTERS[ekey]
            specs = [
                ArcCombatantSpec(
                    actor_id=f"bmr1905_{b.id}_{i + 1}",
                    name=("Rinisar Anothil" if b.id == "rinisar_anothil" else f"{b.srd_ref} {i + 1}"),
                    creature_ref=b.id,
                )
                for i, b in enumerate(blocks)
            ]
        elif enc_id == "encounter.bmr.hydra_cave":
            if loc != "loc.bmr.hydra_cave" or enc_id in rs.resolved_encounters:
                raise ArcTransitionRejectedError(
                    "hydra_cave_combat_unavailable",
                    code="hydra_cave_combat_unavailable",
                    arc="raven",
                    method="start_tactical_combat",
                )
            _, title = RAVEN_ENCOUNTERS["hydra_cave"]
            specs = [ArcCombatantSpec(actor_id="bmr1701_hydra_1", name="Five-Headed Marsh Hydra", creature_ref="hydra")]
        elif enc_id == "encounter.bmr.bateaters":
            if not isinstance(rs, RavenSlice2State) or loc != "loc.bmr.bateater_hollow" or enc_id in rs.resolved_encounters:
                raise ArcTransitionRejectedError(
                    "bateaters_combat_unavailable",
                    code="bateaters_combat_unavailable",
                    arc="raven",
                    method="start_tactical_combat",
                )
            b_blocks = (ORC_BRUISER, ORC_GUARD_VETERAN, ORC_BERSERKER, ORC_BERSERKER, ORC_RAIDER, ORC_RAIDER, ORC_RAIDER)
            title = "Bateater Border Skirmish"
            specs = [
                ArcCombatantSpec(actor_id=f"bmr1911_{b.id}_{i + 1}", name=f"{b.srd_ref} {i + 1}", creature_ref=b.id)
                for i, b in enumerate(b_blocks)
            ]
        elif enc_id == "encounter.bmr.tribute_place":
            if not isinstance(rs, RavenSlice2State) or loc != "loc.bmr.tribute_hall" or enc_id in rs.resolved_encounters:
                raise ArcTransitionRejectedError(
                    "tribute_place_combat_unavailable",
                    code="tribute_place_combat_unavailable",
                    arc="raven",
                    method="start_tactical_combat",
                )
            ekey = "tribute_place_leveraged" if rs.fact_kinkaris_skimming_known else "tribute_place_direct"
            blocks, title = RAVEN_ENCOUNTERS[ekey]
            specs = [
                ArcCombatantSpec(
                    actor_id=f"bmr2109_{b.id}_{i + 1}",
                    name=("Commander Kinkaris" if b.id == "kinkaris" else f"{b.srd_ref} {i + 1}"),
                    creature_ref=b.id,
                )
                for i, b in enumerate(blocks)
            ]
        elif enc_id == "encounter.bmr.bloodcrushers":
            if not isinstance(rs, RavenSlice2State) or loc != "loc.bmr.bloodcrusher_ledge" or enc_id in rs.resolved_encounters:
                raise ArcTransitionRejectedError(
                    "bloodcrushers_combat_unavailable",
                    code="bloodcrushers_combat_unavailable",
                    arc="raven",
                    method="start_tactical_combat",
                )
            blocks, title = RAVEN_ENCOUNTERS["bloodcrusher_hostile"]
            specs = [
                ArcCombatantSpec(
                    actor_id=f"bmr2207_{b.id}_{i + 1}",
                    name=(
                        "King Suduk"
                        if b.id == "king_suduk"
                        else "Shaman G'mung"
                        if b.id == "shaman_gmung"
                        else f"{b.srd_ref} {i + 1}"
                    ),
                    creature_ref=b.id,
                )
                for i, b in enumerate(blocks)
            ]
        elif enc_id == "encounter.bmr.elana_sanctum":
            if not isinstance(rs, RavenSlice2State) or loc != "loc.bmr.elana_sanctum" or enc_id in rs.resolved_encounters:
                raise ArcTransitionRejectedError(
                    "elana_sanctum_combat_unavailable",
                    code="elana_sanctum_combat_unavailable",
                    arc="raven",
                    method="start_tactical_combat",
                )
            blocks, title = RAVEN_ENCOUNTERS[rs.elana_encounter_key()]
            specs = [
                ArcCombatantSpec(
                    actor_id=f"bmr1807_{b.id}_{i + 1}",
                    name=("Autarch Elana" if b.id == "autarch_elana" else f"{b.srd_ref} {i + 1}"),
                    creature_ref=b.id,
                )
                for i, b in enumerate(blocks)
            ]
        else:
            raise ArcTransitionRejectedError(
                f"unknown_raven_encounter:{enc_id}",
                code="unknown_raven_encounter",
                arc="raven",
                method="start_tactical_combat",
            )

        effective_slice: ArcSlice = "slice2" if isinstance(rs, RavenSlice2State) else "slice1"
        staged = ArcSliceSnapshot(
            arc="raven",
            slice=effective_slice,
            snapshot_json=rsess.dump_snapshot_json(),
            messages=list(snapshot.messages),
            shared_consumables=dict(snapshot.shared_consumables),
        )
        return ArcCombatSetupOutcome(
            arc="raven",
            activate_arc=True,
            staged_snapshot=staged,
            resource_delta=ArcResourceDelta(),
            combat_setup=ArcCombatSetup(
                arc="raven",
                encounter_id=enc_id,
                title=title,
                combatant_specs=specs,
                shared_consumables=dict(snapshot.shared_consumables),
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
                arc="raven",
                slice=snapshot.slice,
                snapshot_json=snapshot.snapshot_json,
                messages=[note],
                shared_consumables=dict(snapshot.shared_consumables),
            )
            return ArcSettlementOutcome(
                arc="raven",
                outcome_kind="defeat",
                staged_snapshot=staged,
                resource_delta=ArcResourceDelta(recover_all_downed_to_1hp=True),
                messages=[note],
            )

        rsess = _load_session(snapshot, resources)
        if rsess is None:
            note = f"Victory in {result.title}!"
            return ArcSettlementOutcome(
                arc="raven",
                outcome_kind="victory",
                staged_snapshot=ArcSliceSnapshot(
                    arc="raven",
                    slice=snapshot.slice,
                    snapshot_json=snapshot.snapshot_json,
                    messages=[note],
                    shared_consumables=dict(snapshot.shared_consumables),
                ),
                resource_delta=ArcResourceDelta(recover_all_downed_to_1hp=True),
                messages=[note],
            )

        gp_before = rsess.state.gold_gp
        eid = result.encounter_id
        try:
            if eid == "encounter.bmr.rinisar_camp":
                res = rsess.resolve_1905_combat(claim_loot=True)
            elif eid == "encounter.bmr.hydra_cave":
                fire_used = result.fire_or_acid_used or any(
                    "fire" in text.lower() or "torch" in text.lower() or "alchemist" in text.lower()
                    for text in result.combat_log_texts
                )
                res = rsess.resolve_1701_hydra("combat", fire_applied=fire_used)
            elif eid == "encounter.bmr.bateaters":
                res = rsess.resolve_1911_bateaters("skirmish")
            elif eid == "encounter.bmr.tribute_place":
                method_t = (
                    "leveraged_combat"
                    if isinstance(rsess.state, RavenSlice2State) and rsess.state.fact_kinkaris_skimming_known
                    else "direct_combat"
                )
                res = rsess.resolve_2109_tribute_place(method_t, claim_loot=True)  # type: ignore[arg-type]
            elif eid == "encounter.bmr.bloodcrushers":
                res = rsess.resolve_2207_bloodcrushers("hostile_combat", claim_loot=True)
            elif eid == "encounter.bmr.elana_sanctum":
                res = rsess.resolve_1807_elana("combat", claim_loot=True)
            else:
                raise ArcTransitionRejectedError(
                    f"unknown_raven_settlement:{eid}",
                    code="unknown_raven_settlement",
                    arc="raven",
                    method="settle_combat",
                )
        except ValueError as exc:
            raise ArcTransitionRejectedError(str(exc), arc="raven", method="settle_combat") from exc

        k1, k3 = _sync_raven_to_ledgers(resources, rsess.state)
        effective_slice: ArcSlice = "slice2" if isinstance(rsess.state, RavenSlice2State) else "slice1"
        texts = [row["text"] for row in rsess.resolve_texts(res.text_ids)]
        messages = texts or [f"Victory in {result.title}! Earned {res.xp_awarded} party XP."]
        staged = ArcSliceSnapshot(
            arc="raven",
            slice=effective_slice,
            snapshot_json=rsess.dump_snapshot_json(),
            messages=messages,
            shared_consumables=dict(snapshot.shared_consumables),
        )
        return ArcSettlementOutcome(
            arc="raven",
            outcome_kind="victory",
            staged_snapshot=staged,
            resource_delta=ArcResourceDelta(
                recover_all_downed_to_1hp=True,
                xp_delta=max(0, int(res.xp_awarded)),
                gold_gp_delta=rsess.state.gold_gp - gp_before,
                sync_gold=True,
                elapsed_rounds_delta=max(0, int(res.clock_delta)),
                k1_factions=k1,
                k3_travel=k3,
            ),
            messages=list(messages),
            rng_state=rsess.rng.getstate(),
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
                arc="raven",
                method="retreat",
            )
        rsess = _load_session(snapshot, resources)
        if rsess is not None and result.encounter_id == "encounter.bmr.hydra_cave":
            try:
                res = rsess.retreat_from_hydra_cave()
            except ValueError as exc:
                raise ArcTransitionRejectedError(str(exc), arc="raven", method="retreat") from exc
            k1, k3 = _sync_raven_to_ledgers(resources, rsess.state)
            effective_slice: ArcSlice = "slice2" if isinstance(rsess.state, RavenSlice2State) else "slice1"
            messages = [row["text"] for row in rsess.resolve_texts(res.text_ids)]
            staged = ArcSliceSnapshot(
                arc="raven",
                slice=effective_slice,
                snapshot_json=rsess.dump_snapshot_json(),
                messages=messages,
                shared_consumables=dict(snapshot.shared_consumables),
            )
            return ArcSettlementOutcome(
                arc="raven",
                outcome_kind="retreat",
                staged_snapshot=staged,
                resource_delta=ArcResourceDelta(
                    elapsed_rounds_delta=max(0, int(res.clock_delta)),
                    recover_all_downed_to_1hp=True,
                    k1_factions=k1,
                    k3_travel=k3,
                ),
                messages=list(messages),
            )

        note = f"Withdrew tactically from {result.title} to regroup."
        staged = ArcSliceSnapshot(
            arc="raven",
            slice=snapshot.slice,
            snapshot_json=snapshot.snapshot_json,
            messages=[note],
            shared_consumables=dict(snapshot.shared_consumables),
        )
        return ArcSettlementOutcome(
            arc="raven",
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
                arc="raven",
                method="accept_defeat",
            )
        if not all_players_downed:
            raise ArcTransitionRejectedError(
                "accept_defeat_unavailable",
                code="accept_defeat_unavailable",
                arc="raven",
                method="accept_defeat",
            )
        note = f"Conceded {result.title}. The party regroups safely to rest and prepare another approach."
        staged = ArcSliceSnapshot(
            arc="raven",
            slice=snapshot.slice,
            snapshot_json=snapshot.snapshot_json,
            messages=[note],
            shared_consumables=dict(snapshot.shared_consumables),
        )
        return ArcSettlementOutcome(
            arc="raven",
            outcome_kind="concede",
            staged_snapshot=staged,
            resource_delta=ArcResourceDelta(recover_all_downed_to_1hp=True),
            messages=[note],
        )


def build_raven_adapter() -> RavenArcAdapter:
    """Return a fresh `RavenArcAdapter` instance for registry registration."""
    return RavenArcAdapter()
