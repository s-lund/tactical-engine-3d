"""Strict player API for district campaigns; never exposes persistence records."""
from typing import Annotated, Any, Literal
from pydantic import ConfigDict, Field, StrictBool, field_validator, model_validator
from models import (CharacterRecord, Unit, EquippedGear, GameAction, GameState,
                    LevelUpAction, SpellChoicesAction, LevelUpView, SpellChoiceView)
from adventure.district_state import ShopView, View
from adventure.district_presentation import MapView, SceneView
from fast_copy import FastCopyModel


class Strict(FastCopyModel):
    model_config = ConfigDict(extra='forbid')


class Execute(Strict):
    type: Literal['execute']
    action: str
    hero: str | None = None
    confirmed: bool = False


class Travel(Strict):
    type: Literal['travel']
    route: str
    confirmed: bool = False  # Required when the exit shows a trap warning.


class Talk(Strict):
    type: Literal['talk']
    actor: str


class Simple(Strict):
    type: Literal['close_document', 'finish_rest', 'cancel', 'recover']


class TransferSource(Strict):
    type: Literal['transfer_source']
    source: str
    hero: str


class LeaveSource(Strict):
    type: Literal['leave_source']
    source: str


class CollectCache(Strict):
    type: Literal['collect_cache']
    cache: str
    hero: str | None = None


class CollectContainer(Strict):
    type: Literal['collect_container']
    container: str
    hero: str


class ReadDocument(Strict):
    type: Literal['read_document']
    document: str


class StudyDocument(Strict):
    type: Literal['study_document']
    document: str
    hero: str


class Light(Strict):
    type: Literal['light']
    operation: Literal['ignite', 'snuff', 'hood', 'unpack']
    hero: str
    item: str


class Rest(Strict):
    type: Literal['rest']
    kind: Literal['short', 'long']


class Salvage(Strict):
    type: Literal['collect_salvage']
    encounter: str
    item: str
    hero: str | None = None


class HitDie(Strict):
    type: Literal['hit_die']
    hero: str


class Arcane(Strict):
    type: Literal['arcane_rest']
    hero: str
    first: Annotated[int, Field(strict=True, ge=0, le=4)]
    second: Annotated[int, Field(strict=True, ge=0, le=3)]
    third: Annotated[int, Field(strict=True, ge=0, le=3)] = 0
    fourth: Annotated[int, Field(strict=True, ge=0, le=3)] = 0
    fifth: Annotated[int, Field(strict=True, ge=0, le=3)] = 0


class SorcerousRestoration(Strict):
    """Sorcerous Restoration p66, rules/SRD_CC_v5.2.pdf; see NOTICE."""
    type: Literal['sorcerous_restoration']
    hero: str
    amount: Annotated[int, Field(strict=True, ge=1, le=10)]


class Heal(Strict):
    """BM18 / TKT-62 exploration healing (Spells; Equipment; Magic Items Potions of Healing, rules/SRD_CC_v5.2.1.pdf)."""
    type: Literal['heal']
    hero: str
    ability: Literal[
        'healing_word',
        'cure_wounds',
        'potion_healing',
        'potion_greater_healing',
        'potion_superior_healing',
        'potion_supreme_healing',
    ]
    target: str
    slot_level: Literal[1, 2, 3, 4, 5, 6, 7, 8, 9] | None = None

    @field_validator('slot_level', mode='before')
    @classmethod
    def _exact_slot_level(cls, value):
        if value is not None and type(value) is not int:
            raise ValueError('Choose a represented spell slot level from 1 to 9.')
        return value


class UtilitySpell(Strict):
    """W4 exploration utility and ritual spells for district campaigns (SRD 5.2)."""
    type: Literal['utility_spell']
    hero: str
    spell: str
    mode: str = 'slot'
    target: str | None = None
    confirmed: bool = False


class Equip(Strict):
    type: Literal['equip']
    hero: str
    slot: str
    item: str | None
    preset: Literal[0, 1] = 0


