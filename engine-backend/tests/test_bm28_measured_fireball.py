"""Actual Source/Work Fireball diagnostics, not earned/player acceptance.

Fireball131, Cover15, Targets106, Area177/Sphere188, Web174/Burning178,
rules/SRD_CC_v5.2.pdf; NOTICE. No test installs spell access or a fake Game MRO.
The real reviewed shared dependency joins must be staged before running this.
"""
from copy import deepcopy
import random

import pytest
from pydantic import ValidationError

from adventure.botanical_arena import build_botanical_arena
from adventure.botanical_object_burning import bind_authored_object_burning
from adventure.botanical_scene_positions import initialize_scene_positions
from adventure.district import DistrictSession
from adventure.progression import apply_class_level
from game import GameSession
from game_authored_object_measured import MeasuredObjectPlacement
from game_botanical_fireball_volume import (
    BotanicalFireballVolumeMixin, measured_fireball_volume,
)
from game_botanical_object_support import actual_current_body
from game_botanical_scene_runtime import bind_scene_runtime
from game_c5_fireball import FireballPoint
from models import (ArmAction, CastAction, CharacterDraft, DecideAction,
                    SettleCombatAction, Vec2, Vec3)
from srd.abilities import get_ability
from srd.character import finalize_character
from srd.spell_access import apply_choices, pending_view, recommended
from test_bm26b_contract import encounter, geometry
from test_candidate import action, catalog
from test_candidate_v8 import cache_package, validate


def diagnostic(*, gallery=True, tree=False, selected=True, web=False):
    """Actual diagnostic Source construction; no campaign reward/earned claim."""
    assert BotanicalFireballVolumeMixin in GameSession.__mro__
    raw = cache_package()
    if tree:
        raw['encounters'][0] = encounter(tree=True)
    raw['encounters'][0]['geometry'] = geometry(21 if tree else 15, 21 if tree else 15,
                                               gallery=gallery)
    raw['actions'].append(action('battle.finish',
        [dict(op='resolve_encounter', encounter='encounter.probe', method='combat')],
        where='room', trigger='combat_resolved', encounter='encounter.probe'))
    origin = dict(x=9, y=18) if tree else dict(x=6, y=12)
    raw['measured_scenes'] = [dict(location='room', encounter='encounter.probe',
        initial_deployment=dict(kind='existing_southern_formation', origin=origin, support_feet=0))]
    raw['object_placements'] = [dict(object='object.cabinet', location='room',
        encounter='encounter.probe', position=dict(x=5, y=10), footprint_w=1,
        footprint_h=1, support_feet=0, foot_feet=0, body_feet=5, solid=True,
        cover_degree='half', target_sample_offset_feet=5)]
    ir = validate(raw)
    records = [finalize_character(CharacterDraft(name=key, species_id='human',
        background_id='soldier', class_id=key), character_id=key)
        for key in ('fighter', 'sorcerer', 'cleric', 'rogue')]
    session = DistrictSession(ir, records, catalog=catalog(), rng=random.Random(27))
    work, state = session._work, session._work.state
    state.location = 'room'
    state.known_locations.add('room')
    state.visited_locations.discard('room')
    for key, unit in state.party.units.items():
        apply_class_level(unit, 3)
        apply_class_level(unit, 5)
        # Resolve each actual pending level-selection consumer. Existing lower
        # picks are retained; Fireball is chosen only at its eligible rank.
        while (view := pending_view(unit)) is not None:
            previous = unit.spell_selection
            if key == 'sorcerer':
                extra = ['web'] if web and view.level == 3 else []
                extra += ['fireball'] if selected and view.level == 5 else []
                previous = previous.model_copy(update={
                    'prepared': [*previous.prepared, *extra]})
            choice = recommended(unit.class_kit, view.level, previous=previous,
                divine_order=unit.divine_order, primal_order=unit.primal_order)
            apply_choices(unit, choice, view.revision)
        record = state.party.records[key]
        record.class_level, record.subclass = unit.class_level, unit.subclass
        record.hp, record.hp_max = unit.hp, unit.hp_max
        record.spell_selection, record.spell_selection_level = (
            deepcopy(unit.spell_selection), unit.spell_selection_level)
    spec = session.program.encounters[0]
    first = initialize_scene_positions(session.program, state, {}, location='room',
        encounter_id=spec.id, geometry=spec.geometry, deployment='attacking', approach='S')
    state.scene_positions['room'] = first
    state.visited_locations.add('room')
    state.mode, state.active_encounter = 'combat', spec.id
    game = build_botanical_arena(session.program, state, work.rng,
                                lambda key: session.texts[key].text)
    declarations = session.program.object_placements
    placements = {row.object: MeasuredObjectPlacement(object_id=row.object,
        location_id=row.location, encounter_id=row.encounter,
        position=(row.position.x, row.position.y), **{key: getattr(row, key) for key in
        ('footprint_w', 'footprint_h', 'support_feet', 'foot_feet', 'body_feet',
         'solid', 'cover_degree', 'target_sample_offset_feet')}) for row in declarations}
    game.bind_authored_objects(session.program, state, placements)
    game.bind_monster_web_state(session.program, state)
    work.game = game
    bind_scene_runtime(game, session.program, work)
    bind_authored_object_burning(game, session.program, work)
    game.deployment_pending = game.show_deployment_zone = False
    caster = game.units['sorcerer']
    game._start_individual_turn(caster)
    game.selected_unit_id = caster.id
    return session, work, game, caster


