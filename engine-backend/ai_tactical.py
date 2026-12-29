"""Archetype-driven deterministic tactical enemy AI planner.

Canonical rules baseline: ``rules/SRD_CC_v5.2.pdf`` (see root ``NOTICE``):
- Actions in Combat (Dash, Disengage, Dodge, Hide, Attack): pp. 179–183.
- Cover (Half +2, Three-Quarters +5, Total): p. 15.
- Opportunity Attacks & Flyby: pp. 185, 283, 295, 355.
- Concentration & Damage Types / Immunities: pp. 16–17, 179.
- Flying & Vertical Reach: p. 182.
- Goblins (Nimble Escape Bonus Action Disengage/Hide, Stealth +6): p. 287.
- Assassin / Spy (Cunning Action): pp. 256, 324.
- Red Dragon / Chimera Fire Breath cones & Legendary Actions: pp. 270, 315–316.

Design boundaries:
- Zero top-level runtime imports of ``game`` or ``game_*`` mixins.
- Never modifies or replaces legacy policies (``"chase"``, ``"hold_and_shoot"``,
  ``"stay_in_water"``); activates exclusively when ``session.ai_policy == "tactical"``.
- Never invents non-SRD mechanical Advantage (flanking is positional / Pack Tactics).
- 100% deterministic: every candidate ranking breaks ties explicitly by coordinates / unit ID.
"""
from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass
import heapq
import math
from typing import Any, Literal

from combat import (
    attack_roll_preview,
    can_attack_target,
    chebyshev_distance,
    has_attack_damage,
    has_ranged_disadvantage,
    is_ranged,
)
from grid import Grid
from los import cover_between, has_los, occluder_cells
from models import CastAction, Unit, Vec2, Vec3
from pathfinding import MELEE_RANGE_STEPS, PathResult, _edge_hop_cost, _height_map, dijkstra_reachable, in_step_range
from srd.abilities import get_ability, legal_targets
from srd.c5_l3_spells import emanation_cells, line_cells
from srd.c5_l4_l6_spells import cone_cells
from srd.checks import check_bonus
from srd.hide import can_attempt_hide, observer_can_see
from srd.mastery import effective_speed
from srd.opportunity import can_make_opportunity, opportunity_observers, split_path_at_opportunity
from srd.status import charmed_by, damage_after_traits

Archetype = Literal[
    "melee_brute",
    "skirmisher",
    "ranged_kiter",
    "spellcaster",
    "boss_flyer",
]

_EPS = 1e-9

# Concentration spells whose disruption yields the highest tactical swing.
_HIGH_PRIORITY_CONCENTRATION: frozenset[str] = frozenset({
    "spirit_guardians",
    "wall_of_fire",
    "web",
    "entangle",
    "hold_person",
    "hypnotic_pattern",
    "slow",
    "haste",
    "bless",
    "moonbeam",
    "spike_growth",
    "cloudkill",
    "black_tentacles",
    "conjure_animals",
    "sleet_storm",
    "polymorph",
    "banishment",
    "wall_of_force",
    "wall_of_thorns",
    "blade_barrier",
    "insect_plague",
    "flaming_sphere",
    "call_lightning",
    "stinking_cloud",
    "heat_metal",
    "faerie_fire",
    "aura_of_life",
})

# Ground-only hazards that flying creatures >= 10 ft aloft (or Wind Walk) clear safely.
_GROUND_ONLY_HAZARDS: frozenset[str] = frozenset({
    "grease",
    "spike_growth",
    "entangle",
    "web",
    "black_tentacles",
    "wall_of_thorns",
    "flaming_sphere",
})

_GOBLIN_KINDS: frozenset[str] = frozenset({
    "goblin",
    "goblin_spear",
    "goblin_club_shield",
    "goblin_shaman",
    "goblin_archer",
    "goblin_warrior",
    "goblin_boss",
    "goblin_minion",
})

_CUNNING_BLOCK_IDS: frozenset[str] = frozenset({
    "assassin",
    "raven_shadow_infiltrator",
    "shadow_infiltrator",
    "spy",
})

_SPELLCASTER_KINDS: frozenset[str] = frozenset({
    "goblin_shaman",
    "cultist_fanatic",
    "mage",
    "archmage",
    "priest",
    "druid",
    "coven_warlock",
})

_SKIRMISHER_KINDS: frozenset[str] = frozenset({
    "goblin",
    "goblin_spear",
    "goblin_club_shield",
    "goblin_warrior",
    "goblin_boss",
    "goblin_minion",
    "skeleton",
    "wight",
    "specter",
    "wraith",
    "ghoul",
    "shadow",
    "wolf",
    "dire_wolf",
    "scavenger_dog",
    "scavenger_dog_lean",
    "scavenger_dog_brindle",
    "giant_spider",
    "giant_wolf_spider",
    "panther",
    "centaur",
    "centaur_trooper",
    "bugbear",
    "spy",
    "scout",
    "assassin",
    "kobold",
})

# Preferred spell priority order for AI casters under tactical policy.
_AI_AOE_SPELLS: tuple[tuple[str, str, bool], ...] = (
    # (spell_id, damage_type_or_effect, requires_no_concentration)
    ("cone_of_cold", "cold", False),
    ("fireball", "fire", False),
    ("lightning_bolt", "lightning", False),
    ("burning_hands", "fire", False),
    ("thunderwave", "thunder", False),
    ("web", "restrained", True),
    ("entangle", "restrained", True),
    ("moonbeam", "radiant", True),
)

_COMPASS_8: tuple[tuple[int, int], ...] = (
    (0, -1),
    (1, -1),
    (1, 0),
    (1, 1),
    (0, 1),
    (-1, 1),
    (-1, 0),
    (-1, -1),
)


def _block_for(unit: Unit) -> Any:
    if not unit.stat_block:
        return None
    from srd.creatures_legacy import block_for_any
    return block_for_any(unit)


def has_flyby_trait(unit: Unit, block: Any = None) -> bool:
    """Monsters -> Gargoyle (p. 283) / Hippogriff (p. 295) / Animals -> Owl (p. 355)."""
    if unit.kind == "familiar_owl":
        return True
    from srd.creatures_ostrobard import has_flyby
    if has_flyby(unit):
        return True
    from srd.creatures_dragon_mountain import has_dragon_mountain_flyby
    if has_dragon_mountain_flyby(unit):
        return True
    if block is None:
        block = _block_for(unit)
    traits = getattr(block, "traits", ()) or ()
    return "flyby" in traits


def has_nimble_escape(unit: Unit, block: Any = None) -> bool:
    """Monsters -> Goblins -> Goblin Warrior (p. 287, rules/SRD_CC_v5.2.pdf).

    Bonus Action: take the Disengage or Hide action.
    """
    if unit.kind in _GOBLIN_KINDS:
        return True
    if block is None:
        block = _block_for(unit)
    if block is None:
        return False
    bid = str(getattr(block, "id", "") or "").lower()
    if bid in _GOBLIN_KINDS or bid.startswith("goblin"):
        return True
    traits = getattr(block, "traits", ()) or ()
    return "nimble_escape" in traits


def has_cunning_action(unit: Unit, block: Any = None) -> bool:
    """Monsters -> Assassin (p. 256) / Spy (p. 324) / Rogue Cunning Action (p. 62)."""
    if "cunning_action" in (unit.granted_abilities or ()):
        return True
    if block is None:
        block = _block_for(unit)
    if block is None:
        return False
    bid = str(getattr(block, "id", "") or "").lower()
    if bid in _CUNNING_BLOCK_IDS:
        return True
    traits = getattr(block, "traits", ()) or ()
    return "cunning_action" in traits


def goblin_stealth_extra_bonus(unit: Unit) -> int:
    """Ensure sandbox goblins roll their printed SRD 5.2 Stealth +6 (p. 287).

    Frozen ``srd/sheets.py`` omits ``skills=('stealth',)`` on sandbox goblin sheets;
    this adds the exact difference so Nimble Escape Hide reflects printed +6 Stealth.
    """
    if unit.stat_block or not has_nimble_escape(unit, None):
        return 0
    return max(0, 6 - check_bonus(unit, "stealth"))


def is_tactical_mind(unit: Unit, block: Any = None) -> bool:
    """Intelligence >= 8 enemies actively target Concentration and use cover/kiting.

    Low-INT beasts and mindless undead (INT <= 6) still avoid obvious hazards, Dash
    to close distance, and Dodge when blocked, but do not obsessively snipe backline
    Concentration past an adjacent frontliner.
    """
    if unit.intelligence >= 8:
        return True
    if block is None:
        block = _block_for(unit)
    if block is not None and getattr(block, "spellcasting", None) is not None:
        return True
    return False


def _has_block_spells(unit: Unit, block: Any) -> bool:
    if block is not None and getattr(block, "spellcasting", None) is not None:
        return True
    return any(
        k.startswith("block:") and int(v or 0) > 0
        for k, v in (unit.feature_uses or {}).items()
    )


def classify_archetype(unit: Unit, block: Any = None) -> Archetype:
    """Deterministically classify a combatant into one of 5 tactical archetypes."""
    if block is None:
        block = _block_for(unit)

    fly_feet = int(getattr(block, "fly_feet", 0) or 0) if block is not None else 0
    has_breath = getattr(block, "fire_breath", None) is not None if block is not None else False
    has_legendary = getattr(block, "legendary", None) is not None if block is not None else False
    if (
        fly_feet > 0
        or has_breath
        or has_legendary
        or has_flyby_trait(unit, block)
        or unit.flight_altitude_feet > 0
        or unit.movement_mode == "flight"
    ):
        return "boss_flyer"

    if (
        _has_block_spells(unit, block)
        or unit.kind in _SPELLCASTER_KINDS
        or unit.attack_kind == "ranged_spell"
    ):
        return "spellcaster"

    if unit.attack_kind in ("ranged_weapon", "ranged_spell"):
        # If stat block's primary attack is melee (e.g. skeleton/wight currently holding bow),
        # keep them as skirmisher/brute unless their primary profile is ranged.
        if block is not None and getattr(block, "attacks", ()):
            primary = block.attacks[0]
            if getattr(primary, "kind", "") == "melee":
                return "skirmisher"
        return "ranged_kiter"

    if block is not None and getattr(block, "attacks", ()):
        if getattr(block.attacks[0], "kind", "") != "melee":
            return "ranged_kiter"

    pack = bool(getattr(block, "pack_tactics", False)) if block is not None else False
    if (
        has_nimble_escape(unit, block)
        or has_cunning_action(unit, block)
        or pack
        or unit.kind in _SKIRMISHER_KINDS
        or (
            unit.size not in ("large", "huge", "gargantuan")
            and (unit.speed_feet >= 35 or (unit.dexterity >= 14 and unit.hp_max <= 45))
        )
    ):
        return "skirmisher"

    return "melee_brute"


# ---------------------------------------------------------------------------
# 1. Hazard-Aware Pathfinding
# ---------------------------------------------------------------------------


def _damage_hazard_scale(unit: Unit, damage_type: str) -> float:
    if not damage_type:
        return 1.0
    if damage_type in (unit.damage_immunities or ()):
        return 0.0
    if damage_type in (unit.damage_vulnerabilities or ()):
        return 1.5
    if damage_type in (unit.damage_resistances or ()):
        return 0.5
    return 1.0


def collect_hazard_costs(session: Any, unit: Unit) -> dict[tuple[int, int], float]:
    """Compute per-tile hazard avoidance penalties (in equivalent squares) for ``unit``.

    Covers all persistent damaging / impeding ``AreaEffect`` zones while respecting
    immunities, resistances, ally-safe auras (Spirit Guardians, Guardian of Faith,
    Conjure Animals), Web Walker / Freedom of Movement, aerial altitude over ground
    hazards, and Sunlight Sensitivity.
    """
    from game_botanical_scene_elapsed import local_source_areas
    from srd.creatures_legacy import has_sunlight_sensitivity

    block = _block_for(unit)
    airborne = unit.flight_altitude_feet >= 10 or "wind_walk" in unit.conditions
    free_move = "freedom_of_movement" in unit.conditions
    web_walker = bool(getattr(block, "web_walker", False))
    cond_imm = set(unit.condition_immunities or ())
    sun_sensitive = has_sunlight_sensitivity(block)

    costs: dict[tuple[int, int], float] = {}

    def _add(cell: tuple[int, int], penalty: float) -> None:
        if penalty <= 0.0:
            return
        if not session.grid.in_bounds(cell[0], cell[1]):
            return
        costs[cell] = costs.get(cell, 0.0) + penalty

    for owner, area in local_source_areas(session):
        aid = area.ability_id
        if airborne and aid in _GROUND_ONLY_HAZARDS:
            continue
        tiles = [(t.x, t.y) for t in area.tiles]
        hostile_source = owner.controller != unit.controller

        if aid == "wall_of_fire":
            scale = _damage_hazard_scale(unit, "fire")
            if scale > 0.0:
                for cell in tiles:
                    _add(cell, 28.0 * scale)
                for raw in area.meta.get("hot_tiles", ()):
                    if isinstance(raw, (list, tuple)) and len(raw) == 2:
                        _add((int(raw[0]), int(raw[1])), 18.0 * scale)
                    elif hasattr(raw, "x") and hasattr(raw, "y"):
                        _add((int(raw.x), int(raw.y)), 18.0 * scale)

        elif aid == "blade_barrier":
            scale = _damage_hazard_scale(unit, "slashing")
            for cell in tiles:
                _add(cell, 28.0 * scale)

        elif aid == "wall_of_thorns":
            scale = _damage_hazard_scale(unit, "piercing")
            base = 26.0 * scale if scale > 0.0 else (4.0 if not free_move else 0.0)
            for cell in tiles:
                _add(cell, base)

        elif aid == "cloudkill":
            scale = _damage_hazard_scale(unit, "poison")
            for cell in tiles:
                _add(cell, 24.0 * scale)

        elif aid == "insect_plague":
            scale = _damage_hazard_scale(unit, "piercing")
            for cell in tiles:
                _add(cell, 22.0 * scale)

        elif aid == "black_tentacles":
            scale = _damage_hazard_scale(unit, "bludgeoning")
            base = 20.0 * scale + (0.0 if ("restrained" in cond_imm or free_move) else 6.0)
            for cell in tiles:
                _add(cell, base)

        elif aid == "wall_of_ice":
            scale = _damage_hazard_scale(unit, "cold")
            if scale > 0.0:
                from srd.spells_l4_l6.wall_of_ice import frigid_air
                for cell in frigid_air(area):
                    _add(cell, 20.0 * scale)

        elif aid == "spirit_guardians":
            if hostile_source:
                dtype = str(area.meta.get("damage_type", "radiant"))
                scale = _damage_hazard_scale(unit, dtype)
                base = 20.0 * scale + (0.0 if free_move else 4.0)
                for cell in tiles:
                    _add(cell, base)

        elif aid == "guardian_of_faith":
            if hostile_source:
                scale = _damage_hazard_scale(unit, "radiant")
                for cell in tiles:
                    _add(cell, 20.0 * scale)

        elif aid == "conjure_animals":
            if hostile_source:
                scale = _damage_hazard_scale(unit, "slashing")
                for cell in tiles:
                    _add(cell, 16.0 * scale)

        elif aid == "spike_growth":
            scale = _damage_hazard_scale(unit, "piercing")
            for cell in tiles:
                _add(cell, 18.0 * scale)

        elif aid == "moonbeam":
            scale = _damage_hazard_scale(unit, "radiant")
            for cell in tiles:
                _add(cell, 18.0 * scale)

        elif aid == "flaming_sphere":
            scale = _damage_hazard_scale(unit, "fire")
            if scale > 0.0:
                ring: set[tuple[int, int]] = set()
                for cx, cy in tiles:
                    _add((cx, cy), 18.0 * scale)
                    for dx in (-1, 0, 1):
                        for dy in (-1, 0, 1):
                            if dx == 0 and dy == 0:
                                continue
                            ring.add((cx + dx, cy + dy))
                for cell in ring - set(tiles):
                    _add(cell, 14.0 * scale)

        elif aid == "stinking_cloud":
            if "poison" not in (unit.damage_immunities or ()) and "poisoned" not in cond_imm:
                for cell in tiles:
                    _add(cell, 14.0)

        elif aid == "web":
            burning = set(getattr(area, "burning_tiles", {}) or {})
            fire_scale = _damage_hazard_scale(unit, "fire")
            restrain_pen = 0.0 if (web_walker or free_move or "restrained" in cond_imm) else 14.0
            for cell in tiles:
                pen = restrain_pen
                if f"{cell[0]},{cell[1]}" in burning:
                    pen += 16.0 * fire_scale
                _add(cell, pen)

        elif aid == "sleet_storm":
            pen = 6.0 if ("prone" in cond_imm or free_move) else 12.0
            for cell in tiles:
                _add(cell, pen)

        elif aid == "entangle":
            if "restrained" not in cond_imm and not free_move:
                for cell in tiles:
                    _add(cell, 10.0)

        elif aid == "grease":
            if "prone" not in cond_imm and not free_move:
                for cell in tiles:
                    _add(cell, 10.0)

        elif aid in ("daylight", "sunbeam") and sun_sensitive:
            for cell in tiles:
                _add(cell, 12.0)

    return costs


