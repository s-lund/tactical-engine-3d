"""Combat dispatch guard & carryover helper for Planar Binding (SRD 5.2, pp. 152-153).

Rules baseline:
- Spell Descriptions -> Planar Binding, rules/SRD_CC_v5.2.pdf, pp. 152-153.
- Casting a Spell -> Longer Casting Times, rules/SRD_CC_v5.2.pdf, p. 105.
See NOTICE for verbatim CC-BY-4.0 attribution.

Planar Binding has a 1-hour casting time and is combat-restricted. This module
registers an explicit fail-closed ResolverEntry in the C5 L4-L6 combat registry
and provides a helper to carry an active 'accompany'-service bound creature
into tactical combat on the single campaign world clock.
"""
from __future__ import annotations

from typing import Any

from game_ability_dispatch import ResolverEntry
from models import GameState, Unit, Vec3
from srd.spells_l4_l6.planar_binding import SPELL_ID


def _resolve_planar_binding_combat(
    session: Any,
    caster: Unit,
    ability: Any,
    targets: Any,
    *,
    aim: Any = None,
) -> GameState:
    """Fail-closed combat guard: 1-hour casting time cannot be cast in tactical combat."""
    del session, caster, ability, targets, aim
    raise ValueError(
        "Planar Binding has a 1-hour casting time and cannot be cast during tactical combat."
    )


def apply_bound_companion_to_combat(world_session: Any, combat_session: Any) -> list[str]:
    """Carry active 'accompany' bound creatures from world_session into combat_session.

    Respects the single campaign world clock (world_session.elapsed_rounds < expires_round)
    and never duplicates an already-present bound ally.
    """
    eq = getattr(world_session, "equipment_state", None)
    if not isinstance(eq, dict):
        return []
    bindings = eq.get("planar_bindings")
    if not isinstance(bindings, dict):
        return []
    now = int(getattr(world_session, "elapsed_rounds", 0))
    added: list[str] = []
    for binding_id, row in sorted(bindings.items()):
        if not isinstance(row, dict) or not row.get("active"):
            continue
        if row.get("service_id") != "accompany":
            continue
        if now >= int(row.get("expires_round", 0)):
            continue
        unit_id = f"planar_bound:{binding_id}"
        if unit_id in combat_session.units:
            continue
        # Place near caster or first player unit
        caster_unit = combat_session.units.get(str(row.get("caster_id", "")))
        anchor = (
            caster_unit.position
            if caster_unit is not None
            else Vec3(x=1, y=1, z=0)
        )
        ally = Unit(
            id=unit_id,
            name=f"{row.get('target_name', 'Bound Outsider')} (Bound)",
            kind="water_elemental",
            controller="player",
            position=Vec3(x=anchor.x + 1, y=anchor.y, z=anchor.z),
            facing="E",
            hp=45,
            hp_max=45,
            ac=14,
            speed=6,
            creature_type=str(row.get("creature_type", "elemental")),
        )
        ally.spell_modifiers[SPELL_ID] = {
            "binding_id": binding_id,
            "caster_id": row.get("caster_id"),
            "service_id": "accompany",
            "hostile_twist": bool(row.get("hostile_twist", False)),
            "expires_round": int(row.get("expires_round", 0)),
        }
        combat_session.units[unit_id] = ally
        if hasattr(combat_session, "turn_order") and unit_id not in combat_session.turn_order:
            combat_session.turn_order.append(unit_id)
        added.append(unit_id)
    return added


RESOLVERS: tuple[ResolverEntry, ...] = (
    ResolverEntry(
        name="c5_l4_l6:planar_binding",
        phase="mixin",
        order=236,
        match=lambda ability: ability.id == SPELL_ID,
        resolve=_resolve_planar_binding_combat,
        group="c5_l4_l6",
        catalog_ids=(SPELL_ID,),
    ),
)
