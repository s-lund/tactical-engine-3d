"""Authored opportunities; Fast Hands / Second-Story Work, SRD_CC_v5.2.pdf.

Content and consequences are user-approved adaptations; see NOTICE and
docs/c1-rogue-bard-cleric.md. Equipment salvage is a separate owner.
"""
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field, model_validator


class TacticalInteraction(BaseModel):
    model_config = ConfigDict(extra='forbid')
    id: str
    label: str
    kind: Literal['lock', 'trap', 'pocket', 'utilize', 'jump']
    x: int = Field(ge=0)
    y: int = Field(ge=0)
    target_unit_id: str = ''
    dc: int = Field(default=10, ge=1)
    items: list[str] = Field(default_factory=list)
    failure_damage: int = Field(default=0, ge=0)
    failure_text: str = 'The attempt fails; this opportunity is lost.'
    success_text: str
    jump_feet: int = Field(default=0, ge=0)
    destination: tuple[int, int] | None = None
    completed: bool = False

    @model_validator(mode='after')
    def validate_opportunity(self):
        if self.kind == 'pocket' and not self.target_unit_id:
            raise ValueError('Pocket targets need an authored creature id.')
        if self.kind == 'jump' and (not self.destination or not self.jump_feet):
            raise ValueError('Jump opportunities need distance and destination.')
        if self.kind == 'jump' and (self.jump_feet != 5 or max(abs(self.destination[0]-self.x), abs(self.destination[1]-self.y)) != 1):
            raise ValueError('This authored jump consumer supports adjacent five-foot standing hops only.')
        if self.kind == 'pocket':
            from srd.equipment import ARMOR
            if set(self.items) & (set(ARMOR) | {'shield'}):
                raise ValueError('Pockets cannot contain armor or shields; use equipment salvage.')
        return self
