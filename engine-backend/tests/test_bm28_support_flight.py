"""Source-only causal definitions for Root's real composed runtime lease.

Fly133/Draconic Spells70/Movement13–14/Concentration179/Flying-Falling182/
Hover183/Speed188, rules/SRD_CC_v5.2.pdf; NOTICE. Synthetic threshold and
diagnostic current-source entry are labelled; all casts, movement and falls
below use the real factories/consumers. No earned-player acceptance is claimed.
"""
from copy import deepcopy
from dataclasses import replace
import random

import pytest

from adventure.botanical_arena import build_botanical_arena
from adventure.botanical_flight import (FlightRoute, FlightWaypoint as W, _clear, _edge,
    _point, _valid_point, flight_reachable, flight_legal_prefix, landing_reason)
from adventure.botanical_scene_positions import initialize_scene_positions
from adventure.district import DistrictSession
from game import GameSession
from game_botanical_flight_sources import checked_fly_source
from game_botanical_object_support import (actual_current_feet,
    current_object_support, register_actual_support, support_at)
from game_botanical_scene_runtime import bind_scene_runtime
from game_botanical_support_flight import (BotanicalSupportFlightMixin,
    _checked_adapter, _frame_scope)
from game_c5_flight import PendingFlightMove
from models import (ArmAction, CastAction, DecideAction, FlightCancelAction, FlightMoveAction,
    DashAction, LevelUpAction, MoveAction, SelectAction, SettleCombatAction, SettleMoveAction,
    Vec2, Vec3)
from srd.character import finalize_character
from srd.dice import Dice
from srd.spell_access import always_prepared
from test_bm26b_contract import geometry
from test_bm29_measured_scene_runtime import capture
from test_candidate import action, catalog
from test_candidate_v8 import cache_package, validate
from test_district_progression import BUILD, action_for


def actual_factory(*, ceiling=20):
    """Real finalized/selectable L5 build; synthetic XP, own reviewed test source.

    Unlike a grant/catalog probe, actual sequential choices and matching
    records are committed before the real arena factory copies them.
    """
    from adventure.district_progression import advancement_views
    from models import CharacterDraft
    raw = cache_package()
    raw['actions'].append(action('battle.finish', [dict(op='resolve_encounter',
        encounter='encounter.probe', method='combat')], where='room',
        trigger='combat_resolved', encounter='encounter.probe'))
    raw['encounters'][0]['geometry'] = geometry(gallery=True)
    raw['encounters'][0]['geometry']['ceiling_feet'] = ceiling
    raw['measured_scenes'] = [dict(location='room', encounter='encounter.probe',
        initial_deployment=dict(kind='existing_southern_formation',
            origin=dict(x=6, y=12), support_feet=0))]
    raw['object_placements'] = [dict(object='object.cabinet', location='room',
        encounter='encounter.probe', position=dict(x=5, y=10), footprint_w=1,
        footprint_h=1, support_feet=0, foot_feet=0, body_feet=5, solid=True,
        cover_degree='half', target_sample_offset_feet=5)]
    ir = validate(raw)
    records = [finalize_character(CharacterDraft.model_validate(member['draft']),
        character_id=member['draft']['class_id']) for member in BUILD['members']]
    for record in records:
        record.xp = 6500  # SYNTHETIC threshold; no authored reward is claimed.
    session = DistrictSession(ir, records, catalog=catalog(), rng=random.Random(27))
    for _ in range(3):
        for hero in ('fighter', 'sorcerer', 'cleric', 'rogue'):
            session.level_up(action_for(session, hero), expected_revision=session.state.revision)
    for hero in ('fighter', 'sorcerer', 'cleric', 'rogue'):
        view = next(v for v in advancement_views(session) if v.unit_id == hero)
        session.level_up(LevelUpAction(unit_id=hero, target_level=view.target_level,
            revision=view.revision, choices={g.id:g.recommended for g in view.choices
                if not g.optional and not g.requires_option},
            selection=view.spells.recommended if view.spells else None),
            expected_revision=session.state.revision)
    state = session._work.state
    assert all(u.class_level == 5 for u in state.party.units.values())
    assert state.party.units['sorcerer'].spell_selection_level == 5
    assert state.party.units['sorcerer'].spell_selection == state.party.records['sorcerer'].spell_selection
    # Explicit diagnostic entry; no authored quest/travel is claimed.
    state.location = 'room'
    state.known_locations.add('room')
    encounter = session.program.encounters[0]
    initialize_scene_positions(session.program, state, {}, location='room',
        encounter_id=encounter.id, geometry=encounter.geometry,
        deployment='attacking', approach='S')
    state.visited_locations.add('room')
    state.mode, state.active_encounter = 'combat', encounter.id
    game = build_botanical_arena(session.program, state, session._work.rng,
        lambda key: session.texts[key].text)
    assert type(game) is GameSession and BotanicalSupportFlightMixin in GameSession.__mro__
    from game_authored_object_measured import MeasuredObjectPlacement
    row = ir.object_placements[0]
    placement = MeasuredObjectPlacement(object_id=row.object, location_id=row.location,
        encounter_id=row.encounter, position=(row.position.x, row.position.y),
        **{key:getattr(row,key) for key in ('footprint_w','footprint_h','support_feet',
            'foot_feet','body_feet','solid','cover_degree','target_sample_offset_feet')})
    game.bind_authored_objects(session.program, state, {placement.object_id:placement})
    game.bind_monster_web_state(session.program, state)
    session._work.game = game
    bind_scene_runtime(game, session.program, session._work)
    game.deployment_pending, game.show_deployment_zone = False, False
    return session, session._work, game


