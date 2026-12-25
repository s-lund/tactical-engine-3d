"""Antilife Shell (Level 5 Abjuration, Druid) — combat resolver and movement/concentration hooks (TKT-79).

Canonical source: Spell Descriptions -> Antilife Shell (p. 109),
rules/SRD_CC_v5.2.pdf (SRD 5.2); attribution in repo-root NOTICE.
"""
from __future__ import annotations

from typing import Any

from game_ability_dispatch import ResolverEntry
from models import AreaEffect, GameState, ImpactSpec, Unit, Vec2
from srd.c5_l3_spells import emanation_cells
from srd.spells_l4_l6.antilife_shell import (
    ANTILIFE_SHELL_DURATION_ROUNDS,
    ANTILIFE_SHELL_RADIUS_SQUARES,
    active_antilife_shell_area,
    antilife_shell_blocked_cells_for,
    antilife_shell_blocks_attack,
    is_antilife_shell_affected,
)
from srd.status import remove_status


def resolve_antilife_shell(
    session: Any,
    caster: Unit,
    ability: Any,
    targets: list[Unit],
    *,
    aim: Vec2 | None = None,
) -> GameState:
    """Cast Antilife Shell (p. 109, rules/SRD_CC_v5.2.pdf): 10-ft Emanation, Conc 1 hr."""
    del targets, aim
    rank = session._spend_l4_l6_cast(caster, ability)
    session._disarm()
    session.show_deployment_zone = False

    cells = emanation_cells(caster, ANTILIFE_SHELL_RADIUS_SQUARES, session.grid)
    caster.area_effects = [a for a in caster.area_effects if a.ability_id != "antilife_shell"]
    caster.area_effects.append(AreaEffect(
        id=f"antilife-shell-{caster.id}",
        ability_id="antilife_shell",
        source_id=caster.id,
        slot_level=rank,
        label="Antilife Shell",
        origin=Vec2(x=caster.position.x, y=caster.position.y),
        tiles=[Vec2(x=x, y=y) for x, y in cells],
        color="#38bdf8",
        meta={"caster_id": caster.id, "radius_squares": ANTILIFE_SHELL_RADIUS_SQUARES},
    ))
    session._add_status(
        caster, caster, "antilife_shell", ["antilife_shell"],
        rounds=ANTILIFE_SHELL_DURATION_ROUNDS, concentration=True,
    )
    session._begin_concentration(caster, ability, [])
    caster.spell_modifiers["antilife_shell"] = {
        "caster_id": caster.id,
        "radius_squares": ANTILIFE_SHELL_RADIUS_SQUARES,
    }
    session._refresh_area_projection()
    session._push_log(
        "buff", actor=caster.name, attack_name=ability.label,
        text=f"{caster.name} raises an Antilife Shell (10-ft Emanation, Concentration 1 hour).",
    )
    session._queue_ability_playback(
        caster, caster, ability=ability, outcome="hit",
        impact=ImpactSpec(
            style="buff", asset="antilife_shell",
            origin=Vec2(x=caster.position.x, y=caster.position.y),
            target=Vec2(x=caster.position.x, y=caster.position.y),
        ),
    )
    return session.to_state()


def on_unit_moved(session: Any, unit: Unit) -> None:
    """Recenter Antilife Shell when caster moves; end immediately if forcing an affected creature across."""
    area = active_antilife_shell_area(unit)
    if area is None:
        return
    old_cells = {(t.x, t.y) for t in area.tiles}
    new_cells = set(emanation_cells(unit, ANTILIFE_SHELL_RADIUS_SQUARES, session.grid))

    # SRD p. 109: "If you move so that an affected creature is forced to pass through the barrier, the spell ends."
    for other in list(session.units.values()):
        if not is_antilife_shell_affected(other, unit.id):
            continue
        o_cells = set(other.occupied_cells())
        was_inside = bool(o_cells & old_cells)
        now_inside = bool(o_cells & new_cells)
        if was_inside != now_inside:
            session._push_log(
                "buff", actor=unit.name, target=other.name, attack_name="Antilife Shell",
                text=(
                    f"{unit.name}'s movement forces {other.name} through the Antilife Shell — "
                    "the barrier immediately collapses!"
                ),
            )
            session._end_concentration(unit.id)
            return

    area.origin = Vec2(x=unit.position.x, y=unit.position.y)
    area.tiles = [Vec2(x=x, y=y) for x, y in sorted(new_cells)]
    session._refresh_area_projection()


def on_end_concentration(
    session: Any, caster_id: str, ability_id: str, *, full_duration_elapsed: bool = False
) -> None:
    del full_duration_elapsed
    if ability_id != "antilife_shell":
        return
    caster = session.units.get(caster_id)
    if caster is None:
        return
    caster.area_effects = [a for a in caster.area_effects if a.ability_id != "antilife_shell"]
    remove_status(caster, spell="antilife_shell", source=caster_id)
    caster.conditions = [c for c in caster.conditions if c != "antilife_shell"]
    caster.spell_modifiers.pop("antilife_shell", None)
    session._refresh_area_projection()


RESOLVERS: tuple[ResolverEntry, ...] = (
    ResolverEntry(
        name="c5_l4_l6:antilife_shell",
        phase="mixin",
        order=220,
        group="c5_l4_l6",
        catalog_ids=("antilife_shell",),
        match=lambda ability: ability.id == "antilife_shell",
        resolve=resolve_antilife_shell,
    ),
)

BLOCKED_MOVEMENT_HOOKS = (antilife_shell_blocked_cells_for,)
ATTACK_GATE_HOOKS = (antilife_shell_blocks_attack,)