class Transfer(Strict):
    type: Literal['transfer_gear']
    sender: str
    recipient: str
    item: str
    quality: Literal['dax'] | None = None


class Buy(Strict):
    type: Literal['buy']
    shop: str
    offer: str
    hero: str


class TempleSupply(Strict):
    """Temple of Thor clerical spell-component supply (Revivify p159, SRD_CC_v5.2.pdf)."""
    type: Literal['temple_supply']
    item: Literal['diamond_300gp']
    hero: str


class Sell(Strict):
    type: Literal['sell']
    shop: str
    hero: str
    item: str
    quality: Literal['dax'] | None = None


class BarterBuyLine(Strict):
    offer: str
    qty: Annotated[int, Field(strict=True, ge=1, le=99)] = 1
    from_buyback: bool = False
    instance_id: str | None = None


class BarterSellLine(Strict):
    hero: str
    item: str
    qty: Annotated[int, Field(strict=True, ge=1, le=99)] = 1
    quality: Literal['dax'] | None = None
    instance_id: str | None = None


class Barter(Strict):
    """BG3-style atomic staged barter cart (SRD 5.2.1 shop economy)."""
    type: Literal['barter']
    shop: str
    buyer_hero: str
    buy: list[BarterBuyLine] = Field(default_factory=list)
    sell: list[BarterSellLine] = Field(default_factory=list)


class Attune(Strict):
    """SRD 5.2.1 Magic Items -> Attunement (pp. 205, 215) & L13 Thief Use Magic Device."""
    type: Literal['attune', 'unattune']
    hero: str
    item: str
    instance_id: str | None = None


class IdentifyItem(Strict):
    """SRD 5.2.1 Identifying a Magic Item via Identify spell or Short Rest focus."""
    type: Literal['identify_item']
    hero: str
    owner_hero: str
    item: str
    instance_id: str | None = None
    method: Literal['spell', 'short_rest'] = 'short_rest'


class UseItem(Strict):
    """Out-of-combat consumable / magic item activation (potions, elixirs, Pearl of Power, etc.)."""
    type: Literal['use_item']
    hero: str
    item: str
    target: str | None = None
    instance_id: str | None = None


class Concede(Strict):
    type: Literal['accept_defeat']
    confirmed: bool = False


class Switch(Strict):
    type: Literal['switch_weapons']
    hero: str
    preset: Literal[0, 1]


class Check(Strict):
    type: Literal['decide_check']
    decision: str
    option: Literal['use', 'skip']


class Level(Strict):
    type: Literal['level_up']
    action: LevelUpAction


class Spells(Strict):
    type: Literal['spell_choices']
    action: SpellChoicesAction


from game_c5_revivify import RevivalIntent

from adventure.candidate_v6 import HeroOperationIntent
from adventure.district_object_round import PendingObjectRoundView
from game_botanical_quiet_movement import QuietMoveBegin, QuietMoveContinue, QuietMovementView
from adventure.district_quiet_cast import (QuietCastBegin, QuietCastContinue,
    QuietCastFinish, QuietCastCancel, PendingQuietCastView)

class ObjectRoundBegin(Strict):
    type: Literal['object_round_begin']
    action: str
    operation: HeroOperationIntent
    confirmed: bool = False

class ObjectRoundContinue(Strict):
    type: Literal['object_round_continue']
    transaction_id: str
    round_revision: Annotated[int,Field(strict=True,ge=0)]
    action: GameAction
    playback_id: int | None = None
    playback_epoch: str | None = None

class ObjectRoundFinish(Strict):
    type: Literal['object_round_finish']
    transaction_id: str
    round_revision: Annotated[int,Field(strict=True,ge=0)]

class RegionalArcIntent(Strict):
    """Backend-authoritative Blackmarsh regional arc intent (Borders, Legacy, Raven, Vasan, Smoking Bay, Ostrobard, Dragon Mountain, Western Wilds, Southern Frontier, Greywoods & Shire, Northeast Wilds, Castle Intrigue)."""
    type: Literal['regional_arc']
    arc: Literal['hub', 'borders', 'legacy', 'raven', 'vasan', 'smoking_bay', 'ostrobard', 'dragon_mountain', 'western_wilds', 'southern_frontier', 'greywoods_shire', 'northeast_wilds', 'castle_intrigue']
    method: str = Field(min_length=1)
    params: dict[str, Any] = Field(default_factory=dict)


