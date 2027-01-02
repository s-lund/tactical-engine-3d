"""Paid casting on one turn, Spellcasting p105, rules/SRD_CC_v5.2.pdf.

See NOTICE. Synthetic diagnostic actors use normal GameSession/District Work
dispatch and actual turn boundaries; these are not earned-player evidence.
"""
from copy import deepcopy

import pytest

from game_spell_slot_turn import PAID_SPELL_SLOT_TURN_REASON, SpellSlotTurn
from models import (CastAction, EndTurnAction, SelectAction,
                    SettleCombatAction, SettleMoveAction, Vec3)
from srd.abilities import get_ability
from test_bm28_shared_casting import caster_game


def drain(game):
    for _ in range(50):
        state = game.to_state()
        if state.playback is None:
            assert game.pending_decision is None
            return
        game.apply(SettleMoveAction() if state.playback.kind == 'move'
                   else SettleCombatAction())
    raise AssertionError('Diagnostic playback did not finish.')


def values(game):
    rng = (list(game.rng._rolls) if hasattr(game.rng, '_rolls')
           else game.rng.getstate())
    return deepcopy(({key: unit.model_dump() for key, unit in game.units.items()},
        game._spell_slot_turn.model_dump(), game._attack_actions, rng,
        game._pending, game._playback_queue, game.pending_decision,
        game._decision_data, game.armed_action_id, game.selected_target_ids,
        getattr(game, 'cast_slot_level', None), game.combat_log))


def heal_game(*, kit='cleric', rolls=None):
    game, caster, target = caster_game('healing_word', kit=kit, rolls=rolls or [1] * 1000)
    caster.granted_abilities = ['healing_word', 'cure_wounds', 'fire_bolt']
    caster.hp, caster.hp_max = 10, 100
    target.position = Vec3(x=7, y=6)
    return game, caster, target


def heal(game, caster, spell='healing_word'):
    return game.apply(CastAction(unit_id=caster.id, ability_id=spell,
                                 target_id=caster.id))


@pytest.mark.parametrize('first', ['revivify', 'mass_healing_word'])
def test_actual_work_reviving_and_mass_word_cannot_both_pay_on_same_turn(first):
    from test_bm28_revivify_production_hooks import _combat, _offer, _accept, _snapshot
    host = _combat()
    caster = host._work.game.units['cleric']
    caster.hp = max(1, caster.hp_max - 10)
    word = CastAction(unit_id='cleric', ability_id='mass_healing_word',
                      target_ids=['cleric'], confirm=True)
    if first == 'revivify':
        _offer(host)
        _accept(host)
    else:
        host.combat(word, expected_revision=host.state.revision)
    while host._work.game.to_state().playback is not None:
        host.combat(SettleCombatAction(), expected_revision=host.state.revision)
    game = host._work.game
    assert game._spell_slot_turn.paid_casts == {'cleric': 3}
    assert game.units['cleric'].action_available == (first == 'mass_healing_word')
    assert game.units['cleric'].bonus_available == (first == 'revivify')
    before = deepcopy((_snapshot(host), values(game)))
    for _ in range(2):
        with pytest.raises(ValueError, match='spell slot to cast'):
            if first == 'revivify':
                host.combat(word, expected_revision=host.state.revision)
            else:
                _offer(host)
        # Includes published State/revision, HP, every slot, Action/Bonus,
        # diamonds/acknowledgements, pending decisions, RNG and the turn ledger.
        assert (_snapshot(host), values(host._work.game)) == before
    row = next(row for row in game.to_state().combat_actions
               if row.id == ('mass_healing_word' if first == 'revivify' else 'revivify'))
    assert not row.enabled and row.reason == PAID_SPELL_SLOT_TURN_REASON


@pytest.mark.parametrize('individual', [False, True])
def test_real_turn_boundary_resets_paid_casting_without_refilling_slots(individual):
    game, caster, target = heal_game()
    if individual:
        game.initiative_order = [caster.id, target.id]
        game.initiative_counts = {caster.id: 20, target.id: 10}
        game.initiative_rolls = {caster.id: [20], target.id: [10]}
        game.initiative_index, game.active_unit_id, game.round_number = 0, caster.id, 1
    heal(game, caster)
    drain(game)
    assert game._spell_slot_turn.paid_casts == {caster.id: 2}
    slots = caster.spell_slots_2
    before = values(game)
    with pytest.raises(ValueError, match='spell slot to cast'):
        heal(game, caster, 'cure_wounds')
    assert values(game) == before
    game.apply(EndTurnAction())
    drain(game)
    assert game.active_side == 'player' and not game._spell_slot_turn.paid_casts
    assert caster.spell_slots_2 == slots
    game.apply(SelectAction(unit_id=caster.id))
    heal(game, caster, 'cure_wounds')
    assert caster.spell_slots_2 == slots - 1


