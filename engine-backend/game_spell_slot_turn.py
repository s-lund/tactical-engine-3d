"""Live paid-casting economy, independent of portable spell resources.

Spellcasting → One Spell with a Spell Slot per Turn, p105,
rules/SRD_CC_v5.2.pdf; attribution: NOTICE. Quickened Spell's broader
level-1+ restriction remains a separate casting rule (Sorcerer p67).
"""
from __future__ import annotations

from typing import TYPE_CHECKING, Literal

from pydantic import BaseModel, ConfigDict, Field, StrictStr, field_validator

if TYPE_CHECKING:
    from models import Unit
    from srd.abilities import AbilityDef


PAID_SPELL_SLOT_TURN_REASON = 'You already used a spell slot to cast a spell this turn.'


def paid_cast_rank(caster: Unit, ability: AbilityDef) -> int | None:
    """Return an actual slot payment, excluding free casts/source activations.

    Font of Magic converts resources without casting; item charges are not
    spell slots. Effective rank (e.g. Twinned) never substitutes for payment.
    """
    from srd.metamagic import source_activation
    if ability.kind != 'spell' or ability.slot_level < 1 or source_activation(caster, ability):
        return None
    free_key = {'hunters_mark': 'hunters_mark_free',
                'divine_smite': 'divine_smite_free'}.get(ability.id)
    if free_key is not None and caster.feature_uses.get(free_key, 0) > 0:
        return None
    if ability.paid_slot_level is None or ability.paid_slot_level == 1:
        from srd.magic_initiate import free_cast_available
        if free_cast_available(caster, ability.id):
            return None
    from srd.c5_tier4 import tier4_free_cast_available
    chosen_rank = ability.paid_slot_level if ability.paid_slot_level is not None else ability.slot_level
    if tier4_free_cast_available(caster, ability.id, rank=chosen_rank):
        return None
    return chosen_rank


class SpellSlotTurn(BaseModel):
    """Payments by each caster on the current combatant's turn.

    The owning GameSession graph is captured by ordinary replay/Work/HTTP
    deepcopy rollback. Durable saves recover a precombat exploration checkpoint;
    they never serialize or reconstruct a partially spent live turn.
    """
    model_config = ConfigDict(extra='forbid', validate_assignment=True, strict=True)
    paid_casts: dict[StrictStr, Literal[1, 2, 3, 4, 5, 6, 7, 8, 9]] = Field(default_factory=dict)

    @field_validator('paid_casts', mode='before')
    @classmethod
    def checked_ranks(cls, value):
        if not isinstance(value, dict) or any(type(rank) is not int for rank in value.values()):
            raise ValueError('Paid spell ranks must be checked integers.')
        return value

    def require(self, caster: Unit, ability: AbilityDef) -> None:
        if paid_cast_rank(caster, ability) is not None and caster.id in self.paid_casts:
            raise ValueError(PAID_SPELL_SLOT_TURN_REASON)

    def record(self, caster_id: str, rank: int) -> None:
        if caster_id in self.paid_casts:
            raise ValueError(PAID_SPELL_SLOT_TURN_REASON)
        self.paid_casts = {**self.paid_casts, caster_id: rank}

    def reset(self) -> None:
        self.paid_casts = {}
