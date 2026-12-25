"""Geas: command menu, status record and the penalty for defiance (TKT-115).

Canonical source: Spell Descriptions -> Geas (p. 135), rules/SRD_CC_v5.2.pdf;
attribution in repo-root NOTICE. Command menu: docs/c5-l4-l6-spell-adaptations.md, A2.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from models import Unit

SPELL_ID = "geas"
ROUNDS_PER_DAY = 14_400
DURATION_ROUNDS = 30 * ROUNDS_PER_DAY


@dataclass(frozen=True)
class GeasCommand:
    id: str
    text: str
    # True when harming the caster's side is "directly counter to your command".
    forbids_harm: bool


# None of these is suicidal, so the spell's early-end clause cannot arise.
COMMANDS: dict[str, GeasCommand] = {
    command.id: command for command in (
        GeasCommand("harm_none", "Do no harm to me or my companions.", True),
        GeasCommand("stand_aside", "Stand aside and take no part in any fight.", True),
        GeasCommand("keep_silent", "Tell no one that we were here.", False),
    )
}


def geas_source(caster: Unit, command_id: str, rank: int) -> dict[str, Any]:
    return {
        "spell": SPELL_ID, "source": caster.id, "side": caster.controller,
        "conditions": ["charmed", "geas"], "rounds": DURATION_ROUNDS,
        "concentration": False, "slot": rank, "command": command_id,
    }


def punish_defiance(session: Any, attacker_id: str, harmed_ids: list[str]) -> int:
    """5d10 Psychic when a Geas target attacks the caster's side, at most once each day."""
    from srd.dice import Dice

    attacker = session.units.get(attacker_id)
    if attacker is None or attacker.dead or attacker.hp <= 0:
        return 0
    now = int(getattr(session, "campaign_round_origin", None) or 0)
    for effect in attacker.status_sources:
        command = COMMANDS.get(effect.get("command", ""))
        if effect.get("spell") != SPELL_ID or command is None or not command.forbids_harm:
            continue
        if not any(session.units[i].controller == effect["side"] for i in harmed_ids if i in session.units):
            continue
        last = effect.get("punished_round")
        if last is not None and now - last < ROUNDS_PER_DAY:
            continue
        effect["punished_round"] = now
        dice = Dice(session.rng)
        dealt = session._hurt(attacker, dice.roll(5, 10), dice, damage_type="psychic",
                              source=session.units.get(effect["source"]), spell=SPELL_ID)
        session._push_log("damage", actor=attacker.name, target=attacker.name, damage=dealt, attack_name="Geas",
                          text=f"{attacker.name} defies the Geas (“{command.text}”) and takes {dealt} Psychic damage.")
        return dealt
    return 0
