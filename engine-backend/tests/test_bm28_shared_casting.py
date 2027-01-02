"""Actual paid/effective casting and continuations, SRD_CC_v5.2.pdf; NOTICE.

Synthetic diagnostic Units exercise real actions; they do not certify earned
advancement, a database restart or visual/player acceptance.
"""
from copy import deepcopy

import pytest

from models import ArmAction, CastAction, Vec3
from srd.abilities import get_ability
from srd.c5_slots import SlotContext
from srd.dice import ScriptedRng
from test_status_spells import battle


def caster_game(spell, *, kit='sorcerer', rolls=None):
    game, caster, target = battle(rolls or [10, 1, 1, 1, 1, 1, 1, 1] * 100)
    caster.class_kit = kit
    caster.class_level = 5
    caster.proficiency_bonus = 3
    caster.granted_abilities = [spell]
    caster.spell_slots_1 = 0
    caster.spell_slots_2 = 3
    caster.spell_slots_3 = 2
    caster.charisma = caster.wisdom = 16
    caster.feature_uses['sorcery_points'] = 0
    target.position = Vec3(x=7,y=4,z=0)
    return game, caster, target


@pytest.mark.parametrize('spell,faces,die', [('guiding_bolt',6,6),('fire_bolt',2,10)])
def test_actual_original_count_and_exact_paid_tier(spell, faces, die):
    game,caster,target = caster_game(spell)
    slots=(caster.spell_slots_1,caster.spell_slots_2,caster.spell_slots_3)
    state=game.apply(CastAction(unit_id=caster.id,ability_id=spell,target_id=target.id,
        slot_level=3 if spell=='guiding_bolt' else None))
    damage=next(row for row in reversed(state.combat_log) if row.kind=='damage')
    assert len(damage.damage_faces)==faces
    assert all(1 <= face <= die for face in damage.damage_faces)
    assert caster.spell_slots_2==slots[1]
    assert caster.spell_slots_3==slots[2]-(spell=='guiding_bolt')
    assert caster.leveled_spell_this_turn==(spell=='guiding_bolt')


def test_last_paid_third_slot_still_resolves_heal_and_never_spends_second():
    game,caster,_=caster_game('healing_word',kit='cleric',rolls=[1]*300)
    caster.subclass='life_domain'
    caster.hp_max=100
    caster.hp=10
    caster.spell_slots_3=1
    game.apply(CastAction(unit_id=caster.id,ability_id='healing_word',
        target_id=caster.id,slot_level=3))
    # Healing Word p139 / Disciple of Life p40:6d4+3+2+3.
    assert caster.hp==24
    assert caster.spell_slots_3==0 and caster.spell_slots_2==3
    assert not caster.bonus_available and caster.action_available


def test_only_third_slot_available_is_arm_preview_and_cast_default():
    game,caster,target=caster_game('guiding_bolt',rolls=[10]+[1]*300)
    caster.spell_slots_2=0
    state=game.apply(ArmAction(unit_id=caster.id,action_id='guiding_bolt'))
    assert state.cast_slot_choices==[3] and state.cast_slot_level==3
    assert state.armed_action_id=='guiding_bolt'
    game.apply(CastAction(unit_id=caster.id,ability_id='guiding_bolt',target_id=target.id))
    assert caster.spell_slots_3==1 and caster.spell_slots_2==0


def test_twinned_paid_third_effective_four_preview_and_actual_two_extra_creatures():
    game,caster,target=caster_game('hold_person',rolls=[1]*300)
    caster.feature_uses['sorcery_points']=5
    caster.metamagic_choices=['twinned']
    caster.metamagic_readied='twinned'
    allies=[]
    for index in range(2):
        other=target.model_copy(deep=True)
        other.id=f'other{index}'
        other.position=Vec3(x=6+index,y=3,z=0)
        game.units[other.id]=other
        allies.append(other)
    state=game.apply(CastAction(unit_id=caster.id,ability_id='hold_person',slot_level=3))
    assert state.cast_target_limit==3 and state.cast_slot_level==3
    before=caster.spell_slots_2
    game.apply(CastAction(unit_id=caster.id,ability_id='hold_person',confirm=True,
        target_ids=[target.id,*[other.id for other in allies]]))
    assert all('paralyzed' in other.conditions for other in [target,*allies])
    assert caster.spell_slots_2==before and caster.spell_slots_3==1
    assert caster.feature_uses['sorcery_points']==4
    assert get_ability('hold_person').slot_level==2


