"""Real Source-owned battle sight parity with one synchronous Fog observation.

Vision/Light and Fog Cloud p133, rules/SRD_CC_v5.2.pdf; see NOTICE.
Initial L5/Source fixtures are diagnostics, not earned-player acceptance.
"""
from contextlib import nullcontext
from copy import deepcopy
from dataclasses import replace
import random

import pytest

import game_botanical_foreign_fog as fog
import game_botanical_support_actions as bodies
from game_botanical_scene_elapsed import native_elapsed_transaction, bind_native_combat_resources
from game_botanical_scene_runtime import bind_scene_runtime
from test_bm29_native_scene_elapsed import source_session, start_combat, actual_cast


@pytest.fixture(scope='module')
def battle():
    session = source_session(combat_routes=True, ceiling_feet=20)
    start_combat(session)
    assert session._work.game.deployment_pending
    return session


@pytest.fixture(scope='module')
def local_battle():
    from adventure.district import DistrictSession
    from test_candidate import catalog
    from test_candidate_v8 import validate

    seeded = source_session(two_rooms=True, combat_routes=True, ceiling_feet=20)
    raw = seeded.ir.model_dump(mode='json')
    # Author a local arena alongside a genuine measured room in the Program.
    # No measured owner, source or receipt is stripped from a live battle.
    raw['measured_scenes'] = [row for row in raw['measured_scenes'] if row['location'] == 'room']
    session = DistrictSession(validate(raw), list(seeded.state.party.records.values()),
        catalog=catalog(), rng=random.Random(27))
    session.execute('accept', expected_revision=session.state.revision)
    start_combat(session, encounter='encounter.hub')
    assert session.program.measured_scenes and session.state.mode == 'combat'
    assert getattr(session._work.game, '_botanical_scene_owner', None) is None
    return session


def read_battle(session, check):
    baseline, rng = session.state, session.rng_state()
    work = deepcopy(session._work)
    game = work.game
    with native_elapsed_transaction(session, work):
        if getattr(game, '_authored_object_owner', None) is not None:
            game._authored_object_owner = replace(game._authored_object_owner,
                program=session.program, state=work.state)
        game.bind_monster_web_state(session.program, work.state)
        if getattr(game, '_botanical_scene_owner', None) is not None:
            bind_scene_runtime(game, session.program, work)
        bind_native_combat_resources(session.program, work, game)
        game._refresh_area_projection()
        before = deepcopy((work.state, game.units))
        roster = tuple(game.units.items())
        check(game, work)
        assert (work.state, game.units) == before
        assert all(game.units.get(key) is unit for key, unit in roster)
        assert work.rng.getstate() == rng
        assert fog._VISIBILITY.get() is None and bodies._OBSERVATION.get() is None
    assert session.state == baseline and session.rng_state() == rng


def test_local_battle_preserves_fog_visibility_with_bounded_full_source_proofs(
        local_battle, monkeypatch):
    from adventure.botanical_sight import floor_point
    import game_botanical_scene_elapsed as elapsed
    from models import AreaEffect, Vec2

    calls, original = [], elapsed._program_pin

    def pin(program):
        calls.append(program)
        return original(program)

    monkeypatch.setattr(elapsed, '_program_pin', pin)

    def check(game, work):
        assert elapsed._ACTIVE.get().combat.source_sha256 is None
        caster = game.units['sorcerer']
        saved = caster.area_effects, caster.concentrating_ability, caster.concentration_rounds_left
        origin = Vec2(x=7, y=10)
        # Diagnostic local spell state holds the released AreaEffect shape.
        caster.area_effects = [AreaEffect(id='diagnostic-fog', ability_id='fog_cloud',
            source_id=caster.id, origin=origin, tiles=[origin], slot_level=1)]
        caster.concentrating_ability, caster.concentration_rounds_left = 'fog_cloud', 10
        try:
            calls.clear()
            with monkeypatch.context() as old:
                old.setattr(fog, 'visibility_fog_observation', lambda *args: nullcontext())
                expected = game._visibility()
            fresh_checks = len(calls)
            calls.clear()
            assert game._visibility() == expected
            assert 0 < len(calls) <= 4 < fresh_checks
            assert all(program is local_battle.program for program in calls)
            roster = tuple(game.units.values())
            context = game.botanical_context
            with fog.visibility_fog_observation(game, roster):
                queries = fog.context_fog_ray_tests(context, roster, observer=caster)
                assert bodies._OBSERVATION.get() is None
                assert len(queries) == 1
                assert queries[0](floor_point(context, (7, 9)), floor_point(context, (7, 11)))
                assert fog.context_fog_ray_tests(context, roster, observer=caster) is queries
        finally:
            caster.area_effects, caster.concentrating_ability, caster.concentration_rounds_left = saved
            game._refresh_area_projection()

    read_battle(local_battle, check)


