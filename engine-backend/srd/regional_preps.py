"""Weapon edges that a regional supply gives the party for one battle.

These are original adventure items, not SRD items. Where the shop promises "+1 to weapon
attack and damage rolls", the bonus works like `Weapon, +1, +2, or +3` (Magic Items A-Z,
rules/SRD_CC_v5.2.pdf p. 250): both the attack roll and the damage roll.

The bonus is read from the condition, so removing the condition ends it. Nothing is written
into the hero's own attack fields that a later cleanup could miss.
"""
from __future__ import annotations

from models import Unit

WEAPON_ATTACK_KINDS = frozenset({"melee", "ranged_weapon"})

# Preps whose copy promises "+1 to weapon attack and damage rolls".
WEAPON_DAMAGE_EDGES = frozenset({
    "ww_viz_alloy_edge",
    "sf_silver_edge",
    "gw_ash_ward",
    "nw_ant_balm",
    "ci_vault_anchor_ward",
})

# Holbein Quicklime: +1 to weapon attack rolls against Oozes only, and it guards worn and
# held gear from their acid.
OOZE_EDGE = "gw_alkali_lime"

# Shelleater Bog-Wader Stakes: the wearer ignores snares and shell-pits on the ground.
BOG_WADERS = "sf_bog_waders"


def edge_damage_bonus(attacker: Unit, kind: str) -> int:
    """+1 weapon damage while an edge is active. A Beast form does not strike with the weapon."""
    if kind not in WEAPON_ATTACK_KINDS or attacker.wild_shape_backup:
        return 0
    return 1 if WEAPON_DAMAGE_EDGES.intersection(attacker.conditions) else 0


def ooze_attack_bonus(attacker: Unit, defender: Unit, kind: str) -> int:
    if kind not in WEAPON_ATTACK_KINDS or attacker.wild_shape_backup:
        return 0
    return 1 if OOZE_EDGE in attacker.conditions and defender.creature_type == "ooze" else 0


def gear_guarded_from_acid(unit: Unit) -> bool:
    return OOZE_EDGE in unit.conditions


def shift_gear_bonus(unit: Unit, field: str, amount: int) -> None:
    """Add to `attack_bonus` or `armor_class` of the hero's own gear.

    In Wild Shape that gear sits in the backup, and the Beast's own numbers stay as they are.
    Giving and taking back both go through here, so a druid who changes shape in between
    neither keeps nor loses a point.
    """
    if unit.wild_shape_backup:
        if isinstance(unit.wild_shape_backup.get(field), int):
            unit.wild_shape_backup = {**unit.wild_shape_backup, field: unit.wild_shape_backup[field] + amount}
        return
    setattr(unit, field, getattr(unit, field) + amount)
