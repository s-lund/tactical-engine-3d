"""Combat runtime hooks and fail-closed cast resolver for Guards and Wards (TKT-103).

Source: Spell Descriptions → Guards and Wards, rules/SRD_CC_v5.2.1.pdf, pp. 137–138;
Longer Casting Times, p. 105. See NOTICE.

- Casting in combat fails closed (`RESOLVERS` `c5_l4_l6:guards_and_wards`, `phase="mixin"`).
- Pre-cast exploration wards carried into combat enforce corridor Heavy Obscurement and
  50% intersection misdirection, Arcane Lock & illusory doors, webbed stairs with 10-minute
  regrowth, all 5 selectable extra effects, individual layer dispelling (with Dispel Magic
  failing on the spell itself until all 4 layers are dispelled), and named/password exemptions.
"""
from __future__ import annotations

from typing import Any

from game_ability_dispatch import ResolverEntry
from models import AreaEffect, GameState, Unit, Vec2
from srd.dice import Dice
from srd.spells_l4_l6.guards_and_wards import (
    LAYER_NAMES,
    MAX_HEIGHT_FEET,
    REGROW_ROUNDS,
    SPELL_ID,
    point_in_ward,
    within_password_range,
)

_OPPOSITE_DIR: dict[str, str] = {
    "N": "S",
    "S": "N",
    "E": "W",
    "W": "E",
    "NE": "SW",
    "SW": "NE",
    "NW": "SE",
    "SE": "NW",
}


def resolve_guards_and_wards_combat(
    session: Any,
    caster: Unit,
    ability: Any,
    _targets: Any = (),
    *,
    aim: Vec2 | None = None,
) -> GameState:
    del session, caster, ability, aim
    raise ValueError(
        "Guards and Wards has a 1-hour casting time and cannot be cast during combat "
        "(Longer Casting Times, rules/SRD_CC_v5.2.1.pdf, p. 105)."
    )


def _active_wards(session: Any) -> list[tuple[Unit, AreaEffect]]:
    out: list[tuple[Unit, AreaEffect]] = []
    for unit in session.units.values():
        for area in unit.area_effects:
            if area.ability_id == SPELL_ID:
                out.append((unit, area))
    return out


def _layer_active(area: AreaEffect, layer: str) -> bool:
    layers = area.meta.get("layers", {})
    return bool(layers.get(layer, False))


def is_unit_exempt(area: AreaEffect, unit: Unit) -> bool:
    """True when `unit` is named as exempt or has spoken the password within 5 ft."""
    if unit.id in set(area.meta.get("exempt_ids", [])):
        return True
    if unit.id in set(area.meta.get("password_immune_ids", [])):
        return True
    return False


def speak_password_in_combat(session: Any, unit: Unit, spoken: str) -> bool:
    """Speak password aloud within 5 feet of the warded area to gain immunity (SRD p. 137)."""
    granted = False
    for _src, area in _active_wards(session):
        password = str(area.meta.get("password", "") or "")
        if not password or spoken != password:
            continue
        tiles = {(t.x, t.y) for t in area.tiles}
        if within_password_range(tiles, x=int(unit.position.x), y=int(unit.position.y)):
            immune = list(area.meta.get("password_immune_ids", []))
            if unit.id not in immune:
                immune.append(unit.id)
                area.meta["password_immune_ids"] = immune
            granted = True
    return granted


def corridor_obscured_tiles(session: Any) -> set[tuple[int, int]]:
    """Return all Heavily Obscured corridor tiles from active Guards and Wards layers."""
    out: set[tuple[int, int]] = set()
    for _src, area in _active_wards(session):
        if not _layer_active(area, "corridors"):
            continue
        for c in area.meta.get("corridors", []):
            out.add((int(c[0]), int(c[1])))
    return out


def resolve_corridor_intersection(
    session: Any,
    unit: Unit,
    chosen_direction: str,
) -> str:
    """At a warded intersection, 50% chance non-caster, non-exempt creature takes the opposite direction."""
    direction = chosen_direction.strip().upper()
    for src, area in _active_wards(session):
        if not _layer_active(area, "corridors"):
            continue
        if unit.id == src.id or is_unit_exempt(area, unit):
            continue
        tiles = {(t.x, t.y) for t in area.tiles}
        alt = float(getattr(unit, "flight_altitude_feet", 0.0) or 0.0)
        height = int(area.meta.get("height_feet", MAX_HEIGHT_FEET))
        if not point_in_ward(tiles, x=int(unit.position.x), y=int(unit.position.y), altitude_feet=alt, height_feet=height):
            continue
        # 50% chance (SRD p. 138)
        if session.rng.randint(1, 2) == 1:
            return _OPPOSITE_DIR.get(direction, direction)
    return direction