@pytest.mark.parametrize('corruption', ['scene_owner', 'grid', 'round', 'rng', 'frame', 'context'])
def test_local_battle_keeps_custody_checks_without_a_support_body(local_battle, corruption):
    from game_botanical_scene_elapsed import _ACTIVE

    def check(game, work):
        owner = _ACTIVE.get()
        context, roster = game.botanical_context, tuple(game.units.values())
        with fog.visibility_fog_observation(game, roster):
            before = fog.context_fog_ray_tests(context, roster)
            if corruption == 'scene_owner':
                game._botanical_scene_owner = object()
                restore = lambda: delattr(game, '_botanical_scene_owner')
            elif corruption == 'grid':
                saved = game.grid
                game.grid = replace(saved)
                restore = lambda: setattr(game, 'grid', saved)
            elif corruption == 'round':
                saved = game.round_number
                game.round_number += 1
                restore = lambda: setattr(game, 'round_number', saved)
            elif corruption == 'rng':
                saved = work.rng.getstate()
                work.rng.random()
                restore = lambda: work.rng.setstate(saved)
            elif corruption == 'frame':
                saved = owner.combat
                owner.combat = replace(saved)
                restore = lambda: setattr(owner, 'combat', saved)
            else:
                saved = game.botanical_context
                game.botanical_context = deepcopy(saved)
                restore = lambda: setattr(game, 'botanical_context', saved)
            try:
                with pytest.raises(ValueError):
                    fog.context_fog_ray_tests(context, roster)
            finally:
                restore()
            assert fog.context_fog_ray_tests(context, roster) is before

    read_battle(local_battle, check)


@pytest.mark.parametrize('policy', ['plain', 'blind', 'dark', 'hidden', 'revealed', 'invisible'])
def test_exact_legacy_floor_and_seen_parity(battle, monkeypatch, policy):
    def check(game, work):
        actor, target = game.units['fighter'], game.units['enemy']
        saved = actor.conditions, actor.unlit_cells, target.conditions, target.revealed_to
        dark = game.arena_dark
        if policy == 'blind':
            actor.conditions = [*actor.conditions, 'blinded']
        elif policy == 'dark':
            game.arena_dark = True
        elif policy in ('hidden', 'revealed', 'invisible'):
            target.conditions = [*target.conditions, 'invisible' if policy == 'invisible' else 'hidden']
            target.revealed_to = ['cleric'] if policy == 'revealed' else []
        try:
            # The original loop and all scalar readers remain unchanged. Disable
            # only the new request-local scope for an independent fresh baseline.
            with monkeypatch.context() as old:
                old.setattr(fog, 'visibility_fog_observation', lambda *args: nullcontext())
                expected = game._visibility()
                if policy == 'dark':
                    assert actor.unlit_cells
            actual = game._visibility()
            assert actual == expected
        finally:
            actor.conditions, actor.unlit_cells, target.conditions, target.revealed_to = saved
            game.arena_dark = dark
            game._refresh_area_projection()
    read_battle(battle, check)


def test_one_fog_query_per_visibility_and_fresh_next_call(battle, monkeypatch):
    calls, original = [], fog.fog_ray_tests
    def counted(*args, **kwargs):
        calls.append(args[0])
        return original(*args, **kwargs)
    monkeypatch.setattr(fog, 'fog_ray_tests', counted)
    def check(game, work):
        calls.clear()
        first = game._visibility()
        assert calls == [game]
        assert game._visibility() == first and calls == [game, game]
    read_battle(battle, check)


@pytest.mark.parametrize('corruption', ['copied_roster', 'copied_context', 'copied_target',
                                      'rng', 'clock', 'source', 'native_frame'])
