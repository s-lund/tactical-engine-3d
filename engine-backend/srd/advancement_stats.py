"""Level Advancement → Adjust Ability Modifiers, SRD_CC_v5.2.pdf; see NOTICE.

Stat adjustments preserve existing damage and resource spending. Callers validate
the whole advancement on a copy before committing it to the character store.
"""
from itertools import combinations_with_replacement

from models import Unit
from srd.dice import ability_modifier

ABILITIES = ('strength', 'dexterity', 'constitution', 'intelligence', 'wisdom', 'charisma')


def ability_score_options(unit: Unit) -> dict[str, dict[str, int]]:
    """Feats → Ability Score Improvement, rules/SRD_CC_v5.2.pdf."""
    result = {}
    for first, second in combinations_with_replacement(ABILITIES, 2):
        increases = {first: 2} if first == second else {first: 1, second: 1}
        if any(getattr(unit, key) + amount > 20 for key, amount in increases.items()):
            continue
        label = ' / '.join(f'{key.title()} +{amount}' for key, amount in increases.items())
        result[label] = increases
    return result


def apply_ability_score_improvement(unit: Unit, choice: str, *, attained_level: int) -> None:
    """Validate before mutation; derived bonuses change only by their modifier delta."""
    options = ability_score_options(unit)
    if choice not in options:
        raise ValueError('Choose a legal Ability Score Improvement; scores cannot exceed 20.')
    if attained_level < 4:
        raise ValueError('Ability Score Improvement requires level 4.')
    apply_increases(unit, options[choice])


def apply_increases(unit: Unit, increases: dict[str, int], *, cap: int = 20) -> None:
    """Shared derived-stat update for ASI, Grappler, Epic Boons (cap=30), and L20 capstones (cap=25)."""
    if any(key not in ABILITIES or amount < 1 or getattr(unit, key) + amount > cap
           for key, amount in increases.items()):
        raise ValueError(f'Ability increases cannot exceed {cap}.')
    before = {key: ability_modifier(getattr(unit, key)) for key in ABILITIES}
    for key, amount in increases.items():
        setattr(unit, key, getattr(unit, key) + amount)
    after = {key: ability_modifier(getattr(unit, key)) for key in ABILITIES}
    # HP already gained at earlier levels must use the new Constitution modifier.
    hp_delta = (after['constitution'] - before['constitution']) * unit.class_level
    unit.hp_max += hp_delta
    if unit.hp > 0 and not unit.dead:
        unit.hp += hp_delta
    if unit.attack_kind == 'ranged_weapon':
        attack_delta = after['dexterity'] - before['dexterity']
    elif unit.attack_kind == 'melee':
        from srd.c5_monk import is_monk, is_monk_weapon_id, monk_unarmored
        uses_dex_or_str = 'finesse' in unit.weapon_properties or (
            is_monk(unit) and monk_unarmored(unit) and is_monk_weapon_id(unit.equipped_weapon_id)
        )
        if uses_dex_or_str:
            attack_delta = max(after['strength'], after['dexterity']) - max(before['strength'], before['dexterity'])
        else:
            attack_delta = after['strength'] - before['strength']
    else:
        ability = unit.spellcasting_ability
        attack_delta = after[ability] - before[ability] if ability else 0
    unit.attack_bonus += attack_delta
    unit.melee_attack = unit.attack_bonus
    if unit.attack_kind in {'melee', 'ranged_weapon'}:
        unit.damage_modifier += attack_delta
        unit.melee_damage = unit.damage_modifier
    if unit.offhand_profile and isinstance(unit.offhand_profile.get('attack_bonus'), int):
        off_props = unit.offhand_profile.get('weapon_properties') or []
        if 'finesse' in off_props:
            off_delta = max(after['strength'], after['dexterity']) - max(before['strength'], before['dexterity'])
        elif unit.offhand_profile.get('attack_kind') == 'ranged_weapon':
            off_delta = after['dexterity'] - before['dexterity']
        else:
            off_delta = after['strength'] - before['strength']
        if off_delta:
            updated_off = dict(unit.offhand_profile)
            updated_off['attack_bonus'] = int(updated_off['attack_bonus']) + off_delta
            if isinstance(updated_off.get('damage_modifier'), int):
                updated_off['damage_modifier'] = int(updated_off['damage_modifier']) + off_delta
            unit.offhand_profile = updated_off
    if unit.armor_category in {'none', 'light'}:
        armor_delta = after['dexterity'] - before['dexterity']
    elif unit.armor_category == 'medium':
        armor_delta = min(2, after['dexterity']) - min(2, before['dexterity'])
    else:
        armor_delta = 0
    if unit.armor_category == 'none' and unit.class_kit == 'barbarian':
        armor_delta += after['constitution'] - before['constitution']
    elif unit.armor_category in {'none', 'unknown'} and unit.class_kit == 'monk':
        armor_delta += after['wisdom'] - before['wisdom']
    elif unit.armor_category == 'none' and unit.class_kit == 'sorcerer' and unit.subclass == 'draconic_sorcery':
        armor_delta += after['charisma'] - before['charisma']
    unit.armor_class += armor_delta
    unit.melee_defense = unit.armor_class
    # Ability-scaled feature capacities follow their modifier; previously spent uses stay spent.
    for resource_key, ability in (
        ('bardic', 'charisma'),
        ('tireless', 'wisdom'),
        ('natures_veil', 'wisdom'),
        ('wholeness_of_body', 'wisdom'),
        ('dark_ones_own_luck', 'charisma'),
    ):
        if resource_key in unit.feature_uses:
            unit.feature_uses[resource_key] += max(1, after[ability]) - max(1, before[ability])
