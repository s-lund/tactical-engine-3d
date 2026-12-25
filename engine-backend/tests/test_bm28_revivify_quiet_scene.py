"""Actual quiet Game/Program/Work diagnostics.

Revivify p159, Dead p180, Fly p133, rules/SRD_CC_v5.2.pdf; NOTICE.
The package/formation is synthetic diagnostic Source, not an earned journey.
No manually mixed Game class, corpse UUID assignment, or fake owner is used.
"""
from copy import deepcopy
import json
from pathlib import Path
import random
import sqlite3
import subprocess
import sys

import pytest
from pydantic import ValidationError

from game_c5_revivify_quiet_scene import QuietSceneRevivalFrame


@pytest.fixture(autouse=True)
def joined_runtime():
    from adventure.district_state import State
    from game import GameSession
    import game_botanical_quiet as quiet
    if ('native_scene_receipts' not in State.model_fields or
            not callable(getattr(quiet, 'current_quiet_geometry_owner', None))):
        pytest.skip('The reviewed actual State8/native/quiet bridge shared join is required.')
    assert hasattr(GameSession, '_bind_revival_authority')
    assert callable(getattr(quiet.QuietGeometryOwner, 'set_pending_revival', None))


def _package(*, gallery=False):
    from adventure.district_presentation import Presentation
    from adventure.district_state import Bindings
    from test_candidate import action, catalog
    from test_candidate_v8 import cache_package, validate
    from test_bm26b_contract import geometry
    raw = cache_package()
    raw['actions'].append(action('battle.finish',
        [dict(op='resolve_encounter', encounter='encounter.probe', method='combat')],
        where='room', trigger='combat_resolved', encounter='encounter.probe'))
    raw['encounters'][0]['geometry'] = geometry(gallery=gallery)
    raw['encounters'][0]['geometry']['ceiling_feet'] = 20
    if gallery:
        # Author a real raised southern arrival; the shared fixture's
        # northern gallery is a separate surface, outside that arrival.
        for surface in raw['encounters'][0]['geometry']['surfaces']:
            if 6 <= surface['x'] <= 8 and 12 <= surface['y'] <= 14:
                surface['height_feet'] = 10
    raw['measured_scenes'] = [dict(location='room', encounter='encounter.probe',
        initial_deployment=dict(kind='existing_southern_formation',
            origin=dict(x=6, y=12), support_feet=10 if gallery else 0))]
    raw['object_placements'] = [dict(object='object.cabinet', location='room',
        encounter='encounter.probe', position=dict(x=5, y=10), footprint_w=1,
        footprint_h=1, support_feet=0, foot_feet=0, body_feet=5, solid=True,
        cover_degree='half', target_sample_offset_feet=5)]
    ir, cat = validate(raw), catalog()
    presentation = Presentation(package_id=ir.id,
        assets=[dict(request='map', url='/assets/test/quiet-scene.png')],
        maps=[dict(id='site', site='site', title_text_id='label', background='map',
            nodes=[dict(location='hub', x=20.0, y=20.0),
                   dict(location='room', x=70.0, y=70.0)], edges=[dict(route='door')])])
    return ir, cat, Bindings(), presentation


def _party():
    from adventure.district_state import Party
    from adventure.progression import apply_class_level
    from models import CharacterDraft, ItemStack
    from srd.character import finalize_character, unit_from_character
    from srd.spell_access import grant_selection, recommended
    classes = dict(fighter='champion', sorcerer='draconic_sorcery',
                   cleric='life_domain', rogue='thief')
    records, units = {}, {}
    for key, subclass in classes.items():
        record = finalize_character(CharacterDraft(name=key, species_id='human',
            background_id='soldier', class_id=key), character_id=key)
        unit = unit_from_character(record, (0, 0), 'N', unit_id=key)
        unit.subclass = subclass
        apply_class_level(unit, 5)
        record.class_level, record.subclass, record.xp = 5, subclass, 6500
        record.hp, record.hp_max = unit.hp, unit.hp_max
        if key == 'cleric':
            unit.spell_selection = recommended('cleric', 5, divine_order=unit.divine_order)
            grant_selection(unit)
            record.carried.append(ItemStack(id='diamond_300gp', name='Diamond', qty=2))
            # Preserve an unrelated zero stack through the real diamond delta.
            record.carried.append(ItemStack(id='rations', name='Rations', qty=0))
        records[key], units[key] = record, unit
    return Party(records=records, units=units, currency_gp=sum(r.gold_gp for r in records.values()))


