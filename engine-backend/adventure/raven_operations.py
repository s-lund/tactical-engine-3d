"""Standalone Deterministic Runtime & Schema-13 Adapters for Blackmarsh — Raven Pressure & Resistance (L6–10).

Implements both Phase 1 connected vertical slices:
- Slice 1 (*Hydra Crisis*): 1602 Wessex Keep, 1905 Rinisar's Camp, 1701 Hydra Tide-Cave (L6–L8).
- Slice 2 (*Tribute Network & Raven HQ*): 1911 Bateaters, 2109 Tribute Place (Grill Q2 Kinkaris),
  2207 King Suduk & Shaman G'mung, 2306 Taldane outlook, and 1807 Raven HQ 3-Lever climax (L8–L10).

Rules authority: ``rules/SRD_CC_v5.2.pdf`` exclusively (see repo-root ``NOTICE``).
Standalone Phase 1 contract: imports ZERO shared engine/campaign/Borders/Legacy modules (`main.py`,
`game*.py`, `campaign_*.py`, `district*.py`, `k1_factions.py`, `k3_travel.py`), while emitting pure
Schema-13-compatible K1/K3 descriptors and Schema-13 save payloads for seamless sequential integration.
"""
from __future__ import annotations

from pathlib import Path
import random
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_serializer

from adventure.raven_balance import encounter_srd_xp
from adventure.loader import load_catalog_fast as load_catalog
from srd.creatures_raven import (
    AUTARCH_ELANA,
    KING_SUDUK,
    KINKARIS,
    ORC_BERSERKER,
    ORC_BRUISER,
    ORC_GUARD_VETERAN,
    ORC_RAIDER,
    RAVEN_ARCANIST,
    RAVEN_BY_ID,
    RAVEN_ELF_SCOUT,
    RAVEN_ELVEN_BLADE,
    RAVEN_SHADOW_INFILTRATOR,
    RINISAR_ANOTHIL,
    SHAMAN_GMUNG,
    RavenBlock,
)

# ---------------------------------------------------------------------------
# Canonical Schema, Clocks, Routes, Equipment & Reward Constants
# ---------------------------------------------------------------------------

RAVEN_SCHEMA_VERSION = 13
ROUNDS_PER_HOUR = 600
ROUNDS_PER_LONG_REST = 4800
ROUNDS_PER_DAY = 14400
HYDRA_DRIVE_DEADLINE_ROUNDS = 4 * ROUNDS_PER_DAY  # 57,600 rounds (4 days), hook-triggered

# Mutually exclusive & once-only party XP / GP constants (CONTRACTS.md & EXPECTATIONS.json)
S1_SCOUT_XP = 900
S1_1905_COMBAT_TOTAL_XP = 3500
S1_1905_SPLIT_BONUS_XP = 900
S1_1905_SABOTAGE_ROUT_XP = 3200
S1_1701_HYDRA_COMBAT_XP = 3900
S1_1701_HYDRA_SEAL_XP = 3400
S1_DISPATCH_DELIVERY_XP = 1700
S1_DISPATCH_DELIVERY_GP = 100
S1_COMMISSION_PARTIAL_XP = 3500
S1_COMMISSION_PARTIAL_GP = 200
S1_COMMISSION_FULL_XP = 8000
S1_COMMISSION_FULL_GP = 450

S2_1911_SKIRMISH_XP = 3000
S2_1911_PARLEY_XP = 2800
S2_2109_COMBAT_TOTAL_XP = 3900
S2_2109_GUARD_SPLIT_BONUS_XP = 800
S2_2109_BLACKMAIL_ROUT_XP = 3500
S2_2207_HOSTILE_XP = 6100
S2_2207_ALLIANCE_XP = 5500
S2_1807_SLAVE_UPRISING_XP = 3500
S2_1807_RIVAL_SPLIT_XP = 3000
S2_1807_TRUCE_XP = 5200
S2_SCYTHEBACK_DELIVERY_XP = 1800
S2_SCYTHEBACK_DELIVERY_GP = 200
S2_COMMISSION_PARTIAL_XP = 1500
S2_COMMISSION_PARTIAL_GP = 250
S2_COMMISSION_FULL_XP = 3000
S2_COMMISSION_FULL_GP = 650

SLICE1_LOCATIONS = frozenset({
    "loc.bm.harbor",
    "loc.bmr.wessex_keep",
    "loc.bmr.rinisar_ridge",
    "loc.bmr.rinisar_camp",
    "loc.bmr.hydra_approach",
    "loc.bmr.hydra_cave",
})

SLICE2_LOCATIONS = SLICE1_LOCATIONS | frozenset({
    "loc.bmr.bateater_hollow",
    "loc.bmr.tribute_gate",
    "loc.bmr.tribute_hall",
    "loc.bmr.bloodcrusher_ledge",
    "loc.bmr.taldane_ridge",
    "loc.bmr.raven_ravines",
    "loc.bmr.raven_stockade",
    "loc.bmr.elana_sanctum",
})

# Bidirectional measured K3 edges: (a, b) -> (duration_rounds, gate_kind, gate_key, gp_cost)
SLICE1_EDGES: dict[tuple[str, str], tuple[int, str | None, str | None, int]] = {
    ("loc.bm.harbor", "loc.bmr.wessex_keep"): (4800, None, None, 0),
    ("loc.bmr.wessex_keep", "loc.bmr.rinisar_ridge"): (3600, "quest_active", "s1", 0),
    ("loc.bmr.rinisar_ridge", "loc.bmr.rinisar_camp"): (20, "quest_active", "s1", 0),
    ("loc.bmr.wessex_keep", "loc.bmr.hydra_approach"): (1800, "quest_active", "s1", 0),
    ("loc.bmr.rinisar_ridge", "loc.bmr.hydra_approach"): (3000, "quest_active", "s1", 0),
    ("loc.bmr.hydra_approach", "loc.bmr.hydra_cave"): (10, "quest_active", "s1", 0),
}

SLICE2_EXTRA_EDGES: dict[tuple[str, str], tuple[int, str | None, str | None, int]] = {
    ("loc.bmr.wessex_keep", "loc.bmr.bateater_hollow"): (14400, "quest_active", "s2", 0),
    ("loc.bmr.bateater_hollow", "loc.bmr.tribute_gate"): (2400, "quest_active", "s2", 0),
    ("loc.bmr.tribute_gate", "loc.bmr.tribute_hall"): (10, "quest_active", "s2", 0),
    ("loc.bmr.tribute_gate", "loc.bmr.bloodcrusher_ledge"): (2400, "quest_active", "s2", 0),
    ("loc.bmr.bloodcrusher_ledge", "loc.bmr.taldane_ridge"): (1200, "quest_active", "s2", 0),
    ("loc.bmr.rinisar_ridge", "loc.bmr.raven_ravines"): (3000, "quest_active", "s1_and_s2", 0),
    ("loc.bmr.tribute_gate", "loc.bmr.raven_ravines"): (3600, "quest_active", "s2", 0),
    ("loc.bmr.raven_ravines", "loc.bmr.raven_stockade"): (10, "quest_active", "s2", 0),
    ("loc.bmr.raven_ravines", "loc.bmr.elana_sanctum"): (10, "quest_active", "s2", 0),
}

# Exact SRD 5.2 Equipment & Weights (rules/SRD_CC_v5.2.pdf pp. 90-100)
ITEM_WEIGHTS_LB: dict[str, float] = {
    "item.bmr.rinisar_dispatch": 1.0,
    "item.bmr.kinkaris_double_ledger": 2.0,
    "item.bmr.scytheback_cipher": 1.0,
    "alchemists_fire": 1.0,
    "oil_flask": 1.0,
    "torch": 1.0,
    "lantern_hooded": 2.0,
    "potion_of_healing": 0.5,
    "potion_of_greater_healing": 0.5,
    "potion_of_superior_healing": 0.5,
    "scroll_fireball": 0.1,
    "scroll_wall_of_fire": 0.1,
    "chain_shirt": 20.0,
    "breastplate": 20.0,
    "half_plate": 40.0,
    "plate": 65.0,
    "splint": 60.0,
    "chain_mail": 55.0,
    "hide": 12.0,
    "leather": 10.0,
    "studded_leather": 13.0,
    "shield": 6.0,
    "longbow": 2.0,
    "shortsword": 2.0,
    "longsword": 3.0,
    "greatsword": 6.0,
    "greataxe": 7.0,
    "heavy_crossbow": 18.0,
    "light_crossbow": 5.0,
    "mace": 4.0,
    "javelin": 2.0,
    "arcane_focus": 1.0,
}

# Wessex Quartermaster catalog (SRD 5.2 pp. 94-100: bundles keep exact silver prices integer)
WESSEX_SHOP_CATALOG: dict[str, dict[str, Any]] = {
    "alchemists_fire": {
        "grant_item": "alchemists_fire",
        "grant_qty": 1,
        "base_price_gp": 50,
        "initial_stock": 6,
        "srd_page": 94,
    },
    "oil_bundle_10": {
        "grant_item": "oil_flask",
        "grant_qty": 10,
        "base_price_gp": 1,  # 10 × 1 SP = 1 GP (SRD 5.2 p. 98)
        "initial_stock": 4,
        "srd_page": 98,
    },
    "torch_bundle_10": {
        "grant_item": "torch",
        "grant_qty": 10,
        "base_price_gp": 1,  # 10 × 1 SP = 1 GP (SRD 5.2 p. 100)
        "initial_stock": 4,
        "srd_page": 100,
    },
    "lantern_hooded": {
        "grant_item": "lantern_hooded",
        "grant_qty": 1,
        "base_price_gp": 5,
        "initial_stock": 4,
        "srd_page": 97,
    },
    "potion_of_healing": {
        "grant_item": "potion_of_healing",
        "grant_qty": 1,
        "base_price_gp": 50,
        "initial_stock": 6,
        "srd_page": 99,
    },
    "potion_of_greater_healing": {
        "grant_item": "potion_of_greater_healing",
        "grant_qty": 1,
        "base_price_gp": 250,
        "initial_stock": 3,
        "srd_page": 99,
    },
}

CACHES: dict[str, dict[str, Any]] = {
    "cache.bmr.hydra_bank_salvage": {
        "location": "loc.bmr.hydra_cave",
        "requires_encounter": "encounter.bmr.hydra_cave",
        "forbids_mode": "fire_seal",
        "dc": 14,
        "gp": 65,
        "items": {"chain_shirt": 1, "oil_flask": 2, "potion_of_healing": 1},
    },
    "cache.bmr.rinisar_quarter_chest": {
        "location": "loc.bmr.rinisar_camp",
        "requires_encounter": "encounter.bmr.rinisar_camp",
        "forbids_mode": None,
        "dc": 14,
        "gp": 110,
        "items": {"breastplate": 1, "longbow": 1, "alchemists_fire": 1, "potion_of_greater_healing": 1},
    },
    "cache.bmr.tribute_strongbox": {
        "location": "loc.bmr.tribute_hall",
        "requires_encounter": "encounter.bmr.tribute_place",
        "forbids_mode": None,
        "dc": 15,
        "gp": 240,
        "items": {"half_plate": 1, "potion_of_greater_healing": 1, "scroll_fireball": 1},
    },
    "cache.bmr.elana_armory_coffer": {
        "location": "loc.bmr.elana_sanctum",
        "requires_encounter": "encounter.bmr.elana_sanctum",
        "forbids_mode": None,
        "dc": 15,
        "gp": 320,
        "items": {"plate": 1, "potion_of_superior_healing": 1, "scroll_wall_of_fire": 1},
    },
}

SCROLL_CLASS_ELIGIBILITY: dict[str, tuple[str, ...]] = {
    "scroll_fireball": ("sorcerer", "wizard"),
    "scroll_wall_of_fire": ("druid", "sorcerer", "wizard"),
}

