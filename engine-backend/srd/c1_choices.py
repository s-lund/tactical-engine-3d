"""Sorcerer, Paladin, Ranger choices; Classes, rules/SRD_CC_v5.2.pdf; see NOTICE."""
from models import AdvancementChoice

METAMAGIC = ('careful', 'distant', 'empowered', 'extended', 'heightened',
             'quickened', 'seeking', 'subtle', 'transmuted', 'twinned')
STYLES = ('archery', 'defense', 'great_weapon_fighting', 'two_weapon_fighting')


def choices(unit, level):
    result = []
    gaining = level > unit.class_level
    if unit.class_kit == 'sorcerer' and level >= 2:
        expected_meta = 6 if level >= 17 else (4 if level >= 10 else 2)
        if not unit.metamagic_choices:
            result.append(AdvancementChoice(id='metamagic', label='Metamagic',
                count=expected_meta, options=list(METAMAGIC),
                recommended=(['empowered', 'quickened', 'subtle', 'twinned', 'careful', 'heightened'][:expected_meta]),
                optional=not gaining))
        elif len(unit.metamagic_choices) < expected_meta:
            needed = expected_meta - len(unit.metamagic_choices)
            pool = [opt for opt in METAMAGIC if opt not in unit.metamagic_choices]
            result.append(AdvancementChoice(id='metamagic_add',
                label=f'Metamagic: choose {needed} additional options',
                count=needed, options=pool, recommended=pool[:needed],
                optional=not gaining))
        elif gaining:
            count = len(unit.metamagic_choices)
            result.append(AdvancementChoice(id='metamagic_replace',
                label=f'Metamagic: retain {count} or replace one',
                count=count, options=list(METAMAGIC), recommended=unit.metamagic_choices, optional=True))
    if unit.class_kit == 'ranger' and level >= 3 and (not unit.hunters_prey or unit.hunter_rest_pending):
        result.append(AdvancementChoice(id='hunters_prey', label="Hunter's Prey",
            count=1, options=['colossus_slayer', 'horde_breaker'],
            recommended=[unit.hunters_prey or 'colossus_slayer'], optional=not gaining))
    if unit.class_kit == 'ranger' and level >= 7 and (
            'defensive_tactics' not in unit.level_choices or unit.hunter_rest_pending):
        current_dt = unit.level_choices.get('defensive_tactics', '')
        result.append(AdvancementChoice(id='defensive_tactics', label='Defensive Tactics',
            count=1, options=['escape_the_horde', 'multiattack_defense'],
            recommended=[current_dt or 'multiattack_defense'],
            optional=(not gaining and bool(current_dt))))
    minimum = 1 if unit.class_kit == 'fighter' else 2
    if unit.class_kit in {'fighter', 'paladin', 'ranger'} and level >= minimum and (not unit.style_choice_level or gaining):
        from srd.c5_l6_12_classes import all_fighting_styles
        owned_other = set(all_fighting_styles(unit)) - ({unit.fighting_style} if unit.fighting_style in STYLES else set())
        eligible_styles = [s for s in STYLES if s not in owned_other]
        extras = {'paladin': ['blessed_warrior'], 'ranger': ['druidic_warrior']}.get(unit.class_kit, [])
        default_rec = unit.fighting_style or ('archery' if unit.class_kit == 'ranger' else 'defense')
        if default_rec not in (*eligible_styles, *extras) and eligible_styles:
            default_rec = eligible_styles[0]
        result.append(AdvancementChoice(id='fighting_style', label='Fighting Style', count=1,
            options=[*eligible_styles, *extras], recommended=[default_rec], optional=level != minimum or bool(unit.fighting_style) or not gaining))
    if (unit.class_kit == 'fighter' and unit.subclass == 'champion' and level >= 7
            and 'additional_fighting_style' not in unit.level_choices):
        from srd.c5_l6_12_classes import all_fighting_styles
        owned = set(all_fighting_styles(unit))
        pool = [s for s in STYLES if s not in owned]
        if pool:
            result.append(AdvancementChoice(id='additional_fighting_style',
                label='Additional Fighting Style', count=1,
                options=pool, recommended=pool[:1], optional=not gaining))
    return result


