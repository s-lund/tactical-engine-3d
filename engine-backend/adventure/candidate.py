"""Strict authoring IR v1. Validation is NOT a claim of runtime support.

BM05a: finite declarative operations for authored districts. No eval, free-form
effects, new combat rules or fallback to the legacy fixture model. See
docs/adventure-candidates.md and NOTICE for SRD-derived references.
"""
from __future__ import annotations

from typing import Annotated, Literal, get_args, get_origin

from pydantic import BaseModel, ConfigDict, Field, model_validator

Id = Annotated[str, Field(pattern=r"^[a-z][a-z0-9_.-]*$")]
Text = Annotated[str, Field(min_length=1, pattern=r"\S")]
Nat = Annotated[int, Field(ge=0)]
Positive = Annotated[int, Field(gt=0)]
Digest = Annotated[str, Field(pattern=r"^[a-f0-9]{64}$")]


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, allow_inf_nan=False)

    @model_validator(mode="before")
    @classmethod
    def literal_types(cls, value):
        # Python's True == 1 must not admit a boolean schema version/quantity.
        if isinstance(value, dict):
            for key, field in cls.model_fields.items():
                if key in value and get_origin(field.annotation) is Literal:
                    if not any(type(value[key]) is type(v) for v in get_args(field.annotation)):
                        raise ValueError(f"{key}: incorrect literal scalar type")
        return value


class TextRef(Strict):
    text_id: Id


class Evidence(Strict):
    source: Id
    anchor: Text
    derivation: Literal["extracted", "authored", "adapted"]


class Entity(Strict):
    id: Id
    evidence: Annotated[list[Evidence], Field(min_length=1)]


class InputSource(Strict):
    id: Id
    path: Text
    sha256_lf: Digest


class Always(Strict):
    op: Literal["always"]


class Flag(Strict):
    op: Literal["flag"]
    flag: Id
    value: bool


class QuestStatus(Strict):
    op: Literal["quest_status"]
    quest: Id
    states: Annotated[list[Id], Field(min_length=1)]


class Facts(Strict):
    op: Literal["facts"]
    facts: Annotated[list[Id], Field(min_length=1)]
    minimum: Nat
    maximum: Nat

    @model_validator(mode="after")
    def bounds(self):
        if len(set(self.facts)) != len(self.facts) or not self.minimum <= self.maximum <= len(self.facts):
            raise ValueError("fact IDs must be unique and 0 <= minimum <= maximum <= count")
        return self


class SourceState(Strict):
    op: Literal["source_state"]
    source: Id
    state: Literal["hidden", "available", "carried", "consumed"]


class EncounterStatus(Strict):
    op: Literal["encounter_status"]
    encounter: Id
    state: Literal["unresolved", "peaceful", "combat"]


class Light(Strict):
    op: Literal["carried_light"]
    minimum_rounds: Nat
    active: bool = True


class Attempted(Strict):
    op: Literal["attempted"]
    attempt: Id
    value: bool


class CacheStatus(Strict):
    op: Literal["cache_revealed"]
    cache: Id
    value: bool


class All(Strict):
    op: Literal["all"]
    conditions: Annotated[list[Condition], Field(min_length=1)]


class AnyOf(Strict):
    op: Literal["any"]
    conditions: Annotated[list[Condition], Field(min_length=1)]


Condition = Annotated[Always | Flag | QuestStatus | Facts | SourceState |
                      EncounterStatus | Light | Attempted | CacheStatus | All | AnyOf,
                      Field(discriminator="op")]
All.model_rebuild()
AnyOf.model_rebuild()


class SetFlag(Strict):
    op: Literal["set_flag"]
    flag: Id
    value: bool


class Learn(Strict):
    op: Literal["learn"]
    fact: Id


class Transition(Strict):
    op: Literal["transition_quest"]
    quest: Id
    from_states: Annotated[list[Id], Field(min_length=1)]
    to_state: Id


class Reward(Strict):
    op: Literal["claim_reward"]
    event: Id
    variant: Id