def test_spare_the_dying_actual_level_five_range_is_thirty_and_catalog_unchanged():
    game,caster,target=caster_game('spare_the_dying',kit='cleric',rolls=[1]*300)
    target.hp=0
    target.stable=False
    target.position=Vec3(x=7,y=1,z=0)
    state=game.apply(ArmAction(unit_id=caster.id,action_id='spare_the_dying'))
    assert target.id in {entry.unit_id for entry in state.attackable_unit_ids}
    game.apply(CastAction(unit_id=caster.id,ability_id='spare_the_dying',target_id=target.id))
    assert target.stable and target.hp==0
    assert get_ability('spare_the_dying').range_feet==15


@pytest.mark.parametrize('rank',[True,1.0,'1',0,10])
def test_closed_paid_rank_rejects_nonrepresented_values(rank):
    with pytest.raises(ValueError):
        SlotContext(paid_rank=rank,effective_rank=10)


def test_unavailable_explicit_third_rank_changes_no_resources_or_rng():
    game,caster,target=caster_game('guiding_bolt')
    caster.spell_slots_3=0
    before=deepcopy(caster)
    rng=deepcopy(game.rng)
    with pytest.raises(ValueError,match='slot is unavailable'):
        game.apply(CastAction(unit_id=caster.id,ability_id='guiding_bolt',target_id=target.id,slot_level=3))
    assert game.units[caster.id]==before
    assert game.rng.__dict__==rng.__dict__


def test_shocking_actual_hit_suppresses_only_oa_until_target_start():
    game,caster,target=caster_game('shocking_grasp',rolls=[10]+[1]*300)
    target.position=Vec3(x=7,y=6,z=0)
    game.apply(CastAction(unit_id=caster.id,ability_id='shocking_grasp',target_id=target.id))
    assert 'no_opportunity' in target.conditions and target.reaction_available
    game._status_tick('player',unit_id=caster.id)
    assert 'no_opportunity' in target.conditions
    game._status_tick('ai',end=True,unit_id=target.id)
    assert 'no_opportunity' in target.conditions
    game._status_tick('ai',unit_id=target.id)
    assert 'no_opportunity' not in target.conditions and target.reaction_available


def test_paid_third_blindness_preserves_all_targets_until_condition_choice():
    game, caster, first = caster_game('blindness_deafness', rolls=[1]*300)
    second = first.model_copy(deep=True)
    second.id = 'other'
    second.position = Vec3(x=6, y=4, z=0)
    game.units[second.id] = second
    state = game.apply(CastAction(unit_id=caster.id, ability_id='blindness_deafness',
        slot_level=3, confirm=True, target_ids=[first.id, second.id]))
    assert state.selected_target_ids == [first.id, second.id]
    assert state.condition_choices == ['blinded', 'deafened']
    assert caster.spell_slots_3 == 2 and caster.action_available
    # Ordinary HUD sends the first selected ID and condition after confirmation.
    game.apply(CastAction(unit_id=caster.id, ability_id='blindness_deafness',
        target_id=first.id, condition='deafened'))
    assert all('deafened' in target.conditions for target in (first, second))
    assert caster.spell_slots_3 == 1 and caster.spell_slots_2 == 3
    assert not caster.action_available


def test_existing_free_hunters_mark_survives_exhausted_slots():
    game, caster, target = caster_game('hunters_mark', kit='ranger')
    caster.spell_slots_1 = caster.spell_slots_2 = caster.spell_slots_3 = 0
    caster.feature_uses['hunters_mark_free'] = 1
    state = game.apply(ArmAction(unit_id=caster.id, action_id='hunters_mark'))
    assert state.cast_slot_choices == []
    game.apply(CastAction(unit_id=caster.id, ability_id='hunters_mark', target_id=target.id))
    assert caster.feature_uses['hunters_mark_free'] == 0
    assert caster.concentrating_ability == 'hunters_mark'
    assert not caster.bonus_available and caster.action_available
    assert caster.spell_slots_1 == caster.spell_slots_2 == caster.spell_slots_3 == 0
    # Quickened Spell p67, rules/SRD_CC_v5.2.pdf includes a free level-1+ cast;
    # Spellcasting p105's paid allowance is separate and remains unused.
    assert caster.leveled_spell_this_turn
    assert not game._spell_slot_turn.paid_casts


def test_free_class_use_cannot_silently_turn_into_free_paid_third_rank():
    game, caster, target = caster_game('hunters_mark', kit='ranger')
    caster.feature_uses['hunters_mark_free'] = 1
    before, rng = deepcopy(caster), deepcopy(game.rng)
    with pytest.raises(ValueError, match='base level'):
        game.apply(CastAction(unit_id=caster.id, ability_id='hunters_mark',
            target_id=target.id, slot_level=3))
    assert game.units[caster.id] == before and game.rng.__dict__ == rng.__dict__