# Pure Schema-13 Compatible Descriptors (no runtime imports from k1_factions / k3_travel needed)
RAVEN_K1_FACTIONS: tuple[dict[str, Any], ...] = (
    {
        "id": "faction.bm.raven",
        "name": "Brotherhood of the Raven",
        "source_anchor": "blackmarsh.hex.1807 (RTF L351-354)",
        "headquarters_hex": "1807",
        "leader_name": "Autarch Elana",
        "initial_reputation": -60,
        "distinct_from": ("faction.bm.greywood_court", "faction.bm.rangers"),
    },
    {
        "id": "faction.bm.ostrobards",
        "name": "Ostrobard Marches (Wessex Keep)",
        "source_anchor": "blackmarsh.hex.1602 (RTF L340-342)",
        "headquarters_hex": "1602",
        "leader_name": "Bedewald the Atheling",
        "initial_reputation": 25,
        "allied_factions": ("faction.bm.castle_blackmarsh", "faction.bm.rangers"),
        "opposed_factions": ("faction.bm.raven",),
    },
)

RAVEN_K1_KNOWLEDGE: tuple[dict[str, Any], ...] = (
    {
        "id": "rumor.bm.12",
        "summary": "Beware of those who march underneath the Raven's wings.",
        "canonical_truth": "true",
        "source_anchor": "blackmarsh.rumor.12 (RTF L138)",
        "related_factions": ("faction.bm.raven", "faction.bm.ostrobards"),
    },
    {
        "id": "fact.bm.1905.hydra_plot_broken",
        "summary": "Rinisar Anothil's 1905 Raven camp plotted to drive the 1701 tide-hydra across Wessex steadings.",
        "canonical_truth": "true",
        "source_anchor": "blackmarsh.hex.1905 (RTF L359-360)",
        "related_factions": ("faction.bm.raven", "faction.bm.ostrobards"),
    },
    {
        "id": "fact.bm.2109.kinkaris_skimming",
        "summary": "Tribute collector Kinkaris holds a Lawful Raven writ while covertly skimming a third of Orc tribute.",
        "canonical_truth": "true",
        "source_anchor": "blackmarsh.hex.2109 (RTF L371-373, Grill Q2)",
        "related_factions": ("faction.bm.raven",),
    },
    {
        "id": "fact.bm.1807.scytheback_cipher",
        "summary": "Red dragon Scytheback views the Brotherhood of the Raven enclave as expendable western vanguard pawns.",
        "canonical_truth": "true",
        "source_anchor": "blackmarsh.hex.2105 (RTF L367-370)",
        "related_factions": ("faction.bm.raven", "faction.bm.ostrobards", "faction.bm.castle_blackmarsh"),
    },
)

RAVEN_K1_WITNESS_REPORTS: dict[str, dict[str, Any]] = {
    "report.bmr.hydra_plot_bedewald": {
        "report_id": "report.bmr.hydra_plot_bedewald",
        "subject_id": "fact.bm.1905.hydra_plot_broken",
        "recipient_faction": "faction.bm.ostrobards",
        "stance": "truthful",
        "standing_deltas": {
            "faction.bm.ostrobards": 25,
            "faction.bm.rangers": 10,
            "faction.bm.raven": -15,
        },
        "requires_verified_or_witnessed": True,
        "witness_actors": ("actor.bmr.bedewald",),
    },
    "report.bmr.raven_hq_broken": {
        "report_id": "report.bmr.raven_hq_broken",
        "subject_id": "fact.bm.1807.scytheback_cipher",
        "recipient_faction": "faction.bm.ostrobards",
        "stance": "truthful",
        "standing_deltas": {
            "faction.bm.ostrobards": 30,
            "faction.bm.castle_blackmarsh": 20,
            "faction.bm.rangers": 15,
            "faction.bm.greywood_court": 10,
            "faction.bm.raven": -30,
        },
        "requires_verified_or_witnessed": True,
        "witness_actors": ("actor.bmr.bedewald", "actor.bmr.elana"),
    },
}

RAVEN_K3_CLOCKS: tuple[dict[str, Any], ...] = (
    {
        "clock_id": "clock.bmr.hydra_drive",
        "label": "Rinisar's Hydra Drive",
        "source_anchor": "blackmarsh.hex.1905 (RTF L359-360)",
        "trigger_mode": "hook_triggered",
        "deadline_rounds": HYDRA_DRIVE_DEADLINE_ROUNDS,
    },
)

RAVEN_K3_LARGE_FORCES: tuple[dict[str, Any], ...] = (
    {
        "stage_id": "force.bmr.bateaters_1911",
        "kind": "vanguard_outriders",
        "encounter_id": "encounter.bmr.bateaters",
        "morale_impact": 1,
        "max_tactical_enemies": 7,
    },
    {
        "stage_id": "force.bmr.bloodcrushers_2207",
        "kind": "command_tent_strike",
        "encounter_id": "encounter.bmr.bloodcrushers",
        "morale_impact": 2,
        "max_tactical_enemies": 4,
    },
    {
        "stage_id": "force.bmr.slaves_1807",
        "kind": "supply_or_signal_sabotage",
        "encounter_id": None,
        "morale_impact": 3,
        "max_tactical_enemies": 6,
    },
    {
        "stage_id": "force.bmr.raven_1807",
        "kind": "command_tent_strike",
        "encounter_id": "encounter.bmr.elana_sanctum",
        "morale_impact": 3,
        "max_tactical_enemies": 5,
    },
)


# ---------------------------------------------------------------------------
# Strict State Models
# ---------------------------------------------------------------------------


class StrictRavenModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class RavenHeroState(StrictRavenModel):
    id: str
    name: str
    class_kit: str
    level: int = Field(ge=6, le=10)
    xp: int = Field(default=14000, ge=0)
    hp: int = Field(ge=0)
    hp_max: int = Field(ge=1)
    strength: int = Field(default=10, ge=1, le=30)
    dexterity: int = Field(default=10, ge=1, le=30)
    intelligence: int = Field(default=10, ge=1, le=30)
    wisdom: int = Field(default=10, ge=1, le=30)
    charisma: int = Field(default=10, ge=1, le=30)
    athletics_proficient: bool = False
    stealth_proficient: bool = False
    sleight_of_hand_proficient: bool = False
    perception_proficient: bool = False
    persuasion_proficient: bool = False
    deception_proficient: bool = False
    intimidation_proficient: bool = False
    has_fire_magic: bool = False
    dead: bool = False
    inventory: dict[str, int] = Field(default_factory=dict)

    def is_living(self) -> bool:
        return (not self.dead) and self.hp > 0

    def ability_mod(self, score: int) -> int:
        return (score - 10) // 2

    def proficiency_bonus(self) -> int:
        return 4 if self.level >= 9 else 3  # SRD 5.2 p. 23: L5–8 = +3, L9–12 = +4

    def skill_bonus(self, skill: str) -> int:
        pb = self.proficiency_bonus()
        if skill == "athletics":
            return self.ability_mod(self.strength) + (pb if self.athletics_proficient else 0)
        if skill == "stealth":
            return self.ability_mod(self.dexterity) + (pb if self.stealth_proficient else 0)
        if skill == "sleight_of_hand":
            return self.ability_mod(self.dexterity) + (pb if self.sleight_of_hand_proficient else 0)
        if skill == "perception":
            return self.ability_mod(self.wisdom) + (pb if self.perception_proficient else 0)
        if skill == "persuasion":
            return self.ability_mod(self.charisma) + (pb if self.persuasion_proficient else 0)
        if skill == "deception":
            return self.ability_mod(self.charisma) + (pb if self.deception_proficient else 0)
        if skill == "intimidation":
            return self.ability_mod(self.charisma) + (pb if self.intimidation_proficient else 0)
        raise ValueError(f"unknown_skill:{skill}")

    def carry_capacity_lb(self) -> float:
        return float(self.strength * 15)

    def carried_weight_lb(self) -> float:
        return round(
            sum(ITEM_WEIGHTS_LB.get(item_id, 1.0) * qty for item_id, qty in self.inventory.items() if qty > 0),
            2,
        )

    def can_carry_added(self, item_id: str, qty: int = 1) -> bool:
        added = ITEM_WEIGHTS_LB.get(item_id, 1.0) * qty
        return self.carried_weight_lb() + added <= self.carry_capacity_lb() + 1e-9

    def add_item(self, item_id: str, qty: int = 1) -> None:
        if qty <= 0:
            raise ValueError("non_positive_item_qty")
        if not self.can_carry_added(item_id, qty):
            raise ValueError(f"carry_capacity_exceeded:{self.id}:{item_id}")
        self.inventory[item_id] = self.inventory.get(item_id, 0) + qty

    def consume_item(self, item_id: str, qty: int = 1) -> None:
        have = self.inventory.get(item_id, 0)
        if have < qty:
            raise ValueError(f"missing_item:{self.id}:{item_id}")
        if have == qty:
            del self.inventory[item_id]
        else:
            self.inventory[item_id] = have - qty

    def can_cast_scroll(self, scroll_id: str) -> bool:
        return self.class_kit in SCROLL_CLASS_ELIGIBILITY.get(scroll_id, ())


def _default_shop_stock() -> dict[str, int]:
    return {k: int(v["initial_stock"]) for k, v in WESSEX_SHOP_CATALOG.items()}


class RavenSlice1State(StrictRavenModel):
    """Deterministic Slice 1 state for 1602 Wessex Keep, 1905 Rinisar's Camp, and 1701 Hydra Cave."""

    schema_version: int = RAVEN_SCHEMA_VERSION
    slice_id: Literal["slice1", "slice2"] = "slice1"
    location: str = "loc.bmr.wessex_keep"
    heroes: list[RavenHeroState]
    gold_gp: int = Field(default=600, ge=0)
    party_xp: int = Field(default=0, ge=0)
    clock_rounds: int = Field(default=0, ge=0)

    # K1 Standing & Epistemic Locks
    ostrobards_standing: int = 25
    raven_standing: int = -60
    rumor_12_status: Literal["heard", "verified_true"] = "heard"
    rumor_13_stays_false: Literal[True] = True
    greywood_distinct_from_raven: Literal[True] = True

    # Slice 1 Quest & Field Flags
    quest_hydra_crisis: Literal["unavailable", "offered", "active", "partial", "full", "abandoned"] = "unavailable"
    quest_rinisar_dispatch: Literal["unavailable", "active", "delivered"] = "unavailable"
    hydra_drive_clock_status: Literal["dormant", "ticking", "escalated", "defused"] = "dormant"
    hydra_drive_elapsed_rounds: int = Field(default=0, ge=0)
    fact_wessex_briefed: bool = False
    fact_hydra_drive_broken: bool = False
    fact_rinisar_split: bool = False
    fact_hydra_sealed: bool = False
    observations: set[str] = Field(default_factory=set)
    resolved_encounters: dict[str, str] = Field(default_factory=dict)

    # Once-only Locks, Documents, Caches & Shop
    claimed_rewards: dict[str, int] = Field(default_factory=dict)
    claimed_gp: dict[str, int] = Field(default_factory=dict)
    documents_collected: set[str] = Field(default_factory=set)
    documents_delivered: set[str] = Field(default_factory=set)
    caches_attempted: dict[str, list[int]] = Field(default_factory=dict)
    caches_collected: set[str] = Field(default_factory=set)
    salvage_claimed: set[str] = Field(default_factory=set)
    shop_stock: dict[str, int] = Field(default_factory=_default_shop_stock)
    failed_cooldowns: set[str] = Field(default_factory=set)
    witness_reports_filed: set[str] = Field(default_factory=set)
    last_text_ids: list[str] = Field(default_factory=list)

    @field_serializer(
        "observations",
        "documents_collected",
        "documents_delivered",
        "caches_collected",
        "salvage_claimed",
        "failed_cooldowns",
        "witness_reports_filed",
        when_used="json",
    )
    def _serialize_sorted_set(self, value: set[str]) -> list[str]:
        return sorted(value)


