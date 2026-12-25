"""Classes → Features tables, rules/SRD_CC_v5.2.pdf; SRD material: NOTICE.

These test progression arithmetic, not completion of every class feature.
"""
import pytest

from adventure.resources import advance_level, feature_capacity
from models import CharacterDraft, Unit, Vec3
from srd.character import finalize_character, unit_from_character
from srd.spell_access import apply_choices, limits, pending_view


@pytest.mark.parametrize('kit,expected', [
    ('wizard', (4, 7, 12)), ('cleric', (4, 7, 0)),
    ('druid', (3, 7, 0)), ('bard', (3, 7, 0)),
    ('sorcerer', (5, 7, 0)), ('paladin', (0, 5, 0)),
    ('ranger', (0, 5, 0)), ('fighter', (0, 0, 0)),
    ('rogue', (0, 0, 0)), ('barbarian', (0, 0, 0)),
])
def test_level_four_spell_counts(kit, expected):
    assert limits(kit, 4) == expected


@pytest.mark.parametrize('kit', ['wizard', 'cleric', 'druid', 'bard', 'sorcerer'])
def test_fourth_level_choices_and_spent_slots_survive_roundtrip(kit):
    record = finalize_character(CharacterDraft(name='Progression', species_id='human',
        background_id='sage', class_id=kit))
    unit = unit_from_character(record, (0, 0), 'N')
    advance_level(unit, 3)
    while (view := pending_view(unit)) is not None:
        apply_choices(unit, view.recommended, view.revision)
    unit.spell_slots_1 = 1
    unit.spell_slots_2 = 0
    advance_level(unit, 4)
    assert (unit.spell_slots_1_max, unit.spell_slots_2_max) == (4, 3)
    assert (unit.spell_slots_1, unit.spell_slots_2) == (1, 1)
    view = pending_view(unit)
    assert view.level == 4
    apply_choices(unit, view.recommended, view.revision)
    restored = Unit.model_validate_json(unit.model_dump_json())
    assert pending_view(restored) is None
    assert restored.spell_selection == view.recommended
    assert (restored.spell_slots_1, restored.spell_slots_2) == (1, 1)


def test_fighter_fourth_level_adds_one_wind_without_refunding_two_spent():
    record = finalize_character(CharacterDraft(name='Fighter', species_id='human',
        background_id='soldier', class_id='fighter'))
    unit = unit_from_character(record, (0, 0), 'N')
    advance_level(unit, 3)
    unit.feature_uses['second_wind'] = 0
    unit.feature_uses['action_surge'] = 0
    advance_level(unit, 4)
    assert feature_capacity(unit)['second_wind'] == 3
    assert unit.feature_uses['second_wind'] == 1
    assert unit.feature_uses['action_surge'] == 0


def test_order_cantrip_is_in_addition_to_fourth_level_gain():
    assert limits('cleric', 4, divine_order='thaumaturge') == (5, 7, 0)
    assert limits('druid', 4, primal_order='magician') == (4, 7, 0)


def test_constitution_improvement_retroactive_hp_and_new_level_gain():
    from srd.advancement_stats import apply_ability_score_improvement
    from adventure.progression import apply_class_level
    unit = Unit(id='fighter', name='Test', kind='fighter', controller='player', position=Vec3(x=0,y=0,z=0), class_kit='fighter',
        class_level=3, constitution=15, hp_max=28, hp=20)
    apply_ability_score_improvement(unit, 'Constitution +2', attained_level=4)
    apply_class_level(unit, 4)
    assert unit.constitution == 17
    assert unit.hp_max == 40  # 28 + three retroactive HP + 6 + new CON (+3).
    assert unit.hp == 32  # Existing eight points of damage remain.


def test_illegal_ability_increase_is_atomic_and_twenty_is_a_hard_cap():
    from srd.advancement_stats import ability_score_options, apply_ability_score_improvement
    unit = Unit(id='fighter', name='Test', kind='fighter', controller='player', position=Vec3(x=0,y=0,z=0), strength=19)
    assert 'Strength +2' not in ability_score_options(unit)
    assert 'Strength +1 / Dexterity +1' in ability_score_options(unit)
    before = unit.model_dump()
    with pytest.raises(ValueError, match='scores cannot exceed 20'):
        apply_ability_score_improvement(unit, 'Strength +2', attained_level=4)
    assert unit.model_dump() == before