from campaign_arcs import ArcOptionView, RegionalArcsView


Intent = Annotated[RegionalArcIntent | QuietCastBegin | QuietCastContinue | QuietCastFinish | QuietCastCancel | QuietMoveBegin | QuietMoveContinue | RevivalIntent | ObjectRoundBegin | ObjectRoundContinue | ObjectRoundFinish | Execute | Travel | Talk | Simple | TransferSource | LeaveSource | CollectCache |
                   Light | Rest | Salvage | HitDie | Arcane | SorcerousRestoration | Heal | UtilitySpell | Equip | Transfer | Switch | Check | Level | Spells |
                   Buy | TempleSupply | Sell | Barter | Attune | IdentifyItem | UseItem | Concede | CollectContainer | ReadDocument | StudyDocument,
                   Field(discriminator='type')]


class IntentRequest(Strict):
    revision: Annotated[int, Field(strict=True, ge=0)]
    intent: Intent


class CombatRequest(Strict):
    revision: Annotated[int, Field(strict=True, ge=0)]
    action: GameAction
    playback_id: int | None = None
    playback_epoch: str | None = None


class HandoverConfirm(Strict):
    wand_bearer_id: str | None = None


class CreateRequest(Strict):
    scenario_id: Literal['blackmarsh_opening'] = 'blackmarsh_opening'
    party_id: str
    party_revision: Annotated[int, Field(strict=True, ge=0)]
    handover: HandoverConfirm | None = None


class HandoverPreviewRequest(Strict):
    party_id: str
    party_revision: Annotated[int, Field(strict=True, ge=0)]
    wand_bearer_id: str | None = None


class HandoverItemNote(Strict):
    id: str
    name: str
    qty: int = 1
    note: str = ''


class HandoverPotionAssignment(Strict):
    hero_id: str
    hero_name: str
    qty: int


class HandoverCarriedItem(Strict):
    id: str
    name: str
    qty: int = 1
    hero_id: str
    hero_name: str
    note: str = ''


class HandoverWandView(Strict):
    name: str
    charges: int
    max_charges: int = 7
    bearer_id: str | None = None
    bearer_name: str | None = None
    needs_bearer_choice: bool = False


class KeepsakeView(Strict):
    id: str
    name: str
    icon_id: str
    source_story: str


class RoadArrivalView(Strict):
    title: str
    text: str
    art_url: str


class RoadRemarkView(Strict):
    id: str
    location: str
    title: str
    text: str
    speaker: str | None = None
    speaker_name: str | None = None
    portrait_url: str | None = None
    portrait_key: str | None = None


class HandoverPreview(Strict):
    party_id: str
    party_name: str
    party_revision: int
    can_depart: bool
    blockers: list[str] = Field(default_factory=list)
    gold_before_gp: int
    remainder_cp: int
    gold_after_gp: int
    day_before: int
    day_after: int
    rested_heroes: list[str] = Field(default_factory=list)
    unrested_heroes: list[str] = Field(default_factory=list)
    potions: list[HandoverPotionAssignment] = Field(default_factory=list)
    carried_items: list[HandoverCarriedItem] = Field(default_factory=list)
    wand: HandoverWandView | None = None
    wand_bearer_choices: list['Choice'] = Field(default_factory=list)
    keepsakes: list[KeepsakeView] = Field(default_factory=list)
    eaten_on_barge: list[HandoverItemNote] = Field(default_factory=list)
    left_behind: list[HandoverItemNote] = Field(default_factory=list)
    outcomes: list[str] = Field(default_factory=list)


