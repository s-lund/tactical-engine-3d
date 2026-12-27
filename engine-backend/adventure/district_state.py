"""Runtime-only types beside the frozen candidate v1 contract.

In-memory ownership and presentation; not a campaign disk-save schema. See
docs/adventures/blackmarsh/BM05B_RUNTIME.md and NOTICE for reused SRD material.
"""
from __future__ import annotations

from typing import Annotated, Literal
from pydantic import Field
from models import CharacterRecord, Unit
from adventure.candidate import Condition, TextRef
from adventure.district_checks import Pending
from adventure.district_record_base import Model, Roll
from adventure.botanical_state import (AuthoredSpanState, AuthoredObjectState,
                                      MonsterWebState, WebContactCell)


class Source(Model):
    status: Literal["hidden", "available", "carried", "consumed"]
    carrier: str | None = None


class Cache(Model):
    attempted: bool = False
    revealed: bool = False
    rolls: list[Roll] = Field(default_factory=list)
    item: str | None = None
    collected: bool = False


class TrapState(Model):
    """v2 trap (BM12): best discovery kept across repeatable searches."""
    status: Literal["armed", "disarmed", "inert"] = "armed"
    found: list[str] = Field(default_factory=list)
    best_total: int | None = None
    searches: int = 0
    triggers: int = 0


class ContainerState(Model):
    """v2 locked container (BM12); contents are taken once, all together."""
    status: Literal["locked", "open"] = "locked"
    opened_by: Literal["pick", "force", "key", "damage", "spell"] | None = None
    taken: bool = False


class Party(Model):
    records: dict[str, CharacterRecord]
    units: dict[str, Unit]
    currency_gp: int = Field(default=0, ge=0)
    xp_remainder: int = Field(default=0, ge=0)


class State6(Model):
    instance_id: str
    package_id: str
    revision: int = 0
    location: str
    party: Party
    mode: Literal["explore", "combat", "defeated"] = "explore"
    quests: dict[str, str]
    flags: dict[str, bool]
    facts: set[str] = Field(default_factory=set)
    # Campaign-owned typed facts (BM11); each is written only by its declaring package.
    campaign_facts: set[str] = Field(default_factory=set)
    used_actions: set[str] = Field(default_factory=set)
    attempts: dict[str, Roll] = Field(default_factory=dict)
    sources: dict[str, Source] = Field(default_factory=dict)
    caches: dict[str, Cache] = Field(default_factory=dict)
    traps: dict[str, TrapState] = Field(default_factory=dict)
    containers: dict[str, ContainerState] = Field(default_factory=dict)
    authored_spans: dict[str, AuthoredSpanState] = Field(default_factory=dict)
    authored_objects: dict[str, AuthoredObjectState] = Field(default_factory=dict)
    monster_webs: dict[str, MonsterWebState] = Field(default_factory=dict)
    web_aftermath_positions: dict[str, WebContactCell] = Field(default_factory=dict)
    encounters: dict[str, Literal["unresolved", "peaceful", "combat", "departed"]]
    actor_outcomes: dict[str, Literal["alive", "dead", "unconscious", "departed"]]
    claimed_rewards: dict[str, str] = Field(default_factory=dict)
    salvage: dict[str, dict[str, int]] = Field(default_factory=dict)
    active_encounter: str | None = None
    elapsed_rounds: int = 0
    last_rest_round: int | None = None
    short_rest_heroes: list[str] = Field(default_factory=list)
    known_locations: set[str] = Field(default_factory=set)
    visited_locations: set[str] = Field(default_factory=set)
    dialogue_actor: str | None = None
    open_document: str | None = None
    messages: list[TextRef] = Field(default_factory=list)


from game_c5_revivify import NativeCorpseStamp, matches_stamp
from pydantic import model_validator

class State7(State6):
    native_corpse_stamps: dict[str, NativeCorpseStamp] = Field(default_factory=dict)

    @model_validator(mode='after')
    def native_corpses(self):
        events = set()
        for uid, stamp in self.native_corpse_stamps.items():
            unit, record = self.party.units.get(uid), self.party.records.get(uid)
            if (unit is None or record is None or not matches_stamp(stamp, unit, record)
                    or uid != stamp.unit_id or stamp.death_round > self.elapsed_rounds
                    or stamp.death_event_id in events):
                raise ValueError('invalid_native_corpse_provenance')
            events.add(stamp.death_event_id)
        return self

from adventure.botanical_scene_positions import ScenePositionReceipt, NativeSceneReceipt
from adventure.k1_factions import FactionLedgerState
from adventure.k3_travel import TravelLedgerState

class State8(State7):
    scene_positions: dict[str, ScenePositionReceipt] = Field(default_factory=dict)
    native_scene_receipts: dict[str, NativeSceneReceipt] = Field(default_factory=dict)

class State9(State8):
    k1_factions: FactionLedgerState = Field(default_factory=FactionLedgerState)
    k3_travel: TravelLedgerState = Field(default_factory=TravelLedgerState)

State = State9

class Dismiss(Model):
    kind: Literal["dismiss"]


class ReturnRoot(Model):
    kind: Literal["return_root"]


class OpenDocument(Model):
    kind: Literal["document"]
    document: str


Navigation = Annotated[Dismiss | ReturnRoot | OpenDocument, Field(discriminator="kind")]


class Objective(Model):
    id: str
    text: TextRef
    done: Condition


class Bindings(Model):
    """Reviewed integration data, never inferred from action labels or prose."""
    navigation: dict[str, Navigation] = Field(default_factory=dict)
    objectives: dict[str, list[Objective]] = Field(default_factory=dict)
    quest_visibility: dict[str, Condition] = Field(default_factory=dict)


class Text(Model):
    id: str
    text: str


class Choice(Model):
    id: str
    label: Text
    confirmation: Text | None = None
    hero_required: bool = False
    room_map: bool = False


class Exit(Model):
    id: str
    destination: str
    label: Text
    duration_rounds: int
    confirmation: Text | None = None  # v2: a found, armed trap on this crossing.
    blocked_reason: str | None = None


class ShopOffer(Model):
    id: str
    item: str
    name: str
    qty: int
    quality: str | None = None
    price_gp: int


class ShopSale(Model):
    hero: str
    item: str
    name: str
    quality: str | None = None
    price_gp: int
    available: int


class ShopView(Model):
    id: str
    offers: list[ShopOffer]
    sales: list[ShopSale]


class ObjectiveView(Model):
    id: str
    text: Text
    done: bool


class QuestView(Model):
    id: str
    title: Text
    objective: Text
    status: str
    terminal: bool
    progress: list[ObjectiveView]


class DocumentView(Model):
    id: str
    text: Text


class ContainerView(Model):
    id: str
    name: Text
    gp: int
    items: list[str]


class View(Model):
    revision: int
    mode: str
    location: str
    name: Text
    description: Text
    paragraphs: list[Text]
    speakers: list[str]
    actions: list[Choice]
    exits: list[Exit]
    quests: list[QuestView]
    messages: list[Text]
    dialogue_actor: str | None
    document: Text | None
    documents: list[DocumentView] = Field(default_factory=list)
    containers: list[ContainerView] = Field(default_factory=list)
    currency_gp: int
    elapsed_rounds: int
    pending_check: Pending | None = None
    accept_defeat: Choice | None = None
    shop: ShopView | None = None
