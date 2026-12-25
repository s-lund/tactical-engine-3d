"""Feats → Skilled and Equipment → Tools, rules/SRD_CC_v5.2.pdf; NOTICE."""
import pytest
from adventure.level_choices import apply_level_choices, choices_for
from models import LevelUpAction, WorldSnapshot
from srd.checks import check_bonus
from test_c1_mastery import setup
from adventure.resources import advance_level


def test_skilled_mixed_proficiencies_are_atomic_and_durable():
    record, world, unit = setup()
    advance_level(unit, 4)
    world.party_hp[unit.id] = (unit.hp, unit.hp_max)
    view = world.to_state().advancement[0]
    picks = ['arcana', 'alchemists_supplies', 'flute']
    before = world.snapshot().model_dump()
    with pytest.raises(ValueError):
        world.apply(LevelUpAction(unit_id=unit.id, target_level=4, revision=view.revision,
            choices={'ability_score_improvement': ['Skilled'], 'skilled': picks[:2]}))
    assert world.snapshot().model_dump() == before
    world.apply(LevelUpAction(unit_id=unit.id, target_level=4, revision=view.revision,
        choices={'ability_score_improvement': ['Skilled'], 'skilled': picks}))
    changed = world._resource_units()[unit.id]
    assert changed.level_four_feat == 'skilled'
    assert 'arcana' in changed.skills and 'flute' in changed.tools
    assert check_bonus(changed, 'alchemists_supplies') == (changed.intelligence - 10) // 2 + 2
    assert check_bonus(changed, 'flute') == (changed.charisma - 10) // 2 + 2
    assert world.party_slots[0].record.tools == changed.tools
    from adventure.world import WorldSession
    restored = WorldSession(party=[record], snapshot=WorldSnapshot.model_validate_json(world.snapshot().model_dump_json()))
    assert restored._resource_units()[unit.id].tools == changed.tools


def test_skilled_does_not_grant_subchoices_when_another_feat_is_selected():
    _, _, unit = setup()
    unit.class_level = 3
    groups = choices_for(unit, 4)
    choices = {group.id: group.recommended for group in groups}
    old = list(unit.tools)
    apply_level_choices(unit, 4, choices)
    assert unit.level_four_feat == 'ability_score_improvement'
    assert unit.tools == old
