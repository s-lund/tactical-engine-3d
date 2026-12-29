"""Campaign integration adapter for Blackmarsh — Western Wilds & Oldan Hold (L6–11).

Implements ``WesternWildsArcAdapter`` (factory ``build_western_wilds_adapter()``)
conforming to ``campaign_arc_contract.RegionalArcAdapter`` with zero direct storage
commits and zero imports from ``campaign_arcs``.

Covers all 9 hexes from Robert S. Conley's *Blackmarsh* (CC BY 4.0,
``Blackmarsh_Ver_11.rtf.txt``) across two slices delivered together:
- Slice 1 — Pendar Rim & the Enchanted Lake (L6→L8, 80,000 party XP):
  ``0217`` Oldan Hold & Northern Company of Adventurers (Lord Mazardan hub, Viz trade,
  Annual Explorers' Banquet), ``0318`` White Mountain Boar Valley, ``0211`` King Graptar's
  Pendar Crags, ``0413`` Cruk's Kobolds & Glowing Sword of Law, ``0415`` Three Nixie Sisters,
  ``0515`` Lake King's Reed Court.
- Slice 2 — Viz Forges, Gorge Ruins & Black Dragon Fen (L8→L11, 204,000 party XP; 284,000 total):
  ``0105`` Daur Anthar (Gamli Norreshield's Viz-Forge & Earth Elemental guardian),
  ``0616`` Ruchill Burn Conclave (50-ft bridged Bright Empire Viz gorge),
  ``0214`` Black Dragon Mother & Child Fen.

Rules authority: ``rules/SRD_CC_v5.2.pdf`` exclusively (see repo-root ``NOTICE``).
"""
from __future__ import annotations

import json
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

from adventure.k1_factions import (
    BLACKMARSH_ALL_FACTIONS,
    BLACKMARSH_ALL_KNOWLEDGE,
    BLACKMARSH_FACTIONS,
    BLACKMARSH_WESTERN_WILDS_FACTIONS,
    STANDING_PRICE_MULTIPLIERS,
    FactionLedgerState,
    FactionStanding,
    KnowledgeEntry,
    initialize_faction_ledger,
    tier_for_reputation,
)
from adventure.k3_travel import (
    BLACKMARSH_ALL_CLOCKS,
    BLACKMARSH_ALL_LARGE_FORCES,
    BLACKMARSH_BORDERS_SIGNALS,
    ROUNDS_PER_HOUR,
    AwayClockState,
    LargeForceState,
    TravelLedgerState,
    initialize_travel_ledger,
)
from adventure.loader import load_catalog_fast as load_catalog
from adventure.western_wilds_operations import (
    BOLZAK_VIZ_COMMISSIONS,
    LOCATIONS_HEX,
    LOCATIONS_NAME,
    WESTERN_WILDS_K3_CLOCKS,
    WESTERN_WILDS_KNOWLEDGE,
    WESTERN_WILDS_LARGE_FORCES,
    WESTERN_WILDS_SUPPLY_CATALOG,
    WesternWildsSession,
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
    ArcHeroDelta,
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
    ArcWesternWildsPrepConfig,
    StrictInt,
    StrictStr,
    ValidatedArcCommand,
    reject_destructive_params,
    validate_typed_params,
)
from models import Unit, Vec3
from srd.creatures_western_wilds import (
    WESTERN_WILDS_SPRITE_KINDS,
    apply_western_wilds_block,
    resolve_western_wilds_creature,
)

WESTERN_WILDS_MAP_URL = "/assets/scenes/blackmarsh_western_wilds/western_wilds_map-v1.png"
WESTERN_WILDS_SLICE2_MAP_URL = "/assets/scenes/blackmarsh_western_wilds/daur_anthar_0105-v1.png"

WESTERN_WILDS_SCENES: dict[str, str] = {
    "loc.bmww.oldan_hold_0217": "/assets/scenes/blackmarsh_western_wilds/oldan_hold_0217-v1.png",
    "loc.bmww.boar_valley_0318": "/assets/scenes/blackmarsh_western_wilds/boar_valley_0318-v1.png",
    "loc.bmww.pendar_crags_0211": "/assets/scenes/blackmarsh_western_wilds/pendar_crags_0211-v1.png",
    "loc.bmww.kobold_grove_0413": "/assets/scenes/blackmarsh_western_wilds/kobold_grove_0413-v1.png",
    "loc.bmww.nixie_islands_0415": "/assets/scenes/blackmarsh_western_wilds/nixie_islands_0415-v1.png",
    "loc.bmww.lake_king_court_0515": "/assets/scenes/blackmarsh_western_wilds/lake_king_court_0515-v1.png",
    "loc.bmww.daur_anthar_0105": "/assets/scenes/blackmarsh_western_wilds/daur_anthar_0105-v1.png",
    "loc.bmww.ruchill_burn_0616": "/assets/scenes/blackmarsh_western_wilds/ruchill_burn_0616-v1.png",
    "loc.bmww.black_dragon_fen_0214": "/assets/scenes/blackmarsh_western_wilds/black_dragon_fen_0214-v1.png",
}

WESTERN_WILDS_LOCATION_TEXT: dict[str, tuple[str, str]] = {
    "loc.bmww.oldan_hold_0217": ("blackmarsh_western_wilds_slice1", "bmww1.loc.oldan_hold_0217"),
    "loc.bmww.boar_valley_0318": ("blackmarsh_western_wilds_slice1", "bmww1.loc.boar_valley_0318"),
    "loc.bmww.pendar_crags_0211": ("blackmarsh_western_wilds_slice1", "bmww1.loc.pendar_crags_0211"),
    "loc.bmww.kobold_grove_0413": ("blackmarsh_western_wilds_slice1", "bmww1.loc.kobold_grove_0413"),
    "loc.bmww.nixie_islands_0415": ("blackmarsh_western_wilds_slice1", "bmww1.loc.nixie_islands_0415"),
    "loc.bmww.lake_king_court_0515": ("blackmarsh_western_wilds_slice1", "bmww1.loc.lake_king_court_0515"),
    "loc.bmww.daur_anthar_0105": ("blackmarsh_western_wilds_slice2", "bmww2.loc.daur_anthar_0105"),
    "loc.bmww.ruchill_burn_0616": ("blackmarsh_western_wilds_slice2", "bmww2.loc.ruchill_burn_0616"),
    "loc.bmww.black_dragon_fen_0214": ("blackmarsh_western_wilds_slice2", "bmww2.loc.black_dragon_fen_0214"),
}

WESTERN_WILDS_PORTRAITS: dict[str, tuple[str, str, str]] = {
    "lord_mazardan": (
        "Lord Mazardan",
        "High Captain, Northern Company",
        "/assets/sprites/portraits/lord_mazardan/lord_mazardan_portrait.png",
    ),
    "giant_boar": (
        "White Mountain Tusker",
        "Giant Boar Alpha",
        "/assets/sprites/portraits/giant_boar/giant_boar_portrait.png",
    ),
    "hobgoblin_warlord": (
        "King Graptar",
        "Pendar Hobgoblin Warlord",
        "/assets/sprites/portraits/hobgoblin_warlord/hobgoblin_warlord_portrait.png",
    ),
    "kobold_warrior": (
        "High Chief Cruk",
        "Grove Kobold Chieftain",
        "/assets/sprites/portraits/kobold_warrior/kobold_warrior_portrait.png",
    ),
    "nixie": (
        "Eldest Nixie Sister",
        "Three Sisters Islets",
        "/assets/sprites/portraits/nixie/nixie_portrait.png",
    ),
    "lake_king": (
        "The Lake King",
        "Sovereign of the Reed Court",
        "/assets/sprites/portraits/lake_king/lake_king_portrait.png",
    ),
    "earth_elemental": (
        "Daur Anthar Guardian",
        "Viz-Veined Earth Elemental",
        "/assets/sprites/portraits/earth_elemental/earth_elemental_portrait.png",
    ),
    "gorge_elemental": (
        "Gorge Bridge Guardian",
        "Ruchill Burn Earth Elemental",
        "/assets/sprites/portraits/earth_elemental/earth_elemental_portrait.png",
    ),
    "black_dragon": (
        "Black Dragon Mother",
        "Western Fen Wyrm",
        "/assets/sprites/portraits/black_dragon/black_dragon_portrait.png",
    ),
}

