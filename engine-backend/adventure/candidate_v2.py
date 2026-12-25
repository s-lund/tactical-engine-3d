"""Strict authoring IR v2: districts that join an existing campaign.

BM11 added typed cross-package extensions and campaign-owned facts. BM12 adds
typed traps, locked containers with previewed noise, shops, item services,
party-level conditions, rest profiles without a Long Rest, noise-started
encounters and the Accept defeat concession. The frozen v1 contract
(adventure/candidate.py, candidate_validation.py) stays byte-identical; v2
reuses its unchanged atomic models by subclassing, so a v1 consumer can never
mistake v2 for v1 (different schema_version/profile). Validation is not a claim
of runtime support. See docs/adventure-candidates-v2.md and NOTICE.
"""
from __future__ import annotations

from typing import Annotated, Literal

from pydantic import Field

from adventure import candidate as v1
from adventure.candidate import (Always, Attempted, CacheStatus, ConsumeSource, Digest, Entity,
                                 Evidence, Facts, Flag, Id, InputSource, InspectCache, Learn, Light,
                                 Nat, Positive, QuestStatus, Reward, RevealSource, SetFlag,
                                 SourceState, StartEncounter, Strict, TakeSource, Text, TextRef,
                                 Transition)

__all__ = [
    "Always", "Attempted", "CacheStatus", "ConsumeSource", "Digest", "Entity", "Evidence", "Facts",
    "Flag", "Id", "InputSource", "InspectCache", "Learn", "Light", "Nat", "Positive", "QuestStatus",
    "Reward", "RevealSource", "SetFlag", "SourceState", "StartEncounter", "Strict", "TakeSource",
    "Text", "TextRef", "Transition",
]

Ability = Literal["strength", "dexterity", "constitution", "intelligence", "wisdom", "charisma"]
DamageType = Literal["acid", "bludgeoning", "cold", "fire", "force", "lightning", "necrotic",
                     "piercing", "poison", "psychic", "radiant", "slashing", "thunder"]

# ---------------------------------------------------------------- conditions


class EncounterStatus(v1.EncounterStatus):
    """v2 adds `departed`: the actors neutralized the encounter by leaving."""
    state: Literal["unresolved", "peaceful", "combat", "departed"]


class CampaignFact(Strict):
    """Read a campaign-owned boolean fact (never set by prose)."""
    op: Literal["campaign_fact"]
    fact: Id
    value: bool


class PartyLevelBelow(Strict):
    """True when any living hero's class level is below `level` (read-only)."""
    op: Literal["party_level_below"]
    level: Annotated[int, Field(strict=True, ge=2, le=20)]


class TrapArmed(Strict):
    op: Literal["trap_armed"]
    trap: Id
    value: bool


class TrapFound(Strict):
    """A discovery tier of this trap has been found by any earlier search."""
    op: Literal["trap_found"]
    trap: Id
    tier: Id
    value: bool


class ContainerOpen(Strict):
    op: Literal["container_open"]
    container: Id
    value: bool


class ContainerTaken(Strict):
    op: Literal["container_taken"]
    container: Id
    value: bool


class All(v1.All):
    conditions: Annotated[list[Condition], Field(min_length=1)]


class AnyOf(v1.AnyOf):
    conditions: Annotated[list[Condition], Field(min_length=1)]


Condition = Annotated[Always | Flag | QuestStatus | Facts | SourceState | EncounterStatus | Light
                      | Attempted | CacheStatus | CampaignFact | PartyLevelBelow | TrapArmed
                      | TrapFound | ContainerOpen | ContainerTaken | All | AnyOf,
                      Field(discriminator="op")]
All.model_rebuild()
AnyOf.model_rebuild()

# ------------------------------------------------------------------- effects


class ResolveEncounter(v1.ResolveEncounter):
    method: Literal["peaceful", "combat", "departed"]


class SetCampaignFact(Strict):
    """Set a campaign fact declared by this package. Facts are never unset."""
    op: Literal["set_campaign_fact"]
    fact: Id


class SearchTrap(Strict):
    """Every eligible living hero searches; the best total is kept (repeatable)."""
    op: Literal["search_trap"]
    trap: Id