def volume(game, caster, x, y, feet=0):
    return measured_fireball_volume(game, caster, game._effective_ability(caster,
        get_ability('fireball')), FireballPoint(x=x, y=y, height_feet=feet))


def snapshot(work, game):
    return (deepcopy((work.state, game.units, game.consumable_stock.characters)),
            work.rng.getstate())


def settle(game):
    while game._pending is not None:
        game.apply(SettleCombatAction())


def fireball(game, caster, **kw):
    return game.apply(CastAction(unit_id=caster.id, ability_id='fireball', **kw))


def paid_web(game, caster):
    """Pay the real selected Web; never construct or append an AreaEffect."""
    # Diagnostic source placement keeps its caster outside the later blast.
    # No played movement or earned-party journey is claimed by this fixture.
    caster.position = Vec3(x=14, y=13, z=0)
    slots = caster.spell_slots_2
    game.apply(CastAction(unit_id=caster.id, ability_id='web',
                          target=Vec2(x=4, y=8), confirm=True))
    settle(game)
    assert caster.spell_slots_2 == slots - 1 and not caster.action_available
    area = next(area for area in caster.area_effects if area.ability_id == 'web')
    assert area.source_id == caster.id and area.measured_source_origin is not None
    game._start_individual_turn(caster)
    game.selected_unit_id = caster.id
    return area


def test_actual_selection_preserves_lower_picks_and_unselected_access_refuses():
    _, work, game, caster = diagnostic(selected=False)
    before = snapshot(work, game)
    assert 'fireball' not in caster.spell_selection.prepared
    with pytest.raises(ValueError, match='not available'):
        fireball(game, caster, target=Vec2(x=3, y=3), confirm=True)
    assert snapshot(work, game) == before
    _, _, _, chosen = diagnostic()
    assert 'fireball' in chosen.spell_selection.prepared
    assert len(chosen.spell_selection.prepared) == 9
    assert set(recommended('sorcerer', 1).prepared) <= set(chosen.spell_selection.prepared)


def test_preview_cancel_is_read_only_for_rng_resources_objects_and_web():
    _, work, game, caster = diagnostic(web=True)
    area = paid_web(game, caster)
    before = snapshot(work, game)
    armed = game.apply(ArmAction(unit_id=caster.id, action_id='fireball'))
    assert next(row for row in armed.combat_actions if row.id == 'fireball').target_filter == 'area'
    assert Vec2(x=4, y=10) in armed.area_aim_tiles
    assert snapshot(work, game) == before
    state = fireball(game, caster, target=Vec2(x=4, y=10), target_height_feet=5)
    assert state.ability_points and state.status_aim_height_feet == 5
    assert snapshot(work, game) == before
    assert not area.burning_tiles
    game.apply(ArmAction(unit_id=caster.id, action_id=None))
    assert snapshot(work, game) == before
    assert work.state.authored_objects['object.cabinet'].burning is None


