"""Versioned authoring corrections; frozen v1/v2 contracts remain unchanged."""
from __future__ import annotations

from typing import Annotated, Literal
from pydantic import Field

from adventure import candidate_v2 as v2


class TrapStatus(v2.Strict):
    """Result-message predicate only; inert does not mean successfully disarmed."""
    op: Literal["trap_status"]
    trap: v2.Id
    state: Literal["armed", "disarmed", "inert"]


class Message(v2.Message):
    when: v2.Condition | TrapStatus


class Result(v2.Result):
    messages: list[Message] = Field(default_factory=list)


class Fixed(v2.Fixed):
    result: Result


class SkillCheck(v2.SkillCheck):
    success: Result
    failure: Result


class Dismiss(v2.Strict):
    kind: Literal["dismiss"]


class ReturnRoot(v2.Strict):
    kind: Literal["return_root"]


class OpenDocument(v2.Strict):
    kind: Literal["document"]
    document: v2.Id


Navigation = Annotated[Dismiss | ReturnRoot | OpenDocument, Field(discriminator="kind")]


class Action(v2.Action):
    resolution: Annotated[Fixed | SkillCheck, Field(discriminator="kind")]
    navigation: Navigation | None = None


class Greeting(v2.Strict):
    """Emit reviewed dialogue once on entering an eligible speaker scene.

    This dedicated flag records presentation, not a quest prerequisite producer.
    The flag is set after selecting the greeting on the pre-talk snapshot.
    """
    seen_flag: v2.Id
    text: v2.TextRef


class Scene(v2.Scene):
    greeting: Greeting | None = None


class Document(v2.Document):
    available_when: v2.Condition
    portable: bool


class ItemSource(v2.v1.ItemSource):
    visible_when: v2.Condition


class Shop(v2.Shop):
    buys_scope: Literal["stock", "priced_equipment"]


class AcceptDefeat(v2.AcceptDefeat):
    scope: Literal["package", "campaign"]


class Candidate(v2.Candidate):
    schema_version: Literal[3]
    profile: Literal["authored-district-v3"]
    actions: Annotated[list[Action], Field(min_length=1)]
    scenes: list[Scene] = Field(default_factory=list)
    documents: list[Document] = Field(default_factory=list)
    item_sources: list[ItemSource] = Field(default_factory=list)
    shops: list[Shop] = Field(default_factory=list)
    accept_defeat: AcceptDefeat | None = None


def load_candidate_v3(path, *, text_root=None) -> Candidate:
    from pathlib import Path
    from adventure.candidate_v3_validation import validate_candidate_v3
    from adventure.text_assets import TEXT_ROOT, load_catalog, read_yaml
    ir = Candidate.model_validate(read_yaml(Path(path)))
    catalog = load_catalog(ir.text_catalog, text_root if text_root is not None else TEXT_ROOT)
    validate_candidate_v3(ir, catalog)
    return ir
