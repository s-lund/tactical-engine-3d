"""Split combat-interval & first-arrival tests from test_bm29_native_scene_elapsed.py.

Concentration p179, Death Saving Throws pp17-18, Rage p29, Fear p130,
Blindness/Deafness p113, Flying/Falling p182, rules/SRD_CC_v5.2.pdf; NOTICE.
"""
from copy import deepcopy
import json
import random

import pytest

from adventure import district_services as services
from adventure.botanical_scene_positions import (
    NativeSceneReceipt, first_native_scene_receipt, initialize_scene_positions,
    validate_native_scene_table, native_combat_resources,
)
from adventure.district import DistrictSession, Work
from adventure.progression import apply_class_level
from game_botanical_quiet import QuietGeometryOwner, current_quiet_geometry_owner
from game_botanical_creatures import MONSTER_WEB_USE, monster_web_available
from game_botanical_scene_elapsed import (
    native_elapsed_transaction, current_native_elapsed, source_unit,
    fear_retreat_anchor, foreign_source_visible, require_native_timer,
    local_source_areas, refuse_native_combat_interval,
    propose_legacy_area_origin_migration, historical_schema8_additive_shape,
    detached_native_fear_known_risks,
    validate_snapshot_area_origins,
)
from models import CharacterDraft, CastAction, MoveAction, SelectAction, SettleCombatAction, SettleMoveAction, Vec2
from srd.character import finalize_character
from srd.dice import Dice
from test_candidate import catalog
from test_candidate_v8 import cache_package, validate
from test_bm26b_contract import geometry
from test_bm29_native_scene_elapsed import (
    source_session, native, elapse, actual_cast, complete,
    historical_complete_area_payload, archival_areas, damage_origin,
    start_combat, combat_step, combat_until,
)


def test_real_quiet_retirement_transfers_damaged_spent_web_dead_and_timed_native_custody():
    session = source_session(two_rooms=True, two_natives=True, combat_routes=True)
    def spend(work):
        game = current_quiet_geometry_owner(work, session.program).game
        alive, dead = game.units['enemy'], game.units['enemy.second']
        game._hurt(alive, 3, Dice(work.rng))
        alive.feature_uses[MONSTER_WEB_USE] = 0
        alive.action_available = alive.bonus_available = alive.reaction_available = False
        alive.timed_conditions['diagnostic.pending'] = 2  # Explicit duration fixture, no ability grant.
        game._hurt(dead, dead.hp + dead.hp_max, Dice(work.rng))
        current_native_elapsed(work.state,work.rng)._sync_outcomes()
    session._transaction(session.state.revision, spend)
    retained = session._work.state.native_scene_receipts['room']
    before = {unit.id: complete(unit) for unit in (*retained.units,*retained.dead_bodies)}
    rng, clock = session._work.rng.getstate(), session.state.elapsed_rounds
    start_combat(session)
    game = session._work.game
    assert game is not None and game.deployment_pending
    assert session.state.mode == 'combat' and session.state.elapsed_rounds == clock
    assert session._work.rng.getstate() == rng
    for key, old in before.items():
        unit = game.units[key]
        for field in ('hp','feature_uses','timed_conditions','position','facing','dead','death_round',
                      'action_available','bonus_available','reaction_available'):
            assert complete(unit)[field] == old[field]
        assert all(unit is not prior for prior in (*retained.units,*retained.dead_bodies))
    receipt = session._work.state.native_scene_receipts['room']
    assert all(game.units[unit.id] is unit for unit in (*receipt.units,*receipt.dead_bodies))
    assert not monster_web_available(game.units['enemy'])
    assert session._work.checkpoint is not None and session._work.checkpoint[0].mode == 'explore'


def test_initiative_zero_to_one_never_supplies_a_foreign_interval_or_light_debit():
    session = source_session(two_rooms=True, combat_routes=True)
    def timed(work):
        target = work.state.native_scene_receipts['hub'].units[0]
        target.timed_conditions['diagnostic.pending'] = 2
    session._transaction(session.state.revision, timed)
    start_combat(session)
    clock = session.state.elapsed_rounds
    foreign = complete(native(session,'hub'))
    records = deepcopy(session.state.party.records)
    combat_step(session)
    assert session._work.game.round_number == 1
    assert session.state.elapsed_rounds == clock
    assert complete(native(session,'hub')) == foreign
    assert session.state.party.records == records


def test_genuine_wrap_ticks_foreign_timed_resources_once_and_never_restarts_current_turns():
    session = source_session(two_rooms=True, combat_routes=True)
    def timed(work):
        work.state.native_scene_receipts['hub'].units[0].timed_conditions['diagnostic.pending'] = 2
    session._transaction(session.state.revision, timed)
    start_combat(session)
    clock = session.state.elapsed_rounds
    combat_until(session,lambda s: s.state.elapsed_rounds > clock)
    elapsed = session.state.elapsed_rounds - clock
    assert elapsed == 1
    assert native(session,'hub').timed_conditions['diagnostic.pending'] == 1
    assert session._work.game.round_number == 2
    assert all(row.elapsed_rounds == session.state.elapsed_rounds
               for row in session.state.native_scene_receipts.values())
    clock = session.state.elapsed_rounds
    combat_until(session,lambda s: s.state.elapsed_rounds > clock)
    assert 'diagnostic.pending' not in native(session,'hub').timed_conditions


