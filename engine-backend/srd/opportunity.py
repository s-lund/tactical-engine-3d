"""Opportunity Attacks and Disengage. rules/SRD_CC_v5.2.pdf.

Opportunity Attacks: when a seen creature leaves your reach, you may spend
your Reaction to make one melee attack. Teleport and forced movement do not
provoke. Disengage: your movement does not provoke for the rest of the turn.

This work includes material from the System Reference Document 5.2.1
(“SRD 5.2.1”) by Wizards of the Coast LLC. See repo-root NOTICE.
"""

from __future__ import annotations

from collections.abc import Iterable

from combat import chebyshev_distance, is_ranged, has_attack_damage
from models import Unit

DISENGAGE_DESCRIPTION = (
    "Spend your Action. Until the start of your next turn, your movement does not "
    "provoke Opportunity Attacks."
)


def _has_hydra_reactive_oa(unit: Unit) -> bool:
    """SRD 5.2 Hydra Reactive Heads (p. 297): extra OA Reactions equal to heads - 1."""
    if getattr(unit, "stat_block", "") != "hydra" and "hydra_living_heads" not in getattr(unit, "feature_uses", {}):
        return False
    from srd.creatures_raven import get_hydra_state

    return get_hydra_state(unit).extra_opportunity_reactions_remaining > 0


def can_make_opportunity(unit: Unit) -> bool:
    if unit.hp <= 0 or unit.surrendered or "downed" in unit.conditions:
        return False
    if unit.controller not in ("player", "ai"):
        return False
    if not unit.reaction_available and not _has_hydra_reactive_oa(unit):
        return False
    if "incapacitated" in unit.conditions or "paralyzed" in unit.conditions:
        return False
    if "no_opportunity" in unit.conditions:
        return False
    if "magic_jar_soul" in unit.conditions:
        return False  # Magic Jar p. 146: the soul in the container can't take Reactions.
    if "wind_walk" in unit.conditions:
        return False  # Wind Walk p. 174: a cloud can only Dash or begin reverting.
    if is_ranged(unit) or unit.attack_kind != "melee":
        return False
    if not has_attack_damage(unit):
        return False
    return True


def above_reach(observer: Unit, mover: Unit) -> bool:
    """Vertical altitude separation (Wind Walk p. 174 / Flying p. 182): out of melee reach vertically."""
    if observer.flight_altitude_feet <= 0 and mover.flight_altitude_feet <= 0:
        return False
    gap = abs(observer.flight_altitude_feet - mover.flight_altitude_feet)
    return gap > max(5, observer.range_feet or 5)


def leaves_reach(
    observer: Unit, from_tile: tuple[int, int], to_tile: tuple[int, int]
) -> bool:
    reach_steps = max(1, (observer.range_feet or 5) // 5)
    if observer.footprint_w <= 1 and observer.footprint_h <= 1 and reach_steps == 1:
        origin = (observer.position.x, observer.position.y)
        return (
            chebyshev_distance(from_tile, origin) == 1
            and chebyshev_distance(to_tile, origin) > 1
        )
    cells = observer.occupied_cells()
    from_dist = min(chebyshev_distance(from_tile, c) for c in cells)
    to_dist = min(chebyshev_distance(to_tile, c) for c in cells)
    return from_dist <= reach_steps and to_dist > reach_steps


def opportunity_observers(
    mover: Unit,
    from_tile: tuple[int, int],
    to_tile: tuple[int, int],
    units: Iterable[Unit],
) -> list[Unit]:
    """Observers who may OA as the mover steps from_tile -> to_tile."""
    if "disengage" in mover.conditions:
        return []
    # Animals → Owl → Flyby p. 355 & Monsters → Hippogriff → Flyby p. 295, rules/SRD_CC_v5.2.pdf.
    if mover.kind == "familiar_owl":
        return []
    from srd.creatures_ostrobard import has_flyby
    if has_flyby(mover):
        return []
    from srd.creatures_dragon_mountain import has_dragon_mountain_flyby
    if has_dragon_mountain_flyby(mover):
        return []
    from srd.wild_shape import active_form
    form = active_form(mover)
    if form is not None and form.id == 'rat':
        return []  # Animals → Rat → Agile, rules/SRD_CC_v5.2.pdf.
    found: list[Unit] = []
    for other in units:
        if other.id == mover.id:
            continue
        if other.controller == mover.controller:
            continue
        if not can_make_opportunity(other):
            continue
        from srd.hide import observer_can_see
        from srd.status import charmed_by
        if charmed_by(other, mover) or not observer_can_see(other, mover, units):
            continue
        if above_reach(other, mover):
            continue
        if leaves_reach(other, from_tile, to_tile):
            found.append(other)
    found.sort(key=lambda item: item.id)
    return found


def split_path_at_opportunity(
    mover: Unit,
    path: list[tuple[int, int]],
    units: Iterable[Unit],
) -> list[tuple[int, list[Unit]]]:
    """Return (path_index_of_from_tile, observers) for each hop that provokes.

    path_index is the index in `path` the mover occupies when the OA fires
    (still in reach).
    """
    hits: list[tuple[int, list[Unit]]] = []
    if len(path) < 2:
        return hits
    roster = list(units)
    for i in range(len(path) - 1):
        observers = opportunity_observers(mover, path[i], path[i + 1], roster)
        if observers:
            hits.append((i, observers))
    return hits
