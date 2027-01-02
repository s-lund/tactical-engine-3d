"""Weapon Mastery, Equipment / Classes, rules/SRD_CC_v5.2.pdf; see NOTICE."""
from srd.equipment import WEAPONS

PROPERTIES = dict(club='slow', dagger='nick', greatclub='push', handaxe='vex',
    javelin='slow', light_hammer='nick', mace='sap', quarterstaff='topple',
    sickle='nick', spear='sap', dart='vex', light_crossbow='slow', shortbow='vex',
    sling='slow', battleaxe='topple', flail='sap', glaive='graze', greataxe='cleave',
    greatsword='graze', halberd='cleave', lance='topple', longsword='sap',
    maul='topple', morningstar='sap', pike='push', rapier='vex', scimitar='nick',
    shortsword='vex', trident='topple', warhammer='push', war_pick='sap',
    whip='slow', blowgun='vex', hand_crossbow='vex', heavy_crossbow='push',
    longbow='slow', musket='slow', pistol='vex')


def property_for(unit, name=None):
    from srd.gear_pool import mastery_base_weapon
    from srd.item_registry import mastery_base_weapon as registry_mastery_base

    candidates = []
    if name:
        candidates.append(name)
    else:
        eq_id = getattr(unit, 'equipped_weapon_id', None)
        if eq_id:
            candidates.append(eq_id)
        if getattr(unit, 'attack_name', None):
            candidates.append(unit.attack_name)
    for raw in candidates:
        for resolver in (registry_mastery_base, mastery_base_weapon):
            key = resolver(raw)
            if key in PROPERTIES:
                return PROPERTIES.get(key) if key in unit.mastery_weapons else None
    return None


def capacity(kit, level=1):
    if kit == 'fighter':
        return 5 if level >= 10 else (4 if level >= 4 else 3)
    if kit == 'barbarian':
        return 4 if level >= 10 else (3 if level >= 4 else 2)
    return 2 if kit in {'paladin', 'ranger', 'rogue'} else 0


def eligible(kit):
    if not capacity(kit):
        return []
    return [key for key, weapon in WEAPONS.items() if key in PROPERTIES
        and (kit != 'barbarian' or weapon.attack_kind == 'melee')
        and (kit != 'rogue' or key in {'club','dagger','handaxe','javelin','mace','quarterstaff','sickle','spear','shortbow','light_crossbow'} or weapon.finesse or weapon.light)]


def choose(kit, choices, primary=''):
    pool = eligible(kit)
    count = capacity(kit)
    if choices is None:
        from srd.equipment import CLASS_PACKAGES
        packages = CLASS_PACKAGES.get(kit, ())
        primary = packages[0].weapon if packages else ''
        return list(dict.fromkeys(([primary] if primary in pool else []) + pool))[:count]
    if len(choices) != count or len(set(choices)) != count or not set(choices) <= set(pool):
        raise ValueError(f'Choose {count} distinct eligible Weapon Mastery kinds.')
    return list(choices)


def nick_ready(unit):
    name = unit.offhand_profile.get('attack_name') or unit.attack_name
    return unit.light_extra_ready and 'nick' not in unit.mastery_used and property_for(unit, name) == 'nick'


def advancement_choice(unit, level):
    """Classes → Weapon Mastery, rules/SRD_CC_v5.2.pdf; nonblocking legacy choices.

    Add missing training; replace existing training only after a Long Rest.
    """
    from models import AdvancementChoice
    from srd.classes import kit_of_kind
    kit = kit_of_kind(unit.kind, unit.class_kit)
    count = capacity(kit, level)
    if not count:
        return None
    pool = eligible(kit)
    if unit.mastery_rest_pending:
        defaults = list(dict.fromkeys([key for key in unit.mastery_weapons if key in pool] + pool))[:count]
        label = 'Weapon Mastery after Long Rest' + (' (replace at most one)' if kit in {'fighter', 'barbarian'} else '')
        return AdvancementChoice(id='mastery_replace', label=label,
            count=count, options=pool, recommended=defaults, optional=True)
    missing = max(0, count - len(unit.mastery_weapons))
    if not missing:
        return None
    pool = [key for key in pool if key not in unit.mastery_weapons]
    return AdvancementChoice(id='mastery_add', label='Additional Weapon Mastery',
        count=missing, options=pool, recommended=pool[:missing], optional=True)


def effective_speed(unit) -> float:
    if unit.aim_speed_locked:
        return 0.0
    if set(unit.conditions) & {
        'grappled', 'restrained', 'unconscious', 'paralyzed', 'stunned', 'petrified',
        'hypnotic_pattern', 'haste_lethargic',
        'magic_jar_soul',  # Magic Jar p. 146: the soul in the container can't move.
    }:
        return 0.0
    from srd.c5_classes import fast_movement_bonus_squares
    from srd.c5_l6_12_classes import l6_12_speed_delta_squares
    from srd.c5_monk import monk_speed_bonus_squares
    from srd.c5_species import species_speed_bonus_squares
    if 'wind_walk_descent' in unit.conditions:
        return 0.0  # Wind Walk p. 174: the ended spell carries the traveler straight down.
    base = (
        # Wind Walk p. 174: Fly Speed 300 feet in cloud form.
        (60.0 if 'wind_walk' in unit.conditions else float(unit.movement_max))
        + fast_movement_bonus_squares(unit)
        + l6_12_speed_delta_squares(unit)
        + monk_speed_bonus_squares(unit)
        + species_speed_bonus_squares(unit)
        + (2 if 'longstrider' in unit.conditions else 0)
        - (2 if any(m['kind'] == 'slow' for m in unit.mastery_marks) else 0)
        - (2 if 'frost_slow' in unit.conditions else 0)
        - (2 if 'frosts_chill' in unit.conditions else 0)
    )
    speed = max(0.0, float(base))
    # Haste p. 139: Speed is doubled.
    if 'hasted' in unit.conditions:
        speed *= 2
    # Slow p. 163 / Spirit Guardians p. 164 / Monk Stunning Strike (saved) p. 51: Speed is halved.
    if 'slowed' in unit.conditions or 'spirit_guardians_slow' in unit.conditions or 'stunning_strike_grazed' in unit.conditions:
        speed = float(speed // 2)
    return float(speed)


def attack_marks(attacker, defender):
    return (any(m['kind'] == 'vex' and m['target'] == defender.id for m in attacker.mastery_marks),
            any(m['kind'] == 'sap' for m in attacker.mastery_marks))


def consume_attack_marks(attacker, defender):
    attacker.mastery_marks = [m for m in attacker.mastery_marks
        if m['kind'] != 'sap' and not (m['kind'] == 'vex' and m['target'] == defender.id)]


def turn_start(roster, actor):
    for unit in roster:
        unit.mastery_used = []
        unit.mastery_marks = [m for m in unit.mastery_marks
            if not (m['source'] == actor.id and m['kind'] in {'sap','slow'})]


def turn_end(roster, actor):
    for unit in roster:
        kept = []
        for mark in unit.mastery_marks:
            if mark['kind'] == 'vex' and mark['source'] == actor.id:
                mark['ends'] -= 1
                if mark['ends'] <= 0:
                    continue
            kept.append(mark)
        unit.mastery_marks = kept
