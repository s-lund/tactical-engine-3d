"""Classes → Barbarian / Berserker, rules/SRD_CC_v5.2.pdf. See NOTICE.

The game owns turn boundaries; these helpers never advance the world clock.
"""
from models import Unit
from srd.dice import Dice, ability_modifier

INCAPACITATING = {'incapacitated', 'paralyzed', 'unconscious', 'stunned', 'petrified'}
PRIMAL_KNOWLEDGE_SKILLS = frozenset({'acrobatics', 'intimidation', 'perception', 'stealth', 'survival'})


def incapacitated(unit: Unit) -> bool:
    return unit.hp <= 0 or bool(INCAPACITATING.intersection(unit.conditions))


def rage_capacity(level: int) -> int:
    """Classes → Barbarian Features table, rules/SRD_CC_v5.2.pdf p28."""
    if not 1 <= level <= 20:
        raise ValueError('Barbarian level must be between 1 and 20.')
    if level >= 17:
        return 6
    if level >= 12:
        return 5
    if level >= 6:
        return 4
    if level >= 3:
        return 3
    return 2


def rage_damage_bonus(level: int) -> int:
    """Classes → Barbarian Features table (Rage Damage), rules/SRD_CC_v5.2.pdf p28."""
    if level >= 16:
        return 4
    if level >= 9:
        return 3
    return 2


def raging(unit: Unit) -> bool:
    return ('rage' in unit.conditions and not incapacitated(unit)
            and unit.armor_category != 'heavy')


def can_use_primal_knowledge(unit: Unit, skill: str) -> bool:
    return (unit.class_kit == 'barbarian' and unit.class_level >= 3 and raging(unit)
            and skill in PRIMAL_KNOWLEDGE_SKILLS)


def exploration_rage_reason(unit: Unit) -> str | None:
    """Level 1: Rage / Level 3: Primal Knowledge, rules/SRD_CC_v5.2.pdf pp. 28–29."""
    if unit.class_kit != 'barbarian' or unit.class_level < 3:
        return 'Requires a level 3+ Barbarian.'
    if incapacitated(unit) or unit.wild_shape_backup:
        return 'Cannot Rage while incapacitated.'
    if unit.armor_category == 'heavy':
        return 'Cannot Rage while wearing Heavy armor.'
    if raging(unit):
        return 'Rage is already active.'
    if unit.feature_uses.get('rage', 0) <= 0:
        return 'No Rage uses remaining.'
    return None


def enter_exploration_rage(unit: Unit) -> None:
    """Spend one Rage use in exploration to sustain Rage for up to 10 minutes (100 rounds).

    Classes → Barbarian → Level 1: Rage / Level 3: Primal Knowledge,
    rules/SRD_CC_v5.2.pdf pp. 28–29. Exploration has no combat turn restriction
    on taking a Bonus Action each round to extend Rage up to its 10-minute cap.
    """
    reason = exploration_rage_reason(unit)
    if reason is not None:
        raise ValueError(reason)
    unit.feature_uses['rage'] -= 1
    unit.conditions = [c for c in unit.conditions if c != 'rage'] + ['rage']
    unit.feature_uses['rage_end_countdown'] = 2
    unit.feature_uses['rage_rounds_left'] = 100
    unit.feature_uses['rage_sustained'] = 1


def end_rage(unit: Unit) -> None:
    unit.conditions = [c for c in unit.conditions if c != 'rage']
    for key in ('rage_end_countdown', 'rage_rounds_left', 'rage_sustained'):
        unit.feature_uses.pop(key, None)


def enter_rage(unit: Unit) -> None:
    """Caller ends Concentration after validation and successful activation."""
    if unit.class_kit != 'barbarian':
        raise ValueError('Rage requires Barbarian.')
    if incapacitated(unit) or unit.armor_category == 'heavy':
        raise ValueError('Cannot Rage while incapacitated or wearing Heavy armor.')
    if raging(unit):
        raise ValueError('Already Raging; use Extend Rage.')
    if not unit.bonus_available:
        raise ValueError('Rage requires your Bonus Action.')
    if unit.feature_uses.get('rage', 0) <= 0:
        raise ValueError('No Rage uses remaining.')
    unit.bonus_available = False
    unit.feature_uses['rage'] -= 1
    unit.conditions = [c for c in unit.conditions if c != 'rage'] + ['rage']
    unit.feature_uses['rage_end_countdown'] = 2
    unit.feature_uses['rage_rounds_left'] = 100


