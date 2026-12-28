"""Deterministic Schema-13 runtime & operations for Blackmarsh — Smoking Bay & Viz (L8–12).

Covers all 10 Smoking Bay locales across two connected slices:
- **Slice 1 — Western Bay & Sunken Wrecks (L8→L10, 120,000 party XP):**
  * ``0913`` Castle Blackmarsh Harbor & The Viz Club / Mazardan Factor trade hub
  * ``1107`` King Neptar's Funeral (86 mermen mourning Neptar's son slain by 0909)
  * ``0909`` Maelstrom & Water Elemental (16 HD elder elemental + seabed treasure basin, Rumor 14 T)
  * ``1112`` Sunken Imperial Treasure Fleet (dozen galleys, adamant, sealed Viz crates, sharks & 12-HD Sea Serpent)
  * ``1816`` Sunken Ochre Empire Expedition (5-yr-old lost lagoon wreck, bribery gold & expedition ledger)
  * ``2618`` Ochre Empire Search Ship (Lord Travvarn Ftr7 & Archon Devers Clr5, Church of Sarrath; refutes Rumor 17 F)
- **Slice 2 — Azure Court, Lunar Viz & Abyssal Mysteries (L10→L12, 144,000 party XP):**
  * ``2114`` Mermaids & Moonlit Viz (5 mermaids, Luring Song, 28-day Full Moon 4d6 Viz transformation & 2416 pilgrimage)
  * ``2410`` Six Submerged Viz Pillars (explicitly labeled adaptation: 2/4/6 Viz progressive resonance tiers)
  * ``2416`` Azure King's Grottos (Azure King Ftr12 & Sapphire Enchantress Mu12, lover of Wizard of the Isle 1309)
  * ``2714`` Rebuilding Crystalline Skeleton (hook_triggered + lunar-accelerated reconstruction clock; CR 8 partial vs CR 11 colossus)
  * ``1914`` Sleeping Dragon Turtle (exact unmodified CR 17 Dragon Turtle p. 278; stealth survey, barnacle-viz, Draconic tribute parley, withdrawal, or full fight)

Rules authority: ``rules/SRD_CC_v5.2.pdf`` exclusively (see repo-root ``NOTICE``).
Blackmarsh setting credit: Robert S. Conley / Bat in the Attic Games (2011), CC BY 4.0.
"""
from __future__ import annotations

from copy import deepcopy
from pathlib import Path
import random
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

from adventure.k1_factions import (
    FactionDefinition,
    FactionLedgerState,
    KnowledgeDeclaration,
    WitnessReportSpec,
    apply_standing_delta,
    file_witness_report,
    hear_rumor,
    initialize_faction_ledger,
    refute_rumor,
    verify_knowledge,
)
from adventure.k3_travel import (
    ROUNDS_PER_DAY,
    ROUNDS_PER_HOUR,
    ROUNDS_PER_LONG_REST,
    ROUNDS_PER_SHORT_REST,
    AwayClockSpec,
    TravelLedgerState,
    TravelLegSpec,
    activate_clock,
    advance_clocks_and_signals,
    execute_travel_leg,
    initialize_travel_ledger,
    resolve_clock,
    restock_supplies,
)
from adventure.lunar_calendar import (
    LunarSnapshot,
    count_full_moons_crossed,
    full_moon_cycle_key,
    lunar_snapshot,
    rounds_to_advance_to_full_moon,
)
from adventure.viz_economy import (
    MAZARDAN_OFFER_GP,
    VIZ_CLUB_ENTRY_FEE_GP,
    VIZ_CRAFT_CATALOG,
    VizLedger,
    active_pillar_tier,
    craft_or_commission_with_viz,
    grant_viz,
    infuse_submerged_pillar,
    sell_viz_to_mazardan,
    spend_viz_for_spell,
    unlock_viz_club_access,
)

SLICE1_FIXTURE_PATH = (
    Path(__file__).resolve().parent / "fixtures" / "development" / "blackmarsh_smoking_bay_slice1.yaml"
)
SLICE2_FIXTURE_PATH = (
    Path(__file__).resolve().parent / "fixtures" / "development" / "blackmarsh_smoking_bay_slice2.yaml"
)

# Exact L8->L10 (120,000 party XP) + L10->L12 (144,000 party XP) = 264,000 party XP budget.
SLICE1_XP_TARGET = 120_000
SLICE2_XP_TARGET = 144_000
TOTAL_XP_TARGET = 264_000


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


# ---------------------------------------------------------------------------
# K1 Factions, Knowledge & Witness Reports (Schema-13 Compatible)
# ---------------------------------------------------------------------------

SMOKING_BAY_FACTIONS: dict[str, FactionDefinition] = {
    "faction.bm.azure_court": FactionDefinition(
        id="faction.bm.azure_court",
        name="Azure King's Merfolk Court",
        source_anchor="blackmarsh.hex.2416 / 1107 (RTF L284, L392)",
        headquarters_hex="2416",
        leader_name="Azure King & Sapphire Enchantress",
        initial_reputation=0,
        allied_factions=("faction.bm.rangers",),
        opposed_factions=("faction.bm.ochre_empire",),
        distinct_from=("faction.bm.vasans", "faction.bm.greywood_court"),
    ),
    "faction.bm.ochre_empire": FactionDefinition(
        id="faction.bm.ochre_empire",
        name="Ochre Empire Expedition (Church of Sarrath)",
        source_anchor="blackmarsh.hex.2618 / 1816 (RTF L355, L404)",
        headquarters_hex="2618",
        leader_name="Lord Travvarn & Archon Devers",
        initial_reputation=-10,
        opposed_factions=("faction.bm.grand_kingdom", "faction.bm.jorvik"),
        distinct_from=("faction.bm.vasans", "faction.bm.raven", "faction.bm.grand_kingdom"),
    ),
    "faction.bm.viz_club": FactionDefinition(
        id="faction.bm.viz_club",
        name="The Viz Club & Northern Explorers",
        source_anchor="blackmarsh.hex.0913 / 0217 (RTF L133, L162, L250–259)",
        headquarters_hex="0913",
        leader_name="Thil the Cowled & Lord Mazardan's Factor",
        initial_reputation=5,
        allied_factions=("faction.bm.rangers",),
        distinct_from=("faction.bm.greywood_court", "faction.bm.honorable_men"),
    ),
}

SMOKING_BAY_KNOWLEDGE: dict[str, KnowledgeDeclaration] = {
    "rumor.bm.07": KnowledgeDeclaration(
        id="rumor.bm.07",
        source_anchor="blackmarsh.rumor.07 (RTF L133)",
        canonical_truth="partial",
        summary="Lord Mazardan of Oldan Hold is said to pay 1,000 gp per Viz.",
        related_factions=("faction.bm.viz_club",),
    ),
    "rumor.bm.14": KnowledgeDeclaration(
        id="rumor.bm.14",
        source_anchor="blackmarsh.rumor.14 (RTF L140)",
        canonical_truth="true",
        summary="A strange maelstrom churns in western Smoking Bay with sunken treasure on the seabed.",
        related_factions=("faction.bm.viz_club", "faction.bm.azure_court"),
    ),
    "rumor.bm.17": KnowledgeDeclaration(
        id="rumor.bm.17",
        source_anchor="blackmarsh.rumor.17 (RTF L143, L355, L404)",
        canonical_truth="false",
        summary="Myrmidons of Sarrath lead an invasion force into Blackmarsh.",
        related_factions=("faction.bm.ochre_empire", "faction.bm.rangers"),
    ),
    "fact.bmsb.neptar_son_slain": KnowledgeDeclaration(
        id="fact.bmsb.neptar_son_slain",
        source_anchor="blackmarsh.hex.1107 (RTF L284)",
        canonical_truth="true",
        summary="King Neptar's son was slain by the great Water Elemental at the Western Bay Maelstrom.",
        related_factions=("faction.bm.azure_court",),
    ),
    "fact.bmsb.ochre_single_search_ship": KnowledgeDeclaration(
        id="fact.bmsb.ochre_single_search_ship",
        source_anchor="blackmarsh.hex.1816 / 2618 (RTF L355, L404)",
        canonical_truth="true",
        summary="Lord Travvarn commands a single Ochre Empire search vessel seeking the wrecked lagoon scout ship, not an invasion.",
        related_factions=("faction.bm.ochre_empire", "faction.bm.rangers"),
    ),
    "fact.bmsb.sapphire_wizard_bond": KnowledgeDeclaration(
        id="fact.bmsb.sapphire_wizard_bond",
        source_anchor="blackmarsh.hex.2416 (RTF L392)",
        canonical_truth="true",
        summary="The Sapphire Enchantress advises the Azure King and is the current lover of the Wizard of the Isle.",
        related_factions=("faction.bm.azure_court", "faction.bm.viz_club"),
    ),
    "fact.bmsb.skeleton_rebuilding": KnowledgeDeclaration(
        id="fact.bmsb.skeleton_rebuilding",
        source_anchor="blackmarsh.hex.2714 (RTF L414)",
        canonical_truth="true",
        summary="A giant crystalline skeleton 100 ft beneath the foaming eastern trench is assembling itself more completely each lunar cycle.",
        related_factions=("faction.bm.azure_court", "faction.bm.viz_club"),
    ),
    "fact.bmsb.dragon_turtle_sleeping": KnowledgeDeclaration(
        id="fact.bmsb.dragon_turtle_sleeping",
        source_anchor="blackmarsh.hex.1914 (RTF L363)",
        canonical_truth="true",
        summary="A colossal Dragon Turtle sleeps in Sheltered Bay; waking it recklessly is deadly.",
        related_factions=("faction.bm.azure_court", "faction.bm.viz_club"),
    ),
}

