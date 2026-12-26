"""Strict successor authoring types; static validity never admits runtime support.

Own completed actions reuse durable used_actions independently of repeatability.
Quiet visibility reuses location/light/living visual-witness eligibility; this
version adds no tactical LOS, range or clock. SRD_CC_v5.2.pdf; see NOTICE.
"""
from __future__ import annotations

from typing import Annotated, Literal
from pydantic import Field
from adventure import candidate as v1
from adventure import candidate_v2 as v2
from adventure import candidate_v3 as v3
from adventure import candidate_v6 as v6
from adventure import candidate_v7 as v7
from adventure.botanical_scene_declarations import MeasuredObjectDeclaration, MeasuredSceneDeclaration


class ActionCompleted(v1.Strict):
    op: Literal['action_completed']
    action: v1.Id
    value: bool


class ActorOutcome(v1.Strict):
    op: Literal['actor_outcome']
    actor: v1.Id
    states: Annotated[list[Literal['alive', 'dead', 'unconscious', 'departed']], Field(min_length=1)]


class ActorVisible(v1.Strict):
    op: Literal['actor_visible']
    actor: v1.Id
    value: bool


class VisualWitness(v1.Strict):
    op: Literal['visual_witness']
    value: bool


class RetainedWeb(v1.Strict):
    op: Literal['retained_web']
    encounter: v1.Id
    value: bool


class TargetWebDestroyed(v1.Strict):
    """Result-message selector, never a scene, route or action prerequisite."""
    op: Literal['target_web_destroyed']
    encounter: v1.Id


class All(v1.All):
    conditions: Annotated[list[Condition], Field(min_length=1)]


class AnyOf(v1.AnyOf):
    conditions: Annotated[list[Condition], Field(min_length=1)]


Condition = Annotated[v1.Always | v1.Flag | v1.QuestStatus | v1.Facts | v1.SourceState
    | v2.EncounterStatus | v1.Light | v1.Attempted | v1.CacheStatus | v2.CampaignFact
    | v2.PartyLevelBelow | v2.TrapArmed | v2.TrapFound | v2.ContainerOpen
    | v2.ContainerTaken | v6.ConfirmedPartyLevel | v6.SpanPhase | ActionCompleted
    | ActorOutcome | ActorVisible | VisualWitness | RetainedWeb | TargetWebDestroyed
    | All | AnyOf, Field(discriminator='op')]
All.model_rebuild()
AnyOf.model_rebuild()


class RevealLocation(v1.Strict):
    """Owned known-location write; does not visit, travel, admit or reveal actors."""
    op: Literal['reveal_location']
    location: v1.Id


Effect = Annotated[v1.SetFlag | v1.Learn | v1.Transition | v1.Reward | v1.RevealSource
    | v1.TakeSource | v1.ConsumeSource | v1.InspectCache | v1.StartEncounter
    | v1.ResolveEncounter | v2.SetCampaignFact | v2.SearchTrap | v2.DisarmTrap
    | v2.PickLock | v2.ForceContainer | v2.TakeContainer | v2.UseService
    | RevealLocation, Field(discriminator='op')]


class Message(v6.Message):
    when: Condition | v3.TrapStatus


class Result(v6.Result):
    effects: list[Effect] = Field(default_factory=list)
    messages: list[Message] = Field(default_factory=list)


class Fixed(v6.Fixed):
    result: Result


class SkillCheck(v6.SkillCheck):
    success: Result
    failure: Result


class EncounterCheck(v7.EncounterCheck):
    success: Result
    failure: Result


class HeroOperation(v6.HeroOperation):
    success: Result
    failure: Result


class DisplayVariant(v6.DisplayVariant):
    when: Condition


class Display(v6.Display):
    variants: list[DisplayVariant] = Field(default_factory=list)


class Rest(v6.Rest):
    requires: Condition | None = None


class Location(v6.Location):
    description: Display
    rest: Rest | None = None


class Route(v6.Route):
    requires: Condition


class Cache(v1.Cache):
    container: v1.Id | None = None


class Encounter(v7.Encounter):
    resolution_reward_variants: dict[Literal['peaceful', 'combat', 'departed'], v1.Id] = Field(default_factory=dict)


class Action(v7.Action):
    requires: Condition
    resolution: Annotated[Fixed | SkillCheck | HeroOperation | EncounterCheck, Field(discriminator='kind')]


class Scene(v6.Scene):
    requires: Condition
    on_talk: list[v1.Transition | RevealLocation] = Field(default_factory=list)


class Item(v1.Item):
    document: v1.Id | None = None


class DocumentStudy(v1.Strict):
    fact: v1.Id
    duration_rounds: Annotated[int, Field(strict=True, ge=10, le=10)]
    policy: Literal['quiet_selected_carrier_full_owned_light']
    messages: list[Message] = Field(default_factory=list)


class Document(v6.Document):
    available_when: Condition
    source: v1.Id | None = None
    study: DocumentStudy | None = None


class ItemSource(v6.ItemSource):
    visible_when: Condition


class ImportedDescription(v6.ImportedDescription):
    variants: Annotated[list[DisplayVariant], Field(min_length=1)]


class Candidate(v7.Candidate):
    schema_version: Literal[8]
    profile: Literal['authored-district-v8']
    object_placements: list[MeasuredObjectDeclaration] = Field(default_factory=list)
    measured_scenes: list[MeasuredSceneDeclaration] = Field(default_factory=list)
    locations: Annotated[list[Location], Field(min_length=1)]
    routes: list[Route]
    caches: list[Cache] = Field(default_factory=list)
    encounters: list[Encounter] = Field(default_factory=list)
    actions: Annotated[list[Action], Field(min_length=1)]
    scenes: list[Scene] = Field(default_factory=list)
    documents: list[Document] = Field(default_factory=list)
    items: list[Item] = Field(default_factory=list)
    item_sources: list[ItemSource] = Field(default_factory=list)
    imported_descriptions: list[ImportedDescription] = Field(default_factory=list)
    object_placements: list[MeasuredObjectDeclaration] = Field(default_factory=list)
    measured_scenes: list[MeasuredSceneDeclaration] = Field(default_factory=list)


def load_candidate_v8_static(path, *, text_root=None) -> Candidate:
    from pathlib import Path
    from adventure.candidate_v8_validation import validate_candidate_v8
    from adventure.loader import read_yaml_fast
    from adventure.text_assets import TEXT_ROOT
    from adventure.text_supplements import load_supplemented

    ir = Candidate.model_validate(read_yaml_fast(Path(path)))
    catalog = load_supplemented(ir.text_catalog, ir.text_supplements,
        TEXT_ROOT if text_root is None else text_root)
    validate_candidate_v8(ir, catalog)
    return ir
