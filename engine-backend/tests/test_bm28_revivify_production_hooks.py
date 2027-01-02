"""Normal-source production consumer diagnostics, never earned journey proof.

Revivify p159 / Dead p180, rules/SRD_CC_v5.2.pdf; see NOTICE. No import
finder, class replacement or source rewriting lives in these tests. Root must
join the separately reviewed shared proposal for these integration cases.
"""
from copy import deepcopy
import hashlib
import json
import random
import sqlite3

import pytest

from models import CastAction, CharacterDraft, DecideAction, ItemStack, Vec3


@pytest.fixture(autouse=True)
def actual_joined_runtime():
    from game import GameSession
    if not hasattr(GameSession, '_bind_revival_authority'):
        pytest.skip('The reviewed Revivify production/shared hook join is required.')
    from adventure.district import Work
    assert 'revival_debit_acknowledgements' in Work.__dataclass_fields__
    assert 'revival_replay_proofs' in Work.__dataclass_fields__
    assert 'revival_replay_baselines' in Work.__dataclass_fields__


def _level_five(records, units):
    from adventure.progression import apply_class_level
    from srd.spell_access import grant_selection, recommended
    subclasses = dict(fighter='champion', cleric='life_domain',
                      sorcerer='draconic_sorcery', rogue='thief')
    for key, unit in units.items():
        unit.subclass = subclasses[unit.class_kit]
        apply_class_level(unit, 5)
        record = records[key]
        record.class_level, record.subclass, record.xp = 5, unit.subclass, 6500
        record.hp, record.hp_max = unit.hp, unit.hp_max
        if unit.class_kit == 'cleric':
            unit.spell_selection = recommended('cleric', 5, divine_order=unit.divine_order)
            grant_selection(unit)
            assert 'revivify' in unit.granted_abilities
            record.carried.append(ItemStack(id='diamond_300gp', name='Diamond', qty=2))


def _combat(*, max_zero=False, authored=False):
    """Synthetic native scene; actual public GameSession and District Work."""
    from game import GameSession
    from srd.dice import Dice
    from test_bm29a_arena import active, build
    host, state = active(gallery=True)
    if authored:
        from adventure import candidate_v6 as c
        from adventure.district import DistrictSession
        from srd.character import finalize_character
        from test_bm26b_contract import cabinet_package, encounter
        from test_candidate import action, catalog
        raw = cabinet_package()
        raw['encounters'] = [encounter(gallery=True)]
        raw['actions'].extend([
            action('combat.begin',[dict(op='start_encounter',encounter='encounter.probe')],
                where='room',confirmation={'text_id':'message'}),
            action('combat.finish',[dict(op='resolve_encounter',encounter='encounter.probe',method='combat')],
                where='room',trigger='combat_resolved',encounter='encounter.probe')])
        party = [finalize_character(CharacterDraft(name=key,species_id='human',
            background_id='soldier',class_id=key),character_id=key)
            for key in ('fighter','sorcerer','cleric','rogue')]
        host = DistrictSession(c.Candidate.model_validate(raw),party,catalog=catalog(),rng=random.Random(17))
        state = host.state
        state.location,state.mode,state.active_encounter = 'room','combat','encounter.probe'
        state.visited_locations.add('room')
        state.known_locations.add('room')
    # District.state is an intentionally detached read model. This explicit
    # diagnostic start installs the seeded State before genuine consumers run.
    host._work.state = state
    _level_five(state.party.records, state.party.units)
    state.elapsed_rounds = 100
    game = build(host, state)
    assert type(game) is GameSession
    host._work.game = game
    game._bind_revival_authority(game.consumable_stock.characters,
        elapsed_rounds=state.elapsed_rounds, corpse_stamps=state.native_corpse_stamps)
    for key, point in dict(fighter=(5,4), cleric=(4,4), sorcerer=(11,12),
                           rogue=(13,12), enemy=(5,7), **{'enemy.other':(10,7)}).items():
        if key in game.units:
            game.units[key].position = Vec3(x=point[0], y=point[1])
    if authored:
        from game_authored_object_measured import MeasuredObjectPlacement
        game.bind_authored_objects(host.program,state,{'object.cabinet':MeasuredObjectPlacement(
            object_id='object.cabinet',location_id='room',encounter_id='encounter.probe',
            position=(5,10),footprint_w=1,footprint_h=1,support_feet=0,foot_feet=0,
            body_feet=5,solid=True,cover_degree='half',target_sample_offset_feet=5)})
    game.deployment_pending = False
    game.selected_unit_id, game.active_side, game.round_number = 'cleric', 'player', 1
    target = game.units['fighter']
    if max_zero:
        game._native_reduce_hp_max(target, target.hp_max)
    else:
        game._hurt(target, target.hp + target.hp_max, Dice(game.rng), damage_type='force')
    assert target.dead and game._body_witness(target)
    return host


