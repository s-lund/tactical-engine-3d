"""Named cantrip upgrades, rules/SRD_CC_v5.2.pdf; see NOTICE.

Acid Splash p107; Chill Touch p115; Fire Bolt p132; Poison Spray p153;
Ray of Frost p157; Sacred Flame p159; Shocking Grasp p162;
Sorcerous Burst / Spare the Dying p163. G0-CS pure effective count/definition;
actual roll, critical, explosion, rider, target and UI consumers are shared.
"""
from dataclasses import replace

from models import Unit
from srd.abilities import AbilityDef


_DAMAGING = frozenset({"acid_splash", "chill_touch", "fire_bolt", "hurl_flame",
                      "poison_spray", "ray_of_frost", "sacred_flame",
                      "shocking_grasp", "sorcerous_burst", "starry_wisp",
                      "vicious_mockery"})


def _upgrade_steps(character_level: int) -> int:
    if type(character_level) is not int or character_level < 1:
        raise ValueError("Character level must be a positive integer.")
    return sum(character_level >= threshold for threshold in (5, 11, 17))


def damage_count(ability_id: str, character_level: int, base_count: int) -> int:
    """Add the named original-damage die upgrades once, before critical math.

    Actual caller supplies unscaled base count, not already rolled/critical
    dice. Utility, class features, leveled and unsupported cantrips stay exactly
    their prior count. Higher printed metadata does not unlock progression.
    """
    steps = _upgrade_steps(character_level)
    if type(base_count) is not int or base_count < 0:
        raise ValueError("Base damage count must be a nonnegative integer.")
    return base_count + steps if ability_id in _DAMAGING else base_count


def effective_definition(unit: Unit, ability: AbilityDef) -> AbilityDef:
    """Spare the Dying's character-level range, without mutating the catalog.

    Range/projection/admission/resolve must use this same effective definition.
    No new ownership, slot, ability, art, heal or revival is granted. Applying
    twice is idempotent; source range starts at 15 ft, never the last preview.
    """
    if ability.id != "spare_the_dying" or ability.kind != "cantrip":
        return ability
    reach = 15 * 2 ** _upgrade_steps(unit.class_level)
    return replace(ability, range_feet=reach, touch=False,
                   description=f"{reach} ft. Stabilize a creature at 0 HP that is not dead.")
