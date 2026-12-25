"""Auto-discovery loader for isolated Level 4–6 SRD spell modules.

Each per-spell module ``srd/spells_l4_l6/<spell_id>.py`` may export:

* ``SPELL_SPEC`` (``SpellSpec``) or ``SPELL_SPECS`` (``dict[str, SpellSpec]``)
* ``CLASS_LIST_ENTRIES`` (``dict[str, dict[str, Any]]`` matching ``spell_lists.json``)
* ``install_abilities(abilities, definition) -> None`` (registers spell + any follow-ups)
* Optional ``FOLLOWUP_IDS`` (``Iterable[str]``)
* Optional ``AREA_IDS`` (``Iterable[str]``)
* Optional ``EXPLORATION_IDS`` (``Iterable[str]``)
* Optional ``ICON_IDS`` (``Iterable[str]``, defaults to each ``SPELL_SPEC.id``)
* Optional ``granted_followups(unit) -> Iterable[str]`` (called from
  ``srd.abilities.granted_ability_ids_for`` to surface active Concentration/status
  follow-up actions without editing ``srd/abilities.py``)

Wired once into ``srd/c5_l4_l6_spells.py`` and ``srd/abilities.py`` so parallel
spell tickets never collide on shared files.
"""
from __future__ import annotations

import importlib
import pkgutil
from types import ModuleType
from typing import Any

_CACHE: tuple[ModuleType, ...] | None = None


def discover_modules() -> tuple[ModuleType, ...]:
    """Import and return all non-private per-spell modules in sorted order."""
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


def collect_specs() -> dict[str, Any]:
    out: dict[str, Any] = {}
    for mod in discover_modules():
        spec = getattr(mod, "SPELL_SPEC", None)
        if spec is not None:
            out[spec.id] = spec
        specs = getattr(mod, "SPELL_SPECS", None)
        if specs:
            out.update(specs)
    return out


def collect_class_list_entries() -> dict[str, dict[str, Any]]:
    out: dict[str, dict[str, Any]] = {}
    for mod in discover_modules():
        entries = getattr(mod, "CLASS_LIST_ENTRIES", None)
        if entries:
            out.update(entries)
    return out


def collect_id_set(attr: str) -> frozenset[str]:
    out: set[str] = set()
    for mod in discover_modules():
        vals = getattr(mod, attr, None)
        if vals:
            out.update(vals)
    return frozenset(out)


def collect_icon_ids() -> tuple[str, ...]:
    out: list[str] = []
    for mod in discover_modules():
        icons = getattr(mod, "ICON_IDS", None)
        if icons is not None:
            out.extend(icons)
        else:
            spec = getattr(mod, "SPELL_SPEC", None)
            if spec is not None:
                out.append(spec.id)
            specs = getattr(mod, "SPELL_SPECS", None)
            if specs:
                out.extend(specs.keys())
    return tuple(dict.fromkeys(out))


def install_all_abilities(abilities: dict[str, Any], definition: Any) -> None:
    for mod in discover_modules():
        installer = getattr(mod, "install_abilities", None)
        if callable(installer):
            installer(abilities, definition)
            continue
        defs = getattr(mod, "ABILITY_DEFS", None)
        if callable(defs):
            defs(abilities, definition)
        elif isinstance(defs, dict):
            for aid, item in defs.items():
                abilities[aid] = definition(**item) if isinstance(item, dict) else item
        elif defs:
            for item in defs:
                ab = definition(**item) if isinstance(item, dict) else item
                abilities[ab.id] = ab


def dynamic_followups(unit: Any) -> tuple[str, ...]:
    out: list[str] = []
    for mod in discover_modules():
        fn = getattr(mod, "granted_followups", None)
        if callable(fn):
            out.extend(fn(unit))
    return tuple(dict.fromkeys(out))
