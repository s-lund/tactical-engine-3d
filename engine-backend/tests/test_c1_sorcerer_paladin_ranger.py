"""Classes → Sorcerer / Paladin / Ranger, rules/SRD_CC_v5.2.pdf; see NOTICE."""
import pytest

from adventure.progression import apply_class_level
from adventure.resources import recover, recover_short_rest
from game import GameSession, _hero
from models import CastAction, AttackAction, DecideAction, SelectAction, SettleCombatAction, Unit, Vec3
from srd.dice import ScriptedRng


def arena(kit='sorcerer', rolls=None):
    game = GameSession(rng=ScriptedRng(rolls or [10] * 100))
    actor = apply_class_level(_hero('hero', 'Hero', 'fighter', (5, 5), 'N'), 1)
    actor.class_kit = kit
    actor.class_level = 1
    actor.spellcasting_ability = 'charisma' if kit != 'ranger' else 'wisdom'
    actor.charisma = 16
    actor.granted_abilities = ['fire_bolt', 'cure_wounds', 'burning_hands', 'hold_person', 'charm_person',
        'invisibility', 'innate_sorcery', 'font_convert_slot', 'font_create_slot']
    actor.feature_uses['innate_sorcery'] = 2
    apply_class_level(actor, 3)
    enemy = Unit(id='enemy', name='Enemy', kind='goblin_spear', controller='ai',
        position=Vec3(x=5, y=4, z=0), hp=50, hp_max=50, armor_class=12, creature_type='undead')
    game.units = {actor.id: actor, enemy.id: enemy}
    game.deployment_pending = False
    game.show_deployment_zone = False
    game.deployment_zone = frozenset()
    game.selected_unit_id = actor.id
    game._pending = None
    game._playback_queue = []
    return game, actor, enemy


def decide(game, option='use', allocations=None):
    return game.apply(DecideAction(decision_id=game.pending_decision.id, option_id=option, allocations=allocations or {}))


def settle(game):
    while game._pending:
        game.apply(SettleCombatAction())


def test_metamagic_selection_and_one_replacement():
    from adventure.level_choices import apply_level_choices, choices_for
    game, actor, _ = arena()
    apply_level_choices(actor, 3, {'metamagic': ['careful', 'seeking']})
    assert actor.metamagic_choices == ['careful', 'seeking']
    before = dict(actor.feature_uses)
    with pytest.raises(ValueError, match='at most one'):
        apply_level_choices(actor, 4, {'ability_score_improvement': next(g.recommended for g in choices_for(actor, 4) if g.id == 'ability_score_improvement'),
                                      'metamagic_replace': ['extended', 'distant']})
    assert actor.feature_uses == before


def test_distant_touch_readiness_no_spend_and_invalid_cast_atomic():
    from srd.abilities import get_ability, legal_targets
    game, actor, enemy = arena()
    actor.metamagic_choices = ['distant', 'extended']
    actor.hp -= 1
    game.apply(CastAction(unit_id='hero', ability_id='metamagic_distant'))
    assert actor.feature_uses['sorcery_points'] == 3
    ally = actor.model_copy(deep=True, update={'id': 'ally', 'position': Vec3(x=11, y=5, z=0)})
    game.units['ally'] = ally
    assert ally in legal_targets(actor, get_ability('cure_wounds'), game.units.values())
    with pytest.raises(ValueError):
        game.apply(CastAction(unit_id='hero', ability_id='cure_wounds', target_id='enemy'))
    assert game.units['hero'].feature_uses['sorcery_points'] == 3


