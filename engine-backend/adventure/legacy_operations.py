"""Standalone deterministic world runtime & operations for Blackmarsh — Atacyl's Legacy (Slice 1).

Covers:
- ``blackmarsh.hex.0918`` — Sir Autse Darkheart's Conclave (5 bluff locales, 4 encounters,
  3 operable skylight/oculus sun-shutters, safe sunlit Bluff Overlook retreat & Short Rest).
- ``blackmarsh.hex.1214`` — Atacyl's Surviving Coven (2 marsh-island locales, non-hostile
  parley alliance OR hostile confrontation with shared once-only 2,000 XP lock).
- ``blackmarsh.hex.0913`` — Hub hooks at Temple of Thor (Mara Venn: commission, L5 warning,
  paid Greater Restoration 120 gp, counter-undead scrolls) and Castle Gate (Warden Ilvaren:
  document deliveries, Rumor 13 refutation, deferred Slice 2 deeper-undercastle hook).

Strict locks preserved:
- Rumor 13 (RTF L139) ALWAYS stays FALSE; Atacyl Oathbinder was destroyed 40 years ago.
- No Long Rest inside 0918 or 1214; Long Rest restores ``hp_max_reduction`` at Castle Blackmarsh.
- Strict SRD 5.2 Spell Scroll class-list disclosure (``srd/c5_scrolls.py``, pp. 241–242).
- Zero edits to shared campaign/district/Borders/visualizer files; emits clean typed
  K1/K3 interface descriptors for sequential integration.

Rules authority: ``rules/SRD_CC_v5.2.pdf`` (see repo-root ``NOTICE``).
Setting credit: Robert S. Conley / Bat in the Attic Games (2011), CC BY 4.0.
"""
from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
import random
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_serializer
import yaml

from adventure.legacy_balance import SLICE1_ENCOUNTERS, encounter_srd_xp, scroll_legal_for_class
from adventure.loader import load_catalog_fast as load_catalog
from srd.creatures_legacy import resolve_legacy_creature
from srd.dice import Dice, ability_modifier
from srd.spell_access import SPELLS


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


# ---------------------------------------------------------------------------
# Clean K1 / K3 Handoff Interface Descriptors (Decoupled from Borders Thread)
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class LegacyK1FactionHook:
    """Typed K1 faction / rumor / site outcome emitted for sequential integration."""

    key: str
    kind: Literal["rumor", "site", "faction_signal"]
    status: str
    source_anchor: str


@dataclass(frozen=True)
class LegacyK3RouteHook:
    """Typed K3 regional travel descriptor ready to mount onto shared travel modules."""

    route_id: str
    origin_location: str
    origin_hex: str
    destination_location: str
    destination_hex: str
    rounds_each_way: int
    mode: Literal["overland_ridge", "marsh_skiff"]
    requires_fact: str


LEGACY_K3_ROUTE_HOOKS: tuple[LegacyK3RouteHook, ...] = (
    LegacyK3RouteHook(
        route_id="route.bml.castle_to_conclave",
        origin_location="loc.bmu.gate",
        origin_hex="blackmarsh.hex.0913",
        destination_location="loc.bml.bluff_overlook",
        destination_hex="blackmarsh.hex.0918",
        rounds_each_way=1800,
        mode="overland_ridge",
        requires_fact="fact.bml.conclave_admitted",
    ),
    LegacyK3RouteHook(
        route_id="route.bml.temple_to_coven",
        origin_location="loc.bm.temple",
        origin_hex="blackmarsh.hex.0913",
        destination_location="loc.bml.coven_landing",
        destination_hex="blackmarsh.hex.1214",
        rounds_each_way=1200,
        mode="marsh_skiff",
        requires_fact="fact.bml.conclave_admitted",
    ),
)


# ---------------------------------------------------------------------------
# Constants: Graph, Shutters, Scrolls & Rewards
# ---------------------------------------------------------------------------

HUB_LOCATIONS: frozenset[str] = frozenset({"loc.bm.temple", "loc.bmu.gate", "loc.bm.inn"})
CONCLAVE_LOCATIONS: frozenset[str] = frozenset(
    {
        "loc.bml.bluff_overlook",
        "loc.bml.gatehouse",
        "loc.bml.scriptorium",
        "loc.bml.barracks",
        "loc.bml.sanctum",
    }
)
COVEN_LOCATIONS: frozenset[str] = frozenset({"loc.bml.coven_landing", "loc.bml.coven_shrine"})
ALL_LOCATIONS: frozenset[str] = HUB_LOCATIONS | CONCLAVE_LOCATIONS | COVEN_LOCATIONS

# Bidirectional edges: (loc_a, loc_b) -> (rounds, gate_type, gate_id)
ROUTE_EDGES: dict[tuple[str, str], tuple[int, str | None, str | None]] = {
    ("loc.bm.temple", "loc.bmu.gate"): (10, None, None),
    ("loc.bm.temple", "loc.bm.inn"): (10, None, None),
    ("loc.bmu.gate", "loc.bm.inn"): (10, None, None),
    ("loc.bmu.gate", "loc.bml.bluff_overlook"): (1800, "fact", "fact.bml.conclave_admitted"),
    ("loc.bml.bluff_overlook", "loc.bml.gatehouse"): (20, None, None),
    ("loc.bml.gatehouse", "loc.bml.scriptorium"): (10, "encounter", "encounter.bml.gatehouse"),
    ("loc.bml.gatehouse", "loc.bml.barracks"): (10, "encounter", "encounter.bml.gatehouse"),
    ("loc.bml.barracks", "loc.bml.sanctum"): (10, "encounter", "encounter.bml.barracks"),
    ("loc.bm.temple", "loc.bml.coven_landing"): (1200, "fact", "fact.bml.conclave_admitted"),
    ("loc.bml.coven_landing", "loc.bml.coven_shrine"): (20, None, None),
}

# Sun-shutters operable by any hero (STR Athletics or DEX Thieves' Tools): shutter_id -> (location, base_dc, intel_dc)
SUN_SHUTTERS: dict[str, tuple[str, int, int]] = {
    "shutter.bml.gatehouse": ("loc.bml.gatehouse", 13, 13),
    "shutter.bml.scriptorium": ("loc.bml.scriptorium", 14, 12),
    "shutter.bml.sanctum": ("loc.bml.sanctum", 15, 12),
}

# Encounter ID -> (location, legacy_balance_key, text_warning_id)
ENCOUNTER_SPECS: dict[str, tuple[str, str, str]] = {
    "encounter.bml.gatehouse": ("loc.bml.gatehouse", "gatehouse", "bml.gatehouse.warning"),
    "encounter.bml.scriptorium": ("loc.bml.scriptorium", "scriptorium", "bml.scriptorium.warning"),
    "encounter.bml.barracks": ("loc.bml.barracks", "barracks", "bml.barracks.warning"),
    "encounter.bml.darkheart": ("loc.bml.sanctum", "darkheart_sanctum", "bml.sanctum.warning"),
    "encounter.bml.coven_shrine": ("loc.bml.coven_shrine", "coven_shrine_hostile", "bml.coven_shrine.wary"),
}

