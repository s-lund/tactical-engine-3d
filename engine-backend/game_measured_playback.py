"""Freeze presentation points from actual measured units before resolution.

Original REST/playback presentation; the geometry remains backend authority.
This scoped snapshot grants no movement, range, damage or resource permission.
"""
from functools import wraps


def measured_playback(method):
    @wraps(method)
    def wrapped(game, *args, **kwargs):
        if game.botanical_context is None or hasattr(game, '_measured_playback_origins'):
            return method(game, *args, **kwargs)
        from adventure.botanical_flight_reach import physical_foot_height
        game._measured_playback_origins = {
            unit.id: (unit.position.x, unit.position.y,
                      physical_foot_height(game.botanical_context.geometry, unit))
            for unit in game.units.values()}
        try:
            return method(game, *args, **kwargs)
        finally:
            del game._measured_playback_origins
    return wrapped


def freeze_measured_pending(game, pending):
    if game.botanical_context is None or not getattr(pending, 'resolved', False):
        return
    from adventure.botanical_flight_reach import physical_foot_height
    from adventure.botanical_sight import floor_point
    from models import MeasuredEffectPoint
    from game_district_summons import is_arena_summon
    origins = getattr(game, '_measured_playback_origins', None)
    if origins is None:
        origins = {u.id: (u.position.x, u.position.y,
            physical_foot_height(game.botanical_context.geometry, u))
            for u in game.units.values()}
    else:
        # Newly summoned arena units created during resolution have no pre-cast
        # entry yet; measure their actual spawned position directly.
        origins = dict(origins)
        for u in game.units.values():
            if u.id not in origins and is_arena_summon(u):
                origins[u.id] = (u.position.x, u.position.y,
                    physical_foot_height(game.botanical_context.geometry, u))
    source = origins.get(pending.attacker_id)
    target = origins.get(pending.defender_id)
    if source is None or target is None:
        raise ValueError('Measured playback requires its actual source and recipient.')
    if pending.projectile is not None:
        pending.projectile = pending.projectile.model_copy(update={
            'origin_height_feet': source[2], 'target_height_feet': target[2],
            'miss_end_height_feet': target[2]})
    pending.defender_origin_height_feet = target[2]
    if pending.impact is not None:
        points = []
        for tile in pending.impact.tiles:
            height = floor_point(game.botanical_context, (tile.x, tile.y))[2]
            points.append((tile.x, tile.y, height))
        for unit_id in pending.target_ids or [pending.defender_id]:
            if unit_id not in origins:
                raise ValueError('Measured impact recipient has no resolution snapshot.')
            points.append(origins[unit_id])
        pending.impact = pending.impact.model_copy(update={
            'origin_height_feet': source[2], 'target_height_feet': target[2],
            'points': [MeasuredEffectPoint(x=x, y=y, height_feet=height)
                       for x, y, height in dict.fromkeys(points)]})