def test_actual_current_caster_turn_advances_retained_foreign_recipient_duration_once():
    session = source_session(two_rooms=True, combat_routes=True, area_spell='blindness_deafness', seed=2)
    actual_cast(session,'blindness_deafness',target='enemy')
    assert any(e['spell']=='blindness_deafness' for e in native(session).status_sources)
    def remaining(work):
        target = current_quiet_geometry_owner(work,session.program).game.units['enemy']
        effect = next(e for e in target.status_sources if e['spell']=='blindness_deafness')
        effect['rounds'], effect['dc'] = 8, 100  # Surviving paid cast, precise expiry fixture.
    session._transaction(session.state.revision,remaining)
    session.travel(session.program.routes[0].id,expected_revision=session.state.revision)
    before = next(e['rounds'] for e in native(session,'room').status_sources
                  if e['spell']=='blindness_deafness')
    start_combat(session,'encounter.hub')
    combat_until(session,lambda s: s._work.game.active_unit_id=='sorcerer')
    current = next(e['rounds'] for e in native(session,'room').status_sources
                   if e['spell']=='blindness_deafness')
    assert current == before - 1
    # A local end-turn save is not run on the foreign native at this current
    # caster's start. Its own real detached interval supplies its target saves.
    assert native(session,'room').conditions.count('blinded') == 1


@pytest.mark.parametrize('dead_source',[False,True])
def test_foreign_source_poison_carrier_uses_detached_source_clock_not_current_orphan_fallback(dead_source):
    from game_c5_rogue import CunningPoisonSource
    from srd.status import sync_status
    session = source_session(two_rooms=True, combat_routes=True)
    if dead_source:
        session.travel(session.program.routes[0].id,expected_revision=session.state.revision)
        def kill(work):
            frame = current_quiet_geometry_owner(work,session.program).game
            target = frame.units['enemy.hub']
            frame._hurt(target,target.hp+target.hp_max,Dice(work.rng))
            current_native_elapsed(work.state,work.rng)._sync_outcomes()
        session._transaction(session.state.revision,kill)
        session.travel(session.program.routes[0].id,expected_revision=session.state.revision)
    def carrier(work):
        receipt = work.state.native_scene_receipts['hub']
        source = next(iter((*receipt.units,*receipt.dead_bodies)))
        target = current_quiet_geometry_owner(work,session.program).game.units['fighter']
        # Typed source-duration carrier diagnostic only. The released native
        # cannot cast/use this feature; this test certifies no native ability.
        target.status_sources.append(CunningPoisonSource(source=source.id,side='ai',
            conditions=['poisoned'],rounds=2,dc=100).model_dump())
        sync_status(target)
    session._transaction(session.state.revision,carrier)
    start_combat(session)
    clock = session.state.elapsed_rounds
    combat_until(session,lambda s: s.state.elapsed_rounds>clock)
    effects = session._work.game.units['fighter'].status_sources
    assert next(e['rounds'] for e in effects if e['spell']=='cunning_strike_poison') == 1


def test_actual_terminal_partial_round_is_debited_once_and_adopts_real_aftermath_graph():
    session = source_session(two_rooms=True, combat_routes=True, area_spell='magic_missile')
    def one_hp(work):
        frame = current_quiet_geometry_owner(work,session.program).game
        target = frame.units['enemy']
        frame._hurt(target,target.hp-1,Dice(work.rng))
    session._transaction(session.state.revision,one_hp)
    start_combat(session)
    combat_until(session,lambda s: s._work.game.active_unit_id=='sorcerer' and s._work.game._pending is None)
    before = session.state.elapsed_rounds
    combat_step(session,CastAction(unit_id='sorcerer',ability_id='magic_missile',target_ids=['enemy'],confirm=True))
    combat_until(session,lambda s: s.state.mode!='combat')
    assert session.state.mode == 'explore' and session._work.game is None
    assert session.state.elapsed_rounds == before + 1
    assert session.state.actor_outcomes['enemy'] == 'dead'
    assert session.state.native_scene_receipts['room'].origin == 'settled_arena'
    assert session.state.native_scene_receipts['room'].dead_bodies
    clock, rng = session.state.elapsed_rounds, session._work.rng.getstate()
    session._transaction(session.state.revision,lambda work: None)
    assert session.state.elapsed_rounds == clock and session._work.rng.getstate() == rng