class RoadStopView(Strict):
    id: str
    stage: Literal['road', 'campaign_destination']
    title: str
    place_label: str
    hex_id: str
    summary: str
    x: float
    y: float
    status: Literal['available', 'active', 'completed', 'abandoned', 'failed']
    can_enter: bool
    reason: str | None = None
    outcome_label: str | None = None


class RoadStateView(Strict):
    party_id: str
    party_name: str
    party_revision: int
    intro_seen: bool = False
    intro_title: str
    intro_text: str
    track_art_url: str
    map_art_url: str
    route_waypoints: list[list[float]] = Field(default_factory=list)
    marker_index: int = 0
    stops: list[RoadStopView] = Field(default_factory=list)
    needs_handover: bool = False
    active_stop_id: str | None = None
    leave_warning: str | None = None


class RoadStartRequest(Strict):
    scenario_id: Literal['drowned_mill', 'hollowbeck']
    revision: Annotated[int, Field(strict=True, ge=0)]


class RoadLeaveRequest(Strict):
    revision: Annotated[int, Field(strict=True, ge=0)]
    confirmed: bool = False


ResumePath = Literal['default', 'precombat', 'live_checkpoint']
"""Which restore path a resume request selects (docs/live-combat-checkpoints.md)."""


class ResumeRequest(Strict):
    """Resume an expedition, optionally choosing an explicit combat recovery path.

    Legacy bodies keep their meaning: `{}` is the default resume (interrupted
    district combat still requires an explicit choice) and
    `{"recover_interrupted": true}` selects the precombat checkpoint.
    `recovery="live_checkpoint"` restores the opt-in live combat checkpoint and
    must echo the listed `revision` and `checkpoint_id`; `revision` lets an
    explicit precombat request reject a stale listing before any mutation.
    """
    recover_interrupted: bool = False
    recovery: Literal['precombat', 'live_checkpoint'] | None = None
    revision: Annotated[int, Field(strict=True, ge=0)] | None = None
    checkpoint_id: str | None = Field(
        default=None,
        pattern=r'^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$',
    )

    @model_validator(mode='after')
    def consistent_recovery(self):
        if self.recovery == 'live_checkpoint':
            if self.recover_interrupted:
                raise ValueError('contradictory_resume_recovery')
            if self.revision is None or self.checkpoint_id is None:
                raise ValueError('live_checkpoint_resume_requires_revision_and_checkpoint_id')
        elif self.checkpoint_id is not None:
            raise ValueError('checkpoint_id_requires_live_checkpoint_recovery')
        if self.revision is not None and self.resume_path() == 'default':
            raise ValueError('revision_requires_explicit_recovery')
        return self

    def resume_path(self) -> ResumePath:
        if self.recovery == 'live_checkpoint':
            return 'live_checkpoint'
        if self.recovery == 'precombat' or self.recover_interrupted:
            return 'precombat'
        return 'default'


LiveCheckpointStatus = Literal[
    'available', 'disabled', 'stale', 'incompatible_build', 'incompatible_packages',
    'owner_mismatch', 'damaged',
]
"""Read-only classification of a stored live checkpoint (never mutates storage)."""


class RecoveryOption(Strict):
    """One explicit restore choice the backend offers for a campaign.

    `precombat` rewinds to the durable before-combat checkpoint (combat progress
    is lost, `rewinds_combat=True`). `live_checkpoint` restarts the saved fight at
    its committed `revision`. Unavailable live data is listed with a reason while
    the precombat option stays available. Nothing is preselected.
    """
    kind: Literal['precombat', 'live_checkpoint']
    available: bool
    revision: int
    checkpoint_id: str | None = None
    owner: Literal['district', 'regional'] | None = None
    encounter_id: str | None = None
    rewinds_combat: bool
    status: LiveCheckpointStatus | None = None
    reason: str | None = None


class LiveCombatAutosaveRequest(Strict):
    """Opt-in per-campaign preference; campaigns without a stored value are off."""
    enabled: StrictBool


class Choice(Strict):
    id: str
    name: str