def is_door_locked(session: Any, door_id: str, unit: Unit | None = None) -> bool:
    """True when `door_id` is sealed by Guards and Wards Arcane Lock for `unit`."""
    for _src, area in _active_wards(session):
        if not _layer_active(area, "doors"):
            continue
        if unit is not None and is_unit_exempt(area, unit):
            continue
        if door_id in set(area.meta.get("doors", [])):
            return True
    return False


def is_door_illusory(session: Any, door_id: str, unit: Unit | None = None) -> bool:
    """True when `door_id` is disguised as plain wall by Guards and Wards."""
    for _src, area in _active_wards(session):
        if not _layer_active(area, "doors"):
            continue
        if unit is not None and is_unit_exempt(area, unit):
            continue
        if door_id in set(area.meta.get("illusory_doors", [])):
            return True
    return False


def is_stair_webbed(session: Any, x: int, y: int) -> bool:
    """True when stair tile (x, y) is currently filled with Guards and Wards webs."""
    for _src, area in _active_wards(session):
        if not _layer_active(area, "stairs"):
            continue
        if area.meta.get("stairs_webs_destroyed", False):
            continue
        stairs = {(int(s[0]), int(s[1])) for s in area.meta.get("stairs", [])}
        if (int(x), int(y)) in stairs:
            return True
    return False


def destroy_stair_webs(session: Any, *, current_round: int) -> bool:
    """Destroy stair webs temporarily; they regrow in 10 minutes (100 rounds) while the ward lasts."""
    changed = False
    for _src, area in _active_wards(session):
        if _layer_active(area, "stairs") and not area.meta.get("stairs_webs_destroyed", False):
            area.meta["stairs_webs_destroyed"] = True
            area.meta["stairs_regrow_round"] = int(current_round) + REGROW_ROUNDS
            changed = True
    return changed


def disperse_stinking_cloud(session: Any, *, current_round: int) -> bool:
    """Disperse Stinking Cloud vapors temporarily; they return within 10 minutes (100 rounds)."""
    changed = False
    for _src, area in _active_wards(session):
        if (
            _layer_active(area, "other_effect")
            and area.meta.get("other_effect") == "stinking_cloud"
            and not area.meta.get("stinking_cloud_dispersed", False)
        ):
            area.meta["stinking_cloud_dispersed"] = True
            area.meta["stinking_cloud_return_round"] = int(current_round) + REGROW_ROUNDS
            changed = True
    return changed


def tick_combat_regrowth(session: Any, *, current_round: int) -> list[str]:
    """Regrow destroyed stair webs and dispersed Stinking Cloud vapors once 10 minutes elapse."""
    restored: list[str] = []
    for _src, area in _active_wards(session):
        if (
            _layer_active(area, "stairs")
            and area.meta.get("stairs_webs_destroyed", False)
            and int(current_round) >= int(area.meta.get("stairs_regrow_round", 0))
        ):
            area.meta["stairs_webs_destroyed"] = False
            area.meta["stairs_regrow_round"] = None
            restored.append("stairs")
        if (
            _layer_active(area, "other_effect")
            and area.meta.get("other_effect") == "stinking_cloud"
            and area.meta.get("stinking_cloud_dispersed", False)
            and int(current_round) >= int(area.meta.get("stinking_cloud_return_round", 0))
        ):
            area.meta["stinking_cloud_dispersed"] = False
            area.meta["stinking_cloud_return_round"] = None
            restored.append("stinking_cloud")
    return restored