class RavenSlice2State(RavenSlice1State):
    """Seamless Slice 2 state (1911/2109/2207/2306/1807) accepting from_slice1_snapshot() or L8+ entry."""

    slice_id: Literal["slice1", "slice2"] = "slice2"
    slice1_completed_before_entry: bool = False
    quest_raven_resistance: Literal[
        "unavailable", "offered", "active", "partial", "full_combat", "full_truce", "abandoned"
    ] = "unavailable"
    quest_scytheback_intel: Literal["unavailable", "active", "delivered"] = "unavailable"

    # 3-Lever HQ Isolation & Large-Force Abstractions
    fact_bateaters_halted: bool = False
    fact_kinkaris_neutralized: bool = False
    kinkaris_resolution: Literal["unresolved", "blackmail_rout", "leveraged", "direct"] = "unresolved"
    fact_kinkaris_skimming_known: bool = False
    fact_bloodcrushers_halted: bool = False
    fact_suduk_allied: bool = False
    slave_revolt_tier: int = Field(default=0, ge=0, le=3)
    completed_revolt_steps: set[str] = Field(default_factory=set)
    fact_raven_council_split: bool = False
    fact_scytheback_whisper: bool = False
    fact_taldane_observed: bool = False

    @field_serializer("completed_revolt_steps", when_used="json")
    def _serialize_revolt_steps(self, value: set[str]) -> list[str]:
        return sorted(value)

    def lever_tribute_disrupted(self) -> bool:
        return self.fact_kinkaris_neutralized and (self.fact_bateaters_halted or self.fact_bloodcrushers_halted)

    def lever_slave_revolt(self) -> bool:
        return self.slave_revolt_tier >= 3

    def lever_council_split(self) -> bool:
        return self.fact_raven_council_split

    def active_hq_levers(self) -> int:
        return (
            int(self.lever_tribute_disrupted())
            + int(self.lever_slave_revolt())
            + int(self.lever_council_split())
        )

    def elana_encounter_key(self) -> Literal["raven_hq_unweakened", "raven_hq_two_lever", "raven_hq_three_lever"]:
        levers = self.active_hq_levers()
        if levers >= 3:
            return "raven_hq_three_lever"
        if levers == 2:
            return "raven_hq_two_lever"
        return "raven_hq_unweakened"

    @classmethod
    def from_slice1_snapshot(cls, s1: RavenSlice1State) -> RavenSlice2State:
        """Promote a mid-arc or completed Slice 1 snapshot into Slice 2 cleanly."""
        data = s1.model_dump()
        data["slice_id"] = "slice2"
        data["slice1_completed_before_entry"] = s1.quest_hydra_crisis == "full"
        return cls.model_validate(data)


class RavenActionResult(StrictRavenModel):
    state: Any
    text_ids: list[str]
    xp_awarded: int = 0
    gp_delta: int = 0
    clock_delta: int = 0
    details: dict[str, Any] = Field(default_factory=dict)


# ---------------------------------------------------------------------------
# Internal Helpers
# ---------------------------------------------------------------------------


def _living_heroes(state: RavenSlice1State) -> list[RavenHeroState]:
    return [h for h in state.heroes if h.is_living()]


def _require_living_hero(state: RavenSlice1State, hero_id: str) -> RavenHeroState:
    hero = next((h for h in state.heroes if h.id == hero_id), None)
    if hero is None:
        raise ValueError(f"unknown_hero:{hero_id}")
    if not hero.is_living():
        raise ValueError(f"hero_not_living:{hero_id}")
    return hero


def _award_party_xp_once(state: RavenSlice1State, reward_id: str, total_xp: int) -> int:
    """Pay cumulative delta up to ``total_xp`` cleanly; never double-pays."""
    prev = state.claimed_rewards.get(reward_id, 0)
    delta = max(0, total_xp - prev)
    if delta > 0:
        state.claimed_rewards[reward_id] = prev + delta
        state.party_xp += delta
        living = _living_heroes(state)
        per_hero = delta // len(living) if living else 0
        for hero in living:
            hero.xp += per_hero
    return delta


def _award_party_gp_once(state: RavenSlice1State, reward_id: str, total_gp: int) -> int:
    prev = state.claimed_gp.get(reward_id, 0)
    delta = max(0, total_gp - prev)
    if delta > 0:
        state.claimed_gp[reward_id] = prev + delta
        state.gold_gp += delta
    return delta


def _standing_tier(val: int) -> str:
    if val >= 50:
        return "allied"
    if val >= 20:
        return "cordial"
    if val <= -50:
        return "hostile"
    if val <= -20:
        return "wary"
    return "neutral"


def wessex_price_multiplier(ostrobards_standing: int) -> float:
    return {
        "allied": 0.85,
        "cordial": 0.90,
        "neutral": 1.00,
        "wary": 1.15,
        "hostile": 1.30,
    }[_standing_tier(ostrobards_standing)]


def _wessex_price_gp(state: RavenSlice1State, base_gp: int) -> int:
    return max(1, int(round(base_gp * wessex_price_multiplier(state.ostrobards_standing))))


def _valid_locations(state: RavenSlice1State) -> frozenset[str]:
    return SLICE2_LOCATIONS if isinstance(state, RavenSlice2State) else SLICE1_LOCATIONS


def _edge_spec(state: RavenSlice1State, src: str, dst: str) -> tuple[int, str | None, str | None, int] | None:
    edges = dict(SLICE1_EDGES)
    if isinstance(state, RavenSlice2State):
        edges.update(SLICE2_EXTRA_EDGES)
    if (src, dst) in edges:
        return edges[(src, dst)]
    if (dst, src) in edges:
        return edges[(dst, src)]
    return None


def _advance_clock(state: RavenSlice1State, rounds: int, extra_texts: list[str]) -> None:
    if rounds <= 0:
        return
    state.clock_rounds += rounds
    # clock.bmr.hydra_drive ONLY ticks when hook-triggered in active Slice 1 play while unresolved!
    if (
        state.hydra_drive_clock_status == "ticking"
        and state.quest_hydra_crisis == "active"
        and not state.fact_hydra_drive_broken
        and "encounter.bmr.hydra_cave" not in state.resolved_encounters
    ):
        state.hydra_drive_elapsed_rounds += rounds
        if state.hydra_drive_elapsed_rounds >= HYDRA_DRIVE_DEADLINE_ROUNDS:
            state.hydra_drive_clock_status = "escalated"
            extra_texts.append("bmr.msg.clock_escalated")


def _apply_combat_damage(state: RavenSlice1State, hp_damage_by_hero: dict[str, int] | None) -> None:
    if not hp_damage_by_hero:
        return
    for hero_id, dmg in hp_damage_by_hero.items():
        if dmg < 0:
            raise ValueError("negative_damage_amount")
        hero = _require_living_hero(state, hero_id)
        hero.hp = max(0, hero.hp - dmg)
        if hero.hp == 0:
            hero.dead = True
    if not _living_heroes(state):
        raise ValueError("party_defeated_no_victory_payout")


def _grant_recoverable_enemy_gear(
    recipient: RavenHeroState,
    blocks: tuple[RavenBlock, ...],
    *,
    preferred_only: tuple[str, ...] | None = None,
) -> list[str]:
    """Grant exact SRD recoverable gear from slain Humanoid foes (never exceeds capacity)."""
    granted: list[str] = []
    for block in blocks:
        if block.creature_type != "humanoid":
            continue
        for gear_id in block.gear:
            if preferred_only is not None and gear_id not in preferred_only:
                continue
            if recipient.can_carry_added(gear_id, 1):
                recipient.add_item(gear_id, 1)
                granted.append(gear_id)
    return granted


def _roll_d20(rng: random.Random | None) -> int:
    return (rng or random.Random()).randint(1, 20)


def _hero_has_fire_capability(hero: RavenHeroState) -> bool:
    return (
        hero.has_fire_magic
        or hero.inventory.get("alchemists_fire", 0) > 0
        or hero.inventory.get("oil_flask", 0) > 0
        or hero.inventory.get("torch", 0) > 0
    )


def describe_location_text_id(state: RavenSlice1State) -> str:
    """Return exact approved ``blackmarsh_raven`` narration ID for the current node/state."""
    loc = state.location
    if loc == "loc.bm.harbor":
        return "bmr.harbor_origin.description"
    if loc == "loc.bmr.wessex_keep":
        return "bmr.wessex_keep.cleared" if state.quest_hydra_crisis == "full" else "bmr.wessex_keep.description"
    if loc == "loc.bmr.rinisar_ridge":
        return "bmr.rinisar_ridge.description"
    if loc == "loc.bmr.rinisar_camp":
        if "encounter.bmr.rinisar_camp" in state.resolved_encounters:
            return "bmr.rinisar_camp.cleared"
        return "bmr.rinisar_camp.split" if state.fact_rinisar_split else "bmr.rinisar_camp.guarded"
    if loc == "loc.bmr.hydra_approach":
        return "bmr.hydra_approach.description"
    if loc == "loc.bmr.hydra_cave":
        if state.fact_hydra_sealed:
            return "bmr.hydra_cave.sealed"
        if "encounter.bmr.hydra_cave" in state.resolved_encounters:
            return "bmr.hydra_cave.cleared"
        return "bmr.hydra_cave.guarded"
    if isinstance(state, RavenSlice2State):
        if loc == "loc.bmr.bateater_hollow":
            return "bmr.bateater_hollow.allied" if state.fact_bateaters_halted else "bmr.bateater_hollow.guarded"
        if loc == "loc.bmr.tribute_gate":
            return "bmr.tribute_gate.cleared" if state.fact_kinkaris_neutralized else "bmr.tribute_gate.guarded"
        if loc == "loc.bmr.tribute_hall":
            return "bmr.tribute_hall.cleared" if state.fact_kinkaris_neutralized else "bmr.tribute_hall.guarded"
        if loc == "loc.bmr.bloodcrusher_ledge":
            if state.fact_suduk_allied:
                return "bmr.bloodcrusher_ledge.allied"
            if state.resolved_encounters.get("encounter.bmr.bloodcrushers") == "hostile_combat":
                return "bmr.bloodcrusher_ledge.cleared"
            return "bmr.bloodcrusher_ledge.guarded"
        if loc == "loc.bmr.taldane_ridge":
            return "bmr.taldane_ridge.description"
        if loc == "loc.bmr.raven_ravines":
            if state.quest_raven_resistance in ("full_combat", "full_truce"):
                return "bmr.raven_ravines.cleared"
            return "bmr.raven_ravines.split" if state.fact_raven_council_split else "bmr.raven_ravines.guarded"
        if loc == "loc.bmr.raven_stockade":
            return "bmr.raven_stockade.uprising" if state.lever_slave_revolt() else "bmr.raven_stockade.guarded"
        if loc == "loc.bmr.elana_sanctum":
            return (
                "bmr.elana_sanctum.cleared"
                if "encounter.bmr.elana_sanctum" in state.resolved_encounters
                else "bmr.elana_sanctum.guarded"
            )
    raise ValueError(f"unknown_location:{loc}")


# ---------------------------------------------------------------------------
# Slice 1 Atomic Operations (`1602` · `1905` · `1701`)
# ---------------------------------------------------------------------------


def offer_slice1_commission(state: RavenSlice1State) -> RavenActionResult:
    """Bedewald the Atheling offers Slice 1 Hydra Crisis with explicit Fire warning & Greywood distinction."""
    if state.location != "loc.bmr.wessex_keep":
        raise ValueError("must_be_at_wessex_keep")
    if state.quest_hydra_crisis != "unavailable":
        raise ValueError(f"slice1_commission_already_{state.quest_hydra_crisis}")
    nxt = state.model_copy(deep=True)
    nxt.quest_hydra_crisis = "offered"
    texts = [
        "bmr.bedewald.offer",
        "bmr.bedewald.fire_warning",
        "bmr.bedewald.greywood_distinction",
    ]
    nxt.last_text_ids = texts
    return RavenActionResult(state=nxt, text_ids=texts)


def accept_slice1_commission(state: RavenSlice1State) -> RavenActionResult:
    """Accept Slice 1 coastal defense charter; clock.bmr.hydra_drive stays dormant until field entry."""
    if state.location != "loc.bmr.wessex_keep":
        raise ValueError("must_be_at_wessex_keep")
    if state.quest_hydra_crisis != "offered":
        raise ValueError("slice1_commission_must_be_offered_first")
    nxt = state.model_copy(deep=True)
    nxt.quest_hydra_crisis = "active"
    nxt.fact_wessex_briefed = True
    texts = ["bmr.bedewald.fire_warning"]
    nxt.last_text_ids = texts
    return RavenActionResult(state=nxt, text_ids=texts)


