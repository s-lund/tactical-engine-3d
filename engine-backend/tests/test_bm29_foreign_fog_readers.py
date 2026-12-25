"""Source-only causal definitions for Root's retained-Fog reader composition.

Fog Cloud p133 / Vision and Light, rules/SRD_CC_v5.2.pdf; NOTICE. Synthetic
initial Source/builds, real factories/casts/travel/elapsed consumers. No test
in this preparation packet has executed or supplies earned/player acceptance.
"""
from copy import copy, deepcopy
import random

import pytest

from adventure import district_services as services
from adventure.district import DistrictSession
from adventure.progression import apply_class_level
from game_botanical_foreign_fog import (
    fog_ray_tests, context_fog_ray_tests, measured_floor_visible,
)
from game_botanical_quiet import current_quiet_geometry_owner
from game_botanical_scene_elapsed import NativeElapsedOwner, source_unit
from models import CharacterDraft
from srd.character import finalize_character
from srd.dice import Dice
from test_bm29_native_scene_elapsed import actual_cast, elapse
from test_bm26b_contract import geometry
from test_candidate import action, catalog
from test_candidate_v8 import cache_package, validate


def fog_session(*, gallery=False, dark=False, two_casters=False):
    """Lawful synthetic initial builds; normal first entry creates both rooms."""
    raw = cache_package()
    encounter = raw['encounters'][0]
    encounter['geometry'] = geometry(gallery=gallery)
    encounter['combatants'][0].update(x=7, y=8, facing='S')
    actor = deepcopy(next(row for row in raw['actors'] if row['id'] == 'enemy'))
    actor['id'] = 'enemy.second'
    raw['actors'].append(actor)
    spec = deepcopy(encounter['combatants'][0])
    spec.update(actor='enemy.second', x=2, y=8)
    encounter['combatants'].append(spec)
    actor = deepcopy(actor)
    actor.update(id='enemy.hub', location='hub')
    raw['actors'].append(actor)
    hub = deepcopy(encounter)
    hub.update(id='encounter.hub', location='hub', reward_event='hub.reward')
    hub['geometry'] = geometry(gallery=False)
    hub['combatants'] = [dict(deepcopy(spec), actor='enemy.hub', x=11, y=5)]
    raw['encounters'].append(hub)
    reward = deepcopy(next(row for row in raw['rewards'] if row['id'] == encounter['reward_event']))
    reward['id'] = 'hub.reward'
    raw['rewards'].append(reward)
    for row in raw['encounters']:
        row['resolution_reward_variants'] = dict(combat='won')
        raw['actions'].append(action('finish.' + row['id'],
            [dict(op='resolve_encounter', encounter=row['id'], method='combat')],
            where=row['location'], trigger='combat_resolved', encounter=row['id']))
    raw['routes'][0]['duration_rounds'] = 1
    raw['measured_scenes'] = [dict(location=location, encounter=identity,
        initial_deployment=dict(kind='existing_southern_formation',
            origin=dict(x=6, y=12), support_feet=0))
        for location, identity in [('room', 'encounter.probe'), ('hub', 'encounter.hub')]]
    raw['object_placements'] = [dict(object='object.cabinet', location='room', encounter='encounter.probe',
        position=dict(x=5, y=10), footprint_w=1, footprint_h=1, support_feet=0,
        foot_feet=0, body_feet=5, solid=True, cover_degree='half', target_sample_offset_feet=5)]
    if dark:
        next(row for row in raw['locations'] if row['id'] == 'room')['lighting'] = 'dark'
    builds = [('fighter', 'fighter'), ('sorcerer', 'sorcerer'), ('cleric', 'cleric'),
              ('sorcerer.two', 'sorcerer') if two_casters else ('rogue', 'rogue')]
    records = [finalize_character(CharacterDraft(name=key, species_id='human',
        background_id='soldier', class_id=kit), character_id=key) for key, kit in builds]
    session = DistrictSession(validate(raw), records, catalog=catalog(), rng=random.Random(27))
    # Initial L5 diagnostic builds, not an earned advancement/resource grant.
    from srd.spell_access import recommended, validate as validate_spells, grant_selection
    for key, unit in session._work.state.party.units.items():
        apply_class_level(unit, 3)
        apply_class_level(unit, 5)
        record = session._work.state.party.records[key]
        record.class_level, record.subclass = unit.class_level, unit.subclass
        record.hp, record.hp_max = unit.hp, unit.hp_max
        if unit.class_kit == 'sorcerer':
            choice = recommended('sorcerer', 5, previous=unit.spell_selection)
            if 'fog_cloud' not in choice.prepared:
                choice.prepared[0] = 'fog_cloud'
            choice = validate_spells('sorcerer', 5, choice, context='creation')
            unit.spell_selection, unit.spell_selection_level = choice, 5
            grant_selection(unit)
            record.spell_selection, record.spell_selection_level = choice.model_copy(deep=True), 5
            record.granted_abilities = list(unit.granted_abilities)
    session.execute('accept', expected_revision=session.state.revision)
    session.travel('door', expected_revision=session.state.revision)
    assert session.state.location == 'room'
    return session