@pytest.mark.parametrize('failure',['cas','write'])
def test_actual_live_combat_failure_discards_clock_arena_native_rng_and_sqlite(failure,tmp_path,monkeypatch):
    import sqlite3
    from adventure.campaign_store import CampaignStore,CampaignConflict
    from storage_records import RecordUnavailable
    store = CampaignStore(tmp_path)
    session = source_session(two_rooms=True,combat_routes=True,store=store)
    start_combat(session)
    before, rng = deepcopy(session._work), session._work.rng.getstate()
    with sqlite3.connect(store.path) as db:
        row = db.execute('SELECT * FROM campaigns WHERE id=?',(session.instance_id,)).fetchone()
    def fail(*args,**kwargs):
        raise CampaignConflict('actual injected combat CAS failure') if failure=='cas' else sqlite3.OperationalError('actual injected combat write failure')
    monkeypatch.setattr(store,'put' if failure=='cas' else '_write',fail)
    with pytest.raises(CampaignConflict if failure=='cas' else RecordUnavailable) as refused:
        combat_step(session)
    if failure == 'write':
        assert type(refused.value.__cause__) is sqlite3.OperationalError
        assert str(refused.value.__cause__) == 'actual injected combat write failure'
    assert session._work.state == before.state and session._work.rng.getstate() == rng
    assert session._work.game.round_number == before.game.round_number
    # Whole model equality includes the cabinet projection and excluded resources.
    assert session._work.game.units == before.game.units
    with sqlite3.connect(store.path) as db:
        assert db.execute('SELECT * FROM campaigns WHERE id=?',(session.instance_id,)).fetchone() == row


def test_genuine_campaign_restart_recovers_precombat_checkpoint_without_serializing_active_arena(tmp_path):
    from adventure.campaign import CampaignSession
    from adventure.campaign_store import CampaignStore
    from adventure.district import IntentError
    store = CampaignStore(tmp_path)
    session = source_session(two_rooms=True,combat_routes=True,store=store)
    actual_cast(session,'aid',target='fighter',caster='cleric')
    before = deepcopy(session.state)
    portable = {key:(unit.position.model_copy(deep=True),unit.species_id,unit.facing)
                for key,unit in before.party.units.items()}
    rng = session._work.rng.getstate()
    start_combat(session)
    checkpoint, checkpoint_rng = session._work.checkpoint
    assert checkpoint_rng == rng
    assert {key:(unit.position,unit.species_id,unit.facing)
            for key,unit in checkpoint.party.units.items()} == portable
    assert checkpoint.party == before.party
    assert checkpoint.scene_positions == before.scene_positions
    assert checkpoint.native_scene_receipts == before.native_scene_receipts
    combat_step(session)
    saved = session.saved_record()
    assert saved.interrupted_combat and saved.precombat is not None
    assert saved.snapshot == saved.precombat and saved.snapshot.state.mode == 'explore'
    assert saved.snapshot.state.elapsed_rounds == before.elapsed_rounds
    assert {key:(unit.position,unit.species_id,unit.facing)
            for key,unit in saved.precombat.state.party.units.items()} == portable
    assert not hasattr(saved.snapshot,'game')
    with pytest.raises(IntentError,match='interrupted_combat'):
        CampaignSession.resume(CampaignStore(tmp_path),session.instance_id,session.ir,catalog=catalog())
    restored = CampaignSession.resume(CampaignStore(tmp_path),session.instance_id,session.ir,
        catalog=catalog(),recover_interrupted=True)
    assert restored._work.game is None and restored.state.mode == 'explore'
    assert restored._work.rng.getstate() == rng
    assert restored.state.native_scene_receipts == before.native_scene_receipts
    assert restored.state.party == before.party
    assert {key:(unit.position,unit.species_id,unit.facing)
            for key,unit in restored.state.party.units.items()} == portable
    assert restored.state.scene_positions == before.scene_positions
    assert restored.state.revision > before.revision


def test_declared_noise_membership_cannot_copy_foreign_native_resources_or_map_coordinates():
    session = source_session(two_rooms=True,combat_routes=True)
    session.travel(session.program.routes[0].id,expected_revision=session.state.revision)
    before, rng = deepcopy(session._work), session._work.rng.getstate()
    # Genuine transaction/start seam used by declared noise membership. The
    # Source validator correctly forbids nonlocal authored StartEncounter;
    # this negative does not claim an emitted cabinet-noise journey was played.
    with pytest.raises(ValueError,match='noise_cannot_transfer_foreign_native_body'):
        session._transaction(session.state.revision,
            lambda work: session._start_encounter(work,'encounter.probe'))
    assert session.state == before.state and session._work.rng.getstate() == rng
    assert session._work.game is None


@pytest.mark.parametrize('bad',['extra_debit','forged_replay'])
def test_real_combat_owner_refuses_unobserved_service_time_and_caller_replay_receipts(bad, monkeypatch):
    import game_botanical_scene_elapsed as elapsed
    from models import ConfirmDeploymentAction
    session = source_session(two_rooms=True,combat_routes=True)
    start_combat(session)
    before, rng = deepcopy(session._work), session._work.rng.getstate()
    if bad == 'extra_debit':
        complete_action = elapsed.complete_native_combat_action

        def supply_extra_round(game, rounds):
            assert game.round_number == 1 and rounds == 0
            complete_action(game, rounds + 1)

        monkeypatch.setattr(elapsed, 'complete_native_combat_action', supply_extra_round)
        error = 'service_debit_must_match_observed_ledger'
    else:
        observe_action = elapsed.observe_native_combat_action

        def supply_forged_replay(game):
            observe_action(game)
            elapsed.rebind_native_combat_after_revival_restore(game, None)

        monkeypatch.setattr(elapsed, 'observe_native_combat_action', supply_forged_replay)
        error = 'same_interval_combat_replay'
    with pytest.raises(ValueError, match=error):
        combat_step(session, ConfirmDeploymentAction())
    assert session.state == before.state and session._work.rng.getstate() == rng
    assert session._work.game.round_number == before.game.round_number


