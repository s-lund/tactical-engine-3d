"""UNEXECUTED current floor batch checks, not earned/visual acceptance.

Vision and Light/Fog Cloud, rules/SRD_CC_v5.2.pdf; NOTICE. Real synthetic
Source/factory birth and paid light/spell actions; no fake body or sight result.
"""
from copy import copy, deepcopy
import pytest

from game_botanical_quiet import current_quiet_geometry_owner
from game_botanical_support_actions import (
    actual_visible_floor_cells, _actual_frame, _forecast_floor_visible,
)
from test_bm29_quiet_movement import make_session
from test_bm29_foreign_fog_readers import fog_session, cast_fog
from test_bm29_native_scene_elapsed import actual_cast
from srd.carried_light import PACK_LIGHTS


SAMPLES = ((6, 12), (5, 10), (3, 1), (5, 1), (3, 2), (3, 3), (11, 7), (1, 0), (12, 2), (5, 8))


def observe_current(session, monkeypatch=None):
    results = []
    def read(work):
        owner = current_quiet_geometry_owner(work, session.program)
        assert owner is not None and owner.work is work and owner.program is session.program
        game = owner.game
        assert game is work.game and game.rng is work.rng
        # Same actual light/area refresh that _seen retains, before read capture.
        game._refresh_area_projection()
        before, rng = deepcopy((work.state, game.units)), work.rng.getstate()
        units, roster = game.units, tuple(game.units.items())
        party, records = work.state.party.units, work.state.party.records
        calls = []
        if monkeypatch is None:
            cells = actual_visible_floor_cells(game)
        else:
            import game_botanical_foreign_fog as reader
            original = reader.fog_ray_tests
            def count(actual):
                assert actual is game
                calls.append(actual)
                return original(actual)
            with monkeypatch.context() as scope:
                scope.setattr(reader, 'fog_ray_tests', count)
                cells = actual_visible_floor_cells(game)
                assert actual_visible_floor_cells(game) == cells
            assert calls == [game, game]  # one genuine query per fresh observation
        _, bodies = _actual_frame(game)
        heroes = [unit for unit in game.units.values() if unit.controller == 'player'
                  and unit.hp > 0 and not unit.dead
                  and not set(unit.conditions) & {'blinded', 'unconscious'}]
        declared = {(x, y) for x, y, _ in game.grid.heights}
        for cell in SAMPLES:
            if cell in declared:
                assert (cell in cells) == any(_forecast_floor_visible(game, hero, cell, bodies)
                                              for hero in heroes)
        assert cells <= declared
        with pytest.raises(ValueError, match='scene_runtime_actual_current_owner_required'):
            actual_visible_floor_cells(copy(game))
        assert (work.state, game.units) == before and work.rng.getstate() == rng
        assert owner.work is work and owner.game is game and work.game is game
        assert work.state.party.units is party and work.state.party.records is records
        assert game.units is units and all(units[key] is unit for key, unit in roster)
        results.append(cells)
    session._transaction(session.state.revision, read)
    assert len(results) == 1
    return results[0]


@pytest.mark.parametrize('gallery,lighting', [(False, 'bright'), (True, 'bright'), (True, 'dark')])
def test_actual_current_floor_batch_matches_independent_current_samples_without_resource_change(gallery, lighting):
    session = make_session(gallery=gallery, lighting=lighting)
    observe_current(session)


def test_paid_current_gallery_fog_is_observed_once_per_batch_without_fake_authority(monkeypatch):
    session = fog_session(gallery=True)
    cast_fog(session)
    cells = observe_current(session, monkeypatch)
    assert (5, 8) not in cells


def test_real_dark_fog_replacement_and_carried_torch_recompute_each_current_batch():
    session = fog_session(gallery=True, dark=True)
    cast_fog(session)
    observe_current(session)
    actual_cast(session, 'fly', target='fighter')
    dark = observe_current(session)
    record = session.state.party.records['fighter']
    pack = next(row.id for row in record.carried if 'torch' in PACK_LIGHTS.get(row.id, {}))
    session.light('unpack', 'fighter', pack, expected_revision=session.state.revision)
    session.equip('fighter', 'main_hand', 'torch', expected_revision=session.state.revision)
    session.light('ignite', 'fighter', 'torch', expected_revision=session.state.revision)
    lit = observe_current(session)
    assert (7, 8) not in dark and (7, 8) in lit
