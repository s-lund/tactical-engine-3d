"""Strict executable Pydantic IR for standalone adventures (W1).

Mill (001), Hollowbeck (002), and future standalone adventures share this
contract. Every model forbids unknown keys (`extra="forbid"`); descriptive
annotations belong in explicit `metadata` fields, and executable conditions,
effects, costs, and manifests use discriminated typed models from
`adventure.ir_contract`.
"""

from __future__ import annotations

from typing import Literal

from pydantic import ConfigDict, Field, field_validator, model_validator

from adventure.ir_contract import (
    KNOWN_VICTORY_TOKENS,
    AbilityName,
    AssetManifest,
    AssetStyle,
    ClockTrigger,
    ConditionMechanic,
    ContainerMethod,
    CreatureAbilityEffect,
    DifficultyBand,
    IdStr,
    IRCondition,
    IREffect,
    NarrativeMetadata,
    NoisePenaltySpec,
    NonEmptyStr,
    NpcReactionRule,
    ObstacleCost,
    ObstacleMethod,
    ResolutionMethod,
    ServiceEffect,
    StrictIRModel,
    WaterDepth,
    parse_condition,
    parse_creature_ability_effect,
    parse_effect,
    parse_effect_list,
    parse_obstacle_cost,
)
from srd.authored_interactions import TacticalInteraction


class StartingItemSpec(StrictIRModel):
    id: IdStr
    name: NonEmptyStr
    type: str = "item"
    qty: int = Field(default=1, ge=1)


class AdventureMeta(StrictIRModel):
    id: IdStr
    title: str
    ir_version: int = Field(default=1, ge=1)
    summary: str = ""
    currency_label: Literal["Gold", "Silver", "Copper"] | None = None
    starting_currency: int | None = Field(default=None, ge=0)
    starting_items: list[StartingItemSpec] = Field(default_factory=list)
    style: AssetStyle | None = None
    tone: list[str] = Field(default_factory=list)
    level_band: list[int] = Field(default_factory=lambda: [1, 1])
    entry_location: IdStr
    wandering_encounters: bool = False
    ruleset: str | None = None
    party_size: int | None = Field(default=None, ge=1, le=6)
    level_start: int | None = Field(default=None, ge=1, le=20)
    level_end: int | None = Field(default=None, ge=1, le=20)
    entry_site: IdStr | None = None
    structure: str | None = None
    reward_review: str = ""
    metadata: NarrativeMetadata = Field(default_factory=dict)


class Objective(StrictIRModel):
    id: IdStr
    summary: str
    satisfied_by: list[IdStr] = Field(default_factory=list)
    satisfaction_mode: Literal["all", "any"] = "all"
    optional: bool = False
    type: str | None = None
    tracked_entities: list[IdStr] = Field(default_factory=list)
    partial_credit: bool = False


class QuestCompletion(StrictIRModel):
    all_of: list[IdStr]
    condition: IRCondition | None = None
    on_complete: list[IREffect] = Field(default_factory=list)

    @field_validator("condition", mode="before")
    @classmethod
    def _parse_condition(cls, value: object) -> object:
        return parse_condition(value, allow_bare_ref=True)

    @field_validator("on_complete", mode="before")
    @classmethod
    def _parse_on_complete(cls, value: object) -> object:
        return parse_effect_list(value)


class QuestFailure(StrictIRModel):
    all_of: list[IdStr] = Field(default_factory=list)
    any_of: list[IdStr] = Field(default_factory=list)
    condition: IRCondition | None = None

    @field_validator("condition", mode="before")
    @classmethod
    def _parse_condition(cls, value: object) -> object:
        return parse_condition(value, allow_bare_ref=True)


class QuestSettlement(StrictIRModel):
    location: IdStr
    actor: IdStr | None = None
    label: str = ""
    requires_any_flags: list[IdStr] = Field(default_factory=list)
    base_currency: int = Field(default=0, ge=0)
    per_rescued_currency: int = Field(default=0, ge=0)
    xp_event: str | None = None
    xp_amount: int = Field(default=0, ge=0)
    sets_flag: IdStr | None = None
    note: str = ""


