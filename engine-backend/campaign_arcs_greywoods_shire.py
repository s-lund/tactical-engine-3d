"""Campaign integration adapter for Blackmarsh — Greywoods, Stardell Falls & the Halfling Shire (L5–9).

Implements ``GreywoodsShireArcAdapter`` (factory ``build_greywoods_shire_adapter()``)
conforming to ``campaign_arc_contract.RegionalArcAdapter`` with zero direct storage
commits and zero imports from ``campaign_arcs``.

Covers all 6 hexes from Robert S. Conley's *Blackmarsh* (CC BY 4.0,
``Blackmarsh_Ver_11.rtf.txt``) across two slices delivered together:
- Slice 1 — Halfling Shire & Retired Rangers (L5→L7, 66,000 party XP):
  ``0610`` Greenton & Sack Market (Ealdorman Paddock Ryburn & Sheriff Barris Ironoak),
  ``0409`` Strangeholms (Mayor Holbein Redleaf the painter, tied to ``0309``),
  ``0608`` Ashdown (Councilor Neera Dane & retired Rangers, tied to ``0407``).
- Slice 2 — Greywoods, Stardell Falls & Rednut River (L7→L9, 100,000 party XP; 166,000 total):
  ``0804`` Stardell Falls (King Nilal & Lady Aerindel, 40-ft Viz waterfall, twin grey-stone
  towers & rock-carved Silvanus temple behind the falls; refutes Rumor 04),
  ``0605`` Planar Fire Breach (closes Rumor 03 TRUE),
  ``0302`` Rednut River Snake Dens.

Rules authority: ``rules/SRD_CC_v5.2.pdf`` exclusively (see repo-root ``NOTICE``).
"""
from __future__ import annotations

import json
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

from adventure.greywoods_shire_operations import (
    GREYWOODS_SHIRE_FACTIONS,
    GREYWOODS_SHIRE_K3_CLOCKS,
    GREYWOODS_SHIRE_KNOWLEDGE,
    GREYWOODS_SHIRE_LARGE_FORCES,
    GREYWOODS_SHIRE_SUPPLY_CATALOG,
    LOCATIONS_HEX,
    LOCATIONS_NAME,
    TRAVEL_MATRIX,
    GreywoodsShireSession,
    hear_shire_gossip,
)
from adventure.k1_factions import (
    BLACKMARSH_ALL_FACTIONS,
    BLACKMARSH_ALL_KNOWLEDGE,
    BLACKMARSH_FACTIONS,
    BLACKMARSH_GREYWOODS_SHIRE_FACTIONS,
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
    TravelLedgerState,
    initialize_travel_ledger,
)
from adventure.loader import load_catalog_fast as load_catalog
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
    ArcGreywoodsShirePrepConfig,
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
    StrictStr,
    ValidatedArcCommand,
    reject_destructive_params,
    validate_typed_params,
)
from models import Unit, Vec3
from srd.creatures_borders import BordersBlock, apply_borders_block
from srd.creatures_greywoods_shire import (
    GREYWOODS_SHIRE_SPRITE_KINDS,
    GreywoodsShireBlock,
    apply_greywoods_shire_block,
    resolve_greywoods_shire_creature,
)
from srd.creatures_ostrobard import OstrobardBlock, apply_ostrobard_block
from srd.creatures_southern_frontier import SouthernFrontierBlock, apply_southern_frontier_block

GREYWOODS_SHIRE_MAP_URL = "/assets/scenes/blackmarsh_greywoods_shire/greywoods_shire_map-v1.png"
GREYWOODS_SHIRE_SLICE2_MAP_URL = "/assets/scenes/blackmarsh_greywoods_shire/stardell_falls_0804-v1.png"

GREYWOODS_SHIRE_SCENES: dict[str, str] = {
    "loc.bmgw.greenton_sack_0610": "/assets/scenes/blackmarsh_greywoods_shire/greenton_sack_0610-v1.png",
    "loc.bmgw.strangeholms_0409": "/assets/scenes/blackmarsh_greywoods_shire/strangeholms_0409-v1.png",
    "loc.bmgw.ashdown_0608": "/assets/scenes/blackmarsh_greywoods_shire/ashdown_0608-v1.png",
    "loc.bmgw.stardell_falls_0804": "/assets/scenes/blackmarsh_greywoods_shire/stardell_falls_0804-v1.png",
    "loc.bmgw.stardell_falls_0804:temple": "/assets/scenes/blackmarsh_greywoods_shire/silvanus_temple_falls_0804-v1.png",
    "loc.bmgw.planar_fire_breach_0605": "/assets/scenes/blackmarsh_greywoods_shire/planar_fire_breach_0605-v1.png",
    "loc.bmgw.rednut_snake_dens_0302": "/assets/scenes/blackmarsh_greywoods_shire/rednut_snake_dens_0302-v1.png",
}

GREYWOODS_SHIRE_LOCATION_TEXT: dict[str, tuple[str, str]] = {
    "loc.bmgw.greenton_sack_0610": ("blackmarsh_greywoods_shire_slice1", "bmgw1.loc.greenton_sack_0610"),
    "loc.bmgw.strangeholms_0409": ("blackmarsh_greywoods_shire_slice1", "bmgw1.loc.strangeholms_0409"),
    "loc.bmgw.ashdown_0608": ("blackmarsh_greywoods_shire_slice1", "bmgw1.loc.ashdown_0608"),
    "loc.bmgw.stardell_falls_0804": ("blackmarsh_greywoods_shire_slice2", "bmgw2.loc.stardell_falls_0804"),
    "loc.bmgw.planar_fire_breach_0605": ("blackmarsh_greywoods_shire_slice2", "bmgw2.loc.planar_fire_breach_0605"),
    "loc.bmgw.rednut_snake_dens_0302": ("blackmarsh_greywoods_shire_slice2", "bmgw2.loc.rednut_snake_dens_0302"),
}

GREYWOODS_SHIRE_PORTRAITS: dict[str, tuple[str, str, str]] = {
    "ealdorman_paddock": (
        "Ealdorman Paddock Ryburn",
        "Ruler of Greenton & Newcombe Shire",
        "/assets/sprites/portraits/ealdorman_paddock/ealdorman_paddock_portrait.png",
    ),
    "sheriff_barris_ironoak": (
        "Sheriff Barris Ironoak",
        "Captain of Sack Market Constables",
        "/assets/sprites/portraits/sheriff_barris_ironoak/sheriff_barris_ironoak_portrait.png",
    ),
    "mayor_holbein_redleaf": (
        "Mayor Holbein Redleaf",
        "Strangeholms Mayor & Painter",
        "/assets/sprites/portraits/mayor_holbein_redleaf/mayor_holbein_redleaf_portrait.png",
    ),
    "councilor_neera_dane": (
        "Councilor Neera Dane",
        "Retired Ranger Captain of Ashdown",
        "/assets/sprites/portraits/councilor_neera_dane/councilor_neera_dane_portrait.png",
    ),
    "king_nilal": (
        "King Nilal",
        "Elven King of Stardell Falls",
        "/assets/sprites/portraits/king_nilal/king_nilal_portrait.png",
    ),
    "lady_aerindel": (
        "Lady Aerindel",
        "Elven Queen of Stardell Falls",
        "/assets/sprites/portraits/lady_aerindel/lady_aerindel_portrait.png",
    ),
    "fire_elemental": (
        "Breach Fire Elemental",
        "Planar Flame Demon",
        "/assets/sprites/portraits/fire_elemental/fire_elemental_portrait.png",
    ),
    "salamander": (
        "Planar Salamander",
        "Flame-Spear Vanguard",
        "/assets/sprites/portraits/salamander/salamander_portrait.png",
    ),
    "giant_constrictor_snake": (
        "Giant Constrictor Snake",
        "Rednut River Brood Alpha",
        "/assets/sprites/portraits/giant_constrictor_snake/giant_constrictor_snake_portrait.png",
    ),
}

