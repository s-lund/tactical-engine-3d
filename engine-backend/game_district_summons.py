"""Strict arena summon custody and measured spawn helpers for District combat.

Canonical rules (rules/SRD_CC_v5.2.pdf; attribution in NOTICE):
- Druid -> Wild Companion (p. 43)
- Spell Descriptions -> Find Familiar (p. 130), Find Steed (pp. 130-131),
  Unseen Servant (p. 171)
- Animals -> Owl (pp. 354-355); Creature Size and Space (p. 16)

Durable party heroes live in State.party.units/records. Arena summons live only
within the active combat GameSession under separate owner-verified custody: they
never enter State.party.units, never claim object-top support, and are cleanly
retired before scene/aftermath capture while durable owner metadata
(`familiar_state`, `spell_modifiers['steed_state']`) remains on the hero.
"""
from __future__ import annotations

from collections.abc import Iterable, Mapping
from typing import TYPE_CHECKING

from models import Unit, Vec2, Vec3

if TYPE_CHECKING:
    from adventure.botanical_geometry import BotanicalArenaContext
    from adventure.botanical_scene_positions import SceneBody

ARENA_SUMMON_KINDS: frozenset[str] = frozenset({"familiar", "unseen_servant", "steed"})

# (id_prefix, expected_unit_kind, size, footprint_w, footprint_h, body_feet)
_SUMMON_SPECS: dict[str, tuple[str, str, str, int, int, int]] = {
    "familiar": ("familiar-", "familiar_owl", "tiny", 1, 1, 5),
    "unseen_servant": ("servant-", "unseen_servant", "medium", 1, 1, 5),
    "steed": ("steed:", "otherworldly_steed", "large", 2, 2, 10),
}


def is_arena_summon(unit: Unit | None) -> bool:
    """True only for the three released arena summon kinds."""
    return bool(unit is not None and unit.summon_kind in ARENA_SUMMON_KINDS)


def summon_body_feet(unit: Unit) -> int:
    """Measured vertical body height for a validated arena summon."""
    spec = _SUMMON_SPECS.get(unit.summon_kind)
    if spec is None:
        raise ValueError("district_summon_unknown_kind")
    return spec[5]


def validate_arena_summon(unit: Unit, party_ids: Iterable[str]) -> int:
    """Strictly verify arena summon custody and return its measured body_feet.

    Refuses forged/unowned player units, wrong footprints/kinds, airborne
    summon overrides, or mismatched owner identities.
    """
    if not isinstance(unit, Unit) or unit.controller != "player":
        raise ValueError("district_summon_actual_player_unit_required")
    spec = _SUMMON_SPECS.get(unit.summon_kind)
    if spec is None:
        raise ValueError("district_summon_unknown_kind")
    prefix, expected_kind, expected_size, fw, fh, body_feet = spec
    owners = set(party_ids)
    owner_id = unit.summon_owner_id
    if (
        not owner_id
        or owner_id not in owners
        or unit.id != f"{prefix}{owner_id}"
        or unit.id in owners
        or unit.kind != expected_kind
        or unit.size != expected_size
        or unit.footprint_w != fw
        or unit.footprint_h != fh
        or unit.wild_shape_backup
        or getattr(unit, "stat_block", "")
        or unit.movement_mode != "ground"
        or unit.flight_altitude_feet != 0
        or type(unit.position.z) is not int
        or unit.position.z != 0
        or any(type(v) is not int or v < 0 for v in (unit.position.x, unit.position.y))
    ):
        raise ValueError("district_summon_invalid_custody")
    return body_feet


def validate_summon_scene_body(row: SceneBody, party_ids: Iterable[str]) -> bool:
    """Check whether a serialized SceneBody row matches a closed arena summon spec.

    Used by ForcedFallEvent frame validation when a hero falls while an owned
    arena summon is present on the measured map.
    """
    owners = set(party_ids)
    if row.side != "player":
        return False
    for prefix, _, expected_size, fw, fh, body_feet in _SUMMON_SPECS.values():
        if row.id.startswith(prefix):
            owner_id = row.id[len(prefix):]
            return (
                owner_id in owners
                and row.id not in owners
                and row.size == expected_size
                and row.width == fw
                and row.height == fh
                and row.body_feet == body_feet
            )
    return False


