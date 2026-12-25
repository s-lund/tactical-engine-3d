"""Exact botanical traits and printed start-of-turn recharge preparation.

Limited Usage / Recharge X–Y p254 and Giant Spider pp350–351,
rules/SRD_CC_v5.2.pdf; see NOTICE. This helper is not an installed Web action,
AI policy, path/ceiling consumer or registered web-contact implementation.
"""
from __future__ import annotations

from typing import TYPE_CHECKING

from models import Unit
from srd.dice import Dice
from srd.monsters_v6 import GIANT_SPIDER, block_for

if TYPE_CHECKING:
    from game import GameSession

MONSTER_WEB_USE = 'block:monster_web'


def _exact_spider(unit: Unit) -> bool:
    return unit.kind == 'giant_spider_natural' and block_for(unit) is GIANT_SPIDER


def botanical_climb_speed_feet(unit: Unit) -> int:
    """Printed Climb Speed only; current speed/cost/path still need real callers."""
    from srd.wild_shape import active_form
    form = active_form(unit)
    if form is not None:
        return form.climb
    return GIANT_SPIDER.climb_feet if _exact_spider(unit) else 0


def is_spider_climber(unit: Unit) -> bool:
    """Printed no-check trait, not general ceiling occupancy or collision bypass."""
    return _exact_spider(unit) and 'spider_climb' in GIANT_SPIDER.traits


def is_web_walker(unit: Unit) -> bool:
    """Printed trait membership; actual same-ID contact/restrictions are separate."""
    return _exact_spider(unit) and 'web_walker' in GIANT_SPIDER.traits


def _web_use(unit: Unit) -> int:
    value = unit.feature_uses.get(MONSTER_WEB_USE, 1)
    if type(value) is not int or value not in (0, 1):
        raise ValueError('botanical_invalid_monster_web_use')
    return value


def monster_web_available(unit: Unit) -> bool:
    """Fresh source block starts available; only a committed legal Web spends it."""
    return _exact_spider(unit) and _web_use(unit) == 1


def start_botanical_turn(game: GameSession, unit: Unit) -> None:
    """One real d6 at the actual start seam, including an already ready Spider.

    The integrator calls this once from `_start_individual_turn`, after setting
    the actual active Unit. Planners, projections and playback never call it.
    Literal Recharge X–Y preserves an already available use on a failed roll;
    faces5–6 restore an expended use. Incapacitated does not cancel recharge.
    The future actual monster-rest consumer, if exposed, owns rest recharge;
    hero-rest metadata cannot mutate a monster use. No spend or save is faked.
    """
    if not _exact_spider(unit):
        return
    from game import GameSession
    if not isinstance(game, GameSession):
        raise ValueError('botanical_recharge_requires_actual_game')
    if game.units.get(unit.id) is not unit or game.active_unit_id != unit.id:
        raise ValueError('botanical_recharge_requires_actual_current_turn')
    current = _web_use(unit)
    face = Dice(game.rng).roll(1, 6)
    unit.feature_uses[MONSTER_WEB_USE] = 1 if face in GIANT_SPIDER.web.recharge_faces else current
