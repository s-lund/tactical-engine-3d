"""Combat resolver and runtime hooks for Control Water (TKT-68).

Spell Descriptions -> Control Water, rules/SRD_CC_v5.2.pdf, pp. 119-120:
  - Flood: standing water rises 20 ft (Difficult Terrain); large body of water
    creates a 20-ft wave carrying Huge-or-smaller vehicles across the area with
    a 25% capsize chance, repeating at the start of the caster's next turn.
  - Part Water: parts water into a dry trench across the area; fills back in
    over 1 round when the spell ends or another effect is chosen.
  - Redirect Flow: directs flowing water in a chosen direction within the area.
  - Whirlpool: requires >=50 ft square and >=25 ft deep; pulls creatures in
    water within 25 ft by 10 ft toward center; STR save on first entry/turn or
    end of turn for 2d8 Bludgeoning (half on save); Action + STR (Athletics)
    check vs spell save DC required to swim away.
  - Later turns: Magic action repeats or switches effect with no second slot.
"""
from __future__ import annotations

from typing import TYPE_CHECKING, Any

from feature_choices import choose
from game_ability_dispatch import ResolverEntry
from models import AreaEffect, DecisionOption, GameState, ImpactSpec, Unit, Vec2, Vec3
from srd.abilities import ability_modifier, unit_spell_save_dc
from srd.saves import resolve_save
from srd.c5_l4_l6_spells import get_spell_slots
from srd.dice import Dice
from srd.spells_l4_l6.control_water import (
    CARDINAL_DIRECTIONS,
    CONTROL_WATER_CAPSIZE_PERCENT,
    CONTROL_WATER_ESCAPE_ID,
    CONTROL_WATER_ID,
    CONTROL_WATER_MODES,
    CONTROL_WATER_REPEAT_ID,
    CONTROL_WATER_WHIRLPOOL_DAMAGE_DICE,
    CONTROL_WATER_WHIRLPOOL_PULL_RANGE_SQUARES,
    CONTROL_WATER_WHIRLPOOL_PULL_SQUARES,
    DIRECTION_VECTORS,
    HUGE_OR_SMALLER_SIZES,
    WaterGeometry,
    active_control_water_area,
    apply_mode_meta,
    control_water_movement_modifiers,
    validate_control_water_mode,
    water_cube_cells,
)

if TYPE_CHECKING:
    from game import GameSession


def _session_dice(session: GameSession, dice: Any | None = None) -> Any:
    return dice if dice is not None else Dice(session.rng)


def _caster_dc(caster: Unit) -> int:
    return unit_spell_save_dc(caster, CONTROL_WATER_ID)


def _session_water_geometry(session: GameSession) -> WaterGeometry:
    geom = getattr(session, "water_geometry", None)
    if isinstance(geom, WaterGeometry):
        return geom
    cells = {cell for cell in session.water_tiles if session.grid.in_bounds(*cell)}
    if not cells:
        return WaterGeometry()
    # Authored arenas measure water by tile. Only a submerged arena records a
    # depth in feet; everywhere else it is wading depth with no known current.
    spans = [max(axis) - min(axis) + 1 for axis in zip(*cells)]
    return WaterGeometry(
        cells=cells,
        depth_feet=session.underwater_depth_feet or 5,
        width_feet=min(spans) * 5,
        large_body=bool(session.underwater_depth_feet),
    )


def _choose_mode(caster: Unit, geometry: WaterGeometry, explicit_mode: str | None) -> str:
    if explicit_mode is not None:
        return validate_control_water_mode(explicit_mode, geometry)
    if not geometry.cells:
        raise ValueError("Control Water requires freestanding or flowing water in the target area.")
    legal: list[DecisionOption] = [
        DecisionOption(id="flood", label="Flood (rise 20 ft / wave)"),
        DecisionOption(id="part_water", label="Part Water (create dry trench)"),
    ]
    if geometry.flowing:
        legal.append(DecisionOption(id="redirect_flow", label="Redirect Flow (change current)"))
    if geometry.width_feet >= 50 and geometry.depth_feet >= 25:
        legal.append(DecisionOption(id="whirlpool", label="Whirlpool (pull + 2d8 Bludgeoning)"))
    choice, _ = choose(
        caster,
        "control_water_mode",
        "Control Water",
        "Choose a Control Water effect (Skip cancels before spending).",
        legal,
    )
    if choice == "skip":
        return "skip"
    return validate_control_water_mode(choice, geometry)