def footprint_hazard_at(
    anchor: tuple[int, int],
    fw: int,
    fh: int,
    hazards: dict[tuple[int, int], float],
) -> float:
    """Total hazard penalty for a ``fw x fh`` unit anchored at ``anchor``."""
    if not hazards:
        return 0.0
    if fw <= 1 and fh <= 1:
        return hazards.get(anchor, 0.0)
    ax, ay = anchor
    total = 0.0
    for ox in range(fw):
        for oy in range(fh):
            total += hazards.get((ax + ox, ay + oy), 0.0)
    return total


def path_hazard_sum(
    path: list[tuple[int, int]],
    fw: int,
    fh: int,
    hazards: dict[tuple[int, int], float],
) -> float:
    """Total hazard exposure incurred by walking ``path[1:]``."""
    if not hazards or len(path) < 2:
        return 0.0
    return sum(footprint_hazard_at(step, fw, fh, hazards) for step in path[1:])


def _footprint_walkable(
    grid: Grid,
    anchor: tuple[int, int],
    fw: int,
    fh: int,
    blocked: set[tuple[int, int]],
) -> bool:
    ax, ay = anchor
    if ax < 0 or ay < 0 or ax + fw > grid.width or ay + fh > grid.height:
        return False
    if fw <= 1 and fh <= 1:
        return grid.is_walkable(ax, ay, blocked)
    return all(
        grid.is_walkable(ax + ox, ay + oy, blocked)
        for ox in range(fw)
        for oy in range(fh)
    )


def _footprint_standable(
    anchor: tuple[int, int],
    fw: int,
    fh: int,
    no_stand: set[tuple[int, int]],
) -> bool:
    if not no_stand:
        return True
    if fw <= 1 and fh <= 1:
        return anchor not in no_stand
    ax, ay = anchor
    return all(
        (ax + ox, ay + oy) not in no_stand
        for ox in range(fw)
        for oy in range(fh)
    )


def hazard_aware_reachable(
    grid: Grid,
    start: tuple[int, int],
    max_cost: float,
    blocked: set[tuple[int, int]] | None = None,
    *,
    no_stand: set[tuple[int, int]] | None = None,
    difficult: set[tuple[int, int]] | None = None,
    hazards: dict[tuple[int, int], float] | None = None,
    footprint: tuple[int, int] = (1, 1),
    extra_step_cost_fn: Any = None,
) -> dict[tuple[int, int], tuple[PathResult, float]]:
    """Pareto-bounded Dijkstra returning ``tile -> (PathResult, hazard_sum)``.

    Guarantees ``PathResult.cost <= max_cost`` is the exact true movement cost.
    When both a hazard-free route and a shorter hazardous route fit within
    ``max_cost``, the hazard-free route strictly wins.
    """
    if not grid.in_bounds(start[0], start[1]) or max_cost < 0:
        return {}
    fw, fh = max(1, int(footprint[0])), max(1, int(footprint[1]))
    own_cells = {(start[0] + ox, start[1] + oy) for ox in range(fw) for oy in range(fh)}
    blocked_set = set(blocked or ()) - own_cells
    skip_stand = set(no_stand or ()) - own_cells
    hard_set = set(difficult or ())
    haz_map = hazards or {}

    # Fast path: when no hazards, 1x1 footprint, and no custom step surcharge,
    # reuse the engine's lazy Dijkstra directly (exact same costs & straight paths).
    if not haz_map and fw == 1 and fh == 1 and extra_step_cost_fn is None:
        raw = dijkstra_reachable(
            grid,
            start,
            max_cost,
            blocked_set,
            no_stand=skip_stand,
            difficult=hard_set,
        )
        return {tile: (res, 0.0) for tile, res in raw.items()}

    heights = _height_map(grid)
    swimming = grid.swimming_tiles
    swim_penalty = bool(swimming) and not grid.swim_speed
    surcharge = grid.movement_surcharge
    climb_speed = grid.climb_speed

    # Parent-linked node store avoids O(path_len) list copies during Dijkstra relaxation:
    # nodes[idx] = (parent_idx, tile, facing_from_parent)
    nodes: list[tuple[int, tuple[int, int], str]] = [(-1, start, "")]
    # Non-dominated Pareto frontier per tile: list of (real_cost, hazard_sum, node_idx)
    frontier: dict[tuple[int, int], list[tuple[float, float, int]]] = {
        start: [(0.0, 0.0, 0)]
    }
    # Heap key: (weighted_score, hazard_sum, real_cost, x, y, node_idx)
    heap: list[tuple[float, float, float, int, int, int]] = [
        (0.0, 0.0, 0.0, start[0], start[1], 0)
    ]

    while heap:
        _weight, hz, rc, x, y, node_idx = heapq.heappop(heap)
        cur_labels = frontier.get((x, y), ())
        if not any(n_id == node_idx for _r0, _h0, n_id in cur_labels):
            continue
        if rc >= max_cost - _EPS:
            continue

        origin = (x, y)
        for nx, ny, base_cost, facing in grid.neighbors(x, y, blocked_set):
            dest = (nx, ny)
            if fw > 1 or fh > 1:
                if not _footprint_walkable(grid, dest, fw, fh, blocked_set):
                    continue
            hop = _edge_hop_cost(
                origin, dest, base_cost, hard_set, swimming, swim_penalty, surcharge, heights, climb_speed
            )
            if extra_step_cost_fn is not None:
                hop += float(extra_step_cost_fn(origin, dest))
            next_rc = rc + hop
            if next_rc > max_cost + _EPS:
                continue
            step_hz = footprint_hazard_at(dest, fw, fh, haz_map)
            next_hz = hz + step_hz

            existing = frontier.get(dest)
            if existing is not None:
                if any(r0 <= next_rc + _EPS and h0 <= next_hz + _EPS for r0, h0, _n in existing):
                    continue
                existing = [
                    item
                    for item in existing
                    if not (next_rc <= item[0] + _EPS and next_hz <= item[1] + _EPS)
                ]
            else:
                existing = []

            new_idx = len(nodes)
            nodes.append((node_idx, dest, facing))
            existing.append((next_rc, next_hz, new_idx))
            if len(existing) > 4:
                existing.sort(key=lambda item: (item[1], item[0]))
                existing = existing[:4]
            frontier[dest] = existing
            heapq.heappush(
                heap,
                (next_rc + next_hz, next_hz, next_rc, nx, ny, new_idx),
            )

    def _reconstruct(idx: int) -> tuple[list[tuple[int, int]], list[str]]:
        rev_path: list[tuple[int, int]] = []
        rev_facings: list[str] = []
        cur_i = idx
        while cur_i >= 0:
            parent_i, pt, fac = nodes[cur_i]
            rev_path.append(pt)
            if parent_i >= 0:
                rev_facings.append(fac)
            cur_i = parent_i
        rev_path.reverse()
        rev_facings.reverse()
        return rev_path, rev_facings

    results: dict[tuple[int, int], tuple[PathResult, float]] = {}
    for tile, labels in frontier.items():
        if tile != start and not _footprint_standable(tile, fw, fh, skip_stand):
            continue
        best_rc, best_hz, best_idx = min(labels, key=lambda item: (item[1], item[0]))
        best_path, best_facings = _reconstruct(best_idx)
        results[tile] = (PathResult(cost=best_rc, path=best_path, facings=best_facings), best_hz)
    return results


def hazard_aware_path_toward(
    grid: Grid,
    start: tuple[int, int],
    goals: set[tuple[int, int]],
    blocked: set[tuple[int, int]],
    budget: float,
    *,
    difficult: set[tuple[int, int]] | None = None,
    no_stand: set[tuple[int, int]] | None = None,
    hazards: dict[tuple[int, int], float] | None = None,
    footprint: tuple[int, int] = (1, 1),
    extra_step_cost_fn: Any = None,
    reached: dict[tuple[int, int], tuple[PathResult, float]] | None = None,
) -> tuple[PathResult, float] | None:
    """Route toward ``goals`` around hazards, stopping on a standable tile within ``budget``."""
    if not goals or budget <= _EPS:
        return None
    fw, fh = max(1, int(footprint[0])), max(1, int(footprint[1]))
    if reached is None:
        reached = hazard_aware_reachable(
            grid,
            start,
            budget,
            blocked,
            no_stand=no_stand,
            difficult=difficult,
            hazards=hazards,
            footprint=(fw, fh),
            extra_step_cost_fn=extra_step_cost_fn,
        )
    reachable_goals = [
        (tile, res, hz)
        for tile, (res, hz) in reached.items()
        if tile in goals and tile != start
    ]
    if reachable_goals:
        _tile, best_res, best_hz = min(
            reachable_goals,
            key=lambda item: (round(item[2], 4), round(item[1].cost, 4), item[0]),
        )
        return best_res, best_hz

    # Unbounded weighted Dijkstra to plan multi-turn detour around hazards
    own_cells = {(start[0] + ox, start[1] + oy) for ox in range(fw) for oy in range(fh)}
    blocked_set = set(blocked or ()) - own_cells
    hard_set = set(difficult or ())
    haz_map = hazards or {}
    heights = _height_map(grid)
    swimming = grid.swimming_tiles
    swim_penalty = bool(swimming) and not grid.swim_speed
    surcharge = grid.movement_surcharge
    climb_speed = grid.climb_speed

    best_weight: dict[tuple[int, int], float] = {start: 0.0}
    came_from: dict[tuple[int, int], tuple[int, int] | None] = {start: None}
    heap: list[tuple[float, int, int]] = [(0.0, start[0], start[1])]
    found_goal: tuple[int, int] | None = None

    while heap:
        w, x, y = heapq.heappop(heap)
        if w > best_weight[(x, y)] + _EPS:
            continue
        if (x, y) in goals and (x, y) != start:
            found_goal = (x, y)
            break
        origin = (x, y)
        for nx, ny, base_cost, _facing in grid.neighbors(x, y, blocked_set):
            dest = (nx, ny)
            if fw > 1 or fh > 1:
                if not _footprint_walkable(grid, dest, fw, fh, blocked_set):
                    continue
            hop = _edge_hop_cost(
                origin, dest, base_cost, hard_set, swimming, swim_penalty, surcharge, heights, climb_speed
            )
            if extra_step_cost_fn is not None:
                hop += float(extra_step_cost_fn(origin, dest))
            step_w = hop + footprint_hazard_at(dest, fw, fh, haz_map)
            next_w = w + step_w
            prev = best_weight.get(dest)
            if prev is None or next_w < prev - _EPS:
                best_weight[dest] = next_w
                came_from[dest] = origin
                heapq.heappush(heap, (next_w, nx, ny))

    if found_goal is None:
        return None

    full_path: list[tuple[int, int]] = []
    cur: tuple[int, int] | None = found_goal
    while cur is not None:
        full_path.append(cur)
        cur = came_from.get(cur)
    full_path.reverse()
    if len(full_path) < 2:
        return None

    for tile in reversed(full_path):
        if tile == start:
            return None
        entry = reached.get(tile)
        if entry is not None:
            return entry
    return None


def _build_session_reachable(
    session: Any,
    hunter: Unit,
    budget: float,
    *,
    blocked: set[tuple[int, int]],
    no_stand: set[tuple[int, int]],
    difficult: set[tuple[int, int]],
    hazards: dict[tuple[int, int], float],
) -> dict[tuple[int, int], tuple[PathResult, float]]:
    """Compute reachable tiles for ``hunter``, respecting measured botanical geometry."""
    fw = max(1, int(getattr(hunter, "footprint_w", 1) or 1))
    fh = max(1, int(getattr(hunter, "footprint_h", 1) or 1))
    if getattr(session, "botanical_context", None) is not None:
        raw = session._botanical_paths(hunter, budget)
        return {
            tile: (res, path_hazard_sum(res.path, fw, fh, hazards))
            for tile, res in raw.items()
        }
    from game_movement import movement_grid_for_unit

    move_grid = movement_grid_for_unit(session, hunter)
    start = (hunter.position.x, hunter.position.y)
    has_surcharge_area = any(
        area.ability_id in ("gust_of_wind", "wall_of_thorns")
        for u in session.units.values()
        for area in u.area_effects
    )
    extra_fn = None
    if has_surcharge_area:
        def _extra_step(a: tuple[int, int], b: tuple[int, int]) -> float:
            extra = 0.0
            if hasattr(session, "_wave_b_gust_extra_cost"):
                extra += float(session._wave_b_gust_extra_cost(a, b))
            if hasattr(session, "_c5_l4_l6_thorns_extra_cost"):
                extra += float(session._c5_l4_l6_thorns_extra_cost(hunter, a, b))
            return extra
        extra_fn = _extra_step

    return hazard_aware_reachable(
        move_grid,
        start,
        budget,
        blocked,
        no_stand=no_stand,
        difficult=difficult,
        hazards=hazards,
        footprint=(fw, fh),
        extra_step_cost_fn=extra_fn,
    )


