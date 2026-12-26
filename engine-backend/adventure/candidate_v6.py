"""Strict botanical authoring v6; validation does not certify playable support.

G1 bm25c-g1-v1 and SRD_CC_v5.2.pdf: Awakened Tree p257, Giant Spider
pp350–351, Creature Size/Space p16, Rope p99, Spikes p100, Long Jump
pp184–185, Breaking Objects pp177–178. See NOTICE and the v6 guide.
Frozen candidate versions 1–5 are reused without mutation.
"""
from __future__ import annotations

from typing import Annotated, Literal

from pydantic import Field, model_validator

from adventure import candidate as v1
from adventure import candidate_v2 as v2
from adventure import candidate_v3 as v3
from adventure import candidate_v4 as v4
from adventure import candidate_v5 as v5


class ConfirmedPartyLevel(v1.Strict):
    """Actual supported Units, records and committed choices; never XP alone."""
    op: Literal['confirmed_party_level']
    level: Literal[5]


class SpanPhase(v1.Strict):
    op: Literal['span_phase']
    span: v1.Id
    phase: Literal['prepared', 'needs_preparation', 'repaired']


class All(v1.All):
    conditions: Annotated[list[Condition], Field(min_length=1)]


class AnyOf(v1.AnyOf):
    conditions: Annotated[list[Condition], Field(min_length=1)]


Condition = Annotated[v1.Always | v1.Flag | v1.QuestStatus | v1.Facts | v1.SourceState
    | v2.EncounterStatus | v1.Light | v1.Attempted | v1.CacheStatus | v2.CampaignFact
    | v2.PartyLevelBelow | v2.TrapArmed | v2.TrapFound | v2.ContainerOpen
    | v2.ContainerTaken | ConfirmedPartyLevel | SpanPhase | All | AnyOf,
    Field(discriminator='op')]
All.model_rebuild()
AnyOf.model_rebuild()


class Message(v3.Message):
    when: Condition | v3.TrapStatus


class Result(v3.Result):
    messages: list[Message] = Field(default_factory=list)


class Fixed(v3.Fixed):
    result: Result


class SkillCheck(v3.SkillCheck):
    success: Result
    failure: Result


class SelectedHero(v1.Strict):
    hero: Literal['selected_living_hero']


class PurchasePersonalSupply(SelectedHero):
    op: Literal['purchase_personal_supply']
    supply: v1.Id


class ScoutSpan(SelectedHero):
    op: Literal['scout_span']
    span: v1.Id
    jump_mode: Literal['running', 'standing']


class AttemptRepair(SelectedHero):
    op: Literal['attempt_repair']
    span: v1.Id


class PrepareRepairRetry(SelectedHero):
    op: Literal['prepare_repair_retry']
    span: v1.Id


class SurveyDetour(v1.Strict):
    op: Literal['survey_detour']
    span: v1.Id


class UnlockContainer(SelectedHero):
    op: Literal['unlock_container']
    container: v1.Id
    key_source: v1.Id


class DamageAuthoredObject(SelectedHero):
    op: Literal['damage_authored_object']
    object: v1.Id


class FreeRetainedWeb(SelectedHero):
    op: Literal['free_retained_web']
    encounter: v1.Id


class ApproachRetainedWeb(SelectedHero):
    op: Literal['approach_retained_web']
    encounter: v1.Id


Operation = Annotated[PurchasePersonalSupply | ScoutSpan | AttemptRepair | PrepareRepairRetry
    | SurveyDetour | UnlockContainer | DamageAuthoredObject | FreeRetainedWeb | ApproachRetainedWeb,
    Field(discriminator='op')]


class HeroOperation(v1.Strict):
    """The bound handler publishes one outcome only after the actual operation settles."""
    kind: Literal['hero_operation']
    operation: Operation
    success: Result
    failure: Result


class HeldWeapon(v1.Strict):
    kind: Literal['held_weapon']
    attack_id: v1.Id | None  # None explicitly requests the actual primary profile.


class UnarmedStrike(v1.Strict):
    kind: Literal['unarmed']


class ObjectSpell(v1.Strict):
    kind: Literal['spell']
    ability_id: v1.Id
    slot_level: Literal[0, 1, 2, 3]


AttackChoice = Annotated[HeldWeapon | UnarmedStrike | ObjectSpell, Field(discriminator='kind')]


class Cell(v1.Strict):
    x: v1.Nat
    y: v1.Nat


class HeroOperationIntent(v1.Strict):
    """Server intent arguments; never stored as author-declared game state."""
    hero_id: v1.Text | None = None  # Real CharacterRecord IDs may be UUIDs.
    object_id: v1.Id | None = None  # Actual retained Web ID, not an authored phantom.
    attack: AttackChoice | None = None
    path: list[Cell] | None = None  # Exact offered approach route; never silently rerouted.
    transaction_id: v1.Text | None = None  # Continuation binds the existing backend replay.


class OperationSettlement(v1.Strict):
    transaction_id: v1.Text
    completed: bool
    succeeded: bool | None

    @model_validator(mode='after')
    def outcome_only_after_completion(self):
        if self.completed != (self.succeeded is not None):
            raise ValueError('Only a completed operation may publish an outcome.')
        return self


