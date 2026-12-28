"""Deterministic operations & state machine for Blackmarsh — Northeast Wilds & Crimson Hills (L7–11).

Covers the final 4 remaining original-content keyed hexes of Robert S. Conley's *Blackmarsh*
(CC BY 4.0, ``Blackmarsh_Ver_11.rtf.txt``) and closes the final unwired rumor (``rumor.bm.18``):
- Slice 1 — Crimson Hills Ravine & Pixie Canopy (L7→L9, 100,000 party XP):
  ``2306`` Berserkers Surrounded by Orcs (15 Castle Taldane berserkers trapped between two
  ravines by 30 Bloodcrusher orcs; bridges Vasan ``2505`` & Raven ``2207``; explicitly refutes
  ``rumor.bm.18`` FALSE),
  ``2203`` Pixie Village (85 pixies on miniature wooden tree platforms who torment intruders;
  Fey social/trickery contrast beside undead & insectoid sites).
- Slice 2 — Cursed Black-Stone Castle & Giant Ant Warrens (L9→L11, 148,000 party XP; 248,000 total):
  ``2201`` Cursed Black-Stone Castle (twisted skeletal remains where every reoccupation—most
  recently the Brotherhood of the Raven a century ago—dies after the Full Moon; directly reuses
  ``adventure/lunar_calendar.py`` and ties back to Raven ``1807`` & ``1309``/``1709`` black stone),
  ``2401`` Giant Ant Warrens & Buried 10'×10'×10' Cube (300 giant ants along a half-mile river
  valley; Queen's Chamber built around an unopened cubical artifact; exact 1-in-20 ant eggs
  yielding 1 Viz plugged straight into the 5-way shared ``VizLedger``).

``1213`` Witch Hill & Ramat remains strictly locked as an external-module dependency per
``SOURCE_REVIEW.md`` L77 — never reconstructed.

Rules authority: ``rules/SRD_CC_v5.2.pdf`` exclusively (see repo-root ``NOTICE``).
"""
from __future__ import annotations

from typing import Annotated, Any, Literal

from pydantic import BaseModel, ConfigDict, Field

from adventure.k1_factions import (
    BLACKMARSH_FACTIONS,
    FactionDefinition,
    FactionLedgerState,
    KnowledgeDeclaration,
    adjusted_service_cost_gp,
    apply_standing_delta,
    hear_rumor,
    initialize_faction_ledger,
    is_factual_gate_satisfied,
    is_rumor_refuted,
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
    activate_clock,
    advance_clocks_and_signals,
    initialize_travel_ledger,
    resolve_clock,
)
from adventure.lunar_calendar import (
    LunarSnapshot,
    full_moon_cycle_key,
    lunar_snapshot,
    rounds_to_advance_to_full_moon,
)
from adventure.viz_economy import VizLedger, grant_viz

NatInt = Annotated[int, Field(strict=True, ge=0)]
StrictInt = Annotated[int, Field(strict=True)]
StrictBool = Annotated[bool, Field(strict=True)]
StrictStr = Annotated[str, Field(strict=True)]

# Exact source ratio (Blackmarsh_Ver_11.rtf.txt L384–385): 1 in 20 ant eggs yields 1 Viz.
ANT_EGGS_PER_VIZ = 20
ANT_EGG_CLUTCH_SIZE = 60  # 60 eggs / 20 = 3 Shared Viz


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


# ---------------------------------------------------------------------------
# Canonical Locations, Hex Map, Factions, Knowledge, Clocks & Travel Network
# ---------------------------------------------------------------------------

LOCATIONS_HEX: dict[str, str] = {
    "loc.bmnw.crimson_hills_2306": "2306",
    "loc.bmnw.pixie_village_2203": "2203",
    "loc.bmnw.black_stone_castle_2201": "2201",
    "loc.bmnw.ant_warrens_2401": "2401",
}

LOCATIONS_NAME: dict[str, str] = {
    "loc.bmnw.crimson_hills_2306": "Crimson Hills Ravine — Trapped Taldane Berserkers",
    "loc.bmnw.pixie_village_2203": "Pixie Village — Miniature Canopy Platforms",
    "loc.bmnw.black_stone_castle_2201": "Cursed Black-Stone Castle",
    "loc.bmnw.ant_warrens_2401": "Giant Ant Warrens & the Buried Cube",
}

SLICE1_LOCATIONS: frozenset[str] = frozenset(
    {
        "loc.bmnw.crimson_hills_2306",
        "loc.bmnw.pixie_village_2203",
    }
)
SLICE2_LOCATIONS: frozenset[str] = frozenset(
    {
        "loc.bmnw.black_stone_castle_2201",
        "loc.bmnw.ant_warrens_2401",
    }
)
FORTIFIED_REST_LOCATIONS: frozenset[str] = frozenset(
    {
        "loc.bmnw.crimson_hills_2306",
    }
)

NORTHEAST_WILDS_FACTIONS: dict[str, FactionDefinition] = {
    "faction.bm.vasans": BLACKMARSH_FACTIONS["faction.bm.vasans"],
    "faction.bm.ostrobards": BLACKMARSH_FACTIONS["faction.bm.ostrobards"],
    "faction.bm.raven": BLACKMARSH_FACTIONS["faction.bm.raven"],
    "faction.bm.rangers": BLACKMARSH_FACTIONS["faction.bm.rangers"],
    "faction.bm.greywood_court": BLACKMARSH_FACTIONS["faction.bm.greywood_court"],
    "faction.bm.viz_club": BLACKMARSH_FACTIONS["faction.bm.viz_club"],
}

NORTHEAST_WILDS_KNOWLEDGE: dict[str, KnowledgeDeclaration] = {
    k.id: k
    for k in (
        KnowledgeDeclaration(
            id="rumor.bm.18",
            source_anchor="Blackmarsh Rumor 18 (RTF L144, F); Crimson Hills (L103–105); 2306 (L382–383)",
            canonical_truth="false",
            summary="False rumor claiming so many orcs died in the Crimson Hills that the hills are haunted by their spectres.",
            related_factions=("faction.bm.vasans", "faction.bm.rangers", "faction.bm.ostrobards"),
        ),
        KnowledgeDeclaration(
            id="fact.bmnw.2306_ravine_battle",
            source_anchor="2306 Berserkers Surrounded by Orcs (RTF L382–383); 2505 (L394); 2207 (L380)",
            canonical_truth="true",
            summary="Fifteen berserkers from Castle Taldane were pinned on a Crimson Hills ridge between two ravines by thirty Bloodcrusher orcs; the echoing cries were living war-horns, not orc spectres.",
            related_factions=("faction.bm.vasans", "faction.bm.rangers"),
        ),
        KnowledgeDeclaration(
            id="fact.bmnw.2203_pixie_canopy",
            source_anchor="2203 Pixie Village (RTF L378–379)",
            canonical_truth="true",
            summary="Eighty-five forest pixies inhabit miniature wooden platforms suspended among the northeastern forest trees and gleefully torment intruders while remembering a century of local canopy lore.",
            related_factions=("faction.bm.greywood_court", "faction.bm.rangers"),
        ),
        KnowledgeDeclaration(
            id="fact.bmnw.2201_raven_reoccupation_fate",
            source_anchor="2201 Cursed Black-Stone Castle (RTF L376–377); 1807 (L351–354)",
            canonical_truth="true",
            summary="Every band that tried to reoccupy the ruined black-stone castle—most recently the Brotherhood of the Raven a century ago—perished in twisted skeletal agony after the Full Moon.",
            related_factions=("faction.bm.raven", "faction.bm.rangers", "faction.bm.viz_club"),
        ),
        KnowledgeDeclaration(
            id="fact.bmnw.2201_black_stone_provenance",
            source_anchor="2201 Cursed Black-Stone Castle (RTF L376–377); 1309 (L312); 1709 (L349)",
            canonical_truth="true",
            summary="The black-stone castle's ashlar masonry shares the same star-fallen mineral grain as The Mountain That Fell and the Tave Marshes monolith, resonating acutely under the Full Moon.",
            related_factions=("faction.bm.viz_club", "faction.bm.rangers"),
        ),
        KnowledgeDeclaration(
            id="fact.bmnw.2401_ant_warrens_viz",
            source_anchor="2401 Giant Ant Warrens (RTF L384–385); Viz (L43–47)",
            canonical_truth="true",
            summary="Three hundred giant ants burrow along a half-mile northeastern river valley; exactly one in twenty of their pearlescent eggs holds pure physical Viz.",
            related_factions=("faction.bm.viz_club", "faction.bm.rangers"),
        ),
        KnowledgeDeclaration(
            id="fact.bmnw.2401_cube_star_fallen_origin",
            source_anchor="2401 Buried 10'×10'×10' Cube (RTF L384–385); 1309 (L312); SOURCE_REVIEW.md L78",
            canonical_truth="true",
            summary="The giant ant Queen's Chamber encloses a buried 10'×10'×10' black cubical artifact with a flush door linked to star-fallen Viz craft; its deeper pre-Shattering function remains an open mystery.",
            related_factions=("faction.bm.viz_club", "faction.bm.rangers"),
        ),
    )
}

