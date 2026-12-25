"""W1 strict executable IR contract: typed conditions, effects, metadata and capability audit.

Separates executable operations from descriptive narrative metadata so unknown
fields and unknown executable operations fail loudly at parse time, while valid
narrative annotations are preserved and stored-only or unsupported requirements
are reported explicitly.

See PLAN.md (W1) and NOTICE for SRD 5.2 reference attribution.
"""

from __future__ import annotations

import re
from typing import TYPE_CHECKING, Annotated, Any, Literal, get_args, get_origin

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

if TYPE_CHECKING:
    from adventure.ir import AdventureIR

IdStr = Annotated[str, Field(min_length=1, pattern=r"^[A-Za-z0-9_.:-]+$")]
NonEmptyStr = Annotated[str, Field(min_length=1, pattern=r"\S")]
NarrativeScalar = str | int | float | bool | None
NarrativeMetadata = dict[str, NarrativeScalar | list[NarrativeScalar]]

WaterDepth = Literal["none", "ankle", "knee", "waist", "chest"]
DifficultyBand = Literal["easy", "medium", "hard", "very_hard"]
AbilityName = Literal["strength", "dexterity", "constitution", "intelligence", "wisdom", "charisma"]
CurrencyUnit = Literal["cp", "sp", "gp"]
ObstacleMethod = Literal["mechanism", "item", "attribute_check", "skill_check", "labour"]
ContainerMethod = Literal["key", "force", "pick", "open"]
ResolutionMethod = Literal["combat", "dialogue", "stealth", "item"]
ServiceEffect = Literal["restore_hp", "buy_repair", "long_rest", "short_rest"]
QuestStateName = Literal["unaccepted", "active", "completed", "failed"]
ReactionTrigger = Literal[
    "disguise",
    "suspicious_sound",
    "visible_casting",
    "lighting",
    "theft",
    "hostile_act",
]
ReactionCheckMode = Literal[
    "automatic",
    "witness_investigation_vs_spell_dc",
    "witness_insight_vs_deception",
    "witness_perception_vs_stealth",
    "witness_check",
    "party_check",
]
ReactionPersistence = Literal["once", "per_visit", "until_reset", "permanent"]
ReactionReset = Literal[
    "none",
    "leave_location",
    "short_rest",
    "long_rest",
    "elapsed_rounds",
    "disguise_ended",
    "flag_set",
]
ReactionAlertLevel = Literal["unaware", "wary", "alerted", "hostile"]
ConditionClearTrigger = Literal["short_rest", "long_rest", "magical_healing", "lesser_restoration"]

REACTION_ALERT_RANK: dict[str, int] = {
    "unaware": 0,
    "wary": 1,
    "alerted": 2,
    "hostile": 3,
}

KNOWN_VICTORY_TOKENS: frozenset[str] = frozenset({
    "all_hostiles_down",
    "all_hostiles_down_or_surrendered",
})

# Conditions and effects actively executed by the current WorldSession runtime.
SUPPORTED_CONDITION_OPS: frozenset[str] = frozenset({
    "always",
    "flag",
    "has_item",
    "has_item_type",
    "has_currency",
    "has_clue",
    "has_clue_any",
    "has_knowledge",
    "gate_open",
    "quest_state",
    "encounter_cleared",
    "reaction_alert",
    "all",
    "any",
    "not",
})

SUPPORTED_EFFECT_OPS: frozenset[str] = frozenset({
    "set_flag",
    "clear_flag",
    "grant_currency",
    "spend_currency",
    "grant_item",
    "consume_item",
    "grant_knowledge",
    "grant_clue",
    "grant_xp",
    "reveal_site",
    "modify_location",
    "advance_clock",
    "apply_condition",
    "refuse",
    "start_encounter",
    "clear_encounter",
    "set_outcome",
})

# Reserved for future condition/effect operations not yet wired in WorldSession.
W3_PENDING_CONDITION_OPS: frozenset[str] = frozenset()
W3_PENDING_EFFECT_OPS: frozenset[str] = frozenset()

# Named narrative-only conditions (F4: no fabricated SRD penalties).
STORED_ONLY_CONDITIONS: dict[str, str] = {
    "injured_shoulder": (
        "Narrative condition tag with no SRD 5.2 mechanical penalty (F4)."
    ),
}

# Supported creature ability IDs in current combat runtime.
SUPPORTED_CREATURE_ABILITIES: frozenset[str] = frozenset({"ability.undertow"})

# Supported AI policy labels in current arena runtime.
SUPPORTED_BEHAVIOURS: frozenset[str] = frozenset({
    "",
    "aggressive_immediate",
    "hold_position_and_shoot",
    "stays_in_water",
})

_INT_TYPES = {int}


def _annotation_is_int(annotation: Any) -> bool:
    if annotation is int:
        return True
    origin = get_origin(annotation)
    if origin is Annotated:
        args = get_args(annotation)
        return bool(args) and _annotation_is_int(args[0])
    if origin is not None:
        args = get_args(annotation)
        # Union[int, None] etc. — reject bool if int is allowed and bool is NOT allowed.
        has_int = any(_annotation_is_int(arg) for arg in args)
        has_bool = any(arg is bool for arg in args)
        return has_int and not has_bool
    return False


class StrictIRModel(BaseModel):
    """Base model for AdventureIR: forbids unknown keys and bool-as-int coercion."""

    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)

    @model_validator(mode="before")
    @classmethod
    def _reject_bool_for_int_fields(cls, value: Any) -> Any:
        if not isinstance(value, dict):
            return value
        for field_name, field_info in cls.model_fields.items():
            key = field_info.alias if field_info.alias and field_info.alias in value else field_name
            if key not in value:
                continue
            raw = value[key]
            if isinstance(raw, bool) and _annotation_is_int(field_info.annotation):
                raise ValueError(f"{key}: boolean is not a valid integer")
        return value


# ---------------------------------------------------------------------------
# Typed Conditions (IRCondition)
# ---------------------------------------------------------------------------


class AlwaysCondition(StrictIRModel):
    op: Literal["always"] = "always"