def extend_rage(unit: Unit, *, bonus_action: bool = False) -> None:
    if not raging(unit):
        if bonus_action:
            raise ValueError('Rage is not active.')
        return
    if bonus_action:
        if not unit.bonus_available:
            raise ValueError('Extending Rage requires your Bonus Action.')
        unit.bonus_available = False
    unit.feature_uses['rage_end_countdown'] = 2


def end_turn(unit: Unit) -> None:
    if 'rage' not in unit.conditions:
        return
    if not raging(unit):
        end_rage(unit)
        return
    # Barbarian Level 15: Persistent Rage (p. 30) — lasts 10 minutes without needing extension.
    if unit.class_kit == 'barbarian' and unit.class_level >= 15:
        unit.feature_uses['rage_rounds_left'] = max(0, unit.feature_uses.get('rage_rounds_left', 100) - 1)
        if not unit.feature_uses['rage_rounds_left']:
            end_rage(unit)
        return
    for key in ('rage_end_countdown', 'rage_rounds_left'):
        unit.feature_uses[key] = max(0, unit.feature_uses.get(key, 0) - 1)
    if not unit.feature_uses['rage_end_countdown'] or not unit.feature_uses['rage_rounds_left']:
        end_rage(unit)


def start_turn(unit: Unit) -> None:
    unit.conditions = [c for c in unit.conditions if c != 'reckless_attack']
    unit.feature_uses.pop('attack_rolls_this_turn', None)
    unit.feature_uses.pop('frenzy_used', None)


def record_attack_roll(unit: Unit, *, reckless: bool, own_turn: bool, enemy: bool) -> None:
    """Call only after target/range/economy validation, immediately before rolling."""
    if reckless:
        if (unit.class_kit != 'barbarian' or unit.class_level < 2 or not own_turn
                or unit.feature_uses.get('attack_rolls_this_turn', 0) or incapacitated(unit)):
            raise ValueError('Choose Reckless Attack on your first attack roll of your turn.')
        if 'reckless_attack' not in unit.conditions:
            unit.conditions.append('reckless_attack')
    if own_turn:
        unit.feature_uses['attack_rolls_this_turn'] = unit.feature_uses.get('attack_rolls_this_turn', 0) + 1
    if enemy:
        extend_rage(unit)


def strength_weapon_attack(unit: Unit, attack_kind: str | None = None) -> bool:
    if (attack_kind or unit.attack_kind) != 'melee':
        return False
    # Existing finesse attacks choose the greater modifier; ties can use Strength.
    return ('finesse' not in unit.weapon_properties
            or ability_modifier(unit.strength) >= ability_modifier(unit.dexterity))


def frenzy_damage(unit: Unit, dice: Dice, *, own_turn: bool, critical: bool = False) -> int:
    if (unit.class_kit != 'barbarian' or unit.class_level < 3
            or unit.subclass != 'berserker' or not own_turn or not raging(unit)
            or 'reckless_attack' not in unit.conditions or not strength_weapon_attack(unit)
            or unit.feature_uses.get('frenzy_used', 0)):
        return 0
    unit.feature_uses['frenzy_used'] = 1
    dice_count = rage_damage_bonus(unit.class_level)
    return dice.roll(dice_count * 2 if critical else dice_count, 6)


def unarmored_ac(dexterity: int, constitution: int, *, shield: bool = False) -> int:
    return 10 + ability_modifier(dexterity) + ability_modifier(constitution) + (2 if shield else 0)


def install_abilities(catalog, definition) -> None:
    for key, label, description, resource in (
        ('rage', 'Rage', 'Bonus Action. Resist physical damage, +2 Strength attack damage, Advantage on Strength checks and saves. Cannot cast spells or concentrate.', 'rage'),
        ('extend_rage', 'Extend Rage', 'Bonus Action. Extend your active Rage until the end of your next turn, within its ten-minute maximum.', None),
    ):
        catalog[key] = definition(id=key, label=label, kind='class_feature', cost='bonus',
            slot_level=0, concentration=False, duration_rounds=0, range_feet=0,
            touch=False, max_targets=1, target_filter='self', multi_confirm=False,
            icon=key, delivery='buff', description=description, resource=resource)