def test_unimplemented_magic_weapon_third_rank_is_not_offered_or_spent():
    game, caster, target = caster_game('magic_weapon')
    state = game.apply(ArmAction(unit_id=caster.id, action_id='magic_weapon'))
    assert state.cast_slot_choices == [2]
    before, rng = deepcopy(caster), deepcopy(game.rng)
    with pytest.raises(ValueError, match='slot is unavailable'):
        game.apply(CastAction(unit_id=caster.id, ability_id='magic_weapon',
            target_id=target.id, slot_level=3))
    assert game.units[caster.id] == before and game.rng.__dict__ == rng.__dict__


@pytest.mark.parametrize('spell', ['sorcerous_burst', 'shocking_grasp'])
def test_spell_preview_uses_actual_spell_bonus_instead_of_held_weapon(spell):
    game, caster, target = caster_game(spell)
    caster.spellcasting_ability = 'charisma'
    caster.attack_bonus = 0
    target.armor_class = 8
    if spell == 'shocking_grasp':
        target.position = Vec3(x=7, y=6, z=0)
    state = game.apply(ArmAction(unit_id=caster.id, action_id=spell))
    preview = next(entry for entry in state.attackable_unit_ids if entry.unit_id == target.id)
    assert preview.attack_bonus == 6 and preview.target_ac == 8
    assert preview.hit_chance == 95
    assert caster.attack_bonus == 0


def test_retained_blade_uses_magic_action_and_original_rank_despite_new_quickened():
    from srd.abilities import slot_detail
    game, caster, target = caster_game('flame_blade_attack', rolls=[10] + [1]*300)
    target.position = Vec3(x=7, y=6, z=0)
    caster.conditions.append('flame_blade')
    caster.spell_modifiers['flame_blade'] = {'effective_rank': 3, 'damage_type': 'cold'}
    caster.metamagic_choices = ['quickened']
    caster.metamagic_readied = 'quickened'
    caster.bonus_available = False
    state = game.apply(ArmAction(unit_id=caster.id, action_id='flame_blade_attack'))
    action = next(row for row in state.combat_actions if row.id == 'flame_blade_attack')
    assert action.enabled and action.cost == 'Action'
    assert action.detail == 'Magic action · Existing casting · No spell slot'
    assert '4d6' in action.description and 'Cold' in action.description
    assert slot_detail(caster, game._effective_ability(caster, get_ability('flame_blade_attack'))) == action.detail
    state = game.apply(CastAction(unit_id=caster.id, ability_id='flame_blade_attack', target_id=target.id))
    damage = next(row for row in reversed(state.combat_log) if row.kind == 'damage')
    assert len(damage.damage_faces) == 4 and damage.text.endswith('cold')
    assert not caster.action_available and not caster.bonus_available
    assert caster.metamagic_readied == 'quickened' and caster.feature_uses['sorcery_points'] == 0
    assert caster.spell_slots_2 == 3 and caster.spell_slots_3 == 2


@pytest.mark.parametrize('spell,kit,readied,fragment', [
    ('bless', 'cleric', '', 'Choose up to 5 creatures'),
    ('command', 'sorcerer', '', 'Choose up to 3 visible creatures'),
    ('animal_friendship', 'druid', '', 'Choose up to 3 Beasts'),
    ('hold_person', 'sorcerer', 'twinned', 'Choose up to 3 Humanoids'),
    ('invisibility', 'sorcerer', 'distant', '30 ft. Choose up to 2 creatures'),
    ('invisibility', 'sorcerer', 'extended', 'up to 2 hours'),
    ('scorching_ray', 'sorcerer', 'quickened', 'Bonus Action. 120 ft. 4 ranged spell attacks'),
    ('burning_hands', 'sorcerer', '', '5d6'),
    ('thunderwave', 'sorcerer', '', '4d8'),
    ('fire_bolt', 'sorcerer', 'distant', '240 ft. 2d10'),
])
def test_actual_effective_action_projection_matches_selected_context(spell, kit, readied, fragment):
    # Named entries, higher-slot sections and Metamagic Options, SRD_CC_v5.2.pdf.
    game, caster, target = caster_game(spell, kit=kit)
    if spell == 'animal_friendship':
        target.creature_type = 'beast'
    catalog = deepcopy(get_ability(spell))
    caster.feature_uses['sorcery_points'] = 5
    caster.metamagic_choices = [readied] if readied else []
    caster.metamagic_readied = readied
    game.apply(ArmAction(unit_id=caster.id, action_id=spell))
    game.cast_slot_level = 3 if catalog.slot_level else None
    state = game.to_state()
    action = next(row for row in state.combat_actions if row.id == spell)
    assert fragment in action.description
    assert 'level-2 slot' not in action.description and 'Level 2:' not in action.description
    assert action.cost == ('Bonus Action' if readied == 'quickened' else 'Action')
    assert caster.feature_uses['sorcery_points'] == 5
    assert caster.spell_slots_3 == 2 and get_ability(spell) == catalog
