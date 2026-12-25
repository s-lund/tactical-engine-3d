"""Command / Alter Self, Spell Descriptions, rules/SRD_CC_v5.2.pdf; NOTICE.

Appearance is descriptive only. Adventure-authored NPC reactions remain W4.
"""
from srd.dice import ability_modifier

NATURAL_TYPES = {'claws': 'slashing', 'fangs': 'piercing', 'horns': 'piercing', 'hooves': 'bludgeoning'}
APPEARANCES = {
    'weathered': 'Weathered face, grey hair and a low, gravelly voice',
    'smooth': 'Smooth face, dark hair and a clear, light voice',
    'freckled': 'Freckled face, copper hair and a soft, husky voice',
}


def mode(unit):
    return next((e for e in unit.status_sources if e['spell'] == 'alter_self'), {})


def aquatic(unit):
    from srd.wild_shape import active_form
    form = active_form(unit)
    if form is not None and form.swim:
        return True
    return mode(unit).get('mode') == 'aquatic'


def natural_profile(unit):
    kind = NATURAL_TYPES.get(mode(unit).get('mode'))
    if kind is None:
        return {}
    modifier = ability_modifier(getattr(unit, unit.spellcasting_ability or 'charisma'))
    return dict(attack_name='Unarmed Strike', attack_kind='melee', attack_bonus=unit.proficiency_bonus + modifier,
        damage_dice=1, damage_die=6, damage_modifier=modifier, damage_type=kind,
        range_feet=5, weapon_properties=[], equipped_weapon_id='', projectile_asset=None,
        projectile_style=None, dropped_weapon=False, offhand_profile={})


def install(catalog, cls):
    catalog['command'] = cls('command', 'Command', 'spell', 'action', 1, False, 0,
        60, False, 1, 'creature', True, 'command', 'sound',
        'Visible creature, 60 ft. Wisdom save or obey Approach, Drop, Flee, Grovel or Halt on its next turn. Level 2: two creatures.',
        save_ability='WIS', requires_seen=True)
    catalog['alter_self'] = cls('alter_self', 'Alter Self', 'spell', 'action', 2, True, 600,
        0, False, 1, 'self', False, 'alter_self', 'buff',
        'Concentration, 1 hour. Choose aquatic adaptation, changed appearance or natural weapons. Changing the option costs a Magic action, without another slot. Appearance does not fool NPCs automatically.')
    catalog['alter_self_change'] = cls('alter_self_change', 'Change Alter Self', 'class_feature', 'action', 0, False, 0,
        0, False, 1, 'self', False, 'alter_self', 'buff', 'Magic action. Change the active form without spending a slot or restarting its duration.')
    catalog['alter_self_strike'] = cls('alter_self_strike', 'Natural Unarmed Strike', 'class_feature', 'action', 0, False, 0,
        5, True, 1, 'hostile', False, 'alter_self', 'melee', 'Attack with your natural weapons: 1d6 plus spellcasting modifier. Uses the Attack action, not spellcasting.')