def test_actual_precombat_capture_reads_live_quiet_portable_state_without_mutating_borrowed_frame(monkeypatch):
    session = source_session(two_rooms=True,combat_routes=True)
    actual_cast(session,'aid',target='fighter',caster='cleric')
    def move(work):
        frame = current_quiet_geometry_owner(work,session.program).game
        actor = frame.units['fighter']
        frame._start_individual_turn(actor)
        frame.apply(SelectAction(unit_id=actor.id))
        frame.apply(MoveAction(unit_id=actor.id,target=Vec2(x=5,y=12)))
        while frame._pending is not None:
            frame.apply(SettleMoveAction())
    session._transaction(session.state.revision,move)
    before = deepcopy(session._work.state)
    rng = session._work.rng.getstate()
    portable = {key:(unit.position.model_copy(deep=True),unit.species_id,unit.facing)
                for key,unit in before.party.units.items()}
    observed = []
    actual_portable_state = QuietGeometryOwner.portable_state
    def observe(owner):
        assert owner.work.state.mode == 'explore' and owner.work.game is owner.game
        assert owner.session is session and owner.program is session.program
        actors = dict(owner.work.state.party.units)
        borrowed = {key:(unit.position.model_copy(deep=True),unit.species_id,unit.facing)
                    for key,unit in actors.items()}
        prior_rng = owner.work.rng.getstate()
        # This wraps the actual checked API; it neither fabricates a snapshot
        # nor changes the consumer. The test would fail if v6 kept copying the
        # borrowed State without invoking the real portable-state boundary.
        snapshot = actual_portable_state(owner)
        assert {key:(unit.position,unit.species_id,unit.facing)
                for key,unit in snapshot.party.units.items()} == portable
        assert snapshot.party.records == owner.work.state.party.records
        assert snapshot.native_scene_receipts == owner.work.state.native_scene_receipts
        assert snapshot.scene_positions == owner.work.state.scene_positions
        assert snapshot.elapsed_rounds == owner.work.state.elapsed_rounds
        assert owner.work.rng.getstate() == prior_rng
        assert all(owner.work.state.party.units[key] is unit for key,unit in actors.items())
        assert {key:(unit.position,unit.species_id,unit.facing)
                for key,unit in actors.items()} == borrowed
        observed.append((borrowed,snapshot))
        return snapshot
    monkeypatch.setattr(QuietGeometryOwner,'portable_state',observe)
    start_combat(session)
    assert len(observed) == 1
    borrowed, captured = observed[0]
    # Genuine Source placement and a real settled move differ from all three
    # portable scalars; no test-created spatial receipt grants that difference.
    assert all(any(borrowed[key][field] != portable[key][field] for key in portable)
               for field in range(3))
    checkpoint, checkpoint_rng = session._work.checkpoint
    assert checkpoint is captured and checkpoint_rng == rng
    assert checkpoint.party == before.party
    assert checkpoint.native_scene_receipts == before.native_scene_receipts
    assert checkpoint.scene_positions == before.scene_positions
    assert session._work.rng.getstate() == rng and session.state.elapsed_rounds == before.elapsed_rounds
    assert session._work.game is not None and session._work.game.deployment_pending


def test_actual_unmeasured_precombat_capture_preserves_existing_deepcopy_fallback(monkeypatch):
    from test_district_combat_session import session_for,approach,choose
    session = session_for()
    approach(session)
    assert not session.program.measured_scenes and not session.state.scene_positions
    before = session._work.state
    party = deepcopy(before.party)
    rng = session._work.rng.getstate()
    def refuse_fake_quiet(owner):
        raise AssertionError('An unmeasured encounter cannot borrow a quiet owner')
    monkeypatch.setattr(QuietGeometryOwner,'portable_state',refuse_fake_quiet)
    choose(session,'attack',confirmed=True)
    checkpoint, checkpoint_rng = session._work.checkpoint
    assert checkpoint is not session._work.state and checkpoint is not before
    assert checkpoint.party == party and checkpoint.party.units is not before.party.units
    assert all(checkpoint.party.units[key] is not unit for key,unit in before.party.units.items())
    assert checkpoint.mode == 'explore' and checkpoint.elapsed_rounds == before.elapsed_rounds
    assert checkpoint.scene_positions == before.scene_positions == {}
    assert checkpoint.native_scene_receipts == before.native_scene_receipts == {}
    assert checkpoint_rng == rng == session._work.rng.getstate()


def test_unmeasured_transaction_still_rejects_changed_program_before_publication():
    from test_district_combat_session import session_for

    session = session_for()
    assert not session.program.measured_scenes
    before, rng, work = session.state, session.rng_state(), session._work
    route = session.program.routes[0]
    duration = route.duration_rounds

    def tamper(_):
        route.duration_rounds = duration + 1

    try:
        with pytest.raises(ValueError, match='native_elapsed_current_source_work_graph_required'):
            session._transaction(before.revision, tamper)
    finally:
        route.duration_rounds = duration

    assert session._work is work and session.state == before and session.rng_state() == rng