class FlagCondition(StrictIRModel):
    op: Literal["flag"] = "flag"
    flag: IdStr
    value: bool = True


class HasItemCondition(StrictIRModel):
    op: Literal["has_item"] = "has_item"
    item: IdStr


class HasItemTypeCondition(StrictIRModel):
    op: Literal["has_item_type"] = "has_item_type"
    item_type: IdStr


class HasCurrencyCondition(StrictIRModel):
    op: Literal["has_currency"] = "has_currency"
    amount: int = Field(gt=0)


class HasClueCondition(StrictIRModel):
    op: Literal["has_clue"] = "has_clue"
    clue: IdStr


class HasClueAnyCondition(StrictIRModel):
    op: Literal["has_clue_any"] = "has_clue_any"
    clues: list[IdStr] = Field(min_length=1)


class HasKnowledgeCondition(StrictIRModel):
    op: Literal["has_knowledge"] = "has_knowledge"
    knowledge: IdStr


class GateOpenCondition(StrictIRModel):
    op: Literal["gate_open"] = "gate_open"
    gate: IdStr


class QuestStateCondition(StrictIRModel):
    op: Literal["quest_state"] = "quest_state"
    quest: IdStr
    state: QuestStateName


class EncounterClearedCondition(StrictIRModel):
    op: Literal["encounter_cleared"] = "encounter_cleared"
    encounter: IdStr


class ReactionAlertCondition(StrictIRModel):
    op: Literal["reaction_alert"] = "reaction_alert"
    witness: IdStr
    min_level: ReactionAlertLevel = "wary"


class AllCondition(StrictIRModel):
    op: Literal["all"] = "all"
    conditions: list[IRCondition] = Field(min_length=1)


class AnyCondition(StrictIRModel):
    op: Literal["any"] = "any"
    conditions: list[IRCondition] = Field(min_length=1)


class NotCondition(StrictIRModel):
    op: Literal["not"] = "not"
    condition: IRCondition


IRCondition = Annotated[
    AlwaysCondition
    | FlagCondition
    | HasItemCondition
    | HasItemTypeCondition
    | HasCurrencyCondition
    | HasClueCondition
    | HasClueAnyCondition
    | HasKnowledgeCondition
    | GateOpenCondition
    | QuestStateCondition
    | EncounterClearedCondition
    | ReactionAlertCondition
    | AllCondition
    | AnyCondition
    | NotCondition,
    Field(discriminator="op"),
]

AllCondition.model_rebuild()
AnyCondition.model_rebuild()
NotCondition.model_rebuild()

_POSITIVE_INT_RE = re.compile(r"^[1-9][0-9]*$")


def parse_condition(value: object, *, allow_bare_ref: bool = False) -> object:
    """Normalize known legacy condition strings into typed IRCondition dicts.

    Unknown string grammars and unknown dict operations are rejected loudly.
    """
    if value is None or isinstance(value, BaseModel):
        return value
    if isinstance(value, dict):
        if "op" not in value:
            raise ValueError(
                f"Condition mapping must specify a typed 'op' discriminator: {sorted(value.keys())}"
            )
        return value
    if not isinstance(value, str):
        raise ValueError(f"Condition must be a typed mapping or known shorthand string, got {type(value).__name__}")
    text = value.strip()
    if not text:
        raise ValueError("Condition string must not be empty")
    if text == "always":
        return {"op": "always"}
    if text.startswith("item_of_type."):
        item_type = text.split(".", 1)[1].strip()
        if not item_type:
            raise ValueError(f"Invalid item_of_type condition: {value!r}")
        return {"op": "has_item_type", "item_type": item_type}
    if text.startswith("currency:"):
        raw_amount = text.split(":", 1)[1].strip()
        if not _POSITIVE_INT_RE.fullmatch(raw_amount):
            raise ValueError(f"Invalid currency condition amount: {value!r}")
        return {"op": "has_currency", "amount": int(raw_amount)}
    if text.startswith("clue:"):
        clue_id = text.split(":", 1)[1].strip()
        if not clue_id:
            raise ValueError(f"Invalid clue condition: {value!r}")
        return {"op": "has_clue", "clue": clue_id}
    if text.startswith("clue_any:"):
        clues = [part.strip() for part in text.split(":", 1)[1].split(",") if part.strip()]
        if not clues:
            raise ValueError(f"Invalid clue_any condition: {value!r}")
        return {"op": "has_clue_any", "clues": clues}
    if text.startswith("flag:"):
        flag_id = text.split(":", 1)[1].strip()
        if not flag_id:
            raise ValueError(f"Invalid flag condition: {value!r}")
        return {"op": "flag", "flag": flag_id, "value": True}
    if text.startswith("not_flag:"):
        flag_id = text.split(":", 1)[1].strip()
        if not flag_id:
            raise ValueError(f"Invalid not_flag condition: {value!r}")
        return {"op": "flag", "flag": flag_id, "value": False}
    if text.startswith("item:"):
        item_id = text.split(":", 1)[1].strip()
        if not item_id:
            raise ValueError(f"Invalid item condition: {value!r}")
        return {"op": "has_item", "item": item_id}
    if text.startswith("knowledge:"):
        know_id = text.split(":", 1)[1].strip()
        if not know_id:
            raise ValueError(f"Invalid knowledge condition: {value!r}")
        return {"op": "has_knowledge", "knowledge": know_id}
    if text.startswith("gate:"):
        gate_id = text.split(":", 1)[1].strip()
        if not gate_id:
            raise ValueError(f"Invalid gate condition: {value!r}")
        return {"op": "gate_open", "gate": gate_id}
    if allow_bare_ref:
        if text.startswith("flag."):
            return {"op": "flag", "flag": text, "value": True}
        if text.startswith("gate."):
            return {"op": "gate_open", "gate": text}
    raise ValueError(f"Unknown condition operation: {value!r}")


# ---------------------------------------------------------------------------
# Typed Effects (IREffect)
# ---------------------------------------------------------------------------


class SetFlagEffect(StrictIRModel):
    op: Literal["set_flag"] = "set_flag"
    flag: IdStr
    value: bool = True


class ClearFlagEffect(StrictIRModel):
    op: Literal["clear_flag"] = "clear_flag"
    flag: IdStr


