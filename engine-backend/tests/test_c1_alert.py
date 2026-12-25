"""Feats → Alert, rules/SRD_CC_v5.2.pdf; see NOTICE."""
import pytest
from models import DecideAction, EndTurnAction
from test_initiative import arena


def test_alert_bonus_swap_and_stale_decision():
    game, a, b, _ = arena((18, 12, 9))
    a.origin_feat = 'alert'
    state = game._roll_initiative()
    assert game.initiative_counts[a.id] == 20
    assert game.active_unit_id is None and game.round_number == 0
    pending = state.pending_decision
    assert pending and [o.id for o in pending.options] == [b.id, 'skip']
    before = game.to_state().model_dump()
    with pytest.raises(ValueError, match='pending decision'):
        game.apply(EndTurnAction())
    with pytest.raises(ValueError, match='already been rolled'):
        game._roll_initiative()
    assert game.to_state().model_dump() == before
    action = DecideAction(decision_id=pending.id, option_id=b.id)
    game.apply(action)
    assert game.initiative_counts == {'a': 12, 'b': 20, 'c': 9}
    assert game.active_unit_id == b.id and game.round_number == 1
    with pytest.raises(ValueError, match='no longer pending'):
        game.apply(action)


def test_multiple_alerts_are_offered_once_and_skip_keeps_totals():
    game, a, b, _ = arena((18, 12, 9))
    a.origin_feat = b.level_four_feat = 'alert'
    first = game._roll_initiative().pending_decision
    second = game.apply(DecideAction(decision_id=first.id, option_id='skip')).pending_decision
    assert second.unit_id == b.id and second.id != first.id
    state = game.apply(DecideAction(decision_id=second.id, option_id='skip'))
    assert state.pending_decision is None and game.active_unit_id == a.id
    assert game.initiative_counts == {'a': 20, 'b': 14, 'c': 9}


def test_incapacitated_ally_cannot_swap_but_bonus_still_applies():
    game, a, b, _ = arena((18, 12, 9, 8))
    a.origin_feat = 'alert'
    b.conditions = ['petrified']
    game._roll_initiative()
    assert game.pending_decision is None
    assert game.initiative_counts[a.id] == 20


def test_level_four_alert_access_without_duplicate_origin():
    from adventure.level_choices import choices_for, apply_level_choices
    game, a, _, _ = arena()
    a.class_level = 3
    a.class_kit = 'fighter'
    apply_level_choices(a, 4, {'ability_score_improvement': ['Alert']})
    assert a.level_four_feat == 'alert'
    a.level_four_feat = ''
    a.origin_feat = 'alert'
    assert 'Alert' not in choices_for(a, 4)[0].options
