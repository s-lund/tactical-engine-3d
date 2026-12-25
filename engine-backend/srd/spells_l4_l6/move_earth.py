"""Spell Descriptions → Move Earth, rules/SRD_CC_v5.2.pdf p. 151.

Grid coordinates are in squares. Changes and cumulative relief are in feet.
Only completed plans become part of the location's terrain history.
"""
from __future__ import annotations

from typing import Any

from srd.c5_l4_l6_spells import SpellSpec

MOVE_EARTH_ID = "move_earth"
FOLLOWUP_ID = "move_earth_next"
DURATION_ROUNDS = 1200
STEP_ROUNDS = 100
PRESETS = ("raise", "lower", "trench", "wall", "pillar", "level")
EARTH = frozenset({"dirt", "sand", "clay", "open_ground"})
EXPLORATION_IDS = (MOVE_EARTH_ID,)
FOLLOWUP_IDS = (FOLLOWUP_ID,)
AREA_IDS = CHOICE_IDS = (MOVE_EARTH_ID, FOLLOWUP_ID)
SPELL_SPEC = SpellSpec(
    MOVE_EARTH_ID, "Move Earth", 6, "transmutation", 151, "Action", 120,
    "V, S, M", 0, False, True, DURATION_ROUNDS, None, "", "", "", True, "terrain_reshape",
)
CLASS_LIST_ENTRIES = {
    MOVE_EARTH_ID: {"name": "Move Earth", "level": 6, "school": "transmutation",
                    "classes": ["druid", "sorcerer", "wizard"]}
}


def install_abilities(abilities, definition):
    for key in AREA_IDS:
        initial = key == MOVE_EARTH_ID
        abilities[key] = definition(
            id=key, label="Move Earth" if initial else "Reshape Another Area",
            kind="spell", cost="action" if initial else "free",
            slot_level=6 if initial else 0, concentration=initial,
            duration_rounds=DURATION_ROUNDS if initial else 0, range_feet=120,
            touch=False, max_targets=1, target_filter="area", multi_confirm=False,
            icon=MOVE_EARTH_ID, delivery="buff", requires_los=False,
            description="Choose a patch of earth. Each change takes 10 minutes of concentration. Stone stays intact.",
        )


def granted_followups(unit):
    if (unit.concentrating_ability == MOVE_EARTH_ID
            and 0 < unit.concentration_rounds_left < DURATION_ROUNDS
            and unit.concentration_rounds_left % STEP_ROUNDS == 0
            and MOVE_EARTH_ID not in unit.spell_modifiers):
        return FOLLOWUP_IDS
    return ()


def make_plan(x: int, y: int, preset: str, side: int = 4, *, delta: int | None = None) -> dict:
    """Build a bounded square with an optional narrower worked footprint."""
    if preset not in PRESETS or type(side) is not int or not 2 <= side <= 8:
        raise ValueError("Choose a terrain shape within 40 feet per side.")
    limit = (side * 5) // 2
    sign = -1 if preset in ("lower", "trench") else 1
    if delta is None:
        delta = sign * (side // 2 * 5) if preset != "level" else 0
    if (type(delta) is not int or abs(delta) > limit
            or (delta != 0 if preset == "level" else sign * delta <= 0)):
        raise ValueError("Elevation change must fit the shape and half the area's width.")
    width = 1 if preset == "pillar" else side
    depth = 1 if preset in ("pillar", "trench", "wall") else side
    return dict(x=x, y=y, preset=preset, side=side, delta=delta,
                tiles=[[i, j] for i in range(x, x + width) for j in range(y, y + depth)])


def _movable(session, cell):
    material = getattr(session, "move_earth_materials", {}).get(
        cell, getattr(session, "move_earth_surface", "")
    )
    return (material in EARTH and cell not in session.void_tiles
            and cell not in getattr(session.grid, "walls", ())
            and cell not in session.water_tiles)


def plan_change(session, caster, x: int, y: int, preset: str, side: int = 4) -> dict:
    plan = make_plan(x, y, preset, side)
    if x < 0 or y < 0 or x + side > session.grid.width or y + side > session.grid.height:
        raise ValueError("Keep the whole area inside the map.")
    pos = caster.position
    if max(abs(x - pos.x), abs(y - pos.y), abs(x + side - 1 - pos.x),
           abs(y + side - 1 - pos.y)) > 24:
        raise ValueError("Choose ground within 120 feet.")
    if not _movable(session, (x, y)):
        raise ValueError("Choose dirt, sand or clay.")
    plan["tiles"] = [tile for tile in plan["tiles"] if _movable(session, tuple(tile))]
    return plan


def complete_change(session: Any, plan: dict) -> None:
    """Apply one completed step or replay it on a fresh arena, preserving native layers."""
    shape = make_plan(plan["x"], plan["y"], plan["preset"], plan["side"], delta=plan["delta"])
    allowed = {tuple(t) for t in shape["tiles"]}
    cells = {tuple(t) for t in plan["tiles"]}
    if not cells or not cells <= allowed:
        raise ValueError("Invalid earth footprint.")
    heights = session.move_earth_heights
    shifts = {}
    for cell in cells:
        if not _movable(session, cell):
            continue
        old = heights.get(cell, 0)
        if plan["preset"] == "level":
            limit = plan["side"] * 5 // 2
            change = max(-limit, min(limit, -old))
        else:
            change = plan["delta"]
        shifts[cell] = change
        heights[cell] = old + change
        base_high, base_rough = session.move_earth_base.setdefault(
            cell, (cell in session.elevation_tiles, cell in session.difficult_terrain)
        )
        for layer, active in (
            (session.elevation_tiles, heights[cell] > 0 or (not heights[cell] and base_high)),
            (session.difficult_terrain, bool(heights[cell]) or base_rough),
        ):
            if active:
                layer.add(cell)
            else:
                layer.discard(cell)
    # Scenery moves with its footing. Never move or damage a creature.
    for prop in list(session.units.values()):
        if prop.controller != "scenery":
            continue
        support = [shifts.get(cell, 0) for cell in prop.occupied_cells()]
        if not any(support):
            continue
        if prop.id in session.move_earth_unstable and (min(support) < 0 or min(support) != max(support)):
            session.units.pop(prop.id)
            session.difficult_terrain.update(prop.occupied_cells())
        else:
            prop.position.z += shifts.get((prop.position.x, prop.position.y), 0)
    session.move_earth_changes.append(plan)