def cast_fog(session, caster='sorcerer', aim=(5, 8)):
    unit = session.state.party.units[caster]
    before = unit.spell_slots_1
    actual_cast(session, 'fog_cloud', caster=caster, aim=aim)
    unit = session.state.party.units[caster]
    assert unit.spell_slots_1 == before - 1 and not unit.action_available
    assert unit.concentrating_ability == 'fog_cloud' and len(unit.area_effects) == 1
    assert unit.area_effects[0].measured_source_origin.location == session.state.location
    return unit.area_effects[0].id


def readonly(owner, game, operation):
    before, rng = deepcopy(owner.state), owner.rng.getstate()
    units = tuple(game.units.items())
    sources = tuple(owner.units().items())
    result = operation()
    assert owner.state == before and owner.rng.getstate() == rng
    assert all(game.units[key] is unit for key, unit in units)
    assert all(owner.units()[key] is unit for key, unit in sources)
    return result


def departed_read(session, monkeypatch, operation, *, read_only=True):
    """Use a real elapsed interval to obtain its genuine old-room timer frame.

    The enclosing service costs1 round; the reader itself is checked read-only
    inside that interval. No caller constructs a timer or borrows a caster body.
    """
    assert session.state.location == 'hub'
    original = NativeElapsedOwner._validate_round_frames
    seen, results = set(), []

    def observe(owner, frames):
        result = original(owner, frames)
        for game in frames:
            if game.botanical_context is not None and game.botanical_context.location == 'room' and id(game) not in seen:
                seen.add(id(game))
                results.append(readonly(owner, game, lambda: operation(owner, game))
                               if read_only else operation(owner, game))
        return result

    with monkeypatch.context() as scoped:
        scoped.setattr(NativeElapsedOwner, '_validate_round_frames', observe)
        elapse(session)
    assert results
    return results


def depart(session):
    session.travel('door', expected_revision=session.state.revision)
    assert session.state.location == 'hub'


def test_paid_fog_departure_keeps_actual_last_room_source_without_borrowed_body(monkeypatch):
    session = fog_session()
    identity = cast_fog(session)
    depart(session)

    def read(owner, game):
        from adventure.botanical_sight import measured_can_see, clear_path
        from game_botanical_scene_elapsed import local_source_areas, require_native_timer
        timer = require_native_timer(game)
        assert timer.receipt is owner.receipts['room']
        assert timer.state is owner.state and timer.rng is owner.rng
        source = source_unit(game, 'sorcerer')
        assert source is owner.party['sorcerer'] and source.id not in game.units
        assert source.area_effects[0].id == identity
        assert source.area_effects[0].measured_source_origin.location == 'room'
        registered_source, registered_area = local_source_areas(game)[0]
        assert registered_source is source and registered_area is source.area_effects[0]
        assert all(unit.controller != 'player' for unit in game.units.values())
        observer, target = game.units['enemy'], game.units['enemy.second']
        queries = fog_ray_tests(game)
        assert len(queries) == 1
        assert clear_path(game.botanical_context, observer, target, game.units.values())
        assert not measured_can_see(game.botanical_context, observer, target, tuple(game.units.values()))
        # Actual old-room eyes to a real floor point, with no absent player or
        # invented Support endpoint standing in for a native observer.
        assert not measured_floor_visible(game, observer, (5, 8))
        assert game.botanical_context.location != owner.state.location
        return identity

    assert departed_read(session, monkeypatch, read) == [identity]