def evaluate_extra_effect_on_entry(
    session: Any,
    unit: Unit,
    *,
    x: int,
    y: int,
) -> dict[str, Any]:
    """Evaluate the ward's chosen extra effect when `unit` enters (x, y)."""
    for src, area in _active_wards(session):
        if not _layer_active(area, "other_effect"):
            continue
        if is_unit_exempt(area, unit):
            return {"triggered": False, "reason": "exempt"}
        alt = float(getattr(unit, "flight_altitude_feet", 0.0) or 0.0)
        height = int(area.meta.get("height_feet", MAX_HEIGHT_FEET))
        tiles = {(t.x, t.y) for t in area.tiles}
        if not point_in_ward(tiles, x=x, y=y, altitude_feet=alt, height_feet=height):
            continue

        effect = str(area.meta.get("other_effect", ""))
        locs = [(int(p[0]), int(p[1])) for p in area.meta.get("other_effect_locations", [])]
        if locs and (int(x), int(y)) not in locs:
            continue

        dc = int(area.meta.get("spell_save_dc", 15))
        dice = Dice(session.rng)

        if effect == "dancing_lights":
            return {"triggered": True, "effect": "dancing_lights", "illuminated": True}
        if effect == "magic_mouth":
            return {"triggered": True, "effect": "magic_mouth", "message": "Intruder detected!"}
        if effect == "stinking_cloud":
            if area.meta.get("stinking_cloud_dispersed", False):
                return {"triggered": False, "effect": "stinking_cloud", "reason": "dispersed"}
            mod = (unit.constitution - 10) // 2
            roll = dice.d20() + mod
            failed = roll < dc
            if failed:
                session._set_timed(unit, "poisoned", 1)
            return {"triggered": True, "effect": "stinking_cloud", "save_failed": failed, "dc": dc}
        if effect == "gust_of_wind":
            mod = (unit.strength - 10) // 2
            roll = dice.d20() + mod
            failed = roll < dc
            return {
                "triggered": True,
                "effect": "gust_of_wind",
                "save_failed": failed,
                "pushed_feet": 15 if failed else 0,
                "movement_cost_multiplier": 2,
                "dc": dc,
            }
        if effect == "suggestion":
            mod = (unit.wisdom - 10) // 2
            roll = dice.d20() + mod
            failed = roll < dc
            if failed:
                session._set_timed(unit, "charmed", 1)
            return {"triggered": True, "effect": "suggestion", "save_failed": failed, "dc": dc}
    return {"triggered": False, "reason": "none"}


def dispel_guards_and_wards_layer(session: Any, layer: str) -> dict[str, Any]:
    """Dispel one of the 4 effects; Dispel Magic has no effect on Guards and Wards itself (SRD p. 138)."""
    layer_norm = str(layer).strip().lower()
    if layer_norm in ("spell", "guards_and_wards", "all"):
        raise ValueError(
            "Dispel Magic has no effect on Guards and Wards itself; dispel each of its four effects individually "
            "(Spell Descriptions → Guards and Wards, rules/SRD_CC_v5.2.1.pdf, p. 138)."
        )
    if layer_norm not in LAYER_NAMES:
        raise ValueError(f"Unknown Guards and Wards layer: {layer!r} (expected one of {LAYER_NAMES}).")

    for src, area in _active_wards(session):
        layers = dict(area.meta.get("layers", {}))
        if not layers.get(layer_norm, False):
            return {"dispelled": False, "layer": layer_norm, "ended": False}
        layers[layer_norm] = False
        area.meta["layers"] = layers
        remaining = [k for k in LAYER_NAMES if layers.get(k, False)]
        ended = len(remaining) == 0
        if ended:
            src.area_effects = [a for a in src.area_effects if a.id != area.id]
        return {"dispelled": True, "layer": layer_norm, "remaining_layers": remaining, "ended": ended}
    return {"dispelled": False, "layer": layer_norm, "ended": False}


RESOLVERS: tuple[ResolverEntry, ...] = (
    ResolverEntry(
        name=f"c5_l4_l6:{SPELL_ID}",
        phase="mixin",
        order=220,
        match=lambda ability: ability.id == SPELL_ID,
        resolve=resolve_guards_and_wards_combat,
        group="c5_l4_l6",
        catalog_ids=(SPELL_ID,),
    ),
)

__all__ = [
    "RESOLVERS",
    "corridor_obscured_tiles",
    "destroy_stair_webs",
    "dispel_guards_and_wards_layer",
    "disperse_stinking_cloud",
    "evaluate_extra_effect_on_entry",
    "is_door_illusory",
    "is_door_locked",
    "is_stair_webbed",
    "is_unit_exempt",
    "resolve_corridor_intersection",
    "resolve_guards_and_wards_combat",
    "speak_password_in_combat",
    "tick_combat_regrowth",
]