def turn(game, actor):
    # Genuine diagnostic turn boundary; this is not an Initiative player journey.
    game._start_individual_turn(actor)
    game.apply(SelectAction(unit_id=actor.id))


def drain(game):
    while game._pending is not None:
        game.apply(SettleMoveAction() if isinstance(game._pending, PendingFlightMove)
                   else SettleCombatAction())


def paid_cast(game, caster, target):
    turn(game, caster)
    assert 'fly' in always_prepared(caster.class_kit, caster.class_level)
    assert 'fly' not in caster.spell_selection.prepared  # Additional Draconic grant.
    assert 'fly' in game._available_ability_ids(caster)
    before = caster.spell_slots_3
    game.apply(CastAction(unit_id=caster.id, ability_id='fly', target_ids=[target.id], confirm=True))
    drain(game)
    assert caster.spell_slots_3 == before - 1 and not caster.action_available
    assert checked_fly_source(game, target).source_key == ('fly', caster.id)
    return caster


def move(game, actor, x, y, feet):
    state = game.apply(FlightMoveAction(unit_id=actor.id,
        target={'x':x, 'y':y, 'height_feet':feet}))
    assert state.playback.height_cancel_required
    drain(game)
    assert (actor.position.x, actor.position.y, actual_current_feet(game, actor)) == (x,y,feet)


def paid_top():
    session, work, game = actual_factory()
    caster, actor = game.units['sorcerer'], game.units['fighter']
    paid_cast(game, caster, actor)
    turn(game, actor)
    move(game, actor, 5, 10, 5)
    assert current_object_support(game, actor).object_id == 'object.cabinet'
    return session, work, game, caster, actor


def snapshot(work, game):
    return deepcopy((work.state, game.units, getattr(game, '_measured_movement', {}))), work.rng.getstate()


def test_real_selected_access_paid_cast_then_causal_top_takeoff_hover_and_landing():
    session, work, game, caster, actor = paid_top()
    # The paid approach already spent three squares. A genuine diagnostic
    # next own-turn starts on this same actual top before the baseline; the
    # following four-square sequence must fit the six-square ground allowance.
    support = current_object_support(game, actor)
    turn(game, actor)
    assert current_object_support(game, actor) is support
    source, clock, slots, hp, rng = deepcopy(actor.status_sources), caster.concentration_rounds_left, caster.spell_slots_3, actor.hp, work.rng.getstate()
    spent = game._measured_movement[actor.id].spent
    assert spent == 0 and actor.movement_remaining == 6
    move(game, actor, 5, 10, 10)
    assert actor.movement_mode == 'flight' and current_object_support(game, actor) is None
    assert game._measured_movement[actor.id].spent == spent + 1
    move(game, actor, 6, 10, 10)
    move(game, actor, 5, 10, 5)
    assert actor.movement_mode == 'ground' and actor.flight_altitude_feet == 0
    assert current_object_support(game, actor).top_feet == 5
    assert game._measured_movement[actor.id].spent == spent + 4
    assert actor.movement_remaining == 6 - spent - 4 == 2
    assert actor.status_sources == source and caster.concentration_rounds_left == clock
    assert caster.spell_slots_3 == slots and actor.hp == hp and work.rng.getstate() == rng
    assert next(row for row in capture(session,work,game).heroes if row.hero_id==actor.id).object_support == current_object_support(game,actor)


