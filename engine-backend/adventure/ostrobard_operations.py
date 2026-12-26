"""Deterministic operations & state machine for Blackmarsh — Ostrobard Heartland & Dragonbane (L5–10).

Covers all 7 Ostrobard Heartland & Dragonbane hexes from Robert S. Conley's *Blackmarsh*
(CC BY 4.0, ``Blackmarsh_Ver_11.rtf.txt``) across two slices delivered together:
- Slice 1 — River & Heartland Defense (L5–L7, 40,000 party XP budget):
  ``1305`` Muncaester & Duke Caedwine, ``1002`` Wedmor Cattle Settlement (Lord Octa),
  ``1103`` Centaur Cattle Rustlers, ``1503`` Hippogriffs at Egbert's Farm.
- Slice 2 — Camden Iron, Ethanfeld & Dragonbone Peaks (L7–L10, 80,000 party XP budget):
  ``1302`` Camden Iron Mines (Lord Varxis), ``1506`` Ethanfeld & Dragonbane Company
  (Lord Ingwold), ``1706`` Rocs & the Dead Young Dragon.

Epistemic & design locks:
- ``rumor.bm.05`` (Duke's wild banquets): TRUE.
- ``rumor.bm.15`` (Hippogriff attacks on Ostrobards): TRUE.
- ``rumor.bm.20`` (Duke's grand tourney): FALSE (strictly cannot be verified true; refutable at 1305).
- Zero downscaling of unmodified SRD 5.2 Centaur Trooper (p. 269), Hippogriff (p. 295),
  Griffon (p. 292), and Roc (CR 11, p. 317).
- Large forces (16 Centaurs, 9 Hippogriffs, 20 Dragonbane men, 4 Rocs) use bounded
  tactical encounters, peaceful parley/lure routes, or Ethanfeld ridge-flare distraction.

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
    initialize_travel_ledger,
    resolve_clock,
)

NatInt = Annotated[int, Field(strict=True, ge=0)]
StrictInt = Annotated[int, Field(strict=True)]
StrictBool = Annotated[bool, Field(strict=True)]
StrictStr = Annotated[str, Field(strict=True)]


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


# ---------------------------------------------------------------------------
# Canonical Locations, Hex Map, Rumors, Clocks & Travel Legs
# ---------------------------------------------------------------------------

LOCATIONS_HEX: dict[str, str] = {
    "loc.bmo.muncaester_1305": "1305",
    "loc.bmo.wedmor_1002": "1002",
    "loc.bmo.centaur_range_1103": "1103",
    "loc.bmo.egberts_farm_1503": "1503",
    "loc.bmo.camden_1302": "1302",
    "loc.bmo.ethanfeld_1506": "1506",
    "loc.bmo.roc_kill_1706": "1706",
}

LOCATIONS_NAME: dict[str, str] = {
    "loc.bmo.muncaester_1305": "Muncaester Island Keep",
    "loc.bmo.wedmor_1002": "Wedmor Cattle-Town",
    "loc.bmo.centaur_range_1103": "Upland Cattle Range",
    "loc.bmo.egberts_farm_1503": "Egbert's Farm",
    "loc.bmo.camden_1302": "Camden Iron Mines",
    "loc.bmo.ethanfeld_1506": "Ethanfeld Outfitter Docks",
    "loc.bmo.roc_kill_1706": "Dragonbone Foothills",
}

SLICE1_LOCATIONS: frozenset[str] = frozenset(
    {
        "loc.bmo.muncaester_1305",
        "loc.bmo.wedmor_1002",
        "loc.bmo.centaur_range_1103",
        "loc.bmo.egberts_farm_1503",
    }
)
SLICE2_LOCATIONS: frozenset[str] = frozenset(
    {
        "loc.bmo.camden_1302",
        "loc.bmo.ethanfeld_1506",
        "loc.bmo.roc_kill_1706",
    }
)
FORTIFIED_REST_LOCATIONS: frozenset[str] = frozenset(
    {
        "loc.bmo.muncaester_1305",
        "loc.bmo.wedmor_1002",
        "loc.bmo.camden_1302",
        "loc.bmo.ethanfeld_1506",
    }
)

OSTROBARD_FACTIONS: dict[str, FactionDefinition] = {
    fid: BLACKMARSH_FACTIONS[fid]
    for fid in (
        "faction.bm.ostrobards",
        "faction.bm.rangers",
        "faction.bm.greywood_court",
        "faction.bm.raven",
    )
}

OSTROBARD_KNOWLEDGE: dict[str, KnowledgeDeclaration] = {
    k.id: k
    for k in (
        KnowledgeDeclaration(
            id="rumor.bm.05",
            source_anchor="Blackmarsh Rumor 5 (RTF L131, T); 1305 Muncaester (L306)",
            canonical_truth="true",
            summary="The Duke of the Ostrobards is noted for his wild parties and demands tales from newcomers.",
            related_factions=("faction.bm.ostrobards",),
        ),
        KnowledgeDeclaration(
            id="rumor.bm.15",
            source_anchor="Blackmarsh Rumor 15 (RTF L141, T); 1503 Egbert's Farm (L326)",
            canonical_truth="true",
            summary="The Ostrobards are having trouble with attacks by hippogriffs.",
            related_factions=("faction.bm.ostrobards", "faction.bm.rangers"),
        ),
        KnowledgeDeclaration(
            id="rumor.bm.20",
            source_anchor="Blackmarsh Rumor 20 (RTF L146, F)",
            canonical_truth="false",
            summary="False rumor claiming the Duke of the Ostrobards is going to hold Blackmarsh's first grand tourney.",
            related_factions=("faction.bm.ostrobards",),
        ),
        KnowledgeDeclaration(
            id="fact.bmo.1103_centaur_rustlers",
            source_anchor="1103 Centaur Cattle Rustlers (RTF L282–283)",
            canonical_truth="true",
            summary="Sixteen centaurs are running down a Wedmor cattle herd east of the settlement.",
            related_factions=("faction.bm.ostrobards",),
        ),
        KnowledgeDeclaration(
            id="fact.bmo.1302_camden_iron_pressure",
            source_anchor="1302 Camden Iron Mines (RTF L298–301)",
            canonical_truth="true",
            summary="Lord Varxis's western iron shafts face raiders and highland griffons with stretched patrols.",
            related_factions=("faction.bm.ostrobards",),
        ),
        KnowledgeDeclaration(
            id="fact.bmo.1706_dragon_carcass",
            source_anchor="1706 Rocs & Dead Young Dragon (RTF L347–348); 1309 (L312); 2105 (L369)",
            canonical_truth="true",
            summary="Four rocs from the Mountain That Fell feast on Scytheback's missing young red dragon 300 yards west of a charred fifth roc.",
            related_factions=("faction.bm.ostrobards", "faction.bm.rangers"),
        ),
    )
}

OSTROBARD_K3_CLOCKS: dict[str, AwayClockSpec] = {
    "clock.bm.1103.centaur_rustlers": AwayClockSpec(
        clock_id="clock.bm.1103.centaur_rustlers",
        label="Centaur Cattle Rustling Drive",
        source_anchor="1103 (RTF L282–283): two herders galloping back to Wedmor for help",
        trigger_mode="hook_triggered",
        deadline_rounds=ROUNDS_PER_DAY * 3,
        stage_thresholds_rounds=(ROUNDS_PER_DAY, ROUNDS_PER_DAY * 2),
        stage_ids=("stage.1103.herd_scattered", "stage.1103.herd_driven_north"),
    ),
    "clock.bm.1503.hippogriff_flock": AwayClockSpec(
        clock_id="clock.bm.1503.hippogriff_flock",
        label="Hippogriff Flock at Egbert's Farm",
        source_anchor="1503 (RTF L326–327): nine hippogriffs devouring pigs and chickens",
        trigger_mode="hook_triggered",
        deadline_rounds=ROUNDS_PER_DAY * 2,
        stage_thresholds_rounds=(ROUNDS_PER_DAY,),
        stage_ids=("stage.1503.pens_broken",),
    ),
    "clock.bm.1706.roc_feast": AwayClockSpec(
        clock_id="clock.bm.1706.roc_feast",
        label="Rocs Feasting on Fallen Young Dragon",
        source_anchor="1706 (RTF L347–348): four rocs feasting on sub-adult red dragon carcass",
        trigger_mode="hook_triggered",
        deadline_rounds=ROUNDS_PER_DAY * 5,
        stage_thresholds_rounds=(ROUNDS_PER_DAY * 2, ROUNDS_PER_DAY * 4),
        stage_ids=("stage.1706.rocs_gorged", "stage.1706.carcass_stripped"),
    ),
}

# Authored river & overland travel network: (origin, destination) -> (rounds, charter_gp, hexes)
TRAVEL_MATRIX: dict[tuple[str, str], tuple[int, int, int]] = {
    # Slice 1 — Muncaester river confluence hub
    ("loc.bmo.muncaester_1305", "loc.bmo.wedmor_1002"): (ROUNDS_PER_HOUR * 5, 5, 4),
    ("loc.bmo.wedmor_1002", "loc.bmo.muncaester_1305"): (ROUNDS_PER_HOUR * 4, 0, 4),
    ("loc.bmo.wedmor_1002", "loc.bmo.centaur_range_1103"): (ROUNDS_PER_HOUR * 2, 0, 2),
    ("loc.bmo.centaur_range_1103", "loc.bmo.wedmor_1002"): (ROUNDS_PER_HOUR * 2, 0, 2),
    ("loc.bmo.muncaester_1305", "loc.bmo.centaur_range_1103"): (ROUNDS_PER_HOUR * 4, 0, 3),
    ("loc.bmo.centaur_range_1103", "loc.bmo.muncaester_1305"): (ROUNDS_PER_HOUR * 4, 0, 3),
    ("loc.bmo.muncaester_1305", "loc.bmo.egberts_farm_1503"): (ROUNDS_PER_HOUR * 4, 5, 3),
    ("loc.bmo.egberts_farm_1503", "loc.bmo.muncaester_1305"): (ROUNDS_PER_HOUR * 4, 0, 3),
    ("loc.bmo.centaur_range_1103", "loc.bmo.egberts_farm_1503"): (ROUNDS_PER_HOUR * 5, 0, 4),
    ("loc.bmo.egberts_farm_1503", "loc.bmo.centaur_range_1103"): (ROUNDS_PER_HOUR * 5, 0, 4),
    # Slice 2 — Camden Iron, Ethanfeld & Dragonbone Peaks
    ("loc.bmo.muncaester_1305", "loc.bmo.camden_1302"): (ROUNDS_PER_HOUR * 4, 0, 3),
    ("loc.bmo.camden_1302", "loc.bmo.muncaester_1305"): (ROUNDS_PER_HOUR * 4, 0, 3),
    ("loc.bmo.wedmor_1002", "loc.bmo.camden_1302"): (ROUNDS_PER_HOUR * 4, 0, 3),
    ("loc.bmo.camden_1302", "loc.bmo.wedmor_1002"): (ROUNDS_PER_HOUR * 4, 0, 3),
    ("loc.bmo.egberts_farm_1503", "loc.bmo.camden_1302"): (ROUNDS_PER_HOUR * 3, 0, 2),
    ("loc.bmo.camden_1302", "loc.bmo.egberts_farm_1503"): (ROUNDS_PER_HOUR * 3, 0, 2),
    ("loc.bmo.muncaester_1305", "loc.bmo.ethanfeld_1506"): (ROUNDS_PER_HOUR * 3, 5, 2),
    ("loc.bmo.ethanfeld_1506", "loc.bmo.muncaester_1305"): (ROUNDS_PER_HOUR * 3, 0, 2),
    ("loc.bmo.egberts_farm_1503", "loc.bmo.ethanfeld_1506"): (ROUNDS_PER_HOUR * 4, 0, 3),
    ("loc.bmo.ethanfeld_1506", "loc.bmo.egberts_farm_1503"): (ROUNDS_PER_HOUR * 4, 0, 3),
    ("loc.bmo.camden_1302", "loc.bmo.ethanfeld_1506"): (ROUNDS_PER_HOUR * 5, 0, 4),
    ("loc.bmo.ethanfeld_1506", "loc.bmo.camden_1302"): (ROUNDS_PER_HOUR * 5, 0, 4),
    ("loc.bmo.ethanfeld_1506", "loc.bmo.roc_kill_1706"): (ROUNDS_PER_HOUR * 4, 0, 2),
    ("loc.bmo.roc_kill_1706", "loc.bmo.ethanfeld_1506"): (ROUNDS_PER_HOUR * 4, 0, 2),
}

OSTROBARD_LEGS: dict[str, TravelLegSpec] = {
    f"leg.bmo.{LOCATIONS_HEX[o]}_to_{LOCATIONS_HEX[d]}": TravelLegSpec(
        leg_id=f"leg.bmo.{LOCATIONS_HEX[o]}_to_{LOCATIONS_HEX[d]}",
        origin=o,
        destination=d,
        mode="coastal_charter" if gp > 0 else "overland_wilderness",
        hexes=hexes,
        duration_rounds=rounds,
        charter_cost_gp=gp,
        rations_per_day=1,
        interrupt_chance_pct=0,
    )
    for (o, d), (rounds, gp, hexes) in TRAVEL_MATRIX.items()
}


class OstrobardSupplySpec(_Strict):
    item_id: StrictStr
    name: StrictStr
    base_gp: NatInt
    summary: StrictStr
    site_only: StrictStr | None = None


OSTROBARD_SUPPLY_CATALOG: dict[str, OstrobardSupplySpec] = {
    s.item_id: s
    for s in (
        OstrobardSupplySpec(
            item_id="rednut_lure_basket",
            name="Rednut River-Lure Basket",
            base_gp=15,
            summary="Fresh autumn rednuts that draw hippogriffs safely away from Egbert's pens.",
            site_only="loc.bmo.muncaester_1305",
        ),
        OstrobardSupplySpec(
            item_id="pyrocantha_salve",
            name="Pyrocantha Armor Salve (+1 AC)",
            base_gp=40,
            summary="Rubbed onto armor for +1 AC across one battle.",
            site_only="loc.bmo.muncaester_1305",
        ),
        OstrobardSupplySpec(
            item_id="salted_rations_pack",
            name="Wedmor Salted Beef Pack (+4 Rations)",
            base_gp=10,
            summary="Four days of salted Rednut cattle rations from Wedmor's autumn roundup.",
        ),
        OstrobardSupplySpec(
            item_id="dragonbane_signal_flares",
            name="Dragonbane Ridge Signal Flares",
            base_gp=50,
            summary="Ethanfeld iron-phosphor flares coordinating Lord Ingwold's ridge volley in the Dragonbone Foothills.",
            site_only="loc.bmo.ethanfeld_1506",
        ),
        OstrobardSupplySpec(
            item_id="feather_fall_token",
            name="Ethanfeld Feather-Fall Charm",
            base_gp=75,
            summary="Single-battle safety charm mitigating falling damage from a roc's talons.",
            site_only="loc.bmo.ethanfeld_1506",
        ),
    )
}


# ---------------------------------------------------------------------------
# Durable State Model (Strict extra='forbid')
# ---------------------------------------------------------------------------


class OstrobardState(_Strict):
    schema_version: Literal[13] = 13
    slice_unlocked: Literal[1, 2] = 1
    location_id: StrictStr = "loc.bmo.muncaester_1305"
    visited_locations: list[StrictStr] = Field(default_factory=lambda: ["loc.bmo.muncaester_1305"])
    elapsed_rounds: NatInt = 0
    party_gp: NatInt = 500
    party_xp: NatInt = 0
    party_size: NatInt = 4

    # 1305 Muncaester & Duke Caedwine
    banquet_attended: StrictBool = False
    banquet_tale_style: StrictStr | None = None
    muncaester_ledger_presented: StrictBool = False
    tourney_rumor_refuted: StrictBool = False
    duke_debrief_filed: StrictBool = False

    # 1002 Wedmor & 1103 Centaur Rustlers
    wedmor_herders_heard: StrictBool = False
    wedmor_roundup_aided: StrictBool = False
    centaurs_1103_outcome: Literal[
        "unresolved", "parley_grazing_accord", "cattle_scattered", "vanguard_defeated"
    ] = "unresolved"
    wedmor_herd_settled: StrictBool = False

    # 1503 Hippogriffs at Egbert's Farm
    egbert_surveyed: StrictBool = False
    egbert_1503_outcome: Literal[
        "unresolved", "lured_with_rednuts", "flock_defeated"
    ] = "unresolved"

    # 1302 Camden Iron Mines
    camden_briefed: StrictBool = False
    camden_1302_outcome: Literal[
        "unresolved", "patrol_accord", "mines_cleared_combat"
    ] = "unresolved"
    camden_cold_iron_forged: StrictBool = False

    # 1506 Ethanfeld & Dragonbane Company
    ethanfeld_briefed: StrictBool = False
    dragonbane_volley_enlisted: StrictBool = False

    # 1706 Rocs & Dead Young Dragon
    charred_roc_recon_done: StrictBool = False
    roc_distraction_active: StrictBool = False
    roc_1706_outcome: Literal[
        "unresolved", "stealth_salvage", "lone_roc_slain", "unprepared_clash_won"
    ] = "unresolved"
    dragon_trophies_claimed: StrictBool = False

    # Supplies, buffs & idempotency
    supply_stock: dict[StrictStr, NatInt] = Field(default_factory=dict)
    pyrocantha_armed: StrictBool = False
    feather_charm_armed: StrictBool = False
    claimed_rewards: list[StrictStr] = Field(default_factory=list)

    # Local K1 & K3 ledgers (synchronized cleanly into Campaign State9)
    k1: FactionLedgerState = Field(default_factory=FactionLedgerState)
    k3: TravelLedgerState = Field(default_factory=TravelLedgerState)


def _fresh_state(slice_unlocked: Literal[1, 2] = 1) -> OstrobardState:
    k1 = initialize_faction_ledger(
        OSTROBARD_FACTIONS,
        OSTROBARD_KNOWLEDGE,
        initially_known_factions={"faction.bm.ostrobards", "faction.bm.rangers"},
    )
    hear_rumor(
        k1,
        knowledge_id="rumor.bm.05",
        declarations=OSTROBARD_KNOWLEDGE,
        heard_from="Castle Blackmarsh docks",
        current_round=0,
    )
    hear_rumor(
        k1,
        knowledge_id="rumor.bm.15",
        declarations=OSTROBARD_KNOWLEDGE,
        heard_from="Muncaester river bargemen",
        current_round=0,
    )
    hear_rumor(
        k1,
        knowledge_id="rumor.bm.20",
        declarations=OSTROBARD_KNOWLEDGE,
        heard_from="Castle Blackmarsh tavern gossip",
        current_round=0,
    )
    k3 = initialize_travel_ledger(
        clocks=OSTROBARD_K3_CLOCKS,
        initial_rations_days=6,
        initial_water_days=6,
    )
    return OstrobardState(slice_unlocked=slice_unlocked, k1=k1, k3=k3)


class OstrobardSession:
    """Deterministic gameplay controller for Ostrobard Heartland & Dragonbane (L5–10)."""

    def __init__(
        self,
        state: OstrobardState | None = None,
        *,
        slice_unlocked: Literal[1, 2] = 1,
    ) -> None:
        self.state = state if state is not None else _fresh_state(slice_unlocked=slice_unlocked)

    @classmethod
    def from_payload(cls, payload: dict[str, Any]) -> OstrobardSession:
        return cls(state=OstrobardState.model_validate(payload))

    def export_schema13_payload(self) -> dict[str, Any]:
        return self.state.model_dump(mode="json")

    # ------------------------------------------------------------------
    # Internal Reward / Standing / Time Helpers
    # ------------------------------------------------------------------

    def _claim_once(self, reward_id: str, *, xp: int = 0, gp: int = 0) -> bool:
        if reward_id in self.state.claimed_rewards:
            return False
        self.state.claimed_rewards.append(reward_id)
        if xp > 0:
            self.state.party_xp += xp
        if gp > 0:
            self.state.party_gp += gp
        return True

    def _advance_time(self, rounds: int) -> list[str]:
        if rounds <= 0:
            return []
        self.state.elapsed_rounds += rounds
        transitions, _ = advance_clocks_and_signals(
            self.state.k3,
            delta_rounds=rounds,
            new_current_round=self.state.elapsed_rounds,
            clock_specs=OSTROBARD_K3_CLOCKS,
        )
        return transitions

    def _add_standing(self, faction_id: str, delta: int, event_id: str, reason: str) -> None:
        if event_id in self.state.k1.applied_events:
            return
        apply_standing_delta(
            self.state.k1,
            faction_id=faction_id,
            delta=delta,
            event_id=event_id,
            current_round=self.state.elapsed_rounds,
            reason=reason,
            factions=OSTROBARD_FACTIONS,
        )

    def _require_location(self, loc_id: str) -> None:
        if self.state.location_id != loc_id:
            raise ValueError(f"wrong_location:need={loc_id},at={self.state.location_id}")

    def supply_price_gp(self, item_id: str) -> int:
        spec = OSTROBARD_SUPPLY_CATALOG[item_id]
        return adjusted_service_cost_gp(self.state.k1, "faction.bm.ostrobards", spec.base_gp)

    def available_destinations(self) -> list[tuple[str, int, int]]:
        out: list[tuple[str, int, int]] = []
        allowed = SLICE1_LOCATIONS | (SLICE2_LOCATIONS if self.state.slice_unlocked >= 2 else set())
        for (orig, dest), (rounds, gp, _hexes) in TRAVEL_MATRIX.items():
            if orig == self.state.location_id and dest in allowed:
                out.append((dest, rounds, gp))
        return out

    # ------------------------------------------------------------------
    # Travel, Rest & Slice Unlock
    # ------------------------------------------------------------------

    def unlock_slice2(self) -> str:
        if self.state.slice_unlocked >= 2:
            return "Camden iron-hill routes and the Ethanfeld Dragonbone trail are already charted."
        self.state.slice_unlocked = 2
        return (
            "Charted the upriver roads to Camden Iron Mines, Ethanfeld and the Dragonbane "
            "Company, and the Dragonbone Foothills."
        )

    def travel_to(self, destination: str) -> str:
        if destination not in LOCATIONS_HEX:
            raise ValueError(f"unknown_ostrobard_destination:{destination}")
        if destination in SLICE2_LOCATIONS and self.state.slice_unlocked < 2:
            raise ValueError("ostrobard_slice2_locked")
        key = (self.state.location_id, destination)
        if key not in TRAVEL_MATRIX:
            raise ValueError(f"no_direct_ostrobard_route:{self.state.location_id}->{destination}")
        rounds, gp, _hexes = TRAVEL_MATRIX[key]
        if self.state.party_gp < gp:
            raise ValueError(f"insufficient_charter_gp:need={gp},have={self.state.party_gp}")
        self.state.party_gp -= gp
        self.state.location_id = destination
        if destination not in self.state.visited_locations:
            self.state.visited_locations.append(destination)
        transitions = self._advance_time(rounds)
        hrs = max(1, rounds // ROUNDS_PER_HOUR)
        fee_note = f" ({gp} gp river charter)" if gp > 0 else ""
        clock_note = self._format_clock_note(transitions)
        return f"Traveled to {LOCATIONS_NAME.get(destination, destination)} in {hrs} hr{fee_note}.{clock_note}"

    def _format_clock_note(self, transitions: list[str]) -> str:
        if not transitions:
            return ""
        parts: list[str] = []
        for entry in transitions:
            cid, _, status = entry.partition(":")
            spec = OSTROBARD_K3_CLOCKS.get(cid)
            label = spec.label if spec is not None else cid
            parts.append(f"{label} ({status})" if status else label)
        return f" Events updated: {', '.join(parts)}."

    def short_rest(self) -> str:
        transitions = self._advance_time(ROUNDS_PER_SHORT_REST)
        note = "Completed a 1-hour Short Rest."
        note += self._format_clock_note(transitions)
        return note

    def long_rest(self) -> str:
        fortified = self.state.location_id in FORTIFIED_REST_LOCATIONS
        if not fortified:
            if self.state.k3.supplies.rations_days > 0:
                self.state.k3.supplies.rations_days -= 1
        transitions = self._advance_time(ROUNDS_PER_LONG_REST)
        place = "behind Ostrobard settlement walls" if fortified else "at a watched upland camp"
        note = f"Completed an 8-hour Long Rest {place}."
        note += self._format_clock_note(transitions)
        return note

    # ------------------------------------------------------------------
    # Supplies & Tactical Prep
    # ------------------------------------------------------------------

    def buy_supply(self, item_id: str) -> str:
        if item_id not in OSTROBARD_SUPPLY_CATALOG:
            raise ValueError(f"unknown_ostrobard_supply:{item_id}")
        spec = OSTROBARD_SUPPLY_CATALOG[item_id]
        if spec.site_only is not None and self.state.location_id != spec.site_only:
            raise ValueError(f"supply_unavailable_here:{item_id}")
        cost = self.supply_price_gp(item_id)
        if self.state.party_gp < cost:
            raise ValueError(f"insufficient_gp:need={cost},have={self.state.party_gp}")
        self.state.party_gp -= cost
        if item_id == "salted_rations_pack":
            self.state.k3.supplies.rations_days += 4
            return f"Bought {spec.name} for {cost} gp (rations: {self.state.k3.supplies.rations_days} days)."
        self.state.supply_stock[item_id] = self.state.supply_stock.get(item_id, 0) + 1
        return f"Bought {spec.name} for {cost} gp (stock: {self.state.supply_stock[item_id]})."

    def arm_pyrocantha_salve(self) -> str:
        if self.state.pyrocantha_armed:
            return "Pyrocantha Armor Salve (+1 AC) is already rubbed onto the party's armor for the next battle."
        if self.state.supply_stock.get("pyrocantha_salve", 0) <= 0:
            raise ValueError("no_pyrocantha_salve_in_stock")
        self.state.supply_stock["pyrocantha_salve"] -= 1
        self.state.pyrocantha_armed = True
        return "Applied Pyrocantha Armor Salve: +1 AC across the next battle."

    def arm_feather_charm(self) -> str:
        if self.state.feather_charm_armed:
            return "Ethanfeld Feather-Fall Charm is already readied for the next battle."
        if self.state.supply_stock.get("feather_fall_token", 0) <= 0:
            raise ValueError("no_feather_fall_token_in_stock")
        self.state.supply_stock["feather_fall_token"] -= 1
        self.state.feather_charm_armed = True
        return "Readied Ethanfeld Feather-Fall Charm: prevents Roc Swoop drop damage during the next battle."

    # ------------------------------------------------------------------
    # Hex 1305: Muncaester & Duke Caedwine
    # ------------------------------------------------------------------

    def attend_duke_banquet(
        self,
        *,
        tale_style: Literal["heroic", "measured", "muncaester_ledger"] = "heroic",
        has_0702_ledger: bool = False,
    ) -> str:
        self._require_location("loc.bmo.muncaester_1305")
        if tale_style == "muncaester_ledger" and not has_0702_ledger:
            raise ValueError("missing_0702_muncaester_ledger")
        verify_knowledge(
            self.state.k1,
            knowledge_id="rumor.bm.05",
            declarations=OSTROBARD_KNOWLEDGE,
            evidence_note="Attended Duke Caedwine's boisterous island banquet at Muncaester (1305).",
            current_round=self.state.elapsed_rounds,
            witnessed=True,
        )
        self._advance_time(ROUNDS_PER_HOUR * 2)
        notes: list[str] = []
        if not self.state.banquet_attended:
            self.state.banquet_attended = True
            self.state.banquet_tale_style = tale_style
            self._claim_once("reward.bmo.1305.banquet", xp=4_000, gp=150)
            self._add_standing(
                "faction.bm.ostrobards",
                12 if tale_style != "measured" else 8,
                "evt.bmo.1305.banquet",
                "Entertained Duke Caedwine's autumn banquet hall at Muncaester",
            )
            notes.append(
                "Duke Caedwine roars with approval at your tales, settles a purse of 150 gp on the table, "
                "and confirms Rumor 5 (wild Ostrobard feasts) firsthand (+4,000 party XP)."
            )
        else:
            notes.append("Duke Caedwine welcomes you back to the high table with roast venison and autumn ale.")
        if tale_style == "muncaester_ledger" and not self.state.muncaester_ledger_presented:
            self.state.muncaester_ledger_presented = True
            self._claim_once("reward.bmo.1305.0702_ledger", xp=3_000, gp=250)
            self._add_standing(
                "faction.bm.ostrobards",
                10,
                "evt.bmo.1305.0702_ledger",
                "Delivered the recovered 0702 Muncaester caravan ledger to Duke Caedwine",
            )
            notes.append(
                "Presenting the recovered Muncaester caravan manifest lets Muncaester compensate the slain merchants' "
                "kin (+250 gp, +3,000 party XP, +10 Ostrobard standing)."
            )
        return " ".join(notes)

    def inquire_grand_tourney(self) -> str:
        self._require_location("loc.bmo.muncaester_1305")
        refute_rumor(
            self.state.k1,
            knowledge_id="rumor.bm.20",
            declarations=OSTROBARD_KNOWLEDGE,
            evidence_note="Duke Caedwine and his steward confirmed no grand tourney is planned in Muncaester.",
            current_round=self.state.elapsed_rounds,
        )
        first = not self.state.tourney_rumor_refuted
        self.state.tourney_rumor_refuted = True
        if first:
            self._claim_once("reward.bmo.1305.refute_r20", xp=2_000, gp=0)
            return (
                "Duke Caedwine laughs off the grand-tourney talk—Rumor 20 is refuted as Castle Blackmarsh "
                "tavern gossip (+2,000 party XP)."
            )
        return "Rumor 20 is already refuted: Muncaester holds wild feasts, not a grand tourney."

    def file_duke_debrief(self) -> str:
        self._require_location("loc.bmo.muncaester_1305")
        resolved_count = sum(
            [
                self.state.centaurs_1103_outcome != "unresolved",
                self.state.egbert_1503_outcome != "unresolved",
                self.state.camden_1302_outcome != "unresolved",
                self.state.roc_1706_outcome != "unresolved",
            ]
        )
        if resolved_count < 2:
            raise ValueError("need_at_least_two_ostrobard_crises_resolved")
        if self.state.duke_debrief_filed:
            return "Duke Caedwine has already entered your Ostrobard Heartland service into Muncaester's rolls."
        self.state.duke_debrief_filed = True
        bonus_xp = 8_000 if resolved_count >= 4 else 4_000
        bonus_gp = 600 if resolved_count >= 4 else 300
        self._claim_once("reward.bmo.1305.duke_debrief", xp=bonus_xp, gp=bonus_gp)
        self._add_standing(
            "faction.bm.ostrobards",
            20 if resolved_count >= 4 else 10,
            "evt.bmo.1305.duke_debrief",
            "Filed complete Ostrobard Heartland & Dragonbane witness report with Duke Caedwine",
        )
        self._add_standing(
            "faction.bm.rangers",
            10,
            "evt.bmo.1305.rangers_note",
            "Shared Ostrobard frontier & Dragonbone foothills intelligence with Blackmarsh Rangers",
        )
        return (
            f"Duke Caedwine seals your Heartland warrant ({resolved_count}/4 major crises settled): "
            f"+{bonus_gp} gp and +{bonus_xp:,} party XP."
        )

    # ------------------------------------------------------------------
    # Hex 1002: Wedmor & Hex 1103: Centaur Cattle Rustlers
    # ------------------------------------------------------------------

    def hear_wedmor_herders(self) -> str:
        self._require_location("loc.bmo.wedmor_1002")
        verify_knowledge(
            self.state.k1,
            knowledge_id="fact.bmo.1103_centaur_rustlers",
            declarations=OSTROBARD_KNOWLEDGE,
            evidence_note="Two breathless Wedmor herders rode in from hex 1103 reporting sixteen centaur rustlers.",
            current_round=self.state.elapsed_rounds,
        )
        if self.state.k3.clocks["clock.bm.1103.centaur_rustlers"].status == "dormant":
            activate_clock(self.state.k3, "clock.bm.1103.centaur_rustlers", current_round=self.state.elapsed_rounds)
        first = not self.state.wedmor_herders_heard
        self.state.wedmor_herders_heard = True
        if first:
            self._claim_once("reward.bmo.1002.herders", xp=2_000, gp=0)
            return (
                "Two lathered riders gallop through Wedmor's gate: sixteen centaurs are driving the autumn herd "
                "east on the upland cattle range. Lord Octa begs swift aid (+2,000 party XP)."
            )
        return "Lord Octa's riders have already pointed out the centaur trail toward the upland cattle range."

    def aid_wedmor_roundup(self) -> str:
        self._require_location("loc.bmo.wedmor_1002")
        if self.state.wedmor_roundup_aided:
            return "You already helped Lord Octa's stockmen finish the autumn salting and barge loading."
        self.state.wedmor_roundup_aided = True
        self._advance_time(ROUNDS_PER_HOUR * 3)
        self.state.k3.supplies.rations_days += 4
        self._claim_once("reward.bmo.1002.roundup", xp=4_000, gp=120)
        self._add_standing(
            "faction.bm.ostrobards",
            8,
            "evt.bmo.1002.roundup",
            "Aided Wedmor's autumn cattle roundup and river-barge salting",
        )
        return (
            "You steady the stockyard pens and guard the Rednut salting barges. Lord Octa pays 120 gp, "
            "loads +4 days of salted beef rations, and awards +4,000 party XP."
        )

    def resolve_centaurs_1103(
        self,
        *,
        mode: Literal["parley_grazing_accord", "cattle_scattered", "vanguard_defeated"],
    ) -> str:
        self._require_location("loc.bmo.centaur_range_1103")
        verify_knowledge(
            self.state.k1,
            knowledge_id="fact.bmo.1103_centaur_rustlers",
            declarations=OSTROBARD_KNOWLEDGE,
            evidence_note="Directly confronted the sixteen-strong centaur band on the 1103 uplands.",
            current_round=self.state.elapsed_rounds,
            witnessed=True,
        )
        if self.state.centaurs_1103_outcome != "unresolved":
            return f"The upland cattle range is already resolved ({self.state.centaurs_1103_outcome.replace('_', ' ')})."
        self.state.centaurs_1103_outcome = mode
        clk = self.state.k3.clocks["clock.bm.1103.centaur_rustlers"]
        if clk.status in {"dormant", "active"}:
            resolve_clock(self.state.k3, "clock.bm.1103.centaur_rustlers", outcome=mode)
        self._claim_once("reward.bmo.1103.centaurs", xp=14_000, gp=200)
        if mode == "parley_grazing_accord":
            self._add_standing("faction.bm.ostrobards", 12, "evt.bmo.1103.resolved", "Brokered upland grazing truce with 1103 centaurs")
            self._add_standing("faction.bm.rangers", 10, "evt.bmo.1103.rangers_peace", "Prevented bloodshed between Ostrobard herders and Fey centaurs")
            return (
                "Speaking plainly with the centaur outrider captain, you broker an autumn grazing "
                "accord separating upland range from Wedmor's cattle drive. The herd returns intact (+200 gp, +14,000 party XP)."
            )
        if mode == "cattle_scattered":
            self._add_standing("faction.bm.ostrobards", 10, "evt.bmo.1103.resolved", "Outflanked 1103 centaurs and drove Wedmor's cattle home")
            return (
                "Using the ridge wind to turn the lead bulls, you peel Wedmor's herd away from the centaur "
                "outriders without a pitched slaughter (+200 gp, +14,000 party XP)."
            )
        self._add_standing("faction.bm.ostrobards", 12, "evt.bmo.1103.resolved", "Broke the 1103 centaur rustler vanguard in tactical combat")
        return (
            "With their outrider captain and front lancers broken in the grass, the remaining centaurs wheel "
            "north and yield Wedmor's cattle herd (+200 gp, +14,000 party XP)."
        )

    def settle_wedmor_herd(self) -> str:
        self._require_location("loc.bmo.wedmor_1002")
        if self.state.centaurs_1103_outcome == "unresolved":
            raise ValueError("centaurs_1103_not_resolved")
        if self.state.wedmor_herd_settled:
            return "Lord Octa has already settled the Wedmor cattle recovery bounty."
        self.state.wedmor_herd_settled = True
        self._claim_once("reward.bmo.1002.herd_bounty", xp=4_000, gp=250)
        return (
            f"Lord Octa tallies the returned herd ({self.state.centaurs_1103_outcome.replace('_', ' ')}) "
            "and pays Wedmor's recovery bounty (+250 gp, +4,000 party XP)."
        )

    # ------------------------------------------------------------------
    # Hex 1503: Hippogriffs at Egbert's Farm
    # ------------------------------------------------------------------

    def survey_egberts_farm(self) -> str:
        self._require_location("loc.bmo.egberts_farm_1503")
        verify_knowledge(
            self.state.k1,
            knowledge_id="rumor.bm.15",
            declarations=OSTROBARD_KNOWLEDGE,
            evidence_note="Witnessed nine hippogriffs raiding Egbert's pigsty and chicken yard at hex 1503.",
            current_round=self.state.elapsed_rounds,
            witnessed=True,
        )
        if self.state.k3.clocks["clock.bm.1503.hippogriff_flock"].status == "dormant":
            activate_clock(self.state.k3, "clock.bm.1503.hippogriff_flock", current_round=self.state.elapsed_rounds)
        self.state.egbert_surveyed = True
        return (
            "Nine hippogriffs tear through Egbert's muddy pens two miles off the Rednut River—Rumor 15 is "
            "verified true. You can lure them riverward with autumn rednuts or drive the vanguard off in steel."
        )

    def resolve_egberts_farm_1503(
        self,
        *,
        mode: Literal["lured_with_rednuts", "flock_defeated"],
    ) -> str:
        self._require_location("loc.bmo.egberts_farm_1503")
        verify_knowledge(
            self.state.k1,
            knowledge_id="rumor.bm.15",
            declarations=OSTROBARD_KNOWLEDGE,
            evidence_note="Resolved the nine-hippogriff raid on Egbert's farm (1503).",
            current_round=self.state.elapsed_rounds,
            witnessed=True,
        )
        if self.state.egbert_1503_outcome != "unresolved":
            return f"Egbert's farm is already safe ({self.state.egbert_1503_outcome})."
        if mode == "lured_with_rednuts":
            if self.state.supply_stock.get("rednut_lure_basket", 0) <= 0:
                raise ValueError("requires_rednut_lure_basket")
            self.state.supply_stock["rednut_lure_basket"] -= 1
        self.state.egbert_1503_outcome = mode
        clk = self.state.k3.clocks["clock.bm.1503.hippogriff_flock"]
        if clk.status in {"dormant", "active"}:
            resolve_clock(self.state.k3, "clock.bm.1503.hippogriff_flock", outcome=mode)
        self._claim_once("reward.bmo.1503.egbert", xp=10_000, gp=180)
        self._add_standing("faction.bm.ostrobards", 12, "evt.bmo.1503.resolved", "Saved Egbert's farm (1503) from the hippogriff flock")
        if mode == "lured_with_rednuts":
            return (
                "Scattering crushed autumn rednuts down the lane toward the Rednut River draws all nine "
                "hippogriffs aloft and away from the surviving livestock. Egbert presses his saved silver "
                "into your hands (+180 gp, +10,000 party XP)."
            )
        return (
            "With four diving hippogriffs driven down in the mud, the remaining five wheel shrieking back "
            "toward the White Mountains. Egbert and the watching villagers cheer (+180 gp, +10,000 party XP)."
        )

    # ------------------------------------------------------------------
    # Hex 1302: Camden Iron Mines (Lord Varxis)
    # ------------------------------------------------------------------

    def brief_camden_mines(self) -> str:
        self._require_location("loc.bmo.camden_1302")
        verify_knowledge(
            self.state.k1,
            knowledge_id="fact.bmo.1302_camden_iron_pressure",
            declarations=OSTROBARD_KNOWLEDGE,
            evidence_note="Lord Varxis briefed the party on western iron-shaft raiders and highland griffons (1302).",
            current_round=self.state.elapsed_rounds,
        )
        self.state.camden_briefed = True
        return (
            "Lord Varxis traces four exposed western iron shafts on his slate map: highland griffons and "
            "hill raiders hit the ore carts whenever his patrols thin out."
        )

    def resolve_camden_mines_1302(
        self,
        *,
        mode: Literal["patrol_accord", "mines_cleared_combat"],
    ) -> str:
        self._require_location("loc.bmo.camden_1302")
        verify_knowledge(
            self.state.k1,
            knowledge_id="fact.bmo.1302_camden_iron_pressure",
            declarations=OSTROBARD_KNOWLEDGE,
            evidence_note="Secured Camden's western iron mines (1302).",
            current_round=self.state.elapsed_rounds,
            witnessed=True,
        )
        if self.state.camden_1302_outcome != "unresolved":
            return f"Camden's western mines are already secure ({self.state.camden_1302_outcome})."
        self.state.camden_1302_outcome = mode
        self._claim_once("reward.bmo.1302.camden", xp=26_000, gp=450)
        self._add_standing("faction.bm.ostrobards", 15, "evt.bmo.1302.resolved", "Secured Lord Varxis's western iron mines at Camden")
        if mode == "patrol_accord":
            return (
                "Coordinating rotating Wedmor stock-riders and Ethanfeld river watchmen closes every gap "
                "around the western shafts. Lord Varxis pays 450 gp and opens his smelter (+26,000 party XP)."
            )
        return (
            "Breaking the Ironhills raiders and nesting highland griffons at the western adit clears "
            "Camden's ore road. Lord Varxis pays 450 gp and opens his smelter (+26,000 party XP)."
        )

    def forge_camden_cold_iron(self) -> str:
        self._require_location("loc.bmo.camden_1302")
        if self.state.camden_1302_outcome == "unresolved":
            raise ValueError("secure_camden_mines_first")
        if self.state.camden_cold_iron_forged:
            return "Lord Varxis's smiths have already forged your Dragonbane cold-iron bolts and weighted harpoons."
        self.state.camden_cold_iron_forged = True
        self._claim_once("reward.bmo.1302.cold_iron", xp=4_000, gp=0)
        return (
            "Camden's smelters hammer fresh hill iron into weighted anti-flyer bolts and cold-iron javelins "
            "(+1 attack & +1d6 opening volley preparation against foothills rocs; +4,000 party XP)."
        )

    # ------------------------------------------------------------------
    # Hex 1506: Ethanfeld & Dragonbane Company (Lord Ingwold)
    # ------------------------------------------------------------------

    def consult_dragonbane_company(self) -> str:
        self._require_location("loc.bmo.ethanfeld_1506")
        if self.state.k3.clocks["clock.bm.1706.roc_feast"].status == "dormant":
            activate_clock(self.state.k3, "clock.bm.1706.roc_feast", current_round=self.state.elapsed_rounds)
        first = not self.state.ethanfeld_briefed
        self.state.ethanfeld_briefed = True
        if first:
            self._claim_once("reward.bmo.1506.briefing", xp=6_000, gp=0)
            return (
                "Lord Ingwold spreads Dragonbone Peaks charts across the outfitter table: four colossal rocs "
                "feast on a dead young red dragon in the Dragonbone foothills, with a fifth roc charred black 300 yards east "
                "(+6,000 party XP)."
            )
        return "Lord Ingwold's twenty-man Dragonbane Company stands ready to support your approach to the Dragonbone foothills."

    def enlist_dragonbane_volley(self) -> str:
        self._require_location("loc.bmo.ethanfeld_1506")
        if not self.state.ethanfeld_briefed:
            self.consult_dragonbane_company()
        if self.state.dragonbane_volley_enlisted:
            return "Lord Ingwold's Dragonbane scouts are already staged on the eastern ridge above the foothills basin."
        self.state.dragonbane_volley_enlisted = True
        self._claim_once("reward.bmo.1506.volley", xp=6_000, gp=0)
        self._add_standing("faction.bm.ostrobards", 10, "evt.bmo.1506.volley", "Coordinated Dragonbane Company ridge-volley plan with Lord Ingwold")
        return (
            "Lord Ingwold assigns his twenty Dragonbane scouts to high eastern scree above the foothills basin: "
            "on your flare mark they will drive three feeding rocs aloft so only one guards the dragon carcass (+6,000 party XP)."
        )

    # ------------------------------------------------------------------
    # Hex 1706: Rocs & Dead Young Dragon
    # ------------------------------------------------------------------

    def recon_charred_roc_1706(self) -> str:
        self._require_location("loc.bmo.roc_kill_1706")
        verify_knowledge(
            self.state.k1,
            knowledge_id="fact.bmo.1706_dragon_carcass",
            declarations=OSTROBARD_KNOWLEDGE,
            evidence_note="Inspected the charred fifth roc 300 yards east of four rocs devouring Scytheback's missing young red dragon (1706).",
            current_round=self.state.elapsed_rounds,
            witnessed=True,
        )
        if self.state.charred_roc_recon_done:
            return "You already surveyed the charred fifth roc 300 yards east and confirmed the fallen red dragon's lineage."
        self.state.charred_roc_recon_done = True
        self._claim_once("reward.bmo.1706.recon", xp=12_000, gp=300)
        return (
            "From the safe eastern ridge 300 yards off, you examine the scorched fifth roc and recover "
            "dragonfire-blackened plumes worth 300 gp, proving the fallen wyrm is one of Scytheback's missing "
            "sub-adults from the Dragonbone Caverns (+12,000 party XP)."
        )

    def trigger_ridge_flare_1706(self) -> str:
        self._require_location("loc.bmo.roc_kill_1706")
        if self.state.roc_distraction_active:
            return "The Dragonbane ridge-volley has already driven three feeding rocs aloft—only one lone roc remains."
        has_flares = self.state.supply_stock.get("dragonbane_signal_flares", 0) > 0
        if not (self.state.dragonbane_volley_enlisted or has_flares):
            raise ValueError("requires_dragonbane_volley_or_signal_flares")
        if has_flares:
            self.state.supply_stock["dragonbane_signal_flares"] -= 1
        self.state.roc_distraction_active = True
        return (
            "A scarlet iron-phosphor flare arcs over the basin. Lord Ingwold's Dragonbane scouts loose whistling "
            "volleys from the eastern scree, scattering three gorging rocs skyward while one lone Roc "
            "snarls over the dragon carcass!"
        )

    def resolve_roc_kill_1706(
        self,
        *,
        mode: Literal["stealth_salvage", "lone_roc_slain", "unprepared_clash_won"],
    ) -> str:
        self._require_location("loc.bmo.roc_kill_1706")
        verify_knowledge(
            self.state.k1,
            knowledge_id="fact.bmo.1706_dragon_carcass",
            declarations=OSTROBARD_KNOWLEDGE,
            evidence_note="Resolved the 1706 roc basin and secured red dragonfire trophies.",
            current_round=self.state.elapsed_rounds,
            witnessed=True,
        )
        if self.state.roc_1706_outcome != "unresolved":
            return f"The foothills roc basin is already resolved ({self.state.roc_1706_outcome.replace('_', ' ')})."
        if mode == "stealth_salvage" and not (self.state.roc_distraction_active or self.state.charred_roc_recon_done):
            raise ValueError("requires_recon_or_distraction_for_stealth_salvage")
        self.state.roc_1706_outcome = mode
        self.state.dragon_trophies_claimed = True
        clk = self.state.k3.clocks["clock.bm.1706.roc_feast"]
        if clk.status in {"dormant", "active"}:
            resolve_clock(self.state.k3, "clock.bm.1706.roc_feast", outcome=mode)
        self._claim_once("reward.bmo.1706.climax", xp=26_000, gp=900)
        self._add_standing("faction.bm.ostrobards", 20, "evt.bmo.1706.resolved", "Secured the 1706 Dragonbone foothills roc basin")
        self._add_standing("faction.bm.rangers", 15, "evt.bmo.1706.rangers_intel", "Confirmed Mountain That Fell rocs and Scytheback's missing young (2105)")
        if mode == "stealth_salvage":
            return (
                "Slipping across the basin while the rocs wheel after the ridge flares, you harvest intact "
                "crimson dragon scales and talons before withdrawing clean (+900 gp, +26,000 party XP)."
            )
        return (
            "The colossal Roc crashes into the foothill scree and the remaining flyers abandon the valley for "
            "the Mountain That Fell. You claim crimson dragon scales and massive roc talons (+900 gp, +26,000 party XP)."
        )

    def site_status_summary(self) -> dict[str, str]:
        return {
            "1305_muncaester": "debriefed" if self.state.duke_debrief_filed else ("banquet_attended" if self.state.banquet_attended else "open"),
            "1002_wedmor": "settled" if self.state.wedmor_herd_settled else ("roundup_aided" if self.state.wedmor_roundup_aided else "open"),
            "1103_centaurs": self.state.centaurs_1103_outcome,
            "1503_egberts_farm": self.state.egbert_1503_outcome,
            "1302_camden_mines": "cold_iron_forged" if self.state.camden_cold_iron_forged else self.state.camden_1302_outcome,
            "1506_ethanfeld": "volley_ready" if self.state.dragonbane_volley_enlisted else ("briefed" if self.state.ethanfeld_briefed else "open"),
            "1706_roc_basin": self.state.roc_1706_outcome,
        }
