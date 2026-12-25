"""Combat resolver and lifecycle hooks for Faithful Hound.

Source: Spell Descriptions → Faithful Hound, rules/SRD_CC_v5.2.pdf, p. 129; see NOTICE.

Follows the exact #56 auto-discovery loader contract:
- `RESOLVERS`: `faithful_hound` (cast) and `faithful_hound_move` (Magic action reposition)
- `on_turn_start(session, unit)`: distance/duration expiry check + 5-ft bite (DEX save or 4d8 Force)
- `on_turn_end(session, unit)`: duration tick + distance expiry check
- `on_unit_moved(session, unit)`: 300-ft separation check + 30-ft Truesight barking check
- `area_preview(session, caster, ability, aim)` / `valid_area_origins(session, caster, ability)`
"""
from __future__ import annotations

from typing import Any

from game_ability_dispatch import ResolverEntry
from models import AreaEffect, GameState, ImpactSpec, Unit, Vec2
from srd.abilities import unit_spell_save_dc
from srd.dice import Dice
from srd.hide import would_have_los
from srd.saves import resolve_save
from srd.spells_l4_l6.faithful_hound import (
    BARK_RANGE_SQUARES,
    BITE_RANGE_SQUARES,
    CAST_RANGE_SQUARES,
    DEFAULT_PASSWORD,
    EIGHT_HOURS_ROUNDS,
    MAX_SEPARATION_SQUARES,
    MOVE_FOLLOWUP_ID,
    MOVE_RANGE_SQUARES,
    SPELL_ID,
    active_hound_area,
    creature_triggers_bark,
    is_hound_visible_to,
)


def _chebyshev_squares(ax: int, ay: int, bx: int, by: int) -> int:
    return max(abs(ax - bx), abs(ay - by))


def _occupied_cells(session: Any) -> set[tuple[int, int]]:
    occupied: set[tuple[int, int]] = set()
    for unit in session.units.values():
        if unit.dead or unit.hp <= 0:
            continue
        occupied.update(unit.occupied_cells())
    return occupied


def _tile_is_unoccupied(session: Any, x: int, y: int) -> bool:
    if not session.grid.in_bounds(x, y):
        return False
    if hasattr(session.grid, "is_walkable") and not session.grid.is_walkable(x, y):
        return False
    return (x, y) not in _occupied_cells(session)


def _caster_can_see_tile(session: Any, caster: Unit, x: int, y: int) -> bool:
    """Check caster LOS to the target tile (SRD p. 129: 'an unoccupied space that you can see')."""
    if caster.position.x == x and caster.position.y == y:
        return True
    if "blinded" in caster.conditions:
        return False
    probe = Unit(
        id="_fh_probe",
        name="Target space",
        kind=caster.kind,
        controller="scenery",
        position=caster.position.model_copy(update={"x": x, "y": y}),
        facing="N",
    )
    return would_have_los(
        caster,
        probe,
        session.units.values(),
        botanical_context=getattr(session, "botanical_context", None),
    )


def _sync_modifier(caster: Unit, area: AreaEffect | None) -> None:
    """Mirror active hound state into `caster.spell_modifiers['faithful_hound']` for persistence."""
    if area is None:
        caster.spell_modifiers.pop(SPELL_ID, None)
        return
    caster.spell_modifiers[SPELL_ID] = {
        "active": True,
        "caster_id": caster.id,
        "x": area.origin.x,
        "y": area.origin.y,
        "rounds_left": int(area.meta.get("rounds_left", EIGHT_HOURS_ROUNDS)),
        "password": area.meta.get("password", DEFAULT_PASSWORD),
        "password_holders": list(area.meta.get("password_holders", [])),
        "barking": bool(area.meta.get("barking", False)),
        "visible_to": [caster.id],
        "intangible": True,
        "invulnerable": True,
        "truesight_feet": 30,
    }


def _dismiss_hound(session: Any, caster: Unit, reason: str) -> None:
    """Remove an expired or out-of-range Faithful Hound."""
    caster.area_effects = [a for a in caster.area_effects if a.ability_id != SPELL_ID]
    _sync_modifier(caster, None)
    session._refresh_area_projection()
    session._push_log(
        "spell",
        actor=caster.name,
        attack_name="Faithful Hound",
        text=f"{caster.name}'s Faithful Hound vanishes ({reason}).",
    )