def _campaign(tmp_path, monkeypatch, *, gallery=False):
    from adventure.campaign_store import CampaignStore
    from campaign_player import PlayerCampaignSession
    import campaign_manual_saves
    import campaign_packages
    import campaign_player
    ir, cat, bindings, presentation = _package(gallery=gallery)
    # Substitute only diagnostic Source/presentation providers, not consumers.
    monkeypatch.setattr(campaign_manual_saves, 'package', lambda: (ir, cat, bindings, presentation))
    monkeypatch.setattr(campaign_packages, 'readable_districts', lambda: [])
    monkeypatch.setattr(campaign_player, 'presentation_for', lambda session: presentation)
    session = PlayerCampaignSession.create(CampaignStore(tmp_path), ir, _party(),
        catalog=cat, bindings=bindings, rng=random.Random(27))
    from adventure.botanical_scene_positions import first_scene_receipt, first_native_scene_receipt
    def initial_source(work):
        state = work.state
        state.location = 'room'
        state.known_locations.add('room')
        assert 'room' not in state.visited_locations
        spatial = first_scene_receipt(session.program, state)
        native = first_native_scene_receipt(session.program, state)
        state.scene_positions['room'] = spatial
        state.native_scene_receipts['room'] = native
        state.visited_locations.add('room')
    session._transaction(session.state.revision, initial_source)
    return session


def _death(session, *, target='sorcerer', max_zero=False):
    from game_botanical_quiet import current_quiet_geometry_owner
    from srd.dice import Dice
    def die(work):
        game = current_quiet_geometry_owner(work, session.program).game
        unit = game.units[target]
        if max_zero:
            game._native_reduce_hp_max(unit, unit.hp_max)
        else:
            game._hurt(unit, unit.hp + unit.hp_max, Dice(work.rng), damage_type='force')
        record = work.state.party.records[target]
        record.hp, record.hp_max = unit.hp, unit.hp_max
        assert game._body_witness(unit) is not None
    session._transaction(session.state.revision, die)


def _request(session, operation='offer', attempt_id=None, *, target='sorcerer'):
    from campaign_api_models import IntentRequest
    return IntentRequest.model_validate(dict(revision=session.state.revision,
        intent=dict(type='revivify', hero='cleric', target=target,
                    operation=operation, attempt_id=attempt_id)))


def _dispatch(session, operation='offer', attempt_id=None, *, target='sorcerer'):
    from campaign_api import dispatch
    from campaign_manual_saves import record_event
    record_event(session, _request(session, operation, attempt_id, target=target), dispatch)


def _snapshot(session):
    from campaign_manual_saves import digest
    return (session.state.model_dump(mode='json'), session.rng_state(),
            session.saved_record().model_dump_json(), digest(session))


def _diamonds(session):
    return sum(row.qty for row in session.state.party.records['cleric'].carried
               if row.id == 'diamond_300gp')


def _quiet_fly(session, hero):
    from models import CastAction
    from test_bm29_quiet_fly_consumer import (
        begin as cast_begin, step as cast_step, finish as cast_finish)

    cast_begin(session)
    cast_step(session, CastAction(unit_id='sorcerer', ability_id='fly', slot_level=3,
                                  target_ids=[hero], confirm=True))
    cast_finish(session)


def _quiet_flight_to(session, hero, x, y, height):
    from game_botanical_quiet_movement import QuietFlightTarget, QuietMoveBegin
    from test_bm29_quiet_movement import drain

    pending = session.begin_quiet_movement(QuietMoveBegin(type='quiet_move_begin',
        hero=hero, target=QuietFlightTarget(x=x, y=y, height_feet=height)),
        expected_revision=session.state.revision)
    drain(session, pending)


