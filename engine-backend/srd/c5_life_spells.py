"""Life spells, rules/SRD_CC_v5.2.pdf; see NOTICE.

Mass Healing Word p148; Revivify p159; Life Domain: Disciple p39; Dead p180;
Components p105–106. G0-L v2: pure count/reason/return-state helpers only.
Actual shared cast access, targets, clock, body, consent and inventory transaction
must be proved before calling. No catalog, clock, slot or material mutations.
"""
from models import Unit
from srd.abilities import spellcasting_modifier
from srd.dice import Dice
from srd.dying import recover_consciousness
from srd.feature_rules import incapacitated, is_subclass


def mass_word_healing(caster: Unit, *, effective_rank: int, dice: Dice) -> int:
    """One common cast roll, before each recipient's current maximum cap.

    Shared caller proves actual owned legal cast and paid/effective rank pair;
    this calculation does not recheck a slot already spent. Disciple uses the
    effective healing rank, never a revived target's separate fixed return HP.
    """
    if type(effective_rank) is not int or effective_rank < 3:
        raise ValueError("Mass Healing Word requires an effective rank of at least 3.")
    modifier = spellcasting_modifier(caster)
    if is_subclass(caster, "cleric", "life_domain"):
        modifier += 2 + effective_rank
    return max(0, dice.roll(2 + effective_rank - 3, 4) + modifier)


def revivify_reason(caster: Unit, target: Unit, *, now_round: int,
                    personal_diamond: bool, willing: bool,
                    body_eligible: bool) -> str | None:
    """Pre-spend refusal from actual checked G0-L v2 facts; never truthy guesses.

    Server owns clock, accessible personal 300+GP diamond, attempt-specific
    spirit consent and actual body adequate for life. Missing nonessential parts
    are not restored and do not by themselves forbid an eligible body. Unknown
    cause/timing/body fails closed. This never grants a spell or spends a slot.
    """
    if (type(now_round) is not int or now_round < 0
            or any(type(value) is not bool for value in
                   (personal_diamond, willing, body_eligible))):
        return "Revivify requires verified clock, material, spirit and body details."
    if (caster.class_level < 5 or not is_subclass(caster, "cleric", "life_domain")
            or "revivify" not in caster.granted_abilities):
        return "Revivify is not prepared for this caster."
    if incapacitated(caster) or not caster.action_available:
        return "The caster cannot take this Magic action."
    if not any(type(getattr(caster, f"spell_slots_{r}", 0)) is int and getattr(caster, f"spell_slots_{r}", 0) > 0
               for r in (3, 4, 5, 6)):
        return "A level-3 spell slot is required."
    if not target.dead:
        return "The creature is still alive."
    if target.death_cause == "old_age":
        return "Revivify cannot restore a creature that died of old age."
    if target.death_cause not in {"combat", "hp_max_zero"}:
        return "The cause of death is unknown."
    if type(target.death_round) is not int or target.death_round < 0:
        return "The time of death is unknown."
    age = now_round - target.death_round
    if age < 0:
        return "The recorded time of death is in the future."
    if age > 10:
        return "The creature has been dead for more than 1 minute."
    if target.hp_max <= 0:
        return "The creature's current Hit Point maximum cannot hold 1 Hit Point."
    if not body_eligible:
        return "An eligible body is required."
    if not personal_diamond:
        return "The caster needs an accessible personal diamond worth at least 300 GP."
    if not willing:
        return "The creature's spirit refuses revival."
    return None


def revive(target: Unit) -> None:
    """Fixed 1-HP return state after the shared atomic eligible cast transaction.

    Clear only actual death/death-save/zero-HP state. Existing consciousness
    cleanup preserves separate magical sleep and all other represented ongoing
    effects, Prone, dropped items and maximum reduction. Exhaustion levels and
    attunements are not represented: no inferred new fields or full support.
    """
    if not target.dead or target.hp_max <= 0:
        raise ValueError("An eligible dead creature with a positive current maximum is required.")
    target.dead = False
    target.hp = 1
    target.death_round = None
    target.death_cause = "unknown"
    recover_consciousness(target)
