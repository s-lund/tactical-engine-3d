"""Source-bound retained Giant Spider Web approach in the current quiet room.

Giant Spider pp350–351 and movement pp13–15, rules/SRD_CC_v5.2.pdf, see NOTICE.
The reviewed G1 contract uses normal full-footprint quiet movement and time.
"""
from dataclasses import replace

from adventure import candidate_v6 as c6
from game_botanical_support_actions import _cells, _clear, _distance, _terrain_forecast
from game_monster_web import MonsterWebObject
from game_monster_web_measured import validate_measured_native_projection


def validate_approach_definition(program, action):
    """This movement operation carries no separate action outcome or clock."""
    operation = action.resolution.operation
    if (type(operation) is not c6.ApproachRetainedWeb or action.trigger != 'player'
            or action.duration_rounds or action.once or action.confirmation or action.navigation
            or any(result.effects or result.messages for result in
                   (action.resolution.success, action.resolution.failure))
            or not any(scene.location == action.location and scene.encounter == operation.encounter
                       for scene in program.measured_scenes)):
        raise ValueError(f'unsupported_measured_web_approach_definition:{action.id}')


def approach_targets(execution):
    """Return declared, available actual Web records with their action IDs."""
    if not execution.state.web_aftermath_positions:
        return
    game, session = execution.game, execution.session
    for action in session.actions.values():
        operation = getattr(action.resolution, 'operation', None)
        if not isinstance(operation, c6.ApproachRetainedWeb):
            continue
        if action.location != execution.state.location or not session._condition(
                action.requires, execution.state):
            continue
        for key, row in execution.state.monster_webs.items():
            if (row.hp and row.location == execution.state.location
                    and row.encounter == operation.encounter
                    and row.target_hero != execution.actor.id):
                projection = game.units.get(key)
                if type(projection) is not MonsterWebObject or game._native_web_row(key) is not row:
                    raise ValueError('web_approach_actual_live_target_required')
                validate_measured_native_projection(game, projection)
                yield action, projection, row.target_hero


def adjacent_clear(execution, context, bodies, target, bound_hero, endpoint):
    """Probe a validated ground endpoint against the actual Web contact body."""
    actor = execution.actor
    body = _terrain_forecast(context, bodies[actor.id], (endpoint.x, endpoint.y))
    if body.foot_feet != endpoint.support_feet:
        return False
    web = replace(bodies[bound_hero], id=target.id)
    if set(_cells(body)) & set(_cells(web)) or _distance(body, web) > 5:
        return False
    return _clear(execution.game, actor, target, {**bodies, actor.id: body, target.id: web})