ENCOUNTER_SPECS: dict[str, dict[str, Any]] = {
    "encounter.bmww.0318_giant_boars": {
        "title": "White Mountain Alpha Tusker & Boar Herd",
        "location": "loc.bmww.boar_valley_0318",
        "in_lair": False,
        "enemies": [
            ("bmww_boar_alpha", "White Mountain Alpha Tusker", "western_wilds:white_mountain_tusker_alpha"),
            ("bmww_boar_1", "Giant Boar", "western_wilds:giant_boar"),
            ("bmww_boar_2", "Giant Boar", "western_wilds:giant_boar"),
        ],
    },
    "encounter.bmww.0211_graptar_guard": {
        "title": "King Graptar the Stupendous & Pendar Guard",
        "location": "loc.bmww.pendar_crags_0211",
        "in_lair": False,
        "enemies": [
            ("bmww_graptar", "King Graptar the Stupendous", "western_wilds:king_graptar"),
            ("bmww_hob_cap_1", "Hobgoblin Guard Captain", "western_wilds:hobgoblin_captain"),
            ("bmww_hob_war_1", "Hobgoblin Bodyguard", "western_wilds:hobgoblin_warrior"),
            ("bmww_gob_boss_1", "Pendar Goblin Boss", "western_wilds:ww_goblin_boss"),
        ],
    },
    "encounter.bmww.0413_cruk_kobolds": {
        "title": "High Chief Cruk & Grove Kobold Guard",
        "location": "loc.bmww.kobold_grove_0413",
        "in_lair": False,
        "enemies": [
            ("bmww_cruk", "High Chief Cruk", "western_wilds:high_chief_cruk"),
            ("bmww_subchief_1", "Kobold Sub-Chief", "western_wilds:kobold_subchief"),
            ("bmww_subchief_2", "Kobold Sub-Chief", "western_wilds:kobold_subchief"),
            ("bmww_kobold_1", "Kobold Warrior", "western_wilds:kobold_warrior"),
            ("bmww_kobold_2", "Kobold Warrior", "western_wilds:kobold_warrior"),
        ],
    },
    "encounter.bmww.0415_nixie_sisters": {
        "title": "The Three Nixie Sisters",
        "location": "loc.bmww.nixie_islands_0415",
        "in_lair": False,
        "enemies": [
            ("bmww_nixie_1", "Eldest Nixie Sister", "western_wilds:nixie"),
            ("bmww_nixie_2", "Middle Nixie Sister", "western_wilds:nixie"),
            ("bmww_nixie_3", "Youngest Nixie Sister", "western_wilds:nixie"),
        ],
    },
    "encounter.bmww.0515_lake_king_court": {
        "title": "The Lake King & Reed Court Guard",
        "location": "loc.bmww.lake_king_court_0515",
        "in_lair": False,
        "enemies": [
            ("bmww_lake_king", "The Lake King", "western_wilds:lake_king"),
            ("bmww_court_nixie_1", "Reed Court Nixie", "western_wilds:nixie"),
            ("bmww_court_nixie_2", "Reed Court Nixie", "western_wilds:nixie"),
        ],
    },
    "encounter.bmww.0105_daur_anthar_guardian": {
        "title": "Daur Anthar Viz-Veined Earth Elemental",
        "location": "loc.bmww.daur_anthar_0105",
        "in_lair": False,
        "enemies": [
            ("bmww_daur_guardian", "Daur Anthar Earth Guardian", "western_wilds:daur_anthar_earth_guardian"),
            ("bmww_earth_elem_1", "Basalt Earth Elemental", "western_wilds:earth_elemental"),
        ],
    },
    "encounter.bmww.0616_ruchill_gorge_bridge": {
        "title": "Ruchill Burn Gorge Guardian & Cliff Sentinels",
        "location": "loc.bmww.ruchill_burn_0616",
        "in_lair": False,
        "enemies": [
            ("bmww_gorge_elem", "Gorge Earth Elemental", "western_wilds:earth_elemental"),
            ("bmww_gorge_garg_1", "Limestone Gargoyle", "dragon_mountain:gargoyle"),
            ("bmww_gorge_garg_2", "Limestone Gargoyle", "dragon_mountain:gargoyle"),
        ],
    },
    "encounter.bmww.0214_young_black_dragon": {
        "title": "Young Black Dragon in the Meadow Fen",
        "location": "loc.bmww.black_dragon_fen_0214",
        "in_lair": False,
        "enemies": [
            ("bmww_young_black", "Young Black Dragon", "western_wilds:young_black_dragon"),
        ],
    },
    "encounter.bmww.0214_adult_black_dragon_lethal": {
        "title": "Adult Black Dragon Mother (Extreme Danger)",
        "location": "loc.bmww.black_dragon_fen_0214",
        "in_lair": True,
        "enemies": [
            ("bmww_adult_black", "Black Dragon Mother", "western_wilds:adult_black_dragon:lair"),
        ],
    },
    "encounter.bmww.0214_black_dragon_pair_lethal": {
        "title": "Black Dragon Mother & Young Child (Extreme Danger)",
        "location": "loc.bmww.black_dragon_fen_0214",
        "in_lair": True,
        "enemies": [
            ("bmww_adult_black", "Black Dragon Mother", "western_wilds:adult_black_dragon:lair"),
            ("bmww_young_black", "Young Black Dragon Child", "western_wilds:young_black_dragon"),
        ],
    },
}

VALID_WESTERN_WILDS_SLICES: frozenset[str] = frozenset({"slice1", "slice2"})
WESTERN_WILDS_PRESERVED_SLICE2_NOTE = (
    "Your expedition has already unlocked the deep Western Wilds (Daur Anthar, Ruchill Burn, "
    "and the Black Dragon Fen); resumed your current progress instead of restarting in Oldan Hold."
)

WESTERN_WILDS_SLICE1_ALLOWED_METHODS: frozenset[str] = frozenset(
    {
        "travel_to",
        "unlock_slice2",
        "short_rest",
        "long_rest",
        "buy_supply",
        "sell_viz_at_oldan_hold",
        "commission_bolzak_viz_item",
        "cast_slotless_viz_spell",
        "arm_acid_resistance",
        "arm_thunder_bomb",
        "brief_with_mazardan",
        "resolve_boar_valley_0318",
        "scout_pendar_0211",
        "resolve_pendar_0211",
        "observe_kobold_grove_0413",
        "resolve_kobold_grove_0413",
        "survey_nixie_islands_0415",
        "resolve_nixie_islands_0415",
        "audience_lake_king_0515",
        "resolve_lake_king_0515",
        "attend_explorers_banquet_0217",
        "start_tactical_combat",
    }
)

WESTERN_WILDS_SLICE2_ALLOWED_METHODS: frozenset[str] = WESTERN_WILDS_SLICE1_ALLOWED_METHODS | frozenset(
    {
        "study_daur_anthar_0105",
        "resolve_daur_anthar_0105",
        "survey_ruchill_burn_0616",
        "cross_ruchill_gorge_0616",
        "resolve_ruchill_burn_0616",
        "recon_black_dragon_fen_0214",
        "resolve_black_dragon_fen_0214",
        "complete_arc_debrief_0217",
    }
)


# ---------------------------------------------------------------------------
# Strict Command Parameter Schemas
# ---------------------------------------------------------------------------


class _StrictParams(BaseModel):
    model_config = ConfigDict(extra="forbid")


class _EmptyParams(_StrictParams):
    pass


class _TravelParams(_StrictParams):
    destination: StrictStr = Field(min_length=1)


class _BuySupplyParams(_StrictParams):
    item_id: StrictStr = Field(min_length=1)


class _SellVizParams(_StrictParams):
    amount: StrictInt = Field(default=1, ge=1, le=20)


class _CommissionVizParams(_StrictParams):
    item_id: StrictStr = Field(min_length=1)
    viz_to_spend: StrictInt = Field(default=1, ge=0, le=10)


class _SlotlessSpellParams(_StrictParams):
    spell_level: StrictInt = Field(default=1, ge=1, le=5)
    spell_id: StrictStr = Field(default="feather_fall", min_length=1)


class _Boar0318Params(_StrictParams):
    approach: Literal["trail_bypass", "combat_victory"]


class _Pendar0211Params(_StrictParams):
    approach: Literal["usurper_split", "combat_victory"]


class _Kobold0413Params(_StrictParams):
    approach: Literal["grove_truce", "combat_victory"]


class _Nixie0415Params(_StrictParams):
    approach: Literal["sisters_escorted", "combat_victory"]


class _LakeKing0515Params(_StrictParams):
    approach: Literal["reunion_accord", "combat_victory"]


class _Daur0105Params(_StrictParams):
    approach: Literal["terran_accord", "combat_victory"]


class _Ruchill0616Params(_StrictParams):
    approach: Literal["stealth_vaulted", "combat_victory"]


class _Dragon0214Params(_StrictParams):
    approach: Literal["tribute_distracted", "young_victory", "adult_victory", "both_victory"]


class _StartCombatParams(_StrictParams):
    encounter_id: StrictStr = Field(min_length=1)


_WESTERN_WILDS_PARAM_SCHEMAS: dict[str, type[BaseModel]] = {
    "travel_to": _TravelParams,
    "unlock_slice2": _EmptyParams,
    "short_rest": _EmptyParams,
    "long_rest": _EmptyParams,
    "buy_supply": _BuySupplyParams,
    "sell_viz_at_oldan_hold": _SellVizParams,
    "commission_bolzak_viz_item": _CommissionVizParams,
    "cast_slotless_viz_spell": _SlotlessSpellParams,
    "arm_acid_resistance": _EmptyParams,
    "arm_thunder_bomb": _EmptyParams,
    "brief_with_mazardan": _EmptyParams,
    "resolve_boar_valley_0318": _Boar0318Params,
    "scout_pendar_0211": _EmptyParams,
    "resolve_pendar_0211": _Pendar0211Params,
    "observe_kobold_grove_0413": _EmptyParams,
    "resolve_kobold_grove_0413": _Kobold0413Params,
    "survey_nixie_islands_0415": _EmptyParams,
    "resolve_nixie_islands_0415": _Nixie0415Params,
    "audience_lake_king_0515": _EmptyParams,
    "resolve_lake_king_0515": _LakeKing0515Params,
    "attend_explorers_banquet_0217": _EmptyParams,
    "study_daur_anthar_0105": _EmptyParams,
    "resolve_daur_anthar_0105": _Daur0105Params,
    "survey_ruchill_burn_0616": _EmptyParams,
    "cross_ruchill_gorge_0616": _EmptyParams,
    "resolve_ruchill_burn_0616": _Ruchill0616Params,
    "recon_black_dragon_fen_0214": _EmptyParams,
    "resolve_black_dragon_fen_0214": _Dragon0214Params,
    "complete_arc_debrief_0217": _EmptyParams,
    "start_tactical_combat": _StartCombatParams,
}


# ---------------------------------------------------------------------------
# Pure Helpers (Serialization, Text, Spawning, Ledger Merge, View Dict)
# ---------------------------------------------------------------------------


def dump_western_wilds_session(sess: WesternWildsSession) -> str:
    return json.dumps(sess.export_schema13_payload(), sort_keys=True)


