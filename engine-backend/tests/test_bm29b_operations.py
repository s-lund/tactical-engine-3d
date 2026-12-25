"""Synthetic diagnostic fixtures through actual six-operation transactions.

SRD_CC_v5.2.pdf: Rope p99, Spikes p100, Long Jump pp184-185,
Thief Second-Story Work and Fighter Tactical Mind. See NOTICE.
This is not generated G3, earned-quartet or player/visual acceptance.
"""
from copy import deepcopy
from pathlib import Path
import random

import pytest

import gear
from adventure import candidate_v6 as c
from adventure import district_services as services
from adventure import district_devices as devices
from adventure.botanical_operations import BotanicalOperations
from adventure.campaign import CampaignSession
from adventure.campaign_store import CampaignStore
from adventure.composition_current import Package, Program, compose
from adventure.district import DistrictSession, IntentError
from models import CharacterDraft, DroppedHeldItem, ItemStack, WeaponSet
from srd.character import finalize_character, unit_from_character
from test_bm26b_contract import cabinet_package, raw_package
from test_candidate import action, catalog, entity, text


def operation_action(key, op, *, where='hub', once=False, success=None, **arguments):
    raw = action(key, [], where=where, once=once)
    raw['resolution'] = dict(kind='hero_operation', operation=dict(op=op, **arguments),
        success=success or {}, failure={})
    return raw


def fixture(*, cabinet=False):
    raw = cabinet_package() if cabinet else raw_package()
    raw['locations'].append(entity('east', site='site', name=text(),
        description=dict(fallback=text('description')), lighting='bright', map_layer='exterior'))
    raw['routes'].append(entity('east.route', start='hub', end='east', outbound_label=text(),
        return_label=text(), kind='local', duration_rounds=10, requires=dict(op='always')))
    raw['personal_supplies'] = [entity('supply.rope', location='hub', item='rope',
        price_gp=1, weight_lb=5, quantity=1)]
    raw['authored_spans'] = [entity('span.probe', endpoints=['hub','room'],
        detour_locations=['hub','east'], gap_feet=5, runup_feet=10, drop_feet=2,
        scout_rounds=20, repair_rounds=100, preparation_rounds=100, detour_rounds=100,
        repair_dc=10, repair_ability='dexterity', repair_skill='sleight_of_hand',
        rope_item='rope', spikes_item='iron_spikes', spikes_consumed=2, initial_phase='prepared')]
    raw['facts'].append(entity('support', text=text('message')))
    raw['quests'].append(entity('repair.quest',title=text(),objective=text(),giver='giver',
        states=['active','done'],initial='active',terminal=['done'],required_success=['done']))
    raw['rewards'].append(entity('repair.access',quest='repair.quest',
        variants=[dict(id='repaired',quest_status='done',gp=0,party_xp=2400)]))
    raw['actions'].extend([
        operation_action('buy.rope','purchase_personal_supply',supply='supply.rope',hero='selected_living_hero'),
        operation_action('scout','scout_span',span='span.probe',hero='selected_living_hero',jump_mode='running',
            success=dict(effects=[dict(op='learn',fact='support')])),
        operation_action('repair','attempt_repair',span='span.probe',hero='selected_living_hero',
            success=dict(effects=[dict(op='learn',fact='support'),
                dict(op='transition_quest',quest='repair.quest',from_states=['active'],to_state='done'),
                dict(op='claim_reward',event='repair.access',variant='repaired')])),
        operation_action('prepare','prepare_repair_retry',span='span.probe',hero='selected_living_hero'),
        operation_action('detour','survey_detour',span='span.probe',once=True,
            success=dict(effects=[dict(op='learn',fact='support')])),
    ])
    if cabinet:
        raw['actions'].extend([
            action('combat.finish',[dict(op='resolve_encounter',encounter='encounter.probe',method='combat')],
                where='room',trigger='combat_resolved',encounter='encounter.probe'),
            action('combat.begin',[dict(op='start_encounter',encounter='encounter.probe')],
                where='room',confirmation=text('message')),
        ])
    return c.Candidate.model_validate(raw)


