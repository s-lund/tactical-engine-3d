"""Campaign integration adapter for Blackmarsh — Dragon Alliances & the Mountain (L10–12).

Implements ``DragonMountainArcAdapter`` (factory ``build_dragon_mountain_adapter()``)
conforming to ``campaign_arc_contract.RegionalArcAdapter`` with zero direct storage
commits and zero imports from ``campaign_arcs``.

Covers all 5 hexes / 6 playable sites from Robert S. Conley's *Blackmarsh*
(CC BY 4.0, ``Blackmarsh_Ver_11.rtf.txt``):
- Slice 1 — Ashes of the Dragonbone (L10→L11, 84,000 party XP):
  ``1506`` Ethanfeld Dragonbone Trailhead, ``1902`` Scytheback's Ruined Settlement & Silver Mines,
  ``2105`` Scytheback, Dakack & Their Young (with cross-arc hooks to ``1807`` Raven HQ and
  ``1706`` Fallen Young Red Dragon).
- Slice 2 — The Mountain That Fell (L11→L12, 60,000 party XP; 144,000 total):
  ``1307`` Naomi's Island (Sorceress Naomi Mu9 + Dryads), ``1309`` Mountain That Fell Cliff
  Perimeter & Flyer Slopes, ``1309`` Wizard's Southwest Isle (Wizard of the Isle + Cee-Three,
  with cross-arc hook to ``2416`` Sapphire Enchantress).

Rules authority: ``rules/SRD_CC_v5.2.pdf`` exclusively (see repo-root ``NOTICE``).
"""
from __future__ import annotations

import json
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

from adventure.dragon_mountain_operations import (
    DRAGON_MOUNTAIN_K3_CLOCKS,
    DRAGON_MOUNTAIN_KNOWLEDGE,
    DRAGON_MOUNTAIN_SUPPLY_CATALOG,
    LOCATIONS_HEX,
    DragonMountainSession,
)
from adventure.k1_factions import (
    BLACKMARSH_ALL_KNOWLEDGE,
    BLACKMARSH_CORE_KNOWLEDGE,
    BLACKMARSH_FACTIONS,
    STANDING_PRICE_MULTIPLIERS,
    FactionLedgerState,
    FactionStanding,
    KnowledgeEntry,
    initialize_faction_ledger,
    is_factual_gate_satisfied,
    tier_for_reputation,
)
from adventure.k3_travel import (
    BLACKMARSH_BASELINE_LARGE_FORCES,
    BLACKMARSH_BORDERS_SIGNALS,
    BLACKMARSH_CORE_CLOCKS,
    ROUNDS_PER_HOUR,
    AwayClockState,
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
    ArcDragonMountainPrepConfig,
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
    StrictStr,
    ValidatedArcCommand,
    reject_destructive_params,
    validate_typed_params,
)
from models import Unit, Vec3
from srd.creatures_dragon_mountain import (
    DRAGON_MOUNTAIN_SPRITE_KINDS,
    apply_dragon_mountain_block,
    resolve_dragon_mountain_creature,
)

DRAGON_MOUNTAIN_MAP_URL = "/assets/scenes/blackmarsh_dragon_mountain/dragon_mountain_map-v1.png"
DRAGON_MOUNTAIN_SLICE2_MAP_URL = "/assets/scenes/blackmarsh_dragon_mountain/mountain_slopes_1309-v1.png"

DRAGON_MOUNTAIN_SCENES: dict[str, str] = {
    "loc.bmdm.ethanfeld_1506": "/assets/scenes/blackmarsh_ostrobard/ethanfeld_1506-v1.png",
    "loc.bmdm.ruined_settlement_1902": "/assets/scenes/blackmarsh_dragon_mountain/ruined_settlement_1902-v1.png",
    "loc.bmdm.scytheback_caverns_2105": "/assets/scenes/blackmarsh_dragon_mountain/scytheback_caverns_2105-v1.png",
    "loc.bmdm.naomis_island_1307": "/assets/scenes/blackmarsh_dragon_mountain/naomis_island_1307-v1.png",
    "loc.bmdm.mountain_slopes_1309": "/assets/scenes/blackmarsh_dragon_mountain/mountain_slopes_1309-v1.png",
    "loc.bmdm.wizards_isle_1309": "/assets/scenes/blackmarsh_dragon_mountain/wizards_isle_1309-v1.png",
}

DRAGON_MOUNTAIN_LOCATION_TITLES: dict[str, str] = {
    "loc.bmdm.ethanfeld_1506": "Ethanfeld Dragonbone Trailhead",
    "loc.bmdm.ruined_settlement_1902": "Scytheback's Ruined Settlement & Silver Mines",
    "loc.bmdm.scytheback_caverns_2105": "Dragonbone Caverns",
    "loc.bmdm.naomis_island_1307": "Naomi's Island (Unspoiled Forest Sanctuary)",
    "loc.bmdm.mountain_slopes_1309": "The Mountain That Fell (Cliff Perimeter & Slopes)",
    "loc.bmdm.wizards_isle_1309": "Wizard's Southwest Isle & Brass Observatory",
}

DRAGON_MOUNTAIN_LOCATION_TEXT: dict[str, tuple[str, str]] = {
    "loc.bmdm.ethanfeld_1506": ("blackmarsh_dragon_mountain_slice1", "bmdm1.loc.ethanfeld_1506"),
    "loc.bmdm.ruined_settlement_1902": ("blackmarsh_dragon_mountain_slice1", "bmdm1.loc.ruined_settlement_1902"),
    "loc.bmdm.scytheback_caverns_2105": ("blackmarsh_dragon_mountain_slice1", "bmdm1.loc.scytheback_caverns_2105"),
    "loc.bmdm.naomis_island_1307": ("blackmarsh_dragon_mountain_slice2", "bmdm2.loc.naomis_island_1307"),
    "loc.bmdm.mountain_slopes_1309": ("blackmarsh_dragon_mountain_slice2", "bmdm2.loc.mountain_slopes_1309"),
    "loc.bmdm.wizards_isle_1309": ("blackmarsh_dragon_mountain_slice2", "bmdm2.loc.wizards_isle_1309"),
}

DRAGON_MOUNTAIN_PORTRAITS: dict[str, tuple[str, str, str]] = {
    "ingwold": (
        "Lord Ingwold",
        "Dragonbane Company Commander",
        "/assets/sprites/portraits/lord_ingwold/lord_ingwold_portrait.png",
    ),
    "wyvern": (
        "Dragonbone Wyvern",
        "Mountain Crag Predator",
        "/assets/sprites/portraits/wyvern/wyvern_portrait.png",
    ),
    "manticore": (
        "Ridge Manticore",
        "Highland Slope Hunter",
        "/assets/sprites/portraits/manticore/manticore_portrait.png",
    ),
    "red_dragon": (
        "Scytheback's Brood",
        "Dragonbone Caverns",
        "/assets/sprites/portraits/red_dragon/red_dragon_portrait.png",
    ),
    "naomi": (
        "Sorceress Naomi",
        "Keeper of Naomi's Island",
        "/assets/sprites/portraits/naomi/naomi_portrait.png",
    ),
    "dryad": (
        "Grove Dryad",
        "Guardian of Naomi's Woods",
        "/assets/sprites/portraits/dryad/dryad_portrait.png",
    ),
    "chimera": (
        "Mountain Chimera",
        "Viz-Ledge Slope Predator",
        "/assets/sprites/portraits/chimera/chimera_portrait.png",
    ),
    "gargoyle": (
        "Basalt Gargoyle",
        "Cliff Perimeter Sentinel",
        "/assets/sprites/portraits/gargoyle/gargoyle_portrait.png",
    ),
    "wizard_of_the_isle": (
        "Wizard of the Isle",
        "Archmage of the Brass Observatory",
        "/assets/sprites/portraits/wizard_of_the_isle/wizard_of_the_isle_portrait.png",
    ),
    "cee_three": (
        "Cee-Three",
        "Golden Mechanical Guardian",
        "/assets/sprites/portraits/cee_three/cee_three_portrait.png",
    ),
}

