"""Real District combat requests; diagnostic initial L5, not earned acceptance.

Fireball p131, Web p174 and Transmuted Spell, rules/SRD_CC_v5.2.pdf;
see NOTICE. Source-only definition, 5 November 2026: not executed evidence.
"""
from copy import deepcopy

from adventure.botanical_scene_positions import validate_native_scene_table
from adventure.level_choices import apply_level_choices
from game_botanical_quiet import current_quiet_geometry_owner
from game_botanical_fireball_volume import measured_fireball_volume
from game_botanical_scene_runtime import _owner
from game_c5_fireball import FireballPoint
from game_playback import PendingCombat, PendingMove
from models import (CastAction, ConfirmDeploymentAction, DecideAction,
                    EndTurnAction, InitiativeOrderAction, SelectAction,
                    SettleCombatAction, SettleMoveAction, Vec2)
from srd.spell_access import apply_choices, pending_view, recommended
from srd.abilities import get_ability
from test_bm29_native_scene_elapsed import source_session


def _current(session):
    """Reacquire committed owners; never retain a Game/Unit across requests."""
    work = session._work
    validate_native_scene_table(session.program, work.state)
    game = work.game
    if game is None:
        assert work.state.mode == 'explore', 'Unexpected combat loss'
        return work, None, work.state.party.units['sorcerer']
    assert work.state.mode == 'combat'
    binding = _owner(game, session.program, work.state)
    assert binding.work is work and binding.game is game
    assert game.rng is work.rng
    caster = game.units['sorcerer']
    assert caster.id in work.state.party.units and caster.controller == 'player'
    receipt = work.state.native_scene_receipts[work.state.location]
    assert all(game.units.get(unit.id) is unit
               for unit in (*receipt.units, *receipt.dead_bodies))
    return work, game, caster


def _request(session, action):
    revision = session.state.revision
    session.combat(action, expected_revision=revision)
    assert session.state.revision == revision + 1
    return _current(session)


def _automatic_step(session, *, end_turn):
    _, game, _ = _current(session)
    assert game is not None, 'Combat ended before the requested caster turn'
    if game.deployment_pending:
        action = ConfirmDeploymentAction()
    elif game.initiative_ties:
        # Submit the actual tied group, in its offered order, through the API.
        action = InitiativeOrderAction(unit_ids=list(game.initiative_ties[0]))
    elif game.pending_decision is not None:
        pending = game.pending_decision
        assert any(option.id == 'skip' for option in pending.options), (
            'Unexpected mandatory decision while advancing real combat')
        action = DecideAction(decision_id=pending.id, option_id='skip')
    elif isinstance(game._pending, PendingMove):
        action = SettleMoveAction()
    elif isinstance(game._pending, PendingCombat):
        action = SettleCombatAction()
    else:
        assert end_turn and game._pending is None
        actor = game.units[game.active_unit_id]
        assert actor.controller == 'player'
        action = EndTurnAction()
    return _request(session, action)


def _caster_turn(session, *, after_round=0):
    for _ in range(128):
        _, game, caster = _current(session)
        assert game is not None, 'Combat ended before Fireball could be offered'
        if (not game.deployment_pending and not game.initiative_ties
                and game._pending is None and game.pending_decision is None
                and game.active_unit_id == caster.id and caster.action_available
                and game.round_number > after_round):
            return game.round_number
        _automatic_step(session, end_turn=True)
    raise AssertionError('Real initiative did not reach the bounded caster turn')


def _settle_requests(session):
    for _ in range(128):
        _, game, _ = _current(session)
        if game is None or (game._pending is None and game.pending_decision is None):
            return
        _automatic_step(session, end_turn=False)
    raise AssertionError('Real playback/decisions did not settle')


def _selected_initial_session():
    session = source_session(combat_routes=True)

    def select(work):
        # Only initial diagnostic build choices: actual pending consumers,
        # no resource grant, raw area, tactical turn or Source geometry mutation.
        game = current_quiet_geometry_owner(work, session.program).game
        caster = game.units['sorcerer']
        lower = set(caster.spell_selection.prepared)
        while (view := pending_view(caster)) is not None:
            extra = ['web'] if view.level == 3 else ['fireball'] if view.level == 5 else []
            previous = caster.spell_selection.model_copy(update={
                'prepared': [*caster.spell_selection.prepared, *extra]})
            choice = recommended('sorcerer', view.level, previous=previous)
            apply_choices(caster, choice, view.revision)
        apply_level_choices(caster, caster.class_level,
                            {'metamagic': ['transmuted', 'careful']})
        record = work.state.party.records[caster.id]
        record.spell_selection = deepcopy(caster.spell_selection)
        record.spell_selection_level = caster.spell_selection_level
        record.granted_abilities = list(caster.granted_abilities)
        record.metamagic_choices = list(caster.metamagic_choices)
        assert lower <= set(caster.spell_selection.prepared)
        assert {'web', 'fireball'} <= set(caster.spell_selection.prepared)
    session._transaction(session.state.revision, select)
    return session