class DisarmTrap(Strict):
    """Use one of the trap's declared disarm methods (prerequisites are intrinsic)."""
    op: Literal["disarm_trap"]
    trap: Id
    method: Id


class PickLock(Strict):
    """Selected hero with the lock's tool makes its check; an armed lock trap
    triggers on the picker first. Repeatable."""
    op: Literal["pick_lock"]
    container: Id


class ForceContainer(Strict):
    """Open without a roll; its declared noise may start an encounter here."""
    op: Literal["force_container"]
    container: Id


class TakeContainer(Strict):
    """Take all contents at once: gp to the party, items to the selected hero."""
    op: Literal["take_container"]
    container: Id


class UseService(Strict):
    """Pay a service's price for one item delivered to the selected hero."""
    op: Literal["use_service"]
    service: Id


Effect = Annotated[SetFlag | Learn | Transition | Reward | RevealSource | TakeSource | ConsumeSource
                   | InspectCache | StartEncounter | ResolveEncounter | SetCampaignFact | SearchTrap
                   | DisarmTrap | PickLock | ForceContainer | TakeContainer | UseService,
                   Field(discriminator="op")]
# Effects that need a selected hero (presentation asks for one).
HERO_EFFECTS = (PickLock, TakeContainer, UseService)


class Message(v1.Message):
    when: Condition


class Result(v1.Result):
    effects: list[Effect] = Field(default_factory=list)
    messages: list[Message] = Field(default_factory=list)


class Fixed(v1.Fixed):
    result: Result


class SkillCheck(v1.SkillCheck):
    success: Result
    failure: Result


Resolution = Annotated[Fixed | SkillCheck, Field(discriminator="kind")]


class DisplayVariant(v1.DisplayVariant):
    when: Condition


class Display(v1.Display):
    variants: list[DisplayVariant] = Field(default_factory=list)

# -------------------------------------------------------------------- tables


class Rest(v1.Rest):
    """v2: `long_rest_gp: null` means this place allows no Long Rest."""
    long_rest_gp: Nat | None


class Location(v1.Location):
    description: Display
    rest: Rest | None = None


class Route(v1.Route):
    """`passage` is an on-foot edge between two sites (for example a stair)."""
    kind: Literal["local", "passage", "charter"]
    requires: Condition


class Encounter(v1.Encounter):
    """`noise_locations`: other own locations where a declared container noise
    may start this same encounter (same actors and deployment)."""
    noise_locations: list[Id] = Field(default_factory=list)


class Actor(v1.Actor):
    """v2: a non-speaking combatant may omit `name`; its arena name is then the
    creature name of its exact SRD stat block (for example "Skeleton")."""
    name: TextRef | None = None


class Action(v1.Action):
    requires: Condition
    resolution: Resolution


class Scene(v1.Scene):
    """v2: an extension scene may add choices to another package's dialogue with
    no paragraphs of its own. `on_talk` quest transitions apply atomically, at
    zero time, when the player starts talking to this scene's speaker while the
    scene's condition holds (for example unavailable -> offered)."""
    requires: Condition
    paragraphs: list[TextRef] = Field(default_factory=list)
    actions: list[Id] = Field(default_factory=list)
    on_talk: list[Transition] = Field(default_factory=list)


class Document(v1.Document):
    pass

# ------------------------------------------------------------ traps / devices


class SavingThrow(Strict):
    ability: Ability
    dc: Annotated[int, Field(strict=True, ge=1, le=30)]


class DamageRoll(Strict):
    dice: Positive
    die: Literal[4, 6, 8, 10, 12]
    damage_type: DamageType


class ConditionOnFailure(Strict):
    """An existing timed condition applied on a failed save (rounds; 600 = 1 hour)."""
    condition: Literal["poisoned"]
    duration_rounds: Positive


class RouteTrigger(Strict):
    """Crossing this route in either direction while armed."""
    kind: Literal["route"]
    route: Id


class LockTrigger(Strict):
    """Opening this container's lock improperly (picking) or failing to disarm."""
    kind: Literal["lock"]
    container: Id


Trigger = Annotated[RouteTrigger | LockTrigger, Field(discriminator="kind")]


