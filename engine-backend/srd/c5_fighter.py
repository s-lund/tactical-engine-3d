"""Bounded Fighter 5 helpers; shared action/movement consumers are separate.

Classes → Fighter → Extra Attack / Tactical Shift, rules/SRD_CC_v5.2.pdf p48;
Rules Glossary → Attack [Action], p177. See NOTICE. Implements G0-F v1.
"""
from __future__ import annotations

from math import isfinite

from models import Unit
from srd.feature_rules import incapacitated, is_subclass


def _accepted_fighter(unit: Unit) -> bool:
    """Use the canonical kit classifier; appearance cannot override explicit kit."""
    return unit.class_level >= 5 and is_subclass(unit, "fighter", "champion")


def attack_limit(unit: Unit) -> int:
    """Attack-action capacity, not permission to attack or a durable turn budget.

    Fighter → Extra Attack (L5: 2) / Two Extra Attacks (L11: 3), rules/SRD_CC_v5.2.pdf p48.
    The shared consumer must restrict this to own-turn Attack actions; Opportunity/
    Light/Nick/Mastery attacks do not create this budget. Only the accepted Champion slice expands.
    """
    if not _accepted_fighter(unit):
        return 1
    return 3 if unit.class_level >= 11 else 2


def tactical_shift_distance(unit: Unit, speed_squares: float) -> float:
    """Return the optional post-Second-Wind budget in grid squares.

    Fighter → Tactical Shift, rules/SRD_CC_v5.2.pdf p48. The caller supplies
    current effective Speed, not remaining ordinary movement. Do not recheck
    Bonus Action/uses here: legal activation already spent them, including the
    last use. Full HP and healing prevention do not remove the movement benefit.

    This pure helper neither establishes a trigger nor validates a route. Shared
    admission/Use/playback consumers must prove the real activation and recheck
    current Speed, living actor, footprints, occupancy, cost and route start.
    """
    if not isfinite(speed_squares) or speed_squares < 0:
        raise ValueError("Effective Speed must be finite and nonnegative.")
    if not _accepted_fighter(unit) or incapacitated(unit):
        return 0.0
    return speed_squares / 2
