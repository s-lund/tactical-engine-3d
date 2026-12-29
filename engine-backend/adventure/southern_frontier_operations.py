"""Deterministic operations & state machine for Blackmarsh — Southern Frontier & Swamp Monolith (L6–10).

Covers all 6 locales from Robert S. Conley's *Blackmarsh* (CC BY 4.0,
``Blackmarsh_Ver_11.rtf.txt``) across two slices delivered together:
- Slice 1 — Grand Kingdom Frontier & Grey Sea Smugglers (L6→L8, 80,000 party XP budget):
  ``1518`` Norbury Castle & Sir Dennis Langre (Grand Kingdom frontier suspecting Lord
  Maracan of Jorvik), ``1217`` Westwall Hill Giant Steading (8 hill giants raiding
  Jorvik & Norbury farms), ``1306`` Smuggler Fishing Isles (five islands southwest of
  Muncaester evading Duke Caedwine's taxmen).
- Slice 2 — Black Marshes, Shelleater Coast & Full-Moon Monolith (L8→L10, 120,000 party XP
  budget; 200,000 total):
  ``1014`` Chimera Nesting Island (herd of chimerae in the Black Marshes),
  ``1609`` Shelleater Kobold Clans (325 kobolds across six feuding coastal-swamp clans),
  ``1709`` Full-Moon Weretiger Monolith (reuses the 28-day Lunar Calendar in
  ``adventure/lunar_calendar.py`` + links the black stone monolith directly to ``1309``
  The Mountain That Fell + reveals all-race weretiger rites).

Rules authority: ``rules/SRD_CC_v5.2.pdf`` exclusively (see repo-root ``NOTICE``).
"""
from __future__ import annotations

from typing import Annotated, Any, Literal

from pydantic import BaseModel, ConfigDict, Field