class Quest(StrictIRModel):
    id: IdStr
    hook: str
    title: str = ""
    giver: IdStr | None = None
    objectives: list[Objective]
    completion: QuestCompletion
    failure: QuestFailure
    acquisition: str | None = None
    acquisition_node: IdStr | None = None
    refusable: bool = False
    auto_complete: bool | None = None
    settlement: QuestSettlement | None = None
    metadata: NarrativeMetadata = Field(default_factory=dict)


class Exit(StrictIRModel):
    to: IdStr
    via: str = "walk"
    blocked_by: IdStr | None = None


class MapReveal(StrictIRModel):
    """An explicit source reveals existence or a layout, never a visit/clearance."""

    location: IdStr
    detail: Literal["known", "mapped"] = "known"
    label: str | None = None


class ArtVariant(StrictIRModel):
    art_key: NonEmptyStr
    requires: IRCondition

    @field_validator("requires", mode="before")
    @classmethod
    def _parse_requires(cls, value: object) -> object:
        return parse_condition(value, allow_bare_ref=True)


class Location(StrictIRModel):
    lighting: str | None = None
    kindling_fire: bool = False
    id: IdStr
    name: str = ""
    water_depth: WaterDepth = "none"
    description_seed: str = ""
    exits: list[Exit] = Field(default_factory=list)
    contains: list[IdStr] = Field(default_factory=list)
    water_depth_when: dict[IdStr, WaterDepth] = Field(default_factory=dict)
    site: IdStr | None = None
    locked: bool = False
    unlocked_by: IdStr | None = None
    optional: bool = False
    arena_playable: bool = False
    is_quest_hub: bool = False
    rest_allowed: bool = False
    rest_cost_gp: int = Field(default=0, ge=0)
    rest_hours: int = Field(default=8, ge=1)
    reuse_key: str | None = None
    env_kind: str | None = None
    art_key: str | None = None
    art_variants: list[ArtVariant] = Field(default_factory=list)
    # Authored sightlines: e.g. a tower top or a visible but unreachable cliff floor.
    map_reveals: list[MapReveal] = Field(default_factory=list)
    metadata: NarrativeMetadata = Field(default_factory=dict)

    @model_validator(mode="after")
    def _default_name(self) -> Location:
        if not self.name:
            stem = self.id.rsplit(".", 1)[-1].replace("_", " ")
            self.name = stem.title()
        return self


class Knowledge(StrictIRModel):
    id: IdStr
    text: str
    grants_flag: IdStr | None = None
    map_reveals: list[MapReveal] = Field(default_factory=list)


class DialogueOption(StrictIRModel):
    id: IdStr
    requires: IRCondition | None = None
    leads_to: IdStr | None = None
    consumes: IdStr | None = None
    sets_flag: IdStr | None = None
    label: str | None = None
    accepts_quest: IdStr | None = None
    starts_clock: IdStr | None = None
    grants_knowledge: list[IdStr] | IdStr | None = None
    requires_knowledge: IdStr | None = None
    ends_encounter: bool = False
    outcome: IdStr | None = None
    effects: list[IREffect] = Field(default_factory=list)
    note: str | None = None

    @field_validator("requires", mode="before")
    @classmethod
    def _parse_requires(cls, value: object) -> object:
        return parse_condition(value)

    @field_validator("effects", mode="before")
    @classmethod
    def _parse_effects(cls, value: object) -> object:
        return parse_effect_list(value)


class DialogueNode(StrictIRModel):
    id: IdStr
    speaker: str = ""
    intent: str = ""
    line: str = ""
    options: list[DialogueOption] = Field(default_factory=list)
    grants_knowledge: list[IdStr] = Field(default_factory=list)
    reopenable_via: list[IdStr] = Field(default_factory=list)


class Dialogue(StrictIRModel):
    root: IdStr
    nodes: list[DialogueNode]


class Actor(StrictIRModel):
    id: IdStr
    name: str
    role: str = ""
    hostile: bool = False
    combatant: bool = False
    disposition: str | None = None
    condition: list[str] = Field(default_factory=list)
    persists_after_first_meeting: bool = False
    knowledge: list[Knowledge] = Field(default_factory=list)
    dialogue: Dialogue | None = None
    searchable: bool = False
    yields: list[IdStr] = Field(default_factory=list)
    search_note: str | None = None
    location: IdStr | None = None
    escortable: bool = False
    freed_flag: IdStr | None = None
    returned_flag: IdStr | None = None
    rescue_xp: int = Field(default=0, ge=0)
    return_xp: int = Field(default=0, ge=0)
    portrait_kind: str | None = None
    bystander_kind: str | None = None
    presence_text: str | None = None
    refused_text: str | None = None
    srd_ref: str | None = None
    negotiable: bool = False
    metadata: NarrativeMetadata = Field(default_factory=dict)