SMOKING_BAY_WITNESS_REPORTS: dict[str, WitnessReportSpec] = {
    "report.bmsb.refute_rumor17_rangers": WitnessReportSpec(
        report_id="report.bmsb.refute_rumor17_rangers",
        subject_id="rumor.bm.17",
        recipient_faction="faction.bm.viz_club",
        stance="truthful",
        standing_deltas={"faction.bm.viz_club": 15, "faction.bm.ochre_empire": 5},
        requires_refuted=True,
        witness_actors=("Lord Travvarn", "Thil the Cowled"),
    ),
    "report.bmsb.maelstrom_cleared_azure": WitnessReportSpec(
        report_id="report.bmsb.maelstrom_cleared_azure",
        subject_id="rumor.bm.14",
        recipient_faction="faction.bm.azure_court",
        stance="truthful",
        standing_deltas={"faction.bm.azure_court": 20, "faction.bm.viz_club": 10},
        requires_verified_or_witnessed=True,
        witness_actors=("King Neptar", "Azure King"),
    ),
}


# ---------------------------------------------------------------------------
# K3 Maritime Charter Legs & Trigger-on-Hook Clocks
# ---------------------------------------------------------------------------

SMOKING_BAY_K3_LEGS: dict[str, TravelLegSpec] = {
    "leg.bmsb.harbor_to_1107": TravelLegSpec(
        leg_id="leg.bmsb.harbor_to_1107",
        origin="loc.bmsb.harbor_viz_club",
        destination="loc.bmsb.neptar_grotto",
        mode="coastal_charter",
        hexes=6,
        duration_rounds=ROUNDS_PER_HOUR * 6,
        charter_cost_gp=15,
        rations_per_day=1,
        approach_direction="S",
        distant_warning_note="Mournful conch horns echo beneath the western kelp shelf.",
    ),
    "leg.bmsb.1107_to_0909": TravelLegSpec(
        leg_id="leg.bmsb.1107_to_0909",
        origin="loc.bmsb.neptar_grotto",
        destination="loc.bmsb.maelstrom_0909",
        mode="coastal_charter",
        hexes=3,
        duration_rounds=ROUNDS_PER_HOUR * 4,
        charter_cost_gp=0,
        rations_per_day=1,
        approach_direction="N",
        distant_warning_note="A churning funnel of foam and splintered masts roars half a mile wide.",
    ),
    "leg.bmsb.harbor_to_1112": TravelLegSpec(
        leg_id="leg.bmsb.harbor_to_1112",
        origin="loc.bmsb.harbor_viz_club",
        destination="loc.bmsb.imperial_fleet_1112",
        mode="coastal_charter",
        hexes=2,
        duration_rounds=ROUNDS_PER_HOUR * 3,
        charter_cost_gp=10,
        rations_per_day=1,
        approach_direction="W",
        distant_warning_note="Dorsal fins circle lazily over twelve shadowed galley hulls 60 ft below.",
    ),
    "leg.bmsb.1112_to_1816": TravelLegSpec(
        leg_id="leg.bmsb.1112_to_1816",
        origin="loc.bmsb.imperial_fleet_1112",
        destination="loc.bmsb.ochre_lagoon_1816",
        mode="coastal_charter",
        hexes=8,
        duration_rounds=ROUNDS_PER_HOUR * 8,
        charter_cost_gp=0,
        rations_per_day=1,
        approach_direction="W",
        distant_warning_note="Ochre-painted spars jut faintly from the turquoise lagoon bed.",
    ),
    "leg.bmsb.1816_to_2618": TravelLegSpec(
        leg_id="leg.bmsb.1816_to_2618",
        origin="loc.bmsb.ochre_lagoon_1816",
        destination="loc.bmsb.ochre_ship_2618",
        mode="coastal_charter",
        hexes=8,
        duration_rounds=ROUNDS_PER_HOUR * 8,
        charter_cost_gp=0,
        rations_per_day=1,
        approach_direction="W",
        distant_warning_note="A scarlet-and-ochre dragon-prowed caravel flies search pennants.",
    ),
    "leg.bmsb.harbor_to_2114": TravelLegSpec(
        leg_id="leg.bmsb.harbor_to_2114",
        origin="loc.bmsb.harbor_viz_club",
        destination="loc.bmsb.mermaid_isle_2114",
        mode="coastal_charter",
        hexes=12,
        duration_rounds=ROUNDS_PER_HOUR * 10,
        charter_cost_gp=25,
        rations_per_day=1,
        approach_direction="W",
        distant_warning_note="Clear singing drifts from sunlit streams feeding a central island pool.",
    ),
    "leg.bmsb.2114_to_2410": TravelLegSpec(
        leg_id="leg.bmsb.2114_to_2410",
        origin="loc.bmsb.mermaid_isle_2114",
        destination="loc.bmsb.viz_pillars_2410",
        mode="coastal_charter",
        hexes=5,
        duration_rounds=ROUNDS_PER_HOUR * 5,
        charter_cost_gp=0,
        rations_per_day=1,
        approach_direction="S",
        distant_warning_note="Six 20-ft carved black obelisks glimmer just below the shallow shoal.",
    ),
    "leg.bmsb.2114_to_2416": TravelLegSpec(
        leg_id="leg.bmsb.2114_to_2416",
        origin="loc.bmsb.mermaid_isle_2114",
        destination="loc.bmsb.azure_grottos_2416",
        mode="coastal_charter",
        hexes=4,
        duration_rounds=ROUNDS_PER_HOUR * 4,
        charter_cost_gp=0,
        rations_per_day=1,
        approach_direction="N",
        distant_warning_note="Coral banner-spears ring a sunken seamount 15 ft beneath the waves.",
    ),
    "leg.bmsb.2416_to_2714": TravelLegSpec(
        leg_id="leg.bmsb.2416_to_2714",
        origin="loc.bmsb.azure_grottos_2416",
        destination="loc.bmsb.crystalline_2714",
        mode="coastal_charter",
        hexes=4,
        duration_rounds=ROUNDS_PER_HOUR * 4,
        charter_cost_gp=0,
        rations_per_day=1,
        approach_direction="W",
        distant_warning_note="Strange iridescent bubbles foam across the deep trench 100 ft down.",
    ),
    "leg.bmsb.2416_to_1914": TravelLegSpec(
        leg_id="leg.bmsb.2416_to_1914",
        origin="loc.bmsb.azure_grottos_2416",
        destination="loc.bmsb.dragon_turtle_1914",
        mode="coastal_charter",
        hexes=5,
        duration_rounds=ROUNDS_PER_HOUR * 5,
        charter_cost_gp=0,
        rations_per_day=1,
        approach_direction="E",
        distant_warning_note="A steaming reef-like shell rises and falls slowly in Sheltered Bay.",
    ),
}