def _air_caster(session, height):
    """Reach the diagnostic airborne pose through quiet cast and movement."""
    _quiet_fly(session, 'cleric')
    _quiet_flight_to(session, 'cleric', 7, 13, height)
    cleric = session.state.party.units['cleric']
    assert cleric.movement_mode == 'flight' and cleric.flight_altitude_feet == height


def _fresh_process(session, tmp_path, *, named_id=None):
    code = '''import json,sys
from pathlib import Path
from adventure.campaign_store import CampaignStore
from adventure.campaign_state import RandomState
from campaign_player import PlayerCampaignSession
import campaign_player,campaign_packages,campaign_manual_saves
from campaign_api import dispatch
from test_bm28_revivify_quiet_scene import _package,_dispatch
ir,cat,bindings,presentation=_package()
campaign_player.presentation_for=lambda session:presentation
campaign_packages.readable_districts=lambda:[]
campaign_manual_saves.package=lambda:(ir,cat,bindings,presentation)
root=Path(sys.argv[1])
if sys.argv[2]=='autosave':
    session=PlayerCampaignSession.resume(CampaignStore(root),sys.argv[3],ir,catalog=cat,bindings=bindings)
    data=dict(state=session.state.model_dump(mode='json'),rng=RandomState.capture(session.rng_state()).model_dump(mode='json'),record=session.saved_record().model_dump_json(),pending=session._work.revival_game is not None)
else:
    session=campaign_manual_saves.load(sys.argv[3],root,CampaignStore(root),dispatch)
    attempt=session._work.revival_game._decision_data['attempt']
    data=dict(attempt=attempt.model_dump(),frame=session._work.revival_game._quiet_revival_frame.model_dump(),before=session.state.model_dump(mode='json'))
    _dispatch(session,'accept',attempt.attempt_id)
    data['after']=session.state.model_dump(mode='json')
    data['pending']=session._work.revival_game is not None
print(json.dumps(data,sort_keys=True))
'''
    script = tmp_path / ('fresh-named.py' if named_id else 'fresh-autosave.py')
    script.write_text(code, encoding='utf-8', newline='\n')
    result = subprocess.run([sys.executable, str(script), str(tmp_path),
        'named' if named_id else 'autosave', named_id or session.instance_id],
        cwd=Path(__file__).resolve().parents[1], capture_output=True, text=True,
        env={**__import__('os').environ,
             'PYTHONPATH': str(Path(__file__).resolve().parent) + __import__('os').pathsep +
                           str(Path(__file__).resolve().parents[1])})
    assert result.returncode == 0, result.stdout + result.stderr
    return json.loads(result.stdout.splitlines()[-1])


@pytest.mark.parametrize('gallery', [False, True])
def test_real_offer_separates_exact_spatial_heroes_and_pending_caster_copy_without_spend(tmp_path, monkeypatch, gallery):
    session = _campaign(tmp_path, monkeypatch, gallery=gallery)
    assert {row.absolute_feet for row in session.state.scene_positions['room'].heroes} == {10 if gallery else 0}
    _death(session)
    state, rng, count = session.state, session.rng_state(), _diamonds(session)
    stamp = state.native_corpse_stamps['sorcerer']
    _dispatch(session)
    work, pending = session._work, session._work.revival_game
    assert work.game is None and pending.botanical_context is None
    assert pending.units['cleric'] is not work.state.party.units['cleric']
    assert all(pending.units[key] is unit for key, unit in work.state.party.units.items() if key != 'cleric')
    assert all(pending.consumable_stock.characters[key] is record for key, record in work.state.party.records.items())
    assert type(pending._quiet_revival_frame) is QuietSceneRevivalFrame
    assert not hasattr(pending, '_quiet_revival_birth')
    assert work.state.native_corpse_stamps['sorcerer'] == stamp
    assert session.state.elapsed_rounds == state.elapsed_rounds and session.rng_state() == rng
    assert _diamonds(session) == count
    assert session.state.party.units['cleric'].spell_slots_3 == state.party.units['cleric'].spell_slots_3
    assert session.state.scene_positions == state.scene_positions


