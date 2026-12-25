"""Fly and Falling, rules/SRD_CC_v5.2.pdf. See NOTICE."""

from models import CastAction, EndTurnAction, FlightMoveAction, SettleCombatAction, SettleMoveAction
from test_bm28_flat_authored_fireball import ordinary_session, request
from test_bm29_native_scene_elapsed import combat_step


def test_flat_authored_victory_waits_for_an_actual_voluntary_landing():
    session = ordinary_session()
    game = session._work.game
    caster = game.units['sorcerer']
    start = dict(x=caster.position.x, y=caster.position.y)
    encounter = session.state.active_encounter
    request(session, CastAction(unit_id=caster.id, ability_id='fly',
                               target_ids=[caster.id], confirm=True))
    request(session, SettleCombatAction())
    request(session, FlightMoveAction(unit_id=caster.id, target={**start, 'height_feet': 10}))
    request(session, SettleMoveAction())
    caster = session._work.game.units['sorcerer']
    assert caster.flight_altitude_feet == 10 and caster.spell_slots_3 == 1

    # Diagnostic terminal opponent. All player intents and position/resource
    # changes use the actual authored arena and campaign transaction.
    enemy = session._work.game.units['enemy']
    enemy.hp = 0
    enemy.dead = True
    request(session, EndTurnAction())
    for _ in range(12):
        game = session._work.game
        assert session.state.mode == 'combat' and not game.combat_over
        assert session.state.encounters[encounter] == 'unresolved'
        if game.active_unit_id == caster.id and game._pending is None:
            break
        combat_step(session)
    else:
        raise AssertionError('Landing never became available on the flying hero’s turn')

    caster = game.units[caster.id]
    assert caster.flight_altitude_feet == 10 and caster.concentration_rounds_left > 0
    assert sum('Land airborne heroes' in row.text for row in game.combat_log) == 1
    remaining = caster.concentration_rounds_left
    rng = session.rng_state()
    request(session, FlightMoveAction(unit_id=caster.id, target={**start, 'height_feet': 0}))
    assert session.state.mode == 'combat' and session._work.game.units[caster.id].flight_altitude_feet == 10
    request(session, SettleMoveAction())

    assert session.state.mode == 'explore' and session._work.game is None
    assert session.state.encounters[encounter] == 'combat'
    assert session.state.active_encounter is None and not session.state.scene_positions
    saved = session.state.party.units[caster.id]
    assert saved.movement_mode == 'ground' and saved.flight_altitude_feet == 0
    assert saved.spell_slots_3 == 1 and saved.concentrating_ability == 'fly'
    assert 0 < saved.concentration_rounds_left <= remaining
    assert session.rng_state() == rng