SMOKING_BAY_K3_CLOCKS: dict[str, AwayClockSpec] = {
    "clock.bm.2714.crystalline_rebuild": AwayClockSpec(
        clock_id="clock.bm.2714.crystalline_rebuild",
        label="Crystalline Skeleton Reconstruction",
        source_anchor="blackmarsh.hex.2714 (RTF L414)",
        trigger_mode="hook_triggered",
        deadline_rounds=ROUNDS_PER_DAY * 28,  # 1 full lunar cycle after discovery
        stage_thresholds_rounds=(ROUNDS_PER_DAY * 10, ROUNDS_PER_DAY * 20),
        stage_ids=("stage.2714.coalescing", "stage.2714.near_complete"),
    ),
    "clock.bm.2618.ochre_search": AwayClockSpec(
        clock_id="clock.bm.2618.ochre_search",
        label="Ochre Search Ship Patrol",
        source_anchor="blackmarsh.hex.2618 (RTF L404)",
        trigger_mode="hook_triggered",
        deadline_rounds=ROUNDS_PER_DAY * 14,
        stage_thresholds_rounds=(ROUNDS_PER_DAY * 7,),
        stage_ids=("stage.2618.lagoon_sweep",),
    ),
}


# ---------------------------------------------------------------------------
# Durable Session State (Schema-13 Sidecar Serializable)
# ---------------------------------------------------------------------------

class SmokingBayState(_Strict):
    """Complete deterministic state for Smoking Bay Slice 1 & Slice 2."""

    slice_unlocked: Literal[1, 2] = 1
    location_id: str = "loc.bmsb.harbor_viz_club"
    visited_locations: list[str] = Field(default_factory=lambda: ["loc.bmsb.harbor_viz_club"])
    elapsed_rounds: int = 0
    lunar_offset_days: int = 11  # Starts Waxing Gibbous (3 days before Full Moon)
    party_gp: int = 1200
    party_xp: int = 136_000  # L8 baseline for 4 heroes (34,000 each)
    party_size: int = 4

    # Core Ledgers
    viz: VizLedger = Field(default_factory=VizLedger)
    k1: FactionLedgerState = Field(default_factory=FactionLedgerState)
    k3: TravelLedgerState = Field(default_factory=TravelLedgerState)

    # Underwater preparation state (persisted across travel/dives)
    water_breathing_until_round: int = 0
    water_walk_until_round: int = 0
    freedom_of_movement_until_round: int = 0

    # Slice 1 site outcomes
    neptar_funeral_attended: bool = False
    neptar_blessing_granted: bool = False
    maelstrom_calmed: bool = False
    maelstrom_defeated: bool = False
    maelstrom_treasure_salvaged: bool = False
    imperial_wreck_scouted: bool = False
    imperial_wreck_cleared: bool = False
    imperial_wreck_looted: bool = False
    ochre_wreck_salvaged: bool = False
    ochre_logs_recovered: bool = False
    ochre_ship_outcome: Literal["unresolved", "diplomatic_accord", "misdirected", "defeated"] = "unresolved"

    # Slice 2 site outcomes
    mermaids_met: bool = False
    mermaids_hostile: bool = False
    full_moon_pilgrimages_escorted: int = 0
    azure_audience_outcome: Literal["unresolved", "allied_treaty", "champion_trial_won", "confronted_defeated"] = "unresolved"
    wizard_isle_intel_learned: bool = False
    crystalline_surveyed: bool = False
    crystalline_stage: Literal["partial", "coalescing", "complete", "disrupted_by_pillars", "shattered"] = "partial"
    crystalline_resolved: bool = False
    dragon_turtle_outcome: Literal["sleeping", "surveyed_harvested", "tribute_accord", "defeated", "withdrew"] = "sleeping"

    claimed_xp_events: list[str] = Field(default_factory=list)
    log: list[str] = Field(default_factory=list)


LOCATIONS_HEX: dict[str, str] = {
    "loc.bmsb.harbor_viz_club": "0913",
    "loc.bmsb.neptar_grotto": "1107",
    "loc.bmsb.maelstrom_0909": "0909",
    "loc.bmsb.imperial_fleet_1112": "1112",
    "loc.bmsb.ochre_lagoon_1816": "1816",
    "loc.bmsb.ochre_ship_2618": "2618",
    "loc.bmsb.mermaid_isle_2114": "2114",
    "loc.bmsb.viz_pillars_2410": "2410",
    "loc.bmsb.azure_grottos_2416": "2416",
    "loc.bmsb.crystalline_2714": "2714",
    "loc.bmsb.dragon_turtle_1914": "1914",
}

LOCATIONS_NAME: dict[str, str] = {
    "loc.bmsb.harbor_viz_club": "Castle Blackmarsh Harbor & Viz Club",
    "loc.bmsb.neptar_grotto": "King Neptar's Funeral Reef",
    "loc.bmsb.maelstrom_0909": "Western Smoking Bay Maelstrom",
    "loc.bmsb.imperial_fleet_1112": "Sunken Imperial Treasure Fleet",
    "loc.bmsb.ochre_lagoon_1816": "Ochre Empire Lagoon Wreck",
    "loc.bmsb.ochre_ship_2618": "Ochre Empire Search Ship",
    "loc.bmsb.mermaid_isle_2114": "Moonlit Mermaid Isle",
    "loc.bmsb.viz_pillars_2410": "Six Submerged Viz Pillars",
    "loc.bmsb.azure_grottos_2416": "Azure King's Seamount Grottos",
    "loc.bmsb.crystalline_2714": "Foaming Trench",
    "loc.bmsb.dragon_turtle_1914": "Sheltered Bay",
}

LOCATION_DEPTH_FEET: dict[str, int] = {
    "loc.bmsb.harbor_viz_club": 0,
    "loc.bmsb.neptar_grotto": 35,
    "loc.bmsb.maelstrom_0909": 50,
    "loc.bmsb.imperial_fleet_1112": 60,
    "loc.bmsb.ochre_lagoon_1816": 40,
    "loc.bmsb.ochre_ship_2618": 0,
    "loc.bmsb.mermaid_isle_2114": 0,
    "loc.bmsb.viz_pillars_2410": 20,
    "loc.bmsb.azure_grottos_2416": 80,
    "loc.bmsb.crystalline_2714": 100,
    "loc.bmsb.dragon_turtle_1914": 30,
}