def test_empowered_exact_dice_and_stale_rejection():
    game, actor, enemy = arena(rolls=[15, 1, 8, 7])
    actor.metamagic_choices = ['empowered', 'extended']
    enemy.position.y = 1
    game.apply(CastAction(unit_id='hero', ability_id='fire_bolt', target_id=enemy.id))
    assert game.pending_decision.label == 'Empowered Spell'
    assert game.units[enemy.id].hp == 50
    action = DecideAction(decision_id=game.pending_decision.id, option_id='use', allocations={'0': 1})
    game.apply(action)
    assert game.units['hero'].feature_uses['sorcery_points'] == 2
    assert game.units[enemy.id].hp == 42
    with pytest.raises(ValueError):
        game.apply(action)
    assert game.units[enemy.id].hp == 42


def test_seeking_keeps_new_d20_and_can_combine_empowered():
    game, actor, enemy = arena(rolls=[2, 15, 1, 8])
    enemy.position.y = 1
    actor.metamagic_choices = ['seeking', 'empowered']
    game.apply(CastAction(unit_id='hero', ability_id='fire_bolt', target_id=enemy.id))
    assert game.pending_decision.label == 'Seeking Spell'
    decide(game)
    assert game.pending_decision.label == 'Empowered Spell'
    decide(game, allocations={'0': 1})
    assert game.units['hero'].feature_uses['sorcery_points'] == 1
    assert game.units[enemy.id].hp == 42


def test_font_capacity_l2_and_unlimited_created_slots_recovery():
    game, actor, _ = arena()
    actor.feature_uses['sorcery_points'] = 1
    game.apply(CastAction(unit_id='hero', ability_id='font_convert_slot_2'))
    assert actor.feature_uses['sorcery_points'] == 3 and actor.spell_slots_2 == 1
    settle(game)
    actor.spell_slots_1 = actor.spell_slots_1_max + 3
    game.apply(CastAction(unit_id='hero', ability_id='font_create_slot'))
    assert actor.spell_slots_1 == actor.spell_slots_1_max + 4
    recover(actor, actor.model_copy(deep=True))
    assert actor.spell_slots_1 == actor.spell_slots_1_max
    assert actor.feature_uses['sorcery_points'] == 3


def test_divine_sense_through_wall_and_incapacitation_and_recovery():
    from srd.hunter_devotion import sense
    game, actor, enemy = arena('paladin')
    enemy.concealed = True
    game.apply(CastAction(unit_id='hero', ability_id='divine_sense'))
    assert actor.feature_uses['channel_divinity'] == 1
    assert enemy in sense(actor, game.units.values())
    actor.conditions.append('incapacitated')
    game.to_state()
    assert not sense(actor, game.units.values())
    actor.conditions.remove('incapacitated')
    recover_short_rest(actor)
    assert actor.feature_uses['channel_divinity'] == 2


def test_sacred_weapon_attack_and_radiant_choice():
    game, actor, enemy = arena('paladin', [10, 4, 4, 4, 4])
    actor.origin_feat = ''
    enemy.damage_immunities = ['slashing']
    game.apply(AttackAction(unit_id=actor.id, target_id=enemy.id))
    assert game.pending_decision.label == 'Sacred Weapon'
    decide(game)
    assert game.pending_decision.label == 'Sacred Weapon damage'
    decide(game, 'radiant')
    assert game.units[enemy.id].hp < 50
    assert game.units[actor.id].feature_uses['channel_divinity'] == 1


def test_hunters_lore_and_rest_choice():
    from srd.hunter_devotion import lore
    from adventure.level_choices import apply_level_choices
    game, actor, enemy = arena('ranger')
    actor.concentrating_ability = 'hunters_mark'
    actor.concentration_target_ids = [enemy.id]
    enemy.damage_immunities = ['poison']
    assert 'poison' in lore(actor, enemy)
    apply_level_choices(actor, 3, {'hunters_prey': ['colossus_slayer']})
    with pytest.raises(ValueError):
        apply_level_choices(actor, 3, {'hunters_prey': ['horde_breaker']})
    recover_short_rest(actor)
    apply_level_choices(actor, 3, {'hunters_prey': ['horde_breaker']})
    assert actor.hunters_prey == 'horde_breaker'


