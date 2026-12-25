"""BM26a actual district advancement/resource consumers with SYNTHETIC XP.

Rules: Character Advancement; Cleric/Sorcerer/Fighter Features and Life/Draconic
Spells, rules/SRD_CC_v5.2.pdf (NOTICE). These are backend foundation checks, not
earned-player acceptance or a claim that later feature/spell consumers shipped.
"""
from copy import deepcopy

import pytest

from adventure.advancement import preview
from adventure.district_progression import advancement_views
from adventure.progression import advancement_cap, apply_class_level, level_for_xp
from adventure.resources import advance_level, arena_copy, durable_copy, recover, recover_short_rest
from models import DroppedHeldItem, LevelUpAction, SpellSelection, Vec2
from srd.character import unit_from_character
from srd.feature_rules import sync_subclass_passives
from srd.spell_access import always_prepared, eligible, limits, pending_view
from test_district_progression import action_for, quartet
from test_campaign import resume


def attained_four(root):
    session = quartet(root, xp=6500)  # SYNTHETIC threshold; normal sequential commits.
    for _ in range(3):
        for hero in ('fighter', 'sorcerer', 'cleric', 'rogue'):
            session.level_up(action_for(session, hero), expected_revision=session.state.revision)
    assert all(u.class_level == 4 for u in session.state.party.units.values())
    return session


def level_five_action(session, hero):
    view = next(v for v in advancement_views(session) if v.unit_id == hero)
    return LevelUpAction(unit_id=hero, target_level=view.target_level, revision=view.revision,
        choices={g.id: g.recommended for g in view.choices if not g.optional and not g.requires_option},
        selection=view.spells.recommended if view.spells else None)


def test_xp_and_actual_build_control_the_fifth_level(tmp_path):
    assert level_for_xp(6499, 1) == 4
    assert level_for_xp(6500, 1) == 5
    assert level_for_xp(14000, 1) == 6
    session = attained_four(tmp_path)
    unit = session.state.party.units['fighter']
    assert advancement_cap(unit) == 12
    assert preview(unit, 4, 6499, 1, True).target_level == 4
    other = unit.model_copy(deep=True)
    other.subclass = 'unsupported'
    view = preview(other, 5, 6500, 1, True)
    assert advancement_cap(other) == 4 and view.target_level == 4
    with pytest.raises(ValueError, match='Level 5\\+ currently supports'):
        advance_level(other, 5)


def test_l4_feat_and_spell_choices_must_finish_before_five(tmp_path):
    session = attained_four(tmp_path)
    fighter = session.state.party.units['fighter'].model_copy(deep=True)
    fighter.level_four_feat = ''  # SYNTHETIC incomplete earlier-choice probe.
    view = preview(fighter, 5, 6500, 1, True)
    assert view.ready and view.target_level == 4
    assert any(g.id == 'ability_score_improvement' for g in view.choices)
    sorcerer = session.state.party.units['sorcerer'].model_copy(deep=True)
    sorcerer.spell_selection_level = 3
    view = preview(sorcerer, 5, 6500, 1, True)
    assert not view.can_confirm and view.reason == 'Finish your earlier spell choices first.'


def test_real_quartet_confirm_preserves_spending_inventory_and_survives_resume(tmp_path):
    session = attained_four(tmp_path)
    old = {}
    for hero, unit in session._work.state.party.units.items():
        unit.hp -= 3
        session._work.state.party.records[hero].hp = unit.hp
        unit.hit_dice_spent = 2
        if hero in {'cleric', 'sorcerer'}:
            unit.spell_slots_1 = 1
            unit.spell_slots_2 = 0
        if hero == 'sorcerer':
            unit.feature_uses['sorcery_points'] = 1
        old[hero] = deepcopy(unit)
    before_records = deepcopy(session.state.party.records)
    for hero in ('fighter', 'sorcerer', 'cleric', 'rogue'):
        request = level_five_action(session, hero)
        session.level_up(request, expected_revision=session.state.revision)
        unit, record = session.state.party.units[hero], session.state.party.records[hero]
        assert unit.class_level == record.class_level == 5 and unit.proficiency_bonus == 3
        assert unit.hp_max - unit.hp == 3 and unit.hit_dice_spent == 2
        assert record.carried == before_records[hero].carried
        assert record.equipped == before_records[hero].equipped
        assert unit.attack_bonus == old[hero].attack_bonus + 1
        if hero in {'cleric', 'sorcerer'}:
            assert (unit.spell_slots_1, unit.spell_slots_2, unit.spell_slots_3) == (1, 0, 2)
            assert (unit.spell_slots_1_max, unit.spell_slots_2_max, unit.spell_slots_3_max) == (4, 3, 2)
            assert len(unit.spell_selection.prepared) == 9
            assert set(old[hero].spell_selection.prepared) <= set(unit.spell_selection.prepared)
        if hero == 'sorcerer':
            assert unit.feature_uses['sorcery_points'] == 2  # three earlier uses remain spent
        restored = resume(session, tmp_path)
        assert restored.state.party == session.state.party
        before = session.state.model_dump(mode='json')
        with pytest.raises(ValueError):
            session.level_up(request, expected_revision=session.state.revision)
        assert session.state.model_dump(mode='json') == before