ENCOUNTER_SPECS: dict[str, dict[str, Any]] = {
    "encounter.bmgw.0610_sack_extortion": {
        "title": "Sack Market Extortion Ring",
        "location": "loc.bmgw.greenton_sack_0610",
        "enemies": [
            ("bmgw_sack_cap", "Rogue Toll-Captain", "greywoods_shire:bandit_captain"),
            ("bmgw_sack_thug_1", "Woolsack Bruiser", "greywoods_shire:pirate"),
            ("bmgw_sack_thug_2", "Woolsack Bruiser", "greywoods_shire:pirate"),
        ],
    },
    "encounter.bmgw.0409_strangeholms_oozes": {
        "title": "Escaped Wizard's Keep Oozes on Holms Ridge",
        "location": "loc.bmgw.strangeholms_0409",
        "enemies": [
            ("bmgw_ooze_jelly_1", "Creeping Ochre Jelly", "greywoods_shire:ochre_jelly"),
            ("bmgw_ooze_jelly_2", "Hillside Ochre Jelly", "greywoods_shire:ochre_jelly"),
            ("bmgw_ooze_pudding", "Keep Straggler Black Pudding", "greywoods_shire:black_pudding"),
        ],
    },
    "encounter.bmgw.0608_ashdown_creek": {
        "title": "Ashdown Timber-Ford Serpent Ambush",
        "location": "loc.bmgw.ashdown_0608",
        "enemies": [
            ("bmgw_creek_constrictor", "Creek Giant Constrictor", "greywoods_shire:giant_constrictor_snake"),
            ("bmgw_creek_viper_1", "Rednut Venomous Viper", "greywoods_shire:giant_venomous_snake"),
            ("bmgw_creek_viper_2", "Rednut Venomous Viper", "greywoods_shire:giant_venomous_snake"),
        ],
    },
    "encounter.bmgw.0605_planar_fire_breach": {
        "title": "Greywoods Planar Fire Breach Vanguard",
        "location": "loc.bmgw.planar_fire_breach_0605",
        "enemies": [
            ("bmgw_fire_elem_1", "Breach Fire Elemental", "greywoods_shire:fire_elemental"),
            ("bmgw_fire_elem_2", "Rift Fire Elemental", "greywoods_shire:fire_elemental"),
            ("bmgw_salamander_1", "Planar Salamander", "greywoods_shire:salamander"),
        ],
    },
    "encounter.bmgw.0302_rednut_snakes": {
        "title": "Rednut River Snake Dens & Swooping Griffon",
        "location": "loc.bmgw.rednut_snake_dens_0302",
        "enemies": [
            ("bmgw_rednut_constrictor_1", "River-Bend Constrictor Alpha", "greywoods_shire:giant_constrictor_snake"),
            ("bmgw_rednut_constrictor_2", "Mudbank Giant Constrictor", "greywoods_shire:giant_constrictor_snake"),
            ("bmgw_rednut_swarm_1", "Venomous Snake Swarm", "greywoods_shire:swarm_of_venomous_snakes"),
            ("bmgw_rednut_swarm_2", "Venomous Snake Swarm", "greywoods_shire:swarm_of_venomous_snakes"),
            ("bmgw_rednut_griffon", "Rednut Swooping Griffon", "greywoods_shire:griffon"),
        ],
    },
}