def test_quickened_cost_and_no_second_leveled_spell():
    game, actor, enemy = arena(rolls=[15, 5] * 10)
    actor.metamagic_choices = ['quickened', 'extended']
    enemy.position.y = 1
    game.apply(CastAction(unit_id=actor.id, ability_id='metamagic_quickened'))
    game.apply(CastAction(unit_id=actor.id, ability_id='fire_bolt', target_id=enemy.id))
    assert actor.action_available and not actor.bonus_available
    assert actor.feature_uses['sorcery_points'] == 1
    settle(game)
    with pytest.raises(ValueError):
        game.apply(CastAction(unit_id=actor.id, ability_id='charm_person', target_id=enemy.id))


def test_extended_duration_and_concentration_advantage():
    game, actor, enemy = arena(rolls=[2, 18])
    actor.metamagic_choices = ['extended', 'distant']
    game.apply(CastAction(unit_id=actor.id, ability_id='metamagic_extended'))
    game.apply(CastAction(unit_id=actor.id, ability_id='invisibility', target_id=actor.id))
    assert actor.concentration_rounds_left == 1200
    assert actor.extended_concentration
    from srd.dice import Dice
    game._concentration_damage(actor, 10, Dice(game.rng))
    assert actor.concentrating_ability == 'invisibility'


def test_twinned_hold_person_uses_level_two_slot_for_two_targets():
    game, actor, enemy = arena(rolls=[2, 2])
    actor.metamagic_choices = ['twinned', 'distant']
    enemy.creature_type = 'humanoid'
    other = enemy.model_copy(deep=True, update={'id': 'other', 'position': Vec3(x=6,y=4,z=0)})
    game.units[other.id] = other
    slots = actor.spell_slots_2
    game.apply(CastAction(unit_id=actor.id, ability_id='metamagic_twinned'))
    preview = game.apply(CastAction(unit_id=actor.id, ability_id='hold_person'))
    assert preview.cast_target_limit == 2
    game.apply(CastAction(unit_id=actor.id, ability_id='hold_person', target_ids=[enemy.id,other.id], confirm=True))
    assert actor.spell_slots_2 == slots - 1
    assert actor.feature_uses['sorcery_points'] == 2
    assert set(actor.concentration_target_ids) == {enemy.id,other.id}
    assert all('paralyzed' in u.conditions for u in (enemy, other))


def test_heightened_initial_and_repeat_save():
    game, actor, enemy = arena(rolls=[18, 2, 18, 2])
    actor.metamagic_choices = ['heightened', 'distant']
    enemy.creature_type = 'humanoid'
    game.apply(CastAction(unit_id=actor.id, ability_id='metamagic_heightened'))
    game.apply(CastAction(unit_id=actor.id, ability_id='hold_person', target_id=enemy.id))
    assert game.pending_decision.label == 'Heightened Spell'
    assert {a.unit_id for a in game.pending_decision.allocations} == {enemy.id}
    decide(game, allocations={enemy.id:1})
    actor, enemy = game.units['hero'], game.units['enemy']
    assert 'paralyzed' in enemy.conditions
    assert actor.feature_uses['sorcery_points'] == 1
    game.initiative_order = ['hero','enemy']
    game.active_unit_id = 'enemy'
    game._end_individual_turn(enemy)
    assert 'paralyzed' in enemy.conditions


def test_careful_area_does_not_hurt_protected_recipient():
    from models import Vec2
    game, actor, enemy = arena(rolls=[3, 3, 3, 2])
    actor.metamagic_choices = ['careful', 'distant']
    game.apply(CastAction(unit_id=actor.id, ability_id='metamagic_careful'))
    game.apply(CastAction(unit_id=actor.id, ability_id='burning_hands', target=Vec2(x=5,y=2), confirm=True))
    assert game.pending_decision.label == 'Careful Spell'
    decide(game, allocations={enemy.id:1})
    assert game.units[enemy.id].hp == 50
    assert game.units[actor.id].feature_uses['sorcery_points'] == 2


