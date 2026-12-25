"""Creator regressions. Character Creation → Note Proficiencies, SRD_CC_v5.2.pdf; NOTICE."""
import pytest

from models import CharacterDraft
from srd.character import character_options, finalize_character
from srd.spell_access import recommended


def draft(**updates):
    return CharacterDraft(**dict(dict(name="Review", species_id="human", class_id="fighter",
                                     background_id="soldier"), **updates))


def test_explicit_class_picks_include_origin_skills_without_losing_choices():
    record = finalize_character(draft(class_skills=["perception", "survival"]))
    assert set(record.skills) == {"athletics", "intimidation", "perception", "survival"}


def test_elf_grant_is_independent_of_class_picks():
    record = finalize_character(draft(species_id="elf", lineage="wood_elf", keen_senses_skill="insight",
                                      class_skills=["perception", "survival"]))
    assert set(record.skills) == {"athletics", "intimidation", "perception", "survival", "insight"}


@pytest.mark.parametrize("picks", [["survival"], ["survival", "survival"], ["athletics", "survival"], ["arcana", "survival"]])
def test_invalid_class_picks_are_rejected(picks):
    with pytest.raises(ValueError):
        finalize_character(draft(class_skills=picks))


def test_preview_matches_create_without_writing_a_character(tmp_path):
    from main import create_character, preview_character
    from persist import JsonStore, set_store
    store = JsonStore(tmp_path)
    set_store(store)
    try:
        body = draft(class_skills=["perception", "survival"])
        preview = preview_character(body)
        assert store.list_characters() == []
        created = create_character(body).model_dump()
        created["id"] = "preview"
        assert preview["record"] == created
        assert preview["armor_class"] > 0
    finally:
        set_store(None)


def test_equipment_catalog_describes_every_package():
    for klass in character_options().classes:
        assert [item["id"] for item in klass.equipment_details] == klass.equipment_packages
        assert all((item["items"] or item["gold_gp"] > 0) and isinstance(item["gold_gp"], int)
                   for item in klass.equipment_details)
    barbarian = next(klass for klass in character_options().classes if klass.id == 'barbarian')
    gold_only = next(item for item in barbarian.equipment_details if item['id'] == 'B')
    assert gold_only['items'] == [] and gold_only['gold_gp'] == 75


def test_only_point_buy_is_offered_and_every_suggestion_spends_27():
    # Character Creation → Generate Your Scores, Point Cost; rules/SRD_CC_v5.2.pdf.
    options = character_options()
    assert [method.id for method in options.score_methods] == ["point_buy"]
    for klass in options.classes:
        assert sum(options.point_buy_costs[score] for score in klass.suggested_scores.values()) == 27
        assert set(klass.suggested_scores) == set(options.abilities)


def test_new_recommendations_favor_supported_cantrips_but_preserve_existing():
    from srd.abilities import ABILITIES
    from models import SpellSelection
    choices = recommended("wizard")
    assert all(not ABILITIES[key].disabled_reason for key in choices.cantrips)
    previous = SpellSelection(cantrips=["fire_bolt", "light", "mage_hand"], prepared=choices.prepared,
                              spellbook=choices.spellbook)
    assert recommended("wizard", previous=previous).cantrips == previous.cantrips
