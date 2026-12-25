"""Real Source/Work/Program/Unit support consumers; diagnostic, not earned play.

Movement/Cover/Opportunity Attacks pp14–16, Range/Touch and Targets/clear path
pp105–106, Revivify p159, Falling p182, rules/SRD_CC_v5.2.pdf; NOTICE.
"""
from copy import deepcopy
from dataclasses import replace

import pytest
from pydantic import ValidationError

from adventure.botanical_flight import FlightWaypoint
from adventure.botanical_flight_reach import physical_foot_height, footprint_distance_feet
from adventure.botanical_sight import (sight_points, measured_cover, clear_path,
    floor_point_distance_feet, clear_path_to_floor)
from game import GameSession
from game_botanical_object_support import current_object_support
from game_botanical_support_actions import (BotanicalSupportActionMixin,
    AttackPreviewProfile, PendingSupportMove, actual_action_body, actual_action_feet,
    actual_action_distance, actual_ground_forecast_body, actual_ground_forecast_risks,
    actual_support_touch_clear, support_action_scope)
from game_c5_revivify_measured import measured_revivify_touch_reason
from models import (SelectAction, DeselectAction, MoveAction, SettleMoveAction, CancelMoveAction,
    SettleCombatAction, ArmAction, FlightMoveView, Vec2, Vec3)
from srd.dice import Dice
from test_bm29_support_egress import actual_selected_top
from test_bm29_measured_scene_runtime import capture, cast_actual_fly


def selected_top():
    session, work, game, actor = actual_selected_top()
    state = game.apply(SelectAction(unit_id=actor.id))
    return session, work, game, actor, state


def test_genuine_support_action_mro_and_view_keep_real_top_and_body():
    session, work, game, actor, state = selected_top()
    assert BotanicalSupportActionMixin in GameSession.__mro__
    assert state.foot_heights_feet[actor.id] == 5
    assert state.support_heights_feet['5,10'] == 5
    assert actual_action_body(game, actor).body_feet == 5
    row = next(row for row in capture(session, work, game).heroes if row.hero_id == actor.id)
    assert row.absolute_feet == row.support_feet == 5
    assert row.object_support == current_object_support(game, actor)


def test_view_advertises_only_executable_adjacent_egress_without_spend_or_rng():
    _, work, game, actor, _ = selected_top()
    before, rng = deepcopy((game.units, work.state, game._measured_movement)), work.rng.getstate()
    state = game.to_state()
    endpoints = {(p.x, p.y) for p in state.reachable_tiles}
    assert (4, 10) in endpoints and (3, 10) not in endpoints
    assert all(max(abs(x-5), abs(y-10)) <= 1 for x, y in endpoints)
    assert (game.units, work.state, game._measured_movement) == before
    assert work.rng.getstate() == rng and actual_action_feet(game, actor) == 5


