"""Auto-discovery loader for isolated Level 4–6 exploration/world spell consumers.

Each per-spell module ``adventure/world_spells_l4_l6/<spell_id>.py`` may export:

* ``utility_actions(session, units) -> list[WorldActionView]``
* ``handle_action(session, action_id, *, spell_id, caster, target, units) -> bool``
  (invoked for ``spell-w5:<spell_id>:<caster>[:<target>]`` actions)
* Optional ``handle_world_action(session, action_id) -> bool`` (for custom action
  ID prefixes outside ``spell-w5:``)
* Optional ``tick_effects(session, rounds) -> None``
"""
from __future__ import annotations

import importlib
import pkgutil
from types import ModuleType
from typing import Any

_CACHE: tuple[ModuleType, ...] | None = None


def discover_modules() -> tuple[ModuleType, ...]:
    """Import and return all non-private per-spell world modules in sorted order."""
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


def collect_utility_actions(session: Any, units: dict[str, Any]) -> list[Any]:
    rows: list[Any] = []
    for mod in discover_modules():
        fn = getattr(mod, "utility_actions", None)
        if callable(fn):
            rows.extend(fn(session, units))
    return rows


def dispatch_spell_w5_action(
    session: Any,
    action_id: str,
    *,
    spell_id: str,
    caster: Any,
    target: Any,
    units: dict[str, Any],
) -> bool:
    for mod in discover_modules():
        fn = getattr(mod, "handle_action", None)
        if callable(fn) and fn(
            session,
            action_id,
            spell_id=spell_id,
            caster=caster,
            target=target,
            units=units,
        ):
            return True
    return False


def dispatch_custom_world_action(session: Any, action_id: str) -> bool:
    for mod in discover_modules():
        fn = getattr(mod, "handle_world_action", None)
        if callable(fn) and fn(session, action_id):
            return True
    return False


def run_tick_effects(session: Any, rounds: int) -> None:
    for mod in discover_modules():
        fn = getattr(mod, "tick_effects", None)
        if callable(fn):
            fn(session, rounds)
