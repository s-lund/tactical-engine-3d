"""Closed botanical records for the reviewed G1 State6 integration.

Source: bm25c-g1-v1 BOTANICAL_CONTRACTS.md, typed durable-state section;
SRD_CC_v5.2.pdf: Giant Spider pp350–351, Breaking Objects pp177–178.
No State keys, migration, clock, lifecycle or runtime registration here. See NOTICE.
"""
from typing import Annotated, Literal

from pydantic import ConfigDict, Field, model_validator

from adventure.district_record_base import Roll
from adventure.botanical_object_burning import AuthoredObjectBurning
from fast_copy import FastCopyModel

Nat = Annotated[int, Field(strict=True, ge=0)]
Text = Annotated[str, Field(strict=True, min_length=1)]


class Model(FastCopyModel):
    model_config = ConfigDict(extra='forbid', strict=True, allow_inf_nan=False)


class RepairAttempt(Model):
    revision: Nat
    roll: Roll
    ended_round: Nat

    @model_validator(mode='before')
    @classmethod
    def strict_existing_roll(cls, value):
        if not isinstance(value, dict):
            return value
        roll = value.get('roll')
        if isinstance(roll, Roll):
            roll = roll.model_dump()
        if isinstance(roll, dict):
            if (type(roll.get('hero')) is not str or not roll['hero'].strip()
                    or type(roll.get('d20')) is not int or not 1 <= roll['d20'] <= 20
                    or type(roll.get('total')) is not int or type(roll.get('success')) is not bool):
                raise ValueError('RepairAttempt requires the actual strict hero/d20/total/success Roll.')
        return value


class AuthoredSpanState(Model):
    phase: Literal['prepared', 'needs_preparation', 'repaired']
    preparation_revision: Nat
    attempts: list[RepairAttempt]

    @model_validator(mode='after')
    def retained_revision_history(self):
        revisions = [attempt.revision for attempt in self.attempts]
        if revisions != list(range(len(revisions))):
            raise ValueError('Every actual prepared attempt revision must remain in increasing history from zero.')
        successes = [index for index, attempt in enumerate(self.attempts) if attempt.roll.success]
        if self.phase == 'prepared':
            if successes or self.preparation_revision != len(self.attempts):
                raise ValueError('A prepared revision follows retained failures by one actual preparation.')
        elif (not self.attempts or self.preparation_revision != self.attempts[-1].revision
                or (self.phase == 'needs_preparation' and successes)
                or (self.phase == 'repaired' and successes != [len(self.attempts) - 1])):
            raise ValueError('Failed and repaired phases must match the retained current attempt outcome.')
        return self


class AuthoredObjectState(Model):
    hp: Annotated[int, Field(strict=True, ge=0, le=10)]
    burning: AuthoredObjectBurning | None = None

    @model_validator(mode='after')
    def destroyed_not_burning(self):
        if self.hp == 0 and self.burning is not None:
            raise ValueError('destroyed_authored_object_cannot_burn')
        return self


class WebContactCell(Model):
    x: Nat
    y: Nat
    height_feet: Nat


class MonsterWebState(Model):
    owner_actor: Text
    encounter: Text
    location: Text
    target_hero: Text
    contact_cells: Annotated[list[WebContactCell], Field(min_length=1)]
    hp: Annotated[int, Field(strict=True, ge=0, le=5)]
    created_round: Nat
    destroyed_round: Nat | None

    @model_validator(mode='after')
    def actual_contact_and_tombstone(self):
        columns = [(cell.x, cell.y) for cell in self.contact_cells]
        if len(columns) != len(set(columns)) or len({cell.height_feet for cell in self.contact_cells}) != 1:
            raise ValueError('Actual full-footprint contact cells are unique on one supported stand height.')
        if (self.hp == 0) != (self.destroyed_round is not None):
            raise ValueError('Web HP0 and a retained destruction timestamp must agree.')
        if self.destroyed_round is not None and self.destroyed_round < self.created_round:
            raise ValueError('A Web cannot be destroyed before its creation.')
        return self
