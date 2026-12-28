"""Deterministic operations & state machine for Blackmarsh — Castle Blackmarsh Intrigue & Deeper Undercastle (L6–10).

Completes the sole explicitly deferred Slice 2 from ``docs/adventures/blackmarsh/legacy/PLAN.md``
(``fact.bm.0913.deep_vault_tally``, deeper vaults beyond ``loc.bmu2.workroom``), brings all six
remaining unused Castle Blackmarsh establishments and the sole remaining source faction
(``faction.bm.honorable_men``) to life, and integrates all three unkeyed Grey Sea geography hooks:
- Slice 1 — Castle Blackmarsh Quarters & Grey Sea Isles (L6→L8, 80,000 party XP):
  * Merry Legs Banquet Hall (``blackmarsh.town.04``, RTF L244–246 — hub, suites, sunset floor show)
  * Temple of Thoth (``blackmarsh.town.02``, RTF L238–240 — paid lore library, seal & cipher research)
  * Emporium of the Strange & Arcane (``blackmarsh.town.08``, RTF L256–260 — Thil the Cowled,
    80%/20% magic stock tiers, quarterly Viz Club auctions, 6-way Shared ``VizLedger``)
  * The Abrams Company & Blackmarsh Company of Adventurers (``blackmarsh.town.09`` & ``10``,
    RTF L261–266 — Captain General Matthew Thanes's caravan audit & John Abrams's Grey Sea charter)
  * The Company of Honorable Men (``blackmarsh.town.11``, RTF L267–269 — Varek Vance & sole
    remaining source faction ``faction.bm.honorable_men``)
  * Driftwood Isle (RTF L79–81 — Grand Kingdom high noble wreck & royal seal necklace)
  * Thornbrush Island (RTF L120–122 — leeward thorny maze & wild boars)
  * Sandstone Island (RTF L91–93 — Sheltered Bay pirate/smuggler chasms, +2 Shared Viz & vault key)
- Slice 2 — Deeper Undercastle (``blackmarsh.town.01``, L8→L10, 120,000 party XP; 200,000 total):
  * Unsealed Construct Gallery (beyond ``loc.bmu2.workroom`` rubble stair: Flesh Golem, Mimics, Specters)
  * Sunken Blood-Scriptorium (century-entombed Vampire Spawn & Shadows, +2 Shared Viz; preserves Rumor 13 FALSE)
  * Atacyl's Sealed Viz Crucible (Clay Golem, Wraith, Vampire Spawn, +3 Shared Viz [+7 total],
    empty shattered velvet plinth keeping the mind-control helmet unconfirmed, and Governor Tyrilas's Civic Accord)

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
from adventure.viz_economy import (
    VIZ_CLUB_ENTRY_FEE_GP,
    VizLedger,
    grant_viz,
    sell_viz_to_mazardan,
    unlock_viz_club_access,
)

NatInt = Annotated[int, Field(strict=True, ge=0)]
StrictBool = Annotated[bool, Field(strict=True)]
StrictStr = Annotated[str, Field(strict=True)]


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


# ---------------------------------------------------------------------------
# Canonical Locations, Hex Map, Sole Remaining Source Faction, Knowledge & Clocks
# ---------------------------------------------------------------------------

LOCATIONS_HEX: dict[str, str] = {
    "loc.bmci.merry_legs_hall": "0913",
    "loc.bmci.temple_of_thoth": "0913",
    "loc.bmci.emporium_arcane": "0913",
    "loc.bmci.abrams_caravan_quarter": "0913",
    "loc.bmci.honorable_men_cellar": "0913",
    "loc.bmci.driftwood_isle": "Grey Sea",
    "loc.bmci.thornbrush_island": "Grey Sea",
    "loc.bmci.sandstone_island": "Grey Sea",
    "loc.bmci.deep_vault_gallery": "0913",
    "loc.bmci.deep_vault_scriptorium": "0913",
    "loc.bmci.deep_vault_crucible": "0913",
}

LOCATIONS_NAME: dict[str, str] = {
    "loc.bmci.merry_legs_hall": "Merry Legs Banquet Hall",
    "loc.bmci.temple_of_thoth": "Temple of Thoth — Library of Lore",
    "loc.bmci.emporium_arcane": "Emporium of the Strange & Arcane",
    "loc.bmci.abrams_caravan_quarter": "Abrams Wharves & Adventurers' Caravan Yard",
    "loc.bmci.honorable_men_cellar": "Cellars of the Company of Honorable Men",
    "loc.bmci.driftwood_isle": "Driftwood Isle — Southeast Shipwreck Spit",
    "loc.bmci.thornbrush_island": "Thornbrush Island — Leeward Bramble Maze",
    "loc.bmci.sandstone_island": "Sandstone Island — Sheltered Bay Chasms",
    "loc.bmci.deep_vault_gallery": "Deeper Undercastle — Unsealed Construct Gallery",
    "loc.bmci.deep_vault_scriptorium": "Deeper Undercastle — Sunken Blood-Scriptorium",
    "loc.bmci.deep_vault_crucible": "Deeper Undercastle — Atacyl's Sealed Viz Crucible",
}

SLICE1_LOCATIONS: frozenset[str] = frozenset(
    {
        "loc.bmci.merry_legs_hall",
        "loc.bmci.temple_of_thoth",
        "loc.bmci.emporium_arcane",
        "loc.bmci.abrams_caravan_quarter",
        "loc.bmci.honorable_men_cellar",
        "loc.bmci.driftwood_isle",
        "loc.bmci.thornbrush_island",
        "loc.bmci.sandstone_island",
    }
)
GREY_SEA_LOCATIONS: frozenset[str] = frozenset(
    {
        "loc.bmci.driftwood_isle",
        "loc.bmci.thornbrush_island",
        "loc.bmci.sandstone_island",
    }
)
SLICE2_LOCATIONS: frozenset[str] = frozenset(
    {
        "loc.bmci.deep_vault_gallery",
        "loc.bmci.deep_vault_scriptorium",
        "loc.bmci.deep_vault_crucible",
    }
)
REST_SUITE_LOCATIONS: frozenset[str] = frozenset({"loc.bmci.merry_legs_hall"})

# Lazily seeded sole remaining Blackmarsh source faction (11/11 factions in SOURCE_COVERAGE.md).
CASTLE_INTRIGUE_EXTRA_FACTIONS: dict[str, FactionDefinition] = {
    "faction.bm.honorable_men": FactionDefinition(
        id="faction.bm.honorable_men",
        name="The Company of Honorable Men",
        source_anchor="0913 Castle Blackmarsh Establishment 11 (RTF L267–269); SOURCE_REVIEW.md L83",
        headquarters_hex="0913",
        leader_name="Varek Vance",
        initial_reputation=-10,
        allied_factions=(),
        opposed_factions=("faction.bm.greywood_court",),
        distinct_from=("faction.bm.inuacus", "faction.bm.jorvik", "faction.bm.viz_club"),
    ),
}

CASTLE_INTRIGUE_FACTIONS: dict[str, FactionDefinition] = {
    "faction.bm.honorable_men": CASTLE_INTRIGUE_EXTRA_FACTIONS["faction.bm.honorable_men"],
    "faction.bm.greywood_court": BLACKMARSH_FACTIONS["faction.bm.greywood_court"],
    "faction.bm.rangers": BLACKMARSH_FACTIONS["faction.bm.rangers"],
    "faction.bm.viz_club": BLACKMARSH_FACTIONS["faction.bm.viz_club"],
    "faction.bm.grand_kingdom": BLACKMARSH_FACTIONS["faction.bm.grand_kingdom"],
    "faction.bm.temple_thor": BLACKMARSH_FACTIONS["faction.bm.temple_thor"],
}

CASTLE_INTRIGUE_KNOWLEDGE: dict[str, KnowledgeDeclaration] = {
    k.id: k
    for k in (
        KnowledgeDeclaration(
            id="fact.bmci.honorable_men_rackets",
            source_anchor="0913 Establishment 11 Company of Honorable Men (RTF L267–269)",
            canonical_truth="true",
            summary="Descendants of dispossessed Blackmarsh nobles run caravan extortion and harbor smuggling under Varek Vance while courting anti-elven discontent.",
            related_factions=("faction.bm.honorable_men", "faction.bm.greywood_court"),
        ),
        KnowledgeDeclaration(
            id="fact.bmci.thoth_vault_translation",
            source_anchor="0913 Establishment 02 Temple of Thoth (RTF L238–240); legacy/PLAN.md",
            canonical_truth="true",
            summary="Temple of Thoth archives map the rubble-blocked descent behind the lower castle workroom and record Bright Empire counter-passphrases for Atacyl's sealed vaults.",
            related_factions=("faction.bm.greywood_court", "faction.bm.viz_club"),
        ),
        KnowledgeDeclaration(
            id="fact.bmci.driftwood_royal_seal",
            source_anchor="Blackmarsh Geography Driftwood Isle (RTF L79–81)",
            canonical_truth="true",
            summary="A shipwrecked young Grand Kingdom high noble washed ashore on Driftwood Isle's southeast peninsula clutching an authentic gold royal seal necklace.",
            related_factions=("faction.bm.grand_kingdom", "faction.bm.greywood_court"),
        ),
        KnowledgeDeclaration(
            id="fact.bmci.sandstone_smuggler_vault_key",
            source_anchor="Blackmarsh Geography Sandstone Island (RTF L91–93); Town 11 (L267–269)",
            canonical_truth="true",
            summary="Smugglers hiding inside Sandstone Island's Sheltered Bay chasms cached stolen Abrams cargo, physical Viz, and a wax-impressed iron key to Castle Blackmarsh's deepest masonry.",
            related_factions=("faction.bm.honorable_men", "faction.bm.viz_club"),
        ),
        KnowledgeDeclaration(
            id="fact.bmci.deep_vault_cleared",
            source_anchor="0913 Castle Blackmarsh Deeper Undercastle (RTF L228–237); legacy/PLAN.md",
            canonical_truth="true",
            summary="All three sealed vaults beyond the castle lower workroom—Construct Gallery, Sunken Blood-Scriptorium, and Viz Crucible—have been cleared and charted, confirming Atacyl died forty years ago.",
            related_factions=("faction.bm.greywood_court", "faction.bm.rangers", "faction.bm.temple_thor"),
        ),
        KnowledgeDeclaration(
            id="fact.bmci.helmet_unconfirmed_empty_plinth",
            source_anchor="0913 Castle Blackmarsh (RTF L226); legacy/PLAN.md L103",
            canonical_truth="true",
            summary="Atacyl's Viz Crucible holds only an empty velvet plinth beneath a shattered glass bell and failed notes, leaving the old tale of a mind-control helmet permanently unproved.",
            related_factions=("faction.bm.greywood_court", "faction.bm.viz_club"),
        ),
    )
}

CASTLE_INTRIGUE_K3_CLOCKS: dict[str, AwayClockSpec] = {
    "clock.bmci.honorable_men_breach": AwayClockSpec(
        clock_id="clock.bmci.honorable_men_breach",
        label="Honorable Men Deep-Vault Breach Race",
        source_anchor="0913 Town 11 Company of Honorable Men & Town 01 Deeper Undercastle (RTF L228–269)",
        trigger_mode="hook_triggered",
        deadline_rounds=ROUNDS_PER_DAY * 4,
        stage_thresholds_rounds=(ROUNDS_PER_DAY * 2,),
        stage_ids=("stage.bmci.cellar_scouts_probing_workroom",),
    ),
    "clock.bmci.grey_sea_storm_tide": AwayClockSpec(
        clock_id="clock.bmci.grey_sea_storm_tide",
        label="Grey Sea Squall & Coaster Tide Window",
        source_anchor="Blackmarsh Grey Sea, Driftwood, Thornbrush & Sandstone Isles (RTF L79–122)",
        trigger_mode="hook_triggered",
        deadline_rounds=ROUNDS_PER_DAY * 3,
        stage_thresholds_rounds=(ROUNDS_PER_DAY * 2,),
        stage_ids=("stage.bmci.outer_reef_swell_rising",),
    ),
}

CASTLE_INTRIGUE_LARGE_FORCES: dict[str, tuple[int, str | None]] = {
    "force.bmci.honorable_men_cell": (35, "clock.bmci.honorable_men_breach"),
    "force.bmci.abrams_grey_sea_fleet": (24, None),
}

# Travel network: (origin, destination) -> (rounds, charter_gp, label_hint)
# Town quarters connect cleanly in minutes (10–20 rounds); Grey Sea voyages take hours; Deep Vaults connect sequentially.
TOWN_LOCATIONS: tuple[str, ...] = (
    "loc.bmci.merry_legs_hall",
    "loc.bmci.temple_of_thoth",
    "loc.bmci.emporium_arcane",
    "loc.bmci.abrams_caravan_quarter",
    "loc.bmci.honorable_men_cellar",
)


def _build_travel_matrix() -> dict[tuple[str, str], tuple[int, int]]:
    edges: dict[tuple[str, str], tuple[int, int]] = {}
    for a in TOWN_LOCATIONS:
        for b in TOWN_LOCATIONS:
            if a != b:
                edges[(a, b)] = (10, 0)
    # Grey Sea voyages from Abrams Wharves (charter unlocked once via Abrams)
    for isle, hours in (
        ("loc.bmci.driftwood_isle", 4),
        ("loc.bmci.thornbrush_island", 3),
        ("loc.bmci.sandstone_island", 5),
    ):
        edges[("loc.bmci.abrams_caravan_quarter", isle)] = (ROUNDS_PER_HOUR * hours, 0)
        edges[(isle, "loc.bmci.abrams_caravan_quarter")] = (ROUNDS_PER_HOUR * hours, 0)
    for a, b, hours in (
        ("loc.bmci.driftwood_isle", "loc.bmci.thornbrush_island", 2),
        ("loc.bmci.thornbrush_island", "loc.bmci.sandstone_island", 3),
        ("loc.bmci.driftwood_isle", "loc.bmci.sandstone_island", 3),
    ):
        edges[(a, b)] = (ROUNDS_PER_HOUR * hours, 0)
        edges[(b, a)] = (ROUNDS_PER_HOUR * hours, 0)
    # Deeper Undercastle descent from Castle Blackmarsh quarters (Slice 2)
    for hub in ("loc.bmci.merry_legs_hall", "loc.bmci.temple_of_thoth", "loc.bmci.emporium_arcane"):
        edges[(hub, "loc.bmci.deep_vault_gallery")] = (20, 0)
        edges[("loc.bmci.deep_vault_gallery", hub)] = (20, 0)
    edges[("loc.bmci.deep_vault_gallery", "loc.bmci.deep_vault_scriptorium")] = (10, 0)
    edges[("loc.bmci.deep_vault_scriptorium", "loc.bmci.deep_vault_gallery")] = (10, 0)
    edges[("loc.bmci.deep_vault_scriptorium", "loc.bmci.deep_vault_crucible")] = (10, 0)
    edges[("loc.bmci.deep_vault_crucible", "loc.bmci.deep_vault_scriptorium")] = (10, 0)
    return edges


TRAVEL_MATRIX: dict[tuple[str, str], tuple[int, int]] = _build_travel_matrix()

# Curated Castle Blackmarsh establishment supplies & Emporium magic-tier wares (RTF L238–260)
CASTLE_INTRIGUE_SUPPLY_CATALOG: dict[str, dict[str, Any]] = {
    "antitoxin_tonic": {
        "label": "Thoth Venoms & Antitoxin Draught",
        "vendor": "loc.bmci.temple_of_thoth",
        "base_gp": 90,
        "tier": "temple_apothecary",
        "summary": "Grants Poison Resistance and Advantage on saves vs. Poisoned in the next battle (counters Honorable Men venom blades).",
    },
    "thoth_sun_lens": {
        "label": "Temple of Thoth Solar-Prism Lantern",
        "vendor": "loc.bmci.temple_of_thoth",
        "base_gp": 140,
        "tier": "temple_apothecary",
        "summary": "Projects focused sunlight in the next battle (triggers Vampire Weakness Radiant burn and Shadow/Wraith Sunlight Disadvantage).",
    },
    "alchemist_tinder": {
        "label": "Emporium Alchemical Fire-Flasks",
        "vendor": "loc.bmci.emporium_arcane",
        "base_gp": 110,
        "tier": "emporium_common_80pct",
        "summary": "Common Emporium stock (under 1,000 gp): grants +1d6 bonus Fire damage on weapon hits (triggers Flesh Golem Aversion to Fire).",
    },
    "vault_anchor_ward": {
        "label": "Thil's Bright Empire Vault-Anchor Charm",
        "vendor": "loc.bmci.emporium_arcane",
        "base_gp": 160,
        "tier": "emporium_common_80pct",
        "summary": "Common Emporium stock (under 1,000 gp): shields maximum Hit Points from Necrotic/Acid drain and grants +1 weapon attack & damage in the next battle.",
    },
    "emporium_rare_signet": {
        "label": "Thil's High-Value Ward Signet (20% Rare Stock)",
        "vendor": "loc.bmci.emporium_arcane",
        "base_gp": 1200,
        "tier": "emporium_rare_20pct",
        "summary": "Personally negotiated with Thil the Cowled (up to 5,000 gp stock): permanently arms both Vault-Anchor Ward and Antitoxin resilience across deep vaults.",
    },
}


# ---------------------------------------------------------------------------
# Durable State Model (Schema-13 Compatible)
# ---------------------------------------------------------------------------


class CastleIntrigueState(_Strict):
    """Complete deterministic state for Blackmarsh — Castle Blackmarsh Intrigue & Deeper Undercastle (L6–10)."""

    schema_version: Literal[13] = 13
    slice_id: Literal["slice1", "slice2"] = "slice1"
    location_id: StrictStr = "loc.bmci.merry_legs_hall"
    elapsed_rounds: NatInt = 0
    party_gp: NatInt = 1500
    party_xp: NatInt = 0
    slice2_unlocked: StrictBool = False

    # Slice 1 — Castle Blackmarsh Establishments & Intrigue
    merry_legs_briefed: StrictBool = False
    merry_legs_alcove_traced: StrictBool = False
    thoth_library_paid: StrictBool = False
    thoth_tally_deciphered: StrictBool = False
    thoth_royal_seal_verified: StrictBool = False
    thil_consulted: StrictBool = False
    thil_rare_signet_owned: StrictBool = False
    thanes_ledger_audited: StrictBool = False
    abrams_recommendation_earned: StrictBool = False
    abrams_charter_active: StrictBool = False
    honorable_men_cellar_found: StrictBool = False
    honorable_men_outcome: Literal["unresolved", "truce_pact", "raided_combat"] = "unresolved"

    # Slice 1 — Unkeyed Grey Sea Geography Hooks
    driftwood_wreck_searched: StrictBool = False
    royal_seal_recovered: StrictBool = False
    thornbrush_outcome: Literal["unresolved", "trails_calmed", "boars_cleared"] = "unresolved"
    sandstone_outcome: Literal["unresolved", "chasms_infiltrated", "smugglers_cleared"] = "unresolved"
    deep_vault_wax_key_owned: StrictBool = False

    # Slice 2 — Deeper Undercastle (0913 — Atacyl's Legacy Slice 2)
    deep_vault_unsealed: StrictBool = False
    gallery_outcome: Literal["unresolved", "passphrase_bound", "combat_cleared"] = "unresolved"
    scriptorium_surveyed: StrictBool = False
    scriptorium_outcome: Literal["unresolved", "mirror_banished", "combat_cleared"] = "unresolved"
    crucible_plinth_inspected: StrictBool = False
    crucible_outcome: Literal["unresolved", "stabilized_shutdown", "sentinel_defeated"] = "unresolved"
    civic_accord_choice: Literal["none", "council_and_thoth", "grand_kingdom_and_guilds", "civic_compact_amnesty"] = "none"
    arc_debriefed: StrictBool = False

    # Tactical prep stock & armed flags
    supply_stock: dict[StrictStr, NatInt] = Field(default_factory=dict)
    antitoxin_armed: StrictBool = False
    sun_lens_armed: StrictBool = False
    vault_anchor_armed: StrictBool = False
    alchemist_tinder_armed: StrictBool = False

    # Shared 6-way VizLedger + strictly arc-scoped K1/K3 ledgers
    viz_ledger: VizLedger = Field(default_factory=VizLedger)
    k1_factions: FactionLedgerState = Field(default_factory=FactionLedgerState)
    k3_travel: TravelLedgerState = Field(default_factory=TravelLedgerState)
    claimed_rewards: list[StrictStr] = Field(default_factory=list)
    notes: list[StrictStr] = Field(default_factory=list)


# ---------------------------------------------------------------------------
# Stateful Deterministic Session
# ---------------------------------------------------------------------------


class CastleIntrigueSession:
    """Deterministic session for Castle Blackmarsh Intrigue & Deeper Undercastle (L6–10)."""

    def __init__(self, state: CastleIntrigueState) -> None:
        self.state = state
        # Transient cross-arc hints populated by campaign adapter (never serialized into arc K1/K3).
        self._cross_arc_legacy_tally: bool = False
        self._cross_arc_darkheart_broken: bool = False
        self._cross_arc_rumor13_refuted: bool = False
        self._cross_arc_maracan_exposed: bool = False

    @classmethod
    def new_slice1(cls, *, party_gp: int = 1500, elapsed_rounds: int = 0) -> CastleIntrigueSession:
        k1 = initialize_faction_ledger(
            CASTLE_INTRIGUE_FACTIONS,
            CASTLE_INTRIGUE_KNOWLEDGE,
            initially_known_factions={
                "faction.bm.greywood_court",
                "faction.bm.viz_club",
                "faction.bm.temple_thor",
                "faction.bm.honorable_men",
            },
        )
        k3 = initialize_travel_ledger(
            clocks=CASTLE_INTRIGUE_K3_CLOCKS,
            signals={},
            large_forces=CASTLE_INTRIGUE_LARGE_FORCES,
            initial_rations_days=10,
            initial_water_days=10,
        )
        return cls(
            CastleIntrigueState(
                slice_id="slice1",
                location_id="loc.bmci.merry_legs_hall",
                elapsed_rounds=max(0, int(elapsed_rounds)),
                party_gp=max(0, int(party_gp)),
                k1_factions=k1,
                k3_travel=k3,
            )
        )

    @classmethod
    def new_slice2(cls, *, party_gp: int = 2000, elapsed_rounds: int = 0) -> CastleIntrigueSession:
        sess = cls.new_slice1(party_gp=party_gp, elapsed_rounds=elapsed_rounds)
        sess.state.slice_id = "slice2"
        sess.state.slice2_unlocked = True
        sess.state.thoth_library_paid = True
        sess.state.thoth_tally_deciphered = True
        sess.state.deep_vault_wax_key_owned = True
        sess.state.location_id = "loc.bmci.deep_vault_gallery"
        return sess

    @classmethod
    def from_snapshot_json(cls, raw: str) -> CastleIntrigueSession:
        return cls(CastleIntrigueState.model_validate_json(raw))

    def dump_snapshot_json(self) -> str:
        return self.state.model_dump_json()

    # -- Internal helpers --

    def _tick(self, delta_rounds: int) -> None:
        if delta_rounds <= 0:
            return
        self.state.elapsed_rounds += int(delta_rounds)
        advance_clocks_and_signals(
            self.state.k3_travel,
            delta_rounds=int(delta_rounds),
            new_current_round=self.state.elapsed_rounds,
            clock_specs=CASTLE_INTRIGUE_K3_CLOCKS,
            signal_specs={},
        )

    def _award_once(self, reward_id: str, *, xp: int = 0, gp: int = 0) -> tuple[int, int]:
        if reward_id in self.state.claimed_rewards:
            return 0, 0
        self.state.claimed_rewards.append(reward_id)
        self.state.party_xp += int(xp)
        self.state.party_gp += int(gp)
        return int(xp), int(gp)

    def _delta_standing(self, faction_id: str, delta: int, event_id: str, reason: str) -> None:
        if event_id in self.state.k1_factions.applied_events:
            return
        apply_standing_delta(
            self.state.k1_factions,
            faction_id=faction_id,
            delta=delta,
            event_id=event_id,
            current_round=self.state.elapsed_rounds,
            reason=reason,
            factions=CASTLE_INTRIGUE_FACTIONS,
        )

    def _verify_fact(self, fact_id: str, note: str) -> None:
        if not is_factual_gate_satisfied(self.state.k1_factions, fact_id):
            verify_knowledge(
                self.state.k1_factions,
                knowledge_id=fact_id,
                declarations=CASTLE_INTRIGUE_KNOWLEDGE,
                evidence_note=note,
                current_round=self.state.elapsed_rounds,
                witnessed=True,
            )

    def _activate_clock(self, clock_id: str) -> None:
        clk = self.state.k3_travel.clocks.get(clock_id)
        if clk is not None and clk.status == "dormant":
            activate_clock(
                self.state.k3_travel,
                clock_id=clock_id,
                current_round=self.state.elapsed_rounds,
            )

    def _resolve_clock(self, clock_id: str, note: str) -> None:
        clk = self.state.k3_travel.clocks.get(clock_id)
        if clk is not None and clk.status not in {"resolved", "expired"}:
            if clk.status == "dormant":
                activate_clock(self.state.k3_travel, clock_id=clock_id, current_round=self.state.elapsed_rounds)
            resolve_clock(
                self.state.k3_travel,
                clock_id=clock_id,
                outcome=note,
            )

    def _credit_viz(self, source_id: str, amount: int, form: Literal["iridescent_rock", "imperial_crate", "spring_water"]) -> int:
        updated, added = grant_viz(self.state.viz_ledger, source_id=source_id, amount=amount, form=form)
        self.state.viz_ledger = updated
        return added

    def _unlock_slice2_if_ready(self) -> bool:
        if self.state.slice2_unlocked:
            self.state.slice_id = "slice2"
            return False
        if self.state.thoth_tally_deciphered and (
            self.state.deep_vault_wax_key_owned or self.state.honorable_men_outcome != "unresolved"
        ):
            self.state.slice2_unlocked = True
            self.state.slice_id = "slice2"
            return True
        return False

    def current_location_name(self) -> str:
        return LOCATIONS_NAME.get(self.state.location_id, "Merry Legs Banquet Hall")

    def consume_armed_preps(self) -> dict[str, bool]:
        out = {
            "antitoxin_active": bool(self.state.antitoxin_armed),
            "sun_lens_active": bool(self.state.sun_lens_armed),
            "vault_anchor_active": bool(self.state.vault_anchor_armed),
            "alchemist_tinder_active": bool(self.state.alchemist_tinder_armed),
        }
        self.consume_armed_prep_after_combat()
        return out

    def site_status_ledger(self) -> dict[str, str]:
        st = self.state
        return {
            "merry_legs_hall": (
                "alcove_traced"
                if st.merry_legs_alcove_traced
                else ("briefed" if st.merry_legs_briefed else "unresolved")
            ),
            "temple_of_thoth": (
                "seal_authenticated"
                if st.thoth_royal_seal_verified
                else ("tally_deciphered" if st.thoth_tally_deciphered else "unresolved")
            ),
            "emporium_arcane": (
                "rare_signet_claimed"
                if st.thil_rare_signet_owned
                else ("thil_consulted" if st.thil_consulted else "unresolved")
            ),
            "abrams_caravan_quarter": (
                "coaster_chartered"
                if st.abrams_charter_active
                else ("ledger_audited" if st.thanes_ledger_audited else "unresolved")
            ),
            "honorable_men_cellar": st.honorable_men_outcome,
            "driftwood_isle": "royal_seal_recovered" if st.royal_seal_recovered else "unresolved",
            "thornbrush_island": st.thornbrush_outcome,
            "sandstone_island": st.sandstone_outcome,
            "deep_vault_gallery": st.gallery_outcome,
            "deep_vault_scriptorium": st.scriptorium_outcome,
            "deep_vault_crucible": (
                "accord_sealed"
                if st.arc_debriefed
                else st.crucible_outcome
            ),
        }

    def slice1_resolved_count(self) -> int:
        return sum(
            1
            for ok in (
                self.state.thoth_tally_deciphered,
                self.state.honorable_men_outcome != "unresolved",
                self.state.driftwood_wreck_searched,
                self.state.thornbrush_outcome != "unresolved",
                self.state.sandstone_outcome != "unresolved",
            )
            if ok
        )

    def slice2_resolved_count(self) -> int:
        return sum(
            1
            for ok in (
                self.state.gallery_outcome != "unresolved",
                self.state.scriptorium_outcome != "unresolved",
                self.state.crucible_outcome != "unresolved",
            )
            if ok
        )

    def supply_price(self, item_id: str) -> int:
        meta = CASTLE_INTRIGUE_SUPPLY_CATALOG.get(item_id)
        if meta is None:
            raise ValueError(f"unknown_castle_intrigue_supply:{item_id}")
        faction = "faction.bm.viz_club" if meta["vendor"] == "loc.bmci.emporium_arcane" else "faction.bm.greywood_court"
        return adjusted_service_cost_gp(self.state.k1_factions, faction, int(meta["base_gp"]))

    def library_fee_gp(self) -> int:
        return adjusted_service_cost_gp(self.state.k1_factions, "faction.bm.greywood_court", 40)

    def charter_fee_gp(self) -> int:
        return adjusted_service_cost_gp(self.state.k1_factions, "faction.bm.rangers", 60)

    # -- Travel, Rest & Supplies --

    def travel_to(self, destination: str) -> str:
        if destination not in LOCATIONS_HEX:
            raise ValueError(f"unknown_castle_intrigue_location:{destination}")
        if destination == self.state.location_id:
            raise ValueError("already_at_destination")
        if destination == "loc.bmci.honorable_men_cellar" and not (
            self.state.merry_legs_alcove_traced or self.state.thanes_ledger_audited
        ):
            raise ValueError("honorable_men_cellar_location_unknown")
        if destination in GREY_SEA_LOCATIONS and not self.state.abrams_charter_active:
            raise ValueError("abrams_coaster_charter_required")
        if destination in SLICE2_LOCATIONS and not self.state.slice2_unlocked:
            raise ValueError("deep_vault_descent_locked")
        if destination == "loc.bmci.deep_vault_scriptorium" and self.state.gallery_outcome == "unresolved":
            raise ValueError("construct_gallery_blocks_scriptorium")
        if destination == "loc.bmci.deep_vault_crucible" and self.state.scriptorium_outcome == "unresolved":
            raise ValueError("blood_scriptorium_blocks_crucible")
        edge = TRAVEL_MATRIX.get((self.state.location_id, destination))
        if edge is None:
            raise ValueError(f"no_route:{self.state.location_id}->{destination}")
        rounds, _ = edge
        self.state.location_id = destination
        if destination in SLICE2_LOCATIONS:
            self.state.slice_id = "slice2"
        self._tick(rounds)
        return f"Arrived at {LOCATIONS_NAME[destination]}."

    def rest(self, kind: Literal["short", "long"] = "long") -> str:
        if kind == "short":
            if self.state.location_id in SLICE2_LOCATIONS and self.state.gallery_outcome == "unresolved":
                raise ValueError("short_rest_unsafe_before_gallery_cleared")
            self._tick(ROUNDS_PER_SHORT_REST)
            return f"Completed a Short Rest at {LOCATIONS_NAME[self.state.location_id]}."
        if self.state.location_id not in REST_SUITE_LOCATIONS:
            raise ValueError("long_rest_requires_merry_legs_suite")
        suite_gp = 10
        if self.state.party_gp < suite_gp:
            raise ValueError("insufficient_gp_for_suite")
        self.state.party_gp -= suite_gp
        self._tick(ROUNDS_PER_LONG_REST)
        return "Completed a Long Rest in a rented four-room suite above Merry Legs Banquet Hall (10 gp)."

    def buy_establishment_supply(self, item_id: str) -> str:
        meta = CASTLE_INTRIGUE_SUPPLY_CATALOG.get(item_id)
        if meta is None:
            raise ValueError(f"unknown_castle_intrigue_supply:{item_id}")
        if self.state.location_id != meta["vendor"]:
            raise ValueError(f"wrong_vendor_location:{meta['vendor']}")
        if item_id == "emporium_rare_signet" and self.state.thil_rare_signet_owned:
            raise ValueError("rare_signet_already_owned")
        price = self.supply_price(item_id)
        if self.state.party_gp < price:
            raise ValueError(f"insufficient_gp:need={price},have={self.state.party_gp}")
        self.state.party_gp -= price
        if item_id == "emporium_rare_signet":
            self.state.thil_rare_signet_owned = True
            self.state.vault_anchor_armed = True
            self.state.antitoxin_armed = True
            return f"Negotiated {meta['label']} directly with Thil the Cowled for {price:,} gp."
        self.state.supply_stock[item_id] = int(self.state.supply_stock.get(item_id, 0)) + 1
        return f"Purchased {meta['label']} for {price} gp."

    def arm_tactical_prep(self, item_id: str) -> str:
        mapping = {
            "antitoxin_tonic": ("antitoxin_armed", "Thoth Antitoxin Draught"),
            "thoth_sun_lens": ("sun_lens_armed", "Temple of Thoth Solar-Prism Lantern"),
            "vault_anchor_ward": ("vault_anchor_armed", "Thil's Vault-Anchor Charm"),
            "alchemist_tinder": ("alchemist_tinder_armed", "Emporium Alchemical Fire-Flasks"),
        }
        if item_id not in mapping:
            raise ValueError(f"unknown_prep_item:{item_id}")
        flag_name, label = mapping[item_id]
        if getattr(self.state, flag_name):
            raise ValueError(f"prep_already_armed:{item_id}")
        qty = int(self.state.supply_stock.get(item_id, 0))
        if qty <= 0:
            raise ValueError(f"prep_out_of_stock:{item_id}")
        self.state.supply_stock[item_id] = qty - 1
        setattr(self.state, flag_name, True)
        return f"Prepared {label} for the next tactical encounter."

    def consume_armed_prep_after_combat(self) -> None:
        self.state.antitoxin_armed = bool(self.state.thil_rare_signet_owned)
        self.state.vault_anchor_armed = bool(self.state.thil_rare_signet_owned)
        self.state.sun_lens_armed = False
        self.state.alchemist_tinder_armed = False

    # -- Slice 1: Town Establishments --

    def hear_merry_legs_briefing(self) -> str:
        if self.state.location_id != "loc.bmci.merry_legs_hall":
            raise ValueError("must_be_at_merry_legs")
        if self.state.merry_legs_briefed:
            raise ValueError("merry_legs_already_briefed")
        self.state.merry_legs_briefed = True
        self._activate_clock("clock.bmci.honorable_men_breach")
        xp, _ = self._award_once("reward.bmci.merry_legs_briefing", xp=6000)
        self._tick(10)
        return (
            f"Brenna briefs you beside the Merry Legs hearth as the sunset floor show begins—flagging "
            f"Matthew Thanes's missing tolls, John Abrams's lost coastal packet, and Honorable Men whisperers "
            f"eyeing the old castle vaults (+{xp:,} XP)."
        )

    def eavesdrop_honorable_men_alcove(self) -> str:
        if self.state.location_id != "loc.bmci.merry_legs_hall":
            raise ValueError("must_be_at_merry_legs")
        if not self.state.merry_legs_briefed:
            raise ValueError("speak_with_brenna_first")
        if self.state.merry_legs_alcove_traced:
            raise ValueError("alcove_already_traced")
        self.state.merry_legs_alcove_traced = True
        self.state.honorable_men_cellar_found = True
        self._verify_fact(
            "fact.bmci.honorable_men_rackets",
            "Overheard Varek Vance's couriers in a curtained Merry Legs booth arranging harbor smuggling and deep-vault plans.",
        )
        xp, _ = self._award_once("reward.bmci.merry_legs_alcove", xp=8000)
        self._tick(20)
        return (
            f"From an adjoining curtained booth during the dwarf jugglers' finale, you trace Varek Vance's "
            f"couriers back to a false cooperage wall in the merchant quarter (+{xp:,} XP). "
            f"Route to the Company of Honorable Men Cellar unlocked."
        )

    def decipher_deep_vault_tally_thoth(self) -> str:
        if self.state.location_id != "loc.bmci.temple_of_thoth":
            raise ValueError("must_be_at_temple_of_thoth")
        if self.state.thoth_tally_deciphered:
            raise ValueError("tally_already_deciphered")
        fee = self.library_fee_gp()
        if self.state.party_gp < fee:
            raise ValueError(f"insufficient_gp_for_thoth_library:need={fee}")
        self.state.party_gp -= fee
        self.state.thoth_library_paid = True
        self.state.thoth_tally_deciphered = True
        self._verify_fact(
            "fact.bmci.thoth_vault_translation",
            "High Archivist Kestrel cross-checked the deep-vault tally against Bright Empire blueprints at the Temple of Thoth.",
        )
        self._delta_standing("faction.bm.greywood_court", 5, "ev.bmci.thoth_research", "Supported Temple of Thoth archival survey")
        unlocked = self._unlock_slice2_if_ready()
        xp, _ = self._award_once("reward.bmci.thoth_tally", xp=8000)
        self._tick(30)
        legacy_note = " Matching Darkheart's ciphered deep-vault tally confirms three sealed chambers behind the lower workroom." if self._cross_arc_legacy_tally else ""
        unlock_note = " The Deeper Undercastle descent is now ready to unseal!" if unlocked else ""
        return (
            f"Paid {fee} gp reading fee at the Temple of Thoth. High Archivist Kestrel translates the Bright Empire "
            f"counter-passphrases for the chambers behind the rubble-packed workroom stair (+{xp:,} XP).{legacy_note}{unlock_note}"
        )

    def authenticate_royal_seal_thoth(self) -> str:
        if self.state.location_id != "loc.bmci.temple_of_thoth":
            raise ValueError("must_be_at_temple_of_thoth")
        if not self.state.royal_seal_recovered:
            raise ValueError("driftwood_royal_seal_required")
        if self.state.thoth_royal_seal_verified:
            raise ValueError("royal_seal_already_authenticated")
        self.state.thoth_royal_seal_verified = True
        self._delta_standing("faction.bm.grand_kingdom", 10, "ev.bmci.royal_seal_auth", "Authenticated lost Grand Kingdom royal seal at Temple of Thoth")
        xp, _ = self._award_once("reward.bmci.thoth_seal", xp=6000)
        self._tick(20)
        maracan_note = " Kestrel notes this authentic royal seal cuts straight through Jorvik's slanted claims to Grand Kingdom envoys." if self._cross_arc_maracan_exposed else ""
        return (
            f"High Archivist Kestrel matches the gold necklace from Driftwood Isle against Grand Kingdom heraldic rolls—"
            f"confirming a genuine royal envoy's seal (+{xp:,} XP).{maracan_note}"
        )

    def consult_thil_emporium(self) -> str:
        if self.state.location_id != "loc.bmci.emporium_arcane":
            raise ValueError("must_be_at_emporium")
        if self.state.thil_consulted:
            raise ValueError("thil_already_consulted")
        self.state.thil_consulted = True
        self.state.abrams_recommendation_earned = True
        self._delta_standing("faction.bm.viz_club", 8, "ev.bmci.thil_appraisal", "Consulted Thil the Cowled on castle vaults and Viz")
        xp, _ = self._award_once("reward.bmci.thil_consult", xp=6000)
        self._tick(15)
        return (
            f"One-hundred-two-year-old Thil the Cowled reviews your dungeon bearings, shares his Bright Empire crucible "
            f"shutdown sigil, and writes a crisp harbor recommendation for John Abrams (+{xp:,} XP)."
        )

    def join_viz_club_at_emporium(self) -> str:
        if self.state.location_id != "loc.bmci.emporium_arcane":
            raise ValueError("must_be_at_emporium")
        by_inv = bool(self.state.viz_ledger.viz_club_invited)
        updated, cost, note = unlock_viz_club_access(
            self.state.viz_ledger,
            party_gp=self.state.party_gp,
            by_invitation=by_inv,
        )
        self.state.viz_ledger = updated
        self.state.party_gp -= cost
        return note

    def sell_viz_at_emporium(self, amount: int = 1) -> str:
        if self.state.location_id != "loc.bmci.emporium_arcane":
            raise ValueError("must_be_at_emporium")
        updated, gp_earned, note = sell_viz_to_mazardan(self.state.viz_ledger, amount=amount)
        self.state.viz_ledger = updated
        self.state.party_gp += gp_earned
        return f"Thil's apprentices brokered {amount} Shared Viz through Viz Club factors for {gp_earned:,} gp."

    def audit_thanes_caravan_ledger(self) -> str:
        if self.state.location_id != "loc.bmci.abrams_caravan_quarter":
            raise ValueError("must_be_at_abrams_quarter")
        if self.state.thanes_ledger_audited:
            raise ValueError("thanes_ledger_already_audited")
        self.state.thanes_ledger_audited = True
        self.state.abrams_recommendation_earned = True
        self.state.honorable_men_cellar_found = True
        self._activate_clock("clock.bmci.honorable_men_breach")
        self._verify_fact(
            "fact.bmci.honorable_men_rackets",
            "Audited Captain General Matthew Thanes's caravan manifests exposing Company of Honorable Men toll-skimming.",
        )
        self._delta_standing("faction.bm.rangers", 5, "ev.bmci.thanes_audit", "Secured Blackmarsh Company of Adventurers caravan routes")
        xp, gp = self._award_once("reward.bmci.thanes_audit", xp=8000, gp=150)
        self._tick(20)
        return (
            f"Captain General Matthew Thanes matches the forged gate tallies against his Greywood, Ostrobard, "
            f"Newcombe Shire, and Southland manifests, paying {gp} gp and handing you a signed recommendation "
            f"for John Abrams's coasters (+{xp:,} XP)."
        )

    def charter_abrams_coaster(self) -> str:
        if self.state.location_id != "loc.bmci.abrams_caravan_quarter":
            raise ValueError("must_be_at_abrams_quarter")
        if self.state.abrams_charter_active:
            raise ValueError("abrams_charter_already_active")
        if not self.state.abrams_recommendation_earned:
            raise ValueError("abrams_recommendation_required")
        fee = self.charter_fee_gp()
        if self.state.party_gp < fee:
            raise ValueError(f"insufficient_gp_for_abrams_charter:need={fee}")
        self.state.party_gp -= fee
        self.state.abrams_charter_active = True
        self._activate_clock("clock.bmci.grey_sea_storm_tide")
        self._tick(20)
        return (
            f"John Abrams accepts your recommendation and charters a swift one-mast Grey Sea coaster for {fee} gp. "
            f"Sea passages to Driftwood Isle, Thornbrush Island, and Sandstone Island are now open!"
        )

    def parley_honorable_men_cellar(self) -> str:
        if self.state.location_id != "loc.bmci.honorable_men_cellar":
            raise ValueError("must_be_at_honorable_men_cellar")
        if self.state.honorable_men_outcome != "unresolved":
            raise ValueError("honorable_men_already_resolved")
        self.state.honorable_men_outcome = "truce_pact"
        self.state.deep_vault_wax_key_owned = True
        self._resolve_clock("clock.bmci.honorable_men_breach", "Varek Vance traded the wax vault-key and halted caravan extortion.")
        self._delta_standing("faction.bm.honorable_men", 25, "ev.bmci.varek_truce", "Brokered civic truce & deep-vault key swap with Varek Vance")
        self._delta_standing("faction.bm.rangers", 5, "ev.bmci.thanes_routes_safe", "Halted Honorable Men extortion against Blackmarsh caravans")
        unlocked = self._unlock_slice2_if_ready()
        xp, gp = self._award_once("reward.bmci.honorable_men", xp=14000, gp=350)
        self._tick(30)
        extra = " With Thoth's translation in hand, the Deeper Undercastle descent is now open!" if unlocked else ""
        return (
            f"Varek Vance seals a pragmatic compact—handing over his wax-impressed deep-vault key, withdrawing thugs "
            f"from Matthew Thanes's caravans, and sharing {gp} gp in harbor intelligence (+{xp:,} XP).{extra}"
        )

    def record_honorable_men_combat_victory(self) -> str:
        if self.state.honorable_men_outcome != "unresolved":
            raise ValueError("honorable_men_already_resolved")
        self.state.honorable_men_outcome = "raided_combat"
        self.state.deep_vault_wax_key_owned = True
        self._resolve_clock("clock.bmci.honorable_men_breach", "Broken Company of Honorable Men cellar garrison and seized deep-vault key.")
        self._delta_standing("faction.bm.honorable_men", -30, "ev.bmci.varek_raid", "Raided Company of Honorable Men cellar")
        self._delta_standing("faction.bm.greywood_court", 12, "ev.bmci.council_cellar_sweep", "Disrupted illicit harbor rackets beneath Castle Blackmarsh")
        unlocked = self._unlock_slice2_if_ready()
        xp, gp = self._award_once("reward.bmci.honorable_men", xp=14000, gp=425)
        self.consume_armed_prep_after_combat()
        self._tick(10)
        extra = " The Deeper Undercastle descent is now ready to unseal!" if unlocked else ""
        return (
            f"Varek Vance's syndicate blades are broken across the brick cellar; you seize his wax-impressed deep-vault "
            f"key and {gp} gp in illicit toll-coin (+{xp:,} XP).{extra}"
        )

    # -- Slice 1: Unkeyed Grey Sea Geography Hooks --

    def search_driftwood_shipwreck(self) -> str:
        if self.state.location_id != "loc.bmci.driftwood_isle":
            raise ValueError("must_be_at_driftwood_isle")
        if self.state.driftwood_wreck_searched:
            raise ValueError("driftwood_wreck_already_searched")
        self.state.driftwood_wreck_searched = True
        self.state.royal_seal_recovered = True
        self._verify_fact(
            "fact.bmci.driftwood_royal_seal",
            "Recovered the Grand Kingdom royal seal necklace from the shipwrecked noble beneath wet seaweed on Driftwood Isle.",
        )
        xp, gp = self._award_once("reward.bmci.driftwood_wreck", xp=6000, gp=120)
        self._tick(30)
        return (
            f"Beneath wet kelp on Driftwood Isle's southeast peninsula, you give decent burial to the fallen Grand "
            f"Kingdom high noble and recover his gold Royal Seal Necklace alongside {gp} gp in salvage (+{xp:,} XP). "
            f"Bring the seal to High Archivist Kestrel at the Temple of Thoth to authenticate its lineage."
        )

    def calm_thornbrush_boar_trails(self) -> str:
        if self.state.location_id != "loc.bmci.thornbrush_island":
            raise ValueError("must_be_at_thornbrush_island")
        if self.state.thornbrush_outcome != "unresolved":
            raise ValueError("thornbrush_already_resolved")
        self.state.thornbrush_outcome = "trails_calmed"
        self._delta_standing("faction.bm.rangers", 6, "ev.bmci.thornbrush_calm", "Tracked Thornbrush Island game-trails without slaughtering the sounder")
        xp, gp = self._award_once("reward.bmci.thornbrush", xp=8000, gp=200)
        self._tick(30)
        return (
            f"Reading wind-scent and tusk-marks along the leeward briar maze, you skirt the resting wild boars cleanly "
            f"and haul out John Abrams's storm-tossed freight coffer and {gp} gp in salvaged coin (+{xp:,} XP)."
        )

    def record_thornbrush_combat_victory(self) -> str:
        if self.state.thornbrush_outcome != "unresolved":
            raise ValueError("thornbrush_already_resolved")
        self.state.thornbrush_outcome = "boars_cleared"
        xp, gp = self._award_once("reward.bmci.thornbrush", xp=8000, gp=225)
        self.consume_armed_prep_after_combat()
        self._tick(10)
        return (
            f"You break the charging wild-boar ambush in Thornbrush Island's thorny maze and recover John Abrams's "
            f"lost freight coffer and {gp} gp in salvage (+{xp:,} XP)."
        )

    def infiltrate_sandstone_chasms(self) -> str:
        if self.state.location_id != "loc.bmci.sandstone_island":
            raise ValueError("must_be_at_sandstone_island")
        if self.state.sandstone_outcome != "unresolved":
            raise ValueError("sandstone_already_resolved")
        self.state.sandstone_outcome = "chasms_infiltrated"
        self.state.deep_vault_wax_key_owned = True
        self._verify_fact(
            "fact.bmci.sandstone_smuggler_vault_key",
            "Infiltrated Sandstone Island's Sheltered Bay chasms and secured smugglers' Viz crates and Castle Blackmarsh vault key.",
        )
        self._resolve_clock("clock.bmci.grey_sea_storm_tide", "Secured Sandstone Island hoard before the Grey Sea squall broke.")
        added_viz = self._credit_viz("viz.bmci.sandstone_crates", 2, "imperial_crate")
        unlocked = self._unlock_slice2_if_ready()
        xp, gp = self._award_once("reward.bmci.sandstone", xp=10000, gp=300)
        self._tick(30)
        extra = " The Deeper Undercastle descent is now unlocked!" if unlocked else ""
        return (
            f"Slipping through Sandstone Island's fractured Sheltered Bay gullies under low tide, you outmaneuver "
            f"the sea-rovers, claim +{added_viz} Shared Viz and {gp} gp, and lift their wax-impressed deep-vault key (+{xp:,} XP).{extra}"
        )

    def record_sandstone_combat_victory(self) -> str:
        if self.state.sandstone_outcome != "unresolved":
            raise ValueError("sandstone_already_resolved")
        self.state.sandstone_outcome = "smugglers_cleared"
        self.state.deep_vault_wax_key_owned = True
        self._verify_fact(
            "fact.bmci.sandstone_smuggler_vault_key",
            "Cleared Sandstone Island's smuggler chasm hoard, recovering Viz crates and Castle Blackmarsh vault key.",
        )
        self._resolve_clock("clock.bmci.grey_sea_storm_tide", "Cleared Sandstone Island smuggler cleft ahead of the squall.")
        added_viz = self._credit_viz("viz.bmci.sandstone_crates", 2, "imperial_crate")
        unlocked = self._unlock_slice2_if_ready()
        xp, gp = self._award_once("reward.bmci.sandstone", xp=10000, gp=375)
        self.consume_armed_prep_after_combat()
        self._tick(10)
        extra = " The Deeper Undercastle descent is now unlocked!" if unlocked else ""
        return (
            f"With the pirate captain and Honorable Men lookouts defeated in Sandstone Island's chasms, you secure "
            f"+{added_viz} Shared Viz, {gp} gp in plundered freight, and the wax-impressed deep-vault key (+{xp:,} XP).{extra}"
        )

    # -- Slice 2: Deeper Undercastle (Atacyl's Legacy Slice 2) --

    def unseal_deep_vault_stair(self) -> str:
        if self.state.location_id != "loc.bmci.deep_vault_gallery":
            raise ValueError("must_be_at_deep_vault_gallery")
        if self.state.deep_vault_unsealed:
            raise ValueError("deep_vault_already_unsealed")
        self.state.deep_vault_unsealed = True
        self.state.slice_id = "slice2"
        xp, _ = self._award_once("reward.bmci.unseal_stair", xp=12000)
        self._tick(20)
        return (
            f"Under Warden Ilvaren Sael's elven gate-seal, masons clear the packed rubble behind the lower workroom "
            f"stair and turn the deep-vault key—opening Atacyl's forgotten lower levels for the first time in a century (+{xp:,} XP)."
        )

    def bind_construct_gallery_passphrase(self) -> str:
        if self.state.location_id != "loc.bmci.deep_vault_gallery":
            raise ValueError("must_be_at_deep_vault_gallery")
        if not self.state.deep_vault_unsealed:
            raise ValueError("unseal_deep_vault_stair_first")
        if self.state.gallery_outcome != "unresolved":
            raise ValueError("gallery_already_resolved")
        self.state.gallery_outcome = "passphrase_bound"
        xp, gp = self._award_once("reward.bmci.deep_gallery", xp=30000, gp=400)
        self._tick(20)
        return (
            f"Speaking High Archivist Kestrel's Bright Empire grounding phrase, you discharge the copper coils, "
            f"put the stitched Flesh Golem into dormant lock, and wedge the breathing reliquary Mimics shut, "
            f"recovering {gp} gp in intact silver instruments (+{xp:,} XP). Passage to the Sunken Blood-Scriptorium is open!"
        )

    def record_gallery_combat_victory(self) -> str:
        if self.state.gallery_outcome != "unresolved":
            raise ValueError("gallery_already_resolved")
        self.state.deep_vault_unsealed = True
        self.state.gallery_outcome = "combat_cleared"
        xp, gp = self._award_once("reward.bmci.deep_gallery", xp=30000, gp=450)
        self.consume_armed_prep_after_combat()
        self._tick(10)
        return (
            f"The stitched Flesh Golem, adhesive reliquary Mimics, and drifting Specters lie shattered across the "
            f"basalt gallery; you claim {gp} gp in Bright Empire instruments (+{xp:,} XP). Passage to the Sunken Blood-Scriptorium is open!"
        )

    def survey_blood_scriptorium(self) -> str:
        if self.state.location_id != "loc.bmci.deep_vault_scriptorium":
            raise ValueError("must_be_at_blood_scriptorium")
        if self.state.scriptorium_surveyed:
            raise ValueError("scriptorium_already_surveyed")
        self.state.scriptorium_surveyed = True
        xp, _ = self._award_once("reward.bmci.survey_scriptorium", xp=12000)
        self._tick(15)
        return (
            f"You inspect the century-dry glass retorts and rusted courtyard mirror-shafts above the Sunken "
            f"Blood-Scriptorium—confirming these starved Vampire Spawn were sealed down here a century ago when "
            f"Atacyl fell, not sent by any living master (+{xp:,} XP)."
        )

    def banish_scriptorium_mirror_daylight(self) -> str:
        if self.state.location_id != "loc.bmci.deep_vault_scriptorium":
            raise ValueError("must_be_at_blood_scriptorium")
        if not self.state.scriptorium_surveyed:
            raise ValueError("survey_scriptorium_first")
        if self.state.scriptorium_outcome != "unresolved":
            raise ValueError("scriptorium_already_resolved")
        self.state.scriptorium_outcome = "mirror_banished"
        added_viz = self._credit_viz("viz.bmci.scriptorium_retorts", 2, "spring_water")
        xp, gp = self._award_once("reward.bmci.scriptorium", xp=32000, gp=450)
        self._tick(20)
        return (
            f"Cranking the brass courtyard mirror-shafts open floods the Sunken Blood-Scriptorium with midday sun—"
            f"turning the entombed Vampire Spawn and vault Shadows to pale dust while yielding +{added_viz} Shared Viz "
            f"and {gp} gp in preserved archive coin (+{xp:,} XP). The inner bronze seal into Atacyl's Viz Crucible is open!"
        )

    def record_scriptorium_combat_victory(self) -> str:
        if self.state.scriptorium_outcome != "unresolved":
            raise ValueError("scriptorium_already_resolved")
        self.state.scriptorium_surveyed = True
        self.state.scriptorium_outcome = "combat_cleared"
        added_viz = self._credit_viz("viz.bmci.scriptorium_retorts", 2, "spring_water")
        xp, gp = self._award_once("reward.bmci.scriptorium", xp=32000, gp=525)
        self.consume_armed_prep_after_combat()
        self._tick(10)
        return (
            f"Both entombed Vampire Spawn and the clinging vault Shadows are destroyed; you harvest +{added_viz} "
            f"Shared Viz from the glowing retorts and {gp} gp in sealed strongboxes (+{xp:,} XP). The inner seal "
            f"into Atacyl's Viz Crucible is open!"
        )

    def inspect_crucible_plinth(self) -> str:
        if self.state.location_id != "loc.bmci.deep_vault_crucible":
            raise ValueError("must_be_at_viz_crucible")
        if self.state.crucible_plinth_inspected:
            raise ValueError("crucible_plinth_already_inspected")
        self.state.crucible_plinth_inspected = True
        self._verify_fact(
            "fact.bmci.helmet_unconfirmed_empty_plinth",
            "Inspected Atacyl's empty velvet plinth and cracked trial ledgers inside the Viz Crucible—the rumored mind-control helmet remains unproved.",
        )
        xp, _ = self._award_once("reward.bmci.inspect_crucible", xp=6000)
        self._tick(15)
        return (
            f"Behind the glowing alembic pillars sits only an empty velvet plinth beneath a cracked glass bell "
            f"and Atacyl's abandoned trial notes—proving no rumored crown of mind-control waits down here (+{xp:,} XP)."
        )

    def stabilize_crucible_shutdown(self) -> str:
        if self.state.location_id != "loc.bmci.deep_vault_crucible":
            raise ValueError("must_be_at_viz_crucible")
        if not self.state.crucible_plinth_inspected:
            raise ValueError("inspect_crucible_plinth_first")
        if self.state.crucible_outcome != "unresolved":
            raise ValueError("crucible_already_resolved")
        self.state.crucible_outcome = "stabilized_shutdown"
        self._verify_fact(
            "fact.bmci.deep_vault_cleared",
            "Stabilized Atacyl's Viz Crucible using Thil the Cowled's Bright Empire shutdown sigil and completed the deep-vault chart.",
        )
        added_viz = self._credit_viz("viz.bmci.crucible_alembics", 3, "iridescent_rock")
        xp, gp = self._award_once("reward.bmci.crucible", xp=20000, gp=500)
        self._tick(20)
        return (
            f"Invoking Thil the Cowled's Bright Empire shutdown sigil across the three alembic pillars quiets the "
            f"Clay Golem sentinel, lays the lingering undead to rest, and distills +{added_viz} Shared Viz plus "
            f"{gp} gp in sealed treasury ingots (+{xp:,} XP). Report to Governor Tyrilas to seal the Civic Accord!"
        )

    def record_crucible_combat_victory(self) -> str:
        if self.state.crucible_outcome != "unresolved":
            raise ValueError("crucible_already_resolved")
        self.state.crucible_plinth_inspected = True
        self.state.crucible_outcome = "sentinel_defeated"
        self._verify_fact(
            "fact.bmci.deep_vault_cleared",
            "Defeated the Clay Golem sentinel, Wraith, and Vampire Spawn guarding Atacyl's Sealed Viz Crucible.",
        )
        added_viz = self._credit_viz("viz.bmci.crucible_alembics", 3, "iridescent_rock")
        xp, gp = self._award_once("reward.bmci.crucible", xp=20000, gp=600)
        self.consume_armed_prep_after_combat()
        self._tick(10)
        return (
            f"The acid-vented Clay Golem, Wraith, and entombed Vampire Spawn fall across the octagonal floor; you "
            f"decant +{added_viz} Shared Viz from the alembic pillars and secure {gp} gp in imperial bullion (+{xp:,} XP). "
            f"Seal the Castle Blackmarsh Civic Accord before Governor Tyrilas!"
        )

    def seal_civic_accord(
        self,
        choice: Literal["council_and_thoth", "grand_kingdom_and_guilds", "civic_compact_amnesty"] = "council_and_thoth",
    ) -> str:
        if self.state.arc_debriefed:
            raise ValueError("civic_accord_already_sealed")
        if self.slice2_resolved_count() < 3:
            raise ValueError("all_three_deep_vaults_must_be_cleared_first")
        self.state.civic_accord_choice = choice
        self.state.arc_debriefed = True
        self._resolve_clock("clock.bmci.honorable_men_breach", "Deep vaults cleared and settled under open civic accord.")
        if choice == "council_and_thoth":
            self._delta_standing("faction.bm.greywood_court", 15, "ev.bmci.accord_council", "Entrusted Deep Vault archive to Governor Tyrilas and Temple of Thoth")
            self._delta_standing("faction.bm.viz_club", 10, "ev.bmci.accord_viz", "Shared Bright Empire crucible findings with Viz Club")
            choice_note = "Governor Tyrilas and High Archivist Kestrel receive the full deep-vault archive, funding repairs to the Temple of Thoth."
        elif choice == "grand_kingdom_and_guilds":
            self._delta_standing("faction.bm.grand_kingdom", 15, "ev.bmci.accord_gk", "Returned Driftwood Royal Seal and deep-vault ledger to Grand Kingdom envoys & merchant guilds")
            self._delta_standing("faction.bm.rangers", 10, "ev.bmci.accord_rangers", "Backed Abrams and Matthew Thanes's open frontier charters")
            choice_note = "John Abrams, Captain General Matthew Thanes, and Grand Kingdom envoys receive the verified royal seal and open trade guarantees."
        else:
            self._delta_standing("faction.bm.honorable_men", 15, "ev.bmci.accord_compact", "Negotiated lawful civic amnesty bringing dispossessed houses under open council charter")
            self._delta_standing("faction.bm.greywood_court", 10, "ev.bmci.accord_peace", "Stabilized Castle Blackmarsh quarters through civic compact")
            choice_note = "Governor Tyrilas signs a civic compact folding the dispossessed houses back into lawful town representation."
        xp, gp = self._award_once("reward.bmci.civic_accord", xp=8000, gp=400)
        self._tick(20)
        return (
            f"Castle Blackmarsh Civic Accord sealed! {choice_note} Earned {gp} gp and +{xp:,} XP "
            f"(Total arc progress: {self.state.party_xp:,} XP, {self.state.viz_ledger.total_viz} Shared Viz)."
        )