def test_actual_post_standing_and_rest_window_seal_pins_every_normalized_caster_field(tmp_path, monkeypatch):
    session = _campaign(tmp_path, monkeypatch)
    _death(session)
    unit = session._work.state.party.units['cleric']
    unit.conditions.append('prone')
    unit.timed_conditions['prone'] = 1
    unit.spell_rest_pending = unit.hunter_rest_pending = unit.mastery_rest_pending = True
    before = unit.spell_choice_revision
    _dispatch(session)
    unit = session._work.state.party.units['cleric']
    pending = session._work.revival_game.units['cleric']
    expected = unit.model_copy(deep=True)
    expected.action_available = True
    expected.extra_action = expected.leveled_spell_this_turn = False
    assert pending == expected and 'prone' not in pending.conditions
    assert unit.spell_choice_revision == before + 2
    assert not unit.spell_rest_pending and not unit.hunter_rest_pending and not unit.mastery_rest_pending


def test_actual_decline_preserves_body_uuid_deadline_hp_slot_material_fuel_rng_and_clock(tmp_path, monkeypatch):
    session = _campaign(tmp_path, monkeypatch)
    _death(session)
    _dispatch(session)
    before, rng = session.state, session.rng_state()
    attempt = session._work.revival_game._decision_data['attempt']
    _dispatch(session, 'refuse', attempt.attempt_id)
    after = session.state
    assert session._work.revival_game is None
    assert after.party == before.party and after.native_corpse_stamps == before.native_corpse_stamps
    assert after.elapsed_rounds == before.elapsed_rounds and session.rng_state() == rng
    assert after.scene_positions == before.scene_positions


def test_genuine_work_deepcopy_then_accept_spends_exactly_once_and_one_real_elapsed_round(tmp_path, monkeypatch):
    session = _campaign(tmp_path, monkeypatch)
    _death(session)
    _dispatch(session)
    current = session._work
    copied = deepcopy(current)
    assert copied.revival_game.rng is copied.rng
    assert copied.revival_game.units['sorcerer'] is copied.state.party.units['sorcerer']
    assert copied.revival_game.consumable_stock.characters['cleric'] is copied.state.party.records['cleric']
    before = session.state
    attempt = current.revival_game._decision_data['attempt']
    _dispatch(session, 'accept', attempt.attempt_id)
    after = session.state
    assert session._work is not current and session._work.revival_game is None
    assert after.party.units['sorcerer'].hp == 1 and not after.party.units['sorcerer'].dead
    assert after.party.units['cleric'].spell_slots_3 == before.party.units['cleric'].spell_slots_3 - 1
    assert _diamonds(session) == 1 and after.elapsed_rounds == before.elapsed_rounds + 1
    assert any(row.id == 'rations' and row.qty == 0 for row in after.party.records['cleric'].carried)
    once = _snapshot(session)
    with pytest.raises(ValueError):
        _dispatch(session, 'accept', attempt.attempt_id)
    assert _snapshot(session) == once


@pytest.mark.parametrize('corruption', ['copy', 'stock', 'target', 'stamp', 'clock', 'source', 'frame-extra', 'attempt'])
def test_actual_corrupt_pending_owner_or_stale_source_refuses_without_published_mutation(tmp_path, monkeypatch, corruption):
    session = _campaign(tmp_path, monkeypatch)
    _death(session)
    _dispatch(session)
    work, game = session._work, session._work.revival_game
    attempt = game._decision_data['attempt']
    if corruption == 'copy':
        game.units['cleric'].spell_slots_3 -= 1
    elif corruption == 'stock':
        game.consumable_stock.characters['cleric'] = work.state.party.records['cleric'].model_copy(deep=True)
    elif corruption == 'target':
        game.units['sorcerer'] = work.state.party.units['sorcerer'].model_copy(deep=True)
    elif corruption == 'stamp':
        game._native_corpse_stamps = dict(work.state.native_corpse_stamps)
    elif corruption == 'clock':
        work.state.elapsed_rounds += 1
    elif corruption == 'source':
        game._quiet_revival_frame = game._quiet_revival_frame.model_copy(update={'source_sha256': '0' * 64})
    elif corruption == 'frame-extra':
        game._quiet_revival_frame.__dict__['invented_owner'] = True
    else:
        attempt = attempt.model_copy(update={'attempt_id': 'stale-attempt'})
    before, current = _snapshot(session), session._work
    with pytest.raises(ValueError):
        _dispatch(session, 'accept', attempt.attempt_id)
    assert session._work is current and _snapshot(session) == before