def _diamond(record):
    return sum(item.qty for item in record.carried if item.id == 'diamond_300gp')


def _snapshot(host):
    game = host._work.game or host._work.revival_game
    return deepcopy((host.state.model_dump(mode='json'), host.rng_state(),
        host._work.revival_debit_acknowledgements, host._work.revival_replay_proofs,
        {key: row.model_dump(mode='json') for key, row in game.units.items()} if game else None,
        {key: row.model_dump(mode='json') for key, row in game.consumable_stock.characters.items()} if game else None,
        game.pending_decision if game else None, game._decision_data if game else None,
        game._tactical_resume['baseline']['rng'].getstate() if game and getattr(game,'_tactical_resume',None) else None))


def _offer(host):
    host.combat(CastAction(unit_id='cleric', ability_id='revivify', target_id='fighter'),
                expected_revision=host.state.revision)
    return host._work.game.pending_decision.id


def _accept(host):
    host.combat(DecideAction(decision_id=host._work.game.pending_decision.id, option_id='accept'),
                expected_revision=host.state.revision)


def test_actual_measured_accept_debits_current_owner_only_once_and_preserves_unrelated_carried():
    host = _combat()
    record = host._work.state.party.records['cleric']
    record.carried.append(ItemStack(id='rope', name='Rope', qty=1))
    record.carried.append(ItemStack(id='string', name='Empty diagnostic stack', qty=0))
    # Exercise the original consumer's cleanup too, independently of the
    # current-owner list that deliberately differs from stale arena stock.
    host._work.game.consumable_stock.characters['cleric'].carried.append(
        ItemStack(id='string',name='Empty diagnostic stack',qty=0))
    before = [item.model_dump() for item in record.carried if item.id != 'diamond_300gp']
    rng = host.rng_state()
    slots = host._work.game.units['cleric'].spell_slots_3
    death = host.state.native_corpse_stamps['fighter'].death_event_id
    _offer(host)
    assert _diamond(host.state.party.records['cleric']) == 2
    _accept(host)
    game = host._work.game
    assert game.units['fighter'].hp == 1 and not game.units['fighter'].dead
    assert game.units['cleric'].spell_slots_3 == slots-1
    assert _diamond(host.state.party.records['cleric']) == 1
    assert [item.model_dump() for item in host.state.party.records['cleric'].carried
            if item.id != 'diamond_300gp'] == before
    assert any(item.id == 'string' and item.qty == 0 for item in game._revival_records['cleric'].carried)
    assert host.rng_state() == rng and host.state.elapsed_rounds == 100
    assert len(host._work.revival_debit_acknowledgements) == 1
    assert next(iter(host._work.revival_debit_acknowledgements.values())).death_event_id == death
    from game_c5_revivify_inventory_delta import revival_dispatch, reconcile_revival_debits
    with revival_dispatch(host._work, host.program, game):
        reconcile_revival_debits(game)
        reconcile_revival_debits(game)
    assert _diamond(host.state.party.records['cleric']) == 1