def test_floor_gallery_shadow_and_explicit_upper_aim_use_actual_feet():
    _, _, game, caster = diagnostic()
    native = game.units['enemy']
    native.position = Vec3(x=3, y=1, z=0)
    game.units['fighter'].position = Vec3(x=3, y=3, z=0)
    assert actual_current_body(game, native).foot_feet == 10
    floor = volume(game, caster, 3, 3)
    upper = volume(game, caster, 3, 2, 20)
    assert native.id not in {hit.unit_id for hit in floor.creatures}
    assert {'fighter', native.id} <= {hit.unit_id for hit in upper.creatures}
    assert any(p.height_feet == 10 for p in upper.cells)
    assert any(p.height_feet == 0 for p in upper.cells)
    # Floor eyes cannot aim through the solid gallery to its low support top.
    # Direct derivation avoids a Game.apply rollback changing fixture owners.
    with pytest.raises(ValueError, match=r'^Choose a point in range with a clear path\.$'):
        volume(game, caster, 3, 1, 10)
    # Diagnostic placement only, not played climbing or earned movement.
    caster.position = Vec3(x=5, y=1, z=0)
    assert not set(caster.occupied_cells()) & set(native.occupied_cells())
    assert actual_current_body(game, caster).foot_feet == 10
    state = fireball(game, caster, target=Vec2(x=3, y=1))
    assert game._fireball_aim.height_feet == state.status_aim_height_feet == 10


def test_cover_origin_is_actual_point_without_granting_a_fake_caster_body():
    _, work, game, caster = diagnostic()
    game.units['fighter'].position = Vec3(x=6, y=10, z=0)
    before = snapshot(work, game)
    low = volume(game, caster, 4, 10)
    high = volume(game, caster, 4, 10, 5)
    assert next(hit.cover_bonus for hit in low.creatures if hit.unit_id == 'fighter') == 2
    assert next(hit.cover_bonus for hit in high.creatures if hit.unit_id == 'fighter') == 0
    assert snapshot(work, game) == before
    copied = caster.model_copy(deep=True)
    with pytest.raises(ValueError, match='exact_owned_caster'):
        volume(game, copied, 4, 10)
    assert snapshot(work, game) == before


def test_real_caster_can_cover_a_recipient_from_the_remote_blast_origin():
    _, _, game, caster = diagnostic()
    caster.position = Vec3(x=5, y=9, z=0)
    game.units['fighter'].position = Vec3(x=6, y=9, z=0)
    blocked = volume(game, caster, 4, 9)
    assert next(hit.cover_bonus for hit in blocked.creatures if hit.unit_id == 'fighter') == 2
    caster.position = Vec3(x=8, y=9, z=0)
    clear = volume(game, caster, 4, 9)
    assert next(hit.cover_bonus for hit in clear.creatures if hit.unit_id == 'fighter') == 0


@pytest.mark.parametrize('point', [(5, 10, 0), (3, 1, 0), (4, 10, 6), (4, 10, 25)])
def test_solid_interior_below_gallery_nonvoxel_or_above_ceiling_refuse_before_spend(point):
    _, work, game, caster = diagnostic()
    before = snapshot(work, game)
    with pytest.raises(ValueError):
        fireball(game, caster, target=Vec2(x=point[0], y=point[1]),
                 target_height_feet=point[2], confirm=True)
    assert snapshot(work, game) == before


def test_complete_source_solid_or_ceiling_body_collision_refuses_no_cost():
    _, work, game, caster = diagnostic()
    game.units['fighter'].position = Vec3(x=5, y=10, z=0)
    before = snapshot(work, game)
    with pytest.raises(ValueError, match='solid_body_intersection'):
        volume(game, caster, 4, 10)
    assert snapshot(work, game) == before
    game.units['fighter'].position = Vec3(x=6, y=10, z=0)
    game.units['enemy'].position = Vec3(x=3, y=2, z=0)  # Mixed full footprint.
    before = snapshot(work, game)
    with pytest.raises(ValueError, match='mixed_support'):
        volume(game, caster, 4, 10)
    assert snapshot(work, game) == before


