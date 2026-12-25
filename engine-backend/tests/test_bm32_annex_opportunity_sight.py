"""Ordinary authored arena reactions with actual campaign resource custody.

Opportunity Attacks and Vision and Light, rules/SRD_CC_v5.2.pdf. See NOTICE.
Positions and conditions below are diagnostic fixtures for the sight query.
"""
from copy import deepcopy

import pytest

from adventure.botanical_flight import FlightWaypoint
from adventure.botanical_sight import flight_departure_can_see, ground_departure_can_see, measured_can_see
from adventure.progression import apply_class_level
from game_botanical_scene_elapsed import bind_native_combat_resources, native_elapsed_transaction
from game_c5_flight import PendingFlightMove
from game_playback import PendingCombat
from models import AreaEffect, CastAction, FlightMoveAction, SettleCombatAction, Vec2, Vec3
from test_bm29a_arena import active


@pytest.fixture(scope='module')
def flat_battle():
    session, _ = active(tree=True)
    # An initial level-five build for an actual paid cast through combat.
    party = session._work.state.party
    caster, record = party.units['sorcerer'], party.records['sorcerer']
    apply_class_level(caster, 3)
    apply_class_level(caster, 5)
    record.class_level, record.subclass = caster.class_level, caster.subclass
    record.hp, record.hp_max = caster.hp, caster.hp_max
    session.execute('accept', expected_revision=session.state.revision)
    session.travel('door', expected_revision=session.state.revision)
    session.execute('combat.begin', expected_revision=session.state.revision, confirmed=True)
    assert session._work.game.deployment_pending
    assert not session.program.measured_scenes
    return session


@pytest.mark.parametrize(('policy', 'visible'), [
    ('clear', True), ('dark_departure', False), ('dark_arrival', True),
    ('hidden', False), ('revealed', True), ('blind', False), ('local_fog', False),
])
def test_actual_flat_battle_uses_the_visible_departure_edge(flat_battle, policy, visible):
    work = deepcopy(flat_battle._work)
    game = work.game
    mover, observer = game.units['fighter'], game.units['enemy']
    mover.position = Vec3(x=3, y=4, z=0)
    observer.position = Vec3(x=6, y=5, z=0)
    path = [(3, 4), (4, 4), (3, 5)]
    if policy == 'dark_departure':
        observer.unlit_cells = {(4, 4)}
    elif policy == 'dark_arrival':
        observer.unlit_cells = {(3, 5)}
    elif policy in ('hidden', 'revealed'):
        mover.conditions.append('hidden')
        if policy == 'revealed':
            mover.revealed_to = [observer.id]
    elif policy == 'blind':
        observer.conditions.append('blinded')
    elif policy == 'local_fog':
        caster = game.units['sorcerer']
        # Fixed pre-existing Fog fixture, independent of any cast path.
        caster.area_effects = [AreaEffect(id='local-fog', ability_id='fog_cloud',
            source_id=caster.id, origin=Vec2(x=5, y=4), slot_level=1, tiles=[])]

    before, rng = deepcopy(game.units), game.rng.getstate()
    roster = [unit for unit in game.units.values() if unit.id != 'cleric']
    with native_elapsed_transaction(flat_battle, work):
        bind_native_combat_resources(flat_battle.program, work, game)
        hits = game._botanical_opportunity_hits(mover, path, roster)
    assert hits == ([(1, [observer])] if visible else [])
    assert game.units == before and game.rng.getstate() == rng


def test_departure_geometry_does_not_admit_copied_fog_participants(flat_battle):
    work = deepcopy(flat_battle._work)
    game = work.game
    mover, observer = game.units['fighter'], game.units['enemy']
    whole_roster = tuple(game.units.values())
    copy = mover.model_copy(deep=True)
    with native_elapsed_transaction(flat_battle, work):
        bind_native_combat_resources(flat_battle.program, work, game)
        with pytest.raises(ValueError, match='foreign_fog_actual_sight_participant_required'):
            measured_can_see(game.botanical_context, observer, copy, whole_roster)
        for fake_mover, roster in ((copy, whole_roster), (mover, (observer, copy))):
            with pytest.raises(ValueError, match='departure_actual_sight_participant_required'):
                ground_departure_can_see(game, observer, fake_mover, (4, 4), roster)
            with pytest.raises(ValueError, match='departure_actual_sight_participant_required'):
                flight_departure_can_see(game, observer, fake_mover,
                    FlightWaypoint(4, 4, 5, 'flight'), roster)


def test_actual_paid_fly_forecasts_a_visible_reach_exit_with_a_live_enemy(flat_battle):
    work = deepcopy(flat_battle._work)
    game = work.game
    caster, observer = game.units['sorcerer'], game.units['enemy']
    caster.position = Vec3(x=4, y=5, z=0)
    observer.position = Vec3(x=6, y=5, z=0)
    assert observer.hp > 0 and observer.range_feet == 10
    game.deployment_pending = game.show_deployment_zone = False
    game.active_side, game.selected_unit_id = 'player', caster.id
    game._start_individual_turn(caster)
    slots = caster.spell_slots_3

    with native_elapsed_transaction(flat_battle, work):
        bind_native_combat_resources(flat_battle.program, work, game)
        game.apply(CastAction(unit_id=caster.id, ability_id='fly', target_ids=[caster.id], confirm=True))
        game.apply(SettleCombatAction())
        assert caster.spell_slots_3 == slots - 1 and caster.concentration_rounds_left == 100

        rng = game.rng.getstate()
        game.apply(FlightMoveAction(unit_id=caster.id, target={'x': 4, 'y': 5, 'height_feet': 15}))
        assert isinstance(game._pending, PendingFlightMove)
        assert game._pending.flight_route.path[-1] == FlightWaypoint(4, 5, 10, 'flight')
        reaction, tail = game._playback_queue
        assert isinstance(reaction, PendingCombat) and reaction.opportunity
        assert reaction.attacker_id == observer.id and reaction.defender_id == caster.id
        assert tail.flight_route.path[-1] == FlightWaypoint(4, 5, 15, 'flight')
        assert caster.flight_altitude_feet == 0 and observer.reaction_available
        assert game.rng.getstate() == rng
