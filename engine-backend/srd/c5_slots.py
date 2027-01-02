"""Closed paid/effective slot context, Spellcasting SRD_CC_v5.2.pdf; NOTICE.

Printed arithmetic and Twinned effective levels do not grant higher progression.
Slot payment always uses the represented personal rank, never the effect rank.
"""
from dataclasses import replace
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


class SlotContext(BaseModel):
    model_config = ConfigDict(extra='forbid', frozen=True, strict=True)
    paid_rank: Literal[1, 2, 3, 4, 5, 6, 7, 8, 9]
    effective_rank: int = Field(ge=1)

    @field_validator('paid_rank', 'effective_rank', mode='before')
    @classmethod
    def exact_integer(cls, value):
        if type(value) is not int:
            raise ValueError('Spell ranks must be checked integers.')
        return value

    @model_validator(mode='after')
    def no_reduced_effect(self):
        if self.effective_rank < self.paid_rank:
            raise ValueError('An effective spell rank cannot be below its paid rank.')
        return self


def slot_context(ability) -> SlotContext:
    return SlotContext(paid_rank=ability.paid_slot_level if ability.paid_slot_level is not None
                       else ability.slot_level, effective_rank=ability.slot_level)


def paid_definition(ability, rank: int):
    if type(rank) is not int or rank not in (1, 2, 3, 4, 5, 6, 7, 8, 9) or rank < ability.slot_level:
        raise ValueError('Choose a represented slot at or above the spell level.')
    if ability.metamagic:
        raise ValueError('Choose the paid slot before applying Metamagic.')
    return replace(ability, slot_level=rank, paid_slot_level=rank)


def available_ranks(unit, minimum: int, *, ability_id: str | None = None) -> list[int]:
    # BM28 reviewed worksheet: the old Magic Weapon consumer has not yet
    # acquired the printed level-three target/bonus/duration behavior.
    maximum = 2 if ability_id == 'magic_weapon' else 9
    ranks = [rank for rank in (1, 2, 3, 4, 5, 6, 7, 8, 9) if rank >= minimum
             and rank <= maximum and getattr(unit, f'spell_slots_{rank}', 0) > 0]
    if minimum == 1 and ability_id and 1 not in ranks:
        from srd.magic_initiate import free_cast_available
        if free_cast_available(unit, ability_id):
            ranks = [1, *ranks]
    if ability_id and minimum not in ranks:
        from srd.c5_species import species_free_cast_available
        from srd.c5_warlock import warlock_free_cast_available
        from srd.c5_scrolls import active_scroll_override
        from srd.c5_tier4 import tier4_free_cast_available
        if (
            species_free_cast_available(unit, ability_id)
            or warlock_free_cast_available(unit, ability_id)
            or active_scroll_override(unit, ability_id) is not None
            or tier4_free_cast_available(unit, ability_id, rank=minimum)
        ):
            ranks = sorted({minimum, *ranks})
    return ranks
