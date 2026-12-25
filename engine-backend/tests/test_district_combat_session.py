"""BM05b backend integration, not picker/UI journeys or save/restart evidence.

Real fights use seeded engine actions and arbitrary generated fighter records.
Forced defeat and callback-failure probes are explicitly synthetic. Combat rules
remain in the engine; see rules/SRD_CC_v5.2.pdf and NOTICE.
"""
from pathlib import Path
import random

import pytest

from adventure import candidate as c
from adventure import district_combat
from adventure.district import DistrictSession, IntentError
from adventure.district_state import Party
from adventure.loader import load_candidate
from models import (AttackAction, CharacterDraft, ConfirmDeploymentAction,
                    DecideAction, EndTurnAction, InitiativeOrderAction, MoveAction,
                    SettleCombatAction, SettleMoveAction)
from srd.character import finalize_character, unit_from_character


ROOT = Path(__file__).resolve().parents[2]


def session_for(run=1):
    ir = load_candidate(ROOT / f'docs/adventures/blackmarsh/imports/v2/run-{run:02}/candidate.yaml')
    records = [finalize_character(CharacterDraft(name=f'Combat hero {i}', species_id='human',
                background_id='soldier', class_id='fighter'), character_id=f'combat-hero-{i}')
               for i in range(4)]
    units = [unit_from_character(r, (0, 0), 'N') for r in records]
    # Portable input deliberately starts injured/spent; this is not an earned
    # pre-adventure journey or proof of the accepted creator quartet.
    units[0].hp -= 3
    records[0].hp = units[0].hp
    units[0].feature_uses['second_wind'] = 0
    party = Party(records={r.id: r for r in records}, units={u.id: u for u in units},
                  currency_gp=sum(r.gold_gp for r in records))
    return DistrictSession(ir, party, rng=random.Random(7))


def choose(session, label, **kwargs):
    action = next(a for a in session.ir.actions if a.trigger == 'player'
                  and a.location == session.state.location
                  and a.label.text_id == 'bm.choice.' + label)
    return session.execute(action.id, expected_revision=session.state.revision, **kwargs)


def travel(session, destination):
    route = next(r for r in session.ir.routes
                 if {r.start, r.end} == {session.state.location, 'loc.bm.' + destination})
    return session.travel(route.id, expected_revision=session.state.revision)


def approach(session):
    travel(session, 'temple')
    choose(session, 'accept')
    travel(session, 'harbor')
    travel(session, 'landing')
    choose(session, 'exterior')
    assert session.state.mode == 'explore' and session.combat_state() is None


def combat_action(session, action):
    return session.combat(action, expected_revision=session.state.revision)


def drive(session, apply_action=None):
    """Only backend GameAction intents; no forced win, damage or positions."""
    apply_action = apply_action or (lambda action: combat_action(session, action))
    for _ in range(700):
        view = session.combat_state()
        if view is None:
            return
        if view.deployment_pending:
            action = ConfirmDeploymentAction()
        elif view.playback:
            action = SettleMoveAction() if view.playback.kind == 'move' else SettleCombatAction()
        elif view.pending_decision:
            action = DecideAction(decision_id=view.pending_decision.id, option_id='skip')
        elif view.initiative_ties:
            action = InitiativeOrderAction(unit_ids=view.initiative_ties[0])
        else:
            hero = next(u for u in view.units if u.id == view.active_unit_id)
            assert hero.controller == 'player'
            if view.attackable_unit_ids and hero.action_available:
                action = AttackAction(unit_id=hero.id, target_id=view.attackable_unit_ids[0].unit_id)
            elif hero.action_available and view.strike_tiles and hero.movement_remaining > 0:
                action = MoveAction(unit_id=hero.id, target=view.strike_tiles[0])
            elif view.reachable_tiles and hero.movement_remaining > 0:
                enemies = [u for u in view.units if u.controller == 'ai' and u.hp > 0 and not u.surrendered]
                distance = lambda p: min(max(abs(p.x-u.position.x), abs(p.y-u.position.y)) for u in enemies)
                tile = min(view.reachable_tiles, key=distance)
                action = (MoveAction(unit_id=hero.id, target=tile) if distance(tile) < distance(hero.position)
                          else EndTurnAction())
            else:
                action = EndTurnAction()
        apply_action(action)
    pytest.fail('Seeded district battle did not finish')


