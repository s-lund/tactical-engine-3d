"""Shared resolution helpers for Level 7–9 SRD 5.2 spells.

Canonical rules: Spell Descriptions (pp. 108–175), rules/SRD_CC_v5.2.pdf;
verbatim CC-BY-4.0 attribution in repo-root NOTICE.
"""
from __future__ import annotations

import math
from typing import Any

from combat import chebyshev_distance
from los import has_los, occluder_cells
from models import CombatTargetResult, ImpactSpec, Unit, Vec2, Vec3
from srd.abilities import unit_spell_save_dc
from srd.c5_l3_spells import sphere_cells
from srd.dice import Dice
from srd.saves import resolve_save
from srd.spells_l7_l9.catalog import PRISMATIC_LAYERS
from srd.status import damage_after_traits, remove_status, sync_status


def min_cell_dist(u1: Unit, u2: Unit) -> int:
    return min(
        chebyshev_distance(c1, c2)
        for c1 in u1.occupied_cells()
        for c2 in u2.occupied_cells()
    )


def cell_dist_to_unit(cell: tuple[int, int], unit: Unit) -> int:
    return min(chebyshev_distance(cell, c) for c in unit.occupied_cells())


def living_combatants(session: Any) -> list[Unit]:
    return [
        u for u in session.units.values()
        if u.controller in ("player", "ai") and not u.dead and u.hp > 0 and not u.surrendered
    ]


def nearest_open_cell(session: Any, origin: tuple[int, int], *, footprint: tuple[int, int] = (1, 1), exclude_ids: set[str] = frozenset(), extra_blocked: set[tuple[int, int]] = frozenset()) -> tuple[int, int] | None:
    """Nearest walkable unoccupied top-left anchor for a unit footprint."""
    fw, fh = footprint
    occ = set(session.void_tiles) | set(extra_blocked)
    for u in session.units.values():
        if u.id in exclude_ids or u.dead:
            continue
        occ.update(u.occupied_cells())
    grid = session.grid
    best: tuple[int, tuple[int, int]] | None = None
    for x in range(grid.width - fw + 1):
        for y in range(grid.height - fh + 1):
            cells = {(x + dx, y + dy) for dx in range(fw) for dy in range(fh)}
            if cells & occ:
                continue
            if not all(grid.in_bounds(cx, cy) and grid.is_walkable(cx, cy, occ) for cx, cy in cells):
                continue
            d = chebyshev_distance(origin, (x, y))
            if best is None or d < best[0]:
                best = (d, (x, y))
    return best[1] if best is not None else None


def grid_sphere_cells(center: tuple[int, int], radius_squares: int, grid: Any) -> list[tuple[int, int]]:
    """Bounded sphere cells clamped cleanly to the tactical grid."""
    capped = min(radius_squares, max(grid.width, grid.height))
    return sphere_cells(center, capped, grid)


