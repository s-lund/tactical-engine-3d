"""Combat presentation contracts and equipment adaptation regression; see NOTICE."""
import random
import gear

from game import GameSession
from models import CharacterDraft, ItemStack, WeaponSet, Vec2
from srd.character import finalize_character
from adventure.world import WorldSession


def test_action_categories_distinguish_cantrips_spells_and_features():
    game = GameSession(random.Random(1))
    mage = game.units['mage-1']
    mage.granted_abilities = ['fire_bolt', 'magic_missile', 'second_wind', 'flame_blade_attack']
    rows = {row.id: row for row in game._combat_actions(mage)}
    assert (rows['fire_bolt'].category, rows['fire_bolt'].spell_level) == ('spell', 0)
    assert (rows['magic_missile'].category, rows['magic_missile'].spell_level) == ('spell', 1)
    assert (rows['second_wind'].category, rows['second_wind'].spell_level) == ('ability', None)
    assert rows['second_wind'].cost == 'Bonus Action'
    assert rows['flame_blade_attack'].category == 'ability'
    assert rows['flame_blade_attack'].spell_level is None
    # Transport dispatch remains compatible; the category is independent.
    assert all(rows[key].group == 'spell' for key in ('fire_bolt', 'magic_missile', 'second_wind'))


def equipment_world():
    record = finalize_character(CharacterDraft(name='Arms tester', species_id='human',
        background_id='soldier', class_id='fighter', class_equipment='B'))
    record.carried += [ItemStack(id='shield', name='Shield')]
    record.equipped.weapon_sets = [WeaponSet(main_hand='scimitar', off_hand='shield'), WeaponSet(main_hand='longbow')]
    record.equipped.active_set = 0
    gear.validate(record)
    world = WorldSession(party=[record], rng=random.Random(1))
    world._engage('encounter.dogs')
    game = world.game
    game.deployment_pending = False
    game.initiative_order = [record.id]
    game.active_unit_id = record.id
    game.active_side = 'player'
    return world, record.id


def test_weapon_switch_resets_all_targeting_and_preserves_other_resources():
    world, unit_id = equipment_world()
    game = world.game
    hero = game.units[unit_id]
    before = (hero.hp, hero.movement_remaining, hero.bonus_available, hero.reaction_available)
    armor = hero.armor_class
    game.armed_action_id = 'bless'
    game.selected_target_ids = [unit_id]
    game.status_aim = Vec2(x=1, y=1)
    game.cast_slot_level = 2
    world._gear_action(f'gear:switch:{unit_id}:1')
    assert not hero.action_available
    assert hero.armor_class == armor - 2
    assert (hero.hp, hero.movement_remaining, hero.bonus_available, hero.reaction_available) == before
    assert game.armed_action_id is None and game.selected_target_ids == []
    assert game.status_aim is None and game.cast_slot_level is None
    assert world._gear_views()[0]['switch_reason'] == 'Action already spent.'
    assert world._gear_views()[0]['equipped']['active_set'] == 1
    hero.action_available = True
    world._gear_action(f'gear:switch:{unit_id}:0')
    assert hero.armor_class == armor


def test_switch_disabled_reasons_match_backend_guards():
    world, unit_id = equipment_world()
    game = world.game
    assert world._switch_reason(unit_id) is None
    game.deployment_pending = True
    assert 'formation' in world._switch_reason(unit_id)
    game.deployment_pending = False
    game.active_unit_id = 'someone-else'
    assert 'turn' in world._switch_reason(unit_id)
    game.active_unit_id = unit_id
    game.units[unit_id].conditions.append('unconscious')
    assert 'Incapacitated' in world._switch_reason(unit_id)


def test_weapon_switch_can_spend_action_surge_and_preserves_normal_action():
    """Fighter → Action Surge, rules/SRD_CC_v5.2.pdf: extra non-Magic action."""
    world, unit_id = equipment_world()
    hero = world.game.units[unit_id]
    hero.extra_action = True
    world._gear_action(f'gear:switch:{unit_id}:1')
    assert hero.action_available and not hero.extra_action
    hero.action_available = False
    hero.extra_action = True
    assert world._switch_reason(unit_id) is None
    world._gear_action(f'gear:switch:{unit_id}:0')
    assert not hero.action_available and not hero.extra_action