# ---------------------------------------------------------------------------
# 2. Probe Helpers (Pure Read-Only Geometry & Threat Evaluation)
# ---------------------------------------------------------------------------


def _probe_unit_at(unit: Unit, tile: tuple[int, int]) -> Unit:
    return unit.model_copy(
        update={"position": Vec3(x=tile[0], y=tile[1], z=unit.position.z)}
    )


def _roster_with_probe(units: list[Unit], probe: Unit) -> list[Unit]:
    return [probe if u.id == probe.id else u for u in units]


def _can_attack_from_tile(
    session: Any,
    hunter: Unit,
    tile: tuple[int, int],
    prey: Unit,
    all_units: list[Unit],
    occupied_except_hunter: set[tuple[int, int]],
) -> bool:
    if (hunter.position.x, hunter.position.y) == tile:
        return can_attack_target(
            session.grid,
            hunter,
            prey,
            occupied_except_hunter,
            all_units,
            botanical_context=getattr(session, "botanical_context", None),
        )
    probe = _probe_unit_at(hunter, tile)
    probe_units = _roster_with_probe(all_units, probe)
    return can_attack_target(
        session.grid,
        probe,
        prey,
        occupied_except_hunter,
        probe_units,
        botanical_context=getattr(session, "botanical_context", None),
    )


def _min_footprint_distance(a: Unit, b: Unit) -> int:
    return min(
        chebyshev_distance(ca, cb)
        for ca in a.occupied_cells()
        for cb in b.occupied_cells()
    )