def valid_range_origins(
    session: Any,
    caster: Unit,
    range_feet: int,
    *,
    requires_los: bool = False,
) -> list[tuple[int, int]]:
    grid = session.grid
    origin = (caster.position.x, caster.position.y)
    max_sq = max(1, range_feet // 5)
    occ = occluder_cells(session.units.values(), caster.id, "") if requires_los else set()
    out: list[tuple[int, int]] = []
    for x in range(grid.width):
        for y in range(grid.height):
            if (x, y) in session.void_tiles:
                continue
            if chebyshev_distance(origin, (x, y)) > max_sq:
                continue
            if requires_los and (x, y) != origin and not has_los(origin, (x, y), occ):
                continue
            out.append((x, y))
    return out


def spend_l7_l9_cast(session: Any, caster: Unit, ability: Any) -> int:
    """Validate and spend Action/Bonus + L7–L9 spell slot (or Wish/Scroll/Arcanum free cast)."""
    wish_dup = bool(getattr(session, "_wish_duplicating", False))
    if not wish_dup and ability.disabled_reason:
        raise ValueError(ability.disabled_reason)
    if wish_dup:
        return max(1, int(ability.slot_level or 1))

    min_rank = int(ability.slot_level or 0)
    requested = getattr(ability, "paid_slot_level", None)
    if min_rank >= 1 and caster.leveled_spell_this_turn:
        raise ValueError("You already cast a leveled spell this turn.")
    if ability.cost == "action":
        session._consume_action(caster, magic=True)
    elif ability.cost == "bonus":
        if not caster.bonus_available:
            raise ValueError("You already used your Bonus Action this turn.")
        caster.bonus_available = False

    if "greater_invisibility" not in caster.conditions and hasattr(session, "_status_break_invisibility"):
        session._status_break_invisibility(caster)
    if hasattr(session, "_break_sanctuary_if_active"):
        session._break_sanctuary_if_active(caster, reason=f"casting {ability.label}", exclude_spell=ability.id)

    if min_rank <= 0:
        return 0

    if hasattr(session, "_commit_scroll_if_active") and session._commit_scroll_if_active(caster, ability):
        return min_rank
    if requested is None or requested == min_rank:
        from srd.c5_species import consume_species_free_cast
        from srd.c5_warlock import consume_warlock_free_cast
        if consume_warlock_free_cast(caster, ability.id) or consume_species_free_cast(caster, ability.id):
            caster.leveled_spell_this_turn = True
            return min_rank
        try:
            from srd.c5_tier4 import consume_tier4_free_cast
            if consume_tier4_free_cast(caster, ability.id, rank=min_rank):
                caster.leveled_spell_this_turn = True
                return min_rank
        except ImportError:
            pass

    # Choose requested or lowest available rank >= min_rank in 1..9
    avail = [r for r in range(min_rank, 10) if int(getattr(caster, f"spell_slots_{r}", 0) or 0) > 0]
    if requested is not None:
        if requested < min_rank:
            raise ValueError(f"That spell requires at least a level {min_rank} spell slot.")
        if requested not in avail:
            raise ValueError(f"No level {requested} spell slot remaining.")
        chosen = requested
    else:
        if not avail:
            raise ValueError(f"Need a level {min_rank}+ spell slot.")
        chosen = avail[0]
    session._spend_spell_slot(caster, chosen)
    return chosen


def hurt_l7_l9(
    session: Any,
    target: Unit,
    amount: int,
    dice: Dice,
    *,
    damage_type: str = "",
    source: Unit | None = None,
    spell: str | None = None,
    components: list[tuple[int, str]] | None = None,
) -> int:
    """Apply damage respecting Mind Blank Psychic immunity, L4–L6 defenses, and Time Stop break."""
    from game_spells_l7_l9 import notify_time_stop_affect

    if source is not None and target.id != source.id:
        notify_time_stop_affect(session, source, [target])
    if components is not None:
        filtered: list[tuple[int, str]] = []
        for amt, dtype in components:
            if dtype.lower() == "psychic" and "mind_blank" in target.conditions:
                continue
            filtered.append((amt, dtype))
        if not filtered:
            return 0
        return session._l4_l6_hurt(
            target, sum(a for a, _ in filtered), dice,
            damage_type=filtered[0][1], source=source, spell=spell, components=filtered,
        )
    if damage_type.lower() == "psychic" and "mind_blank" in target.conditions:
        return 0
    return session._l4_l6_hurt(target, amount, dice, damage_type=damage_type, source=source, spell=spell)


def apply_instant_death(session: Any, caster: Unit, target: Unit, spell_id: str, label: str) -> bool:
    """Kill `target` immediately unless protected by Death Ward (p. 122). Returns True if killed."""
    from game_spells_l7_l9 import notify_time_stop_affect

    if caster is not None and target.id != caster.id:
        notify_time_stop_affect(session, caster, [target])
    if session._apply_death_ward_check(target, instant_death=True):
        return False
    target.hp = 0
    target.dead = True
    target.stable = False
    target.conditions = sorted((set(target.conditions) - {"downed", "unconscious"}) | {"dead"})
    if target.concentrating_ability:
        session._end_concentration(target.id)
    session._push_log(
        "damage",
        actor=caster.name,
        target=target.name,
        attack_name=label,
        text=f"{label} strikes {target.name} dead on the spot!",
    )
    return True


def apply_prismatic_ray(
    session: Any,
    caster: Unit,
    target: Unit,
    ray_order: int,
    save_success: bool,
    dice: Dice,
    *,
    spell_id: str,
    spell_label: str,
    dc: int,
) -> CombatTargetResult:
    """Resolve one Prismatic Ray / Layer (1=Red..7=Violet), SRD 5.2 pp. 154–156."""
    layer = PRISMATIC_LAYERS[ray_order - 1]
    name = layer["name"]
    if ray_order <= 5:
        raw = dice.roll(12, 6)
        dmg = raw // 2 if save_success else raw
        dtype = layer["damage_type"]
        dealt = hurt_l7_l9(session, target, dmg, dice, damage_type=dtype, source=caster, spell=spell_id)
        session._push_log(
            "damage", actor=caster.name, target=target.name, damage=dealt, attack_name=spell_label,
            text=f"{name} ray hits {target.name} for {dealt} {dtype.title()} damage ({'saved for half' if save_success else 'failed save'} vs DC {dc}).",
        )
        return CombatTargetResult(
            unit_id=target.id, damage=dealt, damage_type=dtype,
            outcome="hit", save_success=save_success, downed=target.hp <= 0,
        )
    if ray_order == 6:
        # Indigo: Failed Save -> Restrained, end-of-turn CON save (3 successes end, 3 failures Petrified).
        if not save_success:
            target.status_sources.append({
                "spell": "prismatic_indigo", "source": caster.id, "side": caster.controller, "slot": 7,
                "rounds": 10, "permanent": True,
                "conditions": ["restrained", "prismatic_indigo"],
            })
            target.spell_modifiers["prismatic_indigo"] = {
                "caster_id": caster.id, "dc": dc, "successes": 0, "failures": 0,
            }
            sync_status(target)
            session._push_log(
                "spell", actor=caster.name, target=target.name, attack_name=spell_label,
                text=f"Indigo ray restrains {target.name} — 3 failed CON saves vs DC {dc} will turn them to stone!",
            )
        else:
            session._push_log(
                "save", actor=caster.name, target=target.name, attack_name=spell_label,
                text=f"{target.name} dodges the Indigo ray (vs DC {dc}).",
            )
        return CombatTargetResult(unit_id=target.id, outcome="hit", save_success=save_success)

    # 7 = Violet: Failed Save -> Blinded, WIS save at start of caster's next turn or banished!
    if not save_success:
        target.status_sources.append({
            "spell": "prismatic_violet", "source": caster.id, "side": caster.controller, "slot": 7,
            "rounds": 2,
            "conditions": ["blinded", "prismatic_violet"],
        })
        target.spell_modifiers["prismatic_violet"] = {"caster_id": caster.id, "dc": dc}
        sync_status(target)
        session._push_log(
            "spell", actor=caster.name, target=target.name, attack_name=spell_label,
            text=f"Violet ray blinds {target.name} — failing a WIS save (DC {dc}) on {caster.name}'s next turn will banish them to another plane!",
        )
    else:
        session._push_log(
            "save", actor=caster.name, target=target.name, attack_name=spell_label,
            text=f"{target.name} resists the Violet ray (vs DC {dc}).",
        )
    return CombatTargetResult(unit_id=target.id, outcome="hit", save_success=save_success)


def finish_cast(session: Any, caster: Unit) -> Any:
    session._disarm()
    session._refresh_area_projection()
    session._refresh_visibility()
    session._check_combat_over()
    if not session.combat_over:
        session._recompute_reachable(caster)
    return session.to_state()


def ignite_flammables(session: Any, cells: set[tuple[int, int]]) -> None:
    """Ignite flammable scenery props and Web areas in `cells`."""
    for u in session.units.values():
        if u.controller == "scenery" and u.object_flammable and not u.object_burning:
            if set(u.occupied_cells()) & cells:
                u.object_burning = True
        for area in u.area_effects:
            if area.ability_id == "web":
                for t in area.tiles:
                    if (t.x, t.y) in cells:
                        area.burning_tiles[f"{t.x},{t.y}"] = 1