def current_description(sess: WesternWildsSession) -> str:
    cat_name, asset_id = WESTERN_WILDS_LOCATION_TEXT[sess.state.location_id]
    cat = load_catalog(cat_name, approved=True)
    by_id = {asset.id: asset.text for asset in cat.assets}
    return by_id[asset_id]


def spawn_western_wilds_unit(actor_id: str, name: str, creature_spec: str, x: int, y: int) -> Unit:
    """Create a live 3D tactical Unit backed by exact SRD 5.2 / X1 Western Wilds stats."""
    parts = creature_spec.split(":")
    creature_id = parts[0]
    in_lair = "lair" in parts[1:]
    block = resolve_western_wilds_creature(creature_id)
    kind = WESTERN_WILDS_SPRITE_KINDS.get(creature_id, "hobgoblin_warlord")
    # The stat block alone defines this creature. No sandbox class sheet goes under it, or
    # Fighter features (Savage Attacker, Second Wind) would survive into its combat rules.
    unit = Unit(
        id=actor_id,
        name=name,
        kind=kind,  # type: ignore[arg-type]
        controller="ai",
        position=Vec3(x=x, y=y, z=0),
        facing="S",
    )
    apply_western_wilds_block(unit, block, in_lair=in_lair)
    return unit


def _resources_party_xp(resources: ArcSharedResources) -> int:
    return sum(int(getattr(r, "xp", 0)) for r in resources.party_records.values())


def _sync_resources_into_western_wilds(resources: ArcSharedResources, sess: WesternWildsSession) -> None:
    sess.state.party_gp = max(0, int(resources.party_gp))
    sess.state.party_xp = _resources_party_xp(resources)
    sess.state.elapsed_rounds = max(sess.state.elapsed_rounds, int(resources.elapsed_rounds))


def _load_western_wilds_from_resources(
    snapshot: ArcSliceSnapshot,
    resources: ArcSharedResources,
) -> WesternWildsSession | None:
    if not snapshot.snapshot_json:
        return None
    try:
        sess = WesternWildsSession.from_payload(json.loads(snapshot.snapshot_json))
    except Exception as exc:
        raise ArcCorruptStateError(
            f"corrupt_western_wilds_snapshot:{exc}",
            code="corrupt_western_wilds_snapshot",
            arc="western_wilds",
        ) from exc
    _sync_resources_into_western_wilds(resources, sess)
    return sess


def _create_fresh_western_wilds_from_resources(
    resources: ArcSharedResources,
    req_slice: ArcSlice = "slice1",
) -> WesternWildsSession:
    sess = WesternWildsSession(slice_unlocked=2 if req_slice == "slice2" else 1)
    _sync_resources_into_western_wilds(resources, sess)
    if req_slice == "slice2":
        sess.state.location_id = "loc.bmww.daur_anthar_0105"
    return sess


def _merged_western_wilds_ledgers(
    resources: ArcSharedResources,
    sess: WesternWildsSession,
) -> tuple[FactionLedgerState, TravelLedgerState]:
    k1 = resources.k1_factions.model_copy(deep=True)
    if not k1.standings:
        k1 = initialize_faction_ledger(
            BLACKMARSH_ALL_FACTIONS,
            BLACKMARSH_ALL_KNOWLEDGE,
            initially_known_factions={
                "faction.bm.rangers",
                "faction.bm.greywood_court",
                "faction.bm.temple_thor",
                "faction.bm.ostrobards",
                "faction.bm.northern_company",
            },
        )
    else:
        for fid, fdef in BLACKMARSH_WESTERN_WILDS_FACTIONS.items():
            if fid not in k1.standings:
                rep = fdef.initial_reputation
                k1.standings[fid] = FactionStanding(
                    faction_id=fid,
                    reputation=rep,
                    tier=tier_for_reputation(rep),
                    known_to_party=True,
                )
        for kid in BLACKMARSH_ALL_KNOWLEDGE:
            if kid not in k1.knowledge:
                k1.knowledge[kid] = KnowledgeEntry(knowledge_id=kid, status="unheard")

    for fid, fstanding in sess.state.k1_factions.standings.items():
        if fid in BLACKMARSH_ALL_FACTIONS:
            k1.standings[fid] = FactionStanding(
                faction_id=fid,
                reputation=fstanding.reputation,
                tier=tier_for_reputation(fstanding.reputation),
                known_to_party=fstanding.known_to_party,
                history=list(fstanding.history),
            )
    for kid, kentry in sess.state.k1_factions.knowledge.items():
        if kid in BLACKMARSH_ALL_KNOWLEDGE:
            k1.knowledge[kid] = kentry.model_copy(deep=True)

    k3 = resources.k3_travel.model_copy(deep=True)
    if not k3.clocks:
        k3 = initialize_travel_ledger(
            clocks=BLACKMARSH_ALL_CLOCKS,
            signals=BLACKMARSH_BORDERS_SIGNALS,
            large_forces=BLACKMARSH_ALL_LARGE_FORCES,
            initial_rations_days=max(10, resources.k3_travel.supplies.rations_days),
            initial_water_days=max(10, resources.k3_travel.supplies.water_days),
        )
    else:
        for cid, cspec in WESTERN_WILDS_K3_CLOCKS.items():
            if cid not in k3.clocks:
                k3.clocks[cid] = AwayClockState(
                    clock_id=cid,
                    status="dormant",
                    trigger_mode=cspec.trigger_mode,
                    deadline_rounds=cspec.deadline_rounds,
                    max_stages=len(cspec.stage_ids),
                )
        for fid, (size, cid) in WESTERN_WILDS_LARGE_FORCES.items():
            if fid not in k3.large_forces:
                k3.large_forces[fid] = LargeForceState(
                    force_id=fid,
                    nominal_force_size=size,
                    clock_id=cid,
                )
    for cid, cstate in sess.state.k3_travel.clocks.items():
        if cid in WESTERN_WILDS_K3_CLOCKS:
            k3.clocks[cid] = cstate.model_copy(deep=True)
    for fid, fstate in sess.state.k3_travel.large_forces.items():
        if fid in WESTERN_WILDS_LARGE_FORCES:
            k3.large_forces[fid] = fstate.model_copy(deep=True)
    k3.supplies.rations_days = max(0, int(sess.state.rations_days))
    return k1, k3


def settle_western_wilds_victory(sess: WesternWildsSession, encounter_id: str) -> str:
    if encounter_id == "encounter.bmww.0318_giant_boars":
        return sess.resolve_boar_valley_0318(approach="combat_victory")
    if encounter_id == "encounter.bmww.0211_graptar_guard":
        return sess.resolve_pendar_0211(approach="combat_victory")
    if encounter_id == "encounter.bmww.0413_cruk_kobolds":
        return sess.resolve_kobold_grove_0413(approach="combat_victory")
    if encounter_id == "encounter.bmww.0415_nixie_sisters":
        return sess.resolve_nixie_islands_0415(approach="combat_victory")
    if encounter_id == "encounter.bmww.0515_lake_king_court":
        return sess.resolve_lake_king_0515(approach="combat_victory")
    if encounter_id == "encounter.bmww.0105_daur_anthar_guardian":
        return sess.resolve_daur_anthar_0105(approach="combat_victory")
    if encounter_id == "encounter.bmww.0616_ruchill_gorge_bridge":
        return sess.resolve_ruchill_burn_0616(approach="combat_victory")
    if encounter_id == "encounter.bmww.0214_young_black_dragon":
        return sess.resolve_black_dragon_fen_0214(approach="young_victory")
    if encounter_id == "encounter.bmww.0214_adult_black_dragon_lethal":
        return sess.resolve_black_dragon_fen_0214(approach="adult_victory")
    if encounter_id == "encounter.bmww.0214_black_dragon_pair_lethal":
        return sess.resolve_black_dragon_fen_0214(approach="both_victory")
    return f"Victory in {encounter_id}."


def _site_status_summary(sess: WesternWildsSession) -> dict[str, str]:
    st = sess.state
    oldan_status = (
        "debriefed"
        if st.arc_debriefed
        else "banquet_honored"
        if st.banquet_attended
        else "briefed"
        if st.mazardan_briefed
        else "unresolved"
    )
    return {
        "0217_oldan_hold": oldan_status,
        "0318_boar_valley": st.boar_0318_outcome,
        "0211_pendar_crags": st.pendar_0211_outcome,
        "0413_kobold_grove": st.kobold_0413_outcome,
        "0415_nixie_islands": st.nixie_0415_outcome,
        "0515_lake_king_court": st.lake_king_0515_outcome,
        "0105_daur_anthar": st.daur_0105_outcome,
        "0616_ruchill_burn": (
            st.ruchill_0616_outcome
            if st.ruchill_0616_outcome != "unresolved"
            else ("gorge_crossed" if st.ruchill_0616_crossed else "unresolved")
        ),
        "0214_black_dragon_fen": st.dragon_0214_outcome,
    }