def test_genuine_paid_fog_expiry_after_combat_wrap_refreshes_actual_combat_game_synchronously(monkeypatch):
    from game import GameSession
    from game_botanical_scene_elapsed import _game_owner
    from models import DeployAction,InitiativeOrderAction,DecideAction
    session = source_session(two_rooms=True,combat_routes=True,area_spell='fog_cloud')
    slot = session._work.state.party.units['sorcerer'].spell_slots_1
    actual_cast(session,'fog_cloud',aim=(7,7))
    caster = session._work.state.party.units['sorcerer']
    assert caster.spell_slots_1 == slot-1 and not caster.action_available
    assert caster.concentrating_ability == 'fog_cloud' and caster.area_effects
    paid_origin = caster.area_effects[0].measured_source_origin.model_copy(deep=True)
    fog = {(tile.x,tile.y) for tile in caster.area_effects[0].tiles}
    assert fog and paid_origin.location == 'room'
    def remaining(work):
        actual = current_quiet_geometry_owner(work,session.program).game.units['sorcerer']
        # A shortened surviving duration on a genuinely paid supported cast;
        # no native body, feature or spell access is changed for this fixture.
        actual.concentration_rounds_left = 2
    session._transaction(session.state.revision,remaining)
    start_combat(session)
    combat_step(session,SelectAction(unit_id='sorcerer'))
    combat_step(session,DeployAction(unit_id='sorcerer',target=Vec2(x=7,y=14)))
    initial_clock = session.state.elapsed_rounds
    ended = []
    actual_end = GameSession._end_concentration
    def observe(game,caster_id):
        source = game.units.get(caster_id)
        expiry = (source is not None and source.id=='sorcerer'
            and source.concentrating_ability=='fog_cloud' and source.concentration_rounds_left==0)
        if not expiry:
            return actual_end(game,caster_id)
        owner = _game_owner(game)
        assert owner is not None and owner.session is session and owner.combat.game is game
        assert owner.work.game is game and owner.state.mode=='combat' and game.round_number>=2
        assert owner.combat_observed>=1 or owner.state.elapsed_rounds>initial_clock
        assert source.area_effects[0].measured_source_origin == paid_origin
        assert all(unit.obscured_cells == fog for unit in game.units.values())
        result = actual_end(game,caster_id)
        # Inspect before later unchanged _web_turn_start/to_state refreshes can
        # repair the view. This proves the synchronous source-cleanup helper;
        # it is not evidence of persistently stale returned UI or a native cast.
        assert not source.area_effects and not source.concentrating_ability
        assert all(not unit.obscured_cells for unit in game.units.values())
        ended.append(game.round_number)
        return result
    monkeypatch.setattr(GameSession,'_end_concentration',observe)
    for _ in range(512):
        if ended:
            break
        game = session._work.game
        assert game is not None and session.state.mode=='combat'
        if game.initiative_ties:
            combat_step(session,InitiativeOrderAction(unit_ids=game.initiative_ties[0]))
        elif game.pending_decision is not None:
            assert any(option.id=='skip' for option in game.pending_decision.options)
            combat_step(session,DecideAction(decision_id=game.pending_decision.id,option_id='skip'))
        else:
            combat_step(session)
    assert len(ended)==1 and ended[0]>=2
    assert session.state.elapsed_rounds>initial_clock
    assert not session._work.game.units['sorcerer'].area_effects


def first_arrival_pair(session, work):
    """Use the genuine pure return seams in a real speculative Work."""
    from adventure.botanical_scene_positions import first_scene_receipt
    owner = current_native_elapsed(work.state, work.rng)
    quiet = current_quiet_geometry_owner(work, session.program)
    if quiet is not None:
        quiet.close(success=True)
    work.state.location = 'room'
    work.state.known_locations.add('room')
    assert 'room' not in work.state.visited_locations
    spatial = first_scene_receipt(session.program, work.state)
    resource = first_native_scene_receipt(session.program, work.state)
    return owner, spatial, resource


def install_first_arrival(work, spatial, resource):
    work.state.scene_positions['room'] = spatial
    work.state.native_scene_receipts['room'] = resource
    work.state.visited_locations.add('room')