def apply(unit, level, submitted):
    for key in ('metamagic', 'metamagic_replace'):
        if key in submitted:
            values = submitted[key]
            if key == 'metamagic_replace' and len(set(unit.metamagic_choices) - set(values)) > 1:
                raise ValueError('Replace at most one Metamagic option per Sorcerer level.')
            unit.metamagic_choices = list(values)
    if 'metamagic_add' in submitted:
        unit.metamagic_choices = list(dict.fromkeys([*unit.metamagic_choices, *submitted['metamagic_add']]))
    if 'hunters_prey' in submitted:
        unit.hunters_prey = submitted['hunters_prey'][0]
        unit.hunter_rest_pending = False
    if 'defensive_tactics' in submitted:
        unit.level_choices = {**unit.level_choices, 'defensive_tactics': submitted['defensive_tactics'][0]}
        unit.hunter_rest_pending = False
    if 'fighting_style' in submitted:
        from srd.c5_l6_12_classes import all_fighting_styles, has_fighting_style
        chosen_style = submitted['fighting_style'][0]
        previous = unit.fighting_style
        owned_other = set(all_fighting_styles(unit)) - ({previous} if previous in STYLES else set())
        if chosen_style in owned_other:
            raise ValueError('You already have that Fighting Style feat.')
        had_def = has_fighting_style(unit, 'defense')
        unit.fighting_style = chosen_style
        if unit.armor_category != 'none':
            has_def = unit.fighting_style == 'defense' or ('defense' in owned_other)
            change = int(has_def) - int(had_def)
            unit.armor_class += change
            if unit.melee_defense:
                unit.melee_defense += change
        if previous != unit.fighting_style and unit.spell_selection is not None:
            unit.spell_selection.warrior_cantrips = []
        unit.style_choice_level = level
        from srd.spell_access import grant_selection
        grant_selection(unit)
    if 'additional_fighting_style' in submitted:
        from srd.c5_l6_12_classes import all_fighting_styles, has_fighting_style
        chosen = submitted['additional_fighting_style'][0]
        if chosen in all_fighting_styles(unit):
            raise ValueError('Choose a different Fighting Style for Additional Fighting Style.')
        had_def = has_fighting_style(unit, 'defense')
        unit.level_choices = {**unit.level_choices, 'additional_fighting_style': chosen}
        if unit.armor_category != 'none' and chosen == 'defense' and not had_def:
            unit.armor_class += 1
            if unit.melee_defense:
                unit.melee_defense += 1
    sync(unit)


def sync(unit):
    if unit.class_kit == 'sorcerer' and unit.metamagic_choices:
        grants = [key for key in unit.granted_abilities if not key.startswith('metamagic_')]
        grants += ['metamagic_' + key for key in unit.metamagic_choices]
        if grants != unit.granted_abilities:
            unit.granted_abilities = grants
    if unit.class_kit == 'sorcerer' and unit.class_level >= 3:
        for key in ('font_convert_slot_2', 'font_create_slot_2'):
            if key not in unit.granted_abilities:
                unit.granted_abilities.append(key)
    if unit.class_kit == 'paladin' and unit.class_level >= 3:
        if not unit.subclass:
            unit.subclass = 'devotion'
        unit.feature_uses.setdefault('channel_divinity', 3 if unit.class_level >= 11 else 2)
        for key in ('divine_sense', 'end_sacred_weapon'):
            if key not in unit.granted_abilities:
                unit.granted_abilities.append(key)
    if unit.class_kit == 'ranger' and unit.class_level >= 3 and not unit.subclass:
        unit.subclass = 'hunter'
