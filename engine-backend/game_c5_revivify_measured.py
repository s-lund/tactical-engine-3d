"""Read-only actual measured touch for the reviewed Revivify consumer.

Revivify p159, Range -> Touch p105, Targets -> A Clear Path p106,
rules/SRD_CC_v5.2.pdf; see NOTICE. The released occupied-cell/absolute-foot
metric is the reviewed engine adaptation, not a grant of flight or body authority.
Native corpse, deadline, material and consent guards remain with Revivify.
"""
from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from game import GameSession
    from models import Unit


def measured_revivify_touch_reason(
    game: GameSession, caster: Unit, target: Unit,
) -> str | None:
    """Admit exact released hero bodies, then check five-foot physical touch.

    Invalid measured inputs raise the released admission error. No planar
    fallback, visibility requirement, spell eligibility or mutable witness is
    supplied here. Root calls this only after the original Revivify guards.
    """
    if getattr(game, '_botanical_scene_owner', None) is not None:
        from game_botanical_support_actions import actual_support_touch_clear
        return None if actual_support_touch_clear(game, caster, target) else 'The body is outside clear touch reach.'
    from adventure.botanical_runtime_bodies import runtime_body_facts
    from adventure.botanical_flight_reach import footprint_distance_feet
    from adventure.botanical_sight import clear_path

    runtime_body_facts(game, caster, require_hero=True)
    runtime_body_facts(game, target, require_hero=True)
    context = game.botanical_context
    if footprint_distance_feet(context.geometry, caster, target) > 5:
        return 'The body is outside clear touch reach.'
    if not clear_path(context, caster, target, game.units.values()):
        return 'The body is outside clear touch reach.'
    return None