class CombatantSpec(StrictIRModel):
    recoverable_gear: list[str] | None = None
    stat_ref: str = ""
    srd_ref: str = ""
    count: int = Field(default=1, ge=1)
    placement: list[str] = Field(default_factory=list)
    ref: IdStr | None = None
    x: int | None = Field(default=None, ge=0)
    y: int | None = Field(default=None, ge=0)
    facing: Literal["N", "NE", "E", "SE", "S", "SW", "W", "NW"] | None = None
    kind: str | None = None
    name: str | None = None
    hover_z: int = Field(default=0, ge=0)

    @field_validator("placement", mode="before")
    @classmethod
    def _placement_list(cls, value: object) -> object:
        if isinstance(value, str):
            return [value]
        return value

    @model_validator(mode="after")
    def _need_ref(self) -> CombatantSpec:
        if not self.stat_ref and not self.srd_ref:
            raise ValueError("combatant needs stat_ref or srd_ref")
        return self


class CreatureAbility(StrictIRModel):
    id: IdStr
    uses: int = Field(default=1, ge=1)
    trigger: str = "manual"
    requires_target_in: str | None = None
    effect: list[CreatureAbilityEffect] = Field(default_factory=list)
    escape: str | None = None

    @field_validator("effect", mode="before")
    @classmethod
    def _parse_ability_effects(cls, value: object) -> object:
        if value is None:
            return []
        if not isinstance(value, list):
            raise ValueError("CreatureAbility.effect must be a list of typed operations")
        return [parse_creature_ability_effect(item) for item in value]


class CreatureStats(StrictIRModel):
    armour: int = Field(ge=1)
    hitpoints: int = Field(ge=1)
    attack_bonus: int
    damage: NonEmptyStr
    speed: str | None = None
    morale: str | None = None
    ranged: bool = False
    abilities: list[CreatureAbility] = Field(default_factory=list)


class CoverFeature(StrictIRModel):
    at: str
    type: Literal["half", "three_quarters", "total"]
    source: str


class ElevationFeature(StrictIRModel):
    id: str
    height: int | None = None


class EncounterTerrain(StrictIRModel):
    water_depth: WaterDepth | None = None
    swimming_tiles: list[tuple[int, int]] = Field(default_factory=list)
    water_depth_when: dict[IdStr, WaterDepth] = Field(default_factory=dict)
    cover: list[CoverFeature] | Literal["none"] | None = None
    elevation: list[ElevationFeature] = Field(default_factory=list)
    difficult_terrain: list[str] = Field(default_factory=list)
    noise_penalty: bool = False
    noise_penalty_spec: NoisePenaltySpec | None = None
    approx_grid: str | None = None
    lighting: str | None = None
    surface: str | None = None
    hazards: list[str] = Field(default_factory=list)
    bystanders: list[IdStr] = Field(default_factory=list)
    bystanders_chained: bool = False
    lighting_destructible: bool = False
    vertical: bool = False
    cover_tiles: list[tuple[int, int]] = Field(default_factory=list)
    elevation_tiles: list[tuple[int, int]] = Field(default_factory=list)
    water_tiles: list[tuple[int, int]] = Field(default_factory=list)
    void_tiles: list[tuple[int, int]] = Field(default_factory=list)
    difficult_tiles: list[tuple[int, int]] = Field(default_factory=list)

    @field_validator("cover", mode="before")
    @classmethod
    def _cover(cls, value: object) -> object:
        if value == "none":
            return "none"
        if isinstance(value, list) and value and isinstance(value[0], str):
            return [
                {"at": item, "type": "half", "source": item}
                for item in value
                if isinstance(item, str)
            ]
        return value

    @field_validator("elevation", mode="before")
    @classmethod
    def _elevation(cls, value: object) -> object:
        if value in (None, "none"):
            return []
        if isinstance(value, list) and value and isinstance(value[0], str):
            return [{"id": item} for item in value]
        return value


class EncounterSurrender(StrictIRModel):
    trigger: NonEmptyStr
    grants_knowledge: list[IdStr] = Field(default_factory=list)