def test_wrong_work_rng_or_stale_source_refuses_preview_and_confirmation():
    _, work, game, caster = diagnostic()
    fireball(game, caster, target=Vec2(x=3, y=3))
    game.rng = random.Random(27)  # Same values do not confer current RNG identity.
    before = snapshot(work, game)
    with pytest.raises(ValueError, match='current_owner|work_rng|^object_burning_actual_game_rng_required$'):
        fireball(game, caster, confirm=True)
    assert snapshot(work, game) == before
    game.rng = work.rng
    context = game.botanical_context
    game.botanical_context = context.model_copy(update={'location': 'hub'})
    before = snapshot(work, game)
    with pytest.raises(ValueError):
        fireball(game, caster, confirm=True)
    assert snapshot(work, game) == before


def test_quiet_native_uses_exact_current_retained_owner_and_rejects_copied_unit(tmp_path, monkeypatch):
    from game_botanical_quiet import current_quiet_geometry_owner
    from test_bm28_revivify_quiet_scene import _campaign
    session = _campaign(tmp_path, monkeypatch)

    def inspect(work):
        owner = current_quiet_geometry_owner(work, session.program)
        assert owner is not None
        assert owner.work is work and owner.program is session.program
        game = owner.game
        assert game is work.game
        caster, native = game.units['sorcerer'], game.units['enemy']
        before = snapshot(work, game)
        result = volume(game, caster, 3, 3)
        assert native.id in {hit.unit_id for hit in result.creatures}
        assert snapshot(work, game) == before
        game.units[native.id] = native.model_copy(deep=True)
        try:
            with pytest.raises(ValueError, match='exact_quiet_native_owner'):
                volume(game, caster, 3, 3)
        finally:
            game.units[native.id] = native
        assert snapshot(work, game) == before
    session._transaction(session.state.revision, inspect)


def test_confirmation_recaptures_death_and_repositioned_friendly_membership():
    _, work, game, caster = diagnostic()
    game.units['fighter'].position = Vec3(x=6, y=6, z=0)
    first = fireball(game, caster, target=Vec2(x=6, y=6))
    assert {'enemy', 'fighter'} <= set(game.selected_target_ids)
    game.units['enemy'].dead = True
    game.units['cleric'].position = Vec3(x=7, y=6, z=0)
    before = game.units['cleric'].hp
    state = fireball(game, caster, confirm=True)
    assert 'enemy' not in state.playback.target_ids and 'cleric' in state.playback.target_ids
    assert game.units['cleric'].hp < before
    assert caster.spell_slots_3 == 1 and not caster.action_available
    assert caster.leveled_spell_this_turn
    assert first.ability_tiles


def test_actual_paid_common_damage_includes_friendly_downed_and_partial_large_footprint_once():
    _, _, game, caster = diagnostic()
    caster.position = Vec3(x=6, y=7, z=0)
    game.units['fighter'].position = Vec3(x=6, y=6, z=0)
    downed = game.units['rogue']
    downed.position, downed.hp = Vec3(x=7, y=6, z=0), 0
    dead = game.units['cleric']
    dead.dead = True
    state = fireball(game, caster, target=Vec2(x=8, y=6), confirm=True)
    damages = [entry for entry in state.combat_log if entry.kind == 'damage'
               and entry.attack_name == 'Fireball']
    assert len(damages) == 4  # Caster/fighter/downed/spider, never per Spider tile.
    assert all(len(entry.damage_faces) == 8 for entry in damages)
    assert len({tuple(entry.damage_faces) for entry in damages}) == 1
    assert 'cleric' not in state.playback.target_ids and 'rogue' in state.playback.target_ids
    assert downed.dead or downed.death_failures > 0
    assert caster.spell_slots_3 == 1 and not caster.action_available
    assert state.playback.projectile.target == Vec2(x=8, y=6)


