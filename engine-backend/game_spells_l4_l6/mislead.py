"""Combat resolver and runtime hooks for Mislead (TKT-88).

Spell Descriptions -> Mislead, rules/SRD_CC_v5.2.pdf, p. 150:
  - Action, Self, S, Concentration up to 1 hour (600 rounds).
  - Grants Invisible condition on caster + creates intangible, invulnerable
    illusory double (`AreaEffect`, never collides or takes damage).
  - Attacking, dealing damage, or casting a spell breaks invisibility while
    leaving the independent double and Concentration intact.
  - Magic action (`mislead_move`, 0 slots) moves the double up to 2x Speed.
  - Ending Concentration removes the double, ends Mislead invisibility, and
    restores the normal view.
"""
from __future__ import annotations

from typing import TYPE_CHECKING, Any

from game_ability_dispatch import ResolverEntry
from models import AreaEffect, GameState, ImpactSpec, Unit, Vec2
from srd.c5_l4_l6_spells import get_spell_slots
from srd.spells_l4_l6.mislead import (
    MISLEAD_DURATION_ROUNDS,
    MISLEAD_ID,
    MISLEAD_INVIS_STATUS,
    MISLEAD_MOVE_ID,
    active_mislead_double,
    mislead_double_speed_squares,
    mislead_senses_origin,
)
from srd.status import remove_status, sync_status

if TYPE_CHECKING:
    from game import GameSession


def break_mislead_invisibility(session: GameSession, caster: Unit, *, reason: str = "action") -> bool:
    """Break Mislead's Invisible condition while leaving the independent double intact (p. 150)."""
    had_invis = any(
        s.get("spell") == MISLEAD_INVIS_STATUS for s in getattr(caster, "status_sources", [])
    )
    if not had_invis:
        return False
    remove_status(caster, spell=MISLEAD_INVIS_STATUS)
    sync_status(caster)
    meta = caster.spell_modifiers.get(MISLEAD_ID)
    if isinstance(meta, dict):
        meta["invisibility_active"] = False
    session._push_log(
        "buff",
        actor=caster.name,
        attack_name="Mislead",
        text=f"{caster.name}'s Mislead invisibility ends after {reason}; the illusory double remains.",
    )
    return True


def resolve_mislead(
    session: GameSession,
    caster: Unit,
    ability: Any,
    _targets: Any = (),
    *,
    aim: Vec2 | None = None,
) -> GameState:
    """Cast Mislead (p. 150, rules/SRD_CC_v5.2.pdf)."""
    del aim
    # Atomic slot pre-check before spending Action.
    min_rank = max(5, int(ability.slot_level or 5))
    requested = getattr(ability, "paid_slot_level", None)
    if requested is not None:
        if int(requested) < min_rank or get_spell_slots(caster, int(requested)) <= 0:
            raise ValueError(f"No level {requested} spell slot available.")
    elif not any(get_spell_slots(caster, lvl) > 0 for lvl in range(min_rank, 10)):
        raise ValueError(f"No level {min_rank}+ spell slot available.")

    rank = session._spend_l4_l6_cast(caster, ability)
    session._begin_concentration(caster, ability, [caster])
    caster.concentration_rounds_left = MISLEAD_DURATION_ROUNDS

    origin = Vec2(x=caster.position.x, y=caster.position.y)
    double_area = AreaEffect(
        id=f"{MISLEAD_ID}:{caster.id}",
        ability_id=MISLEAD_ID,
        source_id=caster.id,
        slot_level=rank,
        origin=origin,
        tiles=[origin],
        meta={
            "intangible": True,
            "invulnerable": True,
            "senses_active": True,
            "rounds_left": MISLEAD_DURATION_ROUNDS,
        },
    )
    caster.area_effects = [a for a in caster.area_effects if a.ability_id != MISLEAD_ID] + [double_area]
    if MISLEAD_ID not in caster.conditions:
        caster.conditions.append(MISLEAD_ID)

    # Grant Invisible condition separately from the double so breaking invisibility keeps the double.
    session._add_status(
        caster,
        caster,
        MISLEAD_INVIS_STATUS,
        ["invisible"],
        rounds=MISLEAD_DURATION_ROUNDS,
        concentration=False,
    )
    caster.spell_modifiers[MISLEAD_ID] = {
        "invisibility_active": True,
        "double_x": origin.x,
        "double_y": origin.y,
        "senses_active": True,
    }

    session._disarm()
    session.show_deployment_zone = False
    session._refresh_area_projection()
    session._push_log(
        "buff",
        actor=caster.name,
        attack_name=ability.label,
        text=(
            f"{caster.name} casts Mislead: becomes Invisible and leaves an intangible, "
            f"invulnerable illusory double at ({origin.x}, {origin.y})."
        ),
    )
    session._queue_ability_playback(
        caster,
        caster,
        ability=ability,
        outcome="hit",
        impact=ImpactSpec(
            style="buff",
            asset=MISLEAD_ID,
            origin=origin,
            target=origin,
            tiles=[origin],
        ),
        target_ids=[caster.id],
    )
    return session.to_state()


