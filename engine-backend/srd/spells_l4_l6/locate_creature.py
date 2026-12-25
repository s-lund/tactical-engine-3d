"""Locate Creature (Level 4 Divination) — pure SRD 5.2 specification and tracking math.

Canonical source: Spell Descriptions -> Locate Creature (p. 145),
rules/SRD_CC_v5.2.pdf (SRD 5.2); attribution in repo-root NOTICE.
"""
from __future__ import annotations

from dataclasses import dataclass
import math
from typing import Any, Iterable

from srd.c5_l4_l6_spells import SpellSpec

LOCATE_CREATURE_RANGE_FEET = 1000
LOCATE_CREATURE_RANGE_SQUARES = LOCATE_CREATURE_RANGE_FEET // 5  # 200 squares
LOCATE_CREATURE_DURATION_ROUNDS = 600  # Concentration, up to 1 hour

# SRD p. 145: "If the creature you described or named is in a different form,
# such as under the effects of a Flesh to Stone or Polymorph spell, this spell
# doesn't locate the creature."
CHANGED_FORM_CONDITIONS: frozenset[str] = frozenset({
    "polymorphed",
    "petrified",
    "wild_shape",
    "shapechanged",
})

SPELL_SPEC = SpellSpec(
    id="locate_creature",
    name="Locate Creature",
    level=4,
    school="divination",
    srd_page=145,
    casting_time="Action",
    range_feet=0,
    components="V, S, M",
    material_cost_gp=0,
    material_consumed=False,
    concentration=True,
    duration_rounds=LOCATE_CREATURE_DURATION_ROUNDS,
    save_ability=None,
    damage_dice="",
    damage_type="",
    upcast_scaling="",
    exploration_consumer=True,
    combat_mode="self_buff",
)

CLASS_LIST_ENTRIES: dict[str, dict[str, Any]] = {
    "locate_creature": {
        "name": "Locate Creature",
        "level": 4,
        "school": "divination",
        "classes": ["bard", "cleric", "druid", "paladin", "ranger", "wizard"],
    },
}

EXPLORATION_IDS: frozenset[str] = frozenset({"locate_creature"})
CHOICE_IDS: frozenset[str] = frozenset({"locate_creature"})


@dataclass(frozen=True)
class LocateCreatureCue:
    found: bool
    reason: str
    target_id: str | None = None
    target_label: str | None = None
    direction: str | None = None
    distance_feet: int | None = None
    movement_direction: str | None = None


def compass_direction(dx: float, dy: float) -> str:
    """Map grid delta (dx east+, dy south+) to one of 8 compass directions or 'here'."""
    if abs(dx) < 1e-6 and abs(dy) < 1e-6:
        return "here"
    angle = math.degrees(math.atan2(dy, dx))
    # 0 = east, 90 = south, -90 = north, +-180 = west
    sectors = (
        "east", "southeast", "south", "southwest",
        "west", "northwest", "north", "northeast",
    )
    idx = int(round(angle / 45.0)) % 8
    return sectors[idx]


def is_in_different_form(unit: Any) -> bool:
    """True when the creature is in a different form (Polymorph, Petrified, Wild Shape, etc.)."""
    conditions = set(getattr(unit, "conditions", ()) or ())
    if conditions & CHANGED_FORM_CONDITIONS:
        return True
    if getattr(unit, "wild_shape_backup", None):
        return True
    return False


def _line_cells(a: tuple[int, int], b: tuple[int, int]) -> list[tuple[int, int]]:
    """Integer grid cells along the direct line from `a` to `b` (inclusive)."""
    x0, y0 = a
    x1, y1 = b
    steps = max(abs(x1 - x0), abs(y1 - y0))
    if steps == 0:
        return [a]
    cells: list[tuple[int, int]] = []
    for i in range(steps + 1):
        t = i / steps
        cell = (int(round(x0 + (x1 - x0) * t)), int(round(y0 + (y1 - y0) * t)))
        if not cells or cells[-1] != cell:
            cells.append(cell)
    return cells