def test_real_normal_travel_birth_adopts_exact_paired_returns_and_revisit_keeps_resources(monkeypatch):
    from game_botanical_scene_elapsed import NativeElapsedOwner
    session = source_session(first_entry=True)
    assert session.state.location == 'hub' and 'room' not in session.state.visited_locations
    assert not session.state.scene_positions and not session.state.native_scene_receipts
    admissions = []
    actual_adopt = NativeElapsedOwner._adopt_source_births
    def observe(owner):
        old_native, old_spatial = dict(owner.receipts), dict(owner.spatial_receipts)
        birth = 'room' not in old_native and 'room' in owner.table
        if birth:
            resource, spatial = owner.table['room'], owner.spatial_table['room']
            assert any(proof.graph.root is resource for proof in owner._source_births)
            assert any(proof.graph.root is spatial for proof in owner._source_births)
        result = actual_adopt(owner)
        assert owner.state.native_scene_receipts is owner.table
        assert owner.state.scene_positions is owner.spatial_table
        assert all(owner.table[key] is row for key, row in old_native.items())
        assert all(owner.spatial_table[key] is row for key, row in old_spatial.items())
        if birth:
            assert owner.receipts['room'] is resource and owner.spatial_receipts['room'] is spatial
            admissions.append((resource, spatial))
        return result
    monkeypatch.setattr(NativeElapsedOwner, '_adopt_source_births', observe)
    route = session.program.routes[0]
    clock, rng = session.state.elapsed_rounds, session._work.rng.getstate()
    session.travel(route.id, expected_revision=session.state.revision)
    assert len(admissions) == 1 and 'room' in session.state.visited_locations
    assert session.state.elapsed_rounds == clock+route.duration_rounds
    assert session._work.rng.getstate() == rng
    def spend(work):
        game = current_quiet_geometry_owner(work, session.program).game
        target = next(unit for unit in game.units.values() if unit.controller == 'ai')
        game._hurt(target, 3, Dice(work.rng))
        target.feature_uses[MONSTER_WEB_USE] = 0  # Explicit spent resource diagnostic.
    session._transaction(session.state.revision, spend)
    hp, uses = native(session).hp, deepcopy(native(session).feature_uses)
    session.travel(route.id, expected_revision=session.state.revision)
    session.travel(route.id, expected_revision=session.state.revision)
    assert len(admissions) == 1
    assert native(session).hp == hp and native(session).feature_uses == uses
    assert not monster_web_available(native(session))


@pytest.mark.parametrize('damage', [
    'native_clone', 'spatial_clone', 'native_child_clone', 'spatial_child_clone',
    'native_value', 'spatial_value', 'unrecorded_native', 'old_native_value',
    'old_spatial_clone', 'native_table', 'spatial_table', 'source', 'clock', 'rng', 'work',
])
def test_first_birth_refuses_copied_changed_unrecorded_or_replaced_actual_graph(damage):
    session = source_session(first_entry=True, two_rooms=True)
    before, rng = deepcopy(session._work.state), session._work.rng.getstate()
    source_geometry = session.program.encounters[0].geometry
    ceiling = source_geometry.ceiling_feet
    def mutate(work):
        owner, spatial, resource = first_arrival_pair(session, work)
        if damage == 'native_clone':
            resource = resource.model_copy(deep=True)
        elif damage == 'spatial_clone':
            spatial = spatial.model_copy(deep=True)
        elif damage == 'native_child_clone':
            resource.__dict__['units'] = tuple(unit.model_copy(deep=True) for unit in resource.units)
        elif damage == 'spatial_child_clone':
            spatial.__dict__['heroes'] = tuple(row.model_copy(deep=True) for row in spatial.heroes)
        elif damage == 'native_value':
            resource.units[0].hp -= 1
        elif damage == 'spatial_value':
            initial_facing = spatial.heroes[0].facing
            spatial.heroes[0].__dict__['facing'] = 'S' if initial_facing != 'S' else 'N'
            assert spatial.heroes[0].facing != initial_facing
        elif damage == 'unrecorded_native':
            from adventure.botanical_scene_positions import _first_native_scene_receipt
            resource = _first_native_scene_receipt(session.program, work.state)
        elif damage == 'old_native_value':
            owner.receipts['hub'].units[0].hp -= 1
        elif damage == 'old_spatial_clone':
            work.state.scene_positions['hub'] = work.state.scene_positions['hub'].model_copy(deep=True)
        install_first_arrival(work, spatial, resource)
        if damage == 'native_table':
            work.state.native_scene_receipts = dict(work.state.native_scene_receipts)
        elif damage == 'spatial_table':
            work.state.scene_positions = dict(work.state.scene_positions)
        elif damage == 'source':
            source_geometry.__dict__['ceiling_feet'] = 40
        elif damage == 'clock':
            work.state.elapsed_rounds += 1
        elif damage == 'rng':
            work.rng.randint(1, 20)
        elif damage == 'work':
            owner.work = deepcopy(work)
    try:
        with pytest.raises(ValueError, match='native_elapsed_(actual_paired_source_birth|unchanged_actual_source_birth)_required'):
            session._transaction(session.state.revision, mutate)
    finally:
        source_geometry.__dict__['ceiling_feet'] = ceiling
    assert session._work.state == before and session._work.rng.getstate() == rng
    assert {unit.id:complete(unit) for row in session.state.native_scene_receipts.values()
            for unit in (*row.units, *row.dead_bodies)} == {
        unit.id:complete(unit) for row in before.native_scene_receipts.values()
        for unit in (*row.units, *row.dead_bodies)}


