"""Classes → Spellcasting/Spellbook, rules/SRD_CC_v5.2.pdf; see NOTICE."""
import pytest

from adventure.progression import apply_class_level
from adventure.resources import advance_level
from models import CharacterDraft, SpellSelection
from srd.character import finalize_character, unit_from_character
from srd.kits import SANDBOX_BY_CLASS
from srd.spell_access import apply_choices, eligible, pending_view, recommended, validate


def hero(kit='wizard'):
    return finalize_character(CharacterDraft(name='Test hero', species_id='human', background_id='sage', class_id=kit))


@pytest.mark.parametrize('kit', list(SANDBOX_BY_CLASS))
def test_saved_selection_is_explicit_and_class_legal(kit):
    record = hero(kit)
    assert record.spell_selection is not None
    validate(kit, 1, record.spell_selection)
    assert record.model_validate_json(record.model_dump_json()).spell_selection == record.spell_selection


@pytest.mark.parametrize('replacement', ['cure_wounds', 'misty_step', 'fireball'])
def test_cross_class_or_overlevel_grants_rejected(replacement):
    choice = recommended('wizard')
    choice.prepared[0] = replacement
    with pytest.raises(ValueError):
        validate('wizard', 1, choice)


def test_duplicate_and_direct_grants_rejected():
    choice = recommended('wizard')
    choice.cantrips[1] = choice.cantrips[0]
    with pytest.raises(ValueError, match='duplicates'):
        validate('wizard', 1, choice)
    with pytest.raises(ValueError, match='demo-only'):
        finalize_character(CharacterDraft(name='Cheat', species_id='human', background_id='sage',
                                           class_id='wizard', granted_abilities=['cure_wounds']))


def test_leveling_preserves_selection_and_spending_until_confirmed():
    unit = unit_from_character(hero(), (0, 0), 'N')
    unit.spell_slots_1 = 0
    old = unit.spell_selection.model_copy(deep=True)
    advance_level(unit, 3)
    assert unit.spell_selection == old
    assert 'misty_step' not in unit.granted_abilities
    assert unit.spell_slots_1 == 2
    view = pending_view(unit)
    assert view.level == 2
    assert all(option.level < 2 for option in view.options)
    apply_choices(unit, view.recommended, view.revision)
    old = unit.spell_selection.model_copy(deep=True)
    view = pending_view(unit)
    assert view.level == 3
    chosen = view.recommended
    assert len(chosen.spellbook) == 10
    # Choose two new L2 book spells, and prepare them alongside the four retained L1 spells.
    chosen.spellbook = chosen.spellbook[:8] + ['misty_step', 'scorching_ray']
    chosen.savant = ['acid_arrow', 'shatter']  # Separate Evocation Savant additions.
    chosen.prepared = old.prepared + ['misty_step']
    apply_choices(unit, chosen, view.revision)
    assert unit.spell_slots_1 == 2 and unit.spell_slots_2 == 2
    assert 'misty_step' in unit.granted_abilities
    assert pending_view(unit) is None
    with pytest.raises(ValueError, match='no longer pending'):
        apply_choices(unit, chosen, view.revision)


def test_rest_cannot_teach_wizard_spells_or_refund_slots():
    unit = unit_from_character(hero(), (0, 0), 'N')
    unit.spell_rest_pending = True
    unit.spell_slots_1 = 0
    view = pending_view(unit)
    illegal = view.recommended.model_copy(deep=True)
    outside = next(s for s in eligible('wizard', 1) if s not in illegal.spellbook)
    illegal.spellbook[-1] = outside
    before = unit.model_dump()
    with pytest.raises(ValueError):
        apply_choices(unit, illegal, view.revision)
    assert unit.model_dump() == before
    legal = view.recommended.model_copy(deep=True)
    spare = next(s for s in legal.spellbook if s not in legal.prepared)
    legal.prepared[0] = spare
    apply_choices(unit, legal, view.revision)
    assert unit.spell_slots_1 == 0
    assert spare in unit.granted_abilities


def test_bard_cannot_replace_on_rest():
    old = recommended('bard')
    choice = old.model_copy(deep=True)
    choice.prepared[0] = next(s for s in eligible('bard', 1) if s not in old.prepared)
    with pytest.raises(ValueError, match='replace'):
        validate('bard', 1, choice, previous=old, context='rest')


def test_demo_keeps_catalog_and_legacy_saved_character_does_not():
    from models import Unit, Vec3
    from srd.sheets import apply_sheet
    demo = apply_sheet(Unit(id='demo', name='Mage', kind='mage', controller='player', position=Vec3(x=0, y=0)))
    apply_class_level(demo, 3)
    assert 'misty_step' in demo.granted_abilities
    record = hero()
    record.spell_selection = None
    record.granted_abilities = list(demo.granted_abilities)
    saved = unit_from_character(record, (0, 0), 'N')
    apply_class_level(saved, 3)
    assert 'misty_step' not in saved.granted_abilities
    assert len(saved.spell_selection.prepared) == 4


def test_world_choices_survive_checkpoint_and_arena_reconstruction():
    from adventure.world import WorldSession
    from models import SpellChoicesAction, WorldSnapshot
    record = hero()
    world = WorldSession(party=[record])
    unit = world._resource_units()[record.id]
    unit.spell_slots_1 = 0
    world.party_level = 3
    # Legacy checkpoint: levels already applied, spell choices still pending.
    advance_level(unit, 3)
    world.party_hp[unit.id] = (unit.hp, unit.hp_max)
    view = world.to_state().spell_choices[0]
    before_slots = unit.spell_slots_1
    world.apply(SpellChoicesAction(unit_id=record.id, revision=view.revision, selection=view.recommended))
    view = world.to_state().spell_choices[0]
    world.apply(SpellChoicesAction(unit_id=record.id, revision=view.revision, selection=view.recommended))
    checkpoint = WorldSnapshot.model_validate_json(world.snapshot().model_dump_json())
    restored = WorldSession(party=[record], snapshot=checkpoint)
    assert restored._resource_units()[record.id].spell_selection == view.recommended
    assert restored._resource_units()[record.id].spell_slots_1 == before_slots
    restored.do('travel:loc.grain_store')
    assert restored.game.units[record.id].spell_selection == view.recommended
    assert restored.game.units[record.id].spell_slots_1 == before_slots
    with pytest.raises(ValueError, match='outside combat'):
        restored.apply(SpellChoicesAction(unit_id=record.id, revision=view.revision, selection=view.recommended))


def test_rest_choices_close_after_world_action_and_invalid_choices_are_atomic():
    from adventure.world import WorldSession
    from models import SpellChoicesAction
    record = hero()
    world = WorldSession(party=[record])
    world.do('rest:long')
    view = world.to_state().spell_choices[0]
    unit = world._resource_units()[record.id]
    bad = view.recommended.model_copy(deep=True)
    bad.prepared = []
    before = world.snapshot().model_dump()
    with pytest.raises(ValueError, match='Prepare'):
        world.apply(SpellChoicesAction(unit_id=record.id, revision=view.revision, selection=bad))
    assert world.snapshot().model_dump() == before
    world.do('travel:loc.loft')
    assert not unit.spell_rest_pending
    with pytest.raises(ValueError, match='no longer pending'):
        world.apply(SpellChoicesAction(unit_id=record.id, revision=view.revision, selection=view.recommended))
