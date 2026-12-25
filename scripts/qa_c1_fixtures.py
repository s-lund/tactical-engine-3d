"""Isolated C1 acceptance fixture; never imported by the production server.

SRD-derived class/feat data: rules/SRD_CC_v5.2.pdf; see NOTICE.
"""
from game import GameSession, _hero
from models import Unit, Vec3
from combat import apply_kind_stats
from srd.dice import ScriptedRng
from srd.feature_rules import sync_subclass_passives


def make_features():
    game = GameSession()
    game.reset_arena(15, 15)
    fighter = _hero('fighter-1', 'Grappler', 'fighter', (5, 8), 'N')
    fighter.class_level, fighter.level_four_feat, fighter.origin_feat = 4, 'grappler', 'alert'
    fighter.attack_name, fighter.attack_kind = 'Unarmed Strike', 'melee'
    fighter.damage_dice, fighter.damage_die, fighter.damage_modifier = 0, 1, 4
    fighter.damage_type = 'bludgeoning'
    fighter.weapon_properties, fighter.mastery_weapons, fighter.free_hands = [], [], 1
    mage = _hero('mage-1', 'Evoker', 'mage', (7, 8), 'N')
    cleric = _hero('cleric-1', 'Life Cleric', 'cleric', (8, 8), 'N')
    sorcerer = _hero('sorcerer-1', 'Draconic Sorcerer', 'mage', (9, 8), 'N', class_kit='sorcerer')
    for unit in (mage, cleric, sorcerer):
        unit.class_level = 3
        sync_subclass_passives(unit)
    sorcerer.armor_category, sorcerer.dexterity, sorcerer.charisma = 'none', 14, 18
    mage.granted_abilities, cleric.granted_abilities = ['fire_bolt'], ['cure_wounds']
    fighter.hp = 4
    enemy = apply_kind_stats(Unit(id='enemy', name='Grapple target', kind='goblin_spear',
        controller='ai', position=Vec3(x=5, y=7)))
    enemy.hp = enemy.hp_max = 100
    enemy.armor_class = 10
    game.units = {u.id:u for u in (fighter, mage, cleric, sorcerer, enemy)}
    # Rolls in stable ID order: cleric, enemy, fighter, mage, sorcerer.
    game.rng = ScriptedRng([10, 1, 18, 12, 8] + [15, 1, 1, 1, 7] * 100)
    game.ai_policy = 'hold_and_shoot'
    game._roll_initiative()
    return game


def make_three_classes(name):
    from models import CharacterDraft, SelectAction
    from srd.character import finalize_character, unit_from_character
    from adventure.resources import advance_level
    from adventure.level_choices import choices_for, apply_level_choices
    from srd.authored_interactions import TacticalInteraction
    game = GameSession(rng=ScriptedRng([15, 15, 6, 3] * 100))
    game.reset_arena(15, 15)
    heroes = []
    for index, kit in enumerate(('cleric', 'rogue', 'bard')):
        record = finalize_character(CharacterDraft(name={'cleric':'Life Cleric','rogue':'Thief','bard':'Lore Bard'}[kit],
            class_id=kit, species_id='human', background_id='soldier' if kit=='rogue' else 'sage',
            rogue_language='abyssal' if kit=='rogue' else ''))
        unit = unit_from_character(record, (6+index, 8), 'N', unit_id=kit)
        advance_level(unit, 3)
        if kit=='bard':
            choice=next(c for c in choices_for(unit,3) if c.id=='lore_skills')
            apply_level_choices(unit,3,{'lore_skills':choice.recommended})
            unit.granted_abilities=['bardic_inspiration','fire_bolt']
        unit.hp, unit.hp_max = 2, 30
        heroes.append(unit)
    enemy = apply_kind_stats(Unit(id='enemy',name='Bandit',kind='bandit_short_sword',controller='ai',position=Vec3(x=7,y=7)))
    enemy.hp=enemy.hp_max=100
    game.units={u.id:u for u in [*heroes,enemy]}
    game.tactical_interactions=[TacticalInteraction(id='pouch',label='Lift loose ration pouch',kind='pocket',
        x=7,y=7,target_unit_id='enemy',items=['rations'],dc=12,success_text='Ration pouch recovered.')]
    selected={'c1-life':'cleric','c1-thief':'rogue','c1-lore':'bard'}[name]
    # Other cases must not pause for the Bard while testing unrelated controls.
    if name!='c1-lore':
        game.units['bard'].reaction_available=False
    game.apply(SelectAction(unit_id=selected))
    return game


def make_sorcerer_paladin_ranger(name):
    from models import CharacterDraft, SelectAction
    from srd.character import finalize_character, unit_from_character
    from adventure.resources import advance_level
    from adventure.level_choices import apply_level_choices
    from srd.spell_access import recommended, grant_selection
    game = GameSession(rng=ScriptedRng([4] * 1600))
    game.reset_arena(15, 15)
    heroes = []
    for index, kit in enumerate(('sorcerer', 'paladin', 'ranger')):
        record = finalize_character(CharacterDraft(name={'sorcerer':'Draconic Sorcerer','paladin':'Devotion Paladin','ranger':'Hunter'}[kit],
            class_id=kit, species_id='human', background_id='sage'))
        unit = unit_from_character(record, (6+index, 8), 'N', unit_id=kit)
        advance_level(unit, 3)
        unit.spell_selection = recommended(kit, 3)
        unit.spell_selection_level = 3
        if kit == 'sorcerer':
            unit.spell_selection.cantrips = ['fire_bolt','ray_of_frost','sorcerous_burst','shocking_grasp']
            apply_level_choices(unit,3,{'metamagic':['empowered','distant']})
        if kit == 'ranger':
            apply_level_choices(unit,3,{'hunters_prey':['horde_breaker']})
        grant_selection(unit)
        heroes.append(unit)
    enemy = apply_kind_stats(Unit(id='enemy',name='Undead target',kind='skeleton',controller='ai',position=Vec3(x=7,y=7)))
    enemy.hp=enemy.hp_max=100
    enemy.armor_class = 8
    other = apply_kind_stats(Unit(id='other',name='Second skeleton',kind='skeleton',controller='ai',position=Vec3(x=8,y=7)))
    other.hp=other.hp_max=100
    other.armor_class = 8
    game.units={u.id:u for u in [*heroes,enemy,other]}
    game.apply(SelectAction(unit_id=name.removeprefix('c1-')))
    return game