class GrantCurrencyEffect(StrictIRModel):
    op: Literal["grant_currency"] = "grant_currency"
    amount: int = Field(gt=0)
    unit: CurrencyUnit = "gp"
    note: str | None = None


class SpendCurrencyEffect(StrictIRModel):
    op: Literal["spend_currency"] = "spend_currency"
    amount: int = Field(gt=0)
    unit: CurrencyUnit = "gp"


class GrantItemEffect(StrictIRModel):
    op: Literal["grant_item"] = "grant_item"
    item: IdStr
    count: int = Field(default=1, gt=0)


class ConsumeItemEffect(StrictIRModel):
    op: Literal["consume_item"] = "consume_item"
    item: IdStr | None = None
    item_type: IdStr | None = None
    count: int = Field(default=1, gt=0)

    @model_validator(mode="after")
    def _exactly_one_target(self) -> ConsumeItemEffect:
        if bool(self.item) == bool(self.item_type):
            raise ValueError("consume_item requires exactly one of 'item' or 'item_type'")
        return self


class GrantKnowledgeEffect(StrictIRModel):
    op: Literal["grant_knowledge"] = "grant_knowledge"
    knowledge: IdStr


class GrantClueEffect(StrictIRModel):
    op: Literal["grant_clue"] = "grant_clue"
    clue: IdStr


class GrantXpEffect(StrictIRModel):
    op: Literal["grant_xp"] = "grant_xp"
    event_id: IdStr
    amount: int = Field(gt=0)


class RevealSiteEffect(StrictIRModel):
    op: Literal["reveal_site"] = "reveal_site"
    site: IdStr


class ModifyLocationEffect(StrictIRModel):
    op: Literal["modify_location"] = "modify_location"
    location: IdStr
    water_depth: WaterDepth | None = None
    lighting: str | None = None

    @model_validator(mode="after")
    def _has_mutation(self) -> ModifyLocationEffect:
        if self.water_depth is None and self.lighting is None:
            raise ValueError("modify_location must change water_depth or lighting")
        return self


class AdvanceClockEffect(StrictIRModel):
    op: Literal["advance_clock"] = "advance_clock"
    halfdays: int = Field(gt=0)


class ApplyConditionEffect(StrictIRModel):
    op: Literal["apply_condition"] = "apply_condition"
    condition: IdStr
    target: Literal["actor", "party", "target"] = "party"


class RefuseEffect(StrictIRModel):
    op: Literal["refuse"] = "refuse"
    reason: NonEmptyStr


class StartEncounterEffect(StrictIRModel):
    op: Literal["start_encounter"] = "start_encounter"
    encounter: IdStr


class ClearEncounterEffect(StrictIRModel):
    op: Literal["clear_encounter"] = "clear_encounter"
    encounter: IdStr


class SetOutcomeEffect(StrictIRModel):
    op: Literal["set_outcome"] = "set_outcome"
    outcome: IdStr


IREffect = Annotated[
    SetFlagEffect
    | ClearFlagEffect
    | GrantCurrencyEffect
    | SpendCurrencyEffect
    | GrantItemEffect
    | ConsumeItemEffect
    | GrantKnowledgeEffect
    | GrantClueEffect
    | GrantXpEffect
    | RevealSiteEffect
    | ModifyLocationEffect
    | AdvanceClockEffect
    | ApplyConditionEffect
    | RefuseEffect
    | StartEncounterEffect
    | ClearEncounterEffect
    | SetOutcomeEffect,
    Field(discriminator="op"),
]

_SIMPLE_SHORTHAND_EFFECTS: dict[str, tuple[str, str]] = {
    "set_flag": ("set_flag", "flag"),
    "clear_flag": ("clear_flag", "flag"),
    "grant_currency": ("grant_currency", "amount"),
    "spend_currency": ("spend_currency", "amount"),
    "grant_item": ("grant_item", "item"),
    "consume_item": ("consume_item", "item"),
    "grant_knowledge": ("grant_knowledge", "knowledge"),
    "grant_clue": ("grant_clue", "clue"),
    "reveal_site": ("reveal_site", "site"),
    "advance_clock": ("advance_clock", "halfdays"),
    "apply_condition": ("apply_condition", "condition"),
    "refuse": ("refuse", "reason"),
    "start_encounter": ("start_encounter", "encounter"),
    "clear_encounter": ("clear_encounter", "encounter"),
    "set_outcome": ("set_outcome", "outcome"),
}


def parse_effect(value: object, *, allow_clock_string: bool = False) -> object:
    """Normalize known legacy shorthand effect mappings into typed IREffect dicts.

    Unknown operation keys or unknown string expressions raise ValueError loudly.
    """
    if value is None or isinstance(value, BaseModel):
        return value
    if isinstance(value, str):
        text = value.strip()
        if allow_clock_string and text.startswith("set_flag:"):
            flag_id = text.split(":", 1)[1].strip()
            if not flag_id:
                raise ValueError(f"Invalid clock set_flag effect: {value!r}")
            return {"op": "set_flag", "flag": flag_id}
        raise ValueError(f"Unknown executable effect string: {value!r}")
    if not isinstance(value, dict):
        raise ValueError(f"Effect must be a typed mapping, got {type(value).__name__}")
    if "op" in value:
        return value
    if not value:
        raise ValueError("Effect mapping must not be empty")
    keys = set(value.keys())
    if "modify_location" in keys:
        extras = keys - {"modify_location", "water_depth", "lighting"}
        if extras:
            raise ValueError(f"Unknown modify_location effect keys: {sorted(extras)}")
        out: dict[str, Any] = {"op": "modify_location", "location": value["modify_location"]}
        if "water_depth" in value:
            out["water_depth"] = value["water_depth"]
        if "lighting" in value:
            out["lighting"] = value["lighting"]
        return out
    if len(keys) == 1:
        key = next(iter(keys))
        if key in _SIMPLE_SHORTHAND_EFFECTS:
            op_name, field_name = _SIMPLE_SHORTHAND_EFFECTS[key]
            return {"op": op_name, field_name: value[key]}
    raise ValueError(f"Unknown executable effect operation: {sorted(keys)}")