ENCOUNTER_SPECS: dict[str, dict[str, Any]] = {
    "encounter.bmdm.1902_silver_mines": {
        "title": "Wyvern & Manticore Over the Silver Mines",
        "location": "loc.bmdm.ruined_settlement_1902",
        "in_lair": False,
        "enemies": [
            ("bmdm_wyvern_1", "Dragonbone Wyvern", "wyvern"),
            ("bmdm_manticore_1", "Ridge Manticore", "manticore"),
        ],
    },
    "encounter.bmdm.2105_young_red_dragon": {
        "title": "Scytheback's Sub-Adult Young Red Dragon",
        "location": "loc.bmdm.scytheback_caverns_2105",
        "in_lair": False,
        "enemies": [
            ("bmdm_young_red_1", "Sub-Adult Young Red Dragon", "young_red_dragon"),
        ],
    },
    "encounter.bmdm.2105_dakack_lethal": {
        "title": "Adult Red Dragon Dakack in Lair",
        "location": "loc.bmdm.scytheback_caverns_2105",
        "in_lair": True,
        "enemies": [
            ("bmdm_dakack_1", "Dakack (Adult Red Dragon)", "adult_red_dragon:lair"),
        ],
    },
    "encounter.bmdm.2105_scytheback_lethal": {
        "title": "Ancient Red Dragon Scytheback in Lair",
        "location": "loc.bmdm.scytheback_caverns_2105",
        "in_lair": True,
        "enemies": [
            ("bmdm_scytheback_1", "Scytheback (Ancient Red Dragon)", "ancient_red_dragon:lair"),
        ],
    },
    "encounter.bmdm.1307_naomi_glade": {
        "title": "Sorceress Naomi & Her Dryad Sanctuary",
        "location": "loc.bmdm.naomis_island_1307",
        "in_lair": False,
        "enemies": [
            ("bmdm_naomi_1", "Sorceress Naomi", "naomi_sorceress"),
            ("bmdm_dryad_1", "Grove Dryad", "dryad"),
            ("bmdm_dryad_2", "Grove Dryad", "dryad"),
            ("bmdm_dryad_3", "Grove Dryad", "dryad"),
        ],
    },
    "encounter.bmdm.1309_slopes_flyers": {
        "title": "Chimera & Gargoyles Over the Viz Ledge",
        "location": "loc.bmdm.mountain_slopes_1309",
        "in_lair": False,
        "enemies": [
            ("bmdm_chimera_1", "Mountain Chimera", "chimera"),
            ("bmdm_gargoyle_1", "Basalt Gargoyle", "gargoyle"),
            ("bmdm_gargoyle_2", "Basalt Gargoyle", "gargoyle"),
        ],
    },
    "encounter.bmdm.1309_wizard_defiance_lethal": {
        "title": "Wizard of the Isle & Cee-Three",
        "location": "loc.bmdm.wizards_isle_1309",
        "in_lair": False,
        "bound_guardian_pair": ("bmdm_cee_three_1", "bmdm_wizard_1"),
        "enemies": [
            ("bmdm_wizard_1", "Wizard of the Isle", "wizard_of_the_isle"),
            ("bmdm_cee_three_1", "Cee-Three (Shield Guardian)", "cee_three:bound=bmdm_wizard_1"),
        ],
    },
}

VALID_DRAGON_MOUNTAIN_SLICES: frozenset[str] = frozenset({"slice1", "slice2"})
DRAGON_MOUNTAIN_PRESERVED_SLICE2_NOTE = (
    "Your expedition has already reached Naomi's Island and The Mountain That Fell; "
    "resumed your current progress instead of restarting in the Dragonbone Peaks."
)

DRAGON_MOUNTAIN_SLICE1_ALLOWED_METHODS: frozenset[str] = frozenset(
    {
        "travel_to",
        "unlock_slice2",
        "short_rest",
        "long_rest",
        "buy_supply",
        "arm_fire_resistance",
        "arm_anchor_bolts",
        "brief_with_ingwold",
        "survey_ruins_1902",
        "reclaim_silver_mines_1902",
        "scout_caverns_2105",
        "resolve_dragon_alliance_2105",
        "file_slice1_debrief",
        "start_tactical_combat",
    }
)

DRAGON_MOUNTAIN_SLICE2_ALLOWED_METHODS: frozenset[str] = DRAGON_MOUNTAIN_SLICE1_ALLOWED_METHODS | frozenset(
    {
        "resolve_naomi_1307",
        "ascend_perimeter_1309",
        "harvest_viz_ledge_1309",
        "test_riddle_rumor_1309",
        "resolve_wizard_1309",
        "complete_arc_debrief",
    }
)


# ---------------------------------------------------------------------------
# Strict Command Parameter Schemas (Zero Implicit Coercion, Extra Forbidden)
# ---------------------------------------------------------------------------


class _StrictParams(BaseModel):
    model_config = ConfigDict(extra="forbid")


class _EmptyParams(_StrictParams):
    pass


class _TravelParams(_StrictParams):
    destination: StrictStr = Field(min_length=1)


class _BuySupplyParams(_StrictParams):
    item_id: StrictStr = Field(min_length=1)


class _Reclaim1902Params(_StrictParams):
    approach: Literal["stealth_piton", "combat_victory"]


class _Resolve2105Params(_StrictParams):
    approach: Literal[
        "disrupt_raven_pact",
        "tribute_parley",
        "young_dragon_victory",
        "dakack_victory",
        "scytheback_victory",
    ]


class _Resolve1307Params(_StrictParams):
    approach: Literal["diplomatic_parley", "combat_victory"]


class _Harvest1309Params(_StrictParams):
    approach: Literal["stealth_harvest", "combat_victory"]


class _ResolveWizard1309Params(_StrictParams):
    approach: Literal["accept_escort_accord", "defiance_victory"]


class _StartCombatParams(_StrictParams):
    encounter_id: StrictStr = Field(min_length=1)


_DRAGON_MOUNTAIN_PARAM_SCHEMAS: dict[str, type[BaseModel]] = {
    "travel_to": _TravelParams,
    "unlock_slice2": _EmptyParams,
    "short_rest": _EmptyParams,
    "long_rest": _EmptyParams,
    "buy_supply": _BuySupplyParams,
    "arm_fire_resistance": _EmptyParams,
    "arm_anchor_bolts": _EmptyParams,
    "brief_with_ingwold": _EmptyParams,
    "survey_ruins_1902": _EmptyParams,
    "reclaim_silver_mines_1902": _Reclaim1902Params,
    "scout_caverns_2105": _EmptyParams,
    "resolve_dragon_alliance_2105": _Resolve2105Params,
    "file_slice1_debrief": _EmptyParams,
    "resolve_naomi_1307": _Resolve1307Params,
    "ascend_perimeter_1309": _EmptyParams,
    "harvest_viz_ledge_1309": _Harvest1309Params,
    "test_riddle_rumor_1309": _EmptyParams,
    "resolve_wizard_1309": _ResolveWizard1309Params,
    "complete_arc_debrief": _EmptyParams,
    "start_tactical_combat": _StartCombatParams,
}


# ---------------------------------------------------------------------------
# Pure Helpers (Session Serialization, Text Lookup, Unit Spawn, Ledger Merge)
# ---------------------------------------------------------------------------


def dump_dragon_mountain_session(sess: DragonMountainSession) -> str:
    return json.dumps(sess.export_schema13_payload(), sort_keys=True)


def current_description(sess: DragonMountainSession) -> str:
    cat_name, asset_id = DRAGON_MOUNTAIN_LOCATION_TEXT[sess.state.location_id]
    cat = load_catalog(cat_name, approved=True)
    by_id = {asset.id: asset.text for asset in cat.assets}
    return by_id[asset_id]