class DisplayVariant(v2.DisplayVariant):
    when: Condition


class Display(v2.Display):
    variants: list[DisplayVariant] = Field(default_factory=list)


class Rest(v5.Rest):
    requires: Condition | None = None


class Location(v5.Location):
    description: Display
    rest: Rest | None = None


class Route(v2.Route):
    requires: Condition


class Action(v4.Action):
    requires: Condition
    resolution: Annotated[Fixed | SkillCheck | HeroOperation, Field(discriminator='kind')]


class Scene(v4.Scene):
    requires: Condition


class Document(v3.Document):
    available_when: Condition


class ItemSource(v3.ItemSource):
    visible_when: Condition


class ImportedDescription(v5.ImportedDescription):
    variants: Annotated[list[DisplayVariant], Field(min_length=1)]


class PersonalSupply(v1.Entity):
    location: v1.Id
    item: Literal['rope']
    price_gp: Literal[1]
    quantity: Literal[1]
    weight_lb: Literal[5]


class AuthoredSpan(v1.Entity):
    endpoints: Annotated[list[v1.Id], Field(min_length=2, max_length=2)]
    detour_locations: Annotated[list[v1.Id], Field(min_length=2, max_length=2)]
    gap_feet: Literal[5]
    runup_feet: Literal[10]
    drop_feet: Literal[2]
    scout_rounds: Literal[20]
    repair_rounds: Literal[100]
    preparation_rounds: Literal[100]
    detour_rounds: Literal[100]
    repair_dc: Literal[10]
    repair_ability: Literal['dexterity']
    repair_skill: Literal['sleight_of_hand']
    rope_item: Literal['rope']
    spikes_item: Literal['iron_spikes']
    spikes_consumed: Literal[2]
    initial_phase: Literal['prepared']


class AuthoredObject(v1.Entity):
    location: v1.Id
    container: v1.Id
    key_item: v1.Id
    key_source: v1.Id
    noise_encounter: v1.Id
    material: Literal['wood']
    armor_class: Literal[15]
    hp_max: Literal[10]
    immunities: Annotated[list[Literal['poison', 'psychic']], Field(min_length=2, max_length=2)]
    unlock_rounds: Literal[10]


class Surface(v1.Strict):
    x: v1.Nat
    y: v1.Nat
    height_feet: Literal[0, 10]


class ClimbLink(v1.Strict):
    id: v1.Id
    footprint: Literal[1, 2]
    start: Cell
    end: Cell
    swept_columns: Annotated[list[v1.Nat], Field(min_length=1)]
    vertical_feet: Literal[10]
    horizontal_feet: Literal[5, 10]
    normal_cost_feet: Literal[25, 30]
    climb_cost_feet: Literal[15, 20]
    bidirectional: Literal[True]


class ArenaGeometry(v1.Strict):
    """Bounded stand surfaces, not general volumetric flight or ceiling traversal."""
    profile: Literal['uniform-stand-surfaces-v1']
    surfaces: Annotated[list[Surface], Field(min_length=1)]
    blocked_cells: list[Cell]
    ceiling_feet: Literal[20] | None
    climb_links: list[ClimbLink]


class Combatant(v1.Combatant):
    second_language: v1.Id | None = None


class Encounter(v2.Encounter):
    combatants: Annotated[list[Combatant], Field(min_length=1)]
    geometry: ArenaGeometry


class Candidate(v5.Candidate):
    schema_version: Literal[6]
    profile: Literal['authored-district-v6']
    entry_level: Annotated[int, Field(strict=True, ge=1, le=5)]
    locations: Annotated[list[Location], Field(min_length=1)]
    routes: list[Route]
    encounters: list[Encounter] = Field(default_factory=list)
    actions: Annotated[list[Action], Field(min_length=1)]
    scenes: list[Scene] = Field(default_factory=list)
    documents: list[Document] = Field(default_factory=list)
    item_sources: list[ItemSource] = Field(default_factory=list)
    imported_descriptions: list[ImportedDescription] = Field(default_factory=list)
    personal_supplies: list[PersonalSupply] = Field(default_factory=list)
    authored_spans: list[AuthoredSpan] = Field(default_factory=list)
    authored_objects: list[AuthoredObject] = Field(default_factory=list)


def load_candidate_v6(path, *, text_root=None, operation_handlers=None, runtime_admission=None) -> Candidate:
    """Load and validate, refusing unbound new operations before runtime admission."""
    from pathlib import Path
    from adventure.candidate_v6_validation import validate_candidate_v6, admit_candidate_v6
    from adventure.text_assets import TEXT_ROOT
    from adventure.loader import read_yaml_fast as read_yaml, load_supplemented_fast as load_supplemented
    ir = Candidate.model_validate(read_yaml(Path(path)))
    catalog = load_supplemented(ir.text_catalog, ir.text_supplements,
                               text_root if text_root is not None else TEXT_ROOT)
    validate_candidate_v6(ir, catalog)
    admit_candidate_v6(ir, operation_handlers=operation_handlers, runtime_admission=runtime_admission)
    return ir
