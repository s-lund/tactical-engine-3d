"""Guards and Wards (Level 6 Abjuration) SRD 5.2 specification and validators (TKT-103).

Source: Spell Descriptions → Guards and Wards, rules/SRD_CC_v5.2.pdf, pp. 137–138;
Longer Casting Times, p. 105. See NOTICE.
"""
from __future__ import annotations

from collections import deque
from typing import Any, Iterable

from srd.c5_l4_l6_spells import SpellSpec

SPELL_ID = "guards_and_wards"

MAX_FLOOR_SQ_FEET = 2500
MAX_HEIGHT_FEET = 20
MAX_ILLUSORY_DOORS = 10
MAX_5FT_SQUARES = 100
MAX_10FT_SQUARES = 25
CAST_DURATION_ROUNDS = 600  # 1 hour (10 rounds/min * 60 min)
WARD_DURATION_ROUNDS = 14400  # 24 hours
REGROW_ROUNDS = 100  # 10 minutes for destroyed stair webs / dispersed Stinking Cloud
PERMANENCE_DAYS = 365
MIN_SILVER_ROD_GP = 10

LEGAL_SHAPES: tuple[str, ...] = ("square_50", "squares_5ft", "squares_10ft")
LAYER_NAMES: tuple[str, ...] = ("corridors", "doors", "stairs", "other_effect")
EXTRA_EFFECT_LIMITS: dict[str, int] = {
    "dancing_lights": 4,
    "magic_mouth": 2,
    "stinking_cloud": 2,
    "gust_of_wind": 1,
    "suggestion": 1,
}

SPELL_SPEC = SpellSpec(
    id=SPELL_ID,
    name="Guards and Wards",
    level=6,
    school="abjuration",
    srd_page=137,
    casting_time="1 hour",
    range_feet=0,
    components="V, S, M (a silver rod worth 10+ GP)",
    material_cost_gp=MIN_SILVER_ROD_GP,
    material_consumed=False,
    concentration=False,
    duration_rounds=WARD_DURATION_ROUNDS,
    save_ability="",
    damage_dice="",
    damage_type="",
    upcast_scaling="",
    exploration_consumer=True,
    combat_mode="restricted",
)

CLASS_LIST_ENTRIES: dict[str, dict[str, Any]] = {
    SPELL_ID: {
        "name": SPELL_SPEC.name,
        "level": 6,
        "school": "abjuration",
        "classes": ["bard", "wizard"],
    },
}

EXPLORATION_IDS: frozenset[str] = frozenset({SPELL_ID})
ICON_IDS: tuple[str, ...] = (SPELL_ID,)


def is_contiguous(coords: set[tuple[int, int]]) -> bool:
    """Return True iff `coords` is non-empty and 4-connected."""
    if not coords:
        return False
    start = next(iter(coords))
    visited = {start}
    queue: deque[tuple[int, int]] = deque([start])
    while queue:
        x, y = queue.popleft()
        for nx, ny in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
            if (nx, ny) in coords and (nx, ny) not in visited:
                visited.add((nx, ny))
                queue.append((nx, ny))
    return len(visited) == len(coords)


def validate_guards_and_wards_shape(
    *,
    shape: str = "square_50",
    tiles: Iterable[tuple[int, int]] | None = None,
    height_feet: int = MAX_HEIGHT_FEET,
    origin: tuple[int, int] = (0, 0),
) -> list[tuple[int, int]]:
    """Validate legal shape and height per SRD 5.2 p. 137 and return normalized 5-ft floor tiles."""
    shape_norm = str(shape).strip().lower()
    if shape_norm not in LEGAL_SHAPES:
        raise ValueError(f"Unsupported Guards and Wards shape: {shape!r} (expected one of {LEGAL_SHAPES}).")
    if height_feet <= 0 or height_feet > MAX_HEIGHT_FEET:
        raise ValueError(
            f"Guards and Wards height must be between 1 and {MAX_HEIGHT_FEET} feet (SRD p. 137)."
        )

    if shape_norm == "square_50":
        if tiles is None:
            ox, oy = origin
            return [(ox + dx, oy + dy) for dx in range(10) for dy in range(10)]
        norm = sorted({(int(x), int(y)) for x, y in tiles})
        if not norm:
            raise ValueError("Guards and Wards square_50 requires floor tiles.")
        xs = [x for x, _ in norm]
        ys = [y for _, y in norm]
        w = max(xs) - min(xs) + 1
        h = max(ys) - min(ys) + 1
        if w != 10 or h != 10 or len(norm) != 100:
            raise ValueError("Guards and Wards square_50 must form one 50-foot square (10x10 5-ft tiles).")
        return norm

    if shape_norm == "squares_5ft":
        if tiles is None:
            ox, oy = origin
            return [(ox + dx, oy) for dx in range(10)]
        norm_set = {(int(x), int(y)) for x, y in tiles}
        if not norm_set or len(norm_set) > MAX_5FT_SQUARES:
            raise ValueError(
                f"Guards and Wards squares_5ft requires 1..{MAX_5FT_SQUARES} squares (<= {MAX_FLOOR_SQ_FEET} sq ft)."
            )
        if not is_contiguous(norm_set):
            raise ValueError("Guards and Wards 5-foot squares must be contiguous (SRD p. 137).")
        return sorted(norm_set)

    # squares_10ft: input coordinates are 10-foot block indices; each expands to a 2x2 of 5-ft tiles.
    if tiles is None:
        blocks = {(0, 0), (1, 0), (2, 0)}
    else:
        blocks = {(int(x), int(y)) for x, y in tiles}
    if not blocks or len(blocks) > MAX_10FT_SQUARES:
        raise ValueError(
            f"Guards and Wards squares_10ft requires 1..{MAX_10FT_SQUARES} 10-foot squares (<= {MAX_FLOOR_SQ_FEET} sq ft)."
        )
    if not is_contiguous(blocks):
        raise ValueError("Guards and Wards 10-foot squares must be contiguous (SRD p. 137).")
    expanded: set[tuple[int, int]] = set()
    for bx, by in blocks:
        for dx in (0, 1):
            for dy in (0, 1):
                expanded.add((bx * 2 + dx, by * 2 + dy))
    return sorted(expanded)


