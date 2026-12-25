"""Combat resolver and safe-ejection hooks for Passwall (TKT-90).

Spell Descriptions -> Passwall, rules/SRD_CC_v5.2.pdf, p. 151:
  - Action, Range 30 ft (6 squares), Duration 1 hour (600 rounds, non-Concentration).
  - Opens a traversable passage in wood, plaster, or stone (up to 5x8x20 ft)
    without structural instability, clearing obstruction so movement and LOS
    pass through it.
  - On expiry, safely ejects any creatures or objects still in the passage to
    the nearest unoccupied space to the cast surface (0 damage) and restores
    the original obstruction verbatim.
"""
from __future__ import annotations

from typing import TYPE_CHECKING, Any

from game_ability_dispatch import ResolverEntry
from models import AreaEffect, GameState, ImpactSpec, Unit, Vec2, Vec3
from srd.c5_l4_l6_spells import get_spell_slots
from srd.spells_l4_l6.passwall import (
    ELIGIBLE_PASSWALL_SCENERY_KINDS,
    PASSWALL_DURATION_ROUNDS,
    PASSWALL_ID,
    PASSWALL_RANGE_SQUARES,
    PasswallPassage,
    PasswallSurface,
    validate_passwall_surface,
)

if TYPE_CHECKING:
    from game import GameSession


def inspect_passwall_surface(session: GameSession, x: int, y: int) -> PasswallSurface | None:
    """Inspect `(x, y)` for a genuine wood, plaster, or stone surface."""
    cell = (x, y)
    for unit in session.units.values():
        if unit.controller != "scenery" and unit.hp > 0 and not unit.dead:
            if cell in set(unit.occupied_cells()):
                return PasswallSurface(target_id=unit.id, material="flesh", x=x, y=y, is_creature=True)

    for unit in session.units.values():
        for area in unit.area_effects:
            if area.ability_id == "wall_of_force" and any((t.x, t.y) == cell for t in area.tiles):
                return PasswallSurface(target_id=area.id, material="force", x=x, y=y, is_force=True)
            if area.ability_id == "wall_of_stone" and any((t.x, t.y) == cell for t in area.tiles):
                return PasswallSurface(target_id=area.id, material="stone", x=x, y=y, depth_feet=5)

    grid_walls = getattr(session.grid, "walls", None)
    if isinstance(grid_walls, set) and cell in grid_walls:
        return PasswallSurface(target_id=f"wall:{x},{y}", material="stone", x=x, y=y, depth_feet=5)

    for unit in session.units.values():
        if unit.controller == "scenery" and cell in set(unit.occupied_cells()):
            if unit.kind in {"hanging_lantern"}:
                return PasswallSurface(target_id=unit.id, material="metal", x=x, y=y)
            if unit.kind in ELIGIBLE_PASSWALL_SCENERY_KINDS or unit.id.startswith("stone_shape_seal:"):
                mat = "wood" if unit.kind in {"oak_tree", "birch_tree", "pine_tree"} else "stone"
                return PasswallSurface(target_id=unit.id, material=mat, x=x, y=y, depth_feet=5)
    return None


def _nearest_unoccupied_space(
    session: GameSession,
    origin: tuple[int, int],
    excluded_cells: set[tuple[int, int]],
    *,
    tiebreak_toward: tuple[int, int] | None = None,
) -> tuple[int, int]:
    """Find the nearest in-bounds unoccupied, non-blocked cell to `origin` (SRD 5.2 p. 151)."""
    occupied = {
        cell
        for u in session.units.values()
        if u.hp > 0 and not u.dead
        for cell in u.occupied_cells()
    }
    grid_walls = set(getattr(session.grid, "walls", set()) or ())
    void_tiles = set(getattr(session, "void_tiles", set()) or ())
    forbidden = occupied | grid_walls | void_tiles | excluded_cells

    best: tuple[int, int] | None = None
    best_key: tuple[int, int] = (10**9, 10**9)
    ox, oy = origin
    tx, ty = tiebreak_toward if tiebreak_toward is not None else origin
    for x in range(session.grid.width):
        for y in range(session.grid.height):
            if (x, y) in forbidden:
                continue
            d_origin = (x - ox) ** 2 + (y - oy) ** 2
            d_tie = (x - tx) ** 2 + (y - ty) ** 2
            key = (d_origin, d_tie)
            if key < best_key:
                best_key = key
                best = (x, y)
    return best if best is not None else origin