def _check_separation_or_expiry(session: Any, caster: Unit, area: AreaEffect) -> bool:
    """Return True if the hound expired and was dismissed (>300 ft apart or 0 rounds left)."""
    if int(area.meta.get("rounds_left", 0)) <= 0:
        _dismiss_hound(session, caster, "duration expired")
        return True
    dist_sq = _chebyshev_squares(
        caster.position.x, caster.position.y, area.origin.x, area.origin.y
    )
    if dist_sq > MAX_SEPARATION_SQUARES:
        _dismiss_hound(session, caster, "more than 300 feet from caster")
        return True
    return False


def check_hound_bark(
    session: Any,
    caster: Unit,
    area: AreaEffect,
    *,
    only_unit: Unit | None = None,
) -> list[str]:
    """Check 30-ft Truesight barking against Small+ creatures without the password (SRD p. 129)."""
    password = str(area.meta.get("password", DEFAULT_PASSWORD))
    holders = set(area.meta.get("password_holders", []))
    candidates = (
        [only_unit]
        if only_unit is not None
        else sorted(session.units.values(), key=lambda u: u.id)
    )
    intruders: list[str] = []
    for target in candidates:
        if (
            target is None
            or target.id == caster.id
            or target.controller == "scenery"
            or target.hp <= 0
            or target.dead
        ):
            continue
        if not creature_triggers_bark(target):
            continue  # Tiny creatures do not trigger the bark.
        # Password suppression: explicitly listed holders or units carrying matching spoken password.
        spoken = str(target.spell_modifiers.get("spoken_password", ""))
        if target.id in holders or (password and spoken == password):
            continue
        # Hound has Truesight 30 ft: detects even Invisible creatures within 30 ft (6 squares)!
        min_dist = min(
            _chebyshev_squares(cx, cy, area.origin.x, area.origin.y)
            for cx, cy in target.occupied_cells()
        )
        if min_dist > BARK_RANGE_SQUARES:
            continue
        intruders.append(target.id)
        session._push_log(
            "spell",
            actor=caster.name,
            target=target.name,
            attack_name="Faithful Hound",
            text=(
                f"Faithful Hound barks loudly! {target.name} came within 30 ft "
                f"without speaking the password."
            ),
        )
    if intruders:
        area.meta["barking"] = True
        area.meta["last_intruders"] = list(intruders)
        _sync_modifier(caster, area)
    return intruders


def trigger_hound_bite(session: Any, caster: Unit, area: AreaEffect) -> dict[str, Any] | None:
    """Start of caster's turn: bite one enemy within 5 ft — DEX save or 4d8 Force (SRD p. 129)."""
    if caster.hp <= 0 or caster.dead:
        return None
    if _check_separation_or_expiry(session, caster, area):
        return None
    eligible: list[Unit] = []
    for target in sorted(session.units.values(), key=lambda u: u.id):
        if (
            target.id == caster.id
            or target.controller == caster.controller
            or target.controller == "scenery"
            or target.hp <= 0
            or target.dead
        ):
            continue
        min_dist = min(
            _chebyshev_squares(cx, cy, area.origin.x, area.origin.y)
            for cx, cy in target.occupied_cells()
        )
        if min_dist <= BITE_RANGE_SQUARES:
            eligible.append(target)
    if not eligible:
        return None
    target = eligible[0]
    dc = unit_spell_save_dc(caster, SPELL_ID)
    dice = Dice(session.rng)
    save = resolve_save(
        dice,
        target=target,
        score=target.dexterity,
        dc=dc,
        ability="DEX",
        source=caster,
        units=session.units.values(),
    )
    if save.success:
        # SRD p. 129: "must succeed on a Dexterity saving throw or take 4d8 Force damage" (no half).
        session._push_log(
            "check",
            actor=caster.name,
            target=target.name,
            attack_name="Faithful Hound",
            text=(
                f"Faithful Hound snaps at {target.name}: succeeds DEX save "
                f"({save.total} vs DC {dc}) and avoids the bite."
            ),
        )
        return {"target_id": target.id, "saved": True, "save_total": save.total, "dc": dc, "damage": 0}
    raw = dice.roll(4, 8)
    dealt = session._hurt(target, raw, dice, damage_type="force", source=caster, spell=SPELL_ID)
    session._push_log(
        "damage",
        actor=caster.name,
        target=target.name,
        damage=dealt,
        attack_name="Faithful Hound",
        text=(
            f"Faithful Hound bites {target.name}: fails DEX save "
            f"({save.total} vs DC {dc}) for {dealt} Force damage."
        ),
    )
    return {"target_id": target.id, "saved": False, "save_total": save.total, "dc": dc, "damage": dealt}