def _validate_victory_clause(token: str) -> str:
    if token in KNOWN_VICTORY_TOKENS or token.startswith("flag."):
        return token
    raise ValueError(
        f"Unknown victory condition token {token!r}; expected one of "
        f"{sorted(KNOWN_VICTORY_TOKENS)} or a 'flag.<id>' reference"
    )


class VictoryCondition(StrictIRModel):
    any_of: list[str] = Field(default_factory=list)
    all_of: list[str] = Field(default_factory=list)

    @field_validator("any_of", "all_of")
    @classmethod
    def _valid_clauses(cls, value: list[str]) -> list[str]:
        return [_validate_victory_clause(item) for item in value]


class EncounterResolution(StrictIRModel):
    id: IdStr
    method: ResolutionMethod
    sets_flag: IdStr | None = None
    requires_item: IdStr | None = None
    action: str | None = None
    label: str | None = None
    success_text: str | None = None
    note: str | None = None
    outcome: IdStr | None = None
    node: IdStr | None = None
    cost_currency: int | None = Field(default=None, ge=0)
    xp_amount: int | None = Field(default=None, ge=0)
    effects: list[IREffect] = Field(default_factory=list)

    @field_validator("effects", mode="before")
    @classmethod
    def _parse_effects(cls, value: object) -> object:
        return parse_effect_list(value)


class Encounter(StrictIRModel):
    interactions: list[TacticalInteraction] = Field(default_factory=list)
    id: IdStr
    location: IdStr
    # Explicit authored consequence within the spell's 300-ft hearing range.
    thunderwave_noise_flags: list[IdStr] = Field(default_factory=list)
    surprised_unit_ids: list[str] = Field(default_factory=list)
    shape: str = ""
    combatants: list[CombatantSpec] = Field(default_factory=list)
    stats: dict[str, CreatureStats] = Field(default_factory=dict)
    terrain: EncounterTerrain = Field(default_factory=EncounterTerrain)
    behaviour: str = ""
    ai_policy: Literal["chase", "hold_and_shoot", "stay_in_water", "tactical"] | None = None
    leash: str | None = None
    approach: Literal["N", "S", "E", "W"] | None = None
    flank_flag: IdStr | None = None
    flank_approach: Literal["N", "S", "E", "W"] | None = None
    start_text: str | None = None
    victory_condition: VictoryCondition = Field(
        default_factory=lambda: VictoryCondition(all_of=["all_hostiles_down"])
    )
    on_victory: list[IREffect] = Field(default_factory=list)
    surrender: EncounterSurrender | None = None
    resolutions: list[EncounterResolution] = Field(default_factory=list)
    loot: list[IdStr] = Field(default_factory=list)
    optional: bool = False
    xp_base: int | None = Field(default=None, ge=0)
    trigger: str | None = None
    metadata: NarrativeMetadata = Field(default_factory=dict)

    @field_validator("victory_condition", mode="before")
    @classmethod
    def _victory(cls, value: object) -> object:
        if isinstance(value, str):
            return {"all_of": [value]}
        return value

    @field_validator("on_victory", mode="before")
    @classmethod
    def _on_victory(cls, value: object) -> object:
        return parse_effect_list(value)


class ObstacleSolution(StrictIRModel):
    check: AbilityName | None = None
    skill: str | None = None
    dc: int | None = Field(default=None, ge=1, le=30)
    id: IdStr
    label: str | None = None
    method: ObstacleMethod
    requires: IRCondition | None = None
    requires_flag: IdStr | None = None
    requires_item: IdStr | None = None
    alternative: str | None = None
    outcome: NonEmptyStr
    cost: ObstacleCost | None = None
    difficulty: DifficultyBand | None = None
    failure_effect: IREffect | None = None
    failure_text: str | None = None

    @field_validator("requires", mode="before")
    @classmethod
    def _parse_requires(cls, value: object) -> object:
        return parse_condition(value, allow_bare_ref=True)

    @field_validator("cost", mode="before")
    @classmethod
    def _parse_cost(cls, value: object) -> object:
        return parse_obstacle_cost(value)

    @field_validator("failure_effect", mode="before")
    @classmethod
    def _parse_failure_effect(cls, value: object) -> object:
        return parse_effect(value)


