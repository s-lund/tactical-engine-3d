"""Hunter and Oath of Devotion; Classes, rules/SRD_CC_v5.2.pdf; see NOTICE."""
from models import DecisionOption
from srd.dice import ability_modifier
from srd.feature_rules import incapacitated
from srd.grapple import distance


def sacred_active(unit):
    return bool(unit.sacred_weapon and unit.timed_conditions.get('sacred_weapon', 0)
                and not unit.dropped_weapon and unit.attack_name == unit.sacred_weapon.get('weapon')
                and (not unit.equipment_managed or unit.equipped_weapon_id == unit.sacred_weapon.get('weapon_id')))


def light_cells(game):
    from los import has_los, occluder_cells
    bright, dim = set(), set()
    for unit in game.units.values():
        sources = []
        if unit.sacred_weapon and unit.timed_conditions.get('sacred_weapon'):
            sources.append((4, 8))
        # Produce Flame p156 (20/20 ft), Flame Blade p132 (10/10 ft), Starry Wisp p165 (10 ft Dim),
        # Light p144 (20/20 ft), Continual Flame p119 (20/20 ft when uncovered),
        # exploration Dancing Lights p121 (10 ft Dim).
        from srd.w4_survival import is_continual_flame_lit
        if 'produce_flame' in unit.conditions:
            sources.append((4, 8))
        if 'light' in unit.conditions:
            sources.append((4, 8))
        if is_continual_flame_lit(unit):
            sources.append((4, 8))
        if 'flame_blade' in unit.conditions:
            sources.append((2, 4))
        if 'starry_wisp' in unit.conditions:
            sources.append((0, 2))
        if 'dancing_lights' in unit.conditions and not any(a.ability_id == 'dancing_lights' for a in unit.area_effects):
            sources.append((0, 2))
        if unit.carried_light and not unit.wild_shape_backup:
            sources.append((unit.carried_light['bright'], unit.carried_light['total']))
        if not sources:
            continue
        origin = (unit.position.x, unit.position.y)
        blockers = occluder_cells((u for u in game.units.values() if u.controller == 'scenery'), unit.id, '')
        for x in range(game.grid.width):
            for y in range(game.grid.height):
                reach = max(abs(x-origin[0]), abs(y-origin[1]))
                for inner, outer in sources:
                    if reach <= outer and (reach == 0 or has_los(origin, (x, y), blockers - {(x,y)})):
                        (bright if inner and reach <= inner else dim).add((x,y))
    # Persistent spell light sources: Flaming Sphere p132 (20/20 ft), Moonbeam p150 (Dim Light Cylinder).
    blockers = occluder_cells((u for u in game.units.values() if u.controller == 'scenery'), '', '')
    for unit in game.units.values():
        for area in unit.area_effects:
            if area.ability_id == 'flaming_sphere':
                origin = (area.origin.x, area.origin.y)
                for x in range(game.grid.width):
                    for y in range(game.grid.height):
                        reach = max(abs(x - origin[0]), abs(y - origin[1]))
                        if reach <= 8 and (reach == 0 or has_los(origin, (x, y), blockers - {(x, y)})):
                            (bright if reach <= 4 else dim).add((x, y))
            elif area.ability_id in {'moonbeam', 'dancing_lights'}:
                for tile in area.tiles:
                    dim.add((tile.x, tile.y))
            elif area.ability_id == 'daylight':
                for tile in area.tiles:
                    bright.add((tile.x, tile.y))
    # Darkness p122, rules/SRD_CC_v5.2.pdf: nonmagical light can't illuminate magical Darkness.
    darkness = {
        (t.x, t.y)
        for u in game.units.values()
        for area in u.area_effects
        if area.ability_id == 'darkness'
        for t in area.tiles
    }
    if darkness:
        bright -= darkness
        dim -= darkness
    return bright, dim - bright