@pytest.mark.parametrize('fault', ['too_high', 'max_zero', 'wrong_rng', 'wrong_ack', 'stale_consent'])
def test_actual_refused_consent_preserves_published_bytes_resources_rng_and_clock(fault):
    host = _combat(max_zero=fault == 'max_zero')
    if fault == 'max_zero':
        before = _snapshot(host)
        with pytest.raises(ValueError):
            _offer(host)
        assert _snapshot(host) == before
        return
    _offer(host)
    if fault == 'too_high':
        host._work.game.units['fighter'].flight_altitude_feet = 15
    elif fault == 'wrong_rng':
        host._work.game.rng = random.Random(1)
    elif fault == 'wrong_ack':
        host._work.revival_debit_acknowledgements['forged'] = False
    elif fault == 'stale_consent':
        from runtime_ids import new_id
        old = host._work.game._decision_data['attempt']
        host._work.game._decision_data['attempt'] = old.model_copy(update={'death_event_id':new_id()})
    before = _snapshot(host)
    with pytest.raises(ValueError):
        _accept(host)
    assert _snapshot(host) == before


def _settle(host):
    from models import SettleCombatAction
    while host._work.game._pending is not None:
        host.combat(SettleCombatAction(), expected_revision=host.state.revision)


def _search_after_return(host):
    from models import SearchAction
    game = host._work.game
    game.selected_unit_id = 'fighter'
    game.units['fighter'].action_available = True
    game.units['fighter'].feature_uses['second_wind'] = 1
    game.units['enemy'].conditions.append('hidden')
    game.units['enemy'].stealth_dc = 100
    host.combat(SearchAction(unit_id='fighter'), expected_revision=host.state.revision)
    assert host._work.game._tactical_resume is not None
    assert host._work.game.pending_decision.label == 'Tactical Mind'


@pytest.mark.parametrize('corrupt', [False, True])
def test_actual_optional_check_replay_after_paid_cast_never_redebits_copied_record(corrupt):
    host = _combat()
    _offer(host)
    _accept(host)
    _settle(host)
    assert not host._work.revival_replay_baselines and not host._work.revival_replay_proofs
    _search_after_return(host)
    game = host._work.game
    assert len(host._work.revival_replay_baselines) == len(host._work.revival_replay_proofs) == 1
    assert _diamond(host.state.party.records['cleric']) == 1
    if corrupt:
        game._tactical_resume['baseline']['rng'].seed(919)
        before = _snapshot(host)
        with pytest.raises(ValueError, match='genuine_revival_replay_baseline_required'):
            host.combat(DecideAction(decision_id=game.pending_decision.id, option_id='skip'),
                        expected_revision=host.state.revision)
        assert _snapshot(host) == before
    else:
        host.combat(DecideAction(decision_id=game.pending_decision.id, option_id='skip'),
                    expected_revision=host.state.revision)
        game = host._work.game
        assert game.rng is host._work.rng
        assert game._native_corpse_stamps is host._work.state.native_corpse_stamps
        assert _diamond(host.state.party.records['cleric']) == 1
        assert _diamond(game._revival_records['cleric']) == 1
        assert len(host._work.revival_debit_acknowledgements) == 1
        assert not host._work.revival_replay_baselines and not host._work.revival_replay_proofs


@pytest.mark.parametrize('fault',['excluded_unit','storage_extra','object_hp','web_owner','context','effect'])
def test_actual_pending_replay_rejects_changed_source_owner_and_excluded_storage(fault):
    from dataclasses import replace
    host = _combat(authored=True)
    _offer(host)
    _accept(host)
    _settle(host)
    _search_after_return(host)
    game = host._work.game
    baseline = game._tactical_resume['baseline']
    if fault == 'excluded_unit':
        baseline['units']['cleric'].species_id = 'changed-diagnostic-source'
        unchanged = lambda: baseline['units']['cleric'].species_id == 'changed-diagnostic-source'
    elif fault == 'storage_extra':
        baseline['units']['cleric'].__dict__['unreviewed_diagnostic_extra'] = True
        unchanged = lambda: baseline['units']['cleric'].__dict__['unreviewed_diagnostic_extra'] is True
    elif fault == 'object_hp':
        owner = baseline['_authored_object_owner'].state
        original = owner.authored_objects['object.cabinet']
        owner.authored_objects['object.cabinet'] = original.model_copy(update={'hp':original.hp-1})
        unchanged = lambda: owner.authored_objects['object.cabinet'].hp == original.hp-1
    elif fault == 'web_owner':
        context = baseline['_monster_web_context']
        baseline['_monster_web_context'] = replace(context,elapsed=context.elapsed+1)
        unchanged = lambda: baseline['_monster_web_context'].elapsed == context.elapsed+1
    elif fault == 'context':
        context = baseline['botanical_context']
        baseline['botanical_context'] = context.model_copy(update={'encounter_id':'changed-diagnostic-encounter'})
        unchanged = lambda: baseline['botanical_context'].encounter_id == 'changed-diagnostic-encounter'
    else:
        baseline['units']['fighter'].conditions.append('poisoned')
        unchanged = lambda: 'poisoned' in baseline['units']['fighter'].conditions
    before, published = _snapshot(host), host._work
    with pytest.raises(ValueError,match='(genuine_revival_replay_baseline_required|checked_revival_replay_model_storage_required)'):
        host.combat(DecideAction(decision_id=game.pending_decision.id,option_id='skip'),
                    expected_revision=host.state.revision)
    assert host._work is published and _snapshot(host) == before and unchanged()