def validate_guards_and_wards_params(
    *,
    shape: str = "square_50",
    tiles: Iterable[tuple[int, int]] | None = None,
    height_feet: int = MAX_HEIGHT_FEET,
    illusory_doors: Iterable[str] | None = None,
    other_effect: str = "dancing_lights",
    other_effect_locations: Iterable[Any] | None = None,
    origin: tuple[int, int] = (0, 0),
) -> dict[str, Any]:
    """Validate all cast parameters before spending slots or advancing the world clock."""
    floor_tiles = validate_guards_and_wards_shape(
        shape=shape,
        tiles=tiles,
        height_feet=height_feet,
        origin=origin,
    )
    floor_sq_feet = len(floor_tiles) * 25
    if floor_sq_feet > MAX_FLOOR_SQ_FEET:
        raise ValueError(f"Guards and Wards protects at most {MAX_FLOOR_SQ_FEET} square feet (SRD p. 137).")

    ill_doors = [str(d) for d in (illusory_doors or [])]
    if len(ill_doors) > MAX_ILLUSORY_DOORS:
        raise ValueError(
            f"Guards and Wards can disguise at most {MAX_ILLUSORY_DOORS} doors with illusions (SRD p. 138)."
        )

    effect_norm = str(other_effect).strip().lower()
    if effect_norm not in EXTRA_EFFECT_LIMITS:
        raise ValueError(
            f"Unsupported Guards and Wards extra effect: {other_effect!r} "
            f"(expected one of {tuple(EXTRA_EFFECT_LIMITS)})."
        )
    max_locs = EXTRA_EFFECT_LIMITS[effect_norm]
    locs = list(other_effect_locations) if other_effect_locations is not None else []
    if len(locs) > max_locs:
        raise ValueError(
            f"Guards and Wards extra effect {effect_norm!r} allows at most {max_locs} location(s) (SRD p. 138)."
        )

    return {
        "shape": str(shape).strip().lower(),
        "tiles": floor_tiles,
        "floor_sq_feet": floor_sq_feet,
        "height_feet": int(height_feet),
        "illusory_doors": ill_doors,
        "other_effect": effect_norm,
        "other_effect_locations": locs,
    }


def point_in_ward(
    tiles: set[tuple[int, int]],
    *,
    x: int,
    y: int,
    altitude_feet: float = 0.0,
    height_feet: int = MAX_HEIGHT_FEET,
) -> bool:
    """Return True if (x, y, altitude_feet) lies inside the warded volume (0..height_feet <= 20 ft)."""
    if altitude_feet < 0.0 or altitude_feet > float(height_feet):
        return False
    return (int(x), int(y)) in tiles


def within_password_range(tiles: set[tuple[int, int]], *, x: int, y: int) -> bool:
    """Password must be spoken aloud within 5 feet (1 grid square) of the warded area (SRD p. 137)."""
    px, py = int(x), int(y)
    return any(max(abs(px - tx), abs(py - ty)) <= 1 for tx, ty in tiles)


def install_abilities(abilities: dict[str, Any], definition: Any) -> None:
    """Register combat-restricted ability entry for auto-discovery."""
    abilities[SPELL_ID] = definition(
        id=SPELL_ID,
        label=SPELL_SPEC.name,
        kind="spell",
        cost="action",
        slot_level=6,
        concentration=False,
        duration_rounds=WARD_DURATION_ROUNDS,
        range_feet=0,
        touch=True,
        max_targets=0,
        target_filter="self",
        multi_confirm=False,
        icon=SPELL_ID,
        delivery="buff",
        disabled_reason="1-hour casting time (exploration cast only)",
        description=(
            "1 hour. Duration 24 hours. Ward up to 2,500 sq ft (up to 20 ft tall) with "
            "fogged corridors, Arcane Lock & illusory doors, webbed stairs, and one extra "
            "spell effect. Permanent after 365 consecutive daily casts."
        ),
    )


__all__ = [
    "CAST_DURATION_ROUNDS",
    "CLASS_LIST_ENTRIES",
    "EXPLORATION_IDS",
    "EXTRA_EFFECT_LIMITS",
    "ICON_IDS",
    "LAYER_NAMES",
    "LEGAL_SHAPES",
    "MAX_5FT_SQUARES",
    "MAX_10FT_SQUARES",
    "MAX_FLOOR_SQ_FEET",
    "MAX_HEIGHT_FEET",
    "MAX_ILLUSORY_DOORS",
    "MIN_SILVER_ROD_GP",
    "PERMANENCE_DAYS",
    "REGROW_ROUNDS",
    "SPELL_ID",
    "SPELL_SPEC",
    "WARD_DURATION_ROUNDS",
    "install_abilities",
    "is_contiguous",
    "point_in_ward",
    "validate_guards_and_wards_params",
    "validate_guards_and_wards_shape",
    "within_password_range",
]