def resolve_faithful_hound(
    session: Any,
    caster: Unit,
    ability: Any,
    aim: Vec2 | None = None,
    *,
    password: str = DEFAULT_PASSWORD,
    password_holders: list[str] | None = None,
) -> GameState:
    """Cast Faithful Hound (L4, Action, 30 ft, 8h, no Concentration, SRD p. 129)."""
    if aim is None:
        raise ValueError("Choose an unoccupied space within 30 feet for Faithful Hound.")
    tx, ty = int(aim.x), int(aim.y)
    if _chebyshev_squares(caster.position.x, caster.position.y, tx, ty) > CAST_RANGE_SQUARES:
        raise ValueError("Faithful Hound must be conjured within 30 feet.")
    if not _tile_is_unoccupied(session, tx, ty):
        raise ValueError("Faithful Hound requires an unoccupied space.")
    if not _caster_can_see_tile(session, caster, tx, ty):
        raise ValueError("You must be able to see the space for Faithful Hound.")
    if not caster.action_available:
        raise ValueError("You have already used your Action this turn.")

    # Atomic spend after all placement checks pass.
    session._spend_cast(caster, ability)

    holders = list(password_holders) if password_holders is not None else [
        u.id for u in session.units.values() if u.controller == caster.controller
    ]
    if caster.id not in holders:
        holders.append(caster.id)
    area = AreaEffect(
        id=f"{SPELL_ID}:{caster.id}",
        ability_id=SPELL_ID,
        source_id=caster.id,
        slot_level=max(4, int(getattr(ability, "paid_slot_level", None) or ability.slot_level or 4)),
        origin=Vec2(x=tx, y=ty),
        tiles=[Vec2(x=tx, y=ty)],
        meta={
            "non_concentration": True,
            "rounds_left": EIGHT_HOURS_ROUNDS,
            "password": password,
            "password_holders": holders,
            "barking": False,
            "intangible": True,
            "invulnerable": True,
            "visible_only_to": caster.id,
            "truesight_feet": 30,
        },
    )
    caster.area_effects = [a for a in caster.area_effects if a.ability_id != SPELL_ID] + [area]
    _sync_modifier(caster, area)
    session._disarm()
    session.show_deployment_zone = False
    session._push_log(
        "spell",
        actor=caster.name,
        attack_name=ability.label,
        text=(
            f"{caster.name} conjures an invisible Faithful Hound at ({tx}, {ty}) "
            f"(8 hours, 30-ft Truesight, password set)."
        ),
    )
    check_hound_bark(session, caster, area)
    session._refresh_area_projection()
    session._queue_ability_playback(
        caster,
        caster,
        ability=ability,
        outcome="hit",
        impact=ImpactSpec(
            style="buff",
            asset=SPELL_ID,
            origin=Vec2(x=caster.position.x, y=caster.position.y),
            target=Vec2(x=tx, y=ty),
            tiles=[Vec2(x=tx, y=ty)],
        ),
        target_ids=[caster.id],
    )
    return session.to_state()


def resolve_faithful_hound_move(
    session: Any,
    caster: Unit,
    ability: Any,
    aim: Vec2 | None = None,
) -> GameState:
    """Magic action: move the Faithful Hound up to 30 ft to an unoccupied space (SRD p. 129)."""
    area = active_hound_area(caster)
    if area is None:
        raise ValueError("You do not have an active Faithful Hound to move.")
    if aim is None:
        raise ValueError("Choose an unoccupied space within 30 feet of the hound.")
    tx, ty = int(aim.x), int(aim.y)
    if _chebyshev_squares(area.origin.x, area.origin.y, tx, ty) > MOVE_RANGE_SQUARES:
        raise ValueError("Faithful Hound can move at most 30 feet.")
    if not _tile_is_unoccupied(session, tx, ty):
        raise ValueError("Faithful Hound must move to an unoccupied space.")
    if not caster.action_available:
        raise ValueError("You have already used your Action this turn.")

    caster.action_available = False
    area.origin = Vec2(x=tx, y=ty)
    area.tiles = [Vec2(x=tx, y=ty)]
    session._disarm()
    session.show_deployment_zone = False
    if _check_separation_or_expiry(session, caster, area):
        return session.to_state()
    _sync_modifier(caster, area)
    session._push_log(
        "spell",
        actor=caster.name,
        attack_name=ability.label,
        text=f"{caster.name} repositions Faithful Hound to ({tx}, {ty}).",
    )
    check_hound_bark(session, caster, area)
    session._refresh_area_projection()
    return session.to_state()