def close_passwall_passage(session: GameSession, passage: PasswallPassage) -> list[str]:
    """Safely eject creatures/objects in `passage` (0 damage) and restore original obstruction."""
    passage_cells = set(passage.cells)
    ejected: list[str] = []

    # 1. Safely eject any creatures or non-scenery objects standing inside the passage to the
    #    unoccupied space nearest the surface on which the spell was cast (SRD 5.2 p. 151).
    for unit in list(session.units.values()):
        if unit.controller == "scenery" or unit.dead:
            continue
        if set(unit.occupied_cells()) & passage_cells:
            dest = _nearest_unoccupied_space(
                session,
                passage.surface_origin,
                passage_cells,
                tiebreak_toward=passage.entry_safe_cell,
            )
            unit.position = Vec3(x=dest[0], y=dest[1], z=unit.position.z)
            ejected.append(unit.id)
            session._push_log(
                "buff",
                actor=unit.name,
                attack_name="Passwall",
                text=f"Passwall closes: {unit.name} is safely ejected to ({dest[0]}, {dest[1]}).",
            )

    # 2. Restore original grid walls and scenery obstructions verbatim.
    grid_walls = getattr(session.grid, "walls", None)
    if isinstance(grid_walls, set):
        for wx, wy in passage.removed_walls:
            grid_walls.add((wx, wy))
    for raw_scenery in passage.removed_scenery:
        restored = Unit.model_validate(raw_scenery)
        session.units[restored.id] = restored

    # 3. Remove Passwall AreaEffect and passage record.
    for unit in session.units.values():
        unit.area_effects = [a for a in unit.area_effects if a.id != passage.passage_id]
    active_list: list[PasswallPassage] = getattr(session, "passwall_passages", None) or []
    session.passwall_passages = [p for p in active_list if p.passage_id != passage.passage_id]
    session._refresh_area_projection()
    return ejected