def parse_effect_list(value: object, *, allow_not_implemented: bool = False) -> object:
    """Normalize a single effect, list of effects, or NOT_IMPLEMENTED sentinel."""
    if value is None:
        return []
    if allow_not_implemented and value == "NOT_IMPLEMENTED":
        return [{"op": "refuse", "reason": "The stone door does not open."}]
    if isinstance(value, (dict, BaseModel)):
        return [parse_effect(value)]
    if isinstance(value, list):
        return [parse_effect(item) for item in value]
    raise ValueError(f"Effects must be a list of typed operations, got {type(value).__name__}")


# ---------------------------------------------------------------------------
# Typed Creature Ability Effects & Costs & Clock Triggers
# ---------------------------------------------------------------------------


class PullAdjacentAbilityEffect(StrictIRModel):
    op: Literal["pull_adjacent"] = "pull_adjacent"


class CreatureApplyConditionEffect(StrictIRModel):
    op: Literal["apply_condition"] = "apply_condition"
    condition: IdStr


CreatureAbilityEffect = Annotated[
    PullAdjacentAbilityEffect | CreatureApplyConditionEffect,
    Field(discriminator="op"),
]


def parse_creature_ability_effect(value: object) -> object:
    if isinstance(value, BaseModel):
        return value
    if value == "pull_adjacent":
        return {"op": "pull_adjacent"}
    if isinstance(value, dict):
        if "op" in value:
            return value
        if set(value.keys()) == {"apply_condition"}:
            return {"op": "apply_condition", "condition": value["apply_condition"]}
        raise ValueError(f"Unknown creature ability effect operation: {sorted(value.keys())}")
    raise ValueError(f"Unknown creature ability effect: {value!r}")


class ObstacleCost(StrictIRModel):
    clock_halfdays: int = Field(default=0, ge=0)
    currency: int = Field(default=0, ge=0)
    consume_item: IdStr | None = None
    consume_item_type: IdStr | None = None


def parse_obstacle_cost(value: object) -> object:
    if value is None or value == "none":
        return None
    if isinstance(value, BaseModel):
        return value
    if isinstance(value, dict):
        return value
    raise ValueError(f"Obstacle cost must be 'none' or a typed cost mapping, got {value!r}")


class ClockTrigger(StrictIRModel):
    kind: Literal["travel", "rest", "obstacle", "action"]
    halfdays: int = Field(default=1, gt=0)
    note: str | None = None


# ---------------------------------------------------------------------------
# Typed Asset Manifest (Descriptive / Presentation Metadata)
# ---------------------------------------------------------------------------


class AssetStyle(StrictIRModel):
    palette: list[str] = Field(default_factory=list)
    lighting: str = ""
    register_name: str = Field(default="", alias="register")
    period_cues: list[str] = Field(default_factory=list)
    forbidden: list[str] = Field(default_factory=list)

    model_config = ConfigDict(extra="forbid", allow_inf_nan=False, populate_by_name=True)


class SiteMapRequirementBinding(StrictIRModel):
    blocked_exit_marked: IdStr | None = None
    node_locked_state_visible: IdStr | None = None

    @model_validator(mode="after")
    def _one_binding(self) -> SiteMapRequirementBinding:
        if bool(self.blocked_exit_marked) == bool(self.node_locked_state_visible):
            raise ValueError("Site map requirement binding needs exactly one marker key")
        return self


class SiteMapAsset(StrictIRModel):
    id: IdStr
    derived_from: NonEmptyStr
    kind: Literal["site_map"] = "site_map"
    generated_from: str = ""
    nodes: int = Field(default=0, ge=0)
    requirements: list[str | SiteMapRequirementBinding] = Field(default_factory=list)
    note: str | None = None


class ArenaSpecAsset(StrictIRModel):
    water_depth: WaterDepth = "none"
    water_depth_variant: dict[IdStr, WaterDepth] = Field(default_factory=dict)
    elevation_features: list[str] = Field(default_factory=list)
    cover_features: list[str] = Field(default_factory=list)
    approx_grid: str = "10x10"
    sightlines: str | None = None


class EnvironmentStateVariant(StrictIRModel):
    state: NonEmptyStr
    default: bool = False
    triggered_by: IdStr | None = None


class EnvironmentAsset(StrictIRModel):
    id: IdStr
    derived_from: NonEmptyStr
    kind: NonEmptyStr
    motifs: list[str] = Field(default_factory=list)
    arena_playable: bool = False
    navigable: bool = True
    reuse_key: str | None = None
    interactive_focus: IdStr | None = None
    arena_spec: ArenaSpecAsset | None = None
    state_variants: list[EnvironmentStateVariant] = Field(default_factory=list)
    note: str | None = None


class AbilityVisualSpec(StrictIRModel):
    ref: IdStr
    requirement: NonEmptyStr


class CharacterAsset(StrictIRModel):
    id: IdStr
    derived_from: NonEmptyStr
    kind: NonEmptyStr
    outputs: list[str] = Field(default_factory=list)
    combat_capable: bool | None = None
    traits: list[str] = Field(default_factory=list)
    pose_states: list[str] = Field(default_factory=list)
    searchable_affordance: bool | None = None
    scale: str | None = None
    animation_set: list[str] = Field(default_factory=list)
    variants: int | None = Field(default=None, ge=1)
    variant_note: str | None = None
    equipment_visible: list[str] = Field(default_factory=list)
    reuse_key: str | None = None
    srd_ref: str | None = None
    ability_visual: AbilityVisualSpec | None = None
    note: str | None = None


class PropAsset(StrictIRModel):
    id: IdStr
    derived_from: NonEmptyStr
    kind: NonEmptyStr
    outputs: list[str] = Field(default_factory=list)
    state_variants: list[str] = Field(default_factory=list)
    world_model: bool | None = None
    reuse_key: str | None = None
    note: str | None = None