def measured_summon_cell_legal(
    context: BotanicalArenaContext,
    units: Mapping[str, Unit],
    *,
    origin: tuple[int, int],
    footprint_w: int,
    footprint_h: int,
    body_feet: int,
    ignore_unit_ids: frozenset[str] = frozenset(),
) -> bool:
    """Check uniform measured support, ceiling, and 3D grounded-body clearance.

    Airborne units high above the floor do not block a ground summon, whereas
    walls, mixed elevations, live solid scenery, and grounded creatures do.
    """
    from adventure.botanical_flight_reach import physical_foot_height

    geometry = context.geometry
    supports = {(r.x, r.y): r.height_feet for r in geometry.surfaces}
    blocked = {(r.x, r.y) for r in geometry.blocked_cells}
    cells = {
        (origin[0] + dx, origin[1] + dy)
        for dx in range(footprint_w)
        for dy in range(footprint_h)
    }
    if cells & blocked or not cells <= supports.keys():
        return False
    heights = {supports[c] for c in cells}
    if len(heights) != 1:
        return False
    foot = heights.pop()
    if geometry.ceiling_feet is not None and foot + body_feet > geometry.ceiling_feet:
        return False
    high = foot + body_feet
    for other in units.values():
        if other.id in ignore_unit_ids:
            continue
        if other.controller == "scenery":
            if other.kind == "monster_web":
                continue
            if getattr(other, "object_damageable", False) and other.hp <= 0:
                continue
            placement = getattr(other, "measured_placement", None)
            if placement is not None:
                if not placement.solid:
                    continue
                other_low = placement.foot_feet
                other_high = placement.foot_feet + placement.body_feet
            else:
                other_low = supports.get((other.position.x, other.position.y), 0)
                other_high = other_low + 5
        else:
            if other.dead or other.hp <= 0:
                continue
            other_low = physical_foot_height(geometry, other)
            other_body = (
                summon_body_feet(other)
                if is_arena_summon(other)
                else {"giant_spider_natural": 10, "awakened_tree_natural": 15}.get(other.kind, 5)
            )
            other_high = other_low + other_body
        if cells & set(other.occupied_cells()) and max(foot, other_low) < min(high, other_high):
            return False
    return True


def filter_measured_summon_tiles(
    context: BotanicalArenaContext | None,
    units: Mapping[str, Unit],
    tiles: list[Vec2],
    *,
    footprint_w: int = 1,
    footprint_h: int = 1,
    body_feet: int = 5,
    ignore_unit_ids: frozenset[str] = frozenset(),
) -> list[Vec2]:
    if context is None:
        return tiles
    return [
        t for t in tiles
        if measured_summon_cell_legal(
            context,
            units,
            origin=(t.x, t.y),
            footprint_w=footprint_w,
            footprint_h=footprint_h,
            body_feet=body_feet,
            ignore_unit_ids=ignore_unit_ids,
        )
    ]


def retire_arena_summons(game) -> list[str]:
    """Cleanly remove active arena summons before District aftermath capture.

    Preserves durable owner metadata (`familiar_state`, `steed_state`) on the
    surviving durable party heroes while clearing summon-sourced combat statuses
    and removing ephemeral summon units from `game.units` and `initiative_order`.
    """
    from srd.status import remove_status, sync_status

    removed: list[str] = []
    summons = [u for u in list(game.units.values()) if is_arena_summon(u)]
    if not summons:
        return removed
    summon_ids = {u.id for u in summons}
    for summon in summons:
        game._end_concentration(summon.id)
        for other in game.units.values():
            remove_status(other, spell="familiar_help", source=summon.id)
            remove_status(other, spell="steed_fell_glare", source=summon.id)
            sync_status(other)
        if summon.id in game.initiative_order:
            game.initiative_order = [uid for uid in game.initiative_order if uid != summon.id]
            game.initiative_counts.pop(summon.id, None)
            game.initiative_rolls.pop(summon.id, None)
        game.units.pop(summon.id, None)
        removed.append(summon.id)
    for unit in game.units.values():
        if unit.concentration_target_ids:
            remaining = [tid for tid in unit.concentration_target_ids if tid not in summon_ids]
            if len(remaining) != len(unit.concentration_target_ids):
                unit.concentration_target_ids = remaining
                if not remaining:
                    game._end_concentration(unit.id)
    if game.selected_unit_id in summon_ids:
        game.selected_unit_id = None
    if game.active_unit_id in summon_ids:
        game.active_unit_id = None
    return removed
