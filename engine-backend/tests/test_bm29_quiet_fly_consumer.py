"""UNEXECUTED real campaign-dispatch quiet Fly definitions; no earned/UI claim.

Fly p133, Spellcasting p105, Concentration p179, rules/SRD_CC_v5.2.pdf;
see NOTICE. Initial L5/XP6500 builds are explicit diagnostics. Actual campaign
creation, first entry, casting, playback, Native time and store CAS are used.
"""
from copy import deepcopy
import random

import pytest

from adventure.campaign import CampaignSession
from adventure.campaign_store import CampaignStore, CampaignConflict
from adventure.district_progression import _sync_record
from srd.character import unit_from_character
from campaign_api import dispatch
from campaign_api_models import (IntentRequest, QuietCastBegin, QuietCastContinue,
    QuietCastFinish, QuietCastCancel)
from models import CastAction, SettleCombatAction
from srd.metamagic import COSTS
from test_bm29_foreign_fog_readers import fog_session
from test_candidate import catalog


def campaign(tmp_path, modifier=None):
    source=fog_session(gallery=True)
    # Mirror the actual initial build with the same canonical helper as
    # advancement. In particular Draconic HP already present in the Unit
    # must carry its stored marker; reconstruction must not grant it again.
    for unit in source._work.state.party.units.values():
        _sync_record(source._work.state,unit)
    records=deepcopy(list(source.state.party.records.values()))
    for record in records:
        record.xp=6500  # Synthetic initial threshold, not a reward/advancement claim.
        if record.class_id=='sorcerer' and modifier:
            record.metamagic_choices=[modifier, 'extended' if modifier!='extended' else 'twinned']
    for record in records:
        canonical=unit_from_character(record,(0,0),'N')
        assert (canonical.hp,canonical.hp_max,canonical.draconic_hp_levels)==(
            record.hp,record.hp_max,record.draconic_hp_levels)
    store=CampaignStore(tmp_path/'campaigns')
    session=CampaignSession.create(store,source.ir,records,catalog=catalog(),rng=random.Random(27))
    session.execute('accept',expected_revision=session.state.revision)
    session.travel('door',expected_revision=session.state.revision)
    assert type(session) is CampaignSession
    assert session.state.mode=='explore' and session._work.game is None
    assert session.state.party.units['sorcerer'].class_level==5
    assert session.state.party.units['sorcerer'].spell_slots_3==2
    return session,store


def send(session, intent):
    dispatch(session,IntentRequest(revision=session.state.revision,intent=intent))


def begin(session):
    send(session,QuietCastBegin(type='quiet_cast_begin',hero='sorcerer'))
    return session.quiet_cast_view()


def step(session, action):
    view=session.quiet_cast_view()
    send(session,QuietCastContinue(type='quiet_cast_continue',transaction_id=view.transaction_id,
        round_revision=view.round_revision,action=action,
        playback_id=view.game.playback.id if view.game.playback else None,
        playback_epoch=view.game.playback_epoch))
    return session.quiet_cast_view()


def finish(session):
    for _ in range(16):
        view=session.quiet_cast_view()
        if view.can_finish:
            request=QuietCastFinish(type='quiet_cast_finish',transaction_id=view.transaction_id,
                round_revision=view.round_revision)
            send(session,request)
            return request
        assert view.game.playback is not None and view.game.pending_decision is None
        step(session,SettleCombatAction())
    raise AssertionError('actual Fly playback did not drain')


def test_actual_campaign_preview_cancel_and_stale_cancel_do_not_spend(tmp_path):
    session,_=campaign(tmp_path)
    before,rng=session.state,session._work.rng.getstate()
    saved=session.saved_record()
    view=begin(session)
    assert view.can_cancel and not view.can_finish
    assert view.game.reachable_tiles==[] and view.game.flight_moves==[] and view.game.move_info is None
    assert any(row.id=='fly' for row in view.game.combat_actions)
    pending=session._pending_quiet_cast
    with pytest.raises(ValueError,match='Choose this Metamagic option'):
        step(session,CastAction(unit_id='sorcerer',ability_id='metamagic_transmuted'))
    assert session._pending_quiet_cast is pending
    assert session.state==before and session._work.rng.getstate()==rng
    send(session,QuietCastCancel(type='quiet_cast_cancel',transaction_id=view.transaction_id,
        round_revision=view.round_revision))
    assert session.quiet_cast_view() is None and session.state==before
    assert session.saved_record()==saved and session._work.rng.getstate()==rng
    with pytest.raises(ValueError,match='stale_quiet_cast'):
        send(session,QuietCastCancel(type='quiet_cast_cancel',transaction_id=view.transaction_id,
            round_revision=view.round_revision))