@pytest.mark.parametrize('run', range(1, 6))
def test_real_combat_route_claims_only_authored_reward_and_preserves_resources(run, monkeypatch):
    session = session_for(run)
    approach(session)
    checkpoint = session.state
    rng = session.rng_state()
    callback = next(a for a in session.ir.actions if a.trigger == 'combat_resolved')
    with pytest.raises(IntentError, match='engine_callback_only'):
        session.execute(callback.id, expected_revision=checkpoint.revision)
    with pytest.raises(IntentError, match='confirmation_required'):
        choose(session, 'attack')
    session.cancel(expected_revision=checkpoint.revision)
    assert session.state == checkpoint and session.rng_state() == rng
    captured = {}
    collect = district_combat.collect_aftermath

    def observe(ir, state, game, *, work=None):
        assert work is not None
        assert work.state is state and work.game is game
        captured['round'] = game.round_number
        captured['hp'] = {uid: game.units[uid].hp for uid in state.party.units}
        captured['spent'] = {uid: dict(game.units[uid].feature_uses) for uid in state.party.units}
        collect(ir, state, game, work=work)

    monkeypatch.setattr(district_combat, 'collect_aftermath', observe)
    choose(session, 'attack', confirmed=True)
    assert session.state.elapsed_rounds == checkpoint.elapsed_rounds
    assert session.rng_state() == rng  # Formation itself spends no hidden rolls.
    assert session.combat_state().deployment_pending
    with pytest.raises(IntentError):
        session.restore_precombat(expected_revision=session.state.revision)
    drive(session)
    after = session.state
    encounter = session.ir.encounters[0]
    assert after.mode == 'explore' and after.active_encounter is None
    assert after.encounters[encounter.id] == 'combat'
    assert after.claimed_rewards == {encounter.reward_event: encounter.reward_variant}
    assert [r.xp for r in after.party.records.values()] == [25] * 4
    assert after.party.currency_gp == checkpoint.party.currency_gp
    assert after.elapsed_rounds == checkpoint.elapsed_rounds + captured['round']
    assert {uid: u.hp for uid, u in after.party.units.items()} == captured['hp']
    assert after.party.units['combat-hero-0'].feature_uses['second_wind'] == 0
    assert after.salvage[encounter.id] == {'leather': 2, 'shortsword': 2}
    assert all(after.actor_outcomes[a.actor] == 'dead' for a in encounter.combatants)
    assert callback.id in after.used_actions
    assert any(m.text_id == 'bm.landing.combat_resolved' for m in after.messages)
    rng_after = session.rng_state()
    for retry in (lambda: choose(session, 'attack', confirmed=True),
                  lambda: session.execute(callback.id, expected_revision=after.revision),
                  lambda: session.restore_precombat(expected_revision=after.revision)):
        with pytest.raises(IntentError):
            retry()
        assert session.state == after and session.rng_state() == rng_after
    travel(session, 'tower')  # Declared callback, not arrival, unlocks this edge.


def test_synthetic_defeat_restores_whole_captured_state_and_rng_only_on_request():
    session = session_for()
    approach(session)
    before, rng = session.state, session.rng_state()
    choose(session, 'attack', confirmed=True)
    combat_action(session, ConfirmDeploymentAction())
    # Synthetic defeat boundary: force actual arena death flags, then ask the
    # engine to classify terminal state. This is not a played defeat journey.
    game = session._work.game
    for uid in before.party.units:
        game.units[uid].hp = 0
        game.units[uid].dead = True
        game.units[uid].feature_uses['second_wind'] = 0
    game._pending = None
    game._playback_queue = []
    game.initiative_ties = []
    game._check_combat_over()
    combat_action(session, SettleCombatAction())
    defeated = session.state
    assert defeated.mode == 'defeated'
    assert all(u.hp == 0 and u.dead for u in defeated.party.units.values())
    assert not defeated.claimed_rewards and not defeated.salvage
    assert defeated.encounters == before.encounters
    with pytest.raises(IntentError):
        choose(session, 'attack', confirmed=True)
    session.restore_precombat(expected_revision=defeated.revision)
    # Previous action messages are event-only and cleared before checkpoint
    # capture; every durable campaign/party field must still match exactly.
    expected = before.model_copy(update={'revision': defeated.revision + 1, 'messages': []})
    assert session.state == expected
    assert session.rng_state() == rng and session.combat_state() is None
    with pytest.raises(IntentError):
        session.restore_precombat(expected_revision=session.state.revision)


def test_synthetic_callback_failure_rolls_back_final_combat_action_and_retry_claims_once(monkeypatch):
    session = session_for()
    approach(session)
    choose(session, 'attack', confirmed=True)
    effects = session._effects
    failed = {}

    def fail_after_callback(work, result, hero):
        effects(work, result, hero)
        if any(isinstance(e, c.ResolveEncounter) and e.method == 'combat' for e in result.effects):
            # Failure happens AFTER speculative actor/loot/reward mutations.
            assert work.state.salvage and work.state.claimed_rewards
            raise RuntimeError('injected_after_combat_reward')

    monkeypatch.setattr(session, '_effects', fail_after_callback)

    def checked_action(action):
        before = session.state
        rng = session.rng_state()
        arena = session.combat_state().model_dump()
        try:
            combat_action(session, action)
        except RuntimeError:
            assert session.state == before
            assert session.rng_state() == rng
            assert session.combat_state().model_dump() == arena
            assert not session.state.salvage and not session.state.claimed_rewards
            failed['action'] = action
            raise

    with pytest.raises(RuntimeError, match='injected_after_combat_reward'):
        drive(session, checked_action)
    monkeypatch.setattr(session, '_effects', effects)
    combat_action(session, failed['action'])
    assert session.state.mode == 'explore'
    assert len(session.state.claimed_rewards) == 1
    assert [r.xp for r in session.state.party.records.values()] == [25] * 4
    assert session.state.salvage[session.ir.encounters[0].id] == {'leather': 2, 'shortsword': 2}
