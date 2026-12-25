"""C1 feature controls; Classes, rules/SRD_CC_v5.2.pdf; see NOTICE."""
from dataclasses import replace
from srd.metamagic import COSTS


def install(catalog, cls):
    descriptions = {
        'careful': 'Protect chosen saving-throw targets; they succeed and take no half-on-save damage.',
        'distant': 'Double spell range; Touch becomes 30 feet. Self areas are unchanged.',
        'empowered': 'After rolling spell damage, choose individual dice to reroll and keep the new rolls.',
        'extended': 'Double a duration of at least one minute, up to 24 hours; Advantage on maintaining Concentration.',
        'heightened': 'One target has Disadvantage on saves against the spell.',
        'quickened': 'Cast an Action spell as a Bonus Action; no other level 1+ spell that turn.',
        'seeking': 'After a missed spell attack, optionally reroll its d20 and keep the result.',
        'subtle': 'Cast a spell without Verbal, Somatic, or non-costly/non-consumed Material components (bypasses Silence, occupied hands, and Hide break for non-attack spells).',
        'transmuted': 'Change elemental damage to Acid, Cold, Fire, Lightning, Poison or Thunder.',
        'twinned': 'Increase effective spell level by one when upcasting adds a creature; retain the original slot cost.',
    }
    template = catalog['metamagic_quickened']
    for key, cost in COSTS.items():
        catalog['metamagic_' + key] = replace(template, id='metamagic_' + key,
            label=key.title() + ' Spell', cost='free', resource=None,
            description=f'{cost} Sorcery Point(s). {descriptions[key]} Click again to clear readiness; no points spent until casting.',
            icon='metamagic_empowered' if key in {'seeking', 'subtle'} else 'metamagic_' + key,
            disabled_reason=('Offered automatically on its rolled trigger.' if key in {'empowered', 'seeking'} else None))
    font_create_costs = {2: 3, 3: 5, 4: 6, 5: 7}
    for rank in (2, 3, 4, 5, 6):
        catalog[f'font_convert_slot_{rank}'] = replace(catalog['font_convert_slot'],
            id=f'font_convert_slot_{rank}', label=f'Convert L{rank} slot',
            icon='font_convert_slot',
            description=f'Convert a level-{rank} slot for {rank} Sorcery Points (maximum your level).')
        if rank in font_create_costs:
            cost = font_create_costs[rank]
            catalog[f'font_create_slot_{rank}'] = replace(catalog['font_create_slot'],
                id=f'font_create_slot_{rank}', label=f'Create L{rank} slot',
                icon='font_create_slot',
                description=f'Bonus Action: spend {cost} Sorcery Points to create a level-{rank} slot. Vanishes on Long Rest.')
    catalog['divine_sense'] = replace(catalog['innate_sorcery'], id='divine_sense', label='Divine Sense',
        resource='channel_divinity', duration_rounds=100, icon='divine_sense',
        description='Bonus Action, one Channel Divinity use. For 10 minutes detect Celestials, Fiends and Undead within 60 feet; ends if Incapacitated. Authored holy places remain W4.')
    catalog['end_sacred_weapon'] = replace(catalog['innate_sorcery'], id='end_sacred_weapon', label='End Sacred Weapon',
        cost='free', resource=None, icon='sacred_weapon', description='End your weapon imbuement without an action.')