def lead_blocks_direct_path(
    origin: tuple[int, int],
    target: tuple[int, int],
    lead_cells: Iterable[tuple[int, int]],
) -> bool:
    """SRD p. 145: any thickness of lead on the direct path blocks Locate Creature."""
    lead = set(lead_cells)
    if not lead:
        return False
    return any(cell in lead for cell in _line_cells(origin, target))


def evaluate_locate_creature(
    origin: tuple[int, int],
    candidates: Iterable[Any],
    *,
    mode: str,
    query: str,
    lead_cells: Iterable[tuple[int, int]] = (),
    previous_positions: dict[str, tuple[int, int]] | None = None,
    caster_id: str | None = None,
) -> LocateCreatureCue:
    """Evaluate Locate Creature against candidate units without leaking unrelated hidden units."""
    lead = set(lead_cells)
    prev = previous_positions or {}
    q = query.strip().lower()
    matched: list[tuple[float, Any]] = []
    blocked_by_form = False
    blocked_by_lead = False
    out_of_range = False

    for unit in candidates:
        if getattr(unit, "id", None) == caster_id:
            continue
        if getattr(unit, "dead", False) or getattr(unit, "hp", 1) <= 0:
            continue
        if getattr(unit, "controller", "") == "scenery":
            continue
        if mode == "specific":
            uid = str(getattr(unit, "id", "")).lower()
            uname = str(getattr(unit, "name", "")).lower()
            if q not in {uid, uname}:
                continue
        elif mode == "kind":
            ukind = str(getattr(unit, "kind", "")).lower()
            utype = str(getattr(unit, "creature_type", "")).lower()
            ukit = str(getattr(unit, "class_kit", "")).lower()
            if q not in {ukind, utype, ukit}:
                continue
        else:
            raise ValueError(f"Unsupported Locate Creature mode: {mode!r}.")

        pos = (int(unit.position.x), int(unit.position.y))
        dist_ft = math.hypot(pos[0] - origin[0], pos[1] - origin[1]) * 5.0
        if dist_ft > LOCATE_CREATURE_RANGE_FEET + 1e-6:
            out_of_range = True
            continue
        if is_in_different_form(unit):
            blocked_by_form = True
            continue
        if lead_blocks_direct_path(origin, pos, lead):
            blocked_by_lead = True
            continue
        matched.append((dist_ft, unit))

    if not matched:
        if blocked_by_lead:
            return LocateCreatureCue(found=False, reason="blocked_by_lead")
        if blocked_by_form:
            return LocateCreatureCue(found=False, reason="different_form")
        if out_of_range:
            return LocateCreatureCue(found=False, reason="out_of_range")
        return LocateCreatureCue(found=False, reason="not_found")

    matched.sort(key=lambda item: (round(item[0], 6), str(getattr(item[1], "id", ""))))
    dist_ft, target = matched[0]
    tpos = (int(target.position.x), int(target.position.y))
    direction = compass_direction(tpos[0] - origin[0], tpos[1] - origin[1])
    move_dir: str | None = None
    if target.id in prev and prev[target.id] != tpos:
        ppos = prev[target.id]
        move_dir = compass_direction(tpos[0] - ppos[0], tpos[1] - ppos[1])
    return LocateCreatureCue(
        found=True,
        reason="located",
        target_id=target.id,
        target_label=getattr(target, "name", target.id),
        direction=direction,
        distance_feet=int(round(dist_ft)),
        movement_direction=move_dir,
    )


def install_abilities(abilities: dict[str, Any], definition: Any) -> None:
    """Register Locate Creature in the shared ability catalog."""
    abilities["locate_creature"] = definition(
        id="locate_creature",
        label="Locate Creature",
        kind="spell",
        cost="action",
        slot_level=4,
        concentration=True,
        duration_rounds=LOCATE_CREATURE_DURATION_ROUNDS,
        range_feet=0,
        touch=False,
        max_targets=0,
        target_filter="self",
        multi_confirm=False,
        icon="locate_creature",
        delivery="buff",
        requires_los=False,
        requires_seen=False,
        description=(
            "Action. Concentration, up to 1 hour (SRD 5.2 p. 145). Sense the direction "
            "(and direction of movement) to a familiar specific creature or nearest "
            "seen kind within 1,000 feet. Blocked by a different form or any thickness of lead."
        ),
    )