@pytest.mark.parametrize('exception', [False, True])
def test_actual_object_mutation_before_optional_await_or_exception_restores_same_work_owner(exception,monkeypatch):
    """Instrument genuine common damage, then actual Search/optional resolver."""
    from game import GameSession
    from models import SearchAction
    host = _combat(authored=True)
    _offer(host)
    _accept(host)
    _settle(host)
    game = host._work.game
    game.selected_unit_id = 'fighter'
    game.units['fighter'].action_available = True
    game.units['fighter'].feature_uses['second_wind'] = 1
    game.units['enemy'].conditions.append('hidden')
    game.units['enemy'].stealth_dc = 100
    hp = host.state.authored_objects['object.cabinet'].hp
    source_search = GameSession._search
    def before_real_check(actual_game,unit_id,**kwargs):
        from srd.dice import Dice
        actual_game._hurt(actual_game.units['object.cabinet'],1,Dice(actual_game.rng),damage_type='fire')
        if exception:
            raise ValueError('Diagnostic real post-damage exception')
        return source_search(actual_game,unit_id,**kwargs)
    monkeypatch.setattr(GameSession,'_search',before_real_check)
    before = _snapshot(host)
    published = host._work
    if exception:
        with pytest.raises(ValueError,match='Diagnostic real post-damage exception'):
            host.combat(SearchAction(unit_id='fighter'),expected_revision=host.state.revision)
        assert host._work is published and _snapshot(host) == before
    else:
        host.combat(SearchAction(unit_id='fighter'),expected_revision=host.state.revision)
        game = host._work.game
        assert game.pending_decision.label == 'Tactical Mind'
        assert host.state.authored_objects['object.cabinet'].hp == hp
        assert game.units['object.cabinet'].hp == hp
        assert host.rng_state() == before[1]
        assert host._work.revival_debit_acknowledgements == before[2]
        assert _diamond(host.state.party.records['cleric']) == 1
        owner = host._work.state
        host.combat(DecideAction(decision_id=game.pending_decision.id,option_id='skip'),
                    expected_revision=host.state.revision)
        assert host._work.state is not owner  # Outer speculative transaction copy.
        assert host.state.authored_objects['object.cabinet'].hp == hp-1
        assert host._work.game._object_owner().state is host._work.state
        assert host._work.game.rng is host._work.rng
        assert _diamond(host.state.party.records['cleric']) == 1


def _campaign(tmp_path):
    from adventure.campaign_store import CampaignStore
    from adventure.district_state import Party
    from campaign_packages import package
    from campaign_player import PlayerCampaignSession
    from srd.character import finalize_character, unit_from_character
    records = {key: finalize_character(CharacterDraft(name=key, species_id='human',
        background_id='soldier', class_id=key), character_id=key) for key in ('fighter','cleric')}
    units = {key: unit_from_character(record, (5 if key=='cleric' else 6,5), 'N', unit_id=key)
             for key, record in records.items()}
    _level_five(records, units)
    ir, catalog, bindings, _ = package()
    return PlayerCampaignSession.create(CampaignStore(tmp_path), ir,
        Party(records=records, units=units,currency_gp=sum(row.gold_gp for row in records.values())),
        catalog=catalog, bindings=bindings, rng=random.Random(32))