class AssetManifest(StrictIRModel):
    """Typed presentation manifest derived from or attached to an AdventureIR."""

    style: AssetStyle = Field(default_factory=AssetStyle)
    site_map: list[SiteMapAsset] = Field(default_factory=list)
    environments: list[EnvironmentAsset] = Field(default_factory=list)
    characters: list[CharacterAsset] = Field(default_factory=list)
    props: list[PropAsset] = Field(default_factory=list)


# ---------------------------------------------------------------------------
# AST Traversal Helpers (shared by validate.py and W2)
# ---------------------------------------------------------------------------


def iter_condition_nodes(condition: IRCondition | None) -> list[IRCondition]:
    if condition is None:
        return []
    nodes: list[IRCondition] = [condition]
    if isinstance(condition, (AllCondition, AnyCondition)):
        for child in condition.conditions:
            nodes.extend(iter_condition_nodes(child))
    elif isinstance(condition, NotCondition):
        nodes.extend(iter_condition_nodes(condition.condition))
    return nodes


def condition_flag_refs(condition: IRCondition | None) -> set[str]:
    return {
        node.flag
        for node in iter_condition_nodes(condition)
        if isinstance(node, FlagCondition)
    }


def effect_flag_writes(effects: list[IREffect]) -> set[str]:
    out: set[str] = set()
    for effect in effects:
        if isinstance(effect, (SetFlagEffect, ClearFlagEffect)):
            out.add(effect.flag)
    return out


# ---------------------------------------------------------------------------
# W4 Opt-in Authored Metadata Mechanics & NPC / Guard Reactions
# ---------------------------------------------------------------------------


class ConditionMechanic(StrictIRModel):
    """Opt-in authored mechanical definition for a named party/adventure condition.

    Conditions omitted from ``AdventureIR.condition_mechanics`` remain narrative
    tags (such as Drowned Mill's F4 ``injured_shoulder``) without invented penalties.
    """

    id: IdStr
    label: str = ""
    disadvantage_abilities: list[AbilityName] = Field(default_factory=list)
    disadvantage_skills: list[str] = Field(default_factory=list)
    attack_disadvantage_abilities: list[AbilityName] = Field(default_factory=list)
    speed_penalty_feet: int = Field(default=0, ge=0, le=30)
    duration_rounds: int | None = Field(default=None, ge=1)
    clears_on: list[ConditionClearTrigger] = Field(default_factory=list)
    description: str = ""

    @model_validator(mode="after")
    def _validate_speed_step(self) -> ConditionMechanic:
        if self.speed_penalty_feet % 5 != 0:
            raise ValueError("speed_penalty_feet must be a multiple of 5")
        return self


class NoisePenaltySpec(StrictIRModel):
    """Opt-in authored mechanical definition for noisy encounter/room terrain.

    Encounters with ``terrain.noise_penalty: true`` and no ``noise_penalty_spec``
    retain F4's inert-metadata disclosure; adventures opting into mechanics declare
    exact modifiers here.
    """

    perception_hearing_disadvantage: bool = False
    stealth_advantage: bool = False
    suppresses_suspicious_sounds: bool = False
    blocks_verbal_communication: bool = False
    penalty_modifier: int = Field(default=0, ge=-10, le=0)
    description: str = ""


class ReactionWitnessSpec(StrictIRModel):
    """Declared NPC or encounter witness for an authored reaction rule."""

    actor_id: IdStr | None = None
    encounter_id: IdStr | None = None
    locations: list[IdStr] = Field(default_factory=list)
    requires_sight: bool = True
    requires_hearing: bool = False
    investigation_bonus: int = Field(default=0, ge=-5, le=20)
    insight_bonus: int = Field(default=0, ge=-5, le=20)
    perception_bonus: int = Field(default=0, ge=-5, le=20)

    @model_validator(mode="after")
    def _require_target(self) -> ReactionWitnessSpec:
        if not self.actor_id and not self.encounter_id:
            raise ValueError("ReactionWitnessSpec requires actor_id or encounter_id")
        return self


class ReactionCheckSpec(StrictIRModel):
    """Declared recognition or perception check for an authored reaction rule."""

    mode: ReactionCheckMode = "automatic"
    witness_skill: str | None = None
    party_skill: str | None = None
    dc: int | None = Field(default=None, ge=1, le=30)
    alter_self_mode: ReactionCheckMode | None = None
    alter_self_dc: int | None = Field(default=None, ge=1, le=30)


class ReactionConsequence(StrictIRModel):
    """Declared outcome when a reaction rule fires (detected or undetected)."""

    alert_level: ReactionAlertLevel | None = None
    refuse_dialogue: bool = False
    alert_encounter: IdStr | None = None
    effects: list[IREffect] = Field(default_factory=list)
    message_ref: IdStr | None = None
    message_catalog: IdStr | None = None
    message: str = ""

    @field_validator("effects", mode="before")
    @classmethod
    def _parse_effects(cls, value: object) -> object:
        return parse_effect_list(value)


class NpcReactionRule(StrictIRModel):
    """Authored NPC/guard reaction rule (W4; see docs/f3-class-spell-paths.md).

    No free-form reactions are inferred from spell names: every trigger, witness,
    recognition check, consequence, persistence policy, and reset condition is
    declared explicitly here.
    """

    id: IdStr
    trigger: ReactionTrigger
    locations: list[IdStr] = Field(default_factory=list)
    sub_triggers: list[str] = Field(default_factory=list)
    requires: IRCondition | None = None
    witnesses: list[ReactionWitnessSpec] = Field(min_length=1)
    check: ReactionCheckSpec = Field(default_factory=ReactionCheckSpec)
    on_detected: ReactionConsequence
    on_undetected: ReactionConsequence | None = None
    persistence: ReactionPersistence = "until_reset"
    reset: ReactionReset = "none"
    reset_rounds: int | None = Field(default=None, ge=1)
    reset_flag: IdStr | None = None
    subtle_spell_suppresses: bool = True
    metadata: NarrativeMetadata = Field(default_factory=dict)

    @field_validator("requires", mode="before")
    @classmethod
    def _parse_requires(cls, value: object) -> object:
        return parse_condition(value, allow_bare_ref=True)

    @model_validator(mode="after")
    def _validate_reset_fields(self) -> NpcReactionRule:
        if self.reset == "elapsed_rounds" and self.reset_rounds is None:
            raise ValueError(f"reaction {self.id}: reset='elapsed_rounds' requires reset_rounds")
        if self.reset == "flag_set" and self.reset_flag is None:
            raise ValueError(f"reaction {self.id}: reset='flag_set' requires reset_flag")
        return self