from adventure.k1_factions import (
    BLACKMARSH_ALL_FACTIONS,
    BLACKMARSH_FACTIONS,
    FactionDefinition,
    FactionLedgerState,
    KnowledgeDeclaration,
    adjusted_service_cost_gp,
    apply_standing_delta,
    initialize_faction_ledger,
    is_factual_gate_satisfied,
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


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


# ---------------------------------------------------------------------------
# Canonical Locations, Hex Map, Factions, Knowledge, Clocks & Travel Network
# ---------------------------------------------------------------------------

LOCATIONS_HEX: dict[str, str] = {
    "loc.bmsf.norbury_castle_1518": "1518",
    "loc.bmsf.hill_giant_steading_1217": "1217",
    "loc.bmsf.smuggler_isles_1306": "1306",
    "loc.bmsf.chimera_island_1014": "1014",
    "loc.bmsf.shelleater_clans_1609": "1609",
    "loc.bmsf.weretiger_monolith_1709": "1709",
}

LOCATIONS_NAME: dict[str, str] = {
    "loc.bmsf.norbury_castle_1518": "Norbury Castle & Sir Dennis Langre",
    "loc.bmsf.hill_giant_steading_1217": "Westwall Hill Giant Steading",
    "loc.bmsf.smuggler_isles_1306": "Smuggler Fishing Isles",
    "loc.bmsf.chimera_island_1014": "Chimera Nesting Island",
    "loc.bmsf.shelleater_clans_1609": "Shelleater Kobold Clans Coast",
    "loc.bmsf.weretiger_monolith_1709": "Full-Moon Weretiger Monolith (Tave Marshes)",
}

SLICE1_LOCATIONS: frozenset[str] = frozenset(
    {
        "loc.bmsf.norbury_castle_1518",
        "loc.bmsf.hill_giant_steading_1217",
        "loc.bmsf.smuggler_isles_1306",
    }
)
SLICE2_LOCATIONS: frozenset[str] = frozenset(
    {
        "loc.bmsf.chimera_island_1014",
        "loc.bmsf.shelleater_clans_1609",
        "loc.bmsf.weretiger_monolith_1709",
    }
)
FORTIFIED_REST_LOCATIONS: frozenset[str] = frozenset(
    {
        "loc.bmsf.norbury_castle_1518",
    }
)

SOUTHERN_FRONTIER_FACTIONS: dict[str, FactionDefinition] = {
    "faction.bm.grand_kingdom": BLACKMARSH_FACTIONS["faction.bm.grand_kingdom"],
    "faction.bm.jorvik": BLACKMARSH_FACTIONS["faction.bm.jorvik"],
    "faction.bm.ostrobards": BLACKMARSH_FACTIONS["faction.bm.ostrobards"],
    "faction.bm.rangers": BLACKMARSH_FACTIONS["faction.bm.rangers"],
    "faction.bm.viz_club": BLACKMARSH_FACTIONS["faction.bm.viz_club"],
}

SOUTHERN_FRONTIER_KNOWLEDGE: dict[str, KnowledgeDeclaration] = {
    k.id: k
    for k in (
        KnowledgeDeclaration(
            id="fact.bmsf.1518_maracan_ulterior_agenda",
            source_anchor="1518 Norbury Castle (RTF L334–339); 1316 Jorvik (L318–323)",
            canonical_truth="true",
            summary="Audited Norbury dispatches confirm Lord Maracan of Jorvik feeds slanted intelligence to Grand Kingdom frontier scouts to inflame anti-elf and anti-Ranger hostility.",
            related_factions=("faction.bm.grand_kingdom", "faction.bm.jorvik", "faction.bm.rangers"),
        ),
        KnowledgeDeclaration(
            id="fact.bmsf.1217_giant_steading",
            source_anchor="1217 Hill Giant Steading (RTF L296–297); Westwall (L123–125)",
            canonical_truth="true",
            summary="Eight hill giants hold a timber steading in the northern Westwall foothills, raiding farms around Jorvik and Norbury Castle.",
            related_factions=("faction.bm.grand_kingdom", "faction.bm.jorvik"),
        ),
        KnowledgeDeclaration(
            id="fact.bmsf.1306_smuggler_channels",
            source_anchor="1306 Smuggler Fishing Isles (RTF L308–309); 1305 Muncaester (L302–307)",
            canonical_truth="true",
            summary="Five fishing islets southwest of Muncaester harbor smuggler clans moving contraband past Duke Caedwine's taxmen and charting hidden coastal lanes.",
            related_factions=("faction.bm.ostrobards", "faction.bm.grand_kingdom"),
        ),
        KnowledgeDeclaration(
            id="fact.bmsf.1014_chimera_rookery",
            source_anchor="1014 Chimera Nesting Island (RTF L280–281)",
            canonical_truth="true",
            summary="A mist-ringed island in the central Black Marshes is a fiery nesting ground for a herd of winged chimerae.",
            related_factions=("faction.bm.grand_kingdom", "faction.bm.rangers"),
        ),
        KnowledgeDeclaration(
            id="fact.bmsf.1609_shelleater_feud",
            source_anchor="1609 Shelleater Kobold Clans (RTF L343–344)",
            canonical_truth="true",
            summary="Three hundred twenty-five Shelleater kobolds occupy the coast-swamp strip in six feuding clans that unite only when outsiders invade.",
            related_factions=("faction.bm.grand_kingdom", "faction.bm.rangers"),
        ),
        KnowledgeDeclaration(
            id="fact.bmsf.1709_mountain_stone_link",
            source_anchor="1709 Weretiger Monolith (RTF L349–350); 1309 Mountain That Fell (L312–313)",
            canonical_truth="true",
            summary="The matte-black monolith crowning the Tave Marshes outcrop is composed of the exact same star-fallen stone as The Mountain That Fell in Smoking Bay.",
            related_factions=("faction.bm.grand_kingdom", "faction.bm.viz_club"),
        ),
        KnowledgeDeclaration(
            id="fact.bmsf.1709_all_races_weretigers",
            source_anchor="1709 Weretiger Monolith (RTF L349–350)",
            canonical_truth="true",
            summary="Under every Full Moon, weretigers of every race—elves, humans, halflings, dwarves, orcs, goblins, and kobolds—emerge from the Tave bogs for solemn rites at the black monolith.",
            related_factions=("faction.bm.grand_kingdom", "faction.bm.rangers", "faction.bm.viz_club"),
        ),
    )
}

SOUTHERN_FRONTIER_K3_CLOCKS: dict[str, AwayClockSpec] = {
    "clock.bm.1217.giant_farm_raids": AwayClockSpec(
        clock_id="clock.bm.1217.giant_farm_raids",
        label="Westwall Hill Giant Farm Raids",
        source_anchor="1217 Hill Giant Steading (RTF L296–297): raiding farms around Jorvik and Norbury Castle",
        trigger_mode="hook_triggered",
        deadline_rounds=ROUNDS_PER_DAY * 4,
        stage_thresholds_rounds=(ROUNDS_PER_DAY * 2, ROUNDS_PER_DAY * 3),
        stage_ids=("stage.1217.norbury_barns_burned", "stage.1217.jorvik_herds_driven"),
    ),
    "clock.bm.1014.chimera_brood_flight": AwayClockSpec(
        clock_id="clock.bm.1014.chimera_brood_flight",
        label="Black Marshes Chimera Brood Foraging",
        source_anchor="1014 Chimera Nesting Island (RTF L280–281): nesting herd of chimerae",
        trigger_mode="hook_triggered",
        deadline_rounds=ROUNDS_PER_DAY * 5,
        stage_thresholds_rounds=(ROUNDS_PER_DAY * 3,),
        stage_ids=("stage.1014.marsh_skiffs_scorched",),
    ),
}

SOUTHERN_FRONTIER_LARGE_FORCES: dict[str, tuple[int, str | None]] = {
    "force.bm.1217.hill_giant_steading": (8, "clock.bm.1217.giant_farm_raids"),
    "force.bm.1014.chimera_herd": (10, "clock.bm.1014.chimera_brood_flight"),
    "force.bm.1609.shelleater_clans": (325, None),
}

# Travel network: (origin, destination) -> (rounds, charter_gp, hexes)
TRAVEL_MATRIX: dict[tuple[str, str], tuple[int, int, int]] = {
    # Slice 1 — Grand Kingdom Frontier & Grey Sea Smugglers
    ("loc.bmsf.norbury_castle_1518", "loc.bmsf.hill_giant_steading_1217"): (ROUNDS_PER_HOUR * 5, 0, 3),
    ("loc.bmsf.hill_giant_steading_1217", "loc.bmsf.norbury_castle_1518"): (ROUNDS_PER_HOUR * 5, 0, 3),
    ("loc.bmsf.norbury_castle_1518", "loc.bmsf.smuggler_isles_1306"): (ROUNDS_PER_HOUR * 10, 15, 12),
    ("loc.bmsf.smuggler_isles_1306", "loc.bmsf.norbury_castle_1518"): (ROUNDS_PER_HOUR * 10, 0, 12),
    ("loc.bmsf.hill_giant_steading_1217", "loc.bmsf.smuggler_isles_1306"): (ROUNDS_PER_HOUR * 9, 15, 11),
    ("loc.bmsf.smuggler_isles_1306", "loc.bmsf.hill_giant_steading_1217"): (ROUNDS_PER_HOUR * 9, 0, 11),
    # Slice 2 — Black Marshes, Shelleater Coast & Full-Moon Monolith
    ("loc.bmsf.norbury_castle_1518", "loc.bmsf.chimera_island_1014"): (ROUNDS_PER_HOUR * 7, 10, 6),
    ("loc.bmsf.chimera_island_1014", "loc.bmsf.norbury_castle_1518"): (ROUNDS_PER_HOUR * 7, 0, 6),
    ("loc.bmsf.hill_giant_steading_1217", "loc.bmsf.chimera_island_1014"): (ROUNDS_PER_HOUR * 5, 10, 4),
    ("loc.bmsf.chimera_island_1014", "loc.bmsf.hill_giant_steading_1217"): (ROUNDS_PER_HOUR * 5, 0, 4),
    ("loc.bmsf.smuggler_isles_1306", "loc.bmsf.shelleater_clans_1609"): (ROUNDS_PER_HOUR * 5, 0, 4),
    ("loc.bmsf.shelleater_clans_1609", "loc.bmsf.smuggler_isles_1306"): (ROUNDS_PER_HOUR * 5, 0, 4),
    ("loc.bmsf.norbury_castle_1518", "loc.bmsf.shelleater_clans_1609"): (ROUNDS_PER_HOUR * 9, 10, 9),
    ("loc.bmsf.shelleater_clans_1609", "loc.bmsf.norbury_castle_1518"): (ROUNDS_PER_HOUR * 9, 0, 9),
    ("loc.bmsf.chimera_island_1014", "loc.bmsf.shelleater_clans_1609"): (ROUNDS_PER_HOUR * 8, 0, 7),
    ("loc.bmsf.shelleater_clans_1609", "loc.bmsf.chimera_island_1014"): (ROUNDS_PER_HOUR * 8, 0, 7),
    ("loc.bmsf.shelleater_clans_1609", "loc.bmsf.weretiger_monolith_1709"): (ROUNDS_PER_HOUR * 3, 0, 1),
    ("loc.bmsf.weretiger_monolith_1709", "loc.bmsf.shelleater_clans_1609"): (ROUNDS_PER_HOUR * 3, 0, 1),
    ("loc.bmsf.norbury_castle_1518", "loc.bmsf.weretiger_monolith_1709"): (ROUNDS_PER_HOUR * 10, 10, 9),
    ("loc.bmsf.weretiger_monolith_1709", "loc.bmsf.norbury_castle_1518"): (ROUNDS_PER_HOUR * 10, 0, 9),
}

SOUTHERN_FRONTIER_SUPPLY_CATALOG: dict[str, dict[str, Any]] = {
    "fire_ward_oil": {
        "label": "Norbury Fire-Ward Oil",
        "base_gp": 100,
        "summary": "Alchemical ash-tallow oil granting Fire Resistance in the next battle (counters Chimera Fire Breath).",
    },
    "silvered_moon_oil": {
        "label": "Silvered Moon-Oil Coating",
        "base_gp": 90,
        "summary": "Silver-dust blade resin granting +1 weapon attack & damage in the next battle (ideal for Tave Weretiger hunts).",
    },
    "giant_bane_caltrops": {
        "label": "Norbury Giant-Bane Kit",
        "base_gp": 75,
        "summary": "Weighted steel caltrops & herbal antitoxin granting +1 AC and Advantage vs Poisoned in the next fight (Westwall Hill Giants).",
    },
    "marsh_wader_stakes": {
        "label": "Shelleater Bog-Wader Stakes",
        "base_gp": 50,
        "summary": "Iron-tipped sounding poles & thick leather waders: bog, snares & shell-pits do not slow the party in your next battle (Shelleater causeway).",
    },
    "frontier_rations": {
        "label": "Grand Kingdom Frontier Rations (4 days)",
        "base_gp": 10,
        "summary": "Salted beef, biscuit tins, and Vasa cider (+4 travel ration days).",
    },
}


# ---------------------------------------------------------------------------
# Durable State Model (Schema-13 Compatible)
# ---------------------------------------------------------------------------


class SouthernFrontierState(_Strict):
    """Complete deterministic state for Blackmarsh — Southern Frontier & Swamp Monolith (L6–10)."""

    schema_version: Literal[13] = 13
    slice_id: Literal["slice1", "slice2"] = "slice1"
    location_id: StrictStr = "loc.bmsf.norbury_castle_1518"
    elapsed_rounds: NatInt = 0
    lunar_offset_days: StrictInt = 11  # Matches Smoking Bay 28-day Lunar Calendar default!
    party_gp: NatInt = 900
    party_xp: NatInt = 0
    rations_days: NatInt = 10
    slice2_unlocked: StrictBool = False

    # 1518 Norbury Castle & Sir Dennis Langre
    dennis_briefed: StrictBool = False
    maracan_dispatches_audited: StrictBool = False
    maracan_cross_arc_corroborated: StrictBool = False
    slice1_charter_sealed: StrictBool = False
    arc_debriefed: StrictBool = False

    # Shared VizLedger (receives 1709 Lunar-Resonant Stone Viz)
    viz_ledger: VizLedger = Field(default_factory=VizLedger)

    # Supply stock & tactical prep buffs
    supply_stock: dict[StrictStr, NatInt] = Field(default_factory=dict)
    fire_ward_armed: StrictBool = False
    silver_edge_armed: StrictBool = False
    giant_bane_armed: StrictBool = False
    bog_waders_armed: StrictBool = False

    # Slice 1 site progression
    giants_1217_scouted: StrictBool = False
    giants_1217_outcome: Literal["unresolved", "herd_stampeded", "giants_slain"] = "unresolved"
    smugglers_1306_surveyed: StrictBool = False
    smugglers_1306_outcome: Literal["unresolved", "channel_truce", "excise_report", "cove_raided"] = "unresolved"
    smuggler_tide_chart_owned: StrictBool = False

    # Slice 2 site progression
    chimera_1014_observed: StrictBool = False
    chimera_1014_outcome: Literal["unresolved", "smoke_salvaged", "chimerae_slain"] = "unresolved"
    shelleater_1609_scouted: StrictBool = False
    shelleater_1609_outcome: Literal["unresolved", "clans_arbitrated", "ambush_broken"] = "unresolved"
    monolith_1709_stone_studied: StrictBool = False
    monolith_1709_mountain_link_verified: StrictBool = False
    monolith_1709_rites_watched: StrictBool = False
    monolith_1709_full_moon_cycles_witnessed: list[StrictStr] = Field(default_factory=list)
    monolith_1709_outcome: Literal["unresolved", "monolith_accord", "weretigers_defeated"] = "unresolved"

    claimed_rewards: list[StrictStr] = Field(default_factory=list)
    k1_factions: FactionLedgerState
    k3_travel: TravelLedgerState


def _default_k1() -> FactionLedgerState:
    return initialize_faction_ledger(
        SOUTHERN_FRONTIER_FACTIONS,
        SOUTHERN_FRONTIER_KNOWLEDGE,
        initially_known_factions={
            "faction.bm.grand_kingdom",
            "faction.bm.jorvik",
            "faction.bm.ostrobards",
            "faction.bm.rangers",
        },
    )


def _default_k3() -> TravelLedgerState:
    return initialize_travel_ledger(
        clocks=SOUTHERN_FRONTIER_K3_CLOCKS,
        signals={},
        large_forces=SOUTHERN_FRONTIER_LARGE_FORCES,
        initial_rations_days=10,
        initial_water_days=10,
    )


# ---------------------------------------------------------------------------
# Deterministic Session Engine
# ---------------------------------------------------------------------------


class SouthernFrontierSession:
    """Pure deterministic state machine for Southern Frontier & Swamp Monolith (L6–10)."""

    def __init__(self, state: SouthernFrontierState | None = None) -> None:
        if state is None:
            self.state = SouthernFrontierState(
                k1_factions=_default_k1(),
                k3_travel=_default_k3(),
            )
        else:
            self.state = state

    @classmethod
    def new_slice1(
        cls,
        *,
        party_gp: int = 900,
        elapsed_rounds: int = 0,
        lunar_offset_days: int = 11,
        k1_factions: FactionLedgerState | None = None,
        k3_travel: TravelLedgerState | None = None,
        viz_ledger: VizLedger | None = None,
    ) -> SouthernFrontierSession:
        k1 = k1_factions.model_copy(deep=True) if k1_factions is not None else _default_k1()
        k3 = k3_travel.model_copy(deep=True) if k3_travel is not None else _default_k3()
        st = SouthernFrontierState(
            slice_id="slice1",
            location_id="loc.bmsf.norbury_castle_1518",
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
        party_gp: int = 1200,
        elapsed_rounds: int = 0,
        lunar_offset_days: int = 11,
        k1_factions: FactionLedgerState | None = None,
        k3_travel: TravelLedgerState | None = None,
        viz_ledger: VizLedger | None = None,
    ) -> SouthernFrontierSession:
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
        return sess

    def dump_snapshot_json(self) -> str:
        return self.state.model_dump_json()

    @classmethod
    def from_snapshot_json(cls, raw: str) -> SouthernFrontierSession:
        return cls(SouthernFrontierState.model_validate_json(raw))

    # --- Internal Helpers --------------------------------------------------

    def lunar(self) -> LunarSnapshot:
        """Exact 28-day Lunar Calendar phase driven strictly by committed elapsed_rounds."""
        return lunar_snapshot(
            self.state.elapsed_rounds,
            offset_days=self.state.lunar_offset_days,
        )

    def _claim_once(self, claim_id: str, *, xp: int = 0, gp: int = 0) -> bool:
        if claim_id in self.state.claimed_rewards:
            return False
        self.state.claimed_rewards.append(claim_id)
        self.state.party_xp += max(0, int(xp))
        self.state.party_gp += max(0, int(gp))
        return True

    def _advance_time(self, rounds: int) -> None:
        if rounds <= 0:
            return
        self.state.elapsed_rounds += int(rounds)
        advance_clocks_and_signals(
            self.state.k3_travel,
            delta_rounds=int(rounds),
            new_current_round=self.state.elapsed_rounds,
            clock_specs=SOUTHERN_FRONTIER_K3_CLOCKS,
        )

    def _ensure_clock_active(self, clock_id: str) -> None:
        clock = self.state.k3_travel.clocks.get(clock_id)
        if clock is not None and clock.status == "dormant":
            activate_clock(self.state.k3_travel, clock_id, current_round=self.state.elapsed_rounds)

    def _resolve_clock_safe(self, clock_id: str, outcome: str) -> None:
        clock = self.state.k3_travel.clocks.get(clock_id)
        if clock is not None and clock.status in {"dormant", "active"}:
            resolve_clock(self.state.k3_travel, clock_id, outcome=outcome)

    def _apply_delta_safe(self, faction_id: str, delta: int, event_id: str, reason: str) -> None:
        if event_id in self.state.k1_factions.applied_events:
            return
        apply_standing_delta(
            self.state.k1_factions,
            faction_id=faction_id,
            delta=delta,
            event_id=event_id,
            current_round=self.state.elapsed_rounds,
            reason=reason,
            factions=BLACKMARSH_ALL_FACTIONS,
        )

    def _verify_sf_fact(self, knowledge_id: str, evidence_note: str, *, witnessed: bool = False) -> None:
        verify_knowledge(
            self.state.k1_factions,
            knowledge_id=knowledge_id,
            declarations=SOUTHERN_FRONTIER_KNOWLEDGE,
            evidence_note=evidence_note,
            current_round=self.state.elapsed_rounds,
            witnessed=witnessed,
        )

    def supply_price(self, item_id: str) -> int:
        if item_id not in SOUTHERN_FRONTIER_SUPPLY_CATALOG:
            raise ValueError(f"unknown_southern_frontier_supply:{item_id}")
        base_gp = int(SOUTHERN_FRONTIER_SUPPLY_CATALOG[item_id]["base_gp"])
        return adjusted_service_cost_gp(self.state.k1_factions, "faction.bm.grand_kingdom", base_gp)

    # --- Travel & Rest -----------------------------------------------------

    def travel_to(self, destination: str) -> str:
        if destination not in LOCATIONS_HEX:
            raise ValueError(f"unknown_southern_frontier_location:{destination}")
        if destination in SLICE2_LOCATIONS and not self.state.slice2_unlocked:
            raise ValueError("southern_frontier_slice2_locked")
        origin = self.state.location_id
        if destination == origin:
            return f"Already stationed at {LOCATIONS_NAME[origin]}."
        leg = TRAVEL_MATRIX.get((origin, destination))
        if leg is None:
            raise ValueError(f"no_southern_frontier_route:{origin}->{destination}")
        rounds, charter_gp, _hexes = leg
        # Smuggler tide-chart waives coastal boat charter fees!
        if self.state.smuggler_tide_chart_owned and charter_gp > 0:
            charter_gp = 0
        if self.state.party_gp < charter_gp:
            raise ValueError(f"insufficient_gp:need={charter_gp},have={self.state.party_gp}")
        self.state.party_gp -= charter_gp
        days = max(1, rounds // ROUNDS_PER_DAY) if rounds >= ROUNDS_PER_DAY else (1 if rounds >= ROUNDS_PER_HOUR * 6 else 0)
        if days > 0 and self.state.rations_days > 0:
            self.state.rations_days = max(0, self.state.rations_days - days)
        self.state.location_id = destination
        self._advance_time(rounds)
        fee_txt = f" ({charter_gp} gp coastal charter)" if charter_gp > 0 else ""
        return f"Traveled to {LOCATIONS_NAME[destination]}{fee_txt}."

    def rest(self, kind: Literal["short", "long"]) -> str:
        if kind not in {"short", "long"}:
            raise ValueError(f"invalid_rest_kind:{kind}")
        if kind == "short":
            self._advance_time(ROUNDS_PER_SHORT_REST)
            return f"Completed a 1-hour Short Rest at {LOCATIONS_NAME[self.state.location_id]}."
        if self.state.location_id not in FORTIFIED_REST_LOCATIONS:
            if self.state.rations_days > 0:
                self.state.rations_days -= 1
            self._advance_time(ROUNDS_PER_LONG_REST)
            return (
                f"Camped overnight at {LOCATIONS_NAME[self.state.location_id]} (Long Rest, 1 day rations consumed)."
            )
        self._advance_time(ROUNDS_PER_LONG_REST)
        return "Completed a safe, fortified Long Rest behind Norbury Castle's limestone curtain walls."

    # --- 1518 Norbury Castle & Sir Dennis Langre (Hub) ---------------------

    def brief_sir_dennis_1518(self) -> str:
        if self.state.location_id != "loc.bmsf.norbury_castle_1518":
            raise ValueError("must_be_at_norbury_castle_1518")
        self.state.dennis_briefed = True
        self._ensure_clock_active("clock.bm.1217.giant_farm_raids")
        cross_note = ""
        if is_factual_gate_satisfied(self.state.k1_factions, "fact.bm.1316.maracan_propaganda"):
            self.state.maracan_cross_arc_corroborated = True
            self._apply_delta_safe(
                "faction.bm.grand_kingdom",
                8,
                "evt.bmsf.1518_borders_corroboration",
                "Brought verified Jorvik border evidence of Lord Maracan's propaganda directly to Sir Dennis Langre.",
            )
            cross_note = (
                " Sir Dennis studies your prior Borders dossier on Jorvik's propaganda closely (+8 Grand Kingdom standing)."
            )
        return (
            "Sir Dennis Langre briefs you in Norbury Castle's war-room: five years after raising Vasa Province's "
            "northernmost keep, he welcomes Lord Maracan's Jorvik guides yet strongly suspects an ulterior agenda, "
            "while Westwall hill giants raid frontier farms and Muncaester smugglers bypass coastal excise."
            + cross_note
        )

    def audit_maracan_dispatches_1518(self) -> str:
        if self.state.location_id != "loc.bmsf.norbury_castle_1518":
            raise ValueError("must_be_at_norbury_castle_1518")
        if self.state.maracan_dispatches_audited:
            return "Lord Maracan's Jorvik dispatches have already been audited and sealed for Vasa Province."
        self.state.dennis_briefed = True
        self.state.maracan_dispatches_audited = True
        has_borders_proof = is_factual_gate_satisfied(self.state.k1_factions, "fact.bm.1316.maracan_propaganda")
        if has_borders_proof:
            self.state.maracan_cross_arc_corroborated = True
        self._verify_sf_fact(
            "fact.bmsf.1518_maracan_ulterior_agenda",
            "Cross-checked Jorvik frontier charts at Norbury Castle exposing Maracan's anti-Ranger propaganda and hidden tribute agenda.",
            witnessed=True,
        )
        self._apply_delta_safe(
            "faction.bm.grand_kingdom",
            12,
            "evt.bmsf.1518_maracan_audit.gk",
            "Exposed Lord Maracan's slanted Jorvik frontier briefings to Sir Dennis Langre.",
        )
        self._apply_delta_safe(
            "faction.bm.rangers",
            8,
            "evt.bmsf.1518_maracan_audit.rangers",
            "Cleared Blackoak Rangers of Jorvik's frontier slurs before Norbury Castle.",
        )
        self._apply_delta_safe(
            "faction.bm.jorvik",
            -12,
            "evt.bmsf.1518_maracan_audit.jorvik",
            "Sir Dennis Langre rejected Lord Maracan's slanted frontier charts.",
        )
        bonus_gp = 200 if has_borders_proof else 150
        self._claim_once("reward.bmsf.1518_maracan_audit", xp=16_000, gp=bonus_gp)
        self._advance_time(ROUNDS_PER_HOUR * 2)
        return (
            f"Audited Lord Maracan's Jorvik dispatches with Sir Dennis Langre, proving his anti-elf and anti-Ranger "
            f"ulterior agenda (+16,000 party XP, +{bonus_gp} gp Grand Kingdom stipend)."
        )

    def buy_norbury_supply(self, item_id: str) -> str:
        if self.state.location_id != "loc.bmsf.norbury_castle_1518":
            raise ValueError("must_be_at_norbury_castle_1518")
        price = self.supply_price(item_id)
        if self.state.party_gp < price:
            raise ValueError(f"insufficient_gp:need={price},have={self.state.party_gp}")
        self.state.party_gp -= price
        if item_id == "frontier_rations":
            self.state.rations_days += 4
            return f"Purchased Grand Kingdom Frontier Rations (+4 days) for {price} gp."
        self.state.supply_stock[item_id] = int(self.state.supply_stock.get(item_id, 0)) + 1
        label = SOUTHERN_FRONTIER_SUPPLY_CATALOG[item_id]["label"]
        return f"Purchased {label} from Norbury Castle's Quartermaster for {price} gp."

    def arm_tactical_prep(self, item_id: str) -> str:
        valid = {"fire_ward_oil", "silvered_moon_oil", "giant_bane_caltrops", "marsh_wader_stakes"}
        if item_id not in valid:
            raise ValueError(f"unknown_southern_frontier_prep:{item_id}")
        qty = int(self.state.supply_stock.get(item_id, 0))
        if qty <= 0:
            raise ValueError(f"supply_not_in_stock:{item_id}")
        if item_id == "fire_ward_oil":
            if self.state.fire_ward_armed:
                return "Norbury Fire-Ward Oil is already armed for your next battle."
            self.state.supply_stock[item_id] = qty - 1
            self.state.fire_ward_armed = True
            return "Coated cloaks with Norbury Fire-Ward Oil — Fire Resistance armed for your next battle."
        if item_id == "silvered_moon_oil":
            if self.state.silver_edge_armed:
                return "Silvered Moon-Oil Coating is already armed for your next battle."
            self.state.supply_stock[item_id] = qty - 1
            self.state.silver_edge_armed = True
            return "Applied Silvered Moon-Oil Coating — +1 weapon edge armed for your next battle."
        if item_id == "giant_bane_caltrops":
            if self.state.giant_bane_armed:
                return "Norbury Giant-Bane Kit is already armed for your next battle."
            self.state.supply_stock[item_id] = qty - 1
            self.state.giant_bane_armed = True
            return "Prepared Norbury Giant-Bane Kit — +1 AC & Poisoned-save advantage armed for your next battle."
        if self.state.bog_waders_armed:
            return "Shelleater Bog-Wader Stakes are already armed."
        self.state.supply_stock[item_id] = qty - 1
        self.state.bog_waders_armed = True
        return "Strapped on Shelleater Bog-Wader Stakes — safe footing armed against coastal kobold snares."

    def slice1_resolved_count(self) -> int:
        count = 0
        if self.state.maracan_dispatches_audited:
            count += 1
        if self.state.giants_1217_outcome != "unresolved":
            count += 1
        if self.state.smugglers_1306_outcome != "unresolved":
            count += 1
        return count

    def slice2_resolved_count(self) -> int:
        count = 0
        if self.state.chimera_1014_outcome != "unresolved":
            count += 1
        if self.state.shelleater_1609_outcome != "unresolved":
            count += 1
        if self.state.monolith_1709_outcome != "unresolved":
            count += 1
        return count

    def seal_slice1_charter_1518(self) -> str:
        if self.state.location_id != "loc.bmsf.norbury_castle_1518":
            raise ValueError("must_be_at_norbury_castle_1518")
        if self.slice1_resolved_count() < 2:
            raise ValueError("slice1_charter_requires_two_frontier_resolutions")
        if self.state.slice1_charter_sealed:
            return "Sir Dennis Langre has already stamped your Deep-Marsh Survey Charter."
        self.state.slice1_charter_sealed = True
        self.state.slice2_unlocked = True
        self.state.slice_id = "slice2"
        self._ensure_clock_active("clock.bm.1014.chimera_brood_flight")
        self._claim_once("reward.bmsf.slice1_charter", xp=20_000, gp=250)
        self._apply_delta_safe(
            "faction.bm.grand_kingdom",
            10,
            "evt.bmsf.slice1_charter.gk",
            "Secured Norbury Castle's southern frontier and earned the Deep-Marsh Survey Charter.",
        )
        return (
            "Sir Dennis Langre stamps your Deep-Marsh Survey Charter (+20,000 party XP, +250 gp), opening "
            "deep-marsh routes to Chimera Nesting Island, the Shelleater Kobold Coast, and the Tave Marshes Monolith!"
        )

    def debrief_southern_frontier_1518(self) -> str:
        if self.state.location_id != "loc.bmsf.norbury_castle_1518":
            raise ValueError("must_be_at_norbury_castle_1518")
        if not self.state.slice2_unlocked or self.slice2_resolved_count() < 2:
            raise ValueError("southern_frontier_debrief_requires_slice2_resolutions")
        if self.state.arc_debriefed:
            return "The Southern Frontier & Swamp Monolith Chronicle is already sealed at Norbury Castle."
        self.state.arc_debriefed = True
        self._claim_once("reward.bmsf.final_debrief", xp=14_000, gp=400)
        self._apply_delta_safe(
            "faction.bm.grand_kingdom",
            15,
            "evt.bmsf.final_debrief.gk",
            "Completed the full Southern Frontier & Swamp Monolith survey for Sir Dennis Langre.",
        )
        return (
            "Sir Dennis Langre seals the Southern Frontier & Swamp Monolith Chronicle for Vasa Province "
            "(+14,000 party XP, +400 gp). Every border threat and the fallen-mountain lunar monolith are logged."
        )

    # --- 1217 Westwall Hill Giant Steading ---------------------------------

    def scout_giant_steading_1217(self) -> str:
        if self.state.location_id != "loc.bmsf.hill_giant_steading_1217":
            raise ValueError("must_be_at_hill_giant_steading_1217")
        self.state.giants_1217_scouted = True
        self._ensure_clock_active("clock.bm.1217.giant_farm_raids")
        self._verify_sf_fact(
            "fact.bmsf.1217_giant_steading",
            "Scouted the timber steading of 8 hill giants raiding Jorvik and Norbury farms from the northern Westwall.",
            witnessed=True,
        )
        self._advance_time(ROUNDS_PER_HOUR)
        return (
            "From a juniper ridge you tally eight hill giants inside the split-log steading with stolen Norbury "
            "and Jorvik oxen; two massive sentries guard the gate with uprooted tree clubs (Prone) and boulders "
            "(Trash Lob Poisoned). You can stampede their livestock and collapse the foothill causeway, or assault the gate."
        )

    def stampede_giant_steading_1217(self) -> str:
        if self.state.location_id != "loc.bmsf.hill_giant_steading_1217":
            raise ValueError("must_be_at_hill_giant_steading_1217")
        if self.state.giants_1217_outcome != "unresolved":
            return f"The Westwall Hill Giant Steading is already resolved ({self.state.giants_1217_outcome})."
        self.state.giants_1217_scouted = True
        self.state.giants_1217_outcome = "herd_stampeded"
        self._verify_sf_fact(
            "fact.bmsf.1217_giant_steading",
            "Disrupted the 8-giant Westwall steading by stampeding their raided herds and collapsing the timber causeway.",
            witnessed=True,
        )
        self._resolve_clock_safe("clock.bm.1217.giant_farm_raids", "herd_stampeded")
        force = self.state.k3_travel.large_forces.get("force.bm.1217.hill_giant_steading")
        if force is not None:
            force.resolved = True
            force.outcome = "herd_stampeded"
        self._claim_once("reward.bmsf.1217_resolved", xp=22_000, gp=350)
        self._apply_delta_safe(
            "faction.bm.grand_kingdom",
            10,
            "evt.bmsf.1217_resolved.gk",
            "Stopped Westwall hill giant raids on Norbury and Jorvik farms.",
        )
        self._advance_time(ROUNDS_PER_HOUR * 2)
        return (
            "You spook the penned farm oxen through the steading palisade and drop timber deadfalls across the "
            "foothill gulch—driving the eight hill giants back into the high Westwall and rescuing a raided farm "
            "strongbox (+22,000 party XP, +350 gp)."
        )

    def record_giant_steading_victory_1217(self) -> str:
        self.state.giants_1217_scouted = True
        self.state.giants_1217_outcome = "giants_slain"
        self._verify_sf_fact(
            "fact.bmsf.1217_giant_steading",
            "Broke the Hill Giant gate vanguard at the northern Westwall steading, routing the remaining raiders.",
            witnessed=True,
        )
        self._resolve_clock_safe("clock.bm.1217.giant_farm_raids", "giants_slain")
        force = self.state.k3_travel.large_forces.get("force.bm.1217.hill_giant_steading")
        if force is not None:
            force.resolved = True
            force.outcome = "giants_slain"
        self._claim_once("reward.bmsf.1217_resolved", xp=22_000, gp=450)
        self._apply_delta_safe(
            "faction.bm.grand_kingdom",
            12,
            "evt.bmsf.1217_resolved.gk",
            "Felled the Westwall Hill Giant gate vanguard and broke the farm-raiding steading.",
        )
        return (
            "The twin Huge Hill Giant gate-guards crash to the shale and the remaining clan flees south up the "
            "Westwall crags! You recover stolen frontier coin and claim Norbury's giant bounty (+22,000 party XP, +450 gp)."
        )

    # --- 1306 Smuggler Fishing Isles ---------------------------------------

    def survey_smuggler_isles_1306(self) -> str:
        if self.state.location_id != "loc.bmsf.smuggler_isles_1306":
            raise ValueError("must_be_at_smuggler_isles_1306")
        self.state.smugglers_1306_surveyed = True
        self._verify_sf_fact(
            "fact.bmsf.1306_smuggler_channels",
            "Charted the five fishing islets southwest of Muncaester where smuggler clans evade Duke Caedwine's taxmen.",
            witnessed=True,
        )
        self._advance_time(ROUNDS_PER_HOUR)
        return (
            "You chart hooded beacon lanterns along the five granite islets southwest of Muncaester. Captain Halvar "
            "Reed's smuggler skiffs move untaxed cargo past Duke Caedwine's excise cutters—and hold detailed "
            "tide-soundings for the Shelleater kobold mudflats and Tave estuaries."
        )

    def broker_smuggler_charter_1306(self, stance: Literal["channel_truce", "excise_report"]) -> str:
        if self.state.location_id != "loc.bmsf.smuggler_isles_1306":
            raise ValueError("must_be_at_smuggler_isles_1306")
        if stance not in {"channel_truce", "excise_report"}:
            raise ValueError(f"invalid_smuggler_stance:{stance}")
        if self.state.smugglers_1306_outcome != "unresolved":
            return f"The Smuggler Fishing Isles are already resolved ({self.state.smugglers_1306_outcome})."
        self.state.smugglers_1306_surveyed = True
        self.state.smugglers_1306_outcome = stance
        self._verify_sf_fact(
            "fact.bmsf.1306_smuggler_channels",
            f"Resolved the five Muncaester smuggler islets via {stance}.",
            witnessed=True,
        )
        self._advance_time(ROUNDS_PER_HOUR * 2)
        if stance == "channel_truce":
            self.state.smuggler_tide_chart_owned = True
            self.state.supply_stock["silvered_moon_oil"] = int(self.state.supply_stock.get("silvered_moon_oil", 0)) + 1
            self._claim_once("reward.bmsf.1306_resolved", xp=22_000, gp=300)
            self._apply_delta_safe(
                "faction.bm.grand_kingdom",
                4,
                "evt.bmsf.1306_resolved.gk",
                "Secured safe coastal intelligence from the Grey Sea fishing clans without burning harbor trade.",
            )
            return (
                "You strike a quiet Channel Truce with Captain Halvar Reed: the fishing clans gift their coastal "
                "Tide Chart (waiving future Southern Frontier boat charter fees!), 1 Silvered Moon-Oil Coating, "
                "and 300 gp in trade coin (+22,000 party XP)."
            )
        self._claim_once("reward.bmsf.1306_resolved", xp=22_000, gp=350)
        self._apply_delta_safe(
            "faction.bm.ostrobards",
            12,
            "evt.bmsf.1306_resolved.ostrobards",
            "Delivered smuggler excise ledgers from the five southwestern islets to Duke Caedwine's Muncaester taxmen.",
        )
        self._apply_delta_safe(
            "faction.bm.grand_kingdom",
            8,
            "evt.bmsf.1306_resolved.gk",
            "Halted untaxed Jorvik contraband flowing through the Muncaester fishing islets.",
        )
        return (
            "You copy the covert shipping manifests and deliver them to Duke Caedwine's Muncaester excise cutters "
            "and Norbury Castle (+12 Ostrobard standing, +8 Grand Kingdom standing, +22,000 party XP, +350 gp)."
        )

    def record_smuggler_raid_victory_1306(self) -> str:
        self.state.smugglers_1306_surveyed = True
        self.state.smugglers_1306_outcome = "cove_raided"
        self.state.smuggler_tide_chart_owned = True
        self._verify_sf_fact(
            "fact.bmsf.1306_smuggler_channels",
            "Raided the hidden contraband cove on the five fishing islets and captured the smuggler tide-charts.",
            witnessed=True,
        )
        self._claim_once("reward.bmsf.1306_resolved", xp=22_000, gp=400)
        self._apply_delta_safe(
            "faction.bm.ostrobards",
            10,
            "evt.bmsf.1306_resolved.ostrobards",
            "Broke the Muncaester smuggler cove raiders on the five southwestern fishing islets.",
        )
        self._apply_delta_safe(
            "faction.bm.grand_kingdom",
            8,
            "evt.bmsf.1306_resolved.gk",
            "Cleared smuggler privateers operating between Muncaester and the southern marshes.",
        )
        return (
            "Captain Halvar Reed's privateers surrender the sea-cave dock! You seize the smuggler Tide Chart "
            "(waiving future boat charter fees) and a 400 gp contraband chest (+22,000 party XP)."
        )

    # --- 1014 Chimera Nesting Island (Slice 2) -----------------------------

    def observe_chimera_island_1014(self) -> str:
        if self.state.location_id != "loc.bmsf.chimera_island_1014":
            raise ValueError("must_be_at_chimera_island_1014")
        self.state.chimera_1014_observed = True
        self._ensure_clock_active("clock.bm.1014.chimera_brood_flight")
        self._verify_sf_fact(
            "fact.bmsf.1014_chimera_rookery",
            "Observed the Black Marshes chimera nesting island, charting aerial Fire Breath cones and windward smoke approaches.",
            witnessed=True,
        )
        self._advance_time(ROUNDS_PER_HOUR)
        return (
            "Through black-water reeds you watch winged chimerae wheeling above scorched cliff ledges—their goat horns "
            "knock prey Prone before lion jaws and 15-ft cones of dragon flame strike. Norbury Fire-Ward Oil will blunt "
            "their flames, or windward peat-smoke can mask a silent salvage of the surveyor hoard."
        )

    def smoke_salvage_chimera_1014(self) -> str:
        if self.state.location_id != "loc.bmsf.chimera_island_1014":
            raise ValueError("must_be_at_chimera_island_1014")
        if self.state.chimera_1014_outcome != "unresolved":
            return f"Chimera Nesting Island is already resolved ({self.state.chimera_1014_outcome})."
        self.state.chimera_1014_observed = True
        self.state.chimera_1014_outcome = "smoke_salvaged"
        self._verify_sf_fact(
            "fact.bmsf.1014_chimera_rookery",
            "Used windward peat-smoke to slip beneath the roosting chimera herd and rescue the lost surveyor cache.",
            witnessed=True,
        )
        self._resolve_clock_safe("clock.bm.1014.chimera_brood_flight", "smoke_salvaged")
        force = self.state.k3_travel.large_forces.get("force.bm.1014.chimera_herd")
        if force is not None:
            force.resolved = True
            force.outcome = "smoke_salvaged"
        self._claim_once("reward.bmsf.1014_resolved", xp=38_000, gp=500)
        self._apply_delta_safe(
            "faction.bm.grand_kingdom",
            10,
            "evt.bmsf.1014_resolved.gk",
            "Charted the Chimera Nesting Island airspace and recovered lost Grand Kingdom survey caches.",
        )
        self._advance_time(ROUNDS_PER_HOUR * 2)
        return (
            "Dense peat-smoke drifts upwind over the basalt ledges, dulling the chimerae's scent long enough to haul "
            "clear a lost Grand Kingdom surveyor chest and sealed marsh bearings (+38,000 party XP, +500 gp)."
        )

    def record_chimera_victory_1014(self) -> str:
        self.state.chimera_1014_observed = True
        self.state.chimera_1014_outcome = "chimerae_slain"
        self._verify_sf_fact(
            "fact.bmsf.1014_chimera_rookery",
            "Slew the dominant nesting chimera pair atop the Black Marshes crag, scattering the wider rookery.",
            witnessed=True,
        )
        self._resolve_clock_safe("clock.bm.1014.chimera_brood_flight", "chimerae_slain")
        force = self.state.k3_travel.large_forces.get("force.bm.1014.chimera_herd")
        if force is not None:
            force.resolved = True
            force.outcome = "chimerae_slain"
        self._claim_once("reward.bmsf.1014_resolved", xp=38_000, gp=600)
        self._apply_delta_safe(
            "faction.bm.grand_kingdom",
            12,
            "evt.bmsf.1014_resolved.gk",
            "Broke the dominant chimera pair nesting in the Black Marshes.",
        )
        return (
            "Both winged Chimerae crash onto the scorched limestone terrace, sending the remaining brood shrieking "
            "north toward Smoking Bay! You recover the lost surveyor bullion (+38,000 party XP, +600 gp)."
        )

    # --- 1609 Shelleater Kobold Clans (Slice 2) ----------------------------

    def scout_shelleater_clans_1609(self) -> str:
        if self.state.location_id != "loc.bmsf.shelleater_clans_1609":
            raise ValueError("must_be_at_shelleater_clans_1609")
        self.state.shelleater_1609_scouted = True
        self._verify_sf_fact(
            "fact.bmsf.1609_shelleater_feud",
            "Mapped the six feuding Shelleater kobold clans (325 strong) along the coast-swamp strip and their snare-rigged causeways.",
            witnessed=True,
        )
        self._advance_time(ROUNDS_PER_HOUR)
        return (
            "Six rival banners—Oysterfang, Razorclam, Saltback, Barnacle-Crest, Driftbone, and Muckshell—skirmish "
            "over tidal oyster beds. Three hundred twenty-five kobolds will unite instantly against open invasion, "
            "but Chief Skrak of Clan Oysterfang will parley if approached without drawing blades."
        )

    def arbitrate_shelleater_clans_1609(self) -> str:
        if self.state.location_id != "loc.bmsf.shelleater_clans_1609":
            raise ValueError("must_be_at_shelleater_clans_1609")
        if self.state.shelleater_1609_outcome != "unresolved":
            return f"The Shelleater Kobold Clans are already resolved ({self.state.shelleater_1609_outcome})."
        self.state.shelleater_1609_scouted = True
        self.state.shelleater_1609_outcome = "clans_arbitrated"
        self._verify_sf_fact(
            "fact.bmsf.1609_shelleater_feud",
            "Exploited six-clan Shelleater rivalry to negotiate safe causeway passage into the Tave Marshes without sparking a tribal war.",
            witnessed=True,
        )
        force = self.state.k3_travel.large_forces.get("force.bm.1609.shelleater_clans")
        if force is not None:
            force.resolved = True
            force.outcome = "clans_arbitrated"
        self._claim_once("reward.bmsf.1609_resolved", xp=34_000, gp=300)
        self._apply_delta_safe(
            "faction.bm.rangers",
            8,
            "evt.bmsf.1609_resolved.rangers",
            "Negotiated peaceful coastal transit past the six feuding Shelleater kobold clans.",
        )
        self._advance_time(ROUNDS_PER_HOUR * 2)
        return (
            "You arbitrate a tide-trap boundary between Clan Oysterfang and Clan Razorclam in exchange for dry "
            "causeway guides to the Tave Marshes bar and a basket of coastal ambergris & pearls (+34,000 party XP, +300 gp)."
        )

    def record_shelleater_victory_1609(self) -> str:
        self.state.shelleater_1609_scouted = True
        self.state.shelleater_1609_outcome = "ambush_broken"
        self._verify_sf_fact(
            "fact.bmsf.1609_shelleater_feud",
            "Fought through the unified Shelleater ambush vanguard across the snare-rigged coastal causeways.",
            witnessed=True,
        )
        force = self.state.k3_travel.large_forces.get("force.bm.1609.shelleater_clans")
        if force is not None:
            force.resolved = True
            force.outcome = "ambush_broken"
        self._claim_once("reward.bmsf.1609_resolved", xp=34_000, gp=300)
        self._apply_delta_safe(
            "faction.bm.grand_kingdom",
            8,
            "evt.bmsf.1609_resolved.gk",
            "Broke the Shelleater kobold ambush blocking the coastal approach to the Tave Marshes.",
        )
        return (
            "You shatter Chief Skrak's ambush line before the other five clans can close the mudflats, seizing "
            "salvaged coastal ambergris and forcing a clean corridor into the Tave Marshes (+34,000 party XP, +300 gp)."
        )

    # --- 1709 Full-Moon Weretiger Monolith (Slice 2 + 28-Day Lunar Calendar)

    def examine_monolith_stone_1709(self) -> str:
        if self.state.location_id != "loc.bmsf.weretiger_monolith_1709":
            raise ValueError("must_be_at_weretiger_monolith_1709")
        self.state.monolith_1709_stone_studied = True
        self.state.monolith_1709_mountain_link_verified = True
        visited_1309 = is_factual_gate_satisfied(
            self.state.k1_factions, "fact.bmdm.1309_mountain_viz_and_ward"
        )
        self._verify_sf_fact(
            "fact.bmsf.1709_mountain_stone_link",
            (
                "Directly matched the Tave Marshes black monolith to the exact volcanic star-stone seen on The Mountain That Fell."
                if visited_1309
                else "Assayed the glossy black meteoric grain of the Tave Marshes monolith, proving it shares the exact stone composition of The Mountain That Fell."
            ),
            witnessed=True,
        )
        self._claim_once("reward.bmsf.1709_stone_study", xp=8_000, gp=0)
        self._advance_time(ROUNDS_PER_HOUR)
        link_txt = (
            "Having climbed The Mountain That Fell out in Smoking Bay, you recognize the obsidian-flecked basalt "
            "instantly: this monolith was sheared from the exact same fallen-mountain stone!"
            if visited_1309
            else "Chipping a sliver of silt-free basalt reveals the unmistakable glassy mineral grain of The Mountain "
            "That Fell out in Smoking Bay—the same star-fallen stone."
        )
        lunar = self.lunar()
        moon_txt = (
            " The Full Moon shines overhead right now—weretiger shapes are emerging from the bogs!"
            if lunar.is_full_moon
            else f" Current phase: {lunar.phase_label} ({lunar.illumination_pct}%, {lunar.days_until_full_moon}d until Full Moon)."
        )
        return f"{link_txt} (+8,000 party XP).{moon_txt}"

    def wait_for_full_moon_1709(self) -> str:
        if self.state.location_id != "loc.bmsf.weretiger_monolith_1709":
            raise ValueError("must_be_at_weretiger_monolith_1709")
        lunar_before = self.lunar()
        if lunar_before.is_full_moon:
            return (
                f"The Full Moon ({lunar_before.illumination_pct}%) already illuminates the Tave Marshes monolith tonight!"
            )
        delta = rounds_to_advance_to_full_moon(
            self.state.elapsed_rounds,
            offset_days=self.state.lunar_offset_days,
        )
        days = max(1, lunar_before.days_until_full_moon)
        if self.state.rations_days > 0:
            self.state.rations_days = max(0, self.state.rations_days - min(days, self.state.rations_days))
        self._advance_time(delta)
        lunar_after = self.lunar()
        return (
            f"Camped in the Tave estuaries for {days} day(s) until {lunar_after.phase_label} "
            f"({lunar_after.illumination_pct}%, Day {lunar_after.campaign_day}). Silver light floods the rocky "
            "outcropping as striped figures slip out of every bog channel toward the black monolith!"
        )

    def watch_full_moon_rites_1709(self) -> str:
        if self.state.location_id != "loc.bmsf.weretiger_monolith_1709":
            raise ValueError("must_be_at_weretiger_monolith_1709")
        lunar = self.lunar()
        if not lunar.is_full_moon:
            raise ValueError("monolith_rites_require_full_moon")
        cycle_key = full_moon_cycle_key(
            "1709_monolith",
            self.state.elapsed_rounds,
            offset_days=self.state.lunar_offset_days,
        )
        if cycle_key and cycle_key not in self.state.monolith_1709_full_moon_cycles_witnessed:
            self.state.monolith_1709_full_moon_cycles_witnessed.append(cycle_key)
        self.state.monolith_1709_rites_watched = True
        self._verify_sf_fact(
            "fact.bmsf.1709_all_races_weretigers",
            "Watched the Full-Moon rites at the Tave monolith and discovered weretigers of every race: elves, humans, halflings, dwarves, orcs, goblins, and kobolds.",
            witnessed=True,
        )
        self._claim_once("reward.bmsf.1709_watch_rites", xp=8_000, gp=0)
        self._advance_time(ROUNDS_PER_HOUR)
        return (
            "From willow cover you watch the silent Full-Moon rites unfold around the black monolith. As moonlight "
            "shifts across their shifting silhouettes, an astonishing truth emerges: ALL races stand among the "
            "weretigers—elves, humans, halflings, dwarves, and even orcs, goblins, and kobolds (+8,000 party XP)!"
        )

    def parley_monolith_accord_1709(self) -> str:
        if self.state.location_id != "loc.bmsf.weretiger_monolith_1709":
            raise ValueError("must_be_at_weretiger_monolith_1709")
        lunar = self.lunar()
        if not lunar.is_full_moon:
            raise ValueError("monolith_accord_requires_full_moon")
        if not self.state.monolith_1709_rites_watched:
            raise ValueError("must_watch_full_moon_rites_first")
        if self.state.monolith_1709_outcome != "unresolved":
            return f"The Tave Marshes Monolith is already resolved ({self.state.monolith_1709_outcome})."
        self.state.monolith_1709_outcome = "monolith_accord"
        self.state.monolith_1709_stone_studied = True
        self.state.monolith_1709_mountain_link_verified = True
        self._verify_sf_fact(
            "fact.bmsf.1709_mountain_stone_link",
            "Confirmed through the Weretiger Rite-Keepers that the monolith is a star-fallen shard of The Mountain That Fell.",
            witnessed=True,
        )
        self._claim_once("reward.bmsf.1709_stone_study", xp=8_000, gp=0)
        if self._claim_once("reward.bmsf.1709_resolved", xp=18_000, gp=0):
            self.state.viz_ledger, _ = grant_viz(
                self.state.viz_ledger,
                amount=3,
                form="iridescent_rock",
                source_id="1709_monolith_accord",
            )
        self._apply_delta_safe(
            "faction.bm.viz_club",
            10,
            "evt.bmsf.1709_resolved.viz_club",
            "Documented the fallen-mountain stone link at the Tave monolith and recovered Lunar-Resonant Stone Viz peacefully.",
        )
        self._apply_delta_safe(
            "faction.bm.rangers",
            8,
            "evt.bmsf.1709_resolved.rangers",
            "Brokered a peaceful Full-Moon accord with the mixed-race Tave Marshes weretigers.",
        )
        self._advance_time(ROUNDS_PER_HOUR)
        return (
            "You step into the moonlight empty-handed. The mixed-race Weretiger Rite-Keepers confirm the monolith "
            "broke from the fallen mountain in Smoking Bay, swear peace along Tave estuary crossings, and gift "
            "+3 Lunar-Resonant Stone Viz into your shared Viz Ledger (+18,000 party XP)!"
        )

    def record_weretiger_victory_1709(self) -> str:
        self.state.monolith_1709_rites_watched = True
        self.state.monolith_1709_stone_studied = True
        self.state.monolith_1709_mountain_link_verified = True
        self.state.monolith_1709_outcome = "weretigers_defeated"
        self._verify_sf_fact(
            "fact.bmsf.1709_mountain_stone_link",
            "Confirmed the Tave Marshes black monolith shares the stone of The Mountain That Fell.",
            witnessed=True,
        )
        self._verify_sf_fact(
            "fact.bmsf.1709_all_races_weretigers",
            "Witnessed all Blackmarsh races among the Full-Moon weretigers atop the Tave monolith.",
            witnessed=True,
        )
        self._claim_once("reward.bmsf.1709_stone_study", xp=8_000, gp=0)
        self._claim_once("reward.bmsf.1709_watch_rites", xp=8_000, gp=0)
        if self._claim_once("reward.bmsf.1709_resolved", xp=18_000, gp=0):
            self.state.viz_ledger, _ = grant_viz(
                self.state.viz_ledger,
                amount=3,
                form="iridescent_rock",
                source_id="1709_monolith_combat",
            )
        self._apply_delta_safe(
            "faction.bm.grand_kingdom",
            10,
            "evt.bmsf.1709_resolved.gk",
            "Drove the Full-Moon Weretiger Rite-Keepers off the Tave Marshes monolith and secured stone samples.",
        )
        return (
            "The Rite-Elder and twin hybrid Weretigers break back into the moonlit reeds! At the monolith's base "
            "you pry free +3 Lunar-Resonant Stone Viz matching The Mountain That Fell (+18,000 party XP)."
        )

    def site_ledger(self) -> dict[str, str]:
        return {
            "1518_norbury_castle": (
                "debriefed"
                if self.state.arc_debriefed
                else (
                    "charter_sealed"
                    if self.state.slice1_charter_sealed
                    else (
                        "maracan_audited"
                        if self.state.maracan_dispatches_audited
                        else ("briefed" if self.state.dennis_briefed else "unresolved")
                    )
                )
            ),
            "1217_hill_giant_steading": self.state.giants_1217_outcome,
            "1306_smuggler_isles": self.state.smugglers_1306_outcome,
            "1014_chimera_island": self.state.chimera_1014_outcome,
            "1609_shelleater_clans": self.state.shelleater_1609_outcome,
            "1709_weretiger_monolith": self.state.monolith_1709_outcome,
        }