def _quiet_death(session):
    from adventure import district_services
    from srd.dice import Dice
    def mutate(work):
        game = district_services._simulation(work.state,work.rng)
        target = game.units['fighter']
        game._hurt(target,target.hp+target.hp_max,Dice(work.rng),damage_type='force')
        work.state.party.records['fighter'].hp = target.hp
    session._transaction(session.state.revision, mutate)


def _quiet_request(session, operation='offer', attempt_id=None):
    from campaign_api_models import IntentRequest
    return IntentRequest.model_validate(dict(revision=session.state.revision,
        intent=dict(type='revivify',hero='cleric',target='fighter',operation=operation,attempt_id=attempt_id)))


def _quiet_dispatch(session, operation='offer', attempt_id=None):
    from campaign_api import dispatch
    from campaign_manual_saves import record_event
    record_event(session,_quiet_request(session,operation,attempt_id),dispatch)


def test_actual_quiet_consent_sql_cas_rollback_then_one_paid_round_and_restart(tmp_path,monkeypatch):
    from adventure.campaign_store import CampaignStore, CampaignConflict
    from campaign_packages import package
    from campaign_player import PlayerCampaignSession
    session = _campaign(tmp_path)
    _quiet_death(session)
    _quiet_dispatch(session)
    attempt = session._work.revival_game._decision_data['attempt']
    before = _snapshot(session)
    record = session.saved_record()
    put = session._store.put
    def refuse(*args,**kwargs):
        raise CampaignConflict('Diagnostic genuine SQL/CAS rejection')
    monkeypatch.setattr(session._store,'put',refuse)
    with pytest.raises(CampaignConflict):
        _quiet_dispatch(session,'accept',attempt.attempt_id)
    assert _snapshot(session) == before and CampaignStore(tmp_path).get(session.instance_id) == record
    monkeypatch.setattr(session._store,'put',put)
    _quiet_dispatch(session,'accept',attempt.attempt_id)
    assert session.state.party.units['fighter'].hp == 1
    assert 'prone' in session.state.party.units['fighter'].conditions
    assert _diamond(session.state.party.records['cleric']) == 1
    assert session.state.elapsed_rounds == before[0]['elapsed_rounds']+1
    ir,catalog,bindings,_ = package()
    resumed = PlayerCampaignSession.resume(CampaignStore(tmp_path),session.instance_id,ir,catalog=catalog,bindings=bindings)
    assert resumed.state == session.state and resumed.rng_state() == session.rng_state()


