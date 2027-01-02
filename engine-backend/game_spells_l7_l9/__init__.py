"""Auto-discovery loader and lifecycle hooks for Level 7–9 SRD 5.2 spell resolvers.

Canonical authority: Spell Descriptions (pp. 108–175), rules/SRD_CC_v5.2.pdf;
verbatim CC-BY-4.0 attribution in repo-root NOTICE.
"""
from __future__ import annotations

import importlib
import pkgutil
from types import ModuleType
from typing import Any

_CACHE: tuple[ModuleType, ...] | None = None


def discover_modules() -> tuple[ModuleType, ...]:
    """Import and return all non-private Level 7–9 resolver modules in sorted order."""
    global _CACHE
    if _CACHE is not None:
        return _CACHE
    modules: list[ModuleType] = []
    for info in sorted(pkgutil.iter_modules(__path__), key=lambda item: item.name):
        if info.name.startswith("_"):
            continue
        modules.append(importlib.import_module(f"{__name__}.{info.name}"))
    _CACHE = tuple(modules)
    return _CACHE


def collect_resolvers() -> tuple[Any, ...]:
    entries: list[Any] = []
    for mod in discover_modules():
        resolvers = getattr(mod, "RESOLVERS", None)
        if resolvers:
            entries.extend(resolvers)
    return tuple(entries)


def run_turn_start(session: Any, unit: Any) -> None:
    for mod in discover_modules():
        fn = getattr(mod, "on_turn_start", None)
        if callable(fn):
            fn(session, unit)


def run_turn_end(session: Any, unit: Any) -> None:
    for mod in discover_modules():
        fn = getattr(mod, "on_turn_end", None)
        if callable(fn):
            fn(session, unit)


def run_end_concentration(
    session: Any, caster_id: str, ability_id: str, *, full_duration_elapsed: bool = False
) -> None:
    for mod in discover_modules():
        fn = getattr(mod, "on_end_concentration", None)
        if callable(fn):
            fn(session, caster_id, ability_id, full_duration_elapsed=full_duration_elapsed)


def run_on_damage(
    session: Any, unit: Any, amount: int, *, source: Any = None, melee: bool = False
) -> None:
    for mod in discover_modules():
        fn = getattr(mod, "on_damage", None)
        if callable(fn):
            fn(session, unit, amount, source=source, melee=melee)


def run_on_unit_moved(session: Any, unit: Any) -> None:
    for mod in discover_modules():
        fn = getattr(mod, "on_unit_moved", None)
        if callable(fn):
            fn(session, unit)


def run_attack_hit(
    session: Any, attacker: Any, defender: Any, *, dice: Any, critical: bool = False, melee: bool = True
) -> None:
    for mod in discover_modules():
        fn = getattr(mod, "on_attack_hit", None)
        if callable(fn):
            fn(session, attacker, defender, dice=dice, critical=critical, melee=melee)


def collect_difficult_terrain(session: Any, unit: Any) -> set[tuple[int, int]]:
    cells: set[tuple[int, int]] = set()
    for mod in discover_modules():
        fn = getattr(mod, "difficult_terrain_for_unit", None)
        if callable(fn):
            cells.update(fn(session, unit) or ())
    return cells


def collect_blocked_movement(session: Any, unit: Any) -> set[tuple[int, int]]:
    cells: set[tuple[int, int]] = set()
    units = session.units.values()
    for mod in discover_modules():
        fn = getattr(mod, "blocked_movement_for_unit", None)
        if callable(fn):
            cells.update(fn(unit, units, session) or ())
    return cells


def check_attack_blocked(
    session: Any,
    attacker: Any,
    defender: Any,
    *,
    is_spell: bool = False,
    is_ranged: bool = False,
    has_reach: bool = False,
) -> str | None:
    units = session.units.values() if hasattr(session, "units") else session
    for mod in discover_modules():
        fn = getattr(mod, "attack_blocked_reason", None)
        if callable(fn):
            reason = fn(
                attacker,
                defender,
                units,
                is_spell=is_spell,
                is_ranged=is_ranged,
                has_reach=has_reach,
            )
            if reason:
                return reason
    return None


def check_spell_blocked(
    session: Any,
    caster: Any,
    ability: Any,
    target_cells: set[tuple[int, int]],
    *,
    targets: list[Any] = (),
) -> str | None:
    """Block spells prevented by Antimagic Field, Forcecage (box), Prismatic Wall (Indigo), or Mind Blank."""
    for mod in discover_modules():
        fn = getattr(mod, "spell_blocked_reason", None)
        if callable(fn):
            reason = fn(session, caster, ability, target_cells, targets=list(targets))
            if reason:
                return reason
    return None


def check_teleport_blocked(session: Any, unit: Any, dest: tuple[int, int]) -> str | None:
    """Enforce Antimagic Field teleportation block and Forcecage CHA save to teleport out."""
    for mod in discover_modules():
        fn = getattr(mod, "teleport_blocked_reason", None)
        if callable(fn):
            reason = fn(session, unit, dest)
            if reason:
                return reason
    return None


def notify_time_stop_affect(session: Any, caster: Any, affected_units: list[Any]) -> bool:
    """Break Time Stop if `caster` affects another creature during stopped time (SRD p. 169)."""
    if caster is None:
        return False
    ts = (getattr(caster, "spell_modifiers", None) or {}).get("time_stop")
    if not isinstance(ts, dict) or int(ts.get("turns_left", 0)) <= 0:
        return False
    others = [u for u in affected_units if u is not None and getattr(u, "id", None) != caster.id and getattr(u, "controller", "") != "scenery"]
    if not others:
        return False
    caster.spell_modifiers.pop("time_stop", None)
    caster.conditions = [c for c in caster.conditions if c != "time_stop"]
    names = ", ".join(u.name for u in others[:3])
    session._push_log(
        "spell",
        actor=caster.name,
        attack_name="Time Stop",
        text=f"Time Stop ends immediately because {caster.name}'s action affects {names}!",
    )
    return True


def run_area_preview(session: Any, caster: Any, ability: Any, aim: Any) -> Any:
    for mod in discover_modules():
        fn = getattr(mod, "area_preview", None)
        if callable(fn):
            res = fn(session, caster, ability, aim)
            if res is not None:
                return res
    return None


def run_valid_area_origins(session: Any, caster: Any, ability: Any) -> list[tuple[int, int]] | None:
    for mod in discover_modules():
        fn = getattr(mod, "valid_area_origins", None)
        if callable(fn):
            res = fn(session, caster, ability)
            if res is not None:
                return res
    return None