def test_actual_move_intent_queues_then_settles_one_paid_step_and_short_fall():
    session, work, game, actor, _ = selected_top()
    hp, rng, budget = actor.hp, work.rng.getstate(), actor.movement_remaining
    slots = actor.spell_slots_1, actor.spell_slots_2, actor.spell_slots_3
    actions = actor.action_available, actor.bonus_available, actor.reaction_available
    state = game.apply(MoveAction(unit_id=actor.id, target=Vec2(x=4, y=10)))
    assert type(game._pending) is PendingSupportMove
    assert actor.position == Vec3(x=5, y=10, z=0)
    assert actual_action_feet(game, actor) == 5 and actor.movement_remaining == budget
    assert state.playback.altitudes_feet == [5, 0]
    state = game.apply(SettleMoveAction())
    assert actor.position == Vec3(x=4, y=10, z=0)
    assert current_object_support(game, actor) is None
    assert state.foot_heights_feet[actor.id] == 0
    assert actor.movement_remaining == budget-1 and game._measured_movement[actor.id].spent == 1
    assert actor.hp == hp and 'prone' not in actor.conditions and work.rng.getstate() == rng
    assert (actor.spell_slots_1, actor.spell_slots_2, actor.spell_slots_3) == slots
    assert (actor.action_available, actor.bonus_available, actor.reaction_available) == actions
    row = next(row for row in capture(session, work, game).heroes if row.hero_id == actor.id)
    assert row.absolute_feet == row.support_feet == 0 and row.object_support is None
    # Without a remaining top recipient, the live cabinet still occupies its
    # declared ground volume. Egress cannot grant a return through that solid.
    assert (5, 10) not in game._botanical_paths(actor, actor.movement_remaining)
    assert game._legal_walk_prefix(actor, [(4, 10), (5, 10)], actor.movement_remaining) == 0
    with pytest.raises(ValueError, match='retained measured ground path'):
        game._walk_path_cost(actor, [(4, 10), (5, 10)])
    # Deliberately invalid actual diagnostic origin, not a copied Unit probe:
    # the volume adapter must preserve the legacy invalid-start refusal.
    position = actor.position
    actor.position = Vec3(x=5, y=10, z=0)
    invalid_before = deepcopy((game.units, work.state, game._measured_movement))
    try:
        for call in (lambda: game._botanical_paths(actor, actor.movement_remaining),
                     lambda: game._walk_path_cost(actor, [(5, 10), (4, 10)]),
                     lambda: game._legal_walk_prefix(actor, [(5, 10), (4, 10)], actor.movement_remaining)):
            with pytest.raises(ValueError, match='actual_native_ground_start'):
                call()
        assert (game.units, work.state, game._measured_movement) == invalid_before
        assert work.rng.getstate() == rng and game.units[actor.id] is actor
    finally:
        actor.position = position
    copied = actor.model_copy(deep=True)
    before = deepcopy((game.units, work.state, game._measured_movement))
    for call in (lambda: game._botanical_paths(copied, actor.movement_remaining),
                 lambda: game._walk_path_cost(copied, [(4, 10), (3, 10)]),
                 lambda: game._legal_walk_prefix(copied, [(4, 10), (3, 10)], actor.movement_remaining)):
        with pytest.raises(ValueError, match='exact_current_hero'):
            call()
    assert (game.units, work.state, game._measured_movement) == before and work.rng.getstate() == rng
    # Deliberately unsupported actual airborne diagnostic flags can only be
    # refused; they cannot grant flight or a ground navigation permission.
    actor.movement_mode, actor.flight_altitude_feet = 'flight', 10
    airborne_before = deepcopy((game.units, work.state, game._measured_movement))
    try:
        for call in (lambda: game._botanical_paths(actor, actor.movement_remaining),
                     lambda: game._walk_path_cost(actor, [(4, 10), (3, 10)]),
                     lambda: game._legal_walk_prefix(actor, [(4, 10), (3, 10)], actor.movement_remaining)):
            with pytest.raises(ValueError, match='Ground movement cannot move an airborne actor'):
                call()
        assert (game.units, work.state, game._measured_movement) == airborne_before
        assert work.rng.getstate() == rng and game.units[actor.id] is actor
    finally:
        actor.movement_mode, actor.flight_altitude_feet = 'ground', 0


def test_actual_cancel_before_departure_preserves_support_resources_and_rng():
    _, work, game, actor, _ = selected_top()
    before, rng = deepcopy((game.units, work.state, game._measured_movement)), work.rng.getstate()
    game.apply(MoveAction(unit_id=actor.id, target=Vec2(x=4, y=10)))
    game.apply(CancelMoveAction(stop=Vec2(x=5, y=10)))
    assert (game.units, work.state, game._measured_movement) == before
    assert work.rng.getstate() == rng and current_object_support(game, actor).top_feet == 5


