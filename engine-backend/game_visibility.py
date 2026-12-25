"""Accepted E7 adaptation: shared sight, persistent terrain, discovery stops.

Vision/Heavily Obscured: rules/SRD_CC_v5.2.pdf; NOTICE. Tactical knowledge is
arena-local and independent of adventure locations. No invented sight radius.

Zero top-level runtime imports from `game` or `game_*` mixins.
"""
from __future__ import annotations

from collections.abc import Iterable
from functools import lru_cache

from los import has_los, occluder_cells
from models import Unit
from srd.hide import concealed_from_player, observer_can_see, would_have_los


@lru_cache(maxsize=2048)
def sight_cells(width, height, origin, blockers, fog, blindsight):
    return frozenset(
        (x, y)
        for x in range(width)
        for y in range(height)
        if (x, y) == origin
        or (
            has_los(origin, (x, y), set(blockers))
            and (blindsight or (not fog or has_los(origin, (x, y), set(fog))))
        )
    )


def has_clear_ray(
    observer: Unit,
    target: Unit,
    units: Iterable[Unit],
    *,
    botanical_context=None,
) -> bool:
    """True when line-of-sight / clear-path ray is unobstructed between observer and target."""
    return would_have_los(
        observer, target, units, botanical_context=botanical_context
    )


def observer_sees_target(
    observer: Unit,
    target: Unit,
    units: Iterable[Unit],
    *,
    botanical_context=None,
    check_los: bool = True,
) -> bool:
    """Shared sight predicate combining condition/concealment visibility and clear ray LOS."""
    roster = units if isinstance(units, (list, tuple)) else list(units)
    if not observer_can_see(
        observer, target, roster, botanical_context=botanical_context
    ):
        return False
    if not check_los or botanical_context is not None:
        return True
    return has_los(
        (observer.position.x, observer.position.y),
        (target.position.x, target.position.y),
        occluder_cells(roster, observer.id, target.id),
    )


def is_unit_concealed(
    unit: Unit,
    units: Iterable[Unit],
    *,
    botanical_context=None,
) -> bool:
    """Return whether the player camera must conceal this unit."""
    return concealed_from_player(
        unit, units, botanical_context=botanical_context
    )


def is_unit_visible_in_state(session, unit: Unit) -> bool:
    """Return whether a unit belongs in the projected GameState.units list."""
    return (
        session.visible_cells is None
        or unit.id in session.visible_unit_ids
        or (
            unit.controller == "scenery"
            and bool(set(unit.occupied_cells()) & session.discovered_cells)
        )
    )


def is_target_visible_to_party(session, unit_id: str) -> bool:
    """Return whether a unit ID is currently visible to the player party."""
    return unit_id in session.visible_unit_ids


def compute_visibility(session) -> tuple[set[tuple[int, int]] | None, set[str]]:
    """Compute party-shared visible cells and visible unit IDs for a combat session."""
    session._refresh_area_projection()
    if not session.initiative_order and not session.deployment_pending:
        return None, set(session.units)
    roster = list(session.units.values())
    heroes = [
        u
        for u in roster
        if u.controller == "player"
        and u.hp > 0
        and not set(u.conditions) & {"blinded", "unconscious"}
    ]
    cells: set[tuple[int, int]] = set()
    seen = {u.id for u in roster if u.controller == "player"}
    from game_botanical_foreign_fog import visibility_fog_observation
    from srd.spells_l4_l6.mislead import mislead_observer

    # Spell Descriptions → Mislead, rules/SRD_CC_v5.2.pdf p. 150.
    # The double observes without becoming a target, blocker or attack origin.
    heroes += [view for hero in heroes if (view := mislead_observer(hero)) is not None]

    with visibility_fog_observation(session, roster):
        for hero in heroes:
            blockers = frozenset(occluder_cells(roster, hero.id, ""))
            cells.update(
                sight_cells(
                    session.grid.width,
                    session.grid.height,
                    (hero.position.x, hero.position.y),
                    blockers,
                    frozenset(hero.obscured_cells),
                    "blindsight" in hero.senses,
                )
                - hero.unlit_cells
            )
            for unit in roster:
                if unit.id in seen and all(
                    cell in cells for cell in unit.occupied_cells()
                ):
                    continue
                if observer_sees_target(
                    hero,
                    unit,
                    roster,
                    botanical_context=session.botanical_context,
                ):
                    seen.add(unit.id)
                    cells.update(unit.occupied_cells())
    return cells, seen


def refresh_visibility(session) -> None:
    """Update cached visibility fields and persistent discovered terrain."""
    cells, seen = session._visibility()
    session.visible_cells = cells
    session.visible_unit_ids = seen
    if cells is not None:
        session.discovered_cells.update(cells)


def discovery_path(session, actor: Unit, path, facings):
    """Clip a ground walk at the first step that reveals an undiscovered enemy."""
    if actor.controller != "player" or not session.initiative_order:
        return path, facings
    from models import Vec3

    _, known = session._visibility()
    undiscovered_enemies = {
        unit.id
        for unit in session.units.values()
        if unit.controller == "ai" and not unit.dead and unit.id not in known
    }
    if not undiscovered_enemies:
        return path, facings

    original = actor.position
    try:
        for index, (x, y) in enumerate(path[1:], 1):
            actor.position = Vec3(x=x, y=y, z=original.z)
            _, seen = session._visibility()
            if undiscovered_enemies.intersection(seen):
                session._push_log(
                    "check",
                    actor=actor.name,
                    text=f"{actor.name} stops after spotting an enemy.",
                )
                return path[: index + 1], facings[:index]
    finally:
        actor.position = original
    return path, facings


class VisibilityMixin:
    def _visibility(self):
        quiet = getattr(self, "_quiet_visibility", None)
        if quiet is not None:
            result = quiet()
            if result is not None:
                return result
        return compute_visibility(self)

    def _refresh_visibility(self):
        refresh_visibility(self)

    def _discovery_path(self, actor, path, facings):
        support_discovery = getattr(self, "_support_discovery_path", None)
        if support_discovery is not None:
            result = support_discovery(actor, path, facings)
            if result is not None:
                return result
        return discovery_path(self, actor, path, facings)
