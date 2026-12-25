"""C2 isolated visual fixtures. Named SRD_CC_v5.2.pdf spells; see NOTICE."""
from game import GameSession, _hero
from models import Unit, Vec3, SelectAction
from combat import apply_kind_stats
from srd.dice import ScriptedRng
from srd.c2_catalog import C2_SPELLS


def make_spells(size=15):
    game = GameSession(rng=ScriptedRng([1] * 10000))
    game.reset_arena(size, size)
    center = size//2
    caster = _hero('mage-1', 'C2 spell check', 'mage', (center, center+2), 'N')
    caster.class_level = 4
    caster.granted_abilities = sorted(C2_SPELLS | {'burning_hands', 'thunderwave', 'faerie_fire', 'animal_friendship', 'shatter', 'web'})
    caster.spell_slots_1 = caster.spell_slots_2 = 10
    caster.spell_slots_1_max = caster.spell_slots_2_max = 10
    friend = _hero('fighter-1', 'Ally in area', 'fighter', (center+1, center), 'S')
    enemy = apply_kind_stats(Unit(id='enemy', name='Area target', kind='goblin_spear', controller='ai', position=Vec3(x=center, y=center)))
    beast = apply_kind_stats(Unit(id='beast', name='Beast target', kind='scavenger_dog', controller='ai', position=Vec3(x=center-1, y=center)))
    beast.creature_type = 'beast'
    for unit in (friend, enemy, beast):
        unit.hp = unit.hp_max = 100
    game.units = {u.id:u for u in (caster, friend, enemy, beast)}
    game.apply(SelectAction(unit_id=caster.id))
    return game


def make_access():
    from models import CharacterDraft
    from srd.character import finalize_character
    from adventure.resources import advance_level
    from adventure.world import WorldSession
    from srd.spell_access import pending_view, apply_choices
    party = [finalize_character(CharacterDraft(name=kit.title(), species_id='human',
        background_id='sage', class_id=kit)) for kit in ('wizard','druid','paladin')]
    world = WorldSession(party=party)
    for unit in world._resource_units().values():
        if unit.class_kit == 'paladin':
            unit.fighting_style = 'blessed_warrior'
            advance_level(unit, 2)
        else:
            advance_level(unit, 2)
            view = pending_view(unit)
            apply_choices(unit, view.recommended, view.revision)
            advance_level(unit, 3)
        unit.spell_slots_1 = unit.spell_slots_2 = 0
    return world


def make_shield():
    game = GameSession(rng=ScriptedRng([10]+[2]*1000))
    game.reset_arena(8,8)
    hero = _hero('fighter-1','Shield check','mage',(4,4),'N')
    hero.granted_abilities=['shield']
    hero.spell_slots_1=hero.spell_slots_1_max=2
    hero.spell_slots_2=hero.spell_slots_2_max=0
    hero.armor_class=13
    enemy=apply_kind_stats(Unit(id='enemy',name='Attacker',kind='goblin_spear',controller='ai',position=Vec3(x=4,y=3)))
    game.units={hero.id:hero,enemy.id:enemy}
    game.apply(SelectAction(unit_id=hero.id))
    return game