def buy_wessex_supply(state: RavenSlice1State, catalog_item_id: str, hero_id: str) -> RavenActionResult:
    """Purchase exact SRD 5.2 Fire gear or potions from shop.bmr.wessex with stock, gp, & capacity checks."""
    if state.location != "loc.bmr.wessex_keep":
        raise ValueError("must_be_at_wessex_keep")
    if catalog_item_id not in WESSEX_SHOP_CATALOG:
        raise ValueError(f"unknown_shop_item:{catalog_item_id}")
    if state.shop_stock.get(catalog_item_id, 0) <= 0:
        raise ValueError(f"shop_out_of_stock:{catalog_item_id}")
    spec = WESSEX_SHOP_CATALOG[catalog_item_id]
    price_gp = _wessex_price_gp(state, int(spec["base_price_gp"]))
    if state.gold_gp < price_gp:
        raise ValueError("insufficient_gold_for_wessex_supply")

    nxt = state.model_copy(deep=True)
    hero = _require_living_hero(nxt, hero_id)
    hero.add_item(str(spec["grant_item"]), int(spec["grant_qty"]))
    nxt.gold_gp -= price_gp
    nxt.shop_stock[catalog_item_id] -= 1
    texts = ["bmr.wessex_keep.shop_brief"]
    nxt.last_text_ids = texts
    return RavenActionResult(
        state=nxt,
        text_ids=texts,
        gp_delta=-price_gp,
        details={"item": spec["grant_item"], "qty": spec["grant_qty"], "price_gp": price_gp},
    )


def travel(state: RavenSlice1State, destination: str) -> RavenActionResult:
    """Move atomically along a declared bidirectional edge, validating locks and hook-triggered clocks."""
    if destination not in _valid_locations(state):
        raise ValueError(f"unknown_location:{destination}")
    if not _living_heroes(state):
        raise ValueError("no_living_heroes")
    spec = _edge_spec(state, state.location, destination)
    if spec is None:
        raise ValueError(f"no_route:{state.location}->{destination}")
    rounds, gate_kind, gate_key, gp_cost = spec
    if gate_kind == "quest_active" and gate_key in ("s1", "s1_and_s2"):
        if state.quest_hydra_crisis in ("unavailable", "offered"):
            raise ValueError("route_locked:quest.bmr.hydra_crisis")
    if gate_kind == "quest_active" and gate_key in ("s2", "s1_and_s2"):
        if not isinstance(state, RavenSlice2State) or state.quest_raven_resistance in ("unavailable", "offered"):
            raise ValueError("route_locked:quest.bmr.raven_resistance")
    if gp_cost > 0 and state.gold_gp < gp_cost:
        raise ValueError("insufficient_gold_for_travel")

    nxt = state.model_copy(deep=True)
    nxt.gold_gp -= gp_cost
    nxt.location = destination
    # Activate hook-triggered drive clock strictly upon first field deployment into 1905/1701!
    if (
        destination in {"loc.bmr.rinisar_ridge", "loc.bmr.rinisar_camp", "loc.bmr.hydra_approach", "loc.bmr.hydra_cave"}
        and nxt.quest_hydra_crisis == "active"
        and nxt.hydra_drive_clock_status == "dormant"
        and not nxt.fact_hydra_drive_broken
        and "encounter.bmr.hydra_cave" not in nxt.resolved_encounters
    ):
        nxt.hydra_drive_clock_status = "ticking"

    texts = [describe_location_text_id(nxt)]
    _advance_clock(nxt, rounds, texts)
    nxt.last_text_ids = texts
    return RavenActionResult(state=nxt, text_ids=texts, gp_delta=-gp_cost, clock_delta=rounds)


def take_rest(state: RavenSlice1State, kind: Literal["short", "long"]) -> RavenActionResult:
    """Enforce deterministic sanctuary, overlook, hostile, and interior rest boundaries."""
    loc = state.location
    if kind == "short":
        allowed = loc in {"loc.bm.harbor", "loc.bmr.wessex_keep", "loc.bmr.rinisar_ridge", "loc.bmr.hydra_approach"}
        if isinstance(state, RavenSlice2State):
            if loc in {"loc.bmr.bateater_hollow", "loc.bmr.taldane_ridge"}:
                allowed = True
            elif loc == "loc.bmr.tribute_gate" and state.fact_kinkaris_neutralized:
                allowed = True
            elif loc == "loc.bmr.bloodcrusher_ledge" and (state.fact_suduk_allied or state.fact_bloodcrushers_halted):
                allowed = True
        if not allowed:
            raise ValueError("short_rest_not_allowed_here")
        rounds, cost_gp = ROUNDS_PER_HOUR, 0
    else:
        if loc not in {"loc.bm.harbor", "loc.bmr.wessex_keep"}:
            raise ValueError("long_rest_requires_sanctuary")
        cost_gp = 0 if state.quest_hydra_crisis == "full" else 10
        if state.gold_gp < cost_gp:
            raise ValueError("insufficient_gold_for_long_rest")
        rounds = ROUNDS_PER_LONG_REST

    nxt = state.model_copy(deep=True)
    nxt.gold_gp -= cost_gp
    for hero in _living_heroes(nxt):
        hero.hp = hero.hp_max
    nxt.failed_cooldowns.clear()
    texts: list[str] = []
    _advance_clock(nxt, rounds, texts)
    nxt.last_text_ids = texts
    return RavenActionResult(state=nxt, text_ids=texts, gp_delta=-cost_gp, clock_delta=rounds)


def observe_site(state: RavenSlice1State) -> RavenActionResult:
    """Perform safe exterior scouting at 1905 Ridge, 1701 Stony Shelf, or 2306 Taldane Spur."""
    loc = state.location
    if loc not in {"loc.bmr.rinisar_ridge", "loc.bmr.hydra_approach", "loc.bmr.taldane_ridge"}:
        raise ValueError("no_scouting_vantage_here")
    nxt = state.model_copy(deep=True)
    texts: list[str] = []
    xp = 0
    if loc in {"loc.bmr.rinisar_ridge", "loc.bmr.hydra_approach"}:
        obs_key = f"obs.{loc}"
        nxt.observations.add(obs_key)
        xp = _award_party_xp_once(nxt, "reward.bmr.s1_scout_intel", S1_SCOUT_XP)
        texts.append("bmr.msg.hydra_observed" if loc == "loc.bmr.hydra_approach" else "bmr.rinisar_ridge.description")
    elif isinstance(nxt, RavenSlice2State) and loc == "loc.bmr.taldane_ridge":
        nxt.fact_taldane_observed = True
        texts.append("bmr.msg.taldane_observed")
    nxt.last_text_ids = texts
    return RavenActionResult(state=nxt, text_ids=texts, xp_awarded=xp)


def sabotage_1905_camp(
    state: RavenSlice1State,
    hero_id: str,
    method: Literal["stealth", "sleight_of_hand", "oil_fire"],
    mode: Literal["split_only", "full_rout"],
    *,
    rng: random.Random | None = None,
) -> RavenActionResult:
    """Sabotage Rinisar's drake-musk pots and horns to split pickets or rout the camp without pitched battle."""
    if state.location not in {"loc.bmr.rinisar_ridge", "loc.bmr.rinisar_camp"}:
        raise ValueError("must_be_at_1905_camp_or_ridge")
    if "encounter.bmr.rinisar_camp" in state.resolved_encounters:
        raise ValueError("1905_camp_already_resolved")
    if state.fact_rinisar_split and mode == "split_only":
        raise ValueError("1905_camp_already_split")

    cd_key = f"sabotage_1905:{hero_id}"
    if cd_key in state.failed_cooldowns:
        raise ValueError("hero_must_short_rest_before_retry")

    nxt = state.model_copy(deep=True)
    hero = _require_living_hero(nxt, hero_id)
    if method == "oil_fire":
        if hero.inventory.get("oil_flask", 0) > 0:
            hero.consume_item("oil_flask", 1)
        else:
            donor = next(
                (h for h in nxt.heroes if not h.dead and h.inventory.get("oil_flask", 0) > 0),
                None,
            )
            if donor is None:
                raise ValueError(f"missing_item:{hero_id}:oil_flask")
            donor.consume_item("oil_flask", 1)
        bonus = hero.skill_bonus("stealth") + 3
    else:
        bonus = hero.skill_bonus(method)

    dc = 14 if mode == "full_rout" else 13
    roll = _roll_d20(rng)
    total = roll + bonus
    succeeded = total >= dc
    texts: list[str] = []
    xp = 0

    if not succeeded:
        nxt.failed_cooldowns.add(cd_key)
        _advance_clock(nxt, 10, texts)
        nxt.last_text_ids = texts
        return RavenActionResult(
            state=nxt,
            text_ids=texts,
            clock_delta=10,
            details={"succeeded": False, "roll": roll, "total": total, "dc": dc},
        )

    nxt.fact_hydra_drive_broken = True
    nxt.hydra_drive_clock_status = "defused"
    if mode == "split_only":
        nxt.fact_rinisar_split = True
        xp = _award_party_xp_once(nxt, "reward.bmr.1905_camp", S1_1905_SPLIT_BONUS_XP)
        texts.append("bmr.rinisar_camp.split")
    else:
        nxt.fact_rinisar_split = True
        nxt.resolved_encounters["encounter.bmr.rinisar_camp"] = "sabotage_rout"
        xp = _award_party_xp_once(nxt, "reward.bmr.1905_camp", S1_1905_SABOTAGE_ROUT_XP)
        texts.extend(["bmr.rinisar.routed", "bmr.rinisar_camp.cleared"])
    _advance_clock(nxt, 10, texts)
    nxt.last_text_ids = texts
    return RavenActionResult(
        state=nxt,
        text_ids=texts,
        xp_awarded=xp,
        clock_delta=10,
        details={"succeeded": True, "roll": roll, "total": total, "dc": dc, "mode": mode},
    )


def resolve_1905_combat(
    state: RavenSlice1State,
    *,
    hp_damage_by_hero: dict[str, int] | None = None,
    claim_loot: bool = False,
    recipient_hero_id: str | None = None,
) -> RavenActionResult:
    """Resolve bounded 1905 Rinisar camp fight (`rinisar_camp_split` or `rinisar_camp_alerted`)."""
    if state.location != "loc.bmr.rinisar_camp":
        raise ValueError("must_be_at_1905_camp")
    if "encounter.bmr.rinisar_camp" in state.resolved_encounters:
        raise ValueError("1905_camp_already_resolved")

    nxt = state.model_copy(deep=True)
    _apply_combat_damage(nxt, hp_damage_by_hero)

    enc_key = "rinisar_camp_split" if nxt.fact_rinisar_split else "rinisar_camp_alerted"
    srd_xp = encounter_srd_xp(enc_key)
    xp = _award_party_xp_once(nxt, "reward.bmr.1905_camp", S1_1905_COMBAT_TOTAL_XP)
    nxt.resolved_encounters["encounter.bmr.rinisar_camp"] = enc_key
    nxt.fact_hydra_drive_broken = True
    nxt.hydra_drive_clock_status = "defused"

    granted: list[str] = []
    if claim_loot:
        recipient = _require_living_hero(nxt, recipient_hero_id or _living_heroes(nxt)[0].id)
        blocks = (RINISAR_ANOTHIL,) if enc_key == "rinisar_camp_split" else (RINISAR_ANOTHIL, RAVEN_ELVEN_BLADE)
        granted = _grant_recoverable_enemy_gear(
            recipient,
            blocks,
            preferred_only=("longsword", "longbow", "arcane_focus", "chain_shirt"),
        )

    texts = ["bmr.rinisar_camp.cleared"]
    _advance_clock(nxt, 10, texts)
    nxt.last_text_ids = texts
    return RavenActionResult(
        state=nxt,
        text_ids=texts,
        xp_awarded=xp,
        clock_delta=10,
        details={"encounter_key": enc_key, "srd_combat_xp": srd_xp, "recoverable_gear": granted},
    )


