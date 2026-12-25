"""Diagnostic Source/build fixture; actual consumers, never earned acceptance."""
from copy import deepcopy

from adventure.campaign_store import CampaignStore
from adventure.district_presentation import Presentation
from adventure.level_choices import apply_level_choices
from game_botanical_quiet import current_quiet_geometry_owner
from models import SelectAction
from srd.spell_access import apply_choices, pending_view, recommended
from test_bm29_native_scene_elapsed import source_session, actual_cast
from test_bm28_real_combat_fireball import _caster_turn, _request


def ready_session(directory, *, foreign_fog=False):
    session = source_session(two_rooms=True, combat_routes=True,
                             store=CampaignStore(directory))
    def select(work):
        caster = current_quiet_geometry_owner(work, session.program).game.units['sorcerer']
        lower = set(caster.spell_selection.prepared)
        while (view := pending_view(caster)) is not None:
            extra = {2: ['fog_cloud'], 3: ['web'], 5: ['fireball']}.get(view.level, [])
            previous = caster.spell_selection.model_copy(update={
                'prepared': [*caster.spell_selection.prepared, *extra]})
            apply_choices(caster, recommended('sorcerer', view.level, previous=previous), view.revision)
        apply_level_choices(caster, caster.class_level, {'metamagic': ['transmuted', 'careful']})
        record = work.state.party.records[caster.id]
        record.spell_selection = deepcopy(caster.spell_selection)
        record.spell_selection_level = caster.spell_selection_level
        record.granted_abilities = list(caster.granted_abilities)
        record.metamagic_choices = list(caster.metamagic_choices)
        assert lower <= set(caster.spell_selection.prepared)
        assert {'fireball', 'fog_cloud', 'web'} <= set(caster.spell_selection.prepared)
    session._transaction(session.state.revision, select)
    encounter = 'encounter.probe'
    if foreign_fog:
        # Existing actual paid quiet diagnostic setup, not a shipping quiet API.
        actual_cast(session, 'fog_cloud', aim=(5, 8))
        session.travel('door', expected_revision=session.state.revision)
        assert session.state.location == 'hub'
        encounter = 'encounter.hub'
    session.execute('start.' + encounter, expected_revision=session.state.revision, confirmed=True)
    _caster_turn(session)
    _request(session, SelectAction(unit_id='sorcerer'))
    presentation = Presentation(package_id=session.ir.id,
        assets=[dict(request='map', url='/assets/test/quiet-scene.png')],
        maps=[dict(id='site', site='site', title_text_id='label', background='map',
            nodes=[dict(location='hub', x=20.0, y=20.0),
                   dict(location='room', x=70.0, y=70.0)], edges=[dict(route='door')])])
    return session, presentation


def read_snapshot(session):
    work = session._work
    game = work.game
    return (deepcopy((work.state, game.units, game.consumable_stock.characters)),
            work.rng.getstate(), work, game, tuple(game.units.items()))


def assert_readonly(session, before):
    work, game = session._work, session._work.game
    assert work is before[2] and game is before[3]
    assert (work.state, game.units, game.consumable_stock.characters) == before[0]
    assert work.rng.getstate() == before[1]
    assert all(game.units[key] is unit for key, unit in before[4])