def resolve_mislead_move(
    session: GameSession,
    caster: Unit,
    ability: Any,
    _targets: Any = (),
    *,
    aim: Vec2 | None = None,
) -> GameState:
    """Magic action (0 slots): move the illusory double up to 2x caster's Speed."""
    del ability
    area = active_mislead_double(caster)
    if area is None:
        raise ValueError("You are not concentrating on Mislead.")
    if aim is None:
        raise ValueError("Choose a destination tile for your illusory double.")
    if not (0 <= aim.x < session.grid.width and 0 <= aim.y < session.grid.height):
        raise ValueError("Destination tile is outside the arena.")
    max_sq = mislead_double_speed_squares(caster)
    dist_sq = max(abs(aim.x - area.origin.x), abs(aim.y - area.origin.y))
    if dist_sq > max_sq:
        raise ValueError(
            f"Illusory double can move at most {max_sq * 5} feet (twice your Speed) per Magic action."
        )
    if not caster.action_available:
        raise ValueError("Moving the illusory double requires your Magic action.")

    session._consume_action(caster, magic=True)
    area.origin = Vec2(x=aim.x, y=aim.y)
    area.tiles = [Vec2(x=aim.x, y=aim.y)]
    meta = caster.spell_modifiers.setdefault(MISLEAD_ID, {})
    meta["double_x"] = aim.x
    meta["double_y"] = aim.y
    session._disarm()
    session._refresh_area_projection()
    session._push_log(
        "buff",
        actor=caster.name,
        attack_name="Move Illusory Double",
        text=f"{caster.name} moves the Mislead illusory double to ({aim.x}, {aim.y}).",
    )
    return session.to_state()


def on_end_concentration(
    session: GameSession,
    caster_id: str,
    ability_id: str,
    *,
    full_duration_elapsed: bool = False,
) -> None:
    """Remove the illusory double, end Mislead invisibility, and restore normal view."""
    del full_duration_elapsed
    if ability_id != MISLEAD_ID:
        return
    caster = session.units.get(str(caster_id))
    if caster is None:
        return
    caster.area_effects = [a for a in caster.area_effects if a.ability_id != MISLEAD_ID]
    caster.conditions = [c for c in caster.conditions if c != MISLEAD_ID]
    remove_status(caster, spell=MISLEAD_INVIS_STATUS)
    sync_status(caster)
    caster.spell_modifiers.pop(MISLEAD_ID, None)
    session._refresh_area_projection()


def valid_area_origins(session: GameSession, caster: Unit, ability: Any) -> list[tuple[int, int]] | None:
    """Return all in-bounds tiles within 2x Speed of the illusory double (intangible)."""
    if ability.id != MISLEAD_MOVE_ID:
        return None
    origin = mislead_senses_origin(caster)
    if origin is None:
        return []
    ox, oy = origin
    max_sq = mislead_double_speed_squares(caster)
    return [
        (x, y)
        for x in range(max(0, ox - max_sq), min(session.grid.width, ox + max_sq + 1))
        for y in range(max(0, oy - max_sq), min(session.grid.height, oy + max_sq + 1))
    ]


def area_preview(
    session: GameSession, caster: Unit, ability: Any, aim: Vec2
) -> tuple[list[tuple[int, int]], list[Unit]] | None:
    """Preview the illusory double's destination tile."""
    del session, caster
    if ability.id != MISLEAD_MOVE_ID:
        return None
    return [(aim.x, aim.y)], []


RESOLVERS: tuple[ResolverEntry, ...] = (
    ResolverEntry(
        name=f"c5_l4_l6:{MISLEAD_ID}",
        phase="mixin",
        order=220,
        match=lambda ability: ability.id == MISLEAD_ID,
        resolve=resolve_mislead,
        group="c5_l4_l6",
        catalog_ids=(MISLEAD_ID,),
    ),
    ResolverEntry(
        name=f"c5_l4_l6:{MISLEAD_MOVE_ID}",
        phase="mixin",
        order=220,
        match=lambda ability: ability.id == MISLEAD_MOVE_ID,
        resolve=resolve_mislead_move,
        group="c5_l4_l6",
        catalog_ids=(MISLEAD_MOVE_ID,),
    ),
)