class Obstacle(StrictIRModel):
    id: IdStr
    location: IdStr
    blocks_exit: str = ""
    label: str | None = None
    open_text: str | None = None
    closed_text: str | None = None
    examine_skill: str | None = None
    examine_dc: int | None = Field(default=None, ge=1, le=30)
    examine_label: str | None = None
    examine_sets_flag: IdStr | None = None
    examine_success_text: str | None = None
    examine_failure_text: str | None = None
    solutions: list[ObstacleSolution] = Field(default_factory=list)
    on_open: list[IREffect] = Field(default_factory=list)
    metadata: NarrativeMetadata = Field(default_factory=dict)

    @field_validator("on_open", mode="before")
    @classmethod
    def _parse_on_open(cls, value: object) -> object:
        return parse_effect_list(value)


class ContainerSolution(StrictIRModel):
    method: ContainerMethod
    requires_item: IdStr | None = None
    difficulty: DifficultyBand | None = None


class TrapIR(StrictIRModel):
    id: IdStr
    kind: Literal[
        "poisoned_needle",
        "falling_net",
        "hidden_pit",
        "spiked_pit",
        "collapsing_roof",
        "fire_casting_statue",
        "poisoned_darts",
    ]
    location: IdStr
    label: str = ""
    trigger: Literal["route", "container", "enter", "pressure_plate"] = "route"
    route_to: IdStr | None = None
    container_id: IdStr | None = None
    tier: Literal["1-4", "5-10", "11-16", "17-20"] = "1-4"
    max_triggers: int | None = Field(default=None, ge=1)
    detect_dc: int | None = Field(default=None, ge=1, le=30)
    disarm_dc: int | None = Field(default=None, ge=1, le=30)


class Container(StrictIRModel):
    id: IdStr
    location: IdStr
    label: str | None = None
    search_label: str | None = None
    open_text: str | None = None
    locked: bool = False
    hidden_under: str | None = None
    solutions: list[ContainerSolution] = Field(default_factory=list)
    contents: list[IdStr] = Field(default_factory=list)
    perception_dc: int | None = Field(default=None, ge=1, le=30)
    retry_flag: IdStr | None = None
    lock_dc: int = Field(default=15, ge=1, le=30)
    object_ac: int = Field(default=15, ge=1)
    object_hp: int = Field(default=10, ge=1)
    noise_flag: IdStr = "flag.alarm_raised"
    noise_encounters: list[IdStr] = Field(default_factory=list)
    noise_warning: str = "Noise raises the alarm; nearby enemies may be alerted."
    trap_damage: int = Field(default=0, ge=0)
    trap_dc: int = Field(default=15, ge=1, le=30)
    trap_warning: str = ""
    trap_spec: TrapIR | None = None
    gear_pool: list[str] = Field(default_factory=list)
    reward_note: str = ""
    metadata: NarrativeMetadata = Field(default_factory=dict)


class Item(StrictIRModel):
    id: IdStr
    map_reveals: list[MapReveal] = Field(default_factory=list)
    name: str = ""
    type: str = "item"
    used_by: list[IdStr] = Field(default_factory=list)
    found_on: IdStr | None = None
    value: int | None = Field(default=None, ge=0)
    value_gp: int | None = Field(default=None, ge=0)
    enables: list[IdStr] = Field(default_factory=list)
    lore_hook: str | None = None
    srd_ref: str | None = None
    count: int = Field(default=1, ge=1)
    weight_lb: float | None = Field(default=None, ge=0)
    mechanical_effect: str | None = None
    document_page: str | None = None
    document_text: str | None = None
    grants_knowledge: list[IdStr] = Field(default_factory=list)
    icon_only: bool | None = None
    metadata: NarrativeMetadata = Field(default_factory=dict)

    @model_validator(mode="after")
    def _default_name(self) -> Item:
        if not self.name:
            self.name = self.id.rsplit(".", 1)[-1].replace("_", " ").title()
        if self.value is None and self.value_gp is not None:
            self.value = self.value_gp
        return self


class Interactable(StrictIRModel):
    id: IdStr
    location: IdStr
    label: str | None = None
    use_text: str | None = None
    once: bool = False
    requires: IRCondition | None = None
    requires_item: IdStr | None = None
    requires_flag_any: list[IdStr] = Field(default_factory=list)
    on_use: list[IREffect] = Field(default_factory=list)
    socket_fits: IdStr | None = None
    note: str | None = None
    metadata: NarrativeMetadata = Field(default_factory=dict)

    @field_validator("requires", mode="before")
    @classmethod
    def _parse_requires(cls, value: object) -> object:
        return parse_condition(value, allow_bare_ref=True)

    @field_validator("on_use", mode="before")
    @classmethod
    def _on_use(cls, value: object) -> object:
        return parse_effect_list(value, allow_not_implemented=True)


