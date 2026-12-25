"""Bounded Rogue 5 choices and Reaction eligibility; no shared resolver hooks.

Classes → Rogue → Cunning Strike / Uncanny Dodge, rules/SRD_CC_v5.2.pdf p63.
See NOTICE. Implements reviewed G0-R v1 for the accepted Thief build.
"""
from __future__ import annotations

from models import DecisionOption, Unit
from srd.dice import ability_modifier
from srd.feature_rules import incapacitated, is_subclass


_STRIKE_EFFECTS = (
    "cunning_strike_poison", "cunning_strike_trip", "cunning_strike_withdraw",
)


def _accepted_rogue(unit: Unit) -> bool:
    """Canonical explicit-kit/subclass classifier; sprite kind is not a grant."""
    return unit.class_level >= 5 and is_subclass(unit, "rogue", "thief")


def _validate_sneak_dice(sneak_dice: int) -> None:
    if type(sneak_dice) is not int or sneak_dice < 0:
        raise ValueError("Sneak Attack dice must be a nonnegative integer.")


def strike_options(
    attacker: Unit, defender: Unit, *, sneak_dice: int, has_personal_kit: bool,
) -> list[DecisionOption]:
    """Return the complete pre-damage choice set, including exactly one Skip.

    Rogue → Cunning Strike, rules/SRD_CC_v5.2.pdf p63. The shared consumer first
    proves an actual hit and accepted Sneak trigger/once-per-turn eligibility;
    `sneak_dice` is its original eligible dice count, before critical doubling.
    Personal kit ownership is checked by the real inventory owner, not inferred
    from tool proficiency, a sprite, another hero's bag or party currency.

    Shared `_offer_decision` already appends Skip, so its caller passes only the
    effect options from this complete list. Choosing a rider costs one original
    d6 even if condition immunity later prevents its effect. Route legality and
    living-target status after damage are shared consumers, not guessed here.
    """
    _validate_sneak_dice(sneak_dice)
    if type(has_personal_kit) is not bool:
        raise ValueError("Personal Poisoner's Kit ownership must be checked.")
    if (not _accepted_rogue(attacker) or incapacitated(attacker)
            or defender.dead or sneak_dice == 0):
        return []
    options = [DecisionOption(id="skip", label="Skip")]
    if has_personal_kit:
        options.append(DecisionOption(id="cunning_strike_poison", label="Poison (forgo 1d6)"))
    if defender.size in {"tiny", "small", "medium", "large"}:
        options.append(DecisionOption(id="cunning_strike_trip", label="Trip (forgo 1d6)"))
    options.append(DecisionOption(id="cunning_strike_withdraw", label="Withdraw (forgo 1d6)"))
    return options


def strike_dice(sneak_dice: int, option_id: str) -> int:
    """Retain original Sneak dice after one choice, before critical doubling.

    Rogue → Cunning Strike, rules/SRD_CC_v5.2.pdf p63. This helper does not
    validate whether the option was actually offered or spend an action/kit;
    shared decision admission must revalidate the legal set and retain the roll.
    """
    _validate_sneak_dice(sneak_dice)
    if option_id == "skip":
        return sneak_dice
    if option_id not in _STRIKE_EFFECTS:
        raise ValueError("Choose one Cunning Strike effect or Skip.")
    if sneak_dice == 0:
        raise ValueError("Cunning Strike requires an eligible Sneak Attack die.")
    return sneak_dice - 1


def strike_dc(attacker: Unit) -> int:
    """Rogue → Cunning Strike save DC, rules/SRD_CC_v5.2.pdf p63."""
    return 8 + attacker.proficiency_bonus + ability_modifier(attacker.dexterity)


def can_dodge(
    defender: Unit, attacker: Unit, *, hit: bool, visible: bool, attack_roll: bool,
) -> bool:
    """Can the living accepted Rogue spend its Reaction on this retained hit?

    Rogue → Uncanny Dodge, rules/SRD_CC_v5.2.pdf p63. `visible` means the actual
    server observer saw this attacker, not a discovered or remembered billboard.
    Hit/attack-roll/sight facts belong to the completed attack context. Do not
    require its attacker to remain alive after that roll. The shared consumer
    pins `attacker.id`, rechecks defender eligibility at Use, retains all rolls,
    spends Reaction once and halves this attack's damage (rounded down) once.
    """
    return bool(_accepted_rogue(defender) and not incapacitated(defender)
                and defender.reaction_available and hit and visible and attack_roll)