def test_pure_unused_first_factory_returns_neither_write_tables_nor_grant_admission():
    session = source_session(first_entry=True)
    rng, clock = session._work.rng.getstate(), session.state.elapsed_rounds
    results = []
    def mutate(work):
        _, spatial, resource = first_arrival_pair(session, work)
        results.extend((spatial, resource))
        work.state.location = 'hub'  # No arrival is published; both results remain unused.
    session._transaction(session.state.revision, mutate)
    assert len(results) == 2 and all(row is not None for row in results)
    assert not session.state.native_scene_receipts and not session.state.scene_positions
    assert 'room' not in session.state.visited_locations
    assert session.state.elapsed_rounds == clock and session._work.rng.getstate() == rng
    def insert_unused(work):
        work.state.location = 'room'
        install_first_arrival(work, results[0], results[1])
    before = deepcopy(session.state)
    with pytest.raises(ValueError, match='native_elapsed_actual_paired_source_birth_required'):
        session._transaction(session.state.revision, insert_unused)
    assert session.state == before and session._work.rng.getstate() == rng


def test_caller_cannot_enter_factory_scope_or_record_a_made_up_return():
    from game_botanical_scene_elapsed import _source_birth_factory, _SourceFactoryScope
    from adventure.botanical_scene_positions import first_scene_receipt
    session = source_session(first_entry=True)
    before, rng = deepcopy(session.state), session._work.rng.getstate()
    def mutate(work):
        owner = current_native_elapsed(work.state, work.rng)
        with pytest.raises(ValueError, match='native_elapsed_lexical_source_factory_required'):
            with _source_birth_factory(session.program, work.state):
                pytest.fail('A caller entered the private lexical factory scope.')
        invented = _SourceFactoryScope(session.program, work.state, first_scene_receipt)
        with pytest.raises(ValueError, match='native_elapsed_lexical_source_factory_required'):
            invented.capture(None)
        with pytest.raises(ValueError, match='native_elapsed_lexical_source_factory_required'):
            owner._record_source_birth(invented, None)
        assert not owner._source_births
    session._transaction(session.state.revision, mutate)
    assert session.state.elapsed_rounds == before.elapsed_rounds
    assert not session.state.native_scene_receipts and not session.state.scene_positions
    assert session._work.rng.getstate() == rng


def test_pure_factory_pair_outside_speculative_owner_cannot_authorize_later_insertion():
    from adventure.botanical_scene_positions import first_scene_receipt
    session = source_session(first_entry=True)
    detached = deepcopy(session.state)
    detached.location = 'room'
    detached.known_locations.add('room')
    spatial = first_scene_receipt(session.program, detached)
    resource = first_native_scene_receipt(session.program, detached)
    assert spatial is not None and resource is not None
    assert not detached.scene_positions and not detached.native_scene_receipts
    before, rng = deepcopy(session.state), session._work.rng.getstate()
    def insert(work):
        work.state.location = 'room'
        work.state.known_locations.add('room')
        install_first_arrival(work, spatial, resource)
    with pytest.raises(ValueError, match='native_elapsed_actual_paired_source_birth_required'):
        session._transaction(session.state.revision, insert)
    assert session.state == before and session._work.rng.getstate() == rng


@pytest.mark.parametrize('failure', ['mutation', 'cas', 'sqlite'])
def test_actual_first_travel_birth_failure_leaves_original_work_rng_and_sqlite(failure, tmp_path, monkeypatch):
    import sqlite3
    from adventure.campaign_store import CampaignStore, CampaignConflict
    from storage_records import RecordUnavailable
    store = CampaignStore(tmp_path)
    session = source_session(first_entry=True, store=store)
    before, rng = deepcopy(session.state), session._work.rng.getstate()
    with sqlite3.connect(store.path) as db:
        row = db.execute('SELECT * FROM campaigns WHERE id=?', (session.instance_id,)).fetchone()
    if failure == 'mutation':
        def mutate(work):
            _, spatial, resource = first_arrival_pair(session, work)
            install_first_arrival(work, spatial, resource)
            raise ValueError('actual first-birth mutation failure')
        with pytest.raises(ValueError, match='actual first-birth mutation failure'):
            session._transaction(session.state.revision, mutate)
    else:
        def fail(*args, **kwargs):
            raise (CampaignConflict('actual first-birth CAS failure') if failure == 'cas'
                   else sqlite3.OperationalError('actual first-birth SQLite failure'))
        monkeypatch.setattr(store, 'put' if failure == 'cas' else '_write', fail)
        with pytest.raises(CampaignConflict if failure=='cas' else RecordUnavailable) as refused:
            session.travel(session.program.routes[0].id, expected_revision=session.state.revision)
        if failure == 'sqlite':
            assert type(refused.value.__cause__) is sqlite3.OperationalError
            assert str(refused.value.__cause__) == 'actual first-birth SQLite failure'
    assert session.state == before and session._work.rng.getstate() == rng
    assert not session.state.native_scene_receipts and not session.state.scene_positions
    with sqlite3.connect(store.path) as db:
        assert db.execute('SELECT * FROM campaigns WHERE id=?', (session.instance_id,)).fetchone() == row


