"""Resolve IR `srd_ref` names against SRD 5.2 monster/item sheets.

Canonical PDF: rules/SRD_CC_v5.2.pdf. Unknown names fail loudly.
"""

from __future__ import annotations

from models import UnitKind


class UnresolvedSrdRef(ValueError):
    """Raised when an IR `srd_ref` is not in the local SRD 5.2 catalog."""


# Exact PDF names → UnitKind. Do not alias similar creatures.
SRD_CREATURE_KIND: dict[str, UnitKind] = {
    "Skeleton": "burial_skeleton",
    "Zombie": "zombie",
    "Ghoul": "ghoul",
    "Specter": "specter",
    "Swarm of Rats": "rat_swarm",
    "Cultist": "cultist",
    "Cultist Fanatic": "cultist_fanatic",
}

SRD_ITEMS: frozenset[str] = frozenset(
    {
        "Potion of Healing",
        "Wand of Magic Missiles",
    }
)


def resolve_creature(srd_ref: str) -> UnitKind:
    kind = SRD_CREATURE_KIND.get(srd_ref)
    if kind is None:
        raise UnresolvedSrdRef(srd_ref)
    return kind


def resolve_item(srd_ref: str) -> str:
    if srd_ref not in SRD_ITEMS:
        raise UnresolvedSrdRef(srd_ref)
    return srd_ref


def assert_ir_srd_refs(srd_refs: list[str]) -> None:
    for name in srd_refs:
        if name in SRD_CREATURE_KIND or name in SRD_ITEMS:
            continue
        raise UnresolvedSrdRef(name)
