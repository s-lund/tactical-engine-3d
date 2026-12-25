"""Actual quiet object-support Revivify diagnostics.

Revivify p159, Touch p105, clear path p106, Flying/Falling p182,
rules/SRD_CC_v5.2.pdf; NOTICE. Setup uses a synthetic Source and actual
movement/Fly/fall consumers, not an earned player or quiet-movement journey.
"""
import json
import sqlite3

import pytest

from test_bm28_revivify_quiet_scene import (
    _campaign, _death, _diamonds, _dispatch, _quiet_flight_to, _quiet_fly, _snapshot)


def _top_campaign(tmp_path, monkeypatch, *, top_hero='cleric'):
    from game_botanical_object_support import current_object_support
    from game_botanical_quiet import current_quiet_geometry_owner
    from models import MoveAction, SelectAction, SettleCombatAction, SettleMoveAction, Vec2
    session = _campaign(tmp_path, monkeypatch)

    def actual_approach(work):
        game = current_quiet_geometry_owner(work, session.program).game
        # Diagnostic ground turns establish the approach and its paid cost.
        other = 'fighter' if top_hero == 'cleric' else 'cleric'
        for hero, cell in ((other, (4, 10)), (top_hero, (4, 11))):
            actor = game.units[hero]
            game.deployment_pending = game.show_deployment_zone = False
            game._start_individual_turn(actor)
            game.apply(SelectAction(unit_id=actor.id))
            game.apply(MoveAction(unit_id=hero, target=Vec2(x=cell[0], y=cell[1])))
            while game._pending is not None:
                game.apply(SettleMoveAction() if game._pending.kind == 'move'
                           else SettleCombatAction())
            assert (actor.position.x, actor.position.y) == cell
        caster, actor = game.units['sorcerer'], game.units[top_hero]
        game._start_individual_turn(caster)
        game.apply(SelectAction(unit_id=caster.id))
        # The entrance caster starts fifteen feet from the recipient.
        approach = game._reachable[(4, 12)]
        assert approach.cost == 3
        budget, spent = caster.movement_remaining, game._measured_ledger(caster).spent
        game.apply(MoveAction(unit_id=caster.id, target=Vec2(x=4, y=12)))
        while game._pending is not None:
            game.apply(SettleMoveAction() if game._pending.kind == 'move'
                       else SettleCombatAction())
        assert (caster.position.x, caster.position.y) == (4, 12)
        assert (game._measured_ledger(caster).spent == spent + approach.cost
                and caster.movement_remaining == budget - approach.cost)
        from srd.abilities import ABILITIES
        assert any(recipient is actor for recipient in game._fly_targets(caster, ABILITIES['fly']))

    session._transaction(session.state.revision, actual_approach)
    slots = session.state.party.units['sorcerer'].spell_slots_3
    _quiet_fly(session, top_hero)
    caster = session.state.party.units['sorcerer']
    assert caster.spell_slots_3 == slots - 1
    _quiet_flight_to(session, top_hero, 5, 10, 10)

    def actual_fall(work):
        game = current_quiet_geometry_owner(work, session.program).game
        caster, actor = game.units['sorcerer'], game.units[top_hero]
        assert (actor.position.x, actor.position.y, actor.flight_altitude_feet) == (5, 10, 10)
        hp, rng = actor.hp, work.rng.getstate()
        # Actual source loss triggers the fall that installs the support reference.
        game._end_concentration(caster.id)
        assert current_object_support(game, actor).top_feet == 5
        assert actor.hp == hp and work.rng.getstate() == rng

    session._transaction(session.state.revision, actual_fall)
    row = next(row for row in session.state.scene_positions['room'].heroes
               if row.hero_id == top_hero)
    assert row.absolute_feet == row.support_feet == 5
    assert row.object_support.object_id == 'object.cabinet'
    _death(session, target='fighter')
    return session


@pytest.mark.parametrize('top_hero', ['cleric', 'fighter'])
def test_actual_quiet_top_offer_uses_physical_bodies_and_accept_pays_once(tmp_path, monkeypatch, top_hero):
    session = _top_campaign(tmp_path, monkeypatch, top_hero=top_hero)
    before = _snapshot(session)
    _dispatch(session, target='fighter')
    work, pending = session._work, session._work.revival_game
    assert work.game is None and pending.botanical_context is None
    assert pending.units['cleric'] is not work.state.party.units['cleric']
    assert pending.units['fighter'] is work.state.party.units['fighter']
    assert session.state.party == type(session.state).model_validate_json(json.dumps(before[0])).party
    assert session.rng_state() == before[1]
    assert session.state.elapsed_rounds == before[0]['elapsed_rounds']
    attempt = pending._decision_data['attempt']
    _dispatch(session, 'accept', attempt.attempt_id, target='fighter')
    assert session.state.party.units['fighter'].hp == 1
    assert session.state.party.units['cleric'].spell_slots_3 == before[0]['party']['units']['cleric']['spell_slots_3'] - 1
    assert _diamonds(session) == 1 and session.rng_state() == before[1]
    assert session.state.elapsed_rounds == before[0]['elapsed_rounds'] + 1
    row = next(row for row in session.state.scene_positions['room'].heroes if row.hero_id == top_hero)
    assert row.object_support.top_feet == row.absolute_feet == 5
    after = _snapshot(session)
    with pytest.raises(ValueError):
        _dispatch(session, 'accept', attempt.attempt_id, target='fighter')
    assert _snapshot(session) == after