def test_actual_fly_in_open_tree_scene_changes_membership_without_flattening():
    _, _, game, caster = diagnostic(gallery=False, tree=True)
    target = game.units['fighter']
    game.apply(CastAction(unit_id=caster.id, ability_id='fly', target_ids=[target.id], confirm=True))
    settle(game)
    target.position = Vec3(x=10, y=10, z=0)
    target.movement_mode, target.flight_altitude_feet = 'flight', 25
    ground = volume(game, caster, 10, 10)
    raised = volume(game, caster, 10, 10, 10)
    assert actual_current_body(game, game.units['enemy']).body_feet == 15
    assert target.id not in {hit.unit_id for hit in ground.creatures}
    assert target.id in {hit.unit_id for hit in raised.creatures}
    assert target.flight_altitude_feet == 25


def test_genuine_cabinet_top_freezes_true_playback_heights():
    from test_bm29_solid_object_support import actual_top
    session, work, game, top = actual_top()
    caster = game.units['sorcerer']
    while (view := pending_view(caster)) is not None:
        previous = caster.spell_selection
        if view.level == 5:
            previous = previous.model_copy(update={'prepared': [*previous.prepared, 'fireball']})
        apply_choices(caster, recommended('sorcerer', view.level, previous=previous), view.revision)
    bind_authored_object_burning(game, session.program, work)
    game._start_individual_turn(caster)
    game.selected_unit_id = caster.id
    assert actual_current_body(game, top).foot_feet == 5
    state = fireball(game, caster, target=Vec2(x=5, y=10), target_height_feet=5, confirm=True)
    assert state.playback.projectile.target_height_feet == 5
    assert state.playback.impact.target_height_feet == 5
    assert any((p.x, p.y, p.height_feet) == (5, 10, 5) for p in state.playback.impact.points)


def test_actual_paid_flying_caster_freezes_source_and_distinct_aim_heights():
    _, _, game, caster = diagnostic()
    game.apply(CastAction(unit_id=caster.id, ability_id='fly', target_ids=[caster.id], confirm=True))
    settle(game)
    caster.movement_mode, caster.flight_altitude_feet = 'flight', 15
    game._start_individual_turn(caster)
    game.selected_unit_id = caster.id
    state = fireball(game, caster, target=Vec2(x=4, y=10), target_height_feet=5, confirm=True)
    assert caster.spell_slots_3 == 0
    assert state.playback.projectile.origin_height_feet == 15
    assert state.playback.projectile.target_height_feet == 5
    assert state.playback.impact.origin_height_feet == 15
    assert state.playback.impact.target_height_feet == 5


def test_source_object_ignites_without_immediate_hp_or_timer_damage_and_real_web_contact():
    _, work, game, caster = diagnostic(web=True)
    area = paid_web(game, caster)
    hp = work.state.authored_objects['object.cabinet'].hp
    contacts = volume(game, caster, 4, 10, 5).web_contacts
    assert contacts and all(hit.point.height_feet == 0 for hit in contacts)
    state = fireball(game, caster, target=Vec2(x=4, y=10), target_height_feet=5, confirm=True)
    retained = work.state.authored_objects['object.cabinet']
    assert retained.hp == hp and retained.burning is not None
    assert retained.burning.ignited_round == retained.burning.last_tick_round == work.state.elapsed_rounds
    assert area.burning_tiles
    assert game.units['object.cabinet'].object_burning
    assert state.playback.projectile.target_height_feet == 5




def paid_source_web_session():
    """Initial diagnostic paid quiet Web; genuine Source and pending choices.

    The initial L5/quiet-turn fixture is diagnostic, not a production quiet API.
    All heroes remain the existing actual quartet; natives receive no spells.
    """
    from adventure.level_choices import apply_level_choices
    from game_botanical_quiet import current_quiet_geometry_owner
    from test_bm29_native_scene_elapsed import source_session, actual_cast
    session = source_session(two_rooms=True, combat_routes=True)

    def select(work):
        game = current_quiet_geometry_owner(work, session.program).game
        caster = game.units['sorcerer']
        lower = set(caster.spell_selection.prepared)
        while (view := pending_view(caster)) is not None:
            extra = ['web'] if view.level == 3 else ['fireball'] if view.level == 5 else []
            previous = caster.spell_selection.model_copy(update={
                'prepared': [*caster.spell_selection.prepared, *extra]})
            choice = recommended('sorcerer', view.level, previous=previous)
            apply_choices(caster, choice, view.revision)
        apply_level_choices(caster, caster.class_level, {'metamagic': ['transmuted', 'careful']})
        record = work.state.party.records[caster.id]
        record.spell_selection = deepcopy(caster.spell_selection)
        record.spell_selection_level = caster.spell_selection_level
        record.granted_abilities = list(caster.granted_abilities)
        record.metamagic_choices = list(caster.metamagic_choices)
        assert lower <= set(caster.spell_selection.prepared)
        assert {'web', 'fireball'} <= set(caster.spell_selection.prepared)
    session._transaction(session.state.revision, select)
    before = session.state.party.units['sorcerer'].spell_slots_2
    actual_cast(session, 'web', aim=(7, 7))
    source = session.state.party.units['sorcerer']
    area = next(row for row in source.area_effects if row.ability_id == 'web')
    assert source.spell_slots_2 == before - 1
    assert area.measured_source_origin is not None
    assert area.measured_source_origin.location == 'room'
    return session, area.id, deepcopy(area.measured_source_origin)