NORTHEAST_WILDS_K3_CLOCKS: dict[str, AwayClockSpec] = {
    "clock.bm.2306.ravine_encirclement": AwayClockSpec(
        clock_id="clock.bm.2306.ravine_encirclement",
        label="Bloodcrusher Encirclement on Crimson Spur",
        source_anchor="2306 Berserkers Surrounded by Orcs (RTF L382–383)",
        trigger_mode="hook_triggered",
        deadline_rounds=ROUNDS_PER_DAY * 3,
        stage_thresholds_rounds=(ROUNDS_PER_DAY, ROUNDS_PER_DAY * 2),
        stage_ids=("stage.2306.east_gully_pressed", "stage.2306.taldane_shields_cracking"),
    ),
    "clock.bm.2203.pixie_mischief_escalation": AwayClockSpec(
        clock_id="clock.bm.2203.pixie_mischief_escalation",
        label="Pixie Canopy Mischief & Bramblebough Stirring",
        source_anchor="2203 Pixie Village (RTF L378–379): gleefully torment anyone who intrudes",
        trigger_mode="hook_triggered",
        deadline_rounds=ROUNDS_PER_DAY * 4,
        stage_thresholds_rounds=(ROUNDS_PER_DAY * 2,),
        stage_ids=("stage.2203.pitch_snares_tightened",),
    ),
    "clock.bm.2401.ant_colony_swarm_tide": AwayClockSpec(
        clock_id="clock.bm.2401.ant_colony_swarm_tide",
        label="Giant Ant Valley Foraging Tide",
        source_anchor="2401 Giant Ant Warrens (RTF L384–385): 300 giant ants along a half-mile river valley",
        trigger_mode="hook_triggered",
        deadline_rounds=ROUNDS_PER_DAY * 5,
        stage_thresholds_rounds=(ROUNDS_PER_DAY * 3,),
        stage_ids=("stage.2401.brood_soldiers_surfacing",),
    ),
}

NORTHEAST_WILDS_LARGE_FORCES: dict[str, tuple[int, str | None]] = {
    "force.bm.2306.bloodcrusher_siege": (30, "clock.bm.2306.ravine_encirclement"),
    "force.bm.2306.taldane_berserkers": (15, "clock.bm.2306.ravine_encirclement"),
    "force.bm.2203.pixie_canopy_village": (85, "clock.bm.2203.pixie_mischief_escalation"),
    "force.bm.2401.giant_ant_colony": (300, "clock.bm.2401.ant_colony_swarm_tide"),
}

# Travel network: (origin, destination) -> (rounds, charter_gp, hexes)
TRAVEL_MATRIX: dict[tuple[str, str], tuple[int, int, int]] = {
    # Slice 1 — Crimson Hills Ravine <-> Pixie Village
    ("loc.bmnw.crimson_hills_2306", "loc.bmnw.pixie_village_2203"): (ROUNDS_PER_HOUR * 6, 0, 3),
    ("loc.bmnw.pixie_village_2203", "loc.bmnw.crimson_hills_2306"): (ROUNDS_PER_HOUR * 6, 0, 3),
    # Slice 2 — Far Northeast Wilds (Cursed Black-Stone Castle & Giant Ant Warrens)
    ("loc.bmnw.pixie_village_2203", "loc.bmnw.black_stone_castle_2201"): (ROUNDS_PER_HOUR * 4, 0, 2),
    ("loc.bmnw.black_stone_castle_2201", "loc.bmnw.pixie_village_2203"): (ROUNDS_PER_HOUR * 4, 0, 2),
    ("loc.bmnw.crimson_hills_2306", "loc.bmnw.black_stone_castle_2201"): (ROUNDS_PER_HOUR * 10, 0, 5),
    ("loc.bmnw.black_stone_castle_2201", "loc.bmnw.crimson_hills_2306"): (ROUNDS_PER_HOUR * 10, 0, 5),
    ("loc.bmnw.black_stone_castle_2201", "loc.bmnw.ant_warrens_2401"): (ROUNDS_PER_HOUR * 5, 0, 2),
    ("loc.bmnw.ant_warrens_2401", "loc.bmnw.black_stone_castle_2201"): (ROUNDS_PER_HOUR * 5, 0, 2),
    ("loc.bmnw.pixie_village_2203", "loc.bmnw.ant_warrens_2401"): (ROUNDS_PER_HOUR * 6, 0, 3),
    ("loc.bmnw.ant_warrens_2401", "loc.bmnw.pixie_village_2203"): (ROUNDS_PER_HOUR * 6, 0, 3),
    ("loc.bmnw.crimson_hills_2306", "loc.bmnw.ant_warrens_2401"): (ROUNDS_PER_HOUR * 10, 0, 5),
    ("loc.bmnw.ant_warrens_2401", "loc.bmnw.crimson_hills_2306"): (ROUNDS_PER_HOUR * 10, 0, 5),
}

NORTHEAST_WILDS_SUPPLY_CATALOG: dict[str, dict[str, Any]] = {
    "silvered_moon_salts": {
        "label": "Consecrated Moon-Ward Salts",
        "base_gp": 120,
        "summary": "Blessed silver-salt pouch granting Necrotic Resistance and Advantage vs Undead Horrific Visage in the next battle (counters the Black-Stone Castle's Full-Moon curse).",
    },
    "pixie_honey_bells": {
        "label": "Silvered Bells & Honey-Cakes",
        "base_gp": 75,
        "summary": "Sweet northern oat-cakes and silver chimes winning Pixie Village mirth and granting +1 AC & Fey Charm protection in battle.",
    },
    "alkali_ant_balm": {
        "label": "Formic-Proof Chalk & Lye Balm",
        "base_gp": 110,
        "summary": "Caustic-neutralizing grease granting Acid Resistance and +1 weapon attack & damage in the next battle (ideal for the Giant Ant Warrens & Cube Sentinel).",
    },
    "cold_iron_pitch": {
        "label": "Pitch-Soaked Torch Bundle",
        "base_gp": 85,
        "summary": "Resinous pine torches granting +1d6 bonus Fire damage on weapon hits in the next battle (exploits Treant Fire Vulnerability).",
    },
    "wild_north_rations": {
        "label": "Taldane Dried Venison & Hardtack (4 days)",
        "base_gp": 10,
        "summary": "Smoked mountain venison and oat-biscuits (+4 travel ration days).",
    },
}


# ---------------------------------------------------------------------------
# Durable State Model (Schema-13 Compatible)
# ---------------------------------------------------------------------------