def _melee_threats_at(
    unit: Unit,
    tile: tuple[int, int],
    heroes: list[Unit],
    all_units: list[Unit],
    *,
    botanical_context: Any = None,
) -> list[Unit]:
    """Living melee heroes within reach of ``unit`` at ``tile`` who can see it."""
    probe = _probe_unit_at(unit, tile) if (unit.position.x, unit.position.y) != tile else unit
    probe_units = _roster_with_probe(all_units, probe) if probe is not unit else all_units
    threats: list[Unit] = []
    for hero in heroes:
        if hero.hp <= 0 or hero.dead or hero.surrendered or hero.bystander:
            continue
        if set(hero.conditions) & {"incapacitated", "paralyzed", "stunned", "unconscious", "magic_jar_soul"}:
            continue
        if charmed_by(hero, probe):
            continue
        reach_steps = max(1, (hero.range_feet or 5) // 5) if not is_ranged(hero) else 1
        if _min_footprint_distance(probe, hero) <= reach_steps:
            if observer_can_see(hero, probe, probe_units, botanical_context=botanical_context):
                threats.append(hero)
    return threats


def _oa_threats_at(
    unit: Unit,
    tile: tuple[int, int],
    heroes: list[Unit],
    all_units: list[Unit],
    *,
    botanical_context: Any = None,
) -> list[Unit]:
    """Subset of melee threats that can currently spend a Reaction to Opportunity Attack."""
    if "disengage" in unit.conditions or has_flyby_trait(unit):
        return []
    threats = _melee_threats_at(unit, tile, heroes, all_units, botanical_context=botanical_context)
    return [h for h in threats if can_make_opportunity(h)]


def _cover_value_at(
    unit: Unit,
    tile: tuple[int, int],
    heroes: list[Unit],
    all_units: list[Unit],
    *,
    botanical_context: Any = None,
    reward_total: bool = False,
) -> float:
    """Evaluate SRD 5.2 Cover quality at ``tile`` against living heroes."""
    if not heroes:
        return 0.0
    probe = _probe_unit_at(unit, tile) if (unit.position.x, unit.position.y) != tile else unit
    probe_units = _roster_with_probe(all_units, probe) if probe is not unit else all_units
    scores = {
        "none": 0.0,
        "half": 3.5,
        "three_quarters": 6.5,
        "total": 8.0 if reward_total else 1.0,
    }
    total = 0.0
    for hero in heroes:
        if hero.hp <= 0 or hero.dead:
            continue
        deg = cover_between(hero, probe, probe_units, botanical_context=botanical_context)
        weight = 1.3 if is_ranged(hero) else 0.7
        total += scores.get(deg, 0.0) * weight
    return total / max(1, len(heroes))


def can_hide_at_tile(
    unit: Unit,
    tile: tuple[int, int],
    all_units: list[Unit],
    *,
    botanical_context: Any = None,
) -> bool:
    """True when ``unit`` could legally attempt SRD 5.2 Hide if positioned at ``tile``."""
    probe = _probe_unit_at(unit, tile) if (unit.position.x, unit.position.y) != tile else unit
    probe_units = _roster_with_probe(all_units, probe) if probe is not unit else all_units
    # Strip existing hidden/invisible from probe so we evaluate actual LOS cover at dest
    if "hidden" in probe.conditions or "invisible" in probe.conditions:
        probe = probe.model_copy(
            update={
                "conditions": [
                    c for c in probe.conditions if c not in ("hidden", "invisible")
                ]
            }
        )
        probe_units = _roster_with_probe(all_units, probe)
    ok, _reason = can_attempt_hide(probe, probe_units, botanical_context=botanical_context)
    return ok


def can_ai_dodge(unit: Unit) -> bool:
    """SRD 5.2 Dodge [Action] legality check (Rules Glossary, rules/SRD_CC_v5.2.pdf)."""
    if unit.controller == "scenery" or unit.hp <= 0 or unit.dead:
        return False
    if not (unit.action_available or unit.extra_action):
        return False
    if "dodge" in unit.conditions:
        return False
    if set(unit.conditions) & {"incapacitated", "paralyzed", "unconscious", "restrained", "grappled", "downed"}:
        return False
    if unit.speed_feet <= 0:
        return False
    return True


# ---------------------------------------------------------------------------
# 3. Smart Target Scoring (Concentration Breaker, Wounded, Hit Chance, Balance)
# ---------------------------------------------------------------------------


def _average_attack_damage(unit: Unit) -> float:
    dice_count = max(0, int(getattr(unit, "damage_dice", 0) or 0))
    die = max(0, int(getattr(unit, "damage_die", 0) or 0))
    mod = int(getattr(unit, "damage_bonus", 0) or 0)
    if dice_count <= 0 or die <= 0:
        return max(1.0, float(1 + mod))
    return max(1.0, dice_count * (die + 1) / 2.0 + mod)


def _visible_hostile_targets(
    session: Any,
    hunter: Unit,
    heroes: list[Unit],
) -> list[Unit]:
    """Living non-charmed heroes visible to ``hunter`` (SRD 5.2 Hide / Invisible)."""
    all_units = list(session.units.values())
    bctx = getattr(session, "botanical_context", None)
    eligible = [
        h
        for h in heroes
        if h.hp > 0
        and not h.dead
        and not h.surrendered
        and not h.bystander
        and not charmed_by(hunter, h)
    ]
    visible = [
        h for h in eligible if observer_can_see(hunter, h, all_units, botanical_context=bctx)
    ]
    # Prefer active armed foes over catatonic Magic Jar shells (SRD 5.2 p. 146) when any are visible.
    active_visible = [h for h in visible if "magic_jar_soul" not in h.conditions]
    return active_visible or visible


def score_target(
    session: Any,
    hunter: Unit,
    hero: Unit,
    *,
    archetype: Archetype,
    block: Any,
    all_units: list[Unit],
    occupied_except_hunter: set[tuple[int, int]],
    reachable_tiles: dict[tuple[int, int], tuple[PathResult, float]] | None = None,
    target_pressure: dict[str, int] | None = None,
    blocked: set[tuple[int, int]] | None = None,
    no_stand: set[tuple[int, int]] | None = None,
) -> float:
    """Score a visible living hero as a tactical target for ``hunter``."""
    bctx = getattr(session, "botanical_context", None)
    tactical = is_tactical_mind(hunter, block)
    ranged = is_ranged(hunter)
    dist = _min_footprint_distance(hunter, hero)

    score = 0.0

    # 1. Attackability & reachability
    can_now = can_attack_target(
        session.grid, hunter, hero, occupied_except_hunter, all_units, botanical_context=bctx
    )
    if can_now:
        score += 28.0
        if ranged and has_ranged_disadvantage(hunter, all_units, botanical_context=bctx):
            score -= 6.0
    else:
        # Check whether hero is reachable within current movement (early exit on cheapest valid tile)
        best_move_cost: float | None = None
        if reachable_tiles:
            if ranged:
                range_sq = max(1, (hunter.range_feet or 30) // 5)
                hx, hy = hero.position.x, hero.position.y
                ranged_cands = [
                    (res.cost, tile)
                    for tile, (res, hz) in reachable_tiles.items()
                    if hz <= 12.0 and chebyshev_distance(tile, (hx, hy)) <= range_sq
                ]
                ranged_cands.sort()
                for cost, tile in ranged_cands[:16]:
                    if _can_attack_from_tile(session, hunter, tile, hero, all_units, occupied_except_hunter):
                        best_move_cost = cost
                        break
            else:
                reach_steps = max(MELEE_RANGE_STEPS, (hunter.range_feet or 5) // 5)
                fw = max(1, int(getattr(hunter, "footprint_w", 1) or 1))
                fh = max(1, int(getattr(hunter, "footprint_h", 1) or 1))
                hero_cells = set(hero.occupied_cells())
                melee_cands = []
                for tile, (res, hz) in reachable_tiles.items():
                    if hz > 14.0:
                        continue
                    cells = {(tile[0] + ox, tile[1] + oy) for ox in range(fw) for oy in range(fh)}
                    if min(chebyshev_distance(a, b) for a in cells for b in hero_cells) <= reach_steps:
                        melee_cands.append((res.cost, tile))
                melee_cands.sort()
                for cost, tile in melee_cands[:8]:
                    if _can_attack_from_tile(session, hunter, tile, hero, all_units, occupied_except_hunter):
                        best_move_cost = cost
                        break
        if best_move_cost is not None:
            score += 20.0 - 1.2 * best_move_cost
        else:
            if not ranged and blocked is not None and no_stand is not None:
                if not _attack_goal_tiles_for_melee(session, hunter, hero, blocked, no_stand):
                    # Boxed-in / walled-off target with zero open adjacent melee squares:
                    # prioritize accessible frontline targets instead of stalling.
                    score -= 65.0
            score += max(-8.0, 8.0 - 1.6 * dist)

    # 2. Expected damage & hit chance (AC, Advantage, Disadvantage, Dodge, Immunity)
    dmg_type = (hunter.damage_type or "slashing").lower()
    avg_raw = _average_attack_damage(hunter)
    adj_dmg = float(damage_after_traits(hero, int(round(avg_raw)), dmg_type))
    if damage_after_traits(hero, 100, dmg_type) == 0:
        score -= 40.0
    else:
        preview = attack_roll_preview(
            hunter, hero, all_units, botanical_context=bctx
        )
        hit_prob = max(0.05, preview.hit_chance / 100.0)
        score += min(18.0, hit_prob * adj_dmg * 1.1)
        if "dodge" in hero.conditions:
            score -= 4.0
        if not ranged and "paralyzed" in hero.conditions:
            score += 12.0  # Auto-crit within 5 ft (SRD p. 185)
    if "magic_jar_soul" in hero.conditions:
        # Catatonic Magic Jar shell (SRD 5.2 p. 146) poses no active threat while armed heroes fight.
        score -= 30.0

    # 3. Concentration-breaker scoring (SRD 5.2 Concentration)
    conc = getattr(hero, "concentrating_ability", None)
    if conc:
        conc_bonus = 18.0 if tactical else 4.0
        if conc in _HIGH_PRIORITY_CONCENTRATION:
            conc_bonus += 8.0 if tactical else 2.0
        if archetype in ("ranged_kiter", "spellcaster", "boss_flyer"):
            conc_bonus += 5.0
        score += conc_bonus

    # 4. Wounded / finish-off scoring (calibrated so L1 packs don't unfairly instagib)
    hp_max = max(1, hero.hp_max)
    hp_ratio = hero.hp / hp_max
    low_cr_pack = hunter.hp_max <= 15 and archetype not in ("boss_flyer",)
    if adj_dmg >= hero.hp and hero.hp > 0:
        score += 9.0 if low_cr_pack else 15.0
    elif hp_ratio <= 0.5:
        score += (6.0 if low_cr_pack else 10.0) * (1.0 - hp_ratio)

    # 5. Engagement stickiness & OA risk for melee leaving an engaged hero
    if not ranged and not has_flyby_trait(hunter, block):
        adjacent_oa = _oa_threats_at(
            hunter, (hunter.position.x, hunter.position.y), [h for h in all_units if h.controller == "player"], all_units, botanical_context=bctx
        )
        if adjacent_oa and hero not in adjacent_oa:
            # Leaving adjacent threat(s) provokes OA unless Bonus Disengage exists
            if not (has_nimble_escape(hunter, block) or has_cunning_action(hunter, block)):
                score -= 10.0 * len(adjacent_oa)
            else:
                score -= 3.0 * len(adjacent_oa)

    # 6. Pack Tactics & gentle anti-dogpile spread for L1 balance
    has_pack = bool(getattr(block, "pack_tactics", False)) if block is not None else False
    allies_adjacent = sum(
        1
        for u in all_units
        if u.id != hunter.id
        and u.controller == hunter.controller
        and u.hp > 0
        and not u.dead
        and not u.surrendered
        and not u.bystander
        and _min_footprint_distance(u, hero) <= 1
    )
    if has_pack and allies_adjacent > 0:
        score += 10.0
    elif low_cr_pack and not conc:
        prior = (target_pressure or {}).get(hero.id, 0) + allies_adjacent
        if prior >= 2:
            score -= 6.5 * (prior - 1)

    # 7. Archetype-specific proximity tuning
    if archetype == "melee_brute":
        score -= 1.0 * dist
    elif archetype in ("ranged_kiter", "spellcaster"):
        deg = cover_between(hunter, hero, all_units, botanical_context=bctx)
        if deg == "three_quarters":
            score -= 5.0
        elif deg == "half":
            score -= 2.0

    return score


def choose_tactical_target(
    session: Any,
    hunter: Unit,
    heroes: list[Unit],
    *,
    archetype: Archetype | None = None,
    block: Any = None,
    reachable_tiles: dict[tuple[int, int], tuple[PathResult, float]] | None = None,
    target_pressure: dict[str, int] | None = None,
) -> Unit | None:
    """Pick the highest-scoring visible living hero deterministically."""
    if block is None:
        block = _block_for(hunter)
    if archetype is None:
        archetype = classify_archetype(hunter, block)

    visible = _visible_hostile_targets(session, hunter, heroes)
    if not visible:
        return None
    if len(visible) == 1:
        return visible[0]

    all_units = list(session.units.values())
    occupied = session._occupied(except_unit_id=hunter.id)
    blocked, no_stand, _difficult = session._move_layers(hunter)

    def _rank(hero: Unit) -> tuple[float, int, str]:
        sc = score_target(
            session,
            hunter,
            hero,
            archetype=archetype,
            block=block,
            all_units=all_units,
            occupied_except_hunter=occupied,
            reachable_tiles=reachable_tiles,
            target_pressure=target_pressure,
            blocked=blocked,
            no_stand=no_stand,
        )
        return (-round(sc, 4), _min_footprint_distance(hunter, hero), hero.id)

    return min(visible, key=_rank)


# ---------------------------------------------------------------------------
# 4. Friendly-Fire-Aware AoE Spell & Breath Cone Placement
# ---------------------------------------------------------------------------


def _score_aoe_occupants(
    caster: Unit,
    affected: list[Unit],
    *,
    damage_or_effect: str,
    allow_ally_hit_count: int = 0,
) -> tuple[float, int, int] | None:
    """Score an AoE's affected creatures; returns ``(score, hero_hits, harmed_allies)`` or None."""
    hero_hits = 0
    harmed_allies = 0
    score = 0.0
    is_condition = damage_or_effect in ("restrained", "prone", "blinded")

    for unit in affected:
        if unit.controller == "scenery" or unit.hp <= 0 or unit.dead or unit.surrendered:
            continue
        if charmed_by(caster, unit):
            return None

        if is_condition:
            if damage_or_effect in (unit.condition_immunities or ()):
                eff = 0.0
            elif damage_or_effect in unit.conditions:
                eff = 0.15
            else:
                eff = 1.0
        else:
            eff = damage_after_traits(unit, 100, damage_or_effect) / 100.0

        if unit.id == caster.id:
            if eff > 0.0:
                return None  # Never blast self unless immune
            continue

        if unit.controller == caster.controller:
            if eff > 0.0:
                harmed_allies += 1
                score -= 26.0 * eff
        else:
            if eff <= 0.0:
                continue
            hero_hits += 1
            val = 14.0 * eff
            if getattr(unit, "concentrating_ability", None):
                val += 7.0 * eff
            if unit.hp <= max(1, unit.hp_max) * 0.5:
                val += 4.0 * eff
            score += val

    if hero_hits <= 0:
        return None
    if harmed_allies > allow_ally_hit_count and harmed_allies >= hero_hits:
        return None
    return score, hero_hits, harmed_allies


def choose_best_aoe_aim(
    session: Any,
    caster: Unit,
    ability: Any,
    *,
    damage_or_effect: str,
    heroes: list[Unit],
) -> tuple[Vec2, float, int, int] | None:
    """Find the best friendly-fire-aware aim tile for an AoE spell.

    Returns ``(aim_vec2, score, hero_hits, harmed_allies)`` or ``None`` if no good aim.
    """
    visible_heroes = _visible_hostile_targets(session, caster, heroes)
    if not visible_heroes:
        return None

    try:
        raw_aims = session._area_aim_tiles(caster, ability)
    except Exception:
        return None
    if not raw_aims:
        return None

    aim_set = {(v.x, v.y) for v in raw_aims}
    origin = (caster.position.x, caster.position.y)

    # Focused candidate set: tiles near heroes, midpoints between hero pairs, and
    # directional tiles for cones/lines — fast and 100% deterministic.
    candidate_coords: set[tuple[int, int]] = set()
    if ability.id in ("cone_of_cold", "lightning_bolt", "burning_hands"):
        for h in visible_heroes:
            hx, hy = h.position.x, h.position.y
            if (hx, hy) in aim_set:
                candidate_coords.add((hx, hy))
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    pt = (hx + dx, hy + dy)
                    if pt in aim_set:
                        candidate_coords.add(pt)
        for dx, dy in _COMPASS_8:
            pt = (origin[0] + dx, origin[1] + dy)
            if pt in aim_set:
                candidate_coords.add(pt)
    elif ability.id == "thunderwave":
        candidate_coords = set(aim_set)
    else:
        # Spheres / cubes / cylinders: test tiles within radius 3 of each hero + midpoints
        for h in visible_heroes:
            hx, hy = h.position.x, h.position.y
            for dx in range(-3, 4):
                for dy in range(-3, 4):
                    pt = (hx + dx, hy + dy)
                    if pt in aim_set:
                        candidate_coords.add(pt)
        for i, h1 in enumerate(visible_heroes):
            for h2 in visible_heroes[i + 1 :]:
                mx = (h1.position.x + h2.position.x) // 2
                my = (h1.position.y + h2.position.y) // 2
                for dx in (-1, 0, 1):
                    for dy in (-1, 0, 1):
                        pt = (mx + dx, my + dy)
                        if pt in aim_set:
                            candidate_coords.add(pt)

    if not candidate_coords:
        return None

    best: tuple[float, int, int, tuple[int, int]] | None = None
    clean_line: tuple[float, int, int, tuple[int, int]] | None = None
    for coord in sorted(candidate_coords):
        aim = Vec2(x=coord[0], y=coord[1])
        try:
            if ability.id == "cone_of_cold":
                cells = set(cone_cells(origin, coord, 12, session.grid))
                occ = [
                    u for u in session.units.values()
                    if u.id != caster.id and not u.dead and u.hp > 0
                    and u.controller != "scenery" and cells & set(u.occupied_cells())
                ]
            elif ability.id == "lightning_bolt":
                cells = set(line_cells(origin, coord, 20, session.grid))
                occ = [
                    u for u in session.units.values()
                    if u.id != caster.id and not u.dead and u.hp > 0
                    and u.controller != "scenery" and cells & set(u.occupied_cells())
                ]
            else:
                occ = session._area_occupants(caster, ability, aim)
        except Exception:
            continue

        scored = _score_aoe_occupants(caster, occ, damage_or_effect=damage_or_effect)
        if scored is None:
            continue
        sc, h_hits, a_hits = scored
        # Require clean efficiency: either 2+ heroes with positive net score,
        # or 1 hero with 0 harmed allies for smaller / control spells (or solo target).
        if h_hits == 1 and a_hits > 0:
            continue
        if ability.id == "lightning_bolt" and a_hits == 0 and (
            clean_line is None or (sc, h_hits) > (clean_line[0], clean_line[1])
        ):
            clean_line = (sc, h_hits, a_hits, coord)
        if ability.id in ("fireball", "cone_of_cold", "lightning_bolt") and h_hits < 2 and len(visible_heroes) >= 2:
            # Still allow single-target blast if target is concentrating or bloodied and 0 allies hit
            solo_target = next((u for u in occ if u.controller == "player" and u.hp > 0), None)
            if a_hits > 0 or solo_target is None or (
                not getattr(solo_target, "concentrating_ability", None)
                and solo_target.hp > solo_target.hp_max * 0.55
            ):
                continue
        if sc <= 0.0:
            continue
        # Rank: prefer higher score, then fewer harmed allies, then more hero hits, then coord
        key = (round(sc, 4), -a_hits, h_hits, (-coord[0], -coord[1]))
        if best is None or key > (round(best[0], 4), -best[2], best[1], (-best[3][0], -best[3][1])):
            best = (sc, h_hits, a_hits, coord)

    if best is None:
        return None
    if best[2] > 0 and clean_line is not None:
        # A line can always be turned: never burn an ally (the Archmage's own Shield
        # Guardian) while another line hits only heroes.
        best = clean_line
    return Vec2(x=best[3][0], y=best[3][1]), best[0], best[1], best[2]


def choose_best_breath_cone(
    session: Any,
    dragon: Unit,
    cone_feet: int,
    heroes: list[Unit],
    *,
    damage_type: str = "fire",
) -> tuple[tuple[int, int], list[Unit], list[Unit]] | None:
    """Select the highest-value friendly-fire-aware directional cone for Fire Breath.

    SRD 5.2 Red Dragon / Chimera Fire Breath Cone (pp. 270, 315–316, rules/SRD_CC_v5.2.pdf).
    Returns ``(aim_point, hit_heroes, hit_allies)`` or ``None`` if no profitable cone exists.
    """
    visible_heroes = _visible_hostile_targets(session, dragon, heroes)
    if not visible_heroes:
        return None

    cone_steps = max(2, int(cone_feet) // 5)
    # Use footprint center as cone origin (any footprint cell is valid; center is clean & symmetric)
    own_cells = list(dragon.occupied_cells())
    cx = sum(c[0] for c in own_cells) // len(own_cells)
    cy = sum(c[1] for c in own_cells) // len(own_cells)
    origin = (cx, cy)

    directions: set[tuple[int, int]] = set()
    for dx, dy in _COMPASS_8:
        tx, ty = origin[0] + dx * 3, origin[1] + dy * 3
        directions.add((tx, ty))
    for h in visible_heroes:
        directions.add((h.position.x, h.position.y))
    for i, h1 in enumerate(visible_heroes):
        for h2 in visible_heroes[i + 1 :]:
            directions.add(((h1.position.x + h2.position.x) // 2, (h1.position.y + h2.position.y) // 2))

    best_score = 0.0
    best_choice: tuple[tuple[int, int], list[Unit], list[Unit]] | None = None
    all_units = list(session.units.values())

    for toward in sorted(directions):
        if toward == origin:
            continue
        cells = set(cone_cells(origin, toward, cone_steps, session.grid))
        if not cells:
            continue
        affected = [
            u for u in all_units
            if u.id != dragon.id
            and u.controller != "scenery"
            and u.hp > 0
            and not u.dead
            and not u.surrendered
            and cells & set(u.occupied_cells())
        ]
        scored = _score_aoe_occupants(dragon, affected, damage_or_effect=damage_type)
        if scored is None:
            continue
        sc, h_hits, a_hits = scored
        if sc <= 0.0 or (a_hits > 0 and h_hits <= a_hits):
            continue
        hit_heroes = sorted((u for u in affected if u.controller == "player"), key=lambda u: u.id)
        hit_allies = sorted((u for u in affected if u.controller == dragon.controller), key=lambda u: u.id)
        if not hit_heroes:
            continue
        if best_choice is None or sc > best_score + _EPS:
            best_score = sc
            best_choice = (toward, hit_heroes, hit_allies)

    return best_choice


# ---------------------------------------------------------------------------
# 5. Tactical Spellcasting Resolution for AI Casters
# ---------------------------------------------------------------------------


def execute_tactical_spells(
    session: Any,
    hunter: Unit,
    block: Any,
    heroes: list[Unit],
    *,
    hazards: dict[tuple[int, int], float],
) -> bool:
    """Attempt smart Bonus Action & Action spells for a spellcasting monster.

    Returns ``True`` when ``hunter``'s Action was spent on a spell.
    """
    uses = hunter.feature_uses or {}
    all_units = list(session.units.values())
    bctx = getattr(session, "botanical_context", None)
    visible_heroes = _visible_hostile_targets(session, hunter, heroes)

    # 1. Bonus Action Misty Step escape when threatened in melee (or standing in hazard)
    if hunter.bonus_available and uses.get("block:misty_step", 0) > 0 and visible_heroes:
        cur = (hunter.position.x, hunter.position.y)
        threatened = bool(_melee_threats_at(hunter, cur, visible_heroes, all_units, botanical_context=bctx))
        in_hazard = footprint_hazard_at(cur, hunter.footprint_w, hunter.footprint_h, hazards) > 0.0
        if threatened or in_hazard:
            misty_dest = _pick_best_misty_step_tile(session, hunter, visible_heroes, all_units, hazards)
            if misty_dest is not None:
                try:
                    ability = session._block_ability(hunter, "misty_step")
                    session._resolve_misty_step(hunter, ability, misty_dest)
                    all_units = list(session.units.values())
                except Exception:
                    pass

    # 2. Bonus Action Healing Word for bloodied ally (or self) below 50% HP
    if hunter.bonus_available and uses.get("block:healing_word", 0) > 0:
        wounded_allies = [
            u for u in all_units
            if u.controller == hunter.controller
            and u.hp > 0
            and not u.dead
            and u.hp < u.hp_max * 0.55
            and "healing_blocked" not in u.conditions
            and _min_footprint_distance(hunter, u) <= 12
        ]
        if wounded_allies:
            patient = min(wounded_allies, key=lambda u: (u.hp / max(1, u.hp_max), u.id))
            try:
                ability = session._block_ability(hunter, "healing_word")
                session._resolve_heal(hunter, ability, patient, dice_count=2, die=4, add_mod=True)
            except Exception:
                pass

    # 3. Existing Spiritual Weapon Bonus Action sustain / summon (with smart target choice)
    if hunter.concentrating_ability == "spiritual_weapon" and hunter.bonus_available and visible_heroes:
        ability = get_ability("spiritual_weapon")
        sw_pos = (
            hunter.spiritual_weapon_x if hunter.spiritual_weapon_x is not None else hunter.position.x,
            hunter.spiritual_weapon_y if hunter.spiritual_weapon_y is not None else hunter.position.y,
        )
        sw_targets = [
            u for u in visible_heroes
            if chebyshev_distance(sw_pos, (u.position.x, u.position.y)) <= 5
        ]
        if sw_targets:
            best_sw = choose_tactical_target(session, hunter, sw_targets, archetype="spellcaster", block=block)
            if best_sw is not None:
                try:
                    session._resolve_spiritual_weapon(hunter, ability, best_sw)
                except Exception:
                    pass

    if not hunter.action_available or not visible_heroes:
        return False

    # 4. Spirit Guardians (allies unaffected! Cast when heroes are nearby & not concentrating)
    if not hunter.concentrating_ability and uses.get("block:spirit_guardians", 0) > 0:
        sg_cells = set(emanation_cells(hunter, 3, session.grid))
        in_now = [h for h in visible_heroes if sg_cells & set(h.occupied_cells())]
        near = [h for h in visible_heroes if _min_footprint_distance(hunter, h) <= 5]
        if len(in_now) >= 1 or len(near) >= 2:
            try:
                ability = session._block_ability(hunter, "spirit_guardians")
                session._resolve_spirit_guardians(hunter, ability)
                return True
            except Exception:
                pass

    # 5. Friendly-fire-aware Action AoE spells (Cone of Cold, Fireball, Lightning Bolt, Burning Hands, Thunderwave, Web, Entangle, Moonbeam)
    for spell_id, dmg_or_eff, needs_free_conc in _AI_AOE_SPELLS:
        if uses.get(f"block:{spell_id}", 0) <= 0:
            continue
        if needs_free_conc and hunter.concentrating_ability:
            continue
        try:
            ability = session._block_ability(hunter, spell_id)
        except Exception:
            continue
        best_aim = choose_best_aoe_aim(
            session, hunter, ability, damage_or_effect=dmg_or_eff, heroes=visible_heroes
        )
        if best_aim is None:
            continue
        aim_vec, _score, _h_hits, _a_hits = best_aim
        try:
            if spell_id == "fireball":
                from game_c5_fireball import FireballPoint
                vol = session._fireball_volume(hunter, ability, FireballPoint(x=aim_vec.x, y=aim_vec.y))
                session._resolve_fireball(hunter, ability, vol)
                return True
            if spell_id == "lightning_bolt":
                session._resolve_lightning_bolt(hunter, ability, aim_vec)
                return True
            if spell_id == "cone_of_cold":
                session._resolve_cone_of_cold(hunter, ability, aim_vec)
                return True
            cast_action = CastAction(
                unit_id=hunter.id, ability_id=spell_id, target=aim_vec, confirm=True
            )
            session._cast_status_area(hunter, ability, cast_action)
            return True
        except Exception:
            continue

    # 6. Hold Person (prioritize highest-score non-paralyzed humanoid hero)
    if not hunter.concentrating_ability and uses.get("block:hold_person", 0) > 0:
        from srd.w4_wards import effective_creature_type
        ability = session._block_ability(hunter, "hold_person")
        targets = [
            u for u in session._block_targets(hunter, ability, visible_heroes)
            if effective_creature_type(u) == "humanoid" and "paralyzed" not in u.conditions
        ]
        if targets:
            best_hp = choose_tactical_target(session, hunter, targets, archetype="spellcaster", block=block)
            if best_hp is not None:
                try:
                    session._resolve_hold_people(hunter, ability, [best_hp])
                    return True
                except Exception:
                    pass

    # 7. Bonus Action Spiritual Weapon summon (if still free after concentration check)
    if not hunter.concentrating_ability and uses.get("block:spiritual_weapon", 0) > 0 and hunter.bonus_available:
        ability = session._block_ability(hunter, "spiritual_weapon")
        targets = session._block_targets(hunter, ability, visible_heroes)
        if targets:
            best_sw = choose_tactical_target(session, hunter, targets, archetype="spellcaster", block=block)
            if best_sw is not None:
                try:
                    session._resolve_spiritual_weapon(hunter, ability, best_sw)
                except Exception:
                    pass

    # 8. Magic Missile (auto-hit! Especially strong vs concentrating casters or low HP / high AC)
    if uses.get("block:magic_missile", 0) > 0:
        ability = session._block_ability(hunter, "magic_missile")
        targets = [
            u for u in session._block_targets(hunter, ability, visible_heroes)
            if "shield" not in u.conditions
        ]
        if targets:
            best_mm = choose_tactical_target(session, hunter, targets, archetype="spellcaster", block=block)
            if best_mm is not None:
                try:
                    session._resolve_magic_missile(hunter, ability, [best_mm])
                    return True
                except Exception:
                    pass

    # 9. Command (Grovel) when not adjacent and a non-prone target is in range
    cur = (hunter.position.x, hunter.position.y)
    adjacent_hero = any(_min_footprint_distance(hunter, h) <= 1 for h in visible_heroes)
    if not adjacent_hero and uses.get("block:command", 0) > 0:
        ability = session._block_ability(hunter, "command")
        targets = [
            u for u in session._block_targets(hunter, ability, visible_heroes)
            if "prone" not in u.conditions
        ]
        if targets:
            best_cmd = choose_tactical_target(session, hunter, targets, archetype="spellcaster", block=block)
            if best_cmd is not None:
                try:
                    session._resolve_focused_spell(hunter, ability, [best_cmd], word="grovel")
                    return True
                except Exception:
                    pass

    return False


def _pick_best_misty_step_tile(
    session: Any,
    hunter: Unit,
    heroes: list[Unit],
    all_units: list[Unit],
    hazards: dict[tuple[int, int], float],
) -> Vec2 | None:
    try:
        candidates = session._misty_tiles(hunter)
    except Exception:
        return None
    if not candidates:
        return None
    bctx = getattr(session, "botanical_context", None)
    cur = (hunter.position.x, hunter.position.y)
    melee_heroes = [h for h in heroes if not is_ranged(h)] or heroes
    best: tuple[float, tuple[int, int]] | None = None
    for vec in candidates:
        tile = (vec.x, vec.y)
        if tile == cur:
            continue
        hz = footprint_hazard_at(tile, hunter.footprint_w, hunter.footprint_h, hazards)
        if hz > 0.0:
            continue
        min_d = min(chebyshev_distance(tile, (h.position.x, h.position.y)) for h in melee_heroes)
        if min_d <= 1:
            continue
        # Ideal ranged/caster standoff is 4–7 squares with cover and LOS to a hero
        dist_score = 12.0 - abs(min_d - 5.5) * 1.8
        cov_score = _cover_value_at(hunter, tile, heroes, all_units, botanical_context=bctx)
        probe = _probe_unit_at(hunter, tile)
        probe_units = _roster_with_probe(all_units, probe)
        has_shot = any(
            has_los(tile, (h.position.x, h.position.y), occluder_cells(probe_units, hunter.id, h.id))
            for h in heroes
        )
        sc = dist_score + cov_score + (4.0 if has_shot else -3.0)
        if best is None or sc > best[0] + _EPS or (abs(sc - best[0]) <= _EPS and tile < best[1]):
            best = (sc, tile)
    return Vec2(x=best[1][0], y=best[1][1]) if best is not None else None


# ---------------------------------------------------------------------------
# 6. Positional Tile Pickers (Flanking, Cover-Seeking, Kiting, Hiding)
# ---------------------------------------------------------------------------


def _attack_goal_tiles_for_melee(
    session: Any,
    hunter: Unit,
    prey: Unit,
    blocked: set[tuple[int, int]],
    no_stand: set[tuple[int, int]],
) -> set[tuple[int, int]]:
    """All walkable standable anchor tiles from which ``hunter`` can melee ``prey``."""
    fw = max(1, int(getattr(hunter, "footprint_w", 1) or 1))
    fh = max(1, int(getattr(hunter, "footprint_h", 1) or 1))
    reach_steps = max(MELEE_RANGE_STEPS, (hunter.range_feet or 5) // 5)
    own_cells = set(hunter.occupied_cells())
    prey_cells = set(prey.occupied_cells())
    melee_block = (set(blocked) | set(no_stand)) - own_cells
    clean_no_stand = set(no_stand) - own_cells
    goals: set[tuple[int, int]] = set()

    min_px = min(c[0] for c in prey_cells)
    max_px = max(c[0] for c in prey_cells)
    min_py = min(c[1] for c in prey_cells)
    max_py = max(c[1] for c in prey_cells)

    x_lo = max(0, min_px - reach_steps - fw + 1)
    x_hi = min(session.grid.width - fw, max_px + reach_steps)
    y_lo = max(0, min_py - reach_steps - fh + 1)
    y_hi = min(session.grid.height - fh, max_py + reach_steps)

    for gx in range(x_lo, x_hi + 1):
        for gy in range(y_lo, y_hi + 1):
            anchor = (gx, gy)
            if not _footprint_walkable(session.grid, anchor, fw, fh, blocked - own_cells):
                continue
            if not _footprint_standable(anchor, fw, fh, clean_no_stand):
                continue
            cells = {(gx + ox, gy + oy) for ox in range(fw) for oy in range(fh)}
            if cells & prey_cells:
                continue
            if any(
                in_step_range(session.grid, a, b, reach_steps, melee_block)
                for a in cells
                for b in prey_cells
            ):
                goals.add(anchor)
    return goals


def _attack_goal_tiles_for_ranged(
    session: Any,
    hunter: Unit,
    prey: Unit,
    blocked: set[tuple[int, int]],
    no_stand: set[tuple[int, int]],
    all_units: list[Unit],
    occupied_except_hunter: set[tuple[int, int]],
) -> set[tuple[int, int]]:
    """Standable walkable tiles from which ``hunter`` has range & LOS to shoot ``prey``."""
    px, py = prey.position.x, prey.position.y
    reach = max(1, (hunter.range_feet or 30) // 5)
    start = (hunter.position.x, hunter.position.y)
    clean_no_stand = set(no_stand) - {start}
    goals: set[tuple[int, int]] = set()
    for x in range(max(0, px - reach), min(session.grid.width, px + reach + 1)):
        for y in range(max(0, py - reach), min(session.grid.height, py + reach + 1)):
            tile = (x, y)
            if tile == (px, py):
                continue
            if not session.grid.is_walkable(x, y, blocked):
                continue
            if tile in clean_no_stand:
                continue
            if _can_attack_from_tile(session, hunter, tile, prey, all_units, occupied_except_hunter):
                goals.add(tile)
    return goals


def _path_has_illegal_oa_split(
    unit: Unit,
    path: list[tuple[int, int]],
    all_units: list[Unit],
    no_stand: set[tuple[int, int]],
) -> bool:
    """True if an OA split would end a PendingMove segment on an unstandable tile."""
    if len(path) < 2 or not no_stand:
        return False
    start = path[0]
    for idx, _obs in split_path_at_opportunity(unit, path, all_units):
        if idx > 0 and path[idx] != start and path[idx] in no_stand:
            return True
    return False


def _pick_best_melee_tile(
    session: Any,
    hunter: Unit,
    prey: Unit,
    *,
    archetype: Archetype,
    reached: dict[tuple[int, int], tuple[PathResult, float]],
    goals: set[tuple[int, int]],
    heroes: list[Unit],
    all_units: list[Unit],
    hazards: dict[tuple[int, int], float],
    no_stand: set[tuple[int, int]] | None = None,
) -> tuple[PathResult, float] | None:
    """Pick the strongest reachable melee tile (flank/surround geometry, cover, 0 hazard, 0 OA)."""
    start = (hunter.position.x, hunter.position.y)
    bctx = getattr(session, "botanical_context", None)
    allies_near_prey = [
        u for u in all_units
        if u.id != hunter.id
        and u.controller == hunter.controller
        and u.hp > 0
        and not u.dead
        and _min_footprint_distance(u, prey) <= 1
    ]
    ranged_heroes = [h for h in heroes if is_ranged(h)]
    melee_heroes = [h for h in heroes if not is_ranged(h) and h.id != prey.id]
    px, py = prey.position.x, prey.position.y

    best_key: tuple[float, tuple[int, int]] | None = None
    best_entry: tuple[PathResult, float] | None = None

    for tile in sorted(goals):
        if tile == start:
            continue
        entry = reached.get(tile)
        if entry is None:
            continue
        res, path_hz = entry
        if no_stand and _path_has_illegal_oa_split(hunter, res.path, all_units, no_stand):
            continue
        end_hz = footprint_hazard_at(tile, hunter.footprint_w, hunter.footprint_h, hazards)
        oas = len(split_path_at_opportunity(hunter, res.path, all_units))

        score = 0.0
        score -= path_hz * 3.0 + end_hz * 4.0
        score -= oas * 14.0
        score -= res.cost * 0.4

        # Positional flanking / surround geometry opposite an adjacent ally (no non-SRD Advantage!)
        if allies_near_prey:
            vx, vy = tile[0] - px, tile[1] - py
            for ally in allies_near_prey:
                ax, ay = ally.position.x - px, ally.position.y - py
                if vx * ax + vy * ay < 0:
                    score += 4.0
                    break

        # Prefer cover against backline ranged heroes
        if ranged_heroes:
            score += _cover_value_at(hunter, tile, ranged_heroes, all_units, botanical_context=bctx) * 0.6

        # Skirmishers avoid wading into clusters of extra melee heroes when an outer square is free
        if archetype == "skirmisher" and melee_heroes:
            extra_adj = sum(
                1 for h in melee_heroes if chebyshev_distance(tile, (h.position.x, h.position.y)) <= 1
            )
            score -= extra_adj * 2.5

        if best_key is None or score > best_key[0] + _EPS or (abs(score - best_key[0]) <= _EPS and tile < best_key[1]):
            best_key = (score, tile)
            best_entry = entry

    return best_entry


def _pick_best_kiting_tile(
    session: Any,
    hunter: Unit,
    prey: Unit | None,
    *,
    reached: dict[tuple[int, int], tuple[PathResult, float]],
    heroes: list[Unit],
    all_units: list[Unit],
    occupied_except_hunter: set[tuple[int, int]],
    hazards: dict[tuple[int, int], float],
    require_shot: bool,
    allow_oa: bool = False,
    prefer_hide: bool = False,
    no_stand: set[tuple[int, int]] | None = None,
) -> tuple[PathResult, float] | None:
    """Choose the best ranged/caster/retreat tile maximizing distance, cover, and safety."""
    start = (hunter.position.x, hunter.position.y)
    bctx = getattr(session, "botanical_context", None)
    melee_heroes = [h for h in heroes if not is_ranged(h)] or heroes

    best_score: float | None = None
    best_tile: tuple[int, int] | None = None
    best_entry: tuple[PathResult, float] | None = None

    # Pre-filter cheaply before running cover/LOS ray checks on large reachable sets.
    prelim: list[tuple[float, tuple[int, int], PathResult, float, float, int]] = []
    range_sq = max(1, (hunter.range_feet or 30) // 5)
    for tile, (res, path_hz) in sorted(reached.items()):
        if tile == start:
            continue
        if require_shot and prey is not None:
            if chebyshev_distance(tile, (prey.position.x, prey.position.y)) > range_sq:
                continue
        end_hz = footprint_hazard_at(tile, hunter.footprint_w, hunter.footprint_h, hazards)
        min_melee_d = (
            min(chebyshev_distance(tile, (h.position.x, h.position.y)) for h in melee_heroes)
            if melee_heroes
            else 5
        )
        if min_melee_d <= 1:
            dist_score = -18.0
        elif min_melee_d <= 7:
            dist_score = min_melee_d * 2.6
        else:
            dist_score = 18.2 - (min_melee_d - 7) * 0.6
        base_sc = dist_score - path_hz * 3.5 - end_hz * 4.5 - res.cost * 0.15
        prelim.append((base_sc, tile, res, path_hz, end_hz, min_melee_d))

    # Keep top 48 candidates by cheap geometry score (always deterministic tie-break by tile)
    prelim.sort(key=lambda item: (-round(item[0], 4), item[1]))
    for base_sc, tile, res, path_hz, _end_hz, _min_melee_d in prelim[:48]:
        oas = len(split_path_at_opportunity(hunter, res.path, all_units))
        if not allow_oa and oas > 0:
            continue
        if oas > 0 and no_stand and _path_has_illegal_oa_split(hunter, res.path, all_units, no_stand):
            continue
        if require_shot and prey is not None:
            if not _can_attack_from_tile(session, hunter, tile, prey, all_units, occupied_except_hunter):
                continue
            probe = _probe_unit_at(hunter, tile)
            if has_ranged_disadvantage(probe, _roster_with_probe(all_units, probe), botanical_context=bctx):
                continue

        cov_score = _cover_value_at(
            hunter, tile, heroes, all_units, botanical_context=bctx, reward_total=prefer_hide
        )
        hide_bonus = 0.0
        if prefer_hide and can_hide_at_tile(hunter, tile, all_units, botanical_context=bctx):
            hide_bonus = 10.0

        score = base_sc + cov_score * 1.4 + hide_bonus - oas * 16.0

        if best_score is None or score > best_score + _EPS or (
            abs(score - best_score) <= _EPS and best_tile is not None and tile < best_tile
        ):
            best_score = score
            best_tile = tile
            best_entry = (res, path_hz)

    return best_entry


def _pick_best_hide_tile(
    session: Any,
    hunter: Unit,
    *,
    reached: dict[tuple[int, int], tuple[PathResult, float]],
    heroes: list[Unit],
    all_units: list[Unit],
    hazards: dict[tuple[int, int], float],
) -> tuple[PathResult, float] | None:
    """Find a safe zero-OA tile out of all living heroes' LOS for Nimble Escape / Cunning Hide."""
    start = (hunter.position.x, hunter.position.y)
    bctx = getattr(session, "botanical_context", None)
    best_score: float | None = None
    best_tile: tuple[int, int] | None = None
    best_entry: tuple[PathResult, float] | None = None

    for tile, (res, path_hz) in sorted(reached.items()):
        if tile == start:
            continue
        if path_hz > 0.0 or footprint_hazard_at(tile, hunter.footprint_w, hunter.footprint_h, hazards) > 0.0:
            continue
        if split_path_at_opportunity(hunter, res.path, all_units):
            continue
        if not can_hide_at_tile(hunter, tile, all_units, botanical_context=bctx):
            continue
        min_d = min(
            (chebyshev_distance(tile, (h.position.x, h.position.y)) for h in heroes),
            default=4,
        )
        score = min(min_d, 6) * 2.0 - res.cost * 0.5
        if best_score is None or score > best_score + _EPS or (
            abs(score - best_score) <= _EPS and best_tile is not None and tile < best_tile
        ):
            best_score = score
            best_tile = tile
            best_entry = (res, path_hz)

    return best_entry


# ---------------------------------------------------------------------------
# 7. Main Per-Unit Tactical Turn Planner
# ---------------------------------------------------------------------------


@dataclass
class TacticalPlanContext:
    """Mutable turn-batch accumulator passed across enemies in ``_plan_enemy_turn``."""

    events: list[Any]
    planned_rollbacks: dict[str, tuple[Unit, tuple[int, int], Any, float]]
    target_pressure: dict[str, int]


def _record_move(
    session: Any,
    ctx: TacticalPlanContext,
    hunter: Unit,
    walked: PathResult,
) -> None:
    """Apply ``walked`` in planning mode, emit OA-segmented walk events, track rollback."""
    if len(walked.path) < 2:
        return
    if hunter.id not in ctx.planned_rollbacks:
        ctx.planned_rollbacks[hunter.id] = (
            hunter,
            walked.path[0],
            hunter.facing,
            hunter.movement_remaining,
        )
    session._apply_walk(hunter, walked.path, walked.facings, len(walked.path) - 1, planning=True)
    ctx.events.extend(
        session._walk_events_with_oa(hunter, walked.path, walked.facings, cancellable=False)
    )


def _spend_ai_dash(session: Any, ctx: TacticalPlanContext, hunter: Unit, *, cunning_bonus: bool = False) -> bool:
    """Spend Dash (or Cunning Action Bonus Dash) and sync rollback budget."""
    before = hunter.movement_remaining
    if cunning_bonus:
        if not hunter.bonus_available:
            return False
        extra = (
            session._measured_dash_increase(hunter)
            if getattr(session, "botanical_context", None) is not None
            else effective_speed(hunter)
        )
        if set(hunter.conditions) & {"restrained", "grappled"} or extra <= 0:
            return False
        hunter.bonus_available = False
        hunter.movement_remaining = round(hunter.movement_remaining + extra, 4)
        if getattr(session, "botanical_context", None) is not None:
            session._record_measured_dash(hunter, extra)
        session._push_log(
            "buff",
            actor=hunter.name,
            text=f"{hunter.name} uses Cunning Action (Dash).",
        )
    else:
        if not (hunter.action_available or hunter.extra_action):
            return False
        if set(hunter.conditions) & {"restrained", "grappled", "incapacitated", "paralyzed", "unconscious"}:
            return False
        try:
            session._spend_dash(hunter)
        except ValueError:
            return False
        session._push_log(
            "buff",
            actor=hunter.name,
            text=f"{hunter.name} takes the Dash action.",
        )
    delta = hunter.movement_remaining - before
    if hunter.id in ctx.planned_rollbacks and delta > 0:
        u, pos, fac, mp = ctx.planned_rollbacks[hunter.id]
        ctx.planned_rollbacks[hunter.id] = (u, pos, fac, round(mp + delta, 4))
    return delta > 0


def _spend_ai_disengage(session: Any, hunter: Unit, *, bonus_label: str | None = None) -> bool:
    if "disengage" in hunter.conditions:
        return True
    if bonus_label is not None:
        if not hunter.bonus_available:
            return False
        if set(hunter.conditions) & {"incapacitated", "paralyzed", "unconscious"}:
            return False
        hunter.bonus_available = False
        session._set_timed(hunter, "disengage", 1)
        session._push_log(
            "buff",
            actor=hunter.name,
            text=f"{hunter.name} uses {bonus_label} (Disengage).",
        )
        return True
    if not (hunter.action_available or hunter.extra_action):
        return False
    try:
        session._spend_disengage(hunter)
    except ValueError:
        return False
    session._push_log(
        "buff",
        actor=hunter.name,
        text=f"{hunter.name} takes the Disengage action.",
    )
    return True


def _spend_ai_dodge(session: Any, hunter: Unit) -> bool:
    if not can_ai_dodge(hunter):
        return False
    try:
        session._spend_dodge(hunter)
    except ValueError:
        return False
    session._push_log(
        "buff",
        actor=hunter.name,
        text=f"{hunter.name} takes the Dodge action.",
    )
    return True


def _try_post_action_nimble_escape(
    session: Any,
    ctx: TacticalPlanContext,
    hunter: Unit,
    block: Any,
    heroes: list[Unit],
    *,
    blocked: set[tuple[int, int]],
    no_stand: set[tuple[int, int]],
    difficult: set[tuple[int, int]],
    hazards: dict[tuple[int, int], float],
    prefer_disengage_retreat: bool,
) -> None:
    """Goblin Nimble Escape (p. 287) / Cunning Action post-action Bonus Disengage or Hide."""
    if not hunter.bonus_available:
        return
    nimble = has_nimble_escape(hunter, block)
    cunning = has_cunning_action(hunter, block)
    if not (nimble or cunning):
        return
    label = "Nimble Escape" if nimble else "Cunning Action"
    all_units = list(session.units.values())
    bctx = getattr(session, "botanical_context", None)
    cur = (hunter.position.x, hunter.position.y)

    if prefer_disengage_retreat and hunter.movement_remaining >= 2.0:
        oa_threats = _oa_threats_at(hunter, cur, heroes, all_units, botanical_context=bctx)
        if oa_threats:
            reached = _build_session_reachable(
                session, hunter, hunter.movement_remaining,
                blocked=blocked, no_stand=no_stand, difficult=difficult, hazards=hazards,
            )
            # Temporarily evaluate kiting retreat assuming disengage clears OAs
            probe_dis = hunter.model_copy(update={"conditions": [*hunter.conditions, "disengage"]})
            retreat = _pick_best_kiting_tile(
                session, probe_dis, None,
                reached=reached, heroes=heroes,
                all_units=_roster_with_probe(all_units, probe_dis),
                occupied_except_hunter=session._occupied(except_unit_id=hunter.id),
                hazards=hazards,
                require_shot=False,
                allow_oa=True,
                prefer_hide=True,
            )
            if retreat is not None:
                dest = retreat[0].path[-1]
                cur_d = min(chebyshev_distance(cur, (h.position.x, h.position.y)) for h in oa_threats)
                new_d = min(chebyshev_distance(dest, (h.position.x, h.position.y)) for h in oa_threats)
                if new_d >= cur_d + 2:
                    if _spend_ai_disengage(session, hunter, bonus_label=label):
                        _record_move(session, ctx, hunter, retreat[0])
                    return

    # Otherwise attempt Bonus Hide (either from current unseen tile or by stepping behind cover!)
    if can_hide_at_tile(hunter, cur, all_units, botanical_context=bctx):
        session._pending_ai_bonus_hide.add(hunter.id)
        return

    if hunter.movement_remaining >= 1.0:
        reached = _build_session_reachable(
            session, hunter, hunter.movement_remaining,
            blocked=blocked, no_stand=no_stand, difficult=difficult, hazards=hazards,
        )
        hide_move = _pick_best_hide_tile(
            session, hunter, reached=reached, heroes=heroes, all_units=all_units, hazards=hazards
        )
        if hide_move is not None:
            _record_move(session, ctx, hunter, hide_move[0])
            session._pending_ai_bonus_hide.add(hunter.id)


def _try_flyby_retreat(
    session: Any,
    ctx: TacticalPlanContext,
    hunter: Unit,
    heroes: list[Unit],
    *,
    blocked: set[tuple[int, int]],
    no_stand: set[tuple[int, int]],
    difficult: set[tuple[int, int]],
    hazards: dict[tuple[int, int], float],
) -> None:
    """After a Flyby creature swoops and attacks, pull back safely with remaining Speed."""
    if hunter.movement_remaining < 2.0 or not has_flyby_trait(hunter):
        return
    all_units = list(session.units.values())
    reached = _build_session_reachable(
        session, hunter, hunter.movement_remaining,
        blocked=blocked, no_stand=no_stand, difficult=difficult, hazards=hazards,
    )
    retreat = _pick_best_kiting_tile(
        session, hunter, None,
        reached=reached, heroes=heroes, all_units=all_units,
        occupied_except_hunter=session._occupied(except_unit_id=hunter.id),
        hazards=hazards,
        require_shot=False,
        allow_oa=False,
    )
    if retreat is not None:
        dest = retreat[0].path[-1]
        cur = (hunter.position.x, hunter.position.y)
        melee_heroes = [h for h in heroes if not is_ranged(h)] or heroes
        cur_d = min(chebyshev_distance(cur, (h.position.x, h.position.y)) for h in melee_heroes)
        new_d = min(chebyshev_distance(dest, (h.position.x, h.position.y)) for h in melee_heroes)
        if new_d >= cur_d + 2:
            _record_move(session, ctx, hunter, retreat[0])


def _choose_block_weapon_tactically(
    session: Any,
    hunter: Unit,
    block: Any,
    prey: Unit,
    *,
    hazards: dict[tuple[int, int], float],
    blocked: set[tuple[int, int]],
    no_stand: set[tuple[int, int]],
    difficult: set[tuple[int, int]],
) -> int | list[str] | None:
    """Select between melee and ranged profiles for dual-weapon blocks considering hazards.

    Returns ``None`` to fall through to ``session._block_turn_plan``.
    """
    if block is None or block.id not in ("skeleton", "wight"):
        return None
    melee_id = "shortsword" if block.id == "skeleton" else "necrotic_sword"
    ranged_id = "shortbow" if block.id == "skeleton" else "necrotic_bow"

    # If already adjacent to any hero, melee is clearly better (no ranged disadvantage)
    if _min_footprint_distance(hunter, prey) <= 1 or any(
        _min_footprint_distance(hunter, h) <= 1 for h in session._living("player")
    ):
        session._use_block_attack(hunter, melee_id)
        return 1 if block.id == "skeleton" else ["necrotic_sword", block.save_drain.id]

    # Check if melee is safely reachable without eating lethal hazard damage
    session._use_block_attack(hunter, melee_id)
    reached = _build_session_reachable(
        session, hunter, hunter.movement_remaining,
        blocked=blocked, no_stand=no_stand, difficult=difficult, hazards=hazards,
    )
    goals = _attack_goal_tiles_for_melee(session, hunter, prey, blocked, no_stand)
    safe_melee = any(tile in reached and reached[tile][1] <= 8.0 for tile in goals)
    if safe_melee:
        return 1 if block.id == "skeleton" else ["necrotic_sword", block.save_drain.id]

    # Otherwise switch to ranged bow so it shoots around hazards / across distance!
    session._use_block_attack(hunter, ranged_id)
    return 1 if block.id == "skeleton" else ["necrotic_bow", "necrotic_bow"]


def plan_tactical_enemy_turn(
    session: Any,
    hunter: Unit,
    heroes: list[Unit],
    ctx: TacticalPlanContext,
) -> None:
    """Plan one enemy's complete turn under ``ai_policy == "tactical"``."""
    block = _block_for(hunter)
    archetype = classify_archetype(hunter, block)
    hazards = collect_hazard_costs(session, hunter)
    blocked, no_stand, difficult = session._move_layers(hunter)
    all_units = list(session.units.values())
    bctx = getattr(session, "botanical_context", None)
    cur = (hunter.position.x, hunter.position.y)

    visible_heroes = _visible_hostile_targets(session, hunter, heroes)
    if not visible_heroes:
        # All living heroes are Hidden/Invisible! Step out of hazard if needed, then Dodge.
        if footprint_hazard_at(cur, hunter.footprint_w, hunter.footprint_h, hazards) > 0.0 and hunter.movement_remaining > 0:
            reached = _build_session_reachable(
                session, hunter, hunter.movement_remaining,
                blocked=blocked, no_stand=no_stand, difficult=difficult, hazards=hazards,
            )
            safe_tiles = [
                (tile, res) for tile, (res, hz) in reached.items()
                if tile != cur and hz <= _EPS and footprint_hazard_at(tile, hunter.footprint_w, hunter.footprint_h, hazards) <= _EPS
            ]
            if safe_tiles:
                _tile, best_res = min(safe_tiles, key=lambda item: (item[1].cost, item[0]))
                _record_move(session, ctx, hunter, best_res)
        _spend_ai_dodge(session, hunter)
        return

    # 1. Native monster Web / Undertow special encounter hooks
    if getattr(session, "_monster_web_context", None) is not None:
        native_web = session.plan_monster_web_action(hunter, visible_heroes)
        if native_web is not None:
            ctx.events.append(native_web)
            return

    undertow = session._try_queue_undertow(hunter, visible_heroes)
    if undertow is not None:
        ctx.events.append(undertow)
        return

    # 2. Compute current-speed hazard-aware reachability once for target scoring & planning
    can_move = "restrained" not in hunter.conditions and "grappled" not in hunter.conditions and hunter.movement_remaining > _EPS
    reached = (
        _build_session_reachable(
            session, hunter, hunter.movement_remaining,
            blocked=blocked, no_stand=no_stand, difficult=difficult, hazards=hazards,
        )
        if can_move
        else {}
    )

    # 3. Choose smart tactical target
    prey = choose_tactical_target(
        session,
        hunter,
        visible_heroes,
        archetype=archetype,
        block=block,
        reachable_tiles=reached,
        target_pressure=ctx.target_pressure,
    )
    if prey is None:
        return

    # 4. Spellcasting & Stat-block special turn actions (Fire Breath, AoE spells, Misty Step, etc.)
    attacks: int | list[str] = 1
    action_spent_on_spell = False
    if block is not None and _has_block_spells(hunter, block):
        action_spent_on_spell = execute_tactical_spells(session, hunter, block, visible_heroes, hazards=hazards)
        # Misty Step may have moved hunter — refresh local state
        cur = (hunter.position.x, hunter.position.y)
        blocked, no_stand, difficult = session._move_layers(hunter)
        all_units = list(session.units.values())
        if action_spent_on_spell:
            # Post-spell tactical repositioning (step out of hazard or into cover if safe!)
            if can_move and hunter.movement_remaining >= 1.0:
                reached = _build_session_reachable(
                    session, hunter, hunter.movement_remaining,
                    blocked=blocked, no_stand=no_stand, difficult=difficult, hazards=hazards,
                )
                in_haz = footprint_hazard_at(cur, hunter.footprint_w, hunter.footprint_h, hazards) > 0.0
                melee_near = _melee_threats_at(hunter, cur, visible_heroes, all_units, botanical_context=bctx)
                oa_near = _oa_threats_at(hunter, cur, visible_heroes, all_units, botanical_context=bctx)
                if in_haz or (melee_near and not oa_near) or not melee_near:
                    reposition = _pick_best_kiting_tile(
                        session, hunter, None,
                        reached=reached, heroes=visible_heroes, all_units=all_units,
                        occupied_except_hunter=session._occupied(except_unit_id=hunter.id),
                        hazards=hazards, require_shot=False, allow_oa=False,
                    )
                    if reposition is not None:
                        dest = reposition[0].path[-1]
                        cur_cov = _cover_value_at(hunter, cur, visible_heroes, all_units, botanical_context=bctx)
                        new_cov = _cover_value_at(hunter, dest, visible_heroes, all_units, botanical_context=bctx)
                        cur_d = min(chebyshev_distance(cur, (h.position.x, h.position.y)) for h in visible_heroes)
                        new_d = min(chebyshev_distance(dest, (h.position.x, h.position.y)) for h in visible_heroes)
                        if in_haz or (melee_near and new_d > cur_d) or new_cov > cur_cov + 1.0:
                            _record_move(session, ctx, hunter, reposition[0])
            return

    if hunter.stat_block and block is not None:
        custom_atk = _choose_block_weapon_tactically(
            session, hunter, block, prey,
            hazards=hazards, blocked=blocked, no_stand=no_stand, difficult=difficult,
        )
        if custom_atk is not None:
            attacks = custom_atk
        else:
            attacks = session._block_turn_plan(hunter, visible_heroes, prey, skip_spells=True)
            if not attacks:
                return

    # Refresh attack mode & reachability after weapon selection
    ranged = is_ranged(hunter)
    occupied_except_hunter = session._occupied(except_unit_id=hunter.id)
    all_units = list(session.units.values())
    cur = (hunter.position.x, hunter.position.y)
    if can_move:
        reached = _build_session_reachable(
            session, hunter, hunter.movement_remaining,
            blocked=blocked, no_stand=no_stand, difficult=difficult, hazards=hazards,
        )

    # 5. Ranged Kiter / Spellcaster weapon turn (Disengage + Kiting + Cover-Seeking + Nimble Escape)
    if ranged:
        _plan_ranged_turn(
            session, ctx, hunter, prey,
            block=block, archetype=archetype,
            heroes=visible_heroes, all_units=all_units,
            occupied_except_hunter=occupied_except_hunter,
            blocked=blocked, no_stand=no_stand, difficult=difficult,
            hazards=hazards, reached=reached, attacks=attacks,
            can_move=can_move,
        )
        return

    # 6. Melee / Skirmisher / Boss Flyer weapon turn
    _plan_melee_turn(
        session, ctx, hunter, prey,
        block=block, archetype=archetype,
        heroes=visible_heroes, all_units=all_units,
        occupied_except_hunter=occupied_except_hunter,
        blocked=blocked, no_stand=no_stand, difficult=difficult,
        hazards=hazards, reached=reached, attacks=attacks,
        can_move=can_move,
    )


def _plan_ranged_turn(
    session: Any,
    ctx: TacticalPlanContext,
    hunter: Unit,
    prey: Unit,
    *,
    block: Any,
    archetype: Archetype,
    heroes: list[Unit],
    all_units: list[Unit],
    occupied_except_hunter: set[tuple[int, int]],
    blocked: set[tuple[int, int]],
    no_stand: set[tuple[int, int]],
    difficult: set[tuple[int, int]],
    hazards: dict[tuple[int, int], float],
    reached: dict[tuple[int, int], tuple[PathResult, float]],
    attacks: int | list[str],
    can_move: bool,
) -> None:
    cur = (hunter.position.x, hunter.position.y)
    bctx = getattr(session, "botanical_context", None)
    nimble = has_nimble_escape(hunter, block)
    cunning = has_cunning_action(hunter, block)
    bonus_label = "Nimble Escape" if nimble else ("Cunning Action" if cunning else None)
    melee_threats = _melee_threats_at(hunter, cur, heroes, all_units, botanical_context=bctx)
    oa_threats = _oa_threats_at(hunter, cur, heroes, all_units, botanical_context=bctx)
    in_hazard = footprint_hazard_at(cur, hunter.footprint_w, hunter.footprint_h, hazards) > 0.0

    # Case A: Threatened in melee (Ranged Disadvantage and/or OA risk!)
    if melee_threats and can_move:
        # Subcase A1: No OA threat (e.g. adjacent hero spent Reaction or can't OA) -> free kite + shoot!
        if not oa_threats:
            kite = _pick_best_kiting_tile(
                session, hunter, prey,
                reached=reached, heroes=heroes, all_units=all_units,
                occupied_except_hunter=occupied_except_hunter, hazards=hazards,
                require_shot=True, allow_oa=False,
            ) or _pick_best_kiting_tile(
                session, hunter, None,
                reached=reached, heroes=heroes, all_units=all_units,
                occupied_except_hunter=occupied_except_hunter, hazards=hazards,
                require_shot=False, allow_oa=False,
            )
            if kite is not None:
                _record_move(session, ctx, hunter, kite[0])
                after_occ = session._occupied(except_unit_id=hunter.id)
                if can_attack_target(session.grid, hunter, prey, after_occ, session.units.values(), botanical_context=bctx):
                    ctx.target_pressure[prey.id] = ctx.target_pressure.get(prey.id, 0) + 1
                    ctx.events.extend(session._attack_events(hunter, prey, attacks))
                    _try_post_action_nimble_escape(
                        session, ctx, hunter, block, heroes,
                        blocked=blocked, no_stand=no_stand, difficult=difficult, hazards=hazards,
                        prefer_disengage_retreat=False,
                    )
                    return

        # Subcase A2: Bonus Disengage (Goblin Nimble Escape / Cunning Action) -> Disengage + kite + shoot!
        if bonus_label is not None and hunter.bonus_available:
            probe_dis = hunter.model_copy(update={"conditions": [*hunter.conditions, "disengage"]})
            probe_units = _roster_with_probe(all_units, probe_dis)
            kite = _pick_best_kiting_tile(
                session, probe_dis, prey,
                reached=reached, heroes=heroes, all_units=probe_units,
                occupied_except_hunter=occupied_except_hunter, hazards=hazards,
                require_shot=True, allow_oa=True,
            ) or _pick_best_kiting_tile(
                session, probe_dis, None,
                reached=reached, heroes=heroes, all_units=probe_units,
                occupied_except_hunter=occupied_except_hunter, hazards=hazards,
                require_shot=False, allow_oa=True,
            )
            if kite is not None:
                dest = kite[0].path[-1]
                new_d = min(chebyshev_distance(dest, (h.position.x, h.position.y)) for h in melee_threats)
                if new_d >= 2 and _spend_ai_disengage(session, hunter, bonus_label=bonus_label):
                    _record_move(session, ctx, hunter, kite[0])
                    after_occ = session._occupied(except_unit_id=hunter.id)
                    if can_attack_target(session.grid, hunter, prey, after_occ, session.units.values(), botanical_context=bctx):
                        ctx.target_pressure[prey.id] = ctx.target_pressure.get(prey.id, 0) + 1
                        ctx.events.extend(session._attack_events(hunter, prey, attacks))
                    return

        # Subcase A3: Action Disengage + kite to safe cover tile if meaningfully safer (>= 2 sq away)
        if hunter.action_available and oa_threats:
            probe_dis = hunter.model_copy(update={"conditions": [*hunter.conditions, "disengage"]})
            probe_units = _roster_with_probe(all_units, probe_dis)
            kite = _pick_best_kiting_tile(
                session, probe_dis, prey,
                reached=reached, heroes=heroes, all_units=probe_units,
                occupied_except_hunter=occupied_except_hunter, hazards=hazards,
                require_shot=True, allow_oa=True,
            ) or _pick_best_kiting_tile(
                session, probe_dis, None,
                reached=reached, heroes=heroes, all_units=probe_units,
                occupied_except_hunter=occupied_except_hunter, hazards=hazards,
                require_shot=False, allow_oa=True,
            )
            if kite is not None:
                dest = kite[0].path[-1]
                new_d = min(chebyshev_distance(dest, (h.position.x, h.position.y)) for h in melee_threats)
                if new_d >= 3 and _spend_ai_disengage(session, hunter):
                    _record_move(session, ctx, hunter, kite[0])
                    return

        # Subcase A4: Cornered in melee — switch to melee backup weapon if block has one
        if block is not None and getattr(block, "attacks", ()):
            melee_backup = next((a for a in block.attacks if getattr(a, "kind", "") == "melee"), None)
            if melee_backup is not None:
                session._use_block_attack(hunter, melee_backup.id)
                target_adj = melee_threats[0]
                if can_attack_target(session.grid, hunter, target_adj, occupied_except_hunter, all_units, botanical_context=bctx):
                    ctx.target_pressure[target_adj.id] = ctx.target_pressure.get(target_adj.id, 0) + 1
                    ctx.events.extend(session._attack_events(hunter, target_adj, 1))
                    return

    # Case B: Already able to shoot prey from current tile
    if can_attack_target(session.grid, hunter, prey, occupied_except_hunter, all_units, botanical_context=bctx):
        # Improve cover / standoff / exit hazard BEFORE shooting if safe zero-OA move exists
        if can_move and not oa_threats:
            cur_cov = _cover_value_at(hunter, cur, heroes, all_units, botanical_context=bctx)
            melee_heroes = [h for h in heroes if not is_ranged(h)] or heroes
            cur_min_d = min(chebyshev_distance(cur, (h.position.x, h.position.y)) for h in melee_heroes)
            better = _pick_best_kiting_tile(
                session, hunter, prey,
                reached=reached, heroes=heroes, all_units=all_units,
                occupied_except_hunter=occupied_except_hunter, hazards=hazards,
                require_shot=True, allow_oa=False,
            )
            if better is not None:
                dest = better[0].path[-1]
                new_cov = _cover_value_at(hunter, dest, heroes, all_units, botanical_context=bctx)
                new_min_d = min(chebyshev_distance(dest, (h.position.x, h.position.y)) for h in melee_heroes)
                if in_hazard or (cur_min_d <= 2 and new_min_d >= 4) or (new_cov >= cur_cov + 2.0 and new_min_d >= cur_min_d):
                    _record_move(session, ctx, hunter, better[0])
        ctx.target_pressure[prey.id] = ctx.target_pressure.get(prey.id, 0) + 1
        ctx.events.extend(session._attack_events(hunter, prey, attacks))
        # Post-shot Goblin Nimble Escape (Hide behind cover!)
        _try_post_action_nimble_escape(
            session, ctx, hunter, block, heroes,
            blocked=blocked, no_stand=no_stand, difficult=difficult, hazards=hazards,
            prefer_disengage_retreat=False,
        )
        return

    # Case C: Cannot currently shoot prey -> move to best firing tile (with cover & safety)
    if not can_move:
        _spend_ai_dodge(session, hunter)
        return

    shot_move = _pick_best_kiting_tile(
        session, hunter, prey,
        reached=reached, heroes=heroes, all_units=all_units,
        occupied_except_hunter=occupied_except_hunter, hazards=hazards,
        require_shot=True, allow_oa=False,
    )
    if shot_move is not None:
        _record_move(session, ctx, hunter, shot_move[0])
        ctx.target_pressure[prey.id] = ctx.target_pressure.get(prey.id, 0) + 1
        ctx.events.extend(session._attack_events(hunter, prey, attacks))
        _try_post_action_nimble_escape(
            session, ctx, hunter, block, heroes,
            blocked=blocked, no_stand=no_stand, difficult=difficult, hazards=hazards,
            prefer_disengage_retreat=False,
        )
        return

    # Case D: Out of range / LOS even with normal move -> check hazard-aware approach + Dash
    goals = _attack_goal_tiles_for_ranged(
        session, hunter, prey, blocked, no_stand, all_units, occupied_except_hunter
    )
    normal_step = _plan_approach_path(
        session, hunter, goals,
        budget=hunter.movement_remaining,
        blocked=blocked, no_stand=no_stand, difficult=difficult, hazards=hazards,
        reached=reached,
    )
    # Try Dash if it meaningfully advances toward a firing lane
    dashed_budget = hunter.movement_remaining + effective_speed(hunter)
    if hunter.action_available and goals and effective_speed(hunter) > 0:
        dash_reached = _build_session_reachable(
            session, hunter, dashed_budget,
            blocked=blocked, no_stand=no_stand, difficult=difficult, hazards=hazards,
        )
        dash_step = _plan_approach_path(
            session, hunter, goals,
            budget=dashed_budget,
            blocked=blocked, no_stand=no_stand, difficult=difficult, hazards=hazards,
            reached=dash_reached,
        )
        if dash_step is not None:
            normal_end = normal_step[0].path[-1] if normal_step is not None else cur
            dash_end = dash_step[0].path[-1]
            normal_dist = min(chebyshev_distance(normal_end, g) for g in goals)
            dash_dist = min(chebyshev_distance(dash_end, g) for g in goals)
            # Only Dash if it gains >= 2 squares safely (avoiding hazards)
            if dash_dist <= normal_dist - 2 and dash_step[1] <= 8.0:
                if _spend_ai_dash(session, ctx, hunter):
                    _record_move(session, ctx, hunter, dash_step[0])
                    _try_post_action_nimble_escape(
                        session, ctx, hunter, block, heroes,
                        blocked=blocked, no_stand=no_stand, difficult=difficult, hazards=hazards,
                        prefer_disengage_retreat=False,
                    )
                    return

    # Otherwise advance along normal path if safe, and Dodge since Action is unused!
    if normal_step is not None and normal_step[1] <= 8.0:
        _record_move(session, ctx, hunter, normal_step[0])
    _spend_ai_dodge(session, hunter)


def _plan_melee_turn(
    session: Any,
    ctx: TacticalPlanContext,
    hunter: Unit,
    prey: Unit,
    *,
    block: Any,
    archetype: Archetype,
    heroes: list[Unit],
    all_units: list[Unit],
    occupied_except_hunter: set[tuple[int, int]],
    blocked: set[tuple[int, int]],
    no_stand: set[tuple[int, int]],
    difficult: set[tuple[int, int]],
    hazards: dict[tuple[int, int], float],
    reached: dict[tuple[int, int], tuple[PathResult, float]],
    attacks: int | list[str],
    can_move: bool,
) -> None:
    cur = (hunter.position.x, hunter.position.y)
    bctx = getattr(session, "botanical_context", None)
    in_hazard = footprint_hazard_at(cur, hunter.footprint_w, hunter.footprint_h, hazards) > 0.0
    goals = _attack_goal_tiles_for_melee(session, hunter, prey, blocked, no_stand)

    # Case A: Already in melee reach of prey
    if can_attack_target(session.grid, hunter, prey, occupied_except_hunter, all_units, botanical_context=bctx):
        # If currently standing in a damaging hazard, shift to an adjacent safe melee tile first!
        if in_hazard and can_move and goals:
            shift = _pick_best_melee_tile(
                session, hunter, prey,
                archetype=archetype, reached=reached, goals=goals,
                heroes=heroes, all_units=all_units, hazards=hazards, no_stand=no_stand,
            )
            if shift is not None:
                dest = shift[0].path[-1]
                dest_hz = footprint_hazard_at(dest, hunter.footprint_w, hunter.footprint_h, hazards)
                if dest_hz < footprint_hazard_at(cur, hunter.footprint_w, hunter.footprint_h, hazards) and not split_path_at_opportunity(hunter, shift[0].path, all_units):
                    _record_move(session, ctx, hunter, shift[0])
        ctx.target_pressure[prey.id] = ctx.target_pressure.get(prey.id, 0) + 1
        ctx.events.extend(session._attack_events(hunter, prey, attacks))
        # Post-attack Flyby retreat or Goblin Nimble Escape skirmisher hit-and-run!
        if archetype == "boss_flyer" and has_flyby_trait(hunter, block):
            _try_flyby_retreat(
                session, ctx, hunter, heroes,
                blocked=blocked, no_stand=no_stand, difficult=difficult, hazards=hazards,
            )
        elif archetype == "skirmisher":
            wounded_or_fragile = hunter.hp < hunter.hp_max or hunter.hp_max <= 12
            _try_post_action_nimble_escape(
                session, ctx, hunter, block, heroes,
                blocked=blocked, no_stand=no_stand, difficult=difficult, hazards=hazards,
                prefer_disengage_retreat=wounded_or_fragile,
            )
        return

    if not can_move:
        _spend_ai_dodge(session, hunter)
        return

    # Case B: Can reach a melee attack tile on prey within current movement
    best_attack_move = _pick_best_melee_tile(
        session, hunter, prey,
        archetype=archetype, reached=reached, goals=goals,
        heroes=heroes, all_units=all_units, hazards=hazards, no_stand=no_stand,
    )
    if best_attack_move is not None and best_attack_move[1] <= 18.0:
        _record_move(session, ctx, hunter, best_attack_move[0])
        after_occ = session._occupied(except_unit_id=hunter.id)
        if can_attack_target(session.grid, hunter, prey, after_occ, session.units.values(), botanical_context=bctx):
            ctx.target_pressure[prey.id] = ctx.target_pressure.get(prey.id, 0) + 1
            ctx.events.extend(session._attack_events(hunter, prey, attacks))
            if archetype == "boss_flyer" and has_flyby_trait(hunter, block):
                _try_flyby_retreat(
                    session, ctx, hunter, heroes,
                    blocked=blocked, no_stand=no_stand, difficult=difficult, hazards=hazards,
                )
            elif archetype == "skirmisher":
                wounded_or_fragile = hunter.hp < hunter.hp_max or hunter.hp_max <= 12
                _try_post_action_nimble_escape(
                    session, ctx, hunter, block, heroes,
                    blocked=blocked, no_stand=no_stand, difficult=difficult, hazards=hazards,
                    prefer_disengage_retreat=wounded_or_fragile,
                )
            return

    # Case C: Cunning Action Bonus Dash (Assassin / Spy) -> close AND still Attack!
    if has_cunning_action(hunter, block) and hunter.bonus_available and goals and effective_speed(hunter) > 0:
        bonus_budget = hunter.movement_remaining + effective_speed(hunter)
        bonus_reached = _build_session_reachable(
            session, hunter, bonus_budget,
            blocked=blocked, no_stand=no_stand, difficult=difficult, hazards=hazards,
        )
        bonus_attack = _pick_best_melee_tile(
            session, hunter, prey,
            archetype=archetype, reached=bonus_reached, goals=goals,
            heroes=heroes, all_units=all_units, hazards=hazards, no_stand=no_stand,
        )
        if bonus_attack is not None and bonus_attack[1] <= 18.0:
            if _spend_ai_dash(session, ctx, hunter, cunning_bonus=True):
                _record_move(session, ctx, hunter, bonus_attack[0])
                after_occ = session._occupied(except_unit_id=hunter.id)
                if can_attack_target(session.grid, hunter, prey, after_occ, session.units.values(), botanical_context=bctx):
                    ctx.target_pressure[prey.id] = ctx.target_pressure.get(prey.id, 0) + 1
                    ctx.events.extend(session._attack_events(hunter, prey, attacks))
                return

    # Case D: Cannot attack prey this turn — check fallback targets before Dashing.
    # Prefer active combatants over catatonic Magic Jar shells (SRD 5.2 p. 146).
    for alt in sorted(heroes, key=lambda h: 1 if "magic_jar_soul" in h.conditions else 0):
        if alt.id == prey.id:
            continue
        if can_attack_target(session.grid, hunter, alt, occupied_except_hunter, all_units, botanical_context=bctx):
            ctx.target_pressure[alt.id] = ctx.target_pressure.get(alt.id, 0) + 1
            ctx.events.extend(session._attack_events(hunter, alt, attacks))
            return
        alt_goals = _attack_goal_tiles_for_melee(session, hunter, alt, blocked, no_stand)
        alt_move = _pick_best_melee_tile(
            session, hunter, alt,
            archetype=archetype, reached=reached, goals=alt_goals,
            heroes=heroes, all_units=all_units, hazards=hazards, no_stand=no_stand,
        )
        if alt_move is not None and alt_move[1] <= 12.0:
            _record_move(session, ctx, hunter, alt_move[0])
            after_occ = session._occupied(except_unit_id=hunter.id)
            if can_attack_target(session.grid, hunter, alt, after_occ, session.units.values(), botanical_context=bctx):
                ctx.target_pressure[alt.id] = ctx.target_pressure.get(alt.id, 0) + 1
                ctx.events.extend(session._attack_events(hunter, alt, attacks))
            return

    # Case E: No attackable target this turn -> Dash along hazard-aware route if it closes safely!
    approach_goals = set(goals)
    normal_step = (
        _plan_approach_path(
            session, hunter, approach_goals,
            budget=hunter.movement_remaining,
            blocked=blocked, no_stand=no_stand, difficult=difficult, hazards=hazards,
            reached=reached,
        )
        if approach_goals
        else None
    )
    if normal_step is None:
        # Primary target is walled off / boxed in — fall back to accessible goals around any visible hero
        fallback_goals: set[tuple[int, int]] = set()
        for alt in heroes:
            if alt.id != prey.id:
                fallback_goals.update(_attack_goal_tiles_for_melee(session, hunter, alt, blocked, no_stand))
        if fallback_goals:
            approach_goals = fallback_goals
            normal_step = _plan_approach_path(
                session, hunter, approach_goals,
                budget=hunter.movement_remaining,
                blocked=blocked, no_stand=no_stand, difficult=difficult, hazards=hazards,
                reached=reached,
            )

    if hunter.action_available and approach_goals and effective_speed(hunter) > 0:
        dashed_budget = hunter.movement_remaining + effective_speed(hunter)
        dash_reached = _build_session_reachable(
            session, hunter, dashed_budget,
            blocked=blocked, no_stand=no_stand, difficult=difficult, hazards=hazards,
        )
        dash_step = _plan_approach_path(
            session, hunter, approach_goals,
            budget=dashed_budget,
            blocked=blocked, no_stand=no_stand, difficult=difficult, hazards=hazards,
            reached=dash_reached,
        )
        if dash_step is not None and dash_step[1] <= 8.0:
            normal_end = normal_step[0].path[-1] if normal_step is not None else cur
            dash_end = dash_step[0].path[-1]
            cur_goal_d = min(chebyshev_distance(cur, g) for g in approach_goals)
            normal_goal_d = min(chebyshev_distance(normal_end, g) for g in approach_goals)
            dash_goal_d = min(chebyshev_distance(dash_end, g) for g in approach_goals)
            # Only Dash if it closes >= 2 squares beyond normal walk (or enters goal!),
            # avoiding wasted Dashes when bottlenecked in a choked hallway.
            gained_over_normal = normal_goal_d - dash_goal_d
            if (dash_end in approach_goals or gained_over_normal >= 2) and dash_goal_d < cur_goal_d:
                if _spend_ai_dash(session, ctx, hunter):
                    _record_move(session, ctx, hunter, dash_step[0])
                    _try_post_action_nimble_escape(
                        session, ctx, hunter, block, heroes,
                        blocked=blocked, no_stand=no_stand, difficult=difficult, hazards=hazards,
                        prefer_disengage_retreat=False,
                    )
                    return

    # Case F: Bottlenecked / walled off / hazard-choked -> advance safely (if helpful) and Dodge!
    if normal_step is not None and normal_step[1] <= 8.0:
        _record_move(session, ctx, hunter, normal_step[0])
    elif in_hazard:
        # Step out of hazard even when bottlenecked
        safe = [
            (tile, res) for tile, (res, hz) in reached.items()
            if tile != cur and hz <= _EPS and footprint_hazard_at(tile, hunter.footprint_w, hunter.footprint_h, hazards) <= _EPS
        ]
        if safe:
            _tile, best_res = min(safe, key=lambda item: (item[1].cost, item[0]))
            _record_move(session, ctx, hunter, best_res)

    _spend_ai_dodge(session, hunter)
    # Goblins that Dodged behind cover can still Nimble Escape Hide as Bonus Action!
    _try_post_action_nimble_escape(
        session, ctx, hunter, block, heroes,
        blocked=blocked, no_stand=no_stand, difficult=difficult, hazards=hazards,
        prefer_disengage_retreat=False,
    )


def _plan_approach_path(
    session: Any,
    hunter: Unit,
    goals: set[tuple[int, int]],
    *,
    budget: float,
    blocked: set[tuple[int, int]],
    no_stand: set[tuple[int, int]],
    difficult: set[tuple[int, int]],
    hazards: dict[tuple[int, int], float],
    reached: dict[tuple[int, int], tuple[PathResult, float]],
) -> tuple[PathResult, float] | None:
    if not goals or budget <= _EPS:
        return None
    fw = max(1, int(getattr(hunter, "footprint_w", 1) or 1))
    fh = max(1, int(getattr(hunter, "footprint_h", 1) or 1))
    start = (hunter.position.x, hunter.position.y)

    if getattr(session, "botanical_context", None) is not None:
        # In measured botanical arenas, pick from legal botanical paths
        in_goals = [(t, r, h) for t, (r, h) in reached.items() if t in goals and t != start]
        if in_goals:
            _t, best_r, best_h = min(in_goals, key=lambda item: (round(item[2], 4), round(item[1].cost, 4), item[0]))
            return best_r, best_h
        candidates = [
            (
                min(chebyshev_distance(t, g) for g in goals),
                round(h, 4),
                round(r.cost, 4),
                t,
                r,
                h,
            )
            for t, (r, h) in reached.items()
            if t != start
        ]
        if not candidates:
            return None
        best = min(candidates)
        cur_d = min(chebyshev_distance(start, g) for g in goals)
        if best[0] >= cur_d:
            return None
        return best[4], best[5]

    from game_movement import movement_grid_for_unit

    move_grid = movement_grid_for_unit(session, hunter)

    def _extra_step(a: tuple[int, int], b: tuple[int, int]) -> float:
        extra = 0.0
        if hasattr(session, "_wave_b_gust_extra_cost"):
            extra += float(session._wave_b_gust_extra_cost(a, b))
        if hasattr(session, "_c5_l4_l6_thorns_extra_cost"):
            extra += float(session._c5_l4_l6_thorns_extra_cost(hunter, a, b))
        return extra

    return hazard_aware_path_toward(
        move_grid,
        start,
        goals,
        blocked,
        budget,
        difficult=difficult,
        no_stand=no_stand,
        hazards=hazards,
        footprint=(fw, fh),
        extra_step_cost_fn=_extra_step,
        reached=reached,
    )
