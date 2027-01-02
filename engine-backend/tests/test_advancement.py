"""Level Advancement, rules/SRD_CC_v5.2.pdf; confirmation timing is user policy."""
import pytest

from adventure.world import WorldSession
from models import CharacterDraft, LevelUpAction, WorldSnapshot
from srd.character import finalize_character


def session():
    return WorldSession(party=[finalize_character(CharacterDraft(name=kit, species_id='human',
        background_id='sage', class_id=kit)) for kit in ('fighter', 'wizard')])


def confirm(world, index=0):
    view = world.to_state().advancement[index]
    action = LevelUpAction(unit_id=view.unit_id, target_level=view.target_level,
        revision=view.revision, selection=view.spells.recommended if view.spells else None,
        choices={group.id: group.recommended for group in view.choices})
    world.apply(action)
    return action


def test_xp_only_unlocks_and_confirmation_is_individual_and_once():
    world = session()
    before = {key: unit.model_dump() for key, unit in world._resource_units().items()}
    world._award('test', 600)
    assert all(v.ready for v in world.to_state().advancement)
    assert before == {key: unit.model_dump() for key, unit in world._resource_units().items()}
    action = confirm(world)
    assert [u.class_level for u in world._resource_units().values()] == [2, 1]
    checkpoint = world.snapshot().model_dump()
    with pytest.raises(ValueError):
        world.apply(action)
    assert world.snapshot().model_dump() == checkpoint


def test_invalid_choices_are_atomic_and_spending_is_preserved():
    world = session()
    wizard = list(world._resource_units().values())[1]
    wizard.spell_slots_1 = 0
    world._award('test', 600)
    view = world.to_state().advancement[1]
    invalid = view.spells.recommended.model_copy(deep=True)
    invalid.prepared = []
    before = world.snapshot().model_dump()
    with pytest.raises(ValueError):
        world.apply(LevelUpAction(unit_id=wizard.id, target_level=2, revision=view.revision, selection=invalid,
            choices={group.id: group.recommended for group in view.choices}))
    assert before == world.snapshot().model_dump()
    confirm(world, 1)
    wizard = world._resource_units()[wizard.id]
    assert wizard.class_level == 2 and wizard.spell_slots_1 == 1
    assert wizard.spell_selection_level == 2


def test_pending_survives_save_and_combat_does_not_upgrade():
    world = session()
    world._award('test', 600)
    snap = WorldSnapshot.model_validate_json(world.snapshot().model_dump_json())
    restored = WorldSession(party=[s.record for s in world.party_slots], snapshot=snap)
    assert all(v.ready and v.current_level == 1 for v in restored.to_state().advancement)
    view = restored.to_state().advancement[0]
    restored.do('travel:loc.grain_store')
    assert restored.mode == 'combat'
    assert restored.game.units[view.unit_id].class_level == 1
    with pytest.raises(ValueError, match='combat'):
        restored.apply(LevelUpAction(unit_id=view.unit_id, target_level=2, revision=view.revision))


def test_large_award_requires_sequential_confirmations_and_caps_at_twenty():
    world = session()
    world._award('test', 1_500_000)  # 375,000 XP each (> 355,000 for Level 20)
    assert world.party_level == 20
    for expected in range(2, 21):
        view = world.to_state().advancement[0]
        assert view.current_level == expected - 1 and view.ready and view.target_level == expected
        if expected in (4, 6, 8, 12, 14, 16, 19):
            feat_group = next(group for group in view.choices if group.id == 'ability_score_improvement')
            if expected == 19:
                assert any(opt.startswith('Boon of ') for opt in feat_group.options)
        confirm(world)
    view = world.to_state().advancement[0]
    assert view.current_level == 20 and not view.ready and view.next_level_xp is None
    assert world.party_xp == 1_500_000


@pytest.mark.parametrize('kit,count', [('wizard', 1), ('bard', 2), ('ranger', 1)])
def test_class_expertise_choices_apply_to_checks_and_survive_checkpoint(kit, count):
    from srd.checks import check_bonus, ability_for
    from srd.dice import ability_modifier
    record = finalize_character(CharacterDraft(name=kit, species_id='human', background_id='sage', class_id=kit))
    original_record = record.model_copy(deep=True)
    world = WorldSession(party=[record])
    world._award('test', 300)
    view = world.to_state().advancement[0]
    chosen = view.choices[0].recommended
    assert len(chosen) == count
    action = confirm(world)
    if kit == 'ranger':
        expected_languages = [*original_record.languages, *action.choices['languages']]
        assert world.party_slots[0].record.languages == expected_languages
    snapshot = WorldSnapshot.model_validate_json(world.snapshot().model_dump_json())
    restored = WorldSession(party=[original_record], snapshot=snapshot)
    unit = restored._resource_units()[record.id]
    for skill in chosen:
        assert skill in unit.expertise_skills
        assert check_bonus(unit, skill) == ability_modifier(getattr(unit, ability_for(skill))) + 4
    if kit == 'ranger':
        assert unit.languages == expected_languages


def test_jack_of_all_trades_does_not_add_to_proficient_skills_or_tools():
    from srd.checks import check_bonus
    from models import Unit, Vec3
    unit = Unit(id='bard', name='Bard', kind='mage', class_kit='bard', class_level=2,
        controller='player', position=Vec3(x=0, y=0), skills=['arcana'])
    assert check_bonus(unit, 'athletics') == 1
    assert check_bonus(unit, 'arcana') == 2
    assert check_bonus(unit, 'thieves_tools') == 0


def test_personal_record_keeps_confirmed_level_and_expertise(tmp_path, monkeypatch):
    import main
    from persist import JsonStore
    from srd.character import unit_from_character
    world = session()
    store = JsonStore(tmp_path)
    for slot in world.party_slots:
        store.put_character(slot.record)
    world._award('test', 600)
    confirm(world, 1)
    monkeypatch.setattr(main, 'world_session', world)
    monkeypatch.setattr(main, 'get_store', lambda: store)
    main._write_character_hp()
    stored = store.get_character(world.party_slots[1].id)
    fresh = unit_from_character(stored, (0, 0), 'N')
    original = world._resource_units()[stored.id]
    assert stored.class_level == fresh.class_level == 2
    assert fresh.expertise_skills == original.expertise_skills
    assert fresh.hp_max == original.hp_max


def test_stale_revision_and_rest_do_not_apply_pending_level():
    world = session()
    world._award('test', 600)
    view = world.to_state().advancement[0]
    before = world.snapshot().model_dump()
    with pytest.raises(ValueError, match='out of date'):
        world.apply(LevelUpAction(unit_id=view.unit_id, target_level=2, revision=view.revision + 1))
    assert before == world.snapshot().model_dump()
    world.do('rest:long')
    assert all(u.class_level == 1 for u in world._resource_units().values())
    assert all(v.ready for v in world.to_state().advancement)


def test_leveling_cannot_apply_permanent_gains_to_a_wild_shape_body():
    world = session()
    unit = next(iter(world._resource_units().values()))
    unit.wild_shape_backup = {'hp_max': unit.hp_max}
    world._award('test', 600)
    view = world.to_state().advancement[0]
    before = unit.model_dump()
    assert view.ready and not view.can_confirm
    with pytest.raises(ValueError, match='normal form'):
        world.apply(LevelUpAction(unit_id=unit.id, target_level=2, revision=view.revision))
    assert world._resource_units()[unit.id].model_dump() == before