def test_actual_opportunity_occurs_before_supported_horizontal_step_not_after_fall():
    _, work, game, actor, _ = selected_top()
    enemy = game.units['enemy']
    enemy.position = Vec3(x=3, y=9, z=0)
    enemy.reaction_available = True
    game.apply(SelectAction(unit_id=actor.id))
    budget = actor.movement_remaining
    game.apply(MoveAction(unit_id=actor.id, target=Vec2(x=6, y=10)))
    assert game._pending.kind == 'combat' and game._pending.opportunity
    assert game._pending.attacker_id == enemy.id and game._pending.defender_id == actor.id
    assert actor.position == Vec3(x=5, y=10, z=0) and actual_action_feet(game, actor) == 5
    assert actor.movement_remaining == budget and not enemy.reaction_available
    game.apply(SettleCombatAction())
    assert type(game._pending) is PendingSupportMove
    game.apply(SettleMoveAction())
    assert actor.position == Vec3(x=6, y=10, z=0) and actor.movement_remaining == budget-1
    assert current_object_support(game, actor) is None and game._pending is None
    # Falling past an enemy is involuntary and creates no second OA event.


def test_real_spell_attack_preview_keeps_exact_unit_identity_and_spend():
    _, work, game, actor, _ = selected_top()
    caster = game.units['sorcerer']
    game._start_individual_turn(caster)
    game.apply(SelectAction(unit_id=caster.id))
    before, rng = deepcopy((game.units, work.state, game._measured_movement)), work.rng.getstate()
    # Character creation owns these selections; catalog presence is no grant.
    assert 'fire_bolt' not in game._available_ability_ids(caster)
    assert 'sorcerous_burst' in game._available_ability_ids(caster)
    with pytest.raises(ValueError, match='ability is not available'):
        game.apply(ArmAction(unit_id=caster.id, action_id='fire_bolt'))
    state = game.apply(ArmAction(unit_id=caster.id, action_id='sorcerous_burst'))
    assert game.units[caster.id] is caster and state.armed_action_id == 'sorcerous_burst'
    from srd.abilities import unit_spell_attack_bonus
    preview = next(row for row in state.attackable_unit_ids if row.unit_id == 'enemy')
    assert preview.attack_bonus == unit_spell_attack_bonus(caster)
    assert actual_action_feet(game, actor) == 5
    assert (game.units, work.state, game._measured_movement) == before and work.rng.getstate() == rng


def test_immutable_attack_numbers_are_consumed_beside_unchanged_actual_body():
    from combat import can_attack_target, hit_chance, has_attack_damage, is_ranged
    _, work, game, actor, _ = selected_top()
    target = game.units['enemy']
    target.position = Vec3(x=5, y=12, z=0)
    profile = AttackPreviewProfile(attack_bonus=actor.attack_bonus+2, attack_kind='melee',
        attack_name='Torch', damage_dice=0, range_feet=5, weapon_properties=())
    before, rng = deepcopy((game.units, work.state, game._measured_movement)), work.rng.getstate()
    with support_action_scope(game):
        assert has_attack_damage(actor, preview=profile) and not is_ranged(actor, preview=profile)
        assert not can_attack_target(game.grid, actor, target, set(), game.units.values(),
                                     botanical_context=game.botanical_context, preview=profile)
        assert 0 <= hit_chance(actor, target, game.units.values(),
                              botanical_context=game.botanical_context, preview=profile) <= 100
    with pytest.raises(ValidationError):
        profile.weapon_properties += ('two_handed',)
    with pytest.raises(ValidationError):
        AttackPreviewProfile(attack_bonus=1, weapon_properties=[])
    assert profile.weapon_properties == () and game.units[actor.id] is actor
    assert (game.units, work.state, game._measured_movement) == before and work.rng.getstate() == rng