# Travel adjacency graph (bidirectional maritime charter legs)
LOCATION_EDGES: dict[str, tuple[tuple[str, int, int], ...]] = {
    "loc.bmsb.harbor_viz_club": (
        ("loc.bmsb.neptar_grotto", ROUNDS_PER_HOUR * 6, 15),
        ("loc.bmsb.imperial_fleet_1112", ROUNDS_PER_HOUR * 3, 10),
        ("loc.bmsb.mermaid_isle_2114", ROUNDS_PER_HOUR * 10, 25),
    ),
    "loc.bmsb.neptar_grotto": (
        ("loc.bmsb.harbor_viz_club", ROUNDS_PER_HOUR * 6, 0),
        ("loc.bmsb.maelstrom_0909", ROUNDS_PER_HOUR * 4, 0),
        ("loc.bmsb.imperial_fleet_1112", ROUNDS_PER_HOUR * 4, 0),
    ),
    "loc.bmsb.maelstrom_0909": (
        ("loc.bmsb.neptar_grotto", ROUNDS_PER_HOUR * 4, 0),
        ("loc.bmsb.imperial_fleet_1112", ROUNDS_PER_HOUR * 4, 0),
    ),
    "loc.bmsb.imperial_fleet_1112": (
        ("loc.bmsb.harbor_viz_club", ROUNDS_PER_HOUR * 3, 0),
        ("loc.bmsb.neptar_grotto", ROUNDS_PER_HOUR * 4, 0),
        ("loc.bmsb.maelstrom_0909", ROUNDS_PER_HOUR * 4, 0),
        ("loc.bmsb.ochre_lagoon_1816", ROUNDS_PER_HOUR * 8, 0),
    ),
    "loc.bmsb.ochre_lagoon_1816": (
        ("loc.bmsb.imperial_fleet_1112", ROUNDS_PER_HOUR * 8, 0),
        ("loc.bmsb.ochre_ship_2618", ROUNDS_PER_HOUR * 8, 0),
        ("loc.bmsb.dragon_turtle_1914", ROUNDS_PER_HOUR * 3, 0),
    ),
    "loc.bmsb.ochre_ship_2618": (
        ("loc.bmsb.ochre_lagoon_1816", ROUNDS_PER_HOUR * 8, 0),
        ("loc.bmsb.azure_grottos_2416", ROUNDS_PER_HOUR * 4, 0),
    ),
    "loc.bmsb.mermaid_isle_2114": (
        ("loc.bmsb.harbor_viz_club", ROUNDS_PER_HOUR * 10, 0),
        ("loc.bmsb.viz_pillars_2410", ROUNDS_PER_HOUR * 5, 0),
        ("loc.bmsb.azure_grottos_2416", ROUNDS_PER_HOUR * 4, 0),
        ("loc.bmsb.dragon_turtle_1914", ROUNDS_PER_HOUR * 3, 0),
    ),
    "loc.bmsb.viz_pillars_2410": (
        ("loc.bmsb.mermaid_isle_2114", ROUNDS_PER_HOUR * 5, 0),
        ("loc.bmsb.azure_grottos_2416", ROUNDS_PER_HOUR * 6, 0),
    ),
    "loc.bmsb.azure_grottos_2416": (
        ("loc.bmsb.mermaid_isle_2114", ROUNDS_PER_HOUR * 4, 0),
        ("loc.bmsb.viz_pillars_2410", ROUNDS_PER_HOUR * 6, 0),
        ("loc.bmsb.crystalline_2714", ROUNDS_PER_HOUR * 4, 0),
        ("loc.bmsb.dragon_turtle_1914", ROUNDS_PER_HOUR * 5, 0),
        ("loc.bmsb.ochre_ship_2618", ROUNDS_PER_HOUR * 4, 0),
    ),
    "loc.bmsb.crystalline_2714": (
        ("loc.bmsb.azure_grottos_2416", ROUNDS_PER_HOUR * 4, 0),
    ),
    "loc.bmsb.dragon_turtle_1914": (
        ("loc.bmsb.azure_grottos_2416", ROUNDS_PER_HOUR * 5, 0),
        ("loc.bmsb.mermaid_isle_2114", ROUNDS_PER_HOUR * 3, 0),
        ("loc.bmsb.ochre_lagoon_1816", ROUNDS_PER_HOUR * 3, 0),
    ),
}

SLICE2_ONLY_LOCATIONS: frozenset[str] = frozenset({
    "loc.bmsb.mermaid_isle_2114",
    "loc.bmsb.viz_pillars_2410",
    "loc.bmsb.azure_grottos_2416",
    "loc.bmsb.crystalline_2714",
    "loc.bmsb.dragon_turtle_1914",
})