def _build_western_wilds_view_dict(
    resources: ArcSharedResources,
    sess: WesternWildsSession,
    stored_messages: list[str],
) -> dict[str, Any]:
    loc = sess.state.location_id
    st = sess.state

    def _act(
        aid: str,
        label: str,
        method: str,
        params: dict[str, Any] | None = None,
        *,
        detail: str | None = None,
        enabled: bool = True,
        reason: str | None = None,
        category: str = "action",
        variant: str = "default",
    ) -> dict[str, Any]:
        return {
            "id": aid,
            "label": label,
            "detail": detail,
            "arc": "western_wilds",
            "method": method,
            "params": dict(params or {}),
            "enabled": enabled,
            "reason": reason,
            "category": category,
            "variant": variant,
        }

    travel_legs: list[dict[str, Any]] = []
    for dest, rounds, cost in sess.available_destinations():
        hrs = max(1, rounds // ROUNDS_PER_HOUR)
        cost_str = f" · {cost} gp skiff passage" if cost > 0 else " · Mountain / Trail"
        travel_legs.append(
            _act(
                f"bmww:travel:{dest}",
                f"Travel to {LOCATIONS_NAME[dest]}",
                "travel_to",
                {"destination": dest},
                detail=f"{hrs} hr{cost_str}",
                enabled=st.party_gp >= cost,
                reason=f"Requires {cost} gp skiff passage." if st.party_gp < cost else None,
                variant="travel",
            )
        )

    actions: list[dict[str, Any]] = []

    # Universal combat preparation
    if not st.acid_resistance_armed and (
        "bolzak_acid_mantle" in st.bolzak_commissions_owned
        or st.supply_stock.get("acid_ward_elixir", 0) > 0
    ):
        label = (
            "Fasten Bolzak Viz-Treated Acid Mantle (Acid Resistance Next Battle)"
            if "bolzak_acid_mantle" in st.bolzak_commissions_owned
            else "Drink Bolzak Acid-Ward Elixir (Acid Resistance Next Battle)"
        )
        actions.append(
            _act(
                "bmww:prep:acid_res",
                label,
                "arm_acid_resistance",
                detail="Halves Black Dragon Acid Breath and acid damage in the next battle.",
                category="prep",
                variant="primary",
            )
        )
    if not st.thunder_bomb_armed and st.supply_stock.get("thunder_chime_bomb", 0) > 0:
        actions.append(
            _act(
                "bmww:prep:thunder_bomb",
                "Prime Dwarven Thunder-Chime Bomb (Doubled vs Earth Elementals)",
                "arm_thunder_bomb",
                detail="Opens the next battle with a resonant Thunder shockwave exploiting Earth Elemental Vulnerability.",
                category="prep",
                variant="primary",
            )
        )
    if st.viz_ledger.total_viz >= 1:
        actions.append(
            _act(
                "bmww:viz:cast_ff",
                "Channel 1 Viz — Cast Feather Fall Slotlessly",
                "cast_slotless_viz_spell",
                {"spell_level": 1, "spell_id": "feather_fall"},
                detail="Consumes 1 raw Viz instead of a Level 1 spell slot (safe across 50-ft gorge drops).",
                category="viz",
            )
        )

    # Site-specific actions
    if loc == "loc.bmww.oldan_hold_0217":
        if not st.mazardan_briefed:
            actions.append(
                _act(
                    "bmww:0217:brief",
                    "Meet Lord Mazardan at Northern Company Hall (+2,000 XP)",
                    "brief_with_mazardan",
                    detail="Confirms Oldan Hold's true 200 gp/Viz rate and charts Boar Valley, Pendar Crags, Cruk's Grove, and the Western Lake.",
                    variant="primary",
                )
            )
        deeds = sess.slice1_deeds_completed()
        if not st.banquet_attended:
            actions.append(
                _act(
                    "bmww:0217:banquet",
                    f"Attend Annual Explorers' Banquet (+6,000 XP, +200 gp, Unlocks Deep Wilds · {deeds}/2 Deeds)",
                    "attend_explorers_banquet_0217",
                    detail="Verifies Rumor 16 (TRUE) and opens routes to Daur Anthar, Ruchill Burn Gorge, and Black Dragon Fen.",
                    enabled=deeds >= 2,
                    reason=f"Complete at least 2 western deeds first ({deeds}/2 completed)." if deeds < 2 else None,
                    variant="primary",
                )
            )
        if not st.slice2_unlocked:
            actions.append(
                _act(
                    "bmww:unlock_slice2",
                    "Chart Deep Western Wilds Early (Daur Anthar, Ruchill Burn & Black Dragon Fen)",
                    "unlock_slice2",
                    detail="Opens high-risk Level 8–11 expeditions immediately.",
                )
            )
        if not st.arc_debriefed and (
            st.daur_0105_outcome != "unresolved"
            or st.ruchill_0616_outcome != "unresolved"
            or st.dragon_0214_outcome != "unresolved"
        ):
            actions.append(
                _act(
                    "bmww:0217:debrief_arc",
                    "Seal Western Wilds & Oldan Hold Chronicle (+14,000 XP, +500 gp)",
                    "complete_arc_debrief_0217",
                    detail="Archives your deep-wilds discoveries with Lord Mazardan and the Bolzak Ironmasters.",
                    variant="primary",
                )
            )
        # Shared Viz trade & Bolzak commissions
        actions.append(
            _act(
                "bmww:0217:sell_viz",
                "Sell 1 Viz to Lord Mazardan (+200 gp)",
                "sell_viz_at_oldan_hold",
                {"amount": 1},
                detail="Honest Oldan Hold factor rate (200 gp per Viz, shared with Smoking Bay).",
                enabled=st.viz_ledger.total_viz >= 1,
                reason="Requires at least 1 raw Viz in your expedition ledger." if st.viz_ledger.total_viz < 1 else None,
                category="viz",
                variant="primary",
            )
        )
        for cid, cspec in BOLZAK_VIZ_COMMISSIONS.items():
            if cid not in st.bolzak_commissions_owned:
                viz_use = min(st.viz_ledger.total_viz, int(cspec["gp_value"]) // 100)
                gp_need = max(0, int(cspec["gp_value"]) - viz_use * 100)
                actions.append(
                    _act(
                        f"bmww:commission:{cid}",
                        f"Commission {cspec['label']} ({viz_use} Viz + {gp_need} gp)",
                        "commission_bolzak_viz_item",
                        {"item_id": cid, "viz_to_spend": viz_use},
                        detail=str(cspec["summary"]),
                        enabled=st.party_gp >= gp_need,
                        reason=f"Requires {gp_need} gp alongside {viz_use} Viz." if st.party_gp < gp_need else None,
                        category="viz",
                    )
                )
        for item_id, spec in WESTERN_WILDS_SUPPLY_CATALOG.items():
            price = sess.northern_company_price(item_id)
            actions.append(
                _act(
                    f"bmww:buy:{item_id}",
                    f"Buy {spec['label']} ({price} gp)",
                    "buy_supply",
                    {"item_id": item_id},
                    detail=str(spec["summary"]),
                    enabled=st.party_gp >= price,
                    reason=f"Requires {price} gp." if st.party_gp < price else None,
                    category="supply",
                )
            )

    elif loc == "loc.bmww.boar_valley_0318":
        if st.boar_0318_outcome == "unresolved":
            actions.append(
                _act(
                    "bmww:0318:bypass",
                    "Chart High Shale Bypass & Smoke Tusker Wallows (+12,000 XP, +200 gp)",
                    "resolve_boar_valley_0318",
                    {"approach": "trail_bypass"},
                    detail="Reopens safe winter hunting trails for Oldan Hold without fighting the giant herd.",
                    variant="primary",
                )
            )
            actions.append(
                _act(
                    "bmww:0318:combat",
                    "Hunt the White Mountain Alpha Tusker & Giant Boars",
                    "start_tactical_combat",
                    {"encounter_id": "encounter.bmww.0318_giant_boars"},
                    detail="Battle three charging Large tuskers with Bloodied Fury and knocking Gore.",
                    variant="combat",
                )
            )

    elif loc == "loc.bmww.pendar_crags_0211":
        if not st.pendar_0211_scouted:
            actions.append(
                _act(
                    "bmww:0211:scout",
                    "Scout Palisades & Verify Pendar Goblin Base (Rumor 2 TRUE, +4,000 XP)",
                    "scout_pendar_0211",
                    detail="Confirms King Graptar's 150 goblins, 12 paranoid hobgoblin guards, and raid plans on Newcombe.",
                    variant="primary",
                )
            )
        if st.pendar_0211_outcome == "unresolved":
            actions.append(
                _act(
                    "bmww:0211:usurper",
                    "Plant Forged Tallies to Fracture Graptar's Guards (+16,000 XP, +250 gp)",
                    "resolve_pendar_0211",
                    {"approach": "usurper_split"},
                    detail="Exploits King Graptar's fear of usurpers to break the Pendar warband without a pitched assault.",
                    enabled=st.pendar_0211_scouted,
                    reason="Scout King Graptar's palisades first." if not st.pendar_0211_scouted else None,
                    variant="primary",
                )
            )
            actions.append(
                _act(
                    "bmww:0211:combat",
                    "Assault King Graptar the Stupendous & His Iron Guard",
                    "start_tactical_combat",
                    {"encounter_id": "encounter.bmww.0211_graptar_guard"},
                    detail="Claim Graptar's +1 Warhammer in combat against Hobgoblin Aura of Authority.",
                    variant="combat",
                )
            )

    elif loc == "loc.bmww.kobold_grove_0413":
        if not st.kobold_0413_observed:
            actions.append(
                _act(
                    "bmww:0413:observe",
                    "Inspect the Glowing Sword of Law & Refute Rumor 1 (FALSE, +4,000 XP)",
                    "observe_kobold_grove_0413",
                    detail="Proves Strangeholms never held the Sword of Law—it stands untouched in Cruk's mossy glade.",
                    variant="primary",
                )
            )
        if st.kobold_0413_outcome == "unresolved":
            actions.append(
                _act(
                    "bmww:0413:truce",
                    "Swear Caravan Truce with High Chief Cruk (+12,000 XP, Sword Blessing)",
                    "resolve_kobold_grove_0413",
                    {"approach": "grove_truce"},
                    detail="Honors the lethal blade's ward and secures safe passage through Cruk's 190-kobold woods.",
                    variant="primary",
                )
            )
            actions.append(
                _act(
                    "bmww:0413:combat",
                    "Fight High Chief Cruk & Sub-Chief Kobold Guard",
                    "start_tactical_combat",
                    {"encounter_id": "encounter.bmww.0413_cruk_kobolds"},
                    detail="Skirmish against Pack Tactics kobolds guarding the sunlit clearing.",
                    variant="combat",
                )
            )

    elif loc == "loc.bmww.nixie_islands_0415":
        if not st.nixie_0415_surveyed:
            actions.append(
                _act(
                    "bmww:0415:survey",
                    "Expose Three Sisters' Captive Contest & Refute Rumor 11 (FALSE, +4,000 XP)",
                    "survey_nixie_islands_0415",
                    detail="Proves the three maidens hoard charmed mortals rather than giving away treasure.",
                    variant="primary",
                )
            )
        if st.nixie_0415_outcome == "unresolved":
            actions.append(
                _act(
                    "bmww:0415:escort",
                    "Outwit the Sisters' Rivalry & Escort Them Toward Their Father (+10,000 XP)",
                    "resolve_nixie_islands_0415",
                    {"approach": "sisters_escorted"},
                    detail="Turns the sisters' vanity against each other so all three board a barge for the Lake King's Court.",
                    variant="primary",
                )
            )
            actions.append(
                _act(
                    "bmww:0415:combat",
                    "Battle the Three Nixie Sisters",
                    "start_tactical_combat",
                    {"encounter_id": "encounter.bmww.0415_nixie_sisters"},
                    detail="Fey duel against three Magic-Resistant nixies wielding Charm Monster.",
                    variant="combat",
                )
            )

    elif loc == "loc.bmww.lake_king_court_0515":
        if not st.lake_king_0515_audience:
            actions.append(
                _act(
                    "bmww:0515:audience",
                    "Seek Audience with the Antlered Lake King",
                    "audience_lake_king_0515",
                    detail="The Lake King offers every mortal captive and Spring-Water Viz for his daughters' safe return.",
                    variant="primary",
                )
            )
        if st.lake_king_0515_outcome == "unresolved":
            can_reunite = st.nixie_0415_outcome == "sisters_escorted"
            actions.append(
                _act(
                    "bmww:0515:reunite",
                    "Present the Three Sisters & Seal the Reunion Accord (+10,000 XP, +2 Viz)",
                    "resolve_lake_king_0515",
                    {"approach": "reunion_accord"},
                    detail="Frees all mortal captives peacefully and earns 2 flasks of Spring-Water Viz.",
                    enabled=can_reunite,
                    reason="Escort the Three Nixie Sisters peacefully from the Three Sisters Islets first." if not can_reunite else None,
                    variant="primary",
                )
            )
            actions.append(
                _act(
                    "bmww:0515:combat",
                    "Challenge the Lake King & His Reed Court Guard",
                    "start_tactical_combat",
                    {"encounter_id": "encounter.bmww.0515_lake_king_court"},
                    detail="High-magic fey battle against the antlered Lake King and court nixies (+2 Viz).",
                    variant="combat",
                )
            )

    elif loc == "loc.bmww.daur_anthar_0105":
        if not st.daur_0105_studied:
            actions.append(
                _act(
                    "bmww:0105:study",
                    "Transcribe Gamli Norreshield's Viz-Metallurgy Tablets (+10,000 XP)",
                    "study_daur_anthar_0105",
                    detail="Documents the Viz-metal vein and reveals the Earth Elemental guardian's Thunder Vulnerability.",
                    variant="primary",
                )
            )
        if st.daur_0105_outcome == "unresolved":
            actions.append(
                _act(
                    "bmww:0105:accord",
                    "Present Bolzak Seal in Terran to Claim Gamli's Vein (+50,000 XP, +4 Viz)",
                    "resolve_daur_anthar_0105",
                    {"approach": "terran_accord"},
                    detail="Satisfies the bound guardian's ancient dwarven oath without shattering the forge-hall.",
                    enabled=st.daur_0105_studied,
                    reason="Transcribe Gamli Norreshield's Viz-metallurgy tablets first." if not st.daur_0105_studied else None,
                    variant="primary",
                )
            )
            actions.append(
                _act(
                    "bmww:0105:combat",
                    "Battle the Daur Anthar Viz-Veined Earth Elemental",
                    "start_tactical_combat",
                    {"encounter_id": "encounter.bmww.0105_daur_anthar_guardian"},
                    detail="Two Large Earth Elementals with Earth Glide and Thunder Vulnerability — prime a Thunder-Chime Bomb!",
                    variant="combat",
                )
            )

    elif loc == "loc.bmww.ruchill_burn_0616":
        if not st.ruchill_0616_surveyed:
            actions.append(
                _act(
                    "bmww:0616:survey",
                    "Survey Tiered Gorge Vaults & Verify Rumor 19 (TRUE, +10,000 XP)",
                    "survey_ruchill_burn_0616",
                    detail="Confirms untouched Bright Empire wizard conclaves lining the 50-ft limestone chasm.",
                    variant="primary",
                )
            )
        if not st.ruchill_0616_crossed:
            actions.append(
                _act(
                    "bmww:0616:cross",
                    "Cross the 50-ft Ruchill Burn Gorge Bridges",
                    "cross_ruchill_gorge_0616",
                    detail="Safe with Flight, Bolzak Gorge Pitons, Athletics DC 14, or Feather Fall; slips drop 50 ft (5d6).",
                    variant="primary",
                )
            )
        elif st.ruchill_0616_outcome == "unresolved":
            actions.append(
                _act(
                    "bmww:0616:stealth",
                    "Pick Corroded Bronze Seals & Harvest Cliff-Vein Viz (+50,000 XP, +4 Viz)",
                    "resolve_ruchill_burn_0616",
                    {"approach": "stealth_vaulted"},
                    detail="Extracts 4 Iridescent-Rock Viz and a Bright Empire codex beneath the eaves.",
                    variant="primary",
                )
            )
            actions.append(
                _act(
                    "bmww:0616:combat",
                    "Clear the Gorge Bridge Guardian & Limestone Gargoyles",
                    "start_tactical_combat",
                    {"encounter_id": "encounter.bmww.0616_ruchill_gorge_bridge"},
                    detail="Bridge clash against a Gorge Earth Elemental and two perched Gargoyles (+4 Viz).",
                    variant="combat",
                )
            )

    elif loc == "loc.bmww.black_dragon_fen_0214":
        if not st.dragon_0214_recon:
            actions.append(
                _act(
                    "bmww:0214:recon",
                    "Scout the Slaughtered Deer Meadow From Windward Reeds (+10,000 XP)",
                    "recon_black_dragon_fen_0214",
                    detail="Charts both the Adult Black Dragon mother and Young child; warns to arm Acid Resistance.",
                    variant="primary",
                )
            )
        if st.dragon_0214_outcome == "unresolved":
            actions.append(
                _act(
                    "bmww:0214:tribute",
                    "Lay 250 gp Silver Tribute & Parley in Draconic (+60,000 XP, +1,000 gp Relics)",
                    "resolve_black_dragon_fen_0214",
                    {"approach": "tribute_distracted"},
                    detail="Steers both black wyrms away from Oldan Hold roads while salvaging outer fen relics.",
                    enabled=st.dragon_0214_recon and st.party_gp >= 250,
                    reason=(
                        "Scout the fen first."
                        if not st.dragon_0214_recon
                        else ("Requires 250 gp silver tribute." if st.party_gp < 250 else None)
                    ),
                    variant="primary",
                )
            )
            actions.append(
                _act(
                    "bmww:0214:combat_young",
                    "Lure & Fight the Young Black Dragon",
                    "start_tactical_combat",
                    {"encounter_id": "encounter.bmww.0214_young_black_dragon"},
                    detail="30-ft Acid Breath line (DC 14 DEX) — arm Acid Resistance first!",
                    variant="combat",
                )
            )
        if st.dragon_0214_outcome not in {"adult_slain", "both_slain"}:
            actions.append(
                _act(
                    "bmww:0214:combat_adult",
                    "Challenge the Adult Black Dragon Mother (Extreme Danger)",
                    "start_tactical_combat",
                    {"encounter_id": "encounter.bmww.0214_adult_black_dragon_lethal"},
                    detail="60-ft Acid Breath line (DC 18 DEX), Legendary Resistance, and Legendary Actions.",
                    variant="warning",
                )
            )
        if st.dragon_0214_outcome != "both_slain":
            actions.append(
                _act(
                    "bmww:0214:combat_both",
                    "Fight Both Black Dragon Mother & Child Together (Apex Challenge)",
                    "start_tactical_combat",
                    {"encounter_id": "encounter.bmww.0214_black_dragon_pair_lethal"},
                    detail="Simultaneous clash with the Adult Black Dragon Mother and her Young Black Dragon.",
                    variant="warning",
                )
            )

    actions.append(_act("bmww:rest:short", "Short Rest (1 hr)", "short_rest", category="rest"))
    actions.append(_act("bmww:rest:long", "Long Rest (8 hr)", "long_rest", category="rest"))

    factions = [
        {
            "faction_id": fid,
            "name": BLACKMARSH_ALL_FACTIONS[fid].name,
            "leader": BLACKMARSH_ALL_FACTIONS[fid].leader_name,
            "reputation": fs.reputation,
            "tier": fs.tier,
            "price_multiplier": STANDING_PRICE_MULTIPLIERS.get(fs.tier, 1.0),
            "known": fs.known_to_party,
        }
        for fid, fs in st.k1_factions.standings.items()
        if fid in BLACKMARSH_ALL_FACTIONS
    ]
    knowledge = [
        {
            "knowledge_id": kid,
            "status": ke.status,
            "summary": WESTERN_WILDS_KNOWLEDGE[kid].summary,
            "canonical_truth": WESTERN_WILDS_KNOWLEDGE[kid].canonical_truth,
            "evidence_note": ke.evidence_note,
        }
        for kid, ke in st.k1_factions.knowledge.items()
        if kid in WESTERN_WILDS_KNOWLEDGE and ke.status != "unheard"
    ]
    clocks = [
        {
            "clock_id": cid,
            "label": WESTERN_WILDS_K3_CLOCKS[cid].label,
            "status": cs.status,
            "elapsed_rounds": cs.elapsed_rounds,
            "deadline_rounds": cs.deadline_rounds,
            "stage": cs.stage,
            "max_stages": cs.max_stages,
            "stages_fired": list(cs.stages_fired),
        }
        for cid, cs in st.k3_travel.clocks.items()
        if cid in WESTERN_WILDS_K3_CLOCKS
    ]
    # A foe who is dead, beaten or driven off is no longer there to be seen. The sisters also
    # leave their islets when the party escorts them to their father's court.
    portrait_keys = {
        "loc.bmww.oldan_hold_0217": ["lord_mazardan"],
        "loc.bmww.boar_valley_0318": ["giant_boar"] if st.boar_0318_outcome != "herd_culled" else [],
        "loc.bmww.pendar_crags_0211": ["hobgoblin_warlord"] if st.pendar_0211_outcome == "unresolved" else [],
        "loc.bmww.kobold_grove_0413": ["kobold_warrior"] if st.kobold_0413_outcome != "cruk_defeated" else [],
        "loc.bmww.nixie_islands_0415": ["nixie"] if st.nixie_0415_outcome == "unresolved" else [],
        "loc.bmww.lake_king_court_0515": (
            [] if st.lake_king_0515_outcome == "lake_king_defeated"
            else ["lake_king"] if st.nixie_0415_outcome == "sisters_defeated"
            else ["lake_king", "nixie"]
        ),
        "loc.bmww.daur_anthar_0105": ["earth_elemental"] if st.daur_0105_outcome != "guardian_slain" else [],
        "loc.bmww.ruchill_burn_0616": ["gorge_elemental"] if st.ruchill_0616_outcome != "bridge_cleared" else [],
        # The mother is still in the fen after her child has died or a tribute was paid.
        "loc.bmww.black_dragon_fen_0214": (
            ["black_dragon"] if st.dragon_0214_outcome not in {"adult_slain", "both_slain"} else []
        ),
    }.get(loc, [])
    portraits = [
        {
            "id": f"bmww:{k}",
            "name": WESTERN_WILDS_PORTRAITS[k][0],
            "role": WESTERN_WILDS_PORTRAITS[k][1],
            "url": WESTERN_WILDS_PORTRAITS[k][2],
        }
        for k in portrait_keys
    ]

    ending_text: str | None = None
    if st.arc_debriefed:
        cat2 = load_catalog("blackmarsh_western_wilds_slice2", approved=True)
        ending_text = next((a.text for a in cat2.assets if a.id == "bmww2.ending.arc_complete"), None)
    elif st.banquet_attended:
        cat1 = load_catalog("blackmarsh_western_wilds_slice1", approved=True)
        ending_text = next((a.text for a in cat1.assets if a.id == "bmww1.ending.banquet_complete"), None)

    return {
        "slice": "slice2" if st.slice2_unlocked else "slice1",
        "title": "Western Wilds & Oldan Hold",
        "location_id": loc,
        "location_name": LOCATIONS_NAME[loc],
        "hex_code": LOCATIONS_HEX[loc],
        "description": current_description(sess),
        "scene_url": WESTERN_WILDS_SCENES[loc],
        "map_url": WESTERN_WILDS_MAP_URL,
        "portraits": portraits,
        "party_xp": st.party_xp,
        "party_gp": st.party_gp,
        "elapsed_rounds": st.elapsed_rounds,
        "rations_days": st.rations_days,
        "viz_total": st.viz_ledger.total_viz,
        "viz_sold": st.viz_ledger.sold_viz,
        "viz_by_form": dict(sorted(st.viz_ledger.by_form.items())),
        "bolzak_commissions_owned": list(st.bolzak_commissions_owned),
        "supply_stock": dict(sorted(st.supply_stock.items())),
        "acid_resistance_armed": st.acid_resistance_armed,
        "thunder_bomb_armed": st.thunder_bomb_armed,
        "viz_alloy_edge_armed": st.viz_alloy_edge_armed,
        "banquet_attended": st.banquet_attended,
        "graptar_warhammer_owned": st.graptar_warhammer_owned,
        "sword_of_law_blessing": st.sword_of_law_blessing,
        "gamli_ingot_recovered": st.gamli_ingot_recovered,
        "ruchill_0616_crossed": st.ruchill_0616_crossed,
        "ruchill_0616_cross_method": st.ruchill_0616_cross_method,
        "site_status": _site_status_summary(sess),
        "factions": factions,
        "knowledge": knowledge,
        "clocks": clocks,
        "travel_legs": travel_legs,
        "actions": actions,
        "messages": list(stored_messages or [current_description(sess)]),
        "ending_text": ending_text,
        "can_advance_slice2": not st.slice2_unlocked,
    }


class WesternWildsArcAdapter:
    """Typed ``RegionalArcAdapter`` implementation for Western Wilds & Oldan Hold (Slice 1 + 2)."""

    descriptor = ArcAdapterDescriptor(
        arc="western_wilds",
        supported_slices=("slice1", "slice2"),
        entry_methods=("enter_western_wilds", "advance_western_wilds_slice2"),
        slice2_advance_methods=("advance_western_wilds_slice2",),
        combat_launch_method="start_tactical_combat",
        method_aliases={},
        allowed_methods_by_slice={
            "slice1": WESTERN_WILDS_SLICE1_ALLOWED_METHODS,
            "slice2": WESTERN_WILDS_SLICE2_ALLOWED_METHODS,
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
            arc="western_wilds",
            method=request.method,
            code_prefix="destructive_western_wilds_transition_rejected",
        )
        is_advance = bool(request.advance_slice2 or request.method == "advance_western_wilds_slice2")
        allowed_keys = set() if is_advance else {"slice"}
        extra_keys = sorted(k for k in request.params if k not in allowed_keys)
        if extra_keys:
            raise ArcInvalidParamsError(
                f"unexpected_western_wilds_entry_params:{','.join(extra_keys)}",
                code="unexpected_western_wilds_entry_params",
                arc="western_wilds",
                method=request.method,
            )

        if is_advance:
            req_slice: str = "slice2"
        elif "slice" in request.params:
            raw_slice = request.params["slice"]
            if type(raw_slice) is not str or raw_slice not in VALID_WESTERN_WILDS_SLICES:
                raise ArcInvalidParamsError(
                    f"invalid_western_wilds_slice:{raw_slice!r}",
                    code="invalid_western_wilds_slice",
                    arc="western_wilds",
                    method=request.method,
                )
            req_slice = raw_slice
        elif request.requested_slice is not None:
            if request.requested_slice not in VALID_WESTERN_WILDS_SLICES:
                raise ArcInvalidParamsError(
                    f"invalid_western_wilds_slice:{request.requested_slice!r}",
                    code="invalid_western_wilds_slice",
                    arc="western_wilds",
                    method=request.method,
                )
            req_slice = request.requested_slice
        else:
            req_slice = snapshot.slice or "slice1"

        if snapshot.snapshot_json is None and snapshot.slice is not None:
            raise ArcCorruptStateError(
                f"missing_stored_western_wilds_snapshot:{snapshot.slice!r}",
                code="missing_stored_western_wilds_snapshot",
                arc="western_wilds",
            )

        res = resources.clone()
        notes: list[str] = []
        wwsess = _load_western_wilds_from_resources(snapshot, res)
        if wwsess is None:
            wwsess = _create_fresh_western_wilds_from_resources(res, req_slice)  # type: ignore[arg-type]
            transition: ArcEntryTransition = "fresh"
        elif wwsess.state.slice2_unlocked and req_slice == "slice1":
            transition = "preserved_slice2_over_slice1"
            notes.append(WESTERN_WILDS_PRESERVED_SLICE2_NOTE)
        elif not wwsess.state.slice2_unlocked and req_slice == "slice2":
            wwsess.unlock_slice2()
            transition = "promoted_slice2"
        else:
            transition = "resumed"

        xp_before = _resources_party_xp(res)
        gp_before = res.party_gp
        rounds_before = res.elapsed_rounds
        effective_slice: ArcSlice = "slice2" if wwsess.state.slice2_unlocked else "slice1"
        messages = notes + [current_description(wwsess)]
        xp_delta = max(0, int(wwsess.state.party_xp) - xp_before)
        gp_delta = int(wwsess.state.party_gp) - gp_before
        rounds_delta = max(0, int(wwsess.state.elapsed_rounds) - rounds_before)
        k1, k3 = _merged_western_wilds_ledgers(res, wwsess)

        staged = ArcSliceSnapshot(
            arc="western_wilds",
            slice=effective_slice,
            snapshot_json=dump_western_wilds_session(wwsess),
            messages=messages,
        )
        return ArcEntryOutcome(
            arc="western_wilds",
            effective_slice=effective_slice,
            transition=transition,
            activate_arc=True,
            staged_snapshot=staged,
            resource_delta=ArcResourceDelta(
                xp_delta=xp_delta,
                gold_gp_delta=gp_delta,
                sync_gold=True,
                elapsed_rounds_delta=rounds_delta,
                k1_factions=k1,
                k3_travel=k3,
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
                    f"missing_stored_western_wilds_snapshot:{snapshot.slice!r}",
                    code="missing_stored_western_wilds_snapshot",
                    arc="western_wilds",
                )
            return ArcResumeOutcome(
                arc="western_wilds",
                present=False,
                staged_snapshot=snapshot.model_copy(deep=True),
            )
        res = resources.clone()
        wwsess = _load_western_wilds_from_resources(snapshot, res)
        assert wwsess is not None
        effective_slice: ArcSlice = "slice2" if wwsess.state.slice2_unlocked else "slice1"
        k1, k3 = _merged_western_wilds_ledgers(res, wwsess)
        staged = ArcSliceSnapshot(
            arc="western_wilds",
            slice=effective_slice,
            snapshot_json=dump_western_wilds_session(wwsess),
            messages=list(snapshot.messages),
        )
        return ArcResumeOutcome(
            arc="western_wilds",
            present=True,
            effective_slice=effective_slice,
            staged_snapshot=staged,
            resource_delta=ArcResourceDelta(k1_factions=k1, k3_travel=k3),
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
                arc="western_wilds",
                method=request.method,
                code_prefix="destructive_western_wilds_transition_rejected",
            )
            if request.params:
                extra = sorted(request.params)
                raise ArcInvalidParamsError(
                    f"unexpected_western_wilds_entry_params:{','.join(extra)}",
                    code="unexpected_western_wilds_entry_params",
                    arc="western_wilds",
                    method=request.method,
                )
            return ValidatedArcCommand(
                arc="western_wilds",
                method=request.method,
                canonical_method=request.method,
                params={},
                hub_hook=request.hub_hook,
                is_slice_advance=True,
            )

        effective_slice: ArcSlice = snapshot.slice if snapshot.slice in VALID_WESTERN_WILDS_SLICES else "slice1"
        allowed = self.descriptor.allowed_methods_by_slice.get(effective_slice, frozenset())
        if request.method not in allowed:
            raise ArcUnknownCommandError(
                f"unknown_western_wilds_method:{request.method}",
                code="unknown_western_wilds_method",
                arc="western_wilds",
                method=request.method,
            )
        reject_destructive_params(
            request.params,
            arc="western_wilds",
            method=request.method,
            code_prefix="destructive_western_wilds_transition_rejected",
        )
        schema = _WESTERN_WILDS_PARAM_SCHEMAS[request.method]
        validated = validate_typed_params(
            schema,
            request.params,
            arc="western_wilds",
            method=request.method,
            code_prefix="invalid_western_wilds_params",
        )
        return ValidatedArcCommand(
            arc="western_wilds",
            method=request.method,
            canonical_method=request.method,
            params=validated.model_dump(),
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
                arc="western_wilds",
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
                arc="western_wilds",
                method=request.method,
                activate_arc=setup_out.activate_arc,
                staged_snapshot=setup_out.staged_snapshot,
                resource_delta=setup_out.resource_delta,
                combat_setup=setup_out.combat_setup,
                messages=setup_out.messages,
                rng_state=setup_out.rng_state,
            )

        res = resources.clone()
        wwsess = _load_western_wilds_from_resources(snapshot, res)
        if wwsess is None:
            wwsess = _create_fresh_western_wilds_from_resources(res, "slice1")

        xp_before = wwsess.state.party_xp
        gp_before = wwsess.state.party_gp
        rounds_before = wwsess.state.elapsed_rounds
        method = validated.canonical_method
        params = validated.params
        rest_recovery: ArcRestRecoveryKind = "none"
        update_last_rest_round = False
        hero_updates: dict[str, ArcHeroDelta] = {}
        note = ""

        try:
            if method == "travel_to":
                note = wwsess.travel_to(str(params["destination"]))
            elif method == "unlock_slice2":
                note = wwsess.unlock_slice2()
            elif method == "short_rest":
                note = wwsess.short_rest()
                rest_recovery = "short"
            elif method == "long_rest":
                note = wwsess.long_rest()
                rest_recovery = "long"
                update_last_rest_round = True
            elif method == "buy_supply":
                note = wwsess.buy_supply(str(params["item_id"]))
            elif method == "sell_viz_at_oldan_hold":
                note = wwsess.sell_viz_at_oldan_hold(amount=int(params["amount"]))
            elif method == "commission_bolzak_viz_item":
                note = wwsess.commission_bolzak_viz_item(
                    str(params["item_id"]),
                    viz_to_spend=int(params["viz_to_spend"]),
                )
            elif method == "cast_slotless_viz_spell":
                note = wwsess.cast_slotless_viz_spell(
                    spell_level=int(params["spell_level"]),
                    spell_id=str(params["spell_id"]),
                )
            elif method == "arm_acid_resistance":
                note = wwsess.arm_acid_resistance()
            elif method == "arm_thunder_bomb":
                note = wwsess.arm_thunder_bomb()
            elif method == "brief_with_mazardan":
                note = wwsess.brief_with_mazardan()
            elif method == "resolve_boar_valley_0318":
                note = wwsess.resolve_boar_valley_0318(approach=params["approach"])
            elif method == "scout_pendar_0211":
                note = wwsess.scout_pendar_0211()
            elif method == "resolve_pendar_0211":
                note = wwsess.resolve_pendar_0211(approach=params["approach"])
            elif method == "observe_kobold_grove_0413":
                note = wwsess.observe_kobold_grove_0413()
            elif method == "resolve_kobold_grove_0413":
                note = wwsess.resolve_kobold_grove_0413(approach=params["approach"])
            elif method == "survey_nixie_islands_0415":
                note = wwsess.survey_nixie_islands_0415()
            elif method == "resolve_nixie_islands_0415":
                note = wwsess.resolve_nixie_islands_0415(approach=params["approach"])
            elif method == "audience_lake_king_0515":
                note = wwsess.audience_lake_king_0515()
            elif method == "resolve_lake_king_0515":
                note = wwsess.resolve_lake_king_0515(approach=params["approach"])
            elif method == "attend_explorers_banquet_0217":
                note = wwsess.attend_explorers_banquet_0217()
            elif method == "study_daur_anthar_0105":
                note = wwsess.study_daur_anthar_0105()
            elif method == "resolve_daur_anthar_0105":
                note = wwsess.resolve_daur_anthar_0105(approach=params["approach"])
            elif method == "survey_ruchill_burn_0616":
                note = wwsess.survey_ruchill_burn_0616()
            elif method == "cross_ruchill_gorge_0616":
                living = [h for h in res.heroes if not h.dead]
                has_flight = any(ab in {"fly", "wind_walk"} for h in living for ab in h.granted_abilities)
                has_ff = any("feather_fall" in h.granted_abilities for h in living)
                best_check = max(
                    (
                        max(
                            ((h.strength - 10) // 2) + (h.proficiency_bonus if "athletics" in h.skills else 0),
                            ((h.dexterity - 10) // 2) + (h.proficiency_bonus if "acrobatics" in h.skills else 0),
                        )
                        for h in living
                    ),
                    default=3,
                )
                note, fall_dmg = wwsess.cross_ruchill_gorge_0616(
                    has_flight=has_flight,
                    has_feather_fall=has_ff,
                    best_athletics_or_acrobatics=best_check,
                )
                if fall_dmg > 0:
                    for hid, u in res.party_units.items():
                        if not u.dead and u.hp > 0:
                            hero_updates[hid] = ArcHeroDelta(hp=max(1, u.hp - fall_dmg))
            elif method == "resolve_ruchill_burn_0616":
                note = wwsess.resolve_ruchill_burn_0616(approach=params["approach"])
            elif method == "recon_black_dragon_fen_0214":
                note = wwsess.recon_black_dragon_fen_0214()
            elif method == "resolve_black_dragon_fen_0214":
                note = wwsess.resolve_black_dragon_fen_0214(approach=params["approach"])
            elif method == "complete_arc_debrief_0217":
                note = wwsess.complete_arc_debrief_0217()
        except (ValueError, KeyError) as exc:
            raise ArcTransitionRejectedError(str(exc), arc="western_wilds", method=request.method) from exc

        effective_slice: ArcSlice = "slice2" if wwsess.state.slice2_unlocked else "slice1"
        messages = [note] if note else [current_description(wwsess)]
        xp_delta = max(0, int(wwsess.state.party_xp) - int(xp_before))
        gp_delta = int(wwsess.state.party_gp) - int(gp_before)
        rounds_delta = max(0, int(wwsess.state.elapsed_rounds) - int(rounds_before))
        k1, k3 = _merged_western_wilds_ledgers(res, wwsess)

        staged = ArcSliceSnapshot(
            arc="western_wilds",
            slice=effective_slice,
            snapshot_json=dump_western_wilds_session(wwsess),
            messages=messages,
        )
        return ArcCommandOutcome(
            arc="western_wilds",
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
                hero_updates=hero_updates,
                k1_factions=k1,
                k3_travel=k3,
            ),
            messages=list(messages),
        )

    def project_view(
        self,
        snapshot: ArcSliceSnapshot,
        resources: ArcSharedResources,
        request: ArcProjectionRequest,
    ) -> ArcProjectionOutcome:
        res = resources.clone() if snapshot.snapshot_json else resources
        wwsess = _load_western_wilds_from_resources(snapshot, res) if snapshot.snapshot_json else None
        in_slice2 = (
            snapshot.slice == "slice2" or (wwsess is not None and wwsess.state.slice2_unlocked)
        ) and bool(snapshot.snapshot_json)

        available_options: list[ArcProjectedOption] = []
        if not in_slice2:
            available_options.append(
                ArcProjectedOption(
                    id="blackmarsh_western_wilds_slice1",
                    arc="western_wilds",
                    slice="slice1",
                    title="Western Wilds — Oldan Hold, Pendar Rim & Enchanted Lake",
                    subtitle="Lord Mazardan & Northern Company, Boar Valley, King Graptar, Cruk's Sword of Law & Nixie Courts",
                    level_band=[6, 8],
                    map_url=WESTERN_WILDS_MAP_URL,
                    started=(snapshot.slice == "slice1" and bool(snapshot.snapshot_json)),
                    active=(request.active_arc == "western_wilds" and snapshot.slice == "slice1"),
                    launch_intent=ArcLaunchIntentSpec(
                        arc="hub",
                        method="enter_western_wilds",
                        params={"slice": "slice1"},
                    ),
                )
            )
        available_options.append(
            ArcProjectedOption(
                id="blackmarsh_western_wilds_slice2",
                arc="western_wilds",
                slice="slice2",
                title="Western Wilds — Viz Forges, Gorge Ruins & Black Dragon Fen",
                subtitle="Daur Anthar Viz-Forge & Earth Elemental, 50-ft Ruchill Burn Gorge & Black Dragon Mother and Child",
                level_band=[8, 11],
                map_url=WESTERN_WILDS_SLICE2_MAP_URL,
                started=in_slice2,
                active=(request.active_arc == "western_wilds" and snapshot.slice == "slice2"),
                launch_intent=ArcLaunchIntentSpec(
                    arc="hub",
                    method="enter_western_wilds",
                    params={"slice": "slice2"},
                ),
            )
        )

        hub_hooks: list[ArcProjectedAction] = []
        if request.campaign_mode == "explore" and request.active_arc == "none" and request.at_castle_hub:
            ww_slice: ArcSlice = snapshot.slice if snapshot.slice in VALID_WESTERN_WILDS_SLICES else "slice1"
            resume_part = "Oldan Hold & Pendar Rim" if ww_slice == "slice1" else "Deep Western Wilds"
            hub_hooks.append(
                ArcProjectedAction(
                    id="hub:western_wilds:enter",
                    label=f"Western Wilds & Oldan Hold (Resume — {resume_part})" if snapshot.snapshot_json else "Western Wilds & Oldan Hold (Levels 6–11)",
                    detail=(
                        "Oldan Hold & Lord Mazardan's Viz market, Boar Valley, King Graptar's Pendar Crags, "
                        "Cruk's Sword of Law, the Nixie Courts, Daur Anthar, Ruchill Burn Gorge, and Black Dragon Fen."
                    ),
                    arc="hub",
                    method="enter_western_wilds",
                    params={"slice": ww_slice},
                    variant="travel",
                )
            )

        arc_view = _build_western_wilds_view_dict(res, wwsess, list(snapshot.messages)) if wwsess is not None else None
        return ArcProjectionOutcome(
            arc="western_wilds",
            available_options=available_options,
            hub_hooks=hub_hooks,
            arc_view=arc_view,
            can_advance_slice2=(wwsess is not None and not wwsess.state.slice2_unlocked),
        )

    def setup_combat(
        self,
        snapshot: ArcSliceSnapshot,
        resources: ArcSharedResources,
        request: ArcCombatSetupRequest,
    ) -> ArcCombatSetupOutcome:
        res = resources.clone()
        wwsess = _load_western_wilds_from_resources(snapshot, res)
        if wwsess is None:
            wwsess = _create_fresh_western_wilds_from_resources(res, "slice1")
        effective_slice: ArcSlice = "slice2" if wwsess.state.slice2_unlocked else "slice1"

        enc_id = request.encounter_id
        spec = ENCOUNTER_SPECS.get(enc_id)
        if spec is None:
            raise ArcTransitionRejectedError(
                f"unknown_western_wilds_encounter:{enc_id}",
                code="unknown_western_wilds_encounter",
                arc="western_wilds",
                method="start_tactical_combat",
            )
        if enc_id == "encounter.bmww.0616_ruchill_gorge_bridge" and not wwsess.state.ruchill_0616_crossed:
            raise ArcTransitionRejectedError(
                "cross_ruchill_gorge_0616_first",
                code="cross_ruchill_gorge_0616_first",
                arc="western_wilds",
                method="start_tactical_combat",
            )

        combatant_specs = [
            ArcCombatantSpec(
                actor_id=eid,
                name=ename,
                creature_ref=cref,
            )
            for eid, ename, cref in spec["enemies"]
        ]

        acid_res_active = bool(wwsess.state.acid_resistance_armed)
        thunder_bomb_active = bool(wwsess.state.thunder_bomb_armed)
        viz_edge_active = bool(wwsess.state.viz_alloy_edge_armed)
        wwsess.state.acid_resistance_armed = False
        wwsess.state.thunder_bomb_armed = False

        prep = ArcWesternWildsPrepConfig(
            acid_resistance_active=acid_res_active,
            thunder_bomb_active=thunder_bomb_active,
            viz_alloy_edge_active=viz_edge_active,
            in_lair=bool(spec.get("in_lair", False)),
        )
        extra_logs: list[tuple[str, str, str]] = []
        if acid_res_active:
            extra_logs.append(
                ("buff", "Bolzak Acid Ward", "Acid Resistance shields the party against Black Dragon Acid Breath this battle!")
            )
        if thunder_bomb_active:
            extra_logs.append(
                ("buff", "Dwarven Thunder-Chime Bomb", "A thunderous shockwave cracks basalt stone — doubled Thunder damage strikes Earth Elementals!")
            )
        if viz_edge_active:
            extra_logs.append(
                ("buff", "Viz-Alloy / +1 Warhammer Edge", "Honed Bolzak Viz-alloy steel grants +1 to weapon attack and damage rolls this battle.")
            )
        if prep.in_lair:
            extra_logs.append(
                ("buff", "Acidic Fen Lair", "Corrosive peat mist empowers the Adult Black Dragon Mother's Legendary Actions!")
            )

        msg = f"Engaged {spec['title']}!"
        staged = ArcSliceSnapshot(
            arc="western_wilds",
            slice=effective_slice,
            snapshot_json=dump_western_wilds_session(wwsess),
            messages=[msg],
        )
        k1, k3 = _merged_western_wilds_ledgers(res, wwsess)
        return ArcCombatSetupOutcome(
            arc="western_wilds",
            activate_arc=True,
            staged_snapshot=staged,
            resource_delta=ArcResourceDelta(
                sync_gold=True,
                k1_factions=k1,
                k3_travel=k3,
            ),
            combat_setup=ArcCombatSetup(
                arc="western_wilds",
                encounter_id=enc_id,
                title=str(spec["title"]),
                combatant_specs=combatant_specs,
                can_withdraw=True,
                western_wilds_prep=prep,
                extra_logs=extra_logs,
            ),
            messages=[msg],
        )

    def settle_combat(
        self,
        snapshot: ArcSliceSnapshot,
        resources: ArcSharedResources,
        result: ArcCombatResultInput,
    ) -> ArcSettlementOutcome:
        if not result.won:
            note = f"Defeated in {result.title}. The party withdraws safely to regroup."
            staged = ArcSliceSnapshot(
                arc="western_wilds",
                slice=snapshot.slice,
                snapshot_json=snapshot.snapshot_json,
                messages=[note],
            )
            return ArcSettlementOutcome(
                arc="western_wilds",
                outcome_kind="defeat",
                staged_snapshot=staged,
                resource_delta=ArcResourceDelta(recover_all_downed_to_1hp=True),
                messages=[note],
            )

        res = resources.clone()
        wwsess = _load_western_wilds_from_resources(snapshot, res)
        if wwsess is None:
            note = f"Victory in {result.title}!"
            return ArcSettlementOutcome(
                arc="western_wilds",
                outcome_kind="victory",
                staged_snapshot=ArcSliceSnapshot(
                    arc="western_wilds",
                    slice=snapshot.slice,
                    snapshot_json=snapshot.snapshot_json,
                    messages=[note],
                ),
                resource_delta=ArcResourceDelta(recover_all_downed_to_1hp=True),
                messages=[note],
            )

        xp_before = wwsess.state.party_xp
        gp_before = wwsess.state.party_gp
        rounds_before = wwsess.state.elapsed_rounds
        ww_note = settle_western_wilds_victory(wwsess, result.encounter_id)
        # Read after settlement: winning here may itself unlock Slice 2.
        effective_slice: ArcSlice = "slice2" if wwsess.state.slice2_unlocked else "slice1"
        messages = [f"Victory in {result.title}!", ww_note]
        xp_delta = max(0, int(wwsess.state.party_xp) - int(xp_before))
        gp_delta = int(wwsess.state.party_gp) - int(gp_before)
        rounds_delta = max(0, int(wwsess.state.elapsed_rounds) - int(rounds_before))
        k1, k3 = _merged_western_wilds_ledgers(res, wwsess)

        staged = ArcSliceSnapshot(
            arc="western_wilds",
            slice=effective_slice,
            snapshot_json=dump_western_wilds_session(wwsess),
            messages=messages,
        )
        return ArcSettlementOutcome(
            arc="western_wilds",
            outcome_kind="victory",
            staged_snapshot=staged,
            resource_delta=ArcResourceDelta(
                recover_all_downed_to_1hp=True,
                xp_delta=xp_delta,
                gold_gp_delta=gp_delta,
                sync_gold=True,
                elapsed_rounds_delta=rounds_delta,
                k1_factions=k1,
                k3_travel=k3,
            ),
            messages=messages,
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
                arc="western_wilds",
                method="retreat",
            )
        note = f"Withdrew from {result.title} back to the trail."
        staged = ArcSliceSnapshot(
            arc="western_wilds",
            slice=snapshot.slice,
            snapshot_json=snapshot.snapshot_json,
            messages=[note],
        )
        return ArcSettlementOutcome(
            arc="western_wilds",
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
                arc="western_wilds",
                method="accept_defeat",
            )
        if not all_players_downed:
            raise ArcTransitionRejectedError(
                "accept_defeat_unavailable",
                code="accept_defeat_unavailable",
                arc="western_wilds",
                method="accept_defeat",
            )
        note = f"Conceded {result.title}. The party recovers safely to reconsider their approach."
        staged = ArcSliceSnapshot(
            arc="western_wilds",
            slice=snapshot.slice,
            snapshot_json=snapshot.snapshot_json,
            messages=[note],
        )
        return ArcSettlementOutcome(
            arc="western_wilds",
            outcome_kind="concede",
            staged_snapshot=staged,
            resource_delta=ArcResourceDelta(recover_all_downed_to_1hp=True),
            messages=[note],
        )


def build_western_wilds_adapter() -> WesternWildsArcAdapter:
    return WesternWildsArcAdapter()