def test_actual_known_oa_risk_forecast_preserves_real_body_and_refuses_copies_or_top_tail():
    _, work, game, actor, _ = selected_top()
    enemy = game.units['enemy']
    enemy.position = Vec3(x=3, y=9, z=0)
    enemy.reaction_available = True
    before, rng = deepcopy((game.units, work.state, game._measured_movement)), work.rng.getstate()
    from game_c5_fear import _known_risks
    assert actual_ground_forecast_risks(game, actor, (5, 10), (6, 10)) == frozenset({'oa:enemy'})
    assert _known_risks(game, actor, (5, 10), (6, 10)) == frozenset({'oa:enemy'})
    with pytest.raises(ValueError, match='exact_current_unit'):
        actual_ground_forecast_risks(game, actor.model_copy(deep=True), (5, 10), (6, 10))
    with pytest.raises(ValueError, match='actual_body_obstruction'):
        actual_ground_forecast_risks(game, actor, (4, 10), (4, 11))
    with pytest.raises(ValueError, match='top_risk_origin'):
        actual_ground_forecast_risks(game, actor, (6, 10), (6, 11))
    assert (game.units, work.state, game._measured_movement) == before and work.rng.getstate() == rng


def test_real_fly_recast_projects_top_takeoff_and_preserves_source_on_ground_egress():
    _, work, game, actor, _ = selected_top()
    # Genuine diagnostic relocation into Touch reach; no cast-range bypass.
    game.units['sorcerer'].position = Vec3(x=4, y=11, z=0)
    caster, same_actor = cast_actual_fly(game, target=actor.id)
    assert same_actor is actor
    from game_c5_flight import checked_fly_source
    source = checked_fly_source(game, actor)
    assert source is not None
    game._start_individual_turn(actor)
    game.apply(SelectAction(unit_id=actor.id))
    before, rng = deepcopy((game.units, work.state, game._measured_movement)), work.rng.getstate()
    departure = FlightWaypoint(5, 10, 5, 'ground')
    destination = FlightWaypoint(5, 10, 10, 'flight')
    route = game._flight_routes(actor)[destination]
    assert route.path == (departure, destination) and route.cost == 1
    projected = FlightMoveView(x=5, y=10, height_feet=10, movement_mode='flight', cost=1.0)
    assert projected in game.to_state().flight_moves
    assert checked_fly_source(game, actor) == source and current_object_support(game, actor).top_feet == 5
    assert (game.units, work.state, game._measured_movement) == before and work.rng.getstate() == rng
    budget, slots = actor.movement_remaining, caster.spell_slots_3
    game.apply(MoveAction(unit_id=actor.id, target=Vec2(x=4, y=10)))
    game.apply(SettleMoveAction())
    assert checked_fly_source(game, actor) == source and caster.spell_slots_3 == slots
    assert actor.movement_remaining == budget-1 and current_object_support(game, actor) is None
    assert game._flight_routes(actor)  # Existing ordinary flight resumes after real ground settlement.


def test_grounded_risk_forecast_accepts_later_legal_route_edges_without_body_or_budget_grant():
    _, work, game, _, _ = selected_top()
    actor = game.units['cleric']
    routes = game._botanical_paths(actor, 6)
    route = next(row for row in routes.values() if len(row.path) >= 3)
    a, b = route.path[1:3]
    assert a != (actor.position.x, actor.position.y)
    before, rng = deepcopy((game.units, work.state, game._measured_movement)), work.rng.getstate()
    assert isinstance(actual_ground_forecast_risks(game, actor, a, b), frozenset)
    with pytest.raises(ValueError, match='actual_native_risk_edge'):
        actual_ground_forecast_risks(game, actor, a, a)
    assert (game.units, work.state, game._measured_movement) == before and work.rng.getstate() == rng


@pytest.mark.parametrize('hard,prone,cost', [(True, False, 2), (False, True, 2), (True, True, 3)])
def test_real_egress_pays_entered_terrain_and_crawling_once(hard, prone, cost):
    _, work, game, actor, _ = selected_top()
    if hard:
        game.difficult_terrain.add((4, 10))
    if prone:
        actor.conditions.append('prone')
    game.apply(SelectAction(unit_id=actor.id))
    rng, budget = work.rng.getstate(), actor.movement_remaining
    game.apply(MoveAction(unit_id=actor.id, target=Vec2(x=4, y=10)))
    game.apply(SettleMoveAction())
    assert actor.movement_remaining == budget-cost and game._measured_movement[actor.id].spent == cost
    assert ('prone' in actor.conditions) == prone and work.rng.getstate() == rng