def test_projection_pb_and_existing_offhand_bonus_change_once(tmp_path):
    session = attained_four(tmp_path)
    unit = session.state.party.units['rogue']
    unit.offhand_profile = {'attack_bonus': 6, 'damage_modifier': 3}  # SYNTHETIC held profile
    advance_level(unit, 5)
    assert unit.offhand_profile == {'attack_bonus': 7, 'damage_modifier': 3}
    bonus = unit.attack_bonus
    apply_class_level(unit, 5)
    assert unit.attack_bonus == bonus and unit.offhand_profile['attack_bonus'] == 7
    record = session.state.party.records['rogue'].model_copy(deep=True)
    record.class_level = 5
    projected = unit_from_character(record, (0, 0), 'S')
    assert projected.proficiency_bonus == 3
    assert projected.attack_bonus == unit.attack_bonus


def test_dead_and_drained_advancement_does_not_heal_or_revive(tmp_path):
    session = attained_four(tmp_path)
    for hero in ('fighter', 'sorcerer'):
        unit = session.state.party.units[hero]
        unit.dead, unit.hp = True, 0
        unit.hp_max_reduction = 4
        before = unit.hp_max
        advance_level(unit, 5)
        assert unit.dead and unit.hp == 0 and unit.hp_max > before
        assert unit.hp_max_reduction == 4


@pytest.mark.parametrize('hero', ['fighter', 'sorcerer'])
def test_dead_positive_hp_is_retained_through_actual_advancement(tmp_path, hero):
    session = attained_four(tmp_path)
    unit = session._work.state.party.units[hero]
    # SYNTHETIC inconsistent but valid stored Unit; no advancement resurrection.
    unit.dead, unit.hp = True, 1
    unit.death_round, unit.death_cause = 17, 'combat'
    unit.hp_max_reduction = 4
    before_max = unit.hp_max
    session.level_up(level_five_action(session, hero), expected_revision=session.state.revision)
    current = session.state.party.units[hero]
    assert current.class_level == 5 and current.dead and current.hp == 1
    assert current.hp_max > before_max and current.hp_max_reduction == 4
    assert current.death_round == 17 and current.death_cause == 'combat'


def test_dead_draconic_passive_projection_only_increases_maximum(tmp_path):
    unit = attained_four(tmp_path).state.party.units['sorcerer']
    unit.dead, unit.hp, unit.class_level = True, 1, 5
    before_max = unit.hp_max
    sync_subclass_passives(unit)
    assert unit.dead and unit.hp == 1 and unit.hp_max == before_max + 1
    sync_subclass_passives(unit)
    assert unit.hp == 1 and unit.hp_max == before_max + 1


@pytest.mark.parametrize('level', [4, 5])
def test_fresh_fighter_projection_has_printed_second_wind_capacity(tmp_path, level):
    record = attained_four(tmp_path).state.party.records['fighter']
    record.class_level = level
    projected = unit_from_character(record, (0, 0), 'S')
    # Fighter Features / Second Wind, rules/SRD_CC_v5.2.pdf p47.
    assert projected.feature_uses['second_wind'] == 3


def test_fighter_advancement_does_not_refund_spent_second_wind(tmp_path):
    unit = attained_four(tmp_path).state.party.units['fighter']
    unit.feature_uses['second_wind'] = 0
    advance_level(unit, 5)
    assert unit.feature_uses['second_wind'] == 0