def records(*, rope=True, main='mace', off=None):
    result = []
    for key in ('hero','other'):
        record = finalize_character(CharacterDraft(name=key,species_id='human',
            background_id='soldier',class_id='fighter'),character_id=key)
        # Synthetic already-owned diagnostics. Actual operations never grant these.
        record.class_level=2
        for item,qty in [('mace',1),('club',2),('iron_spikes',4),('torch',1),('rope',int(rope))]:
            if qty: devices.add_stack(record,item,qty)
        gear.normalize(record)
        record.equipped.weapon_sets=[WeaponSet(main_hand=main,off_hand=off),WeaponSet()]
        record.equipped.active_set=0
        gear.validate(record)
        result.append(record)
    return result


def session(tmp_path=None, *, seed=1, cabinet=False, **record_kwargs):
    ir=fixture(cabinet=cabinet)
    if tmp_path is None:
        return DistrictSession(ir,records(**record_kwargs),catalog=catalog(),rng=random.Random(seed))
    return CampaignSession.create(CampaignStore(tmp_path),ir,records(**record_kwargs),
        catalog=catalog(),rng=random.Random(seed))


def perform(host, key, hero='hero', *, intent=None):
    return host.execute(key, expected_revision=host.state.revision,
        operation_intent=intent or c.HeroOperationIntent(hero_id=hero))


def unchanged(host,before,rng):
    assert host.state==before
    assert host.rng_state()==rng


def resume(host,tmp_path):
    return CampaignSession.resume(CampaignStore(tmp_path),host.instance_id,host.ir,catalog=host.catalog)


def test_actual_program_and_six_callable_handlers_are_bound_to_owned_definitions():
    ir=fixture()
    program=compose([Package.of(ir,catalog())])
    assert isinstance(program,Program)
    assert program.authored_spans==ir.authored_spans
    assert program.owner['span.probe']==ir.id
    handlers=BotanicalOperations(ir,program).handlers()
    assert set(handlers)=={'purchase_personal_supply','scout_span','attempt_repair',
        'prepare_repair_retry','survey_detour','unlock_container'}
    assert all(callable(value) for value in handlers.values())
    program.owner['span.probe']='foreign'
    with pytest.raises(ValueError,match='not_owned'):
        BotanicalOperations(ir,program)


def test_actual_purchase_charges_owned_gold_and_only_selected_personal_stack(tmp_path):
    host=session(tmp_path,rope=False)
    gold=host.state.party.currency_gp
    owners={key:record.gold_gp for key,record in host.state.party.records.items()}
    before_rng=host.rng_state()
    perform(host,'buy.rope')
    assert host.state.party.currency_gp==gold-1
    assert sum(record.gold_gp for record in host.state.party.records.values())==gold-1
    assert host.state.party.records['hero'].gold_gp==owners['hero']-1
    assert devices.count(host.state.party.records['hero'],'rope')==1
    assert devices.count(host.state.party.records['other'],'rope')==0
    assert host.state.elapsed_rounds==0 and host.rng_state()==before_rng
    host=resume(host,tmp_path)
    assert devices.count(host.state.party.records['hero'],'rope')==1
    perform(host,'buy.rope')
    assert devices.count(host.state.party.records['hero'],'rope')==2
    assert host.state.party.currency_gp==gold-2


@pytest.mark.parametrize('change', ['capacity','gold','dead','wrong_hero','malformed','client_id'])
def test_purchase_refusal_retains_state_rng_inventory_and_currency(change):
    host=session(rope=False)
    intent=c.HeroOperationIntent(hero_id='hero')
    if change=='capacity':
        devices.add_stack(host._work.state.party.records['hero'],'quarterstaff',100)
    elif change=='gold':
        for record in host._work.state.party.records.values():record.gold_gp=0
        host._work.state.party.currency_gp=0
    elif change=='dead':host._work.state.party.units['hero'].dead=True
    elif change=='wrong_hero':intent=c.HeroOperationIntent(hero_id='unknown')
    elif change=='malformed':intent=c.HeroOperationIntent(hero_id='hero',attack=c.UnarmedStrike(kind='unarmed'))
    elif change=='client_id':intent=c.HeroOperationIntent(hero_id='hero',transaction_id='client-invented')
    before,rng=deepcopy(host.state),host.rng_state()
    with pytest.raises(ValueError):perform(host,'buy.rope',intent=intent)
    unchanged(host,before,rng)