class Site(StrictIRModel):
    id: IdStr
    name: str
    kind: str = "site"
    is_hub: bool = False
    revisitable: bool = True
    locked: bool = False
    unlocked_by: IdStr | None = None
    locations: list[IdStr] = Field(default_factory=list)
    services: list[IdStr] = Field(default_factory=list)
    map_scale: str | None = None
    metadata: NarrativeMetadata = Field(default_factory=dict)


class TravelEdge(StrictIRModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False, populate_by_name=True)

    from_: IdStr = Field(alias="from")
    to: IdStr
    cost_halfdays: int = Field(default=0, ge=0)
    description: str = ""
    hazard: str = "none"
    requires_gate: IdStr | None = None


class TravelGraph(StrictIRModel):
    map: str | None = None
    edges: list[TravelEdge] = Field(default_factory=list)
    note: str | None = None


class ClockThreshold(StrictIRModel):
    at: int = Field(ge=0)
    day: int | None = Field(default=None, ge=1)
    effect: IREffect | None = None
    narrative: str | None = None
    terminal: bool = False
    outcome: IdStr | None = None

    @field_validator("effect", mode="before")
    @classmethod
    def _parse_effect(cls, value: object) -> object:
        return parse_effect(value, allow_clock_string=True)


class AdventureClock(StrictIRModel):
    id: IdStr
    unit: Literal["halfday", "hour", "day"] = "halfday"
    total: int = Field(default=12, ge=1)
    starts_at: str | None = None
    advances_on: list[ClockTrigger] = Field(default_factory=list)
    thresholds: list[ClockThreshold] = Field(default_factory=list)
    visible_to_player: str | None = None
    visibility_note: str | None = None


class Clue(StrictIRModel):
    id: IdStr
    found_at: IdStr | None = None
    source: IdStr | None = None
    method: str | None = None
    examine_label: str | None = None
    sets_flag: IdStr | None = None
    xp: int = Field(default=0, ge=0)
    text: str = ""
    requires_knowledge_to_interpret: IdStr | None = None
    interpreters: list[IdStr] = Field(default_factory=list)
    requires_any: list[IdStr] = Field(default_factory=list)
    grants_item: IdStr | None = None
    metadata: NarrativeMetadata = Field(default_factory=dict)


class Gate(StrictIRModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False, populate_by_name=True)

    id: IdStr
    type: str = ""
    requires_any_n: int = Field(default=1, ge=1)
    from_: list[IdStr] = Field(default_factory=list, alias="from")
    on_satisfied: list[IREffect] = Field(default_factory=list)
    satisfied_text: str | None = None
    blocked_reason: str | None = None
    xp: int = Field(default=0, ge=0)

    @field_validator("on_satisfied", mode="before")
    @classmethod
    def _parse_on_satisfied(cls, value: object) -> object:
        return parse_effect_list(value)


class Service(StrictIRModel):
    id: IdStr
    provider: IdStr
    label: str | None = None
    use_text: str | None = None
    cost: str | None = None
    cost_gp: int | None = Field(default=None, ge=0)
    effect: ServiceEffect | None = None
    clock_cost_halfdays: int = Field(default=0, ge=0)


class Outcome(StrictIRModel):
    id: IdStr
    requires: list[IRCondition] = Field(default_factory=list)
    reward: str | None = None
    terminal: bool = False
    epilogue: str | None = None
    currency_amount: int = Field(default=0, ge=0)
    xp_amount: int = Field(default=0, ge=0)
    effects: list[IREffect] = Field(default_factory=list)
    metadata: NarrativeMetadata = Field(default_factory=dict)

    @field_validator("requires", mode="before")
    @classmethod
    def _parse_requires(cls, value: object) -> object:
        if value is None:
            return []
        if not isinstance(value, list):
            raise ValueError("Outcome.requires must be a list of typed conditions")
        return [parse_condition(item, allow_bare_ref=True) for item in value]

    @field_validator("effects", mode="before")
    @classmethod
    def _parse_effects(cls, value: object) -> object:
        return parse_effect_list(value)