def test_paid_bonus_spell_allows_action_cantrip():
    game, caster, target = heal_game()
    heal(game, caster)
    drain(game)
    paid, slots = deepcopy(game._spell_slot_turn), caster.spell_slots_2
    game.apply(CastAction(unit_id=caster.id, ability_id='fire_bolt', target_id=target.id))
    assert game._spell_slot_turn == paid and caster.spell_slots_2 == slots
    assert not caster.action_available and not caster.bonus_available


@pytest.mark.parametrize('paid_first', [False, True])
def test_free_hunters_mark_and_paid_action_spell_share_a_turn(paid_first):
    game, caster, target = heal_game(kit='ranger')
    caster.granted_abilities.append('hunters_mark')
    caster.feature_uses['hunters_mark_free'] = 1
    free = CastAction(unit_id=caster.id, ability_id='hunters_mark', target_id=target.id)
    if paid_first:
        heal(game, caster, 'cure_wounds')
        drain(game)
        game.apply(free)
    else:
        game.apply(free)
        drain(game)
        assert not game._spell_slot_turn.paid_casts and caster.leveled_spell_this_turn
        heal(game, caster, 'cure_wounds')
    assert caster.feature_uses['hunters_mark_free'] == 0
    assert game._spell_slot_turn.paid_casts == {caster.id: 2}
    assert caster.spell_slots_2 == 2


@pytest.mark.parametrize('paid_first', [False, True])
def test_font_conversion_debits_a_slot_without_becoming_a_cast(paid_first):
    game, caster, _ = heal_game(kit='sorcerer')
    caster.granted_abilities.append('font_convert_slot_3')
    caster.feature_uses['sorcery_points'] = 0
    convert = CastAction(unit_id=caster.id, ability_id='font_convert_slot_3')
    if paid_first:
        heal(game, caster, 'cure_wounds')
        drain(game)
        game.apply(convert)
    else:
        game.apply(convert)
        drain(game)
        assert not game._spell_slot_turn.paid_casts and not caster.leveled_spell_this_turn
        heal(game, caster, 'cure_wounds')
    assert caster.feature_uses['sorcery_points'] == 3
    assert caster.spell_slots_3 == 1 and caster.spell_slots_2 == 2
    assert game._spell_slot_turn.paid_casts == {caster.id: 2}


def test_retained_spiritual_weapon_activation_after_paid_action_uses_no_slot():
    game, caster, target = heal_game()
    caster.granted_abilities.append('spiritual_weapon')
    # A retained casting from an earlier turn; this fixture does not grant a
    # second Action to create a second paid casting on the test turn.
    caster.concentrating_ability, caster.concentration_rounds_left = 'spiritual_weapon', 9
    caster.spiritual_weapon_x, caster.spiritual_weapon_y = 7, 7
    caster.spell_modifiers['spiritual_weapon'] = {'paid_rank': 2, 'effective_rank': 2}
    heal(game, caster, 'cure_wounds')
    drain(game)
    slots = caster.spell_slots_2
    game.apply(CastAction(unit_id=caster.id, ability_id='spiritual_weapon', target_id=target.id))
    assert caster.spell_slots_2 == slots
    assert game._spell_slot_turn.paid_casts == {caster.id: 2}
    assert not caster.bonus_available


@pytest.mark.parametrize('own_turn', [False, True])
def test_paid_shield_records_current_turn_and_own_turn_blocks_a_paid_action(own_turn):
    from test_c2_shield import encounter, decide
    game, caster, enemy = encounter([10] + [2] * 200)
    caster.granted_abilities.append('cure_wounds')
    caster.hp = 90
    if own_turn:
        game.active_side, game.selected_unit_id = 'player', caster.id
    game._queue_combat_intent(enemy.id, caster.id)
    assert game.pending_decision.label == 'Shield'
    decide(game, 'use_1')
    assert game._spell_slot_turn.paid_casts == {caster.id: 1}
    assert caster.leveled_spell_this_turn == own_turn
    if own_turn:
        drain(game)
        before = values(game)
        with pytest.raises(ValueError, match='spell slot to cast'):
            heal(game, caster, 'cure_wounds')
        assert values(game) == before
    else:
        # Finishing enemy playback starts the actual player-side turn.
        drain(game)
        assert not game._spell_slot_turn.paid_casts
        game.selected_unit_id = caster.id
        heal(game, caster, 'cure_wounds')
        assert game._spell_slot_turn.paid_casts == {caster.id: 1}