def test_actual_measured_entry_campaign_create_uses_pure_pair_before_visit_and_resumes(tmp_path, monkeypatch):
    from adventure import botanical_scene_positions as schema
    from adventure.campaign import CampaignSession
    from adventure.campaign_store import CampaignStore
    # Existing synthetic Source has a genuinely measured hub as its entry.
    source = source_session(two_rooms=True, first_entry=True)
    entry = source.ir.entry
    observed = []
    for name in ('_first_scene_receipt', '_first_native_scene_receipt'):
        original = getattr(schema, name)
        def observe(program, state, *, original=original, name=name):
            result = original(program, state)
            assert state.location == entry and entry not in state.visited_locations
            assert not state.scene_positions and not state.native_scene_receipts
            observed.append((name, state, result))
            return result
        monkeypatch.setattr(schema, name, observe)
    store = CampaignStore(tmp_path)
    session = CampaignSession.create(store, source.ir, source.state.party,
        catalog=catalog(), rng=random.Random(27))
    assert len(observed) == 2 and observed[0][1] is observed[1][1] is session._work.state
    assert observed[0][0] == '_first_scene_receipt' and observed[1][0] == '_first_native_scene_receipt'
    assert session._work.state.scene_positions[entry] is observed[0][2]
    assert session._work.state.native_scene_receipts[entry] is observed[1][2]
    assert session.state.visited_locations == {entry}
    before, rng = deepcopy(session.state), session._work.rng.getstate()
    saved = store.get(session.instance_id)
    restored = CampaignSession.resume(CampaignStore(tmp_path), session.instance_id, source.ir, catalog=catalog())
    assert restored.state == before and restored._work.rng.getstate() == rng
    assert store.get(session.instance_id) == saved
    assert len(observed) == 2  # Resume adopts the saved graph.
    validate_native_scene_table(restored.program, restored.state)


@pytest.mark.parametrize('mode', ['quiet', 'combat'])
def test_actual_completed_interval_keeps_original_live_native_unit_custody(mode, monkeypatch):
    from game_botanical_scene_elapsed import NativeElapsedOwner
    session = source_session(two_rooms=True, combat_routes=True)
    if mode == 'combat':
        start_combat(session)
    captured = []
    actual_finish = NativeElapsedOwner.finish_interval
    def observe(owner, endpoint):
        originals = {unit.id: unit for row in owner.receipts.values()
                     for unit in (*row.units, *row.dead_bodies)}
        actual_finish(owner, endpoint)
        assert all(unit is originals[unit.id] for row in owner.receipts.values()
                   for unit in (*row.units, *row.dead_bodies))
        owner._identity()
        if owner.combat is not None:
            assert all(owner.combat.game.units[key] is unit for key, unit in originals.items()
                       if key in owner.combat.game.units)
        elif owner.current_game is not None:
            assert all(owner.current_game.units[key] is unit for key, unit in originals.items()
                       if key in owner.current_game.units)
        captured.append(endpoint)
    monkeypatch.setattr(NativeElapsedOwner, 'finish_interval', observe)
    before = session.state.elapsed_rounds
    if mode == 'quiet':
        elapse(session)
    else:
        combat_step(session)  # Real Initiative installation still has no debit.
        assert captured == [before]
        combat_until(session, lambda current: current.state.elapsed_rounds > before)
    assert captured and captured[-1] == session.state.elapsed_rounds == before+1


@pytest.mark.parametrize('mode', ['quiet', 'combat'])
def test_actual_interval_refuses_equal_native_clone_in_actual_game_roster(mode):
    session = source_session(two_rooms=True, combat_routes=True)
    if mode == 'combat':
        start_combat(session)
    before, rng = deepcopy(session._work), session._work.rng.getstate()
    def replace(work):
        if mode == 'quiet':
            game = current_quiet_geometry_owner(work, session.program).game
        else:
            from game_botanical_scene_runtime import bind_scene_runtime
            from game_botanical_scene_elapsed import bind_native_combat_resources
            game = work.game
            bind_scene_runtime(game, session.program, work)
            bind_native_combat_resources(session.program, work, game)
        target = next(unit for unit in game.units.values() if unit.controller == 'ai')
        game.units[target.id] = target.model_copy(deep=True)
        services.elapse(work.state, 1, work.rng)
    with pytest.raises(ValueError):
        session._transaction(session.state.revision, replace)
    assert session.state == before.state and session._work.rng.getstate() == rng
    assert (session._work.game is None) == (before.game is None)


@pytest.mark.parametrize('damage', ['candidate', 'original', 'rng', 'table'])
def test_completed_capture_refuses_changed_typed_constructor_inputs_and_actual_owner(damage, monkeypatch):
    import game_botanical_scene_elapsed as elapsed
    session = source_session(two_rooms=True)
    before, rng = deepcopy(session._work), session._work.rng.getstate()
    actual_constructor = elapsed.NativeSceneReceipt
    def changed(**kwargs):
        result = actual_constructor(**kwargs)
        if damage == 'candidate':
            result.units[0].hp -= 1
        elif damage == 'original':
            kwargs['units'][0].hp -= 1
        elif damage == 'rng':
            elapsed._ACTIVE.get().rng.randint(1, 20)
        else:
            owner = elapsed._ACTIVE.get()
            owner.state.native_scene_receipts = dict(owner.table)
        return result
    monkeypatch.setattr(elapsed, 'NativeSceneReceipt', changed)
    with pytest.raises(ValueError):
        elapse(session)
    assert session.state == before.state and session._work.rng.getstate() == rng
    assert session._work.game is None