def test_real_district_combat_transmuted_cold_fireball_replays_once_with_paid_web():
    session = _selected_initial_session()
    session.execute('start.encounter.probe', expected_revision=session.state.revision,
                    confirmed=True)
    work, game, caster = _current(session)
    assert game is not None and game.deployment_pending
    # These are the real Source factory's initial positions, not movement claims.
    assert (caster.position.x, caster.position.y) == (7, 12)
    assert (game.units['enemy'].position.x, game.units['enemy'].position.y) == (7, 8)
    cabinet = next(row for row in session.program.object_placements
                   if row.object == 'object.cabinet')
    assert (cabinet.position.x, cabinet.position.y, cabinet.body_feet) == (5, 10, 5)

    web_round = _caster_turn(session)
    _request(session, SelectAction(unit_id='sorcerer'))
    _, _, caster = _current(session)
    slots2 = caster.spell_slots_2
    _request(session, CastAction(unit_id=caster.id, ability_id='web',
                                target=Vec2(x=7, y=7), confirm=True))
    _settle_requests(session)
    _, _, caster = _current(session)
    assert caster.spell_slots_2 == slots2 - 1
    web = next(area for area in caster.area_effects if area.ability_id == 'web')
    web_id, web_origin = web.id, deepcopy(web.measured_source_origin)
    assert web.source_id == caster.id and web_origin is not None
    assert web_origin.location == 'room' and not web.burning_tiles

    _caster_turn(session, after_round=web_round)
    _request(session, SelectAction(unit_id='sorcerer'))
    _, game, caster = _current(session)
    assert next(area for area in caster.area_effects if area.id == web_id)
    # The actual caster never moved; the aim is 30 feet north, outside its blast.
    assert (caster.position.x, caster.position.y) == (7, 12)
    slots3, points = caster.spell_slots_3, caster.feature_uses['sorcery_points']
    _request(session, CastAction(unit_id=caster.id, ability_id='metamagic_transmuted'))
    _, _, caster = _current(session)
    assert caster.metamagic_readied == 'transmuted'
    assert caster.feature_uses['sorcery_points'] == points
    _request(session, CastAction(unit_id=caster.id, ability_id='fireball',
                                target=Vec2(x=5, y=6)))
    _, game, caster = _current(session)
    assert game.armed_action_id == 'fireball'
    assert caster.spell_slots_3 == slots3
    assert caster.feature_uses['sorcery_points'] == points
    # Read the genuine measured volume, so the Cold/Web assertion cannot pass
    # merely because an unrelated or shadowed Web was outside the effect.
    rng = game.rng.getstate()
    volume = measured_fireball_volume(game, caster,
        game._effective_ability(caster, get_ability('fireball')),
        FireballPoint(x=5, y=6, height_feet=0))
    assert 'object.cabinet' in volume.object_ids
    assert any(hit.area_id == web_id and hit.source_id == caster.id
               for hit in volume.web_contacts)
    assert caster.id not in {hit.unit_id for hit in volume.creatures}
    assert game.rng.getstate() == rng
    # Confirmation, AwaitCheck offer, Decide and playback are separate requests.
    _request(session, CastAction(unit_id=caster.id, ability_id='fireball',
                                target=Vec2(x=5, y=6), confirm=True))
    _, game, caster = _current(session)
    decision = game.pending_decision
    assert decision is not None and decision.label == 'Transmuted Spell'
    assert decision.unit_id == caster.id and decision.icon == 'metamagic_transmuted'
    assert 'cold' in {option.id for option in decision.options}
    assert 'fire' not in {option.id for option in decision.options}
    assert caster.spell_slots_3 == slots3
    assert caster.feature_uses['sorcery_points'] == points
    _request(session, DecideAction(decision_id=decision.id, option_id='cold'))
    work, _, caster = _current(session)
    assert caster.spell_slots_3 == slots3 - 1
    assert caster.feature_uses['sorcery_points'] == points - 1
    assert work.state.authored_objects['object.cabinet'].burning is not None
    _settle_requests(session)
    work, _, caster = _current(session)  # World party if actual aftermath finished.
    assert caster.spell_slots_2 == slots2 - 1
    assert caster.spell_slots_3 == slots3 - 1
    assert caster.feature_uses['sorcery_points'] == points - 1
    assert not caster.metamagic_readied
    assert work.state.authored_objects['object.cabinet'].burning is not None
    actual_web = next(area for area in caster.area_effects if area.id == web_id)
    assert actual_web.source_id == caster.id
    assert actual_web.measured_source_origin == web_origin
    assert not actual_web.burning_tiles