def test_actual_quiet_top_decline_keeps_slots_diamond_clock_rng_and_source(tmp_path, monkeypatch):
    session = _top_campaign(tmp_path, monkeypatch)
    _dispatch(session, target='fighter')
    before = _snapshot(session)
    attempt = session._work.revival_game._decision_data['attempt']
    _dispatch(session, 'refuse', attempt.attempt_id, target='fighter')
    after = session.state.model_dump(mode='json')
    for field in ('party', 'native_corpse_stamps', 'scene_positions', 'native_scene_receipts', 'elapsed_rounds'):
        assert after[field] == before[0][field]
    assert session.rng_state() == before[1] and session._work.revival_game is None


@pytest.mark.parametrize('fault', ['copied-caster', 'copied-target', 'stale-context', 'changed-source'])
def test_actual_top_touch_rejects_copied_bodies_and_changed_source_without_publication(tmp_path, monkeypatch, fault):
    from game_botanical_quiet import current_quiet_geometry_owner
    from game_c5_revivify_quiet_scene import _scene_touch_reason
    session = _top_campaign(tmp_path, monkeypatch)
    before = _snapshot(session)
    def refused(work):
        game = current_quiet_geometry_owner(work, session.program).game
        caster, target = game.units['cleric'], game.units['fighter']
        context = game.botanical_context
        placement = game._authored_object_owner.placements['object.cabinet']
        if fault == 'copied-caster':
            caster = caster.model_copy(deep=True)
        elif fault == 'copied-target':
            target = target.model_copy(deep=True)
        elif fault == 'stale-context':
            game.botanical_context = game.botanical_context.model_copy(update={'location': 'elsewhere'})
        else:
            # Diagnostic tampering must be refused, never adopted as a new
            # body or an authorizing Source. This transaction is discarded.
            game._authored_object_owner.placements['object.cabinet'] = placement.model_copy(update={'body_feet': 10})
        try:
            with pytest.raises(ValueError):
                _scene_touch_reason(game, caster, target)
        finally:
            game.botanical_context = context
            game._authored_object_owner.placements['object.cabinet'] = placement
        raise ValueError('diagnostic discard')
    with pytest.raises(ValueError, match='diagnostic discard'):
        session._transaction(session.state.revision, refused)
    assert _snapshot(session) == before


@pytest.mark.parametrize('field', ['source_sha256', 'scene_sha256'])
def test_top_pending_source_receipt_corruption_refuses_without_spend(tmp_path, monkeypatch, field):
    session = _top_campaign(tmp_path, monkeypatch)
    _dispatch(session, target='fighter')
    pending = session._work.revival_game
    pending._quiet_revival_frame = pending._quiet_revival_frame.model_copy(update={field: '0' * 64})
    before = _snapshot(session)
    attempt = pending._decision_data['attempt']
    with pytest.raises(ValueError):
        _dispatch(session, 'accept', attempt.attempt_id, target='fighter')
    assert _snapshot(session) == before


def test_top_autosave_resume_and_named_pending_replay_keep_support_and_single_payment(tmp_path, monkeypatch):
    from adventure.campaign_store import CampaignStore
    from campaign_player import PlayerCampaignSession
    from campaign_api import dispatch
    from campaign_manual_saves import ManualStore, SaveRequest, write, load
    session = _top_campaign(tmp_path, monkeypatch, top_hero='fighter')
    _dispatch(session, target='fighter')
    before = _snapshot(session)
    summary = write(session, SaveRequest(name='Diagnostic actual top pending',
        revision=session.state.revision), tmp_path)
    store = ManualStore(tmp_path)
    with sqlite3.connect(store.path) as db:
        original = db.execute('SELECT payload FROM saves WHERE id=?', (summary.id,)).fetchone()[0]
    resumed = PlayerCampaignSession.resume(CampaignStore(tmp_path), session.instance_id,
        session.ir, catalog=session.catalog, bindings=session.bindings)
    assert resumed.state == session.state and resumed.rng_state() == before[1]
    assert resumed._work.revival_game is None and resumed._work.game is None
    replayed = load(summary.id, tmp_path, CampaignStore(tmp_path), dispatch)
    attempt = replayed._work.revival_game._decision_data['attempt']
    _dispatch(replayed, 'accept', attempt.attempt_id, target='fighter')
    assert replayed.state.party.units['fighter'].hp == 1 and _diamonds(replayed) == 1
    assert replayed.state.elapsed_rounds == before[0]['elapsed_rounds'] + 1
    row = next(row for row in replayed.state.scene_positions['room'].heroes if row.hero_id == 'fighter')
    assert row.object_support.top_feet == row.absolute_feet == 5
    with sqlite3.connect(store.path) as db:
        assert db.execute('SELECT payload FROM saves WHERE id=?', (summary.id,)).fetchone()[0] == original