def test_paid_cast_preview_and_cancel_on_an_actual_top_do_not_spend_or_clone():
    _, work, game, caster, actor = paid_top()
    game._end_concentration(caster.id)
    turn(game, caster)
    # Real paid ordinary approach brings Touch to the actual top.
    game.apply(MoveAction(unit_id=caster.id,target=Vec2(x=6,y=11)))
    game.apply(SettleMoveAction())
    before,rng=snapshot(work,game)
    game.apply(CastAction(unit_id=caster.id,ability_id='fly',target_id=actor.id))
    game.apply(ArmAction(unit_id=caster.id,action_id=None))
    assert (work.state,game.units,game._measured_movement)==before and work.rng.getstate()==rng
    assert game.units[actor.id] is actor
    paid_cast(game,caster,actor)
    assert current_object_support(game,actor).top_feet==5


def test_repeated_views_and_original_kernel_top_forecasts_are_read_only():
    _,work,game,_,actor=paid_top()
    before,rng=snapshot(work,game)
    registry=game._botanical_object_supports[actor.id]
    for _ in range(2):
        routes=game._flight_routes(actor)
        game.to_state()
        assert W(5,10,10,'flight') in routes
    assert (work.state,game.units,game._measured_movement)==before and work.rng.getstate()==rng
    assert game._botanical_object_supports[actor.id] is registry
    with _frame_scope(game,actor) as (frame,adapter):
        assert not _valid_point(frame,W(5,10,5,'ground'))  # Original terrain-only default.
        assert _valid_point(frame,W(5,10,5,'ground'),support_adapter=adapter)
        assert _point(frame,5,10,5,support_adapter=adapter)==W(5,10,5,'ground')
        assert _edge(frame,frame.start,frame.start,support_adapter=adapter) is None


def test_paid_dash_and_mode_changes_share_one_distance_and_retained_dash_award():
    _,work,game,_,actor=paid_top()
    spent=game._measured_movement[actor.id].spent
    move(game,actor,5,10,10)
    game.apply(DashAction(unit_id=actor.id))
    ledger=game._measured_movement[actor.id]
    assert ledger.dash_increase==12 and ledger.spent==spent+1
    move(game,actor,5,10,5)
    assert ledger.spent==spent+2 and ledger.dash_increase==12
    assert actor.movement_remaining==6+12-ledger.spent
    assert not actor.action_available


def test_real_paid_second_wind_offers_top_flight_shift_without_ordinary_distance_spend():
    _,work,game,_,actor=paid_top()
    before=deepcopy(game._measured_movement[actor.id])
    uses,action=actor.feature_uses['second_wind'],actor.action_available
    game.apply(CastAction(unit_id=actor.id,ability_id='second_wind'))
    game.apply(SettleCombatAction())
    decision=game.pending_decision
    assert decision.label=='Tactical Shift'
    assert any(option.id=='5,10,10' for option in decision.options)
    assert actor.feature_uses['second_wind']==uses-1 and not actor.bonus_available
    assert actor.action_available==action
    game.apply(DecideAction(decision_id=decision.id,option_id='5,10,10'))
    assert game._pending.award.feature=='tactical_shift'
    award=game._pending.award
    drain(game)
    assert actor.movement_mode=='flight' and actual_current_feet(game,actor)==10
    assert current_object_support(game,actor) is None and award.spent==1
    assert game._measured_movement[actor.id].spent==before.spent
    assert game._measured_movement[actor.id].dash_increase==before.dash_increase


