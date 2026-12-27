"""Deterministic operations & state machine for Blackmarsh — Western Wilds & Oldan Hold (L6–11).

Covers all 9 locales from Robert S. Conley's *Blackmarsh* (CC BY 4.0,
``Blackmarsh_Ver_11.rtf.txt``) across two slices delivered together:
- Slice 1 — Pendar Rim & the Enchanted Lake (L6→L8, 80,000 party XP budget):
  ``0217`` Oldan Hold & Northern Company of Adventurers (Lord Mazardan hub, Viz trade,
  Annual Explorers' Banquet), ``0318`` Boar Hunting Valley, ``0211`` King Graptar's Pendar
  Base, ``0413`` Cruk's Kobolds & the Glowing Sword of Law, ``0415`` Three Nixie Sisters,
  ``0515`` Lake King's Reed Court.
- Slice 2 — Viz Forges, Gorge Ruins & Black Dragon Fen (L8→L11, 204,000 party XP budget;
  284,000 total):
  ``0105`` Daur Anthar (Gamli Norreshield's Viz-Forge & Earth Elemental guardian),
  ``0616`` Ruchill Burn Conclave (50-ft bridged Bright Empire gorge),
  ``0214`` Black Dragon Mother & Child Fen.

Epistemic & design locks:
- Closes 5 unwired rumors: ``rumor.bm.01`` (FALSE), ``rumor.bm.02`` (TRUE),
  ``rumor.bm.11`` (FALSE), ``rumor.bm.16`` (TRUE), ``rumor.bm.19`` (TRUE), plus ties
  directly into ``rumor.bm.07`` (partial: Lord Mazardan pays 200 gp/Viz via ``viz_economy.py``).
- Adds ``faction.bm.northern_company`` (High Captain Lord Mazardan, HQ 0217).
- Canonical ``0515`` daughters reference fixed from self-referential typo to ``0415``
  (``SOURCE_REVIEW.md`` L73); canonical settlement spelling ``Oldan Hold`` (L69).
- Zero downscaling of unmodified SRD 5.2 stat blocks; 100% combat/noncombat XP parity.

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
    activate_clock,
    advance_clocks_and_signals,
    initialize_travel_ledger,
    resolve_clock,
)
from adventure.viz_economy import (
    MAZARDAN_OFFER_GP,
    VIZ_CRAFT_VALUE_GP,
    VizLedger,
    grant_viz,
    sell_viz_to_mazardan,
    spend_viz_for_spell,
)
from srd.flight_rules import resolve_falling_damage

NatInt = Annotated[int, Field(strict=True, ge=0)]
StrictInt = Annotated[int, Field(strict=True)]
StrictBool = Annotated[bool, Field(strict=True)]
StrictStr = Annotated[str, Field(strict=True)]


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


# ---------------------------------------------------------------------------
# Canonical Locations, Hex Map, Factions, Rumors, Clocks & Travel Network
# ---------------------------------------------------------------------------

LOCATIONS_HEX: dict[str, str] = {
    "loc.bmww.oldan_hold_0217": "0217",
    "loc.bmww.boar_valley_0318": "0318",
    "loc.bmww.pendar_crags_0211": "0211",
    "loc.bmww.kobold_grove_0413": "0413",
    "loc.bmww.nixie_islands_0415": "0415",
    "loc.bmww.lake_king_court_0515": "0515",
    "loc.bmww.daur_anthar_0105": "0105",
    "loc.bmww.ruchill_burn_0616": "0616",
    "loc.bmww.black_dragon_fen_0214": "0214",
}

LOCATIONS_NAME: dict[str, str] = {
    "loc.bmww.oldan_hold_0217": "Oldan Hold & Northern Company Hall",
    "loc.bmww.boar_valley_0318": "White Mountain Boar Valley",
    "loc.bmww.pendar_crags_0211": "King Graptar's Pendar Crags",
    "loc.bmww.kobold_grove_0413": "Cruk's Grove & the Sword of Law",
    "loc.bmww.nixie_islands_0415": "The Three Sisters Islets",
    "loc.bmww.lake_king_court_0515": "The Lake King's Reed Court",
    "loc.bmww.daur_anthar_0105": "Daur Anthar (Gamli Norreshield's Viz-Forge)",
    "loc.bmww.ruchill_burn_0616": "Ruchill Burn Conclave (Bridged Gorge)",
    "loc.bmww.black_dragon_fen_0214": "Black Dragon Mother & Child Fen",
}

SLICE1_LOCATIONS: frozenset[str] = frozenset(
    {
        "loc.bmww.oldan_hold_0217",
        "loc.bmww.boar_valley_0318",
        "loc.bmww.pendar_crags_0211",
        "loc.bmww.kobold_grove_0413",
        "loc.bmww.nixie_islands_0415",
        "loc.bmww.lake_king_court_0515",
    }
)
SLICE2_LOCATIONS: frozenset[str] = frozenset(
    {
        "loc.bmww.daur_anthar_0105",
        "loc.bmww.ruchill_burn_0616",
        "loc.bmww.black_dragon_fen_0214",
    }
)
FORTIFIED_REST_LOCATIONS: frozenset[str] = frozenset(
    {
        "loc.bmww.oldan_hold_0217",
    }
)

NORTHERN_COMPANY_FACTION = FactionDefinition(
    id="faction.bm.northern_company",
    name="Northern Company of Adventurers (Oldan Hold)",
    source_anchor="0217 Oldan Hold (RTF L158–163); Rumor 7 (L133); Rumor 16 (L142)",
    headquarters_hex="0217",
    leader_name="Lord Mazardan",
    initial_reputation=5,
    allied_factions=("faction.bm.rangers", "faction.bm.viz_club"),
    opposed_factions=(),
    distinct_from=("faction.bm.viz_club", "faction.bm.greywood_court"),
)

WESTERN_WILDS_FACTIONS: dict[str, FactionDefinition] = {
    NORTHERN_COMPANY_FACTION.id: NORTHERN_COMPANY_FACTION,
    "faction.bm.rangers": BLACKMARSH_FACTIONS["faction.bm.rangers"],
    "faction.bm.viz_club": BLACKMARSH_FACTIONS["faction.bm.viz_club"],
    "faction.bm.greywood_court": BLACKMARSH_FACTIONS["faction.bm.greywood_court"],
}

WESTERN_WILDS_KNOWLEDGE: dict[str, KnowledgeDeclaration] = {
    k.id: k
    for k in (
        KnowledgeDeclaration(
            id="rumor.bm.01",
            source_anchor="Blackmarsh Rumor 1 (RTF L127, F); 0413 Cruk's Grove (L186–187)",
            canonical_truth="false",
            summary="False rumor claiming Strangeholms halflings uncovered a powerful sword of law.",
            related_factions=("faction.bm.northern_company", "faction.bm.rangers"),
        ),
        KnowledgeDeclaration(
            id="rumor.bm.02",
            source_anchor="Blackmarsh Rumor 2 (RTF L128, T); 0211 King Graptar (L154–155)",
            canonical_truth="true",
            summary="Goblins roam the Pendar Mountains under King Graptar the Stupendous.",
            related_factions=("faction.bm.northern_company", "faction.bm.rangers"),
        ),
        KnowledgeDeclaration(
            id="rumor.bm.11",
            source_anchor="Blackmarsh Rumor 11 (RTF L137, F); 0415 Three Sisters (L188–189)",
            canonical_truth="false",
            summary="False rumor claiming three beautiful maidens on the westernmost lake bestow treasure on those who please them.",
            related_factions=("faction.bm.northern_company", "faction.bm.rangers"),
        ),
        KnowledgeDeclaration(
            id="rumor.bm.16",
            source_anchor="Blackmarsh Rumor 16 (RTF L142, T); 0217 Oldan Hold (L158–163)",
            canonical_truth="true",
            summary="Lord Mazardan hosts a lavish annual Explorers' Banquet at Oldan Hold for proven adventurers.",
            related_factions=("faction.bm.northern_company", "faction.bm.viz_club"),
        ),
        KnowledgeDeclaration(
            id="rumor.bm.19",
            source_anchor="Blackmarsh Rumor 19 (RTF L145, T); 0616 Ruchill Burn (L202–203)",
            canonical_truth="true",
            summary="Bright Empire magic-users built conclaves south of the Black Marshes; dangerous ruins remain untouched.",
            related_factions=("faction.bm.northern_company", "faction.bm.viz_club"),
        ),
        KnowledgeDeclaration(
            id="fact.bmww.0217_mazardan_viz_rate",
            source_anchor="0217 Oldan Hold (RTF L158–163); Rumor 7 (L133, partially False)",
            canonical_truth="true",
            summary="Lord Mazardan pays 200 gp per Viz at Oldan Hold (not the rumored 1,000 gp) and commissions Bolzak Viz-alloy craft.",
            related_factions=("faction.bm.northern_company", "faction.bm.viz_club"),
        ),
        KnowledgeDeclaration(
            id="fact.bmww.0211_graptar_base",
            source_anchor="0211 King Graptar (RTF L154–155)",
            canonical_truth="true",
            summary="King Graptar moved 150 goblins and twelve hobgoblin guards into the Pendar Mountains to raid Newcombe halflings.",
            related_factions=("faction.bm.northern_company", "faction.bm.rangers"),
        ),
        KnowledgeDeclaration(
            id="fact.bmww.0413_sword_of_law",
            source_anchor="0413 Cruk's Kobolds (RTF L186–187)",
            canonical_truth="true",
            summary="High Chief Cruk's 190 kobolds worship an untouched glowing Sword of Law in the central forest grove north of the lake.",
            related_factions=("faction.bm.northern_company", "faction.bm.rangers"),
        ),
        KnowledgeDeclaration(
            id="fact.bmww.0415_nixie_rivalry",
            source_anchor="0415 Three Sisters (RTF L188–189); 0515 Lake King (L190–191); SOURCE_REVIEW.md L73",
            canonical_truth="true",
            summary="Three rival nixie sisters on the Three Sisters islets are the Lake King's quarreling daughters competing over charmed captives.",
            related_factions=("faction.bm.northern_company",),
        ),
        KnowledgeDeclaration(
            id="fact.bmww.0105_viz_metal_vein",
            source_anchor="0105 Daur Anthar (RTF L150–151)",
            canonical_truth="true",
            summary="Gamli Norreshield's abandoned forge at Daur Anthar holds a Viz-rich metal vein guarded by an ancient Earth Elemental vulnerable to Thunder.",
            related_factions=("faction.bm.northern_company", "faction.bm.viz_club"),
        ),
        KnowledgeDeclaration(
            id="fact.bmww.0616_ruchill_bridges",
            source_anchor="0616 Ruchill Burn Conclave (RTF L202–203)",
            canonical_truth="true",
            summary="Fifty-foot limestone cliffs along Ruchill Burn hide tiered Bright Empire Viz vaults linked by treacherous gorge bridges.",
            related_factions=("faction.bm.northern_company", "faction.bm.viz_club"),
        ),
        KnowledgeDeclaration(
            id="fact.bmww.0214_black_dragons",
            source_anchor="0214 Black Dragon Mother & Child (RTF L156–157)",
            canonical_truth="true",
            summary="An old black dragon mother and her young child feed on a slaughtered deer herd in an acid-scarred western meadow fen.",
            related_factions=("faction.bm.northern_company", "faction.bm.rangers"),
        ),
    )
}

WESTERN_WILDS_K3_CLOCKS: dict[str, AwayClockSpec] = {
    "clock.bm.0211.newcombe_raid": AwayClockSpec(
        clock_id="clock.bm.0211.newcombe_raid",
        label="King Graptar's Pendar Raid on Newcombe",
        source_anchor="0211 King Graptar (RTF L154–155): viewing Newcombe halflings as easy prey",
        trigger_mode="hook_triggered",
        deadline_rounds=ROUNDS_PER_DAY * 4,
        stage_thresholds_rounds=(ROUNDS_PER_DAY * 2, ROUNDS_PER_DAY * 3),
        stage_ids=("stage.0211.goblin_scouts_south", "stage.0211.newcombe_border_probed"),
    ),
    "clock.bm.0214.black_dragon_hunt": AwayClockSpec(
        clock_id="clock.bm.0214.black_dragon_hunt",
        label="Black Dragon Mother & Child Feeding Window",
        source_anchor="0214 Black Dragons (RTF L156–157): consuming deer carcasses in fen meadow",
        trigger_mode="hook_triggered",
        deadline_rounds=ROUNDS_PER_DAY * 3,
        stage_thresholds_rounds=(ROUNDS_PER_DAY * 2,),
        stage_ids=("stage.0214.deer_carcasses_stripped",),
    ),
}

WESTERN_WILDS_LARGE_FORCES: dict[str, tuple[int, str | None]] = {
    "force.bm.0211.graptar_horde": (163, "clock.bm.0211.newcombe_raid"),
    "force.bm.0413.cruk_kobolds": (197, None),
    "force.bm.0515.lake_king_court": (81, None),
}

# Travel network: (origin, destination) -> (rounds, charter_gp, hexes)
TRAVEL_MATRIX: dict[tuple[str, str], tuple[int, int, int]] = {
    # Slice 1 — Pendar Rim & the Enchanted Lake
    ("loc.bmww.oldan_hold_0217", "loc.bmww.boar_valley_0318"): (ROUNDS_PER_HOUR * 3, 0, 2),
    ("loc.bmww.boar_valley_0318", "loc.bmww.oldan_hold_0217"): (ROUNDS_PER_HOUR * 3, 0, 2),
    ("loc.bmww.oldan_hold_0217", "loc.bmww.nixie_islands_0415"): (ROUNDS_PER_HOUR * 5, 10, 3),
    ("loc.bmww.nixie_islands_0415", "loc.bmww.oldan_hold_0217"): (ROUNDS_PER_HOUR * 5, 0, 3),
    ("loc.bmww.nixie_islands_0415", "loc.bmww.lake_king_court_0515"): (ROUNDS_PER_HOUR * 2, 0, 1),
    ("loc.bmww.lake_king_court_0515", "loc.bmww.nixie_islands_0415"): (ROUNDS_PER_HOUR * 2, 0, 1),
    ("loc.bmww.lake_king_court_0515", "loc.bmww.oldan_hold_0217"): (ROUNDS_PER_HOUR * 6, 0, 4),
    ("loc.bmww.oldan_hold_0217", "loc.bmww.kobold_grove_0413"): (ROUNDS_PER_HOUR * 6, 0, 4),
    ("loc.bmww.kobold_grove_0413", "loc.bmww.oldan_hold_0217"): (ROUNDS_PER_HOUR * 6, 0, 4),
    ("loc.bmww.nixie_islands_0415", "loc.bmww.kobold_grove_0413"): (ROUNDS_PER_HOUR * 4, 0, 2),
    ("loc.bmww.kobold_grove_0413", "loc.bmww.nixie_islands_0415"): (ROUNDS_PER_HOUR * 4, 0, 2),
    ("loc.bmww.kobold_grove_0413", "loc.bmww.pendar_crags_0211"): (ROUNDS_PER_HOUR * 5, 0, 3),
    ("loc.bmww.pendar_crags_0211", "loc.bmww.kobold_grove_0413"): (ROUNDS_PER_HOUR * 5, 0, 3),
    ("loc.bmww.oldan_hold_0217", "loc.bmww.pendar_crags_0211"): (ROUNDS_PER_HOUR * 9, 0, 6),
    ("loc.bmww.pendar_crags_0211", "loc.bmww.oldan_hold_0217"): (ROUNDS_PER_HOUR * 9, 0, 6),
    # Slice 2 — Viz Forges, Gorge Ruins & Black Dragon Fen
    ("loc.bmww.oldan_hold_0217", "loc.bmww.ruchill_burn_0616"): (ROUNDS_PER_HOUR * 6, 0, 4),
    ("loc.bmww.ruchill_burn_0616", "loc.bmww.oldan_hold_0217"): (ROUNDS_PER_HOUR * 6, 0, 4),
    ("loc.bmww.lake_king_court_0515", "loc.bmww.ruchill_burn_0616"): (ROUNDS_PER_HOUR * 3, 0, 2),
    ("loc.bmww.ruchill_burn_0616", "loc.bmww.lake_king_court_0515"): (ROUNDS_PER_HOUR * 3, 0, 2),
    ("loc.bmww.oldan_hold_0217", "loc.bmww.black_dragon_fen_0214"): (ROUNDS_PER_HOUR * 5, 0, 3),
    ("loc.bmww.black_dragon_fen_0214", "loc.bmww.oldan_hold_0217"): (ROUNDS_PER_HOUR * 5, 0, 3),
    ("loc.bmww.kobold_grove_0413", "loc.bmww.black_dragon_fen_0214"): (ROUNDS_PER_HOUR * 4, 0, 2),
    ("loc.bmww.black_dragon_fen_0214", "loc.bmww.kobold_grove_0413"): (ROUNDS_PER_HOUR * 4, 0, 2),
    ("loc.bmww.pendar_crags_0211", "loc.bmww.daur_anthar_0105"): (ROUNDS_PER_HOUR * 9, 0, 6),
    ("loc.bmww.daur_anthar_0105", "loc.bmww.pendar_crags_0211"): (ROUNDS_PER_HOUR * 9, 0, 6),
    ("loc.bmww.oldan_hold_0217", "loc.bmww.daur_anthar_0105"): (ROUNDS_PER_HOUR * 12, 0, 12),
    ("loc.bmww.daur_anthar_0105", "loc.bmww.oldan_hold_0217"): (ROUNDS_PER_HOUR * 12, 0, 12),
    ("loc.bmww.black_dragon_fen_0214", "loc.bmww.daur_anthar_0105"): (ROUNDS_PER_HOUR * 10, 0, 9),
    ("loc.bmww.daur_anthar_0105", "loc.bmww.black_dragon_fen_0214"): (ROUNDS_PER_HOUR * 10, 0, 9),
}

WESTERN_WILDS_SUPPLY_CATALOG: dict[str, dict[str, Any]] = {
    "acid_ward_elixir": {
        "label": "Bolzak Acid-Ward Elixir",
        "base_gp": 110,
        "summary": "Alchemical limestone-salt tonic granting Acid Resistance in the next tactical battle.",
    },
    "thunder_chime_bomb": {
        "label": "Dwarven Thunder-Chime Bomb",
        "base_gp": 120,
        "summary": "Resonant Bolzak blast canister; shatters Earth Elementals via their vulnerability to thunder.",
    },
    "silvered_rope_pitons": {
        "label": "Ironmaster Gorge Pitons & Rope",
        "base_gp": 45,
        "summary": "Heavy Bolzak piton rig ensuring safe footing across Ruchill Burn's 50-ft gorge bridges.",
    },
    "fey_iron_bell": {
        "label": "Cold-Iron Fey Chime",
        "base_gp": 55,
        "summary": "Clear iron bell helping break Nixie & Lake King glamour across the western islets.",
    },
    "bolzak_trail_rations": {
        "label": "Bolzak Mountain Rations (4 days)",
        "base_gp": 10,
        "summary": "Smoked mountain mutton, hardtack, and dried apples (+4 travel ration days).",
    },
}

BOLZAK_VIZ_COMMISSIONS: dict[str, dict[str, Any]] = {
    "bolzak_acid_mantle": {
        "label": "Bolzak Viz-Treated Acid Mantle",
        "gp_value": 400,
        "summary": "Permanent mountain cloak infused with 100 gp/Viz credit; grants Acid Resistance on demand before dragon fights.",
    },
    "gamli_viz_alloy_edge": {
        "label": "Gamli-Style Viz-Alloy Edge (+1 Weapon Honing)",
        "gp_value": 300,
        "summary": "Dwarven Viz-alloy weapon honing (100 gp/Viz credit); permanently arms +1 Attack in Western Wilds battles.",
    },
}


# ---------------------------------------------------------------------------
# Durable State Model (Schema-13 Compatible)
# ---------------------------------------------------------------------------


class WesternWildsState(_Strict):
    """Complete deterministic state for Blackmarsh — Western Wilds & Oldan Hold (L6–11)."""

    schema_version: Literal[13] = 13
    slice_id: Literal["slice1", "slice2"] = "slice1"
    location_id: StrictStr = "loc.bmww.oldan_hold_0217"
    elapsed_rounds: NatInt = 0
    party_gp: NatInt = 900
    party_xp: NatInt = 0
    rations_days: NatInt = 10
    slice2_unlocked: StrictBool = False

    # 0217 Oldan Hold & Northern Company
    mazardan_briefed: StrictBool = False
    banquet_attended: StrictBool = False
    arc_debriefed: StrictBool = False
    viz_ledger: VizLedger = Field(default_factory=VizLedger)
    bolzak_commissions_owned: list[StrictStr] = Field(default_factory=list)

    # Supply stock & tactical prep buffs
    supply_stock: dict[StrictStr, NatInt] = Field(default_factory=dict)
    acid_resistance_armed: StrictBool = False
    thunder_bomb_armed: StrictBool = False
    viz_alloy_edge_armed: StrictBool = False

    # Slice 1 site progression
    boar_0318_outcome: Literal["unresolved", "trail_cleared", "herd_culled"] = "unresolved"
    pendar_0211_scouted: StrictBool = False
    pendar_0211_outcome: Literal["unresolved", "usurper_split", "graptar_slain"] = "unresolved"
    graptar_warhammer_owned: StrictBool = False
    kobold_0413_observed: StrictBool = False
    kobold_0413_outcome: Literal["unresolved", "grove_truce", "cruk_defeated"] = "unresolved"
    sword_of_law_blessing: StrictBool = False
    nixie_0415_surveyed: StrictBool = False
    nixie_0415_outcome: Literal["unresolved", "sisters_escorted", "sisters_defeated"] = "unresolved"
    lake_king_0515_audience: StrictBool = False
    lake_king_0515_outcome: Literal["unresolved", "reunion_accord", "lake_king_defeated"] = "unresolved"

    # Slice 2 site progression
    daur_0105_studied: StrictBool = False
    daur_0105_outcome: Literal["unresolved", "terran_accord", "guardian_slain"] = "unresolved"
    gamli_ingot_recovered: StrictBool = False
    ruchill_0616_surveyed: StrictBool = False
    ruchill_0616_crossed: StrictBool = False
    ruchill_0616_cross_method: StrictStr = ""
    ruchill_0616_outcome: Literal["unresolved", "stealth_vaulted", "bridge_cleared"] = "unresolved"
    dragon_0214_recon: StrictBool = False
    dragon_0214_outcome: Literal[
        "unresolved",
        "tribute_distracted",
        "young_slain",
        "adult_slain",
        "both_slain",
    ] = "unresolved"

    claimed_rewards: list[StrictStr] = Field(default_factory=list)
    k1_factions: FactionLedgerState
    k3_travel: TravelLedgerState


def _default_k1() -> FactionLedgerState:
    ledger = initialize_faction_ledger(
        WESTERN_WILDS_FACTIONS,
        WESTERN_WILDS_KNOWLEDGE,
        initially_known_factions={
            "faction.bm.northern_company",
            "faction.bm.rangers",
            "faction.bm.viz_club",
        },
    )
    # Rumors heard at Castle Blackmarsh / Oldan Hold roads on entry (never pre-verified!).
    for rid in ("rumor.bm.01", "rumor.bm.02", "rumor.bm.11", "rumor.bm.16", "rumor.bm.19"):
        hear_rumor(
            ledger,
            knowledge_id=rid,
            declarations=WESTERN_WILDS_KNOWLEDGE,
            heard_from="Oldan Hold caravan traders",
            current_round=0,
        )
    return ledger


def _default_k3() -> TravelLedgerState:
    return initialize_travel_ledger(
        clocks=WESTERN_WILDS_K3_CLOCKS,
        large_forces=WESTERN_WILDS_LARGE_FORCES,
        initial_rations_days=10,
        initial_water_days=10,
    )


class WesternWildsSession:
    """Deterministic operations runner for Western Wilds & Oldan Hold (L6–11)."""

    def __init__(
        self,
        *,
        state: WesternWildsState | None = None,
        slice_unlocked: int = 1,
    ) -> None:
        if state is not None:
            self.state = state
        else:
            unlocked = slice_unlocked >= 2
            self.state = WesternWildsState(
                slice_id="slice2" if unlocked else "slice1",
                slice2_unlocked=unlocked,
                k1_factions=_default_k1(),
                k3_travel=_default_k3(),
            )

    @classmethod
    def from_payload(cls, payload: dict[str, Any]) -> WesternWildsSession:
        state = WesternWildsState.model_validate(payload)
        return cls(state=state)

    def export_schema13_payload(self) -> dict[str, Any]:
        return self.state.model_dump(mode="python")

    def _claim_once(self, claim_id: str, *, xp: int = 0, gp: int = 0) -> bool:
        if claim_id in self.state.claimed_rewards:
            return False
        self.state.claimed_rewards.append(claim_id)
        if xp > 0:
            self.state.party_xp += xp
        if gp != 0:
            self.state.party_gp = max(0, self.state.party_gp + gp)
        return True

    def _adjust_standing(self, faction_id: str, delta: int, event_id: str, reason: str) -> None:
        if event_id in self.state.k1_factions.applied_events:
            return
        if faction_id not in WESTERN_WILDS_FACTIONS:
            return
        apply_standing_delta(
            self.state.k1_factions,
            faction_id=faction_id,
            delta=delta,
            event_id=event_id,
            current_round=self.state.elapsed_rounds,
            reason=reason,
            factions=WESTERN_WILDS_FACTIONS,
        )

    def _advance_time(self, rounds: int) -> list[str]:
        if rounds <= 0:
            return []
        self.state.elapsed_rounds += rounds
        transitions, _ = advance_clocks_and_signals(
            self.state.k3_travel,
            delta_rounds=rounds,
            new_current_round=self.state.elapsed_rounds,
            clock_specs=WESTERN_WILDS_K3_CLOCKS,
        )
        return transitions

    def slice1_deeds_completed(self) -> int:
        count = 0
        if self.state.boar_0318_outcome != "unresolved":
            count += 1
        if self.state.pendar_0211_outcome != "unresolved":
            count += 1
        if self.state.kobold_0413_outcome != "unresolved":
            count += 1
        if self.state.nixie_0415_outcome != "unresolved":
            count += 1
        if self.state.lake_king_0515_outcome != "unresolved":
            count += 1
        return count

    def northern_company_price(self, item_id: str) -> int:
        spec = WESTERN_WILDS_SUPPLY_CATALOG.get(item_id)
        if spec is None:
            raise ValueError(f"unknown_western_wilds_supply:{item_id}")
        return adjusted_service_cost_gp(
            self.state.k1_factions,
            "faction.bm.northern_company",
            int(spec["base_gp"]),
        )

    # -----------------------------------------------------------------------
    # Travel, Rest, Oldan Hold Market & Shared Viz Economy
    # -----------------------------------------------------------------------

    def available_destinations(self) -> list[tuple[str, int, int]]:
        origin = self.state.location_id
        allowed = SLICE1_LOCATIONS | (SLICE2_LOCATIONS if self.state.slice2_unlocked else frozenset())
        rows: list[tuple[str, int, int]] = []
        for (o, dest), (rounds, cost, _hexes) in TRAVEL_MATRIX.items():
            if o == origin and dest in allowed:
                rows.append((dest, rounds, cost))
        return rows

    def travel_to(self, destination: str) -> str:
        if destination not in LOCATIONS_HEX:
            raise ValueError(f"unknown_western_wilds_location:{destination}")
        if destination in SLICE2_LOCATIONS and not self.state.slice2_unlocked:
            raise ValueError("western_wilds_slice2_not_unlocked")
        key = (self.state.location_id, destination)
        if key not in TRAVEL_MATRIX:
            raise ValueError(f"no_direct_route:{self.state.location_id}->{destination}")
        rounds, charter_gp, hexes = TRAVEL_MATRIX[key]
        if self.state.party_gp < charter_gp:
            raise ValueError(f"insufficient_charter_gp:need={charter_gp},have={self.state.party_gp}")
        self.state.party_gp -= charter_gp
        if self.state.rations_days > 0 and rounds >= ROUNDS_PER_HOUR * 4:
            self.state.rations_days -= 1
            self.state.k3_travel.supplies.rations_days = self.state.rations_days
        self.state.location_id = destination
        self._advance_time(rounds)
        hrs = max(1, rounds // ROUNDS_PER_HOUR)
        fee_note = f" ({charter_gp} gp skiff passage)" if charter_gp > 0 else ""
        return (
            f"Traveled {hexes * 5} miles ({hrs} hr) to {LOCATIONS_NAME[destination]}{fee_note}."
        )

    def unlock_slice2(self) -> str:
        if self.state.slice2_unlocked:
            return "Deep-wilds routes to Daur Anthar, Ruchill Burn Gorge, and the Black Dragon Fen are already open."
        self.state.slice2_unlocked = True
        self.state.slice_id = "slice2"
        return (
            "Lord Mazardan unrolls Bolzak deep-wilds charts — Daur Anthar, Ruchill Burn Conclave, "
            "and the Black Dragon Fen are now reachable."
        )

    def short_rest(self) -> str:
        self._advance_time(ROUNDS_PER_SHORT_REST)
        return f"Completed a 1-hour Short Rest at {LOCATIONS_NAME[self.state.location_id]}."

    def long_rest(self) -> str:
        self._advance_time(ROUNDS_PER_LONG_REST)
        fortified = self.state.location_id in FORTIFIED_REST_LOCATIONS or (
            self.state.location_id == "loc.bmww.lake_king_court_0515"
            and self.state.lake_king_0515_outcome == "reunion_accord"
        )
        if not fortified and self.state.rations_days > 0:
            self.state.rations_days -= 1
            self.state.k3_travel.supplies.rations_days = self.state.rations_days
        kind = "Fortified Long Rest" if fortified else "Wilderness Camp Long Rest"
        return f"Completed an 8-hour {kind} at {LOCATIONS_NAME[self.state.location_id]}."

    def buy_supply(self, item_id: str) -> str:
        if self.state.location_id != "loc.bmww.oldan_hold_0217":
            raise ValueError("supplies_only_at_oldan_hold")
        price = self.northern_company_price(item_id)
        if self.state.party_gp < price:
            raise ValueError(f"insufficient_gp:need={price},have={self.state.party_gp}")
        self.state.party_gp -= price
        if item_id == "bolzak_trail_rations":
            self.state.rations_days += 4
            self.state.k3_travel.supplies.rations_days = self.state.rations_days
            return f"Purchased Bolzak Mountain Rations (+4 days) for {price} gp."
        self.state.supply_stock[item_id] = int(self.state.supply_stock.get(item_id, 0)) + 1
        return f"Purchased {WESTERN_WILDS_SUPPLY_CATALOG[item_id]['label']} for {price} gp."

    def sell_viz_at_oldan_hold(self, amount: int = 1) -> str:
        """Sell physical Viz directly to Lord Mazardan at 200 gp/Viz (Rumor 7 partial truth)."""
        if self.state.location_id != "loc.bmww.oldan_hold_0217":
            raise ValueError("viz_trade_only_at_oldan_hold")
        updated, gp_earned, note = sell_viz_to_mazardan(self.state.viz_ledger, amount=amount)
        self.state.viz_ledger = updated
        self.state.party_gp += gp_earned
        verify_knowledge(
            self.state.k1_factions,
            knowledge_id="fact.bmww.0217_mazardan_viz_rate",
            declarations=WESTERN_WILDS_KNOWLEDGE,
            evidence_note="Sold Viz directly to Lord Mazardan at 200 gp per Viz.",
            current_round=self.state.elapsed_rounds,
            witnessed=True,
        )
        self._adjust_standing(
            "faction.bm.northern_company",
            5,
            f"ww:viz_sale_{self.state.viz_ledger.sold_viz}",
            "Traded genuine Viz to Lord Mazardan's Oldan Hold factor",
        )
        return note

    def commission_bolzak_viz_item(self, item_id: str, viz_to_spend: int = 1) -> str:
        """Commission a Bolzak Dwarven Viz-alloy item using Viz (100 gp/Viz) + gold top-up."""
        if self.state.location_id != "loc.bmww.oldan_hold_0217":
            raise ValueError("viz_commission_only_at_oldan_hold")
        spec = BOLZAK_VIZ_COMMISSIONS.get(item_id)
        if spec is None:
            raise ValueError(f"unknown_bolzak_commission:{item_id}")
        if item_id in self.state.bolzak_commissions_owned:
            raise ValueError(f"bolzak_commission_already_owned:{item_id}")
        if viz_to_spend < 0:
            raise ValueError("negative_viz_spend")
        gp_val = int(spec["gp_value"])
        max_viz = (gp_val + VIZ_CRAFT_VALUE_GP - 1) // VIZ_CRAFT_VALUE_GP
        actual_viz = min(viz_to_spend, max_viz, self.state.viz_ledger.total_viz)
        gp_needed = max(0, gp_val - actual_viz * VIZ_CRAFT_VALUE_GP)
        if self.state.party_gp < gp_needed:
            raise ValueError(f"insufficient_gp:need={gp_needed},have={self.state.party_gp}")
        if actual_viz > 0:
            # Deduct Viz via VizLedger deterministic form drain.
            from adventure.viz_economy import _deduct_viz
            by_form = _deduct_viz(self.state.viz_ledger, actual_viz)
            self.state.viz_ledger = self.state.viz_ledger.model_copy(
                update={
                    "total_viz": self.state.viz_ledger.total_viz - actual_viz,
                    "by_form": by_form,
                    "spent_craft_viz": self.state.viz_ledger.spent_craft_viz + actual_viz,
                    "permanent_items": [*self.state.viz_ledger.permanent_items, item_id],
                }
            )
        self.state.party_gp -= gp_needed
        self.state.bolzak_commissions_owned.append(item_id)
        if item_id == "gamli_viz_alloy_edge":
            self.state.viz_alloy_edge_armed = True
        return (
            f"Bolzak Ironmasters forged {spec['label']} using {actual_viz} Viz "
            f"({actual_viz * VIZ_CRAFT_VALUE_GP} gp credit) + {gp_needed} gp."
        )

    def cast_slotless_viz_spell(self, spell_level: int = 1, spell_id: str = "shield") -> str:
        """Consume N Viz to cast a level-N spell without expending a spell slot (RTF L46)."""
        updated, cost = spend_viz_for_spell(
            self.state.viz_ledger,
            spell_level=spell_level,
            spell_id=spell_id,
        )
        self.state.viz_ledger = updated
        return f"Channelled {cost} Viz to cast {spell_id.replace('_', ' ').title()} (Level {spell_level}) slotlessly."

    def arm_acid_resistance(self) -> str:
        if self.state.acid_resistance_armed:
            return "Acid Resistance is already armed for the next tactical battle."
        if "bolzak_acid_mantle" in self.state.bolzak_commissions_owned:
            self.state.acid_resistance_armed = True
            return "Fastened the Bolzak Viz-Treated Acid Mantle — the party gains Acid Resistance in the next battle."
        qty = int(self.state.supply_stock.get("acid_ward_elixir", 0))
        if qty <= 0:
            raise ValueError("no_acid_ward_elixir_available")
        self.state.supply_stock["acid_ward_elixir"] = qty - 1
        self.state.acid_resistance_armed = True
        return "Shared Bolzak Acid-Ward Elixir — the party gains Acid Resistance in the next tactical battle."

    def arm_thunder_bomb(self) -> str:
        if self.state.thunder_bomb_armed:
            return "A Dwarven Thunder-Chime Bomb is already primed for the next battle."
        qty = int(self.state.supply_stock.get("thunder_chime_bomb", 0))
        if qty <= 0:
            raise ValueError("no_thunder_chime_bomb_available")
        self.state.supply_stock["thunder_chime_bomb"] = qty - 1
        self.state.thunder_bomb_armed = True
        return "Primed a Dwarven Thunder-Chime Bomb — opening Thunder blast deals doubled damage to Earth Elementals!"

    # -----------------------------------------------------------------------
    # Slice 1 Actions (0217, 0318, 0211, 0413, 0415, 0515)
    # -----------------------------------------------------------------------

    def brief_with_mazardan(self) -> str:
        if self.state.location_id != "loc.bmww.oldan_hold_0217":
            raise ValueError("must_be_at_oldan_hold")
        first = not self.state.mazardan_briefed
        self.state.mazardan_briefed = True
        verify_knowledge(
            self.state.k1_factions,
            knowledge_id="fact.bmww.0217_mazardan_viz_rate",
            declarations=WESTERN_WILDS_KNOWLEDGE,
            evidence_note="Lord Mazardan confirmed Oldan Hold pays 200 gp per Viz, not 1,000 gp.",
            current_round=self.state.elapsed_rounds,
            witnessed=True,
        )
        if first:
            self._claim_once("ww:0217_mazardan_brief", xp=2000)
            self._adjust_standing(
                "faction.bm.northern_company",
                5,
                "ww:0217_mazardan_brief_rep",
                "Registered with Lord Mazardan and the Northern Company of Adventurers",
            )
            return (
                "Lord Mazardan clarifies his true rate (200 gp per Viz, never 1,000 gp) and marks "
                "Boar Valley, King Graptar's Pendar Crags, Cruk's forest grove, and the western lake "
                "on your survey parchment (+2,000 XP). Complete two western deeds to earn an invitation "
                "to the Annual Explorers' Banquet."
            )
        return "Lord Mazardan reviews your western survey notes and invites proven explorers to the Annual Banquet."

    def resolve_boar_valley_0318(
        self,
        *,
        approach: Literal["trail_bypass", "combat_victory"],
    ) -> str:
        if self.state.location_id != "loc.bmww.boar_valley_0318":
            raise ValueError("must_be_at_boar_valley_0318")
        if self.state.boar_0318_outcome != "unresolved":
            return f"White Mountain Boar Valley is already resolved ({self.state.boar_0318_outcome})."
        self.state.boar_0318_outcome = "trail_cleared" if approach == "trail_bypass" else "herd_culled"
        self._claim_once("ww:0318_boar_valley_clear", xp=12000, gp=200)
        self._adjust_standing(
            "faction.bm.northern_company",
            10,
            "ww:0318_boar_bounty_rep",
            "Cleared White Mountain boar hazard for Oldan Hold hunters",
        )
        if approach == "trail_bypass":
            return (
                "Mapped high shale game-trails and smoked tusker wallows so Oldan Hold hunters can bypass "
                "the aggressive Giant Boar herd safely (+12,000 XP, +200 gp hunter bounty, +10 Northern Company)."
            )
        return (
            "Culled the charging White Mountain Alpha Tusker and Giant Boar herd on the snowy slopes, "
            "reopening the timber valley for Oldan Hold hunters (+12,000 XP, +200 gp bounty, +10 Northern Company)."
        )

    def scout_pendar_0211(self) -> str:
        if self.state.location_id != "loc.bmww.pendar_crags_0211":
            raise ValueError("must_be_at_pendar_0211")
        if self.state.pendar_0211_scouted:
            return "King Graptar's Pendar palisades and twelve hobgoblin guards are already charted."
        self.state.pendar_0211_scouted = True
        verify_knowledge(
            self.state.k1_factions,
            knowledge_id="rumor.bm.02",
            declarations=WESTERN_WILDS_KNOWLEDGE,
            evidence_note="Verified 150 goblins and 12 hobgoblin guards camped under King Graptar in the Pendar Mountains.",
            current_round=self.state.elapsed_rounds,
            witnessed=True,
        )
        verify_knowledge(
            self.state.k1_factions,
            knowledge_id="fact.bmww.0211_graptar_base",
            declarations=WESTERN_WILDS_KNOWLEDGE,
            evidence_note="King Graptar's Pendar warband prepares raids against the Halflings of Newcombe.",
            current_round=self.state.elapsed_rounds,
            witnessed=True,
        )
        if self.state.k3_travel.clocks["clock.bm.0211.newcombe_raid"].status == "dormant":
            activate_clock(
                self.state.k3_travel,
                "clock.bm.0211.newcombe_raid",
                current_round=self.state.elapsed_rounds,
            )
        self._claim_once("ww:0211_scout", xp=4000)
        return (
            "Verified Rumor 2 (TRUE): King Graptar the Stupendous holds the Pendar crags with 150 goblins "
            "and 12 hobgoblin bodyguards guarding him against usurpers, eyeing Newcombe's farms (+4,000 XP)."
        )

    def resolve_pendar_0211(
        self,
        *,
        approach: Literal["usurper_split", "combat_victory"],
    ) -> str:
        if self.state.location_id != "loc.bmww.pendar_crags_0211":
            raise ValueError("must_be_at_pendar_0211")
        if self.state.pendar_0211_outcome != "unresolved":
            return f"King Graptar's Pendar base is already resolved ({self.state.pendar_0211_outcome})."
        if approach == "usurper_split" and not self.state.pendar_0211_scouted:
            raise ValueError("scout_pendar_0211_first")
        if not self.state.pendar_0211_scouted:
            self.scout_pendar_0211()
        self.state.pendar_0211_outcome = "usurper_split" if approach == "usurper_split" else "graptar_slain"
        if approach == "combat_victory":
            self.state.graptar_warhammer_owned = True
            self.state.viz_alloy_edge_armed = True
        self._claim_once("ww:0211_resolved", xp=16000, gp=250)
        clock = self.state.k3_travel.clocks["clock.bm.0211.newcombe_raid"]
        if clock.status == "active":
            resolve_clock(self.state.k3_travel, "clock.bm.0211.newcombe_raid", outcome=self.state.pendar_0211_outcome)
        force = self.state.k3_travel.large_forces["force.bm.0211.graptar_horde"]
        force.resolved = True
        force.outcome = self.state.pendar_0211_outcome
        self._adjust_standing("faction.bm.northern_company", 15, "ww:0211_nc_rep", "Broke King Graptar's Pendar warband")
        self._adjust_standing("faction.bm.rangers", 10, "ww:0211_rng_rep", "Saved Newcombe halflings from Pendar raids")
        if approach == "usurper_split":
            return (
                "Planted forged war-tallies among Graptar's twelve jealous hobgoblin guards and burned the crag "
                "ration stores, fracturing the 150-goblin host before it could march on Newcombe "
                "(+16,000 XP, +250 gp salvage, +15 Northern Company, +10 Rangers)."
            )
        return (
            "Struck down King Graptar the Stupendous and his iron-helmed guard vanguard on the shale ridge, "
            "scattering the Pendar goblins and claiming Graptar's +1 Warhammer (+16,000 XP, +250 gp, +1 Warhammer)."
        )

    def observe_kobold_grove_0413(self) -> str:
        if self.state.location_id != "loc.bmww.kobold_grove_0413":
            raise ValueError("must_be_at_kobold_grove_0413")
        if self.state.kobold_0413_observed:
            return "Cruk's forest grove and the glowing Sword of Law are already documented."
        self.state.kobold_0413_observed = True
        refute_rumor(
            self.state.k1_factions,
            knowledge_id="rumor.bm.01",
            declarations=WESTERN_WILDS_KNOWLEDGE,
            evidence_note="The glowing Sword of Law stands untouched in Cruk's kobold forest grove, not in Strangeholms.",
            current_round=self.state.elapsed_rounds,
            witnesses=("High Chief Cruk",),
        )
        verify_knowledge(
            self.state.k1_factions,
            knowledge_id="fact.bmww.0413_sword_of_law",
            declarations=WESTERN_WILDS_KNOWLEDGE,
            evidence_note="190 kobolds led by High Chief Cruk and six sub-chiefs worship the lethal glowing Sword of Law.",
            current_round=self.state.elapsed_rounds,
            witnessed=True,
        )
        self._claim_once("ww:0413_observe", xp=4000)
        return (
            "Refuted Rumor 1 (FALSE): no Strangeholms halfling holds the Sword of Law—it stands upright in "
            "Cruk's central forest grove, where its lethal lawful ward slew the kobolds who touched it a century ago (+4,000 XP)."
        )

    def resolve_kobold_grove_0413(
        self,
        *,
        approach: Literal["grove_truce", "combat_victory"],
    ) -> str:
        if self.state.location_id != "loc.bmww.kobold_grove_0413":
            raise ValueError("must_be_at_kobold_grove_0413")
        if self.state.kobold_0413_outcome != "unresolved":
            return f"Cruk's Kobold Grove is already resolved ({self.state.kobold_0413_outcome})."
        if not self.state.kobold_0413_observed:
            self.observe_kobold_grove_0413()
        self.state.kobold_0413_outcome = "grove_truce" if approach == "grove_truce" else "cruk_defeated"
        self.state.sword_of_law_blessing = True
        self._claim_once("ww:0413_resolved", xp=12000)
        force = self.state.k3_travel.large_forces["force.bm.0413.cruk_kobolds"]
        force.resolved = True
        force.outcome = self.state.kobold_0413_outcome
        self._adjust_standing("faction.bm.northern_company", 10, "ww:0413_nc_rep", "Charted the Sword of Law grove")
        if approach == "grove_truce":
            return (
                "Spoke an honest oath beside the mossy glade without seizing the lethal hilt; High Chief Cruk "
                "agrees to keep his tribe clear of Oldan Hold caravans, and the Sword of Law answers with a steady "
                "radiant ward (+12,000 XP, Sword of Law Blessing)."
            )
        return (
            "Defeated High Chief Cruk and his sub-chief guard around the clearing, securing the forest trail "
            "while leaving the lethal Sword of Law undisturbed in its stone (+12,000 XP, Sword of Law Blessing)."
        )

    def survey_nixie_islands_0415(self) -> str:
        if self.state.location_id != "loc.bmww.nixie_islands_0415":
            raise ValueError("must_be_at_nixie_islands_0415")
        if self.state.nixie_0415_surveyed:
            return "The Three Sisters' rivalry and Rumor 11 refutation are already recorded."
        self.state.nixie_0415_surveyed = True
        refute_rumor(
            self.state.k1_factions,
            knowledge_id="rumor.bm.11",
            declarations=WESTERN_WILDS_KNOWLEDGE,
            evidence_note="The three nixie sisters do not bestow treasure; they charm mortal captives in a sibling rivalry.",
            current_round=self.state.elapsed_rounds,
            witnesses=("Three Nixie Sisters",),
        )
        verify_knowledge(
            self.state.k1_factions,
            knowledge_id="fact.bmww.0415_nixie_rivalry",
            declarations=WESTERN_WILDS_KNOWLEDGE,
            evidence_note="The three rival nixie sisters on the Three Sisters islets are the Lake King's daughters.",
            current_round=self.state.elapsed_rounds,
            witnessed=True,
        )
        self._claim_once("ww:0415_survey", xp=4000)
        return (
            "Refuted Rumor 11 (FALSE): the three misty-lake maidens are rival nixie sisters using Charm "
            "to collect handsome captives—not bestow treasure—and each gladly plots against her siblings (+4,000 XP)."
        )

    def resolve_nixie_islands_0415(
        self,
        *,
        approach: Literal["sisters_escorted", "combat_victory"],
    ) -> str:
        if self.state.location_id != "loc.bmww.nixie_islands_0415":
            raise ValueError("must_be_at_nixie_islands_0415")
        if self.state.nixie_0415_outcome != "unresolved":
            return f"The Three Sisters islets are already resolved ({self.state.nixie_0415_outcome})."
        if not self.state.nixie_0415_surveyed:
            self.survey_nixie_islands_0415()
        self.state.nixie_0415_outcome = "sisters_escorted" if approach == "sisters_escorted" else "sisters_defeated"
        self._claim_once("ww:0415_resolved", xp=10000)
        if approach == "sisters_escorted":
            bell_used = int(self.state.supply_stock.get("fey_iron_bell", 0)) > 0
            bell_note = " Your Cold-Iron Fey Chime shatters their stray charm-whispers cleanly." if bell_used else ""
            return (
                "Played each sister's vanity against the others and guided all three quarreling nixies "
                f"into a reed barge bound for their father's court (+10,000 XP).{bell_note}"
            )
        return (
            "Broke the Three Nixie Sisters' watery glamour in combat and freed their charmed travelers "
            "from the willow pavilions (+10,000 XP)."
        )

    def audience_lake_king_0515(self) -> str:
        if self.state.location_id != "loc.bmww.lake_king_court_0515":
            raise ValueError("must_be_at_lake_king_0515")
        self.state.lake_king_0515_audience = True
        verify_knowledge(
            self.state.k1_factions,
            knowledge_id="fact.bmww.0415_nixie_rivalry",
            declarations=WESTERN_WILDS_KNOWLEDGE,
            evidence_note="The Lake King confirmed his quarreling daughters dwell on the Three Sisters islets.",
            current_round=self.state.elapsed_rounds,
            witnessed=True,
        )
        return (
            "The antler-crowned Lake King promises to release every mortal captive in his reed court "
            "and gift deep-spring Viz if you bring his three quarreling daughters home from the Three Sisters islets."
        )

    def resolve_lake_king_0515(
        self,
        *,
        approach: Literal["reunion_accord", "combat_victory"],
    ) -> str:
        if self.state.location_id != "loc.bmww.lake_king_court_0515":
            raise ValueError("must_be_at_lake_king_0515")
        if self.state.lake_king_0515_outcome != "unresolved":
            return f"The Lake King's Reed Court is already resolved ({self.state.lake_king_0515_outcome})."
        if approach == "reunion_accord" and self.state.nixie_0415_outcome != "sisters_escorted":
            raise ValueError("escort_three_sisters_0415_first")
        self.state.lake_king_0515_audience = True
        self.state.lake_king_0515_outcome = "reunion_accord" if approach == "reunion_accord" else "lake_king_defeated"
        self._claim_once("ww:0515_resolved", xp=10000)
        self.state.viz_ledger, added_viz = grant_viz(
            self.state.viz_ledger,
            source_id="viz:bmww:0515_lake_king_spring",
            amount=2,
            form="spring_water",
        )
        force = self.state.k3_travel.large_forces["force.bm.0515.lake_king_court"]
        force.resolved = True
        force.outcome = self.state.lake_king_0515_outcome
        self._adjust_standing("faction.bm.northern_company", 10, "ww:0515_nc_rep", "Freed captives from the western lake")
        if approach == "reunion_accord":
            return (
                "Reunited the three quarreling daughters with the Lake King; he keeps his word, releasing every "
                f"captive traveler and presenting {added_viz} flasks of Spring-Water Viz (+10,000 XP, +{added_viz} Viz)."
            )
        return (
            "Besting the Lake King and his court guard forces the eighty nixies beneath the reeds, freeing the "
            f"captives and claiming {added_viz} flasks of Spring-Water Viz (+10,000 XP, +{added_viz} Viz)."
        )

    def attend_explorers_banquet_0217(self) -> str:
        """Verify Rumor 16 (TRUE), debrief Slice 1, and unlock Slice 2 at Oldan Hold."""
        if self.state.location_id != "loc.bmww.oldan_hold_0217":
            raise ValueError("must_be_at_oldan_hold")
        if self.state.banquet_attended:
            return "You have already been honored at Lord Mazardan's Annual Explorers' Banquet."
        if self.slice1_deeds_completed() < 2:
            raise ValueError("need_two_western_deeds_for_banquet")
        self.state.banquet_attended = True
        self.state.slice2_unlocked = True
        self.state.slice_id = "slice2"
        verify_knowledge(
            self.state.k1_factions,
            knowledge_id="rumor.bm.16",
            declarations=WESTERN_WILDS_KNOWLEDGE,
            evidence_note="Invited to and attended Lord Mazardan's lavish Annual Explorers' Banquet at Oldan Hold.",
            current_round=self.state.elapsed_rounds,
            witnessed=True,
        )
        self._claim_once("ww:0217_explorers_banquet", xp=6000, gp=200)
        self._adjust_standing(
            "faction.bm.northern_company",
            15,
            "ww:0217_banquet_rep",
            "Inducted as honored guests at Oldan Hold's Annual Explorers' Banquet",
        )
        self._adjust_standing(
            "faction.bm.viz_club",
            10,
            "ww:0217_banquet_vc_rep",
            "Explorers' Banquet tales carried east to Castle Blackmarsh's Viz Club",
        )
        return (
            "Verified Rumor 16 (TRUE): Lord Mazardan welcomes your party to the lavish Annual Explorers' "
            "Banquet in Oldan Hold's Company Hall (+6,000 XP, +200 gp patron purse, +15 Northern Company). "
            "Deep-wilds routes to Daur Anthar, Ruchill Burn Gorge, and the Black Dragon Fen are now unlocked!"
        )

    # -----------------------------------------------------------------------
    # Slice 2 Actions (0105, 0616, 0214, Final Chronicle)
    # -----------------------------------------------------------------------

    def study_daur_anthar_0105(self) -> str:
        if self.state.location_id != "loc.bmww.daur_anthar_0105":
            raise ValueError("must_be_at_daur_anthar_0105")
        if self.state.daur_0105_studied:
            return "Gamli Norreshield's Viz-metallurgy tablets are already transcribed."
        self.state.daur_0105_studied = True
        verify_knowledge(
            self.state.k1_factions,
            knowledge_id="fact.bmww.0105_viz_metal_vein",
            declarations=WESTERN_WILDS_KNOWLEDGE,
            evidence_note="Gamli Norreshield's tablets document the Viz-metal vein and warn that the Earth Elemental guardian shatters under Thunder.",
            current_round=self.state.elapsed_rounds,
            witnessed=True,
        )
        self._claim_once("ww:0105_study", xp=10000)
        return (
            "Transcribed Ironmaster Gamli Norreshield's Viz-metallurgy tablets: the bound Earth Elemental "
            "glides silently through stone walls but suffers doubled damage from Thunder (+10,000 XP)."
        )

    def resolve_daur_anthar_0105(
        self,
        *,
        approach: Literal["terran_accord", "combat_victory"],
    ) -> str:
        if self.state.location_id != "loc.bmww.daur_anthar_0105":
            raise ValueError("must_be_at_daur_anthar_0105")
        if self.state.daur_0105_outcome != "unresolved":
            return f"Daur Anthar's Viz-Forge is already resolved ({self.state.daur_0105_outcome})."
        if approach == "terran_accord" and not self.state.daur_0105_studied:
            raise ValueError("study_daur_anthar_tablets_first")
        if not self.state.daur_0105_studied:
            self.study_daur_anthar_0105()
        self.state.daur_0105_outcome = "terran_accord" if approach == "terran_accord" else "guardian_slain"
        self.state.gamli_ingot_recovered = True
        self._claim_once("ww:0105_resolved", xp=50000)
        self.state.viz_ledger, added_viz = grant_viz(
            self.state.viz_ledger,
            source_id="viz:bmww:0105_daur_anthar_vein",
            amount=4,
            form="iridescent_rock",
        )
        self._adjust_standing("faction.bm.northern_company", 20, "ww:0105_nc_rep", "Recovered Gamli Norreshield's Viz-alloy vein")
        self._adjust_standing("faction.bm.viz_club", 10, "ww:0105_vc_rep", "Logged Daur Anthar Viz metallurgy")
        if approach == "terran_accord":
            return (
                "Presented Lord Mazardan's Bolzak Ironmaster seal in Terran beside the cold anvil; the ancient "
                f"Earth Elemental steps aside, yielding Gamli's Viz-alloy ingots and {added_viz} Iridescent-Rock Viz "
                "(+50,000 XP, +4 Viz)."
            )
        return (
            "Shattered the Viz-veined Earth Elemental colossus and secured Ironmaster Gamli Norreshield's "
            f"abandoned anvil-pit, harvesting {added_viz} Iridescent-Rock Viz and pure Viz-alloy ingots (+50,000 XP, +4 Viz)."
        )

    def survey_ruchill_burn_0616(self) -> str:
        if self.state.location_id != "loc.bmww.ruchill_burn_0616":
            raise ValueError("must_be_at_ruchill_burn_0616")
        if self.state.ruchill_0616_surveyed:
            return "Ruchill Burn's 50-ft bridged gorge and Rumor 19 verification are already logged."
        self.state.ruchill_0616_surveyed = True
        verify_knowledge(
            self.state.k1_factions,
            knowledge_id="rumor.bm.19",
            declarations=WESTERN_WILDS_KNOWLEDGE,
            evidence_note="Verified untouched Bright Empire wizard conclave vaults spanning the 50-ft Ruchill Burn gorge.",
            current_round=self.state.elapsed_rounds,
            witnessed=True,
        )
        verify_knowledge(
            self.state.k1_factions,
            knowledge_id="fact.bmww.0616_ruchill_bridges",
            declarations=WESTERN_WILDS_KNOWLEDGE,
            evidence_note="Multi-level gorge chambers span both limestone walls with several frost-split unsafe bridges.",
            current_round=self.state.elapsed_rounds,
            witnessed=True,
        )
        self._claim_once("ww:0616_survey", xp=10000)
        return (
            "Verified Rumor 19 (TRUE): honeycombed Bright Empire wizard chambers line Ruchill Burn's 50-ft "
            "limestone gorge with untouched cliff-vein Viz vaults—and several frost-cracked bridges (+10,000 XP)."
        )

    def cross_ruchill_gorge_0616(
        self,
        *,
        has_flight: bool = False,
        has_feather_fall: bool = False,
        best_athletics_or_acrobatics: int = 5,
        roll_d20: int = 12,
    ) -> tuple[str, int]:
        """Deterministic 50-ft gorge bridge crossing using SRD 5.2 Falling (p. 182)."""
        if self.state.location_id != "loc.bmww.ruchill_burn_0616":
            raise ValueError("must_be_at_ruchill_burn_0616")
        if not self.state.ruchill_0616_surveyed:
            self.survey_ruchill_burn_0616()
        if self.state.ruchill_0616_crossed:
            return (
                f"Guide-ropes are already anchored across Ruchill Burn Gorge ({self.state.ruchill_0616_cross_method}).",
                0,
            )
        has_pitons = int(self.state.supply_stock.get("silvered_rope_pitons", 0)) > 0
        if has_flight:
            self.state.ruchill_0616_crossed = True
            self.state.ruchill_0616_cross_method = "aerial_flight"
            return ("Crossed the 50-ft Ruchill Burn chasm effortlessly on wing/flight magic, anchoring lines to the lower vault.", 0)
        if has_pitons:
            self.state.ruchill_0616_crossed = True
            self.state.ruchill_0616_cross_method = "bolzak_pitons"
            return ("Drove Bolzak Ironmaster pitons across the sound limestone arches, bypassing every rotten span cleanly.", 0)
        total = int(roll_d20) + int(best_athletics_or_acrobatics)
        if total >= 14:
            self.state.ruchill_0616_crossed = True
            self.state.ruchill_0616_cross_method = "athletics_span"
            return (f"Picked across the frost-cracked limestone spans cleanly (check {total} vs DC 14), reaching the intact Viz vault.", 0)
        # Failed crossing: 50-ft gorge fall = 5d6 Bludgeoning (0 if Feather Fall active) via srd/flight_rules.py
        import random
        from srd.dice import Dice
        fall_dmg = 0 if has_feather_fall else resolve_falling_damage(50, Dice(random.Random(616)))
        self.state.ruchill_0616_crossed = True
        self.state.ruchill_0616_cross_method = "feather_fall_save" if has_feather_fall else "gorge_slip_recovered"
        if has_feather_fall:
            return ("A frost-cracked span collapses — Feather Fall drifts your party safely across to the lower ledge (0 damage).", 0)
        return (
            f"A rotten Bright Empire bridge buckles (check {total} vs DC 14)! Ropes check the 50-ft drop into "
            f"Ruchill Burn for {fall_dmg} Bludgeoning falling damage before you haul up onto the vault ledge.",
            fall_dmg,
        )

    def resolve_ruchill_burn_0616(
        self,
        *,
        approach: Literal["stealth_vaulted", "combat_victory"],
    ) -> str:
        if self.state.location_id != "loc.bmww.ruchill_burn_0616":
            raise ValueError("must_be_at_ruchill_burn_0616")
        if not self.state.ruchill_0616_crossed:
            raise ValueError("cross_ruchill_gorge_0616_first")
        if self.state.ruchill_0616_outcome != "unresolved":
            return f"Ruchill Burn Conclave vault is already cleared ({self.state.ruchill_0616_outcome})."
        self.state.ruchill_0616_outcome = "stealth_vaulted" if approach == "stealth_vaulted" else "bridge_cleared"
        self._claim_once("ww:0616_resolved", xp=50000)
        self.state.viz_ledger, added_viz = grant_viz(
            self.state.viz_ledger,
            source_id="viz:bmww:0616_ruchill_cliff_vein",
            amount=4,
            form="iridescent_rock",
        )
        self._adjust_standing("faction.bm.northern_company", 15, "ww:0616_nc_rep", "Charted untouched Ruchill Burn Viz vaults")
        self._adjust_standing("faction.bm.viz_club", 15, "ww:0616_vc_rep", "Recovered Bright Empire conclave codex")
        if approach == "stealth_vaulted":
            return (
                "Picked the corroded bronze vault seals quietly beneath the gorge eaves, extracting "
                f"{added_viz} Iridescent-Rock Viz and an untouched Bright Empire conclave codex (+50,000 XP, +4 Viz)."
            )
        return (
            "Cleared the stone guardian and cliff gargoyles along the 50-ft gorge bridge, claiming "
            f"{added_viz} Iridescent-Rock Viz and the Bright Empire conclave codex (+50,000 XP, +4 Viz)."
        )

    def recon_black_dragon_fen_0214(self) -> str:
        if self.state.location_id != "loc.bmww.black_dragon_fen_0214":
            raise ValueError("must_be_at_black_dragon_fen_0214")
        if self.state.dragon_0214_recon:
            return "The acid-scarred meadow fen and both Black Dragons are already scouted."
        self.state.dragon_0214_recon = True
        verify_knowledge(
            self.state.k1_factions,
            knowledge_id="fact.bmww.0214_black_dragons",
            declarations=WESTERN_WILDS_KNOWLEDGE,
            evidence_note="Adult Black Dragon mother (CR 14) and Young Black Dragon child (CR 7) feed over slaughtered deer.",
            current_round=self.state.elapsed_rounds,
            witnessed=True,
        )
        if self.state.k3_travel.clocks["clock.bm.0214.black_dragon_hunt"].status == "dormant":
            activate_clock(
                self.state.k3_travel,
                "clock.bm.0214.black_dragon_hunt",
                current_round=self.state.elapsed_rounds,
            )
        self._claim_once("ww:0214_recon", xp=10000)
        return (
            "From the windward reeds you confirm both an Adult Black Dragon mother and her Young child "
            "feasting on a slaughtered deer herd—acid-eaten peat warns to arm Acid Resistance before closing (+10,000 XP)."
        )

    def resolve_black_dragon_fen_0214(
        self,
        *,
        approach: Literal[
            "tribute_distracted",
            "young_victory",
            "adult_victory",
            "both_victory",
        ],
    ) -> str:
        if self.state.location_id != "loc.bmww.black_dragon_fen_0214":
            raise ValueError("must_be_at_black_dragon_fen_0214")
        if approach == "tribute_distracted":
            if not self.state.dragon_0214_recon:
                raise ValueError("recon_black_dragon_fen_0214_first")
            if self.state.party_gp < 250:
                raise ValueError("insufficient_gp:need=250")
            self.state.party_gp -= 250
        if not self.state.dragon_0214_recon:
            self.recon_black_dragon_fen_0214()

        outcome_map = {
            "tribute_distracted": "tribute_distracted",
            "young_victory": "young_slain",
            "adult_victory": "adult_slain",
            "both_victory": "both_slain",
        }
        new_outcome = outcome_map[approach]
        # Allow upgrading an earlier resolution (e.g., young_slain -> adult_slain -> both_slain).
        self.state.dragon_0214_outcome = new_outcome  # type: ignore[assignment]
        self._claim_once("ww:0214_resolved", xp=60000, gp=1000)
        clock = self.state.k3_travel.clocks["clock.bm.0214.black_dragon_hunt"]
        if clock.status == "active":
            resolve_clock(self.state.k3_travel, "clock.bm.0214.black_dragon_hunt", outcome=new_outcome)
        self._adjust_standing("faction.bm.northern_company", 20, "ww:0214_nc_rep", "Resolved the Black Dragon Fen threat")
        self._adjust_standing("faction.bm.rangers", 15, "ww:0214_rng_rep", "Secured the western fen marches")
        if approach == "tribute_distracted":
            return (
                "Laid down 250 gp of Bolzak trade silver on the windward hummock and parleyed in Draconic while "
                "recovering 1,000 gp in swallowed Bright Empire relics from the outer fen—steering both black dragons "
                "away from Oldan Hold's caravan roads (+60,000 XP, +1,000 gp relics)."
            )
        if approach == "young_victory":
            return (
                "Lured the Young Black Dragon clear of the deer carcasses and brought it down before "
                "the adult mother withdrew into the deep fens, yielding 1,000 gp of acid-pitted relics (+60,000 XP, +1,000 gp)."
            )
        if approach == "adult_victory":
            return (
                "Slew the Adult Black Dragon Mother amid hissing lines of swamp acid, driving her young "
                "beyond the White Mountains and recovering 1,000 gp of ancient hoard silver (+60,000 XP, +1,000 gp)."
            )
        return (
            "Overcame both the Adult Black Dragon Mother and her Young in an apex swamp battle, "
            "securing the entire western fen and claiming 1,000 gp of ancient Bright Empire hoard (+60,000 XP, +1,000 gp)."
        )

    def complete_arc_debrief_0217(self) -> str:
        if self.state.location_id != "loc.bmww.oldan_hold_0217":
            raise ValueError("must_be_at_oldan_hold")
        if self.state.arc_debriefed:
            return "Lord Mazardan has already sealed your Western Wilds & Oldan Hold Chronicle."
        if (
            self.state.daur_0105_outcome == "unresolved"
            and self.state.ruchill_0616_outcome == "unresolved"
            and self.state.dragon_0214_outcome == "unresolved"
        ):
            raise ValueError("complete_at_least_one_slice2_expedition_first")
        self.state.arc_debriefed = True
        self._claim_once("ww:0217_arc_debrief", xp=14000, gp=500)
        self._adjust_standing(
            "faction.bm.northern_company",
            25,
            "ww:0217_grand_chronicle_nc",
            "Completed the Western Wilds & Oldan Hold grand expedition",
        )
        self._adjust_standing(
            "faction.bm.rangers",
            15,
            "ww:0217_grand_chronicle_rng",
            "Secured Blackmarsh's entire western frontier",
        )
        return (
            "Lord Mazardan seals your Western Wilds & Oldan Hold Chronicle in the Northern Company vault "
            "and awards a 500 gp Bolzak Ironmaster dividend (+14,000 XP, +500 gp, +25 Northern Company)."
        )