def resolve_passwall(
    session: GameSession,
    caster: Unit,
    ability: Any,
    _targets: Any = (),
    *,
    aim: Vec2 | None = None,
    surface: PasswallSurface | None = None,
    width_feet: int | None = None,
    height_feet: int | None = None,
    depth_feet: int | None = None,
    location_id: str = "combat_arena",
) -> GameState:
    """Cast Passwall (p. 151, rules/SRD_CC_v5.2.pdf)."""
    if surface is None:
        if aim is None:
            raise ValueError("Choose a wood, plaster, or stone surface within 30 feet.")
        inspected = inspect_passwall_surface(session, aim.x, aim.y)
        if inspected is None:
            raise ValueError(
                f"Passwall requires a wood, plaster, or stone surface at ({aim.x}, {aim.y})."
            )
        surface = inspected

    if max(abs(caster.position.x - surface.x), abs(caster.position.y - surface.y)) > PASSWALL_RANGE_SQUARES:
        raise ValueError("Passwall target surface must be within 30 feet.")

    w, h, d = validate_passwall_surface(
        surface, width_feet=width_feet, height_feet=height_feet, depth_feet=depth_feet
    )

    # Atomic slot pre-check before spending Action.
    min_rank = max(5, int(ability.slot_level or 5))
    requested = getattr(ability, "paid_slot_level", None)
    if requested is not None:
        if int(requested) < min_rank or get_spell_slots(caster, int(requested)) <= 0:
            raise ValueError(f"No level {requested} spell slot available.")
    elif not any(get_spell_slots(caster, lvl) > 0 for lvl in range(min_rank, 10)):
        raise ValueError(f"No level {min_rank}+ spell slot available.")

    rank = session._spend_l4_l6_cast(caster, ability)

    cell = (surface.x, surface.y)
    # When chosen depth > 5 ft, extend along the cast direction through contiguous eligible surfaces.
    opened_cells: list[tuple[int, int]] = [cell]
    max_depth_squares = max(1, d // 5)
    if max_depth_squares > 1:
        step_x = 0 if surface.x == caster.position.x else (1 if surface.x > caster.position.x else -1)
        step_y = 0 if surface.y == caster.position.y else (1 if surface.y > caster.position.y else -1)
        if step_x != 0 or step_y != 0:
            for step in range(1, max_depth_squares):
                nx, ny = surface.x + step_x * step, surface.y + step_y * step
                if not (0 <= nx < session.grid.width and 0 <= ny < session.grid.height):
                    break
                nxt_surf = inspect_passwall_surface(session, nx, ny)
                if nxt_surf is None:
                    break
                try:
                    validate_passwall_surface(nxt_surf)
                except ValueError:
                    break
                opened_cells.append((nx, ny))

    removed_scenery: list[dict[str, Any]] = []
    removed_walls: list[list[int]] = []

    grid_walls = getattr(session.grid, "walls", None)
    for ox, oy in opened_cells:
        if isinstance(grid_walls, set) and (ox, oy) in grid_walls:
            grid_walls.discard((ox, oy))
            removed_walls.append([ox, oy])

        for uid in list(session.units.keys()):
            u = session.units[uid]
            if u.controller == "scenery" and (ox, oy) in set(u.occupied_cells()):
                removed_scenery.append(u.model_dump(mode="json"))
                session.units.pop(uid, None)

    passage_id = f"{PASSWALL_ID}:{caster.id}:{surface.x},{surface.y}"
    passage = PasswallPassage(
        passage_id=passage_id,
        caster_id=caster.id,
        location_id=location_id,
        surface_origin=cell,
        entry_safe_cell=(caster.position.x, caster.position.y),
        cells=opened_cells,
        material=surface.material,
        width_feet=w,
        height_feet=h,
        depth_feet=d,
        rounds_left=PASSWALL_DURATION_ROUNDS,
        removed_scenery=removed_scenery,
        removed_walls=removed_walls,
    )
    active_list: list[PasswallPassage] = getattr(session, "passwall_passages", None) or []
    active_list = [p for p in active_list if p.passage_id != passage_id] + [passage]
    session.passwall_passages = active_list

    area = AreaEffect(
        id=passage_id,
        ability_id=PASSWALL_ID,
        source_id=caster.id,
        slot_level=rank,
        origin=Vec2(x=surface.x, y=surface.y),
        tiles=[Vec2(x=ox, y=oy) for ox, oy in opened_cells],
        meta={
            "non_concentration": True,
            "rounds_left": PASSWALL_DURATION_ROUNDS,
            "surface_material": surface.material,
            "creates_instability": False,
        },
    )
    caster.area_effects = [a for a in caster.area_effects if a.id != passage_id] + [area]

    session._disarm()
    session.show_deployment_zone = False
    session._refresh_area_projection()
    session._push_log(
        "spell",
        actor=caster.name,
        attack_name=ability.label,
        text=(
            f"{caster.name} opens a Passwall ({w}x{h}x{d} ft, 1 hr) through {surface.material} "
            f"at ({surface.x}, {surface.y}) with no structural instability."
        ),
    )
    session._queue_ability_playback(
        caster,
        caster,
        ability=ability,
        outcome="hit",
        impact=ImpactSpec(
            style="buff",
            asset=PASSWALL_ID,
            origin=Vec2(x=caster.position.x, y=caster.position.y),
            target=Vec2(x=surface.x, y=surface.y),
            tiles=[Vec2(x=surface.x, y=surface.y)],
        ),
        target_ids=[caster.id],
    )
    return session.to_state()


def on_turn_end(session: GameSession, unit: Unit) -> None:
    """Tick Passwall duration at end of caster's turn and close/eject safely on expiry."""
    active_list: list[PasswallPassage] = list(getattr(session, "passwall_passages", None) or ())
    for passage in active_list:
        if passage.caster_id != unit.id:
            continue
        passage.rounds_left = max(0, passage.rounds_left - 1)
        if passage.rounds_left <= 0:
            close_passwall_passage(session, passage)


def valid_area_origins(session: GameSession, caster: Unit, ability: Any) -> list[tuple[int, int]] | None:
    """Return in-bounds tiles within 30 ft containing an eligible wood/plaster/stone surface."""
    if ability.id != PASSWALL_ID:
        return None
    cx, cy = caster.position.x, caster.position.y
    out: list[tuple[int, int]] = []
    for x in range(max(0, cx - PASSWALL_RANGE_SQUARES), min(session.grid.width, cx + PASSWALL_RANGE_SQUARES + 1)):
        for y in range(max(0, cy - PASSWALL_RANGE_SQUARES), min(session.grid.height, cy + PASSWALL_RANGE_SQUARES + 1)):
            surf = inspect_passwall_surface(session, x, y)
            if surf is None:
                continue
            try:
                validate_passwall_surface(surf)
                out.append((x, y))
            except ValueError:
                continue
    return out


def area_preview(
    session: GameSession, caster: Unit, ability: Any, aim: Vec2
) -> tuple[list[tuple[int, int]], list[Unit]] | None:
    """Preview the single surface tile opened by Passwall."""
    del caster
    if ability.id != PASSWALL_ID:
        return None
    surf = inspect_passwall_surface(session, aim.x, aim.y)
    if surf is None:
        return [], []
    try:
        validate_passwall_surface(surf)
    except ValueError:
        return [], []
    return [(aim.x, aim.y)], []


RESOLVERS: tuple[ResolverEntry, ...] = (
    ResolverEntry(
        name=f"c5_l4_l6:{PASSWALL_ID}",
        phase="mixin",
        order=220,
        match=lambda ability: ability.id == PASSWALL_ID,
        resolve=resolve_passwall,
        group="c5_l4_l6",
        catalog_ids=(PASSWALL_ID,),
    ),
)