VALID_GREYWOODS_SHIRE_SLICES: frozenset[str] = frozenset({"slice1", "slice2"})
GREYWOODS_SHIRE_SLICE1_METHODS: frozenset[str] = frozenset(
    {
        "travel_to",
        "rest",
        "brief_greenton_0610",
        "mediate_sack_market_0610",
        "buy_shire_supply",
        "arm_tactical_prep",
        "seal_slice1_warrant_0610",
        "consult_holbein_0409",
        "seal_strangeholms_seepage_0409",
        "deliver_holbein_stardell_sketches_0409",
        "brief_ashdown_0608",
        "muster_ashdown_watch_0608",
        "start_tactical_combat",
    }
)
GREYWOODS_SHIRE_SLICE2_ONLY_METHODS: frozenset[str] = frozenset(
    {
        "debrief_greywoods_shire",
        "toggle_stardell_view_0804",
        "audience_stardell_court_0804",
        "claim_silvanus_zenith_blessing_0804",
        "seal_stardell_viz_pact_0804",
        "scout_planar_breach_0605",
        "seal_planar_breach_sluice_0605",
        "survey_rednut_dens_0302",
        "guide_rednut_convoy_0302",
    }
)
GREYWOODS_SHIRE_ALLOWED_METHODS: frozenset[str] = (
    GREYWOODS_SHIRE_SLICE1_METHODS | GREYWOODS_SHIRE_SLICE2_ONLY_METHODS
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


class _StardellViewParams(_StrictParams):
    view: Literal["towers_and_falls", "temple_behind_falls"] = "temple_behind_falls"


class _CombatParams(_StrictParams):
    encounter_id: StrictStr = Field(min_length=1)


_COMMAND_SCHEMAS: dict[str, type[BaseModel]] = {
    "travel_to": _TravelParams,
    "rest": _RestParams,
    "brief_greenton_0610": _EmptyParams,
    "mediate_sack_market_0610": _EmptyParams,
    "buy_shire_supply": _ItemParams,
    "arm_tactical_prep": _ItemParams,
    "seal_slice1_warrant_0610": _EmptyParams,
    "debrief_greywoods_shire": _EmptyParams,
    "consult_holbein_0409": _EmptyParams,
    "seal_strangeholms_seepage_0409": _EmptyParams,
    "deliver_holbein_stardell_sketches_0409": _EmptyParams,
    "brief_ashdown_0608": _EmptyParams,
    "muster_ashdown_watch_0608": _EmptyParams,
    "toggle_stardell_view_0804": _StardellViewParams,
    "audience_stardell_court_0804": _EmptyParams,
    "claim_silvanus_zenith_blessing_0804": _EmptyParams,
    "seal_stardell_viz_pact_0804": _EmptyParams,
    "scout_planar_breach_0605": _EmptyParams,
    "seal_planar_breach_sluice_0605": _EmptyParams,
    "survey_rednut_dens_0302": _EmptyParams,
    "guide_rednut_convoy_0302": _EmptyParams,
    "start_tactical_combat": _CombatParams,
}


# ---------------------------------------------------------------------------
# Helpers & Enemy Spawning
# ---------------------------------------------------------------------------


def spawn_greywoods_shire_unit(actor_id: str, name: str, creature_id: str, x: int, y: int) -> Unit:
    """Spawn a live 3D tactical Unit for any Greywoods & Halfling Shire creature."""
    block = resolve_greywoods_shire_creature(creature_id)
    kind = GREYWOODS_SHIRE_SPRITE_KINDS[creature_id]
    unit = Unit(
        id=actor_id,
        name=name,
        kind=kind,  # type: ignore[arg-type]
        controller="ai",
        position=Vec3(x=x, y=y, z=0),
        facing="S",
    )
    if isinstance(block, GreywoodsShireBlock):
        apply_greywoods_shire_block(unit, block)
    elif isinstance(block, BordersBlock):
        apply_borders_block(unit, block)
    elif isinstance(block, OstrobardBlock):
        apply_ostrobard_block(unit, block)
    elif isinstance(block, SouthernFrontierBlock):
        apply_southern_frontier_block(unit, block)
    return unit


def dump_greywoods_shire_session(sess: GreywoodsShireSession) -> str:
    return json.dumps(sess.state.model_dump(mode="python"), sort_keys=True)


def current_description(sess: GreywoodsShireSession) -> str:
    loc = sess.state.location_id
    if loc == "loc.bmgw.stardell_falls_0804" and sess.state.stardell_view == "temple_behind_falls":
        cat = load_catalog("blackmarsh_greywoods_shire_slice2", approved=True)
        by_id = {asset.id: asset.text for asset in cat.assets}
        return by_id["bmgw2.loc.silvanus_temple_0804"]
    cat_id, text_id = GREYWOODS_SHIRE_LOCATION_TEXT.get(
        loc, ("blackmarsh_greywoods_shire_slice1", "bmgw1.loc.greenton_sack_0610")
    )
    cat = load_catalog(cat_id, approved=True)
    by_id = {asset.id: asset.text for asset in cat.assets}
    return by_id[text_id]


def current_location_name(sess: GreywoodsShireSession) -> str:
    if sess.state.location_id == "loc.bmgw.stardell_falls_0804" and sess.state.stardell_view == "temple_behind_falls":
        return "Rock-Carved Temple of Silvanus Behind Stardell Falls"
    return LOCATIONS_NAME[sess.state.location_id]


def current_scene_url(sess: GreywoodsShireSession) -> str:
    loc = sess.state.location_id
    if loc == "loc.bmgw.stardell_falls_0804" and sess.state.stardell_view == "temple_behind_falls":
        return GREYWOODS_SHIRE_SCENES["loc.bmgw.stardell_falls_0804:temple"]
    return GREYWOODS_SHIRE_SCENES.get(loc, GREYWOODS_SHIRE_MAP_URL)


def _portraits_for_location(sess: GreywoodsShireSession) -> list[dict[str, str]]:
    loc = sess.state.location_id
    if loc == "loc.bmgw.greenton_sack_0610":
        keys = ["ealdorman_paddock", "sheriff_barris_ironoak"]
    elif loc == "loc.bmgw.strangeholms_0409":
        keys = ["mayor_holbein_redleaf"]
    elif loc == "loc.bmgw.ashdown_0608":
        keys = ["councilor_neera_dane"]
    elif loc == "loc.bmgw.stardell_falls_0804":
        keys = ["king_nilal", "lady_aerindel"]
    elif loc == "loc.bmgw.planar_fire_breach_0605":
        # Sealed or broken in battle, the breach holds no flame host any more.
        keys = ["fire_elemental", "salamander"] if sess.state.breach_0605_outcome == "unresolved" else []
    elif loc == "loc.bmgw.rednut_snake_dens_0302":
        # Smoked out or slain, the snakes have left the bend.
        keys = ["giant_constrictor_snake"] if sess.state.rednut_0302_outcome == "unresolved" else []
    else:
        keys = ["ealdorman_paddock"]
    out: list[dict[str, str]] = []
    for k in keys:
        name, role, url = GREYWOODS_SHIRE_PORTRAITS[k]
        out.append({"id": k, "name": name, "role": role, "url": url})
    return out


def _sync_ledgers_into_gw(res: ArcSharedResources, sess: GreywoodsShireSession) -> None:
    """Pull authoritative campaign gold, rounds, and shared K1/K3 state into the Greywoods session."""
    sess.state.party_gp = max(0, int(res.party_gp))
    sess.state.elapsed_rounds = max(0, int(res.elapsed_rounds))
    for fid, standing in res.k1_factions.standings.items():
        if fid in sess.state.k1_factions.standings:
            sess.state.k1_factions.standings[fid] = standing.model_copy(deep=True)
    # Read cross-arc verified facts (0309 keep oozes, 0407 Blackoak accord, 0211 Graptar)
    for kid, entry in res.k1_factions.knowledge.items():
        if kid in sess.state.k1_factions.knowledge or kid in (
            "fact.bm.0309.ooze_spillover",
            "fact.bm.0309.bright_empire_containment",
            "fact.bm.0407.rangers_multiracial_accord",
            "fact.bmww.0211_graptar_base",
        ):
            known = sess.state.k1_factions.knowledge.get(kid)
            # The campaign ledger starts every entry as unheard. That is no news, and it must
            # not wipe what this arc's session already knows.
            if known is None or entry.status != "unheard":
                sess.state.k1_factions.knowledge[kid] = entry.model_copy(deep=True)
    hear_shire_gossip(sess.state.k1_factions)  # Also repairs saves where it was wiped.
    for ev in res.k1_factions.applied_events:
        if ev not in sess.state.k1_factions.applied_events:
            sess.state.k1_factions.applied_events.append(ev)
    for cid in GREYWOODS_SHIRE_K3_CLOCKS:
        if cid in res.k3_travel.clocks:
            sess.state.k3_travel.clocks[cid] = res.k3_travel.clocks[cid].model_copy(deep=True)
    for fid in GREYWOODS_SHIRE_LARGE_FORCES:
        if fid in res.k3_travel.large_forces:
            sess.state.k3_travel.large_forces[fid] = res.k3_travel.large_forces[fid].model_copy(deep=True)


def _merged_greywoods_shire_ledgers(
    res: ArcSharedResources,
    sess: GreywoodsShireSession,
) -> tuple[FactionLedgerState, TravelLedgerState]:
    """Merge Greywoods & Shire K1/K3 updates back onto the full campaign ledgers without mixing foreign groups."""
    k1 = res.k1_factions.model_copy(deep=True)
    if not k1.standings:
        k1 = initialize_faction_ledger(
            BLACKMARSH_FACTIONS,
            BLACKMARSH_ALL_KNOWLEDGE,
            initially_known_factions={"faction.bm.rangers", "faction.bm.greywood_court"},
        )
    for fid, fdef in BLACKMARSH_GREYWOODS_SHIRE_FACTIONS.items():
        if fid not in k1.standings:
            k1.standings[fid] = FactionStanding(
                faction_id=fid,
                reputation=fdef.initial_reputation,
                tier=tier_for_reputation(fdef.initial_reputation),
                known_to_party=True,
            )
    for fid, standing in sess.state.k1_factions.standings.items():
        if fid in BLACKMARSH_ALL_FACTIONS:
            k1.standings[fid] = standing.model_copy(deep=True)
    for kid in GREYWOODS_SHIRE_KNOWLEDGE:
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
        if cid in GREYWOODS_SHIRE_K3_CLOCKS:
            k3.clocks[cid] = cstate.model_copy(deep=True)
    for fid, fstate in sess.state.k3_travel.large_forces.items():
        if fid in GREYWOODS_SHIRE_LARGE_FORCES:
            k3.large_forces[fid] = fstate.model_copy(deep=True)
    k3.supplies.rations_days = int(sess.state.rations_days)
    return k1, k3


def _load_gw_from_resources(
    snapshot: ArcSliceSnapshot,
    res: ArcSharedResources,
) -> GreywoodsShireSession | None:
    if not snapshot.snapshot_json:
        return None
    try:
        sess = GreywoodsShireSession.from_snapshot_json(snapshot.snapshot_json)
    except Exception as exc:
        raise ArcCorruptStateError(
            f"corrupt_greywoods_shire_snapshot:{exc}",
            code="corrupt_greywoods_shire_snapshot",
            arc="greywoods_shire",
        ) from exc
    _sync_ledgers_into_gw(res, sess)
    return sess


def _create_fresh_gw_from_resources(
    res: ArcSharedResources,
    target_slice: ArcSlice,
) -> GreywoodsShireSession:
    if target_slice == "slice2":
        sess = GreywoodsShireSession.new_slice2(
            party_gp=res.party_gp,
            elapsed_rounds=res.elapsed_rounds,
        )
    else:
        sess = GreywoodsShireSession.new_slice1(
            party_gp=res.party_gp,
            elapsed_rounds=res.elapsed_rounds,
        )
    _sync_ledgers_into_gw(res, sess)
    return sess


def settle_greywoods_shire_victory(sess: GreywoodsShireSession, encounter_id: str) -> str:
    if encounter_id == "encounter.bmgw.0610_sack_extortion":
        return sess.record_sack_combat_victory_0610()
    if encounter_id == "encounter.bmgw.0409_strangeholms_oozes":
        return sess.record_strangeholms_ooze_victory_0409()
    if encounter_id == "encounter.bmgw.0608_ashdown_creek":
        return sess.record_ashdown_creek_victory_0608()
    if encounter_id == "encounter.bmgw.0605_planar_fire_breach":
        return sess.record_planar_breach_victory_0605()
    if encounter_id == "encounter.bmgw.0302_rednut_snakes":
        return sess.record_rednut_brood_victory_0302()
    return f"Resolved tactical clash ({encounter_id})."


# ---------------------------------------------------------------------------
# View Projection (Actions, Routes, Temple Toggle, K1/K3 Dossiers)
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
        "arc": "greywoods_shire",
        "method": method,
        "params": params or {},
        "enabled": enabled,
        "reason": reason,
        "category": category,
        "variant": variant,
    }