def test_slot_excess_copies_and_rest_follow_the_same_durable_owner(tmp_path):
    session = attained_four(tmp_path)
    unit = session.state.party.units['sorcerer']
    unit.spell_slots_1 = unit.spell_slots_1_max + 1  # SYNTHETIC Font-created excess
    unit.dropped_weapon = True
    unit.dropped_held_items = [DroppedHeldItem(item_id='shortsword', held_slot='main_hand', position=Vec2(x=2, y=3))]
    advance_level(unit, 5)
    assert unit.spell_slots_1 == 5
    unit.spell_slots_3 = 0
    unit.sorcerous_restoration_used = True
    saved = durable_copy(unit)
    assert saved.dropped_weapon and saved.dropped_held_items[0].position is None
    assert unit.dropped_held_items[0].position == Vec2(x=2, y=3)
    placed = arena_copy(saved, unit)
    assert placed.spell_slots_3 == 0 and placed.sorcerous_restoration_used
    assert placed.dropped_held_items[0].position is None
    recover_short_rest(placed)
    assert placed.spell_slots_3 == 0 and placed.sorcerous_restoration_used
    recover(placed, placed.model_copy(deep=True))
    assert placed.spell_slots_3 == 2 and not placed.sorcerous_restoration_used
    assert placed.spell_slots_1 == 4 and placed.dropped_weapon and placed.dropped_held_items


def test_preparation_counts_and_additional_pairs_do_not_unlock_other_rank_three_spells():
    assert limits('sorcerer', 5) == (5, 9, 0)
    assert limits('cleric', 5) == (4, 9, 0)
    assert limits('cleric', 5, divine_order='thaumaturge') == (5, 9, 0)
    assert limits('wizard', 5) == (4, 9, 14)
    assert limits('bard', 5) == (3, 9, 0)
    assert limits('druid', 5) == (3, 9, 0)
    assert limits('paladin', 5) == (0, 6, 0)
    assert limits('ranger', 5) == (0, 6, 0)
    assert {'mass_healing_word', 'revivify'} <= set(always_prepared('cleric', 5))
    assert {'fear', 'fly'} <= set(always_prepared('sorcerer', 5))
    assert {'aid', 'zone_of_truth', 'find_steed'} <= set(always_prepared('paladin', 5))
    assert 'spirit_guardians' in eligible('cleric', 5)
    assert 'fireball' in eligible('wizard', 5)
    assert limits('wizard', 6) == (4, 10, 16)
    with pytest.raises(ValueError):
        limits('wizard', 13)


@pytest.mark.parametrize('fault', ['insufficient_xp', 'wrong_subclass', 'skip_level', 'stale', 'missing_spells', 'wrong_count'])
def test_invalid_fifth_review_preserves_state_rng_and_disk(tmp_path, fault):
    session = attained_four(tmp_path)
    hero = 'sorcerer'
    if fault == 'insufficient_xp':
        session._work.state.party.records[hero].xp = 6499  # SYNTHETIC boundary fault.
    elif fault == 'wrong_subclass':
        session._work.state.party.units[hero].subclass = 'unsupported'
        session._work.state.party.records[hero].subclass = 'unsupported'
    action = level_five_action(session, hero)
    action.target_level = 6 if fault == 'skip_level' else 5
    if fault == 'stale':
        action.revision += 1
    elif fault == 'missing_spells':
        action.selection = None
    elif fault == 'wrong_count':
        action.selection.prepared = []
    before, rng = session.state, session.rng_state()
    disk = session._store.get(session.instance_id)
    with pytest.raises(ValueError):
        session.level_up(action, expected_revision=before.revision)
    assert session.state == before and session.rng_state() == rng
    assert session._store.get(session.instance_id) == disk


def test_explicit_caller_cap_can_only_lower_the_actual_build_limit(tmp_path):
    session = attained_four(tmp_path)
    unit = session.state.party.units['fighter']
    legacy = preview(unit, 5, 6500, 1, True, level_cap=4)
    assert legacy.target_level == 4 and legacy.next_level_xp is None
    raised = preview(unit, 5, 6500, 1, True, level_cap=20)
    assert raised.target_level == 5
    unit.subclass = 'unsupported'
    assert preview(unit, 5, 6500, 1, True, level_cap=20).target_level == 4
