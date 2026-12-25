"""Actual bounded spell floor layers in measured botanical arenas.

Web p174 and Entangle p128, rules/SRD_CC_v5.2.pdf; NOTICE. The reviewed G1
adapter is a uniform declared support and five-foot Web depth, top excluded.
It does not project the existing tile area into a full printed cube.
"""
from adventure.botanical_flight import (BotanicalFlightFrame, FlightWaypoint, _supports)
from adventure.botanical_runtime_bodies import runtime_body_facts
from game_botanical_flight_sources import checked_fly_source
from srd.feature_rules import incapacitated
from srd.grapple import held_by


def floor_layer_height(game, cells):
    from adventure.botanical_flight import _context
    supports = _supports(_context(game).surfaces)
    cells = frozenset(cells)
    if not cells or not cells <= supports.keys():
        raise ValueError('Choose an area on measured floor tiles.')
    heights = {supports[c] for c in cells}
    if len(heights) != 1:
        raise ValueError('Choose an area on one floor height.')
    return heights.pop()


def actual_floor_layers(game):
    layers = []
    from game_botanical_scene_elapsed import local_source_areas
    for source, area in local_source_areas(game):
        if area.ability_id not in {'web', 'entangle'}:
            continue
        if area.source_id != source.id:
            raise ValueError('A spell area requires its actual source.')
        cells = frozenset((t.x, t.y) for t in area.tiles)
        if not cells:
            continue
        layers.append((source, area, cells, floor_layer_height(game, cells)))
    return tuple(layers)


def layer_contact(game, area, cells, feet):
    tiles = frozenset((t.x, t.y) for t in area.tiles)
    if not tiles or not tiles.intersection(cells):
        return False
    support = floor_layer_height(game, tiles)
    return support <= feet < support + (5 if area.ability_id == 'web' else 1)


def runtime_flight_frame(game, actor, *, movement_kind='ordinary'):
    """Derive a new runtime snapshot from actual facts and admitted layers.

    The original frozen pure frame still refuses unsupported spell volumes.
    No caller supplies permission or a replacement source/actor projection.
    """
    if movement_kind not in ('ordinary', 'feature'):
        raise ValueError('Unknown measured movement kind.')
    context, body, others = runtime_body_facts(game, actor, require_hero=True)
    if actor.dragging or held_by(actor, game.units.values()):
        raise ValueError('Measured vertical carrying requires its released consumer.')
    floor = frozenset(game.difficult_terrain)
    if not floor <= _supports(context.surfaces).keys():
        raise ValueError('Difficult Terrain requires measured floor tiles.')
    floor = floor.union(*(cells for _, _, cells, _ in actual_floor_layers(game)))
    source = checked_fly_source(game, actor)
    return BotanicalFlightFrame(context, body,
        FlightWaypoint(body.x, body.y, body.foot_feet, actor.movement_mode),
        others, floor, source, movement_kind,
        source is None or source.effective_fly_speed_feet <= 0
        or incapacitated(actor) or 'prone' in actor.conditions)