class Carried(Choice):
    qty: int
    weight: float
    quality: str | None = None
    # Schema 15 enriched inventory grid & inspector fields.
    instance_id: str | None = None
    identified: bool = True
    attuned: bool = False
    requires_attunement: bool = False
    attunement_eligible: bool = True
    attunement_reason: str | None = None
    charges: int | None = None
    max_charges: int | None = None
    acquired_round: int = 0
    acquired_seq: int = 0
    category: str = 'gear'
    slot: str | None = None
    rarity: str = 'mundane'
    base_gp: int = 0
    sell_gp: int | None = None
    usable_in_explore: bool = False
    equipped_in: list[str] = Field(default_factory=list)
    icon_key: str = ''
    icon_url: str | None = None
    description: str = ''
    stats_lines: list[str] = Field(default_factory=list)
    magic: bool = False
    can_attune: bool = False
    attune_reason: str | None = None
    consumable: bool = False
    can_use: bool = False
    equipped: bool = False
    model_status: str = 'icon_only'
    shader_fx: dict[str, Any] = Field(default_factory=dict)
    mesh_ref: dict[str, Any] = Field(default_factory=dict)


class Equipment(Strict):
    id: str
    name: str
    weight: float
    capacity: float
    equipped: EquippedGear
    carried: list[Carried]
    options: dict[str, list[Choice]]
    can_manage: bool
    can_switch: bool
    switch_reason: str | None = None
    switch_note: str = 'Switching the complete weapon set in combat spends the Action.'
    attuned_count: int = 0
    max_attunement_slots: int = 3
    can_identify_spell: bool = False
    equipped_visual: dict[str, Any] = Field(default_factory=dict)


class Resource(Strict):
    label: str
    value: str


class PartyHero(Strict):
    record: CharacterRecord
    unit: Unit
    resources: list[Resource]

    @model_validator(mode='after')
    def _include_high_level_spell_slots(self) -> 'PartyHero':
        """Surface Level 7–9 spell slots alongside L1–L6 without altering frozen campaign_player.py."""
        existing = {r.label for r in self.resources}
        missing: list[Resource] = []
        for rank in (7, 8, 9):
            label = f'Level {rank} spell slots'
            maximum = getattr(self.unit, f'spell_slots_{rank}_max', 0)
            if maximum and label not in existing:
                missing.append(Resource(label=label, value=f'{getattr(self.unit, f"spell_slots_{rank}", 0)} / {maximum}'))
        if missing:
            insert_at = len(self.resources)
            for idx, r in enumerate(self.resources):
                if r.label.endswith('spell slots') or r.label == 'Hit Point Dice':
                    insert_at = idx + 1
            self.resources = [*self.resources[:insert_at], *missing, *self.resources[insert_at:]]
        return self


class Source(Strict):
    id: str
    name: str
    weight: float
    status: Literal['available', 'carried']
    carrier: str | None = None


class Cache(Strict):
    id: str
    item: str
    name: str
    collected: bool
    can_collect: bool = True
    reason: str | None = None


class SalvageView(Strict):
    encounter: str
    items: list[Carried]


class Service(Strict):
    id: str
    label: str
    intent: Intent
    enabled: bool = True
    reason: str | None = None
    icon: str | None = None  # Ability icon key (exploration heals & utility spells).
    category: str | None = None  # Optional UI grouping ('light' | 'utility:*').
    confirmation: str | None = None  # Required player confirmation (e.g., loud Knock).


class RestView(Strict):
    available: bool
    short_rest_heroes: list[str]
    long_rest_gp: int | None
    last_rest_round: int | None
    wait_rounds: int


class MerchantChoice(Strict):
    id: str
    name: str
    subtitle: str = ''
    portrait_url: str = 'npc_hessian'