@pytest.mark.parametrize('change', ['spent', 'restrained', 'moved_enemy'])
def test_retained_original_plan_refuses_real_interrupt_without_departure(change):
    _, work, game, actor, _ = selected_top()
    game.apply(MoveAction(unit_id=actor.id, target=Vec2(x=4, y=10)))
    if change == 'spent':
        actor.movement_remaining = 0
    elif change == 'restrained':
        actor.conditions.append('restrained')
    else:
        game.units['enemy'].position = Vec3(x=2, y=3, z=0)
    before, rng = deepcopy((game.units, work.state, game._measured_movement)), work.rng.getstate()
    game.apply(SettleMoveAction())
    assert actor.position == Vec3(x=5, y=10, z=0)
    assert (game.units, work.state, game._measured_movement) == before
    assert work.rng.getstate() == rng and current_object_support(game, actor).top_feet == 5


def test_source_bound_geometry_reads_real_feet_eye_cover_and_floor_aim():
    _, work, game, actor, _ = selected_top()
    target = game.units['cleric']
    target.position = Vec3(x=5, y=11, z=0)
    before, rng = deepcopy((game.units, work.state)), work.rng.getstate()
    with support_action_scope(game):
        assert physical_foot_height(game.botanical_context.geometry, actor) == 5
        assert footprint_distance_feet(game.botanical_context.geometry, actor, target) == 5
        assert {p[2] for p in sight_points(game.botanical_context, actor)} == {10}
        assert {p[2] for p in sight_points(game.botanical_context, target)} == {5}
        assert clear_path(game.botanical_context, actor, target, game.units.values())
        assert measured_cover(game.botanical_context, actor, target, game.units.values()) == 'none'
        assert floor_point_distance_feet(game.botanical_context, actor, (5, 11)) == 5
        assert clear_path_to_floor(game.botanical_context, actor, (5, 11), game.units.values())
    assert actual_action_distance(game, actor, target) == 5
    assert (game.units, work.state) == before and work.rng.getstate() == rng


def test_revivify_touch_dependency_uses_real_top_without_changing_deadline_or_material():
    _, work, game, corpse, _ = selected_top()
    caster = game.units['cleric']
    caster.position = Vec3(x=5, y=11, z=0)
    corpse.hp, corpse.dead = 0, True
    before, rng = deepcopy((game.units, work.state)), work.rng.getstate()
    assert actual_support_touch_clear(game, caster, corpse)
    assert measured_revivify_touch_reason(game, caster, corpse) is None
    caster.position = Vec3(x=5, y=12, z=0)
    assert not actual_support_touch_clear(game, caster, corpse)
    assert measured_revivify_touch_reason(game, caster, corpse) == 'The body is outside clear touch reach.'
    caster.position = before[0][caster.id].position
    assert (game.units, work.state) == before and work.rng.getstate() == rng
    # This dependency check does not cast: native corpse identity, deadline,
    # consent, one slot per paid turn and consumed diamond stay with Revivify.


def test_exact_current_unit_and_owner_are_required_for_real_and_forecast_reads():
    _, work, game, actor, _ = selected_top()
    copied = actor.model_copy(deep=True)
    before, rng = deepcopy((game.units, work.state)), work.rng.getstate()
    for call in (lambda: actual_action_body(game, copied),
                 lambda: actual_ground_forecast_body(game, copied, (4, 10))):
        with pytest.raises(ValueError, match='exact_current_unit'):
            call()
    with support_action_scope(game):
        with pytest.raises(ValueError, match='exact_current_unit'):
            physical_foot_height(game.botanical_context.geometry, copied)
        with pytest.raises(ValueError, match='exact_current_geometry_owner'):
            physical_foot_height(game.botanical_context.geometry.model_copy(deep=True), actor)
    forecast = actual_ground_forecast_body(game, actor, (4, 10))
    assert (forecast.x, forecast.y, forecast.foot_feet) == (4, 10, 5)
    assert actual_action_body(game, actor).x == 5
    with pytest.raises(ValueError):
        actual_ground_forecast_body(game, actor, (3, 10))
    assert (game.units, work.state) == before and work.rng.getstate() == rng


