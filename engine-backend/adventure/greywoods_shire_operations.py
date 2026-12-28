"""Deterministic operations & state machine for Blackmarsh — Greywoods, Stardell Falls & the Halfling Shire (L5–9).

Covers all 6 locales from Robert S. Conley's *Blackmarsh* (CC BY 4.0,
``Blackmarsh_Ver_11.rtf.txt``) across two slices delivered together:
- Slice 1 — The Halfling Shire & Retired Rangers (L5→L7, 66,000 party XP budget):
  ``0610`` Greenton & Sack Market (Ealdorman Paddock Ryburn, Sheriff Barris Ironoak & 20
  constables, stuffed woolsack merchant hamlet), ``0409`` Strangeholms (Mayor Holbein
  Redleaf the commissioned painter, tied to ``0309`` Ruined Wizard's Keep with Oozes &
  wryly dismissing Rumor 01), ``0608`` Ashdown (Councilor Neera Dane & retired Rangers
  operating under High Captain Sinerian at ``0407`` Blackoak Castle).
- Slice 2 — Greywoods, Stardell Falls & the Rednut Bend (L7→L9, 100,000 party XP budget;
  166,000 total):
  ``0804`` Stardell Falls (King Nilal & Lady Aerindel, 40-ft Viz waterfall, twin shimmering
  grey-stone towers connected by a bridge, rock-carved Temple of Silvanus behind the falls,
  Grey Ash-seed Viz, refutes Rumor 04), ``0605`` Planar Fire Breach (48 elves vs 12 flame
  demons / Fire Elementals + Salamander, **closes Rumor 03** TRUE), ``0302`` Rednut River
  Snake Dens (honeycombed giant snake burrows & floating autumn rednuts attracting griffons).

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
    "loc.bmgw.greenton_sack_0610": "0610",
    "loc.bmgw.strangeholms_0409": "0409",
    "loc.bmgw.ashdown_0608": "0608",
    "loc.bmgw.stardell_falls_0804": "0804",
    "loc.bmgw.planar_fire_breach_0605": "0605",
    "loc.bmgw.rednut_snake_dens_0302": "0302",
}

LOCATIONS_NAME: dict[str, str] = {
    "loc.bmgw.greenton_sack_0610": "Greenton & Sack Market",
    "loc.bmgw.strangeholms_0409": "Strangeholms & Mayor Holbein's Studio",
    "loc.bmgw.ashdown_0608": "Ashdown & the Retired Rangers",
    "loc.bmgw.stardell_falls_0804": "Stardell Falls & the Twin Towers",
    "loc.bmgw.planar_fire_breach_0605": "Greywoods Planar Fire Breach",
    "loc.bmgw.rednut_snake_dens_0302": "Rednut River Snake Dens",
}

SLICE1_LOCATIONS: frozenset[str] = frozenset(
    {
        "loc.bmgw.greenton_sack_0610",
        "loc.bmgw.strangeholms_0409",
        "loc.bmgw.ashdown_0608",
    }
)
SLICE2_LOCATIONS: frozenset[str] = frozenset(
    {
        "loc.bmgw.stardell_falls_0804",
        "loc.bmgw.planar_fire_breach_0605",
        "loc.bmgw.rednut_snake_dens_0302",
    }
)
FORTIFIED_REST_LOCATIONS: frozenset[str] = frozenset(
    {
        "loc.bmgw.greenton_sack_0610",
        "loc.bmgw.ashdown_0608",
        "loc.bmgw.stardell_falls_0804",
    }
)

NEWCOMBE_SHIRE_FACTION = FactionDefinition(
    id="faction.bm.newcombe_shire",
    name="Newcombe Halfling Shire (Greenton & Strangeholms)",
    source_anchor="0610 Greenton & Sack (RTF L198–201); 0409 Strangeholms (L180–185)",
    headquarters_hex="0610",
    leader_name="Ealdorman Paddock Ryburn & Mayor Holbein Redleaf",
    initial_reputation=5,
    allied_factions=("faction.bm.rangers", "faction.bm.greywood_court"),
    opposed_factions=(),
    distinct_from=("faction.bm.rangers", "faction.bm.greywood_court"),
)

GREYWOODS_SHIRE_FACTIONS: dict[str, FactionDefinition] = {
    NEWCOMBE_SHIRE_FACTION.id: NEWCOMBE_SHIRE_FACTION,
    "faction.bm.greywood_court": BLACKMARSH_FACTIONS["faction.bm.greywood_court"],
    "faction.bm.rangers": BLACKMARSH_FACTIONS["faction.bm.rangers"],
    "faction.bm.ostrobards": BLACKMARSH_FACTIONS["faction.bm.ostrobards"],
    "faction.bm.viz_club": BLACKMARSH_FACTIONS["faction.bm.viz_club"],
}

GREYWOODS_SHIRE_KNOWLEDGE: dict[str, KnowledgeDeclaration] = {
    k.id: k
    for k in (
        KnowledgeDeclaration(
            id="rumor.bm.03",
            source_anchor="Blackmarsh Rumor 3 (RTF L129, T); 0605 Planar Fire Breach (L192–193)",
            canonical_truth="true",
            summary="The boundary between worlds runs thin inside the Greywoods, tearing open into a fiery planar breach.",
            related_factions=("faction.bm.greywood_court", "faction.bm.rangers"),
        ),
        KnowledgeDeclaration(
            id="rumor.bm.04",
            source_anchor="Blackmarsh Rumor 4 (RTF L130, F); 0804 Stardell Falls (L208–213)",
            canonical_truth="false",
            summary="The Greywood elves hold wild parties of debauchery in Castle Blackmarsh.",
            related_factions=("faction.bm.greywood_court",),
        ),
        KnowledgeDeclaration(
            id="fact.bmgw.0610_sack_market_accord",
            source_anchor="0610 Greenton & Sack Market (RTF L198–201)",
            canonical_truth="true",
            summary="Greenton leads the Newcombe Halfling farms while outside merchants bid atop stuffed woolsacks in Sack under Sheriff Barris Ironoak's twenty constables.",
            related_factions=("faction.bm.newcombe_shire",),
        ),
        KnowledgeDeclaration(
            id="fact.bmgw.0409_holbein_keep_spillover",
            source_anchor="0409 Strangeholms (RTF L180–185); 0309 Wizard's Keep (L166–167)",
            canonical_truth="true",
            summary="Mayor Holbein Redleaf's Strangeholms farms supply Castle Blackoak while struggling against oozes creeping southeast from the ruined wizard's keep.",
            related_factions=("faction.bm.newcombe_shire", "faction.bm.rangers"),
        ),
        KnowledgeDeclaration(
            id="fact.bmgw.0608_ashdown_ranger_kin",
            source_anchor="0608 Ashdown (RTF L194–197); 0407 Blackoak Castle (L170–179)",
            canonical_truth="true",
            summary="Retired Rangers and active patrol families across halflings, humans, dwarves, and elves hold Ashdown under Councilor Neera Dane and High Captain Sinerian.",
            related_factions=("faction.bm.rangers", "faction.bm.newcombe_shire"),
        ),
        KnowledgeDeclaration(
            id="fact.bmgw.0804_stardell_viz_and_temple",
            source_anchor="0804 Stardell Falls (RTF L208–213); Greywoods (L109–111)",
            canonical_truth="true",
            summary="King Nilal and Lady Aerindel rule Stardell Falls from twin grey-stone towers straddling a forty-foot Viz waterfall that hides a rock-carved Temple of Silvanus behind the falls.",
            related_factions=("faction.bm.greywood_court", "faction.bm.viz_club"),
        ),
        KnowledgeDeclaration(
            id="fact.bmgw.0605_planar_fire_breach",
            source_anchor="0605 Planar Fire Breach (RTF L192–193); Rumor 03 (L129)",
            canonical_truth="true",
            summary="Forty-eight Greywood elves battle twelve flame elementals pouring from a torn planar wall while elven wardens ring the wildfire to save the Grey Ash canopy.",
            related_factions=("faction.bm.greywood_court", "faction.bm.rangers"),
        ),
        KnowledgeDeclaration(
            id="fact.bmgw.0302_rednut_snake_dens",
            source_anchor="0302 Rednut River Snake Dens (RTF L164–165); Rednut River (L88–90)",
            canonical_truth="true",
            summary="Honeycombed giant snake burrows line the inner Rednut River bend where floating autumn rednuts draw swooping griffons and hippogriffs.",
            related_factions=("faction.bm.rangers", "faction.bm.ostrobards", "faction.bm.newcombe_shire"),
        ),
    )
}

GREYWOODS_SHIRE_K3_CLOCKS: dict[str, AwayClockSpec] = {
    "clock.bm.0605.greywood_wildfire": AwayClockSpec(
        clock_id="clock.bm.0605.greywood_wildfire",
        label="Greywoods Planar Wildfire Containment",
        source_anchor="0605 Planar Fire Breach (RTF L192–193): elves surrounding the blaze to contain it",
        trigger_mode="hook_triggered",
        deadline_rounds=ROUNDS_PER_DAY * 4,
        stage_thresholds_rounds=(ROUNDS_PER_DAY * 2, ROUNDS_PER_DAY * 3),
        stage_ids=("stage.0605.ash_canopy_ignited", "stage.0605.lynnside_threatened"),
    ),
    "clock.bm.0302.rednut_harvest_swoop": AwayClockSpec(
        clock_id="clock.bm.0302.rednut_harvest_swoop",
        label="Autumn Rednut River Barge Window",
        source_anchor="0302 Rednut River Snake Dens (RTF L164–165); Rednut River (L88–90)",
        trigger_mode="hook_triggered",
        deadline_rounds=ROUNDS_PER_DAY * 5,
        stage_thresholds_rounds=(ROUNDS_PER_DAY * 3,),
        stage_ids=("stage.0302.rednut_drift_peak",),
    ),
}

GREYWOODS_SHIRE_LARGE_FORCES: dict[str, tuple[int, str | None]] = {
    "force.bm.0605.planar_flame_host": (12, "clock.bm.0605.greywood_wildfire"),
}

# Travel network: (origin, destination) -> (rounds, charter_gp, hexes)
TRAVEL_MATRIX: dict[tuple[str, str], tuple[int, int, int]] = {
    # Slice 1 — Halfling Shire & Ashdown
    ("loc.bmgw.greenton_sack_0610", "loc.bmgw.strangeholms_0409"): (ROUNDS_PER_HOUR * 4, 0, 2),
    ("loc.bmgw.strangeholms_0409", "loc.bmgw.greenton_sack_0610"): (ROUNDS_PER_HOUR * 4, 0, 2),
    ("loc.bmgw.greenton_sack_0610", "loc.bmgw.ashdown_0608"): (ROUNDS_PER_HOUR * 4, 0, 2),
    ("loc.bmgw.ashdown_0608", "loc.bmgw.greenton_sack_0610"): (ROUNDS_PER_HOUR * 4, 0, 2),
    ("loc.bmgw.strangeholms_0409", "loc.bmgw.ashdown_0608"): (ROUNDS_PER_HOUR * 4, 0, 2),
    ("loc.bmgw.ashdown_0608", "loc.bmgw.strangeholms_0409"): (ROUNDS_PER_HOUR * 4, 0, 2),
    # Slice 2 — Greywoods, Stardell Falls & Rednut River
    ("loc.bmgw.ashdown_0608", "loc.bmgw.stardell_falls_0804"): (ROUNDS_PER_HOUR * 8, 0, 5),
    ("loc.bmgw.stardell_falls_0804", "loc.bmgw.ashdown_0608"): (ROUNDS_PER_HOUR * 8, 0, 5),
    ("loc.bmgw.greenton_sack_0610", "loc.bmgw.stardell_falls_0804"): (ROUNDS_PER_HOUR * 10, 0, 7),
    ("loc.bmgw.stardell_falls_0804", "loc.bmgw.greenton_sack_0610"): (ROUNDS_PER_HOUR * 10, 0, 7),
    ("loc.bmgw.stardell_falls_0804", "loc.bmgw.planar_fire_breach_0605"): (ROUNDS_PER_HOUR * 4, 0, 2),
    ("loc.bmgw.planar_fire_breach_0605", "loc.bmgw.stardell_falls_0804"): (ROUNDS_PER_HOUR * 4, 0, 2),
    ("loc.bmgw.ashdown_0608", "loc.bmgw.planar_fire_breach_0605"): (ROUNDS_PER_HOUR * 6, 0, 3),
    ("loc.bmgw.planar_fire_breach_0605", "loc.bmgw.ashdown_0608"): (ROUNDS_PER_HOUR * 6, 0, 3),
    ("loc.bmgw.stardell_falls_0804", "loc.bmgw.rednut_snake_dens_0302"): (ROUNDS_PER_HOUR * 9, 0, 5),
    ("loc.bmgw.rednut_snake_dens_0302", "loc.bmgw.stardell_falls_0804"): (ROUNDS_PER_HOUR * 9, 0, 5),
    ("loc.bmgw.planar_fire_breach_0605", "loc.bmgw.rednut_snake_dens_0302"): (ROUNDS_PER_HOUR * 7, 0, 4),
    ("loc.bmgw.rednut_snake_dens_0302", "loc.bmgw.planar_fire_breach_0605"): (ROUNDS_PER_HOUR * 7, 0, 4),
    ("loc.bmgw.ashdown_0608", "loc.bmgw.rednut_snake_dens_0302"): (ROUNDS_PER_HOUR * 10, 0, 7),
    ("loc.bmgw.rednut_snake_dens_0302", "loc.bmgw.ashdown_0608"): (ROUNDS_PER_HOUR * 10, 0, 7),
}

GREYWOODS_SHIRE_SUPPLY_CATALOG: dict[str, dict[str, Any]] = {
    "stardell_viz_flask": {
        "label": "Stardell Waterfall Mist-Flask",
        "base_gp": 100,
        "summary": "Chilled Viz-spring water granting Fire Resistance and +1d6 Cold splash vs Fire Elementals in your next battle.",
    },
    "ashdown_antivenom": {
        "label": "Ashdown Snake-Bane Antivenom",
        "base_gp": 75,
        "summary": "Retired-Ranger herb draught granting +1 AC and Advantage vs Poisoned and Beast Constrict saves in your next battle.",
    },
    "grey_ash_ward": {
        "label": "Grey Ash-Seed Ward Charm",
        "base_gp": 90,
        "summary": "Woven Greywood ash-seed talisman granting Fire Resistance and +1 weapon attack & damage in your next battle.",
    },
    "holbein_alkali_lime": {
        "label": "Holbein Quicklime Ooze-Kit",
        "base_gp": 65,
        "summary": "Dry quicklime dust and oiled canvas granting +1 weapon attack vs oozes and protecting gear from acid corrosion.",
    },
    "shire_provisions": {
        "label": "Newcombe Harvest Rations (4 days)",
        "base_gp": 10,
        "summary": "Greenton hearth loaves, cured bacon, and spiced rednut tarts (+4 travel ration days).",
    },
}


# ---------------------------------------------------------------------------
# Durable State Model (Schema-13 Compatible)
# ---------------------------------------------------------------------------


class GreywoodsShireState(_Strict):
    """Complete deterministic state for Blackmarsh — Greywoods, Stardell Falls & the Halfling Shire (L5–9)."""

    schema_version: Literal[13] = 13
    slice_id: Literal["slice1", "slice2"] = "slice1"
    location_id: StrictStr = "loc.bmgw.greenton_sack_0610"
    elapsed_rounds: NatInt = 0
    party_gp: NatInt = 750
    party_xp: NatInt = 0
    rations_days: NatInt = 10
    slice2_unlocked: StrictBool = False

    # 0610 Greenton & Sack Market (Hub)
    paddock_briefed: StrictBool = False
    graptar_cross_arc_acknowledged: StrictBool = False
    sack_market_outcome: Literal["unresolved", "dispute_mediated", "extortion_broken"] = "unresolved"
    slice1_warrant_sealed: StrictBool = False
    arc_debriefed: StrictBool = False

    # 0409 Strangeholms & Mayor Holbein Redleaf (tied to 0309)
    holbein_consulted: StrictBool = False
    keep_0309_cross_arc_acknowledged: StrictBool = False
    strangeholms_0409_outcome: Literal["unresolved", "seepage_sealed", "oozes_purged"] = "unresolved"
    holbein_painting_status: Literal["uncommissioned", "requested", "sketched_at_falls", "delivered"] = "uncommissioned"

    # 0608 Ashdown & Councilor Neera Dane (tied to 0407)
    neera_briefed: StrictBool = False
    blackoak_cross_arc_acknowledged: StrictBool = False
    ashdown_0608_outcome: Literal["unresolved", "watch_mustered", "creek_snakes_cleared"] = "unresolved"

    # 0804 Stardell Falls — King Nilal, Lady Aerindel & Temple of Silvanus Behind the Falls
    stardell_view: Literal["towers_and_falls", "temple_behind_falls"] = "towers_and_falls"
    nilal_audience_held: StrictBool = False
    rumor04_refuted_at_court: StrictBool = False
    silvanus_temple_visited: StrictBool = False
    silvanus_zenith_blessing_claimed: StrictBool = False
    stardell_viz_pact_sealed: StrictBool = False

    # 0605 Planar Fire Breach (closes Rumor 03)
    breach_0605_scouted: StrictBool = False
    breach_0605_outcome: Literal["unresolved", "sluice_sealed", "vanguard_broken"] = "unresolved"

    # 0302 Rednut River Snake Dens
    rednut_0302_surveyed: StrictBool = False
    rednut_0302_outcome: Literal["unresolved", "convoy_guided", "brood_cleared"] = "unresolved"

    # Shared VizLedger (receives Stardell Falls & Breach Containment Viz)
    viz_ledger: VizLedger = Field(default_factory=VizLedger)

    # Supply stock & tactical prep buffs
    supply_stock: dict[StrictStr, NatInt] = Field(default_factory=dict)
    viz_flask_armed: StrictBool = False
    antivenom_armed: StrictBool = False
    ash_ward_armed: StrictBool = False
    alkali_lime_armed: StrictBool = False

    claimed_rewards: list[StrictStr] = Field(default_factory=list)
    k1_factions: FactionLedgerState
    k3_travel: TravelLedgerState


def _default_k1() -> FactionLedgerState:
    k1 = initialize_faction_ledger(
        GREYWOODS_SHIRE_FACTIONS,
        GREYWOODS_SHIRE_KNOWLEDGE,
        initially_known_factions={
            "faction.bm.newcombe_shire",
            "faction.bm.rangers",
            "faction.bm.greywood_court",
        },
    )
    hear_shire_gossip(k1)
    return k1


def hear_shire_gossip(k1: FactionLedgerState) -> None:
    """Rumors 3 and 4 are common talk, so the party has heard them on arrival.

    `hear_rumor` never lowers an entry the party has already verified or refuted.
    """
    hear_rumor(
        k1,
        knowledge_id="rumor.bm.03",
        declarations=GREYWOODS_SHIRE_KNOWLEDGE,
        heard_from="Ashdown & Shire hearth gossip",
        current_round=0,
    )
    hear_rumor(
        k1,
        knowledge_id="rumor.bm.04",
        declarations=GREYWOODS_SHIRE_KNOWLEDGE,
        heard_from="Castle Blackmarsh tavern talk",
        current_round=0,
    )


def _default_k3() -> TravelLedgerState:
    return initialize_travel_ledger(
        clocks=GREYWOODS_SHIRE_K3_CLOCKS,
        signals={},
        large_forces=GREYWOODS_SHIRE_LARGE_FORCES,
        initial_rations_days=10,
        initial_water_days=10,
    )


# ---------------------------------------------------------------------------
# Deterministic Session Engine
# ---------------------------------------------------------------------------


class GreywoodsShireSession:
    """Pure deterministic state machine for Greywoods, Stardell Falls & the Halfling Shire (L5–9)."""

    def __init__(self, state: GreywoodsShireState | None = None) -> None:
        if state is None:
            self.state = GreywoodsShireState(
                k1_factions=_default_k1(),
                k3_travel=_default_k3(),
            )
        else:
            self.state = state

    @classmethod
    def new_slice1(
        cls,
        *,
        party_gp: int = 750,
        elapsed_rounds: int = 0,
        k1_factions: FactionLedgerState | None = None,
        k3_travel: TravelLedgerState | None = None,
        viz_ledger: VizLedger | None = None,
    ) -> GreywoodsShireSession:
        k1 = k1_factions.model_copy(deep=True) if k1_factions is not None else _default_k1()
        k3 = k3_travel.model_copy(deep=True) if k3_travel is not None else _default_k3()
        st = GreywoodsShireState(
            slice_id="slice1",
            location_id="loc.bmgw.greenton_sack_0610",
            elapsed_rounds=max(0, int(elapsed_rounds)),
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
        party_gp: int = 1000,
        elapsed_rounds: int = 0,
        k1_factions: FactionLedgerState | None = None,
        k3_travel: TravelLedgerState | None = None,
        viz_ledger: VizLedger | None = None,
    ) -> GreywoodsShireSession:
        sess = cls.new_slice1(
            party_gp=party_gp,
            elapsed_rounds=elapsed_rounds,
            k1_factions=k1_factions,
            k3_travel=k3_travel,
            viz_ledger=viz_ledger,
        )
        sess.state.slice_id = "slice2"
        sess.state.slice2_unlocked = True
        sess.state.location_id = "loc.bmgw.stardell_falls_0804"
        return sess

    def dump_snapshot_json(self) -> str:
        return self.state.model_dump_json()

    @classmethod
    def from_snapshot_json(cls, raw: str) -> GreywoodsShireSession:
        return cls(GreywoodsShireState.model_validate_json(raw))

    # --- Internal Helpers --------------------------------------------------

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
            clock_specs=GREYWOODS_SHIRE_K3_CLOCKS,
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
        if faction_id not in GREYWOODS_SHIRE_FACTIONS:
            return
        apply_standing_delta(
            self.state.k1_factions,
            faction_id=faction_id,
            delta=delta,
            event_id=event_id,
            current_round=self.state.elapsed_rounds,
            reason=reason,
            factions=GREYWOODS_SHIRE_FACTIONS,
        )

    def _verify_gw_fact(self, knowledge_id: str, evidence_note: str, *, witnessed: bool = False) -> None:
        verify_knowledge(
            self.state.k1_factions,
            knowledge_id=knowledge_id,
            declarations=GREYWOODS_SHIRE_KNOWLEDGE,
            evidence_note=evidence_note,
            current_round=self.state.elapsed_rounds,
            witnessed=witnessed,
        )

    def supply_price(self, item_id: str) -> int:
        if item_id not in GREYWOODS_SHIRE_SUPPLY_CATALOG:
            raise ValueError(f"unknown_greywoods_shire_supply:{item_id}")
        base_gp = int(GREYWOODS_SHIRE_SUPPLY_CATALOG[item_id]["base_gp"])
        return adjusted_service_cost_gp(self.state.k1_factions, "faction.bm.newcombe_shire", base_gp)

    # --- Travel & Rest -----------------------------------------------------

    def travel_to(self, destination: str) -> str:
        if destination not in LOCATIONS_HEX:
            raise ValueError(f"unknown_greywoods_shire_location:{destination}")
        if destination in SLICE2_LOCATIONS and not self.state.slice2_unlocked:
            raise ValueError("greywoods_shire_slice2_locked")
        origin = self.state.location_id
        if destination == origin:
            return f"Already stationed at {LOCATIONS_NAME[origin]}."
        leg = TRAVEL_MATRIX.get((origin, destination))
        if leg is None:
            raise ValueError(f"no_greywoods_shire_route:{origin}->{destination}")
        rounds, charter_gp, _hexes = leg
        if self.state.party_gp < charter_gp:
            raise ValueError(f"insufficient_gp:need={charter_gp},have={self.state.party_gp}")
        self.state.party_gp -= charter_gp
        days = max(1, rounds // ROUNDS_PER_DAY) if rounds >= ROUNDS_PER_DAY else (1 if rounds >= ROUNDS_PER_HOUR * 6 else 0)
        if days > 0 and self.state.rations_days > 0:
            self.state.rations_days = max(0, self.state.rations_days - days)
        self.state.location_id = destination
        if destination != "loc.bmgw.stardell_falls_0804":
            self.state.stardell_view = "towers_and_falls"
        self._advance_time(rounds)
        return f"Traveled to {LOCATIONS_NAME[destination]}."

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
        if self.state.location_id == "loc.bmgw.stardell_falls_0804":
            return "Completed a restorative Long Rest in an elven steading overlooking Stardell Falls."
        if self.state.location_id == "loc.bmgw.ashdown_0608":
            return "Completed a warm, safe Long Rest in Ashdown's retired-Ranger commons."
        return "Completed a safe, well-fed Long Rest at Greenton's Shire hearth."

    # --- 0610 Greenton & Sack Market (Hub) ---------------------------------

    def brief_greenton_0610(self) -> str:
        if self.state.location_id != "loc.bmgw.greenton_sack_0610":
            raise ValueError("must_be_at_greenton_sack_0610")
        self.state.paddock_briefed = True
        self._verify_gw_fact(
            "fact.bmgw.0610_sack_market_accord",
            "Met Ealdorman Paddock Ryburn and Sheriff Barris Ironoak overseeing Greenton and the Sack woolsack market.",
            witnessed=True,
        )
        cross_note = ""
        if is_factual_gate_satisfied(self.state.k1_factions, "fact.bmww.0211_graptar_base"):
            self.state.graptar_cross_arc_acknowledged = True
            self._apply_delta_safe(
                "faction.bm.newcombe_shire",
                8,
                "evt.bmgw.0610_graptar_warning",
                "Shared verified Pendar intelligence on King Graptar's goblin threat with Newcombe Shire.",
            )
            cross_note = (
                " Ealdorman Paddock thanks you gravely for your earlier Pendar Mountain warning against goblin raids (+8 Newcombe Shire standing)."
            )
        return (
            "Ealdorman Paddock Ryburn and Sheriff Barris Ironoak welcome you to Greenton. Outside the gate in Sack, "
            "visiting factors bargain atop stuffed woolsacks while rogue brokers try to bully Newcombe grain carts, "
            "and word arrives from Strangeholms of foul oozes creeping out of the ruined wizard's keep."
            + cross_note
        )

    def mediate_sack_market_0610(self) -> str:
        if self.state.location_id != "loc.bmgw.greenton_sack_0610":
            raise ValueError("must_be_at_greenton_sack_0610")
        if self.state.sack_market_outcome != "unresolved":
            return f"Sack Market's woolsack dispute is already settled ({self.state.sack_market_outcome})."
        self.state.paddock_briefed = True
        self.state.sack_market_outcome = "dispute_mediated"
        self._verify_gw_fact(
            "fact.bmgw.0610_sack_market_accord",
            "Audited crooked grain weights on the Sack woolsacks alongside Sheriff Barris Ironoak and twenty constables.",
            witnessed=True,
        )
        self._claim_once("reward.bmgw.0610_sack_resolved", xp=18_000, gp=250)
        self._apply_delta_safe(
            "faction.bm.newcombe_shire",
            12,
            "evt.bmgw.0610_sack_resolved.shire",
            "Restored honest woolsack trading at Greenton and Sack Market.",
        )
        self._advance_time(ROUNDS_PER_HOUR * 2)
        return (
            "Standing shoulder-to-shoulder with Sheriff Barris Ironoak's twenty constables, you audit rigged steelyards "
            "on the Sack woolsacks and broker a fair autumn grain charter between Newcombe farmers and visiting traders "
            "(+18,000 party XP, +250 gp Shire retainer)."
        )

    def record_sack_combat_victory_0610(self) -> str:
        self.state.paddock_briefed = True
        self.state.sack_market_outcome = "extortion_broken"
        self._verify_gw_fact(
            "fact.bmgw.0610_sack_market_accord",
            "Broke an armed extortion ring intimidating grain wagons in Sack hamlet outside Greenton.",
            witnessed=True,
        )
        self._claim_once("reward.bmgw.0610_sack_resolved", xp=18_000, gp=325)
        self._apply_delta_safe(
            "faction.bm.newcombe_shire",
            12,
            "evt.bmgw.0610_sack_resolved.shire",
            "Cleared armed extortionists from the Sack woolsack market.",
        )
        return (
            "The hired toll-bruisers drop their steel among the burst woolsacks as Sheriff Barris Ironoak's constables "
            "clap irons on their captain. Ealdorman Paddock awards the Shire peace bounty (+18,000 party XP, +325 gp)."
        )

    def buy_shire_supply(self, item_id: str) -> str:
        if self.state.location_id != "loc.bmgw.greenton_sack_0610":
            raise ValueError("must_be_at_greenton_sack_0610")
        price = self.supply_price(item_id)
        if self.state.party_gp < price:
            raise ValueError(f"insufficient_gp:need={price},have={self.state.party_gp}")
        self.state.party_gp -= price
        if item_id == "shire_provisions":
            self.state.rations_days += 4
            return f"Purchased Newcombe Harvest Rations (+4 days) for {price} gp."
        self.state.supply_stock[item_id] = int(self.state.supply_stock.get(item_id, 0)) + 1
        label = GREYWOODS_SHIRE_SUPPLY_CATALOG[item_id]["label"]
        return f"Purchased {label} at Greenton & Sack Market for {price} gp."

    def arm_tactical_prep(self, item_id: str) -> str:
        valid = {"stardell_viz_flask", "ashdown_antivenom", "grey_ash_ward", "holbein_alkali_lime"}
        if item_id not in valid:
            raise ValueError(f"unknown_greywoods_shire_prep:{item_id}")
        qty = int(self.state.supply_stock.get(item_id, 0))
        if qty <= 0:
            raise ValueError(f"supply_not_in_stock:{item_id}")
        if item_id == "stardell_viz_flask":
            if self.state.viz_flask_armed:
                return "Stardell Waterfall Mist-Flask is already armed for your next battle."
            self.state.supply_stock[item_id] = qty - 1
            self.state.viz_flask_armed = True
            return "Unstoppered Stardell Waterfall Mist-Flask — Fire Resistance & Cold splash armed for your next battle."
        if item_id == "ashdown_antivenom":
            if self.state.antivenom_armed:
                return "Ashdown Snake-Bane Antivenom is already armed for your next battle."
            self.state.supply_stock[item_id] = qty - 1
            self.state.antivenom_armed = True
            return "Drank Ashdown Snake-Bane Antivenom — +1 AC & Advantage vs Poisoned/Beast Constrict armed."
        if item_id == "grey_ash_ward":
            if self.state.ash_ward_armed:
                return "Grey Ash-Seed Ward Charm is already armed for your next battle."
            self.state.supply_stock[item_id] = qty - 1
            self.state.ash_ward_armed = True
            return "Pinned Grey Ash-Seed Ward Charm — Fire Resistance & +1 weapon edge armed for your next battle."
        if self.state.alkali_lime_armed:
            return "Holbein Quicklime Ooze-Kit is already armed for your next battle."
        self.state.supply_stock[item_id] = qty - 1
        self.state.alkali_lime_armed = True
        return "Dusted blades with Holbein Quicklime Ooze-Kit — +1 attack vs oozes & corrosion guard armed."

    def slice1_resolved_count(self) -> int:
        count = 0
        if self.state.sack_market_outcome != "unresolved":
            count += 1
        if self.state.strangeholms_0409_outcome != "unresolved":
            count += 1
        if self.state.ashdown_0608_outcome != "unresolved":
            count += 1
        return count

    def slice2_resolved_count(self) -> int:
        count = 0
        if self.state.stardell_viz_pact_sealed:
            count += 1
        if self.state.breach_0605_outcome != "unresolved":
            count += 1
        if self.state.rednut_0302_outcome != "unresolved":
            count += 1
        return count

    def seal_slice1_warrant_0610(self) -> str:
        if self.state.location_id != "loc.bmgw.greenton_sack_0610":
            raise ValueError("must_be_at_greenton_sack_0610")
        if self.slice1_resolved_count() < 2:
            raise ValueError("slice1_warrant_requires_two_shire_resolutions")
        if self.state.slice1_warrant_sealed:
            return "The Shire & Ashdown Passage Warrant into the Greywoods is already sealed."
        self.state.slice1_warrant_sealed = True
        self.state.slice2_unlocked = True
        self.state.slice_id = "slice2"
        self._ensure_clock_active("clock.bm.0605.greywood_wildfire")
        self._ensure_clock_active("clock.bm.0302.rednut_harvest_swoop")
        self._claim_once("reward.bmgw.slice1_warrant", xp=16_000, gp=200)
        self._apply_delta_safe(
            "faction.bm.newcombe_shire",
            10,
            "evt.bmgw.slice1_warrant.shire",
            "Secured Newcombe Shire and Ashdown, earning formal escort credentials to Stardell Falls.",
        )
        return (
            "Ealdorman Paddock Ryburn and Ashdown's runners seal your Greywoods Passage Warrant (+16,000 party XP, "
            "+200 gp), opening woodland trails to Stardell Falls, the Planar Fire Breach, and the Rednut River Snake Dens!"
        )

    def debrief_greywoods_shire(self) -> str:
        if self.state.location_id not in {"loc.bmgw.stardell_falls_0804", "loc.bmgw.greenton_sack_0610"}:
            raise ValueError("must_be_at_stardell_or_greenton_for_debrief")
        if not self.state.slice2_unlocked or self.slice2_resolved_count() < 2:
            raise ValueError("greywoods_debrief_requires_slice2_resolutions")
        if self.state.arc_debriefed:
            return "The Greywoods, Stardell Falls & Halfling Shire Chronicle is already sealed."
        self.state.arc_debriefed = True
        self._claim_once("reward.bmgw.final_debrief", xp=16_000, gp=400)
        self._apply_delta_safe(
            "faction.bm.greywood_court",
            15,
            "evt.bmgw.final_debrief.court",
            "Completed the Greywoods, Stardell Falls, and Newcombe Shire chronicle.",
        )
        self._apply_delta_safe(
            "faction.bm.newcombe_shire",
            10,
            "evt.bmgw.final_debrief.shire",
            "Secured both the Halfling Shire roads and the northern Greywoods border.",
        )
        return (
            "King Nilal, Lady Aerindel, and Ealdorman Paddock's emissaries seal the Greywoods & Halfling Shire "
            "Chronicle (+16,000 party XP, +400 gp). The planar breach is mended, the Rednut bend runs clear, and "
            "Stardell's Viz shines above peaceful Newcombe farms."
        )

    # --- 0409 Strangeholms & Mayor Holbein Redleaf (tied to 0309) ----------

    def consult_holbein_0409(self) -> str:
        if self.state.location_id != "loc.bmgw.strangeholms_0409":
            raise ValueError("must_be_at_strangeholms_0409")
        self.state.holbein_consulted = True
        if self.state.holbein_painting_status == "uncommissioned":
            self.state.holbein_painting_status = "requested"
        self._verify_gw_fact(
            "fact.bmgw.0409_holbein_keep_spillover",
            "Consulted Mayor Holbein Redleaf regarding monsters creeping from the ruined wizard's keep to the northwest.",
            witnessed=True,
        )
        cross_note = ""
        if (
            is_factual_gate_satisfied(self.state.k1_factions, "fact.bm.0309.ooze_spillover")
            or is_factual_gate_satisfied(self.state.k1_factions, "fact.bm.0309.bright_empire_containment")
        ):
            self.state.keep_0309_cross_arc_acknowledged = True
            self.state.supply_stock["holbein_alkali_lime"] = (
                int(self.state.supply_stock.get("holbein_alkali_lime", 0)) + 1
            )
            cross_note = (
                " Recognizing your firsthand containment notes from the ruined wizard's keep, Holbein hands over a free "
                "Quicklime Ooze-Kit to stop any lingering seepage."
            )
        return (
            "Mayor Holbein Redleaf sets down his palette knife with a chuckle—dismissing tavern talk of any Sword of "
            "Law hidden in Strangeholms—then points northwest toward the ruined Bright Empire keep where acidic oozes "
            "creep down toward his Blackoak grain fields. He also asks for color notes on Stardell Falls' twin grey "
            "towers at zenith light for his next noble canvas."
            + cross_note
        )

    def seal_strangeholms_seepage_0409(self) -> str:
        if self.state.location_id != "loc.bmgw.strangeholms_0409":
            raise ValueError("must_be_at_strangeholms_0409")
        if self.state.strangeholms_0409_outcome != "unresolved":
            return f"Strangeholms' ruined-keep seepage is already resolved ({self.state.strangeholms_0409_outcome})."
        self.state.holbein_consulted = True
        if self.state.holbein_painting_status == "uncommissioned":
            self.state.holbein_painting_status = "requested"
        self.state.strangeholms_0409_outcome = "seepage_sealed"
        self._verify_gw_fact(
            "fact.bmgw.0409_holbein_keep_spillover",
            "Sealed the Holms Water drainage culverts with quicklime barriers against seepage from the ruined wizard's keep.",
            witnessed=True,
        )
        bonus_gp = 300 if self.state.keep_0309_cross_arc_acknowledged else 250
        self._claim_once("reward.bmgw.0409_resolved", xp=16_000, gp=bonus_gp)
        self._apply_delta_safe(
            "faction.bm.newcombe_shire",
            10,
            "evt.bmgw.0409_resolved.shire",
            "Protected Strangeholms' hill-farms and Blackoak grain shipments from ruined-keep oozes.",
        )
        self._apply_delta_safe(
            "faction.bm.rangers",
            6,
            "evt.bmgw.0409_resolved.rangers",
            "Kept Strangeholms' grain road to Blackoak Castle open.",
        )
        self._advance_time(ROUNDS_PER_HOUR * 2)
        return (
            f"Using quicklime trenches and sluice-stones along the Holms Water ridge, you seal the runoff channels "
            f"from the ruined wizard's keep—shielding Strangeholms' farms and Blackoak's granary supply "
            f"(+16,000 party XP, +{bonus_gp} gp)."
        )

    def record_strangeholms_ooze_victory_0409(self) -> str:
        self.state.holbein_consulted = True
        if self.state.holbein_painting_status == "uncommissioned":
            self.state.holbein_painting_status = "requested"
        self.state.strangeholms_0409_outcome = "oozes_purged"
        self._verify_gw_fact(
            "fact.bmgw.0409_holbein_keep_spillover",
            "Purged escaped Ochre Jellies and a Black Pudding straggler along the Holms Water ridge.",
            witnessed=True,
        )
        self._claim_once("reward.bmgw.0409_resolved", xp=16_000, gp=325)
        self._apply_delta_safe(
            "faction.bm.newcombe_shire",
            12,
            "evt.bmgw.0409_resolved.shire",
            "Purged escaped keep oozes threatening Strangeholms.",
        )
        self._apply_delta_safe(
            "faction.bm.rangers",
            8,
            "evt.bmgw.0409_resolved.rangers",
            "Protected Strangeholms' grain supply for Blackoak Castle.",
        )
        return (
            "The hissing Ochre Jellies and Black Pudding dissolve into harmless chalky foam along the Holms Water "
            "embankment. Mayor Holbein and his constable cheer from the ridge (+16,000 party XP, +325 gp)."
        )

    def deliver_holbein_stardell_sketches_0409(self) -> str:
        if self.state.location_id != "loc.bmgw.strangeholms_0409":
            raise ValueError("must_be_at_strangeholms_0409")
        if self.state.holbein_painting_status != "sketched_at_falls":
            raise ValueError("stardell_sketches_not_ready")
        self.state.holbein_painting_status = "delivered"
        self._claim_once("reward.bmgw.0409_holbein_painting", xp=0, gp=150)
        self._apply_delta_safe(
            "faction.bm.newcombe_shire",
            8,
            "evt.bmgw.0409_painting.shire",
            "Brought Stardell Falls zenith studies to Mayor Holbein Redleaf.",
        )
        self._apply_delta_safe(
            "faction.bm.greywood_court",
            8,
            "evt.bmgw.0409_painting.court",
            "Enabled Mayor Holbein's acclaimed Stardell Falls canvas for Blackmarsh patrons.",
        )
        self._advance_time(ROUNDS_PER_HOUR)
        return (
            "Mayor Holbein beams over your notes on Stardell's shimmering grey-stone towers and zenith mist behind "
            "Silvanus's falls, pressing an advance patron's purse into your hand (+150 gp, +8 Shire & Greywood standing)."
        )

    # --- 0608 Ashdown & Councilor Neera Dane -------------------------------

    def brief_ashdown_0608(self) -> str:
        if self.state.location_id != "loc.bmgw.ashdown_0608":
            raise ValueError("must_be_at_ashdown_0608")
        self.state.neera_briefed = True
        self._verify_gw_fact(
            "fact.bmgw.0608_ashdown_ranger_kin",
            "Met Councilor Neera Dane and Ashdown's mixed-race retired Ranger community.",
            witnessed=True,
        )
        cross_note = ""
        if is_factual_gate_satisfied(self.state.k1_factions, "fact.bm.0407.rangers_multiracial_accord"):
            self.state.blackoak_cross_arc_acknowledged = True
            self._apply_delta_safe(
                "faction.bm.rangers",
                8,
                "evt.bmgw.0608_blackoak_kinship",
                "Brought Blackoak Castle Ranger credentials to Councilor Neera Dane in Ashdown.",
            )
            cross_note = (
                " Hearing you already stood with High Captain Sinerian at Blackoak Castle, Neera orders Ashdown's "
                "storehouse opened freely (+8 Blackmarsh Rangers standing)."
            )
        return (
            "Councilor Neera Dane, retired Ranger Captain under High Captain Sinerian, welcomes you onto Ashdown's "
            "green. Halfling, human, dwarven, and elven Ranger kin warn of giant constrictors edging south from the "
            "Rednut bend and a fiery glow deep inside the Greywoods where planar walls run thin."
            + cross_note
        )

    def muster_ashdown_watch_0608(self) -> str:
        if self.state.location_id != "loc.bmgw.ashdown_0608":
            raise ValueError("must_be_at_ashdown_0608")
        if self.state.ashdown_0608_outcome != "unresolved":
            return f"Ashdown's Ranger watch is already organized ({self.state.ashdown_0608_outcome})."
        self.state.neera_briefed = True
        self.state.ashdown_0608_outcome = "watch_mustered"
        self._verify_gw_fact(
            "fact.bmgw.0608_ashdown_ranger_kin",
            "Organized retired Rangers across Ashdown's four peoples into a timber-road boundary watch.",
            witnessed=True,
        )
        self.state.supply_stock["ashdown_antivenom"] = (
            int(self.state.supply_stock.get("ashdown_antivenom", 0)) + 1
        )
        self._claim_once("reward.bmgw.0608_resolved", xp=16_000, gp=200)
        self._apply_delta_safe(
            "faction.bm.rangers",
            12,
            "evt.bmgw.0608_resolved.rangers",
            "Strengthened Ashdown's retired-Ranger watch and Blackoak relay.",
        )
        self._advance_time(ROUNDS_PER_HOUR * 2)
        return (
            "You help Councilor Neera Dane set horn-relays and retired-scout pickets along Ashdown's northern creek "
            "fords. Grateful Ranger families gift you a bottle of Ashdown Snake-Bane Antivenom (+16,000 party XP, +200 gp)."
        )

    def record_ashdown_creek_victory_0608(self) -> str:
        self.state.neera_briefed = True
        self.state.ashdown_0608_outcome = "creek_snakes_cleared"
        self._verify_gw_fact(
            "fact.bmgw.0608_ashdown_ranger_kin",
            "Cleared a Huge Giant Constrictor Snake and venomous vipers stalking Ashdown's northern creek ford.",
            witnessed=True,
        )
        self.state.supply_stock["ashdown_antivenom"] = (
            int(self.state.supply_stock.get("ashdown_antivenom", 0)) + 1
        )
        self._claim_once("reward.bmgw.0608_resolved", xp=16_000, gp=275)
        self._apply_delta_safe(
            "faction.bm.rangers",
            14,
            "evt.bmgw.0608_resolved.rangers",
            "Cleared river constrictors stalking Ashdown's Ranger families.",
        )
        return (
            "The huge river constrictor uncoils across the gravel bar and the venomous brood scatters downstream. "
            "Councilor Neera Dane awards a Ranger field kit with Ashdown Antivenom (+16,000 party XP, +275 gp)."
        )

    # --- 0804 Stardell Falls — King Nilal, Lady Aerindel & Silvanus Temple -

    def toggle_stardell_view_0804(self, view: Literal["towers_and_falls", "temple_behind_falls"]) -> str:
        if self.state.location_id != "loc.bmgw.stardell_falls_0804":
            raise ValueError("must_be_at_stardell_falls_0804")
        if view not in {"towers_and_falls", "temple_behind_falls"}:
            raise ValueError(f"invalid_stardell_view:{view}")
        self.state.stardell_view = view
        if view == "temple_behind_falls":
            self.state.silvanus_temple_visited = True
            self._verify_gw_fact(
                "fact.bmgw.0804_stardell_viz_and_temple",
                "Descended behind the 40-ft Stardell waterfall into the rock-carved Temple of Silvanus.",
                witnessed=True,
            )
            return (
                "You descend the wet stone stair behind the roaring forty-foot curtain of Stardell Falls into the "
                "rock-carved Temple of Silvanus, bathed in refracted zenith light."
            )
        return (
            "You climb back out to the misty semicircular steadings beneath King Nilal's West Tower and Lady "
            "Aerindel's East Tower spanning the forty-foot waterfall."
        )

    def audience_stardell_court_0804(self) -> str:
        if self.state.location_id != "loc.bmgw.stardell_falls_0804":
            raise ValueError("must_be_at_stardell_falls_0804")
        self.state.nilal_audience_held = True
        self.state.rumor04_refuted_at_court = True
        self._ensure_clock_active("clock.bm.0605.greywood_wildfire")
        self._verify_gw_fact(
            "fact.bmgw.0804_stardell_viz_and_temple",
            "Held formal audience on the shimmering grey-stone bridge with King Nilal and Lady Aerindel.",
            witnessed=True,
        )
        refute_rumor(
            self.state.k1_factions,
            knowledge_id="rumor.bm.04",
            declarations=GREYWOODS_SHIRE_KNOWLEDGE,
            evidence_note="Refuted before King Nilal and Lady Aerindel: Castle Blackmarsh's elven garrison stands solemn vault watch, not wild debauchery.",
            current_round=self.state.elapsed_rounds,
        )
        self._apply_delta_safe(
            "faction.bm.greywood_court",
            10,
            "evt.bmgw.0804_court_audience",
            "Presented Shire and Ranger credentials to King Nilal and Lady Aerindel at Stardell Falls.",
        )
        self._advance_time(ROUNDS_PER_HOUR)
        return (
            "On the arched bridge joining the shimmering grey-stone King's Tower and Queen's Tower, King Nilal and "
            "Lady Aerindel receive your tidings. Lady Aerindel sharply refutes the tavern slander about Castle "
            "Blackmarsh's elven garrison, and King Nilal asks your aid at the burning planar rift in the Greywoods."
        )

    def claim_silvanus_zenith_blessing_0804(self) -> str:
        if self.state.location_id != "loc.bmgw.stardell_falls_0804":
            raise ValueError("must_be_at_stardell_falls_0804")
        self.state.stardell_view = "temple_behind_falls"
        self.state.silvanus_temple_visited = True
        if self.state.silvanus_zenith_blessing_claimed:
            return "You have already received Silvanus's Zenith Mist-Flask blessing behind Stardell Falls."
        self.state.silvanus_zenith_blessing_claimed = True
        self.state.supply_stock["stardell_viz_flask"] = (
            int(self.state.supply_stock.get("stardell_viz_flask", 0)) + 1
        )
        sketch_note = ""
        if self.state.holbein_painting_status == "requested":
            self.state.holbein_painting_status = "sketched_at_falls"
            sketch_note = (
                " You also sketch the zenith light pouring through the falling cataract and twin grey towers for Mayor Holbein's painting!"
            )
        self._advance_time(ROUNDS_PER_HOUR)
        return (
            "As zenith light blazes straight through the forty-foot waterfall curtain into Silvanus's rock-carved "
            "sanctuary, the elven priests seal a chilled Stardell Waterfall Mist-Flask into your pack to douse the "
            "planar breach's fire elementals."
            + sketch_note
        )

    def seal_stardell_viz_pact_0804(self) -> str:
        if self.state.location_id != "loc.bmgw.stardell_falls_0804":
            raise ValueError("must_be_at_stardell_falls_0804")
        if not self.state.nilal_audience_held:
            raise ValueError("stardell_court_audience_required")
        if self.state.stardell_viz_pact_sealed:
            return "King Nilal and Lady Aerindel have already granted Stardell Falls' Waterfall & Grey Ash-Seed Viz Pact."
        self.state.stardell_viz_pact_sealed = True
        if self.state.holbein_painting_status == "requested":
            self.state.holbein_painting_status = "sketched_at_falls"
        self.state.viz_ledger, _ = grant_viz(
            self.state.viz_ledger,
            amount=3,
            form="spring_water",
            source_id="0804_stardell_falls_pact",
        )
        self._claim_once("reward.bmgw.0804_viz_pact", xp=24_000, gp=300)
        self._apply_delta_safe(
            "faction.bm.greywood_court",
            12,
            "evt.bmgw.0804_viz_pact.court",
            "Sealed the Greywood Court Waterfall & Grey Ash-Seed Viz Pact.",
        )
        self._apply_delta_safe(
            "faction.bm.viz_club",
            8,
            "evt.bmgw.0804_viz_pact.viz",
            "Recorded Stardell Falls waterfall and Grey Ash-seed Viz provenance.",
        )
        return (
            "King Nilal and Lady Aerindel present sealed phials of Stardell waterfall springwater and silvered Grey "
            "Ash seeds (+3 Shared Viz added to your campaign VizLedger, +24,000 party XP, +300 gp)."
        )

    # --- 0605 Planar Fire Breach (CLOSES RUMOR 03 TRUE) --------------------

    def scout_planar_breach_0605(self) -> str:
        if self.state.location_id != "loc.bmgw.planar_fire_breach_0605":
            raise ValueError("must_be_at_planar_fire_breach_0605")
        self.state.breach_0605_scouted = True
        self._ensure_clock_active("clock.bm.0605.greywood_wildfire")
        self._verify_gw_fact(
            "rumor.bm.03",
            "Witnessed the torn planar wall in the Greywoods where flame elementals pour into the ash forest.",
            witnessed=True,
        )
        self._verify_gw_fact(
            "fact.bmgw.0605_planar_fire_breach",
            "Counted forty-eight elven wardens battling twelve flame demons while dozens more elves cut firebreaks.",
            witnessed=True,
        )
        self._advance_time(ROUNDS_PER_HOUR)
        return (
            "Through drifting grey ash and blistering heat you verify the old warning firsthand: the boundary between "
            "worlds has ripped open! Forty-eight Greywood elves battle twelve flame demons while dozens more dig "
            "firebreaks—two Fire Elementals (10-ft Fire Aura, Burn ignition, Water Susceptibility) and a bronze-scaled "
            "Salamander (Cold Vulnerability, Constrict) spearhead the breach. You can channel Stardell sluice-runes "
            "with the elven containment ring or strike the elemental vanguard head-on."
        )

    def seal_planar_breach_sluice_0605(self) -> str:
        if self.state.location_id != "loc.bmgw.planar_fire_breach_0605":
            raise ValueError("must_be_at_planar_fire_breach_0605")
        if self.state.breach_0605_outcome != "unresolved":
            return f"The Greywoods Planar Fire Breach is already resolved ({self.state.breach_0605_outcome})."
        self.state.breach_0605_scouted = True
        self.state.breach_0605_outcome = "sluice_sealed"
        self._verify_gw_fact(
            "rumor.bm.03",
            "Verified and sealed the weak planar boundary in the Greywoods alongside Stardell's elven spell-wardens.",
            witnessed=True,
        )
        self._verify_gw_fact(
            "fact.bmgw.0605_planar_fire_breach",
            "Quenched the Greywoods wildfire and stitched the planar fire breach closed using Stardell water-runes.",
            witnessed=True,
        )
        self._resolve_clock_safe("clock.bm.0605.greywood_wildfire", "sluice_sealed")
        force = self.state.k3_travel.large_forces.get("force.bm.0605.planar_flame_host")
        if force is not None:
            force.resolved = True
            force.outcome = "sluice_sealed"
        self.state.viz_ledger, _ = grant_viz(
            self.state.viz_ledger,
            amount=2,
            form="iridescent_rock",
            source_id="0605_planar_breach_sluice",
        )
        self._claim_once("reward.bmgw.0605_resolved", xp=34_000, gp=400)
        self._apply_delta_safe(
            "faction.bm.greywood_court",
            18,
            "evt.bmgw.0605_resolved.court",
            "Sealed the Greywoods planar fire breach and saved the Grey Ash canopy.",
        )
        self._apply_delta_safe(
            "faction.bm.rangers",
            10,
            "evt.bmgw.0605_resolved.rangers",
            "Halted the planar wildfire before it could sweep south toward Ashdown.",
        )
        self._advance_time(ROUNDS_PER_HOUR * 2)
        return (
            "Joining the outer ring of elven fire-wardens, you anchor chilled Stardell water-runes across the scorched "
            "roots—driving the flame demons back into steam and stitching the torn planar wall shut (+34,000 party XP, "
            "+400 gp, +2 Shared Viz)."
        )

    def record_planar_breach_victory_0605(self) -> str:
        self.state.breach_0605_scouted = True
        self.state.breach_0605_outcome = "vanguard_broken"
        self._verify_gw_fact(
            "rumor.bm.03",
            "Verified the weak planar boundary in the Greywoods and shattered its elemental vanguard in battle.",
            witnessed=True,
        )
        self._verify_gw_fact(
            "fact.bmgw.0605_planar_fire_breach",
            "Shattered the Fire Elemental and Salamander spearhead so the forty-eight elven wardens could close the rift.",
            witnessed=True,
        )
        self._resolve_clock_safe("clock.bm.0605.greywood_wildfire", "vanguard_broken")
        force = self.state.k3_travel.large_forces.get("force.bm.0605.planar_flame_host")
        if force is not None:
            force.resolved = True
            force.outcome = "vanguard_broken"
        self.state.viz_ledger, _ = grant_viz(
            self.state.viz_ledger,
            amount=2,
            form="iridescent_rock",
            source_id="0605_planar_breach_combat",
        )
        self._claim_once("reward.bmgw.0605_resolved", xp=34_000, gp=500)
        self._apply_delta_safe(
            "faction.bm.greywood_court",
            20,
            "evt.bmgw.0605_resolved.court",
            "Shattered the Fire Elemental and Salamander vanguard at the Greywoods planar breach.",
        )
        self._apply_delta_safe(
            "faction.bm.rangers",
            12,
            "evt.bmgw.0605_resolved.rangers",
            "Stopped the planar flame host from burning into the borderlands.",
        )
        return (
            "The twin Fire Elementals collapse into hissing slag beside the fallen Salamander, allowing the forty-eight "
            "elven warriors and spell-wardens to quench the blaze and stitch the planar tear shut (+34,000 party XP, "
            "+500 gp, +2 Shared Viz)!"
        )

    # --- 0302 Rednut River Snake Dens --------------------------------------

    def survey_rednut_dens_0302(self) -> str:
        if self.state.location_id != "loc.bmgw.rednut_snake_dens_0302":
            raise ValueError("must_be_at_rednut_snake_dens_0302")
        self.state.rednut_0302_surveyed = True
        self._ensure_clock_active("clock.bm.0302.rednut_harvest_swoop")
        self._verify_gw_fact(
            "fact.bmgw.0302_rednut_snake_dens",
            "Mapped the honeycombed giant snake burrows along the inner Rednut River bend beneath autumn rednut groves.",
            witnessed=True,
        )
        self._advance_time(ROUNDS_PER_HOUR)
        return (
            "Every hundred yards along the inner mudbank yawns a slick serpent burrow—half empty tunnels, half home to "
            "huge river constrictors and tangled swarms of venomous vipers, while floating autumn rednuts lure a hungry "
            "griffon circling overhead. You can smoke the burrows and pilot Greenton's rednut rafts cleanly past the "
            "bend, or clear the brood directly."
        )

    def guide_rednut_convoy_0302(self) -> str:
        if self.state.location_id != "loc.bmgw.rednut_snake_dens_0302":
            raise ValueError("must_be_at_rednut_snake_dens_0302")
        if self.state.rednut_0302_outcome != "unresolved":
            return f"The Rednut River Snake Dens are already resolved ({self.state.rednut_0302_outcome})."
        self.state.rednut_0302_surveyed = True
        self.state.rednut_0302_outcome = "convoy_guided"
        self._verify_gw_fact(
            "fact.bmgw.0302_rednut_snake_dens",
            "Smoked the mudbank burrows and guided Newcombe & Ostrobard rednut barges safely past the snake bend.",
            witnessed=True,
        )
        self._resolve_clock_safe("clock.bm.0302.rednut_harvest_swoop", "convoy_guided")
        self._claim_once("reward.bmgw.0302_resolved", xp=26_000, gp=350)
        self._apply_delta_safe(
            "faction.bm.ostrobards",
            10,
            "evt.bmgw.0302_resolved.ostrobards",
            "Cleared autumn barge traffic down the Rednut River.",
        )
        self._apply_delta_safe(
            "faction.bm.newcombe_shire",
            8,
            "evt.bmgw.0302_resolved.shire",
            "Delivered the autumn rednut harvest safely past the river snake bend.",
        )
        self._advance_time(ROUNDS_PER_HOUR * 2)
        return (
            "Setting smudge-pots upwind of the clay burrows drives the giant constrictors deep underground while decoy "
            "rednut baskets keep circling griffons away from the tow-line—bringing the harvest barges through untouched "
            "(+26,000 party XP, +350 gp)."
        )

    def record_rednut_brood_victory_0302(self) -> str:
        self.state.rednut_0302_surveyed = True
        self.state.rednut_0302_outcome = "brood_cleared"
        self._verify_gw_fact(
            "fact.bmgw.0302_rednut_snake_dens",
            "Cleared the Huge Giant Constrictor Snakes, venomous swarms, and swooping griffon from the Rednut bend.",
            witnessed=True,
        )
        self._resolve_clock_safe("clock.bm.0302.rednut_harvest_swoop", "brood_cleared")
        self._claim_once("reward.bmgw.0302_resolved", xp=26_000, gp=450)
        self._apply_delta_safe(
            "faction.bm.ostrobards",
            12,
            "evt.bmgw.0302_resolved.ostrobards",
            "Cleared giant constrictors and predatory griffons from the Rednut River bend.",
        )
        self._apply_delta_safe(
            "faction.bm.newcombe_shire",
            10,
            "evt.bmgw.0302_resolved.shire",
            "Recovered lost Shire barge cargo from the Rednut snake burrows.",
        )
        return (
            "Both Huge Giant Constrictor Snakes lie still along the crimson-leaved mudbank, the venomous swarms scatter "
            "into the current, and the swooping griffon breaks off upriver. You salvage an overturned Shire barge chest "
            "(+26,000 party XP, +450 gp)!"
        )

    def site_ledger(self) -> dict[str, str]:
        return {
            "0610_greenton_sack": (
                "debriefed"
                if self.state.arc_debriefed
                else (
                    "warrant_sealed"
                    if self.state.slice1_warrant_sealed
                    else (
                        self.state.sack_market_outcome
                        if self.state.sack_market_outcome != "unresolved"
                        else ("briefed" if self.state.paddock_briefed else "unresolved")
                    )
                )
            ),
            "0409_strangeholms": self.state.strangeholms_0409_outcome,
            "0608_ashdown": self.state.ashdown_0608_outcome,
            "0804_stardell_falls": (
                "viz_pact_sealed"
                if self.state.stardell_viz_pact_sealed
                else (
                    "temple_visited"
                    if self.state.silvanus_temple_visited
                    else ("audience_held" if self.state.nilal_audience_held else "unresolved")
                )
            ),
            "0605_planar_fire_breach": self.state.breach_0605_outcome,
            "0302_rednut_snake_dens": self.state.rednut_0302_outcome,
        }
