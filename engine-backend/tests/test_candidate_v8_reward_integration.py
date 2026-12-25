"""Actual typed entry negatives/native legacy-noise diagnostic, no fake handler."""
import random

import pytest
from adventure.campaign import CampaignSession
from adventure.campaign_store import CampaignStore
from adventure.candidate_validation import CandidateError
from adventure.district import DistrictSession, IntentError
from models import ConfirmDeploymentAction, SettleCombatAction
from test_bm26b_contract import cabinet_package, raw_package
from test_bm29b_operations import records
from test_candidate import action, catalog, entity, text
from test_candidate_v8 import as_v8, validate


def payload(entry):
    raw = as_v8(cabinet_package() if entry == 'authored_damage' else raw_package(battle=True))
    raw['rewards'][-1]['variants'].extend([
        dict(id='peaceful', gp=0, party_xp=100), dict(id='combat', gp=0, party_xp=200)])
    raw['encounters'][0]['resolution_reward_variants'] = dict(peaceful='peaceful')
    raw['actions'].append(action('agreement', [dict(op='resolve_encounter', encounter='encounter.probe', method='peaceful')], where='room'))
    if entry == 'start':
        raw['actions'].append(action('battle.start', [dict(op='start_encounter', encounter='encounter.probe')], where='room', confirmation=text('message')))
    elif entry == 'legacy_noise':
        raw['encounters'][0]['noise_locations'] = ['hub']
        raw['containers'] = [entity('box', location='hub', name=text(), requires_light=False,
            lock=dict(tool='thieves_tools', ability='dexterity', skill='sleight_of_hand', dc=15),
            force=dict(method='no_roll', noise=dict(encounter='encounter.probe', warning=text('message')),
                adaptation='Existing force no-roll diagnostic.'), contents=dict(gp=0, items=[]), contents_policy='take_action')]
        raw['actions'].append(action('box.force', [dict(op='force_container', container='box')]))
    else:
        row = action('cabinet.damage', [], where='room')
        row['resolution'] = dict(kind='hero_operation', operation=dict(op='damage_authored_object',
            object='object.cabinet', hero='selected_living_hero'), success={}, failure={})
        raw['actions'].append(row)
    return raw


@pytest.mark.parametrize('entry', ['start', 'legacy_noise', 'authored_damage'])
def test_nonempty_map_requires_combat_from_actual_typed_entry_without_callback_proxy(entry):
    raw = payload(entry)
    with pytest.raises(CandidateError, match='every declared resolution method'):
        validate(raw)
    raw['encounters'][0]['resolution_reward_variants'] = {}
    validate(raw)


def complete_package(entry):
    raw = payload(entry)
    raw['encounters'][0]['resolution_reward_variants']['combat'] = 'combat'
    raw['actions'].append(action('battle.finish', [dict(op='resolve_encounter', encounter='encounter.probe', method='combat')],
        where='room', trigger='combat_resolved', encounter='encounter.probe'))
    return validate(raw)


def test_actual_legacy_noise_entry_spends_no_reward_and_retains_pending_combat():
    ir = complete_package('legacy_noise')
    session = DistrictSession(ir, records(), catalog=catalog(), rng=random.Random(5))
    session.execute('box.force', confirmed=True, expected_revision=0)
    assert session.state.mode == 'combat' and session.state.location == 'hub'
    assert 'encounter_reward' not in session.state.claimed_rewards
    assert session._work.game.arena_encounter_id == 'encounter.probe'


@pytest.mark.parametrize('entry,location', [('start', 'room'), ('legacy_noise', 'hub')])
def test_actual_start_and_noise_callback_select_unequal_combat_variant_and_reload(tmp_path, entry, location):
    ir = complete_package(entry)
    session = CampaignSession.create(CampaignStore(tmp_path), ir, records(), catalog=catalog(), rng=random.Random(5))
    if entry == 'start':
        session.execute('accept', expected_revision=0)
        session.travel('door', expected_revision=session.state.revision)
        session.execute('battle.start', confirmed=True, expected_revision=session.state.revision)
    else:
        session.execute('box.force', confirmed=True, expected_revision=0)
    assert session.state.mode == 'combat' and session.state.location == location
    session.combat(ConfirmDeploymentAction(), expected_revision=session.state.revision)
    # Explicit terminal diagnostic; source-owned object damage remains Root's
    # separately integrated round consumer and is not simulated here.
    game = session._work.game
    game.units['enemy'].hp = 0
    game.units['enemy'].dead = True
    game._pending, game._playback_queue, game.initiative_ties = None, [], []
    game._check_combat_over()
    session.combat(SettleCombatAction(), expected_revision=session.state.revision)
    assert session.state.encounters['encounter.probe'] == 'combat'
    assert session.state.claimed_rewards['encounter_reward'] == 'combat'
    loaded = CampaignSession.resume(CampaignStore(tmp_path), session.instance_id, ir, catalog=catalog())
    assert loaded.state.claimed_rewards['encounter_reward'] == 'combat'
    assert loaded.state.location == location
    assert loaded.state.actor_outcomes['enemy'] == 'dead'


def test_missing_method_after_admission_refuses_atomically_in_actual_transaction():
    ir = complete_package('start')
    session = DistrictSession(ir, records(), catalog=catalog(), rng=random.Random(5))
    session.execute('accept', expected_revision=0)
    session.travel('door', expected_revision=session.state.revision)
    # Deliberate post-admission definition corruption probes the runtime defense;
    # static validation rejects this map before ordinary admission.
    session.encounters['encounter.probe'].resolution_reward_variants.pop('peaceful')
    before, rng = session.state, session.rng_state()
    with pytest.raises(IntentError, match='encounter_reward_method_missing'):
        session.execute('agreement', expected_revision=before.revision)
    assert session.state == before and session.rng_state() == rng
    assert 'encounter_reward' not in session.state.claimed_rewards
    assert 'agreement' not in session.state.used_actions