def test_actual_pending_named_save_replay_and_schema6_quiet_digest_load(tmp_path):
    from adventure.campaign_store import CampaignStore
    from campaign_api import dispatch
    from adventure.campaign_state import RandomState
    from campaign_manual_saves import _canonical, digest, load, ManualStore, SaveRequest, write
    session = _campaign(tmp_path)
    # A historical quiet v6 digest has no native provenance to manufacture.
    quiet = write(session,SaveRequest(name='Diagnostic legacy quiet',revision=session.state.revision),tmp_path)
    stored = ManualStore(tmp_path).get(quiet.id)
    raw = stored.model_dump(mode='json')
    from adventure.campaign_state import SCHEMA13_STATE_DEFAULTS, SCHEMA15_STATE_DEFAULTS
    from models import SCHEMA12_RECORD_DEFAULTS, SCHEMA12_UNIT_DEFAULTS, SCHEMA14_UNIT_DEFAULTS, SCHEMA15_ITEM_STACK_DEFAULTS
    # A genuine historical v6 save predates Schema-12 level_choices metadata.
    for unit in session._work.state.party.units.values():
        unit.level_choices = {}
    raw['version'] = 6
    schema6_state = session.state.model_dump(mode='python')
    schema6_state.pop('native_corpse_stamps')
    assert schema6_state['scene_positions'] == {}
    assert schema6_state['native_scene_receipts'] == {}
    schema6_state.pop('scene_positions')
    schema6_state.pop('native_scene_receipts')
    for field in SCHEMA13_STATE_DEFAULTS:
        schema6_state.pop(field, None)
    for field in SCHEMA15_STATE_DEFAULTS:
        schema6_state.pop(field, None)
    for hero_row in schema6_state['party']['units'].values():
        for field in SCHEMA12_UNIT_DEFAULTS:
            hero_row.pop(field, None)
        for field in SCHEMA14_UNIT_DEFAULTS:
            hero_row.pop(field, None)
    for rec_row in schema6_state['party']['records'].values():
        for field in SCHEMA12_RECORD_DEFAULTS:
            rec_row.pop(field, None)
        for stack in rec_row.get('carried', ()):
            for field in SCHEMA15_ITEM_STACK_DEFAULTS:
                stack.pop(field, None)
    legacy_data = [schema6_state, RandomState.capture(session.rng_state()).model_dump(), None, None]
    raw['digest'] = hashlib.sha256(json.dumps(_canonical(legacy_data),sort_keys=True,
        separators=(',', ':')).encode()).hexdigest()
    assert digest(session,6) == raw['digest']
    raw['origin']['schema_version'] = 6
    raw['origin']['snapshot']['state'].pop('native_corpse_stamps')
    assert raw['origin']['snapshot']['state']['scene_positions'] == {}
    assert raw['origin']['snapshot']['state']['native_scene_receipts'] == {}
    raw['origin']['snapshot']['state'].pop('scene_positions')
    raw['origin']['snapshot']['state'].pop('native_scene_receipts')
    for field in SCHEMA13_STATE_DEFAULTS:
        raw['origin']['snapshot']['state'].pop(field, None)
    for field in SCHEMA15_STATE_DEFAULTS:
        raw['origin']['snapshot']['state'].pop(field, None)
    for hero_row in raw['origin']['snapshot']['state']['party']['units'].values():
        for field in SCHEMA12_UNIT_DEFAULTS:
            hero_row.pop(field, None)
        for field in SCHEMA14_UNIT_DEFAULTS:
            hero_row.pop(field, None)
    for rec_row in raw['origin']['snapshot']['state']['party']['records'].values():
        for field in SCHEMA12_RECORD_DEFAULTS:
            rec_row.pop(field, None)
        for stack in rec_row.get('carried', ()):
            for field in SCHEMA15_ITEM_STACK_DEFAULTS:
                stack.pop(field, None)
    from campaign_manual_saves import ManualSave
    ManualSave.model_validate(raw)
    # Exercise the real loader against the retained literal legacy document.
    source = ManualStore(tmp_path)
    literal = json.dumps(raw,sort_keys=True,separators=(',', ':'))
    with sqlite3.connect(source.path) as db:
        db.execute('UPDATE saves SET payload=? WHERE id=?',(literal,quiet.id))
    loaded = load(quiet.id,tmp_path,CampaignStore(tmp_path),dispatch)
    assert not loaded.state.native_corpse_stamps
    assert not loaded.state.scene_positions and not loaded.state.native_scene_receipts
    with sqlite3.connect(source.path) as db:
        assert db.execute('SELECT payload FROM saves WHERE id=?',(quiet.id,)).fetchone()[0] == literal
    _quiet_death(session)
    _quiet_dispatch(session)
    attempt = session._work.revival_game._decision_data['attempt']
    pending = write(session,SaveRequest(name='Diagnostic pending spirit',revision=session.state.revision),tmp_path)
    with sqlite3.connect(source.path) as db:
        unchanged = db.execute('SELECT payload FROM saves WHERE id=?',(pending.id,)).fetchone()[0]
    replayed = load(pending.id,tmp_path,CampaignStore(tmp_path),dispatch)
    assert replayed._work.revival_game._decision_data['attempt'] == attempt
    _quiet_dispatch(replayed,'accept',attempt.attempt_id)
    assert _diamond(replayed.state.party.records['cleric']) == 1
    assert replayed.state.party.units['fighter'].hp == 1
    with sqlite3.connect(source.path) as db:
        assert db.execute('SELECT payload FROM saves WHERE id=?',(pending.id,)).fetchone()[0] == unchanged
