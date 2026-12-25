"""Spell Descriptions → Word of Recall, rules/SRD_CC_v5.2.pdf p. 175."""
from __future__ import annotations

from combat import chebyshev_distance
from srd.c5_l4_l6_spells import SpellSpec

ID = "word_of_recall"
LABEL = "Word of Recall"
SPELL_SPEC = SpellSpec(
    ID, LABEL, 6, "conjuration", 175, "Action", 5, "V", 0, False,
    False, 0, None, "", "", "", True, "teleport",
)
CLASS_LIST_ENTRIES = {
    ID: {"name": LABEL, "level": 6, "school": "conjuration", "classes": ["cleric"]},
}
EXPLORATION_IDS = (ID,)
CHOICE_IDS = (ID,)


def install_abilities(abilities, definition):
    abilities[ID] = definition(
        id=ID, label=LABEL, kind="spell", cost="action", slot_level=6,
        concentration=False, duration_rounds=0, touch=False,
        range_feet=5, target_filter="self", max_targets=0, multi_confirm=False,
        icon=ID, delivery="buff", requires_los=False,
        description="Designate this spot as your sanctuary or return there with up to five "
                    "willing creatures within 5 feet. Returning without a sanctuary wastes the spell.",
    )


def nearest_spaces(anchor, travelers, cells):
    """Plan all footprints before committing. Break distance ties in reading order."""
    if len(travelers) > 6:
        raise ValueError("Only five companions can travel with you.")
    free = set(cells)
    ordered = sorted(free, key=lambda p: (chebyshev_distance(anchor, p), p[1], p[0]))
    result = {}
    for uid, (width, height) in travelers.items():
        for x, y in ordered:
            footprint = {(x + dx, y + dy) for dx in range(width) for dy in range(height)}
            if footprint <= free:
                free -= footprint
                result[uid] = (x, y)
                break
        else:
            raise ValueError("There is no room at the sanctuary for everyone.")
    return result
