"""Campaign integration adapter for Blackmarsh — Northeast Wilds & Crimson Hills (L7–11).

Implements ``NortheastWildsArcAdapter`` (factory ``build_northeast_wilds_adapter()``)
conforming to ``campaign_arc_contract.RegionalArcAdapter`` with zero direct storage
commits and zero imports from ``campaign_arcs``.

Covers the final 4 original-content keyed hexes of Robert S. Conley's *Blackmarsh*
(CC BY 4.0, ``Blackmarsh_Ver_11.rtf.txt``) and closes the final unwired rumor (``rumor.bm.18``):
- Slice 1 — Crimson Hills Ravine & Pixie Canopy (L7→L9, 100,000 party XP):
  ``2306`` Berserkers Surrounded by Orcs (15 Castle Taldane berserkers trapped by 30
  Bloodcrusher orcs; bridges Vasan ``2505`` & Raven ``2207``; explicitly refutes ``rumor.bm.18`` FALSE),
  ``2203`` Pixie Village (85 forest pixies on miniature wooden tree platforms).
- Slice 2 — Cursed Black-Stone Castle & Giant Ant Warrens (L9→L11, 148,000 party XP; 248,000 total):
  ``2201`` Cursed Black-Stone Castle (direct reuse of ``adventure/lunar_calendar.py``;
  live Daylight ↔ Full-Moon scene/narration swap; ties to Raven ``1807`` & ``1309``/``1709`` black stone),
  ``2401`` Giant Ant Warrens & Buried 10'×10'×10' Cube (300 giant ants, exact 1-in-20 ant eggs
  yielding 1 Viz plugged straight into the 5-way shared ``VizLedger``, plus unopened cube door).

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
    KnowledgeEntry,
    initialize_faction_ledger,
    tier_for_reputation,
)
from adventure.k3_travel import (
    BLACKMARSH_ALL_CLOCKS,
    BLACKMARSH_ALL_LARGE_FORCES,
    BLACKMARSH_BORDERS_SIGNALS,
    ROUNDS_PER_HOUR,
    TravelLedgerState,
    initialize_travel_ledger,
)
from adventure.loader import load_catalog_fast as load_catalog
from adventure.northeast_wilds_operations import (
    LOCATIONS_HEX,
    LOCATIONS_NAME,
    NORTHEAST_WILDS_K3_CLOCKS,
    NORTHEAST_WILDS_KNOWLEDGE,
    NORTHEAST_WILDS_LARGE_FORCES,
    NORTHEAST_WILDS_SUPPLY_CATALOG,
    SLICE2_LOCATIONS,
    TRAVEL_MATRIX,
    NortheastWildsSession,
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
    ArcNortheastWildsPrepConfig,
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
    StrictStr,
    ValidatedArcCommand,
    reject_destructive_params,
    validate_typed_params,
)
from models import Unit, Vec3
from srd.creatures_legacy import LegacyBlock, apply_legacy_block
from srd.creatures_northeast_wilds import (
    NORTHEAST_WILDS_SPRITE_KINDS,
    NortheastWildsBlock,
    apply_northeast_wilds_block,
    resolve_northeast_wilds_creature,
)
from srd.creatures_raven import RavenBlock, apply_raven_block
from srd.monsters_v5 import DrainBlock, apply_v5_block

NORTHEAST_WILDS_MAP_URL = "/assets/scenes/blackmarsh_northeast_wilds/northeast_wilds_map-v1.png"
NORTHEAST_WILDS_SLICE2_MAP_URL = "/assets/scenes/blackmarsh_northeast_wilds/black_stone_castle_2201-v1.png"

NORTHEAST_WILDS_SCENES: dict[str, str] = {
    "loc.bmnw.crimson_hills_2306": "/assets/scenes/blackmarsh_northeast_wilds/crimson_hills_2306-v1.png",
    "loc.bmnw.crimson_hills_2306:relieved": "/assets/scenes/blackmarsh_northeast_wilds/crimson_hills_relieved_2306-v1.png",
    "loc.bmnw.pixie_village_2203": "/assets/scenes/blackmarsh_northeast_wilds/pixie_village_2203-v1.png",
    "loc.bmnw.black_stone_castle_2201": "/assets/scenes/blackmarsh_northeast_wilds/black_stone_castle_2201-v1.png",
    "loc.bmnw.black_stone_castle_2201:fullmoon": "/assets/scenes/blackmarsh_northeast_wilds/black_stone_castle_fullmoon_2201-v1.png",
    "loc.bmnw.ant_warrens_2401": "/assets/scenes/blackmarsh_northeast_wilds/ant_warrens_2401-v1.png",
    "loc.bmnw.ant_warrens_2401:chamber": "/assets/scenes/blackmarsh_northeast_wilds/buried_cube_chamber_2401-v1.png",
}

NORTHEAST_WILDS_PORTRAITS: dict[str, tuple[str, str, str]] = {
    "skald_captain_halvdan": (
        "Skald-Captain Halvdan",
        "Castle Taldane Berserkers Commander",
        "/assets/sprites/portraits/skald_captain_halvdan/skald_captain_halvdan_portrait.png",
    ),
    "warchief_grokk": (
        "Ravine Warchief Grokk",
        "Bloodcrusher Siege-Captain",
        "/assets/sprites/portraits/warchief_grokk/warchief_grokk_portrait.png",
    ),
    "thistlewink": (
        "Thistlewink",
        "Pixie Canopy Arch-Prankster",
        "/assets/sprites/portraits/thistlewink/thistlewink_portrait.png",
    ),
    "raven_castellan_shade": (
        "Raven Castellan's Shade",
        "Century-Dead Brotherhood Echo",
        "/assets/sprites/portraits/raven_castellan_shade/raven_castellan_shade_portrait.png",
    ),
    "pixie_sprite": (
        "Canopy Pixie Archer",
        "Woodland Fey Trickster",
        "/assets/sprites/portraits/pixie_sprite/pixie_sprite_portrait.png",
    ),
    "treant": (
        "Old Bramblebough",
        "Ancient Canopy Treant",
        "/assets/sprites/portraits/treant/treant_portrait.png",
    ),
    "cursed_ghost": (
        "Black-Stone Curse Ghost",
        "Twisted Lunar Apparition",
        "/assets/sprites/portraits/cursed_ghost/cursed_ghost_portrait.png",
    ),
    "giant_ant": (
        "Giant Ant Brood Queen",
        "River-Valley Colony Sovereign",
        "/assets/sprites/portraits/giant_ant/giant_ant_portrait.png",
    ),
    "stone_golem": (
        "Star-Fallen Cube Sentinel",
        "Ancient Black-Stone Golem",
        "/assets/sprites/portraits/stone_golem/stone_golem_portrait.png",
    ),
}

ENCOUNTER_SPECS: dict[str, dict[str, Any]] = {
    "encounter.bmnw.2306_crimson_ravine": {
        "title": "Bloodcrusher Encirclement on the Crimson Hills Spur",
        "location": "loc.bmnw.crimson_hills_2306",
        "enemies": [
            ("bmnw_orc_warchief", "Ravine Warchief Grokk", "northeast_wilds:orc_ravine_warchief"),
            ("bmnw_orc_bruiser", "Bloodcrusher Siege-Captain", "northeast_wilds:orc_bruiser"),
            ("bmnw_orc_bers_1", "Bloodcrusher Ravine Berserker", "northeast_wilds:orc_berserker"),
            ("bmnw_orc_bers_2", "Bloodcrusher Ravine Berserker", "northeast_wilds:orc_berserker"),
        ],
    },
    "encounter.bmnw.2203_pixie_canopy": {
        "title": "Pixie Canopy Torment & Old Bramblebough",
        "location": "loc.bmnw.pixie_village_2203",
        "enemies": [
            ("bmnw_treant", "Old Bramblebough (Treant)", "northeast_wilds:treant"),
            ("bmnw_sprite_1", "Canopy Pixie Archer", "northeast_wilds:pixie_sprite"),
            ("bmnw_sprite_2", "Canopy Pixie Archer", "northeast_wilds:pixie_sprite"),
            ("bmnw_sprite_3", "Canopy Pixie Archer", "northeast_wilds:pixie_sprite"),
            ("bmnw_sprite_4", "Canopy Pixie Archer", "northeast_wilds:pixie_sprite"),
        ],
    },
    "encounter.bmnw.2201_cursed_castle_fullmoon": {
        "title": "Full-Moon Curse Host of the Black-Stone Castle",
        "location": "loc.bmnw.black_stone_castle_2201",
        "enemies": [
            ("bmnw_raven_wraith", "Raven Castellan Wraith", "northeast_wilds:wraith"),
            ("bmnw_ghost_1", "Twisted Black-Stone Ghost", "northeast_wilds:cursed_ghost"),
            ("bmnw_ghost_2", "Twisted Black-Stone Ghost", "northeast_wilds:cursed_ghost"),
            ("bmnw_wight_1", "Fallen Raven Wight-Knight", "northeast_wilds:wight"),
            ("bmnw_wight_2", "Fallen Raven Wight-Knight", "northeast_wilds:wight"),
        ],
    },
    "encounter.bmnw.2401_ant_queen_chamber": {
        "title": "Giant Ant Queen's Chamber & Formic Brood Guards",
        "location": "loc.bmnw.ant_warrens_2401",
        "enemies": [
            ("bmnw_ant_queen", "Giant Ant Brood Queen", "northeast_wilds:giant_ant_queen"),
            ("bmnw_ant_ankheg_1", "Acid-Spitting Giant Ant Soldier", "northeast_wilds:ankheg"),
            ("bmnw_ant_ankheg_2", "Acid-Spitting Giant Ant Soldier", "northeast_wilds:ankheg"),
            ("bmnw_ant_guard_1", "Mandible Brood Guard", "northeast_wilds:giant_scorpion"),
            ("bmnw_ant_guard_2", "Mandible Brood Guard", "northeast_wilds:giant_scorpion"),
        ],
    },
    "encounter.bmnw.2401_cube_sentinel": {
        "title": "Buried 10'×10'×10' Cube Star-Fallen Threshold Sentinel",
        "location": "loc.bmnw.ant_warrens_2401",
        "enemies": [
            ("bmnw_cube_golem", "Star-Fallen Cube Stone Golem", "northeast_wilds:cube_stone_golem"),
        ],
    },
}

VALID_NORTHEAST_WILDS_SLICES: frozenset[str] = frozenset({"slice1", "slice2"})
NORTHEAST_WILDS_SLICE1_METHODS: frozenset[str] = frozenset(
    {
        "travel_to",
        "rest",
        "buy_field_supply",
        "arm_tactical_prep",
        "scout_crimson_ravine_2306",
        "parley_ravine_escape_2306",
        "seal_slice1_warrant_2306",
        "observe_pixie_village_2203",
        "play_pixie_riddles_2203",
        "start_tactical_combat",
    }
)
NORTHEAST_WILDS_SLICE2_ONLY_METHODS: frozenset[str] = frozenset(
    {
        "inspect_black_stone_castle_2201",
        "wait_for_full_moon_2201",
        "consecrate_black_stone_castle_2201",
        "toggle_warren_view_2401",
        "survey_ant_warrens_2401",
        "cull_ant_eggs_pollen_2401",
        "assay_buried_cube_sealed_2401",
        "debrief_northeast_wilds",
    }
)
NORTHEAST_WILDS_ALLOWED_METHODS: frozenset[str] = (
    NORTHEAST_WILDS_SLICE1_METHODS | NORTHEAST_WILDS_SLICE2_ONLY_METHODS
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


class _WarrenViewParams(_StrictParams):
    view: Literal["river_valley", "queens_chamber"] = "queens_chamber"


class _CombatParams(_StrictParams):
    encounter_id: StrictStr = Field(min_length=1)


_COMMAND_SCHEMAS: dict[str, type[BaseModel]] = {
    "travel_to": _TravelParams,
    "rest": _RestParams,
    "buy_field_supply": _ItemParams,
    "arm_tactical_prep": _ItemParams,
    "scout_crimson_ravine_2306": _EmptyParams,
    "parley_ravine_escape_2306": _EmptyParams,
    "seal_slice1_warrant_2306": _EmptyParams,
    "observe_pixie_village_2203": _EmptyParams,
    "play_pixie_riddles_2203": _EmptyParams,
    "inspect_black_stone_castle_2201": _EmptyParams,
    "wait_for_full_moon_2201": _EmptyParams,
    "consecrate_black_stone_castle_2201": _EmptyParams,
    "toggle_warren_view_2401": _WarrenViewParams,
    "survey_ant_warrens_2401": _EmptyParams,
    "cull_ant_eggs_pollen_2401": _EmptyParams,
    "assay_buried_cube_sealed_2401": _EmptyParams,
    "debrief_northeast_wilds": _EmptyParams,
    "start_tactical_combat": _CombatParams,
}


# ---------------------------------------------------------------------------
# Helpers & Enemy Spawning
# ---------------------------------------------------------------------------


def spawn_northeast_wilds_unit(actor_id: str, name: str, creature_id: str, x: int, y: int) -> Unit:
    """Spawn a live 3D tactical Unit for any Northeast Wilds & Crimson Hills creature."""
    block = resolve_northeast_wilds_creature(creature_id)
    kind = NORTHEAST_WILDS_SPRITE_KINDS[creature_id]
    unit = Unit(
        id=actor_id,
        name=name,
        kind=kind,  # type: ignore[arg-type]
        controller="ai",
        position=Vec3(x=x, y=y, z=0),
        facing="S",
    )
    if isinstance(block, NortheastWildsBlock):
        apply_northeast_wilds_block(unit, block)
    elif isinstance(block, RavenBlock):
        apply_raven_block(unit, block)
    elif isinstance(block, LegacyBlock):
        apply_legacy_block(unit, block)
    elif isinstance(block, DrainBlock):
        apply_v5_block(unit, block)
    return unit


def dump_northeast_wilds_session(sess: NortheastWildsSession) -> str:
    return json.dumps(sess.state.model_dump(mode="python"), sort_keys=True)


def current_description(sess: NortheastWildsSession) -> str:
    loc = sess.state.location_id
    if loc == "loc.bmnw.crimson_hills_2306":
        cat1 = load_catalog("blackmarsh_northeast_wilds_slice1", approved=True)
        by_id = {a.id: a.text for a in cat1.assets}
        if sess.state.ravine_2306_outcome != "unresolved":
            return by_id["bmnw1.loc.crimson_hills_relieved"]
        return by_id["bmnw1.loc.crimson_hills_besieged"]
    if loc == "loc.bmnw.pixie_village_2203":
        cat1 = load_catalog("blackmarsh_northeast_wilds_slice1", approved=True)
        return {a.id: a.text for a in cat1.assets}["bmnw1.loc.pixie_village_2203"]
    cat2 = load_catalog("blackmarsh_northeast_wilds_slice2", approved=True)
    by_id2 = {a.id: a.text for a in cat2.assets}
    if loc == "loc.bmnw.black_stone_castle_2201":
        return (
            by_id2["bmnw2.loc.black_stone_fullmoon"]
            if sess.lunar().is_full_moon
            else by_id2["bmnw2.loc.black_stone_daylight"]
        )
    if loc == "loc.bmnw.ant_warrens_2401":
        return (
            by_id2["bmnw2.loc.buried_cube_chamber"]
            if sess.state.warren_view == "queens_chamber"
            else by_id2["bmnw2.loc.ant_warrens_exterior"]
        )
    return by_id2["bmnw2.loc.black_stone_daylight"]


def current_scene_url(sess: NortheastWildsSession) -> str:
    loc = sess.state.location_id
    if loc == "loc.bmnw.crimson_hills_2306" and sess.state.ravine_2306_outcome != "unresolved":
        return NORTHEAST_WILDS_SCENES["loc.bmnw.crimson_hills_2306:relieved"]
    if loc == "loc.bmnw.black_stone_castle_2201" and sess.lunar().is_full_moon:
        return NORTHEAST_WILDS_SCENES["loc.bmnw.black_stone_castle_2201:fullmoon"]
    if loc == "loc.bmnw.ant_warrens_2401" and sess.state.warren_view == "queens_chamber":
        return NORTHEAST_WILDS_SCENES["loc.bmnw.ant_warrens_2401:chamber"]
    return NORTHEAST_WILDS_SCENES.get(loc, NORTHEAST_WILDS_MAP_URL)


def _portraits_for_location(sess: NortheastWildsSession) -> list[dict[str, str]]:
    loc = sess.state.location_id
    if loc == "loc.bmnw.crimson_hills_2306":
        keys = (
            ["skald_captain_halvdan"]
            if sess.state.ravine_2306_outcome != "unresolved"
            else ["skald_captain_halvdan", "warchief_grokk"]
        )
    elif loc == "loc.bmnw.pixie_village_2203":
        # In "canopy_broken" the Treant is felled and the pixies have fled into the crowns.
        keys = ["thistlewink", "treant"] if sess.state.pixie_2203_outcome != "canopy_broken" else []
    elif loc == "loc.bmnw.black_stone_castle_2201":
        if sess.state.castle_2201_outcome != "unresolved":
            keys = []  # Freed or banished, the castle's dead are at rest.
        else:
            keys = (
                ["raven_castellan_shade", "cursed_ghost"]
                if sess.lunar().is_full_moon
                else ["raven_castellan_shade"]
            )
    elif loc == "loc.bmnw.ant_warrens_2401":
        # "giant_ant" is the Brood Queen herself, "stone_golem" the sentinel in the cube.
        keys = ["giant_ant"] if sess.state.warrens_2401_queen_outcome != "queen_slain" else []
        if sess.state.warren_view == "queens_chamber" and sess.state.cube_2401_outcome != "sentinel_defeated":
            keys.append("stone_golem")
    else:
        keys = ["skald_captain_halvdan"]
    out: list[dict[str, str]] = []
    for k in keys:
        name, role, url = NORTHEAST_WILDS_PORTRAITS[k]
        out.append({"id": k, "name": name, "role": role, "url": url})
    return out


def _sync_ledgers_into_nw(res: ArcSharedResources, sess: NortheastWildsSession) -> None:
    """Pull authoritative campaign gold, rounds, and shared cross-arc K1/K3 state into Northeast Wilds."""
    sess.state.party_gp = max(0, int(res.party_gp))
    sess.state.elapsed_rounds = max(0, int(res.elapsed_rounds))
    for fid, standing in res.k1_factions.standings.items():
        if fid in sess.state.k1_factions.standings:
            sess.state.k1_factions.standings[fid] = standing.model_copy(deep=True)
    for kid in NORTHEAST_WILDS_KNOWLEDGE:
        entry = res.k1_factions.knowledge.get(kid)
        # The campaign ledger starts every entry as unheard. That is no news, and it must
        # not wipe what this arc's session already knows.
        if entry is not None and (entry.status != "unheard" or kid not in sess.state.k1_factions.knowledge):
            sess.state.k1_factions.knowledge[kid] = entry.model_copy(deep=True)
    for ev in res.k1_factions.applied_events:
        if ev not in sess.state.k1_factions.applied_events:
            sess.state.k1_factions.applied_events.append(ev)
    for cid in NORTHEAST_WILDS_K3_CLOCKS:
        if cid in res.k3_travel.clocks:
            sess.state.k3_travel.clocks[cid] = res.k3_travel.clocks[cid].model_copy(deep=True)
    for fid in NORTHEAST_WILDS_LARGE_FORCES:
        if fid in res.k3_travel.large_forces:
            sess.state.k3_travel.large_forces[fid] = res.k3_travel.large_forces[fid].model_copy(deep=True)
    # Cross-arc synergy hints (kept transient on session so persisted K1/K3 ledgers stay strictly arc-scoped)
    bc = res.k3_travel.large_forces.get("force.bmr.bloodcrushers_2207")
    kink = res.k1_factions.knowledge.get("fact.bm.2109.kinkaris_skimming")
    sess._cross_arc_suduk_allied = bool(  # type: ignore[attr-defined]
        (bc is not None and bc.outcome == "allied")
        or (kink is not None and kink.status in {"verified_true", "witnessed"})
    )
    dm_stone = res.k1_factions.knowledge.get("fact.bmdm.1309_mountain_viz_and_ward")
    sf_stone = res.k1_factions.knowledge.get("fact.bmsf.1709_mountain_stone_link")
    sess._cross_arc_star_stone = bool(  # type: ignore[attr-defined]
        (dm_stone is not None and dm_stone.status in {"verified_true", "witnessed"})
        or (sf_stone is not None and sf_stone.status in {"verified_true", "witnessed"})
    )
    rv_cipher = res.k1_factions.knowledge.get("fact.bm.1807.scytheback_cipher")
    sess._cross_arc_raven_intel = bool(  # type: ignore[attr-defined]
        rv_cipher is not None and rv_cipher.status in {"verified_true", "witnessed"}
    )


def _merged_northeast_wilds_ledgers(
    res: ArcSharedResources,
    sess: NortheastWildsSession,
) -> tuple[FactionLedgerState, TravelLedgerState]:
    """Merge Northeast Wilds K1/K3 updates back onto the full campaign ledgers without mixing foreign groups."""
    k1 = res.k1_factions.model_copy(deep=True)
    if not k1.standings:
        k1 = initialize_faction_ledger(
            BLACKMARSH_FACTIONS,
            BLACKMARSH_ALL_KNOWLEDGE,
            initially_known_factions={"faction.bm.vasans", "faction.bm.rangers", "faction.bm.ostrobards"},
        )
    for fid, standing in sess.state.k1_factions.standings.items():
        if fid in BLACKMARSH_ALL_FACTIONS:
            k1.standings[fid] = standing.model_copy(deep=True)
    for kid in NORTHEAST_WILDS_KNOWLEDGE:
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
        if cid in NORTHEAST_WILDS_K3_CLOCKS:
            k3.clocks[cid] = cstate.model_copy(deep=True)
    for fid, fstate in sess.state.k3_travel.large_forces.items():
        if fid in NORTHEAST_WILDS_LARGE_FORCES:
            k3.large_forces[fid] = fstate.model_copy(deep=True)
    k3.supplies.rations_days = int(sess.state.rations_days)
    return k1, k3


def _load_nw_from_resources(
    snapshot: ArcSliceSnapshot,
    res: ArcSharedResources,
) -> NortheastWildsSession | None:
    if not snapshot.snapshot_json:
        return None
    try:
        sess = NortheastWildsSession.from_snapshot_json(snapshot.snapshot_json)
    except Exception as exc:
        raise ArcCorruptStateError(
            f"corrupt_northeast_wilds_snapshot:{exc}",
            code="corrupt_northeast_wilds_snapshot",
            arc="northeast_wilds",
        ) from exc
    _sync_ledgers_into_nw(res, sess)
    return sess


def _create_fresh_nw_from_resources(
    res: ArcSharedResources,
    target_slice: ArcSlice,
) -> NortheastWildsSession:
    if target_slice == "slice2":
        sess = NortheastWildsSession.new_slice2(
            party_gp=res.party_gp,
            elapsed_rounds=res.elapsed_rounds,
        )
    else:
        sess = NortheastWildsSession.new_slice1(
            party_gp=res.party_gp,
            elapsed_rounds=res.elapsed_rounds,
        )
    _sync_ledgers_into_nw(res, sess)
    return sess


def settle_northeast_wilds_victory(sess: NortheastWildsSession, encounter_id: str) -> str:
    if encounter_id == "encounter.bmnw.2306_crimson_ravine":
        return sess.record_ravine_combat_victory_2306()
    if encounter_id == "encounter.bmnw.2203_pixie_canopy":
        return sess.record_pixie_combat_victory_2203()
    if encounter_id == "encounter.bmnw.2201_cursed_castle_fullmoon":
        return sess.record_black_stone_combat_victory_2201()
    if encounter_id == "encounter.bmnw.2401_ant_queen_chamber":
        return sess.record_ant_queen_victory_2401()
    if encounter_id == "encounter.bmnw.2401_cube_sentinel":
        return sess.record_cube_sentinel_victory_2401()
    return f"Resolved tactical clash ({encounter_id})."


# ---------------------------------------------------------------------------
# View Projection (Actions, Routes, Lunar Calendar, Warren Toggle, K1/K3)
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
        "arc": "northeast_wilds",
        "method": method,
        "params": params or {},
        "enabled": enabled,
        "reason": reason,
        "category": category,
        "variant": variant,
    }


def _build_actions_and_routes(sess: NortheastWildsSession) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    st = sess.state
    loc = st.location_id
    lun = sess.lunar()
    actions: list[dict[str, Any]] = []
    routes: list[dict[str, Any]] = []

    # 1. Tactical preparation buttons
    for item_id, armed, label, detail in (
        (
            "silvered_moon_salts",
            st.moon_salts_armed,
            "Scatter Consecrated Moon-Ward Salts",
            "Grants Necrotic Resistance and Advantage vs Undead Horrific Visage in the next battle.",
        ),
        (
            "pixie_honey_bells",
            st.pixie_bells_armed,
            "Carry Silvered Bells & Honey-Cakes",
            "Grants +1 AC and protects against Fey Enchanting Bow charm in the next battle (or sweetens Pixie riddles).",
        ),
        (
            "alkali_ant_balm",
            st.ant_balm_armed,
            "Apply Formic-Proof Chalk & Lye Balm",
            "Grants Acid Resistance and +1 weapon attack & damage in the next battle.",
        ),
        (
            "cold_iron_pitch",
            st.cold_iron_pitch_armed,
            "Light Pitch-Soaked Torch Bundle",
            "Grants +1d6 bonus Fire damage on weapon hits in the next battle (exploits Treant Fire Vulnerability).",
        ),
    ):
        qty = int(st.supply_stock.get(item_id, 0))
        if qty > 0 and not armed:
            actions.append(
                _btn(
                    f"nw:prep:{item_id}",
                    f"{label} ({qty} left)",
                    "arm_tactical_prep",
                    params={"item_id": item_id},
                    detail=detail,
                    category="prep",
                    variant="primary",
                )
            )

    # 2. Location-specific actions
    if loc == "loc.bmnw.crimson_hills_2306":
        if not st.ravine_2306_scouted:
            actions.append(
                _btn(
                    "nw:2306:scout",
                    "Scout the Twin Ravines & Investigate the Orc-Spectre Rumor",
                    "scout_crimson_ravine_2306",
                    detail="Trace the eerie howling in the red gullies to refute Rumor 18 (FALSE) and assess Halvdan's 15 berserkers (+14,000 XP).",
                    variant="primary",
                )
            )
        if st.ravine_2306_outcome == "unresolved":
            actions.append(
                _btn(
                    "nw:2306:parley",
                    "Stage Ravine Horn-Feint & Broker Safe-Passage (Noncombat)",
                    "parley_ravine_escape_2306",
                    detail="Draw off Warchief Grokk's 30 Bloodcrushers (enhanced if King Suduk is allied in Raven) and free all 15 Taldane berserkers (+36,000 XP, +350–425 gp).",
                    variant="primary",
                )
            )
            actions.append(
                _btn(
                    "nw:2306:fight",
                    "Charge the Bloodcrusher Siege Line (Combat)",
                    "start_tactical_combat",
                    params={"encounter_id": "encounter.bmnw.2306_crimson_ravine"},
                    detail="Tactical battle vs. Ravine Warchief Grokk (Orc Gladiator Warchief), Bloodcrusher Siege-Captain & 2× Orc Berserkers (+36,000 XP, +450 gp).",
                    variant="combat",
                )
            )
        if not st.slice1_warrant_sealed:
            ready = sess.slice1_resolved_count() >= 2
            actions.append(
                _btn(
                    "nw:2306:seal_warrant",
                    "Seal Northeast March Warrant (Unlock Far Northeast Wilds)",
                    "seal_slice1_warrant_2306",
                    detail="Opens northern trails to the Cursed Black-Stone Castle and Giant Ant Warrens (+14,000 XP, +300 gp).",
                    enabled=ready,
                    reason=None if ready else f"Resolve both Crimson Hills Ravine and Pixie Village first ({sess.slice1_resolved_count()}/2).",
                    variant="primary",
                )
            )
        if st.slice2_unlocked and not st.arc_debriefed:
            ready2 = sess.slice2_resolved_count() >= 2
            actions.append(
                _btn(
                    "nw:2306:debrief",
                    "Seal Northeast Wilds & Crimson Hills Chronicle",
                    "debrief_northeast_wilds",
                    detail="Conclude the final northeastern Blackmarsh survey beside Skald-Captain Halvdan (+14,000 XP, +500 gp).",
                    enabled=ready2,
                    reason=None if ready2 else f"Resolve both Black-Stone Castle and Giant Ant Warrens & Cube first ({sess.slice2_resolved_count()}/2).",
                    variant="primary",
                )
            )
        for item_id, meta in NORTHEAST_WILDS_SUPPLY_CATALOG.items():
            price = sess.supply_price(item_id)
            can_pay = st.party_gp >= price
            actions.append(
                _btn(
                    f"nw:buy:{item_id}",
                    f"Buy {meta['label']} ({price} gp)",
                    "buy_field_supply",
                    params={"item_id": item_id},
                    detail=str(meta["summary"]),
                    enabled=can_pay,
                    reason=None if can_pay else f"Requires {price} gp (have {st.party_gp} gp).",
                    category="supply",
                )
            )

    elif loc == "loc.bmnw.pixie_village_2203":
        if not st.pixie_2203_observed:
            actions.append(
                _btn(
                    "nw:2203:observe",
                    "Observe the Miniature Tree-Platform Village",
                    "observe_pixie_village_2203",
                    detail="Count the eighty-five pixies perched in the oaks and spot Old Bramblebough's slumbering roots (+8,000 XP).",
                    variant="primary",
                )
            )
        if st.pixie_2203_outcome == "unresolved":
            actions.append(
                _btn(
                    "nw:2203:riddles",
                    "Play Thistlewink's Riddle-Game & Trade Honey-Cakes (Fey Social)",
                    "play_pixie_riddles_2203",
                    detail="Win peaceful canopy passage, Pixie Pollen-Musk for the Giant Ant Warrens, and Raven castle lore (+28,000 XP, +300–375 gp).",
                    variant="primary",
                )
            )
            actions.append(
                _btn(
                    "nw:2203:fight",
                    "Force Passage Through Pixie Torment & Old Bramblebough (Combat)",
                    "start_tactical_combat",
                    params={"encounter_id": "encounter.bmnw.2203_pixie_canopy"},
                    detail="Tactical battle vs. Huge Treant (Fire Vulnerable) & 4× Canopy Pixie Archers (+28,000 XP, +375 gp).",
                    variant="combat",
                )
            )

    elif loc == "loc.bmnw.black_stone_castle_2201":
        if not st.castle_2201_inspected:
            actions.append(
                _btn(
                    "nw:2201:inspect",
                    "Inspect Twisted Skeletal Remains, Raven Banners & Black Stone",
                    "inspect_black_stone_castle_2201",
                    detail="Recover century-old Brotherhood of the Raven expedition dispatches and assay the star-fallen stone (+12,000 XP).",
                    variant="primary",
                )
            )
        if not lun.is_full_moon and st.castle_2201_outcome == "unresolved":
            actions.append(
                _btn(
                    "nw:2201:wait_full_moon",
                    f"Camp Beyond the Walls Until Full Moon ({lun.days_until_full_moon}d)",
                    "wait_for_full_moon_2201",
                    detail="Advance committed campaign time on the 28-day Lunar Calendar until the Full Moon wakes the black-stone curse.",
                    category="lunar",
                    variant="primary",
                )
            )
        if st.castle_2201_outcome == "unresolved":
            actions.append(
                _btn(
                    "nw:2201:consecrate",
                    "Perform Full-Moon Consecration & Counter-Rune Banishment (Noncombat)",
                    "consecrate_black_stone_castle_2201",
                    detail="Ground the black-stone focal hearth under the Full Moon to free the Raven dead (+46,000 XP, +500 gp, +2 Shared Viz).",
                    enabled=lun.is_full_moon,
                    reason=None if lun.is_full_moon else f"Requires active Full Moon ({lun.days_until_full_moon}d away).",
                    category="lunar",
                    variant="primary",
                )
            )
            actions.append(
                _btn(
                    "nw:2201:fight",
                    "Stand Vigil & Banish the Full-Moon Curse Host (Combat)",
                    "start_tactical_combat",
                    params={"encounter_id": "encounter.bmnw.2201_cursed_castle_fullmoon"},
                    detail="Tactical battle vs. Raven Wraith, 2× Black-Stone Ghosts & 2× Raven Wights (+46,000 XP, +600 gp, +2 Shared Viz).",
                    enabled=lun.is_full_moon,
                    reason=None if lun.is_full_moon else f"Requires active Full Moon ({lun.days_until_full_moon}d away).",
                    category="lunar",
                    variant="combat",
                )
            )
        if st.castle_2201_outcome != "unresolved" and not st.arc_debriefed:
            ready2 = sess.slice2_resolved_count() >= 2
            actions.append(
                _btn(
                    "nw:2201:debrief",
                    "Seal Northeast Wilds & Crimson Hills Chronicle at Cleared Keep",
                    "debrief_northeast_wilds",
                    detail="Conclude the northeastern frontier chronicle from the cleansed black-stone ramparts (+14,000 XP, +500 gp).",
                    enabled=ready2,
                    reason=None if ready2 else f"Resolve both Black-Stone Castle and Giant Ant Warrens & Cube first ({sess.slice2_resolved_count()}/2).",
                    variant="primary",
                )
            )

    elif loc == "loc.bmnw.ant_warrens_2401":
        if not st.warrens_2401_surveyed:
            actions.append(
                _btn(
                    "nw:2401:survey",
                    "Survey the Half-Mile River-Valley Ant Warrens",
                    "survey_ant_warrens_2401",
                    detail="Map the 300-ant foraging lines and confirm the exact 1-in-20 luminescent Viz egg ratio (+12,000 XP).",
                    variant="primary",
                )
            )
        if st.warrens_2401_surveyed:
            if st.warren_view == "river_valley":
                actions.append(
                    _btn(
                        "nw:2401:enter_chamber",
                        "Descend Into the Queen's Chamber & Buried 10'×10'×10' Cube",
                        "toggle_warren_view_2401",
                        params={"view": "queens_chamber"},
                        detail="Follow the brood gallery underground to the subterranean chamber built around the unopened black cube.",
                        category="chamber",
                        variant="primary",
                    )
                )
            else:
                actions.append(
                    _btn(
                        "nw:2401:return_valley",
                        "Climb Back to the Half-Mile River-Valley Overlook",
                        "toggle_warren_view_2401",
                        params={"view": "river_valley"},
                        detail="Return to fresh air above the red-clay earthen ant mounds.",
                        category="chamber",
                    )
                )
        if st.warrens_2401_queen_outcome == "unresolved":
            actions.append(
                _btn(
                    "nw:2401:cull_pollen",
                    "Mask Scent & Cull 60 Ant Eggs (1-in-20 → +3 Viz, Noncombat)",
                    "cull_ant_eggs_pollen_2401",
                    detail="Slip past the 300 giant ants (enhanced with Pixie Pollen-Musk) to harvest 60 eggs (+38,000 XP, +450–500 gp, +3 Shared Viz).",
                    variant="primary",
                )
            )
            actions.append(
                _btn(
                    "nw:2401:fight_queen",
                    "Storm the Queen's Chamber & Brood Guards (Combat)",
                    "start_tactical_combat",
                    params={"encounter_id": "encounter.bmnw.2401_ant_queen_chamber"},
                    detail="Tactical battle vs. Huge Giant Ant Queen, 2× Ankheg Acid Soldiers & 2× Giant Scorpion Guards (+38,000 XP, +550 gp, +3 Shared Viz).",
                    variant="combat",
                )
            )
        if st.warrens_2401_queen_outcome != "unresolved" and st.cube_2401_outcome == "unresolved":
            actions.append(
                _btn(
                    "nw:2401:assay_cube",
                    "Assay the Buried 10'×10'×10' Cube Door Without Breaking Seal (Noncombat)",
                    "assay_buried_cube_sealed_2401",
                    detail="Record rubbings for the Viz Club and siphon +2 Shared Viz from the outer star-fallen seam (+26,000 XP, +400 gp).",
                    category="chamber",
                    variant="primary",
                )
            )
            actions.append(
                _btn(
                    "nw:2401:fight_sentinel",
                    "Unlatch the Buried Cube Door & Face the Threshold Sentinel (Combat)",
                    "start_tactical_combat",
                    params={"encounter_id": "encounter.bmnw.2401_cube_sentinel"},
                    detail="Tactical climax vs. the Ancient Black-Stone Golem (Magic Resistance, Force Bolt, Slow) guarding the prism niche (+26,000 XP, +700 gp, +2 Shared Viz).",
                    category="chamber",
                    variant="combat",
                )
            )

    # 3. Travel routes from current location
    for (orig, dest), (rounds, charter_gp, hexes) in sorted(TRAVEL_MATRIX.items()):
        if orig != loc:
            continue
        if dest in SLICE2_LOCATIONS and not st.slice2_unlocked:
            continue
        hours = max(1, rounds // ROUNDS_PER_HOUR)
        hex_label = "1 hex" if hexes == 1 else f"{hexes} hexes"
        can_pay = st.party_gp >= charter_gp
        routes.append(
            _btn(
                f"nw:travel:{dest}",
                f"Travel to {LOCATIONS_NAME[dest]}",
                "travel_to",
                params={"destination": dest},
                detail=f"{hours} hr ({hex_label})",
                enabled=can_pay,
                reason=None if can_pay else f"Requires {charter_gp} gp.",
                category="travel",
                variant="travel",
            )
        )

    # 4. Rest controls
    actions.append(
        _btn(
            "nw:rest:short",
            "Short Rest (1 hr)",
            "rest",
            params={"kind": "short"},
            detail="Recover Short Rest class resources (1 hour committed campaign time).",
            category="rest",
        )
    )
    if loc == "loc.bmnw.crimson_hills_2306":
        can_long = st.ravine_2306_scouted or st.ravine_2306_outcome != "unresolved"
        actions.append(
            _btn(
                "nw:rest:long",
                "Rest at Crimson Hills Ridge Camp (8 hr)",
                "rest",
                params={"kind": "long"},
                detail="Fortified Long Rest beside Halvdan's watch-fires (consumes 1 day rations).",
                enabled=can_long,
                reason=None if can_long else "Scout or relieve the ravine encirclement first.",
                category="rest",
            )
        )
    return actions, routes


def _build_northeast_wilds_view_dict(
    res: ArcSharedResources,
    sess: NortheastWildsSession,
    messages: list[str],
) -> dict[str, Any]:
    st = sess.state
    lun = sess.lunar()
    actions, routes = _build_actions_and_routes(sess)

    factions: list[dict[str, Any]] = []
    for fid in (
        "faction.bm.vasans",
        "faction.bm.rangers",
        "faction.bm.ostrobards",
        "faction.bm.raven",
        "faction.bm.greywood_court",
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
    for kid, decl in NORTHEAST_WILDS_KNOWLEDGE.items():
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
    for cid, cspec in NORTHEAST_WILDS_K3_CLOCKS.items():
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
        cat2 = load_catalog("blackmarsh_northeast_wilds_slice2", approved=True)
        ending_text = {a.id: a.text for a in cat2.assets}["bmnw2.ending.chronicle"]
    elif st.slice1_warrant_sealed and st.location_id == "loc.bmnw.crimson_hills_2306":
        cat1 = load_catalog("blackmarsh_northeast_wilds_slice1", approved=True)
        ending_text = {a.id: a.text for a in cat1.assets}["bmnw1.ending.warrant"]

    title = (
        "Northeast Wilds & Crimson Hills"
        if st.slice2_unlocked
        else "Crimson Hills & Canopy Wilds — Besieged Ravine & Pixie Village"
    )
    rumor18_entry = st.k1_factions.knowledge.get("rumor.bm.18")
    return {
        "slice": "slice2" if st.slice2_unlocked else "slice1",
        "title": title,
        "location_id": st.location_id,
        "location_name": sess.current_location_name(),
        "hex_code": LOCATIONS_HEX[st.location_id],
        "warren_view": st.warren_view,
        "description": current_description(sess),
        "scene_url": current_scene_url(sess),
        "map_url": NORTHEAST_WILDS_MAP_URL,
        "portraits": _portraits_for_location(sess),
        "party_xp": int(st.party_xp),
        "party_gp": int(st.party_gp),
        "elapsed_rounds": int(st.elapsed_rounds),
        "rations_days": int(st.rations_days),
        "campaign_day": int(lun.campaign_day),
        "lunar_phase": lun.phase_label,
        "lunar_illumination_pct": int(lun.illumination_pct),
        "is_full_moon": bool(lun.is_full_moon),
        "days_until_full_moon": int(lun.days_until_full_moon),
        "viz_total": int(st.viz_ledger.total_viz),
        "ant_eggs_sorted": int(st.warrens_2401_eggs_sorted),
        "ant_egg_viz_yielded": int(st.warrens_2401_egg_viz_yielded),
        "rumor18_refuted": bool(rumor18_entry and rumor18_entry.status == "refuted_false"),
        "pixie_pollen_musk_owned": bool(st.pixie_pollen_musk_owned),
        "castle_raven_log_recovered": bool(st.castle_2201_raven_log_recovered),
        "castle_stone_linked": bool(st.castle_2201_stone_linked),
        "supply_stock": {k: int(v) for k, v in sorted(st.supply_stock.items())},
        "moon_salts_armed": bool(st.moon_salts_armed),
        "pixie_bells_armed": bool(st.pixie_bells_armed),
        "ant_balm_armed": bool(st.ant_balm_armed),
        "cold_iron_pitch_armed": bool(st.cold_iron_pitch_armed),
        "site_status": sess.site_status_ledger(),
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


class NortheastWildsArcAdapter:
    """RegionalArcAdapter for Blackmarsh — Northeast Wilds & Crimson Hills (L7–11)."""

    descriptor = ArcAdapterDescriptor(
        arc="northeast_wilds",
        supported_slices=("slice1", "slice2"),
        entry_methods=("enter_northeast_wilds", "advance_northeast_wilds_slice2"),
        slice2_advance_methods=("advance_northeast_wilds_slice2",),
        combat_launch_method="start_tactical_combat",
        allowed_methods_by_slice={
            "slice1": NORTHEAST_WILDS_SLICE1_METHODS,
            "slice2": NORTHEAST_WILDS_ALLOWED_METHODS,
        },
    )

    def enter(
        self,
        snapshot: ArcSliceSnapshot,
        resources: ArcSharedResources,
        request: ArcEntryRequest,
    ) -> ArcEntryOutcome:
        reject_destructive_params(request.params, arc="northeast_wilds", method=request.method)
        parsed = validate_typed_params(_EntryParams, request.params, arc="northeast_wilds", method=request.method)
        req_slice: ArcSlice = (
            "slice2"
            if request.advance_slice2 or request.method == "advance_northeast_wilds_slice2"
            else (parsed.slice or request.requested_slice or "slice1")
        )
        res = resources.clone()
        existing = _load_nw_from_resources(snapshot, res)

        transition: ArcEntryTransition
        if existing is None:
            sess = _create_fresh_nw_from_resources(res, req_slice)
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
        k1, k3 = _merged_northeast_wilds_ledgers(res, sess)
        staged = ArcSliceSnapshot(
            arc="northeast_wilds",
            slice=effective_slice,
            snapshot_json=dump_northeast_wilds_session(sess),
            messages=[note],
        )
        return ArcEntryOutcome(
            arc="northeast_wilds",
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
                arc="northeast_wilds",
                present=False,
                effective_slice=None,
                staged_snapshot=snapshot.model_copy(deep=True),
                messages=[],
            )
        res = resources.clone()
        sess = _load_nw_from_resources(snapshot, res)
        assert sess is not None
        effective_slice: ArcSlice = "slice2" if sess.state.slice2_unlocked else "slice1"
        k1, k3 = _merged_northeast_wilds_ledgers(res, sess)
        staged = ArcSliceSnapshot(
            arc="northeast_wilds",
            slice=effective_slice,
            snapshot_json=dump_northeast_wilds_session(sess),
            messages=list(snapshot.messages) or [current_description(sess)],
        )
        return ArcResumeOutcome(
            arc="northeast_wilds",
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
        reject_destructive_params(request.params, arc="northeast_wilds", method=request.method)
        method = request.method
        cur_slice = snapshot.slice or "slice1"
        allowed = (
            NORTHEAST_WILDS_ALLOWED_METHODS
            if cur_slice == "slice2"
            else NORTHEAST_WILDS_SLICE1_METHODS
        )
        if method not in allowed:
            raise ArcUnknownCommandError(
                f"unknown_northeast_wilds_command:{method}",
                code="unknown_northeast_wilds_command",
                arc="northeast_wilds",
                method=method,
            )
        schema = _COMMAND_SCHEMAS[method]
        parsed = validate_typed_params(schema, request.params, arc="northeast_wilds", method=method)
        return ValidatedArcCommand(
            arc="northeast_wilds",
            method=method,
            canonical_method=method,
            params=parsed.model_dump(mode="python"),
            hub_hook=request.hub_hook,
            is_combat_launch=(method == "start_tactical_combat"),
            is_slice_advance=(method == "seal_slice1_warrant_2306"),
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
                arc="northeast_wilds",
                method=request.method,
                activate_arc=True,
                staged_snapshot=setup_out.staged_snapshot,
                resource_delta=setup_out.resource_delta,
                combat_setup=setup_out.combat_setup,
                messages=setup_out.messages,
            )

        res = resources.clone()
        sess = _load_nw_from_resources(snapshot, res)
        if sess is None:
            sess = _create_fresh_nw_from_resources(res, "slice1")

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
            elif method == "buy_field_supply":
                note = sess.buy_field_supply(str(params["item_id"]))
            elif method == "arm_tactical_prep":
                note = sess.arm_tactical_prep(str(params["item_id"]))
            elif method == "scout_crimson_ravine_2306":
                note = sess.scout_crimson_ravine_2306()
            elif method == "parley_ravine_escape_2306":
                note = sess.parley_ravine_escape_2306()
            elif method == "seal_slice1_warrant_2306":
                note = sess.seal_slice1_warrant_2306()
            elif method == "observe_pixie_village_2203":
                note = sess.observe_pixie_village_2203()
            elif method == "play_pixie_riddles_2203":
                note = sess.play_pixie_riddles_2203()
            elif method == "inspect_black_stone_castle_2201":
                note = sess.inspect_black_stone_castle_2201()
            elif method == "wait_for_full_moon_2201":
                note = sess.wait_for_full_moon_2201()
            elif method == "consecrate_black_stone_castle_2201":
                note = sess.consecrate_black_stone_castle_2201()
            elif method == "toggle_warren_view_2401":
                note = sess.toggle_warren_view_2401(params["view"])
            elif method == "survey_ant_warrens_2401":
                note = sess.survey_ant_warrens_2401()
            elif method == "cull_ant_eggs_pollen_2401":
                note = sess.cull_ant_eggs_pollen_2401()
            elif method == "assay_buried_cube_sealed_2401":
                note = sess.assay_buried_cube_sealed_2401()
            elif method == "debrief_northeast_wilds":
                note = sess.debrief_northeast_wilds()
        except (ValueError, KeyError) as exc:
            raise ArcTransitionRejectedError(str(exc), arc="northeast_wilds", method=request.method) from exc

        effective_slice: ArcSlice = "slice2" if sess.state.slice2_unlocked else "slice1"
        messages = [note] if note else [current_description(sess)]
        xp_delta = max(0, int(sess.state.party_xp) - int(xp_before))
        gp_delta = int(sess.state.party_gp) - int(gp_before)
        rounds_delta = max(0, int(sess.state.elapsed_rounds) - int(rounds_before))
        k1, k3 = _merged_northeast_wilds_ledgers(res, sess)

        staged = ArcSliceSnapshot(
            arc="northeast_wilds",
            slice=effective_slice,
            snapshot_json=dump_northeast_wilds_session(sess),
            messages=messages,
        )
        return ArcCommandOutcome(
            arc="northeast_wilds",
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
        sess = _load_nw_from_resources(snapshot, res) if snapshot.snapshot_json else None
        in_slice2 = (
            snapshot.slice == "slice2" or (sess is not None and sess.state.slice2_unlocked)
        ) and bool(snapshot.snapshot_json)

        available_options: list[ArcProjectedOption] = []
        if not in_slice2:
            available_options.append(
                ArcProjectedOption(
                    id="blackmarsh_northeast_wilds_slice1",
                    arc="northeast_wilds",
                    slice="slice1",
                    title="Crimson Hills & Canopy Wilds — Besieged Ravine & Pixie Village",
                    subtitle="Trapped Castle Taldane berserkers vs. Bloodcrusher orcs, refuting Rumor 18 & 85 canopy pixies",
                    level_band=[7, 9],
                    map_url=NORTHEAST_WILDS_MAP_URL,
                    started=(snapshot.slice == "slice1" and bool(snapshot.snapshot_json)),
                    active=(request.active_arc == "northeast_wilds" and snapshot.slice == "slice1"),
                    launch_intent=ArcLaunchIntentSpec(
                        arc="hub",
                        method="enter_northeast_wilds",
                        params={"slice": "slice1"},
                    ),
                )
            )
        available_options.append(
            ArcProjectedOption(
                id="blackmarsh_northeast_wilds_slice2",
                arc="northeast_wilds",
                slice="slice2",
                title="Far Northeast Wilds — Cursed Black-Stone Castle & Giant Ant Warrens",
                subtitle="Full-Moon Raven curse ruins, 300 giant ants with 1-in-20 Viz eggs & the buried 10'×10'×10' cube",
                level_band=[9, 11],
                map_url=NORTHEAST_WILDS_SLICE2_MAP_URL,
                started=in_slice2,
                active=(request.active_arc == "northeast_wilds" and snapshot.slice == "slice2"),
                launch_intent=ArcLaunchIntentSpec(
                    arc="hub",
                    method="enter_northeast_wilds",
                    params={"slice": "slice2"},
                ),
            )
        )

        hub_hooks: list[ArcProjectedAction] = []
        if request.campaign_mode == "explore" and request.active_arc == "none" and request.at_castle_hub:
            nw_slice: ArcSlice = snapshot.slice if snapshot.slice in VALID_NORTHEAST_WILDS_SLICES else "slice1"
            resume_part = "Crimson Hills & Pixie Village" if nw_slice == "slice1" else "Black-Stone Castle & Ant Warrens"
            hub_hooks.append(
                ArcProjectedAction(
                    id="hub:northeast_wilds:enter",
                    label=(
                        f"Northeast Wilds & Crimson Hills (Resume — {resume_part})"
                        if snapshot.snapshot_json
                        else "Northeast Wilds & Crimson Hills (Levels 7–11)"
                    ),
                    detail=(
                        "Relieve Castle Taldane's 15 berserkers in the Crimson Hills (closing Rumor 18), "
                        "parley with 85 canopy pixies, break the Full-Moon Black-Stone Castle curse & explore the Giant Ant Warrens' buried cube."
                    ),
                    arc="hub",
                    method="enter_northeast_wilds",
                    params={"slice": nw_slice},
                    variant="travel",
                )
            )

        arc_view = _build_northeast_wilds_view_dict(res, sess, list(snapshot.messages)) if sess is not None else None
        return ArcProjectionOutcome(
            arc="northeast_wilds",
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
        sess = _load_nw_from_resources(snapshot, res)
        if sess is None:
            sess = _create_fresh_nw_from_resources(res, "slice1")
        effective_slice: ArcSlice = "slice2" if sess.state.slice2_unlocked else "slice1"

        enc_id = request.encounter_id
        spec = ENCOUNTER_SPECS.get(enc_id)
        if spec is None:
            raise ArcTransitionRejectedError(
                f"unknown_northeast_wilds_encounter:{enc_id}",
                code="unknown_northeast_wilds_encounter",
                arc="northeast_wilds",
                method="start_tactical_combat",
            )
        if enc_id == "encounter.bmnw.2201_cursed_castle_fullmoon" and not sess.lunar().is_full_moon:
            raise ArcTransitionRejectedError(
                "full_moon_required_at_black_stone_castle_2201",
                code="full_moon_required",
                arc="northeast_wilds",
                method="start_tactical_combat",
            )
        if enc_id == "encounter.bmnw.2401_cube_sentinel" and sess.state.warrens_2401_queen_outcome == "unresolved":
            raise ArcTransitionRejectedError(
                "reach_queens_chamber_before_testing_buried_cube",
                code="queens_chamber_required",
                arc="northeast_wilds",
                method="start_tactical_combat",
            )

        combatant_specs = [
            ArcCombatantSpec(actor_id=eid, name=ename, creature_ref=cref)
            for eid, ename, cref in spec["enemies"]
        ]

        consumed = sess.consume_armed_preps()
        prep = ArcNortheastWildsPrepConfig(**consumed)
        extra_logs: list[tuple[str, str, str]] = []
        if consumed["moon_salts_active"]:
            extra_logs.append(
                ("buff", "Consecrated Moon-Ward Salts", "Blessed silver salts grant Necrotic Resistance and Advantage vs Undead Horrific Visage!")
            )
        if consumed["pixie_bells_active"]:
            extra_logs.append(
                ("buff", "Silvered Bells & Honey-Cakes", "Silver chimes grant +1 AC and protect against Fey Enchanting Bow charm!")
            )
        if consumed["ant_balm_active"]:
            extra_logs.append(
                ("buff", "Formic-Proof Chalk & Lye Balm", "Alkali balm grants Acid Resistance and +1 weapon attack & damage!")
            )
        if consumed["cold_iron_pitch_active"]:
            extra_logs.append(
                ("buff", "Pitch-Soaked Torch Bundle", "Blazing pitch-brands add +1d6 Fire damage on weapon hits!")
            )

        msg = f"Engaged {spec['title']}!"
        staged = ArcSliceSnapshot(
            arc="northeast_wilds",
            slice=effective_slice,
            snapshot_json=dump_northeast_wilds_session(sess),
            messages=[msg],
        )
        k1, k3 = _merged_northeast_wilds_ledgers(res, sess)
        return ArcCombatSetupOutcome(
            arc="northeast_wilds",
            activate_arc=True,
            staged_snapshot=staged,
            resource_delta=ArcResourceDelta(sync_gold=True, k1_factions=k1, k3_travel=k3),
            combat_setup=ArcCombatSetup(
                arc="northeast_wilds",
                encounter_id=enc_id,
                title=str(spec["title"]),
                combatant_specs=combatant_specs,
                can_withdraw=True,
                northeast_wilds_prep=prep,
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
                arc="northeast_wilds",
                slice=snapshot.slice,
                snapshot_json=snapshot.snapshot_json,
                messages=[note],
            )
            return ArcSettlementOutcome(
                arc="northeast_wilds",
                outcome_kind="defeat",
                staged_snapshot=staged,
                resource_delta=ArcResourceDelta(recover_all_downed_to_1hp=True),
                messages=[note],
            )

        res = resources.clone()
        sess = _load_nw_from_resources(snapshot, res)
        if sess is None:
            note = f"Victory in {result.title}!"
            return ArcSettlementOutcome(
                arc="northeast_wilds",
                outcome_kind="victory",
                staged_snapshot=ArcSliceSnapshot(
                    arc="northeast_wilds",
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
        nw_note = settle_northeast_wilds_victory(sess, result.encounter_id)
        # Read after settlement: winning here may itself unlock Slice 2.
        effective_slice: ArcSlice = "slice2" if sess.state.slice2_unlocked else "slice1"
        messages = [f"Victory in {result.title}!", nw_note]
        xp_delta = max(0, int(sess.state.party_xp) - int(xp_before))
        gp_delta = int(sess.state.party_gp) - int(gp_before)
        rounds_delta = max(0, int(sess.state.elapsed_rounds) - int(rounds_before))
        k1, k3 = _merged_northeast_wilds_ledgers(res, sess)

        staged = ArcSliceSnapshot(
            arc="northeast_wilds",
            slice=effective_slice,
            snapshot_json=dump_northeast_wilds_session(sess),
            messages=messages,
        )
        return ArcSettlementOutcome(
            arc="northeast_wilds",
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
                arc="northeast_wilds",
                method="retreat",
            )
        note = f"Withdrew from {result.title} back to the trail."
        staged = ArcSliceSnapshot(
            arc="northeast_wilds",
            slice=snapshot.slice,
            snapshot_json=snapshot.snapshot_json,
            messages=[note],
        )
        return ArcSettlementOutcome(
            arc="northeast_wilds",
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
                arc="northeast_wilds",
                method="accept_defeat",
            )
        if not all_players_downed:
            raise ArcTransitionRejectedError(
                "party_still_standing",
                code="party_still_standing",
                arc="northeast_wilds",
                method="accept_defeat",
            )
        note = f"Conceded {result.title}. The party regroups at the Crimson Hills spur."
        staged = ArcSliceSnapshot(
            arc="northeast_wilds",
            slice=snapshot.slice,
            snapshot_json=snapshot.snapshot_json,
            messages=[note],
        )
        return ArcSettlementOutcome(
            arc="northeast_wilds",
            outcome_kind="concede",
            staged_snapshot=staged,
            resource_delta=ArcResourceDelta(recover_all_downed_to_1hp=True),
            messages=[note],
        )


def build_northeast_wilds_adapter() -> NortheastWildsArcAdapter:
    return NortheastWildsArcAdapter()