def retreat_from_hydra_cave(state: RavenSlice1State) -> RavenActionResult:
    """Guaranteed 1-round tactical withdrawal from 1701 Hydra Cave back to Stony Shelf."""
    if state.location != "loc.bmr.hydra_cave":
        raise ValueError("must_be_in_hydra_cave_to_retreat")
    if not _living_heroes(state):
        raise ValueError("no_living_heroes")
    nxt = state.model_copy(deep=True)
    nxt.location = "loc.bmr.hydra_approach"
    texts = ["bmr.ending.ordered_retreat", "bmr.hydra_approach.description"]
    _advance_clock(nxt, 1, texts)
    nxt.last_text_ids = texts
    return RavenActionResult(state=nxt, text_ids=texts, clock_delta=1)


def resolve_1701_hydra(
    state: RavenSlice1State,
    method: Literal["combat", "fire_seal"],
    *,
    hero_id: str | None = None,
    rng: random.Random | None = None,
    fire_applied: bool = True,
    hp_damage_by_hero: dict[str, int] | None = None,
) -> RavenActionResult:
    """Resolve 1701 Hydra Cave via exact SRD combat OR post-drive-break Fire chimney seal."""
    if state.location != "loc.bmr.hydra_cave":
        raise ValueError("must_be_in_hydra_cave")
    if "encounter.bmr.hydra_cave" in state.resolved_encounters:
        raise ValueError("1701_hydra_already_resolved")

    nxt = state.model_copy(deep=True)
    texts: list[str] = []

    if method == "combat":
        _apply_combat_damage(nxt, hp_damage_by_hero)
        nxt.resolved_encounters["encounter.bmr.hydra_cave"] = "combat"
        xp = _award_party_xp_once(nxt, "reward.bmr.1701_hydra", S1_1701_HYDRA_COMBAT_XP)
        if fire_applied:
            texts.append("bmr.msg.fire_suppression_note")
        texts.append("bmr.hydra_cave.cleared")
        _advance_clock(nxt, 10, texts)
        nxt.last_text_ids = texts
        return RavenActionResult(
            state=nxt,
            text_ids=texts,
            xp_awarded=xp,
            clock_delta=10,
            details={"encounter_key": "hydra_cave", "lootable_gear": []},  # Monsters carry zero manufactured gear
        )

    # Fire-assisted tactical chimney seal requires drive already broken + hero fire source + DC 15 Athletics
    if not nxt.fact_hydra_drive_broken:
        raise ValueError("hydra_seal_requires_1905_drive_broken")
    actor = _require_living_hero(nxt, hero_id or _living_heroes(nxt)[0].id)
    if not _hero_has_fire_capability(actor):
        raise ValueError("hydra_seal_requires_fire_source")
    if not actor.has_fire_magic and actor.inventory.get("oil_flask", 0) > 0:
        actor.consume_item("oil_flask", 1)
    elif not actor.has_fire_magic and actor.inventory.get("alchemists_fire", 0) > 0:
        actor.consume_item("alchemists_fire", 1)

    roll = _roll_d20(rng)
    total = roll + actor.skill_bonus("athletics")
    if total < 15:
        _advance_clock(nxt, 10, texts)
        nxt.last_text_ids = texts
        return RavenActionResult(
            state=nxt,
            text_ids=texts,
            clock_delta=10,
            details={"succeeded": False, "roll": roll, "total": total, "dc": 15},
        )

    nxt.fact_hydra_sealed = True
    nxt.resolved_encounters["encounter.bmr.hydra_cave"] = "fire_seal"
    xp = _award_party_xp_once(nxt, "reward.bmr.1701_hydra", S1_1701_HYDRA_SEAL_XP)
    texts.extend(["bmr.msg.fire_suppression_note", "bmr.hydra_cave.sealed"])
    _advance_clock(nxt, 10, texts)
    nxt.last_text_ids = texts
    return RavenActionResult(
        state=nxt,
        text_ids=texts,
        xp_awarded=xp,
        clock_delta=10,
        details={"succeeded": True, "roll": roll, "total": total, "dc": 15, "lootable_gear": []},
    )


def collect_document(state: RavenSlice1State, item_id: str, hero_id: str) -> RavenActionResult:
    """Collect a guaranteed non-hidden plot evidence document when its location condition holds."""
    if item_id in state.documents_collected:
        raise ValueError(f"document_already_collected:{item_id}")
    nxt = state.model_copy(deep=True)
    hero = _require_living_hero(nxt, hero_id)

    if item_id == "item.bmr.rinisar_dispatch":
        if nxt.location != "loc.bmr.rinisar_camp" or "encounter.bmr.rinisar_camp" not in nxt.resolved_encounters:
            raise ValueError("rinisar_dispatch_requires_resolved_1905")
        doc_text = "bmr.doc.rinisar_dispatch"
        if nxt.quest_rinisar_dispatch == "unavailable":
            nxt.quest_rinisar_dispatch = "active"
    elif isinstance(nxt, RavenSlice2State) and item_id == "item.bmr.kinkaris_double_ledger":
        if nxt.location != "loc.bmr.tribute_hall":
            raise ValueError("must_be_in_tribute_hall")
        if not nxt.fact_kinkaris_neutralized and not nxt.fact_kinkaris_skimming_known:
            raise ValueError("ledger_must_be_stolen_or_unblocked_first")
        doc_text = "bmr.doc.kinkaris_double_ledger"
    elif isinstance(nxt, RavenSlice2State) and item_id == "item.bmr.scytheback_cipher":
        if nxt.location != "loc.bmr.elana_sanctum" or "encounter.bmr.elana_sanctum" not in nxt.resolved_encounters:
            raise ValueError("scytheback_cipher_requires_resolved_1807")
        doc_text = "bmr.doc.scytheback_cipher"
        if nxt.quest_scytheback_intel == "unavailable":
            nxt.quest_scytheback_intel = "active"
    else:
        raise ValueError(f"unknown_document:{item_id}")

    hero.add_item(item_id, 1)
    nxt.documents_collected.add(item_id)
    nxt.last_text_ids = [doc_text]
    return RavenActionResult(state=nxt, text_ids=[doc_text], details={"document": item_id})


def deliver_document(state: RavenSlice1State, item_id: str) -> RavenActionResult:
    """Deliver recovered intelligence document to Bedewald at 1602 Wessex Keep."""
    if state.location != "loc.bmr.wessex_keep":
        raise ValueError("must_be_at_wessex_keep")
    if item_id not in state.documents_collected or not any(h.inventory.get(item_id, 0) > 0 for h in state.heroes):
        raise ValueError("document_not_carried")
    if item_id in state.documents_delivered:
        raise ValueError(f"document_already_delivered:{item_id}")

    nxt = state.model_copy(deep=True)
    for hero in nxt.heroes:
        if hero.inventory.get(item_id, 0) > 0:
            hero.consume_item(item_id, 1)
            break

    nxt.documents_delivered.add(item_id)
    if item_id == "item.bmr.rinisar_dispatch":
        nxt.quest_rinisar_dispatch = "delivered"
        nxt.rumor_12_status = "verified_true"
        nxt.fact_hydra_drive_broken = True
        xp = _award_party_xp_once(nxt, "reward.bmr.s1_dispatch_delivery", S1_DISPATCH_DELIVERY_XP)
        gp = _award_party_gp_once(nxt, "reward.bmr.s1_dispatch_delivery", S1_DISPATCH_DELIVERY_GP)
        texts = ["bmr.bedewald.dispatch_received", "bmr.msg.rumor12_verified"]
    elif isinstance(nxt, RavenSlice2State) and item_id == "item.bmr.scytheback_cipher":
        nxt.quest_scytheback_intel = "delivered"
        nxt.fact_scytheback_whisper = True
        xp = _award_party_xp_once(nxt, "reward.bmr.s2_scytheback_delivery", S2_SCYTHEBACK_DELIVERY_XP)
        gp = _award_party_gp_once(nxt, "reward.bmr.s2_scytheback_delivery", S2_SCYTHEBACK_DELIVERY_GP)
        texts = ["bmr.bedewald.scytheback_received"]
    else:
        raise ValueError(f"not_deliverable_document:{item_id}")

    nxt.last_text_ids = texts
    return RavenActionResult(state=nxt, text_ids=texts, xp_awarded=xp, gp_delta=gp)


def collect_cache(
    state: RavenSlice1State,
    cache_id: str,
    hero_id: str,
    *,
    rng: random.Random | None = None,
) -> RavenActionResult:
    """Attempt an optional Perception-gated cache once per hero visit, honoring weight capacity."""
    if cache_id not in CACHES:
        raise ValueError(f"unknown_cache:{cache_id}")
    if cache_id in state.caches_collected:
        raise ValueError(f"cache_already_collected:{cache_id}")
    spec = CACHES[cache_id]
    if state.location != spec["location"]:
        raise ValueError(f"wrong_location_for_cache:{cache_id}")
    req_enc = spec["requires_encounter"]
    if req_enc not in state.resolved_encounters:
        raise ValueError(f"encounter_must_be_resolved:{req_enc}")
    if spec["forbids_mode"] and state.resolved_encounters[req_enc] == spec["forbids_mode"]:
        raise ValueError(f"cache_inaccessible_after:{spec['forbids_mode']}")

    nxt = state.model_copy(deep=True)
    hero = _require_living_hero(nxt, hero_id)
    attempt_key = f"{cache_id}:{hero_id}"
    if attempt_key in nxt.caches_attempted:
        raise ValueError(f"cache_already_attempted_by_hero:{attempt_key}")

    roll = _roll_d20(rng)
    total = roll + hero.skill_bonus("perception")
    nxt.caches_attempted[attempt_key] = [roll, total]
    if total < int(spec["dc"]):
        nxt.last_text_ids = []
        return RavenActionResult(
            state=nxt,
            text_ids=[],
            details={"found": False, "roll": roll, "total": total, "dc": spec["dc"]},
        )

    added_items: dict[str, int] = {}
    for item_id, qty in spec["items"].items():
        if hero.can_carry_added(item_id, qty):
            hero.add_item(item_id, qty)
            added_items[item_id] = qty
    gp = int(spec["gp"])
    nxt.gold_gp += gp
    nxt.caches_collected.add(cache_id)
    nxt.last_text_ids = []
    return RavenActionResult(
        state=nxt,
        text_ids=[],
        gp_delta=gp,
        details={"found": True, "roll": roll, "total": total, "items": added_items},
    )