def test_paid_gold_weight_frees_exact_personal_capacity():
    host=session(rope=False)
    record=host._work.state.party.records['hero']
    # Synthetic boundary uses actual accepted gold/load/capacity authorities.
    record.strength=1
    record.carried=[ItemStack(id='mace',name='Mace',qty=1),ItemStack(id='club',name='Club',qty=2)]
    record.stash=[];record.gold_gp=101
    host._work.state.party.records['other'].gold_gp=0
    host._work.state.party.currency_gp=101
    before=services.source_load(host.state,host.program,'hero')
    assert before+5>gear.capacity(record)
    perform(host,'buy.rope')
    assert services.source_load(host.state,host.program,'hero')==gear.capacity(record)
    assert devices.count(host.state.party.records['hero'],'rope')==1


def test_scout_uses_actual_jump_elapsed_clock_and_never_splits_or_moves_party(tmp_path):
    host=session(tmp_path)
    before,rng=host.state,host.rng_state()
    perform(host,'scout')
    assert host.state.elapsed_rounds==20
    assert host.state.location==before.location
    assert host.state.visited_locations==before.visited_locations
    assert host.state.known_locations==before.known_locations
    assert host.state.party==before.party and host.rng_state()==rng
    assert 'support' in host.state.facts
    assert resume(host,tmp_path).state==host.state


@pytest.mark.parametrize('change',['speed0','distance'])
def test_scout_real_bounds_refuse_before_time(change):
    host=session()
    unit=host._work.state.party.units['hero']
    if change=='speed0':unit.conditions.append('restrained')
    else:unit.strength=4
    before,rng=host.state,host.rng_state()
    with pytest.raises(ValueError,match='long_jump'):perform(host,'scout')
    unchanged(host,before,rng)


@pytest.mark.parametrize('change',['scalar_main_drop','typed_main_drop','stale_main',
    'off_unprojected','typed_off_drop','stale_off','phantom_copy'])
def test_repair_requires_real_current_held_blunt_slot_and_personal_supplies(change):
    host=session(main='club' if change in {'typed_off_drop','stale_off','phantom_copy'} else 'mace',
        off='club' if change.startswith(('off_','typed_off','stale_off','phantom')) else None)
    unit=host._work.state.party.units['hero']
    if change=='scalar_main_drop':unit.dropped_weapon=True
    elif change=='typed_main_drop':unit.dropped_held_items=[DroppedHeldItem(item_id='mace',held_slot='main_hand')]
    elif change=='stale_main':unit.equipped_weapon_id='longsword'
    elif change=='off_unprojected':unit.dropped_weapon=True;unit.offhand_profile={}
    elif change=='typed_off_drop':
        unit.dropped_weapon=True
        unit.dropped_held_items=[DroppedHeldItem(item_id='club',held_slot='off_hand')]
    elif change=='stale_off':unit.dropped_weapon=True;unit.offhand_profile['equipped_weapon_id']='dagger'
    elif change=='phantom_copy':
        for stack in host._work.state.party.records['hero'].carried:
            if stack.id=='club':stack.qty=1
    before,rng=host.state,host.rng_state()
    with pytest.raises(ValueError):perform(host,'repair')
    unchanged(host,before,rng)