# Temple counter-undead scroll stock: spell_id -> (price_gp, initial_qty)
TEMPLE_SCROLL_STOCK: dict[str, tuple[int, int]] = {
    "daylight": (150, 2),
    "death_ward": (300, 2),
    "aura_of_life": (350, 1),
    "greater_restoration": (400, 2),
    "sunbeam": (500, 1),
}

TEMPLE_RESTORATION_GP = 120
COVEN_RESTORATION_GP = 60
INN_LONG_REST_GP = 10
LEGACY_SCHEMA_VERSION = 13


# ---------------------------------------------------------------------------
# Strictly Typed Slice 1 State Models
# ---------------------------------------------------------------------------


class LegacyHeroState(_Strict):
    id: str
    name: str
    class_kit: str
    level: int = Field(ge=1, le=12)
    hp: int = Field(ge=0)
    hp_max: int = Field(ge=0)
    hp_max_reduction: int = Field(default=0, ge=0)
    dead: bool = False
    strength: int = 10
    dexterity: int = 10
    proficiency_bonus: int = 3
    athletics_proficient: bool = False
    thieves_tools_carried: bool = False
    thieves_tools_proficient: bool = False
    carried_items: list[str] = Field(default_factory=list)
    xp: int = Field(default=6750, ge=0)

    def is_living(self) -> bool:
        return not self.dead and self.hp_max > 0


class LegacySlice1State(_Strict):
    location: str = "loc.bm.temple"
    clock_rounds: int = Field(default=0, ge=0)
    gold_gp: int = Field(default=500, ge=0)
    party_xp_earned: int = Field(default=0, ge=0)
    heroes: list[LegacyHeroState]
    # Quests
    quest_conclave: Literal["unavailable", "offered", "active", "partial", "full", "abandoned"] = "unavailable"
    quest_coven: Literal["unavailable", "met", "allied", "hostile_resolved"] = "unavailable"
    quest_ledger: Literal["unavailable", "active", "delivered"] = "unavailable"
    quest_orders: Literal["unavailable", "active", "delivered"] = "unavailable"
    # Typed campaign facts
    fact_conclave_admitted: bool = False
    fact_coven_intel: bool = False
    fact_coven_ward_boon: bool = False
    fact_coven_ward_consumed: bool = False
    fact_rumor13_refuted: bool = False
    fact_slice2_vault_hook: bool = False
    # Site progress
    observations: set[str] = Field(default_factory=set)
    resolved_encounters: set[str] = Field(default_factory=set)
    open_shutters: set[str] = Field(default_factory=set)
    shutter_cooldowns: set[str] = Field(default_factory=set)
    claimed_rewards: set[str] = Field(default_factory=set)
    collected_items: set[str] = Field(default_factory=set)
    collected_caches: set[str] = Field(default_factory=set)
    active_ward_encounter: str | None = None
    temple_scroll_stock: dict[str, int] = Field(
        default_factory=lambda: {k: qty for k, (_, qty) in TEMPLE_SCROLL_STOCK.items()}
    )
    # Optional K1 signal received from Borders thread when integrated
    k1_rangers_allied: bool = False
    last_text_ids: list[str] = Field(default_factory=list)

    @field_serializer(
        "observations",
        "resolved_encounters",
        "open_shutters",
        "shutter_cooldowns",
        "claimed_rewards",
        "collected_items",
        "collected_caches",
        when_used="json",
    )
    def _serialize_sorted_set(self, value: set[str]) -> list[str]:
        return sorted(value)


class LegacyActionResult(_Strict):
    state: LegacySlice1State
    text_ids: list[str]
    xp_awarded: int = 0
    gold_delta: int = 0
    clock_delta: int = 0
    details: dict[str, Any] = Field(default_factory=dict)


# ---------------------------------------------------------------------------
# Internal Atomic Helpers
# ---------------------------------------------------------------------------


def _living_heroes(state: LegacySlice1State) -> list[LegacyHeroState]:
    return [h for h in state.heroes if h.is_living()]


def _award_once(state: LegacySlice1State, reward_id: str, party_xp: int = 0, gold_gp: int = 0) -> tuple[int, int]:
    if reward_id in state.claimed_rewards:
        raise ValueError(f"reward_already_claimed:{reward_id}")
    state.claimed_rewards.add(reward_id)
    living = _living_heroes(state)
    each_xp = party_xp // len(state.heroes) if state.heroes else 0
    for h in state.heroes:
        if h.is_living():
            h.xp += each_xp
    state.party_xp_earned += party_xp
    state.gold_gp += gold_gp
    return party_xp, gold_gp


def _edge_spec(src: str, dst: str) -> tuple[int, str | None, str | None] | None:
    if (src, dst) in ROUTE_EDGES:
        return ROUTE_EDGES[(src, dst)]
    if (dst, src) in ROUTE_EDGES:
        return ROUTE_EDGES[(dst, src)]
    return None


def _hero(state: LegacySlice1State, hero_id: str) -> LegacyHeroState:
    found = next((h for h in state.heroes if h.id == hero_id), None)
    if found is None:
        raise ValueError(f"unknown_hero:{hero_id}")
    if not found.is_living():
        raise ValueError(f"hero_not_living:{hero_id}")
    return found


# ---------------------------------------------------------------------------
# Public Atomic Operations
# ---------------------------------------------------------------------------


def offer_commission(state: LegacySlice1State) -> LegacyActionResult:
    """Mara Venn offers the 0918 commission at Temple of Thor, warning L5 parties explicitly."""
    if state.location != "loc.bm.temple":
        raise ValueError("must_be_at_temple")
    if state.quest_conclave != "unavailable":
        raise ValueError(f"commission_already_{state.quest_conclave}")
    nxt = state.model_copy(deep=True)
    nxt.quest_conclave = "offered"
    texts = ["bml.mara.offer", "bml.mara.rumor_caution"]
    if any(h.level < 6 for h in _living_heroes(nxt)):
        texts.append("bml.mara.l5_warning")
    nxt.last_text_ids = texts
    return LegacyActionResult(state=nxt, text_ids=texts)


def accept_commission(state: LegacySlice1State) -> LegacyActionResult:
    """Accept Mara Venn's 0918 commission; unlocks Bluff Overlook and 1214 marsh-skiff routes."""
    if state.location != "loc.bm.temple":
        raise ValueError("must_be_at_temple")
    if state.quest_conclave != "offered":
        raise ValueError("commission_must_be_offered_first")
    nxt = state.model_copy(deep=True)
    nxt.quest_conclave = "active"
    nxt.fact_conclave_admitted = True
    texts = ["bml.mara.services"]
    nxt.last_text_ids = texts
    return LegacyActionResult(state=nxt, text_ids=texts)


