"""Deterministic operations & state machine for Blackmarsh — Dragon Alliances & the Mountain (L10–12).

Covers all 5 hexes / 6 playable sites from Robert S. Conley's *Blackmarsh*
(CC BY 4.0, ``Blackmarsh_Ver_11.rtf.txt``) across two slices delivered together:
- Slice 1 — Ashes of the Dragonbone (L10→L11, 84,000 party XP budget):
  ``1506`` Ethanfeld Dragonbone Trailhead (staging & debrief hub),
  ``1902`` Scytheback's Ruined Settlement & Abandoned Silver Mines,
  ``2105`` Scytheback, Dakack & Their Young (with cross-arc ties to ``1807`` Raven HQ
  and ``1706`` Fallen Young Red Dragon).
- Slice 2 — The Mountain That Fell (L11→L12, 60,000 party XP budget; 144,000 total):
  ``1307`` Naomi's Island (Sorceress Naomi Mu9 + Dryads),
  ``1309`` Mountain That Fell Cliff Perimeter & Flyer Slopes,
  ``1309`` Wizard's Southwest Isle (Wizard of the Isle Mu18/Archmage + Cee-Three,
  with cross-arc tie to ``2416`` Sapphire Enchantress).

Epistemic & design locks:
- ``rumor.bm.06`` (Wizard riddle lets visitors stay on 1309): FALSE (strictly cannot be
  verified true; explicitly refuted at 1309 by Cee-Three).
- ``1902`` canonical dragon reference: ``2105`` (per ``SOURCE_REVIEW.md`` L67).
- Zero downscaling of unmodified SRD 5.2 Red Dragons (Young CR 10, Adult CR 17, Ancient CR 24),
  Wyvern, Chimera, Manticore, Gargoyle, Pegasus, Dryad, Archmage, and Shield Guardian.
- No mandatory Ancient Red Dragon slaying finale (``BM24_RECONCILIATION.md`` L166).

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
from srd.flight_rules import resolve_perimeter_ascent

NatInt = Annotated[int, Field(strict=True, ge=0)]
StrictInt = Annotated[int, Field(strict=True)]
StrictBool = Annotated[bool, Field(strict=True)]
StrictStr = Annotated[str, Field(strict=True)]


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


# ---------------------------------------------------------------------------
# Canonical Locations, Hex Map, Rumors, Clocks & Travel Network
# ---------------------------------------------------------------------------

LOCATIONS_HEX: dict[str, str] = {
    "loc.bmdm.ethanfeld_1506": "1506",
    "loc.bmdm.ruined_settlement_1902": "1902",
    "loc.bmdm.scytheback_caverns_2105": "2105",
    "loc.bmdm.naomis_island_1307": "1307",
    "loc.bmdm.mountain_slopes_1309": "1309",
    "loc.bmdm.wizards_isle_1309": "1309",
}

LOCATIONS_NAME: dict[str, str] = {
    "loc.bmdm.ethanfeld_1506": "Ethanfeld Trailhead",
    "loc.bmdm.ruined_settlement_1902": "Scytheback's Ruined Settlement & Silver Mines",
    "loc.bmdm.scytheback_caverns_2105": "Dragonbone Caverns",
    "loc.bmdm.naomis_island_1307": "Naomi's Island",
    "loc.bmdm.mountain_slopes_1309": "The Mountain That Fell — Slopes",
    "loc.bmdm.wizards_isle_1309": "Wizard's Southwest Isle",
}

SLICE1_LOCATIONS: frozenset[str] = frozenset(
    {
        "loc.bmdm.ethanfeld_1506",
        "loc.bmdm.ruined_settlement_1902",
        "loc.bmdm.scytheback_caverns_2105",
    }
)
SLICE2_LOCATIONS: frozenset[str] = frozenset(
    {
        "loc.bmdm.naomis_island_1307",
        "loc.bmdm.mountain_slopes_1309",
        "loc.bmdm.wizards_isle_1309",
    }
)
FORTIFIED_REST_LOCATIONS: frozenset[str] = frozenset(
    {
        "loc.bmdm.ethanfeld_1506",
        "loc.bmdm.naomis_island_1307",
    }
)

DRAGON_MOUNTAIN_FACTIONS: dict[str, FactionDefinition] = {
    fid: BLACKMARSH_FACTIONS[fid]
    for fid in (
        "faction.bm.ostrobards",
        "faction.bm.rangers",
        "faction.bm.raven",
        "faction.bm.greywood_court",
        "faction.bm.azure_court",
        "faction.bm.viz_club",
    )
}

DRAGON_MOUNTAIN_KNOWLEDGE: dict[str, KnowledgeDeclaration] = {
    k.id: k
    for k in (
        KnowledgeDeclaration(
            id="rumor.bm.06",
            source_anchor="Blackmarsh Rumor 6 (RTF L132, F); 1309 Wizard of the Isle (L314–317)",
            canonical_truth="false",
            summary="False rumor claiming the Wizard of the Isle lets anyone who stumps him with a riddle stay on The Mountain That Fell.",
            related_factions=("faction.bm.viz_club", "faction.bm.rangers"),
        ),
        KnowledgeDeclaration(
            id="fact.bmdm.1902_silver_veins",
            source_anchor="1902 Scytheback's Ruined Settlement (RTF L357–358); SOURCE_REVIEW.md L67",
            canonical_truth="true",
            summary="Scytheback burned out the northern Ostrobard silver settlement decades ago, leaving abandoned mines and a Raven courier drop.",
            related_factions=("faction.bm.ostrobards", "faction.bm.raven"),
        ),
        KnowledgeDeclaration(
            id="fact.bmdm.2105_brood_ledger",
            source_anchor="2105 Scytheback, Dakack & Their Young (RTF L367–370); 1807 (L351); 1706 (L347)",
            canonical_truth="true",
            summary="Ancient red dragon Scytheback, adult mate Dakack, and their remaining sub-adult young lair in Dragonbone Caverns, using the Brotherhood of the Raven as expendable pawns.",
            related_factions=("faction.bm.ostrobards", "faction.bm.raven", "faction.bm.rangers"),
        ),
        KnowledgeDeclaration(
            id="fact.bmdm.1307_naomi_history",
            source_anchor="1307 Naomi's Island (RTF L310–311)",
            canonical_truth="true",
            summary="Sorceress Naomi guards an unspoiled Smoking Bay island with dryads after being spurned centuries ago by the Wizard of the Isle.",
            related_factions=("faction.bm.viz_club", "faction.bm.azure_court"),
        ),
        KnowledgeDeclaration(
            id="fact.bmdm.1309_mountain_viz_and_ward",
            source_anchor="1309 The Mountain That Fell & Wizard of the Isle (RTF L38–42, L312–317, L349)",
            canonical_truth="true",
            summary="The beachless viz-rich slopes of The Mountain That Fell teem with flyers and volcanic stone; the Wizard and his golden construct Cee-Three apprehend intruders and escort them off the isle.",
            related_factions=("faction.bm.viz_club", "faction.bm.rangers", "faction.bm.azure_court"),
        ),
    )
}

DRAGON_MOUNTAIN_K3_CLOCKS: dict[str, AwayClockSpec] = {
    "clock.bm.2105.raven_tribute_envoy": AwayClockSpec(
        clock_id="clock.bm.2105.raven_tribute_envoy",
        label="Raven Envoy Tribute March",
        source_anchor="2105 / 1807 Raven-Dragon Alliance (RTF L351–354, L367–370)",
        trigger_mode="hook_triggered",
        deadline_rounds=ROUNDS_PER_DAY * 4,
        stage_thresholds_rounds=(ROUNDS_PER_DAY * 2,),
        stage_ids=("stage.2105.envoy_at_ridge",),
    ),
    "clock.bm.1309.summit_roc_patrol": AwayClockSpec(
        clock_id="clock.bm.1309.summit_roc_patrol",
        label="Summit Roc & Flyer Sweep",
        source_anchor="1309 Mountain That Fell Flyers (RTF L312–313)",
        trigger_mode="hook_triggered",
        deadline_rounds=ROUNDS_PER_DAY * 2,
        stage_thresholds_rounds=(ROUNDS_PER_DAY,),
        stage_ids=("stage.1309.rocs_circling",),
    ),
}

# Travel network: (origin, destination) -> (rounds, charter_gp, hexes)
TRAVEL_MATRIX: dict[tuple[str, str], tuple[int, int, int]] = {
    # Slice 1 — Dragonbone Peaks overland
    ("loc.bmdm.ethanfeld_1506", "loc.bmdm.ruined_settlement_1902"): (ROUNDS_PER_HOUR * 8, 0, 5),
    ("loc.bmdm.ruined_settlement_1902", "loc.bmdm.ethanfeld_1506"): (ROUNDS_PER_HOUR * 8, 0, 5),
    ("loc.bmdm.ruined_settlement_1902", "loc.bmdm.scytheback_caverns_2105"): (ROUNDS_PER_HOUR * 6, 0, 4),
    ("loc.bmdm.scytheback_caverns_2105", "loc.bmdm.ruined_settlement_1902"): (ROUNDS_PER_HOUR * 6, 0, 4),
    ("loc.bmdm.ethanfeld_1506", "loc.bmdm.scytheback_caverns_2105"): (ROUNDS_PER_HOUR * 10, 0, 6),
    ("loc.bmdm.scytheback_caverns_2105", "loc.bmdm.ethanfeld_1506"): (ROUNDS_PER_HOUR * 10, 0, 6),
    # Slice 2 — Smoking Bay island crossings
    ("loc.bmdm.ethanfeld_1506", "loc.bmdm.naomis_island_1307"): (ROUNDS_PER_HOUR * 6, 15, 3),
    ("loc.bmdm.naomis_island_1307", "loc.bmdm.ethanfeld_1506"): (ROUNDS_PER_HOUR * 6, 0, 3),
    ("loc.bmdm.naomis_island_1307", "loc.bmdm.mountain_slopes_1309"): (ROUNDS_PER_HOUR * 4, 10, 2),
    ("loc.bmdm.mountain_slopes_1309", "loc.bmdm.naomis_island_1307"): (ROUNDS_PER_HOUR * 4, 0, 2),
    ("loc.bmdm.ethanfeld_1506", "loc.bmdm.mountain_slopes_1309"): (ROUNDS_PER_HOUR * 8, 20, 4),
    ("loc.bmdm.mountain_slopes_1309", "loc.bmdm.ethanfeld_1506"): (ROUNDS_PER_HOUR * 8, 0, 4),
    ("loc.bmdm.mountain_slopes_1309", "loc.bmdm.wizards_isle_1309"): (ROUNDS_PER_HOUR * 2, 0, 1),
    ("loc.bmdm.wizards_isle_1309", "loc.bmdm.mountain_slopes_1309"): (ROUNDS_PER_HOUR * 2, 0, 1),
    ("loc.bmdm.wizards_isle_1309", "loc.bmdm.ethanfeld_1506"): (ROUNDS_PER_HOUR * 6, 0, 4),
    ("loc.bmdm.wizards_isle_1309", "loc.bmdm.naomis_island_1307"): (ROUNDS_PER_HOUR * 4, 0, 2),
}

DRAGON_MOUNTAIN_SUPPLY_CATALOG: dict[str, dict[str, Any]] = {
    "fire_resistance_draught": {
        "label": "Fire-Resistance Draught",
        "base_gp": 120,
        "summary": "Alchemical dragonbane tonic; drink before combat for Fire Resistance against Breath & Rend.",
    },
    "silvered_anchor_bolts": {
        "label": "Silvered Anchor-Bolts",
        "base_gp": 100,
        "summary": "Weighted Dragonbone bolts; arms +1 attack bonus against draconic & flying foes.",
    },
    "cliff_piton_kit": {
        "label": "Cliff Piton & Anchor-Rope Kit",
        "base_gp": 45,
        "summary": "Iron pitons and hemp rope granting +4 on beachless basalt cliff ascents.",
    },
    "smoke_ward_incense": {
        "label": "Smoke-Ward Incense",
        "base_gp": 60,
        "summary": "Herbal ward aiding composure against dryad charm and glade glamour on Naomi's Island.",
    },
    "dragonbane_rations": {
        "label": "Dragonbane Trail Rations (4 days)",
        "base_gp": 10,
        "summary": "Smoked Ethanfeld river fish and hardtack (+4 travel ration days).",
    },
}


# ---------------------------------------------------------------------------
# Durable State Model (Schema-13 Compatible)
# ---------------------------------------------------------------------------


class DragonMountainState(_Strict):
    """Complete deterministic state for Blackmarsh — Dragon Alliances & the Mountain (L10–12)."""

    schema_version: Literal[13] = 13
    slice_id: Literal["slice1", "slice2"] = "slice1"
    location_id: StrictStr = "loc.bmdm.ethanfeld_1506"
    elapsed_rounds: NatInt = 0
    party_gp: NatInt = 1500
    party_xp: NatInt = 0
    rations_days: NatInt = 12
    viz_collected: NatInt = 0
    slice2_unlocked: StrictBool = False

    # 1506 Staging & Preparation
    ingwold_briefed: StrictBool = False
    supply_stock: dict[str, NatInt] = Field(
        default_factory=lambda: {
            "fire_resistance_draught": 0,
            "silvered_anchor_bolts": 0,
            "cliff_piton_kit": 0,
            "smoke_ward_incense": 0,
        }
    )
    fire_resistance_armed: StrictBool = False
    anchor_bolts_armed: StrictBool = False
    dragon_scale_ward_owned: StrictBool = False

    # Cross-arc intelligence flags synced from campaign K1 ledger
    raven_cipher_known: StrictBool = False       # fact.bm.1807.scytheback_cipher
    fallen_dragon_known: StrictBool = False      # fact.bmo.1706_dragon_carcass
    sapphire_bond_known: StrictBool = False      # fact.bmsb.sapphire_wizard_bond

    # 1902 Ruined Settlement & Silver Mines
    ruins_1902_surveyed: StrictBool = False
    silver_mines_1902_outcome: Literal["unresolved", "stealth_reclaimed", "combat_cleared"] = "unresolved"

    # 2105 Scytheback, Dakack & Brood
    caverns_2105_scouted: StrictBool = False
    alliance_2105_outcome: Literal[
        "unresolved",
        "raven_pact_broken",
        "tribute_parley",
        "young_dragon_slain",
        "dakack_slain",
        "scytheback_slain",
    ] = "unresolved"
    slice1_debriefed: StrictBool = False

    # 1307 Naomi's Island
    naomi_1307_outcome: Literal["unresolved", "parley_accord", "combat_cleared"] = "unresolved"
    naomi_tide_chart_owned: StrictBool = False

    # 1309 Mountain That Fell Slopes & Wizard's Isle
    slopes_1309_ascended: StrictBool = False
    slopes_1309_ascent_method: StrictStr = ""
    pegasus_ledge_visited: StrictBool = False
    viz_ledge_1309_outcome: Literal["unresolved", "stealth_harvested", "combat_cleared"] = "unresolved"
    riddle_06_refuted: StrictBool = False
    wizard_1309_outcome: Literal["unresolved", "escort_accord", "defiance_victory"] = "unresolved"
    cee_three_escort_count: NatInt = 0
    guardian_scroll_owned: StrictBool = False
    arc_debriefed: StrictBool = False

    # Once-only claims, K1/K3 ledgers & log
    claimed_rewards: list[StrictStr] = Field(default_factory=list)
    active_encounter_id: StrictStr | None = None
    k1_factions: FactionLedgerState = Field(default_factory=FactionLedgerState)
    k3_travel: TravelLedgerState = Field(default_factory=TravelLedgerState)
    log: list[StrictStr] = Field(default_factory=list)


# ---------------------------------------------------------------------------
# Deterministic Session Controller
# ---------------------------------------------------------------------------


class DragonMountainSession:
    """Pure deterministic state machine for all 6 Dragon Alliances & the Mountain sites."""

    def __init__(self, state: DragonMountainState | None = None, *, slice_unlocked: int = 1) -> None:
        if state is None:
            k1 = initialize_faction_ledger(
                DRAGON_MOUNTAIN_FACTIONS,
                DRAGON_MOUNTAIN_KNOWLEDGE,
                initially_known_factions={"faction.bm.ostrobards", "faction.bm.rangers", "faction.bm.raven"},
            )
            hear_rumor(
                k1,
                knowledge_id="rumor.bm.06",
                heard_from="Ethanfeld river-traders",
                current_round=0,
                declarations=DRAGON_MOUNTAIN_KNOWLEDGE,
            )
            k3 = initialize_travel_ledger(
                clocks=DRAGON_MOUNTAIN_K3_CLOCKS,
                initial_rations_days=12,
                initial_water_days=12,
            )
            unlocked = int(slice_unlocked) >= 2
            state = DragonMountainState(
                slice_id="slice2" if unlocked else "slice1",
                slice2_unlocked=unlocked,
                k1_factions=k1,
                k3_travel=k3,
            )
        self.state = state

    def export_schema13_payload(self) -> dict[str, Any]:
        return self.state.model_dump(mode="python")

    @classmethod
    def from_payload(cls, data: dict[str, Any]) -> DragonMountainSession:
        return cls(state=DragonMountainState.model_validate(data))

    def available_destinations(self) -> list[tuple[str, int, int]]:
        """Return reachable `(destination, duration_rounds, charter_gp)` legs from the current hex."""
        out: list[tuple[str, int, int]] = []
        for (origin, dest), (rounds, charter_gp, _hexes) in TRAVEL_MATRIX.items():
            if origin != self.state.location_id:
                continue
            if dest in SLICE2_LOCATIONS and not self.state.slice2_unlocked:
                continue
            if dest == "loc.bmdm.wizards_isle_1309" and not self.state.slopes_1309_ascended:
                continue
            out.append((dest, rounds, charter_gp))
        return out

    def site_status_summary(self) -> dict[str, str]:
        return {
            "1506_ethanfeld": "debriefed" if self.state.arc_debriefed else ("slice1_reported" if self.state.slice1_debriefed else ("briefed" if self.state.ingwold_briefed else "staging")),
            "1902_silver_mines": self.state.silver_mines_1902_outcome,
            "2105_scytheback": self.state.alliance_2105_outcome,
            "1307_naomi_island": self.state.naomi_1307_outcome,
            "1309_slopes_viz": self.state.viz_ledge_1309_outcome if self.state.slopes_1309_ascended else "perimeter_unscaled",
            "1309_wizards_isle": self.state.wizard_1309_outcome,
        }

    def _claim_once(self, claim_id: str, *, xp: int = 0, gp: int = 0, viz: int = 0) -> bool:
        if claim_id in self.state.claimed_rewards:
            return False
        self.state.claimed_rewards.append(claim_id)
        self.state.party_xp += max(0, int(xp))
        self.state.party_gp += max(0, int(gp))
        self.state.viz_collected += max(0, int(viz))
        return True

    def _standing_delta(self, faction_id: str, delta: int, event_id: str, reason: str) -> None:
        if event_id in self.state.k1_factions.applied_events:
            return
        if faction_id not in DRAGON_MOUNTAIN_FACTIONS:
            return
        apply_standing_delta(
            self.state.k1_factions,
            faction_id=faction_id,
            delta=delta,
            event_id=event_id,
            current_round=self.state.elapsed_rounds,
            reason=reason,
            factions=DRAGON_MOUNTAIN_FACTIONS,
        )

    def _advance_time(self, rounds: int) -> None:
        if rounds <= 0:
            return
        self.state.elapsed_rounds += int(rounds)
        advance_clocks_and_signals(
            self.state.k3_travel,
            delta_rounds=int(rounds),
            new_current_round=self.state.elapsed_rounds,
            clock_specs=DRAGON_MOUNTAIN_K3_CLOCKS,
        )

    def _note(self, message: str) -> str:
        self.state.log.append(message)
        return message

    def ostrobard_price(self, item_id: str) -> int:
        base = int(DRAGON_MOUNTAIN_SUPPLY_CATALOG[item_id]["base_gp"])
        return adjusted_service_cost_gp(self.state.k1_factions, "faction.bm.ostrobards", base)

    def sync_cross_arc_facts(
        self,
        *,
        raven_cipher_known: bool = False,
        fallen_dragon_known: bool = False,
        sapphire_bond_known: bool = False,
    ) -> None:
        if raven_cipher_known:
            self.state.raven_cipher_known = True
        if fallen_dragon_known:
            self.state.fallen_dragon_known = True
        if sapphire_bond_known:
            self.state.sapphire_bond_known = True

    # -- Travel & Rest ------------------------------------------------------

    def unlock_slice2(self) -> str:
        if not self.state.slice2_unlocked:
            self.state.slice2_unlocked = True
            self.state.slice_id = "slice2"
            return self._note(
                "Smoking Bay sea-charts unlocked: Naomi's Island and The Mountain That Fell are now charted."
            )
        return self._note("The Mountain That Fell charts are already open.")

    def travel_to(self, destination: str) -> str:
        if destination not in LOCATIONS_HEX:
            raise ValueError(f"unknown_dragon_mountain_location:{destination}")
        if destination == self.state.location_id:
            return self._note(f"Already at {LOCATIONS_NAME.get(destination, destination)}.")
        if destination in SLICE2_LOCATIONS and not self.state.slice2_unlocked:
            self.state.slice2_unlocked = True
            self.state.slice_id = "slice2"
        if destination == "loc.bmdm.wizards_isle_1309" and not self.state.slopes_1309_ascended:
            raise ValueError("must_ascend_1309_perimeter_first")
        leg = TRAVEL_MATRIX.get((self.state.location_id, destination))
        if leg is None:
            raise ValueError(f"no_dragon_mountain_route:{self.state.location_id}->{destination}")
        rounds, charter_gp, _hexes = leg
        if charter_gp > 0:
            if self.state.party_gp < charter_gp:
                raise ValueError(f"insufficient_gp:{charter_gp}")
            self.state.party_gp -= charter_gp
        days = max(1, rounds // ROUNDS_PER_DAY) if rounds >= ROUNDS_PER_HOUR * 6 else 0
        if days > 0 and self.state.rations_days > 0:
            self.state.rations_days = max(0, self.state.rations_days - days)
            self.state.k3_travel.supplies.rations_days = self.state.rations_days
        self._advance_time(rounds)
        self.state.location_id = destination
        cost_note = f" ({charter_gp} gp skiff charter)" if charter_gp else ""
        return self._note(f"Traveled to {LOCATIONS_NAME.get(destination, destination)}{cost_note}.")

    def short_rest(self) -> str:
        self._advance_time(ROUNDS_PER_SHORT_REST)
        return self._note("Short Rest completed (1 hour); Hit Dice and short-rest features refreshed.")

    def long_rest(self) -> str:
        if self.state.location_id not in FORTIFIED_REST_LOCATIONS:
            raise ValueError("long_rest_requires_fortified_haven")
        if self.state.location_id == "loc.bmdm.naomis_island_1307" and self.state.naomi_1307_outcome == "unresolved":
            raise ValueError("naomi_island_not_yet_peaceful")
        self._advance_time(ROUNDS_PER_LONG_REST)
        return self._note(
            f"Long Rest completed at {LOCATIONS_NAME.get(self.state.location_id, 'camp')} (8 hours); HP and slots restored."
        )

    # -- 1506 Ethanfeld Staging & Supplies ----------------------------------

    def buy_supply(self, item_id: str) -> str:
        if self.state.location_id != "loc.bmdm.ethanfeld_1506":
            raise ValueError("supply_requires_ethanfeld_1506")
        if item_id not in DRAGON_MOUNTAIN_SUPPLY_CATALOG:
            raise ValueError(f"unknown_dragon_mountain_supply:{item_id}")
        cost = self.ostrobard_price(item_id)
        if self.state.party_gp < cost:
            raise ValueError(f"insufficient_gp:{cost}")
        self.state.party_gp -= cost
        if item_id == "dragonbane_rations":
            self.state.rations_days += 4
            self.state.k3_travel.supplies.rations_days = self.state.rations_days
        else:
            self.state.supply_stock[item_id] = int(self.state.supply_stock.get(item_id, 0)) + 1
        label = DRAGON_MOUNTAIN_SUPPLY_CATALOG[item_id]["label"]
        return self._note(f"Purchased {label} at Ethanfeld for {cost} gp.")

    def arm_fire_resistance(self) -> str:
        if self.state.fire_resistance_armed:
            return self._note("Fire-Resistance Draught / Dragon-Scale Ward is already active for the next battle.")
        if self.state.dragon_scale_ward_owned:
            self.state.fire_resistance_armed = True
            return self._note(
                "Invoked Scytheback's Dragon-Scale Ward — the party gains Fire Resistance for the next tactical fight!"
            )
        qty = int(self.state.supply_stock.get("fire_resistance_draught", 0))
        if qty <= 0:
            raise ValueError("no_fire_resistance_draught_in_stock")
        self.state.supply_stock["fire_resistance_draught"] = qty - 1
        self.state.fire_resistance_armed = True
        return self._note(
            "Uncorked Fire-Resistance Draughts — the party gains Fire Resistance against Fire Breath & Rend in the next battle!"
        )

    def arm_anchor_bolts(self) -> str:
        if self.state.anchor_bolts_armed:
            return self._note("Silvered Anchor-Bolts are already armed for the next battle.")
        qty = int(self.state.supply_stock.get("silvered_anchor_bolts", 0))
        if qty <= 0:
            raise ValueError("no_silvered_anchor_bolts_in_stock")
        self.state.supply_stock["silvered_anchor_bolts"] = qty - 1
        self.state.anchor_bolts_armed = True
        return self._note(
            "Loaded Silvered Anchor-Bolts (+1 attack bonus vs draconic & flying foes in the next battle)."
        )

    def brief_with_ingwold(self) -> str:
        if self.state.location_id != "loc.bmdm.ethanfeld_1506":
            raise ValueError("requires_ethanfeld_1506")
        if self.state.ingwold_briefed:
            return self._note("Lord Ingwold reviews the Dragonbone markers again: burned silver ruins north, sulfur vents east.")
        self.state.ingwold_briefed = True
        hooks = []
        if self.state.fallen_dragon_known:
            hooks.append("your foothills fallen-dragon survey")
        if self.state.raven_cipher_known:
            hooks.append("your Raven-Scytheback cipher")
        bonus_note = (
            f" Recognizing {' and '.join(hooks)}, Ingwold adds a complimentary Fire-Resistance Draught."
            if hooks
            else ""
        )
        if hooks:
            self.state.supply_stock["fire_resistance_draught"] = (
                int(self.state.supply_stock.get("fire_resistance_draught", 0)) + 1
            )
        return self._note(
            f"Lord Ingwold briefs the expedition on the burned silver mines and Scytheback's Dragonbone caverns.{bonus_note}"
        )

    # -- 1902 Scytheback's Ruined Settlement & Silver Mines -----------------

    def survey_ruins_1902(self) -> str:
        if self.state.location_id != "loc.bmdm.ruined_settlement_1902":
            raise ValueError("requires_ruined_settlement_1902")
        if self.state.ruins_1902_surveyed:
            return self._note("The ash ruins and Raven courier satchel have already been cataloged.")
        self.state.ruins_1902_surveyed = True
        self._claim_once("reward.bmdm.1902_survey", xp=10_000)
        verify_knowledge(
            self.state.k1_factions,
            knowledge_id="fact.bmdm.1902_silver_veins",
            evidence_note="Vitrified Ostrobard beams, abandoned silver adits, and a Raven dispatch naming Scytheback at 2105.",
            current_round=self.state.elapsed_rounds,
            declarations=DRAGON_MOUNTAIN_KNOWLEDGE,
            witnessed=True,
        )
        self.state.raven_cipher_known = True
        if self.state.k3_travel.clocks["clock.bm.2105.raven_tribute_envoy"].status == "dormant":
            activate_clock(
                self.state.k3_travel,
                clock_id="clock.bm.2105.raven_tribute_envoy",
                current_round=self.state.elapsed_rounds,
            )
        return self._note(
            "Surveyed the charred silver ruins (+10,000 party XP): confirmed intact silver veins and seized a fresh "
            "Raven courier dispatch bound for Scytheback's Dragonbone caverns."
        )

    def reclaim_silver_mines_1902(self, *, approach: Literal["stealth_piton", "combat_victory"]) -> str:
        if self.state.location_id != "loc.bmdm.ruined_settlement_1902":
            raise ValueError("requires_ruined_settlement_1902")
        if self.state.silver_mines_1902_outcome != "unresolved":
            return self._note("The abandoned silver shafts are already secured.")
        if approach == "stealth_piton":
            pitons = int(self.state.supply_stock.get("cliff_piton_kit", 0))
            if pitons <= 0 and not self.state.ruins_1902_surveyed:
                raise ValueError("stealth_mining_requires_survey_or_piton_kit")
            self.state.silver_mines_1902_outcome = "stealth_reclaimed"
            self._claim_once("reward.bmdm.1902_silver_shaft", xp=22_000, gp=600)
            self._standing_delta("faction.bm.ostrobards", 12, "evt.bmdm.1902_silver", "Recovered 1902 silver assay and bullion")
            return self._note(
                "Slipped beneath the nesting wyvern and manticore along timbered adits, hauling out 600 gp of "
                "Ostrobard silver bullion and sealed mine assays (+22,000 party XP, +12 Ostrobard standing)."
            )
        self.state.silver_mines_1902_outcome = "combat_cleared"
        self._claim_once("reward.bmdm.1902_silver_shaft", xp=22_000, gp=600)
        self._standing_delta("faction.bm.ostrobards", 15, "evt.bmdm.1902_silver", "Cleared 1902 Wyvern and Manticore nest")
        return self._note(
            "Drove off the Wyvern and Manticore over the slag heaps, reclaiming the silver vaults "
            "(+22,000 party XP, +600 gp bullion, +15 Ostrobard standing)."
        )

    # -- 2105 Scytheback, Dakack & Brood ------------------------------------

    def scout_caverns_2105(self) -> str:
        if self.state.location_id != "loc.bmdm.scytheback_caverns_2105":
            raise ValueError("requires_scytheback_caverns_2105")
        if self.state.caverns_2105_scouted:
            return self._note("The Dragonbone outer gallery and Raven watch-banners are already mapped.")
        self.state.caverns_2105_scouted = True
        self._claim_once("reward.bmdm.2105_perimeter", xp=12_000)
        verify_knowledge(
            self.state.k1_factions,
            knowledge_id="fact.bmdm.2105_brood_ledger",
            evidence_note="Observed Scytheback's Bright Empire banners, Dakack's roost, two remaining sub-adult young, and Raven pickets.",
            current_round=self.state.elapsed_rounds,
            declarations=DRAGON_MOUNTAIN_KNOWLEDGE,
            witnessed=True,
        )
        return self._note(
            "Mapped the Dragonbone outer basalt vents (+12,000 party XP): confirmed Scytheback (Ancient Red), Dakack (Adult Red), "
            "and two sub-adult young (a third missing in the foothills), screened by Brotherhood of the Raven pickets."
        )

    def resolve_dragon_alliance_2105(
        self,
        *,
        approach: Literal[
            "disrupt_raven_pact",
            "tribute_parley",
            "young_dragon_victory",
            "dakack_victory",
            "scytheback_victory",
        ],
    ) -> str:
        if self.state.location_id != "loc.bmdm.scytheback_caverns_2105":
            raise ValueError("requires_scytheback_caverns_2105")
        if approach in {"disrupt_raven_pact", "tribute_parley"} and self.state.alliance_2105_outcome != "unresolved":
            return self._note(f"The Dragonbone alliance is already resolved ({self.state.alliance_2105_outcome.replace('_', ' ')}).")

        if approach == "disrupt_raven_pact":
            if not (self.state.raven_cipher_known or self.state.fallen_dragon_known or self.state.caverns_2105_scouted):
                raise ValueError("disrupt_pact_requires_intel_or_scouting")
            self.state.alliance_2105_outcome = "raven_pact_broken"
            self.state.dragon_scale_ward_owned = True
            self._claim_once("reward.bmdm.2105_core", xp=30_000, gp=1200)
            if self.state.k3_travel.clocks["clock.bm.2105.raven_tribute_envoy"].status == "active":
                resolve_clock(self.state.k3_travel, clock_id="clock.bm.2105.raven_tribute_envoy", outcome="pact_broken")
            self._standing_delta("faction.bm.ostrobards", 20, "evt.bmdm.2105_pact", "Broke Raven-Scytheback pact")
            self._standing_delta("faction.bm.rangers", 15, "evt.bmdm.2105_rangers", "Mapped 2105 dragon lair and broke Raven pawn pact")
            self._standing_delta("faction.bm.raven", -25, "evt.bmdm.2105_raven_enmity", "Exposed Raven failures to Scytheback")
            proof_note = (
                "Presenting proof of her slain sub-adult in the foothills and the Raven dispatches, "
                if self.state.fallen_dragon_known
                else "Exposing the Raven envoy's skimming and failed hillside watch, "
            )
            return self._note(
                f"{proof_note}you provoke Scytheback into incinerating the Raven banner-poles and severing her alliance "
                "with the Brotherhood. In scornful dismissal she lets you depart with an outer Bright Empire strongbox (+30,000 party XP, "
                "+1,200 gp, Dragon-Scale Ward charm)."
            )

        if approach == "tribute_parley":
            tribute_gp = 300
            if self.state.party_gp < tribute_gp:
                raise ValueError(f"insufficient_gp:{tribute_gp}")
            self.state.party_gp -= tribute_gp
            self.state.alliance_2105_outcome = "tribute_parley"
            self.state.dragon_scale_ward_owned = True
            self._claim_once("reward.bmdm.2105_core", xp=30_000, gp=1200)
            if self.state.k3_travel.clocks["clock.bm.2105.raven_tribute_envoy"].status == "active":
                resolve_clock(self.state.k3_travel, clock_id="clock.bm.2105.raven_tribute_envoy", outcome="parley_accord")
            self._standing_delta("faction.bm.ostrobards", 15, "evt.bmdm.2105_pact", "Negotiated northern ridge truce with Scytheback")
            return self._note(
                "Laying 300 gp of reclaimed silver before the outer ledge and speaking Draconic terms, you secure a "
                "non-aggression border compact sparing Ethanfeld and claim a cast-off Bright Empire relic chest "
                "(+30,000 party XP, +1,200 gp net salvage, Dragon-Scale Ward charm)."
            )

        # Combat victories (Young Red Dragon CR 10, Adult Dakack CR 17, Ancient Scytheback CR 24)
        self.state.dragon_scale_ward_owned = True
        if self.state.k3_travel.clocks["clock.bm.2105.raven_tribute_envoy"].status == "active":
            resolve_clock(self.state.k3_travel, clock_id="clock.bm.2105.raven_tribute_envoy", outcome="lair_assaulted")
        self._claim_once("reward.bmdm.2105_core", xp=30_000, gp=1200)
        if approach == "young_dragon_victory":
            if self.state.alliance_2105_outcome == "unresolved":
                self.state.alliance_2105_outcome = "young_dragon_slain"
            self._standing_delta("faction.bm.ostrobards", 20, "evt.bmdm.2105_pact", "Defeated 2105 Young Red Dragon")
            return self._note(
                "Brought down Scytheback's sub-adult Young Red Dragon in the outer gallery before withdrawing "
                "with Bright Empire treasure (+30,000 party XP, +1,200 gp, Dragon-Scale Ward charm)."
            )
        if approach == "dakack_victory":
            self.state.alliance_2105_outcome = "dakack_slain"
            self._claim_once("reward.bmdm.2105_dakack_prestige", xp=10_000, gp=800)
            self._standing_delta("faction.bm.ostrobards", 25, "evt.bmdm.2105_pact", "Slew Adult Red Dragon Dakack")
            return self._note(
                "Against ferocious Fire Breath and lair strikes, you slew Adult Red Dragon Dakack "
                "and seized his roost hoard (+40,000 total party XP, +2,000 gp total, Dragon-Scale Ward charm)!"
            )
        self.state.alliance_2105_outcome = "scytheback_slain"
        self._claim_once("reward.bmdm.2105_scytheback_prestige", xp=20_000, gp=2000)
        self._standing_delta("faction.bm.ostrobards", 30, "evt.bmdm.2105_pact", "Slew Ancient Red Dragon Scytheback")
        return self._note(
            "In a legendary feat of arms, you brought down Ancient Red Dragon Scytheback and claimed "
            "the Bright Empire vault (+50,000 total party XP, +3,200 gp total, Dragon-Scale Ward charm)!"
        )

    def file_slice1_debrief(self) -> str:
        if self.state.location_id != "loc.bmdm.ethanfeld_1506":
            raise ValueError("requires_ethanfeld_1506")
        if self.state.alliance_2105_outcome == "unresolved" and self.state.silver_mines_1902_outcome == "unresolved":
            raise ValueError("slice1_unresolved_nothing_to_report")
        if self.state.slice1_debriefed:
            return self._note("Dragonbone report already sealed with Lord Ingwold.")
        self.state.slice1_debriefed = True
        self.state.slice2_unlocked = True
        self.state.slice_id = "slice2"
        bonus_gp = 250 if (self.state.fallen_dragon_known or self.state.raven_cipher_known) else 150
        self._claim_once("reward.bmdm.slice1_debrief", xp=10_000, gp=bonus_gp)
        return self._note(
            f"Lord Ingwold seals your Dragonbone dossier (+10,000 party XP, +{bonus_gp} gp bounty) and unlocks "
            "Smoking Bay passage to Naomi's Island and The Mountain That Fell."
        )

    # -- 1307 Naomi's Island ------------------------------------------------

    def resolve_naomi_1307(
        self,
        *,
        approach: Literal["diplomatic_parley", "combat_victory"],
        best_charisma_or_wis_save: int = 5,
    ) -> str:
        if self.state.location_id != "loc.bmdm.naomis_island_1307":
            raise ValueError("requires_naomis_island_1307")
        if self.state.naomi_1307_outcome != "unresolved":
            return self._note("Naomi's Island is already settled; her tide-chart is in your pack.")
        verify_knowledge(
            self.state.k1_factions,
            knowledge_id="fact.bmdm.1307_naomi_history",
            evidence_note="Met Sorceress Naomi and her dryads guarding unspoiled island 1307 in Smoking Bay.",
            current_round=self.state.elapsed_rounds,
            declarations=DRAGON_MOUNTAIN_KNOWLEDGE,
            witnessed=True,
        )
        if approach == "diplomatic_parley":
            has_incense = int(self.state.supply_stock.get("smoke_ward_incense", 0)) > 0
            if has_incense:
                self.state.supply_stock["smoke_ward_incense"] -= 1
            charm_bonus = (3 if has_incense else 0) + (3 if self.state.sapphire_bond_known else 0)
            if (best_charisma_or_wis_save + charm_bonus) < 2:
                raise ValueError("naomi_parley_requires_composure_or_ward")
            self.state.naomi_1307_outcome = "parley_accord"
            self.state.naomi_tide_chart_owned = True
            self._claim_once("reward.bmdm.1307_naomi", xp=18_000, gp=200)
            sapphire_note = (
                " Hearing news of the Wizard's current bond with the Sapphire Enchantress in the Azure Grottos, Naomi smiles sharply "
                "and marks the hidden leeward cleft on The Mountain That Fell's basalt cliffs."
                if self.state.sapphire_bond_known
                else " Respecting your restraint at the kelp line, Naomi trades her centuries-old leeward tide chart for The Mountain That Fell."
            )
            return self._note(
                f"Parleyed respectfully outside Naomi's grove, resisting the Dryads' charm.{sapphire_note} "
                "(+18,000 party XP, +200 gp silver astrolabe, Naomi's Tide-Chart acquired)."
            )
        self.state.naomi_1307_outcome = "combat_cleared"
        self.state.naomi_tide_chart_owned = True
        self._claim_once("reward.bmdm.1307_naomi", xp=18_000, gp=200)
        return self._note(
            "Overcame Sorceress Naomi and her Dryad guardians in the glade, recovering her sea-chest containing "
            "the leeward tide chart for The Mountain That Fell (+18,000 party XP, +200 gp, Naomi's Tide-Chart acquired)."
        )

    # -- 1309 The Mountain That Fell — Slopes & Perimeter -------------------

    def ascend_perimeter_1309(
        self,
        *,
        has_flight_magic: bool = False,
        best_athletics_bonus: int = 5,
        has_feather_fall: bool = False,
    ) -> tuple[str, int]:
        """Execute deterministic SRD 5.2 cliff-perimeter landing & ascent on 1309.

        Returns ``(message, hp_damage_each)`` so the campaign adapter can deduct real fall HP if unmitigated.
        """
        if self.state.location_id != "loc.bmdm.mountain_slopes_1309":
            raise ValueError("requires_mountain_slopes_1309")
        if self.state.slopes_1309_ascended:
            return self._note("Your anchor-line and perimeter route up the volcanic basalt cliffs are already established."), 0
        has_pitons = int(self.state.supply_stock.get("cliff_piton_kit", 0)) > 0
        outcome = resolve_perimeter_ascent(
            has_flight_magic=has_flight_magic,
            has_naomi_tide_chart=self.state.naomi_tide_chart_owned,
            has_piton_kit=has_pitons,
            best_athletics_bonus=best_athletics_bonus,
            has_feather_fall=has_feather_fall,
        )
        self.state.slopes_1309_ascended = True
        self.state.slopes_1309_ascent_method = outcome.method
        self.state.pegasus_ledge_visited = True
        self._claim_once("reward.bmdm.1309_perimeter_ascent", xp=10_000)
        verify_knowledge(
            self.state.k1_factions,
            knowledge_id="fact.bmdm.1309_mountain_viz_and_ward",
            evidence_note="Scaled the beachless volcanic slopes of 1309; observed pegasi, slope flyers, summit rocs, and stone matching 1709's monolith.",
            current_round=self.state.elapsed_rounds,
            declarations=DRAGON_MOUNTAIN_KNOWLEDGE,
            witnessed=True,
        )
        if self.state.k3_travel.clocks["clock.bm.1309.summit_roc_patrol"].status == "dormant":
            activate_clock(
                self.state.k3_travel,
                clock_id="clock.bm.1309.summit_roc_patrol",
                current_round=self.state.elapsed_rounds,
            )
        msg = self._note(
            f"{outcome.summary} A wild Pegasus herd wheels past the windward crag, revealing the basalt causeway "
            "southwest to the Wizard's Isle (+10,000 party XP)."
        )
        return msg, outcome.hp_damage_each

    def harvest_viz_ledge_1309(self, *, approach: Literal["stealth_harvest", "combat_victory"]) -> str:
        if self.state.location_id != "loc.bmdm.mountain_slopes_1309":
            raise ValueError("requires_mountain_slopes_1309")
        if not self.state.slopes_1309_ascended:
            raise ValueError("must_ascend_1309_perimeter_first")
        if self.state.viz_ledge_1309_outcome != "unresolved":
            return self._note("The lower viz-ledge seam has already been harvested.")
        if self.state.k3_travel.clocks["clock.bm.1309.summit_roc_patrol"].status == "active":
            resolve_clock(self.state.k3_travel, clock_id="clock.bm.1309.summit_roc_patrol", outcome=approach)
        if approach == "stealth_harvest":
            self.state.viz_ledge_1309_outcome = "stealth_harvested"
            self._claim_once("reward.bmdm.1309_viz_ledge", xp=16_000, viz=6)
            self._standing_delta("faction.bm.viz_club", 15, "evt.bmdm.1309_viz", "Charted and harvested mountain viz-seam")
            return self._note(
                "Timed the Chimera's patrol shadow and pried 6 iridescent raw Viz crystals plus a volcanic monolith sample "
                "from the basalt shelf (+16,000 party XP, +6 Viz, +15 Viz Club standing)."
            )
        self.state.viz_ledge_1309_outcome = "combat_cleared"
        self._claim_once("reward.bmdm.1309_viz_ledge", xp=16_000, viz=6)
        self._standing_delta("faction.bm.viz_club", 15, "evt.bmdm.1309_viz", "Cleared Chimera & Gargoyle viz-ledge")
        return self._note(
            "Defeated the Chimera and Gargoyles guarding the volcanic basalt shelf, recovering 6 raw Viz crystals and "
            "a volcanic stone shard (+16,000 party XP, +6 Viz, +15 Viz Club standing)."
        )

    # -- 1309 Wizard's Southwest Isle & Cee-Three ---------------------------

    def test_riddle_rumor_1309(self) -> str:
        """Attempt the tavern riddle from Rumor 6 — strictly refutes rumor.bm.06 as FALSE (RTF L132)."""
        if self.state.location_id != "loc.bmdm.wizards_isle_1309":
            raise ValueError("requires_wizards_isle_1309")
        if self.state.riddle_06_refuted:
            return self._note("Cee-Three politely reminds you that riddle residency is a false tavern rumor.")
        self.state.riddle_06_refuted = True
        refute_rumor(
            self.state.k1_factions,
            knowledge_id="rumor.bm.06",
            evidence_note="Cee-Three and the Wizard of the Isle explicitly denied any riddle contest allowing visitors to stay on 1309.",
            current_round=self.state.elapsed_rounds,
            declarations=DRAGON_MOUNTAIN_KNOWLEDGE,
        )
        self._claim_once("reward.bmdm.1309_riddle_refuted", xp=4_000)
        return self._note(
            "Cee-Three tilts his golden head: 'The riddle tale is entirely unfounded; my master permits no resident "
            "viz-hunters on The Mountain That Fell.' Rumor 6 is formally refuted as FALSE (+4,000 party XP)."
        )

    def resolve_wizard_1309(self, *, approach: Literal["accept_escort_accord", "defiance_victory"]) -> str:
        if self.state.location_id != "loc.bmdm.wizards_isle_1309":
            raise ValueError("requires_wizards_isle_1309")
        if self.state.wizard_1309_outcome != "unresolved":
            return self._note(f"The Wizard of the Isle encounter is already resolved ({self.state.wizard_1309_outcome}).")
        if not self.state.riddle_06_refuted:
            # Ensure Rumor 6 is refuted whenever the Wizard's warning is delivered.
            self.test_riddle_rumor_1309()

        if approach == "accept_escort_accord":
            self.state.wizard_1309_outcome = "escort_accord"
            self.state.cee_three_escort_count += 1
            self.state.guardian_scroll_owned = True
            self._claim_once("reward.bmdm.1309_wizard", xp=12_000, viz=2)
            self._standing_delta("faction.bm.rangers", 15, "evt.bmdm.1309_accord", "Honored Wizard of the Isle's containment warning")
            self._standing_delta("faction.bm.azure_court", 10, "evt.bmdm.1309_azure", "Respected the Wizard's Smoking Bay ward")
            tie_note = (
                " Mentioning the Sapphire Enchantress of the Azure Grottos softens the Wizard's stare; he hands Cee-Three two "
                "stabilized Viz prisms and a Guardian's Safe-Conduct scroll before escorting you calmly back to your skiff."
                if self.state.sapphire_bond_known
                else " Accepting the warning not to quarry the core, Cee-Three calmly escorts you back to your skiff "
                "with two stabilized Viz prisms and a Guardian's Safe-Conduct seal."
            )
            self.state.location_id = "loc.bmdm.ethanfeld_1506"
            return self._note(
                f"You honor the Wizard of the Isle's warning.{tie_note} (+12,000 party XP, +2 Viz, escorted safely to Ethanfeld)."
            )

        self.state.wizard_1309_outcome = "defiance_victory"
        self.state.guardian_scroll_owned = True
        self._claim_once("reward.bmdm.1309_wizard", xp=12_000, viz=4)
        self._claim_once("reward.bmdm.1309_archmage_prestige", xp=10_000, gp=600)
        self._standing_delta("faction.bm.viz_club", 20, "evt.bmdm.1309_accord", "Besting the Wizard of the Isle & Cee-Three")
        return self._note(
            "Defying expulsion, you overcame the Wizard of the Isle and Cee-Three, "
            "forcing a wary truce and claiming 4 stabilized Viz prisms plus his observatory seal (+22,000 party XP, +600 gp)!"
        )

    def complete_arc_debrief(self) -> str:
        if self.state.location_id != "loc.bmdm.ethanfeld_1506":
            raise ValueError("requires_ethanfeld_1506")
        if self.state.wizard_1309_outcome == "unresolved":
            raise ValueError("wizard_isle_1309_still_unresolved")
        if self.state.arc_debriefed:
            return self._note("Full Dragon Alliances & the Mountain chronicle already sealed.")
        self.state.arc_debriefed = True
        return self._note(
            "Sealed the full Dragon Alliances & the Mountain dossier at Ethanfeld — both Scytheback's caverns "
            "and The Mountain That Fell are now charted for Blackmarsh."
        )

    def ending_summary(self) -> str | None:
        if self.state.wizard_1309_outcome != "unresolved" and (
            self.state.alliance_2105_outcome != "unresolved" or self.state.silver_mines_1902_outcome != "unresolved"
        ):
            return (
                f"Dragonbone & Mountain Chronicle Sealed — Silver Mines: {self.state.silver_mines_1902_outcome.replace('_', ' ')} · "
                f"Scytheback: {self.state.alliance_2105_outcome.replace('_', ' ')} · "
                f"Naomi's Island: {self.state.naomi_1307_outcome.replace('_', ' ')} · "
                f"Wizard's Isle: {self.state.wizard_1309_outcome.replace('_', ' ')} "
                f"(Total Viz harvested: {self.state.viz_collected})."
            )
        return None