def test_transmuted_damage_respects_new_resistance():
    game, actor, enemy = arena(rolls=[15, 8])
    actor.metamagic_choices = ['transmuted', 'distant']
    enemy.position.y = 1
    enemy.damage_immunities = ['fire']
    enemy.damage_vulnerabilities = ['cold']
    game.apply(CastAction(unit_id=actor.id, ability_id='metamagic_transmuted'))
    game.apply(CastAction(unit_id=actor.id, ability_id='fire_bolt', target_id=enemy.id))
    assert game.pending_decision.label == 'Transmuted Spell'
    assert 'fire' not in {option.id for option in game.pending_decision.options}
    decide(game,'cold')
    assert game.units[enemy.id].hp == 34


def test_horde_breaker_full_modifier_no_action_or_bonus_cost():
    game, actor, enemy = arena('ranger', [15, 4, 4, 15, 4, 4])
    actor.origin_feat = ''
    actor.hunters_prey = 'horde_breaker'
    actor.mastery_weapons = []
    other = enemy.model_copy(deep=True, update={'id':'other','position':Vec3(x=6,y=5,z=0)})
    game.units[other.id] = other
    game.apply(AttackAction(unit_id=actor.id,target_id=enemy.id))
    settle(game)
    assert game.pending_decision.label == 'Horde Breaker'
    decide(game,other.id)
    assert game.units[other.id].hp == game.units[enemy.id].hp
    assert game.units[actor.id].bonus_available
    assert not game.units[actor.id].action_available
    assert set(game.units[actor.id].attacked_this_turn) == {enemy.id,other.id}


def test_c2_subclass_access_and_innate_spell_scope_survive_record_roundtrip():
    from models import CharacterDraft, CharacterRecord
    from srd.character import finalize_character, unit_from_character
    from srd.abilities import granted_ability_ids_for, unit_spell_save_dc
    from srd.spell_access import always_prepared
    for kit, expected in [('sorcerer', {'chromatic_orb', 'dragons_breath', 'alter_self'}),
                          ('paladin', {'protection_from_evil_and_good', 'shield_of_faith', 'divine_smite'})]:
        record = finalize_character(CharacterDraft(name=kit, class_id=kit, species_id='human', background_id='sage'))
        record.class_level = 3
        record.metamagic_choices = ['careful', 'seeking'] if kit == 'sorcerer' else []
        restored = CharacterRecord.model_validate_json(record.model_dump_json())
        unit = unit_from_character(restored, (0,0), 'N')
        assert expected <= set(granted_ability_ids_for(unit))
        if kit == 'sorcerer':
            assert 'command' in always_prepared(kit, 3)  # C2 resolver remains separately deferred.
            assert unit.metamagic_choices == ['careful', 'seeking']
            before = unit_spell_save_dc(unit, 'chromatic_orb')
            unit.conditions.append('innate_sorcery')
            assert unit_spell_save_dc(unit, 'chromatic_orb') == before + 1
            assert unit_spell_save_dc(unit, 'cure_wounds') == before


def test_sacred_light_persists_while_carried_but_ends_when_dropped():
    from srd.hunter_devotion import sacred_active
    game, actor, _ = arena('paladin')
    actor.equipment_managed = True
    actor.sacred_weapon = {'weapon': 'Longsword', 'weapon_id': 'longsword'}
    actor.carried_weapon_ids = ['longsword', 'spear']
    actor.equipped_weapon_id = 'spear'
    actor.timed_conditions['sacred_weapon'] = 100
    assert not sacred_active(actor)
    assert game.to_state().bright_light_tiles
    actor.carried_weapon_ids.remove('longsword')
    assert not game.to_state().bright_light_tiles