def test_repair_pending_actual_tactical_mind_has_no_cost_history_time_or_result(tmp_path):
    host=session(tmp_path,seed=1)
    before,rng=host.state,host.rng_state()
    result=perform(host,'repair')
    assert result.pending_check is not None and result.pending_check.kind=='tactical_mind'
    unchanged(host,before,rng)
    decision=result.pending_check
    settled=host.decide_check(decision.id,'use',expected_revision=host.state.revision)
    span=host.state.authored_spans['span.probe']
    assert span.phase=='repaired' and len(span.attempts)==1
    assert span.attempts[0].roll.d20==decision.d20
    assert span.attempts[0].roll.success and span.attempts[0].ended_round==100
    assert host.state.elapsed_rounds==100
    assert devices.count(host.state.party.records['hero'],'iron_spikes')==2
    assert devices.count(host.state.party.records['hero'],'rope')==1
    assert host.state.party.units['hero'].feature_uses['second_wind']==before.party.units['hero'].feature_uses['second_wind']-1
    assert host._work.operation_transaction_id is not None
    assert host.state.claimed_rewards['repair.access']=='repaired' and 'support' in host.state.facts
    assert sum(record.xp-before.party.records[key].xp for key,record in host.state.party.records.items())==2400
    assert resume(host,tmp_path).state==host.state
    committed,committed_rng=host.state,host.rng_state()
    with pytest.raises(ValueError):host.decide_check(decision.id,'use',expected_revision=host.state.revision)
    unchanged(host,committed,committed_rng)
    with pytest.raises(ValueError):perform(host,'repair')
    unchanged(host,committed,committed_rng)


def test_skipped_real_failure_requires_real_repreparation_and_retains_history(tmp_path):
    host=session(tmp_path,seed=1)
    pending=perform(host,'repair').pending_check
    host.decide_check(pending.id,'skip',expected_revision=host.state.revision)
    failed=host.state.authored_spans['span.probe']
    assert failed.phase=='needs_preparation' and failed.preparation_revision==0
    assert host.state.elapsed_rounds==100 and devices.count(host.state.party.records['hero'],'iron_spikes')==4
    host=resume(host,tmp_path)
    before,rng=host.state,host.rng_state()
    with pytest.raises(ValueError,match='prepared_revision'):perform(host,'repair')
    unchanged(host,before,rng)
    perform(host,'prepare')
    prepared=host.state.authored_spans['span.probe']
    assert prepared.phase=='prepared' and prepared.preparation_revision==1
    assert prepared.attempts==failed.attempts and host.state.elapsed_rounds==200
    assert devices.count(host.state.party.records['hero'],'iron_spikes')==4
    assert resume(host,tmp_path).state==host.state
    before,rng=host.state,host.rng_state()
    with pytest.raises(ValueError,match='failed_previous'):perform(host,'prepare')
    unchanged(host,before,rng)


def test_actual_detour_whole_party_once_settlement_and_no_travel():
    host=session()
    before=host.state
    perform(host,'detour',hero=None)
    assert host.state.elapsed_rounds==100 and 'support' in host.state.facts
    assert host.state.party==before.party and host.state.location==before.location
    assert host.state.visited_locations==before.visited_locations
    committed,rng=host.state,host.rng_state()
    with pytest.raises(ValueError):perform(host,'detour',hero=None)
    unchanged(host,committed,rng)


def test_actual_carried_key_light_and_optional_contents_persist_without_noise(tmp_path):
    host=session(tmp_path,cabinet=True)
    host.execute('accept',expected_revision=host.state.revision)
    host.travel('door',expected_revision=host.state.revision)
    host.execute('take.key',expected_revision=host.state.revision,hero='hero')
    # Synthetic held fuel fixture uses the real light/equipment projection.
    record=host._work.state.party.records['other']
    record.equipped.weapon_sets[0]=WeaponSet(main_hand='torch')
    record.light_state={'lit':'torch','fuel':{'torch':20}}
    gear.validate(record)
    gear.apply_stats(record,host._work.state.party.units['other'])
    from srd.carried_light import projection
    host._work.state.party.units['other'].carried_light=projection(record)
    before,rng=host.state,host.rng_state()
    perform(host,'unlock.cabinet')
    assert host.state.elapsed_rounds==before.elapsed_rounds+10
    assert host.state.containers['cabinet'].status=='open'
    assert host.state.containers['cabinet'].opened_by=='key'
    assert not host.state.containers['cabinet'].taken
    assert host.state.authored_objects['object.cabinet'].hp==10
    assert host.state.sources['cabinet.key_source']==before.sources['cabinet.key_source']
    assert host.state.encounters['encounter.probe']=='unresolved'
    assert host.state.party.records['other'].light_state['fuel']['torch']==10
    assert host.rng_state()==rng
    assert resume(host,tmp_path).state==host.state