def spawn_dragon_mountain_unit(actor_id: str, name: str, creature_spec: str, x: int, y: int) -> Unit:
    """Create a live 3D tactical Unit backed by exact SRD 5.2 / X1 Dragon Mountain stats."""
    parts = creature_spec.split(":")
    creature_id = parts[0]
    in_lair = "lair" in parts[1:]
    bound_master_id: str | None = None
    for tag in parts[1:]:
        if tag.startswith("bound="):
            bound_master_id = tag.removeprefix("bound=")
    block = resolve_dragon_mountain_creature(creature_id)
    kind = DRAGON_MOUNTAIN_SPRITE_KINDS.get(creature_id, "red_dragon")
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
    apply_dragon_mountain_block(
        unit,
        block,
        in_lair=in_lair,
        bound_master_id=bound_master_id,
    )
    return unit


def _resources_party_xp(resources: ArcSharedResources) -> int:
    return sum(int(getattr(r, "xp", 0)) for r in resources.party_records.values())


def _sync_resources_into_dragon_mountain(resources: ArcSharedResources, sess: DragonMountainSession) -> None:
    sess.state.party_gp = max(0, int(resources.party_gp))
    sess.state.party_xp = _resources_party_xp(resources)
    sess.state.elapsed_rounds = max(sess.state.elapsed_rounds, int(resources.elapsed_rounds))
    sess.sync_cross_arc_facts(
        raven_cipher_known=is_factual_gate_satisfied(resources.k1_factions, "fact.bm.1807.scytheback_cipher"),
        fallen_dragon_known=is_factual_gate_satisfied(resources.k1_factions, "fact.bmo.1706_dragon_carcass"),
        sapphire_bond_known=is_factual_gate_satisfied(resources.k1_factions, "fact.bmsb.sapphire_wizard_bond"),
    )


def _load_dragon_mountain_from_resources(
    snapshot: ArcSliceSnapshot,
    resources: ArcSharedResources,
) -> DragonMountainSession | None:
    if not snapshot.snapshot_json:
        return None
    try:
        sess = DragonMountainSession.from_payload(json.loads(snapshot.snapshot_json))
    except Exception as exc:
        raise ArcCorruptStateError(
            f"corrupt_dragon_mountain_snapshot:{exc}",
            code="corrupt_dragon_mountain_snapshot",
            arc="dragon_mountain",
        ) from exc
    _sync_resources_into_dragon_mountain(resources, sess)
    return sess


def _create_fresh_dragon_mountain_from_resources(
    resources: ArcSharedResources,
    req_slice: ArcSlice = "slice1",
) -> DragonMountainSession:
    sess = DragonMountainSession(slice_unlocked=2 if req_slice == "slice2" else 1)
    _sync_resources_into_dragon_mountain(resources, sess)
    if req_slice == "slice2":
        sess.state.location_id = "loc.bmdm.naomis_island_1307"
    return sess


def _merged_dragon_mountain_ledgers(
    resources: ArcSharedResources,
    sess: DragonMountainSession,
) -> tuple[FactionLedgerState, TravelLedgerState]:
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
        for kid in BLACKMARSH_CORE_KNOWLEDGE:
            if kid not in k1.knowledge:
                k1.knowledge[kid] = KnowledgeEntry(knowledge_id=kid, status="unheard")

    for fid, fstanding in sess.state.k1_factions.standings.items():
        if fid in BLACKMARSH_FACTIONS:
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
            clocks=BLACKMARSH_CORE_CLOCKS,
            signals=BLACKMARSH_BORDERS_SIGNALS,
            large_forces=BLACKMARSH_BASELINE_LARGE_FORCES,
            initial_rations_days=max(6, resources.k3_travel.supplies.rations_days),
            initial_water_days=max(6, resources.k3_travel.supplies.water_days),
        )
    else:
        for cid, cspec in BLACKMARSH_CORE_CLOCKS.items():
            if cid not in k3.clocks:
                k3.clocks[cid] = AwayClockState(
                    clock_id=cid,
                    status="dormant",
                    trigger_mode=cspec.trigger_mode,
                    deadline_rounds=cspec.deadline_rounds,
                    max_stages=len(cspec.stage_ids),
                )
    for cid, cstate in sess.state.k3_travel.clocks.items():
        if cid in DRAGON_MOUNTAIN_K3_CLOCKS:
            k3.clocks[cid] = cstate.model_copy(deep=True)
    k3.supplies.rations_days = max(0, int(sess.state.rations_days))
    return k1, k3


def settle_dragon_mountain_victory(sess: DragonMountainSession, encounter_id: str) -> str:
    if encounter_id == "encounter.bmdm.1902_silver_mines":
        return sess.reclaim_silver_mines_1902(approach="combat_victory")
    if encounter_id == "encounter.bmdm.2105_young_red_dragon":
        return sess.resolve_dragon_alliance_2105(approach="young_dragon_victory")
    if encounter_id == "encounter.bmdm.2105_dakack_lethal":
        return sess.resolve_dragon_alliance_2105(approach="dakack_victory")
    if encounter_id == "encounter.bmdm.2105_scytheback_lethal":
        return sess.resolve_dragon_alliance_2105(approach="scytheback_victory")
    if encounter_id == "encounter.bmdm.1307_naomi_glade":
        return sess.resolve_naomi_1307(approach="combat_victory")
    if encounter_id == "encounter.bmdm.1309_slopes_flyers":
        return sess.harvest_viz_ledge_1309(approach="combat_victory")
    if encounter_id == "encounter.bmdm.1309_wizard_defiance_lethal":
        return sess.resolve_wizard_1309(approach="defiance_victory")
    return f"Victory in {encounter_id}."


