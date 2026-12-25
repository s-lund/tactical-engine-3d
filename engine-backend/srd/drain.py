"""Hit Point maximum reduction (BM20).

Rules: Playing the Game → Dropping to 0 Hit Points (Hit Point Maximum of 0) and
Healing; Rules Glossary → Long Rest ("If your Hit Point maximum was reduced, it
returns to normal"); Monsters → Specter and Wight (Life Drain);
rules/SRD_CC_v5.2.pdf; see NOTICE.

`hp_max` is the creature's current maximum, so every existing healing cap
already respects a reduction. `hp_max_reduction` records how far it sits below
normal so a Long Rest can restore it. Advancement adds to `hp_max` and leaves
the reduction alone, so the normal maximum (`hp_max + hp_max_reduction`) rises
with it. Player decision (BM20 grill, 1 October 2026): the amount is the damage
taken after resistance or immunity, including any part absorbed by Temporary
Hit Points, and is not capped at the target's remaining Hit Points.
"""
from __future__ import annotations

from srd.dying import mark_zero_hp


def normal_hp_max(unit) -> int:
    return unit.hp_max + unit.hp_max_reduction


def reduce_hp_max(unit, amount: int) -> int:
    """Lower the current maximum by `amount`; returns the reduction applied.

    Current Hit Points never exceed the new maximum. A maximum of 0 kills.
    """
    amount = max(0, int(amount))
    if amount <= 0 or unit.dead or unit.hp_max <= 0:
        return 0
    applied = min(amount, unit.hp_max)
    unit.hp_max -= applied
    unit.hp_max_reduction += applied
    unit.hp = min(unit.hp, unit.hp_max)
    if unit.hp_max <= 0:
        unit.hp = 0
        unit.temp_hp = 0
        mark_zero_hp(unit)  # A creature dies if its Hit Point maximum reaches 0.
        unit.dead = True
    return applied


def restore_hp_max(unit) -> None:
    """Long Rest: a reduced maximum returns to normal."""
    if unit.hp_max_reduction:
        unit.hp_max += unit.hp_max_reduction
        unit.hp_max_reduction = 0