def test_genuine_sql_cas_failure_keeps_original_pending_offer_and_retry_spends_once(tmp_path, monkeypatch):
    from adventure.campaign_store import CampaignConflict
    session = _campaign(tmp_path, monkeypatch)
    _death(session)
    _dispatch(session)
    attempt = session._work.revival_game._decision_data['attempt']
    before, original = _snapshot(session), session._work
    put = session._store.put
    def fail(*args, **kwargs):
        raise CampaignConflict('Diagnostic exact campaign CAS refusal')
    monkeypatch.setattr(session._store, 'put', fail)
    with pytest.raises(CampaignConflict):
        _dispatch(session, 'accept', attempt.attempt_id)
    assert session._work is original and _snapshot(session) == before
    monkeypatch.setattr(session._store, 'put', put)
    _dispatch(session, 'accept', attempt.attempt_id)
    assert _diamonds(session) == 1


@pytest.mark.parametrize('operation', ['offer', 'accept'])
def test_actual_canonical_exception_restore_reconnects_spatial_owners_and_retry_pays_once(tmp_path, monkeypatch, operation):
    from game import GameSession
    import game_c5_revivify_quiet_scene as bridge
    session = _campaign(tmp_path, monkeypatch)
    _death(session)
    if operation == 'accept':
        _dispatch(session)
    attempt = (session._work.revival_game._decision_data['attempt']
               if operation == 'accept' else None)
    before, current = _snapshot(session), session._work
    original = getattr(GameSession, '_cast_revivify' if operation == 'offer' else '_decide_revivify')
    rebound = bridge.rebind_quiet_scene_after_canonical_restore
    capture = bridge.capture_quiet_scene_replay_source
    baseline_parties = []
    observations = []
    def capture_actual_source(game):
        source = capture(game)
        if source is not None:
            # Observe the complete admitted baseline after genuine refresh.
            baseline_parties.append(bridge._SCOPE.get().owner.portable_state().party)
        return source
    def observe(game, receipt):
        rebound(game, receipt)
        scope = bridge._SCOPE.get()
        owner, state = scope.owner, scope.work.state
        owner._identity()
        assert scope.work.game is owner.game and scope.work.revival_game is game
        assert game.rng is owner.game.rng is scope.work.rng
        assert owner._native is state.native_scene_receipts[state.location]
        assert owner.receipt is state.scene_positions[state.location]
        assert all(owner.game.units[key] is unit and owner._portable[key][0] is unit
                   for key, unit in state.party.units.items())
        assert all(owner.game.consumable_stock.characters[key] is record
                   and game.consumable_stock.characters[key] is record
                   for key, record in state.party.records.items())
        assert state.party.units['sorcerer'].dead
        assert sum(row.qty for row in state.party.records['cleric'].carried
                   if row.id == 'diamond_300gp') == 2
        assert state.party.units['cleric'].spell_slots_3 == current.state.party.units['cleric'].spell_slots_3
        assert scope.work.rng.getstate() == before[1]
        assert baseline_parties and owner.portable_state().party == baseline_parties[-1]
        observations.append(receipt.value_pin)
    def fail_after_genuine_operation(self, *args, **kwargs):
        original(self, *args, **kwargs)
        self.rng.random()  # Real speculative rules RNG, restored by the sole seam.
        raise ValueError('Diagnostic genuine operation failed before publication')
    monkeypatch.setattr(bridge, 'capture_quiet_scene_replay_source', capture_actual_source)
    monkeypatch.setattr(bridge, 'rebind_quiet_scene_after_canonical_restore', observe)
    method = '_cast_revivify' if operation == 'offer' else '_decide_revivify'
    monkeypatch.setattr(GameSession, method, fail_after_genuine_operation)
    with pytest.raises(ValueError, match='Diagnostic genuine operation failed'):
        _dispatch(session, operation, attempt.attempt_id if attempt else None)
    assert observations and session._work is current and _snapshot(session) == before
    monkeypatch.setattr(GameSession, method, original)
    if operation == 'offer':
        _dispatch(session)
        attempt = session._work.revival_game._decision_data['attempt']
    _dispatch(session, 'accept', attempt.attempt_id)
    assert _diamonds(session) == 1 and session.state.party.units['sorcerer'].hp == 1
    assert session.state.elapsed_rounds == current.state.elapsed_rounds + 1


