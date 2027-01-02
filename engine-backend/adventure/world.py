"""Deterministic world runtime. IR in, session out. No improvisation."""

from __future__ import annotations

import random
from tactical_checks import optional_checks
from collections.abc import Callable, Sequence
from typing import Literal

from adventure.arena import load_encounter, _party_units
from adventure.ir_contract import (
    AdvanceClockEffect,
    AllCondition,
    AlwaysCondition,
    AnyCondition,
    ApplyConditionEffect,
    ClearEncounterEffect,
    ClearFlagEffect,
    ConsumeItemEffect,
    EncounterClearedCondition,
    FlagCondition,
    GateOpenCondition,
    GrantClueEffect,
    GrantCurrencyEffect,
    GrantItemEffect,
    GrantKnowledgeEffect,
    GrantXpEffect,
    HasClueAnyCondition,
    HasClueCondition,
    HasCurrencyCondition,
    HasItemCondition,
    HasItemTypeCondition,
    HasKnowledgeCondition,
    IRCondition,
    IREffect,
    ModifyLocationEffect,
    NotCondition,
    QuestStateCondition,
    ReactionAlertCondition,
    RefuseEffect,
    RevealSiteEffect,
    SetFlagEffect,
    SetOutcomeEffect,
    SpendCurrencyEffect,
    StartEncounterEffect,
)
from adventure.resources import ROUNDS_PER_HOUR, durable_copy, arena_copy, advance_level, recover, stand_outside_combat
from adventure.world_projection import (
    _DIALOGUE_LABELS,
    _INTENT_LINE,
    _open_label,
    _place_phrase,
    _read_resource_units,
    _solve_label,
    _travel_label,
    project_active_world_actions,
    project_advancement_view,
    project_available_actions,
    project_dialogue_actions,
    project_failure_reason,
    project_hollowbeck_actions,
    project_location_art_key,
    project_location_cleared,
    project_party_members,
    project_presence_lines,
    project_rest_action,
    project_room_description,
    project_short_rest_actions,
    project_site_map_view,
    project_site_routes,
    project_spoken_line,
    project_stash_views,
    project_state,
    project_world_view,
)
from adventure.ir import (
    AdventureIR,
    DialogueNode,
    Encounter,
    Location,
    Objective,
)
from adventure.loader import load_drowned_mill
from adventure.progression import (
    EVENT_XP,
    MAX_ADVANCEMENT_LEVEL,
    apply_class_level,
    level_for_xp,
)
from srd.classes import kit_of_kind
from game import GameSession
from consumables import ConsumableStock
from models import (
    AcceptDefeatAction,
    AcceptDefeatOffer,
    CharacterRecord,
    SpellChoicesAction,
    LevelUpAction,
    DialogueOptionView,
    DialogueView,
    EscapeAction,
    GameAction,
    GameState,
    InventoryItemView,
    StashItem,
    StashView,
    PartyMemberView,
    PartySlot,
    QuestObjectiveView,
    QuestView,
    SiteMapView,
    Unit,
    Vec3,
    WorldActionView,
    WorldDoAction,
    WorldExitView,
    WorldSnapshot,
    WorldView,
)
from srd.checks import check_bonus, dc_for, resolve_skill_check, skill_label
from srd.dice import Dice
from srd.sheets import apply_sheet

Mode = Literal["explore", "combat"]

PARTY: tuple[tuple[str, str, str], ...] = (
    ("fighter-1", "Fighter", "fighter"),
    ("mage-1", "Mage", "mage"),
    ("cleric-1", "Cleric", "cleric"),
    ("rogue-1", "Elf Rogue", "elf_rogue"),
)


def default_party_slots() -> list[PartySlot]:
    return [
        PartySlot(id=unit_id, name=name, kind=kind, class_id="")  # type: ignore[arg-type]
        for unit_id, name, kind in PARTY
    ]


def slots_from_records(records: list[CharacterRecord]) -> list[PartySlot]:
    if not records or len(records) > 4:
        raise ValueError("Party must be 1–4 characters")
    return [
        PartySlot(
            id=record.id,
            name=record.name,
            kind=record.kind,
            class_id=record.class_id,
            record=record,
        )
        for record in records
    ]

# Party kit, not an adventure IR item. Unlocks Wren's food branch.
RATION_ID = "item.ration"
FOOD_TYPE = "food"

_DOCUMENT_PAGES: dict[str, tuple[str, str]] = {
    "item.ledger": (
        "mill_ledger",
        "Eleven barge crossings, dates and payments, in Kessel's hand. The last entry is a week old.",
    ),
    "item.burial_ledger": (
        "burial_ledger",
        "Names, graves, and nights of digging. The recent pages are in a different hand.",
    ),
}

_MANUAL_START = {
    "encounter.kessel",
    "encounter.pen_guard",
    "encounter.vale",
}

_COMBAT_START = {
    "encounter.dogs": "Starving scavenger dogs on the sacking heap.",
    "encounter.bandits": "River bandits on the ledges.",
    "encounter.kessel": "Kessel in the wheel pit.",
    "encounter.row_skeletons": "Bones climb out of the opened graves.",
    "encounter.ghoul": "Something feeds among the empty shelves.",
    "encounter.adit": "Shapes wait just inside the boards.",
    "encounter.rats": "The water boils with rats.",
    "encounter.specter": "A pale shape hangs in the shaft.",
    "encounter.pen_guard": "A cultist stands between you and the chained.",
    "encounter.dig_floor": "Lanterns swing over the cut face.",
    "encounter.vale": "Corrin Vale stands at the stone door.",
}

PRISONER_IDS = ("actor.tam", "actor.sela", "actor.ned", "actor.hessian")
PRISONER_FLAGS = {
    "actor.tam": "flag.tam_alive_freed",
    "actor.sela": "flag.sela_alive_freed",
    "actor.ned": "flag.ned_alive_freed",
    "actor.hessian": "flag.hessian_alive_freed",
}

PRISONER_IDS = ("actor.tam", "actor.sela", "actor.ned", "actor.hessian")
PRISONER_FLAGS = {
    "actor.tam": "flag.tam_alive_freed",
    "actor.sela": "flag.sela_alive_freed",
    "actor.ned": "flag.ned_alive_freed",
    "actor.hessian": "flag.hessian_alive_freed",
}

HEADING_LEARNED = "You just learned"
HEADING_ENTERED = "You entered"
HEADING_FIGHT = "The fight begins"

_RANK_LEARNED = 1
_RANK_ENTERED = 2
_RANK_FIGHT = 3
_RANK_SPEECH = 4
_RANK_REALIZES = 5


def information_from_heading(speaker_name: str) -> str:
    """NPC talk facts. Uses the speaker's given name, not an IR id."""
    given = speaker_name.strip().split(None, 1)[0]
    return f"Information from {given}"


def suddenly_realizes_heading(character_name: str) -> str:
    """Perception/insight contract. Realization text belongs in body lines."""
    return f"{character_name.strip()} suddenly realizes"


from adventure.equipment import EquipmentWorld
from adventure.wand import WandWorld


from adventure.lighting import LightingWorld
from adventure.traps import TypedTrapsWorld
from adventure.w4_reactions import W4ReactionsWorld
from adventure.w4_spells import W4SpellsWorld
from adventure.w5_scrolls_world import W5ScrollsAndNewClassesWorld