class RevealSource(Strict):
    op: Literal["reveal_source"]
    source: Id


class TakeSource(Strict):
    op: Literal["take_source"]
    source: Id


class ConsumeSource(Strict):
    op: Literal["consume_source"]
    source: Id


class InspectCache(Strict):
    op: Literal["inspect_cache"]
    cache: Id


class StartEncounter(Strict):
    op: Literal["start_encounter"]
    encounter: Id


class ResolveEncounter(Strict):
    op: Literal["resolve_encounter"]
    encounter: Id
    method: Literal["peaceful", "combat"]


Effect = Annotated[SetFlag | Learn | Transition | Reward | RevealSource | TakeSource |
                   ConsumeSource | InspectCache | StartEncounter | ResolveEncounter,
                   Field(discriminator="op")]


class Message(Strict):
    when: Condition
    text: TextRef


class Result(Strict):
    effects: list[Effect] = Field(default_factory=list)
    messages: list[Message] = Field(default_factory=list)


class Fixed(Strict):
    kind: Literal["fixed"]
    result: Result


class SkillCheck(Strict):
    kind: Literal["skill_check"]
    attempt: Id
    ability: Literal["strength", "dexterity", "constitution", "intelligence", "wisdom", "charisma"]
    skill: Id
    dc: Annotated[int, Field(ge=1, le=30)]
    policy: Literal["selected_living_hero_once_per_party"]
    success: Result
    failure: Result


Resolution = Annotated[Fixed | SkillCheck, Field(discriminator="kind")]


class DisplayVariant(Strict):
    when: Condition
    text: TextRef


class Display(Strict):
    """First matching variant, otherwise fallback; effects never live here."""
    variants: list[DisplayVariant] = Field(default_factory=list)
    fallback: TextRef


class Site(Entity):
    name: TextRef
    source_key: Text
    map_asset: Id


class Rest(Strict):
    profile: Literal["existing_srd52_hub_rest"]
    short_rest: bool
    long_rest_gp: Nat


class Location(Entity):
    site: Id
    name: TextRef
    description: Display
    lighting: Literal["bright", "dim", "dark"]
    initially_known: bool = False
    map_layer: Literal["exterior", "interior"]
    map_reveal: Literal["on_visit"] = "on_visit"
    rest: Rest | None = None
    kindling_fire: bool = False


class Route(Entity):
    start: Id
    end: Id
    outbound_label: TextRef
    return_label: TextRef
    bidirectional: Literal[True] = True
    kind: Literal["local", "charter"]
    duration_rounds: Positive
    requires: Condition


class Actor(Entity):
    name: TextRef
    location: Id


class Quest(Entity):
    title: TextRef
    objective: TextRef
    giver: Id
    states: Annotated[list[Id], Field(min_length=2)]
    initial: Id
    terminal: Annotated[list[Id], Field(min_length=1)]
    required_success: Annotated[list[Id], Field(min_length=1)]


class Fact(Entity):
    text: TextRef


class FlagDefinition(Entity):
    initial: bool = False


class Item(Entity):
    name: TextRef
    weight_lb: Annotated[float, Field(ge=0)]
    kind: Literal["quest_bundle"]
    sale_value_gp: Literal[0] = 0


class ItemSource(Entity):
    location: Id
    item: Id
    initially_revealed: bool = False
    quantity: Literal[1] = 1
    transferable: Literal[True] = True
    leave_policy: Literal["return_to_source"] = "return_to_source"


class Cache(Entity):
    location: Id
    perception_dc: Annotated[int, Field(ge=1, le=30)]
    policy: Literal["first_lit_inspection_each_living_member_no_retry"]
    gear_pool: Annotated[list[Id], Field(min_length=1)]
    selection: Literal["one_missing_usable_or_none_frozen_on_discovery"]
    reward_note: Text


class RewardVariant(Strict):
    id: Id
    quest_status: Id | None = None
    gp: Nat
    party_xp: Nat