@pytest.mark.parametrize('modifier',[None,'twinned','extended','distant','quickened'])
def test_real_quiet_fly_pays_once_retains_positions_and_ticks_one_native_round(tmp_path,modifier):
    session,store=campaign(tmp_path,modifier)
    before,rng=session.state,session._work.rng.getstate()
    poses=[(row.hero_id,row.x,row.y,row.absolute_feet,row.mode,row.object_support)
           for row in before.scene_positions['room'].heroes]
    before_points=before.party.units['sorcerer'].feature_uses.get('sorcery_points',0)
    begin(session)
    if modifier:
        step(session,CastAction(unit_id='sorcerer',ability_id='metamagic_'+modifier))
    targets=['fighter','cleric'] if modifier=='twinned' else ['fighter']
    paid=step(session,CastAction(unit_id='sorcerer',ability_id='fly',slot_level=3,
        target_ids=targets,confirm=True))
    staged=session._pending_quiet_cast
    assert staged.owner.work is staged.work and staged.owner.game is staged.work.game
    assert all(staged.work.game.units[key] is unit for key,unit in staged.work.state.party.units.items())
    assert staged.work.game._spell_slot_turn.paid_casts=={'sorcerer':3}
    assert staged.work.state.party.units['sorcerer'].spell_slots_3==1
    assert not paid.can_cancel and session.state==before
    with pytest.raises(ValueError,match='paid_quiet_cast_requires_finish'):
        send(session,QuietCastCancel(type='quiet_cast_cancel',transaction_id=paid.transaction_id,
            round_revision=paid.round_revision))
    request=finish(session)
    state=session.state
    caster=state.party.units['sorcerer']
    assert state.revision==before.revision+1 and state.elapsed_rounds==before.elapsed_rounds+1
    assert caster.spell_slots_3==1 and caster.concentrating_ability=='fly'
    assert caster.concentration_rounds_left==(199 if modifier=='extended' else 99)
    assert caster.feature_uses.get('sorcery_points',0)==before_points-(COSTS[modifier] if modifier else 0)
    assert [(row.hero_id,row.x,row.y,row.absolute_feet,row.mode,row.object_support)
            for row in state.scene_positions['room'].heroes]==poses
    assert all(state.party.units[key].movement_mode=='ground' for key in targets)
    assert session._work.game is None and session.quiet_cast_view() is None
    assert session._work.rng.getstate()==rng
    assert store.get(session.instance_id).snapshot.state==state
    resumed=CampaignSession.resume(store,session.instance_id,session.ir,catalog=catalog())
    assert resumed.state==state and resumed._work.rng.getstate()==rng
    with pytest.raises(ValueError,match='stale_quiet_cast'):
        send(session,request)
    assert session.state==state


def test_two_real_quiet_rounds_never_refill_slots_and_refusals_keep_prior_stage(tmp_path):
    session,_=campaign(tmp_path)
    clock=session.state.elapsed_rounds
    for remaining in (1,0):
        view=begin(session)
        before=session.state
        with pytest.raises(ValueError):
            step(session,CastAction(unit_id='sorcerer',ability_id='fly',slot_level=2,
                target_ids=['fighter'],confirm=True))
        assert session.quiet_cast_view().round_revision==view.round_revision and session.state==before
        step(session,CastAction(unit_id='sorcerer',ability_id='fly',slot_level=3,
            target_ids=['fighter'],confirm=True))
        finish(session)
        assert session.state.party.units['sorcerer'].spell_slots_3==remaining
    assert session.state.elapsed_rounds==clock+2
    before=session.state
    with pytest.raises(ValueError):
        begin(session)
    assert session.state==before and session.quiet_cast_view() is None


def test_actual_second_store_owner_blocks_staged_quiet_cast_before_mutation(tmp_path):
    session,store=campaign(tmp_path)
    view=begin(session)
    pending=session._pending_quiet_cast
    other=CampaignSession.resume(store,session.instance_id,session.ir,catalog=catalog())
    # Genuine second store/CAS writer; no quest/resource outcome is claimed.
    other._transaction(other.state.revision,lambda work:None)
    stored=store.get(session.instance_id)
    with pytest.raises(CampaignConflict):
        send(session,QuietCastCancel(type='quiet_cast_cancel',transaction_id=view.transaction_id,
            round_revision=view.round_revision))
    assert session._pending_quiet_cast is pending and store.get(session.instance_id)==stored


def test_duplicate_public_confirmation_cannot_pay_twice_or_change_prior_work(tmp_path):
    session,_=campaign(tmp_path)
    view=begin(session)
    request=QuietCastContinue(type='quiet_cast_continue',transaction_id=view.transaction_id,
        round_revision=view.round_revision,action=CastAction(unit_id='sorcerer',
            ability_id='fly',target_ids=['fighter'],slot_level=3,confirm=True))
    send(session,request)
    pending=session._pending_quiet_cast
    points=pending.work.state.party.units['sorcerer'].spell_slots_3
    with pytest.raises(ValueError,match='stale_quiet_cast'):
        send(session,request)
    assert session._pending_quiet_cast is pending
    assert pending.work.state.party.units['sorcerer'].spell_slots_3==points==1
    finish(session)
    assert session.state.party.units['sorcerer'].spell_slots_3==1