# ---------------------------------------------------------------------------
# W1 Capability & Stored-Only / Unsupported Requirement Audit
# ---------------------------------------------------------------------------


RequirementStatus = Literal["supported", "stored_only", "unsupported"]


class ContractFinding(StrictIRModel):
    path: NonEmptyStr
    category: Literal[
        "condition",
        "condition_mechanic",
        "effect",
        "check",
        "cost",
        "service",
        "creature_ability",
        "srd_ref",
        "terrain",
        "encounter",
        "item",
        "interactable",
        "clue",
        "trap",
        "clock",
        "reaction",
    ]
    operation: NonEmptyStr
    status: RequirementStatus
    reason: NonEmptyStr


class ExecutableContractReport(StrictIRModel):
    adventure_id: IdStr
    findings: list[ContractFinding] = Field(default_factory=list)
    metadata_paths: list[str] = Field(default_factory=list)

    @property
    def supported(self) -> list[ContractFinding]:
        return [row for row in self.findings if row.status == "supported"]

    @property
    def stored_only(self) -> list[ContractFinding]:
        return [row for row in self.findings if row.status == "stored_only"]

    @property
    def unsupported(self) -> list[ContractFinding]:
        return [row for row in self.findings if row.status == "unsupported"]

    @property
    def has_unsupported(self) -> bool:
        return bool(self.unsupported)

    def summary(self) -> dict[str, int]:
        return {
            "total": len(self.findings),
            "supported": len(self.supported),
            "stored_only": len(self.stored_only),
            "unsupported": len(self.unsupported),
            "metadata_paths": len(self.metadata_paths),
        }

    def to_dict(self) -> dict[str, Any]:
        return {
            "adventure_id": self.adventure_id,
            "has_unsupported": self.has_unsupported,
            "summary": self.summary(),
            "findings": [row.model_dump() for row in self.findings],
            "metadata_paths": list(self.metadata_paths),
        }