def test_old_room_fog_does_not_leak_into_new_room_forecasts_or_mutate_current_work(monkeypatch):
    session = fog_session()
    cast_fog(session)
    depart(session)

    def inspect(work):
        from game_botanical_scene_elapsed import current_native_elapsed
        from game_botanical_support_actions import actual_ground_forecast_risks, _forecast_floor_visible, _actual_frame
        owner = current_native_elapsed(work.state, work.rng)
        game = current_quiet_geometry_owner(work, session.program).game
        actor = game.units['fighter']
        point = (actor.position.x, actor.position.y)

        def reads():
            from adventure.botanical_volume_navigation import volume_ground_frame, volume_ground_edge
            frame = volume_ground_frame(game, actor)
            destination = next((point[0] + dx, point[1] + dy)
                for dx, dy in ((0, -1), (-1, 0), (1, 0), (0, 1))
                if volume_ground_edge(frame, point, (point[0] + dx, point[1] + dy)) is not None)
            assert destination != point
            assert fog_ray_tests(game) == ()
            assert _forecast_floor_visible(game, actor, point, _actual_frame(game)[1])
            first = actual_ground_forecast_risks(game, actor, point, destination)
            assert actual_ground_forecast_risks(game, actor, point, destination) == first

        readonly(owner, game, reads)

    session._transaction(session.state.revision, inspect)


def test_actual_full_duration_expiry_removes_old_room_fog_without_reader_ticks(monkeypatch):
    session = fog_session()
    cast_fog(session)
    depart(session)
    remaining = session.state.party.units['sorcerer'].concentration_rounds_left
    assert remaining > 0
    elapse(session, remaining)  # Real full remaining lifetime, no shortened timer.
    assert session.state.party.units['sorcerer'].area_effects == []
    assert departed_read(session, monkeypatch, lambda owner, game: fog_ray_tests(game)) == [()]

    def visible_again(owner, game):
        from adventure.botanical_sight import measured_can_see
        assert measured_floor_visible(game, game.units['enemy'], (5, 8))
        assert measured_can_see(game.botanical_context, game.units['enemy'],
                                game.units['enemy.second'], tuple(game.units.values()))
        return True

    assert departed_read(session, monkeypatch, visible_again) == [True]


@pytest.mark.parametrize('ending', ['death', 'replacement', 'wind'])
def test_actual_source_end_removes_foreign_fog_through_existing_consumers(monkeypatch, ending):
    session = fog_session()
    cast_fog(session)
    depart(session)
    if ending == 'replacement':
        actual_cast(session, 'fly', target='fighter')
    elif ending == 'death':
        def kill(work):
            game = current_quiet_geometry_owner(work, session.program).game
            source = game.units['sorcerer']
            game._hurt(source, source.hp + source.hp_max, Dice(work.rng))
            services._sync_hp(work.state)
        session._transaction(session.state.revision, kill)
    else:
        # Diagnostic invocation of the existing declared-strong-wind consumer;
        # this is not a new weather action or normal player wind journey.
        departed_read(session, monkeypatch,
                      lambda owner, game: game.disperse_fog([(5, 8)]), read_only=False)
    assert session.state.party.units['sorcerer'].area_effects == []
    assert departed_read(session, monkeypatch, lambda owner, game: fog_ray_tests(game)) == [()]


def test_two_actual_paid_sources_overlap_and_keep_independent_concentration(monkeypatch):
    session = fog_session(two_casters=True)
    first = cast_fog(session)
    second = cast_fog(session, 'sorcerer.two', aim=(6, 8))
    assert first != second
    depart(session)
    assert departed_read(session, monkeypatch, lambda owner, game: len(fog_ray_tests(game))) == [2]
    actual_cast(session, 'fly', target='fighter', caster='sorcerer')
    assert session.state.party.units['sorcerer'].area_effects == []
    assert session.state.party.units['sorcerer.two'].area_effects[0].id == second
    assert departed_read(session, monkeypatch, lambda owner, game: len(fog_ray_tests(game))) == [1]


def test_actual_gallery_origin_keeps_floor_height_and_open_top_ray_semantics(monkeypatch):
    from test_bm29_quiet_movement import begin, drain, target
    session = fog_session(gallery=True)
    drain(session, begin(session, target(3, 0, 10), hero='sorcerer'))
    row = next(row for row in session.state.scene_positions['room'].heroes if row.hero_id == 'sorcerer')
    assert row.absolute_feet == 10
    cast_fog(session, aim=(5, 1))
    depart(session)

    def read(owner, game):
        query, = fog_ray_tests(game)
        # Pure ray samples are not claimed as creature bodies or standing spots.
        assert query((25.75, 7.5, 25.), (29.25, 7.5, 25.))
        assert not query((25.75, 7.5, 30.), (29.25, 7.5, 30.))
        return True

    assert departed_read(session, monkeypatch, read) == [True]