def _build_dragon_mountain_view_dict(
    resources: ArcSharedResources,
    sess: DragonMountainSession,
    stored_messages: list[str],
) -> dict[str, Any]:
    loc = sess.state.location_id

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
            "arc": "dragon_mountain",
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
        cost_str = f" · {cost} gp skiff charter" if cost > 0 else " · Overland / Causeway"
        travel_legs.append(
            _act(
                f"bmdm:travel:{dest}",
                f"Travel to {DRAGON_MOUNTAIN_LOCATION_TITLES[dest]}",
                "travel_to",
                {"destination": dest},
                detail=f"{hrs} hr{cost_str}",
                enabled=sess.state.party_gp >= cost,
                reason=f"Requires {cost} gp charter." if sess.state.party_gp < cost else None,
                variant="travel",
            )
        )

    actions: list[dict[str, Any]] = []

    # Universal combat preparation actions when held
    if not sess.state.fire_resistance_armed and (
        sess.state.dragon_scale_ward_owned or sess.state.supply_stock.get("fire_resistance_draught", 0) > 0
    ):
        label = (
            "Invoke Scytheback's Dragon-Scale Ward (Fire Resistance Next Battle)"
            if sess.state.dragon_scale_ward_owned
            else "Drink Fire-Resistance Draught (Fire Resistance Next Battle)"
        )
        actions.append(
            _act(
                "bmdm:prep:fire_res",
                label,
                "arm_fire_resistance",
                detail="Halves Fire Breath and draconic Fire damage in the next battle.",
                category="prep",
                variant="primary",
            )
        )
    if sess.state.supply_stock.get("silvered_anchor_bolts", 0) > 0 and not sess.state.anchor_bolts_armed:
        actions.append(
            _act(
                "bmdm:prep:anchor_bolts",
                "Load Silvered Anchor-Bolts (+1 Attack Next Battle)",
                "arm_anchor_bolts",
                detail="Weighted Dragonbone bolts grant +1 to attack rolls in the next tactical battle.",
                category="prep",
                variant="primary",
            )
        )

    # Site-specific actions
    if loc == "loc.bmdm.ethanfeld_1506":
        if not sess.state.ingwold_briefed:
            actions.append(
                _act(
                    "bmdm:1506:brief",
                    "Consult Lord Ingwold on Dragonbone Routes",
                    "brief_with_ingwold",
                    detail="Charts the burned silver mines and volcanic vents; awards a Fire-Resistance Draught if you bring Dragonbone Foothills or Raven proof.",
                    variant="primary",
                )
            )
        if not sess.state.slice2_unlocked:
            actions.append(
                _act(
                    "bmdm:unlock_slice2",
                    "Chart Smoking Bay Islands (Naomi's Island & The Mountain That Fell)",
                    "unlock_slice2",
                    detail="Opens sea crossings to Naomi's Island and The Mountain That Fell.",
                    variant="primary",
                )
            )
        if not sess.state.slice1_debriefed and (
            sess.state.alliance_2105_outcome != "unresolved"
            or sess.state.silver_mines_1902_outcome != "unresolved"
        ):
            actions.append(
                _act(
                    "bmdm:1506:debrief_slice1",
                    "File Dragonbone Dossier with Lord Ingwold (+10,000 XP, +150–250 gp)",
                    "file_slice1_debrief",
                    detail="Completes the Dragonbone survey and unlocks sea-charts to Naomi's Island and The Mountain That Fell.",
                    variant="primary",
                )
            )
        if sess.state.wizard_1309_outcome != "unresolved" and not sess.state.arc_debriefed:
            actions.append(
                _act(
                    "bmdm:1506:debrief_arc",
                    "Seal Full Dragon Alliances & Mountain Chronicle",
                    "complete_arc_debrief",
                    detail="Records the complete expedition chronicle across the Dragonbone Peaks and The Mountain That Fell.",
                    variant="primary",
                )
            )
        for item_id, spec in DRAGON_MOUNTAIN_SUPPLY_CATALOG.items():
            price = sess.ostrobard_price(item_id)
            actions.append(
                _act(
                    f"bmdm:buy:{item_id}",
                    f"Buy {spec['label']} ({price} gp)",
                    "buy_supply",
                    {"item_id": item_id},
                    detail=str(spec["summary"]),
                    enabled=sess.state.party_gp >= price,
                    reason=f"Requires {price} gp." if sess.state.party_gp < price else None,
                    category="supply",
                )
            )

    elif loc == "loc.bmdm.ruined_settlement_1902":
        if not sess.state.ruins_1902_surveyed:
            actions.append(
                _act(
                    "bmdm:1902:survey",
                    "Survey Charred Silver Ruins & Recover Raven Satchel (+10,000 XP)",
                    "survey_ruins_1902",
                    detail="Verifies the ruined silver veins and tracks the Raven courier road toward Dragonbone Caverns.",
                    variant="primary",
                )
            )
        if sess.state.silver_mines_1902_outcome == "unresolved":
            can_stealth = sess.state.ruins_1902_surveyed or sess.state.supply_stock.get("cliff_piton_kit", 0) > 0
            actions.append(
                _act(
                    "bmdm:1902:stealth_mines",
                    "Slip Into the Timbered Silver Adits Undetected (+22,000 XP, +600 gp)",
                    "reclaim_silver_mines_1902",
                    {"approach": "stealth_piton"},
                    detail="Hauls out 600 gp of Ostrobard silver bullion beneath the nesting flyers.",
                    enabled=can_stealth,
                    reason="Survey the burned silver ruins or bring a Cliff Piton Kit first." if not can_stealth else None,
                    variant="primary",
                )
            )
            actions.append(
                _act(
                    "bmdm:1902:combat_mines",
                    "Fight the Wyvern & Manticore Over the Slag Heaps",
                    "start_tactical_combat",
                    {"encounter_id": "encounter.bmdm.1902_silver_mines"},
                    detail="Aerial clash against a venomous Wyvern and spike-hurling Manticore (+15 Ostrobard standing).",
                    variant="combat",
                )
            )

    elif loc == "loc.bmdm.scytheback_caverns_2105":
        if not sess.state.caverns_2105_scouted:
            actions.append(
                _act(
                    "bmdm:2105:scout",
                    "Scout Outer Basalt Vents & Raven Pickets (+12,000 XP)",
                    "scout_caverns_2105",
                    detail="Confirms Ancient Red Dragon Scytheback, adult mate Dakack, and two remaining sub-adult young.",
                    variant="primary",
                )
            )
        if sess.state.alliance_2105_outcome == "unresolved":
            can_disrupt = bool(
                sess.state.raven_cipher_known or sess.state.fallen_dragon_known or sess.state.caverns_2105_scouted
            )
            actions.append(
                _act(
                    "bmdm:2105:disrupt_pact",
                    "Expose Raven Failures & Sever Scytheback's Alliance (+30,000 XP, +1,200 gp)",
                    "resolve_dragon_alliance_2105",
                    {"approach": "disrupt_raven_pact"},
                    detail="Uses Raven Sanctuary cipher or Dragonbone Foothills proof to break the Raven-dragon pact and earn the Dragon-Scale Ward.",
                    enabled=can_disrupt,
                    reason="Scout the cavern vents or bring Raven Sanctuary or Dragonbone Foothills proof first." if not can_disrupt else None,
                    variant="primary",
                )
            )
            actions.append(
                _act(
                    "bmdm:2105:tribute_parley",
                    "Offer 300 gp Silver Tribute for a Northern Ridge Truce (+30,000 XP, +1,200 gp salvage)",
                    "resolve_dragon_alliance_2105",
                    {"approach": "tribute_parley"},
                    detail="Parleys in Draconic to spare Ethanfeld and claims cast-off Bright Empire relics + Dragon-Scale Ward.",
                    enabled=sess.state.party_gp >= 300,
                    reason="Requires 300 gp silver tribute." if sess.state.party_gp < 300 else None,
                )
            )
            actions.append(
                _act(
                    "bmdm:2105:combat_young",
                    "Engage Sub-Adult Young Red Dragon in Outer Gallery",
                    "start_tactical_combat",
                    {"encounter_id": "encounter.bmdm.2105_young_red_dragon"},
                    detail="Young Red Dragon with a 30 ft cone of Fire Breath — prepare Fire Resistance first.",
                    variant="combat",
                )
            )
        # Optional unmodified apex confrontations always clearly labeled with lethal warning
        if sess.state.alliance_2105_outcome not in {"dakack_slain", "scytheback_slain"}:
            actions.append(
                _act(
                    "bmdm:2105:combat_dakack",
                    "Challenge Adult Red Dragon Dakack in Lair (Extreme Danger)",
                    "start_tactical_combat",
                    {"encounter_id": "encounter.bmdm.2105_dakack_lethal"},
                    detail="Adult Red Dragon in its volcanic lair with devastating 60 ft Fire Breath and Legendary Actions.",
                    variant="warning",
                )
            )
        if sess.state.alliance_2105_outcome != "scytheback_slain":
            actions.append(
                _act(
                    "bmdm:2105:combat_scytheback",
                    "Challenge Ancient Red Dragon Scytheback in Lair (Extreme Danger)",
                    "start_tactical_combat",
                    {"encounter_id": "encounter.bmdm.2105_scytheback_lethal"},
                    detail="Ancient Red Dragon in her lair with cataclysmic 90 ft Fire Breath — an apex voluntary duel.",
                    variant="warning",
                )
            )

    elif loc == "loc.bmdm.naomis_island_1307":
        if sess.state.naomi_1307_outcome == "unresolved":
            actions.append(
                _act(
                    "bmdm:1307:parley",
                    "Hold Outside the Kelp Line & Parley with Sorceress Naomi (+18,000 XP, Tide-Chart)",
                    "resolve_naomi_1307",
                    {"approach": "diplomatic_parley"},
                    detail="Resists dryad glamour (aided by Smoke-Ward Incense or Sapphire Enchantress news) to win Naomi's leeward tide-chart.",
                    variant="primary",
                )
            )
            actions.append(
                _act(
                    "bmdm:1307:combat",
                    "Force Landing Against Sorceress Naomi & Three Dryads",
                    "start_tactical_combat",
                    {"encounter_id": "encounter.bmdm.1307_naomi_glade"},
                    detail="Battle against Sorceress Naomi's protective wards and three magic-resistant Dryads.",
                    variant="combat",
                )
            )

    elif loc == "loc.bmdm.mountain_slopes_1309":
        if not sess.state.slopes_1309_ascended:
            actions.append(
                _act(
                    "bmdm:1309:ascend",
                    "Scale the Beachless Basalt Cliff Perimeter (+10,000 XP)",
                    "ascend_perimeter_1309",
                    detail="Uses Fly or Wind Walk, Naomi's Tide-Chart, or a Piton Kit and Athletics to reach the Wizard's Isle causeway.",
                    variant="primary",
                )
            )
        elif sess.state.viz_ledge_1309_outcome == "unresolved":
            actions.append(
                _act(
                    "bmdm:1309:stealth_viz",
                    "Time the Chimera's Shadow & Pry the Lower Viz Seam (+16,000 XP, +6 Viz)",
                    "harvest_viz_ledge_1309",
                    {"approach": "stealth_harvest"},
                    detail="Recovers 6 raw Viz crystals from the volcanic seam without fighting the flyers.",
                    variant="primary",
                )
            )
            actions.append(
                _act(
                    "bmdm:1309:combat_flyers",
                    "Battle the Chimera & Two Gargoyles Over the Viz Ledge",
                    "start_tactical_combat",
                    {"encounter_id": "encounter.bmdm.1309_slopes_flyers"},
                    detail="Aerial clash against a fire-breathing Chimera and swooping Basalt Gargoyles.",
                    variant="combat",
                )
            )

    elif loc == "loc.bmdm.wizards_isle_1309":
        if not sess.state.riddle_06_refuted:
            actions.append(
                _act(
                    "bmdm:1309:test_riddle",
                    "Ask Cee-Three About the Tavern Riddle Rumor (Refute Rumor 6, +4,000 XP)",
                    "test_riddle_rumor_1309",
                    detail="Tests Rumor 6 firsthand (FALSE: the Wizard neither holds riddle contests nor lets visitors stay).",
                    variant="primary",
                )
            )
        if sess.state.wizard_1309_outcome == "unresolved":
            actions.append(
                _act(
                    "bmdm:1309:escort_accord",
                    "Honor the Wizard's Warning & Accept Cee-Three's Escort (+12,000 XP, +2 Viz)",
                    "resolve_wizard_1309",
                    {"approach": "accept_escort_accord"},
                    detail="Peaceful departure (enriched by news of the Sapphire Enchantress); returns safely to Ethanfeld with a Safe-Conduct seal.",
                    variant="primary",
                )
            )
            actions.append(
                _act(
                    "bmdm:1309:combat_defiance",
                    "Defy Expulsion — Battle Wizard of the Isle & Cee-Three (Extreme Danger)",
                    "start_tactical_combat",
                    {"encounter_id": "encounter.bmdm.1309_wizard_defiance_lethal"},
                    detail="Archmage with Magic Resistance and Shield, paired with his regenerating bound Shield Guardian.",
                    variant="warning",
                )
            )

    actions.append(_act("bmdm:rest:short", "Short Rest (1 hr)", "short_rest", category="rest"))
    can_long_rest = loc == "loc.bmdm.ethanfeld_1506" or (
        loc == "loc.bmdm.naomis_island_1307" and sess.state.naomi_1307_outcome != "unresolved"
    )
    actions.append(
        _act(
            "bmdm:rest:long",
            "Long Rest (8 hr)",
            "long_rest",
            enabled=can_long_rest,
            reason="Long Rest requires a fortified haven (Ethanfeld or pacified Naomi's Island)." if not can_long_rest else None,
            category="rest",
        )
    )

    factions = [
        {
            "faction_id": fid,
            "name": BLACKMARSH_FACTIONS[fid].name,
            "leader": BLACKMARSH_FACTIONS[fid].leader_name,
            "reputation": fs.reputation,
            "tier": fs.tier,
            "price_multiplier": STANDING_PRICE_MULTIPLIERS.get(fs.tier, 1.0),
            "known": fs.known_to_party,
        }
        for fid, fs in sess.state.k1_factions.standings.items()
        if fid in BLACKMARSH_FACTIONS
    ]
    knowledge = [
        {
            "knowledge_id": kid,
            "status": ke.status,
            "summary": DRAGON_MOUNTAIN_KNOWLEDGE[kid].summary,
            "canonical_truth": DRAGON_MOUNTAIN_KNOWLEDGE[kid].canonical_truth,
            "evidence_note": ke.evidence_note,
        }
        for kid, ke in sess.state.k1_factions.knowledge.items()
        if kid in DRAGON_MOUNTAIN_KNOWLEDGE and ke.status != "unheard"
    ]
    clocks = [
        {
            "clock_id": cid,
            "label": DRAGON_MOUNTAIN_K3_CLOCKS[cid].label,
            "status": cs.status,
            "elapsed_rounds": cs.elapsed_rounds,
            "deadline_rounds": cs.deadline_rounds,
            "stage": cs.stage,
            "max_stages": cs.max_stages,
            "stages_fired": list(cs.stages_fired),
        }
        for cid, cs in sess.state.k3_travel.clocks.items()
        if cid in DRAGON_MOUNTAIN_K3_CLOCKS
    ]
    # A foe who is dead, beaten or driven off is no longer there to be seen. Slipping past
    # them, or slaying one young dragon of Scytheback's brood, leaves the rest in place.
    dst = sess.state
    portrait_keys = {
        "loc.bmdm.ethanfeld_1506": ["ingwold"],
        "loc.bmdm.ruined_settlement_1902": ["wyvern", "manticore"] if dst.silver_mines_1902_outcome != "combat_cleared" else [],
        "loc.bmdm.scytheback_caverns_2105": ["red_dragon"] if dst.alliance_2105_outcome != "scytheback_slain" else [],
        "loc.bmdm.naomis_island_1307": ["naomi", "dryad"] if dst.naomi_1307_outcome != "combat_cleared" else [],
        "loc.bmdm.mountain_slopes_1309": ["chimera", "gargoyle"] if dst.viz_ledge_1309_outcome != "combat_cleared" else [],
        "loc.bmdm.wizards_isle_1309": ["wizard_of_the_isle", "cee_three"] if dst.wizard_1309_outcome != "defiance_victory" else [],
    }.get(loc, [])
    portraits = [
        {
            "id": f"bmdm:{k}",
            "name": DRAGON_MOUNTAIN_PORTRAITS[k][0],
            "role": DRAGON_MOUNTAIN_PORTRAITS[k][1],
            "url": DRAGON_MOUNTAIN_PORTRAITS[k][2],
        }
        for k in portrait_keys
    ]

    ending_text: str | None = None
    if sess.state.arc_debriefed or sess.ending_summary():
        cat2 = load_catalog("blackmarsh_dragon_mountain_slice2", approved=True)
        ending_text = next((a.text for a in cat2.assets if a.id == "bmdm2.ending.arc_complete"), sess.ending_summary())

    return {
        "slice": "slice2" if sess.state.slice2_unlocked else "slice1",
        "title": "Dragon Alliances & the Mountain",
        "location_id": loc,
        "location_name": DRAGON_MOUNTAIN_LOCATION_TITLES[loc],
        "hex_code": LOCATIONS_HEX[loc],
        "description": current_description(sess),
        "scene_url": DRAGON_MOUNTAIN_SCENES[loc],
        "map_url": DRAGON_MOUNTAIN_MAP_URL,
        "portraits": portraits,
        "party_xp": sess.state.party_xp,
        "party_gp": sess.state.party_gp,
        "elapsed_rounds": sess.state.elapsed_rounds,
        "rations_days": sess.state.rations_days,
        "viz_collected": sess.state.viz_collected,
        "supply_stock": dict(sorted(sess.state.supply_stock.items())),
        "fire_resistance_armed": sess.state.fire_resistance_armed,
        "anchor_bolts_armed": sess.state.anchor_bolts_armed,
        "dragon_scale_ward_owned": sess.state.dragon_scale_ward_owned,
        "naomi_tide_chart_owned": sess.state.naomi_tide_chart_owned,
        "slopes_1309_ascended": sess.state.slopes_1309_ascended,
        "slopes_1309_ascent_method": sess.state.slopes_1309_ascent_method,
        "riddle_06_refuted": sess.state.riddle_06_refuted,
        "raven_cipher_known": sess.state.raven_cipher_known,
        "fallen_dragon_known": sess.state.fallen_dragon_known,
        "sapphire_bond_known": sess.state.sapphire_bond_known,
        "site_status": sess.site_status_summary(),
        "factions": factions,
        "knowledge": knowledge,
        "clocks": clocks,
        "travel_legs": travel_legs,
        "actions": actions,
        "messages": list(stored_messages or [current_description(sess)]),
        "ending_text": ending_text,
        "can_advance_slice2": not sess.state.slice2_unlocked,
    }


