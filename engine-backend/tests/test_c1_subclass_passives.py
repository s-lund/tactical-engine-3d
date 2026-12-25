"""Life Domain, Draconic Sorcery, Evoker; rules/SRD_CC_v5.2.pdf; NOTICE."""
from adventure.resources import advance_level
from combat import effective_ac
from models import CharacterDraft, CastAction, Unit
from srd.character import finalize_character, unit_from_character
from srd.feature_rules import sync_subclass_passives
from srd.dice import ScriptedRng
from test_status_spells import battle


def test_draconic_hp_preserves_damage_and_does_not_stack_on_review():
    record = finalize_character(CharacterDraft(name='Dragon', species_id='human',
        background_id='sage', class_id='sorcerer'))
    unit = unit_from_character(record, (0, 0), 'N')
    unit.hp -= 2
    advance_level(unit, 3)
    assert unit.subclass == 'draconic_sorcery' and unit.draconic_hp_levels == 3
    assert unit.hp_max - unit.hp == 2
    before = unit.hp_max
    sync_subclass_passives(unit)
    assert unit.hp_max == before
    unit = Unit.model_validate_json(unit.model_dump_json())
    advance_level(unit, 4)
    assert unit.hp_max == before + 4 + (unit.constitution - 10) // 2 + 1
    assert unit.hp_max - unit.hp == 2 and unit.draconic_hp_levels == 4


def test_draconic_character_reconstruction_keeps_hp_and_best_unarmored_ac():
    record = finalize_character(CharacterDraft(name='Dragon', species_id='human',
        background_id='sage', class_id='sorcerer'))
    unit = unit_from_character(record, (0, 0), 'N')
    advance_level(unit, 3)
    for field in ('class_level', 'subclass', 'draconic_hp_levels', 'hp', 'hp_max'):
        setattr(record, field, getattr(unit, field))
    rebuilt = unit_from_character(record, (0, 0), 'N')
    assert rebuilt.hp_max == unit.hp_max
    rebuilt.dexterity, rebuilt.charisma, rebuilt.armor_category, rebuilt.armor_class = 14, 18, 'none', 12
    assert effective_ac(rebuilt) == 16
    rebuilt.conditions = ['mage_armor']
    assert effective_ac(rebuilt) == 16
    rebuilt.armor_category, rebuilt.armor_class, rebuilt.conditions = 'heavy', 18, []
    assert effective_ac(rebuilt) == 18


def test_life_healing_bonus_requires_a_slot_and_is_not_added_to_channel_divinity():
    game, caster, _ = battle([1] * 20)
    caster.class_kit, caster.class_level, caster.subclass = 'cleric', 3, 'life_domain'
    caster.granted_abilities = ['cure_wounds', 'divine_spark_heal']
    caster.spell_slots_1 = 2
    caster.hp, caster.hp_max, caster.wisdom = 1, 100, 10
    caster.spellcasting_ability = 'wisdom'
    game.apply(CastAction(unit_id=caster.id, ability_id='cure_wounds', target_id=caster.id))
    assert caster.hp == 6  # 2d8=2 + 3 Disciple of Life.
    assert caster.spell_slots_1 == 1
    from srd.feature_rules import disciple_healing
    from srd.abilities import get_ability
    assert disciple_healing(caster, get_ability('divine_spark_heal')) == 0


def test_potent_cantrip_miss_deals_half_damage_even_on_natural_one():
    game, caster, enemy = battle([1, 1, 7])
    caster.class_kit, caster.class_level, caster.subclass = 'wizard', 3, 'evoker'
    caster.granted_abilities = ['fire_bolt']
    old = enemy.hp
    game.apply(CastAction(unit_id=caster.id, ability_id='fire_bolt', target_id=enemy.id))
    assert enemy.hp == old - 3
    assert game.to_state().playback.damage == 3
    assert any('Potent Cantrip' in line.text for line in game.combat_log)


def test_potent_successful_save_has_no_mockery_rider_and_applies_resistance():
    game, caster, enemy = battle([20, 5])
    caster.class_kit, caster.class_level, caster.subclass = 'wizard', 3, 'evoker'
    caster.granted_abilities = ['vicious_mockery']
    enemy.damage_resistances = ['psychic']
    old = enemy.hp
    game.apply(CastAction(unit_id=caster.id, ability_id='vicious_mockery', target_id=enemy.id))
    assert enemy.hp == old - 1  # floor(5/2) then Resistance.
    assert 'vicious_mockery' not in enemy.conditions


def test_non_evoker_misses_do_not_roll_or_deal_potent_damage():
    game, caster, enemy = battle([1])
    caster.granted_abilities = ['fire_bolt']
    old = enemy.hp
    game.rng = ScriptedRng([1, 1])
    game.apply(CastAction(unit_id=caster.id, ability_id='fire_bolt', target_id=enemy.id))
    assert enemy.hp == old


def test_legacy_world_backfill_preserves_damage_once_through_checkpoint():
    from adventure.world import WorldSession
    from models import WorldSnapshot
    record = finalize_character(CharacterDraft(name='Legacy Dragon', species_id='human',
        background_id='sage', class_id='sorcerer'))
    record.class_level, record.hp_max, record.hp = 3, 20, 12
    world = WorldSession(party=[record])
    unit = world._resource_units()[record.id]
    assert (unit.hp, unit.hp_max, unit.draconic_hp_levels) == (15, 23, 3)
    restored = WorldSession(party=[record], snapshot=WorldSnapshot.model_validate_json(world.snapshot().model_dump_json()))
    for _ in range(3):
        same = restored._resource_units()[record.id]
        assert (same.hp, same.hp_max) == (15, 23)