def travel(state: LegacySlice1State, destination: str) -> LegacyActionResult:
    """Move atomically along a declared bidirectional edge, checking gates and advancing clock."""
    if destination not in ALL_LOCATIONS:
        raise ValueError(f"unknown_location:{destination}")
    spec = _edge_spec(state.location, destination)
    if spec is None:
        raise ValueError(f"no_route:{state.location}->{destination}")
    if not _living_heroes(state):
        raise ValueError("no_living_heroes")
    rounds, gate_type, gate_id = spec
    if gate_type == "fact" and gate_id == "fact.bml.conclave_admitted" and not state.fact_conclave_admitted:
        raise ValueError("route_locked:fact.bml.conclave_admitted")
    if gate_type == "encounter" and gate_id not in state.resolved_encounters:
        raise ValueError(f"route_locked:{gate_id}")

    nxt = state.model_copy(deep=True)
    nxt.location = destination
    nxt.clock_rounds += rounds
    if destination == "loc.bml.coven_shrine" and nxt.quest_coven == "unavailable":
        nxt.quest_coven = "met"
    texts = [describe_location_text_id(nxt, destination)]
    nxt.last_text_ids = texts
    return LegacyActionResult(state=nxt, text_ids=texts, clock_delta=rounds)


def describe_location_text_id(state: LegacySlice1State, location: str) -> str:
    """Select the exact reviewed catalog text_id for a location's current state."""
    if location == "loc.bml.bluff_overlook":
        return "bml.bluff_overlook.description"
    if location == "loc.bml.gatehouse":
        if "encounter.bml.gatehouse" not in state.resolved_encounters:
            return "bml.gatehouse.guarded"
        return "bml.gatehouse.sunlit" if "shutter.bml.gatehouse" in state.open_shutters else "bml.gatehouse.cleared"
    if location == "loc.bml.scriptorium":
        if "encounter.bml.scriptorium" not in state.resolved_encounters:
            return "bml.scriptorium.guarded"
        return "bml.scriptorium.sunlit" if "shutter.bml.scriptorium" in state.open_shutters else "bml.scriptorium.cleared"
    if location == "loc.bml.barracks":
        return "bml.barracks.cleared" if "encounter.bml.barracks" in state.resolved_encounters else "bml.barracks.guarded"
    if location == "loc.bml.sanctum":
        return "bml.sanctum.cleared" if "encounter.bml.darkheart" in state.resolved_encounters else "bml.sanctum.guarded"
    if location == "loc.bml.coven_landing":
        return "bml.coven_landing.description"
    if location == "loc.bml.coven_shrine":
        if state.quest_coven == "hostile_resolved":
            return "bml.coven_shrine.cleared"
        if state.quest_coven == "allied":
            return "bml.coven_shrine.allied"
        return "bml.coven_shrine.wary"
    return "bml.ilvaren.briefing" if location == "loc.bmu.gate" else "bml.mara.services"


def observe_location(state: LegacySlice1State) -> LegacyActionResult:
    """Chart the current 0918 or 1214 location (10 rounds first time; 0 rounds repeat)."""
    if state.location not in (CONCLAVE_LOCATIONS | COVEN_LOCATIONS):
        raise ValueError("nothing_to_chart_here")
    obs_id = f"observation.bml.{state.location.split('.')[-1]}"
    nxt = state.model_copy(deep=True)
    clock_delta = 0
    if obs_id not in nxt.observations:
        nxt.observations.add(obs_id)
        nxt.clock_rounds += 10
        clock_delta = 10
    text_id = describe_location_text_id(nxt, nxt.location)
    nxt.last_text_ids = [text_id]
    return LegacyActionResult(
        state=nxt,
        text_ids=[text_id],
        clock_delta=clock_delta,
        details={"observation_id": obs_id},
    )


def operate_sun_shutter(
    state: LegacySlice1State,
    shutter_id: str,
    hero_id: str,
    method: Literal["athletics", "thieves_tools"],
    *,
    rng: random.Random | None = None,
) -> LegacyActionResult:
    """Attempt to wrench open a 0918 sun-shutter (10 rounds) to flood the room with daylight."""
    if shutter_id not in SUN_SHUTTERS:
        raise ValueError(f"unknown_shutter:{shutter_id}")
    loc, base_dc, intel_dc = SUN_SHUTTERS[shutter_id]
    if state.location != loc:
        raise ValueError(f"shutter_not_at_location:{state.location}")
    if shutter_id in state.open_shutters:
        raise ValueError(f"shutter_already_open:{shutter_id}")
    cooldown_key = f"{shutter_id}:{hero_id}"
    if cooldown_key in state.shutter_cooldowns:
        raise ValueError(f"shutter_hero_must_rest_before_retry:{cooldown_key}")

    nxt = state.model_copy(deep=True)
    h = _hero(nxt, hero_id)
    if method == "thieves_tools" and not h.thieves_tools_carried:
        raise ValueError("thieves_tools_required")

    dc = intel_dc if nxt.fact_coven_intel else base_dc
    if method == "athletics":
        bonus = ability_modifier(h.strength) + (h.proficiency_bonus if h.athletics_proficient else 0)
    else:
        bonus = ability_modifier(h.dexterity) + (h.proficiency_bonus if h.thieves_tools_proficient else 0)

    dice = Dice(rng or random.Random(101))
    roll = dice.d20()
    total = roll + bonus
    succeeded = total >= dc
    nxt.clock_rounds += 10
    if succeeded:
        nxt.open_shutters.add(shutter_id)
        nxt.shutter_cooldowns = {k for k in nxt.shutter_cooldowns if not k.startswith(f"{shutter_id}:")}
    else:
        nxt.shutter_cooldowns.add(cooldown_key)
    return LegacyActionResult(
        state=nxt,
        text_ids=["bml.choice.open_shutter"],
        clock_delta=10,
        details={
            "shutter_id": shutter_id,
            "hero_id": hero_id,
            "hero_name": h.name,
            "method": method,
            "dc": dc,
            "roll": roll,
            "bonus": bonus,
            "total": total,
            "succeeded": succeeded,
        },
    )


def retreat_to_bluff_overlook(state: LegacySlice1State) -> LegacyActionResult:
    """Safe ordered withdrawal from any 0918 interior room to the sunlit Bluff Overlook.

    Preserves all damage, spent resources, and hp_max_reduction; undead never pursue into daylight.
    """
    if state.location not in CONCLAVE_LOCATIONS:
        raise ValueError("retreat_only_from_0918_conclave")
    if not _living_heroes(state):
        raise ValueError("no_living_heroes")
    nxt = state.model_copy(deep=True)
    clock_delta = 0 if nxt.location == "loc.bml.bluff_overlook" else 10
    nxt.location = "loc.bml.bluff_overlook"
    nxt.clock_rounds += clock_delta
    nxt.active_ward_encounter = None
    texts = ["bml.choice.retreat_bluff", "bml.bluff_overlook.description"]
    nxt.last_text_ids = texts
    return LegacyActionResult(state=nxt, text_ids=texts, clock_delta=clock_delta)