def settle_slice1_commission(
    state: RavenSlice1State,
    mode: Literal["partial", "full", "abandon"],
) -> RavenActionResult:
    """Settle quest.bmr.hydra_crisis at 1602, paying exact delta on Partial -> Full upgrades."""
    if state.location != "loc.bmr.wessex_keep":
        raise ValueError("must_be_at_wessex_keep")
    if state.quest_hydra_crisis in ("unavailable", "offered", "abandoned", "full"):
        raise ValueError(f"cannot_settle_slice1_in_state:{state.quest_hydra_crisis}")

    nxt = state.model_copy(deep=True)
    if mode == "abandon":
        nxt.quest_hydra_crisis = "abandoned"
        nxt.hydra_drive_clock_status = "defused"
        nxt.last_text_ids = []
        return RavenActionResult(state=nxt, text_ids=[])

    camp_done = "encounter.bmr.rinisar_camp" in nxt.resolved_encounters
    hydra_done = "encounter.bmr.hydra_cave" in nxt.resolved_encounters

    if mode == "partial":
        if not (camp_done or hydra_done):
            raise ValueError("partial_requires_1905_or_1701_progress")
        if nxt.quest_hydra_crisis == "partial":
            raise ValueError("slice1_partial_already_settled")
        nxt.quest_hydra_crisis = "partial"
        xp = _award_party_xp_once(nxt, "reward.bmr.s1_commission", S1_COMMISSION_PARTIAL_XP)
        gp = _award_party_gp_once(nxt, "reward.bmr.s1_commission", S1_COMMISSION_PARTIAL_GP)
        nxt.ostrobards_standing += 10
        texts = ["bmr.bedewald.slice1_partial", "bmr.ending.slice1_partial"]
        nxt.last_text_ids = texts
        return RavenActionResult(state=nxt, text_ids=texts, xp_awarded=xp, gp_delta=gp)

    # Full settlement
    if not (camp_done and hydra_done):
        raise ValueError("full_requires_both_1905_and_1701_resolved")
    nxt.quest_hydra_crisis = "full"
    nxt.hydra_drive_clock_status = "defused"
    xp = _award_party_xp_once(nxt, "reward.bmr.s1_commission", S1_COMMISSION_FULL_XP)
    gp = _award_party_gp_once(nxt, "reward.bmr.s1_commission", S1_COMMISSION_FULL_GP)
    if "report.bmr.hydra_plot_bedewald" not in nxt.witness_reports_filed:
        nxt.witness_reports_filed.add("report.bmr.hydra_plot_bedewald")
        nxt.ostrobards_standing += 25
        nxt.raven_standing -= 15
    texts = ["bmr.bedewald.slice1_full", "bmr.ending.slice1_complete"]
    nxt.last_text_ids = texts
    return RavenActionResult(state=nxt, text_ids=texts, xp_awarded=xp, gp_delta=gp)


# ---------------------------------------------------------------------------
# Slice 2 Atomic Operations (`1911` · `2109` · `2207` · `2306` · `1807`)
# ---------------------------------------------------------------------------


def offer_slice2_commission(state: RavenSlice2State) -> RavenActionResult:
    """Offer Slice 2 regional resistance contract (standalone L8+ entry OR post-Slice-1)."""
    if state.location != "loc.bmr.wessex_keep":
        raise ValueError("must_be_at_wessex_keep")
    if state.quest_raven_resistance != "unavailable":
        raise ValueError(f"slice2_commission_already_{state.quest_raven_resistance}")
    nxt = state.model_copy(deep=True)
    nxt.quest_raven_resistance = "offered"
    texts = ["bmr.bedewald.slice2_offer", "bmr.bedewald.greywood_distinction"]
    nxt.last_text_ids = texts
    return RavenActionResult(state=nxt, text_ids=texts)


def accept_slice2_commission(state: RavenSlice2State) -> RavenActionResult:
    """Accept Slice 2 resistance charter, unlocking 1911, 2109, 2207, 2306, and 1807 trails."""
    if state.location != "loc.bmr.wessex_keep":
        raise ValueError("must_be_at_wessex_keep")
    if state.quest_raven_resistance != "offered":
        raise ValueError("slice2_commission_must_be_offered_first")
    nxt = state.model_copy(deep=True)
    nxt.quest_raven_resistance = "active"
    texts = ["bmr.bedewald.slice2_offer"]
    nxt.last_text_ids = texts
    return RavenActionResult(state=nxt, text_ids=texts)


def resolve_1911_bateaters(
    state: RavenSlice2State,
    method: Literal["parley", "skirmish"],
    *,
    hero_id: str | None = None,
    rng: random.Random | None = None,
    hp_damage_by_hero: dict[str, int] | None = None,
) -> RavenActionResult:
    """Break 1911 Bateater tribute diplomatically OR via bounded 7-foe skirmish (never 105 Orcs)."""
    if state.location != "loc.bmr.bateater_hollow":
        raise ValueError("must_be_at_1911_bateater_hollow")
    if "encounter.bmr.bateaters" in state.resolved_encounters:
        raise ValueError("1911_bateaters_already_resolved")

    nxt = state.model_copy(deep=True)
    texts: list[str] = []

    if method == "parley":
        hero = _require_living_hero(nxt, hero_id or _living_heroes(nxt)[0].id)
        bonus = max(hero.skill_bonus("persuasion"), hero.skill_bonus("intimidation"))
        has_proof = (
            "item.bmr.rinisar_dispatch" in nxt.documents_collected
            or nxt.fact_hydra_drive_broken
            or nxt.fact_kinkaris_neutralized
        )
        rolls = [_roll_d20(rng), _roll_d20(rng)] if has_proof else [_roll_d20(rng)]
        total = max(rolls) + bonus
        if total < 14:
            _advance_clock(nxt, 10, texts)
            nxt.last_text_ids = ["bmr.bateater_elder.parley", *texts]
            return RavenActionResult(
                state=nxt,
                text_ids=nxt.last_text_ids,
                clock_delta=10,
                details={"succeeded": False, "roll": max(rolls), "total": total, "dc": 14, "advantage": has_proof},
            )
        nxt.fact_bateaters_halted = True
        nxt.resolved_encounters["encounter.bmr.bateaters"] = "parley"
        xp = _award_party_xp_once(nxt, "reward.bmr.1911_bateaters", S2_1911_PARLEY_XP)
        texts.extend(["bmr.bateater_elder.halted", "bmr.bateater_hollow.allied"])
        _advance_clock(nxt, 10, texts)
        nxt.last_text_ids = texts
        return RavenActionResult(
            state=nxt,
            text_ids=texts,
            xp_awarded=xp,
            clock_delta=10,
            details={"succeeded": True, "roll": max(rolls), "total": total, "dc": 14},
        )

    # Bounded border skirmish (1 Bruiser + 1 Guard Veteran + 2 Berserkers + 3 Raiders = 3,000 XP)
    _apply_combat_damage(nxt, hp_damage_by_hero)
    nxt.fact_bateaters_halted = True
    nxt.resolved_encounters["encounter.bmr.bateaters"] = "skirmish"
    xp = _award_party_xp_once(nxt, "reward.bmr.1911_bateaters", S2_1911_SKIRMISH_XP)
    texts.append("bmr.bateater_hollow.allied")
    _advance_clock(nxt, 10, texts)
    nxt.last_text_ids = texts
    return RavenActionResult(
        state=nxt,
        text_ids=texts,
        xp_awarded=xp,
        clock_delta=10,
        details={"foe_count": 7, "whole_clan_spawned": False},
    )


def acquire_kinkaris_ledger(
    state: RavenSlice2State,
    hero_id: str,
    method: Literal["steal", "claim_cleared"],
    *,
    rng: random.Random | None = None,
) -> RavenActionResult:
    """Inspect or lift Kinkaris's secret double-ledger at 2109 Tribute Hall."""
    if state.location != "loc.bmr.tribute_hall":
        raise ValueError("must_be_in_tribute_hall")
    if "item.bmr.kinkaris_double_ledger" in state.documents_collected:
        raise ValueError("kinkaris_ledger_already_collected")

    nxt = state.model_copy(deep=True)
    hero = _require_living_hero(nxt, hero_id)
    texts: list[str] = []

    if method == "claim_cleared":
        if not nxt.fact_kinkaris_neutralized:
            raise ValueError("tribute_hall_still_held_by_kinkaris")
    else:
        bonus = max(hero.skill_bonus("stealth"), hero.skill_bonus("sleight_of_hand"))
        roll = _roll_d20(rng)
        total = roll + bonus
        if total < 14:
            _advance_clock(nxt, 10, texts)
            nxt.last_text_ids = ["bmr.kinkaris.gate_lawful", *texts]
            return RavenActionResult(
                state=nxt,
                text_ids=nxt.last_text_ids,
                clock_delta=10,
                details={"succeeded": False, "roll": roll, "total": total, "dc": 14},
            )

    nxt.fact_kinkaris_skimming_known = True
    hero.add_item("item.bmr.kinkaris_double_ledger", 1)
    nxt.documents_collected.add("item.bmr.kinkaris_double_ledger")
    texts.append("bmr.doc.kinkaris_double_ledger")
    nxt.last_text_ids = texts
    return RavenActionResult(state=nxt, text_ids=texts, details={"succeeded": True})


def resolve_2109_tribute_place(
    state: RavenSlice2State,
    method: Literal["blackmail_rout", "leveraged_combat", "direct_combat"],
    *,
    hp_damage_by_hero: dict[str, int] | None = None,
    claim_loot: bool = False,
    recipient_hero_id: str | None = None,
) -> RavenActionResult:
    """Resolve 2109 Kinkaris (Grill Q2: Chaotic warlord masking behind Lawful collector writ)."""
    if state.location != "loc.bmr.tribute_hall":
        raise ValueError("must_be_in_tribute_hall")
    if "encounter.bmr.tribute_place" in state.resolved_encounters:
        raise ValueError("2109_tribute_place_already_resolved")

    nxt = state.model_copy(deep=True)
    texts: list[str] = []

    if method == "blackmail_rout":
        if not nxt.fact_kinkaris_skimming_known:
            raise ValueError("blackmail_requires_kinkaris_double_ledger")
        nxt.fact_kinkaris_neutralized = True
        nxt.kinkaris_resolution = "blackmail_rout"
        nxt.resolved_encounters["encounter.bmr.tribute_place"] = "blackmail_rout"
        xp = _award_party_xp_once(nxt, "reward.bmr.2109_tribute_place", S2_2109_BLACKMAIL_ROUT_XP)
        texts.extend(["bmr.kinkaris.exposed_chaotic", "bmr.kinkaris.coward_flee", "bmr.tribute_hall.cleared"])
        _advance_clock(nxt, 10, texts)
        nxt.last_text_ids = texts
        return RavenActionResult(state=nxt, text_ids=texts, xp_awarded=xp, clock_delta=10)

    if method == "leveraged_combat" and not nxt.fact_kinkaris_skimming_known:
        raise ValueError("leveraged_combat_requires_skimming_evidence")

    _apply_combat_damage(nxt, hp_damage_by_hero)
    enc_key = "tribute_place_leveraged" if method == "leveraged_combat" else "tribute_place_direct"
    nxt.fact_kinkaris_neutralized = True
    nxt.kinkaris_resolution = "leveraged" if method == "leveraged_combat" else "direct"
    nxt.resolved_encounters["encounter.bmr.tribute_place"] = enc_key
    xp = _award_party_xp_once(nxt, "reward.bmr.2109_tribute_place", S2_2109_COMBAT_TOTAL_XP)

    granted: list[str] = []
    if claim_loot:
        recipient = _require_living_hero(nxt, recipient_hero_id or _living_heroes(nxt)[0].id)
        granted = _grant_recoverable_enemy_gear(
            recipient,
            (KINKARIS, ORC_GUARD_VETERAN, ORC_RAIDER),
            preferred_only=("longsword", "shield", "chain_shirt", "javelin"),
        )

    texts.append("bmr.tribute_hall.cleared")
    _advance_clock(nxt, 10, texts)
    nxt.last_text_ids = texts
    return RavenActionResult(
        state=nxt,
        text_ids=texts,
        xp_awarded=xp,
        clock_delta=10,
        details={"encounter_key": enc_key, "recoverable_gear": granted},
    )