class DragonMountainArcAdapter:
    """Typed ``RegionalArcAdapter`` implementation for Dragon Alliances & the Mountain (Slice 1 + 2)."""

    descriptor = ArcAdapterDescriptor(
        arc="dragon_mountain",
        supported_slices=("slice1", "slice2"),
        entry_methods=("enter_dragon_mountain", "advance_dragon_mountain_slice2"),
        slice2_advance_methods=("advance_dragon_mountain_slice2",),
        combat_launch_method="start_tactical_combat",
        method_aliases={},
        allowed_methods_by_slice={
            "slice1": DRAGON_MOUNTAIN_SLICE1_ALLOWED_METHODS,
            "slice2": DRAGON_MOUNTAIN_SLICE2_ALLOWED_METHODS,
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
            arc="dragon_mountain",
            method=request.method,
            code_prefix="destructive_dragon_mountain_transition_rejected",
        )
        is_advance = bool(request.advance_slice2 or request.method == "advance_dragon_mountain_slice2")
        allowed_keys = set() if is_advance else {"slice"}
        extra_keys = sorted(k for k in request.params if k not in allowed_keys)
        if extra_keys:
            raise ArcInvalidParamsError(
                f"unexpected_dragon_mountain_entry_params:{','.join(extra_keys)}",
                code="unexpected_dragon_mountain_entry_params",
                arc="dragon_mountain",
                method=request.method,
            )

        if is_advance:
            req_slice: str = "slice2"
        elif "slice" in request.params:
            raw_slice = request.params["slice"]
            if type(raw_slice) is not str or raw_slice not in VALID_DRAGON_MOUNTAIN_SLICES:
                raise ArcInvalidParamsError(
                    f"invalid_dragon_mountain_slice:{raw_slice!r}",
                    code="invalid_dragon_mountain_slice",
                    arc="dragon_mountain",
                    method=request.method,
                )
            req_slice = raw_slice
        elif request.requested_slice is not None:
            if request.requested_slice not in VALID_DRAGON_MOUNTAIN_SLICES:
                raise ArcInvalidParamsError(
                    f"invalid_dragon_mountain_slice:{request.requested_slice!r}",
                    code="invalid_dragon_mountain_slice",
                    arc="dragon_mountain",
                    method=request.method,
                )
            req_slice = request.requested_slice
        else:
            req_slice = snapshot.slice or "slice1"

        if snapshot.snapshot_json is None and snapshot.slice is not None:
            raise ArcCorruptStateError(
                f"missing_stored_dragon_mountain_snapshot:{snapshot.slice!r}",
                code="missing_stored_dragon_mountain_snapshot",
                arc="dragon_mountain",
            )

        res = resources.clone()
        notes: list[str] = []
        dmsess = _load_dragon_mountain_from_resources(snapshot, res)
        if dmsess is None:
            dmsess = _create_fresh_dragon_mountain_from_resources(res, req_slice)  # type: ignore[arg-type]
            transition: ArcEntryTransition = "fresh"
        elif dmsess.state.slice2_unlocked and req_slice == "slice1":
            transition = "preserved_slice2_over_slice1"
            notes.append(DRAGON_MOUNTAIN_PRESERVED_SLICE2_NOTE)
        elif not dmsess.state.slice2_unlocked and req_slice == "slice2":
            dmsess.unlock_slice2()
            transition = "promoted_slice2"
        else:
            transition = "resumed"

        xp_before = _resources_party_xp(res)
        gp_before = res.party_gp
        rounds_before = res.elapsed_rounds
        effective_slice: ArcSlice = "slice2" if dmsess.state.slice2_unlocked else "slice1"
        messages = notes + [current_description(dmsess)]
        xp_delta = max(0, int(dmsess.state.party_xp) - xp_before)
        gp_delta = int(dmsess.state.party_gp) - gp_before
        rounds_delta = max(0, int(dmsess.state.elapsed_rounds) - rounds_before)
        k1, k3 = _merged_dragon_mountain_ledgers(res, dmsess)

        staged = ArcSliceSnapshot(
            arc="dragon_mountain",
            slice=effective_slice,
            snapshot_json=dump_dragon_mountain_session(dmsess),
            messages=messages,
        )
        return ArcEntryOutcome(
            arc="dragon_mountain",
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
                    f"missing_stored_dragon_mountain_snapshot:{snapshot.slice!r}",
                    code="missing_stored_dragon_mountain_snapshot",
                    arc="dragon_mountain",
                )
            return ArcResumeOutcome(
                arc="dragon_mountain",
                present=False,
                staged_snapshot=snapshot.model_copy(deep=True),
            )
        res = resources.clone()
        dmsess = _load_dragon_mountain_from_resources(snapshot, res)
        assert dmsess is not None
        effective_slice: ArcSlice = "slice2" if dmsess.state.slice2_unlocked else "slice1"
        k1, k3 = _merged_dragon_mountain_ledgers(res, dmsess)
        staged = ArcSliceSnapshot(
            arc="dragon_mountain",
            slice=effective_slice,
            snapshot_json=dump_dragon_mountain_session(dmsess),
            messages=list(snapshot.messages),
        )
        return ArcResumeOutcome(
            arc="dragon_mountain",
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
                arc="dragon_mountain",
                method=request.method,
                code_prefix="destructive_dragon_mountain_transition_rejected",
            )
            if request.params:
                extra = sorted(request.params)
                raise ArcInvalidParamsError(
                    f"unexpected_dragon_mountain_entry_params:{','.join(extra)}",
                    code="unexpected_dragon_mountain_entry_params",
                    arc="dragon_mountain",
                    method=request.method,
                )
            return ValidatedArcCommand(
                arc="dragon_mountain",
                method=request.method,
                canonical_method=request.method,
                params={},
                hub_hook=request.hub_hook,
                is_slice_advance=True,
            )

        effective_slice: ArcSlice = snapshot.slice if snapshot.slice in VALID_DRAGON_MOUNTAIN_SLICES else "slice1"
        allowed = self.descriptor.allowed_methods_by_slice.get(effective_slice, frozenset())
        if request.method not in allowed:
            raise ArcUnknownCommandError(
                f"unknown_dragon_mountain_method:{request.method}",
                code="unknown_dragon_mountain_method",
                arc="dragon_mountain",
                method=request.method,
            )
        reject_destructive_params(
            request.params,
            arc="dragon_mountain",
            method=request.method,
            code_prefix="destructive_dragon_mountain_transition_rejected",
        )
        schema = _DRAGON_MOUNTAIN_PARAM_SCHEMAS[request.method]
        validated = validate_typed_params(
            schema,
            request.params,
            arc="dragon_mountain",
            method=request.method,
            code_prefix="invalid_dragon_mountain_params",
        )
        return ValidatedArcCommand(
            arc="dragon_mountain",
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
                arc="dragon_mountain",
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
                arc="dragon_mountain",
                method=request.method,
                activate_arc=setup_out.activate_arc,
                staged_snapshot=setup_out.staged_snapshot,
                resource_delta=setup_out.resource_delta,
                combat_setup=setup_out.combat_setup,
                messages=setup_out.messages,
                rng_state=setup_out.rng_state,
            )

        res = resources.clone()
        dmsess = _load_dragon_mountain_from_resources(snapshot, res)
        if dmsess is None:
            dmsess = _create_fresh_dragon_mountain_from_resources(res, "slice1")

        xp_before = dmsess.state.party_xp
        gp_before = dmsess.state.party_gp
        rounds_before = dmsess.state.elapsed_rounds
        method = validated.canonical_method
        params = validated.params
        rest_recovery: ArcRestRecoveryKind = "none"
        update_last_rest_round = False
        hero_updates: dict[str, ArcHeroDelta] = {}
        note = ""

        try:
            if method == "travel_to":
                note = dmsess.travel_to(str(params["destination"]))
            elif method == "unlock_slice2":
                note = dmsess.unlock_slice2()
            elif method == "short_rest":
                note = dmsess.short_rest()
                rest_recovery = "short"
            elif method == "long_rest":
                note = dmsess.long_rest()
                rest_recovery = "long"
                update_last_rest_round = True
            elif method == "buy_supply":
                note = dmsess.buy_supply(str(params["item_id"]))
            elif method == "arm_fire_resistance":
                note = dmsess.arm_fire_resistance()
            elif method == "arm_anchor_bolts":
                note = dmsess.arm_anchor_bolts()
            elif method == "brief_with_ingwold":
                note = dmsess.brief_with_ingwold()
            elif method == "survey_ruins_1902":
                note = dmsess.survey_ruins_1902()
            elif method == "reclaim_silver_mines_1902":
                note = dmsess.reclaim_silver_mines_1902(approach=params["approach"])
            elif method == "scout_caverns_2105":
                note = dmsess.scout_caverns_2105()
            elif method == "resolve_dragon_alliance_2105":
                note = dmsess.resolve_dragon_alliance_2105(approach=params["approach"])
            elif method == "file_slice1_debrief":
                note = dmsess.file_slice1_debrief()
            elif method == "resolve_naomi_1307":
                best_save = max(
                    (
                        ((max(h.wisdom, h.charisma) - 10) // 2) + h.proficiency_bonus
                        for h in res.heroes
                        if not h.dead
                    ),
                    default=5,
                )
                note = dmsess.resolve_naomi_1307(
                    approach=params["approach"],
                    best_charisma_or_wis_save=best_save,
                )
            elif method == "ascend_perimeter_1309":
                living = [h for h in res.heroes if not h.dead]
                has_flight_magic = any(
                    ab in {"fly", "wind_walk"}
                    for h in living
                    for ab in h.granted_abilities
                )
                has_feather_fall = any("feather_fall" in h.granted_abilities for h in living)
                best_athletics = max(
                    (
                        ((h.strength - 10) // 2) + (h.proficiency_bonus if "athletics" in h.skills else 0)
                        for h in living
                    ),
                    default=3,
                )
                note, hp_dmg = dmsess.ascend_perimeter_1309(
                    has_flight_magic=has_flight_magic,
                    best_athletics_bonus=best_athletics,
                    has_feather_fall=has_feather_fall,
                )
                if hp_dmg > 0:
                    for hid, u in res.party_units.items():
                        if not u.dead and u.hp > 0:
                            hero_updates[hid] = ArcHeroDelta(hp=max(1, u.hp - hp_dmg))
            elif method == "harvest_viz_ledge_1309":
                note = dmsess.harvest_viz_ledge_1309(approach=params["approach"])
            elif method == "test_riddle_rumor_1309":
                note = dmsess.test_riddle_rumor_1309()
            elif method == "resolve_wizard_1309":
                note = dmsess.resolve_wizard_1309(approach=params["approach"])
            elif method == "complete_arc_debrief":
                note = dmsess.complete_arc_debrief()
        except (ValueError, KeyError) as exc:
            raise ArcTransitionRejectedError(str(exc), arc="dragon_mountain", method=request.method) from exc

        effective_slice: ArcSlice = "slice2" if dmsess.state.slice2_unlocked else "slice1"
        messages = [note] if note else [current_description(dmsess)]
        xp_delta = max(0, int(dmsess.state.party_xp) - int(xp_before))
        gp_delta = int(dmsess.state.party_gp) - int(gp_before)
        rounds_delta = max(0, int(dmsess.state.elapsed_rounds) - int(rounds_before))
        k1, k3 = _merged_dragon_mountain_ledgers(res, dmsess)

        staged = ArcSliceSnapshot(
            arc="dragon_mountain",
            slice=effective_slice,
            snapshot_json=dump_dragon_mountain_session(dmsess),
            messages=messages,
        )
        return ArcCommandOutcome(
            arc="dragon_mountain",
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
        dmsess = _load_dragon_mountain_from_resources(snapshot, res) if snapshot.snapshot_json else None
        in_slice2 = (
            snapshot.slice == "slice2" or (dmsess is not None and dmsess.state.slice2_unlocked)
        ) and bool(snapshot.snapshot_json)

        available_options: list[ArcProjectedOption] = []
        if not in_slice2:
            available_options.append(
                ArcProjectedOption(
                    id="blackmarsh_dragon_mountain_slice1",
                    arc="dragon_mountain",
                    slice="slice1",
                    title="Dragon Alliances — Ethanfeld, Silver Mines & Dragonbone Caverns",
                    subtitle="Ethanfeld Trailhead, Scytheback's Burned Silver Mines & Dragonbone Caverns",
                    level_band=[10, 11],
                    map_url=DRAGON_MOUNTAIN_MAP_URL,
                    started=(snapshot.slice == "slice1" and bool(snapshot.snapshot_json)),
                    active=(request.active_arc == "dragon_mountain" and snapshot.slice == "slice1"),
                    launch_intent=ArcLaunchIntentSpec(
                        arc="hub",
                        method="enter_dragon_mountain",
                        params={"slice": "slice1"},
                    ),
                )
            )
        available_options.append(
            ArcProjectedOption(
                id="blackmarsh_dragon_mountain_slice2",
                arc="dragon_mountain",
                slice="slice2",
                title="The Mountain That Fell — Naomi's Island & the Wizard's Isle",
                subtitle="Naomi's Dryad Island, Basalt Cliff Ascent, Viz-Ledge Flyers & Wizard of the Isle / Cee-Three",
                level_band=[11, 12],
                map_url=DRAGON_MOUNTAIN_SLICE2_MAP_URL,
                started=in_slice2,
                active=(request.active_arc == "dragon_mountain" and snapshot.slice == "slice2"),
                launch_intent=ArcLaunchIntentSpec(
                    arc="hub",
                    method="enter_dragon_mountain",
                    params={"slice": "slice2"},
                ),
            )
        )

        hub_hooks: list[ArcProjectedAction] = []
        if request.campaign_mode == "explore" and request.active_arc == "none" and request.at_castle_hub:
            dm_slice: ArcSlice = snapshot.slice if snapshot.slice in VALID_DRAGON_MOUNTAIN_SLICES else "slice1"
            resume_part = "Dragonbone Peaks" if dm_slice == "slice1" else "The Mountain That Fell"
            hub_hooks.append(
                ArcProjectedAction(
                    id="hub:dragon_mountain:enter",
                    label=f"Dragon Alliances & the Mountain (Resume — {resume_part})" if snapshot.snapshot_json else "Dragon Alliances & the Mountain (Levels 10–12)",
                    detail=(
                        "Ethanfeld Trailhead, Scytheback's Silver Mines, Scytheback & Dakack, "
                        "Naomi's Island, and The Mountain That Fell & Wizard of the Isle."
                    ),
                    arc="hub",
                    method="enter_dragon_mountain",
                    params={"slice": dm_slice},
                    variant="travel",
                )
            )

        arc_view = _build_dragon_mountain_view_dict(res, dmsess, list(snapshot.messages)) if dmsess is not None else None
        return ArcProjectionOutcome(
            arc="dragon_mountain",
            available_options=available_options,
            hub_hooks=hub_hooks,
            arc_view=arc_view,
            can_advance_slice2=(dmsess is not None and not dmsess.state.slice2_unlocked),
        )

    def setup_combat(
        self,
        snapshot: ArcSliceSnapshot,
        resources: ArcSharedResources,
        request: ArcCombatSetupRequest,
    ) -> ArcCombatSetupOutcome:
        res = resources.clone()
        dmsess = _load_dragon_mountain_from_resources(snapshot, res)
        if dmsess is None:
            dmsess = _create_fresh_dragon_mountain_from_resources(res, "slice1")
        effective_slice: ArcSlice = "slice2" if dmsess.state.slice2_unlocked else "slice1"

        enc_id = request.encounter_id
        spec = ENCOUNTER_SPECS.get(enc_id)
        if spec is None:
            raise ArcTransitionRejectedError(
                f"unknown_dragon_mountain_encounter:{enc_id}",
                code="unknown_dragon_mountain_encounter",
                arc="dragon_mountain",
                method="start_tactical_combat",
            )
        if enc_id == "encounter.bmdm.1309_slopes_flyers" and not dmsess.state.slopes_1309_ascended:
            raise ArcTransitionRejectedError(
                "must_ascend_1309_perimeter_first",
                code="must_ascend_1309_perimeter_first",
                arc="dragon_mountain",
                method="start_tactical_combat",
            )

        combatant_specs = [
            ArcCombatantSpec(
                actor_id=eid,
                name=ename,
                creature_ref=f"dragon_mountain:{cid}",
            )
            for eid, ename, cid in spec["enemies"]
        ]

        # Consume single-battle armed consumables cleanly on combat launch.
        fire_res_active = bool(dmsess.state.fire_resistance_armed)
        anchor_active = bool(dmsess.state.anchor_bolts_armed)
        dmsess.state.fire_resistance_armed = False
        dmsess.state.anchor_bolts_armed = False

        prep = ArcDragonMountainPrepConfig(
            fire_resistance_active=fire_res_active,
            anchor_bolts_active=anchor_active,
            in_lair=bool(spec.get("in_lair", False)),
            bound_guardian_pair=spec.get("bound_guardian_pair"),
        )
        extra_logs: list[tuple[str, str, str]] = []
        if fire_res_active:
            extra_logs.append(
                ("buff", "Fire-Resistance Ward", "Fire Resistance shields the party against Fire Breath and draconic flame this battle!")
            )
        if anchor_active:
            extra_logs.append(
                ("buff", "Silvered Anchor-Bolts", "Weighted Dragonbone bolts grant +1 to attack rolls this battle.")
            )
        if prep.in_lair:
            extra_logs.append(
                ("buff", "Draconic Lair", "Sulfurous Dragonbone lair heat empowers extra Legendary Resistance and Legendary Actions!")
            )
        if prep.bound_guardian_pair is not None:
            extra_logs.append(
                ("buff", "Bound Shield Guardian", "Cee-Three's golden plating resonates with the Wizard's amulet — half of damage to the Wizard transfers to Cee-Three!")
            )

        msg = f"Engaged {spec['title']}!"
        staged = ArcSliceSnapshot(
            arc="dragon_mountain",
            slice=effective_slice,
            snapshot_json=dump_dragon_mountain_session(dmsess),
            messages=[msg],
        )
        k1, k3 = _merged_dragon_mountain_ledgers(res, dmsess)
        return ArcCombatSetupOutcome(
            arc="dragon_mountain",
            activate_arc=True,
            staged_snapshot=staged,
            resource_delta=ArcResourceDelta(
                sync_gold=True,
                k1_factions=k1,
                k3_travel=k3,
            ),
            combat_setup=ArcCombatSetup(
                arc="dragon_mountain",
                encounter_id=enc_id,
                title=str(spec["title"]),
                combatant_specs=combatant_specs,
                can_withdraw=True,
                dragon_mountain_prep=prep,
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
            note = f"Defeated in {result.title}. The party withdraws to regroup and reconsider their approach."
            staged = ArcSliceSnapshot(
                arc="dragon_mountain",
                slice=snapshot.slice,
                snapshot_json=snapshot.snapshot_json,
                messages=[note],
            )
            return ArcSettlementOutcome(
                arc="dragon_mountain",
                outcome_kind="defeat",
                staged_snapshot=staged,
                resource_delta=ArcResourceDelta(recover_all_downed_to_1hp=True),
                messages=[note],
            )

        res = resources.clone()
        dmsess = _load_dragon_mountain_from_resources(snapshot, res)
        if dmsess is None:
            note = f"Victory in {result.title}!"
            return ArcSettlementOutcome(
                arc="dragon_mountain",
                outcome_kind="victory",
                staged_snapshot=ArcSliceSnapshot(
                    arc="dragon_mountain",
                    slice=snapshot.slice,
                    snapshot_json=snapshot.snapshot_json,
                    messages=[note],
                ),
                resource_delta=ArcResourceDelta(recover_all_downed_to_1hp=True),
                messages=[note],
            )

        xp_before = dmsess.state.party_xp
        gp_before = dmsess.state.party_gp
        rounds_before = dmsess.state.elapsed_rounds
        dm_note = settle_dragon_mountain_victory(dmsess, result.encounter_id)
        # Read after settlement: winning here may itself unlock Slice 2.
        effective_slice: ArcSlice = "slice2" if dmsess.state.slice2_unlocked else "slice1"
        messages = [f"Victory in {result.title}!", dm_note]
        xp_delta = max(0, int(dmsess.state.party_xp) - int(xp_before))
        gp_delta = int(dmsess.state.party_gp) - int(gp_before)
        rounds_delta = max(0, int(dmsess.state.elapsed_rounds) - int(rounds_before))
        k1, k3 = _merged_dragon_mountain_ledgers(res, dmsess)

        staged = ArcSliceSnapshot(
            arc="dragon_mountain",
            slice=effective_slice,
            snapshot_json=dump_dragon_mountain_session(dmsess),
            messages=messages,
        )
        return ArcSettlementOutcome(
            arc="dragon_mountain",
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
                arc="dragon_mountain",
                method="retreat",
            )
        note = f"Withdrew from {result.title} back to the trail."
        staged = ArcSliceSnapshot(
            arc="dragon_mountain",
            slice=snapshot.slice,
            snapshot_json=snapshot.snapshot_json,
            messages=[note],
        )
        return ArcSettlementOutcome(
            arc="dragon_mountain",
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
                arc="dragon_mountain",
                method="accept_defeat",
            )
        if not all_players_downed:
            raise ArcTransitionRejectedError(
                "accept_defeat_unavailable",
                code="accept_defeat_unavailable",
                arc="dragon_mountain",
                method="accept_defeat",
            )
        note = f"Conceded {result.title}. The party recovers safely to plan another approach."
        staged = ArcSliceSnapshot(
            arc="dragon_mountain",
            slice=snapshot.slice,
            snapshot_json=snapshot.snapshot_json,
            messages=[note],
        )
        return ArcSettlementOutcome(
            arc="dragon_mountain",
            outcome_kind="concede",
            staged_snapshot=staged,
            resource_delta=ArcResourceDelta(recover_all_downed_to_1hp=True),
            messages=[note],
        )


def build_dragon_mountain_adapter() -> DragonMountainArcAdapter:
    return DragonMountainArcAdapter()