class CompletionVignette(StrictIRModel):
    """Authored prose selected at quest completion; never executable effects."""

    requires_flags: list[IdStr] = Field(default_factory=list)
    excludes_flags: list[IdStr] = Field(default_factory=list)
    text: str


class AdventureIR(StrictIRModel):
    adventure: AdventureMeta
    quests: list[Quest] = Field(default_factory=list)
    locations: list[Location]
    actors: list[Actor] = Field(default_factory=list)
    encounters: list[Encounter] = Field(default_factory=list)
    obstacles: list[Obstacle] = Field(default_factory=list)
    containers: list[Container] = Field(default_factory=list)
    traps: list[TrapIR] = Field(default_factory=list)
    items: list[Item] = Field(default_factory=list)
    interactables: list[Interactable] = Field(default_factory=list)
    flags: list[IdStr] = Field(default_factory=list)
    asset_manifest: AssetManifest | None = None
    sites: list[Site] = Field(default_factory=list)
    travel: TravelGraph | None = None
    clock: AdventureClock | None = None
    clues: list[Clue] = Field(default_factory=list)
    gates: list[Gate] = Field(default_factory=list)
    services: list[Service] = Field(default_factory=list)
    outcomes: list[Outcome] = Field(default_factory=list)
    completion_vignettes: list[CompletionVignette] = Field(default_factory=list)
    condition_mechanics: list[ConditionMechanic] = Field(default_factory=list)
    reactions: list[NpcReactionRule] = Field(default_factory=list)
    metadata: NarrativeMetadata = Field(default_factory=dict)

    @model_validator(mode="after")
    def _index(self) -> AdventureIR:
        locations = {loc.id for loc in self.locations}
        sources = [*self.locations, *self.items, *(fact for actor in self.actors for fact in actor.knowledge)]
        for source in sources:
            for reveal in source.map_reveals:
                if reveal.location not in locations:
                    raise ValueError(f"Unknown map reveal location: {reveal.location}")
        return self

    def location(self, location_id: str) -> Location:
        for item in self.locations:
            if item.id == location_id:
                return item
        raise KeyError(location_id)

    def actor(self, actor_id: str) -> Actor:
        for item in self.actors:
            if item.id == actor_id:
                return item
        raise KeyError(actor_id)

    def encounter(self, encounter_id: str) -> Encounter:
        for item in self.encounters:
            if item.id == encounter_id:
                return item
        raise KeyError(encounter_id)

    def obstacle(self, obstacle_id: str) -> Obstacle:
        for item in self.obstacles:
            if item.id == obstacle_id:
                return item
        raise KeyError(obstacle_id)

    def container(self, container_id: str) -> Container:
        for item in self.containers:
            if item.id == container_id:
                return item
        raise KeyError(container_id)

    def item(self, item_id: str) -> Item:
        for item in self.items:
            if item.id == item_id:
                return item
        raise KeyError(item_id)

    def interactable(self, interactable_id: str) -> Interactable:
        for item in self.interactables:
            if item.id == interactable_id:
                return item
        raise KeyError(interactable_id)

    def encounter_at(self, location_id: str) -> Encounter | None:
        for item in self.encounters:
            if item.location == location_id:
                return item
        return None

    def condition_mechanic(self, condition_id: str) -> ConditionMechanic | None:
        for item in self.condition_mechanics:
            if item.id == condition_id:
                return item
        return None

    def reaction(self, reaction_id: str) -> NpcReactionRule:
        for item in self.reactions:
            if item.id == reaction_id:
                return item
        raise KeyError(reaction_id)

    def locations_by_id(self) -> dict[str, Location]:
        return {item.id: item for item in self.locations}

    def site_of(self, location_id: str) -> Site | None:
        loc = self.location(location_id)
        if loc.site:
            for site in self.sites:
                if site.id == loc.site:
                    return site
        for site in self.sites:
            if location_id in site.locations:
                return site
        return None

    def site_entry(self, site_id: str) -> str:
        for site in self.sites:
            if site.id == site_id and site.locations:
                return site.locations[0]
        raise KeyError(site_id)

    def resolve_destination(self, dest: str) -> str:
        if dest.startswith("site."):
            return self.site_entry(dest)
        return dest