def test_direct_caller_projection_cannot_invoke_quiet_source_restore(tmp_path, monkeypatch):
    from game_botanical_quiet import current_quiet_geometry_owner, rebind_quiet_geometry_after_revival_restore
    session = _campaign(tmp_path, monkeypatch)
    _death(session)
    before = _snapshot(session)
    def arbitrary(work):
        owner = current_quiet_geometry_owner(work, session.program)
        with pytest.raises(ValueError, match='actual_canonical_reattachment_required'):
            rebind_quiet_geometry_after_revival_restore(owner, None, object(),
                deepcopy(owner.game.__dict__), deepcopy(owner._portable))
        owner._identity()
        raise ValueError('Diagnostic no publication')
    with pytest.raises(ValueError, match='Diagnostic no publication'):
        session._transaction(session.state.revision, arbitrary)
    assert _snapshot(session) == before


def test_actual_hp_max_zero_native_death_is_still_refused_before_offer_spend(tmp_path, monkeypatch):
    session = _campaign(tmp_path, monkeypatch)
    _death(session, max_zero=True)
    before = _snapshot(session)
    with pytest.raises(ValueError):
        _dispatch(session)
    assert _snapshot(session) == before and session._work.revival_game is None


def test_true_autosave_resume_cancels_only_unpaid_transient_offer_and_refuses_old_attempt(tmp_path, monkeypatch):
    from adventure.campaign_store import CampaignStore
    from campaign_player import PlayerCampaignSession
    session = _campaign(tmp_path, monkeypatch)
    _death(session)
    _dispatch(session)
    attempt = session._work.revival_game._decision_data['attempt']
    saved, state, rng = session.saved_record(), session.state, session.rng_state()
    resumed = PlayerCampaignSession.resume(CampaignStore(tmp_path), session.instance_id,
        session.ir, catalog=session.catalog, bindings=session.bindings)
    assert resumed.state == state and resumed.rng_state() == rng and resumed.saved_record() == saved
    assert resumed._work.revival_game is None and resumed._work.game is None
    before = _snapshot(resumed)
    with pytest.raises(ValueError):
        _dispatch(resumed, 'accept', attempt.attempt_id)
    assert _snapshot(resumed) == before
    _dispatch(resumed)
    fresh = resumed._work.revival_game._decision_data['attempt']
    assert fresh.attempt_id != attempt.attempt_id and fresh.death_event_id == attempt.death_event_id
    assert _diamonds(resumed) == 2


def test_fresh_python_autosave_restart_preserves_complete_resources_and_native_stamp_but_no_offer(tmp_path, monkeypatch):
    from adventure.campaign_state import RandomState
    session = _campaign(tmp_path, monkeypatch)
    _death(session)
    _dispatch(session)
    actual = _fresh_process(session, tmp_path)
    expected_state, expected_record = session.state, session.saved_record()
    # Strict complete typed equality retains genuine set/map semantics across processes.
    assert type(expected_state).model_validate_json(json.dumps(actual['state'])) == expected_state
    assert type(expected_record).model_validate_json(actual['record']) == expected_record
    assert actual['rng'] == RandomState.capture(session.rng_state()).model_dump(mode='json')
    assert not actual['pending']