class DiscoveryTier(Strict):
    id: Id
    minimum_total: Annotated[int, Field(strict=True, ge=1, le=40)]


class Discovery(Strict):
    """Wisdom (Perception) by every eligible living hero; best total kept."""
    skill: Literal["perception"]
    policy: Literal["each_eligible_living_hero_best_total_repeatable"]
    requires_light: bool
    tiers: Annotated[list[DiscoveryTier], Field(min_length=1)]


class ItemClassDisarm(Strict):
    """No roll: any eligible living hero carries an item of one of these classes."""
    id: Id
    method: Literal["carried_item_class"]
    requires_tier: Id
    classes: Annotated[list[Literal["slashing_weapon", "piercing_weapon", "thieves_tools"]],
                       Field(min_length=1)]


class ConsumeItemDisarm(Strict):
    """No roll: consume `quantity` of a carried item (for example one iron spike)."""
    id: Id
    method: Literal["consume_item"]
    requires_tier: Id
    item: Literal["iron_spikes"]
    quantity: Positive


class ToolCheckDisarm(Strict):
    """Selected hero carrying the tool makes the check; failure triggers the trap on them."""
    id: Id
    method: Literal["tool_check"]
    requires_tier: Id
    tool: Literal["thieves_tools"]
    ability: Literal["dexterity"]
    skill: Literal["sleight_of_hand"]
    dc: Annotated[int, Field(strict=True, ge=1, le=30)]
    failure: Literal["trigger_on_hero"]


Disarm = Annotated[ItemClassDisarm | ConsumeItemDisarm | ToolCheckDisarm, Field(discriminator="method")]


class TrapWarning(Strict):
    """Confirmation text shown before a triggering crossing, once `tier` is found."""
    tier: Id
    text: TextRef


class Trap(Entity):
    """A reviewed SRD 5.2 trap (Gameplay Toolbox → Traps); `srd_trap` must match
    the reviewed registry, including any declared exploration adaptation."""
    srd_trap: Literal["Fire-Casting Statue", "Poisoned Needle"]
    location: Id
    name: TextRef | None = None
    trigger: Trigger
    targets: Literal["all_living_heroes", "triggering_hero"]
    save: SavingThrow
    damage: DamageRoll
    on_success: Literal["half_damage"]
    condition: ConditionOnFailure | None = None
    reset: Literal["rearm", "inert_after_trigger"]
    discovery: Discovery
    disarm: Annotated[list[Disarm], Field(min_length=1)]
    warning: TrapWarning | None = None
    trigger_message: TextRef
    adaptation: Text | None = None


class Lock(Strict):
    """Equipment → Lock: Thieves' Tools, DC 15 Dexterity (Sleight of Hand)."""
    tool: Literal["thieves_tools"]
    ability: Literal["dexterity"]
    skill: Literal["sleight_of_hand"]
    dc: Annotated[int, Field(strict=True, ge=1, le=30)]


class Noise(Strict):
    """Forcing makes noise: if `encounter` is unresolved it starts here, after a
    whole precombat checkpoint taken before the forcing commit. The engine
    requires confirming `warning` only while that encounter is unresolved."""
    encounter: Id
    warning: TextRef


class Force(Strict):
    method: Literal["no_roll"]
    noise: Noise | None = None
    adaptation: Text


class Contents(Strict):
    gp: Nat
    items: list[Literal["potion_of_healing"]] = Field(default_factory=list)


class Container(Entity):
    """`granted_on_open`: gp to the party and items to the opener (or the first
    eligible hero with room) in the same commit that opens it; opening is
    refused when nobody can carry the items. `take_action` leaves them inside
    until a take_container effect collects them."""
    location: Id
    name: TextRef
    lock: Lock
    trap: Id | None = None
    requires_light: bool
    force: Force
    contents: Contents
    contents_policy: Literal["granted_on_open", "take_action"]


class ShopStock(Strict):
    """An engine item kind, or a declared bundle (`iron_spikes_10`, `torches_5`)
    with its reviewed name. Prices come from the SRD table, never the package."""
    item: Id
    name: TextRef | None = None


