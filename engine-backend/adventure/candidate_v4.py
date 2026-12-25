"""Candidate v4 (BM17): route-end trap access and mirrored trap actions.

The frozen v1/v2/v3 contracts remain byte-identical. v4 adds exactly three
things: a route trap may declare `access: route_ends`; an action or scene may be
a `mirror_of` an own-location trap action or scene, placed at the other end of
that trap's route; and a package may add reviewed text supplements to its
catalog. Everything else is v3. Semantics: docs/adventure-candidates-v4.md.
"""
from __future__ import annotations

from typing import Annotated, Literal

from pydantic import Field

from adventure import candidate_v2 as v2
from adventure import candidate_v3 as v3

SupplementId = Annotated[str, Field(pattern=r"^[a-z][a-z0-9_-]*$")]


class Trap(v2.Trap):
    """`route_ends`: search and disarm are also available from the other end of
    the trap's route. The trap, its numbers and its trigger are unchanged."""
    access: Literal["own_location", "route_ends"] = "own_location"


class Action(v3.Action):
    """A mirror repeats its original exactly except id, evidence, location and label."""
    mirror_of: v2.Id | None = None


class Scene(v3.Scene):
    """A mirror repeats its original except id, evidence, location and action IDs."""
    mirror_of: v2.Id | None = None


class Candidate(v3.Candidate):
    schema_version: Literal[4]
    profile: Literal["authored-district-v4"]
    text_supplements: list[SupplementId] = Field(default_factory=list)
    traps: list[Trap] = Field(default_factory=list)
    actions: Annotated[list[Action], Field(min_length=1)]
    scenes: list[Scene] = Field(default_factory=list)


def load_candidate_v4(path, *, text_root=None) -> Candidate:
    from pathlib import Path
    from adventure.candidate_v4_validation import validate_candidate_v4
    from adventure.text_assets import TEXT_ROOT, read_yaml
    from adventure.text_supplements import load_supplemented
    ir = Candidate.model_validate(read_yaml(Path(path)))
    catalog = load_supplemented(ir.text_catalog, ir.text_supplements,
                                text_root if text_root is not None else TEXT_ROOT)
    validate_candidate_v4(ir, catalog)
    return ir