def test_named_pending_offer_replay_from_real_disk_preserves_uuid_source_digest_and_single_payment(tmp_path, monkeypatch):
    from adventure.campaign_store import CampaignStore
    from campaign_api import dispatch
    from campaign_manual_saves import ManualStore, SaveRequest, write, load
    session = _campaign(tmp_path, monkeypatch)
    _death(session)
    _dispatch(session)
    attempt = session._work.revival_game._decision_data['attempt']
    frame = session._work.revival_game._quiet_revival_frame
    summary = write(session, SaveRequest(name='Diagnostic measured pending', revision=session.state.revision), tmp_path)
    source = ManualStore(tmp_path)
    with sqlite3.connect(source.path) as db:
        literal = db.execute('SELECT payload FROM saves WHERE id=?', (summary.id,)).fetchone()[0]
    replayed = load(summary.id, tmp_path, CampaignStore(tmp_path), dispatch)
    assert replayed._work.revival_game._decision_data['attempt'] == attempt
    assert replayed._work.revival_game._quiet_revival_frame == frame
    _dispatch(replayed, 'accept', attempt.attempt_id)
    assert _diamonds(replayed) == 1 and replayed.state.party.units['sorcerer'].hp == 1
    with sqlite3.connect(source.path) as db:
        assert db.execute('SELECT payload FROM saves WHERE id=?', (summary.id,)).fetchone()[0] == literal


def test_fresh_python_named_pending_replay_accepts_once_without_rewriting_original_sqlite_payload(tmp_path, monkeypatch):
    from campaign_manual_saves import ManualStore, SaveRequest, write
    session = _campaign(tmp_path, monkeypatch)
    _death(session)
    _dispatch(session)
    attempt = session._work.revival_game._decision_data['attempt']
    frame = session._work.revival_game._quiet_revival_frame
    summary = write(session, SaveRequest(name='Diagnostic restart pending', revision=session.state.revision), tmp_path)
    source = ManualStore(tmp_path)
    with sqlite3.connect(source.path) as db:
        original = db.execute('SELECT payload FROM saves WHERE id=?', (summary.id,)).fetchone()[0]
    actual = _fresh_process(session, tmp_path, named_id=summary.id)
    assert actual['attempt'] == attempt.model_dump() and actual['frame'] == frame.model_dump()
    before, after = actual['before'], actual['after']
    assert after['elapsed_rounds'] == before['elapsed_rounds'] + 1
    assert after['party']['units']['cleric']['spell_slots_3'] == before['party']['units']['cleric']['spell_slots_3'] - 1
    assert after['party']['units']['sorcerer']['hp'] == 1 and not actual['pending']
    assert sum(row['qty'] for row in after['party']['records']['cleric']['carried'] if row['id'] == 'diamond_300gp') == 1
    with sqlite3.connect(source.path) as db:
        assert db.execute('SELECT payload FROM saves WHERE id=?', (summary.id,)).fetchone()[0] == original


@pytest.mark.parametrize('height,success', [(5, True), (10, False)])
def test_genuine_airborne_caster_retains_absolute_height_and_refuses_insufficient_vertical_touch(tmp_path, monkeypatch, height, success):
    session = _campaign(tmp_path, monkeypatch)
    _air_caster(session, height)
    _death(session, target='fighter')
    before = _snapshot(session)
    if not success:
        with pytest.raises(ValueError):
            _dispatch(session, target='fighter')
        assert _snapshot(session) == before and session._work.revival_game is None
        return
    _dispatch(session, target='fighter')
    attempt = session._work.revival_game._decision_data['attempt']
    _dispatch(session, 'accept', attempt.attempt_id, target='fighter')
    assert session.state.party.units['cleric'].movement_mode == 'flight'
    assert session.state.party.units['cleric'].flight_altitude_feet == height
    assert session.state.party.units['fighter'].hp == 1 and _diamonds(session) == 1


@pytest.mark.parametrize('field,value', [('version', True), ('version', 1.0),
                                        ('elapsed_rounds', True), ('elapsed_rounds', -1),
                                        ('decision_id', True), ('decision_id', 1.0),
                                        ('decision_id', '1')])
def test_quiet_frame_header_does_not_coerce(field, value):
    raw = dict(location='room', encounter_id='encounter.probe',
        geometry_sha256='a' * 64, source_sha256='b' * 64, scene_sha256='c' * 64,
        native_sha256='d' * 64, state_sha256='e' * 64, caster_sha256='f' * 64,
        hero='cleric', target='sorcerer', death_event_id='native', attempt_id='attempt',
        decision_id=1, elapsed_rounds=0, version=1)
    raw[field] = value
    with pytest.raises(ValidationError):
        QuietSceneRevivalFrame.model_validate(raw)
