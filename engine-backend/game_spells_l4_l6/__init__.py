"""Auto-discovery loader for isolated Level 4–6 combat spell resolvers and hooks.

Each per-spell module ``game_spells_l4_l6/<spell_id>.py`` may export:

* ``RESOLVERS`` (``tuple[ResolverEntry, ...]``): merged into
  ``game_ability_dispatch.C5_L4_L6_ABILITY_ENTRIES`` (and therefore into
  ``DEFAULT_ABILITY_REGISTRY``).
* Optional lifecycle hook callables invoked by ``C5L4L6Mixin``:
  - ``on_turn_start(session, unit) -> None``
  - ``on_turn_end(session, unit) -> None``
  - ``on_end_concentration(session, caster_id, ability_id, *, full_duration_elapsed=False) -> None``
  - ``on_damage(session, unit, amount, *, source=None, melee=False) -> None``
  - ``on_unit_moved(session, unit) -> None``
  - ``area_preview(session, caster, ability, aim) -> tuple[list[tuple[int, int]], list[Unit]] | None``
  - ``valid_area_origins(session, caster, ability) -> list[tuple[int, int]] | None``
"""
from __future__ import annotations

import importlib
import pkgutil
from types import ModuleType
from typing import Any

_CACHE: tuple[ModuleType, ...] | None = None


def discover_modules() -> tuple[ModuleType, ...]:
    """Import and return all non-private per-spell combat modules in sorted order."""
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
        for hook in getattr(mod, "TURN_START_HOOKS", ()) or ():
            if callable(hook) and hook is not fn:
                hook(session, unit)


def run_turn_end(session: Any, unit: Any) -> None:
    for mod in discover_modules():
        fn = getattr(mod, "on_turn_end", None)
        if callable(fn):
            fn(session, unit)
        for hook in getattr(mod, "TURN_END_HOOKS", ()) or ():
            if callable(hook) and hook is not fn:
                hook(session, unit)


def run_end_concentration(
    session: Any, caster_id: str, ability_id: str, *, full_duration_elapsed: bool = False
) -> None:
    for mod in discover_modules():
        fn = getattr(mod, "on_end_concentration", None)
        if callable(fn):
            fn(session, caster_id, ability_id, full_duration_elapsed=full_duration_elapsed)
        for hook in getattr(mod, "CONCENTRATION_END_HOOKS", ()) or ():
            if callable(hook) and hook is not fn:
                hook(session, caster_id, ability_id, full_duration_elapsed=full_duration_elapsed)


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
        for hook in getattr(mod, "MOVEMENT_HOOKS", ()) or ():
            if callable(hook) and hook is not fn:
                hook(session, unit)


def run_attack_hit(
    session: Any, attacker: Any, defender: Any, *, dice: Any, critical: bool = False
) -> None:
    """Invoke optional per-spell ATTACK_HIT_HOOKS / on_attack_hit after weapon or spell attack hits."""
    for mod in discover_modules():
        fn = getattr(mod, "on_attack_hit", None)
        if callable(fn):
            fn(session, attacker, defender, dice=dice, critical=critical)
        for hook in getattr(mod, "ATTACK_HIT_HOOKS", ()) or ():
            if callable(hook) and hook is not fn:
                hook(session, attacker, defender, dice=dice, critical=critical)


def collect_difficult_terrain(session: Any, unit: Any) -> set[tuple[int, int]]:
    """Collect optional per-spell DIFFICULT_TERRAIN_HOOKS cells affecting ``unit``."""
    cells: set[tuple[int, int]] = set()
    for mod in discover_modules():
        fn = getattr(mod, "difficult_terrain_for_unit", None)
        if callable(fn):
            cells.update(fn(session, unit) or ())
        for hook in getattr(mod, "DIFFICULT_TERRAIN_HOOKS", ()) or ():
            if callable(hook) and hook is not fn:
                cells.update(hook(session, unit) or ())
    return cells


def collect_blocked_movement(session: Any, unit: Any) -> set[tuple[int, int]]:
    """Collect optional per-spell BLOCKED_MOVEMENT_HOOKS cells blocking ``unit``."""
    cells: set[tuple[int, int]] = set()
    units = session.units.values()
    for mod in discover_modules():
        for hook in getattr(mod, "BLOCKED_MOVEMENT_HOOKS", ()) or ():
            if callable(hook):
                cells.update(hook(unit, units) or ())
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
    """Return a denial reason if any per-spell ATTACK_GATE_HOOKS blocks this attack."""
    units = session.units.values() if hasattr(session, "units") else session
    for mod in discover_modules():
        for hook in getattr(mod, "ATTACK_GATE_HOOKS", ()) or ():
            if callable(hook):
                reason = hook(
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