def _build_actions_and_routes(sess: GreywoodsShireSession) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    st = sess.state
    loc = st.location_id
    actions: list[dict[str, Any]] = []
    routes: list[dict[str, Any]] = []

    # 1. Tactical preparation buttons (available anywhere when item in stock)
    for item_id, armed, label, detail in (
        (
            "stardell_viz_flask",
            st.viz_flask_armed,
            "Arm Stardell Waterfall Mist-Flask",
            "Grants Fire Resistance and +1d6 Cold water splash vs Fire Elementals in the next battle.",
        ),
        (
            "ashdown_antivenom",
            st.antivenom_armed,
            "Drink Ashdown Snake-Bane Antivenom",
            "Grants +1 AC and Advantage vs Poisoned and Beast Constrict saves in the next battle.",
        ),
        (
            "grey_ash_ward",
            st.ash_ward_armed,
            "Pin Grey Ash-Seed Ward Charm",
            "Grants Fire Resistance and +1 weapon attack & damage in the next battle.",
        ),
        (
            "holbein_alkali_lime",
            st.alkali_lime_armed,
            "Arm Holbein Quicklime Ooze-Kit",
            "Grants +1 weapon attack vs oozes and shields gear from acid corrosion.",
        ),
    ):
        qty = int(st.supply_stock.get(item_id, 0))
        if qty > 0 and not armed:
            actions.append(
                _btn(
                    f"gw:prep:{item_id}",
                    f"{label} ({qty} left)",
                    "arm_tactical_prep",
                    params={"item_id": item_id},
                    detail=detail,
                    category="prep",
                    variant="primary",
                )
            )

    # 2. Location-specific actions
    if loc == "loc.bmgw.greenton_sack_0610":
        if not st.paddock_briefed:
            actions.append(
                _btn(
                    "gw:0610:brief",
                    "Meet Ealdorman Paddock & Sheriff Barris",
                    "brief_greenton_0610",
                    detail="Hear Newcombe Shire's harvest concerns, Sack Market disputes, and northern border tidings.",
                    variant="primary",
                )
            )
        if st.sack_market_outcome == "unresolved":
            actions.append(
                _btn(
                    "gw:0610:mediate",
                    "Audit Woolsack Scales & Mediate Sack Market (Noncombat)",
                    "mediate_sack_market_0610",
                    detail="Back Sheriff Barris Ironoak's twenty constables to enforce fair grain bids (+18,000 XP, +250 gp).",
                    variant="primary",
                )
            )
            actions.append(
                _btn(
                    "gw:0610:fight",
                    "Break Up the Sack Extortion Ring (Combat)",
                    "start_tactical_combat",
                    params={"encounter_id": "encounter.bmgw.0610_sack_extortion"},
                    detail="Tactical battle vs. rogue toll-captain and hired bruisers among the woolsacks (+18,000 XP, +325 gp).",
                    variant="combat",
                )
            )
        if not st.slice1_warrant_sealed:
            ready = sess.slice1_resolved_count() >= 2
            actions.append(
                _btn(
                    "gw:0610:seal_warrant",
                    "Seal Greywoods & Stardell Passage Warrant",
                    "seal_slice1_warrant_0610",
                    detail="Opens northern trails to Stardell Falls, the Planar Fire Breach, and Rednut Snake Dens (+16,000 XP, +200 gp).",
                    enabled=ready,
                    reason=None if ready else f"Resolve at least 2 Shire & Ashdown tasks first ({sess.slice1_resolved_count()}/2).",
                    variant="primary",
                )
            )
        if st.slice2_unlocked and not st.arc_debriefed:
            ready2 = sess.slice2_resolved_count() >= 2
            actions.append(
                _btn(
                    "gw:0610:debrief",
                    "Seal Greywoods & Halfling Shire Chronicle",
                    "debrief_greywoods_shire",
                    detail="Close the Shire & Greywoods expedition before Ealdorman Paddock's council (+16,000 XP, +400 gp).",
                    enabled=ready2,
                    reason=None if ready2 else f"Resolve at least 2 Greywoods & Rednut sites first ({sess.slice2_resolved_count()}/2).",
                    variant="primary",
                )
            )
        for item_id, meta in GREYWOODS_SHIRE_SUPPLY_CATALOG.items():
            price = sess.supply_price(item_id)
            can_pay = st.party_gp >= price
            actions.append(
                _btn(
                    f"gw:buy:{item_id}",
                    f"Buy {meta['label']} ({price} gp)",
                    "buy_shire_supply",
                    params={"item_id": item_id},
                    detail=str(meta["summary"]),
                    enabled=can_pay,
                    reason=None if can_pay else f"Requires {price} gp (have {st.party_gp} gp).",
                    category="supply",
                )
            )

    elif loc == "loc.bmgw.strangeholms_0409":
        if not st.holbein_consulted:
            actions.append(
                _btn(
                    "gw:0409:consult",
                    "Consult Mayor Holbein Redleaf in His Studio",
                    "consult_holbein_0409",
                    detail="Discuss seepage from the ruined wizard's keep to the northwest and his Stardell Falls painting commission.",
                    variant="primary",
                )
            )
        if st.strangeholms_0409_outcome == "unresolved":
            actions.append(
                _btn(
                    "gw:0409:seal_seepage",
                    "Build Quicklime Barriers Along Holms Water (Noncombat)",
                    "seal_strangeholms_seepage_0409",
                    detail="Seal runoff culverts from the ruined wizard's keep to safeguard Blackoak's grain barns (+16,000 XP, +250–300 gp).",
                    variant="primary",
                )
            )
            actions.append(
                _btn(
                    "gw:0409:fight",
                    "Purge Escaped Keep Oozes on Holms Ridge (Combat)",
                    "start_tactical_combat",
                    params={"encounter_id": "encounter.bmgw.0409_strangeholms_oozes"},
                    detail="Tactical battle vs. 2× Ochre Jellies & a Black Pudding straggler (avoid Slashing/Lightning splits; +16,000 XP, +325 gp).",
                    variant="combat",
                )
            )
        if st.holbein_painting_status == "sketched_at_falls":
            actions.append(
                _btn(
                    "gw:0409:deliver_sketches",
                    "Deliver Stardell Falls Zenith Sketches to Mayor Holbein",
                    "deliver_holbein_stardell_sketches_0409",
                    detail="Share color notes of the twin grey-stone towers and Silvanus's waterfall temple (+150 gp, Shire & Court standing).",
                    variant="primary",
                )
            )

    elif loc == "loc.bmgw.ashdown_0608":
        if not st.neera_briefed:
            actions.append(
                _btn(
                    "gw:0608:brief",
                    "Meet Councilor Neera Dane & Retired Rangers",
                    "brief_ashdown_0608",
                    detail="Hear Blackoak-linked Ranger reports on the Rednut snake bend and the Greywoods planar fire glare.",
                    variant="primary",
                )
            )
        if st.ashdown_0608_outcome == "unresolved":
            actions.append(
                _btn(
                    "gw:0608:muster",
                    "Organize the Retired-Ranger Boundary Watch (Noncombat)",
                    "muster_ashdown_watch_0608",
                    detail="Coordinate halfling, human, dwarven, and elven Ranger pickets & receive free Ashdown Antivenom (+16,000 XP, +200 gp).",
                    variant="primary",
                )
            )
            actions.append(
                _btn(
                    "gw:0608:fight",
                    "Clear the Creek-Ford Serpent Ambush (Combat)",
                    "start_tactical_combat",
                    params={"encounter_id": "encounter.bmgw.0608_ashdown_creek"},
                    detail="Tactical battle vs. Huge Giant Constrictor Snake & 2× Giant Venomous Snakes (+16,000 XP, +275 gp & Antivenom).",
                    variant="combat",
                )
            )

    elif loc == "loc.bmgw.stardell_falls_0804":
        if st.stardell_view == "towers_and_falls":
            actions.append(
                _btn(
                    "gw:0804:enter_temple",
                    "Descend Into the Rock-Carved Temple of Silvanus Behind the Falls",
                    "toggle_stardell_view_0804",
                    params={"view": "temple_behind_falls"},
                    detail="Step behind the roaring forty-foot waterfall curtain into the vaulted cliff sanctuary.",
                    category="sanctuary",
                    variant="primary",
                )
            )
        else:
            actions.append(
                _btn(
                    "gw:0804:return_towers",
                    "Return to the Twin Grey-Stone Towers & Lynn Overlook",
                    "toggle_stardell_view_0804",
                    params={"view": "towers_and_falls"},
                    detail="Climb back to the bridge joining King Nilal's West Tower and Lady Aerindel's East Tower.",
                    category="sanctuary",
                )
            )
        if not st.nilal_audience_held:
            actions.append(
                _btn(
                    "gw:0804:audience",
                    "Hold Audience With King Nilal & Lady Aerindel",
                    "audience_stardell_court_0804",
                    detail="Meet the sovereigns on the shimmering grey-stone bridge, refute Castle Blackmarsh tavern slander, and learn of the planar breach.",
                    variant="primary",
                )
            )
        if not st.silvanus_zenith_blessing_claimed:
            actions.append(
                _btn(
                    "gw:0804:zenith_blessing",
                    "Receive Silvanus's Zenith Mist-Flask Behind the Falls",
                    "claim_silvanus_zenith_blessing_0804",
                    detail="Draw a free chilled Stardell Waterfall Mist-Flask (counters Fire Elementals) and sketch the zenith cataract for Holbein.",
                    category="sanctuary",
                    variant="primary",
                )
            )
        if not st.stardell_viz_pact_sealed:
            actions.append(
                _btn(
                    "gw:0804:viz_pact",
                    "Seal the Stardell Waterfall & Grey Ash-Seed Viz Pact",
                    "seal_stardell_viz_pact_0804",
                    detail="Receive +3 Shared Viz into your campaign Viz Ledger from King Nilal & Lady Aerindel (+24,000 XP, +300 gp).",
                    enabled=st.nilal_audience_held,
                    reason=None if st.nilal_audience_held else "Hold audience with King Nilal & Lady Aerindel on the bridge first.",
                    variant="primary",
                )
            )
        if not st.arc_debriefed:
            ready2 = sess.slice2_resolved_count() >= 2
            actions.append(
                _btn(
                    "gw:0804:debrief",
                    "Seal Greywoods & Halfling Shire Chronicle Before the Court",
                    "debrief_greywoods_shire",
                    detail="Conclude the Greywoods & Shire chronicle with King Nilal and Lady Aerindel (+16,000 XP, +400 gp).",
                    enabled=ready2,
                    reason=None if ready2 else f"Resolve at least 2 Greywoods & Rednut sites first ({sess.slice2_resolved_count()}/2).",
                    variant="primary",
                )
            )

    elif loc == "loc.bmgw.planar_fire_breach_0605":
        if not st.breach_0605_scouted:
            actions.append(
                _btn(
                    "gw:0605:scout",
                    "Scout the Torn Planar Wall & Elven Firebreak",
                    "scout_planar_breach_0605",
                    detail="Verify the Greywoods planar weakness warning and study the Fire Elementals' Water Susceptibility & Fire Aura.",
                    variant="primary",
                )
            )
        if st.breach_0605_outcome == "unresolved":
            actions.append(
                _btn(
                    "gw:0605:sluice",
                    "Channel Stardell Sluice-Runes & Seal the Rift (Noncombat)",
                    "seal_planar_breach_sluice_0605",
                    detail="Join the elven fire-wardens to quench the wildfire and stitch the planar tear closed (+34,000 XP, +400 gp, +2 Viz).",
                    variant="primary",
                )
            )
            actions.append(
                _btn(
                    "gw:0605:fight",
                    "Break the Planar Fire Breach Vanguard (Combat)",
                    "start_tactical_combat",
                    params={"encounter_id": "encounter.bmgw.0605_planar_fire_breach"},
                    detail="Tactical battle vs. 2× Fire Elementals & a Salamander (Stardell Mist-Flask advised; +34,000 XP, +500 gp, +2 Viz).",
                    variant="combat",
                )
            )

    elif loc == "loc.bmgw.rednut_snake_dens_0302":
        if not st.rednut_0302_surveyed:
            actions.append(
                _btn(
                    "gw:0302:survey",
                    "Survey the Honeycombed Rednut River Bend",
                    "survey_rednut_dens_0302",
                    detail="Map giant snake burrow mouths along the inner bank and spot griffons diving for floating autumn rednuts.",
                    variant="primary",
                )
            )
        if st.rednut_0302_outcome == "unresolved":
            actions.append(
                _btn(
                    "gw:0302:convoy",
                    "Smoke the Burrows & Guide the Rednut Raft Convoy (Noncombat)",
                    "guide_rednut_convoy_0302",
                    detail="Use upwind smudge-pots and decoy rednut baskets to slip harvest barges cleanly past (+26,000 XP, +350 gp).",
                    variant="primary",
                )
            )
            actions.append(
                _btn(
                    "gw:0302:fight",
                    "Clear the Great River-Bend Constrictor Brood (Combat)",
                    "start_tactical_combat",
                    params={"encounter_id": "encounter.bmgw.0302_rednut_snakes"},
                    detail="Tactical battle vs. 2× Huge Giant Constrictor Snakes, 2× Venomous Swarms & a Swooping Griffon (+26,000 XP, +450 gp).",
                    variant="combat",
                )
            )

    # 3. Travel routes from current location
    for (orig, dest), (rounds, charter_gp, hexes) in sorted(TRAVEL_MATRIX.items()):
        if orig != loc:
            continue
        if dest in {"loc.bmgw.stardell_falls_0804", "loc.bmgw.planar_fire_breach_0605", "loc.bmgw.rednut_snake_dens_0302"} and not st.slice2_unlocked:
            continue
        hours = max(1, rounds // ROUNDS_PER_HOUR)
        hex_label = "1 hex" if hexes == 1 else f"{hexes} hexes"
        can_pay = st.party_gp >= charter_gp
        routes.append(
            _btn(
                f"gw:travel:{dest}",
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
            "gw:rest:short",
            "Short Rest (1 hr)",
            "rest",
            params={"kind": "short"},
            detail="Recover Short Rest class resources (1 hour committed campaign time).",
            category="rest",
        )
    )
    fortified = loc in {"loc.bmgw.greenton_sack_0610", "loc.bmgw.ashdown_0608", "loc.bmgw.stardell_falls_0804"}
    if loc == "loc.bmgw.stardell_falls_0804":
        long_label = "Rest in Elven Steadings at Stardell Falls (8 hr)"
        long_detail = "Safe, restorative Long Rest beside the misty lynn."
    elif loc == "loc.bmgw.ashdown_0608":
        long_label = "Rest in Ashdown Ranger Commons (8 hr)"
        long_detail = "Warm, fortified Long Rest among retired Rangers."
    elif loc == "loc.bmgw.greenton_sack_0610":
        long_label = "Rest at Greenton Shire Hearth (8 hr)"
        long_detail = "Safe Long Rest inside Newcombe Shire's chief town."
    else:
        long_label = "Camp Overnight (Long Rest, 8 hr)"
        long_detail = "Wilderness Long Rest (consumes 1 day rations)."
    actions.append(
        _btn(
            "gw:rest:long",
            long_label,
            "rest",
            params={"kind": "long"},
            detail=long_detail,
            category="rest",
        )
    )
    return actions, routes


def _build_greywoods_shire_view_dict(
    res: ArcSharedResources,
    sess: GreywoodsShireSession,
    messages: list[str],
) -> dict[str, Any]:
    st = sess.state
    actions, routes = _build_actions_and_routes(sess)

    factions: list[dict[str, Any]] = []
    for fid in (
        "faction.bm.newcombe_shire",
        "faction.bm.greywood_court",
        "faction.bm.rangers",
        "faction.bm.ostrobards",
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
    for kid, decl in GREYWOODS_SHIRE_KNOWLEDGE.items():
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
    for cid, cspec in GREYWOODS_SHIRE_K3_CLOCKS.items():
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
        cat2 = load_catalog("blackmarsh_greywoods_shire_slice2", approved=True)
        ending_text = {a.id: a.text for a in cat2.assets}["bmgw2.ending.chronicle"]
    elif st.slice1_warrant_sealed and st.location_id == "loc.bmgw.greenton_sack_0610":
        cat1 = load_catalog("blackmarsh_greywoods_shire_slice1", approved=True)
        ending_text = {a.id: a.text for a in cat1.assets}["bmgw1.ending.warrant"]

    title = (
        "Greywoods, Stardell Falls & the Halfling Shire"
        if st.slice2_unlocked
        else "Halfling Shire & Ashdown — Greenton & Strangeholms"
    )
    rumor03_entry = st.k1_factions.knowledge.get("rumor.bm.03")
    rumor04_entry = st.k1_factions.knowledge.get("rumor.bm.04")
    return {
        "slice": "slice2" if st.slice2_unlocked else "slice1",
        "title": title,
        "location_id": st.location_id,
        "location_name": current_location_name(sess),
        "hex_code": LOCATIONS_HEX[st.location_id],
        "stardell_view": st.stardell_view,
        "description": current_description(sess),
        "scene_url": current_scene_url(sess),
        "map_url": GREYWOODS_SHIRE_MAP_URL,
        "portraits": _portraits_for_location(sess),
        "party_xp": int(st.party_xp),
        "party_gp": int(st.party_gp),
        "elapsed_rounds": int(st.elapsed_rounds),
        "rations_days": int(st.rations_days),
        "viz_total": int(st.viz_ledger.total_viz),
        "supply_stock": {k: int(v) for k, v in sorted(st.supply_stock.items())},
        "viz_flask_armed": bool(st.viz_flask_armed),
        "antivenom_armed": bool(st.antivenom_armed),
        "ash_ward_armed": bool(st.ash_ward_armed),
        "alkali_lime_armed": bool(st.alkali_lime_armed),
        "holbein_painting_status": st.holbein_painting_status,
        "rumor03_closed": bool(rumor03_entry and rumor03_entry.status in {"verified_true", "witnessed"}),
        "rumor04_refuted": bool(rumor04_entry and rumor04_entry.status == "refuted_false"),
        "silvanus_temple_visited": bool(st.silvanus_temple_visited),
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


class GreywoodsShireArcAdapter:
    """RegionalArcAdapter for Blackmarsh — Greywoods, Stardell Falls & the Halfling Shire (L5–9)."""

    descriptor = ArcAdapterDescriptor(
        arc="greywoods_shire",
        supported_slices=("slice1", "slice2"),
        entry_methods=("enter_greywoods_shire", "advance_greywoods_shire_slice2"),
        slice2_advance_methods=("advance_greywoods_shire_slice2",),
        combat_launch_method="start_tactical_combat",
        allowed_methods_by_slice={
            "slice1": GREYWOODS_SHIRE_SLICE1_METHODS,
            "slice2": GREYWOODS_SHIRE_ALLOWED_METHODS,
        },
    )

    def enter(
        self,
        snapshot: ArcSliceSnapshot,
        resources: ArcSharedResources,
        request: ArcEntryRequest,
    ) -> ArcEntryOutcome:
        reject_destructive_params(request.params, arc="greywoods_shire", method=request.method)
        parsed = validate_typed_params(_EntryParams, request.params, arc="greywoods_shire", method=request.method)
        req_slice: ArcSlice = (
            "slice2"
            if request.advance_slice2 or request.method == "advance_greywoods_shire_slice2"
            else (parsed.slice or request.requested_slice or "slice1")
        )
        res = resources.clone()
        existing = _load_gw_from_resources(snapshot, res)

        transition: ArcEntryTransition
        if existing is None:
            sess = _create_fresh_gw_from_resources(res, req_slice)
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
        k1, k3 = _merged_greywoods_shire_ledgers(res, sess)
        staged = ArcSliceSnapshot(
            arc="greywoods_shire",
            slice=effective_slice,
            snapshot_json=dump_greywoods_shire_session(sess),
            messages=[note],
        )
        return ArcEntryOutcome(
            arc="greywoods_shire",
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
                arc="greywoods_shire",
                present=False,
                effective_slice=None,
                staged_snapshot=snapshot.model_copy(deep=True),
                messages=[],
            )
        res = resources.clone()
        sess = _load_gw_from_resources(snapshot, res)
        assert sess is not None
        effective_slice: ArcSlice = "slice2" if sess.state.slice2_unlocked else "slice1"
        k1, k3 = _merged_greywoods_shire_ledgers(res, sess)
        staged = ArcSliceSnapshot(
            arc="greywoods_shire",
            slice=effective_slice,
            snapshot_json=dump_greywoods_shire_session(sess),
            messages=list(snapshot.messages) or [current_description(sess)],
        )
        return ArcResumeOutcome(
            arc="greywoods_shire",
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
        reject_destructive_params(request.params, arc="greywoods_shire", method=request.method)
        method = request.method
        cur_slice = snapshot.slice or "slice1"
        allowed = (
            GREYWOODS_SHIRE_ALLOWED_METHODS
            if cur_slice == "slice2"
            else GREYWOODS_SHIRE_SLICE1_METHODS
        )
        if method not in allowed:
            raise ArcUnknownCommandError(
                f"unknown_greywoods_shire_command:{method}",
                code="unknown_greywoods_shire_command",
                arc="greywoods_shire",
                method=method,
            )
        schema = _COMMAND_SCHEMAS[method]
        parsed = validate_typed_params(schema, request.params, arc="greywoods_shire", method=method)
        return ValidatedArcCommand(
            arc="greywoods_shire",
            method=method,
            canonical_method=method,
            params=parsed.model_dump(mode="python"),
            hub_hook=request.hub_hook,
            is_combat_launch=(method == "start_tactical_combat"),
            is_slice_advance=(method == "seal_slice1_warrant_0610"),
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
                arc="greywoods_shire",
                method=request.method,
                activate_arc=True,
                staged_snapshot=setup_out.staged_snapshot,
                resource_delta=setup_out.resource_delta,
                combat_setup=setup_out.combat_setup,
                messages=setup_out.messages,
            )

        res = resources.clone()
        sess = _load_gw_from_resources(snapshot, res)
        if sess is None:
            sess = _create_fresh_gw_from_resources(res, "slice1")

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
            elif method == "brief_greenton_0610":
                note = sess.brief_greenton_0610()
            elif method == "mediate_sack_market_0610":
                note = sess.mediate_sack_market_0610()
            elif method == "buy_shire_supply":
                note = sess.buy_shire_supply(str(params["item_id"]))
            elif method == "arm_tactical_prep":
                note = sess.arm_tactical_prep(str(params["item_id"]))
            elif method == "seal_slice1_warrant_0610":
                note = sess.seal_slice1_warrant_0610()
            elif method == "debrief_greywoods_shire":
                note = sess.debrief_greywoods_shire()
            elif method == "consult_holbein_0409":
                note = sess.consult_holbein_0409()
            elif method == "seal_strangeholms_seepage_0409":
                note = sess.seal_strangeholms_seepage_0409()
            elif method == "deliver_holbein_stardell_sketches_0409":
                note = sess.deliver_holbein_stardell_sketches_0409()
            elif method == "brief_ashdown_0608":
                note = sess.brief_ashdown_0608()
            elif method == "muster_ashdown_watch_0608":
                note = sess.muster_ashdown_watch_0608()
            elif method == "toggle_stardell_view_0804":
                note = sess.toggle_stardell_view_0804(params["view"])
            elif method == "audience_stardell_court_0804":
                note = sess.audience_stardell_court_0804()
            elif method == "claim_silvanus_zenith_blessing_0804":
                note = sess.claim_silvanus_zenith_blessing_0804()
            elif method == "seal_stardell_viz_pact_0804":
                note = sess.seal_stardell_viz_pact_0804()
            elif method == "scout_planar_breach_0605":
                note = sess.scout_planar_breach_0605()
            elif method == "seal_planar_breach_sluice_0605":
                note = sess.seal_planar_breach_sluice_0605()
            elif method == "survey_rednut_dens_0302":
                note = sess.survey_rednut_dens_0302()
            elif method == "guide_rednut_convoy_0302":
                note = sess.guide_rednut_convoy_0302()
        except (ValueError, KeyError) as exc:
            raise ArcTransitionRejectedError(str(exc), arc="greywoods_shire", method=request.method) from exc

        effective_slice: ArcSlice = "slice2" if sess.state.slice2_unlocked else "slice1"
        messages = [note] if note else [current_description(sess)]
        xp_delta = max(0, int(sess.state.party_xp) - int(xp_before))
        gp_delta = int(sess.state.party_gp) - int(gp_before)
        rounds_delta = max(0, int(sess.state.elapsed_rounds) - int(rounds_before))
        k1, k3 = _merged_greywoods_shire_ledgers(res, sess)

        staged = ArcSliceSnapshot(
            arc="greywoods_shire",
            slice=effective_slice,
            snapshot_json=dump_greywoods_shire_session(sess),
            messages=messages,
        )
        return ArcCommandOutcome(
            arc="greywoods_shire",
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
        sess = _load_gw_from_resources(snapshot, res) if snapshot.snapshot_json else None
        in_slice2 = (
            snapshot.slice == "slice2" or (sess is not None and sess.state.slice2_unlocked)
        ) and bool(snapshot.snapshot_json)

        available_options: list[ArcProjectedOption] = []
        if not in_slice2:
            available_options.append(
                ArcProjectedOption(
                    id="blackmarsh_greywoods_shire_slice1",
                    arc="greywoods_shire",
                    slice="slice1",
                    title="Halfling Shire & Ashdown — Greenton, Strangeholms & Retired Rangers",
                    subtitle="Greenton & Sack woolsack market, Mayor Holbein's hill-village studio & Ashdown's retired Rangers",
                    level_band=[5, 7],
                    map_url=GREYWOODS_SHIRE_MAP_URL,
                    started=(snapshot.slice == "slice1" and bool(snapshot.snapshot_json)),
                    active=(request.active_arc == "greywoods_shire" and snapshot.slice == "slice1"),
                    launch_intent=ArcLaunchIntentSpec(
                        arc="hub",
                        method="enter_greywoods_shire",
                        params={"slice": "slice1"},
                    ),
                )
            )
        available_options.append(
            ArcProjectedOption(
                id="blackmarsh_greywoods_shire_slice2",
                arc="greywoods_shire",
                slice="slice2",
                title="Greywoods & Stardell Falls — Twin Towers, Planar Fire Breach & Rednut Dens",
                subtitle="King Nilal & Lady Aerindel's forty-foot Viz falls, Silvanus's rock-carved temple, planar fire rift & Rednut constrictors",
                level_band=[7, 9],
                map_url=GREYWOODS_SHIRE_SLICE2_MAP_URL,
                started=in_slice2,
                active=(request.active_arc == "greywoods_shire" and snapshot.slice == "slice2"),
                launch_intent=ArcLaunchIntentSpec(
                    arc="hub",
                    method="enter_greywoods_shire",
                    params={"slice": "slice2"},
                ),
            )
        )

        hub_hooks: list[ArcProjectedAction] = []
        if request.campaign_mode == "explore" and request.active_arc == "none" and request.at_castle_hub:
            gw_slice: ArcSlice = snapshot.slice if snapshot.slice in VALID_GREYWOODS_SHIRE_SLICES else "slice1"
            resume_part = "Halfling Shire & Ashdown" if gw_slice == "slice1" else "Greywoods & Stardell Falls"
            hub_hooks.append(
                ArcProjectedAction(
                    id="hub:greywoods_shire:enter",
                    label=(
                        f"Greywoods, Stardell Falls & Halfling Shire (Resume — {resume_part})"
                        if snapshot.snapshot_json
                        else "Greywoods, Stardell Falls & Halfling Shire (Levels 5–9)"
                    ),
                    detail=(
                        "Greenton & Sack Market, Mayor Holbein's Strangeholms, retired-Ranger Ashdown, "
                        "Stardell Falls' twin grey-stone towers & Silvanus temple, the Planar Fire Breach & Rednut Snake Dens."
                    ),
                    arc="hub",
                    method="enter_greywoods_shire",
                    params={"slice": gw_slice},
                    variant="travel",
                )
            )

        arc_view = _build_greywoods_shire_view_dict(res, sess, list(snapshot.messages)) if sess is not None else None
        return ArcProjectionOutcome(
            arc="greywoods_shire",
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
        sess = _load_gw_from_resources(snapshot, res)
        if sess is None:
            sess = _create_fresh_gw_from_resources(res, "slice1")
        effective_slice: ArcSlice = "slice2" if sess.state.slice2_unlocked else "slice1"

        enc_id = request.encounter_id
        spec = ENCOUNTER_SPECS.get(enc_id)
        if spec is None:
            raise ArcTransitionRejectedError(
                f"unknown_greywoods_shire_encounter:{enc_id}",
                code="unknown_greywoods_shire_encounter",
                arc="greywoods_shire",
                method="start_tactical_combat",
            )

        combatant_specs = [
            ArcCombatantSpec(actor_id=eid, name=ename, creature_ref=cref)
            for eid, ename, cref in spec["enemies"]
        ]

        viz_flask = bool(sess.state.viz_flask_armed)
        antivenom = bool(sess.state.antivenom_armed)
        ash_ward = bool(sess.state.ash_ward_armed)
        alkali_lime = bool(sess.state.alkali_lime_armed)
        sess.state.viz_flask_armed = False
        sess.state.antivenom_armed = False
        sess.state.ash_ward_armed = False
        sess.state.alkali_lime_armed = False

        prep = ArcGreywoodsShirePrepConfig(
            viz_flask_active=viz_flask,
            antivenom_active=antivenom,
            ash_ward_active=ash_ward,
            alkali_lime_active=alkali_lime,
        )
        extra_logs: list[tuple[str, str, str]] = []
        if viz_flask:
            extra_logs.append(
                ("buff", "Stardell Waterfall Mist-Flask", "Chilled Viz water grants Fire Resistance and +1d6 Cold splash vs Fire Elementals!")
            )
        if antivenom:
            extra_logs.append(
                ("buff", "Ashdown Snake-Bane Antivenom", "Ranger antivenom grants +1 AC and Advantage vs Poisoned and Beast Constrict saves!")
            )
        if ash_ward:
            extra_logs.append(
                ("buff", "Grey Ash-Seed Ward Charm", "Greywood ash-seed ward grants Fire Resistance and +1 weapon attack & damage!")
            )
        if alkali_lime:
            extra_logs.append(
                ("buff", "Holbein Quicklime Ooze-Kit", "Alkali quicklime grants +1 attack vs oozes and shields gear from acid corrosion!")
            )

        msg = f"Engaged {spec['title']}!"
        staged = ArcSliceSnapshot(
            arc="greywoods_shire",
            slice=effective_slice,
            snapshot_json=dump_greywoods_shire_session(sess),
            messages=[msg],
        )
        k1, k3 = _merged_greywoods_shire_ledgers(res, sess)
        return ArcCombatSetupOutcome(
            arc="greywoods_shire",
            activate_arc=True,
            staged_snapshot=staged,
            resource_delta=ArcResourceDelta(sync_gold=True, k1_factions=k1, k3_travel=k3),
            combat_setup=ArcCombatSetup(
                arc="greywoods_shire",
                encounter_id=enc_id,
                title=str(spec["title"]),
                combatant_specs=combatant_specs,
                can_withdraw=True,
                greywoods_shire_prep=prep,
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
                arc="greywoods_shire",
                slice=snapshot.slice,
                snapshot_json=snapshot.snapshot_json,
                messages=[note],
            )
            return ArcSettlementOutcome(
                arc="greywoods_shire",
                outcome_kind="defeat",
                staged_snapshot=staged,
                resource_delta=ArcResourceDelta(recover_all_downed_to_1hp=True),
                messages=[note],
            )

        res = resources.clone()
        sess = _load_gw_from_resources(snapshot, res)
        if sess is None:
            note = f"Victory in {result.title}!"
            return ArcSettlementOutcome(
                arc="greywoods_shire",
                outcome_kind="victory",
                staged_snapshot=ArcSliceSnapshot(
                    arc="greywoods_shire",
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
        gw_note = settle_greywoods_shire_victory(sess, result.encounter_id)
        # Read after settlement: winning here may itself unlock Slice 2.
        effective_slice: ArcSlice = "slice2" if sess.state.slice2_unlocked else "slice1"
        messages = [f"Victory in {result.title}!", gw_note]
        xp_delta = max(0, int(sess.state.party_xp) - int(xp_before))
        gp_delta = int(sess.state.party_gp) - int(gp_before)
        rounds_delta = max(0, int(sess.state.elapsed_rounds) - int(rounds_before))
        k1, k3 = _merged_greywoods_shire_ledgers(res, sess)

        staged = ArcSliceSnapshot(
            arc="greywoods_shire",
            slice=effective_slice,
            snapshot_json=dump_greywoods_shire_session(sess),
            messages=messages,
        )
        return ArcSettlementOutcome(
            arc="greywoods_shire",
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
                arc="greywoods_shire",
                method="retreat",
            )
        note = f"Withdrew from {result.title} back to the trail."
        staged = ArcSliceSnapshot(
            arc="greywoods_shire",
            slice=snapshot.slice,
            snapshot_json=snapshot.snapshot_json,
            messages=[note],
        )
        return ArcSettlementOutcome(
            arc="greywoods_shire",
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
                arc="greywoods_shire",
                method="accept_defeat",
            )
        if not all_players_downed:
            raise ArcTransitionRejectedError(
                "accept_defeat_unavailable",
                code="accept_defeat_unavailable",
                arc="greywoods_shire",
                method="accept_defeat",
            )
        note = f"Conceded {result.title}. The party recovers safely to reconsider their approach."
        staged = ArcSliceSnapshot(
            arc="greywoods_shire",
            slice=snapshot.slice,
            snapshot_json=snapshot.snapshot_json,
            messages=[note],
        )
        return ArcSettlementOutcome(
            arc="greywoods_shire",
            outcome_kind="concede",
            staged_snapshot=staged,
            resource_delta=ArcResourceDelta(recover_all_downed_to_1hp=True),
            messages=[note],
        )


def build_greywoods_shire_adapter() -> GreywoodsShireArcAdapter:
    return GreywoodsShireArcAdapter()
