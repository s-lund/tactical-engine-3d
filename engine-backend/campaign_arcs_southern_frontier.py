"""Campaign integration adapter for Blackmarsh — Southern Frontier & Swamp Monolith (L6–10).

Implements ``SouthernFrontierArcAdapter`` (factory ``build_southern_frontier_adapter()``)
conforming to ``campaign_arc_contract.RegionalArcAdapter`` with zero direct storage
commits and zero imports from ``campaign_arcs``.

Covers all 6 hexes from Robert S. Conley's *Blackmarsh* (CC BY 4.0,
``Blackmarsh_Ver_11.rtf.txt``) across two slices delivered together:
- Slice 1 — Grand Kingdom Frontier & Grey Sea Smugglers (L6→L8, 80,000 party XP):
  ``1518`` Norbury Castle & Sir Dennis Langre (suspecting Jorvik's Lord Maracan),
  ``1217`` Westwall Hill Giant Steading, ``1306`` Smuggler Fishing Isles.
- Slice 2 — Black Marshes, Shelleater Coast & Full-Moon Monolith (L8→L10, 120,000 party XP;
  200,000 total):
  ``1014`` Chimera Nesting Island, ``1609`` Shelleater Kobold Clans,
  ``1709`` Full-Moon Weretiger Monolith (reusing the 28-day Lunar Calendar + linking to
  ``1309`` The Mountain That Fell stone + revealing all-race weretiger rites).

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
from adventure.southern_frontier_operations import (
    LOCATIONS_HEX,
    LOCATIONS_NAME,
    SOUTHERN_FRONTIER_K3_CLOCKS,
    SOUTHERN_FRONTIER_KNOWLEDGE,
    SOUTHERN_FRONTIER_LARGE_FORCES,
    SOUTHERN_FRONTIER_SUPPLY_CATALOG,
    TRAVEL_MATRIX,
    SouthernFrontierSession,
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
    ArcSouthernFrontierPrepConfig,
    ArcTransitionRejectedError,
    ArcUnknownCommandError,
    StrictStr,
    ValidatedArcCommand,
    reject_destructive_params,
    validate_typed_params,
)
from models import Unit, Vec3
from srd.creatures_dragon_mountain import DragonMountainBlock, apply_dragon_mountain_block
from srd.creatures_southern_frontier import (
    SOUTHERN_FRONTIER_SPRITE_KINDS,
    SouthernFrontierBlock,
    apply_southern_frontier_block,
    resolve_southern_frontier_creature,
)
from srd.creatures_western_wilds import WesternWildsBlock, apply_western_wilds_block

SOUTHERN_FRONTIER_MAP_URL = "/assets/scenes/blackmarsh_southern_frontier/southern_frontier_map-v1.png"
SOUTHERN_FRONTIER_SLICE2_MAP_URL = "/assets/scenes/blackmarsh_southern_frontier/weretiger_monolith_fullmoon_1709-v1.png"

SOUTHERN_FRONTIER_SCENES: dict[str, str] = {
    "loc.bmsf.norbury_castle_1518": "/assets/scenes/blackmarsh_southern_frontier/norbury_castle_1518-v1.png",
    "loc.bmsf.hill_giant_steading_1217": "/assets/scenes/blackmarsh_southern_frontier/hill_giant_steading_1217-v1.png",
    "loc.bmsf.smuggler_isles_1306": "/assets/scenes/blackmarsh_southern_frontier/smuggler_isles_1306-v1.png",
    "loc.bmsf.chimera_island_1014": "/assets/scenes/blackmarsh_southern_frontier/chimera_island_1014-v1.png",
    "loc.bmsf.shelleater_clans_1609": "/assets/scenes/blackmarsh_southern_frontier/shelleater_clans_1609-v1.png",
    "loc.bmsf.weretiger_monolith_1709": "/assets/scenes/blackmarsh_southern_frontier/weretiger_monolith_1709-v1.png",
    "loc.bmsf.weretiger_monolith_1709:full_moon": "/assets/scenes/blackmarsh_southern_frontier/weretiger_monolith_fullmoon_1709-v1.png",
}

SOUTHERN_FRONTIER_LOCATION_TEXT: dict[str, tuple[str, str]] = {
    "loc.bmsf.norbury_castle_1518": ("blackmarsh_southern_frontier_slice1", "bmsf1.loc.norbury_castle_1518"),
    "loc.bmsf.hill_giant_steading_1217": ("blackmarsh_southern_frontier_slice1", "bmsf1.loc.hill_giant_steading_1217"),
    "loc.bmsf.smuggler_isles_1306": ("blackmarsh_southern_frontier_slice1", "bmsf1.loc.smuggler_isles_1306"),
    "loc.bmsf.chimera_island_1014": ("blackmarsh_southern_frontier_slice2", "bmsf2.loc.chimera_island_1014"),
    "loc.bmsf.shelleater_clans_1609": ("blackmarsh_southern_frontier_slice2", "bmsf2.loc.shelleater_clans_1609"),
    "loc.bmsf.weretiger_monolith_1709": ("blackmarsh_southern_frontier_slice2", "bmsf2.loc.weretiger_monolith_1709"),
}

SOUTHERN_FRONTIER_PORTRAITS: dict[str, tuple[str, str, str]] = {
    "sir_dennis_langre": (
        "Sir Dennis Langre",
        "Commander of Norbury Castle",
        "/assets/sprites/portraits/sir_dennis_langre/sir_dennis_langre_portrait.png",
    ),
    "hill_giant": (
        "Westwall Hill Giant",
        "Steading Gate-Sentry",
        "/assets/sprites/portraits/hill_giant/hill_giant_portrait.png",
    ),
    "smuggler_captain": (
        "Captain Halvar Reed",
        "Smuggler Fishing Isles",
        "/assets/sprites/portraits/smuggler_captain/smuggler_captain_portrait.png",
    ),
    "chimera": (
        "Black Marsh Chimera",
        "Nesting Island Alpha",
        "/assets/sprites/portraits/chimera/chimera_portrait.png",
    ),
    "shelleater_chief": (
        "Chief Skrak Oysterfang",
        "Shelleater Kobold Clans",
        "/assets/sprites/portraits/shelleater_chief/shelleater_chief_portrait.png",
    ),
    "weretiger": (
        "Weretiger Hunter",
        "Tave Marshes Hybrid",
        "/assets/sprites/portraits/weretiger/weretiger_portrait.png",
    ),
    "tave_ritekeeper": (
        "Tave Rite-Keeper",
        "Full-Moon Monolith Witness",
        "/assets/sprites/portraits/tave_ritekeeper/tave_ritekeeper_portrait.png",
    ),
}

ENCOUNTER_SPECS: dict[str, dict[str, Any]] = {
    "encounter.bmsf.1217_hill_giants": {
        "title": "Westwall Hill Giant Gate Vanguard",
        "location": "loc.bmsf.hill_giant_steading_1217",
        "enemies": [
            ("bmsf_hill_giant_1", "Westwall Hill Giant", "southern_frontier:hill_giant"),
            ("bmsf_hill_giant_2", "Hill Giant Raider", "southern_frontier:hill_giant"),
        ],
    },
    "encounter.bmsf.1306_smuggler_cove": {
        "title": "Captain Halvar Reed & Contraband Cove Crew",
        "location": "loc.bmsf.smuggler_isles_1306",
        "enemies": [
            ("bmsf_smuggler_cap", "Captain Halvar Reed", "southern_frontier:sf_pirate_captain"),
            ("bmsf_smuggler_mate", "Smuggler First Mate", "southern_frontier:sf_bandit_captain"),
            ("bmsf_smuggler_1", "Cove Cutthroat", "southern_frontier:sf_pirate"),
            ("bmsf_smuggler_2", "Cove Cutthroat", "southern_frontier:sf_pirate"),
        ],
    },
    "encounter.bmsf.1014_chimera_pair": {
        "title": "Black Marsh Nesting Chimera Pair",
        "location": "loc.bmsf.chimera_island_1014",
        "enemies": [
            ("bmsf_chimera_1", "Crag Chimera Alpha", "southern_frontier:chimera"),
            ("bmsf_chimera_2", "Nesting Chimera", "southern_frontier:chimera"),
        ],
    },
    "encounter.bmsf.1609_shelleater_ambush": {
        "title": "Shelleater Six-Clan Causeway Ambush",
        "location": "loc.bmsf.shelleater_clans_1609",
        "enemies": [
            ("bmsf_shelleater_chief", "Chief Skrak Oysterfang", "southern_frontier:shelleater_chief"),
            ("bmsf_trapmaster_1", "Shelleater Trap-Master", "southern_frontier:shelleater_trapmaster"),
            ("bmsf_trapmaster_2", "Shelleater Trap-Master", "southern_frontier:shelleater_trapmaster"),
            ("bmsf_kobold_1", "Shelleater Skirmisher", "southern_frontier:kobold_warrior"),
            ("bmsf_kobold_2", "Shelleater Skirmisher", "southern_frontier:kobold_warrior"),
            ("bmsf_kobold_3", "Shelleater Skirmisher", "southern_frontier:kobold_warrior"),
        ],
    },
    "encounter.bmsf.1709_weretiger_monolith": {
        "title": "Full-Moon Weretiger Monolith Rite-Keepers",
        "location": "loc.bmsf.weretiger_monolith_1709",
        "enemies": [
            ("bmsf_wt_elder", "Weretiger Rite-Elder", "southern_frontier:weretiger_rite_elder"),
            ("bmsf_wt_1", "Tave Marsh Weretiger", "southern_frontier:weretiger"),
            ("bmsf_wt_2", "Tave Marsh Weretiger", "southern_frontier:weretiger"),
        ],
    },
}

VALID_SOUTHERN_FRONTIER_SLICES: frozenset[str] = frozenset({"slice1", "slice2"})
SOUTHERN_FRONTIER_SLICE1_METHODS: frozenset[str] = frozenset(
    {
        "travel_to",
        "rest",
        "brief_sir_dennis_1518",
        "audit_maracan_dispatches_1518",
        "buy_norbury_supply",
        "arm_tactical_prep",
        "seal_slice1_charter_1518",
        "scout_giant_steading_1217",
        "stampede_giant_steading_1217",
        "survey_smuggler_isles_1306",
        "broker_smuggler_charter_1306",
        "start_tactical_combat",
    }
)
SOUTHERN_FRONTIER_SLICE2_ONLY_METHODS: frozenset[str] = frozenset(
    {
        "debrief_southern_frontier_1518",
        "observe_chimera_island_1014",
        "smoke_salvage_chimera_1014",
        "scout_shelleater_clans_1609",
        "arbitrate_shelleater_clans_1609",
        "examine_monolith_stone_1709",
        "wait_for_full_moon_1709",
        "watch_full_moon_rites_1709",
        "parley_monolith_accord_1709",
    }
)
SOUTHERN_FRONTIER_ALLOWED_METHODS: frozenset[str] = (
    SOUTHERN_FRONTIER_SLICE1_METHODS | SOUTHERN_FRONTIER_SLICE2_ONLY_METHODS
)


class _StrictParams(BaseModel):
    model_config = ConfigDict(extra="forbid")


class _EmptyParams(_StrictParams):
    pass


class _EntryParams(_StrictParams):
    slice: Literal["slice1", "slice2"] | None = None


class _TravelParams(_StrictParams):
    destination: StrictStr = Field(min_length=1)


class _RestParams(_StrictParams):
    kind: Literal["short", "long"] = "long"


class _ItemParams(_StrictParams):
    item_id: StrictStr = Field(min_length=1)


class _SmugglerStanceParams(_StrictParams):
    stance: Literal["channel_truce", "excise_report"] = "channel_truce"


class _CombatParams(_StrictParams):
    encounter_id: StrictStr = Field(min_length=1)


_COMMAND_SCHEMAS: dict[str, type[BaseModel]] = {
    "travel_to": _TravelParams,
    "rest": _RestParams,
    "brief_sir_dennis_1518": _EmptyParams,
    "audit_maracan_dispatches_1518": _EmptyParams,
    "buy_norbury_supply": _ItemParams,
    "arm_tactical_prep": _ItemParams,
    "seal_slice1_charter_1518": _EmptyParams,
    "debrief_southern_frontier_1518": _EmptyParams,
    "scout_giant_steading_1217": _EmptyParams,
    "stampede_giant_steading_1217": _EmptyParams,
    "survey_smuggler_isles_1306": _EmptyParams,
    "broker_smuggler_charter_1306": _SmugglerStanceParams,
    "observe_chimera_island_1014": _EmptyParams,
    "smoke_salvage_chimera_1014": _EmptyParams,
    "scout_shelleater_clans_1609": _EmptyParams,
    "arbitrate_shelleater_clans_1609": _EmptyParams,
    "examine_monolith_stone_1709": _EmptyParams,
    "wait_for_full_moon_1709": _EmptyParams,
    "watch_full_moon_rites_1709": _EmptyParams,
    "parley_monolith_accord_1709": _EmptyParams,
    "start_tactical_combat": _CombatParams,
}


# ---------------------------------------------------------------------------
# Helpers & Enemy Spawning
# ---------------------------------------------------------------------------


def spawn_southern_frontier_unit(actor_id: str, name: str, creature_id: str, x: int, y: int) -> Unit:
    """Spawn a live 3D tactical Unit for any Southern Frontier creature (verbatim SRD 5.2 / X1)."""
    block = resolve_southern_frontier_creature(creature_id)
    kind = SOUTHERN_FRONTIER_SPRITE_KINDS[creature_id]
    unit = Unit(
        id=actor_id,
        name=name,
        kind=kind,  # type: ignore[arg-type]
        controller="ai",
        position=Vec3(x=x, y=y, z=0),
        facing="S",
    )
    if isinstance(block, SouthernFrontierBlock):
        apply_southern_frontier_block(unit, block)
    elif isinstance(block, DragonMountainBlock):
        apply_dragon_mountain_block(unit, block)
    elif isinstance(block, WesternWildsBlock):
        apply_western_wilds_block(unit, block)
    return unit


def dump_southern_frontier_session(sess: SouthernFrontierSession) -> str:
    return json.dumps(sess.state.model_dump(mode="python"), sort_keys=True)


def current_description(sess: SouthernFrontierSession) -> str:
    loc = sess.state.location_id
    if loc == "loc.bmsf.weretiger_monolith_1709" and sess.lunar().is_full_moon:
        cat = load_catalog("blackmarsh_southern_frontier_slice2", approved=True)
        by_id = {asset.id: asset.text for asset in cat.assets}
        return by_id["bmsf2.loc.weretiger_monolith_fullmoon_1709"]
    cat_id, text_id = SOUTHERN_FRONTIER_LOCATION_TEXT.get(
        loc, ("blackmarsh_southern_frontier_slice1", "bmsf1.loc.norbury_castle_1518")
    )
    cat = load_catalog(cat_id, approved=True)
    by_id = {asset.id: asset.text for asset in cat.assets}
    return by_id[text_id]


def current_scene_url(sess: SouthernFrontierSession) -> str:
    loc = sess.state.location_id
    if loc == "loc.bmsf.weretiger_monolith_1709" and sess.lunar().is_full_moon:
        return SOUTHERN_FRONTIER_SCENES["loc.bmsf.weretiger_monolith_1709:full_moon"]
    return SOUTHERN_FRONTIER_SCENES.get(loc, SOUTHERN_FRONTIER_MAP_URL)


def _portraits_for_location(sess: SouthernFrontierSession) -> list[dict[str, str]]:
    st = sess.state
    loc = st.location_id
    keys: list[str]
    # A foe who is dead, beaten or driven off is no longer there to be seen.
    if loc == "loc.bmsf.norbury_castle_1518":
        keys = ["sir_dennis_langre"]
    elif loc == "loc.bmsf.hill_giant_steading_1217":
        keys = ["hill_giant"] if st.giants_1217_outcome == "unresolved" else []
    elif loc == "loc.bmsf.smuggler_isles_1306":
        keys = ["smuggler_captain"] if st.smugglers_1306_outcome != "cove_raided" else []
    elif loc == "loc.bmsf.chimera_island_1014":
        keys = ["chimera"] if st.chimera_1014_outcome != "chimerae_slain" else []
    elif loc == "loc.bmsf.shelleater_clans_1609":
        keys = ["shelleater_chief"] if st.shelleater_1609_outcome != "ambush_broken" else []
    elif loc == "loc.bmsf.weretiger_monolith_1709":
        if st.monolith_1709_outcome == "weretigers_defeated":
            keys = []
        else:
            keys = ["tave_ritekeeper", "weretiger"] if sess.lunar().is_full_moon else ["weretiger"]
    else:
        keys = ["sir_dennis_langre"]
    out: list[dict[str, str]] = []
    for k in keys:
        name, role, url = SOUTHERN_FRONTIER_PORTRAITS[k]
        out.append({"id": k, "name": name, "role": role, "url": url})
    return out


def _sync_ledgers_into_sf(res: ArcSharedResources, sess: SouthernFrontierSession) -> None:
    """Pull authoritative campaign gold, rounds, and shared K1/K3 state into the SF session."""
    sess.state.party_gp = max(0, int(res.party_gp))
    sess.state.elapsed_rounds = max(0, int(res.elapsed_rounds))
    for fid, standing in res.k1_factions.standings.items():
        if fid in sess.state.k1_factions.standings:
            sess.state.k1_factions.standings[fid] = standing.model_copy(deep=True)
    # Copy any cross-arc verified facts (e.g., 1316 Maracan propaganda, 1309 Mountain That Fell!)
    for kid, entry in res.k1_factions.knowledge.items():
        if kid in sess.state.k1_factions.knowledge or kid in (
            "fact.bm.1316.maracan_propaganda",
            "fact.bmdm.1309_mountain_viz_and_ward",
        ):
            known = sess.state.k1_factions.knowledge.get(kid)
            # The campaign ledger starts every entry as unheard. That is no news, and it must
            # not wipe what this arc's session already knows.
            if known is None or entry.status != "unheard":
                sess.state.k1_factions.knowledge[kid] = entry.model_copy(deep=True)
    for ev in res.k1_factions.applied_events:
        if ev not in sess.state.k1_factions.applied_events:
            sess.state.k1_factions.applied_events.append(ev)
    for cid in SOUTHERN_FRONTIER_K3_CLOCKS:
        if cid in res.k3_travel.clocks:
            sess.state.k3_travel.clocks[cid] = res.k3_travel.clocks[cid].model_copy(deep=True)
    for fid in SOUTHERN_FRONTIER_LARGE_FORCES:
        if fid in res.k3_travel.large_forces:
            sess.state.k3_travel.large_forces[fid] = res.k3_travel.large_forces[fid].model_copy(deep=True)


def _merged_southern_frontier_ledgers(
    res: ArcSharedResources,
    sess: SouthernFrontierSession,
) -> tuple[FactionLedgerState, TravelLedgerState]:
    """Merge Southern Frontier K1/K3 updates back onto the full campaign ledgers."""
    k1 = res.k1_factions.model_copy(deep=True)
    if not k1.standings:
        k1 = initialize_faction_ledger(
            BLACKMARSH_FACTIONS,
            BLACKMARSH_ALL_KNOWLEDGE,
            initially_known_factions={"faction.bm.grand_kingdom", "faction.bm.rangers"},
        )
    for fid, standing in sess.state.k1_factions.standings.items():
        if fid in BLACKMARSH_ALL_FACTIONS:
            k1.standings[fid] = standing.model_copy(deep=True)
    for kid in SOUTHERN_FRONTIER_KNOWLEDGE:
        if kid in sess.state.k1_factions.knowledge:
            k1.knowledge[kid] = sess.state.k1_factions.knowledge[kid].model_copy(deep=True)
        elif kid not in k1.knowledge:
            k1.knowledge[kid] = KnowledgeEntry(knowledge_id=kid, status="unheard")
    for ev in sess.state.k1_factions.applied_events:
        if ev not in k1.applied_events:
            k1.applied_events.append(ev)

    k3 = res.k3_travel.model_copy(deep=True)
    if not k3.clocks:
        k3 = initialize_travel_ledger(
            clocks=BLACKMARSH_ALL_CLOCKS,
            signals=BLACKMARSH_BORDERS_SIGNALS,
            large_forces=BLACKMARSH_ALL_LARGE_FORCES,
            initial_rations_days=sess.state.rations_days,
            initial_water_days=sess.state.rations_days,
        )
    for cid, cstate in sess.state.k3_travel.clocks.items():
        if cid in SOUTHERN_FRONTIER_K3_CLOCKS:
            k3.clocks[cid] = cstate.model_copy(deep=True)
    for fid, fstate in sess.state.k3_travel.large_forces.items():
        if fid in SOUTHERN_FRONTIER_LARGE_FORCES:
            k3.large_forces[fid] = fstate.model_copy(deep=True)
    k3.supplies.rations_days = int(sess.state.rations_days)
    return k1, k3


def _load_sf_from_resources(
    snapshot: ArcSliceSnapshot,
    res: ArcSharedResources,
) -> SouthernFrontierSession | None:
    if not snapshot.snapshot_json:
        return None
    try:
        sess = SouthernFrontierSession.from_snapshot_json(snapshot.snapshot_json)
    except Exception as exc:
        raise ArcCorruptStateError(
            f"corrupt_southern_frontier_snapshot:{exc}",
            code="corrupt_southern_frontier_snapshot",
            arc="southern_frontier",
        ) from exc
    _sync_ledgers_into_sf(res, sess)
    return sess


def _create_fresh_sf_from_resources(
    res: ArcSharedResources,
    target_slice: ArcSlice,
) -> SouthernFrontierSession:
    if target_slice == "slice2":
        sess = SouthernFrontierSession.new_slice2(
            party_gp=res.party_gp,
            elapsed_rounds=res.elapsed_rounds,
        )
    else:
        sess = SouthernFrontierSession.new_slice1(
            party_gp=res.party_gp,
            elapsed_rounds=res.elapsed_rounds,
        )
    _sync_ledgers_into_sf(res, sess)
    return sess


def settle_southern_frontier_victory(sess: SouthernFrontierSession, encounter_id: str) -> str:
    if encounter_id == "encounter.bmsf.1217_hill_giants":
        return sess.record_giant_steading_victory_1217()
    if encounter_id == "encounter.bmsf.1306_smuggler_cove":
        return sess.record_smuggler_raid_victory_1306()
    if encounter_id == "encounter.bmsf.1014_chimera_pair":
        return sess.record_chimera_victory_1014()
    if encounter_id == "encounter.bmsf.1609_shelleater_ambush":
        return sess.record_shelleater_victory_1609()
    if encounter_id == "encounter.bmsf.1709_weretiger_monolith":
        return sess.record_weretiger_victory_1709()
    return f"Resolved tactical clash ({encounter_id})."


# ---------------------------------------------------------------------------
# View Projection (Actions, Routes, Lunar Banner, K1/K3 Dossiers)
# ---------------------------------------------------------------------------


def _btn(
    aid: str,
    label: str,
    method: str,
    *,
    params: dict[str, Any] | None = None,
    detail: str | None = None,
    enabled: bool = True,
    reason: str | None = None,
    category: str = "action",
    variant: Literal["default", "combat", "travel", "primary", "warning"] = "default",
) -> dict[str, Any]:
    return {
        "id": aid,
        "label": label,
        "detail": detail,
        "arc": "southern_frontier",
        "method": method,
        "params": params or {},
        "enabled": enabled,
        "reason": reason,
        "category": category,
        "variant": variant,
    }


def _build_actions_and_routes(sess: SouthernFrontierSession) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    st = sess.state
    loc = st.location_id
    lunar = sess.lunar()
    actions: list[dict[str, Any]] = []
    routes: list[dict[str, Any]] = []

    # 1. Tactical preparation buttons (available anywhere when item in stock)
    for item_id, armed, label, detail in (
        (
            "fire_ward_oil",
            st.fire_ward_armed,
            "Arm Norbury Fire-Ward Oil",
            "Grants Fire Resistance in the next battle (counters Chimera Fire Breath).",
        ),
        (
            "silvered_moon_oil",
            st.silver_edge_armed,
            "Arm Silvered Moon-Oil Coating",
            "Grants +1 weapon attack & damage in the next battle (ideal against Tave Weretigers).",
        ),
        (
            "giant_bane_caltrops",
            st.giant_bane_armed,
            "Arm Norbury Giant-Bane Kit",
            "Grants +1 AC and Advantage vs Poisoned in the next battle (Westwall Hill Giants).",
        ),
        (
            "marsh_wader_stakes",
            st.bog_waders_armed,
            "Arm Shelleater Bog-Wader Stakes",
            "Bog, snares and shell-pits on the ground do not slow the party in the next battle (Shelleater causeway).",
        ),
    ):
        qty = int(st.supply_stock.get(item_id, 0))
        if qty > 0 and not armed:
            actions.append(
                _btn(
                    f"sf:prep:{item_id}",
                    f"{label} ({qty} left)",
                    "arm_tactical_prep",
                    params={"item_id": item_id},
                    detail=detail,
                    category="prep",
                    variant="primary",
                )
            )

    # 2. Location-specific actions
    if loc == "loc.bmsf.norbury_castle_1518":
        if not st.dennis_briefed:
            actions.append(
                _btn(
                    "sf:1518:brief",
                    "Meet Sir Dennis Langre in the War-Room",
                    "brief_sir_dennis_1518",
                    detail="Receive Norbury Castle's frontier briefing on Jorvik's Lord Maracan, Westwall hill giants, and Muncaester smugglers.",
                    variant="primary",
                )
            )
        if not st.maracan_dispatches_audited:
            actions.append(
                _btn(
                    "sf:1518:audit_maracan",
                    "Audit Lord Maracan's Jorvik Dispatches",
                    "audit_maracan_dispatches_1518",
                    detail="Cross-check Jorvik's frontier charts & uncover Maracan's ulterior anti-Ranger agenda (+16,000 XP).",
                    variant="primary",
                )
            )
        if not st.slice1_charter_sealed:
            ready = sess.slice1_resolved_count() >= 2
            actions.append(
                _btn(
                    "sf:1518:seal_charter",
                    "Seal Deep-Marsh Survey Charter",
                    "seal_slice1_charter_1518",
                    detail="Opens deep-marsh routes to Chimera Nesting Island, Shelleater Kobold Clans & the Weretiger Monolith (+20,000 XP, +250 gp).",
                    enabled=ready,
                    reason=None if ready else f"Resolve at least 2 Norbury frontier tasks first ({sess.slice1_resolved_count()}/2).",
                    variant="primary",
                )
            )
        if st.slice2_unlocked and not st.arc_debriefed:
            ready2 = sess.slice2_resolved_count() >= 2
            actions.append(
                _btn(
                    "sf:1518:debrief",
                    "Seal Southern Frontier & Swamp Monolith Chronicle",
                    "debrief_southern_frontier_1518",
                    detail="File the complete Grand Kingdom frontier & lunar monolith dossier with Sir Dennis Langre (+14,000 XP, +400 gp).",
                    enabled=ready2,
                    reason=None if ready2 else f"Resolve at least 2 deep-marsh sites first ({sess.slice2_resolved_count()}/2).",
                    variant="primary",
                )
            )
        # Norbury Quartermaster Supplies
        for item_id, meta in SOUTHERN_FRONTIER_SUPPLY_CATALOG.items():
            price = sess.supply_price(item_id)
            can_pay = st.party_gp >= price
            actions.append(
                _btn(
                    f"sf:buy:{item_id}",
                    f"Buy {meta['label']} ({price} gp)",
                    "buy_norbury_supply",
                    params={"item_id": item_id},
                    detail=str(meta["summary"]),
                    enabled=can_pay,
                    reason=None if can_pay else f"Requires {price} gp (have {st.party_gp} gp).",
                    category="supply",
                )
            )

    elif loc == "loc.bmsf.hill_giant_steading_1217":
        if not st.giants_1217_scouted:
            actions.append(
                _btn(
                    "sf:1217:scout",
                    "Scout the Westwall Timber Steading",
                    "scout_giant_steading_1217",
                    detail="Tally the 8 hill giants, raided Jorvik/Norbury cattle pens, and Tree Club / Trash Lob hazards.",
                    variant="primary",
                )
            )
        if st.giants_1217_outcome == "unresolved":
            actions.append(
                _btn(
                    "sf:1217:stampede",
                    "Stampede Raided Livestock & Collapse Causeway (Noncombat)",
                    "stampede_giant_steading_1217",
                    detail="Drive the 8-giant clan back into the high Westwall without direct slaughter (+22,000 XP, +350 gp).",
                    variant="primary",
                )
            )
            actions.append(
                _btn(
                    "sf:1217:fight",
                    "Assault the Hill Giant Gate Vanguard (2× Huge Giants)",
                    "start_tactical_combat",
                    params={"encounter_id": "encounter.bmsf.1217_hill_giants"},
                    detail="Tactical battle vs. 2× Huge Hill Giants (Tree Club Prone & Trash Lob Poisoned; +22,000 XP, +450 gp).",
                    variant="combat",
                )
            )

    elif loc == "loc.bmsf.smuggler_isles_1306":
        if not st.smugglers_1306_surveyed:
            actions.append(
                _btn(
                    "sf:1306:survey",
                    "Survey the Five Fishing & Smuggler Coves",
                    "survey_smuggler_isles_1306",
                    detail="Chart covert lantern beacons and Muncaester tax-evasion channels.",
                    variant="primary",
                )
            )
        if st.smugglers_1306_outcome == "unresolved":
            actions.append(
                _btn(
                    "sf:1306:truce",
                    "Strike a Free-Channel Truce with Captain Reed",
                    "broker_smuggler_charter_1306",
                    params={"stance": "channel_truce"},
                    detail="Gain coastal Tide Chart (waives boat charters!), 1 Silvered Moon-Oil & +300 gp (+22,000 XP).",
                    variant="primary",
                )
            )
            actions.append(
                _btn(
                    "sf:1306:excise",
                    "Turn Smuggler Ledgers Over to Duke Caedwine's Excise",
                    "broker_smuggler_charter_1306",
                    params={"stance": "excise_report"},
                    detail="Boost Ostrobard (+12) & Grand Kingdom (+8) standing (+22,000 XP, +350 gp).",
                )
            )
            actions.append(
                _btn(
                    "sf:1306:raid",
                    "Raid the Hidden Contraband Cove (Combat)",
                    "start_tactical_combat",
                    params={"encounter_id": "encounter.bmsf.1306_smuggler_cove"},
                    detail="Tactical battle vs. Pirate Captain, Bandit Captain & 2× Pirates (+22,000 XP, +400 gp & Tide Chart).",
                    variant="combat",
                )
            )

    elif loc == "loc.bmsf.chimera_island_1014":
        if not st.chimera_1014_observed:
            actions.append(
                _btn(
                    "sf:1014:observe",
                    "Observe the Black Marsh Chimera Rookery",
                    "observe_chimera_island_1014",
                    detail="Track aerial Fire Breath patterns & windward peat-smoke angles across the crag nests.",
                    variant="primary",
                )
            )
        if st.chimera_1014_outcome == "unresolved":
            actions.append(
                _btn(
                    "sf:1014:smoke",
                    "Peat-Smoke Distraction & Surveyor Hoard Salvage (Noncombat)",
                    "smoke_salvage_chimera_1014",
                    detail="Mask your scent upwind to rescue the lost Grand Kingdom surveyor cache (+38,000 XP, +500 gp).",
                    variant="primary",
                )
            )
            actions.append(
                _btn(
                    "sf:1014:fight",
                    "Engage the Nesting Chimera Pair (2× Winged Beasts)",
                    "start_tactical_combat",
                    params={"encounter_id": "encounter.bmsf.1014_chimera_pair"},
                    detail="Aerial battle vs. 2× Chimerae (15-ft Cone 7d8 Fire Breath & Ram Prone — Fire-Ward Oil advised; +38,000 XP, +600 gp).",
                    variant="combat",
                )
            )

    elif loc == "loc.bmsf.shelleater_clans_1609":
        if not st.shelleater_1609_scouted:
            actions.append(
                _btn(
                    "sf:1609:scout",
                    "Scout the Six Feuding Shelleater Clan Causeways",
                    "scout_shelleater_clans_1609",
                    detail="Map the 6 feuding coastal banners (325 kobolds strong) and bog-snare plank trails.",
                    variant="primary",
                )
            )
        if st.shelleater_1609_outcome == "unresolved":
            actions.append(
                _btn(
                    "sf:1609:arbitrate",
                    "Exploit Six-Clan Rivalry for Safe Tave Passage (Noncombat)",
                    "arbitrate_shelleater_clans_1609",
                    detail="Arbitrate Clan Oysterfang's shell-bank dispute to avoid a 325-kobold coalition (+34,000 XP, +300 gp).",
                    variant="primary",
                )
            )
            actions.append(
                _btn(
                    "sf:1609:fight",
                    "Break Through the Shelleater Ambush Line (6 Foes)",
                    "start_tactical_combat",
                    params={"encounter_id": "encounter.bmsf.1609_shelleater_ambush"},
                    detail="Tactical battle vs. Chief Skrak Oysterfang, 2× Trap-Masters & 3× Kobold Warriors (+34,000 XP, +300 gp).",
                    variant="combat",
                )
            )

    elif loc == "loc.bmsf.weretiger_monolith_1709":
        if not st.monolith_1709_stone_studied:
            actions.append(
                _btn(
                    "sf:1709:study_stone",
                    "Inspect the Black Monolith Stone",
                    "examine_monolith_stone_1709",
                    detail="Assay the obsidian-flecked rock and compare it to The Mountain That Fell (+8,000 XP).",
                    variant="primary",
                )
            )
        if not lunar.is_full_moon:
            actions.append(
                _btn(
                    "sf:1709:wait_moon",
                    f"Camp in Tave Estuaries Until Full Moon ({lunar.days_until_full_moon}d)",
                    "wait_for_full_moon_1709",
                    detail=f"Current 28-day Lunar Phase: {lunar.phase_label} ({lunar.illumination_pct}%). Advances committed campaign rounds & active clocks.",
                    category="lunar",
                    variant="primary",
                )
            )
        else:
            if not st.monolith_1709_rites_watched:
                actions.append(
                    _btn(
                        "sf:1709:watch_rites",
                        "Watch the Full-Moon Weretiger Rites from Cover",
                        "watch_full_moon_rites_1709",
                        detail="Observe the moonlit gathering silently to discover who stands among the weretigers (+8,000 XP).",
                        category="lunar",
                        variant="primary",
                    )
                )
            if st.monolith_1709_outcome == "unresolved":
                actions.append(
                    _btn(
                        "sf:1709:accord",
                        "Parley Under the Full Moon (Monolith Lore Accord)",
                        "parley_monolith_accord_1709",
                        detail="Approach bare-handed to broker peace with the mixed-race Rite-Keepers (+18,000 XP & +3 Stone Viz).",
                        enabled=st.monolith_1709_rites_watched,
                        reason=None if st.monolith_1709_rites_watched else "Watch the Full-Moon rites first to learn the gathering's true nature.",
                        category="lunar",
                        variant="primary",
                    )
                )
                actions.append(
                    _btn(
                        "sf:1709:fight",
                        "Challenge the Full-Moon Weretiger Rite-Keepers (Combat)",
                        "start_tactical_combat",
                        params={"encounter_id": "encounter.bmsf.1709_weretiger_monolith"},
                        detail="Tactical battle vs. Weretiger Rite-Elder & 2× Hybrid Weretigers (Prowl & Bite Curse; +18,000 XP & +3 Viz).",
                        variant="combat",
                    )
                )

    # 3. Travel routes from current location
    for (orig, dest), (rounds, charter_gp, hexes) in sorted(TRAVEL_MATRIX.items()):
        if orig != loc:
            continue
        if dest in {"loc.bmsf.chimera_island_1014", "loc.bmsf.shelleater_clans_1609", "loc.bmsf.weretiger_monolith_1709"} and not st.slice2_unlocked:
            continue
        eff_fee = 0 if st.smuggler_tide_chart_owned else charter_gp
        hours = max(1, rounds // ROUNDS_PER_HOUR)
        fee_label = f", {eff_fee} gp charter" if eff_fee > 0 else (" (Tide Chart free)" if charter_gp > 0 else "")
        can_pay = st.party_gp >= eff_fee
        hex_label = "1 hex" if hexes == 1 else f"{hexes} hexes"
        routes.append(
            _btn(
                f"sf:travel:{dest}",
                f"Travel to {LOCATIONS_NAME[dest]}",
                "travel_to",
                params={"destination": dest},
                detail=f"{hours} hr ({hex_label}){fee_label}",
                enabled=can_pay,
                reason=None if can_pay else f"Requires {eff_fee} gp boat charter.",
                category="travel",
                variant="travel",
            )
        )

    # 4. Rest controls
    actions.append(
        _btn(
            "sf:rest:short",
            "Short Rest (1 hr)",
            "rest",
            params={"kind": "short"},
            detail="Recover Short Rest class resources (1 hour committed campaign time).",
            category="rest",
        )
    )
    fortified = loc == "loc.bmsf.norbury_castle_1518"
    actions.append(
        _btn(
            "sf:rest:long",
            "Fortified Long Rest at Norbury (8 hr)" if fortified else "Camp Overnight (Long Rest, 8 hr)",
            "rest",
            params={"kind": "long"},
            detail="Safe recovery behind Norbury Castle's stone walls." if fortified else "Wilderness Long Rest (consumes 1 day rations).",
            category="rest",
        )
    )
    return actions, routes


def _build_southern_frontier_view_dict(
    res: ArcSharedResources,
    sess: SouthernFrontierSession,
    messages: list[str],
) -> dict[str, Any]:
    st = sess.state
    lunar = sess.lunar()
    actions, routes = _build_actions_and_routes(sess)

    factions: list[dict[str, Any]] = []
    for fid in (
        "faction.bm.grand_kingdom",
        "faction.bm.jorvik",
        "faction.bm.ostrobards",
        "faction.bm.rangers",
        "faction.bm.viz_club",
    ):
        fdef = BLACKMARSH_ALL_FACTIONS[fid]
        standing = st.k1_factions.standings.get(fid)
        rep = standing.reputation if standing is not None else fdef.initial_reputation
        tier = standing.tier if standing is not None else tier_for_reputation(rep)
        known = standing.known_to_party if standing is not None else True
        factions.append(
            {
                "faction_id": fid,
                "name": fdef.name,
                "leader": fdef.leader_name,
                "reputation": rep,
                "tier": tier,
                "price_multiplier": STANDING_PRICE_MULTIPLIERS[tier],
                "known": bool(known),
            }
        )

    knowledge: list[dict[str, Any]] = []
    for kid, decl in SOUTHERN_FRONTIER_KNOWLEDGE.items():
        entry = st.k1_factions.knowledge.get(kid)
        if entry is None or entry.status == "unheard":
            continue  # The party has not come across it, so its text would be a spoiler.
        knowledge.append(
            {
                "knowledge_id": kid,
                "status": entry.status,
                "canonical_truth": decl.canonical_truth,
                "summary": decl.summary,
                "evidence_note": entry.evidence_note,
            }
        )

    clocks: list[dict[str, Any]] = []
    for cid, cspec in SOUTHERN_FRONTIER_K3_CLOCKS.items():
        cstate = st.k3_travel.clocks.get(cid)
        clocks.append(
            {
                "clock_id": cid,
                "label": cspec.label,
                "status": cstate.status if cstate is not None else "dormant",
                "elapsed_rounds": int(cstate.elapsed_rounds) if cstate is not None else 0,
                "deadline_rounds": int(cspec.deadline_rounds),
                "stage": int(cstate.stage) if cstate is not None else 0,
                "max_stages": int(cstate.max_stages) if cstate is not None else len(cspec.stage_ids),
                "stages_fired": list(cstate.stages_fired) if cstate is not None else [],
            }
        )

    ending_text: str | None = None
    if st.arc_debriefed:
        cat2 = load_catalog("blackmarsh_southern_frontier_slice2", approved=True)
        ending_text = {a.id: a.text for a in cat2.assets}["bmsf2.ending.chronicle"]
    elif st.slice1_charter_sealed and st.location_id == "loc.bmsf.norbury_castle_1518":
        cat1 = load_catalog("blackmarsh_southern_frontier_slice1", approved=True)
        ending_text = {a.id: a.text for a in cat1.assets}["bmsf1.ending.charter"]

    title = (
        "Southern Frontier & Swamp Monolith"
        if st.slice2_unlocked
        else "Southern Frontier — Norbury Castle & Westwall"
    )
    return {
        "slice": "slice2" if st.slice2_unlocked else "slice1",
        "title": title,
        "location_id": st.location_id,
        "location_name": LOCATIONS_NAME[st.location_id],
        "hex_code": LOCATIONS_HEX[st.location_id],
        "description": current_description(sess),
        "scene_url": current_scene_url(sess),
        "map_url": SOUTHERN_FRONTIER_MAP_URL,
        "portraits": _portraits_for_location(sess),
        "party_xp": int(st.party_xp),
        "party_gp": int(st.party_gp),
        "elapsed_rounds": int(st.elapsed_rounds),
        "rations_days": int(st.rations_days),
        "campaign_day": int(lunar.campaign_day),
        "lunar_phase": lunar.phase_label,
        "lunar_illumination_pct": int(lunar.illumination_pct),
        "is_full_moon": bool(lunar.is_full_moon),
        "days_until_full_moon": int(lunar.days_until_full_moon),
        "viz_total": int(st.viz_ledger.total_viz),
        "supply_stock": {k: int(v) for k, v in sorted(st.supply_stock.items())},
        "fire_ward_armed": bool(st.fire_ward_armed),
        "silver_edge_armed": bool(st.silver_edge_armed),
        "giant_bane_armed": bool(st.giant_bane_armed),
        "bog_waders_armed": bool(st.bog_waders_armed),
        "smuggler_tide_chart_owned": bool(st.smuggler_tide_chart_owned),
        "maracan_dispatches_audited": bool(st.maracan_dispatches_audited),
        "mountain_1309_stone_linked": bool(st.monolith_1709_mountain_link_verified),
        "all_races_weretigers_witnessed": bool(st.monolith_1709_rites_watched),
        "site_status": sess.site_ledger(),
        "factions": factions,
        "knowledge": knowledge,
        "clocks": clocks,
        "travel_legs": routes,
        "actions": actions,
        "messages": list(messages),
        "ending_text": ending_text,
        "can_advance_slice2": not st.slice2_unlocked,
    }


# ---------------------------------------------------------------------------
# RegionalArcAdapter Implementation
# ---------------------------------------------------------------------------


class SouthernFrontierArcAdapter:
    """RegionalArcAdapter for Blackmarsh — Southern Frontier & Swamp Monolith (L6–10)."""

    descriptor = ArcAdapterDescriptor(
        arc="southern_frontier",
        supported_slices=("slice1", "slice2"),
        entry_methods=("enter_southern_frontier", "advance_southern_frontier_slice2"),
        slice2_advance_methods=("advance_southern_frontier_slice2",),
        combat_launch_method="start_tactical_combat",
        allowed_methods_by_slice={
            "slice1": SOUTHERN_FRONTIER_SLICE1_METHODS,
            "slice2": SOUTHERN_FRONTIER_ALLOWED_METHODS,
        },
    )

    def enter(
        self,
        snapshot: ArcSliceSnapshot,
        resources: ArcSharedResources,
        request: ArcEntryRequest,
    ) -> ArcEntryOutcome:
        reject_destructive_params(request.params, arc="southern_frontier", method=request.method)
        parsed = validate_typed_params(_EntryParams, request.params, arc="southern_frontier", method=request.method)
        req_slice: ArcSlice = (
            "slice2"
            if request.advance_slice2 or request.method == "advance_southern_frontier_slice2"
            else (parsed.slice or request.requested_slice or "slice1")
        )
        res = resources.clone()
        existing = _load_sf_from_resources(snapshot, res)

        transition: ArcEntryTransition
        if existing is None:
            sess = _create_fresh_sf_from_resources(res, req_slice)
            transition = "fresh"
        else:
            sess = existing
            if req_slice == "slice2" and not sess.state.slice2_unlocked:
                sess.state.slice2_unlocked = True
                sess.state.slice_id = "slice2"
                transition = "promoted_slice2"
            elif req_slice == "slice1" and sess.state.slice2_unlocked:
                transition = "preserved_slice2_over_slice1"
            else:
                transition = "resumed"

        effective_slice: ArcSlice = "slice2" if sess.state.slice2_unlocked else "slice1"
        note = current_description(sess)
        k1, k3 = _merged_southern_frontier_ledgers(res, sess)
        staged = ArcSliceSnapshot(
            arc="southern_frontier",
            slice=effective_slice,
            snapshot_json=dump_southern_frontier_session(sess),
            messages=[note],
        )
        return ArcEntryOutcome(
            arc="southern_frontier",
            effective_slice=effective_slice,
            transition=transition,
            activate_arc=True,
            staged_snapshot=staged,
            resource_delta=ArcResourceDelta(k1_factions=k1, k3_travel=k3),
            messages=[note],
        )

    def resume(
        self,
        snapshot: ArcSliceSnapshot,
        resources: ArcSharedResources,
        request: ArcResumeRequest,
    ) -> ArcResumeOutcome:
        if not snapshot.snapshot_json:
            return ArcResumeOutcome(
                arc="southern_frontier",
                present=False,
                effective_slice=None,
                staged_snapshot=snapshot.model_copy(deep=True),
                messages=[],
            )
        res = resources.clone()
        sess = _load_sf_from_resources(snapshot, res)
        assert sess is not None
        effective_slice: ArcSlice = "slice2" if sess.state.slice2_unlocked else "slice1"
        k1, k3 = _merged_southern_frontier_ledgers(res, sess)
        staged = ArcSliceSnapshot(
            arc="southern_frontier",
            slice=effective_slice,
            snapshot_json=dump_southern_frontier_session(sess),
            messages=list(snapshot.messages) or [current_description(sess)],
        )
        return ArcResumeOutcome(
            arc="southern_frontier",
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
        reject_destructive_params(request.params, arc="southern_frontier", method=request.method)
        method = request.method
        cur_slice = snapshot.slice or "slice1"
        allowed = (
            SOUTHERN_FRONTIER_ALLOWED_METHODS
            if cur_slice == "slice2"
            else SOUTHERN_FRONTIER_SLICE1_METHODS
        )
        if method not in allowed:
            raise ArcUnknownCommandError(
                f"unknown_southern_frontier_command:{method}",
                code="unknown_southern_frontier_command",
                arc="southern_frontier",
                method=method,
            )
        schema = _COMMAND_SCHEMAS[method]
        parsed = validate_typed_params(schema, request.params, arc="southern_frontier", method=method)
        return ValidatedArcCommand(
            arc="southern_frontier",
            method=method,
            canonical_method=method,
            params=parsed.model_dump(mode="python"),
            hub_hook=request.hub_hook,
            is_combat_launch=(method == "start_tactical_combat"),
            is_slice_advance=(method == "seal_slice1_charter_1518"),
        )

    def apply_command(
        self,
        snapshot: ArcSliceSnapshot,
        resources: ArcSharedResources,
        request: ArcCommandRequest,
    ) -> ArcCommandOutcome:
        validated = self.validate_command(snapshot, resources, request)
        method = validated.canonical_method
        params = validated.params
        if method == "start_tactical_combat":
            setup_out = self.setup_combat(
                snapshot,
                resources,
                ArcCombatSetupRequest(encounter_id=str(params["encounter_id"]), params=params),
            )
            return ArcCommandOutcome(
                arc="southern_frontier",
                method=request.method,
                activate_arc=True,
                staged_snapshot=setup_out.staged_snapshot,
                resource_delta=setup_out.resource_delta,
                combat_setup=setup_out.combat_setup,
                messages=setup_out.messages,
            )

        res = resources.clone()
        sess = _load_sf_from_resources(snapshot, res)
        if sess is None:
            sess = _create_fresh_sf_from_resources(res, "slice1")

        xp_before = sess.state.party_xp
        gp_before = sess.state.party_gp
        rounds_before = sess.state.elapsed_rounds
        rest_recovery: ArcRestRecoveryKind = "none"
        update_last_rest_round = False
        note = ""

        try:
            if method == "travel_to":
                note = sess.travel_to(str(params["destination"]))
            elif method == "rest":
                rkind: Literal["short", "long"] = params["kind"]
                note = sess.rest(rkind)
                rest_recovery = rkind
                update_last_rest_round = (rkind == "long")
            elif method == "brief_sir_dennis_1518":
                note = sess.brief_sir_dennis_1518()
            elif method == "audit_maracan_dispatches_1518":
                note = sess.audit_maracan_dispatches_1518()
            elif method == "buy_norbury_supply":
                note = sess.buy_norbury_supply(str(params["item_id"]))
            elif method == "arm_tactical_prep":
                note = sess.arm_tactical_prep(str(params["item_id"]))
            elif method == "seal_slice1_charter_1518":
                note = sess.seal_slice1_charter_1518()
            elif method == "debrief_southern_frontier_1518":
                note = sess.debrief_southern_frontier_1518()
            elif method == "scout_giant_steading_1217":
                note = sess.scout_giant_steading_1217()
            elif method == "stampede_giant_steading_1217":
                note = sess.stampede_giant_steading_1217()
            elif method == "survey_smuggler_isles_1306":
                note = sess.survey_smuggler_isles_1306()
            elif method == "broker_smuggler_charter_1306":
                note = sess.broker_smuggler_charter_1306(params["stance"])
            elif method == "observe_chimera_island_1014":
                note = sess.observe_chimera_island_1014()
            elif method == "smoke_salvage_chimera_1014":
                note = sess.smoke_salvage_chimera_1014()
            elif method == "scout_shelleater_clans_1609":
                note = sess.scout_shelleater_clans_1609()
            elif method == "arbitrate_shelleater_clans_1609":
                note = sess.arbitrate_shelleater_clans_1609()
            elif method == "examine_monolith_stone_1709":
                note = sess.examine_monolith_stone_1709()
            elif method == "wait_for_full_moon_1709":
                note = sess.wait_for_full_moon_1709()
            elif method == "watch_full_moon_rites_1709":
                note = sess.watch_full_moon_rites_1709()
            elif method == "parley_monolith_accord_1709":
                note = sess.parley_monolith_accord_1709()
        except (ValueError, KeyError) as exc:
            raise ArcTransitionRejectedError(str(exc), arc="southern_frontier", method=request.method) from exc

        effective_slice: ArcSlice = "slice2" if sess.state.slice2_unlocked else "slice1"
        messages = [note] if note else [current_description(sess)]
        xp_delta = max(0, int(sess.state.party_xp) - int(xp_before))
        gp_delta = int(sess.state.party_gp) - int(gp_before)
        rounds_delta = max(0, int(sess.state.elapsed_rounds) - int(rounds_before))
        k1, k3 = _merged_southern_frontier_ledgers(res, sess)

        staged = ArcSliceSnapshot(
            arc="southern_frontier",
            slice=effective_slice,
            snapshot_json=dump_southern_frontier_session(sess),
            messages=messages,
        )
        return ArcCommandOutcome(
            arc="southern_frontier",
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
        sess = _load_sf_from_resources(snapshot, res) if snapshot.snapshot_json else None
        in_slice2 = (
            snapshot.slice == "slice2" or (sess is not None and sess.state.slice2_unlocked)
        ) and bool(snapshot.snapshot_json)

        available_options: list[ArcProjectedOption] = []
        if not in_slice2:
            available_options.append(
                ArcProjectedOption(
                    id="blackmarsh_southern_frontier_slice1",
                    arc="southern_frontier",
                    slice="slice1",
                    title="Southern Frontier — Norbury Castle, Westwall & Smuggler Isles",
                    subtitle="Sir Dennis Langre suspecting Jorvik's Maracan, Hill Giant Steading & Five Smuggler Fishing Isles",
                    level_band=[6, 8],
                    map_url=SOUTHERN_FRONTIER_MAP_URL,
                    started=(snapshot.slice == "slice1" and bool(snapshot.snapshot_json)),
                    active=(request.active_arc == "southern_frontier" and snapshot.slice == "slice1"),
                    launch_intent=ArcLaunchIntentSpec(
                        arc="hub",
                        method="enter_southern_frontier",
                        params={"slice": "slice1"},
                    ),
                )
            )
        available_options.append(
            ArcProjectedOption(
                id="blackmarsh_southern_frontier_slice2",
                arc="southern_frontier",
                slice="slice2",
                title="Swamp Monolith — Chimera Crags, Shelleater Coast & Tave Marshes",
                subtitle="Chimera Nesting Island, Six Shelleater Kobold Clans & Full-Moon Weretiger Monolith (Fallen-Mountain Stone)",
                level_band=[8, 10],
                map_url=SOUTHERN_FRONTIER_SLICE2_MAP_URL,
                started=in_slice2,
                active=(request.active_arc == "southern_frontier" and snapshot.slice == "slice2"),
                launch_intent=ArcLaunchIntentSpec(
                    arc="hub",
                    method="enter_southern_frontier",
                    params={"slice": "slice2"},
                ),
            )
        )

        hub_hooks: list[ArcProjectedAction] = []
        if request.campaign_mode == "explore" and request.active_arc == "none" and request.at_castle_hub:
            sf_slice: ArcSlice = snapshot.slice if snapshot.slice in VALID_SOUTHERN_FRONTIER_SLICES else "slice1"
            resume_part = "Norbury & Westwall" if sf_slice == "slice1" else "Tave Marshes & Monolith"
            hub_hooks.append(
                ArcProjectedAction(
                    id="hub:southern_frontier:enter",
                    label=(
                        f"Southern Frontier & Swamp Monolith (Resume — {resume_part})"
                        if snapshot.snapshot_json
                        else "Southern Frontier & Swamp Monolith (Levels 6–10)"
                    ),
                    detail=(
                        "Norbury Castle & Sir Dennis Langre, Westwall Hill Giant Steading, Smuggler Fishing Isles, "
                        "Chimera Nesting Island, Shelleater Kobold Clans & the Full-Moon Weretiger Monolith."
                    ),
                    arc="hub",
                    method="enter_southern_frontier",
                    params={"slice": sf_slice},
                    variant="travel",
                )
            )

        arc_view = _build_southern_frontier_view_dict(res, sess, list(snapshot.messages)) if sess is not None else None
        return ArcProjectionOutcome(
            arc="southern_frontier",
            available_options=available_options,
            hub_hooks=hub_hooks,
            arc_view=arc_view,
            can_advance_slice2=(sess is not None and not sess.state.slice2_unlocked),
        )

    def setup_combat(
        self,
        snapshot: ArcSliceSnapshot,
        resources: ArcSharedResources,
        request: ArcCombatSetupRequest,
    ) -> ArcCombatSetupOutcome:
        res = resources.clone()
        sess = _load_sf_from_resources(snapshot, res)
        if sess is None:
            sess = _create_fresh_sf_from_resources(res, "slice1")
        effective_slice: ArcSlice = "slice2" if sess.state.slice2_unlocked else "slice1"

        enc_id = request.encounter_id
        spec = ENCOUNTER_SPECS.get(enc_id)
        if spec is None:
            raise ArcTransitionRejectedError(
                f"unknown_southern_frontier_encounter:{enc_id}",
                code="unknown_southern_frontier_encounter",
                arc="southern_frontier",
                method="start_tactical_combat",
            )
        if enc_id == "encounter.bmsf.1709_weretiger_monolith" and not sess.lunar().is_full_moon:
            raise ArcTransitionRejectedError(
                "weretiger_monolith_requires_full_moon",
                code="weretiger_monolith_requires_full_moon",
                arc="southern_frontier",
                method="start_tactical_combat",
            )

        combatant_specs = [
            ArcCombatantSpec(actor_id=eid, name=ename, creature_ref=cref)
            for eid, ename, cref in spec["enemies"]
        ]

        fire_ward = bool(sess.state.fire_ward_armed)
        silver_edge = bool(sess.state.silver_edge_armed)
        giant_bane = bool(sess.state.giant_bane_armed)
        bog_waders = bool(sess.state.bog_waders_armed)
        sess.state.fire_ward_armed = False
        sess.state.silver_edge_armed = False
        sess.state.giant_bane_armed = False
        sess.state.bog_waders_armed = False

        prep = ArcSouthernFrontierPrepConfig(
            fire_ward_active=fire_ward,
            silver_edge_active=silver_edge,
            giant_bane_active=giant_bane,
            bog_waders_active=bog_waders,
        )
        extra_logs: list[tuple[str, str, str]] = []
        if fire_ward:
            extra_logs.append(
                ("buff", "Norbury Fire-Ward Oil", "Fire Resistance shields the party against Chimera Fire Breath this battle!")
            )
        if silver_edge:
            extra_logs.append(
                ("buff", "Silvered Moon-Oil", "Silver-coated blades grant +1 to weapon attack and damage rolls this battle!")
            )
        if giant_bane:
            extra_logs.append(
                ("buff", "Norbury Giant-Bane Kit", "Weighted caltrops & antitoxins grant +1 AC and Advantage vs Poisoned!")
            )
        if bog_waders:
            extra_logs.append(
                ("buff", "Shelleater Bog-Wader Stakes", "Sounding poles find the safe planks: bog, snares and shell-pits do not slow the party!")
            )

        msg = f"Engaged {spec['title']}!"
        staged = ArcSliceSnapshot(
            arc="southern_frontier",
            slice=effective_slice,
            snapshot_json=dump_southern_frontier_session(sess),
            messages=[msg],
        )
        k1, k3 = _merged_southern_frontier_ledgers(res, sess)
        return ArcCombatSetupOutcome(
            arc="southern_frontier",
            activate_arc=True,
            staged_snapshot=staged,
            resource_delta=ArcResourceDelta(sync_gold=True, k1_factions=k1, k3_travel=k3),
            combat_setup=ArcCombatSetup(
                arc="southern_frontier",
                encounter_id=enc_id,
                title=str(spec["title"]),
                combatant_specs=combatant_specs,
                can_withdraw=True,
                southern_frontier_prep=prep,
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
                arc="southern_frontier",
                slice=snapshot.slice,
                snapshot_json=snapshot.snapshot_json,
                messages=[note],
            )
            return ArcSettlementOutcome(
                arc="southern_frontier",
                outcome_kind="defeat",
                staged_snapshot=staged,
                resource_delta=ArcResourceDelta(recover_all_downed_to_1hp=True),
                messages=[note],
            )

        res = resources.clone()
        sess = _load_sf_from_resources(snapshot, res)
        if sess is None:
            note = f"Victory in {result.title}!"
            return ArcSettlementOutcome(
                arc="southern_frontier",
                outcome_kind="victory",
                staged_snapshot=ArcSliceSnapshot(
                    arc="southern_frontier",
                    slice=snapshot.slice,
                    snapshot_json=snapshot.snapshot_json,
                    messages=[note],
                ),
                resource_delta=ArcResourceDelta(recover_all_downed_to_1hp=True),
                messages=[note],
            )

        xp_before = sess.state.party_xp
        gp_before = sess.state.party_gp
        rounds_before = sess.state.elapsed_rounds
        sf_note = settle_southern_frontier_victory(sess, result.encounter_id)
        # Read after settlement: winning here may itself unlock Slice 2.
        effective_slice: ArcSlice = "slice2" if sess.state.slice2_unlocked else "slice1"
        messages = [f"Victory in {result.title}!", sf_note]
        xp_delta = max(0, int(sess.state.party_xp) - int(xp_before))
        gp_delta = int(sess.state.party_gp) - int(gp_before)
        rounds_delta = max(0, int(sess.state.elapsed_rounds) - int(rounds_before))
        k1, k3 = _merged_southern_frontier_ledgers(res, sess)

        staged = ArcSliceSnapshot(
            arc="southern_frontier",
            slice=effective_slice,
            snapshot_json=dump_southern_frontier_session(sess),
            messages=messages,
        )
        return ArcSettlementOutcome(
            arc="southern_frontier",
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
                arc="southern_frontier",
                method="retreat",
            )
        note = f"Withdrew from {result.title} back to the trail."
        staged = ArcSliceSnapshot(
            arc="southern_frontier",
            slice=snapshot.slice,
            snapshot_json=snapshot.snapshot_json,
            messages=[note],
        )
        return ArcSettlementOutcome(
            arc="southern_frontier",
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
                arc="southern_frontier",
                method="accept_defeat",
            )
        if not all_players_downed:
            raise ArcTransitionRejectedError(
                "accept_defeat_unavailable",
                code="accept_defeat_unavailable",
                arc="southern_frontier",
                method="accept_defeat",
            )
        note = f"Conceded {result.title}. The party recovers safely to reconsider their approach."
        staged = ArcSliceSnapshot(
            arc="southern_frontier",
            slice=snapshot.slice,
            snapshot_json=snapshot.snapshot_json,
            messages=[note],
        )
        return ArcSettlementOutcome(
            arc="southern_frontier",
            outcome_kind="concede",
            staged_snapshot=staged,
            resource_delta=ArcResourceDelta(recover_all_downed_to_1hp=True),
            messages=[note],
        )


def build_southern_frontier_adapter() -> SouthernFrontierArcAdapter:
    return SouthernFrontierArcAdapter()