@pytest.mark.parametrize('effective_type', ['fire', 'cold'])
def test_paid_web_departure_return_current_room_preview_refusal_and_effective_fire_contact(effective_type):
    """Real travel and combat return; initial paid quiet Web is diagnostic.

    Web174/Fireball131, rules/SRD_CC_v5.2.pdf; NOTICE. Ordinary quiet Web
    has no production consumer yet. The retained initial paid-cast fixture
    is not claimed as player/earned quiet casting. Final Fireball uses the
    genuine District combat/deployment/Initiative/optional-replay protocol.
    """
    from game_botanical_quiet import current_quiet_geometry_owner
    from game_botanical_scene_elapsed import actual_current_source_areas
    from models import SelectAction
    from test_bm28_real_combat_fireball import (
        _current, _request, _caster_turn, _settle_requests,
    )
    session, area_id, origin = paid_source_web_session()
    route = session.program.routes[0].id
    session.travel(route, expected_revision=session.state.revision)
    assert session.state.location == 'hub'

    def inspect_elsewhere(work):
        game = current_quiet_geometry_owner(work, session.program).game
        assert all(game.units[key] is unit for key, unit in work.state.party.units.items())
        assert not any(area.id == area_id for _, area in actual_current_source_areas(game))
        before = snapshot(work, game)
        assert not volume(game, game.units['sorcerer'], 7, 7).web_contacts
        assert snapshot(work, game) == before
    session._transaction(session.state.revision, inspect_elsewhere)
    session.travel(route, expected_revision=session.state.revision)
    assert session.state.location == 'room'

    def inspect_return(work):
        game = current_quiet_geometry_owner(work, session.program).game
        caster = game.units['sorcerer']
        source, area = next(pair for pair in actual_current_source_areas(game)
                            if pair[1].id == area_id)
        assert source is caster
        assert area is next(row for row in caster.area_effects if row.id == area_id)
        assert area.measured_source_origin == origin
        before = snapshot(work, game)
        contacts = volume(game, caster, 7, 7).web_contacts
        assert contacts and all(hit.source_id == caster.id and hit.area_id == area_id
                                for hit in contacts)
        assert snapshot(work, game) == before
    session._transaction(session.state.revision, inspect_return)

    # Adversarial mutation lives only in a disposable speculative Work. Catch
    # OUTSIDE its transaction; never repair an invalid local owner and continue.
    baseline_state, baseline_rng, baseline_work = (
        session.state, session.rng_state(), session._work)
    def corrupt_origin(work):
        game = current_quiet_geometry_owner(work, session.program).game
        caster = game.units['sorcerer']
        area = next(row for row in caster.area_effects if row.id == area_id)
        area.measured_source_origin = area.measured_source_origin.model_copy(
            update={'source_sha256': '0' * 64})
        volume(game, caster, 7, 7)
        raise AssertionError('Corrupt origin was admitted')
    with pytest.raises(ValueError, match='changed_area_origin_source'):
        session._transaction(session.state.revision, corrupt_origin)
    assert session._work is baseline_work
    assert session.state == baseline_state and session.rng_state() == baseline_rng
    session._transaction(session.state.revision, inspect_return)

    session.execute('start.encounter.probe', expected_revision=session.state.revision,
                    confirmed=True)
    _current(session)
    _caster_turn(session)
    _request(session, SelectAction(unit_id='sorcerer'))
    work, game, caster = _current(session)
    assert (caster.position.x, caster.position.y) == (7, 12)
    actual = next(row for row in caster.area_effects if row.id == area_id)
    assert actual.measured_source_origin == origin and not actual.burning_tiles
    live_volume = volume(game, caster, 7, 7)
    assert 'object.cabinet' in live_volume.object_ids
    assert caster.id not in {hit.unit_id for hit in live_volume.creatures}
    contacts = live_volume.web_contacts
    assert contacts and all(hit.source_id == caster.id and hit.area_id == area_id
                            for hit in contacts)
    before = snapshot(work, game)
    _request(session, CastAction(unit_id='sorcerer', ability_id='fireball',
                                target=Vec2(x=7, y=7)))
    work, game, caster = _current(session)
    expected_preview = deepcopy(before)
    expected_preview[0][0].revision += 1
    assert work.state.revision == before[0][0].revision + 1
    assert game.armed_action_id == 'fireball' and snapshot(work, game) == expected_preview
    _request(session, ArmAction(unit_id='sorcerer', action_id=None))
    work, game, caster = _current(session)
    expected_cancel = deepcopy(before)
    expected_cancel[0][0].revision += 2
    assert work.state.revision == expected_preview[0][0].revision + 1
    assert snapshot(work, game) == expected_cancel

    before_refusal = snapshot(work, game)
    baseline_work, baseline_game = work, game
    # The production request owns the failed speculative replay and discards it.
    with pytest.raises(ValueError, match='aim_inside_source_solid'):
        session.combat(CastAction(unit_id='sorcerer', ability_id='fireball',
            target=Vec2(x=5, y=10), target_height_feet=0, confirm=True),
            expected_revision=session.state.revision)
    work, game, caster = _current(session)
    assert work is baseline_work and game is baseline_game
    assert snapshot(work, game) == before_refusal
    actual = next(row for row in caster.area_effects if row.id == area_id)
    assert actual.measured_source_origin == origin and not actual.burning_tiles
    l2, slots, points = (caster.spell_slots_2, caster.spell_slots_3,
                        caster.feature_uses['sorcery_points'])
    if effective_type == 'cold':
        _request(session, CastAction(unit_id='sorcerer', ability_id='metamagic_transmuted'))
    _request(session, CastAction(unit_id='sorcerer', ability_id='fireball',
                                target=Vec2(x=7, y=7), confirm=True))
    work, game, caster = _current(session)
    if effective_type == 'cold':
        decision = game.pending_decision
        assert decision is not None and decision.label == 'Transmuted Spell'
        assert 'cold' in {option.id for option in decision.options}
        assert caster.spell_slots_3 == slots
        assert caster.feature_uses['sorcery_points'] == points
        _request(session, DecideAction(decision_id=decision.id, option_id='cold'))
        work, game, caster = _current(session)
    actual = next(row for row in caster.area_effects if row.id == area_id)
    assert actual.measured_source_origin == origin
    assert caster.spell_slots_3 == slots - 1 and caster.spell_slots_2 == l2
    assert caster.feature_uses['sorcery_points'] == points - int(effective_type == 'cold')
    assert not caster.action_available and caster.leveled_spell_this_turn
    assert bool(actual.burning_tiles) == (effective_type == 'fire')
    assert work.state.authored_objects['object.cabinet'].burning is not None
    _settle_requests(session)
    work, _, caster = _current(session)
    actual = next(row for row in caster.area_effects if row.id == area_id)
    assert actual.measured_source_origin == origin
    assert bool(actual.burning_tiles) == (effective_type == 'fire')
    assert caster.spell_slots_3 == slots - 1 and caster.spell_slots_2 == l2
    assert caster.feature_uses['sorcery_points'] == points - int(effective_type == 'cold')


@pytest.mark.parametrize('value', [True, 5.0, '5', -5])
def test_height_intent_has_strict_protocol_scalars(value):
    with pytest.raises(ValidationError):
        CastAction(unit_id='sorcerer', ability_id='fireball',
                   target=Vec2(x=4, y=10), target_height_feet=value)