def test_cached_query_keeps_participant_source_rng_and_custody_refusals(battle, corruption):
    def check(game, work):
        from game_botanical_scene_elapsed import _ACTIVE
        owner = _ACTIVE.get()
        observer, target = game.units['fighter'], game.units['enemy']
        context, roster = game.botanical_context, tuple(game.units.values())
        with fog.visibility_fog_observation(game, roster):
            first = fog.context_fog_ray_tests(context, roster, observer=observer, target=target)
            if corruption in ('copied_roster', 'copied_context', 'copied_target'):
                supplied = tuple(unit.model_copy(deep=True) for unit in roster) if corruption == 'copied_roster' else roster
                actual_context = context.model_copy(deep=True) if corruption == 'copied_context' else context
                actual_target = target.model_copy(deep=True) if corruption == 'copied_target' else target
                with pytest.raises(ValueError):
                    fog.context_fog_ray_tests(actual_context, supplied, observer=observer, target=actual_target)
            else:
                if corruption == 'rng':
                    saved = work.rng.getstate()
                    work.rng.random()
                    restore = lambda: work.rng.setstate(saved)
                elif corruption == 'clock':
                    saved = owner.clock
                    owner.clock += 1
                    restore = lambda: setattr(owner, 'clock', saved)
                elif corruption == 'source':
                    point = context.geometry.surfaces[0]
                    saved = point.height_feet
                    object.__setattr__(point, 'height_feet', saved + 5)
                    restore = lambda: object.__setattr__(point, 'height_feet', saved)
                else:
                    saved = owner.combat
                    owner.combat = replace(saved)
                    restore = lambda: setattr(owner, 'combat', saved)
                try:
                    with pytest.raises(ValueError):
                        fog.context_fog_ray_tests(context, roster, observer=observer, target=target)
                finally:
                    restore()
            assert fog.context_fog_ray_tests(context, roster, observer=observer, target=target) is first
    read_battle(battle, check)


def test_unknown_callback_storage_preserves_original_fresh_reader(battle, monkeypatch):
    calls, original = [], fog.fog_ray_tests
    def counted(*args, **kwargs):
        calls.append(args[0])
        return original(*args, **kwargs)
    monkeypatch.setattr(fog, 'fog_ray_tests', counted)
    def check(game, work):
        actor = game.units['fighter']
        actor.offhand_profile['diagnostic_callback'] = lambda: None
        try:
            calls.clear()
            game._visibility()
            assert len(calls) > 1
        finally:
            actor.offhand_profile.pop('diagnostic_callback')
    read_battle(battle, check)


def test_bounded_storage_allowance_keeps_fallback_and_full_nested_checks():
    # Composed campaigns exceed the ordinary body-query graph allowance. The
    # larger visibility allowance remains finite and checks every child.
    graph = [[index] for index in range(20_001)]
    assert bodies._capture_storage_guards((graph,)) is None
    guards = bodies._capture_storage_guards((graph,), node_limit=100_000)
    assert guards is not None and all(guard.unchanged() for guard in guards)
    graph[-1][0] += 1
    assert not all(guard.unchanged() for guard in guards)
    graph.append(lambda: None)
    assert bodies._capture_storage_guards((graph,), node_limit=100_000) is None
    assert bodies._capture_storage_guards((graph,), node_limit=100_001) is None


def test_observation_retires_its_reader_at_return(battle):
    def check(game, work):
        roster = tuple(game.units.values())
        with fog.visibility_fog_observation(game, roster):
            captured = fog._VISIBILITY.get()
            captured.read(game.botanical_context, roster)
        with pytest.raises(ValueError, match='retired_visibility_observation'):
            captured.read(game.botanical_context, roster)
    read_battle(battle, check)


def test_actual_local_paid_fog_matches_fresh_scalar_visibility(monkeypatch):
    session = source_session(combat_routes=True, area_spell='fog_cloud', ceiling_feet=20)
    actual_cast(session, 'fog_cloud', aim=(5, 8))
    start_combat(session)
    def check(game, work):
        assert game.units['sorcerer'].concentrating_ability == 'fog_cloud'
        with monkeypatch.context() as old:
            old.setattr(fog, 'visibility_fog_observation', lambda *args: nullcontext())
            expected = game._visibility()
        assert game._visibility() == expected
    read_battle(session, check)


def test_actual_retained_foreign_fog_keeps_detached_original_policy(monkeypatch):
    from test_bm29_foreign_fog_readers import fog_session, cast_fog, depart, departed_read
    from adventure.botanical_sight import measured_can_see
    session = fog_session()
    identity = cast_fog(session)
    depart(session)
    def check(owner, game):
        observer, target = game.units['enemy'], game.units['enemy.second']
        roster = tuple(game.units.values())
        expected = measured_can_see(game.botanical_context, observer, target, roster)
        with fog.visibility_fog_observation(game, roster):
            assert measured_can_see(game.botanical_context, observer, target, roster) == expected
        assert owner.party['sorcerer'].area_effects[0].id == identity
        assert 'sorcerer' not in game.units
        return expected
    assert departed_read(session, monkeypatch, check) == [False]