def _step_toward(
    origin: tuple[int, int],
    target: tuple[int, int],
    max_steps: int,
    allowed_cells: set[tuple[int, int]],
) -> tuple[int, int]:
    cx, cy = origin
    tx, ty = target
    for _ in range(max_steps):
        if (cx, cy) == (tx, ty):
            break
        dx = 0 if tx == cx else (1 if tx > cx else -1)
        dy = 0 if ty == cy else (1 if ty > cy else -1)
        nxt = (cx + dx, cy + dy)
        if nxt not in allowed_cells:
            break
        cx, cy = nxt
    return cx, cy


def _apply_flood_wave(
    session: GameSession,
    caster: Unit,
    area: AreaEffect,
    geometry: WaterGeometry,
    dice: Any,
) -> dict[str, Any]:
    """Carry Huge-or-smaller vehicles to the far side of the area; 25% capsize chance."""
    cells = {(t.x, t.y) for t in area.tiles}
    if not cells:
        return {"wave": False, "carried": [], "capsized": []}
    max_x = max(x for x, _ in cells)
    carried: list[str] = []
    capsized: list[str] = []
    for vehicle in geometry.vehicles:
        pos = (int(vehicle.get("x", 0)), int(vehicle.get("y", 0)))
        size = str(vehicle.get("size", "large")).lower()
        if pos not in cells or size not in HUGE_OR_SMALLER_SIZES:
            continue
        vid = str(vehicle.get("id", "vehicle"))
        vehicle["x"] = max_x
        carried.append(vid)
        roll = dice.roll(1, 100)
        if roll <= CONTROL_WATER_CAPSIZE_PERCENT:
            vehicle["capsized"] = True
            capsized.append(vid)
    session._push_log(
        "spell",
        actor=caster.name,
        attack_name="Control Water (Flood Wave)",
        text=(
            f"A 20-ft wave sweeps across the water: carried {len(carried)} vehicle(s), "
            f"capsized {len(capsized)}."
        ),
    )
    return {"wave": True, "carried": carried, "capsized": capsized}


def _apply_whirlpool_pull(
    session: GameSession,
    caster: Unit,
    area: AreaEffect,
    geometry: WaterGeometry,
) -> list[str]:
    """Pull creatures in water within 25 ft (5 sq) of whirlpool 10 ft (2 sq) toward center."""
    center = (area.origin.x, area.origin.y)
    pulled: list[str] = []
    for unit in session.units.values():
        if unit.hp <= 0 or unit.dead or unit.controller == "scenery":
            continue
        pos = (unit.position.x, unit.position.y)
        if pos not in geometry.cells or pos == center:
            continue
        chebyshev = max(abs(pos[0] - center[0]), abs(pos[1] - center[1]))
        if chebyshev <= CONTROL_WATER_WHIRLPOOL_PULL_RANGE_SQUARES:
            nx, ny = _step_toward(pos, center, CONTROL_WATER_WHIRLPOOL_PULL_SQUARES, geometry.cells)
            if (nx, ny) != pos:
                unit.position = Vec3(x=nx, y=ny, z=unit.position.z)
                pulled.append(unit.id)
    return pulled