def take_rest(state: LegacySlice1State, kind: Literal["short", "long"]) -> LegacyActionResult:
    """Enforce exact Q3 rest boundaries: Short Rest at Bluff/Town/Allied Coven; Long Rest ONLY at Town Inn."""
    if not _living_heroes(state):
        raise ValueError("no_living_heroes")
    if kind == "short":
        allowed_short = {"loc.bml.bluff_overlook", "loc.bm.temple", "loc.bm.inn"}
        if state.quest_coven == "allied":
            allowed_short.add("loc.bml.coven_shrine")
        if state.location not in allowed_short:
            raise ValueError(f"short_rest_not_allowed_here:{state.location}")
        nxt = state.model_copy(deep=True)
        nxt.clock_rounds += 600  # 1 hour
        nxt.shutter_cooldowns.clear()
        for h in _living_heroes(nxt):
            # SRD 5.2 Rules Glossary -> Short Rest (p. 187), rules/SRD_CC_v5.2.pdf:
            # To start a Short Rest, you must have at least 1 Hit Point.
            if h.hp <= 0:
                continue
            # Recover up to half missing HP (bounded by reduced hp_max — Short Rest NEVER clears hp_max_reduction!)
            missing = max(0, h.hp_max - h.hp)
            h.hp = min(h.hp_max, h.hp + (missing + 1) // 2)
        return LegacyActionResult(state=nxt, text_ids=[], clock_delta=600, details={"rest": "short"})

    # Long Rest: strictly Castle Blackmarsh Inn only (never inside 0918 or 1214!)
    if state.location != "loc.bm.inn":
        raise ValueError(f"long_rest_requires_castle_blackmarsh_inn:{state.location}")
    if state.gold_gp < INN_LONG_REST_GP:
        raise ValueError("insufficient_gold_for_long_rest")
    nxt = state.model_copy(deep=True)
    nxt.gold_gp -= INN_LONG_REST_GP
    nxt.clock_rounds += 4800  # 8 hours
    nxt.shutter_cooldowns.clear()
    restored_total = 0
    for h in _living_heroes(nxt):
        # SRD 5.2 Rules Glossary -> Long Rest (p. 185), rules/SRD_CC_v5.2.pdf:
        # To start a Long Rest, you must have at least 1 Hit Point; reduced Hit Point maximum returns to normal.
        if h.hp <= 0:
            continue
        if h.hp_max_reduction > 0:
            h.hp_max += h.hp_max_reduction
            restored_total += h.hp_max_reduction
            h.hp_max_reduction = 0
        h.hp = h.hp_max
    return LegacyActionResult(
        state=nxt,
        text_ids=[],
        gold_delta=-INN_LONG_REST_GP,
        clock_delta=4800,
        details={"rest": "long", "hp_max_restored": restored_total},
    )


def temple_restore_max_hp(state: LegacySlice1State, hero_id: str) -> LegacyActionResult:
    """Paid Temple Greater Restoration (120 gp) at loc.bm.temple — accessible to ALL no-Cleric parties."""
    if state.location != "loc.bm.temple":
        raise ValueError("must_be_at_temple")
    nxt = state.model_copy(deep=True)
    h = _hero(nxt, hero_id)
    if h.hp_max_reduction <= 0:
        raise ValueError("hero_has_no_hp_max_reduction")
    if nxt.gold_gp < TEMPLE_RESTORATION_GP:
        raise ValueError("insufficient_gold_for_temple_restoration")
    restored = h.hp_max_reduction
    h.hp_max += restored
    h.hp_max_reduction = 0
    nxt.gold_gp -= TEMPLE_RESTORATION_GP
    nxt.clock_rounds += 10
    return LegacyActionResult(
        state=nxt,
        text_ids=["bml.choice.temple_restore"],
        gold_delta=-TEMPLE_RESTORATION_GP,
        clock_delta=10,
        details={"hero_id": hero_id, "hp_max_restored": restored},
    )


def buy_temple_counter_scroll(
    state: LegacySlice1State,
    spell_id: str,
    buyer_hero_id: str,
) -> LegacyActionResult:
    """Purchase a counter-undead Spell Scroll from Temple stock, disclosing exact SRD 5.2 class legality."""
    if state.location != "loc.bm.temple":
        raise ValueError("must_be_at_temple")
    if spell_id not in TEMPLE_SCROLL_STOCK:
        raise ValueError(f"scroll_not_stocked:{spell_id}")
    if state.temple_scroll_stock.get(spell_id, 0) <= 0:
        raise ValueError(f"scroll_out_of_stock:{spell_id}")
    price_gp, _ = TEMPLE_SCROLL_STOCK[spell_id]
    if state.gold_gp < price_gp:
        raise ValueError("insufficient_gold_for_scroll")

    nxt = state.model_copy(deep=True)
    buyer = _hero(nxt, buyer_hero_id)
    nxt.gold_gp -= price_gp
    nxt.temple_scroll_stock[spell_id] -= 1
    item_id = f"spell_scroll:{spell_id}"
    buyer.carried_items.append(item_id)
    legal_casters = [h.id for h in _living_heroes(nxt) if scroll_legal_for_class(h.class_kit, spell_id)]
    return LegacyActionResult(
        state=nxt,
        text_ids=["bml.mara.services"],
        gold_delta=-price_gp,
        details={
            "item_id": item_id,
            "buyer_hero_id": buyer_hero_id,
            "buyer_can_cast_srd": scroll_legal_for_class(buyer.class_kit, spell_id),
            "legal_party_casters": legal_casters,
            "srd_classes": list(SPELLS[spell_id]["classes"]),
        },
    )


def coven_parley_pact(state: LegacySlice1State) -> LegacyActionResult:
    """Seal non-hostile anti-Darkheart truce with Elder Maren Vael at 1214 (mutually exclusive with combat)."""
    if state.location != "loc.bml.coven_shrine":
        raise ValueError("must_be_at_coven_shrine")
    if state.quest_coven == "hostile_resolved" or "encounter.bml.coven_shrine" in state.resolved_encounters:
        raise ValueError("coven_already_destroyed")
    if state.quest_coven == "allied":
        raise ValueError("coven_already_allied")

    nxt = state.model_copy(deep=True)
    xp, gp = _award_once(nxt, "reward.bml.coven_resolution", party_xp=2000, gold_gp=0)
    nxt.quest_coven = "allied"
    nxt.fact_coven_intel = True
    nxt.fact_coven_ward_boon = True
    nxt.fact_rumor13_refuted = True
    nxt.clock_rounds += 20
    texts = ["bml.maren.testimony", "bml.maren.pact_offer", "bml.maren.pact_sealed"]
    nxt.last_text_ids = texts
    return LegacyActionResult(state=nxt, text_ids=texts, xp_awarded=xp, gold_delta=gp, clock_delta=20)


def coven_marsh_restoration(state: LegacySlice1State, hero_id: str) -> LegacyActionResult:
    """Paid Coven Marsh Restoration (60 gp) at 1214 when allied — fast no-Cleric recovery."""
    if state.location != "loc.bml.coven_shrine":
        raise ValueError("must_be_at_coven_shrine")
    if state.quest_coven != "allied":
        raise ValueError("coven_alliance_required")
    nxt = state.model_copy(deep=True)
    h = _hero(nxt, hero_id)
    if h.hp_max_reduction <= 0:
        raise ValueError("hero_has_no_hp_max_reduction")
    if nxt.gold_gp < COVEN_RESTORATION_GP:
        raise ValueError("insufficient_gold_for_coven_restoration")
    restored = h.hp_max_reduction
    h.hp_max += restored
    h.hp_max_reduction = 0
    nxt.gold_gp -= COVEN_RESTORATION_GP
    nxt.clock_rounds += 10
    return LegacyActionResult(
        state=nxt,
        text_ids=["bml.choice.coven_restore"],
        gold_delta=-COVEN_RESTORATION_GP,
        clock_delta=10,
        details={"hero_id": hero_id, "hp_max_restored": restored},
    )


def activate_coven_ward_boon(state: LegacySlice1State, encounter_id: str) -> LegacyActionResult:
    """Invoke Elder Maren's once-only Marsh-Ward Charm for a 0918 Wraith/Darkheart assault."""
    if encounter_id not in {"encounter.bml.scriptorium", "encounter.bml.barracks", "encounter.bml.darkheart"}:
        raise ValueError(f"ward_boon_invalid_encounter:{encounter_id}")
    if not state.fact_coven_ward_boon or state.fact_coven_ward_consumed:
        raise ValueError("coven_ward_boon_unavailable")
    loc, _, _ = ENCOUNTER_SPECS[encounter_id]
    if state.location != loc:
        raise ValueError(f"must_be_at_encounter_location:{loc}")
    nxt = state.model_copy(deep=True)
    nxt.fact_coven_ward_consumed = True
    nxt.active_ward_encounter = encounter_id
    return LegacyActionResult(
        state=nxt,
        text_ids=["bml.maren.pact_sealed"],
        details={"ward_active_for": encounter_id},
    )


def resolve_encounter(
    state: LegacySlice1State,
    encounter_id: str,
    *,
    drain_by_hero: dict[str, int] | None = None,
) -> LegacyActionResult:
    """Commit victory on a Slice 1 encounter, awarding exact once-only SRD XP & applying real drain."""
    if encounter_id not in ENCOUNTER_SPECS:
        raise ValueError(f"unknown_encounter:{encounter_id}")
    loc, bal_key, warning_tid = ENCOUNTER_SPECS[encounter_id]
    if state.location != loc:
        raise ValueError(f"wrong_location_for_encounter:{state.location}!={loc}")
    if encounter_id in state.resolved_encounters:
        raise ValueError(f"encounter_already_resolved:{encounter_id}")
    if encounter_id == "encounter.bml.coven_shrine" and state.quest_coven == "allied":
        raise ValueError("coven_already_allied_cannot_claim_duplicate_resolution")

    # Verify every monster in the encounter resolves strictly against creatures_legacy
    for cid in SLICE1_ENCOUNTERS[bal_key]:
        resolve_legacy_creature(cid)

    nxt = state.model_copy(deep=True)
    ward_protected = nxt.active_ward_encounter == encounter_id
    nxt.active_ward_encounter = None

    # Validate & apply any recorded post-combat Life Drain upfront before awarding victory XP
    if drain_by_hero:
        for hid, amt in drain_by_hero.items():
            if amt < 0:
                raise ValueError(f"negative_drain_amount:{hid}")
            _hero(nxt, hid)  # validates hero exists & is living even if ward protects them
        if not ward_protected:
            for hid, amt in drain_by_hero.items():
                if amt > 0:
                    h = _hero(nxt, hid)
                    applied = min(amt, h.hp_max)
                    h.hp_max -= applied
                    h.hp_max_reduction += applied
                    h.hp = min(h.hp, h.hp_max)
                    if h.hp_max == 0:
                        h.dead = True
            if not _living_heroes(nxt):
                raise ValueError("party_defeated_no_victory_payout")

    reward_id = (
        "reward.bml.coven_resolution"
        if encounter_id == "encounter.bml.coven_shrine"
        else f"reward.bml.{encounter_id.split('.')[-1]}"
    )
    srd_xp = encounter_srd_xp(bal_key)
    xp, gp = _award_once(nxt, reward_id, party_xp=srd_xp, gold_gp=0)
    nxt.resolved_encounters.add(encounter_id)

    texts: list[str] = []
    if encounter_id == "encounter.bml.darkheart":
        texts.append("bml.darkheart.challenge")
    if encounter_id == "encounter.bml.coven_shrine":
        nxt.quest_coven = "hostile_resolved"
        nxt.fact_rumor13_refuted = True
    texts.append(describe_location_text_id(nxt, loc))
    nxt.clock_rounds += 10
    nxt.last_text_ids = texts
    return LegacyActionResult(
        state=nxt,
        text_ids=texts,
        xp_awarded=xp,
        gold_delta=gp,
        clock_delta=10,
        details={"encounter_id": encounter_id, "srd_xp": srd_xp, "ward_protected": ward_protected},
    )


def collect_document(state: LegacySlice1State, item_id: str, hero_id: str) -> LegacyActionResult:
    """Pick up a key Slice 1 document; activates its delivery quest ONLY on pickup."""
    doc_specs = {
        "item.bml.conclave_ledger": ("loc.bml.scriptorium", "encounter.bml.scriptorium", "bml.doc.conclave_ledger"),
        "item.bml.darkheart_orders": ("loc.bml.sanctum", "encounter.bml.darkheart", "bml.doc.darkheart_orders"),
    }
    if item_id not in doc_specs:
        raise ValueError(f"unknown_document:{item_id}")
    loc, req_enc, text_id = doc_specs[item_id]
    if state.location != loc:
        raise ValueError(f"document_not_here:{state.location}")
    if req_enc not in state.resolved_encounters:
        raise ValueError(f"encounter_must_be_resolved:{req_enc}")
    if item_id in state.collected_items:
        raise ValueError(f"document_already_collected:{item_id}")

    nxt = state.model_copy(deep=True)
    carrier = _hero(nxt, hero_id)
    carrier.carried_items.append(item_id)
    nxt.collected_items.add(item_id)
    if item_id == "item.bml.conclave_ledger":
        nxt.quest_ledger = "active"
    elif item_id == "item.bml.darkheart_orders":
        nxt.quest_orders = "active"
        nxt.fact_rumor13_refuted = True
    nxt.last_text_ids = [text_id]
    return LegacyActionResult(state=nxt, text_ids=[text_id])


def collect_cache(state: LegacySlice1State, cache_id: str, hero_id: str) -> LegacyActionResult:
    """Collect a once-only authored treasure cache."""
    cache_specs = {
        "cache.bml.scriptorium": ("loc.bml.scriptorium", "encounter.bml.scriptorium", 140, ["potion_greater_healing"]),
        "cache.bml.sanctum": ("loc.bml.sanctum", "encounter.bml.darkheart", 360, ["spell_scroll:greater_restoration"]),
        "cache.bml.coven_chest": (
            "loc.bml.coven_shrine",
            "encounter.bml.coven_shrine",
            180,
            ["spell_scroll:daylight", "spell_scroll:greater_restoration"],
        ),
    }
    if cache_id not in cache_specs:
        raise ValueError(f"unknown_cache:{cache_id}")
    loc, req_enc, gp, items = cache_specs[cache_id]
    if state.location != loc:
        raise ValueError(f"cache_not_here:{state.location}")
    if req_enc not in state.resolved_encounters:
        raise ValueError(f"encounter_must_be_resolved:{req_enc}")
    if cache_id in state.collected_caches:
        raise ValueError(f"cache_already_collected:{cache_id}")

    nxt = state.model_copy(deep=True)
    carrier = _hero(nxt, hero_id)
    _, gold_added = _award_once(nxt, f"reward.bml.{cache_id.split('.')[-1]}_cache", party_xp=0, gold_gp=gp)
    nxt.collected_caches.add(cache_id)
    carrier.carried_items.extend(items)
    return LegacyActionResult(
        state=nxt,
        text_ids=[],
        gold_delta=gold_added,
        details={"cache_id": cache_id, "items": list(items)},
    )


def deliver_document(state: LegacySlice1State, item_id: str) -> LegacyActionResult:
    """Deliver a carried document to Warden Ilvaren Sael at loc.bmu.gate."""
    if state.location != "loc.bmu.gate":
        raise ValueError("must_be_at_castle_gate")
    specs = {
        "item.bml.conclave_ledger": ("reward.bml.ledger_delivery", 1200, 120, "bml.ilvaren.ledger_delivered"),
        "item.bml.darkheart_orders": ("reward.bml.orders_delivery", 1600, 180, "bml.ilvaren.orders_delivered"),
    }
    if item_id not in specs:
        raise ValueError(f"unknown_deliverable:{item_id}")
    reward_id, xp_amt, gp_amt, tid = specs[item_id]
    nxt = state.model_copy(deep=True)
    carrier = next((h for h in _living_heroes(nxt) if item_id in h.carried_items), None)
    if carrier is None:
        raise ValueError(f"document_not_carried:{item_id}")
    carrier.carried_items.remove(item_id)
    xp, gp = _award_once(nxt, reward_id, party_xp=xp_amt, gold_gp=gp_amt)
    if item_id == "item.bml.conclave_ledger":
        nxt.quest_ledger = "delivered"
    else:
        nxt.quest_orders = "delivered"
        nxt.fact_rumor13_refuted = True
        nxt.fact_slice2_vault_hook = True
    nxt.last_text_ids = [tid]
    return LegacyActionResult(state=nxt, text_ids=[tid], xp_awarded=xp, gold_delta=gp)


def settle_commission(
    state: LegacySlice1State,
    mode: Literal["full", "partial", "abandon"],
) -> LegacyActionResult:
    """Settle quest.bml.conclave with Mara Venn at loc.bm.temple (once-only)."""
    if state.location != "loc.bm.temple":
        raise ValueError("must_be_at_temple")
    if state.quest_conclave != "active":
        raise ValueError(f"commission_not_active:{state.quest_conclave}")
    nxt = state.model_copy(deep=True)

    if mode == "abandon":
        nxt.quest_conclave = "abandoned"
        return LegacyActionResult(state=nxt, text_ids=["bml.mara.services"])

    if mode == "full":
        if "encounter.bml.darkheart" not in nxt.resolved_encounters:
            raise ValueError("darkheart_not_defeated")
        xp, gp = _award_once(nxt, "reward.bml.conclave_commission", party_xp=4000, gold_gp=450)
        nxt.quest_conclave = "full"
        nxt.last_text_ids = ["bml.mara.settle_full"]
        return LegacyActionResult(state=nxt, text_ids=["bml.mara.settle_full"], xp_awarded=xp, gold_delta=gp)

    # Partial recon: requires Bluff Overlook observation + either an interior observation or 1214 Coven intel
    interior_obs = nxt.observations & {
        "observation.bml.gatehouse",
        "observation.bml.scriptorium",
        "observation.bml.barracks",
        "observation.bml.sanctum",
    }
    if "observation.bml.bluff_overlook" not in nxt.observations or (not interior_obs and not nxt.fact_coven_intel):
        raise ValueError("partial_recon_requires_bluff_and_interior_or_coven_intel")
    xp, gp = _award_once(nxt, "reward.bml.conclave_commission", party_xp=1500, gold_gp=150)
    nxt.quest_conclave = "partial"
    nxt.last_text_ids = ["bml.mara.settle_partial"]
    return LegacyActionResult(state=nxt, text_ids=["bml.mara.settle_partial"], xp_awarded=xp, gold_delta=gp)


def emit_k1_faction_hooks(state: LegacySlice1State) -> list[LegacyK1FactionHook]:
    """Produce pure K1 regional faction/rumor descriptors for sequential integration."""
    hooks: list[LegacyK1FactionHook] = []
    if state.fact_rumor13_refuted:
        hooks.append(
            LegacyK1FactionHook(
                key="blackmarsh.rumor.13",
                kind="rumor",
                status="disproved_false",
                source_anchor="RTF L139 (Atacyl destroyed 40 years ago; confirmed by 0918/1214)",
            )
        )
    if state.quest_conclave in {"partial", "full"}:
        hooks.append(
            LegacyK1FactionHook(
                key="blackmarsh.hex.0918",
                kind="site",
                status="cleared" if state.quest_conclave == "full" else "scouted",
                source_anchor="RTF L274-275",
            )
        )
    if state.quest_coven in {"allied", "hostile_resolved"}:
        hooks.append(
            LegacyK1FactionHook(
                key="blackmarsh.hex.1214",
                kind="site",
                status="allied" if state.quest_coven == "allied" else "cleared",
                source_anchor="RTF L294-295",
            )
        )
    if state.quest_conclave == "full":
        hooks.append(
            LegacyK1FactionHook(
                key="blackmarsh.faction.rangers",
                kind="faction_signal",
                status="bluff_threat_broken_report_ready",
                source_anchor="RTF L170-178 (optional K1 Borders hook)",
            )
        )
    return hooks


def validate_legacy_development_fixture(fixture_path: Path, text_root: Path) -> dict[str, Any]:
    """Validate the Slice 1 development YAML against the approved text catalog and creature blocks."""
    from adventure.loader import load_catalog_fast, read_yaml_fast
    raw = read_yaml_fast(fixture_path)
    if raw.get("id") != "blackmarsh_legacy_slice1":
        raise ValueError("unexpected_fixture_id")
    if raw.get("strict_locks", {}).get("rumor_13_stays_false") is not True:
        raise ValueError("rumor_13_lock_missing")
    catalog = load_catalog_fast(raw["text_catalog"], text_root, approved=True)
    known_ids = {a.id for a in catalog.assets}

    def _walk_text_ids(node: Any) -> None:
        if isinstance(node, dict):
            if "text_id" in node:
                tid = node["text_id"]
                if tid not in known_ids:
                    raise ValueError(f"unknown_or_unapproved_text_id:{tid}")
            for val in node.values():
                _walk_text_ids(val)
        elif isinstance(node, list):
            for item in node:
                _walk_text_ids(item)

    _walk_text_ids(raw)
    for enc in raw.get("encounters", []):
        for actor in enc.get("actors", []):
            resolve_legacy_creature(actor["creature_id"])
    return raw


# ---------------------------------------------------------------------------
# Schema-13 Save / Load & Pre-Legacy Migration Contract
# ---------------------------------------------------------------------------


def export_legacy_save_payload(state: LegacySlice1State) -> dict[str, Any]:
    """Serialize Legacy Slice 1 state as a JSON-safe Schema-13 campaign sub-document."""
    return {
        "schema_version": LEGACY_SCHEMA_VERSION,
        "package_id": "blackmarsh_legacy_slice1",
        "legacy_state": state.model_dump(mode="json"),
    }


def import_legacy_save_payload(
    payload: dict[str, Any],
    *,
    default_heroes: list[LegacyHeroState] | None = None,
    default_gold_gp: int = 500,
) -> LegacySlice1State:
    """Load a Schema-13 Legacy payload or forward-migrate a pre-Legacy (<=12) campaign save."""
    version = payload.get("schema_version", 12)
    if not isinstance(version, int) or isinstance(version, bool):
        raise ValueError("invalid_schema_version")
    if version > LEGACY_SCHEMA_VERSION:
        raise ValueError(f"unsupported_future_schema:{version}")

    raw_state = payload.get("legacy_state")
    if raw_state is None:
        if version > 12:
            raise ValueError("missing_legacy_state_for_schema_13")
        if not default_heroes:
            raise ValueError("default_heroes_required_for_migration")
        return LegacySlice1State(heroes=[h.model_copy(deep=True) for h in default_heroes], gold_gp=default_gold_gp)

    if payload.get("package_id") not in (None, "blackmarsh_legacy_slice1"):
        raise ValueError(f"unexpected_legacy_package_id:{payload.get('package_id')}")
    return LegacySlice1State.model_validate(raw_state)


# ---------------------------------------------------------------------------
# Integrated Schema-13 K1/K3 Bridge & Stateful Session (matches Borders API)
# ---------------------------------------------------------------------------


def sync_legacy_to_schema13_k1(
    state: LegacySlice1State,
    k1_ledger: Any,
    *,
    current_round: int | None = None,
) -> list[str]:
    """Apply Legacy Slice 1 factual outcomes & witness reports onto shared Schema-13 K1 ledger."""
    from adventure.k1_factions import (
        BLACKMARSH_ALL_KNOWLEDGE,
        BLACKMARSH_FACTIONS,
        LEGACY_WITNESS_REPORTS,
        file_witness_report,
        has_standing_at_least,
        hear_rumor,
        is_factual_gate_satisfied,
        is_rumor_refuted,
        refute_rumor,
        verify_knowledge,
    )

    now = state.clock_rounds if current_round is None else int(current_round)
    applied: list[str] = []

    # Optional two-way read: Borders Rangers standing enriches Legacy briefing state.
    if has_standing_at_least(k1_ledger, "faction.bm.rangers", "cordial"):
        state.k1_rangers_allied = True

    if (
        state.quest_conclave != "unavailable"
        and not state.fact_rumor13_refuted
        and (
            "rumor.bm.13" not in k1_ledger.knowledge
            or k1_ledger.knowledge["rumor.bm.13"].status == "unheard"
        )
    ):
        hear_rumor(
            k1_ledger,
            knowledge_id="rumor.bm.13",
            declarations=BLACKMARSH_ALL_KNOWLEDGE,
            heard_from="actor.bm.mara",
            current_round=now,
        )
        applied.append("heard:rumor.bm.13")

    if state.fact_rumor13_refuted and not is_rumor_refuted(k1_ledger, "rumor.bm.13"):
        refute_rumor(
            k1_ledger,
            knowledge_id="rumor.bm.13",
            declarations=BLACKMARSH_ALL_KNOWLEDGE,
            evidence_note="Confirmed false via 1214 Coven eyewitness testimony and/or Darkheart's 0918 campaign orders.",
            current_round=now,
            witnesses=("actor.bml.maren", "actor.bmu.ilvaren"),
        )
        applied.append("refuted:rumor.bm.13")

    if (
        "observation.bml.bluff_overlook" in state.observations
        and not is_factual_gate_satisfied(k1_ledger, "fact.bm.0918.conclave_scouted")
    ):
        verify_knowledge(
            k1_ledger,
            knowledge_id="fact.bm.0918.conclave_scouted",
            declarations=BLACKMARSH_ALL_KNOWLEDGE,
            evidence_note="Charted 0918 Bluff Overlook and conclave approach.",
            current_round=now,
            witnessed=True,
        )
        applied.append("verified:fact.bm.0918.conclave_scouted")

    if (
        state.quest_coven == "allied"
        and not is_factual_gate_satisfied(k1_ledger, "fact.bm.1214.coven_testimony")
    ):
        verify_knowledge(
            k1_ledger,
            knowledge_id="fact.bm.1214.coven_testimony",
            declarations=BLACKMARSH_ALL_KNOWLEDGE,
            evidence_note="Elder Maren Vael testified to Atacyl's death and sealed anti-Darkheart truce.",
            current_round=now,
            witnessed=True,
        )
        applied.append("verified:fact.bm.1214.coven_testimony")

    if (
        "encounter.bml.darkheart" in state.resolved_encounters
        and not is_factual_gate_satisfied(k1_ledger, "fact.bm.0918.darkheart_broken")
    ):
        verify_knowledge(
            k1_ledger,
            knowledge_id="fact.bm.0918.darkheart_broken",
            declarations=BLACKMARSH_ALL_KNOWLEDGE,
            evidence_note="Sir Autse Darkheart destroyed inside 0918 War-Sanctum.",
            current_round=now,
            witnessed=True,
        )
        applied.append("verified:fact.bm.0918.darkheart_broken")

    if (
        state.fact_slice2_vault_hook
        and not is_factual_gate_satisfied(k1_ledger, "fact.bm.0913.deep_vault_tally")
    ):
        verify_knowledge(
            k1_ledger,
            knowledge_id="fact.bm.0913.deep_vault_tally",
            declarations=BLACKMARSH_ALL_KNOWLEDGE,
            evidence_note="Darkheart's ciphered orders delivered to Warden Ilvaren Sael (Slice 2 hook).",
            current_round=now,
            witnessed=True,
        )
        applied.append("verified:fact.bm.0913.deep_vault_tally")

    # File once-only witness standing reports when their evidentiary gates are satisfied.
    if (
        is_rumor_refuted(k1_ledger, "rumor.bm.13")
        and state.quest_orders == "delivered"
        and "report.bml.rumor13_refuted_ilvaren" not in k1_ledger.witness_reports
    ):
        file_witness_report(
            k1_ledger,
            LEGACY_WITNESS_REPORTS["report.bml.rumor13_refuted_ilvaren"],
            factions=BLACKMARSH_FACTIONS,
            declarations=BLACKMARSH_ALL_KNOWLEDGE,
            current_round=now,
        )
        applied.append("report:report.bml.rumor13_refuted_ilvaren")

    if (
        state.quest_conclave == "full"
        and is_factual_gate_satisfied(k1_ledger, "fact.bm.0918.darkheart_broken")
        and "report.bml.conclave_broken_rangers" not in k1_ledger.witness_reports
    ):
        file_witness_report(
            k1_ledger,
            LEGACY_WITNESS_REPORTS["report.bml.conclave_broken_rangers"],
            factions=BLACKMARSH_FACTIONS,
            declarations=BLACKMARSH_ALL_KNOWLEDGE,
            current_round=now,
        )
        applied.append("report:report.bml.conclave_broken_rangers")

    return applied


def _default_legacy_party(level: int = 6, *, no_cleric: bool = False) -> list[LegacyHeroState]:
    if no_cleric:
        specs = [
            ("garret", "Garret", "fighter", 52, 18, 12, True, False),
            ("sable", "Sable", "wizard", 38, 8, 14, False, False),
            ("pip", "Pip", "bard", 42, 10, 14, False, False),
            ("cora", "Cora", "rogue", 42, 10, 18, False, True),
        ]
    else:
        specs = [
            ("ada", "Ada", "fighter", 52, 18, 12, True, False),
            ("ember", "Ember", "sorcerer", 38, 8, 14, False, False),
            ("dawn", "Dawn", "cleric", 44, 14, 10, False, False),
            ("shade", "Shade", "rogue", 42, 10, 18, False, True),
        ]
    return [
        LegacyHeroState(
            id=hid,
            name=name,
            class_kit=kit,
            level=level,
            hp=hp,
            hp_max=hp,
            strength=str_val,
            dexterity=dex_val,
            athletics_proficient=ath,
            thieves_tools_carried=tools,
            thieves_tools_proficient=tools,
        )
        for hid, name, kit, hp, str_val, dex_val, ath, tools in specs
    ]


@lru_cache(maxsize=1)
def _cached_legacy_catalog():
    repo_root = Path(__file__).resolve().parents[2]
    return load_catalog("blackmarsh_legacy", repo_root / "content/text", approved=True)


class LegacySlice1Session:
    """Stateful deterministic session for Blackmarsh: Atacyl's Legacy Slice 1 with Schema-13 K1/K3 sync."""

    def __init__(
        self,
        *,
        party_level: int = 6,
        party_gp: int = 500,
        no_cleric: bool = False,
        seed: int = 918,
        state: LegacySlice1State | None = None,
        k1_factions: Any | None = None,
        k3_travel: Any | None = None,
    ) -> None:
        from adventure.k1_factions import BLACKMARSH_FACTIONS, initialize_faction_ledger
        from adventure.k3_travel import initialize_travel_ledger

        self.seed = int(seed)
        self.rng = random.Random(self.seed)
        self.state = state or LegacySlice1State(
            heroes=_default_legacy_party(level=party_level, no_cleric=no_cleric),
            gold_gp=party_gp,
        )
        self.k1_factions = k1_factions or initialize_faction_ledger(BLACKMARSH_FACTIONS)
        self.k3_travel = k3_travel or initialize_travel_ledger()
        self.catalog = _cached_legacy_catalog()
        self._text_by_id = {a.id: a.text for a in self.catalog.assets}
        sync_legacy_to_schema13_k1(self.state, self.k1_factions)

    def current_description(self) -> str:
        tid = describe_location_text_id(self.state, self.state.location)
        return self._text_by_id.get(tid, tid)

    def resolve_texts(self, text_ids: list[str]) -> list[dict[str, str]]:
        return [{"id": tid, "text": self._text_by_id.get(tid, tid)} for tid in text_ids]

    def _commit(self, res: LegacyActionResult) -> LegacyActionResult:
        from adventure.k3_travel import (
            BLACKMARSH_ALL_CLOCKS,
            BLACKMARSH_BORDERS_SIGNALS,
            advance_clocks_and_signals,
        )

        self.state = res.state
        if res.clock_delta > 0:
            advance_clocks_and_signals(
                self.k3_travel,
                delta_rounds=res.clock_delta,
                new_current_round=self.state.clock_rounds,
                clock_specs=BLACKMARSH_ALL_CLOCKS,
                signal_specs=BLACKMARSH_BORDERS_SIGNALS,
            )
        k1_updates = sync_legacy_to_schema13_k1(self.state, self.k1_factions)
        if k1_updates:
            res = res.model_copy(update={"details": {**res.details, "k1_updates": k1_updates}})
        return res

    def offer_commission(self) -> LegacyActionResult:
        return self._commit(offer_commission(self.state))

    def accept_commission(self) -> LegacyActionResult:
        return self._commit(accept_commission(self.state))

    def travel(self, destination: str) -> LegacyActionResult:
        return self._commit(travel(self.state, destination))

    def observe_location(self) -> LegacyActionResult:
        return self._commit(observe_location(self.state))

    def operate_sun_shutter(
        self,
        shutter_id: str,
        hero_id: str,
        method: Literal["athletics", "thieves_tools"],
    ) -> LegacyActionResult:
        return self._commit(operate_sun_shutter(self.state, shutter_id, hero_id, method, rng=self.rng))

    def retreat_to_bluff_overlook(self) -> LegacyActionResult:
        return self._commit(retreat_to_bluff_overlook(self.state))

    def take_rest(self, kind: Literal["short", "long"]) -> LegacyActionResult:
        return self._commit(take_rest(self.state, kind))

    def temple_restore_max_hp(self, hero_id: str) -> LegacyActionResult:
        return self._commit(temple_restore_max_hp(self.state, hero_id))

    def buy_temple_counter_scroll(self, spell_id: str, buyer_hero_id: str) -> LegacyActionResult:
        return self._commit(buy_temple_counter_scroll(self.state, spell_id, buyer_hero_id))

    def coven_parley_pact(self) -> LegacyActionResult:
        return self._commit(coven_parley_pact(self.state))

    def coven_marsh_restoration(self, hero_id: str) -> LegacyActionResult:
        return self._commit(coven_marsh_restoration(self.state, hero_id))

    def activate_coven_ward_boon(self, encounter_id: str) -> LegacyActionResult:
        return self._commit(activate_coven_ward_boon(self.state, encounter_id))

    def resolve_encounter(
        self,
        encounter_id: str,
        drain_by_hero: dict[str, int] | None = None,
    ) -> LegacyActionResult:
        return self._commit(resolve_encounter(self.state, encounter_id, drain_by_hero=drain_by_hero))

    def collect_document(self, item_id: str, hero_id: str) -> LegacyActionResult:
        return self._commit(collect_document(self.state, item_id, hero_id))

    def collect_cache(self, cache_id: str, hero_id: str) -> LegacyActionResult:
        return self._commit(collect_cache(self.state, cache_id, hero_id))

    def deliver_document(self, item_id: str) -> LegacyActionResult:
        return self._commit(deliver_document(self.state, item_id))

    def settle_commission(self, mode: Literal["full", "partial", "abandon"]) -> LegacyActionResult:
        return self._commit(settle_commission(self.state, mode))

    def dump_snapshot_json(self) -> str:
        import json

        payload = export_legacy_save_payload(self.state)
        payload["seed"] = self.seed
        payload["k1_factions"] = self.k1_factions.model_dump(mode="json")
        payload["k3_travel"] = self.k3_travel.model_dump(mode="json")
        return json.dumps(payload, sort_keys=True)

    @classmethod
    def from_snapshot_json(cls, raw: str) -> LegacySlice1Session:
        import json
        from adventure.k1_factions import FactionLedgerState
        from adventure.k3_travel import TravelLedgerState

        data = json.loads(raw)
        state = import_legacy_save_payload(data)
        k1 = FactionLedgerState.model_validate(data["k1_factions"]) if "k1_factions" in data else None
        k3 = TravelLedgerState.model_validate(data["k3_travel"]) if "k3_travel" in data else None
        return cls(seed=int(data.get("seed", 918)), state=state, k1_factions=k1, k3_travel=k3)