class WorldSession(EquipmentWorld, WandWorld, LightingWorld, TypedTrapsWorld, W4ReactionsWorld, W4SpellsWorld, W5ScrollsAndNewClassesWorld):
    def __init__(
        self,
        ir: AdventureIR | None = None,
        rng: random.Random | None = None,
        party: list[CharacterRecord] | None = None,
        snapshot: WorldSnapshot | None = None,
    ) -> None:
        self.ir = ir if ir is not None else load_drowned_mill()
        self.rng = rng if rng is not None else random.Random()
        self.dice = Dice(self.rng)
        self.game = GameSession(rng=self.rng)
        self.party_slots: list[PartySlot] = (
            slots_from_records(party) if party else default_party_slots()
        )
        self.persist_stash: Callable[[CharacterRecord], None] | None = None
        self.saved_party = None
        self.hero_xp: dict[str, int] | None = None
        self.xp_remainder = 0
        self.entry_earned_levels: dict[str, int] = {}
        self.currency_remainder_cp = 0
        self.stash_transfers: dict[str, int] = {}
        self._precombat_checkpoint: tuple[WorldSnapshot, object, dict[str, CharacterRecord]] | None = None
        if snapshot is not None:
            self._restore(snapshot)
            return
        self.mode: Mode = "explore"
        self.location_id = self.ir.adventure.entry_location
        self.visited_locations: set[str] = {self.location_id}
        self.map_known: dict[str, str] = {}
        self.map_mapped: set[str] = set()
        self.flags: set[str] = set()
        self.inventory: dict[str, int] = {}
        self.item_types: dict[str, str] = {}
        self.item_names: dict[str, str] = {}
        if self.ir.adventure.starting_items:
            for spec in self.ir.adventure.starting_items:
                self.inventory[spec.id] = spec.qty
                self.item_types[spec.id] = spec.type
                self.item_names[spec.id] = spec.name
        elif self._is_mill():
            self.inventory = {RATION_ID: 1}
            self.item_types = {RATION_ID: FOOD_TYPE}
            self.item_names = {RATION_ID: "Travel ration"}
        for item in self.ir.items:
            self.item_types[item.id] = item.type
            self.item_names[item.id] = item.name
        self.currency = (
            self.ir.adventure.starting_currency
            if self.ir.adventure.starting_currency is not None
            else (0 if self._is_mill() else 5)
        )
        self.knowledge: set[str] = set()
        self.log: list[str] = []
        # Index where the current log_new batch starts. Init notes are
        # already history — the quest hook is not "new."
        self.log_new_start = 0
        self.log_new_heading: str | None = None
        self._batch_heading: str | None = None
        self._batch_heading_rank = 0
        self.dialogue_actor: str | None = None
        self.dialogue_node: str | None = None
        self._utility_prompt: dict | None = None
        self.wren_shut: bool = False
        self.party_conditions: set[str] = set()
        self.party_hp: dict[str, tuple[int, int]] = {}
        self._init_party_hp()
        self.ground: dict[str, set[str]] = {loc.id: set() for loc in self.ir.locations}
        for location in self.ir.locations:
            for ref in location.contains:
                if ref.startswith("item."):
                    self.ground[location.id].add(ref)
        self.opened: set[str] = set()
        self.revealed_containers: set[str] = set()
        self.searched: set[str] = set()
        self.open_obstacles: set[str] = set()
        self.cleared_encounters: set[str] = set()
        self.kessel_arena_entered = False
        self.quest_rewarded = False
        self.quest_failed = False
        self.arena_water_depth: str | None = None
        self.clock_elapsed = 0
        self.clock_started = False
        self.clues: set[str] = set()
        self.quest_states: dict[str, str] = {
            q.id: ("active" if q.acquisition is None else "unaccepted")
            for q in self.ir.quests
        }
        self.triggered_outcomes: set[str] = set()
        self.used_interactables: set[str] = set()
        self.quest_accepted = any(
            state == "active" for state in self.quest_states.values()
        ) or self._is_mill()
        self.party_xp = 0
        self.party_level = 1
        self.party_combatants: dict[str, Unit] = {}
        self.creature_spell_effects: dict[str, list[dict]] = {}
        self.elapsed_rounds = 0
        self.last_rest_round: int | None = None
        self.short_rest_unit_ids: list[str] = []
        self.clock_remainder_rounds = 0
        self.xp_awarded: set[str] = set()
        escortables = [actor.id for actor in self.ir.actors if actor.escortable]
        self.prisoners: dict[str, str] = {
            pid: "captive" for pid in (escortables or (PRISONER_IDS if self._is_hollowbeck() else ()))
        }
        self.open_gates: set[str] = set()
        self.escort: set[str] = set()
        self.wand_charges = 0
        self.wand_bearer_id = None
        self.open_document: str | None = None
        self._reactions_init()
        if self._is_mill():
            self._note(
                self.ir.quests[0].hook.strip()
                if self.ir.quests
                else "The mill is quiet."
            )
        else:
            self._note(self.ir.location(self.location_id).description_seed.strip())
        self.log_new_start = len(self.log)
        self.log_new_heading = None
        self._batch_heading = None
        self._batch_heading_rank = 0
        self.game.clear_arena()

        self._gear_init()
        self._perceive_caches()
        self._sync_projection_state()

    def _is_mill(self) -> bool:
        return self.ir.adventure.id == "adv.drowned_mill"

    def _is_hollowbeck(self) -> bool:
        return self.ir.adventure.id == "adv.hollowbeck"

    def _init_party_hp(self) -> None:
        self.party_hp = {}
        for slot in self.party_slots:
            if slot.record is not None:
                self.party_hp[slot.id] = (slot.record.hp, slot.record.hp_max)
                continue
            unit = apply_sheet(
                Unit(
                    id=slot.id,
                    name=slot.name,
                    kind=slot.kind,
                    controller="player",
                    position=Vec3(x=0, y=0, z=0),
                )
            )
            self.party_hp[slot.id] = (unit.hp_max, unit.hp_max)

    def snapshot(self) -> WorldSnapshot:
        if getattr(self, '_tactical_resume', None) is not None:
            raise ValueError('Resolve Tactical Mind before saving.')
        if self.mode == "combat":
            raise ValueError("Cannot save during combat")
        return WorldSnapshot(
            equipment_state=self._gear_snapshot(),
            mode="explore",
            location_id=self.location_id,
            visited_locations=sorted(self.visited_locations),
            map_known=dict(self.map_known),
            map_mapped=sorted(self.map_mapped),
            flags=sorted(self.flags),
            inventory=dict(self.inventory),
            stash_transfers=dict(self.stash_transfers),
            item_types=dict(self.item_types),
            item_names=dict(self.item_names),
            currency=self.currency,
            knowledge=sorted(self.knowledge),
            log=list(self.log),
            log_new_start=self.log_new_start,
            log_new_heading=self.log_new_heading,
            dialogue_actor=self.dialogue_actor,
            dialogue_node=self.dialogue_node,
            wren_shut=self.wren_shut,
            party_conditions=sorted(self.party_conditions),
            party_hp={key: value for key, value in self.party_hp.items()},
            party_combatants={key: durable_copy(value) for key, value in self._resource_units().items()},
            creature_spell_effects=self.creature_spell_effects,
            elapsed_rounds=self.elapsed_rounds,
            last_rest_round=self.last_rest_round,
            short_rest_unit_ids=self.short_rest_unit_ids,
            clock_remainder_rounds=self.clock_remainder_rounds,
            ground={key: sorted(value) for key, value in self.ground.items()},
            opened=sorted(self.opened),
            revealed_containers=sorted(self.revealed_containers),
            searched=sorted(self.searched),
            open_obstacles=sorted(self.open_obstacles),
            cleared_encounters=sorted(self.cleared_encounters),
            kessel_arena_entered=self.kessel_arena_entered,
            quest_rewarded=self.quest_rewarded,
            quest_failed=self.quest_failed,
            arena_water_depth=self.arena_water_depth,
            clock_elapsed=self.clock_elapsed,
            clock_started=self.clock_started,
            clues=sorted(self.clues),
            quest_accepted=self.quest_accepted,
            party_xp=self.party_xp,
            hero_xp=self.hero_xp,
            xp_remainder=self.xp_remainder,
            entry_earned_levels=dict(self.entry_earned_levels),
            currency_remainder_cp=self.currency_remainder_cp,
            party_level=self.party_level,
            xp_awarded=sorted(self.xp_awarded),
            prisoners=dict(self.prisoners),
            open_gates=sorted(self.open_gates),
            escort=sorted(self.escort),
            wand_charges=self.wand_charges,
            wand_bearer_id=self.wand_bearer_id,
            quest_states=dict(self.quest_states),
            triggered_outcomes=sorted(self.triggered_outcomes),
            used_interactables=sorted(self.used_interactables),
            reaction_state=self._reactions_snapshot(),
        )

    def _restore(self, snapshot: WorldSnapshot) -> None:
        self._gear_init(snapshot.equipment_state)
        if snapshot.mode == "combat":
            raise ValueError("Cannot load a mid-combat snapshot.")
        self.mode = "explore"
        self.location_id = snapshot.location_id
        self.visited_locations = set(snapshot.visited_locations) | {self.location_id}
        self.map_known = dict(snapshot.map_known)
        self.map_mapped = set(snapshot.map_mapped)
        self.flags = set(snapshot.flags)
        self.inventory = dict(snapshot.inventory)
        self.stash_transfers = dict(snapshot.stash_transfers)
        self.item_types = dict(snapshot.item_types)
        self.item_names = dict(snapshot.item_names)
        self.currency = snapshot.currency
        self.knowledge = set(snapshot.knowledge)
        self.log = list(snapshot.log)
        self.log_new_start = snapshot.log_new_start
        self.log_new_heading = snapshot.log_new_heading
        self._batch_heading = None
        self._batch_heading_rank = 0
        self.dialogue_actor = snapshot.dialogue_actor
        self.dialogue_node = snapshot.dialogue_node
        self._utility_prompt = None
        self.wren_shut = snapshot.wren_shut
        self.party_conditions = set(snapshot.party_conditions)
        self.party_hp = {key: tuple(value) for key, value in snapshot.party_hp.items()}
        for slot in self.party_slots:
            if slot.id not in self.party_hp:
                if slot.record is not None:
                    self.party_hp[slot.id] = (slot.record.hp, slot.record.hp_max)
        self.ground = {key: set(value) for key, value in snapshot.ground.items()}
        self.opened = set(snapshot.opened)
        self.revealed_containers = set(snapshot.revealed_containers)
        self.searched = set(snapshot.searched)
        self.open_obstacles = set(snapshot.open_obstacles)
        self.cleared_encounters = set(snapshot.cleared_encounters)
        self.kessel_arena_entered = snapshot.kessel_arena_entered
        self.quest_rewarded = snapshot.quest_rewarded
        self.quest_failed = snapshot.quest_failed
        self.arena_water_depth = snapshot.arena_water_depth
        self.clock_elapsed = snapshot.clock_elapsed
        self.clock_started = snapshot.clock_started
        self.clues = set(snapshot.clues)
        self.quest_accepted = snapshot.quest_accepted
        self.party_xp = snapshot.party_xp
        self.hero_xp = dict(snapshot.hero_xp) if snapshot.hero_xp is not None else None
        self.xp_remainder = snapshot.xp_remainder
        self.entry_earned_levels = dict(snapshot.entry_earned_levels)
        self.currency_remainder_cp = snapshot.currency_remainder_cp
        self.party_level = snapshot.party_level
        self.party_combatants = {key: durable_copy(value) for key, value in snapshot.party_combatants.items()}
        from copy import deepcopy
        self.creature_spell_effects = deepcopy(snapshot.creature_spell_effects)
        # Legacy checkpoints without durable units already applied their party level.
        for unit in _party_units([(0, 0)] * len(self.party_slots), 'S', self.party_hp,
                                 self.party_slots, self.party_level):
            self.party_combatants.setdefault(unit.id, durable_copy(unit))
        self.elapsed_rounds = snapshot.elapsed_rounds
        self.last_rest_round = snapshot.last_rest_round
        self.short_rest_unit_ids = list(snapshot.short_rest_unit_ids)
        self.clock_remainder_rounds = snapshot.clock_remainder_rounds
        self.xp_awarded = set(snapshot.xp_awarded)
        escortables = [actor.id for actor in self.ir.actors if actor.escortable]
        self.prisoners = dict(snapshot.prisoners) or {
            pid: "captive" for pid in (escortables or (PRISONER_IDS if self._is_hollowbeck() else ()))
        }
        self.open_gates = set(snapshot.open_gates)
        self.escort = set(snapshot.escort)
        self.wand_charges = snapshot.wand_charges
        self.wand_bearer_id = snapshot.wand_bearer_id
        self.triggered_outcomes = set(snapshot.triggered_outcomes)
        self.used_interactables = set(snapshot.used_interactables)
        self._reactions_init(snapshot.reaction_state)
        if snapshot.quest_states:
            self.quest_states = dict(snapshot.quest_states)
        else:
            default_state = (
                "failed" if self.quest_failed
                else "completed" if self.quest_rewarded
                else "active" if (self.quest_accepted or self._is_mill())
                else "unaccepted"
            )
            self.quest_states = {q.id: default_state for q in self.ir.quests}
        self.open_document = None
        self._precombat_checkpoint = None
        self.game.clear_arena()
        self._sync_projection_state()

    def _capture_precombat_checkpoint(
        self,
    ) -> tuple[WorldSnapshot, object, dict[str, CharacterRecord]]:
        return (
            self.snapshot(),
            self.rng.getstate() if hasattr(self.rng, "getstate") else None,
            {
                slot.id: slot.record.model_copy(deep=True)
                for slot in self.party_slots
                if slot.record is not None
            },
        )

    def party_all_down_in_combat(self) -> bool:
        """True while in live adventure combat and every hero is at 0 HP (death rules unchanged)."""
        if self.mode != "combat" or self.quest_failed:
            return False
        heroes = [unit for unit in self.game.units.values() if unit.controller == "player"]
        return bool(heroes) and all(unit.hp <= 0 for unit in heroes)

    def can_accept_defeat(self) -> bool:
        return (
            self.party_all_down_in_combat()
            and self._precombat_checkpoint is not None
            and self.game.pending_decision is None
        )

    def _accept_defeat(self) -> None:
        assert self._precombat_checkpoint is not None
        snapshot, rng_state, records = self._precombat_checkpoint
        prior_stashes = {
            slot.id: list(slot.record.stash)
            for slot in self.party_slots
            if slot.record is not None
        }
        self._restore(snapshot)
        if rng_state is not None and hasattr(self.rng, "setstate"):
            self.rng.setstate(rng_state)
        for slot in self.party_slots:
            saved = records.get(slot.id)
            if saved is not None:
                slot.record = saved.model_copy(deep=True)
                if self.saved_party is None and prior_stashes.get(slot.id) != slot.record.stash:
                    self._persist_stash(slot.record)
        self._apply_item_abilities()
        self._precombat_checkpoint = None
        self._sync_projection_state()

    def _sync_projection_state(self) -> None:
        """Keep derived gear, resource, and light state synchronized at mutation boundaries."""
        import gear

        for slot in self.party_slots:
            if slot.record is not None:
                gear.normalize(slot.record)
        if self.mode == "explore":
            from adventure.world_spells_l4_l6.transport_via_plants import observe
            observe(self, self._resource_units())
        self._sync_lights()

    def do(self, action_id: str) -> GameState:
        return self.apply(WorldDoAction(action_id=action_id))

    def to_state(self) -> GameState:
        return project_state(self)

    def _party_members(self) -> list[PartyMemberView]:
        return project_party_members(self)

    def _failure_reason(self) -> str:
        return project_failure_reason(self)

    @optional_checks
    def apply(self, action: GameAction) -> GameState:
        if self.quest_failed:
            raise ValueError(self._failure_reason())
        if isinstance(action, AcceptDefeatAction):
            if not self.can_accept_defeat():
                raise ValueError("Accept defeat is only available when every hero is down in combat.")
            if action.confirmed is not True:
                raise ValueError("Confirm before accepting defeat.")
            self._accept_defeat()
            return self.to_state()
        if isinstance(action, LevelUpAction):
            from srd.spell_access import apply_choices
            unit = self._resource_units().get(action.unit_id)
            if unit is None:
                raise ValueError('That character is not in this party.')
            view = self._advancement_view(unit)
            if not view.can_confirm:
                raise ValueError(view.reason or 'This character is not ready to level up.')
            if action.target_level != view.target_level or action.revision != view.revision:
                raise ValueError('This level-up review is out of date. Reopen it.')
            if view.target_level == unit.class_level and not action.choices:
                raise ValueError('Choose a pending option or close the review to decide later.')
            # Validate on a copy: errors and stale submissions must never grant HP or features.
            upgraded = unit.model_copy(deep=True)
            from adventure.level_choices import apply_level_choices
            apply_level_choices(upgraded, view.target_level, action.choices)
            advance_level(upgraded, view.target_level)
            if view.spells is not None:
                if action.selection is None:
                    raise ValueError('Choose your spells before confirming the level.')
                submitted_spells = action.selection
                if (
                    upgraded.fighting_style not in {'blessed_warrior', 'druidic_warrior'}
                    and submitted_spells.warrior_cantrips
                ):
                    submitted_spells = submitted_spells.model_copy(update={'warrior_cantrips': []})
                from srd.spell_access import reconcile_newly_always_prepared
                submitted_spells = reconcile_newly_always_prepared(unit, upgraded, submitted_spells, view.target_level)
                apply_choices(
                    upgraded,
                    submitted_spells,
                    action.revision,
                    allow_deferred_warrior=not view.spells.warrior_options,
                )
            elif action.selection is not None:
                raise ValueError('This character has no spell choices at this level.')
            else:
                upgraded.spell_choice_revision += 1
            if view.target_level > unit.class_level or view.spells is not None:
                upgraded.spell_rest_pending = False
            self.party_combatants[unit.id] = upgraded
            self.party_hp[unit.id] = (upgraded.hp, upgraded.hp_max)
            for slot in self.party_slots:
                if slot.id == unit.id and slot.record is not None:
                    slot.record.lore_skills = list(upgraded.lore_skills)
                    slot.record.metamagic_choices = upgraded.metamagic_choices
                    slot.record.hunters_prey = upgraded.hunters_prey
                    slot.record.style_choice_level = upgraded.style_choice_level
                    slot.record.fighting_style = upgraded.fighting_style
                    slot.record.spell_selection = upgraded.spell_selection.model_copy(deep=True) if upgraded.spell_selection else None
                    slot.record.spell_selection_level = upgraded.spell_selection_level
                    slot.record.rogue_language = upgraded.rogue_language
                    slot.record.languages = list(upgraded.languages)
                    slot.record.expertise_skills = list(upgraded.expertise_skills)
                    slot.record.level_four_feat = upgraded.level_four_feat
                    slot.record.advancement_feats = dict(upgraded.advancement_feats)
                    slot.record.level_choices = dict(upgraded.level_choices)
                    slot.record.magical_discoveries = list(upgraded.magical_discoveries)
                    from srd.magic_initiate import grants_of
                    slot.record.magic_initiate = grants_of(upgraded)
                    slot.record.granted_abilities = list(upgraded.granted_abilities)
                    slot.record.draconic_hp_levels = upgraded.draconic_hp_levels
                    slot.record.subclass = upgraded.subclass
                    slot.record.mastery_weapons = list(upgraded.mastery_weapons)
                    slot.record.wild_shape_forms = (
                        None if upgraded.wild_shape_forms is None else list(upgraded.wild_shape_forms))
                    slot.record.skills = list(upgraded.skills)
                    slot.record.tools = list(upgraded.tools)
                    slot.record.class_level = upgraded.class_level
                    slot.record.hp, slot.record.hp_max = upgraded.hp, upgraded.hp_max
                    for score in ('strength', 'dexterity', 'constitution', 'intelligence', 'wisdom', 'charisma'):
                        setattr(slot.record, score, getattr(upgraded, score))
            gains = list(view.gains)
            gains[0] = f'Maximum HP {unit.hp_max} → {upgraded.hp_max} (+{upgraded.hp_max - unit.hp_max})'
            summary = (f'{unit.name} reached level {upgraded.class_level}.'
                       if upgraded.class_level > unit.class_level else f'{unit.name} updated character choices.')
            self._note_learned(summary + ' ' + '; '.join(gains))
            self._sync_projection_state()
            return self.to_state()
        if isinstance(action, SpellChoicesAction):
            if self.mode != 'explore':
                raise ValueError('Choose spells outside combat.')
            from srd.spell_access import apply_choices
            unit = self._resource_units().get(action.unit_id)
            if unit is None:
                raise ValueError('That character is not in this party.')
            apply_choices(unit, action.selection, action.revision)
            for slot in self.party_slots:
                if slot.id == unit.id and slot.record is not None:
                    slot.record.spell_selection = unit.spell_selection.model_copy(deep=True)
                    slot.record.spell_selection_level = unit.spell_selection_level
                    slot.record.class_level = unit.class_level
                    slot.record.granted_abilities = list(unit.granted_abilities)
            self._sync_projection_state()
            return self.to_state()
        if isinstance(action, WorldDoAction):
            if action.action_id.startswith('light:'):
                start = len(self.log)
                self._light_action(action.action_id)
                if self.mode == "explore" and action.action_id.startswith(("light:ignite:", "light:snuff:", "light:hood:")):
                    op = action.action_id.split(":", 2)[1]
                    self._emit_reaction("lighting", sub_trigger=op)
                self._commit_log_batch(start)
                self._sync_projection_state()
                return self.to_state()
            if action.action_id.startswith('wand:'):
                start = len(self.log)
                self._assign_wand(action.action_id)
                self._commit_log_batch(start)
                self._sync_projection_state()
                return self.to_state()
            if action.action_id.startswith('gear:'):
                start = len(self.log)
                self._gear_action(action.action_id)
                self._commit_log_batch(start)
                self._sync_projection_state()
                return self.to_state()
            if action.action_id.startswith("stash:"):
                self._transfer_stash(action.action_id)
                self._sync_projection_state()
                return self.to_state()
            if action.action_id.startswith("combat-escape:"):
                unit_id = action.action_id.split(":", 1)[1]
                self.game.apply(EscapeAction(unit_id=unit_id))
                self._sync_party_hp()
                self._sync_projection_state()
                return self.to_state()
            start = len(self.log)
            # Rest preparation is a bounded window, closed by the next world task.
            # Level-up choices remain pending until the player submits them.
            rest_windows = {unit.id: unit.spell_choice_revision for unit in self._resource_units().values()
                            if unit.spell_rest_pending}
            hunter_windows = {unit.id for unit in self._resource_units().values() if unit.hunter_rest_pending}
            mastery_windows = {unit.id for unit in self._resource_units().values() if unit.mastery_rest_pending}
            pre_combat = self._capture_precombat_checkpoint() if self.mode == "explore" else None
            self._world_do(action.action_id)
            if pre_combat is not None and self.mode == "combat":
                self._precombat_checkpoint = pre_combat
            if not action.action_id.startswith('short-rest:'):
                self.short_rest_unit_ids = []
            for unit in self._resource_units().values():
                close_spells = unit.spell_rest_pending and rest_windows.get(unit.id) == unit.spell_choice_revision
                if unit.id in hunter_windows:
                    unit.hunter_rest_pending = False
                if unit.id in mastery_windows and unit.mastery_rest_pending:
                    unit.mastery_rest_pending = False
                    unit.spell_choice_revision += 1
                if close_spells:
                    unit.spell_rest_pending = False
                    unit.spell_choice_revision += 1
            if self.mode == "explore" and action.action_id.startswith(
                ("search:", "examine:", "solve:", "open:", "interact:")
            ):
                self._elapse(10)  # One minute for a physical exploration task.
            self._commit_log_batch(start)
            self._sync_projection_state()
            return self.to_state()
        if self.mode != "combat":
            raise ValueError("That action is only valid in combat")
        if isinstance(action, EscapeAction):
            self.game.apply(action)
        self._apply_combat_torch_events()
        if getattr(self.game, "w4_food_offered", False):
            self._consume_food()
            self.game.w4_food_offered = False
            self.game.w4_has_food = self._has_food()
            self._sync_party_hp()
            self._sync_projection_state()
            return self.to_state()
        previous_round = self.game.round_number
        previous_elapsed = self.elapsed_rounds
        self.game.apply(action)
        self._apply_combat_torch_events()
        if getattr(self.game, "w4_food_offered", False):
            self._consume_food()
            self.game.w4_food_offered = False
            self.game.w4_has_food = self._has_food()
        for key, items in self.game.interaction_loot.items():
            self._source(f'interaction.{self.game.arena_encounter_id}.{key}', 'Items recovered during combat', items)
        if self.game.environment_events and self.game.arena_encounter_id:
            encounter = next(e for e in self.ir.encounters if e.id == self.game.arena_encounter_id)
            if 'thunderwave_noise' in self.game.environment_events:
                from adventure.world_spells_l4_l6.private_sanctum import sanctum_blocks

                if not sanctum_blocks(self, "sound", location_id=self.location_id, crosses_boundary=True):
                    for flag in encounter.thunderwave_noise_flags:
                        self._set_flag(flag)
            self.game.environment_events.clear()
        if self.game.initiative_order:
            # A round is six seconds, not one hero's End Turn. Enemy playback
            # can cross the boundary too. Count the final partial round once.
            self.elapsed_rounds += max(0, self.game.round_number - max(1, previous_round))
            if (self.game.combat_over or getattr(self.game, "recall_departure", None)) and self.game.round_number:
                self.elapsed_rounds += 1
                self.game._aid_finish_elapsed_round(self.elapsed_rounds)
        elif action.type == "end_turn":
            self.elapsed_rounds += 1
        self._tick_creature_spell_effects(self.elapsed_rounds - previous_elapsed,
            exclude_prefix=f'{self.game.arena_encounter_id}:')
        self._tick_lights(self.elapsed_rounds - previous_elapsed)
        self._sync_party_hp()
        if departure := getattr(self.game, "recall_departure", None):
            from adventure.world_spells_l4_l6.word_of_recall import arrive
            self.game.recall_departure = None
            destination = self.game.plant_departure
            self._finish_combat(recalled=True)
            arrive(self, departure, destination=destination)
        elif self.game.combat_over:
            self._finish_combat()
        self._sync_projection_state()
        return self.to_state()

    def _sync_party_hp(self) -> None:
        if self.mode == 'combat':
            self._sync_combat_items()
        from copy import deepcopy
        # A removed combatant must not regain an old charm when its encounter
        # is loaded again. Clear only this active arena's nonparty snapshot.
        if self.game.arena_encounter_id and self.game.units:
            prefix = f'{self.game.arena_encounter_id}:'
            for key in list(self.creature_spell_effects):
                if key.startswith(prefix):
                    del self.creature_spell_effects[key]
        for unit in self.game.units.values():
            if unit.controller != 'ai':
                continue
            key = f'{self.game.arena_encounter_id}:{unit.id}'
            effects = [e for e in unit.status_sources if e['spell'] in {'animal_friendship', 'geas'}]
            if effects and not unit.dead:
                self.creature_spell_effects[key] = deepcopy(effects)
            else:
                self.creature_spell_effects.pop(key, None)
        for unit_id in list(self.party_hp):
            unit = self.game.units.get(unit_id)
            if unit is None:
                continue
            self.party_hp[unit_id] = (unit.hp, unit.hp_max)
            self.party_combatants[unit_id] = durable_copy(unit)
        for slot in self.party_slots:
            if slot.record is None or slot.id not in self.party_hp:
                continue
            hp, hp_max = self.party_hp[slot.id]
            slot.record.hp = hp
            slot.record.hp_max = hp_max
            saved_unit = self.party_combatants.get(slot.id)
            if saved_unit is not None:
                from srd.spells_l4_l6.magic_jar import own, possessing
                if possessing(saved_unit):  # The record keeps the hero's own body, not the host's.
                    slot.record.hp, slot.record.hp_max = own(saved_unit, "hp"), own(saved_unit, "hp_max")
                slot.record.familiar_state = dict(saved_unit.familiar_state)
                from srd.c5_scrolls import sync_unit_scrolls_to_record
                sync_unit_scrolls_to_record(saved_unit, slot.record)

    def _living_party(self) -> bool:
        return any(hp > 0 for hp, _mx in self.party_hp.values())

    def _fresh_party(self) -> dict[str, Unit]:
        units = {unit.id: unit for unit in _party_units(
            [(0, 0)] * len(self.party_slots), "S", self.party_hp,
            self.party_slots, 1,
        )}
        for unit_id, unit in units.items():
            saved = self.party_combatants.get(unit_id)
            if saved is not None:
                advance_level(unit, saved.class_level)
        return units

    def _resource_units(self) -> dict[str, Unit]:
        """World owns resources even when clear_arena() removes every grid unit.

        Legacy checkpoints have no resource data and initialize once at capacity.
        Newly acquired level capacity is added without replenishing spent slots.
        """
        if getattr(self, "_projecting", False):
            return _read_resource_units(self)
        if any(slot.id not in self.party_combatants for slot in self.party_slots):
            for unit_id, unit in self._fresh_party().items():
                slot = next((slot for slot in self.party_slots if slot.id == unit_id), None)
                if unit_id not in self.party_combatants and slot is not None and slot.record is not None:
                    # _party_units overlays the saved HP bag after reconstructing
                    # a character. Restore its migration marker with that HP.
                    unit.draconic_hp_levels = slot.record.draconic_hp_levels
                self.party_combatants.setdefault(unit_id, durable_copy(unit))
        # Older resource snapshots can predate separate selections even when a
        # saved character exists. Normalize once without resetting its resources.
        for slot in self.party_slots:
            unit = self.party_combatants.get(slot.id)
            if slot.record is not None and unit is not None and unit.armor_category == 'unknown':
                from srd.equipment import ARMOR
                armor = ARMOR.get(slot.record.equipped.armor)
                unit.armor_category = armor.category if armor else 'none'
            if slot.record is not None and unit is not None and unit.spell_selection is None:
                from srd.character import unit_from_character
                from srd.spell_access import grant_selection
                normalized = unit_from_character(slot.record, (0, 0), 'S')
                unit.spell_selection = normalized.spell_selection
                unit.spell_selection_level = normalized.spell_selection_level
                grant_selection(unit)
        for unit_id, unit in self.party_combatants.items():
            unit.hp, unit.hp_max = self.party_hp[unit_id]
            from srd.feature_rules import sync_subclass_passives
            sync_subclass_passives(unit)
            self.party_hp[unit_id] = (unit.hp, unit.hp_max)
            # Authored treatment updates the world HP bag. Do not carry its old
            # zero-HP presentation marker into a save or the next arena. This
            # also repairs older checkpoints with positive HP plus "downed".
            if unit.hp > 0 and ("downed" in unit.conditions or any(
                source['spell'] == 'zero_hp' for source in unit.status_sources
            )):
                from srd.dying import recover_consciousness
                recover_consciousness(unit)
                stand_outside_combat(unit)  # Exploration has no movement economy.
        return self.party_combatants

    def _tick_creature_spell_effects(self, rounds: int, *, exclude_prefix: str = '') -> None:
        for key, effects in list(self.creature_spell_effects.items()):
            if exclude_prefix and key.startswith(exclude_prefix):
                continue
            for effect in effects:
                effect['rounds'] = max(0, effect['rounds'] - rounds)
            remaining = [effect for effect in effects if effect['rounds'] > 0]
            if remaining:
                self.creature_spell_effects[key] = remaining
            else:
                del self.creature_spell_effects[key]

    def _elapse(self, rounds: int) -> None:
        """Original exploration clock; effect ticks reuse the combat resolver.

        SRD 5.2 Playing the Game → Combat (6 seconds); Spell Descriptions.
        No browser timers, random encounters, or changes to arena action economy.
        """
        if rounds <= 0:
            return
        had_disk = self._w4_floating_disk_capacity_lb() > 0
        self._tick_creature_spell_effects(rounds)
        self._tick_lights(rounds)
        self._w4_tick_survival_effects(rounds)
        self._w4_tick_ward_effects(rounds)
        self._w4_tick_social_effects(rounds)
        self._w4_tick_illusion_effects(rounds)
        self._w5_tick_l3_effects(rounds)
        self._w5_l4_l6_tick_effects(rounds)
        self._tick_authored_conditions(rounds)
        # Diagnostic scenery must not consume the exploration's actual RNG.
        simulation = GameSession(rng=random.Random(0))
        simulation.clear_arena()
        simulation.rng = self.rng
        simulation.units = self._resource_units()
        simulation.campaign_round_origin = self.elapsed_rounds
        from functools import partial
        from adventure.world_spells_l4_l6.move_earth import complete_world_change
        simulation.complete_move_earth = partial(complete_world_change, self)
        from srd.barbarian import end_turn as barbarian_end_turn, raging as barbarian_raging, start_turn as barbarian_start_turn
        # Tick only while effects exist; no hour-sized loops on an unbuffed party.
        # Permanent (Continual Flame) and O(1)-ticked (Gentle Repose, Arcanist's Magic Aura) sources are skipped here.
        for offset in range(rounds):
            if not any(
                u.concentrating_ability
                or u.timed_conditions
                or any(
                    not e.get('permanent')
                    and e.get('spell') not in {'continual_flame', 'gentle_repose', 'arcanists_magic_aura'}
                    for e in u.status_sources
                )
                or {'rage', 'reckless_attack'}.intersection(u.conditions)
                for u in simulation.units.values()
            ):
                break
            for unit in simulation.units.values():
                barbarian_start_turn(unit)
                if unit.feature_uses.get('rage_sustained') and barbarian_raging(unit):
                    # Exploration Primal Knowledge Rage is sustained each round up to its 10-min limit.
                    unit.feature_uses['rage_end_countdown'] = 2
                barbarian_end_turn(unit)
                from srd.dying import death_save
                death_save(unit, self.dice)
            simulation._tick_concentration("player")
            simulation._tick_timed_conditions("player")
            simulation._status_tick("player")
            simulation._status_tick("ai")
            simulation._status_tick("player", end=True)
            simulation._status_tick("ai", end=True)
            simulation._aid_finish_elapsed_round(self.elapsed_rounds + offset + 1)
        from adventure.world_spells_l4_l6.mislead import sync_mislead_clock
        sync_mislead_clock(self, simulation.units)
        for unit_id, unit in simulation.units.items():
            # Exploration has no movement economy: a conscious hero stands.
            stand_outside_combat(unit)
            self.party_hp[unit_id] = (unit.hp, unit.hp_max)
        if had_disk and self._w4_floating_disk_capacity_lb() <= 0:
            overload = " The party is now overloaded." if self._overloaded() else ""
            self._note_learned(f"Floating Disk vanishes after 1 hour; everything on it settles to the ground.{overload}")
        previous_day = self.elapsed_rounds // (24 * ROUNDS_PER_HOUR)
        self.elapsed_rounds += rounds
        self._reaction_reset_on("elapsed_rounds")
        dawns = self.elapsed_rounds // (24 * ROUNDS_PER_HOUR) - previous_day
        if self.inventory.get("item.wand", 0) > 0:
            # Magic Items → Wand of Magic Missiles, rules/SRD_CC_v5.2.pdf.
            for _ in range(dawns):
                self.wand_charges = min(7, self.wand_charges + self.dice.roll(1, 6) + 1)
        if self.clock_started and self.ir.clock is not None:
            halfdays, self.clock_remainder_rounds = divmod(
                self.clock_remainder_rounds + rounds, 12 * ROUNDS_PER_HOUR)
            self._advance_deadline(halfdays)
        if not self._living_party():
            self.quest_failed = True
            self._set_flag("flag.party_wiped")

    def _rest_duration(self) -> int:
        # Rules Glossary → Long Rest, rules/SRD_CC_v5.2.pdf: 16 hours before
        # starting another rest. The UI explicitly includes any waiting time.
        wait = 0 if self.last_rest_round is None else max(
            0, self.last_rest_round + 16 * ROUNDS_PER_HOUR - self.elapsed_rounds)
        return wait + max(8, self._location().rest_hours) * ROUNDS_PER_HOUR

    def _rest_action(self) -> list[WorldActionView]:
        return project_rest_action(self)

    def _long_rest(self) -> None:
        self._utility_prompt = None
        action = self._rest_action()
        if not action or not action[0].enabled:
            raise ValueError("Rest is not available here")
        duration = self._rest_duration()
        self.currency -= self._location().rest_cost_gp
        simulation = GameSession(rng=self.rng)
        simulation.units = self._resource_units()
        for unit in simulation.units.values():
            # Sleeping breaks Concentration (Rules Glossary → Unconscious).
            simulation._end_concentration(unit.id)
            if unit.wild_shape_backup:
                simulation._leave_wild_shape(unit)
                unit.timed_conditions.pop("wild_shape", None)
        self._elapse(duration)
        if self.quest_failed:
            self._note_learned("Time runs out before the party can recover.")
            return
        fresh = self._fresh_party()
        for unit_id, unit in self._resource_units().items():
            recover(unit, fresh[unit_id])
            from srd.mastery import capacity
            if unit.hp > 0 and capacity(unit.class_kit, unit.class_level):
                unit.mastery_rest_pending = True
                unit.spell_choice_revision += 1
            if unit.spell_selection is not None and unit.class_kit in {'wizard', 'cleric', 'druid', 'paladin', 'ranger'}:
                unit.spell_rest_pending = True
                unit.spell_choice_revision += 1
            self.party_hp[unit_id] = (unit.hp, unit.hp_max)
        self.last_rest_round = self.elapsed_rounds
        self._clear_authored_conditions_on("long_rest")
        self._reaction_reset_on("long_rest")
        self._note_learned("Long rest complete. Resting heroes recover HP, spell slots, and limited abilities.")

    def _short_rest_actions(self) -> list[WorldActionView]:
        return project_short_rest_actions(self)

    def _short_rest(self, action_id: str) -> None:
        self._utility_prompt = None
        from adventure.resources import recover_short_rest, spend_hit_die
        if action_id == 'short-rest:start':
            via_rope_trick = not self._location().rest_allowed and self._w4_rope_trick_active_here() is not None
            if not self._location().rest_allowed and not via_rope_trick:
                raise ValueError('Short rest is not available here.')
            eligible = [u.id for u in self._resource_units().values() if u.hp > 0]
            self._elapse(ROUNDS_PER_HOUR)
            if via_rope_trick:
                self._w4_clear_rope_trick()
            if self.quest_failed:
                self._note_learned('Time runs out before the party can recover.')
                return
            self.short_rest_unit_ids = eligible
            for unit_id in eligible:
                recover_short_rest(self._resource_units()[unit_id])
            self._clear_authored_conditions_on("short_rest")
            self._reaction_reset_on("short_rest")
            if via_rope_trick:
                self._note_learned(
                    'Short rest inside Rope Trick complete (1 hour). The extradimensional portal closes '
                    'safely; class uses recover and you may spend Hit Point Dice.'
                )
            else:
                self._note_learned('Short rest complete. Class uses recover; spend Hit Point Dice individually if needed.')
        elif action_id == 'short-rest:finish':
            self.short_rest_unit_ids = []
        elif action_id.startswith('short-rest:prayer_of_healing:'):
            # Spell Descriptions → Prayer of Healing p155, rules/SRD_CC_v5.2.pdf.
            from srd.abilities import granted_ability_ids_for
            from srd.c5_slots import available_ranks
            from srd.feature_rules import is_subclass
            caster_id, raw_rank = action_id.removeprefix('short-rest:prayer_of_healing:').rsplit(':', 1)
            rank = int(raw_rank)
            units = self._resource_units()
            caster = units.get(caster_id)
            if caster is None or caster.hp <= 0 or caster.dead:
                raise ValueError('That caster cannot cast Prayer of Healing.')
            from srd.w7_equipment import UNTRAINED_ARMOR_CAST_REASON, unit_untrained_armor
            if unit_untrained_armor(caster):
                raise ValueError(UNTRAINED_ARMOR_CAST_REASON)
            if any({'searing_smite', 'acid_arrow'} & set(u.conditions) for u in units.values()):
                raise ValueError('Ongoing damage prevents resting.')
            if any(u.wild_shape_backup for u in units.values()):
                raise ValueError('Return to normal form before resting.')
            if 'prayer_of_healing' not in granted_ability_ids_for(caster):
                raise ValueError(f'{caster.name} does not have Prayer of Healing prepared.')
            if rank < 2 or rank not in available_ranks(caster, 2, ability_id='prayer_of_healing'):
                raise ValueError(f'{caster.name} has no level-{rank} spell slot left.')
            from srd.spells_l4_l6.magic_jar import soul_only
            eligible = [
                u for u in units.values()
                if u.hp > 0 and not u.dead and not u.feature_uses.get('prayer_of_healing_rested', 0) and not soul_only(u)
            ][:5]
            if not eligible:
                raise ValueError('All living party members already benefited from Prayer of Healing since their last Long Rest.')
            from srd.epic_boons import spend_cast_spell_slot
            spend_cast_spell_slot(caster, rank, self.rng, log_fn=self._note_learned)
            self._elapse(100)  # 10 minutes = 100 six-second rounds
            if self.quest_failed:
                self._note_learned('Time runs out before Prayer of Healing completes.')
                return
            rolled = self.dice.roll(rank, 8)
            disciple = (2 + rank) if is_subclass(caster, 'cleric', 'life_domain') else 0
            healing = rolled + disciple
            healed_ids: list[str] = []
            for member in eligible:
                if member.hp <= 0 or member.dead:
                    continue
                gained = min(healing, member.hp_max - member.hp)
                member.hp += gained
                self.party_hp[member.id] = (member.hp, member.hp_max)
                recover_short_rest(member)
                member.feature_uses['prayer_of_healing_rested'] = 1
                healed_ids.append(member.id)
            self.short_rest_unit_ids = healed_ids
            self._clear_authored_conditions_on("short_rest")
            self._clear_authored_conditions_on("magical_healing")
            self._reaction_reset_on("short_rest")
            life_note = f' (+{disciple} Disciple of Life)' if disciple else ''
            self._note_learned(
                f'{caster.name} casts Prayer of Healing (L{rank} slot, 10 min): {len(healed_ids)} '
                f'{"hero gains" if len(healed_ids) == 1 else "heroes gain"} Short Rest benefits and regain up to {healing} HP{life_note}.'
            )
            self._w4_finish_cast_reactions(caster, "prayer_of_healing")
        elif action_id.startswith('short-rest:restoration:'):
            from srd.c5_sorcerer import use_restoration
            unit_id, raw_amount = action_id.removeprefix('short-rest:restoration:').rsplit(':', 1)
            if unit_id not in self.short_rest_unit_ids:
                raise ValueError('That character is not resting.')
            unit = self._resource_units().get(unit_id)
            if unit is None:
                raise ValueError('That character is not resting.')
            amount = int(raw_amount)
            use_restoration(unit, amount)
            self._note_learned(f'{unit.name} regains {amount} Sorcery Point' + ('s' if amount != 1 else '') + ' with Sorcerous Restoration.')
        elif action_id.startswith('short-rest:arcane:'):
            from adventure.resources import use_arcane_recovery
            rest_tail = action_id.removeprefix('short-rest:arcane:')
            parts = rest_tail.split(':')
            if len(parts) >= 4 and parts[-3].isdigit() and parts[-2].isdigit() and parts[-1].isdigit():
                unit_id = ':'.join(parts[:-3])
                first, second, third = int(parts[-3]), int(parts[-2]), int(parts[-1])
            else:
                unit_id, raw_first, raw_second = rest_tail.rsplit(':', 2)
                first, second, third = int(raw_first), int(raw_second), 0
            if unit_id not in self.short_rest_unit_ids:
                raise ValueError('That character is not resting.')
            unit = self._resource_units()[unit_id]
            use_arcane_recovery(unit, first, second, third)
            self._note_learned(f'{unit.name} uses Arcane Recovery.')
        else:
            unit_id = action_id.removeprefix('short-rest:die:')
            if unit_id not in self.short_rest_unit_ids:
                raise ValueError('That character is not resting.')
            unit = self._resource_units()[unit_id]
            gained = spend_hit_die(unit, self.dice)
            self.party_hp[unit.id] = (unit.hp, unit.hp_max)
            self._note_learned(f'{unit.name} spends a Hit Point Die and regains {gained} HP ({unit.hp}/{unit.hp_max}).')

    def _party_actors(self) -> list[Unit | CharacterRecord]:
        return [unit for unit in self._resource_units().values() if unit.hp > 0]

    def _effective_skill_score(self, actor: Unit | CharacterRecord, skill: str) -> tuple[int, bool]:
        """Return (ranking_score, use_primal_knowledge) for choosing a party skill roller."""
        from srd.barbarian import can_use_primal_knowledge
        from srd.checks import ability_for
        from srd.dice import ability_modifier

        base = check_bonus(actor, skill)
        if isinstance(actor, Unit) and can_use_primal_knowledge(actor, skill):
            pk_mod = base + ability_modifier(actor.strength) - ability_modifier(getattr(actor, ability_for(skill)))
            # Advantage is roughly +3.3 on d20; pick Primal Knowledge whenever STR+Adv beats normal.
            if pk_mod + 3 >= base:
                return pk_mod + 3, True
        adv_bonus = 3 if (
            isinstance(actor, Unit)
            and (
                (skill == "intimidation" and "thaumaturgy" in actor.conditions)
                or (skill in {"deception", "performance"} and self._w4_disguise_active_for(actor) is not None)
            )
        ) else 0
        return base + adv_bonus, False

    def _best_skill_actor(self, skill: str) -> Unit | CharacterRecord | None:
        actors = self._party_actors()
        if not actors:
            return None
        return max(actors, key=lambda actor: self._effective_skill_score(actor, skill)[0])

    def _roll_party_skill(self, skill: str, dc: int, *, disadvantage: bool = False):
        actor = self._best_skill_actor(skill)
        if actor is None:
            from srd.checks import resolve_ability_check

            return resolve_ability_check(self.dice, 10, dc=dc, disadvantage=disadvantage)
        from srd.checks import ability_for
        from srd.wave_b import enhance_ability_adv, pass_without_trace_bonus
        from srd.wave_d import has_heat_metal_disadv
        from srd.w7_equipment import unit_stealth_disadvantage, unit_untrained_armor
        roster = self._party_actors()
        _, use_pk = self._effective_skill_score(actor, skill)
        ab_name = "strength" if use_pk else ability_for(skill)
        extra_bonus = pass_without_trace_bonus(actor, roster) if skill == "stealth" and isinstance(actor, Unit) else 0
        enthrall_adv = skill in {"stealth", "sleight_of_hand"} and self._w4_enthrall_active_here() is not None
        zot_row = self._w4_zone_of_truth_active_here() if skill == "insight" else None
        zot_adv = bool(zot_row and zot_row.get("bound"))
        mi_row = self._w4_minor_illusion_active_here()
        mi_adv = bool(
            mi_row is not None
            and (
                skill == "stealth"
                or (skill == "sleight_of_hand" and mi_row.get("mode") == "sound")
            )
        )
        si_adv = skill in {"stealth", "deception"} and self._w4_silent_image_active_here() is not None
        disguise_self_adv = (
            skill in {"deception", "performance"}
            and self._w4_disguise_active_for(actor) is not None
        )
        alter_self_adv = (
            skill in {"deception", "performance"}
            and not disguise_self_adv
            and self._w4_alter_self_active_for(actor) is not None
        )
        disguise_adv = disguise_self_adv or alter_self_adv
        noise_spec = self._authored_noise_spec()
        noise_stealth_adv = bool(noise_spec is not None and noise_spec.stealth_advantage and skill == "stealth")
        noise_perc_dis = bool(noise_spec is not None and noise_spec.perception_hearing_disadvantage and skill == "perception")
        if noise_spec is not None and skill == "perception" and noise_spec.penalty_modifier:
            extra_bonus += noise_spec.penalty_modifier
        cond_dis, cond_tags = self._authored_condition_disadvantage(ability=ab_name, skill=skill)
        adv = (
            enthrall_adv
            or zot_adv
            or mi_adv
            or si_adv
            or disguise_adv
            or noise_stealth_adv
            or (
                isinstance(actor, Unit)
                and (
                    enhance_ability_adv(actor, ab_name)
                    or (ab_name == "strength" and "enlarged" in actor.conditions)
                )
            )
        )
        dis = disadvantage or noise_perc_dis or cond_dis or (
            isinstance(actor, Unit) and (
                has_heat_metal_disadv(actor)
                or (ab_name == "strength" and "reduced" in actor.conditions)
                or (ab_name in {"strength", "dexterity"} and unit_untrained_armor(actor))
                or (skill == "stealth" and unit_stealth_disadvantage(actor))
            )
        )
        result = resolve_skill_check(
            self.dice, actor, skill, dc=dc, disadvantage=dis, advantage=adv,
            extra_bonus=extra_bonus, roster=roster, primal_knowledge=use_pk,
        )
        name = getattr(actor, "name", "Someone")
        label = skill_label(skill)
        outcome = "success" if result.success else "failure"
        tags: list[str] = []
        if use_pk:
            tags.append("Primal Knowledge: Strength, Advantage")
        elif isinstance(actor, Unit) and skill == "intimidation" and "thaumaturgy" in actor.conditions:
            tags.append("Thaumaturgy Booming Voice: Advantage")
        if enthrall_adv:
            tags.append("Enthrall (-10 listener Perception): Advantage")
        if zot_adv:
            tags.append("Zone of Truth: Advantage")
        if mi_adv:
            tags.append("Minor Illusion: Advantage")
        if si_adv:
            tags.append("Silent Image: Advantage")
        if disguise_self_adv:
            tags.append("Disguise Self: Advantage")
        elif alter_self_adv:
            tags.append("Alter Self: Advantage")
        if noise_stealth_adv:
            tags.append("Roaring noise: Stealth Advantage")
        if noise_perc_dis:
            tags.append("Roaring noise: Perception Disadvantage")
        tags.extend(cond_tags)
        tag_text = f" [{'; '.join(tags)}]" if tags else ""
        self._note_learned(
            f"{name} {label}{tag_text} {result.d20}{result.modifier:+d} = {result.total} vs DC {dc} ({outcome})."
        )
        return result

    def _best_score(self, ability: str) -> int:
        scores: list[int] = []
        for slot in self.party_slots:
            hp, _mx = self.party_hp[slot.id]
            if hp <= 0:
                continue
            if slot.record is not None:
                scores.append(getattr(slot.record, ability))
                continue
            unit = apply_sheet(
                Unit(
                    id=slot.id,
                    name=slot.name,
                    kind=slot.kind,
                    controller="player",
                    position=Vec3(x=0, y=0, z=0),
                )
            )
            scores.append(getattr(unit, ability))
        return max(scores) if scores else 10

    def _note(
        self,
        text: str,
        *,
        heading: str | None = None,
        rank: int = 0,
    ) -> None:
        self.log.append(text)
        label = (heading or "").strip()
        if label and rank >= self._batch_heading_rank:
            self._batch_heading = label
            self._batch_heading_rank = rank

    def _note_learned(self, text: str) -> None:
        self._note(text, heading=HEADING_LEARNED, rank=_RANK_LEARNED)

    def _note_entered(self, location_name: str) -> None:
        self._note(
            f"{location_name}.",
            heading=HEADING_ENTERED,
            rank=_RANK_ENTERED,
        )

    def _note_fight(self, text: str) -> None:
        self._note(text, heading=HEADING_FIGHT, rank=_RANK_FIGHT)

    def _note_speech(self, speaker_name: str, text: str) -> None:
        self._note(
            text,
            heading=information_from_heading(speaker_name),
            rank=_RANK_SPEECH,
        )

    def note_realization(self, character_name: str, text: str) -> None:
        """Heading contract for a future Perception slice. No mill caller."""
        self._note(
            text,
            heading=suddenly_realizes_heading(character_name),
            rank=_RANK_REALIZES,
        )

    def _commit_log_batch(self, start: int) -> None:
        if len(self.log) > start:
            self.log_new_start = start
            heading = (self._batch_heading or "").strip()
            self.log_new_heading = heading or None
        self._batch_heading = None
        self._batch_heading_rank = 0

    def _has_item(self, item_id: str) -> bool:
        return self.inventory.get(item_id, 0) > 0

    def _has_food(self) -> bool:
        return any(
            self.item_types.get(item_id) == FOOD_TYPE and qty > 0
            for item_id, qty in self.inventory.items()
        )

    def _consume_food(self) -> None:
        for item_id, qty in list(self.inventory.items()):
            if self.item_types.get(item_id) == FOOD_TYPE and qty > 0:
                self.inventory[item_id] = qty - 1
                if self.inventory[item_id] <= 0:
                    del self.inventory[item_id]
                return
        raise ValueError("No food")

    def _grant_item(self, item_id: str, qty: int = 1) -> None:
        if qty > 1:
            for _ in range(qty):
                self._grant_item(item_id)
            return
        if qty > 0 and self.item_types.get(item_id) != 'currency' and not self._can_carry(item_id):
            key = 'overflow.' + self.location_id
            self._source(key, 'Supplies left here', [])
            stock = self.equipment_state['sources'][key]['items']
            stock[item_id] = stock.get(item_id, 0) + qty
            self._note_learned('Too heavy to carry; the supplies remain here.')
            return
        if item_id == "item.silver_sixty":
            self.currency += self.ir.item(item_id).value or 60
            self._note_learned("Sixty silver, counted out.")
            return
        item = self.ir.item(item_id) if item_id in {i.id for i in self.ir.items} else None
        if item is not None and item.type == "currency":
            self.currency += item.value or item.value_gp or 0
            self._note_learned(f"{item.value or item.value_gp} gp.")
            return
        if item_id == 'item.wand' and self.inventory.get(item_id, 0) > 0:
            self._note_learned('The party already owns the Wand of Magic Missiles; its charges are unchanged.')
            return
        self.inventory[item_id] = self.inventory.get(item_id, 0) + qty
        if item is not None and qty > 0:
            for reveal in item.map_reveals:
                self.map_known[reveal.location] = reveal.label or self.ir.location(reveal.location).name
                if reveal.detail == "mapped":
                    self.map_mapped.add(reveal.location)
        self._note_learned(f"Taken: {self.item_names.get(item_id, item_id)}.")
        if item_id == "item.ledger":
            self._set_flag("flag.knows_kessel")
        if item_id == "item.wand":
            self.inventory[item_id] = 1
            self.wand_charges = 7
            self.wand_bearer_id = None

    def _award(self, event_id: str, amount: int | None = None) -> None:
        if event_id in self.xp_awarded:
            return
        xp = amount if amount is not None else EVENT_XP.get(event_id, 0)
        if xp <= 0:
            return
        self.xp_awarded.add(event_id)
        self.party_xp += xp
        if self.hero_xp is not None:
            share, self.xp_remainder = divmod(xp + self.xp_remainder, len(self.party_slots))
            for slot in self.party_slots:
                self.hero_xp[slot.id] = self.hero_xp.get(slot.id, 0) + share
        self._apply_levels()

    def _earned_level(self, unit_id: str) -> int:
        if self.hero_xp is None:
            return self.party_level
        earned = min(MAX_ADVANCEMENT_LEVEL, level_for_xp(self.hero_xp.get(unit_id, 0), 1))
        if not self._is_mill() and not self.quest_rewarded:
            earned = min(earned, max(2, self.entry_earned_levels.get(unit_id, 1)))
        return earned

    def _advancement_view(self, unit: Unit):
        return project_advancement_view(self, unit)

    def _spoken(self, node: DialogueNode) -> str:
        return project_spoken_line(self, node)

    def _apply_levels(self) -> None:
        # Level Advancement, rules/SRD_CC_v5.2.pdf. XP unlocks a review;
        # individual confirmation outside combat is the user-approved adaptation.
        nxt = min(MAX_ADVANCEMENT_LEVEL, level_for_xp(self.party_xp, max(1, len(self.party_slots))))
        # L3 is settle-up only (party fights Vale at 2). Character Advancement
        # thresholds still live in progression.py.
        if not self._is_mill() and not self.quest_rewarded:
            nxt = min(nxt, 2)
        while self.party_level < nxt:
            self.party_level += 1
            self._note_learned(f"Level {self.party_level} is ready. Open a character's level-up review outside combat.")

    def _refresh_gate(self) -> None:
        for gate in self.ir.gates:
            if gate.id in self.open_gates:
                continue
            held = [item for item in gate.from_ if item in self.clues]
            if len(held) >= gate.requires_any_n:
                self.open_gates.add(gate.id)
                self._apply_effects(gate.on_satisfied)
                if gate.xp > 0:
                    self._award(gate.id, gate.xp)
                if gate.satisfied_text:
                    self._note_learned(gate.satisfied_text)
                if gate.id == "gate.mine_located":
                    self._set_flag("flag.mine_known")
                    self._award("gate.mine_located")
                    if not gate.satisfied_text:
                        self._note_learned("The old Ridgewater mine is east of the village.")
                self._refresh_quest()

    def _set_flag(self, flag: str) -> None:
        if flag in self.flags:
            return
        self.flags.add(flag)
        self._reaction_reset_on("flag_set", flag=flag)
        self._refresh_quest()

    def _eval_condition(self, condition: IRCondition) -> tuple[bool, str | None]:
        if isinstance(condition, AlwaysCondition):
            return True, None
        if isinstance(condition, FlagCondition):
            ok = (condition.flag in self.flags) == condition.value
            return ok, None if ok else "Requirement not met"
        if isinstance(condition, HasItemCondition):
            ok = self._has_item(condition.item)
            name = self.item_names.get(condition.item, condition.item)
            return ok, None if ok else f"Need {name}"
        if isinstance(condition, HasItemTypeCondition):
            if condition.item_type == FOOD_TYPE:
                ok = self._has_food()
                return ok, None if ok else "No food"
            ok = any(
                qty > 0 and self.item_types.get(item_id) == condition.item_type
                for item_id, qty in self.inventory.items()
            )
            return ok, None if ok else f"No {condition.item_type}"
        if isinstance(condition, HasCurrencyCondition):
            ok = self.currency >= condition.amount
            return ok, None if ok else f"Need {condition.amount} gp"
        if isinstance(condition, HasClueCondition):
            ok = condition.clue in self.clues
            return ok, None if ok else "Need evidence"
        if isinstance(condition, HasClueAnyCondition):
            ok = any(item in self.clues for item in condition.clues)
            return ok, None if ok else "Need evidence"
        if isinstance(condition, HasKnowledgeCondition):
            ok = condition.knowledge in self.knowledge
            return ok, None if ok else "You have not learned that information"
        if isinstance(condition, GateOpenCondition):
            ok = condition.gate in self.open_gates
            return ok, None if ok else "Way not yet known"
        if isinstance(condition, QuestStateCondition):
            current = self.quest_states.get(condition.quest, "unaccepted")
            ok = current == condition.state
            return ok, None if ok else "Quest requirement not met"
        if isinstance(condition, EncounterClearedCondition):
            ok = condition.encounter in self.cleared_encounters
            return ok, None if ok else "Threat not yet cleared"
        if isinstance(condition, ReactionAlertCondition):
            ok = self._reaction_alert_at_least(condition.witness, condition.min_level)
            return ok, None if ok else "Witness alert requirement not met"
        if isinstance(condition, AllCondition):
            for child in condition.conditions:
                ok, reason = self._eval_condition(child)
                if not ok:
                    return False, reason
            return True, None
        if isinstance(condition, AnyCondition):
            first_reason: str | None = None
            for child in condition.conditions:
                ok, reason = self._eval_condition(child)
                if ok:
                    return True, None
                if first_reason is None:
                    first_reason = reason
            return False, first_reason or "Requirement not met"
        if isinstance(condition, NotCondition):
            ok, _ = self._eval_condition(condition.condition)
            return (not ok), None if not ok else "Requirement not met"
        raise ValueError(f"Unsupported condition op in current runtime: {condition.op}")

    def _consume_item_type(self, item_type: str, count: int = 1) -> None:
        if item_type == FOOD_TYPE:
            for _ in range(count):
                self._consume_food()
            return
        for _ in range(count):
            match = next(
                (
                    item_id
                    for item_id, qty in self.inventory.items()
                    if qty > 0 and self.item_types.get(item_id) == item_type
                ),
                None,
            )
            if match is None:
                raise ValueError(f"No {item_type}")
            self.inventory[match] -= 1
            if self.inventory[match] <= 0:
                self.inventory.pop(match, None)

    def _apply_effects(self, effects: Sequence[IREffect]) -> None:
        for effect in effects:
            if isinstance(effect, SetFlagEffect):
                if effect.value:
                    self._set_flag(effect.flag)
                else:
                    self.flags.discard(effect.flag)
            elif isinstance(effect, ClearFlagEffect):
                self.flags.discard(effect.flag)
            elif isinstance(effect, GrantCurrencyEffect):
                self.currency += effect.amount
                note = effect.note or (
                    f"The reeve's purse: {effect.amount} silver."
                    if self._is_mill()
                    else f"Received {effect.amount} {effect.unit}."
                )
                self._note_learned(note)
            elif isinstance(effect, SpendCurrencyEffect):
                if self.currency < effect.amount:
                    raise ValueError("Not enough coin")
                self.currency -= effect.amount
            elif isinstance(effect, GrantItemEffect):
                for _ in range(effect.count):
                    self._grant_item(effect.item)
            elif isinstance(effect, ConsumeItemEffect):
                if effect.item is not None:
                    if self.inventory.get(effect.item, 0) < effect.count:
                        raise ValueError("Missing item")
                    self.inventory[effect.item] -= effect.count
                    if self.inventory[effect.item] <= 0:
                        self.inventory.pop(effect.item, None)
                elif effect.item_type is not None:
                    self._consume_item_type(effect.item_type, effect.count)
            elif isinstance(effect, GrantKnowledgeEffect):
                self.knowledge.add(effect.knowledge)
            elif isinstance(effect, GrantClueEffect):
                self.clues.add(effect.clue)
                self._refresh_gate()
            elif isinstance(effect, GrantXpEffect):
                self._award(effect.event_id, effect.amount)
            elif isinstance(effect, RevealSiteEffect):
                # Site visibility derives from open gates/flags.
                pass
            elif isinstance(effect, ModifyLocationEffect):
                if effect.water_depth:
                    if effect.location == "loc.undercroft":
                        self._note_learned(
                            f"Water in the undercroft rises to {effect.water_depth}."
                        )
                    else:
                        loc_name = self.ir.location(effect.location).name
                        self._note_learned(
                            f"Water in {loc_name} changes to {effect.water_depth}."
                        )
            elif isinstance(effect, AdvanceClockEffect):
                self._advance_clock(effect.halfdays)
            elif isinstance(effect, ApplyConditionEffect):
                self._record_authored_condition(effect.condition)
            elif isinstance(effect, StartEncounterEffect):
                if effect.encounter not in self.cleared_encounters:
                    self._start_combat(self.ir.encounter(effect.encounter))
            elif isinstance(effect, ClearEncounterEffect):
                self.cleared_encounters.add(effect.encounter)
            elif isinstance(effect, SetOutcomeEffect):
                self._trigger_outcome(effect.outcome)
            elif isinstance(effect, RefuseEffect):
                pass
            else:
                raise ValueError(f"Unsupported effect op in current runtime: {effect.op}")

    def _trigger_outcome(self, outcome_id: str) -> None:
        if outcome_id in self.triggered_outcomes:
            return
        outcome = next((o for o in self.ir.outcomes if o.id == outcome_id), None)
        if outcome is None:
            return
        self.triggered_outcomes.add(outcome_id)
        if outcome.currency_amount > 0:
            self.currency += outcome.currency_amount
        if outcome.xp_amount > 0:
            self._award(f"outcome:{outcome.id}", outcome.xp_amount)
        if outcome.effects:
            self._apply_effects(outcome.effects)
        if outcome.epilogue:
            self._note_learned(outcome.epilogue)

    def _objective_done(self, objective: Objective) -> bool:
        hits: list[bool] = []
        for item in objective.satisfied_by:
            if item.startswith("flag."):
                hits.append(item in self.flags)
            elif item.startswith("gate."):
                hits.append(item in self.open_gates)
            else:
                hits.append(item in self.flags or item in self.open_gates)
        if not hits:
            if objective.type == "rescue":
                return any(state == "returned" for state in self.prisoners.values())
            return False
        if objective.satisfaction_mode == "any":
            return any(hits)
        return all(hits)

    def _refresh_quest(self) -> None:
        if self.ir.quests:
            for index, quest in enumerate(self.ir.quests):
                state = self.quest_states.get(
                    quest.id, "active" if quest.acquisition is None else "unaccepted"
                )
                if state in {"completed", "failed"}:
                    continue
                failed = False
                if quest.failure.all_of and all(f in self.flags for f in quest.failure.all_of):
                    failed = True
                elif quest.failure.any_of and any(f in self.flags for f in quest.failure.any_of):
                    failed = True
                elif quest.failure.condition is not None:
                    ok, _ = self._eval_condition(quest.failure.condition)
                    failed = ok
                if failed:
                    self.quest_states[quest.id] = "failed"
                    if index == 0:
                        self.quest_failed = True
                    self._note_learned(
                        "The party is wiped." if "flag.party_wiped" in self.flags
                        else "The digging runs out the clock." if "flag.too_late" in self.flags
                        else "The quest has failed."
                    )
                    continue
                if state != "active":
                    continue
                required = [
                    objective
                    for objective in quest.objectives
                    if not objective.optional
                ]
                objs_done = all(self._objective_done(obj) for obj in required)
                cond_done = True
                if quest.completion.condition is not None:
                    cond_done, _ = self._eval_condition(quest.completion.condition)
                auto_complete = (
                    quest.auto_complete
                    if quest.auto_complete is not None
                    else (quest.settlement is None and not self._is_hollowbeck())
                )
                if auto_complete and objs_done and cond_done:
                    self.quest_states[quest.id] = "completed"
                    if index == 0:
                        self.quest_rewarded = True
                    self._apply_effects(quest.completion.on_complete)
                    if index == 0:
                        for vignette in self.ir.completion_vignettes:
                            if (
                                all(flag in self.flags for flag in vignette.requires_flags)
                                and not any(flag in self.flags for flag in vignette.excludes_flags)
                            ):
                                self._note_learned(vignette.text)
        for outcome in self.ir.outcomes:
            if outcome.id in self.triggered_outcomes or not outcome.requires:
                continue
            if all(self._eval_condition(cond)[0] for cond in outcome.requires):
                self._trigger_outcome(outcome.id)

    def _location(self) -> Location:
        return self.ir.location(self.location_id)

    def _water_depth(self, location: Location | None = None) -> str:
        loc = location or self._location()
        depth = loc.water_depth
        for flag, value in loc.water_depth_when.items():
            if flag in self.flags:
                depth = value
        return depth

    def _blocked(self, blocked_by: str | None) -> bool:
        if blocked_by is None:
            return False
        if blocked_by.startswith("gate."):
            return blocked_by not in self.open_gates
        if blocked_by.startswith("item."):
            return not self._has_item(blocked_by)
        if blocked_by.startswith("encounter."):
            return blocked_by not in self.cleared_encounters
        if blocked_by.startswith("flag."):
            return blocked_by not in self.flags
        return blocked_by not in self.open_obstacles

    def _world_do(self, action_id: str) -> None:
        if self.quest_failed:
            raise ValueError(self._failure_reason())
        if action_id.startswith("map-travel:"):
            route = self._site_routes().get(action_id.split(":", 1)[1])
            if route is None:
                raise ValueError("No open route through cleared locations")
            for destination in route:
                self._travel(destination)
                if self.mode != "explore" or self.quest_failed:
                    break
            return
        allowed = {
            item.id for item in self._available_actions() if item.enabled
        }
        if action_id not in allowed:
            raise ValueError(f"Action is not available: {action_id}")
        if action_id.startswith('short-rest:'):
            self._short_rest(action_id)
            return
        if action_id.startswith(('spell-', 'primal-knowledge:')):
            self._w4_spell_action(action_id)
            return
        if self._w5_handle_scroll_or_class_action(action_id):
            return
        if action_id.startswith(('trap-search:', 'trap-study:', 'trap-disarm:', 'trap-escape:')):
            self._typed_trap_action(action_id)
            return
        if action_id.startswith('disarm:'):
            self._cache_trap(self.ir.container(action_id.split(':', 1)[1]), disarm=True)
            self._elapse(10)
            return
        if action_id == "rest:long":
            self._long_rest()
            return
        if action_id.startswith("travel:"):
            self._travel(action_id.split(":", 1)[1])
            return
        if action_id.startswith("talk:"):
            self._talk(action_id.split(":", 1)[1])
            return
        if action_id.startswith("dialogue:"):
            self._choose_dialogue(action_id.split(":", 1)[1])
            return
        if action_id.startswith("search:"):
            self._search(action_id.split(":", 1)[1])
            return
        if action_id.startswith("take:"):
            self._take(action_id.split(":", 1)[1])
            return
        if action_id.startswith("examine:"):
            self._examine(action_id.split(":", 1)[1])
            return
        if action_id.startswith("read:"):
            self._read_document(action_id.split(":", 1)[1])
            return
        if action_id.startswith("solve:"):
            _, obstacle_id, solution_id = action_id.split(":", 2)
            self._solve(obstacle_id, solution_id)
            return
        if action_id.startswith("open:"):
            _, container_id, method = action_id.split(":", 2)
            self._open_container(container_id, method)
            return
        if action_id.startswith("interact:"):
            self._interact(action_id.split(":", 1)[1])
            return
        if action_id.startswith("recite:"):
            self._recite(action_id.split(":", 1)[1])
            return
        if action_id.startswith("resolve:"):
            _, encounter_id, resolution_id = action_id.split(":", 2)
            self._resolve_encounter(encounter_id, resolution_id)
            return
        if action_id.startswith("engage:"):
            self._engage(action_id.split(":", 1)[1])
            return
        if action_id.startswith("service:"):
            self._service(action_id.split(":", 1)[1])
            return
        if action_id.startswith("bribe:"):
            self._bribe(action_id.split(":", 1)[1])
            return
        if action_id.startswith("free:"):
            self._free_prisoner(action_id.split(":", 1)[1])
            return
        if action_id.startswith("return-prisoners"):
            self._return_prisoners()
            return
        if action_id.startswith("walkaway"):
            self._walkaway()
            return
        if action_id.startswith("settle:"):
            self._settle_quest(action_id.split(":", 1)[1])
            return
        if action_id.startswith("settle"):
            self._settle_quest()
            return
        raise ValueError(f"Unknown world action: {action_id}")

    def _advance_clock(self, halfdays: int) -> None:
        self._elapse(halfdays * 12 * ROUNDS_PER_HOUR)

    def _advance_deadline(self, halfdays: int) -> None:
        if not self.clock_started or halfdays <= 0 or self.ir.clock is None:
            return
        self.clock_elapsed += halfdays
        for threshold in self.ir.clock.thresholds:
            if threshold.effect is None:
                continue
            if self.clock_elapsed >= threshold.at:
                self._apply_effects([threshold.effect])
                if threshold.narrative:
                    self._note_learned(threshold.narrative)
                if threshold.terminal:
                    self.quest_failed = True

    def _travel_cost(self, dest: str) -> int:
        here_site = self.ir.site_of(self.location_id)
        dest_site = self.ir.site_of(dest)
        if here_site is None or dest_site is None or here_site.id == dest_site.id:
            return 0
        if self.ir.travel is None:
            return 0
        for edge in self.ir.travel.edges:
            a, b = edge.from_, edge.to
            if {a, b} == {here_site.id, dest_site.id}:
                if edge.requires_gate and edge.requires_gate not in self.open_gates:
                    return 0
                return edge.cost_halfdays
        return 0

    def _travel(self, dest: str) -> None:
        if self._overloaded():
            raise ValueError('The party is over carrying capacity. Leave or transfer equipment first.')
        if self._has_trapped_hero():
            raise ValueError('Free the trapped party member before moving on.')
        self.dialogue_node = None
        self.dialogue_actor = None
        self._utility_prompt = None
        if dest != self.location_id:
            self._w4_clear_rope_trick()
            self._w5_on_location_change(dest)
        loc = self._location()
        match = next((item for item in loc.exits if item.to == dest), None)
        if match is None:
            raise ValueError("No such exit")
        if self._blocked(match.blocked_by):
            raise ValueError("That way is blocked")
        from adventure.world_spells_l4_l6.hallow import (
            check_party_can_enter_hallow,
            sync_hallow_on_location_change,
        )
        check_party_can_enter_hallow(self, dest, self._resource_units())
        if self._trigger_route_traps(dest) or self.quest_failed:
            return
        cost = self._travel_cost(dest) if match.via == "travel" else 0
        prev_location = self.location_id
        self.location_id = dest
        self.visited_locations.add(dest)
        sync_hallow_on_location_change(
            self,
            prev_location=prev_location,
            dest_location=dest,
            units=self._resource_units(),
        )
        self._perceive_caches()
        here = self._location()
        from adventure.world_spells_l4_l6.wind_walk import on_arrival, travel_rounds
        on_arrival(self)
        if cost:
            self._elapse(travel_rounds(self, cost))
        else:
            from adventure.world_spells_l4_l6.planar_ally import local_travel_rounds
            self._elapse(local_travel_rounds(self, prev_location, dest))
        self._maybe_start_encounter()
        if self.mode != "combat":
            self._note_entered(here.name)
            self._w4_trigger_magic_mouths_on_entry(dest)
            from adventure.world_spells_l4_l6.programmed_illusion import footsteps
            footsteps(self)
            self._reaction_on_enter_location(prev_location, dest)

    def _encounter_is_manual(self, encounter: Encounter) -> bool:
        if encounter.trigger == "manual":
            return True
        if encounter.trigger == "auto":
            return False
        if encounter.id in _MANUAL_START:
            return True
        return any(res.method in {"dialogue", "item"} for res in encounter.resolutions)

    def _maybe_start_encounter(self) -> None:
        encounter = self.ir.encounter_at(self.location_id)
        if encounter is None:
            return
        if encounter.id in self.cleared_encounters:
            return
        if self._encounter_is_manual(encounter) and encounter.id not in self.equipment_state['alerted']:
            return
        self._start_combat(encounter)

    def _start_combat(self, encounter: Encounter) -> None:
        self._utility_prompt = None
        if (
            self._precombat_checkpoint is None
            and self.mode == "explore"
            and getattr(self, "_tactical_resume", None) is None
        ):
            self._precombat_checkpoint = self._capture_precombat_checkpoint()
        if encounter.id == "encounter.kessel":
            self.kessel_arena_entered = True
        depth = self._water_depth(self.ir.location(encounter.location))
        self.arena_water_depth = depth
        load_encounter(
            self.game,
            encounter,
            party_hp=self.party_hp,
            water_depth=depth,
            party=self.party_slots,
            party_level=self.party_level,
            winch_flank="flag.winch_flank" in self.flags,
            escort=sorted(self.escort),
            alarm="flag.alarm_raised" in self.flags,
            actors={a.id: a for a in self.ir.actors},
            flank=bool(encounter.flank_flag and encounter.flank_flag in self.flags),
        )
        self.game.campaign_round_origin = self.elapsed_rounds
        for unit_id, saved in self._resource_units().items():
            placement = self.game.units.get(unit_id)
            if placement is not None:
                copied = arena_copy(saved, placement)
                # Combat uses turn-by-turn Rage extension; preserve remaining duration.
                copied.feature_uses.pop("rage_sustained", None)
                self.game.units[unit_id] = copied
        self._apply_item_abilities()
        from adventure.world_spells_l4_l6.stone_shape import restore_stone_shape_to_combat
        restore_stone_shape_to_combat(self, self.game, location_id=encounter.location)
        from adventure.world_spells_l4_l6.move_earth import restore_terrain
        restore_terrain(self, encounter)
        from adventure.world_spells_l4_l6.word_of_recall import prepare_combat
        prepare_combat(self)
        from adventure.world_spells_l4_l6.transport_via_plants import prepare_plants
        prepare_plants(self)
        from adventure.world_spells_l4_l6.wind_walk import open_sky
        self.game.wind_walk_sky = open_sky(self, encounter.location)
        from adventure.world_spells_l4_l6.hallow import apply_hallow_to_combat
        apply_hallow_to_combat(self, self.game, location_id=encounter.location)
        from adventure.world_spells_l4_l6.guards_and_wards import carry_guards_and_wards_to_combat
        carry_guards_and_wards_to_combat(self, self.game, location_id=encounter.location)
        from adventure.world_spells_l4_l6.telepathic_bond import apply_telepathic_bond_to_combat
        apply_telepathic_bond_to_combat(self, self.game)
        from adventure.world_spells_l4_l6.seeming import carry_seeming_to_combat
        carry_seeming_to_combat(self, self.game)
        from adventure.world_spells_l4_l6 import magic_jar
        magic_jar.prepare_combat(self, encounter)
        self.mode = "combat"
        from copy import deepcopy
        from srd.status import sync_status
        for unit in self.game.units.values():
            if unit.controller == 'ai':
                unit.status_sources.extend(deepcopy(self.creature_spell_effects.get(f'{encounter.id}:{unit.id}', [])))
                sync_status(unit)
        from adventure.world_spells_l4_l6.mass_suggestion import carry_mass_suggestion_to_combat
        carry_mass_suggestion_to_combat(self, self.game)
        # Preserve the authored entry edge (IR approach / flank_approach first, then legacy defaults).
        approach = encounter.approach or (
            'E' if encounter.id in {'encounter.bandits', 'encounter.kessel'} else self.game.approach
        )
        if encounter.flank_flag and encounter.flank_approach and encounter.flank_flag in self.flags:
            approach = encounter.flank_approach
        elif encounter.id == 'encounter.vale' and 'flag.winch_flank' in self.flags:
            approach = 'N'
        self.game.begin_deployment(approach=approach)
        magic_jar.place_bodies(self)
        from adventure.world_spells_l4_l6.mislead import carry_mislead_to_combat
        carry_mislead_to_combat(self, self.game)
        self.game.illusion_location = self.location_id
        from adventure.world_spells_l4_l6.control_water import carry_control_water_to_combat
        carry_control_water_to_combat(self, self.game, location_id=encounter.location)
        self.game._spawn_party_familiars()
        self.game._spawn_party_steeds()
        from game_spells_l4_l6.planar_binding import apply_bound_companion_to_combat
        apply_bound_companion_to_combat(self, self.game)
        from adventure.world_spells_l4_l6.create_undead import carry_create_undead_to_combat
        carry_create_undead_to_combat(self, self.game)
        from adventure.world_spells_l4_l6.forbiddance import carry_forbiddance_to_combat
        carry_forbiddance_to_combat(self, self.game, location_id=encounter.location)
        self.game.surprised_unit_ids = set(encounter.surprised_unit_ids)
        if encounter.id in self.reaction_state.get("alerted_encounters", []):
            enemy_ids = {u.id for u in self.game.units.values() if u.controller == "ai"}
            self.game.surprised_unit_ids -= enemy_ids
        self._apply_authored_conditions_to_arena(encounter)
        alarm = self._w4_alarm_active_here()
        if alarm is not None:
            player_ids = {s.id for s in self.party_slots}
            cleared = self.game.surprised_unit_ids & player_ids
            if cleared:
                self.game.surprised_unit_ids -= player_ids
                self._note_learned(
                    f"{alarm.get('mode', 'mental').title()} Alarm alerts the party in time — no hero is Surprised!"
                )
        self.game.w4_has_food = self._has_food()
        self._note_fight(encounter.start_text or _COMBAT_START.get(encounter.id, "Enemies move to engage."))
        self._sync_projection_state()
        magic_jar.finish_if_empty(self)

    def _persist_stash(self, record: CharacterRecord) -> None:
        if self.persist_stash is not None:
            self.persist_stash(record)

    def reconcile_stash_transfers(self, current: dict[str, int]) -> None:
        """Rewinding world progress must not reimport exported personal items."""
        for item_id in current.keys() | self.stash_transfers.keys():
            delta = current.get(item_id, 0) - self.stash_transfers.get(item_id, 0)
            remaining = self.inventory.get(item_id, 0) - delta
            # Preserve a negative balance internally: future loot pays exports
            # from a later checkpoint before becoming available again.
            if remaining:
                self.inventory[item_id] = remaining
            else:
                self.inventory.pop(item_id, None)
        self.stash_transfers = dict(current)

    def _stash_views(self) -> list[StashView]:
        return project_stash_views(self)

    def _transfer_stash(self, action_id: str) -> None:
        if self.mode != "explore":
            raise ValueError("Stash transfers are only available outside combat")
        allowed = {action.id for view in self._stash_views() for action in view.actions if action.enabled}
        if action_id not in allowed:
            raise ValueError("That stash transfer is not available")
        _, direction, character_id, item_id = action_id.split(":", 3)
        record = next(slot.record for slot in self.party_slots if slot.id == character_id)
        assert record is not None
        updated = record.model_copy(deep=True)
        old_inventory = dict(self.inventory)
        old_transfers = dict(self.stash_transfers)
        old_types, old_names = dict(self.item_types), dict(self.item_names)
        if direction == "take":
            updated.stash.append(StashItem(
                id=item_id, name=self.item_names.get(item_id, item_id),
                type=self.item_types[item_id],
            ))
            self.inventory[item_id] -= 1
            delta = 1
        else:
            index = next(i for i, item in enumerate(updated.stash) if item.id == item_id)
            item = updated.stash.pop(index)
            self.item_types[item.id], self.item_names[item.id] = item.type, item.name
            self.inventory[item_id] = self.inventory.get(item_id, 0) + 1
            delta = -1
        if self.inventory[item_id] == 0:
            self.inventory.pop(item_id)
        self.stash_transfers[item_id] = self.stash_transfers.get(item_id, 0) + delta
        try:
            self._persist_stash(updated)
        except Exception:
            self.inventory.clear()
            self.inventory.update(old_inventory)
            self.stash_transfers = old_transfers
            self.item_types, self.item_names = old_types, old_names
            raise
        record.stash = updated.stash

    def _apply_item_abilities(self) -> None:
        self.game.consumable_stock = ConsumableStock(
            self.inventory,
            [slot.record for slot in self.party_slots if slot.record is not None],
            self._persist_stash,
        )
        self.game._refresh_consumables()
        self._project_wand()

    def _finish_combat(self, *, recalled: bool = False) -> None:
        start = len(self.log)
        party_ids = {slot.id for slot in self.party_slots}
        from adventure.world_spells_l4_l6.transport_via_plants import save_links
        save_links(self)
        from adventure.world_spells_l4_l6.mislead import return_mislead_to_world
        return_mislead_to_world(self, party_ids)
        from adventure.world_spells_l4_l6.control_water import return_control_water_to_world
        return_control_water_to_world(self, party_ids)
        from adventure.world_spells_l4_l6.move_earth import save_terrain
        save_terrain(self)
        from adventure.world_spells_l4_l6.magic_jar import return_from_combat
        return_from_combat(self)
        # Ending Concentration can remove a summoned unit, such as Arcane Hand's.
        for unit in list(self.game.units.values()):
            # Arena-local fields cannot follow the party to unrelated coordinates.
            # Authored Mill Undertow ends with its encounter. Do not erase a
            # separate source-owned restraint when clearing the legacy hold.
            if self.game.undertow_unit_id and "drowning" in unit.conditions:
                unit.conditions.remove("drowning")
                if not any("restrained" in source.get("conditions", []) for source in unit.status_sources):
                    unit.conditions = [c for c in unit.conditions if c != "restrained"]
            if unit.area_effects:
                self.game._end_concentration(unit.id)
            from srd.status import remove_status
            remove_status(unit, spell='grapple')
            unit.dragging = False
            unit.mastery_marks = []
            unit.mastery_used = []
            if unit.id not in party_ids:
                self.game._end_concentration(unit.id)
            elif unit.concentration_target_ids:
                unit.concentration_target_ids = [i for i in unit.concentration_target_ids if i in party_ids]
                if not unit.concentration_target_ids:
                    self.game._end_concentration(unit.id)
            if unit.id in party_ids:
                for condition in ("dodge", "disengage"):
                    unit.conditions = [c for c in unit.conditions if c != condition]
                    unit.timed_conditions.pop(condition, None)
                unit.guiding_bolt_advantage_sides = 0
                stand_outside_combat(unit)  # Rules Glossary → Prone; exploration boundary.
        self._sync_party_hp()
        self._sync_combat_items()
        encounter_id = self.game.arena_encounter_id
        wiped = self.game.combat_wiped or not self._living_party()
        surrendered = self.game.combat_surrendered
        villager_killed = any(
            unit.bystander
            and unit.hp <= 0
            and not unit.id.startswith("lantern")
            for unit in self.game.units.values()
        )
        cultist_fled = self.game.cultist_fled
        beast_parley_won = getattr(self.game, "w4_beast_parley_won", False)
        beast_parley_notes = list(getattr(self.game, "w4_beast_parley_notes", []))
        self.mode = "explore"
        self._precombat_checkpoint = None
        if not wiped and encounter_id and not recalled:
            self._salvage(list(self.game.units.values()), encounter_id)
        self.game.clear_arena()
        if recalled:
            self._commit_log_batch(start)
            return
        if wiped:
            self._set_flag("flag.party_wiped")
            self.quest_failed = True
            self._note_learned("Every hero is down.")
            self._commit_log_batch(start)
            self._sync_projection_state()
            return
        if encounter_id is None:
            self._commit_log_batch(start)
            self._sync_projection_state()
            return
        encounter = self.ir.encounter(encounter_id)
        self.cleared_encounters.add(encounter.id)
        if cultist_fled:
            self._set_flag("flag.alarm_raised")
        if villager_killed:
            self._set_flag("flag.villager_killed")
        if beast_parley_won and beast_parley_notes:
            for line in beast_parley_notes:
                self._note_learned(line)
        if surrendered and encounter.surrender:
            if encounter.id == "encounter.bandits":
                self._set_flag("flag.bandits_surrendered")
            for knowledge_id in encounter.surrender.grants_knowledge:
                self.knowledge.add(knowledge_id)
            self._set_flag("flag.knows_kessel")
            self._note_learned(
                "The remaining bandit throws down the crossbow and talks."
            )
            self._note_learned(
                "Kessel is in the wheel pit. He does not sleep. The crossings "
                "stopped a week ago because Kessel stopped caring about them."
            )
        for loot_id in encounter.loot:
            self._grant_item(loot_id)
        self._apply_effects(encounter.on_victory)
        if encounter.xp_base:
            self._award(f"combat:{encounter.id}", encounter.xp_base)
        if encounter.id == "encounter.kessel" and not surrendered:
            if "flag.kessel_departed" not in self.flags:
                self._set_flag("flag.kessel_dead")
            self._set_flag("flag.knows_kessel")
        if encounter.id in {"encounter.vale"}:
            self._award("dig_stopped")
        self._note_learned("The room is yours.")
        self._commit_log_batch(start)
        self._sync_projection_state()

    def _talk(self, actor_id: str) -> None:
        self._utility_prompt = None
        actor = self.ir.actor(actor_id)
        if actor.dialogue is None:
            raise ValueError("No one to talk to")
        refused_reason = self._reaction_actor_refused_reason(actor_id)
        if refused_reason is not None:
            raise ValueError(refused_reason)
        disguise_info = self._w4_any_disguise_active()
        if disguise_info is not None:
            self._emit_reaction("disguise", disguise_info=disguise_info)
            if self.mode != "explore" or self.quest_failed:
                return
            refused_after = self._reaction_actor_refused_reason(actor_id)
            if refused_after is not None:
                return
        if self.wren_shut and actor_id == "actor.wren":
            node = next(
                item for item in actor.dialogue.nodes if item.id == "node.wren_shuts_down"
            )
            self.dialogue_actor = actor_id
            self.dialogue_node = node.id
            return
        self.dialogue_actor = actor_id
        self.dialogue_node = actor.dialogue.root

    def _choose_dialogue(self, option_id: str) -> None:
        actor = self.ir.actor(self.dialogue_actor or "")
        if actor.dialogue is None or self.dialogue_node is None:
            raise ValueError("No conversation")
        node = next(item for item in actor.dialogue.nodes if item.id == self.dialogue_node)
        options = list(node.options)
        if node.id == "node.wren_shuts_down":
            intro = next(item for item in actor.dialogue.nodes if item.id == actor.dialogue.root)
            options = [item for item in intro.options if item.id in node.reopenable_via]
            options.append(next(item for item in intro.options if item.id == "opt.leave"))
        option = next(item for item in options if item.id == option_id)
        if option.requires_knowledge and option.requires_knowledge not in self.knowledge:
            raise ValueError("You have not learned that information")
        if option.requires is not None:
            ok, reason = self._eval_condition(option.requires)
            if not ok:
                raise ValueError(reason or "Requirement not met")
            if (
                isinstance(option.requires, HasItemTypeCondition)
                and option.requires.item_type == FOOD_TYPE
                and option.consumes == "item_of_type.food"
            ):
                self._consume_food()
            if isinstance(option.requires, HasCurrencyCondition):
                self.currency -= option.requires.amount
                if self.dialogue_actor == "actor.kellow":
                    self._set_flag("flag.kellow_paid")
                    self._award("rumour.kellow")
        if option.accepts_quest:
            self.quest_accepted = True
            self.quest_states[option.accepts_quest] = "active"
            if "flag.quest_accepted" in self.ir.flags:
                self._set_flag("flag.quest_accepted")
            self._award("quest_accepted")
        if option.starts_clock:
            self.clock_started = True
        if option.sets_flag:
            self._set_flag(option.sets_flag)
        if option.effects:
            self._apply_effects(option.effects)
        grants = option.grants_knowledge
        if isinstance(grants, str):
            grants = [grants]
        if grants:
            actor = self.ir.actor(self.dialogue_actor or "")
            by_id = {item.id: item for item in actor.knowledge}
            for knowledge_id in grants:
                self.knowledge.add(knowledge_id)
                fact = by_id.get(knowledge_id)
                if fact:
                    self._note_speech(actor.name, fact.text)
                    if fact.grants_flag:
                        self._set_flag(fact.grants_flag)
        if option.id == "opt.take_tools":
            self._grant_item("item.crowbar")
            self._grant_item("item.lantern")
            self._set_flag("flag.tools_taken")
        if option.id == "opt.take_key":
            self._grant_item("item.crypt_key")
            self.clues.add("clue.gorney_sighting")
            self._award("rumour.gorney")
            self._award("clue.gorney_sighting")
            self._refresh_gate()
        if option.id == "opt.show_tailings" or option.id == "opt.show_wat_rock":
            self._award("clue.tailings")
        if option.id == "opt.threaten" or option.id.startswith("opt.threat") or option.leads_to == "combat":
            self._emit_reaction("hostile_act", sub_trigger=option.id)
            if self.mode != "explore" or self.quest_failed:
                return
        if option.leads_to == "combat":
            self.dialogue_node = None
            self.dialogue_actor = None
            encounter = self.ir.encounter_at(self.location_id)
            if encounter:
                self._start_combat(encounter)
            return
        if option.outcome == "outcome.bargain" or (
            option.sets_flag == "flag.vale_bargain"
        ):
            self._award("dig_stopped")
            if encounter := self.ir.encounter_at(self.location_id):
                self.cleared_encounters.add(encounter.id)
                self._award(f"combat:{encounter.id}", encounter.xp_base or 0)
        if option.leads_to is None:
            self.dialogue_node = None
            self.dialogue_actor = None
            self._note("You step back.")
            return
        nxt = next(item for item in actor.dialogue.nodes if item.id == option.leads_to)
        self._arrive_dialogue(actor.id, nxt)

    def _arrive_dialogue(self, actor_id: str, node: DialogueNode) -> None:
        self.dialogue_actor = actor_id
        self.dialogue_node = node.id
        if node.id == "node.wren_shuts_down":
            self.wren_shut = True
        if node.grants_knowledge:
            actor = self.ir.actor(actor_id)
            if node.line:
                self._note_speech(actor.name, node.line)
            by_id = {item.id: item for item in actor.knowledge}
            for knowledge_id in node.grants_knowledge:
                self.knowledge.add(knowledge_id)
                fact = by_id[knowledge_id]
                self._note_speech(actor.name, fact.text)
                if fact.grants_flag:
                    self._set_flag(fact.grants_flag)
                if knowledge_id == "know.vale_name":
                    self.clues.add("clue.name")
                    self._award("clue.name")
                    self._award("rumour.ilve")
                    self._refresh_gate()
                if knowledge_id == "know.gorney_sighting":
                    self.clues.add("clue.gorney_sighting")
                    self._award("rumour.gorney")
                    self._refresh_gate()
            if self._is_mill():
                self.wren_shut = False
                self.dialogue_node = None
                self.dialogue_actor = None

    def _search(self, target_id: str) -> None:
        if target_id.startswith("actor."):
            actor = self.ir.actor(target_id)
            self.searched.add(target_id)
            for item_id in actor.yields:
                self._grant_item(item_id)
            self._note_learned(actor.search_note or "You search.")
            return
        if target_id.startswith("container."):
            if self.ir.container(target_id).perception_dc is not None:
                self._perceive_caches()
                return
            self.revealed_containers.add(target_id)
            self._note_learned("A strongbox under the loose board.")
            return
        raise ValueError("Nothing to search")

    def _take(self, item_id: str) -> None:
        if item_id not in self.ground[self.location_id]:
            raise ValueError("That is not here")
        self.ground[self.location_id].remove(item_id)
        self._grant_item(item_id)
        self._emit_reaction("theft", sub_trigger=item_id)

    def _examine(self, target_id: str) -> None:
        if target_id.startswith("clue."):
            self.clues.add(target_id)
            clue = next((item for item in self.ir.clues if item.id == target_id), None)
            if clue:
                self._note_learned(clue.text)
                if clue.sets_flag:
                    self._set_flag(clue.sets_flag)
                if clue.xp > 0:
                    self._award(clue.id, clue.xp)
                if clue.grants_item:
                    self._grant_item(clue.grants_item)
            if target_id == "clue.tailings":
                self._set_flag("flag.clue_tailings")
                self._award("clue.tailings")
            if target_id == "clue.journal":
                self._set_flag("flag.clue_journal")
                self._award("clue.journal")
            self._refresh_gate()
            return
        if target_id.startswith("obstacle."):
            obstacle = self.ir.obstacle(target_id)
            if obstacle.examine_skill:
                dc = obstacle.examine_dc or dc_for("medium")
                result = self._roll_party_skill(obstacle.examine_skill, dc)
                if result.success:
                    if obstacle.examine_sets_flag:
                        self._set_flag(obstacle.examine_sets_flag)
                    self._note_learned(
                        obstacle.examine_success_text
                        or "Examining the obstacle reveals how to bypass it."
                    )
                else:
                    self._note_learned(
                        obstacle.examine_failure_text
                        or "The mechanism does not yield its trick."
                    )
                return
        if target_id != "obstacle.sluice":
            raise ValueError("Nothing to examine")
        result = self._roll_party_skill("investigation", dc_for("medium"))
        if result.success:
            self._set_flag("flag.knows_sluice_trick")
            self._note_learned(
                "The gate opens from the walkway, by the counterweight chain."
            )
        else:
            self._note_learned("The mechanism does not yield its trick.")

    def _read_document(self, item_id: str) -> None:
        page = self._document_pages().get(item_id)
        if page is None or not self._has_item(item_id):
            raise ValueError("Nothing to read")
        self.open_document = item_id
        _key, text = page
        self.knowledge.update(self.ir.item(item_id).grants_knowledge)
        self._note_learned(text)

    def _document_pages(self) -> dict[str, tuple[str, str]]:
        pages = {item.id: _DOCUMENT_PAGES[item.id] for item in self.ir.items
                 if item.id in _DOCUMENT_PAGES}
        pages.update({item.id: (item.document_page, item.document_text)
                      for item in self.ir.items if item.document_page and item.document_text})
        return pages

    def _solve(self, obstacle_id: str, solution_id: str) -> None:
        obstacle = self.ir.obstacle(obstacle_id)
        solution = next(item for item in obstacle.solutions if item.id == solution_id)
        if solution.requires is not None:
            ok, reason = self._eval_condition(solution.requires)
            if not ok:
                raise ValueError(reason or "Requirement not met")
        if solution.requires_item and not self._has_item(solution.requires_item):
            raise ValueError("Missing item")
        if solution.requires_flag and solution.requires_flag not in self.flags:
            raise ValueError("You do not know how")
        if solution.cost is not None:
            if solution.cost.currency and self.currency < solution.cost.currency:
                raise ValueError("Not enough coin")
            if solution.cost.consume_item and not self._has_item(solution.cost.consume_item):
                raise ValueError("Missing item")
            if solution.cost.consume_item_type:
                ok, reason = self._eval_condition(
                    HasItemTypeCondition(item_type=solution.cost.consume_item_type)
                )
                if not ok:
                    raise ValueError(reason or "Missing item")
        if solution.method == "attribute_check":
            dc = solution.dc or dc_for(solution.difficulty or "hard")
            if solution.check is None:
                raise ValueError('This authored obstacle has no defined ability check.')
            # Source says raw strength, not Athletics. Ability Checks,
            # rules/SRD_CC_v5.2.pdf. injured_shoulder is narrative, not a condition.
            from srd.barbarian import raging as barbarian_raging
            from srd.checks import resolve_ability_check
            from srd.w7_equipment import unit_untrained_armor
            actors = self._party_actors()
            best_actor = max(actors, key=lambda a: int(getattr(a, solution.check, 10))) if actors else None
            adv = (
                solution.check == "strength"
                and best_actor is not None
                and isinstance(best_actor, Unit)
                and barbarian_raging(best_actor)
            )
            cond_dis, _cond_tags = self._authored_condition_disadvantage(ability=solution.check)
            disadv = (
                cond_dis
                or (
                    solution.check in {"strength", "dexterity"}
                    and best_actor is not None
                    and isinstance(best_actor, Unit)
                    and unit_untrained_armor(best_actor)
                )
            )
            result = resolve_ability_check(
                self.dice, self._best_score(solution.check), dc=dc, disadvantage=disadv, advantage=adv
            )
            self._note_learned(f'{solution.check.title()} {result.total} vs DC {dc}: '
                               + ('success.' if result.success else 'failure.'))
            if not result.success:
                if isinstance(solution.failure_effect, ApplyConditionEffect):
                    self._record_authored_condition(solution.failure_effect.condition)
                    mech = self.ir.condition_mechanic(solution.failure_effect.condition)
                    default_msg = (
                        mech.description
                        if mech is not None and mech.description
                        else "Something tears in the shoulder. Narrative injury only; no additional penalty is defined."
                    )
                    self._note_learned(solution.failure_text or default_msg)
                elif solution.failure_effect is not None:
                    self._apply_effects([solution.failure_effect])
                    if solution.failure_text:
                        self._note_learned(solution.failure_text)
                else:
                    self._note_learned(solution.failure_text or "The gate does not move.")
                return
        elif solution.method == "skill_check":
            if not solution.skill:
                raise ValueError("This authored obstacle has no defined skill check.")
            dc = solution.dc or dc_for(solution.difficulty or "medium")
            result = self._roll_party_skill(solution.skill, dc)
            if not result.success:
                if solution.failure_effect is not None:
                    self._apply_effects([solution.failure_effect])
                self._note_learned(solution.failure_text or "The attempt fails.")
                return
        self.open_obstacles.add(obstacle.id)
        self._apply_effects(obstacle.on_open)
        if solution.cost is not None:
            if solution.cost.clock_halfdays:
                self._advance_clock(solution.cost.clock_halfdays)
            if solution.cost.currency:
                self.currency -= solution.cost.currency
            if solution.cost.consume_item:
                self.inventory[solution.cost.consume_item] -= 1
                if self.inventory[solution.cost.consume_item] <= 0:
                    self.inventory.pop(solution.cost.consume_item, None)
            if solution.cost.consume_item_type:
                self._consume_item_type(solution.cost.consume_item_type)
        if obstacle.open_text:
            self._note_learned(obstacle.open_text)
        elif self._is_mill():
            self._note_learned("The sluice gate opens. Water runs west.")
        else:
            self._note_learned("The way is open.")

    def _open_container(self, container_id: str, method: str) -> None:
        container = self.ir.container(container_id)
        if container.id in self.opened:
            raise ValueError("Already open")
        if (container.hidden_under or container.perception_dc) and container.id not in self.revealed_containers:
            raise ValueError("You have not found it")
        solution = next(item for item in container.solutions if item.method == method)
        if solution.requires_item and not self._has_item(solution.requires_item):
            raise ValueError("Missing item")
        if method == "pick":
            if not self._has_tools():
                raise ValueError("Thieves' Tools are required to pick a lock.")
            skill = "thieves_tools"
            result = self._roll_party_skill(skill, container.lock_dc)
            if not result.success:
                self._note_learned("The lock holds.")
                return
        if method == 'force':
            actors = [a for a in self._party_actors() if a.attack_kind == 'melee'
                      and a.damage_type in {'slashing', 'bludgeoning'} and a.attack_name != 'Unarmed Strike']
            if not actors:
                raise ValueError('Equip a suitable melee weapon to break this object.')
            actor = max(actors, key=lambda a: a.attack_bonus)
            self._set_flag(container.noise_flag)
            for encounter_id in container.noise_encounters:
                self.equipment_state['alerted'][encounter_id] = True
            roll = self.dice.d20()
            hit = roll == 20 or (roll != 1 and roll + actor.attack_bonus >= container.object_ac)
            damage = max(0, self.dice.roll(actor.damage_dice * (2 if roll == 20 else 1), actor.damage_die) + actor.damage_modifier) if hit else 0
            left = max(0, self.equipment_state['durability'].get(container.id, container.object_hp) - damage)
            self.equipment_state['durability'][container.id] = left
            self._note_learned(f'{actor.name} strikes the container: {damage} damage, {left} HP remain. {container.noise_warning}')
            self._emit_reaction("suspicious_sound", sub_trigger="force")
            self._emit_reaction("theft", sub_trigger=container.id)
            if self.mode != "explore" or self.quest_failed:
                return
            self._cache_trap(container)
            if container.trap_spec is not None:
                self._trigger_typed_trap(container.trap_spec, handler=actor)
            if left or self.quest_failed:
                return
        self._cache_trap(container)
        if container.trap_spec is not None and method != 'key':
            handler = self._best_skill_actor('thieves_tools')
            self._trigger_typed_trap(container.trap_spec, handler=handler)
        if self.quest_failed:
            return
        self.opened.add(container.id)
        self._cache_reward(container)
        for item_id in container.contents:
            if item_id.startswith("clue."):
                self._examine(item_id)
            elif item_id.startswith("item."):
                self._grant_item(item_id)
        if container.open_text:
            self._note_learned(container.open_text)
        elif self._is_mill():
            self._note_learned("The strongbox opens.")
        else:
            self._note_learned("The box opens.")
        if method != "force":
            self._emit_reaction("theft", sub_trigger=container.id)

    def _interact(self, target_id: str) -> None:
        thing = self.ir.interactable(target_id)
        if thing.once and thing.id in self.used_interactables:
            raise ValueError("Already used")
        if thing.requires is not None:
            ok, reason = self._eval_condition(thing.requires)
            if not ok:
                raise ValueError(reason or "Requirement not met")
        if thing.requires_item and not self._has_item(thing.requires_item):
            item_name = self.item_names.get(thing.requires_item, thing.requires_item)
            raise ValueError(
                "Missing the wheel-key" if self._is_mill() else f"Missing {item_name}"
            )
        if thing.requires_flag_any and not any(
            flag in self.flags for flag in thing.requires_flag_any
        ):
            raise ValueError(
                "Kessel still holds the pit" if self._is_mill() else "Requirement not met"
            )
        self._apply_effects(thing.on_use)
        refusal = next(
            (effect.reason for effect in thing.on_use if isinstance(effect, RefuseEffect)),
            None,
        )
        if refusal is not None:
            self._note_learned(refusal)
            return
        if thing.once:
            self.used_interactables.add(thing.id)
        if thing.use_text:
            self._note_learned(thing.use_text)
        elif self._is_mill():
            self._note_learned("The bronze key seats. The shaft turns. The wheel can run.")
        else:
            self._note_learned("Done.")

    def _resolve_encounter(self, encounter_id: str, resolution_id: str) -> None:
        encounter = self.ir.encounter(encounter_id)
        if encounter.id in self.cleared_encounters:
            raise ValueError("Encounter already resolved")
        resolution = next(item for item in encounter.resolutions if item.id == resolution_id)
        if resolution.requires_item and not self._has_item(resolution.requires_item):
            raise ValueError(f"Missing {self.item_names.get(resolution.requires_item, resolution.requires_item)}")
        if resolution.cost_currency and self.currency < resolution.cost_currency:
            raise ValueError("Not enough coin")
        if resolution.cost_currency:
            self.currency -= resolution.cost_currency
        if resolution.sets_flag:
            self._set_flag(resolution.sets_flag)
        if resolution.effects:
            self._apply_effects(resolution.effects)
        if resolution.outcome:
            self._trigger_outcome(resolution.outcome)
        self.cleared_encounters.add(encounter.id)
        for loot_id in encounter.loot:
            self._grant_item(loot_id)
        xp = resolution.xp_amount if resolution.xp_amount is not None else (encounter.xp_base or 0)
        if xp > 0:
            self._award(f"combat:{encounter.id}", xp)
        self._note_learned(resolution.success_text or "The encounter is resolved without bloodshed.")

    def _recite(self, resolution_id: str) -> None:
        encounter = self.ir.encounter("encounter.kessel")
        resolution = next(item for item in encounter.resolutions if item.id == resolution_id)
        if resolution.requires_item and not self._has_item(resolution.requires_item):
            raise ValueError("No ledger")
        if resolution.sets_flag:
            self._set_flag(resolution.sets_flag)
        self._set_flag("flag.knows_kessel")
        self.cleared_encounters.add(encounter.id)
        self._note_learned(
            "You name the eleven crossings. Kessel drops the hook, walks into "
            "the river, and is gone."
        )
        for loot_id in encounter.loot:
            self._grant_item(loot_id)

    def _engage(self, encounter_id: str) -> None:
        self._start_combat(self.ir.encounter(encounter_id))

    def _service(self, service_id: str) -> None:
        service = next(item for item in self.ir.services if item.id == service_id)
        if service.effect == "long_rest":
            self._long_rest()
            return
        if service.cost_gp and self.currency < service.cost_gp:
            raise ValueError("Not enough coin")
        if service.cost_gp:
            self.currency -= service.cost_gp
        if service.effect == "restore_hp":
            units = self._resource_units()
            for slot_id, (hp, mx) in list(self.party_hp.items()):
                if slot_id in units and units[slot_id].dead:
                    continue  # Rules Glossary → Dead, rules/SRD_CC_v5.2.pdf: healing does not revive.
                self.party_hp[slot_id] = (mx, mx)
            self._clear_authored_conditions_on("magical_healing")
            self._note_learned(service.use_text or ("Ilve binds the wounds." if self._is_hollowbeck() else "Wounds are treated."))
            if self._is_hollowbeck():
                self._award("rumour.ilve")
        elif service.effect == "buy_repair":
            self._note_learned(service.use_text or ("Hallam will repair what you put in front of him." if self._is_hollowbeck() else "Equipment maintenance is available here."))

    def _bribe(self, encounter_id: str) -> None:
        from adventure.world_spells_l4_l6.magic_jar import leader_refused_reason
        if reason := leader_refused_reason(self, encounter_id):
            raise ValueError(reason)
        encounter = self.ir.encounter(encounter_id)
        resolution = next(
            item for item in encounter.resolutions if item.method == "dialogue"
        )
        cost = resolution.cost_currency or 0
        if self.currency < cost:
            raise ValueError("Not enough coin")
        self.currency -= cost
        if resolution.sets_flag:
            self._set_flag(resolution.sets_flag)
        self.cleared_encounters.add(encounter.id)
        self._award(f"combat:{encounter.id}", encounter.xp_base or 0)
        self._note_learned("The guard takes the purse and looks away.")

    def _free_prisoner(self, actor_id: str) -> None:
        if self.prisoners.get(actor_id) != "captive":
            raise ValueError("Already free")
        actor = self.ir.actor(actor_id)
        self.prisoners[actor_id] = "freed"
        flag = actor.freed_flag or PRISONER_FLAGS.get(actor_id)
        if flag:
            self._set_flag(flag)
        self.escort.add(actor_id)
        xp = actor.rescue_xp if actor.rescue_xp > 0 else EVENT_XP["prisoner_freed"]
        self._award(f"prisoner_freed:{actor_id}", xp)
        self._note_learned(f"{actor.name} is free of the chain.")

    def _in_hub(self) -> bool:
        site = self.ir.site_of(self.location_id)
        if site is not None and (site.is_hub or site.id == "site.village"):
            return True
        return self._location().is_quest_hub

    def _return_prisoners(self) -> None:
        if not self._in_hub():
            raise ValueError("Not in the village")
        returned_flags: set[str] = set()
        for actor_id in list(self.escort):
            if self.prisoners.get(actor_id) == "freed":
                actor = self.ir.actor(actor_id)
                self.prisoners[actor_id] = "returned"
                if actor.returned_flag:
                    returned_flags.add(actor.returned_flag)
                xp = actor.return_xp if actor.return_xp > 0 else EVENT_XP["prisoner_returned"]
                self._award(f"prisoner_returned:{actor_id}", xp)
        self.escort.clear()
        for flag in sorted(returned_flags):
            self._set_flag(flag)
        if any(state == "returned" for state in self.prisoners.values()) and "flag.prisoner_returned" in self.ir.flags:
            self._set_flag("flag.prisoner_returned")
        self._note_learned("The living are home.")

    def _walkaway(self) -> None:
        self._return_prisoners()
        self._note_learned("You leave the digging to itself.")

    def _settle_quest(self, quest_id: str | None = None) -> None:
        if quest_id is not None:
            quest = next((q for q in self.ir.quests if q.id == quest_id), None)
            if quest is None or quest.settlement is None:
                raise ValueError(f"Unknown settlement quest: {quest_id}")
            state = self.quest_states.get(quest.id, "unaccepted")
            if state == "unaccepted":
                raise ValueError("No work taken")
            if state == "completed":
                raise ValueError("This quest has already been settled.")
            s = quest.settlement
            returned = sum(1 for st in self.prisoners.values() if st == "returned")
            pay = s.base_currency + s.per_rescued_currency * returned
            self.currency += pay
            self.quest_states[quest.id] = "completed"
            if self.ir.quests and quest.id == self.ir.quests[0].id:
                self.quest_rewarded = True
            if s.sets_flag:
                self._set_flag(s.sets_flag)
            self._apply_effects(quest.completion.on_complete)
            if s.xp_event and s.xp_amount > 0:
                self._award(s.xp_event, s.xp_amount)
            self._apply_levels()
            unit = (self.ir.adventure.currency_label or "Gold").lower()
            self._note_learned(s.note or f"Settlement received: {pay} {unit}.")
            return
        if not self.quest_accepted:
            raise ValueError("No work taken")
        if self.quest_rewarded:
            raise ValueError("Bettan has already paid this settlement.")
        returned = sum(1 for state in self.prisoners.values() if state == "returned")
        pay = 50 + 25 * returned
        if "flag.vale_bargain" in self.flags:
            pay = 25 + 25 * returned
        if not any(
            flag in self.flags
            for flag in ("flag.vale_dead", "flag.vale_fled", "flag.vale_bargain")
        ):
            pay = 25 * returned
        self.currency += pay
        self.quest_rewarded = True
        if self.ir.quests:
            self.quest_states[self.ir.quests[0].id] = "completed"
        self._set_flag("flag.quest_complete")
        self._award("dig_stopped")
        self._apply_levels()
        self._note_learned(f"Bettan counts out {pay} gp.")

    def _hollowbeck_actions(self) -> list[WorldActionView]:
        return project_hollowbeck_actions(self)

    def _available_actions(self) -> list[WorldActionView]:
        return project_available_actions(self)

    def _active_world_actions(self) -> list[WorldActionView]:
        return project_active_world_actions(self)

    def _dialogue_actions(self) -> list[WorldActionView]:
        return project_dialogue_actions(self)

    def _location_art_key(self, location_id: str | None = None) -> str:
        return project_location_art_key(self, location_id)

    def _location_cleared(self, location_id: str) -> bool:
        return project_location_cleared(self, location_id)

    def _site_routes(self) -> dict[str, list[str]]:
        return project_site_routes(self)

    def _site_map_view(self) -> SiteMapView:
        return project_site_map_view(self)

    def _presence_lines(self) -> list[str]:
        return project_presence_lines(self)

    def _room_description(self) -> str:
        return project_room_description(self)

    def _world_view(self) -> WorldView:
        return project_world_view(self)