class NortheastWildsState(_Strict):
    """Complete deterministic state for Blackmarsh — Northeast Wilds & Crimson Hills (L7–11)."""

    schema_version: Literal[13] = 13
    slice_id: Literal["slice1", "slice2"] = "slice1"
    location_id: StrictStr = "loc.bmnw.crimson_hills_2306"
    warren_view: Literal["river_valley", "queens_chamber"] = "river_valley"
    elapsed_rounds: NatInt = 0
    lunar_offset_days: StrictInt = 11  # Matches Smoking Bay & Southern Frontier 28-day Lunar Calendar
    party_gp: NatInt = 1200
    party_xp: NatInt = 0
    rations_days: NatInt = 10
    slice2_unlocked: StrictBool = False

    # 2306 Crimson Hills Ravine — Berserkers Surrounded by Orcs (closes Rumor 18 FALSE)
    ravine_2306_scouted: StrictBool = False
    rumor18_refuted: StrictBool = False
    suduk_raven_alliance_recognized: StrictBool = False
    ravine_2306_outcome: Literal["unresolved", "parley_relieved", "combat_relieved"] = "unresolved"
    slice1_warrant_sealed: StrictBool = False
    arc_debriefed: StrictBool = False

    # 2203 Pixie Village — 85 Forest Pixies on Miniature Tree Platforms
    pixie_2203_observed: StrictBool = False
    pixie_2203_outcome: Literal["unresolved", "riddle_truce", "canopy_broken"] = "unresolved"
    pixie_pollen_musk_owned: StrictBool = False
    pixie_2201_lore_heard: StrictBool = False

    # 2201 Cursed Black-Stone Castle — Lunar Calendar & Raven Century-Old Fate
    castle_2201_inspected: StrictBool = False
    castle_2201_raven_log_recovered: StrictBool = False
    castle_2201_stone_linked: StrictBool = False
    castle_2201_full_moon_cycles_witnessed: list[StrictStr] = Field(default_factory=list)
    castle_2201_outcome: Literal["unresolved", "consecrated_banished", "host_banished"] = "unresolved"

    # 2401 Giant Ant Warrens & Buried 10'×10'×10' Cube — 1-in-20 Viz Eggs & Shared VizLedger
    warrens_2401_surveyed: StrictBool = False
    warrens_2401_eggs_sorted: NatInt = 0
    warrens_2401_egg_viz_yielded: NatInt = 0
    warrens_2401_queen_outcome: Literal["unresolved", "pollen_infiltrated", "queen_slain"] = "unresolved"
    cube_2401_outcome: Literal["unresolved", "sealed_assayed", "sentinel_defeated"] = "unresolved"

    # 5-Way Shared VizLedger
    viz_ledger: VizLedger = Field(default_factory=VizLedger)

    # Supply stock & tactical prep buffs
    supply_stock: dict[StrictStr, NatInt] = Field(default_factory=dict)
    moon_salts_armed: StrictBool = False
    pixie_bells_armed: StrictBool = False
    ant_balm_armed: StrictBool = False
    cold_iron_pitch_armed: StrictBool = False

    claimed_rewards: list[StrictStr] = Field(default_factory=list)
    k1_factions: FactionLedgerState
    k3_travel: TravelLedgerState


def _default_k1() -> FactionLedgerState:
    return initialize_faction_ledger(
        NORTHEAST_WILDS_FACTIONS,
        NORTHEAST_WILDS_KNOWLEDGE,
        initially_known_factions={
            "faction.bm.vasans",
            "faction.bm.rangers",
            "faction.bm.ostrobards",
            "faction.bm.raven",
            "faction.bm.greywood_court",
        },
    )


def _default_k3() -> TravelLedgerState:
    return initialize_travel_ledger(
        clocks=NORTHEAST_WILDS_K3_CLOCKS,
        signals={},
        large_forces=NORTHEAST_WILDS_LARGE_FORCES,
        initial_rations_days=10,
        initial_water_days=10,
    )


# ---------------------------------------------------------------------------
# Deterministic Session Engine
# ---------------------------------------------------------------------------


