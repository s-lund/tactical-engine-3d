"""Actual Mass Healing Word p148 / Disciple p40, SRD_CC_v5.2.pdf; NOTICE.

Real cast/select/confirm/playback controls on diagnostic Units. These do not
claim an earned class level, measured gallery sight or durable player journey.
"""
from copy import deepcopy

import pytest

from models import ArmAction, CastAction, SettleCombatAction, Vec3
from srd.abilities import ability_hud_description, get_ability
from srd.dice import ScriptedRng
from srd.dying import mark_zero_hp
from test_bm28_shared_casting import caster_game


def setup(*, hp=10, rolls=None):
    game, caster, target = caster_game('mass_healing_word', kit='cleric',
                                     rolls=rolls or [1, 3] + [1] * 200)
    caster.subclass = 'life_domain'
    caster.hp = hp
    caster.hp_max = 100
    target.hp = hp
    target.hp_max = 100
    return game, caster, target


def confirm(game, caster, ids):
    return game.apply(CastAction(unit_id=caster.id,
        ability_id='mass_healing_word', target_ids=ids, confirm=True))


def test_common_roll_life_bonus_caps_and_single_paid_slot():
    game, caster, target = setup()
    target.hp = 97
    target.temp_hp = 9
    slots = (caster.spell_slots_1, caster.spell_slots_2, caster.spell_slots_3)
    state = confirm(game, caster, [caster.id, target.id])
    # Common2d4=(1,3)+Wis3+Life(2+3)=12, capped separately.
    assert caster.hp == 22 and target.hp == 100 and target.temp_hp == 9
    assert caster.action_available and not caster.bonus_available
    assert caster.leveled_spell_this_turn
    assert (caster.spell_slots_1, caster.spell_slots_2, caster.spell_slots_3) == (
        slots[0], slots[1], slots[2] - 1)
    assert len([row for row in state.combat_log if row.kind == 'spell']) == 1
    assert [row.heal for row in state.combat_log if row.kind == 'heal'] == [12, 3]
    assert len(game.rng._rolls) == 200
    assert state.playback.ability_id == 'mass_healing_word'
    assert state.playback.heal == 12
    state = game.apply(SettleCombatAction())
    assert state.playback.defender_id == target.id and state.playback.heal == 3


def test_seen_enemy_is_legal_and_self_is_legal():
    game, caster, target = setup()
    state = game.apply(ArmAction(unit_id=caster.id, action_id='mass_healing_word'))
    assert state.cast_target_limit == 6 and state.cast_requires_confirmation
    assert {caster.id, target.id} <= {row.unit_id for row in state.attackable_unit_ids}
    confirm(game, caster, [target.id])
    assert target.hp == 22


def test_selected_noop_refuses_even_when_an_unselected_creature_is_injured():
    game, caster, target = setup(hp=100)
    target.hp = 10
    before = deepcopy(caster.model_dump())
    rolls = list(game.rng._rolls)
    with pytest.raises(ValueError, match='No selected creature'):
        confirm(game, caster, [caster.id])
    assert game.units[caster.id].model_dump() == before
    assert game.rng._rolls == rolls


def test_global_noop_disabled_before_roll():
    game, caster, target = setup(hp=100)
    state = game.to_state()
    row = next(row for row in state.combat_actions if row.id == 'mass_healing_word')
    assert not row.enabled and row.reason
    with pytest.raises(ValueError):
        confirm(game, caster, [caster.id, target.id])
    assert game.rng._rolls[0:2] == [1, 3] and caster.spell_slots_3 == 2


def test_partial_blocked_full_and_down_recovery_preserve_turn_and_prone():
    game, caster, target = setup()
    caster.conditions.append('healing_blocked')
    target.controller = 'player'
    target.action_available = target.bonus_available = target.reaction_available = False
    target.movement_remaining = 0
    full = target.model_copy(deep=True)
    full.id, full.name = 'full', 'Full'
    full.position = Vec3(x=6, y=5, z=0)
    full.hp = 100
    full.conditions = []
    game.units[full.id] = full
    target.hp = 0
    mark_zero_hp(target)
    confirm(game, caster, [caster.id, target.id, full.id])
    assert caster.hp == 10 and full.hp == 100 and target.hp == 12
    assert 'unconscious' not in target.conditions and 'prone' in target.conditions
    assert not target.action_available and not target.bonus_available
    assert not target.reaction_available and target.movement_remaining == 0


@pytest.mark.parametrize('kind', ['dead', 'unseen', 'outside', 'scenery'])
def test_invalid_target_refuses_before_payment_and_rng(kind):
    game, caster, target = setup()
    if kind == 'dead':
        target.dead = True
    elif kind == 'unseen':
        target.conditions.append('invisible')
    elif kind == 'outside':
        target.position = Vec3(x=14, y=0, z=0)
        caster.position = Vec3(x=0, y=14, z=0)
    else:
        target.controller = 'scenery'
    before = deepcopy(caster.model_dump())
    rolls = list(game.rng._rolls)
    with pytest.raises(ValueError):
        confirm(game, caster, [target.id])
    assert game.units[caster.id].model_dump() == before and game.rng._rolls == rolls


def test_duplicates_and_seventh_creature_refuse_before_payment():
    game, caster, target = setup()
    before = caster.spell_slots_3
    with pytest.raises(ValueError, match='once'):
        confirm(game, caster, [caster.id, caster.id])
    ids = [caster.id, target.id]
    for index in range(5):
        other = target.model_copy(deep=True)
        other.id = f'other-{index}'
        other.position = Vec3(x=3 + index, y=5, z=0)
        game.units[other.id] = other
        ids.append(other.id)
    with pytest.raises(ValueError, match='at most 6'):
        confirm(game, caster, ids)
    assert caster.spell_slots_3 == before and game.rng._rolls[:2] == [1, 3]


def test_catalog_is_original_and_preview_toggle_cancels_without_spend():
    game, caster, target = setup()
    definition = get_ability('mass_healing_word')
    assert definition.slot_level == 3 and definition.max_targets == 6
    assert definition.requires_seen and definition.delivery == 'heal'
    game.apply(CastAction(unit_id=caster.id, ability_id=definition.id,
                         target_id=target.id))
    assert game.selected_target_ids == [target.id]
    game.apply(CastAction(unit_id=caster.id, ability_id=definition.id,
                         target_id=target.id))
    assert not game.selected_target_ids and caster.bonus_available
    game.apply(ArmAction(unit_id=caster.id, action_id=None))
    assert not game.armed_action_id and caster.spell_slots_3 == 2


def test_actual_last_slot_hud_and_prior_concentration_are_retained():
    game, caster, target = setup()
    caster.spell_slots_3 = 1
    caster.concentrating_ability = 'bless'
    caster.concentration_target_ids = [caster.id]
    caster.concentration_rounds_left = 7
    text = ability_hud_description(caster, get_ability('mass_healing_word'))
    assert '2d4' in text and 'six creatures' in text and 'adds 5 HP' in text
    confirm(game, caster, [target.id])
    assert caster.spell_slots_3 == 0 and target.hp == 22
    assert caster.concentrating_ability == 'bless'
    assert caster.concentration_rounds_left == 7