def test_missing_central_geometry_seam_keeps_actual_native_guard():
    _, work, game, actor, _ = selected_top()
    from adventure import botanical_sight
    previous = botanical_sight._support_obstacles_reader
    before, rng = deepcopy((game.units, work.state)), work.rng.getstate()
    # Remove one actual installed seam to exercise fail-closed integrity. No
    # body/Game/owner/callback is replaced and no fake successful hook is used.
    del botanical_sight._support_obstacles_reader
    try:
        for call in (game.to_state, lambda: actual_ground_forecast_risks(game, actor, (5, 10), (4, 10))):
            with pytest.raises(ValueError, match='actual_geometry_consumer_join'):
                call()
    finally:
        botanical_sight._support_obstacles_reader = previous
    assert (game.units, work.state) == before and work.rng.getstate() == rng
    assert actual_action_feet(game, actor) == 5


def test_supported_top_offers_no_unreleased_feature_forced_or_arbitrary_tail():
    _, work, game, actor, _ = selected_top()
    before, rng = deepcopy((game.units, work.state, game._measured_movement)), work.rng.getstate()
    assert game._botanical_paths(actor, 12, movement_kind='feature') == {}
    assert game._botanical_paths(actor, 12, movement_kind='forced') == {}
    assert game._legal_walk_prefix(actor, [(5, 10), (4, 10), (3, 10)], 12) == 0
    with pytest.raises(ValueError, match='executable_adjacent'):
        game.apply(MoveAction(unit_id=actor.id, target=Vec2(x=3, y=10)))
    assert (game.units, work.state, game._measured_movement) == before and work.rng.getstate() == rng