class SmokingBaySession:
    """Pure deterministic exploration, lunar, viz, and encounter state machine."""

    def __init__(
        self,
        state: SmokingBayState | None = None,
        *,
        slice_unlocked: Literal[1, 2] = 1,
        seed: int = 20261213,
    ) -> None:
        self.rng = random.Random(seed)
        if state is not None:
            self.state = state
        else:
            k1 = initialize_faction_ledger(
                SMOKING_BAY_FACTIONS,
                SMOKING_BAY_KNOWLEDGE,
                initially_known_factions={"faction.bm.viz_club"},
            )
            hear_rumor(k1, knowledge_id="rumor.bm.07", declarations=SMOKING_BAY_KNOWLEDGE, heard_from="Castle Blackmarsh Harbor", current_round=0)
            hear_rumor(k1, knowledge_id="rumor.bm.14", declarations=SMOKING_BAY_KNOWLEDGE, heard_from="Castle Blackmarsh Harbor", current_round=0)
            hear_rumor(k1, knowledge_id="rumor.bm.17", declarations=SMOKING_BAY_KNOWLEDGE, heard_from="Castle Blackmarsh Harbor", current_round=0)
            k3 = initialize_travel_ledger(
                clocks=SMOKING_BAY_K3_CLOCKS,
                initial_rations_days=10,
                initial_water_days=10,
            )
            self.state = SmokingBayState(
                slice_unlocked=slice_unlocked,
                k1=k1,
                k3=k3,
                log=[
                    "John Abrams's charter cutter awaits at Castle Blackmarsh Harbor (0913). "
                    "Smoking Bay's wrecks, Viz currents, and the Azure Court lie ahead."
                ],
            )

    @classmethod
    def from_payload(cls, payload: dict[str, Any], *, seed: int = 20261213) -> SmokingBaySession:
        return cls(SmokingBayState.model_validate(payload), seed=seed)

    def export_schema13_payload(self) -> dict[str, Any]:
        return self.state.model_dump(mode="json")

    # ------------------------------------------------------------------
    # Helpers: Time, Lunar, Underwater Buffs, Rewards
    # ------------------------------------------------------------------

    def lunar(self) -> LunarSnapshot:
        return lunar_snapshot(self.state.elapsed_rounds, offset_days=self.state.lunar_offset_days)

    def has_water_breathing_active(self) -> bool:
        r = self.state.elapsed_rounds
        if self.state.water_breathing_until_round > r:
            return True
        if self.state.viz.pillar_blessing_until_round > r:
            return True
        if "cloak_of_the_tides" in self.state.viz.permanent_items:
            return True
        return False

    def has_pillar_tier(self, min_tier: int) -> bool:
        tier = active_pillar_tier(self.state.viz.pillars_infused)
        return tier is not None and tier.tier >= min_tier

    def _note(self, text: str) -> None:
        self.state.log.append(text)
        if len(self.state.log) > 80:
            self.state.log = self.state.log[-80:]

    def _award_xp_once(self, event_id: str, xp: int, note: str = "") -> int:
        if event_id in self.state.claimed_xp_events or xp <= 0:
            return 0
        self.state.claimed_xp_events.append(event_id)
        self.state.party_xp += xp
        if note:
            self._note(f"{note} (+{xp:,} party XP)")
        return xp

    def _advance_rounds(self, rounds: int) -> None:
        if rounds <= 0:
            return
        before = self.state.elapsed_rounds
        after = before + rounds
        self.state.elapsed_rounds = after
        advance_clocks_and_signals(
            self.state.k3,
            delta_rounds=rounds,
            new_current_round=after,
            clock_specs=SMOKING_BAY_K3_CLOCKS,
        )
        # Lunar surge accelerates active 2714 Crystalline Skeleton reconstruction unless disrupted!
        c2714 = self.state.k3.clocks.get("clock.bm.2714.crystalline_rebuild")
        if (
            c2714 is not None
            # One long wait can run the clock out before this check, so "expired" counts too.
            and c2714.status in {"active", "expired"}
            and self.state.crystalline_stage in {"partial", "coalescing"}
            and not self.state.crystalline_resolved
            and not self.has_pillar_tier(3)
        ):
            moons = count_full_moons_crossed(before, after, offset_days=self.state.lunar_offset_days)
            if moons > 0:
                self._note(
                    f"Full Moon tidal surge ({moons} cycle) accelerates the Crystalline Skeleton in the foaming trench!"
                )
            if c2714.stage >= 2 or c2714.status == "expired" or moons >= 2:
                self.state.crystalline_stage = "complete"
            elif c2714.stage >= 1 or moons >= 1:
                self.state.crystalline_stage = "coalescing"

    # ------------------------------------------------------------------
    # Travel, Rest & Lunar Wait
    # ------------------------------------------------------------------

    def available_destinations(self) -> list[tuple[str, int, int]]:
        out: list[tuple[str, int, int]] = []
        for dest, rounds, cost_gp in LOCATION_EDGES.get(self.state.location_id, ()):
            if dest in SLICE2_ONLY_LOCATIONS and self.state.slice_unlocked < 2:
                continue
            out.append((dest, rounds, cost_gp))
        return out

    def travel_to(self, destination: str) -> str:
        match = next(
            ((d, r, c) for d, r, c in self.available_destinations() if d == destination),
            None,
        )
        if match is None:
            raise ValueError(f"cannot_travel_from_{self.state.location_id}_to_{destination}")
        dest, rounds, cost_gp = match
        if cost_gp > self.state.party_gp:
            raise ValueError(f"insufficient_gp_for_charter:have={self.state.party_gp},need={cost_gp}")
        self.state.party_gp -= cost_gp
        self.state.location_id = dest
        if dest not in self.state.visited_locations:
            self.state.visited_locations.append(dest)
        self._advance_rounds(rounds)
        hrs = rounds // ROUNDS_PER_HOUR
        dest_name = LOCATIONS_NAME.get(dest, dest)
        msg = f"Sailed to {dest_name} ({hrs} hr" + (f", {cost_gp} gp charter" if cost_gp else "") + ")."
        self._note(msg)
        return msg

    def unlock_slice2(self) -> str:
        self.state.slice_unlocked = 2
        msg = (
            "Deep Smoking Bay charts unlocked: Moonlit Mermaid Isle, the Submerged Viz Pillars, "
            "the Azure King's Grottos, the Foaming Trench, and Sheltered Bay."
        )
        self._note(msg)
        return msg

    def short_rest(self) -> str:
        self._advance_rounds(ROUNDS_PER_SHORT_REST)
        msg = "Completed a 1-hour Short Rest aboard the charter vessel."
        self._note(msg)
        return msg

    def long_rest(self) -> str:
        self._advance_rounds(ROUNDS_PER_LONG_REST)
        msg = "Completed an 8-hour Long Rest; spell slots and Hit Points recovered."
        self._note(msg)
        return msg

    def wait_for_full_moon(self) -> str:
        """Advance committed campaign rounds cleanly to the next Full Moon window."""
        rounds = rounds_to_advance_to_full_moon(
            self.state.elapsed_rounds,
            offset_days=self.state.lunar_offset_days,
        )
        if rounds <= 0:
            msg = "The Full Moon already illuminates Smoking Bay tonight."
            self._note(msg)
            return msg
        days = max(1, (rounds + ROUNDS_PER_DAY - 1) // ROUNDS_PER_DAY)
        upkeep_gp = days * 4  # Charter crew rations & mooring upkeep
        if self.state.party_gp < upkeep_gp:
            raise ValueError(f"insufficient_gp_for_lunar_wait:have={self.state.party_gp},need={upkeep_gp}")
        self.state.party_gp -= upkeep_gp
        self._advance_rounds(rounds)
        snap = self.lunar()
        msg = (
            f"Waited {days} day(s) ({upkeep_gp} gp charter upkeep) until the Full Moon "
            f"(Day {snap.campaign_day}, Cycle {snap.cycle_index + 1}, 100% illumination)."
        )
        self._note(msg)
        return msg

    # ------------------------------------------------------------------
    # Underwater Preparation & Viz Economy Actions
    # ------------------------------------------------------------------

    def activate_water_breathing(self, *, via: Literal["ritual", "potion", "viz_spell"] = "ritual") -> str:
        """Activate 24-hour Water Breathing (SRD 5.2 p. 173) via Ritual, Potion, or 3 Viz."""
        if via == "potion":
            have = int(self.state.viz.consumable_stock.get("potion_water_breathing", 0))
            if have <= 0:
                raise ValueError("no_potion_water_breathing_in_stock")
            stock = dict(self.state.viz.consumable_stock)
            stock["potion_water_breathing"] = have - 1
            if stock["potion_water_breathing"] == 0:
                del stock["potion_water_breathing"]
            self.state.viz = self.state.viz.model_copy(update={"consumable_stock": stock})
        elif via == "viz_spell":
            self.state.viz, _cost = spend_viz_for_spell(
                self.state.viz,
                spell_level=3,
                spell_id="water_breathing",
            )
        else:
            # 10-minute Ritual (100 rounds, SRD 5.2 p. 104)
            self._advance_rounds(100)
        self.state.water_breathing_until_round = max(
            self.state.water_breathing_until_round,
            self.state.elapsed_rounds + ROUNDS_PER_DAY,
        )
        msg = f"Water Breathing active across the party for 24 hours (via {via})."
        self._note(msg)
        return msg

    def cast_spell_with_viz(self, *, spell_level: int, spell_id: str) -> str:
        """Spend N Viz to cast a level-N spell without losing a spell slot (RTF L46)."""
        self.state.viz, cost = spend_viz_for_spell(
            self.state.viz,
            spell_level=spell_level,
            spell_id=spell_id,
        )
        if spell_id == "water_breathing":
            self.state.water_breathing_until_round = max(
                self.state.water_breathing_until_round,
                self.state.elapsed_rounds + ROUNDS_PER_DAY,
            )
        elif spell_id == "water_walk":
            self.state.water_walk_until_round = max(
                self.state.water_walk_until_round,
                self.state.elapsed_rounds + ROUNDS_PER_HOUR,
            )
        elif spell_id == "freedom_of_movement":
            self.state.freedom_of_movement_until_round = max(
                self.state.freedom_of_movement_until_round,
                self.state.elapsed_rounds + ROUNDS_PER_HOUR,
            )
        msg = f"Consumed {cost} Viz to cast {spell_id.replace('_', ' ').title()} (L{spell_level}) without expending a spell slot."
        self._note(msg)
        return msg

    def sell_viz_mazardan(self, amount: int) -> str:
        """Sell Viz at Castle Blackmarsh to Mazardan's Oldan Hold factor (200 gp/Viz, Rumor 7)."""
        if self.state.location_id != "loc.bmsb.harbor_viz_club":
            raise ValueError("mazardan_factor_only_at_harbor")
        self.state.viz, gp_earned, note = sell_viz_to_mazardan(self.state.viz, amount=amount)
        self.state.party_gp += gp_earned
        verify_knowledge(
            self.state.k1,
            knowledge_id="rumor.bm.07",
            declarations=SMOKING_BAY_KNOWLEDGE,
            evidence_note=f"Mazardan's factor paid {MAZARDAN_OFFER_GP} gp/Viz, not the rumored 1,000 gp.",
            current_round=self.state.elapsed_rounds,
        )
        self._note(note)
        return note

    def join_viz_club(self, *, by_invitation: bool = False) -> str:
        if self.state.location_id != "loc.bmsb.harbor_viz_club":
            raise ValueError("viz_club_only_at_harbor")
        self.state.viz, gp_spent, note = unlock_viz_club_access(
            self.state.viz,
            party_gp=self.state.party_gp,
            by_invitation=by_invitation,
        )
        self.state.party_gp -= gp_spent
        self._note(note)
        return note

    def craft_viz_item(self, item_id: str, *, viz_to_spend: int) -> str:
        if self.state.location_id not in {"loc.bmsb.harbor_viz_club", "loc.bmsb.azure_grottos_2416"}:
            raise ValueError("viz_crafting_requires_harbor_or_azure_court")
        self.state.viz, v_spent, gp_spent, spec = craft_or_commission_with_viz(
            self.state.viz,
            item_id=item_id,
            viz_to_spend=viz_to_spend,
            party_gp=self.state.party_gp,
        )
        self.state.party_gp -= gp_spent
        msg = f"Crafted/commissioned {spec.name} ({v_spent} Viz + {gp_spent} gp)."
        self._note(msg)
        return msg

    # ------------------------------------------------------------------
    # Slice 1 Operations: 1107, 0909, 1112, 1816, 2618
    # ------------------------------------------------------------------

    def attend_neptar_funeral(self, *, pledge_vengeance: bool = True) -> str:
        """1107 King Neptar's Funeral (RTF L284)."""
        if self.state.location_id != "loc.bmsb.neptar_grotto":
            raise ValueError("must_be_at_1107_neptar_grotto")
        if self.state.neptar_funeral_attended:
            return "You have already paid respects at King Neptar's funeral."
        self.state.neptar_funeral_attended = True
        verify_knowledge(
            self.state.k1,
            knowledge_id="fact.bmsb.neptar_son_slain",
            declarations=SMOKING_BAY_KNOWLEDGE,
            evidence_note="King Neptar's 86 mermen mourn his son slain by the 0909 Water Elemental.",
            current_round=self.state.elapsed_rounds,
        )
        delta = 20 if pledge_vengeance else 10
        apply_standing_delta(
            self.state.k1,
            faction_id="faction.bm.azure_court",
            delta=delta,
            event_id="evt.bmsb.1107_funeral",
            current_round=self.state.elapsed_rounds,
            reason="Paid solemn respects at King Neptar's funeral (1107).",
            factions=SMOKING_BAY_FACTIONS,
            witness_actors=("King Neptar",),
        )
        if pledge_vengeance:
            self.state.neptar_blessing_granted = True
            self.state.viz, _ = grant_viz(
                self.state.viz,
                source_id="src.bmsb.1107_neptar_offering",
                amount=3,
                form="azure_pearl",
            )
            self.state.water_breathing_until_round = max(
                self.state.water_breathing_until_round,
                self.state.elapsed_rounds + ROUNDS_PER_DAY,
            )
        self._award_xp_once("xp.bmsb.1107_funeral", 16_000, "Attended King Neptar's funeral (1107)")
        msg = (
            "King Neptar accepts your pledge against the western maelstrom, gifting 3 Azure-Pearl Viz, "
            "a 24-hour Water Breathing reef-charm, and safe approach bearings."
            if pledge_vengeance
            else "You observe King Neptar's funeral in respectful silence and learn of the maelstrom Water Elemental."
        )
        self._note(msg)
        return msg

    def resolve_maelstrom_0909(self, *, outcome: Literal["defeated", "calmed_stealth"]) -> str:
        """0909 Maelstrom & 16-HD Water Elemental (RTF L216, Rumor 14 T)."""
        if self.state.location_id != "loc.bmsb.maelstrom_0909":
            raise ValueError("must_be_at_0909_maelstrom")
        if outcome == "defeated":
            self.state.maelstrom_defeated = True
            self.state.maelstrom_calmed = True
            self._award_xp_once("xp.bmsb.0909_maelstrom", 32_000, "Vanquished the 0909 Maelstrom Water Elemental")
            apply_standing_delta(
                self.state.k1,
                faction_id="faction.bm.azure_court",
                delta=25,
                event_id="evt.bmsb.0909_avenged",
                current_round=self.state.elapsed_rounds,
                reason="Avenged King Neptar's son by slaying the 0909 Maelstrom Water Elemental.",
                factions=SMOKING_BAY_FACTIONS,
            )
        else:
            if not self.has_pillar_tier(2) and not self.state.neptar_blessing_granted:
                raise ValueError("requires_2410_pillar_tier2_or_neptar_bearings_for_stealth")
            self.state.maelstrom_calmed = True
            self._award_xp_once("xp.bmsb.0909_maelstrom", 28_000, "Navigated the calmed 0909 Maelstrom seabed")

        verify_knowledge(
            self.state.k1,
            knowledge_id="rumor.bm.14",
            declarations=SMOKING_BAY_KNOWLEDGE,
            evidence_note="Verified treasure-strewn seabed basin beneath the 0909 Maelstrom.",
            current_round=self.state.elapsed_rounds,
        )
        if not self.state.maelstrom_treasure_salvaged:
            self.state.maelstrom_treasure_salvaged = True
            self.state.party_gp += 900
            self.state.viz, gained = grant_viz(
                self.state.viz,
                source_id="src.bmsb.0909_basin_salvage",
                amount=6,
                form="iridescent_rock",
            )
            self.state.viz = self.state.viz.model_copy(update={"viz_club_invited": True})
            msg = (
                f"Salvaged the maelstrom seabed: +900 gp and +{gained} Viz "
                "(earned a Viz Club Explorer Invitation!)."
            )
            self._note(msg)
            return msg
        return "Maelstrom resolved."

    def salvage_imperial_fleet_1112(self, *, mode: Literal["cleared_combat", "stealth_hull_dive"]) -> str:
        """1112 Sunken Imperial Treasure Fleet (RTF L286)."""
        if self.state.location_id != "loc.bmsb.imperial_fleet_1112":
            raise ValueError("must_be_at_1112_imperial_fleet")
        self.state.imperial_wreck_scouted = True
        if mode == "cleared_combat":
            self.state.imperial_wreck_cleared = True
            self._award_xp_once("xp.bmsb.1112_fleet", 30_000, "Cleared the 1112 Imperial Fleet predators")
        else:
            self._award_xp_once("xp.bmsb.1112_fleet", 26_000, "Stealth-salvaged the 1112 Imperial Fleet")
        if not self.state.imperial_wreck_looted:
            self.state.imperial_wreck_looted = True
            gold = 1400 if mode == "cleared_combat" else 900
            viz_amt = 10 if mode == "cleared_combat" else 6
            self.state.party_gp += gold
            self.state.viz, gained = grant_viz(
                self.state.viz,
                source_id="src.bmsb.1112_imperial_crates",
                amount=viz_amt,
                form="imperial_crate",
            )
            self.state.viz = self.state.viz.model_copy(update={"viz_club_invited": True})
            msg = (
                f"Recovered Bright Empire adamant, +{gold:,} gp, and +{gained} sealed Imperial Viz crates "
                "from the sunken Imperial galleys."
            )
            self._note(msg)
            return msg
        return "The sunken Imperial Fleet galleys have already been salvaged."

    def salvage_ochre_lagoon_1816(self) -> str:
        """1816 Sunken Ochre Empire Expedition (RTF L355)."""
        if self.state.location_id != "loc.bmsb.ochre_lagoon_1816":
            raise ValueError("must_be_at_1816_ochre_lagoon")
        if self.state.ochre_wreck_salvaged:
            return "The Ochre lagoon wreck has already been salvaged."
        self.state.ochre_wreck_salvaged = True
        self.state.ochre_logs_recovered = True
        self.state.party_gp += 750
        restock_supplies(self.state.k3, rations_days=8, water_days=8)
        if self.state.k3.clocks["clock.bm.2618.ochre_search"].status == "dormant":
            activate_clock(
                self.state.k3,
                "clock.bm.2618.ochre_search",
                current_round=self.state.elapsed_rounds,
            )
        verify_knowledge(
            self.state.k1,
            knowledge_id="fact.bmsb.ochre_single_search_ship",
            declarations=SMOKING_BAY_KNOWLEDGE,
            evidence_note="Recovered five-year-old Ochre scout ship manifest and bribery chests at 1816.",
            current_round=self.state.elapsed_rounds,
        )
        refute_rumor(
            self.state.k1,
            knowledge_id="rumor.bm.17",
            declarations=SMOKING_BAY_KNOWLEDGE,
            evidence_note="The 1816 wreck was a single covert scout ship; no Sarrath invasion exists.",
            current_round=self.state.elapsed_rounds,
        )
        self._award_xp_once("xp.bmsb.1816_lagoon", 20_000, "Salvaged the 1816 Ochre Empire lagoon wreck")
        msg = (
            "Recovered Ochre bribery chests (+750 gp), expedition rations (+8 days), and the sealed "
            "scout ledger refuting Rumor 17."
        )
        self._note(msg)
        return msg

    def resolve_ochre_ship_2618(
        self,
        *,
        mode: Literal["diplomatic_accord", "misdirected", "defeated"],
    ) -> str:
        """2618 Ochre Empire Search Ship — Lord Travvarn & Archon Devers (RTF L404)."""
        if self.state.location_id != "loc.bmsb.ochre_ship_2618":
            raise ValueError("must_be_at_2618_ochre_ship")
        if self.state.ochre_ship_outcome != "unresolved":
            return f"Ochre Search Ship already resolved ({self.state.ochre_ship_outcome.replace('_', ' ')})."
        if mode == "diplomatic_accord" and not self.state.ochre_logs_recovered:
            raise ValueError("diplomatic_accord_requires_1816_ochre_logs")
        self.state.ochre_ship_outcome = mode
        refute_rumor(
            self.state.k1,
            knowledge_id="rumor.bm.17",
            declarations=SMOKING_BAY_KNOWLEDGE,
            evidence_note="Confirmed 2618 is a lone search ship under Lord Travvarn, not an invasion.",
            current_round=self.state.elapsed_rounds,
        )
        if self.state.k3.clocks["clock.bm.2618.ochre_search"].status in {"dormant", "active"}:
            resolve_clock(self.state.k3, "clock.bm.2618.ochre_search", outcome=mode)
        if mode == "diplomatic_accord":
            self.state.party_gp += 600
            apply_standing_delta(
                self.state.k1,
                faction_id="faction.bm.ochre_empire",
                delta=30,
                event_id="evt.bmsb.2618_accord",
                current_round=self.state.elapsed_rounds,
                reason="Delivered the 1816 scout ledger and struck a peaceful maritime accord with Lord Travvarn.",
                factions=SMOKING_BAY_FACTIONS,
                witness_actors=("Lord Travvarn", "Archon Devers"),
            )
            msg = "Lord Travvarn honors your delivery of the lagoon scout ledger (+600 gp reward) and withdraws peacefully."
        elif mode == "misdirected":
            msg = "You feed Archon Devers plausible false bearings, steering the Ochre ship away from Blackmarsh."
        else:
            self.state.party_gp += 500
            apply_standing_delta(
                self.state.k1,
                faction_id="faction.bm.ochre_empire",
                delta=-40,
                event_id="evt.bmsb.2618_defeated",
                current_round=self.state.elapsed_rounds,
                reason="Defeated Lord Travvarn and Archon Devers aboard the 2618 Ochre Search Ship.",
                factions=SMOKING_BAY_FACTIONS,
            )
            msg = "Defeated Lord Travvarn and Archon Devers on deck (+500 gp ship's coffers)."
        self._award_xp_once("xp.bmsb.2618_ochre_ship", 22_000, f"Resolved 2618 Ochre Search Ship ({mode})")
        # Slice 1 completion automatically opens Slice 2 deep Smoking Bay routes!
        if self.state.slice_unlocked < 2:
            self.state.slice_unlocked = 2
        self._note(msg)
        return msg

    # ------------------------------------------------------------------
    # Slice 2 Operations: 2114, 2410, 2416, 2714, 1914
    # ------------------------------------------------------------------

    def harvest_mermaid_full_moon_2114(
        self,
        *,
        mode: Literal["escort_pilgrimage", "raid_shells"],
    ) -> str:
        """2114 Mermaids & Moonlit Viz (RTF L374) — strictly gated by Lunar Full Moon!"""
        if self.state.location_id != "loc.bmsb.mermaid_isle_2114":
            raise ValueError("must_be_at_2114_mermaid_isle")
        self.state.mermaids_met = True
        cycle_key = full_moon_cycle_key(
            "src.bmsb.2114_moonlit",
            self.state.elapsed_rounds,
            offset_days=self.state.lunar_offset_days,
        )
        if cycle_key is None:
            snap = self.lunar()
            raise ValueError(
                f"full_moon_required_at_2114:phase={snap.phase},days_until={snap.days_until_full_moon}"
            )
        if cycle_key in self.state.viz.claimed_sources:
            return "This Full Moon's seashell transformation at Moonlit Mermaid Isle has already concluded."

        # Exact RTF L374: 4d6 seashells turn into Viz on the night of the full moon.
        total_transformed = sum(self.rng.randint(1, 6) for _ in range(4))
        if mode == "escort_pilgrimage":
            party_share = max(4, total_transformed // 2)
            self.state.viz, gained = grant_viz(
                self.state.viz,
                source_id=cycle_key,
                amount=party_share,
                form="moonlit_seashell",
            )
            self.state.full_moon_pilgrimages_escorted += 1
            apply_standing_delta(
                self.state.k1,
                faction_id="faction.bm.azure_court",
                delta=20,
                event_id=f"evt.bmsb.2114_escort.{self.state.full_moon_pilgrimages_escorted}",
                current_round=self.state.elapsed_rounds,
                reason="Escorted the 2114 mermaids' full-moon Viz pilgrimage safely to 2416.",
                factions=SMOKING_BAY_FACTIONS,
            )
            self._award_xp_once("xp.bmsb.2114_full_moon", 24_000, "Escorted 2114 Full Moon Viz pilgrimage")
            msg = (
                f"Under the Full Moon, {total_transformed} seashells crystallize into glowing Viz! "
                f"Escorting the five mermaids to the Azure Grottos earns +{gained} Moonlit-Seashell Viz and Azure Court favor."
            )
        else:
            self.state.mermaids_hostile = True
            self.state.viz, gained = grant_viz(
                self.state.viz,
                source_id=cycle_key,
                amount=total_transformed,
                form="moonlit_seashell",
            )
            apply_standing_delta(
                self.state.k1,
                faction_id="faction.bm.azure_court",
                delta=-35,
                event_id=f"evt.bmsb.2114_raid.{cycle_key}",
                current_round=self.state.elapsed_rounds,
                reason="Seized the 2114 mermaids' full-moon Viz tribute by force.",
                factions=SMOKING_BAY_FACTIONS,
            )
            self._award_xp_once("xp.bmsb.2114_full_moon", 20_000, "Seized 2114 Full Moon Viz pool")
            msg = (
                f"Seized all {gained} Full-Moon Viz shells from the crystal pool, earning the enmity "
                "of the Azure King's Court."
            )
        self._note(msg)
        return msg

    def infuse_pillars_2410(self, *, count: int = 2) -> str:
        """2410 Six Submerged Viz Pillars (RTF L386; labeled adaptation per SOURCE_REVIEW L78)."""
        if self.state.location_id != "loc.bmsb.viz_pillars_2410":
            raise ValueError("must_be_at_2410_viz_pillars")
        self.state.viz, tier = infuse_submerged_pillar(
            self.state.viz,
            count=count,
            current_round=self.state.elapsed_rounds,
        )
        if tier is not None and tier.grants_water_breathing_blessing:
            self.state.water_breathing_until_round = max(
                self.state.water_breathing_until_round,
                self.state.elapsed_rounds + ROUNDS_PER_DAY,
            )
        if tier is not None and tier.weakens_maelstrom_0909:
            self.state.maelstrom_calmed = True
        if tier is not None and tier.disrupts_skeleton_lattice_2714 and not self.state.crystalline_resolved:
            self.state.crystalline_stage = "disrupted_by_pillars"
            if self.state.k3.clocks["clock.bm.2714.crystalline_rebuild"].status in {"dormant", "active"}:
                resolve_clock(
                    self.state.k3,
                    "clock.bm.2714.crystalline_rebuild",
                    outcome="disrupted_by_2410_pillars",
                )
        if tier is not None:
            for t_idx in range(1, tier.tier + 1):
                self._award_xp_once(
                    f"xp.bmsb.2410_tier_{t_idx}",
                    6_000,
                    f"Activated 2410 Submerged Pillars Tier {t_idx} ({self.state.viz.pillars_infused}/6 Viz)",
                )
        if tier is not None:
            msg = f"Infused {self.state.viz.pillars_infused}/6 submerged pillars -> {tier.title}: {tier.effect_summary}"
        else:
            msg = f"Inserted Viz into the carved black pillars ({self.state.viz.pillars_infused}/6 infused; harmonic builds at 2, 4, and 6)."
        self._note(msg)
        return msg

    def resolve_azure_grottos_2416(
        self,
        *,
        mode: Literal["allied_treaty", "champion_trial_won", "confronted_defeated"],
    ) -> str:
        """2416 Azure King's Grottos — Azure King (Ftr12) & Sapphire Enchantress (Mu12) (RTF L392)."""
        if self.state.location_id != "loc.bmsb.azure_grottos_2416":
            raise ValueError("must_be_at_2416_azure_grottos")
        if self.state.azure_audience_outcome != "unresolved":
            return f"Azure King's Grottos already resolved ({self.state.azure_audience_outcome.replace('_', ' ')})."

        azure_rep = self.state.k1.standings["faction.bm.azure_court"].reputation
        if mode == "allied_treaty" and azure_rep < 15:
            raise ValueError(
                f"azure_court_standing_too_low_for_treaty:rep={azure_rep},need=15"
            )
        self.state.azure_audience_outcome = mode
        self.state.wizard_isle_intel_learned = True
        verify_knowledge(
            self.state.k1,
            knowledge_id="fact.bmsb.sapphire_wizard_bond",
            declarations=SMOKING_BAY_KNOWLEDGE,
            evidence_note="Audience in the 2416 Grottos confirmed the Sapphire Enchantress's bond with the Wizard of the Isle (1309).",
            current_round=self.state.elapsed_rounds,
        )
        if mode == "allied_treaty":
            self.state.viz, gained = grant_viz(
                self.state.viz,
                source_id="src.bmsb.2416_azure_treaty",
                amount=8,
                form="azure_pearl",
            )
            self.state.viz = self.state.viz.model_copy(update={"viz_club_invited": True})
            msg = (
                f"The Azure King and Sapphire Enchantress seal a maritime Viz treaty (+{gained} Azure-Pearl Viz) "
                "and share counsel concerning the Wizard of the Isle."
            )
        elif mode == "champion_trial_won":
            self.state.viz, gained = grant_viz(
                self.state.viz,
                source_id="src.bmsb.2416_champion_prize",
                amount=6,
                form="azure_pearl",
            )
            apply_standing_delta(
                self.state.k1,
                faction_id="faction.bm.azure_court",
                delta=20,
                event_id="evt.bmsb.2416_trial_won",
                current_round=self.state.elapsed_rounds,
                reason="Won the Azure King's underwater martial trial of honor.",
                factions=SMOKING_BAY_FACTIONS,
            )
            msg = f"Earned the Azure King's martial respect in the grotto arena (+{gained} Azure-Pearl Viz)."
        else:
            self.state.party_gp += 2000
            self.state.viz, gained = grant_viz(
                self.state.viz,
                source_id="src.bmsb.2416_vault_spoils",
                amount=10,
                form="azure_pearl",
            )
            apply_standing_delta(
                self.state.k1,
                faction_id="faction.bm.azure_court",
                delta=-60,
                event_id="evt.bmsb.2416_confronted",
                current_round=self.state.elapsed_rounds,
                reason="Overcame the Azure Court champions in open underwater battle.",
                factions=SMOKING_BAY_FACTIONS,
            )
            msg = f"Claimed the Azure Grottos vault (+2,000 gp, +{gained} Azure-Pearl Viz)."
        self._award_xp_once("xp.bmsb.2416_azure_grottos", 38_000, f"Resolved 2416 Azure King's Grottos ({mode})")
        self._note(msg)
        return msg

    def survey_crystalline_2714(self) -> str:
        """2714 Rebuilding Crystalline Skeleton — activates hook_triggered clock on first dive."""
        if self.state.location_id != "loc.bmsb.crystalline_2714":
            raise ValueError("must_be_at_2714_crystalline")
        self.state.crystalline_surveyed = True
        verify_knowledge(
            self.state.k1,
            knowledge_id="fact.bmsb.skeleton_rebuilding",
            declarations=SMOKING_BAY_KNOWLEDGE,
            evidence_note="100 ft below foaming bubbles, a giant crystalline skeleton knits together.",
            current_round=self.state.elapsed_rounds,
        )
        if (
            not self.state.crystalline_resolved
            and not self.has_pillar_tier(3)
            and self.state.k3.clocks["clock.bm.2714.crystalline_rebuild"].status == "dormant"
        ):
            activate_clock(
                self.state.k3,
                "clock.bm.2714.crystalline_rebuild",
                current_round=self.state.elapsed_rounds,
            )
        msg = (
            f"Surveyed the 100-ft foaming trench: crystalline skeleton stage is "
            f"'{self.state.crystalline_stage}' (vulnerable to Bludgeoning and six-pillar harmonic disruption)."
        )
        self._note(msg)
        return msg

    def resolve_crystalline_2714(self, *, outcome: Literal["shattered_combat", "sealed_with_pillars"]) -> str:
        """Resolve the 2714 Rebuilding Crystalline Skeleton."""
        if self.state.location_id != "loc.bmsb.crystalline_2714":
            raise ValueError("must_be_at_2714_crystalline")
        if self.state.crystalline_resolved:
            return "The Crystalline Skeleton in the foaming trench has already been neutralized."
        if outcome == "sealed_with_pillars" and not self.has_pillar_tier(3):
            raise ValueError("sealing_2714_requires_all_six_2410_pillars")
        self.state.crystalline_resolved = True
        self.state.crystalline_stage = "shattered" if outcome == "shattered_combat" else "disrupted_by_pillars"
        if self.state.k3.clocks["clock.bm.2714.crystalline_rebuild"].status in {"dormant", "active"}:
            resolve_clock(
                self.state.k3,
                "clock.bm.2714.crystalline_rebuild",
                outcome=outcome,
            )
        self.state.viz, gained = grant_viz(
            self.state.viz,
            source_id="src.bmsb.2714_crystalline_shards",
            amount=8,
            form="crystalline_shard",
        )
        self._award_xp_once("xp.bmsb.2714_crystalline", 36_000, f"Neutralized 2714 Crystalline Skeleton ({outcome})")
        msg = f"Crystalline Skeleton neutralized ({outcome.replace('_', ' ')}): harvested +{gained} Crystalline-Shard Viz."
        self._note(msg)
        return msg

    def resolve_dragon_turtle_1914(
        self,
        *,
        mode: Literal["surveyed_harvested", "tribute_accord", "defeated", "withdrew"],
        tribute_gp: int = 500,
    ) -> str:
        """1914 Sleeping Dragon Turtle (RTF L363; exact unmodified CR 17 p. 278)."""
        if self.state.location_id != "loc.bmsb.dragon_turtle_1914":
            raise ValueError("must_be_at_1914_dragon_turtle")
        verify_knowledge(
            self.state.k1,
            knowledge_id="fact.bmsb.dragon_turtle_sleeping",
            declarations=SMOKING_BAY_KNOWLEDGE,
            evidence_note="Confirmed a gargantuan CR 17 Dragon Turtle slumbering in Sheltered Bay (1914).",
            current_round=self.state.elapsed_rounds,
        )
        if mode == "withdrew":
            self.state.dragon_turtle_outcome = "withdrew"
            msg = "Withdrew quietly from Sheltered Bay without waking the sleeping Dragon Turtle."
            self._note(msg)
            return msg
        if self.state.dragon_turtle_outcome in {"surveyed_harvested", "tribute_accord", "defeated"}:
            return f"Sleeping Dragon Turtle already resolved ({self.state.dragon_turtle_outcome.replace('_', ' ')})."

        self.state.dragon_turtle_outcome = mode
        if mode == "surveyed_harvested":
            self.state.viz, gained = grant_viz(
                self.state.viz,
                source_id="src.bmsb.1914_barnacle_viz",
                amount=5,
                form="barnacle_crystal",
            )
            self._award_xp_once("xp.bmsb.1914_dragon_turtle", 28_000, "Quietly harvested barnacle Viz from sleeping Dragon Turtle (1914)")
            msg = f"Quietly pried +{gained} Barnacle-Crystal Viz off the slumbering Dragon Turtle's shell without waking it."
        elif mode == "tribute_accord":
            if self.state.party_gp < tribute_gp:
                raise ValueError(f"insufficient_gp_for_dragon_turtle_tribute:have={self.state.party_gp},need={tribute_gp}")
            self.state.party_gp -= tribute_gp
            self.state.viz, gained = grant_viz(
                self.state.viz,
                source_id="src.bmsb.1914_tribute_shell",
                amount=4,
                form="barnacle_crystal",
            )
            self._award_xp_once("xp.bmsb.1914_dragon_turtle", 32_000, "Struck a Draconic tribute accord with the 1914 Dragon Turtle")
            msg = (
                f"Parleyed in Draconic/Aquan with a {tribute_gp} gp tribute: the Dragon Turtle shifts out of "
                f"shipping lanes and sheds +{gained} Barnacle-Crystal Viz in goodwill."
            )
        else:
            self.state.party_gp += 3000
            self.state.viz, gained = grant_viz(
                self.state.viz,
                source_id="src.bmsb.1914_hoard",
                amount=10,
                form="barnacle_crystal",
            )
            self._award_xp_once("xp.bmsb.1914_dragon_turtle", 36_000, "Slain the unmodified CR 17 Dragon Turtle at 1914")
            msg = f"Defeated the Dragon Turtle! Claimed +3,000 gp sunken hoard and +{gained} Viz."
        self._note(msg)
        return msg