def attack_start(game, unit, *, opportunity=False, extra=False):
    if (unit.class_kit != 'paladin' or unit.class_level < 3 or unit.controller != 'player'
            or opportunity or extra or not (unit.action_available or unit.extra_action)
            or unit.feature_uses.get('channel_divinity', 0) <= 0):
        return
    held = {'use': {'weapon':unit.attack_name, 'weapon_id':unit.equipped_weapon_id}} if unit.attack_kind == 'melee' and unit.attack_name != 'Unarmed Strike' else {}
    if unit.offhand_profile.get('attack_kind') == 'melee':
        held['offhand'] = {'weapon':unit.offhand_profile['attack_name'], 'weapon_id':unit.offhand_profile.get('equipped_weapon_id', '')}
    if not held:
        return
    from feature_choices import choose
    choice, _ = choose(unit, 'sacred_weapon', 'Sacred Weapon',
        f'Imbue one held Melee weapon for 10 minutes? Spend one Channel Divinity use; +{max(1, ability_modifier(unit.charisma))} to attacks and choose Radiant damage on each hit.',
        [DecisionOption(id=key,label='Imbue ' + weapon['weapon']) for key,weapon in held.items()])
    if choice != 'skip':
        unit.feature_uses['channel_divinity'] -= 1
        unit.sacred_weapon = held[choice]
        unit.timed_conditions['sacred_weapon'] = 100


def hit_damage_type(unit):
    if not sacred_active(unit):
        return unit.damage_type
    from feature_choices import choose
    selected, _ = choose(unit, 'sacred_damage', 'Sacred Weapon damage',
        f'{unit.attack_name} hit: choose its normal damage or Radiant.',
        [DecisionOption(id='radiant', label='Radiant'), DecisionOption(id='normal', label=unit.damage_type.title())])
    return 'radiant' if selected == 'radiant' else unit.damage_type


def colossus(game, attacker, defender, dice, critical):
    key = 'colossus:' + attacker.id
    if (attacker.class_kit != 'ranger' or attacker.class_level < 3 or attacker.hunters_prey != 'colossus_slayer'
            or defender.hp >= defender.hp_max or key in game._sneak_used_this_turn):
        return 0
    from feature_choices import use
    if not use(attacker, 'colossus_slayer', 'Colossus Slayer',
               f'{defender.name} is missing HP. Add {"2d8" if critical else "1d8"} weapon damage, once this turn?'):
        return 0
    game._sneak_used_this_turn.add(key)
    return dice.roll(2 if critical else 1, 8)


def offer_horde(game, attacker, original):
    if (attacker.class_kit != 'ranger' or attacker.class_level < 3 or attacker.hunters_prey != 'horde_breaker'
            or not game._is_own_turn(attacker) or 'horde_breaker' in attacker.mastery_used
            or attacker.controller != 'player'):
        return
    from combat import can_attack_target
    options = [DecisionOption(id=target.id, label=target.name, target_id=target.id)
        for target in game.units.values() if target.id not in attacker.attacked_this_turn
        and target.controller == 'ai' and target.hp > 0 and distance(original, target) <= 1
        and can_attack_target(game.grid, attacker, target, game._occupied(except_unit_id=attacker.id), game.units.values(), botanical_context=getattr(game, 'botanical_context', None))]
    if options:
        game._offer_decision(attacker, 'Horde Breaker', 'One extra attack with the same weapon against a nearby, previously unattacked creature.',
            kind='horde_breaker', options=options, data={'original': original.id, 'profile': {key:getattr(attacker,key) for key in ('attack_name','attack_kind','attack_bonus','damage_dice','damage_die','damage_modifier','damage_type','weapon_properties','range_feet','equipped_weapon_id','projectile_style','projectile_asset')}})


def sense(unit, roster):
    if not unit.timed_conditions.get('divine_sense') or incapacitated(unit):
        return []
    from srd.w4_wards import effective_creature_type
    return [target for target in roster if not target.dead and effective_creature_type(target) in {'celestial', 'fiend', 'undead'}
            and distance(unit, target) <= 12]


def lore(unit, target):
    if (unit.class_kit != 'ranger' or unit.class_level < 3 or unit.concentrating_ability != 'hunters_mark'
            or target.id not in unit.concentration_target_ids):
        return ''
    categories = [('Immunities', [*target.damage_immunities, *target.condition_immunities]),
                  ('Resistances', target.damage_resistances), ('Vulnerabilities', target.damage_vulnerabilities)]
    return "Hunter's Lore — " + '; '.join(f'{label}: {", ".join(values) or "none"}' for label, values in categories)
