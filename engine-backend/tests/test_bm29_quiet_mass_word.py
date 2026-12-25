"""Mass Healing Word p148 and Disciple of Life p39–40, rules/SRD_CC_v5.2.pdf.

The diagnostic L5 build uses the real measured Source, campaign intents,
Native clock and store. It is independent of the earned-player journey.
"""
import random

import pytest

from adventure.campaign import CampaignSession
from adventure.district import IntentError
from adventure.district_services import _sync_hp
from campaign_api_models import IntentRequest, QuietCastBegin, QuietCastCancel
from game_botanical_quiet import current_quiet_geometry_owner
from models import CastAction
from srd.abilities import spellcasting_modifier
from srd.dice import Dice
from srd.dying import mark_zero_hp
from test_bm29_quiet_fly_consumer import campaign, finish, send, step
from test_candidate import catalog


SPELL = 'mass_healing_word'


def begin(session):
    request = IntentRequest.model_validate({
        'revision': session.state.revision,
        'intent': {'type': 'quiet_cast_begin', 'hero': 'cleric', 'ability_id': SPELL},
    })
    send(session, request.intent)
    return session.quiet_cast_view()


def test_paid_mass_word_retains_one_roll_and_healed_native_through_restart(tmp_path):
    session, store = campaign(tmp_path)

    def wounds(work):
        game = current_quiet_geometry_owner(work, session.program).game
        fighter = game.units['fighter']
        fighter.hp = 0
        mark_zero_hp(fighter)
        fighter.stable = True
        fighter.recovery_rounds = 300
        game.units['enemy'].hp -= 2
        _sync_hp(work.state)

    # Set diagnostic injuries on the actual units in their real Source owner.
    session._transaction(session.state.revision, wounds)
    before, before_rng, before_save = session.state, session.rng_state(), session.saved_record()
    caster = before.party.units['cleric']
    assert caster.subclass == 'life_domain' and caster.spell_slots_3 == 2
    expected_rng = random.Random()
    expected_rng.setstate(before_rng)
    heal = Dice(expected_rng).roll(2, 4) + spellcasting_modifier(caster) + 5
    view = begin(session)
    assert view.ability_id == SPELL and view.game.cast_target_limit == 6 and view.can_cancel
    assert {'fighter', 'enemy', 'cleric'} <= {row.unit_id for row in view.game.attackable_unit_ids}
    pending = session._pending_quiet_cast
    with pytest.raises(ValueError, match='No selected creature'):
        step(session, CastAction(unit_id='cleric', ability_id=SPELL, slot_level=3,
                                 target_ids=['cleric'], confirm=True))
    assert session._pending_quiet_cast is pending
    assert pending.work.rng.getstate() == before_rng

    paid = step(session, CastAction(unit_id='cleric', ability_id=SPELL, slot_level=3,
                                   target_ids=['fighter', 'enemy', 'cleric'], confirm=True))
    assert not paid.can_finish and not paid.can_cancel
    assert paid.game.playback.ability_id == SPELL
    staged = session._pending_quiet_cast
    assert staged.native.work is staged.owner.work is staged.work
    assert staged.native.rng is staged.work.game.rng is staged.work.rng
    assert staged.work.rng.getstate() == expected_rng.getstate()
    assert staged.work.game._spell_slot_turn.paid_casts == {'cleric': 3}
    assert staged.work.state.party.units['cleric'].action_available
    assert not staged.work.state.party.units['cleric'].bonus_available
    assert staged.work.game.units['fighter'].hp == heal
    assert 'unconscious' not in staged.work.game.units['fighter'].conditions
    assert staged.work.game.units['enemy'].hp == staged.work.game.units['enemy'].hp_max
    assert session.state == before and session.saved_record() == before_save
    assert session.rng_state() == before_rng
    with pytest.raises(IntentError, match='paid_quiet_cast_requires_finish'):
        send(session, QuietCastCancel(type='quiet_cast_cancel', transaction_id=paid.transaction_id,
                                     round_revision=paid.round_revision))

    done = finish(session)
    state = session.state
    assert session._work.game is None and session.quiet_cast_view() is None
    assert state.elapsed_rounds == before.elapsed_rounds + 1
    assert state.revision == before.revision + 1
    assert state.party.units['cleric'].spell_slots_3 == caster.spell_slots_3 - 1
    assert state.party.units['fighter'].hp == state.party.records['fighter'].hp == heal
    enemy = next(unit for unit in state.native_scene_receipts['room'].units if unit.id == 'enemy')
    assert enemy.hp == enemy.hp_max
    assert session.rng_state() == expected_rng.getstate()
    assert store.get(session.instance_id).snapshot.state == state
    resumed = CampaignSession.resume(store, session.instance_id, session.ir, catalog=catalog())
    assert resumed.state == state and resumed.rng_state() == expected_rng.getstate()
    with pytest.raises(IntentError, match='stale_quiet_cast'):
        send(session, done)


def test_mass_word_refuses_whole_noop_without_pending_round_or_payment(tmp_path):
    session, _ = campaign(tmp_path)
    before, rng, work = session.state, session.rng_state(), session._work
    reason = session.quiet_cast_reason('cleric', SPELL)
    assert reason == 'No creature you can see within range can regain Hit Points.'
    with pytest.raises(ValueError, match='No creature you can see'):
        send(session, QuietCastBegin(type='quiet_cast_begin', hero='cleric', ability_id=SPELL))
    assert session._work is work and session.state == before and session.rng_state() == rng
    assert session.quiet_cast_view() is None