def resolve_2207_bloodcrushers(
    state: RavenSlice2State,
    method: Literal["alliance", "hostile_combat"],
    *,
    hp_damage_by_hero: dict[str, int] | None = None,
    claim_loot: bool = False,
    recipient_hero_id: str | None = None,
) -> RavenActionResult:
    """Secure Bloodcrusher tribute revolt via Suduk & G'mung pact OR defeat bounded honor guard."""
    if state.location != "loc.bmr.bloodcrusher_ledge":
        raise ValueError("must_be_at_2207_bloodcrusher_ledge")
    if "encounter.bmr.bloodcrushers" in state.resolved_encounters:
        raise ValueError("2207_bloodcrushers_already_resolved")

    nxt = state.model_copy(deep=True)
    texts: list[str] = []

    if method == "alliance":
        has_proof = nxt.fact_kinkaris_neutralized or "item.bmr.kinkaris_double_ledger" in nxt.documents_collected
        if not has_proof:
            raise ValueError("suduk_requires_kinkaris_proof_or_ledger")
        nxt.fact_suduk_allied = True
        nxt.fact_bloodcrushers_halted = True
        nxt.resolved_encounters["encounter.bmr.bloodcrushers"] = "alliance"
        xp = _award_party_xp_once(nxt, "reward.bmr.2207_bloodcrushers", S2_2207_ALLIANCE_XP)
        texts.extend(["bmr.suduk.pact", "bmr.gmung.omens", "bmr.bloodcrusher_ledge.allied"])
        _advance_clock(nxt, 10, texts)
        nxt.last_text_ids = texts
        return RavenActionResult(state=nxt, text_ids=texts, xp_awarded=xp, clock_delta=10)

    _apply_combat_damage(nxt, hp_damage_by_hero)
    nxt.fact_bloodcrushers_halted = True
    nxt.resolved_encounters["encounter.bmr.bloodcrushers"] = "hostile_combat"
    xp = _award_party_xp_once(nxt, "reward.bmr.2207_bloodcrushers", S2_2207_HOSTILE_XP)
    granted: list[str] = []
    if claim_loot:
        recipient = _require_living_hero(nxt, recipient_hero_id or _living_heroes(nxt)[0].id)
        granted = _grant_recoverable_enemy_gear(
            recipient,
            (KING_SUDUK, SHAMAN_GMUNG, ORC_BERSERKER),
            preferred_only=("greataxe", "arcane_focus", "javelin"),
        )
    texts.append("bmr.bloodcrusher_ledge.cleared")
    _advance_clock(nxt, 10, texts)
    nxt.last_text_ids = texts
    return RavenActionResult(
        state=nxt,
        text_ids=texts,
        xp_awarded=xp,
        clock_delta=10,
        details={"encounter_key": "bloodcrusher_hostile", "recoverable_gear": granted},
    )


def advance_slave_uprising(
    state: RavenSlice2State,
    step_id: Literal["smuggle_iron", "cut_overseer_chains", "rig_watch_bell"],
    hero_id: str,
    *,
    rng: random.Random | None = None,
) -> RavenActionResult:
    """Advance Slave-Revolt Meter (0->3) inside 1807 stockade without spawning 200 units."""
    if state.location != "loc.bmr.raven_stockade":
        raise ValueError("must_be_in_1807_stockade")
    if step_id in state.completed_revolt_steps:
        raise ValueError(f"revolt_step_already_done:{step_id}")

    nxt = state.model_copy(deep=True)
    hero = _require_living_hero(nxt, hero_id)
    texts: list[str] = []

    if step_id == "smuggle_iron":
        dc = 12 if (nxt.fact_kinkaris_neutralized or nxt.fact_suduk_allied) else 14
        bonus = hero.skill_bonus("stealth")
    elif step_id == "cut_overseer_chains":
        dc = 14
        bonus = max(hero.skill_bonus("sleight_of_hand"), hero.skill_bonus("athletics"))
    else:
        dc = 13
        bonus = max(hero.skill_bonus("stealth"), hero.skill_bonus("deception"))

    roll = _roll_d20(rng)
    total = roll + bonus
    if total < dc:
        _advance_clock(nxt, 10, texts)
        nxt.last_text_ids = ["bmr.tarn.stockade", *texts]
        return RavenActionResult(
            state=nxt,
            text_ids=nxt.last_text_ids,
            clock_delta=10,
            details={"succeeded": False, "roll": roll, "total": total, "dc": dc, "step": step_id},
        )

    nxt.completed_revolt_steps.add(step_id)
    nxt.slave_revolt_tier = len(nxt.completed_revolt_steps)
    xp = 0
    if nxt.slave_revolt_tier >= 3:
        xp = _award_party_xp_once(nxt, "reward.bmr.1807_slave_uprising", S2_1807_SLAVE_UPRISING_XP)
        texts.extend(["bmr.tarn.uprising", "bmr.raven_stockade.uprising"])
    else:
        texts.append("bmr.tarn.stockade")
    _advance_clock(nxt, 10, texts)
    nxt.last_text_ids = texts
    return RavenActionResult(
        state=nxt,
        text_ids=texts,
        xp_awarded=xp,
        clock_delta=10,
        details={"succeeded": True, "roll": roll, "total": total, "dc": dc, "tier": nxt.slave_revolt_tier},
    )


def split_raven_commanders(
    state: RavenSlice2State,
    hero_id: str,
    *,
    rng: random.Random | None = None,
) -> RavenActionResult:
    """Exploit Autarch Elana's weak coalition at 1807 Ravines to turn Shadow-Wing vs. Ash-Spear."""
    if state.location != "loc.bmr.raven_ravines":
        raise ValueError("must_be_at_1807_ravines")
    if state.fact_raven_council_split:
        raise ValueError("raven_commanders_already_split")

    nxt = state.model_copy(deep=True)
    hero = _require_living_hero(nxt, hero_id)
    bonus = max(hero.skill_bonus("deception"), hero.skill_bonus("persuasion"), hero.skill_bonus("stealth"))
    has_evidence = (
        "item.bmr.kinkaris_double_ledger" in nxt.documents_collected
        or "item.bmr.rinisar_dispatch" in nxt.documents_collected
    )
    dc = 12 if has_evidence else 15
    roll = _roll_d20(rng)
    total = roll + bonus
    texts: list[str] = []

    if total < dc:
        _advance_clock(nxt, 10, texts)
        nxt.last_text_ids = ["bmr.raven_ravines.guarded", *texts]
        return RavenActionResult(
            state=nxt,
            text_ids=nxt.last_text_ids,
            clock_delta=10,
            details={"succeeded": False, "roll": roll, "total": total, "dc": dc},
        )

    nxt.fact_raven_council_split = True
    xp = _award_party_xp_once(nxt, "reward.bmr.1807_rival_split", S2_1807_RIVAL_SPLIT_XP)
    texts.append("bmr.raven_ravines.split")
    _advance_clock(nxt, 10, texts)
    nxt.last_text_ids = texts
    return RavenActionResult(
        state=nxt,
        text_ids=texts,
        xp_awarded=xp,
        clock_delta=10,
        details={"succeeded": True, "roll": roll, "total": total, "dc": dc},
    )


def resolve_1807_elana(
    state: RavenSlice2State,
    method: Literal["combat", "forced_truce"],
    *,
    hp_damage_by_hero: dict[str, int] | None = None,
    claim_loot: bool = False,
    recipient_hero_id: str | None = None,
) -> RavenActionResult:
    """Resolve 1807 Sanctum climax via exact 3-lever encounter scaling OR coerced evacuation truce."""
    if state.location != "loc.bmr.elana_sanctum":
        raise ValueError("must_be_in_1807_elana_sanctum")
    if "encounter.bmr.elana_sanctum" in state.resolved_encounters:
        raise ValueError("1807_sanctum_already_resolved")

    nxt = state.model_copy(deep=True)
    texts: list[str] = []

    if method == "forced_truce":
        if nxt.active_hq_levers() < 2:
            raise ValueError("forced_truce_requires_at_least_two_active_levers")
        nxt.resolved_encounters["encounter.bmr.elana_sanctum"] = "forced_truce"
        nxt.fact_scytheback_whisper = True
        xp = _award_party_xp_once(nxt, "reward.bmr.1807_elana_climax", S2_1807_TRUCE_XP)
        texts.extend(["bmr.elana.coerced_truce", "bmr.elana_sanctum.cleared"])
        _advance_clock(nxt, 10, texts)
        nxt.last_text_ids = texts
        return RavenActionResult(
            state=nxt,
            text_ids=texts,
            xp_awarded=xp,
            clock_delta=10,
            details={"active_levers": nxt.active_hq_levers(), "truce": True},
        )

    _apply_combat_damage(nxt, hp_damage_by_hero)
    enc_key = nxt.elana_encounter_key()
    srd_xp = encounter_srd_xp(enc_key)
    nxt.resolved_encounters["encounter.bmr.elana_sanctum"] = enc_key
    nxt.fact_scytheback_whisper = True
    xp = _award_party_xp_once(nxt, "reward.bmr.1807_elana_climax", srd_xp)

    granted: list[str] = []
    if claim_loot:
        recipient = _require_living_hero(nxt, recipient_hero_id or _living_heroes(nxt)[0].id)
        blocks = (AUTARCH_ELANA, RAVEN_ELVEN_BLADE) if enc_key == "raven_hq_three_lever" else (
            AUTARCH_ELANA, RAVEN_ARCANIST, RAVEN_SHADOW_INFILTRATOR
        )
        granted = _grant_recoverable_enemy_gear(
            recipient,
            blocks,
            preferred_only=("longsword", "arcane_focus", "chain_shirt", "studded_leather", "shortsword"),
        )

    texts.append("bmr.elana_sanctum.cleared")
    _advance_clock(nxt, 10, texts)
    nxt.last_text_ids = texts
    return RavenActionResult(
        state=nxt,
        text_ids=texts,
        xp_awarded=xp,
        clock_delta=10,
        details={"encounter_key": enc_key, "srd_combat_xp": srd_xp, "recoverable_gear": granted},
    )


def settle_slice2_commission(
    state: RavenSlice2State,
    mode: Literal["partial", "full", "abandon"],
) -> RavenActionResult:
    """Settle Slice 2 resistance contract at 1602 Wessex Keep, releasing 200 captives safely."""
    if state.location != "loc.bmr.wessex_keep":
        raise ValueError("must_be_at_wessex_keep")
    if state.quest_raven_resistance in ("unavailable", "offered", "abandoned", "full_combat", "full_truce"):
        raise ValueError(f"cannot_settle_slice2_in_state:{state.quest_raven_resistance}")

    nxt = state.model_copy(deep=True)
    if mode == "abandon":
        nxt.quest_raven_resistance = "abandoned"
        nxt.last_text_ids = []
        return RavenActionResult(state=nxt, text_ids=[])

    has_partial = nxt.active_hq_levers() >= 1
    sanctum_mode = nxt.resolved_encounters.get("encounter.bmr.elana_sanctum")

    if mode == "partial":
        if not has_partial:
            raise ValueError("partial_slice2_requires_tribute_revolt_or_split_lever")
        if nxt.quest_raven_resistance == "partial":
            raise ValueError("slice2_partial_already_settled")
        nxt.quest_raven_resistance = "partial"
        xp = _award_party_xp_once(nxt, "reward.bmr.s2_commission", S2_COMMISSION_PARTIAL_XP)
        gp = _award_party_gp_once(nxt, "reward.bmr.s2_commission", S2_COMMISSION_PARTIAL_GP)
        nxt.ostrobards_standing += 15
        texts = ["bmr.bedewald.slice2_settled"]
        nxt.last_text_ids = texts
        return RavenActionResult(state=nxt, text_ids=texts, xp_awarded=xp, gp_delta=gp)

    if sanctum_mode is None:
        raise ValueError("full_slice2_requires_1807_sanctum_resolved")
    nxt.quest_raven_resistance = "full_truce" if sanctum_mode == "forced_truce" else "full_combat"
    xp = _award_party_xp_once(nxt, "reward.bmr.s2_commission", S2_COMMISSION_FULL_XP)
    gp = _award_party_gp_once(nxt, "reward.bmr.s2_commission", S2_COMMISSION_FULL_GP)
    if "report.bmr.raven_hq_broken" not in nxt.witness_reports_filed:
        nxt.witness_reports_filed.add("report.bmr.raven_hq_broken")
        nxt.ostrobards_standing += 30
        nxt.raven_standing -= 30
    ending = "bmr.ending.slice2_truce" if sanctum_mode == "forced_truce" else "bmr.ending.slice2_victory"
    texts = ["bmr.bedewald.slice2_settled", ending]
    nxt.last_text_ids = texts
    return RavenActionResult(state=nxt, text_ids=texts, xp_awarded=xp, gp_delta=gp)


# ---------------------------------------------------------------------------
# Schema-13 Save Payload Export/Import & K1 Sync Helper
# ---------------------------------------------------------------------------


