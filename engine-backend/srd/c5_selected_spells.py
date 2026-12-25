"""Fireball131 / Font of Magic66, rules/SRD_CC_v5.2.pdf; see NOTICE.

G0-S pure count/cost rules only. Shared consumers own actual selected access,
paid/effective rank, class minimum, economy/resources, saves/typed damage,
objects and Metamagic. Higher arithmetic never unlocks higher progression.
"""


def font_cost(rank: int) -> int:
    """Creating Spell Slots table p66 (rules/SRD_CC_v5.2.pdf), ranks 1–5 (max created = 5).

    Actual creation requires minimum Sorcerer levels 2/3/5/7/9, available Bonus
    Action and these actual personal unspent SP. These rank-only costs do not
    grant a slot, spend points, cap excess or certify any caster's eligibility.
    """
    if type(rank) is not int or rank not in (1, 2, 3, 4, 5):
        raise ValueError("Font creation supports checked slot levels 1 through 5.")
    return (2, 3, 5, 6, 7)[rank - 1]


def fireball_dice(effective_rank: int) -> int:
    """Fireball131: common8d6 plus1d6 per effective slot level above3.

    Caller uses this original count once before the common casting roll and
    actual optional Metamagic; a save has no critical doubling. Paid slot is
    separately checked/spent by the shared SlotContext consumer, including
    after its last slot has been paid. No resource or catalog is mutated here.
    """
    if type(effective_rank) is not int or effective_rank < 3:
        raise ValueError("Fireball requires a checked effective slot level of at least 3.")
    return 8 + effective_rank - 3
