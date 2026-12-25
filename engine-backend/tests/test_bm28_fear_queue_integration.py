"""Real queue source loss and sight revalidation; SRD_CC_v5.2.pdf; NOTICE."""
from copy import deepcopy

from models import SettleMoveAction
from test_bm28_fear_consumers import arena, affect


def test_actual_fear_projection_is_a_spell_eligible_at_level_five():
    from srd.spell_access import eligible
    game, _, _ = arena()
    view, = [a for a in game.to_state().combat_actions if a.id == 'fear']
    assert (view.category, view.spell_level) == ('spell', 3)
    assert 'fear' not in eligible('sorcerer', 4)
    assert 'fear' in eligible('sorcerer', 5)


def test_retained_opportunity_losing_sight_neither_spends_nor_rolls():
    game, caster, target = arena()
    caster.position.y = target.position.y + 1
    target.conditions.append('blinded')
    before = deepcopy(game.rng._rolls)
    assert game._try_resolve_combat(target.id, caster.id, opportunity=True) is None
    assert target.reaction_available and game.rng._rolls == before


def test_source_loss_replans_remaining_movement_during_actual_enemy_queue():
    game, caster, target = arena()
    affect(game, caster, target)
    game.active_side, game.active_unit_id = 'enemy', target.id
    game.initiative_order = [caster.id, target.id]
    game.initiative_index = 1
    game.initiative_counts = {caster.id: 15, target.id: 10}
    game.initiative_rolls = {caster.id: [15], target.id: [10]}
    assert game._start_fear_turn(target)
    game._end_concentration(caster.id)
    # The already retained flight-away segment refuses after source loss.
    game.apply(SettleMoveAction())
    # Normal AI may spend its remaining movement with the already spent Dash.
    assert game._pending is not None and game._pending.kind == 'move'
    assert game._pending.path[-1][1] > target.position.y
    assert not target.action_available and target.bonus_available
    assert game.active_unit_id == target.id
