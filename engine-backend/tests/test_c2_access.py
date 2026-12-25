"""Classes → Spellcasting / Evocation Savant / Land Spells, SRD_CC_v5.2.pdf; NOTICE."""
import pytest
from tests.test_spell_access import hero
from srd.character import unit_from_character
from adventure.resources import advance_level
from srd.spell_access import apply_choices, pending_view, choice_view, grant_selection, LAND_SPELLS
from models import SpellSelection


def advance_with_spells(unit, level):
    advance_level(unit, level)
    while unit.spell_selection_level < level:
        view = pending_view(unit)
        apply_choices(unit, view.recommended, view.revision)


def test_savant_adds_two_legal_book_spells_and_l4_cantrip_remains_editable():
    unit = unit_from_character(hero(), (0, 0), 'N')
    advance_with_spells(unit, 3)
    assert len(unit.spell_selection.spellbook) == 10
    assert len(unit.spell_selection.savant) == 2
    assert not set(unit.spell_selection.savant) & set(unit.spell_selection.spellbook)
    old = unit.spell_selection.savant.copy()
    advance_level(unit, 4)
    view = pending_view(unit)
    assert 'cantrips' in view.editable_fields and view.cantrip_count == 4
    apply_choices(unit, view.recommended, view.revision)
    assert unit.spell_selection.savant == old


def test_savant_can_be_prepared_and_survives_serialization_without_refund():
    unit = unit_from_character(hero(), (0, 0), 'N')
    advance_with_spells(unit, 3)
    unit.spell_slots_2 = 0
    unit.spell_rest_pending = True
    view = pending_view(unit)
    choice = view.recommended.model_copy(deep=True)
    choice.prepared[0] = choice.savant[0]
    apply_choices(unit, choice, view.revision)
    assert choice.savant[0] in unit.granted_abilities and unit.spell_slots_2 == 0
    assert SpellSelection.model_validate_json(choice.model_dump_json()) == choice


def test_land_changes_only_after_rest_and_does_not_expand_normal_preparation():
    unit = unit_from_character(hero('druid'), (0, 0), 'N')
    advance_with_spells(unit, 3)
    assert unit.spell_selection.land == ['arid']
    assert set(LAND_SPELLS['arid']) <= set(unit.granted_abilities)
    unit.spell_rest_pending = True
    view = pending_view(unit)
    choice = view.recommended.model_copy(deep=True)
    choice.land = ['polar']
    from srd.spell_access import recommended
    choice = recommended('druid', 3, previous=choice)
    unit.spell_slots_1 = 0
    apply_choices(unit, choice, view.revision)
    assert set(LAND_SPELLS['polar']) <= set(unit.granted_abilities)
    assert unit.spell_slots_1 == 0
    advance_level(unit, 4)
    view = pending_view(unit)
    bad = view.recommended.model_copy(deep=True)
    bad.land = ['temperate']
    with pytest.raises(ValueError, match='Long Rest'):
        apply_choices(unit, bad, view.revision)


def test_fighting_style_cantrips_are_choices_and_cannot_be_replaced_at_rest():
    unit = unit_from_character(hero('paladin'), (0, 0), 'N')
    unit.fighting_style = 'blessed_warrior'
    advance_with_spells(unit, 2)
    assert len(unit.spell_selection.warrior_cantrips) == 2
    assert set(unit.spell_selection.warrior_cantrips) <= set(unit.granted_abilities)
    view = choice_view('paladin', 2, unit=unit)
    assert 'warrior_cantrips' not in view.editable_fields


def test_life_domain_always_prepared_are_separate_grants():
    unit = unit_from_character(hero('cleric'), (0, 0), 'N')
    advance_with_spells(unit, 3)
    assert {'aid', 'bless', 'cure_wounds', 'lesser_restoration'} <= set(unit.granted_abilities)
    assert len(unit.spell_selection.prepared) == 6
    assert not {'aid', 'bless', 'cure_wounds', 'lesser_restoration'} & set(unit.spell_selection.prepared)