class RewardEvent(Entity):
    quest: Id | None = None
    consumes_source: Id | None = None
    variants: Annotated[list[RewardVariant], Field(min_length=1)]
    policy: Literal["once_per_campaign_instance"] = "once_per_campaign_instance"


class ExactCreature(Strict):
    kind: Literal["srd"]
    srd_ref: Text


class VariantCreature(Strict):
    kind: Literal["variant"]
    variant: Literal["bandit_shortsword_v1"]


CreatureRef = Annotated[ExactCreature | VariantCreature, Field(discriminator="kind")]


class Combatant(Strict):
    actor: Id
    creature: CreatureRef
    x: Nat
    y: Nat
    facing: Literal["N", "NE", "E", "SE", "S", "SW", "W", "NW"]
    recoverable_gear: list[Id]


class Encounter(Entity):
    location: Id
    width: Annotated[int, Field(ge=3, le=100)]
    height: Annotated[int, Field(ge=3, le=100)]
    deployment: Literal["attacking"]
    approach: Literal["N", "S", "E", "W"]
    combatants: Annotated[list[Combatant], Field(min_length=1)]
    trigger: Literal["explicit_confirmed_action"]
    salvage: Literal["dead_actors_declared_gear_only"]
    reward_event: Id
    reward_variant: Id
    recovery: Literal["explicit_precombat_campaign_and_party_checkpoint"]


class Action(Entity):
    location: Id
    speaker: Id | None = None
    label: TextRef
    requires: Condition
    duration_rounds: Nat
    once: bool = False
    confirmation: TextRef | None = None
    trigger: Literal["player", "combat_resolved"] = "player"
    encounter: Id | None = None
    resolution: Resolution


class Scene(Entity):
    location: Id
    speaker: Id | None = None
    requires: Condition
    paragraphs: Annotated[list[TextRef], Field(min_length=1)]
    actions: list[Id]


class Obstacle(Entity):
    location: Id
    cleared_flag: Id
    actions: Annotated[list[Id], Field(min_length=1)]


class Document(Entity):
    location: Id
    text: TextRef


class AssetRequest(Entity):
    role: Literal["region_map", "town_map", "site_map", "portrait", "background"]
    status: Literal["pending_visual_review"]
    subjects: Annotated[list[Id], Field(min_length=1)]
    visibility: Literal["exterior", "revealed_interior", "dialogue"]


class Candidate(Strict):
    format: Literal["adventure-candidate"]
    schema_version: Literal[1]
    profile: Literal["authored-district-v1"]
    id: Id
    campaign: Id
    package_version: Positive
    title: TextRef
    text_catalog: Annotated[str, Field(pattern=r"^[a-z][a-z0-9_-]*$")]
    rules_pdf: Literal["rules/SRD_CC_v5.2.pdf"]
    sources: Annotated[list[InputSource], Field(min_length=1)]
    entry: Id
    party_size: Annotated[int, Field(ge=1, le=4)]
    entry_level: Annotated[int, Field(ge=1, le=4)]
    reward_review: Text
    sites: Annotated[list[Site], Field(min_length=1)]
    locations: Annotated[list[Location], Field(min_length=1)]
    routes: list[Route]
    actors: list[Actor]
    quests: Annotated[list[Quest], Field(min_length=1)]
    flags: list[FlagDefinition] = Field(default_factory=list)
    facts: list[Fact] = Field(default_factory=list)
    items: list[Item] = Field(default_factory=list)
    item_sources: list[ItemSource] = Field(default_factory=list)
    caches: list[Cache] = Field(default_factory=list)
    rewards: list[RewardEvent] = Field(default_factory=list)
    encounters: list[Encounter] = Field(default_factory=list)
    actions: Annotated[list[Action], Field(min_length=1)]
    scenes: list[Scene] = Field(default_factory=list)
    obstacles: list[Obstacle] = Field(default_factory=list)
    documents: list[Document] = Field(default_factory=list)
    assets: list[AssetRequest] = Field(default_factory=list)