class NortheastWildsSession:
    """Pure deterministic state machine for Northeast Wilds & Crimson Hills (L7–11)."""

    def __init__(self, state: NortheastWildsState | None = None) -> None:
        if state is None:
            self.state = NortheastWildsState(
                k1_factions=_default_k1(),
                k3_travel=_default_k3(),
            )
        else:
            self.state = state

    @classmethod
    def new_slice1(
        cls,
        *,
        party_gp: int = 1200,
        elapsed_rounds: int = 0,
        lunar_offset_days: int = 11,
        k1_factions: FactionLedgerState | None = None,
        k3_travel: TravelLedgerState | None = None,
        viz_ledger: VizLedger | None = None,
    ) -> NortheastWildsSession:
        k1 = k1_factions.model_copy(deep=True) if k1_factions is not None else _default_k1()
        k3 = k3_travel.model_copy(deep=True) if k3_travel is not None else _default_k3()
        st = NortheastWildsState(
            slice_id="slice1",
            location_id="loc.bmnw.crimson_hills_2306",
            elapsed_rounds=max(0, int(elapsed_rounds)),
            lunar_offset_days=int(lunar_offset_days),
            party_gp=max(0, int(party_gp)),
            viz_ledger=viz_ledger.model_copy(deep=True) if viz_ledger is not None else VizLedger(),
            k1_factions=k1,
            k3_travel=k3,
        )
        return cls(st)

    @classmethod
    def new_slice2(
        cls,
        *,
        party_gp: int = 1500,
        elapsed_rounds: int = 0,
        lunar_offset_days: int = 11,
        k1_factions: FactionLedgerState | None = None,
        k3_travel: TravelLedgerState | None = None,
        viz_ledger: VizLedger | None = None,
    ) -> NortheastWildsSession:
        sess = cls.new_slice1(
            party_gp=party_gp,
            elapsed_rounds=elapsed_rounds,
            lunar_offset_days=lunar_offset_days,
            k1_factions=k1_factions,
            k3_travel=k3_travel,
            viz_ledger=viz_ledger,
        )
        sess.state.slice_id = "slice2"
        sess.state.slice2_unlocked = True
        sess.state.location_id = "loc.bmnw.black_stone_castle_2201"
        return sess

    @classmethod
    def from_snapshot_json(cls, raw_json: str) -> NortheastWildsSession:
        return cls(NortheastWildsState.model_validate_json(raw_json))

    def to_snapshot_json(self) -> str:
        return self.state.model_dump_json()

    # -----------------------------------------------------------------------
    # Queries & Lunar Calendar Integration
    # -----------------------------------------------------------------------

    def lunar(self) -> LunarSnapshot:
        return lunar_snapshot(self.state.elapsed_rounds, offset_days=self.state.lunar_offset_days)

    def current_hex(self) -> str:
        return LOCATIONS_HEX[self.state.location_id]

    def current_location_name(self) -> str:
        if self.state.location_id == "loc.bmnw.ant_warrens_2401" and self.state.warren_view == "queens_chamber":
            return "Giant Ant Queen's Chamber & the Buried 10'×10'×10' Cube"
        if self.state.location_id == "loc.bmnw.black_stone_castle_2201" and self.lunar().is_full_moon:
            return "Cursed Black-Stone Castle — Full Moon Manifestation"
        return LOCATIONS_NAME[self.state.location_id]

    def _claim_reward_once(self, reward_id: str, *, xp: int = 0, gp: int = 0) -> tuple[int, int]:
        if reward_id in self.state.claimed_rewards:
            return 0, 0
        self.state.claimed_rewards.append(reward_id)
        if xp > 0:
            self.state.party_xp += xp
        if gp > 0:
            self.state.party_gp += gp
        return xp, gp

    def _apply_standing(self, faction_id: str, delta: int, event_id: str, reason: str) -> None:
        if event_id in self.state.k1_factions.applied_events:
            return
        if faction_id not in NORTHEAST_WILDS_FACTIONS:
            return
        apply_standing_delta(
            self.state.k1_factions,
            faction_id=faction_id,
            delta=delta,
            event_id=event_id,
            current_round=self.state.elapsed_rounds,
            reason=reason,
            factions=NORTHEAST_WILDS_FACTIONS,
        )

    def _advance_time(self, rounds: int) -> list[str]:
        if rounds <= 0:
            return []
        self.state.elapsed_rounds += rounds
        transitions, _ = advance_clocks_and_signals(
            self.state.k3_travel,
            delta_rounds=rounds,
            new_current_round=self.state.elapsed_rounds,
            clock_specs=NORTHEAST_WILDS_K3_CLOCKS,
            signal_specs={},
        )
        return transitions

    def _activate_clock_if_dormant(self, clock_id: str) -> None:
        c = self.state.k3_travel.clocks.get(clock_id)
        if c is not None and c.status == "dormant":
            activate_clock(
                self.state.k3_travel,
                clock_id=clock_id,
                current_round=self.state.elapsed_rounds,
            )

    def _resolve_clock_if_open(self, clock_id: str, outcome: str) -> None:
        c = self.state.k3_travel.clocks.get(clock_id)
        if c is not None and c.status in {"dormant", "active"}:
            if c.status == "dormant":
                activate_clock(
                    self.state.k3_travel,
                    clock_id=clock_id,
                    current_round=self.state.elapsed_rounds,
                )
            resolve_clock(self.state.k3_travel, clock_id=clock_id, outcome=outcome)

    def _resolve_force(self, force_id: str, outcome: str) -> None:
        f = self.state.k3_travel.large_forces.get(force_id)
        if f is not None:
            f.resolved = True
            f.outcome = outcome

    def _has_cross_arc_suduk_alliance(self) -> bool:
        if getattr(self, "_cross_arc_suduk_allied", False) or self.state.suduk_raven_alliance_recognized:
            return True
        f = self.state.k3_travel.large_forces.get("force.bmr.bloodcrushers_2207")
        if f is not None and f.outcome == "allied":
            return True
        return is_factual_gate_satisfied(self.state.k1_factions, "fact.bm.2109.kinkaris_skimming")

    def _has_cross_arc_star_stone_knowledge(self) -> bool:
        if getattr(self, "_cross_arc_star_stone", False):
            return True
        return (
            is_factual_gate_satisfied(self.state.k1_factions, "fact.bmdm.1309_mountain_viz_and_ward")
            or is_factual_gate_satisfied(self.state.k1_factions, "fact.bmsf.1709_mountain_stone_link")
        )

    def _has_cross_arc_raven_intel(self) -> bool:
        if getattr(self, "_cross_arc_raven_intel", False):
            return True
        return is_factual_gate_satisfied(self.state.k1_factions, "fact.bm.1807.scytheback_cipher")

    def slice1_resolved_count(self) -> int:
        return int(self.state.ravine_2306_outcome != "unresolved") + int(
            self.state.pixie_2203_outcome != "unresolved"
        )

    def slice2_resolved_count(self) -> int:
        return int(self.state.castle_2201_outcome != "unresolved") + int(
            self.state.warrens_2401_queen_outcome != "unresolved"
            and self.state.cube_2401_outcome != "unresolved"
        )

    def site_status_ledger(self) -> dict[str, str]:
        return {
            "2306_crimson_hills": (
                "chronicle_sealed"
                if self.state.arc_debriefed
                else (
                    "warrant_sealed"
                    if self.state.slice1_warrant_sealed
                    else (
                        self.state.ravine_2306_outcome
                        if self.state.ravine_2306_outcome != "unresolved"
                        else ("scouted_rumor18_refuted" if self.state.ravine_2306_scouted else "unresolved")
                    )
                )
            ),
            "2203_pixie_village": (
                self.state.pixie_2203_outcome
                if self.state.pixie_2203_outcome != "unresolved"
                else ("observed" if self.state.pixie_2203_observed else "unresolved")
            ),
            "2201_black_stone_castle": (
                self.state.castle_2201_outcome
                if self.state.castle_2201_outcome != "unresolved"
                else ("inspected" if self.state.castle_2201_inspected else "unresolved")
            ),
            "2401_ant_warrens_cube": (
                self.state.cube_2401_outcome
                if self.state.cube_2401_outcome != "unresolved"
                else (
                    self.state.warrens_2401_queen_outcome
                    if self.state.warrens_2401_queen_outcome != "unresolved"
                    else ("surveyed" if self.state.warrens_2401_surveyed else "unresolved")
                )
            ),
        }

    # -----------------------------------------------------------------------
    # Travel, Rest, Outfitter & Tactical Preparations
    # -----------------------------------------------------------------------

    def supply_price(self, item_id: str) -> int:
        meta = NORTHEAST_WILDS_SUPPLY_CATALOG.get(item_id)
        if meta is None:
            raise ValueError(f"unknown_northeast_wilds_supply:{item_id}")
        return adjusted_service_cost_gp(self.state.k1_factions, "faction.bm.vasans", int(meta["base_gp"]))

    def travel_to(self, destination: str) -> str:
        if destination not in LOCATIONS_HEX:
            raise ValueError(f"unknown_northeast_wilds_location:{destination}")
        if destination == self.state.location_id:
            return f"Already at {self.current_location_name()}."
        if destination in SLICE2_LOCATIONS and not self.state.slice2_unlocked:
            raise ValueError("northeast_wilds_slice2_locked")
        leg = TRAVEL_MATRIX.get((self.state.location_id, destination))
        if leg is None:
            raise ValueError(f"no_northeast_wilds_route:{self.state.location_id}->{destination}")
        rounds, charter_gp, _hexes = leg
        if self.state.party_gp < charter_gp:
            raise ValueError(f"insufficient_gp:have={self.state.party_gp},need={charter_gp}")
        self.state.party_gp -= charter_gp
        if self.state.rations_days > 0 and rounds >= ROUNDS_PER_HOUR * 5:
            self.state.rations_days = max(0, self.state.rations_days - 1)
        self._advance_time(rounds)
        self.state.location_id = destination
        if destination != "loc.bmnw.ant_warrens_2401":
            self.state.warren_view = "river_valley"
        if destination == "loc.bmnw.crimson_hills_2306" and self.state.ravine_2306_outcome == "unresolved":
            self._activate_clock_if_dormant("clock.bm.2306.ravine_encirclement")
        elif destination == "loc.bmnw.pixie_village_2203" and self.state.pixie_2203_outcome == "unresolved":
            self._activate_clock_if_dormant("clock.bm.2203.pixie_mischief_escalation")
        elif destination == "loc.bmnw.ant_warrens_2401" and self.state.warrens_2401_queen_outcome == "unresolved":
            self._activate_clock_if_dormant("clock.bm.2401.ant_colony_swarm_tide")
        hrs = max(1, rounds // ROUNDS_PER_HOUR)
        lun = self.lunar()
        extra = (
            f" ({lun.phase_label} — {'Full Moon active!' if lun.is_full_moon else f'{lun.days_until_full_moon}d to Full Moon'})"
            if destination == "loc.bmnw.black_stone_castle_2201"
            else ""
        )
        return f"Traveled to {self.current_location_name()} ({hrs} hr){extra}."

    def rest(self, kind: Literal["short", "long"] = "long") -> str:
        if kind == "short":
            self._advance_time(ROUNDS_PER_SHORT_REST)
            return f"Completed a 1-hour Short Rest at {self.current_location_name()}."
        if self.state.location_id not in FORTIFIED_REST_LOCATIONS:
            raise ValueError("long_rest_requires_crimson_hills_camp")
        if self.state.ravine_2306_outcome == "unresolved" and not self.state.ravine_2306_scouted:
            raise ValueError("scout_or_relieve_crimson_ridge_before_long_rest")
        self._advance_time(ROUNDS_PER_LONG_REST)
        if self.state.rations_days > 0:
            self.state.rations_days -= 1
        return "Completed an 8-hour Long Rest beside Halvdan's Crimson Hills ridge campfires."

    def buy_field_supply(self, item_id: str) -> str:
        if self.state.location_id != "loc.bmnw.crimson_hills_2306":
            raise ValueError("outfitter_requires_crimson_hills_2306")
        if item_id not in NORTHEAST_WILDS_SUPPLY_CATALOG:
            raise ValueError(f"unknown_northeast_wilds_supply:{item_id}")
        price = self.supply_price(item_id)
        if self.state.party_gp < price:
            raise ValueError(f"insufficient_gp:have={self.state.party_gp},need={price}")
        self.state.party_gp -= price
        if item_id == "wild_north_rations":
            self.state.rations_days += 4
            return f"Purchased Taldane Dried Venison & Hardtack (+4 rations) for {price} gp."
        self.state.supply_stock[item_id] = int(self.state.supply_stock.get(item_id, 0)) + 1
        label = NORTHEAST_WILDS_SUPPLY_CATALOG[item_id]["label"]
        return f"Purchased {label} for {price} gp."

    def arm_tactical_prep(self, item_id: str) -> str:
        qty = int(self.state.supply_stock.get(item_id, 0))
        if qty <= 0:
            raise ValueError(f"missing_supply_stock:{item_id}")
        if item_id == "silvered_moon_salts":
            if self.state.moon_salts_armed:
                return "Consecrated Moon-Ward Salts are already armed."
            self.state.moon_salts_armed = True
        elif item_id == "pixie_honey_bells":
            if self.state.pixie_bells_armed:
                return "Silvered Bells & Honey-Cakes are already armed."
            self.state.pixie_bells_armed = True
        elif item_id == "alkali_ant_balm":
            if self.state.ant_balm_armed:
                return "Formic-Proof Chalk & Lye Balm is already armed."
            self.state.ant_balm_armed = True
        elif item_id == "cold_iron_pitch":
            if self.state.cold_iron_pitch_armed:
                return "Pitch-Soaked Torch Bundle is already armed."
            self.state.cold_iron_pitch_armed = True
        else:
            raise ValueError(f"not_armable_prep:{item_id}")
        self.state.supply_stock[item_id] = qty - 1
        return f"Armed {NORTHEAST_WILDS_SUPPLY_CATALOG[item_id]['label']} for the next tactical encounter."

    def consume_armed_preps(self) -> dict[str, bool]:
        snap = {
            "moon_salts_active": bool(self.state.moon_salts_armed),
            "pixie_bells_active": bool(self.state.pixie_bells_armed),
            "ant_balm_active": bool(self.state.ant_balm_armed),
            "cold_iron_pitch_active": bool(self.state.cold_iron_pitch_armed),
        }
        self.state.moon_salts_armed = False
        self.state.pixie_bells_armed = False
        self.state.ant_balm_armed = False
        self.state.cold_iron_pitch_armed = False
        return snap

    # -----------------------------------------------------------------------
    # Slice 1 — 2306 Crimson Hills Ravine & 2203 Pixie Village (L7→L9)
    # -----------------------------------------------------------------------

    def scout_crimson_ravine_2306(self) -> str:
        if self.state.location_id != "loc.bmnw.crimson_hills_2306":
            raise ValueError("must_be_at_crimson_hills_2306")
        if self.state.ravine_2306_scouted:
            return "You already surveyed the twin ravines and refuted the Crimson Hills orc-spectre rumor."
        self.state.ravine_2306_scouted = True
        self.state.rumor18_refuted = True
        self._activate_clock_if_dormant("clock.bm.2306.ravine_encirclement")
        hear_rumor(
            self.state.k1_factions,
            knowledge_id="rumor.bm.18",
            declarations=NORTHEAST_WILDS_KNOWLEDGE,
            heard_from="Castle Blackmarsh harbor talk",
            current_round=self.state.elapsed_rounds,
        )
        refute_rumor(
            self.state.k1_factions,
            knowledge_id="rumor.bm.18",
            declarations=NORTHEAST_WILDS_KNOWLEDGE,
            evidence_note=(
                "Direct ravine reconnaissance in the Crimson Hills proved the howling comes from "
                "living Bloodcrusher war-horns and wind over red shale—not undead orc spectres."
            ),
            current_round=self.state.elapsed_rounds,
            witnesses=["actor.bmnw.halvdan", "actor.bmnw.grokk"],
        )
        verify_knowledge(
            self.state.k1_factions,
            knowledge_id="fact.bmnw.2306_ravine_battle",
            declarations=NORTHEAST_WILDS_KNOWLEDGE,
            evidence_note="Counted 15 Castle Taldane berserkers pinned between two ravines by 30 Bloodcrusher orcs.",
            current_round=self.state.elapsed_rounds,
            witnessed=True,
            witnesses=["actor.bmnw.halvdan"],
        )
        xp, _ = self._claim_reward_once("reward.bmnw.2306_scout_refute", xp=14_000)
        suduk_note = ""
        if self._has_cross_arc_suduk_alliance():
            self.state.suduk_raven_alliance_recognized = True
            suduk_note = " Bloodcrusher scouts recognize King Suduk's Raven-war pact token—parley leverage is open."
        return (
            f"Surveyed the twin Crimson Hills ravines and refuted Rumor 18 (FALSE): no orc spectres haunt "
            f"these gullies—only 30 living Bloodcrusher orcs pressing 15 Castle Taldane berserkers.{suduk_note} (+{xp:,} XP)"
        )

    def parley_ravine_escape_2306(self) -> str:
        if self.state.location_id != "loc.bmnw.crimson_hills_2306":
            raise ValueError("must_be_at_crimson_hills_2306")
        if self.state.ravine_2306_outcome != "unresolved":
            return "The Crimson Hills ravine standoff is already resolved."
        if not self.state.ravine_2306_scouted:
            self.scout_crimson_ravine_2306()
        self.state.ravine_2306_outcome = "parley_relieved"
        self._resolve_clock_if_open("clock.bm.2306.ravine_encirclement", "parley_relieved")
        self._resolve_force("force.bm.2306.bloodcrusher_siege", "withdrawn_under_parley")
        self._resolve_force("force.bm.2306.taldane_berserkers", "rescued_intact")
        bonus_gp = 425 if self._has_cross_arc_suduk_alliance() else 350
        xp, gp = self._claim_reward_once("reward.bmnw.2306_encirclement", xp=36_000, gp=bonus_gp)
        self._apply_standing("faction.bm.vasans", 15, "ev.bmnw.2306_rescue_vasans", "Rescued 15 Castle Taldane berserkers in Crimson Hills")
        self._apply_standing("faction.bm.rangers", 5, "ev.bmnw.2306_rescue_rangers", "Stabilized the Crimson Hills border without needless slaughter")
        self._advance_time(ROUNDS_PER_HOUR * 2)
        if self._has_cross_arc_suduk_alliance():
            self.state.suduk_raven_alliance_recognized = True
            return (
                f"Invoked King Suduk's Bloodcrusher accord before Ravine Warchief Grokk, securing safe-conduct "
                f"so all 15 Castle Taldane berserkers march off the ridge intact (+{xp:,} XP, +{gp} gp)."
            )
        return (
            f"Staged a resonant east-gully horn feint and brokered iron-honor withdrawal with Warchief Grokk, "
            f"opening the spur so all 15 Castle Taldane berserkers escape intact (+{xp:,} XP, +{gp} gp)."
        )

    def record_ravine_combat_victory_2306(self) -> str:
        if self.state.ravine_2306_outcome != "unresolved":
            return "The Crimson Hills ravine standoff is already resolved."
        if not self.state.ravine_2306_scouted:
            self.state.ravine_2306_scouted = True
            self.state.rumor18_refuted = True
            hear_rumor(
                self.state.k1_factions,
                knowledge_id="rumor.bm.18",
                declarations=NORTHEAST_WILDS_KNOWLEDGE,
                heard_from="Castle Blackmarsh harbor talk",
                current_round=self.state.elapsed_rounds,
            )
            refute_rumor(
                self.state.k1_factions,
                knowledge_id="rumor.bm.18",
                declarations=NORTHEAST_WILDS_KNOWLEDGE,
                evidence_note="Living Bloodcrusher steel—not orc spectres—held the Crimson Hills ravines.",
                current_round=self.state.elapsed_rounds,
            )
            verify_knowledge(
                self.state.k1_factions,
                knowledge_id="fact.bmnw.2306_ravine_battle",
                declarations=NORTHEAST_WILDS_KNOWLEDGE,
                evidence_note="Broke the Bloodcrusher encirclement relieving 15 Castle Taldane berserkers.",
                current_round=self.state.elapsed_rounds,
                witnessed=True,
            )
            self._claim_reward_once("reward.bmnw.2306_scout_refute", xp=14_000)
        self.state.ravine_2306_outcome = "combat_relieved"
        self._resolve_clock_if_open("clock.bm.2306.ravine_encirclement", "combat_relieved")
        self._resolve_force("force.bm.2306.bloodcrusher_siege", "vanguard_broken")
        self._resolve_force("force.bm.2306.taldane_berserkers", "rescued_in_battle")
        xp, gp = self._claim_reward_once("reward.bmnw.2306_encirclement", xp=36_000, gp=450)
        self._apply_standing("faction.bm.vasans", 18, "ev.bmnw.2306_rescue_vasans", "Shattered the Bloodcrusher siege around Castle Taldane berserkers")
        self._apply_standing("faction.bm.rangers", 5, "ev.bmnw.2306_rescue_rangers", "Cleared the Crimson Hills pass")
        return (
            f"Shattered Warchief Grokk's Bloodcrusher encirclement and relieved Skald-Captain Halvdan's "
            f"15 Castle Taldane berserkers (+{xp:,} XP, +{gp} gp)."
        )

    def observe_pixie_village_2203(self) -> str:
        if self.state.location_id != "loc.bmnw.pixie_village_2203":
            raise ValueError("must_be_at_pixie_village_2203")
        if self.state.pixie_2203_observed:
            return "You already mapped the pixies' miniature wooden tree platforms and ancient oak guardian."
        self.state.pixie_2203_observed = True
        self._activate_clock_if_dormant("clock.bm.2203.pixie_mischief_escalation")
        verify_knowledge(
            self.state.k1_factions,
            knowledge_id="fact.bmnw.2203_pixie_canopy",
            declarations=NORTHEAST_WILDS_KNOWLEDGE,
            evidence_note="Observed 85 forest pixies perched on miniature wooden tree platforms above slumbering Treant roots.",
            current_round=self.state.elapsed_rounds,
            witnessed=True,
            witnesses=["actor.bmnw.thistlewink"],
        )
        xp, _ = self._claim_reward_once("reward.bmnw.2203_observe", xp=8_000)
        return (
            f"Mapped the eighty-five pixies' miniature tree-platform village and spotted Old Bramblebough's "
            f"slumbering Treant roots beneath the oaks (+{xp:,} XP)."
        )

    def play_pixie_riddles_2203(self) -> str:
        if self.state.location_id != "loc.bmnw.pixie_village_2203":
            raise ValueError("must_be_at_pixie_village_2203")
        if self.state.pixie_2203_outcome != "unresolved":
            return "The Pixie Village canopy passage is already settled."
        if not self.state.pixie_2203_observed:
            self.observe_pixie_village_2203()
        self.state.pixie_2203_outcome = "riddle_truce"
        self.state.pixie_pollen_musk_owned = True
        self.state.pixie_2201_lore_heard = True
        self._resolve_clock_if_open("clock.bm.2203.pixie_mischief_escalation", "riddle_truce")
        self._resolve_force("force.bm.2203.pixie_canopy_village", "befriended_riddle_truce")
        used_bells = False
        if self.state.pixie_bells_armed:
            self.state.pixie_bells_armed = False
            used_bells = True
        elif int(self.state.supply_stock.get("pixie_honey_bells", 0)) > 0:
            self.state.supply_stock["pixie_honey_bells"] = int(self.state.supply_stock["pixie_honey_bells"]) - 1
            used_bells = True
        gp_reward = 375 if used_bells else 300
        xp, gp = self._claim_reward_once("reward.bmnw.2203_pixie_village", xp=28_000, gp=gp_reward)
        self._apply_standing("faction.bm.greywood_court", 10, "ev.bmnw.2203_pixie_truce_court", "Honored woodland fey hospitality in the northeastern canopy")
        self._apply_standing("faction.bm.rangers", 5, "ev.bmnw.2203_pixie_truce_rangers", "Won peaceful canopy passage past the Pixie Village")
        self._advance_time(ROUNDS_PER_HOUR * 2)
        bell_note = " Your Silvered Bells & Honey-Cakes delighted the canopy platforms into a rich gift." if used_bells else ""
        return (
            f"Outwitted Thistlewink's platform riddles without drawing steel, earning an acorn flask of "
            f"Pixie Pollen-Musk (masks scent inside the Giant Ant Warrens) and century-old canopy lore on "
            f"the Brotherhood of the Raven's Full-Moon doom at the Black-Stone Castle.{bell_note} (+{xp:,} XP, +{gp} gp)"
        )

    def record_pixie_combat_victory_2203(self) -> str:
        if self.state.pixie_2203_outcome != "unresolved":
            return "The Pixie Village canopy passage is already settled."
        if not self.state.pixie_2203_observed:
            self.state.pixie_2203_observed = True
            verify_knowledge(
                self.state.k1_factions,
                knowledge_id="fact.bmnw.2203_pixie_canopy",
                declarations=NORTHEAST_WILDS_KNOWLEDGE,
                evidence_note="Fought through the 85-pixie canopy snares and awakened Treant guardian.",
                current_round=self.state.elapsed_rounds,
                witnessed=True,
            )
            self._claim_reward_once("reward.bmnw.2203_observe", xp=8_000)
        self.state.pixie_2203_outcome = "canopy_broken"
        self.state.pixie_pollen_musk_owned = True
        self._resolve_clock_if_open("clock.bm.2203.pixie_mischief_escalation", "canopy_broken")
        self._resolve_force("force.bm.2203.pixie_canopy_village", "scattered_high_boughs")
        xp, gp = self._claim_reward_once("reward.bmnw.2203_pixie_village", xp=28_000, gp=375)
        self._apply_standing("faction.bm.rangers", 5, "ev.bmnw.2203_pixie_truce_rangers", "Cleared the northeastern forest trail")
        return (
            f"Felled the awakened canopy Treant and drove the tormenting pixie archers high into the crowns, "
            f"recovering a flask of Pixie Pollen-Musk beneath the wooden platforms (+{xp:,} XP, +{gp} gp)."
        )

    def seal_slice1_warrant_2306(self) -> str:
        if self.state.location_id != "loc.bmnw.crimson_hills_2306":
            raise ValueError("must_be_at_crimson_hills_2306")
        if self.state.slice1_warrant_sealed:
            return "The Northeast March Warrant is already sealed."
        if self.slice1_resolved_count() < 2:
            raise ValueError("resolve_crimson_hills_and_pixie_village_first")
        self.state.slice1_warrant_sealed = True
        self.state.slice2_unlocked = True
        self.state.slice_id = "slice2"
        xp, gp = self._claim_reward_once("reward.bmnw.slice1_warrant", xp=14_000, gp=300)
        return (
            f"Skald-Captain Halvdan seals the Northeast March Warrant, opening the northern tracks to the "
            f"Cursed Black-Stone Castle and the river-valley Giant Ant Warrens (+{xp:,} XP, +{gp} gp)."
        )

    # -----------------------------------------------------------------------
    # Slice 2 — 2201 Cursed Black-Stone Castle (Lunar Calendar + Raven 1807)
    # -----------------------------------------------------------------------

    def inspect_black_stone_castle_2201(self) -> str:
        if self.state.location_id != "loc.bmnw.black_stone_castle_2201":
            raise ValueError("must_be_at_black_stone_castle_2201")
        if self.state.castle_2201_inspected:
            return "You already inspected the twisted skeletal remains, Raven banners, and black-stone masonry."
        self.state.castle_2201_inspected = True
        self.state.castle_2201_raven_log_recovered = True
        self.state.castle_2201_stone_linked = True
        verify_knowledge(
            self.state.k1_factions,
            knowledge_id="fact.bmnw.2201_raven_reoccupation_fate",
            declarations=NORTHEAST_WILDS_KNOWLEDGE,
            evidence_note=(
                "Recovered century-old Brotherhood of the Raven expedition dispatches amid twisted skeletal "
                "remains confirming every reoccupation dies after the Full Moon."
            ),
            current_round=self.state.elapsed_rounds,
            witnessed=True,
            witnesses=["actor.bmnw.raven_shade"],
        )
        verify_knowledge(
            self.state.k1_factions,
            knowledge_id="fact.bmnw.2201_black_stone_provenance",
            declarations=NORTHEAST_WILDS_KNOWLEDGE,
            evidence_note=(
                "Assayed the castle's matte-black masonry: identical star-fallen mineral grain to "
                "The Mountain That Fell and the Tave Marshes monolith."
            ),
            current_round=self.state.elapsed_rounds,
            witnessed=True,
        )
        xp, _ = self._claim_reward_once("reward.bmnw.2201_inspect", xp=12_000)
        cross_notes: list[str] = []
        if self._has_cross_arc_raven_intel():
            cross_notes.append("The century-old cipher seals match Autarch Elana's Brotherhood of the Raven archives.")
        if self._has_cross_arc_star_stone_knowledge():
            cross_notes.append("You immediately recognize the matte-black ashlar as star-fallen stone from The Mountain That Fell.")
        suffix = (" " + " ".join(cross_notes)) if cross_notes else ""
        lun = self.lunar()
        moon_note = (
            " The Full Moon hangs overhead—the lunar curse is active right now!"
            if lun.is_full_moon
            else f" Current phase: {lun.phase_label} ({lun.days_until_full_moon}d until Full Moon)."
        )
        return (
            f"Inspected the twisted skeletal remains and century-old Brotherhood of the Raven banners.{suffix}"
            f"{moon_note} (+{xp:,} XP)"
        )

    def wait_for_full_moon_2201(self) -> str:
        if self.state.location_id != "loc.bmnw.black_stone_castle_2201":
            raise ValueError("must_be_at_black_stone_castle_2201")
        rounds_needed = rounds_to_advance_to_full_moon(
            self.state.elapsed_rounds,
            offset_days=self.state.lunar_offset_days,
        )
        if rounds_needed == 0:
            key = full_moon_cycle_key("2201", self.state.elapsed_rounds, offset_days=self.state.lunar_offset_days)
            if key and key not in self.state.castle_2201_full_moon_cycles_witnessed:
                self.state.castle_2201_full_moon_cycles_witnessed.append(key)
            return "The Full Moon already blazes over the black-stone curtain wall—the lunar curse is waking!"
        days_waited = max(1, (rounds_needed + ROUNDS_PER_DAY - 1) // ROUNDS_PER_DAY)
        self._advance_time(rounds_needed)
        if self.state.rations_days > 0:
            self.state.rations_days = max(0, self.state.rations_days - min(days_waited, self.state.rations_days))
        key = full_moon_cycle_key("2201", self.state.elapsed_rounds, offset_days=self.state.lunar_offset_days)
        if key and key not in self.state.castle_2201_full_moon_cycles_witnessed:
            self.state.castle_2201_full_moon_cycles_witnessed.append(key)
        return (
            f"Camped safely outside the black-stone perimeter for {days_waited} day(s) until the Full Moon "
            f"crested the broken parapet. Pale-violet lunar fire now flares across the skeletal courtyard!"
        )

    def consecrate_black_stone_castle_2201(self) -> str:
        if self.state.location_id != "loc.bmnw.black_stone_castle_2201":
            raise ValueError("must_be_at_black_stone_castle_2201")
        if self.state.castle_2201_outcome != "unresolved":
            return "The Cursed Black-Stone Castle's Full-Moon wrath is already laid to rest."
        if not self.lunar().is_full_moon:
            raise ValueError("full_moon_required_at_black_stone_castle_2201")
        if not self.state.castle_2201_inspected:
            self.inspect_black_stone_castle_2201()
        key = full_moon_cycle_key("2201", self.state.elapsed_rounds, offset_days=self.state.lunar_offset_days)
        if key and key not in self.state.castle_2201_full_moon_cycles_witnessed:
            self.state.castle_2201_full_moon_cycles_witnessed.append(key)
        self.state.castle_2201_outcome = "consecrated_banished"
        xp, gp = self._claim_reward_once("reward.bmnw.2201_full_moon_curse", xp=46_000, gp=500)
        self.state.viz_ledger, viz_gained = grant_viz(
            self.state.viz_ledger,
            source_id="viz.bmnw.2201_lunar_hearth",
            amount=2,
            form="iridescent_rock",
        )
        self._apply_standing("faction.bm.rangers", 12, "ev.bmnw.2201_curse_rangers", "Broke the Full-Moon curse of the Black-Stone Castle")
        self._apply_standing("faction.bm.viz_club", 10, "ev.bmnw.2201_curse_viz", "Assayed and stabilized lunar-resonant star-fallen masonry")
        self._advance_time(ROUNDS_PER_HOUR * 2)
        return (
            f"Scribed counter-runes in consecrated salt around the black-stone focal hearth beneath the Full Moon, "
            f"freeing the twisted Raven dead and condensing +{viz_gained} Shared Viz (+{xp:,} XP, +{gp} gp)."
        )

    def record_black_stone_combat_victory_2201(self) -> str:
        if self.state.castle_2201_outcome != "unresolved":
            return "The Cursed Black-Stone Castle's Full-Moon wrath is already laid to rest."
        if not self.state.castle_2201_inspected:
            self.state.castle_2201_inspected = True
            self.state.castle_2201_raven_log_recovered = True
            self.state.castle_2201_stone_linked = True
            verify_knowledge(
                self.state.k1_factions,
                knowledge_id="fact.bmnw.2201_raven_reoccupation_fate",
                declarations=NORTHEAST_WILDS_KNOWLEDGE,
                evidence_note="Survived the Full Moon inside the Black-Stone Castle and vanquished the Raven dead.",
                current_round=self.state.elapsed_rounds,
                witnessed=True,
            )
            verify_knowledge(
                self.state.k1_factions,
                knowledge_id="fact.bmnw.2201_black_stone_provenance",
                declarations=NORTHEAST_WILDS_KNOWLEDGE,
                evidence_note="Confirmed star-fallen black-stone lunar resonance matching The Mountain That Fell and the Tave Marshes monolith.",
                current_round=self.state.elapsed_rounds,
                witnessed=True,
            )
            self._claim_reward_once("reward.bmnw.2201_inspect", xp=12_000)
        key = full_moon_cycle_key("2201", self.state.elapsed_rounds, offset_days=self.state.lunar_offset_days)
        if key and key not in self.state.castle_2201_full_moon_cycles_witnessed:
            self.state.castle_2201_full_moon_cycles_witnessed.append(key)
        self.state.castle_2201_outcome = "host_banished"
        xp, gp = self._claim_reward_once("reward.bmnw.2201_full_moon_curse", xp=46_000, gp=600)
        self.state.viz_ledger, viz_gained = grant_viz(
            self.state.viz_ledger,
            source_id="viz.bmnw.2201_lunar_hearth",
            amount=2,
            form="iridescent_rock",
        )
        self._apply_standing("faction.bm.rangers", 12, "ev.bmnw.2201_curse_rangers", "Vanquished the Full-Moon curse host at the Black-Stone Castle")
        self._apply_standing("faction.bm.viz_club", 10, "ev.bmnw.2201_curse_viz", "Recovered lunar-charged black-stone Viz core")
        return (
            f"Stood vigil beneath the Full Moon and banished the century-dead Raven Wraith, Ghosts, and Wights, "
            f"shattering the curse and harvesting +{viz_gained} Shared Viz (+{xp:,} XP, +{gp} gp)."
        )

    # -----------------------------------------------------------------------
    # Slice 2 — 2401 Giant Ant Warrens & Buried 10'×10'×10' Cube
    # -----------------------------------------------------------------------

    def toggle_warren_view_2401(self, view: Literal["river_valley", "queens_chamber"]) -> str:
        if self.state.location_id != "loc.bmnw.ant_warrens_2401":
            raise ValueError("must_be_at_ant_warrens_2401")
        if view == "queens_chamber" and not self.state.warrens_2401_surveyed:
            raise ValueError("survey_ant_warrens_before_entering_queens_chamber")
        self.state.warren_view = view
        if view == "queens_chamber":
            return "Descended into the subterranean Queen's Chamber built around the buried 10'×10'×10' black cube."
        return "Returned to the half-mile river valley overlook above the 300-ant earthen warren mounds."

    def survey_ant_warrens_2401(self) -> str:
        if self.state.location_id != "loc.bmnw.ant_warrens_2401":
            raise ValueError("must_be_at_ant_warrens_2401")
        if self.state.warrens_2401_surveyed:
            return "You already mapped the half-mile river-valley giant ant warrens."
        self.state.warrens_2401_surveyed = True
        self._activate_clock_if_dormant("clock.bm.2401.ant_colony_swarm_tide")
        verify_knowledge(
            self.state.k1_factions,
            knowledge_id="fact.bmnw.2401_ant_warrens_viz",
            declarations=NORTHEAST_WILDS_KNOWLEDGE,
            evidence_note="Surveyed 300 giant ants along the half-mile river valley; confirmed 1-in-20 eggs hold 1 Viz.",
            current_round=self.state.elapsed_rounds,
            witnessed=True,
        )
        xp, _ = self._claim_reward_once("reward.bmnw.2401_survey", xp=12_000)
        return (
            f"Surveyed the half-mile river-valley warrens of 300 giant ants, tracing the brood tunnels down to "
            f"the Queen's Chamber and confirming that 1 in every 20 ant eggs glows with pure Viz (+{xp:,} XP)."
        )

    def _harvest_exact_1_in_20_ant_eggs(self) -> int:
        if self.state.warrens_2401_eggs_sorted >= ANT_EGG_CLUTCH_SIZE:
            return 0
        self.state.warrens_2401_eggs_sorted = ANT_EGG_CLUTCH_SIZE
        viz_count = ANT_EGG_CLUTCH_SIZE // ANT_EGGS_PER_VIZ  # Exact 60 / 20 = 3 Viz
        self.state.viz_ledger, gained = grant_viz(
            self.state.viz_ledger,
            source_id="viz.bmnw.2401_ant_eggs",
            amount=viz_count,
            form="iridescent_rock",
        )
        self.state.warrens_2401_egg_viz_yielded = gained
        return gained

    def cull_ant_eggs_pollen_2401(self) -> str:
        if self.state.location_id != "loc.bmnw.ant_warrens_2401":
            raise ValueError("must_be_at_ant_warrens_2401")
        if self.state.warrens_2401_queen_outcome != "unresolved":
            return "The Queen's Chamber egg clutch is already harvested."
        if not self.state.warrens_2401_surveyed:
            self.survey_ant_warrens_2401()
        self.state.warren_view = "queens_chamber"
        self.state.warrens_2401_queen_outcome = "pollen_infiltrated"
        self._resolve_clock_if_open("clock.bm.2401.ant_colony_swarm_tide", "pollen_infiltrated")
        self._resolve_force("force.bm.2401.giant_ant_colony", "bypassed_with_pollen_smoke")
        viz_gained = self._harvest_exact_1_in_20_ant_eggs()
        gp_bonus = 500 if self.state.pixie_pollen_musk_owned else 450
        xp, gp = self._claim_reward_once("reward.bmnw.2401_queens_chamber", xp=38_000, gp=gp_bonus)
        self._apply_standing("faction.bm.viz_club", 10, "ev.bmnw.2401_eggs_viz", "Confirmed and harvested 1-in-20 giant ant egg Viz")
        self._advance_time(ROUNDS_PER_HOUR * 2)
        musk_note = " Thistlewink's Pixie Pollen-Musk masked your scent past every mandible guard!" if self.state.pixie_pollen_musk_owned else ""
        return (
            f"Slipped into the Queen's Chamber around the buried 10'×10'×10' cube and sorted 60 ant eggs "
            f"(exact 1-in-20 ratio → +{viz_gained} Shared Viz).{musk_note} (+{xp:,} XP, +{gp} gp)"
        )

    def record_ant_queen_victory_2401(self) -> str:
        if self.state.warrens_2401_queen_outcome != "unresolved":
            return "The Queen's Chamber brood guard is already cleared."
        if not self.state.warrens_2401_surveyed:
            self.state.warrens_2401_surveyed = True
            verify_knowledge(
                self.state.k1_factions,
                knowledge_id="fact.bmnw.2401_ant_warrens_viz",
                declarations=NORTHEAST_WILDS_KNOWLEDGE,
                evidence_note="Fought into the 300-ant valley warrens and verified the 1-in-20 Viz egg clutch.",
                current_round=self.state.elapsed_rounds,
                witnessed=True,
            )
            self._claim_reward_once("reward.bmnw.2401_survey", xp=12_000)
        self.state.warren_view = "queens_chamber"
        self.state.warrens_2401_queen_outcome = "queen_slain"
        self._resolve_clock_if_open("clock.bm.2401.ant_colony_swarm_tide", "queen_slain")
        self._resolve_force("force.bm.2401.giant_ant_colony", "queen_chamber_cleared")
        viz_gained = self._harvest_exact_1_in_20_ant_eggs()
        xp, gp = self._claim_reward_once("reward.bmnw.2401_queens_chamber", xp=38_000, gp=550)
        self._apply_standing("faction.bm.viz_club", 10, "ev.bmnw.2401_eggs_viz", "Secured the Queen's Chamber and 1-in-20 Viz eggs")
        return (
            f"Slew the Huge Giant Ant Queen and her formic brood guards around the buried 10'×10'×10' cube, "
            f"sorting 60 pearlescent eggs (exact 1-in-20 ratio → +{viz_gained} Shared Viz; +{xp:,} XP, +{gp} gp)."
        )

    def assay_buried_cube_sealed_2401(self) -> str:
        if self.state.location_id != "loc.bmnw.ant_warrens_2401":
            raise ValueError("must_be_at_ant_warrens_2401")
        if self.state.warrens_2401_queen_outcome == "unresolved":
            raise ValueError("reach_queens_chamber_before_testing_buried_cube")
        if self.state.cube_2401_outcome != "unresolved":
            return "The buried 10'×10'×10' cube's threshold has already been recorded."
        self.state.warren_view = "queens_chamber"
        self.state.cube_2401_outcome = "sealed_assayed"
        verify_knowledge(
            self.state.k1_factions,
            knowledge_id="fact.bmnw.2401_cube_star_fallen_origin",
            declarations=NORTHEAST_WILDS_KNOWLEDGE,
            evidence_note=(
                "Rubbed and assayed the unopened door of the buried 10'×10'×10' cube; matched its "
                "star-fallen alloy signature to The Mountain That Fell and the Tave Marshes monolith while leaving the ancient outer seal intact."
            ),
            current_round=self.state.elapsed_rounds,
            witnessed=True,
        )
        xp, gp = self._claim_reward_once("reward.bmnw.2401_buried_cube", xp=26_000, gp=400)
        self.state.viz_ledger, viz_gained = grant_viz(
            self.state.viz_ledger,
            source_id="viz.bmnw.2401_cube_prism",
            amount=2,
            form="crystalline_shard",
        )
        self._apply_standing("faction.bm.viz_club", 15, "ev.bmnw.2401_cube_viz_club", "Cataloged the buried 10'×10'×10' star-fallen cube for Blackmarsh scholars")
        self._advance_time(ROUNDS_PER_HOUR)
        link_note = (
            " The resonance matches The Mountain That Fell and the Tave Marshes Monolith."
            if self._has_cross_arc_star_stone_knowledge() or self.state.castle_2201_stone_linked
            else ""
        )
        return (
            f"Assayed the buried 10'×10'×10' cube's unopened flush door without tripping its ancient bulkhead, "
            f"siphoning +{viz_gained} Shared Viz from the outer seam.{link_note} (+{xp:,} XP, +{gp} gp)"
        )

    def record_cube_sentinel_victory_2401(self) -> str:
        if self.state.cube_2401_outcome != "unresolved":
            return "The buried 10'×10'×10' cube's threshold has already been recorded."
        self.state.warren_view = "queens_chamber"
        self.state.cube_2401_outcome = "sentinel_defeated"
        verify_knowledge(
            self.state.k1_factions,
            knowledge_id="fact.bmnw.2401_cube_star_fallen_origin",
            declarations=NORTHEAST_WILDS_KNOWLEDGE,
            evidence_note=(
                "Unlatched the buried 10'×10'×10' cube's outer seam door, defeated its star-fallen "
                "Stone Golem threshold sentinel, and harvested two inner prism Viz before the inner bulkhead locked."
            ),
            current_round=self.state.elapsed_rounds,
            witnessed=True,
        )
        xp, gp = self._claim_reward_once("reward.bmnw.2401_buried_cube", xp=26_000, gp=700)
        self.state.viz_ledger, viz_gained = grant_viz(
            self.state.viz_ledger,
            source_id="viz.bmnw.2401_cube_prism",
            amount=2,
            form="crystalline_shard",
        )
        self._apply_standing("faction.bm.viz_club", 15, "ev.bmnw.2401_cube_viz_club", "Breached the buried cube threshold and recovered inner star-fallen Viz")
        return (
            f"Shattered the ancient star-fallen Stone Golem sentinel at the buried 10'×10'×10' cube's door and "
            f"claimed +{viz_gained} Shared Viz from the prism niche (+{xp:,} XP, +{gp} gp)."
        )

    # -----------------------------------------------------------------------
    # Final Chronicle Debrief
    # -----------------------------------------------------------------------

    def debrief_northeast_wilds(self) -> str:
        if self.state.location_id not in {"loc.bmnw.crimson_hills_2306", "loc.bmnw.black_stone_castle_2201"}:
            raise ValueError("debrief_requires_crimson_hills_or_cleared_castle")
        if self.state.arc_debriefed:
            return "The Northeast Wilds & Crimson Hills chronicle is already sealed."
        if self.slice2_resolved_count() < 2:
            raise ValueError("resolve_black_stone_castle_and_ant_warrens_first")
        self.state.arc_debriefed = True
        xp, gp = self._claim_reward_once("reward.bmnw.chronicle_debrief", xp=14_000, gp=500)
        self._apply_standing("faction.bm.vasans", 10, "ev.bmnw.chronicle_vasans", "Secured the Crimson Hills and far northeastern borderlands")
        self._apply_standing("faction.bm.rangers", 10, "ev.bmnw.chronicle_rangers", "Completed the final Blackmarsh northeastern frontier survey")
        return (
            f"Sealed the Northeast Wilds & Crimson Hills Chronicle (+{xp:,} XP, +{gp} gp; "
            f"Rumor 18 refuted: {is_rumor_refuted(self.state.k1_factions, 'rumor.bm.18')}, "
            f"Shared Viz: {self.state.viz_ledger.total_viz})."
        )