def test_dexterity_raises_finesse_attack_but_respects_medium_armor_cap():
    from srd.advancement_stats import apply_ability_score_improvement
    unit = Unit(id='rogue', name='Test', kind='elf_rogue', controller='player', position=Vec3(x=0,y=0,z=0), class_level=3,
        dexterity=15, strength=10, attack_bonus=4, damage_modifier=2,
        armor_class=15, armor_category='medium', weapon_properties=['finesse'])
    apply_ability_score_improvement(unit, 'Dexterity +2', attained_level=4)
    assert (unit.attack_bonus, unit.damage_modifier, unit.armor_class) == (5, 3, 15)


def test_charisma_adds_bard_capacity_without_refunding_spending():
    from srd.advancement_stats import apply_ability_score_improvement
    unit = Unit(id='bard', name='Test', kind='mage', controller='player', position=Vec3(x=0,y=0,z=0), class_level=3,
        charisma=15, feature_uses={'bardic': 0})
    apply_ability_score_improvement(unit, 'Charisma +2', attained_level=4)
    assert unit.feature_uses['bardic'] == 1


@pytest.mark.parametrize('kit,proficient', [
    ('barbarian', {'STR', 'CON'}), ('fighter', {'STR', 'CON'}),
    ('bard', {'DEX', 'CHA'}), ('cleric', {'WIS', 'CHA'}),
    ('druid', {'INT', 'WIS'}), ('wizard', {'INT', 'WIS'}),
    ('paladin', {'WIS', 'CHA'}), ('ranger', {'STR', 'DEX'}),
    ('rogue', {'DEX', 'INT'}), ('sorcerer', {'CON', 'CHA'}),
])
def test_core_class_save_proficiencies(kit, proficient):
    # Classes → Core Traits, rules/SRD_CC_v5.2.pdf; see NOTICE.
    from srd.saves import resolve_save
    from srd.dice import Dice, ScriptedRng
    unit = Unit(id='hero', name='Hero', kind='fighter', class_kit=kit,
        controller='player', position=Vec3(x=0, y=0), class_level=1)
    for ability in ('STR', 'DEX', 'CON', 'INT', 'WIS', 'CHA'):
        result = resolve_save(Dice(ScriptedRng([10])), score=14, dc=14, ability=ability, target=unit)
        assert result.modifier == (4 if ability in proficient else 2)
        assert result.success == (ability in proficient)


def test_existing_level_four_character_gets_one_pending_feat_without_refill():
    from adventure.world import WorldSession
    from models import LevelUpAction, WorldSnapshot
    record = finalize_character(CharacterDraft(name='Existing', species_id='human',
        background_id='soldier', class_id='barbarian'))
    world = WorldSession(party=[record])
    unit = world._resource_units()[record.id]
    advance_level(unit, 4)
    world.party_hp[unit.id] = (unit.hp, unit.hp_max)
    unit.feature_uses['rage'] = 1
    original_hp = unit.hp_max
    view = world.to_state().advancement[0]
    assert view.ready and view.current_level == view.target_level == 4
    world.apply(LevelUpAction(unit_id=unit.id, target_level=4, revision=view.revision,
        choices={'ability_score_improvement': ['Constitution +2']}))
    saved = WorldSnapshot.model_validate_json(world.snapshot().model_dump_json())
    restored = WorldSession(party=[record], snapshot=saved)
    result = restored._resource_units()[unit.id]
    assert result.class_level == 4 and result.hp_max == original_hp + 4
    assert result.feature_uses['rage'] == 1
    assert result.level_four_feat == 'ability_score_improvement'
    # C1: the optional third mastery remains pending without repeating the feat.
    pending = restored.to_state().advancement[0]
    assert pending.ready and [group.id for group in pending.choices] == ['mastery_add']


def test_advancement_does_not_revive_a_downed_character():
    unit = Unit(id='hero', name='Hero', kind='barbarian', class_kit='barbarian',
        controller='player', position=Vec3(x=0, y=0), hp=0, hp_max=14)
    advance_level(unit, 4)
    assert unit.hp == 0 and unit.hp_max > 14