def test_actual_off_turn_critical_award_can_leave_top_without_ordinary_turn_permission():
    _,work,game,_,actor=paid_top()
    # Complete the real preceding diagnostic turn before relocating the enemy.
    # A start seam alone retains the former hero's selection/egress cache;
    # normal Initiative calls this end seam before starting another combatant.
    support=current_object_support(game,actor)
    end_distance=deepcopy(game._measured_movement[actor.id])
    end_remaining,end_rng=actor.movement_remaining,work.rng.getstate()
    game._end_individual_turn(actor)
    assert game.selected_unit_id is None and not game._reachable
    assert game.units[actor.id] is actor and current_object_support(game,actor) is support
    assert game._measured_movement[actor.id]==end_distance
    assert actor.movement_remaining==end_remaining and work.rng.getstate()==end_rng
    enemy=game.units['enemy']
    enemy.position=Vec3(x=4,y=8,z=0)
    # Diagnostic deterministic seed, genuine Random and normal weapon/OA
    # resolution. No asserted critical flag, fake attack result or feature
    # award is supplied to the movement consumer.
    seed=next(seed for seed in range(10000)
        if random.Random(seed).randint(1,20)==20)
    game._start_individual_turn(enemy)  # Genuine diagnostic enemy turn boundary.
    assert game.selected_unit_id is None and not game._reachable
    work.rng.seed(seed)
    assert not game._is_own_turn(actor)
    before=deepcopy(game._measured_movement[actor.id])
    from game_botanical_support_actions import support_action_scope
    with support_action_scope(game):
        beat=game._resolve_held_weapon(actor.id,enemy.id,opportunity=True)
    assert beat.critical and not actor.reaction_available
    decision=game.pending_decision
    # Other actual weapon decisions, if any, retain their original ordering.
    while decision is not None and decision.label!='Remarkable Athlete':
        game.apply(DecideAction(decision_id=decision.id,option_id='skip'))
        decision=game.pending_decision
    assert decision.label=='Remarkable Athlete'
    assert any(option.id=='5,10,10' for option in decision.options)
    game.apply(DecideAction(decision_id=decision.id,option_id='5,10,10'))
    award=game._pending.award
    assert award.feature=='champion_move' and not game._is_own_turn(actor)
    drain(game)
    assert actor.movement_mode=='flight' and actual_current_feet(game,actor)==10
    assert award.spent==1 and game._measured_movement[actor.id].spent==before.spent
    assert game._measured_movement[actor.id].dash_increase==before.dash_increase


def test_floor_difficulty_below_actual_top_does_not_charge_top_contact():
    _,work,game,_,actor=paid_top()
    move(game,actor,5,10,10)
    game.difficult_terrain.add((5,10))
    before,rng=snapshot(work,game)
    route=game._flight_routes(actor)[W(5,10,5,'ground')]
    assert route.cost==1 and route.edges[0].cost==1
    assert (work.state,game.units,game._measured_movement)==before and work.rng.getstate()==rng
    move(game,actor,5,10,5)
    assert current_object_support(game,actor).top_feet==5


def test_real_opportunity_precedes_top_takeoff_and_source_interrupt_discards_tail():
    _,work,game,caster,actor=paid_top()
    enemy=game.units['enemy']
    # Explicit actual diagnostic adversary position; no copied forecast actor.
    enemy.position=Vec3(x=3,y=9,z=0)
    enemy.reaction_available=True
    game.apply(SelectAction(unit_id=actor.id))
    spent=game._measured_movement[actor.id].spent
    game.apply(FlightMoveAction(unit_id=actor.id,target={'x':5,'y':10,'height_feet':15}))
    assert game._pending.opportunity and game._pending.attacker_id==enemy.id
    assert not enemy.reaction_available and actual_current_feet(game,actor)==5
    assert game._measured_movement[actor.id].spent==spent
    game._end_concentration(caster.id)
    game.apply(SettleCombatAction())
    drain(game)
    assert actual_current_feet(game,actor)==5 and current_object_support(game,actor)
    assert game._measured_movement[actor.id].spent==spent


def test_cancel_origin_keeps_real_support_and_cancel_height_pays_only_committed_prefix():
    _,work,game,caster,actor=paid_top()
    before,rng=snapshot(work,game)
    game.apply(FlightMoveAction(unit_id=actor.id,target={'x':5,'y':10,'height_feet':15}))
    game.apply(FlightCancelAction(stop={'x':5,'y':10,'height_feet':5}))
    assert (work.state,game.units,game._measured_movement)==before and work.rng.getstate()==rng
    spent=game._measured_movement[actor.id].spent
    game.apply(FlightMoveAction(unit_id=actor.id,target={'x':5,'y':10,'height_feet':15}))
    game.apply(FlightCancelAction(stop={'x':5,'y':10,'height_feet':10}))
    assert actual_current_feet(game,actor)==10 and actor.movement_mode=='flight'
    assert game._measured_movement[actor.id].spent==spent+1
    assert game._pending is None and not game._playback_queue
    assert checked_fly_source(game,actor).caster_id==caster.id