def test_shield_after_free_leveled_spell_is_legal_but_after_paid_cast_is_not():
    from test_c2_shield import decide
    game, caster, enemy = heal_game(kit='ranger', rolls=[10] + [2] * 200)
    caster.granted_abilities.extend(['shield', 'hunters_mark'])
    caster.feature_uses['hunters_mark_free'] = 1
    caster.armor_class, enemy.attack_bonus = 13, 20
    game.apply(CastAction(unit_id=caster.id, ability_id='hunters_mark', target_id=enemy.id))
    drain(game)
    assert caster.leveled_spell_this_turn and not game._spell_slot_turn.paid_casts
    game._queue_combat_intent(enemy.id, caster.id)
    assert game.pending_decision.label == 'Shield'
    decide(game, 'use_2')
    assert game._spell_slot_turn.paid_casts == {caster.id: 2}
    # The paid cast uses four d4s; the next actual incoming attack is a hit,
    # rather than a natural-1 miss that cannot trigger Shield in any case.
    game, caster, enemy = heal_game(rolls=[1] * 4 + [10] + [2] * 200)
    caster.armor_class, enemy.attack_bonus = 13, 20
    caster.granted_abilities.append('shield')
    heal(game, caster)
    drain(game)
    assert caster.reaction_available and game._shield_slots(caster) == []
    hp, slots = caster.hp, caster.spell_slots_2
    game._queue_combat_intent(enemy.id, caster.id)
    assert game.pending_decision is None and caster.hp < hp
    assert caster.spell_slots_2 == slots and caster.reaction_available


def test_quickened_broader_level_restriction_survives_free_cast():
    # Quickened Spell p67, rules/SRD_CC_v5.2.pdf applies even without a slot.
    game, caster, target = heal_game(kit='sorcerer')
    caster.granted_abilities.append('hunters_mark')
    caster.feature_uses.update(hunters_mark_free=1, sorcery_points=5)
    caster.metamagic_choices = ['quickened']
    game.apply(CastAction(unit_id=caster.id, ability_id='hunters_mark', target_id=target.id))
    drain(game)
    before = values(game)
    with pytest.raises(ValueError, match='leveled spell'):
        game.apply(CastAction(unit_id=caster.id, ability_id='metamagic_quickened'))
    assert values(game) == before and not game._spell_slot_turn.paid_casts


def test_actual_optional_replay_and_deepcopy_restore_full_ledger():
    from tactical_checks import _restore
    game, caster, _ = heal_game()
    heal(game, caster)
    drain(game)
    saved = deepcopy(game.__dict__)
    clone = deepcopy(game)
    clone._spell_slot_turn.reset()
    assert game._spell_slot_turn.paid_casts == {caster.id: 2}
    _restore(clone, saved)
    assert clone._spell_slot_turn == game._spell_slot_turn
    assert clone._spell_slot_turn is not game._spell_slot_turn
    before = values(clone)
    with pytest.raises(ValueError, match='spell slot to cast'):
        heal(clone, clone.units[caster.id], 'cure_wounds')
    assert values(clone) == before
    game.clear_arena()
    assert not game._spell_slot_turn.paid_casts


def test_actual_work_publication_failure_does_not_publish_paid_ledger(monkeypatch):
    from test_bm28_revivify_production_hooks import _combat, _offer, _accept, _snapshot
    host = _combat()
    _offer(host)
    before = deepcopy((_snapshot(host), values(host._work.game)))
    def fail(work):
        assert work.game._spell_slot_turn.paid_casts == {'cleric': 3}
        raise OSError('Diagnostic publication failure')
    monkeypatch.setattr(host, '_before_publish', fail)
    with pytest.raises(OSError, match='publication failure'):
        _accept(host)
    assert (_snapshot(host), values(host._work.game)) == before


def test_turn_ledger_is_typed_and_rejects_duplicate_payment_without_mutation():
    ledger = SpellSlotTurn()
    ledger.record('cleric', 3)
    before = ledger.model_dump()
    with pytest.raises(ValueError, match='spell slot to cast'):
        ledger.record('cleric', 1)
    assert ledger.model_dump() == before
    with pytest.raises(ValueError):
        ledger.record('mage', 10)
    assert ledger.model_dump() == before
    with pytest.raises(ValueError, match='checked integers'):
        ledger.record('mage', True)
    assert ledger.model_dump() == before