def test_real_offhand_blunt_remains_usable_when_only_main_is_dropped():
    host=session(main='club',off='club',seed=5)
    host._work.state.party.units['hero'].dropped_weapon=True
    perform(host,'repair')
    assert host.state.authored_spans['span.probe'].phase=='repaired'
    assert devices.count(host.state.party.records['hero'],'iron_spikes')==2


@pytest.mark.parametrize('item,remaining', [('rope',0),('iron_spikes',1)])
def test_personal_missing_supplies_cannot_borrow_another_heros_materials(item,remaining):
    host=session(seed=5)
    record=host._work.state.party.records['hero']
    devices.remove_units(record,item,devices.count(record,item)-remaining)
    assert devices.count(host.state.party.records['other'],item)>remaining
    before,rng=host.state,host.rng_state()
    with pytest.raises(ValueError,match='personal_engineering'):perform(host,'repair')
    unchanged(host,before,rng)


def test_real_repair_clock_expires_carried_light_exactly_once(tmp_path):
    from srd.carried_light import projection
    host=session(tmp_path,seed=5)
    record=host._work.state.party.records['other']
    record.equipped.weapon_sets[0]=WeaponSet(main_hand='torch')
    record.light_state={'lit':'torch','fuel':{'torch':100}}
    gear.validate(record)
    gear.apply_stats(record,host._work.state.party.units['other'])
    host._work.state.party.units['other'].carried_light=projection(record)
    perform(host,'repair')
    assert host.state.elapsed_rounds==100
    record=host.state.party.records['other']
    assert record.light_state['fuel']['torch']==0 and 'lit' not in record.light_state
    assert devices.count(record,'torch')==0
    assert host.state.authored_spans['span.probe'].attempts[0].ended_round==100
    assert resume(host,tmp_path).state==host.state


@pytest.mark.parametrize('change',['foreign_owner','unheld_key','no_light','short_light'])
def test_key_owner_and_actual_fuel_refusal_is_atomic(change):
    from srd.carried_light import projection
    host=session(cabinet=True)
    host.execute('accept',expected_revision=host.state.revision)
    host.travel('door',expected_revision=host.state.revision)
    host.execute('take.key',expected_revision=host.state.revision,hero='hero')
    record=host._work.state.party.records['other']
    record.equipped.weapon_sets[0]=WeaponSet(main_hand='torch')
    record.light_state={'lit':'torch','fuel':{'torch':9 if change=='short_light' else 20}}
    gear.validate(record)
    gear.apply_stats(record,host._work.state.party.units['other'])
    host._work.state.party.units['other'].carried_light=projection(record)
    if change=='foreign_owner':host.transfer_source('cabinet.key_source','other',expected_revision=host.state.revision)
    elif change=='unheld_key':host.leave_source('cabinet.key_source',expected_revision=host.state.revision)
    elif change=='no_light':record.light_state.pop('lit')
    before,rng=host.state,host.rng_state()
    with pytest.raises(ValueError):perform(host,'unlock.cabinet')
    unchanged(host,before,rng)