class CampaignView(Strict):
    id: str
    party_id: str
    party_name: str
    scenario_id: str = 'blackmarsh_opening'
    revision: int
    state_revision: int
    session_instance: str | None
    view: View
    maps: list[MapView]
    scene: SceneView
    party: list[PartyHero]
    eligible_heroes: list[Choice]
    equipment: list[Equipment]
    sources: list[Source]
    caches: list[Cache]
    salvage: list[SalvageView]
    services: list[Service]
    rest: RestView
    advancement: list[LevelUpView]
    spell_choices: list[SpellChoiceView]
    combat: GameState | None
    object_round: PendingObjectRoundView | None = None
    quiet_cast: PendingQuietCastView | None = None
    quiet_movement: QuietMovementView | None = None
    regional_arcs: RegionalArcsView | None = None
    merchant: ShopView | None = None
    available_merchants: list[MerchantChoice] = Field(default_factory=list)
    room_map_available: bool = False
    can_recover: bool
    notice: str | None = None
    keepsakes: list[KeepsakeView] = Field(default_factory=list)
    road_arrival: RoadArrivalView | None = None
    road_remarks: list[RoadRemarkView] = Field(default_factory=list)


class CampaignSummary(Strict):
    id: str
    party_id: str | None = None
    party_name: str = ''
    hero_names: list[str] = Field(default_factory=list)
    revision: int | None = None
    mode: str | None = None
    interrupted_combat: bool = False
    unavailable_reason: str | None = None
    live_combat_autosave: bool = False
    recovery_options: list[RecoveryOption] = Field(default_factory=list)


# ---------------------------------------------------------------------------
# Typed Regional Arc-Adapter Contract Models (R6 A1a; additive, REST-compatible)
# ---------------------------------------------------------------------------

from campaign_arc_contract import (  # noqa: E402
    ActiveArc,
    ArcAdapterDescriptor,
    ArcAdapterError,
    ArcCombatMode,
    ArcCombatResultInput,
    ArcCombatSetup,
    ArcCombatSetupOutcome,
    ArcCombatSetupRequest,
    ArcCombatantSpec,
    ArcCommandOutcome,
    ArcCommandRequest,
    ArcCorruptStateError,
    ArcEntryOutcome,
    ArcEntryRequest,
    ArcEntryTransition,
    ArcHeroDelta,
    ArcHeroSnapshot,
    ArcInvalidParamsError,
    ArcLaunchIntentSpec,
    ArcName,
    ArcProjectedAction,
    ArcProjectedOption,
    ArcProjectionOutcome,
    ArcProjectionRequest,
    ArcResourceDelta,
    ArcRestRecoveryKind,
    ArcResumeOutcome,
    ArcResumeRequest,
    ArcSettlementKind,
    ArcSettlementOutcome,
    ArcSharedResources,
    ArcSlice,
    ArcSliceSnapshot,
    ArcStateConflictError,
    ArcTarget,
    ArcTransitionRejectedError,
    ArcUnderwaterConfig,
    ArcUnknownCommandError,
    RegionalArcAdapter,
    RegionalArcRegistry,
    ValidatedArcCommand,
)

ArcId = ArcName
ActiveArcId = ActiveArc
ArcTargetId = ArcTarget
ArcSliceId = ArcSlice


class ArcLaunchIntent(Strict):
    """Backend-provided launch intent compatible with `RegionalArcIntent`."""

    type: Literal['regional_arc'] = 'regional_arc'
    arc: ArcTargetId
    method: str = Field(min_length=1)
    params: dict[str, Any] = Field(default_factory=dict)


class ArcEntryCommand(Strict):
    """Typed entry or Slice 2 advancement request parameters for regional arcs."""

    arc: ArcId
    slice: ArcSliceId | None = None
    advance_slice2: Annotated[bool, Field(strict=True)] = False


class ArcStartCombatParams(Strict):
    """Typed tactical combat launch parameters validated by regional adapters."""

    encounter_id: str = Field(min_length=1)
    mode: ArcCombatMode = 'combat'


class ArcAdapterErrorDetail(Strict):
    """Structured error contract aligned with `campaign_api.failure` HTTP semantics."""

    code: str = Field(min_length=1)
    message: str
    http_status: Literal[400, 404, 409, 422]
    arc: ArcTargetId | None = None
    method: str | None = None

