"""Classes → Weapon Mastery, rules/SRD_CC_v5.2.pdf; see NOTICE.

User contract: legacy choices may be postponed; selection never refunds spending.
"""
import pytest

from adventure.resources import advance_level
from adventure.world import WorldSession
from models import CharacterDraft, LevelUpAction, WorldSnapshot
from srd.character import finalize_character, unit_from_character


def setup(kit='fighter'):
    record = finalize_character(CharacterDraft(name='Master', species_id='human',
        background_id='soldier', class_id=kit))
    world = WorldSession(party=[record])
    unit = world._resource_units()[record.id]
    return record, world, unit


@pytest.mark.parametrize('kit,count', [('fighter', 4), ('barbarian', 3)])
def test_legacy_addition_preserves_training_damage_and_resources(kit, count):
    record, world, unit = setup(kit)
    advance_level(unit, 4)
    unit.level_four_feat = 'ability_score_improvement'
    unit.hp -= 3
    unit.feature_uses = {key: 0 for key in unit.feature_uses}
    world.party_hp[unit.id] = (unit.hp, unit.hp_max)
    old = unit.model_copy(deep=True)
    view = world.to_state().advancement[0]
    group = next(group for group in view.choices if group.id == 'mastery_add')
    assert group.optional and group.count == 1
    action = LevelUpAction(unit_id=unit.id, target_level=4, revision=view.revision,
        choices={group.id: group.recommended})
    world.apply(action)
    result = world._resource_units()[unit.id]
    assert result.hp == old.hp and result.hp_max == old.hp_max
    assert result.feature_uses == old.feature_uses
    assert set(old.mastery_weapons) < set(result.mastery_weapons)
    assert len(result.mastery_weapons) == count
    assert world.party_slots[0].record.mastery_weapons == result.mastery_weapons
    restored = WorldSession(party=[record], snapshot=WorldSnapshot.model_validate_json(world.snapshot().model_dump_json()))
    assert restored._resource_units()[unit.id].mastery_weapons == result.mastery_weapons
    before = world.snapshot().model_dump()
    with pytest.raises(ValueError):
        world.apply(action)
    assert world.snapshot().model_dump() == before


def test_pending_choice_does_not_block_normal_combat():
    _, world, unit = setup()
    unit.mastery_weapons = []
    assert world.to_state().advancement[0].ready
    world.do('travel:loc.grain_store')
    assert world.mode == 'combat'
    assert world.game.units[unit.id].mastery_weapons == []


@pytest.mark.parametrize('kit', ['fighter', 'barbarian', 'rogue', 'paladin', 'ranger'])
def test_rest_replacement_rules_and_atomic_rejection(kit):
    _, world, unit = setup(kit)
    unit.mastery_rest_pending = True
    group = world.to_state().advancement[0].choices[-1]
    replacements = [key for key in group.options if key not in unit.mastery_weapons]
    invalid = replacements[:group.count]
    before = world.snapshot().model_dump()
    action = LevelUpAction(unit_id=unit.id, target_level=1, revision=unit.spell_choice_revision,
        choices={'mastery_replace': invalid})
    if kit in {'fighter', 'barbarian'}:
        with pytest.raises(ValueError, match='only one'):
            world.apply(action)
        assert world.snapshot().model_dump() == before
        action.choices = {'mastery_replace': [*unit.mastery_weapons[1:], replacements[0]]}
    world.apply(action)
    result = world._resource_units()[unit.id]
    assert result.mastery_weapons == action.choices['mastery_replace']
    assert not result.mastery_rest_pending
    projected = unit_from_character(world.party_slots[0].record, (0, 0), 'N')
    assert projected.mastery_weapons == result.mastery_weapons


def test_rest_window_closes_on_world_action_without_changing_training():
    _, world, unit = setup()
    unit.mastery_rest_pending = True
    old = list(unit.mastery_weapons)
    world.do('travel:loc.grain_store')
    assert not world._resource_units()[unit.id].mastery_rest_pending
    assert world._resource_units()[unit.id].mastery_weapons == old


def test_mastery_review_keeps_independent_spell_rest_choices_available():
    _, world, unit = setup('paladin')
    unit.mastery_rest_pending = True
    unit.spell_rest_pending = True
    view = world.to_state().advancement[0]
    group = next(group for group in view.choices if group.id == 'mastery_replace')
    world.apply(LevelUpAction(unit_id=unit.id, target_level=unit.class_level,
        revision=view.revision, choices={group.id: group.recommended}))
    result = world._resource_units()[unit.id]
    assert not result.mastery_rest_pending
    assert result.spell_rest_pending
