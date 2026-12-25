"""Checked real Fly source projection; no casting, cleanup or flight admission.

Fly p133, Concentration p179, Flying/Fly Speed p182, Hover p183,
Combining Spell Effects p106, Speed p188, rules/SRD_CC_v5.2.pdf; see NOTICE.
Source row is the reviewed registration-v2 carrier; the caster owns its clock.
"""
from __future__ import annotations

from typing import TYPE_CHECKING, Literal

from pydantic import BaseModel, ConfigDict, Field, JsonValue, field_validator

from models import Unit
from srd.feature_rules import incapacitated

if TYPE_CHECKING:
    from game import GameSession


class FlyRegistration(BaseModel):
    """Closed existing status_sources row; empty conditions grant no fake status."""
    model_config = ConfigDict(extra='forbid', strict=True, allow_inf_nan=False)
    spell: Literal['fly']
    source: str = Field(min_length=1)
    side: Literal['player', 'ai']
    conditions: list[str] = Field(min_length=0, max_length=0)
    concentration: Literal[True]
    slot: int = Field(ge=3, le=9)
    rounds: int = Field(ge=1, le=200)
    dc: int = Field(ge=0)
    metamagic: dict[str, JsonValue]

    @field_validator('concentration', mode='before')
    @classmethod
    def actual_bool(cls, value):
        # Literal[True] alone accepts equal numeric1 in Pydantic.
        if type(value) is not bool:
            raise ValueError('Fly concentration requires an actual boolean.')
        return value


class CheckedFlySource(BaseModel):
    """Immutable scalar projection, never an independent duration/budget owner."""
    model_config = ConfigDict(extra='forbid', strict=True, frozen=True)
    caster_id: str = Field(min_length=1)
    target_id: str = Field(min_length=1)
    rounds_remaining: int = Field(ge=1, le=200)
    slot: int = Field(ge=3, le=9)
    base_fly_speed_feet: Literal[60] = 60
    effective_fly_speed_feet: int = Field(ge=0, le=60)
    hover: Literal[True] = True

    @property
    def source_key(self) -> tuple[Literal['fly'], str]:
        return 'fly', self.caster_id


_ZERO_SPEED = frozenset({'grappled', 'restrained', 'unconscious', 'paralyzed',
                         'stunned', 'petrified'})


def _fly_speed(actor: Unit) -> int:
    if actor.aim_speed_locked or set(actor.conditions) & _ZERO_SPEED:
        return 0
    slow = any(mark.get('kind') == 'slow' for mark in actor.mastery_marks)
    return 60 - 10 * slow - 10 * ('frost_slow' in actor.conditions)


def checked_fly_source(game: GameSession, actor: Unit) -> CheckedFlySource | None:
    """Project a surviving selected source from the real Game and source clock.

    Filtering ended providers precedes strongest/latest selection. Corrupt live
    clocks fail rather than looking expired and scheduling an accidental fall.
    A downed living recipient can retain another caster's actual hover benefit;
    voluntary-route admission remains a separate frame consumer.
    """
    from game import GameSession
    if not isinstance(game, GameSession):
        raise ValueError('botanical_fly_requires_actual_game')
    if not isinstance(actor, Unit) or game.units.get(actor.id) is not actor:
        raise ValueError('botanical_fly_requires_actual_target')
    registrations = []
    for index, effect in enumerate(actor.status_sources):
        if not isinstance(effect, dict):
            raise ValueError('botanical_fly_invalid_status_row')
        if effect.get('spell') != 'fly':
            continue
        try:
            registration = FlyRegistration.model_validate(effect)
        except ValueError as error:
            raise ValueError('botanical_fly_invalid_registration') from error
        registrations.append((index, registration))
    if actor.dead:
        return None
    live = []
    for index, registration in registrations:
        from game_botanical_scene_elapsed import source_unit
        caster = source_unit(game,registration.source)
        if caster is None:
            continue
        if (not isinstance(caster, Unit) or caster.id != registration.source
                or source_unit(game,caster.id) is not caster):
            raise ValueError('botanical_fly_requires_actual_caster')
        if (caster.controller != registration.side or incapacitated(caster)
                or caster.concentrating_ability != 'fly'
                or actor.id not in caster.concentration_target_ids):
            continue
        if type(caster.concentration_rounds_left) is not int:
            raise ValueError('botanical_fly_corrupt_live_clock')
        if caster.concentration_rounds_left <= 0:
            continue
        if caster.concentration_rounds_left > registration.rounds:
            raise ValueError('botanical_fly_corrupt_live_clock')
        live.append((registration.slot, index, caster, registration))
    if not live:
        return None
    _, _, caster, registration = max(live, key=lambda item: item[:2])
    return CheckedFlySource(caster_id=caster.id, target_id=actor.id,
        rounds_remaining=caster.concentration_rounds_left, slot=registration.slot,
        effective_fly_speed_feet=_fly_speed(actor))