def trigger_whirlpool_hazard(
    session: GameSession,
    caster: Unit,
    area: AreaEffect,
    unit: Unit,
    *,
    dice: Any | None = None,
) -> int:
    """STR save on first entry/turn or end of turn: 2d8 Bludgeoning (half on save)."""
    if area.ability_id != CONTROL_WATER_ID or area.meta.get("mode") != "whirlpool":
        return 0
    if unit.hp <= 0 or unit.dead or unit.controller == "scenery":
        return 0
    cells = {(t.x, t.y) for t in area.tiles}
    if not (set(unit.occupied_cells()) & cells):
        return 0
    hit_list: list[str] = area.meta.setdefault("hit_this_turn", [])
    if unit.id in hit_list:
        return 0
    hit_list.append(unit.id)
    roller = _session_dice(session, dice)
    dc = _caster_dc(caster)
    save = resolve_save(
        roller,
        target=unit,
        score=unit.strength,
        dc=dc,
        ability="STR",
        source=caster,
        units=session.units.values(),
    )
    raw = roller.roll(*CONTROL_WATER_WHIRLPOOL_DAMAGE_DICE)
    succeeded = save.success
    dmg = raw // 2 if succeeded else raw
    taken = session._hurt(
        unit,
        dmg,
        roller,
        damage_type="bludgeoning",
        source=caster,
        components=[(dmg, "bludgeoning")],
    )
    if "whirlpool_trapped" not in unit.conditions:
        unit.conditions.append("whirlpool_trapped")
    session._push_log(
        "save",
        actor=caster.name,
        target=unit.name,
        attack_name="Control Water (Whirlpool)",
        text=(
            f"{unit.name} {'succeeds' if succeeded else 'fails'} STR save ({save.total} vs DC {dc}) "
            f"in Whirlpool and takes {taken} Bludgeoning damage."
        ),
        damage=taken,
    )
    return taken


def _apply_mode_to_area(
    session: GameSession,
    caster: Unit,
    area: AreaEffect,
    geometry: WaterGeometry,
    mode: str,
    *,
    direction: str | None = None,
    dice: Any | None = None,
) -> dict[str, Any]:
    prev_mode = area.meta.get("mode")
    if prev_mode == "part_water" and mode != "part_water":
        area.meta["trench_refill_rounds"] = 1
    if prev_mode == "whirlpool" and mode != "whirlpool":
        for u in session.units.values():
            u.conditions = [c for c in u.conditions if c != "whirlpool_trapped"]

    apply_mode_meta(area, mode)
    area.meta["hit_this_turn"] = []
    roller = _session_dice(session, dice)

    if mode == "flood":
        if geometry.large_body:
            area.meta["wave_active"] = True
            return _apply_flood_wave(session, caster, area, geometry, roller)
        return {"wave": False, "water_level_delta_feet": area.meta["water_level_delta_feet"]}

    if mode == "part_water":
        return {"trench_dry": True, "tiles": len(area.tiles)}

    if mode == "redirect_flow":
        chosen_dir = (direction or geometry.flow_direction or "E").upper()
        if chosen_dir not in CARDINAL_DIRECTIONS:
            raise ValueError(f"Invalid flow direction {chosen_dir!r}.")
        area.meta["flow_direction"] = chosen_dir
        area.meta["flow_vector"] = list(DIRECTION_VECTORS[chosen_dir])
        return {"flow_direction": chosen_dir}

    # whirlpool
    pulled = _apply_whirlpool_pull(session, caster, area, geometry)
    damaged: dict[str, int] = {}
    for unit in session.units.values():
        taken = trigger_whirlpool_hazard(session, caster, area, unit, dice=roller)
        if taken > 0:
            damaged[unit.id] = taken
    return {"pulled": pulled, "damaged": damaged}


