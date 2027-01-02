"""Attack rolls vs Armor Class. SRD 5.2 Playing the Game → Attack Rolls,
Advantage/Disadvantage, and Critical Hits.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

from srd.dice import Dice

Outcome = Literal["hit", "miss"]


@dataclass(frozen=True, slots=True)
class AttackResult:
    d20: int
    d20_total: int
    target_ac: int
    outcome: Outcome
    critical: bool
    damage: int
    damage_faces: tuple[int, ...] = ()
    d20_other: int | None = None
    advantage: bool = False
    disadvantage: bool = False
    extra_bonus: int = 0
    intercepted: bool = False
    deferred_damage: tuple[int, int, int, bool] | None = None


def _attack_hits(face: int, attack_bonus: int, target_ac: int, critical_threshold: int = 20) -> bool:
    if face == 1:
        return False
    return face >= critical_threshold or face + attack_bonus >= target_ac


def estimated_hit_chance(
    attack_bonus: int,
    target_ac: int,
    *,
    advantage: bool = False,
    disadvantage: bool = False,
    extra_bonus: int = 0,
    critical_threshold: int = 20,
) -> int:
    """Estimate an attack's hit percentage, including natural 1 and 20.

    SRD 5.2 Playing the Game → Advantage/Disadvantage resolves one d20
    after selecting the higher or lower face from two rolls. The public
    estimate remains an integer percentage for the existing HUD contract.
    """
    effective_advantage = advantage and not disadvantage
    effective_disadvantage = disadvantage and not advantage
    if not effective_advantage and not effective_disadvantage:
        hits = sum(
            _attack_hits(face, attack_bonus + extra_bonus, target_ac, critical_threshold)
            for face in range(1, 21)
        )
        return hits * 5

    hits = 0
    for first in range(1, 21):
        for second in range(1, 21):
            face = (
                max(first, second)
                if effective_advantage
                else min(first, second)
            )
            if _attack_hits(face, attack_bonus + extra_bonus, target_ac, critical_threshold):
                hits += 1
    return round(hits * 100 / 400)


def resolve_attack(
    dice: Dice,
    *,
    attack_bonus: int,
    target_ac: int,
    damage_dice: int,
    damage_die: int,
    damage_modifier: int,
    advantage: bool = False,
    disadvantage: bool = False,
    extra_bonus: int = 0,
    great_weapon_fighting: bool = False,
    auto_crit: bool = False,
    critical_threshold: int = 20,
    defer_damage: bool = False,
    reroll_ones: bool = False,
    negate_critical: bool = False,
) -> AttackResult:
    effective_advantage = advantage and not disadvantage
    effective_disadvantage = disadvantage and not advantage
    other: int | None = None
    if effective_advantage or effective_disadvantage:
        first, second = dice.d20(), dice.d20()
        if effective_advantage:
            face, other = max(first, second), min(first, second)
        else:
            face, other = min(first, second), max(first, second)
    else:
        face = dice.d20()
    # Character Species → Halfling → Luck, rules/SRD_CC_v5.2.pdf p. 86.
    if reroll_ones and face == 1:
        face = dice.d20()
    total = face + attack_bonus + extra_bonus

    def pack(
        *,
        outcome: Outcome,
        critical: bool,
        damage: int,
        damage_faces: tuple[int, ...] = (),
        deferred_damage=None,
    ) -> AttackResult:
        return AttackResult(
            d20=face,
            d20_other=other,
            d20_total=total,
            target_ac=target_ac,
            outcome=outcome,
            critical=critical,
            damage=damage,
            damage_faces=damage_faces,
            advantage=effective_advantage,
            disadvantage=effective_disadvantage,
            extra_bonus=extra_bonus,
            deferred_damage=deferred_damage,
        )

    if face == 1:
        return pack(outcome="miss", critical=False, damage=0)
    if face < critical_threshold and total < target_ac:
        return pack(outcome="miss", critical=False, damage=0)
    critical = (face >= critical_threshold or auto_crit) and not negate_critical
    if defer_damage:
        return pack(outcome='hit', critical=critical, damage=0,
                    deferred_damage=(damage_dice, damage_die, damage_modifier, great_weapon_fighting))
    n = damage_dice * 2 if critical else damage_dice
    faces = tuple(dice.roll_faces(n, damage_die))
    if great_weapon_fighting:
        faces = tuple(3 if face <= 2 else face for face in faces)
    damage = max(0, sum(faces) + damage_modifier)
    return pack(
        outcome="hit",
        critical=critical,
        damage=damage,
        damage_faces=faces,
    )