def audit_executable_contract(ir: AdventureIR) -> ExecutableContractReport:
    """Audit every executable operation and requirement in an AdventureIR.

    Classifies each operation/requirement as:
    - ``supported``: actively executed by the current runtime.
    - ``stored_only``: valid schema data preserved without an active mechanic.
    - ``unsupported``: required for execution but unresolved/unimplemented.
    """
    from adventure.srd_ref import SRD_CREATURE_KIND, SRD_ITEMS

    findings: list[ContractFinding] = []
    metadata_paths: list[str] = []

    def add(
        path: str,
        category: ContractFinding.__annotations__["category"],  # type: ignore[valid-type]
        operation: str,
        status: RequirementStatus,
        reason: str,
    ) -> None:
        findings.append(
            ContractFinding(
                path=path,
                category=category,  # type: ignore[arg-type]
                operation=operation,
                status=status,
                reason=reason,
            )
        )

    def audit_condition(path: str, cond: IRCondition | None) -> None:
        for node in iter_condition_nodes(cond):
            if node.op in SUPPORTED_CONDITION_OPS:
                add(path, "condition", node.op, "supported", f"Condition op '{node.op}' is evaluated by runtime.")
            elif node.op in W3_PENDING_CONDITION_OPS:
                add(
                    path,
                    "condition",
                    node.op,
                    "unsupported",
                    f"Condition op '{node.op}' is typed in W1 contract but requires W3 per-quest runtime.",
                )
            else:
                add(path, "condition", node.op, "unsupported", f"Condition op '{node.op}' has no runtime evaluator.")

    defined_condition_mechanics = {mech.id: mech for mech in ir.condition_mechanics}

    def audit_effects(path: str, effects: list[IREffect]) -> None:
        for index, eff in enumerate(effects):
            eff_path = f"{path}[{index}]"
            if isinstance(eff, ApplyConditionEffect):
                if eff.condition in defined_condition_mechanics:
                    add(
                        eff_path,
                        "effect",
                        f"apply_condition:{eff.condition}",
                        "supported",
                        f"Condition '{eff.condition}' has an authored ConditionMechanic executed by WorldSession.",
                    )
                elif eff.condition in STORED_ONLY_CONDITIONS:
                    add(
                        eff_path,
                        "effect",
                        f"apply_condition:{eff.condition}",
                        "stored_only",
                        STORED_ONLY_CONDITIONS[eff.condition],
                    )
                else:
                    add(
                        eff_path,
                        "effect",
                        f"apply_condition:{eff.condition}",
                        "supported",
                        f"Condition '{eff.condition}' recorded on {eff.target}.",
                    )
            elif eff.op in SUPPORTED_EFFECT_OPS:
                add(eff_path, "effect", eff.op, "supported", f"Effect op '{eff.op}' is executed by runtime.")
            elif eff.op in W3_PENDING_EFFECT_OPS:
                add(
                    eff_path,
                    "effect",
                    eff.op,
                    "unsupported",
                    f"Effect op '{eff.op}' is typed in W1 contract but requires W3 generic runtime.",
                )
            else:
                add(eff_path, "effect", eff.op, "unsupported", f"Effect op '{eff.op}' has no runtime executor.")

    def note_meta(path: str, data: dict[str, Any]) -> None:
        if data:
            metadata_paths.append(path)

    note_meta("adventure.metadata", ir.metadata)
    note_meta("adventure.meta.metadata", ir.adventure.metadata)
    if ir.asset_manifest is not None:
        metadata_paths.append("asset_manifest")

    for quest in ir.quests:
        note_meta(f"quests[{quest.id}].metadata", quest.metadata)
        audit_effects(f"quests[{quest.id}].completion.on_complete", quest.completion.on_complete)
        if quest.completion.condition is not None:
            audit_condition(f"quests[{quest.id}].completion.condition", quest.completion.condition)
        if quest.failure.condition is not None:
            audit_condition(f"quests[{quest.id}].failure.condition", quest.failure.condition)

    for loc in ir.locations:
        note_meta(f"locations[{loc.id}].metadata", loc.metadata)

    for site in ir.sites:
        note_meta(f"sites[{site.id}].metadata", site.metadata)

    for actor in ir.actors:
        note_meta(f"actors[{actor.id}].metadata", actor.metadata)
        if actor.srd_ref:
            if actor.srd_ref in SRD_CREATURE_KIND:
                add(
                    f"actors[{actor.id}].srd_ref",
                    "srd_ref",
                    actor.srd_ref,
                    "supported",
                    f"SRD creature reference '{actor.srd_ref}' resolves to '{SRD_CREATURE_KIND[actor.srd_ref]}'.",
                )
            else:
                add(
                    f"actors[{actor.id}].srd_ref",
                    "srd_ref",
                    actor.srd_ref,
                    "unsupported",
                    f"Unresolved SRD creature reference '{actor.srd_ref}'.",
                )
        if actor.dialogue is not None:
            for node in actor.dialogue.nodes:
                for opt in node.options:
                    if opt.requires is not None:
                        audit_condition(
                            f"actors[{actor.id}].dialogue.nodes[{node.id}].options[{opt.id}].requires",
                            opt.requires,
                        )
                    if opt.effects:
                        audit_effects(
                            f"actors[{actor.id}].dialogue.nodes[{node.id}].options[{opt.id}].effects",
                            opt.effects,
                        )

    for enc in ir.encounters:
        note_meta(f"encounters[{enc.id}].metadata", enc.metadata)
        audit_effects(f"encounters[{enc.id}].on_victory", enc.on_victory)
        if enc.terrain.noise_penalty_spec is not None:
            add(
                f"encounters[{enc.id}].terrain.noise_penalty_spec",
                "terrain",
                "noise_penalty_spec",
                "supported",
                "Authored NoisePenaltySpec executed by WorldSession checks and reaction engine.",
            )
        elif enc.terrain.noise_penalty:
            add(
                f"encounters[{enc.id}].terrain.noise_penalty",
                "terrain",
                "noise_penalty",
                "stored_only",
                "Authored noise_penalty has no defined SRD 5.2 mechanic; disclosed as inert metadata (F4).",
            )
        if enc.leash:
            add(
                f"encounters[{enc.id}].leash",
                "encounter",
                f"leash:{enc.leash}",
                "stored_only",
                "Combat arenas are room-scoped; encounter leash is descriptive metadata.",
            )
        if enc.behaviour not in SUPPORTED_BEHAVIOURS:
            add(
                f"encounters[{enc.id}].behaviour",
                "encounter",
                f"behaviour:{enc.behaviour}",
                "stored_only",
                f"Behaviour '{enc.behaviour}' falls back to default chase AI policy.",
            )
        for idx, spec in enumerate(enc.combatants):
            if spec.srd_ref:
                if spec.srd_ref in SRD_CREATURE_KIND:
                    add(
                        f"encounters[{enc.id}].combatants[{idx}].srd_ref",
                        "srd_ref",
                        spec.srd_ref,
                        "supported",
                        f"SRD creature reference '{spec.srd_ref}' resolves to '{SRD_CREATURE_KIND[spec.srd_ref]}'.",
                    )
                else:
                    add(
                        f"encounters[{enc.id}].combatants[{idx}].srd_ref",
                        "srd_ref",
                        spec.srd_ref,
                        "unsupported",
                        f"Unresolved SRD creature reference '{spec.srd_ref}'.",
                    )
        for stat_ref, stats in enc.stats.items():
            if stats.morale:
                add(
                    f"encounters[{enc.id}].stats[{stat_ref}].morale",
                    "encounter",
                    f"morale:{stats.morale}",
                    "stored_only",
                    "Creature morale note is descriptive; surrender uses encounter.surrender.",
                )
            for ab in stats.abilities:
                if ab.id in SUPPORTED_CREATURE_ABILITIES:
                    add(
                        f"encounters[{enc.id}].stats[{stat_ref}].abilities[{ab.id}]",
                        "creature_ability",
                        ab.id,
                        "supported",
                        f"Creature ability '{ab.id}' has a dedicated combat resolver.",
                    )
                else:
                    add(
                        f"encounters[{enc.id}].stats[{stat_ref}].abilities[{ab.id}]",
                        "creature_ability",
                        ab.id,
                        "unsupported",
                        f"Creature ability '{ab.id}' has no registered combat resolver.",
                    )
        for res in enc.resolutions:
            if res.method in {"combat", "dialogue", "item"}:
                add(
                    f"encounters[{enc.id}].resolutions[{res.id}]",
                    "encounter",
                    f"resolution:{res.method}",
                    "supported",
                    f"Encounter resolution method '{res.method}' is supported.",
                )
            else:
                add(
                    f"encounters[{enc.id}].resolutions[{res.id}]",
                    "encounter",
                    f"resolution:{res.method}",
                    "unsupported",
                    f"Encounter resolution method '{res.method}' has no generic encounter resolver.",
                )
            if res.effects:
                audit_effects(f"encounters[{enc.id}].resolutions[{res.id}].effects", res.effects)

    for obs in ir.obstacles:
        note_meta(f"obstacles[{obs.id}].metadata", obs.metadata)
        audit_effects(f"obstacles[{obs.id}].on_open", obs.on_open)
        for sol in obs.solutions:
            sol_path = f"obstacles[{obs.id}].solutions[{sol.id}]"
            if sol.requires is not None:
                audit_condition(f"{sol_path}.requires", sol.requires)
            if sol.method == "attribute_check":
                if sol.check is not None:
                    add(sol_path, "check", f"attribute_check:{sol.check}", "supported", "Raw ability check executed by WorldSession.")
                else:
                    add(sol_path, "check", "attribute_check:unspecified", "unsupported", "attribute_check solution requires an explicit 'check' ability.")
            elif sol.method == "skill_check":
                if sol.skill:
                    add(sol_path, "check", f"skill_check:{sol.skill}", "supported", "Skill check executed by WorldSession.")
                else:
                    add(sol_path, "check", "skill_check:unspecified", "unsupported", "skill_check solution requires an explicit 'skill' name.")
            else:
                add(sol_path, "check", f"method:{sol.method}", "supported", f"Obstacle method '{sol.method}' is supported.")
            if sol.cost is not None:
                if sol.cost.clock_halfdays > 0:
                    add(f"{sol_path}.cost", "cost", "clock_halfdays", "supported", "Clock half-day cost applied on open.")
                if sol.cost.currency > 0:
                    add(f"{sol_path}.cost", "cost", "currency", "supported", "Currency cost applied on open.")
                if sol.cost.consume_item or sol.cost.consume_item_type:
                    add(f"{sol_path}.cost", "cost", "consume_item", "supported", "Item consumption cost applied on open.")
            if sol.failure_effect is not None:
                audit_effects(f"{sol_path}.failure_effect", [sol.failure_effect])

    for container in ir.containers:
        note_meta(f"containers[{container.id}].metadata", container.metadata)
        if container.trap_spec is not None:
            add(
                f"containers[{container.id}].trap_spec",
                "trap",
                container.trap_spec.kind,
                "supported",
                f"Typed SRD trap '{container.trap_spec.kind}' executed by TypedTrapsWorld.",
            )

    for trap in ir.traps:
        add(
            f"traps[{trap.id}]",
            "trap",
            trap.kind,
            "supported",
            f"Typed SRD trap '{trap.kind}' executed by TypedTrapsWorld.",
        )

    for item in ir.items:
        note_meta(f"items[{item.id}].metadata", item.metadata)
        if item.srd_ref:
            if item.srd_ref in SRD_ITEMS:
                add(
                    f"items[{item.id}].srd_ref",
                    "srd_ref",
                    item.srd_ref,
                    "supported",
                    f"SRD item reference '{item.srd_ref}' is registered.",
                )
            else:
                add(
                    f"items[{item.id}].srd_ref",
                    "srd_ref",
                    item.srd_ref,
                    "unsupported",
                    f"Unresolved SRD item reference '{item.srd_ref}'.",
                )
        if item.mechanical_effect is not None:
            add(
                f"items[{item.id}].mechanical_effect",
                "item",
                str(item.mechanical_effect),
                "unsupported",
                "Arbitrary item mechanical_effect is not executed; use a registered srd_ref or typed ability.",
            )

    for thing in ir.interactables:
        note_meta(f"interactables[{thing.id}].metadata", thing.metadata)
        if thing.requires is not None:
            audit_condition(f"interactables[{thing.id}].requires", thing.requires)
        audit_effects(f"interactables[{thing.id}].on_use", thing.on_use)
        if thing.socket_fits:
            add(
                f"interactables[{thing.id}].socket_fits",
                "interactable",
                f"socket_fits:{thing.socket_fits}",
                "stored_only",
                "Interactable socket_fits is descriptive metadata unless wired via requires_item/on_use.",
            )

    if ir.clock is not None:
        for idx, trig in enumerate(ir.clock.advances_on):
            add(
                f"clock.advances_on[{idx}]",
                "clock",
                trig.kind,
                "stored_only",
                "Clock advancement triggers are currently driven by travel/rest/obstacle costs.",
            )
        for idx, threshold in enumerate(ir.clock.thresholds):
            if threshold.effect is not None:
                audit_effects(f"clock.thresholds[{idx}].effect", [threshold.effect])

    for clue in ir.clues:
        note_meta(f"clues[{clue.id}].metadata", clue.metadata)
        if clue.requires_knowledge_to_interpret or clue.interpreters:
            add(
                f"clues[{clue.id}].interpretation",
                "clue",
                "clue_interpretation",
                "stored_only",
                "Clue interpreter metadata is stored-only until W3 data-driven interpretation.",
            )

    for gate in ir.gates:
        audit_effects(f"gates[{gate.id}].on_satisfied", gate.on_satisfied)

    for service in ir.services:
        if service.effect in {"restore_hp", "long_rest", "short_rest"}:
            add(
                f"services[{service.id}]",
                "service",
                service.effect,
                "supported",
                f"Service effect '{service.effect}' is executed by WorldSession.",
            )
        elif service.effect == "buy_repair":
            add(
                f"services[{service.id}]",
                "service",
                "buy_repair",
                "stored_only",
                "Smith buy_repair service logs availability only; no shop/repair transaction is implemented in WorldSession.",
            )
        elif service.effect is not None:
            add(
                f"services[{service.id}]",
                "service",
                service.effect,
                "unsupported",
                f"Service effect '{service.effect}' is not implemented.",
            )

    for outcome in ir.outcomes:
        note_meta(f"outcomes[{outcome.id}].metadata", outcome.metadata)
        for idx, cond in enumerate(outcome.requires):
            audit_condition(f"outcomes[{outcome.id}].requires[{idx}]", cond)
        if outcome.effects:
            audit_effects(f"outcomes[{outcome.id}].effects", outcome.effects)

    for mech in ir.condition_mechanics:
        add(
            f"condition_mechanics[{mech.id}]",
            "condition_mechanic",
            f"condition_mechanic:{mech.id}",
            "supported",
            f"Authored condition mechanic '{mech.id}' executed by WorldSession and combat arena.",
        )

    for rule in ir.reactions:
        note_meta(f"reactions[{rule.id}].metadata", rule.metadata)
        add(
            f"reactions[{rule.id}]",
            "reaction",
            f"reaction:{rule.trigger}",
            "supported",
            f"Authored NPC/guard reaction rule '{rule.id}' ({rule.trigger}) executed by W4ReactionsWorld.",
        )
        if rule.requires is not None:
            audit_condition(f"reactions[{rule.id}].requires", rule.requires)
        if rule.on_detected.effects:
            audit_effects(f"reactions[{rule.id}].on_detected.effects", rule.on_detected.effects)
        if rule.on_undetected is not None and rule.on_undetected.effects:
            audit_effects(f"reactions[{rule.id}].on_undetected.effects", rule.on_undetected.effects)

    return ExecutableContractReport(
        adventure_id=ir.adventure.id,
        findings=findings,
        metadata_paths=metadata_paths,
    )