def resolve_control_water(
    session: GameSession,
    caster: Unit,
    ability: Any,
    _targets: Any = (),
    *,
    aim: Vec2 | None = None,
    mode: str | None = None,
    direction: str | None = None,
    dice: Any | None = None,
) -> GameState:
    """Cast Control Water (pp. 119-120, rules/SRD_CC_v5.2.pdf)."""
    geometry = _session_water_geometry(session)
    chosen_mode = _choose_mode(caster, geometry, mode)
    if chosen_mode == "skip":
        session._disarm()
        return session.to_state()
    if chosen_mode == "redirect_flow" and direction is not None:
        validate_control_water_mode(chosen_mode, geometry, direction=direction)

    # Atomic slot pre-check before spending Action.
    min_rank = max(4, int(ability.slot_level or 4))
    requested = getattr(ability, "paid_slot_level", None)
    if requested is not None:
        if int(requested) < min_rank or get_spell_slots(caster, int(requested)) <= 0:
            raise ValueError(f"No level {requested} spell slot available.")
    elif not any(get_spell_slots(caster, lvl) > 0 for lvl in range(min_rank, 10)):
        raise ValueError(f"No level {min_rank}+ spell slot available.")

    rank = session._spend_l4_l6_cast(caster, ability)
    session._begin_concentration(caster, ability, [caster])

    sorted_cells = sorted(geometry.cells)
    center = aim if aim is not None else Vec2(x=sorted_cells[len(sorted_cells) // 2][0], y=sorted_cells[len(sorted_cells) // 2][1])
    sorted_cells = water_cube_cells(geometry.cells, (center.x, center.y))
    area = AreaEffect(
        id=f"{CONTROL_WATER_ID}:{caster.id}",
        ability_id=CONTROL_WATER_ID,
        source_id=caster.id,
        slot_level=rank,
        origin=center,
        tiles=[Vec2(x=x, y=y) for x, y in sorted_cells],
        meta={
            "mode": chosen_mode,
            "slot_level": rank,
            "rounds_left": ability.duration_rounds,
            "hit_this_turn": [],
        },
    )
    caster.area_effects = [a for a in caster.area_effects if a.ability_id != CONTROL_WATER_ID] + [area]
    if CONTROL_WATER_ID not in caster.conditions:
        caster.conditions.append(CONTROL_WATER_ID)
    _apply_mode_to_area(session, caster, area, geometry, chosen_mode, direction=direction, dice=dice)
    session._disarm()
    session.show_deployment_zone = False
    session._refresh_area_projection()
    session._push_log(
        "spell",
        actor=caster.name,
        attack_name=ability.label,
        text=f"{caster.name} casts Control Water ({chosen_mode.replace('_', ' ').title()}).",
    )
    session._queue_ability_playback(
        caster,
        caster,
        ability=ability,
        outcome="hit",
        impact=ImpactSpec(
            style="buff",
            asset=CONTROL_WATER_ID,
            origin=Vec2(x=caster.position.x, y=caster.position.y),
            target=center,
            tiles=[Vec2(x=x, y=y) for x, y in sorted_cells[:36]],
        ),
        target_ids=[caster.id],
    )
    return session.to_state()


def resolve_control_water_repeat(
    session: GameSession,
    caster: Unit,
    ability: Any,
    _targets: Any = (),
    *,
    aim: Vec2 | None = None,
    mode: str | None = None,
    direction: str | None = None,
    dice: Any | None = None,
) -> GameState:
    """Magic action on later turns to repeat or switch Control Water with no second slot."""
    del aim, ability
    area = active_control_water_area(caster)
    if area is None:
        raise ValueError("You are not concentrating on Control Water.")
    if not caster.action_available:
        raise ValueError("You already used your Action this turn.")
    geometry = _session_water_geometry(session)
    target_mode = _choose_mode(caster, geometry, mode)
    if target_mode == "skip":
        session._disarm()
        return session.to_state()
    validated = validate_control_water_mode(target_mode, geometry, direction=direction)
    session._consume_action(caster, magic=True)
    _apply_mode_to_area(session, caster, area, geometry, validated, direction=direction, dice=dice)
    session._refresh_area_projection()
    session._push_log(
        "spell",
        actor=caster.name,
        attack_name="Control Water",
        text=f"{caster.name} uses a Magic action to channel Control Water ({validated.replace('_', ' ').title()}).",
    )
    return session.to_state()


def resolve_whirlpool_escape(
    session: GameSession,
    escapee: Unit,
    _ability: Any = None,
    _targets: Any = (),
    *,
    aim: Vec2 | None = None,
    dice: Any | None = None,
) -> bool:
    """Action: STR (Athletics) check vs caster spell save DC to swim away from Whirlpool."""
    del aim
    if not escapee.action_available:
        raise ValueError("Escaping a Whirlpool requires your Action.")
    caster_area: tuple[Unit, AreaEffect] | None = None
    for unit in session.units.values():
        area = active_control_water_area(unit)
        if area is not None and area.meta.get("mode") == "whirlpool":
            if set(escapee.occupied_cells()) & {(t.x, t.y) for t in area.tiles}:
                caster_area = (unit, area)
                break
    if caster_area is None:
        raise ValueError("You are not inside a Control Water whirlpool.")
    caster, _area = caster_area
    session._consume_action(escapee, magic=False)
    roller = _session_dice(session, dice)
    dc = _caster_dc(caster)
    prof = escapee.proficiency_bonus if "athletics" in getattr(escapee, "skills", []) else 0
    check = roller.roll(1, 20) + ability_modifier(escapee.strength) + prof
    escaped = check >= dc
    if escaped:
        escapee.conditions = [c for c in escapee.conditions if c != "whirlpool_trapped"]
    session._push_log(
        "check",
        actor=escapee.name,
        attack_name="Swim Out of Whirlpool",
        text=(
            f"{escapee.name} {'escapes' if escaped else 'fails to escape'} the Whirlpool "
            f"(Athletics {check} vs DC {dc})."
        ),
    )
    return escaped


def difficult_terrain_for_unit(session: GameSession, unit: Unit) -> set[tuple[int, int]]:
    """Raised or churning water costs extra movement."""
    del unit
    return control_water_movement_modifiers(
        [area for source in session.units.values() for area in source.area_effects])[0]


def parted_water_cells(session: GameSession) -> set[tuple[int, int]]:
    """Cells left dry by Part Water; their wading cost is suspended."""
    return control_water_movement_modifiers(
        [area for source in session.units.values() for area in source.area_effects])[1]


def on_turn_start(session: GameSession, unit: Unit, *, dice: Any | None = None) -> None:
    """Clear per-turn Whirlpool tracking on every creature's turn and repeat Flood wave on caster's turn."""
    # SRD 5.2 p. 120: Whirlpool triggers once per turn (first entry on a turn OR ending a turn in it).
    # Reset `hit_this_turn` on every creature's turn start so a creature pulled in on the caster's turn
    # still makes its end-of-turn STR save on its own turn.
    for src in list(session.units.values()):
        src_area = active_control_water_area(src)
        if src_area is not None:
            src_area.meta["hit_this_turn"] = []
    area = active_control_water_area(unit)
    if area is None:
        return
    if area.meta.get("trench_refill_rounds", 0) > 0:
        area.meta["trench_refill_rounds"] = max(0, int(area.meta["trench_refill_rounds"]) - 1)
    if area.meta.get("mode") == "flood" and area.meta.get("wave_active"):
        geometry = _session_water_geometry(session)
        _apply_flood_wave(session, unit, area, geometry, _session_dice(session, dice))


def on_turn_end(session: GameSession, unit: Unit, *, dice: Any | None = None) -> None:
    """Trigger Whirlpool STR save when a creature ends its turn inside the whirlpool."""
    for src in list(session.units.values()):
        area = active_control_water_area(src)
        if area is not None and area.meta.get("mode") == "whirlpool":
            trigger_whirlpool_hazard(session, src, area, unit, dice=dice)


def on_unit_moved(session: GameSession, unit: Unit, *, dice: Any | None = None) -> None:
    """Trigger Whirlpool STR save when a creature enters the whirlpool for the first time on a turn."""
    for src in list(session.units.values()):
        area = active_control_water_area(src)
        if area is not None and area.meta.get("mode") == "whirlpool":
            trigger_whirlpool_hazard(session, src, area, unit, dice=dice)


def on_concentration_ended(
    session: GameSession,
    caster: Unit | str,
    ability_id: str,
    *,
    full_duration_elapsed: bool = False,
) -> None:
    """Clear all transient Control Water changes when Concentration ends."""
    _ = full_duration_elapsed
    if ability_id != CONTROL_WATER_ID:
        return
    unit_caster = session.units.get(caster) if isinstance(caster, str) else caster
    if unit_caster is not None:
        unit_caster.conditions = [c for c in unit_caster.conditions if c != CONTROL_WATER_ID]
        unit_caster.area_effects = [
            a for a in unit_caster.area_effects if a.ability_id != CONTROL_WATER_ID
        ]
    for unit in session.units.values():
        unit.conditions = [c for c in unit.conditions if c != "whirlpool_trapped"]
    session._refresh_area_projection()


RESOLVERS: tuple[ResolverEntry, ...] = (
    ResolverEntry(
        name=f"c5_l4_l6:{CONTROL_WATER_ID}",
        phase="mixin",
        order=220,
        match=lambda ability: ability.id == CONTROL_WATER_ID,
        resolve=resolve_control_water,
        group="c5_l4_l6",
        catalog_ids=(CONTROL_WATER_ID,),
    ),
    ResolverEntry(
        name=f"c5_l4_l6:{CONTROL_WATER_REPEAT_ID}",
        phase="mixin",
        order=220,
        match=lambda ability: ability.id == CONTROL_WATER_REPEAT_ID,
        resolve=resolve_control_water_repeat,
        group="c5_l4_l6",
        catalog_ids=(CONTROL_WATER_REPEAT_ID,),
    ),
    ResolverEntry(
        name=f"c5_l4_l6:{CONTROL_WATER_ESCAPE_ID}",
        phase="mixin",
        order=220,
        match=lambda ability: ability.id == CONTROL_WATER_ESCAPE_ID,
        resolve=resolve_whirlpool_escape,
        group="c5_l4_l6",
        catalog_ids=(CONTROL_WATER_ESCAPE_ID,),
    ),
)

TURN_START_HOOKS = (on_turn_start,)
TURN_END_HOOKS = (on_turn_end,)
MOVEMENT_HOOKS = (on_unit_moved,)
CONCENTRATION_END_HOOKS = (on_concentration_ended,)


def valid_area_origins(session: GameSession, caster: Unit, ability: Any) -> list[tuple[int, int]] | None:
    """Return legal aim cells for Control Water (in-range water cells, or in-range tiles if empty)."""
    if ability.id != CONTROL_WATER_ID:
        return None
    range_squares = max(1, int((ability.range_feet or 300) // 5))
    cx, cy = caster.position.x, caster.position.y
    geom = _session_water_geometry(session)
    if geom.cells:
        cells = [
            (x, y)
            for x, y in sorted(geom.cells)
            if 0 <= x < session.grid.width
            and 0 <= y < session.grid.height
            and max(abs(x - cx), abs(y - cy)) <= range_squares
        ]
        if cells:
            return cells
    return [
        (x, y)
        for x in range(session.grid.width)
        for y in range(session.grid.height)
        if max(abs(x - cx), abs(y - cy)) <= range_squares
    ]


def area_preview(
    session: GameSession, caster: Unit, ability: Any, aim: Vec2
) -> tuple[list[tuple[int, int]], list[Unit]] | None:
    """Preview Control Water's water area and affected creatures."""
    if ability.id != CONTROL_WATER_ID:
        return None
    geom = _session_water_geometry(session)
    cells = water_cube_cells(geom.cells, (aim.x, aim.y)) if geom.cells else [(aim.x, aim.y)]
    cell_set = set(cells)
    hits = [
        u
        for u in session.units.values()
        if u.id != caster.id
        and u.hp > 0
        and not u.dead
        and u.controller != "scenery"
        and (cell_set & set(u.occupied_cells()))
    ]
    return cells, hits
