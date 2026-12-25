"""Sneak Attack. SRD 5.2 Classes → Rogue → Level 1: Sneak Attack; Rogue Features.

Canonical PDF: rules/SRD_CC_v5.2.pdf. Legal: repo-root NOTICE.

Taken from the PDF: once per turn; extra d6s on a hit; Finesse or a Ranged
weapon; damage type matches the weapon; crit also doubles these dice
(Playing the Game → Damage and Healing → Critical Hits). Dice column:
1st=1d6, 3rd=2d6, … (odd levels).

The sandbox's user-locked flank/behind trigger uses the defender's facing.
Effective Advantage also qualifies under the PDF's rule. See PLAN.md.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

from combat import facing_toward
from models import Facing, Unit
from srd.classes import kit_of_kind

# Same order as grid.NEIGHBOR_STEPS (S clockwise through SE).
FACING_RING: tuple[Facing, ...] = ("S", "SW", "W", "NW", "N", "NE", "E", "SE")

Arc = Literal["front", "flank", "behind"]


@dataclass(frozen=True, slots=True)
class SneakCheck:
    """Whether this hit may add Sneak Attack dice."""

    eligible: bool
    applied: bool
    reason: str
    dice_count: int


def sneak_dice_count(rogue_level: int) -> int:
    """Rogue Features Sneak Attack column. SRD 5.2 Classes → Rogue."""
    if rogue_level < 1:
        return 0
    return (rogue_level + 1) // 2


def has_sneak_attack(unit: Unit) -> bool:
    """Sandbox rogue kit. Classes → Rogue → Level 1: Sneak Attack."""
    return kit_of_kind(unit.kind, unit.class_kit) == "rogue"


def weapon_allows_sneak(unit: Unit) -> bool:
    """SRD 5.2: the attack uses a Finesse or a Ranged weapon.

    Spell attacks are not weapons. Equipment → Weapons → Dagger is Finesse.
    """
    if unit.attack_kind == "ranged_weapon":
        return True
    if unit.attack_kind == "ranged_spell":
        return False
    return "finesse" in unit.weapon_properties


def approach_facing(
    defender_pos: tuple[int, int], attacker_pos: tuple[int, int]
) -> Facing:
    """Direction from defender to attacker on the 8-dir ring."""
    return facing_toward(defender_pos, attacker_pos)


def relative_arc(defender_facing: Facing, approach: Facing) -> Arc:
    """Where the attacker stands relative to the defender's facing.

    Offset 0 and the two front diagonals (1, 7) = front.
    Offset 2 and 6 (side) = flank.
    Offset 3, 4, 5 (rear facing + rear diagonals) = behind.

    Facing N: front N/NE/NW, flank E/W, behind S/SE/SW.
    """
    start = FACING_RING.index(defender_facing)
    incoming = FACING_RING.index(approach)
    delta = (incoming - start) % 8
    if delta in (0, 1, 7):
        return "front"
    if delta in (2, 6):
        return "flank"
    return "behind"


def positional_trigger(
    *,
    defender_facing: Facing,
    defender_pos: tuple[int, int],
    attacker_pos: tuple[int, int],
) -> tuple[bool, str]:
    """User-locked sandbox trigger: flank or behind.

    Uses the defender's facing at the start of the strike (before the
    engine turns both figures toward each other).
    """
    approach = approach_facing(defender_pos, attacker_pos)
    arc = relative_arc(defender_facing, approach)
    if arc == "behind":
        return True, "behind"
    if arc == "flank":
        return True, "flanking"
    return False, "not flanking/behind"


def evaluate_sneak(
    attacker: Unit,
    defender: Unit,
    *,
    defender_facing: Facing,
    already_used: bool,
    advantage: bool = False,
) -> SneakCheck:
    if not has_sneak_attack(attacker):
        return SneakCheck(False, False, "not a rogue", 0)
    dice = sneak_dice_count(attacker.class_level)
    if dice <= 0:
        return SneakCheck(True, False, "no sneak dice", 0)
    if not weapon_allows_sneak(attacker):
        return SneakCheck(
            True, False, "needs Finesse or a ranged weapon", dice
        )
    if already_used:
        return SneakCheck(True, False, "already used this turn", dice)
    ok, reason = positional_trigger(
        defender_facing=defender_facing,
        defender_pos=(defender.position.x, defender.position.y),
        attacker_pos=(attacker.position.x, attacker.position.y),
    )
    if ok:
        return SneakCheck(True, True, reason, dice)
    if advantage:
        return SneakCheck(True, True, "advantage", dice)
    return SneakCheck(True, False, reason, dice)
