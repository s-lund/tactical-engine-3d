"""Combat runtime hooks and fail-closed cast resolver for Forbiddance (TKT-102).

Source: Spell Descriptions → Forbiddance, rules/SRD_CC_v5.2.1.pdf, p. 133;
Longer Casting Times, p. 105. See NOTICE.

- Casting in combat fails closed (`RESOLVERS` `c5_l4_l6:forbiddance`, `phase="mixin"`).
- Pre-cast exploration wards carried into combat block teleportation/portals/planar entry
  and deal 5d10 Radiant or Necrotic damage on first entry per turn or turn end to chosen
  creature types within 0..30 ft height unless the creature speaks the password.
"""
from __future__ import annotations

from typing import Any

from game_ability_dispatch import ResolverEntry
from models import AreaEffect, GameState, Unit, Vec2
from srd.dice import Dice
from srd.spells_l4_l6.forbiddance import (
    BLOCKED_TRAVEL_MODES,
    SPELL_ID,
    point_in_ward,
)


def resolve_forbiddance_combat(
    session: Any,
    caster: Unit,
    ability: Any,
    _targets: Any = (),
    *,
    aim: Vec2 | None = None,
) -> GameState:
    del session, caster, ability, aim
    raise ValueError(
        "Forbiddance has a 10-minute (or Ritual) casting time and cannot be cast during combat "
        "(Longer Casting Times, rules/SRD_CC_v5.2.1.pdf, p. 105)."
    )


def _active_forbiddance_areas(session: Any) -> list[tuple[Unit, AreaEffect]]:
    out: list[tuple[Unit, AreaEffect]] = []
    for unit in session.units.values():
        for area in unit.area_effects:
            if area.ability_id == SPELL_ID:
                out.append((unit, area))
    return out


def blocks_magical_travel_in_combat(
    session: Any,
    *,
    dest_x: int,
    dest_y: int,
    dest_altitude_feet: float = 0.0,
    travel_mode: str = "teleport",
) -> bool:
    """True when an active Forbiddance ward blocks teleportation/portal/planar arrival at destination."""
    if travel_mode.strip().lower() not in BLOCKED_TRAVEL_MODES:
        return False
    for _src, area in _active_forbiddance_areas(session):
        tiles = {(t.x, t.y) for t in area.tiles}
        if point_in_ward(tiles, x=dest_x, y=dest_y, altitude_feet=dest_altitude_feet):
            return True
    return False


def _trigger_forbiddance_damage(
    session: Any,
    source: Unit,
    area: AreaEffect,
    target: Unit,
    *,
    trigger: str,
) -> int:
    if target.hp <= 0 or target.dead or target.controller == "scenery":
        return 0
    ctype = str(
        target.spell_modifiers.get("creature_type", {}).get("type", "")
        or getattr(target, "creature_type", "")
    ).strip().lower()
    chosen_types = set(area.meta.get("creature_types", []))
    if ctype not in chosen_types:
        return 0
    # Password exception (SRD p. 133): speaking the password avoids all Forbiddance damage.
    password = str(area.meta.get("password", "") or "")
    spoken = str(target.spell_modifiers.get("forbiddance_password", {}).get("spoken", "") or "")
    if password and spoken == password:
        return 0
    # Check floor boundary & 30-ft height limit.
    tiles = {(t.x, t.y) for t in area.tiles}
    alt = float(getattr(target, "flight_altitude_feet", 0.0) or 0.0)
    if not any(point_in_ward(tiles, x=cx, y=cy, altitude_feet=alt) for cx, cy in target.occupied_cells()):
        return 0
    if trigger == "enter":
        entered: list[str] = list(area.meta.get("entered_this_turn", []))
        if target.id in entered:
            return 0  # "enters the spell's area for the first time on a turn"
        entered.append(target.id)
        area.meta["entered_this_turn"] = entered
    dtype = str(area.meta.get("damage_type", "radiant"))
    dice = Dice(session.rng)
    raw = dice.roll(5, 10)
    dealt = session._hurt(target, raw, dice, damage_type=dtype, source=source, spell=SPELL_ID)
    session._push_log(
        "damage",
        actor=source.name,
        target=target.name,
        damage=dealt,
        attack_name="Forbiddance",
        text=f"Forbiddance sears {target.name} ({ctype}) for {dealt} {dtype.title()} damage ({trigger}).",
    )
    return dealt


def on_unit_moved(session: Any, unit: Unit) -> None:
    """First-time-on-turn entry into a Forbiddance ward deals 5d10 Radiant/Necrotic to chosen types."""
    for src, area in _active_forbiddance_areas(session):
        _trigger_forbiddance_damage(session, src, area, unit, trigger="enter")


def on_turn_end(session: Any, unit: Unit) -> None:
    """Ending a turn inside a Forbiddance ward deals 5d10 Radiant/Necrotic; resets entry ledger."""
    for src, area in _active_forbiddance_areas(session):
        _trigger_forbiddance_damage(session, src, area, unit, trigger="end_turn")
        area.meta["entered_this_turn"] = []


RESOLVERS: tuple[ResolverEntry, ...] = (
    ResolverEntry(
        name=f"c5_l4_l6:{SPELL_ID}",
        phase="mixin",
        order=220,
        match=lambda ability: ability.id == SPELL_ID,
        resolve=resolve_forbiddance_combat,
        group="c5_l4_l6",
        catalog_ids=(SPELL_ID,),
    ),
)

__all__ = [
    "RESOLVERS",
    "blocks_magical_travel_in_combat",
    "on_turn_end",
    "on_unit_moved",
    "resolve_forbiddance_combat",
]