def on_turn_start(session: Any, unit: Unit) -> None:
    """At the start of the caster's turn, check expiry/range and bite one enemy within 5 ft."""
    area = active_hound_area(unit)
    if area is None:
        return
    trigger_hound_bite(session, unit, area)


def on_turn_end(session: Any, unit: Unit) -> None:
    """Advance hound duration by 1 round on caster's turn end and check 300-ft separation."""
    area = active_hound_area(unit)
    if area is None:
        return
    area.meta["rounds_left"] = max(0, int(area.meta.get("rounds_left", 0)) - 1)
    if not _check_separation_or_expiry(session, unit, area):
        _sync_modifier(unit, area)


def on_unit_moved(session: Any, unit: Unit) -> None:
    """Check 300-ft separation if caster moved, and check 30-ft Truesight barking for movers."""
    own_area = active_hound_area(unit)
    if own_area is not None:
        _check_separation_or_expiry(session, unit, own_area)
    for source in sorted(session.units.values(), key=lambda u: u.id):
        if source.id == unit.id:
            continue
        area = active_hound_area(source)
        if area is None:
            continue
        if _check_separation_or_expiry(session, source, area):
            continue
        check_hound_bark(session, source, area, only_unit=unit)


def valid_area_origins(session: Any, caster: Unit, ability: Any) -> list[tuple[int, int]] | None:
    """Return legal unoccupied placement tiles for Faithful Hound cast or Magic-action move."""
    if ability.id == SPELL_ID:
        out: list[tuple[int, int]] = []
        for x in range(session.grid.width):
            for y in range(session.grid.height):
                if (
                    _chebyshev_squares(caster.position.x, caster.position.y, x, y) <= CAST_RANGE_SQUARES
                    and _tile_is_unoccupied(session, x, y)
                    and _caster_can_see_tile(session, caster, x, y)
                ):
                    out.append((x, y))
        return out
    if ability.id == MOVE_FOLLOWUP_ID:
        area = active_hound_area(caster)
        if area is None:
            return []
        return [
            (x, y)
            for x in range(session.grid.width)
            for y in range(session.grid.height)
            if _chebyshev_squares(area.origin.x, area.origin.y, x, y) <= MOVE_RANGE_SQUARES
            and _tile_is_unoccupied(session, x, y)
        ]
    return None


def area_preview(
    session: Any, caster: Unit, ability: Any, aim: Any
) -> tuple[list[tuple[int, int]], list[Unit]] | None:
    if ability.id not in {SPELL_ID, MOVE_FOLLOWUP_ID} or aim is None:
        return None
    return ([(int(aim.x), int(aim.y))], [])


RESOLVERS: tuple[ResolverEntry, ...] = (
    ResolverEntry(
        name=f"c5_l4_l6:{SPELL_ID}",
        phase="mixin",
        order=220,
        match=lambda ability: ability.id == SPELL_ID,
        resolve=lambda s, c, a, _t, *, aim=None: resolve_faithful_hound(s, c, a, aim),
        group="c5_l4_l6",
        catalog_ids=(SPELL_ID,),
    ),
    ResolverEntry(
        name=f"c5_l4_l6:{MOVE_FOLLOWUP_ID}",
        phase="mixin",
        order=220,
        match=lambda ability: ability.id == MOVE_FOLLOWUP_ID,
        resolve=lambda s, c, a, _t, *, aim=None: resolve_faithful_hound_move(s, c, a, aim),
        group="c5_l4_l6",
        catalog_ids=(MOVE_FOLLOWUP_ID,),
    ),
)

__all__ = [
    "RESOLVERS",
    "area_preview",
    "check_hound_bark",
    "is_hound_visible_to",
    "on_turn_end",
    "on_turn_start",
    "on_unit_moved",
    "resolve_faithful_hound",
    "resolve_faithful_hound_move",
    "trigger_hound_bite",
    "valid_area_origins",
]
