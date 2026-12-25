"""Rules Glossary → Short Rest / Long Rest; Classes, SRD_CC_v5.2.pdf. See NOTICE."""
import pytest

from adventure.world import WorldSession
from adventure.resources import advance_level, recover_short_rest, spend_hit_die
from models import CharacterDraft, WorldSnapshot
from srd.character import finalize_character
from srd.dice import Dice, ScriptedRng


def world():
    record = finalize_character(CharacterDraft(name='Resting', species_id='human',
        background_id='soldier', class_id='barbarian'))
    session = WorldSession(party=[record])
    unit = session._resource_units()[record.id]
    unit.hp = 1
    session.party_hp[unit.id] = (unit.hp, unit.hp_max)
    unit.feature_uses['rage'] = 0
    return session, unit


def test_short_rest_recovers_one_rage_and_offers_one_die_at_a_time():
    session, unit = world()
    before = session.elapsed_rounds
    session.do('short-rest:start')
    assert session.elapsed_rounds == before + 600
    assert unit.feature_uses['rage'] == 1 and unit.hp == 1
    session.dice = Dice(ScriptedRng([4]))
    session.do(f'short-rest:die:{unit.id}')
    assert unit.hp == 7 and unit.hit_dice_spent == 1
    with pytest.raises(ValueError, match='not available'):
        session.do(f'short-rest:die:{unit.id}')
    assert unit.hp == 7
    session.do('short-rest:finish')
    assert not session.short_rest_unit_ids


def test_rest_choices_and_spent_dice_survive_checkpoint_and_close_on_travel():
    session, unit = world()
    advance_level(unit, 3)
    session.party_hp[unit.id] = (1, unit.hp_max)
    session.do('short-rest:start')
    session.dice = Dice(ScriptedRng([1]))
    session.do(f'short-rest:die:{unit.id}')
    snap = WorldSnapshot.model_validate_json(session.snapshot().model_dump_json())
    restored = WorldSession(party=[s.record for s in session.party_slots], snapshot=snap)
    assert restored._resource_units()[unit.id].hit_dice_spent == 1
    assert restored.short_rest_unit_ids == [unit.id]
    restored.do('travel:loc.grain_store')
    assert restored.short_rest_unit_ids == []


def test_long_rest_restores_all_dice_and_leveling_adds_capacity_only():
    session, unit = world()
    unit.hit_dice_spent = 1
    advance_level(unit, 2)
    session.party_hp[unit.id] = (unit.hp, unit.hp_max)
    assert unit.hit_dice_spent == 1
    session.do('rest:long')
    assert unit.hit_dice_spent == 0


def test_minimum_healing_and_invalid_attempts_are_atomic():
    session, unit = world()
    unit.constitution = 3
    assert spend_hit_die(unit, Dice(ScriptedRng([1]))) == 1
    before = unit.model_dump()
    with pytest.raises(ValueError, match='No Hit Point Dice'):
        spend_hit_die(unit, Dice(ScriptedRng([])))
    assert unit.model_dump() == before


def test_recovery_does_not_refill_slots_or_every_feature():
    session, unit = world()
    unit.feature_uses = {'second_wind': 0, 'action_surge': 0, 'channel_divinity': 0,
        'wild_shape': 0, 'bardic': 0, 'sorcery_points': 0}
    unit.spell_slots_1 = 0
    recover_short_rest(unit)
    assert unit.feature_uses == {'second_wind': 1, 'action_surge': 1, 'channel_divinity': 1,
        'wild_shape': 1, 'bardic': 0, 'sorcery_points': 0}
    assert unit.spell_slots_1 == 0


def test_ongoing_damage_blocks_rest_before_any_time_or_recovery():
    session, unit = world()
    unit.conditions.append('acid_arrow')
    before = session.snapshot().model_dump()
    with pytest.raises(ValueError, match='not available'):
        session.do('short-rest:start')
    assert session.snapshot().model_dump() == before


def test_arcane_recovery_choice_is_once_per_long_rest_and_never_overfills():
    from adventure.resources import arcane_recovery_options, use_arcane_recovery
    record = finalize_character(CharacterDraft(name='Wizard', species_id='human',
        background_id='sage', class_id='wizard'))
    session = WorldSession(party=[record])
    unit = session._resource_units()[record.id]
    advance_level(unit, 4)
    session.party_hp[unit.id] = (unit.hp, unit.hp_max)
    unit.spell_slots_1 = 2
    unit.spell_slots_2 = 2
    assert set(arcane_recovery_options(unit)) == {(1, 0), (2, 0), (0, 1)}
    before = unit.model_dump()
    with pytest.raises(ValueError):
        use_arcane_recovery(unit, 1, 1)
    assert unit.model_dump() == before
    session.do('short-rest:start')
    session.do(f'short-rest:arcane:{unit.id}:0:1')
    assert (unit.spell_slots_1, unit.spell_slots_2) == (2, 3)
    assert not arcane_recovery_options(unit)
    session.do('short-rest:finish')
    session.do('short-rest:start')
    assert not arcane_recovery_options(unit)
    session.do('rest:long')
    unit.spell_slots_1 = 3
    assert arcane_recovery_options(unit) == [(1, 0)]
