"""Cleric → Sear Undead, rules/SRD_CC_v5.2.pdf p37; see NOTICE.

Pure G0-CS count only; Turn selection/saves/common roll/damage remain shared.
"""
from models import Unit
from srd.dice import ability_modifier
from srd.feature_rules import incapacitated, is_subclass


def sear_dice(caster: Unit) -> int:
    """One optional common Radiant roll's d8 count, not one roll per target.

    Do not recheck already-spent Channel Divinity or Action at this trigger.
    Shared consumers prove actual Turn activation, use only original WIS
    failures and exempt this damage alone from ending that use's Turn effect.
    """
    if (caster.class_level < 5 or not is_subclass(caster, "cleric", "life_domain")
            or incapacitated(caster)):
        return 0
    return max(1, ability_modifier(caster.wisdom))