def test_pinned_composed_program_counts_the_previous_packages_carried_source():
    from adventure import candidate as old
    from test_candidate import package as old_raw
    primary=old_raw()
    identifiers={primary['id'],*[row['id'] for table in ('sources','sites','assets','locations','routes',
        'actors','quests','flags','facts','items','item_sources','rewards','actions') for row in primary[table]]}
    text_names={asset.id for asset in catalog().assets}
    replacements={key:'prior.'+key for key in identifiers|text_names}
    def rename(value):
        if isinstance(value,list):return [rename(item) for item in value]
        if isinstance(value,dict):return {key:rename(item) for key,item in value.items()}
        return replacements.get(value,value) if isinstance(value,str) else value
    primary=rename(primary)
    primary['text_catalog']='prior_probe'
    primary=old.Candidate.model_validate(primary)
    prior_catalog=catalog()
    prior_catalog.id=primary.text_catalog
    for asset in prior_catalog.assets:
        asset.id=replacements[asset.id]
        asset.review.digest=prior_catalog.digest(asset)
    new=fixture().model_dump(mode='json')
    new['extends']=[dict(package=primary.id,package_version=primary.package_version,
        sites=['prior.site'],locations=[dict(id='prior.hub',site='prior.site',name=text('prior.label'))])]
    new['routes'].append(entity('joining.route',start='prior.hub',end='hub',outbound_label=text(),
        return_label=text(),kind='passage',duration_rounds=10,requires=dict(op='always')))
    ir=c.Candidate.model_validate(new)
    host=DistrictSession(primary,records(rope=False),catalog=prior_catalog,
        districts=[Package.of(ir,catalog())],rng=random.Random(5))
    host.execute('prior.accept',expected_revision=host.state.revision)
    host.travel('prior.door',expected_revision=host.state.revision)
    host.execute('prior.take',expected_revision=host.state.revision,hero='hero')
    host.travel('prior.door',expected_revision=host.state.revision)
    host.travel('joining.route',expected_revision=host.state.revision)
    record=host._work.state.party.records['hero']
    record.strength=1;record.carried=[ItemStack(id='mace',name='Mace'),ItemStack(id='club',name='Club')]
    record.stash=[];record.gold_gp=101
    host._work.state.party.records['other'].gold_gp=0
    host._work.state.party.currency_gp=101
    assert devices.carried_weight(record)+5<=gear.capacity(record)
    assert services.source_load(host.state,host.program,'hero')+5>gear.capacity(record)
    before,rng=host.state,host.rng_state()
    with pytest.raises(ValueError,match='no_personal_capacity'):perform(host,'buy.rope')
    unchanged(host,before,rng)


def test_refresh_and_other_pending_intents_cannot_reroll_or_publish_results():
    host=session(seed=1)
    before,rng=host.state,host.rng_state()
    pending=perform(host,'repair').pending_check
    for _ in range(3):
        assert host.view().pending_check==pending
        with pytest.raises(ValueError,match='pending_check'):perform(host,'repair')
        with pytest.raises(ValueError,match='pending_check'):perform(host,'buy.rope')
        unchanged(host,before,rng)
    assert not host.state.claimed_rewards and 'support' not in host.state.facts
    host.decide_check(pending.id,'skip',expected_revision=host.state.revision)
    assert host.state.authored_spans['span.probe'].attempts[0].roll.d20==pending.d20
    assert not host.state.claimed_rewards and 'support' not in host.state.facts


def test_actual_server_transaction_id_survives_optional_replay_and_is_not_durable(tmp_path):
    from uuid import UUID
    host=session(tmp_path,seed=1)
    seen=[]
    real=host._operation_handlers['repair']
    # Transparent diagnostic instrumentation calls the actual bound operation;
    # no outcome, RNG, resource or ID is supplied by this test wrapper.
    def observed(work,definition,intent):
        seen.append(work.operation_transaction_id)
        return real(work,definition,intent)
    host._operation_handlers['repair']=observed
    pending=perform(host,'repair').pending_check
    assert len(seen)==1 and str(UUID(seen[0]))==seen[0]
    assert host._work.operation_transaction_id is None
    host.decide_check(pending.id,'use',expected_revision=host.state.revision)
    assert seen==[seen[0],seen[0]]
    assert host._work.operation_transaction_id==seen[0]
    recovered=resume(host,tmp_path)
    assert recovered._work.operation_transaction_id is None
    assert recovered.state==host.state


def test_handlers_refuse_absent_server_id_before_any_mutation():
    host=session()
    before,rng=host.state,host.rng_state()
    definition=host.actions['buy.rope'].resolution
    real=host._operation_handlers['buy.rope']
    with pytest.raises(ValueError,match='server_operation_transaction'):
        real(host._work,definition,c.HeroOperationIntent(hero_id='hero'))
    unchanged(host,before,rng)