def test_colossus_once_per_turn_and_critical_dice():
    game, actor, enemy = arena('ranger', [20, 4, 4, 3, 3, 3, 3])
    actor.origin_feat = ''
    actor.hunters_prey = 'colossus_slayer'
    enemy.hp = 49
    game.apply(AttackAction(unit_id=actor.id, target_id=enemy.id))
    assert game.pending_decision.label == 'Colossus Slayer'
    assert '2d8' in game.pending_decision.detail
    decide(game)
    assert 'colossus:hero' in game._sneak_used_this_turn
    from srd.hunter_devotion import colossus
    from srd.dice import Dice
    assert colossus(game, game.units['hero'], game.units['enemy'], Dice(game.rng), True) == 0


def test_fighting_style_replacement_removes_defense_and_old_cantrip_grants():
    from adventure.level_choices import apply_level_choices
    from srd.spell_access import recommended, grant_selection
    game, actor, _ = arena('paladin')
    actor.spell_selection = recommended('paladin', 3)
    grant_selection(actor)
    ac = actor.armor_class
    apply_level_choices(actor, 3, {'fighting_style': ['blessed_warrior']})
    assert actor.armor_class == ac - 1
    assert 'guidance' in actor.granted_abilities
    from adventure.level_choices import choices_for
    feat = next(g.recommended for g in choices_for(actor, 4) if g.id == 'ability_score_improvement')
    apply_level_choices(actor, 4, {'ability_score_improvement': feat, 'fighting_style': ['archery']})
    assert 'guidance' not in actor.granted_abilities


def test_transmuted_acid_arrow_tick_retains_its_cast_after_another_cast():
    game, actor, enemy = arena(rolls=[15, 4, 4, 4, 4, 3, 3])
    actor.granted_abilities.append('acid_arrow')
    actor.metamagic_choices = ['transmuted', 'distant']
    enemy.position.y = 1
    enemy.damage_immunities = ['acid']
    game.apply(CastAction(unit_id=actor.id, ability_id='metamagic_transmuted'))
    game.apply(CastAction(unit_id=actor.id, ability_id='acid_arrow', target_id=enemy.id))
    decide(game, 'cold')
    actor, enemy = game.units['hero'], game.units['enemy']
    hp = enemy.hp
    actor.spell_modifiers['acid_arrow'] = {'damage_type': 'acid'}
    game._acid_arrow_tick(enemy, actor)
    assert enemy.hp == hp - 6


def test_no_points_rejects_ready_cast_without_spending_slot_or_action():
    game, actor, enemy = arena()
    actor.metamagic_choices = ['twinned', 'distant']
    actor.metamagic_readied = 'twinned'
    actor.feature_uses['sorcery_points'] = 0
    enemy.creature_type = 'humanoid'
    slots = actor.spell_slots_2
    with pytest.raises(ValueError, match='Sorcery Points'):
        game.apply(CastAction(unit_id=actor.id, ability_id='hold_person', target_ids=[enemy.id], confirm=True))
    assert game.units['hero'].spell_slots_2 == slots
    assert game.units['hero'].action_available


def test_seeking_after_shield_uses_new_ac_and_preserves_reaction_spend():
    from tests.test_c2_shield import encounter
    from srd.abilities import get_ability
    game, target, caster = encounter([10, 2, 15, 5])
    caster.controller = 'player'
    caster.class_kit, caster.class_level = 'sorcerer', 3
    caster.charisma = 16
    caster.spellcasting_ability = 'charisma'
    caster.position.y = 3
    caster.metamagic_choices = ['seeking', 'distant']
    caster.feature_uses['sorcery_points'] = 3
    game._resolve_ability(caster, get_ability('fire_bolt'), [target])
    assert game.pending_decision.label == 'Shield'
    decide(game, 'use_1')
    assert game.pending_decision.label == 'Seeking Spell'
    assert 'AC 18' in game.pending_decision.detail
    decide(game)
    assert game.units[target.id].hp == 95
    assert game.units[target.id].spell_slots_1 == 9
    assert game.units[caster.id].feature_uses['sorcery_points'] == 2
