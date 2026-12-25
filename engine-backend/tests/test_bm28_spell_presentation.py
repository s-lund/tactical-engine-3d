"""Actual native C5 public spell metadata, not earned progression evidence.

Mass Healing Word148 / Revivify159 / Fear130 / Fly132,
rules/SRD_CC_v5.2.pdf; see NOTICE. Spell-list metadata owns spell categories;
class features and follow-up actions must keep their separate ability category.
"""
from copy import deepcopy

import pytest

from test_bm28_revivify_production_hooks import _combat


@pytest.mark.parametrize('hero,spells', [
    ('cleric', {'mass_healing_word', 'revivify'}),
    ('sorcerer', {'fear', 'fly'}),
])
def test_actual_level_five_grants_serialize_as_third_level_spells(hero, spells):
    host = _combat()
    game = host._work.game
    caster = game.units[hero]
    assert spells <= set(caster.granted_abilities)
    game.selected_unit_id = hero
    before = deepcopy(caster.model_dump(mode='json'))
    rows = {row['id']: row for row in
            game.to_state().model_dump(mode='json')['combat_actions']}
    for spell in spells:
        assert rows[spell]['group'] == 'spell'
        assert rows[spell]['category'] == 'spell'
        assert rows[spell]['spell_level'] == 3
    assert caster.model_dump(mode='json') == before


def test_actual_cleric_features_keep_ability_category_and_lower_spells_keep_levels():
    host = _combat()
    game = host._work.game
    game.selected_unit_id = 'cleric'
    rows = {row['id']: row for row in
            game.to_state().model_dump(mode='json')['combat_actions']}
    for feature in ('turn_undead', 'divine_spark_heal', 'divine_spark_harm'):
        assert rows[feature]['category'] == 'ability'
        assert rows[feature]['spell_level'] is None
    assert rows['sacred_flame']['category'] == 'spell'
    assert rows['sacred_flame']['spell_level'] == 0
    assert rows['cure_wounds']['spell_level'] == 1
    assert rows['aid']['spell_level'] == 2


def test_life_metadata_keeps_domain_spells_out_of_lower_levels_and_duplicate_recommendations():
    from srd.spell_access import always_prepared, eligible, recommended
    for level in (1, 2, 3, 4):
        assert not {'mass_healing_word', 'revivify'} & set(always_prepared('cleric', level))
        assert not {'mass_healing_word', 'revivify'} & set(eligible('cleric', level))
    assert {'mass_healing_word', 'revivify'} <= set(always_prepared('cleric', 5))
    assert {'mass_healing_word', 'revivify'} <= set(eligible('cleric', 5))
    assert not {'mass_healing_word', 'revivify'} & set(recommended('cleric', 5).prepared)