def test_expiry_uses_original_highest_real_support_then_real_destroyed_top_fall_once():
    _,work,game,caster,actor=paid_top()
    move(game,actor,5,10,15)
    # Diagnostic spell access. Feather Fall (SRD 5.2 p. 130) now pauses
    # pre-landing on measured maps so the continuation owns support, Web
    # contact and ForcedFallEvent provenance across Use or Skip.
    from srd.abilities import get_ability, granted_ability_ids_for
    from srd.wave_d2 import FEATHER_FALL_COMBAT_REASON
    caster.granted_abilities.append('feather_fall')
    assert 'feather_fall' in granted_ability_ids_for(caster)
    assert caster.reaction_available and caster.spell_slots_1 > 0
    assert game._ability_enablement(caster, get_ability('feather_fall'), game.units.values())[:2] == (
        False, FEATHER_FALL_COMBAT_REASON)
    slots = caster.spell_slots_1
    hp,rng,spent=actor.hp,work.rng.getstate(),game._measured_movement[actor.id].spent
    # Genuine source lifecycle pauses pre-landing while Feather Fall is offered.
    game._end_concentration(caster.id)
    assert game.pending_decision is not None and game.pending_decision.label == 'Feather Fall'
    assert actor.movement_mode == 'flight' and actual_current_feet(game, actor) == 15
    assert current_object_support(game, actor) is None and actor.hp == hp
    # Declining spends nothing and settles onto the 5-ft cabinet top with 1d6 damage + Prone.
    game.apply(DecideAction(decision_id=game.pending_decision.id, option_id='skip'))
    assert game.pending_decision is None and caster.reaction_available and caster.spell_slots_1 == slots
    assert current_object_support(game,actor).top_feet==5
    assert 1<=hp-actor.hp<=6 and 'prone' in actor.conditions
    assert game._measured_movement[actor.id].spent==spent
    after,after_rng=snapshot(work,game)
    assert game._settle_lost_flight()==()
    assert (work.state,game.units,game._measured_movement)==after and work.rng.getstate()==after_rng
    hp,rng=actor.hp,work.rng.getstate()
    obj=game.units['object.cabinet']
    # Destroying the 5-ft cabinet causes a 5-ft drop (<10 ft): settles synchronously without Feather Fall.
    assert game._hurt(obj,10,Dice(work.rng),damage_type='bludgeoning')==10
    assert game.pending_decision is None
    assert current_object_support(game,actor) is None and actual_current_feet(game,actor)==0
    assert actor.hp==hp and work.rng.getstate()==rng


def test_destroyed_object_below_hover_never_supports_landing_or_new_takeoff():
    _,work,game,caster,actor=paid_top()
    move(game,actor,5,10,10)
    game._hurt(game.units['object.cabinet'],10,Dice(work.rng),damage_type='bludgeoning')
    routes=game._flight_routes(actor)
    assert W(5,10,5,'ground') not in routes and W(5,10,5,'flight') in routes
    hp=actor.hp
    game._end_concentration(caster.id)
    assert actual_current_feet(game,actor)==0 and current_object_support(game,actor) is None
    assert 1<=hp-actor.hp<=6


def test_original_body_ceiling_and_diagonal_sweep_guards_remain_authoritative():
    _,work,game,_,actor=paid_top()
    before,rng=snapshot(work,game)
    with _frame_scope(game,actor) as (frame,adapter):
        assert not _clear(frame,W(5,10,20,'flight'),support_adapter=adapter)
        assert _edge(frame,frame.start,W(5,10,0,'ground'),support_adapter=adapter) is None
        assert landing_reason(frame,W(5,10,0,'ground'),support_adapter=adapter) is not None
    assert (work.state,game.units,game._measured_movement)==before and work.rng.getstate()==rng


def test_real_spider_body_on_one_diagonal_corner_blocks_an_otherwise_clear_endpoint():
    _,work,game,_,actor=paid_top()
    # A diagnostic actual body placement, not a cloned forecast or substitute
    # actor. The 2x2 Spider occupies x=3..4/y=10..11, so only the west corner
    # of (5,10)->(4,9) intersects it at the current five-foot elevation.
    game.units['enemy'].position=Vec3(x=3,y=10,z=0)
    before,rng=snapshot(work,game)
    with _frame_scope(game,actor) as (frame,adapter):
        endpoint=W(4,9,5,'flight')
        assert _clear(frame,endpoint,support_adapter=adapter)
        assert _edge(frame,frame.start,endpoint,support_adapter=adapter) is None
    assert (work.state,game.units,game._measured_movement)==before and work.rng.getstate()==rng