def test_actual_destroyed_top_still_settles_second_short_fall_once(monkeypatch):
    session, work, game, actor, top_state = selected_top()
    top_reach = {(point.x, point.y) for point in top_state.reachable_tiles}
    assert (4, 10) in top_reach and (3, 10) not in top_reach
    assert set(game._reachable) - {(5, 10)} == top_reach
    refreshed = []
    recompute = game._recompute_reachable
    def record_refresh(unit):
        assert game.units.get(unit.id) is unit is actor
        assert current_object_support(game, unit) is None and actual_action_feet(game, unit) == 0
        refreshed.append(unit)
        return recompute(unit)
    monkeypatch.setattr(game, '_recompute_reachable', record_refresh)
    hp, rng, budget = actor.hp, work.rng.getstate(), actor.movement_remaining
    spent = game._measured_movement[actor.id].spent
    resources = (actor.action_available, actor.bonus_available, actor.reaction_available,
                 actor.spell_slots_1, actor.spell_slots_2, actor.spell_slots_3)
    clocks = work.state.elapsed_rounds, game.round_number
    prior_receipt = capture(session, work, game)
    prior_row = next(row for row in prior_receipt.heroes if row.hero_id == actor.id)
    assert prior_row.absolute_feet == prior_row.support_feet == 5
    assert prior_row.object_support == current_object_support(game, actor)
    assert prior_row.object_support.object_id == 'object.cabinet'
    prior_falls = prior_receipt.forced_falls
    cabinet = game.units['object.cabinet']
    game._hurt(cabinet, 10, Dice(work.rng), damage_type='bludgeoning')
    assert len(refreshed) == 1 and refreshed[0] is actor
    state = game.to_state()
    assert state.foot_heights_feet[actor.id] == 0 and state.support_heights_feet['5,10'] == 0
    assert current_object_support(game, actor) is None and actor.hp == hp
    assert 'prone' not in actor.conditions and work.rng.getstate() == rng
    assert game.units[cabinet.id] is cabinet and cabinet.hp == 0
    from adventure.botanical_runtime_bodies import runtime_body_facts
    _, body, others = runtime_body_facts(game, actor)
    assert body.foot_feet == 0 and all(row.id != cabinet.id for row in others)
    assert actor.movement_remaining == budget and game._measured_movement[actor.id].spent == spent
    assert (actor.action_available, actor.bonus_available, actor.reaction_available,
            actor.spell_slots_1, actor.spell_slots_2, actor.spell_slots_3) == resources
    receipt = capture(session, work, game)
    row = next(row for row in receipt.heroes if row.hero_id == actor.id)
    assert row.absolute_feet == row.support_feet == 0 and row.object_support is None
    assert (prior_row.x, prior_row.y, prior_row.z) == (row.x, row.y, row.z) == (5, 10, 0)
    assert prior_row.absolute_feet-row.absolute_feet == 5
    # Native forced_falls proves retained creature-overlap admission only.
    # This non-overlapping real short fall must mint no such exception proof.
    assert receipt.forced_falls == prior_falls == ()
    before = deepcopy((game.units, work.state, game._measured_movement))
    assert game._settle_lost_flight() == () and (game.units, work.state, game._measured_movement) == before
    assert work.rng.getstate() == rng
    assert capture(session, work, game).forced_falls == receipt.forced_falls
    # A later chosen floor intent uses actual Native solids and its remaining
    # allowance; the earlier short fall does not mint movement or a free tail.
    path = [(5, 10), (4, 10), (3, 10)]
    assert (3, 10) in {(point.x, point.y) for point in state.reachable_tiles}
    assert game._walk_path_cost(actor, path) == 2
    assert game._legal_walk_prefix(actor, path, budget) == 2
    game.apply(MoveAction(unit_id=actor.id, target=Vec2(x=3, y=10)))
    game.apply(SettleMoveAction())
    assert game.units[actor.id] is actor and actor.position == Vec3(x=3, y=10, z=0)
    assert actual_action_feet(game, actor) == 0 and actor.movement_remaining == budget-2
    assert game._measured_movement[actor.id].spent == spent+2
    assert (actor.action_available, actor.bonus_available, actor.reaction_available,
            actor.spell_slots_1, actor.spell_slots_2, actor.spell_slots_3) == resources
    assert (work.state.elapsed_rounds, game.round_number) == clocks and work.rng.getstate() == rng
    assert capture(session, work, game).forced_falls == receipt.forced_falls


@pytest.mark.parametrize('recipient', ['nonselected', 'copied', 'unsettled'])
def test_support_loss_refresh_requires_completed_selected_actual_recipient(monkeypatch, recipient):
    _, work, game, actor, _ = selected_top()
    refreshed = []
    monkeypatch.setattr(game, '_recompute_reachable', lambda unit: refreshed.append(unit))
    rng = work.rng.getstate()
    if recipient == 'nonselected':
        game.apply(DeselectAction())
        before = deepcopy((game._reachable, game._measured_movement, actor))
        game._hurt(game.units['object.cabinet'], 10, Dice(work.rng), damage_type='bludgeoning')
        assert current_object_support(game, actor) is None and actual_action_feet(game, actor) == 0
        assert (game._reachable, game._measured_movement, actor) == before
    else:
        before = deepcopy((game.units, work.state, game._measured_movement, game._reachable))
        registration = game._botanical_object_supports[actor.id]
        if recipient == 'copied':
            game._botanical_object_supports[actor.id] = replace(registration, unit=actor.model_copy(deep=True))
        try:
            reason = 'exact_current_hero' if recipient == 'copied' else 'actual_destroyed_source'
            with pytest.raises(ValueError, match=reason):
                game._settle_object_support_loss('object.cabinet')
            assert (game.units, work.state, game._measured_movement, game._reachable) == before
        finally:
            game._botanical_object_supports[actor.id] = registration
        assert current_object_support(game, actor) == registration.support
    assert refreshed == [] and game.units[actor.id] is actor and work.rng.getstate() == rng
