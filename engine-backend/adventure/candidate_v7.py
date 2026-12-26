"""Strict candidate7 authoring types; static shape is not runtime admission.

The status-preserving milestone uses the existing reward fields. The only new
shapes are a confirmed encounter check and an engine-owned encounter alert latch.
Candidate1–6 remain immutable. Rules: rules/SRD_CC_v5.2.pdf; see NOTICE.
"""
from __future__ import annotations

from typing import Annotated, Literal

from pydantic import Field

from adventure import candidate as v1
from adventure import candidate_v6 as v6


class EncounterCheck(v6.SkillCheck):
    """A real check whose failure starts the declared encounter after its time."""
    kind: Literal['encounter_check']
    failure_encounter: v1.Id


class Encounter(v6.Encounter):
    """Optional existing own flag latched only by an actual encounter start."""
    alerted_flag: v1.Id | None = None


class Action(v6.Action):
    resolution: Annotated[v6.Fixed | v6.SkillCheck | v6.HeroOperation | EncounterCheck,
        Field(discriminator='kind')]


class Candidate(v6.Candidate):
    schema_version: Literal[7]
    profile: Literal['authored-district-v7']
    encounters: list[Encounter] = Field(default_factory=list)
    actions: Annotated[list[Action], Field(min_length=1)]


def load_candidate_v7_static(path, *, text_root=None) -> Candidate:
    """Read/validate authoring only; never compose, bind consumers or start play."""
    from pathlib import Path
    from adventure.candidate_v7_validation import validate_candidate_v7
    from adventure.text_assets import TEXT_ROOT
    from adventure.loader import read_yaml_fast as read_yaml, load_supplemented_fast as load_supplemented

    ir = Candidate.model_validate(read_yaml(Path(path)))
    catalog = load_supplemented(ir.text_catalog, ir.text_supplements,
        TEXT_ROOT if text_root is None else text_root)
    validate_candidate_v7(ir, catalog)
    return ir
