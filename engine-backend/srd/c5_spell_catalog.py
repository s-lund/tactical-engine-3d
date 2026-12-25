"""Actual C5 spell consumers, SRD_CC_v5.2.pdf; see NOTICE.

Register a spell only alongside a real ordinary cast consumer. Required spells
whose remaining consumers are under construction are not placeholder entries.
"""


def install(abilities, definition):
    # Mass Healing Word p148: six seen creatures, including self/enemies.
    abilities['mass_healing_word'] = definition(
        id='mass_healing_word', label='Mass Healing Word', kind='spell',
        cost='bonus', slot_level=3, concentration=False, duration_rounds=0,
        range_feet=60, touch=False, max_targets=6, target_filter='creature',
        multi_confirm=True, icon='mass_healing_word', delivery='heal',
        description='Bonus Action. Choose up to six creatures you can see within '
                    '60 ft. Each regains 2d4 plus your spellcasting modifier Hit Points.',
        requires_seen=True)
