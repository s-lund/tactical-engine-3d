"""Sorcerer → Sorcerous Restoration, rules/SRD_CC_v5.2.pdf p65–66.

Rules Glossary → Short Rest p187; see NOTICE. G0-CS actual resource helpers;
the shared authored-rest consumer alone proves the completed rest/window.
Requires BM26a's actual closed durable marker, never a guessed legacy default.
"""
from models import Unit
from srd.feature_rules import is_subclass


def restoration_max(unit: Unit) -> int:
    """Maximum chosen recovery now; no optional resource is spent by a preview.

    Sorcerer Features p65 gives natural SP capacity equal to class level. At
    accepted L5, regain up to two expended SP. Higher source arithmetic here
    grants no higher-level progression/access. No Action/Bonus/Reaction or
    Incapacitated restriction is invented for this completed rest benefit.
    """
    if (unit.class_level < 5 or not is_subclass(unit, "sorcerer", "draconic_sorcery")
            or unit.dead or unit.hp <= 0 or unit.sorcerous_restoration_used):
        return 0
    points = unit.feature_uses.get("sorcery_points")
    if type(points) is not int or points < 0 or points >= unit.class_level:
        return 0  # A missing/invalid resource entry is not evidence of spending.
    return min(unit.class_level // 2, unit.class_level - points)


def use_restoration(unit: Unit, amount: int) -> None:
    """Commit a legal optional amount atomically; invalid/Skip changes nothing.

    Caller validates the actual completed Short Rest and revisioned window
    before this helper. Long Rest, durable/arena copies and restart are owned
    by reviewed BM26a resources/schema5 consumers. No rest or clock runs here.
    """
    if type(amount) is not int or amount <= 0 or amount > restoration_max(unit):
        raise ValueError("Choose a legal positive Sorcerous Restoration amount.")
    unit.feature_uses["sorcery_points"] += amount
    unit.sorcerous_restoration_used = True
