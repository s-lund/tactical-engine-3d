"""C2 named Spell Descriptions, rules/SRD_CC_v5.2.pdf. See root NOTICE."""

ATTACKS = {
    'poison_spray': (1, 12, 'poison', False),
    'ray_of_frost': (1, 8, 'cold', False),
    'chill_touch': (1, 10, 'necrotic', True),
    'ray_of_sickness': (2, 8, 'poison', False),
}
C2_SPELLS = frozenset((*ATTACKS, 'acid_splash', 'inflict_wounds', 'spare_the_dying', 'false_life', 'protection_from_evil_and_good','chromatic_orb','dragons_breath'))


def install(catalog, cls):
    catalog['dragons_breath'] = cls(id='dragons_breath',label="Dragon's Breath",kind='spell',cost='bonus',
        slot_level=2,concentration=True,duration_rounds=10,range_feet=5,touch=True,
        max_targets=1,target_filter='ally_or_self',multi_confirm=False,icon='dragons_breath',delivery='buff',
        description='Bonus Action. Touch a willing creature; choose Acid, Cold, Fire, Lightning or Poison. For 1 minute (Concentration), it can use a Magic action to exhale a 15-ft Cone: Dexterity save, 3d6 chosen damage, half on success.')
    catalog['exhale_dragon_breath'] = cls(id='exhale_dragon_breath',label='Exhale Dragon Breath',kind='class_feature',cost='action',
        slot_level=0,concentration=False,duration_rounds=0,range_feet=15,touch=False,
        max_targets=0,target_filter='area',multi_confirm=False,icon='dragons_breath',delivery='buff',save_ability='DEX',
        description='Magic action. Exhale your granted 15-ft Cone. Dexterity save against the original caster’s DC; 3d6 chosen damage, half on success.')
    catalog['protection_from_evil_and_good'] = cls(id='protection_from_evil_and_good', label='Protection from Evil and Good',
        kind='spell',cost='action',slot_level=1,concentration=True,duration_rounds=100,
        range_feet=5,touch=True,max_targets=1,target_filter='ally_or_self',multi_confirm=False,
        icon='protection_from_evil_and_good',delivery='buff',
        description='Touch a willing ally. Concentration, 10 minutes. Aberrations, Celestials, Elementals, Fey, Fiends and Undead attack with Disadvantage and cannot Charm, Frighten or possess the recipient; Advantage on saves against their existing effects.')
    catalog['shield'] = cls(id='shield', label='Shield', kind='spell', cost='reaction',
        slot_level=1, concentration=False, duration_rounds=1, range_feet=0, touch=False,
        max_targets=1, target_filter='self', multi_confirm=False, icon='shield', delivery='buff',
        description='Reaction when hit by an attack or targeted by Magic Missile. +5 AC, including the triggering attack; blocks Magic Missile until your next turn starts.')
    for key, level, reach, filt, save, description in (
        ('chromatic_orb',1,90,'hostile',None,'Choose Acid, Cold, Fire, Lightning, Poison or Thunder. Ranged spell attack, 3d8 damage; matching d8s can leap to a new target within 30 ft. +1d8 and one extra leap with a level-2 slot.'),
        ('acid_splash', 0, 60, 'area', 'DEX', '5-ft Sphere within 60 ft. Each creature: Dexterity save or 1d6 Acid damage.'),
        ('poison_spray', 0, 30, 'hostile', None, '30 ft. Ranged spell attack; 1d12 Poison damage.'),
        ('ray_of_frost', 0, 60, 'hostile', None, '60 ft. Ranged spell attack; 1d8 Cold and Speed reduced by 10 ft until your next turn starts.'),
        ('chill_touch', 0, 5, 'hostile', None, 'Touch. Melee spell attack; 1d10 Necrotic. Target cannot regain HP until your next turn ends.'),
        ('ray_of_sickness', 1, 60, 'hostile', None, '60 ft. Ranged spell attack; 2d8 Poison and Poisoned until your next turn ends. +1d8 per higher slot.'),
        ('inflict_wounds', 1, 5, 'creature', 'CON', 'Touch. Constitution save; 2d10 Necrotic, half on success. +1d10 per higher slot.'),
        ('spare_the_dying', 0, 15, 'creature', None, '15 ft. Stabilize a creature at 0 HP that is not dead.'),
        ('false_life', 1, 0, 'self', None, 'Gain 2d4 + 4 temporary HP. +5 with a level-2 slot.'),
    ):
        catalog[key] = cls(id=key, label=key.replace('_', ' ').title(),
            kind='spell' if level else 'cantrip', cost='action', slot_level=level,
            concentration=False, duration_rounds=0, range_feet=reach, touch=reach == 5,
            max_targets=1, target_filter=filt, multi_confirm=False, icon=key,
            delivery='projectile' if (key in ATTACKS or key=='chromatic_orb') and reach > 5 else 'buff',
            description=description, save_ability=save, requires_los=reach > 5)
