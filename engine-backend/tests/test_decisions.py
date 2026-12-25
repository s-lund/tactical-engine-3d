"""E4 accepted interaction contract; Lay On Hands, rules/SRD_CC_v5.2.pdf."""
import pytest
from models import CastAction, DecideAction, EndTurnAction, ArmAction
from test_l1_kits import _bare, _kit


def healing():
    game = _bare()
    hero = _kit('paladin', 'Paladin', 'fighter', 'paladin', (5, 5))
    hero.hp = 1
    game.units = {hero.id: hero}
    game.selected_unit_id = hero.id
    state = game.apply(CastAction(unit_id=hero.id, ability_id='lay_on_hands', target_id=hero.id))
    return game, hero, state.pending_decision


def test_pending_choice_is_readable_and_blocks_unrelated_actions():
    game, hero, choice = healing()
    assert choice and choice.allocations[0].maximum == 5
    before = game.to_state().model_dump()
    for action in (EndTurnAction(), ArmAction(unit_id=hero.id)):
        with pytest.raises(ValueError, match='pending decision'):
            game.apply(action)
        assert game.to_state().model_dump() == before
    assert hero.bonus_available and hero.feature_uses['lay_on_hands'] == 5


def test_allocations_validate_atomically_and_spend_exactly_once():
    game, hero, choice = healing()
    for allocation in ({}, {'wrong': 1}, {hero.id: 6}, {hero.id: 0}):
        with pytest.raises(ValueError):
            game.apply(DecideAction(decision_id=choice.id, option_id='use', allocations=allocation))
        assert hero.hp == 1 and hero.feature_uses['lay_on_hands'] == 5 and hero.bonus_available
    action = DecideAction(decision_id=choice.id, option_id='use', allocations={hero.id: 2})
    game.apply(action)
    assert hero.hp == 3 and hero.feature_uses['lay_on_hands'] == 3 and not hero.bonus_available
    with pytest.raises(ValueError, match='no longer pending'):
        game.apply(action)
    assert hero.hp == 3


def test_skip_preserves_resources_and_next_id_rejects_old_response():
    game, hero, choice = healing()
    game.apply(DecideAction(decision_id=choice.id, option_id='skip'))
    assert hero.hp == 1 and hero.bonus_available and game.pending_decision is None
    game.apply(CastAction(unit_id=hero.id, ability_id='lay_on_hands', target_id=hero.id))
    assert game.pending_decision.id != choice.id
    with pytest.raises(ValueError, match='no longer pending'):
        game.apply(DecideAction(decision_id=choice.id, option_id='skip'))


def test_interrupt_displacement_cancels_stale_queued_walk_without_spend():
    from game_playback import PendingMove
    from models import Vec3
    game,hero,choice=healing()
    original=hero.movement_remaining
    game._playback_queue=[PendingMove(unit_id=hero.id,path=[(5,5),(5,6)],facings=['S'])]
    hero.position=Vec3(x=4,y=5,z=0)
    game.apply(DecideAction(decision_id=choice.id,option_id='skip'))
    assert game._pending is None and hero.movement_remaining==original
    assert hero.position.x==4


def test_slow_interrupt_rechecks_remaining_walk_budget():
    from game_playback import PendingMove
    game,hero,choice=healing()
    game._playback_queue=[PendingMove(unit_id=hero.id,path=[(5,5),(5,6),(5,7),(5,8)],facings=['S']*3)]
    hero.movement_remaining=1
    state=game.apply(DecideAction(decision_id=choice.id,option_id='skip'))
    assert len(state.playback.path)==2