def test_actual_darkness_and_carried_light_remain_independent_of_fog_reader():
    session = fog_session(dark=True)
    cast_fog(session)

    observations = []

    def visible(work):
        from game_botanical_support_actions import _visible, _actual_frame
        game = current_quiet_geometry_owner(work, session.program).game
        observations.append(_visible(game, game.units['fighter'], game.units['enemy'], _actual_frame(game)[1]))

    session._transaction(session.state.revision, visible)
    assert observations == [False]
    actual_cast(session, 'fly', target='fighter')
    session._transaction(session.state.revision, visible)
    assert observations == [False, False]
    from srd.carried_light import PACK_LIGHTS
    record = session.state.party.records['fighter']
    pack = next(row.id for row in record.carried if 'torch' in PACK_LIGHTS.get(row.id, {}))
    session.light('unpack', 'fighter', pack, expected_revision=session.state.revision)
    session.equip('fighter', 'main_hand', 'torch', expected_revision=session.state.revision)
    session.light('ignite', 'fighter', 'torch', expected_revision=session.state.revision)
    session._transaction(session.state.revision, visible)
    assert observations == [False, False, True]


@pytest.mark.parametrize('copy', ['roster', 'context', 'observer'])
def test_copied_read_inputs_cannot_admit_foreign_source_body_or_context(monkeypatch, copy):
    session = fog_session()
    cast_fog(session)
    depart(session)

    def read(owner, game):
        roster, context = tuple(game.units.values()), game.botanical_context
        observer, target = game.units['enemy'], game.units['enemy.second']
        if copy == 'roster':
            roster = tuple(unit.model_copy(deep=True) for unit in roster)
        elif copy == 'context':
            context = context.model_copy(deep=True)
        else:
            observer = observer.model_copy(deep=True)
        with pytest.raises(ValueError, match='^foreign_fog_(?:complete_actual_roster|exact_actual_context|actual_sight_participant)_required$'):
            context_fog_ray_tests(context, roster, observer=observer, target=target)
        return True

    assert departed_read(session, monkeypatch, read) == [True]


@pytest.mark.parametrize('corruption', ['borrowed_caster', 'resource_copy', 'origin_sha'])
def test_corrupt_foreign_ownership_refuses_and_rolls_back_committed_state_rng(monkeypatch, corruption):
    session = fog_session()
    cast_fog(session)
    depart(session)
    before, rng = deepcopy(session.state), session._work.rng.getstate()

    def corrupt(owner, game):
        source = source_unit(game, 'sorcerer')
        if corruption == 'borrowed_caster':
            game.units[source.id] = source.model_copy(deep=True)
        elif corruption == 'resource_copy':
            owner.party[source.id] = source.model_copy(deep=True)
        else:
            area = source.area_effects[0]
            area.measured_source_origin = area.measured_source_origin.model_copy(update={'source_sha256': '0' * 64})
        fog_ray_tests(game)
        raise AssertionError('Corrupt read unexpectedly obtained foreign Fog')

    expected_error = ('^measured_quiet_unit_owner_changed$'
        if corruption == 'resource_copy' else 'native_elapsed_')
    with pytest.raises(ValueError, match=expected_error):
        departed_read(session, monkeypatch, corrupt)
    assert session.state == before and session._work.rng.getstate() == rng


def test_equal_detached_game_cannot_select_actual_timer_scope(monkeypatch):
    session = fog_session()
    cast_fog(session)
    depart(session)

    def read(owner, game):
        # Same actual context/roster references do not make a copied Game the
        # registered native timer Game. No factory or body is synthesized.
        clone = copy(game)
        assert clone.botanical_context is game.botanical_context
        assert clone.units is game.units
        with pytest.raises(ValueError, match='foreign_fog_actual_registered_game_required'):
            fog_ray_tests(clone)
        return True

    assert departed_read(session, monkeypatch, read) == [True]


def test_local_paid_fog_preserves_original_kernel_queries():
    session = fog_session()
    cast_fog(session)

    def inspect(work):
        from adventure.botanical_spell_volumes import fog_ray_test
        from game_botanical_scene_elapsed import current_native_elapsed
        from game_botanical_support_actions import support_action_scope
        game = current_quiet_geometry_owner(work, session.program).game
        owner = current_native_elapsed(work.state, work.rng)
        source = game.units['sorcerer']
        area, = source.area_effects

        def compare():
            with support_action_scope(game):
                original = fog_ray_test(game.botanical_context, source, area, tuple(game.units.values()))
                joined, = fog_ray_tests(game)
                samples = [((5., 42.5, 5.), (55., 42.5, 5.)),
                           ((5., 42.5, 25.), (55., 42.5, 25.)),
                           ((5., 42.5, 30.), (55., 42.5, 30.))]
                assert [joined(a, b) for a, b in samples] == [original(a, b) for a, b in samples]

        readonly(owner, game, compare)

    session._transaction(session.state.revision, inspect)