class Shop(Entity):
    location: Id
    keeper: Id
    markup_percent: Annotated[int, Field(strict=True, ge=100, le=300)]
    rounding: Literal["ceil_whole_gp"]
    quality: Literal["dax"] | None = None
    stock: Annotated[list[ShopStock], Field(min_length=1)]
    stock_policy: Literal["unlimited"]
    buys: Literal["srd_half_cost_floor_whole_gp"] | None = None


class Service(Entity):
    """Gold for one item, gated by the action that uses it (at this location)."""
    location: Id
    item: Literal["potion_of_healing"]
    price_gp: Positive
    stock_policy: Literal["unlimited"]


class AcceptDefeat(Strict):
    """Combat concession offered in this package's encounters only while no party
    member has HP above 0; it restores the existing precombat checkpoint."""
    label: TextRef
    confirmation: TextRef

# --------------------------------------------------------------- extensions


class CampaignFactDefinition(Entity):
    """Campaign-owned boolean fact. The declaring package is its only writer."""
    type: Literal["boolean"]


class ImportedLocation(Strict):
    """`name` is the owner's reviewed label, reusable only as a route exit label."""
    id: Id
    site: Id
    name: TextRef


class ImportedActor(Strict):
    id: Id
    location: Id


class ImportedQuest(Strict):
    """Read-only quest dependency; `states` are the statuses this package reads."""
    id: Id
    states: Annotated[list[Id], Field(min_length=1)]


class Extension(Strict):
    """Typed read/attach points in an earlier pinned package of the same campaign.

    Locations may receive routes (one endpoint must be this package's own),
    actions, scenes and services. Actors may speak in this package's
    scenes/actions. Quests and campaign facts are read-only. Nothing here
    permits a write.
    """
    package: Id
    package_version: Positive
    sites: list[Id] = Field(default_factory=list)
    locations: list[ImportedLocation] = Field(default_factory=list)
    actors: list[ImportedActor] = Field(default_factory=list)
    quests: list[ImportedQuest] = Field(default_factory=list)
    campaign_facts: list[Id] = Field(default_factory=list)


class Candidate(Strict):
    format: Literal["adventure-candidate"]
    schema_version: Literal[2]
    profile: Literal["authored-district-v2"]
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
    extends: list[Extension] = Field(default_factory=list)
    campaign_facts: list[CampaignFactDefinition] = Field(default_factory=list)
    accept_defeat: AcceptDefeat | None = None
    sites: list[v1.Site] = Field(default_factory=list)
    locations: Annotated[list[Location], Field(min_length=1)]
    routes: list[Route]
    actors: list[Actor]
    quests: list[v1.Quest] = Field(default_factory=list)
    flags: list[v1.FlagDefinition] = Field(default_factory=list)
    facts: list[v1.Fact] = Field(default_factory=list)
    items: list[v1.Item] = Field(default_factory=list)
    item_sources: list[v1.ItemSource] = Field(default_factory=list)
    caches: list[v1.Cache] = Field(default_factory=list)
    rewards: list[v1.RewardEvent] = Field(default_factory=list)
    encounters: list[Encounter] = Field(default_factory=list)
    traps: list[Trap] = Field(default_factory=list)
    containers: list[Container] = Field(default_factory=list)
    shops: list[Shop] = Field(default_factory=list)
    services: list[Service] = Field(default_factory=list)
    actions: Annotated[list[Action], Field(min_length=1)]
    scenes: list[Scene] = Field(default_factory=list)
    obstacles: list[v1.Obstacle] = Field(default_factory=list)
    documents: list[Document] = Field(default_factory=list)
    assets: list[v1.AssetRequest] = Field(default_factory=list)


def load_candidate_v2(path, *, text_root=None) -> Candidate:
    """Load strict v2 authoring IR and validate it standalone; never start gameplay."""
    from pathlib import Path
    from adventure.candidate_v2_validation import validate_candidate_v2
    from adventure.text_assets import TEXT_ROOT, load_catalog, read_yaml

    ir = Candidate.model_validate(read_yaml(Path(path)))
    catalog = load_catalog(ir.text_catalog, text_root if text_root is not None else TEXT_ROOT)
    validate_candidate_v2(ir, catalog)
    return ir