def export_raven_save_payload(state: RavenSlice1State) -> dict[str, Any]:
    """Serialize Slice 1 or Slice 2 state inside a Schema-13 save container."""
    return {
        "schema_version": RAVEN_SCHEMA_VERSION,
        "slice_id": "slice2" if isinstance(state, RavenSlice2State) else "slice1",
        "raven_state": state.model_dump(mode="json"),
        "k1_hooks": emit_k1_sync_events(state),
    }


def import_raven_save_payload(
    payload: dict[str, Any],
    *,
    slice_target: Literal[1, 2] | None = None,
    default_heroes: list[RavenHeroState] | None = None,
    default_gold_gp: int = 600,
) -> RavenSlice1State | RavenSlice2State:
    """Load a Schema-13 Raven save or migrate pre-Raven Schema <=12 cleanly."""
    version = int(payload.get("schema_version", 12))
    if version > RAVEN_SCHEMA_VERSION:
        raise ValueError(f"unsupported_future_schema:{version}")

    if version < RAVEN_SCHEMA_VERSION:
        if "raven_state" in payload:
            raise ValueError("unexpected_raven_state_in_legacy_schema")
        heroes = default_heroes or _default_raven_party(level=6 if slice_target != 2 else 8)
        cls = RavenSlice2State if slice_target == 2 else RavenSlice1State
        return cls(heroes=heroes, gold_gp=default_gold_gp)

    if "raven_state" not in payload or not isinstance(payload["raven_state"], dict):
        raise ValueError("missing_raven_state_for_schema_13")
    raw = payload["raven_state"]
    target = slice_target or (2 if raw.get("slice_id") == "slice2" or payload.get("slice_id") == "slice2" else 1)
    return RavenSlice2State.model_validate(raw) if target == 2 else RavenSlice1State.model_validate(raw)


def emit_k1_sync_events(state: RavenSlice1State) -> dict[str, Any]:
    """Emit pure Schema-13 K1 faction/knowledge/report updates without importing shared K1 files."""
    verified_knowledge = []
    if state.rumor_12_status == "verified_true":
        verified_knowledge.append("rumor.bm.12")
    if state.fact_hydra_drive_broken:
        verified_knowledge.append("fact.bm.1905.hydra_plot_broken")
    if isinstance(state, RavenSlice2State):
        if state.fact_kinkaris_skimming_known:
            verified_knowledge.append("fact.bm.2109.kinkaris_skimming")
        if state.fact_scytheback_whisper:
            verified_knowledge.append("fact.bm.1807.scytheback_cipher")
    return {
        "ostrobards_standing": state.ostrobards_standing,
        "raven_standing": state.raven_standing,
        "verified_knowledge": verified_knowledge,
        "rumor_13_untouched_false": state.rumor_13_stays_false,
        "greywood_distinct_from_raven": state.greywood_distinct_from_raven,
        "witness_reports": sorted(state.witness_reports_filed),
    }


def _default_raven_party(*, level: int = 6) -> list[RavenHeroState]:
    return [
        RavenHeroState(
            id="garret",
            name="Garret",
            class_kit="fighter",
            level=level,
            hp=54,
            hp_max=54,
            strength=18,
            dexterity=14,
            athletics_proficient=True,
        ),
        RavenHeroState(
            id="kestrel",
            name="Kestrel",
            class_kit="ranger",
            level=level,
            hp=48,
            hp_max=48,
            strength=12,
            dexterity=18,
            wisdom=14,
            stealth_proficient=True,
            perception_proficient=True,
        ),
        RavenHeroState(
            id="dawn",
            name="Dawn",
            class_kit="cleric",
            level=level,
            hp=44,
            hp_max=44,
            strength=14,
            wisdom=18,
            charisma=12,
            persuasion_proficient=True,
        ),
        RavenHeroState(
            id="cora",
            name="Cora",
            class_kit="rogue",
            level=level,
            hp=44,
            hp_max=44,
            strength=10,
            dexterity=18,
            intelligence=12,
            charisma=14,
            stealth_proficient=True,
            sleight_of_hand_proficient=True,
            perception_proficient=True,
            deception_proficient=True,
        ),
    ]


class RavenCampaignSession:
    """Stateful standalone session wrapper for Blackmarsh: Raven Pressure & Resistance."""

    def __init__(
        self,
        *,
        slice_id: Literal["slice1", "slice2"] = "slice1",
        party_level: int = 6,
        party_gp: int = 600,
        seed: int = 1905,
        state: RavenSlice1State | RavenSlice2State | None = None,
    ) -> None:
        self.seed = int(seed)
        self.rng = random.Random(self.seed)
        if state is not None:
            self.state: RavenSlice1State | RavenSlice2State = state
        elif slice_id == "slice2":
            self.state = RavenSlice2State(heroes=_default_raven_party(level=max(8, party_level)), gold_gp=party_gp)
        else:
            self.state = RavenSlice1State(heroes=_default_raven_party(level=party_level), gold_gp=party_gp)
        repo_root = Path(__file__).resolve().parents[2]
        self.catalog = load_catalog("blackmarsh_raven", repo_root / "content/text", approved=True)
        self._text_by_id = {a.id: a.text for a in self.catalog.assets}

    def current_description(self) -> str:
        return self._text_by_id[describe_location_text_id(self.state)]

    def resolve_texts(self, text_ids: list[str]) -> list[dict[str, str]]:
        return [{"id": tid, "text": self._text_by_id[tid]} for tid in text_ids]

    def _commit(self, res: RavenActionResult) -> RavenActionResult:
        self.state = res.state
        return res

    def promote_to_slice2(self) -> RavenSlice2State:
        if not isinstance(self.state, RavenSlice2State):
            self.state = RavenSlice2State.from_slice1_snapshot(self.state)
        return self.state

    def offer_slice1_commission(self) -> RavenActionResult:
        return self._commit(offer_slice1_commission(self.state))

    def accept_slice1_commission(self) -> RavenActionResult:
        return self._commit(accept_slice1_commission(self.state))

    def buy_wessex_supply(self, item_id: str, hero_id: str) -> RavenActionResult:
        return self._commit(buy_wessex_supply(self.state, item_id, hero_id))

    def travel(self, destination: str) -> RavenActionResult:
        return self._commit(travel(self.state, destination))

    def take_rest(self, kind: Literal["short", "long"]) -> RavenActionResult:
        return self._commit(take_rest(self.state, kind))

    def observe_site(self) -> RavenActionResult:
        return self._commit(observe_site(self.state))

    def sabotage_1905_camp(
        self,
        hero_id: str,
        method: Literal["stealth", "sleight_of_hand", "oil_fire"],
        mode: Literal["split_only", "full_rout"],
    ) -> RavenActionResult:
        return self._commit(sabotage_1905_camp(self.state, hero_id, method, mode, rng=self.rng))

    def resolve_1905_combat(self, **kwargs: Any) -> RavenActionResult:
        return self._commit(resolve_1905_combat(self.state, **kwargs))

    def retreat_from_hydra_cave(self) -> RavenActionResult:
        return self._commit(retreat_from_hydra_cave(self.state))

    def resolve_1701_hydra(self, method: Literal["combat", "fire_seal"], **kwargs: Any) -> RavenActionResult:
        return self._commit(resolve_1701_hydra(self.state, method, rng=self.rng, **kwargs))

    def collect_document(self, item_id: str, hero_id: str) -> RavenActionResult:
        return self._commit(collect_document(self.state, item_id, hero_id))

    def deliver_document(self, item_id: str) -> RavenActionResult:
        return self._commit(deliver_document(self.state, item_id))

    def collect_cache(self, cache_id: str, hero_id: str) -> RavenActionResult:
        return self._commit(collect_cache(self.state, cache_id, hero_id, rng=self.rng))

    def settle_slice1_commission(self, mode: Literal["partial", "full", "abandon"]) -> RavenActionResult:
        return self._commit(settle_slice1_commission(self.state, mode))

    def offer_slice2_commission(self) -> RavenActionResult:
        self.promote_to_slice2()
        return self._commit(offer_slice2_commission(self.state))  # type: ignore[arg-type]

    def accept_slice2_commission(self) -> RavenActionResult:
        return self._commit(accept_slice2_commission(self.state))  # type: ignore[arg-type]

    def resolve_1911_bateaters(self, method: Literal["parley", "skirmish"], **kwargs: Any) -> RavenActionResult:
        return self._commit(resolve_1911_bateaters(self.state, method, rng=self.rng, **kwargs))  # type: ignore[arg-type]

    def acquire_kinkaris_ledger(
        self, hero_id: str, method: Literal["steal", "claim_cleared"]
    ) -> RavenActionResult:
        return self._commit(acquire_kinkaris_ledger(self.state, hero_id, method, rng=self.rng))  # type: ignore[arg-type]

    def resolve_2109_tribute_place(
        self, method: Literal["blackmail_rout", "leveraged_combat", "direct_combat"], **kwargs: Any
    ) -> RavenActionResult:
        return self._commit(resolve_2109_tribute_place(self.state, method, **kwargs))  # type: ignore[arg-type]

    def resolve_2207_bloodcrushers(
        self, method: Literal["alliance", "hostile_combat"], **kwargs: Any
    ) -> RavenActionResult:
        return self._commit(resolve_2207_bloodcrushers(self.state, method, **kwargs))  # type: ignore[arg-type]

    def advance_slave_uprising(
        self, step_id: Literal["smuggle_iron", "cut_overseer_chains", "rig_watch_bell"], hero_id: str
    ) -> RavenActionResult:
        return self._commit(advance_slave_uprising(self.state, step_id, hero_id, rng=self.rng))  # type: ignore[arg-type]

    def split_raven_commanders(self, hero_id: str) -> RavenActionResult:
        return self._commit(split_raven_commanders(self.state, hero_id, rng=self.rng))  # type: ignore[arg-type]

    def resolve_1807_elana(self, method: Literal["combat", "forced_truce"], **kwargs: Any) -> RavenActionResult:
        return self._commit(resolve_1807_elana(self.state, method, **kwargs))  # type: ignore[arg-type]

    def settle_slice2_commission(self, mode: Literal["partial", "full", "abandon"]) -> RavenActionResult:
        return self._commit(settle_slice2_commission(self.state, mode))  # type: ignore[arg-type]

    def dump_snapshot_json(self) -> str:
        import json

        return json.dumps(export_raven_save_payload(self.state), sort_keys=True)

    @classmethod
    def from_snapshot_json(cls, raw: str) -> RavenCampaignSession:
        import json

        state = import_raven_save_payload(json.loads(raw))
        return cls(state=state)


def validate_raven_development_fixture(fixture_path: Path, text_root: Path) -> dict[str, Any]:
    """Validate Slice 1 or Slice 2 development fixture against approved text, creatures, & locks."""
    from adventure.loader import load_catalog_fast, read_yaml_fast

    raw = read_yaml_fast(fixture_path)
    catalog = load_catalog_fast(raw["text_catalog"], text_root, approved=True)
    approved_ids = {a.id for a in catalog.assets}

    locks = raw["strict_locks"]
    if locks.get("rumor_12_canonical_truth") is not True or locks.get("rumor_13_stays_false") is not True:
        raise ValueError("invalid_rumor_lock")
    if locks.get("greywood_distinct_from_raven") is not True or locks.get("max_population_spawn_banned") is not True:
        raise ValueError("invalid_lore_or_population_lock")

    def _walk_text_refs(obj: Any) -> None:
        if isinstance(obj, dict):
            if "text_id" in obj:
                tid = obj["text_id"]
                if tid not in approved_ids:
                    raise ValueError(f"unapproved_or_missing_text_id:{tid}")
            for val in obj.values():
                _walk_text_refs(val)
        elif isinstance(obj, list):
            for val in obj:
                _walk_text_refs(val)

    _walk_text_refs(raw)
    for actor in raw.get("actors", []):
        if actor["stat_block"] not in RAVEN_BY_ID:
            raise ValueError(f"unknown_actor_stat_block:{actor['stat_block']}")
    for enc in raw.get("encounters", []):
        for variant in enc["variants"].values():
            for cid in variant.get("members", []):
                if cid not in RAVEN_BY_ID:
                    raise ValueError(f"unknown_encounter_member:{cid}")
    return raw
